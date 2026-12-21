package br.noctis;

/**
 * Which structure miniatures the map draws in a frame and how (docs/ATLAS.md section 13): the pure rules, no client imports, so a GameTest runs them. The
 * rules are the budget of the layer: a switch (the filter), a cap that follows the quality, a level of detail that follows the size on the screen, and the
 * nearest first. Nothing here allocates: the caller hands in the scratch arrays.
 */
final class MiniPick {
  private MiniPick() {}

  /** What to draw for one miniature: nothing, a single block with the colour of the structure, the model at half the detail (cells of twice the size), or the whole model. */
  static final byte SKIP = 0, BLOCK = 1, COARSE = 2, FULL = 3;

  /** GUI pixels (the long side of the footprint on the screen) below which a model is not drawn, from which it is one block, from which it is the coarse model, and from which it is the whole model. */
  static final float MIN_PIXELS = 5f, COARSE_PIXELS = 12f, FULL_PIXELS = 26f;
  /** From this many pixels the model is big enough to stand in for the flat icon when the player asked for that. */
  static final float ICON_PIXELS = 60f;

  /** How many models the map draws at once: none on LOW (the flat map has no 3D), 24 on MEDIUM, 64 on HIGH. */
  static int cap(AtlasConfig.Quality q) {
    return switch (q) {
      case LOW -> 0;
      case MEDIUM -> 24;
      case HIGH -> 64;
    };
  }

  /** Whether the layer is drawn at all: the filter switch is on, the map is the relief (not the flat one), and the file of models loaded. The first test is the switch. */
  static boolean active(long filterBits, boolean flat, AtlasConfig.Quality q, boolean loaded) {
    return AtlasFilter.on(filterBits, AtlasFilter.MODELS) && !flat && loaded && cap(q) > 0;
  }

  /** The level of detail for a footprint of {@code pixels} screen pixels on its long side. */
  static byte lod(float pixels) {
    return pixels < MIN_PIXELS ? SKIP : pixels < COARSE_PIXELS ? BLOCK : pixels < FULL_PIXELS ? COARSE : FULL;
  }

  /** Whether a model of this size on the screen replaces the flat icon when the setting says so. */
  static boolean replacesIcon(float pixels) {
    return pixels >= ICON_PIXELS;
  }

  /**
   * The indices of the models to draw, nearest first, at most {@code cap}: those of {@code n} candidates whose level of detail is not {@link #SKIP}.
   * {@code keys} is scratch of at least {@code n} longs, {@code out} receives the indices. Returns how many.
   */
  static int select(float[] dist2, byte[] lods, int n, int cap, long[] keys, int[] out) {
    int k = 0;
    for (int i = 0; i < n; i++) if (lods[i] != SKIP) keys[k++] = (long) Float.floatToIntBits(Math.max(0f, dist2[i])) << 32 | i;
    java.util.Arrays.sort(keys, 0, k);
    int m = Math.min(k, Math.max(0, cap));
    for (int i = 0; i < m; i++) out[i] = (int) (keys[i] & 0xffffffffL);
    return m;
  }
}
