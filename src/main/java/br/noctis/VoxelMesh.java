package br.noctis;

/**
 * Builds the mesh of one tile of the 3D map from chunk summaries (docs/MAP3D.md): a voxel grid at the level of detail, hidden faces culled,
 * faces of the same or nearly the same colour merged (greedy meshing). Pure arithmetic, run on a worker thread.
 *
 * <p>A tile of level L is 64 by 64 cells of {@code 1 << L} blocks, so 4, 8, 16 or 32 chunks a side. A quad is one 64 bit word
 * ({@link #QUAD_BYTES} bytes, little endian) that the vertex shader {@code core/map3dq} unpacks (vertex pulling, like the game's clouds):
 *
 * <pre>
 *  0..2  face          3..8  cell x       9..14 cell z      15..26 cell y (above the mesh's lo)     27..42 colour, RGB565
 *  43    top: in shadow; side: darker foot               44    top: the four corners differ (then du = dv = 1)
 *  61..62 relief of a canopy face ({@link #relief}); sides therefore keep dv - 1 in 51..60
 *  63    canopy leaves (see {@link VoxelChunk#CANOPY}; the alpha byte of an expanded vertex is the face plus one, plus 8)
 *  45..50 du - 1       51..62 dv - 1 (top: 51..56 and the shade of all corners in 57..58); corners differ: 45..52 four 2 bit shades
 * </pre>
 *
 * {@link #expand} is the same unpacking in Java (16 byte {@code POSITION_COLOR} vertices, the fallback when the shader does not compile, and
 * the oracle of the tests). Quads are written grouped by face (top, west, north, east, south) so the renderer draws only the sides the eye
 * can see, with the shared quad index buffer of the game. Bottom faces are never built: the map is looked at from above.
 */
final class VoxelMesh {
  private VoxelMesh() {}

  static final int CELLS = 64, LEVELS = 4, VERTEX_BYTES = 16, QUAD_BYTES = 8;
  /**
   * On the coarse levels, faces whose colours differ by at most this much in every channel (of 0xRRGGBB) are merged into one quad of the first
   * one's colour: less than the shader's grain, on cells that are an average already. The finest level merges equal colours only.
   */
  static final int COARSE_TOLERANCE = 10;

  static int tolerance(int level) {
    return level == 0 ? 0 : COARSE_TOLERANCE;
  }
  static final int TOP = 0, WEST = 1, NORTH = 2, EAST = 3, SOUTH = 4, FACES = 5;
  /** Cells kept around the tile, for culling across the edge and for the shadows. */
  static final int PAD = 8, DIM = CELLS + 2 * PAD;
  private static final int[] LIGHT = {272, 222, 240, 184, 164};
  /** The light of a canopy face by its relief code: level, a little below the crowns round it, deep between them, a crown standing over them. */
  private static final int[] RELIEF = {256, 206, 160, 292};
  /** The tallest tile in cells: side quads keep their height in 10 bits. */
  private static final int MAX_CELLS = 1024;

  /** The chunk summaries by chunk coordinates (null for unexplored). */
  interface Chunks {
    byte[] get(int cx, int cz);
  }

  /** {@code first[f]} to {@code first[f + 1]} are the quads of face f. {@code lo} is the world y of cell 0 and {@code step} the blocks a cell. {@code known} counts the columns with anything in the tile. */
  record Mesh(byte[] data, int[] first, int minY, int maxY, int known, int lo, int step) {
    int quads() {
      return first[FACES];
    }
  }

  static int chunksPerTile(int level) {
    return 4 << level;
  }

  static int tileBlocks(int level) {
    return CELLS << level;
  }

  // ------------------------------------------------------------------ the voxel grid

  /** The cells of a tile: 0 empty, else 0x1000000 | 0xRRGGBB. Index {@code (y * DIM + z) * DIM + x}; cell (PAD, PAD) is the tile's corner. */
  static final class Grid {
    final int lo, h, step;
    final int[] cells;
    /** Sums of the column heights, {@code (DIM + 1)} square, kept only where there is a giant canopy to shade; else null. */
    int[] heights;

