package br.noctis;

import static br.noctis.Realm.ACCORD;
import static br.noctis.Realm.ALLIANCE;
import static br.noctis.Realm.CLAIM;
import static br.noctis.Realm.FOOD;
import static br.noctis.Realm.G;
import static br.noctis.Realm.HUNT;
import static br.noctis.Realm.MARRIAGE;
import static br.noctis.Realm.PLUNDER;
import static br.noctis.Realm.PURGE;
import static br.noctis.Realm.REVENGE;
import static br.noctis.Realm.SUBJUGATE;
import static br.noctis.Realm.TRIBUTE;
import static br.noctis.Realm.TRUCE;
import static br.noctis.WorldBrain.F;

import java.util.ArrayList;
import br.noctis.Realm.Ch;
import br.noctis.WorldBrain.SState;
import br.noctis.WorldBrain.Stance;
import java.util.UUID;
import net.minecraft.server.MinecraftServer;

/**
 * Treaties, incidents, wars and sieges (docs/FACTION_AI.md 4.3, 4.10, 4.11 and section 14). Relations move on border incidents,
 * caravans taken and rumours believed; they harden into treaties with terms and an end, or into a war with a goal, a score and
 * an end of its own. A war is fought in sieges, staged as muster, march, siege and assault, each of them visible: the host
 * walks the road as a party, the settlement is besieged, an ally may send relief, and the result writes back to the brain
 * (the garrison, the walls, the owner of the region, the grudge) and to the chronicle.
 *
 * <p>The three pacts do it differently: the courts scheme and marry and lie, the packs fight over ground and challenge each
 * other, the Order musters crusades against the unclean and keeps the federation together.
 */
final class Diplomacy {
  private Diplomacy() {}

  /** Days of a war after which the sides are tired. */
  static final int WAR_MIN_DAYS = 6, WAR_MAX_DAYS = 22;
  /** Blocks within which two factions can touch each other. */
  static final int REACH = 1900;
  /** A faction that has just made peace does not start a war for this many days. */
  static final int REST_DAYS = 4;
  /** Chance in percent per step that a faction that wants a war starts one. */
  static final double WAR_CHANCE = 0.45;

  static WorldBrain.Settlement capital(WorldBrain b, int f) {
    WorldBrain.Settlement best = null;
    for (var s : b.settlements.values()) {
      if (s.faction != f || s.state == SState.FALLEN.ordinal()) continue;
      if (best == null || s.tier > best.tier || (s.tier == best.tier && s.id.compareTo(best.id) < 0)) best = s;
    }
    return best;
  }

  private static WorldBrain gapOf;
  private static int[] gaps;

  /** The settlements changed or a new cycle began: the next {@link #gap} reads the world again. */
  static void invalidate() {
    gaps = null;
  }

  /** Distance in blocks between the two closest settlements of two factions in one dimension, or Integer.MAX_VALUE when they never share one. One pass over the settlements per cycle gives every pair. */
  static int gap(WorldBrain b, int a, int c) {
    if (gaps == null || gapOf != b) {
      var m = new double[F * F];
      java.util.Arrays.fill(m, Double.MAX_VALUE);
      var live = new ArrayList<WorldBrain.Settlement>();
      for (var s : b.settlements.values()) if (s.state != SState.FALLEN.ordinal()) live.add(s);
      for (int i = 0; i < live.size(); i++) {
        var s = live.get(i);
        for (int j = i + 1; j < live.size(); j++) {
          var t = live.get(j);
          if (t.dim != s.dim || t.faction == s.faction) continue;
          double dx = s.x - t.x, dz = s.z - t.z, d = dx * dx + dz * dz;
          int k = s.faction * F + t.faction, k2 = t.faction * F + s.faction;
          if (d < m[k]) m[k] = m[k2] = d;
        }
      }
      gaps = new int[F * F];
      for (int i = 0; i < F * F; i++) gaps[i] = m[i] == Double.MAX_VALUE ? Integer.MAX_VALUE : (int) Math.sqrt(m[i]);
      gapOf = b;
    }
    return gaps[a * F + c];
  }

  /** A faction down to this many settlements is not besieged any more: it kneels instead (the world keeps its nine voices). */
  static final int LAST_HOLDS = 2;

  /** Settlements of a faction that still stand. */
  static int live(WorldBrain b, int f) {
    int n = 0;
    for (var s : b.settlements.values()) if (s.faction == f && s.state != SState.FALLEN.ordinal()) n++;
    return n;
  }

  static int strength(WorldBrain b, int f) {
    return b.factions[f].strength;
  }

  // ------------------------------------------------------------------ the step

  static void step(MinecraftServer server, Realm r, WorldBrain b, long now) {
    long day = now / Realm.DAY;
    if (now % Realm.DAY < Realm.DIPLO) drift(r, b, now);
    flips(r, b, now);
    treaties(r, b, now);
    incidents(r, b, now);
    sympathies(r, b, now);
    spies(r, b, now);
    mood(r, b, now);
    wars(r, b, now);
    sieges(server, r, b, now);
    declare(r, b, now);
    pacts(r, b, now, day);
  }

  // ------------------------------------------------------------------ the lasting pull on relations

  /** What a pair's relation is pulled toward, relative to its natural value: a war pins it low, treaties hold it up, a marriage warms it. */
  static int target(Realm r, WorldBrain b, int a, int c) {
    int base = WorldBrain.baseline(a, c);
    if (r.atWar(a, c)) return Math.min(0, -62 - base);
    int goal = 0;
    var t = r.between(a, c);
    if (t != null) goal = switch (t.kind) {
      case TRUCE -> Math.max(0, -35 - base);
      case ACCORD -> 15;
      default -> 28;
    };
    if (r.treaty(a, c, MARRIAGE) != null) goal = Math.max(goal, 12);
    return goal;
  }

