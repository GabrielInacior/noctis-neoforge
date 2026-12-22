package br.noctis;

import com.mojang.serialization.Codec;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

/**
 * The record book of the Nemesis system (docs/NEMESIS.md section 1): every named individual of the nine factions as data,
 * living or dead, the capped chronicle, and the bookkeeping of the daily tick. One per server, stored with the overworld
 * ({@code data/noctis_nemesis.dat}). The engine that changes it is {@link Nemesis}; the text and tables are in
 * {@link NemesisTraits}. Everything here is server-thread only and bounded: 200 chronicle entries, 12 memories and 64
 * known players per Nemesis, and a cap of Nemeses per faction (the oldest dead or exiled go first). Every saved field has a
 * default, so a missing or damaged entry reads as a fresh one and never throws.
 */
final class NemesisData extends SavedData {
  static final int VERSION = 1, F = WorldBrain.F, CHRONICLE = 200, MEMORIES = 16, KNOWN = 64, HIST = 14, QUOTES = 3, BONDS = 240;

  /** Where a Nemesis stands. DEAD and EXILED hold no seat of the Order chart; the others do. */
  enum State {
    ALIVE(T.n("Alive")),
    WOUNDED(T.n("Wounded")),
    HIDING(T.n("Hiding")),
    CAPTIVE(T.n("Captive")),
    DEAD(T.n("Dead")),
    EXILED(T.n("Exiled")),
    /** Left the clan's service for a quiet end (NemesisLife#retire): not seated, not dead, and remembered by its heirs. */
    RETIRED(T.n("Retired"));
    final String label;

    State(String label) {
      this.label = label;
    }

    static State of(int i) {
      return i >= 0 && i < values().length ? values()[i] : ALIVE;
    }

    /** Does it hold a seat in the chart? */
    boolean seated() {
      return this != DEAD && this != EXILED && this != RETIRED;
    }
  }

  /** What a Nemesis remembers of a player. Append only: the ordinal is saved. */
  enum Mem {
    KILLED_YOU(T.n("killed you")),
    YOU_FLED(T.n("you fled from it")),
    SPARED(T.n("you spared it")),
    HUMILIATED(T.n("you humiliated it")),
    YOU_KILLED_KIN(T.n("you killed its kin")),
    BETRAYED(T.n("you betrayed it")),
    FAVOUR(T.n("you did it a favour")),
    STOLE_FROM(T.n("you stole from its clan")),
    KILLED_FRIEND(T.n("it killed your companion")),
    BROKE_PROMISE(T.n("you broke your word to it")),
    USED_SILVER(T.n("you cut it with silver")),
    USED_FIRE(T.n("you set it alight")),
    USED_GARLIC(T.n("you turned garlic against it")),
    DECLINED(T.n("you refused its challenge")),
    HONOURED(T.n("you beat it in an honest duel")),
    BRIBED(T.n("you bought it off")),
    BLACKMAILED(T.n("you held its secret over it")),
    TOOK_FROM_YOU(T.n("it took something of yours"));
    final String label;

    Mem(String label) {
      this.label = label;
    }

    static Mem of(int i) {
      return values()[Math.floorMod(i, values().length)];
    }
  }

  /** Chronicle kinds. Append only: the ordinal is saved. */
  enum Chron {
    NAMED,
    PROMOTED,
    USURPED,
    KILLED_PLAYER,
    DROVE_OFF,
    SLAIN,
    FELL_RAID,
    DUEL_DEAD,
    DUEL_WON,
    EXILED,
    HIDES,
    SLAIN_OTHER,
    ELDER_FELL,
    ELDER_GAVE,
    FRAMED,
    ELDER_ROBBED,
    MOLE_FOUND,
    ELDER_ABDICATED,
    MENTORED,
    FEUD_SWORN,
    COUP,
    RETIRED,
    LEGACY,
    LOVERS,
    DEFECTED,
    CHALLENGED,
    EXECUTED_BY_CLAN,
    VENGEANCE,
    /** Depth round (docs/NEMESIS.md "Depth round"): the relations graph, the arcs and the dead who do not rest. */
    ALLIED,
    BETRAYAL,
    DEBT_PAID,
    GHOST,
    ADAPTED,
    ROBBED,
    POISONED,
    AVENGER_SWORN,
    SPARED_RETURNS,
    SPARED_TURNS;

    static Chron of(int i) {
      return values()[Math.floorMod(i, values().length)];
    }
  }

  /** Earned epithets, strongest first. Append only: the ordinal is saved. */
  enum Epithet {
    NONE,
    SLAYER,
    USURPER,
    SCARRED,
    UNBROKEN,
    WARLORD,
    /** The Prince of an Orphaned House (Seat#orphan): hits harder and carries the House's bounty on whoever killed its Elder. */
    AVENGER;

