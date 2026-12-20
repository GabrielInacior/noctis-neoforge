package br.noctis;

import java.util.HashSet;
import java.util.Set;
import java.util.TreeMap;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;

/**
 * Preview scene `night` (never shipped; docs/REALMS.md section 2e): stands a wolf-pact player (invulnerable, survival, normal difficulty) in the Limiar and
 * watches. Every 200 ticks it prints one "NOCTIS NIGHT" line: tick, creatures of the borderland within 128 blocks by kind, how many are new since the last
 * line (the spawn cadence), how many packs (werewolves within 14 blocks of each other) there are, and how many howls the ambience has played. The first
 * time a werewolf comes within 40 blocks (up to three times) the camera turns to it and takes a shot; one more shot is taken in the Mist Grove at the end.
 * NOCTIS_NIGHT_BIOME (default silverwood) is the biome to stand in; NOCTIS_NIGHT_TICKS (default 4800) the length of the watch.
 */
final class NightShowcase {
  private NightShowcase() {}

  private static final Set<java.util.UUID> SEEN = new HashSet<>();
  private static int shots;
  private static long lastShot = -9999;

  private static ServerLevel lim(ServerPlayer p) {
    return p.level().getServer().getLevel(Noctis.REALM);
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    String biome = System.getenv().getOrDefault("NOCTIS_NIGHT_BIOME", "silverwood");
    int total = Integer.parseInt(System.getenv().getOrDefault("NOCTIS_NIGHT_TICKS", "4800"));
    int t = time - 30;
    if (mc.screen != null && t % 10 == 0) mc.setScreen(null);   // a wandering Limiar NPC may open a dialogue
    if (t == 0)
      Showcase.run(mc, p -> {
        var l = lim(p);
        l.getServer().setDifficulty(Difficulty.NORMAL, true);
        p.setGameMode(GameType.SURVIVAL);
        p.setInvulnerable(true);
        Noctis.put(p, "path", 2);
        Noctis.put(p, "line", 1);
        var found = l.findClosestBiome3d(h -> h.unwrapKey().map(k -> k.identifier().getPath().equals(biome)).orElse(false), new BlockPos(0, 80, 0), 8000, 32, 64);
        if (found == null) {
          System.out.println("NOCTIS NIGHT MISSING " + biome);
          return;
        }
        var at = found.getFirst();
        l.getChunk(at.getX() >> 4, at.getZ() >> 4);
        int y = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, at.getX(), at.getZ());
        System.out.println("NOCTIS NIGHT START " + biome + " " + at.getX() + " " + y + " " + at.getZ());
        var spot = openSpot(l, at.getX(), at.getZ());
        p.teleportTo(l, spot[0], spot[1], spot[2], Set.of(), (float) spot[3], 6, true);
      });
    if (t == 120) Showcase.shot(mc, "night_start");
    var pending = pendingShot;
    if (pending != null && t % 20 == 10) {
      pendingShot = null;
      Showcase.shot(mc, pending);
    }
    if (t > 200 && t % 200 == 0 && t <= total)
      Showcase.run(mc, p -> census(p, t));
    if (t > 300 && t % 20 == 0 && t < total)
      Showcase.run(mc, p -> aimAtWolf(p, t));
    if (t == total + 40)
      Showcase.run(mc, p -> {
        var l = lim(p);
        var found = l.findClosestBiome3d(h -> h.unwrapKey().map(k -> k.identifier().getPath().equals("mist_grove")).orElse(false), p.blockPosition(), 8000, 32, 64);
        if (found == null) return;
        var at = found.getFirst();
        l.getChunk(at.getX() >> 4, at.getZ() >> 4);
        var spot = openSpot(l, at.getX(), at.getZ());
        p.teleportTo(l, spot[0], spot[1], spot[2], Set.of(), (float) spot[3], 4, true);
      });
    if (t == total + 200) Showcase.shot(mc, "night_mist");
  }

  /** A standing place within 40 blocks of a point with head room and the longest clear lane ahead: x, y, z, yaw. */
  private static double[] openSpot(ServerLevel l, int cx, int cz) {
    var pos = new BlockPos.MutableBlockPos();
    double[] best = {cx + .5, l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, cx, cz) + 1, cz + .5, 0};
    int bestLane = -1;
    for (int r = 0; r < 60; r++) {
      int gx = cx + (int) Math.round(Math.cos(r * 2.4) * (3 + r * .6)), gz = cz + (int) Math.round(Math.sin(r * 2.4) * (3 + r * .6));
      l.getChunk(gx >> 4, gz >> 4);
      int g = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, gx, gz);
      if (!l.getBlockState(pos.set(gx, g, gz)).isAir() || !l.getBlockState(pos.set(gx, g + 1, gz)).isAir() || !l.getBlockState(pos.set(gx, g + 2, gz)).isAir()) continue;
      for (int a = 0; a < 16; a++) {
        double ang = a * Math.PI / 8;
        int lane = 0;
        for (int k = 1; k <= 30; k++) {
          int px = gx + (int) Math.round(Math.cos(ang) * k), pz = gz + (int) Math.round(Math.sin(ang) * k);
          l.getChunk(px >> 4, pz >> 4);
          if (!l.getBlockState(pos.set(px, g + 1, pz)).isAir() || !l.getBlockState(pos.set(px, g + 2, pz)).isAir()) break;
          lane = k;
        }
        if (lane > bestLane) {
          bestLane = lane;
          best = new double[] {gx + .5, g + 1, gz + .5, Math.toDegrees(Math.atan2(-Math.cos(ang), Math.sin(ang)))};
        }
      }
    }
    return best;
  }

  /** Whether the line between two points is free of solid blocks (leaves count as free). */
  private static boolean clear(ServerLevel l, double ax, double ay, double az, double bx, double by, double bz) {
    var pos = new BlockPos.MutableBlockPos();
    double d = Math.sqrt((bx - ax) * (bx - ax) + (by - ay) * (by - ay) + (bz - az) * (bz - az));
    int n = (int) (d * 2);
    for (int i = 1; i < n - 2; i++) {
      double f = (double) i / n;
      var st = l.getBlockState(pos.set((int) Math.floor(ax + (bx - ax) * f), (int) Math.floor(ay + (by - ay) * f), (int) Math.floor(az + (bz - az) * f)));
      if (!st.isAir() && !st.canBeReplaced() && !st.is(net.minecraft.tags.BlockTags.LEAVES)) return false;
    }
    return true;
  }

  private static void census(ServerPlayer p, int t) {
    var l = lim(p);
    var box = new AABB(p.blockPosition()).inflate(128, 64, 128);
    var kinds = new TreeMap<String, Integer>();
    int fresh = 0;
    var wolves = new java.util.ArrayList<Fiends.Fiend>();
    for (var f : l.getEntitiesOfClass(Fiends.Fiend.class, box)) {
      var id = Fiends.KINDS[f.kind].id();
      kinds.merge(id, 1, Integer::sum);
      if (SEEN.add(f.getUUID())) fresh++;
      if (id.endsWith("_werewolf")) wolves.add(f);
    }
    // packs: connected groups of werewolves, each within 14 blocks of another
    int packs = 0;
    var left = new java.util.ArrayList<>(wolves);
    while (!left.isEmpty()) {
      packs++;
      var queue = new java.util.ArrayDeque<Fiends.Fiend>();
      queue.add(left.remove(0));
      while (!queue.isEmpty()) {
        var a = queue.poll();
        var it = left.iterator();
        while (it.hasNext()) {
          var b = it.next();
          if (a.distanceToSqr(b) < 14 * 14) {
            it.remove();
            queue.add(b);
          }
        }
      }
    }
    System.out.println("NOCTIS NIGHT t=" + t + " kinds=" + kinds + " wolves=" + wolves.size() + " packs=" + packs + " new=" + fresh + " howls=" + LimiarAmbience.howls
        + " biome=" + l.getBiome(p.blockPosition()).unwrapKey().map(k -> k.identifier().getPath()).orElse("?"));
  }

  private static void aimAtWolf(ServerPlayer p, int t) {
    if (shots >= 3 || t - lastShot < 600) return;
    var l = lim(p);
    Fiends.Fiend best = null;
    double bd = 60 * 60;
    for (var f : l.getEntitiesOfClass(Fiends.Fiend.class, new AABB(p.blockPosition()).inflate(60))) {
      if (!Fiends.KINDS[f.kind].id().endsWith("_werewolf")) continue;
      double d = f.distanceToSqr(p);
      if (d < bd) {
        bd = d;
        best = f;
      }
    }
    if (best == null) return;
    double wx = best.getX(), wy = best.getY() + best.getBbHeight() * .6, wz = best.getZ();
    double[] cam = null;
    for (int r = 0; r < 48 && cam == null; r++) {
      double ang = r * 0.7, d = 6 + (r % 4) * 2;
      double cx = wx + Math.cos(ang) * d, cz = wz + Math.sin(ang) * d;
      l.getChunk((int) Math.floor(cx) >> 4, (int) Math.floor(cz) >> 4);
      int g = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, (int) Math.floor(cx), (int) Math.floor(cz));
      if (Math.abs(g - best.getY()) > 4) continue;
      if (clear(l, cx, g + 1.6, cz, wx, wy, wz)) cam = new double[] {cx, g, cz};
    }
    if (cam == null) return;
    shots++;
    lastShot = t;
    double dx = wx - cam[0], dz = wz - cam[2], dy = wy - (cam[1] + 1.6);
    float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)), pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
    p.teleportTo(l, cam[0], cam[1], cam[2], Set.of(), yaw, pitch, true);
    System.out.println("NOCTIS NIGHT WOLF " + Fiends.KINDS[best.kind].id() + " at " + Math.round(Math.sqrt(bd)) + " blocks, shot night_wolf_" + shots);
    pendingShot = "night_wolf_" + shots;
  }

  static volatile String pendingShot;
}