    Grid(int lo, int h, int step) {
      this.lo = lo;
      this.h = h;
      this.step = step;
      this.cells = new int[DIM * DIM * Math.max(1, h)];
    }

    int at(int x, int y, int z) {
      if (y < 0) return 0;
      if (y >= h || x < 0 || z < 0 || x >= DIM || z >= DIM) return 0;
      return cells[(y * DIM + z) * DIM + x];
    }
  }

  static Grid grid(Chunks chunks, int level, int tx, int tz) {
    int step = 1 << level, per = chunksPerTile(level), span = 16 / step; // cells per chunk side
    int cx0 = tx * per, cz0 = tz * per;
    int margin = (PAD + span - 1) / span; // chunks of margin that cover the pad
    int[] range = {Integer.MAX_VALUE, Integer.MIN_VALUE};
    var got = new byte[(per + 2 * margin) * (per + 2 * margin)][];
    for (int j = 0; j < per + 2 * margin; j++)
      for (int i = 0; i < per + 2 * margin; i++) {
        var b = chunks.get(cx0 + i - margin, cz0 + j - margin);
        got[j * (per + 2 * margin) + i] = b;
        if (b == null || i < margin || j < margin || i >= margin + per || j >= margin + per) continue;
        range[0] = Math.min(range[0], VoxelChunk.floor(b));
        VoxelChunk.read(b, (x, z, y0, y1, rgb, g) -> range[1] = Math.max(range[1], y1));
      }
    if (range[1] <= range[0]) return null;
    int lo = Math.floorDiv(range[0], step) * step;
    int h = Math.min(MAX_CELLS, (range[1] - lo + step - 1) / step);
    var grid = new Grid(lo, h, step);
    int n = DIM * DIM * h;
    int[] count = step == 1 ? null : new int[n], r = step == 1 ? null : new int[n], g = step == 1 ? null : new int[n], b = step == 1 ? null : new int[n], votes = step == 1 ? null : new int[n], leaves = step == 1 ? null : new int[n];
    var sub = new int[h];
    for (int j = 0; j < per + 2 * margin; j++)
      for (int i = 0; i < per + 2 * margin; i++) {
        var bytes = got[j * (per + 2 * margin) + i];
        if (bytes == null) continue;
        int ox = PAD + (i - margin) * span, oz = PAD + (j - margin) * span;
        if (ox + span <= 0 || oz + span <= 0 || ox >= DIM || oz >= DIM) continue;
        int[] last = {-1, -1, -1}; // the column being summed and the cell range it touched
        VoxelChunk.read(bytes, (x, z, y0, y1, rgb, grounded) -> {
          int gx = ox + x / step, gz = oz + z / step;
          if (gx < 0 || gz < 0 || gx >= DIM || gz >= DIM) return;
          if (grounded) y0 = lo; // solid below the floor of the chunk, down to the bottom of the tile
          y0 = Math.max(y0, lo);
          y1 = Math.min(y1, lo + h * step);
          if (y1 <= y0) return;
          if (step == 1) {
            for (int y = y0; y < y1; y++) grid.cells[((y - lo) * DIM + gz) * DIM + gx] = VoxelChunk.SOLID | rgb; // (with its canopy flag)
            return;
          }
          int column = z << 4 | x;
          if (last[0] >= 0 && last[0] != column) flush(last, sub, ox, oz, step, r, g, b, votes, leaves);
          if (last[0] != column) {
            last[0] = column;
            last[1] = h;
            last[2] = 0;
          }
          for (int y = (y0 - lo) / step; y <= (y1 - 1 - lo) / step; y++) {
            int over = Math.min(y1, lo + (y + 1) * step) - Math.max(y0, lo + y * step);
            count[(y * DIM + gz) * DIM + gx] += over;
            sub[y] = VoxelChunk.SOLID | rgb; // the higher run wins: the colour one sees from above
            last[1] = Math.min(last[1], y);
            last[2] = Math.max(last[2], y + 1);
          }
        });
        if (step > 1 && last[0] >= 0) flush(last, sub, ox, oz, step, r, g, b, votes, leaves);
      }
    if (step > 1) {
      // a little under a quarter, so that a wall or a tower one block thick is still there two levels out
      int need = Math.max(2, step * step * step * 3 / 16);
      for (int c = 0; c < n; c++)
        if (count[c] >= need && votes[c] > 0) grid.cells[c] = VoxelChunk.SOLID | (leaves[c] * 2 >= votes[c] ? VoxelChunk.CANOPY : 0) | r[c] / votes[c] << 16 | g[c] / votes[c] << 8 | b[c] / votes[c];
    }
    boolean canopy = false;
    for (int c = 0; c < n && !canopy; c++) canopy = (grid.cells[c] & VoxelChunk.CANOPY) != 0;
    if (canopy) grid.heights = heights(grid);
    return grid;
  }

