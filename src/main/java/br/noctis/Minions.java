package br.noctis;

import java.util.EnumSet;
import java.util.UUID;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import java.util.ArrayList;
import java.util.List;

/**
 * The allies an art calls up. Each has its own rig and palette (tools/minions.py), its own voice and its own
 * habits: spirit wolves run down your target, blood guards shield your flank, archers hang back and loose arrows,
 * wasps and homunculi drift on the air. They are bound to the caster: they follow, strike what the caster strikes
 * or what strikes the caster, never hurt the caster or each other, and vanish when the art runs out.
 */
final class Minions {
  /** One summonable ally. Base numbers are for a first-level caster; {@link #spawn} scales them. */
  record Kind(String id, String name, String rig, String voice, int hp, int dmg, double speed, float w, float h, double scale,
      boolean flying, boolean ranged, int color) {}

  static final Kind[] KINDS = {
    new Kind("blood_guard", "Blood Guard", "minion_blood_guard", "grave_knight", 46, 7, .3, .7f, 2f, 1.0, false, false, 0xc01838),
    new Kind("grave_thrall", "Grave Thrall", "minion_grave_thrall", "plague_zombie", 26, 5, .26, .7f, 2f, 1.0, false, false, 0x7a8a4a),
    new Kind("drowned_choir", "Drowned Chorister", "minion_drowned_choir", "drowned_sailor", 32, 5, .24, .7f, 2f, 1.0, false, false, 0x4aa8a8),
    new Kind("draugr_archer", "Draugr Archer", "minion_draugr_archer", "crypt_archer", 22, 3, .3, .7f, 2f, 1.0, false, true, 0x9ab8ff),
    new Kind("frost_wolf", "Winter Wolf", "minion_frost_wolf", "winter_hound", 30, 6, .4, .9f, 1.05f, 1.15, false, false, 0xd8ecff),
    new Kind("spirit_wolf", "Spirit Wolf", "minion_spirit_wolf", "briar_hound", 26, 6, .42, .8f, 1f, 1.15, false, false, 0x7ae8ff),
    new Kind("ravager_wolf", "Ravager Wolf", "minion_ravager_wolf", "briar_hound", 34, 8, .42, 1f, 1f, 1.3, false, false, 0xc01818),
    new Kind("wasp_swarm", "Hive Wasp", "minion_wasp_swarm", "tear_moth", 8, 3, .4, .6f, .6f, 1, true, false, 0xe8a820),
    new Kind("thorn_stag", "Thorn Stag", "minion_thorn_stag", "thorn_stalker", 44, 7, .36, 1f, 1.65f, 1.1, false, false, 0x5aa84a),
    new Kind("pine_bear", "Pine Bear", "minion_pine_bear", "wild_werewolf", 96, 12, .28, 1.3f, 2.2f, 1.0, false, false, 0x8a6a3a),
    new Kind("angel_ward", "Radiant Ward", "minion_angel_ward", "grave_herald", 84, 9, .3, .8f, 2.1f, 1.05, false, false, 0xffe07a),
    new Kind("homunculus", "Homunculus", "minion_homunculus", "wailing_spirit", 14, 3, .4, .5f, .7f, 1, true, false, 0xa8ffb0),
    new Kind("shadow_clone", "Shadow Clone", "minion_shadow_clone", "glass_wraith", 32, 8, .38, .7f, 2f, 1.0, false, false, 0x9a6aff),
  };

  /** Which ally each summoning art raises. */
  static String of(String art) {
    return switch (art) {
      case "vesper_guard" -> "blood_guard";
      case "bat_storm" -> "grave_thrall";
      case "familiar" -> "drowned_choir";
      case "deathless_legion" -> "draugr_archer";
      case "winter_pack" -> "frost_wolf";
      case "pack_call", "full_pack" -> "spirit_wolf";
      case "warband" -> "ravager_wolf";
      case "swarm_of_wasps" -> "wasp_swarm";
      case "stag_spirit" -> "thorn_stag";
      case "pine_bear" -> "pine_bear";
      case "angel_ward" -> "angel_ward";
      case "homunculus" -> "homunculus";
      case "shadow_clone" -> "shadow_clone";
      default -> null;
    };
  }

  /** Allies whose first member is an alpha at high mastery. */
  static final java.util.Set<String> ALPHAS = java.util.Set.of("spirit_wolf", "frost_wolf", "ravager_wolf", "thorn_stag", "pine_bear");

  /** Allies drawn translucent: spirits and shadows. */
  static final java.util.Set<String> GHOSTS = java.util.Set.of("spirit_wolf", "shadow_clone");

  static int indexOf(String id) {
    for (int i = 0; i < KINDS.length; i++) if (KINDS[i].id().equals(id)) return i;
    return -1;
  }

