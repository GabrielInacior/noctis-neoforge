package br.noctis;

import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * Settings of the compass and the world map, in config/noctis-atlas.toml (client side, never sent to a server). The defaults are the ones in
 * docs/ATLAS.md: the compass is on for everyone, the map runs at medium quality.
 */
final class AtlasConfig {
  private AtlasConfig() {}

  /** How the world map is drawn. LOW is a flat map (one picture per tile, no 3D), MEDIUM the block relief with columns of four blocks at best, HIGH columns of two blocks. */
  enum Quality {
    LOW, MEDIUM, HIGH
  }

  /** Where the compass strip sits. TOP is the top centre of the screen, BOTTOM sits just above the hotbar, where the vanilla locator bar used to be. */
  enum Place {
    TOP, BOTTOM
  }

  static final ModConfigSpec.Builder B = new ModConfigSpec.Builder();

  static final ModConfigSpec.BooleanValue COMPASS =
      B.comment("Draw the compass strip. It is useful to everyone, so it is on by default; the Toggle Compass key flips it in game.").define("compass", true);

  static final ModConfigSpec.EnumValue<Place> COMPASS_PLACE =
      B.comment("TOP puts the compass at the top centre (it moves down under the boss bars); BOTTOM puts it just above the hotbar.").defineEnum("compassPlace", Place.TOP);

  static final ModConfigSpec.IntValue COMPASS_WIDTH =
      B.comment("Width of the compass strip in GUI pixels (it shrinks on a narrow window).").defineInRange("compassWidth", 300, 160, 560);

  static final ModConfigSpec.IntValue COMPASS_LOCATIONS =
      B.comment("How many discovered places the compass shows at once, the nearest first. The followed quest and the tracked Nemesis are always shown.").defineInRange("compassLocations", 3, 0, 8);

  static final ModConfigSpec.BooleanValue DISCOVERY_LINE =
      B.comment("Show the line 'Discovered: <place>' when a place is found.").define("discoveryLine", true);

  static final ModConfigSpec.EnumValue<Quality> MAP_QUALITY =
      B.comment(
              "World map quality. LOW draws a flat map from one small picture per tile (no 3D, the cheapest, for very weak graphics cards).",
              "MEDIUM draws the block relief with columns of four blocks at best (the default). HIGH uses columns of two blocks and keeps more tiles in memory.")
          .defineEnum("mapQuality", Quality.MEDIUM);

  static final ModConfigSpec.IntValue MAP_CACHE_MB =
      B.comment("Most memory the explored terrain may take, in megabytes (about 250 bytes per explored chunk, so 64 MB is more than 250000 chunks).").defineInRange("mapCacheMb", 64, 8, 512);

  static final ModConfigSpec.IntValue MAP_DISK_MB =
      B.comment("Most disk the explored terrain may take per world, in megabytes. The oldest region files go first.").defineInRange("mapDiskMb", 128, 8, 2048);

  static final ModConfigSpec.BooleanValue WORLD_MARKS =
      B.comment("Show your waypoints in the world: a small marker with the name and the distance floating where each one is, and a thin beam.").define("worldMarks", true);

  static final ModConfigSpec.IntValue WORLD_MARKS_MAX =
      B.comment("Most waypoints drawn in the world at once, the nearest first (the strict budget of the markers).").defineInRange("worldMarksMax", 6, 1, 16);

  static final ModConfigSpec.BooleanValue MAP_HINTS =
      B.comment("Show the line of keyboard shortcuts at the bottom of the world map (the H key flips it).").define("mapHints", true);

  static final ModConfigSpec.BooleanValue MAP_PANEL =
      B.comment("Open the side panel (quests, filters, waypoints, legend) when the world map opens.").define("mapPanel", true);

  static final ModConfigSpec.LongValue FILTERS =
      B.comment("What the map and the compass show, as a bit set. Written by the filter panel of the map; delete the line to restore the defaults.").defineInRange("filters", AtlasFilter.DEFAULT, Long.MIN_VALUE, Long.MAX_VALUE);

  static final ModConfigSpec.BooleanValue HIDE_XP =
      B.comment(
              "Also hide the vanilla experience bar and its level number (the bar that flashes for five seconds after you gain experience).",
              "The vanilla locator bar that takes the bar's place on servers is always hidden: the compass replaces it. Blood Level stays on the compass either way.")
          .define("hideExperienceBar", false);

  static final ModConfigSpec SPEC = B.build();

  static boolean hideXp() {
    try {
      return HIDE_XP.get();
    } catch (IllegalStateException | NullPointerException e) {
      return false;
    }
  }

  static boolean worldMarks() {
    try {
      return WORLD_MARKS.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static int worldMarksMax() {
    try {
      return WORLD_MARKS_MAX.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 6;
    }
  }

  static boolean hints() {
    try {
      return MAP_HINTS.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static void hints(boolean on) {
    try {
      MAP_HINTS.set(on);
      MAP_HINTS.save();
    } catch (IllegalStateException | NullPointerException e) {
      // settings not loaded
    }
  }

  static boolean panel() {
    try {
      return MAP_PANEL.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static void panel(boolean on) {
    try {
      MAP_PANEL.set(on);
      MAP_PANEL.save();
    } catch (IllegalStateException | NullPointerException e) {
      // settings not loaded
    }
  }

  private static long filters = Long.MIN_VALUE;

  /** The switches of the filter panel, read from the settings once and then kept (the compass reads this every refresh). */
  static long filters() {
    if (filters == Long.MIN_VALUE) {
      try {
        filters = FILTERS.get();
      } catch (IllegalStateException | NullPointerException e) {
        return AtlasFilter.DEFAULT;
      }
    }
    return filters;
  }

  static void filters(long bits) {
    filters = bits;
    try {
      FILTERS.set(bits);
      FILTERS.save();
    } catch (IllegalStateException | NullPointerException e) {
      // settings not loaded: the value lives until the game closes
    }
  }

  static boolean compass() {
    try {
      return COMPASS.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static Place place() {
    try {
      return COMPASS_PLACE.get();
    } catch (IllegalStateException | NullPointerException e) {
      return Place.TOP;
    }
  }

  static int width() {
    try {
      return COMPASS_WIDTH.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 300;
    }
  }

  static int locations() {
    try {
      return COMPASS_LOCATIONS.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 3;
    }
  }

  static boolean line() {
    try {
      return DISCOVERY_LINE.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static Quality quality() {
    try {
      return MAP_QUALITY.get();
    } catch (IllegalStateException | NullPointerException e) {
      return Quality.MEDIUM;
    }
  }

  static int cacheMb() {
    try {
      return MAP_CACHE_MB.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 64;
    }
  }

  static int diskMb() {
    try {
      return MAP_DISK_MB.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 128;
    }
  }
}
