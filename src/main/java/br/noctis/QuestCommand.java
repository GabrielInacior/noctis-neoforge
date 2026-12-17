package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import br.noctis.Quest.State;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import java.util.ArrayList;
import java.util.Locale;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

/**
 * {@code /noctis quest ...}. Permission level 2 for everything except {@code list}, {@code abandon} and {@code tier} on yourself, which
 * any player may use. list [player], offer &lt;template&gt; [player], accept &lt;id&gt;, complete &lt;id&gt;, fail &lt;id&gt;, abandon &lt;id&gt;,
 * tier [player], decisions [player], ripples, reset [player]. An id is a quest id, the first characters of one, or a template name when
 * only one open quest has it. The operator commands act on the player who runs them (or the named player).
 */
final class QuestCommand {
  private QuestCommand() {}

  static void register(CommandDispatcher<CommandSourceStack> d) {
    var templates = QuestTemplates.ids();
    var quest = literal("quest");
    quest.then(
        literal("list")
            .executes(c -> list(c.getSource(), c.getSource().getPlayerOrException()))
            .then(argument("player", EntityArgument.player()).requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS)).executes(c -> list(c.getSource(), EntityArgument.getPlayer(c, "player")))));
    quest.then(
        literal("tier")
            .executes(c -> tier(c.getSource(), c.getSource().getPlayerOrException()))
            .then(argument("player", EntityArgument.player()).requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS)).executes(c -> tier(c.getSource(), EntityArgument.getPlayer(c, "player")))));
    quest.then(literal("abandon").then(argument("id", StringArgumentType.word()).executes(c -> act(c, 3))));
    quest.then(
        literal("offer")
            .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
            .then(
                argument("template", StringArgumentType.word())
                    .suggests((c, b) -> SharedSuggestionProvider.suggest(templates, b))
                    .executes(c -> offer(c.getSource(), c.getSource().getPlayerOrException(), StringArgumentType.getString(c, "template")))
                    .then(argument("player", EntityArgument.player()).executes(c -> offer(c.getSource(), EntityArgument.getPlayer(c, "player"), StringArgumentType.getString(c, "template"))))));
    quest.then(literal("accept").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS)).then(argument("id", StringArgumentType.word()).executes(c -> act(c, 0))));
    quest.then(literal("complete").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS)).then(argument("id", StringArgumentType.word()).executes(c -> act(c, 1))));
    quest.then(literal("fail").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS)).then(argument("id", StringArgumentType.word()).executes(c -> act(c, 2))));
    quest.then(
        literal("decisions")
            .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
            .executes(c -> decisions(c.getSource(), c.getSource().getPlayerOrException()))
            .then(argument("player", EntityArgument.player()).executes(c -> decisions(c.getSource(), EntityArgument.getPlayer(c, "player")))));
    quest.then(literal("ripples").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS)).executes(c -> ripples(c.getSource(), c.getSource().getPlayerOrException())));
    quest.then(
        literal("reset")
            .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
            .executes(c -> reset(c.getSource(), c.getSource().getPlayerOrException()))
            .then(argument("player", EntityArgument.player()).executes(c -> reset(c.getSource(), EntityArgument.getPlayer(c, "player")))));
    d.register(literal("noctis").then(quest));
  }

  private static void say(CommandSourceStack src, Component c) {
    src.sendSuccess(() -> c, false);
  }

  static Component stateText(State s) {
    return switch (s) {
      case OFFERED -> T.k("noctis.quest.state.offered", "Offered");
      case ACTIVE -> T.k("noctis.quest.state.active", "Active");
      case READY -> T.k("noctis.quest.state.ready", "Ready");
      case COMPLETED -> T.k("noctis.quest.state.completed", "Completed");
      case FAILED -> T.k("noctis.quest.state.failed", "Failed");
      case EXPIRED -> T.k("noctis.quest.state.expired", "Expired");
      case ABANDONED -> T.k("noctis.quest.state.abandoned", "Abandoned");
    };
  }

  static int list(CommandSourceStack src, ServerPlayer p) {
    var s = src.getServer();
    var b = QuestData.of(s).get(p.getUUID());
    if (b == null || b.quests.isEmpty()) {
      say(src, T.k("noctis.quest.cmd.none", "§7No quests."));
      return 0;
    }
    double power = Quests.playerPower(p);
    say(src, T.k("noctis.quest.cmd.head", "§6Quests §7• %s active • %s offered • %s finished", b.live(), b.count(State.OFFERED), b.finished()));
    int shown = 0;
    for (var q : b.quests) {
      if (q.state.finished() && ++shown > 8) continue;
      var d = Quests.danger(q.power, power);
      say(src, T.k("noctis.quest.cmd.row", "§7%s §e%s §7• %s §7• tier %s • %s • recommended level %s", q.id.toString().substring(0, 8), stateText(q.state), Quests.title(q), q.tier, d.text(), Quests.recommendedLevel(q.power)));
      if (q.state.open()) for (var o : q.objectives) say(src, T.k("noctis.quest.cmd.obj", "§8  %s §7%s/%s", Quests.describe(q, o), o.progress, o.goal));
    }
    return 1;
  }

  static int offer(CommandSourceStack src, ServerPlayer p, String template) {
    var s = src.getServer();
    var tpl = QuestTemplates.get(template.toLowerCase(Locale.ROOT));
    if (tpl == null) {
      src.sendFailure(T.k("noctis.quest.cmd.unknown", "§cNo quest template called %s.", template));
      return 0;
    }
    var ctx = Quests.defaultContext(s, p, tpl);
    var r = Quests.tryOffer(s, p, tpl.id, null, ctx.toParams(), Quests.clock(s));
    if (r.quest() == null) {
      src.sendFailure(T.k("noctis.quest.cmd.refused", "§cNot offered: %s.", r.why()));
      return 0;
    }
    say(src, T.k("noctis.quest.cmd.offered", "§aOffered %s to %s §7(%s)", Quests.title(r.quest()), p.getName(), r.quest().id.toString().substring(0, 8)));
    return 1;
  }

  /** accept 0, complete 1, fail 2, abandon 3: on the quest of the player who runs the command. */
  private static int act(CommandContext<CommandSourceStack> c, int what) throws CommandSyntaxException {
    var src = c.getSource();
    var p = src.getPlayerOrException();
    var b = QuestData.of(src.getServer()).get(p.getUUID());
    var q = b == null ? null : b.find(StringArgumentType.getString(c, "id"));
    if (q == null) {
      src.sendFailure(T.k("noctis.quest.cmd.nosuch", "§cNo single quest matches %s.", StringArgumentType.getString(c, "id")));
      return 0;
    }
    boolean ok =
        switch (what) {
          case 0 -> Quests.accept(p, q);
          case 1 -> Quests.complete(p, q);
          case 2 -> Quests.fail(p, q, "operator");
          default -> Quests.abandon(p, q);
        };
    if (!ok) {
      src.sendFailure(T.k("noctis.quest.cmd.illegal", "§cThat quest is %s: it cannot do that now.", stateText(q.state)));
      return 0;
    }
    return 1;
  }

  static int tier(CommandSourceStack src, ServerPlayer p) {
    var s = src.getServer();
    int level = Web.level(p), stage = Noctis.stage(p);
    say(src, T.k("noctis.quest.cmd.tier", "§6Tier %s §7• Blood Level %s, stage %s: levels give %s, the stage allows %s", Quests.tierCap(level, stage, 100, false), level, stage, Quests.tierForLevel(level), stage + 2));
    var brain = WorldBrain.get(s);
    var sb = new StringBuilder();
    for (int f = 0; f < WorldBrain.F; f++) {
      int e = brain.esteem(p.getUUID(), f);
      if (e != 0) sb.append(Denizens.FACTIONS[f].id()).append(' ').append(e).append("→").append(Quests.tierCap(level, stage, e, true)).append("  ");
    }
    if (sb.length() > 0) say(src, T.k("noctis.quest.cmd.esteem", "§7Esteem allows (esteem, then tier): %s", sb.toString().trim()));
    say(src, T.k("noctis.quest.cmd.power", "§7Your power %s • the daily quest XP limit is %s", Math.round(Quests.playerPower(p)), Quests.dailyCap(level)));
    return 1;
  }

  static int decisions(CommandSourceStack src, ServerPlayer p) {
    var b = QuestData.of(src.getServer()).get(p.getUUID());
    if (b == null || b.decisions.isEmpty()) {
      say(src, T.k("noctis.quest.cmd.nodec", "§7No decisions."));
      return 0;
    }
    say(src, T.k("noctis.quest.cmd.dechead", "§6Decisions §7• %s kept • conscience %s", b.decisions.size(), Quests.conscienceName(b.conscience)));
    var rows = new ArrayList<>(b.decisions);
    for (int i = Math.max(0, rows.size() - 12); i < rows.size(); i++) {
      var d = rows.get(i);
      say(src, T.k("noctis.quest.cmd.decrow", "§7day %s • %s %s • %s%s", d.time / Quest.DAY, d.node, d.option, d.weight.name().toLowerCase(Locale.ROOT), d.outcome.isEmpty() ? "" : " → " + d.outcome));
    }
    return 1;
  }

  static int ripples(CommandSourceStack src, ServerPlayer p) {
    var s = src.getServer();
    var b = QuestData.of(s).get(p.getUUID());
    if (b == null || b.ripples.isEmpty()) {
      say(src, T.k("noctis.quest.cmd.noripple", "§7No ripples pending."));
      return 0;
    }
    long now = Quests.clock(s);
    for (var r : QuestRipples.pending(b)) say(src, T.k("noctis.quest.cmd.ripple", "§7%s in %s", r.id, WorldCommand.ago(r.when - now)));
    return 1;
  }

  static int reset(CommandSourceStack src, ServerPlayer p) {
    Quests.reset(src.getServer(), p.getUUID());
    say(src, T.k("noctis.quest.cmd.reset", "§aThe quest book of %s is empty.", p.getName()));
    return 1;
  }
}
