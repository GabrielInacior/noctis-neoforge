package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;

/**
 * The Seats of the hunters (docs/PLAN_NEMESIS_CORE.md, Phase 6): the four hunter Elders as data, each ward and each signature attack on the
 * server side, the Court of a lodge, the lull, a lodge Elder falling, the Corona of four, the hunter heirlooms and the passives of their kin.
 * The fights themselves are played by hand.
 */
final class HunterSeatTest {
  private HunterSeatTest() {}

  static final Seat.Spec[] HUNTERS = {Seat.ALDRIC, Seat.DORCAS, Seat.QUELL, Seat.LAMB};

  static void run(GameTestHelper test) {
    table(test);
    wards(test);
    attacks(test);
    lodge(test);
    corona(test);
    kin(test);
  }

  private static ServerPlayer hunter(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
    put(p, "path", 3);
    put(p, "line", Bloodline.DAWN);
    data(p).remove("tess");
    for (var k : new String[] {Verdict.ORPHANED, Verdict.DEAF, Verdict.ENDING, Vault.DEED}) data(p).remove(k);
    p.setOnGround(true);
    p.setSprinting(false);
    return p;
  }

  private static net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent ev(net.minecraft.world.entity.LivingEntity who, net.minecraft.world.damagesource.DamageSource source, float amount) {
    return new net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent(who, new net.neoforged.neoforge.common.damagesource.DamageContainer(source, amount));
  }

  private static void table(GameTestHelper test) {
    test.assertTrue(Dread.KINDS.length == 19 && Seat.ALL.length == 13, "Nineteen boss kinds, thirteen Seats");
    for (var s : HUNTERS) {
      test.assertTrue(Seat.ofKind(s.kind()) == s && Seat.ofLine(s.line()) == s && Seat.ofId(s.id()) == s, s.slug() + " is found by kind, line and id");
      test.assertTrue(s.pact() == 3, s.slug() + " belongs to the hunters");
      test.assertTrue(Dread.KINDS[s.kind()].rig().equals("boss_" + s.slug()), s.slug() + " has its own rig");
      test.assertTrue(Dread.LEVEL[s.kind()] > 0 && Dread.DAMAGE[s.kind()] > 0 && Dread.SIGNATURE.length > s.kind(), s.slug() + " has its numbers");
      test.assertTrue(Compact.obtainable(s.line()) && Foundry.item("tessera_" + s.id()) != null, s.slug() + " has a Tessera item");
      for (var kind : new String[] {"audience", "pre", "heist", "verdict"}) {
        var id = kind.equals("verdict") ? Elders.scriptId(s.line(), "verdict") : s.slug() + "_" + kind;
        test.assertTrue(DialogueScripts.get(id) != null, id + " exists");
      }
      test.assertTrue(Kin.HEIRLOOM[s.line()] != null && Foundry.item(Kin.HEIRLOOM[s.line()]) != null, s.slug() + " has an heirloom item");
      test.assertTrue(Kin.passive(s.line()) != null, s.slug() + " has a passive for its kin");
    }
    test.assertTrue(Seat.DORCAS.charted() == false && Seat.LAMB.charted() == false, "The two lodge Elders are not on the Nemesis chart");
    test.assertTrue(Seat.ALDRIC.charted() && Seat.QUELL.charted(), "The Dawn Order and the Penitent are");
    test.assertTrue(Dread.SIGNATURE[Seat.DORCAS.kind()] != Dread.SIGNATURE[Seat.QUELL.kind()] && Dread.SIGNATURE[Seat.QUELL.kind()] != Dread.SIGNATURE[Seat.LAMB.kind()], "Three signatures differ");
    for (int k = 16; k <= 18; k++) test.assertTrue(Sounds.get("lord." + k + ".spawn") != null, "Voices for kind " + k);
  }

