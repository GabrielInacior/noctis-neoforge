package br.noctis;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;

/**
 * Preview scene {@code genscan} (never shipped): measures what natural generation really did.
 *
 * <p>Environment: NOCTIS_DIM (overworld|gehena|limiar), NOCTIS_SCAN_R (chunks from the origin, default 150), NOCTIS_FLOAT (comma list of
 * structure ids whose surroundings are fully generated and tested for floating terrain, or "all"), NOCTIS_FLOAT_N (starts per id,
 * default 2), NOCTIS_SHOTS (1 to photograph each tested structure and its worst floating mass). Needs -PnoctisNatural -PnoctisNormal
 * and optionally -Dnoctis.seed through NOCTIS_SEED. Prints lines that start with "NOCTIS GENSCAN".
 */
final class GenScan {
  private GenScan() {}

  record Start(String id, ChunkPos cp, BoundingBox box, List<BoundingBox> pieces, int low, int high, int wet) {}

  record View(String name, double x, double y, double z, float yaw, float pitch) {}

  static volatile boolean done;
  static final List<View> VIEWS = Collections.synchronizedList(new ArrayList<>());
  static int t0 = -1;

  static String env(String k, String d) {
    String v = System.getenv(k);
    return v == null || v.isEmpty() ? d : v;
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (time == 20) {
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.SPECTATOR);
        try {
          scan(p);
        } catch (Throwable t) {
          t.printStackTrace();
        }
        done = true;
      });
    }
    if (done && t0 < 0) t0 = time;
    if (t0 >= 0) {
      int k = (time - t0) / 110, ph = (time - t0) % 110;
      if (k >= VIEWS.size()) {
        if (time - t0 > VIEWS.size() * 110 + 10) mc.stop();
        return;
      }
      var v = VIEWS.get(k);
      if (ph == 0)
        Showcase.run(mc, p -> {
          p.getAbilities().flying = true;
          p.onUpdateAbilities();
          p.teleportTo(p.level(), v.x(), v.y(), v.z(), Set.of(), v.yaw(), v.pitch(), true);
        });
      if (ph == 100) Showcase.shot(mc, "genscan_" + v.name());
    }
  }

  static View look(String name, double tx, double ty, double tz, double dist, double height, double bearingDeg) {
    double px = tx + Math.cos(Math.toRadians(bearingDeg)) * dist, pz = tz + Math.sin(Math.toRadians(bearingDeg)) * dist, py = ty + height;
    double dx = tx - px, dz = tz - pz, hd = Math.hypot(dx, dz);
    float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
    float pitch = (float) Math.toDegrees(Math.atan2(py - ty, Math.max(hd, 0.01)));
    return new View(name, px, py, pz, yaw, pitch);
  }

  static void scan(net.minecraft.server.level.ServerPlayer p) {
    var srv = p.level().getServer();
    String which = env("NOCTIS_DIM", "overworld");
    boolean gehena = which.equals("gehena");
    ServerLevel level = gehena ? srv.getLevel(Gehena.KEY) : which.equals("limiar") ? srv.getLevel(Noctis.REALM) : srv.getLevel(net.minecraft.world.level.Level.OVERWORLD);
    int R = Integer.parseInt(env("NOCTIS_SCAN_R", "150"));
    String dim = which.equals("limiar") ? "limiar" : gehena ? "gehena" : "overworld";
    var state = level.getChunkSource().getGeneratorState();
    var gen = level.getChunkSource().getGenerator();
    var rnd = level.getChunkSource().randomState();
    long seed = state.getLevelSeed();
    var reg = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    List<Start> starts = new ArrayList<>();
    Set<String> seen = new HashSet<>();
    long t = System.currentTimeMillis();
    for (var set : state.possibleStructureSets()) {
      var pl = set.value().placement();
      if (!(pl instanceof RandomSpreadStructurePlacement rs)) continue;
      int sp = rs.spacing(), n = R / sp + 1;
      for (int cx = -n; cx <= n; cx++)
        for (int cz = -n; cz <= n; cz++) {
          ChunkPos pc = rs.getPotentialStructureChunk(seed, cx * sp, cz * sp);
          if (Math.abs(pc.x()) > R || Math.abs(pc.z()) > R) continue;
          if (!pl.isStructureChunk(state, pc.x(), pc.z())) continue;
          var ch = level.getChunk(pc.x(), pc.z(), ChunkStatus.STRUCTURE_STARTS);
          for (var e : ch.getAllStarts().entrySet()) {
            var st = e.getValue();
            if (!st.isValid() || !st.getChunkPos().equals(pc)) continue;
            var key = reg.getKey(e.getKey());
            String id = key == null ? "?" : key.getPath();
            if (!seen.add(id + "@" + pc)) continue;
            List<BoundingBox> pieces = new ArrayList<>();
            for (StructurePiece sp2 : st.getPieces()) pieces.add(sp2.getBoundingBox());
            BoundingBox b = st.getBoundingBox();
            int lo = 0, hi = 0, wet = 0;
            int cnt = 0;
            starts.add(new Start(id, pc, b, pieces, lo, hi, 0));
          }
        }
    }
    System.out.println("NOCTIS GENSCAN " + dim + " starts=" + starts.size() + " in " + (System.currentTimeMillis() - t) + " ms, radius " + R + " chunks, seed " + seed);
    for (var s : starts)
      System.out.println("NOCTIS GENSCAN START " + s.id() + " chunk " + s.cp().x() + "," + s.cp().z() + " box " + s.box().minX() + "," + s.box().minY() + "," + s.box().minZ() + " to "
          + s.box().maxX() + "," + s.box().maxY() + "," + s.box().maxZ() + " size " + s.box().getXSpan() + "x" + s.box().getYSpan() + "x" + s.box().getZSpan()
          );
    int pieceOv = 0, boxOv = 0;
    List<String> gaps = new ArrayList<>();
    int nearest = Integer.MAX_VALUE;
    Map<String, Integer> pairs = new TreeMap<>();
    for (int i = 0; i < starts.size(); i++)
      for (int j = i + 1; j < starts.size(); j++) {
        var a = starts.get(i);
        var b = starts.get(j);
        int cheb = Math.max(Math.abs(a.cp().x() - b.cp().x()), Math.abs(a.cp().z() - b.cp().z()));
        nearest = Math.min(nearest, cheb);
        int gx = Math.max(Math.max(a.box().minX() - b.box().maxX(), b.box().minX() - a.box().maxX()), Math.max(a.box().minZ() - b.box().maxZ(), b.box().minZ() - a.box().maxZ()));
        if (gx < 96) gaps.add(String.format("%05d %s %s x %s %s", Math.max(gx, 0), gx < 0 ? "OVERLAP-XZ" : "gap", a.id() + a.cp(), b.id() + b.cp(), ""));
        boolean xz = a.box().minX() <= b.box().maxX() && a.box().maxX() >= b.box().minX() && a.box().minZ() <= b.box().maxZ() && a.box().maxZ() >= b.box().minZ();
        if (!xz) continue;
        boolean hit = false;
        for (var pa : a.pieces()) {
          for (var pb : b.pieces()) if (pa.intersects(pb)) { hit = true; break; }
          if (hit) break;
        }
        boolean y = a.box().minY() <= b.box().maxY() && a.box().maxY() >= b.box().minY();
        String pair = a.id().compareTo(b.id()) < 0 ? a.id() + " x " + b.id() : b.id() + " x " + a.id();
        if (hit) {
          pieceOv++;
          pairs.merge("PIECE " + pair, 1, Integer::sum);
          System.out.println("NOCTIS GENSCAN OVERLAP piece " + a.id() + " " + a.cp() + " with " + b.id() + " " + b.cp());
        } else if (y) {
          boxOv++;
          pairs.merge("BOX " + pair, 1, Integer::sum);
          System.out.println("NOCTIS GENSCAN OVERLAP box " + a.id() + " " + a.cp() + " with " + b.id() + " " + b.cp());
        }
      }
    System.out.println("NOCTIS GENSCAN SUMMARY " + dim + " starts=" + starts.size() + " piece_overlaps=" + pieceOv + " box_overlaps=" + boxOv + " nearest_chunks=" + nearest);
    Collections.sort(gaps);
    for (String g : gaps) System.out.println("NOCTIS GENSCAN GAP " + g);
    pairs.forEach((k, v) -> System.out.println("NOCTIS GENSCAN PAIR " + k + " x" + v));

    new java.util.TreeMap<>(Grounded.OUTCOME).forEach((k, v) -> System.out.println("NOCTIS GENSCAN GROUNDED " + k + " x" + v));
    synchronized (Grounded.REFUSED) { for (String r : Grounded.REFUSED) System.out.println("NOCTIS GENSCAN REFUSED " + r); }
    String want = env("NOCTIS_FLOAT", "");
    if (want.isEmpty()) return;
    int per = Integer.parseInt(env("NOCTIS_FLOAT_N", "2"));
    String shotMode = env("NOCTIS_SHOTS", "0");
    boolean shots = !shotMode.equals("0");
    Set<String> ids = new HashSet<>(Arrays.asList(want.split(",")));
    Map<String, Integer> taken = new HashMap<>();
    starts.sort(Comparator.comparingInt(s -> Math.abs(s.cp().x()) + Math.abs(s.cp().z())));
    int totalFloat = 0, tested = 0;
    for (var s : starts) {
      if (!want.equals("all") && !ids.contains(s.id())) continue;
      if (taken.merge(s.id(), 1, Integer::sum) > per) continue;
      tested++;
      var b = s.box();
      int m = 28;
      int x0 = b.minX() - m, x1 = b.maxX() + m, z0 = b.minZ() - m, z1 = b.maxZ() + m;
      for (int cx = x0 >> 4; cx <= x1 >> 4; cx++) for (int cz = z0 >> 4; cz <= z1 >> 4; cz++) level.getChunk(cx, cz, ChunkStatus.FULL);
      int y0 = Math.max(level.getMinY(), b.minY() - 48), y1 = Math.min(level.getMaxY(), Math.min(b.maxY() + 8, 220));
      int lo = Integer.MAX_VALUE, hi = Integer.MIN_VALUE, wet = 0, cnt = 0;
      for (int x = b.minX(); x <= b.maxX(); x += 12)
        for (int z = b.minZ(); z <= b.maxZ(); z += 12) {
          int h = gen.getBaseHeight(x, z, Heightmap.Types.OCEAN_FLOOR_WG, level, rnd);
          int w = gen.getBaseHeight(x, z, Heightmap.Types.WORLD_SURFACE_WG, level, rnd);
          lo = Math.min(lo, h);
          hi = Math.max(hi, h);
          cnt++;
          if (w > h) wet++;
        }
      var res = floating(level, x0, y0, z0, x1, y1, z1, s.pieces());
      totalFloat += res.total;
      System.out.println("NOCTIS GENSCAN FLOAT " + s.id() + " chunk " + s.cp().x() + "," + s.cp().z() + " components=" + res.count + " biggest=" + res.biggest + " total=" + res.total + " nearpieces=" + res.near
          + " ground=" + lo + ".." + hi + " relief=" + (hi - lo) + " wet%=" + (cnt == 0 ? 0 : wet * 100 / cnt) + (res.at == null ? "" : " at " + res.at.getX() + "," + res.at.getY() + "," + res.at.getZ()));
      if (shots && (shotMode.equals("1") || res.biggest >= 300)) {
        double cx = (b.minX() + b.maxX()) / 2.0, cz = (b.minZ() + b.maxZ()) / 2.0, cy = (b.minY() + Math.min(b.maxY(), b.minY() + 40)) / 2.0;
        double d = Math.max(b.getXSpan(), b.getZSpan()) * 0.75 + 30;
        String nm = s.id() + "_" + s.cp().x() + "_" + s.cp().z();
        VIEWS.add(look(nm + "_a", cx, cy, cz, d, d * 0.45, 225));
        VIEWS.add(look(nm + "_b", cx, cy, cz, d, d * 0.35, 45));
        if (res.at != null && res.biggest >= 150) VIEWS.add(look(nm + "_float", res.at.getX(), res.at.getY(), res.at.getZ(), 55, 12, 135));
      }
    }
    System.out.println("NOCTIS GENSCAN FLOATSUM tested=" + tested + " floating_blocks=" + totalFloat);
  }

  record Float(int count, int biggest, int total, BlockPos at, int near) {}

  static final IdentityHashMap<BlockState, Boolean> TERRAIN = new IdentityHashMap<>();

  static final boolean GENERIC = env("NOCTIS_TERRAIN", "natural").equals("solid");

  static boolean terrain(BlockState s) {
    return TERRAIN.computeIfAbsent(s, st -> GENERIC ? st.canOcclude() && !st.is(BlockTags.LEAVES) && !st.is(BlockTags.LOGS) && !st.is(BlockTags.PLANKS) && !st.liquid() : st.is(BlockTags.DIRT) || st.is(BlockTags.SAND) || st.is(BlockTags.BASE_STONE_OVERWORLD) || st.is(Blocks.GRAVEL) || st.is(Blocks.CLAY)
        || st.is(BlockTags.TERRACOTTA) || st.is(Blocks.SNOW_BLOCK) || st.is(Blocks.SANDSTONE) || st.is(Blocks.RED_SANDSTONE) || st.is(Blocks.PACKED_ICE));
  }

  /** Six-connected terrain components that touch neither the bottom nor a side of the box: terrain hanging in the air. */
  static Float floating(ServerLevel level, int x0, int y0, int z0, int x1, int y1, int z1, List<BoundingBox> pieces) {
    int W = x1 - x0 + 1, H = y1 - y0 + 1, D = z1 - z0 + 1;
    byte[] g = new byte[W * H * D];
    var mp = new BlockPos.MutableBlockPos();
    for (int x = 0; x < W; x++)
      for (int z = 0; z < D; z++)
        for (int y = 0; y < H; y++) if (terrain(level.getBlockState(mp.set(x0 + x, y0 + y, z0 + z)))) g[(x * D + z) * H + y] = 1;
    int[] q = new int[W * H * D];
    int head = 0, tail = 0;
    for (int x = 0; x < W; x++)
      for (int z = 0; z < D; z++)
        for (int y = 0; y < H; y++) {
          boolean edge = x == 0 || z == 0 || x == W - 1 || z == D - 1 || y == 0;
          int i = (x * D + z) * H + y;
          if (edge && g[i] == 1) {
            g[i] = 2;
            q[tail++] = i;
          }
        }
    int[] dx = {1, -1, 0, 0, 0, 0}, dz = {0, 0, 1, -1, 0, 0}, dy = {0, 0, 0, 0, 1, -1};
    while (head < tail) {
      int i = q[head++];
      int y = i % H, r = i / H, z = r % D, x = r / D;
      for (int k = 0; k < 6; k++) {
        int nx = x + dx[k], nz = z + dz[k], ny = y + dy[k];
        if (nx < 0 || nz < 0 || ny < 0 || nx >= W || nz >= D || ny >= H) continue;
        int j = (nx * D + nz) * H + ny;
        if (g[j] == 1) {
          g[j] = 2;
          q[tail++] = j;
        }
      }
    }
    int count = 0, biggest = 0, total = 0, nearTotal = 0;
    BlockPos at = null;
    for (int x = 0; x < W; x++)
      for (int z = 0; z < D; z++)
        for (int y = 0; y < H; y++) {
          int i = (x * D + z) * H + y;
          if (g[i] != 1) continue;
          int size = 0, near = 0;
          long sx = 0, sy = 0, sz = 0;
          head = 0;
          tail = 0;
          g[i] = 3;
          q[tail++] = i;
          while (head < tail) {
            int c = q[head++];
            size++;
            int cy = c % H, r = c / H, cz = r % D, cx = r / D;
            sx += cx;
            sy += cy;
            sz += cz;
            for (var pb : pieces) if (x0 + cx >= pb.minX() - 14 && x0 + cx <= pb.maxX() + 14 && y0 + cy >= pb.minY() - 14 && y0 + cy <= pb.maxY() + 14 && z0 + cz >= pb.minZ() - 14 && z0 + cz <= pb.maxZ() + 14) { near++; break; }
            for (int k = 0; k < 6; k++) {
              int nx = cx + dx[k], nz = cz + dz[k], ny = cy + dy[k];
              if (nx < 0 || nz < 0 || ny < 0 || nx >= W || nz >= D || ny >= H) continue;
              int j = (nx * D + nz) * H + ny;
              if (g[j] == 1) {
                g[j] = 3;
                q[tail++] = j;
              }
            }
          }
          if (size < 12) continue;
          count++;
          total += size;
          nearTotal += near;
          if (size > biggest) {
            biggest = size;
            at = new BlockPos(x0 + (int) (sx / size), y0 + (int) (sy / size), z0 + (int) (sz / size));
          }
        }
    return new Float(count, biggest, total, at, nearTotal);
  }
}
