package br.noctis;

import static br.noctis.WorldBrain.F;

import br.noctis.WorldBrain.SState;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.SplittableRandom;
import net.minecraft.resources.Identifier;

/**
 * A headless run of the living world (docs/FACTION_AI.md section 14, tools/brain_sim.py): the real brain, economy, parties,
 * diplomacy, director and gossip, driven by a game clock instead of a server, over a synthetic world that looks like a real
 * one (the nine factions in the dimensions they live in, clustered around their homes with borders between them). No bodies,
 * no players. The same seed gives the same history, which the test checks.
 *
 * <p>{@code /noctis world simulate} runs it on a copy of the real world; the GameTest {@code BrainSimTest} and
 * {@code tools/brain_sim.py} run it on the synthetic one and judge the invariants.
 */
final class Sim {
  private Sim() {}

  static final Identifier OVERWORLD = Identifier.parse("minecraft:overworld"), LIMIAR = Identifier.parse("noctis:limiar"), GEHENA = Identifier.parse("noctis:gehena");

  /** Home of each faction: dimension (0 overworld, 1 limiar, 2 gehena), centre x and z, settlements. */
  static final int[][] HOME = {
    {0, -700, -400, 7}, // vesper
    {0, 900, -800, 6}, // frostfang
    {0, 100, 700, 8}, // dawn
    {2, -600, 0, 5}, // thorns
    {2, 600, -200, 4}, // pale
    {2, 0, 700, 5}, // cinder
    {1, 0, 0, 6}, // ashen
    {0, 900, 600, 4}, // penitent
    {0, 1700, -300, 4} // bjorn
  };


  /** A world like a real one, seeded. */
  static WorldBrain world(long seed) {
    var b = new WorldBrain();
    populate(b, seed, null);
    return b;
  }

  /** Settles the nine factions in {@code b}; with {@code only} set, every settlement is put in that dimension (a preview scene stands in one world). */
  static void populate(WorldBrain b, long seed, net.minecraft.resources.Identifier only) {
    var rng = new SplittableRandom(seed);
    for (int f = 0; f < F; f++) {
      var sites = new ArrayList<String>();
      for (var e : WorldBrain.SITES.entrySet()) if (e.getValue().faction() == f) sites.add(e.getKey());
      var id = only != null ? only : switch (HOME[f][0]) {
        case 1 -> LIMIAR;
        case 2 -> GEHENA;
        default -> OVERWORLD;
      };
      // the biggest site first, so every faction has a capital, then the rest by turns
      sites.sort((x, y) -> WorldBrain.SITES.get(y).tier() - WorldBrain.SITES.get(x).tier());
      for (int i = 0; i < HOME[f][3]; i++) {
        var site = sites.get(i % sites.size());
        var info = WorldBrain.SITES.get(site);
        double a = rng.nextDouble() * Math.PI * 2, rr = i == 0 ? rng.nextDouble() * 150 : 200 + rng.nextDouble() * 1100;
        int x = (int) (HOME[f][1] + Math.cos(a) * rr), z = (int) (HOME[f][2] + Math.sin(a) * rr);
        b.settle(f, id, site, x, 64, z, 20 + info.tier() * 12, info.tier(), 0);
      }
    }
  }

  /** What one run found. */
  static final class Report {
    int days;
    long seed;
    final List<String> failures = new ArrayList<>();
    final List<String> lines = new ArrayList<>();
    final StringBuilder json = new StringBuilder();
    // series
    int warsMax, sieges, falls;
    double eventsPerDay;
    int[] settle0 = new int[F], settle1 = new int[F];
    double[] foodShort = new double[F], bloodShort = new double[F], steelShort = new double[F], silverShort = new double[F];
    double[] shareMax = new double[F];
    long chronicleHash;
    int chronicleSize, whispers, partiesMax;
    long nanos;
    /** Realm cost in ms per tick, per system, over the whole run. */
    final double[] costMs = new double[5];
    final double[] costMax = new double[5];
  }

