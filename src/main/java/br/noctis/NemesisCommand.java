package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.network.chat.Component;

/**
 * {@code /noctis nemesis ...}, for operators (permission level 2): list the chart of a faction or the nine, inspect one Nemesis
 * (everything the engine knows, whatever the player knows), promote one a rank, kill one, make a new one, forget them all, and
 * sim N to let N in-game days of the daily work pass at once (the days are added to the engine's clock, not to the world's).
 * A target is an id, a name or the start of a name that no one else shares.
 */
final class NemesisCommand {
  private NemesisCommand() {}

  static void register(CommandDispatcher<CommandSourceStack> d) {
    var ids = new ArrayList<String>();
    for (var f : Denizens.FACTIONS) ids.add(f.id());
    d.register(
        literal("noctis")
            .then(
                literal("nemesis")
                    .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                    .executes(c -> list(c.getSource(), -1))
                    .then(
                        literal("list")
                            .executes(c -> list(c.getSource(), -1))
                            .then(
                                argument("faction", StringArgumentType.word())
                                    .suggests((c, b) -> SharedSuggestionProvider.suggest(ids, b))
                                    .executes(c -> list(c.getSource(), faction(c.getSource(), StringArgumentType.getString(c, "faction"))))))
                    .then(literal("inspect").then(argument("who", StringArgumentType.greedyString()).executes(c -> inspect(c.getSource(), StringArgumentType.getString(c, "who")))))
                    .then(literal("promote").then(argument("who", StringArgumentType.greedyString()).executes(c -> promote(c.getSource(), StringArgumentType.getString(c, "who")))))
                    .then(literal("kill").then(argument("who", StringArgumentType.greedyString()).executes(c -> kill(c.getSource(), StringArgumentType.getString(c, "who")))))
                    .then(
                        literal("spawn")
                            .then(
                                argument("faction", StringArgumentType.word())
                                    .suggests((c, b) -> SharedSuggestionProvider.suggest(ids, b))
                                    .executes(c -> spawn(c.getSource(), StringArgumentType.getString(c, "faction"), 2))
                                    .then(argument("rank", IntegerArgumentType.integer(1, Nemesis.MAX_RANK)).executes(c -> spawn(c.getSource(), StringArgumentType.getString(c, "faction"), IntegerArgumentType.getInteger(c, "rank"))))))
                    .then(
                        literal("turn")
                            .then(
                                argument("faction", StringArgumentType.word())
                                    .suggests((c, b) -> SharedSuggestionProvider.suggest(ids, b))
                                    .then(argument("rank", IntegerArgumentType.integer(1, Nemesis.MAX_RANK - 1)).executes(c -> turn(c.getSource(), StringArgumentType.getString(c, "faction"), IntegerArgumentType.getInteger(c, "rank"))))))
                    .then(literal("reset").executes(c -> reset(c.getSource())))
                    .then(literal("sim").then(argument("days", IntegerArgumentType.integer(1, 3650)).executes(c -> sim(c.getSource(), IntegerArgumentType.getInteger(c, "days")))))
                    .then(literal("cost").executes(c -> cost(c.getSource()))))
            .then(
                literal("compact")
                    .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                    .executes(c -> compactShow(c.getSource()))
                    .then(
                        literal("grant")
                            .then(
                                argument("how", StringArgumentType.word())
                                    .suggests((c, b) -> SharedSuggestionProvider.suggest(List.of("slain", "stolen", "given"), b))
                                    .executes(c -> compactGrant(c.getSource(), StringArgumentType.getString(c, "how"), Seat.MAREN))
                                    .then(
                                        argument("elder", StringArgumentType.word())
                                            .suggests((c, b) -> SharedSuggestionProvider.suggest(SLUGS, b))
                                            .executes(c -> compactGrant(c.getSource(), StringArgumentType.getString(c, "how"), elder(c.getSource(), StringArgumentType.getString(c, "elder")))))))
                    .then(literal("clear").executes(c -> compactClear(c.getSource()))))
            .then(
                literal("seat")
                    .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                    .then(
                        literal("summon")
                            .executes(c -> seatSummon(c.getSource(), true))
                            .then(literal("receiving").executes(c -> seatSummon(c.getSource(), true)))
                            .then(literal("siege").executes(c -> seatSummon(c.getSource(), false)))
                            .then(
                                argument("elder", StringArgumentType.word())
                                    .suggests((c, b) -> SharedSuggestionProvider.suggest(SLUGS, b))
                                    .executes(c -> seatSummon(c.getSource(), elder(c.getSource(), StringArgumentType.getString(c, "elder")), true))
                                    .then(literal("receiving").executes(c -> seatSummon(c.getSource(), elder(c.getSource(), StringArgumentType.getString(c, "elder")), true)))
                                    .then(literal("siege").executes(c -> seatSummon(c.getSource(), elder(c.getSource(), StringArgumentType.getString(c, "elder")), false)))))
                    .then(
                        literal("enter")
                            .then(
                                argument("elder", StringArgumentType.word())
                                    .suggests((c, b) -> SharedSuggestionProvider.suggest(SLUGS, b))
                                    .executes(c -> seatEnter(c.getSource(), elder(c.getSource(), StringArgumentType.getString(c, "elder"))))))));
  }

