package br.noctis;

import br.noctis.Dread.Boss;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.phys.Vec3;

/**
 * What belongs to the five Elders of the wolves alone (docs/PLAN_NEMESIS_CORE.md, Phase 5), as {@link SeatKit} holds what is each vampire's.
 * The wards, one rule for each and none of them a variation on another:
 *
 * <ul>
 *   <li><b>Hrodulf</b> takes no blow from behind. An alpha's back is the pack's; whoever circles to the rear of him is turned away and
 *       gets nothing for the trouble. The fight is a duel that is faced.
 *   <li><b>Oona Who Answers</b> has a moon. It is full for eight seconds, and she can be hurt; then it is veiled for a time that depends on
 *       how many of her hounds are still standing (more hounds, longer dark), and nothing that touches her counts. Her attack, Moonfall,
 *       strikes everywhere outside the rings of light: you run to the light, not from it.
 *   <li><b>Dagan the Lean</b> goes hungry. He takes a third less while he has fed (while his last blow is less than six seconds old), and
 *       half again as much when he has not fed for ten. The fight rewards the one who is never hit. His Scent marks one of you and he
 *       hunts only that one.
 *   <li><b>Hesper Rootbound</b> is a tree. She does not move, and bark turns away most of what is struck at her; fire is what a tree
 *       fears, and fire takes her at double. Each Root-wight of her Court that lives gives her a heart a second. Her Briar closes a ring
 *       of thorns about the one who stands nearest to her.
 *   <li><b>Jarl Bjarnulf</b> keeps the hearth. A blow from more than four blocks away is a draught and not a blow: a quarter of it is
 *       what the hall feels. The fire answers only to those who come to it.
 * </ul>
 *
 * Oona and Hesper have no clan on the Nemesis chart: their lodges are Seats of their own, their Court is raised on the spot, and their
 * betrayal is a lull (a draught of oil or salve, given in the audience) and not a Mole.
 */
final class WolfKit {
  private WolfKit() {}

  static final String MOON = "oonaMoon", FED = "daganFed", MARK = "daganMark", VEIL_AT = "oonaVeilAt", ROOTED = "hesperRoot";
  /** Oona's moon: the open ticks, and the veiled ticks with a full Court and with none. */
  static final int FULL = 160, VEILED_MIN = 100, VEILED_PER_HOUND = 50;
  /** How far, in blocks, a blow still reaches Bjarnulf at full strength. */
  static final double HEARTH = 4.5;
  /** Hrodulf's rear arc: the dot product of his facing and the direction to the attacker, below which the blow is from behind. */
  static final double REAR = -.25;
  static final int HUNGER_FED = 120, HUNGER_STARVING = 200;

  // ------------------------------------------------------------------ the wards

  /** The damage a wolf Elder takes. Others are left to {@link SeatKit#ward}. */
  static float ward(Boss b, DamageSource source, float damage) {
    var s = Seat.of(b);
    if (s == null || !(b.level() instanceof ServerLevel l)) return damage;
    var from = source.getEntity();
    switch (s.slug()) {
      case "hrodulf" -> {
        if (from != null && !source.is(DamageTypes.GENERIC_KILL) && behind(b, from)) {
          l.sendParticles(ParticleTypes.SNOWFLAKE, b.getX(), b.getY() + 1.5, b.getZ(), 14, .5, .8, .5, .05);
          l.playSound(null, b.blockPosition(), SoundEvents.PLAYER_HURT_FREEZE, SoundSource.HOSTILE, 1.2f, 1.4f);
          if (from instanceof ServerPlayer p && b.tickCount % 30 == 0) p.sendOverlayMessage(T.tr("§bAn alpha takes no blow from behind. Face him."));
          return 0;
        }
      }
      case "bjarnulf" -> {
        if (from != null && from.distanceTo(b) > HEARTH) {
          l.sendParticles(ParticleTypes.SMOKE, b.getX(), b.getY() + 1.6, b.getZ(), 8, .4, .6, .4, .02);
          if (from instanceof ServerPlayer p && b.tickCount % 30 == 0) p.sendOverlayMessage(T.tr("§9The hearth answers only those who come to it. Close in."));
          return damage * .25f;
        }
      }
      case "oona" -> {
        if (!moonFull(b)) {
          l.sendParticles(new DustParticleOptions(0x6a78a8, 1.1f), b.getX(), b.getY() + 1.8, b.getZ(), 10, .6, .9, .6, 0);
          if (from instanceof ServerPlayer p && b.tickCount % 40 == 0) p.sendOverlayMessage(T.tr("§9The moon is veiled. Nothing touches her. Wait for it to clear."));
          return 0;
        }
      }
      case "dagan" -> {
        int since = b.tickCount - b.getPersistentData().getIntOr(FED, -9999);
        if (since < HUNGER_FED) return damage * .67f;
        if (since > HUNGER_STARVING) return damage * 1.5f;
      }
      case "hesper" -> {
        if (source.is(DamageTypeTags.IS_FIRE) || source.is(DamageTypes.ON_FIRE) || source.is(DamageTypes.IN_FIRE)) {
          l.sendParticles(ParticleTypes.FLAME, b.getX(), b.getY() + 1.4, b.getZ(), 10, .5, .8, .5, .03);
          return damage * 2f;
        }
        l.sendParticles(new net.minecraft.core.particles.BlockParticleOption(ParticleTypes.BLOCK, net.minecraft.world.level.block.Blocks.DARK_OAK_LOG.defaultBlockState()), b.getX(), b.getY() + 1.4, b.getZ(), 6, .4, .6, .4, .05);
        return damage * .3f;
      }
      default -> {}
    }
    return damage;
  }

