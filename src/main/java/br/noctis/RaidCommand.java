package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import java.util.List;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;

/**
 * {@code /noctis world raids ...}: the operator's window onto the raid book (docs/FACTION_AI.md 4.9). list shows the raids
 * under way and the last reports; plan forces a raid of a faction on a player (skipping the gates but not the master
 * switch); advance moves a raid to its next phase at once; abort ends it with no consequences; report prints the last
 * report; emissary calls the faction's emissary to the nearest of its settlements; cost prints what the raid tick costs.
 */
final class RaidCommand {
  private RaidCommand() {}

  static LiteralArgumentBuilder<CommandSourceStack> node(List<String> ids) {
    return literal("raids")
        .executes(c -> list(c.getSource()))
        .then(literal("list").executes(c -> list(c.getSource())))
        .then(
            literal("plan")
                .then(
                    argument("faction", StringArgumentType.word())
                        .suggests((c, b) -> SharedSuggestionProvider.suggest(ids, b))
                        .executes(c -> plan(c.getSource(), StringArgumentType.getString(c, "faction"), c.getSource().getPlayerOrException()))
                        .then(argument("player", EntityArgument.player()).executes(c -> plan(c.getSource(), StringArgumentType.getString(c, "faction"), EntityArgument.getPlayer(c, "player"))))))
        .then(literal("advance").executes(c -> advance(c.getSource(), c.getSource().getPlayerOrException())).then(argument("player", EntityArgument.player()).executes(c -> advance(c.getSource(), EntityArgument.getPlayer(c, "player")))))
        .then(literal("abort").executes(c -> abort(c.getSource(), c.getSource().getPlayerOrException())).then(argument("player", EntityArgument.player()).executes(c -> abort(c.getSource(), EntityArgument.getPlayer(c, "player")))))
        .then(literal("report").executes(c -> report(c.getSource(), c.getSource().getPlayerOrException())).then(argument("player", EntityArgument.player()).executes(c -> report(c.getSource(), EntityArgument.getPlayer(c, "player")))))
        .then(
            literal("emissary")
                .then(
                    argument("faction", StringArgumentType.word())
                        .suggests((c, b) -> SharedSuggestionProvider.suggest(ids, b))
                        .executes(c -> emissary(c.getSource(), StringArgumentType.getString(c, "faction"), c.getSource().getPlayerOrException()))))
        .then(literal("cost").executes(c -> cost(c.getSource())));
  }

  private static void say(CommandSourceStack src, Component c) {
    src.sendSuccess(() -> c, false);
  }

  static int list(CommandSourceStack src) {
    var l = src.getLevel();
    var b = WorldBrain.get(l);
    var book = Raids.book(l);
    long now = l.getGameTime();
    say(src, T.tr("§6Raids §7• %s under way • %s planned and %s resolved in all • %s reports kept", book.active(), book.planned, book.resolved, book.history.size()));
    for (var r : book.raids) {
      if (!r.live()) continue;
      long next = switch (r.phase) {
        case SCOUTS -> r.t[0];
        case WARNING -> r.t[1];
        case MARCH -> r.t[2];
        default -> r.t[3];
      };
      say(src, T.tr("%s §7on %s • %s • strength %s • intel %s%% • in %s • %s/%s/%s %s", WorldCommand.faction(r.faction), r.name, T.tr(r.phase.label), r.strength, r.intel, WorldCommand.ago(next - now), r.alive.length == 0 ? 0 : Raids.sum(r.alive), r.units.size(), r.wave, r.commander == null ? "" : r.commander.name));
    }
    int n = 0;
    for (var it = book.history.descendingIterator(); it.hasNext() && n < 5; n++) {
      var r = it.next();
      say(src, T.tr("§8%s ago §7• %s on %s: %s (%s of %s raiders fell)", WorldCommand.ago(now - r.time()), WorldCommand.faction(r.faction()), r.name(), T.tr(Raids.Outcome.of(r.outcome()).label), r.lost(), r.sent()));
    }
    say(src, T.tr("§8Peace: %s truces, %s atonements, %s emissaries, %s duels • %s tributes, %s treaties signed, %s broken", book.peace.truces.size(), book.peace.atone.size(), book.peace.emissaries.size(), book.peace.duels.size(), book.peace.tributes, book.peace.signed, book.peace.broken));
    return book.active();
  }

