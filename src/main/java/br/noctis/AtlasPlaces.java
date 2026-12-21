package br.noctis;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.network.chat.Component;

/**
 * The discovered places as the map and the compass draw them (docs/ATLAS.md section 4, docs/PLACE_NAMES.md "What the atlas must call"). Two
 * sources describe the same world: the atlas' own list (packed keys found by the structure probe: kind, owner, 97 structure types) and the registry of
 * names ({@link PlaceNames.Place}: the proper noun of each structure, found when the player walks up to it). This merges them into one list with
 * no duplicates: a structure found by either source is one marker, drawn with its proper name ("Castle Vharndale of the Ashen Court"), the type
 * noun ("A castle of the night courts") for the tooltip, the icon of its kind and the colour of the house that holds it. A place only the registry
 * knows (a desert temple the atlas does not list) is added from its names; a place only the atlas knows (found by the probe before the registry named it,
 * or a structure with no name) keeps the name of its type. Nothing the player has not found is ever here, so the fog of war holds.
 * Pure of client imports, so a GameTest runs it.
 */
final class AtlasPlaces {
  private AtlasPlaces() {}

  /**
   * One place. {@code place} carries the kind and the structure id for the icon and the filters; {@code owner} is the faction plus one (0 for nobody);
   * {@code hue} is the opaque colour of the culture of a named place (0 when it has no name); {@code name} is what to write on the map and {@code noun}
   * the line for the tooltip (empty for a place with no proper name); {@code atlasKey} and {@code placeKey} are 0 when that source does not know the place.
   */
  record Site(int dim, int x, int y, int z, Atlas.Place place, int owner, int hue, Component name, Component noun, String culture, long atlasKey, long placeKey, int pose) {
    boolean named() {
      return placeKey != 0;
    }
  }

  /** The merged list and the packed positions of the same places (type 0), in the form {@link CompassMath#nearest} reads. */
  record View(Site[] sites, long[] pos) {
    static final View NONE = new View(new Site[0], new long[0]);
  }

  /** The icon kind of a registry kind, for the structures the atlas has no table entry for (vanilla temples, ruined portals, swamp huts). */
  static Atlas.Kind kindOf(String kind) {
    return switch (kind) {
      case "town", "city", "village", "hamlet", "lodge", "steading", "landing" -> Atlas.Kind.TOWN;
      case "castle", "citadel", "fort", "fortress", "keep", "palace", "court", "bastion", "cathedral", "mansion", "spire", "hold", "stronghold" -> Atlas.Kind.CASTLE;
      case "crypt", "catacombs", "necropolis", "ossuary", "graveyard", "tomb", "barrow", "basilica", "undercity" -> Atlas.Kind.CRYPT;
      case "den", "grove", "hideout", "longhouse", "meadhall", "sanctum", "manor", "watchtower", "hollow", "hut", "igloo" -> Atlas.Kind.LAIR;
      case "prison", "mine", "labyrinth", "colossus", "colosseum", "asylum", "forge", "vault", "diggings" -> Atlas.Kind.DUNGEON;
      case "portal", "gate" -> Atlas.Kind.PORTAL;
      case "camp", "warcamp", "warren", "caravan", "longship", "moot", "pyre", "outpost" -> Atlas.Kind.CAMP;
      case "shrine", "chapel", "circle", "dais", "font", "belfry", "hospice", "abbey", "monastery", "temple" -> Atlas.Kind.SHRINE;
      default -> Atlas.Kind.RUIN;
    };
  }

  /** The table entry of a structure id ("noctis:vesper_town"), or a synthetic one made from the registry's kind. */
  static Atlas.Place placeOf(String sid, String kind) {
    int split = sid.indexOf(':');
    String ns = split < 0 ? "noctis" : sid.substring(0, split), path = split < 0 ? sid : sid.substring(split + 1);
    var t = Atlas.place(Atlas.type(ns, path));
    return t != null ? t : new Atlas.Place(path, kindOf(kind), "", path);
  }

  /** How near the centres of a found structure and a named place must be to be the same place: the radius of the place plus the slack of the two centres. */
  static int reach(PlaceNames.Place p) {
    return Math.max(AtlasData.Entry.SAME_PLACE, p.r + 64);
  }

