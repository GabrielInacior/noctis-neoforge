package br.noctis;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import it.unimi.dsi.fastutil.longs.Long2ObjectOpenHashMap;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.IntStream;
import java.util.stream.LongStream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.level.ChunkEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The world brain (docs/FACTION_AI.md, build steps 1 to 3): one server-wide SavedData that owns the truth about
 * the nine factions: the settlements they hold, the 64x64 regions they influence and own, how they feel about each
 * other, what happened lately, what people whisper, and what each player has earned (esteem) and owes (grudge).
 *
 * <p>Mobs and NPCs do not read it yet (steps 4 and up). Everything here is server-thread only, bounded in size and
 * written to the overworld's data folder as {@code data/noctis_world.dat}. There is no per-tick allocation: the
 * brain runs four staggered cycles (20, 100, 600 and 1200 ticks) whose offsets never coincide.
 *
 * <p>Faction numbers are indices into {@link Denizens#FACTIONS} (0 vesper, 1 frostfang, 2 dawn, 3 thorns, 4 pale,
 * 5 cinder, 6 ashen, 7 penitent, 8 bjorn); -1 means nobody. Regions are keyed by (dimension index, rx, rz) with
 * rx = x >> 6.
 *
 * <p>All codecs live in this class on purpose: the nested data classes have no static state, so class
 * initialisation order cannot leave a codec null.
 */
final class WorldBrain extends SavedData {
  // ------------------------------------------------------------------ constants

  static final int VERSION = 3;
  /** Number of factions: the length of {@link Denizens#FACTIONS}. */
  static final int F = Denizens.FACTIONS.length;
  static final int CELL_SHIFT = 6;
  static final int CELL = 1 << CELL_SHIFT;

  static final int MAX_REGIONS = 8192, MAX_SETTLEMENTS = 512, MAX_LEDGER = 200, MAX_HISTORY = 128, MAX_RUMOURS = 256, MAX_PLAYERS = 256;
  static final int MAX_CAUSES = 6;
  /** Cadences in ticks, and the offsets that keep them from ever landing on the same tick. */
  static final int FAST = 20, INFLUENCE = 100, SLOW = 600, RELATIONS = 1200;
  static final int FAST_AT = 3, INFLUENCE_AT = 17, SLOW_AT = 211, RELATIONS_AT = 411;

  // influence (4.1). Values are 0..INF_MAX per faction per region.
  static final int INF_MAX = 1000;
  /** A region is claimed from an influence of CLAIM, with a lead of CLAIM_MARGIN, held for CLAIM_CYCLES cycles. */
  static final int CLAIM = 100, CLAIM_MARGIN = 30, CLAIM_CYCLES = 3;
  /** An owner whose own influence falls under HOLD may abandon the region after ABANDON_CYCLES; a rival that leads by FLIP_MARGIN takes it after FLIP_CYCLES. */
  static final int HOLD = 40, ABANDON_CYCLES = 6, FLIP_MARGIN = 60, FLIP_CYCLES = 12;
  /** Two factions at or above CONTEST_MIN make a region contested. */
  static final int CONTEST_MIN = 50;
  /** Influence climbs by a quarter of the gap per cycle and fades by a sixteenth. */
  static final int GROW_SHIFT = 2, DECAY_SHIFT = 4;
  /** An empty region nobody has stood in for this long is dropped. */
  static final long PRUNE_AGE = 24000;
  /** challenger value meaning "the owner is about to let go". */
  static final int ABANDON = F;
  /** Cells of influence around a settlement by tier (index 1..5). */
  static final int[] RADIUS = {0, 1, 2, 2, 3, 4};
  /** WEIGHT[tier][ex * (R + 1) + ez], 1024 = full strength, for a cell ex, ez cells from the footprint. */
  static final int[][] WEIGHT = new int[RADIUS.length][];

  // standing (4.8)
  static final int[] RUNG_AT = {10, 25, 40, 55, 70, 85, 100};
  /** A grudge fades by one point every RELATIONS ticks once the player has given no cause for QUIET ticks. */
  static final long QUIET = 12000;
  static final long RUMOUR_LIFE = 168000;

  static {
    for (int t = 1; t < RADIUS.length; t++) {
      int r = RADIUS[t];
      int[] w = new int[(r + 1) * (r + 1)];
      for (int ex = 0; ex <= r; ex++)
        for (int ez = 0; ez <= r; ez++) {
          double d = Math.sqrt(ex * ex + ez * ez);
          w[ex * (r + 1) + ez] = d > r ? 0 : (int) (1024 * Math.pow(1 - d / (r + 1), 2));
        }
      WEIGHT[t] = w;
    }
  }

  // ------------------------------------------------------------------ enums

  /** Where a faction's mind is (4.3/4.5). Nothing reads it before step 4; it is stored so the readout can show it. */
  enum Stance {
    EXPANSIONIST(T.n("Expansionist")),
    DEFENSIVE(T.n("Defensive")),
    HUNTING(T.n("Hunting")),
    BESIEGED(T.n("Besieged")),
    RITUAL(T.n("Ritual"));
    final String label;

    Stance(String label) {
      this.label = label;
    }
  }

  enum SState {
    THRIVING(T.n("Thriving")),
    STRAINED(T.n("Strained")),
    STARVING(T.n("Starving")),
    BESIEGED(T.n("Besieged")),
    BURNING(T.n("Burning")),
    FALLEN(T.n("Fallen")),
    OCCUPIED(T.n("Occupied"));
    final String label;

    SState(String label) {
      this.label = label;
    }
  }

  /** What two factions are to each other (4.3). A truce needs a treaty and arrives with step 7; ACCORD is the warm half of neutral. */
  enum Rel {
    WAR(T.n("War")),
    TENSION(T.n("Tension")),
    NEUTRAL(T.n("Neutral")),
    ACCORD(T.n("Accord")),
    ALLIANCE(T.n("Alliance"));
    final String label;

    Rel(String label) {
      this.label = label;
    }
  }

  /** Ledger entry kinds. */
  enum Kind {
    SETTLEMENT,
    LOSS,
    FLIP,
    RELATION,
    RUNG,
    GRUDGE,
    RAID,
    NOTE;

    static Kind of(String s) {
      for (var k : values()) if (k.name().equals(s)) return k;
      return NOTE;
    }
  }

  /** Why a faction holds a grudge, and what a rumour is about (4.8, 4.11). */
  enum Cause {
    KILLED_RESIDENT(T.n("Killed a resident")),
    KILLED_GUARD(T.n("Killed a guard")),
    THEFT(T.n("Theft")),
    BURNED_STORE(T.n("Burned a storehouse")),
    BROKE_TRUCE(T.n("Broke a truce")),
    FED_IN_PUBLIC(T.n("Fed in public")),
    RAIDED_CARAVAN(T.n("Raided a caravan")),
    STOLE_RELIC(T.n("Stole a relic")),
    TRESPASS(T.n("Trespass")),
    ASSAULT(T.n("Struck a resident")),
    AIDED_ENEMY(T.n("Aided an enemy")),
    BEAST_SEEN(T.n("Showed the beast")),
    OTHER(T.n("Unspecified"));
    final String label;

    Cause(String label) {
      this.label = label;
    }

    static Cause of(String s) {
      for (var k : values()) if (k.name().equals(s)) return k;
      return OTHER;
    }
  }

  // ------------------------------------------------------------------ the sites that become settlements

  /** A structure that is a faction's place: its owner (faction index), size class 1..5 and display name. */
  record Site(int faction, int tier, String name) {}

  /** Structure id (path under noctis:) to settlement data. Dungeons, boss sanctums and bloodline crypts are not settlements. */
  static final Map<String, Site> SITES = new LinkedHashMap<>();

