package br.noctis;

/**
 * Builds the mesh of one tile of the 3D map from chunk summaries (docs/MAP3D.md): a voxel grid at the level of detail, hidden faces culled,
 * equal faces merged (greedy meshing). Pure arithmetic, run on a worker thread.
 *
 * <p>A tile of level L is 64 by 64 cells of {@code 1 << L} blocks, so 4, 8, 16 or 32 chunks a side. Vertices are {@code POSITION_COLOR}
 * (16 bytes), x and z relative to the tile's corner, y in world blocks; the alpha byte says which face it is (for the shader's grain). Quads
 * are written grouped by face (top, west, north, east, south) so the renderer draws only the sides the eye can see, with the shared quad index
 * buffer of the game. Bottom faces are never built: the map is looked at from above.
 */
final class VoxelMesh {
  private VoxelMesh() {}

  static final int CELLS = 64, LEVELS = 4, VERTEX_BYTES = 16;
  static final int TOP = 0, WEST = 1, NORTH = 2, EAST = 3, SOUTH = 4, FACES = 5;
  /** Cells kept around the tile, for culling across the edge and for the shadows. */
  static final int PAD = 8, DIM = CELLS + 2 * PAD;
  private static final int[] LIGHT = {272, 222, 240, 184, 164};

  /** The chunk summaries by chunk coordinates (null for unexplored). */
  interface Chunks {
    byte[] get(int cx, int cz);
  }

