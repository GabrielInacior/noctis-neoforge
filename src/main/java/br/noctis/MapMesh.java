package br.noctis;

import java.util.function.IntBinaryOperator;

/**
 * Builds the block relief of one map tile (docs/ATLAS.md section 4): pure arithmetic on the lattice of {@link MapSample}s, no client imports, run
 * on a worker thread. The map is a Minecraft map, so the land is drawn as <b>columns</b>: one flat top and vertical walls wherever the next
 * column is lower, in whole blocks, like terraces. A tile is 8 by 8 chunks (128 blocks), 64 by 64 lattice cells; the level of detail {@code step}
 * is how many lattice cells (two blocks each) make one column: 1, 2, 4 or 8 (columns of 2, 4, 8 and 16 blocks).
 *
 * <p>What makes it read as blocks without a single block entity or a texture: every column keeps the colour of its surface block; the top is
 * lit from above and the four walls from the north west (west and north bright, east and south dark); a wall shows the surface colour for its
 * first block and the layer under it (dirt under grass, sandstone under sand) below, darkening toward the foot; the corners of a top that touch a
 * taller column are shaded (ambient occlusion); every column differs from its neighbour by a few percent, like the grain of a block; trees are small
 * cubes standing on the ground at the fine detail and raised columns at the coarse one; snow settles on high ground. Water is a flat translucent
 * sheet over its bed, drawn after the land in the second index range ({@link Mesh#waterStart()}).
 *
 * <p>Vertex layout is the vanilla POSITION_COLOR format, 16 bytes: three floats (world x, height in blocks, world z: the picture moves the camera,
 * so no per-tile transform is needed) and four colour bytes. Indices are ints (a dense forest tile has more than 65 535 vertices).
 */
final class MapMesh {
  private MapMesh() {}

  static final int TILE_CHUNKS = 8, TILE_CELLS = TILE_CHUNKS * MapSample.PER_CHUNK, TILE_BLOCKS = TILE_CHUNKS * 16;
  static final int VERTEX_BYTES = 16;
  /** The wall at the edge of what is explored drops this far, so the explored land floats like a slab of earth. */
  static final int SKIRT = 24;
  /** Where two tiles meet, the wall reaches this far below the neighbour: tiles at different detail disagree by a block or two, and this hides the crack. */
  static final int SEAM = 3;
  /** Canopy rises this far above the ground in the flat map. */
  static final int CANOPY_LIFT = 1;
  /** A raised canopy column of the coarse relief. At the fine detail (steps 1 and 2) a tree is a cube of 4 or 5 blocks on the ground instead. */
  static final int TREE_COLUMN = 4;
  static final int FOG = 0xff15110e;
  /** How much the relief is stretched in the picture (and in the light). */
  static final float EXAGGERATION = 1.35f;
  /** Shallow water shows its bed under a translucent sheet; from this depth it is one opaque sheet. */
  static final int SHALLOW = 10;

  /** Light of the faces in 1/256: the top, then the west, north, east and south walls. Light comes from the north west and above. */
  static final int L_TOP = 266, L_W = 214, L_N = 196, L_E = 154, L_S = 134;
  /** Faces: 0 west, 1 north, 2 east, 3 south. */
  private static final int[] L_FACE = {L_W, L_N, L_E, L_S};

  /**
   * A built mesh. {@code vb} holds {@code vertices} vertices of {@link #VERTEX_BYTES}; {@code ib} holds {@code indices} int indices: the first {@code waterStart} are the opaque land,
   * the rest the translucent water; {@code minY}, {@code maxY} bound the heights; {@code known} counts the explored columns.
   */
  record Mesh(int step, int vertices, int indices, int waterStart, byte[] vb, int[] ib, int minY, int maxY, int known) {
    int bytes() {
      return vb.length + ib.length * 4;
    }
  }

  /** Cells along one side of a tile at this step. */
  static int cells(int step) {
    return TILE_CELLS / step;
  }