    static Epithet of(int i) {
      return i >= 0 && i < values().length ? values()[i] : NONE;
    }
  }

  /** What a life is told by, one beat at a time (Rec#hist). Append only: the ordinal is saved. */
  enum Beat {
    RAISED,
    PROMOTED,
    MET,
    KILLED_YOU,
    YOU_FLED,
    SCARRED,
    SPARED,
    HUMBLED,
    BETRAYED_BY,
    BETRAYED,
    AVENGED,
    ADAPTED,
    ROBBED,
    EXILED,
    RETURNED,
    DEBT,
    ALLIED,
    LOST_KIN,
    RETIRED,
    DEFEATED,
    GHOSTED;

    static Beat of(int i) {
      return values()[Math.floorMod(i, values().length)];
    }
  }

  /** One beat of a life: the day, what, whom it was about (a player, or empty), a name and a number. Bounded text. */
  static final class BeatRec {
    long day;
    Beat kind = Beat.MET;
    UUID who;
    String a = "";
    int n;

    BeatRec() {}

    BeatRec(long day, Beat kind, UUID who, String a, int n) {
      this.day = day;
      this.kind = kind;
      this.who = who;
      this.a = a.length() > 28 ? a.substring(0, 28) : a;
      this.n = n;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putLong("d", day);
      t.putInt("k", kind.ordinal());
      if (who != null) t.putString("w", who.toString());
      if (!a.isEmpty()) t.putString("a", a);
      if (n != 0) t.putInt("n", n);
      return t;
    }

    static BeatRec load(CompoundTag t) {
      var b = new BeatRec();
      b.day = t.getLongOr("d", 0);
      b.kind = Beat.of(t.getIntOr("k", 0));
      b.who = uuid(t.getStringOr("w", ""));
      String a = t.getStringOr("a", "");
      b.a = a.length() > 28 ? a.substring(0, 28) : a;
      b.n = t.getIntOr("n", 0);
      return b;
    }
  }

  /** Something it said to a player that is worth remembering: the key of the line and what filled it (NemesisLines.Ctx). */
  static final class Quote {
    long day;
    UUID who;
    String key = "", note = "", friend = "";

    CompoundTag save() {
      var t = new CompoundTag();
      t.putLong("d", day);
      if (who != null) t.putString("w", who.toString());
      t.putString("k", key);
      if (!note.isEmpty()) t.putString("n", note);
      if (!friend.isEmpty()) t.putString("p", friend);
      return t;
    }

    static Quote load(CompoundTag t) {
      var q = new Quote();
      q.day = t.getLongOr("d", 0);
      q.who = uuid(t.getStringOr("w", ""));
      q.key = t.getStringOr("k", "");
      String n = t.getStringOr("n", ""), p = t.getStringOr("p", "");
      q.note = n.length() > 40 ? n.substring(0, 40) : n;
      q.friend = p.length() > 40 ? p.substring(0, 40) : p;
      return q;
    }
  }

  /**
   * What the world's persons feel about one another beyond the single links a record keeps (rival, mentor, kin, lover, plot, vow): an edge
   * of the relations graph (NemesisBonds). {@code a} feels it towards {@code b} (a Nemesis, or a faction node: see {@link #factionNode}),
   * with weight {@code w} 1 to 100; it fades by a point a week and is dropped at 0 or when an end of it leaves the book.
   */
  static final class Bond {
    UUID a, b;
    NemesisBonds.Rel kind = NemesisBonds.Rel.HATE;
    int w = 50;
    long since;

    Bond() {}

    Bond(UUID a, UUID b, NemesisBonds.Rel kind, int w, long since) {
      this.a = a;
      this.b = b;
      this.kind = kind;
      this.w = Math.clamp(w, 1, 100);
      this.since = since;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("a", a.toString());
      t.putString("b", b.toString());
      t.putInt("k", kind.ordinal());
      t.putInt("w", w);
      t.putLong("s", since);
      return t;
    }

    static Bond load(CompoundTag t) {
      var a = uuid(t.getStringOr("a", ""));
      var b = uuid(t.getStringOr("b", ""));
      if (a == null || b == null) return null;
      var k = NemesisBonds.Rel.of(t.getIntOr("k", 0));
      if (!k.stored) return null;
      return new Bond(a, b, k, t.getIntOr("w", 50), t.getLongOr("s", 0));
    }
  }

  /** The node of the graph that stands for a faction. */
  static UUID factionNode(int f) {
    return new UUID(0xFAC7L, f);
  }

  /** The faction of a node, or -1 when it is not a faction node. */
  static int factionOf(UUID node) {
    return node != null && node.getMostSignificantBits() == 0xFAC7L ? (int) node.getLeastSignificantBits() : -1;
  }

