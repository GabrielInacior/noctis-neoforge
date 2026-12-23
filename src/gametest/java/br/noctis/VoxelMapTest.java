package br.noctis;

import static br.noctis.AtlasTest.check;

import java.io.IOException;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.level.block.Blocks;

/** The 3D map's pure parts (docs/MAP3D.md): the chunk summary (walls, towers, bridges kept, caves hidden), the mesh, the store, and a real server chunk. */
final class VoxelMapTest {
  private VoxelMapTest() {}

  private static final int STONE = 0x808080, GRASS = 0x40a040, WOOD = 0x805020, SNOW = 0xffffff, GOLD = 0xffd000;

  /** A chunk made in an array: y from 0 to 63. */
  private static final class Fake implements VoxelChunk.Source {
    final int[][][] c = new int[16][64][16];

    void fill(int x0, int y0, int z0, int x1, int y1, int z1, int rgb) {
      for (int x = x0; x <= x1; x++) for (int y = y0; y <= y1; y++) for (int z = z0; z <= z1; z++) c[x][y][z] = rgb == 0 ? 0 : VoxelChunk.SOLID | rgb;
    }

    @Override
    public int top(int x, int z) {
      for (int y = 63; y >= 0; y--) if (c[x][y][z] != 0) return y;
      return Integer.MIN_VALUE;
    }

    @Override
    public int ground(int x, int z) {
      return top(x, z);
    }

    @Override
    public int cell(int x, int y, int z) {
      return c[x][y][z];
    }
  }

  private static List<int[]> column(byte[] b, int x, int z) {
    var out = new ArrayList<int[]>();
    VoxelChunk.read(b, (cx, cz, y0, y1, rgb, g) -> {
      if (cx == x && cz == z) out.add(new int[] {y0, y1, rgb, g ? 1 : 0});
    });
    return out;
  }

  private static boolean solidAt(byte[] b, int x, int y, int z) {
    for (var r : column(b, x, z)) if (y >= r[0] && y < r[1] || r[3] == 1 && y < r[0]) return true;
    return false;
  }

  private static int colourAt(byte[] b, int x, int y, int z) {
    for (var r : column(b, x, z)) if (y >= r[0] && y < r[1]) return r[2];
    return -1;
  }

  static void run(GameTestHelper test) {
    shapes();
    meshes();
    fuzz();
    arena();
    try {
      store();
    } catch (IOException e) {
      check(false, "The voxel store test hit " + e);
    }
    real(test);
  }