  private static void wards(GameTestHelper test) {
    var level = test.getLevel();
    var p = hunter(test);
    var spot = p.blockPosition().above(2);
    var zed = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
    zed.setPos(spot.getX() + 3, spot.getY(), spot.getZ());
    var melee = level.damageSources().mobAttack(zed);
    var fire = level.damageSources().onFire();
    // Aldric: the first blow of anyone is read, the second one counts
    var a = Dread.spawn(level, spot, Seat.ALDRIC.kind(), p);
    a.getPersistentData().putInt(Seat.SEAT, 1);
    test.assertTrue(Seat.is(a) && Seat.of(a) == Seat.ALDRIC, "A Seat boss of kind 3 is Aldric");
    test.assertTrue(HunterKit.ward(a, melee, 10) == 0, "Aldric reads the first blow once and it does nothing");
    test.assertTrue(HunterKit.ward(a, melee, 10) == 10, "and the second blow, close behind, does all of it");
    a.discard();
    // the field Aldric (no Seat tag) takes everything
    var field = Dread.spawn(level, spot, Seat.ALDRIC.kind(), p);
    test.assertTrue(!Seat.is(field) && HunterKit.ward(field, melee, 10) == 10, "The Aldric of the field is not warded");
    field.discard();
    // Quell: a kind of blow, once; the same kind again leaks; another kind is a surprise
    var q = Dread.spawn(level, spot, Seat.QUELL.kind(), p);
    q.getPersistentData().putInt(Seat.SEAT, 1);
    test.assertTrue(Math.abs(HunterKit.ward(q, melee, 10) - 15f) < .01f, "Quell takes a first blow of a kind half again as hard");
    test.assertTrue(HunterKit.adapted(q) == HunterKit.MELEE, "and learns it");
    test.assertTrue(Math.abs(HunterKit.ward(q, melee, 10) - 2f) < .01f, "the same kind again leaks a fifth");
    test.assertTrue(Math.abs(HunterKit.ward(q, fire, 10) - 15f) < .01f && HunterKit.adapted(q) == HunterKit.FIRE, "a new kind (flame) is a surprise again");
    q.getPersistentData().putInt(HunterKit.ADAPTED_AT, q.tickCount - HunterKit.ADAPT_TICKS - 1);
    test.assertTrue(HunterKit.adapted(q) == 0, "and a kind is forgotten after five seconds");
    q.discard();
    // Dorcas: a blade does nothing; a shot does all; while she reloads, anything does
    var d = Dread.spawn(level, spot, Seat.DORCAS.kind(), p);
    d.getPersistentData().putInt(Seat.SEAT, 1);
    var shot = level.damageSources().thrown(zed, zed);
    test.assertTrue(Math.abs(HunterKit.ward(d, melee, 10) - 1f) < .01f, "Dorcas turns a blade in the face to a draught");
    test.assertTrue(HunterKit.ward(d, shot, 10) == 10, "and takes a shot at full");
    d.getPersistentData().putInt(HunterKit.RELOAD_AT, d.tickCount + 100);
    test.assertTrue(HunterKit.reloading(d) && HunterKit.ward(d, melee, 10) == 10, "while the lever is worked, a blade lands in full");
    d.discard();
    // Lamb: a loud blow does nothing, a quiet one does all, a flurry is loud while his Lookouts stand
    var b = Dread.spawn(level, spot, Seat.LAMB.kind(), p);
    b.getPersistentData().putInt(Seat.SEAT, 1);
    var swing = level.damageSources().playerAttack(p);
    p.setOnGround(true);
    p.setSprinting(true);
    test.assertTrue(HunterKit.ward(b, swing, 10) == 0, "Lamb hears a runner");
    p.setSprinting(false);
    p.setOnGround(false);
    test.assertTrue(HunterKit.ward(b, swing, 10) == 0, "and a jumper");
    p.setOnGround(true);
    b.tickCount += 100;
    test.assertTrue(HunterKit.ward(b, swing, 10) == 10, "but a quiet blow lands in full");
    HunterKit.raise(level, b, Seat.LAMB);
    test.assertTrue(Seat.courtLeft(b) == Seat.COURT_MAX, "his Lookouts stand");
    test.assertTrue(HunterKit.ward(b, swing, 10) == 0, "and the next blow, close behind, is a flurry and is loud");
    b.tickCount += 100;
    test.assertTrue(HunterKit.ward(b, swing, 10) == 10, "a slower one is quiet again");
    b.discard();
    for (var m : level.getEntitiesOfClass(net.minecraft.world.entity.Mob.class, new net.minecraft.world.phys.AABB(spot).inflate(40), m -> m.getPersistentData().contains(Seat.COURT))) m.discard();
    zed.discard();
  }

