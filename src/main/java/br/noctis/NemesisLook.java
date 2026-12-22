package br.noctis;

import br.noctis.NemesisData.Epithet;
import br.noctis.NemesisData.Rec;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;

/**
 * What a Nemesis looks like (docs/NEMESIS.md section 13): every visual claim its description makes, turned into the parts of one
 * body. It is a pure function of the few numbers that already ride on the name of the body (faction, rank, scars, seed, traits,
 * look), so no payload was added. The parts are drawn by {@code tools/nemesis_parts.py} and put together by {@code NemesisModel}.
 * Common side, no client imports.
 */
final class NemesisLook {
  private NemesisLook() {}

  // ------------------------------------------------------------------ packing (bits 0-18 are NemesisPersona#look and NemesisArc#look)

  /** The bits above the plating: weapon (19-22), style (23-25), temperament (26-28), an heirloom (29), a child's drawing (30). */
  static int bits(Rec n) {
    var p = NemesisPersona.of(n);
    int drawing = n.bloc() == 2 && p.love() == 2 ? 1 : 0;
    return (p.weapon() & 15) << 19 | (p.style() & 7) << 23 | NemesisArc.of(n).ordinal() << 26 | (n.heirloom.isEmpty() ? 0 : 1 << 29) | drawing << 30;
  }

  /** The seed field of the name and of the card: the low seed (0-15), the traits (16-27), woman (28), the epithet (29-31). */
  static int seed(Rec n) {
    return n.seed & 0xffff | (n.traits & 0xfff) << 16 | (female(n.name) ? 1 << 28 : 0) | (n.epithet.ordinal() & 7) << 29;
  }

  /** The first names of a woman, so that the body agrees with the name it carries. */
  static final Set<String> WOMEN = Set.of(
      "Isolde", "Seraphine", "Morwen", "Ysolde", "Lucia",
      "Skaldra", "Veyra", "Sigrun", "Ragna", "Hilda", "Astrid",
      "Maren", "Beatrix", "Helena", "Isabeau", "Sabine",
      "Elowen", "Thessaly", "Briony", "Lysandra", "Wynne", "Tamsin", "Ysmay",
      "Calpurnia", "Livia", "Valeria", "Aemilia", "Portia", "Narcissa",
      "Ignatia", "Kindra", "Pyrrha", "Cinder", "Emberlin", "Sorrel", "Vesna",
      "Sunniva", "Thyra", "Eydis", "Runa", "Siv", "Vigdis",
      "Cecily", "Ottoline", "Perpetua", "Hesper", "Mercy", "Verity",
      "Solveig", "Gudrun", "Ingrid", "Freya", "Aslaug", "Sigrid");

  static boolean female(String name) {
    int space = name.indexOf(' ');
    return WOMEN.contains(space < 0 ? name : name.substring(0, space));
  }

  // ------------------------------------------------------------------ reading

  record Spec(int faction, int rank, int scars, int seed, int traits, boolean female, Epithet epithet, int scarMask, int sash, int trophies,
      boolean brand, boolean cloak, int plate, int weapon, int style, NemesisArc.Type temper, boolean heirloom, boolean drawing) {
    int bloc() {
      return WorldBrain.bloc(faction);
    }

    boolean trait(int bit) {
      return (traits & 1 << bit) != 0;
    }
  }

  /** From the six numbers of {@link NemesisBody#look}; null for anything that is not a Nemesis. */
  static Spec read(int[] v) {
    if (v == null || v.length < 6) return null;
    int f = Math.clamp(v[0], 0, NemesisData.F - 1), s = v[3], look = v[5], bloc = WorldBrain.bloc(f);
    var tempers = NemesisArc.Type.values();
    return new Spec(f, Math.clamp(v[1], 1, Nemesis.MAX_RANK), v[2], s & 0xffff, (s >>> 16) & 0xfff, (s >>> 28 & 1) != 0, Epithet.of(s >>> 29),
        look & 0xff, look >> 8 & 15, look >> 12 & 7, (look >> 15 & 1) != 0, (look >> 16 & 1) != 0, look >> 17 & 3,
        (look >> 19 & 15) % NemesisPersona.WEAPONS[bloc].length, (look >> 23 & 7) % NemesisPersona.STYLE_TEXT.length,
        tempers[(look >> 26 & 7) % tempers.length], (look >> 29 & 1) != 0, (look >> 30 & 1) != 0);
  }

  // ------------------------------------------------------------------ how a weapon is held

  /** IDLE is a hand that carries something and fights with nothing (the voices of CastLook). */
  enum Grip { ONE, THRUST, DUAL, TWO, POLE, FLAIL, CROSSBOW, CLAWS, IDLE }

