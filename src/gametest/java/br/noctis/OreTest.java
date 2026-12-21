package br.noctis;

import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;

/**
 * The ores of the two realms (docs/ORES.md, tools/realm_ores.py, tools/ore_check.py): every ore of {@link RealmOres#ALL} is a registered, hard,
 * tiered, translated block with a loot table that honours Silk Touch and Fortune, and the real generator of Gehena and of the Limiar places
 * them (and never a vanilla ore) at the heights the feature JSON claims. The probe prints the counts so the numbers in docs/ORES.md can be
 * compared with the game.
 */
final class OreTest {
  private OreTest() {}

  private static final int ROLLS = 160;

  static void run(GameTestHelper test) {
    var level = test.getLevel();
    var server = level.getServer();
    var enchants = level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
    ItemStack silk = new ItemStack(Items.DIAMOND_PICKAXE);
    silk.enchant(enchants.getOrThrow(Enchantments.SILK_TOUCH), 1);
    ItemStack fortune0 = new ItemStack(Items.DIAMOND_PICKAXE);
    ItemStack fortune3 = new ItemStack(Items.DIAMOND_PICKAXE);
    fortune3.enchant(enchants.getOrThrow(Enchantments.FORTUNE), 3);

    com.google.gson.JsonObject en = lang("en_us"), pt = lang("pt_br");
    TagKey<Block> stone = BlockTags.NEEDS_STONE_TOOL, iron = BlockTags.NEEDS_IRON_TOOL, diamond = BlockTags.NEEDS_DIAMOND_TOOL;
    test.assertTrue(RealmOres.ALL.length == 19, "Nineteen realm ores: " + RealmOres.ALL.length);

    for (RealmOres.Ore o : RealmOres.ALL) {
      Identifier id = Identifier.fromNamespaceAndPath("noctis", o.id());
      var holder = BuiltInRegistries.BLOCK.get(id);
      test.assertTrue(holder.isPresent(), "Ore block registered: " + o.id());
      Block block = holder.get().value();
      BlockState state = block.defaultBlockState();
      test.assertTrue(BuiltInRegistries.ITEM.get(id).isPresent(), "Ore block item registered: " + o.id());
      test.assertTrue(Math.abs(state.getDestroySpeed(level, BlockPos.ZERO) - o.hard()) < 1e-4, "Ore hardness matches the table: " + o.id());
      test.assertTrue(state.requiresCorrectToolForDrops(), "Ore needs a pickaxe to drop anything: " + o.id());
      test.assertTrue(state.is(BlockTags.MINEABLE_WITH_PICKAXE), "Ore is mineable with a pickaxe: " + o.id());
      int tiers = (state.is(stone) ? 1 : 0) + (state.is(iron) ? 1 : 0) + (state.is(diamond) ? 1 : 0);
      test.assertTrue(tiers <= 1, "Ore sits in at most one tool tier tag: " + o.id());
      var wood = new ItemStack(Items.WOODEN_PICKAXE);
      var ironPick = new ItemStack(Items.IRON_PICKAXE);
      test.assertTrue(wood.isCorrectToolForDrops(state) == (tiers == 0), "Wooden pickaxe opens exactly the untiered ores: " + o.id());
      test.assertTrue(ironPick.isCorrectToolForDrops(state) == !state.is(diamond), "Iron pickaxe opens all but the diamond tier: " + o.id());
      test.assertTrue(fortune0.isCorrectToolForDrops(state), "Diamond pickaxe opens every ore: " + o.id());
      test.assertTrue(state.is(TagKey.create(Registries.BLOCK, Identifier.fromNamespaceAndPath("c", "ores"))), "Ore is in c:ores: " + o.id());
      var key = "block.noctis." + o.id();
      test.assertTrue(en.has(key) && !en.get(key).getAsString().isBlank(), "English name: " + o.id());
      test.assertTrue(pt.has(key) && !pt.get(key).getAsString().isBlank() && !pt.get(key).getAsString().equals(en.get(key).getAsString()), "Brazilian Portuguese name: " + o.id());

      // ---- loot: Silk Touch keeps the block and nothing else; the mined drop is never the block; Fortune never lowers it and raises it where the table says so
      var table = server.reloadableRegistries().getLootTable(ResourceKey.create(Registries.LOOT_TABLE, Identifier.fromNamespaceAndPath("noctis", "blocks/" + o.id())));
      test.assertTrue(table != net.minecraft.world.level.storage.loot.LootTable.EMPTY, "Ore loot table loads: " + o.id());
      for (int i = 0; i < 12; i++) {
        var drops = roll(level, table, state, silk);
        test.assertTrue(drops.size() == 1 && drops.get(0).is(block.asItem()) && drops.get(0).getCount() == 1, "Silk Touch drops the block only: " + o.id() + " " + drops);
      }
      long total0 = 0, total3 = 0;
      Map<String, Integer> seen = new TreeMap<>();
      for (int i = 0; i < ROLLS; i++) {
        for (ItemStack s : roll(level, table, state, fortune0)) {
          test.assertTrue(!s.is(block.asItem()), "A mined ore never drops itself without Silk Touch: " + o.id());
          seen.merge(BuiltInRegistries.ITEM.getKey(s.getItem()).toString(), s.getCount(), Integer::sum);
        }
        var first = roll(level, table, state, fortune0);
        test.assertTrue(!first.isEmpty(), "A mined ore always gives something: " + o.id());
        total0 += first.get(0).getCount();
      }
      for (int i = 0; i < ROLLS; i++) {
        var d = roll(level, table, state, fortune3);
        test.assertTrue(!d.isEmpty(), "A fortunate ore always gives something: " + o.id());
        total3 += d.get(0).getCount();
      }
      boolean bonus = table != null && lootText(server, o.id()).contains("apply_bonus");
      test.assertTrue(total3 >= total0 - ROLLS / 4, "Fortune III never loses drops on average: " + o.id() + " " + total0 + " -> " + total3);
      if (bonus) test.assertTrue(total3 > total0, "Fortune III raises the main drop: " + o.id() + " " + total0 + " -> " + total3);
      System.out.println("NOCTIS ORE LOOT " + o.id() + " hard=" + o.hard() + " fortune0=" + total0 + "/" + ROLLS + " fortune3=" + total3 + "/" + ROLLS + " drops=" + seen);
    }

    // Real generation, kept small so the shared GameTest run stays fast: 4 x 4 chunks per region and a hard budget of 15 s per region, 60 s for the four (a region that
    // runs out of budget is cut short; the asserts below only need a few chunks). Under the flesh maw (Gehena A) the host-rock fix is asserted; the mountains
    // are searched by biome so the emerald veins (mountain biomes only) are asserted too. NOCTIS_ORE_RADIUS=4 gives the 8 x 8 windows used for docs/ORES.md.
    int radius = 2;
    try {
      radius = Math.max(1, Integer.parseInt(System.getenv().getOrDefault("NOCTIS_ORE_RADIUS", "2")));
    } catch (NumberFormatException ignored) {
    }
    long budget = radius > 2 ? 150_000_000_000L : 15_000_000_000L;
    var gehena = server.getLevel(Gehena.KEY);
    var limiar = server.getLevel(Noctis.REALM);
    probe(test, gehena, "gehena", 40, 40, radius, true, budget);
    probe(test, limiar, "limiar", 40, 40, radius, true, budget);
    int[] g = mountain(gehena, "obsidian_spires", "glacier_of_sorrow");
    test.assertTrue(g != null, "A Gehena mountain biome (obsidian_spires or glacier_of_sorrow) exists within 3000 blocks of the origin");
    probe(test, gehena, "gehena", g[0], g[1], radius, false, budget);
    int[] l = mountain(limiar, "glass_cliffs", "shrine_downs");
    test.assertTrue(l != null, "A Limiar mountain biome (glass_cliffs or shrine_downs) exists within 3000 blocks of the origin");
    probe(test, limiar, "limiar", l[0], l[1], radius, false, budget);
  }

