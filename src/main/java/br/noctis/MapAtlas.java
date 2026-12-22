package br.noctis;

import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.event.level.ChunkEvent;

/**
 * Collects the terrain the player has seen (docs/ATLAS.md section 4). Chunks the client loads or drops are queued, and a small budget of them is
 * read each tick into {@link MapSample}s and handed to the {@link MapStore} of their dimension. When nothing opens the map, this is all that
 * runs: about 15 microseconds a chunk, 1 ms of budget a tick at most, and a second of idle time costs a handful of comparisons.
 */
@EventBusSubscriber(modid = "noctis", value = Dist.CLIENT)
final class MapAtlas {
  private MapAtlas() {}

  /** Largest wait line; the oldest are dropped, since a chunk seen again will be queued again. */
  static final int QUEUE_MAX = 4096;
  /** Time spent reading chunks in one tick, in nanoseconds. */
  static final long BUDGET_NANOS = 1_000_000L;

  private static final ArrayDeque<LevelChunk> queue = new ArrayDeque<>();
  private static final Map<String, MapStore> stores = new HashMap<>();
  private static String world = "";
  private static Level worldLevel;
  private static String worldName = "";
  private static int sweep;
  /** Counters for the benchmark and the debug command. */
  static volatile long chunksRead, nanosRead, chunksDropped;

  @SubscribeEvent
  static void load(ChunkEvent.Load e) {
    if (e.getLevel().isClientSide() && e.getChunk() instanceof LevelChunk c) offer(c);
  }

  @SubscribeEvent
  static void unload(ChunkEvent.Unload e) {
    if (e.getLevel().isClientSide() && e.getChunk() instanceof LevelChunk c) offer(c);
  }

  private static void offer(LevelChunk c) {
    if (Atlas.dim(c.getLevel()) == Atlas.HALL) return;
    VoxelAtlas.offer(c);
    if (queue.size() >= QUEUE_MAX) {
      queue.pollFirst();
      chunksDropped++;
    }
    queue.addLast(c);
  }

  @SubscribeEvent
  static void tick(ClientTickEvent.Post e) {
    step(Minecraft.getInstance());
  }

  /** One tick of work: the chunks in the queue within the budget, and a sweep every second. With nothing queued, two comparisons. */
  static void step(Minecraft mc) {
    if (mc.level == null || mc.player == null) return;
    VoxelAtlas.step(mc);
    if (!queue.isEmpty()) {
      long t0 = System.nanoTime();
      int done = 0;
      while (!queue.isEmpty() && (done == 0 || System.nanoTime() - t0 < BUDGET_NANOS)) {
        var c = queue.pollFirst();
        long t = System.nanoTime();
        int[] s = MapCapture.sample(c, mc.player.getBlockY());
        nanosRead += System.nanoTime() - t;
        chunksRead++;
        done++;
        if (s != null) store(c.getLevel()).put(c.getPos().x(), c.getPos().z(), s);
      }
    }
    if (++sweep >= 20) {
      sweep = 0;
      int d = Atlas.dim(mc.level);
      if (d >= 0 && d < Atlas.DIMS) {
        var at = MapScreen.LAST_AT[d];
        if (at == null) MapScreen.LAST_AT[d] = at = new double[2];
        at[0] = mc.player.getX();
        at[1] = mc.player.getZ();
      }
      for (var s : stores.values()) s.maintain(false);
    }
  }

  @SubscribeEvent
  static void out(ClientPlayerNetworkEvent.LoggingOut e) {
    close();
  }

  /** Writes every dirty region and forgets the stores (leaving a world). */
  static void close() {
    queue.clear();
    VoxelAtlas.close();
    for (var s : stores.values()) s.close();
    stores.clear();
    world = "";
    worldLevel = null;
  }

  /** The store of a dimension of the world being played, created on first use. */
  static MapStore store(Level level) {
    return store(level.dimension().identifier().toString());
  }

  /** The store of a dimension by its id ("minecraft:overworld"), for the tabs of the map. */
  static MapStore store(String dimId) {
    var mc = Minecraft.getInstance();
    if (mc.level != worldLevel) {
      worldLevel = mc.level;
      worldName = worldId(mc);
    }
    String w = worldName;
    if (!w.equals(world)) {
      for (var s : stores.values()) s.close();
      stores.clear();
      world = w;
    }
    String dim = dimId.replace(':', '_');
    var s = stores.get(dim);
    if (s == null) {
      Path dir = mc.gameDirectory.toPath().resolve("noctis").resolve("atlas").resolve(w).resolve(dim);
      s = new MapStore(dir, AtlasConfig.cacheMb() * 1024L * 1024L, AtlasConfig.diskMb() * 1024L * 1024L);
      stores.put(dim, s);
    }
    return s;
  }

  /** A folder name for the world: the save folder in single player, the address of the server otherwise. */
  static String worldId(Minecraft mc) {
    String id;
    var server = mc.getSingleplayerServer();
    if (server != null) {
      var root = server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
      id = "sp_" + (root.getFileName() == null ? "world" : root.getFileName().toString());
    } else {
      var cur = mc.getCurrentServer();
      id = "mp_" + (cur == null ? "unknown" : cur.ip);
    }
    return id.replaceAll("[^A-Za-z0-9._-]", "_");
  }

  /** The store of the dimension the player is in, or null outside a world. */
  static MapStore current() {
    var mc = Minecraft.getInstance();
    return mc.level == null ? null : store(mc.level);
  }

  static int queued() {
    return queue.size();
  }

  static String summary() {
    long n = chunksRead;
    return String.format("chunks read %d (%.1f us each), queued %d, dropped %d, stores %d", n, n == 0 ? 0 : nanosRead / 1000.0 / n, queue.size(), chunksDropped, stores.size());
  }
}
