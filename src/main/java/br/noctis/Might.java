package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageTypes;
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
    {.60, .0320,  .18, .0010,  10, .50,  1.0, .045,  .12, .0011,  .25, .0080,  .06, .0012,  .04, .0006,  .05, .00040,  0, 0,  0, .020,  1, .20, .10},
    {.78, .0330,  .10, .0007,  12, .50,  2.0, .060,  .07, .0007,  .45, .0180,  .07, .0010,  .03, .0004,  .00, .00000,  0, 0,  0, .030,  3, .00, .05},
    {.55, .0280,  .15, .0010,   9, .44,  3.5, .100,  .03, .0004,  .20, .0060,  .14, .0016,  .09, .0010,  .00, .00000,  .60, .0100,  1, .040,  1, .00, .25},
  };

  /** What a stage adds on top of the level curve: stage II needs a Trial, stage III the three Sovereigns. */
  static final double STAGE_DMG = .10, STAGE_HP = 6, STAGE_ARMOR = 1;

  /** Hard ceilings so no sum of levels, stages and webs can break the game's own limits. */
  static final double MOB_HIT_CAP = .40, STEAL_HIT_CAP = .012;
  /** The werewolf's rage (+RAGE_BONUS damage below RAGE_BELOW of its health) and the hunter's thick skin against the two other kinds (takes KIN_TAKE of the blow). */
  static final double RAGE_BELOW = .5, RAGE_BONUS = .15, KIN_TAKE = .85;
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

  /**
   * Arts follow the pact's blade, and the blade climbs the gear tiers. The first factor of {@link #spellMult} is the melee multiplier of the
   * pact's own gift (so a werewolf's art keeps pace with its claws and a hunter's with its lighter blow); this is the second: the arts' own
   * tier curve. It started as the sword's five tiers (6 to 12 damage, x1.0 to x2.0), but then an art at level 10 dealt less than one swing and
   * a bound player's rotation delivered 8 to 20 percent of the weapon (tools/might_sim.py, "arts rotation"), so it now opens at x1.25 and
   * the climb is gentler. Linear between the anchors.
   */
  static final double[] ART_LEVEL = {1, 18, 40, 70, 100};
  static final double[] ART_GEAR = {1.25, 1.45, 1.60, 1.75, 1.80};

  static double artGear(int level) {
    double lv = Math.clamp(level, 1, MAX_LEVEL);
    for (int i = 1; i < ART_LEVEL.length; i++)
      if (lv <= ART_LEVEL[i]) return ART_GEAR[i - 1] + (ART_GEAR[i] - ART_GEAR[i - 1]) * (lv - ART_LEVEL[i - 1]) / (ART_LEVEL[i] - ART_LEVEL[i - 1]);
    return ART_GEAR[ART_GEAR.length - 1];
  }

  /**
   * Spell strength of a pact at a Blood Level and stage: {@code (1 + the gift's melee multiplier) x artGear}. The Blood Web's Art Power still
   * applies on top in {@code Web.outgoing}. Exactly 1 for a pact that does not exist. Wired into Spellcraft.powerMult in Noctis and applied there
   * once, to every hit of every art, power and cue (docs/POWERS.md 1.3).
   */
  static double spellMult(int pact, int level, int stage) {
    if (pact < 1 || pact > GIFT.length) return 1;
    return (1 + gift(pact, level, stage).dmg()) * artGear(level);
  }

  /** 1.0 for a mortal or anyone without a pact: the hook another module multiplies its art damage by. */
  static float spellMult(ServerPlayer p) {
    int f = get(p, "path");
    if (f == 0) return 1f;
    return (float) spellMult(f, Web.level(p), Noctis.stage(p));
  }

  // ------------------------------------------------------------------ the flow: energy a blow feeds into the arts

  /**
   * Blood Energy a bound player gains for every blow of a blade or a missile that hurts a foe, by Blood Level (linear between the anchors;
   * {@code tools/might_sim.py} reads the table and plays an energy-limited rotation of five arts beside the weapon, "arts rotation"). Before
   * this the pact fed its arts a trickle and a kill; the rotation then delivered 8 to 50 percent of the weapon and the pacing model's x1.5 was
   * optimistic. The three rows are the identities of the pacts: the werewolf feeds on its own violence (the most a blow), the vampire on the
   * blood it spills, the hunter on discipline (little a blow, its energy is time: {@code PassiveEnergy}). Gear adds {@code GearEnergy.energyOnHit}.
   */
  static final double[] FLOW_LEVEL = {1, 10, 30, 60, 80, 100};
  static final double[][] FLOW_HIT = {
    {6.40, 6.20, 3.80, 1.90, 1.15, 1.20},
    {7.00, 7.30, 5.40, 2.90, 1.45, 1.60},
    {4.60, 2.00, 0.90, 0.67, 0.25, 0.27},
  };

  /** The share of {@link #hitEnergy} a blow pays with no gear at all; the rest comes from the gear's energy a hit ({@code GearEnergy.energyOnHit}), up to the table. */
  static final double FLOW_BARE = .5;

  /** What one blow feeds a player whose gear gives {@code gear} energy a hit: {@code min(table, table x FLOW_BARE + gear)}. */
  static double blowEnergy(int pact, int level, double gear) {
    double f = hitEnergy(pact, level);
    return Math.min(f, f * FLOW_BARE + Math.max(0, gear));
  }

  /** Energy a blow of a bound player of this pact and Blood Level feeds the arts at most. 0 for no pact. */
  static double hitEnergy(int pact, int level) {
    if (pact < 1 || pact > FLOW_HIT.length) return 0;
    double lv = Math.clamp(level, 1, MAX_LEVEL);
    var row = FLOW_HIT[pact - 1];
    for (int i = 1; i < FLOW_LEVEL.length; i++)
      if (lv <= FLOW_LEVEL[i]) return row[i - 1] + (row[i] - row[i - 1]) * (lv - FLOW_LEVEL[i - 1]) / (FLOW_LEVEL[i] - FLOW_LEVEL[i - 1]);
    return row[row.length - 1];
  }

  /**
   * Feeds the arts: a blade or a missile that really hurt a hostile creature pays {@link #hitEnergy} (plus the gear's energy a hit). Not spells
   * (they are what the energy buys), not animals, pets or armour stands (no farming), nothing to a mortal.
   */
  static void feed(LivingDamageEvent.Post e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0) return;
    int f = get(p, "path");
    if (f == 0) return;
    var src = e.getSource();
    boolean blade = src.is(DamageTypes.PLAYER_ATTACK) && src.getDirectEntity() == p;
    boolean shot = src.is(DamageTypeTags.IS_PROJECTILE) && src.getDirectEntity() != p && src.getDirectEntity() != null;
    if (!blade && !shot) return;
    var t = e.getEntity();
    boolean hostile = t instanceof net.minecraft.world.entity.monster.Enemy || t instanceof net.minecraft.world.entity.Mob m && m.getTarget() == p;
    if (!hostile || !Spellcraft.foe(p, t)) return;
    GearEnergy.give(p, blowEnergy(f, Web.level(p), GearEnergy.energyOnHit(p)));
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
  static final double RAID_EASE = .4;
  /** A named enemy (Nemesis) is an elite, not one of a raid's bodies: it takes much more of the rise in health than a raider and a little more in damage (docs/MIGHT.md section 6). */
  static final double NEMESIS_HP_EASE = 5, NEMESIS_DMG_EASE = .57;

  /** Health and damage multipliers for a player of this Blood Level; {@code ease} below 1 pulls both toward 1 (raids come in numbers). */
  static double[] zone(int level, double ease) {
    return zone(level, ease, ease);
  }

  /** The same with a separate ease for health and for damage. */
  static double[] zone(int level, double easeHp, double easeDmg) {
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
    return new double[] {1 + (Math.max(1, h) - 1) * easeHp, 1 + (Math.max(1, d) - 1) * easeDmg};
  }

  /**
   * Elites: the lone-enemy fix. Natives stop growing at {@link #NATIVE_CAP}, so past it a lone Overworld or Limiar body is harmless to a
   * build that lifesteals and regenerates (tools/might_sim.py, "lone enemies"). From there a growing share of the bodies that spawn for a
   * veteran are Elites: raised to the veteran's own level (not the cap) and then made {@link #ELITE_HP} times as tough and {@link #ELITE_DMG} times as
   * hard-hitting, so that one of them alone is a fight of seven or eight seconds that costs a veteran a fifth of a bar (the model:
   * docs/BALANCE.md, "Lone enemies"). Nothing else about the body changes (same Blood XP: the health it is worth is still the base one).
   */
  static final double ELITE_HP = 3, ELITE_DMG = 1.4, ELITE_MAX_CHANCE = .30;

  /** The share of natives that spawn as Elites around a player of this fair level: 0 up to the native cap, then linear to 30 percent at level 100. */
  static double eliteChance(int level) {
    if (level <= NATIVE_CAP) return 0;
    return Math.min(ELITE_MAX_CHANCE, ELITE_MAX_CHANCE * (Math.min(level, MAX_LEVEL) - NATIVE_CAP) / (MAX_LEVEL - NATIVE_CAP));
  }

  /** Makes a native (already raised to the cap) an Elite when {@code roll} (uniform in [0, 1)) falls under the chance. True when it did. */
  static boolean elite(net.minecraft.world.entity.Mob m, int level, double roll) {
    if (roll >= eliteChance(level) + (level > NATIVE_CAP ? ProgData.T_ELITE * Progress.tormentNear(m.level(), m.position()) : 0) || m.getPersistentData().getIntOr("mightElite", 0) != 0) return false;
    var name = m.getName();
    rezone(m, level, 1.0, 1.0, false);
    setHealth(m, fullHealth(m) * ELITE_HP);
    var dmg = m.getAttribute(Attributes.ATTACK_DAMAGE);
    if (dmg != null) dmg.setBaseValue(Math.min(2048, dmg.getBaseValue() * ELITE_DMG));
    m.getPersistentData().putInt("mightElite", level);
    m.setCustomName(T.tr("Elite %s", name));
    return true;
  }

  /** A low-level friend holds the world back: the world never rises more than this many Blood Levels above the lowest bound player near. */
  static final int FAIR_MARGIN = 10;
  /** Bound players within this many blocks (squared would be 128 x 128) count for the world around a spot; those past NEAR_CORE count half. */
  static final double NEAR_RANGE = 128, NEAR_CORE = 64;

  /**
   * The Blood Level the world rises to for a group of bound players (pure, 0 when empty): the weighted mean of their levels, never more
   * than {@link #FAIR_MARGIN} above the lowest. Alone this is the player's own level; a level-1 friend beside a level-40 player gives 11,
   * not 40, so the friend is not met by monsters made for the veteran. Weights are 1 near and 0.5 far (see {@link #NEAR_CORE}).
   */
  static int fairLevel(int[] levels, double[] weights) {
    double sum = 0, w = 0;
    int low = Integer.MAX_VALUE;
    for (int i = 0; i < levels.length; i++) {
      double k = weights == null || i >= weights.length ? 1 : Math.max(0, weights[i]);
      sum += Math.clamp(levels[i], 1, MAX_LEVEL) * k;
      w += k;
      low = Math.min(low, Math.clamp(levels[i], 1, MAX_LEVEL));
    }
    if (levels.length == 0 || w <= 0) return 0;
    return (int) Math.round(Math.min(sum / w, low + FAIR_MARGIN));
  }

  /** The Blood Level the world rises to around a spot (see {@link #fairLevel}), or 0 when no bound player is near. */
  static int nearestLevel(net.minecraft.world.level.Level l, net.minecraft.world.phys.Vec3 at) {
    int[] lv = new int[8];
    double[] wt = new double[8];
    int n = 0;
    for (var p : l.players()) {
      if (!(p instanceof ServerPlayer sp) || sp.isSpectator() || get(sp, "path") == 0) continue;
      double d2 = sp.distanceToSqr(at);
      if (d2 >= NEAR_RANGE * NEAR_RANGE) continue;
      if (n == lv.length) {
        lv = java.util.Arrays.copyOf(lv, n * 2);
        wt = java.util.Arrays.copyOf(wt, n * 2);
      }
      lv[n] = Web.level(sp);
      wt[n++] = d2 <= NEAR_CORE * NEAR_CORE ? 1 : .5;
    }
    return fairLevel(java.util.Arrays.copyOf(lv, n), java.util.Arrays.copyOf(wt, n));
  }

  /** How much of the rise of the world a vanilla difficulty keeps: peaceful none, easy three quarters, normal and hard all (hard adds vanilla's own x1.5 on every blow). */
  static double difficultyEase(net.minecraft.world.Difficulty d) {
    return switch (d) {
      case PEACEFUL -> 0;
      case EASY -> .75;
      default -> 1;
    };
  }

  /** Extra health a boss gets for every other bound player fighting it (it takes less of each blow), at most {@link #PARTY_MAX} fighters count. */
  static final double PARTY_STEP = .6;
  static final int PARTY_MAX = 5;
  static final double PARTY_RANGE = 48;

  /** What a boss's health is multiplied by for a party of {@code engaged} bound players: 1 alone, +60 percent for each other (up to five). */
  static double partyFactor(int engaged) {
    return 1 + PARTY_STEP * (Math.clamp(engaged, 1, PARTY_MAX) - 1);
  }

  /** The party factor of a boss right now: living, bound, non-spectating players near it. */
  static double partyFactor(LivingEntity boss) {
    if (!(boss.level() instanceof ServerLevel l)) return 1;
    int n = 0, torment = Integer.MAX_VALUE;
    for (var p : l.players()) {
      if (!p.isAlive() || p.isSpectator() || p.isCreative() || get(p, "path") == 0 || p.distanceToSqr(boss) >= PARTY_RANGE * PARTY_RANGE) continue;
      n++;
      torment = Math.min(torment, Progress.tormentOf(p));
    }
    return partyFactor(n) * (n == 0 ? 1 : ProgData.bossHp(torment));
  }

  /** Self-heal of a body whose health is virtual: past the 1024 limit one point of the bar is worth many points of damage, so a heal is held to a thousandth of the bar. */
  static final double HEAL_BAR_SHARE = .001;

  static float healAmount(float amount, double virtualHp) {
    return virtualHp > 1024 ? (float) Math.min(amount, 1024 * HEAL_BAR_SHARE) : amount;
  }

  /** A boss heals itself: held by {@link #healAmount} when its health is virtual. Use instead of {@code heal} for fight mechanics (not for resting). */
  static void healBoss(LivingEntity e, float amount) {
    double virtual = e instanceof Dread.Boss b ? b.kindData().hp() : e.getPersistentData().getIntOr("virtualHp", 0);
    e.heal(healAmount(amount, virtual));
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

  /**
   * Forgets every rise a body was given (world zone, Elite, virtual health) without touching its attributes, for a body whose health and damage are about to be
   * written afresh. Left behind, a stale virtual health is read by {@link #fullHealth} as the base of the next rise and compounds it.
   */
  static void forgetRise(net.minecraft.world.entity.Mob m) {
    var tag = m.getPersistentData();
    for (var key : new String[] {"virtualHp", "mightZone", "mightElite", "mightHp", "mightDmg"}) tag.remove(key);
  }

  /** How many points of damage one point on the 1024 bar stands for: 1 for ordinary bodies, virtual health over 1024 for bosses. */
  static double virtualScale(LivingEntity e) {
    double virtual = e instanceof Dread.Boss b ? b.kindData().hp() : e.getPersistentData().getIntOr("virtualHp", 0);
    return virtual > 1024 ? virtual / 1024.0 : 1;
  }

  /** The health of a body counting what is above the limit. */
  static double fullHealth(LivingEntity m) {
    int v = m.getPersistentData().getIntOr("virtualHp", 0);
    return v > 1024 ? v : m.getMaxHealth();
  }

  /** Raises a body to the player's world: once per body (tagged), never when no bound player is near. */
  static void zoneBody(net.minecraft.world.entity.Mob m, int level, double ease) {
    zoneBody(m, level, ease, m.level().getDifficulty());
  }

  /** The same with the difficulty given: peaceful keeps the body as it is, easy keeps three quarters of the rise, normal and hard all of it. */
  static void zoneBody(net.minecraft.world.entity.Mob m, int level, double ease, net.minecraft.world.Difficulty difficulty) {
    zoneBody(m, level, ease, ease, difficulty);
  }

  static void zoneBody(net.minecraft.world.entity.Mob m, int level, double easeHp, double easeDmg, net.minecraft.world.Difficulty difficulty) {
    if (level <= 0 || m.getPersistentData().getIntOr("mightZone", 0) != 0) return;
    double k = difficultyEase(difficulty);
    var z = zone(level, easeHp * k, easeDmg * k);
    if (z[0] <= 1.001 && z[1] <= 1.001) return;
    z[0] *= ProgData.mobHp(Progress.tormentNear(m.level(), m.position()));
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
    rezone(m, level, ease, ease, rewritten);
  }

  static void rezone(net.minecraft.world.entity.Mob m, int level, double easeHp, double easeDmg, boolean rewritten) {
    var tag = m.getPersistentData();
    if (!rewritten && tag.getIntOr("mightZone", 0) != 0) {
      setHealth(m, tag.getIntOr("mightHp", (int) fullHealth(m)));
      var dmg = m.getAttribute(Attributes.ATTACK_DAMAGE);
      if (dmg != null) dmg.setBaseValue(tag.getDoubleOr("mightDmg", dmg.getBaseValue()));
    }
    tag.remove("mightZone");
    if (rewritten) tag.remove("xpHp");
    zoneBody(m, level, easeHp, easeDmg, m.level().getDifficulty());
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
    double web = f == 0 ? 0 : (t.stat()[Web.Stat.DAMAGE.ordinal()] + Progress.bonus(p, Web.Stat.DAMAGE)) / 100;
    double haste = f == 0 ? 0 : (t.stat()[Web.Stat.ATTACK_SPEED.ordinal()] + Progress.bonus(p, Web.Stat.ATTACK_SPEED)) / 100;
    double crit = f == 0 ? 0 : (t.stat()[Web.Stat.CRIT_CHANCE.ordinal()] + Progress.bonus(p, Web.Stat.CRIT_CHANCE)) / 100 + g.crit;
    double critDmg = f == 0 ? 0 : (t.stat()[Web.Stat.CRIT_DAMAGE.ordinal()] + Progress.bonus(p, Web.Stat.CRIT_DAMAGE)) / 100 + g.critDmg;
    double steal = f == 0 ? 0 : (t.stat()[Web.Stat.LIFESTEAL.ordinal()] + Progress.bonus(p, Web.Stat.LIFESTEAL)) / 100 + g.steal;
    double regen = f == 0 ? 0 : t.stat()[Web.Stat.REGEN.ordinal()] + Progress.bonus(p, Web.Stat.REGEN) + g.regen;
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
    // Transient modifiers vanish on logout and on a clone, and the game clamps health to the bare 20 when the player loads: the first
    // apply of a body brings back the SAVED FRACTION of health instead of healing the whole gift. Later applies (a new level, a new
    // stage, a new pact) heal exactly the hearts they add.
    float saved = f == 0 ? -1 : data(p).getFloatOr(HP_FRACTION, -1f);
    boolean first = SETTLED.add(p);
    if (first && saved > 0) {
      float want = (float) (Math.min(1, saved) * after);
      if (want > p.getHealth()) p.setHealth(Math.min(want, (float) after));
    } else if (after > before) p.heal((float) (after - before));   // the new hearts arrive full
    if (p.getHealth() > after) p.setHealth((float) after);
  }

  /** The health fraction a returning character comes back with (noctis tag, a float in (0, 1]). */
  static final String HP_FRACTION = "hpf";
  /** Bodies whose modifiers were written since they loaded (a relog or a clone makes a new body, which is not in the set). */
  private static final java.util.Set<ServerPlayer> SETTLED = java.util.Collections.synchronizedSet(java.util.Collections.newSetFromMap(new java.util.WeakHashMap<>()));

  /** Writes the health fraction of a settled bound player; a mortal keeps none. */
  static void remember(ServerPlayer p) {
    if (get(p, "path") == 0) {
      data(p).remove(HP_FRACTION);
      return;
    }
    if (!SETTLED.contains(p)) return;   // a body that has not been through apply yet shows the clamped health of a login: keep what was saved
    if (p.isAlive() && p.getMaxHealth() > 0) data(p).putFloat(HP_FRACTION, Math.clamp(p.getHealth() / p.getMaxHealth(), .01f, 1f));
  }

  /** The body is a new one (a relog, a clone): forget that its modifiers were ever written. Tests use this to play a login. */
  static void unsettle(ServerPlayer p) {
    SETTLED.remove(p);
  }

  /** Dying forgets the fraction: the respawned character comes back at full health. */
  static void died(net.neoforged.neoforge.event.entity.living.LivingDeathEvent e) {
    if (e.getEntity() instanceof ServerPlayer p) forget(p);
  }

  static void forget(ServerPlayer p) {
    data(p).remove(HP_FRACTION);
  }

  static void loggedOut(net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent e) {
    if (e.getEntity() instanceof ServerPlayer p) {
      remember(p);
      SETTLED.remove(p);
    }
  }

  /**
   * The walking speed Noctis gives, as a percent of a mortal's (100 is vanilla): the base value and the modifiers of the mod only (this
   * module, the Blood and the Web, accessories). No sprint, no potion, no item rune, so the Build panel does not change while running.
   */
  static int stridePercent(net.minecraft.world.entity.LivingEntity e) {
    var a = e.getAttribute(Attributes.MOVEMENT_SPEED);
    if (a == null) return 100;
    double base = a.getBaseValue(), add = 0, mulBase = 0, mulTotal = 1;
    for (var m : a.getModifiers()) {
      if (!m.id().getNamespace().equals("noctis")) continue;
      switch (m.operation()) {
        case ADD_VALUE -> add += m.amount();
        case ADD_MULTIPLIED_BASE -> mulBase += m.amount();
        case ADD_MULTIPLIED_TOTAL -> mulTotal *= 1 + m.amount();
      }
    }
    double v = (base + add) * (1 + mulBase) * mulTotal;
    return (int) Math.round(v / base * 100);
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
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Might.tick", Might::tick));
    bus.addListener(Might::incoming);
    bus.addListener(Might::outgoing);
    bus.addListener(Might::dealt);
    bus.addListener(Might::feed);
    bus.addListener(MightNet::logout);
    bus.addListener(Might::loggedOut);
    bus.addListener(Might::died);
  }

  /** Once a second: rewrite the modifiers (a no-op when nothing changed), regenerate, and tell the client. */
  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 10 != 7) return;
    int f = get(p, "path");
    if (p.tickCount % 20 == 7) {
      apply(p);
      remember(p);
    }
    if (f != 0 && p.tickCount % 20 == 7) {
      var g = gift(f, Web.level(p), Noctis.stage(p));
      double regen = Callings.regen(p, g.regen);
      if (regen > 0 && p.getHealth() < p.getMaxHealth() && p.getHealth() > 0) p.heal((float) regen);
    }
    MightNet.send(p, false);
  }

  /**
   * Night strength and the werewolf's rage on the blade. Only the blade: a spell is dealt as {@code indirectMagic(p, p)}, whose direct entity
   * is the player too, so the check on the direct entity alone also let night strength and rage multiply every art (a vampire's arts were
   * x1.2 at night, a wounded werewolf's x1.15). The sim never counted that and an art is scaled once, by {@link #spellMult}.
   */
  static void outgoing(LivingIncomingDamageEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getSource().getDirectEntity() != p || !e.getSource().is(DamageTypes.PLAYER_ATTACK)) return;
    int f = get(p, "path");
    if (f == 0) return;
    var g = gift(f, Web.level(p), Noctis.stage(p));
    float amount = e.getAmount();
    if (g.night > 0 && (!p.level().isBrightOutside() || Bloodline.dark(p))) amount *= 1 + (float) g.night;
    if (f == 2 && p.getHealth() < p.getMaxHealth() * RAGE_BELOW) amount *= 1 + (float) RAGE_BONUS;
    e.setAmount(amount);
  }

  /** The ward: a share of every blow that is not the void, and a little more against the two other kinds for the hunter. */
  static void incoming(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || e.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return;
    int f = get(p, "path");
    if (f == 0) return;
    var g = gift(f, Web.level(p), Noctis.stage(p));
    double take = 1 - g.ward;
    if (f == 3 && kin(e.getSource().getEntity())) take *= KIN_TAKE;
    if (e.getSource().getEntity() instanceof net.minecraft.world.entity.Mob) take *= ProgData.damage(Progress.tormentOf(p));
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
    // A body with virtual health takes only a sliver of each blow on its 1024 bar: lifesteal reads the blow as the boss felt it (before that skin).
    if (steal > 0) p.heal((float) Math.min(e.getHealthDamage() * virtualScale(e.getEntity()) * steal, p.getMaxHealth() * STEAL_HIT_CAP));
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
