package br.noctis;

import static br.noctis.NemesisTest.check;

import br.noctis.NemesisData.Epithet;
import br.noctis.NemesisData.Rec;
import java.awt.image.BufferedImage;
import java.io.IOException;
import java.util.HashSet;
import java.util.Random;
import java.util.stream.Collectors;
import javax.imageio.ImageIO;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;

/**
 * Every claim a Nemesis makes about itself has something on its body (docs/NEMESIS.md section 13): each weapon, style, scar,
 * trophy, sash, trait and temperament that the text names has a drawn part with a texture, the look survives the trip through the
 * name, and the same record always composes the same body.
 */
final class NemesisLookTest {
  private NemesisLookTest() {}

  static void run(GameTestHelper test, ServerPlayer unused) {
    int before = NemesisTest.FAILED.size();
    try {
      atlas();
      claims();
      voices();
      roundTrip(test);
    } catch (RuntimeException | IOException e) {
      check(false, "The Nemesis look test threw " + e);
      NemesisTest.LOG.error("[NemesisLookTest] exception", e);
    }
    int failed = NemesisTest.FAILED.size() - before;
    NemesisTest.LOG.info("[NemesisLookTest] {} failed", failed);
    test.assertTrue(failed == 0, failed + " Nemesis look checks failed, first: " + (failed == 0 ? "" : NemesisTest.FAILED.get(before)));
  }

  private static BufferedImage image() throws IOException {
    try (var in = NemesisLookTest.class.getResourceAsStream("/assets/noctis/textures/entity/nemesis_parts.png")) {
      return ImageIO.read(in);
    }
  }

  /** Every part has boxes, every box lies in the atlas and has something painted on its front. */
  private static void atlas() throws IOException {
    var img = image();
    var parts = NemesisLook.parts();
    check(img.getWidth() == NemesisLook.ATLAS && img.getHeight() == NemesisLook.ATLAS, "The part atlas is " + NemesisLook.ATLAS);
    var bones = NemesisLook.joints(1).stream().map(NemesisLook.Joint::name).collect(Collectors.toSet());
    var bad = new HashSet<String>();
    for (var e : parts.entrySet()) {
      int painted = 0;
      for (var c : e.getValue()) {
        if (!bones.contains(c.bone()) || c.u() + 2 * (c.w() + c.d()) > NemesisLook.ATLAS || c.v() + c.d() + c.h() > NemesisLook.ATLAS) bad.add(e.getKey());
        for (int x = c.u() + c.d(); x < c.u() + c.d() + c.w(); x++)
          for (int y = c.v() + c.d(); y < c.v() + c.d() + c.h(); y++) if ((img.getRGB(x, y) >>> 24) != 0) painted++;
      }
      if (e.getValue().isEmpty() || painted == 0) bad.add(e.getKey());
    }
    check(bad.isEmpty(), "Parts without bones, room or paint: " + bad.stream().sorted().limit(12).toList());
    for (int b = 0; b < 3; b++)
      for (int w = 0; w < NemesisPersona.WEAPONS[b].length; w++) check(parts.containsKey("weapon." + b + "." + w), "A model for " + NemesisPersona.WEAPONS[b][w]);
    check(NemesisLook.GRIPS.length == 3 && NemesisLook.GRIPS[0].length == NemesisPersona.WEAPONS[0].length, "A grip for every weapon");
    for (int i = 0; i < NemesisPersona.SASHES; i++) check(parts.containsKey("sash." + i), "A sash " + i);
    for (int i = 0; i < 7; i++) check(parts.containsKey("trophy." + i), "A trophy " + i);
  }

  private static boolean has(NemesisLook.Body body, String prefix) {
    return body.pieces().stream().anyMatch(p -> p.part().startsWith(prefix));
  }

  /** Wenna Sallow and every resident who can take a name has a body of its own, made of parts that exist. */
  private static void voices() {
    var parts = NemesisLook.parts();
    var seen = new HashSet<String>();
    var slugs = new java.util.ArrayList<String>();
    slugs.add("wenna");
    Dialogue.RESIDENTS.values().forEach(row -> java.util.Arrays.stream(row).filter(s -> !s.isEmpty()).forEach(slugs::add));
    for (var slug : slugs) {
      var body = CastLook.body(slug);
      check(body != null, "A body for " + slug);
      if (body == null) continue;
      for (var p : body.pieces()) check(parts.containsKey(p.part()), "The part " + p.part() + " of " + slug);
      check(seen.add(body.pieces().stream().map(NemesisLook.Piece::part).collect(Collectors.joining(","))), "No two voices share a body: " + slug);
      var name = Dialogue.characterName(slug).copy().withStyle(st -> st.withInsertion(CastLook.INSERT + slug));
      check(slug.equals(CastLook.slug(name)), "The name of " + slug + " carries its slug");
    }
  }

