package br.noctis;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;

/**
 * One quest instance of one player and its state machine (docs/DIALOGUE.md section 2). This class holds data and the pure
 * transitions only: no world, no player, no reward. Every transition is a function that returns whether it changed anything
 * and is idempotent (calling it twice in the same state is a no-op that returns false). The engine that adds the caps, the
 * payments and the lines to the player is {@link Quests}. Every saved field has a default and is clamped on load.
 */
final class Quest {
  static final long DAY = 24000L;
  /** An offer that nobody accepts lapses after three days. */
  static final long OFFER_LIFE = 3 * DAY;
  static final int MAX_OBJECTIVES = 8, MAX_PARAMS = 32, MAX_CHOICES = 16, MAX_FLAGS = 16, MAX_ITEMS = 6, MAX_LINES = 8, VALUE = 96;

  enum State {
    OFFERED,
    ACTIVE,
    READY,
    COMPLETED,
    FAILED,
    EXPIRED,
    ABANDONED;

    static State of(int i) {
      return i >= 0 && i < values().length ? values()[i] : OFFERED;
    }

    /** Still going: the cap of five counts ACTIVE and READY, the cap of twelve counts OFFERED. */
    boolean open() {
      return ordinal() <= READY.ordinal();
    }

    boolean live() {
      return this == ACTIVE || this == READY;
    }

    boolean finished() {
      return ordinal() >= COMPLETED.ordinal();
    }
  }

  /** What an objective waits for. Append only: the ordinal is saved. */
  enum Kind {
    KILL_MOB,
    KILL_NEMESIS,
    DELIVER_ITEM,
    FETCH_ITEM,
    REACH_PLACE,
    TALK_TO,
    ESCORT,
    PROTECT,
    SURVIVE,
    OBSERVE,
    SABOTAGE,
    FEED,
    BREW,
    CRAFT,
    CHOOSE;

    static Kind of(int i) {
      return values()[Math.floorMod(i, values().length)];
    }
  }

  // ------------------------------------------------------------------ objective

  static final class Objective {
    Kind kind = Kind.KILL_MOB;
    /** What it needs: an entity type or "#tag" or "faction:N" (kills), an item id, a Nemesis id, a node id, a faction number (PROTECT). */
    String key = "";
    /** The NPC it concerns (hand over to, talk to, escort): a UUID text or empty. */
    String npc = "";
    /** Where: a dimension id (empty means anywhere), a packed block position and a radius in blocks (0 means no place). */
    String dim = "";
    long pos;
    int radius;
    int goal = 1, progress, stage;
    boolean optional, consume;

    static Objective of(Kind kind) {
      var o = new Objective();
      o.kind = kind;
      return o;
    }

    Objective key(String k) {
      key = clip(k);
      return this;
    }

    Objective npc(UUID id) {
      npc = id == null ? "" : id.toString();
      return this;
    }

    Objective goal(int n) {
      goal = Math.clamp(n, 1, 1_000_000);
      return this;
    }

    Objective stage(int n) {
      stage = Math.clamp(n, 0, MAX_OBJECTIVES);
      return this;
    }

    Objective at(String dimension, int x, int y, int z, int r) {
      dim = clip(dimension);
      pos = net.minecraft.core.BlockPos.asLong(x, y, z);
      radius = Math.clamp(r, 0, 4096);
      return this;
    }

    Objective optional() {
      optional = true;
      return this;
    }

    Objective consume() {
      consume = true;
      return this;
    }

    boolean done() {
      return progress >= goal;
    }

    int x() {
      return net.minecraft.core.BlockPos.getX(pos);
    }

    int y() {
      return net.minecraft.core.BlockPos.getY(pos);
    }

    int z() {
      return net.minecraft.core.BlockPos.getZ(pos);
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putInt("k", kind.ordinal());
      t.putString("key", key);
      t.putString("npc", npc);
      t.putString("dim", dim);
      t.putLong("pos", pos);
      t.putIntArray("v", new int[] {radius, goal, progress, stage, optional ? 1 : 0, consume ? 1 : 0});
      return t;
    }