  /** One memory: what happened, with whom, when and where. */
  static final class Memory {
    Mem kind = Mem.KILLED_YOU;
    UUID player;
    long time, pos;
    /** The dimension index where it happened (WorldBrain#dim), -1 when nobody wrote it down. */
    int dim = -1;
    /** What the player held when it happened (an item name, never more than 40 characters): the lines of a rematch use it. */
    String note = "";

    Memory() {}

    Memory(Mem kind, UUID player, long time, long pos) {
      this.kind = kind;
      this.player = player;
      this.time = time;
      this.pos = pos;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putInt("k", kind.ordinal());
      if (player != null) t.putString("p", player.toString());
      t.putLong("t", time);
      t.putLong("x", pos);
      if (dim >= 0) t.putInt("d", dim);
      if (!note.isEmpty()) t.putString("w", note);
      return t;
    }

    static Memory load(CompoundTag t) {
      var m = new Memory();
      m.kind = Mem.of(t.getIntOr("k", 0));
      m.player = uuid(t.getStringOr("p", ""));
      m.time = t.getLongOr("t", 0);
      m.pos = t.getLongOr("x", 0);
      m.dim = t.getIntOr("d", -1);
      m.note = t.getStringOr("w", "");
      return m;
    }
  }

  /** One line of the chronicle. {@code a} and {@code b} are names, {@code n} a rank. */
  static final class Entry {
    long time;
    Chron kind = Chron.NAMED;
    int faction, n;
    String a = "", b = "";

    Entry() {}

    Entry(long time, Chron kind, int faction, String a, String b, int n) {
      this.time = time;
      this.kind = kind;
      this.faction = faction;
      this.a = a;
      this.b = b;
      this.n = n;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putLong("t", time);
      t.putInt("k", kind.ordinal());
      t.putInt("f", faction);
      t.putString("a", a);
      t.putString("b", b);
      t.putInt("n", n);
      return t;
    }

    static Entry load(CompoundTag t) {
      var e = new Entry();
      e.time = t.getLongOr("t", 0);
      e.kind = Chron.of(t.getIntOr("k", 0));
      e.faction = Math.clamp(t.getIntOr("f", 0), 0, F - 1);
      e.a = t.getStringOr("a", "");
      e.b = t.getStringOr("b", "");
      e.n = t.getIntOr("n", 0);
      return e;
    }
  }

  /** A named individual. */
  static final class Rec {
    UUID id = UUID.randomUUID();
    int faction;
    String name = "?";
    Epithet epithet = Epithet.NONE;
    /** Argument of the epithet (the name of the player it killed). */
    String epithetArg = "";
    int rank = 1, xp, kills, won, lost, raids, scars, fear, traits, seed, bounty;
    State state = State.ALIVE;
    /** When a wounded or hiding Nemesis is back. */
    long until;
    /** Who or what killed it, when, and how: 0 unknown, 1 a player, 2 a raid, 3 a duel, 4 an operator. */
    String by = "";
    long diedAt;
    int how;
    boolean usurper;
    UUID rival, home, entity;
    /** The player who holds it captive, the player it was turned by, and the player it wants to defect to. */
    UUID captor, turned, defect;
    /** When a turned Nemesis last answered a call, and when it last sent word. */
    long summoned, informed;
    /**
     * The Mole (docs/PLAN_NEMESIS_CORE.md, Phase 2): how much a turned Nemesis still serves its player, how closely its clan watches it
     * (0 to 100 each), the Orders it has been given (bit 0 stand down, bit 1 open the Seat) with the rank last announced in bits 8 to 10,
     * and the day of the last supply.
     */
    int loyalty, suspicion, orders;
    /** Named by an abdicating Elder: counts a blessing in the contest for the Prince's seat. */
    boolean heir;
    long gifted;
    /**
     * Identity and life (docs/NEMESIS.md section 11, NemesisLife and NemesisPersona): who trains it, who it loves, who is its blood, the
     * superior it plots against, the one it swore vengeance on (a player or a Nemesis), a clan that condemned it to die in public.
     */
    UUID mentor, lover, kin, plot, vow, condemnedBy;
    /** The weapon it fights with (index into NemesisPersona.WEAPONS of its pact, -1 for the one its seed gives) and the name of the one it took it from. */
    int weapon = -1;
    String heirloom = "";
    /** Where it was hurt, one bit a site (NemesisPersona.SITE_*), what it carries of the dead (at most four names), and its grave (position, dimension, -1 none). */
    int scarMask;
    final List<String> trophies = new ArrayList<>();
    long grave;
    int graveDim = -1;
    /** A feud with its rival that ends in death, the days it has left of a chase through the portal (a day number), and the player it is chasing. */
    boolean feud;
    long chaseUntil;
    UUID chasing;
    /** The player a plotting captain made a deal with, and the day the deal runs out (the plotter waits for the player to kill its superior). */
    UUID dealWith;
    long dealUntil;
    /** The day a retired or dead Nemesis left the roster, for the legacy lines. */
    long left;
    /** When it last killed anything. */
    long fed;
    /** The weaknesses each player has seen work, one bit per trait. */
    final Map<UUID, Integer> found = new LinkedHashMap<>();
    long born, ranked;
    /** Last seen: position, time, dimension index (-1 never). */
    long seenPos, seenAt;
    int seenDim = -1;
    /** What the players know of it, 0 to 3, by player. */
    final Map<UUID, Integer> known = new LinkedHashMap<>();
    final ArrayDeque<Memory> memory = new ArrayDeque<>();
    /**
     * The depth round (docs/NEMESIS.md): what has hurt it, per class of blow (NemesisArc.CLASSES; at most 250 each), the counters it has
     * learned from that (two bits a class, 0 to 3), the day it last learned one, the marks it wears (NemesisArc.BRAND, CLOAK), whose trophy
     * it took from a player (the name), the player it has sworn to find and until what day, what became of a spared enemy (0 nothing, 1 ally,
     * 2 traitor, 3 settled), for whom and since when, whether a runaway comes back with friends, whether the dead one walks, what it feels
     * towards each faction (-100 to 100), the beats of its life (at most 14) and what it last said to players (at most 3).
     */
    final int[] habit = new int[NemesisArc.CLASSES];
    int counters, marks, fate;
    long adaptedAt, avengeBy, fateAt;
    String lootName = "";
    UUID avenges, fateWho;
    boolean ret, ghost;
    final int[] opinion = new int[F];
    final ArrayDeque<BeatRec> hist = new ArrayDeque<>();
    final ArrayDeque<Quote> quotes = new ArrayDeque<>();

