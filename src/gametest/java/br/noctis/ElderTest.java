package br.noctis;

import br.noctis.Dialogue.Result;
import br.noctis.DialogueNet.Choose;
import br.noctis.QuestData.Weight;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.block.Blocks;

/**
 * The Elders of the Hall of Oaths: every bloodline has its three conversations, every one of the thirteen can be sworn at its altar
 * and nowhere else, the oath needs a conversation, a confirmation and the player still standing there, it applies once, and the
 * conversation that opens depends on what the player did before. Everything goes through the same calls a client's clicks make.
 */
final class ElderTest {
  private ElderTest() {}

  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[ElderTest] FAILED: {}", message);
    }
  }

  static ServerLevel hall(ServerPlayer p) {
    return p.level().getServer().getLevel(Hall.KEY);
  }

  /** Where the altar of a bloodline stands. */
  static BlockPos altar(ServerLevel hall, int line) {
    int pact = Bloodline.pact(line), k = Bloodline.place(line);
    if (pact == 2) {
      int[] at = new StarHall(hall, Hall.originX(pact)).at(k, StarHall.END - 5, 0);
      return new BlockPos(Hall.originX(pact) + at[0], Hall.FLOOR + 3, at[1]);
    }
    return new Hall.Site(hall, Hall.originX(pact)).at(k, 23, 0, 3);
  }

  static void stand(ServerPlayer p, BlockPos altar) {
    p.teleportTo(hall(p), altar.getX() + .5, altar.getY() + 1, altar.getZ() + .5, Set.of(), 0, 0, true);
  }

  /** Picks the option whose text is this option of this node of the session's script. */
  static Result pick(ServerPlayer p, Dialogue.Session s, String node, int option, boolean confirmed) {
    String key = "noctis.dlg." + s.script + "." + node + ".o" + option;
    var options = s.view.options();
    for (int i = 0; i < options.size(); i++)
      if (DialogueTest.key(options.get(i).text()).equals(key)) return Dialogue.choose(p, s.id, s.step, i, confirmed);
    return Result.OUT_OF_RANGE;
  }

  static void leave(ServerPlayer p, Dialogue.Session s) {
    Dialogue.choose(p, s.id, s.step, Choose.LEAVE, false);
  }

  /** Swears the way a player does, for a player already in the Hall: speak to the Elder, choose the oath, confirm, take leave. */
  static boolean swear(ServerPlayer p, int line) {
    var at = altar(hall(p), line);
    stand(p, at);
    var s = Elders.open(p, line, at);
    if (s == null) return false;
    if (s.script.endsWith("_first")) {
      if (pick(p, s, "start", 4, false) != Result.OK) return false;
      if (pick(p, s, "decide", 1, false) != Result.CONFIRM || pick(p, s, "decide", 1, true) != Result.OK) return false;
    } else if (pick(p, s, "start", 1, false) != Result.CONFIRM || pick(p, s, "start", 1, true) != Result.OK) return false;
    boolean sworn = Bloodline.line(p) == line;
    leave(p, s);
    return sworn;
  }

  static void run(GameTestHelper test) {
    checks = 0;
    FAILED.clear();
    var server = test.getLevel().getServer();
    try {
      scripts();
      for (int pact = 1; pact <= 3; pact++) pact(test, pact);
      forged(test);
      words();
    } catch (RuntimeException e) {
      check(false, "The Elder test threw " + e);
      LOG.error("[ElderTest] exception", e);
    } finally {
      Dialogue.SESSIONS.clear();
      Journals.LAST.clear();
      QuestData.of(server).reset();
      WorldBrain.get(server).reset();
    }
    LOG.info("[ElderTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " Elder checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  static void scripts() {
    check(Elders.SLUG.length == Bloodline.LINES.length, "One Elder per bloodline");
    for (int line = 0; line < Bloodline.LINES.length; line++) {
      String id = Bloodline.LINES[line].id();
      for (var phase : new String[] {"first", "return", "own"}) {
        var sc = DialogueScripts.get(Elders.scriptId(line, phase));
        check(sc != null, "A " + phase + " conversation exists for " + id);
        if (sc == null) continue;
        check(sc.has("kind:oath") && sc.has("char:" + Elders.SLUG[line]) && sc.tag("trigger:").equals("oath"), "Tags of " + sc.id());
        int oaths = 0;
        boolean right = true;
        for (var n : sc.nodes().values())
          for (var o : n.options())
            for (var e : o.effects())
              if (e.startsWith("oath:")) {
                oaths++;
                right &= e.equals("oath:" + id) && o.weight() == Weight.DEFINING && !o.confirm().isEmpty();
              }
        check(right, "Every oath option of " + sc.id() + " is its own bloodline's, defining, with a confirmation");
        check(phase.equals("own") ? oaths == 0 : oaths > 0, "Oath options only before the oath: " + sc.id());
      }
    }
  }

  static void pact(GameTestHelper test, int pact) {
    var p = DialogueTest.player(test, 20, pact);
    Noctis.put(p, "line", 0);
    check(Hall.enter(p), "A bound player enters the hall of pact " + pact);
    int[] lines = Bloodline.linesOf(pact);
    for (int line : lines) {
      String id = Bloodline.LINES[line].id();
      var at = altar(hall(p), line);
      check(Hall.lineOfAltar(net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(hall(p).getBlockState(at).getBlock()).getPath()) == line, "The altar of " + id + " stands where it should");
      stand(p, at);
      var s = Elders.open(p, line, at);
      check(s != null && s.script.equals(Elders.scriptId(line, "first")), "A first meeting with the Elder of " + id);
      if (s == null) continue;
      check(s.view.oath() == line && s.view.options().size() == 4, "The first page offers gives, costs, wants and the decision: " + id);
      check(pick(p, s, "start", 1, false) == Result.OK && pick(p, s, "gives", 3, false) == Result.OK && pick(p, s, "rivals", 1, false) == Result.OK, "What the blood gives, and a rival: " + id);
      check(pick(p, s, "r1", 3, false) == Result.OK && pick(p, s, "decide", 3, false) == Result.OK, "Walking away from " + id);
      check(Quests.flag(p, Elders.refusedFlag(line)) && Bloodline.line(p) < 0, "A refusal is remembered and swears nothing: " + id);
      leave(p, s);
      check(Hall.inHall(p), "Refusing an Elder keeps the player in the Hall to hear another: " + id);
      s = Elders.open(p, line, at);
      check(s != null && s.script.equals(Elders.scriptId(line, "return")), "Coming back to " + id + " after refusing reads differently");
      if (s != null) leave(p, s);
    }
    Hall.leave(p);

    for (int line : lines) {
      String id = Bloodline.LINES[line].id();
      Noctis.put(p, "line", 0);
      check(Hall.enter(p), "Back in the hall for " + id);
      check(swear(p, line), "The oath of " + id + " can be sworn at its altar");
      check(!Hall.inHall(p), "Once sworn and dismissed, the player is home: " + id);
      check(Hall.enter(p), "A sworn player may visit the Hall: " + id);
      var at = altar(hall(p), line);
      stand(p, at);
      var own = Elders.open(p, line, at);
      check(own != null && own.script.equals(Elders.scriptId(line, "own")), "A sworn player speaks to their own Elder: " + id);
      if (own != null) {
        check(pick(p, own, "start", 1, false) == Result.OK && pick(p, own, "task", 1, false) == Result.OK && pick(p, own, "secret", 2, false) == Result.OK, "The own conversation plays through: " + id);
        leave(p, own);
        check(Hall.inHall(p), "Ending a visit does not throw the visitor out: " + id);
      }
      int other = lines[0] == line ? lines[1] : lines[0];
      var theirs = altar(hall(p), other);
      stand(p, theirs);
      check(Elders.open(p, other, theirs) == null && Bloodline.line(p) == line, "No second oath at another altar: " + id);
      Hall.leave(p);
    }
  }

  /** Everything a modified client can try against the oath, on the one bloodline the old command could not even reach. */
  static void forged(GameTestHelper test) {
    int line = Bloodline.BJORN;
    var p = DialogueTest.player(test, 20, 2);
    Noctis.put(p, "line", 0);
    var home = hall(p);
    Hall.build(home, 2);
    var at = altar(home, line);
    check(Elders.open(p, line, at) == null, "No conversation from outside the Hall");
    check(Hall.enter(p), "Into the wolves' hall");
    stand(p, at);
    check(!Hall.choose(p, line) && Bloodline.line(p) < 0, "No oath without a conversation");
    var commands = p.level().getServer().getCommands();
    commands.performPrefixedCommand(p.createCommandSourceStack(), "noctis hall " + line);
    commands.performPrefixedCommand(p.createCommandSourceStack(), "noctis hall 5");
    check(Bloodline.line(p) < 0, "The old command swears nothing");
    check(Elders.open(p, line, at.above(3)) == null, "No conversation at a block that is not the altar");
    check(Elders.open(p, Bloodline.FROST, at) == null, "No conversation with one Elder at another's altar");

    var s = Elders.open(p, line, at);
    check(s != null, "The Jarl speaks");
    if (s == null) return;
    check(!Hall.choose(p, line) && Bloodline.line(p) < 0, "An open conversation alone is not an oath");
    int firstStep = s.step;
    check(pick(p, s, "start", 4, true) == Result.OK, "To the decision");
    check(Dialogue.choose(p, s.id, firstStep, 0, true) == Result.STALE, "An answer to an older page is stale");
    check(Dialogue.choose(p, s.id + 1000, s.step, 0, true) == Result.STALE, "An answer for another session is stale");
    check(Dialogue.choose(p, s.id, s.step, 99, true) == Result.OUT_OF_RANGE, "An option that is not on screen");
    check(pick(p, s, "decide", 1, true) == Result.CONFIRM && Bloodline.line(p) < 0, "A first click that claims to be confirmed is still only asked about");
    check(!Hall.choose(p, line) && Bloodline.line(p) < 0, "A pending confirmation is not an oath");
    check(Dialogue.choose(p, s.id, s.step, Choose.BACK, false) == Result.OK, "Not yet");
    check(pick(p, s, "decide", 1, true) == Result.CONFIRM && Bloodline.line(p) < 0, "After Not yet the question is asked again");

    p.teleportTo(home, at.getX() + 40.5, at.getY() + 1, at.getZ() + .5, Set.of(), 0, 0, true);
    check(pick(p, s, "decide", 1, true) == Result.GONE && Bloodline.line(p) < 0, "Confirming from far away swears nothing");
    check(!Dialogue.SESSIONS.containsKey(p.getUUID()), "And the conversation is over");

    stand(p, at);
    s = Elders.open(p, line, at);
    pick(p, s, "start", 4, false);
    check(pick(p, s, "decide", 1, false) == Result.CONFIRM, "Asked again");
    var block = home.getBlockState(at);
    home.setBlock(at, Blocks.AIR.defaultBlockState(), 2);
    check(pick(p, s, "decide", 1, true) == Result.GONE && Bloodline.line(p) < 0, "Confirming when the altar is gone swears nothing");
    home.setBlock(at, block, 2);

    Noctis.put(p, "path", 1);
    check(Elders.open(p, line, at) == null, "Another pact gets no conversation");
    Noctis.put(p, "path", 2);

    s = Elders.open(p, line, at);
    pick(p, s, "start", 4, false);
    pick(p, s, "decide", 1, false);
    int id = s.id, step = s.step;
    Noctis.put(p, "line", Bloodline.FROST + 1);
    check(pick(p, s, "decide", 1, true) == Result.LOCKED && Bloodline.line(p) == Bloodline.FROST, "An oath sworn elsewhere in the meantime wins");
    Noctis.put(p, "line", 0);
    Dialogue.close(p);

    s = Elders.open(p, line, at);
    pick(p, s, "start", 4, false);
    check(pick(p, s, "decide", 1, false) == Result.CONFIRM, "The real question");
    id = s.id;
    step = s.step;
    int index = s.pending;
    check(Dialogue.choose(p, id, step, index, true) == Result.OK && Bloodline.line(p) == line, "Bjornheim, line 12, can be sworn in the Hall");
    check(Hall.inHall(p) && s.sworn, "The Elder's last words come before the way home");
    check(Dialogue.choose(p, id, step, index, true) == Result.STALE && Bloodline.line(p) == line, "Replaying the confirmed packet does nothing");
    check(!Hall.choose(p, line) && !Hall.choose(p, Bloodline.FROST) && Bloodline.line(p) == line, "The oath applies exactly once");
    check(s.view.options().size() == 1, "After the oath there is only the way out");
    check(Dialogue.choose(p, s.id, s.step, 0, false) == Result.OK && !Hall.inHall(p), "Leave the Hall");
    check(!Dialogue.SESSIONS.containsKey(p.getUUID()) && Bloodline.line(p) == line, "Home, sworn, with no conversation left open");
  }

  /** The slot grammar of the client's text filler. */
  static void words() {
    Map<String, Component> named = Map.of("count", Component.literal("16"), "item", Component.literal("Vela"), "count_item", Component.literal("Vela ×16"));
    check(TextFill.apply("Traga {count} {item} até a porta.", named, true).equals("Traga Vela ×16 até a porta."), "A counted item is written without a plural");
    Map<String, Component> mobs = Map.of("count", Component.literal("16"), "item", Component.literal("zombies"));
    check(TextFill.apply("Kill {count} {item}.", mobs, false).equals("Kill 16 zombies."), "A plural that exists is kept");
    Map<String, Component> captain = Map.of("rank", Component.literal("a captain"));
    check(TextFill.apply("They made him a {rank}.", captain, false).equals("They made him a captain."), "No double article in English");
    check(TextFill.apply("The {rank} has been seen.", captain, false).equals("A captain has been seen."), "A definite article gives way too");
    Map<String, Component> capitao = Map.of("rank", Component.literal("um capitão"));
    check(TextFill.apply("Um {rank} que não tem medo.", capitao, true).equals("Um capitão que não tem medo."), "No double article in Portuguese");
    Map<String, Component> prince = Map.of("rank", Component.literal("Príncipe"));
    check(TextFill.apply("O {rank} chegou.", prince, true).equals("O Príncipe chegou."), "A plain name keeps the sentence's article");
  }
}