  /** In the order of {@link NemesisPersona#WEAPONS}. */
  static final Grip[][] GRIPS = {
    {Grip.THRUST, Grip.ONE, Grip.DUAL, Grip.POLE, Grip.ONE, Grip.THRUST, Grip.FLAIL, Grip.POLE, Grip.ONE, Grip.ONE},
    {Grip.DUAL, Grip.TWO, Grip.POLE, Grip.FLAIL, Grip.TWO, Grip.ONE, Grip.TWO, Grip.CLAWS, Grip.ONE, Grip.TWO},
    {Grip.TWO, Grip.ONE, Grip.CROSSBOW, Grip.TWO, Grip.POLE, Grip.POLE, Grip.FLAIL, Grip.POLE, Grip.POLE, Grip.FLAIL}
  };
  static final int CROSSBOW = 2;

  static Grip grip(Spec s) {
    return carriesCrossbow(s) ? Grip.CROSSBOW : GRIPS[s.bloc()][s.weapon];
  }

  /** A marksman of the Orders shoots, whatever it is known by: what it is known by rides on its back. */
  static boolean carriesCrossbow(Spec s) {
    return s.bloc() == 2 && (s.weapon == CROSSBOW || s.trait(5));
  }

  /** How far the weapon reaches, in blocks past the body, or 0 for the game's own reach (mobs: {@code DataComponents.ATTACK_RANGE}). */
  static float reach(Grip g) {
    return switch (g) {
      case POLE -> 1.7f;
      case FLAIL -> 1.4f;
      case TWO -> 1.25f;
      case THRUST -> 1.1f;
      case DUAL, CLAWS -> .7f;
      default -> 0;
    };
  }

  // ------------------------------------------------------------------ the parts

  /** One part on the body. {@code bone} overrides the part's own bone (weapons are drawn for the hand, and may ride on the back). */
  record Piece(String part, String bone, float dx, float dy, float dz) {}

  /** {@code width} is the build (0 slim, 1 common, 2 broad): it fixes the widths and the pivots. */
  /** {@code style} is a fighting style of NemesisPersona, or -1 for none. */
  record Body(int style, int build, Grip grip, List<Piece> pieces, float height) {}