    int bloc() {
      return WorldBrain.bloc(faction);
    }

    boolean alive() {
      return state != State.DEAD;
    }

    int knowledge(UUID player) {
      return known.getOrDefault(player, 0);
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("id", id.toString());
      t.putInt("f", faction);
      t.putString("n", name);
      t.putInt("ep", epithet.ordinal());
      t.putString("ea", epithetArg);
      t.putIntArray("v", new int[] {rank, xp, kills, won, lost, raids, scars, fear, traits, seed, bounty, state.ordinal(), how, usurper ? 1 : 0, seenDim});
      t.putLong("until", until);
      t.putString("by", by);
      t.putLong("died", diedAt);
      if (rival != null) t.putString("rv", rival.toString());
      if (home != null) t.putString("hm", home.toString());
      if (entity != null) t.putString("en", entity.toString());
      if (captor != null) t.putString("cp", captor.toString());
      if (turned != null) t.putString("tn", turned.toString());
      if (defect != null) t.putString("df", defect.toString());
      if (summoned != 0) t.putLong("sm", summoned);
      if (informed != 0) t.putLong("in", informed);
      if (fed != 0) t.putLong("fd", fed);
      if (loyalty != 0 || suspicion != 0 || orders != 0) t.putIntArray("mole", new int[] {loyalty, suspicion, orders});
      if (gifted != 0) t.putLong("gf", gifted);
      if (heir) t.putBoolean("hr", true);
      if (mentor != null) t.putString("mt", mentor.toString());
      if (lover != null) t.putString("lv", lover.toString());
      if (kin != null) t.putString("kn", kin.toString());
      if (plot != null) t.putString("pl", plot.toString());
      if (vow != null) t.putString("vw", vow.toString());
      if (condemnedBy != null) t.putString("cb", condemnedBy.toString());
      if (chasing != null) t.putString("ch", chasing.toString());
      if (weapon >= 0) t.putInt("wp", weapon);
      if (!heirloom.isEmpty()) t.putString("hl", heirloom);
      if (scarMask != 0) t.putInt("sk", scarMask);
      if (!trophies.isEmpty()) {
        var tl = new ListTag();
        for (var x : trophies) tl.add(net.minecraft.nbt.StringTag.valueOf(x));
        t.put("tr", tl);
      }
      if (graveDim >= 0) {
        t.putLong("gv", grave);
        t.putInt("gd", graveDim);
      }
      if (feud) t.putBoolean("fe", true);
      if (chaseUntil != 0) t.putLong("cu", chaseUntil);
      if (dealWith != null) t.putString("dw", dealWith.toString());
      if (dealUntil != 0) t.putLong("du", dealUntil);
      if (left != 0) t.putLong("lf", left);
      saveDepth(t);
      var fs = new ListTag();
      found.entrySet().stream().sorted(Map.Entry.comparingByKey()).forEach(e -> {
        var c = new CompoundTag();
        c.putString("p", e.getKey().toString());
        c.putInt("b", e.getValue());
        fs.add(c);
      });
      if (!found.isEmpty()) t.put("found", fs);
      t.putLong("born", born);
      t.putLong("rk", ranked);
      t.putLong("sp", seenPos);
      t.putLong("sa", seenAt);
      var ks = new ListTag();
      known.entrySet().stream().sorted(Map.Entry.comparingByKey()).forEach(e -> {
        var c = new CompoundTag();
        c.putString("p", e.getKey().toString());
        c.putInt("k", e.getValue());
        ks.add(c);
      });
      t.put("known", ks);
      var ms = new ListTag();
      for (var m : memory) ms.add(m.save());
      t.put("mem", ms);
      return t;
    }

