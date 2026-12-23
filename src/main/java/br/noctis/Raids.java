package br.noctis;

import br.noctis.RaidForces.Defences;
import br.noctis.RaidForces.Role;
import br.noctis.WorldBrain.Cause;
import com.mojang.serialization.Codec;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.npc.villager.AbstractVillager;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * Staged raids on a player's home (docs/FACTION_AI.md 4.9, build step 9b). A faction whose grudge against a player has
 * reached the Reprisals rung plans one raid at a time on the player's hearth (the bed, coffin or anchor they respawn at,
 * else the last Pact Altar they used, else the player themselves). The raid is a state machine with a clock that is
 * passed in, never read: SCOUTS (days of spying that the player can disturb) then WARNING (one to three days of omens
 * and a banner at the edge of the land) then MARCH (a column on a planned route that can be ambushed) then WAVES (three
 * waves with roles, a commander and a champion, adapted to what the scouts saw) then the aftermath written back into the
 * {@link WorldBrain}. Each pact raids in its own way; see {@link RaidForces}.
 *
 * <p>The raid book is one SavedData ({@code data/noctis_raids.dat}) holding the raids under way, the last reports, the
 * hearths, the cooldowns, the roster of named champions (Nemesis-ready), and the peace deals of {@link Peace}. All of it
 * is server-thread only and bounded. When nobody is near the target, a raid is resolved abstractly and the report waits
 * for the player's next login.
 */
final class Raids extends SavedData {
  // ------------------------------------------------------------------ constants

  /** The raid tick runs every TICK ticks (offset AT); the planner every PLAN ticks. They never coincide with the brain's own cycles. */
  static final int TICK = 20, AT = 9, PLAN = 200;
  static final long DAY = 24000L;
  /** Lowest rung that plans a raid (Reprisals) and Blood Levels: a raid needs the config level, banners are hung from WARN_LEVEL. */
  static final int MIN_RUNG = 5, WARN_LEVEL = 10;
  /** Pause after a raid before any other on the same player, and before another of the same faction (ticks, times the config scale). */
  static final long COOL_ANY = 2 * DAY, COOL_FACTION = 3 * DAY;
  static final int MAX_RAIDS = 8, MAX_HISTORY = 24, MAX_ROSTER = 32, MAX_HEARTHS = 256, MAX_PENDING = 6, MAX_CAPTIVES = 16;
  /** Ticks of undefended contact with the heart of the home that end a raid in its favour. */
  static final int BREACH_LIMIT = 1200;
  /** Ticks a wave may last, and the pause before the next. */
  static final long WAVE_LIFE = 6000, WAVE_PAUSE = 600;
  /** The time of day each bloc attacks from, and for how long: vampires at dusk, packs a little later, the Order at first light. */
  static final long[] WINDOW_AT = {13000, 13500, 1000}, WINDOW_LEN = {10000, 9500, 11000};

  /** Tests set this to force the master switch regardless of the config. */
  static Boolean override;

  static boolean enabled() {
    return override != null ? override : Config.raids();
  }

  enum Phase {
    SCOUTS(T.n("Scouts")),
    WARNING(T.n("Warning")),
    MARCH(T.n("March")),
    WAVES(T.n("Assault")),
    DONE(T.n("Over"));
    final String label;

    Phase(String label) {
      this.label = label;
    }
  }

  enum Outcome {
    NONE(T.n("Under way")),
    REPELLED(T.n("Repelled")),
    BREACHED(T.n("Home overrun")),
    STALEMATE(T.n("Withdrew at dawn")),
    TURNED_BACK(T.n("Turned back")),
    RECALLED(T.n("Called off")),
    ABORTED(T.n("Aborted"));
    final String label;

    Outcome(String label) {
      this.label = label;
    }

    static Outcome of(int i) {
      return values()[Math.floorMod(i, values().length)];
    }
  }

  /** Why a raid is not planned. */
  enum Gate {
    OK,
    DISABLED,
    CREATIVE,
    PEACEFUL,
    LEVEL,
    RUNG,
    FRESH,
    TRUCE,
    ACTIVE,
    CAP,
    COOLDOWN,
    BUSY,
    NO_ORIGIN,
    PUPPET
  }

  // ------------------------------------------------------------------ data

  /** A named lieutenant of a faction. The roster keeps the ones who survive a raid so that a later system can promote or avenge them. */
  static final class Champion {
    String name;
    int faction, trait, rank = 1, kills;
    boolean alive = true;
    /**
     * The Nemesis this lieutenant is (null for one invented outside the roster), and the traits of it that RaidForces.champion
     * plays: a mask over the first three traits of its pact (bits 0 to 2). The roster of Nemeses is the source of truth; this
     * object is the raid's view of one of them and is still what old calls build.
     */
    UUID nemesis;
    int mask;

    Champion(String name, int faction, int trait, int rank, int kills, boolean alive) {
      this.name = name;
      this.faction = faction;
      this.trait = trait;
      this.mask = 1 << Math.clamp(trait, 0, 2);
      this.rank = Math.clamp(rank, 1, 5);
      this.kills = kills;
      this.alive = alive;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("n", name);
      t.putInt("f", faction);
      t.putInt("t", trait);
      t.putInt("r", rank);
      t.putInt("k", kills);
      t.putBoolean("a", alive);
      if (nemesis != null) t.putString("nm", nemesis.toString());
      t.putInt("tm", mask);
      return t;
    }

    static Champion load(CompoundTag t) {
      var c = new Champion(t.getStringOr("n", "?"), t.getIntOr("f", 0), t.getIntOr("t", 0), t.getIntOr("r", 1), t.getIntOr("k", 0), t.getBooleanOr("a", true));
      c.nemesis = NemesisData.uuid(t.getStringOr("nm", ""));
      c.mask = t.getIntOr("tm", c.mask) & 7;
      return c;
    }

    Champion copy() {
      var c = new Champion(name, faction, trait, rank, kills, alive);
      c.nemesis = nemesis;
      c.mask = mask;
      return c;
    }

    /** The raid's view of a Nemesis: its name, rank and kills, and the champion traits (the first three of its pact) it carries. */
    static Champion of(NemesisData.Rec n) {
      var c = new Champion(n.name, n.faction, Math.max(0, NemesisTraits.coded(n.traits)), n.rank, n.kills, true);
      c.nemesis = n.id;
      c.mask = n.traits & 7;
      return c;
    }
  }

  static final class Raid {
    UUID id = UUID.randomUUID();
    int faction;
    UUID player;
    String name = "";
    Phase phase = Phase.SCOUTS;
    Outcome outcome = Outcome.NONE;
    long created;
    /** Ends of the scouting, the warning, the march (the arrival) and the assault (its deadline). */
    final long[] t = new long[4];
    int dim, tx, ty, tz;
    boolean hearth;
    UUID origin;
    int odim, ox, oy, oz;
    int strength, seed, rung;
    int intel;
    Defences known = new Defences();
    int scoutsSent, scoutsDown, scoutsTaken;
    boolean delayed, guestsMade;
    int stage, adapt;
    long marchStart;
    double progress;
    boolean column;
    int px, py, pz;
    int[] route = new int[0];
    int wave, waveState, waveSent;
    long waveAt;
    final int[] alive = new int[RaidForces.R], sent = new int[RaidForces.R], killed = new int[RaidForces.R];
    int morale = 100;
    boolean rout;
    long routAt;
    int breach, edits, burned, loot, captives, held;
    boolean claimed, abstractEnd, bannerSet;
    final List<UUID> units = new ArrayList<>(), guests = new ArrayList<>();
    final List<Long> nets = new ArrayList<>(), snares = new ArrayList<>();
    long banner = Long.MIN_VALUE;
    Champion commander, champion;

    BlockPos target() {
      return new BlockPos(tx, ty, tz);
    }

    boolean live() {
      return phase != Phase.DONE;
    }

    long deadline() {
      return t[3];
    }

    CompoundTag save() {
      var c = new CompoundTag();
      c.putString("id", id.toString());
      c.putInt("f", faction);
      c.putString("p", player.toString());
      c.putString("name", name);
      c.putInt("ph", phase.ordinal());
      c.putInt("out", outcome.ordinal());
      c.putLong("created", created);
      c.putLongArray("t", t);
      c.putIntArray("tg", new int[] {dim, tx, ty, tz, hearth ? 1 : 0, odim, ox, oy, oz, strength, seed, rung, intel, scoutsSent, scoutsDown, scoutsTaken, delayed ? 1 : 0, guestsMade ? 1 : 0, stage, adapt});
      if (origin != null) c.putString("o", origin.toString());
      c.put("known", known.save());
      c.putLong("ms", marchStart);
      c.putDouble("prog", progress);
      c.putInt("col", column ? 1 : 0);
      c.putIntArray("pp", new int[] {px, py, pz});
      c.putIntArray("route", route);
      c.putIntArray("w", new int[] {wave, waveState, waveSent, morale, rout ? 1 : 0, breach, edits, burned, loot, captives, claimed ? 1 : 0, abstractEnd ? 1 : 0, bannerSet ? 1 : 0, held});
      c.putLong("wa", waveAt);
      c.putLong("ra", routAt);
      c.putIntArray("alive", alive);
      c.putIntArray("sent", sent);
      c.putIntArray("killed", killed);
      var us = new ListTag();
      for (var u : units) us.add(StringTag.valueOf(u.toString()));
      c.put("units", us);
      var gs = new ListTag();
      for (var u : guests) gs.add(StringTag.valueOf(u.toString()));
      c.put("guests", gs);
      c.putLongArray("nets", nets.stream().mapToLong(Long::longValue).toArray());
      c.putLongArray("snares", snares.stream().mapToLong(Long::longValue).toArray());
      c.putLong("banner", banner);
      if (commander != null) c.put("cmd", commander.save());
      if (champion != null) c.put("chp", champion.save());
      return c;
    }

