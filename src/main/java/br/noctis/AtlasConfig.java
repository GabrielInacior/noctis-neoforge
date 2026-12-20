package br.noctis;

import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * Settings of the compass and the world map, in config/noctis-atlas.toml (client side, never sent to a server). The defaults are the ones in
 * docs/ATLAS.md: the compass is on for everyone, the map runs at medium quality.
 */
final class AtlasConfig {
  private AtlasConfig() {}

  /** How the world map is drawn. LOW is a flat map (one picture per tile, no 3D), MEDIUM a relief with a four block grid, HIGH a two block grid. */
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
              "MEDIUM draws the relief on a four block grid (the default). HIGH uses a two block grid and keeps more tiles in memory.")
          .defineEnum("mapQuality", Quality.MEDIUM);

  static final ModConfigSpec.IntValue MAP_CACHE_MB =
      B.comment("Most memory the explored terrain may take, in megabytes (about 250 bytes per explored chunk, so 64 MB is more than 250000 chunks).").defineInRange("mapCacheMb", 64, 8, 512);

  static final ModConfigSpec.IntValue MAP_DISK_MB =
      B.comment("Most disk the explored terrain may take per world, in megabytes. The oldest region files go first.").defineInRange("mapDiskMb", 128, 8, 2048);

  static final ModConfigSpec SPEC = B.build();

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