  static int compactShow(CommandSourceStack src) {
    try {
      var p = src.getPlayerOrException();
      var line = new StringBuilder();
      for (int i = 0; i < Bloodline.LINES.length; i++)
        if (Compact.how(p, i) != Compact.NONE) line.append(Bloodline.LINES[i].id()).append(' ').append(Compact.id(Compact.how(p, i))).append(" (bond ").append(Compact.bond(p, i)).append(")  ");
      int end = Noctis.data(p).getIntOr(Verdict.ENDING, 0);
      if (end != 0) line.append(" ending ").append(end);
      say(src, Component.literal(line.length() == 0 ? "No Tessera yet." : line.toString().trim()));
      return Compact.count(p);
    } catch (CommandSyntaxException e) {
      fail(src, T.tr("§cOnly a player can ask."));
      return 0;
    }
  }

  static final List<String> SLUGS = List.of("maren", "rada", "naamah", "steinar");

  /** The Elder a command names, or Maren (with the failure said) when the name is not one. */
  static Seat.Spec elder(CommandSourceStack src, String slug) {
    for (var s : Seat.ALL) if (s.slug().equals(slug.toLowerCase(Locale.ROOT))) return s;
    fail(src, T.tr("§cNo Elder is called %s. Try maren, rada, naamah or steinar.", slug));
    return Seat.MAREN;
  }

  static int compactGrant(CommandSourceStack src, String how, Seat.Spec elder) {
    try {
      var p = src.getPlayerOrException();
      int h = Compact.howOf(how);
      if (h == Compact.NONE) {
        fail(src, T.tr("§cThe three paths are slain, stolen and given."));
        return 0;
      }
      return Compact.award(p, elder.line(), h) ? 1 : 0;
    } catch (CommandSyntaxException e) {
      fail(src, T.tr("§cOnly a player can ask."));
      return 0;
    }
  }

  static int compactClear(CommandSourceStack src) {
    try {
      var p = src.getPlayerOrException();
      Noctis.data(p).remove("tess");
      Noctis.data(p).remove("bonds");
      say(src, T.tr("§aYour Compact record is empty."));
      return 1;
    } catch (CommandSyntaxException e) {
      fail(src, T.tr("§cOnly a player can ask."));
      return 0;
    }
  }

  static int seatSummon(CommandSourceStack src, boolean receiving) {
    return seatSummon(src, Seat.MAREN, receiving);
  }

  /** Opens the Seat room of a Gehena Elder for the operator, as the key would (SeatArena). */
  static int seatEnter(CommandSourceStack src, Seat.Spec elder) {
    try {
      return SeatArena.enter(src.getPlayerOrException(), elder) ? 1 : 0;
    } catch (CommandSyntaxException e) {
      fail(src, T.tr("§cOnly a player can ask."));
      return 0;
    }
  }

  static int seatSummon(CommandSourceStack src, Seat.Spec elder, boolean receiving) {
    try {
      var boss = Seat.summon(src.getPlayerOrException(), elder, receiving);
      return boss == null ? 0 : 1;
    } catch (CommandSyntaxException e) {
      fail(src, T.tr("§cOnly a player can ask."));
      return 0;
    }
  }

  private static void say(CommandSourceStack src, Component c) {
    src.sendSuccess(() -> c, false);
  }

  private static void fail(CommandSourceStack src, Component c) {
    src.sendFailure(c);
  }

  private static int faction(CommandSourceStack src, String id) {
    int f = WorldBrain.factionOrNone(id.toLowerCase(Locale.ROOT));
    if (f < 0) fail(src, T.tr("§cThere is no faction called %s.", id));
    return f;
  }

  private static Rec who(CommandSourceStack src, NemesisData d, String text) {
    var n = d.find(text);
    if (n == null) fail(src, T.tr("§cNo single Nemesis matches %s.", text));
    return n;
  }

  static String chart(NemesisData d, int f) {
    var sb = new StringBuilder();
    for (int r = Nemesis.MAX_RANK; r >= 2; r--) sb.append(r).append(':').append(d.seated(f, r)).append('/').append(Nemesis.SEATS[r]).append(' ');
    sb.append("1:").append(d.seated(f, 1));
    return sb.toString();
  }

