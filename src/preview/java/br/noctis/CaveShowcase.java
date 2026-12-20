package br.noctis;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.QuartPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Preview scene {@code caves} (never shipped): flies a spectator camera into the caves of a realm and photographs them from inside, and finds cave
 * mouths on the surface and photographs them from outside. Needs -PnoctisNatural -PnoctisNormal and -PnoctisSeed=N.
 *
 * <p>Environment: NOCTIS_DIM (limiar|gehena), NOCTIS_CAVE_BIOMES (comma list of biome ids, default the cave biomes of the realm), NOCTIS_CAVE_N (spots per
 * biome, default 2), NOCTIS_CAVE_ENTRANCES (cave mouths to photograph, default 0), NOCTIS_CAVE_R (search radius in blocks, default 1400), NOCTIS_WALK_LIGHT=1
 * (night vision: composition only, the default views are the honest ones), NOCTIS_CAVE_ORIGIN="x z" (centre of the search). Prints "NOCTIS CAVE" lines
 * (spot, light, what the walls are made of) and writes run/screenshots/showcase_caves_{dim}_{biome}_{i}{a|b|c}.png.
 */
final class CaveShowcase {
  private CaveShowcase() {}

  record View(String name, double x, double y, double z, float yaw, float pitch) {}

  static volatile boolean done;
  static final List<View> VIEWS = Collections.synchronizedList(new ArrayList<>());
  static volatile ServerLevel TARGET;
  static int t0 = -1;
  static final boolean LIGHT = GenScan.env("NOCTIS_WALK_LIGHT", "").equals("1");
  /** NOCTIS_CAVE_STATS=1: print the numbers (light, water, decoration, biome changes) of every spot and take no pictures. */
  /** NOCTIS_CAVE_WET=1 keeps the spots under lakes (default: they are skipped, the aquifers of a lake flood the caves within 12 blocks of its floor, as in vanilla). */
  static final boolean DRYONLY = !GenScan.env("NOCTIS_CAVE_WET", "").equals("1");
  static final boolean STATS = GenScan.env("NOCTIS_CAVE_STATS", "").equals("1");

