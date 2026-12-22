package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;

/**
 * Natural spawning of the Noctis monsters in the Overworld. They obey the vanilla light rules there, so torches protect a home and shade
 * does not spawn them by day, and they arrive on a curve: a young world near its spawn point, with nobody of any Blood Level around, meets
 * only a thin share of the common kinds. Gehena and the Limiar, spawners, eggs and commands are unchanged (docs/BALANCE.md "Overworld spawns").
 */
final class SpawnGate {
  private SpawnGate() {}

  /** Blocks from the world spawn where distance starts to count, and how many more until it counts in full. */
  static final double NEAR = 500, SPAN = 1500;
  /** Blood Level that opens the Overworld roster in full: the level the Elders are made for. */
  static final double FULL_LEVEL = 18;
  /** Health from which a kind is strong, and from which it is elite. */
  static final int STRONG = 30, ELITE = 48;

  /** 0 (first day, at spawn, mortal) to 1: the best of the three roads, so that nobody is held back by the other two. */
  static double readiness(double days, double distance, int level, double fullDays) {
    double time = fullDays <= 0 ? 1 : days / fullDays;
    return Math.clamp(Math.max(time, Math.max((distance - NEAR) / SPAN, level / FULL_LEVEL)), 0, 1);
  }

  /** The share of the vanilla spawn attempts a kind of this health keeps at this readiness. */
  static double share(int hp, double readiness) {
    if (hp >= ELITE) return Math.max(0, (readiness - .25) / .75);
    if (hp >= STRONG) return readiness;
    return .35 + .65 * readiness;
  }

  static boolean land(Fiends.Kind kind, EntityType<? extends Monster> type, ServerLevelAccessor level, EntitySpawnReason reason, BlockPos pos, RandomSource random) {
    if (!wild(level, reason)) return Monster.checkAnyLightMonsterSpawnRules(type, level, reason, pos, random);
    return Monster.checkMonsterSpawnRules(type, level, reason, pos, random) && admits(kind, level.getLevel(), pos, random);
  }

  /** The flyers of the open sea, which need no ground: the same rules without the floor. */
  static boolean air(Fiends.Kind kind, ServerLevelAccessor level, EntitySpawnReason reason, BlockPos pos, RandomSource random) {
    if (level.getDifficulty() == net.minecraft.world.Difficulty.PEACEFUL) return false;
    return !wild(level, reason) || Monster.isDarkEnoughToSpawn(level, pos, random) && admits(kind, level.getLevel(), pos, random);
  }

  /** A natural spawn of the Overworld, the only case these rules change. */
  private static boolean wild(ServerLevelAccessor level, EntitySpawnReason reason) {
    return level.getLevel().dimension() == Level.OVERWORLD && (reason == EntitySpawnReason.NATURAL || reason == EntitySpawnReason.CHUNK_GENERATION);
  }

  private static boolean admits(Fiends.Kind kind, ServerLevel l, BlockPos pos, RandomSource random) {
    double share = Config.overworldSpawnScale();
    if (Config.gentleStart()) {
      var home = l.getRespawnData().pos();
      double dx = pos.getX() - home.getX(), dz = pos.getZ() - home.getZ();
      int bound = Might.nearestLevel(l, net.minecraft.world.phys.Vec3.atCenterOf(pos));
      share *= share(kind.hp(), readiness(l.getGameTime() / 24000.0, Math.sqrt(dx * dx + dz * dz), bound, Config.gentleStartDays()));
    }
    return share >= 1 || random.nextDouble() < share;
  }
}
