package br.noctis;

import java.util.HashMap;
import java.util.Map;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.Level;

/**
 * Shared facts of the Atlas (docs/ATLAS.md): the dimension numbers, the quest groups, the table of places the player can discover
 * and the packing of a discovered place into one long. Pure data and pure functions, no client imports, no world.
 */
final class Atlas {
  private Atlas() {}

  // ------------------------------------------------------------------ dimensions

  static final int OVERWORLD = 0, NETHER = 1, END = 2, LIMIAR = 3, GEHENA = 4, HALL = 5, OTHER = 6, DIMS = 7;
  static final String[] DIM_ID = {"minecraft:overworld", "minecraft:the_nether", "minecraft:the_end", "noctis:limiar", "noctis:gehena", "noctis:hall"};
  static final String[] DIM_NAME = {T.n("Overworld"), T.n("Nether"), T.n("The End"), T.n("The Threshold"), T.n("Gehena"), T.n("The Hall"), T.n("Elsewhere")};
  /** The short names on the map's tabs. */
  static final String[] DIM_SHORT = {T.n("Overworld"), T.n("Nether"), T.n("End"), T.n("Threshold"), T.n("Gehena"), T.n("Hall"), T.n("Elsewhere")};
  private static final Map<String, Integer> DIM_OF = new HashMap<>();

  static {
    for (int i = 0; i < DIM_ID.length; i++) DIM_OF.put(DIM_ID[i], i);
  }

  static int dim(Identifier id) {
    return id == null ? OTHER : DIM_OF.getOrDefault(id.toString(), OTHER);
  }

  static int dim(String id) {
    return id == null || id.isEmpty() ? -1 : DIM_OF.getOrDefault(id, OTHER);
  }

  static int dim(ResourceKey<Level> key) {
    return key == null ? OTHER : dim(key.identifier());
  }

  static int dim(Level level) {
    return dim(level.dimension());
  }

  // ------------------------------------------------------------------ quest groups

  /** The groups of the followed quests, in the order the Journal and the compass list them. */
  enum Group {
    MAIN(T.n("Main story")),
    PACT(T.n("Your pact")),
    FACTION(T.n("Faction work")),
    NEMESIS(T.n("Nemesis")),
    OTHER(T.n("Other"));

    final String label;

    Group(String label) {
      this.label = label;
    }
  }

  /** Templates whose story weighs on the Compact. Documented heuristic: the generated quests have no chapter of their own. */
  private static final java.util.Set<String> STORY = java.util.Set.of("relic", "funeral", "masquerade");

  /**
   * Which group a quest belongs to: a quest about a named Nemesis first, then the story templates and every tier five quest,
   * then work for the clan of the player's own pact, then any other faction's work, then the rest.
   */
  static Group group(String template, int tier, int faction, boolean nemesis, int playerPact) {
    if (nemesis) return Group.NEMESIS;
    if (STORY.contains(template) || tier >= 5) return Group.MAIN;
    if (faction >= 0 && playerPact > 0 && WorldBrain.bloc(faction) + 1 == playerPact) return Group.PACT;
    if (faction >= 0) return Group.FACTION;
    return Group.OTHER;
  }

  // ------------------------------------------------------------------ places

  /** What a place looks like on the map (the icon row of the sheet). */
  enum Kind {
    TOWN, CASTLE, CRYPT, LAIR, DUNGEON, PORTAL, CAMP, SHRINE, RUIN
  }

