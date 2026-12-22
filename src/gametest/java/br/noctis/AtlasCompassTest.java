package br.noctis;

import static br.noctis.AtlasTest.check;

/** The compass arithmetic, the baked strip and a micro-benchmark of what the compass does per frame and per five-hertz refresh (docs/ATLAS.md section 3 and 6). */
final class AtlasCompassTest {
  private AtlasCompassTest() {}

  /** The experience flash when the vanilla method is gone (docs/ATLAS.md section 2). */
  private static void xpWatch() {
    var w = new CompassMath.XpWatch();
    check(!w.sample(1000, 50, 3), "The first sample after a login is not a change");
    check(!w.sample(1001, 50, 3), "No change, no flash");
    check(w.sample(1002, 60, 3) && w.sample(1050, 60, 3) && w.sample(1101, 60, 3), "A change shows the experience bar for five seconds");
    check(!w.sample(1102, 60, 3), "and then the locator comes back");
    check(w.sample(1200, 60, 4), "A level up flashes again");
    w.reset();
    check(!w.sample(2000, 0, 0) && !w.sample(2001, 0, 0), "A reset forgets the old samples");
    check(!w.sample(5, 0, 0), "A clock that goes back (another world) with the same experience does not flash");
  }

  static void run() {
    xpWatch();
    math();
    bake();
    nearest();
    bench();
  }

  static void math() {
    // yaw 0 faces south. A point to the south is dead ahead, to the east on the left, to the west on the right, to the north behind.
    check(CompassMath.offset(0, CompassMath.bearing(0, 100)) == 0, "A point to the south is at the middle when facing south");
    check(CompassMath.offset(0, CompassMath.bearing(100, 0)) == -180, "East is 90 degrees to the left when facing south: " + CompassMath.offset(0, CompassMath.bearing(100, 0)));
    check(CompassMath.offset(0, CompassMath.bearing(-100, 0)) == 180, "West is 90 degrees to the right when facing south");
    check(Math.abs(CompassMath.offset(0, CompassMath.bearing(0, -100))) == 360, "North is behind, 180 degrees away: " + CompassMath.offset(0, CompassMath.bearing(0, -100)));
    // facing east (yaw -90) the east point is ahead
    check(CompassMath.offset(-90, CompassMath.bearing(100, 0)) == 0, "East is ahead when facing east");
    // wrap-around: yaw 350 and a marker at yaw 10 are 20 degrees apart, not 340
    check(CompassMath.offset(350, 10) == 40, "A marker 20 degrees to the right across the seam is 40 px: " + CompassMath.offset(350, 10));
    check(CompassMath.offset(10, 350) == -40, "and 20 degrees to the left across the seam");
    check(CompassMath.offset(-170, 170) == -40 && CompassMath.offset(170, -170) == 40, "wrap at plus and minus 180");
    check(CompassMath.wrap360(-1) == 359f && CompassMath.wrap360(721) == 1f && CompassMath.wrap360(0) == 0f, "wrap360");
    check(CompassMath.delta(0, 180) == 180f && CompassMath.delta(180, 0) == 180f, "A half turn is plus 180 either way");
    // the source x of the strip: south at 0, one turn is 720 px, the window never leaves the picture
    for (int w = 160; w <= CompassMath.MAX_WIDTH; w += 40)
      for (int yaw = -720; yaw <= 720; yaw += 7) {
        int x = CompassMath.sourceX(yaw, w);
        if (x < 0 || x + w > CompassMath.TEX_W) {
          check(false, "sourceX stays on the picture: yaw " + yaw + " width " + w + " -> " + x);
          return;
        }
      }
    check(CompassMath.sourceX(0, 300) == CompassMath.TURN - 150 && CompassMath.sourceX(180, 300) == 360 - 150, "South (yaw 0) is at x 0 and wraps below it");
    check(CompassMath.sourceX(90, 300) == 180 - 150, "West (yaw 90) is at x 180 on the strip");
    // fade with distance
    check(CompassMath.alpha(10, 50, 500, 96) == 255 && CompassMath.alpha(50, 50, 500, 96) == 255, "Close markers are solid");
    check(CompassMath.alpha(500, 50, 500, 96) == 96 && CompassMath.alpha(9999, 50, 500, 96) == 96, "Far markers stop at the minimum alpha");
    int prev = 256;
    boolean mono = true;
    for (int d = 0; d <= 600; d += 5) {
      int a = CompassMath.alpha(d, 50, 500, 96);
      if (a > prev) mono = false;
      prev = a;
    }
    check(mono, "The distance fade never brightens with distance");
    check(CompassMath.tier(10) == 0 && CompassMath.tier(200) == 1, "Size tiers");
    check(CompassMath.withAlpha(0xff112233, 128) >>> 24 == 128 && (CompassMath.withAlpha(0xff112233, 128) & 0xffffff) == 0x112233, "withAlpha keeps the colour");
    boolean edges = true;
    for (int s = 1; s < CompassMath.SLICES; s++) edges &= CompassMath.edgeAlpha(s) > CompassMath.edgeAlpha(s - 1);
    check(edges && CompassMath.edgeAlpha(CompassMath.SLICES - 1) < 255, "The edge fade grows toward the middle");
  }

