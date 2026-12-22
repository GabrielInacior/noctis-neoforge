package br.noctis;

import java.util.UUID;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.item.ItemStack;

/**
 * What keeps a Dread boss fight honest (docs/BOSSES.md "Arena rules"). A boss woken in a place stays around it: it goes home when it
 * strays, returns to full health when nobody is left to fight, ignores blows from players far outside the arena and drags down a
 * challenger it cannot reach. A night hunter follows its quarry, so only the healing applies to it. A lair keeps its marker until a
 * player kills its boss, and key items go to a player's inventory instead of the ground.
 */
final class BossGuard {
  private BossGuard() {}

  /** Arena radius around the place the boss woke at. */
  static final double LEASH = 40;
  /** Ticks with nobody to fight before the boss resets, and ticks of being unreachable before it drags a challenger down. */
  static final int RESET_TICKS = 300, REACH_TICKS = 100;
  /** Ticks a lair waits after its boss vanished without being killed before it can wake it again. */
  static final long LAIR_WAIT = 2400;

  static final String ROAM = "noctisRoam", LAIR = "noctisLair", SPAWNED = "noctisBoss", LOST = "noctisLost";

  static boolean roams(Dread.Boss b) {
    return b.getPersistentData().getIntOr(ROAM, 0) == 1;
  }

  private static double flat(net.minecraft.world.entity.Entity e, net.minecraft.core.BlockPos at) {
    double dx = e.getX() - at.getX() - .5, dz = e.getZ() - at.getZ() - .5;
    return Math.sqrt(dx * dx + dz * dz);
  }

  /** Called every AI tick of an awake boss. */
  static void tick(Dread.Boss b, ServerLevel l) {
    if (b.home == null) b.home = b.blockPosition();
    boolean roam = roams(b);
    if (!roam && (flat(b, b.home) > LEASH || b.getY() < b.home.getY() - 16 || b.getY() > b.home.getY() + 40)) goHome(b, l);
    var near = b.foes(l);
    if (!roam) near.removeIf(p -> flat(p, b.home) > LEASH + 8);
    if (near.isEmpty()) {
      b.outOfReach = 0;
      if (++b.idle >= RESET_TICKS && (b.getHealth() < b.getMaxHealth() || b.attack != 0 || b.eclipses != 0)) reset(b, l);
      return;
    }
    b.idle = 0;
    if (b.kindData().flying() || b.tickCount % 20 != 0) return;
    ServerPlayer unreached = null;
    double best = Double.MAX_VALUE;
    for (var p : near) {
      if (reaches(b, p)) {
        b.outOfReach = 0;
        return;
      }
      double d = p.distanceToSqr(b);
      if (d < best) {
        best = d;
        unreached = p;
      }
    }
    b.outOfReach += 20;
    if (unreached == null) return;
    if (b.outOfReach == REACH_TICKS - 40) unreached.sendOverlayMessage(T.tr("§5%s reaches for you.", b.kindData().title()));
    if (b.outOfReach >= REACH_TICKS) {
      drag(b, l, unreached);
      b.outOfReach = 0;
    }
  }

  private static boolean reaches(Dread.Boss b, ServerPlayer p) {
    if (p.distanceToSqr(b) < 16 && Math.abs(p.getY() - b.getY()) < 3) return true;
    if (p.getY() - b.getY() > 3) return false;
    var path = b.getNavigation().createPath(p, 1);
    return path != null && path.canReach();
  }

  /** The answer to pillars, boxes and ledges: the challenger is pulled to the boss's feet. */
  static void drag(Dread.Boss b, ServerLevel l, ServerPlayer p) {
    l.sendParticles(ParticleTypes.REVERSE_PORTAL, p.getX(), p.getY() + 1, p.getZ(), 30, .4, .8, .4, .05);
    p.stopRiding();
    var toward = b.getLookAngle();
    p.teleportTo(b.getX() + toward.x, b.getY() + .1, b.getZ() + toward.z);
    p.fallDistance = 0;
    l.playSound(null, b.blockPosition(), net.minecraft.sounds.SoundEvents.ENDERMAN_TELEPORT, SoundSource.HOSTILE, 1.5f, .6f);
  }

