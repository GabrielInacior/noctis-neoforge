package br.noctis;

import static br.noctis.AtlasTest.check;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Random;
import java.util.function.IntBinaryOperator;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.material.MapColor;

/** The data side of the world map (docs/ATLAS.md section 4 and 6): sample packing, the chunk reader on a real chunk, the region file, the caps, the mesh builder, the flat map, and the benchmark of all of them. */
final class AtlasMapTest {
  private AtlasMapTest() {}

  static void run(GameTestHelper test) {
    samples();
    capture(test);
    try {
      format();
      store();
    } catch (IOException e) {
      check(false, "The map store test hit " + e);
    }
    mesh();
    flat();
    camera();
    try {
      bench();
    } catch (IOException e) {
      check(false, "The map benchmark hit " + e);
    }
  }

  // ------------------------------------------------------------------ camera

  static void camera() {
    var c = new MapCamera();
    c.width = 800;
    c.height = 600;
    c.x = 100;
    c.z = -50;
    c.ground = 64;
    c.yaw = 0;
    c.pitch = 50;
    c.dist = 300;
    c.touch();
    var out = new float[3];
    check(c.project(100, 64 * MapMesh.EXAGGERATION, -50, out) && Math.abs(out[0] - 400) < 1 && Math.abs(out[1] - 300) < 1, "The target of the camera is the centre of the picture: " + out[0] + "," + out[1]);
    check(c.project(100, 64 * MapMesh.EXAGGERATION, -150, out) && out[1] < 300 - 20, "North of the target is up on the screen: " + out[1]);
    check(c.project(200, 64 * MapMesh.EXAGGERATION, -50, out) && out[0] > 400 + 20, "East of the target is to the right at heading north: " + out[0]);
    IntBinaryOperator plain = (x, z) -> MapSample.pack(64, 1, false, 0, false);
    var hit = new double[3];
    check(c.pick(400, 300, plain, hit) && Math.abs(hit[0] - 100) < 2 && Math.abs(hit[2] + 50) < 2, "The ray through the centre meets the ground at the target: " + hit[0] + "," + hit[2]);
    check(c.pick(400, 100, plain, hit) && hit[2] < -50 - 20, "A click above the centre lands north of the target: " + hit[2]);
    // heading east: east is up
    c.yaw = 90;
    c.touch();
    check(c.project(200, 64 * MapMesh.EXAGGERATION, -50, out) && out[1] < 300 - 20, "At heading east, east is up: " + out[1]);
    // a click on a marker's projection comes back to the marker
    c.yaw = 37;
    c.pitch = 60;
    c.touch();
    c.project(180, 64 * MapMesh.EXAGGERATION, 30, out);
    check(c.pick(out[0], out[1], plain, hit) && Math.abs(hit[0] - 180) < 3 && Math.abs(hit[2] - 30) < 3, "Picking where a point projects returns the point: " + hit[0] + "," + hit[2]);
    // the top view
    c.pitch = 90;
    c.yaw = 0;
    c.touch();
    check(c.project(100 + 50, 64 * MapMesh.EXAGGERATION, -50, out) && out[0] > 400 + 10 && Math.abs(out[1] - 300) < 2, "Top down at heading north, east is right: " + out[0] + "," + out[1]);
    // the flat mode is a plain scale: twice the distance, half the size
    c.flat = true;
    c.dist = 300;
    c.touch();
    c.project(100 + 60, 0, -50, out);
    float a = out[0] - 400;
    c.dist = 600;
    c.touch();
    c.project(100 + 60, 0, -50, out);
    check(a > 10 && Math.abs((out[0] - 400) * 2 - a) < 1, "The flat map scales with the distance: " + a + " " + (out[0] - 400));
    // panning: drag the map right and the target moves west
    c.flat = false;
    c.yaw = 0;
    c.pitch = 60;
    c.x = 0;
    c.z = 0;
    c.dist = 300;
    c.touch();
    c.pan(50, 0);
    check(c.x < -5 && Math.abs(c.z) < 0.01, "Dragging the map right moves the view west: " + c.x);
    c.pan(0, 40);
    check(c.z < -5, "Dragging the map down moves the view north: " + c.z);
    c.dist = 1;
    c.pitch = 5;
    c.touch();
    c.update();
    check(c.dist >= MapCamera.MIN_DIST && c.pitch >= MapCamera.MIN_PITCH, "The camera keeps its limits");
  }

