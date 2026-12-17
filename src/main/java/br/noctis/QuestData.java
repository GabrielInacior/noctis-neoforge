package br.noctis;

import com.mojang.serialization.Codec;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

/**
 * The quest book of the whole world (docs/DIALOGUE.md sections 2 and 5): one {@link Book} per player, kept by player id and not in
 * the player's own data, so it survives death, clones, logout and a character that never logs in again. Stored with the overworld
 * ({@code noctis:quests}). Everything is server-thread only and bounded: five active and twelve offered quests, fifty finished
 * (the oldest dropped), a log of 200 major and defining decisions (an entry with a ripple still pending is never dropped), 64
 * pending ripples, 1024 flags, and what the dialogue runtime remembers (scenes seen, options already paid for, rumours heard,
 * where an unfinished scene was left, the pinned quest). Every saved field has a default and is clamped on load, so a damaged entry reads as a fresh one and
 * never throws. The engine that changes it is {@link Quests}.
 */
final class QuestData extends SavedData {
  static final int VERSION = 1, ACTIVE = 5, OFFERED = 12, FINISHED = 50, DECISIONS = 200, RIPPLES = 64, FLAGS = 1024, MEMO = 64, BOOKS = 2048, SEEN = 1024, TAKEN = 4096, HEARD = 128, RESUME = 64, CAST = 256;

  /** How much a decision weighs (docs/DIALOGUE.md section 5). Append only: the ordinal is saved. */
  enum Weight {
    MINOR,
    MAJOR,
    DEFINING;

    static Weight of(int i) {
      return i >= 0 && i < values().length ? values()[i] : MINOR;
    }
  }

  /** A major or defining decision of the player, with the day it was made. {@code outcome} is what its ripples caused so far. */
  static final class Decision {
    long seq, time;
    String quest = "", node = "", option = "", outcome = "";
    Weight weight = Weight.MAJOR;

    CompoundTag save() {
      var t = new CompoundTag();
      t.putLong("s", seq);
      t.putLong("t", time);
      t.putString("q", quest);
      t.putString("n", node);
      t.putString("o", option);
      t.putString("r", outcome);
      t.putInt("w", weight.ordinal());
      return t;
    }

    static Decision load(CompoundTag t) {
      var d = new Decision();
      d.seq = t.getLongOr("s", 0);
      d.time = t.getLongOr("t", 0);
      d.quest = Quest.clip(t.getStringOr("q", ""));
      d.node = Quest.clip(t.getStringOr("n", ""));
      d.option = Quest.clip(t.getStringOr("o", ""));
      d.outcome = Quest.clip(t.getStringOr("r", ""));
      d.weight = Weight.of(t.getIntOr("w", 0));
      return d;
    }
  }

  /** A consequence waiting for its day: it fires once, even across a restart. {@code decision} is the seq of the decision that caused it (0 none). */
  static final class Ripple {
    long when, decision;
    String id = "", arg = "";

    Ripple() {}

    Ripple(long when, String id, String arg, long decision) {
      this.when = when;
      this.id = Quest.clip(id);
      this.arg = Quest.clip(arg);
      this.decision = decision;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putLong("w", when);
      t.putLong("d", decision);
      t.putString("i", id);
      t.putString("a", arg);
      return t;
    }

    static Ripple load(CompoundTag t) {
      var r = new Ripple();
      r.when = t.getLongOr("w", 0);
      r.decision = t.getLongOr("d", 0);
      r.id = Quest.clip(t.getStringOr("i", ""));
      r.arg = Quest.clip(t.getStringOr("a", ""));
      return r;
    }
  }

  /** Everything the quest system keeps for one player. */
  static final class Book {
    UUID id = UUID.randomUUID();
    String name = "";
    final List<Quest> quests = new ArrayList<>();
    final ArrayDeque<Decision> decisions = new ArrayDeque<>();
    final List<Ripple> ripples = new ArrayList<>();
    final LinkedHashSet<String> flags = new LinkedHashSet<>();
    /** The conscience axis, -2 Mercy to +2 Ruthless. It moves only through {@link Quests#decide}. */
    int conscience;
    /** The day the quest XP counter belongs to, and the XP quests paid on that day. */
    long xpDay = -1;
    int xpToday;
    /** Template to the time it last paid out (the week of the repeat rule), and to the time it may be offered again. */
    final LinkedHashMap<String, Long> lastDone = new LinkedHashMap<>(), cool = new LinkedHashMap<>();
    long seq, touch;
    /** Dialogue ({@link Dialogue}): scenes that reached an end, options whose effects were applied, rumours heard. */
    final LinkedHashSet<String> seen = new LinkedHashSet<>(), taken = new LinkedHashSet<>(), heard = new LinkedHashSet<>();
    /** An unfinished scene and the node the player left it at. */
    final LinkedHashMap<String, String> resume = new LinkedHashMap<>();
    /** The quest the player pinned to the HUD, as a UUID text, or empty. */
    String pinned = "";

    int count(Quest.State s) {
      int n = 0;
      for (var q : quests) if (q.state == s) n++;
      return n;
    }

