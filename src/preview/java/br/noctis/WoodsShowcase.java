package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Preview scene `woods` (never shipped): for each forest biome named in NOCTIS_WOODS (comma list, default all five) of the Limiar, loads a square of chunks round the
 * nearest region of that biome (timing the generation), scans it for the forest works (walkway, trunk den, root cave, giant mushroom, brook) and shoots each find from the
 * ground and from inside, plus ground views among the trunks. Output: run/screenshots/showcase_woods_<biome>_<what>.png, and "NOCTIS WOODS ..." lines.
 * NOCTIS_WOODS_R sets the radius in chunks (default 7).
 */
final class WoodsShowcase {
  private WoodsShowcase() {}

  private static final int SLOT = 1900;
  private static final String[] ALL = {"silverwood", "moon_pinewood", "rootfall", "fang_thicket", "mist_grove"};
  private static final String[] WHAT = {"walk_a", "walk_b", "den_a", "den_b", "cave_a", "cave_b", "mush_a", "brook_a", "ground_a", "ground_b", "ground_c", "air_a"};
  private static final int STEP = 130;
  private static final List<double[]> shots = new ArrayList<>();   // x, y, z, yaw, pitch per WHAT index; NaN when not found

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    String env = System.getenv("NOCTIS_WOODS");
    String[] biomes = env == null ? ALL : env.split(",");
    for (int i = 0; i < biomes.length; i++) {
      int t = time - 30 - i * SLOT, idx = i;
      if (t == 0)
        Showcase.run(mc, p -> scan(p, biomes[idx]));
      for (int k = 0; k < WHAT.length; k++) {
        int kk = k;
        if (t == 300 + k * STEP)
          Showcase.run(mc, p -> {
            if (shots.size() <= kk || Double.isNaN(shots.get(kk)[0])) return;
            var s = shots.get(kk);
            p.teleportTo(lim(p), s[0], s[1], s[2], java.util.Set.of(), (float) s[3], (float) s[4], true);
          });
        if (t == 300 + k * STEP + 95 && shots.size() > k && !Double.isNaN(shots.get(k)[0])) Showcase.shot(mc, "woods_" + biomes[idx] + "_" + WHAT[k]);
      }
    }
    if (time > 60 + biomes.length * SLOT + 40) mc.stop();
  }

  private static net.minecraft.server.level.ServerLevel lim(net.minecraft.server.level.ServerPlayer p) {
    return p.level().getServer().getLevel("gehena".equals(System.getenv("NOCTIS_WOODS_DIM")) ? Gehena.KEY : Noctis.REALM);
  }

  private static boolean inBiome(net.minecraft.server.level.ServerLevel l, int x, int y, int z, String b) {
    y = "gehena".equals(System.getenv("NOCTIS_WOODS_DIM")) ? l.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) - 1 : y;
    return l.getBiome(new BlockPos(x, y, z)).unwrapKey().map(k -> k.identifier().getPath().equals(b)).orElse(false);
  }

  private static double yawTo(double fx, double fz, double tx, double tz) {
    return Math.toDegrees(Math.atan2(-(tx - fx), tz - fz));
  }

  private static void look(List<double[]> out, int slot, double cx, double cy, double cz, double tx, double ty, double tz) {
    while (out.size() <= slot) out.add(new double[] {Double.NaN, 0, 0, 0, 0});
    double dx = tx - cx, dz = tz - cz, dh = Math.hypot(dx, dz);
    out.set(slot, new double[] {cx, cy, cz, yawTo(cx, cz, tx, tz), -Math.toDegrees(Math.atan2(ty - cy, Math.max(.01, dh)))});
  }


  private static boolean open(net.minecraft.server.level.ServerLevel l, int x, int y, int z) {
    var pos = new BlockPos.MutableBlockPos();
    for (int dx = -1; dx <= 1; dx++)
      for (int dz = -1; dz <= 1; dz++)
        for (int dy = -1; dy <= 1; dy++) {
          var b = l.getBlockState(pos.set(x + dx, y + dy, z + dz));
          if (!b.isAir() && !b.canBeReplaced()) return false;
        }
    return true;
  }

  /** The obstruction of the line from a camera to a target: solid blocks count 1, leaves half. */
  private static double blocked(net.minecraft.server.level.ServerLevel l, double cx, double cy, double cz, double tx, double ty, double tz) {
    var pos = new BlockPos.MutableBlockPos();
    double dist = Math.sqrt((tx - cx) * (tx - cx) + (ty - cy) * (ty - cy) + (tz - cz) * (tz - cz)), sum = 0;
    int n = (int) (dist * 1.5);
    for (int i = 1; i < n - 2; i++) {
      double f = (double) i / n;
      var b = l.getBlockState(pos.set((int) Math.floor(cx + (tx - cx) * f), (int) Math.floor(cy + (ty - cy) * f), (int) Math.floor(cz + (tz - cz) * f)));
      if (b.isAir() || b.canBeReplaced()) continue;
      sum += b.is(net.minecraft.tags.BlockTags.LEAVES) ? .5 : 1;
    }
    return sum;
  }

  /** The best clear viewpoint round a target: distance, angle and height are searched for the least obstructed line with an open cell for the lens. */
  private static void view(net.minecraft.server.level.ServerLevel l, List<double[]> out, int slot, double tx, double ty, double tz, double dmin, double dmax, double hmin, double hmax) {
    double bestScore = 1e9;
    double[] best = null;
    for (double d = dmin; d <= dmax; d += 3)
      for (int a = 0; a < 16; a++)
        for (double h = hmin; h <= hmax; h += 3) {
          double ang = a * Math.PI / 8;
          double cx = tx + Math.cos(ang) * d, cz = tz + Math.sin(ang) * d, cy = ty + h;
          l.getChunk((int) Math.floor(cx) >> 4, (int) Math.floor(cz) >> 4);
          if (dmax < 4 ? !l.getBlockState(new BlockPos((int) Math.floor(cx), (int) Math.floor(cy), (int) Math.floor(cz))).isAir() || !l.getBlockState(new BlockPos((int) Math.floor(cx), (int) Math.floor(cy) + 1, (int) Math.floor(cz))).isAir() : !open(l, (int) Math.floor(cx), (int) Math.floor(cy), (int) Math.floor(cz))) continue;
          double sc = blocked(l, cx, cy, cz, tx, ty, tz) + Math.abs(d - (dmin + dmax) / 2) * .02;
          if (sc < bestScore) {
            bestScore = sc;
            best = new double[] {cx, cy, cz};
          }
        }
    if (best != null) look(out, slot, best[0], best[1], best[2], tx, ty, tz);
  }

  private static void scan(net.minecraft.server.level.ServerPlayer p, String biome) {
    var l = lim(p);
    p.setGameMode(GameType.SPECTATOR);
    Noctis.put(p, "path", 2);
    Noctis.put(p, "line", 1);
    shots.clear();
    var found = l.findClosestBiome3d(h -> h.unwrapKey().map(k -> k.identifier().getPath().equals(biome)).orElse(false), new BlockPos(0, 80, 0), 8000, 32, 64);
    if (found == null) {
      System.out.println("NOCTIS WOODS MISSING " + biome);
      return;
    }
    var at = found.getFirst();
    int R = Integer.getInteger("noctis.woodsR", Integer.parseInt(System.getenv().getOrDefault("NOCTIS_WOODS_R", "7")));
    long t0 = System.nanoTime();
    int n = 0;
    for (int dx = -R; dx <= R; dx++)
      for (int dz = -R; dz <= R; dz++) {
        l.getChunk((at.getX() >> 4) + dx, (at.getZ() >> 4) + dz);
        n++;
      }
    long ms = (System.nanoTime() - t0) / 1_000_000L;
    System.out.println("NOCTIS WOODS GEN " + biome + " at " + at.getX() + " " + at.getZ() + " chunks " + n + " ms " + ms + " per chunk " + (ms / Math.max(1, n)));
    int x0 = ((at.getX() >> 4) - R) << 4, z0 = ((at.getZ() >> 4) - R) << 4, x1 = x0 + (2 * R + 1) * 16, z1 = z0 + (2 * R + 1) * 16;
    var pos = new BlockPos.MutableBlockPos();
    int[] walk = null, den = null, cave = null, mush = null, brook = null;
    int walkCount = 0, denCount = 0, caveCount = 0, mushCount = 0, brookCount = 0;
    var planks = Flora.block("ghostwood_planks");
    var campfire = Flora.block("bone_campfire");
    var fur = Flora.block("fur_block");
    var caps = new net.minecraft.world.level.block.Block[] {Flora.block("cap_amber"), Flora.block("cap_pale"), Flora.block("cap_dusk"), Flora.block("cap_ember")};
    var vine = Flora.block("moon_vine");
    for (int x = x0; x < x1; x++)
      for (int z = z0; z < z1; z++) {
        if (!inBiome(l, x, 80, z, biome)) continue;
        for (int y = 64; y < 190; y++) {
          var b = l.getBlockState(pos.set(x, y, z)).getBlock();
          if (b == Blocks.AIR) continue;
          if (b == planks && y >= 90 && l.getBlockState(pos.set(x, y - 1, z)).isAir()) {
            walkCount++;
            if (walk == null && l.getBlockState(pos.set(x + 1, y, z)).getBlock() == planks && l.getBlockState(pos.set(x - 1, y, z)).getBlock() == planks
                || walk == null && l.getBlockState(pos.set(x, y, z + 1)).getBlock() == planks && l.getBlockState(pos.set(x, y, z - 1)).getBlock() == planks)
              walk = new int[] {x, y, z};
          } else if (b == campfire) {
            if (l.getBlockState(pos.set(x, y + 7, z)).getBlock() == planks) {
              denCount++;
              if (den == null) den = new int[] {x, y, z};
            } else if (l.getBlockState(pos.set(x, y - 1, z)).getBlock() == fur) {
              caveCount++;
              if (cave == null) cave = new int[] {x, y, z};
            }
          } else if (mush == null && (b == caps[0] || b == caps[1] || b == caps[2] || b == caps[3])) {
            mushCount++;
            mush = new int[] {x, y, z};
          } else if (b == Blocks.WATER && y >= 64 && brook == null && l.getBlockState(pos.set(x, y + 1, z)).isAir() && l.getBlockState(pos.set(x + 3, y, z)).getBlock() == Blocks.WATER
              && l.getBlockState(pos.set(x, y, z + 3)).getBlock() == Blocks.WATER) {
            brookCount++;
            brook = new int[] {x, y, z};
          }
        }
      }
    System.out.println("NOCTIS WOODS FOUND " + biome + " walk " + walkCount + " den " + denCount + " cave " + caveCount + " mushroom " + mushCount + " water " + brookCount);
    if (walk != null) {
      System.out.println("NOCTIS WOODS WALK " + walk[0] + " " + walk[1] + " " + walk[2]);
      int wx = walk[0], wy = walk[1], wz = walk[2];
      boolean alongX = l.getBlockState(new BlockPos(wx + 1, wy, wz)).getBlock() == planks && l.getBlockState(new BlockPos(wx - 1, wy, wz)).getBlock() == planks;
      int gy = l.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, wx, wz);
      // from below: stand 26 blocks off to the side on the ground and look up at the deck
      view(l, shots, 0, wx, wy, wz, 16, 34, -(wy - Math.max(gy, 66)) + 1, -(wy - Math.max(gy, 66)) + 9);
      // on the deck: stand on it and look along it
      var posm = new BlockPos.MutableBlockPos();
      int run = 0;
      for (int s2 = 1; s2 < 30; s2++) {
        if (l.getBlockState(posm.set(wx + (alongX ? s2 : 0), wy, wz + (alongX ? 0 : s2))).getBlock() != planks) break;
        run = s2;
      }
      look(shots, 1, wx + .5, wy + 2.6, wz + .5, wx + (alongX ? run + 3 : 0) + .5, wy + 1.5, wz + (alongX ? 0 : run + 3) + .5);
    }
    if (den != null) {
      System.out.println("NOCTIS WOODS DEN " + den[0] + " " + den[1] + " " + den[2]);
      int dx = den[0], dy = den[1], dz = den[2];
      // the head pike marks the door side: find the nearest one
      view(l, shots, 2, dx, dy + 6, dz, 12, 26, -4, 6);
      view(l, shots, 3, dx, dy + 1, dz, 1.5, 3, .7, .9);
    }
    if (cave != null) {
      System.out.println("NOCTIS WOODS CAVE " + cave[0] + " " + cave[1] + " " + cave[2]);
      int cx = cave[0], cy = cave[1], cz = cave[2];
      view(l, shots, 4, cx, cy + 1, cz, 10, 22, -1, 6);
      view(l, shots, 5, cx, cy + 1, cz, 1.5, 3, .7, .9);
    }
    if (mush != null) {
      System.out.println("NOCTIS WOODS MUSHROOM " + mush[0] + " " + mush[1] + " " + mush[2]);
      view(l, shots, 6, mush[0], mush[1] - 1, mush[2], 10, 22, -4, 6);
    }
    if (brook != null) {
      System.out.println("NOCTIS WOODS BROOK " + brook[0] + " " + brook[1] + " " + brook[2]);
      view(l, shots, 7, brook[0], brook[1], brook[2], 7, 16, 3, 9);
    }
    // ground views among the trunks: three spots round the biome sample, each on open ground looking along the longest clear lane
    int placed = 0;
    for (int ring = 0; ring < 48 && placed < 3; ring++) {
      int gx = at.getX() + (int) Math.round(Math.cos(ring * 2.4) * (10 + ring * 3)), gz = at.getZ() + (int) Math.round(Math.sin(ring * 2.4) * (10 + ring * 3));
      if (!inBiome(l, gx, 80, gz, biome)) continue;
      int g = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, gx, gz);
      if (g < 40 || !l.getBlockState(pos.set(gx, g, gz)).isAir() || !l.getBlockState(pos.set(gx, g + 1, gz)).isAir() || !l.getBlockState(pos.set(gx, g + 2, gz)).isAir()) continue;
      double bestYaw = 0;
      int bestLane = -1;
      for (int a = 0; a < 16; a++) {
        double ang = a * Math.PI / 8;
        int lane = 0;
        for (int s = 1; s <= 24; s++) {
          int px = gx + (int) Math.round(Math.cos(ang) * s), pz = gz + (int) Math.round(Math.sin(ang) * s);
          if (!l.getBlockState(pos.set(px, g + 1, pz)).isAir() || !l.getBlockState(pos.set(px, g + 2, pz)).isAir()) break;
          lane = s;
        }
        if (lane > bestLane) {
          bestLane = lane;
          bestYaw = Math.toDegrees(Math.atan2(-Math.cos(ang), Math.sin(ang)));
        }
      }
      if (bestLane < 8) continue;
      while (shots.size() <= 8 + placed) shots.add(new double[] {Double.NaN, 0, 0, 0, 0});
      shots.set(8 + placed, new double[] {gx + .5, g + 1.7, gz + .5, bestYaw, 4});
      placed++;
    }
    // air: from above the crowns, looking down at the sample
    int top = l.getHeight(Heightmap.Types.MOTION_BLOCKING, at.getX(), at.getZ());
    while (shots.size() <= 11) shots.add(new double[] {Double.NaN, 0, 0, 0, 0});
    shots.set(11, new double[] {at.getX() + .5, top + 26, at.getZ() + .5, 35, 38});
    p.teleportTo(l, at.getX() + .5, top + 26, at.getZ() + .5, java.util.Set.of(), 35, 38, true);
  }
}
