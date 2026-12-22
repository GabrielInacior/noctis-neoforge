package br.noctis;

import br.noctis.NemesisData.Bond;
import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import net.minecraft.network.chat.Component;

/**
 * The relations graph of the Nemesis system (docs/NEMESIS.md, "Depth round"). A person's single links live in its record (rival,
 * mentor, kin, lover, plot, vow); this adds what a book of fields cannot say: who stands with whom, who owes whom a life, who betrayed
 * whom, who hates whom, and what each person feels about the other factions. The graph is the union of both, read through
 * {@link #edges}; it is persistent (the stored edges are {@code NemesisData.bonds}), bounded (240 stored edges, 4 allies, 5 hates and 3
 * debts a person, a point a week of fading) and pure: everything here is a function of the book and the dice it is given, so a test or a
 * simulation can run a year in a second. {@link #day} is the daily step of one faction, called from {@link NemesisLife#day}.
 */
final class NemesisBonds {
  private NemesisBonds() {}

  /** The kinds of edge. Stored ones are saved by ordinal: append only, and only {@code stored} kinds are written to the bond list. */
  enum Rel {
    KIN(false, T.n("Kin"), T.n("%s and %s share blood.")),
    MENTOR(false, T.n("Teacher and pupil"), T.n("%s trained %s.")),
    LOVER(false, T.n("Lovers"), T.n("%s and %s are lovers.")),
    RIVAL(false, T.n("Rivals"), T.n("%s and %s are set against each other.")),
    PLOT(false, T.n("Plots"), T.n("%s plots against %s.")),
    VOW(false, T.n("Vows"), T.n("%s has sworn vengeance on %s.")),
    HOME(false, T.n("Home"), T.n("%s serves at %s.")),
    ALLY(true, T.n("Allies"), T.n("%s and %s stand together.")),
    HATE(true, T.n("Hatreds"), T.n("%s hates %s.")),
    DEBT(true, T.n("Debts"), T.n("%s owes %s a life.")),
    BETRAYED(true, T.n("Betrayals"), T.n("%s betrayed %s."));

    final boolean stored;
    /** The name of the kind in a legend or a filter, and the sentence of one edge ({@code %s} the two people, in order). */
    final String label, sentence;

    Rel(boolean stored, String label, String sentence) {
      this.stored = stored;
      this.label = label;
      this.sentence = sentence;
    }

    static Rel of(int i) {
      return values()[Math.floorMod(i, values().length)];
    }
  }

  /** One edge of the graph as it is read: {@code a} to {@code b}, a weight 1 to 100. A node is a Nemesis, or a faction (NemesisData#factionNode). */
  record Edge(UUID a, UUID b, Rel kind, int w) {}

  static final int MAX_ALLIES = 4, MAX_HATES = 5, MAX_DEBTS = 3;
  /** Chances a day, per faction unless said otherwise. */
  static final double BEFRIEND_DAY = .035, BETRAY_DAY = .006, DEBT_DAY = .07, GHOST_DAY = .2, POISON_DAY = .12;
  static final int ALLY_W = 45, DEBT_W = 50, HATE_FOR_KIN = 75, FADE_EVERY = 7;
  /** The opinion a person holds of another faction: how far it moves for a death, and how it falls back to nothing (a point in {@link #OPINION_EVERY} days). */
  static final int OPINION_STEP = 6, OPINION_EVERY = 3, OPINION_SHOWN = 25;

  // ------------------------------------------------------------------ reading the graph

  static Bond find(NemesisData d, UUID a, UUID b, Rel kind) {
    for (var x : d.bonds) if (x.kind == kind && x.a.equals(a) && x.b.equals(b)) return x;
    return null;
  }

  /** An edge between the two in either direction (for the symmetric kinds). */
  static Bond between(NemesisData d, UUID a, UUID b, Rel kind) {
    var x = find(d, a, b, kind);
    return x != null ? x : find(d, b, a, kind);
  }

