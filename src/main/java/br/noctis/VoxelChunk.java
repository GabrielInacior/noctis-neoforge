package br.noctis;

/**
 * The summary the 3D world map keeps of one explored chunk (docs/MAP3D.md): for each of its 256 columns, the list of solid runs seen from
 * outside, each with its colour, so walls, towers, roofs, overhangs, bridges and hollow shapes survive. Pure arithmetic (no client imports,
 * no world), so a GameTest runs all of it.
 *
 * <p>What is hidden stays hidden: an air cell is kept as air only when it is open to the sky, or reachable from open air in at most
 * {@link #REACH} steps (a porch, the space under a bridge, the mouth of a cave as far as one can see into it). Every other pocket (caves,
 * closed rooms) is filled in, so the map never shows what the player could not see from outside.
 *
 * <p>Encoding (bytes, big endian): floor (short), flags (byte, bit 0 "solid continues below the floor"), palette size (byte), the palette in
 * RGB565, then 256 columns (z * 16 + x), each a run count (byte) and runs of (y0 short, y1 short exclusive, palette index byte), heights
 * relative to the floor, bottom up. The top bit of a run's y0 marks a canopy (leaves of a giant forest, see {@link #CANOPY}).
 */
final class VoxelChunk {
  private VoxelChunk() {}

  /** Cell values of a {@link Source}: empty, a solid block, or a thin cover that only repaints the block under it (a snow layer). The low 24 bits are the colour. */
  static final int SOLID = 1 << 24, PAINT = 1 << 25, RGB = 0xffffff;
  /** A leaf of a forest whose crowns run into one another (the Limiar): the mesh shades it by its height. Also the flag a read run carries above its colour. */
  static final int CANOPY = 1 << 26;
  /** Steps from open air a hollow may be deep and still be kept. */
  static final int REACH = 6;
  /** In a dimension with a roof, the cut plane opens on connected caverns, so the reach is much longer. */
  static final int REACH_ROOFED = 96;
  /** Blocks kept under the lowest ground of the chunk, and the most kept under its highest ground. */
  static final int FLOOR_MARGIN = 6, FLOOR_DEPTH = 96, MAX_SPAN = 400;
  static final int GROUNDED = 1;

  /** What the summariser reads: one chunk, local x and z from 0 to 15, world y. */
  interface Source {
    /** The highest y holding anything in this column (below the cut in a roofed dimension), or {@link Integer#MIN_VALUE} for an empty column. */
    int top(int x, int z);

    /** The highest y of the ground (leaves do not count), or {@link Integer#MIN_VALUE}. */
    int ground(int x, int z);

    int cell(int x, int y, int z);
  }

  /** The bytes of one chunk, or null when it is all empty. {@code roofed} dimensions treat the chunk edge as open; {@code islands} dimensions have no floor to continue into. */
  static byte[] summarise(Source src, int minY, boolean roofed, boolean islands) {
    int[] top = new int[256], ground = new int[256];
    int hi = Integer.MIN_VALUE, lowGround = Integer.MAX_VALUE, highGround = Integer.MIN_VALUE;
    for (int z = 0; z < 16; z++)
      for (int x = 0; x < 16; x++) {
        int i = z << 4 | x;
        top[i] = src.top(x, z);
        ground[i] = src.ground(x, z);
        if (top[i] != Integer.MIN_VALUE) hi = Math.max(hi, top[i]);
        if (ground[i] != Integer.MIN_VALUE) {
          lowGround = Math.min(lowGround, ground[i]);
          highGround = Math.max(highGround, ground[i]);
        }
      }
    if (hi == Integer.MIN_VALUE) return null;
    int floor;
    if (islands) floor = minY;
    else {
      if (lowGround == Integer.MAX_VALUE) lowGround = highGround = minY;
      floor = Math.max(minY, Math.max(lowGround - FLOOR_MARGIN, highGround - FLOOR_DEPTH));
    }
    int h = Math.clamp(hi + 1 - floor, 1, MAX_SPAN);
    int[] cells = new int[256 * h];
    for (int i = 0; i < 256; i++) {
      if (top[i] == Integer.MIN_VALUE) continue;
      int to = Math.min(h - 1, top[i] - floor);
      for (int y = 0; y <= to; y++) {
        int c = src.cell(i & 15, floor + y, i >> 4);
        if ((c & SOLID) != 0) cells[y * 256 + i] = c & (SOLID | CANOPY | RGB);
        else if ((c & PAINT) != 0 && y > 0 && cells[(y - 1) * 256 + i] != 0) cells[(y - 1) * 256 + i] = SOLID | c & RGB;
      }
    }
    fillHidden(cells, h, top, floor, roofed, islands);
    return encode(cells, h, floor, islands ? 0 : GROUNDED, ground);
  }