  /** A change of state (war, truce, treaty): the pull and the relation follow at once. */
  static void relax(Realm r, WorldBrain b, int a, int c, long now) {
    b.setBias(a, c, target(r, b, a, c));
    int settled = b.settled(a, c);
    if (r.atWar(a, c)) b.setRelation(a, c, Math.min(b.relation(a, c), settled), now);
    else if (settled > b.relation(a, c) && r.between(a, c) != null) b.setRelation(a, c, settled, now);
  }

  /** Once a day every pair's pull moves a point toward where it belongs. A grudge of the past fades by a point a day. */
  private static void drift(Realm r, WorldBrain b, long now) {
    for (int a = 0; a < F; a++)
      for (int c = a + 1; c < F; c++) {
        int cur = b.biasOf(a, c), tg = target(r, b, a, c);
        if (cur != tg) b.setBias(a, c, r.atWar(a, c) ? tg : cur + Integer.signum(tg - cur));
      }
  }

  /** Makes a pair like each other less for good: a one-off drop in the relation and a smaller drop in its natural level. */
  static void sour(Realm r, WorldBrain b, int a, int c, int rel, int lasting, long now) {
    b.shiftRelation(a, c, -rel, now);
    if (lasting != 0) b.setBias(a, c, b.biasOf(a, c) - lasting);
  }

  // ------------------------------------------------------------------ what the brain saw

  /** Ground that changed hands in the brain's own influence cycle becomes history and a grievance. */
  private static void flips(Realm r, WorldBrain b, long now) {
    int n = 0;
    for (var it = b.history.descendingIterator(); it.hasNext() && n < 4; ) {
      var c = it.next();
      if (c.time() <= r.lastFlipSeen) break;
      n++;
      if (c.from() >= 0 && c.to() >= 0 && c.from() != c.to()) {
        r.write(now, Ch.FLIP, c.to(), c.from(), c.dim(), c.rx() * WorldBrain.CELL + WorldBrain.CELL / 2, c.rz() * WorldBrain.CELL + WorldBrain.CELL / 2, 0, "");
        r.fac[c.from()].grief[c.to()] = Math.min(100, r.fac[c.from()].grief[c.to()] + 8);
        r.fac[c.from()].anger = Math.min(100, r.fac[c.from()].anger + 3);
        sour(r, b, c.from(), c.to(), 2, 1, now);
        r.count(Realm.Stat.FLIPS_SEEN);
      }
    }
    if (!b.history.isEmpty()) r.lastFlipSeen = Math.max(r.lastFlipSeen, b.history.peekLast().time());
  }

  // ------------------------------------------------------------------ treaties

  private static void treaties(Realm r, WorldBrain b, long now) {
    for (int i = r.treaties.size() - 1; i >= 0; i--) {
      var t = r.treaties.get(i);
      boolean broke = false;
      // a tribute is paid every step, a twentieth of the day's amount
      if (t.kind == TRIBUTE) {
        int pay = Math.max(1, t.amount / 20);
        int took = Economy.spend(b, t.b, t.good, pay);
        Economy.add(b.factions[t.a], t.good, took);
        if (took < pay) {
          t.strikes++;
          if (t.strikes >= 6) broke = true;
        }
        if (now % Realm.DAY < Realm.DIPLO && took > 0) r.count(Realm.Stat.TRIBUTES);
      }
      if (t.kind == ALLIANCE && b.relation(t.a, t.b) < 20) broke = true;
      if (t.kind == MARRIAGE && now % Realm.DAY < Realm.DIPLO && r.chance(2.2)) {
        r.write(now, Ch.MARRIAGE_END, t.a, t.b, -1, 0, 0, 0, "");
        sour(r, b, t.a, t.b, 22, 6, now);
        r.fac[t.a].grief[t.b] = Math.min(100, r.fac[t.a].grief[t.b] + 20);
        r.fac[t.b].grief[t.a] = Math.min(100, r.fac[t.b].grief[t.a] + 20);
        r.treaties.remove(i);
        continue;
      }
      if (broke) {
        r.write(now, Ch.TREATY_BROKEN, t.kind == TRIBUTE ? t.b : t.a, t.kind == TRIBUTE ? t.a : t.b, -1, 0, 0, 0, "");
        r.count(Realm.Stat.BREACHES);
        r.treaties.remove(i);
        sour(r, b, t.a, t.b, 18, 10, now);
        continue;
      }
      if (now >= t.expires) {
        boolean renew = (t.kind == ACCORD || t.kind == ALLIANCE) && b.relation(t.a, t.b) >= 20;
        if (renew) t.expires = now + (20 + r.rnd(20)) * Realm.DAY;
        else {
          if (t.kind != TRIBUTE || r.rnd(3) == 0) r.write(now, Ch.TREATY_END, t.a, t.b, -1, 0, 0, 0, "");
          r.treaties.remove(i);
        }
      }
    }
  }

