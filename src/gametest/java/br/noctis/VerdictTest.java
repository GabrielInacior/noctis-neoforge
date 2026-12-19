package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.gametest.framework.GameTestHelper;

/**
 * The Verdict and the Corona (docs/PLAN_NEMESIS_CORE.md, Phase 4): who may stand at the altar for it, what each of the three answers
 * leaves in the record, the ending read from the four Tesserae, and the rules of the lifted Hall. The fight itself (the Echo as a boss in
 * the Hall) is played by the capture scene, not here: a mock player is never in the Hall.
 */
final class VerdictTest {
  private VerdictTest() {}

  static void run(GameTestHelper test) {
    scripts(test);
    var p = test.makeMockServerPlayerInLevel();
    ready(test, p);
    answers(test);
    endings(test);
    rules(test, p);
  }

  private static void scripts(GameTestHelper test) {
    for (int line = 0; line < Compact.OBTAINABLE.length; line++) {
      var sc = DialogueScripts.get(Elders.scriptId(line, "verdict"));
      test.assertTrue(sc != null, "The Verdict script of line " + line);
      var start = sc.nodes().get("start");
      var effects = new java.util.TreeSet<String>();
      for (var o : start.options()) effects.addAll(o.effects());
      test.assertTrue(effects.equals(java.util.Set.of("verdict:kill", "verdict:betray", "verdict:befriend")), "Three answers, each with its own effect: " + effects);
      for (var o : start.options())
        if (!o.effects().isEmpty()) test.assertTrue(o.weight() == QuestData.Weight.DEFINING && o.confirm() != null, "A Verdict answer is defining and confirmed");
    }
  }

  private static Object swear(net.minecraft.server.level.ServerPlayer p, int line) {
    put(p, "path", 1);
    put(p, "line", line + 1);
    data(p).remove("tess");
    data(p).remove(Verdict.ORPHANED);
    data(p).remove(Verdict.DEAF);
    data(p).remove(Verdict.ENDING);
    data(p).remove(Verdict.UNTIL);
    return null;
  }


  private static void ready(GameTestHelper test, net.minecraft.server.level.ServerPlayer p) {
    swear(p, 1);
    test.assertTrue(!Verdict.ready(p), "No Verdict with no Tessera");
    Compact.set(p, 0, Compact.SLAIN);
    Compact.set(p, 2, Compact.GIVEN);
    test.assertTrue(!Verdict.ready(p), "Two of three is not enough");
    Compact.set(p, 3, Compact.STOLEN);
    test.assertTrue(Verdict.ready(p), "The three others in the Corona open the Verdict");
    Compact.set(p, 1, Compact.GIVEN);
    test.assertTrue(!Verdict.ready(p), "Not twice: the socket is lit");
    swear(p, 1);
    for (int k : new int[] {0, 2, 3}) Compact.set(p, k, Compact.SLAIN);
    put(p, "path", 2);
    test.assertTrue(!Verdict.ready(p), "Only a vampire stands at it");
    put(p, "path", 1);
    data(p).putInt(Verdict.ORPHANED, 1);
    test.assertTrue(!Verdict.ready(p) && Verdict.deaf(p) && Verdict.lessonsClosed(p), "An orphaned player has no Verdict and a silent Echo");
  }

  private static void answers(GameTestHelper test) {
    var level = test.getLevel();
    for (int line = 0; line < Compact.OBTAINABLE.length; line++) {
      var spec = Seat.ofLine(line);
      for (String how : new String[] {"befriend", "betray", "kill"}) {
        var p = test.makeMockServerPlayerInLevel();
        swear(p, line);
        for (int k = 0; k < Compact.OBTAINABLE.length; k++) if (k != line) Compact.set(p, k, Compact.GIVEN);
        var d = Nemesis.data(level.getServer());
        d.reset();
        Nemesis.ensureSeeded(d, spec.faction(), Nemesis.clock(d, level.getGameTime()));
        test.assertTrue(Verdict.ready(p), "Ready for " + spec.slug());
        Verdict.take(p, line, how);
        switch (how) {
          case "befriend" -> {
            test.assertTrue(Compact.how(p, line) == Compact.GIVEN && d.elder[spec.faction()] == Seat.KIN, spec.slug() + " gives it freely and the House is kin");
            test.assertTrue(data(p).getIntOr(Verdict.ENDING, 0) == Verdict.CONCORD, "Four given is the Concord");
            test.assertTrue(!Verdict.deaf(p), "A friend is never deaf");
          }
          case "betray" -> {
            test.assertTrue(Compact.how(p, line) == Compact.STOLEN && d.elder[spec.faction()] == Seat.ROBBED, spec.slug() + " is robbed");
            test.assertTrue(Verdict.deaf(p) && !Verdict.orphaned(p) && Verdict.lessonsClosed(p), "The Echo is deaf for a while, and the oath is whole");
            var prince = Seat.best(d, spec.faction(), 6);
            test.assertTrue(prince != null && prince.memory.stream().anyMatch(m -> m.kind == NemesisData.Mem.BETRAYED && p.getUUID().equals(m.player)), "The Prince remembers who knew");
            test.assertTrue(data(p).getLongOr(Verdict.DEAF, 0) > level.getGameTime() + 6 * 24000L, "Seven days");
          }
          default -> test.assertTrue(Compact.how(p, line) == Compact.NONE && !Verdict.orphaned(p), "A kill is only begun by the answer: the fight comes when the Echo has spoken");
        }
        Verdict.take(p, line, how.equals("kill") ? "befriend" : how);
        test.assertTrue(how.equals("kill") || Compact.how(p, line) != Compact.NONE, "Idempotent");
      }
    }
  }

  private static void endings(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    int[][] cases = {{Compact.SLAIN, Compact.SLAIN, Compact.GIVEN, Compact.GIVEN, Verdict.TYRANT}, {Compact.STOLEN, Compact.GIVEN, Compact.STOLEN, Compact.GIVEN, Verdict.HIDDEN_HAND}, {Compact.GIVEN, Compact.GIVEN, Compact.GIVEN, Compact.SLAIN, Verdict.CONCORD}, {Compact.SLAIN, Compact.STOLEN, Compact.SLAIN, Compact.STOLEN, Verdict.TYRANT}};
    for (var c : cases) {
      swear(p, 0);
      for (int k = 0; k < 3; k++) Compact.set(p, k, c[k]);
      Verdict.corona(p);
      test.assertTrue(data(p).getIntOr(Verdict.ENDING, 0) == 0, "Three is not a Corona");
      Compact.set(p, 3, c[3]);
      Verdict.corona(p);
      test.assertTrue(data(p).getIntOr(Verdict.ENDING, 0) == c[4], "The ending is read from the four: " + c[4]);
      Verdict.corona(p);
      test.assertTrue(data(p).getIntOr(Verdict.ENDING, 0) == c[4], "Once");
    }
  }

  private static void rules(GameTestHelper test, net.minecraft.server.level.ServerPlayer p) {
    swear(p, 0);
    test.assertTrue(!Verdict.lifted(p), "The Hall protects by default");
    data(p).putLong(Verdict.UNTIL, p.level().getGameTime() + 100);
    test.assertTrue(Verdict.lifted(p), "A fight lifts the rule");
    data(p).putLong(Verdict.UNTIL, p.level().getGameTime() - 1);
    test.assertTrue(!Verdict.lifted(p), "And it ends by itself");
    data(p).remove(Verdict.UNTIL);
  }
}