  static void bake() {
    int[] en = CompassBake.bake("N", "E", "S", "W");
    check(en.length == CompassBake.W * CompassBake.H, "The strip has one int per pixel");
    // the seam: the second turn repeats the first for as far as the picture goes
    boolean seam = true;
    for (int y = 0; y < CompassBake.H && seam; y++)
      for (int x = 0; x < CompassMath.TEX_W - CompassMath.TURN && seam; x++) seam = en[y * CompassBake.W + x] == en[y * CompassBake.W + x + CompassMath.TURN];
    check(seam, "The second turn of the strip repeats the first (no seam)");
    // each of the four points has lit pixels in its letter box, and the box of a point holds different pixels in pt_br letters
    int[] cardinal = {0, 90, 180, 270};
    for (int yaw : cardinal) check(lit(en, yaw * CompassMath.PPD - 2, 1, 5, 7) > 8, "A letter stands at yaw " + yaw);
    int[] pt = CompassBake.bake("N", "L", "S", "O");
    check(!java.util.Arrays.equals(en, pt), "pt_br letters change the strip");
    check(lit(pt, 270 * CompassMath.PPD - 2, 1, 5, 7) != lit(en, 270 * CompassMath.PPD - 2, 1, 5, 7), "East reads L in pt_br");
    // ticks at 5 degree steps, longer at 15 and 45
    check(tick(en, 5 * CompassMath.PPD) == 2 && tick(en, 15 * CompassMath.PPD) == 3 && tick(en, 45 * CompassMath.PPD) == 5, "Tick lengths 2, 3 and 5 px at 5, 15 and 45 degrees");
    check(tick(en, 7 * CompassMath.PPD) == 0, "No tick between the 5 degree marks");
    // the two letters of the points in between
    check(lit(en, 225 * CompassMath.PPD - 4, 1, 7, 5) > 8, "Two small letters stand at yaw 225");
    // nothing escapes the picture, every pixel is transparent or a known colour family (light parchment or the dark shadow)
    boolean ok = true;
    for (int px : en) if (px != 0 && (px >>> 24) < 0x10) ok = false;
    check(ok, "The strip holds no near-invisible pixels");
  }

  static int lit(int[] px, int x0, int y0, int w, int h) {
    int c = 0;
    for (int y = y0; y < y0 + h; y++)
      for (int x = x0; x < x0 + w; x++) {
        int v = px[y * CompassBake.W + (x + CompassMath.TURN) % CompassMath.TURN];
        if ((v >>> 24) == 0xff && (v & 0xffffff) == (CompassBake.LETTER & 0xffffff)) c++;
      }
    return c;
  }

  static int tick(int[] px, int x) {
    int len = 0;
    for (int y = CompassBake.H - 2; y >= 0; y--) {
      int v = px[y * CompassBake.W + x];
      if ((v >>> 24) == 0 || (v & 0xffffff) != (CompassBake.TICK & 0xffffff)) break;
      len++;
    }
    return len;
  }