    static Rec load(CompoundTag t) {
      var r = new Rec();
      var id = uuid(t.getStringOr("id", ""));
      if (id != null) r.id = id;
      r.faction = Math.clamp(t.getIntOr("f", 0), 0, F - 1);
      r.name = t.getStringOr("n", "?");
      r.epithet = Epithet.of(t.getIntOr("ep", 0));
      r.epithetArg = t.getStringOr("ea", "");
      int[] v = t.getIntArray("v").orElse(new int[0]);
      r.rank = Math.clamp(at(v, 0, 1), 1, 6);
      r.xp = Math.max(0, at(v, 1, 0));
      r.kills = Math.max(0, at(v, 2, 0));
      r.won = Math.max(0, at(v, 3, 0));
      r.lost = Math.max(0, at(v, 4, 0));
      r.raids = Math.max(0, at(v, 5, 0));
      r.scars = Math.clamp(at(v, 6, 0), 0, 99);
      r.fear = Math.clamp(at(v, 7, 0), 0, 100);
      r.traits = at(v, 8, 0) & ((1 << NemesisTraits.COUNT) - 1);
      r.seed = at(v, 9, 0);
      r.bounty = Math.max(0, at(v, 10, 0));
      r.state = State.of(at(v, 11, 0));
      r.how = at(v, 12, 0);
      r.usurper = at(v, 13, 0) == 1;
      r.seenDim = at(v, 14, -1);
      r.until = t.getLongOr("until", 0);
      r.by = t.getStringOr("by", "");
      r.diedAt = t.getLongOr("died", 0);
      r.rival = uuid(t.getStringOr("rv", ""));
      r.home = uuid(t.getStringOr("hm", ""));
      r.entity = uuid(t.getStringOr("en", ""));
      r.captor = uuid(t.getStringOr("cp", ""));
      r.turned = uuid(t.getStringOr("tn", ""));
      r.defect = uuid(t.getStringOr("df", ""));
      r.summoned = t.getLongOr("sm", 0);
      r.informed = t.getLongOr("in", 0);
      r.fed = t.getLongOr("fd", 0);
      int[] mole = t.getIntArray("mole").orElse(new int[0]);
      r.loyalty = Math.clamp(at(mole, 0, 0), 0, 100);
      r.suspicion = Math.clamp(at(mole, 1, 0), 0, 100);
      r.orders = Math.max(0, at(mole, 2, 0)) & 0x7fff;
      r.gifted = t.getLongOr("gf", 0);
      r.heir = t.getBooleanOr("hr", false);
      r.mentor = uuid(t.getStringOr("mt", ""));
      r.lover = uuid(t.getStringOr("lv", ""));
      r.kin = uuid(t.getStringOr("kn", ""));
      r.plot = uuid(t.getStringOr("pl", ""));
      r.vow = uuid(t.getStringOr("vw", ""));
      r.condemnedBy = uuid(t.getStringOr("cb", ""));
      r.chasing = uuid(t.getStringOr("ch", ""));
      r.weapon = Math.clamp(t.getIntOr("wp", -1), -1, 63);
      r.heirloom = t.getStringOr("hl", "");
      r.scarMask = t.getIntOr("sk", 0) & 0xff;
      for (var x : t.getListOrEmpty("tr")) if (r.trophies.size() < 4) x.asString().ifPresent(name -> r.trophies.add(name.length() > 40 ? name.substring(0, 40) : name));
      r.grave = t.getLongOr("gv", 0);
      r.graveDim = t.getIntOr("gd", -1);
      r.feud = t.getBooleanOr("fe", false);
      r.chaseUntil = t.getLongOr("cu", 0);
      r.dealWith = uuid(t.getStringOr("dw", ""));
      r.dealUntil = t.getLongOr("du", 0);
      r.left = t.getLongOr("lf", 0);
      r.loadDepth(t);
      for (var x : t.getListOrEmpty("found"))
        if (x instanceof CompoundTag c && r.found.size() < KNOWN) {
          var p = uuid(c.getStringOr("p", ""));
          if (p != null) r.found.put(p, c.getIntOr("b", 0) & ((1 << NemesisTraits.COUNT) - 1));
        }
      r.born = t.getLongOr("born", 0);
      r.ranked = t.getLongOr("rk", 0);
      r.seenPos = t.getLongOr("sp", 0);
      r.seenAt = t.getLongOr("sa", 0);
      for (var x : t.getListOrEmpty("known"))
        if (x instanceof CompoundTag c && r.known.size() < KNOWN) {
          var p = uuid(c.getStringOr("p", ""));
          if (p != null) r.known.put(p, Math.clamp(c.getIntOr("k", 0), 0, 3));
        }
      for (var x : t.getListOrEmpty("mem")) if (x instanceof CompoundTag c && r.memory.size() < MEMORIES) r.memory.addLast(Memory.load(c));
      return r;
    }