  /** The detail for a view: by how many map pixels one tile covers on screen (bigger is closer). 1 is two blocks a cell. */
  static int lodFor(double pixelsPerTile, AtlasConfig.Quality q) {
    // a column should span about four screen pixels at least: 64 columns at step 1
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

  /** Merges the lattice samples of a footprint: the mean height (water counts at its surface), the majority of water, the majority colour; a footprint with nothing known is 0. */
  static int merge(int[] samples, int count) {
    int known = 0, water = 0, canopy = 0, h = 0, depth = 0;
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

  /** Light of a slope, in 1/256: ambient plus a lambert term from the north west. A flat patch is about 250. (The flat map uses it.) */
  static int light(float dx, float dz) {
    float inv = 1f / (float) Math.sqrt(dx * dx + 1 + dz * dz);
    float lambert = (dx * 0.55f + 0.65f + dz * 0.52f) * inv;
    float v = 0.60f + 0.64f * Math.max(0f, lambert);
    return Math.clamp(Math.round(v * 256f), 90, 340);
  }

  // ------------------------------------------------------------------ the builder

  /** The layer shown on the side of a column under its surface: dirt under grass and plants, sandstone under sand, bare rock for the rest. */
  static int under(int colorId, int top) {
    return switch (colorId) {
      case 1, 7 -> MapSample.PALETTE[10]; // grass and plants: dirt
      case 2 -> MapSample.lit(top, 205); // sand: sandstone
      case 8, 5 -> MapSample.mix(top, 0xff9fb4d0, 45); // snow and ice: blue shadow
      case 10, 9, 11, 13, 14 -> MapSample.lit(top, 214);
      default -> MapSample.mix(MapSample.lit(top, 200), 0xff6c655c, 35);
    };
  }

  /** The grain of a column: a few percent of light, the same for the same place whatever the detail (-amp to amp, in 1/256). */
  static int grain(int lx, int lz, int step) {
    int h = lx * 73856093 ^ lz * 19349663;
    h ^= h >>> 13;
    h *= 0x5bd1e995;
    h ^= h >>> 15;
    int amp = step <= 1 ? 9 : step == 2 ? 8 : step == 4 ? 5 : 3;
    return (h & 0xff) * (2 * amp + 1) / 256 - amp;
  }

  /** Index and vertex sinks of one build. */
  private static final class Sink {
    byte[] vb;
    int vn;
    int[] ib = new int[4096], wb = new int[1024];
    int in, wn;
    java.nio.ByteBuffer buf;

    Sink(int estimate) {
      vb = new byte[Math.max(4096, estimate) * VERTEX_BYTES];
      buf = java.nio.ByteBuffer.wrap(vb).order(java.nio.ByteOrder.nativeOrder());
    }

    int v(float x, float y, float z, int argb) {
      if ((vn + 1) * VERTEX_BYTES > vb.length) {
        vb = java.util.Arrays.copyOf(vb, vb.length * 2);
        buf = java.nio.ByteBuffer.wrap(vb).order(java.nio.ByteOrder.nativeOrder());
      }
      int o = vn * VERTEX_BYTES;
      buf.putFloat(o, x).putFloat(o + 4, y).putFloat(o + 8, z);
      vb[o + 12] = (byte) (argb >> 16);
      vb[o + 13] = (byte) (argb >> 8);
      vb[o + 14] = (byte) argb;
      vb[o + 15] = (byte) (argb >>> 24);
      return vn++;
    }

    void quad(int a, int b, int c, int d, boolean water) {
      if (water) {
        if (wn + 6 > wb.length) wb = java.util.Arrays.copyOf(wb, wb.length * 2);
        wb[wn++] = a;
        wb[wn++] = b;
        wb[wn++] = c;
        wb[wn++] = c;
        wb[wn++] = b;
        wb[wn++] = d;
      } else {
        if (in + 6 > ib.length) ib = java.util.Arrays.copyOf(ib, ib.length * 2);
        ib[in++] = a;
        ib[in++] = b;
        ib[in++] = c;
        ib[in++] = c;
        ib[in++] = b;
        ib[in++] = d;
      }
    }

    /** The same quad with the other diagonal, for the top whose shading is not the same along both. */
    void quadFlip(int a, int b, int c, int d) {
      if (in + 6 > ib.length) ib = java.util.Arrays.copyOf(ib, ib.length * 2);
      ib[in++] = a;
      ib[in++] = b;
      ib[in++] = d;
      ib[in++] = a;
      ib[in++] = d;
      ib[in++] = c;
    }
  }

  /**
   * Builds the block relief of tile ({@code tx}, {@code tz}) from {@code at}, which gives the sample at lattice coordinates (0 for the unexplored).
   * {@code snowLine} is the height from which bare ground turns white (the Overworld's peaks), or {@code Integer.MAX_VALUE} for none.
   */
  static Mesh build(IntBinaryOperator at, int tx, int tz, int step, int snowLine) {
    int n = cells(step), pad = n + 2;
    int ox = tx * TILE_CELLS, oz = tz * TILE_CELLS;
    // the columns of the tile and one ring around it: what is known, the top of the solid, the colour of the top
    boolean[] known = new boolean[pad * pad], wet = new boolean[pad * pad], tree = new boolean[pad * pad];
    int[] solid = new int[pad * pad], surf = new int[pad * pad], top = new int[pad * pad], cid = new int[pad * pad], dep = new int[pad * pad], lx0 = new int[pad * pad], lz0 = new int[pad * pad];
    var foot = new int[step * step];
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
        }
        int k = j * pad + i;
        lx0[k] = lx;
        lz0[k] = lz;
        if (!MapSample.known(s)) continue;
        known[k] = true;
        if (i >= 1 && i <= n && j >= 1 && j <= n) knownCount++;
        int h = MapSample.height(s);
        cid[k] = MapSample.color(s);
        boolean w = MapSample.water(s);
        wet[k] = w;
        if (w) {
          int depth = Math.max(1, MapSample.depth(s));
          dep[k] = depth;
          surf[k] = h;
          solid[k] = depth <= SHALLOW ? h - depth : h;
          top[k] = depth <= SHALLOW ? MapSample.lit(MapSample.PALETTE[cid[k]], 256 - depth * 10) : MapSample.waterColor(depth);
        } else {
          boolean canopy = MapSample.canopy(s);
          tree[k] = canopy && step <= 2;
          int lift = canopy && step > 2 ? TREE_COLUMN : 0;
          surf[k] = solid[k] = h + lift;
          int c = MapSample.PALETTE[cid[k]];
          if (tree[k]) c = MapSample.lit(c, 150); // the forest floor under the cubes
          if (snowLine != Integer.MAX_VALUE && h >= snowLine) c = MapSample.mix(c, 0xfff0f3f8, Math.min(88, 18 + (h - snowLine) * 5));
          top[k] = c;
        }
      }
    var sink = new Sink(n * n * 6);
    float sb = step * MapSample.STEP;
    float bx0 = tx * (float) TILE_BLOCKS, bz0 = tz * (float) TILE_BLOCKS;
    int minY = Integer.MAX_VALUE, maxY = Integer.MIN_VALUE;
    int[] aoc = new int[4];
    for (int j = 0; j < n; j++)
      for (int i = 0; i < n; i++) {
        int k = (j + 1) * pad + i + 1;
        if (!known[k]) continue;
        float x0 = bx0 + i * sb, x1 = x0 + sb, z0 = bz0 + j * sb, z1 = z0 + sb;
        int y = solid[k];
        minY = Math.min(minY, y);
        maxY = Math.max(maxY, surf[k] + (tree[k] ? TREE_COLUMN + 1 : 0));
        int grain = 256 + grain(lx0[k], lz0[k], step);
        // ---- the top face
        if (wet[k]) {
          // water is smooth: the old per-column ripple (twice the grain of the land) made noisy light patches where translucent shallows met opaque deeps
          int ripple = 256 + grain(lx0[k] >> 3, lz0[k] >> 3, 4) / 2;
          if (dep[k] <= SHALLOW) {
            // the bed, then the translucent sheet over it
            int bed = MapSample.lit(top[k], L_TOP * (256 + (grain - 256) / 3) >> 8);
            int a = sink.v(x0, y, z0, bed), b = sink.v(x1, y, z0, bed), c = sink.v(x0, y, z1, bed), d = sink.v(x1, y, z1, bed);
            sink.quad(a, b, c, d, false);
            int wc = MapSample.lit(MapSample.waterColor(dep[k]), ripple) & 0xffffff | Math.min(238, 168 + dep[k] * 7) << 24;
            int sy = surf[k];
            a = sink.v(x0, sy, z0, wc);
            b = sink.v(x1, sy, z0, wc);
            c = sink.v(x0, sy, z1, wc);
            d = sink.v(x1, sy, z1, wc);
            sink.quad(a, b, c, d, true);
          } else {
            int wc = MapSample.lit(top[k], L_TOP * ripple >> 8);
            int a = sink.v(x0, y, z0, wc), b = sink.v(x1, y, z0, wc), c = sink.v(x0, y, z1, wc), d = sink.v(x1, y, z1, wc);
            sink.quad(a, b, c, d, false);
          }
        } else {
          // ambient occlusion at the four corners: a corner that touches a taller column is darker
          aoc[0] = ao(solid, known, pad, k, -1, -1);
          aoc[1] = ao(solid, known, pad, k, 1, -1);
          aoc[2] = ao(solid, known, pad, k, -1, 1);
          aoc[3] = ao(solid, known, pad, k, 1, 1);
          int base = MapSample.lit(top[k], 256 + (grain - 256) * 2);
          int a = sink.v(x0, y, z0, MapSample.lit(base, L_TOP * (256 - aoc[0] * 24) >> 8));
          int b = sink.v(x1, y, z0, MapSample.lit(base, L_TOP * (256 - aoc[1] * 24) >> 8));
          int c = sink.v(x0, y, z1, MapSample.lit(base, L_TOP * (256 - aoc[2] * 24) >> 8));
          int d = sink.v(x1, y, z1, MapSample.lit(base, L_TOP * (256 - aoc[3] * 24) >> 8));
          if (aoc[0] + aoc[3] > aoc[1] + aoc[2]) sink.quadFlip(a, b, c, d);
          else sink.quad(a, b, c, d, false);
          if (tree[k]) cube(sink, x0, x1, z0, z1, y, step == 1 ? 4 : 5, MapSample.PALETTE[cid[k]], grain);
        }
        // ---- the walls: drawn by the higher column, toward the lower one
        int lip = top[k];
        int body = wet[k] ? MapSample.lit(lip, 210) : under(cid[k], top[k]);
        for (int f = 0; f < 4; f++) {
          int nk = k + (f == 0 ? -1 : f == 2 ? 1 : f == 1 ? -pad : pad);
          boolean border = f == 0 && i == 0 || f == 1 && j == 0 || f == 2 && i == n - 1 || f == 3 && j == n - 1;
          int low;
          int shade = 256;
          if (!known[nk]) {
            low = y - SKIRT;
            shade = 150;
          } else if (solid[nk] < y) low = border ? solid[nk] - SEAM : solid[nk];
          else if (border && solid[nk] == y && f >= 2) low = y - SEAM;
          else continue;
          if (y - low < 1) continue;
          float ex0, ez0, ex1, ez1;
          switch (f) {
            case 0 -> {
              ex0 = x0;
              ez0 = z0;
              ex1 = x0;
              ez1 = z1;
            }
            case 1 -> {
              ex0 = x0;
              ez0 = z0;
              ex1 = x1;
              ez1 = z0;
            }
            case 2 -> {
              ex0 = x1;
              ez0 = z0;
              ex1 = x1;
              ez1 = z1;
            }
            default -> {
              ex0 = x0;
              ez0 = z1;
              ex1 = x1;
              ez1 = z1;
            }
          }
          wall(sink, ex0, ez0, ex1, ez1, y, low, lip, body, L_FACE[f] * shade >> 8, grain);
          minY = Math.min(minY, low);
        }
      }
    if (minY == Integer.MAX_VALUE) {
      minY = 0;
      maxY = 0;
    }
    int waterStart = sink.in;
    int[] ib = new int[sink.in + sink.wn];
    System.arraycopy(sink.ib, 0, ib, 0, sink.in);
    System.arraycopy(sink.wb, 0, ib, sink.in, sink.wn);
    return new Mesh(step, sink.vn, ib.length, waterStart, java.util.Arrays.copyOf(sink.vb, sink.vn * VERTEX_BYTES), ib, minY, maxY, knownCount);
  }

