package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;

/**
 * The Seats of the Limiar (docs/PLAN_NEMESIS_CORE.md, Phase 5): the five wolf Elders as data, each ward, the Court of a lodge, the lull,
 * a lodge Elder falling, the Corona of five, the wolf heirlooms and the passives of their kin. The fights themselves are played by hand.
 */
final class WolfSeatTest {
  private WolfSeatTest() {}

  static final Seat.Spec[] WOLVES = {Seat.HRODULF, Seat.OONA, Seat.DAGAN, Seat.HESPER, Seat.BJARNULF};

  static void run(GameTestHelper test) {
    table(test);
    wards(test);
    lodge(test);
    corona(test);
    kin(test);
  }

  private static ServerPlayer wolf(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
    put(p, "path", 2);
    put(p, "line", 5);
    data(p).remove("tess");
    for (var k : new String[] {Verdict.ORPHANED, Verdict.DEAF, Verdict.ENDING, Vault.DEED}) data(p).remove(k);
    return p;
  }

  private static net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent ev(net.minecraft.world.entity.LivingEntity who, net.minecraft.world.damagesource.DamageSource source, float amount) {
    return new net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent(who, new net.neoforged.neoforge.common.damagesource.DamageContainer(source, amount));
  }

  private static void table(GameTestHelper test) {
    for (var s : WOLVES) {
      test.assertTrue(Seat.ofKind(s.kind()) == s && Seat.ofLine(s.line()) == s, s.slug() + " is found by kind and by line");
      test.assertTrue(s.pact() == 2, s.slug() + " belongs to the werewolves");
      test.assertTrue(Dread.KINDS[s.kind()].rig().equals("boss_" + s.slug()), s.slug() + " has its own rig");
      for (var kind : new String[] {"audience", "pre", "heist", "verdict"}) {
        var id = kind.equals("verdict") ? Elders.scriptId(s.line(), "verdict") : s.slug() + "_" + kind;
        test.assertTrue(DialogueScripts.get(id) != null, id + " exists");
      }
      test.assertTrue(Kin.HEIRLOOM[s.line()] != null, s.slug() + " has an heirloom");
    }
    test.assertTrue(Seat.OONA.charted() == false && Seat.HESPER.charted() == false, "The two lodge Elders are not on the Nemesis chart");
    test.assertTrue(Seat.HRODULF.charted() && Seat.DAGAN.charted() && Seat.BJARNULF.charted(), "The three clan Elders are");
    test.assertTrue(Seat.ofFaction(-1) == null, "No Seat is found for no faction");
    test.assertTrue(Dread.KINDS.length >= 16, "At least sixteen boss kinds");
    for (int k = 13; k <= 15; k++) test.assertTrue(Sounds.get("lord." + k + ".spawn") != null, "Voices for kind " + k);
  }

  private static void wards(GameTestHelper test) {
    var level = test.getLevel();
    var p = wolf(test);
    var spot = p.blockPosition().above(2);
    var src = level.damageSources().generic();
    // Hrodulf: nothing touches him from behind
    var h = Dread.spawn(level, spot, Seat.HRODULF.kind(), p);
    h.getPersistentData().putInt(Seat.SEAT, 1);
    h.yBodyRot = 0; // faces +Z
    var behind = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
    behind.setPos(h.getX(), h.getY(), h.getZ() - 4);
    var front = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
    front.setPos(h.getX(), h.getY(), h.getZ() + 4);
    var fromBehind = level.damageSources().mobAttack(behind);
    var fromFront = level.damageSources().mobAttack(front);
    test.assertTrue(WolfKit.ward(h, fromBehind, 10) == 0, "Hrodulf takes nothing from behind");
    test.assertTrue(WolfKit.ward(h, fromFront, 10) == 10, "Hrodulf takes a blow to the face");
    h.discard();
    // Bjarnulf: the hearth, only close
    var b = Dread.spawn(level, spot, Seat.BJARNULF.kind(), p);
    b.getPersistentData().putInt(Seat.SEAT, 1);
    var far = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
    far.setPos(b.getX() + 9, b.getY(), b.getZ());
    var near = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
    near.setPos(b.getX() + 2, b.getY(), b.getZ());
    test.assertTrue(WolfKit.ward(b, level.damageSources().mobAttack(far), 10) == 2.5f, "Bjarnulf's hearth: a blow from afar does a quarter");
    test.assertTrue(WolfKit.ward(b, level.damageSources().mobAttack(near), 10) == 10, "and a close one does all of it");
    b.discard();
    // Oona: the moon
    var o = Dread.spawn(level, spot, Seat.OONA.kind(), p);
    o.getPersistentData().putInt(Seat.SEAT, 1);
    o.getPersistentData().putInt(WolfKit.VEIL_AT, o.tickCount);
    test.assertTrue(WolfKit.moonFull(o) && WolfKit.ward(o, src, 10) == 10, "Oona takes blows while the moon is full");
    o.getPersistentData().putInt(WolfKit.VEIL_AT, o.tickCount - WolfKit.FULL - 5);
    test.assertTrue(!WolfKit.moonFull(o) && WolfKit.ward(o, src, 10) == 0, "and none while it is veiled");
    o.discard();
    // Dagan: the hunger
    var d = Dread.spawn(level, spot, Seat.DAGAN.kind(), p);
    d.getPersistentData().putInt(Seat.SEAT, 1);
    d.getPersistentData().putInt(WolfKit.FED, d.tickCount);
    test.assertTrue(Math.abs(WolfKit.ward(d, src, 10) - 6.7f) < .01f, "Dagan fed takes two thirds");
    d.getPersistentData().putInt(WolfKit.FED, d.tickCount - 400);
    test.assertTrue(Math.abs(WolfKit.ward(d, src, 10) - 15f) < .01f, "Dagan starving takes half as much again");
    d.getPersistentData().putInt(WolfKit.FED, d.tickCount - 150);
    test.assertTrue(WolfKit.ward(d, src, 10) == 10, "and in between, a plain blow");
    d.discard();
    // Hesper: bark and fire
    var e = Dread.spawn(level, spot, Seat.HESPER.kind(), p);
    e.getPersistentData().putInt(Seat.SEAT, 1);
    test.assertTrue(Math.abs(WolfKit.ward(e, src, 10) - 3f) < .01f, "Hesper's bark turns most of a blow");
    test.assertTrue(WolfKit.ward(e, level.damageSources().onFire(), 10) == 20, "but fire does double");
    test.assertTrue(!e.isInvulnerableTo(level, level.damageSources().onFire()) && !e.isInvulnerableTo(level, level.damageSources().inFire()), "and fire reaches her (the entity type is fire immune, she is not)");
    var other = Dread.spawn(level, spot, Seat.OONA.kind(), p);
    test.assertTrue(other.isInvulnerableTo(level, level.damageSources().onFire()), "while the other Elders still turn fire away");
    other.discard();
    e.discard();
    for (var z : new net.minecraft.world.entity.Entity[] {behind, front, far, near}) z.discard();
  }