    private static int at(int[] v, int i, int def) {
      return i < v.length ? v[i] : def;
    }

    private void saveDepth(CompoundTag t) {
      boolean any = false;
      for (int h : habit) any |= h != 0;
      if (any) t.putIntArray("hb", habit.clone());
      if (counters != 0) t.putInt("ct", counters);
      if (marks != 0) t.putInt("mk", marks);
      if (adaptedAt != 0) t.putLong("ad", adaptedAt);
      if (!lootName.isEmpty()) t.putString("lo", lootName);
      if (avenges != null) {
        t.putString("av", avenges.toString());
        t.putLong("avb", avengeBy);
      }
      if (fate != 0) {
        t.putInt("fa", fate);
        t.putLong("fat", fateAt);
        if (fateWho != null) t.putString("faw", fateWho.toString());
      }
      if (ret) t.putBoolean("rt", true);
      if (ghost) t.putBoolean("gh", true);
      boolean feel = false;
      for (int o : opinion) feel |= o != 0;
      if (feel) t.putIntArray("op", opinion.clone());
      if (!hist.isEmpty()) {
        var l = new ListTag();
        for (var b : hist) l.add(b.save());
        t.put("hi", l);
      }
      if (!quotes.isEmpty()) {
        var l = new ListTag();
        for (var q : quotes) l.add(q.save());
        t.put("qu", l);
      }
    }

    private void loadDepth(CompoundTag t) {
      int[] hb = t.getIntArray("hb").orElse(new int[0]);
      for (int i = 0; i < habit.length && i < hb.length; i++) habit[i] = Math.clamp(hb[i], 0, NemesisArc.HABIT_CAP);
      counters = t.getIntOr("ct", 0) & ((1 << 2 * NemesisArc.CLASSES) - 1);
      marks = t.getIntOr("mk", 0) & 0xff;
      adaptedAt = t.getLongOr("ad", 0);
      lootName = t.getStringOr("lo", "");
      if (lootName.length() > 40) lootName = lootName.substring(0, 40);
      avenges = uuid(t.getStringOr("av", ""));
      avengeBy = t.getLongOr("avb", 0);
      fate = Math.clamp(t.getIntOr("fa", 0), 0, 4);
      fateAt = t.getLongOr("fat", 0);
      fateWho = uuid(t.getStringOr("faw", ""));
      ret = t.getBooleanOr("rt", false);
      ghost = t.getBooleanOr("gh", false);
      int[] op = t.getIntArray("op").orElse(new int[0]);
      for (int i = 0; i < F && i < op.length; i++) opinion[i] = Math.clamp(op[i], -100, 100);
      for (var x : t.getListOrEmpty("hi")) if (x instanceof CompoundTag c && hist.size() < HIST) hist.addLast(BeatRec.load(c));
      for (var x : t.getListOrEmpty("qu")) if (x instanceof CompoundTag c && quotes.size() < QUOTES) {
        var q = Quote.load(c);
        if (!q.key.isEmpty()) quotes.addLast(q);
      }
    }
  }

  static UUID uuid(String s) {
    try {
      return s.isEmpty() ? null : UUID.fromString(s);
    } catch (IllegalArgumentException e) {
      return null;
    }
  }

  // ------------------------------------------------------------------ the book

  /** All Nemeses by id, and by faction in the order they were made. */
  final Map<UUID, Rec> byId = new LinkedHashMap<>();
  @SuppressWarnings("unchecked")
  final List<Rec>[] fac = new List[F];
  final ArrayDeque<Entry> chronicle = new ArrayDeque<>();
  /** The edges of the relations graph beyond the single links of a record (NemesisBonds), at most {@link #BONDS}. */
  final List<Bond> bonds = new ArrayList<>();
  /** The day each faction's daily work last ran, and whether its chart has been drawn. */
  final long[] lastDay = new long[F];
  final boolean[] seeded = new boolean[F];
  /** The state of each House's Elder (Seat.ALIVE, DEAD, ROBBED, KIN, SPENT) and the clock of the day it last changed. An Elder is not a rank of the chart. */
  final int[] elder = new int[F];
  final long[] elderAt = new long[F];
  /**
   * An Orphaned House (its Elder was killed at the Seat): the day the Prince's seat may be filled again, the day the Avenger window ends,
   * and who the Avenger swore to find. All zero for a House that has not lost its Elder.
   */
  final long[] orphanUntil = new long[F];
  final long[] avengeUntil = new long[F];
  final java.util.UUID[] avenger = new java.util.UUID[F];
  /** Factions with a vacancy waiting for the next free tick (bit mask). */
  int pend;
  /** The seed of the world's dice, how often it has been rolled, and the days the sim command skipped (in ticks). */
  long seed = 0x4e656d65736973L, roll, skew;

