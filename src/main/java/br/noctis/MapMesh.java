package br.noctis;

import java.util.function.IntBinaryOperator;

/**
 * Builds the relief of one map tile (docs/ATLAS.md section 4): pure arithmetic on the lattice of {@link MapSample}s, no client imports, run on a
 * worker thread. A tile is 8 by 8 chunks (128 blocks), 64 by 64 lattice cells; the level of detail {@code step} is how many lattice cells
 * (two blocks each) make one cell of the mesh: 1, 2, 4 or 8. The mesh is an indexed heightfield with one colour per vertex and the light baked
 * into it (a fixed light from the north west, so no shader and no normals go to the card), flat water at the surface, fog for what is
 * unexplored, and a skirt around the edge that hides the cracks between tiles of different detail.
 *
 * <p>Vertex layout is the vanilla POSITION_COLOR format, 16 bytes: three floats (world x, height in blocks, world z: the picture moves the camera, so no per-tile transform is needed) and four colour
 * bytes. Indices are shorts.
 */
final class MapMesh {
  private MapMesh() {}

  static final int TILE_CHUNKS = 8, TILE_CELLS = TILE_CHUNKS * MapSample.PER_CHUNK, TILE_BLOCKS = TILE_CHUNKS * 16;
  static final int VERTEX_BYTES = 16;
  /** The skirt drops this far below the edge. */
  static final int SKIRT = 24;
  /** Canopy (leaves) rises this far above the ground, so a forest reads as a mass. */
  static final int CANOPY_LIFT = 1;
  static final int FOG = 0xff15110e;
  /** How much the relief is stretched in the picture (and in the light). */
  static final float EXAGGERATION = 1.35f;

  /** A built mesh. {@code vb} holds {@code vertices} vertices of {@link #VERTEX_BYTES}; {@code ib} holds {@code indices} short indices; {@code minY}, {@code maxY} bound the heights. */
  record Mesh(int step, int vertices, int indices, byte[] vb, short[] ib, int minY, int maxY, int known) {
    int bytes() {
      return vb.length + ib.length * 2;
    }
  }

  /** Cells along one side of a tile at this step. */
  static int cells(int step) {
    return TILE_CELLS / step;
  }

  /** The exact vertex count of a mesh: the grid and the four skirts. */
  static int vertexCount(int step) {
    int n = cells(step);
    return (n + 1) * (n + 1) + 4 * (n + 1);
  }

  /** The exact index count: two triangles a cell, and a quad per skirt cell. */
  static int indexCount(int step) {
    int n = cells(step);
    return n * n * 6 + 4 * n * 6;
  }

  /** The detail for a view: by how many map pixels one tile covers on screen (bigger is closer). 1 is two blocks a cell. */
  static int lodFor(double pixelsPerTile, AtlasConfig.Quality q) {
    // a cell of the mesh should span about four screen pixels: 64 cells at step 1
    int step = pixelsPerTile >= 280 ? 1 : pixelsPerTile >= 140 ? 2 : pixelsPerTile >= 70 ? 4 : 8;
    if (q == AtlasConfig.Quality.MEDIUM) step = Math.max(step, 2);
    return step;
  }

  /** The mean colour of the known samples of a footprint (0 when none): the relief at a coarse detail keeps the mix of what it covers, not one tree. */
  static int mean(int[] samples, int count) {
    int n = 0, r = 0, g = 0, b = 0;
    for (int i = 0; i < count; i++) {
      int s = samples[i];
      if (!MapSample.known(s)) continue;
      int c = MapSample.base(s);
      r += c >> 16 & 255;
      g += c >> 8 & 255;
      b += c & 255;
      n++;
    }
    return n == 0 ? 0 : 0xff000000 | r / n << 16 | g / n << 8 | b / n;
  }