  static Realm.Treaty sign(Realm r, WorldBrain b, int kind, int a, int c, long now, int days, int good, int amount) {
    if (r.treaties.size() >= Realm.MAX_TREATIES || (kind != TRIBUTE && r.treaty(a, c, kind) != null)) return null;
    var t = new Realm.Treaty();
    t.kind = kind;
    t.a = a;
    t.b = c;
    t.good = good;
    t.amount = amount;
    t.start = now;
    t.expires = now + (long) days * Realm.DAY;
    r.treaties.add(t);
    if (kind != TRIBUTE) relax(r, b, a, c, now);
    r.count(Realm.Stat.TREATIES);
    switch (kind) {
      case TRUCE -> r.write(now, Ch.TRUCE, a, c, -1, 0, 0, days, "");
      case ACCORD -> r.write(now, Ch.ACCORD, a, c, -1, 0, 0, 0, "");
      case ALLIANCE -> r.write(now, Ch.ALLIANCE, a, c, -1, 0, 0, 0, "");
      case MARRIAGE -> r.write(now, Ch.MARRIAGE, a, c, -1, 0, 0, 0, "");
      default -> {}
    }
    r.setDirty();
    return t;
  }

  // ------------------------------------------------------------------ incidents on the border

  /** Counts the regions two factions both press on; a border with more of them has more trouble. */
  static int[] contest(WorldBrain b) {
    int[] n = new int[F * F];
    for (var rg : b.regions.values()) {
      if (!rg.contested) continue;
      int top = -1, second = -1;
      for (int f = 0; f < F; f++) {
        if (rg.inf[f] < WorldBrain.CONTEST_MIN) continue;
        if (top < 0 || rg.inf[f] > rg.inf[top]) {
          second = top;
          top = f;
        } else if (second < 0 || rg.inf[f] > rg.inf[second]) second = f;
      }
      if (top >= 0 && second >= 0) {
        n[top * F + second]++;
        n[second * F + top]++;
      }
    }
    return n;
  }

  private static void incidents(Realm r, WorldBrain b, long now) {
    int[] n = contest(b);
    for (int a = 0; a < F; a++)
      for (int c = a + 1; c < F; c++) {
        int cells = n[a * F + c];
        if (cells == 0) continue;
        var t = r.between(a, c);
        double mult = t == null ? 1 : switch (t.kind) {
          case TRUCE -> 0.3;
          case ACCORD -> 0.12;
          default -> 0.02;
        };
        int bloc = WorldBrain.bloc(a);
        if (bloc == WorldBrain.bloc(c)) mult *= bloc == 1 ? 1.8 : bloc == 0 ? 1.1 : 0.6;
        if (r.atWar(a, c)) mult = 0;
        double p = 0.35 * Math.min(8, cells) * mult * (b.relation(a, c) <= -25 ? 1.6 : 1);
        if (!r.chance(p)) continue;
        // the incident happens at a contested region of the pair
        WorldBrain.Region at = null;
        for (var rg : b.regions.values()) if (rg.contested && rg.inf[a] >= WorldBrain.CONTEST_MIN && rg.inf[c] >= WorldBrain.CONTEST_MIN) {
          at = rg;
          break;
        }
        int dim = at == null ? -1 : at.dim();
        int x = at == null ? 0 : at.rx() * WorldBrain.CELL + 32, z = at == null ? 0 : at.rz() * WorldBrain.CELL + 32;
        var s = at == null ? null : b.nearest(b.dims.get(Math.min(dim, b.dims.size() - 1)), x, z, 600);
        r.write(now, Ch.INCIDENT, a, c, dim, x, z, 0, s == null ? "" : s.site);
        r.count(Realm.Stat.INCIDENTS);
        int hit = 3 + r.rnd(4);
        sour(r, b, a, c, hit, r.rnd(2), now);
        r.fac[a].grief[c] = Math.min(100, r.fac[a].grief[c] + 5 + r.rnd(4));
        r.fac[c].grief[a] = Math.min(100, r.fac[c].grief[a] + 5 + r.rnd(4));
        r.fac[a].anger = Math.min(100, r.fac[a].anger + 3);
        r.fac[c].anger = Math.min(100, r.fac[c].anger + 3);
        if (t != null && t.kind <= ACCORD) t.strikes++;
        if (t != null && t.strikes >= 3 && t.kind == TRUCE) {
          // a truce that three incidents have worn out ends, and the one that gave the last offence is the breaker
          int breaker = r.rnd(2) == 0 ? a : c;
          r.write(now, Ch.TREATY_BROKEN, breaker, breaker == a ? c : a, -1, 0, 0, 0, "");
          r.count(Realm.Stat.BREACHES);
          r.treaties.remove(t);
          relax(r, b, a, c, now);
        }
      }
  }

  // ------------------------------------------------------------------ likes and dislikes

  /** Shared enemies draw two factions together; the hungry resent the fed; old grievances cool. */
  private static void sympathies(Realm r, WorldBrain b, long now) {
    for (int a = 0; a < F; a++) {
      var fa = r.fac[a];
      for (int c = 0; c < F; c++) {
        if (c == a) continue;
        if (fa.grief[c] > 0 && r.rnd(10) == 0) fa.grief[c]--;
        if (c < a) continue;
        int shared = 0;
        for (int x = 0; x < F; x++) if (x != a && x != c && b.relation(a, x) <= -40 && b.relation(c, x) <= -40) shared++;
        if (shared > 0 && b.relation(a, c) < 40 && r.rnd(12) == 0) b.setBias(a, c, b.biasOf(a, c) + 1);
        var t = r.between(a, c);
        if (t != null && t.kind >= ACCORD && r.rnd(8) == 0) b.shiftRelation(a, c, 1, now);
        // a hungry faction next to a fed one that is not its friend resents it
        var fc = r.fac[c];
        if (((fa.need & fc.surplus & 3) != 0 || (fc.need & fa.surplus & 3) != 0) && b.relation(a, c) < 20 && r.rnd(12) == 0) sour(r, b, a, c, 1, 0, now);
      }
    }
  }

  // ------------------------------------------------------------------ spies and intelligence

