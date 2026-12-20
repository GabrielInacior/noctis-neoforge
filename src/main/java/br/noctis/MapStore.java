package br.noctis;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.zip.Deflater;
import java.util.zip.DeflaterOutputStream;
import java.util.zip.InflaterInputStream;

/**
 * The explored terrain of one dimension of one world: chunks of {@link MapSample}s held in regions of 32 by 32 chunks (512 blocks), kept in
 * memory up to a cap and on disk in one file per region (docs/ATLAS.md section 4). No client imports, so the tests run it. The disk work runs
 * on one daemon thread, so a read queued after a write of the same region sees the write.
 *
 * <p>File {@code r.<rx>.<rz>.nmap}: the magic {@code NMAP}, a version byte, the region coordinates, then a deflated body: a 1024 bit mask of the
 * chunks that are present, and for each of them four planes (64 heights as shorts, 64 colour and flag bytes, 64 depth bytes). Planes compress
 * far better than interleaved ints. A file with another magic or version, or any error while reading, is ignored and later replaced.
 */
final class MapStore {
  static final int MAGIC = 0x4e4d4150, VERSION = 1, REGION_CHUNKS = 32, REGION_SHIFT = 5;
  /** Memory counted per chunk: the 64 ints, the array header and its slot in the region. */
  static final int CHUNK_BYTES = MapSample.CHUNK_SAMPLES * 4 + 16 + 8;

  /** A region of 32 by 32 chunks. {@code chunks} holds null for the unexplored; arrays are replaced whole, never edited in place, so a snapshot of the references is safe to read on another thread. */
  static final class Region {
    final int rx, rz;
    final int[][] chunks = new int[REGION_CHUNKS * REGION_CHUNKS][];
    volatile boolean ready;
    volatile int version;
    boolean dirty;
    long touch;
    int count;

    Region(int rx, int rz) {
      this.rx = rx;
      this.rz = rz;
    }
  }

  private final Path dir;
  private final long memCap, diskCap;
  private final Map<Long, Region> regions = new HashMap<>();
  private final ExecutorService io = Executors.newSingleThreadExecutor(r -> {
    var t = new Thread(r, "noctis-atlas-io");
    t.setDaemon(true);
    return t;
  });
  private long clock;
  /** Counters for the benchmark and the tests. */
  volatile long bytesWritten, filesWritten, bytesRead, filesRead, evictions, diskEvictions;
  private final java.util.concurrent.atomic.AtomicInteger pending = new java.util.concurrent.atomic.AtomicInteger();

  MapStore(Path dir, long memCapBytes, long diskCapBytes) {
    this.dir = dir;
    this.memCap = memCapBytes;
    this.diskCap = diskCapBytes;
  }

  static long key(int rx, int rz) {
    return (long) rx << 32 | rz & 0xffffffffL;
  }

  // ------------------------------------------------------------------ chunks

  /** The region of a chunk, started loading from disk when it is not in memory. */
  Region region(int cx, int cz) {
    int rx = cx >> REGION_SHIFT, rz = cz >> REGION_SHIFT;
    long k = key(rx, rz);
    var r = regions.get(k);
    if (r == null) {
      r = new Region(rx, rz);
      regions.put(k, r);
      load(r);
    }
    r.touch = ++clock;
    return r;
  }

  static int slot(int cx, int cz) {
    return (cz & 31) << 5 | (cx & 31);
  }

  /** Stores the samples of a chunk (64 ints, kept by reference: the caller must not edit them after). */
  void put(int cx, int cz, int[] samples) {
    var r = region(cx, cz);
    int s = slot(cx, cz);
    synchronized (r) {
      if (r.chunks[s] == null) r.count++;
      r.chunks[s] = samples;
    }
    r.dirty = true;
    r.version++;
  }

  int[] chunk(int cx, int cz) {
    var r = regions.get(key(cx >> REGION_SHIFT, cz >> REGION_SHIFT));
    if (r == null || !r.ready) return null;
    return r.chunks[slot(cx, cz)];
  }

  /** The sample at lattice coordinates (two blocks to a step; chunk x is {@code lx >> 3}), or 0 for the unexplored. */
  int sample(int lx, int lz) {
    var c = chunk(lx >> 3, lz >> 3);
    return c == null ? 0 : c[(lz & 7) << 3 | (lx & 7)];
  }