  static int plan(CommandSourceStack src, String faction, ServerPlayer p) {
    int f = WorldBrain.factionOrNone(faction);
    if (f < 0) {
      src.sendFailure(T.tr("Unknown faction %s. Try vesper, frostfang, dawn, thorns, pale, cinder, ashen, penitent or bjorn.", faction));
      return 0;
    }
    var l = src.getLevel();
    var b = WorldBrain.get(l);
    var book = Raids.book(l);
    long now = l.getGameTime();
    var g = book.gate(l.getServer(), b, p, f, now, true);
    if (g != Raids.Gate.OK) {
      src.sendFailure(T.tr("No raid planned: %s.", gateWords(g)));
      return 0;
    }
    var r = book.plan(l.getServer(), b, p, f, now, true);
    if (r == null) {
      src.sendFailure(T.tr("No raid planned."));
      return 0;
    }
    say(src, T.tr("§7Raid of %s planned on %s at %s, %s %s. Strength %s. Scouts until %s, warning until %s, assault in %s, led by %s.", WorldCommand.faction(f), p.getDisplayName(), r.tx, r.tz, r.hearth ? T.tr("(their hearth)") : T.tr("(the player)"), r.strength, WorldCommand.ago(r.t[0] - now), WorldCommand.ago(r.t[1] - now), WorldCommand.ago(r.t[2] - now), r.commander.name));
    return 1;
  }

  static Component gateWords(Raids.Gate g) {
    return switch (g) {
      case DISABLED -> T.tr("raids are switched off");
      case CREATIVE -> T.tr("the player is in creative or spectator mode");
      case PEACEFUL -> T.tr("the difficulty is peaceful");
      case LEVEL -> T.tr("the Blood Level is below the raid gate");
      case RUNG -> T.tr("the grudge is below the Reprisals rung");
      case FRESH -> T.tr("the player has only just arrived");
      case TRUCE -> T.tr("a truce is in force");
      case ACTIVE -> T.tr("a raid is already planned against this player");
      case CAP -> T.tr("the world already has as many raids as it allows");
      case COOLDOWN -> T.tr("the cooldown has not run out");
      case BUSY -> T.tr("the faction is busy with a bigger war");
      case NO_ORIGIN -> T.tr("the faction has no settlement in range");
      case PUPPET -> T.tr("its Prince is the player's Mole and has stood the clan down");
      default -> T.tr("ready");
    };
  }

  static Raids.Raid mine(CommandSourceStack src, ServerPlayer p) {
    var r = Raids.book(src.getLevel()).raidOf(p.getUUID());
    if (r == null) src.sendFailure(T.tr("%s has no raid under way.", p.getDisplayName()));
    return r;
  }

  static int advance(CommandSourceStack src, ServerPlayer p) {
    var r = mine(src, p);
    if (r == null) return 0;
    var l = src.getLevel();
    boolean ok = Raids.book(l).advance(l.getServer(), WorldBrain.get(l), r, l.getGameTime());
    say(src, T.tr("§7The raid of %s is now in the phase: %s.", WorldCommand.faction(r.faction), T.tr(r.phase.label)));
    return ok ? 1 : 0;
  }

  static int abort(CommandSourceStack src, ServerPlayer p) {
    var r = mine(src, p);
    if (r == null) return 0;
    var l = src.getLevel();
    Raids.book(l).abort(l.getServer(), WorldBrain.get(l), r, l.getGameTime());
    say(src, T.tr("§7The raid of %s on %s was aborted.", WorldCommand.faction(r.faction), p.getDisplayName()));
    return 1;
  }

  static int report(CommandSourceStack src, ServerPlayer p) {
    var book = Raids.book(src.getLevel());
    Raids.Report last = null;
    for (var r : book.history) if (r.player().equals(p.getUUID())) last = r;
    if (last == null) {
      src.sendFailure(T.tr("No report on record for %s.", p.getDisplayName()));
      return 0;
    }
    for (var line : Raids.lines(last)) say(src, line);
    return 1;
  }

  static int emissary(CommandSourceStack src, String faction, ServerPlayer p) {
    int f = WorldBrain.factionOrNone(faction);
    if (f < 0) {
      src.sendFailure(T.tr("Unknown faction %s. Try vesper, frostfang, dawn, thorns, pale, cinder, ashen, penitent or bjorn.", faction));
      return 0;
    }
    var l = (ServerLevel) p.level();
    var m = Peace.summon(l, p, f, l.getGameTime());
    if (m == null) {
      src.sendFailure(T.tr("No emissary could be called: one already waits, or no loaded settlement of that faction is near."));
      return 0;
    }
    say(src, T.tr("§7An emissary of %s now waits at %s, %s, %s.", WorldCommand.faction(f), m.getBlockX(), m.getBlockY(), m.getBlockZ()));
    return 1;
  }

  static int cost(CommandSourceStack src) {
    double avg = Raids.statTicks == 0 ? 0 : Raids.statNanos / 1e6 / Raids.statTicks;
    say(src, T.tr("§7Raid tick: %s ms per second on average, %s ms at most, over %s ticks.", String.format(java.util.Locale.ROOT, "%.4f", avg), String.format(java.util.Locale.ROOT, "%.4f", Raids.statMax / 1e6), Raids.statTicks));
    return 1;
  }
}