  private static void spies(Realm r, WorldBrain b, long now) {
    for (int a = 0; a < F; a++) {
      var fa = r.fac[a];
      // silver buys a spy when the faction is afraid or angry
      if (fa.spies < 3 && fa.fear + fa.anger >= 70 && Economy.get(b.factions[a], Realm.SILVER) > Economy.reserve(b, a, Realm.SILVER) * 0.8f && r.rnd(30) == 0) {
        Economy.spend(b, a, Realm.SILVER, 20);
        fa.spies++;
      }
      if (fa.spies == 0 || r.rnd(8) != 0) continue;
      // the spy watches the faction it likes least
      int target = -1, worst = 1;
      for (int c = 0; c < F; c++) if (c != a && b.relation(a, c) < worst) {
        worst = b.relation(a, c);
        target = c;
      }
      if (target < 0 || gap(b, a, target) > REACH) continue;
      if (r.chance(7)) {
        var s = capital(b, target);
        r.write(now, Ch.SPY_CAUGHT, target, a, s, 0);
        r.count(Realm.Stat.SPIES_CAUGHT);
        sour(r, b, a, target, 4, 1, now);
        r.fac[target].grief[a] = Math.min(100, r.fac[target].grief[a] + 6);
        fa.spies--;
        continue;
      }
      // what the spy brings back is the truth
      var ft = b.factions[target];
      int weak = Math.clamp(100 - ft.strength / 8, 0, 100);
      fa.intel[target] = weak;
      if ((r.fac[target].need & 3) != 0) Gossip.start(r, Realm.W_STARVING, target, -1, 92, a, now);
      else if (weak > 70) Gossip.start(r, Realm.W_WEAK, target, -1, 90, a, now);
    }
  }

  // ------------------------------------------------------------------ mood and stance

  private static void mood(Realm r, WorldBrain b, long now) {
    int[] str = new int[F];
    for (int f = 0; f < F; f++) str[f] = b.factions[f].strength;
    for (int f = 0; f < F; f++) {
      var fc = r.fac[f];
      int besieged = 0;
      for (var s : r.sieges) if (s.defender == f && s.phase >= Realm.INVEST) besieged++;
      int stronger = 0, worst = 0;
      for (int c = 0; c < F; c++) {
        if (c == f || gap(b, f, c) > REACH) continue;
        if (b.relation(f, c) <= -25 && str[c] > str[f] * 1.4) stronger++;
        worst = Math.max(worst, fc.grief[c]);
      }
      fc.fear = Math.clamp(fc.fear + besieged * 6 + stronger * 2 - 2, 0, 100);
      fc.anger = Math.clamp(fc.anger + (worst >= 40 ? 2 : 0) - 1, 0, 100);
      int stance;
      boolean ritual = false;
      for (var e : r.events) if (e.a == f && e.phase == 1 && Director.ritual(e.kind)) ritual = true;
      int myRank = 0;
      for (int c = 0; c < F; c++) if (str[c] > str[f]) myRank++;
      if (besieged > 0) stance = Stance.BESIEGED.ordinal();
      else if (ritual) stance = Stance.RITUAL.ordinal();
      else if (r.warsOf(f) > 0 && warsAggressor(r, f)) stance = Stance.HUNTING.ordinal();
      else if (fc.hope >= 50 && fc.need == 0 && myRank <= F / 2 && fc.fear < 40) stance = Stance.EXPANSIONIST.ordinal();
      else stance = Stance.DEFENSIVE.ordinal();
      if (b.factions[f].stance != stance) {
        b.factions[f].stance = stance;
        b.setDirty();
      }
    }
  }

  private static boolean warsAggressor(Realm r, int f) {
    for (var w : r.wars) if (w.a == f) return true;
    return false;
  }

  // ------------------------------------------------------------------ declaring war

  private static int goalFor(Realm r, WorldBrain b, int a, int c, int cells) {
    int ba = WorldBrain.bloc(a), bc = WorldBrain.bloc(c);
    var fa = r.fac[a];
    if (ba == 2 && bc != 2) return PURGE;
    if ((fa.need & 3) != 0 && ((r.fac[c].surplus & fa.need) != 0 || fa.famine >= 6)) return PLUNDER;
    if (ba == 1 && bc == 1) return HUNT;
    if (fa.grief[c] >= 50) return REVENGE;
    if (cells > 0) return CLAIM;
    if (b.factions[a].strength > b.factions[c].strength * 1.5) return SUBJUGATE;
    return fa.need != 0 ? PLUNDER : CLAIM;
  }

  /** How much a faction wants a war with another, 0 and up; below 40 it will not. */
  static int appetite(Realm r, WorldBrain b, int a, int c, int cells) {
    var fa = r.fac[a];
    int rel = b.relation(a, c);
    if (rel > -25) return 0;
    int s = (-rel) / 2 + fa.grief[c] * 6 / 10;
    if ((fa.need & r.fac[c].surplus) != 0) s += 18;
    if ((fa.need & 3) != 0) s += 12;
    int sa = b.factions[a].strength, sc = b.factions[c].strength;
    if (sc < sa * 0.9) s += 12;
    else if (sc > sa * 1.5) s -= 25;
    s += Math.min(15, cells * 3);
    s += fa.intel[c] / 8;
    int ba = WorldBrain.bloc(a), bc = WorldBrain.bloc(c);
    if (ba == 2 && bc != 2) s += 14; // the Order has a crusade ready
    if (ba == 0 && bc == 2 && (fa.need & 2) != 0) s += 12; // the courts raid mortals for blood
    if (ba == 1 && bc == 1) s += cells * 2; // the packs are territorial
    // the friends of the target make it dear
    for (int x = 0; x < F; x++) if (x != a && x != c) {
      var t = r.treaty(c, x, ALLIANCE);
      if (t != null && b.factions[x].strength > sa / 2 && b.relation(a, x) < 20) s -= 8;
    }
    return s;
  }

