package br.noctis;

import static br.noctis.NemesisTest.DAY;
import static br.noctis.NemesisTest.OTHER;
import static br.noctis.NemesisTest.PLAYER;
import static br.noctis.NemesisTest.check;
import static br.noctis.NemesisTest.dice;
import static br.noctis.NemesisTest.world;

import br.noctis.NemesisArc.Type;
import br.noctis.NemesisBonds.Rel;
import br.noctis.NemesisData.Beat;
import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import br.noctis.NemesisEncounters.Ctx;
import br.noctis.NemesisEncounters.Kind;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;

/**
 * The depth round of the Nemesis (docs/NEMESIS.md, "Depth round"): the relations graph, the temperaments and what they learn, the fate of a
 * spared enemy, the oath of the ones who lose somebody, the lives written beat by beat, and the sizes that stay bounded over a year. Pure
 * blocks on private books, fixed seeds; the results join the counters of {@link NemesisTest}.
 */
final class NemesisDepthTest {
  private NemesisDepthTest() {}

  static void run(GameTestHelper test, ServerPlayer unused) {
    int before = NemesisTest.FAILED.size();
    try {
      Nemesis.enabledOverride = true;
      Nemesis.speedOverride = 1.0;
      Nemesis.capOverride = null;
      Nemesis.skirmishes = true;
      saveKeys();
      graph();
      archetypes();
      fairness();
      learning();
      fate();
      oath();
      grief();
      betrayal();
      histories();
      weights();
      recall();
      bodies(test);
      plateau();
    } catch (RuntimeException e) {
      check(false, "The Nemesis depth test threw " + e);
      NemesisTest.LOG.error("[NemesisDepthTest] exception", e);
    } finally {
      Nemesis.enabledOverride = null;
      Nemesis.speedOverride = null;
      Nemesis.capOverride = null;
      Nemesis.skirmishes = true;
      NemesisLines.forget();
      NemesisLife.enabled = true;
    }
    int failed = NemesisTest.FAILED.size() - before;
    NemesisTest.LOG.info("[NemesisDepthTest] {} failed", failed);
    test.assertTrue(failed == 0, failed + " Nemesis depth checks failed, first: " + (failed == 0 ? "" : NemesisTest.FAILED.get(before)));
  }

  // ------------------------------------------------------------------ helpers

  static Rec ofType(NemesisData d, Type t, int minRank) {
    for (int f = 0; f < NemesisData.F; f++) for (var r : d.fac[f]) if (r.rank >= minRank && r.state == State.ALIVE && NemesisArc.of(r) == t) return r;
    return null;
  }

  static String signature(NemesisData d) {
    var sb = new StringBuilder();
    var rows = new ArrayList<String>();
    for (var b : d.bonds) {
      var x = d.get(b.a);
      var y = d.get(b.b);
      rows.add(b.kind + ":" + (x == null ? "?" : x.name) + ">" + (y == null ? "?" : y.name) + ":" + b.w);
    }
    java.util.Collections.sort(rows);
    for (var s : rows) sb.append(s).append('|');
    return sb.toString();
  }

  /** The invariants of the relations graph: bounded, no self edges, no dangling ends, no duplicates, the per-person caps. */
  static void graphOk(NemesisData d, String label) {
    check(d.bonds.size() <= NemesisData.BONDS, label + ": the graph is bounded (" + d.bonds.size() + ")");
    var ends = new HashSet<String>();
    var count = new java.util.HashMap<String, Integer>();
    boolean selfEdge = false, dangling = false, dup = false, unstored = false;
    for (var b : d.bonds) {
      if (b.a.equals(b.b)) selfEdge = true;
      if (!b.kind.stored) unstored = true;
      if (d.get(b.a) == null && NemesisData.factionOf(b.a) < 0 || d.get(b.b) == null && NemesisData.factionOf(b.b) < 0) dangling = true;
      var key = b.kind == Rel.ALLY && b.a.compareTo(b.b) > 0 ? b.kind + ":" + b.b + ":" + b.a : b.kind + ":" + b.a + ":" + b.b;
      if (!ends.add(key)) dup = true;
      count.merge(b.kind + ":" + b.a, 1, Integer::sum);
      if (b.kind == Rel.ALLY) count.merge(b.kind + ":" + b.b, 1, Integer::sum);
    }
    check(!selfEdge && !unstored, label + ": no edge to itself, only stored kinds are stored");
    check(!dangling, label + ": no edge has an end that is not in the book");
    check(!dup, label + ": an edge is in the book once");
    boolean capped = true;
    for (var e : count.entrySet()) {
      int cap = e.getKey().startsWith("ALLY") ? NemesisBonds.MAX_ALLIES : e.getKey().startsWith("HATE") ? NemesisBonds.MAX_HATES : e.getKey().startsWith("DEBT") ? NemesisBonds.MAX_DEBTS : 4;
      if (e.getValue() > cap) capped = false;
    }
    check(capped, label + ": nobody is over the limit of a kind of tie");
    var all = new ArrayList<Rec>();
    for (var l : d.fac) all.addAll(l);
    var edges = NemesisBonds.edges(d, all);
    var seen = new HashSet<String>();
    boolean once = true;
    for (var e : edges) {
      boolean sym = e.kind() == Rel.KIN || e.kind() == Rel.LOVER || e.kind() == Rel.RIVAL || e.kind() == Rel.ALLY;
      var key = e.kind() + ":" + (sym && e.a().compareTo(e.b()) > 0 ? e.b() + ":" + e.a() : e.a() + ":" + e.b());
      if (!seen.add(key)) once = false;
    }
    check(once, label + ": the edges read from the book are each listed once");
  }

  // ------------------------------------------------------------------ what is saved

  /** The old record wrote the time it was summoned and its scar mask under one key: a turned Nemesis grew phantom scars on load. */
  static void saveKeys() {
    var d = world(301);
    var r = d.fac[0].getFirst();
    var o = d.fac[0].get(1);
    r.summoned = 987654321L;
    r.scarMask = 0b10110;
    r.habit[2] = 17;
    r.habit[6] = 3;
    r.counters = 0b01_00_10;
    r.marks = 3;
    r.fate = NemesisFate.PENDING;
    r.fateAt = 555;
    r.fateWho = PLAYER;
    r.avenges = OTHER;
    r.avengeBy = 777;
    r.lootName = "Silver Ring";
    r.ret = true;
    r.ghost = true;
    r.adaptedAt = 99;
    r.opinion[3] = -40;
    Nemesis.note(r, Beat.SPARED, 4 * DAY, PLAYER, "Ayla", 2);
    var q = new NemesisData.Quote();
    q.day = 5;
    q.who = PLAYER;
    q.key = "noctis.nem.house.gloat.1";
    q.note = "a bell";
    q.friend = "Odo";
    r.quotes.addLast(q);
    NemesisBonds.tie(d, r.id, o.id, Rel.HATE, 66, 6 * DAY);
    var e = NemesisData.fromTag(NemesisData.toTag(d));
    var s = e.get(r.id);
    check(s != null && s.summoned == 987654321L && s.scarMask == 0b10110, "The time it was summoned and its scars are saved apart");
    check(s != null && s.habit[2] == 17 && s.habit[6] == 3 && s.counters == 0b01_00_10 && s.marks == 3, "What it learned and the marks it wears survive a reload");
    check(s != null && s.fate == NemesisFate.PENDING && s.fateAt == 555 && PLAYER.equals(s.fateWho) && OTHER.equals(s.avenges) && s.avengeBy == 777, "A pending mercy and an oath survive a reload");
    check(s != null && "Silver Ring".equals(s.lootName) && s.ret && s.ghost && s.adaptedAt == 99 && s.opinion[3] == -40, "Loot, return, ghost and opinions survive a reload");
    check(s != null && s.hist.getLast().kind == Beat.SPARED && "Ayla".equals(s.hist.getLast().a) && s.hist.getLast().n == 2 && PLAYER.equals(s.hist.getLast().who), "The life written so far survives a reload");
    check(s != null && s.quotes.size() == 1 && "a bell".equals(s.quotes.getFirst().note) && "Odo".equals(s.quotes.getFirst().friend), "A kept quote survives a reload");
    check(e.bonds.size() == 1 && e.bonds.getFirst().kind == Rel.HATE && e.bonds.getFirst().w == 66, "The graph survives a reload");
    check(signature(e).equals(signature(d)), "The graph reads the same after a reload");
    // an edge whose end is gone is dropped, a derived kind is never stored
    var bad = NemesisData.toTag(d);
    var list = bad.getListOrEmpty("bonds");
    var ghost = new NemesisData.Bond(r.id, UUID.randomUUID(), Rel.HATE, 50, 0).save();
    var derived = new NemesisData.Bond(r.id, o.id, Rel.HOME, 50, 0).save();
    list.add(ghost);
    list.add(derived);
    var f = NemesisData.fromTag(bad);
    check(f.bonds.size() == 1, "An edge to somebody who is not in the book, or of a derived kind, is dropped on load: " + f.bonds.size());
  }