  /** Is {@code from} behind the Elder, in the half-plane opposite to where he faces? */
  static boolean behind(Boss b, net.minecraft.world.entity.Entity from) {
    double yaw = Math.toRadians(b.yBodyRot);
    double fx = -Math.sin(yaw), fz = Math.cos(yaw);
    double dx = from.getX() - b.getX(), dz = from.getZ() - b.getZ();
    double len = Math.sqrt(dx * dx + dz * dz);
    return len > .01 && (fx * dx + fz * dz) / len < REAR;
  }

  static boolean moonFull(Boss b) {
    return phaseOf(b) < FULL;
  }

  /** Where in Oona's cycle she is: 0 to {@link #FULL} the moon is full, then the dark. */
  static int phaseOf(Boss b) {
    int veiled = VEILED_MIN + VEILED_PER_HOUND * Seat.courtLeft(b);
    int cycle = FULL + veiled;
    return Math.floorMod(b.tickCount - b.getPersistentData().getIntOr(VEIL_AT, 0), cycle);
  }

  /** Dagan has just struck: he has fed. Called from {@code Boss.strike}. */
  static void fed(Boss b) {
    if (Seat.of(b) == Seat.DAGAN) b.getPersistentData().putInt(FED, b.tickCount);
  }

  // ------------------------------------------------------------------ upkeep

  /** The fight is on: the cycle begins now. */
  static void began(Boss b) {
    var tag = b.getPersistentData();
    tag.putInt(VEIL_AT, b.tickCount);
    tag.putInt(FED, b.tickCount);
    tag.remove(MARK);
  }