  private static void declare(Realm r, WorldBrain b, long now) {
    if (r.wars.size() >= Realm.MAX_WARS) return;
    int[] n = contest(b);
    long day = now / Realm.DAY;
    for (int a = 0; a < F; a++) {
      var fa = r.fac[a];
      int limit = WorldBrain.bloc(a) == 2 ? 2 : 1;
      if (r.warsOf(a) >= limit || now - fa.lastWar < REST_DAYS * Realm.DAY || day < 2) continue;
      if (b.factions[a].strength == 0) continue;
      boolean eager = b.factions[a].stance == Stance.EXPANSIONIST.ordinal() || b.factions[a].stance == Stance.HUNTING.ordinal() || fa.famine >= 6 || fa.anger >= 55;
      if (!eager || !r.chance(WAR_CHANCE * (fa.famine >= 6 ? 3 : 1))) continue;
      int best = -1, bestScore = 0, bestCells = 0;
      for (int c = 0; c < F; c++) {
        if (c == a || r.atWar(a, c) || r.between(a, c) != null || gap(b, a, c) > REACH) continue;
        if (now - r.fac[c].lastWar < REST_DAYS * 2L * Realm.DAY || live(b, c) <= LAST_HOLDS + 1) continue; // the beaten and the small are left to mend
        if (r.wars.size() >= Realm.MAX_WARS) break;
        int cells = n[a * F + c];
        int s = appetite(r, b, a, c, cells);
        if (s > bestScore) {
          bestScore = s;
          best = c;
          bestCells = cells;
        }
      }
      if (best < 0 || bestScore < 40) continue;
      var w = new Realm.War();
      w.a = a;
      w.b = best;
      w.goal = goalFor(r, b, a, best, bestCells);
      w.start = now;
      w.last = now;
      r.wars.add(w);
      r.count(Realm.Stat.WARS);
      fa.lastWar = now;
      r.fac[best].lastWar = Math.max(r.fac[best].lastWar, now - 2 * Realm.DAY);
      relax(r, b, a, best, now);
      r.write(now, w.goal == PURGE ? Ch.CRUSADE : Ch.WAR, a, best, -1, 0, 0, w.goal, "");
      // the friends of each side march with them
      for (var t : r.treaties) {
        if (t.kind != ALLIANCE) continue;
        for (int side = 0; side < 2; side++) {
          int self = side == 0 ? a : best, other = side == 0 ? best : a;
          if (!t.has(self)) continue;
          int ally = t.other(self);
          if (ally == other || r.atWar(ally, other) || r.warsOf(ally) >= 1 || !r.chance(55)) continue;
          if (r.wars.size() >= Realm.MAX_WARS) break;
          var j = new Realm.War();
          j.a = side == 0 ? ally : other;
          j.b = side == 0 ? other : ally;
          j.goal = w.goal;
          j.start = now;
          j.last = now;
          if (j.a == other) {
            // a defender's ally attacks the aggressor
            j.a = ally;
            j.b = a;
          }
          if (r.atWar(j.a, j.b)) continue;
          r.wars.add(j);
          r.count(Realm.Stat.WARS);
          relax(r, b, j.a, j.b, now);
        }
      }
      // a war ends every treaty between the two
      final int side1 = a, side2 = best;
      r.treaties.removeIf(t -> t.has(side1) && t.has(side2) && t.kind != TRIBUTE);
      Gossip.start(r, Realm.W_WAR, a, best, 96, a, now);
    }
  }

  // ------------------------------------------------------------------ the war itself

  private static void wars(Realm r, WorldBrain b, long now) {
    for (int i = r.wars.size() - 1; i >= 0; i--) {
      var w = r.wars.get(i);
      var fa = b.factions[w.a];
      var fb = b.factions[w.b];
      // upkeep: a host eats steel and food, a war drains both purses (a few times a day, not every step)
      if (r.rnd(5) == 0) {
        if (r.sieges.stream().anyMatch(s -> w.id.equals(s.war))) {
          Economy.spend(b, w.a, Realm.STEEL, 2);
          Economy.spend(b, w.a, FOOD, 3);
          Economy.spend(b, w.a, Realm.SILVER, 1);
        }
        Economy.spend(b, w.b, Realm.STEEL, 1);
      }
      long days = (now - w.start) / Realm.DAY;
      // a war that has a way to a town marches on it: one host at a time
      if (days >= 1 && r.chance(30)) campaign(r, b, w, now);
      int end = 0; // 1 exhaustion, 2 attacker wins, 3 defender wins
      if (w.score >= 55) end = 2;
      else if (w.score <= -55) end = 3;
      else if (days >= WAR_MAX_DAYS || (days >= WAR_MIN_DAYS && r.chance(1.2 + days * 0.1))) end = 1;
      else if (Economy.get(fa, Realm.STEEL) < 5 && Economy.get(fa, FOOD) < 5 && days >= 2) end = 1;
      if (live(b, w.b) <= LAST_HOLDS && days >= 2 && end == 0) end = 2; // it kneels
      if (w.goal == PLUNDER && w.battles >= 2 && w.score > 0 && r.chance(8)) end = 2;
      if (end == 0) continue;
      r.wars.remove(i);
      r.count(Realm.Stat.PEACES);
      // any siege of this war is lifted
      for (int k = r.sieges.size() - 1; k >= 0; k--) if (w.id.equals(r.sieges.get(k).war)) breakSiege(r, b, r.sieges.get(k), now, "peace");
      int days2 = 3 + r.rnd(5);
      switch (end) {
        case 1 -> {
          r.write(now, Ch.EXHAUSTION, w.a, w.b, -1, 0, 0, 0, "");
          sign(r, b, TRUCE, w.a, w.b, now, days2 + 2, -1, 0);
        }
        default -> {
          int win = end == 2 ? w.a : w.b, lose = end == 2 ? w.b : w.a;
          r.write(now, Ch.SURRENDER, win, lose, -1, 0, 0, 0, "");
          // the loser pays what it has most of, for ten days
          int good = 0, most = -1;
          for (int g = 0; g < G; g++) {
            int have = (int) (Economy.get(b.factions[lose], g) / Math.max(1f, Economy.reserve(b, lose, g)) * 100);
            if (g != Realm.RELICS && have > most) {
              most = have;
              good = g;
            }
          }
          sign(r, b, TRIBUTE, win, lose, now, 10, good, 18 + r.rnd(16));
          sign(r, b, TRUCE, win, lose, now, days2 + 3, -1, 0);
          r.fac[win].hope = Math.min(95, r.fac[win].hope + 10);
          r.fac[lose].hope = Math.max(5, r.fac[lose].hope - 12);
          r.fac[lose].fear = Math.min(100, r.fac[lose].fear + 6);
        }
      }
      r.fac[w.a].grief[w.b] = r.fac[w.a].grief[w.b] / 3;
      r.fac[w.b].grief[w.a] = r.fac[w.b].grief[w.a] / 3;
      r.fac[w.a].lastWar = now;
      r.fac[w.b].lastWar = now;
    }
  }

