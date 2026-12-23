package br.noctis;

import com.mojang.blaze3d.buffers.GpuBuffer;
import com.mojang.blaze3d.systems.RenderSystem;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.joml.FrustumIntersection;
import org.lwjgl.system.MemoryUtil;

/**
 * The voxel tiles of the 3D map on the graphics card (docs/MAP3D.md): a quadtree of {@link VoxelMesh} tiles (64, 128, 256 and 512 blocks a
 * side), the finest near the eye. A tile is built on a worker thread when it is first wanted or when a chunk under it changed, uploaded within
 * a per-frame budget, and the least recently drawn are freed over a byte cap. While a finer tile is on its way its parent keeps the ground.
 */
final class VoxelTiles {
  static final int MAX_IN_FLIGHT = 6, UPLOADS = 6;
  static final long UPLOAD_BYTES = 4L << 20;
  /** A tile is rebuilt for a change no more often than this many renders. */
  static final int REBUILD_EVERY = 30;

  static final class Node {
    final int level, tx, tz;
    /** When {@code packed} the quads are {@code quads} long at {@code at} of the shared texel buffer; else {@code vb} holds expanded vertices. */
    GpuBuffer vb;
    boolean packed;
    int at, quads;
    int lo, step = 1;
    double dist;
    int[] first;
    float minY = -64, maxY = 200;
    /** The store revision the mesh on the card (or the known emptiness) was built from; -1 never. */
    long built = -1, requested = -1000, used;
    boolean pending;
    int fails;

    Node(int level, int tx, int tz) {
      this.level = level;
      this.tx = tx;
      this.tz = tz;
    }

    boolean ready() {
      return built >= 0;
    }

    long bytes() {
      return packed ? (long) quads * VoxelMesh.QUAD_BYTES : vb == null ? 0 : vb.size();
    }

    boolean drawable() {
      return packed || vb != null;
    }
  }

  private void free(Node n) {
    gpuBytes -= n.bytes();
    if (n.packed) arena.free(n.at, n.quads);
    if (n.vb != null) n.vb.close();
    n.vb = null;
    n.packed = false;
    n.quads = 0;
  }

  /** The shared texel buffer: it starts small and doubles when full, up to {@code arenaMax} quads. */
  private static final int ARENA_START = 1 << 20;
  private final int arenaMax;
  private VoxelArena arena;
  GpuBuffer quadBuffer;

  /** A place for {@code n} quads: first a free hole, then a longer buffer, then the tiles not drawn for longest; -1 when nothing helps. */
  private int place(int n) {
    if (arena == null) {
      arena = new VoxelArena(Math.min(ARENA_START, arenaMax));
      quadBuffer = buffer(arena.capacity());
    }
    int at = arena.alloc(n);
    while (at < 0 && arena.capacity() < arenaMax) {
      int to = Math.min(arenaMax, arena.capacity() * 2);
      var next = buffer(to);
      RenderSystem.getDevice().createCommandEncoder().copyToBuffer(quadBuffer.slice(), next.slice(0, quadBuffer.size()));
      quadBuffer.close();
      quadBuffer = next;
      arena.grow(to);
      at = arena.alloc(n);
    }
    if (at >= 0) return at;
    var order = new ArrayList<>(nodes.values());
    order.sort(Comparator.comparingLong((Node x) -> x.used));
    for (var x : order) {
      if (!x.packed || x.pending || x.used >= frame - 2) continue;
      free(x);
      nodes.remove(key(x.level, x.tx, x.tz));
      if ((at = arena.alloc(n)) >= 0) return at;
    }
    return -1;
  }

  private static GpuBuffer buffer(int quads) {
    return RenderSystem.getDevice().createBuffer(() -> "noctis atlas voxel quads", GpuBuffer.USAGE_UNIFORM_TEXEL_BUFFER | GpuBuffer.USAGE_COPY_DST | GpuBuffer.USAGE_COPY_SRC, (long) quads * VoxelMesh.QUAD_BYTES);
  }

