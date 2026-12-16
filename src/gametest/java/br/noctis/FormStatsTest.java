package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.ai.attributes.Attributes;

/** A transformation has to be worth something: stats while it lasts, none after, growing with stage, pact and mastery. */
final class FormStatsTest {
  private FormStatsTest() {}

  private static double stat(java.util.List<FormStats.Stat> l, String id) {
    for (var s : l) if (s.id().equals(id)) return s.value();
    return Double.NaN;
  }

  static void run(GameTestHelper test) {
    int checks = 0;
    // pure profile: every pact gets health and damage, every stage more than the last, the three pacts differ
    for (int f = 1; f <= 3; f++) {
      for (int line = -1; line < 13; line++) {
        if (line >= 0 && Bloodline.pact(line) != f) continue;
        double hp1 = stat(FormStats.profile(f, line, 1, 1), "form_health");
        double hp2 = stat(FormStats.profile(f, line, 2, 1), "form_health");
        double hp3 = stat(FormStats.profile(f, line, 3, 1), "form_health");
        test.assertTrue(hp1 > 0 && hp2 > hp1 && hp3 > hp2, "form health grows with the stage: pact " + f + " line " + line + " " + hp1 + "/" + hp2 + "/" + hp3);
        double d1 = stat(FormStats.profile(f, line, 1, 1), "form_damage");
        double d3 = stat(FormStats.profile(f, line, 3, 1), "form_damage");
        test.assertTrue(d1 > 0 && d3 > d1, "form damage grows with the stage: pact " + f + " line " + line);
        test.assertTrue(stat(FormStats.profile(f, line, 3, 1.5), "form_health") > hp3, "a greater form gives more");
        checks += 4;
      }
    }
    test.assertTrue(stat(FormStats.profile(3, -1, 1, 1), "form_armor") > stat(FormStats.profile(1, -1, 1, 1), "form_armor") + 2, "the hunter's form is armour");
    test.assertTrue(stat(FormStats.profile(2, -1, 3, 1), "form_health") > stat(FormStats.profile(1, -1, 3, 1), "form_health"), "the werewolf is the bulkiest");
    test.assertTrue(stat(FormStats.profile(1, -1, 1, 1), "form_stride") > 0, "the vampire is quick");
    // on a real player: bonuses while the form lasts, all gone after
    var p = test.makeMockServerPlayerInLevel();
    put(p, "path", 2);
    put(p, "line", 1 + Bloodline.MOONHOWL);
    double hp = p.getMaxHealth(), dmg = p.getAttributeValue(Attributes.ATTACK_DAMAGE), armor = p.getAttributeValue(Attributes.ARMOR);
    FormStats.apply(p, true);
    test.assertTrue(p.getMaxHealth() > hp + 5, "the wolf form adds hearts: " + hp + " -> " + p.getMaxHealth());
    test.assertTrue(p.getAttributeValue(Attributes.ATTACK_DAMAGE) > dmg + 1, "the wolf form hits harder");
    test.assertTrue(p.getAttributeValue(Attributes.ARMOR) > armor, "the wolf form has thicker skin");
    test.assertTrue(p.getHealth() >= p.getMaxHealth() - 0.01, "the new hearts arrive full");
    FormStats.apply(p, true);
    double once = p.getMaxHealth();
    FormStats.apply(p, true);
    test.assertTrue(p.getMaxHealth() == once, "applying twice does not stack");
    FormStats.apply(p, false);
    test.assertTrue(p.getMaxHealth() == hp && p.getAttributeValue(Attributes.ATTACK_DAMAGE) == dmg && p.getAttributeValue(Attributes.ARMOR) == armor,
        "everything is gone when the form ends");
    test.assertTrue(p.getHealth() <= p.getMaxHealth(), "health never exceeds the maximum after the form");
    test.assertTrue(!FormStats.summary(p).isEmpty(), "the chat line lists the gifts");
    checks += 9;
    System.out.println("NOCTIS FORMSTATS " + checks + " checks passed");
  }
}
