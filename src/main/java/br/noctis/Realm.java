package br.noctis;

import static br.noctis.WorldBrain.F;

import com.mojang.serialization.Codec;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

/**
 * The living world on top of the brain (docs/FACTION_AI.md sections 14 and up): what the factions make and eat
 * ({@link Economy}), who walks the roads ({@link Parties}), who is at peace and who is at war ({@link Diplomacy}), what
 * happens next ({@link Director}) and why ({@link #chronicle}). One SavedData named {@code noctis:realm}, separate from the
 * brain's own codec; every list is bounded and the whole book is plain NBT.
 *
 * <p>Everything here is server-thread only. The cycles are driven by {@code WorldBrain.step} at their own offsets, so no two of
 * them (nor the brain's own four, nor the raid tick) ever share a game tick.
 */
final class Realm extends SavedData {
  static final int VERSION = 1;
  static final long DAY = 24000;

  // goods: the five stocks of the design (4.2), in the order of the saved arrays
  static final int FOOD = 0, BLOOD = 1, STEEL = 2, SILVER = 3, RELICS = 4, G = 5;
  static final String[] GOOD = {T.n("food"), T.n("blood"), T.n("steel"), T.n("silver"), T.n("relics")};

  // cadences and offsets (ticks)
  static final int PARTY = 100, PARTY_AT = 61, ECON = 1200, ECON_AT = 733, DIPLO = 1200, DIPLO_AT = 907, DIRECTOR = 600, DIRECTOR_AT = 397, TALK = 400, TALK_AT = 151;

  static final int MAX_HOLDS = 512, MAX_TREATIES = 64, MAX_WARS = 12, MAX_SIEGES = 12, MAX_PARTIES = 48, MAX_EVENTS = 16, MAX_CHRONICLE = 600, MAX_WHISPERS = 96;

  // ------------------------------------------------------------------ what the chronicle can say

  /** Chronicle kinds. Args of every template: 1 faction a, 2 faction b, 3 place, 4 number (or the good or goal named by {@code arg4}). */
  enum Ch {
    SHORTAGE(T.n("%1$s: %3$s is short of %4$s."), true, 4),
    SHORTAGE_END(T.n("%1$s: %3$s has its %4$s again."), false, 4),
    TOLL(T.n("%1$s raises its road tolls to %4$s percent."), true, 0),
    TOLL_EASED(T.n("%1$s eases its road tolls."), false, 0),
    CARAVAN_LOST(T.n("A caravan of %1$s was lost on the road near %3$s."), true, 0),
    CARAVAN_RAIDED(T.n("Raiders of %2$s took a caravan of %1$s near %3$s."), true, 0),
    CARAVAN_ROBBED(T.n("A caravan of %1$s was robbed near %3$s by a stranger."), true, 0),
    RELIEF(T.n("Relief reached %3$s: %1$s sent supplies."), false, 0),
    TRADE(T.n("%1$s and %2$s opened a trade route to %3$s."), false, 0),
    INCIDENT(T.n("Border incident between %1$s and %2$s near %3$s."), true, 0),
    TRUCE(T.n("%1$s and %2$s signed a truce for %4$s days."), true, 0),
    ACCORD(T.n("%1$s and %2$s signed an accord of trade and passage."), true, 0),
    ALLIANCE(T.n("%1$s and %2$s swore an alliance."), true, 0),
    TREATY_END(T.n("The treaty between %1$s and %2$s ran out."), false, 0),
    TREATY_BROKEN(T.n("%1$s broke its treaty with %2$s."), true, 0),
    WAR(T.n("%1$s declared war on %2$s: %4$s."), true, 5),
    PEACE(T.n("%1$s and %2$s made peace."), true, 0),
    EXHAUSTION(T.n("The war between %1$s and %2$s ended in exhaustion."), true, 0),
    SURRENDER(T.n("%2$s sued for peace and pays %1$s tribute."), true, 0),
    TRIBUTE(T.n("%2$s paid tribute to %1$s."), false, 0),
    SIEGE_OMEN(T.n("A war host of %1$s is mustering against %3$s."), true, 0),
    SIEGE_BEGIN(T.n("%1$s lays siege to %3$s."), true, 0),
    SIEGE_FELL(T.n("%3$s fell to %1$s."), true, 0),
    SIEGE_BROKEN(T.n("The siege of %3$s was broken."), true, 0),
    SIEGE_RELIEVED(T.n("%2$s relieved the siege of %3$s."), true, 0),
    MARRIAGE(T.n("A marriage binds %1$s and %2$s."), true, 0),
    MARRIAGE_END(T.n("The marriage between %1$s and %2$s ended in scandal."), true, 0),
    ALPHA_WON(T.n("The alpha of %1$s beat a challenger of the pack."), true, 0),
    ALPHA_FELL(T.n("A new alpha rules %1$s after a challenge."), true, 0),
    CRUSADE(T.n("%1$s called a crusade against %2$s."), true, 0),
    INQUISITION(T.n("The inquest of %1$s purged %3$s."), true, 0),
    MUSTER(T.n("The orders of %1$s muster at %3$s."), true, 0),
    ULTIMATUM(T.n("%1$s sent an ultimatum to %3$s. The cause: %4$s."), true, 6),
    SIEGE_CRUSHED(T.n("The host of %1$s was crushed before %3$s."), true, 0),
    SIEGE_PYRRHIC(T.n("%3$s held against %1$s, and buried many."), true, 0),
    SIEGE_WITHDRAWN(T.n("The host of %1$s turned away from %3$s."), true, 0),
    COUP(T.n("A coup shook %1$s."), false, 0),
    ASSASSINATION(T.n("The leader of %1$s was murdered. Suspicion falls on %2$s."), false, 0),
    SPY_CAUGHT(T.n("%1$s caught a spy of %2$s near %3$s."), false, 0),
    RUMOUR_WAR(T.n("A false rumour pushed %1$s toward war with %2$s."), false, 0),
    DEFECTION(T.n("Soldiers of %1$s defected to %2$s at %3$s."), false, 0),
    FEAST(T.n("%1$s held a blood feast at %3$s."), true, 0),
    MOOT(T.n("%1$s held a hunt moot at %3$s."), true, 0),
    PLAGUE(T.n("Plague broke out in %3$s (%1$s)."), true, 0),
    PLAGUE_END(T.n("The plague in %3$s has passed."), true, 0),
    FESTIVAL(T.n("%1$s kept a festival at %3$s."), true, 0),
    HUNT(T.n("%1$s hunted monsters near %3$s."), true, 0),
    COURT(T.n("The elders of %1$s called a court at %3$s."), true, 0),
    HARVEST(T.n("A rich harvest fills the stores of %1$s."), true, 0),
    BLIGHT(T.n("Blight struck the fields of %1$s."), true, 0),
    MASQUERADE(T.n("A breach of the Masquerade near %3$s alarmed %1$s."), true, 0),
    FLIP(T.n("%1$s took ground from %2$s near %3$s."), true, 0),
    DEED(T.n("A stranger killed a guard of %1$s near %3$s."), true, 0),
    LEADER(T.n("%1$s lost its leader and chose another."), true, 0);