  /** Icon numbers of the atlas sheet (tools/atlas_icons.py draws them in this order). */
  static final int I_QUEST = 0, I_AREA = 1, I_TOWN = 2, I_CASTLE = 3, I_CRYPT = 4, I_LAIR = 5, I_DUNGEON = 6, I_PORTAL = 7, I_CAMP = 8, I_SHRINE = 9, I_RUIN = 10, I_NEMESIS = 11, I_DEATH = 12, I_BED = 13,
      I_CUSTOM = 14, I_PLAYER = 15, I_ARROW = 16, I_RING = 17, I_STAR = 18, I_HOME = 19, I_PICK = 20, I_SWORD = 21, I_TREE = 22, I_GEM = 23, I_CHEST = 24, I_ANCHOR = 25, I_CROSS = 26,
      I_DROP = 27, I_HEART = 28,
      I_QUEST_OFF = 29, I_QUEST_DONE = 30, I_V_CASTLE = 31, I_W_DEN = 32, I_H_POST = 33, I_BOSS = 34, I_NEM_LOW = 35, I_NEM_HIGH = 36, I_COUNT = 37;

  /** Map-only icons (no cell on the compass sheets, so they exist only in the markers of the map and its legend): a cathedral and a mine have a picture of their own. */
  static final int V_CATHEDRAL = 64, V_MINE = 65;

  /**
   * The icon of a place on the map: {@link #iconFor} except that a cathedral and a mine keep the pictures made for them (the compass keeps the icon of
   * the kind, it has no cell for them). A boss arena stays a skull. Pure.
   */
  static int mapIconFor(Place p, int realm) {
    int base = iconFor(p, realm);
    if (base == I_BOSS) return base;
    if (p.id().contains("cathedral")) return V_CATHEDRAL;
    if (p.id().endsWith("_mine")) return V_MINE;
    return base;
  }

  static int icon(Kind k) {
    return I_TOWN + k.ordinal();
  }

  /**
   * The icon of a place for the realm that holds it (0 vampire, 1 werewolf, 2 hunter, -1 nobody or unknown): a boss arena is a horned skull whoever
   * holds it; a castle or the seat of an Elder takes the shape of its culture (towers and a gable, a wolf's head, a lookout); everything else keeps
   * the icon of its kind (the colour already says who holds it). Pure.
   */
  static int iconFor(Place p, int realm) {
    if (AtlasFilter.isBoss(p.id())) return I_BOSS;
    if (realm >= 0 && realm <= 2 && (p.kind() == Kind.CASTLE || p.kind() == Kind.LAIR)) return I_V_CASTLE + realm;
    return icon(p.kind());
  }

  /** Cells of the picture sheet of the map (atlas_art.png, 16 px, tools/atlas_icons.py ART): places, marks and the buttons of the panels. The compass never uses them. */
  static final int A_QUEST = 0, A_NEMESIS = 1, A_FLAG = 2, A_DEATH = 3, A_PLAYER = 4, A_LOCATE = 5, A_VAMPIRE = 6, A_WEREWOLF = 7, A_HUNTER = 8, A_RUINS = 9, A_DUNGEON = 10, A_TOWN = 11, A_CAVE = 12, A_BOSS = 13,
      A_SHRINE = 14, A_CATHEDRAL = 15, A_CAMP = 16, A_MINE = 17, A_FILTER = 18, A_LEGEND = 19, A_QUESTS = 20, A_LAYERS = 21, A_SEARCH = 22, A_ROSE = 23, A_COUNT = 24;

  /** The picture a map marker uses for an icon number, or -1 when the marker keeps its tinted icon (waypoints, areas, quests not followed, the plain castle). */
  static int art(int icon) {
    return switch (icon) {
      case I_QUEST -> A_QUEST;
      case I_NEMESIS, I_NEM_LOW, I_NEM_HIGH -> A_NEMESIS;
      case I_DEATH -> A_DEATH;
      case I_V_CASTLE -> A_VAMPIRE;
      case I_W_DEN -> A_WEREWOLF;
      case I_H_POST -> A_HUNTER;
      case I_RUIN -> A_RUINS;
      case I_DUNGEON -> A_DUNGEON;
      case I_TOWN -> A_TOWN;
      case I_CRYPT -> A_CAVE;
      case I_BOSS -> A_BOSS;
      case I_SHRINE -> A_SHRINE;
      case I_CAMP -> A_CAMP;
      case V_CATHEDRAL -> A_CATHEDRAL;
      case V_MINE -> A_MINE;
      default -> -1;
    };
  }

