package br.noctis;

import br.noctis.NemesisLook.Body;
import br.noctis.NemesisLook.Grip;
import br.noctis.NemesisLook.Piece;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * The faces of the ordinary people (docs/POPULATION.md): a body composed from the parts of the Nemesis bodies
 * ({@code tools/nemesis_parts.py}), as a pure function of faction, work and a seed, so nothing but those three numbers
 * crosses the network and the same person always looks the same. Townsfolk and the residents of the trades use it.
 * Common side, no client imports.
 */
final class TownLook {
  private TownLook() {}

  /** The work of a townsperson: what the body carries and what the routine does. The order is saved nowhere. */
  enum Job {
    LABOURER(T.n("Labourer")),
    PORTER(T.n("Porter")),
    FARMHAND(T.n("Farmhand")),
    ARTISAN(T.n("Artisan")),
    MINER(T.n("Miner")),
    CARRIER(T.n("Water carrier")),
    SWEEPER(T.n("Sweeper")),
    REVELLER(T.n("Regular of the tavern")),
    CLERK(T.n("Clerk")),
    LAMPLIGHTER(T.n("Lamplighter")),
    FORAGER(T.n("Forager")),
    TRAVELLER(T.n("Traveller"));
    final String label;

    Job(String label) {
      this.label = label;
    }

    static Job of(int i) {
      return values()[Math.floorMod(i, values().length)];
    }
  }

  /** How many different people of one faction and work can be told apart: it bounds the models a client builds. */
  static final int FACES = 24;

  /** Which half of the names, and of the bodies, a seed belongs to. */
  static boolean female(int seed) {
    return (seed & 1) != 0;
  }

  private static final String[] WOMEN = {
    "Ada", "Bettris", "Clemence", "Dorit", "Elin", "Fenna", "Greta", "Hollis", "Ines", "Joan", "Kett", "Lise", "Mabel", "Nan", "Odile", "Petra", "Rosa", "Sela", "Tilde", "Una"
  };
  private static final String[] MEN = {
    "Aldo", "Bram", "Cole", "Dunstan", "Emric", "Falk", "Gil", "Hamo", "Ivo", "Jory", "Kester", "Lorn", "Milo", "Ned", "Osric", "Piers", "Rafe", "Sim", "Tobin", "Wat"
  };

  static String name(int seed) {
    var list = female(seed) ? WOMEN : MEN;
    return list[Math.floorMod(seed >>> 1, list.length)];
  }

  private static void add(List<Piece> out, String part) {
    out.add(new Piece(part, null, 0, 0, 0));
  }

  private static void add(List<Piece> out, String bone, String part) {
    out.add(new Piece(part, bone, 0, 0, 0));
  }

  /** Head, hair, beard and ears of a person of this faction, in human shape. */
  private static void face(int faction, Random r, boolean female, List<Piece> out) {
    int bloc = WorldBrain.bloc(faction);
    int skin = bloc == 0 && faction == 4 ? r.nextInt(2) : r.nextInt(4);
    add(out, "head." + (bloc == 0 ? "v" : "h") + "." + skin + "." + r.nextInt(4) + "." + (female ? "f" : "m"));
    String[] styles = female ? new String[] {"long", "tail", "braids", "topknot", "braids"} : new String[] {"cropped", "swept", "long", "tail", "wild", "cropped"};
    int colour = r.nextInt(8);
    String style = styles[r.nextInt(styles.length)];
    boolean bald = !female && r.nextInt(9) == 0;
    if (!bald) add(out, "hair." + style + "." + colour);
    if (female) add(out, "hair.locks." + colour);
    // the Packs keep their ears in human shape
    if (bloc == 1) add(out, "ears." + colour);
    int beard = r.nextInt(bloc == 0 ? 10 : 6);
    if (!female && beard < 4) add(out, "beard." + new String[] {"stubble", "short", "long", "braided"}[beard] + "." + colour);
    if (r.nextInt(7) == 0) add(out, "prop.tired");
    if (r.nextInt(9) == 0) add(out, "prop.wrinkles");
  }