  /** The three new attacks, driven tick by tick on the server: each one hurts where it should and not where it should not. */
  private static void attacks(GameTestHelper test) {
    var level = test.getLevel();
    var p = NpcBrainTest.survivor(test);
    put(p, "path", 3);
    p.connection.markClientLoaded(); // a player whose client has not loaded yet cannot be hurt, and a test player never loads
    // a boss blow is magic caused by a mob, which a Peaceful world scales to nothing: the test world is put on Normal for this check
    var difficulty = level.getDifficulty();
    level.getServer().setDifficulty(net.minecraft.world.Difficulty.NORMAL, true);
    var spot = p.blockPosition().above(2);
    p.setPos(spot.getX() + .5, spot.getY(), spot.getZ() + 4.5);
    p.setHealth(p.getMaxHealth());
    // Quell's orrery: the first ring is at radius 4; standing on it where there is no gap burns, standing in the gap does not
    var q = Dread.spawn(level, spot, Seat.QUELL.kind(), p);
    q.setPos(spot.getX() + .5, spot.getY(), spot.getZ() + .5);
    p.setPos(spot.getX() + .5 + 4, spot.getY(), spot.getZ() + .5);
    q.attack = Dread.ORRERY;
    var foes = java.util.List.of(p);
    double[] gaps = {Math.PI, Math.PI, Math.PI};
    for (int i = 0; i < 3; i++) q.getPersistentData().putDouble("orrery" + i, gaps[i]);
    for (q.clock = 1; q.clock <= 80; q.clock++) HunterKit.orrery(q, level, foes);
    test.assertTrue(p.getHealth() < p.getMaxHealth(), "The orrery burns a player standing on a ring away from its gap");
    p.setHealth(p.getMaxHealth());
    p.invulnerableTime = 0;
    for (int i = 0; i < 3; i++) q.getPersistentData().putDouble("orrery" + i, -2.08);
    for (q.clock = 1; q.clock <= 80; q.clock++) HunterKit.orrery(q, level, foes);
    test.assertTrue(p.getHealth() == p.getMaxHealth(), "and not one standing in the gap");
    q.discard();
    // Dorcas's dead eye: the line locks on and the shot hurts a player in it
    p.invulnerableTime = 0;
    var d = Dread.spawn(level, spot, Seat.DORCAS.kind(), p);
    d.setPos(spot.getX() + .5, spot.getY(), spot.getZ() + .5);
    p.setPos(spot.getX() + .5 + 5, spot.getY(), spot.getZ() + .5);
    d.attack = Dread.DEAD_EYE;
    HunterKit.plan(d, level, foes, p.position());
    test.assertTrue(!d.marks.isEmpty(), "Dead Eye marks the one it locks on");
    for (d.clock = 1; d.clock <= 60; d.clock++) HunterKit.deadEye(d, level, foes);
    test.assertTrue(p.getHealth() < p.getMaxHealth(), "and the shot hurts a player who stayed in the line");
    p.setHealth(p.getMaxHealth());
    p.invulnerableTime = 0;
    d.marks.clear();
    d.attack = Dread.DEAD_EYE;
    HunterKit.plan(d, level, foes, p.position());
    // the target steps out after the lock: the line follows for fifty ticks, so she steps out at the hold
    for (d.clock = 1; d.clock < 55; d.clock++) HunterKit.deadEye(d, level, foes);
    p.setPos(spot.getX() + .5 + 5, spot.getY(), spot.getZ() + .5 + 6);
    for (d.clock = 55; d.clock <= 60; d.clock++) HunterKit.deadEye(d, level, foes);
    test.assertTrue(p.getHealth() == p.getMaxHealth(), "a player who leaves the line during the hold is not hit");
    d.discard();
    // Lamb's whistle: he is gone, then he is behind you
    p.invulnerableTime = 0;
    p.setPos(spot.getX() + .5 + 4, spot.getY(), spot.getZ() + .5);
    var l = Dread.spawn(level, spot, Seat.LAMB.kind(), p);
    l.setPos(spot.getX() + .5, spot.getY(), spot.getZ() + .5);
    l.attack = Dread.WHISTLE;
    l.marks.add(p.position());
    boolean vanished = false;
    for (l.clock = 1; l.clock <= 57; l.clock++) {
      HunterKit.whistle(l, level, foes);
      vanished |= l.isInvisible();
    }
    test.assertTrue(vanished && !l.isInvisible(), "Lamb vanishes and returns");
    test.assertTrue(l.position().distanceTo(p.position()) < 2.5, "and comes out of the ring");
    test.assertTrue(p.getHealth() < p.getMaxHealth(), "with both knives");
    l.discard();
    p.setHealth(p.getMaxHealth());
    level.getServer().setDifficulty(difficulty, true);
  }

