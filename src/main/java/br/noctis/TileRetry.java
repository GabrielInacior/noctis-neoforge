package br.noctis;

/**
 * When a tile that failed to build or to upload may be asked for again (docs/ATLAS.md section 4). Without it a bake that threw cleared the tile's
 * "pending" mark and the next frame asked for the same tile again, every frame, for ever. A failure now waits {@code BASE} frames, then twice as long,
 * and so on up to {@code MAX} frames; after {@link #CAP} failures in a row the tile is left alone until the terrain under it changes (one more try
 * for each new version of the data). A success forgets everything. Pure arithmetic, tested without a graphics card.
 */
final class TileRetry {
  static final int CAP = 6;
  static final long BASE = 30, MAX = 1920;

  int failures;
  long retryAt;
  long failedFor = Long.MIN_VALUE;

  /** Frames to wait after the n-th failure in a row (n from 1): 30, 60, 120, ... capped at {@link #MAX}. */
  static long delay(int n) {
    if (n <= 0) return 0;
    return Math.min(MAX, BASE << Math.min(n - 1, 20));
  }

  /** Whether the tile may be built now: no failure, or the wait is over, or it gave up and the data it failed on has since changed. */
  boolean allowed(long frame, long dataVersion) {
    if (failures == 0) return true;
    if (failures >= CAP) return dataVersion != failedFor;
    return frame >= retryAt;
  }

  void fail(long frame, long dataVersion) {
    failures = Math.min(CAP, failures + 1);
    failedFor = dataVersion;
    retryAt = frame + delay(failures);
  }

  void ok() {
    failures = 0;
    retryAt = 0;
    failedFor = Long.MIN_VALUE;
  }

  boolean gaveUp() {
    return failures >= CAP;
  }

  /**
   * Whether the pass that drops the tiles over the cap should run: only when there is something to drop and something changed since it last ran (the
   * number of tiles, or {@code 30} frames) so a view that needs more tiles than the cap does not copy and sort them all every frame.
   */
  static boolean shouldEvict(int size, int cap, int lastSize, long frame, long lastFrame) {
    return size > cap && (size != lastSize || frame - lastFrame >= 30 || frame < lastFrame);
  }
}