    /** ACTIVE and READY quests: what the cap of five counts. */
    int live() {
      int n = 0;
      for (var q : quests) if (q.state.live()) n++;
      return n;
    }

    int finished() {
      int n = 0;
      for (var q : quests) if (q.state.finished()) n++;
      return n;
    }

    Quest find(UUID quest) {
      if (quest == null) return null;
      for (var q : quests) if (q.id.equals(quest)) return q;
      return null;
    }

    /** By id, else by the start of an id (eight characters is plenty), else by the template of the only open quest. */
    Quest find(String text) {
      if (text == null || text.isEmpty()) return null;
      var id = NemesisData.uuid(text);
      if (id != null) return find(id);
      Quest hit = null;
      int hits = 0;
      for (var q : quests) if (q.id.toString().startsWith(text.toLowerCase(java.util.Locale.ROOT))) {
        hit = q;
        hits++;
      }
      if (hits == 1) return hit;
      hit = null;
      hits = 0;
      for (var q : quests) if (q.template.equals(text) && q.state.open()) {
        hit = q;
        hits++;
      }
      return hits == 1 ? hit : null;
    }

    boolean pending(Decision d) {
      for (var r : ripples) if (r.decision == d.seq && d.seq != 0) return true;
      return false;
    }

    Decision decision(long seq) {
      for (var d : decisions) if (d.seq == seq) return d;
      return null;
    }

    /** Is there a decision of this quest ("" for none) at this node? */
    boolean decided(String quest, String node) {
      for (var d : decisions) if (d.node.equals(node) && d.quest.equals(quest)) return true;
      return false;
    }

    /** Is there a decision at this node in any quest? */
    boolean decidedAnywhere(String node) {
      for (var d : decisions) if (d.node.equals(node)) return true;
      return false;
    }

    /** Keeps the log at 200: the oldest entry with no ripple pending goes first. */
    void trimDecisions() {
      while (decisions.size() > DECISIONS) {
        // the oldest ordinary entry first: a defining one is what stops its choice from being made again
        Decision drop = null;
        for (var d : decisions) if (!pending(d) && d.weight != Weight.DEFINING) {
          drop = d;
          break;
        }
        if (drop == null) for (var d : decisions) if (!pending(d)) {
          drop = d;
          break;
        }
        if (drop == null) return;
        decisions.remove(drop);
      }
    }

    /** Keeps fifty finished quests: the oldest resolved goes first, but not one a ripple still needs. */
    void trimFinished() {
      while (finished() > FINISHED) {
        Quest drop = null;
        for (var q : quests) {
          if (!q.state.finished() || needed(q)) continue;
          if (drop == null || q.resolvedAt < drop.resolvedAt) drop = q;
        }
        if (drop == null) return;
        quests.remove(drop);
      }
    }

    private boolean needed(Quest q) {
      for (var r : ripples) if (r.arg.equals(q.id.toString())) return true;
      return false;
    }

    /** Is there anything worth keeping a book for: an open quest, a ripple, a decision, a flag, a conscience. */
    boolean worthKeeping() {
      for (var q : quests) if (q.state.open()) return true;
      return !ripples.isEmpty() || !decisions.isEmpty() || !flags.isEmpty() || conscience != 0 || !seen.isEmpty() || !taken.isEmpty();
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putString("id", id.toString());
      t.putString("name", name);
      var qs = new ListTag();
      for (var q : quests) qs.add(q.save());
      t.put("quests", qs);
      var ds = new ListTag();
      for (var d : decisions) ds.add(d.save());
      t.put("decisions", ds);
      var rs = new ListTag();
      for (var r : ripples) rs.add(r.save());
      t.put("ripples", rs);
      t.put("flags", Quest.strings(flags));
      t.putInt("conscience", conscience);
      t.putLongArray("x", new long[] {xpDay, xpToday, seq, touch});
      t.put("done", memo(lastDone));
      t.put("cool", memo(cool));
      t.put("seen", Quest.strings(seen));
      t.put("taken", Quest.strings(taken));
      t.put("heard", Quest.strings(heard));
      var rm = new ArrayList<String>();
      for (var e : resume.entrySet()) rm.add(e.getKey() + "=" + e.getValue());
      t.put("resume", Quest.strings(rm));
      t.putString("pin", pinned);
      return t;
    }

    private static ListTag memo(Map<String, Long> m) {
      var l = new ListTag();
      for (var e : m.entrySet()) {
        var c = new CompoundTag();
        c.putString("k", e.getKey());
        c.putLong("v", e.getValue());
        l.add(c);
      }
      return l;
    }

    private static void readMemo(CompoundTag t, String key, Map<String, Long> out) {
      for (var x : t.getListOrEmpty(key)) if (x instanceof CompoundTag c && out.size() < MEMO) out.put(Quest.clip(c.getStringOr("k", "")), c.getLongOr("v", 0));
    }

