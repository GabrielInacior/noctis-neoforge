package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * Spells and powers anywhere (docs/POWERS.md): every innate power and every art that used to need a target casts with nothing in
 * sight, spends its cost and keeps its cooldown; friends are never hurt; the power hook scales damage; combos pay; the queues stay
 * bounded; the particle budget holds. Every cast with no target must also SHOW something: particles, props, cues, fields, flights,
 * runes, queued releases, effects or movement are counted, not just "it ran and spent its cost".
 */
final class SpellTest {
  private SpellTest() {}

  private static LivingEntity zombie(GameTestHelper test, net.minecraft.server.level.ServerPlayer p, double ahead) {
    var z = EntityType.ZOMBIE.create(test.getLevel(), EntitySpawnReason.TRIGGERED);
    z.snapTo(p.getX() + p.getLookAngle().x * ahead, p.getY(), p.getZ() + p.getLookAngle().z * ahead, 0, 0);
    z.setNoAi(true);
    z.setNoGravity(true);
    z.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).setBaseValue(400);
    z.setHealth(400);
    test.getLevel().addFreshEntity(z);
    return z;
  }

  /** Damage one hit deals to a fresh creature (health reset so nothing depends on how hurt it already is). */
  /**
   * Damage of one spell hit. Might and the Blood Web give a bound player a random critical chance, and a critical only ever raises the blow:
   * the smallest of several samples is the non-critical hit, so the ratios below do not depend on luck.
   */
  private static float dealt(net.minecraft.server.level.ServerPlayer p, LivingEntity foe, Spellcraft.Element el) {
    return dealt(p, foe, el, null);
  }

  /** As {@link #dealt(net.minecraft.server.level.ServerPlayer, LivingEntity, Spellcraft.Element)}, with a status set up before every sample (combos spend their status). */
  private static float dealt(net.minecraft.server.level.ServerPlayer p, LivingEntity foe, Spellcraft.Element el, Runnable setup) {
    float least = Float.MAX_VALUE;
    for (int i = 0; i < 14; i++) {
      if (setup != null) setup.run();
      foe.setHealth(foe.getMaxHealth());
      foe.invulnerableTime = 0;
      Spellcraft.clearGates();
      float before = foe.getHealth();
      Spellcraft.hit(p, foe, 10, el);
      least = Math.min(least, before - foe.getHealth());
    }
    return least;
  }

  /** Damage of one cast of a bloodline's signature art on {@code foe} (the smallest of several samples: a critical only ever raises the blow). */
  private static float artHit(net.minecraft.server.level.ServerPlayer p, LivingEntity foe, int line) {
    float least = Float.MAX_VALUE;
    for (int i = 0; i < 10; i++) {
      foe.setHealth(foe.getMaxHealth());
      foe.invulnerableTime = 0;
      foe.removeAllEffects();
      foe.clearFire();
      Spellcraft.clearGates();
      float before = foe.getHealth();
      Bloodline.art(p, line, 1);
      least = Math.min(least, before - foe.getHealth());
    }
    return least;
  }

  /** The base damage of an arrow (a private field of the vanilla class: read through reflection, the test only needs the number). */
  private static double baseDamage(net.minecraft.world.entity.projectile.arrow.AbstractArrow arrow) {
    try {
      var f = net.minecraft.world.entity.projectile.arrow.AbstractArrow.class.getDeclaredField("baseDamage");
      f.setAccessible(true);
      return f.getDouble(arrow);
    } catch (ReflectiveOperationException e) {
      return -1;
    }
  }

  private static void clean(GameTestHelper test, net.minecraft.server.level.ServerPlayer p) {
    test.getLevel().getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(60), e -> e != p && !(e instanceof net.minecraft.server.level.ServerPlayer)).forEach(e -> e.discard());
    test.getLevel().getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
    ArtFx.later.clear();
    ArtFx.follows.clear();
    ArtFx.armed.clear();
    Spellcraft.zones.clear();
    Spellcraft.traps.clear();
    Spellcraft.waves.clear();
    SpellKit.clear();
    Spellcraft.clearGates();
  }

  /** What a cast showed over some ticks. */
  record Seen(int particles, int props, int cues, int structure, int effects, double moved, float absorb, int hurt) {
    boolean visible() {
      return particles >= 8 && (props + cues + structure + effects + hurt > 0 || moved > .5 || absorb > 0);
    }

    public String toString() {
      return "particles " + particles + ", props " + props + ", cues " + cues + ", fields/flights/runes/releases " + structure + ", effects " + effects + ", moved " + (int) (moved * 10) / 10.0 + ", absorption " + absorb + ", hurt " + hurt;
    }
  }

  private static int props(net.minecraft.server.level.ServerLevel level, net.minecraft.server.level.ServerPlayer p) {
    return level.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).size();
  }

  /** Runs {@code cast}, then {@code ticks} server ticks of the spell runtime, and counts everything that appeared (particles per tick come from the budget counters). */
  private static Seen watch(GameTestHelper test, net.minecraft.server.level.ServerPlayer p, LivingEntity dummy, int ticks, Runnable cast) {
    var level = test.getLevel();
    SpellKit.newTick();
    long cues0 = ArtFx.cues;
    var start = p.position();
    int eff0 = p.getActiveEffects().size();
    int props0 = props(level, p);
    float hp0 = dummy == null ? 0 : dummy.getHealth();
    cast.run();
    int particles = 0, cues = 0, structure = 0, props = 0;
    for (int k = 0; k <= ticks; k++) {
      particles += SpellKit.tickSent;
      cues += SpellKit.tickCues;
      structure = Math.max(structure, SpellKit.FIELDS.size() + SpellKit.FLIGHTS.size() + SpellKit.SNARES.size() + SpellKit.LATER.size());
      props = Math.max(props, props(level, p) - props0);
      SpellKit.newTick();
      SpellKit.step(level.getServer());
    }
    particles += SpellKit.tickSent;
    cues += (int) (ArtFx.cues - cues0);
    int hurt = dummy != null && dummy.getHealth() < hp0 ? 1 : 0;
    return new Seen(particles, props, cues, structure, p.getActiveEffects().size() - eff0, p.position().distanceTo(start), p.getAbsorptionAmount(), hurt);
  }

  private static void ready(net.minecraft.server.level.ServerPlayer p, int pact) {
    put(p, "blevel", 60);
    put(p, "path", pact);
    put(p, "line", Bloodline.linesOf(pact)[0] + 1);
    put(p, "tree", 0xFFFFF);
    for (int i = 0; i < 5; i++) data(p).remove("cast" + i);
    data(p).remove("lock");
    put(p, "power", cap(p));
  }

  /** Where the foe must stand for each innate power to reach it (ground spells land at the crosshair, the rest fly ahead). */
  private static Vec3 spot(net.minecraft.server.level.ServerPlayer p, int pact, int slot) {
    if (pact == 1 && slot == 2) return SpellKit.ground(p, 18);
    if (pact == 2 && slot == 4) return SpellKit.ground(p, 14);
    if (pact == 3 && slot == 4) return SpellKit.ground(p, 24);
    return p.position().add(p.getLookAngle().x * 3, 0, p.getLookAngle().z * 3);
  }

  static void run(GameTestHelper test) {
    var level = test.getLevel();
    var p = test.makeMockServerPlayerInLevel();
    var home = p.position();
    for (int cx = -1; cx <= 3; cx++) for (int cz = -1; cz <= 3; cz++) level.setChunkForced(((int) home.x >> 4) + cx, ((int) home.z >> 4) + cz, true);
    put(p, "blevel", 60);
    int checks = 0;
    test.assertTrue(Spellcraft.powerMult(p) == 1f, "no hook means a multiplier of 1");
    // 1. Every innate power casts with nothing in sight, spends its cost, keeps its cooldown AND shows something.
    var shown = new StringBuilder();
    for (int pact = 1; pact <= 3; pact++) {
      for (int slot = 0; slot < 5; slot++) {
        p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
        clean(test, p);
        ready(p, pact);
        int full = get(p, "power");
        final int sl = slot;
        var seen = watch(test, p, null, 40, () -> Powers.cast(p, sl));
        int spent = full - get(p, "power");
        test.assertTrue(spent > 0 && spent <= Powers.COST[slot], "Power " + pact + ":" + slot + " spends its energy with no target in sight, spent " + spent);
        test.assertTrue(active(p, "cast" + slot), "Power " + pact + ":" + slot + " starts its cooldown");
        test.assertTrue(seen.visible(), "Power " + pact + ":" + slot + " shows an effect with no target in sight: " + seen);
        if (pact < 3 && slot == 3) test.assertTrue(seen.absorb() >= 4, "Power " + pact + ":" + slot + " really gives absorption (the plain setter is clamped to 0 by max_absorption): " + seen.absorb());
        test.assertTrue(SpellKit.peakParticles <= SpellKit.TICK_PARTICLES, "Power " + pact + ":" + slot + " stays inside the particle budget: " + SpellKit.peakParticles);
        shown.append(pact).append(':').append(slot).append(" -> ").append(seen).append('\n');
        data(p).remove("lock");
        Powers.cast(p, slot);
        test.assertTrue(full - get(p, "power") == spent, "Power " + pact + ":" + slot + " cannot be cast again before its cooldown");
        checks += 5;
      }
    }
    System.out.println("NOCTIS SPELLS what each power shows with no target:\n" + shown);
    // 2. With a monster in front each power works end to end: the foe is hurt, marked or revealed, not only "energy was spent".
    String[] why = new String[15];
    int hurtCount = 0;
    for (int pact = 1; pact <= 3; pact++) {
      for (int slot = 0; slot < 5; slot++) {
        p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
        clean(test, p);
        ready(p, pact);
        var at = spot(p, pact, slot);
        var z = EntityType.ZOMBIE.create(level, EntitySpawnReason.TRIGGERED);
        z.snapTo(at.x, at.y, at.z, 0, 0);
        z.setNoAi(true);
        z.setNoGravity(true);
        z.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).setBaseValue(400);
        z.setHealth(400);
        level.addFreshEntity(z);
        final int sl = slot;
        float hp0 = z.getHealth();
        var seen = watch(test, p, z, 40, () -> Powers.cast(p, sl));
        boolean marked = z.hasEffect(net.minecraft.world.effect.MobEffects.GLOWING) || z.hasEffect(net.minecraft.world.effect.MobEffects.SLOWNESS);
        // iron hide and the crimson ward are shields; wind step arms a snare that waits for the foe; pounce lands only if the mock body falls: those show on the caster
        boolean selfOnly = pact == 2 && slot == 3 || pact == 1 && slot == 3 || pact == 3 && slot == 1 || pact == 2 && slot == 1;
        if (!selfOnly) test.assertTrue(z.getHealth() < hp0 || marked, "Power " + pact + ":" + slot + " affects the zombie it was aimed at: " + hp0 + " -> " + z.getHealth() + " (" + seen + ")");
        if (z.getHealth() < hp0) hurtCount++;
        checks++;
      }
    }
    test.assertTrue(hurtCount >= 9, "most powers hurt a foe in their path: " + hurtCount + " of 15");
    // 3. Arts that used to refuse a cast with no target now always cast, and every one of them shows something.
    clean(test, p);
    int noTarget = 0, weak = 0;
    var weakNames = new StringBuilder();
    for (int pact = 1; pact <= 3; pact++) {
      for (var a : Arts.ALL) {
        boolean needsTarget = a.line() < 0 ? java.util.Set.of("blood_puppet", "exsanguinate", "maul", "stormcaller", "rend", "hunters_mark", "grapple", "net_launcher").contains(a.id()) : false;
        if (a.line() >= 0) {
          var sp = Spellcraft.of(a.id());
          needsTarget = sp.shape() == Spellcraft.Shape.TARGET || sp.shape() == Spellcraft.Shape.BOLT || sp.shape() == Spellcraft.Shape.LANCE || sp.shape() == Spellcraft.Shape.CHAIN;
        }
        if (!needsTarget || a.pact() != pact) continue;
        p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
        clean(test, p);
        ready(p, pact);
        data(p).remove("lock");
        boolean[] cast = {false};
        var seen = watch(test, p, null, 14, () -> cast[0] = Arts.cast(p, a));
        test.assertTrue(cast[0], "Art " + a.id() + " casts with nothing in sight");
        // an art must show a spell: particles, props, a cue, a rune, a flight, an effect on the caster or a dash
        boolean shows = seen.particles() >= 4 || seen.props() + seen.cues() + seen.structure() + seen.effects() > 0 || seen.moved() > .5;
        test.assertTrue(shows, "Art " + a.id() + " shows an effect with no target in sight: " + seen);
        if (seen.particles() < 8 && seen.props() == 0) {
          weak++;
          weakNames.append(a.id()).append(' ');
        }
        noTarget++;
      }
    }
    test.assertTrue(noTarget >= 40, "Targetless arts checked: " + noTarget);
    test.assertTrue(weak <= 4, "arts whose targetless cast is only a handful of particles: " + weak + " (" + weakNames + ")");
    System.out.println("NOCTIS SPELLS targetless arts checked " + noTarget + ", thin ones (" + weak + "): " + weakNames);
    checks += noTarget * 2 + 2;
    // 4. Friend and foe through the one damage method.
    p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
    clean(test, p);
    var foe = zombie(test, p, 2);
    float before = foe.getHealth();
    test.assertTrue(Spellcraft.hit(p, foe, 10, Spellcraft.Element.PHYS), "a monster is hurt");
    float plain = before - foe.getHealth();
    float magic = dealt(p, foe, Spellcraft.Element.ARCANE);
    float phys = dealt(p, foe, Spellcraft.Element.PHYS);
    test.assertTrue(plain > 0 && phys / magic > .9f && phys / magic <= 1.001f, "a zombie's armour trims a physical spell a little and a magic one not at all: " + phys + " vs " + magic);
    var wolf = EntityType.WOLF.create(level, EntitySpawnReason.TRIGGERED);
    wolf.snapTo(p.getX(), p.getY(), p.getZ() + 1, 0, 0);
    wolf.setNoGravity(true);
    wolf.tame(p);
    level.addFreshEntity(wolf);
    float wolfHealth = wolf.getHealth();
    test.assertTrue(!Spellcraft.hit(p, wolf, 10, Spellcraft.Element.PHYS) && wolf.getHealth() == wolfHealth, "a tamed wolf is never hurt");
    var thrall = zombie(test, p, 4);
    thrall.getPersistentData().putLong("noctisPuppet", level.getGameTime() + 400);
    thrall.getPersistentData().putString("noctisPuppetOwner", p.getStringUUID());
    test.assertTrue(!Spellcraft.hit(p, thrall, 10, Spellcraft.Element.PHYS), "the caster's own thrall is never hurt");
    var villager = EntityType.VILLAGER.create(level, EntitySpawnReason.TRIGGERED);
    villager.snapTo(p.getX() + 2, p.getY(), p.getZ(), 0, 0);
    villager.setNoGravity(true);
    level.addFreshEntity(villager);
    test.assertTrue(!Spellcraft.hit(p, villager, 10, Spellcraft.Element.PHYS), "townsfolk are never hurt");
    var other = test.makeMockServerPlayerInLevel();
    test.assertTrue(!Spellcraft.hit(p, other, 10, Spellcraft.Element.PHYS), "other players are never hurt by spells");
    test.assertTrue(!Spellcraft.hit(p, p, 10, Spellcraft.Element.PHYS), "the caster is never hurt");
    int around = SpellKit.foes(p, p.position(), 20, 24).size();
    test.assertTrue(around >= 1 && SpellKit.foes(p, p.position(), 20, 24).stream().noneMatch(e -> e == wolf || e == villager || e == thrall || e == p || e == other), "area searches skip friends: " + around);
    // PvP is off unless the server enables it AND both are flagged duellists
    try {
      Config.spellPvpTest = true;
      test.assertTrue(!Spellcraft.foe(p, other), "with spellPvp on but nobody flagged, players are still safe");
      Spellcraft.duel(p, 200);
      test.assertTrue(!Spellcraft.foe(p, other), "one flagged duellist is not enough");
      Spellcraft.duel(other, 200);
      test.assertTrue(Spellcraft.foe(p, other) == p.canHarmPlayer(other), "two flagged duellists follow vanilla PvP rules");
      Config.spellPvpTest = false;
      test.assertTrue(!Spellcraft.foe(p, other), "with spellPvp off, flagged duellists are still safe");
    } finally {
      Config.spellPvpTest = null;
      p.getPersistentData().remove("noctisDuel");
      other.getPersistentData().remove("noctisDuel");
    }
    checks += 14;
    // 5. The power hook, in one place (and nothing else scales: no Blood Level multiplier).
    // The game installs Might.spellMult at startup; the numbers below are measured with no hook, then restored at the end of the test.
    final var productionHook = Spellcraft.powerHook;
    Spellcraft.powerHook = null;
    put(p, "blevel", 1);
    float base = dealt(p, foe, Spellcraft.Element.PHYS);
    put(p, "blevel", 100);
    float lvl100 = dealt(p, foe, Spellcraft.Element.PHYS);
    test.assertTrue(Math.abs(lvl100 / base - 1) < .06, "Blood Level does not scale spell damage by itself (the hook owns growth): " + base + " vs " + lvl100);
    put(p, "blevel", 60);
    // the Blood Web adds a small flat bonus on the hit event (Art Power): measure it once so the combo ratios below are about the spell only
    float flat = dealt(p, foe, Spellcraft.Element.ARCANE) - 10;
    float base60 = dealt(p, foe, Spellcraft.Element.PHYS); // same level as the doubled hit: Might and the Blood Web add level-based terms of their own
    Spellcraft.powerHook = x -> 2.0;
    float doubled;
    try {
      test.assertTrue(Spellcraft.powerMult(p) == 2f, "the hook is read");
      doubled = dealt(p, foe, Spellcraft.Element.PHYS);
    } finally {
      Spellcraft.powerHook = null;
    }
    test.assertTrue((doubled - flat) / (base60 - flat) > 1.8 && (doubled - flat) / (base60 - flat) < 2.2, "a 2.0 power hook about doubles damage (armour is a little less than linear): " + base60 + " -> " + doubled + " (flat " + flat + ")");
    Spellcraft.powerHook = x -> Double.NaN;
    test.assertTrue(Spellcraft.powerMult(p) == 1f, "a bad hook falls back to 1");
    Spellcraft.powerHook = null;
    checks += 4;
    // 6. Combos: a bleeding foe cauterised by fire, a frozen one shattered, a shrouded one drained. Tight bands around the designed numbers.
    float fire = dealt(p, foe, Spellcraft.Element.FIRE);
    float cauterised = dealt(p, foe, Spellcraft.Element.FIRE, () -> foe.getPersistentData().putLong("noctisBleed", level.getGameTime() + 100));
    test.assertTrue((cauterised - flat) / (fire - flat) > 1.25 && (cauterised - flat) / (fire - flat) < 1.35, "fire on a bleeding foe pays x1.3: " + fire + " -> " + cauterised);
    foe.extinguishFire();
    float heavy = dealt(p, foe, Spellcraft.Element.PHYS);
    float shattered = dealt(p, foe, Spellcraft.Element.PHYS, () -> foe.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.SLOWNESS, 100, 6)));
    test.assertTrue((shattered - flat) / (heavy - flat) > 1.28 && (shattered - flat) / (heavy - flat) < 1.42 && !foe.hasEffect(net.minecraft.world.effect.MobEffects.SLOWNESS), "a frozen foe shatters for x1.35: " + heavy + " -> " + shattered);
    float shade = dealt(p, foe, Spellcraft.Element.SHADOW);
    float drained = dealt(p, foe, Spellcraft.Element.SHADOW, () -> foe.getPersistentData().putLong("noctisGloom", level.getGameTime() + 100));
    test.assertTrue((drained - flat) / (shade - flat) > 1.34 && (drained - flat) / (shade - flat) < 1.46 && foe.getPersistentData().getLongOr("noctisGloom", 0) == 0, "Gloom is spent by blood and shadow for x1.4: " + shade + " -> " + drained);
    float holy = dealt(p, foe, Spellcraft.Element.HOLY);
    test.assertTrue((holy - flat) / (shade - flat) > 1.8 && (holy - flat) / (shade - flat) < 2.2, "holy hurts the undead twice as much: " + shade + " vs " + holy);
    checks += 4;
    // 7. Armour counts for half against physical spells; magic ignores it. Hit gaps, hit caps and the hit budget.
    var armoured = zombie(test, p, 3);
    armoured.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR).setBaseValue(20); // a full diamond set (equipment modifiers only apply on the entity's own tick)
    float armPhys = dealt(p, armoured, Spellcraft.Element.PHYS);
    float armShadow = dealt(p, armoured, Spellcraft.Element.SHADOW);
    test.assertTrue(armPhys < armShadow * .95 && armPhys > armShadow * .6, "a physical spell is cut by half of the armour, a shadow one is not: " + armPhys + " vs " + armShadow);
    Spellcraft.clearGates();
    foe.setHealth(foe.getMaxHealth());
    foe.invulnerableTime = 0;
    test.assertTrue(Spellcraft.hit(p, foe, 4, Spellcraft.Element.SHADOW, "probe", 15), "a repeating hit lands the first time");
    test.assertTrue(foe.invulnerableTime > 10, "a repeating hit leaves the target's hit immunity running (it is respected, not reset)");
    test.assertTrue(!Spellcraft.hit(p, foe, 4, Spellcraft.Element.SHADOW, "probe", 15), "the same spell cannot hit the same foe again inside its gap, however many fields overlap");
    foe.invulnerableTime = 0; // immunity is vanilla's; the point here is only that the gap is per spell
    test.assertTrue(Spellcraft.hit(p, foe, 4, Spellcraft.Element.SHADOW, "other probe", 15), "another spell is not held back by it");
    Spellcraft.clearGates();
    // The cap is applied before the vanilla hurt pipeline, where the Blood Web's random critical may still multiply the hit once
    // (Web.outgoing) and the Web/Might outgoing bonuses apply after it (about 3 percent at the test level), so the property is: the usual hit stays within 15 percent of the cap (minimum of many samples) and no hit exceeds it by more than a critical.
    float cap = Math.max(Spellcraft.HIT_FLOOR, foe.getMaxHealth() * Spellcraft.HIT_SHARE);
    float lowest = Float.MAX_VALUE, highest = 0;
    for (int i = 0; i < 12; i++) {
      Spellcraft.clearGates();
      foe.setHealth(foe.getMaxHealth());
      foe.invulnerableTime = 0;
      float kept = foe.getHealth();
      Spellcraft.hit(p, foe, 4000, Spellcraft.Element.ARCANE);
      float took = kept - foe.getHealth();
      lowest = Math.min(lowest, took);
      highest = Math.max(highest, took);
    }
    test.assertTrue(lowest <= cap * 1.15f && highest <= cap * 2.5f, "one hit never takes more than a quarter of a boss (a critical may add to it): lowest " + lowest + ", highest " + highest + ", cap " + cap);
    Spellcraft.clearGates();
    foe.setHealth(foe.getMaxHealth());
    int landed = 0;
    for (int i = 0; i < 40; i++) if (Spellcraft.hit(p, foe, 1, Spellcraft.Element.ARCANE)) landed++;
    test.assertTrue(landed == Spellcraft.HITS_PER_SECOND, "one caster lands at most " + Spellcraft.HITS_PER_SECOND + " hits a second on one target: " + landed);
    Spellcraft.clearGates();
    checks += 7;
    // 8. Bounded: a hundred casts never pass the caps of the queues, and the global caps hold across many casters.
    clean(test, p);
    put(p, "path", 3);
    put(p, "line", Bloodline.linesOf(3)[0] + 1);
    for (int n = 0; n < 100; n++) {
      p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), n * 7 % 360, 0, true);
      for (int i = 0; i < 5; i++) data(p).remove("cast" + i);
      data(p).remove("lock");
      put(p, "power", cap(p));
      Powers.cast(p, n % 5);
      level.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
      ArtFx.later.clear();
    }
    test.assertTrue(SpellKit.LATER.size() <= SpellKit.MAX_LATER && SpellKit.FLIGHTS.size() <= SpellKit.MAX_FLIGHTS && SpellKit.FIELDS.size() <= SpellKit.MAX_FIELDS && SpellKit.SNARES.size() <= SpellKit.MAX_SNARES,
        "queues stay bounded: " + SpellKit.LATER.size() + "/" + SpellKit.FLIGHTS.size() + "/" + SpellKit.FIELDS.size() + "/" + SpellKit.SNARES.size());
    clean(test, p);
    var crowd = new java.util.ArrayList<net.minecraft.server.level.ServerPlayer>();
    for (int i = 0; i < 16; i++) crowd.add(test.makeMockServerPlayerInLevel());
    for (var c : crowd) {
      for (int k = 0; k < 4; k++) SpellKit.field(c, home.add(k, 0, 0), 3, 400, 20, f -> {});
      for (int k = 0; k < 3; k++) SpellKit.snare(c, home.add(0, 0, k), 2, 400, 0xffffff, x -> true, x -> {});
    }
    test.assertTrue(SpellKit.FIELDS.size() == SpellKit.MAX_FIELDS, "16 casters of 4 fields each (64) leave exactly the global cap of fields: " + SpellKit.FIELDS.size());
    test.assertTrue(SpellKit.SNARES.size() == SpellKit.MAX_SNARES, "16 casters of 3 runes each (48) leave exactly the global cap of runes: " + SpellKit.SNARES.size());
    test.assertTrue(SpellKit.FIELDS.stream().noneMatch(f -> f.owner.equals(crowd.get(0).getUUID())), "the globally oldest fields fade first (the first caster's are gone)");
    test.assertTrue(SpellKit.FIELDS.stream().anyMatch(f -> f.owner.equals(crowd.get(15).getUUID())), "the newest caster's fields are kept");
    var first = crowd.get(15);
    int mine = (int) SpellKit.FIELDS.stream().filter(f -> f.owner.equals(first.getUUID())).count();
    SpellKit.field(first, home, 3, 400, 20, f -> {});
    test.assertTrue(SpellKit.FIELDS.stream().filter(f -> f.owner.equals(first.getUUID())).count() == Math.min(mine, SpellKit.FIELDS_EACH) && SpellKit.FIELDS.size() <= SpellKit.MAX_FIELDS, "a fifth field replaces the caster's own oldest and the list stays capped");
    int ran = 0;
    for (int i = 0; i < SpellKit.MAX_FLIGHTS + 20; i++) SpellKit.fly(crowd.get(i % 16), home, home.add(10, 0, 0), 1, (pos, d, age) -> false, at -> {});
    for (int i = 0; i < SpellKit.MAX_LATER + 30; i++) SpellKit.later(crowd.get(i % 16), 5, () -> {});
    test.assertTrue(SpellKit.FLIGHTS.size() <= SpellKit.MAX_FLIGHTS && SpellKit.LATER.size() <= SpellKit.MAX_LATER, "flights and delayed releases stay capped across casters: " + SpellKit.FLIGHTS.size() + "/" + SpellKit.LATER.size());
    clean(test, p);
    checks += 7;
    // 9. The particle, prop and cue budgets are global per server tick: sixteen casters casting everything at once.
    SpellKit.clear();
    SpellKit.newTick();
    long refusedBefore = SpellKit.refused;
    int cast = 0;
    for (int i = 0; i < crowd.size(); i++) {
      var c = crowd.get(i);
      int pact = 1 + i % 3;
      c.teleportTo(level, home.x + (i % 4) * 2, 120, home.z + (i / 4) * 2, java.util.Set.of(), i * 20 % 360, 0, true);
      ready(c, pact);
      for (int slot = 0; slot < 5; slot++) {
        data(c).remove("lock");
        data(c).remove("cast" + slot);
        put(c, "power", cap(c));
        Powers.cast(c, slot);
        cast++;
      }
      int n = 0;
      for (var a : Arts.ALL) {
        if (a.pact() != pact || n >= 6) continue;
        data(c).remove("lock");
        Arts.cast(c, a);
        n++;
        cast++;
      }
    }
    int sentInTick = SpellKit.tickSent, propsInTick = SpellKit.tickProps, cuesInTick = SpellKit.tickCues;
    int worst = sentInTick;
    for (int k = 0; k < 40; k++) {
      worst = Math.max(worst, SpellKit.tickSent);
      SpellKit.newTick();
      SpellKit.step(level.getServer());
    }
    SpellKit.newTick();
    test.assertTrue(SpellKit.peakParticles <= SpellKit.TICK_PARTICLES && worst <= SpellKit.TICK_PARTICLES, "the global particle budget holds with 16 casters: first tick " + sentInTick + ", worst tick " + worst + ", peak " + SpellKit.peakParticles);
    test.assertTrue(SpellKit.peakProps <= SpellKit.TICK_PROPS, "the global prop budget holds: first tick " + propsInTick + ", peak " + SpellKit.peakProps);
    test.assertTrue(SpellKit.peakCues <= SpellKit.TICK_CUES, "the global cue budget holds: first tick " + cuesInTick + ", peak " + SpellKit.peakCues);
    test.assertTrue(sentInTick > 100, "the stress test really emitted: " + sentInTick);
    System.out.println("NOCTIS SPELLS stress: " + cast + " casts by 16 players in one tick: particles " + sentInTick + " (cap " + SpellKit.TICK_PARTICLES + "), props " + propsInTick + " (cap " + SpellKit.TICK_PROPS + "), cues " + cuesInTick + " (cap " + SpellKit.TICK_CUES + "), refused " + (SpellKit.refused - refusedBefore) + ", worst later tick " + worst);
    clean(test, p);
    checks += 4;
    // 10. The legacy signature arts (Bloodline.art) go through Spellcraft.legacyHit: scaled exactly once, capped, combo-aware, gap-limited.
    clean(test, p);
    put(p, "path", 1);
    put(p, "line", Bloodline.VESPER + 1);
    put(p, "blevel", 60);
    p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
    var dummy = zombie(test, p, 3);
    Spellcraft.powerHook = null;
    float artBase = artHit(p, dummy, Bloodline.VESPER);
    test.assertTrue(artBase > 5f && artBase < 9f, "with no hook a Vesper signature art deals its base 6 (BLOOD ignores armour, plus a Web flat): " + artBase);
    Spellcraft.powerHook = x -> 2.0;
    float artTwo = artHit(p, dummy, Bloodline.VESPER);
    test.assertTrue(artTwo / artBase > 1.7f && artTwo / artBase < 2.3f, "a 2.0 hook doubles a signature art, not quadruples it: " + artBase + " -> " + artTwo);
    Spellcraft.powerHook = productionHook;
    float artMight = artHit(p, dummy, Bloodline.VESPER);
    float want = Might.spellMult(p);
    test.assertTrue(artMight / artBase > want * .85f && artMight / artBase < want * 1.15f, "with Might the art is scaled by Might.spellMult once (" + want + "), measured x" + artMight / artBase + " (squared would be " + want * want + ")");
    Spellcraft.powerHook = x -> 1000.0; // a runaway multiplier meets the cap of one hit
    float capped = artHit(p, dummy, Bloodline.VESPER);
    test.assertTrue(capped <= Math.max(Spellcraft.hitFloor(1000f), dummy.getMaxHealth() * Spellcraft.HIT_SHARE) + 1f, "a legacy art obeys the per-hit cap: " + capped);
    Spellcraft.powerHook = null;
    // the combo and the element rules apply too: Dawn's art is HOLY, so a zombie (undead) takes double
    put(p, "path", 3);
    put(p, "line", Bloodline.DAWN + 1);
    float dawnLive = artHit(p, dummy, Bloodline.DAWN);
    test.assertTrue(dawnLive > 12f && dawnLive < 20f, "Dawn's signature light is HOLY and hurts the undead twice (7 x 2): " + dawnLive);
    // the blunderbuss: seven pellets all land (hit immunity is reset per pellet), each scaled once, one second budget holds
    Spellcraft.clearGates();
    int pelletsLanded = 0;
    dummy.setHealth(dummy.getMaxHealth());
    for (int i = 0; i < 7; i++) if (Spellcraft.legacyHit(p, dummy, Bloodline.BLUNDERBUSS_PELLET, Bloodline.GUNWARDEN)) pelletsLanded++;
    test.assertTrue(pelletsLanded == 7, "all seven pellets of a blunderbuss land: " + pelletsLanded);
    Spellcraft.clearGates();
    test.assertTrue(!Spellcraft.legacyHit(p, test.makeMockServerPlayerInLevel(), 6, Bloodline.VESPER), "a legacy art never hurts another player");
    clean(test, p);
    checks += 8;
    // 11. The pact arts are scaled once as well, and struck once per cast.
    clean(test, p);
    put(p, "path", 2);
    put(p, "line", Bloodline.FROST + 1);
    put(p, "blevel", 60);
    p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
    Spellcraft.powerHook = x -> 2.0;
    var tv = zombie(test, p, 3);
    float single = Float.MAX_VALUE, volley = Float.MAX_VALUE;
    for (int i = 0; i < 8; i++) {
      tv.setHealth(tv.getMaxHealth());
      tv.invulnerableTime = 0;
      Spellcraft.clearGates();
      float hp0 = tv.getHealth();
      Spellcraft.hit(p, tv, 6, Spellcraft.Element.NATURE);
      single = Math.min(single, hp0 - tv.getHealth());
    }
    for (int i = 0; i < 8; i++) {
      tv.setHealth(tv.getMaxHealth());
      tv.invulnerableTime = 0;
      tv.removeAllEffects();
      Spellcraft.clearGates();
      float hp1 = tv.getHealth();
      Arts.cast(p, Arts.ALL.get(Arts.index("thorn_volley")));
      volley = Math.min(volley, hp1 - tv.getHealth());
    }
    test.assertTrue(single > 0 && volley >= single * .5f && volley <= single * 1.5f, "Thorn Volley strikes a creature once per cast (nine rays crossed it at every step before): one hit " + single + ", the cast " + volley);
    clean(test, p);
    double[] arrowBase = new double[3];
    double[] mults = {0, 2, 1000};
    for (int k = 0; k < 3; k++) {
      final double m = mults[k];
      Spellcraft.powerHook = k == 0 ? null : x -> m;
      var level2 = test.getLevel();
      level2.getEntitiesOfClass(net.minecraft.world.entity.projectile.arrow.Arrow.class, p.getBoundingBox().inflate(120)).forEach(e -> e.discard());
      Arts.cast(p, Arts.ALL.get(Arts.index("volley")));
      var arrows = level2.getEntitiesOfClass(net.minecraft.world.entity.projectile.arrow.Arrow.class, p.getBoundingBox().inflate(120));
      arrowBase[k] = arrows.isEmpty() ? -1 : baseDamage(arrows.get(0));
      arrows.forEach(e -> e.discard());
    }
    test.assertTrue(arrowBase[0] > 0 && Math.abs(arrowBase[1] / arrowBase[0] - 2) < .05 && arrowBase[2] <= Spellcraft.hitFloor(1000f) / 2.2 + 1e-6 && arrowBase[2] > arrowBase[1], "Volley arrows carry the spell power once and obey the per-hit floor: " + java.util.Arrays.toString(arrowBase));
    test.assertTrue(Spellcraft.scaled(p, 4) <= Spellcraft.hitFloor(1000f) && Spellcraft.scaled(p, 0) == 0, "Spellcraft.scaled is held under the floor");
    clean(test, p);
    checks += 3;
    Spellcraft.powerHook = productionHook;
    System.out.println("NOCTIS SPELLS " + checks + " checks passed");
  }
}