  // ------------------------------------------------------------------ sieges

  private static int defence(WorldBrain.Settlement s) {
    return s.garrison + s.walls * 10 + s.tier * 6 + (s.supplies > 30 ? 6 : 0);
  }

  /** Starts a siege for a war, at most one per war, from the aggressor's strongest nearby post to the target that costs the least. */
  static void campaign(Realm r, WorldBrain b, Realm.War w, long now) {
    if (r.sieges.size() >= Realm.MAX_SIEGES || r.parties.size() >= Realm.MAX_PARTIES - 6) return;
    for (var s : r.sieges) if (w.id.equals(s.war)) return;
    if (live(b, w.b) <= LAST_HOLDS) return; // the last holds of a faction are bargained for, never stormed
    WorldBrain.Settlement from = null, target = null;
    double best = Double.MAX_VALUE;
    for (var o : b.settlements.values()) {
      if (o.faction != w.a || o.garrison < 14 || o.state >= SState.BESIEGED.ordinal() && o.state != SState.OCCUPIED.ordinal()) continue;
      for (var t : b.settlements.values()) {
        if (t.faction != w.b || t.dim != o.dim || t.state == SState.FALLEN.ordinal() || r.siegeOf(t.id) != null) continue;
        double d = Math.hypot(o.x - t.x, o.z - t.z);
        if (d > REACH) continue;
        double cost = d + defence(t) * 6 - o.tier * 20;
        if (cost < best) {
          best = cost;
          from = o;
          target = t;
        }
      }
    }
    if (from == null) return;
    int members = Math.clamp(from.garrison / 3, 4, 14);
    from.garrison -= members;
    var s = new Realm.Siege();
    s.war = w.id;
    s.target = target.id;
    s.attacker = w.a;
    s.defender = w.b;
    s.phase = Realm.MUSTER;
    s.force = members * 12;
    s.held = defence(target);
    s.since = now;
    s.party = null;
    s.steps = 0;
    s.origin = from.id;
    r.sieges.add(s);
    r.count(Realm.Stat.SIEGES);
    r.write(now, Ch.SIEGE_OMEN, w.a, w.b, target, 0);
    Gossip.start(r, Realm.W_WAR, w.a, w.b, 98, w.a, now);
  }

  private static WorldBrain.Settlement originOf(Realm r, WorldBrain b, Realm.Siege s) {
    var o = s.origin == null ? null : b.settlements.get(s.origin);
    if (o != null && o.faction == s.attacker) return o;
    var t = b.settlements.get(s.target);
    WorldBrain.Settlement best = null;
    double bd = Double.MAX_VALUE;
    if (t == null) return null;
    for (var c : b.settlements.values()) {
      if (c.faction != s.attacker || c.dim != t.dim || c.state == SState.FALLEN.ordinal()) continue;
      double d = Math.hypot(c.x - t.x, c.z - t.z);
      if (d < bd) {
        bd = d;
        best = c;
      }
    }
    if (best != null) s.origin = best.id;
    return best;
  }

