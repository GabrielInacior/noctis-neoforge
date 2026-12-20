package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.nbt.NbtOps;
import net.minecraft.network.chat.Component;

/**
 * {@code /noctis world economy | relations | treaties | wars | parties | director | chronicle | whispers | simulate | cost}
 * (docs/FACTION_AI.md section 14): the readout of the living world. Permission level 2; every line is a translatable Component.
 */
final class RealmCommand {
  private RealmCommand() {}

  static List<LiteralArgumentBuilder<CommandSourceStack>> nodes(List<String> ids) {
    var out = new ArrayList<LiteralArgumentBuilder<CommandSourceStack>>();
    out.add(
        literal("economy")
            .executes(c -> economy(c.getSource(), -1))
            .then(argument("faction", StringArgumentType.word()).suggests((c, b) -> SharedSuggestionProvider.suggest(ids, b)).executes(c -> economy(c.getSource(), WorldBrain.factionOrNone(StringArgumentType.getString(c, "faction"))))));
    out.add(literal("relations").executes(c -> relations(c.getSource())));
    out.add(literal("treaties").executes(c -> treaties(c.getSource())));
    out.add(literal("wars").executes(c -> wars(c.getSource())));
    out.add(literal("parties").executes(c -> parties(c.getSource())));
    out.add(literal("director").executes(c -> director(c.getSource())));
    out.add(literal("chronicle").executes(c -> chronicle(c.getSource(), 12)).then(argument("count", IntegerArgumentType.integer(1, 60)).executes(c -> chronicle(c.getSource(), IntegerArgumentType.getInteger(c, "count")))));
    out.add(literal("whispers").executes(c -> whispers(c.getSource())));
    out.add(literal("cost").executes(c -> cost(c.getSource())));
    out.add(literal("simulate").then(argument("days", IntegerArgumentType.integer(1, 400)).executes(c -> simulate(c.getSource(), IntegerArgumentType.getInteger(c, "days")))));
    return out;
  }

  private static void say(CommandSourceStack src, Component c) {
    src.sendSuccess(() -> c, false);
  }

  private static String f1(double v) {
    return String.format(Locale.ROOT, "%.1f", v);
  }

  private static Realm realm(CommandSourceStack src) {
    return Realm.book(src.getServer());
  }

  // ------------------------------------------------------------------ economy

  private static int economy(CommandSourceStack src, int only) {
    var b = WorldBrain.get(src.getServer());
    var r = realm(src);
    say(src, T.tr("§6Economy of the factions (stock / reserve; ! lacks, + has plenty)"));
    for (int f = 0; f < WorldBrain.F; f++) {
      if (only >= 0 && f != only) continue;
      var sb = new StringBuilder();
      for (int g = 0; g < Realm.G; g++) {
        if (g == Realm.BLOOD && WorldBrain.bloc(f) != 0) continue;
        int have = Economy.get(b.factions[f], g);
        String mark = (r.fac[f].need & (1 << g)) != 0 ? "!" : (r.fac[f].surplus & (1 << g)) != 0 ? "+" : "";
        sb.append(' ').append(g == 0 ? "F" : g == 1 ? "B" : g == 2 ? "S" : g == 3 ? "$" : "R").append(have).append('/').append((int) Economy.reserve(b, f, g)).append(mark);
      }
      say(src, T.tr("%s §7%s toll %s%% prices %s%% famine %s", Denizens.FACTIONS[f].title(), sb.toString(), r.fac[f].toll, Economy.priceShift(r, f), r.fac[f].famine));
      if (only >= 0) {
        say(src, T.tr("§7mood: fear %s anger %s hope %s, spies %s, stance %s", r.fac[f].fear, r.fac[f].anger, r.fac[f].hope, r.fac[f].spies, T.tr(WorldBrain.Stance.values()[b.factions[f].stance].label)));
        for (var s : b.settlements.values()) {
          if (s.faction != f) continue;
          var h = r.holds.get(s.id);
          if (h == null) continue;
          say(src, T.tr("%s §7%s food %s blood %s steel %s silver %s • morale %s unrest %s damage %s", T.tr(WorldBrain.siteName(s.site)), T.tr(s.state().label), (int) h.stock[0], (int) h.stock[1], (int) h.stock[2], (int) h.stock[3], h.morale, h.unrest, h.damage));
        }
      }
    }
    return 1;
  }

