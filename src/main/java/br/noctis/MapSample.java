package br.noctis;

import net.minecraft.world.level.material.MapColor;

/**
 * One sample of the world map: what the map remembers of a column of blocks, packed in an int so a chunk is 64 ints (256 bytes) and no
 * BlockState or object is kept. A chunk is an 8 by 8 lattice with two blocks between samples (docs/ATLAS.md section 4).
 *
 * <pre>
 *  bits 0-8   height + 64 (0 to 511), the ground, or the water surface for a lake or sea
 *  bits 9-14  the map colour id of the ground (net.minecraft.world.level.material.MapColor, 0 to 63)
 *  bit  15    water on top
 *  bits 16-23 depth of the water in blocks (0 to 255)
 *  bit  24    known (an unexplored sample is 0)
 *  bit  25    the colour is a canopy (leaves): the height is the ground below it
 * </pre>
 */
final class MapSample {
  private MapSample() {}

  /** Lattice cells along a chunk, and the blocks between two samples. */
  static final int PER_CHUNK = 8, STEP = 2, CHUNK_SAMPLES = PER_CHUNK * PER_CHUNK;
  static final int MIN_Y = -64, MAX_H = 511;
  static final int KNOWN = 1 << 24, WATER = 1 << 15, CANOPY = 1 << 25;

  static int pack(int y, int color, boolean water, int depth, boolean canopy) {
    int h = Math.clamp(y - MIN_Y, 0, MAX_H);
    return h | (color & 63) << 9 | (water ? WATER : 0) | Math.clamp(depth, 0, 255) << 16 | KNOWN | (canopy ? CANOPY : 0);
  }

  static boolean known(int s) {
    return (s & KNOWN) != 0;
  }

  static int height(int s) {
    return (s & 511) + MIN_Y;
  }

  static int color(int s) {
    return s >> 9 & 63;
  }

  static boolean water(int s) {
    return (s & WATER) != 0;
  }

  static int depth(int s) {
    return s >> 16 & 255;
  }

  static boolean canopy(int s) {
    return (s & CANOPY) != 0;
  }

  /** The quantisation used by the pack: a height in blocks, clamped to the range the sample holds. */
  static int quantise(int y) {
    return Math.clamp(y, MIN_Y, MIN_Y + MAX_H);
  }

  // ------------------------------------------------------------------ colour

  /** The graded palette: the 64 map colours pulled a little toward warm parchment so a land of greens and greys reads as one old map. Opaque ARGB. */
  static final int[] PALETTE = new int[64];

  static {
    for (int i = 0; i < 64; i++) PALETTE[i] = grade(MapColor.byId(i).col, i);
  }

  private static int grade(int rgb, int id) {
    if (id == 0) return 0xff2a2430;
    int r = rgb >> 16 & 255, g = rgb >> 8 & 255, b = rgb & 255;
    int grey = (r * 30 + g * 59 + b * 11) / 100;
    // 42 percent toward the grey, a touch darker, then 20 percent toward a warm sepia: the land of an old painted map, not lime and neon
    r = (r + (grey - r) * 42 / 100) * 92 / 100;
    g = (g + (grey - g) * 42 / 100) * 92 / 100;
    b = (b + (grey - b) * 42 / 100) * 92 / 100;
    r = r + (214 - r) * 20 / 100;
    g = g + (190 - g) * 20 / 100;
    b = b + (146 - b) * 20 / 100;
    return 0xff000000 | r << 16 | g << 8 | b;
  }

  /** Water: a deep blue-green fading to a paler shallow colour by depth (0 to 40 blocks). */
  static int waterColor(int depth) {
    int d = Math.clamp(depth, 0, 40);
    int r = 92 - d * 52 / 40, g = 126 - d * 66 / 40, b = 138 - d * 56 / 40;
    return 0xff000000 | r << 16 | g << 8 | b;
  }

  /** The colour of a sample before light: its ground colour, or the water tinted by the bed. */
  static int base(int s) {
    if (!known(s)) return 0xff15110e;
    if (!water(s)) return PALETTE[color(s)];
    int w = waterColor(depth(s)), bed = PALETTE[color(s)];
    int t = Math.max(0, 40 - depth(s)) * 22 / 40; // up to 22 percent of the bed shows through shallow water
    return mix(w, bed, t);
  }

  /** Linear mix of two opaque colours; {@code t} is the share of {@code b} in percent. */
  static int mix(int a, int b, int t) {
    int r = (a >> 16 & 255) * (100 - t) / 100 + (b >> 16 & 255) * t / 100;
    int g = (a >> 8 & 255) * (100 - t) / 100 + (b >> 8 & 255) * t / 100;
    int bl = (a & 255) * (100 - t) / 100 + (b & 255) * t / 100;
    return 0xff000000 | r << 16 | g << 8 | bl;
  }

  /** Scales the colour by {@code light} in 1/256 (256 is unchanged). */
  static int lit(int argb, int light) {
    int r = Math.min(255, (argb >> 16 & 255) * light >> 8), g = Math.min(255, (argb >> 8 & 255) * light >> 8), b = Math.min(255, (argb & 255) * light >> 8);
    return argb & 0xff000000 | r << 16 | g << 8 | b;
  }
}