  private record Done(Node node, long rev, VoxelMesh.Mesh mesh) {}

  private record Want(Node node, double dist, long rev) {}

  final VoxelStore store;
  private final long gpuCap;
  private final Map<Long, Node> nodes = new HashMap<>();
  private final ConcurrentLinkedQueue<Done> done = new ConcurrentLinkedQueue<>();
  private final ExecutorService worker = Executors.newFixedThreadPool(2, r -> {
    var t = new Thread(r, "noctis-atlas-voxel-mesh");
    t.setDaemon(true);
    t.setPriority(Thread.NORM_PRIORITY - 1);
    return t;
  });
  private final ArrayList<Want> wants = new ArrayList<>();
  /** The tiles to draw, filled by {@link #select}. */
  final ArrayList<Node> visible = new ArrayList<>();
  private int inFlight;
  private long frame, gpuBytes;
  int version;
  /** {@link MapRenderer#packedQuads} of this render: the quads a texel buffer may hold, 0 for the expanded path. */
  int packedQuads;
  /** True when the last selection left something unbuilt or waiting. */
  boolean busy;
  volatile long builds, buildNanos, failed;
  long uploaded, uploadedBytes;

  /** {@code gpuCapBytes} bounds the expanded path; the packed one holds a tenth of that. */
  VoxelTiles(VoxelStore store, long gpuCapBytes) {
    this.store = store;
    this.gpuCap = gpuCapBytes;
    this.arenaMax = (int) (gpuCapBytes / 10 / VoxelMesh.QUAD_BYTES);
  }

  private static long key(int level, int tx, int tz) {
    return (long) level << 60 | (tx & 0x3fffffffL) << 30 | tz & 0x3fffffffL;
  }

  private Node node(int level, int tx, int tz) {
    return nodes.computeIfAbsent(key(level, tx, tz), k -> new Node(level, tx, tz));
  }

  // ------------------------------------------------------------------ selection

  private double eyeX, eyeY, eyeZ, pixels, fine;
  private FrustumIntersection frustum;

  /**
   * Picks the tiles of one render and asks for the missing ones. {@code pixelsPerBlockAtOne} is the screen size of one block at distance one;
   * {@code finePixels} is the size a block must have on screen to deserve the finest tiles.
   */
  void select(FrustumIntersection frustum, double eyeX, double eyeY, double eyeZ, double targetX, double targetZ, double radius, double pixelsPerBlockAtOne, double finePixels) {
    this.frustum = frustum;
    this.eyeX = eyeX;
    this.eyeY = eyeY;
    this.eyeZ = eyeZ;
    this.pixels = pixelsPerBlockAtOne;
    this.fine = finePixels;
    visible.clear();
    wants.clear();
    busy = false;
    int top = VoxelMesh.LEVELS - 1, side = VoxelMesh.tileBlocks(top);
    int r = (int) Math.ceil(radius / side), cx = Math.floorDiv((int) targetX, side), cz = Math.floorDiv((int) targetZ, side);
    for (int dz = -r; dz <= r; dz++) for (int dx = -r; dx <= r; dx++) visit(top, cx + dx, cz + dz);
    // nearest first: what is hidden behind a hill fails the depth test before it is shaded
    visible.sort(BY_DIST);
    wants.sort(Comparator.comparingDouble(Want::dist));
    for (var w : wants) {
      if (inFlight >= MAX_IN_FLIGHT) {
        busy = true;
        break;
      }
      submit(w);
    }
    busy |= inFlight > 0;
  }

  private boolean inView(int level, int tx, int tz, float minY, float maxY) {
    float side = VoxelMesh.tileBlocks(level);
    return frustum.testAab(tx * side, minY, tz * side, (tx + 1) * side, maxY, (tz + 1) * side);
  }