  static void shapes() {
    var f = new Fake();
    f.fill(0, 0, 0, 15, 20, 15, STONE);
    f.fill(0, 21, 0, 15, 21, 15, GRASS);
    f.fill(2, 22, 2, 2, 40, 2, WOOD); // a tower one block wide
    f.fill(6, 30, 0, 8, 30, 15, WOOD); // a bridge
    f.fill(4, 8, 4, 11, 12, 11, 0); // a cave nobody can see into
    f.fill(12, 22, 12, 15, 25, 15, STONE); // a house with a door
    f.fill(13, 22, 13, 14, 24, 14, 0);
    f.fill(13, 22, 12, 13, 23, 12, 0);
    var b = VoxelChunk.summarise(f, 0, false, false);
    check(b != null, "A chunk with ground has a summary");
    check(VoxelChunk.floor(b) == 21 - VoxelChunk.FLOOR_MARGIN, "The floor sits a margin under the lowest ground: " + VoxelChunk.floor(b));
    check(solidAt(b, 2, 40, 2) && !solidAt(b, 3, 22, 2) && !solidAt(b, 2, 41, 2), "A tower one block wide stays one block wide");
    check(colourAt(b, 2, 40, 2) == VoxelChunk.rgb888(VoxelChunk.rgb565(WOOD)), "The tower keeps its colour");
    check(colourAt(b, 1, 21, 1) == VoxelChunk.rgb888(VoxelChunk.rgb565(GRASS)), "The ground keeps the colour of its surface");
    check(solidAt(b, 7, 30, 7) && !solidAt(b, 7, 25, 7) && solidAt(b, 7, 21, 7), "A bridge stays a deck with air under it");
    check(!solidAt(b, 13, 22, 13) && !solidAt(b, 13, 22, 12), "A room open by a door is kept as far as one can see into it");
    check(solidAt(b, 2, 0, 2) && column(b, 2, 2).getFirst()[3] == 1, "The land continues below the floor");
    var cave = new Fake();
    cave.fill(0, 0, 0, 15, 30, 15, STONE);
    cave.fill(4, 25, 4, 11, 27, 11, 0); // a cave under three blocks of rock
    var c = VoxelChunk.summarise(cave, 0, false, false);
    check(solidAt(c, 7, 26, 7), "A closed cave is filled in, so the map does not reveal it");
    check(column(c, 7, 7).size() == 1, "A plain column is one run");
    var shaft = new Fake();
    shaft.fill(0, 0, 0, 15, 30, 15, STONE);
    shaft.fill(8, 25, 8, 8, 30, 8, 0); // a shaft open to the sky
    shaft.fill(9, 25, 8, 15, 26, 8, 0); // with a long tunnel
    var s = VoxelChunk.summarise(shaft, 0, false, false);
    check(!solidAt(s, 8, 26, 8) && !solidAt(s, 9, 25, 8) && solidAt(s, 15, 25, 8), "A cave mouth is seen a few blocks in and no further");
    var snow = new Fake();
    snow.fill(0, 0, 0, 15, 10, 15, GRASS);
    snow.c[3][11][3] = VoxelChunk.PAINT | SNOW;
    check(colourAt(VoxelChunk.summarise(snow, 0, false, false), 3, 10, 3) == VoxelChunk.rgb888(VoxelChunk.rgb565(SNOW)), "A thin cover paints the block under it");
    var island = new Fake();
    island.fill(4, 30, 4, 8, 34, 8, STONE);
    var i = VoxelChunk.summarise(island, 0, false, true);
    check(!solidAt(i, 5, 29, 5) && solidAt(i, 5, 30, 5) && column(i, 0, 0).isEmpty(), "A floating island has a bottom");
    check(VoxelChunk.summarise(new Fake(), 0, false, false) == null, "An empty chunk has no summary");
    var wide = new Fake();
    wide.fill(0, 30, 0, 15, 34, 15, STONE); // an island wider than the reach of the flood
    var floating = VoxelChunk.summarise(wide, 0, false, true);
    for (int y = 0; y < 30; y++) check(!solidAt(floating, 8, y, 8), "Nothing is drawn under an island that floats, at " + y);
    check(solidAt(floating, 8, 30, 8) && column(floating, 8, 8).size() == 1, "and the island itself is one run");
  }

  private static byte[] flat(int height) {
    var f = new Fake();
    f.fill(0, 0, 0, 15, height, 15, GRASS);
    return VoxelChunk.summarise(f, 0, false, false);
  }

  static void meshes() {
    var plain = flat(20);
    VoxelMesh.Chunks all = (x, z) -> plain;
    var m = VoxelMesh.build(all, 0, 0, 0);
    check(m.quads() == 1 && m.first()[1] == 1, "A flat tile is one top quad, every side hidden by the neighbours: " + m.quads());
    check(m.data().length == VoxelMesh.QUAD_BYTES && VoxelMesh.expand(m).length == 4 * VoxelMesh.VERTEX_BYTES && m.maxY() == 21, "Its one packed quad, four vertices and height: " + m.maxY());
    VoxelMesh.Chunks alone = (x, z) -> x >= 0 && x < 4 && z >= 0 && z < 4 ? plain : null;
    var edge = VoxelMesh.build(alone, 0, 0, 0);
    check(edge.quads() == 5, "An explored square alone is a top and four cliff faces: " + edge.quads());
    check(VoxelMesh.build((x, z) -> null, 0, 0, 0).quads() == 0, "Nothing explored, nothing built");
    var f = new Fake();
    f.fill(0, 0, 0, 15, 10, 15, GRASS);
    f.fill(5, 11, 0, 5, 30, 15, WOOD); // a wall one block thick
    var wall = VoxelChunk.summarise(f, 0, false, false);
    for (int level = 0; level < VoxelMesh.LEVELS; level++) {
      var g = VoxelMesh.grid((x, z) -> wall, level, 0, 0);
      int y = (28 - g.lo) / g.step, x = VoxelMesh.PAD + 5 / g.step, z = VoxelMesh.PAD + 3;
      if (level < 3) check(g.at(x, y, z) != 0, "A wall one block thick survives at level " + level);
      var mesh = VoxelMesh.build((cx, cz) -> wall, level, 0, 0);
      check(mesh.quads() > 0 && mesh.quads() < 4000, "A walled tile merges into few quads at level " + level + ": " + mesh.quads());
    }
    var g = VoxelMesh.grid((x, z) -> plain, 2, -1, -1);
    check(g.at(VoxelMesh.PAD, (20 - g.lo) / 4, VoxelMesh.PAD) != 0, "Negative tiles read their own chunks");
  }

