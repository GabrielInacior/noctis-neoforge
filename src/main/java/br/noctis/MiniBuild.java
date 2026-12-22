package br.noctis;

/**
 * Builds the block mesh of one structure miniature (docs/ATLAS.md section 13): pure arithmetic, no client imports, so a GameTest runs it. The vertices are in the
 * vanilla POSITION_COLOR format (16 bytes), in blocks relative to the miniature's turning point (the centre of the structure's start piece), already turned by the
 * structure's rotation; the renderer moves the mesh to the place with one translation. Light and shading follow {@link MapMesh}: the tops from above, the four walls from
 * the north west, darker toward the foot, a few percent of grain between neighbouring cells, so a miniature and the relief it stands on are lit alike.
 */
final class MiniBuild {
  private MiniBuild() {}

  /** The foundation that reaches below the plane, so a miniature on a slope never floats. */
  static final int SKIRT = 4;
  /** How far a run is pulled in from its cell's edge, blocks, so its walls never share a plane with the relief under it. */
  static final float INSET = 0.12f;
  /** A little brighter than the relief so a model stands out of the ground it stands on, in 1/256. */
  static final int POP = 336;

  /** A built mesh. {@code top} is the height of the highest point in blocks above the plane, {@code radius} the half extent of the footprint after the turn. */
  record Mesh(int vertices, int indices, byte[] vb, int[] ib, float top, float radius) {
    int bytes() {
      return vb.length + ib.length * 4;
    }
  }

  private static final int[] L_FACE = {MapMesh.L_W, MapMesh.L_N, MapMesh.L_E, MapMesh.L_S};

  private static final class Sink {
    byte[] vb = new byte[16 * 256];
    int vn;
    int[] ib = new int[384];
    int in;
    java.nio.ByteBuffer buf = java.nio.ByteBuffer.wrap(vb).order(java.nio.ByteOrder.nativeOrder());

    int v(float x, float y, float z, int argb) {
      if ((vn + 1) * MapMesh.VERTEX_BYTES > vb.length) {
        vb = java.util.Arrays.copyOf(vb, vb.length * 2);
        buf = java.nio.ByteBuffer.wrap(vb).order(java.nio.ByteOrder.nativeOrder());
      }
      int o = vn * MapMesh.VERTEX_BYTES;
      buf.putFloat(o, x).putFloat(o + 4, y).putFloat(o + 8, z);
      vb[o + 12] = (byte) (argb >> 16);
      vb[o + 13] = (byte) (argb >> 8);
      vb[o + 14] = (byte) argb;
      vb[o + 15] = (byte) (argb >>> 24);
      return vn++;
    }

    void quad(int a, int b, int c, int d) {
      if (in + 6 > ib.length) ib = java.util.Arrays.copyOf(ib, ib.length * 2);
      ib[in++] = a;
      ib[in++] = b;
      ib[in++] = c;
      ib[in++] = c;
      ib[in++] = b;
      ib[in++] = d;
    }
  }

  /** The grain of a cell: a few percent of light, the same cell the same grain, in 1/256 around 256. */
  static int grain(int i, int j) {
    int h = i * 73856093 ^ j * 19349663;
    h ^= h >>> 13;
    h *= 0x5bd1e995;
    h ^= h >>> 15;
    return 256 + (h & 0xff) * 25 / 256 - 12;
  }

  /** The light of a point at {@code y} blocks above the plane: darker at the foot, full from 14 blocks up. */
  private static int foot(int light, float y) {
    float f = Math.clamp(0.74f + y * 0.0186f, 0.74f, 1f);
    return (int) (light * f);
  }

  /**
   * The mesh of {@code m} turned by {@code turn} quarter turns (mirrored first when {@code mirror}) at a level of detail: {@link MiniPick#FULL} the whole model,
   * {@link MiniPick#COARSE} the cells joined two by two, {@link MiniPick#BLOCK} the one-block silhouette for far views.
   */
  static Mesh build(MiniData.Mini m, int turn, boolean mirror, byte lod) {
    var s = new Sink();
    float[] top = {0f};
    if (lod == MiniPick.BLOCK) silhouette(s, m, turn, mirror, top);
    else full(s, lod == MiniPick.COARSE ? pool(m) : m, turn, mirror, top);
    float dx = Math.max(m.anchorX(), m.cols() * m.c() - m.anchorX()), dz = Math.max(m.anchorZ(), m.rows() * m.c() - m.anchorZ());
    return new Mesh(s.vn, s.in, java.util.Arrays.copyOf(s.vb, s.vn * MapMesh.VERTEX_BYTES), java.util.Arrays.copyOf(s.ib, s.in), top[0], (float) Math.sqrt(dx * dx + dz * dz));
  }