  private static int[] heights(Grid grid) {
    var sum = new int[(DIM + 1) * (DIM + 1)];
    for (int z = 0; z < DIM; z++)
      for (int x = 0; x < DIM; x++) {
        int y = grid.h - 1;
        while (y >= 0 && grid.cells[(y * DIM + z) * DIM + x] == 0) y--;
        sum[(z + 1) * (DIM + 1) + x + 1] = y + 1 + sum[z * (DIM + 1) + x + 1] + sum[(z + 1) * (DIM + 1) + x] - sum[z * (DIM + 1) + x];
      }
    return sum;
  }

  /**
   * How a canopy cell stands against the columns about eight blocks round it: 0 level with them, 1 below, 2 deep down between crowns, 3 above.
   * It gives each giant tree its own shape where the colours alone run into one another.
   */
  static int relief(Grid grid, int x, int y, int z) {
    int r = Math.max(2, 8 / grid.step);
    int x0 = Math.max(0, x - r), z0 = Math.max(0, z - r), x1 = Math.min(DIM, x + r + 1), z1 = Math.min(DIM, z + r + 1), w = DIM + 1;
    var s = grid.heights;
    int mean = (s[z1 * w + x1] - s[z0 * w + x1] - s[z1 * w + x0] + s[z0 * w + x0]) / ((x1 - x0) * (z1 - z0));
    int below = (mean - (y + 1)) * grid.step;
    return below > 14 ? 2 : below > 5 ? 1 : below < -5 ? 3 : 0;
  }

  private static void flush(int[] last, int[] sub, int ox, int oz, int step, int[] r, int[] g, int[] b, int[] votes, int[] leaves) {
    int x = last[0] & 15, z = last[0] >> 4, gx = ox + x / step, gz = oz + z / step;
    for (int y = last[1]; y < last[2]; y++) {
      int v = sub[y];
      if (v == 0) continue;
      int c = (y * DIM + gz) * DIM + gx;
      r[c] += v >> 16 & 255;
      g[c] += v >> 8 & 255;
      b[c] += v & 255;
      votes[c]++;
      if ((v & VoxelChunk.CANOPY) != 0) leaves[c]++;
      sub[y] = 0;
    }
    last[0] = -1;
  }

  // ------------------------------------------------------------------ faces

  static Mesh build(Chunks chunks, int level, int tx, int tz) {
    return build(chunks, level, tx, tz, tolerance(level));
  }

