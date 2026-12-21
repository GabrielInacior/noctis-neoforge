package br.noctis;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

/**
 * The baked structure miniatures of the world map (docs/ATLAS.md section 13): the reader of {@code assets/noctis/atlas/minis.bin} that
 * {@code tools/atlas_minis.py} writes. Pure data, no client imports, so a GameTest runs it. Each miniature is a grid of cells of {@code c} by {@code c}
 * blocks; a cell is up to four stacked runs (empty space, wall, roof, spire) (a top height in blocks above the plane the miniature stands on, a map colour id, a flag for a run
 * narrower than its cell: a spire). A run whose colour is {@link #GAP} is empty space under what is above it.
 */
final class MiniData {
  private MiniData() {}

  static final int GAP = 63;
  static final int MAX_RUNS = 4;

  /**
   * One miniature. {@code start[k]} to {@code start[k + 1]} index the runs of cell {@code k} (cell {@code j * cols + i}) in {@code top} (heights, blocks), {@code color} (map
   * colour id) and {@code narrow}. {@code anchorX} and {@code anchorZ} are blocks from the north west corner: the point the structure's rotation turns about. {@code ground} is the template
   * layer the miniature stands on. {@code surface} is set when the server's height applies (the others stand on the relief).
   */
  record Mini(String id, boolean surface, int c, int cols, int rows, int anchorX, int anchorZ, int ground, int[] start, byte[] top, byte[] color, boolean[] narrow, int maxHeight, int cells,
      int blockColor, int blockHeight, int slot) {
    /** Number of runs of a cell. */
    int runs(int cell) {
      return start[cell + 1] - start[cell];
    }

    /** Blocks of the long side. */
    int extent() {
      return Math.max(cols, rows) * c;
    }

    /** The height of a run in blocks. */
    int top(int run) {
      return top[run] & 255;
    }

    int color(int run) {
      return color[run] & 63;
    }

    /** The height of the cell's highest run, 0 for an empty cell. */
    int cellTop(int cell) {
      int n = runs(cell);
      return n == 0 ? 0 : top(start[cell + 1] - 1);
    }

    /** Whether the cell has empty space under its first solid run. */
    boolean hasGap(int cell) {
      return runs(cell) > 0 && color(start[cell]) == GAP;
    }
  }

  /** Everything the file holds, by id ("noctis:vesper_castle", "minecraft:village_plains"). */
  record Library(Map<String, Mini> byId) {
    static final Library EMPTY = new Library(Map.of());

    Mini get(String id) {
      return byId.get(id);
    }

    /** The miniature of a place's structure id, which may or may not carry its namespace: this mod's own first, then vanilla. */
    Mini find(String id) {
      if (id == null) return null;
      if (id.indexOf(':') >= 0) return byId.get(id);
      var m = byId.get("noctis:" + id);
      return m != null ? m : byId.get("minecraft:" + id);
    }

    int size() {
      return byId.size();
    }
  }

  /** Reads the file. Throws IllegalArgumentException on anything wrong (the caller keeps the map without models then). */
  static Library parse(byte[] data) {
    var b = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
    try {
      if (data.length < 7 || b.get() != 'N' || b.get() != 'M' || b.get() != 'I' || b.get() != 'N') throw new IllegalArgumentException("magic");
      int version = b.get() & 255, count = b.getShort() & 0xffff;
      if (version != 1) throw new IllegalArgumentException("version " + version);
      var map = new HashMap<String, Mini>();
      for (int n = 0; n < count; n++) {
        int len = b.get() & 255;
        var raw = new byte[len];
        b.get(raw);
        String id = new String(raw, StandardCharsets.US_ASCII);
        int flags = b.get() & 255, c = b.get() & 255, cols = b.get() & 255, rows = b.get() & 255, ax = b.getShort() & 0xffff, az = b.getShort() & 0xffff, g = b.getShort();
        if (c < 1 || cols < 1 || rows < 1 || cols > 64 || rows > 64) throw new IllegalArgumentException("size of " + id);
        int cells = cols * rows;
        int[] start = new int[cells + 1];
        // the runs: at most three a cell
        byte[] top = new byte[cells * MAX_RUNS], color = new byte[cells * MAX_RUNS];
        boolean[] narrow = new boolean[cells * MAX_RUNS];
        int k = 0, maxH = 0, filled = 0;
        var votes = new int[64];
        long hsum = 0;
        for (int cell = 0; cell < cells; cell++) {
          start[cell] = k;
          int runs = b.get() & 255;
          if (runs > MAX_RUNS) throw new IllegalArgumentException("runs of " + id);
          int last = 0;
          for (int r = 0; r < runs; r++) {
            int h = b.get() & 255, cc = b.get() & 255;
            if (h <= last) throw new IllegalArgumentException("height order of " + id);
            top[k] = (byte) h;
            color[k] = (byte) (cc & 63);
            narrow[k] = (cc & 0x80) != 0;
            last = h;
            k++;
          }
          if (runs > 0) {
            filled++;
            maxH = Math.max(maxH, last);
            hsum += last;
            int cc = color[k - 1] & 63;
            if (cc != GAP) votes[cc]++;
          }
        }
        start[cells] = k;
        int best = 11, bv = -1;
        for (int i = 0; i < 64; i++) if (votes[i] > bv) {
          bv = votes[i];
          best = i;
        }
        int mean = filled == 0 ? 2 : (int) Math.max(2, hsum / filled);
        map.put(id, new Mini(id, (flags & 1) != 0, c, cols, rows, ax, az, g, start, java.util.Arrays.copyOf(top, k), java.util.Arrays.copyOf(color, k), java.util.Arrays.copyOf(narrow, k), maxH, filled, best, mean, n));
      }
      if (b.hasRemaining()) throw new IllegalArgumentException("trailing bytes");
      return new Library(map);
    } catch (java.nio.BufferUnderflowException e) {
      throw new IllegalArgumentException("truncated");
    }
  }
}