    static Book load(CompoundTag t) {
      var b = new Book();
      var id = NemesisData.uuid(t.getStringOr("id", ""));
      if (id != null) b.id = id;
      b.name = Quest.clip(t.getStringOr("name", ""));
      var seen = new java.util.HashSet<UUID>();
      int act = 0, off = 0, fin = 0;
      for (var x : t.getListOrEmpty("quests"))
        if (x instanceof CompoundTag c) {
          var q = Quest.load(c);
          if (!seen.add(q.id)) continue;
          // the caps hold on load too: a damaged file cannot bring back more than the limits
          if (q.state.live() && ++act > ACTIVE || q.state == Quest.State.OFFERED && ++off > OFFERED || q.state.finished() && ++fin > FINISHED) continue;
          b.quests.add(q);
        }
      for (var x : t.getListOrEmpty("decisions")) if (x instanceof CompoundTag c && b.decisions.size() < DECISIONS) b.decisions.addLast(Decision.load(c));
      for (var x : t.getListOrEmpty("ripples")) if (x instanceof CompoundTag c && b.ripples.size() < RIPPLES) b.ripples.add(Ripple.load(c));
      for (var s : Quest.readStrings(t, "flags", FLAGS)) b.flags.add(s);
      b.conscience = Math.clamp(t.getIntOr("conscience", 0), -2, 2);
      long[] x = t.getLongArray("x").orElse(new long[0]);
      b.xpDay = x.length > 0 ? x[0] : -1;
      b.xpToday = x.length > 1 ? (int) Math.clamp(x[1], 0, 100_000_000) : 0;
      b.seq = x.length > 2 ? Math.max(0, x[2]) : 0;
      b.touch = x.length > 3 ? x[3] : 0;
      for (var d : b.decisions) b.seq = Math.max(b.seq, d.seq);
      readMemo(t, "done", b.lastDone);
      readMemo(t, "cool", b.cool);
      b.seen.addAll(Quest.readStrings(t, "seen", SEEN));
      b.taken.addAll(Quest.readStrings(t, "taken", TAKEN));
      b.heard.addAll(Quest.readStrings(t, "heard", HEARD));
      for (var s : Quest.readStrings(t, "resume", RESUME)) {
        int i = s.indexOf('=');
        if (i > 0) b.resume.put(s.substring(0, i), s.substring(i + 1));
      }
      b.pinned = Quest.clip(t.getStringOr("pin", ""));
      return b;
    }
  }

  // ------------------------------------------------------------------ the world's book

  final Map<UUID, Book> books = new LinkedHashMap<>();
  /** The named characters of the dialogue scripts that a resident of this world has become: character slug to the resident's id. */
  final Map<String, UUID> cast = new LinkedHashMap<>();

  static final Codec<QuestData> CODEC = CompoundTag.CODEC.xmap(QuestData::fromTag, QuestData::toTag);
  static final SavedDataType<QuestData> TYPE = new SavedDataType<>(Identifier.fromNamespaceAndPath("noctis", "quests"), () -> new QuestData(), CODEC);

  static QuestData of(MinecraftServer s) {
    return s.getDataStorage().computeIfAbsent(TYPE);
  }

  Book get(UUID id) {
    return id == null ? null : books.get(id);
  }

  /** The player's book, made when asked for. At 2048 books the quietest one with nothing to keep goes first. */
  Book book(UUID id, String name, long now) {
    var b = books.get(id);
    if (b == null) {
      if (books.size() >= BOOKS) evict();
      b = new Book();
      b.id = id;
      books.put(id, b);
    }
    if (!name.isEmpty()) b.name = Quest.clip(name);
    b.touch = now;
    setDirty();
    return b;
  }

  private void evict() {
    Book pick = null;
    for (var b : books.values()) if (!b.worthKeeping() && (pick == null || b.touch < pick.touch)) pick = b;
    if (pick == null) for (var b : books.values()) if (pick == null || b.touch < pick.touch) pick = b;
    if (pick != null) books.remove(pick.id);
  }

  void reset() {
    books.clear();
    cast.clear();
    setDirty();
  }

  // ------------------------------------------------------------------ save

  static CompoundTag toTag(QuestData d) {
    var t = new CompoundTag();
    t.putInt("version", VERSION);
    var bs = new ListTag();
    for (var b : d.books.values()) bs.add(b.save());
    t.put("books", bs);
    var cs = new CompoundTag();
    for (var e : d.cast.entrySet()) cs.putString(e.getKey(), e.getValue().toString());
    t.put("cast", cs);
    return t;
  }

  static QuestData fromTag(CompoundTag t) {
    var d = new QuestData();
    if (t.getIntOr("version", 0) != VERSION) return d;
    for (var x : t.getListOrEmpty("books"))
      if (x instanceof CompoundTag c && d.books.size() < BOOKS) {
        var b = Book.load(c);
        if (!d.books.containsKey(b.id)) d.books.put(b.id, b);
      }
    t.getCompound("cast").ifPresent(c -> {
      for (var k : c.keySet()) {
        var id = NemesisData.uuid(c.getStringOr(k, ""));
        if (id != null && d.cast.size() < CAST) d.cast.put(Quest.clip(k), id);
      }
    });
    return d;
  }
}