  /** The model at half the detail: every two by two cells become one, keeping the runs of the tallest of them (a tower stays a tower). */
  static MiniData.Mini pool(MiniData.Mini m) {
    int cols = (m.cols() + 1) / 2, rows = (m.rows() + 1) / 2, cells = cols * rows;
    int[] start = new int[cells + 1];
    byte[] top = new byte[m.top().length], color = new byte[m.top().length];
    char[] box = new char[m.top().length];
    int k = 0, filled = 0;
    for (int j = 0; j < rows; j++)
      for (int i = 0; i < cols; i++) {
        start[j * cols + i] = k;
        int best = -1, bestTop = 0;
        for (int dj = 0; dj < 2; dj++)
          for (int di = 0; di < 2; di++) {
            int ci = i * 2 + di, cj = j * 2 + dj;
            if (ci >= m.cols() || cj >= m.rows()) continue;
            int cell = cj * m.cols() + ci;
            if (m.runs(cell) > 0 && m.cellTop(cell) > bestTop) {
              bestTop = m.cellTop(cell);
              best = cell;
            }
          }
        if (best < 0) continue;
        filled++;
        for (int r = m.start()[best]; r < m.start()[best + 1]; r++) {
          top[k] = m.top()[r];
          color[k] = m.color()[r];
          box[k] = m.box()[r];
          k++;
        }
      }
    start[cells] = k;
    return new MiniData.Mini(m.id(), m.surface(), m.c() * 2, cols, rows, m.anchorX(), m.anchorZ(), m.ground(), start, java.util.Arrays.copyOf(top, k), java.util.Arrays.copyOf(color, k), java.util.Arrays.copyOf(box, k), m.maxHeight(), filled, m.blockColor(), m.blockHeight(), m.slot());
  }

  private static void full(Sink s, MiniData.Mini m, int turn, boolean mirror, float[] topOut) {
    int c = m.c();
    float u = c / 15f;
    for (int j = 0; j < m.rows(); j++)
      for (int i = 0; i < m.cols(); i++) {
        int cell = j * m.cols() + i;
        int n = m.runs(cell);
        if (n == 0) continue;
        float cx0 = i * c - m.anchorX(), cz0 = j * c - m.anchorZ();
        int grain = grain(i, j);
        // a side that touches another cell of the model has no inset (the two walls are one plane and the hidden part is cut away: no crack shows between cells); an outer side is pulled in a little
        boolean hasW = i > 0 && m.runs(cell - 1) > 0, hasE = i + 1 < m.cols() && m.runs(cell + 1) > 0, hasN = j > 0 && m.runs(cell - m.cols()) > 0, hasS = j + 1 < m.rows() && m.runs(cell + m.cols()) > 0;
        int base = 0;
        for (int r = 0; r < n; r++) {
          int run = m.start()[cell] + r;
          int t = m.top(run);
          if (m.color(run) == MiniData.GAP) {
            base = t;
            continue;
          }
          char bx = m.box()[run];
          int bx0 = MiniData.Mini.x0(bx), bx1 = MiniData.Mini.x1(bx), bz0 = MiniData.Mini.z0(bx), bz1 = MiniData.Mini.z1(bx);
          // the run is drawn between its bounds; a side on the edge of the cell is pulled in unless a neighbouring cell continues it
          float rx0 = cx0 + bx0 * u + (bx0 == 0 && !hasW ? INSET : 0), rx1 = cx0 + bx1 * u - (bx1 == 15 && !hasE ? INSET : 0);
          float rz0 = cz0 + bz0 * u + (bz0 == 0 && !hasN ? INSET : 0), rz1 = cz0 + bz1 * u - (bz1 == 15 && !hasS ? INSET : 0);
          boolean first = base == 0 && (r == 0);
          float yb = first ? -SKIRT : base;
          boolean last = r == n - 1;
          boolean topFace = last || m.box()[run + 1] != bx || m.color(run + 1) == MiniData.GAP;
          int argb = MapSample.PALETTE[m.color(run)];
          float[] segs = new float[8];
          for (int f = 0; f < 4; f++) {
            int di = f == 0 ? -1 : f == 2 ? 1 : 0, dj = f == 1 ? -1 : f == 3 ? 1 : 0;
            // what the neighbour hides of this wall: its solid runs that reach the same edge and cover the whole width of this wall
            int ns = 0;
            segs[ns++] = yb;
            segs[ns++] = t;
            boolean onEdge = f == 0 ? bx0 == 0 : f == 2 ? bx1 == 15 : f == 1 ? bz0 == 0 : bz1 == 15;
            int ni = i + di, nj = j + dj;
            if (onEdge && ni >= 0 && nj >= 0 && ni < m.cols() && nj < m.rows()) {
              int ncell = nj * m.cols() + ni, nbase = 0;
              for (int q = 0; q < m.runs(ncell); q++) {
                int nr = m.start()[ncell] + q, nt = m.top(nr);
                if (m.color(nr) != MiniData.GAP && covers(m.box()[nr], f, bx0, bx1, bz0, bz1)) ns = cut(segs, ns, nbase == 0 && q == 0 ? -SKIRT : nbase, nt);
                nbase = nt;
              }
            }
            int wf = MiniPose.face(f, turn, mirror);
            int light = (int) ((long) L_FACE[wf] * grain * POP >> 16);
            for (int k = 0; k + 1 < ns; k += 2) wall(s, f, rx0, rx1, rz0, rz1, segs[k], segs[k + 1], argb, light, turn, mirror);
          }
          if (topFace) {
            int tl = MapSample.lit(argb, (int) ((long) MapMesh.L_TOP * grain * POP >> 16));
            float[] p = new float[8];
            corners(p, rx0, rx1, rz0, rz1, turn, mirror);
            int a = s.v(p[0], t, p[1], tl), b = s.v(p[2], t, p[3], tl), cc = s.v(p[4], t, p[5], tl), d = s.v(p[6], t, p[7], tl);
            s.quad(a, b, cc, d);
          }
          topOut[0] = Math.max(topOut[0], t);
          base = t;
        }
      }
  }