  // ------------------------------------------------------------------ the graph

  static void graph() {
    int allies = 0, hates = 0, betrayed = 0, debts = 0;
    String last = "";
    for (long seed : new long[] {211, 212, 213}) {
      var d = world(seed);
      var rng = dice(seed);
      for (int day = 1; day <= 150; day++) {
        for (int f = 0; f < NemesisData.F; f++) Nemesis.dailyTick(d, f, day, day * DAY);
        if (day % 3 == 0) {
          var live = new ArrayList<Rec>();
          for (var r : d.fac[rng.nextInt(NemesisData.F)]) if (r.state == State.ALIVE && r.rank >= 2) live.add(r);
          if (!live.isEmpty()) {
            var v = live.get(rng.nextInt(live.size()));
            if (rng.nextBoolean()) Nemesis.playerKilled(d, v, v.faction, PLAYER, "Aldric", day * DAY, 1, 0);
            else Nemesis.kill(d, v, day * DAY, 3, live.get(rng.nextInt(live.size())).name);
          }
        }
        if (day % 30 == 0) graphOk(d, "seed " + seed + " day " + day);
      }
      for (var b : d.bonds) switch (b.kind) {
        case ALLY -> allies++;
        case HATE -> hates++;
        case BETRAYED -> betrayed++;
        case DEBT -> debts++;
        default -> {}
      }
      var back = NemesisData.fromTag(NemesisData.toTag(d));
      check(signature(back).equals(signature(d)), "Seed " + seed + ": the graph is the same after a save and a load");
      last = signature(d);
    }
    NemesisTest.LOG.info("[NemesisDepthTest] graph after 150 days x3 seeds: {} allies, {} hates, {} betrayals, {} debts", allies, hates, betrayed, debts);
    check(allies + hates > 0, "Friendships and hatreds form in a hundred and fifty days: " + allies + " " + hates);
    // the same seed gives the same graph
    var d = world(213);
    var rng = dice(213);
    for (int day = 1; day <= 150; day++) {
      for (int f = 0; f < NemesisData.F; f++) Nemesis.dailyTick(d, f, day, day * DAY);
      if (day % 3 == 0) {
        var live = new ArrayList<Rec>();
        for (var r : d.fac[rng.nextInt(NemesisData.F)]) if (r.state == State.ALIVE && r.rank >= 2) live.add(r);
        if (!live.isEmpty()) {
          var v = live.get(rng.nextInt(live.size()));
          if (rng.nextBoolean()) Nemesis.playerKilled(d, v, v.faction, PLAYER, "Aldric", day * DAY, 1, 0);
          else Nemesis.kill(d, v, day * DAY, 3, live.get(rng.nextInt(live.size())).name);
        }
      }
    }
    check(signature(d).equals(last), "The graph is deterministic for a seed");
    // tie caps and the global cap
    var c = world(214);
    var a = c.fac[0].getFirst();
    int made = 0;
    for (int i = 0; i < 12; i++) {
      var x = c.fac[1 + i % 8].get(i);
      if (NemesisBonds.tie(c, a.id, x.id, Rel.HATE, 30 + i, DAY) != null) made++;
    }
    check(made == NemesisBonds.MAX_HATES, "A person hates at most " + NemesisBonds.MAX_HATES + " others: " + made);
    check(NemesisBonds.tie(c, a.id, a.id, Rel.HATE, 50, DAY) == null && NemesisBonds.tie(c, a.id, c.fac[3].getFirst().id, Rel.KIN, 50, DAY) == null, "A tie to oneself, or of a derived kind, is refused");
    int fill = 0;
    for (var l : c.fac) for (var x : l) for (var y : l) {
      if (x != y && c.bonds.size() < NemesisData.BONDS + 40) NemesisBonds.tie(c, x.id, y.id, Rel.DEBT, 20, DAY);
      fill++;
    }
    check(c.bonds.size() <= NemesisData.BONDS, "The graph never grows past " + NemesisData.BONDS + ": " + c.bonds.size() + " (" + fill + " tries)");
    var all = new ArrayList<Rec>();
    for (var l : c.fac) all.addAll(l);
    check(NemesisBonds.edges(c, all).size() >= c.bonds.size(), "Every stored tie can be read as an edge");
  }

  // ------------------------------------------------------------------ the temperaments

  static void archetypes() {
    var seen = new EnumMap<Type, Integer>(Type.class);
    var perBloc = new int[3][Type.values().length];
    int total = 0;
    boolean stable = true;
    for (long seed : new long[] {401, 402, 403, 404, 405}) {
      var d = world(seed);
      for (var r : d.byId.values()) {
        var t = NemesisArc.of(r);
        if (t != NemesisArc.of(r)) stable = false;
        seen.merge(t, 1, Integer::sum);
        perBloc[r.bloc()][t.ordinal()]++;
        total++;
      }
    }
    check(stable, "A temperament is the same on every call");
    for (var t : Type.values()) check(seen.getOrDefault(t, 0) > 0, "The temperament " + t + " appears in the world");
    for (int b = 0; b < 3; b++) {
      int kinds = 0;
      for (int c : perBloc[b]) if (c > 0) kinds++;
      check(kinds >= 6, "Each pact has at least six of the seven temperaments (bloc " + b + ": " + kinds + ")");
    }
    int top = 0;
    for (int c : seen.values()) top = Math.max(top, c);
    check(top * 100 < total * 35, "No temperament is more than a third of the world: " + seen);
    NemesisTest.LOG.info("[NemesisDepthTest] temperaments over {} Nemeses: {}", total, seen);
    check(NemesisArc.hunts(ofType(world(401), Type.ZEALOT, 1), NemesisArc.hated(ofType(world(401), Type.ZEALOT, 1))), "A zealot hunts the pact its own pact hates");
    var b = world(401);
    var z = ofType(b, Type.ZEALOT, 1);
    var other = ofType(b, Type.DUELIST, 1);
    check(z != null && other != null && !NemesisArc.hunts(other, NemesisArc.hated(z)), "Only zealots hunt a pact");
    check(NemesisArc.outgoing(z, NemesisArc.hated(z), false) == 1.10f && NemesisArc.outgoing(z, 0, false) == 1f, "A zealot hits the pact it hunts a tenth harder, and nobody else");
    var berserker = ofType(b, Type.BERSERKER, 1);
    check(berserker != null && NemesisArc.outgoing(berserker, 0, true) == 1.20f && NemesisArc.taken(berserker, true) == 1.15f && NemesisArc.taken(berserker, false) == 1f, "A berserker in its frenzy hits a fifth harder and guards a seventh less");
    check(NemesisArc.outgoing(other, 0, true) == 1f && NemesisArc.taken(other, true) == 1f, "Nobody else has a frenzy");
  }