    static Raid load(CompoundTag c) {
      var r = new Raid();
      try {
        r.id = UUID.fromString(c.getStringOr("id", ""));
        r.player = UUID.fromString(c.getStringOr("p", ""));
      } catch (IllegalArgumentException e) {
        return null;
      }
      r.faction = Math.clamp(c.getIntOr("f", 0), 0, WorldBrain.F - 1);
      r.name = c.getStringOr("name", "");
      r.phase = Phase.values()[Math.clamp(c.getIntOr("ph", 0), 0, Phase.values().length - 1)];
      r.outcome = Outcome.of(c.getIntOr("out", 0));
      r.created = c.getLongOr("created", 0);
      var t = c.getLongArray("t").orElse(new long[4]);
      for (int i = 0; i < 4 && i < t.length; i++) r.t[i] = t[i];
      var g = c.getIntArray("tg").orElse(new int[20]);
      if (g.length < 20) return null;
      r.dim = g[0];
      r.tx = g[1];
      r.ty = g[2];
      r.tz = g[3];
      r.hearth = g[4] == 1;
      r.odim = g[5];
      r.ox = g[6];
      r.oy = g[7];
      r.oz = g[8];
      r.strength = g[9];
      r.seed = g[10];
      r.rung = g[11];
      r.intel = g[12];
      r.scoutsSent = g[13];
      r.scoutsDown = g[14];
      r.scoutsTaken = g[15];
      r.delayed = g[16] == 1;
      r.guestsMade = g[17] == 1;
      r.stage = g[18];
      r.adapt = g[19];
      c.getString("o").ifPresent(s -> {
        try {
          r.origin = UUID.fromString(s);
        } catch (IllegalArgumentException ignored) {
        }
      });
      r.known = Defences.load(c.getCompoundOrEmpty("known"));
      r.marchStart = c.getLongOr("ms", 0);
      r.progress = c.getDoubleOr("prog", 0);
      r.column = c.getIntOr("col", 0) == 1;
      var pp = c.getIntArray("pp").orElse(new int[3]);
      if (pp.length >= 3) {
        r.px = pp[0];
        r.py = pp[1];
        r.pz = pp[2];
      }
      r.route = c.getIntArray("route").orElse(new int[0]);
      if (r.route.length > 2 * WAYPOINTS) r.route = new int[0];
      var w = c.getIntArray("w").orElse(new int[14]);
      if (w.length >= 14) {
        r.wave = w[0];
        r.waveState = w[1];
        r.waveSent = w[2];
        r.morale = w[3];
        r.rout = w[4] == 1;
        r.breach = w[5];
        r.edits = w[6];
        r.burned = w[7];
        r.loot = w[8];
        r.captives = w[9];
        r.claimed = w[10] == 1;
        r.abstractEnd = w[11] == 1;
        r.bannerSet = w[12] == 1;
        r.held = w[13];
      }
      r.waveAt = c.getLongOr("wa", 0);
      r.routAt = c.getLongOr("ra", 0);
      copy(c.getIntArray("alive").orElse(new int[0]), r.alive);
      copy(c.getIntArray("sent").orElse(new int[0]), r.sent);
      copy(c.getIntArray("killed").orElse(new int[0]), r.killed);
      for (var tag : c.getListOrEmpty("units")) tag.asString().ifPresent(s -> uuid(s, r.units));
      for (var tag : c.getListOrEmpty("guests")) tag.asString().ifPresent(s -> uuid(s, r.guests));
      for (long n : c.getLongArray("nets").orElse(new long[0])) r.nets.add(n);
      for (long n : c.getLongArray("snares").orElse(new long[0])) r.snares.add(n);
      r.banner = c.getLongOr("banner", Long.MIN_VALUE);
      c.getCompound("cmd").ifPresent(x -> r.commander = Champion.load(x));
      c.getCompound("chp").ifPresent(x -> r.champion = Champion.load(x));
      return r;
    }

    private static void copy(int[] from, int[] to) {
      System.arraycopy(from, 0, to, 0, Math.min(from.length, to.length));
    }

    private static void uuid(String s, List<UUID> out) {
      try {
        out.add(UUID.fromString(s));
      } catch (IllegalArgumentException ignored) {
      }
    }
  }

  /** The place a player calls home: where they respawn, else the last altar they used. rating is how hard the scan found it. */
  static final class Hearth {
    final UUID player;
    int dim, x, y, z, kind;
    long at;
    int rating;
    Defences scan = new Defences();

    Hearth(UUID player, int dim, int x, int y, int z, int kind, long at) {
      this.player = player;
      this.dim = dim;
      this.x = x;
      this.y = y;
      this.z = z;
      this.kind = kind;
      this.at = at;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("p", player.toString());
      t.putIntArray("v", new int[] {dim, x, y, z, kind, rating});
      t.putLong("at", at);
      t.put("scan", scan.save());
      return t;
    }

    static Hearth load(CompoundTag t) {
      try {
        var v = t.getIntArray("v").orElse(new int[6]);
        if (v.length < 6) return null;
        var h = new Hearth(UUID.fromString(t.getStringOr("p", "")), v[0], v[1], v[2], v[3], v[4], t.getLongOr("at", 0));
        h.rating = v[5];
        h.scan = Defences.load(t.getCompoundOrEmpty("scan"));
        return h;
      } catch (IllegalArgumentException e) {
        return null;
      }
    }
  }