  /** The newest change under a tile, 0 when nothing is explored under it, -1 while its files are being read. */
  private long revision(int level, int tx, int tz) {
    int per = VoxelMesh.chunksPerTile(level);
    if (!store.ready(tx * per, tz * per, per)) return -1;
    return store.revision(tx * per, tz * per, per);
  }

  private void visit(int level, int tx, int tz) {
    float side = VoxelMesh.tileBlocks(level);
    var n = nodes.get(key(level, tx, tz));
    float minY = n != null && n.ready() ? n.minY : -64, maxY = n != null && n.ready() ? n.maxY : 260;
    if (!inView(level, tx, tz, minY, maxY)) return;
    long rev = revision(level, tx, tz);
    if (rev < 0) {
      busy = true;
      return;
    }
    if (rev == 0) return;
    if (n == null) n = node(level, tx, tz);
    double dist = distance(level, tx, tz, n.ready() ? n.maxY : 120);
    double ppb = pixels / Math.max(1, dist);
    int want = ppb >= fine ? 0 : ppb >= fine / 2 ? 1 : ppb >= fine / 4 ? 2 : 3;
    if (want < level) {
      boolean all = true;
      for (int k = 0; k < 4; k++) {
        int x = tx * 2 + (k & 1), z = tz * 2 + (k >> 1);
        var c = nodes.get(key(level - 1, x, z));
        if (c != null && c.ready()) continue;
        if (revision(level - 1, x, z) != 0) all = false;
      }
      if (all || !n.ready()) {
        for (int k = 0; k < 4; k++) visit(level - 1, tx * 2 + (k & 1), tz * 2 + (k >> 1));
        return;
      }
      // the parent stays on screen while the four children are built
      draw(n);
      for (int k = 0; k < 4; k++) {
        int x = tx * 2 + (k & 1), z = tz * 2 + (k >> 1);
        long r = revision(level - 1, x, z);
        if (r > 0) ask(node(level - 1, x, z), r, dist);
      }
      return;
    }
    ask(n, rev, dist);
    if (n.ready()) draw(n);
    else
      for (int k = 0; k < 4 && level > 0; k++) {
        var c = nodes.get(key(level - 1, tx * 2 + (k & 1), tz * 2 + (k >> 1)));
        if (c != null && c.ready()) draw(c);
      }
  }

  private static final Comparator<Node> BY_DIST = Comparator.comparingDouble(n -> n.dist);

  private double distance(int level, int tx, int tz, float maxY) {
    double side = VoxelMesh.tileBlocks(level);
    double dx = Math.max(0, Math.max(tx * side - eyeX, eyeX - (tx + 1) * side)), dz = Math.max(0, Math.max(tz * side - eyeZ, eyeZ - (tz + 1) * side));
    double dy = Math.max(0, eyeY - maxY);
    return Math.sqrt(dx * dx + dy * dy + dz * dz);
  }

  private void draw(Node n) {
    n.used = frame;
    n.dist = distance(n.level, n.tx, n.tz, n.maxY);
    if (n.drawable()) visible.add(n);
  }

  private void ask(Node n, long rev, double dist) {
    n.used = frame;
    if (n.pending || n.built == rev || n.fails >= 3) return;
    busy = true;
    if (n.ready() && frame - n.requested < REBUILD_EVERY) return;
    wants.add(new Want(n, dist, rev));
  }

  private void submit(Want w) {
    var n = w.node();
    if (n.pending) return;
    int per = VoxelMesh.chunksPerTile(n.level), span = 16 >> n.level, margin = (VoxelMesh.PAD + span - 1) / span;
    int x0 = n.tx * per - margin, z0 = n.tz * per - margin, side = per + 2 * margin;
    var snap = new byte[side * side][];
    for (int j = 0; j < side; j++) for (int i = 0; i < side; i++) snap[j * side + i] = store.chunk(x0 + i, z0 + j);
    n.pending = true;
    n.requested = frame;
    inFlight++;
    long rev = w.rev();
    worker.execute(() -> {
      try {
        long t = System.nanoTime();
        var mesh = VoxelMesh.build((cx, cz) -> {
          int i = cx - x0, j = cz - z0;
          return i < 0 || j < 0 || i >= side || j >= side ? null : snap[j * side + i];
        }, n.level, n.tx, n.tz);
        buildNanos += System.nanoTime() - t;
        builds++;
        done.add(new Done(n, rev, mesh));
      } catch (RuntimeException e) {
        failed++;
        done.add(new Done(n, rev, null));
      }
    });
  }