  private static void lodge(GameTestHelper test) {
    var level = test.getLevel();
    var p = hunter(test);
    var spot = p.blockPosition().above(2);
    for (var s : new Seat.Spec[] {Seat.DORCAS, Seat.LAMB}) {
      var boss = Dread.spawn(level, spot, s.kind(), p);
      boss.getPersistentData().putInt(Seat.SEAT, 1);
      boss.getPersistentData().putInt(Seat.WAIT, 1);
      var names = HunterKit.raise(level, boss, s);
      test.assertTrue(names.size() == Seat.COURT_MAX && Seat.courtLeft(boss) == Seat.COURT_MAX, s.slug() + " raises a local Court of " + Seat.COURT_MAX);
      WolfKit.lull(p, boss);
      test.assertTrue(Seat.asleep(boss), s.slug() + " sleeps after the lull");
      boss.discard();
      for (var m : level.getEntitiesOfClass(net.minecraft.world.entity.Mob.class, boss.getBoundingBox().inflate(40), m -> m.getPersistentData().contains(Seat.COURT))) m.discard();
    }
    // the Court of a chart Seat is raised by the same switch as the wolves': hunters go to HunterKit
    var u = hunter(test);
    var boss = Dread.spawn(level, spot, Seat.LAMB.kind(), u);
    boss.getPersistentData().putInt(Seat.SEAT, 1);
    Seat.fell(boss, level, level.damageSources().generic());
    test.assertTrue(Compact.how(u, Seat.LAMB.line()) == Compact.SLAIN, "Lamb slain: the Tessera is recorded as slain");
    boss.discard();
    var v = hunter(test);
    var dorcas = Dread.spawn(level, spot, Seat.DORCAS.kind(), v);
    dorcas.getPersistentData().putInt(Seat.SEAT, 1);
    Seat.fell(dorcas, level, level.damageSources().generic());
    test.assertTrue(Compact.how(v, Seat.DORCAS.line()) == Compact.SLAIN, "Dorcas slain: the Tessera is recorded as slain");
    dorcas.discard();
  }

  private static void corona(GameTestHelper test) {
    var p = hunter(test);
    var lines = new int[] {Bloodline.DAWN, Bloodline.GUNWARDEN, Bloodline.ARCANUM, Bloodline.NIGHTBLADE};
    test.assertTrue(java.util.Arrays.stream(lines).allMatch(Compact::obtainable), "All four hunter lines can be obtained");
    for (int l : lines) Compact.set(p, l, Compact.SLAIN);
    test.assertTrue(Compact.whole(p), "Four Tesserae make the hunter Corona whole");
    data(p).putLong("tess", Compact.record(p) & ~(3L << (2 * Bloodline.NIGHTBLADE)));
    test.assertTrue(!Compact.whole(p), "and three do not");
  }

