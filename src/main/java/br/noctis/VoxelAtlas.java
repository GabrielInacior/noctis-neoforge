package br.noctis;

import java.nio.file.Path;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.status.ChunkStatus;

/**
 * Collects the 3D picture of the chunks the client has (docs/MAP3D.md). Only chunks the server sent are read, so the map never holds more
 * than the player could see. Chunks are snapshotted on the client thread within a time budget, summarised on one worker thread and stored
 * in a {@link VoxelStore} per dimension. Player building is picked up by looking again at the chunks round the player, one at a time.
 */
final class VoxelAtlas {
  private VoxelAtlas() {}

  static final long BUDGET_NANOS = 1_000_000L;
  static final int QUEUE_MAX = 4096, IN_FLIGHT = 48;

  private record Result(VoxelStore store, int cx, int cz, byte[] data) {}

  private static final LinkedHashMap<Long, LevelChunk> queue = new LinkedHashMap<>();
  private static final Map<String, VoxelStore> stores = new HashMap<>();
  private static final ConcurrentLinkedQueue<Result> results = new ConcurrentLinkedQueue<>();
  private static final AtomicInteger inFlight = new AtomicInteger();
  private static ExecutorService worker;
  private static String world = "";
  private static int ticks, near, far;
  /** Counters for the benchmark and docs/MAP3D.md. */
  static volatile long snapshots, snapshotNanos, summaries, summaryNanos, summaryBytes, changed, failed;

  static void offer(LevelChunk c) {
    if (!AtlasConfig.voxels() || Atlas.dim(c.getLevel()) == Atlas.HALL) return;
    var key = MapStore.key(c.getPos().x(), c.getPos().z());
    queue.remove(key);
    queue.put(key, c);
    if (queue.size() > QUEUE_MAX) queue.remove(queue.keySet().iterator().next());
  }

  static void step(Minecraft mc) {
    apply();
    if (!(mc.level instanceof ClientLevel level) || mc.player == null || !AtlasConfig.voxels()) return;
    ticks++;
    if (ticks % 3 == 0) look(mc, level, 1, near++);
    if (ticks % 4 == 0) look(mc, level, 6, far++);
    long t0 = System.nanoTime();
    var it = queue.values().iterator();
    while (it.hasNext() && inFlight.get() < IN_FLIGHT && System.nanoTime() - t0 < BUDGET_NANOS) {
      var c = it.next();
      it.remove();
      if (c.getLevel() == level) capture(level, c, mc.player.getBlockY());
    }
    if (ticks % 20 == 0) for (var s : stores.values()) s.maintain(false);
  }

  /** Queues every chunk round the player again, when the map opens: what changed out of arm's reach shows at once. */
  static void refresh(Minecraft mc) {
    if (mc.level instanceof ClientLevel level && mc.player != null && AtlasConfig.voxels()) for (int i = 0; i < 13 * 13; i++) look(mc, level, 6, i);
  }

  /** Queues one chunk of the square of this radius round the player, a different one each call. */
  private static void look(Minecraft mc, ClientLevel level, int radius, int turn) {
    int side = radius * 2 + 1, i = Math.floorMod(turn, side * side);
    int cx = (mc.player.getBlockX() >> 4) - radius + i % side, cz = (mc.player.getBlockZ() >> 4) - radius + i / side;
    if (level.getChunkSource().getChunk(cx, cz, ChunkStatus.FULL, false) instanceof LevelChunk c) offer(c);
  }

  private static void capture(ClientLevel level, LevelChunk chunk, int refY) {
    long t0 = System.nanoTime();
    var snap = VoxelCapture.snapshot(chunk, refY);
    if (snap == null) return;
    var paint = VoxelColors.paint(level, chunk.getPos().x(), chunk.getPos().z(), Math.max(level.getMinY(), Math.min(refY, level.getMaxY())));
    snapshotNanos += System.nanoTime() - t0;
    snapshots++;
    var store = store(level);
    int cx = chunk.getPos().x(), cz = chunk.getPos().z();
    store.region(cx, cz);
    inFlight.incrementAndGet();
    worker().execute(() -> {
      try {
        long t = System.nanoTime();
        var data = snap.summarise(paint);
        summaryNanos += System.nanoTime() - t;
        summaries++;
        if (data != null) {
          summaryBytes += data.length;
          results.add(new Result(store, cx, cz, data));
        }
      } catch (RuntimeException e) {
        failed++;
      } finally {
        inFlight.decrementAndGet();
      }
    });
  }

  private static ExecutorService worker() {
    if (worker == null)
      worker = Executors.newSingleThreadExecutor(r -> {
        var t = new Thread(r, "noctis-atlas-voxel");
        t.setDaemon(true);
        t.setPriority(Thread.NORM_PRIORITY - 1);
        return t;
      });
    return worker;
  }

  private static void apply() {
    Result r;
    int n = 0;
    while (n < 16 && (r = results.poll()) != null) {
      if (stores.containsValue(r.store()) && r.store().put(r.cx(), r.cz(), r.data())) changed++;
      n++;
    }
  }

  static void close() {
    queue.clear();
    if (worker != null) {
      worker.shutdown();
      try {
        worker.awaitTermination(5, java.util.concurrent.TimeUnit.SECONDS);
      } catch (InterruptedException e) {
        Thread.currentThread().interrupt();
      }
      worker = null;
    }
    while (!results.isEmpty()) apply();
    for (var s : stores.values()) s.close();
    stores.clear();
    world = "";
  }

  static VoxelStore store(Level level) {
    return store(level.dimension().identifier().toString());
  }

  static VoxelStore store(String dimId) {
    var mc = Minecraft.getInstance();
    String w = MapAtlas.worldId(mc);
    if (!w.equals(world)) {
      for (var s : stores.values()) s.close();
      stores.clear();
      world = w;
    }
    String dim = dimId.replace(':', '_');
    var s = stores.get(dim);
    if (s == null) {
      Path dir = mc.gameDirectory.toPath().resolve("noctis").resolve("atlas").resolve(w).resolve(dim);
      s = new VoxelStore(dir, AtlasConfig.cacheMb() * 1024L * 1024L, AtlasConfig.diskMb() * 1024L * 1024L);
      stores.put(dim, s);
    }
    return s;
  }

  static boolean idle() {
    return queue.isEmpty() && inFlight.get() == 0 && results.isEmpty();
  }

  static String summary() {
    long s = snapshots, m = summaries;
    return String.format("voxel: snapshots %d (%.1f us each on the client thread), summaries %d (%.1f us each on the worker, %d bytes each), changed %d, failed %d, queued %d", s, s == 0 ? 0 : snapshotNanos / 1000.0 / s, m, m == 0 ? 0 : summaryNanos / 1000.0 / m, m == 0 ? 0 : summaryBytes / m, changed, failed, queue.size());
  }
}
