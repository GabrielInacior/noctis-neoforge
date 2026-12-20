package br.noctis;

import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleRecipeInput;

/**
 * The Limiar (docs/LIMIAR.md): the climate really reaches every Limiar biome and no other, no Overworld or Gehena creature is in a spawn
 * list, the blocks of the dimension exist and craft the way the vanilla ones do, and the dimension holds only its own structure sets.
 * tools/limiar_census.py makes the generation checks from the JSON, without a game.
 */
final class LimiarGenTest {
  private LimiarGenTest() {}

  static final java.util.List<String> CAVES = java.util.List.of("gloam_caverns", "silverroot_hollows", "moonshaft_caverns", "mirror_grotto", "mist_halls", "bone_warrens");
  static final String[] SURFACE = {"pale_heath", "shrine_downs", "silverwood", "gloam_marsh", "wraith_moors", "glass_cliffs", "spirit_fen", "mirror_shallows", "moon_pinewood", "fang_thicket", "rootfall", "mist_grove"};
  /** The wraith-kin of the other dimensions that the Limiar also haunts. */
  static final Set<String> REUSED = Set.of("wailing_spirit", "grave_herald", "crypt_archer", "grave_knight", "young_werewolf", "wild_werewolf", "scarred_werewolf", "packlord_werewolf");

  static Identifier id(String path) {
    return Identifier.fromNamespaceAndPath("noctis", path);
  }

  /** Realms 4 and 5: the forest blocks, the realm of each faction, the Limiar's quarry and wants, its wolf sites and the wolf-only reagents. */
  static void forestsAndHooks(GameTestHelper test, net.minecraft.server.level.ServerLevel limiar) {
    for (String leaf : new String[] {"amberwood_leaves", "russet_leaves", "silver_needles", "duskleaf", "plumleaf", "thornleaf", "mistleaf"})
      test.assertTrue(Flora.block(leaf).defaultBlockState().is(net.minecraft.tags.BlockTags.LEAVES), leaf + " is a leaf");
    for (String ground : new String[] {"elder_litter", "needle_mat", "root_mat", "thorn_litter", "mist_turf", "deep_moss"})
      test.assertTrue(Flora.block(ground).defaultBlockState().is(Fiends.LIMIAR_GROUND), ground + " is Limiar ground");
    for (String b : new String[] {"fungus_stalk", "cap_dusk", "cap_ember", "cap_pale", "cap_amber", "hang_moss"})
      test.assertTrue(Flora.block(b) != net.minecraft.world.level.block.Blocks.AIR && BuiltInRegistries.ITEM.getValue(id(b)) != Items.AIR, "Forest block or item missing: " + b);
    for (String f : new String[] {"giant_mushroom", "trunk_den", "walk_giants", "root_cave", "forest_brook"})
      test.assertTrue(limiar.registryAccess().lookupOrThrow(Registries.CONFIGURED_FEATURE).get(net.minecraft.resources.ResourceKey.create(Registries.CONFIGURED_FEATURE, id("limiar/wonder_" + f))).isPresent(), "Forest feature missing: " + f);
    // who lives where
    test.assertTrue(Denizens.FACTIONS[WorldBrain.faction("ashen")].livesIn("limiar") && !Denizens.FACTIONS[WorldBrain.faction("ashen")].livesIn("gehena"), "The Ashen Pack lives in the Limiar only");
    test.assertTrue(Denizens.FACTIONS[WorldBrain.faction("thorns")].livesIn("gehena") && !Denizens.FACTIONS[WorldBrain.faction("thorns")].livesIn("limiar"), "The Court of Thorns lives in Gehena only");
    test.assertTrue(Denizens.FACTIONS[WorldBrain.faction("frostfang")].livesIn("limiar") && Denizens.FACTIONS[WorldBrain.faction("frostfang")].livesIn("overworld"), "Frostfang holds the Overworld and the Limiar");
    test.assertTrue(Denizens.realm(limiar).equals("limiar") && Denizens.realm(test.getLevel()).equals("overworld"), "A level knows its realm");
    // quarry and wants of the Limiar
    for (var k : Fiends.limiarQuestKinds())
      test.assertTrue(k.limiar() || k.id().endsWith("_werewolf"), "A Limiar quest never asks for " + k.id());
    var rng = new java.util.Random(7);
    for (int i = 0; i < 40; i++) {
      var mob = DialogueQuests.cullMob(limiar, rng);
      test.assertTrue(mob.startsWith("noctis:") && java.util.Arrays.stream(Fiends.limiarQuestKinds()).anyMatch(k -> mob.equals("noctis:" + k.id())), "A cull in the Limiar asks for a Limiar creature: " + mob);
    }
    var wants = java.util.List.of(Denizens.wants("limiar", Denizens.FACTIONS[WorldBrain.faction("ashen")]));
    test.assertTrue(wants.contains("spirit_pearl") && !wants.contains("vampire_fang") && !wants.contains("blood_vial"), "The wolves of the Limiar ask for the Limiar's goods: " + wants);
    // wolf sites and wolf-only reagents
    for (String site : new String[] {"pack_camp", "wolf_den", "moon_shrine"})
      test.assertTrue(WorldBrain.SITES.containsKey(site) && limiar.registryAccess().lookupOrThrow(Registries.STRUCTURE).get(net.minecraft.resources.ResourceKey.create(Registries.STRUCTURE, id(site))).isPresent(), "Wolf site is a marker and a structure: " + site);
    test.assertTrue(Bloodline.REAGENT[5].equals("noctis:spirit_pearl") && Bloodline.REAGENT[6].equals("noctis:spirit_quartz") && Bloodline.REAGENT[7].equals("noctis:silverbloom"), "The three Limiar packs craft from the Limiar");
    for (String r : new String[] {"initiate_moonhowl_helmet", "initiate_bloodmaw_chestplate", "initiate_thornhide_boots", "moonhowl_lantern"})
      test.assertTrue(test.getLevel().getServer().getRecipeManager().byKey(net.minecraft.resources.ResourceKey.create(Registries.RECIPE, id(r))).isPresent(), "Recipe present: " + r);
  }