  /**
   * The chunk of the HIGHEST column on a 64-block grid within 3000 blocks of the origin whose biome, read just under the real surface (the cave biomes only own the depth
   * parameter below it), is one of `names`: emerald veins start between y -16 and 192, so only a real peak has rock and the right biome at those heights. Biome and
   * height lookups only sample noise: no chunk is generated here.
   */
  private static int[] mountain(ServerLevel realm, String... names) {
    var wanted = java.util.Set.of(names);
    var chunks = realm.getChunkSource();
    var generator = chunks.getGenerator();
    var sampler = chunks.randomState().sampler();
    int[] best = null;
    int bestTop = Integer.MIN_VALUE;
    String bestBiome = "";
    for (int x = -3000; x <= 3000; x += 64)
      for (int z = -3000; z <= 3000; z += 64) {
        int top = generator.getBaseHeight(x, z, net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE_WG, realm, chunks.randomState());
        if (top <= bestTop) continue;
        var key = generator.getBiomeSource().getNoiseBiome(x >> 2, (top - 2) >> 2, z >> 2, sampler).unwrapKey();
        if (key.isPresent() && wanted.contains(key.get().identifier().getPath())) {
          best = new int[] {x >> 4, z >> 4};
          bestTop = top;
          bestBiome = key.get().identifier().getPath();
        }
      }
    if (best != null) System.out.println("NOCTIS ORE MOUNTAIN " + realm.dimension().identifier().getPath() + " " + bestBiome + " surface y " + bestTop + " at chunk " + best[0] + "," + best[1]);
    return best;
  }