  static int count(NemesisData d, UUID id, Rel kind) {
    int c = 0;
    for (var x : d.bonds) if (x.kind == kind && (x.a.equals(id) || kind == Rel.ALLY && x.b.equals(id))) c++;
    return c;
  }

  /** Adds an edge or raises the one that is there. Returns it, or null when the person is at the limit of that kind or the graph is full of heavier ones. */
  static Bond tie(NemesisData d, UUID a, UUID b, Rel kind, int w, long now) {
    if (a == null || b == null || a.equals(b) || !kind.stored) return null;
    var have = kind == Rel.ALLY ? between(d, a, b, kind) : find(d, a, b, kind);
    if (have != null) {
      have.w = Math.max(have.w, Math.clamp(w, 1, 100));
      d.setDirty();
      return have;
    }
    int cap = kind == Rel.ALLY ? MAX_ALLIES : kind == Rel.HATE ? MAX_HATES : kind == Rel.DEBT ? MAX_DEBTS : 4;
    if (count(d, a, kind) >= cap || kind == Rel.ALLY && count(d, b, kind) >= cap) return null;
    if (d.bonds.size() >= NemesisData.BONDS) {
      Bond weakest = null;
      for (var x : d.bonds) if (weakest == null || x.w < weakest.w || x.w == weakest.w && x.since < weakest.since) weakest = x;
      if (weakest == null || weakest.w >= w) return null;
      d.bonds.remove(weakest);
    }
    var bond = new Bond(a, b, kind, w, now);
    d.bonds.add(bond);
    d.setDirty();
    return bond;
  }

  static void drop(NemesisData d, UUID a, UUID b, Rel kind) {
    d.bonds.removeIf(x -> x.kind == kind && (x.a.equals(a) && x.b.equals(b) || kind == Rel.ALLY && x.a.equals(b) && x.b.equals(a)));
    d.setDirty();
  }

  /**
   * Every edge that has one of the given records at an end, derived links and stored ones, each once. A symmetric link (kin, lovers, rivals)
   * is listed from the end with the smaller id. Edges to a faction are listed for opinions of {@link #OPINION_SHOWN} or more.
   */
  static List<Edge> edges(NemesisData d, Collection<Rec> of) {
    var out = new ArrayList<Edge>();
    var ids = new java.util.HashSet<UUID>();
    var pairs = new java.util.HashSet<String>();
    for (var r : of) ids.add(r.id);
    for (var r : of) {
      sym(d, out, pairs, r, r.kin, Rel.KIN, 100);
      sym(d, out, pairs, r, r.lover, Rel.LOVER, 100);
      sym(d, out, pairs, r, r.rival, Rel.RIVAL, r.feud ? 90 : 50);
      var m = d.get(r.mentor);
      if (m != null) out.add(new Edge(m.id, r.id, Rel.MENTOR, 80));
      var pl = d.get(r.plot);
      if (pl != null) out.add(new Edge(r.id, pl.id, Rel.PLOT, 70));
      var vw = d.get(r.vow);
      if (vw != null) out.add(new Edge(r.id, vw.id, Rel.VOW, 85));
      for (int f = 0; f < NemesisData.F; f++) {
        int o = r.opinion[f];
        if (Math.abs(o) >= OPINION_SHOWN && f != r.faction) out.add(new Edge(r.id, NemesisData.factionNode(f), o < 0 ? Rel.HATE : Rel.ALLY, Math.abs(o)));
      }
    }
    for (var b : d.bonds) if (ids.contains(b.a) || ids.contains(b.b)) out.add(new Edge(b.a, b.b, b.kind, b.w));
    return out;
  }

  private static void sym(NemesisData d, List<Edge> out, java.util.Set<String> pairs, Rec r, UUID other, Rel kind, int w) {
    if (other == null) return;
    var o = d.get(other);
    if (o == null) return;
    var lo = r.id.compareTo(o.id) < 0 ? r : o;
    var hi = lo == r ? o : r;
    if (pairs.add(kind.ordinal() + ":" + lo.id + ":" + hi.id)) out.add(new Edge(lo.id, hi.id, kind, w));
  }

