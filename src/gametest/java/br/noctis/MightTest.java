package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.ai.attributes.Attributes;

/** The power fantasy (docs/MIGHT.md): formulas bounded and monotonic, the jump on turning, the path identities, and clean modifiers on a real player. */
final class MightTest {
  private MightTest() {}

  private static boolean finite(Might.Gift g) {
    for (double v : new double[] {g.dmg(), g.claw(), g.haste(), g.hp(), g.armor(), g.tough(), g.move(), g.regen(), g.ward(), g.crit(), g.critDmg(), g.steal(), g.reach(), g.night()})
      if (Double.isNaN(v) || Double.isInfinite(v) || v < 0) return false;
    return true;
  }

  /** Brings a body back as a login does: the transient modifiers are gone and the game has clamped health to the bare maximum. */
  private static void login(net.minecraft.server.level.ServerPlayer p) {
    for (var id : Might.IDS)
      for (var attr : new net.minecraft.core.Holder[] {Attributes.MAX_HEALTH, Attributes.ATTACK_DAMAGE, Attributes.ARMOR, Attributes.ARMOR_TOUGHNESS, Attributes.MOVEMENT_SPEED, Attributes.ATTACK_SPEED,
          Attributes.ENTITY_INTERACTION_RANGE, Attributes.STEP_HEIGHT, Attributes.JUMP_STRENGTH, Attributes.FALL_DAMAGE_MULTIPLIER}) {
        @SuppressWarnings("unchecked")
        var inst = p.getAttribute((net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute>) attr);
        if (inst != null) inst.removeModifier(net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", id));
      }
    p.setHealth(Math.min(p.getHealth(), p.getMaxHealth()));
    Might.unsettle(p);
  }

  /** A relog, a clone and a death: the gift is never healed for free, a level or stage still heals what it adds, a respawn is full. */
  private static int relog(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    put(p, "path", 2);
    put(p, "blevel", 100);
    Might.apply(p);
    double max = p.getMaxHealth();
    test.assertTrue(max > 60, "a level-100 werewolf has a great deal of health: " + max);
    p.setHealth((float) (max * .4));
    Might.remember(p);
    login(p);
    test.assertTrue(p.getMaxHealth() == 20 && p.getHealth() <= 20, "a login leaves the bare 20 health: " + p.getHealth());
    Might.remember(p);   // a disconnect before the first apply must keep what was saved, not the clamped 20
    Might.apply(p);
    test.assertTrue(p.getMaxHealth() == max, "the gift is back after a login");
    test.assertTrue(Math.abs(p.getHealth() - max * .4) < 1.5, "relog does not heal: back at 40 percent, got " + p.getHealth() + " of " + max);
    Might.apply(p);
    Might.apply(p);
    test.assertTrue(Math.abs(p.getHealth() - max * .4) < 1.5, "applying again still does not heal");
    // the same through a full cycle of the save: a second relog at a different fraction
    p.setHealth((float) (max * .85));
    Might.remember(p);
    login(p);
    Might.apply(p);
    test.assertTrue(Math.abs(p.getHealth() - max * .85) < 1.5, "relog at 85 percent: " + p.getHealth());
    // a level that adds hearts heals exactly what it adds
    put(p, "blevel", 50);
    Might.apply(p);
    p.setHealth((float) (p.getMaxHealth() * .5));
    double h0 = p.getHealth(), m0 = p.getMaxHealth();
    put(p, "blevel", 60);
    Might.apply(p);
    double gain = p.getMaxHealth() - m0;
    test.assertTrue(gain >= 4 && Math.abs(p.getHealth() - (h0 + gain)) < .01 && p.getHealth() < p.getMaxHealth() - 10, "a level heals the hearts it adds, not the bar: +" + gain + " -> " + p.getHealth() + " of " + p.getMaxHealth());
    // a stage heals what it adds
    put(p, "blevel", 100);
    Might.apply(p);
    p.setHealth((float) (p.getMaxHealth() * .5));
    double h1 = p.getHealth(), m1 = p.getMaxHealth();
    put(p, "trials", 1);
    Might.apply(p);
    test.assertTrue(p.getMaxHealth() >= m1 && Math.abs(p.getHealth() - (h1 + (p.getMaxHealth() - m1))) < .01, "a stage heals only the hearts it adds");
    // death forgets the fraction: the respawn is whole
    p.setHealth((float) (p.getMaxHealth() * .3));
    Might.remember(p);
    Might.forget(p);
    login(p);
    p.setHealth(p.getMaxHealth());   // a respawn is at full health of the bare body
    Might.apply(p);
    test.assertTrue(p.getHealth() >= p.getMaxHealth() - .01, "after a death the new body comes back with full health: " + p.getHealth() + " of " + p.getMaxHealth());
    // turning from a mortal is a full heal (first apply with no saved fraction)
    var q = test.makeMockServerPlayerInLevel();
    Might.apply(q);
    q.setHealth(10);
    put(q, "path", 1);
    put(q, "blevel", 1);
    Might.apply(q);
    test.assertTrue(q.getHealth() >= 10 + (q.getMaxHealth() - 20) - .01, "turning heals the new hearts");
    // a mortal has no fraction and nothing to restore
    put(q, "path", 0);
    Might.apply(q);
    Might.remember(q);
    test.assertTrue(!data(q).contains("hpf"), "a mortal keeps no health fraction");
    return 13;
  }

  /** The world around the player: a fair level for a group, difficulty, boss party and boss healing, and a speed that does not move while sprinting. */
  private static int world(GameTestHelper test) {
    test.assertTrue(Might.fairLevel(new int[] {40}, null) == 40 && Might.fairLevel(new int[] {1}, null) == 1 && Might.fairLevel(new int[0], null) == 0, "alone, the world rises to the player's own level");
    test.assertTrue(Might.fairLevel(new int[] {40, 40, 40}, null) == 40 && Might.fairLevel(new int[] {38, 40}, null) == 39, "a group of equals meets the world of its level");
    test.assertTrue(Might.fairLevel(new int[] {1, 40}, null) == 1 + Might.FAIR_MARGIN, "a level-1 friend beside a level-40 player meets level 11, not 40: " + Might.fairLevel(new int[] {1, 40}, null));
    test.assertTrue(Might.fairLevel(new int[] {20, 100}, new double[] {1, .5}) <= 20 + Might.FAIR_MARGIN && Might.fairLevel(new int[] {20, 100}, new double[] {1, .5}) >= 20, "never more than the margin above the lowest");
    for (int lo = 1; lo <= 100; lo += 9)
      for (int hi = lo; hi <= 100; hi += 11) {
        int f = Might.fairLevel(new int[] {lo, hi}, null);
        test.assertTrue(f >= lo && f <= hi && f <= lo + Might.FAIR_MARGIN, "fair level stays between the two and within the margin: " + lo + ", " + hi + " -> " + f);
        test.assertTrue(Might.fairLevel(new int[] {lo, hi, 1}, null) <= f, "adding a level-1 player never raises the world: " + lo + ", " + hi);
      }
    test.assertTrue(Might.difficultyEase(net.minecraft.world.Difficulty.PEACEFUL) == 0 && Might.difficultyEase(net.minecraft.world.Difficulty.EASY) == .75
        && Might.difficultyEase(net.minecraft.world.Difficulty.NORMAL) == 1 && Might.difficultyEase(net.minecraft.world.Difficulty.HARD) == 1, "difficulty eases the rise of the world: peaceful none, easy 75 percent, normal and hard all");
    var hp = new double[4];
    var diffs = net.minecraft.world.Difficulty.values();
    for (int i = 0; i < diffs.length; i++) {
      var z = net.minecraft.world.entity.EntityType.ZOMBIE.create(test.getLevel(), net.minecraft.world.entity.EntitySpawnReason.EVENT);
      Might.zoneBody(z, 30, 1.0, diffs[i]);
      hp[diffs[i].ordinal()] = z.getMaxHealth();
    }
    test.assertTrue(hp[net.minecraft.world.Difficulty.PEACEFUL.ordinal()] == 20 && hp[net.minecraft.world.Difficulty.EASY.ordinal()] > 20 && hp[net.minecraft.world.Difficulty.EASY.ordinal()] < hp[net.minecraft.world.Difficulty.NORMAL.ordinal()]
        && hp[net.minecraft.world.Difficulty.NORMAL.ordinal()] == hp[net.minecraft.world.Difficulty.HARD.ordinal()] && hp[net.minecraft.world.Difficulty.NORMAL.ordinal()] > 100, "a zombie at level 30 has 20 / easy / normal = hard health: " + java.util.Arrays.toString(hp));
    // elites: the lone-enemy fix. None up to the native cap, a growing share past it, and an elite is much bigger than a capped native
    test.assertTrue(Might.eliteChance(1) == 0 && Might.eliteChance(Might.NATIVE_CAP) == 0 && Might.eliteChance(100) == Might.ELITE_MAX_CHANCE && Might.eliteChance(500) == Might.ELITE_MAX_CHANCE, "elites start past the native cap and top out at " + Might.ELITE_MAX_CHANCE);
    for (int lv = 31; lv <= 100; lv++) test.assertTrue(Might.eliteChance(lv) >= Might.eliteChance(lv - 1), "the elite share never falls with the level: " + lv);
    var native30 = net.minecraft.world.entity.EntityType.ZOMBIE.create(test.getLevel(), net.minecraft.world.entity.EntitySpawnReason.EVENT);
    Might.zoneBody(native30, Might.NATIVE_CAP, 1.0, net.minecraft.world.Difficulty.NORMAL);
    var champion = net.minecraft.world.entity.EntityType.ZOMBIE.create(test.getLevel(), net.minecraft.world.entity.EntitySpawnReason.EVENT);
    Might.zoneBody(champion, Might.NATIVE_CAP, 1.0, net.minecraft.world.Difficulty.NORMAL);
    var lowLevelRoll = net.minecraft.world.entity.EntityType.ZOMBIE.create(test.getLevel(), net.minecraft.world.entity.EntitySpawnReason.EVENT);
    test.assertTrue(!Might.elite(lowLevelRoll, 20, 0.0) && !Might.elite(champion, 100, .999), "no elite below the cap or on a high roll");
    boolean made = Might.elite(champion, 100, 0.0);
    test.assertTrue(made && champion.getPersistentData().getIntOr("mightElite", 0) == 100 && champion.hasCustomName(), "a low roll at level 100 makes an elite");
    test.assertTrue(made && champion.getMaxHealth() > native30.getMaxHealth() * 3 && !Might.elite(champion, 100, 0.0), "an elite has several times the health of a capped native and cannot be made twice: " + champion.getMaxHealth() + " vs " + native30.getMaxHealth());
    test.assertTrue(Might.artGear(1) == 1.25 && Math.abs(Might.artGear(100) - 1.8) < 1e-9 && Might.artGear(500) == Might.artGear(100) && Might.artGear(55) > Might.artGear(40) && Might.artGear(0) == Might.artGear(1), "arts follow the gear tier: x1.25 to x1.8, clamped");
    // the energy a blow feeds the arts (Might.FLOW_HIT): pact, level, gear
    for (int pact = 1; pact <= 3; pact++) {
      double prev = Double.MAX_VALUE;
      for (int lv = 1; lv <= 100; lv += 3) {
        double f = Might.hitEnergy(pact, lv);
        test.assertTrue(f > 0 && f <= 8 && Math.abs(Might.hitEnergy(pact, lv) - Might.hitEnergy(pact, lv + 1)) < 4, "a blow feeds the arts a sane amount: pact " + pact + " level " + lv + " " + f);
        test.assertTrue(Might.blowEnergy(pact, lv, 0) == f * Might.FLOW_BARE && Might.blowEnergy(pact, lv, 99) == f && Might.blowEnergy(pact, lv, .4) >= Might.blowEnergy(pact, lv, 0) && Might.blowEnergy(pact, lv, -5) == Might.blowEnergy(pact, lv, 0), "gear fills the blow's energy from the bare share up to the table: pact " + pact + " level " + lv);
      }
    }
    test.assertTrue(Might.hitEnergy(0, 50) == 0 && Might.hitEnergy(9, 50) == 0 && Might.blowEnergy(0, 50, 3) == 0, "no pact, no flow");
    test.assertTrue(Might.hitEnergy(2, 10) > Might.hitEnergy(3, 10) && Might.hitEnergy(3, 1) > Might.hitEnergy(3, 100) && Might.hitEnergy(2, 100) < Might.hitEnergy(2, 10), "the werewolf feeds on its blows most and the flow eases as the arts and the gear grow");
    // the per-hit floor of Spellcraft.hit grows with the caster and stays under a quarter of a boss bar
    test.assertTrue(Spellcraft.hitFloor(1f) == Spellcraft.HIT_FLOOR && Spellcraft.hitFloor(2f) == Spellcraft.HIT_FLOOR && Spellcraft.hitFloor(8f) == Spellcraft.HIT_FLOOR * 4 && Spellcraft.hitFloor(1000f) == Spellcraft.HIT_FLOOR * 5 && Spellcraft.hitFloor(1000f) < 1024 * Spellcraft.HIT_SHARE, "the hit floor follows the multiplier and has a ceiling under a quarter of a bar");
    test.assertTrue(Might.partyFactor(1) == 1 && Might.partyFactor(0) == 1 && Math.abs(Might.partyFactor(2) - 1.6) < 1e-9 && Might.partyFactor(5) == Might.partyFactor(50) && Might.partyFactor(5) > Might.partyFactor(4), "a boss gets more health for each other fighter, up to five");
    test.assertTrue(Might.healAmount(8, 58750) <= 1.03f && Might.healAmount(8, 58750) > 0 && Might.healAmount(8, 1024) == 8 && Might.healAmount(8, 400) == 8 && Might.healAmount(.5f, 58750) == .5f, "a virtual-health boss heals a thousandth of its bar at most, others as they are");
    var boss = net.minecraft.world.entity.EntityType.ZOMBIE.create(test.getLevel(), net.minecraft.world.entity.EntitySpawnReason.EVENT);
    boss.getPersistentData().putInt("virtualHp", 40000);
    boss.setHealth(5);
    Might.healBoss(boss, 8);
    test.assertTrue(boss.getHealth() <= 5 + 1.03f, "healBoss on a virtual-health body heals a sliver: " + boss.getHealth());
    // the speed shown is the mod's: it does not move while sprinting or under a potion
    var p = test.makeMockServerPlayerInLevel();
    put(p, "path", 1);
    put(p, "blevel", 100);
    Might.apply(p);
    int still = Might.stridePercent(p);
    double raw = p.getAttributeValue(Attributes.MOVEMENT_SPEED);
    p.setSprinting(true);
    test.assertTrue(p.getAttributeValue(Attributes.MOVEMENT_SPEED) > raw * 1.2, "sprinting raises the real speed (the test is meaningful)");
    test.assertTrue(Might.stridePercent(p) == still, "the Build panel speed does not change while sprinting: " + still + " vs " + Might.stridePercent(p));
    p.setSprinting(false);
    test.assertTrue(still > 100 && still < 160, "a level-100 vampire strides at 100 to 160 percent of a mortal, no sprint: " + still);
    put(p, "path", 0);
    Might.apply(p);
    test.assertTrue(Might.stridePercent(p) == 100, "a mortal strides at 100 percent");
    return 22 + 75;
  }

  static void run(GameTestHelper test) {
    int checks = 0;
    // pure formulas: bounded, finite and never falling as the level or the stage rises
    for (int pact = 1; pact <= 3; pact++) {
      var prev = Might.gift(pact, 1, 1);
      test.assertTrue(finite(prev), "gift is finite at level 1, pact " + pact);
      for (int level = 2; level <= Might.MAX_LEVEL; level++) {
        var g = Might.gift(pact, level, level >= STAGE_3 ? 3 : level >= STAGE_2 ? 2 : 1);
        var before = Might.gift(pact, level - 1, level >= STAGE_3 ? 3 : level >= STAGE_2 ? 2 : 1);
        test.assertTrue(finite(g), "gift is finite and positive: pact " + pact + " level " + level);
        test.assertTrue(g.dmg() >= before.dmg() && g.hp() >= before.hp() && g.armor() >= before.armor() && g.regen() >= before.regen() && g.ward() >= before.ward(),
            "the gift never falls with the level: pact " + pact + " level " + level);
        test.assertTrue(g.move() <= Might.CAP_MOVE && g.ward() <= Might.CAP_WARD && g.haste() <= Might.CAP_HASTE && g.crit() <= Might.CAP_CRIT && g.steal() <= Might.CAP_STEAL && g.reach() <= Might.CAP_REACH,
            "the caps hold: pact " + pact + " level " + level);
        checks += 3;
      }
      test.assertTrue(Might.gift(pact, 50, 3).dmg() > Might.gift(pact, 50, 1).dmg() && Might.gift(pact, 50, 3).hp() > Might.gift(pact, 50, 1).hp(), "a higher stage adds on top of the level");
      test.assertTrue(finite(Might.gift(pact, -5, 0)) && finite(Might.gift(pact, 1_000_000, 99)), "out of range levels and stages are clamped");
      test.assertTrue(Might.gift(pact, 1, 1).dmg() >= .4 && Might.gift(pact, 1, 1).hp() >= 8, "turning is an immediate, obvious jump: pact " + pact);
      checks += 3;
    }
    test.assertTrue(finite(Might.gift(0, 5, 1)) && Might.gift(0, 5, 1).dmg() == 0 && Might.gift(9, 5, 1).hp() == 0, "no pact, no gift");
    // path identity
    var v = Might.gift(1, 30, 3);
    var w = Might.gift(2, 30, 3);
    var h = Might.gift(3, 30, 3);
    test.assertTrue(v.move() > w.move() && v.move() > h.move() && v.steal() > 0 && w.steal() == 0 && h.steal() == 0 && v.night() > 0, "the vampire is quick, drinks and is strong at night");
    test.assertTrue(w.dmg() > v.dmg() && w.dmg() > h.dmg() && w.hp() > v.hp() && w.hp() > h.hp() && w.claw() > v.claw() && w.regen() > v.regen() && w.regen() > h.regen(), "the werewolf is raw damage, health, claws and regeneration");
    test.assertTrue(h.reach() > 0 && v.reach() == 0 && w.reach() == 0 && h.crit() > v.crit() && h.crit() > w.crit() && h.ward() > v.ward() && h.armor() > w.armor() && h.armor() > v.armor(), "the hunter has reach, critical strikes, ward and thick skin");
    checks += 4;
    // the rating: monotonic in every stat, bounded, tiers and readings in order
    var base = new Might.Stats(20, 7, 1.6, 15, 0, 0, 0, 0, 0, 0);
    int pl = Might.rating(base);
    test.assertTrue(pl > 800 && pl < 1300, "a mortal in iron is about a thousand: " + pl);
    test.assertTrue(Might.rating(new Might.Stats(40, 7, 1.6, 15, 0, 0, 0, 0, 0, 0)) > pl && Might.rating(new Might.Stats(20, 14, 1.6, 15, 0, 0, 0, 0, 0, 0)) > pl
        && Might.rating(new Might.Stats(20, 7, 3.2, 15, 0, 0, 0, 0, 0, 0)) > pl && Might.rating(new Might.Stats(20, 7, 1.6, 25, 0, 0, 0, 0, 0, 0)) > pl
        && Might.rating(new Might.Stats(20, 7, 1.6, 15, 0, 0, 0, 0, 0, .3)) > pl, "health, damage, speed of the blade, armour and ward all raise the rating");
    test.assertTrue(Might.rating(new Might.Stats(Double.MAX_VALUE, Double.MAX_VALUE, 99, 1e9, 1e9, 9, 9, 9, 1e9, 9)) >= 0 && Might.rating(new Might.Stats(0, 0, 0, -5, -5, -1, -1, -1, -1, -1)) == 0
        && Might.rating(new Might.Stats(Double.POSITIVE_INFINITY, 1, 1, 0, 0, 0, 0, 0, 0, 0)) >= 0, "the rating is bounded and never negative or overflowing");
    for (int i = 1; i < Might.TIER_AT.length; i++) test.assertTrue(Might.TIER_AT[i] > Might.TIER_AT[i - 1], "tiers rise");
    test.assertTrue(Might.tier(0) == 0 && Might.tier(Might.TIER_AT[3]) == 3 && Might.tier(Integer.MAX_VALUE) == Might.TIER_AT.length - 1, "tier by threshold");
    test.assertTrue(Might.threat(1000, 0) == 0 && Might.threat(1000, 100) == 0 && Might.threat(1000, 300) == 1 && Might.threat(1000, 1000) == 2 && Might.threat(1000, 1800) == 3 && Might.threat(1000, 5000) == 4, "the threat reading in order");
    checks += 8 + Might.TIER_AT.length;
    // the world rises monotonically and never under one; easing pulls toward one
    double ph = 1, pd = 1;
    for (int level = 1; level <= Might.MAX_LEVEL; level++) {
      var z = Might.zone(level, 1);
      test.assertTrue(z[0] >= ph && z[1] >= pd && z[0] >= 1 && z[1] >= 1 && z[0] < 1000 && z[1] < 1000, "the zone rises with the level: " + level);
      var e = Might.zone(level, .5);
      test.assertTrue(e[0] <= z[0] && e[0] >= 1 && e[1] <= z[1], "easing pulls toward one");
      ph = z[0];
      pd = z[1];
      checks += 2;
    }
    test.assertTrue(Might.zone(0, 1)[0] == 1 && Might.zone(5000, 1)[0] == Might.zone(100, 1)[0], "out of range levels are clamped");
    for (int pact = 1; pact <= 3; pact++)
      test.assertTrue(Might.spellMult(pact, 1, 1) > 1 && Might.spellMult(pact, 100, 3) > Might.spellMult(pact, 1, 1) && Might.spellMult(pact, 100, 3) < 10 && Might.spellMult(pact, -9, 0) == Might.spellMult(pact, 1, 1), "spell power is bounded and rises: pact " + pact);
    test.assertTrue(Might.spellMult(0, 50, 2) == 1 && Might.spellMult(7, 50, 2) == 1, "no pact, no spell power");
    test.assertTrue(Math.abs(Might.spellMult(2, 40, 3) - (1 + Might.gift(2, 40, 3).dmg()) * Might.artGear(40)) < 1e-12 && Might.spellMult(2, 100, 3) > Might.spellMult(3, 100, 3), "spell power is the pact's own melee multiplier times the art tier: the werewolf's claws raise its arts above the hunter's");
    checks += 2;
    // a real player: modifiers appear with a pact, grow with the level, never stack, and go cleanly
    var p = test.makeMockServerPlayerInLevel();
    double hp0 = p.getMaxHealth(), dmg0 = p.getAttributeValue(Attributes.ATTACK_DAMAGE), arm0 = p.getAttributeValue(Attributes.ARMOR), spd0 = p.getAttributeValue(Attributes.MOVEMENT_SPEED);
    Might.apply(p);
    test.assertTrue(p.getMaxHealth() == hp0 && p.getAttributeValue(Attributes.ATTACK_DAMAGE) == dmg0, "a mortal stays vanilla");
    test.assertTrue(Might.spellMult(p) == 1f, "a mortal's spell multiplier is exactly one");
    put(p, "path", 2);
    put(p, "blevel", 1);
    Might.apply(p);
    // night strength and the werewolf's rage are for the blade only: a spell (indirect magic dealt by the player) is scaled once, by spellMult
    p.setHealth(1f);
    var victim = net.minecraft.world.entity.EntityType.ZOMBIE.create(test.getLevel(), net.minecraft.world.entity.EntitySpawnReason.EVENT);
    var blade = new net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent(victim, new net.neoforged.neoforge.common.damagesource.DamageContainer(p.damageSources().playerAttack(p), 10f));
    Might.outgoing(blade);
    var spell = new net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent(victim, new net.neoforged.neoforge.common.damagesource.DamageContainer(p.damageSources().indirectMagic(p, p), 10f));
    Might.outgoing(spell);
    test.assertTrue(blade.getAmount() > 10.9f && spell.getAmount() == 10f, "a wounded werewolf's rage is on the blade (" + blade.getAmount() + ") and not on a spell (" + spell.getAmount() + ")");
    checks += 1;
    p.setHealth(p.getMaxHealth());
    double hp1 = p.getMaxHealth(), dmg1 = p.getAttributeValue(Attributes.ATTACK_DAMAGE), arm1 = p.getAttributeValue(Attributes.ARMOR);
    test.assertTrue(hp1 >= hp0 + 12 && dmg1 >= dmg0 * 1.5 + 2 && arm1 > arm0 && p.getAttributeValue(Attributes.MOVEMENT_SPEED) > spd0, "turning into a werewolf is a jump: " + hp0 + " -> " + hp1 + ", " + dmg0 + " -> " + dmg1);
    test.assertTrue(p.getHealth() >= p.getMaxHealth() - .01, "the new hearts arrive full");
    Might.apply(p);
    Might.apply(p);
    test.assertTrue(p.getMaxHealth() == hp1 && p.getAttributeValue(Attributes.ATTACK_DAMAGE) == dmg1, "applying again does not stack (relog, clone, dimension change)");
    int pl1 = Might.powerLevel(p);
    put(p, "blevel", 40);
    Might.apply(p);
    test.assertTrue(p.getMaxHealth() > hp1 + 10 && p.getAttributeValue(Attributes.ATTACK_DAMAGE) > dmg1 * 1.15 && Might.powerLevel(p) > pl1, "a higher level is visibly stronger: " + dmg1 + " -> " + p.getAttributeValue(Attributes.ATTACK_DAMAGE));
    int pl40 = Might.powerLevel(p);
    put(p, "blevel", 100);
    Might.apply(p);
    test.assertTrue(p.getMaxHealth() < 400 && p.getAttributeValue(Attributes.ATTACK_DAMAGE) < 100 && p.getAttributeValue(Attributes.MOVEMENT_SPEED) < spd0 * 1.5, "the cap stays inside sane numbers");
    test.assertTrue(Might.powerLevel(p) > pl40 && pl40 > pl1 && Might.powerLevel(p) > pl * 3, "the number rises with the level and the cap is worth many times a mortal: " + pl1 + ", " + pl40 + ", " + Might.powerLevel(p));
    int tier = Might.tier(p);
    test.assertTrue(tier >= 1, "a level-100 werewolf with no Web and no gear is at least Awakened, got " + tier);
    put(p, "path", 0);
    Might.apply(p);
    test.assertTrue(p.getMaxHealth() == hp0 && p.getAttributeValue(Attributes.ATTACK_DAMAGE) == dmg0 && p.getAttributeValue(Attributes.ARMOR) == arm0
        && p.getAttributeValue(Attributes.MOVEMENT_SPEED) == spd0, "erasing the pact removes every modifier");
    for (var id : Might.IDS) {
      for (var attr : new net.minecraft.core.Holder[] {Attributes.MAX_HEALTH, Attributes.ATTACK_DAMAGE, Attributes.ARMOR, Attributes.ARMOR_TOUGHNESS, Attributes.MOVEMENT_SPEED, Attributes.ATTACK_SPEED,
          Attributes.ENTITY_INTERACTION_RANGE, Attributes.STEP_HEIGHT, Attributes.JUMP_STRENGTH, Attributes.FALL_DAMAGE_MULTIPLIER}) {
        @SuppressWarnings("unchecked")
        var inst = p.getAttribute((net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute>) attr);
        test.assertTrue(inst == null || inst.getModifier(net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", id)) == null, "modifier " + id + " is gone");
      }
    }
    checks += 14;
    checks += relog(test);
    checks += world(test);
    // the payload round-trips
    var pulse = new MightNet.Pulse(40, 12345, 3, 87, 520, 192, 112, 18, 9, 5, 12, 77, 9000, 3);
    var buf = new net.minecraft.network.FriendlyByteBuf(io.netty.buffer.Unpooled.buffer());
    MightNet.Pulse.CODEC.encode(buf, pulse);
    test.assertTrue(MightNet.Pulse.CODEC.decode(buf).equals(pulse), "the Might pulse survives the codec");
    var none = new MightNet.Pulse(1, 0, 0, 20, 10, 400, 100, 0, 0, 0, 0, -1, 0, 0);
    var buf2 = new net.minecraft.network.FriendlyByteBuf(io.netty.buffer.Unpooled.buffer());
    MightNet.Pulse.CODEC.encode(buf2, none);
    test.assertTrue(MightNet.Pulse.CODEC.decode(buf2).equals(none), "a pulse with no target survives the codec");
    checks += 2;
    System.out.println("NOCTIS MIGHT " + checks + " checks passed");
  }
}