  private static void kin(GameTestHelper test) {
    var level = test.getLevel();
    for (var s : HUNTERS) {
      var p = hunter(test);
      Compact.award(p, s.line(), Compact.GIVEN);
      test.assertTrue(Kin.kin(p, s.line()) && Quests.count(p, "noctis:" + Kin.HEIRLOOM[s.line()]) == 1, s.slug() + ": a gift earns the heirloom");
    }
    var zed = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
    zed.setPos(0, 80, 0);
    // Dawn: the first blow after ten quiet seconds is read
    var d = hunter(test);
    Compact.award(d, Bloodline.DAWN, Compact.GIVEN);
    var blow = ev(d, level.damageSources().mobAttack(zed), 9f);
    Kin.incoming(blow);
    test.assertTrue(Math.abs(blow.getAmount() - 9f * (1 - Kin.READ_SOFT)) < .01f, "The Twice-Read Sentence: the first blow lands a third softer: " + blow.getAmount());
    blow = ev(d, level.damageSources().mobAttack(zed), 9f);
    Kin.incoming(blow);
    test.assertTrue(blow.getAmount() == 9f, "and the next, close behind, lands in full");
    // Arcanum: a kind that has hurt you lands softer the next time
    var a = hunter(test);
    Compact.award(a, Bloodline.ARCANUM, Compact.GIVEN);
    blow = ev(a, level.damageSources().onFire(), 8f);
    Kin.incoming(blow);
    test.assertTrue(blow.getAmount() == 8f, "The Named Harm: the first flame is a plain blow");
    blow = ev(a, level.damageSources().onFire(), 8f);
    Kin.incoming(blow);
    test.assertTrue(Math.abs(blow.getAmount() - 8f * (1 - Kin.NAMED_SOFT)) < .01f, "the second flame is a third softer: " + blow.getAmount());
    blow = ev(a, level.damageSources().mobAttack(zed), 8f);
    Kin.incoming(blow);
    test.assertTrue(blow.getAmount() == 8f, "and a blade is a new name");
    // Gunwarden: a shot after a long wait hits half again as hard
    var g = hunter(test);
    Compact.award(g, Bloodline.GUNWARDEN, Compact.GIVEN);
    var mark = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
    mark.setPos(5, 80, 5);
    blow = ev(mark, level.damageSources().thrown(g, g), 10f);
    Kin.outgoing(blow);
    test.assertTrue(Math.abs(blow.getAmount() - 15f) < .01f, "The Patient Shot: the first shot lands half again as hard: " + blow.getAmount());
    blow = ev(mark, level.damageSources().thrown(g, g), 10f);
    Kin.outgoing(blow);
    test.assertTrue(blow.getAmount() == 10f, "a second one, hurried, does not");
    // Nightblade: a blow at a creature that is not looking at you
    var n = NpcBrainTest.survivor(test); // a creative player cannot be a monster's target
    put(n, "path", 3);
    Compact.award(n, Bloodline.NIGHTBLADE, Compact.GIVEN);
    blow = ev(mark, level.damageSources().playerAttack(n), 10f);
    Kin.outgoing(blow);
    test.assertTrue(Math.abs(blow.getAmount() - 10f * (1 + Kin.QUIET)) < .01f, "The Quiet Hand: a blow at an unaware creature hits harder: " + blow.getAmount());
    mark.setTarget(n);
    blow = ev(mark, level.damageSources().playerAttack(n), 10f);
    Kin.outgoing(blow);
    test.assertTrue(blow.getAmount() == 10f, "and one at a creature that watches you does not");
    mark.discard();
    zed.discard();
  }
}