  private static NemesisLook.Spec spec(Random r, int faction) {
    int bloc = WorldBrain.bloc(faction);
    return new NemesisLook.Spec(faction, 1 + r.nextInt(6), r.nextInt(4), r.nextInt(0x10000), r.nextInt(0x1000), r.nextBoolean(), Epithet.of(r.nextInt(7)),
        r.nextInt(256), r.nextInt(12), r.nextInt(8), r.nextBoolean(), r.nextBoolean(), r.nextInt(4), r.nextInt(NemesisPersona.WEAPONS[bloc].length), r.nextInt(6),
        NemesisArc.Type.values()[r.nextInt(NemesisArc.Type.values().length)], r.nextBoolean(), r.nextBoolean());
  }

  /** Thousands of looks: every piece is drawn, and what is claimed is worn. */
  private static void claims() {
    var parts = NemesisLook.parts();
    var r = new Random(1201);
    var missing = new HashSet<String>();
    var silhouettes = new HashSet<String>();
    String[] sites = {"face", "eye", "brow", "neck", "chest", "arm", "hand", "leg"};
    String[] kits = {"duellist", "brawler", "ambusher", "bulwark", "skirmisher", "butcher"};
    boolean worn = true, women = true;
    for (int i = 0; i < 20000; i++) {
      var s = spec(r, i % NemesisData.F);
      var body = NemesisLook.compose(s);
      for (var p : body.pieces()) if (!parts.containsKey(p.part())) missing.add(p.part());
      silhouettes.add(body.pieces().stream().map(NemesisLook.Piece::part).collect(Collectors.joining(",")));
      worn &= has(body, "weapon." + s.bloc() + "." + s.weapon()) && has(body, "kit." + kits[s.style()]) && has(body, "sash.");
      for (int k = 0; k < NemesisPersona.SITES; k++) if ((s.scarMask() & 1 << k) != 0) worn &= has(body, "scar." + sites[k]);
      worn &= body.pieces().stream().filter(p -> p.part().startsWith("trophy.")).count() == s.trophies();
      if (s.brand()) worn &= has(body, "brand");
      if (s.cloak()) worn &= has(body, "cape.taken");
      if (s.heirloom()) worn &= has(body, "item.ribbon");
      if (s.bloc() == 2 && s.trait(9)) worn &= has(body, "mask.beak");
      if (s.bloc() == 2 && s.trait(7)) worn &= has(body, "item.torch");
      if (s.bloc() == 2 && s.trait(8)) worn &= has(body, "item.keys");
      if (NemesisLook.carriesCrossbow(s)) worn &= has(body, "weapon.2." + NemesisLook.CROSSBOW) && body.grip() == NemesisLook.Grip.CROSSBOW;
      if (s.female()) women &= !has(body, "beard.");
      check(body.equals(NemesisLook.compose(s)), "The same look composes the same body");
      if (!missing.isEmpty()) break;
    }
    check(missing.isEmpty(), "Composed parts that were never drawn: " + missing);
    check(worn, "Everything a Nemesis claims is on its body");
    check(women, "A woman has no beard");
    check(silhouettes.size() > 19000, "Bodies differ: " + silhouettes.size() + " of 20000");
    for (var row : NemesisPersona.FIRST) for (var name : row) NemesisLook.female(name + " Ash");
    check(NemesisLook.female("Isolde Vane") && !NemesisLook.female("Cassian Vane"), "The first name decides the body");
  }

  /** What the record says arrives at the renderer, through the name over its head. */
  private static void roundTrip(GameTestHelper test) {
    var d = new NemesisData();
    var r = new Random(77);
    boolean same = true;
    Rec polearm = null;
    for (int i = 0; i < 300; i++) {
      var n = Nemesis.create(d, i % NemesisData.F, 1 + i % 4, 0, r);
      if (n == null) {
        d = new NemesisData();
        continue;
      }
      n.scarMask = r.nextInt(256);
      n.epithet = Epithet.of(r.nextInt(7));
      if (i % 5 == 0) n.weapon = r.nextInt(10);
      var s = NemesisLook.read(NemesisBody.look(NemesisBody.title(n)));
      var p = NemesisPersona.of(n);
      same &= s != null && s.weapon() == p.weapon() && s.style() == p.style() && s.sash() == p.sash() && s.temper() == NemesisArc.of(n)
          && s.traits() == n.traits && s.epithet() == n.epithet && s.scarMask() == n.scarMask && s.female() == NemesisLook.female(n.name)
          && s.rank() == n.rank && s.faction() == n.faction;
      if (n.bloc() == 0 && p.weapon() == 3) polearm = n;
    }
    check(same, "The look read from the name is the record's");
    if (polearm != null) {
      var mob = net.minecraft.world.entity.EntityType.ZOMBIE.create(test.getLevel(), net.minecraft.world.entity.EntitySpawnReason.EVENT);
      NemesisBody.arm(mob, polearm);
      var reach = mob.getMainHandItem().get(DataComponents.ATTACK_RANGE);
      check(reach != null && reach.maxReach() > 1.5f, "A glaive reaches further than a fist");
    } else check(false, "A glaive was drawn among three hundred");
  }
}
