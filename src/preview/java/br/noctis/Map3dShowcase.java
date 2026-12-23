package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * -PnoctisShowcase=map3d -PnoctisNormal -PnoctisNatural (docs/MAP3D.md): a generated world with a village, a castle, mountains and a build made
 * like a player would, explored by flying, then photographed on the 3D map, and timed against the older column relief. Never shipped.
 */
final class Map3dShowcase {
  private Map3dShowcase() {}

  static volatile BlockPos village, mountain, castle, build;

  static void locate(ServerPlayer p) {
    var level = (ServerLevel) p.level();
    var near = level.findNearestMapStructure(net.minecraft.tags.StructureTags.VILLAGE, BlockPos.ZERO, 100, false);
    village = near == null ? BlockPos.ZERO : near;
    var peak = level.findClosestBiome3d(h -> h.is(net.minecraft.world.level.biome.Biomes.JAGGED_PEAKS) || h.is(net.minecraft.world.level.biome.Biomes.STONY_PEAKS) || h.is(net.minecraft.world.level.biome.Biomes.FROZEN_PEAKS), village, 6400, 32, 64);
    mountain = peak == null ? village.offset(600, 0, 600) : peak.getFirst();
    castle = flat(level, village, null, 24);
    build = flat(level, village, castle, 36);
    System.out.println("NOCTIS MAP3D village " + village + " mountain " + mountain);
  }

  /** The flattest dry spot on a ring round the village, away from another one. */
  static BlockPos flat(ServerLevel level, BlockPos from, BlockPos not, int half) {
    BlockPos best = from.offset(150, 0, 0);
    int score = Integer.MAX_VALUE;
    for (int r = 130; r <= 230; r += 50)
      for (int k = 0; k < 12; k++) {
        int x = from.getX() + (int) (Math.cos(k * Math.PI / 6) * r), z = from.getZ() + (int) (Math.sin(k * Math.PI / 6) * r);
        if (not != null && Math.hypot(x - not.getX(), z - not.getZ()) < 100) continue;
        int lo = 999, hi = -999, wet = 0;
        for (int dx = -1; dx <= 1; dx++)
          for (int dz = -1; dz <= 1; dz++) {
            int y = surface(level, x + dx * half, z + dz * half);
            lo = Math.min(lo, y);
            hi = Math.max(hi, y);
            if (!level.getBlockState(new BlockPos(x + dx * half, y - 1, z + dz * half)).getFluidState().isEmpty()) wet++;
          }
        int s = hi - lo + wet * 8;
        if (s < score) {
          score = s;
          best = new BlockPos(x, 0, z);
        }
      }
    System.out.println("NOCTIS MAP3D flat site " + best + " spread " + score);
    return best;
  }

  static int surface(ServerLevel level, int x, int z) {
    level.getChunk(x >> 4, z >> 4);
    return level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
  }

  static void fly(Minecraft mc, double x, double y, double z) {
    Showcase.run(mc, p -> {
      p.setGameMode(GameType.CREATIVE);
      p.getAbilities().flying = true;
      p.onUpdateAbilities();
      p.teleportTo(p.level(), x, y, z, java.util.Set.of(), 0, 35, true);
    });
  }