  static Mesh build(Chunks chunks, int level, int tx, int tz, int tolerance) {
    var grid = grid(chunks, level, tx, tz);
    int[] first = new int[FACES + 1];
    if (grid == null) return new Mesh(new byte[0], first, 0, 0, 0, 0, 1);
    var sink = new Sink();
    int step = grid.step, h = grid.h;
    int known = 0, minY = Integer.MAX_VALUE, maxY = Integer.MIN_VALUE;
    var mask = new int[CELLS * Math.max(CELLS, h)];
    // ---- tops, one horizontal slice at a time
    var has = new boolean[CELLS * CELLS];
    for (int y = 0; y < h; y++) {
      boolean any = false;
      java.util.Arrays.fill(mask, 0, CELLS * CELLS, 0);
      for (int z = 0; z < CELLS; z++)
        for (int x = 0; x < CELLS; x++) {
          int v = grid.at(x + PAD, y, z + PAD);
          if (v == 0) continue;
          has[z * CELLS + x] = true;
          if (grid.at(x + PAD, y + 1, z + PAD) != 0) continue;
          int gx = x + PAD, gz = z + PAD, ay = y + 1;
          // corner shading splits faces, so only the finest tiles have it, and only where a wall or two neighbours meet the corner
          int ao = level > 0 ? 0 : ao(grid, gx, ay, gz, -1, -1) | ao(grid, gx, ay, gz, 1, -1) << 2 | ao(grid, gx, ay, gz, 1, 1) << 4 | ao(grid, gx, ay, gz, -1, 1) << 6;
          int shadow = 0;
          if (level < 2)
            for (int k = 1; k <= PAD && y + k < h; k++)
              if (grid.at(gx - k, y + k, gz - k) != 0) {
                shadow = 1;
                break;
              }
          mask[z * CELLS + x] = leafKey(grid, v, gx, y, gz) | 1 << 25 | shadow << 24 | ao << 16 | VoxelChunk.rgb565(v & VoxelChunk.RGB);
          any = true;
        }
      if (!any) continue;
      int wy = grid.lo + (y + 1) * step;
      minY = Math.min(minY, wy);
      maxY = Math.max(maxY, wy);
      int cy = y;
      merge(mask, CELLS, CELLS, (key, u, v, du, dv) -> {
        int ao = key >> 16 & 255;
        boolean corners = ao != (ao & 3) * 0x55;
        long q = head(TOP, u, v, cy, key & 0xffff) | (long) (key >> 24 & 1) << 43 | canopyBits(key);
        if (corners) q |= 1L << 44 | (long) ao << 45;
        else q |= (long) (du - 1) << 45 | (long) (dv - 1) << 51 | (long) (ao & 3) << 57;
        sink.add(q);
      }, true, tolerance);
    }
    for (boolean b : has) if (b) known++;
    first[1] = sink.quads;
    // ---- sides: for each direction, one vertical slice at a time
    for (int face = WEST; face <= SOUTH; face++) {
      boolean alongX = face == WEST || face == EAST; // the slice is a plane of constant x
      int out = face == WEST || face == NORTH ? -1 : 1;
      for (int s = 0; s < CELLS; s++) {
        java.util.Arrays.fill(mask, 0, CELLS * h, 0);
        boolean any = false;
        for (int y = 0; y < h; y++)
          for (int u = 0; u < CELLS; u++) {
            int gx = PAD + (alongX ? s : u), gz = PAD + (alongX ? u : s);
            int v = grid.at(gx, y, gz);
            if (v == 0) continue;
            int nx = gx + (alongX ? out : 0), nz = gz + (alongX ? 0 : out);
            if (grid.at(nx, y, nz) != 0) continue;
            int foot = y > 0 && grid.at(nx, y - 1, nz) != 0 ? 1 : 0;
            mask[y * CELLS + u] = leafKey(grid, v, gx, y, gz) | 1 << 25 | foot << 16 | VoxelChunk.rgb565(v & VoxelChunk.RGB);
            any = true;
          }
        if (!any) continue;
        int f = face, slice = s;
        int[] low = {Integer.MAX_VALUE};
        merge(mask, CELLS, h, (key, u, y, du, dy) -> {
          low[0] = Math.min(low[0], grid.lo + y * step);
          sink.add(head(f, alongX ? slice : u, alongX ? u : slice, y, key & 0xffff) | (long) (key >> 16 & 1) << 43 | (long) (du - 1) << 45 | (long) (dy - 1) << 51 | canopyBits(key));
        }, false, tolerance);
        minY = Math.min(minY, low[0]);
      }
      first[face + 1] = sink.quads;
    }
    if (minY == Integer.MAX_VALUE) minY = maxY = 0;
    return new Mesh(java.util.Arrays.copyOf(sink.data, sink.quads * QUAD_BYTES), first, minY, maxY, known, grid.lo, step);
  }