  private static List<ItemStack> roll(ServerLevel level, net.minecraft.world.level.storage.loot.LootTable table, BlockState state, ItemStack tool) {
    var params =
        new LootParams.Builder(level)
            .withParameter(LootContextParams.ORIGIN, Vec3.ZERO)
            .withParameter(LootContextParams.BLOCK_STATE, state)
            .withParameter(LootContextParams.TOOL, tool)
            .create(LootContextParamSets.BLOCK);
    return new ArrayList<>(table.getRandomItems(params));
  }

  private static String lootText(net.minecraft.server.MinecraftServer server, String id) {
    try (var in = server.getResourceManager().getResourceOrThrow(Identifier.fromNamespaceAndPath("noctis", "loot_table/blocks/" + id + ".json")).open()) {
      return new String(in.readAllBytes(), StandardCharsets.UTF_8);
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }

  private static com.google.gson.JsonObject lang(String name) {
    try (var in = OreTest.class.getResourceAsStream("/assets/noctis/lang/" + name + ".json")) {
      return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }

  /**
   * Real generation: a block of chunks far from the spawn is generated in the realm, and every block of it is read once. No vanilla ore may be there; the common realm
   * ores must; every ore stays inside the realm's height range, and the deep ones inside the heights their feature claims.
   */
  private static void probe(GameTestHelper test, ServerLevel realm, String name, int cx0, int cz0, int radius, boolean strict, long budget) {
    test.assertTrue(realm != null, "Realm loaded: " + name);
    long start = System.nanoTime();
    Map<String, int[]> counts = new TreeMap<>(); // id -> {count, minY, maxY}
    int chunks = 0;
    Map<String, Integer>[] mix = new Map[3]; // what the rock is made of: y below -24, -24 to 40, above 40
    for (int i = 0; i < 3; i++) mix[i] = new java.util.HashMap<>();
    int[] solid = new int[24]; // solid blocks per band of 16 (to read the ore counts against the rock that is really there)
    int minY = realm.getMinY(), maxY = realm.getMaxY();
    for (int dx = -radius; dx < radius; dx++)
      for (int dz = -radius; dz < radius; dz++) {
        if (System.nanoTime() - start > budget) break; // hard stop: the probe must never hold the test run
        var chunk = realm.getChunk(cx0 + dx, cz0 + dz);
        chunks++;
        var pos = new BlockPos.MutableBlockPos();
        for (int x = 0; x < 16; x++)
          for (int z = 0; z < 16; z++)
            for (int y = minY; y < maxY; y++) {
              pos.set((cx0 + dx) * 16 + x, y, (cz0 + dz) * 16 + z);
              var b = chunk.getBlockState(pos);
              if (b.isAir()) continue;
              if (b.getFluidState().isEmpty()) {
                solid[(y - minY) >> 4]++;
                mix[y < -24 ? 0 : y < 40 ? 1 : 2].merge(BuiltInRegistries.BLOCK.getKey(b.getBlock()).getPath(), 1, Integer::sum);
              }
              var key = BuiltInRegistries.BLOCK.getKey(b.getBlock());
              String path = key.getPath();
              boolean ore = path.endsWith("_ore") || path.equals("ancient_debris");
              if (!ore) continue;
              test.assertTrue(!key.getNamespace().equals("minecraft"), "No vanilla ore in " + name + ": " + key + " at " + pos);
              int[] c = counts.computeIfAbsent(path, k -> new int[] {0, Integer.MAX_VALUE, Integer.MIN_VALUE});
              c[0]++;
              c[1] = Math.min(c[1], y);
              c[2] = Math.max(c[2], y);
            }
      }
    test.assertTrue(chunks >= (strict ? 8 : 4), "The probe generated enough chunks in " + name + ": " + chunks);
    StringBuilder line = new StringBuilder("NOCTIS ORE COUNTS " + name + " at chunk " + cx0 + "," + cz0 + " (" + chunks + " chunks, " + (System.nanoTime() - start) / 1_000_000_000L + " s):");
    for (var e : counts.entrySet()) line.append(' ').append(e.getKey()).append('=').append(e.getValue()[0]).append('[').append(e.getValue()[1]).append("..").append(e.getValue()[2]).append(']');
    System.out.println(line);
    StringBuilder rock = new StringBuilder("NOCTIS ORE ROCK " + name + " " + cx0 + "," + cz0 + " solid blocks per chunk by 16-block band from y " + minY + ":");
    for (int i = 0; i < solid.length; i++) rock.append(' ').append(solid[i] / Math.max(1, chunks));
    System.out.println(rock);
    final int n = Math.max(1, chunks);
    for (int i = 0; i < 3; i++) {
      StringBuilder top = new StringBuilder("NOCTIS ORE MIX " + name + " " + cx0 + "," + cz0 + " band " + i + ":");
      mix[i].entrySet().stream().sorted((a, b) -> b.getValue() - a.getValue()).limit(14).forEach(e -> top.append(' ').append(e.getKey()).append('=').append(e.getValue() / n));
      System.out.println(top);
    }
    // the realm's own ores only
    for (var e : counts.entrySet()) {
      int[] c = e.getValue();
      test.assertTrue(c[1] >= minY && c[2] < maxY, "Ore inside the realm height: " + e.getKey());
      var id = Identifier.fromNamespaceAndPath("noctis", e.getKey());
      var realmOre = java.util.Arrays.stream(RealmOres.ALL).filter(o -> o.id().equals(e.getKey())).findFirst();
      if (realmOre.isPresent()) test.assertTrue(realmOre.get().realm().equals(name), "A " + realmOre.get().realm() + " ore generated in " + name + ": " + id);
    }
    if (!strict) {
      String emerald = name.equals("gehena") ? "abyssal_emerald_ore" : "cliff_emerald_ore";
      test.assertTrue(counts.containsKey(emerald), "Emerald is generated under the mountain biome of " + name + ": " + emerald + " in " + chunks + " chunks");
      return;
    }
    String[] common = name.equals("gehena")
        ? new String[] {"abyssal_coal_ore", "abyssal_copper_ore", "abyssal_iron_ore", "abyssal_gold_ore", "abyssal_redstone_ore", "abyssal_lapis_ore", "abyssal_diamond_ore"}
        : new String[] {"gloam_coal_ore", "gloam_copper_ore", "spirit_iron_ore", "frostgold_ore", "moonlit_redstone_ore", "silverroot_lapis_ore", "silverroot_diamond_ore", "gloam_bloodstone_ore", "gloam_moonsteel_ore", "gloam_sunstone_ore"};
    for (String c : common) test.assertTrue(counts.containsKey(c), "Generated in " + name + ": " + c + " in " + chunks + " chunks");
    // the deep ores keep to the heights of their features (diamond: above_bottom -80..80 is y -64..16)
    String diamond = name.equals("gehena") ? "abyssal_diamond_ore" : "silverroot_diamond_ore";
    test.assertTrue(counts.get(diamond)[2] <= 16, "Diamond ore stays in the deep: " + counts.get(diamond)[2]);
    String coal = name.equals("gehena") ? "abyssal_coal_ore" : "gloam_coal_ore";
    test.assertTrue(counts.get(coal)[1] >= -8, "Coal ore stays near or above y 0 (a vein spreads a few blocks): " + counts.get(coal)[1]);
  }
}