  static float yawOf(double dx, double dz) {
    return (float) Math.toDegrees(Math.atan2(dz, dx)) - 90f;
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (time == 20)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.SPECTATOR);
        if (LIGHT) p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 1000000, 0, false, false));
        try {
          prepare(p);
        } catch (Throwable t) {
          t.printStackTrace();
        }
        done = true;
      });
    if (done && t0 < 0) t0 = time;
    if (t0 >= 0) {
      int k = (time - t0) / 120, ph = (time - t0) % 120;
      if (k >= VIEWS.size()) {
        if (time - t0 > VIEWS.size() * 120 + 10) mc.stop();
        return;
      }
      var v = VIEWS.get(k);
      if (ph == 0)
        Showcase.run(mc, p -> {
          p.getAbilities().flying = true;
          p.onUpdateAbilities();
          p.teleportTo(TARGET, v.x(), v.y(), v.z(), Set.of(), v.yaw(), v.pitch(), true);
        });
      if (ph == 100) Showcase.shot(mc, "caves_" + v.name());
    }
  }

  /** What a camera at (x, y, z) would see along a direction: blocks that are decoration or light (no collision, or emitting) in a corridor 9 wide and 6 high, 3 to 26 cells out. */
  static double richness(ServerLevel l, BlockPos.MutableBlockPos mp, int x, int y, int z, double a) {
    double dx = Math.cos(a), dz = Math.sin(a), score = 0;
    for (int n = 3; n <= 26; n++)
      for (int w = -4; w <= 4; w++)
        for (int h = 0; h <= 6; h++) {
          int px = (int) Math.floor(x + .5 + dx * n - dz * w), pz = (int) Math.floor(z + .5 + dz * n + dx * w);
          var st = l.getBlockState(mp.set(px, y + h, pz));
          if (st.isAir() || !st.getFluidState().isEmpty()) continue;
          if (st.getCollisionShape(l, mp).isEmpty() || st.getLightEmission() > 0) score += 1.0;
        }
    return score;
  }

  static boolean air(ServerLevel l, BlockPos.MutableBlockPos mp, int x, int y, int z) {
    return l.getBlockState(mp.set(x, y, z)).isAir();
  }

  static boolean dry(ServerLevel l, BlockPos.MutableBlockPos mp, int x, int y, int z) {
    return l.getBlockState(mp.set(x, y, z)).getFluidState().isEmpty();
  }

  static void prepare(net.minecraft.server.level.ServerPlayer p) {
    boolean lim = !"gehena".equals(GenScan.env("NOCTIS_DIM", "limiar"));
    String dim = lim ? "limiar" : "gehena";
    ServerLevel l = p.level().getServer().getLevel(lim ? Noctis.REALM : Gehena.KEY);
    TARGET = l;
    String def = lim ? "gloam_caverns" : "vein_caverns,flesh_maw,hollow_deeps,frozen_catacombs";
    String[] targets = GenScan.env("NOCTIS_CAVE_BIOMES", def).split(",");
    int per = Integer.parseInt(GenScan.env("NOCTIS_CAVE_N", "2"));
    int ent = Integer.parseInt(GenScan.env("NOCTIS_CAVE_ENTRANCES", "0"));
    int radius = Integer.parseInt(GenScan.env("NOCTIS_CAVE_R", "1400"));
    String[] og = GenScan.env("NOCTIS_CAVE_ORIGIN", "0 0").trim().split("\\s+");
    int ox = Integer.parseInt(og[0]), oz = Integer.parseInt(og[1]);
    p.teleportTo(l, ox, 120, oz, Set.of(), 0f, 0f, true);
    var source = l.getChunkSource().getGenerator().getBiomeSource();
    var sampler = l.getChunkSource().randomState().sampler();
    var mp = new BlockPos.MutableBlockPos();
    for (String target : targets) {
      var key = ResourceKey.create(Registries.BIOME, Identifier.fromNamespaceAndPath("noctis", target.trim()));
      List<int[]> cands = new ArrayList<>();
      // candidate cells by the noise alone (no chunk needed), nearest first
      for (int r = 0; r <= radius; r += 48)
        for (int x = -r; x <= r; x += 48)
          for (int z = -r; z <= r; z += 48) {
            if (Math.max(Math.abs(x), Math.abs(z)) != r) continue;
            for (int y = 150; y >= 0; y -= 10)
              if (source.getNoiseBiome(QuartPos.fromBlock(ox + x), QuartPos.fromBlock(y), QuartPos.fromBlock(oz + z), sampler).is(key)) {
                cands.add(new int[] {ox + x, y, oz + z});
                break;
              }
          }
      System.out.println("NOCTIS CAVE " + dim + " " + target + " candidates " + cands.size());
      List<double[]> chosen = new ArrayList<>();
      int tried = 0, wetSkipped = 0;
      for (int[] c : cands) {
        if (chosen.size() >= per || tried++ > 60) break;
        boolean near = false;
        for (double[] ch : chosen) if (Math.hypot(ch[0] - c[0], ch[2] - c[2]) < 90) near = true;
        if (near) continue;
        double[] best = null;
        double bestScore = 0;
        l.getChunk(c[0] >> 4, c[2] >> 4);
        for (int x = c[0] - 14; x <= c[0] + 14; x += 2)
          for (int z = c[2] - 14; z <= c[2] + 14; z += 2)
            for (int y = 24; y <= 150; y += 2) {
              if (!air(l, mp, x, y, z) || !air(l, mp, x, y + 1, z) || !air(l, mp, x, y + 2, z)) continue;
              var below = l.getBlockState(mp.set(x, y - 1, z));
              if (below.isAir() || !below.getFluidState().isEmpty()) continue;
              if (!dry(l, mp, x, y, z) || !dry(l, mp, x, y + 1, z)) continue;
              if (!l.getBiome(mp.set(x, y + 1, z)).is(key)) continue;
              if (DRYONLY && l.getHeight(Heightmap.Types.WORLD_SURFACE, x, z) != l.getHeight(Heightmap.Types.OCEAN_FLOOR, x, z)) continue;
              if (DRYONLY) {                                              // a flooded spot (a cave that opens near a lake is filled to sea level, as in vanilla) is not a picture of the cave
                int wet = 0;
                for (int wx = -6; wx <= 6 && wet < 40; wx += 2) for (int wz = -6; wz <= 6 && wet < 40; wz += 2) for (int wy = -2; wy <= 8; wy += 2) if (!dry(l, mp, x + wx, y + wy, z + wz)) wet++;
                if (wet >= 6) {
                  wetSkipped++;
                  continue;
                }
              }   // a lake roofs it: the aquifers flood what lies within 12 blocks of a lake floor
              double[] lens = new double[8];
              for (int d = 0; d < 8; d++) {
                double a = d * Math.PI / 4, dx = Math.cos(a), dz = Math.sin(a);
                int n = 0;
                while (n < 30 && air(l, mp, (int) Math.floor(x + .5 + dx * (n + 1)), y + 1, (int) Math.floor(z + .5 + dz * (n + 1)))) n++;
                lens[d] = n;
              }
              int up = 0;
              while (up < 16 && air(l, mp, x, y + 2 + up, z)) up++;
              double[] s = lens.clone();
              Arrays.sort(s);
              double score = s[7] + s[6] + 0.6 * up;
              if (s[7] >= 12 && score > bestScore) {
                bestScore = score;
                // the two directions with the most to look at: dressing (non-solid or light-emitting blocks) in a corridor 9 wide, but a run of at least 8 air cells
                int bd = -1, sd = -1;
                double[] rich = new double[8];
                for (int d = 0; d < 8; d++) rich[d] = lens[d] < 8 ? -1 : richness(l, mp, x, y, z, d * Math.PI / 4);
                for (int d = 0; d < 8; d++) if (rich[d] >= 0 && (bd < 0 || rich[d] > rich[bd])) bd = d;
                if (bd < 0) {
                  bd = 0;
                  for (int d = 1; d < 8; d++) if (lens[d] > lens[bd]) bd = d;
                }
                for (int d = 0; d < 8; d++) {
                  int off = Math.min((d - bd + 8) % 8, (bd - d + 8) % 8);
                  if (off >= 2 && rich[d] >= 0 && (sd < 0 || rich[d] > rich[sd])) sd = d;
                }
                best = new double[] {x + .5, y, z + .5, bd * 45.0, sd < 0 ? (bd + 4) % 8 * 45.0 : sd * 45.0, up};
              }
            }
        if (best != null) {
          chosen.add(best);
          int i = chosen.size();
          mp.set((int) best[0], (int) best[1] + 1, (int) best[2]);
          // what the room is made of: the blocks next to the spot, up to 6 cells away
          Map<String, Integer> mat = new TreeMap<>();
          for (int dx = -6; dx <= 6; dx++)
            for (int dy = -4; dy <= 8; dy++)
              for (int dz = -6; dz <= 6; dz++) {
                var st = l.getBlockState(new BlockPos((int) best[0] + dx, (int) best[1] + dy, (int) best[2] + dz));
                if (st.isAir()) continue;
                String n = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(st.getBlock()).toString();
                mat.merge(n, 1, Integer::sum);
              }
          var top = new ArrayList<>(mat.entrySet());
          top.sort((a, b) -> b.getValue() - a.getValue());
          StringBuilder sb = new StringBuilder();
          for (int q = 0; q < Math.min(8, top.size()); q++) sb.append(top.get(q).getKey().replace("noctis:", "")).append('=').append(top.get(q).getValue()).append(' ');
          System.out.println("NOCTIS CAVE " + dim + " " + target + " #" + i + " at " + (int) best[0] + " " + (int) best[1] + " " + (int) best[2]
              + " up=" + (int) best[5] + " blockLight=" + l.getBrightness(LightLayer.BLOCK, mp) + " skyLight=" + l.getBrightness(LightLayer.SKY, mp) + " mat: " + sb);
          stats(l, dim, target, i, (int) best[0], (int) best[1], (int) best[2], key, source, sampler);
          double ex = best[0], ey = best[1] + 0.01, ez = best[2];
          if (!STATS) VIEWS.add(new View(dim + "_" + target + "_" + i + "a", ex, ey, ez, yawOf(Math.cos(Math.toRadians(best[3])), Math.sin(Math.toRadians(best[3]))), 5f));
          if (!STATS) VIEWS.add(new View(dim + "_" + target + "_" + i + "b", ex, ey, ez, yawOf(Math.cos(Math.toRadians(best[4])), Math.sin(Math.toRadians(best[4]))), 3f));
          if (!STATS) VIEWS.add(new View(dim + "_" + target + "_" + i + "c", ex, ey, ez, yawOf(Math.cos(Math.toRadians(best[3])), Math.sin(Math.toRadians(best[3]))), -38f));
        }
      }
      System.out.println("NOCTIS CAVE " + dim + " " + target + " flooded sample positions skipped " + wetSkipped + " over " + Math.min(tried, 60) + " candidate cells");
      if (chosen.isEmpty()) System.out.println("NOCTIS CAVE " + dim + " " + target + " MISSING");
    }
    if (ent > 0) entrances(l, ox, oz, radius, ent, dim);
    int shf = Integer.parseInt(GenScan.env("NOCTIS_CAVE_SHAFTS", "0"));
    if (shf > 0) shafts(l, ox, oz, Integer.parseInt(GenScan.env("NOCTIS_PIECE_R", "20")), shf, dim);
    int pcs = Integer.parseInt(GenScan.env("NOCTIS_CAVE_PIECES", "0"));
    if (pcs > 0) pieces(l, ox, oz, Integer.parseInt(GenScan.env("NOCTIS_PIECE_R", "20")), pcs, dim);
    if (STATS) VIEWS.clear();
  }


  /**
   * The numbers behind a cave spot, over a 41 x 41 block window from 6 under to 20 over the spot: dry air cells, the share of them whose block light is at least 1, 4 and 8,
   * the mean block light, water cells, decoration (non-solid, non-fluid blocks), light-emitting blocks, distinct blocks, and the number of times the biome changes along
   * four lines of 200 blocks at the height of the spot (per 100 blocks).
   */
  static void stats(ServerLevel l, String dim, String target, int i, int x0, int y0, int z0, ResourceKey<net.minecraft.world.level.biome.Biome> key,
      net.minecraft.world.level.biome.BiomeSource source, net.minecraft.world.level.biome.Climate.Sampler sampler) {
    var mp = new BlockPos.MutableBlockPos();
    int air = 0, l1 = 0, l4 = 0, l8 = 0, water = 0, decor = 0, emit = 0, own = 0;
    long sum = 0;
    Set<String> kinds = new HashSet<>();
    Map<String, Integer> waterKinds = new TreeMap<>();
    Map<String, Integer> exposed = new TreeMap<>();
    for (int cx = (x0 - 20) >> 4; cx <= (x0 + 20) >> 4; cx++) for (int cz = (z0 - 20) >> 4; cz <= (z0 + 20) >> 4; cz++) l.getChunk(cx, cz);
    for (int x = x0 - 20; x <= x0 + 20; x++)
      for (int z = z0 - 20; z <= z0 + 20; z++)
        for (int y = y0 - 6; y <= y0 + 20; y++) {
          mp.set(x, y, z);
          var st = l.getBlockState(mp);
          if (!st.getFluidState().isEmpty()) {
            water++;
            String kind = (st.getBlock() instanceof net.minecraft.world.level.block.LiquidBlock ? "liquid:" : "waterlogged:") + net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(st.getBlock()).getPath()
                + "@y" + (y / 8 * 8);
            waterKinds.merge(kind, 1, Integer::sum);
            continue;
          }
          if (st.isAir()) {
            // only count air that belongs to the cave: it has rock within 6 cells over it
            boolean roofed = false;
            for (int u = 1; u <= 6 && !roofed; u++) roofed = !air(l, mp, x, y + u, z);
            if (!roofed) continue;
            if (!l.getBiome(mp).is(key)) continue;
            air++;
            int b = l.getBrightness(LightLayer.BLOCK, mp);
            sum += b;
            if (b >= 1) l1++;
            if (b >= 4) l4++;
            if (b >= 8) l8++;
            continue;
          }
          boolean open = false;
          for (Direction dd : Direction.values()) if (l.getBlockState(mp.relative(dd)).isAir()) {
            open = true;
            break;
          }
          if (open) exposed.merge(net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(st.getBlock()).getPath(), 1, Integer::sum);
          if (st.getLightEmission() > 0) {
            for (Direction dd : Direction.values()) if (l.getBlockState(mp.relative(dd)).isAir()) {
              emit++;
              break;
            }
          }
          if (st.getCollisionShape(l, mp).isEmpty()) decor++;
          if (st.getCollisionShape(l, mp).isEmpty() || st.getLightEmission() > 0) kinds.add(net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(st.getBlock()).getPath());
        }
    var topE = new ArrayList<>(exposed.entrySet());
    topE.sort((a, b) -> b.getValue() - a.getValue());
    System.out.println("NOCTIS CAVESTAT exposed " + target + " #" + i + " " + topE.subList(0, Math.min(18, topE.size())));
    if (!waterKinds.isEmpty()) System.out.println("NOCTIS CAVESTAT water " + target + " #" + i + " " + waterKinds);
    int flips = 0, samples = 0;
    int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
    for (int[] d : dirs) {
      String prev = null;
      for (int k = 0; k <= 50; k++) {
        String b = source.getNoiseBiome(QuartPos.fromBlock(x0 + d[0] * k * 4), QuartPos.fromBlock(y0), QuartPos.fromBlock(z0 + d[1] * k * 4), sampler).unwrapKey().map(q -> q.identifier().getPath()).orElse("?");
        if (prev != null && !prev.equals(b)) flips++;
        samples++;
        prev = b;
      }
    }
    System.out.printf(Locale.ROOT, "NOCTIS CAVESTAT %s %s #%d at %d %d %d lake=%s air=%d light>=1 %.0f%% >=4 %.0f%% >=8 %.0f%% mean=%.1f water=%d decor=%d emitters=%d kinds=%d biomeChanges/100blocks=%.1f%n",
        dim, target, i, x0, y0, z0, l.getHeight(Heightmap.Types.WORLD_SURFACE, x0, z0) != l.getHeight(Heightmap.Types.OCEAN_FLOOR, x0, z0) ? "yes" : "no", air, air == 0 ? 0 : 100.0 * l1 / air, air == 0 ? 0 : 100.0 * l4 / air, air == 0 ? 0 : 100.0 * l8 / air, air == 0 ? 0 : (double) sum / air, water,
        decor, emit, kinds.size(), flips * 100.0 / 800.0);
  }

  /** Moon shafts: a column whose surface (leaves ignored) lies far under the ground six blocks away on all four sides is a bore; photographed from outside and from the cave below. */
  static final boolean SHAFT_ANY = "1".equals(System.getenv("NOCTIS_SHAFT_ANY"));

  static void shafts(ServerLevel l, int ox, int oz, int rc, int want, String dim) {
    var mp = new BlockPos.MutableBlockPos();
    List<int[]> found = new ArrayList<>();
    int[][] d4 = {{10, 0}, {-10, 0}, {0, 10}, {0, -10}};
    for (int r = 0; r <= rc && found.size() < want; r++)
      for (int cx = -r; cx <= r && found.size() < want; cx++)
        for (int cz = -r; cz <= r && found.size() < want; cz++) {
          if (Math.max(Math.abs(cx), Math.abs(cz)) != r) continue;
          int bx = ((ox >> 4) + cx) * 16, bz = ((oz >> 4) + cz) * 16;
          l.getChunk(bx >> 4, bz >> 4);
          for (int x = bx + 3; x < bx + 14 && found.size() < want; x += 2)
            for (int z = bz + 3; z < bz + 14 && found.size() < want; z += 2) {
              int h = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
              boolean deep = true;
              for (int[] d : d4) if (l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x + d[0], z + d[1]) < h + 12) deep = false;
              if (!deep) continue;
              String bb = l.getBiome(mp.set(x, h - 2, z)).unwrapKey().map(q -> q.identifier().getPath()).orElse("?");
              if (!SHAFT_ANY && !(bb.equals("silverroot_hollows") || bb.equals("moonshaft_caverns") || bb.equals("mirror_grotto") || bb.equals("mist_halls") || bb.equals("bone_warrens") || bb.equals("gloam_caverns"))) continue;   // a bore that ends in a cave biome, not a natural sink of the forest
              boolean near = false;
              for (int[] f : found) if (Math.hypot(f[0] - x, f[2] - z) < 80) near = true;
              if (!near) found.add(new int[] {x, h, z});
            }
        }
    int i = 0;
    for (int[] f : found) {
      i++;
      int top = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, f[0] + 10, f[2]);
      System.out.println("NOCTIS CAVE " + dim + " shaft #" + i + " bottom y " + f[1] + " rim y " + top + " at " + f[0] + " " + f[2]
          + " biome " + l.getBiome(mp.set(f[0], f[1] - 2, f[2])).unwrapKey().map(q -> q.identifier().getPath()).orElse("?"));
      int roof = l.getHeight(Heightmap.Types.WORLD_SURFACE, f[0] + 17, f[2]);                                              // over the canopy, never inside it
      VIEWS.add(new View(dim + "_shaft_" + i + "a", f[0] + .5 + 17, Math.max(top + 8.0, roof + 4.0), f[2] + .5, yawOf(-1, 0), 22f));
      // straight down from over the canopy: the opening in it and the disc of light on the floor
      VIEWS.add(new View(dim + "_shaft_" + i + "d", f[0] + .5, Math.max(roof, top) + 12.0, f[2] + .5, yawOf(1, 0), 89f));
      VIEWS.add(new View(dim + "_shaft_" + i + "b", f[0] + .5, top + 1.5, f[2] + .5, yawOf(1, 0), 60f));
      VIEWS.add(new View(dim + "_shaft_" + i + "c", f[0] + .5, f[1] + 1.0, f[2] + .5, yawOf(1, 0), -75f));
    }
    if (found.isEmpty()) System.out.println("NOCTIS CAVE " + dim + " shaft MISSING");
  }

  /** Set pieces of the caves: finds their lecterns (the book names the piece) in the chunks round the origin and photographs each from the open side. */
  static void pieces(ServerLevel l, int ox, int oz, int rc, int per, String dim) {
    Map<String, Integer> got = new TreeMap<>();
    Map<String, Integer> total = new TreeMap<>();
    var mp = new BlockPos.MutableBlockPos();
    for (int r = 0; r <= rc; r++)
      for (int cx = -r; cx <= r; cx++)
        for (int cz = -r; cz <= r; cz++) {
          if (Math.max(Math.abs(cx), Math.abs(cz)) != r) continue;
          var ch = l.getChunk((ox >> 4) + cx, (oz >> 4) + cz);
          for (var be : ch.getBlockEntities().values()) {
            if (!(be instanceof net.minecraft.world.level.block.entity.LecternBlockEntity lb) || !lb.hasBook()) continue;
            var content = lb.getBook().get(net.minecraft.core.component.DataComponents.WRITTEN_BOOK_CONTENT);
            if (content == null) continue;
            String title = content.title().raw();
            String id = switch (title) {
              case "The Warren Tally" -> "wolf_warren";
              case "A Pilgrim's Note" -> "spirit_spring";
              case "The Oath of the Hollow" -> "stone_hollow";
              case "A Hunter's Journal" -> "hunter_camp";
              case "The Moon Rite" -> "moon_shrine";
              case "The Foreman's Ledger" -> "hunter_mine";
              case "The Hollow Keeper" -> "spirit_hollow";
              default -> null;
            };
            if (id == null) continue;
            total.merge(id, 1, Integer::sum);
            if (got.getOrDefault(id, 0) >= per) continue;
            BlockPos lp = be.getBlockPos();
            int bd = -1, bn = -1;
            int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
            for (int d = 0; d < 4; d++) {
              int n = 0;
              while (n < 9 && air(l, mp, lp.getX() + dirs[d][0] * (n + 1), lp.getY() + 2, lp.getZ() + dirs[d][1] * (n + 1))) n++;
              if (n > bn) {
                bn = n;
                bd = d;
              }
            }
            int k = got.merge(id, 1, Integer::sum);
            double cxp = lp.getX() + .5 + dirs[bd][0] * Math.max(3, bn), czp = lp.getZ() + .5 + dirs[bd][1] * Math.max(3, bn);
            double cy = lp.getY() + 2.6;
            System.out.println("NOCTIS CAVE " + dim + " piece " + id + " #" + k + " lectern at " + lp.getX() + " " + lp.getY() + " " + lp.getZ() + " biome "
                + l.getBiome(lp).unwrapKey().map(q -> q.identifier().getPath()).orElse("?") + " view run " + bn);
            VIEWS.add(new View(dim + "_piece_" + id + "_" + k + "a", cxp, cy, czp, yawOf(-dirs[bd][0], -dirs[bd][1]), 22f));
            VIEWS.add(new View(dim + "_piece_" + id + "_" + k + "b", lp.getX() + .5 + dirs[bd][0] * 1.5, lp.getY() + 1.4, lp.getZ() + .5 + dirs[bd][1] * 1.5, yawOf(-dirs[bd][0], -dirs[bd][1]), 4f));
          }
        }
    System.out.println("NOCTIS CAVE " + dim + " pieces found " + total + " photographed " + got);
  }

  /** Cave mouths: a roofed air cell whose floor-level run of air (up to 7 cells) reaches a column that is open sky at that height. */
  static void entrances(ServerLevel l, int ox, int oz, int radius, int want, String dim) {
    var mp = new BlockPos.MutableBlockPos();
    List<int[]> found = new ArrayList<>();
    int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
    for (int r = 0; r <= radius / 16 && found.size() < want; r += 1) {
      for (int cx = -r; cx <= r && found.size() < want; cx++)
        for (int cz = -r; cz <= r && found.size() < want; cz++) {
          if (Math.max(Math.abs(cx), Math.abs(cz)) != r) continue;
          int bx = ox + cx * 16, bz = oz + cz * 16;
          l.getChunk(bx >> 4, bz >> 4);
          int[] bestHit = null;
          int bestW = 0;
          for (int x = bx + 2; x < bx + 14; x += 2)
            for (int z = bz + 2; z < bz + 14; z += 2) {
              int h = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
              if (h < 66) continue;
              for (int y = h - 12; y <= h - 3; y += 3) {
                if (!air(l, mp, x, y, z) || !air(l, mp, x, y + 1, z) || !air(l, mp, x, y + 2, z)) continue;
                var bl = l.getBlockState(mp.set(x, y - 1, z));
                if (bl.isAir() || !bl.getFluidState().isEmpty()) continue;
                for (int[] d : dirs) {
                  int n = 0;
                  while (n < 8 && air(l, mp, x + d[0] * (n + 1), y, z + d[1] * (n + 1)) && air(l, mp, x + d[0] * (n + 1), y + 1, z + d[1] * (n + 1))) n++;
                  if (n < 3 || n > 7) continue;
                  int ex = x + d[0] * (n + 1), ez = z + d[1] * (n + 1);
                  if (l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, ex, ez) > y + 2) continue;   // not open to the sky there
                  // a mouth wide enough to read: both columns beside the run are air too
                  if (!air(l, mp, x + d[1] * 2, y + 1, z + d[0] * 2) && !air(l, mp, x - d[1] * 2, y + 1, z - d[0] * 2)) continue;
                  int w = n + (air(l, mp, x, y + 3, z) ? 2 : 0) + (air(l, mp, x, y + 4, z) ? 2 : 0);
                  if (w > bestW) {
                    bestW = w;
                    bestHit = new int[] {x, y, z, d[0], d[1], n};
                  }
                }
              }
            }
          if (bestHit != null) {
            boolean near = false;
            for (int[] f : found) if (Math.hypot(f[0] - bestHit[0], f[2] - bestHit[2]) < 120) near = true;
            if (!near) found.add(bestHit);
          }
        }
    }
    int i = 0;
    for (int[] f : found) {
      i++;
      int x = f[0], y = f[1], z = f[2], dx = f[3], dz = f[4], n = f[5];
      double ox2 = x + dx * (n + 11) + .5, oz2 = z + dz * (n + 11) + .5;
      int gy = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, (int) ox2, (int) oz2);
      System.out.println("NOCTIS CAVE " + dim + " entrance #" + i + " at " + x + " " + y + " " + z + " dir " + dx + "," + dz + " outer ground " + gy);
      int roof = l.getHeight(Heightmap.Types.WORLD_SURFACE, (int) ox2, (int) oz2);
      VIEWS.add(new View(dim + "_entrance_" + i + "a", ox2, Math.max(gy, roof) + 4.0, oz2, yawOf(-dx, -dz), 14f));
      VIEWS.add(new View(dim + "_entrance_" + i + "b", x + dx * (n + 3) + .5, y + .01, z + dz * (n + 3) + .5, yawOf(-dx, -dz), 2f));
    }
    if (found.isEmpty()) System.out.println("NOCTIS CAVE " + dim + " entrance MISSING");
  }
}
