package br.noctis;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

/**
 * The baked structure miniatures of the world map (docs/ATLAS.md section 13): the reader of {@code assets/noctis/atlas/minis.bin} that
 * {@code tools/atlas_minis.py} writes. Pure data, no client imports, so a GameTest runs it. Each miniature is a grid of cells of {@code c} by {@code c}
 * blocks; a cell is up to {@link #MAX_RUNS} stacked runs (empty space, wall, roof, a thin wall or ridge or tower standing on them): a top height in blocks above the plane the miniature
 * stands on, a map colour id, and the bounds of the run inside its cell (fifteenths of the cell, x0 x1 z0 z1), so a one block wall is drawn as a one block wall and not
 * as a cell wide pillar. A run whose colour is {@link #GAP} is empty space under what is above it.
 */
final class MiniData {
  private MiniData() {}

  static final int GAP = 63;
  static final int MAX_RUNS = 6;
  /** The widest miniature in cells (tools/atlas_minis.py MAX_COLS). */
  static final int MAX_COLS = 24;
  /** The bounds of a run that fills its cell. */
  static final char FULL_BOX = (char) 0xf0f0;
  static final int VERSION = 2;

  /**
   * One miniature. {@code start[k]} to {@code start[k + 1]} index the runs of cell {@code k} (cell {@code j * cols + i}) in {@code top} (heights, blocks), {@code color} (map
   * colour id) and {@code box} (the bounds of the run in its cell, see {@link #x0}). {@code anchorX} and {@code anchorZ} are blocks from the north west corner: the point the structure's rotation turns about. {@code ground} is the template
   * layer the miniature stands on. {@code surface} is set when the server's height applies (the others stand on the relief).
   */
  record Mini(String id, boolean surface, int c, int cols, int rows, int anchorX, int anchorZ, int ground, int[] start, byte[] top, byte[] color, char[] box, int maxHeight, int cells,
      int blockColor, int blockHeight, int slot) {
    /** Number of runs of a cell. */
    int runs(int cell) {
      return start[cell + 1] - start[cell];
    }

    /** Blocks of the long side. */
    int extent() {
      return Math.max(cols, rows) * c;
    }

    /** Bounds of a run inside its cell, in fifteenths of the cell: x0, x1, z0, z1 (a full run is 0, 15, 0, 15). */
    static int x0(char b) {
      return b & 15;
    }

    static int x1(char b) {
      return b >> 4 & 15;
    }

    static int z0(char b) {
      return b >> 8 & 15;
    }

    static int z1(char b) {
      return b >> 12 & 15;
    }

    /** Whether a run fills its cell. */
    static boolean full(char b) {
      return b == FULL_BOX;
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
      if (version != VERSION) throw new IllegalArgumentException("version " + version);
      var map = new HashMap<String, Mini>();
      for (int n = 0; n < count; n++) {
        int len = b.get() & 255;
        var raw = new byte[len];
        b.get(raw);
        String id = new String(raw, StandardCharsets.US_ASCII);
        int flags = b.get() & 255, c = b.get() & 255, cols = b.get() & 255, rows = b.get() & 255, ax = b.getShort() & 0xffff, az = b.getShort() & 0xffff, g = b.getShort();
        if (c < 1 || cols < 1 || rows < 1 || cols > 64 || rows > 64 || c > 15) throw new IllegalArgumentException("size of " + id);
        int cells = cols * rows;
        int[] start = new int[cells + 1];
        // the runs: at most MAX_RUNS a cell
        byte[] top = new byte[cells * MAX_RUNS], color = new byte[cells * MAX_RUNS];
        char[] box = new char[cells * MAX_RUNS];
        int k = 0, maxH = 0, filled = 0;
        var votes = new int[64];
        long hsum = 0;
        for (int cell = 0; cell < cells; cell++) {
          start[cell] = k;
          int runs = b.get() & 255;
          if (runs > MAX_RUNS) throw new IllegalArgumentException("runs of " + id);
          int last = 0;
          for (int r = 0; r < runs; r++) {
            int h = b.get() & 255, cc = b.get() & 255, bv = b.getShort() & 0xffff;
            if (h <= last) throw new IllegalArgumentException("height order of " + id);
            if ((bv & 15) >= (bv >> 4 & 15) || (bv >> 8 & 15) >= (bv >> 12 & 15)) throw new IllegalArgumentException("bounds of " + id);
            top[k] = (byte) h;
            color[k] = (byte) (cc & 63);
            box[k] = (char) bv;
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
        map.put(id, new Mini(id, (flags & 1) != 0, c, cols, rows, ax, az, g, start, java.util.Arrays.copyOf(top, k), java.util.Arrays.copyOf(color, k), java.util.Arrays.copyOf(box, k), maxH, filled, best, mean, n));
      }
      if (b.hasRemaining()) throw new IllegalArgumentException("trailing bytes");
      return new Library(map);
    } catch (java.nio.BufferUnderflowException e) {
      throw new IllegalArgumentException("truncated");
    }
  }
}