  /** A townsperson: plain clothes of the faction, the tool of the work. */
  static Body folk(int faction, Job job, int seed) {
    var r = new Random(seed * 0x9E3779B97F4A7C15L + faction * 31L + job.ordinal() * 131L);
    r.nextInt();
    boolean female = female(seed);
    int build = female ? r.nextInt(2) : r.nextInt(3);
    int rank = job == Job.CLERK ? 2 + r.nextInt(2) : 1 + r.nextInt(2);
    var out = new ArrayList<Piece>();
    add(out, "torso." + faction + "." + rank + "." + build);
    face(faction, r, female, out);
    Grip grip = Grip.IDLE;
    String hat = null;
    switch (job) {
      case LABOURER -> {
        add(out, "weapon", "prop.hammer");
        add(out, "kit.apron." + build);
        hat = r.nextInt(3) == 0 ? "hat.coif" : null;
      }
      case PORTER -> {
        add(out, "prop.sack");
        hat = r.nextBoolean() ? "hat.hood." + faction : null;
      }
      case FARMHAND -> {
        add(out, "weapon", r.nextBoolean() ? "prop.hoe" : "prop.fork");
        add(out, "weaponL", "prop.basket");
        hat = r.nextInt(3) > 0 ? "hat.widebrim" : null;
        grip = Grip.POLE;
      }
      case ARTISAN -> {
        add(out, "kit.smith." + build);
        add(out, "weapon", "prop.hammer");
        add(out, "item.keys");
      }
      case MINER -> {
        add(out, "weapon", "prop.pickaxe");
        add(out, "kit.smith." + build);
        add(out, "prop.ash");
        hat = "hat.ironcap";
        grip = Grip.POLE;
      }
      case CARRIER -> {
        add(out, "weapon", "prop.bucket");
        add(out, "weaponL", "prop.bucket.left");
        add(out, "kit.apron." + build);
        hat = female && r.nextBoolean() ? "prop.kerchief" : null;
      }
      case SWEEPER -> {
        add(out, "weapon", "prop.broom");
        add(out, "kit.apron." + build);
        hat = female ? "prop.kerchief" : r.nextBoolean() ? "hat.coif" : null;
        grip = Grip.POLE;
      }
      case REVELLER -> {
        add(out, "weapon", r.nextBoolean() ? "prop.tankard" : r.nextBoolean() ? "prop.bottle" : "prop.cup");
        if (r.nextInt(3) == 0) add(out, "item.purse");
        hat = r.nextInt(4) == 0 ? "hat.capotain" : null;
      }
      case CLERK -> {
        add(out, "prop.book");
        add(out, "item.keys");
        if (r.nextBoolean()) add(out, "prop.spectacles");
      }
      case LAMPLIGHTER -> {
        add(out, "weapon", "prop.lantern");
        hat = "hat.hood." + faction;
        grip = Grip.POLE;
      }
      case FORAGER -> {
        add(out, "weapon", "prop.herbs");
        add(out, "weaponL", "prop.basket");
        hat = female ? "prop.kerchief" : "hat.hood." + faction;
      }
      case TRAVELLER -> {
        add(out, "weapon", "prop.staff");
        add(out, "prop.sack");
        add(out, "cape." + faction + ".0");
        hat = r.nextBoolean() ? "hat.widebrim" : "hat.hood." + faction;
        grip = Grip.POLE;
      }
    }
    if (hat != null) add(out, hat);
    if (female && r.nextInt(4) == 0) add(out, "prop.shawl");
    else if (r.nextInt(3) == 0) add(out, "sash." + r.nextInt(NemesisPersona.SASHES));
    return new Body(-1, build, grip, List.copyOf(out), .94f + r.nextInt(6) * .02f);
  }

  /** The trade a house is known for, by faction index (the same table as tools/trade_catalog.py SPECIALTY): the role and its tool. */
  static final String[][] SPECIALTY = {
    {"scholar", "prop.hammer"}, // vesper: furniture
    {"merchant", "prop.bone"}, // frostfang: furs and the hunt
    {"smith", "prop.hammer"}, // dawn: arms and armour
    {"alchemist", "prop.herbs"}, // thorns: apothecary
    {"noble", "prop.candle"}, // pale: relics and curios
    {"smith", "prop.pickaxe"}, // cinder: ores
    {"merchant", "prop.sack"}, // ashen: provisions
    {"alchemist", "prop.hoe"}, // penitent: seeds and gardens
    {"merchant", "prop.pickaxe"}, // bjorn: building stone and timber
  };

  /** The body of a resident of a trade ({@code role} is the index in Denizens.ROLES), with what the house is known for in hand. */
  static Body resident(int faction, int role, int rank, int seed) {
    var r = new Random(seed * 0x9E3779B97F4A7C15L + faction * 31L + role * 977L);
    r.nextInt();
    boolean female = female(seed);
    int build = female ? r.nextInt(2) : r.nextInt(3);
    int dress = role == 4 ? Math.max(4, rank) : Math.max(2, Math.min(4, rank + 1));
    var out = new ArrayList<Piece>();
    add(out, "torso." + faction + "." + dress + "." + build);
    face(faction, r, female, out);
    Grip grip = Grip.IDLE;
    var special = SPECIALTY[faction][0].equals(Denizens.ROLES[role]) ? SPECIALTY[faction][1] : null;
    switch (role) {
      case 0 -> { // merchant
        add(out, "kit.apron." + build);
        add(out, "item.purse");
        add(out, "weapon", special != null ? special : r.nextBoolean() ? "prop.tally" : "prop.bottle");
        if (r.nextInt(3) == 0) add(out, "hat.capotain");
      }
      case 1 -> { // smith
        add(out, "kit.smith." + build);
        add(out, "weapon", special != null ? special : "prop.hammer");
        if (r.nextInt(3) == 0) add(out, "prop.ash");
      }
      case 2 -> { // alchemist
        add(out, "kit.apron." + build);
        add(out, "weapon", special != null ? special : "prop.flask");
        add(out, "item.vial");
        if (r.nextBoolean()) add(out, "prop.spectacles");
      }
      case 3 -> { // scholar
        add(out, "prop.book");
        add(out, "item.keys");
        add(out, "weapon", special != null ? special : "prop.candle");
        if (r.nextBoolean()) add(out, "prop.spectacles");
        if (r.nextBoolean()) add(out, "hat.hood." + faction);
      }
      default -> { // noble
        add(out, "cape." + faction + "." + (dress >= 5 ? 1 : 0));
        add(out, "weapon", special != null ? special : "prop.cup");
        add(out, WorldBrain.bloc(faction) == 1 ? "hat.bones" : "hat.circlet");
      }
    }
    if (special != null && (special.equals("prop.hoe") || special.equals("prop.pickaxe"))) grip = Grip.POLE;
    return new Body(-1, build, grip, List.copyOf(out), .97f + r.nextInt(4) * .02f);
  }
}