  /** Random chunks (terraces, pillars, overhangs, holes, near and far colours): the packed quads against the grid they were built from. */
  static void fuzz() {
    var random = new java.util.Random(20261222);
    int[] colors = {0x808080, 0x848484, 0x8a8a8a, 0x40a040, 0x44a044, 0x805020, 0xffffff, 0x2040c0, VoxelChunk.CANOPY | 0x205020};
    for (int round = 0; round < 2; round++) {
      var chunks = new java.util.HashMap<Long, byte[]>();
      for (int cx = -1; cx < 5; cx++)
        for (int cz = -1; cz < 5; cz++) {
          if (random.nextInt(8) == 0) continue;
          var f = new Fake();
          f.fill(0, 0, 0, 15, 4 + random.nextInt(3), 15, colors[random.nextInt(3)]);
          for (int k = 0; k < 30; k++) {
            int x = random.nextInt(16), y = random.nextInt(50), z = random.nextInt(16);
            f.fill(x, y, z, Math.min(15, x + random.nextInt(6)), Math.min(63, y + random.nextInt(12)), Math.min(15, z + random.nextInt(6)), random.nextInt(9) == 8 ? 0 : colors[random.nextInt(colors.length)]);
          }
          var b = VoxelChunk.summarise(f, 0, false, round % 2 == 1);
          if (b != null) chunks.put((long) cx << 32 | cz & 0xffffffffL, b);
        }
      VoxelMesh.Chunks source = (x, z) -> chunks.get((long) x << 32 | z & 0xffffffffL);
      for (int level = 0; level < 3; level++) {
        golden(source, level, VoxelMesh.tolerance(level));
        if (level == 0) golden(source, level, 24);
      }
    }
  }