  static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, "noctis");
  static final List<DeferredHolder<EntityType<?>, EntityType<Minion>>> HOLDERS = new ArrayList<>();

  static void init(IEventBus bus) {
    for (int i = 0; i < KINDS.length; i++) {
      var k = KINDS[i];
      int kind = i;
      HOLDERS.add(TYPES.register("minion_" + k.id, () -> EntityType.Builder.<Minion>of((t, l) -> new Minion(t, l, kind), MobCategory.MISC)
          .sized(k.w, k.h)
          .eyeHeight(k.h * .85f)
          .clientTrackingRange(10)
          .build(ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath("noctis", "minion_" + k.id)))));
    }
    TYPES.register(bus);
    bus.addListener((EntityAttributeCreationEvent e) -> {
      for (int i = 0; i < KINDS.length; i++) {
        var k = KINDS[i];
        e.put(HOLDERS.get(i).get(), Mob.createMobAttributes()
            .add(Attributes.MAX_HEALTH, k.hp)
            .add(Attributes.ATTACK_DAMAGE, k.dmg)
            .add(Attributes.MOVEMENT_SPEED, k.speed)
            .add(Attributes.FOLLOW_RANGE, 32)
            .add(Attributes.FLYING_SPEED, .5)
            .add(Attributes.SCALE, k.scale)
            .build());
      }
    });
  }

  /**
   * Raises one ally beside the caster. Health and bite grow with the caster's Blood Level; the art's mastery
   * (damage) and its Echo modifier (count) are applied by the caller.
   */
  static boolean spawn(ServerPlayer p, String id, int slot, int count, int life, float mastery) {
    int i = indexOf(id);
    if (i < 0) return false;
    var l = p.level();
    var m = HOLDERS.get(i).get().create(l, EntitySpawnReason.MOB_SUMMONED);
    if (m == null) return false;
    var k = KINDS[i];
    double level = Web.level(p);
    double hp = k.hp * (1 + level / 30.0);
    double bite = k.dmg * (1 + level / 40.0) * mastery;
    // Mastery shows: from Expert (level 4) the first ally of a pack is an alpha, bigger, tougher and crowned.
    int lvl = Math.round((mastery - 1f) / .07f);
    boolean alpha = slot == 0 && lvl >= 4 && ALPHAS.contains(id);
    if (alpha) {
      hp *= 1.8;
      bite *= 1.3;
      m.getAttribute(Attributes.SCALE).setBaseValue(k.scale * 1.4);
    }
    m.getAttribute(Attributes.MAX_HEALTH).setBaseValue(hp);
    m.setHealth((float) hp);
    m.getAttribute(Attributes.ATTACK_DAMAGE).setBaseValue(bite);
    m.owner = p.getUUID();
    m.until = l.getGameTime() + life;
    double side = (slot - (count - 1) / 2.0) * 1.6;
    var look = p.getLookAngle();
    var at = p.position().add(look.x * 1.5 - look.z * side, k.flying ? 1.2 : 0, look.z * 1.5 + look.x * side);
    m.snapTo(at.x, at.y, at.z, p.getYRot(), 0);
    m.setCustomName(Component.translatable("entity.noctis.minion_" + id));
    l.addFreshEntity(m);
    ArtFx.ally(l, p, id, true, at, lvl);
    if (alpha) ArtFx.crown(l, m, id, (int) Math.min(life, 1200));
    var dust = new DustParticleOptions(k.color, 1.5f);
    l.sendParticles(dust, at.x, at.y + 1, at.z, 28, .35, .6, .35, 0);
    l.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, at.x, at.y + .2, at.z, 10, .3, .1, .3, .02);
    return true;
  }

  /** Follows the caster when idle and rejoins them when left far behind. */
  static final class Follow extends Goal {
    final Minion m;

    Follow(Minion m) {
      this.m = m;
      setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override
    public boolean canUse() {
      var o = m.owner();
      return o != null && m.getTarget() == null && m.distanceToSqr(o) > 36;
    }

    @Override
    public void tick() {
      var o = m.owner();
      if (o == null) return;
      if (m.distanceToSqr(o) > 28 * 28) m.snapTo(o.getX(), o.getY(), o.getZ(), m.getYRot(), 0);
      else if (m.tickCount % 10 == 0) m.getNavigation().moveTo(o, 1.25);
    }
  }

  static class Minion extends PathfinderMob {
    final int kind;
    UUID owner;
    long until;
    int shotClock;

    Minion(EntityType<? extends PathfinderMob> type, Level level, int kind) {
      super(type, level);
      this.kind = kind;
      if (KINDS[kind].flying) setNoGravity(true);
    }

    Kind data() {
      return KINDS[kind];
    }

    Player owner() {
      return owner == null ? null : level().getPlayerByUUID(owner);
    }

    @Override
    protected void registerGoals() {
      goalSelector.addGoal(0, new FloatGoal(this));
      if (!KINDS[kind].flying && !KINDS[kind].ranged) goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.2, false));
      if (!KINDS[kind].flying) goalSelector.addGoal(4, new Follow(this));
    }

    @Override
    public boolean shouldBeSaved() {
      return false;
    }

    /** The caster and every other ally of the same caster. */
    boolean friend(Entity other) {
      if (other instanceof Minion m && m.owner != null && m.owner.equals(owner)) return true;
      return other.getUUID().equals(owner);
    }

    @Override
    public boolean canAttack(LivingEntity target) {
      return !friend(target) && super.canAttack(target);
    }

    @Override
    public boolean isInvulnerableTo(ServerLevel level, DamageSource source) {
      var e = source.getEntity();
      return super.isInvulnerableTo(level, source) || e != null && (e.getUUID().equals(owner) || e instanceof Minion m && owner != null && owner.equals(m.owner));
    }

    @Override
    public int getCurrentSwingDuration() {
      return 10;
    }

    @Override
    protected SoundEvent getAmbientSound() {
      return Sounds.get("voice." + data().voice() + ".ambient");
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
      return Sounds.get("voice." + data().voice() + ".hurt");
    }

    @Override
    protected SoundEvent getDeathSound() {
      return Sounds.get("voice." + data().voice() + ".death");
    }

    /** The target: what the caster hit last, what hit the caster, or the nearest monster. */
    private LivingEntity pick(Player o) {
      var t = o.getLastHurtMob();
      if (t != null && t.isAlive() && !friend(t) && t.distanceToSqr(this) < 900) return t;
      t = o.getLastHurtByMob();
      if (t != null && t.isAlive() && !friend(t) && t.distanceToSqr(this) < 900) return t;
      LivingEntity best = null;
      double d = 400;
      for (var m : level().getEntitiesOfClass(Monster.class, getBoundingBox().inflate(16), x -> x.isAlive() && !friend(x))) {
        double dd = m.distanceToSqr(this);
        if (dd < d) {
          d = dd;
          best = m;
        }
      }
      return best;
    }

    @Override
    protected void customServerAiStep(ServerLevel l) {
      super.customServerAiStep(l);
      var o = owner();
      if (o == null || !o.isAlive() || l.getGameTime() > until || o.level() != l) {
        l.sendParticles(new DustParticleOptions(data().color, 1.3f), getX(), getY() + getBbHeight() * .5, getZ(), 18, .3, .5, .3, 0);
        if (o instanceof ServerPlayer sp && l.getGameTime() > until) ArtFx.ally(l, sp, data().id(), false, position(), 0);
        discard();
        return;
      }
      var k = data();
      if (tickCount % 10 == 0) l.sendParticles(new DustParticleOptions(k.color, .8f), getX(), getY() + getBbHeight() * .6, getZ(), 1, .2, .3, .2, 0);
      if (tickCount % 10 == 3 && (getTarget() == null || !getTarget().isAlive())) setTarget(pick(o));
      var t = getTarget();
      if (t != null && (!t.isAlive() || friend(t))) {
        setTarget(null);
        t = null;
      }
      if (k.flying) {
        // Drifters hover about the caster, then dive at the target.
        var goal = t != null ? t.getEyePosition() : o.position().add(Math.sin(tickCount / 12.0) * 2, 2.2 + Math.sin(tickCount / 7.0) * .4, Math.cos(tickCount / 12.0) * 2);
        var want = goal.subtract(position());
        if (want.lengthSqr() > .25) setDeltaMovement(getDeltaMovement().scale(.75).add(want.normalize().scale(.07)));
        if (t != null && distanceToSqr(t) < 2.5 && tickCount % 15 == 0) {
          doHurtTarget(l, t);
          swing(net.minecraft.world.InteractionHand.MAIN_HAND);
        }
        if (t != null || distanceToSqr(o) > 100) lookAt(net.minecraft.commands.arguments.EntityAnchorArgument.Anchor.EYES, goal);
        return;
      }
      if (k.ranged && t != null) {
        double d = distanceToSqr(t);
        if (d > 144) getNavigation().moveTo(t, 1.0);
        else getNavigation().stop();
        getLookControl().setLookAt(t, 30, 30);
        if (--shotClock <= 0 && d < 400 && hasLineOfSight(t)) {
          var arrow = new net.minecraft.world.entity.projectile.arrow.Arrow(l, this, new ItemStack(net.minecraft.world.item.Items.ARROW), null);
          var to = t.getEyePosition().subtract(getEyePosition());
          arrow.setPos(getX(), getEyeY() - .1, getZ());
          arrow.shoot(to.x, to.y + to.length() * .12, to.z, 2.0f, 2);
          arrow.setBaseDamage(getAttributeValue(Attributes.ATTACK_DAMAGE));
          l.addFreshEntity(arrow);
          swing(net.minecraft.world.InteractionHand.MAIN_HAND);
          l.playSound(null, blockPosition(), net.minecraft.sounds.SoundEvents.SKELETON_SHOOT, net.minecraft.sounds.SoundSource.NEUTRAL, 1, 1.1f);
          shotClock = 26;
        }
      }
    }
  }
}
