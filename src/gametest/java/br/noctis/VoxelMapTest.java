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
    check(m.vb().length == 4 * VoxelMesh.VERTEX_BYTES && m.maxY() == 21, "Its vertices and height: " + m.maxY());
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