  static int list(CommandSourceStack src, int f) {
    var s = src.getServer();
    var d = Nemesis.data(s);
    if (f < 0 && !Nemesis.enabled()) say(src, T.tr("§7The Nemesis system is switched off in the config."));
    if (f < 0) {
      say(src, T.tr("§6Nemeses §7• %s kept • %s lines in the chronicle", d.byId.size(), d.chronicle.size()));
      for (int i = 0; i < NemesisData.F; i++) {
        if (!d.seeded[i] && d.fac[i].isEmpty()) {
          say(src, T.tr("%s §7• no chart yet", WorldCommand.faction(i)));
          continue;
        }
        int dead = d.count(i, State.DEAD), exiled = d.count(i, State.EXILED);
        say(src, T.tr("%s §7• chart %s • %s dead, %s exiled", WorldCommand.faction(i), chart(d, i), dead, exiled));
      }
      return 1;
    }
    Nemesis.ensureSeeded(d, f, Nemesis.clock(d, src.getLevel().getGameTime()));
    say(src, T.tr("%s §7• chart %s", WorldCommand.faction(f), chart(d, f)));
    var rows = new ArrayList<>(d.fac[f]);
    rows.sort(Comparator.<Rec>comparingInt(n -> n.state == State.DEAD ? 1 : 0).thenComparing(Comparator.<Rec>comparingInt(n -> -n.rank)).thenComparing(n -> n.name));
    for (var n : rows) say(src, T.tr("§7%s %s §7• %s • power %s", n.rank, Nemesis.plain(n), T.tr(n.state.label), Math.round(Nemesis.power(n))));
    return 1;
  }

  static int inspect(CommandSourceStack src, String text) {
    var d = Nemesis.data(src.getServer());
    var n = who(src, d, text);
    if (n == null) return 0;
    long now = Nemesis.clock(d, src.getLevel().getGameTime());
    say(src, T.tr("§6%s §7• %s • %s", Nemesis.plain(n), WorldCommand.faction(n.faction), T.tr(n.state.label)));
    var ep = Nemesis.epithetText(n);
    if (!ep.getString().isEmpty()) say(src, T.tr("§7Known as: %s", ep));
    say(src, T.tr("§7Power %s • xp %s • kills %s • raids led %s • duels %s won, %s lost • scars %s • fear %s", Math.round(Nemesis.power(n)), n.xp, n.kills, n.raids, n.won, n.lost, n.scars, n.fear));
    for (int i : NemesisTraits.of(n.traits)) {
      var t = NemesisTraits.POOL[n.bloc()][i];
      say(src, T.tr("§e%s §7• perk: %s • flaw: %s • tell: %s", T.tr(t.name()), T.tr(t.perk()), T.tr(t.flaw()), T.tr(t.tell())));
    }
    if (n.usurper) say(src, T.tr("§cA usurper: it took a seat it had not earned."));
    var rival = d.get(n.rival);
    if (rival != null) say(src, T.tr("§7Rival: %s", Nemesis.plain(rival)));
    if (n.state == State.WOUNDED || n.state == State.HIDING) say(src, T.tr("§7Back in %s", WorldCommand.ago(n.until - now)));
    if (n.state == State.DEAD) say(src, T.tr("§7Died %s ago, %s", WorldCommand.ago(now - n.diedAt), n.by.isEmpty() ? T.tr("with no one to blame") : T.tr("by %s", n.by)));
    var p = src.getPlayer();
    if (p != null) say(src, T.tr("§7You know it at level %s of 3.", n.knowledge(p.getUUID())));
    if (!n.memory.isEmpty()) {
      var memo = Component.empty();
      for (var m : n.memory) memo.append(memo.getSiblings().isEmpty() ? Component.empty() : Component.literal(", ")).append(T.tr(m.kind.label));
      say(src, T.tr("§7Remembers: %s", memo));
    }
    say(src, T.tr("§8%s", n.id.toString()));
    return 1;
  }

  static int promote(CommandSourceStack src, String text) {
    var d = Nemesis.data(src.getServer());
    var n = who(src, d, text);
    if (n == null) return 0;
    long now = Nemesis.clock(d, src.getLevel().getGameTime());
    int r = n.rank + 1;
    if (n.state == State.DEAD || n.state == State.EXILED) {
      fail(src, T.tr("§c%s is not in the clan any more.", n.name));
      return 0;
    }
    if (r > Nemesis.MAX_RANK || d.seated(n.faction, r) >= Nemesis.SEATS[r]) {
      fail(src, T.tr("§cNo free seat above %s: the rank is full.", n.name));
      return 0;
    }
    n.xp = Math.max(n.xp, Nemesis.XP[r]);
    Nemesis.promote(d, n, r, now, false);
    d.pend |= 1 << n.faction;
    say(src, T.tr("§a%s now stands as %s.", n.name, Nemesis.rankName(n.bloc(), n.rank)));
    return 1;
  }

