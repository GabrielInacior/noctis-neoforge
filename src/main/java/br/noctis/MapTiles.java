package br.noctis;

import com.mojang.blaze3d.buffers.GpuBuffer;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.PriorityBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;
import org.lwjgl.system.MemoryUtil;

/**
 * The tiles of the world map on the graphics card (docs/ATLAS.md section 4). A tile is 8 by 8 chunks. The meshes are built on one worker thread
 * from a snapshot of the chunk arrays (references only), uploaded at most {@link #UPLOADS} a frame, kept up to a cap (the least recently drawn go
 * first) and all freed {@link #GRACE_TICKS} after the map closes. Nothing here runs while no map was opened: a single comparison on the client tick.
 */
final class MapTiles {
  static final int UPLOADS = 2, MAX_IN_FLIGHT = 5, GRACE_TICKS = 100;
  static final int SNAP = MapMesh.TILE_CHUNKS + 4; // chunks along a snapshot: the tile and two chunks of margin all round

  /** One tile on the card: a mesh (3D) or a picture (flat). */
  static final class Tile {
    final int tx, tz;
    int step;
    GpuBuffer vb, ib;
    int indexCount, waterCount, vertices;
    float minY, maxY;
    /** When the mesh first came to the card (nanoTime), for the rise animation; 0 when it has none. */
    long bornAt;
    DynamicTexture tex;
    Identifier texId;
    long builtFor = Long.MIN_VALUE, requestedAt = Long.MIN_VALUE, used;
    boolean pending;
    /** Back-off after a failed bake or upload ({@link TileRetry}). */
    final TileRetry retry = new TileRetry();

    Tile(int tx, int tz) {
      this.tx = tx;
      this.tz = tz;
    }

    boolean ready() {
      return vb != null || tex != null;
    }

    long bytes() {
      return (vb == null ? 0 : vb.size()) + (ib == null ? 0 : ib.size()) + (tex == null ? 0 : 64 * 64 * 4);
    }

    void free() {
      if (vb != null) vb.close();
      if (ib != null) ib.close();
      vb = ib = null;
      if (tex != null) {
        Minecraft.getInstance().getTextureManager().release(texId);
        tex = null;
      }
    }
  }

  private record Done(Tile tile, long version, int step, MapMesh.Mesh mesh, int[] pixels, long failedFor) {}

  private final class Job implements Runnable, Comparable<Job> {
    final Tile tile;
    final int[][] snap;
    final int cx0, cz0, step;
    final boolean flat;
    final long version;
    final int prio;
    final int snow;

    Job(Tile tile, int[][] snap, int cx0, int cz0, int step, boolean flat, long version, int prio, int snow) {
      this.snow = snow;
      this.tile = tile;
      this.snap = snap;
      this.cx0 = cx0;
      this.cz0 = cz0;
      this.step = step;
      this.flat = flat;
      this.version = version;
      this.prio = prio;
    }

    int at(int lx, int lz) {
      int ix = (lx >> 3) - cx0, iz = (lz >> 3) - cz0;
      if (ix < 0 || iz < 0 || ix >= SNAP || iz >= SNAP) return 0;
      var c = snap[iz * SNAP + ix];
      return c == null ? 0 : c[(lz & 7) << 3 | (lx & 7)];
    }

    @Override
    public void run() {
      try {
        long t0 = System.nanoTime();
        if (flat) done.add(new Done(tile, version, 1, null, MapFlat.render(this::at, tile.tx, tile.tz), 0));
        else done.add(new Done(tile, version, step, MapMesh.build(this::at, tile.tx, tile.tz, step, snow), null, 0));
        buildNanos += System.nanoTime() - t0;
        builds++;
      } catch (RuntimeException e) {
        failed++;
        lastError = e + " at " + (e.getStackTrace().length > 0 ? e.getStackTrace()[0] : "?");
        done.add(new Done(tile, -1, step, null, null, version));
      }
    }

    @Override
    public int compareTo(Job o) {
      return Integer.compare(prio, o.prio);
    }
  }

