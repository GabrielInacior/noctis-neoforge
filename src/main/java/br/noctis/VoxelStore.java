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
import java.util.zip.Deflater;
import java.util.zip.DeflaterOutputStream;
import java.util.zip.InflaterInputStream;

/**
 * The {@link VoxelChunk} summaries of one dimension of one world (docs/MAP3D.md): regions of 32 by 32 chunks, in memory up to a cap and on
 * disk in one deflated file per region, the oldest files going first over the disk cap. Used from the client thread; disk work runs on one
 * daemon thread. Chunk arrays are replaced whole and never edited, so their references may be read on a mesh thread. No client imports.
 *
 * <p>File {@code r.<rx>.<rz>.nvox}: magic {@code NVOX}, version, region coordinates, then deflated: chunk count, and per chunk its slot (short),
 * length (int) and bytes. A file with another magic or version, or any damage, is ignored and later replaced.
 */
final class VoxelStore {
  static final int MAGIC = 0x4e564f58, VERSION = 1;

  static final class Region {
    final int rx, rz;
    final byte[][] chunks = new byte[1024][];
    final short[][] tops = new short[1024][];
    final long[] revs = new long[1024];
    volatile boolean ready;
    boolean dirty;
    long touch;
    int count;
    long bytes;

    Region(int rx, int rz) {
      this.rx = rx;
      this.rz = rz;
    }
  }

  private final Path dir;
  private final long memCap, diskCap;
  private final Map<Long, Region> regions = new HashMap<>();
  private final ExecutorService io = Executors.newSingleThreadExecutor(r -> {
    var t = new Thread(r, "noctis-atlas-voxel-io");
    t.setDaemon(true);
    return t;
  });
  /** Every change gets the next number, so "has anything under this tile changed" is a maximum over its chunks. Loads bump it from the disk thread. */
  private final java.util.concurrent.atomic.AtomicLong rev = new java.util.concurrent.atomic.AtomicLong();
  private long clock;
  volatile long bytesWritten, filesWritten, evictions, diskEvictions;

  VoxelStore(Path dir, long memCapBytes, long diskCapBytes) {
    this.dir = dir;
    this.memCap = memCapBytes;
    this.diskCap = diskCapBytes;
  }

  Region region(int cx, int cz) {
    int rx = cx >> 5, rz = cz >> 5;
    long k = MapStore.key(rx, rz);
    var r = regions.get(k);
    if (r == null) {
      r = new Region(rx, rz);
      regions.put(k, r);
      load(r);
    }
    r.touch = ++clock;
    return r;
  }

  /** Stores the summary of a chunk; returns false when it is the same as before. The array is kept by reference. */
  boolean put(int cx, int cz, byte[] data) {
    var r = region(cx, cz);
    int s = MapStore.slot(cx, cz);
    var t = VoxelChunk.tops(data);
    synchronized (r) {
      var old = r.chunks[s];
      if (old != null && Arrays.equals(old, data)) return false;
      if (old == null) r.count++;
      r.bytes += data.length - (old == null ? 0 : old.length);
      r.chunks[s] = data;
      r.tops[s] = t;
      r.revs[s] = rev.incrementAndGet();
      r.dirty = true;
    }
    return true;
  }

  /** The bytes of a chunk, or null. Does not start a load: see {@link #region}. */
  byte[] chunk(int cx, int cz) {
    var r = regions.get(MapStore.key(cx >> 5, cz >> 5));
    if (r == null) return null;
    synchronized (r) {
      return r.chunks[MapStore.slot(cx, cz)];
    }
  }

  /** The top of the column at these blocks (exclusive), or {@link Integer#MIN_VALUE}. */
  int top(int x, int z) {
    var r = regions.get(MapStore.key(x >> 9, z >> 9));
    if (r == null) return Integer.MIN_VALUE;
    var t = r.tops[MapStore.slot(x >> 4, z >> 4)];
    if (t == null) return Integer.MIN_VALUE;
    short v = t[(z & 15) << 4 | (x & 15)];
    return v == Short.MIN_VALUE ? Integer.MIN_VALUE : v;
  }

  /** The number of the latest change anywhere in the store: while it stands still, no tile needs another look. */
  long revision() {
    return rev.get();
  }

  /** The newest change among {@code n} by {@code n} chunks from (cx0, cz0); 0 when none of them is known. */
  long revision(int cx0, int cz0, int n) {
    long v = 0;
    for (int rz = cz0 >> 5; rz <= (cz0 + n - 1) >> 5; rz++)
      for (int rx = cx0 >> 5; rx <= (cx0 + n - 1) >> 5; rx++) {
        var r = regions.get(MapStore.key(rx, rz));
        if (r == null || r.count == 0) continue;
        int x0 = Math.max(0, cx0 - (rx << 5)), x1 = Math.min(32, cx0 + n - (rx << 5));
        int z0 = Math.max(0, cz0 - (rz << 5)), z1 = Math.min(32, cz0 + n - (rz << 5));
        for (int z = z0; z < z1; z++) for (int x = x0; x < x1; x++) v = Math.max(v, r.revs[z << 5 | x]);
      }
    return v;
  }

  /** True when every region under these chunks has been read from disk (asks for the missing ones). */
  boolean ready(int cx0, int cz0, int n) {
    boolean all = true;
    for (int rz = cz0 >> 5; rz <= (cz0 + n - 1) >> 5; rz++)
      for (int rx = cx0 >> 5; rx <= (cx0 + n - 1) >> 5; rx++) all &= region(rx << 5, rz << 5).ready;
    return all;
  }