  static void goHome(Dread.Boss b, ServerLevel l) {
    l.sendParticles(ParticleTypes.LARGE_SMOKE, b.getX(), b.getY() + 1.5, b.getZ(), 24, .5, 1, .5, .02);
    b.getNavigation().stop();
    b.setDeltaMovement(0, 0, 0);
    b.fallDistance = 0;
    b.snapTo(b.home.getX() + .5, b.home.getY() + (b.kindData().flying() ? 4 : 0), b.home.getZ() + .5, b.getYRot(), 0);
  }

  /** A wiped or abandoned fight starts over: full health, first phase, no ward, no choir. */
  static void reset(Dread.Boss b, ServerLevel l) {
    b.attack = 0;
    b.clock = 0;
    b.rest = 40;
    b.eclipses = 0;
    b.marks.clear();
    b.setTarget(null);
    b.getEntityData().set(Dread.Boss.ATTACK, 0);
    b.getEntityData().set(Dread.Boss.SHIELD, false);
    for (var m : l.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, b.getBoundingBox().inflate(64), m -> m.getPersistentData().getIntOr("noctisChoir", -1) == b.getId())) m.discard();
    if (!roams(b)) goHome(b, l);
    b.setHealth(b.getMaxHealth());
    b.bar().setProgress(1);
  }

  /** False for a blow struck by a player from far outside the arena. */
  static boolean allows(Dread.Boss b, DamageSource source) {
    if (roams(b) || b.home == null || !(source.getEntity() instanceof ServerPlayer p) || p.isCreative()) return true;
    if (flat(p, b.home) <= LEASH + 8) return true;
    p.sendOverlayMessage(T.tr("§7%s is beyond your reach from here.", b.kindData().title()));
    return false;
  }

  // ------------------------------------------------------------------ lairs

  static void claim(ArmorStand lair, Dread.Boss boss) {
    lair.getPersistentData().putString(SPAWNED, boss.getUUID().toString());
    lair.getPersistentData().remove(LOST);
    boss.getPersistentData().putString(LAIR, lair.getUUID().toString());
  }

  /** True while the lair's boss is alive, or was lost too recently to wake again. */
  static boolean busy(ArmorStand lair, ServerLevel l) {
    var tag = lair.getPersistentData();
    String id = tag.getStringOr(SPAWNED, "");
    if (id.isEmpty()) return false;
    var boss = l.getEntity(UUID.fromString(id));
    if (boss != null && boss.isAlive()) {
      tag.remove(LOST);
      return true;
    }
    long now = l.getGameTime(), lost = tag.getLongOr(LOST, 0);
    if (lost == 0) tag.putLong(LOST, now);
    else if (now - lost >= LAIR_WAIT) {
      tag.remove(SPAWNED);
      tag.remove(LOST);
      return false;
    }
    return true;
  }

  // ------------------------------------------------------------------ death

  /** The player a boss's death is credited to, or null when nobody killed it. */
  static ServerPlayer killer(Dread.Boss b, DamageSource source) {
    if (source.getEntity() instanceof ServerPlayer p) return p;
    return b.getLastHurtByPlayer() instanceof ServerPlayer p ? p : null;
  }

  /** Before the body falls: nothing it drops may go into the void. */
  static void overVoid(Dread.Boss b, ServerLevel l) {
    if (b.home != null && (b.getY() < l.getMinY() + 8 || b.getY() < b.home.getY() - 16)) goHome(b, l);
  }

  /** A lair is spent only by a kill; a boss lost any other way leaves it to wake again. */
  static void slain(Dread.Boss b, ServerLevel l, DamageSource source) {
    String id = b.getPersistentData().getStringOr(LAIR, "");
    if (id.isEmpty() || killer(b, source) == null) return;
    if (l.getEntity(UUID.fromString(id)) instanceof ArmorStand lair) lair.discard();
  }

  /** A key item goes into a hand: the killer's, else the nearest bound player's, and only with nobody there onto the ground. */
  static void grant(Dread.Boss b, ServerLevel l, DamageSource source, String item) {
    var to = killer(b, source);
    if (to == null)
      for (var p : l.players())
        if (Noctis.get(p, "path") > 0 && p.distanceToSqr(b) < 4096 && (to == null || p.distanceToSqr(b) < to.distanceToSqr(b))) to = p;
    var stack = new ItemStack(Foundry.item(item));
    if (to == null) b.spawnAtLocation(l, stack);
    else if (!to.getInventory().add(stack)) to.drop(stack, false);
  }
}