  // ------------------------------------------------------------------ samples

  static void samples() {
    int s = MapSample.pack(-64, 63, true, 255, true);
    check(MapSample.known(s) && MapSample.height(s) == -64 && MapSample.color(s) == 63 && MapSample.water(s) && MapSample.depth(s) == 255 && MapSample.canopy(s), "A sample keeps every field at its extreme");
    s = MapSample.pack(447, 0, false, 0, false);
    check(MapSample.height(s) == 447 && !MapSample.water(s) && MapSample.depth(s) == 0 && !MapSample.canopy(s), "The highest height fits: " + MapSample.height(s));
    check(MapSample.height(MapSample.pack(9000, 1, false, 0, false)) == 447 && MapSample.height(MapSample.pack(-9000, 1, false, 0, false)) == -64, "Heights clamp to the range");
    check(MapSample.quantise(-100) == -64 && MapSample.quantise(1000) == 447 && MapSample.quantise(70) == 70, "quantise");
    check(!MapSample.known(0), "Zero is unexplored");
    check(MapSample.PALETTE.length == 64 && (MapSample.PALETTE[7] >>> 24) == 0xff, "The palette is opaque");
    // the grading pulls toward sepia but keeps the colours apart
    boolean apart = MapSample.PALETTE[MapColor.GRASS.id] != MapSample.PALETTE[MapColor.WATER.id] && MapSample.PALETTE[MapColor.SNOW.id] != MapSample.PALETTE[MapColor.STONE.id];
    check(apart, "Grass, water, snow and stone stay apart after the grade");
    check(MapSample.waterColor(0) != MapSample.waterColor(40) && MapSample.waterColor(40) == MapSample.waterColor(400), "Water darkens with depth and stops at 40");
    check(MapSample.lit(0xff808080, 256) == 0xff808080 && (MapSample.lit(0xff808080, 128) & 255) == 64, "lit");
    check(MapSample.mix(0xff000000, 0xffffffff, 50) == 0xff7f7f7f, "mix");
  }

  // ------------------------------------------------------------------ the chunk reader on a real chunk