    final String template;
    /** Whether anyone may read it; the others are secrets a faction keeps (shown to those it trusts). */
    final boolean open;
    /** 0 a plain number, 4 a good, 5 a war goal. */
    final int arg4;

    Ch(String template, boolean open, int arg4) {
      this.template = template;
      this.open = open;
      this.arg4 = arg4;
    }
  }

  record Chron(long time, Ch kind, int a, int b, int dim, int x, int z, int value, String site) {
    CompoundTag save() {
      var t = new CompoundTag();
      t.putLong("t", time);
      t.putIntArray("v", new int[] {kind.ordinal(), a, b, dim, x, z, value});
      t.putString("s", site);
      return t;
    }

    static Chron load(CompoundTag t) {
      var v = t.getIntArray("v").orElse(new int[7]);
      if (v.length < 7) return null;
      return new Chron(t.getLongOr("t", 0), Ch.values()[Math.clamp(v[0], 0, Ch.values().length - 1)], v[1], v[2], v[3], v[4], v[5], v[6], t.getStringOr("s", ""));
    }
  }

  // ------------------------------------------------------------------ data

  /** The economy of one settlement: local stocks and the mood of its people. */
  static final class Hold {
    final UUID id;
    final float[] stock = new float[G];
    /** morale 0..100, unrest 0..100, damage 0..3 (what the structure shows), starve = steps without food, toll percent, occupier faction or -1, shortage mask, step of the last raid. */
    int morale = 70, unrest, damage, starve, toll, occupier = -1, shortage, sick;
    /** Percent of the people lost to an attack: less is made and prices rise until they come back. */
    int losses;
    long raided, relieved;
    /** Per-day net flow of the last step. Not saved. */
    final float[] flow = new float[G];

    Hold(UUID id) {
      this.id = id;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("id", id.toString());
      var fl = new ListTag();
      for (float v : stock) fl.add(net.minecraft.nbt.FloatTag.valueOf(v));
      t.put("st", fl);
      t.putIntArray("v", new int[] {morale, unrest, damage, starve, toll, occupier, shortage, sick, losses});
      t.putLong("r", raided);
      t.putLong("rl", relieved);
      return t;
    }

    static Hold load(CompoundTag t) {
      try {
        var h = new Hold(UUID.fromString(t.getStringOr("id", "")));
        var fl = t.getListOrEmpty("st");
        for (int i = 0; i < G && i < fl.size(); i++) h.stock[i] = Math.max(0, fl.getFloatOr(i, 0));
        var v = t.getIntArray("v").orElse(new int[8]);
        if (v.length < 8) return null;
        h.morale = Math.clamp(v[0], 0, 100);
        h.unrest = Math.clamp(v[1], 0, 100);
        h.damage = Math.clamp(v[2], 0, 3);
        h.starve = Math.max(0, v[3]);
        h.toll = Math.clamp(v[4], 0, 40);
        h.occupier = v[5] >= -1 && v[5] < F ? v[5] : -1;
        h.shortage = v[6] & ((1 << G) - 1);
        h.sick = Math.max(0, v[7]);
        if (v.length > 8) h.losses = Math.clamp(v[8], 0, 60);
        h.raided = t.getLongOr("r", 0);
        h.relieved = t.getLongOr("rl", 0);
        return h;
      } catch (IllegalArgumentException e) {
        return null;
      }
    }
  }

  /** The id a saved object had, or the fresh one when it has none that parses. */
  static UUID idOf(CompoundTag t, UUID fresh) {
    try {
      return UUID.fromString(t.getStringOr("id", ""));
    } catch (IllegalArgumentException e) {
      return fresh;
    }
  }