  static void run(GameTestHelper test) {
    var server = test.getLevel().getServer();
    var limiar = server.getLevel(Noctis.REALM);
    test.assertTrue(limiar != null, "The Limiar is registered");
    forestsAndHooks(test, limiar);
    var chunks = limiar.getChunkSource();
    var generator = chunks.getGenerator();
    var source = generator.getBiomeSource();
    var sampler = chunks.randomState().sampler();

    // The real noise over 6000 x 6000 blocks, just under the real surface (the cave biome owns the depth parameter below it).
    Map<String, Integer> seen = new HashMap<>();
    int total = 0;
    for (int x = -3000; x <= 3000; x += 64)
      for (int z = -3000; z <= 3000; z += 64) {
        int top = generator.getBaseHeight(x, z, net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE_WG, limiar, chunks.randomState());
        var key = source.getNoiseBiome(x >> 2, (top - 2) >> 2, z >> 2, sampler).unwrapKey().orElseThrow().identifier().getPath();
        seen.merge(key, 1, Integer::sum);
        total++;
      }
    StringBuilder log = new StringBuilder("Limiar biome shares over 6000 x 6000 blocks:");
    for (String b : SURFACE) log.append(String.format(" %s %.1f%%", b, 100.0 * seen.getOrDefault(b, 0) / total));
    com.mojang.logging.LogUtils.getLogger().info(log.toString());
    for (String b : SURFACE) test.assertTrue(seen.getOrDefault(b, 0) * 1000 / total >= 10, "Limiar biome rare or missing: " + b + " " + seen);
    int max = seen.values().stream().max(Integer::compare).orElse(0);
    test.assertTrue(max * 100 / total <= 30, "One Limiar biome covers more than 30% of the surface: " + seen);
    for (String key : seen.keySet())
      test.assertTrue(java.util.Arrays.asList(SURFACE).contains(key) || CAVES.contains(key), "A biome that is not a Limiar biome reaches the surface: " + key);

    Set<String> deep = new HashSet<>();
    for (int x = -3000; x <= 3000; x += 96)
      for (int z = -3000; z <= 3000; z += 96)
        deep.add(source.getNoiseBiome(x >> 2, -40 >> 2, z >> 2, sampler).unwrapKey().orElseThrow().identifier().getPath());
    test.assertTrue(CAVES.containsAll(deep) && deep.size() >= 5, "Underground is the six cave biomes and nothing else, at least five of them over 6000 x 6000: " + deep);

    // Every biome of the dimension is a Limiar biome, holds no vanilla spawn entry and has several spirits of its own.
    var tag = TagKey.create(Registries.BIOME, id("is_limiar"));
    var ownKinds = new HashSet<String>();
    for (var k : Fiends.KINDS) if (k.limiar()) ownKinds.add(k.id());
    test.assertTrue(ownKinds.size() >= 5, "Limiar creatures: " + ownKinds);
    int checked = 0;
    for (var holder : source.possibleBiomes()) {
      var name = holder.unwrapKey().orElseThrow().identifier();
      test.assertTrue(name.getNamespace().equals("noctis") && holder.is(tag), "Not a Limiar biome in the Limiar: " + name);
      checked++;
      var kinds = new HashSet<String>();
      for (MobCategory category : MobCategory.values())
        for (var entry : holder.value().getMobSettings().getMobs(category).unwrap()) {
          var type = BuiltInRegistries.ENTITY_TYPE.getKey(entry.value().type());
          test.assertTrue(type.getNamespace().equals("noctis"), "Vanilla mob in Limiar biome " + name + ": " + type);
          test.assertTrue(ownKinds.contains(type.getPath()) || REUSED.contains(type.getPath()), "Gehena or Overworld fiend in Limiar biome " + name + ": " + type);
          kinds.add(type.getPath());
        }
      test.assertTrue(kinds.size() >= 3, "Limiar biome with fewer than 3 kinds of spirit: " + name + " " + kinds);
    }
    test.assertTrue(checked == 18, "Limiar biomes: " + checked);
    for (String own : ownKinds) {
      var egg = BuiltInRegistries.ITEM.getValue(id(own + "_spawn_egg"));
      test.assertTrue(egg != Items.AIR, "Spawn egg missing for " + own);
    }

    // The blocks exist: soil is dirt for the saplings, gloamstone hosts the vanilla ores and is carved like stone.
    for (String b : new String[] {"twilight_sod", "silver_turf", "heather_turf", "silverwood_duff", "gloam_peat", "gloam_loam", "pale_gravel", "mirror_sand", "gloamstone", "cobbled_gloamstone", "polished_gloamstone", "gloamstone_bricks",
        "chiseled_gloamstone", "ghostwood_log", "stripped_ghostwood_log", "ghostwood_planks", "ghostwood_leaves", "ghostwood_sapling", "silverbloom", "wisp_reed", "spirit_lantern",
        "glow_caps", "mist_moss", "mirror_glass", "mirror_glass_pane", "mirror_monolith", "spirit_lamp", "spirit_quartz_ore", "mirror_silver_ore", "elderwood_log", "moon_fern", "moon_vine"})
      test.assertTrue(Flora.block(b) != net.minecraft.world.level.block.Blocks.AIR && BuiltInRegistries.ITEM.getValue(id(b)) != Items.AIR, "Limiar block or item missing: " + b);
    for (String i : new String[] {"spirit_quartz", "mirror_silver", "spirit_pearl"})
      test.assertTrue(BuiltInRegistries.ITEM.getValue(id(i)) != Items.AIR, "Limiar material missing: " + i);
    for (String turf : new String[] {"twilight_sod", "silver_turf", "heather_turf", "silverwood_duff", "gloam_peat"})
      test.assertTrue(Flora.block(turf).defaultBlockState().is(net.minecraft.tags.BlockTags.DIRT) && Flora.block(turf).defaultBlockState().is(Fiends.LIMIAR_GROUND), turf + " is dirt and Limiar ground");
    test.assertTrue(Flora.block("gloamstone").defaultBlockState().is(net.minecraft.tags.BlockTags.STONE_ORE_REPLACEABLES), "Gloamstone hosts ores");
    test.assertTrue(Flora.block("ghostwood_planks").defaultBlockState().is(net.minecraft.tags.BlockTags.PLANKS), "Ghostwood planks are planks");
    test.assertTrue(Flora.block("ghostwood_leaves").defaultBlockState().is(net.minecraft.tags.BlockTags.LEAVES), "Ghostwood leaves are leaves");
    test.assertTrue(test.getLevel().registryAccess().lookupOrThrow(Registries.CONFIGURED_FEATURE).get(Limiar.TREE).isPresent(), "The tree a ghostwood sapling grows exists");

    // Recipes, at registry level: the stone and the wood craft like their vanilla twins.
    var recipes = server.getRecipeManager();
    var level = test.getLevel();
    craft(test, recipes, level, "cobbled_gloamstone_stairs", 4, "cobbled_gloamstone", "#  ", "## ", "###");
    craft(test, recipes, level, "cobbled_gloamstone_slab", 6, "cobbled_gloamstone", "###");
    craft(test, recipes, level, "cobbled_gloamstone_wall", 6, "cobbled_gloamstone", "###", "###");
    craft(test, recipes, level, "gloamstone_bricks_stairs", 4, "gloamstone_bricks", "#  ", "## ", "###");
    craft(test, recipes, level, "polished_gloamstone", 4, "gloamstone", "##", "##");
    craft(test, recipes, level, "gloamstone_bricks", 4, "polished_gloamstone", "##", "##");
    craft(test, recipes, level, "ghostwood_stairs", 4, "ghostwood_planks", "#  ", "## ", "###");
    craft(test, recipes, level, "ghostwood_slab", 6, "ghostwood_planks", "###");
    craft(test, recipes, level, "ghostwood_door", 3, "ghostwood_planks", "##", "##", "##");
    craft(test, recipes, level, "ghostwood_trapdoor", 2, "ghostwood_planks", "###", "###");
    craft(test, recipes, level, "mirror_glass_pane", 16, "mirror_glass", "###", "###");
    var planks = recipes.getRecipeFor(RecipeType.CRAFTING, CraftingInput.of(1, 1, List.of(new ItemStack(BuiltInRegistries.ITEM.getValue(id("ghostwood_log"))))), level);
    var elder = recipes.getRecipeFor(RecipeType.CRAFTING, CraftingInput.of(1, 1, List.of(new ItemStack(BuiltInRegistries.ITEM.getValue(id("elderwood_log"))))), level);
    test.assertTrue(elder.isPresent(), "An elderwood log makes planks");
    test.assertTrue(planks.isPresent() && planks.get().value().assemble(CraftingInput.of(1, 1, List.of(new ItemStack(BuiltInRegistries.ITEM.getValue(id("ghostwood_log")))))).getCount() == 4
        && planks.get().value().assemble(CraftingInput.of(1, 1, List.of(new ItemStack(BuiltInRegistries.ITEM.getValue(id("ghostwood_log")))))).is(BuiltInRegistries.ITEM.getValue(id("ghostwood_planks"))), "A ghostwood log makes four planks");
    var glass = recipes.getRecipeFor(RecipeType.CRAFTING, CraftingInput.of(3, 2, List.of(new ItemStack(Items.GLASS), new ItemStack(Items.GLASS), new ItemStack(Items.GLASS),
        new ItemStack(Items.GLASS), new ItemStack(BuiltInRegistries.ITEM.getValue(id("mirror_silver"))), ItemStack.EMPTY)), level);
    test.assertTrue(glass.isPresent(), "Glass and mirror silver make mirror glass");
    var smelt = recipes.getRecipeFor(RecipeType.SMELTING, new SingleRecipeInput(new ItemStack(BuiltInRegistries.ITEM.getValue(id("cobbled_gloamstone")))), level);
    test.assertTrue(smelt.isPresent() && smelt.get().value().assemble(new SingleRecipeInput(new ItemStack(BuiltInRegistries.ITEM.getValue(id("cobbled_gloamstone"))))).is(BuiltInRegistries.ITEM.getValue(id("gloamstone"))),
        "Cobbled gloamstone smelts to gloamstone");
    var cut = recipes.getRecipeFor(RecipeType.STONECUTTING, new SingleRecipeInput(new ItemStack(BuiltInRegistries.ITEM.getValue(id("gloamstone")))), level);
    test.assertTrue(cut.isPresent(), "Gloamstone is cut at the stonecutter");

    // Structures: the Limiar holds only its own sets (tools/limiar_structs_census.py shows the same from the JSON).
    var sets = test.getLevel().registryAccess().lookupOrThrow(Registries.STRUCTURE_SET);
    for (String s : new String[] {"limiar_dais", "limiar_sanctuaries", "limiar_sites"})
      test.assertTrue(sets.containsKey(net.minecraft.resources.ResourceKey.create(Registries.STRUCTURE_SET, id(s))), "Structure set missing: " + s);
    var structures = test.getLevel().registryAccess().lookupOrThrow(Registries.STRUCTURE);
    var limiarSites = Set.of("ferry_landing", "mirror_shrine", "wraith_ruin", "sovereign_dais", "vigil_chapel", "moon_circle", "pack_camp", "moon_shrine", "wolf_den", "moonhowl_circle", "thornhide_grove", "ashen_warren", "ashen_warcamp");
    for (var entry : structures.entrySet()) {
      var key = entry.getKey().identifier();
      if (!key.getNamespace().equals("noctis")) continue;
      for (var biome : source.possibleBiomes()) {
        if (entry.getValue().biomes().contains(biome))
          test.assertTrue(limiarSites.contains(key.getPath()), "A structure that is not a Limiar site can start in " + biome.unwrapKey().orElseThrow().identifier() + ": " + key);
      }
    }
  }

  /** A shaped recipe laid out in a grid of the given rows must give `count` of the result. */
  private static void craft(GameTestHelper test, net.minecraft.world.item.crafting.RecipeManager recipes, net.minecraft.server.level.ServerLevel level, String result, int count, String ingredient, String... rows) {
    int w = rows[0].length(), h = rows.length;
    var item = new ItemStack(BuiltInRegistries.ITEM.getValue(id(ingredient)));
    var cells = new java.util.ArrayList<ItemStack>();
    for (String row : rows) for (char c : row.toCharArray()) cells.add(c == '#' ? item.copy() : ItemStack.EMPTY);
    var input = CraftingInput.of(w, h, cells);
    var found = recipes.getRecipeFor(RecipeType.CRAFTING, input, level);
    test.assertTrue(found.isPresent(), "No recipe for " + result);
    var out = found.get().value().assemble(input);
    test.assertTrue(out.is(BuiltInRegistries.ITEM.getValue(id(result))) && out.getCount() == count, "Recipe " + result + " gives " + out);
  }
}