  /**
   * Whether a neighbour's run, with the bounds {@code nb}, reaches the edge it shares with the wall on side {@code f} (0 west, 1 north, 2 east, 3 south) and covers the whole width
   * of that wall (the wall's bounds are x0 x1 z0 z1, in fifteenths): then the two faces are one plane and the wall is hidden where the neighbour is solid.
   */
  static boolean covers(char nb, int f, int bx0, int bx1, int bz0, int bz1) {
    int nx0 = MiniData.Mini.x0(nb), nx1 = MiniData.Mini.x1(nb), nz0 = MiniData.Mini.z0(nb), nz1 = MiniData.Mini.z1(nb);
    return switch (f) {
      case 0 -> nx1 == 15 && nz0 <= bz0 && nz1 >= bz1;
      case 2 -> nx0 == 0 && nz0 <= bz0 && nz1 >= bz1;
      case 1 -> nz1 == 15 && nx0 <= bx0 && nx1 >= bx1;
      default -> nz0 == 0 && nx0 <= bx0 && nx1 >= bx1;
    };
  }

  /** Removes the interval [lo, hi] from the intervals in segs (pairs, at most four); returns the new count of numbers. */
  private static int cut(float[] segs, int n, float lo, float hi) {
    float[] out = new float[8];
    int k = 0;
    for (int q = 0; q < n; q += 2) {
      float a = segs[q], b = segs[q + 1];
      if (hi <= a || lo >= b) {
        if (k + 2 <= 8) {
          out[k++] = a;
          out[k++] = b;
        }
        continue;
      }
      if (lo > a && k + 2 <= 8) {
        out[k++] = a;
        out[k++] = lo;
      }
      if (hi < b && k + 2 <= 8) {
        out[k++] = hi;
        out[k++] = b;
      }
    }
    System.arraycopy(out, 0, segs, 0, 8);
    return k;
  }

  /** The four rotated corners (as x, z pairs) of a rectangle in the template frame, in a fixed winding. */
  private static void corners(float[] p, float x0, float x1, float z0, float z1, int turn, boolean mirror) {
    p[0] = MiniPose.rx(x0, z0, turn, mirror);
    p[1] = MiniPose.rz(x0, z0, turn, mirror);
    p[2] = MiniPose.rx(x1, z0, turn, mirror);
    p[3] = MiniPose.rz(x1, z0, turn, mirror);
    p[4] = MiniPose.rx(x0, z1, turn, mirror);
    p[5] = MiniPose.rz(x0, z1, turn, mirror);
    p[6] = MiniPose.rx(x1, z1, turn, mirror);
    p[7] = MiniPose.rz(x1, z1, turn, mirror);
  }