  /** Called every tick of a fight. */
  static void tick(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    var s = Seat.of(b);
    if (s == null || Seat.waiting(b)) return;
    switch (s.slug()) {
      case "oona" -> {
        int ph = phaseOf(b);
        if (b.tickCount % 4 == 0) {
          if (ph < FULL) {
            // the moon is full: a ring of white about her, brightest in the last second
            double r = 1.8 + (ph > FULL - 20 ? 1.2 : 0);
            for (int i = 0; i < 12; i++) {
              double a = i * Math.PI / 6 + b.tickCount * .08;
              l.sendParticles(ParticleTypes.END_ROD, b.getX() + Math.cos(a) * r, b.getY() + .2, b.getZ() + Math.sin(a) * r, 1, 0, .05, 0, 0);
            }
          } else {
            l.sendParticles(new DustParticleOptions(0x3a4468, 1.3f), b.getX(), b.getY() + 1.8, b.getZ(), 6, .7, 1, .7, 0);
          }
        }
        if (ph == 0 && b.tickCount > 40) for (var p : foes) p.sendOverlayMessage(T.tr("§bThe moon is full. Strike now."));
        if (ph == FULL) for (var p : foes) p.sendOverlayMessage(T.tr("§9The moon is veiled."));
      }
      case "dagan" -> {
        int since = b.tickCount - b.getPersistentData().getIntOr(FED, 0);
        if (b.tickCount % 10 == 0) {
          if (since > HUNGER_STARVING) l.sendParticles(ParticleTypes.SMOKE, b.getX(), b.getY() + 1.2, b.getZ(), 4, .3, .5, .3, .01);
          else if (since < HUNGER_FED) l.sendParticles(new DustParticleOptions(0xa02020, 1f), b.getX(), b.getY() + 1.2, b.getZ(), 5, .4, .6, .4, 0);
        }
        // a hunted foe carries the Scent until the Scent is spent
        int mark = b.getPersistentData().getIntOr(MARK, 0);
        if (mark > 0) {
          b.getPersistentData().putInt(MARK, mark - 1);
          var t = b.getTarget();
          if (t != null && b.tickCount % 5 == 0) l.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, t.getX(), t.getY() + 2.3, t.getZ(), 2, .2, .1, .2, 0);
        }
      }
      case "hesper" -> {
        // rooted: she does not walk, and her wights feed her
        b.getNavigation().stop();
        b.setDeltaMovement(0, b.getDeltaMovement().y, 0);
        if (b.tickCount % 20 == 0) {
          int n = Seat.courtLeft(b);
          if (n > 0 && b.getHealth() < b.getMaxHealth()) {
            b.heal(n);
            l.sendParticles(ParticleTypes.HAPPY_VILLAGER, b.getX(), b.getY() + 2, b.getZ(), 4 * n, .6, .8, .6, 0);
          }
        }
      }
      default -> {}
    }
  }

  // ------------------------------------------------------------------ the Court of a lodge

  /** Raises the Court of a lodge: three beasts of her own making, tagged so that the ward counts them. Returns their names. */
  static List<String> raise(ServerLevel l, Boss b, Seat.Spec s) {
    var names = new ArrayList<String>();
    for (int i = 0; i < Seat.COURT_MAX; i++) {
      var at = Seat.spot(l, b.blockPosition(), i);
      Mob m = s == Seat.OONA ? EntityType.WOLF.create(l, EntitySpawnReason.EVENT) : EntityType.HUSK.create(l, EntitySpawnReason.EVENT);
      if (m == null) continue;
      String name = s == Seat.OONA ? "Moon-hound" : "Root-wight";
      m.snapTo(at.getX() + .5, at.getY(), at.getZ() + .5, b.getRandom().nextFloat() * 360, 0);
      m.setCustomName(T.tr(name));
      m.setPersistenceRequired();
      var hp = m.getAttribute(Attributes.MAX_HEALTH);
      if (hp != null) hp.setBaseValue(s == Seat.OONA ? 40 : 60);
      m.setHealth(m.getMaxHealth());
      var atk = m.getAttribute(Attributes.ATTACK_DAMAGE);
      if (atk != null) atk.setBaseValue(s == Seat.OONA ? 7 : 6);
      m.addEffect(new MobEffectInstance(MobEffects.GLOWING, 20 * 60 * 5, 0, true, false));
      m.getPersistentData().putString(Seat.COURT, b.getUUID().toString());
      l.addFreshEntity(m);
      names.add(name);
    }
    return names;
  }

  /**
   * The lull: a draught of oil on the lamps of Oona's circle, a salve of bark for Hesper's roots. The Elder sleeps, and the Tessera is
   * to be lifted. A lodge has no Prince to send the Court home, so the player does it with a gift.
   */
  static void lull(ServerPlayer p, Boss b) {
    if (Seat.asleep(b) || !Seat.waiting(b)) return;
    Seat.sleep(b, p);
  }

  // ------------------------------------------------------------------ the attacks

  static void plan(Boss b, ServerLevel l, List<ServerPlayer> foes, Vec3 focus) {
    var rng = b.getRandom();
    switch (b.attack) {
      case Dread.MOONFALL -> {
        // the rings of light: one for each foe, and one more, near the Elder
        for (var p : foes) b.marks.add(b.ground(l, p.getX() + (rng.nextDouble() - .5) * 6, p.getZ() + (rng.nextDouble() - .5) * 6, p.getY()));
        double a = rng.nextDouble() * Math.PI * 2;
        b.marks.add(b.ground(l, b.getX() + Math.cos(a) * 6, b.getZ() + Math.sin(a) * 6, b.getY()));
      }
      case Dread.SCENT -> {
        if (!foes.isEmpty()) {
          var pick = foes.get(rng.nextInt(foes.size()));
          b.setTarget(pick);
          b.getPersistentData().putInt(MARK, 90);
          b.marks.add(b.ground(l, pick.getX(), pick.getZ(), pick.getY()));
        }
      }
      case Dread.BRIAR -> {
        ServerPlayer near = null;
        for (var p : foes) if (near == null || p.distanceToSqr(b) < near.distanceToSqr(b)) near = p;
        var c = near == null ? focus : near.position();
        b.marks.add(b.ground(l, c.x, c.z, c.y));
        int n = 8 + 2 * b.phase();
        for (int i = 0; i < n; i++) {
          double a = i * Math.PI * 2 / n;
          b.marks.add(b.ground(l, c.x + Math.cos(a) * 3.2, c.z + Math.sin(a) * 3.2, c.y));
        }
      }
      default -> {}
    }
  }

  /** Oona, MOONFALL (100 ticks): the dark falls on everything that is not in a ring of light. */
  static void moonfall(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    int c = b.clock;
    if (c == 1) for (var m : b.marks) b.prop(l, m, Fx.Shape.RING, 70, 1.6f);
    if (c < 70 && c % 4 == 0)
      for (var m : b.marks) {
        b.ring(l, m, 2.6, 0xbfd8ff, 18);
        l.sendParticles(ParticleTypes.END_ROD, m.x, m.y + 2.5, m.z, 2, .3, 1.2, .3, 0);
      }
    if (c > 20 && c < 70 && c % 10 == 0)
      for (var p : foes) p.sendOverlayMessage(T.tr("§9Moonfall • Stand in the light."));
    if (c == 70) {
      l.playSound(null, b.blockPosition(), SoundEvents.WARDEN_SONIC_BOOM, SoundSource.HOSTILE, 2f, .5f);
      for (var p : foes) {
        boolean safe = false;
        for (var m : b.marks) safe |= Boss.near(p, m, 2.7);
        if (!safe && p.distanceToSqr(b) < 30 * 30) {
          b.strike(l, p, 11);
          p.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 80, 0));
        }
      }
      l.sendParticles(new DustParticleOptions(0x20284a, 2f), b.getX(), b.getY() + 1, b.getZ(), 80, 9, .5, 9, 0);
    }
  }

  /** Dagan, SCENT (90 ticks): he marks one foe, and runs that foe down. The rest are left alone. */
  static void scent(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    int c = b.clock;
    // the scent, laid on the ground under the one he has chosen (or under himself when he has nobody to hunt)
    if (c == 1) {
      if (b.marks.isEmpty()) b.prop(l, b.position(), Fx.Shape.RING, 50, 1.1f);
      for (var m : b.marks) b.prop(l, m, Fx.Shape.RING, 50, 1.1f);
    }
    var t = b.getTarget();
    if (t == null || !t.isAlive()) return;
    if (c < 30 && c % 4 == 0) {
      l.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, t.getX(), t.getY() + 2.2, t.getZ(), 4, .2, .2, .2, .01);
      b.ring(l, t.position(), 1.6, 0xff7a3a, 12);
    }
    if (c >= 30 && c < 80) {
      // the run: straight at the one he scented, quicker than the player runs and not quicker than a turn
      var to = t.position().subtract(b.position());
      if (to.lengthSqr() > 2.2) b.setDeltaMovement(to.normalize().scale(.95).add(0, b.getDeltaMovement().y, 0));
      else if (c % 10 == 0 && t instanceof ServerPlayer p) {
        b.strike(l, p, 10);
        p.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 40, 1));
      }
      if (c % 3 == 0) l.sendParticles(ParticleTypes.CRIT, b.getX(), b.getY() + .6, b.getZ(), 4, .3, .2, .3, .1);
    }
    if (c == 1) l.playSound(null, b.blockPosition(), SoundEvents.RAVAGER_ROAR, SoundSource.HOSTILE, 2f, .6f);
  }

  /** Hesper, BRIAR (80 ticks): the ring closes on whoever stands nearest her, and the thorns come up from the floor, one after another. */
  static void briar(Boss b, ServerLevel l, List<ServerPlayer> foes) {
    int c = b.clock;
    if (b.marks.size() < 2) return;
    if (c == 1) for (var m : b.marks) b.prop(l, m, Fx.Shape.THORN, 60, 1.1f);
    if (c < 40 && c % 4 == 0) for (var m : b.marks) b.ring(l, m, 1.1, 0x4a9a3a, 8);
    int n = b.marks.size() - 1;
    // the thorns rise round the ring one after another, and the last gap is the one she leaves open
    if (c >= 40 && c < 40 + n * 3 && (c - 40) % 3 == 0) {
      int i = 1 + (c - 40) / 3;
      var m = b.marks.get(Math.min(i, n));
      l.sendParticles(ParticleTypes.COMPOSTER, m.x, m.y + .4, m.z, 14, .4, .6, .4, .05);
      l.playSound(null, net.minecraft.core.BlockPos.containing(m), SoundEvents.SWEET_BERRY_BUSH_PICK_BERRIES, SoundSource.HOSTILE, 1.4f, .6f);
      for (var p : foes)
        if (Boss.near(p, m, 1.5) && b.strike(l, p, 9)) {
          p.addEffect(new MobEffectInstance(MobEffects.POISON, 60, 0));
          p.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 60, 1));
        }
    }
  }

  /** Is this living thing one of the Elder's own beasts? */
  static boolean courtOf(Boss b, LivingEntity m) {
    return b.getUUID().toString().equals(m.getPersistentData().getStringOr(Seat.COURT, ""));
  }
}