  /** The icon of a Nemesis by rank (1 to 6): a lone dagger, crossed blades, crossed blades under a crown. */
  static int nemesisIcon(int rank) {
    return rank <= 2 ? I_NEM_LOW : rank >= 5 ? I_NEM_HIGH : I_NEMESIS;
  }

  /** A place a player can discover: the structure id, how it is drawn, the Elder (bloodline id) whose Seat it is or empty, and its name. */
  record Place(String id, Kind kind, String elder, String name) {}

  /** Every place, in a stable order: the index is the type stored in a discovery. Append only inside one release. */
  static final Place[] PLACES;
  private static final Map<String, Integer> TYPE = new HashMap<>();

  private static final java.util.ArrayList<Place> TABLE = new java.util.ArrayList<>();

  private static void add(String id, Kind kind, String elder, String name) {
    TYPE.put(id, TABLE.size());
    TABLE.add(new Place(id, kind, elder, name));
  }

  private static void add(String id, Kind kind, String name) {
    add(id, kind, "", name);
  }

  static {
    // the faction places the brain knows keep the names it gives them
    add("vesper_town", Kind.TOWN, T.n("Vesper Town"));
    add("vesper_castle", Kind.CASTLE, T.n("Vesper Castle"));
    add("vesper_city", Kind.TOWN, T.n("Vesper City"));
    add("vesper_manor", Kind.LAIR, "vesper", T.n("Vesper Manor"));
    add("blood_cathedral", Kind.CASTLE, T.n("Blood Cathedral"));
    add("vesper_blood_shrine", Kind.SHRINE, T.n("Blood Shrine"));
    add("scarlet_belfry", Kind.SHRINE, T.n("Scarlet Belfry"));
    add("velvet_caravan", Kind.CAMP, T.n("Velvet Caravan"));
    add("frostfang_lodge", Kind.TOWN, T.n("Frostfang Lodge"));
    add("fang_hold", Kind.CASTLE, T.n("Fang Hold"));
    add("frost_longhouse", Kind.LAIR, "frost", T.n("Frost Longhouse"));
    add("winter_lodge", Kind.TOWN, T.n("Winter Lodge"));
    add("winter_moot", Kind.CAMP, T.n("Winter Moot"));
    add("moonhowl_circle", Kind.LAIR, "moonhowl", T.n("Moonhowl Circle"));
    add("bloodmaw_camp", Kind.LAIR, "bloodmaw", T.n("Bloodmaw Camp"));
    add("thornhide_grove", Kind.LAIR, "thornhide", T.n("Thornhide Grove"));
    add("dawn_bastion", Kind.CASTLE, T.n("Dawn Bastion"));
    add("hunter_village", Kind.TOWN, T.n("Hunter Village"));
    add("seraph_gate", Kind.PORTAL, T.n("Seraph Gate"));
    add("dawn_chapel", Kind.LAIR, "dawn", T.n("Dawn Chapel"));
    add("lantern_hospice", Kind.SHRINE, T.n("Lantern Hospice"));
    add("hunters_last_stand", Kind.RUIN, T.n("Hunters' Last Stand"));
    add("ember_bastion", Kind.CASTLE, T.n("Ember Bastion"));
    add("gunwarden_watchtower", Kind.LAIR, "gunwarden", T.n("Gunwarden Watchtower"));
    add("witchfinder_pyre", Kind.CAMP, T.n("Witchfinder Pyre"));
    add("nightblade_hideout", Kind.LAIR, "nightblade", T.n("Nightblade Hideout"));
    add("arcanum_observatory", Kind.LAIR, "arcanum", T.n("Arcanum Observatory"));
    add("thorn_court", Kind.CASTLE, T.n("Thorn Court"));
    add("thorn_capital", Kind.TOWN, T.n("Thorn Capital"));
    add("ivory_keep", Kind.CASTLE, T.n("Ivory Keep"));
    add("pale_necropolis", Kind.CRYPT, T.n("Pale Necropolis"));
    add("cinder_palace", Kind.CASTLE, T.n("Cinder Palace"));
    add("cinder_forge_city", Kind.TOWN, T.n("Forge City"));
    add("ashen_warren", Kind.CAMP, T.n("Ashen Warren"));
    add("ashen_warcamp", Kind.CAMP, T.n("Ashen Warcamp"));
    add("pack_camp", Kind.CAMP, T.n("Pack Camp"));
    add("wolf_den", Kind.CAMP, T.n("Wolf Den"));
    add("moon_shrine", Kind.SHRINE, T.n("Moon Shrine"));
    add("penitent_monastery", Kind.SHRINE, T.n("Penitent Monastery"));
    add("penitent_fortress", Kind.CASTLE, T.n("Penitent Fortress"));
    add("bjornheim_steading", Kind.TOWN, T.n("Bjornheim Steading"));
    add("bjorn_longship", Kind.CAMP, T.n("Bjorn Longship"));
    // the other Elders' Seats and the places of the Hall of Oaths world
    add("bjornheim_mead_hall", Kind.LAIR, "bjorn", T.n("Bjornheim Mead Hall"));
    add("strigoi_crypt", Kind.LAIR, "strigoi", T.n("Strigoi Crypt"));
    add("lilin_spire", Kind.LAIR, "lilin", T.n("Lilin Spire"));
    add("draugr_barrow", Kind.LAIR, "draugr", T.n("Draugr Barrow"));
    // the giants, sanctums and crypts
    add("crimson_castle", Kind.CASTLE, T.n("Crimson Castle"));
    add("black_cathedral", Kind.CASTLE, T.n("Black Cathedral"));
    add("witchfinder_spire", Kind.CASTLE, T.n("Witchfinder Spire"));
    add("gallows_fort", Kind.CASTLE, T.n("Gallows Fort"));
    add("ivory_colossus", Kind.DUNGEON, T.n("Ivory Colossus"));
    add("flesh_labyrinth", Kind.DUNGEON, T.n("Flesh Labyrinth"));
    add("plague_asylum", Kind.DUNGEON, T.n("Plague Asylum"));
    add("bone_colosseum", Kind.DUNGEON, T.n("Bone Colosseum"));
    add("bone_basilica", Kind.CRYPT, T.n("Bone Basilica"));
    add("basalt_prison", Kind.DUNGEON, T.n("Basalt Prison"));
    add("silver_mine", Kind.DUNGEON, T.n("Silver Mine"));
    add("drowned_abbey", Kind.RUIN, T.n("Drowned Abbey"));
    add("sunken_cathedral", Kind.RUIN, T.n("Sunken Cathedral"));
    add("sunken_catacombs", Kind.CRYPT, T.n("Sunken Catacombs"));
    add("glacial_catacombs", Kind.CRYPT, T.n("Glacial Catacombs"));
    add("vampire_graveyard", Kind.CRYPT, T.n("Vampire Graveyard"));
    add("blood_ossuary", Kind.CRYPT, T.n("Blood Ossuary"));
    add("end_ossuary", Kind.CRYPT, T.n("End Ossuary"));
    add("blood_font", Kind.SHRINE, T.n("Blood Font"));
    add("blood_citadel", Kind.CASTLE, T.n("Blood Citadel"));
    add("vharn_citadel", Kind.CASTLE, T.n("Vharn Citadel"));
    add("nyx_sanctum", Kind.LAIR, T.n("Nyx Sanctum"));
    add("void_cathedral", Kind.CASTLE, T.n("Void Cathedral"));
    add("void_observatory", Kind.RUIN, T.n("Void Observatory"));
    add("astral_observatory", Kind.RUIN, T.n("Astral Observatory"));
    add("wraith_ruin", Kind.RUIN, T.n("Wraith Ruin"));
    add("sovereign_dais", Kind.SHRINE, T.n("Sovereign Dais"));
    add("vigil_chapel", Kind.SHRINE, T.n("Vigil Chapel"));
    add("moon_circle", Kind.SHRINE, T.n("Moon Circle"));
    add("mirror_shrine", Kind.PORTAL, T.n("Mirror Shrine"));
    add("ferry_landing", Kind.TOWN, T.n("Ferry Landing"));
    add("capela", Kind.SHRINE, T.n("Chapel"));
    add("circulo", Kind.SHRINE, T.n("Circle"));
    add("cinder_forge", Kind.DUNGEON, T.n("Cinder Forge"));
    add("werewolf_den", Kind.CAMP, T.n("Werewolf Den"));
    // a few vanilla places a traveller wants on the map
    add("village_plains", Kind.TOWN, T.n("Village"));
    add("village_desert", Kind.TOWN, T.n("Village"));
    add("village_savanna", Kind.TOWN, T.n("Village"));
    add("village_snowy", Kind.TOWN, T.n("Village"));
    add("village_taiga", Kind.TOWN, T.n("Village"));
    add("pillager_outpost", Kind.CAMP, T.n("Pillager Outpost"));
    add("mansion", Kind.CASTLE, T.n("Woodland Mansion"));
    add("stronghold", Kind.PORTAL, T.n("Stronghold"));
    add("ancient_city", Kind.CRYPT, T.n("Ancient City"));
    add("monument", Kind.RUIN, T.n("Ocean Monument"));
    add("fortress", Kind.CASTLE, T.n("Nether Fortress"));
    add("bastion_remnant", Kind.CASTLE, T.n("Bastion Remnant"));
    add("end_city", Kind.CASTLE, T.n("End City"));
    add("trial_chambers", Kind.DUNGEON, T.n("Trial Chambers"));
    PLACES = TABLE.toArray(new Place[0]);
  }