  /**
   * Runs the realm for {@code days} days on this world and judges it. The brain and the realm are mutated. Checkpoints at day 30 and
   * 100 are written to the report lines.
   */
  static Report run(WorldBrain b, Realm r, int days, long seed, boolean judge) {
    var rep = new Report();
    rep.days = days;
    rep.seed = seed;
    b.realm(r);
    Realm.resetStats();
    long end = (long) days * Realm.DAY;
    int[] foodDays = new int[F], bloodDays = new int[F], steelDays = new int[F], silverDays = new int[F], aliveDays = new int[F];
    int[] settleStart = new int[F];
    for (var s : b.settlements.values()) settleStart[s.faction]++;
    System.arraycopy(settleStart, 0, rep.settle0, 0, F);
    long t0 = System.nanoTime();
    int day = 0, maxWars = 0, maxParties = 0;
    long base = r.clock / Realm.DAY * Realm.DAY;
    // nothing else may touch the clock: the brain's own cycles and the realm's, in game time
    for (long t = base + 1; t <= base + end; t++) {
      if (t % WorldBrain.INFLUENCE == WorldBrain.INFLUENCE_AT) b.influenceCycle(t);
      if (t % WorldBrain.SLOW == WorldBrain.SLOW_AT) b.slowCycle(t);
      if (t % WorldBrain.RELATIONS == WorldBrain.RELATIONS_AT) b.relationsCycle(t);
      r.step(null, b, t);
      if (t % Realm.DAY == 0) {
        day++;
        maxWars = Math.max(maxWars, r.wars.size());
        maxParties = Math.max(maxParties, r.parties.size());
        int[] alive = new int[F];
        for (var s : b.settlements.values()) if (s.state != SState.FALLEN.ordinal()) alive[s.faction]++;
        int totalStr = 0;
        for (int f = 0; f < F; f++) totalStr += b.factions[f].strength;
        for (int f = 0; f < F; f++) {
          if (alive[f] > 0) aliveDays[f]++;
          var fc = r.fac[f];
          if ((fc.need & (1 << Realm.FOOD)) != 0) foodDays[f]++;
          if ((fc.need & (1 << Realm.BLOOD)) != 0) bloodDays[f]++;
          if ((fc.need & (1 << Realm.STEEL)) != 0) steelDays[f]++;
          if ((fc.need & (1 << Realm.SILVER)) != 0) silverDays[f]++;
          if (totalStr > 0) rep.shareMax[f] = Math.max(rep.shareMax[f], b.factions[f].strength / (double) totalStr);
        }
        if (day == 30 || day == 100) checkpoint(rep, b, r, day);
      }
    }
    rep.nanos = System.nanoTime() - t0;
    rep.warsMax = maxWars;
    rep.partiesMax = maxParties;
    rep.sieges = r.count[Realm.Stat.SIEGES.ordinal()];
    rep.falls = r.count[Realm.Stat.FALLS.ordinal()];
    rep.eventsPerDay = r.count[Realm.Stat.EVENTS.ordinal()] / (double) Math.max(1, days);
    for (var s : b.settlements.values()) if (s.state != SState.FALLEN.ordinal()) rep.settle1[s.faction]++;
    for (int f = 0; f < F; f++) {
      rep.foodShort[f] = foodDays[f] / (double) Math.max(1, days);
      rep.bloodShort[f] = bloodDays[f] / (double) Math.max(1, days);
      rep.steelShort[f] = steelDays[f] / (double) Math.max(1, days);
      rep.silverShort[f] = silverDays[f] / (double) Math.max(1, days);
    }
    rep.chronicleSize = r.chronicle.size();
    rep.whispers = r.whispers.size();
    long h = 1125899906842597L;
    for (var c : r.chronicle) h = 31 * h + (c.time() * 7 + c.kind().ordinal() * 131 + c.a() * 17 + c.b() * 5 + c.value());
    rep.chronicleHash = h;
    for (int i = 0; i < 5; i++) {
      long ticks = Math.max(1, end);
      rep.costMs[i] = Realm.NANOS[i] / 1e6 / ticks;
      rep.costMax[i] = Realm.MAXN[i] / 1e6;
    }
    if (judge) judge(rep, b, r);
    summary(rep, b, r);
    return rep;
  }

  private static void checkpoint(Report rep, WorldBrain b, Realm r, int day) {
    var sb = new StringBuilder("day " + day + ":");
    int[] alive = new int[F];
    for (var s : b.settlements.values()) if (s.state != SState.FALLEN.ordinal()) alive[s.faction]++;
    for (int f = 0; f < F; f++) sb.append(' ').append(Denizens.FACTIONS[f].id(), 0, 3).append('=').append(alive[f]);
    sb.append(String.format(Locale.ROOT, " | wars %d treaties %d sieges %d falls %d incidents %d events %d caravans %d/%d/%d raided %d trades %d", r.wars.size(), r.treaties.size(), r.count[Realm.Stat.SIEGES.ordinal()],
        r.count[Realm.Stat.FALLS.ordinal()], r.count[Realm.Stat.INCIDENTS.ordinal()], r.count[Realm.Stat.EVENTS.ordinal()], r.count[Realm.Stat.CARAVANS_SENT.ordinal()], r.count[Realm.Stat.CARAVANS_HOME.ordinal()],
        r.count[Realm.Stat.CARAVANS_LOST.ordinal()], r.count[Realm.Stat.CARAVANS_RAIDED.ordinal()], r.count[Realm.Stat.TRADES.ordinal()]));
    rep.lines.add(sb.toString());
  }