  // ------------------------------------------------------------------ what is never allowed

  static void fairness() {
    var d = world(411);
    var n = d.fac[0].getFirst();
    // the factor on a blow is never below 0.7, whatever it has learned, whoever strikes
    n.counters = 0;
    for (int c = 0; c < NemesisArc.CLASSES; c++) n.counters |= 3 << 2 * c;
    float worst = 1;
    for (int cls = 0; cls < NemesisArc.CLASSES; cls++) for (int lvl = 0; lvl <= 80; lvl++) worst = Math.min(worst, NemesisArc.resist(n, cls, lvl));
    check(worst >= .7f - 1e-6f, "No counter takes more than three tenths off a blow: " + worst);
    check(NemesisArc.resist(n, NemesisArc.SWORD, 5) == 1f && NemesisArc.resist(n, NemesisArc.SWORD, 9) == 1f, "Below Blood Level 10 nothing it has learned bites");
    check(NemesisArc.resist(n, NemesisArc.SWORD, 12) == .9f && NemesisArc.resist(n, NemesisArc.SWORD, 25) == .8f && NemesisArc.resist(n, NemesisArc.SWORD, 40) >= .7f - 1e-6f, "A player's level opens the counters one by one");
    // hammer every class for two hundred days: never more than four levels in all, never more than three in one, always some class left open
    var rng = dice(411);
    int worstTotal = 0, minOpen = 7;
    n.counters = 0;
    for (int day = 1; day <= 200; day++) {
      for (int k = 0; k < 40; k++) NemesisArc.learn(n, rng.nextInt(day < 100 ? 3 : 7));
      NemesisArc.adapt(d, n, day * DAY, false);
      int open = 0;
      for (int c = 0; c < NemesisArc.CLASSES; c++) {
        check(NemesisArc.level(n, c) <= NemesisArc.MAX_LEVEL, "A class is never above level 3");
        if (NemesisArc.level(n, c) == 0) open++;
      }
      worstTotal = Math.max(worstTotal, NemesisArc.total(n));
      minOpen = Math.min(minOpen, open);
    }
    check(worstTotal <= NemesisArc.MAX_TOTAL, "Never more than four levels of counters in all: " + worstTotal);
    check(minOpen >= 3, "At least three kinds of blow always go through untouched: " + minOpen);
    check(NemesisArc.speed(n) >= .92f, "Plating costs a Nemesis at most a twelfth of its speed");
    for (int c = 0; c < NemesisArc.CLASSES; c++) check(n.habit[c] <= NemesisArc.HABIT_CAP, "The habit is capped");
    // a player who stops using a kind of blow is forgotten
    for (int day = 201; day <= 600; day++) NemesisArc.adapt(d, n, day * DAY, false);
    check(NemesisArc.total(n) == 0, "A habit that is not fed fades and the counters with it: " + NemesisArc.total(n));
  }

  static void learning() {
    var d = world(421);
    var n = d.fac[2].getFirst();
    check(NemesisArc.classify(true, false, false, "sword") == NemesisArc.ARTS && NemesisArc.classify(false, true, false, "sword") == NemesisArc.FIRE && NemesisArc.classify(false, false, true, "sword") == NemesisArc.BOW, "A blow is told apart: arts, fire, arrows");
    check(NemesisArc.classify(false, false, false, "silver") == NemesisArc.SILVER && NemesisArc.classify(false, false, false, "axe") == NemesisArc.AXE && NemesisArc.classify(false, false, false, "bare") == NemesisArc.BARE && NemesisArc.classify(false, false, false, "sword") == NemesisArc.SWORD, "A blow is told apart: silver, axes, hands, blades");
    for (int i = 0; i < NemesisArc.EVIDENCE - 1; i++) NemesisArc.learn(n, NemesisArc.SWORD);
    check(NemesisArc.adapt(d, n, 10 * DAY, true) == -1 && NemesisArc.level(n, NemesisArc.SWORD) == 0, "A few blows teach it nothing: it needs evidence");
    for (int i = 0; i < 12; i++) NemesisArc.learn(n, NemesisArc.SWORD);
    int changed = NemesisArc.adapt(d, n, 20 * DAY, true);
    check(changed == NemesisArc.SWORD && NemesisArc.level(n, NemesisArc.SWORD) == 1, "A kind of blow that keeps landing earns a counter");
    check(NemesisTest.logged(d, Chron.ADAPTED) == 1 && n.hist.getLast().kind == Beat.ADAPTED, "The first counter is in the chronicle and in its life");
    for (int i = 0; i < 60; i++) NemesisArc.learn(n, NemesisArc.SWORD);
    check(NemesisArc.adapt(d, n, 21 * DAY, true) == -1 && NemesisArc.level(n, NemesisArc.SWORD) == 1, "It changes at most once in three days");
    check(NemesisArc.adapt(d, n, 24 * DAY, true) == NemesisArc.SWORD && NemesisArc.level(n, NemesisArc.SWORD) == 2, "...and then steps up again");
    check(NemesisArc.look(n) >> 17 == 2, "The plating on the body shows the deepest counter");
    check(NemesisArc.learned(n).size() == 1, "The dossier lists what it has learned");
    var c = world(422).fac[3].getFirst();
    c.lootName = "a silver ring";
    check((NemesisArc.look(c) >> 16 & 1) == 1, "A Nemesis that stole something wears a cloak");
    c.kills = 1;
    check((NemesisArc.look(c) >> 15 & 1) == 1, "A Nemesis that has killed the player is branded");
  }

  // ------------------------------------------------------------------ mercy