  /** Marks the air open to the sky or near it, and fills every other air cell with the colour of the solid above it. */
  private static void fillHidden(int[] cells, int h, int[] top, int floor, boolean roofed, boolean islands) {
    int n = 256 * h;
    byte[] dist = new byte[n]; // 0 not reached, else 1 + steps from the open sky
    int[] queue = new int[n];
    int tail = 0;
    int reach = roofed ? REACH_ROOFED : REACH;
    for (int i = 0; i < 256; i++) {
      int open = top[i] == Integer.MIN_VALUE ? 0 : Math.max(0, top[i] - floor + 1);
      for (int y = open; y < h; y++) {
        dist[y * 256 + i] = 1;
        queue[tail++] = y * 256 + i;
      }
    }
    if (roofed)
      for (int y = 0; y < h; y++)
        for (int i = 0; i < 256; i++) {
          int x = i & 15, z = i >> 4, c = y * 256 + i;
          if ((x == 0 || x == 15 || z == 0 || z == 15) && cells[c] == 0 && dist[c] == 0) {
            dist[c] = 1;
            queue[tail++] = c;
          }
        }
    // under a floating island is open void, as far in as it goes: filled like a cave it stood on a column that is not there
    if (islands)
      for (int i = 0; i < 256; i++)
        if (cells[i] == 0 && dist[i] == 0) {
          dist[i] = 1;
          queue[tail++] = i;
        }
    for (int head = 0; head < tail; head++) {
      int c = queue[head], d = dist[c] & 255;
      if (d > reach) continue;
      int i = c & 255, y = c >> 8, x = i & 15, z = i >> 4;
      for (int f = 0; f < 6; f++) {
        int nc = switch (f) {
          case 0 -> x > 0 ? c - 1 : -1;
          case 1 -> x < 15 ? c + 1 : -1;
          case 2 -> z > 0 ? c - 16 : -1;
          case 3 -> z < 15 ? c + 16 : -1;
          case 4 -> y > 0 ? c - 256 : -1;
          default -> y < h - 1 ? c + 256 : -1;
        };
        if (nc >= 0 && cells[nc] == 0 && dist[nc] == 0) {
          dist[nc] = (byte) (islands ? 1 : d + 1);
          queue[tail++] = nc;
        }
      }
    }
    for (int i = 0; i < 256; i++) {
      int above = 0;
      for (int y = h - 1; y >= 0; y--) {
        int c = y * 256 + i;
        if (cells[c] != 0) above = cells[c];
        else if (dist[c] == 0 && above != 0) cells[c] = above;
      }
    }
  }