  /** True when the chunk is explored. */
  boolean has(int cx, int cz) {
    return chunk(cx, cz) != null;
  }

  /** Sum of the versions of the regions a block of chunks touches, to see whether a tile built from them is stale. */
  long versionOf(int cx0, int cz0, int cx1, int cz1) {
    long v = 0;
    for (int rz = cz0 >> REGION_SHIFT; rz <= cz1 >> REGION_SHIFT; rz++)
      for (int rx = cx0 >> REGION_SHIFT; rx <= cx1 >> REGION_SHIFT; rx++) {
        var r = regions.get(key(rx, rz));
        if (r != null) v += (long) r.version * 31 + (r.ready ? 1 : 0);
      }
    return v;
  }

  int regionCount() {
    return regions.size();
  }

  long chunkCount() {
    long n = 0;
    for (var r : regions.values()) n += r.count;
    return n;
  }

  /** The bytes the region files take on disk now (a directory listing; for diagnostics, not for every frame). */
  long diskBytes() {
    long n = 0;
    try (var list = Files.list(dir)) {
      for (var f : (Iterable<Path>) list::iterator) if (f.getFileName().toString().endsWith(".nmap")) n += Files.size(f);
    } catch (IOException e) {
      return -1;
    }
    return n;
  }

  long memoryBytes() {
    return chunkCount() * CHUNK_BYTES;
  }

  // ------------------------------------------------------------------ memory cap

  /** Writes what changed (when {@code all}, every dirty region; else about one eighth of them, so the cost spreads) and drops the least recently used regions over the cap. Call about once a second. */
  void maintain(boolean all) {
    int n = 0;
    for (var r : regions.values())
      if (r.ready && r.dirty && (all || (r.rx * 31 + r.rz + clock) % 8 == 0)) {
        write(r);
        n++;
      }
    if (memoryBytes() <= memCap) return;
    var order = new ArrayList<>(regions.values());
    order.sort(Comparator.comparingLong((Region r) -> r.touch));
    for (var r : order) {
      if (memoryBytes() <= memCap || regions.size() <= 1) break;
      if (!r.ready) continue;
      if (r.dirty) write(r);
      regions.remove(key(r.rx, r.rz));
      evictions++;
    }
  }

  // ------------------------------------------------------------------ disk

  private Path file(int rx, int rz) {
    return dir.resolve("r." + rx + "." + rz + ".nmap");
  }

  private void load(Region r) {
    var path = file(r.rx, r.rz);
    pending.incrementAndGet();
    io.execute(() -> {
      try {
        if (Files.isRegularFile(path)) {
          byte[] bytes = Files.readAllBytes(path);
          bytesRead += bytes.length;
          filesRead++;
          var got = decode(bytes, r.rx, r.rz);
          if (got != null) {
            synchronized (r) {
              for (int i = 0; i < got.length; i++) if (got[i] != null && r.chunks[i] == null) r.chunks[i] = got[i];
            }
          }
        }
      } catch (IOException | RuntimeException e) {
        // a damaged file is the same as no file
      } finally {
        synchronized (r) {
          int n = 0;
          for (var c : r.chunks) if (c != null) n++;
          r.count = n;
        }
        r.version++;
        r.ready = true;
        pending.decrementAndGet();
      }
    });
  }