  long chunkCount() {
    long n = 0;
    for (var r : regions.values()) n += r.count;
    return n;
  }

  long memoryBytes() {
    long n = 0;
    for (var r : regions.values()) n += r.bytes + r.count * 540L;
    return n;
  }

  long diskBytes() {
    long n = 0;
    try (var list = Files.list(dir)) {
      for (var f : (Iterable<Path>) list::iterator) if (f.getFileName().toString().endsWith(".nvox")) n += Files.size(f);
    } catch (IOException e) {
      return -1;
    }
    return n;
  }

  /** Writes what changed (all of it, or about an eighth of the regions) and drops the least recently used regions over the memory cap. */
  void maintain(boolean all) {
    clock++;
    for (var r : regions.values()) if (r.ready && r.dirty && (all || Math.floorMod(r.rx * 31 + r.rz + clock, 8) == 0)) write(r);
    long mem = memoryBytes();
    if (mem <= memCap) return;
    var order = new ArrayList<>(regions.values());
    order.sort(Comparator.comparingLong((Region r) -> r.touch));
    for (var r : order) {
      if (mem <= memCap || regions.size() <= 1) break;
      if (!r.ready) continue;
      if (r.dirty) write(r);
      mem -= r.bytes + r.count * 540L;
      regions.remove(MapStore.key(r.rx, r.rz));
      evictions++;
    }
  }

  private Path file(int rx, int rz) {
    return dir.resolve("r." + rx + "." + rz + ".nvox");
  }

  private void load(Region r) {
    var path = file(r.rx, r.rz);
    io.execute(() -> {
      try {
        if (Files.isRegularFile(path)) {
          var got = decode(Files.readAllBytes(path), r.rx, r.rz);
          if (got != null)
            for (int i = 0; i < 1024; i++) {
              if (got[i] == null) continue;
              var t = VoxelChunk.tops(got[i]);
              synchronized (r) {
                if (r.chunks[i] != null) continue; // captured while the file was on its way
                r.chunks[i] = got[i];
                r.tops[i] = t;
                r.bytes += got[i].length;
                r.count++;
                r.revs[i] = rev.incrementAndGet();
              }
            }
        }
      } catch (IOException | RuntimeException e) {
        // a damaged file is the same as no file
      } finally {
        r.ready = true;
      }
    });
  }

  private void write(Region r) {
    byte[][] snap;
    synchronized (r) {
      r.dirty = false;
      snap = Arrays.copyOf(r.chunks, 1024);
    }
    var path = file(r.rx, r.rz);
    int rx = r.rx, rz = r.rz;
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
      }
    });
  }

  private void enforceDisk() throws IOException {
    long total = 0;
    var files = new ArrayList<Path>();
    try (var s = Files.list(dir)) {
      for (var p : (Iterable<Path>) s::iterator)
        if (p.getFileName().toString().endsWith(".nvox")) {
          files.add(p);
          total += Files.size(p);
        }
    }
    if (total <= diskCap) return;
    files.sort(Comparator.comparingLong(p -> p.toFile().lastModified()));
    for (var p : files) {
      if (total <= diskCap * 9 / 10) break;
      long size = Files.size(p);
      Files.delete(p);
      total -= size;
      diskEvictions++;
    }
  }

  void drain() {
    try {
      io.submit(() -> {}).get(30, java.util.concurrent.TimeUnit.SECONDS);
    } catch (Exception e) {
      // gave up waiting; nothing to do about it
    }
  }

  void close() {
    drain();
    for (var r : regions.values()) if (r.ready && r.dirty) write(r);
    drain();
    io.shutdown();
  }

  static byte[] encode(byte[][] chunks, int rx, int rz) throws IOException {
    var out = new ByteArrayOutputStream(1 << 16);
    var head = new DataOutputStream(out);
    head.writeInt(MAGIC);
    head.writeByte(VERSION);
    head.writeInt(rx);
    head.writeInt(rz);
    var def = new Deflater(6);
    var body = new DataOutputStream(new DeflaterOutputStream(out, def, 1 << 14));
    int n = 0;
    for (var c : chunks) if (c != null) n++;
    body.writeInt(n);
    for (int i = 0; i < chunks.length; i++) {
      if (chunks[i] == null) continue;
      body.writeShort(i);
      body.writeInt(chunks[i].length);
      body.write(chunks[i]);
    }
    body.close();
    def.end();
    return out.toByteArray();
  }

  static byte[][] decode(byte[] bytes, int rx, int rz) {
    try {
      var in = new DataInputStream(new ByteArrayInputStream(bytes));
      if (in.readInt() != MAGIC || in.readUnsignedByte() != VERSION || in.readInt() != rx || in.readInt() != rz) return null;
      var body = new DataInputStream(new InflaterInputStream(in));
      int n = body.readInt();
      if (n < 0 || n > 1024) return null;
      var chunks = new byte[1024][];
      for (int i = 0; i < n; i++) {
        int slot = body.readUnsignedShort(), len = body.readInt();
        if (slot >= 1024 || len < 4 || len > 1 << 19) return null;
        chunks[slot] = body.readNBytes(len);
        if (chunks[slot].length != len) return null;
        VoxelChunk.tops(chunks[slot]); // throws on a damaged chunk
      }
      return chunks;
    } catch (IOException | RuntimeException e) {
      return null;
    }
  }
}