  /** Every face of the grid next to air is covered by exactly one quad, nothing else is, and each corner has the colour and shade of its cell. */
  private static void golden(VoxelMesh.Chunks chunks, int level, int tolerance) {
    var g = VoxelMesh.grid(chunks, level, 0, 0);
    var m = VoxelMesh.build(chunks, level, 0, 0, tolerance);
    int step = 1 << level, pad = VoxelMesh.PAD, n = VoxelMesh.CELLS;
    var seen = new java.util.HashSet<Long>();
    var v = java.nio.ByteBuffer.wrap(VoxelMesh.expand(m)).order(java.nio.ByteOrder.nativeOrder());
    int[] light = {272, 222, 240, 184, 164};
    for (int q = 0; q < m.quads(); q++) {
      float[][] p = new float[4][3];
      int[] rgb = new int[4];
      int face = -1;
      for (int k = 0; k < 4; k++) {
        int o = (q * 4 + k) * VoxelMesh.VERTEX_BYTES;
        for (int a = 0; a < 3; a++) p[k][a] = v.getFloat(o + a * 4);
        rgb[k] = (v.get(o + 12) & 255) << 16 | (v.get(o + 13) & 255) << 8 | v.get(o + 14) & 255;
        face = ((v.get(o + 15) & 255) & 7) - 1;
      }
      check(q >= m.first()[face] && q < m.first()[face + 1], "A quad sits in the range of its face");
      int[] lo = new int[3], hi = new int[3];
      for (int a = 0; a < 3; a++) {
        lo[a] = Math.round(Math.min(Math.min(p[0][a], p[1][a]), Math.min(p[2][a], p[3][a])));
        hi[a] = Math.round(Math.max(Math.max(p[0][a], p[1][a]), Math.max(p[2][a], p[3][a])));
      }
      int x0 = lo[0] / step, x1 = hi[0] / step, y0 = (lo[1] - g.lo) / step, y1 = (hi[1] - g.lo) / step, z0 = lo[2] / step, z1 = hi[2] / step;
      // the cells behind the face
      if (face == VoxelMesh.TOP) y0 = y1 - 1;
      else if (face == VoxelMesh.WEST) x1 = x0 + 1;
      else if (face == VoxelMesh.EAST) x0 = x1 - 1;
      else if (face == VoxelMesh.NORTH) z1 = z0 + 1;
      else z0 = z1 - 1;
      if (face == VoxelMesh.TOP) y1 = y0 + 1;
      for (int x = x0; x < x1; x++)
        for (int y = y0; y < y1; y++)
          for (int z = z0; z < z1; z++) {
            int cell = g.at(x + pad, y, z + pad);
            int ox = face == VoxelMesh.WEST ? -1 : face == VoxelMesh.EAST ? 1 : 0, oz = face == VoxelMesh.NORTH ? -1 : face == VoxelMesh.SOUTH ? 1 : 0, oy = face == VoxelMesh.TOP ? 1 : 0;
            if (cell == 0 || g.at(x + pad + ox, y + oy, z + pad + oz) != 0) check(false, "A face of the mesh is not a face of the land, level " + level);
            if (!seen.add((long) face << 48 | (long) x << 32 | (long) y << 16 | z)) check(false, "A face twice, level " + level);
            if (((v.get(q * 4 * VoxelMesh.VERTEX_BYTES + 15) & 255) > 8) != ((cell & VoxelChunk.CANOPY) != 0)) check(false, "A leaf face does not say it is one");
            int base = VoxelChunk.rgb888(VoxelChunk.rgb565(cell & VoxelChunk.RGB));
            for (int k = 0; k < 4; k++) {
              int shade = 0, l = light[face];
              if (face == VoxelMesh.TOP) {
                int dx = p[k][0] == lo[0] ? -1 : 1, dz = p[k][2] == lo[2] ? -1 : 1;
                if (level == 0) {
                  boolean a = g.at(x + pad + dx, y + 1, z + pad) != 0, b = g.at(x + pad, y + 1, z + pad + dz) != 0;
                  shade = a && b ? 3 : (a ? 1 : 0) + (b ? 1 : 0) + (g.at(x + pad + dx, y + 1, z + pad + dz) != 0 ? 1 : 0);
                }
                if (level < 2) for (int d = 1; d <= pad && y + d < g.h; d++) if (g.at(x + pad - d, y + d, z + pad - d) != 0) {
                  l = 212;
                  break;
                }
              } else if (p[k][1] == lo[1]) {
                int bottom = (lo[1] - g.lo) / step;
                shade = bottom > 0 && g.at(x + pad + ox, bottom - 1, z + pad + oz) != 0 ? 2 : 0;
              }
              if ((cell & VoxelChunk.CANOPY) != 0) l = l * new int[] {256, 206, 160, 292}[VoxelMesh.relief(g, x + pad, y, z + pad)] >> 8;
              int want = MapSample.lit(base, l * (256 - shade * 26) >> 8);
              // a merged quad takes the colour of its first cell, within the tolerance before the light (which brightens a top by 272/256)
              int slack = tolerance == 0 ? 0 : tolerance * 3 / 2;
              // the message is built only on failure: there are millions of corners
              if (Math.abs((rgb[k] >> 16 & 255) - (want >> 16 & 255)) > slack || Math.abs((rgb[k] >> 8 & 255) - (want >> 8 & 255)) > slack || Math.abs((rgb[k] & 255) - (want & 255)) > slack)
                check(false, "Corner colour " + Integer.toHexString(rgb[k]) + " against " + Integer.toHexString(want) + " face " + face + " level " + level);
            }
          }
    }
    int exposed = 0;
    for (int y = 0; y < g.h; y++)
      for (int z = 0; z < n; z++)
        for (int x = 0; x < n; x++) {
          if (g.at(x + pad, y, z + pad) == 0) continue;
          if (g.at(x + pad, y + 1, z + pad) == 0) exposed++;
          if (g.at(x + pad - 1, y, z + pad) == 0) exposed++;
          if (g.at(x + pad + 1, y, z + pad) == 0) exposed++;
          if (g.at(x + pad, y, z + pad - 1) == 0) exposed++;
          if (g.at(x + pad, y, z + pad + 1) == 0) exposed++;
        }
    check(exposed == seen.size(), "Every face of the land is in the mesh: " + seen.size() + " of " + exposed + " at level " + level);
  }

  /** The allocator of the shared buffer against a plain array of who owns each unit. */
  static void arena() {
    var random = new java.util.Random(7);
    var arena = new VoxelArena(64);
    var owner = new boolean[1024];
    var live = new ArrayList<int[]>();
    for (int i = 0; i < 4000; i++) {
      if (live.isEmpty() || random.nextInt(5) < 3) {
        int n = 1 + random.nextInt(40), at = arena.alloc(n);
        boolean room = false;
        for (int u = 0, run = 0; u < arena.capacity(); u++) if ((run = owner[u] ? 0 : run + 1) >= n) room = true;
        check(room == at >= 0, "A free run is found when there is one");
        if (at < 0) {
          arena.grow(Math.min(1024, arena.capacity() * 2));
          continue;
        }
        for (int u = at; u < at + n; u++) {
          check(!owner[u] && u < arena.capacity(), "Two tiles never share a place");
          owner[u] = true;
        }
        live.add(new int[] {at, n});
      } else {
        var t = live.remove(random.nextInt(live.size()));
        arena.free(t[0], t[1]);
        java.util.Arrays.fill(owner, t[0], t[0] + t[1], false);
      }
    }
    for (var t : live) arena.free(t[0], t[1]);
    check(arena.used() == 0 && arena.alloc(arena.capacity()) == 0, "Everything given back is one hole again");
    boolean refused = false;
    arena.free(0, arena.capacity());
    try {
      arena.free(0, 1);
    } catch (IllegalStateException e) {
      refused = true;
    }
    check(refused, "A place freed twice is refused");
  }

