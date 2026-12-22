package br.noctis;

/**
 * The arithmetic of the compass (docs/ATLAS.md section 3), with no client imports so the tests can run it. Angles are Minecraft yaws: facing
 * south is 0, west 90, north 180, east 270 (the game's -90). The strip is baked once as a picture that holds the whole circle plus one
 * screen's width, {@link #PPD} pixels to the degree, so what the player sees is one blit whose source x follows the yaw. Everything here
 * is integer or single-precision arithmetic on primitives and allocates nothing.
 */
final class CompassMath {
  private CompassMath() {}

  /** Pixels to the degree on the baked strip, and pixels in one full turn. */
  static final int PPD = 2, TURN = 360 * PPD;
  /** The widest strip the settings allow; the baked picture holds a turn plus this many pixels so a view never needs a second blit at the seam. */
  static final int MAX_WIDTH = 560, TEX_W = TURN + MAX_WIDTH, HEIGHT = 12;

  /** A yaw wrapped to [0, 360). */
  static float wrap360(float a) {
    a %= 360f;
    return a < 0 ? a + 360f : a;
  }

  /** The signed turn from yaw {@code a} to yaw {@code b}, in (-180, 180]. */
  static float delta(float a, float b) {
    float d = (b - a) % 360f;
    if (d > 180f) d -= 360f;
    else if (d <= -180f) d += 360f;
    return d;
  }

  /** The yaw that looks at a point {@code dx} east and {@code dz} south of the viewer. */
  static float bearing(double dx, double dz) {
    return (float) Math.toDegrees(Math.atan2(-dx, dz));
  }

  /** Pixels from the middle of the strip to a marker at yaw {@code bearing} when the viewer looks along {@code yaw}: positive is to the right. */
  static int offset(float yaw, float bearing) {
    return Math.round(delta(yaw, bearing) * PPD);
  }

  /** The x on the baked picture of the left edge of a strip {@code width} pixels wide, centred on {@code yaw}. */
  static int sourceX(float yaw, int width) {
    int x = Math.round(wrap360(yaw) * PPD) - width / 2;
    return x < 0 ? x + TURN : x;
  }

  /** Alpha 0 to 255 of a marker at {@code dist} blocks: solid inside {@code near}, fading in a straight line to {@code min} at {@code far} and beyond. */
  static int alpha(int dist, int near, int far, int min) {
    if (dist <= near) return 255;
    if (dist >= far) return min;
    return 255 - (255 - min) * (dist - near) / (far - near);
  }

  /** 0 for a marker close enough to draw at the large size, 1 for the small one. */
  static int tier(int dist) {
    return dist < 64 ? 0 : 1;
  }

  /** Slice alpha (0 to 255) at the edge of the strip: the outer {@code FADE} pixels fade in {@code SLICES} steps. */
  static final int FADE = 36, SLICES = 6;

  static int edgeAlpha(int slice) {
    return 40 + 215 * slice / SLICES;
  }

  /** Tint with an alpha: {@code argb}'s own alpha is multiplied by {@code a} (0 to 255). */
  static int withAlpha(int argb, int a) {
    int own = argb >>> 24;
    return ((own * a / 255) << 24) | (argb & 0xffffff);
  }

  /**
   * Picks the {@code n} places nearest to a point without allocating: {@code keys} are packed places ({@link Atlas#pack}) of which only those in
   * dimension {@code dim} count. Writes indices into {@code out} (nearest first) and the squared distances into {@code d2}; returns how many.
   */
  static int nearest(long[] keys, int dim, int px, int pz, int n, int[] out, long[] d2) {
    int count = 0;
    for (int i = 0; i < keys.length; i++) {
      long k = keys[i];
      if (Atlas.packDim(k) != dim) continue;
      long dx = Atlas.packX(k) - px, dz = Atlas.packZ(k) - pz, d = dx * dx + dz * dz;
      int at = count;
      while (at > 0 && d2[at - 1] > d) at--;
      if (at >= n) continue;
      int last = Math.min(count, n - 1);
      for (int j = last; j > at; j--) {
        out[j] = out[j - 1];
        d2[j] = d2[j - 1];
      }
      out[at] = i;
      d2[at] = d;
      if (count < n) count++;
    }
    return count;
  }

  /**
   * The experience flash without the vanilla method: vanilla shows the experience bar for five seconds after the experience changes, and this counts the same
   * five seconds from the first sample that differs from the one before. The first sample after a login is not a change. Pure state, no game classes.
   */
  static final class XpWatch {
    static final int TICKS = 100;
    private int total = Integer.MIN_VALUE, level = Integer.MIN_VALUE;
    private long changed = Long.MIN_VALUE / 2;

    /** Feeds one sample (the game time, the total experience points and the level); returns whether the bar should flash now. */
    boolean sample(long now, int totalPoints, int levels) {
      if (total != Integer.MIN_VALUE && (totalPoints != total || levels != level)) changed = now;
      total = totalPoints;
      level = levels;
      return now >= changed && now - changed < TICKS;
    }

    void reset() {
      total = level = Integer.MIN_VALUE;
      changed = Long.MIN_VALUE / 2;
    }
  }
}
