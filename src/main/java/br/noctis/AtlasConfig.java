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
      B.comment("Width of the compass strip as a percent of the screen width (it stays between 140 and 560 GUI pixels).").defineInRange("compassWidth", 34, 15, 70);

  static final ModConfigSpec.IntValue COMPASS_OPACITY =
      B.comment("How solid the compass is, in percent. 100 is whole, 25 lets the world show through.").defineInRange("compassOpacity", 100, 25, 100);

  static final ModConfigSpec.EnumValue<AtlasOptions.Distances> COMPASS_DISTANCES =
      B.comment("Distance under the compass markers: OFF, FOCUS (only the followed quest, the default) or ALL (every marker).").defineEnum("compassDistances", AtlasOptions.Distances.FOCUS);

  static final ModConfigSpec.BooleanValue COMPASS_QUESTS = B.comment("Show quest places on the compass.").define("compassQuests", true);
  static final ModConfigSpec.EnumValue<AtlasOptions.Plate> POWER_PLATE =
      B.comment("Where the pact's power plate (energy and the selected art) is drawn: LEFT of the hotbar (the default), RIGHT of it, or OFF. The shapeshift timer stays either way.").defineEnum("powerPlate", AtlasOptions.Plate.LEFT);

  static final ModConfigSpec.BooleanValue DEATH_MARK =
      B.comment("Put a waypoint where you fall. The server honours it: with this off no death waypoint is made (the setting is sent to the server when you join and when you change it).").define("deathMark", true);

  static final ModConfigSpec.BooleanValue COMPASS_PLACES = B.comment("Show the nearest discovered places on the compass.").define("compassPlaces", true);
  static final ModConfigSpec.BooleanValue COMPASS_NEMESIS = B.comment("Show the tracked Nemesis on the compass.").define("compassNemesis", true);
  static final ModConfigSpec.BooleanValue COMPASS_MARKS = B.comment("Show your waypoints on the compass.").define("compassWaypoints", true);
  static final ModConfigSpec.BooleanValue COMPASS_DEATH = B.comment("Show the place where you fell and your bed on the compass.").define("compassDeath", true);

  static final ModConfigSpec.EnumValue<AtlasOptions.Style> COMPASS_STYLE =
      B.comment("Compass icons: SKYRIM (the default) draws white and pale grey pictograms told apart by shape and brightness, COLOURED tints them with the colour of the group, house or waypoint.").defineEnum("compassStyle", AtlasOptions.Style.SKYRIM);

  static final ModConfigSpec.BooleanValue COMPASS_DOT =
      B.comment("In the SKYRIM style, a tiny dot in the colour you chose under each waypoint on the compass. Off by default for the strict white look.").define("compassWaypointDot", false);

  static final ModConfigSpec.EnumValue<AtlasOptions.Side> BLOOD_LEVEL =
      B.comment("The Blood Level readout beside the compass: RIGHT, LEFT or OFF.").defineEnum("bloodLevel", AtlasOptions.Side.RIGHT);

  static final ModConfigSpec.IntValue COMPASS_LOCATIONS =
      B.comment("How many discovered places the compass shows at once, the nearest first. The followed quest and the tracked Nemesis are always shown.").defineInRange("compassLocations", 3, 0, 8);

  static final ModConfigSpec.BooleanValue DISCOVERY_LINE =
      B.comment("Show the line 'Discovered: <place>' when a place is found.").define("discoveryLine", true);

  static final ModConfigSpec.EnumValue<Quality> MAP_QUALITY =
      B.comment(
              "World map quality. LOW draws a flat map from one small picture per tile (no 3D, the cheapest, for very weak graphics cards).",
              "MEDIUM draws the block relief with columns of four blocks at best (the default). HIGH uses columns of two blocks and keeps more tiles in memory.")
          .defineEnum("mapQuality", Quality.MEDIUM);

  static final ModConfigSpec.BooleanValue MAP_VOXELS =
      B.comment(
              "The 3D map shows the real world block by block (buildings, builds, terrain). Off: the older column relief with structure miniatures, and nothing 3D is collected.")
          .define("mapVoxels", true);

  static final ModConfigSpec.IntValue MAP_DETAIL =
      B.comment("How far the 3D map keeps fine detail, in percent. Higher is sharper at a distance and costs more memory and triangles.").defineInRange("mapDetail", 100, 50, 200);

  static boolean voxels() {
    return get(MAP_VOXELS, true);
  }

  static final ModConfigSpec.IntValue MAP_CACHE_MB =
      B.comment("Most memory the explored terrain may take, in megabytes (about 250 bytes per explored chunk, so 64 MB is more than 250000 chunks).").defineInRange("mapCacheMb", 64, 8, 512);

  static final ModConfigSpec.IntValue MAP_DISK_MB =
      B.comment("Most disk the explored terrain may take per world, in megabytes. The oldest region files go first.").defineInRange("mapDiskMb", 128, 8, 2048);

  static final ModConfigSpec.BooleanValue WORLD_MARKS =
      B.comment("Show your waypoints in the world: a small marker with the name and the distance floating where each one is, and a thin beam. Off by default (the compass already shows them); it costs nothing while off.").define("worldMarks", false);

  static final ModConfigSpec.IntValue WORLD_MARKS_MAX =
      B.comment("Most waypoints drawn in the world at once, the nearest first (the strict budget of the markers).").defineInRange("worldMarksMax", 6, 1, 16);

  static final ModConfigSpec.IntValue WORLD_MARKS_FADE =
      B.comment("Distance in blocks where the markers in the world are faintest (they start to fade a sixth of the way).").defineInRange("worldMarksFade", 1500, 300, 5000);

  static final ModConfigSpec.BooleanValue VANILLA_BARS =
      B.comment("Leave the vanilla locator bar and experience bar exactly as the game draws them (the Skyrim style compass stays on its own).").define("vanillaBars", false);

  static final ModConfigSpec.EnumValue<AtlasOptions.Declutter> MAP_LABELS =
      B.comment("How many names the map writes: FEW, NORMAL or MANY. The name under the pointer is always written.").defineEnum("mapLabels", AtlasOptions.Declutter.NORMAL);

  static final ModConfigSpec.BooleanValue MODEL_HIDES_ICON =
      B.comment("When a structure model is drawn big on the map, hide its flat icon (the name stays). Off by default: the icon floats above the model.").define("mapModelHidesIcon", false);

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

  static final ModConfigSpec.BooleanValue WALLET =
      B.comment("Show the silver wallet under the inventory (read only).").define("walletInInventory", true);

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
      return false;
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
        filters = AtlasFilter.upgrade(FILTERS.get());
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

  /** The strip's width setting, a percent of the screen. */
  static int width() {
    return get(COMPASS_WIDTH, 34);
  }

  static int opacity() {
    return get(COMPASS_OPACITY, 100);
  }

  static AtlasOptions.Distances distances() {
    return get(COMPASS_DISTANCES, AtlasOptions.Distances.FOCUS);
  }

  static AtlasOptions.Style style() {
    return get(COMPASS_STYLE, AtlasOptions.Style.SKYRIM);
  }

  static boolean dot() {
    return get(COMPASS_DOT, false);
  }

  static AtlasOptions.Plate plate() {
    return get(POWER_PLATE, AtlasOptions.Plate.LEFT);
  }

  static boolean deathMark() {
    return get(DEATH_MARK, true);
  }

  static AtlasOptions.Side bloodLevel() {
    return get(BLOOD_LEVEL, AtlasOptions.Side.RIGHT);
  }

  static AtlasOptions.Declutter labels() {
    return get(MAP_LABELS, AtlasOptions.Declutter.NORMAL);
  }

  static boolean modelHidesIcon() {
    return get(MODEL_HIDES_ICON, false);
  }

  static int worldMarksFade() {
    return get(WORLD_MARKS_FADE, 1500);
  }

  static boolean vanillaBars() {
    return get(VANILLA_BARS, false);
  }

  /** A setting's value, or the default while the settings are not loaded. */
  static <T> T get(ModConfigSpec.ConfigValue<T> v, T dflt) {
    try {
      return v.get();
    } catch (IllegalStateException | NullPointerException e) {
      return dflt;
    }
  }

  /** Writes a setting and saves it; the value takes effect at once (nothing caches it but {@link #filters()}). */
  static <T> void put(ModConfigSpec.ConfigValue<T> v, T value) {
    try {
      v.set(value);
      v.save();
    } catch (IllegalStateException | NullPointerException e) {
      // settings not loaded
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