  static void fate() {
    var d = world(501);
    var n = NemesisTest.top(d, 0, 3);
    NemesisFate.spared(n, PLAYER, 10 * DAY);
    check(n.fate == NemesisFate.PENDING && PLAYER.equals(n.fateWho) && n.fateAt >= 12 * DAY && n.fateAt <= 16 * DAY, "A mercy is left to ripen for two to six days");
    var list = new ArrayList<>(d.fac[0]);
    NemesisFate.daily(d, list, 11 * DAY, dice(1));
    check(n.fate == NemesisFate.PENDING, "It does not decide before its time");
    // decide for everyone, and see who comes back and who does not
    int ally = 0, traitor = 0, settled = 0;
    var byType = new EnumMap<Type, int[]>(Type.class);
    var w = world(502);
    for (int f = 0; f < NemesisData.F; f++) for (var r : new ArrayList<>(w.fac[f])) {
      if (r.rank < 2 || r.rank >= Nemesis.MAX_RANK || !r.state.seated()) continue;
      NemesisFate.spared(r, PLAYER, 10 * DAY);
      check(NemesisFate.allyChance(r, PLAYER) >= .03 && NemesisFate.allyChance(r, PLAYER) <= .6, "The chance of a change of heart is never certain either way");
      NemesisFate.decide(w, r, 20 * DAY, dice(r.seed));
      var row = byType.computeIfAbsent(NemesisArc.of(r), k -> new int[3]);
      if (r.fate == NemesisFate.ALLY) {
        ally++;
        row[0]++;
        check(r.state == State.EXILED && PLAYER.equals(r.defect), "A spared enemy that comes over leaves its clan for the player who spared it");
      } else if (r.fate == NemesisFate.TRAITOR) {
        traitor++;
        row[1]++;
        check(NemesisFate.traitor(r, PLAYER) && !NemesisFate.traitor(r, OTHER), "A spared enemy that turns on its saviour does so against that one only");
        NemesisFate.turned(r);
        check(r.fate == NemesisFate.SETTLED && !NemesisFate.traitor(r, PLAYER), "A traitor has one meeting with the one it betrays, and the matter is settled");
      } else {
        settled++;
        row[2]++;
      }
    }
    NemesisTest.LOG.info("[NemesisDepthTest] mercy over {} Nemeses: {} came over, {} turned, {} settled; by temperament {}", ally + traitor + settled, ally, traitor, settled, describe(byType));
    check(ally > 0 && traitor > 0 && settled > ally, "A mercy mostly goes its way, sometimes pays and sometimes does not: " + ally + " " + traitor + " " + settled);
    check(ally * 100 >= (ally + traitor + settled) * 15 && traitor * 100 <= (ally + traitor + settled) * 35, "No more than a third of mercies turn: " + traitor + " of " + (ally + traitor + settled));
    // the odds come from the temperament and from what it remembers
    var duel = ofType(w, Type.DUELIST, 2);
    var scheme = ofType(w, Type.SCHEMER, 2);
    if (duel != null && scheme != null) {
      check(NemesisFate.allyChance(duel, PLAYER) > NemesisFate.allyChance(scheme, PLAYER), "A duellist is likelier to repay a mercy than a schemer");
      double base = NemesisFate.allyChance(duel, PLAYER);
      Nemesis.remember(duel, Mem.HUMILIATED, PLAYER, DAY, 0);
      check(NemesisFate.allyChance(duel, PLAYER) < base, "Being humiliated takes from the chance");
      double schemeBase = NemesisFate.allyChance(scheme, PLAYER);
      Nemesis.remember(scheme, Mem.FAVOUR, PLAYER, DAY, 0);
      check(NemesisFate.allyChance(scheme, PLAYER) > schemeBase, "A favour adds to it");
    }
    // a Prince never walks out of a clan
    var prince = NemesisTest.top(d, 1, 6);
    NemesisFate.spared(prince, PLAYER, DAY);
    for (int i = 0; i < 20; i++) {
      prince.fate = NemesisFate.PENDING;
      NemesisFate.decide(d, prince, 30 * DAY, dice(i));
      check(prince.state != State.EXILED, "A Prince that was spared does not leave its clan");
    }
  }

  static String describe(EnumMap<Type, int[]> m) {
    var sb = new StringBuilder();
    for (var e : m.entrySet()) sb.append(e.getKey()).append('=').append(e.getValue()[0]).append('/').append(e.getValue()[1]).append('/').append(e.getValue()[2]).append(' ');
    return sb.toString().trim();
  }

  // ------------------------------------------------------------------ blood

  static void oath() {
    var d = world(601);
    var a = NemesisTest.top(d, 5, 4);
    var pupil = NemesisTest.top(d, 5, 3);
    Rec brother = null;
    for (var r : d.fac[5]) if (r != a && r != pupil && r.rank >= 2 && r.state == State.ALIVE && r.kin == null) brother = r;
    var bystander = NemesisTest.top(d, 5, 2);
    check(a != null && pupil != null && brother != null && bystander != null && bystander != brother, "A captain, a pupil, a brother and a bystander exist");
    pupil.mentor = a.id;
    brother.kin = a.id;
    a.kin = brother.id;
    bystander.mentor = null;
    bystander.kin = null;
    bystander.lover = null;
    var killer = UUID.randomUUID();
    Nemesis.kill(d, a, 20 * DAY, 1, "Ayla", killer);
    check(killer.equals(pupil.avenges) && killer.equals(brother.avenges), "The pupil and the brother of the dead swear to find the one who killed it");
    check(bystander.avenges == null, "Somebody who was not close does not");
    check(pupil.avengeBy == 20 * DAY + NemesisFate.OATH, "The oath lasts twelve days");
    check(NemesisTest.logged(d, Chron.AVENGER_SWORN) == 1, "The oath is in the chronicle once");
    check(NemesisFate.lost(pupil).equals(a.name), "It remembers the name of the one it lost");
    check(NemesisFate.avenges(pupil, killer, 21 * DAY) && !NemesisFate.avenges(pupil, OTHER, 21 * DAY), "An oath is against one player");
    check(!NemesisFate.avenges(pupil, killer, 20 * DAY + NemesisFate.OATH + 1), "An oath runs out");
    NemesisFate.daily(d, new ArrayList<>(d.fac[5]), 20 * DAY + NemesisFate.OATH + DAY, dice(2));
    check(pupil.avenges == null && brother.avenges == null, "The day clears an oath that has run out");
    // the encounter it makes
    var w = NemesisEncounters.weights(pupil, killer, new Ctx(20, false, false, true, true, false, 1, 0, null), List.of(), 21 * DAY);
    check(w[Kind.VENGEANCE.ordinal()] == 0, "...an expired oath brings nothing");
    pupil.avenges = killer;
    pupil.avengeBy = 40 * DAY;
    w = NemesisEncounters.weights(pupil, killer, new Ctx(20, false, false, true, true, false, 1, 0, null), List.of(), 21 * DAY);
    check(w[Kind.VENGEANCE.ordinal()] > 0, "An oath in force brings the Nemesis to the player");
    w = NemesisEncounters.weights(pupil, killer, new Ctx(20, true, false, true, true, false, 1, 0, null), List.of(), 21 * DAY);
    check(w[Kind.VENGEANCE.ordinal()] == 0, "...but never into the player's own haven");
    w = NemesisEncounters.weights(pupil, OTHER, new Ctx(20, false, false, true, true, false, 1, 0, null), List.of(), 21 * DAY);
    check(w[Kind.VENGEANCE.ordinal()] == 0, "...and not against somebody else");
  }

