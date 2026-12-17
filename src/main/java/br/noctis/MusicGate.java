package br.noctis;

/**
 * Hysteresis for a music layer that follows the world: it comes on only after its condition has held for a while, and goes off
 * only after the condition has been absent for a longer while, so a lull between two waves or one stray zombie changes nothing.
 * No client classes here, so it can be tested on the server.
 */
final class MusicGate {
  private final int enter, hold;
  private int run, calm;
  private boolean on;

  MusicGate(int enterTicks, int holdTicks) {
    enter = enterTicks;
    hold = holdTicks;
  }

  boolean on() {
    return on;
  }

  /** Feeds one observation that covers {@code ticks} game ticks and returns whether the layer is on. */
  boolean step(boolean hot, int ticks) {
    if (hot) {
      calm = 0;
      run = Math.min(enter, run + ticks);
      if (run >= enter) on = true;
    } else if (on) {
      calm += ticks;
      if (calm >= hold) reset();
    } else run = Math.max(0, run - ticks);
    return on;
  }

  void reset() {
    run = calm = 0;
    on = false;
  }
}