  // ------------------------------------------------------------------ relations, treaties, wars

  private static int relations(CommandSourceStack src) {
    var b = WorldBrain.get(src.getServer());
    var r = realm(src);
    say(src, T.tr("§6Relations (value, pull on the natural value; W war, T truce, A accord, L alliance, M marriage)"));
    for (int a = 0; a < WorldBrain.F; a++) {
      var sb = new StringBuilder();
      for (int c = 0; c < WorldBrain.F; c++) {
        if (c == a) continue;
        var t = r.between(a, c);
        String mark = r.atWar(a, c) ? "W" : t == null ? "" : t.kind == Realm.TRUCE ? "T" : t.kind == Realm.ACCORD ? "A" : "L";
        if (r.treaty(a, c, Realm.MARRIAGE) != null) mark += "M";
        sb.append(' ').append(WorldCommand.LETTERS.charAt(c)).append(b.relation(a, c)).append(b.biasOf(a, c) == 0 ? "" : "(" + (b.biasOf(a, c) > 0 ? "+" : "") + b.biasOf(a, c) + ")").append(mark);
      }
      say(src, T.tr("%s §7%s", Denizens.FACTIONS[a].title(), sb.toString()));
    }
    return 1;
  }

  private static int treaties(CommandSourceStack src) {
    var r = realm(src);
    long now = src.getLevel().getGameTime();
    if (r.treaties.isEmpty()) say(src, T.tr("No treaty stands."));
    for (var t : r.treaties) {
      var extra = t.kind == Realm.TRIBUTE ? T.tr(" %s a day of %s", t.amount, T.tr(Realm.GOOD[Math.clamp(t.good, 0, Realm.G - 1)])) : Component.empty();
      say(src, T.tr("%s: %s and %s, %s days left%s", T.tr(Realm.TREATY_NAME[t.kind]), Denizens.FACTIONS[t.a].title(), Denizens.FACTIONS[t.b].title(), Math.max(0, (t.expires - now) / Realm.DAY), extra));
    }
    return r.treaties.size();
  }

  private static int wars(CommandSourceStack src) {
    var r = realm(src);
    var b = WorldBrain.get(src.getServer());
    long now = src.getLevel().getGameTime();
    if (r.wars.isEmpty()) say(src, T.tr("No war is being fought."));
    for (var w : r.wars) say(src, T.tr("%s against %s: %s, day %s, score %s, %s battles", Denizens.FACTIONS[w.a].title(), Denizens.FACTIONS[w.b].title(), T.tr(Realm.GOAL_NAME[w.goal]), (now - w.start) / Realm.DAY, w.score, w.battles));
    for (var s : r.sieges) {
      var t = b.settlements.get(s.target);
      say(src, T.tr("Siege of %s by %s: %s, force %s against %s, %s steps", t == null ? "?" : T.tr(WorldBrain.siteName(t.site)), Denizens.FACTIONS[s.attacker].title(), T.tr(Realm.SIEGE_PHASE[s.phase]), s.force, s.held, s.steps));
    }
    return r.wars.size();
  }

  private static int parties(CommandSourceStack src) {
    var r = realm(src);
    var b = WorldBrain.get(src.getServer());
    if (r.parties.isEmpty()) say(src, T.tr("Nobody is on the road."));
    for (var p : r.parties) {
      var from = b.settlements.get(p.from);
      var to = b.settlements.get(p.to);
      int[] at = p.where();
      say(src, T.tr("%s of %s: %s to %s, %s%% of the road, %s men, %s bodies, near %s, %s", T.tr(Parties.KIND_NAME[p.kind]), Denizens.FACTIONS[p.faction].title(), from == null ? "?" : T.tr(WorldBrain.siteName(from.site)),
          to == null ? "?" : T.tr(WorldBrain.siteName(to.site)), (int) (p.at * 100), p.members, p.bodies.size(), at[0], at[1]));
    }
    return r.parties.size();
  }

  // ------------------------------------------------------------------ the director, the chronicle, the whispers

