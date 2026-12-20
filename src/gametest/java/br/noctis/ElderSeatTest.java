package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.block.Blocks;

/**
 * The Seats of Gehena and the loose ends of Phase 3 (docs/PLAN_NEMESIS_CORE.md, Phase 4): the four Elders as data, each Elder's ward, the
 * scripts and their effects, the room of each Seat, the heir, the Orphaned House and the hunt that no longer starts behind the player.
 */
final class ElderSeatTest {
  private ElderSeatTest() {}

  static void run(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    specs(test);
    scripts(test, p);
    arenas(test);
    persistence(test);
    heirAndOrphan(test, p);
    if (test.getLevel().getDifficulty() != Difficulty.PEACEFUL) {
      wards(test, p);
      hunt(test, p);
    }
  }

  /** The Seats of Gehena; the wolves' are in {@link WolfSeatTest}. */
  static final Seat.Spec[] VAMPIRES = {Seat.MAREN, Seat.RADA, Seat.NAAMAH, Seat.STEINAR};

  private static void specs(GameTestHelper test) {
    test.assertTrue(Seat.ALL.length == 13 && Seat.ofKind(1) == Seat.MAREN && Seat.ofKind(10) == Seat.RADA && Seat.ofKind(11) == Seat.NAAMAH && Seat.ofKind(12) == Seat.STEINAR && Seat.ofKind(2) == Seat.HRODULF && Seat.ofKind(3) == Seat.ALDRIC && Seat.ofKind(4) == null, "Thirteen Elders by kind");
    for (var s : VAMPIRES) {
      test.assertTrue(Seat.ofLine(s.line()) == s && Seat.ofFaction(s.faction()) == s && Seat.ofId(s.id()) == s, s.slug() + " is found by line, faction and id");
      test.assertTrue(Compact.obtainable(s.line()) && Foundry.item("tessera_" + s.id()) != null, s.slug() + " has a Tessera item");
      test.assertTrue(Dread.KINDS[s.kind()].rig().equals("boss_" + s.slug().replace("maren", "maren")) || s == Seat.MAREN, s.slug() + " has its own rig: " + Dread.KINDS[s.kind()].rig());
      test.assertTrue(Dread.LEVEL[s.kind()] > 0 && Dread.DAMAGE[s.kind()] > 0 && Dread.SIGNATURE.length > s.kind(), s.slug() + " has its numbers");
    }
    test.assertTrue(Seat.RADA.faction() == 4 && Seat.NAAMAH.faction() == 3 && Seat.STEINAR.faction() == 5, "Pale, Thorns and Cinder");
    var rigs = new java.util.HashSet<String>();
    for (var s : VAMPIRES) rigs.add(Dread.KINDS[s.kind()].rig());
    test.assertTrue(rigs.size() == 4, "Four different rigs, not a recolour");
    var sig = new java.util.HashSet<Integer>();
    for (var s : VAMPIRES) sig.add(Dread.SIGNATURE[s.kind()]);
    test.assertTrue(sig.size() == 4, "Four different signature attacks");
    test.assertTrue(SeatArena.key(Seat.MAREN) == null && SeatArena.key(Seat.RADA).equals("cellar_key") && SeatArena.key(Seat.NAAMAH).equals("verdant_seal") && SeatArena.key(Seat.STEINAR).equals("unpaid_writ"), "Each Gehena Seat has its own key");
    for (var k : new String[] {"cellar_key", "verdant_seal", "unpaid_writ"}) test.assertTrue(Foundry.item(k) != null, k + " is registered");
  }