  static void nearest() {
    var keys = new long[40];
    for (int i = 0; i < keys.length; i++) keys[i] = Atlas.pack(i % 2 == 0 ? 0 : 1, i % 50, i * 100 - 2000, (i * 37) % 900);
    var out = new int[5];
    var d2 = new long[5];
    int n = CompassMath.nearest(keys, 0, 0, 0, 3, out, d2);
    check(n == 3, "nearest returns the asked count: " + n);
    check(d2[0] <= d2[1] && d2[1] <= d2[2], "nearest is ordered");
    for (int k = 0; k < n; k++) check(Atlas.packDim(keys[out[k]]) == 0, "nearest keeps to the dimension");
    // brute force
    long best = Long.MAX_VALUE;
    for (long k : keys) if (Atlas.packDim(k) == 0) best = Math.min(best, (long) Atlas.packX(k) * Atlas.packX(k) + (long) Atlas.packZ(k) * Atlas.packZ(k));
    check(d2[0] == best, "nearest finds the true nearest");
    check(CompassMath.nearest(new long[0], 0, 0, 0, 3, out, d2) == 0, "no places, no result");
    check(CompassMath.nearest(keys, 3, 0, 0, 3, out, d2) == 0, "a dimension without places");
  }

  // ------------------------------------------------------------------ micro-benchmark

  static volatile int sink;

  /**
   * Costs on this machine's CPU, in a server test, so only the arithmetic is measured (the GPU draws 13 strip slices and at most 16 icons
   * with the batched GUI pipeline; that is measured in a client, see docs/ATLAS.md).
   */
  static void bench() {
    int[] icon = new int[16];
    double[] wx = new double[16], wz = new double[16];
    int[] dist = new int[16];
    for (int i = 0; i < 16; i++) {
      wx[i] = (i * 733) % 900 - 450;
      wz[i] = (i * 419) % 900 - 450;
      dist[i] = (int) Math.sqrt(wx[i] * wx[i] + wz[i] * wz[i]);
    }
    // per frame: yaw to source x, 16 markers to an offset and an alpha, 13 slice alphas
    int acc = 0;
    for (int warm = 0; warm < 200000; warm++) acc += frame(wx, wz, dist, warm * .37f);
    int frames = 2_000_000;
    long t0 = System.nanoTime();
    for (int f = 0; f < frames; f++) acc += frame(wx, wz, dist, f * .37f);
    long frameNs = (System.nanoTime() - t0) / frames;
    // the five-hertz refresh: the nearest 3 of 4096 discovered places
    var keys = new long[Atlas.MAX_FOUND];
    for (int i = 0; i < keys.length; i++) keys[i] = Atlas.pack(i % 3 == 0 ? 0 : 1, i % 90, (i * 7919) % 60000 - 30000, (i * 104729) % 60000 - 30000);
    var out = new int[8];
    var d2 = new long[8];
    for (int warm = 0; warm < 2000; warm++) acc += CompassMath.nearest(keys, 0, warm, -warm, 3, out, d2);
    int runs = 20000;
    t0 = System.nanoTime();
    for (int f = 0; f < runs; f++) acc += CompassMath.nearest(keys, 0, f * 3, -f, 3, out, d2);
    long nearNs = (System.nanoTime() - t0) / runs;
    // the bake, once per language
    t0 = System.nanoTime();
    for (int f = 0; f < 200; f++) acc += CompassBake.bake("N", "E", "S", "W").length;
    long bakeUs = (System.nanoTime() - t0) / 200 / 1000;
    sink = acc;
    AtlasTest.LOG.info(
        "[AtlasBench] compass per frame: {} ns of arithmetic for 16 markers + the strip (allocation free); refresh at 5 Hz: nearest 3 of {} places {} ns; strip bake {} us for {}x{} px ({} KB)",
        frameNs, keys.length, nearNs, bakeUs, CompassBake.W, CompassBake.H, CompassBake.W * CompassBake.H * 4 / 1024);
    check(frameNs < 20_000, "The compass arithmetic costs under 20 us a frame: " + frameNs + " ns");
    check(nearNs < 200_000, "Picking the nearest places costs under 200 us: " + nearNs + " ns");
  }

  private static int frame(double[] wx, double[] wz, int[] dist, float yaw) {
    int acc = CompassMath.sourceX(yaw, 300);
    for (int i = 0; i < 16; i++) {
      float b = CompassMath.bearing(wx[i], wz[i]);
      acc += CompassMath.offset(yaw, b) + CompassMath.alpha(dist[i], 96, 900, 96);
    }
    for (int s = 0; s < CompassMath.SLICES; s++) acc += CompassMath.edgeAlpha(s);
    return acc;
  }
}
