package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.zombie.Zombie;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * The verbs of the doctrines (docs/PROGRESSION.md "Verbs"), the Guard spoke (docs/MIGHT.md), the glyphs on live creatures, tempering
 * (docs/GEAR.md), the Capstone Capstones with their Ultimate Arts and the grafts (docs/NEMESIS.md). Queued releases are run by stepping the spell
 * clock, so every check is deterministic; no check depends on a random critical (they only ask whether and by how much at least).
 */
final class VerbsTest {
  private VerbsTest() {}

  static void run(GameTestHelper test, ServerPlayer unused) {
    tables(test);
    vampire(test);
    werewolf(test);
    hunter(test);
    bulwark(test);
    glyphs(test);
    temper(test);
    grafts(test);
    trials(test);
  }

  // ------------------------------------------------------------------ helpers

  private static final Vec3[] SPOT = {new Vec3(3.5, 2, 3.5)};

  private static ServerPlayer bound(GameTestHelper test, int path, int level) {
    var p = test.makeMockServerPlayerInLevel();
    p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
    p.connection.markClientLoaded(); // a player whose client has not loaded cannot be hurt
    put(p, "path", path);
    put(p, "blevel", level);
    data(p).remove("pg");
    data(p).remove("web");
    Progress.refresh(p);
    Verbs.forget(p.getUUID());
    var at = test.absoluteVec(SPOT[0]);
    p.teleportTo(at.x, at.y, at.z);
    p.setYRot(0);
    p.setXRot(0);
    p.setYHeadRot(0);
    p.setHealth(p.getMaxHealth());
    p.invulnerableTime = 0;
    return p;
  }

  /** Swears one doctrine (tier 1 or 2, counted from 0) and nothing else. */
  private static void swear(ServerPlayer p, String id) {
    int pact = get(p, "path");
    for (int t = 1; t < 3; t++)
      for (int o = 0; o < 3; o++)
        if (ProgData.DOCTRINE[pact][t][o].id().equals(id)) {
          Progress.seti(p, "doc", ProgData.withPick(0, t, o));
          Progress.refresh(p);
          Verbs.forget(p.getUUID());
          return;
        }
    throw new IllegalStateException("no doctrine " + id);
  }