  static void capture(GameTestHelper test) {
    var level = test.getLevel();
    var origin = test.absolutePos(new BlockPos(1, 2, 1));
    var chunk = level.getChunkAt(origin);
    int bx = chunk.getPos().getMinBlockX(), bz = chunk.getPos().getMinBlockZ();
    int y0 = origin.getY();
    // sample (2,3): a lake over sand, five deep; sample (5,1): grass under oak leaves; sample (7,7): a gold block
    var saved = new java.util.ArrayList<BlockPos>();
    int[][] cols = {{2, 3}, {5, 1}, {7, 7}};
    for (var c : cols) for (int y = y0 - 1; y <= y0 + 10; y++) saved.add(new BlockPos(bx + c[0] * 2, y, bz + c[1] * 2));
    var before = new java.util.HashMap<BlockPos, net.minecraft.world.level.block.state.BlockState>();
    for (var p : saved) before.put(p, level.getBlockState(p));
    try {
      for (var p : saved) level.setBlock(p, Blocks.AIR.defaultBlockState(), 2);
      var lake = new BlockPos(bx + 4, y0, bz + 6);
      level.setBlock(lake, Blocks.SAND.defaultBlockState(), 2);
      for (int y = 1; y <= 5; y++) level.setBlock(lake.above(y), Blocks.WATER.defaultBlockState(), 2);
      var wood = new BlockPos(bx + 10, y0, bz + 2);
      level.setBlock(wood, Blocks.GRASS_BLOCK.defaultBlockState(), 2);
      level.setBlock(wood.above(3), Blocks.OAK_LEAVES.defaultBlockState(), 2);
      var gold = new BlockPos(bx + 14, y0, bz + 14);
      level.setBlock(gold, Blocks.GOLD_BLOCK.defaultBlockState(), 2);
      var s = MapCapture.sample(chunk, y0);
      check(s != null && s.length == 64, "The reader returns 64 samples for a chunk with ground");
      if (s == null) return;
      int lakeS = s[3 * 8 + 2], woodS = s[1 * 8 + 5], goldS = s[7 * 8 + 7];
      String where = " [dim " + level.dimension().identifier() + " roof " + level.dimensionType().hasCeiling() + " y0 " + y0 + " gold " + level.getBlockState(gold) + " leaves " + level.getBlockState(wood.above(3)) + " wsurf "
          + chunk.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, 10, 2) + " nol " + chunk.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, 10, 2) + "]";
      check(MapSample.water(lakeS) && MapSample.depth(lakeS) == 5 && MapSample.height(lakeS) == y0 + 6 && MapSample.color(lakeS) == MapColor.SAND.id, "A lake is read as water five deep over sand at its surface: " + dump(lakeS) + where);
      check(MapSample.canopy(woodS) && !MapSample.water(woodS) && MapSample.height(woodS) == y0 + 1, "Leaves over grass are a canopy at the height of the ground: " + dump(woodS) + where);
      check(MapSample.color(goldS) == MapColor.GOLD.id && MapSample.height(goldS) == y0 + 1 && !MapSample.water(goldS), "A block is read at its top with its map colour: " + dump(goldS) + where);
      check(MapSample.known(lakeS) && MapSample.known(woodS) && MapSample.known(goldS), "Read samples are known");
    } finally {
      for (var p : saved) level.setBlock(p, before.get(p), 2);
    }
  }

  static String dump(int s) {
    return "h=" + MapSample.height(s) + " color=" + MapSample.color(s) + " water=" + MapSample.water(s) + " depth=" + MapSample.depth(s) + " canopy=" + MapSample.canopy(s);
  }

  // ------------------------------------------------------------------ the file format and the store

  static int[] chunkData(Random r, int base) {
    var c = new int[64];
    for (int i = 0; i < 64; i++) c[i] = MapSample.pack(base + r.nextInt(30), r.nextInt(64), r.nextInt(5) == 0, r.nextInt(5) == 0 ? r.nextInt(255) : 0, r.nextInt(7) == 0);
    return c;
  }

  static void format() throws IOException {
    var r = new Random(7);
    var chunks = new int[1024][];
    for (int i = 0; i < 1024; i += 3) chunks[i] = chunkData(r, 60);
    byte[] file = MapStore.encode(chunks, -3, 5);
    var back = MapStore.decode(file, -3, 5);
    boolean same = back != null;
    for (int i = 0; same && i < 1024; i++) same = java.util.Arrays.equals(chunks[i], back[i]);
    check(same, "A region survives the file format exactly");
    check(MapStore.decode(file, 0, 5) == null && MapStore.decode(file, -3, 4) == null, "A file for another region is refused");
    var bad = file.clone();
    bad[4] = 99;
    check(MapStore.decode(bad, -3, 5) == null, "Another version is refused");
    bad = file.clone();
    bad[0] = 0;
    check(MapStore.decode(bad, -3, 5) == null, "Another magic is refused");
    check(MapStore.decode(java.util.Arrays.copyOf(file, file.length / 2), -3, 5) == null, "A truncated file is refused");
    check(MapStore.decode(new byte[0], 0, 0) == null && MapStore.decode(new byte[] {1, 2, 3}, 0, 0) == null, "Garbage is refused");
    check(file[4] == MapStore.VERSION && file.length > 64, "The version byte follows the magic");
  }

  static void store() throws IOException {
    var dir = Files.createTempDirectory("noctis-atlas-test");
    try {
      var r = new Random(11);
      var store = new MapStore(dir, 1L << 30, 1L << 30);
      // negative coordinates, region borders
      int[][] at = {{0, 0}, {-1, -1}, {31, 31}, {32, 32}, {-32, -33}, {100, -100}};
      for (var c : at) store.put(c[0], c[1], chunkData(r, 64));
      store.drain();
      for (var c : at) check(store.has(c[0], c[1]), "A stored chunk is explored: " + c[0] + "," + c[1]);
      check(!store.has(1, 1), "A chunk nobody stored is not");
      var d = store.chunk(-1, -1);
      check(store.sample(-8, -8) == d[0] && store.sample(-1, -1) == d[63] && store.sample(-8, -1) == d[56], "Lattice coordinates map onto the chunk, below zero too");
      check(store.sample(5000, 5000) == 0, "Outside the explored is 0");
      long v0 = store.versionOf(0, 0, 40, 40);
      store.put(5, 5, chunkData(r, 70));
      check(store.versionOf(0, 0, 40, 40) != v0, "The version of a block of chunks changes with a store");
      store.maintain(true);
      store.drain();
      check(store.filesWritten >= 5 && store.bytesWritten > 0, "Dirty regions are written: " + store.filesWritten);
      long files;
      try (var l = Files.list(dir)) {
        files = l.filter(p -> p.toString().endsWith(".nmap")).count();
      }
      check(files == 5, "One file per region, five regions: " + files);
      // a second store over the same folder reads it back
      var again = new MapStore(dir, 1L << 30, 1L << 30);
      again.region(0, 0);
      again.region(-1, -1);
      again.region(100, -100);
      again.drain();
      check(again.has(0, 0) && again.has(-1, -1) && again.has(100, -100) && !again.has(1, 1), "A new store reads the files back");
      boolean eq = java.util.Arrays.equals(again.chunk(100, -100), store.chunk(100, -100)) && java.util.Arrays.equals(again.chunk(5, 5), store.chunk(5, 5));
      check(eq, "and the data is the same");
      check(again.filesRead == 3 && again.bytesRead > 0, "Only the regions asked for are read: " + again.filesRead);
      again.close();
      store.close();
    } finally {
      deleteAll(dir);
    }
    // a damaged file is replaced, not trusted
    var dir2 = Files.createTempDirectory("noctis-atlas-test2");
    try {
      Files.write(dir2.resolve("r.0.0.nmap"), new byte[] {1, 2, 3, 4, 5, 6, 7, 8, 9});
      var s = new MapStore(dir2, 1L << 30, 1L << 30);
      s.put(1, 1, chunkData(new Random(1), 60));
      s.close();
      var back = MapStore.decode(Files.readAllBytes(dir2.resolve("r.0.0.nmap")), 0, 0);
      check(back != null && back[MapStore.slot(1, 1)] != null, "A damaged file is overwritten by a good one");
    } finally {
      deleteAll(dir2);
    }
    // the memory cap: the least recently used regions go, the one in use stays
    var dir3 = Files.createTempDirectory("noctis-atlas-test3");
    try {
      var r = new Random(5);
      long cap = 1300L * MapStore.CHUNK_BYTES; // room for two regions of 512 chunks
      var s = new MapStore(dir3, cap, 1L << 30);
      for (int rx = 0; rx < 6; rx++) for (int c = 0; c < 1024; c += 2) s.put(rx * 32 + (c & 31), (c >> 5), chunkData(r, 60)); // 512 chunks per region
      s.drain();
      s.maintain(true);
      s.drain();
      check(s.memoryBytes() <= cap && s.evictions >= 1, "The memory cap evicts regions: " + s.memoryBytes() + " of " + cap + ", evictions " + s.evictions);
      check(s.has(5 * 32, 0), "The newest region stays");
      s.close();
      // evicted regions come back from disk
      var s2 = new MapStore(dir3, cap, 1L << 30);
      s2.region(0, 0);
      s2.drain();
      check(s2.has(0, 0), "An evicted region was written first and reads back");
      s2.close();
    } finally {
      deleteAll(dir3);
    }
    // the disk cap: the oldest files go
    var dir4 = Files.createTempDirectory("noctis-atlas-test4");
    try {
      var r = new Random(9);
      var s = new MapStore(dir4, 1L << 30, 60_000);
      for (int rx = 0; rx < 8; rx++) {
        for (int c = 0; c < 240; c += 2) s.put(rx * 32 + (c & 31), (c >> 5), chunkData(r, 60));
        s.maintain(true);
        s.drain();
        Thread.sleep(15);
      }
      s.close();
      long total = 0;
      long files = 0;
      try (var l = Files.list(dir4)) {
        for (var p : (Iterable<Path>) l::iterator) {
          total += Files.size(p);
          files++;
        }
      }
      check(total <= 60_000 && s.diskEvictions > 0 && files >= 1, "The disk cap deletes the oldest files: " + total + " bytes in " + files + " files, " + s.diskEvictions + " deleted");
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
    } finally {
      deleteAll(dir4);
    }
  }

  static void deleteAll(Path dir) {
    try (var l = Files.walk(dir)) {
      l.sorted(java.util.Comparator.reverseOrder()).forEach(p -> p.toFile().delete());
    } catch (IOException e) {
      // a temp folder left behind is harmless
    }
  }

  // ------------------------------------------------------------------ the mesh

  /** A terrain over lattice coordinates: smooth hills, a lake, a known rectangle. */
  static IntBinaryOperator terrain(int x0, int z0, int x1, int z1) {
    return (lx, lz) -> {
      if (lx < x0 || lz < z0 || lx >= x1 || lz >= z1) return 0;
      double h = 70 + 18 * Math.sin(lx * 0.07) * Math.cos(lz * 0.05) + 6 * Math.sin(lx * 0.31 + lz * 0.2);
      boolean lake = h < 62;
      return MapSample.pack(lake ? 63 : (int) h, lake ? MapColor.SAND.id : (h > 80 ? MapColor.STONE.id : MapColor.GRASS.id), lake, lake ? (int) (63 - h) : 0, false);
    };
  }

  static void mesh() {
    var all = terrain(-1000, -1000, 1000, 1000);
    for (int step : new int[] {1, 2, 4, 8}) {
      var m = MapMesh.build(all, 0, 0, step);
      int n = 64 / step;
      check(m.vertices() == (n + 1) * (n + 1) + 4 * (n + 1) && m.vertices() == MapMesh.vertexCount(step), "Vertex count at step " + step + ": " + m.vertices());
      check(m.indices() == n * n * 6 + 4 * n * 6 && m.indices() == MapMesh.indexCount(step), "Index count at step " + step + ": " + m.indices());
      check(m.vb().length == m.vertices() * 16, "Sixteen bytes a vertex at step " + step);
      boolean inRange = true;
      for (short i : m.ib()) inRange &= (i & 0xffff) < m.vertices();
      check(inRange, "Every index points at a vertex at step " + step);
      check(m.known() == (n + 1) * (n + 1) && m.minY() < m.maxY(), "A fully explored tile has all its grid known at step " + step);
    }
    check(MapMesh.vertexCount(1) < 65536, "The finest mesh fits short indices");
    // the heights in the buffer are the terrain's, tile local
    var m = MapMesh.build(all, 1, -1, 2);
    var buf = java.nio.ByteBuffer.wrap(m.vb()).order(java.nio.ByteOrder.nativeOrder());
    boolean heights = true;
    int side = 33;
    for (int j = 0; j < side && heights; j++)
      for (int i = 0; i < side; i++) {
        int v = (j * side + i) * 16;
        float x = buf.getFloat(v), y = buf.getFloat(v + 4), z = buf.getFloat(v + 8);
        int s = all.applyAsInt(64 + i * 2, -64 + j * 2);
        float want = MapSample.height(MapMesh.merge(new int[] {all.applyAsInt(64 + i * 2 - 1, -64 + j * 2 - 1), all.applyAsInt(64 + i * 2, -64 + j * 2 - 1), all.applyAsInt(64 + i * 2 - 1, -64 + j * 2), s}, 4));
        if (x != 128 + i * 4 || z != -128 + j * 4 || Math.abs(y - want) > 4.5f) {
          heights = false;
          break;
        }
      }
    check(heights, "Vertices stand within a few blocks of the merged height of their footprint (the relief is softened), in world coordinates");
    // the softening: a jagged field comes out smoother than it went in, and a cliff keeps most of its edge
    IntBinaryOperator jag = (lx, lz) -> MapSample.pack(70 + ((lx * 7 + lz * 13) % 5) * 2, MapColor.GRASS.id, false, 0, false);
    var jm = MapMesh.build(jag, 0, 0, 1);
    var jb = java.nio.ByteBuffer.wrap(jm.vb()).order(java.nio.ByteOrder.nativeOrder());
    double rough = 0, rawRough = 0;
    for (int j = 1; j < 64; j++)
      for (int i = 1; i < 64; i++) {
        float y0 = jb.getFloat(((j * 65) + i - 1) * 16 + 4), y1 = jb.getFloat(((j * 65) + i) * 16 + 4), y2 = jb.getFloat(((j * 65) + i + 1) * 16 + 4);
        rough += Math.abs(y0 - 2 * y1 + y2);
        int s0 = MapSample.height(jag.applyAsInt(i - 1, j)), s1 = MapSample.height(jag.applyAsInt(i, j)), s2 = MapSample.height(jag.applyAsInt(i + 1, j));
        rawRough += Math.abs(s0 - 2 * s1 + s2);
      }
    check(rough < rawRough * 0.7, "The relief is smoother than the raw heights: " + rough + " against " + rawRough);
    // a cell whose four corners are unexplored is not drawn, and a tile with nothing known draws nothing
    var nothing = MapMesh.build(terrain(0, 0, 0, 0), 0, 0, 2);
    check(nothing.indices() == 0, "A tile nobody explored has no triangles: " + nothing.indices());
    var partial = MapMesh.build(terrain(-100, -100, 32, 64), 0, 0, 2);
    check(partial.indices() > 0 && partial.indices() < MapMesh.indexCount(2), "A half explored tile draws only the cells it knows: " + partial.indices() + " of " + MapMesh.indexCount(2));
    // LOD merge
    int a = MapSample.pack(60, 3, false, 0, false), b = MapSample.pack(64, 3, false, 0, false), w = MapSample.pack(62, 5, true, 10, false);
    int mg = MapMesh.merge(new int[] {a, b, a, b}, 4);
    check(MapSample.height(mg) == 62 && MapSample.color(mg) == 3 && !MapSample.water(mg), "Merging averages the height and keeps the common colour");
    check(MapSample.water(MapMesh.merge(new int[] {w, w, a, 0}, 4)) && !MapSample.water(MapMesh.merge(new int[] {w, a, a, b}, 4)), "Water is a majority of the known samples");
    check(MapMesh.merge(new int[] {0, 0, 0, 0}, 4) == 0, "A footprint with nothing known stays unexplored");
    check(MapSample.known(MapMesh.merge(new int[] {0, a, 0, 0}, 4)), "One known sample is enough to know a footprint");
    // fog: an empty tile is all fog; a half explored tile shows both
    var none = MapMesh.build(terrain(0, 0, 0, 0), 0, 0, 4);
    boolean fog = true;
    for (int v = 0; v < none.vertices(); v++) fog &= colorAt(none, v) == MapMesh.FOG || colorAt(none, v) == MapSample.lit(MapMesh.FOG, 110);
    check(fog && none.known() == 0, "A tile nobody explored is fog all over");
    var half = MapMesh.build(terrain(-100, -100, 32, 64), 0, 0, 2);
    int fogged = 0, lit = 0;
    for (int v = 0; v < 33 * 33; v++) if (colorAt(half, v) == MapMesh.FOG) fogged++;
    else lit++;
    check(fogged > 100 && lit > 400 && half.known() > 0 && half.known() < 33 * 33, "A half explored tile has both fog and land: " + fogged + " fog, " + lit + " land");
    // water is flat: a lake's vertices share a height
    var lakeMesh = MapMesh.build((lx, lz) -> MapSample.pack(63, 5, true, 12, false), 0, 0, 1);
    var lb = java.nio.ByteBuffer.wrap(lakeMesh.vb()).order(java.nio.ByteOrder.nativeOrder());
    boolean flat = true;
    for (int v = 0; v < 65 * 65; v++) flat &= lb.getFloat(v * 16 + 4) == 63f;
    check(flat, "Water is drawn flat at its surface");
    check(MapMesh.light(0, 0) > 240 && MapMesh.light(0, 0) < 280, "A flat patch is lit about as it is: " + MapMesh.light(0, 0));
    check(MapMesh.light(2f, 0) > MapMesh.light(-2f, 0), "A slope facing the north west is brighter than one facing away");
    check(MapMesh.light(0, 2f) > MapMesh.light(0, -2f), "A slope facing north is brighter than one facing south");
    check(MapMesh.lodFor(2000, AtlasConfig.Quality.HIGH) == 1 && MapMesh.lodFor(30, AtlasConfig.Quality.HIGH) == 8 && MapMesh.lodFor(100, AtlasConfig.Quality.HIGH) == 4 && MapMesh.lodFor(2000, AtlasConfig.Quality.MEDIUM) == 2, "Detail follows the zoom and the quality");
    var same = MapMesh.build(all, 0, 0, 2);
    check(java.util.Arrays.equals(same.vb(), MapMesh.build(all, 0, 0, 2).vb()) && java.util.Arrays.equals(same.ib(), MapMesh.build(all, 0, 0, 2).ib()), "The builder is deterministic");
  }

  static int colorAt(MapMesh.Mesh m, int v) {
    int o = v * 16 + 12;
    return 0xff000000 | (m.vb()[o] & 255) << 16 | (m.vb()[o + 1] & 255) << 8 | m.vb()[o + 2] & 255;
  }

  static void flat() {
    var all = terrain(-1000, -1000, 1000, 1000);
    var img = MapFlat.render(all, 0, 0);
    check(img.length == 64 * 64, "A flat tile is 64 by 64 pixels");
    boolean opaque = true;
    for (int p : img) opaque &= (p >>> 24) == 0xff;
    check(opaque, "Every pixel is opaque");
    var none = MapFlat.render(terrain(0, 0, 0, 0), 0, 0);
    boolean fog = true;
    for (int p : none) fog &= p == 0;
    check(fog, "An unexplored flat tile is transparent, so the haze of the screen shows");
    // flat ground has the same colour in both modes
    IntBinaryOperator flatLand = (lx, lz) -> MapSample.pack(70, MapColor.GRASS.id, false, 0, false);
    var m = MapMesh.build(flatLand, 0, 0, 1);
    var f = MapFlat.render(flatLand, 0, 0);
    check(colorAt(m, 10 * 65 + 10) == f[10 * 64 + 10], "The relief and the flat map agree on flat ground");
  }

  // ------------------------------------------------------------------ the benchmark

  static volatile int sink;

  static void bench() throws IOException {
    // rough terrain: fractal noise, runs of colour, lakes. Rougher than most land, so the file sizes are not flattering.
    var r = new Random(1234);
    int span = 16 * 8; // a tile of chunks
    var h = new int[span * 2][span * 2];
    for (int i = 0; i < h.length; i++) for (int j = 0; j < h[i].length; j++) h[i][j] = 70 + (int) (14 * Math.sin(i * .09) * Math.cos(j * .07) + 7 * Math.sin(i * .31 + j * .27) + 3 * Math.sin(i * 1.1) * Math.cos(j * 1.3) + r.nextInt(3));
    IntBinaryOperator rough = (lx, lz) -> {
      int i = Math.floorMod(lx, h.length), j = Math.floorMod(lz, h.length);
      int y = h[i][j];
      boolean lake = y < 64;
      return MapSample.pack(lake ? 63 : y, lake ? 2 : (y > 88 ? 11 : (y > 78 ? 8 : 1)) + ((i / 9 + j / 7) % 5 == 0 ? 6 : 0), lake, lake ? 64 - y : 0, ((i * 7 + j * 13) % 23) == 0);
    };
    var sb = new StringBuilder("[AtlasBench] map build per tile (128x128 blocks, synthetic rough terrain):");
    for (int step : new int[] {1, 2, 4, 8}) {
      for (int w = 0; w < 30; w++) sink += MapMesh.build(rough, w, -w, step).vertices();
      int runs = step == 1 ? 120 : 300;
      long t0 = System.nanoTime();
      MapMesh.Mesh m = null;
      for (int i = 0; i < runs; i++) m = MapMesh.build(rough, i % 7, i % 5, step);
      double ms = (System.nanoTime() - t0) / 1e6 / runs;
      sb.append(String.format(" step %d: %.2f ms, %d vertices, %d indices, %d KB;", step, ms, m.vertices(), m.indices() / 3, m.bytes() / 1024));
      check(ms < 40, "A tile builds in under 40 ms at step " + step + ": " + ms);
    }
    for (int w = 0; w < 30; w++) sink += MapFlat.render(rough, w, w).length;
    long t0 = System.nanoTime();
    for (int i = 0; i < 300; i++) sink += MapFlat.render(rough, i % 7, i % 5).length;
    double flatMs = (System.nanoTime() - t0) / 1e6 / 300;
    sb.append(String.format(" flat picture: %.2f ms, 64x64 px (16 KB).", flatMs));
    AtlasTest.LOG.info(sb.toString());
    // memory and disk for explored land
    var dir = Files.createTempDirectory("noctis-atlas-bench");
    try {
      var chunks = new int[1024][];
      for (int c = 0; c < 1024; c++) {
        var d = new int[64];
        for (int i = 0; i < 64; i++) d[i] = rough.applyAsInt((c & 31) * 8 + (i & 7), (c >> 5) * 8 + (i >> 3));
        chunks[c] = d;
      }
      byte[] file = MapStore.encode(chunks, 0, 0);
      double perChunk = file.length / 1024.0;
      double chunksPerKm2 = 1000.0 * 1000.0 / 256.0;
      AtlasTest.LOG.info(
          "[AtlasBench] map memory and disk: {} bytes in memory per explored chunk ({} KB per km2, {} chunks); region file of 1024 chunks {} KB = {} bytes per chunk on disk (synthetic rough terrain, deflate 6; a real world is measured in the client: NOCTIS ATLAS DISK)",
          MapStore.CHUNK_BYTES, String.format("%.0f", chunksPerKm2 * MapStore.CHUNK_BYTES / 1024), (int) chunksPerKm2, file.length / 1024, String.format("%.0f", perChunk));
      check(perChunk < 256, "A chunk costs less on disk than in memory: " + perChunk);
      // write and read of one full region
      var store = new MapStore(dir, 1L << 30, 1L << 30);
      long w0 = System.nanoTime();
      for (int c = 0; c < 1024; c++) store.put((c & 31), c >> 5, chunks[c]);
      store.maintain(true);
      store.drain();
      double writeMs = (System.nanoTime() - w0) / 1e6;
      store.close();
      var again = new MapStore(dir, 1L << 30, 1L << 30);
      long r0 = System.nanoTime();
      again.region(0, 0);
      again.drain();
      double readMs = (System.nanoTime() - r0) / 1e6;
      again.close();
      AtlasTest.LOG.info("[AtlasBench] one full region (512x512 blocks, 1024 chunks): encode and write {} ms on the disk thread, read and decode {} ms", String.format("%.1f", writeMs), String.format("%.1f", readMs));
    } finally {
      deleteAll(dir);
    }
  }
}