  static void placeCastle(ServerPlayer p) {
    var level = (ServerLevel) p.level();
    var t = level.getStructureManager().get(net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", "crimson_castle")).orElseThrow();
    var s = t.getSize();
    int x = castle.getX() - s.getX() / 2, z = castle.getZ() - s.getZ() / 2;
    int y = surface(level, x + s.getX() / 2, z + s.getZ() / 2);
    var at = new BlockPos(x, y - 2, z);
    for (int i = 0; i < s.getX(); i += 16) for (int k = 0; k < s.getZ(); k += 16) level.getChunk((x + i) >> 4, (z + k) >> 4);
    t.placeInWorld(level, at, at, new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings(), level.getRandom(), 2);
    castle = at.offset(s.getX() / 2, 0, s.getZ() / 2);
    System.out.println("NOCTIS MAP3D castle at " + castle + " size " + s);
  }

  private static void box(ServerLevel l, BlockPos o, int x0, int y0, int z0, int x1, int y1, int z1, Block b) {
    BlockState s = b.defaultBlockState();
    for (int x = x0; x <= x1; x++) for (int y = y0; y <= y1; y++) for (int z = z0; z <= z1; z++) l.setBlock(o.offset(x, y, z), s, 3);
  }

  /** A house with a gable roof, a round-ish tower, a bridge over a moat and a flag: the things a player builds. */
  static void playerBuild(ServerPlayer p) {
    var l = (ServerLevel) p.level();
    int y = surface(l, build.getX(), build.getZ());
    var o = new BlockPos(build.getX(), y - 1, build.getZ());
    build = o;
    box(l, o, -40, 1, -36, 40, 34, 36, Blocks.AIR);
    box(l, o, -34, 0, -30, 34, 0, 30, Blocks.GRASS_BLOCK);
    box(l, o, -34, -3, -30, 34, -1, 30, Blocks.DIRT);
    // the house
    box(l, o, -20, 1, -8, -4, 7, 8, Blocks.SPRUCE_PLANKS);
    box(l, o, -19, 1, -7, -5, 7, 7, Blocks.AIR);
    for (int c : new int[] {-20, -4}) for (int d : new int[] {-8, 8}) box(l, o, c, 1, d, c, 7, d, Blocks.DARK_OAK_LOG);
    box(l, o, -13, 1, 8, -11, 3, 8, Blocks.AIR);
    box(l, o, -17, 3, 8, -15, 4, 8, Blocks.GLASS);
    box(l, o, -9, 3, 8, -7, 4, 8, Blocks.GLASS);
    for (int k = 0; k <= 9; k++) {
      box(l, o, -21, 8 + k, -9 + k, -3, 8 + k, -9 + k, Blocks.RED_NETHER_BRICKS);
      box(l, o, -21, 8 + k, 9 - k, -3, 8 + k, 9 - k, Blocks.RED_NETHER_BRICKS);
    }
    box(l, o, -7, 8, -4, -6, 19, -3, Blocks.BRICKS);
    // the tower
    for (int h = 1; h <= 20; h++)
      for (int x = -5; x <= 5; x++)
        for (int z = -5; z <= 5; z++) {
          double r = Math.hypot(x, z);
          if (r <= 5.3 && r > 4.0 || h == 20 && r <= 5.3) l.setBlock(o.offset(14 + x, h, -12 + z), (h % 7 == 0 ? Blocks.POLISHED_DEEPSLATE : Blocks.STONE_BRICKS).defaultBlockState(), 3);
          if (h == 21 && r <= 5.3 && r > 4.3 && (x + z & 1) == 0) l.setBlock(o.offset(14 + x, h, -12 + z), Blocks.STONE_BRICKS.defaultBlockState(), 3);
        }
    // a moat and the bridge over it
    box(l, o, 2, -2, 4, 32, 0, 12, Blocks.WATER);
    box(l, o, 2, -3, 4, 32, -3, 12, Blocks.SAND);
    box(l, o, 14, 2, 1, 18, 2, 15, Blocks.OAK_PLANKS);
    box(l, o, 14, 1, 2, 18, 1, 3, Blocks.OAK_PLANKS);
    box(l, o, 14, 1, 13, 18, 1, 14, Blocks.OAK_PLANKS);
    box(l, o, 14, 3, 3, 14, 3, 13, Blocks.OAK_FENCE);
    box(l, o, 18, 3, 3, 18, 3, 13, Blocks.OAK_FENCE);
    // pixel letter N on the ground, the sort of thing people do
    Block[] wool = {Blocks.GOLD_BLOCK, Blocks.LAPIS_BLOCK};
    box(l, o, -2, 0, 16, 0, 0, 28, wool[0]);
    box(l, o, 8, 0, 16, 10, 0, 28, wool[0]);
    for (int k = 0; k <= 10; k++) box(l, o, k - 1, 0, 17 + k, k, 0, 18 + k, wool[1]);
  }

  /** The second round of building, made while the map has already seen the first: a gold pyramid. */
  static void addBuild(ServerPlayer p) {
    var l = (ServerLevel) p.level();
    for (int k = 0; k < 7; k++) box(l, build, -30 + k, 1 + k, 14 + k, -16 - k, 1 + k, 28 - k, Blocks.QUARTZ_BLOCK);
  }

  private static void look(MapScreen m, BlockPos at, float yaw, float pitch, float dist) {
    m.cam.x = at.getX();
    m.cam.z = at.getZ();
    m.cam.ground = at.getY() > 0 ? at.getY() : 70;
    m.cam.yaw = yaw;
    m.cam.pitch = pitch;
    m.zoom(dist);
    m.showPanel(-1);
    // no markers in the close views: the mouse rests in the middle and its tooltip would cover the subject
    long bits = AtlasFilter.DEFAULT;
    m.bits(dist < 400 ? bits & ~(1L << AtlasFilter.MARKERS) : bits);
  }

  private static void report(Minecraft mc, String label) {
    AtlasShowcase.benchReport(mc, label);
    if (mc.screen instanceof MapScreen m) System.out.println("NOCTIS MAP3D " + label + " draw " + m.stats());
  }

  private static void open(Minecraft mc, AtlasConfig.Quality q, boolean voxels) {
    AtlasConfig.put(AtlasConfig.MAP_QUALITY, q);
    AtlasConfig.put(AtlasConfig.MAP_VOXELS, voxels);
    mc.setScreen(new MapScreen());
  }


  /** -PnoctisShowcase=map3drealms: the roofed and the other dimensions, a look round each. */
  static void realms(Minecraft mc, int time) {
    mc.options.hideGui = false;
    if (time == 5) {
      mc.options.renderDistance().set(10);
      mc.options.inactivityFpsLimit().set(net.minecraft.client.InactivityFpsLimit.MINIMIZED);
      AtlasConfig.put(AtlasConfig.MAP_QUALITY, AtlasConfig.Quality.HIGH);
      AtlasConfig.put(AtlasConfig.MAP_VOXELS, true);
      AtlasConfig.put(AtlasConfig.MAP_HINTS, false);
      AtlasConfig.filters(AtlasFilter.DEFAULT);
    }
    if (time < 60) return;
    String[] dims = {"minecraft:the_nether", "noctis:gehena", "noctis:limiar", "minecraft:the_end"};
    int stay = 500, t = time - 60, i = t / stay, r = t % stay;
    if (i >= dims.length) {
      AtlasConfig.put(AtlasConfig.MAP_QUALITY, AtlasConfig.Quality.MEDIUM);
      AtlasConfig.put(AtlasConfig.MAP_HINTS, true);
      mc.stop();
      return;
    }
    int y = i == 0 ? 72 : 110;
    if (r == 0) {
      mc.setScreen(null);
      var id = net.minecraft.resources.Identifier.parse(dims[i]);
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.SPECTATOR);
        var level = p.level().getServer().getLevel(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.DIMENSION, id));
        p.teleportTo(level, 8, y, 8, java.util.Set.of(), 0, 35, true);
      });
    }
    if (r == 300) mc.setScreen(new MapScreen());
    if (mc.screen instanceof MapScreen m) {
      String name = dims[i].substring(dims[i].indexOf(':') + 1);
      if (r == 302) look(m, new BlockPos(8, y, 8), 30, 50, 170);
      if (r == 420) {
        Showcase.shot(mc, "map3d_realm_" + name);
        System.out.println("NOCTIS MAP3D realm " + name + " " + m.stats());
      }
      if (r == 422) look(m, new BlockPos(8, y, 8), 30, 55, 390);
      if (r == 490) Showcase.shot(mc, "map3d_realm_" + name + "_far");
    }
  }

  private static volatile BlockPos spot;

  /**
   * -PnoctisShowcase=map3dfar: the Limiar (close and far) and an End city, explored in a few hops first. The
   * same view is also shot with the expanded vertices, to compare the packed shader with its Java twin pixel by pixel.
   */
  static void far(Minecraft mc, int time) {
    mc.options.hideGui = false;
    if (time == 5) {
      mc.options.renderDistance().set(12);
      mc.options.inactivityFpsLimit().set(net.minecraft.client.InactivityFpsLimit.MINIMIZED);
      AtlasConfig.put(AtlasConfig.MAP_QUALITY, AtlasConfig.Quality.HIGH);
      AtlasConfig.put(AtlasConfig.MAP_VOXELS, true);
      AtlasConfig.put(AtlasConfig.MAP_HINTS, false);
      AtlasConfig.filters(AtlasFilter.DEFAULT);
    }
    if (time < 60) return;
    int[][] hops = {{0, 0}, {220, 0}, {0, 220}, {-220, 0}, {0, -220}};
    int explore = hops.length * 180, stay = explore + 520, t = time - 60, i = t / stay, r = t % stay;
    if (i >= 2) {
      AtlasConfig.put(AtlasConfig.MAP_QUALITY, AtlasConfig.Quality.MEDIUM);
      AtlasConfig.put(AtlasConfig.MAP_HINTS, true);
      mc.stop();
      return;
    }
    var id = net.minecraft.resources.Identifier.parse(i == 0 ? "noctis:limiar" : "minecraft:the_end");
    if (r == 0) {
      mc.setScreen(null);
      boolean end = i == 1;
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.SPECTATOR);
        var level = p.level().getServer().getLevel(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.DIMENSION, id));
        var at = new BlockPos(8, 0, 8);
        if (end) {
          var key = net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.STRUCTURE, net.minecraft.resources.Identifier.withDefaultNamespace("end_city"));
          var city = level.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.STRUCTURE).getOrThrow(key);
          var near = level.getChunkSource().getGenerator().findNearestMapStructure(level, net.minecraft.core.HolderSet.direct(city), new BlockPos(1200, 0, 0), 100, false);
          if (near != null) at = near.getFirst();
        }
        spot = new BlockPos(at.getX(), surface(level, at.getX(), at.getZ()), at.getZ());
        if (spot.getY() <= level.getMinY()) spot = spot.atY(75);
        System.out.println("NOCTIS MAP3D " + id.getPath() + " spot " + spot);
        p.teleportTo(level, spot.getX(), spot.getY() + 60, spot.getZ(), java.util.Set.of(), 0, 35, true);
      });
    }
    if (r > 0 && r < explore && r % 180 == 0 && spot != null) {
      var hop = hops[r / 180];
      Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), spot.getX() + hop[0], spot.getY() + 60, spot.getZ() + hop[1], java.util.Set.of(), 0, 35, true));
    }
    if (r == explore) Showcase.run(mc, p -> p.teleportTo((ServerLevel) p.level(), spot.getX(), spot.getY() + 30, spot.getZ(), java.util.Set.of(), 0, 35, true));
    if (r == explore + 200) mc.setScreen(new MapScreen());
    if (mc.screen instanceof MapScreen m && spot != null) {
      int q = r - explore - 200;
      String name = id.getPath().replace("the_", "");
      // no fog on the close views: it drifts, and the two vertex paths are compared pixel by pixel
      if (q >= 2 && q < 192) m.bits(AtlasFilter.DEFAULT & ~(1L << AtlasFilter.MARKERS) & ~(1L << AtlasFilter.FOG));
      if (q == 2) look(m, spot, 30, 50, 130);
      if (q == 90) {
        Showcase.shot(mc, "map3d_" + name);
        System.out.println("NOCTIS MAP3D " + name + " close " + m.stats());
      }
      if (q == 132) {
        System.setProperty("noctis.map3d.expanded", "true");
        m.dropVoxels();
      }
      if (q == 190) {
        Showcase.shot(mc, "map3d_" + name + "_expanded");
        System.clearProperty("noctis.map3d.expanded");
        m.dropVoxels();
      }
      if (q == 192) look(m, spot, 30, 55, 500);
      if (q == 300) {
        Showcase.shot(mc, "map3d_" + name + "_far");
        System.out.println("NOCTIS MAP3D " + name + " far " + m.stats());
      }
    }
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = false;
    if (time == 5) {
      mc.options.renderDistance().set(Integer.getInteger("noctis.map3d.distance", 16));
      mc.options.simulationDistance().set(5);
      mc.options.enableVsync().set(false);
      mc.options.framerateLimit().set(260);
      mc.options.inactivityFpsLimit().set(net.minecraft.client.InactivityFpsLimit.MINIMIZED);
      AtlasConfig.put(AtlasConfig.MAP_QUALITY, AtlasConfig.Quality.HIGH);
      AtlasConfig.put(AtlasConfig.MAP_VOXELS, true);
      AtlasConfig.put(AtlasConfig.MAP_HINTS, false);
      AtlasConfig.filters(AtlasFilter.DEFAULT);
    }
    if (time == 15) Showcase.run(mc, Map3dShowcase::locate);
    if (time < 100) return;
    int t = time - 100;
    // explore: a 3 by 3 of stops round the village, then round the mountain
    int[][] grid = {{0, 0}, {330, 0}, {330, 330}, {0, 330}, {-330, 330}, {-330, 0}, {-330, -330}, {0, -330}, {330, -330}};
    int stay = 160;
    if (t % stay == 0 && t / stay < grid.length) fly(mc, village.getX() + grid[t / stay][0], 230, village.getZ() + grid[t / stay][1]);
    int b = grid.length * stay;
    if (t % stay == 0 && t >= b && (t - b) / stay < 4) {
      int[][] m = {{0, 0}, {300, 0}, {0, 300}, {-300, -100}};
      var g = m[(t - b) / stay];
      fly(mc, mountain.getX() + g[0], 260, mountain.getZ() + g[1]);
    }
    int c = b + 4 * stay;
    if (t == c) fly(mc, castle.getX(), 200, castle.getZ());
    if (t == c + 120) Showcase.run(mc, Map3dShowcase::placeCastle);
    if (t == c + 200) fly(mc, build.getX(), 140, build.getZ());
    if (t == c + 300) Showcase.run(mc, Map3dShowcase::playerBuild);
    int o = c + 560;
    if (t == o - 20) {
      var store = VoxelAtlas.store("minecraft:overworld");
      System.out.println("NOCTIS MAP3D " + VoxelAtlas.summary());
      System.out.println("NOCTIS MAP3D " + MapAtlas.summary());
      var flat = MapAtlas.current();
      store.maintain(true);
      store.drain();
      flat.maintain(true);
      flat.drain();
      System.out.println("NOCTIS MAP3D store chunks=" + store.chunkCount() + " memory=" + store.memoryBytes() + " disk=" + store.diskBytes() + " (flat samples: chunks=" + flat.chunkCount() + " disk=" + flat.diskBytes() + ")");
    }
    if (t == o) open(mc, AtlasConfig.Quality.HIGH, true);
    if (mc.screen instanceof MapScreen m && t > o && t < o + 1000) {
      int r = t - o;
      if (r == 2) look(m, village, 25, 45, 150);
      if (r == 100) {
        System.out.println("NOCTIS MAP3D village " + m.stats());
        Showcase.shot(mc, "map3d_village");
      }
      if (r == 102) look(m, castle, -35, 38, 170);
      if (r == 200) Showcase.shot(mc, "map3d_castle");
      if (r == 202) look(m, build, 20, 42, 105);
      if (r == 300) Showcase.shot(mc, "map3d_build");
      if (r == 302) {
        System.out.println("NOCTIS MAP3D before edit " + VoxelAtlas.summary());
        Showcase.run(mc, Map3dShowcase::addBuild);
      }
      if (r == 420) {
        System.out.println("NOCTIS MAP3D after edit " + VoxelAtlas.summary());
        Showcase.shot(mc, "map3d_build_edited");
      }
      if (r == 422) look(m, mountain, 40, 34, 520);
      if (r == 560) Showcase.shot(mc, "map3d_mountain");
      if (r == 562) look(m, village, 20, 48, 520);
      if (r == 700) Showcase.shot(mc, "map3d_overview");
      if (r == 702) look(m, village, 0, 55, 1500);
      if (r == 860) {
        Showcase.shot(mc, "map3d_far");
        System.out.println("NOCTIS MAP3D far " + m.stats());
      }
      if (r == 862) look(m, build, 0, 90, 150);
      if (r == 960) Showcase.shot(mc, "map3d_top");
    }
    // the same two places on the older column relief, to compare
    int p = o + 1000;
    if (t == p) {
      mc.setScreen(null);
      open(mc, AtlasConfig.Quality.HIGH, false);
    }
    if (mc.screen instanceof MapScreen m && t > p && t < p + 320) {
      int r = t - p;
      if (r == 2) look(m, village, 25, 45, 150);
      if (r == 100) Showcase.shot(mc, "map3d_old_village");
      if (r == 102) look(m, castle, -35, 38, 170);
      if (r == 200) Showcase.shot(mc, "map3d_old_castle");
    }
    // timing: the same turning view over everything explored, per mode
    int q = p + 330;
    Object[][] modes = {{AtlasConfig.Quality.MEDIUM, false}, {AtlasConfig.Quality.HIGH, false}, {AtlasConfig.Quality.MEDIUM, true}, {AtlasConfig.Quality.HIGH, true}, {AtlasConfig.Quality.HIGH, true, "expanded"}, {AtlasConfig.Quality.HIGH, true}};
    for (int i = 0; i < modes.length; i++) {
      for (int d = 0; d < 2; d++) {
        int s = q + (i * 2 + d) * 420;
        String label = (((Boolean) modes[i][1]) ? "voxel " : "relief ") + modes[i][0] + (modes[i].length > 2 ? " expanded" : "") + (d == 0 ? " at 400" : " at 1200");
        if (t == s) {
          mc.setScreen(null);
          System.gc();
          if (modes[i].length > 2) System.setProperty("noctis.map3d.expanded", "true");
          else System.clearProperty("noctis.map3d.expanded");
          if (mc.screen instanceof MapScreen old) old.dropVoxels();
          MapScreen.forget();
          open(mc, (AtlasConfig.Quality) modes[i][0], (Boolean) modes[i][1]);
          MapScreen.spin = 0;
        }
        if (mc.screen instanceof MapScreen m) {
          if (t == s + 2) look(m, village, 20, 48, d == 0 ? 400 : 1200);

          if (t == s + 248) Showcase.shot(mc, "map3d_bench_" + i + "_" + d);
          if (t == s + 250) {
            System.out.println("NOCTIS MAP3D " + label + " warm " + m.stats());
            MapScreen.spin = 0.6f;
            AtlasShowcase.benchStart(mc);
          }
          if (t == s + 400) {
            report(mc, label);
            MapRenderer.gpuNanos = MapRenderer.gpuPasses = 0;
            MapRenderer.profile = true;
          }
          if (t == s + 415) {
            MapRenderer.profile = false;
            System.out.println("NOCTIS MAP3D " + label + " GPU " + String.format("%.3f ms a render over %d renders", MapRenderer.gpuPasses == 0 ? 0 : MapRenderer.gpuNanos / 1e6 / MapRenderer.gpuPasses, MapRenderer.gpuPasses));
            MapScreen.spin = 0;
            var rt = Runtime.getRuntime();
            System.gc();
            System.out.println("NOCTIS MAP3D " + label + " java heap " + (rt.totalMemory() - rt.freeMemory()) / 1024 / 1024 + " MB");
          }
        }
      }
    }
    if (t == q + modes.length * 2 * 420 + 20) {
      AtlasConfig.put(AtlasConfig.MAP_VOXELS, true);
      AtlasConfig.put(AtlasConfig.MAP_QUALITY, AtlasConfig.Quality.MEDIUM);
      AtlasConfig.put(AtlasConfig.MAP_HINTS, true);
      mc.stop();
    }
  }
}