  private static Zombie zombie(GameTestHelper test, ServerPlayer p, double side, double ahead) {
    var z = EntityType.ZOMBIE.create(test.getLevel(), EntitySpawnReason.TRIGGERED);
    z.snapTo(p.getX() + side, p.getY(), p.getZ() + ahead, 180, 0);
    z.setNoAi(true);
    z.setNoGravity(true);
    z.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).setBaseValue(1000);
    z.setHealth(1000);
    test.getLevel().addFreshEntity(z);
    return z;
  }

  private static void drain(GameTestHelper test) {
    for (int i = 0; i < 30; i++) SpellKit.step(test.getLevel().getServer());
  }

  private static void swing(GameTestHelper test, ServerPlayer p, LivingEntity t, float amount) {
    t.invulnerableTime = 0;
    Spellcraft.clearGates();
    t.hurtServer(test.getLevel(), p.damageSources().playerAttack(p), amount);
    drain(test);
  }

  private static float lost(LivingEntity t) {
    return t.getMaxHealth() - t.getHealth();
  }

  private static void clear(GameTestHelper test, ServerPlayer p) {
    SpellKit.LATER.clear();
    SpellKit.SNARES.clear();
    SpellKit.FIELDS.clear();
    Glyphs.FIELDS.clear();
    for (var e : test.getLevel().getEntitiesOfClass(net.minecraft.world.entity.Mob.class, new AABB(p.position(), p.position()).inflate(40))) e.discard();
  }

  private static Arts.Art art(ServerPlayer p) {
    int pact = get(p, "path");
    for (var a : Arts.ALL) if (a.pact() == pact && a.kind() == Arts.Kind.ATTACK) return a;
    throw new IllegalStateException("no attack art");
  }

  // ------------------------------------------------------------------ data

  private static void tables(GameTestHelper test) {
    int verbs = 0;
    var lang = net.minecraft.locale.Language.getInstance();
    for (int pact = 1; pact <= 3; pact++)
      for (int t = 0; t < 3; t++)
        for (int o = 0; o < 3; o++) {
          var d = ProgData.DOCTRINE[pact][t][o];
          test.assertTrue((d.verb() != null) == (t > 0), "Verbs: a verb belongs to tiers II and III (" + d.id() + ")");
          if (t == 0) continue;
          verbs++;
          test.assertTrue(lang.has("noctis.prog.verb." + d.id() + ".name") && lang.has("noctis.prog.verb." + d.id() + ".text"), "Verbs: " + d.id() + " is named and described");
        }
    test.assertTrue(verbs == 18, "Verbs: eighteen of them");
    var p = bound(test, 1, 30);
    swear(p, "sanguine_tyrant");
    test.assertTrue(Verbs.of(p, "sanguine_tyrant") == null, "Verbs: a verb waits for its tier's level");
    put(p, "blevel", 100);
    test.assertTrue(Verbs.of(p, "sanguine_tyrant") != null && Verbs.held(p).size() == 1, "Verbs: a sworn verb is held");
    test.assertTrue(Verbs.of(p, "dominion") == null, "Verbs: an unsworn verb is not");
  }

  // ------------------------------------------------------------------ the pacts

  private static void vampire(GameTestHelper test) {
    var p = bound(test, 1, 100);
    swear(p, "sanguine_tyrant");
    var z = zombie(test, p, 0, 3);
    swing(test, p, z, 2);
    test.assertTrue(z.isAlive(), "Verbs: a healthy foe is not executed");
    z.setHealth(100);
    swing(test, p, z, 2);
    test.assertTrue(!z.isAlive(), "Verbs: Execute finishes a foe under a fifth of its health");
    clear(test, p);

    swear(p, "immortal_husk");
    z = zombie(test, p, 0, 2);
    p.invulnerableTime = 0;
    p.hurtServer(test.getLevel(), p.damageSources().mobAttack(z), p.getMaxHealth() * .9f);
    drain(test);
    test.assertTrue(p.getAbsorptionAmount() > 0 && lost(z) > 0, "Verbs: Retort bursts and wards");
    clear(test, p);

    swear(p, "dominion");
    z = zombie(test, p, 0, 3);
    Verbs.kill(p, z);
    drain(test);
    test.assertTrue(!test.getLevel().getEntitiesOfClass(Minions.Minion.class, p.getBoundingBox().inflate(20), m -> p.getUUID().equals(m.owner)).isEmpty(), "Verbs: Thrall raises a servant");
    clear(test, p);

    swear(p, "crimson_sovereign");
    z = zombie(test, p, 0, 4);
    var victim = zombie(test, p, 2, 2);
    Verbs.kill(p, victim);
    Verbs.kill(p, victim);
    drain(test);
    test.assertTrue(lost(z) == 0, "Verbs: two kills release nothing");
    Verbs.kill(p, victim);
    drain(test);
    test.assertTrue(lost(z) > 0, "Verbs: the third quick kill releases the Crimson Tide");
    clear(test, p);

    swear(p, "eternal_night");
    z = zombie(test, p, 0, 9);
    var from = p.position();
    Verbs.dodge(p);
    test.assertTrue(p.hasEffect(net.minecraft.world.effect.MobEffects.INVISIBILITY) && Verbs.mem(p).ambushUntil > now(p), "Verbs: Night Step hides and arms an ambush");
    swing(test, p, z, 10);
    float ambush = lost(z);
    // The plain blow can crit, so take the smallest of several to compare with.
    float plain = Float.MAX_VALUE;
    for (int k = 0; k < 8; k++) {
      z.setHealth(1000);
      swing(test, p, z, 10);
      plain = Math.min(plain, lost(z));
    }
    test.assertTrue(ambush > plain * 1.6f, "Verbs: the ambush blow is far harder (" + ambush + " against " + plain + ")");
    p.teleportTo(from.x, from.y, from.z);
    clear(test, p);

    swear(p, "elder_mind");
    z = zombie(test, p, 0, 2);
    var near = zombie(test, p, 1.5, 2);
    Verbs.art(p, art(p));
    swing(test, p, z, 1);
    test.assertTrue(lost(near) > 0, "Verbs: after an art the next blade blow detonates");
    clear(test, p);
  }

  private static void werewolf(GameTestHelper test) {
    var p = bound(test, 2, 100);
    swear(p, "bloodmoon_frenzy");
    var z = zombie(test, p, 0, 2);
    var near = zombie(test, p, 1.5, 2);
    swing(test, p, z, 20);
    test.assertTrue(lost(near) == 0, "Verbs: no rake without frenzy");
    for (int i = 0; i < 5; i++) Verbs.kill(p, z);
    test.assertTrue(Verbs.mem(p).frenzy == 5 && p.hasEffect(net.minecraft.world.effect.MobEffects.SPEED), "Verbs: five kills, five stacks of Frenzy");
    swing(test, p, z, 20);
    test.assertTrue(lost(near) > 0, "Verbs: at the height of the Frenzy the claws sweep");
    clear(test, p);

    swear(p, "lunar_warden");
    p.setShiftKeyDown(true);
    p.setHealth(p.getMaxHealth() / 2);
    float half = p.getHealth();
    int fields = SpellKit.FIELDS.size();
    for (int i = 0; i < 8; i++) Verbs.stance(p, 5);
    test.assertTrue(SpellKit.FIELDS.size() == fields + 1, "Verbs: holding still and sneaking plants one Moonwell");
    for (int i = 0; i < 60; i++) SpellKit.step(test.getLevel().getServer());
    test.assertTrue(p.getHealth() > half, "Verbs: the Moonwell heals");
    p.setShiftKeyDown(false);
    clear(test, p);

    swear(p, "howl_of_storms");
    z = zombie(test, p, 0, 6);
    Verbs.art(p, art(p));
    drain(test);
    test.assertTrue(lost(z) > 0, "Verbs: an art calls the Storm Howl");
    float once = lost(z);
    Verbs.art(p, art(p));
    drain(test);
    test.assertTrue(lost(z) == once, "Verbs: the Storm Howl rests between calls");
    clear(test, p);

    swear(p, "primal_apex");
    z = zombie(test, p, 0, 9);
    var from = p.position();
    double d = p.distanceTo(z);
    Verbs.dodge(p);
    drain(test);
    test.assertTrue(p.distanceTo(z) < d - 3 && lost(z) > 0, "Verbs: Apex Pounce leaps to the foe and slams");
    p.teleportTo(from.x, from.y, from.z);
    clear(test, p);

    swear(p, "unbroken");
    z = zombie(test, p, 0, 2);
    p.setHealth(2); // a creature's blow is capped to a share of full health (Might.MOB_HIT_CAP): only a hurt character can be felled by one
    p.setAbsorptionAmount(0);
    p.invulnerableTime = 0;
    p.hurtServer(test.getLevel(), p.damageSources().mobAttack(z), 100000);
    drain(test);
    test.assertTrue(p.isAlive() && p.getHealth() > 0 && p.getAbsorptionAmount() > 0, "Verbs: a killing blow is refused");
    test.assertTrue(Verbs.mem(p).ready.get("unbroken") > now(p) + 1000, "Verbs: and only once in a long while");
    p.setHealth(p.getMaxHealth());
    p.setAbsorptionAmount(0);
    clear(test, p);

    swear(p, "spirit_of_the_pack");
    z = zombie(test, p, 0, 3);
    for (int i = 0; i < 3; i++) Verbs.kill(p, z);
    drain(test);
    var mine = p.getBoundingBox().inflate(20);
    test.assertTrue(test.getLevel().getEntitiesOfClass(Minions.Minion.class, mine, m -> p.getUUID().equals(m.owner)).isEmpty(), "Verbs: three kills call no wolves");
    Verbs.kill(p, z);
    drain(test);
    test.assertTrue(test.getLevel().getEntitiesOfClass(Minions.Minion.class, mine, m -> p.getUUID().equals(m.owner)).size() == 2, "Verbs: the fourth calls two");
    clear(test, p);
  }

  private static void hunter(GameTestHelper test) {
    var p = bound(test, 3, 100);
    swear(p, "deadeye_doctrine");
    var z = zombie(test, p, 0, 3);
    swing(test, p, z, 10);
    float one = lost(z);
    swing(test, p, z, 10);
    swing(test, p, z, 10);
    test.assertTrue(lost(z) > one * 3 + 1, "Verbs: the third hit bursts the mark");
    clear(test, p);

    swear(p, "silver_bulwark");
    z = zombie(test, p, 0, 2);
    p.setShiftKeyDown(true);
    p.invulnerableTime = 0;
    p.hurtServer(test.getLevel(), p.damageSources().mobAttack(z), 4);
    drain(test);
    test.assertTrue(lost(z) > 0, "Verbs: a sneaking parry strikes back");
    p.setShiftKeyDown(false);
    p.setHealth(p.getMaxHealth());
    clear(test, p);

    swear(p, "artificer");
    int snares = SpellKit.SNARES.size();
    Verbs.dodge(p);
    test.assertTrue(SpellKit.SNARES.size() == snares + 1, "Verbs: a dodge leaves a Trip Charge");
    clear(test, p);

    swear(p, "hand_of_the_order");
    var v = Verbs.of(p, "hand_of_the_order");
    z = zombie(test, p, 0, 3);
    for (int i = 0; i < 5; i++) Verbs.order(p, z, v, 1 + i % 2);
    drain(test);
    test.assertTrue(Verbs.mem(p).smite && lost(z) == 0, "Verbs: four turns of blade and shot ready the Order");
    Verbs.order(p, z, v, 1);
    drain(test);
    test.assertTrue(!Verbs.mem(p).smite && lost(z) > 0, "Verbs: the next hit smites");
    clear(test, p);

    swear(p, "last_watch");
    z = zombie(test, p, 0, 3);
    for (int i = 0; i < 12; i++) Verbs.stance(p, 5);
    drain(test);
    test.assertTrue(lost(z) > 0, "Verbs: the Vigil burns those near");
    Verbs.stance(p, 0);
    test.assertTrue(Verbs.mem(p).still == 0, "Verbs: a step breaks the Vigil");
    clear(test, p);

    swear(p, "master_of_traps");
    snares = SpellKit.SNARES.size();
    Verbs.art(p, art(p));
    test.assertTrue(SpellKit.SNARES.size() == snares + 3, "Verbs: an art seeds three snares");
    clear(test, p);
  }

  // ------------------------------------------------------------------ the Guard spoke

  private static void bulwark(GameTestHelper test) {
    test.assertTrue(Bulwark.share(Bulwark.FLOOR_NODES) == 0 && Bulwark.share(Bulwark.GUARD_NODES) == 1 && Bulwark.share(99) == 1, "Guard: the share rises between its floor and its full");
    test.assertTrue(Bulwark.counted(20, 7) == 20 && Bulwark.counted(9, 20) == 0 && Bulwark.counted(Bulwark.SPOKE_COMPLETE, 29) == Bulwark.SPOKE_COMPLETE, "Guard: only a Guard lean counts");
    test.assertTrue(Math.abs(Bulwark.ward(30, 30) - Bulwark.WARD_CAP) < 1e-9 && Bulwark.ward(0, 30) == 0, "Guard: the ward grows with armour and stops at its cap");
    test.assertTrue(Bulwark.grit(99, 30) == Bulwark.GRIT_PER * Bulwark.GRIT_MAX, "Guard: Grit is capped");
    var p = bound(test, 1, 50);
    for (int i = 0; i < 9; i++) Bulwark.add(p);
    test.assertTrue(Bulwark.stacks(p) == Bulwark.GRIT_MAX, "Guard: stacks are capped");
    var z = zombie(test, p, 0, 2);
    z.getPersistentData().putInt("mightZone", 50 + Bulwark.OUTMATCH + 1);
    test.assertTrue(Bulwark.outmatched(p, z), "Guard: a foe far above breaks the line");
    z.getPersistentData().putInt("mightZone", 50);
    test.assertTrue(!Bulwark.outmatched(p, z), "Guard: an equal does not");
    clear(test, p);
  }

  // ------------------------------------------------------------------ glyphs on live creatures

  private static void carry(ServerPlayer p, Arts.Art a, String glyph) {
    var pg = Progress.pg(p);
    var gl = new net.minecraft.nbt.CompoundTag();
    gl.putInt(a.id(), ProgData.GLYPH_AT.get(glyph) + 1);
    pg.put("gl", gl);
  }

  private static void cast(GameTestHelper test, ServerPlayer p, Arts.Art a, LivingEntity t) {
    Spellcraft.clearGates();
    t.invulnerableTime = 0;
    Mastery.begin(p, a);
    Spellcraft.hit(p, t, 10, Spellcraft.Element.PHYS);
    Mastery.end();
    drain(test);
  }

  private static void glyphs(GameTestHelper test) {
    var p = bound(test, 1, 100);
    var a = art(p);
    for (String id : new String[] {"pierce", "arc", "burst"}) {
      carry(p, a, id);
      var z = zombie(test, p, 0, 3);
      var behind = zombie(test, p, 0, 4.6);
      cast(test, p, a, z);
      test.assertTrue(lost(z) > 0 && lost(behind) > 0 && lost(behind) < lost(z), "Glyph " + id + ": the foe behind takes a share (" + lost(behind) + " of " + lost(z) + ")");
      clear(test, p);
    }
    carry(p, a, "embers");
    var z = zombie(test, p, 0, 3);
    cast(test, p, a, z);
    test.assertTrue(Glyphs.FIELDS.size() == 1, "Glyph embers: a field is left");
    clear(test, p);
    carry(p, a, "siphon");
    z = zombie(test, p, 0, 3);
    p.setHealth(p.getMaxHealth() / 2);
    float before = p.getHealth();
    cast(test, p, a, z);
    test.assertTrue(p.getHealth() > before, "Glyph siphon: the art heals");
    carry(p, a, "surge");
    put(p, "power", 0);
    Glyphs.cast(p, a);
    test.assertTrue(get(p, "power") > 0, "Glyph surge: energy comes back");
    carry(p, a, "ward");
    p.setAbsorptionAmount(0);
    Glyphs.cast(p, a);
    test.assertTrue(p.getAbsorptionAmount() > 0, "Glyph ward: the cast wards");
    carry(p, a, "quicken");
    test.assertTrue(Glyphs.cooldown(p, a.id()) < 1 && Glyphs.cost(p, a.id()) == 1, "Glyph quicken: the art recovers faster");
    carry(p, a, "focus");
    test.assertTrue(Glyphs.cost(p, a.id()) < 1 && Glyphs.cooldown(p, a.id()) == 1, "Glyph focus: the art costs less");
    p.setAbsorptionAmount(0);
    p.setHealth(p.getMaxHealth());
    clear(test, p);
  }

  // ------------------------------------------------------------------ tempering

  private static void temper(GameTestHelper test) {
    var sword = Foundry.item("silver_axe").getDefaultInstance();
    var one = Foundry.item(Temper.CORES[0]).getDefaultInstance();
    var two = Foundry.item(Temper.CORES[1]).getDefaultInstance();
    var three = Foundry.item(Temper.CORES[2]).getDefaultInstance();
    test.assertTrue(Temper.apply(sword, two).isEmpty() && Temper.apply(one, one).isEmpty(), "Temper: stages go in order and only on gear");
    var s1 = Temper.apply(sword, one);
    test.assertTrue(Temper.stage(s1) == 1 && Temper.stage(sword) == 0, "Temper: the piece is tempered, the original is not touched");
    test.assertTrue(Temper.apply(s1, one).isEmpty(), "Temper: a stage is not taken twice");
    var s3 = Temper.apply(Temper.apply(s1, two), three);
    test.assertTrue(Temper.stage(s3) == 3 && Temper.sockets(s3) == 2 && Runes.sockets(s3) == Runes.sockets(sword) + 2, "Temper: stage III opens two sockets");
    var chest = Foundry.item("silver_chestplate").getDefaultInstance();
    var plated = Temper.apply(chest, one);
    test.assertTrue(plated.getAttributeModifiers().modifiers().size() >= chest.getAttributeModifiers().modifiers().size() + 3, "Temper: armour gains armour, toughness and health");
    test.assertTrue(s1.getAttributeModifiers().modifiers().size() == sword.getAttributeModifiers().modifiers().size() + 1, "Temper: a tool gains damage");
    var recipes = test.getLevel().getServer().getRecipeManager();
    for (String id : Temper.CORES)
      test.assertTrue(recipes.byKey(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.RECIPE, net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", id))).isPresent(), "Temper: recipe of " + id);
  }

  // ------------------------------------------------------------------ grafts

  private static void grafts(GameTestHelper test) {
    var seen = new java.util.HashSet<String>();
    for (int b = 0; b < 3; b++)
      for (int i = 0; i < NemesisTraits.COUNT; i++) {
        var d = Graft.TABLE[b][i];
        test.assertTrue(d != null && d.perk() != null && d.flaw() != null, "Graft: every trait grafts");
        seen.add(d.perk() + "/" + d.flaw());
      }
    test.assertTrue(seen.size() >= 28, "Graft: the grafts differ (" + seen.size() + ")");
    var p = bound(test, 1, 50);
    test.assertTrue(!Graft.take(p, 0) && Graft.of(p) == null, "Graft: nothing to take without a kill");
    var rec = new NemesisData.Rec();
    rec.faction = 0;
    rec.name = "Test";
    rec.traits = 1 << 10;
    Graft.offer(p, rec);
    test.assertTrue(!Graft.take(p, 3), "Graft: only a trait the dead one had");
    test.assertTrue(Graft.take(p, 10) && Graft.of(p).perk() == Graft.Perk.LONE, "Graft: the trait is taken");
    test.assertTrue(!Graft.take(p, 10), "Graft: once");
    var z = zombie(test, p, 0, 2);
    test.assertTrue(Graft.dealtFactor(p, z, false, false) > 1.19f && Graft.dealtFactor(p, z, true, false) < 1.06f, "Graft: the strength and the weakness both apply");
    Graft.drop(p);
    test.assertTrue(Graft.of(p) == null && Graft.dealtFactor(p, z, true, false) == 1, "Graft: torn out");
    clear(test, p);
  }

  // ------------------------------------------------------------------ trials and ultimates

  private static void trials(GameTestHelper test) {
    for (int pact = 1; pact <= 3; pact++) {
      var p = bound(test, pact, 60);
      data(p).remove("trialwait");
      test.assertTrue(Capstones.open(p) == 0 && !Capstones.start(p), "Trial: not before level " + Capstones.LEVELS[0]);
      test.assertTrue(!Ultimate.fire(p), "Trial: no Ultimate Art without a victory");
      put(p, "blevel", 90);
      test.assertTrue(Capstones.open(p) == 1 && Capstones.start(p), "Trial " + pact + ": opens at level 90");
      var r = Capstones.run(p.getUUID());
      test.assertTrue(r != null && r.boss.isAlive() && r.boss.getPersistentData().getIntOr(Capstones.TAG, 0) == 1, "Trial " + pact + ": the champion stands");
      test.assertTrue(!Capstones.start(p), "Trial " + pact + ": one at a time");
      var bats = zombie(test, p, 2, 2);
      if (pact == 1) {
        r.adds.add(bats);
        test.assertTrue(Capstones.ward(r, p) < 1, "Trial: bats ward the Mirror");
        bats.kill(test.getLevel());
        r.adds.clear();
        test.assertTrue(Capstones.ward(r, p) == 1, "Trial: without them it is open");
      } else if (pact == 2) {
        r.moon = p.position();
        test.assertTrue(Capstones.ward(r, p) == 1, "Trial: in the moonbeam the blow lands");
        r.moon = p.position().add(12, 0, 0);
        test.assertTrue(Capstones.ward(r, p) < 1, "Trial: outside it does not");
      } else {
        test.assertTrue(Capstones.ward(r, p) < .1f, "Trial: the Warden is shielded");
        for (int i = 0; i < 4; i++) {
          p.teleportTo(r.braziers[i].x, r.braziers[i].y, r.braziers[i].z);
          for (int k = 0; k < 31; k++) Capstones.step(r, p, test.getLevel().getGameTime());
        }
        test.assertTrue(Capstones.ward(r, p) == 1, "Trial: four braziers break the shield");
      }
      var boss = r.boss;
      boss.kill(test.getLevel());
      test.assertTrue(Capstones.run(p.getUUID()) == null && Capstones.won(p) == 1, "Trial " + pact + ": victory grants the Ultimate Art");
      test.assertTrue(Capstones.open(p) == 0, "Trial: the next rank asks for more levels");
      put(p, "blevel", 100);
      test.assertTrue(Capstones.open(p) == 2, "Trial: and opens at them");
      test.assertTrue(!Ultimate.fire(p), "Ultimate: an empty charge does nothing");
      Ultimate.gain(p, 1000);
      var z = zombie(test, p, 0, 5);
      test.assertTrue(Ultimate.fire(p), "Ultimate " + pact + ": fires when charged");
      for (int i = 0; i < 90; i++) SpellKit.step(test.getLevel().getServer());
      if (pact == 2) {
        swing(test, p, z, 5);
        test.assertTrue(p.getScale() > 1.2f, "Ultimate: the Primal Moon makes the body larger");
        Ultimate.calm(p);
        test.assertTrue(p.getScale() < 1.1f, "Ultimate: and gives it back");
      } else test.assertTrue(lost(z) > 0, "Ultimate " + pact + ": it strikes the foes around");
      Ultimate.gain(p, 1000);
      test.assertTrue(!Ultimate.fire(p), "Ultimate: it rests between uses");
      clear(test, p);
    }
  }
}