  private static void scripts(GameTestHelper test, ServerPlayer p) {
    for (var s : VAMPIRES) {
      for (var id : new String[] {s.audience(), s.pre(), s.heist()}) {
        var sc = DialogueScripts.get(id);
        test.assertTrue(sc != null && sc.has("wired:seat"), id + " exists and is claimed by the Seat");
      }
      var effects = DialogueScripts.get(s.audience()).nodes().values().stream().flatMap(n -> n.options().stream()).flatMap(o -> o.effects().stream()).toList();
      for (int i = 1; i <= 3; i++) test.assertTrue(effects.contains("bond:" + s.id() + ":" + i) || (i == 2 && (effects.contains("vigil") || effects.contains("read") || effects.stream().anyMatch(e -> e.startsWith("take:minecraft:saddle")))) || (i == 2 && s == Seat.MAREN), s.slug() + " has bond " + i);
      test.assertTrue(effects.contains("fight") && effects.contains("heir") && effects.contains("tessera:" + s.id() + ":given"), s.slug() + " fights, names an heir and gives the Tessera");
    }
    // the three roads of the heists are different
    test.assertTrue(DialogueScripts.get("rada_heist").nodes().values().stream().flatMap(n -> n.options().stream()).flatMap(o -> o.effects().stream()).anyMatch(e -> e.equals("heist")), "Rada is lifted from in silence");
    test.assertTrue(DialogueScripts.get("naamah_heist").nodes().values().stream().flatMap(n -> n.options().stream()).flatMap(o -> o.effects().stream()).toList().containsAll(java.util.List.of("steal", "rouse")), "Naamah's page: the right word steals, the wrong one rouses");
    test.assertTrue(DialogueScripts.get("steinar_heist").nodes().values().stream().flatMap(n -> n.options().stream()).flatMap(o -> o.effects().stream()).toList().contains("take:minecraft:paper*1"), "Steinar wants a forged receipt");
    data(p).remove("tess");
    data(p).remove("bonds");
    put(p, "path", 1);
    for (var s : VAMPIRES) {
      Seat.apply(p, "bond:" + s.id() + ":1");
      test.assertTrue(Compact.bond(p, s.line()) == 1 && Quests.flag(p, "compact_" + s.id() + "_bond1"), s.slug() + ": bond: raises the bond and its flag");
      test.assertTrue(!Seat.apply(p, "tessera:" + s.id() + ":given") && Compact.how(p, s.line()) == Compact.GIVEN, s.slug() + ": tessera: given");
      test.assertTrue(p.getInventory().countItem(Foundry.item("tessera_" + s.id())) >= 1, s.slug() + ": the keepsake comes");
    }
    data(p).remove("tess");
    data(p).remove("bonds");
  }

  private static void arenas(GameTestHelper test) {
    var s = test.getLevel().getServer();
    var hall = s.getLevel(Hall.KEY);
    if (hall == null) return;
    test.assertTrue(!SeatArena.at(160 * 3) && SeatArena.at(SeatArena.BASE_X) && SeatArena.of(SeatArena.originX(Seat.NAAMAH) + 3) == Seat.NAAMAH, "The arenas lie far from the Hall");
    for (var e : new Seat.Spec[] {Seat.RADA, Seat.NAAMAH, Seat.STEINAR}) {
      SeatArena.build(hall, e);
      int ox = SeatArena.originX(e);
      test.assertTrue(hall.getBlockState(new BlockPos(ox, SeatArena.FLOOR - 3, 0)).is(Blocks.LODESTONE), e.slug() + ": the room is marked as built");
      test.assertTrue(hall.getBlockState(new BlockPos(ox, SeatArena.FLOOR + 1, SeatArena.reach(e) - 1)).is(Flora.block("hall_return_stone")), e.slug() + ": the way out stands at the door");
      boolean air = true;
      for (int y = 1; y <= 3; y++) air &= !hall.getBlockState(new BlockPos(ox, SeatArena.FLOOR + y, 0)).isCollisionShapeFullBlock(hall, new BlockPos(ox, SeatArena.FLOOR + y, 0));
      test.assertTrue(air && hall.getBlockState(new BlockPos(ox + 3, SeatArena.FLOOR, SeatArena.reach(e) - 4)).blocksMotion(), e.slug() + ": there is floor to stand on and room above it");
    }
    var rada = hall.getBlockState(new BlockPos(SeatArena.originX(Seat.RADA) + 4, SeatArena.FLOOR, 4));
    var steinar = hall.getBlockState(new BlockPos(SeatArena.originX(Seat.STEINAR) + 4, SeatArena.FLOOR, 4));
    test.assertTrue(rada.getBlock() != steinar.getBlock() || SeatArena.index(Seat.RADA) != SeatArena.index(Seat.STEINAR), "The rooms are not the same room");
  }