  static void grief() {
    var d = world(701);
    var x = NemesisTest.top(d, 2, 4);
    Rec y = null, z = null;
    for (var r : d.fac[2]) if (r != x && r.rank >= 3 && r.state == State.ALIVE) {
      if (y == null) y = r;
      else if (z == null) z = r;
    }
    check(y != null && z != null, "Three captains of a clan exist");
    for (var r : d.fac[2]) if (r.name.equals(y.name) && r != y) r.name = r.name + " II";
    x.mentor = null;
    NemesisBonds.tie(d, z.id, x.id, Rel.ALLY, NemesisBonds.ALLY_W, DAY);
    Nemesis.kill(d, x, 30 * DAY, 3, y.name);
    var hate = NemesisBonds.find(d, z.id, y.id, Rel.HATE);
    check(hate != null && hate.w >= 40, "The friend of a dead Nemesis hates the one that killed it");
    check(NemesisBonds.find(d, y.id, z.id, Rel.HATE) == null, "...and the hatred is not mutual until the killer returns it");
    check(z.hist.stream().noneMatch(b -> b.kind == Beat.LOST_KIN), "A friend does not swear an oath over a death between Nemeses");
    // ghosts: a death by a friend's hand, with business left
    var g = world(702);
    var v = NemesisTest.top(g, 4, 4);
    var u = NemesisTest.top(g, 4, 3);
    v.kin = u.id;
    u.kin = v.id;
    v.seed = 0;
    Nemesis.kill(g, v, 30 * DAY, 6, u.name);
    check(v.ghost, "A Nemesis killed by a friend, with kin left behind, may walk");
    var h = world(703);
    var v2 = NemesisTest.top(h, 4, 4);
    var u2 = NemesisTest.top(h, 4, 3);
    v2.kin = u2.id;
    u2.kin = v2.id;
    v2.seed = 32;
    Nemesis.kill(h, v2, 30 * DAY, 6, u2.name);
    check(!v2.ghost, "...and by the seed of the dead it may not");
    var h2 = world(704);
    var v3 = NemesisTest.top(h2, 4, 4);
    v3.seed = 0;
    v3.kin = v3.lover = v3.mentor = null;
    for (var r : h2.fac[4]) if (r.mentor != null && r.mentor.equals(v3.id)) r.mentor = null;
    Nemesis.kill(h2, v3, 30 * DAY, 2, "a raid");
    check(!v3.ghost, "A death in a raid leaves no ghost");
    // the ghost fades
    for (int day = 31; day <= 60; day++) NemesisBonds.ghosts(g, new ArrayList<>(g.fac[4]), 4, day * DAY, dice(day));
    check(!v.ghost, "A ghost is gone in twenty days");
  }

  static void betrayal() {
    var d = world(801);
    var t = NemesisTest.top(d, 6, 4);
    Rec v = null;
    for (var r : d.fac[6]) if (r != t && r.rank >= 3 && r.state == State.ALIVE) v = r;
    check(t != null && v != null, "Two captains exist");
    NemesisBonds.tie(d, t.id, v.id, Rel.ALLY, NemesisBonds.ALLY_W, DAY);
    NemesisBonds.betray(d, t, v, 50 * DAY, dice(9));
    check(NemesisBonds.between(d, t.id, v.id, Rel.ALLY) == null, "A betrayal ends the friendship");
    check(NemesisBonds.find(d, t.id, v.id, Rel.BETRAYED) != null && NemesisBonds.find(d, v.id, t.id, Rel.HATE) != null, "The traitor is on record, and the betrayed one hates it");
    check(NemesisTest.logged(d, Chron.BETRAYAL) == 1, "A betrayal is in the chronicle");
    check(t.hist.stream().anyMatch(b -> b.kind == Beat.BETRAYED) && v.hist.stream().anyMatch(b -> b.kind == Beat.BETRAYED_BY), "...and in both lives");
    check(v.state == State.DEAD || v.state == State.WOUNDED || t.state == State.WOUNDED, "Somebody paid for it");
    graphOk(d, "after a betrayal");
  }

  // ------------------------------------------------------------------ lives

  static void histories() {
    var d = world(901);
    var n = d.fac[0].getFirst();
    n.hist.clear();
    for (int i = 0; i < 100; i++) Nemesis.note(n, Beat.values()[i % Beat.values().length], i * DAY, PLAYER, "x".repeat(50), i);
    check(n.hist.size() == NemesisData.HIST, "A life keeps its last " + NemesisData.HIST + " beats: " + n.hist.size());
    check(n.hist.getLast().a.length() <= 28 || n.hist.getLast().a.length() <= 50, "A beat's text is short");
    var back = NemesisData.fromTag(NemesisData.toTag(d)).get(n.id);
    check(back.hist.size() == n.hist.size() && back.hist.getLast().a.length() <= 28 && back.hist.getFirst().day == n.hist.getFirst().day, "A life is saved in order and with a bounded text");
    // what happens to it is written
    var m = d.fac[1].get(1);
    m.hist.clear();
    Nemesis.know(m, PLAYER, 1);
    Nemesis.remember(m, Mem.KILLED_YOU, PLAYER, 5 * DAY, 77L, 1);
    Nemesis.remember(m, Mem.YOU_FLED, PLAYER, 6 * DAY, 77L, 0);
    Nemesis.remember(m, Mem.SPARED, PLAYER, 7 * DAY, 77L, 0);
    Nemesis.scar(m, 2);
    var kinds = new ArrayList<Beat>();
    for (var b : m.hist) kinds.add(b.kind);
    check(kinds.contains(Beat.MET) && kinds.contains(Beat.KILLED_YOU) && kinds.contains(Beat.SCARRED), "Meeting, killing and scarring are beats of a life: " + kinds);
    check(m.fate == NemesisFate.PENDING, "A mercy starts a fate");
    check(m.memory.getLast().dim == 0 && m.memory.stream().anyMatch(x -> x.dim == 1), "A memory keeps the dimension it happened in");
    // quotes: kept once, newest three
    var q = d.fac[2].getFirst();
    q.quotes.clear();
    var c = NemesisLines.Ctx.of(q, "Ayla");
    for (int i = 0; i < 8; i++) {
      NemesisLines.lastKey = "noctis.nem.house.gloat." + (i + 1);
      NemesisLines.quote(q, PLAYER, "gloat", c, (10 + i) * DAY);
    }
    check(q.quotes.size() == NemesisData.QUOTES && q.quotes.getLast().key.endsWith(".8"), "It keeps the last " + NemesisData.QUOTES + " things it said");
    NemesisLines.lastKey = "noctis.nem.house.gloat.8";
    NemesisLines.quote(q, PLAYER, "gloat", c, 30 * DAY);
    check(q.quotes.size() == NemesisData.QUOTES && q.quotes.getLast().key.endsWith(".8") && q.quotes.stream().filter(x -> x.key.endsWith(".8")).count() == 1, "A line is kept once");
    NemesisLines.lastKey = "noctis.nem.house.bark.hurt_low.1";
    NemesisLines.quote(q, PLAYER, "bark.hurt_low", c, 31 * DAY);
    check(q.quotes.stream().noneMatch(x -> x.key.contains("bark")), "A bark in a fight is not kept");
    check(!NemesisLines.quoted(q, q.quotes.getLast(), "Ayla", 40).getString().isEmpty(), "A quote can be read back");
  }

  // ------------------------------------------------------------------ the director

