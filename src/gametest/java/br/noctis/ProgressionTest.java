package br.noctis;

import static br.noctis.Noctis.*;

import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Set;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;

/**
 * Survival sanity: the road from the first relic to eternal gear never loses a link. The full graph (every item,
 * loot table, trade and drop) is checked by tools/progression_audit.py; this test pins the chain a player must walk
 * so a deleted recipe, an unreachable rite offering, a lowered level wall or a returning XP loop fails the build.
 */
final class ProgressionTest {
  private ProgressionTest() {}

  static String resource(String path) {
    try (InputStream in = ProgressionTest.class.getClassLoader().getResourceAsStream("data/noctis/" + path)) {
      return in == null ? null : new String(in.readAllBytes(), StandardCharsets.UTF_8);
    } catch (java.io.IOException e) {
      return null;
    }
  }

  static boolean registered(String id) {
    return BuiltInRegistries.ITEM.containsKey(Identifier.parse(id.contains(":") ? id : "noctis:" + id));
  }

  static void run(GameTestHelper test, ServerPlayer p) {
    // ---- the smithing ladder: every set and part has a recipe for every tier, with the right template and material
    String[][] ladder = {
        {"", "pact_upgrade_template", ""},
        {"ascendant_", "ascendant_upgrade_template", "vermilion_ingot"},
        {"exalted_", "exalted_upgrade_template", "gehenite_ingot"},
        {"eternal_", "eternal_upgrade_template", "primordial_core"}};
    for (String set : Foundry.SETS)
      for (String part : new String[] {"helmet", "chestplate", "leggings", "boots", "blade"}) {
        test.assertTrue(resource("recipe/initiate_" + set + "_" + part + ".json") != null, "Initiate recipe " + set + " " + part);
        for (String[] step : ladder) {
          String json = resource("recipe/smithing/" + step[0] + set + "_" + part + ".json");
          test.assertTrue(json != null, "Smithing recipe " + step[0] + set + "_" + part);
          test.assertTrue(json.contains(step[1]), "Template of " + step[0] + set + "_" + part);
          test.assertTrue(step[2].isEmpty() || json.contains(step[2]), "Material of " + step[0] + set + "_" + part);
        }
      }

    // ---- the Armory's late weapons are craftable and keep their level walls
    for (var entry : Exclusive.ARMORY_LEVEL.entrySet()) {
      test.assertTrue(resource("recipe/armory/" + entry.getKey() + ".json") != null, "Armory recipe " + entry.getKey());
      test.assertTrue(Exclusive.levelOf(Foundry.item(entry.getKey()).getDefaultInstance()) == entry.getValue(), "Armory level " + entry.getKey());
    }

    // ---- templates: each boss tier leaves the template the next step of the ladder asks for
    for (int k = 4; k <= 6; k++) test.assertTrue(Ores.templateOf(k).id().equals("pact"), "Trial template " + k);
    for (int k : new int[] {1, 2, 3, 9}) test.assertTrue(Ores.templateOf(k).id().equals("ascendant"), "Elder template " + k);
    test.assertTrue(Ores.templateOf(7).id().equals("ascendant") && Ores.templateOf(8).id().equals("exalted") && Ores.templateOf(0).id().equals("eternal"), "Vharn, Nyx and Seraph templates");
    test.assertTrue(Ores.templateOfSovereign(false).id().equals("ascendant") && Ores.templateOfSovereign(true).id().equals("exalted"), "Sovereign templates");
    for (String t : new String[] {"pact", "ascendant", "exalted", "eternal"}) test.assertTrue(registered(t + "_upgrade_template"), "Template " + t);

    // ---- rites: every offering exists, and no rite below the Nether asks for a Nether, End or Wither item
    Set<String> late = Set.of("minecraft:wither_rose", "minecraft:nether_star", "minecraft:wither_skeleton_skull", "minecraft:dragon_egg", "minecraft:elytra",
        "minecraft:ancient_debris", "minecraft:netherite_ingot", "minecraft:shulker_shell", "minecraft:dragon_breath");
    for (var rite : Rites.ALL)
      for (String offering : rite.offerings()) {
        test.assertTrue(registered(offering), "Offering exists " + offering);
        if (rite.id().startsWith("trial") || rite.id().startsWith("elder") || rite.id().equals("red_moon"))
          test.assertTrue(!late.contains(offering), "Rite " + rite.id() + " must not ask for " + offering);
      }

    // ---- the road to Gehena: the key, the frame and the two keepsakes that attune it
    test.assertTrue(resource("recipe/pilgrim_key.json") != null && registered("cinder_heart") && registered("void_eye") && registered("profane_obsidian"), "Crimson Gate chain");
    test.assertTrue(registered("primordial_core") && registered("gehenite_ingot") && registered("eclipse_shard"), "Late materials");
    test.assertTrue(Gehena.DROPS.length == 3 && Gehena.KINGS.length == 3, "Gehena kings drop their trophies");
    test.assertTrue(Noctis.FIRST_STEPS < Noctis.TRIALS && Noctis.TRIALS < Noctis.STAGE_2 && Noctis.STAGE_2 < Noctis.ELDERS && Noctis.ELDERS < Noctis.STAGE_3
        && Noctis.STAGE_3 < Noctis.VHARN && Noctis.VHARN < Noctis.NYX && Noctis.NYX < Noctis.GEHENA && Noctis.GEHENA < Noctis.GEHENA_KINGS && Noctis.GEHENA_KINGS < Noctis.SERAPH
        && Noctis.SERAPH < Web.MAX_LEVEL, "Level gates ascend and fit under the cap");

    // ---- no softlock: stripped logs come from an axe
    test.assertTrue(ProgressionTest.class.getClassLoader().getResource("data/neoforge/data_maps/block/strippables.json") != null, "Strippables map");

    // ---- level walls: the gear of a tier waits for the Blood Level of the boss that first drops it
    int savedPath = get(p, "path"), savedLevel = get(p, "blevel");
    boolean savedSurvival = Polish.survival;
    Polish.survival = true;
    put(p, "path", 1);
    String[] tiers = {"initiate_", "", "ascendant_", "exalted_", "eternal_"};
    int[] walls = {1, 6, 18, 40, 70};
    for (int t = 0; t < tiers.length; t++) {
      ItemStack piece = Foundry.item(tiers[t] + "vesper_chestplate").getDefaultInstance();
      test.assertTrue(Exclusive.levelOf(piece) == walls[t], "Wall of tier " + t);
      put(p, "blevel", Math.max(1, walls[t] - 1));
      test.assertTrue(walls[t] == 1 || !Exclusive.allowed(p, piece), "Tier " + t + " is shut below its wall (creative " + p.isCreative() + ", level " + Web.level(p) + ", path " + get(p, "path") + ", pact " + Exclusive.pactOf(piece) + ", wall " + Exclusive.levelOf(piece) + ")");
      put(p, "blevel", walls[t]);
      test.assertTrue(Exclusive.allowed(p, piece), "Tier " + t + " opens at its wall");
    }
    test.assertTrue(!Exclusive.allowed(p, Foundry.item("initiate_dawn_chestplate").getDefaultInstance()), "Pact wall still holds");
    put(p, "blevel", 100);

    // ---- experience: a long road, no free levels
    long total = 0;
    for (int lv = 1; lv < Web.MAX_LEVEL; lv++) {
      test.assertTrue(Web.need(lv + 1) > Web.need(lv), "Experience rises at level " + lv);
      total += Web.need(lv);
    }
    test.assertTrue(total >= 400_000 && total <= 800_000, "Cap costs " + total + " experience");
    test.assertTrue(Web.need(8) >= 250 && Web.need(18) >= 800, "Early levels are not free");

    // a grinder past the rate pays less, and a summoned or spawner mob pays little
    data(p).putLong("farmwin", now(p));
    put(p, "farmkills", 0);
    double first = Web.saturation(p), last = first;
    for (int i = 1; i < Web.FARM_RATE * 3; i++) last = Web.saturation(p);
    test.assertTrue(first == 1 && last <= Web.FARM_TAIL + 1e-9, "Saturation fades a grinder");
    data(p).putLong("farmwin", now(p) - 2400);
    test.assertTrue(Web.saturation(p) == 1, "Saturation resets every minute");

    // bosses pay once: the second Trial kill is worth a twentieth
    var level = test.getLevel();
    var realm = level.getServer().getLevel(REALM);
    if (realm != null && realm.getDifficulty() != net.minecraft.world.Difficulty.PEACEFUL) {
      put(p, "blevel", 10);
      put(p, "bxp", 0);
      data(p).putLong("bossxp", 0);
      var spot = p.blockPosition();
      var boss = Dread.spawn(realm, spot.above(2), 4, p);
      test.assertTrue(boss != null && Web.bossKey(boss) == 4, "Trial boss key");
      Web.kill(p, boss);
      int firstPay = get(p, "bxp") + sumNeed(10, get(p, "blevel"));
      test.assertTrue(firstPay >= Web.need(10) * .7 && firstPay <= Web.need(10), "First Trial kill pays most of a level, paid " + firstPay);
      int levelAfter = get(p, "blevel"), xpAfter = get(p, "bxp");
      Web.kill(p, boss);
      int again = (get(p, "bxp") - xpAfter) + sumNeed(levelAfter, get(p, "blevel"));
      test.assertTrue(again > 0 && again < Web.need(10) * .1, "A repeat Trial kill pays a sliver, paid " + again);
      boss.discard();
    }
    Polish.survival = savedSurvival;
    put(p, "path", savedPath);
    put(p, "blevel", savedLevel);
    data(p).putLong("bossxp", 0);
  }

  /** Experience of the levels climbed between two levels (the experience bar restarts at each). */
  static int sumNeed(int from, int to) {
    int sum = 0;
    for (int lv = from; lv < to; lv++) sum += Web.need(lv);
    return sum;
  }
}