  /** The type number of a structure id (the path of noctis:x or minecraft:x), or -1 when it is not a place the Atlas tracks. */
  static int type(String namespace, String path) {
    if (!namespace.equals("noctis") && !namespace.equals("minecraft")) return -1;
    var t = TYPE.get(path);
    if (t == null) return -1;
    // the table holds vanilla paths that no Noctis structure shares: a Noctis id never resolves to a vanilla entry and the reverse
    return t;
  }

  static Place place(int type) {
    return type >= 0 && type < PLACES.length ? PLACES[type] : null;
  }

  /** The index of a bloodline by id in {@link Bloodline#LINES}, or -1. */
  static int line(String id) {
    for (int i = 0; i < Bloodline.LINES.length; i++) if (Bloodline.LINES[i].id().equals(id)) return i;
    return -1;
  }

  // ------------------------------------------------------------------ the packed discovery

  /** Discovery radius in blocks: a place counts as found when the player is inside its footprint or within this many blocks of it. */
  static final int FOUND_RADIUS = 48;
  /** The most places one player can discover (the set is a plain long set, 8 bytes each). */
  static final int MAX_FOUND = 4096;

  /** dimension (3 bits), type (9 bits), x and z of the centre (26 bits each, signed). */
  static long pack(int dim, int type, int x, int z) {
    return ((long) (dim & 7) << 61) | ((long) (type & 511) << 52) | ((long) (x & 0x3ffffff) << 26) | (z & 0x3ffffff);
  }

  static int packDim(long k) {
    return (int) (k >>> 61);
  }

  static int packType(long k) {
    return (int) (k >>> 52 & 511);
  }

  static int packX(long k) {
    return (int) (k >>> 26 & 0x3ffffff) << 6 >> 6;
  }

  static int packZ(long k) {
    return (int) (k & 0x3ffffff) << 6 >> 6;
  }
}