  NemesisData() {
    for (int i = 0; i < F; i++) fac[i] = new ArrayList<>();
  }

  static final Codec<NemesisData> CODEC = CompoundTag.CODEC.xmap(NemesisData::fromTag, NemesisData::toTag);
  static final SavedDataType<NemesisData> TYPE = new SavedDataType<>(Identifier.fromNamespaceAndPath("noctis", "nemesis"), () -> new NemesisData(), CODEC);

  static NemesisData of(MinecraftServer s) {
    return s.getDataStorage().computeIfAbsent(TYPE);
  }

  /** A fresh source of random numbers from the world's dice: the same seed and the same history roll the same numbers. */
  Random rnd() {
    long z = seed + (roll++) * 0x9E3779B97F4A7C15L;
    z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
    z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
    return new Random(z ^ (z >>> 31));
  }

  void reset() {
    byId.clear();
    for (var l : fac) l.clear();
    chronicle.clear();
    bonds.clear();
    java.util.Arrays.fill(lastDay, 0);
    java.util.Arrays.fill(elder, 0);
    java.util.Arrays.fill(elderAt, 0);
    java.util.Arrays.fill(orphanUntil, 0);
    java.util.Arrays.fill(avengeUntil, 0);
    java.util.Arrays.fill(avenger, null);
    java.util.Arrays.fill(seeded, false);
    pend = 0;
    roll = 0;
    skew = 0;
    setDirty();
  }

  Rec add(Rec r) {
    byId.put(r.id, r);
    fac[r.faction].add(r);
    setDirty();
    return r;
  }

  /** Strikes a record out of the book and out of every rivalry. */
  void remove(Rec r) {
    byId.remove(r.id);
    fac[r.faction].remove(r);
    for (var l : fac) {
      for (var o : l) {
        if (r.id.equals(o.rival)) o.rival = null;
        if (r.id.equals(o.mentor)) o.mentor = null;
        if (r.id.equals(o.lover)) o.lover = null;
        if (r.id.equals(o.kin)) o.kin = null;
        if (r.id.equals(o.plot)) o.plot = null;
        if (r.id.equals(o.vow)) o.vow = null;
        if (r.id.equals(o.plot)) o.plot = null;
        if (r.id.equals(o.condemnedBy)) o.condemnedBy = null;
        if (r.id.equals(o.dealWith)) o.dealWith = null;
        if (r.id.equals(o.chasing)) o.chasing = null;
      }
    }
    bonds.removeIf(b -> r.id.equals(b.a) || r.id.equals(b.b));
    setDirty();
  }

  Rec get(UUID id) {
    return id == null ? null : byId.get(id);
  }

  /** By id, else by exact name (any case), else by the only name that starts with the text. */
  Rec find(String text) {
    var id = uuid(text);
    if (id != null && byId.containsKey(id)) return byId.get(id);
    Rec prefix = null;
    int hits = 0;
    for (var r : byId.values()) {
      if (r.name.equalsIgnoreCase(text)) return r;
      if (r.name.toLowerCase(java.util.Locale.ROOT).startsWith(text.toLowerCase(java.util.Locale.ROOT))) {
        prefix = r;
        hits++;
      }
    }
    return hits == 1 ? prefix : null;
  }

  boolean nameTaken(String name) {
    for (var r : byId.values()) if (r.name.equalsIgnoreCase(name)) return true;
    return false;
  }

  /** How many hold a rank's seat in a faction. */
  int seated(int f, int rank) {
    int n = 0;
    for (var r : fac[f]) if (r.rank == rank && r.state.seated()) n++;
    return n;
  }

  int count(int f, State s) {
    int n = 0;
    for (var r : fac[f]) if (r.state == s) n++;
    return n;
  }

  /** Writes a line in the chronicle, the oldest forgotten past 200. */
  void log(long now, Chron kind, int faction, String a, String b, int n) {
    chronicle.addLast(new Entry(now, kind, faction, a, b, n));
    while (chronicle.size() > CHRONICLE) chronicle.removeFirst();
    setDirty();
  }

  // ------------------------------------------------------------------ save