  private static int director(CommandSourceStack src) {
    var r = realm(src);
    var b = WorldBrain.get(src.getServer());
    long day = src.getLevel().getGameTime() / Realm.DAY;
    say(src, T.tr("§6Director: %s events so far, %s alive", r.count[Realm.Stat.EVENTS.ordinal()], r.events.size()));
    for (var e : r.events) say(src, Director.describe(e, b));
    var sb = new StringBuilder();
    for (int k = 0; k < Director.KINDS; k++) if (r.kindCool[k] > day) sb.append(' ').append(Director.NAME[k]).append('+').append(r.kindCool[k] - day).append('d');
    say(src, T.tr("§7cooling:%s", sb.length() == 0 ? " none" : sb.toString()));
    return r.events.size();
  }

  private static int chronicle(CommandSourceStack src, int n) {
    var r = realm(src);
    int shown = 0;
    for (var it = r.chronicle.descendingIterator(); it.hasNext() && shown < n; shown++) {
      var c = it.next();
      say(src, Component.empty().append(T.tr("Day %s  ", c.time() / Realm.DAY)).append(Realm.line(c)));
    }
    if (shown == 0) say(src, T.tr("Nothing has been written yet."));
    return shown;
  }

  private static int whispers(CommandSourceStack src) {
    var r = realm(src);
    if (r.whispers.isEmpty()) say(src, T.tr("Nothing is whispered."));
    for (var it = r.whispers.descendingIterator(); it.hasNext(); ) {
      var w = it.next();
      say(src, T.tr("%s §7truth %s, told %s times, heard by %s", Realm.line(w), w.truth(), w.hops(), Integer.bitCount(w.heard())));
    }
    return r.whispers.size();
  }

  // ------------------------------------------------------------------ cost and simulation

  private static int cost(CommandSourceStack src) {
    say(src, T.tr("§6Realm cost since the server started (ms per call, mean and slowest)"));
    for (int i = 0; i < 5; i++) {
      long n = Math.max(1, Realm.CALLS[i]);
      say(src, T.tr("%s: %s mean, %s slowest, %s calls", Realm.labelOf(i), String.format(Locale.ROOT, "%.4f", Realm.NANOS[i] / 1e6 / n), String.format(Locale.ROOT, "%.3f", Realm.MAXN[i] / 1e6), Realm.CALLS[i]));
    }
    return 1;
  }

  /** Runs the world forward on a copy: the brain and the realm are written to NBT and read back, so the real world is not touched. */
  private static int simulate(CommandSourceStack src, int days) {
    var server = src.getServer();
    var b0 = WorldBrain.get(server);
    var r0 = realm(src);
    WorldBrain b;
    Realm r;
    boolean synthetic = b0.settlements.size() < 8;
    long seed = r0.seed;
    if (synthetic) {
      b = Sim.world(seed);
      r = Realm.fresh(seed);
    } else {
      b = WorldBrain.CODEC.parse(NbtOps.INSTANCE, WorldBrain.CODEC.encodeStart(NbtOps.INSTANCE, b0).getOrThrow()).getOrThrow();
      r = Realm.CODEC.parse(NbtOps.INSTANCE, Realm.CODEC.encodeStart(NbtOps.INSTANCE, r0).getOrThrow()).getOrThrow();
    }
    // the copy runs on its own clock, from the world's own time; the real cost counters are kept
    long[] n0 = Realm.NANOS.clone(), c0 = Realm.CALLS.clone(), m0 = Realm.MAXN.clone();
    var rep = Sim.run(b, r, days, seed, true);
    System.arraycopy(n0, 0, Realm.NANOS, 0, 5);
    System.arraycopy(c0, 0, Realm.CALLS, 0, 5);
    System.arraycopy(m0, 0, Realm.MAXN, 0, 5);
    say(src, synthetic ? T.tr("§6Simulated %s days of a synthetic world (this world has too few settlements)", days) : T.tr("§6Simulated %s days on a copy of this world", days));
    for (var line : rep.lines) say(src, Component.literal(line));
    for (var f : rep.failures) say(src, Component.literal("§c" + f));
    if (rep.failures.isEmpty()) say(src, T.tr("§aEvery invariant held."));
    return rep.failures.size();
  }
}