  /** What a finished raid left in the record. Kept for the player (delivered at login if they were away) and for the debug command. */
  record Report(
      long time, int faction, UUID player, String name, int outcome, int waves, int sent, int lost, int captives, int loot, int burned, boolean claimed, boolean abstractEnd, String champion,
      boolean championFell, int adapt, int scoutsDown, int scoutsTaken, int strength) {
    CompoundTag save() {
      var t = new CompoundTag();
      t.putLong("t", time);
      t.putString("p", player.toString());
      t.putString("name", name);
      t.putString("ch", champion);
      t.putIntArray("v", new int[] {faction, outcome, waves, sent, lost, captives, loot, burned, claimed ? 1 : 0, abstractEnd ? 1 : 0, championFell ? 1 : 0, adapt, scoutsDown, scoutsTaken, strength});
      return t;
    }

    static Report load(CompoundTag t) {
      try {
        var v = t.getIntArray("v").orElse(new int[15]);
        if (v.length < 15) return null;
        return new Report(t.getLongOr("t", 0), v[0], UUID.fromString(t.getStringOr("p", "")), t.getStringOr("name", ""), v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8] == 1, v[9] == 1, t.getStringOr("ch", ""), v[10] == 1, v[11], v[12], v[13], v[14]);
      } catch (IllegalArgumentException e) {
        return null;
      }
    }
  }

  /** A person the raiders carried off from a lost home, held at the staging settlement until somebody frees them. */
  record Captive(UUID player, int faction, int dim, int x, int y, int z, String name, long since) {
    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("p", player.toString());
      t.putString("name", name);
      t.putIntArray("v", new int[] {faction, dim, x, y, z});
      t.putLong("t", since);
      return t;
    }

    static Captive load(CompoundTag t) {
      try {
        var v = t.getIntArray("v").orElse(new int[5]);
        if (v.length < 5) return null;
        return new Captive(UUID.fromString(t.getStringOr("p", "")), v[0], v[1], v[2], v[3], v[4], t.getStringOr("name", ""), t.getLongOr("t", 0));
      } catch (IllegalArgumentException e) {
        return null;
      }
    }
  }

  // ------------------------------------------------------------------ the book

  final List<Raid> raids = new ArrayList<>();
  final ArrayDeque<Report> history = new ArrayDeque<>();
  final Map<UUID, Hearth> hearths = new HashMap<>();
  /** Per player: [0] when any raid may come again, [1 + faction] when that faction's may. */
  final Map<UUID, long[]> cool = new HashMap<>();
  /** Per player: when each faction's banner warning was last given. */
  final Map<UUID, long[]> warned = new HashMap<>();
  final Map<UUID, ArrayDeque<Report>> pending = new HashMap<>();
  final List<Champion> roster = new ArrayList<>();
  final List<Captive> captives = new ArrayList<>();
  final Peace.Data peace = new Peace.Data();
  long planned, resolved;

  static final Codec<Raids> CODEC = CompoundTag.CODEC.xmap(Raids::fromTag, Raids::toTag);
  static final SavedDataType<Raids> TYPE = new SavedDataType<>(Identifier.fromNamespaceAndPath("noctis", "raids"), () -> new Raids(), CODEC);

  static Raids book(MinecraftServer s) {
    return s.getDataStorage().computeIfAbsent(TYPE);
  }

  static Raids book(ServerLevel l) {
    return book(l.getServer());
  }

  /** Forgets everything: raids (their bodies stay until they find out they belong to nothing), hearths, cooldowns, roster and peace. */
  void reset() {
    raids.clear();
    history.clear();
    hearths.clear();
    cool.clear();
    warned.clear();
    pending.clear();
    roster.clear();
    captives.clear();
    peace.clear();
    planned = resolved = 0;
    setDirty();
  }

  private static CompoundTag toTag(Raids b) {
    var t = new CompoundTag();
    t.putInt("version", 1);
    var rs = new ListTag();
    for (var r : b.raids) rs.add(r.save());
    t.put("raids", rs);
    var hs = new ListTag();
    for (var r : b.history) hs.add(r.save());
    t.put("history", hs);
    var hr = new ListTag();
    for (var h : b.hearths.values()) hr.add(h.save());
    t.put("hearths", hr);
    var cl = new ListTag();
    for (var e : b.cool.entrySet()) {
      var c = new CompoundTag();
      c.putString("p", e.getKey().toString());
      c.putLongArray("v", e.getValue());
      cl.add(c);
    }
    t.put("cool", cl);
    var wl = new ListTag();
    for (var e : b.warned.entrySet()) {
      var c = new CompoundTag();
      c.putString("p", e.getKey().toString());
      c.putLongArray("v", e.getValue());
      wl.add(c);
    }
    t.put("warned", wl);
    var pl = new ListTag();
    for (var e : b.pending.entrySet())
      for (var r : e.getValue()) pl.add(r.save());
    t.put("pending", pl);
    var ro = new ListTag();
    for (var c : b.roster) ro.add(c.save());
    t.put("roster", ro);
    var cp = new ListTag();
    for (var c : b.captives) cp.add(c.save());
    t.put("captives", cp);
    t.put("peace", b.peace.save());
    t.putLong("planned", b.planned);
    t.putLong("resolved", b.resolved);
    return t;
  }

  private static Raids fromTag(CompoundTag t) {
    var b = new Raids();
    if (t.getIntOr("version", 0) != 1) return b;
    for (var x : t.getListOrEmpty("raids")) if (x instanceof CompoundTag c && b.raids.size() < MAX_RAIDS) {
      var r = Raid.load(c);
      if (r != null) b.raids.add(r);
    }
    for (var x : t.getListOrEmpty("history")) if (x instanceof CompoundTag c && b.history.size() < MAX_HISTORY) {
      var r = Report.load(c);
      if (r != null) b.history.addLast(r);
    }
    for (var x : t.getListOrEmpty("hearths")) if (x instanceof CompoundTag c && b.hearths.size() < MAX_HEARTHS) {
      var h = Hearth.load(c);
      if (h != null) b.hearths.put(h.player, h);
    }
    for (var x : t.getListOrEmpty("cool")) if (x instanceof CompoundTag c) uuidTo(c, b.cool);
    for (var x : t.getListOrEmpty("warned")) if (x instanceof CompoundTag c) uuidTo(c, b.warned);
    for (var x : t.getListOrEmpty("pending")) if (x instanceof CompoundTag c) {
      var r = Report.load(c);
      if (r != null) b.pending.computeIfAbsent(r.player(), k -> new ArrayDeque<>()).addLast(r);
    }
    for (var x : t.getListOrEmpty("roster")) if (x instanceof CompoundTag c && b.roster.size() < MAX_ROSTER) b.roster.add(Champion.load(c));
    for (var x : t.getListOrEmpty("captives")) if (x instanceof CompoundTag c && b.captives.size() < MAX_CAPTIVES) {
      var k = Captive.load(c);
      if (k != null) b.captives.add(k);
    }
    b.peace.load(t.getCompoundOrEmpty("peace"));
    b.planned = t.getLongOr("planned", 0);
    b.resolved = t.getLongOr("resolved", 0);
    return b;
  }

  private static void uuidTo(CompoundTag c, Map<UUID, long[]> out) {
    try {
      var v = c.getLongArray("v").orElse(new long[0]);
      long[] full = new long[WorldBrain.F + 1];
      System.arraycopy(v, 0, full, 0, Math.min(v.length, full.length));
      out.put(UUID.fromString(c.getStringOr("p", "")), full);
    } catch (IllegalArgumentException ignored) {
    }
  }

  // ------------------------------------------------------------------ queries

  /** Is a raid of a faction other than {@code notFaction} fighting at this player's home now? */
  boolean underAttack(UUID player, int notFaction) {
    for (var r : raids) if (r.live() && player.equals(r.player) && r.phase == Phase.WAVES && r.faction != notFaction) return true;
    return false;
  }

  /** A leader ran from the field: it is no longer counted, and the line feels it. */
  void unitFled(net.minecraft.world.entity.Mob m) {
    for (var r : raids) if (r.units.remove(m.getUUID())) {
      r.morale = Math.max(0, r.morale - 25);
      setDirty();
    }
  }

  Raid raidOf(UUID player) {
    for (var r : raids) if (r.live() && r.player.equals(player)) return r;
    return null;
  }

  Raid byId(UUID id) {
    for (var r : raids) if (r.id.equals(id)) return r;
    return null;
  }

  int active() {
    int n = 0;
    for (var r : raids) if (r.live()) n++;
    return n;
  }

  long[] coolOf(UUID p) {
    return cool.computeIfAbsent(p, k -> new long[WorldBrain.F + 1]);
  }

  static ServerLevel levelOf(MinecraftServer s, WorldBrain b, int dim) {
    if (dim < 0 || dim >= b.dims.size()) return null;
    return s.getLevel(ResourceKey.create(Registries.DIMENSION, b.dims.get(dim)));
  }

  /** A player is within range of the target of a raid in its level (so its ground is loaded and somebody will see the fight). */
  static boolean near(ServerLevel l, Raid r, double range, double x, double z) {
    for (var p : l.players()) {
      if (p.isSpectator()) continue;
      double dx = p.getX() - x, dz = p.getZ() - z;
      if (dx * dx + dz * dz <= range * range) return true;
    }
    return false;
  }

  // ------------------------------------------------------------------ names of the champions

  /** Names for the commanders and champions, by bloc. Nemesis-ready: a later system can promote a survivor from the roster. */
  static final String[][] NAMES = {
    {"Valerian Dusk", "Isolde Vane", "Cassian Morrow", "Seraphine Ash", "Lucan Thorne", "Morwen Veil", "Aurelio Crane", "Ysolde Black"},
    {"Greyfang", "Skaldra Ironpelt", "Hrolf Bonecleaver", "Veyra Nightmane", "Fenrir the Scarred", "Ulfgar Redmaw", "Sigrun Hollowhowl", "Bjarn Coldpaw"},
    {"Captain Aldous Crane", "Inquisitor Maren Voss", "Marshal Edric Thorn", "Sister Beatrix", "Warden Tomas Reld", "Brother Ignatius", "Commander Helena Dusk", "Zealot Corvin Hale"}
  };
  /** Traits by bloc: what the champion does (see RaidForces.champion). */
  static final String[][] TRAITS = {
    {T.n("Blood-drinker"), T.n("Shadow-stepper"), T.n("Mist-born")},
    {T.n("Berserker"), T.n("Pack-caller"), T.n("Iron-pelt")},
    {T.n("Zealot"), T.n("Silver-sworn"), T.n("Unyielding")}
  };

  /** A champion for a raid: the survivor of an earlier raid of this faction when there is one, else a new name from the pact's list. */
  Champion champion(int faction, int seed, int salt, boolean reuse) {
    if (reuse)
      for (var c : roster)
        if (c.faction == faction && c.alive && !inUse(c.name)) {
          // an invented lieutenant is never tied to the Nemesis roster, whatever the old roster remembers
          var copy = c.copy();
          copy.nemesis = null;
          return copy;
        }
    int bloc = WorldBrain.bloc(faction);
    var list = NAMES[bloc];
    for (int i = 0; i < list.length; i++) {
      var name = list[Math.floorMod(seed + faction * 7 + salt * 3 + i, list.length)];
      if (!inUse(name)) return new Champion(name, faction, Math.floorMod(seed >> 3, 3), 1, 0, true);
    }
    return new Champion(list[0], faction, 0, 1, 0, true);
  }

  /**
   * The commander and the champion of a raid come from the roster of Nemeses (docs/NEMESIS.md): living, free, of the rank the strength
   * of the raid asks for (commander 2 to 4, champion one higher), else the nearest; a fresh grunt who earns a name enters the roster
   * only when no one is free. False when the system is off or the faction's book is full: the old invented lieutenants are used then.
   */
  private boolean leaders(MinecraftServer s, Raid r, long now) {
    if (!Nemesis.enabled()) return false;
    var d = Nemesis.data(s);
    long t = Nemesis.clock(d, now);
    var busy = new java.util.HashSet<UUID>();
    for (var o : raids) {
      if (!o.live()) continue;
      if (o.commander != null && o.commander.nemesis != null) busy.add(o.commander.nemesis);
      if (o.champion != null && o.champion.nemesis != null) busy.add(o.champion.nemesis);
    }
    int base = Math.clamp(2 + r.strength / 34, 2, 4);
    var c = Nemesis.leader(d, r.faction, base, t, n -> busy.contains(n.id));
    if (c == null) return false;
    busy.add(c.id);
    var h = Nemesis.leader(d, r.faction, base + 1, t, n -> busy.contains(n.id));
    if (h == null) return false;
    r.commander = Champion.of(c);
    r.champion = Champion.of(h);
    return true;
  }

  private boolean inUse(String name) {
    for (var r : raids) if (r.live() && (r.commander != null && r.commander.name.equals(name) || r.champion != null && r.champion.name.equals(name))) return true;
    return false;
  }

  // ------------------------------------------------------------------ hearths

  /**
   * The home of a player: where they respawn (a bed, a coffin, an anchor), else the last Pact Altar they used. Refreshed
   * from the player's own data whenever they are online, so a moved bed moves the target.
   */
  Hearth refreshHearth(WorldBrain b, ServerPlayer p, long now) {
    var cfg = p.getRespawnConfig();
    var have = hearths.get(p.getUUID());
    if (cfg != null) {
      var data = cfg.respawnData();
      int dim = b.dim(data.dimension().identifier());
      var pos = data.pos();
      if (have == null || have.kind != 0 || have.dim != dim || have.x != pos.getX() || have.y != pos.getY() || have.z != pos.getZ()) {
        var h = new Hearth(p.getUUID(), dim, pos.getX(), pos.getY(), pos.getZ(), 0, now);
        if (have != null) {
          h.rating = have.rating;
          h.scan = have.scan;
        }
        if (hearths.size() < MAX_HEARTHS || hearths.containsKey(p.getUUID())) hearths.put(p.getUUID(), h);
        setDirty();
        return h;
      }
    }
    return have;
  }

  /** The player used a Pact Altar: when they have no respawn point, that is where their home is. */
  void altar(WorldBrain b, ServerPlayer p, BlockPos pos, long now) {
    var have = hearths.get(p.getUUID());
    if (have != null && have.kind == 0) return;
    int dim = b.dim(p.level().dimension().identifier());
    if (have == null && hearths.size() >= MAX_HEARTHS) return;
    var h = new Hearth(p.getUUID(), dim, pos.getX(), pos.getY(), pos.getZ(), 1, now);
    if (have != null) {
      h.rating = have.rating;
      h.scan = have.scan;
    }
    hearths.put(p.getUUID(), h);
    setDirty();
  }

  /** Looks at the ground around a hearth (loaded chunks only) and rates it. */
  void rescan(ServerLevel l, Hearth h, int level) {
    var d = RaidForces.scan(l, new BlockPos(h.x, h.y, h.z));
    if (d.empty()) return;
    h.scan = d;
    h.rating = d.rating(level);
    setDirty();
  }

  // ------------------------------------------------------------------ gating and planning

  static WorldBrain.Settlement origin(WorldBrain b, int f, int dim, int x, int z) {
    WorldBrain.Settlement best = null;
    double bd = (double) Config.raidRange() * Config.raidRange();
    for (var s : b.settlements.values()) {
      if (s.faction != f || s.dim != dim || s.state == WorldBrain.SState.FALLEN.ordinal()) continue;
      double dx = s.x - x, dz = s.z - z, d = dx * dx + dz * dz;
      if (d <= bd) {
        bd = d;
        best = s;
      }
    }
    return best;
  }

  /**
   * May this faction plan a raid on this player right now? The order of the checks is the order of the reasons a player
   * can read: the switch, the mode, the Blood Level (raids only come for players of level 18 and up), the rung (Reprisals),
   * a minute of play, a truce, a raid already under way, the world cap, the cooldowns, a bigger war, and a settlement in range.
   */
  Gate gate(MinecraftServer s, WorldBrain b, ServerPlayer p, int f, long now, boolean force) {
    if (!enabled()) return Gate.DISABLED;
    if (p.isCreative() || p.isSpectator()) return Gate.CREATIVE;
    if (p.level().getDifficulty() == Difficulty.PEACEFUL) return Gate.PEACEFUL;
    if (!force) {
      if (Web.level(p) < Config.raidLevel()) return Gate.LEVEL;
      if (b.rung(p.getUUID(), f) < MIN_RUNG) return Gate.RUNG;
      if (p.tickCount < 1200) return Gate.FRESH;
      if (peace.truce(p.getUUID(), f, now) != null) return Gate.TRUCE;
      if (Mole.puppet(Nemesis.data(s), p.getUUID(), f)) return Gate.PUPPET;
    }
    if (raidOf(p.getUUID()) != null) return Gate.ACTIVE;
    if (active() >= MAX_RAIDS) return Gate.CAP;
    if (!force) {
      var c = coolOf(p.getUUID());
      if (now < c[0] || now < c[1 + f]) return Gate.COOLDOWN;
    }
    int dim = b.dim(p.level().dimension().identifier());
    var h = refreshHearth(b, p, now);
    int tdim = h != null ? h.dim : dim;
    int tx = h != null ? h.x : p.getBlockX(), tz = h != null ? h.z : p.getBlockZ();
    var o = origin(b, f, tdim, tx, tz);
    if (!force && o != null && busyNear(b, f, o)) return Gate.BUSY;
    if (o == null && !force) return Gate.NO_ORIGIN;
    return Gate.OK;
  }

  /** Faction f is in a war with someone clearly bigger that has a settlement near its staging point: it has no men to spare. */
  static boolean busyNear(WorldBrain b, int f, WorldBrain.Settlement s) {
    for (int g = 0; g < WorldBrain.F; g++) {
      if (g == f || b.relation(f, g) > -60 || b.factions[g].strength * 2 < b.factions[f].strength * 3) continue;
      for (var o : b.settlements.values()) {
        if (o.faction != g || o.dim != s.dim) continue;
        double dx = o.x - s.x, dz = o.z - s.z;
        if (dx * dx + dz * dz <= 400.0 * 400.0) return true;
      }
    }
    return false;
  }

  /** The next tick at or after t when the clock of day reads the start of a bloc's attack window. */
  static long nextWindow(long t, int bloc) {
    long cand = Math.floorDiv(t, DAY) * DAY + WINDOW_AT[bloc];
    return cand < t ? cand + DAY : cand;
  }

  static final int WAYPOINTS = 24;

  /** A planned road: straight legs of about forty blocks with a seeded sideways wobble, from the staging point to the target. Packed as x, z pairs. */
  static int[] route(int ox, int oz, int tx, int tz, int seed) {
    double dx = tx - ox, dz = tz - oz, len = Math.sqrt(dx * dx + dz * dz);
    int legs = (int) Math.clamp(Math.round(len / 40), 1, WAYPOINTS - 1);
    int[] out = new int[(legs + 1) * 2];
    out[0] = ox;
    out[1] = oz;
    for (int i = 1; i < legs; i++) {
      double f = i / (double) legs, wob = Math.sin(i * 1.7 + seed) * Math.min(14, len / 12);
      out[i * 2] = (int) Math.round(ox + dx * f - dz / Math.max(1, len) * wob);
      out[i * 2 + 1] = (int) Math.round(oz + dz * f + dx / Math.max(1, len) * wob);
    }
    out[legs * 2] = tx;
    out[legs * 2 + 1] = tz;
    return out;
  }

  /** The point at a fraction (0 to 1) of the way along a route, as {x, z}. */
  static int[] routeAt(int[] route, double progress) {
    int n = route.length / 2;
    if (n == 0) return new int[] {0, 0};
    if (n == 1) return new int[] {route[0], route[1]};
    double total = 0;
    double[] seg = new double[n - 1];
    for (int i = 0; i < n - 1; i++) {
      double dx = route[i * 2 + 2] - route[i * 2], dz = route[i * 2 + 3] - route[i * 2 + 1];
      seg[i] = Math.sqrt(dx * dx + dz * dz);
      total += seg[i];
    }
    double at = Math.clamp(progress, 0, 1) * total;
    for (int i = 0; i < n - 1; i++) {
      if (at <= seg[i] || i == n - 2) {
        double f = seg[i] == 0 ? 1 : Math.min(1, at / seg[i]);
        return new int[] {(int) Math.round(route[i * 2] + (route[i * 2 + 2] - route[i * 2]) * f), (int) Math.round(route[i * 2 + 1] + (route[i * 2 + 3] - route[i * 2 + 1]) * f)};
      }
      at -= seg[i];
    }
    return new int[] {route[(n - 1) * 2], route[(n - 1) * 2 + 1]};
  }

  /** How strong the raid is, 10 to 100: the grudge above the rung, the Blood Level above the gate, the size of the staging town, the moon for the packs. */
  static int strengthOf(int grudge, int level, int tier, int bloc, long assault) {
    int v = 20 + (grudge - 70) * 3 / 2 + (level - 18) * 6 / 5 + tier * 2;
    if (bloc == 1) {
      long phase = Math.floorMod(assault / DAY, 8L);
      if (phase == 0) v += 10;
      else if (phase == 4) v -= 10;
    }
    return Math.clamp(v, 10, 100);
  }

  /** Plans a raid of faction f on a player. Returns null when the gate says no (unless forced). */
  Raid plan(MinecraftServer s, WorldBrain b, ServerPlayer p, int f, long now, boolean force) {
    if (gate(s, b, p, f, now, force) != Gate.OK) return null;
    var h = refreshHearth(b, p, now);
    int bloc = WorldBrain.bloc(f);
    var r = new Raid();
    r.faction = f;
    r.player = p.getUUID();
    r.name = p.getPlainTextName();
    r.created = now;
    r.seed = (int) ((r.id.getLeastSignificantBits() ^ (now * 31) ^ f) & 0x7fffffff);
    int dim = b.dim(p.level().dimension().identifier());
    r.hearth = h != null;
    r.dim = h != null ? h.dim : dim;
    r.tx = h != null ? h.x : p.getBlockX();
    r.ty = h != null ? h.y : p.getBlockY();
    r.tz = h != null ? h.z : p.getBlockZ();
    var o = origin(b, f, r.dim, r.tx, r.tz);
    if (o != null) {
      r.origin = o.id;
      r.odim = o.dim;
      r.ox = o.x;
      r.oy = o.y;
      r.oz = o.z;
    } else {
      // forced with no settlement in range: an outpost three hundred blocks away in the direction of the nearest of the faction, else east
      r.odim = r.dim;
      r.ox = r.tx + 300;
      r.oy = r.ty;
      r.oz = r.tz;
    }
    int grudge = b.grudge(p.getUUID(), f);
    r.rung = WorldBrain.rungOf(grudge);
    double dist = Math.sqrt((double) (r.ox - r.tx) * (r.ox - r.tx) + (double) (r.oz - r.tz) * (r.oz - r.tz));
    long scouts = 9000 + (r.seed & 3) * 1500L;
    long warn = r.rung >= 7 ? DAY : r.rung == 6 ? 2 * DAY : 3 * DAY;
    long march = (long) Math.clamp(dist * 8, 2400, 9600);
    long assault = nextWindow(now + scouts + warn + march, bloc);
    r.t[0] = now + scouts;
    r.t[2] = assault;
    r.t[1] = assault - march;
    r.t[3] = assault + WINDOW_LEN[bloc];
    r.strength = strengthOf(grudge, Web.level(p), o == null ? 2 : o.tier, bloc, assault);
    r.route = route(r.ox, r.oz, r.tx, r.tz, r.seed);
    if (!leaders(s, r, now)) {
      r.commander = champion(f, r.seed, 0, false);
      r.champion = champion(f, r.seed, 1, true);
      if (r.commander.name.equals(r.champion.name)) r.champion = champion(f, r.seed + 1, 2, false);
    }
    r.px = r.ox;
    r.py = r.oy;
    r.pz = r.oz;
    raids.add(r);
    planned++;
    b.log(now, WorldBrain.Kind.RAID, f, 0, r.dim, r.tx, r.tz, 0, r.name);
    setDirty();
    var level = levelOf(s, b, r.dim);
    if (level != null && h != null && h.scan.empty()) rescan(level, h, Web.level(p));
    return r;
  }

  // ------------------------------------------------------------------ the cycle

  /** Measured cost of the raid tick since the server started: nanoseconds, ticks seen, the longest single tick. */
  static long statNanos, statTicks, statMax;

  static void resetStats() {
    statNanos = statTicks = statMax = 0;
  }

  /** The brain calls this on every tick (cheap unless a raid is live or the planner is due). */
  static void step(MinecraftServer s, WorldBrain b, long now) {
    var book = book(s);
    if (!enabled()) {
      if (book.active() > 0) {
        for (var r : new ArrayList<>(book.raids)) if (r.live()) book.resolve(s, b, r, Outcome.ABORTED, now, false);
        book.raids.removeIf(r -> !r.live());
      }
      // the way out of a grudge does not depend on the raid switch: truces, atonements and duels keep their clock and emissaries still come
      Peace.step(s, b, book, now);
      return;
    }
    long t0 = System.nanoTime();
    statTicks++;
    if (now % PLAN == AT) book.planCycle(s, b, now);
    for (var r : new ArrayList<>(book.raids)) {
      if (r.live()) book.tickRaid(s, b, r, now);
    }
    book.raids.removeIf(r -> !r.live());
    Peace.step(s, b, book, now);
    long dt = System.nanoTime() - t0;
    statNanos += dt;
    if (dt > statMax) statMax = dt;
  }

  /** Every 200 ticks: keep the hearths up to date, warn the young, plan the raids that are due. */
  void planCycle(MinecraftServer s, WorldBrain b, long now) {
    for (var p : s.getPlayerList().getPlayers()) {
      var h = refreshHearth(b, p, now);
      if (h != null && now % (PLAN * 5) == AT) {
        var l = levelOf(s, b, h.dim);
        if (l != null && p.level() == l && p.distanceToSqr(h.x, h.y, h.z) < 64 * 64) rescan(l, h, Web.level(p));
      }
      Integer best = null;
      int bg = -1;
      for (int f = 0; f < WorldBrain.F; f++) {
        int rung = b.rung(p.getUUID(), f);
        if (rung < MIN_RUNG) continue;
        var g = gate(s, b, p, f, now, false);
        if (g == Gate.LEVEL && Web.level(p) >= WARN_LEVEL) warnBanner(b, p, f, now);
        if (g == Gate.OK && b.grudge(p.getUUID(), f) > bg) {
          bg = b.grudge(p.getUUID(), f);
          best = f;
        }
      }
      if (best != null) {
        var r = plan(s, b, p, best, now, false);
        if (r != null) Noctis.say(p, T.tr("§8A faction has marked your hearth. The scouts will come first."));
      }
    }
  }

  /** A player of Blood Level 10 to 17 with a raid-rung grudge is told, once a day, that a faction has them in mind but will not march yet. */
  void warnBanner(WorldBrain b, ServerPlayer p, int f, long now) {
    var w = warned.computeIfAbsent(p.getUUID(), k -> new long[WorldBrain.F + 1]);
    if (now < w[f]) return;
    w[f] = now + DAY;
    setDirty();
    var title = Denizens.FACTIONS[f].title();
    Noctis.say(
        p,
        switch (WorldBrain.bloc(f)) {
          case 0 -> T.tr("§7The council of %s speaks your name and laughs. You are not yet worth a march, but the banners are being sewn.", title);
          case 1 -> T.tr("§7The pack of %s has your scent and decides you are still too small a kill. They will not wait for ever.", title);
          default -> T.tr("§7The Order of %s keeps a file on you and a banner folded beside it. They march on those who have grown dangerous.", title);
        });
  }

  // ------------------------------------------------------------------ the raid tick

  /** One second of a raid. */
  void tickRaid(MinecraftServer s, WorldBrain b, Raid r, long now) {
    var level = levelOf(s, b, r.dim);
    var p = s.getPlayerList().getPlayer(r.player);
    if (level == null) {
      resolve(s, b, r, Outcome.ABORTED, now, true);
      return;
    }
    if (!r.hearth && p != null && p.level() == level) {
      r.tx = p.getBlockX();
      r.ty = p.getBlockY();
      r.tz = p.getBlockZ();
    }
    if (r.phase.ordinal() < Phase.WAVES.ordinal() && (b.rung(r.player, r.faction) < MIN_RUNG || peace.truce(r.player, r.faction, now) != null)) {
      resolve(s, b, r, Outcome.RECALLED, now, false);
      return;
    }
    switch (r.phase) {
      case SCOUTS -> tickScouts(s, b, level, r, p, now);
      case WARNING -> tickWarning(s, b, level, r, p, now);
      case MARCH -> tickMarch(s, b, level, r, p, now);
      case WAVES -> tickWaves(s, b, level, r, p, now);
      default -> {}
    }
    setDirty();
  }

  // ---- scouts

  void tickScouts(MinecraftServer s, WorldBrain b, ServerLevel l, Raid r, ServerPlayer p, long now) {
    if (r.scoutsSent == 0 && p != null && p.level() == l && near(l, r, 128, r.tx, r.tz) && now < r.t[0] - 1200) spawnScouts(l, r, p, now);
    if (r.scoutsSent > 0) RaidForces.think(l, r, now, p);
    if (now >= r.t[0]) enterWarning(s, b, l, r, p, now);
  }

  void spawnScouts(ServerLevel l, Raid r, ServerPlayer p, long now) {
    int n = 1 + (r.strength >= 40 ? 1 : 0) + (r.strength >= 70 ? 1 : 0);
    var c = r.target();
    int made = 0;
    for (int i = 0; i < n; i++) {
      var pos = RaidForces.spot(l, c, RaidForces.approach(r) + (i - 1) * .9, RaidForces.RING + 8, r.seed + i * 5);
      if (pos == null) continue;
      var m = RaidForces.spawn(l, r.faction, Role.SCOUT, pos, r.id, 0, null);
      if (m == null) continue;
      r.units.add(m.getUUID());
      r.sent[Role.SCOUT.ordinal()]++;
      made++;
    }
    r.scoutsSent = made;
    if (made > 0 && p != null)
      Noctis.say(
          p,
          switch (WorldBrain.bloc(r.faction)) {
            case 0 -> T.tr("§7A shape in the dark watches your hearth, and is gone when you turn.");
            case 1 -> T.tr("§7Eyes shine at the edge of the firelight and vanish.");
            default -> T.tr("§7A figure with a spyglass watches your walls from the ridge.");
          });
  }

  /** A scout looked at the defences: the raid learns what is there. Called by the scout itself (RaidForces). */
  static void note(ServerLevel l, Raid r, BlockPos c) {
    var d = RaidForces.scan(l, c);
    if (d.empty()) return;
    r.known = d;
    r.intel = Math.min(100, r.intel + 34);
    var book = book(l);
    var h = book.hearths.get(r.player);
    if (h != null) {
      h.scan = d;
      h.rating = d.rating(0);
    }
    book.setDirty();
  }

  /** The scouting ends: scouts that lived go home with what they saw; if none was ever sent the raid works from what the brain knew of the home. */
  void enterWarning(MinecraftServer s, WorldBrain b, ServerLevel l, Raid r, ServerPlayer p, long now) {
    if (r.scoutsSent > 0) RaidForces.discardAll(l, r, true);
    else {
      var h = hearths.get(r.player);
      if (h != null && !h.scan.empty()) {
        r.known = h.scan;
        r.intel = 50;
      }
    }
    if (r.intel < 34) r.known = new Defences();
    r.phase = Phase.WARNING;
    r.stage = 0;
    announce(l, r, p, 0, now);
    placeBanner(l, r);
  }

  /** The scouts are disturbed: killed (a day's delay, a weaker raid and less they know) or captured (two days, and they know nothing). */
  void scoutDown(MinecraftServer s, WorldBrain b, Raid r, boolean captured, long now) {
    if (captured) {
      r.scoutsTaken++;
      r.intel = 0;
      r.known = new Defences();
      r.strength = Math.max(10, r.strength - 8);
      delay(r, 30000, now);
    } else {
      r.scoutsDown++;
      r.intel = Math.max(0, r.intel - 34);
      if (r.intel < 34) r.known = new Defences();
      r.strength = Math.max(10, r.strength - 4);
      delay(r, 6000, now);
    }
    spies(s, r, captured, now);
    setDirty();
  }

  /** A spymaster's plan is only as good as its spies. */
  void spies(MinecraftServer s, Raid r, boolean captured, long now) {
    if (s == null || !NemesisQuirks.leads(s, r, 0, 5)) return;
    r.strength = Math.max(10, r.strength - (captured ? 30 : 10));
    if (captured) {
      delay(r, 48000, now);
      NemesisQuirks.spyCaught(s, r);
    }
  }

  /** Pushes the raid back: the assault moves to the next time its pact attacks after the delay. Only the phases still to come move. */
  void delay(Raid r, long ticks, long now) {
    int bloc = WorldBrain.bloc(r.faction);
    long march = r.t[2] - r.t[1];
    long moved = nextWindow(r.t[2] + ticks, bloc) - r.t[2];
    r.delayed = true;
    for (int i = Math.min(r.phase.ordinal(), 3); i < 4; i++) r.t[i] += moved;
    if (r.phase.ordinal() < Phase.MARCH.ordinal() && r.t[1] < r.t[0]) r.t[1] = r.t[0] + march;
  }

  // ---- warning

  void tickWarning(MinecraftServer s, WorldBrain b, ServerLevel l, Raid r, ServerPlayer p, long now) {
    long start = r.t[0], end = r.t[1];
    if (!r.bannerSet) placeBanner(l, r);
    int want = now >= end - 1200 ? 3 : now >= end - 6000 ? 2 : now >= start + (end - start) / 2 ? 1 : 0;
    while (r.stage < want) {
      r.stage++;
      announce(l, r, p, r.stage, now);
      if (r.stage == 1 && WorldBrain.bloc(r.faction) == 0 && !r.guestsMade) spawnGuests(l, r, p);
    }
    if (now >= end) enterMarch(s, b, l, r, p, now);
  }

  /** A warning, in the words, the sound and the colour of the pact. Stage 0 is the declaration, 1 the banner, 2 the last day, 3 the moment. */
  void announce(ServerLevel l, Raid r, ServerPlayer p, int stage, long now) {
    int bloc = WorldBrain.bloc(r.faction), v = Math.floorMod(r.seed + stage, 2);
    var title = Denizens.FACTIONS[r.faction].title();
    if (p != null) {
      Component msg =
          switch (bloc * 8 + stage * 2 + v) {
            case 0 -> T.tr("§4Word reaches you through a hundred whispers: %s has voted your death in council. The house will come for your hearth.", title);
            case 1 -> T.tr("§4Bats gather on your roof and scatter at once. %s has marked your hearth and the night will answer.", title);
            case 2 -> T.tr("§cA banner of %s hangs from a gibbet at the edge of your land. Bats circle it. They are coming.", title);
            case 3 -> T.tr("§cThe wells at your border run faintly red. A black banner of %s stands over them.", title);
            case 4 -> T.tr("§4Tonight, at dusk, %s comes. Fortify what you can, and do not trust a guest at your door.", title);
            case 5 -> T.tr("§4The sky bruises early. %s will come with the dark; mind who you let in.", title);
            case 6 -> T.tr("§4A great wing-beat rolls across the sky. %s is at your border.", title);
            case 7 -> T.tr("§4Every candle gutters at once. They are here.");
            case 8 -> T.tr("§4A howl answers from every ridge. %s has sworn a blood hunt against your hearth.", title);
            case 9 -> T.tr("§4Claw marks on your door and a bone tied in red cord: %s has chosen to run you down.", title);
            case 10 -> T.tr("§cA pole of bones and red cloth rises at the edge of your land: the standard of %s. The ground is scented.", title);
            case 11 -> T.tr("§cTracks circle your hearth in the night; a pelt banner of %s now marks the hill.", title);
            case 12 -> T.tr("§4%s hunts when the moon is high. Be ready by dusk.", title);
            case 13 -> T.tr("§4Hunger is rising in the pack of %s. They will come at the next nightfall.", title);
            case 14 -> T.tr("§4The whole pack howls as one. %s is at your border.", title);
            case 15 -> T.tr("§4The woods fall silent, then every wolf in them speaks. They are here.");
            case 16 -> T.tr("§4A writ is read in every square: %s declares your hearth a plague-house, to be purged by fire and steel.", title);
            case 17 -> T.tr("§4A bell tolls three times in the distance. %s has opened a crusade against your hearth.", title);
            case 18 -> T.tr("§cThe standard of %s is planted on the road to your hearth, and a notice is nailed beneath it.", title);
            case 19 -> T.tr("§cSurveyors in the livery of %s pace out your walls. A banner marks the road.", title);
            case 20 -> T.tr("§4%s marches at first light. Torches, steel and silver: they will not be turned by words.", title);
            case 21 -> T.tr("§4A war-horn sounds from far away. %s will assault your hearth at dawn.", title);
            case 22 -> T.tr("§4Drums and a horn: the column of %s is at your border.", title);
            default -> T.tr("§4A bell rings once, and the columns advance. They are here.");
          };
      Noctis.say(p, msg);
      p.sendOverlayMessage(T.tr("§c%s • warning %s of 4", title, stage + 1));
    }
    omen(l, r, p, stage);
  }

  /** The sound of the omen, far off toward the staging settlement: a heartbeat and wings, a howl, a bell and a horn. */
  void omen(ServerLevel l, Raid r, ServerPlayer p, int stage) {
    int bloc = WorldBrain.bloc(r.faction);
    double ax = RaidForces.approach(r);
    double x = (p != null ? p.getX() : r.tx) + Math.cos(ax) * 44, z = (p != null ? p.getZ() : r.tz) + Math.sin(ax) * 44, y = p != null ? p.getY() : r.ty;
    // The intensity is in the file: far warnings, the last day, then the arrival.
    String side = bloc == 0 ? "vampire" : bloc == 1 ? "wolf" : "hunter";
    l.playSound(null, x, y, z, Sounds.get("raid.horn." + side + ".i" + (stage <= 1 ? 1 : stage == 2 ? 2 : 3)), SoundSource.HOSTILE, 6f, 1f);
  }

  /** The banner of the faction at the edge of the land, 46 blocks from the home toward the staging settlement. One block, taken down when the raid is over. */
  void placeBanner(ServerLevel l, Raid r) {
    if (r.bannerSet) return;
    var spot = RaidForces.spot(l, r.target(), RaidForces.approach(r), 46, r.seed);
    if (spot == null || !l.getBlockState(spot).isAir()) return;
    var color = Denizens.FACTIONS[r.faction].color().charAt(1);
    var block =
        switch (color) {
          case 'c' -> Blocks.RED_BANNER;
          case 'b' -> Blocks.LIGHT_BLUE_BANNER;
          case '6' -> Blocks.ORANGE_BANNER;
          case '5' -> Blocks.PURPLE_BANNER;
          case '9' -> Blocks.BLUE_BANNER;
          case 'e' -> Blocks.YELLOW_BANNER;
          default -> Blocks.GRAY_BANNER;
        };
    if (!Assaults.place(l, spot, block.defaultBlockState())) return;
    r.banner = spot.asLong();
    r.bannerSet = true;
  }

  void removeBanner(ServerLevel l, Raid r) {
    if (r.banner == Long.MIN_VALUE) return;
    var at = BlockPos.of(r.banner);
    if (l.hasChunkAt(at) && l.getBlockState(at).getBlock().getDescriptionId().endsWith("_banner")) l.setBlock(at, Blocks.AIR.defaultBlockState(), 3);
    r.banner = Long.MIN_VALUE;
  }

  /** Vampires send a guest first: a Wayfarer who asks for a roof, who opens the doors from the inside when the night comes. */
  void spawnGuests(ServerLevel l, Raid r, ServerPlayer p) {
    r.guestsMade = true;
    int n = r.strength >= 60 ? 2 : 1;
    for (int i = 0; i < n; i++) {
      var pos = RaidForces.spot(l, r.target(), RaidForces.approach(r) + i * .8, 14, r.seed + i);
      if (pos == null) continue;
      var d = Denizens.spawn(l, pos, r.faction, 3, 3);
      if (d == null) continue;
      d.setCustomName(T.col("§7", T.tr("Wayfarer")));
      d.getPersistentData().putString("noctisGuest", r.id.toString());
      r.guests.add(d.getUUID());
    }
    if (!r.guests.isEmpty() && p != null) Noctis.say(p, T.tr("§7A stranger in fine travelling clothes asks leave to rest at your gate. He wears no house colours."));
  }

  /** The guest speaks to the player: shelter, a kind word, and nothing that would give him away. */
  static boolean guestTalk(ServerPlayer p, Denizens.Denizen d) {
    if (d.getPersistentData().getStringOr("noctisGuest", "").isEmpty()) return false;
    Noctis.say(p, T.tr("%s §7• “Only a roof until nightfall, friend. I will trouble no one.”", d.getDisplayName()));
    return true;
  }

  // ---- march

  /** The column forms at the staging settlement and sets out. */
  void enterMarch(MinecraftServer s, WorldBrain b, ServerLevel l, Raid r, ServerPlayer p, long now) {
    r.phase = Phase.MARCH;
    r.marchStart = now;
    r.progress = 0;
    int[] c = RaidForces.compose(WorldBrain.bloc(r.faction), r.strength, 0, r.known, Config.raidScale());
    for (int i = 0; i < RaidForces.R; i++) {
      r.alive[i] = c[i];
      r.sent[i] += c[i];
    }
    r.adapt |= c[RaidForces.R];
    r.px = r.ox;
    r.pz = r.oz;
    r.py = r.oy;
    var title = Denizens.FACTIONS[r.faction].title();
    if (p != null)
      Noctis.say(
          p,
          switch (WorldBrain.bloc(r.faction)) {
            case 0 -> T.tr("§4The air smells of old blood. The column of %s is on the road.", title);
            case 1 -> T.tr("§4Paws drum on the hardpack. The pack of %s is on the road.", title);
            default -> T.tr("§4Boots and wagon wheels on the old road. The column of %s is marching.", title);
          });
  }

  void tickMarch(MinecraftServer s, WorldBrain b, ServerLevel l, Raid r, ServerPlayer p, long now) {
    long span = Math.max(1, r.t[2] - r.marchStart);
    r.progress = Math.clamp((now - r.marchStart) / (double) span, 0, 1);
    var at = routeAt(r.route, r.progress);
    var ahead = routeAt(r.route, Math.min(1, r.progress + 24.0 / Math.max(24, routeLength(r.route))));
    r.px = ahead[0];
    r.pz = ahead[1];
    boolean near = false;
    for (var q : l.players()) if (!q.isSpectator() && q.distanceToSqr(at[0], q.getY(), at[1]) < 112.0 * 112.0) near = true;
    if (!r.column && near && l.hasChunkAt(new BlockPos(at[0], r.oy, at[1]))) materialise(l, r, at);
    else if (r.column) {
      boolean far = true;
      Mob leader = null;
      for (var id : r.units) if (l.getEntity(id) instanceof Mob m && m.isAlive() && (leader == null || RaidForces.roleOf(m) == Role.COMMANDER)) leader = m;
      if (leader != null) for (var q : l.players()) if (!q.isSpectator() && q.distanceToSqr(leader) < 176.0 * 176.0) far = false;
      if (far || leader == null) dematerialise(l, r);
      else {
        r.py = leader.getBlockY();
        double lag = Math.sqrt(leader.distanceToSqr(at[0], leader.getY(), at[1]));
        if (lag > 36 && r.held < 3000) {
          r.held += TICK;
          // the column is held up (an ambush, a wall): the road does not run ahead of its leader
          r.marchStart += TICK;
          r.t[2] += TICK;
          r.t[3] += TICK;
        }
        RaidForces.think(l, r, now, p);
      }
    }
    if (sum(r.alive) == 0 && !r.column) {
      resolve(s, b, r, Outcome.TURNED_BACK, now, false);
      return;
    }
    if (r.rout) {
      if (now - r.routAt > 300) resolve(s, b, r, Outcome.TURNED_BACK, now, false);
      else RaidForces.think(l, r, now, p);
      return;
    }
    if (now >= r.t[2]) enterWaves(s, b, l, r, p, now);
  }

  static double routeLength(int[] route) {
    double total = 0;
    for (int i = 0; i + 3 < route.length; i += 2) {
      double dx = route[i + 2] - route[i], dz = route[i + 3] - route[i + 1];
      total += Math.sqrt(dx * dx + dz * dz);
    }
    return total;
  }

  static int sum(int[] a) {
    int n = 0;
    for (int v : a) n += v;
    return n;
  }

  /**
   * The column steps out of the abstract into the world where a player can see it: the survivors of the roster, around the
   * point on the road. All or nothing: a body that the world cannot see (its chunk is loaded but its entities are not
   * accessible yet, as at the rim of the loaded area) takes the whole column back, so a half-seen column never forms and
   * the roster is never reduced by bodies that were never really in the world.
   */
  void materialise(ServerLevel l, Raid r, int[] at) {
    var made = new ArrayList<Mob>();
    var base = new BlockPos(at[0], r.oy, at[1]);
    int total = RaidForces.bodies(l, raids);
    boolean seen = true;
    for (int i = 0; i < RaidForces.R && seen; i++) {
      for (int k = 0; k < r.alive[i]; k++) {
        if (r.units.size() + made.size() >= RaidForces.MAX_UNITS || total + made.size() >= RaidForces.MAX_TOTAL) break;
        var role = Role.of(i);
        boolean named = role == Role.COMMANDER || role == Role.CHAMPION;
        // a named lieutenant is never skipped for want of a good spot: other angles, then the road point itself; if even that fails the
        // column goes back whole rather than march without the one the player was told about
        Mob m = null;
        for (int t = 0; t < (named ? 10 : 2) && m == null; t++) {
          var pos = t < 7 ? RaidForces.spot(l, base, RaidForces.approach(r) + Math.PI + t * .7, 3 + (made.size() % 5) * 2 + t, r.seed + made.size() + t * 11)
              : l.hasChunkAt(base) ? l.getHeightmapPos(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, base.offset(t - 8, 0, t - 8)) : null;
          if (pos == null) continue;
          m = RaidForces.spawn(l, r.faction, role, pos, r.id, 0, role == Role.COMMANDER ? r.commander : null);
        }
        if (m == null) {
          if (named) {
            seen = false;
            break;
          }
          continue;
        }
        made.add(m);
        if (l.getEntity(m.getUUID()) == null) {
          seen = false;
          break;
        }
      }
    }
    if (!seen) {
      for (var m : made) m.discard();
      return;
    }
    for (var m : made) r.units.add(m.getUUID());
    r.column = !made.isEmpty();
  }

  /**
   * The column leaves the world again (nobody is near, or its bodies are not loaded): the bodies that are loaded are removed.
   * The roster in r.alive is not recounted from the world: a death already took its body off it (unitDied), while a body that
   * is merely not found (its chunk unloaded) is not a dead one and must not turn the march back.
   */
  void dematerialise(ServerLevel l, Raid r) {
    RaidForces.discardAll(l, r, false);
    r.column = false;
  }

  // ---- waves

  void enterWaves(MinecraftServer s, WorldBrain b, ServerLevel l, Raid r, ServerPlayer p, long now) {
    r.phase = Phase.WAVES;
    r.wave = 1;
    r.waveState = 0;
    r.waveAt = now;
    r.px = r.tx;
    r.pz = r.tz;
    if (WorldBrain.bloc(r.faction) == 2 && near(l, r, 128, r.tx, r.tz)) RaidForces.layTraps(l, r, r.target());
    if (WorldBrain.bloc(r.faction) == 0) revealGuests(l, r);
  }

  /** The guests of a house turn: every door and gate within reach opens, and the Wayfarer is a Feral Vampire. */
  void revealGuests(ServerLevel l, Raid r) {
    for (var id : new ArrayList<>(r.guests)) {
      var e = l.getEntity(id);
      if (e == null) continue;
      var at = e.blockPosition();
      RaidForces.openFrom(l, r, at, 8);
      l.sendParticles(net.minecraft.core.particles.ParticleTypes.SMOKE, e.getX(), e.getY() + 1, e.getZ(), 20, .4, .6, .4, .05);
      l.playSound(null, at, Sounds.get("art.bat_swarm"), SoundSource.HOSTILE, 2f, .8f);
      e.discard();
      var m = RaidForces.spawn(l, r.faction, Role.INFILTRATOR, at, r.id, 0, null);
      if (m != null) {
        r.units.add(m.getUUID());
        r.sent[Role.INFILTRATOR.ordinal()]++;
      }
    }
    r.guests.clear();
  }

  void tickWaves(MinecraftServer s, WorldBrain b, ServerLevel l, Raid r, ServerPlayer p, long now) {
    if (now > r.t[3]) {
      resolve(s, b, r, Outcome.STALEMATE, now, false);
      return;
    }
    if (r.rout && now - r.routAt > 300) {
      resolve(s, b, r, Outcome.REPELLED, now, false);
      return;
    }
    // is anyone there to fight it? The ground must be loaded and a player near, else the brain settles it in its own books
    if (r.waveState == 0 && now >= r.waveAt) {
      if (!watched(l, r, p)) {
        resolveAbstract(s, b, r, now);
        return;
      }
      startWave(s, b, l, r, p, now);
    }
    if (r.waveState == 1) {
      RaidForces.think(l, r, now, p);
      int live = 0;
      boolean undefended = true;
      for (var id : r.units) if (l.getEntity(id) instanceof Mob m && m.isAlive()) live++;
      // bodies the world cannot find are not dead ones (a death takes the body off the list): with nobody watching, their chunk is gone and the fight is settled in the books, never counted as a rout of the wave
      if (live == 0 && !r.units.isEmpty() && !watched(l, r, p)) {
        resolveAbstract(s, b, r, now);
        return;
      }
      if (p != null && p.isAlive() && p.level() == l && p.distanceToSqr(r.tx, r.ty, r.tz) < 12 * 12) undefended = false;
      int inside = 0;
      for (var id : r.units)
        if (l.getEntity(id) instanceof Mob m && m.isAlive() && RaidForces.roleOf(m) != Role.SCOUT && m.distanceToSqr(r.tx + .5, r.ty, r.tz + .5) < 36) inside++;
      if (inside > 0 && undefended) r.breach += TICK;
      else r.breach = Math.max(0, r.breach - TICK / 2);
      if (r.breach >= BREACH_LIMIT) {
        resolve(s, b, r, Outcome.BREACHED, now, false);
        return;
      }
      if (r.morale <= 25 && !r.rout) {
        r.rout = true;
        r.routAt = now;
        if (p != null) Noctis.say(p, T.tr("§aThe raid of %s breaks and flees!", Denizens.FACTIONS[r.faction].title()));
      }
      if (r.rout && now - r.routAt > 300) {
        resolve(s, b, r, Outcome.REPELLED, now, false);
        return;
      }
      if (live == 0 || now - r.waveAt > WAVE_LIFE) {
        if (live > 0) RaidForces.discardAll(l, r, true);
        if (r.wave >= 3) {
          resolve(s, b, r, live == 0 ? Outcome.REPELLED : Outcome.STALEMATE, now, false);
          return;
        }
        r.wave++;
        r.waveState = 0;
        r.waveAt = now + WAVE_PAUSE;
        r.morale = Math.min(100, r.morale + 12);
        if (p != null) Noctis.say(p, T.tr("§7The attackers fall back. Horns call up the next wave."));
      }
    }
  }

  /** Is anyone there to see the fight at the target, with its ground loaded? Else the brain settles it in its own books. */
  static boolean watched(ServerLevel l, Raid r, ServerPlayer p) {
    boolean here = p != null && p.level() == l && p.distanceToSqr(r.tx, r.ty, r.tz) < 128.0 * 128.0 || near(l, r, 128, r.tx, r.tz);
    return here && l.hasChunkAt(r.target());
  }

  /** A wave of the raid steps out: the first is the column itself, the others are composed afresh from a new look at the home. */
  void startWave(MinecraftServer s, WorldBrain b, ServerLevel l, Raid r, ServerPlayer p, long now) {
    int bloc = WorldBrain.bloc(r.faction);
    var c = r.target();
    int total = RaidForces.bodies(l, raids);
    int made;
    if (r.wave == 1) {
      int[] counts = new int[RaidForces.R + 1];
      System.arraycopy(r.alive, 0, counts, 0, RaidForces.R);
      if (r.column) {
        made = 0;
        for (var id : r.units) if (l.getEntity(id) != null) made++;
        r.column = false;
      } else made = RaidForces.spawnWave(l, r, counts, c, total);
    } else {
      var look = RaidForces.scan(l, c);
      if (!look.empty() && r.intel >= 34) r.known = look;
      int[] counts = RaidForces.compose(bloc, r.strength, r.wave - 1, r.known, Config.raidScale());
      r.adapt |= counts[RaidForces.R];
      for (int i = 0; i < RaidForces.R; i++) r.alive[i] = counts[i];
      made = RaidForces.spawnWave(l, r, counts, c, total);
    }
    r.waveSent = made;
    if (made == 0) {
      resolveAbstract(s, b, r, now);
      return;
    }
    r.waveState = 1;
    r.waveAt = now;
    var title = Denizens.FACTIONS[r.faction].title();
    if (p != null) {
      Noctis.say(p, T.tr("§c%s attacks your hearth! Wave %s of 3.", title, r.wave));
      p.sendOverlayMessage(T.tr("§c%s • wave %s of 3", title, r.wave));
    }
    omen(l, r, p, 3);
  }

  /** The brain settles a raid nobody was there to see, from the rating of the home against the strength of the raid. */
  void resolveAbstract(MinecraftServer s, WorldBrain b, Raid r, long now) {
    var h = hearths.get(r.player);
    int rating = h == null ? 10 : h.rating;
    int win = Math.clamp(50 + rating - r.strength, 10, 90);
    int roll = Math.floorMod(r.seed ^ (r.seed >> 7), 100);
    boolean held = roll < win;
    int fall = (int) Math.round(sum(r.sent) * (held ? .8 : .35));
    int total = Math.max(sum(r.sent), sum(r.alive));
    if (total == 0) total = Math.max(3, (int) Math.round((3 + r.strength * .14) * 2.5 * RaidForces.SIZE[WorldBrain.bloc(r.faction)]));
    if (sum(r.sent) == 0) r.sent[Role.SHIELD.ordinal()] = total;
    r.killed[Role.SHIELD.ordinal()] += held ? (int) Math.round(sum(r.sent) * .8) : (int) Math.round(sum(r.sent) * .35);
    resolve(s, b, r, held ? Outcome.REPELLED : Outcome.BREACHED, now, true);
  }

  // ------------------------------------------------------------------ resolution

  /**
   * How a faction's rancor moves after a raid, by pact. The houses are cold: they cut their losses when the raid broke badly
   * (the grudge falls by 10) and do not forgive a dead lieutenant (+3). The packs are bound by blood: kin who fell have to be
   * avenged (+10 when the alpha or the champion died), a clean loss is shrugged off (-8). The Order is zealous: martyrs feed the
   * cause (+6 when more than half fell) and a light loss is simply a failure (-4). Returns the change.
   */
  static int rancorAfterWin(int bloc, double lossRatio, boolean leaderFell) {
    return switch (bloc) {
      case 0 -> (lossRatio >= .5 ? -10 : 0) + (leaderFell ? 3 : 0);
      case 1 -> leaderFell ? 10 : -8;
      default -> lossRatio >= .5 ? 6 : -4;
    };
  }

  /** After a lost home the faction has had its revenge: the houses most of all. */
  static int rancorAfterLoss(int bloc) {
    return switch (bloc) {
      case 0 -> -20;
      case 1 -> -15;
      default -> -10;
    };
  }

  Report resolve(MinecraftServer s, WorldBrain b, Raid r, Outcome o, long now, boolean abstractEnd) {
    var level = levelOf(s, b, r.dim);
    r.outcome = o;
    r.abstractEnd = abstractEnd;
    if (level != null) {
      RaidForces.discardAll(level, r, true);
      RaidForces.clearTraps(level, r);
      removeBanner(level, r);
    }
    int bloc = WorldBrain.bloc(r.faction);
    int sent = Math.max(sum(r.sent), 0), lost = Math.min(sent, sum(r.killed));
    double ratio = sent == 0 ? 0 : lost / (double) sent;
    boolean leaderFell = r.commander != null && !r.commander.alive || r.champion != null && !r.champion.alive;
    var title = Denizens.FACTIONS[r.faction].title();
    var home = origin(b, r);
    var player = s.getPlayerList().getPlayer(r.player);
    int dim = r.dim;
    switch (o) {
      case REPELLED, TURNED_BACK -> {
        if (home != null) {
          home.garrison = Math.max(0, home.garrison - lost * 2 - (o == Outcome.TURNED_BACK ? 4 : 0));
          home.supplies = Math.max(0, home.supplies - 8);
          if (home.garrison < 12 && home.state == WorldBrain.SState.THRIVING.ordinal()) home.state = WorldBrain.SState.STRAINED.ordinal();
        }
        b.shiftGrudge(r.player, r.name, r.faction, rancorAfterWin(bloc, ratio, leaderFell), now);
        for (int g = 0; g < WorldBrain.F; g++) if (g != r.faction && b.relation(g, r.faction) <= -60) b.adjustEsteem(r.player, r.name, g, 3, now);
        b.addRumour(Cause.OTHER, r.name, 40, dim, r.tx, r.tz, now, enemyMask(b, r.faction));
        if (player != null) {
          Foundry.reward(player, Peace.gem(r.faction));
          if (ratio >= .5) Foundry.reward(player, Peace.gem(r.faction));
          Web.gainXp(player, Math.min(400, 40 + sent * 12));
          Rewards.pay(player, Math.min(Rewards.RAID_MAX, (long) Rewards.RAID_EACH * sent), T.tr("The raid was turned away"));
        }
      }
      case BREACHED -> {
        if (home != null) {
          home.garrison = Math.min(100, home.garrison + 10);
          home.supplies = Math.min(100, home.supplies + 15);
        }
        var f = b.factions[r.faction];
        f.relics++;
        f.silver += 5 + r.loot * 3;
        b.shiftGrudge(r.player, r.name, r.faction, rancorAfterLoss(bloc), now);
        if (level != null && !abstractEnd) {
          r.loot = net.neoforged.neoforge.event.EventHooks.canEntityGrief(level, null) ? loot(level, r) : 0;
          r.captives = captive(b, level, r, now);
          if (NemesisQuirks.leads(level.getServer(), r, 2, 8)) for (int extra = 0; extra < 2; extra++) r.captives += captive(b, level, r, now);
        } else if (abstractEnd) {
          r.loot = 1;
        }
        r.claimed = b.claim(dim, r.tx, r.tz, r.faction, now);
        b.addRumour(Cause.OTHER, r.name, 60, dim, r.tx, r.tz, now, 1 << r.faction);
        var hh = hearths.get(r.player);
        if (hh != null) hh.rating = Math.max(0, hh.rating - 10);
      }
      case STALEMATE -> {
        if (home != null) home.garrison = Math.max(0, home.garrison - lost);
        b.shiftGrudge(r.player, r.name, r.faction, 2, now);
      }
      default -> {}
    }
    // the Nemesis roster: the leaders who lived earn or lose experience (the ones who fell were settled when they fell)
    var result = switch (o) {
      case REPELLED, TURNED_BACK -> Nemesis.Result.REPELLED;
      case BREACHED -> Nemesis.Result.BREACHED;
      case STALEMATE -> Nemesis.Result.STALEMATE;
      default -> null;
    };
    if (result != null && Nemesis.enabled()) for (var c : new Champion[] {r.commander, r.champion}) if (c != null && c.alive && c.nemesis != null) Nemesis.raidEnd(s, c.nemesis, result, now);
    Quests.onRaid(s, r.player, r.faction, o);
    // the raid's own roster: a lieutenant who lived grows in rank and is remembered; one who fell is struck from it
    for (var c : new Champion[] {r.commander, r.champion}) if (c != null && (o == Outcome.REPELLED || o == Outcome.BREACHED || o == Outcome.STALEMATE || o == Outcome.TURNED_BACK)) remember(c, o == Outcome.BREACHED);
    r.phase = Phase.DONE;
    resolved++;
    double scale = Config.raidCooldown() / Math.max(0.25, Config.raidFrequency()) * switch (o) {
      case RECALLED, ABORTED -> .25;
      case STALEMATE -> .75;
      default -> 1.0;
    };
    var cool = coolOf(r.player);
    cool[0] = Math.max(cool[0], now + (long) (COOL_ANY * scale));
    cool[1 + r.faction] = Math.max(cool[1 + r.faction], now + (long) (COOL_FACTION * scale));
    var champ = r.champion != null && r.champion.alive ? r.champion : r.commander != null ? r.commander : null;
    var report =
        new Report(now, r.faction, r.player, r.name, o.ordinal(), Math.max(0, r.wave), sent, lost, r.captives, r.loot, r.burned, r.claimed, abstractEnd, champ == null ? "" : champ.name, champ != null && !champ.alive, r.adapt | (r.intel < 34 ? RaidForces.ADAPT_BLIND : 0), r.scoutsDown, r.scoutsTaken, r.strength);
    history.addLast(report);
    while (history.size() > MAX_HISTORY) history.removeFirst();
    b.log(now, WorldBrain.Kind.RAID, r.faction, o.ordinal(), dim, r.tx, r.tz, o.ordinal(), r.name);
    if (o != Outcome.ABORTED) deliver(s, report, player);
    setDirty();
    return report;
  }

  private static WorldBrain.Settlement origin(WorldBrain b, Raid r) {
    return r.origin == null ? null : b.settlements.get(r.origin);
  }

  private static int enemyMask(WorldBrain b, int f) {
    int m = 0;
    for (int g = 0; g < WorldBrain.F; g++) if (g != f && b.relation(g, f) <= -25) m |= 1 << g;
    return m;
  }

  private void remember(Champion c, boolean won) {
    Champion have = null;
    for (var x : roster) if (x.name.equals(c.name)) have = x;
    if (!c.alive) {
      if (have != null) roster.remove(have);
      return;
    }
    if (have == null) {
      if (roster.size() >= MAX_ROSTER) roster.remove(0);
      have = c.copy();
      roster.add(have);
    }
    have.rank = Math.min(5, have.rank + 1);
    if (won) have.kills++;
    have.alive = true;
  }

  /** The raiders take what lies in the nearest container of the home: at most three stacks. Returns how many. */
  int loot(ServerLevel l, Raid r) {
    var c = r.target();
    var pos = new BlockPos.MutableBlockPos();
    for (int dy = -2; dy <= 3; dy++)
      for (int dz = -12; dz <= 12; dz++)
        for (int dx = -12; dx <= 12; dx++) {
          pos.set(c.getX() + dx, c.getY() + dy, c.getZ() + dz);
          if (!l.hasChunkAt(pos)) continue;
          if (l.getBlockEntity(pos) instanceof net.minecraft.world.Container box) {
            int taken = 0;
            for (int i = 0; i < box.getContainerSize() && taken < 3; i++) {
              if (box.getItem(i).isEmpty()) continue;
              box.setItem(i, net.minecraft.world.item.ItemStack.EMPTY);
              taken++;
            }
            if (taken > 0) {
              box.setChanged();
              return taken;
            }
          }
        }
    return 0;
  }

  /** One person of the home is carried off to the staging settlement: a villager or a resident of another faction within 24 blocks. Returns how many (0 or 1). */
  int captive(WorldBrain b, ServerLevel l, Raid r, long now) {
    var box = new net.minecraft.world.phys.AABB(r.tx - 24, r.ty - 8, r.tz - 24, r.tx + 24, r.ty + 8, r.tz + 24);
    var folk = new java.util.ArrayList<net.minecraft.world.entity.Mob>(l.getEntitiesOfClass(AbstractVillager.class, box, x -> x.isAlive()));
    folk.addAll(l.getEntitiesOfClass(TownFolk.class, box, x -> x.isAlive()));
    for (var v : folk) {
      if (v instanceof Denizens.Denizen d && d.faction() == r.faction || v instanceof TownFolk f && f.faction() == r.faction) continue;
      if (captives.size() >= MAX_CAPTIVES) captives.remove(0);
      captives.add(new Captive(r.player, r.faction, r.odim, r.ox, r.oy, r.oz, v.hasCustomName() ? v.getCustomName().getString() : v.getName().getString(), now));
      Populace.taken(l, v);
      v.discard();
      return 1;
    }
    return 0;
  }

  // ------------------------------------------------------------------ reports

  /** Delivers a report now when the player is online, else keeps it for their next login. */
  void deliver(MinecraftServer s, Report rep, ServerPlayer p) {
    if (p != null) {
      for (var line : lines(rep)) Noctis.say(p, line);
      return;
    }
    var q = pending.computeIfAbsent(rep.player(), k -> new ArrayDeque<>());
    q.addLast(rep);
    while (q.size() > MAX_PENDING) q.removeFirst();
  }

  /** The report as lines: the outcome, the numbers, what they came with and why, and what was left behind. */
  static List<Component> lines(Report r) {
    var out = new ArrayList<Component>();
    var title = Denizens.FACTIONS[r.faction()].title();
    var o = Outcome.of(r.outcome());
    out.add(T.tr("§6Raid report • %s • %s", title, T.tr(o.label)));
    if (r.abstractEnd()) out.add(T.tr("§8You were away: the raid was settled while you were gone."));
    out.add(T.tr("§7%s raiders came and %s fell. They attacked in %s waves.", r.sent(), r.lost(), r.waves()));
    if ((r.adapt() & RaidForces.ADAPT_BLIND) != 0 && (r.scoutsDown() > 0 || r.scoutsTaken() > 0)) out.add(T.tr("§7You turned their scouts: they came without knowing your defences."));
    if ((r.adapt() & RaidForces.ADAPT_SAPPERS) != 0) out.add(T.tr("§7They brought sappers for your walls and your traps."));
    if ((r.adapt() & RaidForces.ADAPT_CLIMBERS) != 0) out.add(T.tr("§7They brought climbers and leapers for your walls and towers."));
    if ((r.adapt() & RaidForces.ADAPT_ARCHERS) != 0) out.add(T.tr("§7They brought archers for your moat."));
    if ((r.adapt() & RaidForces.ADAPT_SHIELDS) != 0) out.add(T.tr("§7They brought shield-bearers against your turrets."));
    if (r.burned() > 0) out.add(T.tr("§7%s fires were left burning.", r.burned()));
    if (r.loot() > 0 && o == Outcome.BREACHED) out.add(T.tr("§7%s stacks of goods were carried off.", r.loot()));
    if (r.captives() > 0) out.add(T.tr("§7One of your people was taken prisoner and is held at the raiders' outpost."));
    if (r.claimed()) out.add(T.tr("§7%s now claims the ground around your hearth.", title));
    if (!r.champion().isEmpty()) out.add(r.championFell() ? T.tr("§7%s led them and fell.", r.champion()) : T.tr("§7%s led them and lives, and will be remembered.", r.champion()));
    return out;
  }

  // ------------------------------------------------------------------ operator commands and tests

  /** Moves the raid on to the next phase immediately (the debug command). Returns false when it is already over. */
  boolean advance(MinecraftServer s, WorldBrain b, Raid r, long now) {
    var level = levelOf(s, b, r.dim);
    var p = s.getPlayerList().getPlayer(r.player);
    if (level == null || !r.live()) return false;
    switch (r.phase) {
      case SCOUTS -> enterWarning(s, b, level, r, p, now);
      case WARNING -> enterMarch(s, b, level, r, p, now);
      case MARCH -> {
        if (r.column) dematerialise(level, r);
        enterWaves(s, b, level, r, p, now);
      }
      case WAVES -> resolve(s, b, r, Outcome.STALEMATE, now, false);
      default -> {
        return false;
      }
    }
    setDirty();
    return true;
  }

  /** Aborts a raid with no consequences but a short pause. */
  void abort(MinecraftServer s, WorldBrain b, Raid r, long now) {
    resolve(s, b, r, Outcome.ABORTED, now, false);
    raids.removeIf(x -> !x.live());
  }

  // ------------------------------------------------------------------ events

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Raids::onDeath);
    bus.addListener(Raids::onJoin);
    bus.addListener(Raids::onLogin);
    bus.addListener(Raids::onInteract);
    bus.addListener(Raids::onHurt);
    bus.addListener(Raids::onIncoming);
    bus.addListener(Raids::onAltar);
    Peace.init();
  }

  /** Using a Pact Altar sets the hearth of a player who has no respawn point of their own. */
  static void onAltar(net.neoforged.neoforge.event.entity.player.PlayerInteractEvent.RightClickBlock e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l)) return;
    if (e.getHand() != net.minecraft.world.InteractionHand.MAIN_HAND || !Config.raids()) return;
    if (l.getBlockState(e.getPos()).getBlock().asItem() != Foundry.item("pact_altar")) return;
    book(l).altar(WorldBrain.get(l), p, e.getPos(), l.getGameTime());
  }

  /** A raid unit died: the raid counts it, morale falls, a fallen commander or champion is struck from the record. */
  static void onDeath(LivingDeathEvent e) {
    var ent = e.getEntity();
    if (ent.level().isClientSide()) return;
    if (ent instanceof ServerPlayer p && p.level() instanceof ServerLevel l) {
      var book = book(l);
      var r = book.raidOf(p.getUUID());
      if (r != null && r.phase == Phase.WAVES) r.breach += 600;
      return;
    }
    if (!(ent instanceof Mob m) || !RaidForces.unit(m) || !(m.level() instanceof ServerLevel l)) return;
    try {
      var book = book(l);
      var r = book.byId(UUID.fromString(m.getPersistentData().getStringOr("noctisRaid", "")));
      if (r == null || !r.live()) return;
      book.unitDied(l, r, m, e.getSource().getEntity() instanceof ServerPlayer, l.getGameTime());
    } catch (IllegalArgumentException ignored) {
    }
  }

  void unitDied(ServerLevel l, Raid r, Mob m, boolean byPlayer, long now) {
    var role = RaidForces.roleOf(m);
    r.units.remove(m.getUUID());
    r.killed[role.ordinal()]++;
    if (r.phase == Phase.MARCH && r.alive[role.ordinal()] > 0) r.alive[role.ordinal()]--;
    if (role == Role.SCOUT) {
      if (r.phase == Phase.SCOUTS || r.phase == Phase.WARNING) scoutDown(l.getServer(), WorldBrain.get(l), r, false, now);
      return;
    }
    r.morale = Math.max(0, r.morale - 3);
    if (role == Role.COMMANDER) {
      if (r.commander != null) {
        r.commander.alive = false;
        if (r.commander.nemesis != null) Nemesis.raidDeath(l.getServer(), r.commander.nemesis, l, byPlayer ? r.player : null, m.blockPosition(), now);
      }
      r.morale = Math.max(0, r.morale - 45);
      if (r.commander != null && NemesisQuirks.drills(l.getServer(), r.commander.nemesis)) r.morale = Math.max(0, r.morale - 45);
    } else if (role == Role.CHAMPION) {
      if (r.champion != null) {
        r.champion.alive = false;
        if (r.champion.nemesis != null) Nemesis.raidDeath(l.getServer(), r.champion.nemesis, l, byPlayer ? r.player : null, m.blockPosition(), now);
      }
      r.morale = Math.max(0, r.morale - 25);
      if (r.champion != null && NemesisQuirks.drills(l.getServer(), r.champion.nemesis)) r.morale = Math.max(0, r.morale - 25);
    }
    if (r.morale <= 25 && !r.rout && (r.phase == Phase.MARCH || r.phase == Phase.WAVES)) {
      r.rout = true;
      r.routAt = now;
      var p = l.getServer().getPlayerList().getPlayer(r.player);
      if (p != null) Noctis.say(p, T.tr("§aThe raid of %s breaks and flees!", Denizens.FACTIONS[r.faction].title()));
    }
    setDirty();
  }

  /**
   * A raid body that wakes up in a world where its raid is over (or never was) leaves at once. So does one that is read
   * back from a chunk while its raid goes on but no longer lists it: the column left the world while the body's chunk was
   * unloaded (the roster was cleared without it), and it would march beside the new column unled and uncounted. A
   * messenger of a faction that is no longer on the books leaves the same way.
   */
  static void onJoin(EntityJoinLevelEvent e) {
    if (e.getLevel().isClientSide() || !(e.getLevel() instanceof ServerLevel l)) return;
    var ent = e.getEntity();
    var tag = ent.getPersistentData();
    var id = tag.getStringOr("noctisRaid", "");
    boolean guest = false;
    if (id.isEmpty()) {
      id = tag.getStringOr("noctisGuest", "");
      guest = true;
    }
    if (id.isEmpty()) {
      if (e.loadedFromDisk() && tag.getIntOr("noctisEmissary", 0) == 1 && !book(l).peace.hasEmissary(ent.getUUID(), l.getGameTime())) ent.discard();
      return;
    }
    try {
      var uid = UUID.fromString(id);
      var r = book(l).byId(uid);
      if (r == null || !r.live()) {
        if (!book(l).peace.owns(uid)) ent.discard();
      } else if (e.loadedFromDisk() && !(guest ? r.guests : r.units).contains(ent.getUUID())) ent.discard();
    } catch (IllegalArgumentException ex) {
      ent.discard();
    }
  }

  /** Reports that arrived while the player was away, and the hearth refreshed. */
  static void onLogin(PlayerEvent.PlayerLoggedInEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l)) return;
    var book = book(l);
    var q = book.pending.remove(p.getUUID());
    if (q != null) {
      for (var rep : q) for (var line : lines(rep)) Noctis.say(p, line);
      book.setDirty();
    }
  }

  /** Right-clicking a surrendered spy questions it; right-clicking a captive frees them; a Pact Altar becomes the home of a player without a bed. */
  static void onInteract(PlayerInteractEvent.EntityInteract e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l) || e.getHand() != net.minecraft.world.InteractionHand.MAIN_HAND) return;
    var tag = e.getTarget().getPersistentData();
    if (tag.getIntOr("noctisSurrender", 0) == 1 && e.getTarget() instanceof Mob m && RaidForces.unit(m)) {
      e.setCanceled(true);
      e.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS);
      try {
        var book = book(l);
        var r = book.byId(UUID.fromString(tag.getStringOr("noctisRaid", "")));
        if (r != null && r.live()) book.interrogate(l, r, m, p, l.getGameTime());
      } catch (IllegalArgumentException ignored) {
      }
    } else if (tag.getIntOr("noctisCaptive", 0) == 1) {
      e.setCanceled(true);
      e.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS);
      Peace.free(l, p, e.getTarget());
    }
  }

  /** The spy talks: it is taken away, the raid is weakened and delayed, and the player learns what is coming. */
  void interrogate(ServerLevel l, Raid r, Mob scout, ServerPlayer p, long now) {
    r.units.remove(scout.getUUID());
    r.killed[Role.SCOUT.ordinal()]++;
    l.sendParticles(net.minecraft.core.particles.ParticleTypes.POOF, scout.getX(), scout.getY() + 1, scout.getZ(), 10, .3, .5, .3, .02);
    scout.discard();
    scoutDown(l.getServer(), WorldBrain.get(l), r, true, now);
    int[] plan = RaidForces.compose(WorldBrain.bloc(r.faction), r.strength, 0, null, Config.raidScale());
    var title = Denizens.FACTIONS[r.faction].title();
    Noctis.say(p, T.tr("§6The spy of %s talks. They plan a column of %s fighters, then two more waves, and %s leads them.", title, RaidForces.sum(plan) + 1, r.commander == null ? "?" : r.commander.name));
    long days = Math.max(0, (r.t[2] - now) / DAY);
    Noctis.say(p, T.tr("§7The attack is not due for %s days. Without their spy, they will not know your defences.", days));
  }

  /** Champion blows: the Blood Duellist drinks, nothing else needs the hit. */
  static void onHurt(LivingDamageEvent.Post e) {
    if (e.getSource().getEntity() instanceof Mob m && RaidForces.unit(m)) RaidForces.onHit(m, e.getEntity(), e.getHealthDamage());
  }

  static void onIncoming(LivingIncomingDamageEvent e) {
    if (e.getSource().getEntity() instanceof Mob m && RaidForces.unit(m)) e.setAmount(RaidForces.incoming(m, e.getEntity(), e.getAmount()));
  }

}
