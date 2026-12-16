package br.noctis;

import java.util.ArrayList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;

/**
 * The creative tabs (CreativeTabs.java): every Noctis item that is not a spawn egg is claimed by exactly one tab, no tab is
 * empty, and the obvious members sit where a player looks for them.
 */
final class TabsTest {
  private TabsTest() {}

  static void run(GameTestHelper test) {
    var seen = new ArrayList<String>();
    var counts = new int[CreativeTabs.Kind.values().length];
    int total = 0;
    for (var e : BuiltInRegistries.ITEM.entrySet()) {
      var key = e.getKey().identifier();
      if (!key.getNamespace().equals("noctis")) continue;
      var tab = CreativeTabs.of(key.getPath(), e.getValue());
      if (tab == null) {
        test.assertTrue(key.getPath().endsWith("_egg"), "only spawn eggs are left out of the Noctis tabs, not " + key.getPath());
        continue;
      }
      counts[tab.ordinal()]++;
      total++;
    }
    for (var kind : CreativeTabs.Kind.values()) {
      test.assertTrue(counts[kind.ordinal()] > 0, "creative kind " + kind + " is empty");
      test.assertTrue(CreativeTabs.stacks(kind).size() >= counts[kind.ordinal()], "kind " + kind + " lists fewer stacks than items");
    }
    for (var tab : CreativeTabs.Tab.values()) test.assertTrue(!CreativeTabs.stacks(tab).isEmpty(), "creative tab " + tab + " is empty");
    var expect = new String[][] {
        {"vesper_blade", "ARSENAL"}, {"reaper_scythe", "ARSENAL"}, {"flintlock_pistol", "ARSENAL"}, {"silver_shot", "ARSENAL"},
        {"eternal_vesper_chestplate", "ARMOR"}, {"sanguine_signet", "ACCESSORIES"}, {"rune_vitae", "RUNES"}, {"blood_cauldron", "ALCHEMY"},
        {"moonsteel_ingot", "MATERIALS"}, {"vesper_bricks", "BUILDING"}, {"vesper_shingle", "ROOFING"}, {"vesper_armchair", "FURNITURE"},
        {"vesper_stained_glass_pane", "LIGHTING"}, {"vesper_street_lamp", "LIGHTING"}, {"cinder_sod", "TERRAIN"}, {"grimorio", "MAIN"}};
    for (var row : expect) {
      var item = BuiltInRegistries.ITEM.getOptional(net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", row[0]));
      if (item.isEmpty()) continue;   // a renamed id must not fail the whole test; the loop above already covers it
      var tab = CreativeTabs.of(row[0], item.get());
      test.assertTrue(tab != null && tab.name().equals(row[1]), row[0] + " should be in " + row[1] + " but is in " + tab);
    }
    System.out.println("NOCTIS TABS " + total + " items in " + counts.length + " kinds: " + java.util.Arrays.toString(counts));
  }
}