  /**
   * Merges the atlas list with the named places. Each named place matches at most one atlas key (the nearest of the same structure id and dimension
   * within {@link #reach}); the named places left over are added as they are. Order: the atlas list as it is, then the unmatched named places oldest first.
   */
  static View merge(long[] keys, byte[] owners, List<PlaceNames.Place> named) {
    return merge(keys, owners, new int[0], named);
  }

  /** As {@link #merge(long[], byte[], List)}; {@code poses} (parallel to the keys, may be shorter) say how each structure stands, for the models of the map. */
  static View merge(long[] keys, byte[] owners, int[] poses, List<PlaceNames.Place> named) {
    if (keys.length == 0 && named.isEmpty()) return View.NONE;
    // the named places by dimension number and structure path
    Map<String, List<PlaceNames.Place>> by = new HashMap<>();
    for (var p : named) by.computeIfAbsent(Atlas.dim(p.dim) + "|" + p.sid, k -> new ArrayList<>(2)).add(p);
    // every atlas place with the named places of its structure id within reach, nearest pairs first: so a name goes to the nearest atlas place, whatever the order of the list
    record Pair(int at, PlaceNames.Place place, double d) {}
    var pairs = new ArrayList<Pair>();
    for (int i = 0; i < keys.length; i++) {
      long k = keys[i];
      var t = Atlas.place(Atlas.packType(k));
      if (t == null) continue;
      int dim = Atlas.packDim(k), x = Atlas.packX(k), z = Atlas.packZ(k);
      for (String ns : NAMESPACES) {
        var list = by.get(dim + "|" + ns + t.id());
        if (list == null) continue;
        for (var p : list) {
          double d = p.dist2(x, z), lim = reach(p);
          if (d <= lim * lim) pairs.add(new Pair(i, p, d));
        }
      }
    }
    pairs.sort(java.util.Comparator.comparingDouble(Pair::d));
    var used = new java.util.IdentityHashMap<PlaceNames.Place, Boolean>();
    var match = new PlaceNames.Place[keys.length];
    for (var pr : pairs) {
      if (match[pr.at()] != null || used.containsKey(pr.place())) continue;
      match[pr.at()] = pr.place();
      used.put(pr.place(), Boolean.TRUE);
    }
    var out = new ArrayList<Site>(keys.length + named.size());
    for (int i = 0; i < keys.length; i++) {
      long k = keys[i];
      var t = Atlas.place(Atlas.packType(k));
      if (t == null) continue;
      int owner = i < owners.length ? owners[i] : 0;
      int pose = i < poses.length ? poses[i] : 0;
      if (match[i] != null) out.add(site(match[i], t, owner, k, pose));
      else out.add(new Site(Atlas.packDim(k), Atlas.packX(k), -1, Atlas.packZ(k), t, owner, 0, T.tr(t.name()), Component.empty(), "", k, 0, pose));
    }
    for (var p : named) if (!used.containsKey(p)) out.add(site(p, placeOf(p.sid, p.kind), 0, 0, 0));
    var sites = out.toArray(new Site[0]);
    var pos = new long[sites.length];
    for (int i = 0; i < sites.length; i++) pos[i] = Atlas.pack(sites[i].dim(), 0, sites[i].x(), sites[i].z());
    return new View(sites, pos);
  }

  private static final String[] NAMESPACES = {"noctis:", "minecraft:"};

  private static Site site(PlaceNames.Place p, Atlas.Place t, int owner, long atlasKey, int pose) {
    return new Site(Atlas.dim(p.dim), p.x, p.y, p.z, t, owner, 0xff000000 | p.hue(), p.full(), p.noun(), p.culture, atlasKey, p.hash(), pose);
  }

  /**
   * How much a place matters when names crowd the map: a name of a higher rank wins the room and stays when the view is far out. Towns and strongholds
   * first, then the boss arenas, dungeons and crypts, then camps and lairs, then shrines and ruins, then the vanilla places.
   */
  static int rank(Atlas.Place p) {
    return switch (AtlasFilter.catOf(p)) {
      case BOSSES -> 64;
      case WORLD -> 30;
      case DUNGEONS -> 52;
      case RUINS -> 38;
      case TOWNS -> switch (p.kind()) {
        case CASTLE -> 68;
        case TOWN -> 66;
        case LAIR -> 46;
        default -> 44;
      };
    };
  }

  /** The site that has this atlas key (the one the "Discovered" line is about), or null. */
  static Site byAtlasKey(View v, long key) {
    for (var s : v.sites()) if (s.atlasKey() == key) return s;
    return null;
  }
}