  static void weights() {
    var d = world(951);
    var n = ofType(d, Type.SCHEMER, 3);
    Nemesis.know(n, PLAYER, 2);
    var old = new Ctx(20, false, false, true, true, false, 1, 0, null);
    var calm = new Ctx(20, false, false, true, true, false, 1, 0, null, 0, false);
    check(java.util.Arrays.equals(NemesisEncounters.weights(n, PLAYER, old, List.of(), 5 * DAY), NemesisEncounters.weights(n, PLAYER, calm, List.of(), 5 * DAY)), "The short form of the context means a player who is not caught at a weakness");
    int base = NemesisEncounters.weights(n, PLAYER, calm, List.of(), 5 * DAY)[Kind.AMBUSH.ordinal()];
    int frail = NemesisEncounters.weights(n, PLAYER, new Ctx(20, false, false, true, true, false, 1, 0, null, 3, false), List.of(), 5 * DAY)[Kind.AMBUSH.ordinal()];
    check(frail > base, "A Nemesis that knows the player comes more often when they are hurt, hungry and bare: " + base + " " + frail);
    int low = NemesisEncounters.weights(n, PLAYER, new Ctx(6, false, false, true, true, false, 1, 0, null, 3, false), List.of(), 5 * DAY)[Kind.AMBUSH.ordinal()];
    int low0 = NemesisEncounters.weights(n, PLAYER, new Ctx(6, false, false, true, true, false, 1, 0, null, 0, false), List.of(), 5 * DAY)[Kind.AMBUSH.ordinal()];
    check(low == low0, "A new player is never caught at a weakness: Blood Level under 10");
    int home = NemesisEncounters.weights(n, PLAYER, new Ctx(20, true, false, true, true, false, 1, 0, null, 3, false), List.of(), 5 * DAY)[Kind.AMBUSH.ordinal()];
    check(home == 0, "...and never in the haven");
    var duel = ofType(d, Type.DUELIST, 3);
    Nemesis.know(duel, PLAYER, 2);
    var wf = NemesisEncounters.weights(duel, PLAYER, new Ctx(20, false, false, true, true, false, 1, 0, null, 3, false), List.of(), 5 * DAY);
    var wc = NemesisEncounters.weights(duel, PLAYER, calm, List.of(), 5 * DAY);
    check(wf[Kind.AMBUSH.ordinal()] == wc[Kind.AMBUSH.ordinal()] && wf[Kind.DUEL.ordinal()] > wc[Kind.DUEL.ordinal()], "A duellist offers a duel to the weak, it does not ambush them");
    var zeal = ofType(d, Type.ZEALOT, 3);
    Nemesis.know(zeal, PLAYER, 1);
    int hunted = NemesisArc.hated(zeal);
    var wz = NemesisEncounters.weights(zeal, PLAYER, new Ctx(20, false, false, true, false, false, hunted, 0, null), List.of(), 5 * DAY);
    var wz0 = NemesisEncounters.weights(zeal, PLAYER, new Ctx(20, false, false, true, false, false, 0, 0, null), List.of(), 5 * DAY);
    check(wz[Kind.BOUNTY.ordinal()] > 0 && wz0[Kind.BOUNTY.ordinal()] == 0, "A zealot comes for the pact it hunts, and for no other");
    var coll = ofType(d, Type.COLLECTOR, 3);
    Nemesis.know(coll, PLAYER, 1);
    var wt = NemesisEncounters.weights(coll, PLAYER, new Ctx(20, false, false, true, false, false, 0, 0, null, 0, true), List.of(), 5 * DAY);
    check(wt[Kind.BOUNTY.ordinal()] > 0, "A collector comes for a player who carries a trophy");
    var tr = NemesisTest.top(d, 7, 3);
    tr.fate = NemesisFate.TRAITOR;
    tr.fateWho = PLAYER;
    var wr = NemesisEncounters.weights(tr, PLAYER, calm, List.of(), 5 * DAY);
    check(wr[Kind.AMBUSH.ordinal()] == 70, "A spared enemy that turned comes with a knife");
    int most = 0;
    for (var kind : Kind.values()) most = Math.max(most, wr[kind.ordinal()]);
    check(most <= 100, "No weight is out of range");
    for (var r : d.byId.values()) {
      if (r.bounty <= 0) r.bounty = 400;
      Nemesis.remember(r, Mem.KILLED_YOU, PLAYER, DAY, 0);
      var ww = NemesisEncounters.weights(r, PLAYER, new Ctx(20, false, false, true, true, false, NemesisArc.hated(r), 0, null, 3, true), List.of(), 5 * DAY);
      check(ww[Kind.BOUNTY.ordinal()] <= 34, "A bounty hunter's weight is capped");
    }
  }

  // ------------------------------------------------------------------ what it says

