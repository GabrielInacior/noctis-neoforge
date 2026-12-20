package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

/**
 * {@code /noctis follow [quest]}, {@code /noctis unfollow <quest>} and {@code /noctis atlas}. Any player may use them on themselves. Without
 * an argument follow lists the quests followed. A quest is named by its id, the first characters of the id, or its template when only one
 * open quest has it, the same way as {@code /noctis quest}.
 */
final class AtlasCommand {
  private AtlasCommand() {}

  static void register(CommandDispatcher<CommandSourceStack> d) {
    d.register(
        literal("noctis")
            .then(literal("follow").executes(c -> list(c.getSource().getPlayerOrException())).then(argument("quest", StringArgumentType.word()).suggests(AtlasCommand::suggest).executes(c -> set(c, true))))
            .then(literal("unfollow").then(argument("quest", StringArgumentType.word()).suggests(AtlasCommand::suggest).executes(c -> set(c, false))))
            .then(literal("atlas").executes(c -> markers(c.getSource().getPlayerOrException()))));
  }

  private static java.util.concurrent.CompletableFuture<com.mojang.brigadier.suggestion.Suggestions> suggest(CommandContext<CommandSourceStack> c, com.mojang.brigadier.suggestion.SuggestionsBuilder b) {
    if (c.getSource().getEntity() instanceof ServerPlayer p) {
      var book = Quests.peek(p);
      if (book != null) for (var q : book.quests) if (q.state.live()) b.suggest(q.id.toString().substring(0, 8), Quests.title(q));
    }
    return b.buildFuture();
  }

  private static int set(CommandContext<CommandSourceStack> c, boolean on) throws CommandSyntaxException {
    var p = c.getSource().getPlayerOrException();
    var s = Quests.server(p);
    var book = Quests.peek(p);
    var q = book == null ? null : book.find(StringArgumentType.getString(c, "quest"));
    if (q == null || !q.state.live()) {
      c.getSource().sendFailure(T.tr("You carry no such quest."));
      return 0;
    }
    var e = AtlasData.of(s).get(p.getUUID());
    boolean now = e != null && e.isFollowed(q.id.toString());
    if (now == on) {
      c.getSource().sendSuccess(() -> on ? T.tr("You already follow %s.", Quests.title(q)) : T.tr("You do not follow %s.", Quests.title(q)), false);
      return 1;
    }
    var r = AtlasServer.toggle(s, p, q);
    c.getSource().sendSuccess(() -> r == AtlasServer.Followed.FOLLOWED ? T.tr("You follow %s.", Quests.title(q)) : r == AtlasServer.Followed.UNFOLLOWED ? T.tr("You stop following %s.", Quests.title(q)) : T.tr("You can follow %s quests at once. Stop following one first.", AtlasData.FOLLOW), false);
    return r == AtlasServer.Followed.FULL ? 0 : 1;
  }

  private static int list(ServerPlayer p) {
    var s = Quests.server(p);
    var e = AtlasData.of(s).get(p.getUUID());
    var b = Quests.peek(p);
    int n = 0;
    if (e != null && b != null)
      for (var id : e.follow) {
        var q = b.find(NemesisData.uuid(id));
        if (q == null || !q.state.live()) continue;
        n++;
        p.sendSystemMessage(Component.empty().append(Component.literal("◆ ")).append(DialogueQuests.text(q, "title")).append(Component.literal("  (" + id.substring(0, 8) + ")")));
      }
    if (n == 0) p.sendSystemMessage(T.tr("You follow no quest. Open the Journal and choose Follow."));
    return n;
  }

  private static int markers(ServerPlayer p) {
    var list = Waypoints.of(p, true);
    for (var m : list)
      p.sendSystemMessage(Component.literal(m.type() + " ").append(m.label()).append(Component.literal(" " + Atlas.DIM_ID[Math.min(m.dim(), Atlas.DIM_ID.length - 1)] + " " + m.x() + " " + m.y() + " " + m.z() + (m.radius() > 0 ? " r" + m.radius() : ""))));
    return list.size();
  }
}
