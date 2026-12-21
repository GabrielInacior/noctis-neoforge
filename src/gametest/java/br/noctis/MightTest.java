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
    test.assertTrue(Might.spellMult(1, 1) > 1 && Might.spellMult(100, 3) > Might.spellMult(1, 1) && Might.spellMult(100, 3) < 10 && Might.spellMult(-9, 0) == Might.spellMult(1, 1), "spell power is bounded and rises");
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