  /** Merges the lattice samples of a footprint: the mean height (water counts at its surface), the majority of water, the mean colour; a footprint with nothing known is 0. */
  static int merge(int[] samples, int count) {
    int known = 0, water = 0, canopy = 0, h = 0, depth = 0, r = 0, g = 0, b = 0;
    int bestColor = 0, bestVotes = -1;
    int[] votes = new int[64];
    for (int i = 0; i < count; i++) {
      int s = samples[i];
      if (!MapSample.known(s)) continue;
      known++;
      h += MapSample.height(s);
      if (MapSample.water(s)) {
        water++;
        depth += MapSample.depth(s);
      }
      if (MapSample.canopy(s)) canopy++;
      int c = MapSample.color(s);
      if (++votes[c] > bestVotes) {
        bestVotes = votes[c];
        bestColor = c;
      }
    }
    if (known == 0) return 0;
    boolean w = water * 2 > known;
    return MapSample.pack(Math.round((float) h / known), bestColor, w, w ? depth / water : 0, canopy * 2 > known);
  }

  /** Builds the mesh of tile ({@code tx}, {@code tz}) from {@code at}, which gives the sample at lattice coordinates (0 for the unexplored). */
  static Mesh build(IntBinaryOperator at, int tx, int tz, int step) {
    int n = cells(step), side = n + 1, pad = side + 2;
    int ox = tx * TILE_CELLS, oz = tz * TILE_CELLS;
    // heights and colours of the grid with one ring around it (for the normals)
    float[] h = new float[pad * pad];
    int[] base = new int[pad * pad];
    boolean[] known = new boolean[pad * pad], wet = new boolean[pad * pad];
    var foot = new int[step * step];
    int[] meanColor = {0};
    int knownCount = 0;
    for (int j = 0; j < pad; j++)
      for (int i = 0; i < pad; i++) {
        int lx = ox + (i - 1) * step, lz = oz + (j - 1) * step;
        int s;
        if (step == 1) s = at.applyAsInt(lx, lz);
        else {
          int c = 0, half = step / 2;
          for (int dz = -half; dz < step - half; dz++) for (int dx = -half; dx < step - half; dx++) foot[c++] = at.applyAsInt(lx + dx, lz + dz);
          s = merge(foot, c);
          meanColor[0] = mean(foot, c);
        }
        int k = j * pad + i;
        if (MapSample.known(s)) {
          known[k] = true;
          wet[k] = MapSample.water(s);
          h[k] = MapSample.height(s) + (MapSample.canopy(s) ? CANOPY_LIFT : 0);
          base[k] = step == 1 || meanColor[0] == 0 ? MapSample.base(s) : meanColor[0];
          if (i >= 1 && i <= side && j >= 1 && j <= side) knownCount++;
        } else {
          h[k] = Float.NaN;
          base[k] = FOG;
        }
      }
    fill(h, known, pad);
    // the light is taken from a softened copy of the heights, so the grid does not glitter
    float[] hb = new float[pad * pad];
    for (int j = 0; j < pad; j++)
      for (int i = 0; i < pad; i++) {
        int i0 = Math.max(0, i - 1), i1 = Math.min(pad - 1, i + 1), j0 = Math.max(0, j - 1), j1 = Math.min(pad - 1, j + 1);
        hb[j * pad + i] = (h[j0 * pad + i0] + 2 * h[j0 * pad + i] + h[j0 * pad + i1] + 2 * h[j * pad + i0] + 4 * h[j * pad + i] + 2 * h[j * pad + i1] + h[j1 * pad + i0] + 2 * h[j1 * pad + i] + h[j1 * pad + i1]) / 16f;
      }
    // the relief itself is softened too (a map is a painting of the land, not a dump of every block): land takes the blurred height,
    // water keeps its flat surface, and a steep cliff keeps most of its edge
    float[] ph = new float[pad * pad];
    for (int k = 0; k < ph.length; k++) {
      if (wet[k] || !known[k]) {
        ph[k] = h[k];
        continue;
      }
      float d = Math.abs(h[k] - hb[k]);
      float keep = Math.min(0.55f, d / 24f);
      ph[k] = hb[k] + (h[k] - hb[k]) * keep;
    }
    var vb = new byte[vertexCount(step) * VERTEX_BYTES];
    var buf = java.nio.ByteBuffer.wrap(vb).order(java.nio.ByteOrder.nativeOrder());
    float stepBlocks = step * MapSample.STEP;
    float bx0 = tx * (float) TILE_BLOCKS, bz0 = tz * (float) TILE_BLOCKS;
    int minY = Integer.MAX_VALUE, maxY = Integer.MIN_VALUE;
    int[] edgeColor = new int[4 * side];
    float[] edgeH = new float[4 * side];
    for (int j = 0; j < side; j++)
      for (int i = 0; i < side; i++) {
        int k = (j + 1) * pad + (i + 1);
        float dx = (hb[k + 1] - hb[k - 1]) / (2 * stepBlocks) * EXAGGERATION;
        float dz = (hb[k + pad] - hb[k - pad]) / (2 * stepBlocks) * EXAGGERATION;
        int light = light(dx, dz);
        int color;
        if (known[k]) {
          color = MapSample.lit(base[k], light);
          // a vertex next to the unexplored fades toward the fog, so the edge of what you know is soft
          int unknown = 0;
          if (!known[k - 1]) unknown++;
          if (!known[k + 1]) unknown++;
          if (!known[k - pad]) unknown++;
          if (!known[k + pad]) unknown++;
          if (unknown > 0) color = MapSample.mix(color, FOG, unknown * 18);
        } else color = FOG;
        float y = ph[k];
        buf.putFloat(bx0 + i * stepBlocks).putFloat(y).putFloat(bz0 + j * stepBlocks);
        putColor(buf, color);
        int yi = Math.round(y);
        if (known[k]) {
          if (yi < minY) minY = yi;
          if (yi > maxY) maxY = yi;
        }
        if (j == 0) {
          edgeColor[i] = color;
          edgeH[i] = y;
        }
        if (j == side - 1) {
          edgeColor[side + i] = color;
          edgeH[side + i] = y;
        }
        if (i == 0) {
          edgeColor[2 * side + j] = color;
          edgeH[2 * side + j] = y;
        }
        if (i == side - 1) {
          edgeColor[3 * side + j] = color;
          edgeH[3 * side + j] = y;
        }
      }
    // the skirt: a lower copy of every edge vertex, darker
    for (int e = 0; e < 4; e++)
      for (int t = 0; t < side; t++) {
        float x, z;
        switch (e) {
          case 0 -> {
            x = t * stepBlocks;
            z = 0;
          }
          case 1 -> {
            x = t * stepBlocks;
            z = n * stepBlocks;
          }
          case 2 -> {
            x = 0;
            z = t * stepBlocks;
          }
          default -> {
            x = n * stepBlocks;
            z = t * stepBlocks;
          }
        }
        buf.putFloat(bx0 + x).putFloat(edgeH[e * side + t] - SKIRT).putFloat(bz0 + z);
        putColor(buf, MapSample.lit(edgeColor[e * side + t], 110));
      }
    // indices
    var ib = new short[indexCount(step)];
    int p = 0;
    for (int j = 0; j < n; j++)
      for (int i = 0; i < n; i++) {
        short a = (short) (j * side + i), b = (short) (a + 1), c = (short) (a + side), d = (short) (c + 1);
        // a cell with no explored corner is not drawn at all: the haze of the screen shows through, instead of a block of fog with cliffs
        int k0 = (j + 1) * pad + i + 1;
        if (!known[k0] && !known[k0 + 1] && !known[k0 + pad] && !known[k0 + pad + 1]) continue;
        if (((i + j) & 1) == 0) {
          ib[p++] = a;
          ib[p++] = c;
          ib[p++] = b;
          ib[p++] = b;
          ib[p++] = c;
          ib[p++] = d;
        } else {
          ib[p++] = a;
          ib[p++] = c;
          ib[p++] = d;
          ib[p++] = a;
          ib[p++] = d;
          ib[p++] = b;
        }
      }
    int skirt = side * side;
    for (int e = 0; e < 4; e++)
      for (int t = 0; t < n; t++) {
        short top0, top1;
        switch (e) {
          case 0 -> {
            top0 = (short) t;
            top1 = (short) (t + 1);
          }
          case 1 -> {
            top0 = (short) (n * side + t);
            top1 = (short) (n * side + t + 1);
          }
          case 2 -> {
            top0 = (short) (t * side);
            top1 = (short) ((t + 1) * side);
          }
          default -> {
            top0 = (short) (t * side + n);
            top1 = (short) ((t + 1) * side + n);
          }
        }
        short b0 = (short) (skirt + e * side + t), b1 = (short) (b0 + 1);
        int ka = switch (e) {
          case 0 -> (1) * pad + t + 1;
          case 1 -> (n + 1) * pad + t + 1;
          case 2 -> (t + 1) * pad + 1;
          default -> (t + 1) * pad + n + 1;
        };
        int kb = ka + (e < 2 ? 1 : pad);
        if (!known[ka] && !known[kb]) continue;
        // wound so the face looks outward for the north and west edges and inward for the others; the map is drawn without culling, so either is seen
        ib[p++] = top0;
        ib[p++] = b0;
        ib[p++] = top1;
        ib[p++] = top1;
        ib[p++] = b0;
        ib[p++] = b1;
      }
    if (minY == Integer.MAX_VALUE) {
      minY = 0;
      maxY = 0;
    }
    return new Mesh(step, vertexCount(step), p, vb, ib, minY - SKIRT, maxY, knownCount);
  }