  final MapStore store;
  final boolean flat;
  private final Map<Long, Tile> tiles = new HashMap<>();
  private final ConcurrentLinkedQueue<Done> done = new ConcurrentLinkedQueue<>();
  private final ThreadPoolExecutor worker = new ThreadPoolExecutor(1, 1, 30, TimeUnit.SECONDS, new PriorityBlockingQueue<>(), r -> {
    var t = new Thread(r, "noctis-atlas-mesh");
    t.setDaemon(true);
    t.setPriority(Thread.NORM_PRIORITY - 1);
    return t;
  });
  private int inFlight;
  private long frame, texCounter;
  /** The scratch list and the state of the pass that drops the tiles over the cap: it runs again only when the tile count changed or 30 frames passed. */
  private final ArrayList<Tile> order = new ArrayList<>();
  private static final java.util.Comparator<Tile> BY_USE = java.util.Comparator.comparingLong(t -> t.used);
  private int evictSize = -1;
  private long evictFrame = Long.MIN_VALUE;
  /** Bumped whenever a tile is uploaded or freed: the picture of the map is stale then. */
  int version;
  /** The meshes of the structure models on the map (see {@link MapMinis}); they live and die with the tiles. */
  final MapMinis.Cache minis = new MapMinis.Cache();
  volatile long buildNanos, builds, failed;
  /** The last build or upload error, for the logs. */
  volatile String lastError = "";
  long uploaded, uploadedBytes;
  int cap;
  /** The height from which bare ground turns white in this dimension, or Integer.MAX_VALUE. */
  final int snow;

  MapTiles(MapStore store, boolean flat, int cap, int snow) {
    this.store = store;
    this.flat = flat;
    this.cap = cap;
    this.snow = snow;
  }

  static long key(int tx, int tz) {
    return (long) tx << 32 | tz & 0xffffffffL;
  }

  /** The tile at these coordinates if it is on the card, marked as used this frame. */
  Tile get(int tx, int tz) {
    var t = tiles.get(key(tx, tz));
    if (t != null) t.used = frame;
    return t;
  }

  /**
   * Asks for a tile at a detail: starts a build when there is no tile, when the detail changed, or when the terrain under it changed and a second
   * has passed. At most {@link #MAX_IN_FLIGHT} builds run; priority goes to the nearest. Returns the tile now on the card, if any.
   */
  Tile want(int tx, int tz, int step, int prio) {
    var t = tiles.get(key(tx, tz));
    if (t == null) {
      t = new Tile(tx, tz);
      tiles.put(key(tx, tz), t);
    }
    t.used = frame;
    if (t.pending || inFlight >= MAX_IN_FLIGHT) return t;
    int want = flat ? 1 : step;
    long v = store.versionOf(tx * 8 - 2, tz * 8 - 2, tx * 8 + 9, tz * 8 + 9);
    if (!t.retry.allowed(frame, v)) return t; // a bake that failed waits before it is asked for again, and gives up after a few tries
    boolean stale = t.ready() && t.builtFor != v && frame - t.requestedAt > 60;
    if (t.ready() && t.step == want && !stale) return t;
    if (!t.ready() && t.builtFor == v && t.step == want) return t; // nothing explored here, and nothing new
    // nothing to show for a tile that is all unexplored and always was: leave it empty
    int cx0 = tx * 8 - 2, cz0 = tz * 8 - 2;
    // make sure the regions are on their way from disk
    store.region(cx0, cz0);
    store.region(cx0 + SNAP - 1, cz0);
    store.region(cx0, cz0 + SNAP - 1);
    store.region(cx0 + SNAP - 1, cz0 + SNAP - 1);
    var snap = new int[SNAP * SNAP][];
    boolean any = false;
    for (int j = 0; j < SNAP; j++) for (int i = 0; i < SNAP; i++) any |= (snap[j * SNAP + i] = store.chunk(cx0 + i, cz0 + j)) != null;
    if (!any && !t.ready()) {
      t.builtFor = v;
      t.requestedAt = frame;
      t.step = want;
      return t;
    }
    t.pending = true;
    t.requestedAt = frame;
    inFlight++;
    worker.execute(new Job(t, snap, cx0, cz0, want, flat, v, prio, snow));
    return t;
  }

