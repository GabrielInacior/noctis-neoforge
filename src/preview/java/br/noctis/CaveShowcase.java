package br.noctis;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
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
      int tried = 0;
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
                int bd = 0;
                for (int d = 1; d < 8; d++) if (lens[d] > lens[bd]) bd = d;
                int sd = -1;
                for (int d = 0; d < 8; d++) {
                  int off = Math.min((d - bd + 8) % 8, (bd - d + 8) % 8);
                  if (off >= 2 && (sd < 0 || lens[d] > lens[sd])) sd = d;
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
          double ex = best[0], ey = best[1] + 0.01, ez = best[2];
          VIEWS.add(new View(dim + "_" + target + "_" + i + "a", ex, ey, ez, yawOf(Math.cos(Math.toRadians(best[3])), Math.sin(Math.toRadians(best[3]))), 5f));
          VIEWS.add(new View(dim + "_" + target + "_" + i + "b", ex, ey, ez, yawOf(Math.cos(Math.toRadians(best[4])), Math.sin(Math.toRadians(best[4]))), 3f));
          VIEWS.add(new View(dim + "_" + target + "_" + i + "c", ex, ey, ez, yawOf(Math.cos(Math.toRadians(best[3])), Math.sin(Math.toRadians(best[3]))), -38f));
        }
      }
      if (chosen.isEmpty()) System.out.println("NOCTIS CAVE " + dim + " " + target + " MISSING");
    }
    if (ent > 0) entrances(l, ox, oz, radius, ent, dim);
    int shf = Integer.parseInt(GenScan.env("NOCTIS_CAVE_SHAFTS", "0"));
    if (shf > 0) shafts(l, ox, oz, Integer.parseInt(GenScan.env("NOCTIS_PIECE_R", "20")), shf, dim);
    int pcs = Integer.parseInt(GenScan.env("NOCTIS_CAVE_PIECES", "0"));
    if (pcs > 0) pieces(l, ox, oz, Integer.parseInt(GenScan.env("NOCTIS_PIECE_R", "20")), pcs, dim);
  }

  /** Moon shafts: a column whose surface (leaves ignored) lies far under the ground six blocks away on all four sides is a bore; photographed from outside and from the cave below. */
  static void shafts(ServerLevel l, int ox, int oz, int rc, int want, String dim) {
    var mp = new BlockPos.MutableBlockPos();
    List<int[]> found = new ArrayList<>();
    int[][] d4 = {{6, 0}, {-6, 0}, {0, 6}, {0, -6}};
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
              boolean near = false;
              for (int[] f : found) if (Math.hypot(f[0] - x, f[2] - z) < 80) near = true;
              if (!near) found.add(new int[] {x, h, z});
            }
        }
    int i = 0;
    for (int[] f : found) {
      i++;
      int top = l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, f[0] + 6, f[2]);
      System.out.println("NOCTIS CAVE " + dim + " shaft #" + i + " bottom y " + f[1] + " rim y " + top + " at " + f[0] + " " + f[2]
          + " biome " + l.getBiome(mp.set(f[0], f[1] - 2, f[2])).unwrapKey().map(q -> q.identifier().getPath()).orElse("?"));
      VIEWS.add(new View(dim + "_shaft_" + i + "a", f[0] + .5 + 13, top + 7.0, f[2] + .5, yawOf(-1, 0), 22f));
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
      VIEWS.add(new View(dim + "_entrance_" + i + "a", ox2, Math.max(gy, y) + 2.0, oz2, yawOf(-dx, -dz), 8f));
      VIEWS.add(new View(dim + "_entrance_" + i + "b", x + dx * (n + 3) + .5, y + .01, z + dz * (n + 3) + .5, yawOf(-dx, -dz), 2f));
    }
    if (found.isEmpty()) System.out.println("NOCTIS CAVE " + dim + " entrance MISSING");
  }
}