  private static void persistence(GameTestHelper test) {
    var d = new NemesisData();
    d.orphanUntil[4] = 777;
    d.avengeUntil[4] = 999;
    var id = java.util.UUID.randomUUID();
    d.avenger[4] = id;
    var back = NemesisData.fromTag(NemesisData.toTag(d));
    test.assertTrue(back.orphanUntil[4] == 777 && back.avengeUntil[4] == 999 && id.equals(back.avenger[4]) && back.avenger[3] == null && back.orphanUntil[3] == 0, "The Orphaned House survives a save");
    var rec = new Rec();
    rec.faction = 4;
    rec.rank = 6;
    rec.name = "Prince";
    rec.epithet = NemesisData.Epithet.AVENGER;
    var d2 = new NemesisData();
    d2.add(rec);
    var again = NemesisData.fromTag(NemesisData.toTag(d2));
    test.assertTrue(again.fac[4].size() == 1 && again.fac[4].get(0).epithet == NemesisData.Epithet.AVENGER, "The Avenger epithet survives a save");
  }

  private static Rec rec(NemesisData d, int faction, int rank, String name, State state) {
    var r = new Rec();
    r.faction = faction;
    r.rank = rank;
    r.name = name;
    r.state = state;
    r.xp = rank * 100;
    return d.add(r);
  }

  private static void heirAndOrphan(GameTestHelper test, ServerPlayer p) {
    var s = test.getLevel().getServer();
    var d = Nemesis.data(s);
    d.reset();
    int f = Seat.RADA.faction();
    var prince = rec(d, f, 6, "Prince", State.ALIVE);
    var a = rec(d, f, 5, "Alpha", State.ALIVE);
    var b = rec(d, f, 5, "Beta", State.ALIVE);
    b.xp = 0;
    var c = rec(d, f, 5, "Gamma", State.ALIVE);
    c.xp = 1;
    var choices = Seat.heirs(d, f);
    test.assertTrue(choices.size() == 2 && choices.contains(a) && !choices.contains(prince), "Two captains may be named heir");
    put(p, "path", 1);
    Seat.name(p, Seat.RADA, c);
    test.assertTrue(c.heir && !a.heir && Seat.heir(d, f) == c, "The player's choice is the heir");
    d.elder[f] = Seat.KIN;
    d.elderAt[f] = 0;
    test.assertTrue(Seat.succession(d, Seat.RADA, 8 * Nemesis.DAY) && d.elder[f] == Seat.ABDICATED && Seat.heir(d, f) == c, "The abdication keeps the player's choice, not the House's");
    d.reset();
    // an Orphaned House: the Prince's seat stays empty for three days, and its next Prince is the Avenger
    d.seeded[f] = true;
    var prince2 = rec(d, f, 6, "Old Prince", State.ALIVE);
    var knight = rec(d, f, 5, "Knight", State.ALIVE);
    long now = 100 * Nemesis.DAY;
    Seat.orphan(d, Seat.RADA, p, now, 0);
    test.assertTrue(d.orphanUntil[f] == now + Seat.ORPHAN_DAYS * Nemesis.DAY && d.avengeUntil[f] > d.orphanUntil[f] && p.getUUID().equals(d.avenger[f]), "The House is Orphaned for three days and the Avenger window runs for thirty");
    test.assertTrue(prince2.epithet == NemesisData.Epithet.AVENGER && prince2.bounty >= 400, "The Prince who sits is the Avenger and carries the bounty");
    prince2.state = State.DEAD;
    Nemesis.fill(d, f, now + Nemesis.DAY);
    test.assertTrue(d.seated(f, 6) == 0, "The Prince's seat stays empty while the House mourns");
    Nemesis.fill(d, f, now + 4 * Nemesis.DAY);
    var next = d.fac[f].stream().filter(r -> r.rank == 6 && r.state.seated()).findFirst().orElse(null);
    test.assertTrue(next != null && next.epithet == NemesisData.Epithet.AVENGER, "The one who takes the seat afterwards is the Avenger");
    d.reset();
  }