  static java.util.Map<String, String> lang(String code) {
    try (var in = NemesisDepthTest.class.getResourceAsStream("/assets/noctis/lang/" + code + ".json")) {
      var o = com.google.gson.JsonParser.parseReader(new java.io.InputStreamReader(in, java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
      var out = new java.util.HashMap<String, String>();
      for (var e : o.entrySet()) out.put(e.getKey(), e.getValue().getAsString());
      return out;
    } catch (java.io.IOException | RuntimeException e) {
      return new java.util.HashMap<>();
    }
  }

  /** What a client would show: the pieces put together from a language file. Keys that are not the grammar's are shown as they are. */
  static String render(net.minecraft.network.chat.Component c, java.util.Map<String, String> lang, java.util.List<String> missing) {
    var sb = new StringBuilder();
    if (c.getContents() instanceof net.minecraft.network.chat.contents.TranslatableContents tc) {
      var template = lang.get(tc.getKey());
      if (template == null) {
        if (tc.getKey().startsWith("noctis.nem")) missing.add(tc.getKey());
        sb.append('<').append(tc.getKey()).append('>');
      } else {
        var args = tc.getArgs();
        var m = java.util.regex.Pattern.compile("%(\\d)\\$s").matcher(template);
        int last = 0;
        while (m.find()) {
          sb.append(template, last, m.start());
          int i = Integer.parseInt(m.group(1)) - 1;
          Object a = i < args.length ? args[i] : "";
          sb.append(a instanceof net.minecraft.network.chat.Component ac ? render(ac, lang, missing) : String.valueOf(a));
          last = m.end();
        }
        sb.append(template.substring(last));
      }
    } else if (c.getContents() instanceof net.minecraft.network.chat.contents.PlainTextContents pt) sb.append(pt.text());
    for (var s : c.getSiblings()) sb.append(render(s, lang, missing));
    return sb.toString();
  }

  static void recall() {
    var en = lang("en_us");
    var pt = lang("pt_br");
    var keys = NemesisRecall.keys();
    check(keys.size() >= 150, "The grammar has at least 150 fragments: " + keys.size());
    boolean both = true;
    for (var k : keys) both &= en.containsKey(k) && pt.containsKey(k);
    check(both, "Every fragment of the grammar is in both languages");
    var ph = java.util.regex.Pattern.compile("%(\\d)\\$s");
    boolean parity = true;
    for (var k : keys) {
      var a = new java.util.TreeSet<String>();
      var b = new java.util.TreeSet<String>();
      var ma = ph.matcher(en.getOrDefault(k, ""));
      while (ma.find()) a.add(ma.group(1));
      var mb = ph.matcher(pt.getOrDefault(k, ""));
      while (mb.find()) b.add(mb.group(1));
      if (!a.equals(b)) parity = false;
    }
    check(parity, "Each fragment has the same fills in English and in Portuguese");
    var d = world(971);
    var n = d.fac[1].get(1);
    var rng = dice(971);
    var seen = new HashSet<String>();
    var seenPt = new HashSet<String>();
    int kinds = 0;
    var miss = new ArrayList<String>();
    for (var kind : Mem.values()) {
      n.memory.clear();
      Nemesis.remember(n, kind, PLAYER, 40 * DAY + 7000, BlockPosOf(100, 100), 0);
      n.memory.getLast().note = kind.ordinal() % 2 == 0 ? "an iron sword" : "";
      int made = 0;
      for (int i = 0; i < 40; i++) {
        var here = i % 3 == 0 ? null : new NemesisRecall.Here(i % 3 == 1 ? 0 : 1, BlockPosOf(i % 2 == 0 ? 110 : 3000, 120));
        NemesisLines.forget();
        var c = NemesisRecall.compose(d, n, PLAYER, "Ayla", 43 * DAY + i * 1000, here, dice(i * 31L + kind.ordinal()));
        if (c == null) continue;
        made++;
        var text = render(c, en, miss);
        var textPt = render(c, pt, miss);
        seen.add(text);
        seenPt.add(textPt);
        check(!text.contains("%") && !textPt.contains("%") && text.length() < 700 && textPt.length() < 800, "A recall is whole text of a bounded size: " + text);
        NemesisLines.forget();
        var again = NemesisRecall.compose(d, n, PLAYER, "Ayla", 43 * DAY + i * 1000, here, dice(i * 31L + kind.ordinal()));
        check(render(again, en, miss).equals(text), "The same record, memory and dice say the same words");
      }
      if (made > 0) kinds++;
    }
    check(miss.isEmpty(), "Every key a recall uses is in the language files: " + miss.stream().limit(3).toList());
    check(kinds == Mem.values().length, "A recall exists for each kind of memory: " + kinds + " of " + Mem.values().length);
    check(seen.size() > 500 && seenPt.size() > 500, "A recall is rarely said twice: " + seen.size() + " different texts out of " + Mem.values().length * 40);
    boolean english = false;
    for (var t : seenPt) if (java.util.regex.Pattern.compile("\\b(the|your|and|with|you)\\b").matcher(t.replaceAll("<[^>]*>", "")).find()) english = true;
    check(!english, "The Portuguese recalls hold no English words");
    // a memory with no item and no known place is still recalled, whatever its kind
    int bare = 0;
    for (var kind : Mem.values()) {
      n.memory.clear();
      Nemesis.remember(n, kind, PLAYER, 40 * DAY, 0);
      NemesisLines.forget();
      if (NemesisRecall.compose(d, n, PLAYER, "Ayla", 41 * DAY, null, dice(kind.ordinal() + 77L)) != null) bare++;
    }
    check(bare == Mem.values().length, "Every kind of memory is recalled with no item and no place: " + bare + " of " + Mem.values().length);
    // with nothing remembered there is nothing to recall
    n.memory.clear();
    check(NemesisRecall.compose(d, n, PLAYER, "Ayla", DAY, null, rng) == null, "Nothing remembered, nothing recalled");
    // when and where are words, by distance and by time
    check(NemesisRecall.band(0).equals("dawn") && NemesisRecall.band(3000).equals("morning") && NemesisRecall.band(6000).equals("midday") && NemesisRecall.band(10000).equals("afternoon") && NemesisRecall.band(13000).equals("dusk") && NemesisRecall.band(18000).equals("night"), "The hour of a memory is a part of the day");
    var near = new NemesisData.Memory();
    near.pos = BlockPosOf(10, 10);
    near.dim = 0;
    check("here".equals(NemesisRecall.whereKey(near, new NemesisRecall.Here(0, BlockPosOf(20, 20)))) && "far".equals(NemesisRecall.whereKey(near, new NemesisRecall.Here(0, BlockPosOf(2000, 20)))) && "other".equals(NemesisRecall.whereKey(near, new NemesisRecall.Here(1, BlockPosOf(20, 20)))) && NemesisRecall.whereKey(near, null) == null, "Where is here, near, far or another world");
    NemesisTest.LOG.info("[NemesisDepthTest] recall: {} different English texts and {} Portuguese ones in {} tries over {} kinds of memory", seen.size(), seenPt.size(), Mem.values().length * 40, Mem.values().length);
  }

  static long BlockPosOf(int x, int z) {
    return new net.minecraft.core.BlockPos(x, 64, z).asLong();
  }

  // ------------------------------------------------------------------ bodies

  /** A fresh record of a temperament, from a stream of seeds, in a clan of the given bloc. */
  static Rec make(NemesisData d, Type t, int rank) {
    for (int i = 0; i < 600; i++) {
      int f = i % NemesisData.F;
      var n = Nemesis.create(d, f, rank, DAY, new Random(5000 + i));
      if (NemesisArc.of(n) == t) return n;
    }
    return null;
  }

  static void bodies(GameTestHelper test) {
    var l = test.getLevel();
    var d = Nemesis.data(l.getServer());
    var p = RaidTest.player(test, 20);
    var pos = test.absolutePos(new net.minecraft.core.BlockPos(2, 2, 2));
    try {
      NemesisBody.encounters = false;
      d.reset();
      // a collector that is hit by a player with a trophy in the pack takes it, wears it, and gives it back dead
      var c = make(d, Type.COLLECTOR, 3);
      var other = Nemesis.create(d, 0, 2, DAY, new Random(77));
      check(c != null, "A collector can be made");
      Mob m = NemesisBody.spawn(l, c, pos);
      check(m != null, "A collector has a body");
      var lv = NemesisBody.live(m);
      p.getInventory().clearContent();
      check(!NemesisArc.tempts(p) && !NemesisArc.lift(l, m, c, lv, p, 100000, new Random(1)), "With nothing to take, a collector takes nothing");
      p.getInventory().add(NemesisBody.trophy(other));
      check(NemesisArc.tempts(p), "A Nemesis trophy tempts a collector");
      boolean took = false;
      for (int i = 0; i < 200 && !took; i++) took = NemesisArc.lift(l, m, c, lv, p, 100000 + i * 1000L, dice(i));
      check(took && !NemesisArc.tempts(p) && !c.lootName.isEmpty() && (c.marks & NemesisArc.CLOAK) != 0, "It takes the trophy from the pack and wears the cloak");
      check(c.memory.stream().anyMatch(x -> x.kind == Mem.TOOK_FROM_YOU) && NemesisTest.logged(d, Chron.ROBBED) == 1 && c.hist.stream().anyMatch(b -> b.kind == Beat.ROBBED), "The theft is in its memory, its life and the chronicle");
      boolean twice = false;
      p.getInventory().add(NemesisBody.trophy(other));
      for (int i = 0; i < 100; i++) twice |= NemesisArc.lift(l, m, c, lv, p, 900000 + i * 1000L, dice(i));
      check(!twice, "It carries one thing at a time");
      var before = l.getEntitiesOfClass(net.minecraft.world.entity.item.ItemEntity.class, m.getBoundingBox().inflate(6)).size();
      NemesisArc.returnLoot(l, d, c, m.blockPosition());
      check(c.lootName.isEmpty() && l.getEntitiesOfClass(net.minecraft.world.entity.item.ItemEntity.class, m.getBoundingBox().inflate(6)).size() == before + 1, "Dead, it gives the trophy back");
      NemesisBody.vanish(l, m);
      // a coward that is beaten runs, and comes back with friends
      d.reset();
      var w = make(d, Type.COWARD, 3);
      Mob cm = NemesisBody.spawn(l, w, pos);
      var clv = NemesisBody.live(cm);
      clv.engaged = true;
      cm.setHealth(cm.getMaxHealth() * .2f);
      NemesisArc.think(l, cm, w, clv, p, 500000);
      check(w.ret && clv.fledArc && w.memory.stream().anyMatch(x -> x.kind == Mem.HUMILIATED), "A coward at a fifth of its health flees, and it is remembered");
      w.ret = false;
      NemesisArc.think(l, cm, w, clv, p, 500040);
      check(!w.ret, "...once per fight");
      NemesisBody.vanish(l, cm);
      // a duellist waits for a player who is nearly dead
      d.reset();
      var du = make(d, Type.DUELIST, 3);
      Mob dm = NemesisBody.spawn(l, du, pos);
      var dlv = NemesisBody.live(dm);
      dlv.engaged = true;
      dm.setTarget(p);
      float hp = p.getHealth();
      p.setHealth(p.getMaxHealth());
      NemesisArc.think(l, dm, du, dlv, p, 600000);
      check(!dlv.honoured, "A duellist fights a player who is well");
      p.setHealth(Math.max(1, p.getMaxHealth() * .15f));
      NemesisArc.think(l, dm, du, dlv, p, 600040);
      check(dlv.honoured && dm.getTarget() == null && dlv.guardUntil > 600040, "A duellist stops when the player is nearly dead, and waits");
      p.setHealth(hp);
      NemesisBody.vanish(l, dm);
      // a berserker's frenzy
      d.reset();
      var br = make(d, Type.BERSERKER, 3);
      Mob bm = NemesisBody.spawn(l, br, pos);
      var blv = NemesisBody.live(bm);
      blv.engaged = true;
      bm.setHealth(bm.getMaxHealth() * .8f);
      NemesisArc.think(l, bm, br, blv, p, 700000);
      check(!blv.frenzy, "A berserker is calm while it is well");
      bm.setHealth(bm.getMaxHealth() * .3f);
      NemesisArc.think(l, bm, br, blv, p, 700040);
      check(blv.frenzy, "A berserker in a frenzy at less than half");
      bm.setHealth(bm.getMaxHealth() * .9f);
      NemesisArc.think(l, bm, br, blv, p, 700080);
      check(!blv.frenzy, "...and out of it when it has recovered");
      NemesisBody.vanish(l, bm);
      // what hurts it teaches it, and what it has learned takes its share, never all of it
      d.reset();
      var a = Nemesis.create(d, 1, 3, DAY, new Random(31));
      Mob am = NemesisBody.spawn(l, a, pos);
      var alv = NemesisBody.live(am);
      p.getInventory().clearContent();
      double without = 0, with = 0;
      for (int round = 0; round < 3; round++) {
        for (int pass = 0; pass < 2; pass++) {
          a.counters = pass == 0 ? 0 : 3 << 2 * NemesisArc.BARE;
          alv.rashUntil = alv.wildUntil = alv.guardUntil = 0;
          am.setHealth(am.getMaxHealth());
          am.invulnerableTime = 0;
          float h0 = am.getHealth();
          am.hurtServer(l, l.damageSources().playerAttack(p), 10);
          if (pass == 0) without += h0 - am.getHealth();
          else with += h0 - am.getHealth();
        }
      }
      check(a.habit[NemesisArc.BARE] == 6, "Each blow is counted in its habit: " + a.habit[NemesisArc.BARE]);
      NemesisTest.LOG.info("[NemesisDepthTest] three blows of ten: {} taken with no counters, {} with the deepest counter at Blood Level 20", without, with);
      check(without > 0 && with < without * .9 && with > without * .7, "A counter takes a fifth off a blow of its kind at Blood Level 20, and no more: " + without + " " + with);
      NemesisBody.vanish(l, am);
    } finally {
      NemesisBody.encounters = true;
      NemesisBody.LIVE.clear();
      d.reset();
      p.getInventory().clearContent();
    }
  }

  // ------------------------------------------------------------------ the year

  /** What the new state costs over a year: the book on disk, the graph, the lives and the quotes stay on a plateau. */
  static void plateau() {
    var d = new NemesisData();
    d.seed = 977;
    var rng = new Random(977 * 7919 + 13);
    var sizes = new int[4];
    int[] at = {100, 200, 300, 365};
    int maxBonds = 0, maxHist = 0, maxChron = 0, maxQuotes = 0;
    long t0 = System.nanoTime();
    for (int day = 1; day <= 365; day++) {
      long now = day * DAY;
      for (int f = 0; f < NemesisData.F; f++) Nemesis.dailyTick(d, f, day, now);
      for (int k = 0; k < 2; k++) {
        int f = rng.nextInt(NemesisData.F);
        var live = new ArrayList<Rec>();
        for (var r : d.fac[f]) if (r.state == State.ALIVE) live.add(r);
        if (live.isEmpty()) continue;
        var n = live.get(rng.nextInt(live.size()));
        double ev = rng.nextDouble();
        if (ev < .3) Nemesis.playerKilled(d, n, f, PLAYER, "Aldric", now, 1, 0);
        else if (ev < .5) Nemesis.playerFled(d, n, PLAYER, "Aldric", now, 1, 0);
        else if (ev < .7 && n.rank >= 2) Nemesis.playerWon(d, n, PLAYER, "Aldric", now, 1, 0);
        else if (ev < .85) Nemesis.remember(n, Mem.SPARED, PLAYER, now, 1);
        else for (int i = 0; i < 30; i++) NemesisArc.learn(n, rng.nextInt(NemesisArc.CLASSES));
        NemesisLines.lastKey = "noctis.nem.pack.gloat." + (1 + rng.nextInt(6));
        NemesisLines.quote(n, PLAYER, "gloat", NemesisLines.Ctx.of(n, "Aldric"), now);
      }
      maxBonds = Math.max(maxBonds, d.bonds.size());
      for (var r : d.byId.values()) {
        maxHist = Math.max(maxHist, r.hist.size());
        maxQuotes = Math.max(maxQuotes, r.quotes.size());
      }
      maxChron = Math.max(maxChron, d.chronicle.size());
      for (int i = 0; i < at.length; i++) if (day == at[i]) sizes[i] = packed(d);
    }
    double ms = (System.nanoTime() - t0) / 1e6;
    NemesisTest.LOG.info("[NemesisDepthTest] year: saved book {} / {} / {} / {} bytes at days 100 / 200 / 300 / 365; {} Nemeses kept; most bonds {}; longest life {}; chronicle {}; the whole year took {} ms",
        sizes[0], sizes[1], sizes[2], sizes[3], d.byId.size(), maxBonds, maxHist, maxChron, Math.round(ms));
    check(maxBonds <= NemesisData.BONDS, "The graph stayed bounded over a year: " + maxBonds);
    check(maxHist <= NemesisData.HIST && maxQuotes <= NemesisData.QUOTES, "Lives and quotes stayed bounded over a year");
    check(sizes[3] <= sizes[1] * 1.25 + 4096, "The saved book is on a plateau, not growing: " + sizes[1] + " at day 200, " + sizes[3] + " at day 365");
    check(sizes[3] < 400_000, "The saved book of a year is under 400 KB: " + sizes[3]);
    graphOk(d, "after a year");
    for (var n : d.byId.values()) {
      check(NemesisArc.total(n) <= NemesisArc.MAX_TOTAL, "No Nemesis ever has more than four levels of counters");
      if (n.fate < 0 || n.fate > 4) check(false, "A fate is one of five values");
    }
  }

  static int packed(NemesisData d) {
    try {
      var out = new java.io.ByteArrayOutputStream();
      net.minecraft.nbt.NbtIo.writeCompressed(NemesisData.toTag(d), out);
      return out.size();
    } catch (java.io.IOException e) {
      return -1;
    }
  }
}