  static Body compose(Spec s) {
    var r = new Random(s.seed * 0x9E3779B97F4A7C15L + s.faction * 31L + 7);
    r.nextInt();
    int bloc = s.bloc(), rank = s.rank, f = s.faction;
    int style = s.style;
    int build = switch (style) {
      case NemesisPersona.BULWARK, NemesisPersona.BUTCHER -> s.female ? 1 : 2;
      case NemesisPersona.BRAWLER -> s.female ? 0 : 2;
      case NemesisPersona.AMBUSHER, NemesisPersona.SKIRMISHER -> 0;
      default -> s.female ? 0 : 1;
    };
    var out = new ArrayList<Piece>();
    add(out, "torso." + f + "." + rank + "." + build);
    boolean crown = bloc == 0 && rank >= 5 || bloc == 2 && rank >= 5 || bloc == 1 && rank >= 5;
    boolean mask = bloc == 2 && s.trait(9);
    // the head, and what grows on it
    if (bloc == 1) {
      int[] furs = f == 1 ? new int[] {3, 5, 0, 1} : f == 6 ? new int[] {0, 0, 5} : new int[] {2, 6, 4, 7, 1};
      int fur = furs[r.nextInt(furs.length)];
      if (rank == 6) fur = f == 6 ? 5 : 3;
      add(out, "head.w." + fur + "." + r.nextInt(3));
      add(out, "tail." + fur);
      int crest = r.nextInt(4);
      if (crest == 1) add(out, "mane." + fur);
      else if (crest == 2) add(out, "crest." + fur);
      else if (crest == 3) add(out, "ruff." + fur);
      if (s.female && r.nextBoolean()) add(out, "hair.braids." + fur);
    } else {
      int skin = bloc == 0 && f == 4 ? r.nextInt(2) : r.nextInt(4);
      add(out, "head." + (bloc == 0 ? "v" : "h") + "." + skin + "." + r.nextInt(4) + "." + (s.female ? "f" : "m"));
      String[] styles = s.female ? new String[] {"long", "tail", "braids", "long", "braids", "topknot"} : new String[] {"cropped", "swept", "long", "tail", "wild", "topknot", "cropped"};
      int colour = rank >= 5 ? 6 + r.nextInt(2) : r.nextInt(6);
      boolean bald = !s.female && r.nextInt(8) == 0;
      int hair = r.nextInt(styles.length);
      if (!bald) add(out, "hair." + styles[hair] + "." + colour);
      if (s.female) add(out, "hair.locks." + colour);
      int beard = r.nextInt(bloc == 0 ? 10 : 6);
      if (!s.female && !mask && beard < 4) add(out, "beard." + new String[] {"stubble", "short", "long", "braided"}[beard] + "." + colour);
    }
    // the hat: rank first, then the usurper's, then the habit of the style
    String hat = null;
    int pick = r.nextInt(6);
    if (bloc == 0) hat = rank == 6 ? "hat.crown" : rank == 5 ? "hat.circlet" : rank <= 3 && pick == 0 ? "hat.hood." + f : rank == 2 && pick == 1 ? "hat.widebrim" : null;
    else if (bloc == 2) {
      hat = switch (rank) {
        case 6 -> "hat.mitre";
        case 5 -> "hat.widebrim";
        case 4 -> pick < 3 ? "hat.capotain" : "hat.sallet";
        case 3 -> pick < 3 ? "hat.sallet" : "hat.coif";
        case 2 -> pick < 2 ? "hat.coif" : pick < 4 ? "hat.hood." + f : null;
        default -> pick < 2 ? "hat.hood." + f : null;
      };
    } else hat = rank >= 5 ? "hat.bones" : f == 8 && rank >= 2 ? "hat.ironcap" : null;
    if (style == NemesisPersona.AMBUSHER && !crown && bloc != 1) hat = "hat.hood." + f;
    if (style == NemesisPersona.BULWARK && !crown && bloc != 1) hat = "hat.sallet";
    if (s.epithet == Epithet.USURPER) hat = "hat.stolen";
    if (hat != null) add(out, hat);
    if (mask) add(out, "mask.beak");
    // what the fighting style puts on it
    add(out, "kit." + new String[] {"duellist", "brawler", "ambusher", "bulwark", "skirmisher", "butcher"}[style] + "." + build);
    // cloaks: the one it took hides the one of its rank
    if (s.cloak) add(out, "cape.taken");
    else if (rank >= 4) add(out, "cape." + f + "." + (rank >= 5 ? 1 : 0));
    weapon(s, out);
    marks(s, build, out);
    traits(s, out);
    float height = .96f + r.nextInt(5) * .02f + (style == NemesisPersona.BUTCHER ? -.02f : style == NemesisPersona.DUELLIST ? .02f : 0);
    return new Body(style, build, grip(s), List.copyOf(out), height);
  }

  private static void weapon(Spec s, List<Piece> out) {
    int bloc = s.bloc();
    String own = "weapon." + bloc + "." + s.weapon;
    boolean crossbow = carriesCrossbow(s);
    String held = crossbow ? "weapon.2." + CROSSBOW : own;
    add(out, held);
    Grip g = grip(s);
    if (g == Grip.DUAL || g == Grip.CLAWS) out.add(new Piece(held, "weaponL", 0, 0, 0));
    if (crossbow) {
      add(out, "item.quiver");
      if (s.weapon != CROSSBOW) out.add(new Piece(own, "back", 0, 0, 0));
    }
    if (s.heirloom) out.add(new Piece("item.ribbon", "weapon", 0, 0, 0));
    if (bloc == 2 && s.trait(1) && g != Grip.FLAIL && !crossbow) add(out, "item.wrap");
  }

  private static void marks(Spec s, int build, List<Piece> out) {
    int scars = s.scarMask;
    // an old record has a count and no sites: its scars go to the face, the brow and the chest
    if (scars == 0 && s.scars > 0) scars = s.scars >= 3 ? 0b10101 : s.scars == 2 ? 0b101 : 1;
    if (s.epithet == Epithet.SCARRED) scars |= 1 << NemesisPersona.FACE | 1 << NemesisPersona.BROW;
    String[] site = {"face", "eye", "brow", "neck", "chest", "arm", "hand", "leg"};
    for (int i = 0; i < NemesisPersona.SITES; i++) {
      if ((scars & 1 << i) == 0) continue;
      // a wolf's cheek is beside its muzzle
      float dx = s.bloc() == 1 && i == NemesisPersona.FACE ? 1 : 0;
      out.add(new Piece("scar." + site[i], null, dx, 0, 0));
    }
    add(out, "sash." + Math.floorMod(s.sash, NemesisPersona.SASHES));
    for (int i = 0; i < s.trophies; i++) out.add(new Piece("trophy." + i, null, -4.2f + i * 1.35f, 0, -(build == 2 ? 4.3f : 3.8f) - (i & 1) * .3f));
    if (s.brand) add(out, "brand");
    int plate = Math.max(s.plate, s.bloc() == 2 && s.trait(2) ? 2 : 0);
    if (plate > 0) add(out, "plate." + plate);
    if (s.epithet == Epithet.UNBROKEN) add(out, "item.gorget");
    if (s.epithet == Epithet.WARLORD) add(out, "banner." + s.faction);
    if (s.epithet == Epithet.AVENGER) add(out, "item.armband");
  }