  private static byte[] encode(int[] cells, int h, int floor, int flags, int[] ground) {
    // cells nobody can see take the colour of the run they sit in, so that the runs stay few
    var palette = new it.unimi.dsi.fastutil.ints.Int2IntOpenHashMap();
    palette.defaultReturnValue(-1);
    int[] colors = new int[255];
    int used = 0;
    var out = new byte[4 + 510 + 256 * (1 + 5 * 8)];
    int[] column = new int[h];
    var body = new java.io.ByteArrayOutputStream(4096);
    for (int i = 0; i < 256; i++) {
      int x = i & 15, z = i >> 4;
      boolean edge = x == 0 || x == 15 || z == 0 || z == 15;
      int last = 0;
      for (int y = 0; y < h; y++) {
        int c = y * 256 + i;
        int v = cells[c];
        if (v == 0) {
          column[y] = 0;
          last = 0;
          continue;
        }
        boolean seen = y == h - 1 || cells[c + 256] == 0
            || (x > 0 && cells[c - 1] == 0) || (x < 15 && cells[c + 1] == 0) || (z > 0 && cells[c - 16] == 0) || (z < 15 && cells[c + 16] == 0)
            || edge && floor + y >= ground[i] - 12;
        int leaf = (v & CANOPY) != 0 ? 1 << 17 : 0;
        int col = seen ? rgb565(v & RGB) + 1 | leaf : 0;
        if (col == 0) col = last; // hidden: continue the run below (or wait for the first seen cell above)
        column[y] = col == 0 ? -1 : col;
        if (col != 0 && seen) {
          last = col;
          for (int b = y - 1; b >= 0 && column[b] == -1; b--) column[b] = col;
        }
      }
      for (int y = 0; y < h; y++) if (column[y] == -1) column[y] = rgb565(cells[y * 256 + i] & RGB) + 1 | ((cells[y * 256 + i] & CANOPY) != 0 ? 1 << 17 : 0);
      int count = 0;
      int at = 0;
      var runs = new byte[255 * 5];
      for (int y = 0; y < h && count < 255; ) {
        int v = column[y];
        if (v == 0) {
          y++;
          continue;
        }
        int e = y + 1;
        while (e < h && column[e] == v) e++;
        int color = (v & 0x1ffff) - 1;
        int idx = palette.get(color);
        if (idx < 0) {
          if (used < 255) {
            idx = used;
            colors[used++] = color;
            palette.put(color, idx);
          } else idx = nearest(colors, color);
        }
        runs[at++] = (byte) (y >> 8 | v >> 10 & 0x80);
        runs[at++] = (byte) y;
        runs[at++] = (byte) (e >> 8);
        runs[at++] = (byte) e;
        runs[at++] = (byte) idx;
        count++;
        y = e;
      }
      body.write(count);
      body.write(runs, 0, at);
    }
    byte[] tail = body.toByteArray();
    out = new byte[4 + used * 2 + tail.length];
    out[0] = (byte) (floor >> 8);
    out[1] = (byte) floor;
    out[2] = (byte) flags;
    out[3] = (byte) used;
    for (int i = 0; i < used; i++) {
      out[4 + i * 2] = (byte) (colors[i] >> 8);
      out[5 + i * 2] = (byte) colors[i];
    }
    System.arraycopy(tail, 0, out, 4 + used * 2, tail.length);
    return out;
  }

  private static int nearest(int[] colors, int c) {
    int best = 0, bd = Integer.MAX_VALUE;
    for (int i = 0; i < colors.length; i++) {
      int d = dist2(rgb888(colors[i]), rgb888(c));
      if (d < bd) {
        bd = d;
        best = i;
      }
    }
    return best;
  }

  private static int dist2(int a, int b) {
    int r = (a >> 16 & 255) - (b >> 16 & 255), g = (a >> 8 & 255) - (b >> 8 & 255), bl = (a & 255) - (b & 255);
    return r * r + g * g + bl * bl;
  }

  static int rgb565(int rgb) {
    return (rgb >> 8 & 0xf800) | (rgb >> 5 & 0x07e0) | (rgb >> 3 & 0x1f);
  }

  static int rgb888(int c) {
    int r = c >> 11 & 31, g = c >> 5 & 63, b = c & 31;
    return (r << 3 | r >> 2) << 16 | (g << 2 | g >> 4) << 8 | (b << 3 | b >> 2);
  }

  // ------------------------------------------------------------------ reading

  /** Receives the runs of a chunk: column (x, z), world heights [y0, y1), colour 0xRRGGBB (plus {@link #CANOPY} for leaves of a giant forest), and whether it continues below (the lowest run of a grounded column). */
  interface Runs {
    void run(int x, int z, int y0, int y1, int rgb, boolean grounded);
  }

  static int floor(byte[] b) {
    return (short) ((b[0] & 255) << 8 | b[1] & 255);
  }

  static void read(byte[] b, Runs out) {
    int floor = floor(b), flags = b[2], used = b[3] & 255;
    int p = 4 + used * 2;
    for (int i = 0; i < 256; i++) {
      int n = b[p++] & 255;
      for (int k = 0; k < n; k++, p += 5) {
        int y0 = (b[p] & 127) << 8 | b[p + 1] & 255, leaf = (b[p] & 128) != 0 ? CANOPY : 0, y1 = (b[p + 2] & 255) << 8 | b[p + 3] & 255, idx = b[p + 4] & 255;
        int c = (b[4 + idx * 2] & 255) << 8 | b[5 + idx * 2] & 255;
        out.run(i & 15, i >> 4, floor + y0, floor + y1, rgb888(c) | leaf, k == 0 && y0 == 0 && (flags & GROUNDED) != 0);
      }
    }
  }

  /** The top (exclusive) of each column, {@link Short#MIN_VALUE} for an empty one. Also checks that the bytes are whole (throws otherwise). */
  static short[] tops(byte[] b) {
    var t = new short[256];
    java.util.Arrays.fill(t, Short.MIN_VALUE);
    read(b, (x, z, y0, y1, rgb, g) -> t[z << 4 | x] = (short) Math.max(t[z << 4 | x], y1));
    return t;
  }
}