  static int kill(CommandSourceStack src, String text) {
    var d = Nemesis.data(src.getServer());
    var n = who(src, d, text);
    if (n == null) return 0;
    if (n.state == State.DEAD) {
      fail(src, T.tr("§c%s is already dead.", n.name));
      return 0;
    }
    Nemesis.kill(d, n, Nemesis.clock(d, src.getLevel().getGameTime()), 4, "");
    say(src, T.tr("§a%s is dead. The seat is vacant.", n.name));
    return 1;
  }

  static int spawn(CommandSourceStack src, String id, int rank) {
    int f = faction(src, id);
    if (f < 0) return 0;
    var d = Nemesis.data(src.getServer());
    long now = Nemesis.clock(d, src.getLevel().getGameTime());
    Nemesis.ensureSeeded(d, f, now);
    if (d.seated(f, rank) >= Nemesis.SEATS[rank]) {
      fail(src, T.tr("§cEvery seat of that rank is taken. Kill one first."));
      return 0;
    }
    var n = Nemesis.create(d, f, rank, now, d.rnd());
    if (n == null) {
      fail(src, T.tr("§cThe faction keeps as many Nemeses as the config allows."));
      return 0;
    }
    d.log(now, NemesisData.Chron.NAMED, f, n.name, "", n.rank);
    say(src, T.tr("§aA new Nemesis: %s of %s.", Nemesis.plain(n), WorldCommand.faction(f)));
    return 1;
  }

  /** Operator: the strongest free Nemesis of a rank becomes the caller's Mole, fully known (the cheapest way to see the Mole panel). */
  static int turn(CommandSourceStack src, String id, int rank) {
    int f = faction(src, id);
    if (f < 0) return 0;
    try {
      var p = src.getPlayerOrException();
      var d = Nemesis.data(src.getServer());
      long now = Nemesis.clock(d, src.getLevel().getGameTime());
      Nemesis.ensureSeeded(d, f, now);
      NemesisData.Rec pick = null;
      for (var r : d.fac[f]) if (r.rank == rank && r.state.seated() && r.turned == null && (pick == null || Nemesis.power(r) > Nemesis.power(pick))) pick = r;
      if (pick == null) {
        fail(src, T.tr("§cNobody of that rank is free to turn."));
        return 0;
      }
      Nemesis.know(pick, p.getUUID(), 3);
      NemesisVerbs.resolve(d, pick, NemesisVerbs.Verb.TURN, p.getUUID(), p.getPlainTextName(), now, p.blockPosition().asLong());
      pick.informed = now;
      say(src, T.tr("§a%s is your Mole now.", Nemesis.plain(pick)));
      return 1;
    } catch (CommandSyntaxException e) {
      fail(src, T.tr("§cOnly a player can ask."));
      return 0;
    }
  }

  static int reset(CommandSourceStack src) {
    Nemesis.data(src.getServer()).reset();
    say(src, T.tr("§aEvery Nemesis and the chronicle are forgotten."));
    return 1;
  }

  static int sim(CommandSourceStack src, int days) {
    var s = src.getServer();
    var d = Nemesis.data(s);
    int before = d.chronicle.size();
    for (int i = 0; i < days; i++) {
      d.skew += Nemesis.DAY;
      long now = Nemesis.clock(d, s.overworld().getGameTime());
      long day = now / Nemesis.DAY;
      for (int f = 0; f < NemesisData.F; f++) {
        Nemesis.dailyTick(d, f, day, now);
        d.lastDay[f] = day;
      }
    }
    int dead = 0, alive = 0;
    for (var n : d.byId.values()) if (n.state == State.DEAD) dead++;
    else alive++;
    say(src, T.tr("§a%s days passed. %s Nemeses alive, %s dead and remembered, the chronicle holds %s lines.", days, alive, dead, d.chronicle.size()));
    var last = new ArrayList<NemesisData.Entry>(d.chronicle);
    for (int i = Math.max(0, last.size() - 5); i < last.size(); i++) say(src, Component.literal("§7• ").append(Nemesis.line(last.get(i))));
    return Math.max(1, d.chronicle.size() - before);
  }

  static int cost(CommandSourceStack src) {
    double ms = Nemesis.statTicks == 0 ? 0 : Nemesis.statNanos / 1e6 / Nemesis.statTicks;
    say(src, T.tr("§7The check ran %s times, served %s factions, %s ms each on average and %s ms at most.", Nemesis.statTicks, Nemesis.statServed, String.format(Locale.ROOT, "%.4f", ms), String.format(Locale.ROOT, "%.4f", Nemesis.statMax / 1e6)));
    return 1;
  }
}