  /** One wall of a run: side {@code f} (0 west, 1 north, 2 east, 3 south in the template frame) of the rectangle, from {@code yb} to {@code yt}. */
  private static void wall(Sink s, int f, float x0, float x1, float z0, float z1, float yb, float yt, int argb, int light, int turn, boolean mirror) {
    float ax, az, bx, bz;
    switch (f) {
      case 0 -> {
        ax = x0;
        az = z0;
        bx = x0;
        bz = z1;
      }
      case 1 -> {
        ax = x0;
        az = z0;
        bx = x1;
        bz = z0;
      }
      case 2 -> {
        ax = x1;
        az = z0;
        bx = x1;
        bz = z1;
      }
      default -> {
        ax = x0;
        az = z1;
        bx = x1;
        bz = z1;
      }
    }
    float rax = MiniPose.rx(ax, az, turn, mirror), raz = MiniPose.rz(ax, az, turn, mirror), rbx = MiniPose.rx(bx, bz, turn, mirror), rbz = MiniPose.rz(bx, bz, turn, mirror);
    int ct = MapSample.lit(argb, foot(light, yt)), cb = MapSample.lit(argb, foot(light, yb));
    int a = s.v(rax, yt, raz, ct), b = s.v(rbx, yt, rbz, ct), c = s.v(rax, yb, raz, cb), d = s.v(rbx, yb, rbz, cb);
    s.quad(a, b, c, d);
  }

  /** The far view: one block over the footprint at the mean height, and a narrow one on the tallest point when it stands well over the rest. */
  private static void silhouette(Sink s, MiniData.Mini m, int turn, boolean mirror, float[] topOut) {
    int i0 = m.cols(), i1 = -1, j0 = m.rows(), j1 = -1, ti = -1, tj = -1, th = 0;
    for (int j = 0; j < m.rows(); j++)
      for (int i = 0; i < m.cols(); i++) {
        int cell = j * m.cols() + i;
        if (m.runs(cell) == 0) continue;
        i0 = Math.min(i0, i);
        i1 = Math.max(i1, i);
        j0 = Math.min(j0, j);
        j1 = Math.max(j1, j);
        if (m.cellTop(cell) > th) {
          th = m.cellTop(cell);
          ti = i;
          tj = j;
        }
      }
    if (i1 < 0) return;
    int c = m.c();
    float shrink = 0.14f * c;
    float x0 = i0 * c - m.anchorX() + shrink, x1 = (i1 + 1) * c - m.anchorX() - shrink, z0 = j0 * c - m.anchorZ() + shrink, z1 = (j1 + 1) * c - m.anchorZ() - shrink;
    int argb = MapSample.PALETTE[m.blockColor()];
    float h = m.blockHeight();
    solid(s, x0, x1, z0, z1, -SKIRT, h, argb, 256, turn, mirror);
    topOut[0] = h;
    if (th > h * 1.6f && ti >= 0) {
      float cx0 = ti * c - m.anchorX() + c * 0.2f, cz0 = tj * c - m.anchorZ() + c * 0.2f;
      solid(s, cx0, cx0 + c * 0.6f, cz0, cz0 + c * 0.6f, h, th, MapSample.PALETTE[m.color(m.start()[tj * m.cols() + ti] + m.runs(tj * m.cols() + ti) - 1)], 256, turn, mirror);
      topOut[0] = th;
    }
  }

  private static void solid(Sink s, float x0, float x1, float z0, float z1, float yb, float yt, int argb, int grain, int turn, boolean mirror) {
    for (int f = 0; f < 4; f++) {
      int wf = MiniPose.face(f, turn, mirror);
      wall(s, f, x0, x1, z0, z1, yb, yt, argb, (int) ((long) L_FACE[wf] * grain * POP >> 16), turn, mirror);
    }
    float[] p = new float[8];
    corners(p, x0, x1, z0, z1, turn, mirror);
    int tl = MapSample.lit(argb, (int) ((long) MapMesh.L_TOP * grain * POP >> 16));
    int a = s.v(p[0], yt, p[1], tl), b = s.v(p[2], yt, p[3], tl), c = s.v(p[4], yt, p[5], tl), d = s.v(p[6], yt, p[7], tl);
    s.quad(a, b, c, d);
  }
}