  private static int ao(Grid g, int x, int y, int z, int dx, int dz) {
    boolean a = g.at(x + dx, y, z) != 0, b = g.at(x, y, z + dz) != 0;
    if (a && b) return 3;
    return (a ? 1 : 0) + (b ? 1 : 0) + (g.at(x + dx, y, z + dz) != 0 ? 1 : 0);
  }

  /** The canopy flag (bit 26) and relief (bits 27, 28) of a face as the mask keeps them: faces that differ in either never merge. */
  private static int leafKey(Grid grid, int cell, int x, int y, int z) {
    return (cell & VoxelChunk.CANOPY) == 0 ? 0 : VoxelChunk.CANOPY | relief(grid, x, y, z) << 27;
  }

  private static long canopyBits(int key) {
    return (long) (key >>> 27 & 3) << 61 | (long) (key >>> 26 & 1) << 63;
  }

  private static long head(int face, int x, int z, int y, int rgb565) {
    return face | (long) x << 3 | (long) z << 9 | (long) y << 15 | (long) rgb565 << 27;
  }

  private static int shade(int rgb, int light, int ao) {
    return MapSample.lit(0xff000000 | rgb, light * (256 - ao * 26) >> 8);
  }

  private interface Emit {
    void quad(int key, int u, int v, int du, int dv);
  }

  /**
   * Greedy merge of the non-zero keys of a {@code w} by {@code h} mask: cells join a quad when their flags are equal and their colour (the low
   * 16 bits, RGB565) is within {@code tolerance} of the quad's first cell. With {@code tops}, a key whose four corner shades differ is left as
   * single cells.
   */
  private static void merge(int[] mask, int w, int h, Emit emit, boolean tops, int tolerance) {
    for (int v = 0; v < h; v++)
      for (int u = 0; u < w; ) {
        int key = mask[v * w + u];
        if (key == 0) {
          u++;
          continue;
        }
        int ao = key >> 16 & 255;
        boolean single = tops && ao != (ao & 3) * 0x55;
        int du = 1, dv = 1;
        if (!single) {
          while (u + du < w && alike(mask[v * w + u + du], key, tolerance)) du++;
          grow:
          while (v + dv < h) {
            for (int k = 0; k < du; k++) if (!alike(mask[(v + dv) * w + u + k], key, tolerance)) break grow;
            dv++;
          }
        }
        emit.quad(key, u, v, du, dv);
        for (int y = 0; y < dv; y++) java.util.Arrays.fill(mask, (v + y) * w + u, (v + y) * w + u + du, 0);
        u += du;
      }
  }

  static boolean alike(int a, int b, int tolerance) {
    if (a == b) return true;
    if (tolerance == 0 || a == 0 || (a ^ b) >>> 16 != 0) return false;
    int x = VoxelChunk.rgb888(a & 0xffff), y = VoxelChunk.rgb888(b & 0xffff);
    return Math.abs((x >> 16 & 255) - (y >> 16 & 255)) <= tolerance && Math.abs((x >> 8 & 255) - (y >> 8 & 255)) <= tolerance && Math.abs((x & 255) - (y & 255)) <= tolerance;
  }

  private static final class Sink {
    byte[] data = new byte[1 << 14];
    int quads;