  /** {@code first[f]} to {@code first[f + 1]} are the quads of face f. {@code known} counts the columns with anything in the tile. */
  record Mesh(byte[] vb, int[] first, int minY, int maxY, int known) {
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
    int h = (range[1] - lo + step - 1) / step;
    var grid = new Grid(lo, h, step);
    int n = DIM * DIM * h;
    int[] count = step == 1 ? null : new int[n], r = step == 1 ? null : new int[n], g = step == 1 ? null : new int[n], b = step == 1 ? null : new int[n], votes = step == 1 ? null : new int[n];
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
            for (int y = y0; y < y1; y++) grid.cells[((y - lo) * DIM + gz) * DIM + gx] = VoxelChunk.SOLID | rgb;
            return;
          }
          int column = z << 4 | x;
          if (last[0] >= 0 && last[0] != column) flush(last, sub, ox, oz, step, r, g, b, votes);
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
        if (step > 1 && last[0] >= 0) flush(last, sub, ox, oz, step, r, g, b, votes);
      }
    if (step > 1) {
      // a little under a quarter, so that a wall or a tower one block thick is still there two levels out
      int need = Math.max(2, step * step * step * 3 / 16);
      for (int c = 0; c < n; c++)
        if (count[c] >= need && votes[c] > 0) grid.cells[c] = VoxelChunk.SOLID | r[c] / votes[c] << 16 | g[c] / votes[c] << 8 | b[c] / votes[c];
    }
    return grid;
  }

  private static void flush(int[] last, int[] sub, int ox, int oz, int step, int[] r, int[] g, int[] b, int[] votes) {
    int x = last[0] & 15, z = last[0] >> 4, gx = ox + x / step, gz = oz + z / step;
    for (int y = last[1]; y < last[2]; y++) {
      int v = sub[y];
      if (v == 0) continue;
      int c = (y * DIM + gz) * DIM + gx;
      r[c] += v >> 16 & 255;
      g[c] += v >> 8 & 255;
      b[c] += v & 255;
      votes[c]++;
      sub[y] = 0;
    }
    last[0] = -1;
  }

  // ------------------------------------------------------------------ faces

  static Mesh build(Chunks chunks, int level, int tx, int tz) {
    var grid = grid(chunks, level, tx, tz);
    int[] first = new int[FACES + 1];
    if (grid == null) return new Mesh(new byte[0], first, 0, 0, 0);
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
          mask[z * CELLS + x] = 1 << 25 | shadow << 24 | ao << 16 | VoxelChunk.rgb565(v & VoxelChunk.RGB);
          any = true;
        }
      if (!any) continue;
      int wy = grid.lo + (y + 1) * step;
      minY = Math.min(minY, wy);
      maxY = Math.max(maxY, wy);
      merge(mask, CELLS, CELLS, (key, u, v, du, dv) -> {
        int ao = key >> 16 & 255;
        int c = VoxelChunk.rgb888(key & 0xffff);
        int light = (key >> 24 & 1) != 0 ? 212 : LIGHT[TOP];
        float x0 = u * step, x1 = (u + du) * step, z0 = v * step, z1 = (v + dv) * step;
        sink.quad(x0, wy, z0, shade(c, light, ao & 3), x0, wy, z1, shade(c, light, ao >> 6 & 3), x1, wy, z1, shade(c, light, ao >> 4 & 3), x1, wy, z0, shade(c, light, ao >> 2 & 3), TOP);
      }, true);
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
            mask[y * CELLS + u] = 1 << 25 | foot << 16 | VoxelChunk.rgb565(v & VoxelChunk.RGB);
            any = true;
          }
        if (!any) continue;
        float plane = (s + (out > 0 ? 1 : 0)) * step;
        int f = face;
        int[] low = {Integer.MAX_VALUE};
        merge(mask, CELLS, h, (key, u, y, du, dy) -> {
          int c = VoxelChunk.rgb888(key & 0xffff);
          int top = shade(c, LIGHT[f], 0), foot = shade(c, LIGHT[f], (key >> 16 & 1) != 0 ? 2 : 0);
          float y0 = grid.lo + y * step, y1 = grid.lo + (y + dy) * step, a = u * step, b = (u + du) * step;
          low[0] = Math.min(low[0], (int) y0);
          if (alongX) sink.quad(plane, y1, a, top, plane, y0, a, foot, plane, y0, b, foot, plane, y1, b, top, f);
          else sink.quad(a, y1, plane, top, a, y0, plane, foot, b, y0, plane, foot, b, y1, plane, top, f);
        }, false);
        minY = Math.min(minY, low[0]);
      }
      first[face + 1] = sink.quads;
    }
    if (minY == Integer.MAX_VALUE) minY = maxY = 0;
    return new Mesh(java.util.Arrays.copyOf(sink.vb, sink.quads * 4 * VERTEX_BYTES), first, minY, maxY, known);
  }

  private static int ao(Grid g, int x, int y, int z, int dx, int dz) {
    boolean a = g.at(x + dx, y, z) != 0, b = g.at(x, y, z + dz) != 0;
    if (a && b) return 3;
    return (a ? 1 : 0) + (b ? 1 : 0) + (g.at(x + dx, y, z + dz) != 0 ? 1 : 0);
  }

  private static int shade(int rgb, int light, int ao) {
    return MapSample.lit(0xff000000 | rgb, light * (256 - ao * 26) >> 8);
  }

  private interface Emit {
    void quad(int key, int u, int v, int du, int dv);
  }

  /** Greedy merge of equal non-zero keys of a {@code w} by {@code h} mask. With {@code tops}, a key whose four corner shades differ is left as single cells. */
  private static void merge(int[] mask, int w, int h, Emit emit, boolean tops) {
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
          while (u + du < w && mask[v * w + u + du] == key) du++;
          grow:
          while (v + dv < h) {
            for (int k = 0; k < du; k++) if (mask[(v + dv) * w + u + k] != key) break grow;
            dv++;
          }
        }
        emit.quad(key, u, v, du, dv);
        for (int y = 0; y < dv; y++) java.util.Arrays.fill(mask, (v + y) * w + u, (v + y) * w + u + du, 0);
        u += du;
      }
  }

  private static final class Sink {
    byte[] vb = new byte[1 << 16];
    java.nio.ByteBuffer buf = java.nio.ByteBuffer.wrap(vb).order(java.nio.ByteOrder.nativeOrder());
    int quads;

    void quad(float ax, float ay, float az, int ac, float bx, float by, float bz, int bc, float cx, float cy, float cz, int cc, float dx, float dy, float dz, int dc, int face) {
      int o = quads * 4 * VERTEX_BYTES;
      if (o + 4 * VERTEX_BYTES > vb.length) {
        vb = java.util.Arrays.copyOf(vb, vb.length * 2);
        buf = java.nio.ByteBuffer.wrap(vb).order(java.nio.ByteOrder.nativeOrder());
      }
      v(o, ax, ay, az, ac, face);
      v(o + VERTEX_BYTES, bx, by, bz, bc, face);
      v(o + 2 * VERTEX_BYTES, cx, cy, cz, cc, face);
      v(o + 3 * VERTEX_BYTES, dx, dy, dz, dc, face);
      quads++;
    }

    private void v(int o, float x, float y, float z, int argb, int face) {
      buf.putFloat(o, x).putFloat(o + 4, y).putFloat(o + 8, z);
      vb[o + 12] = (byte) (argb >> 16);
      vb[o + 13] = (byte) (argb >> 8);
      vb[o + 14] = (byte) argb;
      vb[o + 15] = (byte) (face + 1);
    }
  }
}