  private static void site(String id, String faction, int tier, String name) {
    SITES.put(id, new Site(faction(faction), tier, name));
  }

  static {
    site("vesper_town", "vesper", 3, T.n("Vesper Town"));
    site("vesper_castle", "vesper", 4, T.n("Vesper Castle"));
    site("vesper_city", "vesper", 5, T.n("Vesper City"));
    site("vesper_manor", "vesper", 2, T.n("Vesper Manor"));
    site("blood_cathedral", "vesper", 3, T.n("Blood Cathedral"));
    site("vesper_blood_shrine", "vesper", 1, T.n("Blood Shrine"));
    site("scarlet_belfry", "vesper", 1, T.n("Scarlet Belfry"));
    site("velvet_caravan", "vesper", 1, T.n("Velvet Caravan"));

    site("frostfang_lodge", "frostfang", 3, T.n("Frostfang Lodge"));
    site("fang_hold", "frostfang", 4, T.n("Fang Hold"));
    site("frost_longhouse", "frostfang", 2, T.n("Frost Longhouse"));
    site("winter_lodge", "frostfang", 2, T.n("Winter Lodge"));
    site("winter_moot", "frostfang", 2, T.n("Winter Moot"));
    site("moonhowl_circle", "frostfang", 1, T.n("Moonhowl Circle"));
    site("bloodmaw_camp", "frostfang", 1, T.n("Bloodmaw Camp"));
    site("thornhide_grove", "frostfang", 1, T.n("Thornhide Grove"));

    site("dawn_bastion", "dawn", 3, T.n("Dawn Bastion"));
    site("hunter_village", "dawn", 3, T.n("Hunter Village"));
    site("seraph_gate", "dawn", 3, T.n("Seraph Gate"));
    site("dawn_chapel", "dawn", 2, T.n("Dawn Chapel"));
    site("lantern_hospice", "dawn", 2, T.n("Lantern Hospice"));
    site("hunters_last_stand", "dawn", 2, T.n("Hunters' Last Stand"));
    site("ember_bastion", "dawn", 2, T.n("Ember Bastion"));
    site("gunwarden_watchtower", "dawn", 1, T.n("Gunwarden Watchtower"));
    site("witchfinder_pyre", "dawn", 1, T.n("Witchfinder Pyre"));
    site("nightblade_hideout", "dawn", 1, T.n("Nightblade Hideout"));
    site("arcanum_observatory", "dawn", 1, T.n("Arcanum Observatory"));

    site("thorn_court", "thorns", 3, T.n("Thorn Court"));
    site("thorn_capital", "thorns", 5, T.n("Thorn Capital"));
    site("ivory_keep", "pale", 3, T.n("Ivory Keep"));
    site("pale_necropolis", "pale", 4, T.n("Pale Necropolis"));
    site("cinder_palace", "cinder", 3, T.n("Cinder Palace"));
    site("cinder_forge_city", "cinder", 4, T.n("Forge City"));
    site("ashen_warren", "ashen", 2, T.n("Ashen Warren"));
    site("ashen_warcamp", "ashen", 4, T.n("Ashen Warcamp"));
    // the wolves' own places in the Limiar (tools/limiar_wolves.py): markers for the brain, destinations for Limiar quests
    site("pack_camp", "ashen", 1, T.n("Pack Camp"));
    site("wolf_den", "ashen", 1, T.n("Wolf Den"));
    site("moon_shrine", "frostfang", 1, T.n("Moon Shrine"));
    site("penitent_monastery", "penitent", 2, T.n("Penitent Monastery"));
    site("penitent_fortress", "penitent", 4, T.n("Penitent Fortress"));
    site("bjornheim_steading", "bjorn", 3, T.n("Bjornheim Steading"));
    site("bjorn_longship", "bjorn", 1, T.n("Bjorn Longship"));
  }

  /** Display name of a settlement's structure id. Unknown ids come back as the raw id. */
  static String siteName(String id) {
    var s = SITES.get(id);
    return s == null ? id : s.name;
  }

  /** Index of a faction by id ("vesper", "frostfang"...). Throws for an unknown id. */
  static int faction(String id) {
    for (int i = 0; i < F; i++) if (Denizens.FACTIONS[i].id().equals(id)) return i;
    throw new IllegalArgumentException("Unknown faction " + id);
  }

  /** Index of a faction by id, or -1. */
  static int factionOrNone(String id) {
    for (int i = 0; i < F; i++) if (Denizens.FACTIONS[i].id().equals(id)) return i;
    return -1;
  }

  /** The three blocs: the pact each faction belongs to (0 vampire courts, 1 werewolf packs, 2 hunter federation). */
  static int bloc(int faction) {
    return Denizens.FACTIONS[faction].clan() - 1;
  }

  static final String[] BLOC_NAME = {T.n("Night Courts"), T.n("Moon Packs"), T.n("Hunter Federation")};

  // ------------------------------------------------------------------ data classes

  static final class FactionState {
    int strength, silver, blood, food, steel, relics, stance = Stance.DEFENSIVE.ordinal();

    FactionState() {}

    FactionState(int strength, int silver, int blood, int food, int steel, int relics, int stance) {
      this.strength = strength;
      this.silver = silver;
      this.blood = blood;
      this.food = food;
      this.steel = steel;
      this.relics = relics;
      this.stance = Math.clamp(stance, 0, Stance.values().length - 1);
    }

    /** Stocks by pact (docs/FACTION_AI.md section 6): vampires hold blood, wolves hold food, hunters hold steel and silver. */
    static FactionState seed(int faction) {
      return switch (Denizens.FACTIONS[faction].clan()) {
        case 1 -> new FactionState(0, 150, 400, 150, 150, 20, Stance.DEFENSIVE.ordinal());
        case 2 -> new FactionState(0, 100, 80, 400, 100, 10, Stance.DEFENSIVE.ordinal());
        default -> new FactionState(0, 300, 0, 220, 400, 30, Stance.DEFENSIVE.ordinal());
      };
    }
  }

  static final class Region {
    final long key;
    int owner = -1;
    final int[] inf = new int[F];
    /** The faction pressing to take or flip this region (or ABANDON), and for how many cycles in a row. */
    int challenger = -1, streak;
    boolean contested;
    int threat, wealth;
    /** Game time a player was last inside, and when the current owner took the region. */
    long seen, since;
    /** Scratch: the influence the settlements ask for in this cycle. Not saved. */
    final int[] tgt = new int[F];

    Region(long key) {
      this.key = key;
    }

    Region(long key, int owner, int[] inf, int challenger, int streak, boolean contested, int threat, int wealth, long seen, long since) {
      this.key = key;
      this.owner = owner >= 0 && owner < F ? owner : -1;
      System.arraycopy(inf, 0, this.inf, 0, Math.min(inf.length, F));
      for (int i = 0; i < F; i++) this.inf[i] = Math.clamp(this.inf[i], 0, INF_MAX);
      this.challenger = challenger >= -1 && challenger <= F ? challenger : -1;
      this.streak = Math.max(0, streak);
      this.contested = contested;
      this.threat = Math.clamp(threat, 0, 100);
      this.wealth = Math.clamp(wealth, 0, 100);
      this.seen = seen;
      this.since = since;
    }

    int dim() {
      return keyDim(key);
    }

    int rx() {
      return keyX(key);
    }

    int rz() {
      return keyZ(key);
    }

    /** The faction with the most influence, or -1 when there is none. */
    int top() {
      int best = -1;
      for (int f = 0; f < F; f++) if (inf[f] > 0 && (best < 0 || inf[f] > inf[best])) best = f;
      return best;
    }

    boolean idle() {
      for (int v : inf) if (v != 0) return false;
      return true;
    }
  }