  /** How many edges of the whole book (derived and stored) touch a person: the screen and the tests use it. */
  static int degree(NemesisData d, Rec r) {
    return edges(d, List.of(r)).size();
  }

  // ------------------------------------------------------------------ the daily step

  /** One in-game day of the bonds of a faction. Runs after the single links of {@link NemesisLife#day}. */
  static void day(NemesisData d, int f, long now, Random rng) {
    if (!NemesisLife.enabled) return;
    var list = new ArrayList<>(d.fac[f]);
    fade(d, f, now);
    befriend(d, list, f, now, rng);
    betrayals(d, f, now, rng);
    debts(d, f, now, rng);
    hatreds(d, list, now, rng);
    poisonings(d, list, f, now, rng);
    ghosts(d, list, f, now, rng);
    NemesisArc.daily(d, list, now, rng);
    NemesisFate.daily(d, list, now, rng);
    opinions(list, now);
  }

  /** Every weight loses a point a week; a bond at nothing, or with an end gone from the book or dead for a month, is dropped. */
  static void fade(NemesisData d, int f, long now) {
    long day = now / Nemesis.DAY;
    var it = d.bonds.iterator();
    boolean changed = false;
    while (it.hasNext()) {
      var b = it.next();
      var a = d.get(b.a);
      if (a == null && NemesisData.factionOf(b.a) < 0 || d.get(b.b) == null && NemesisData.factionOf(b.b) < 0) {
        it.remove();
        changed = true;
        continue;
      }
      if (a == null || a.faction != f) continue;
      if (Math.floorMod(day + b.a.hashCode(), FADE_EVERY) == 0) {
        b.w--;
        changed = true;
      }
      var other = d.get(b.b);
      boolean gone = a.state == State.DEAD && now - a.diedAt > 30 * Nemesis.DAY || other != null && other.state == State.DEAD && now - other.diedAt > 30 * Nemesis.DAY;
      if (b.w <= 0 || gone && b.kind != Rel.HATE || gone && b.w < 30) {
        it.remove();
        changed = true;
      }
    }
    if (changed) d.setDirty();
  }

  private static boolean free(Rec r) {
    return r.state == State.ALIVE && r.turned == null && r.rank >= 2;
  }

  /** Two captains of one clan that have fought side by side come to stand together. */
  static void befriend(NemesisData d, List<Rec> list, int f, long now, Random rng) {
    if (rng.nextDouble() >= BEFRIEND_DAY) return;
    var pool = new ArrayList<Rec>();
    for (var r : list) if (free(r) && count(d, r.id, Rel.ALLY) < MAX_ALLIES) pool.add(r);
    if (pool.size() < 2) return;
    var a = pool.get(rng.nextInt(pool.size()));
    Rec pick = null;
    int best = -1;
    for (var b : pool) {
      if (b == a || b.id.equals(a.rival) || a.id.equals(b.rival) || between(d, a.id, b.id, Rel.ALLY) != null || find(d, a.id, b.id, Rel.HATE) != null || find(d, b.id, a.id, Rel.HATE) != null) continue;
      // the ones that share a teacher, a rank or a temper are more likely to like each other
      int score = (a.id.equals(b.mentor) || b.id.equals(a.mentor) || a.mentor != null && a.mentor.equals(b.mentor) ? 3 : 0) + (a.rank == b.rank ? 2 : 0) + (NemesisArc.of(a) == NemesisArc.of(b) ? 1 : 0) + rng.nextInt(3);
      if (score > best) {
        best = score;
        pick = b;
      }
    }
    if (pick == null) return;
    if (tie(d, a.id, pick.id, Rel.ALLY, ALLY_W, now) == null) return;
    Nemesis.note(a, NemesisData.Beat.ALLIED, now, null, pick.name, 0);
    Nemesis.note(pick, NemesisData.Beat.ALLIED, now, null, a.name, 0);
    d.log(now, Chron.ALLIED, f, a.name, pick.name, a.rank);
  }

