package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import it.unimi.dsi.fastutil.longs.Long2ObjectOpenHashMap;
import it.unimi.dsi.fastutil.longs.LongOpenHashSet;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.atomic.AtomicInteger;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.level.ChunkEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Names for every instance of a structure (docs/PLACE_NAMES.md). {@link PlaceGen} makes a name from the world seed, the
 * structure id and its start chunk; this SavedData ({@code noctis:places}) remembers the name of each structure once it has
 * been seen, so a name never changes and no two places of a world share a proper noun.
 *
 * <p>Threads. Worldgen and chunk loading run on worker threads, so {@link ChunkEvent.Load} only reads the chunk's structure
 * starts and queues them (the same way the world brain does). The queue is drained on the server thread, every 20 ticks,
 * and that is the only place where this SavedData is written. A name is a pure function of its inputs, so the registry only has
 * to remember which attempt of the function won a collision.
 *
 * <p>Everything here is server-thread only except {@link #offer}, the queue, and the read-only client copy in {@link PlaceNet}.
 * Bounded: {@link #MAX_PLACES} places (past that a new structure keeps the name of its type and one warning is logged), at most that many
 * discoveries per player (a compact set of place hashes), {@link #QUEUE_MAX} queued starts.
 */
final class PlaceNames extends SavedData {
  static final int VERSION = 1, MAX_PLACES = 4096, MAX_MINOR = 1024, QUEUE_MAX = 512, CELL = 7;
  private static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");
  private static boolean fullWarned, minorWarned;

  // ------------------------------------------------------------------ one named place

  /** A named structure instance. Immutable but for {@code first}, the game time a player first came near (0 = nobody has). */
  static final class Place {
    final String dim, sid;
    final int cx, cz, x, y, z, r;
    final String proper;
    final int pat, title, gender;
    final long seed;
    long first;
    final String culture, kind;
    /** A shipwreck, a mineshaft, a ruined portal: many, small, and counted apart so that they never crowd out a castle. */
    final boolean minor;
    /** Found only by standing near it in all three dimensions (see {@link #reaches}). */
    final boolean hidden;
    private UUID uuid;
    private long hash;

    Place(String dim, String sid, int cx, int cz, int x, int y, int z, int r, String proper, int pat, int title, int gender, long seed, long first) {
      this.dim = dim;
      this.sid = sid;
      this.cx = cx;
      this.cz = cz;
      this.x = x;
      this.y = y;
      this.z = z;
      this.r = Math.max(0, r);
      this.proper = proper;
      this.pat = pat;
      this.title = title;
      this.gender = gender;
      this.seed = seed;
      this.first = first;
      var cr = PlaceGen.lex().struct.get(sid);
      this.culture = cr == null ? "folk" : cr[0];
      this.kind = cr == null ? "hamlet" : cr[1];
      this.minor = PlaceGen.lex().minor.contains(this.kind);
      this.hidden = PlaceGen.lex().hidden.contains(this.kind);
    }

    String key() {
      return dim + "|" + sid + "|" + cx + "|" + cz;
    }

    /** The id of the settlement the world brain makes of this structure (WorldBrain.settle), or a stable id for any other structure. */
    UUID id() {
      if (uuid == null) uuid = UUID.nameUUIDFromBytes((dim + "|" + (sid.startsWith("noctis:") ? sid.substring(7) : sid) + "|" + x + "," + z).getBytes(StandardCharsets.UTF_8));
      return uuid;
    }

    long hash() {
      if (hash == 0) hash = PlaceGen.fnv(key());
      return hash;
    }

    /** "Castle Vharndale". */
    Component name() {
      return PlaceGen.name(PlaceGen.lex(), kind, pat, proper);
    }

    /** The article class of the descriptor for the wrappers of {@link #in}: "o", "a", "os", "as", or "n" for a bare proper noun. */
    String art() {
      var k = PlaceGen.lex().kinds.get(kind);
      String a = k.pats()[Math.clamp(pat, 0, k.pats().length - 1)].art();
      return a.isEmpty() ? "n" : a;
    }

    /** The name as it reads inside a sentence: "o Castelo Vharndale" in Portuguese, so that the text can say "do", "no", "ao". */
    Component text() {
      return PlaceGen.text(PlaceGen.lex(), kind, pat, proper);
    }

    /** "Castle Vharndale of the Ashen Court" (the title only some great places have). */
    Component full() {
      if (title < 0) return name();
      return Component.empty().append(name()).append(" ").append(PlaceGen.title(PlaceGen.lex(), culture, title));
    }

    /** "A castle of the night courts". */
    Component subtitle() {
      return PlaceGen.subtitle(PlaceGen.lex(), culture, kind);
    }

    Component noun() {
      return PlaceGen.noun(PlaceGen.lex(), kind);
    }

    Component founding() {
      return PlaceGen.founding(PlaceGen.lex(), culture, kind, pat, proper, seed);
    }

    int hue() {
      return PlaceGen.lex().hue.getOrDefault(culture, 0xFFFFFF);
    }

    Known known() {
      return new Known(hash(), id(), full(), noun(), kind, culture, dim, x, y, z);
    }

    double dist2(int px, int pz) {
      double dx = x - px, dz = z - pz;
      return dx * dx + dz * dz;
    }

    /** How near, across the ground, a player must come for the place to be discovered. */
    int trigger() {
      int t = (int) (r * 0.7) + 36;
      return hidden ? Math.min(t, 20) : t;
    }

    /**
     * Whether a player at this height may discover the place: always, except for a hidden kind (a hoard, a mineshaft, a buried road), which
     * is found only from 12 blocks below to 30 above the lowest block of its bounding box, so a name never gives away what is under the feet.
     */
    boolean reaches(int py) {
      return !hidden || (py >= y - 12 && py <= y + 30);
    }
  }

  /**
   * What the atlas and the compass may know of a discovered place: a stable key, the settlement id, the name (with its title),
   * its type noun, kind and culture ids, the dimension id and the centre of the structure.
   */
  record Known(long key, UUID id, Component name, Component noun, String kind, String culture, String dim, int x, int y, int z) {}

  // ------------------------------------------------------------------ data

  static final Codec<Place> PLACE_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      Codec.STRING.fieldOf("d").forGetter(p -> p.dim),
                      Codec.STRING.fieldOf("s").forGetter(p -> p.sid),
                      Codec.INT.fieldOf("cx").forGetter(p -> p.cx),
                      Codec.INT.fieldOf("cz").forGetter(p -> p.cz),
                      Codec.INT.fieldOf("x").forGetter(p -> p.x),
                      Codec.INT.fieldOf("y").forGetter(p -> p.y),
                      Codec.INT.fieldOf("z").forGetter(p -> p.z),
                      Codec.INT.fieldOf("r").forGetter(p -> p.r),
                      Codec.STRING.fieldOf("n").forGetter(p -> p.proper),
                      Codec.INT.fieldOf("p").forGetter(p -> p.pat),
                      Codec.INT.fieldOf("t").forGetter(p -> p.title),
                      Codec.INT.fieldOf("g").forGetter(p -> p.gender),
                      Codec.LONG.fieldOf("seed").forGetter(p -> p.seed),
                      Codec.LONG.fieldOf("first").forGetter(p -> p.first))
                  .apply(i, Place::new));

  static final Codec<PlaceNames> CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(Codec.INT.fieldOf("version").forGetter(r -> VERSION), PLACE_CODEC.listOf().fieldOf("places").forGetter(r -> new ArrayList<>(r.places.values())))
                  .apply(i, PlaceNames::decoded));

  static final SavedDataType<PlaceNames> TYPE = new SavedDataType<>(Identifier.fromNamespaceAndPath("noctis", "places"), () -> new PlaceNames(), CODEC);

  final Map<String, Place> places = new LinkedHashMap<>();
  /** Lowercase proper nouns in use. Runtime index. */
  final HashSet<String> used = new HashSet<>();
  /** How many of the places are minor (see {@link Place#minor}). Runtime index. */
  int minorCount;
  private final Map<UUID, Place> byId = new HashMap<>();
  private final Map<Long, Place> byHash = new HashMap<>();
  private final Map<String, Place> byCentre = new HashMap<>();
  private final Map<String, Long2ObjectOpenHashMap<List<Place>>> grid = new HashMap<>();

  PlaceNames() {}

  private static PlaceNames decoded(int version, List<Place> list) {
    var r = new PlaceNames();
    if (version != VERSION) return r;
    var lex = PlaceGen.lex();
    for (var p : list) if (r.places.size() < MAX_PLACES && lex.struct.containsKey(p.sid)) r.index(p);
    return r;
  }

  private static long cell(int x, int z) {
    return ((long) (x >> CELL) << 32) | ((z >> CELL) & 0xFFFFFFFFL);
  }

  private void index(Place p) {
    if (places.put(p.key(), p) == null && p.minor) minorCount++;
    used.add(p.proper.toLowerCase(java.util.Locale.ROOT));
    byId.put(p.id(), p);
    byHash.put(p.hash(), p);
    byCentre.put(p.sid + "|" + p.x + "|" + p.z, p);
    grid.computeIfAbsent(p.dim, k -> new Long2ObjectOpenHashMap<>()).computeIfAbsent(cell(p.x, p.z), k -> new ArrayList<>()).add(p);
  }

  // ------------------------------------------------------------------ registration

  /**
   * Names a structure instance once. Returns the existing place when this structure start is known, the new place, or null when
   * the structure is not one the generator names or the book is full. Server thread only.
   */
  Place register(long worldSeed, String dim, String sid, int cx, int cz, int x, int y, int z, int r) {
    var have = places.get(dim + "|" + sid + "|" + cx + "|" + cz);
    if (have != null) return have;
    // the same structure seen by another way (its centre) is one place: a settlement adopted from the world brain, then its chunk loading
    have = byCentre.get(sid + "|" + x + "|" + z);
    if (have != null) return have;
    var cr = PlaceGen.lex().struct.get(sid);
    if (cr == null) return null;
    if (PlaceGen.lex().minor.contains(cr[1]) && minorCount >= MAX_MINOR) {
      if (!minorWarned) {
        minorWarned = true;
        LOG.warn("[Places] {} minor places (wrecks, mineshafts, portals) are named: the rest keep no name, so that no castle is left without one", MAX_MINOR);
      }
      return null;
    }
    if (places.size() >= MAX_PLACES) {
      if (!fullWarned) {
        fullWarned = true;
        LOG.warn("[Places] the book of names is full ({} places): structures found from now on keep the name of their type", MAX_PLACES);
      }
      return null;
    }
    var g = PlaceGen.assign(PlaceGen.lex(), worldSeed, sid, cx, cz, used);
    if (g == null) return null;
    var p = new Place(dim, sid, cx, cz, x, y, z, r, g.proper(), g.pat(), g.title(), g.gender(), g.seed(), 0);
    index(p);
    setDirty();
    return p;
  }

  // ------------------------------------------------------------------ lookups

  static PlaceNames get(MinecraftServer server) {
    return server.getDataStorage().computeIfAbsent(TYPE);
  }

  private static volatile MinecraftServer running;

  /** The registry of the server that is running, or null between servers. */
  static PlaceNames current() {
    var s = running;
    return s == null ? null : get(s);
  }

  Place byId(UUID id) {
    return byId.get(id);
  }

  Place byHash(long h) {
    return byHash.get(h);
  }

  /** The place whose centre is exactly (x, z) for this structure id ("noctis:vesper_town"). */
  Place byCentre(String sid, int x, int z) {
    return byCentre.get(sid + "|" + x + "|" + z);
  }

  /** The place the point belongs to: the nearest whose radius, plus the slack, reaches it. Null in the wilds. */
  Place at(String dim, int x, int z, int slack) {
    var g = grid.get(dim);
    if (g == null) return null;
    Place best = null;
    double bd = Double.MAX_VALUE;
    int reach = 1 + (slack + 256) / 128;
    for (int dx = -reach; dx <= reach; dx++)
      for (int dz = -reach; dz <= reach; dz++) {
        var list = g.get(cell(x + dx * 128, z + dz * 128));
        if (list == null) continue;
        for (var p : list) {
          double d = Math.sqrt(p.dist2(x, z)) - p.r;
          if (d <= slack && d < bd) {
            bd = d;
            best = p;
          }
        }
      }
    return best;
  }

  /** The nearest place of one structure id ("noctis:vesper_town") within {@code range} blocks of the point, or null. */
  Place nearestOf(String dim, String sid, int x, int z, double range) {
    var g = grid.get(dim);
    if (g == null) return null;
    Place best = null;
    double bd = range * range;
    int reach = 1 + (int) range / 128;
    for (int dx = -reach; dx <= reach; dx++)
      for (int dz = -reach; dz <= reach; dz++) {
        var list = g.get(cell(x + dx * 128, z + dz * 128));
        if (list == null) continue;
        for (var p : list) {
          if (!p.sid.equals(sid)) continue;
          double d = p.dist2(x, z);
          if (d <= bd) {
            bd = d;
            best = p;
          }
        }
      }
    return best;
  }

  /** The nearest place other than {@code except} within {@code range} blocks of the point, or null. */
  Place nearest(String dim, int x, int z, double range, Place except) {
    var g = grid.get(dim);
    if (g == null) return null;
    Place best = null;
    double bd = range * range;
    int reach = 1 + (int) range / 128;
    for (int dx = -reach; dx <= reach; dx++)
      for (int dz = -reach; dz <= reach; dz++) {
        var list = g.get(cell(x + dx * 128, z + dz * 128));
        if (list == null) continue;
        for (var p : list) {
          if (p == except) continue;
          double d = p.dist2(x, z);
          if (d <= bd) {
            bd = d;
            best = p;
          }
        }
      }
    return best;
  }

  List<Place> inDimension(String dim) {
    var out = new ArrayList<Place>();
    for (var p : places.values()) if (p.dim.equals(dim)) out.add(p);
    return out;
  }

  // ------------------------------------------------------------------ the API for the rest of the mod and for the atlas

  /** The name of the place at a position (inside it, or within 24 blocks of its edge), or null in the wilds. */
  static Component nameAt(ServerLevel level, BlockPos pos) {
    var r = get(level.getServer());
    var p = r.at(level.dimension().identifier().toString(), pos.getX(), pos.getZ(), 24);
    return p == null ? null : p.full();
  }

  /** Every named place of a dimension, discovered or not. For commands and tests: a map must use {@link #discoveredFor}. */
  static List<Place> all(ServerLevel level) {
    return get(level.getServer()).inDimension(level.dimension().identifier().toString());
  }

  /** The name of the settlement with this id (WorldBrain.Settlement.id), or null when it has none yet. */
  static Component nameOf(UUID siteId) {
    var r = current();
    var p = r == null ? null : r.byId(siteId);
    return p == null ? null : p.full();
  }

  /** What to call a settlement: its own name when it has one, otherwise the name of its type. Never null. */
  static Component label(WorldBrain.Settlement s) {
    return label(s.id, s.site);
  }

  static Component label(UUID siteId, String type) {
    var n = nameOf(siteId);
    return n != null ? n : T.tr(WorldBrain.siteName(type));
  }

  /** A short name for running text (no title): "Castle Vharndale". Falls back to the type name. */
  static Component shortLabel(UUID siteId, String type) {
    var r = current();
    var p = r == null || siteId == null ? null : r.byId(siteId);
    return p != null ? p.name() : T.tr(WorldBrain.siteName(type));
  }

  /** The article-bearing form for the {place} slot of the dialogue (see {@link Place#text}). Falls back to the type name. */
  static Component textLabel(UUID siteId, String type) {
    var r = current();
    var p = r == null || siteId == null ? null : r.byId(siteId);
    return p != null ? p.text() : typeText(type);
  }

  /**
   * The name of a settlement type as it reads inside a sentence when the place has no name of its own yet: in Portuguese with its article
   * ("a Aldeia dos Caçadores", so that "em {place}" becomes "na Aldeia dos Caçadores"), in English the type name as it is.
   */
  static Component typeText(String type) {
    return Component.translatableWithFallback("noctis.place.in.art." + PlaceGen.siteArt(type), "%s", T.tr(WorldBrain.siteName(type)));
  }

  // ------------------------------------------------------------------ a place after a preposition, in the grammar of the language

  /**
   * A place with the preposition that goes before it, for the texts that put a name in a %s: in English the wrapper is only the name
   * (the template keeps its "of" and "at"), in Portuguese it brings the preposition fused with the article of the descriptor, so a
   * template "perto %s" reads "perto do Castelo Vharndale" and "perto da Capela de Santa Orsa". {@code prep} is de, em, a, por (they
   * contract with the article), art (only the article: com, até, contra, sobre) or start (the article with a capital, for a sentence
   * that begins with the place). A template that uses a wrapper has no preposition of its own in front of the %s.
   */
  static Component in(String prep, UUID siteId, String type) {
    var r = current();
    var p = r == null || siteId == null ? null : r.byId(siteId);
    return wrap(prep, p, type);
  }

  static Component in(String prep, WorldBrain.Settlement s) {
    return in(prep, s.id, s.site);
  }

  /** A settlement known only by its type and centre, as the chronicle stores it. */
  static Component in(String prep, String type, int x, int z) {
    var r = current();
    return wrap(prep, r == null ? null : r.byCentre("noctis:" + type, x, z), type);
  }

  /** "o ermo" after a preposition: the place of a record that has none. */
  static Component inWilds(String prep) {
    return Component.translatableWithFallback("noctis.place.in." + prep + ".o", "%s", T.tr("the wilds"));
  }

  private static Component wrap(String prep, Place p, String type) {
    return Component.translatableWithFallback("noctis.place.in." + prep + "." + (p == null ? PlaceGen.siteArt(type) : p.art()), "%s", p != null ? p.name() : T.tr(WorldBrain.siteName(type)));
  }

  /** The sentence form of a settlement known only by its type and centre (see {@link Place#text}). */
  static Component textLabel(String type, int x, int z) {
    var r = current();
    var p = r == null ? null : r.byCentre("noctis:" + type, x, z);
    return p != null ? p.text() : typeText(type);
  }

  /** A settlement known only by its type and centre, as the chronicle stores it. */
  static Component label(String type, int x, int z) {
    var r = current();
    var p = r == null ? null : r.byCentre("noctis:" + type, x, z);
    return p != null ? p.name() : T.tr(WorldBrain.siteName(type));
  }

  /** A place near a point, other than the given settlement's own (the "near" slot of the dialogue). Null when nothing is within range. */
  static Component neighbour(String dim, int x, int z, UUID except) {
    var r = current();
    if (r == null) return null;
    var p = r.nearest(dim, x, z, 700, except == null ? null : r.byId(except));
    return p == null ? null : p.name();
  }

  /** Like {@link #neighbour} but in the form a sentence contracts (the {near} slot of the dialogue). */
  static Component neighbourText(String dim, int x, int z, UUID except) {
    var r = current();
    if (r == null) return null;
    var p = r.nearest(dim, x, z, 700, except == null ? null : r.byId(except));
    return p == null ? null : p.text();
  }

  /** The places a player has discovered, newest last: what the atlas and the compass list. */
  static List<Known> discoveredFor(ServerPlayer p) {
    var out = new ArrayList<Known>();
    var r = get(Quests.server(p));
    for (long h : seen(p)) {
      var place = r.byHash(h);
      if (place != null) out.add(place.known());
    }
    return out;
  }

  // ------------------------------------------------------------------ discovery of structures (any thread) and registration (server thread)

  record Found(String dim, String sid, int cx, int cz, int x, int y, int z, int r) {}

  private static final ConcurrentLinkedQueue<Found> QUEUE = new ConcurrentLinkedQueue<>();
  private static final AtomicInteger QUEUED = new AtomicInteger();

  static void offer(Found f) {
    if (QUEUED.get() >= QUEUE_MAX) return;
    QUEUED.incrementAndGet();
    QUEUE.add(f);
  }

  static int queued() {
    return QUEUED.get();
  }

  /** Queues every named structure that starts in this chunk. Reads the chunk's own structure starts only; safe on any thread. */
  static void collect(ServerLevel level, ChunkAccess chunk) {
    var starts = chunk.getAllStarts();
    if (starts.isEmpty()) return;
    var lex = PlaceGen.lex();
    var registry = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    for (var en : starts.entrySet()) {
      var start = en.getValue();
      if (!start.isValid()) continue;
      var id = registry.getKey(en.getKey());
      if (id == null) continue;
      String sid = id.toString();
      if (!lex.struct.containsKey(sid)) continue;
      var box = start.getBoundingBox();
      var c = box.getCenter();
      var cp = start.getChunkPos();
      offer(new Found(level.dimension().identifier().toString(), sid, cp.x(), cp.z(), c.getX(), box.minY(), c.getZ(), Math.max(box.getXSpan(), box.getZSpan()) / 2));
    }
  }

  /** Registers what the queue holds (at most {@code max} starts). Server thread. Returns how many places were new. */
  static int drain(MinecraftServer server, int max) {
    if (QUEUED.get() == 0) return 0;
    var r = get(server);
    long seed = server.overworld().getSeed();
    int fresh = 0;
    for (int i = 0; i < max; i++) {
      var f = QUEUE.poll();
      if (f == null) break;
      QUEUED.decrementAndGet();
      int before = r.places.size();
      r.register(seed, f.dim, f.sid, f.cx, f.cz, f.x, f.y, f.z, f.r);
      if (r.places.size() > before) fresh++;
    }
    return fresh;
  }

  static void clearQueue() {
    QUEUE.clear();
    QUEUED.set(0);
  }

  // ------------------------------------------------------------------ what each player has seen

  private static final long[] NONE = new long[0];

  /**
   * The hashes of the places a player has discovered, oldest first (player data {@code places}): what the atlas lists and the book
   * writes. Never forgotten: a world holds at most {@link #MAX_PLACES} places, so this is at most 32 KB, and only a hash of a place
   * that no longer exists (a reset of the registry) is dropped to stay inside that bound.
   */
  static long[] seen(ServerPlayer p) {
    return Noctis.data(p).getLongArray("places").orElse(NONE);
  }

  /** The same as a set, for the 40-tick look around: built once per player and kept until the player leaves. Server thread. */
  private static final Map<UUID, LongOpenHashSet> SEEN = new HashMap<>();

  private static LongOpenHashSet seenSet(ServerPlayer p) {
    return SEEN.computeIfAbsent(p.getUUID(), k -> new LongOpenHashSet(seen(p)));
  }

  static boolean knows(ServerPlayer p, Place place) {
    return seenSet(p).contains(place.hash());
  }

  /** Looks around a player and tells them the name of a place they have just come to. Cheap: a few grid cells, no allocation unless something is found. */
  static void discover(ServerPlayer p) {
    if (!Config.placeNames()) return;
    var server = Quests.server(p);
    var reg = get(server);
    if (reg.places.isEmpty()) return;
    var level = p.level();
    String dim = level.dimension().identifier().toString();
    var g = reg.grid.get(dim);
    if (g == null) return;
    int px = p.getBlockX(), pz = p.getBlockZ();
    LongOpenHashSet seen = null;
    for (int dx = -2; dx <= 2; dx++)
      for (int dz = -2; dz <= 2; dz++) {
        var list = g.get(cell(px + dx * 128, pz + dz * 128));
        if (list == null) continue;
        for (var place : list) {
          double lim = place.trigger();
          if (place.dist2(px, pz) > lim * lim || !place.reaches(p.getBlockY())) continue;
          if (seen == null) seen = seenSet(p);
          if (seen.contains(place.hash())) continue;
          found(p, reg, place, server.overworld().getGameTime());
          return;
        }
      }
  }

  /**
   * The atlas found a structure (the same discovery, by another rule): names the place of that structure the player has not seen yet, with the same
   * title, the same entry in the book and the same message to the client as walking up to it. Returns the place or null.
   */
  static Place discoverAt(ServerPlayer p, String sid, int x, int z) {
    if (!Config.placeNames()) return null;
    var server = Quests.server(p);
    var reg = get(server);
    if (reg.places.isEmpty()) return null;
    var place = reg.nearestOf(p.level().dimension().identifier().toString(), sid, x, z, 160);
    if (place == null || knows(p, place)) return place;
    found(p, reg, place, server.overworld().getGameTime());
    return place;
  }

  private static void found(ServerPlayer p, PlaceNames reg, Place place, long now) {
    var set = seenSet(p);
    if (!set.add(place.hash())) return;
    var seen = seen(p);
    int keep = Math.min(seen.length, MAX_PLACES - 1);
    var next = new long[keep + 1];
    System.arraycopy(seen, seen.length - keep, next, 0, keep);
    next[keep] = place.hash();
    Noctis.data(p).putLongArray("places", next);
    if (place.first == 0) {
      place.first = Math.max(1, now);
      reg.setDirty();
    }
    if (Config.placeTitles() && p.connection != null) {
      p.connection.send(new ClientboundSetTitlesAnimationPacket(12, 64, 24));
      p.connection.send(new ClientboundSetSubtitleTextPacket(place.subtitle().copy().withColor(0xE8DCC0)));
      // The title is drawn at four times the size and a name of more than 19 letters runs off a 1280 pixel screen, so a long one shows only its proper noun (the subtitle still says what it is).
      var shown = place.name().getString().length() > 19 ? Component.literal(place.proper) : place.name();
      p.connection.send(new ClientboundSetTitleTextPacket(shown.copy().withColor(place.hue())));
    }
    PlaceNet.add(p, place);
    AtlasServer.named(p, place);
    PlaceBook.refreshAll(p);
  }

  // ------------------------------------------------------------------ places the registry has not seen yet

  /** Settlements of the world brain that may have no place yet. Set at server start, worked off 64 a pass. */
  private static boolean adoptPending;

  /**
   * Names the settlements the world brain already knows (a world that existed before the registry, or starts the queue dropped), so
   * that they have names without anybody walking their chunks again. The start chunk of such a place is taken from its centre (the
   * real start chunk is not stored), so its name is the one the generator gives for that chunk: stable from now on, but not the one
   * the same structure would have got at worldgen. Returns how many places were new.
   */
  static int adopt(MinecraftServer server, int max) {
    var r = get(server);
    var brain = WorldBrain.get(server);
    long seed = server.overworld().getSeed();
    int fresh = 0, looked = 0;
    for (var s : brain.settlements.values()) {
      String sid = "noctis:" + s.site;
      if (r.byId.containsKey(s.id) || s.dim < 0 || s.dim >= brain.dims.size() || !PlaceGen.lex().struct.containsKey(sid)) continue;
      if (looked++ >= max) return fresh;
      int before = r.places.size();
      r.register(seed, brain.dims.get(s.dim).toString(), sid, s.x >> 4, s.z >> 4, s.x, s.y, s.z, s.radius);
      if (r.places.size() > before) fresh++;
    }
    adoptPending = false;
    return fresh;
  }

  /**
   * Looks at the chunks already loaded round a player (16 chunks each way), like {@link WorldBrain#rescan}: the starts that were
   * dropped while the queue was full, or that loaded before a reset, get their names. Returns the number of chunks looked at.
   */
  static int rescan(ServerPlayer p) {
    var level = p.level();
    int cx = p.getBlockX() >> 4, cz = p.getBlockZ() >> 4, seen = 0;
    for (int dz = -16; dz <= 16; dz++)
      for (int dx = -16; dx <= 16; dx++) {
        var chunk = level.getChunkSource().getChunkNow(cx + dx, cz + dz);
        if (chunk == null) continue;
        seen++;
        collect((ServerLevel) level, chunk);
      }
    return seen;
  }

  // ------------------------------------------------------------------ hooks

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener((ChunkEvent.Load e) -> {
      if (e.getLevel() instanceof ServerLevel level && Config.placeNames()) collect(level, e.getChunk());
    });
    bus.addListener((ServerStartedEvent e) -> {
      running = e.getServer();
      adoptPending = Config.placeNames();
    });
    bus.addListener((ServerStoppedEvent e) -> {
      running = null;
      adoptPending = false;
      fullWarned = false;
      minorWarned = false;
      SEEN.clear();
      clearQueue();
    });
    bus.addListener(
        ServerTickEvent.Post.class,
        Perf.w("PlaceNames.tick", (ServerTickEvent.Post e) -> {
          var server = e.getServer();
          int t = server.getTickCount();
          if (t % 20 == 7 && Config.placeNames()) {
            drain(server, 64);
            if (adoptPending) adopt(server, 64);
          }
          if (t % 20 == 13 && Config.placeNames())
            for (var p : server.getPlayerList().getPlayers()) if (((t / 20) & 1) == (p.getId() & 1) && !p.isSpectator()) discover(p);
        }));
    bus.addListener((PlayerEvent.PlayerLoggedInEvent e) -> {
      if (e.getEntity() instanceof ServerPlayer p) {
        PlaceNet.sendAll(p);
        PlaceBook.refreshAll(p);
        if (Config.placeNames()) rescan(p);
      }
    });
    bus.addListener((PlayerEvent.PlayerLoggedOutEvent e) -> SEEN.remove(e.getEntity().getUUID()));
    bus.addListener((RegisterCommandsEvent e) -> register(e.getDispatcher()));
    PlaceBook.init();
  }

  // ------------------------------------------------------------------ the /noctis places command

  static void register(com.mojang.brigadier.CommandDispatcher<net.minecraft.commands.CommandSourceStack> d) {
    d.register(
        literal("noctis")
            .then(
                literal("places")
                    .executes(c -> list(c.getSource(), 10))
                    .then(literal("gazetteer").executes(c -> gazetteer(c.getSource())))
                    .then(argument("count", IntegerArgumentType.integer(1, 50)).executes(c -> list(c.getSource(), IntegerArgumentType.getInteger(c, "count"))))
                    .then(
                        literal("all")
                            .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                            .executes(c -> all(c.getSource(), false))
                            .then(literal("reveal").executes(c -> all(c.getSource(), true))))));
  }

  private static int list(net.minecraft.commands.CommandSourceStack src, int n) {
    var p = src.getPlayer();
    if (p == null) return 0;
    var known = discoveredFor(p);
    known.removeIf(k -> !k.dim().equals(p.level().dimension().identifier().toString()));
    known.sort(Comparator.comparingDouble(k -> (k.x() - p.getX()) * (k.x() - p.getX()) + (k.z() - p.getZ()) * (k.z() - p.getZ())));
    if (known.isEmpty()) {
      Noctis.say(p, T.tr("§7You have not come to a named place in this dimension yet."));
      return 0;
    }
    for (int i = 0; i < Math.min(n, known.size()); i++) {
      var k = known.get(i);
      Noctis.say(p, T.tr("§6%s §7(%s, %s), %s blocks", k.name(), k.x(), k.z(), (int) Math.sqrt((k.x() - p.getX()) * (k.x() - p.getX()) + (k.z() - p.getZ()) * (k.z() - p.getZ()))));
    }
    return known.size();
  }

  private static int gazetteer(net.minecraft.commands.CommandSourceStack src) {
    var p = src.getPlayer();
    if (p == null) return 0;
    return PlaceBook.give(p) ? 1 : 0;
  }

  private static int all(net.minecraft.commands.CommandSourceStack src, boolean reveal) {
    var p = src.getPlayer();
    var r = get(src.getServer());
    if (p == null) {
      src.sendSuccess(() -> T.tr("%s places are named.", r.places.size()), false);
      return r.places.size();
    }
    var near = r.inDimension(p.level().dimension().identifier().toString());
    near.sort(Comparator.comparingDouble(pl -> pl.dist2(p.getBlockX(), p.getBlockZ())));
    int i = 0;
    for (var pl : near) {
      if (reveal && !knows(p, pl)) found(p, r, pl, src.getServer().overworld().getGameTime());
      if (i++ < 12) src.sendSuccess(() -> T.tr("§6%s §7(%s, %s) %s", pl.full(), pl.x, pl.z, pl.first == 0 ? T.tr("not yet seen") : T.tr("seen")), false);
    }
    src.sendSuccess(() -> T.tr("%s places are named, %s in this dimension.", r.places.size(), near.size()), false);
    return r.places.size();
  }
}