  static final class Settlement {
    final UUID id;
    /** Who holds it: changes when a siege takes the place (Diplomacy). */
    int faction;
    final int dim, x, y, z, radius, tier;
    final String site;
    final long found;
    int state, walls, garrison, supplies;
    // The shared alert state of the settlement (build step 2 of docs/FACTION_AI.md). Runtime only, never saved: an alarm
    // is minutes long and a restart is a calm morning. alertKind is an NpcBrain.Alarm ordinal, -1 when calm.
    long alertSince, alertUntil;
    int alertKind = -1, alertX, alertY, alertZ, rallyX, rallyZ;
    UUID alertWho;
    boolean rallied;

    Settlement(UUID id, int faction, int dim, String site, int x, int y, int z, int radius, int tier, int state, int walls, int garrison, int supplies, long found) {
      this.id = id;
      this.faction = Math.clamp(faction, 0, F - 1);
      this.dim = dim;
      this.site = site;
      this.x = x;
      this.y = y;
      this.z = z;
      this.radius = Math.max(0, radius);
      this.tier = Math.clamp(tier, 1, RADIUS.length - 1);
      this.state = Math.clamp(state, 0, SState.values().length - 1);
      this.walls = Math.clamp(walls, 0, 5);
      this.garrison = Math.clamp(garrison, 0, 100);
      this.supplies = Math.clamp(supplies, 0, 100);
      this.found = found;
    }

    /** What the settlement pushes into the world: size, garrison, walls and stores. A fallen settlement pushes nothing. */
    int power() {
      return state == SState.FALLEN.ordinal() ? 0 : tier * 100 + garrison * 2 + walls * 20 + supplies / 2;
    }

    int cx() {
      return x >> CELL_SHIFT;
    }

    int cz() {
      return z >> CELL_SHIFT;
    }

    SState state() {
      return SState.values()[state];
    }
  }

  record LogEntry(long time, Kind kind, int a, int b, int dim, int x, int z, int value, String text) {}

  record Change(long time, int dim, int rx, int rz, int from, int to) {}

  record Rumour(Cause kind, String subject, int severity, int dim, int x, int z, long time, int believed) {
    boolean believedBy(int faction) {
      return (believed & (1 << faction)) != 0;
    }
  }

  record CauseRec(int faction, Cause kind, int severity, int dim, int x, int z, long time, int witnesses) {}

  static final class PlayerFile {
    final UUID id;
    String name;
    final int[] esteem = new int[F], grudge = new int[F];
    /** Game time of the last cause given to each faction. */
    final long[] last = new long[F];
    /** What the player has already been told about each faction: the rung (low three bits) and bit 3 once the "you are close to the next rung" notice went out. See Ladder. */
    final int[] told = new int[F];
    final List<CauseRec> causes = new ArrayList<>();
    long touch;

    PlayerFile(UUID id, String name, int[] esteem, int[] grudge, long[] last, int[] told, List<CauseRec> causes, long touch) {
      this.id = id;
      this.name = name;
      for (int i = 0; i < F; i++) {
        if (i < esteem.length) this.esteem[i] = Math.clamp(esteem[i], -100, 100);
        if (i < grudge.length) this.grudge[i] = Math.clamp(grudge[i], 0, 100);
        if (i < last.length) this.last[i] = last[i];
        if (i < told.length) this.told[i] = Math.clamp(told[i], 0, 15);
      }
      for (var c : causes) if (c.faction >= 0 && c.faction < F) this.causes.add(c);
      this.touch = touch;
    }
  }

  // ------------------------------------------------------------------ codecs

  private static final Codec<int[]> INTS = Codec.INT_STREAM.xmap(IntStream::toArray, IntStream::of);
  private static final Codec<long[]> LONGS = Codec.LONG_STREAM.xmap(LongStream::toArray, LongStream::of);
  private static final Codec<Kind> KIND = Codec.STRING.xmap(Kind::of, Kind::name);
  private static final Codec<Cause> CAUSE = Codec.STRING.xmap(Cause::of, Cause::name);

