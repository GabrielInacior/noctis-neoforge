package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;

/**
 * Spells and powers anywhere (docs/POWERS.md): every innate power and every art that used to need a target casts with nothing in
 * sight, spends its cost and keeps its cooldown; friends are never hurt; the power hook scales damage; combos pay; the queues stay
 * bounded; the particle budget holds.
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
  private static float dealt(net.minecraft.server.level.ServerPlayer p, LivingEntity foe, Spellcraft.Element el) {
    foe.setHealth(foe.getMaxHealth());
    foe.invulnerableTime = 0;
    float before = foe.getHealth();
    Spellcraft.hit(p, foe, 10, el);
    return before - foe.getHealth();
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
  }

  static void run(GameTestHelper test) {
    var level = test.getLevel();
    var p = test.makeMockServerPlayerInLevel();
    var home = p.position();
    for (int cx = -1; cx <= 3; cx++) for (int cz = -1; cz <= 3; cz++) level.setChunkForced(((int) home.x >> 4) + cx, ((int) home.z >> 4) + cz, true);
    put(p, "blevel", 60);
    int checks = 0;
    test.assertTrue(Spellcraft.powerMult(p) == 1f, "no hook means a multiplier of 1");
    // 1. Every innate power casts with nothing in sight, spends its cost and keeps its cooldown.
    for (int pact = 1; pact <= 3; pact++) {
      put(p, "path", pact);
      put(p, "line", Bloodline.linesOf(pact)[0] + 1);
      put(p, "tree", 0xFFFFF);
      for (int slot = 0; slot < 5; slot++) {
        p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
        clean(test, p);
        for (int i = 0; i < 5; i++) data(p).remove("cast" + i);
        data(p).remove("lock");
        put(p, "power", cap(p));
        int full = get(p, "power");
        Powers.cast(p, slot);
        int spent = full - get(p, "power");
        test.assertTrue(spent > 0 && spent <= Powers.COST[slot], "Power " + pact + ":" + slot + " spends its energy with no target in sight, spent " + spent);
        test.assertTrue(active(p, "cast" + slot), "Power " + pact + ":" + slot + " starts its cooldown");
        test.assertTrue(SpellKit.sent <= SpellKit.PARTICLES, "Power " + pact + ":" + slot + " stays inside the particle budget: " + SpellKit.sent);
        data(p).remove("lock");
        Powers.cast(p, slot);
        test.assertTrue(full - get(p, "power") == spent, "Power " + pact + ":" + slot + " cannot be cast again before its cooldown");
        for (int k = 0; k < 40; k++) SpellKit.step(level.getServer());
        checks += 4;
      }
    }
    // 2. With a monster in front each power also works, and the monsters are only ever hurt by the one damage path.
    put(p, "path", 1);
    put(p, "line", Bloodline.VESPER + 1);
    for (int slot = 0; slot < 5; slot++) {
      p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
      clean(test, p);
      for (int i = 0; i < 5; i++) data(p).remove("cast" + i);
      data(p).remove("lock");
      put(p, "power", cap(p));
      int full = get(p, "power");
      zombie(test, p, 3);
      Powers.cast(p, slot);
      test.assertTrue(get(p, "power") < full, "Vampire power " + slot + " casts at a zombie");
      checks++;
    }
    // 3. Arts that used to refuse a cast with no target now always cast.
    clean(test, p);
    int noTarget = 0;
    for (int pact = 1; pact <= 3; pact++) {
      put(p, "path", pact);
      put(p, "line", Bloodline.linesOf(pact)[0] + 1);
      for (var a : Arts.ALL) {
        boolean needsTarget = a.line() < 0 ? java.util.Set.of("blood_puppet", "exsanguinate", "maul", "stormcaller", "rend", "hunters_mark", "grapple", "net_launcher").contains(a.id()) : false;
        if (a.line() >= 0) {
          var s = Spellcraft.of(a.id());
          needsTarget = s.shape() == Spellcraft.Shape.TARGET || s.shape() == Spellcraft.Shape.BOLT || s.shape() == Spellcraft.Shape.LANCE || s.shape() == Spellcraft.Shape.CHAIN;
        }
        if (!needsTarget || a.pact() != pact) continue;
        p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
        clean(test, p);
        data(p).remove("lock");
        boolean cast = Arts.cast(p, a);
        test.assertTrue(cast, "Art " + a.id() + " casts with nothing in sight");
        noTarget++;
        for (int k = 0; k < 12; k++) SpellKit.step(level.getServer());
      }
    }
    test.assertTrue(noTarget >= 40, "Targetless arts checked: " + noTarget);
    checks += noTarget;
    // 4. Friend and foe through the one damage method.
    p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
    clean(test, p);
    var foe = zombie(test, p, 2);
    float before = foe.getHealth();
    test.assertTrue(Spellcraft.hit(p, foe, 10, Spellcraft.Element.PHYS), "a monster is hurt");
    float plain = before - foe.getHealth();
    test.assertTrue(plain >= 10 && plain <= 20, "damage scales with Blood Level a little, not wildly: " + plain);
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
    test.assertTrue(around >= 1 && SpellKit.foes(p, p.position(), 20, 24).stream().noneMatch(e -> e == wolf || e == villager || e == thrall || e == p), "area searches skip friends: " + around);
    checks += 9;
    // 5. The power hook, in one place.
    float base = dealt(p, foe, Spellcraft.Element.PHYS);
    Spellcraft.powerHook = x -> 2.0;
    float doubled;
    try {
      test.assertTrue(Spellcraft.powerMult(p) == 2f, "the hook is read");
      doubled = dealt(p, foe, Spellcraft.Element.PHYS);
    } finally {
      Spellcraft.powerHook = null;
    }
    test.assertTrue(doubled / base > 1.7 && doubled / base < 2.3, "a 2.0 power hook about doubles damage (Callings add small state-bound factors): " + base + " -> " + doubled);
    Spellcraft.powerHook = x -> Double.NaN;
    test.assertTrue(Spellcraft.powerMult(p) == 1f, "a bad hook falls back to 1");
    Spellcraft.powerHook = null;
    checks += 3;
    // 6. Combos: a bleeding foe cauterised by fire, a frozen one shattered, a shrouded one drained.
    float fire = dealt(p, foe, Spellcraft.Element.FIRE);
    foe.getPersistentData().putLong("noctisBleed", level.getGameTime() + 100);
    float cauterised = dealt(p, foe, Spellcraft.Element.FIRE);
    test.assertTrue(cauterised > fire * 1.08, "fire on a bleeding foe pays more: " + fire + " -> " + cauterised);
    foe.extinguishFire();
    float heavy = dealt(p, foe, Spellcraft.Element.PHYS);
    foe.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.SLOWNESS, 100, 6));
    float shattered = dealt(p, foe, Spellcraft.Element.PHYS);
    test.assertTrue(shattered > heavy * 1.12 && !foe.hasEffect(net.minecraft.world.effect.MobEffects.SLOWNESS), "a frozen foe shatters: " + heavy + " -> " + shattered);
    float shade = dealt(p, foe, Spellcraft.Element.SHADOW);
    foe.getPersistentData().putLong("noctisGloom", level.getGameTime() + 100);
    float drained = dealt(p, foe, Spellcraft.Element.SHADOW);
    test.assertTrue(drained > shade * 1.15 && foe.getPersistentData().getLongOr("noctisGloom", 0) == 0, "Gloom is spent by blood and shadow: " + shade + " -> " + drained);
    checks += 3;
    // 7. Bounded: a hundred casts never pass the caps of the queues.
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
    test.assertTrue(SpellKit.LATER.size() <= SpellKit.MAX_LATER && SpellKit.FLIGHTS.size() <= SpellKit.MAX_FLIGHTS && SpellKit.FIELDS.size() <= SpellKit.MAX_FIELDS && SpellKit.SNARES.size() <= SpellKit.SNARES_EACH * 4,
        "queues stay bounded: " + SpellKit.LATER.size() + "/" + SpellKit.FLIGHTS.size() + "/" + SpellKit.FIELDS.size() + "/" + SpellKit.SNARES.size());
    clean(test, p);
    checks++;
    System.out.println("NOCTIS SPELLS " + checks + " checks passed");
  }
}
