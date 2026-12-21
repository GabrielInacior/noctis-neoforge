package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.Items;

/**
 * The Compact (docs/PLAN_NEMESIS_CORE.md). Phase 0: five claims of the outside review that were true and are fixed, each with
 * its regression test. Every block makes its own mock player so that nothing leaks into the rest of the run.
 */
final class CompactTest {
  private CompactTest() {}

  static void run(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    System.out.println("NOCTIS CompactTest difficulty=" + test.getLevel().getDifficulty());
    webPoints(test, p);
    helmets(test, p);
    eldersAreNotFarmed(test, p);
    trialWrit(test, p);
  }

  /** The Web screen used to show level minus spent points while the server paid START_POINTS and a bonus every second level. */
  private static void webPoints(GameTestHelper test, ServerPlayer p) {
    for (int level : new int[] {1, 2, 10, 50}) {
      test.assertTrue(new Web.Sync(level, 0, 1, new long[] {1}).points() == Web.earned(level), "Client points at level " + level + ": " + new Web.Sync(level, 0, 1, new long[] {1}).points());
      test.assertTrue(new Web.Sync(level, 0, 1, new long[] {0b1011}).points() == Web.earned(level) - 2, "Client points after two nodes at level " + level);
    }
    test.assertTrue(new Web.Sync(1, 0, 1, new long[] {1}).points() >= Web.START_POINTS, "A new character sees its starting points");
    put(p, "path", 1);
    test.assertTrue(new Web.Sync(Web.level(p), 0, 1, Web.bits(p)).points() == Web.points(p), "Client and server count the same points");
  }

  /** Only a vampire set's own helmet keeps the sun off. A pumpkin, an iron helm or a werewolf's helm does not. */
  private static void helmets(GameTestHelper test, ServerPlayer p) {
    p.setItemSlot(EquipmentSlot.HEAD, net.minecraft.world.item.ItemStack.EMPTY);
    test.assertTrue(!Foundry.vampireHelm(p), "No helmet does not shield");
    p.setItemSlot(EquipmentSlot.HEAD, new net.minecraft.world.item.ItemStack(Items.IRON_HELMET));
    test.assertTrue(!Foundry.vampireHelm(p), "An iron helmet does not shield");
    p.setItemSlot(EquipmentSlot.HEAD, new net.minecraft.world.item.ItemStack(Items.CARVED_PUMPKIN));
    test.assertTrue(!Foundry.vampireHelm(p), "A pumpkin does not shield");
    p.setItemSlot(EquipmentSlot.HEAD, Foundry.item("frost_helmet").getDefaultInstance());
    test.assertTrue(!Foundry.vampireHelm(p), "A werewolf helmet does not shield");
    for (int line = 0; line < 4; line++)
      for (String tier : Foundry.TIERS) {
        p.setItemSlot(EquipmentSlot.HEAD, Foundry.item(tier + Foundry.SETS[line] + "_helmet").getDefaultInstance());
        test.assertTrue(Foundry.vampireHelm(p), "Vampire helmet shields: " + tier + Foundry.SETS[line]);
      }
    p.setItemSlot(EquipmentSlot.HEAD, net.minecraft.world.item.ItemStack.EMPTY);
  }

  /** Calling an Elder at an altar was a reward (+60 standing). It is a Field kill: the house resents it. And the sworn cannot call their own. */
  private static void eldersAreNotFarmed(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    test.assertTrue(Elders.lineOfKind(1) == 0 && Elders.lineOfKind(2) == 4 && Elders.lineOfKind(3) == 8 && Elders.lineOfKind(4) == -1, "Elder kinds map to their lines");
    var spot = p.blockPosition().above(2);
    put(p, "path", 1);
    put(p, "blevel", ELDERS);
    put(p, "line", 1); // sworn to Vesper
    var rite = Rites.ALL.stream().filter(r -> r.id().equals("elder_1")).findFirst().orElseThrow();
    test.assertTrue(!Rites.perform(p, level, spot, rite), "A sworn player cannot call their own Elder");
    test.assertTrue(level.getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(96)).isEmpty(), "No Elder came for the heir");
    put(p, "line", 0);
    if (level.getDifficulty() == Difficulty.PEACEFUL) return;
    put(p, "rep1", 0);
    var boss = Dread.spawn(level, spot, 1, p);
    test.assertTrue(boss != null, "The Elder is spawned");
    boss.die(p.damageSources().playerAttack(p));
    test.assertTrue(get(p, "rep1") < 0, "Killing an Elder at an altar lowers the house's regard: " + get(p, "rep1"));
    boss.discard();
  }

  /** The Trial Writ: given at the oath, calls the Trial of the player's pact at an altar with no other offering. */
  private static void trialWrit(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    test.assertTrue(Foundry.item("trial_writ") != null && Foundry.item("trial_writ") != Items.AIR, "Trial Writ is registered");
    var writ = Rites.ALL.stream().filter(r -> r.id().equals("trial_writ")).toList();
    test.assertTrue(writ.size() == 1 && writ.get(0).offerings().length == 1 && writ.get(0).offerings()[0].equals("noctis:trial_writ"), "One rite takes only the Writ");
    // every oath hands one over: the first meeting and the return, for every line
    for (int index = 0; index < Bloodline.LINES.length; index++)
      for (String phase : new String[] {"first", "return"}) {
        final int line = index;
        var sc = DialogueScripts.get(Elders.scriptId(line, phase));
        test.assertTrue(sc != null, "Oath scene " + line + " " + phase);
        boolean gives = sc.nodes().values().stream().flatMap(n -> n.options().stream())
            .anyMatch(o -> o.effects().contains("oath:" + Bloodline.LINES[line].id()) && o.effects().contains("give:noctis:trial_writ*1"));
        test.assertTrue(gives, "Swearing to " + Bloodline.LINES[line].id() + " (" + phase + ") gives the Writ");
      }
    int before = p.getInventory().countItem(Foundry.item("trial_writ"));
    Elders.give(p, "noctis:trial_writ*1");
    test.assertTrue(p.getInventory().countItem(Foundry.item("trial_writ")) == before + 1, "The Elder's give: effect reaches the inventory");
    put(p, "line", 0);
    put(p, "blevel", 1);
    var spot = p.blockPosition().above(2);
    test.assertTrue(!Rites.perform(p, level, spot, writ.get(0)), "Level 6 is still required for the Writ");
    if (level.getDifficulty() == Difficulty.PEACEFUL) return;
    put(p, "blevel", TRIALS);
    for (int pact = 1; pact <= 3; pact++) {
      put(p, "path", pact);
      test.assertTrue(Rites.perform(p, level, spot, writ.get(0)), "The Writ calls a Trial for pact " + pact);
      // the search stays near the altar: tests that run at the same time in the same level spawn bosses of their own, and a 96 block radius reached them
      var boss = level.getEntitiesOfClass(Dread.Boss.class, new net.minecraft.world.phys.AABB(spot).inflate(32));
      test.assertTrue(boss.size() == 1 && boss.get(0).kind() == 3 + pact, "The Trial is the pact's own: pact " + pact + " expects kind " + (3 + pact) + ", found " + boss.stream().map(b -> b.kind() + "@" + b.position() + (b.isAlive() ? "" : " dead")).toList());
      boss.forEach(b -> b.discard());
    }
  }
}