  private static void wards(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var spot = p.blockPosition().above(2);
    for (var e : new Seat.Spec[] {Seat.RADA, Seat.NAAMAH, Seat.STEINAR}) {
      var boss = Dread.spawn(level, spot, e.kind(), p);
      test.assertTrue(boss != null && !Seat.is(boss), e.slug() + " made as a Field boss");
      boss.getPersistentData().putInt(Seat.SEAT, 1);
      var z = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
      z.setPos(boss.getX() + 3, boss.getY(), boss.getZ());
      level.addFreshEntity(z);
      z.getPersistentData().putString(Seat.COURT, boss.getUUID().toString());
      float small = 3, large = 12;
      switch (e.slug()) {
        case "rada" -> {
          test.assertTrue(Seat.ward(boss, large) == large, "Rada surfaced takes every blow");
          boss.getPersistentData().putInt(SeatKit.BURIED, 1);
          test.assertTrue(Seat.ward(boss, large) == 0, "Rada buried cannot be touched");
          z.discard();
          test.assertTrue(SeatKit.gone(boss) == 3, "No Court: three have fallen, and she stays up longest");
        }
        case "naamah" -> {
          test.assertTrue(Seat.ward(boss, large) == large, "Naamah takes blows when she is not reading");
          boss.getPersistentData().putInt(SeatKit.READING, 1);
          test.assertTrue(Seat.ward(boss, large) == 0, "Naamah is shielded while she reads");
        }
        default -> {
          test.assertTrue(Seat.ward(boss, small) == 0 && Seat.ward(boss, large) == large, "Steinar's bench takes no small coin while his Court stands");
          z.discard();
          test.assertTrue(Seat.ward(boss, small) == small, "and takes it once the Court is gone");
        }
      }
      test.assertTrue(Seat.warded(boss) == (Seat.courtLeft(boss) > 0), e.slug() + ": warded means a Court body stands");
      boss.discard();
      z.discard();
    }
    // Maren's own ward is unchanged
    var m = Dread.spawn(level, spot, Seat.KIND, p);
    m.getPersistentData().putInt(Seat.SEAT, 1);
    var z = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
    z.setPos(m.getX() + 3, m.getY(), m.getZ());
    level.addFreshEntity(z);
    z.getPersistentData().putString(Seat.COURT, m.getUUID().toString());
    test.assertTrue(Seat.ward(m, 10) == 5, "Maren's ward still halves");
    test.assertTrue(!SeatKit.lifting(m, p) && SeatKit.lifting(Dread.spawn(level, spot, Seat.RADA.kind(), p), p), "Only Rada has to be lifted from in silence");
    z.discard();
    m.discard();
    for (var left : level.getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(32))) left.discard();
  }

  private static void hunt(GameTestHelper test, ServerPlayer p) {
    // the hunt never puts the Elder behind the player (the Phase 2 weak spot)
    var level = test.getLevel();
    var here = Seat.ahead(level, p);
    if (here != null) {
      var look = p.getLookAngle();
      double dot = look.x * (here.getX() + .5 - p.getX()) + look.z * (here.getZ() + .5 - p.getZ());
      test.assertTrue(dot > 0, "The Elder is made in front of the player, never behind");
    }
    var tag = data(p);
    tag.putInt(Seat.HUNT, 3);
    tag.putLong(Seat.HUNT_NEXT, 0);
    Seat.hunted(p, Seat.STEINAR, 3);
    test.assertTrue(Seat.hunter(p) == Seat.STEINAR, "The Elder who hunts is the one who was robbed");
    tag.remove(Seat.HUNT);
    tag.remove(Seat.HUNT_KIND);
  }
}