    void add(long q) {
      int o = quads * QUAD_BYTES;
      if (o + QUAD_BYTES > data.length) data = java.util.Arrays.copyOf(data, data.length * 2);
      LE.set(data, o, q);
      quads++;
    }
  }

  private static final java.lang.invoke.VarHandle LE = java.lang.invoke.MethodHandles.byteArrayViewVarHandle(long[].class, java.nio.ByteOrder.LITTLE_ENDIAN);

  static long quad(Mesh m, int i) {
    return (long) LE.get(m.data(), i * QUAD_BYTES);
  }

  /**
   * The vertices of a mesh as {@code POSITION_COLOR}: 4 a quad, x and z relative to the tile's corner, y in world blocks, the alpha byte the
   * face plus one. Exactly what {@code core/map3dq} computes for each vertex.
   */
  static byte[] expand(Mesh m) {
    var out = java.nio.ByteBuffer.allocate(m.quads() * 4 * VERTEX_BYTES).order(java.nio.ByteOrder.nativeOrder());
    int step = m.step();
    for (int i = 0; i < m.quads(); i++) {
      long q = quad(m, i);
      int face = (int) q & 7, cx = (int) (q >>> 3) & 63, cz = (int) (q >>> 9) & 63, cy = (int) (q >>> 15) & 4095;
      int c = VoxelChunk.rgb888((int) (q >>> 27) & 0xffff), flag = (int) (q >>> 43) & 1, leaf = (int) (q >>> 63) * 8, relief = RELIEF[(int) (q >>> 61) & 3];
      if (face == TOP) {
        boolean corners = (q >>> 44 & 1) != 0;
        int du = corners ? 1 : ((int) (q >>> 45) & 63) + 1, dv = corners ? 1 : ((int) (q >>> 51) & 63) + 1;
        int ao = corners ? (int) (q >>> 45) & 255 : ((int) (q >>> 57) & 3) * 0x55;
        int light = (flag != 0 ? 212 : LIGHT[TOP]) * relief >> 8;
        float x0 = cx * step, x1 = (cx + du) * step, z0 = cz * step, z1 = (cz + dv) * step, y = m.lo() + (cy + 1) * step;
        put(out, x0, y, z0, shade(c, light, ao & 3), leaf);
        put(out, x0, y, z1, shade(c, light, ao >> 6 & 3), leaf);
        put(out, x1, y, z1, shade(c, light, ao >> 4 & 3), leaf);
        put(out, x1, y, z0, shade(c, light, ao >> 2 & 3), leaf);
        continue;
      }
      int du = ((int) (q >>> 45) & 63) + 1, dy = ((int) (q >>> 51) & 1023) + 1;
      int top = shade(c, LIGHT[face] * relief >> 8, 0), foot = shade(c, LIGHT[face] * relief >> 8, flag != 0 ? 2 : 0);
      float y0 = m.lo() + cy * step, y1 = m.lo() + (cy + dy) * step;
      boolean alongX = face == WEST || face == EAST;
      float plane = ((alongX ? cx : cz) + (face == EAST || face == SOUTH ? 1 : 0)) * step;
      float a = (alongX ? cz : cx) * step, b = a + du * step;
      if (alongX) {
        put(out, plane, y1, a, top, face + leaf);
        put(out, plane, y0, a, foot, face + leaf);
        put(out, plane, y0, b, foot, face + leaf);
        put(out, plane, y1, b, top, face + leaf);
      } else {
        put(out, a, y1, plane, top, face + leaf);
        put(out, a, y0, plane, foot, face + leaf);
        put(out, b, y0, plane, foot, face + leaf);
        put(out, b, y1, plane, top, face + leaf);
      }
    }
    return out.array();
  }

  private static void put(java.nio.ByteBuffer out, float x, float y, float z, int argb, int face) {
    out.putFloat(x).putFloat(y).putFloat(z).put((byte) (argb >> 16)).put((byte) (argb >> 8)).put((byte) argb).put((byte) (face + 1));
  }
}