  /**
   * An ally strikes at an ally. The schemers do it far more often than the duellists. It wins on power and a surprise; the one betrayed is
   * killed or hurt, the pair are enemies for good, and the dead one's people swear against the betrayer ({@link NemesisLife#legacy}).
   */
  static void betrayals(NemesisData d, int f, long now, Random rng) {
    for (var b : new ArrayList<>(d.bonds)) {
      if (b.kind != Rel.ALLY) continue;
      var x = d.get(b.a);
      var y = d.get(b.b);
      if (x == null || y == null || x.faction != f || !free(x) || !free(y)) continue;
      Rec traitor = weight(x) >= weight(y) ? x : y;
      Rec victim = traitor == x ? y : x;
      double p = BETRAY_DAY * weight(traitor) * (traitor.id.equals(victim.kin) || traitor.id.equals(victim.lover) ? .2 : 1);
      if (rng.nextDouble() >= p) continue;
      betray(d, traitor, victim, now, rng);
    }
  }

  /** How readily a temper turns on a friend. */
  private static double weight(Rec r) {
    return switch (NemesisArc.of(r)) {
      case SCHEMER -> 5;
      case COLLECTOR, COWARD -> 2;
      case ZEALOT, TACTICIAN -> 1;
      case BERSERKER -> .7;
      case DUELIST -> .15;
    };
  }

  static void betray(NemesisData d, Rec traitor, Rec victim, long now, Random rng) {
    drop(d, traitor.id, victim.id, Rel.ALLY);
    tie(d, traitor.id, victim.id, Rel.BETRAYED, 60, now);
    tie(d, victim.id, traitor.id, Rel.HATE, 85, now);
    d.log(now, Chron.BETRAYAL, traitor.faction, traitor.name, victim.name, traitor.rank);
    Nemesis.note(traitor, NemesisData.Beat.BETRAYED, now, null, victim.name, 0);
    Nemesis.note(victim, NemesisData.Beat.BETRAYED_BY, now, null, traitor.name, 0);
    double pt = Nemesis.power(traitor) + 20 + rng.nextGaussian() * Nemesis.DUEL_NOISE, pv = Nemesis.power(victim) + rng.nextGaussian() * Nemesis.DUEL_NOISE;
    if (pt > pv) {
      Nemesis.gain(traitor, Nemesis.XP_DUEL);
      traitor.won++;
      victim.lost++;
      if (rng.nextBoolean()) Nemesis.kill(d, victim, now, 6, traitor.name);
      else {
        victim.state = State.WOUNDED;
        victim.until = now + (3 + rng.nextInt(4)) * Nemesis.DAY;
        victim.vow = traitor.id;
        Nemesis.scar(victim);
      }
    } else {
      // the knife missed: the betrayed one is the stronger and the traitor pays
      Nemesis.gain(victim, Nemesis.XP_DUEL);
      victim.won++;
      traitor.lost++;
      traitor.fear = Math.min(100, traitor.fear + 20);
      traitor.state = State.WOUNDED;
      traitor.until = now + (3 + rng.nextInt(3)) * Nemesis.DAY;
      Nemesis.scar(traitor);
    }
    d.pend |= 1 << traitor.faction;
    d.setDirty();
  }

  /** A debt of a life is paid back, now and then, with a favour in the war for the seats; the debtor and the creditor then stand together. */
  static void debts(NemesisData d, int f, long now, Random rng) {
    for (var b : new ArrayList<>(d.bonds)) {
      if (b.kind != Rel.DEBT) continue;
      var debtor = d.get(b.a);
      var creditor = d.get(b.b);
      if (debtor == null || creditor == null || debtor.faction != f || !free(debtor) || creditor.state == State.DEAD) continue;
      if (rng.nextDouble() >= DEBT_DAY) continue;
      d.bonds.remove(b);
      Nemesis.gain(creditor, 25);
      Nemesis.note(debtor, NemesisData.Beat.DEBT, now, null, creditor.name, 1);
      d.log(now, Chron.DEBT_PAID, f, debtor.name, creditor.name, debtor.rank);
      tie(d, debtor.id, creditor.id, Rel.ALLY, ALLY_W + 10, now);
    }
  }