  /** Ambient occlusion of the corner of a column toward ({@code dx}, {@code dz}): 0 to 3 by how many of the three columns around that corner stand taller. */
  private static int ao(int[] solid, boolean[] known, int pad, int k, int dx, int dz) {
    int y = solid[k];
    boolean s1 = known[k + dx] && solid[k + dx] > y, s2 = known[k + dz * pad] && solid[k + dz * pad] > y, c = known[k + dx + dz * pad] && solid[k + dx + dz * pad] > y;
    if (s1 && s2) return 3;
    return (s1 ? 1 : 0) + (s2 ? 1 : 0) + (c ? 1 : 0);
  }

  /** A wall from {@code yTop} down to {@code yLow}: the first block in the surface colour, the rest in the layer under it, darker toward the foot. */
  private static void wall(Sink s, float x0, float z0, float x1, float z1, int yTop, int yLow, int lip, int body, int light, int grain) {
    int lt = light * grain >> 8;
    if (yTop - yLow <= SEAM) {
      int a = s.v(x0, yTop, z0, MapSample.lit(lip, lt)), b = s.v(x1, yTop, z1, MapSample.lit(lip, lt));
      int c = s.v(x0, yLow, z0, MapSample.lit(lip, lt * 205 >> 8)), d = s.v(x1, yLow, z1, MapSample.lit(lip, lt * 205 >> 8));
      s.quad(a, b, c, d, false);
      return;
    }
    int ym = yTop - 1;
    int a = s.v(x0, yTop, z0, MapSample.lit(lip, lt)), b = s.v(x1, yTop, z1, MapSample.lit(lip, lt));
    int c = s.v(x0, ym, z0, MapSample.lit(lip, lt * 236 >> 8)), d = s.v(x1, ym, z1, MapSample.lit(lip, lt * 236 >> 8));
    s.quad(a, b, c, d, false);
    int e = s.v(x0, ym, z0, MapSample.lit(body, lt * 240 >> 8)), f = s.v(x1, ym, z1, MapSample.lit(body, lt * 240 >> 8));
    int h = s.v(x0, yLow, z0, MapSample.lit(body, lt * 168 >> 8)), i = s.v(x1, yLow, z1, MapSample.lit(body, lt * 168 >> 8));
    s.quad(e, f, h, i, false);
  }