  private static void sieges(MinecraftServer server, Realm r, WorldBrain b, long now) {
    for (int i = r.sieges.size() - 1; i >= 0; i--) {
      if (i >= r.sieges.size()) continue;
      var s = r.sieges.get(i);
      var t = b.settlements.get(s.target);
      var w = r.wars.stream().filter(x -> x.id.equals(s.war)).findFirst().orElse(null);
      if (t == null || w == null || t.faction != s.defender) {
        breakSiege(r, b, s, now, "gone");
        continue;
      }
      s.steps++;
      switch (s.phase) {
        case Realm.MUSTER -> {
          if (s.steps >= 6) {
            var from = originOf(r, b, s);
            if (from == null) {
              breakSiege(r, b, s, now, "gone");
              continue;
            }
            var p = Parties.warband(r, b, s.attacker, from, t, Math.max(2, s.force / 12), s.id, now);
            if (p == null) {
              breakSiege(r, b, s, now, "gone");
              continue;
            }
            s.party = p.id;
            s.phase = Realm.MARCH;
            s.steps = 0;
          }
        }
        case Realm.MARCH -> {
          // the road is the party's business; a host that was lost on it has already broken the siege
          if (s.steps > 160) breakSiege(r, b, s, now, "lost");
        }
        case Realm.INVEST -> {
          var hold = r.hold(t);
          var party = Parties.byId(r, s.party);
          int attack = party == null ? s.force : Math.max(s.force, party.members * 12);
          // the host eats at the cost of its own faction; the town starves under it
          var fa = b.factions[s.attacker];
          if (Economy.get(fa, FOOD) < Economy.reserve(b, s.attacker, FOOD) * 0.1f) s.force = Math.max(0, s.force - 3);
          if (hold != null) {
            hold.morale = Math.max(0, hold.morale - 1);
            hold.stock[FOOD] = Math.max(0, hold.stock[FOOD] - 0.2f);
          }
          int hit = Math.max(0, (attack - defence(t) / 2) / 20);
          if (t.garrison > 2 && r.rnd(3) == 0) t.garrison = Math.max(2, t.garrison - Math.max(1, hit / 4));
          s.force = Math.max(0, s.force - Math.max(1, defence(t) / 40));
          s.held = defence(t);
          if (s.force < 8) {
            breakSiege(r, b, s, now, "broke");
            continue;
          }
          int need = 24 + 3 * t.tier;
          if (s.steps >= need) assault(server, r, b, s, w, t, now);
        }
        default -> {}
      }
    }
  }

  /** The host reached the town: the siege begins, the town sounds its alarm, the allies of the town are asked. */
  static void arrived(Realm r, WorldBrain b, Parties.Party p, WorldBrain.Settlement to, long now) {
    var s = p.siege == null ? null : r.sieges.stream().filter(x -> x.id.equals(p.siege)).findFirst().orElse(null);
    if (s == null) {
      p.gone = true;
      return;
    }
    s.phase = Realm.INVEST;
    s.steps = 0;
    s.force = Math.max(s.force, p.members * 12);
    to.state = SState.BESIEGED.ordinal();
    var h = r.hold(to);
    if (h != null) h.raided = now;
    r.write(now, Ch.SIEGE_BEGIN, s.attacker, s.defender, to, 0);
    r.fac[s.defender].fear = Math.min(100, r.fac[s.defender].fear + 15);
    // allies of the town send a column, if they have the men and the road
    for (var t : r.treaties) {
      if (t.kind != ALLIANCE || !t.has(s.defender)) continue;
      int ally = t.other(s.defender);
      if (r.atWar(ally, s.attacker) || b.relation(ally, s.attacker) > -25 && r.chance(60)) continue;
      WorldBrain.Settlement from = null;
      double bd = Double.MAX_VALUE;
      for (var c : b.settlements.values()) {
        if (c.faction != ally || c.dim != to.dim || c.garrison < 14 || c.state >= SState.BESIEGED.ordinal()) continue;
        double d = Math.hypot(c.x - to.x, c.z - to.z);
        if (d < bd && d < REACH) {
          bd = d;
          from = c;
        }
      }
      if (from == null) continue;
      int men = Math.clamp(from.garrison / 3, 3, 10);
      from.garrison -= men;
      Parties.relief(r, b, ally, from, to, men, s.id, now);
    }
  }

  /** A relief column reached the town: the siege weakens or breaks. */
  static void reliefArrived(Realm r, WorldBrain b, Parties.Party p, WorldBrain.Settlement to, long now) {
    var s = p.siege == null ? null : r.sieges.stream().filter(x -> x.id.equals(p.siege)).findFirst().orElse(null);
    p.gone = true;
    to.garrison = Math.min(100, to.garrison + p.members / 2);
    if (s == null || s.phase != Realm.INVEST) return;
    s.force = Math.max(0, s.force - p.members * 14);
    if (s.force < 12) {
      r.write(now, Ch.SIEGE_RELIEVED, s.defender, p.faction, to, 0);
      breakSiege(r, b, s, now, "relieved");
      b.setBias(s.defender, p.faction, b.biasOf(s.defender, p.faction) + 5);
    }
  }

  static void breakSiege(Realm r, WorldBrain b, Realm.Siege s, long now, String how) {
    if (!r.sieges.remove(s)) return;
    var t = b.settlements.get(s.target);
    if (t != null && t.state == SState.BESIEGED.ordinal()) t.state = SState.STRAINED.ordinal();
    var party = Parties.byId(r, s.party);
    if (party != null) {
      // the survivors go home
      var from = originOf(r, b, s);
      if (from != null) from.garrison = Math.min(100, from.garrison + party.members * 2 / 3);
      party.gone = true;
      if (!r.inParties) r.parties.remove(party);
    }
    var w = r.wars.stream().filter(x -> x.id.equals(s.war)).findFirst().orElse(null);
    if (w != null && ("broke".equals(how) || "lost".equals(how))) {
      w.score = Math.max(-100, w.score - 18);
      w.battles++;
    }
    if (t != null && !"peace".equals(how) && !"gone".equals(how) && !"relieved".equals(how)) r.write(now, Ch.SIEGE_BROKEN, s.attacker, s.defender, t, 0);
    r.setDirty();
  }

