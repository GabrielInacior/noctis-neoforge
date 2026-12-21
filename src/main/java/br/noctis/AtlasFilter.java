package br.noctis;

import java.util.Locale;
import java.util.Set;

/**
 * What the map and the compass show (docs/ATLAS.md section 8): one 64 bit word of switches, remembered between sessions in the client settings,
 * and the pure rules that decide whether a marker passes. No client imports, so the tests run it. The categories are the ones the owner asked for:
 * places by realm (vampire, werewolf, hunter) and by kind (towns and strongholds, bosses, dungeons, ruins), quests (followed only or all), Nemesis,
 * waypoints by colour, the player's own places (death and bed), and "only on explored ground". The layers (terrain, markers, grid, fog, labels)
 * live in the same word.
 */
final class AtlasFilter {
  private AtlasFilter() {}

  // ---- categories (bits 0 to 15)
  static final int VAMPIRE = 0, WEREWOLF = 1, HUNTER = 2, TOWNS = 3, BOSSES = 4, DUNGEONS = 5, RUINS = 6, WORLD = 7, QUESTS_ALL = 8, NEMESIS = 9, MARKS = 10, PERSONAL = 11, EXPLORED_ONLY = 12;
  // ---- layers (bits 16 to 23)
  static final int TERRAIN = 16, MARKERS = 17, GRID = 18, FOG = 19, LABELS = 20, MODELS = 21;
  /** Set once the settings have seen the models layer: a filter word written before it existed has the bit clear and is brought up to date (the layer is on by default). */
  static final int MODELS_SEEN = 22;
  // ---- waypoint colours (bits 24 to 35, one per colour of Marks.COLORS)
  static final int COLOR0 = 24;

  /** Everything on, except the grid, "all quests" (the followed ones only) and "only explored ground". */
  static final long DEFAULT = bits(VAMPIRE, WEREWOLF, HUNTER, TOWNS, BOSSES, DUNGEONS, RUINS, WORLD, NEMESIS, MARKS, PERSONAL, TERRAIN, MARKERS, FOG, LABELS, MODELS, MODELS_SEEN) | colors();

  private static long bits(int... n) {
    long b = 0;
    for (int i : n) b |= 1L << i;
    return b;
  }

  private static long colors() {
    long b = 0;
    for (int i = 0; i < Marks.COLORS.length; i++) b |= 1L << (COLOR0 + i);
    return b;
  }

  /** A word from an older settings file gets the models layer on, once. */
  static long upgrade(long bits) {
    return on(bits, MODELS_SEEN) ? bits : bits | 1L << MODELS | 1L << MODELS_SEEN;
  }

  static boolean on(long bits, int bit) {
    return (bits >> bit & 1) != 0;
  }

  static long flip(long bits, int bit) {
    return bits ^ 1L << bit;
  }

  /** The kind a place belongs to for the filter. */
  enum Cat {
    TOWNS(T.n("Towns and strongholds")),
    BOSSES(T.n("Bosses")),
    DUNGEONS(T.n("Dungeons and crypts")),
    RUINS(T.n("Ruins and shrines")),
    WORLD(T.n("Other places"));

    final String label;

    Cat(String label) {
      this.label = label;
    }

    int bit() {
      return switch (this) {
        case TOWNS -> AtlasFilter.TOWNS;
        case BOSSES -> AtlasFilter.BOSSES;
        case DUNGEONS -> AtlasFilter.DUNGEONS;
        case RUINS -> AtlasFilter.RUINS;
        case WORLD -> AtlasFilter.WORLD;
      };
    }
  }

  /** The places whose seat is the arena of a boss. */
  private static final Set<String> BOSS =
      Set.of("ivory_colossus", "flesh_labyrinth", "plague_asylum", "bone_colosseum", "black_cathedral", "crimson_castle", "witchfinder_spire", "gallows_fort", "nyx_sanctum", "void_cathedral", "vharn_citadel", "blood_citadel", "sovereign_dais");
  private static final Set<String> VANILLA =
      Set.of("village_plains", "village_desert", "village_savanna", "village_snowy", "village_taiga", "pillager_outpost", "mansion", "stronghold", "ancient_city", "monument", "fortress", "bastion_remnant", "end_city", "trial_chambers", "desert_pyramid", "jungle_temple", "swamp_hut", "ruined_portal");

  static boolean isBoss(String id) {
    return BOSS.contains(id);
  }

  static Cat catOf(Atlas.Place p) {
    if (VANILLA.contains(p.id()) || p.id().startsWith("ruined_portal")) return Cat.WORLD;
    if (BOSS.contains(p.id())) return Cat.BOSSES;
    return switch (p.kind()) {
      case TOWN, CAMP, CASTLE, LAIR -> Cat.TOWNS;
      case DUNGEON, CRYPT -> Cat.DUNGEONS;
      case RUIN, SHRINE, PORTAL -> Cat.RUINS;
    };
  }

  /** The pact (0 vampire, 1 werewolf, 2 hunter) of the faction that holds a place, from the owner byte (faction plus one), or -1 for nobody. */
  static int realmOf(int owner) {
    if (owner <= 0 || owner > Denizens.FACTIONS.length) return -1;
    return Math.clamp(WorldBrain.bloc(owner - 1), 0, 2);
  }

  /** Whether a discovered place passes: its kind is on, and so is its realm when it has one. */
  static boolean site(long bits, Atlas.Place p, int owner) {
    if (!on(bits, MARKERS) || !on(bits, catOf(p).bit())) return false;
    int r = realmOf(owner);
    return r < 0 || on(bits, VAMPIRE + r);
  }

  /** Whether a quest marker passes: the followed ones always (when markers are on), the others when "all quests" is on. */
  static boolean quest(long bits, boolean followed) {
    return on(bits, MARKERS) && (followed || on(bits, QUESTS_ALL));
  }

  static boolean nemesis(long bits) {
    return on(bits, MARKERS) && on(bits, NEMESIS);
  }

  static boolean personal(long bits) {
    return on(bits, MARKERS) && on(bits, PERSONAL);
  }

  /** A waypoint passes when waypoints are on, markers are on, it is shown, and its colour is on. */
  static boolean mark(long bits, Marks.Mark m) {
    return on(bits, MARKERS) && on(bits, MARKS) && m.shown() && on(bits, COLOR0 + Math.floorMod(m.color(), Marks.COLORS.length));
  }

  /** Case blind "contains" on a name, every word of the query must be in it. An empty query passes everything. */
  static boolean name(String query, String label) {
    if (query == null || query.isBlank()) return true;
    String l = label.toLowerCase(Locale.ROOT);
    for (var w : query.toLowerCase(Locale.ROOT).trim().split("\\s+")) if (!l.contains(w)) return false;
    return true;
  }

  /** How many switches differ from the default: shown on the Filters button as a badge. */
  static int changed(long bits) {
    long diff = bits ^ DEFAULT;
    int n = 0;
    for (int i = 0; i < 36; i++) if ((diff >> i & 1) != 0) n++;
    return n;
  }
}