  /** A tree: a small cube on the ground of the column, inset from its edges, brighter on top. */
  private static void cube(Sink s, float x0, float x1, float z0, float z1, int y, int h, int canopy, int grain) {
    float m = (x1 - x0) * 0.17f;
    float a0 = x0 + m, a1 = x1 - m, c0 = z0 + m, c1 = z1 - m;
    float yt = y + h;
    int g = 256 + (grain - 256) * 3;
    int tc = MapSample.lit(canopy, L_TOP * g >> 8);
    int t0 = s.v(a0, yt, c0, tc), t1 = s.v(a1, yt, c0, tc), t2 = s.v(a0, yt, c1, tc), t3 = s.v(a1, yt, c1, tc);
    s.quad(t0, t1, t2, t3, false);
    // west, north, east, south sides, each lit by its facing and darker at the foot
    for (int f = 0; f < 4; f++) {
      float px0, pz0, px1, pz1;
      switch (f) {
        case 0 -> {
          px0 = a0;
          pz0 = c0;
          px1 = a0;
          pz1 = c1;
        }
        case 1 -> {
          px0 = a0;
          pz0 = c0;
          px1 = a1;
          pz1 = c0;
        }
        case 2 -> {
          px0 = a1;
          pz0 = c0;
          px1 = a1;
          pz1 = c1;
        }
        default -> {
          px0 = a0;
          pz0 = c1;
          px1 = a1;
          pz1 = c1;
        }
      }
      int lt = L_FACE[f] * g >> 8;
      int a = s.v(px0, yt, pz0, MapSample.lit(canopy, lt)), b = s.v(px1, yt, pz1, MapSample.lit(canopy, lt));
      int c = s.v(px0, y, pz0, MapSample.lit(canopy, lt * 150 >> 8)), d = s.v(px1, y, pz1, MapSample.lit(canopy, lt * 150 >> 8));
      s.quad(a, b, c, d, false);
    }
  }
}