  // ------------------------------------------------------------------ uploads

  /** Once a frame: uploads finished tiles within the budget and frees the least recently drawn over the cap. True when the picture changed. */
  boolean pump() {
    frame++;
    boolean changed = false;
    int n = 0;
    long bytes = 0;
    Done d;
    while (n < UPLOADS && bytes < UPLOAD_BYTES && (d = done.poll()) != null) {
      var node = d.node();
      node.pending = false;
      inFlight--;
      // a tile thrown away while it was being built gets no buffer: nothing would ever free it
      if (nodes.get(key(node.level, node.tx, node.tz)) != node) continue;
      var m = d.mesh();
      if (m == null) {
        node.fails++;
        continue;
      }
      free(node);
      int size = 0;
      if (m.quads() > 0) {
        node.used = frame; // never evicted to make room for itself
        int at = m.quads() <= Math.min(packedQuads, arenaMax) ? place(m.quads()) : -1;
        var data = at >= 0 ? m.data() : VoxelMesh.expand(m);
        size = data.length;
        var buf = MemoryUtil.memAlloc(size);
        try {
          buf.put(data).flip();
          if (at >= 0) {
            node.packed = true;
            node.at = at;
            node.quads = m.quads();
            RenderSystem.getDevice().createCommandEncoder().writeToBuffer(quadBuffer.slice((long) at * VoxelMesh.QUAD_BYTES, size), buf);
          } else node.vb = RenderSystem.getDevice().createBuffer(() -> "noctis atlas voxel tile", GpuBuffer.USAGE_VERTEX, buf);
        } finally {
          MemoryUtil.memFree(buf);
        }
        bytes += size;
      }
      node.first = m.first();
      node.lo = m.lo();
      node.step = m.step();
      node.minY = m.minY();
      node.maxY = m.maxY();
      node.built = d.rev();
      gpuBytes += node.bytes();
      uploaded++;
      uploadedBytes += size;
      n++;
      changed = true;
    }
    if (gpuBytes > gpuCap) {
      var order = new ArrayList<>(nodes.values());
      order.sort(Comparator.comparingLong((Node x) -> x.used));
      for (var x : order) {
        if (gpuBytes <= gpuCap * 9 / 10) break;
        if (x.pending || x.used >= frame - 2) continue;
        free(x);
        nodes.remove(key(x.level, x.tx, x.tz));
        changed = true;
      }
    }
    if (changed) version++;
    return changed;
  }

  long gpuBytes() {
    return gpuBytes;
  }

  int count() {
    return nodes.size();
  }

  String stats() {
    int tris = 0;
    for (var v : visible) tris += v.first[VoxelMesh.FACES] * 2;
    return String.format("voxel tiles %d, drawn %d (%d triangles before face culling), built %d (%.2f ms each on a worker), failed %d, uploaded %d KB, on the card %d KB (shared buffer %d KB)", nodes.size(), visible.size(), tris, builds, builds == 0 ? 0 : buildNanos / 1e6 / builds, failed, uploadedBytes / 1024, gpuBytes / 1024, quadBuffer == null ? 0 : quadBuffer.size() / 1024);
  }

  /** Forgets every tile but keeps the workers. */
  void drop() {
    for (var n : nodes.values()) free(n);
    nodes.clear();
    visible.clear();
    if (quadBuffer != null) quadBuffer.close();
    quadBuffer = null;
    arena = null;
    version++;
  }

  void close() {
    worker.shutdownNow();
    done.clear();
    drop();
  }
}