  private static void assault(MinecraftServer server, Realm r, WorldBrain b, Realm.Siege s, Realm.War w, WorldBrain.Settlement t, long now) {
    int attack = s.force, defend = defence(t);
    double odds = attack / (double) Math.max(1, attack + defend) + (w.goal == PURGE ? 0.05 : 0);
    boolean win = r.unit() < Math.clamp(odds * 1.15 - 0.1, 0.05, 0.9);
    w.battles++;
    var party = Parties.byId(r, s.party);
    var from = originOf(r, b, s);
    int survivors = party == null ? 3 : Math.max(1, party.members * (win ? 3 : 1) / 4);
    if (win) {
      r.count(Realm.Stat.FALLS);
      var hold = r.hold(t);
      var fa = b.factions[s.attacker];
      int old = t.faction;
      switch (w.goal) {
        case PLUNDER -> {
          if (hold != null) for (int g = 0; g < G; g++) {
            Economy.add(fa, g, Math.round(hold.stock[g] * 0.8f));
            hold.stock[g] *= 0.2f;
          }
          t.state = SState.BURNING.ordinal();
          t.garrison = Math.max(3, t.garrison / 3);
          if (hold != null) {
            hold.damage = 3;
            hold.raided = now;
          }
          r.write(now, Ch.SIEGE_FELL, s.attacker, old, t, 0);
        }
        case PURGE -> {
          t.state = SState.FALLEN.ordinal();
          t.garrison = 0;
          if (hold != null) {
            hold.damage = 3;
            hold.raided = now;
            for (int g = 0; g < G; g++) hold.stock[g] = 0;
          }
          Economy.add(fa, Realm.RELICS, 2 + t.tier);
          r.write(now, Ch.INQUISITION, s.attacker, old, t, 0);
        }
        default -> {
          // the town is taken: it belongs to the attacker now, and remembers who it was
          t.faction = s.attacker;
          t.state = SState.OCCUPIED.ordinal();
          t.garrison = Math.max(4, survivors * 2);
          if (hold != null) {
            hold.occupier = old;
            hold.raided = now;
            hold.damage = Math.max(hold.damage, 1);
            hold.unrest = 60;
          }
          b.claim(t.dim, t.x, t.z, s.attacker, now);
          r.write(now, Ch.SIEGE_FELL, s.attacker, old, t, 0);
          r.fac[old].grief[s.attacker] = Math.min(100, r.fac[old].grief[s.attacker] + 25);
        }
      }
      w.score = Math.min(100, w.score + 32);
      r.fac[s.attacker].hope = Math.min(95, r.fac[s.attacker].hope + 8);
      r.fac[old].fear = Math.min(100, r.fac[old].fear + 12);
      b.setDirty();
    } else {
      r.write(now, Ch.SIEGE_BROKEN, s.attacker, s.defender, t, 0);
      w.score = Math.max(-100, w.score - 16);
      t.garrison = Math.max(3, t.garrison - 2);
      if (t.state == SState.BESIEGED.ordinal()) t.state = SState.STRAINED.ordinal();
    }
    r.sieges.remove(s);
    if (party != null) {
      party.gone = true;
      if (!r.inParties) r.parties.remove(party);
    }
    if (from != null && from.faction == s.attacker) from.garrison = Math.min(100, from.garrison + survivors / 2);
    r.setDirty();
  }

  // ------------------------------------------------------------------ peace-time pacts

  /** Truces and accords between factions that are not at war, alliances against a common foe, marriages of the courts, an alpha's challenge among the packs. */
  private static void pacts(Realm r, WorldBrain b, long now, long day) {
    for (int a = 0; a < F; a++)
      for (int c = a + 1; c < F; c++) {
        if (r.atWar(a, c) || gap(b, a, c) > REACH * 2) continue;
        int rel = b.relation(a, c), ba = WorldBrain.bloc(a), bc = WorldBrain.bloc(c);
        var have = r.between(a, c);
        // a truce between two that are on the edge of war
        if (have == null && rel <= -40 && rel > -60 && r.fac[a].fear + r.fac[c].fear >= 70 && r.chance(3)) {
          sign(r, b, TRUCE, a, c, now, 4 + r.rnd(6), -1, 0);
        }
        // an accord of trade and passage for neighbours that like each other
        if ((have == null || have.kind < ACCORD) && rel >= 25 && r.fac[a].grief[c] < 20 && r.chance(4)) {
          final int pa = a, pc = c;
          r.treaties.removeIf(t -> t.kind == TRUCE && t.has(pa) && t.has(pc));
          sign(r, b, ACCORD, a, c, now, 20 + r.rnd(20), -1, 0);
        }
        // an alliance of friends with a common enemy
        if (rel >= 52 && r.treaty(a, c, ALLIANCE) == null && r.chance(5) && commonFoe(b, a, c)) {
          final int qa = a, qc = c;
          r.treaties.removeIf(t -> t.kind < ALLIANCE && t.kind != TRIBUTE && t.has(qa) && t.has(qc));
          sign(r, b, ALLIANCE, a, c, now, 30 + r.rnd(30), -1, 0);
        }
        // the courts marry for a bond and for the scandal
        if (ba == 0 && bc == 0 && rel >= -5 && rel < 45 && r.treaty(a, c, MARRIAGE) == null && r.chance(1.2)) {
          sign(r, b, MARRIAGE, a, c, now, 25 + r.rnd(25), -1, 0);
        }
      }
  }

  private static boolean commonFoe(WorldBrain b, int a, int c) {
    for (int x = 0; x < F; x++) if (x != a && x != c && b.relation(a, x) <= -40 && b.relation(c, x) <= -40) return true;
    return false;
  }

  /** The state of the faction in two words, for the readout: its stance and, when there is one, its war. */
  static String wording(Realm r, int f) {
    return r.warsOf(f) > 0 ? "war" : "peace";
  }
}