  /** The mind of one faction: what it fears, what it wants, what it lacks and whom it blames. */
  static final class Fac {
    int fear, anger, hope = 50, toll, need, surplus, famine, spies;
    long lastWar, lastEvent, lastDeed;
    /** Grievance against each other faction, 0..100: the casus belli the war planner draws on. */
    final int[] grief = new int[F];
    /** What the faction believes of each other faction: its estimate of their strength, percent of the truth. */
    final int[] intel = new int[F];

    CompoundTag save() {
      var t = new CompoundTag();
      t.putIntArray("v", new int[] {fear, anger, hope, toll, need, surplus, famine, spies});
      t.putLongArray("l", new long[] {lastWar, lastEvent, lastDeed});
      t.putIntArray("g", grief);
      t.putIntArray("i", intel);
      return t;
    }

    void load(CompoundTag t) {
      var v = t.getIntArray("v").orElse(new int[8]);
      if (v.length < 8) return;
      fear = Math.clamp(v[0], 0, 100);
      anger = Math.clamp(v[1], 0, 100);
      hope = Math.clamp(v[2], 0, 100);
      toll = Math.clamp(v[3], 0, 40);
      need = v[4] & ((1 << G) - 1);
      surplus = v[5] & ((1 << G) - 1);
      famine = Math.max(0, v[6]);
      spies = Math.clamp(v[7], 0, 3);
      var l = t.getLongArray("l").orElse(new long[3]);
      if (l.length >= 3) {
        lastWar = l[0];
        lastEvent = l[1];
        lastDeed = l[2];
      }
      var g = t.getIntArray("g").orElse(new int[F]);
      for (int i = 0; i < F && i < g.length; i++) grief[i] = Math.clamp(g[i], 0, 100);
      var n = t.getIntArray("i").orElse(new int[F]);
      for (int i = 0; i < F && i < n.length; i++) intel[i] = Math.clamp(n[i], 0, 200);
    }
  }

  static final int TRUCE = 0, ACCORD = 1, ALLIANCE = 2, TRIBUTE = 3, MARRIAGE = 4;
  static final String[] TREATY_NAME = {T.n("Truce"), T.n("Accord"), T.n("Alliance"), T.n("Tribute"), T.n("Marriage")};

  /** A treaty between two factions. For TRIBUTE a pays b {@code amount} of {@code good} per day. */
  static final class Treaty {
    UUID id = UUID.randomUUID();
    int kind, a, b, good = -1, amount, strikes;
    long start, expires;

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("id", id.toString());
      t.putIntArray("v", new int[] {kind, a, b, good, amount, strikes});
      t.putLongArray("l", new long[] {start, expires});
      return t;
    }

    static Treaty load(CompoundTag t) {
      var v = t.getIntArray("v").orElse(new int[6]);
      var l = t.getLongArray("l").orElse(new long[2]);
      if (v.length < 6 || l.length < 2 || v[1] < 0 || v[1] >= F || v[2] < 0 || v[2] >= F) return null;
      var x = new Treaty();
      x.id = idOf(t, x.id);
      x.kind = Math.clamp(v[0], 0, 4);
      x.a = v[1];
      x.b = v[2];
      x.good = v[3];
      x.amount = v[4];
      x.strikes = v[5];
      x.start = l[0];
      x.expires = l[1];
      return x;
    }

    boolean has(int f) {
      return a == f || b == f;
    }