  /** A hate that has grown heavy between two of one rank becomes a feud; a hate against the one above becomes a plot. */
  static void hatreds(NemesisData d, List<Rec> list, long now, Random rng) {
    for (var b : d.bonds) {
      if (b.kind != Rel.HATE || b.w < 60) continue;
      var a = d.get(b.a);
      var t = d.get(b.b);
      if (a == null || t == null || a.faction != t.faction || !free(a) || !free(t) || !list.contains(a)) continue;
      if (a.rank == t.rank && a.rival == null && t.rival == null && !a.id.equals(t.kin) && !a.id.equals(t.lover)) {
        a.rival = t.id;
        t.rival = a.id;
        a.feud = t.feud = true;
        d.log(now, Chron.FEUD_SWORN, a.faction, a.name, t.name, a.rank);
      } else if (a.rank + 1 == t.rank && a.plot == null && t.rank < Nemesis.MAX_RANK && !t.id.equals(a.mentor) && !t.id.equals(a.kin) && !t.id.equals(a.lover)) a.plot = t.id;
    }
  }

  /** A schemer with a recruit of its own clan in the field poisons the well: the recruit's loyalty to its player falls. */
  static void poisonings(NemesisData d, List<Rec> list, int f, long now, Random rng) {
    for (var s : list) {
      if (!free(s) || NemesisArc.of(s) != NemesisArc.Type.SCHEMER || rng.nextDouble() >= POISON_DAY) continue;
      Rec target = null;
      for (var o : list) if (o != s && o.turned != null && o.state == State.ALIVE && o.rank <= s.rank && (target == null || o.loyalty < target.loyalty)) target = o;
      if (target == null) continue;
      NemesisLife.mistreated(target, 6);
      Nemesis.note(s, NemesisData.Beat.BETRAYED, now, null, target.name, 2);
      d.log(now, Chron.POISONED, f, s.name, target.name, s.rank);
    }
  }

  /** The dead who were killed by a friend and had business left walk at their graves, and frighten the one who killed them. */
  static void ghosts(NemesisData d, List<Rec> list, int f, long now, Random rng) {
    for (var g : list) {
      if (!g.ghost) continue;
      if (g.state != State.DEAD || now - g.diedAt > 20 * Nemesis.DAY) {
        g.ghost = false;
        d.setDirty();
        continue;
      }
      if (rng.nextDouble() >= GHOST_DAY) continue;
      Rec killer = null;
      for (var o : d.fac[g.faction]) if (o.name.equals(g.by) && o.state != State.DEAD) killer = o;
      if (killer == null) for (var o : d.byId.values()) if (o.name.equals(g.by) && o.state != State.DEAD) killer = o;
      d.log(now, Chron.GHOST, g.faction, g.name, killer == null ? "" : killer.name, g.rank);
      if (killer != null) killer.fear = Math.min(100, killer.fear + 6);
    }
  }

  // ------------------------------------------------------------------ what grief does

  /**
   * A Nemesis died. Those who were close to it (its lover, kin, teacher, protégés and allies) turn their hate on whoever killed it, when that
   * was a Nemesis, and their clan's opinion of the killer's clan falls. A death by a friend's hand or an execution may leave a ghost.
   */
  static void grief(NemesisData d, Rec dead, long now, int how, String by) {
    Rec killer = by.isEmpty() ? null : d.find(by);
    if (killer != null && !killer.name.equalsIgnoreCase(by)) killer = null;
    var mourners = new ArrayList<Rec>();
    for (var o : d.fac[dead.faction]) if (o != dead && o.state != State.DEAD && o.state != State.RETIRED && (isNear(d, o, dead) || between(d, o.id, dead.id, Rel.ALLY) != null)) mourners.add(o);
    if (killer != null && killer != dead) {
      for (var o : mourners) {
        if (o == killer) continue;
        int w = dead.id.equals(o.lover) ? 90 : dead.id.equals(o.kin) ? HATE_FOR_KIN : dead.id.equals(o.mentor) || o.id.equals(dead.mentor) ? 60 : 40;
        tie(d, o.id, killer.id, Rel.HATE, w, now);
        if (killer.faction != o.faction) o.opinion[killer.faction] = Math.max(-100, o.opinion[killer.faction] - 2 * OPINION_STEP);
      }
    }
    // the killers that were friends are the ones the dead come back for
    if ((how == 5 || how == 6 || how == 7) && (dead.lover != null || dead.kin != null || dead.mentor != null || !mourners.isEmpty()) && Math.floorMod(dead.seed >>> 5, 2) == 0) dead.ghost = true;
    d.setDirty();
  }

