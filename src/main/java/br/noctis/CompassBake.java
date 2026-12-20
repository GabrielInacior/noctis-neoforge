package br.noctis;

/**
 * Draws the compass strip once: the ticks and the letters of one full turn plus one screen's width, as ARGB pixels, so the game can show
 * the compass with a single picture whose source x follows the yaw ({@link CompassMath}). No client imports: the result is a plain int array
 * the tests can read. The letters come from a pair of pixel fonts drawn here (5 by 7 for the four points, 3 by 5 for the two-letter
 * points in between), so the language can change the letters: pt_br reads Norte, Leste, Sul, Oeste as N, L, S, O.
 */
final class CompassBake {
  private CompassBake() {}

  static final int W = CompassMath.TEX_W, H = CompassMath.HEIGHT;
  static final int TICK = 0xffd8ccbc, LETTER = 0xfff6ead8, SHADOW = 0xb4060309;

  private static final String[][] BIG = {
    {"X...X", "XX..X", "XX..X", "X.X.X", "X..XX", "X..XX", "X...X"}, // N
    {"XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"}, // E
    {".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."}, // S
    {"X...X", "X...X", "X...X", "X.X.X", "X.X.X", "XX.XX", "X...X"}, // W
    {"X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"}, // L
    {".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."} // O
  };
  private static final String[][] SMALL = {
    {"X.X", "XXX", "XXX", "X.X", "X.X"}, // N
    {"XXX", "X..", "XX.", "X..", "XXX"}, // E
    {".XX", "X..", "XXX", "..X", "XX."}, // S
    {"X.X", "X.X", "XXX", "XXX", "X.X"}, // W
    {"X..", "X..", "X..", "X..", "XXX"}, // L
    {"XXX", "X.X", "X.X", "X.X", "XXX"} // O
  };

  /** Index into the fonts of a letter: N E S W L O, or -1. */
  static int glyph(char c) {
    return "NESWLO".indexOf(Character.toUpperCase(c));
  }

  /**
   * The strip for four letters (north, east, south, west, each one character of the language). Index {@code y * W + x}; pixel x is yaw * 2
   * degrees (mod a turn), so south (yaw 0) is at x 0 and 720, west at 180, north at 360, east at 540.
   */
  static int[] bake(String north, String east, String south, String west) {
    int[] px = new int[W * H];
    // ticks: every 5 degrees, longer every 15 and again every 45; the four points have letters instead
    for (int yaw = 0; yaw < 360; yaw += 5) {
      if (yaw % 90 == 0) continue;
      int len = yaw % 45 == 0 ? 7 : yaw % 15 == 0 ? 5 : 3, a = yaw % 45 == 0 ? 255 : yaw % 15 == 0 ? 210 : 140;
      for (int rep = 0; rep < 2; rep++) {
        int x = yaw * CompassMath.PPD + rep * CompassMath.TURN;
        for (int dy = 0; dy < len; dy++) put(px, x, H - 2 - dy, TICK & 0xffffff | a << 24);
      }
    }
    // the four points, south at yaw 0, west 90, north 180, east 270: a big letter with a short tick under it
    String[] names = {south, west, north, east};
    for (int i = 0; i < 4; i++) {
      int g = glyph(names[i].isEmpty() ? '?' : names[i].charAt(0));
      if (g < 0) g = i == 0 ? 2 : i == 1 ? 3 : i == 2 ? 0 : 1;
      for (int rep = 0; rep < 2; rep++) {
        int cx = i * 90 * CompassMath.PPD + rep * CompassMath.TURN;
        glyph(px, BIG[g], cx - 2, 2, true);
        for (int dy = 0; dy < 3; dy++) put(px, cx, H - 2 - dy, TICK);
      }
    }
    // the points in between, two small letters each: NE, SE, SW, NW at yaw 225, 315, 45, 135
    String[] first = {north, south, south, north}, second = {east, east, west, west};
    int[] yaws = {225, 315, 45, 135};
    for (int i = 0; i < 4; i++) {
      int a = glyph(first[i].isEmpty() ? '?' : first[i].charAt(0)), b = glyph(second[i].isEmpty() ? '?' : second[i].charAt(0));
      if (a < 0 || b < 0) continue;
      for (int rep = 0; rep < 2; rep++) {
        int cx = yaws[i] * CompassMath.PPD + rep * CompassMath.TURN;
        glyph(px, SMALL[a], cx - 4, 2, true);
        glyph(px, SMALL[b], cx, 2, true);
      }
    }
    return px;
  }

  private static void glyph(int[] px, String[] rows, int x, int y, boolean shadow) {
    if (shadow)
      for (int r = 0; r < rows.length; r++)
        for (int c = 0; c < rows[r].length(); c++) if (rows[r].charAt(c) == 'X') put(px, x + c + 1, y + r + 1, SHADOW);
    for (int r = 0; r < rows.length; r++)
      for (int c = 0; c < rows[r].length(); c++) if (rows[r].charAt(c) == 'X') put(px, x + c, y + r, LETTER);
  }

  private static void put(int[] px, int x, int y, int argb) {
    if (x < 0 || x >= W || y < 0 || y >= H) return;
    int old = px[y * W + x];
    // a shadow never paints over a lit pixel
    if (old >>> 24 > 0 && argb == SHADOW) return;
    px[y * W + x] = argb;
  }

  /** Converts an ARGB pixel to the ABGR a NativeImage wants. */
  static int abgr(int argb) {
    return argb & 0xff00ff00 | (argb >> 16 & 255) | (argb & 255) << 16;
  }
}