  static CompoundTag toTag(NemesisData d) {
    var t = new CompoundTag();
    t.putInt("version", VERSION);
    var rs = new ListTag();
    for (var l : d.fac) for (var r : l) rs.add(r.save());
    t.put("recs", rs);
    var cs = new ListTag();
    for (var e : d.chronicle) cs.add(e.save());
    t.put("chronicle", cs);
    var bs = new ListTag();
    for (var b : d.bonds) bs.add(b.save());
    if (!d.bonds.isEmpty()) t.put("bonds", bs);
    t.putLongArray("lastDay", d.lastDay);
    int s = 0;
    for (int i = 0; i < F; i++) if (d.seeded[i]) s |= 1 << i;
    t.putInt("seeded", s);
    t.putInt("pend", d.pend);
    t.putIntArray("elder", d.elder);
    t.putLongArray("elderAt", d.elderAt);
    t.putLongArray("orphanUntil", d.orphanUntil);
    t.putLongArray("avengeUntil", d.avengeUntil);
    var av = new net.minecraft.nbt.ListTag();
    for (var u : d.avenger) av.add(net.minecraft.nbt.StringTag.valueOf(u == null ? "" : u.toString()));
    t.put("avenger", av);
    t.putLong("seed", d.seed);
    t.putLong("roll", d.roll);
    t.putLong("skew", d.skew);
    return t;
  }

  static NemesisData fromTag(CompoundTag t) {
    var d = new NemesisData();
    if (t.getIntOr("version", 0) != VERSION) return d;
    for (var x : t.getListOrEmpty("recs"))
      if (x instanceof CompoundTag c) {
        var r = Rec.load(c);
        if (!d.byId.containsKey(r.id)) {
          d.byId.put(r.id, r);
          d.fac[r.faction].add(r);
        }
      }
    // rivals that no longer exist are forgotten
    for (var r : d.byId.values()) {
      if (r.rival != null && !d.byId.containsKey(r.rival)) r.rival = null;
      if (r.mentor != null && !d.byId.containsKey(r.mentor)) r.mentor = null;
      if (r.lover != null && !d.byId.containsKey(r.lover)) r.lover = null;
      if (r.kin != null && !d.byId.containsKey(r.kin)) r.kin = null;
      if (r.plot != null && !d.byId.containsKey(r.plot)) r.plot = null;
    }
    for (var x : t.getListOrEmpty("chronicle")) if (x instanceof CompoundTag c && d.chronicle.size() < CHRONICLE) d.chronicle.addLast(Entry.load(c));
    for (var x : t.getListOrEmpty("bonds"))
      if (x instanceof CompoundTag c && d.bonds.size() < BONDS) {
        var b = Bond.load(c);
        // an end of a bond is a person that is still in the book, or a faction
        if (b != null && (d.byId.containsKey(b.a) || factionOf(b.a) >= 0) && (d.byId.containsKey(b.b) || factionOf(b.b) >= 0)) d.bonds.add(b);
      }
    for (var r : d.byId.values()) {
      if (r.vow != null && !d.byId.containsKey(r.vow)) r.vow = null;
      if (r.condemnedBy != null && !d.byId.containsKey(r.condemnedBy)) r.condemnedBy = null;
    }
    long[] ld = t.getLongArray("lastDay").orElse(new long[0]);
    for (int i = 0; i < F && i < ld.length; i++) d.lastDay[i] = ld[i];
    int s = t.getIntOr("seeded", 0);
    for (int i = 0; i < F; i++) d.seeded[i] = (s & (1 << i)) != 0;
    d.pend = t.getIntOr("pend", 0) & ((1 << F) - 1);
    int[] el = t.getIntArray("elder").orElse(new int[0]);
    long[] ea = t.getLongArray("elderAt").orElse(new long[0]);
    for (int i = 0; i < F; i++) {
      d.elder[i] = i < el.length ? Math.clamp(el[i], 0, 5) : 0;
      d.elderAt[i] = i < ea.length ? ea[i] : 0;
    }
    long[] ou = t.getLongArray("orphanUntil").orElse(new long[0]), au = t.getLongArray("avengeUntil").orElse(new long[0]);
    var av = t.getListOrEmpty("avenger");
    for (int i = 0; i < F; i++) {
      d.orphanUntil[i] = i < ou.length ? ou[i] : 0;
      d.avengeUntil[i] = i < au.length ? au[i] : 0;
      var id = i < av.size() ? av.getString(i).orElse("") : "";
      try {
        d.avenger[i] = id.isEmpty() ? null : java.util.UUID.fromString(id);
      } catch (IllegalArgumentException ignored) {
        d.avenger[i] = null;
      }
    }
    d.seed = t.getLongOr("seed", d.seed);
    d.roll = t.getLongOr("roll", 0);
    d.skew = t.getLongOr("skew", 0);
    return d;
  }
}
