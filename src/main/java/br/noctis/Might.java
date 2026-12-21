package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The power fantasy (docs/MIGHT.md). A mortal is vanilla. The moment a soul is bound to a pact it jumps to roughly twice a mortal's
 * melee output with more health, speed, ward and regeneration, in the idiom of its path (vampire: speed, lifesteal, night strength;
 * werewolf: raw damage, health, claws, regeneration; hunter: reach, critical strikes, thick skin and a ward against the two other
 * kinds). Then every Blood Level and every stage adds on top of that, so the Blood Web comes as a second layer and gear as a third.
 *
 * <p>All numbers live in {@link #GIFT} and the few constants next to it, as plain literals: {@code tools/might_sim.py} reads them
 * from this file, so the simulator and the game cannot drift apart. Every function that turns numbers into numbers is pure and bounded
 * ({@link #gift}, {@link #rating}, {@link #spellMult(int, int)}) and is tested without a world. Everything the game does with them goes
 * through {@code Bloodline.modifier}: transient attribute modifiers keyed by id, so nothing stacks on relog, clone or respec.
 */
final class Might {
  private Might() {}

  static final int MAX_LEVEL = 100;

  // Columns of GIFT. Each is "at Blood Level 1" and "plus per Blood Level after the first".
  static final int DMG = 0, HASTE = 2, HP = 4, ARMOR = 6, MOVE = 8, REGEN = 10, WARD = 12, CRIT = 14, STEAL = 16, REACH = 18, TOUGH = 20, CLAW = 22, NIGHT = 23, CRIT_DMG = 24;

  /**
   * One row per pact (vampire, werewolf, hunter). Pairs of (at level 1, per level): melee damage multiplier, attack speed,
   * maximum health, armour points, movement speed, regeneration per second, damage ward (fraction), critical chance, lifesteal,
   * reach, toughness; then claws (flat damage), night damage bonus and critical damage bonus.
   */
  static final double[][] GIFT = {
    {.55, .0300,  .18, .0010,   8, .45,  1.0, .045,  .12, .0011,  .25, .0080,  .06, .0012,  .04, .0006,  .05, .00040,  0, 0,  0, .020,  1, .20, .10},
    {.80, .0340,  .10, .0007,  14, .55,  2.0, .060,  .07, .0007,  .45, .0180,  .07, .0010,  .03, .0004,  .00, .00000,  0, 0,  0, .030,  3, .00, .05},
    {.52, .0270,  .15, .0010,   8, .42,  3.5, .100,  .03, .0004,  .20, .0060,  .14, .0016,  .09, .0010,  .00, .00000,  .60, .0100,  1, .040,  1, .00, .25},
  };

  /** What a stage adds on top of the level curve: stage II needs a Trial, stage III the three Sovereigns. */
  static final double STAGE_DMG = .10, STAGE_HP = 6, STAGE_ARMOR = 1;

  /** Hard ceilings so no sum of levels, stages and webs can break the game's own limits. */
  static final double MOB_HIT_CAP = .40, STEAL_HIT_CAP = .012;
  static final double CAP_MOVE = .32, CAP_WARD = .45, CAP_HASTE = .55, CAP_CRIT = .45, CAP_STEAL = .20, CAP_REACH = 2.0;

  /** Rating constants: a reference iron sword, the hit that armour is measured against, the scale of the number shown. */
  static final double REF_WEAPON = 7, REF_HIT = 8, SCALE = 50, SWING = 1.6;

  /** What the path gives at a Blood Level and stage. Every field is bounded. */
  record Gift(double dmg, double claw, double haste, double hp, double armor, double tough, double move, double regen, double ward,
      double crit, double critDmg, double steal, double reach, double night) {
    static final Gift NONE = new Gift(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
  }

  private static double at(double[] g, int col, int lv) {
    return g[col] + g[col + 1] * lv;
  }

  static Gift gift(int pact, int level, int stage) {
    if (pact < 1 || pact > GIFT.length) return Gift.NONE;
    var g = GIFT[pact - 1];
    int lv = Math.clamp(level, 1, MAX_LEVEL) - 1, st = Math.clamp(stage, 1, 3) - 1;
    return new Gift(
        at(g, DMG, lv) + STAGE_DMG * st,
        g[CLAW],
        Math.min(CAP_HASTE, at(g, HASTE, lv)),
        at(g, HP, lv) + STAGE_HP * st,
        at(g, ARMOR, lv) + STAGE_ARMOR * st,
        at(g, TOUGH, lv),
        Math.min(CAP_MOVE, at(g, MOVE, lv)),
        at(g, REGEN, lv),
        Math.min(CAP_WARD, at(g, WARD, lv)),
        Math.min(CAP_CRIT, at(g, CRIT, lv)),
        g[CRIT_DMG],
        Math.min(CAP_STEAL, at(g, STEAL, lv)),
        Math.min(CAP_REACH, at(g, REACH, lv)),
        g[NIGHT]);
  }

  /** Spell strength: tracks the melee multiplier so arts keep pace with the blade. Wire into Spellcraft.powerMult (docs/MIGHT.md). */
  static double spellMult(int level, int stage) {
    return 1 + .30 + .028 * (Math.clamp(level, 1, MAX_LEVEL) - 1) + STAGE_DMG * (Math.clamp(stage, 1, 3) - 1);
  }

  /** 1.0 for a mortal or anyone without a pact: the hook another module multiplies its art damage by. */
  static float spellMult(ServerPlayer p) {
    if (get(p, "path") == 0) return 1f;
    return (float) spellMult(Web.level(p), Noctis.stage(p));
  }

  // ------------------------------------------------------------------ the world rises with the player

  /**
   * What a Noctis body is multiplied by for a player of a given Blood Level (linear between the anchors): health and damage, never under 1. The
   * numbers come from tools/might_sim.py --solve: a pack of three of them costs about a third of a level-appropriate player's health.
   */
  static final double[] ZONE_LEVEL = {1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100};
  static final double[] ZONE_HP = {1, 3.2, 4.8, 7, 12, 15, 17, 21, 28, 34, 38};
  static final double[] ZONE_DMG = {1, 1.3, 1.8, 3, 4.6, 5.3, 5.8, 6.6, 8.5, 9.8, 10.5};
  /** Natives of the Overworld and the Limiar stop growing at this level (past it they are what the player has outgrown); raids use the zone eased toward 1. */
  static final int NATIVE_CAP = 30;
  static final double RAID_EASE = .6;

  /** Health and damage multipliers for a player of this Blood Level; {@code ease} below 1 pulls both toward 1 (raids come in numbers). */
  static double[] zone(int level, double ease) {
    double lv = Math.clamp(level, 1, MAX_LEVEL);
    double h = 1, d = 1;
    for (int i = 1; i < ZONE_LEVEL.length; i++) {
      if (lv <= ZONE_LEVEL[i]) {
        double t = (lv - ZONE_LEVEL[i - 1]) / (ZONE_LEVEL[i] - ZONE_LEVEL[i - 1]);
        h = ZONE_HP[i - 1] + (ZONE_HP[i] - ZONE_HP[i - 1]) * t;
        d = ZONE_DMG[i - 1] + (ZONE_DMG[i] - ZONE_DMG[i - 1]) * t;
        break;
      }
      h = ZONE_HP[i];
      d = ZONE_DMG[i];
    }
    return new double[] {1 + (Math.max(1, h) - 1) * ease, 1 + (Math.max(1, d) - 1) * ease};
  }

  /** The highest Blood Level among bound players near a spot, or 0 when nobody bound is near. */
  static int nearestLevel(net.minecraft.world.level.Level l, net.minecraft.world.phys.Vec3 at) {
    int best = 0;
    for (var p : l.players())
      if (p instanceof ServerPlayer sp && !sp.isSpectator() && get(sp, "path") != 0 && sp.distanceToSqr(at) < 128 * 128) best = Math.max(best, Web.level(sp));
    return best;
  }

  /** The health a body is worth for Blood XP: what it had before any rise of the world, so a stronger world does not pay more. */
  static double xpHealth(LivingEntity victim) {
    int xp = victim.getPersistentData().getIntOr("xpHp", 0);
    return xp > 0 ? xp : victim.getMaxHealth();
  }

  /** Health the game's 1024 limit cannot hold is carried as a tag and paid back by tougher skin (Sovereigns.tough). */
  static void setHealth(net.minecraft.world.entity.Mob m, double health) {
    var hp = m.getAttribute(Attributes.MAX_HEALTH);
    if (hp == null) return;
    hp.setBaseValue(Math.min(1024, health));
    if (health > 1024) m.getPersistentData().putInt("virtualHp", (int) Math.min(Integer.MAX_VALUE, Math.round(health)));
    else m.getPersistentData().remove("virtualHp");
    m.setHealth(m.getMaxHealth());
  }

  /** The health of a body counting what is above the limit. */
  static double fullHealth(LivingEntity m) {
    int v = m.getPersistentData().getIntOr("virtualHp", 0);
    return v > 1024 ? v : m.getMaxHealth();
  }

  /** Raises a body to the player's world: once per body (tagged), never when no bound player is near. */
  static void zoneBody(net.minecraft.world.entity.Mob m, int level, double ease) {
    if (level <= 0 || m.getPersistentData().getIntOr("mightZone", 0) != 0) return;
    var z = zone(level, ease);
    if (z[0] <= 1.001 && z[1] <= 1.001) return;
    double before = fullHealth(m);
    var dmg = m.getAttribute(Attributes.ATTACK_DAMAGE);
    if (m.getPersistentData().getIntOr("xpHp", 0) == 0) m.getPersistentData().putInt("xpHp", (int) Math.round(before));
    m.getPersistentData().putInt("mightHp", (int) Math.round(before));
    if (dmg != null) m.getPersistentData().putDouble("mightDmg", dmg.getBaseValue());
    setHealth(m, before * z[0]);
    if (dmg != null) dmg.setBaseValue(Math.min(2048, dmg.getBaseValue() * z[1]));
    m.getPersistentData().putInt("mightZone", level);
  }

  /** Takes back a rise of the world (to raise the body to another measure) or, when its stats were rewritten, just forgets it. */
  static void rezone(net.minecraft.world.entity.Mob m, int level, double ease, boolean rewritten) {
    var tag = m.getPersistentData();
    if (!rewritten && tag.getIntOr("mightZone", 0) != 0) {
      setHealth(m, tag.getIntOr("mightHp", (int) fullHealth(m)));
      var dmg = m.getAttribute(Attributes.ATTACK_DAMAGE);
      if (dmg != null) dmg.setBaseValue(tag.getDoubleOr("mightDmg", dmg.getBaseValue()));
    }
    tag.remove("mightZone");
    if (rewritten) tag.remove("xpHp");
    zoneBody(m, level, ease);
  }

  // ------------------------------------------------------------------ the rating

  /** Everything the rating reads: one side of a fight in plain numbers. {@code rate} is hits a second, {@code ward} a fraction. */
  record Stats(double hp, double hit, double rate, double armor, double tough, double crit, double critDmg, double steal, double regen, double ward) {}

  /** Vanilla armour: the share of a hit of {@code dmg} that armour takes away. */
  static double mitigation(double armor, double tough, double dmg) {
    return Math.min(20, Math.max(armor / 5, armor - dmg / (2 + tough / 4))) / 25;
  }

  /** Damage a second against a defenceless target, critical strikes included. */
  static double dps(Stats s) {
    return Math.max(0, s.hit) * Math.max(0, s.rate) * (1 + Math.min(1, s.crit) * (.5 + s.critDmg));
  }

  /** Hit points that count: health through armour and ward, a little more for lifesteal and regeneration. */
  static double ehp(Stats s) {
    double take = Math.max(.05, (1 - Math.min(.9, s.ward)) * (1 - mitigation(Math.min(30, s.armor), s.tough, REF_HIT)));
    double hp = Math.max(1, s.hp);
    return hp / take * (1 + 2 * Math.min(.5, s.steal) + 10 * Math.max(0, s.regen) / hp);
  }

  /** The Power Level: the square root of damage a second times effective health, so doubling both doubles it (a fair fight is equal numbers). */
  static int rating(Stats s) {
    double v = SCALE * Math.sqrt(dps(s) * ehp(s));
    return (int) Math.clamp(Math.round(v), 0, 9_999_999);
  }

  /** Tier thresholds of the Power Level and their titles: 0 is a mortal's. Aura and glow follow the tier. */
  static final int[] TIER_AT = {0, 1400, 4200, 9500, 19000, 30000};
  static final String[] TIER_NAME = {T.n("Mortal"), T.n("Awakened"), T.n("Bloodbound"), T.n("Dread"), T.n("Calamity"), T.n("Mythic")};

  static int tier(int power) {
    int t = 0;
    for (int i = 1; i < TIER_AT.length; i++) if (power >= TIER_AT[i]) t = i;
    return t;
  }

  /** How a creature of power {@code other} reads against power {@code mine}: 0 harmless, 1 weaker, 2 even, 3 stronger, 4 far stronger. */
  static int threat(int mine, int other) {
    if (other <= 0) return 0;
    double r = other / (double) Math.max(1, mine);
    return r < .2 ? 0 : r < .7 ? 1 : r < 1.3 ? 2 : r < 2.2 ? 3 : 4;
  }

  static final String[] THREAT_NAME = {T.n("Harmless"), T.n("Weaker"), T.n("Even"), T.n("Stronger"), T.n("Far stronger")};

  // ------------------------------------------------------------------ the player

  /** The numbers a bound player's rating reads (the path's gift, the Web's totals and the real armour and health the player has). */
  static Stats stats(ServerPlayer p) {
    int f = get(p, "path");
    var g = gift(f, Web.level(p), Noctis.stage(p));
    var t = Web.totals(p);
    double web = f == 0 ? 0 : t.stat()[Web.Stat.DAMAGE.ordinal()] / 100;
    double haste = f == 0 ? 0 : t.stat()[Web.Stat.ATTACK_SPEED.ordinal()] / 100;
    double crit = f == 0 ? 0 : t.stat()[Web.Stat.CRIT_CHANCE.ordinal()] / 100 + g.crit;
    double critDmg = f == 0 ? 0 : t.stat()[Web.Stat.CRIT_DAMAGE.ordinal()] / 100 + g.critDmg;
    double steal = f == 0 ? 0 : t.stat()[Web.Stat.LIFESTEAL.ordinal()] / 100 + g.steal;
    double regen = f == 0 ? 0 : t.stat()[Web.Stat.REGEN.ordinal()] + g.regen;
    return new Stats(
        p.getMaxHealth(),
        (REF_WEAPON + g.claw) * (1 + web) * (1 + g.dmg),
        SWING * (1 + haste + g.haste),
        p.getAttributeValue(Attributes.ARMOR),
        p.getAttributeValue(Attributes.ARMOR_TOUGHNESS),
        crit, critDmg, steal, regen, g.ward);
  }

  /** The Power Level of a player: 0 a mortal in nothing, about a thousand for a mortal in iron, a few thousand once bound. */
  static int powerLevel(ServerPlayer p) {
    return rating(stats(p));
  }

  static int tier(ServerPlayer p) {
    return tier(powerLevel(p));
  }

  // ------------------------------------------------------------------ other creatures

  /** A hit per second is a fair reading of a melee monster that also has to walk. */
  static final double MOB_RATE = .75, BOSS_PRESENCE = 1.6;

  /** The Power Level of anything that is not a player, from its real attributes, or from the boss tables for the bosses. */
  static int powerLevel(LivingEntity e) {
    if (e instanceof ServerPlayer p) return powerLevel(p);
    if (!e.isAlive()) return 0;
    double hp = e.getMaxHealth(), armor = e.getAttributeValue(Attributes.ARMOR), tough = e.getAttributeValue(Attributes.ARMOR_TOUGHNESS);
    double hit = e.getAttributes().hasAttribute(Attributes.ATTACK_DAMAGE) ? e.getAttributeValue(Attributes.ATTACK_DAMAGE) : 0;
    double rate = MOB_RATE;
    if (e instanceof Dread.Boss b) {
      var k = b.kindData();
      hp = k.hp();
      hit = bossHit(Dread.DAMAGE[b.kind()]);
      rate = BOSS_PRESENCE * BOSS_RATE;
    } else if (Sovereigns.boss(e) > 0) {
      hp = e.getPersistentData().getIntOr("virtualHp", (int) hp);
      boolean king = e.getPersistentData().getIntOr("ancient", 0) == 1;
      hit = bossHit(king ? Sovereigns.KING_SLAM : Sovereigns.THRESHOLD_SLAM);
      rate = BOSS_PRESENCE * BOSS_RATE;
    } else if (hit <= 0) return 0;
    else if (e instanceof net.minecraft.world.entity.monster.Monster m && hit < 3) hit = 3;
    return rating(new Stats(hp, hit, rate, armor, tough, 0, 0, 0, 0, 0));
  }

  /** A boss's typical blow is 8 times its damage multiplier and lands about one time in eight a second (a hit every 4 s, half dodged). */
  static final double BOSS_RATE = .125, BOSS_TYPICAL = 8;

  static double bossHit(double multiplier) {
    return BOSS_TYPICAL * multiplier;
  }

  // ------------------------------------------------------------------ attributes

  private static final AttributeModifier.Operation ADD = AttributeModifier.Operation.ADD_VALUE;
  private static final AttributeModifier.Operation BASE = AttributeModifier.Operation.ADD_MULTIPLIED_BASE;
  private static final AttributeModifier.Operation TOTAL = AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL;

  /** Ids of every modifier Might owns: respec and the end of a pact clear exactly these. */
  static final String[] IDS = {"might_health", "might_claws", "might_damage", "might_haste", "might_armor", "might_tough", "might_stride",
      "might_reach", "might_step", "might_leap", "might_fall"};

  private static void mod(ServerPlayer p, net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> a, String id, double v, AttributeModifier.Operation op) {
    Bloodline.modifier(p, a, id, v, op);
  }

  /** Puts a player's modifiers where the pact, level and stage say (all zero without a pact). Idempotent. */
  static void apply(ServerPlayer p) {
    int f = get(p, "path");
    var g = f == 0 ? Gift.NONE : gift(f, Web.level(p), Noctis.stage(p));
    double before = p.getMaxHealth();
    mod(p, Attributes.MAX_HEALTH, "might_health", Math.round(g.hp), ADD);
    mod(p, Attributes.ATTACK_DAMAGE, "might_claws", g.claw, ADD);
    mod(p, Attributes.ATTACK_DAMAGE, "might_damage", Math.round(g.dmg * 1000) / 1000.0, TOTAL);
    mod(p, Attributes.ATTACK_SPEED, "might_haste", Math.round(g.haste * 1000) / 1000.0, BASE);
    mod(p, Attributes.ARMOR, "might_armor", Math.round(g.armor * 10) / 10.0, ADD);
    mod(p, Attributes.ARMOR_TOUGHNESS, "might_tough", g.tough, ADD);
    mod(p, Attributes.MOVEMENT_SPEED, "might_stride", Math.round(g.move * 1000) / 1000.0, BASE);
    mod(p, Attributes.ENTITY_INTERACTION_RANGE, "might_reach", Math.round(g.reach * 100) / 100.0, ADD);
    mod(p, Attributes.STEP_HEIGHT, "might_step", f == 2 ? .4 : 0, ADD);
    mod(p, Attributes.JUMP_STRENGTH, "might_leap", f == 2 ? .10 : f == 1 ? .06 : 0, ADD);
    mod(p, Attributes.FALL_DAMAGE_MULTIPLIER, "might_fall", f == 0 ? 0 : -.5, TOTAL);
    double after = p.getMaxHealth();
    if (after > before) p.heal((float) (after - before));   // the new hearts arrive full
    else if (p.getHealth() > after) p.setHealth((float) after);
  }

  /** Heals, plays the sound and sets the aura: called when a soul binds to a pact. */
  static void awaken(ServerPlayer p) {
    apply(p);
    p.setHealth(p.getMaxHealth());
    if (p.level() instanceof ServerLevel l) {
      l.playSound(null, p.blockPosition(), SoundEvents.BEACON_ACTIVATE, SoundSource.PLAYERS, 1.2f, .6f);
      l.sendParticles(ParticleTypes.END_ROD, p.getX(), p.getY() + 1, p.getZ(), 40, .5, .9, .5, .12);
    }
    MightNet.send(p, true);
  }

  // ------------------------------------------------------------------ the game loop

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Might::tick);
    bus.addListener(Might::incoming);
    bus.addListener(Might::outgoing);
    bus.addListener(Might::dealt);
    bus.addListener(MightNet::logout);
  }

  /** Once a second: rewrite the modifiers (a no-op when nothing changed), regenerate, and tell the client. */
  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 10 != 7) return;
    int f = get(p, "path");
    if (p.tickCount % 20 == 7) apply(p);
    if (f != 0 && p.tickCount % 20 == 7) {
      var g = gift(f, Web.level(p), Noctis.stage(p));
      double regen = Callings.regen(p, g.regen);
      if (regen > 0 && p.getHealth() < p.getMaxHealth() && p.getHealth() > 0) p.heal((float) regen);
    }
    MightNet.send(p, false);
  }

  /** Night strength and the werewolf's rage on the blade. */
  static void outgoing(LivingIncomingDamageEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getSource().getDirectEntity() != p) return;
    int f = get(p, "path");
    if (f == 0) return;
    var g = gift(f, Web.level(p), Noctis.stage(p));
    float amount = e.getAmount();
    if (g.night > 0 && (!p.level().isBrightOutside() || Bloodline.dark(p))) amount *= 1 + (float) g.night;
    if (f == 2 && p.getHealth() < p.getMaxHealth() * .5f) amount *= 1.15f;
    e.setAmount(amount);
  }

  /** The ward: a share of every blow that is not the void, and a little more against the two other kinds for the hunter. */
  static void incoming(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || e.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return;
    int f = get(p, "path");
    if (f == 0) return;
    var g = gift(f, Web.level(p), Noctis.stage(p));
    double take = 1 - g.ward;
    if (f == 3 && kin(e.getSource().getEntity())) take *= .85;
    double dealt = e.getAmount() * take;
    if (e.getSource().getEntity() instanceof net.minecraft.world.entity.Mob) dealt = Math.min(dealt, p.getMaxHealth() * MOB_HIT_CAP);
    e.setAmount((float) dealt);
  }

  /** A creature of the vampire or werewolf kind (the hunter's quarry). */
  static boolean kin(net.minecraft.world.entity.Entity attacker) {
    if (attacker == null) return false;
    int c = Clans.faction(attacker);
    if (c == 1 || c == 2) return true;
    if (attacker instanceof Fiends.Fiend fi) {
      String id = fi.data().id();
      return id.contains("vampire") || id.contains("werewolf") || id.contains("feral") || id.contains("wolf");
    }
    return false;
  }

  static void dealt(LivingDamageEvent.Post e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getSource().getDirectEntity() != p || e.getHealthDamage() <= 0) return;
    int f = get(p, "path");
    if (f == 0) return;
    double steal = gift(f, Web.level(p), Noctis.stage(p)).steal;
    if (steal > 0) p.heal((float) Math.min(e.getHealthDamage() * steal, p.getMaxHealth() * STEAL_HIT_CAP));
  }

  /** Extra critical chance and damage from the pact, added to the Web's in Web.outgoing. */
  static double critChance(ServerPlayer p) {
    int f = get(p, "path");
    return f == 0 ? 0 : gift(f, Web.level(p), Noctis.stage(p)).crit;
  }

  static double critDamage(ServerPlayer p) {
    int f = get(p, "path");
    return f == 0 ? 0 : gift(f, Web.level(p), Noctis.stage(p)).critDmg;
  }
}