  private static void traits(Spec s, List<Piece> out) {
    switch (s.bloc()) {
      case 0 -> {
        if (s.trait(5)) add(out, "item.letters");
      }
      case 1 -> {
        if (s.trait(0)) add(out, "item.foam");
        if (s.trait(2)) add(out, "item.ironfur");
        if (s.trait(3)) add(out, "item.moon");
        if (s.trait(11)) {
          add(out, "item.fangs");
          add(out, "item.redjaw");
        }
      }
      default -> {
        if (s.trait(0)) add(out, "item.prayer");
        if (s.trait(3)) add(out, "item.bell");
        if (s.trait(4)) add(out, "item.wire");
        if (s.trait(6)) add(out, "item.book");
        if (s.trait(7)) add(out, "item.torch");
        if (s.trait(8)) add(out, "item.keys");
        if (s.trait(11)) add(out, "item.purse");
      }
    }
    switch (s.temper) {
      case SCHEMER -> add(out, "item.vial");
      case BERSERKER -> add(out, "item.warpaint");
      case TACTICIAN -> add(out, "item.coil");
      case COLLECTOR -> add(out, "item.rack");
      case ZEALOT -> {
        if (!(s.bloc() == 2 && s.trait(0))) add(out, "item.prayer");
      }
      default -> {}
    }
    if (s.drawing) add(out, "item.drawing");
  }

  private static void add(List<Piece> out, String part) {
    out.add(new Piece(part, null, 0, 0, 0));
  }

  // ------------------------------------------------------------------ the drawn parts

  /** A box of a part: bone, its place in the atlas, its corner, its size, and for a sheet the face it lies on ("" for a box). */
  record Cuboid(String bone, int u, int v, float x, float y, float z, int w, int h, int d, String onto) {}

  static final int ATLAS = 1024;
  private static Map<String, List<Cuboid>> parts;

  static synchronized Map<String, List<Cuboid>> parts() {
    if (parts != null) return parts;
    var out = new HashMap<String, List<Cuboid>>();
    try (var in = NemesisLook.class.getResourceAsStream("/assets/noctis/nemesis/parts.json")) {
      if (in == null) throw new IllegalStateException("Missing nemesis/parts.json");
      var root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
      for (var e : root.getAsJsonObject("parts").entrySet()) {
        var list = new ArrayList<Cuboid>();
        for (var b : e.getValue().getAsJsonArray()) {
          var a = b.getAsJsonArray();
          list.add(new Cuboid(a.get(0).getAsString(), a.get(1).getAsInt(), a.get(2).getAsInt(), a.get(3).getAsFloat(), a.get(4).getAsFloat(), a.get(5).getAsFloat(),
              a.get(6).getAsInt(), a.get(7).getAsInt(), a.get(8).getAsInt(), a.get(9).getAsString()));
        }
        out.put(e.getKey(), List.copyOf(list));
      }
    } catch (IOException e) {
      throw new IllegalStateException(e);
    }
    parts = out;
    return out;
  }

  // ------------------------------------------------------------------ the bones

  /** The pivots of a build: name, parent, x, y, z. Parents come first. */
  record Joint(String name, String parent, float x, float y, float z) {}

  static List<Joint> joints(int build) {
    int tw = new int[] {7, 8, 10}[build], td = new int[] {4, 4, 5}[build], aw = new int[] {3, 4, 5}[build], lw = new int[] {4, 4, 4}[build];
    float shoulder = tw / 2f + 1, hip = lw / 2f - .1f;
    return List.of(
        new Joint("body", "root", 0, 0, 0),
        new Joint("head", "root", 0, 0, 0),
        new Joint("jaw", "head", 0, -2, -3),
        new Joint("armR", "root", -shoulder, 2, 0),
        new Joint("armL", "root", shoulder, 2, 0),
        new Joint("legR", "root", -hip, 12, 0),
        new Joint("legL", "root", hip, 12, 0),
        new Joint("weapon", "armR", 1 - aw / 2f, 8.5f, 0),
        new Joint("weaponL", "armL", aw / 2f - 1, 8.5f, 0),
        new Joint("back", "body", 0, 6, td / 2f + 1.6f),
        new Joint("cape", "body", 0, -.4f, td / 2f + .7f),
        new Joint("tail", "body", 0, 10, td / 2f));
  }
}