    static Objective load(CompoundTag t) {
      var o = new Objective();
      o.kind = Kind.of(t.getIntOr("k", 0));
      o.key = clip(t.getStringOr("key", ""));
      o.npc = clip(t.getStringOr("npc", ""));
      o.dim = clip(t.getStringOr("dim", ""));
      o.pos = t.getLongOr("pos", 0);
      int[] v = t.getIntArray("v").orElse(new int[0]);
      o.radius = Math.clamp(Quest.at(v, 0, 0), 0, 4096);
      o.goal = Math.clamp(Quest.at(v, 1, 1), 1, 1_000_000);
      o.progress = Math.clamp(Quest.at(v, 2, 0), 0, o.goal);
      o.stage = Math.clamp(Quest.at(v, 3, 0), 0, MAX_OBJECTIVES);
      o.optional = Quest.at(v, 4, 0) == 1;
      o.consume = Quest.at(v, 5, 0) == 1;
      return o;
    }
  }

  // ------------------------------------------------------------------ reward plan

  /** What the quest pays, computed when it is offered and shown before it is accepted. */
  static final class Plan {
    int xp, silver, boost;
    /** (faction, delta) pairs. */
    final List<int[]> esteem = new ArrayList<>(), grudge = new ArrayList<>();
    /** "item id*count" entries. */
    final List<String> items = new ArrayList<>();
    String art = "";
    final List<String> unlocks = new ArrayList<>();

    Plan esteem(int faction, int delta) {
      if (faction >= 0 && faction < WorldBrain.F && delta != 0 && esteem.size() < MAX_LINES) esteem.add(new int[] {faction, delta});
      return this;
    }

    Plan grudge(int faction, int delta) {
      if (faction >= 0 && faction < WorldBrain.F && delta != 0 && grudge.size() < MAX_LINES) grudge.add(new int[] {faction, delta});
      return this;
    }

    Plan item(String id, int count) {
      if (items.size() < MAX_ITEMS && count > 0) items.add(clip(id) + "*" + count);
      return this;
    }

    CompoundTag save() {
      var t = new CompoundTag();
      t.putIntArray("v", new int[] {xp, silver, boost});
      var e = new ArrayList<Integer>();
      for (var p : esteem) {
        e.add(p[0]);
        e.add(p[1]);
      }
      t.putIntArray("e", e.stream().mapToInt(i -> i).toArray());
      var g = new ArrayList<Integer>();
      for (var p : grudge) {
        g.add(p[0]);
        g.add(p[1]);
      }
      t.putIntArray("g", g.stream().mapToInt(i -> i).toArray());
      t.put("items", strings(items));
      t.putString("art", art);
      t.put("unlocks", strings(unlocks));
      return t;
    }

    static Plan load(CompoundTag t) {
      var p = new Plan();
      int[] v = t.getIntArray("v").orElse(new int[0]);
      p.xp = Math.clamp(Quest.at(v, 0, 0), 0, 10_000_000);
      p.silver = Math.clamp(Quest.at(v, 1, 0), 0, 4096);
      p.boost = Math.clamp(Quest.at(v, 2, 0), 0, 100);
      int[] e = t.getIntArray("e").orElse(new int[0]);
      for (int i = 0; i + 1 < e.length; i += 2) p.esteem(e[i], Math.clamp(e[i + 1], -100, 100));
      int[] g = t.getIntArray("g").orElse(new int[0]);
      for (int i = 0; i + 1 < g.length; i += 2) p.grudge(g[i], Math.clamp(g[i + 1], -100, 100));
      for (var s : readStrings(t, "items", MAX_ITEMS)) p.items.add(s);
      p.art = clip(t.getStringOr("art", ""));
      for (var s : readStrings(t, "unlocks", MAX_LINES)) p.unlocks.add(s);
      return p;
    }
  }

  // ------------------------------------------------------------------ the instance

  UUID id = UUID.randomUUID();
  String template = "";
  int tier = 1;
  UUID giver, settlement;
  int faction = -1;
  State state = State.OFFERED;
  /** The stage being worked on: the lowest stage that still has a required objective open. */
  int stage;
  /** Days the player has once it is accepted (0 means no deadline). */
  int days;
  /** An estimate of the power of what the quest asks the player to face, on the scale of {@link Nemesis#power}. */
  int power;
  final List<Objective> objectives = new ArrayList<>();
  final Map<String, String> params = new LinkedHashMap<>();
  /** "node:option" of the decisions made inside this quest. */
  final List<String> choices = new ArrayList<>();
  final Set<String> flags = new LinkedHashSet<>();
  long deadline, offeredAt, acceptedAt, resolvedAt;
  Plan plan = new Plan();
  /** Resolved by the world and not by the player; paid at half. */
  boolean byWorld, partial, paid;
  /** A short code of how it ended ("deadline", "declined", "target_dead", "giver_dead", ...). */
  String why = "";

  boolean isOpen() {
    return state.open();
  }

