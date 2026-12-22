package br.noctis;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * Someone who lives in a domain of the Hall of Oaths: one of the mod's own creature or townsfolk rigs, with a small routine and no
 * AI, no body to hurt and no save. It exists only while a player is near its domain ({@link HallLife}), so an empty Hall costs
 * nothing.
 */
final class HallDweller extends Mob {
  static final EntityDataAccessor<String> RIG = SynchedEntityData.defineId(HallDweller.class, EntityDataSerializers.STRING);

  private Vec3 home = Vec3.ZERO, centre;
  private String kind = "stand";
  private double radius;
  private float homeYaw;

  HallDweller(EntityType<? extends Mob> type, Level level) {
    super(type, level);
    setNoAi(true);
    setNoGravity(true);
    setInvulnerable(true);
    noPhysics = true;
  }

  void settle(HallPlan.Resident r) {
    home = r.at();
    kind = r.kind();
    radius = r.radius();
    homeYaw = r.yaw();
    centre = r.centre();
    entityData.set(RIG, r.rig());
    var scale = getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.SCALE);
    if (scale != null) scale.setBaseValue(r.scale());
    snapTo(home.x, home.y, home.z, homeYaw, 0);
    face(homeYaw);
  }

  String rig() {
    return entityData.get(RIG);
  }

  @Override
  protected void defineSynchedData(SynchedEntityData.Builder b) {
    super.defineSynchedData(b);
    b.define(RIG, "npc_vesper");
  }

  private void face(float yaw) {
    setYRot(yaw);
    setYHeadRot(yaw);
    setYBodyRot(yaw);
  }

  private static float yawTo(double dx, double dz) {
    return (float) Math.toDegrees(Math.atan2(-dx, dz));
  }

  @Override
  public void tick() {
    super.tick();
    if (!(level() instanceof ServerLevel l)) return;
    Player near = l.getNearestPlayer(getX(), getY(), getZ(), "muster".equals(kind) ? 13 : 6, false);
    float toward = near == null ? homeYaw : yawTo(near.getX() - getX(), near.getZ() - getZ());
    int t = tickCount + getId() * 17;
    switch (kind) {
      case "fly" -> {
        double a = t * .045;
        move(home.x + Math.cos(a) * radius, home.y + Math.sin(t * .11) * .7, home.z + Math.sin(a * 1.3) * radius, true);
      }
      case "circle" -> {
        double a = t * .018 + Math.atan2(home.z - centre.z, home.x - centre.x);
        if (near != null) face(toward);
        else move(centre.x + Math.cos(a) * radius, home.y, centre.z + Math.sin(a) * radius, true);
      }
      case "stroll" -> {
        // a slow walk back and forth across the way it was set down, with a rest at each end
        double phase = (t % 400) / 400.0;
        double s = phase < .35 ? phase / .35 : phase < .5 ? 1 : phase < .85 ? 1 - (phase - .5) / .35 : 0;
        double rad = Math.toRadians(homeYaw), dx = -Math.sin(rad), dz = Math.cos(rad);
        boolean walking = phase < .35 || phase >= .5 && phase < .85;
        if (near != null) face(toward);
        else {
          move(home.x + dx * radius * (s - .5), home.y, home.z + dz * radius * (s - .5), false);
          if (walking) face(phase < .35 ? homeYaw : homeYaw + 180);
        }
      }
      case "work", "aim" -> {
        face(near == null ? homeYaw : toward);
        if (near == null && t % ("work".equals(kind) ? 26 : 90) == 0) swing(InteractionHand.MAIN_HAND, true);
      }
      case "kneel" -> {
        face(near == null ? homeYaw : toward);
        setXRot(near == null ? 32 : 0);
      }
      case "vanish" -> {
        boolean gone = near != null || t % 220 < 60;
        if (gone != isInvisible()) {
          setInvisible(gone);
          l.sendParticles(ParticleTypes.LARGE_SMOKE, getX(), getY() + 1, getZ(), 12, .3, .6, .3, .01);
        }
      }
      case "sit" -> {
        if (near != null) setYHeadRot(toward);
        else setYHeadRot(homeYaw);
      }
      default -> face(toward);
    }
  }

  private void move(double x, double y, double z, boolean turn) {
    if (turn) {
      double dx = x - getX(), dz = z - getZ();
      if (dx * dx + dz * dz > 1.0e-4) face(yawTo(dx, dz));
    }
    setPos(x, y, z);
  }

  @Override
  public boolean shouldBeSaved() {
    return false;
  }

  @Override
  public boolean isPushable() {
    return false;
  }

  @Override
  public boolean isPickable() {
    return false;
  }

  @Override
  public boolean hurtServer(ServerLevel level, net.minecraft.world.damagesource.DamageSource source, float amount) {
    return false;
  }
}