  /** The invariants of a healthy world. */
  private static void judge(Report rep, WorldBrain b, Realm r) {
    int days = rep.days;
    // no faction extinct
    for (int f = 0; f < F; f++) if (rep.settle1[f] == 0 && rep.settle0[f] > 0) rep.failures.add("faction " + Denizens.FACTIONS[f].id() + " is extinct at day " + days);
    // none dominant: no faction ends with more than 60% of the settlements nor more than 55% of the strength
    int total = 0;
    for (int f = 0; f < F; f++) total += rep.settle1[f];
    for (int f = 0; f < F; f++) {
      if (total > 0 && rep.settle1[f] > total * 0.6) rep.failures.add("faction " + Denizens.FACTIONS[f].id() + " holds " + rep.settle1[f] + " of " + total + " settlements");
      if (rep.shareMax[f] > 0.55 && days >= 100) rep.failures.add("faction " + Denizens.FACTIONS[f].id() + " reached a strength share of " + String.format(Locale.ROOT, "%.2f", rep.shareMax[f]));
    }
    // wars start and end
    int wars = r.count[Realm.Stat.WARS.ordinal()], peaces = r.count[Realm.Stat.PEACES.ordinal()];
    if (days >= 100 && wars < 3) rep.failures.add("only " + wars + " wars in " + days + " days");
    if (days >= 100 && peaces < Math.max(1, wars - 8)) rep.failures.add("wars start but do not end: " + wars + " started, " + peaces + " ended");
    if (rep.warsMax > Realm.MAX_WARS) rep.failures.add("more wars than the cap: " + rep.warsMax);
    // the economy does not collapse or run away: no faction short of food on more than 45% of the days, and no treasury past six times its reserve
    for (int f = 0; f < F; f++) {
      if (rep.foodShort[f] > 0.45 && rep.settle0[f] > 0) rep.failures.add("faction " + Denizens.FACTIONS[f].id() + " lacked food on " + String.format(Locale.ROOT, "%.0f", rep.foodShort[f] * 100) + "% of the days");
      for (int g = 0; g < Realm.G; g++) {
        double res = Economy.reserve(b, f, g);
        if (WorldBrain.bloc(f) != 0 && g == Realm.BLOOD) continue;
        if (Economy.get(b.factions[f], g) > res * 6 + 50) rep.failures.add("faction " + Denizens.FACTIONS[f].id() + " hoards " + Realm.GOOD[g] + ": " + Economy.get(b.factions[f], g) + " against a reserve of " + (int) res);
      }
    }
    // a line about two factions is never about one
    for (var c : r.chronicle) if (c.kind().template.contains("%2$s") && c.a() == c.b()) rep.failures.add("a chronicle line pits a faction against itself: " + c.kind() + " " + c.a());
    // events: some stories, not a flood
    if (days >= 30 && (rep.eventsPerDay < 0.5 || rep.eventsPerDay > 12)) rep.failures.add("events per day " + String.format(Locale.ROOT, "%.2f", rep.eventsPerDay));
    // bounded lists and sane numbers
    if (r.chronicle.size() > Realm.MAX_CHRONICLE || r.whispers.size() > Realm.MAX_WHISPERS || r.parties.size() > Realm.MAX_PARTIES || r.treaties.size() > Realm.MAX_TREATIES || r.events.size() > Realm.MAX_EVENTS || b.ledger.size() > WorldBrain.MAX_LEDGER)
      rep.failures.add("a list outgrew its bound");
    for (var h : r.holds.values()) for (float v : h.stock) if (Float.isNaN(v) || Float.isInfinite(v) || v < 0) rep.failures.add("a stock is " + v);
    for (int f = 0; f < F; f++) for (int g = 0; g < Realm.G; g++) if (Economy.get(b.factions[f], g) < 0) rep.failures.add("negative treasury");
    for (var s : b.settlements.values()) if (s.garrison < 0 || s.garrison > 100 || s.supplies < 0 || s.supplies > 100) rep.failures.add("settlement out of range");
    for (var p : r.parties) if (Double.isNaN(p.at) || p.at < 0 || p.at > 1) rep.failures.add("a party is at " + p.at);
    // persistence: the realm survives a round trip through NBT unchanged
    var tag = Realm.CODEC.encodeStart(net.minecraft.nbt.NbtOps.INSTANCE, r).getOrThrow();
    var back = Realm.CODEC.parse(net.minecraft.nbt.NbtOps.INSTANCE, tag).getOrThrow();
    var again = Realm.CODEC.encodeStart(net.minecraft.nbt.NbtOps.INSTANCE, back).getOrThrow();
    if (!tag.equals(again)) rep.failures.add("the realm does not survive a round trip: " + firstDiff("", tag, again));
    rep.lines.add("saved realm: " + tag.toString().length() / 1024 + " KB of text NBT");
  }