  String param(String k) {
    return params.getOrDefault(k, "");
  }

  void param(String k, String v) {
    if (params.containsKey(k) || params.size() < MAX_PARAMS) params.put(clip(k), clipParam(k, v));
  }

  /** The list of the foes of a siege wave is the one value longer than {@link #VALUE}: several ids of 36 characters. */
  static String clipParam(String k, String v) {
    return "foes".equals(k) && v != null ? v.length() > 800 ? v.substring(0, 800) : v : clip(v);
  }

  UUID paramId(String k) {
    return NemesisData.uuid(param(k));
  }

  // ---- stages

  int lastStage() {
    int s = 0;
    for (var o : objectives) s = Math.max(s, o.stage);
    return s;
  }

  /** Recomputes the stage: the lowest one with a required objective not yet done, else the last. Returns whether it changed. */
  boolean refreshStage() {
    int s = Integer.MAX_VALUE;
    for (var o : objectives) if (!o.optional && !o.done()) s = Math.min(s, o.stage);
    if (s == Integer.MAX_VALUE) s = lastStage();
    boolean changed = s != stage;
    stage = s;
    return changed;
  }

  /** Is the objective one that can progress now: the quest is active, it is in the current stage and not yet done. */
  boolean listens(Objective o) {
    return state == State.ACTIVE && o.stage == stage && !o.done();
  }

  boolean allDone() {
    for (var o : objectives) if (!o.optional && !o.done()) return false;
    return !objectives.isEmpty();
  }

  /** Adds progress to an objective that listens. Returns whether it changed anything. */
  boolean bump(Objective o, int by) {
    if (by <= 0 || !listens(o)) return false;
    o.progress = Math.min(o.goal, o.progress + by);
    refreshStage();
    return true;
  }

  // ---- transitions (each returns whether it changed the state; each is a no-op in any other state)

  /** OFFERED to ACTIVE. The deadline starts now. */
  boolean accept(long now) {
    if (state != State.OFFERED) return false;
    state = State.ACTIVE;
    acceptedAt = now;
    deadline = days > 0 ? now + days * DAY : 0;
    refreshStage();
    ready(now);
    return true;
  }

  /** OFFERED to EXPIRED: the player said no. */
  boolean decline(long now) {
    return end(State.OFFERED, State.EXPIRED, now, "declined", false);
  }

  /** OFFERED to EXPIRED: nobody accepted it in three days. */
  boolean lapseOffer(long now) {
    if (state != State.OFFERED || now - offeredAt < OFFER_LIFE) return false;
    return end(State.OFFERED, State.EXPIRED, now, "lapsed", false);
  }

  /** ACTIVE or READY to EXPIRED: the deadline passed. */
  boolean lapseDeadline(long now) {
    if (!state.live() || deadline <= 0 || now < deadline) return false;
    return end(state, State.EXPIRED, now, "deadline", false);
  }

  /** ACTIVE to READY when every required objective is done. */
  boolean ready(long now) {
    if (state != State.ACTIVE || !allDone()) return false;
    state = State.READY;
    return true;
  }

  /** READY back to ACTIVE: something an objective counted is gone (an item that was given away). */
  boolean reopen() {
    if (state != State.READY) return false;
    state = State.ACTIVE;
    refreshStage();
    return true;
  }

  /** READY to COMPLETED: the player turned it in. Pays at full. */
  boolean turnIn(long now) {
    if (state != State.READY) return false;
    return end(State.READY, State.COMPLETED, now, "turned_in", false);
  }

  /** ACTIVE or READY to ABANDONED. */
  boolean abandon(long now) {
    if (!state.live()) return false;
    return end(state, State.ABANDONED, now, "abandoned", false);
  }

  /** ACTIVE or READY to FAILED. */
  boolean fail(long now, String reason, boolean world) {
    if (!state.live()) return false;
    return end(state, State.FAILED, now, reason, world);
  }

  /** ACTIVE or READY to COMPLETED with partial credit (the world finished what the player was asked to do). */
  boolean completePartial(long now, String reason) {
    if (!state.live()) return false;
    if (!end(state, State.COMPLETED, now, reason, true)) return false;
    partial = true;
    return true;
  }

  /** OFFERED to EXPIRED because the world closed the offer. */
  boolean withdraw(long now, String reason) {
    return end(State.OFFERED, State.EXPIRED, now, reason, true);
  }

  /** An operator's completion: every required objective is filled and the quest completes at full pay. */
  boolean force(long now) {
    if (!state.live()) return false;
    for (var o : objectives) if (!o.optional) o.progress = o.goal;
    refreshStage();
    state = State.COMPLETED;
    resolvedAt = now;
    why = "operator";
    return true;
  }