    int other(int f) {
      return a == f ? b : a;
    }
  }

  static final int PLUNDER = 0, CLAIM = 1, REVENGE = 2, PURGE = 3, HUNT = 4, SUBJUGATE = 5;
  static final String[] GOAL_NAME = {T.n("plunder"), T.n("claim land"), T.n("revenge"), T.n("purge the unclean"), T.n("drive them out"), T.n("make them kneel")};

  /** A war: a is the aggressor. Score is from a's side, -100..100. */
  static final class War {
    UUID id = UUID.randomUUID();
    int a, b, goal, score, battles;
    long start, last;

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("id", id.toString());
      t.putIntArray("v", new int[] {a, b, goal, score, battles});
      t.putLongArray("l", new long[] {start, last});
      return t;
    }

    static War load(CompoundTag t) {
      var v = t.getIntArray("v").orElse(new int[5]);
      var l = t.getLongArray("l").orElse(new long[2]);
      if (v.length < 5 || l.length < 2 || v[0] < 0 || v[0] >= F || v[1] < 0 || v[1] >= F) return null;
      var w = new War();
      w.id = idOf(t, w.id);
      w.a = v[0];
      w.b = v[1];
      w.goal = Math.clamp(v[2], 0, 5);
      w.score = Math.clamp(v[3], -100, 100);
      w.battles = v[4];
      w.start = l[0];
      w.last = l[1];
      return w;
    }

    boolean has(int f) {
      return a == f || b == f;
    }
  }

  static final int MUSTER = 0, MARCH = 1, INVEST = 2, ASSAULT = 3, ULTIMATUM = 4;
  static final String[] SIEGE_PHASE = {T.n("Mustering"), T.n("Marching"), T.n("Besieging"), T.n("Assault"), T.n("Ultimatum")};

  /** A siege: the staged event of 4.3. {@code force} is the attacker's fighting strength, {@code held} the defender's will, both 0..200. */
  static final class Siege {
    UUID id = UUID.randomUUID();
    UUID war, target, party, origin;
    int attacker, defender, phase, force, held, steps;
    long since;
    // what the attack is about and who has a part in it (Assaults)
    int cause, flags;
    UUID blame, commander;
    String commanderName;
    final Map<UUID, Long> told = new java.util.LinkedHashMap<>();
    final Map<UUID, Integer> side = new java.util.LinkedHashMap<>();
    final java.util.Set<UUID> sabotaged = new java.util.HashSet<>();
    // the fight, while there is one
    int wave, waves, breach, foesSent, foesLost, guardsSent, guardsLost;
    long waveAt;
    final List<UUID> foes = new ArrayList<>(), guards = new ArrayList<>();

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("id", id.toString());
      if (war != null) t.putString("w", war.toString());
      t.putString("tg", target.toString());
      if (party != null) t.putString("p", party.toString());
      if (origin != null) t.putString("o", origin.toString());
      t.putIntArray("v", new int[] {attacker, defender, phase, force, held, steps});
      t.putLong("s", since);
      t.putIntArray("x", new int[] {cause, flags, wave, waves, breach, foesSent, foesLost, guardsSent, guardsLost});
      t.putLong("wa", waveAt);
      if (blame != null) t.putString("bl", blame.toString());
      if (commander != null) t.putString("cm", commander.toString());
      if (commanderName != null) t.putString("cn", commanderName);
      var tl = new ListTag();
      for (var e : told.entrySet()) {
        var c = new CompoundTag();
        c.putString("p", e.getKey().toString());
        c.putLong("t", e.getValue());
        tl.add(c);
      }
      t.put("told", tl);
      var sd = new ListTag();
      for (var e : side.entrySet()) sd.add(net.minecraft.nbt.StringTag.valueOf(e.getKey() + " " + e.getValue()));
      t.put("side", sd);
      t.put("sab", uuids(sabotaged));
      t.put("foes", uuids(foes));
      t.put("guards", uuids(guards));
      return t;
    }

    static Siege load(CompoundTag t) {
      var v = t.getIntArray("v").orElse(new int[6]);
      if (v.length < 6) return null;
      try {
        var s = new Siege();
        s.id = idOf(t, s.id);
        s.target = UUID.fromString(t.getStringOr("tg", ""));
        t.getString("w").ifPresent(x -> s.war = UUID.fromString(x));
        t.getString("p").ifPresent(x -> s.party = UUID.fromString(x));
        t.getString("o").ifPresent(x -> s.origin = UUID.fromString(x));
        s.attacker = Math.clamp(v[0], 0, F - 1);
        s.defender = Math.clamp(v[1], 0, F - 1);
        s.force = v[3];
        s.held = v[4];
        s.steps = v[5];
        s.since = t.getLongOr("s", 0);
        s.phase = Math.clamp(v[2], 0, 4);
        var x = t.getIntArray("x").orElse(new int[9]);
        if (x.length >= 9) {
          s.cause = Math.clamp(x[0], 0, Assaults.CAUSE.length - 1);
          s.flags = x[1];
          s.wave = x[2];
          s.waves = x[3];
          s.breach = x[4];
          s.foesSent = x[5];
          s.foesLost = x[6];
          s.guardsSent = x[7];
          s.guardsLost = x[8];
        }
        s.waveAt = t.getLongOr("wa", 0);
        t.getString("bl").ifPresent(u -> s.blame = UUID.fromString(u));
        t.getString("cm").ifPresent(u -> s.commander = UUID.fromString(u));
        t.getString("cn").ifPresent(u -> s.commanderName = u);
        for (var e : t.getListOrEmpty("told")) if (e instanceof CompoundTag c) s.told.put(UUID.fromString(c.getStringOr("p", "")), c.getLongOr("t", 0));
        for (var e : t.getListOrEmpty("side")) e.asString().ifPresent(str -> s.side.put(UUID.fromString(str.substring(0, 36)), Integer.parseInt(str.substring(37))));
        readUuids(t, "sab", s.sabotaged);
        readUuids(t, "foes", s.foes);
        readUuids(t, "guards", s.guards);
        return s;
      } catch (IllegalArgumentException e) {
        return null;
      }
    }
  }

  static ListTag uuids(java.util.Collection<UUID> ids) {
    var l = new ListTag();
    for (var u : ids) l.add(net.minecraft.nbt.StringTag.valueOf(u.toString()));
    return l;
  }

  static void readUuids(CompoundTag t, String key, java.util.Collection<UUID> out) {
    for (var e : t.getListOrEmpty(key)) e.asString().ifPresent(s -> out.add(UUID.fromString(s)));
  }

  /** A Nemesis that led an attack and how it ended, until the server can tell it. */
  record Fate(UUID nemesis, Assaults.Tier tier) {}

  /** An event the director started. phase 0 omen, 1 active (resolved events are removed and written to the chronicle). */
  static final class Event {
    UUID id = UUID.randomUUID();
    int kind, phase, a, b, value;
    UUID place;
    long start, end;

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("id", id.toString());
      if (place != null) t.putString("pl", place.toString());
      t.putIntArray("v", new int[] {kind, phase, a, b, value});
      t.putLongArray("l", new long[] {start, end});
      return t;
    }

    static Event load(CompoundTag t) {
      var v = t.getIntArray("v").orElse(new int[5]);
      var l = t.getLongArray("l").orElse(new long[2]);
      if (v.length < 5 || l.length < 2) return null;
      var e = new Event();
      e.id = idOf(t, e.id);
      e.kind = v[0];
      e.phase = v[1];
      e.a = Math.clamp(v[2], 0, F - 1);
      e.b = v[3] >= 0 && v[3] < F ? v[3] : -1;
      e.value = v[4];
      e.start = l[0];
      e.end = l[1];
      try {
        t.getString("pl").ifPresent(x -> e.place = UUID.fromString(x));
      } catch (IllegalArgumentException ex) {
        return null;
      }
      return e;
    }
  }

  /** A claim about the world that travels from faction to faction. truth 0..100 is how true it was when it started. */
  record Whisper(int kind, int a, int b, int truth, int heard, int origin, long time, int hops) {
    CompoundTag save() {
      var t = new CompoundTag();
      t.putIntArray("v", new int[] {kind, a, b, truth, heard, origin, hops});
      t.putLong("t", time);
      return t;
    }

    static Whisper load(CompoundTag t) {
      var v = t.getIntArray("v").orElse(new int[7]);
      if (v.length < 7) return null;
      return new Whisper(v[0], Math.clamp(v[1], 0, F - 1), v[2] >= 0 && v[2] < F ? v[2] : -1, Math.clamp(v[3], 0, 100), v[4] & ((1 << F) - 1), Math.clamp(v[5], 0, F - 1), t.getLongOr("t", 0), v[6]);
    }
  }

  static final int W_WAR = 0, W_STARVING = 1, W_WEAK = 2, W_LEADER = 3, W_RAIDED = 4, W_PEACE = 5;
  static final String[] WHISPER = {
    T.n("%1$s is readying for war with %2$s."),
    T.n("%1$s is starving."),
    T.n("%1$s is weak and its walls are undermanned."),
    T.n("%1$s has lost its leader."),
    T.n("%2$s has raided %1$s."),
    T.n("%1$s is seeking peace with %2$s.")
  };

  /** The same tales when they name a place: %3$s is a settlement of the faction %1$s. The prepositions are those of {@link PlaceNames#in}. */
  static final String[] WHISPER_AT = {
    T.n("%1$s is readying for war with %2$s, and the roads out of %3$s are busy."),
    T.n("%1$s is starving, and the storehouses of %3$s are the first to run dry."),
    T.n("%1$s is weak, and the walls of %3$s are undermanned."),
    T.n("%1$s has lost its leader. They say it happened at %3$s."),
    T.n("%2$s has raided %1$s, and they say %3$s took the worst of it."),
    T.n("%1$s is seeking peace with %2$s, and the envoys are to meet at %3$s.")
  };
  static final String[] WHISPER_AT_PREP = {"de", "de", "de", "em", "art", "em"};

  // ------------------------------------------------------------------ state

  long clock, seed, rs;
  /** The treasuries were given their first reserve. */
  boolean treasured;
  boolean seeded;
  final Map<UUID, Hold> holds = new java.util.LinkedHashMap<>();
  final Fac[] fac = new Fac[F];
  final List<Treaty> treaties = new ArrayList<>();
  final List<War> wars = new ArrayList<>();
  final List<Siege> sieges = new ArrayList<>();
  final List<Parties.Party> parties = new ArrayList<>();
  final List<Event> events = new ArrayList<>();
  final ArrayDeque<Chron> chronicle = new ArrayDeque<>();
  final ArrayDeque<Whisper> whispers = new ArrayDeque<>();
  /** Day of the last event of each kind, by faction: long[kind * F + faction]. Not larger than 16 kinds. */
  final long[] eventCool = new long[Director.KINDS * F];
  final long[] kindCool = new long[Director.KINDS];
  long lastEvent, lastPairIncident, lastFlipSeen;
  /** Counters for the readout and the simulation (saved: they are part of what the world has been). */
  final int[] count = new int[Stat.values().length];
  /** Events the director started, by kind. Not saved: for the simulation report. */
  final int[] started = new int[Director.KINDS];
  /** The marriages and pacts never start twice in the same step: step of the last diplomacy cycle. */
  boolean inParties;
  long lastEcon = -1, lastDiplo = -1, lastDirector = -1, lastParty = -1, lastTalk = -1;
  // attacks on settlements (Assaults): cooldowns, scars, the news owed to players, broken treaties
  final Map<UUID, Long> townCool = new java.util.LinkedHashMap<>(), playerCool = new java.util.LinkedHashMap<>();
  final Map<Integer, Long> broken = new java.util.LinkedHashMap<>();
  final ArrayDeque<Assaults.Scar> scars = new ArrayDeque<>();
  final ArrayDeque<Assaults.News> news = new ArrayDeque<>();
  final List<Fate> fates = new ArrayList<>();
  /** Bodies of a fight that ended without their level at hand: removed on the next tick. Not saved (a reload discards them). */
  final List<UUID> strays = new ArrayList<>();
  long lastAssault;
  /** Season factor memory: harvest modifier by bloc and day, 0..200 percent, plus the blight/bounty left over from events. */
  final int[] harvest = {100, 100, 100};
  final int[] harvestUntil = new int[3];

  enum Stat {
    CARAVANS_SENT, CARAVANS_HOME, CARAVANS_LOST, CARAVANS_RAIDED, TRADES, RELIEFS, INCIDENTS, TREATIES, BREACHES, WARS, PEACES, SIEGES, FALLS, EVENTS, FAMINES, PLAGUES, TRIBUTES, RUMOURS_FALSE, SPIES_CAUGHT, FLIPS_SEEN
  }

  static final Codec<Realm> CODEC = CompoundTag.CODEC.xmap(Realm::fromTag, Realm::toTag);
  static final SavedDataType<Realm> TYPE = new SavedDataType<>(Identifier.fromNamespaceAndPath("noctis", "realm"), () -> new Realm(), CODEC);

  Realm() {
    for (int f = 0; f < F; f++) fac[f] = new Fac();
  }

  static Realm book(MinecraftServer s) {
    var r = s.getDataStorage().computeIfAbsent(TYPE);
    if (!r.seeded) {
      r.seeded = true;
      r.seed = s.overworld().getSeed();
      r.rs = r.seed ^ 0x5DEECE66DL;
      r.setDirty();
    }
    return r;
  }

  static Realm book(ServerLevel l) {
    return book(l.getServer());
  }

  /** A realm for tests and the simulation: seeded by hand, no server. */
  static Realm fresh(long seed) {
    var r = new Realm();
    r.seeded = true;
    r.seed = seed;
    r.rs = seed ^ 0x5DEECE66DL;
    return r;
  }

  void reset() {
    holds.clear();
    for (int f = 0; f < F; f++) fac[f] = new Fac();
    treaties.clear();
    wars.clear();
    sieges.clear();
    parties.clear();
    events.clear();
    chronicle.clear();
    whispers.clear();
    java.util.Arrays.fill(eventCool, 0);
    java.util.Arrays.fill(kindCool, 0);
    java.util.Arrays.fill(count, 0);
    townCool.clear();
    playerCool.clear();
    broken.clear();
    scars.clear();
    news.clear();
    fates.clear();
    lastAssault = 0;
    clock = 0;
    treasured = false;
    lastEvent = 0;
    setDirty();
  }

  // ------------------------------------------------------------------ randomness: one saved stream, so a world's history is repeatable from its seed

  /** splitmix64: the next 64 bits of the world's stream. */
  long next() {
    rs += 0x9E3779B97F4A7C15L;
    long z = rs;
    z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
    z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
    return z ^ (z >>> 31);
  }

  /** 0 (inclusive) to n (exclusive). */
  int rnd(int n) {
    return n <= 1 ? 0 : (int) Long.remainderUnsigned(next(), n);
  }

  /** True with the given chance in percent (a real number: 0.5 is a half of a percent). */
  boolean chance(double percent) {
    return (next() >>> 11) * 0x1.0p-53 * 100 < percent;
  }

  double unit() {
    return (next() >>> 11) * 0x1.0p-53;
  }

  // ------------------------------------------------------------------ persistence

  private static CompoundTag toTag(Realm r) {
    var t = new CompoundTag();
    t.putInt("version", VERSION);
    t.putLong("clock", r.clock);
    t.putBoolean("tz", r.treasured);
    t.putLong("seed", r.seed);
    t.putLong("rs", r.rs);
    t.putBoolean("seeded", r.seeded);
    t.putLongArray("cool", r.eventCool);
    t.putLongArray("kcool", r.kindCool);
    t.putLong("lastEvent", r.lastEvent);
    t.putLong("flip", r.lastFlipSeen);
    t.putLong("lpi", r.lastPairIncident);
    t.putIntArray("hv", new int[] {r.harvest[0], r.harvest[1], r.harvest[2], r.harvestUntil[0], r.harvestUntil[1], r.harvestUntil[2]});
    t.putIntArray("count", r.count);
    var hs = new ListTag();
    for (var h : r.holds.values()) hs.add(h.save());
    t.put("holds", hs);
    var fs = new ListTag();
    for (var f : r.fac) fs.add(f.save());
    t.put("fac", fs);
    var ts = new ListTag();
    for (var x : r.treaties) ts.add(x.save());
    t.put("treaties", ts);
    var ws = new ListTag();
    for (var x : r.wars) ws.add(x.save());
    t.put("wars", ws);
    var ss = new ListTag();
    for (var x : r.sieges) ss.add(x.save());
    t.put("sieges", ss);
    var ps = new ListTag();
    for (var x : r.parties) ps.add(x.save());
    t.put("parties", ps);
    var es = new ListTag();
    for (var x : r.events) es.add(x.save());
    t.put("events", es);
    var cs = new ListTag();
    for (var x : r.chronicle) cs.add(x.save());
    t.put("chronicle", cs);
    var wh = new ListTag();
    for (var x : r.whispers) wh.add(x.save());
    t.put("whispers", wh);
    AssaultStore.save(r, t);
    return t;
  }

  private static Realm fromTag(CompoundTag t) {
    var r = new Realm();
    if (t.getIntOr("version", 0) != VERSION) return r;
    r.clock = t.getLongOr("clock", 0);
    r.treasured = t.getBooleanOr("tz", false);
    r.seed = t.getLongOr("seed", 0);
    r.rs = t.getLongOr("rs", 0);
    r.seeded = t.getBooleanOr("seeded", false);
    copy(t.getLongArray("cool").orElse(new long[0]), r.eventCool);
    copy(t.getLongArray("kcool").orElse(new long[0]), r.kindCool);
    r.lastEvent = t.getLongOr("lastEvent", 0);
    r.lastFlipSeen = t.getLongOr("flip", 0);
    r.lastPairIncident = t.getLongOr("lpi", 0);
    var hv = t.getIntArray("hv").orElse(new int[0]);
    if (hv.length >= 6)
      for (int k = 0; k < 3; k++) {
        r.harvest[k] = Math.clamp(hv[k], 0, 300);
        r.harvestUntil[k] = Math.max(0, hv[3 + k]);
      }
    var c = t.getIntArray("count").orElse(new int[0]);
    System.arraycopy(c, 0, r.count, 0, Math.min(c.length, r.count.length));
    for (var x : t.getListOrEmpty("holds")) if (x instanceof CompoundTag c1 && r.holds.size() < MAX_HOLDS) {
      var h = Hold.load(c1);
      if (h != null) r.holds.put(h.id, h);
    }
    int i = 0;
    for (var x : t.getListOrEmpty("fac")) if (x instanceof CompoundTag c1 && i < F) r.fac[i++].load(c1);
    for (var x : t.getListOrEmpty("treaties")) if (x instanceof CompoundTag c1 && r.treaties.size() < MAX_TREATIES) {
      var v = Treaty.load(c1);
      if (v != null) r.treaties.add(v);
    }
    for (var x : t.getListOrEmpty("wars")) if (x instanceof CompoundTag c1 && r.wars.size() < MAX_WARS) {
      var v = War.load(c1);
      if (v != null) r.wars.add(v);
    }
    for (var x : t.getListOrEmpty("sieges")) if (x instanceof CompoundTag c1 && r.sieges.size() < MAX_SIEGES) {
      var v = Siege.load(c1);
      if (v != null) r.sieges.add(v);
    }
    for (var x : t.getListOrEmpty("parties")) if (x instanceof CompoundTag c1 && r.parties.size() < MAX_PARTIES) {
      var v = Parties.Party.load(c1);
      if (v != null) r.parties.add(v);
    }
    for (var x : t.getListOrEmpty("events")) if (x instanceof CompoundTag c1 && r.events.size() < MAX_EVENTS) {
      var v = Event.load(c1);
      if (v != null) r.events.add(v);
    }
    for (var x : t.getListOrEmpty("chronicle")) if (x instanceof CompoundTag c1 && r.chronicle.size() < MAX_CHRONICLE) {
      var v = Chron.load(c1);
      if (v != null) r.chronicle.addLast(v);
    }
    for (var x : t.getListOrEmpty("whispers")) if (x instanceof CompoundTag c1 && r.whispers.size() < MAX_WHISPERS) {
      var v = Whisper.load(c1);
      if (v != null) r.whispers.addLast(v);
    }
    AssaultStore.load(r, t);
    return r;
  }

  private static void copy(long[] from, long[] to) {
    System.arraycopy(from, 0, to, 0, Math.min(from.length, to.length));
  }

  // ------------------------------------------------------------------ access

  Hold hold(WorldBrain.Settlement s) {
    var h = holds.get(s.id);
    if (h != null) return h;
    if (holds.size() >= MAX_HOLDS) return null;
    h = new Hold(s.id);
    Economy.fill(h, s);
    holds.put(s.id, h);
    setDirty();
    return h;
  }

  Treaty treaty(int a, int b, int kind) {
    for (var t : treaties) if (t.kind == kind && t.has(a) && t.has(b)) return t;
    return null;
  }

  /** The strongest standing treaty between two factions (alliance over accord over truce), or null. */
  Treaty between(int a, int b) {
    Treaty best = null;
    for (var t : treaties) if (t.kind != TRIBUTE && t.kind != MARRIAGE && t.has(a) && t.has(b) && (best == null || t.kind > best.kind)) best = t;
    return best;
  }

  War warOf(int a, int b) {
    for (var w : wars) if (w.has(a) && w.has(b)) return w;
    return null;
  }

  int warsOf(int f) {
    int n = 0;
    for (var w : wars) if (w.has(f)) n++;
    return n;
  }

  boolean atWar(int a, int b) {
    return warOf(a, b) != null;
  }

  Siege siegeOf(UUID settlement) {
    for (var s : sieges) if (s.target.equals(settlement)) return s;
    return null;
  }

  void count(Stat s) {
    count[s.ordinal()]++;
  }

  // ------------------------------------------------------------------ the chronicle

  void write(long now, Ch kind, int a, int b, int dim, int x, int z, int value, String site) {
    if (kind == Ch.TREATY_BROKEN || kind == Ch.MARRIAGE_END) broken.put(Assaults.pair(a, b), now);
    if (chronicle.size() >= MAX_CHRONICLE) chronicle.removeFirst();
    chronicle.addLast(new Chron(now, kind, a, b, dim, x, z, value, site));
    setDirty();
  }

  void write(long now, Ch kind, int a, int b, WorldBrain.Settlement s, int value) {
    if (s == null) write(now, kind, a, b, -1, 0, 0, value, "");
    else write(now, kind, a, b, s.dim, s.x, s.z, value, s.site);
  }

  /** One chronicle line in the player's language. */
  static Component line(Chron c) {
    Component fa = c.a >= 0 && c.a < F ? Denizens.FACTIONS[c.a].title() : T.tr("nobody");
    Component fb = c.b >= 0 && c.b < F ? Denizens.FACTIONS[c.b].title() : T.tr("nobody");
    String prep = prepOf(c.kind);
    Component place = c.site.isEmpty() ? PlaceNames.inWilds(prep) : PlaceNames.in(prep, c.site, c.x, c.z);
    Component v = c.kind.arg4 == 4 ? T.tr(GOOD[Math.clamp(c.value, 0, G - 1)]) : c.kind.arg4 == 6 ? T.tr(Assaults.CAUSE[Math.clamp(c.value, 0, Assaults.CAUSE.length - 1)]) : c.kind.arg4 == 5 ? T.tr(GOAL_NAME[Math.clamp(c.value, 0, GOAL_NAME.length - 1)]) : Component.literal(Integer.toString(c.value));
    return T.tr(c.kind.template, fa, fb, place, v);
  }

  /**
   * The preposition a chronicle template puts before its place (%3$s), which the wrapper {@link PlaceNames#in} turns into the
   * grammar of the language: the Portuguese template has no "de", "em" or "a" of its own in front of the place.
   */
  static String prepOf(Ch k) {
    return switch (k) {
      case SIEGE_CRUSHED, SIEGE_WITHDRAWN, CARAVAN_LOST, CARAVAN_RAIDED, CARAVAN_ROBBED, INCIDENT, SIEGE_BROKEN, SIEGE_RELIEVED, SPY_CAUGHT, HUNT, MASQUERADE, FLIP, DEED -> "de";
      case MUSTER, DEFECTION, FEAST, MOOT, PLAGUE, PLAGUE_END, FESTIVAL, COURT -> "em";
      case RELIEF, ULTIMATUM -> "a";
      case SHORTAGE, SHORTAGE_END, SIEGE_FELL, SIEGE_PYRRHIC -> "start";
      default -> "art";
    };
  }

  /** A whisper in words: what is said, and how sure the teller sounds. */
  static Component line(Whisper w) {
    return line(w, null);
  }

  /** A whisper in words. With the world brain at hand the tale names a place of the faction it is about ({@link Gossip#siteOf}). */
  static Component line(Whisper w, WorldBrain b) {
    Component fa = Denizens.FACTIONS[w.a].title();
    Component fb = w.b >= 0 ? Denizens.FACTIONS[w.b].title() : T.tr("nobody");
    int k = Math.clamp(w.kind, 0, WHISPER.length - 1);
    var site = Gossip.siteOf(b, w);
    if (site != null) return T.tr(WHISPER_AT[k], fa, fb, PlaceNames.in(WHISPER_AT_PREP[k], site));
    return T.tr(WHISPER[k], fa, fb);
  }

  // ------------------------------------------------------------------ the tick

  /** Measured cost since the server started: nanoseconds per system {economy, parties, diplomacy, director, talk}, and calls. */
  static final long[] NANOS = new long[5], CALLS = new long[5], MAXN = new long[5];
  static final int T_ECON = 0, T_PARTY = 1, T_DIPLO = 2, T_DIRECTOR = 3, T_TALK = 4;

  static void resetStats() {
    java.util.Arrays.fill(NANOS, 0);
    java.util.Arrays.fill(CALLS, 0);
    java.util.Arrays.fill(MAXN, 0);
  }

  private static void timed(int which, long t0) {
    long dt = System.nanoTime() - t0;
    NANOS[which] += dt;
    CALLS[which]++;
    if (dt > MAXN[which] && CALLS[which] > 8) MAXN[which] = dt; // the first calls load classes and compile: not what a running world costs
  }

  /** Cadences that fall on this game time, in one place so tests can check that none of them collide. */
  static int cycleAt(long now) {
    if (now % ECON == ECON_AT) return T_ECON;
    if (now % PARTY == PARTY_AT) return T_PARTY;
    if (now % DIPLO == DIPLO_AT) return T_DIPLO;
    if (now % DIRECTOR == DIRECTOR_AT) return T_DIRECTOR;
    if (now % TALK == TALK_AT) return T_TALK;
    return -1;
  }

  /** Runs whatever realm cycle falls on this game time. {@code server} may be null (the simulation): no bodies, no messages. */
  void step(MinecraftServer server, WorldBrain b, long now) {
    int cycle = cycleAt(now);
    if (cycle < 0) return;
    clock = now;
    Diplomacy.invalidate();
    long t0 = System.nanoTime();
    switch (cycle) {
      case T_ECON -> {
        if (now == lastEcon) return;
        lastEcon = now;
        Economy.step(this, b, now);
      }
      case T_PARTY -> {
        if (now == lastParty) return;
        lastParty = now;
        Parties.step(server, this, b, now);
      }
      case T_DIPLO -> {
        if (now == lastDiplo) return;
        lastDiplo = now;
        Diplomacy.step(server, this, b, now);
      }
      case T_DIRECTOR -> {
        if (now == lastDirector) return;
        lastDirector = now;
        Director.step(server, this, b, now);
      }
      default -> {
        if (now == lastTalk) return;
        lastTalk = now;
        Gossip.step(server, this, b, now);
      }
    }
    timed(cycle, t0);
    setDirty();
  }

  static String labelOf(int cycle) {
    return switch (cycle) {
      case T_ECON -> "economy";
      case T_PARTY -> "parties";
      case T_DIPLO -> "diplomacy";
      case T_DIRECTOR -> "director";
      default -> "gossip";
    };
  }
}
