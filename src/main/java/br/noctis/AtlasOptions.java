package br.noctis;

/**
 * The pure rules behind the options of the compass and the map (docs/ATLAS.md section 12): the clamps, the sizes a percentage of the screen
 * gives, the opacity, and the gates that decide whether anything is drawn at all. No client imports, so the tests run it. Every option is a
 * client setting about drawing: none of them reaches a server and none of them stops the data from arriving.
 */
final class AtlasOptions {
  private AtlasOptions() {}

  /** What the compass writes under a marker. */
  enum Distances {
    OFF, FOCUS, ALL
  }

  /** How the compass draws its markers: SKYRIM is white and pale grey pictograms told apart by shape and brightness; COLOURED tints them with the colour of the group, house or waypoint. */
  enum Style {
    SKYRIM, COLOURED
  }

  /** Where the Blood Level readout sits beside the strip. */
  enum Side {
    OFF, RIGHT, LEFT
  }

  /** How many names the map writes: the number of labels and the lowest rank that is still written when the camera is far. */
  enum Declutter {
    FEW(8, 20), NORMAL(18, 0), MANY(36, -30);

    final int labels, rankShift;

    Declutter(int labels, int rankShift) {
      this.labels = labels;
      this.rankShift = rankShift;
    }
  }

  /** Where the pact's power plate (the energy readout and the selected art) sits: left of the hotbar as before, right of it, or off (the shapeshift timer stays). */
  enum Plate {
    LEFT, RIGHT, OFF
  }

  /**
   * The left edge of the power plate in GUI pixels, and whether it had to move up a row. {@code guiWidth} is the screen, {@code right} the placement,
   * {@code offhandGap} the room the offhand slot takes on the left (30 when it is shown there) and {@code indicator} the room the attack indicator of the hotbar takes
   * on the right of a right-handed player (24 when it is shown). Pure, so the tests run it.
   */
  static int plateX(int guiWidth, Plate side, int offhandGap, int indicator, boolean leftHanded) {
    int plate = 56;
    if (side == Plate.RIGHT) {
      int x = guiWidth / 2 + 91 + 6 + (leftHanded ? offhandGap : indicator);
      return x + plate <= guiWidth - 3 ? x : -1;
    }
    int x = guiWidth / 2 - 151 - (leftHanded ? 0 : offhandGap);
    return x >= 3 ? x : -1;
  }

  /** Narrowest and widest compass strip in GUI pixels (the baked picture is {@link CompassMath#MAX_WIDTH} wide). */
  static final int MIN_STRIP = 140, MAX_STRIP = CompassMath.MAX_WIDTH;

  /** The strip's width for a share of the GUI width (percent), kept inside the strip limits and 40 pixels short of the screen edges. */
  static int stripWidth(int percent, int guiWidth) {
    int w = guiWidth * Math.clamp(percent, 15, 70) / 100;
    w = Math.min(Math.clamp(w, MIN_STRIP, MAX_STRIP), Math.max(60, guiWidth - 40));
    return w & ~1;
  }

  /** Opacity percent (25 to 100) to a 0 to 255 factor. */
  static int opacity(int percent) {
    return Math.clamp(percent, 25, 100) * 255 / 100;
  }

  /** An alpha (0 to 255) scaled by the opacity factor. */
  static int fade(int alpha, int op) {
    return alpha * op / 255;
  }

  /**
   * Whether the compass is drawn this frame. The setting is the first test, so a player who turned the compass off pays for one boolean per
   * frame and nothing else (no projection, no allocation, no clock read).
   */
  static boolean compassActive(boolean setting, boolean world, boolean screenOpen, boolean previewScreen, boolean hideGui, boolean cameraIsPlayer) {
    return setting && world && (!screenOpen || previewScreen) && !hideGui && cameraIsPlayer;
  }

  /** Whether the beacons in the world are drawn this frame: off by default, the setting is the first test. */
  static boolean beaconsActive(boolean setting, boolean world, boolean screenOpen, boolean hideGui, boolean cameraIsPlayer) {
    return setting && world && !screenOpen && !hideGui && cameraIsPlayer;
  }

  /** Whether the vanilla bars are left alone: the player asked for plain vanilla. */
  static boolean vanillaBars(boolean setting) {
    return setting;
  }

  /** Distance where a beacon is faintest, from its setting: the fade starts at a sixth of it and never before 60 blocks. */
  static int fadeFrom(int fadeTo) {
    return Math.max(60, fadeTo / 6);
  }

  static int clampFade(int blocks) {
    return Math.clamp(blocks, 300, 5000);
  }

  /** What the follow key does, from the live state: the id to toggle and the message, or null when there is nothing to follow. Pure over the state. */
  static String[] followTarget(AtlasNet.State st) {
    if (!st.follows().isEmpty()) return new String[] {st.follows().getFirst(), "stop"};
    for (var q : st.quests()) if (!st.follows().contains(q.id())) return new String[] {q.id(), "start"};
    return null;
  }
}