  private boolean end(State from, State to, long now, String reason, boolean world) {
    if (state != from) return false;
    state = to;
    resolvedAt = now;
    why = clip(reason);
    byWorld = world;
    return true;
  }

  // ------------------------------------------------------------------ save

  CompoundTag save() {
    var t = new CompoundTag();
    t.putString("id", id.toString());
    t.putString("tpl", template);
    if (giver != null) t.putString("giver", giver.toString());
    if (settlement != null) t.putString("town", settlement.toString());
    t.putIntArray("v", new int[] {tier, faction, state.ordinal(), stage, days, power, byWorld ? 1 : 0, partial ? 1 : 0, paid ? 1 : 0});
    t.putLongArray("t", new long[] {deadline, offeredAt, acceptedAt, resolvedAt});
    t.putString("why", why);
    var os = new ListTag();
    for (var o : objectives) os.add(o.save());
    t.put("obj", os);
    var ps = new ListTag();
    for (var e : params.entrySet()) {
      var c = new CompoundTag();
      c.putString("k", e.getKey());
      c.putString("v", e.getValue());
      ps.add(c);
    }
    t.put("params", ps);
    t.put("choices", strings(choices));
    t.put("flags", strings(flags));
    t.put("plan", plan.save());
    return t;
  }

  static Quest load(CompoundTag t) {
    var q = new Quest();
    var id = NemesisData.uuid(t.getStringOr("id", ""));
    if (id != null) q.id = id;
    q.template = clip(t.getStringOr("tpl", ""));
    q.giver = NemesisData.uuid(t.getStringOr("giver", ""));
    q.settlement = NemesisData.uuid(t.getStringOr("town", ""));
    int[] v = t.getIntArray("v").orElse(new int[0]);
    q.tier = Math.clamp(Quest.at(v, 0, 1), 1, 5);
    q.faction = Math.clamp(Quest.at(v, 1, -1), -1, WorldBrain.F - 1);
    q.state = State.of(at(v, 2, 0));
    q.stage = Math.clamp(Quest.at(v, 3, 0), 0, MAX_OBJECTIVES);
    q.days = Math.clamp(at(v, 4, 0), 0, 365);
    q.power = Math.clamp(at(v, 5, 0), 0, 100_000);
    q.byWorld = at(v, 6, 0) == 1;
    q.partial = at(v, 7, 0) == 1;
    q.paid = at(v, 8, 0) == 1;
    long[] l = t.getLongArray("t").orElse(new long[0]);
    q.deadline = l.length > 0 ? Math.max(0, l[0]) : 0;
    q.offeredAt = l.length > 1 ? l[1] : 0;
    q.acceptedAt = l.length > 2 ? l[2] : 0;
    q.resolvedAt = l.length > 3 ? l[3] : 0;
    q.why = clip(t.getStringOr("why", ""));
    for (var x : t.getListOrEmpty("obj")) if (x instanceof CompoundTag c && q.objectives.size() < MAX_OBJECTIVES) q.objectives.add(Objective.load(c));
    for (var x : t.getListOrEmpty("params")) if (x instanceof CompoundTag c && q.params.size() < MAX_PARAMS) q.params.put(clip(c.getStringOr("k", "")), clipParam(c.getStringOr("k", ""), c.getStringOr("v", "")));
    for (var s : readStrings(t, "choices", MAX_CHOICES)) q.choices.add(s);
    for (var s : readStrings(t, "flags", MAX_FLAGS)) q.flags.add(s);
    t.getCompound("plan").ifPresent(c -> q.plan = Plan.load(c));
    q.refreshStage();
    return q;
  }

  // ------------------------------------------------------------------ helpers

  static String clip(String s) {
    return s == null ? "" : s.length() > VALUE ? s.substring(0, VALUE) : s;
  }

  static ListTag strings(Iterable<String> in) {
    var l = new ListTag();
    for (var s : in) l.add(net.minecraft.nbt.StringTag.valueOf(s));
    return l;
  }

  static List<String> readStrings(CompoundTag t, String key, int max) {
    var out = new ArrayList<String>();
    for (var x : t.getListOrEmpty(key)) if (out.size() < max && x instanceof net.minecraft.nbt.StringTag s) out.add(clip(s.value()));
    return out;
  }

  static int at(int[] v, int i, int def) {
    return i < v.length ? v[i] : def;
  }
}