  private static boolean isNear(NemesisData d, Rec o, Rec dead) {
    return dead.id.equals(o.lover) || dead.id.equals(o.kin) || dead.id.equals(o.mentor) || o.id.equals(dead.mentor);
  }

  /** What each person feels about the other factions falls back towards nothing, a point in {@link #OPINION_EVERY} days. */
  static void opinions(List<Rec> list, long now) {
    long day = now / Nemesis.DAY;
    if (Math.floorMod(day, OPINION_EVERY) != 0) return;
    for (var r : list) for (int f = 0; f < r.opinion.length; f++) if (r.opinion[f] != 0) r.opinion[f] += r.opinion[f] > 0 ? -1 : 1;
  }

  // ------------------------------------------------------------------ words

  static Component describe(NemesisData d, Edge e, Rec viewpoint) {
    var a = name(d, e.a);
    var b = name(d, e.b);
    return T.tr(e.kind.sentence, a, b);
  }

  /** One beat of a life in words, for the timeline of the dossier. */
  static Component beat(Rec n, NemesisData.BeatRec b) {
    var a = b.a.isEmpty() ? T.tr("someone") : Component.literal(b.a);
    return switch (b.kind) {
      case RAISED -> T.tr("Came up in the clan.");
      case PROMOTED -> T.tr("Rose to %s.", Nemesis.rankName(n.bloc(), b.n));
      case MET -> T.tr("Met you.");
      case KILLED_YOU -> T.tr("Killed you.");
      case YOU_FLED -> T.tr("You ran from it.");
      case SCARRED -> T.tr("Was scarred.");
      case SPARED -> T.tr("You spared it.");
      case HUMBLED -> T.tr("Was shamed by you.");
      case BETRAYED_BY -> T.tr("Was betrayed by %s.", a);
      case BETRAYED -> b.n == 2 ? T.tr("Poisoned the people around %s.", a) : T.tr("Betrayed %s.", a);
      case AVENGED -> T.tr("Avenged a death on %s.", a);
      case ADAPTED -> T.tr("Learned to shrug off %s.", T.tr(NemesisArc.CLASS_NAME[Math.floorMod(b.n, NemesisArc.CLASSES)]));
      case ROBBED -> T.tr("Took a trophy from %s.", a);
      case EXILED -> b.n == 1 ? T.tr("Was driven out by a forged proof.") : T.tr("Left the clan.");
      case RETURNED -> b.n == 2 ? T.tr("Turned on the one who spared it.") : T.tr("Came back to serve the one who spared it.");
      case DEBT -> T.tr("Repaid a life to %s.", a);
      case ALLIED -> T.tr("Swore to stand with %s.", a);
      case LOST_KIN -> b.a.isEmpty() ? T.tr("Lost one of its own to you.") : T.tr("Lost %s, and swore to find who did it.", a);
      case RETIRED -> T.tr("Laid its arms down.");
      case DEFEATED -> b.a.isEmpty() ? T.tr("Fell.") : T.tr("Fell to %s.", a);
      case GHOSTED -> T.tr("Was seen at its grave.");
    };
  }

  static Component name(NemesisData d, UUID id) {
    int f = NemesisData.factionOf(id);
    if (f >= 0) return Denizens.FACTIONS[f].title();
    var r = d.get(id);
    return r == null ? T.tr("someone") : Component.literal(r.name);
  }
}