  /** Where two tags first differ, for the failure message. */
  static String firstDiff(String path, net.minecraft.nbt.Tag a, net.minecraft.nbt.Tag b) {
    if (a.equals(b)) return null;
    if (a instanceof net.minecraft.nbt.CompoundTag x && b instanceof net.minecraft.nbt.CompoundTag y) {
      for (var k : x.keySet()) {
        if (!y.contains(k)) return path + "/" + k + " missing";
        var d = firstDiff(path + "/" + k, x.get(k), y.get(k));
        if (d != null) return d;
      }
      return path + " keys differ";
    }
    if (a instanceof net.minecraft.nbt.ListTag x && b instanceof net.minecraft.nbt.ListTag y) {
      if (x.size() != y.size()) return path + " size " + x.size() + " against " + y.size();
      for (int i = 0; i < x.size(); i++) {
        var d = firstDiff(path + "[" + i + "]", x.get(i), y.get(i));
        if (d != null) return d;
      }
    }
    String sa = a.toString(), sb = b.toString();
    return path + " " + sa.substring(0, Math.min(60, sa.length())) + " against " + sb.substring(0, Math.min(60, sb.length()));
  }

  private static void summary(Report rep, WorldBrain b, Realm r) {
    var s = new StringBuilder();
    s.append(String.format(Locale.ROOT, "%d days seed %d: wars %d (max %d at once) peaces %d sieges %d falls %d incidents %d treaties %d breaches %d events %.2f/day plagues %d famines %d tributes %d",
        rep.days, rep.seed, r.count[Realm.Stat.WARS.ordinal()], rep.warsMax, r.count[Realm.Stat.PEACES.ordinal()], rep.sieges, rep.falls, r.count[Realm.Stat.INCIDENTS.ordinal()], r.count[Realm.Stat.TREATIES.ordinal()],
        r.count[Realm.Stat.BREACHES.ordinal()], rep.eventsPerDay, r.count[Realm.Stat.PLAGUES.ordinal()], r.count[Realm.Stat.FAMINES.ordinal()], r.count[Realm.Stat.TRIBUTES.ordinal()]));
    rep.lines.add(s.toString());
    var c = new StringBuilder("caravans sent/home/lost/raided " + r.count[Realm.Stat.CARAVANS_SENT.ordinal()] + "/" + r.count[Realm.Stat.CARAVANS_HOME.ordinal()] + "/" + r.count[Realm.Stat.CARAVANS_LOST.ordinal()] + "/"
        + r.count[Realm.Stat.CARAVANS_RAIDED.ordinal()] + ", trades " + r.count[Realm.Stat.TRADES.ordinal()] + ", reliefs " + r.count[Realm.Stat.RELIEFS.ordinal()] + ", false rumours believed " + r.count[Realm.Stat.RUMOURS_FALSE.ordinal()]
        + ", spies caught " + r.count[Realm.Stat.SPIES_CAUGHT.ordinal()] + ", flips seen " + r.count[Realm.Stat.FLIPS_SEEN.ordinal()]);
    rep.lines.add(c.toString());
    var end = new StringBuilder("settlements at the end:");
    for (int f = 0; f < F; f++) end.append(' ').append(Denizens.FACTIONS[f].id()).append(' ').append(rep.settle0[f]).append("->").append(rep.settle1[f]);
    rep.lines.add(end.toString());
    var sh = new StringBuilder("days short of food:");
    for (int f = 0; f < F; f++) sh.append(' ').append(Denizens.FACTIONS[f].id(), 0, 3).append(String.format(Locale.ROOT, "=%.0f%%", rep.foodShort[f] * 100));
    sh.append(" | blood (courts):");
    for (int f = 0; f < F; f++) if (WorldBrain.bloc(f) == 0) sh.append(' ').append(Denizens.FACTIONS[f].id(), 0, 3).append(String.format(Locale.ROOT, "=%.0f%%", rep.bloodShort[f] * 100));
    sh.append(" | steel:");
    for (int f = 0; f < F; f++) sh.append(' ').append(Denizens.FACTIONS[f].id(), 0, 3).append(String.format(Locale.ROOT, "=%.0f%%", rep.steelShort[f] * 100));
    rep.lines.add(sh.toString());
    for (int g = 0; g < Realm.G; g++) {
      var bal = new StringBuilder("balance " + Realm.GOOD[g] + " (made / eaten at full output):");
      for (int f = 0; f < F; f++) bal.append(' ').append(Denizens.FACTIONS[f].id(), 0, 3).append(String.format(Locale.ROOT, "=%.2f", Economy.balance(b, f, g)));
      rep.lines.add(bal.toString());
    }
    var cost = new StringBuilder("cost ms per tick:");
    for (int i = 0; i < 5; i++) cost.append(' ').append(Realm.labelOf(i)).append(String.format(Locale.ROOT, "=%.5f(max %.2f)", rep.costMs[i], rep.costMax[i]));
    rep.lines.add(cost.toString());
    var ev = new StringBuilder("events started:");
    for (int k = 0; k < Director.KINDS; k++) ev.append(' ').append(Director.NAME[k].toLowerCase(Locale.ROOT).replace(' ', '_')).append('=').append(r.started[k]);
    rep.lines.add(ev.toString());
    var tr = new StringBuilder("treasury at the end, percent of reserve (food/blood/steel/silver):");
    for (int f = 0; f < F; f++) {
      tr.append(' ').append(Denizens.FACTIONS[f].id(), 0, 3).append('=');
      for (int g = 0; g < 4; g++) tr.append(g == 0 ? "" : "/").append(Math.round(100 * Economy.get(b.factions[f], g) / Math.max(1f, Economy.reserve(b, f, g))));
    }
    rep.lines.add(tr.toString());
    rep.lines.add(String.format(Locale.ROOT, "chronicle %d lines (hash %d), whispers %d, parties max %d, wall time %.1f s", rep.chronicleSize, rep.chronicleHash, rep.whispers, rep.partiesMax, rep.nanos / 1e9));
  }