  private static void lodge(GameTestHelper test) {
    var level = test.getLevel();
    var p = wolf(test);
    var spot = p.blockPosition().above(2);
    for (var s : new Seat.Spec[] {Seat.OONA, Seat.HESPER}) {
      var boss = Dread.spawn(level, spot, s.kind(), p);
      boss.getPersistentData().putInt(Seat.SEAT, 1);
      boss.getPersistentData().putInt(Seat.WAIT, 1);
      var names = WolfKit.raise(level, boss, s);
      test.assertTrue(names.size() == Seat.COURT_MAX && Seat.courtLeft(boss) == Seat.COURT_MAX, s.slug() + " raises a local Court of " + Seat.COURT_MAX);
      WolfKit.lull(p, boss);
      test.assertTrue(Seat.asleep(boss), s.slug() + " sleeps after the lull");
      boss.discard();
      for (var m : level.getEntitiesOfClass(net.minecraft.world.entity.Mob.class, boss.getBoundingBox().inflate(40), m -> m.getPersistentData().contains(Seat.COURT))) m.discard();
    }
    // a lodge Elder who falls awards the Tessera as slain and no chart is touched
    var q = wolf(test);
    var boss = Dread.spawn(level, spot, Seat.OONA.kind(), q);
    boss.getPersistentData().putInt(Seat.SEAT, 1);
    Seat.fell(boss, level, level.damageSources().generic());
    test.assertTrue(Compact.how(q, Seat.OONA.line()) == Compact.SLAIN, "Oona slain: the Tessera is recorded as slain");
    boss.discard();
  }

  private static void corona(GameTestHelper test) {
    var p = wolf(test);
    var wolves = new int[] {4, 5, 6, 7, 12};
    test.assertTrue(java.util.Arrays.stream(wolves).allMatch(Compact::obtainable), "All five wolf lines can be obtained");
    for (int l : wolves) Compact.set(p, l, Compact.SLAIN);
    test.assertTrue(Compact.whole(p), "Five Tesserae make the wolf Corona whole");
    data(p).putLong("tess", Compact.record(p) & ~(3L << 24));
    test.assertTrue(!Compact.whole(p), "and four do not");
  }

  private static void kin(GameTestHelper test) {
    var level = test.getLevel();
    for (var s : WOLVES) {
      var p = wolf(test);
      Compact.award(p, s.line(), Compact.GIVEN);
      test.assertTrue(Kin.kin(p, s.line()) && Quests.count(p, "noctis:" + Kin.HEIRLOOM[s.line()]) == 1, s.slug() + ": a gift earns the heirloom");
    }
    var p = wolf(test);
    Compact.award(p, Bloodline.FROST, Compact.GIVEN);
    p.setHealth(p.getMaxHealth() * .4f);
    var blow = ev(p, level.damageSources().generic(), 8f);
    Kin.incoming(blow);
    test.assertTrue(Math.abs(blow.getAmount() - 6f) < .01f, "The Coat: a quarter softer below half health: " + blow.getAmount());
    p.setHealth(p.getMaxHealth());
    blow = ev(p, level.damageSources().generic(), 8f);
    Kin.incoming(blow);
    test.assertTrue(blow.getAmount() == 8f, "and not above it");
    var q = wolf(test);
    Compact.award(q, Bloodline.BJORN, Compact.GIVEN);
    q.setHealth(q.getMaxHealth());
    blow = ev(q, level.damageSources().generic(), q.getMaxHealth() - 3f);
    Kin.incoming(blow);
    test.assertTrue(q.hasEffect(net.minecraft.world.effect.MobEffects.STRENGTH) && data(q).getLongOr(Kin.HOUR, 0) > level.getGameTime(), "The Bear's Hour: the bear takes the hall");
    var r = wolf(test);
    Compact.award(r, Bloodline.BLOODMAW, Compact.GIVEN);
    r.getFoodData().setFoodLevel(2);
    Kin.tick(new net.neoforged.neoforge.event.tick.PlayerTickEvent.Post(r));
    test.assertTrue(r.getFoodData().getFoodLevel() >= 2, "The Lean Year does not starve the kin");
  }
}