  private static void putColor(java.nio.ByteBuffer buf, int argb) {
    buf.put((byte) (argb >> 16)).put((byte) (argb >> 8)).put((byte) argb).put((byte) (argb >>> 24));
  }

  /** Unexplored vertices take the mean height of the explored ones around them (several passes), and a flat default when nothing is near. */
  private static void fill(float[] h, boolean[] known, int pad) {
    boolean any = false;
    for (boolean k : known) any |= k;
    if (!any) {
      java.util.Arrays.fill(h, 40f);
      return;
    }
    boolean[] have = known.clone();
    // what is too far from anything known takes the mean of what is known in this tile (a flat sea of fog, not a cliff to a fixed height)
    float mean = 0;
    int cnt = 0;
    for (int k = 0; k < h.length; k++)
      if (known[k]) {
        mean += h[k];
        cnt++;
      }
    mean /= cnt;
    for (int pass = 0; pass < 8; pass++) {
      boolean left = false;
      float[] next = h.clone();
      boolean[] nh = have.clone();
      for (int j = 0; j < pad; j++)
        for (int i = 0; i < pad; i++) {
          int k = j * pad + i;
          if (have[k]) continue;
          float sum = 0;
          int c = 0;
          for (int dj = -1; dj <= 1; dj++)
            for (int di = -1; di <= 1; di++) {
              int x = i + di, y = j + dj;
              if (x < 0 || y < 0 || x >= pad || y >= pad) continue;
              int q = y * pad + x;
              if (have[q]) {
                sum += h[q];
                c++;
              }
            }
          if (c > 0) {
            next[k] = sum / c;
            nh[k] = true;
          } else left = true;
        }
      System.arraycopy(next, 0, h, 0, h.length);
      have = nh;
      if (!left) break;
    }
    for (int k = 0; k < h.length; k++) if (!have[k]) h[k] = mean;
  }

  /** Light of a slope, in 1/256: ambient plus a lambert term from the north west. A flat patch is about 250. */
  static int light(float dx, float dz) {
    float inv = 1f / (float) Math.sqrt(dx * dx + 1 + dz * dz);
    // light comes from (-0.55, 0.65, -0.52): the north west and above; the normal is (-dx, 1, -dz) normalised
    float lambert = (dx * 0.55f + 0.65f + dz * 0.52f) * inv;
    float v = 0.60f + 0.64f * Math.max(0f, lambert);
    return Math.clamp(Math.round(v * 256f), 90, 340);
  }
}