  /** Once a frame: uploads finished builds (at most two) and drops the tiles over the cap. Returns true if the picture changed. */
  boolean pump() {
    frame++;
    boolean changed = false;
    int n = 0;
    Done d;
    while (n < UPLOADS && (d = done.poll()) != null) {
      var t = d.tile();
      t.pending = false;
      inFlight--;
      if (d.version() < 0) {
        t.retry.fail(frame, d.failedFor());
        continue;
      }
      try {
        if (d.mesh() != null) upload(t, d.mesh());
        else uploadFlat(t, d.pixels());
        t.step = d.step();
        t.builtFor = d.version();
        t.retry.ok();
        n++;
        changed = true;
      } catch (RuntimeException e) {
        failed++;
        t.retry.fail(frame, d.version());
        lastError = e + " at " + (e.getStackTrace().length > 0 ? e.getStackTrace()[0] : "?");
      }
    }
    if (TileRetry.shouldEvict(tiles.size(), cap, evictSize, frame, evictFrame)) {
      order.clear();
      order.addAll(tiles.values());
      order.sort(BY_USE);
      for (var t : order) {
        if (tiles.size() <= cap * 9 / 10) break;
        if (t.used == frame || t.pending) continue;
        t.free();
        tiles.remove(key(t.tx, t.tz));
        changed = true;
      }
      evictSize = tiles.size();
      evictFrame = frame;
    }
    if (changed) version++;
    return changed;
  }

  private void upload(Tile t, MapMesh.Mesh m) {
    if (m.vertices() == 0) {
      // nothing explored in it (the dark void inside the view): a tile that draws nothing and holds no buffer, and is not asked for again until the store changes
      if (t.vb != null) t.vb.close();
      if (t.ib != null) t.ib.close();
      t.vb = null;
      t.ib = null;
      t.indexCount = t.waterCount = t.vertices = 0;
      t.minY = t.maxY = 0;
      uploaded++;
      return;
    }
    var device = RenderSystem.getDevice();
    var vbuf = MemoryUtil.memAlloc(Math.max(16, m.vb().length));
    var ibuf = MemoryUtil.memAlloc(Math.max(1, m.indices()) * 4);
    try {
      vbuf.put(m.vb()).flip();
      for (int i = 0; i < m.indices(); i++) ibuf.putInt(m.ib()[i]);
      if (m.indices() == 0) ibuf.putInt(0); // a tile whose cells are all unexplored draws nothing, but the buffer is never empty
      ibuf.flip();
      var vb = device.createBuffer(() -> "noctis atlas vertices", GpuBuffer.USAGE_VERTEX, vbuf);
      var ib = device.createBuffer(() -> "noctis atlas indices", GpuBuffer.USAGE_INDEX, ibuf);
      if (t.vb != null) t.vb.close();
      if (t.ib != null) t.ib.close();
      if (t.vb == null) t.bornAt = System.nanoTime();
      t.vb = vb;
      t.ib = ib;
    } finally {
      MemoryUtil.memFree(vbuf);
      MemoryUtil.memFree(ibuf);
    }
    t.indexCount = m.waterStart();
    t.waterCount = m.indices() - m.waterStart();
    t.vertices = m.vertices();
    t.minY = m.minY();
    t.maxY = m.maxY();
    uploaded++;
    uploadedBytes += m.bytes();
  }

  private void uploadFlat(Tile t, int[] px) {
    if (t.tex == null) {
      t.texId = Identifier.fromNamespaceAndPath("noctis", "atlas_tile/" + (texCounter++));
      t.tex = new DynamicTexture("noctis_atlas_tile", MapFlat.SIZE, MapFlat.SIZE, false);
      Minecraft.getInstance().getTextureManager().register(t.texId, t.tex);
    }
    NativeImage img = t.tex.getPixels();
    for (int y = 0; y < MapFlat.SIZE; y++) for (int x = 0; x < MapFlat.SIZE; x++) img.setPixel(x, y, px[y * MapFlat.SIZE + x]);
    t.tex.upload();
    uploaded++;
    uploadedBytes += 64 * 64 * 4;
  }

  int count() {
    return tiles.size();
  }

  /** One line of counters for the logs and docs/ATLAS.md. */
  String stats() {
    return String.format("tiles %d (%d ready), built %d (%.2f ms each on the worker), failed %d, uploaded %d (%d KB), on the card %d KB%s", count(), readyCount(), builds, builds == 0 ? 0 : buildNanos / 1e6 / builds, failed, uploaded, uploadedBytes / 1024, gpuBytes() / 1024, lastError.isEmpty() ? "" : ", last error " + lastError);
  }

  int readyCount() {
    int n = 0;
    for (var t : tiles.values()) if (t.ready()) n++;
    return n;
  }

  long gpuBytes() {
    long b = 0;
    for (var t : tiles.values()) b += t.bytes();
    return b;
  }

  /** Frees everything on the card and stops the worker. */
  void close() {
    worker.shutdownNow();
    minis.close();
    for (var t : tiles.values()) t.free();
    tiles.clear();
    done.clear();
    version++;
  }
}