  static final Codec<FactionState> FACTION_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      Codec.INT.fieldOf("strength").forGetter(s -> s.strength),
                      Codec.INT.fieldOf("silver").forGetter(s -> s.silver),
                      Codec.INT.fieldOf("blood").forGetter(s -> s.blood),
                      Codec.INT.fieldOf("food").forGetter(s -> s.food),
                      Codec.INT.fieldOf("steel").forGetter(s -> s.steel),
                      Codec.INT.fieldOf("relics").forGetter(s -> s.relics),
                      Codec.INT.fieldOf("stance").forGetter(s -> s.stance))
                  .apply(i, FactionState::new));

  static final Codec<Region> REGION_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      Codec.LONG.fieldOf("k").forGetter(r -> r.key),
                      Codec.INT.fieldOf("o").forGetter(r -> r.owner),
                      INTS.fieldOf("i").forGetter(r -> r.inf),
                      Codec.INT.fieldOf("c").forGetter(r -> r.challenger),
                      Codec.INT.fieldOf("s").forGetter(r -> r.streak),
                      Codec.BOOL.fieldOf("x").forGetter(r -> r.contested),
                      Codec.INT.fieldOf("t").forGetter(r -> r.threat),
                      Codec.INT.fieldOf("w").forGetter(r -> r.wealth),
                      Codec.LONG.fieldOf("seen").forGetter(r -> r.seen),
                      Codec.LONG.fieldOf("since").forGetter(r -> r.since))
                  .apply(i, Region::new));

  static final Codec<Settlement> SETTLEMENT_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      UUIDUtil.CODEC.fieldOf("id").forGetter(s -> s.id),
                      Codec.INT.fieldOf("f").forGetter(s -> s.faction),
                      Codec.INT.fieldOf("dim").forGetter(s -> s.dim),
                      Codec.STRING.fieldOf("site").forGetter(s -> s.site),
                      Codec.INT.fieldOf("x").forGetter(s -> s.x),
                      Codec.INT.fieldOf("y").forGetter(s -> s.y),
                      Codec.INT.fieldOf("z").forGetter(s -> s.z),
                      Codec.INT.fieldOf("r").forGetter(s -> s.radius),
                      Codec.INT.fieldOf("tier").forGetter(s -> s.tier),
                      Codec.INT.fieldOf("state").forGetter(s -> s.state),
                      Codec.INT.fieldOf("walls").forGetter(s -> s.walls),
                      Codec.INT.fieldOf("garrison").forGetter(s -> s.garrison),
                      Codec.INT.fieldOf("supplies").forGetter(s -> s.supplies),
                      Codec.LONG.fieldOf("found").forGetter(s -> s.found))
                  .apply(i, Settlement::new));

  static final Codec<LogEntry> LOG_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      Codec.LONG.fieldOf("t").forGetter(LogEntry::time),
                      KIND.fieldOf("k").forGetter(LogEntry::kind),
                      Codec.INT.fieldOf("a").forGetter(LogEntry::a),
                      Codec.INT.fieldOf("b").forGetter(LogEntry::b),
                      Codec.INT.fieldOf("dim").forGetter(LogEntry::dim),
                      Codec.INT.fieldOf("x").forGetter(LogEntry::x),
                      Codec.INT.fieldOf("z").forGetter(LogEntry::z),
                      Codec.INT.fieldOf("v").forGetter(LogEntry::value),
                      Codec.STRING.fieldOf("text").forGetter(LogEntry::text))
                  .apply(i, LogEntry::new));

  static final Codec<Change> CHANGE_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      Codec.LONG.fieldOf("t").forGetter(Change::time),
                      Codec.INT.fieldOf("dim").forGetter(Change::dim),
                      Codec.INT.fieldOf("rx").forGetter(Change::rx),
                      Codec.INT.fieldOf("rz").forGetter(Change::rz),
                      Codec.INT.fieldOf("from").forGetter(Change::from),
                      Codec.INT.fieldOf("to").forGetter(Change::to))
                  .apply(i, Change::new));

  static final Codec<Rumour> RUMOUR_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      CAUSE.fieldOf("k").forGetter(Rumour::kind),
                      Codec.STRING.fieldOf("who").forGetter(Rumour::subject),
                      Codec.INT.fieldOf("sev").forGetter(Rumour::severity),
                      Codec.INT.fieldOf("dim").forGetter(Rumour::dim),
                      Codec.INT.fieldOf("x").forGetter(Rumour::x),
                      Codec.INT.fieldOf("z").forGetter(Rumour::z),
                      Codec.LONG.fieldOf("t").forGetter(Rumour::time),
                      Codec.INT.fieldOf("by").forGetter(Rumour::believed))
                  .apply(i, Rumour::new));

  static final Codec<CauseRec> CAUSE_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      Codec.INT.fieldOf("f").forGetter(CauseRec::faction),
                      CAUSE.fieldOf("k").forGetter(CauseRec::kind),
                      Codec.INT.fieldOf("sev").forGetter(CauseRec::severity),
                      Codec.INT.fieldOf("dim").forGetter(CauseRec::dim),
                      Codec.INT.fieldOf("x").forGetter(CauseRec::x),
                      Codec.INT.fieldOf("z").forGetter(CauseRec::z),
                      Codec.LONG.fieldOf("t").forGetter(CauseRec::time),
                      Codec.INT.fieldOf("w").forGetter(CauseRec::witnesses))
                  .apply(i, CauseRec::new));

  static final Codec<PlayerFile> PLAYER_CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      UUIDUtil.CODEC.fieldOf("id").forGetter(p -> p.id),
                      Codec.STRING.fieldOf("name").forGetter(p -> p.name),
                      INTS.fieldOf("esteem").forGetter(p -> p.esteem),
                      INTS.fieldOf("grudge").forGetter(p -> p.grudge),
                      LONGS.fieldOf("last").forGetter(p -> p.last),
                      INTS.fieldOf("told").forGetter(p -> p.told),
                      CAUSE_CODEC.listOf().fieldOf("causes").forGetter(p -> p.causes),
                      Codec.LONG.fieldOf("touch").forGetter(p -> p.touch))
                  .apply(i, PlayerFile::new));

  static final Codec<WorldBrain> CODEC =
      RecordCodecBuilder.create(
          i ->
              i.group(
                      Codec.INT.fieldOf("version").forGetter(b -> VERSION),
                      Codec.LONG.fieldOf("clock").forGetter(b -> b.clock),
                      Identifier.CODEC.listOf().fieldOf("dims").forGetter(b -> b.dims),
                      FACTION_CODEC.listOf().fieldOf("factions").forGetter(b -> Arrays.asList(b.factions)),
                      INTS.fieldOf("relations").forGetter(b -> b.relations),
                      INTS.fieldOf("bias").forGetter(b -> b.bias),
                      REGION_CODEC.listOf().fieldOf("regions").forGetter(b -> new ArrayList<>(b.regions.values())),
                      SETTLEMENT_CODEC.listOf().fieldOf("settlements").forGetter(b -> new ArrayList<>(b.settlements.values())),
                      LOG_CODEC.listOf().fieldOf("ledger").forGetter(b -> new ArrayList<>(b.ledger)),
                      CHANGE_CODEC.listOf().fieldOf("history").forGetter(b -> new ArrayList<>(b.history)),
                      RUMOUR_CODEC.listOf().fieldOf("rumours").forGetter(b -> new ArrayList<>(b.rumours)),
                      PLAYER_CODEC.listOf().fieldOf("players").forGetter(b -> new ArrayList<>(b.players.values())))
                  .apply(i, WorldBrain::decoded));

  static final SavedDataType<WorldBrain> TYPE =
      new SavedDataType<>(Identifier.fromNamespaceAndPath("noctis", "world"), () -> new WorldBrain(), CODEC);

  // ------------------------------------------------------------------ state

  long clock;
  final List<Identifier> dims = new ArrayList<>();
  final FactionState[] factions = new FactionState[F];
  /** Symmetric F x F matrix, -100..100. The diagonal is unused. */
  int[] relations = new int[F * F];
  /** Symmetric F x F matrix of lasting pulls on the natural relation: what treaties, wars and old grievances add to {@link #baseline}. */
  int[] bias = new int[F * F];
  final Long2ObjectOpenHashMap<Region> regions = new Long2ObjectOpenHashMap<>();
  final Map<UUID, Settlement> settlements = new LinkedHashMap<>();
  final ArrayDeque<LogEntry> ledger = new ArrayDeque<>();
  final ArrayDeque<Change> history = new ArrayDeque<>();
  final ArrayDeque<Rumour> rumours = new ArrayDeque<>();
  final Map<UUID, PlayerFile> players = new HashMap<>();
  /** Runtime only: the game time of the last tick handled, so a frozen game does not repeat a cycle. */
  long lastTick = -1;
  private final int[] scratch = new int[F];

  WorldBrain() {
    seed();
  }

  /** Builds a brain from decoded data. A different version or malformed arrays start the world over: nothing here is kept for compatibility. */
  private static WorldBrain decoded(
      int version, long clock, List<Identifier> dims, List<FactionState> fs, int[] rel, int[] bias, List<Region> regions, List<Settlement> settlements,
      List<LogEntry> ledger, List<Change> history, List<Rumour> rumours, List<PlayerFile> players) {
    var b = new WorldBrain();
    if (version != VERSION || fs.size() != F || rel.length != F * F || bias.length != F * F) return b;
    b.clock = clock;
    b.dims.addAll(dims.size() > 255 ? dims.subList(0, 255) : dims);
    for (int f = 0; f < F; f++) b.factions[f] = fs.get(f);
    for (int a = 0; a < F; a++)
      for (int c = a + 1; c < F; c++) {
        int v = Math.clamp(rel[a * F + c], -100, 100);
        b.relations[a * F + c] = v;
        b.relations[c * F + a] = v;
        int u = Math.clamp(bias[a * F + c], -150, 150);
        b.bias[a * F + c] = u;
        b.bias[c * F + a] = u;
      }
    for (var r : regions) if (b.regions.size() < MAX_REGIONS && keyDim(r.key) < b.dims.size()) b.regions.put(r.key, r);
    for (var s : settlements) if (b.settlements.size() < MAX_SETTLEMENTS && s.dim < b.dims.size()) b.settlements.put(s.id, s);
    for (var e : tail(ledger, MAX_LEDGER)) b.ledger.addLast(e);
    for (var e : tail(history, MAX_HISTORY)) b.history.addLast(e);
    for (var e : tail(rumours, MAX_RUMOURS)) b.rumours.addLast(e);
    for (var p : players) if (b.players.size() < MAX_PLAYERS) b.players.put(p.id, p);
    return b;
  }

  private static <T> List<T> tail(List<T> l, int max) {
    return l.size() <= max ? l : l.subList(l.size() - max, l.size());
  }

  /** Factions with their pact's stocks and the natural relations of docs/FACTION_AI.md 4.3. */
  private void seed() {
    for (int f = 0; f < F; f++) factions[f] = FactionState.seed(f);
    for (int a = 0; a < F; a++)
      for (int c = 0; c < F; c++) relations[a * F + c] = a == c ? 0 : baseline(a, c);
  }

  /** Forgets everything the world has learned and starts again from the seed. Settlements come back as their chunks load or {@link #rescan} runs. */
  void reset() {
    clock = 0;
    java.util.Arrays.fill(bias, 0);
    dims.clear();
    regions.clear();
    settlements.clear();
    ledger.clear();
    history.clear();
    rumours.clear();
    players.clear();
    if (realm != null) realm.reset();
    seed();
    setDirty();
  }

  // ------------------------------------------------------------------ access

  static WorldBrain get(MinecraftServer server) {
    return server.getDataStorage().computeIfAbsent(TYPE);
  }

  static WorldBrain get(ServerLevel level) {
    return get(level.getServer());
  }

  /** The faction that owns the region under this block in this level, or -1. Never creates a region. */
  static int owner(ServerLevel level, BlockPos pos) {
    return get(level).ownerAt(level.dimension().identifier(), pos.getX(), pos.getZ());
  }

  static int owner(ServerLevel level, int x, int z) {
    return get(level).ownerAt(level.dimension().identifier(), x, z);
  }

  static int influence(ServerLevel level, BlockPos pos, int faction) {
    return get(level).influenceAt(level.dimension().identifier(), pos.getX(), pos.getZ(), faction);
  }

  static boolean contested(ServerLevel level, BlockPos pos) {
    var r = get(level).regionAt(level.dimension().identifier(), pos.getX(), pos.getZ(), false);
    return r != null && r.contested;
  }

  // region keys: 8 bits of dimension, 28 bits of rx, 28 bits of rz
  static long key(int dim, int rx, int rz) {
    return ((long) (dim & 0xFF) << 56) | ((long) (rx & 0xFFFFFFF) << 28) | (rz & 0xFFFFFFFL);
  }

  static int keyDim(long k) {
    return (int) (k >>> 56);
  }

  static int keyX(long k) {
    return ((int) ((k >>> 28) & 0xFFFFFFF) << 4) >> 4;
  }

  static int keyZ(long k) {
    return ((int) (k & 0xFFFFFFF) << 4) >> 4;
  }

  /** Index of a dimension in the brain's table, added when new. */
  int dim(Identifier id) {
    int i = dims.indexOf(id);
    if (i >= 0) return i;
    if (dims.size() >= 255) return 255;
    dims.add(id);
    setDirty();
    return dims.size() - 1;
  }

  /** Index of a dimension, or -1 when the brain has never seen it. */
  int dimIfKnown(Identifier id) {
    return dims.indexOf(id);
  }

  String dimName(int i) {
    return i >= 0 && i < dims.size() ? dims.get(i).getPath() : "?";
  }

  Region regionAt(Identifier dim, int x, int z, boolean create) {
    int d = create ? dim(dim) : dimIfKnown(dim);
    return d < 0 ? null : region(d, x >> CELL_SHIFT, z >> CELL_SHIFT, create);
  }

  Region region(int dim, int rx, int rz, boolean create) {
    long k = key(dim, rx, rz);
    var r = regions.get(k);
    if (r != null || !create) return r;
    if (regions.size() >= MAX_REGIONS) return null;
    r = new Region(k);
    regions.put(k, r);
    return r;
  }

  int ownerAt(Identifier dim, int x, int z) {
    var r = regionAt(dim, x, z, false);
    return r == null ? -1 : r.owner;
  }

  int influenceAt(Identifier dim, int x, int z, int faction) {
    var r = regionAt(dim, x, z, false);
    return r == null || faction < 0 || faction >= F ? 0 : r.inf[faction];
  }

  // ------------------------------------------------------------------ settlements

  /**
   * Registers a settlement. The id is derived from dimension, structure and centre, so registering the same structure
   * again (a chunk that reloads) returns the existing one.
   */
  Settlement settle(int faction, Identifier dim, String site, int x, int y, int z, int radius, int tier, long now) {
    UUID id = UUID.nameUUIDFromBytes((dim + "|" + site + "|" + x + "," + z).getBytes(StandardCharsets.UTF_8));
    var have = settlements.get(id);
    if (have != null || settlements.size() >= MAX_SETTLEMENTS) return have;
    int t = Math.clamp(tier, 1, RADIUS.length - 1);
    var s = new Settlement(id, faction, dim(dim), site, x, y, z, radius, t, SState.THRIVING.ordinal(), Math.min(5, t), 25 + 10 * t, 70, now);
    settlements.put(id, s);
    log(now, Kind.SETTLEMENT, faction, -1, s.dim, x, z, t, site);
    return s;
  }

  List<Settlement> settlementsOf(int faction) {
    var out = new ArrayList<Settlement>();
    for (var s : settlements.values()) if (s.faction == faction) out.add(s);
    return out;
  }

  /** The nearest settlement in the same dimension within maxDist blocks (horizontal), or null. */
  Settlement nearest(Identifier dim, int x, int z, double maxDist) {
    int d = dimIfKnown(dim);
    Settlement best = null;
    double bd = maxDist * maxDist;
    for (var s : settlements.values()) {
      if (s.dim != d) continue;
      double dx = s.x - x, dz = s.z - z, dd = dx * dx + dz * dz;
      if (dd <= bd) {
        bd = dd;
        best = s;
      }
    }
    return best;
  }

  /**
   * The settlement this point belongs to: the one whose edge (its radius) is closest, as long as the point is no more than
   * slack blocks outside it. Null when the point is in the wilds. When a faction is given only its settlements count.
   */
  Settlement within(Identifier dim, int x, int z, int slack, int faction) {
    int d = dimIfKnown(dim);
    if (d < 0) return null;
    Settlement best = null;
    double bd = Double.MAX_VALUE;
    for (var s : settlements.values()) {
      if (s.dim != d || (faction >= 0 && s.faction != faction)) continue;
      double dx = s.x - x, dz = s.z - z, edge = Math.sqrt(dx * dx + dz * dz) - s.radius;
      if (edge <= slack && edge < bd) {
        bd = edge;
        best = s;
      }
    }
    return best;
  }

  // ------------------------------------------------------------------ relations (4.3)

  /**
   * The natural relation of two factions at the start of a world. By pact: vampire houses scheme against each other
   * and unite against hunters, werewolf packs are territorial, the hunter orders are a federation; then the known
   * rivalries and kinships of the nine.
   */
  static int baseline(int a, int b) {
    return a == b ? 100 : BASE[a * F + b];
  }

  private static int natural(int a, int b) {
    String x = Denizens.FACTIONS[a].id(), y = Denizens.FACTIONS[b].id();
    int pa = bloc(a), pb = bloc(b);
    int v;
    if (pa == pb) v = pa == 0 ? -8 : pa == 1 ? -10 : 30;
    else if (pa + pb == 1) v = -40; // courts and packs
    else v = -70; // anyone and the hunters
    // Pairs that are not what their pacts say, in either order.
    for (var o : OVERRIDES) if ((o.a.equals(x) && o.b.equals(y)) || (o.a.equals(y) && o.b.equals(x))) v = o.v;
    return v;
  }

  private record Over(String a, String b, int v) {}

  private static final List<Over> OVERRIDES =
      List.of(
          new Over("vesper", "frostfang", -35), // the old feud of the first three clans
          new Over("vesper", "dawn", -65),
          new Over("frostfang", "dawn", -65),
          new Over("vesper", "thorns", -25), // rival courts
          new Over("vesper", "pale", -12),
          new Over("vesper", "cinder", -18),
          new Over("thorns", "pale", -30),
          new Over("thorns", "cinder", -8),
          new Over("pale", "cinder", -22),
          new Over("frostfang", "ashen", -20), // territorial packs
          new Over("frostfang", "bjorn", 30), // northern kin
          new Over("ashen", "bjorn", -12),
          new Over("dawn", "penitent", 25), // zealots inside the federation
          new Over("vesper", "penitent", -80),
          new Over("thorns", "penitent", -80),
          new Over("pale", "penitent", -80),
          new Over("cinder", "penitent", -80),
          new Over("frostfang", "penitent", -75),
          new Over("ashen", "penitent", -75),
          new Over("penitent", "bjorn", -75));

  /** The natural relation of every pair, computed once. */
  private static final int[] BASE = new int[F * F];

  static {
    for (int a = 0; a < F; a++) for (int c = 0; c < F; c++) BASE[a * F + c] = a == c ? 100 : natural(a, c);
  }

  int relation(int a, int b) {
    return a == b ? 100 : relations[a * F + b];
  }

  static Rel state(int value) {
    return value <= -60 ? Rel.WAR : value <= -25 ? Rel.TENSION : value < 25 ? Rel.NEUTRAL : value < 60 ? Rel.ACCORD : Rel.ALLIANCE;
  }

  Rel stateOf(int a, int b) {
    return state(relation(a, b));
  }

  /** Sets a relation (both directions) and logs the change when it crosses into another state. */
  void setRelation(int a, int b, int value, long now) {
    if (a == b || a < 0 || b < 0 || a >= F || b >= F) return;
    int v = Math.clamp(value, -100, 100);
    var before = stateOf(a, b);
    if (relations[a * F + b] == v) return;
    relations[a * F + b] = v;
    relations[b * F + a] = v;
    setDirty();
    var after = state(v);
    if (after != before) log(now, Kind.RELATION, a, b, -1, 0, 0, after.ordinal(), "");
  }

  int shiftRelation(int a, int b, int delta, long now) {
    setRelation(a, b, relation(a, b) + delta, now);
    return relation(a, b);
  }

  /** The lasting pull on a pair's natural relation (treaties, wars, grievances). */
  int biasOf(int a, int b) {
    return a == b ? 0 : bias[a * F + b];
  }

  void setBias(int a, int b, int v) {
    if (a == b || a < 0 || b < 0 || a >= F || b >= F) return;
    v = Math.clamp(v, -150, 150);
    if (bias[a * F + b] == v) return;
    bias[a * F + b] = v;
    bias[b * F + a] = v;
    setDirty();
  }

  /** The relation a pair settles at: its natural value plus the pull, within -100 and 100. */
  int settled(int a, int b) {
    return Math.clamp(baseline(a, b) + biasOf(a, b), -100, 100);
  }

  // ------------------------------------------------------------------ ledger, history, rumours

  void log(long now, Kind kind, int a, int b, int dim, int x, int z, int value, String text) {
    if (ledger.size() >= MAX_LEDGER) ledger.removeFirst();
    ledger.addLast(new LogEntry(now, kind, a, b, dim, x, z, value, text));
    setDirty();
  }

  private void changed(long now, Region r, int from, int to) {
    if (history.size() >= MAX_HISTORY) history.removeFirst();
    history.addLast(new Change(now, r.dim(), r.rx(), r.rz(), from, to));
  }

  void addRumour(Cause kind, String subject, int severity, int dim, int x, int z, long now, int believedMask) {
    if (rumours.size() >= MAX_RUMOURS) rumours.removeFirst();
    rumours.addLast(new Rumour(kind, subject, Math.clamp(severity, 1, 100), dim, x, z, now, believedMask & ((1 << F) - 1)));
    setDirty();
  }

  // ------------------------------------------------------------------ standing (4.8)

  /** Which rung of the ladder a grudge stands on: 0 calm, then 1 cold shoulder up to 7 extermination. */
  static int rungOf(int grudge) {
    int r = 0;
    while (r < RUNG_AT.length && grudge >= RUNG_AT[r]) r++;
    return r;
  }

  static final String[] RUNG_NAME = {
    T.n("Calm"), T.n("Cold shoulder"), T.n("Watched"), T.n("Warning"), T.n("Bounty"), T.n("Reprisals"), T.n("Open war"), T.n("Extermination")
  };

  PlayerFile file(UUID id, boolean create) {
    var p = players.get(id);
    if (p != null || !create) return p;
    if (players.size() >= MAX_PLAYERS) evictPlayer();
    p = new PlayerFile(id, "", new int[0], new int[0], new long[0], new int[0], List.of(), 0);
    players.put(id, p);
    return p;
  }

  /** Makes room: the quietest file without a grudge goes first, then the oldest of all. */
  private void evictPlayer() {
    PlayerFile pick = null;
    for (var p : players.values()) {
      boolean calm = Arrays.stream(p.grudge).sum() == 0;
      boolean pickCalm = pick != null && Arrays.stream(pick.grudge).sum() == 0;
      if (pick == null || (calm && !pickCalm) || (calm == pickCalm && p.touch < pick.touch)) pick = p;
    }
    if (pick != null) players.remove(pick.id);
  }

  int esteem(UUID id, int faction) {
    var p = players.get(id);
    return p == null ? 0 : p.esteem[faction];
  }

  int grudge(UUID id, int faction) {
    var p = players.get(id);
    return p == null ? 0 : p.grudge[faction];
  }

  int rung(UUID id, int faction) {
    return rungOf(grudge(id, faction));
  }

  List<CauseRec> causes(UUID id, int faction) {
    var out = new ArrayList<CauseRec>();
    var p = players.get(id);
    if (p != null) for (var c : p.causes) if (c.faction == faction) out.add(c);
    return out;
  }

  /** Raises or lowers esteem (what they think of you), -100..100. Returns the new value. */
  int adjustEsteem(UUID id, String name, int faction, int delta, long now) {
    var p = file(id, true);
    if (!name.isEmpty()) p.name = name;
    p.esteem[faction] = Math.clamp(p.esteem[faction] + delta, -100, 100);
    p.touch = now;
    setDirty();
    return p.esteem[faction];
  }

  /**
   * Adds to a grudge (0..100) and remembers why. Two causes of the same kind within a minute merge into one with the
   * summed severity; a faction remembers at most {@link #MAX_CAUSES} causes per player, the oldest forgotten first.
   * Crossing a rung is written to the ledger. Returns the new grudge.
   */
  int addGrudge(UUID id, String name, int faction, int amount, Cause kind, int dim, int x, int z, int witnesses, long now) {
    var p = file(id, true);
    if (!name.isEmpty()) p.name = name;
    int before = p.grudge[faction];
    p.grudge[faction] = Math.clamp(before + Math.max(0, amount), 0, 100);
    p.last[faction] = now;
    p.touch = now;
    CauseRec merged = null;
    int at = -1;
    for (int i = p.causes.size() - 1; i >= 0 && merged == null; i--) {
      var c = p.causes.get(i);
      if (c.faction == faction && c.kind == kind && now - c.time <= 1200) {
        merged = new CauseRec(faction, kind, Math.min(100, c.severity + amount), dim, x, z, now, Math.max(c.witnesses, witnesses));
        at = i;
      }
    }
    if (merged != null) p.causes.set(at, merged);
    else {
      p.causes.add(new CauseRec(faction, kind, Math.clamp(amount, 1, 100), dim, x, z, now, witnesses));
      int count = 0;
      for (var c : p.causes) if (c.faction == faction) count++;
      for (int i = 0; count > MAX_CAUSES && i < p.causes.size(); i++)
        if (p.causes.get(i).faction == faction) {
          p.causes.remove(i);
          count--;
          i--;
        }
    }
    rungLog(p, faction, before, p.grudge[faction], now);
    setDirty();
    return p.grudge[faction];
  }

  /**
   * Moves a grudge by a signed amount without recording a cause (a raid's aftermath, a tribute, a duel). Returns the new
   * grudge. A rise past a rung is logged the same way as any other.
   */
  int shiftGrudge(UUID id, String name, int faction, int delta, long now) {
    var p = file(id, true);
    if (!name.isEmpty()) p.name = name;
    int before = p.grudge[faction];
    p.grudge[faction] = Math.clamp(before + delta, 0, 100);
    if (p.grudge[faction] > before) p.last[faction] = now;
    p.touch = now;
    rungLog(p, faction, before, p.grudge[faction], now);
    setDirty();
    return p.grudge[faction];
  }

  /**
   * A faction takes the region under a point by force (a raid that overran a home). Sets the owner, raises its influence
   * so the next cycles do not undo it at once and writes the change to the history and the ledger. Returns false when the
   * region cannot be had (the table is full or the faction already owns it).
   */
  boolean claim(int dim, int x, int z, int faction, long now) {
    var r = region(dim, x >> CELL_SHIFT, z >> CELL_SHIFT, true);
    if (r == null || r.owner == faction) return false;
    int from = r.owner;
    r.owner = faction;
    r.since = now;
    r.challenger = -1;
    r.streak = 0;
    r.inf[faction] = Math.max(r.inf[faction], CLAIM + FLIP_MARGIN + 60);
    changed(now, r, from, faction);
    int cx = r.rx() * CELL + CELL / 2, cz = r.rz() * CELL + CELL / 2;
    if (from >= 0) log(now, Kind.FLIP, faction, from, dim, cx, cz, 0, "");
    setDirty();
    return true;
  }

  /** Debug setter used by the command: sets the grudge outright without a cause (or with the given one when it grows). */
  int setGrudge(UUID id, String name, int faction, int value, long now) {
    var p = file(id, true);
    if (!name.isEmpty()) p.name = name;
    int before = p.grudge[faction];
    p.grudge[faction] = Math.clamp(value, 0, 100);
    if (p.grudge[faction] > before) p.last[faction] = now;
    p.touch = now;
    log(now, Kind.GRUDGE, faction, -1, -1, 0, 0, p.grudge[faction], p.name);
    rungLog(p, faction, before, p.grudge[faction], now);
    setDirty();
    return p.grudge[faction];
  }

  /**
   * Hook for the raid planner (docs/FACTION_AI.md 4.9, build step 9b): how hard this faction wants to hit this player,
   * 0 to 100. Nothing below the Bounty rung (a grudge under 55) ever raises it; from there it climbs linearly to 100 at
   * Extermination. The planner reads it, the escalation ladder (Ladder) feeds it, and nothing else consumes it yet.
   */
  int raidPressure(UUID id, int faction) {
    int g = grudge(id, faction);
    return rungOf(g) < 4 ? 0 : Math.clamp((g - 54) * 100 / 46, 1, 100);
  }

  static int raidPressure(net.minecraft.server.level.ServerPlayer p, int faction) {
    return get(p.level()).raidPressure(p.getUUID(), faction);
  }

  /** The faction with the highest raid pressure on this player, or -1 when none is at the Bounty rung. */
  int raidTarget(UUID id) {
    int best = -1, bv = 0;
    for (int f = 0; f < F; f++) {
      int v = raidPressure(id, f);
      if (v > bv) {
        bv = v;
        best = f;
      }
    }
    return best;
  }

  private void rungLog(PlayerFile p, int faction, int before, int after, long now) {
    int a = rungOf(before), b = rungOf(after);
    if (a != b) log(now, Kind.RUNG, faction, -1, -1, 0, 0, b, p.name);
  }

  // ------------------------------------------------------------------ the cycles

  /** Every 20 ticks: take in discovered structures, mark the regions players stand in. */
  void fastCycle(MinecraftServer server, long now) {
    for (int n = 0; n < 8; n++) {
      var f = PENDING.poll();
      if (f == null) break;
      PENDING_SIZE.decrementAndGet();
      settle(f.faction, f.dim, f.site, f.x, f.y, f.z, f.radius, f.tier, now);
    }
    var list = server.getPlayerList().getPlayers();
    for (int i = 0; i < list.size(); i++) {
      var p = list.get(i);
      var r = regionAt(p.level().dimension().identifier(), p.getBlockX(), p.getBlockZ(), true);
      if (r != null) r.seen = now;
      var file = players.get(p.getUUID());
      if (file != null && file.name.isEmpty()) file.name = p.getPlainTextName();
    }
  }

  /** Every 100 ticks: settlements radiate, influence moves toward them, owners are judged, empty regions are dropped. */
  void influenceCycle(long now) {
    clock = now;
    boolean changed = false;
    for (var r : regions.values()) Arrays.fill(r.tgt, 0);
    int[] strength = scratch;
    Arrays.fill(strength, 0);
    for (var s : settlements.values()) {
      int power = s.power();
      strength[s.faction] += power;
      if (power <= 0) continue;
      int rad = RADIUS[s.tier], ext = Math.min(3, s.radius >> CELL_SHIFT), span = rad + ext;
      int[] w = WEIGHT[s.tier];
      for (int dz = -span; dz <= span; dz++) {
        int ez = Math.max(0, Math.abs(dz) - ext);
        if (ez > rad) continue;
        for (int dx = -span; dx <= span; dx++) {
          int ex = Math.max(0, Math.abs(dx) - ext);
          if (ex > rad) continue;
          int weight = w[ex * (rad + 1) + ez];
          if (weight == 0) continue;
          var r = region(s.dim, s.cx() + dx, s.cz() + dz, true);
          if (r != null) r.tgt[s.faction] += power * weight >> 10;
        }
      }
    }
    for (int f = 0; f < F; f++) {
      if (factions[f].strength != strength[f]) {
        factions[f].strength = strength[f];
        changed = true;
      }
    }
    for (var it = regions.values().iterator(); it.hasNext(); ) {
      var r = it.next();
      for (int f = 0; f < F; f++) {
        int target = Math.min(INF_MAX, r.tgt[f]), v = r.inf[f];
        if (target > v) v = Math.min(target, v + Math.max(1, (target - v) >> GROW_SHIFT));
        else if (target < v) v = Math.max(target, v - Math.max(1, (v - target) >> DECAY_SHIFT));
        if (v != r.inf[f]) {
          r.inf[f] = v;
          changed = true;
        }
      }
      changed |= judge(r, now);
      if (r.owner < 0 && r.idle() && r.threat == 0 && now - r.seen > PRUNE_AGE) {
        it.remove();
        changed = true;
      }
    }
    if (changed) setDirty();
  }

  /** Decides ownership of one region (4.1). Returns true when anything about it changed. */
  private boolean judge(Region r, long now) {
    int top = -1, second = -1, strong = 0;
    for (int f = 0; f < F; f++) {
      int v = r.inf[f];
      if (v >= CONTEST_MIN) strong++;
      if (top < 0 || v > r.inf[top]) {
        second = top;
        top = f;
      } else if (second < 0 || v > r.inf[second]) second = f;
    }
    boolean was = r.contested, moved = false;
    r.contested = strong >= 2;
    int vt = r.inf[top], vs = second < 0 ? 0 : r.inf[second];
    int challenger = -1, need = 0;
    if (r.owner < 0) {
      if (vt >= CLAIM && vt - vs >= CLAIM_MARGIN) {
        challenger = top;
        need = CLAIM_CYCLES;
      }
    } else {
      int own = r.inf[r.owner];
      if (top != r.owner && vt >= CLAIM && vt > own + FLIP_MARGIN) {
        challenger = top;
        need = FLIP_CYCLES;
      } else if (own < HOLD && (top == r.owner || vt < CLAIM)) {
        challenger = ABANDON;
        need = ABANDON_CYCLES;
      }
    }
    if (challenger < 0) {
      moved = r.challenger != -1 || r.streak != 0;
      r.challenger = -1;
      r.streak = 0;
    } else {
      if (r.challenger == challenger) r.streak++;
      else {
        r.challenger = challenger;
        r.streak = 1;
      }
      moved = true;
      if (r.streak >= need) {
        int from = r.owner, to = challenger == ABANDON ? -1 : challenger;
        r.owner = to;
        r.since = now;
        r.challenger = -1;
        r.streak = 0;
        changed(now, r, from, to);
        int x = r.rx() * CELL + CELL / 2, z = r.rz() * CELL + CELL / 2;
        if (from >= 0 && to >= 0) log(now, Kind.FLIP, to, from, r.dim(), x, z, 0, "");
        else if (from >= 0) log(now, Kind.LOSS, from, -1, r.dim(), x, z, 0, "");
        // A first claim goes to the history only: a new town claims a dozen cells at once and would drown the ledger.
      }
    }
    return moved || was != r.contested;
  }

  /** Every 600 ticks: rumours age out. */
  void slowCycle(long now) {
    while (!rumours.isEmpty() && now - rumours.peekFirst().time > RUMOUR_LIFE) {
      rumours.removeFirst();
      setDirty();
    }
  }

  /** Every 1200 ticks: relations drift back toward their natural values; a quiet player's grudges cool by a point. */
  void relationsCycle(long now) {
    for (int a = 0; a < F; a++)
      for (int c = a + 1; c < F; c++) {
        int v = relations[a * F + c], base = Math.clamp(baseline(a, c) + bias[a * F + c], -100, 100);
        if (v != base) setRelation(a, c, v + Integer.signum(base - v), now);
      }
    for (var p : players.values())
      for (int f = 0; f < F; f++)
        if (p.grudge[f] > 0 && now - p.last[f] >= QUIET) {
          int before = p.grudge[f]--;
          rungLog(p, f, before, p.grudge[f], now);
          setDirty();
        }
  }

  // ------------------------------------------------------------------ discovery of settlements

  /** A settlement waiting to be registered: found by a chunk event, registered on the next fast cycle. */
  record Found(Identifier dim, String site, int faction, int tier, int x, int y, int z, int radius) {}

  private static final ConcurrentLinkedQueue<Found> PENDING = new ConcurrentLinkedQueue<>();
  private static final AtomicInteger PENDING_SIZE = new AtomicInteger();

  static void offer(Found f) {
    if (PENDING_SIZE.get() >= 256) return;
    PENDING_SIZE.incrementAndGet();
    PENDING.add(f);
  }

  static int pending() {
    return PENDING_SIZE.get();
  }

  static void clearPending() {
    PENDING.clear();
    PENDING_SIZE.set(0);
  }

  /** Queues every faction structure that starts in this chunk. Reads the chunk's own structure starts only. */
  static void collect(ServerLevel level, ChunkAccess chunk) {
    var starts = chunk.getAllStarts();
    if (starts.isEmpty()) return;
    var registry = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    for (var en : starts.entrySet()) {
      var start = en.getValue();
      if (!start.isValid()) continue;
      var id = registry.getKey(en.getKey());
      if (id == null || !id.getNamespace().equals("noctis")) continue;
      var site = SITES.get(id.getPath());
      if (site == null) continue;
      var box = start.getBoundingBox();
      var c = box.getCenter();
      offer(new Found(level.dimension().identifier(), id.getPath(), site.faction, site.tier, c.getX(), box.minY(), c.getZ(), Math.max(box.getXSpan(), box.getZSpan()) / 2));
    }
  }

  /** Looks at every loaded chunk around the players (16 chunks each way) for faction structures. Used after a reset. Returns the number of chunks looked at. */
  static int rescan(MinecraftServer server) {
    int seen = 0;
    for (var p : server.getPlayerList().getPlayers()) {
      var level = p.level();
      int cx = p.getBlockX() >> 4, cz = p.getBlockZ() >> 4;
      for (int dz = -16; dz <= 16; dz++)
        for (int dx = -16; dx <= 16; dx++) {
          var chunk = level.getChunkSource().getChunkNow(cx + dx, cz + dz);
          if (chunk == null) continue;
          seen++;
          collect(level, chunk);
        }
    }
    return seen;
  }

  // ------------------------------------------------------------------ runtime hooks and tick

  /** Measured cost since the server started (or the last reset of the counters). Nanoseconds spent in cycles; ticks seen; the longest single tick. */
  static long statTicks, statNanos, statMaxNanos, statCycles;

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("WorldBrain.onTick", WorldBrain::onTick));
    bus.addListener(WorldBrain::onChunk);
    // Discoveries from the spawn chunks arrive while the world loads, so the queue is cleared when a server stops, not when it starts.
    bus.addListener((ServerStoppedEvent e) -> clearPending());
    bus.addListener((RegisterCommandsEvent e) -> WorldCommand.register(e.getDispatcher()));
    bus.addListener((RegisterCommandsEvent e) -> TravelCommand.register(e.getDispatcher()));
  }

  static void onChunk(ChunkEvent.Load e) {
    if (e.getLevel() instanceof ServerLevel level && Config.brain()) collect(level, e.getChunk());
  }

  static void onTick(ServerTickEvent.Post e) {
    var level = e.getServer().overworld();
    if (Config.brain()) tick(level);
    else if (level.getGameTime() % Raids.TICK == Raids.AT) Raids.step(e.getServer(), get(level), level.getGameTime()); // raids need the brain: recall what is under way
  }

  /** One server tick of the brain, driven by the overworld clock. Cheap unless one of the four staggered cycles falls on this tick. */
  static void tick(ServerLevel level) {
    get(level).step(level.getServer(), level.getGameTime());
  }

  /** Runs whatever cycles fall on this game time (each game time is handled once). */
  void step(MinecraftServer server, long now) {
    if (now == lastTick) return;
    lastTick = now;
    statTicks++;
    boolean fast = now % FAST == FAST_AT, influence = now % INFLUENCE == INFLUENCE_AT, slow = now % SLOW == SLOW_AT, relations = now % RELATIONS == RELATIONS_AT;
    // The raid tick runs with the switch off too: that is when it recalls the raids still under way (Raids.step).
    boolean raids = now % Raids.TICK == Raids.AT;
    int realm = Realm.cycleAt(now);
    if (!(fast | influence | slow | relations | raids) && realm < 0) return;
    long t0 = System.nanoTime();
    long pt = Perf.t();
    if (fast) fastCycle(server, now);
    pt = lap(">Brain.fast", pt);
    if (influence) influenceCycle(now);
    pt = lap(">Brain.influence", pt);
    if (slow) slowCycle(now);
    pt = lap(">Brain.slow", pt);
    if (relations) relationsCycle(now);
    pt = lap(">Brain.relations", pt);
    if (raids) Raids.step(server, this, now);
    pt = lap(">Brain.raids", pt);
    if (realm >= 0 && Config.brain()) realm(server).step(server, this, now);
    if (Perf.ON && realm >= 0) lap(REALM_LAPS[realm], pt);
    long dt = System.nanoTime() - t0;
    statNanos += dt;
    statCycles++;
    if (dt > statMaxNanos) statMaxNanos = dt;
  }

  private static final String[] REALM_LAPS = {">Realm.economy", ">Realm.parties", ">Realm.diplomacy", ">Realm.director", ">Realm.gossip"};

  /** The cost harness: the time since {@code t0} goes to the section {@code name}, and a new lap starts. Free when the harness is off. */
  private static long lap(String name, long t0) {
    if (!Perf.ON) return 0;
    long now = System.nanoTime();
    if (now - t0 > 1000) Perf.end(name, t0);
    return now;
  }

  /** The realm book of this brain: the server's own when this is the server's brain, a private one for a synthetic brain of a test. Runtime only. */
  private Realm realm;

  Realm realm(MinecraftServer server) {
    if (realm == null) realm = server != null && get(server) == this ? Realm.book(server) : Realm.fresh(0xC0FFEEL);
    return realm;
  }

  void realm(Realm r) {
    realm = r;
  }

  static void resetStats() {
    statTicks = 0;
    statNanos = 0;
    statMaxNanos = 0;
    statCycles = 0;
  }
}