  private void write(Region r) {
    r.dirty = false;
    var snap = Arrays.copyOf(r.chunks, r.chunks.length);
    var path = file(r.rx, r.rz);
    int rx = r.rx, rz = r.rz;
    pending.incrementAndGet();
    io.execute(() -> {
      try {
        byte[] bytes = encode(snap, rx, rz);
        Files.createDirectories(dir);
        var tmp = path.resolveSibling(path.getFileName() + ".tmp");
        Files.write(tmp, bytes);
        Files.move(tmp, path, java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        bytesWritten += bytes.length;
        filesWritten++;
        enforceDisk();
      } catch (IOException | RuntimeException e) {
        // the next maintain writes it again when it changes
      } finally {
        pending.decrementAndGet();
      }
    });
  }

  /** The oldest region files go when the directory is over its cap (down to nine tenths of it). Runs on the disk thread. */
  private void enforceDisk() throws IOException {
    long total = 0;
    var files = new ArrayList<Path>();
    try (var s = Files.list(dir)) {
      for (var p : (Iterable<Path>) s::iterator)
        if (p.getFileName().toString().endsWith(".nmap")) {
          files.add(p);
          total += Files.size(p);
        }
    }
    if (total <= diskCap) return;
    files.sort(Comparator.comparingLong(p -> {
      try {
        return Files.getLastModifiedTime(p).toMillis();
      } catch (IOException e) {
        return 0L;
      }
    }));
    for (var p : files) {
      if (total <= diskCap * 9 / 10) break;
      long size = Files.size(p);
      Files.delete(p);
      total -= size;
      diskEvictions++;
    }
  }

  /** Waits for the disk thread to finish what is queued (the tests, and closing the world). */
  void drain() {
    Future<?> f = io.submit(() -> {});
    try {
      f.get(30, java.util.concurrent.TimeUnit.SECONDS);
    } catch (Exception e) {
      // gave up waiting; nothing to do about it
    }
  }

  /** Writes everything and waits. */
  void close() {
    drain(); // a region still loading is ready after this, and gets written too
    for (var r : regions.values()) if (r.ready && r.dirty) write(r);
    drain();
    io.shutdown();
  }

  boolean busy() {
    return pending.get() > 0;
  }

  // ------------------------------------------------------------------ the file format

  static byte[] encode(int[][] chunks, int rx, int rz) throws IOException {
    var out = new ByteArrayOutputStream(1 << 16);
    var head = new DataOutputStream(out);
    head.writeInt(MAGIC);
    head.writeByte(VERSION);
    head.writeInt(rx);
    head.writeInt(rz);
    var def = new Deflater(6);
    var body = new DataOutputStream(new DeflaterOutputStream(out, def, 1 << 14));
    long[] mask = new long[16];
    int n = 0;
    for (int i = 0; i < chunks.length; i++)
      if (chunks[i] != null) {
        mask[i >> 6] |= 1L << (i & 63);
        n++;
      }
    for (long m : mask) body.writeLong(m);
    var plane = new byte[MapSample.CHUNK_SAMPLES * 4];
    for (var c : chunks) {
      if (c == null) continue;
      int p = 0;
      for (int i = 0; i < 64; i++) {
        plane[p++] = (byte) (c[i] & 255);
        plane[p++] = (byte) (c[i] >> 8 & 1 | (c[i] >> 24 & 3) << 1);
      }
      for (int i = 0; i < 64; i++) plane[p++] = (byte) (c[i] >> 9 & 127);
      for (int i = 0; i < 64; i++) plane[p++] = (byte) (c[i] >> 16 & 255);
      body.write(plane);
    }
    body.close();
    def.end();
    return out.toByteArray();
  }

  /** Reads a region file; null for another magic, version or position, or a damaged body. */
  static int[][] decode(byte[] bytes, int rx, int rz) {
    try {
      var in = new DataInputStream(new ByteArrayInputStream(bytes));
      if (in.readInt() != MAGIC || in.readUnsignedByte() != VERSION || in.readInt() != rx || in.readInt() != rz) return null;
      var body = new DataInputStream(new InflaterInputStream(in));
      long[] mask = new long[16];
      for (int i = 0; i < 16; i++) mask[i] = body.readLong();
      var chunks = new int[REGION_CHUNKS * REGION_CHUNKS][];
      var plane = new byte[MapSample.CHUNK_SAMPLES * 4];
      for (int i = 0; i < chunks.length; i++) {
        if ((mask[i >> 6] >> (i & 63) & 1) == 0) continue;
        body.readFully(plane);
        var c = new int[MapSample.CHUNK_SAMPLES];
        for (int j = 0; j < 64; j++) {
          int lo = plane[j * 2] & 255, hi = plane[j * 2 + 1] & 255;
          c[j] = lo | (hi & 1) << 8 | (hi >> 1 & 3) << 24;
          c[j] |= (plane[128 + j] & 127) << 9 | (plane[192 + j] & 255) << 16;
        }
        chunks[i] = c;
      }
      return chunks;
    } catch (IOException | RuntimeException e) {
      return null;
    }
  }
}