  /** The report as one JSON object, for tools/brain_sim.py. */
  static String json(Report rep, WorldBrain b, Realm r) {
    var j = new StringBuilder("{");
    j.append("\"days\":").append(rep.days).append(",\"seed\":").append(rep.seed);
    j.append(",\"failures\":[");
    for (int i = 0; i < rep.failures.size(); i++) j.append(i > 0 ? "," : "").append('"').append(rep.failures.get(i).replace("\"", "'")).append('"');
    j.append("],\"lines\":[");
    for (int i = 0; i < rep.lines.size(); i++) j.append(i > 0 ? "," : "").append('"').append(rep.lines.get(i).replace("\"", "'")).append('"');
    j.append("],\"counts\":{");
    var st = Realm.Stat.values();
    for (int i = 0; i < st.length; i++) j.append(i > 0 ? "," : "").append('"').append(st[i].name().toLowerCase(Locale.ROOT)).append("\":").append(r.count[i]);
    j.append("},\"cost_ms_per_tick\":{");
    for (int i = 0; i < 5; i++) j.append(i > 0 ? "," : "").append('"').append(Realm.labelOf(i)).append("\":").append(String.format(Locale.ROOT, "%.6f", rep.costMs[i]));
    j.append("},\"events_per_day\":").append(String.format(Locale.ROOT, "%.3f", rep.eventsPerDay));
    j.append(",\"chronicle_hash\":").append(rep.chronicleHash);
    j.append(",\"settlements_start\":[");
    for (int f = 0; f < F; f++) j.append(f > 0 ? "," : "").append(rep.settle0[f]);
    j.append("],\"settlements_end\":[");
    for (int f = 0; f < F; f++) j.append(f > 0 ? "," : "").append(rep.settle1[f]);
    j.append("],\"food_short\":[");
    for (int f = 0; f < F; f++) j.append(f > 0 ? "," : "").append(String.format(Locale.ROOT, "%.3f", rep.foodShort[f]));
    j.append("],\"share_max\":[");
    for (int f = 0; f < F; f++) j.append(f > 0 ? "," : "").append(String.format(Locale.ROOT, "%.3f", rep.shareMax[f]));
    j.append("]}");
    return j.toString();
  }
}