  static void store() throws IOException {
    var dir = Files.createTempDirectory("noctis-voxel");
    try {
      var s = new VoxelStore(dir, 1 << 24, 1 << 24);
      var a = flat(20);
      s.region(0, 0);
      s.drain();
      check(s.put(0, 0, a) && !s.put(0, 0, a.clone()), "A chunk that did not change is not a change");
      long r1 = s.revision(0, 0, 4);
      check(r1 > 0 && s.revision(4, 0, 4) == 0, "The revision of a tile covers its chunks");
      check(s.put(1, 0, flat(30)) && s.revision(0, 0, 4) > r1, "A new chunk raises the revision");
      check(s.top(0, 0) == 21 && s.top(17, 3) == 31 && s.top(100, 100) == Integer.MIN_VALUE, "Column tops");
      s.close();
      var t = new VoxelStore(dir, 1 << 24, 1 << 24);
      t.region(0, 0);
      t.drain();
      check(java.util.Arrays.equals(t.chunk(0, 0), a) && t.chunkCount() == 2 && t.top(17, 3) == 31, "The summaries come back from disk: " + t.chunkCount());
      check(t.diskBytes() > 0 && t.diskBytes() < a.length * 2, "Deflated on disk: " + t.diskBytes() + " for " + a.length + " a chunk");
      t.close();
      check(VoxelStore.decode(new byte[] {1, 2, 3}, 0, 0) == null, "A damaged file reads as nothing");
      var bytes = Files.readAllBytes(dir.resolve("r.0.0.nvox"));
      check(VoxelStore.decode(bytes, 1, 0) == null && VoxelStore.decode(java.util.Arrays.copyOf(bytes, bytes.length / 2), 0, 0) == null, "Another position or a cut file is refused");
    } finally {
      try (var walk = Files.walk(dir)) {
        walk.sorted(java.util.Comparator.reverseOrder()).forEach(p -> p.toFile().delete());
      }
    }
  }

  static void real(GameTestHelper test) {
    var level = test.getLevel();
    var origin = test.absolutePos(new BlockPos(1, 2, 1));
    var chunk = level.getChunkAt(origin);
    var base = new BlockPos(chunk.getPos().getMinBlockX() + 9, origin.getY(), chunk.getPos().getMinBlockZ() + 9);
    var before = new java.util.HashMap<BlockPos, net.minecraft.world.level.block.state.BlockState>();
    for (int y = 0; y <= 8; y++) before.put(base.above(y), level.getBlockState(base.above(y)));
    try {
      for (var p : before.keySet()) level.setBlock(p, Blocks.GOLD_BLOCK.defaultBlockState(), 2);
      var snap = VoxelCapture.snapshot(chunk, base.getY());
      check(snap != null, "A server chunk can be snapshotted");
      var data = snap.summarise(VoxelCapture.MAP_COLORS);
      check(data != null, "and summarised");
      int gold = VoxelChunk.rgb888(VoxelChunk.rgb565(net.minecraft.world.level.material.MapColor.GOLD.col));
      check(colourAt(data, 9, base.getY() + 8, 9) == gold && solidAt(data, 9, base.getY(), 9) && !solidAt(data, 9, base.getY() + 9, 9), "A pillar the player builds is on the map as it stands: " + colourAt(data, 9, base.getY() + 8, 9));
      level.setBlock(base.above(8), Blocks.AIR.defaultBlockState(), 2);
      var after = VoxelCapture.snapshot(chunk, base.getY()).summarise(VoxelCapture.MAP_COLORS);
      check(!java.util.Arrays.equals(data, after) && !solidAt(after, 9, base.getY() + 8, 9), "Breaking a block changes the summary");
    } finally {
      for (var e : before.entrySet()) level.setBlock(e.getKey(), e.getValue(), 2);
    }
  }
}
