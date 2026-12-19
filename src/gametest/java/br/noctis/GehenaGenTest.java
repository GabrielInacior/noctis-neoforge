package br.noctis;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.MobCategory;

/**
 * Gehena generation (docs/GEHENA.md): the climate really reaches every surface biome, no Overworld mob is in a spawn list,
 * the ground blocks that replace vanilla terrain exist, and no two structure sets of the dimension can sit next to each other.
 * tools/gehena_census.py makes the same checks from the JSON, without a game.
 */
final class GehenaGenTest {
  private GehenaGenTest() {}

  static final String[] SURFACE = {
    "thornlands", "weeping_grove", "sanguine_sea", "charnel_fields", "ivory_wastes", "mirror_lakes", "ember_fen", "obsidian_spires",
    "glacier_of_sorrow", "salt_of_ashes", "penitent_dunes"
  };

  static void run(GameTestHelper test) {
    var server = test.getLevel().getServer();
    var gehena = server.getLevel(Gehena.KEY);
    test.assertTrue(gehena != null, "Gehena registered");
    var chunks = gehena.getChunkSource();
    var source = chunks.getGenerator().getBiomeSource();
    var sampler = chunks.randomState().sampler();

    // The real noise, sampled on a grid over 6000 x 6000 blocks just under the real surface (the cave biomes only own the
    // depth parameter below it, so a fixed height would land inside the rock of every mountain): every surface biome must show up.
    Map<String, Integer> seen = new HashMap<>();
    int total = 0;
    var generator = chunks.getGenerator();
    @SuppressWarnings("unchecked")
    java.util.List<Long>[] climate = new java.util.List[6];
    for (int i = 0; i < 6; i++) climate[i] = new java.util.ArrayList<>();
    for (int x = -3000; x <= 3000; x += 64)
      for (int z = -3000; z <= 3000; z += 64) {
        int top = generator.getBaseHeight(x, z, net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE_WG, gehena, chunks.randomState());
        var point = sampler.sample(x >> 2, (top - 2) >> 2, z >> 2);
        climate[0].add(point.temperature());
        climate[1].add(point.humidity());
        climate[2].add(point.continentalness());
        climate[3].add(point.erosion());
        climate[4].add(point.depth());
        climate[5].add(point.weirdness());
        var key = source.getNoiseBiome(x >> 2, (top - 2) >> 2, z >> 2, sampler).unwrapKey().orElseThrow().identifier().getPath();
        seen.merge(key, 1, Integer::sum);
        total++;
      }
    StringBuilder q = new StringBuilder("Gehena climate at the surface, quantiles 5/20/40/60/80/95%:");
    String[] names = {"temperature", "humidity", "continentalness", "erosion", "depth", "weirdness"};
    for (int i = 0; i < 6; i++) {
      java.util.Collections.sort(climate[i]);
      q.append(" ").append(names[i]).append(" [");
      for (double f : new double[] {.05, .2, .4, .6, .8, .95})
        q.append(String.format("%.2f ", climate[i].get((int) (f * (climate[i].size() - 1))) / 10000.0));
      q.append("]");
    }
    com.mojang.logging.LogUtils.getLogger().info(q.toString());
    StringBuilder log = new StringBuilder("Gehena biome shares over 6000 x 6000 blocks:");
    for (String b : SURFACE) log.append(String.format(" %s %.1f%%", b, 100.0 * seen.getOrDefault(b, 0) / total));
    com.mojang.logging.LogUtils.getLogger().info(log.toString());
    for (String b : SURFACE) test.assertTrue(seen.getOrDefault(b, 0) * 1000 / total >= 10, "Gehena biome rare or missing: " + b + " " + seen);
    int max = seen.values().stream().max(Integer::compare).orElse(0);
    test.assertTrue(max * 100 / total <= 30, "One Gehena biome covers more than 30% of the surface: " + seen);

    // Deep underground the cave biomes take over.
    Set<String> caves = new HashSet<>();
    for (int x = -3000; x <= 3000; x += 96)
      for (int z = -3000; z <= 3000; z += 96)
        caves.add(source.getNoiseBiome(x >> 2, -40 >> 2, z >> 2, sampler).unwrapKey().orElseThrow().identifier().getPath());
    for (String c : new String[] {"vein_caverns", "flesh_maw", "hollow_deeps", "frozen_catacombs"})
      test.assertTrue(caves.contains(c), "Gehena cave biome missing underground: " + c + " " + caves);

    // No vanilla creature in a Gehena spawn list, and every biome has several kinds of its own.
    var biomes = test.getLevel().registryAccess().lookupOrThrow(Registries.BIOME);
    int checked = 0;
    for (var holder : source.possibleBiomes()) {
      var name = holder.unwrapKey().orElseThrow().identifier();
      if (!name.getNamespace().equals("noctis")) continue;
      checked++;
      var spawns = holder.value().getMobSettings();
      int own = 0;
      for (MobCategory category : MobCategory.values())
        for (var entry : spawns.getMobs(category).unwrap()) {
          var type = net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(entry.value().type());
          test.assertTrue(type.getNamespace().equals("noctis"), "Vanilla mob in Gehena biome " + name + ": " + type);
          own++;
        }
      test.assertTrue(own >= 3, "Gehena biome with fewer than 3 mob kinds: " + name);
    }
    test.assertTrue(checked >= 15, "Gehena biomes checked: " + checked);

    // The ground blocks that replace vanilla terrain (Purity) must all exist.
    for (var kit : Purity.KITS.entrySet())
      for (String id : new String[] {kit.getValue().sod(), kit.getValue().loam(), kit.getValue().sand(), kit.getValue().gravel(), kit.getValue().mud(), kit.getValue().stone()})
        test.assertTrue(Flora.block(id) != net.minecraft.world.level.block.Blocks.AIR, "Purity kit block missing: " + id);
    for (var vanilla : Purity.ROLES.keySet()) {
      var to = Purity.target(vanilla, "thornlands");
      test.assertTrue(to != null && to != net.minecraft.world.level.block.Blocks.AIR, "Purity target missing for " + vanilla);
    }
    var swapped = Purity.swap(net.minecraft.world.level.block.Blocks.BASALT.defaultBlockState()
        .setValue(net.minecraft.world.level.block.RotatedPillarBlock.AXIS, net.minecraft.core.Direction.Axis.X), Purity.target(net.minecraft.world.level.block.Blocks.BASALT, "thornlands"));
    test.assertTrue(swapped.getBlock() != net.minecraft.world.level.block.Blocks.BASALT, "Purity swap");

    // Structure sets: a strict ranking, every exclusion within the vanilla limit and naming a real set. The Gehena sets keep 12 to 16 chunks clear
    // of each other; the Overworld sets keep 5 to 14 (their footprint radii, tools/spacing.py) clear of each other and of the vanilla sets.
    var sets = test.getLevel().registryAccess().lookupOrThrow(Registries.STRUCTURE_SET);
    int ranked = 0;
    for (var entry : sets.entrySet()) {
      if (!(entry.getValue().placement() instanceof Spread s) || s.exclusions.isEmpty()) continue;
      boolean inGehena = s.exclusions.stream().anyMatch(z -> z.otherSet().unwrapKey().orElseThrow().identifier().getPath().equals("gehena_cities"));
      if (inGehena) ranked++;
      for (var zone : s.exclusions) {
        var other = zone.otherSet().unwrapKey().orElseThrow();
        boolean gehenaZone = inGehena && other.identifier().getNamespace().equals("noctis") && Set.of("gehena_cities", "giants_gehena", "ashen_warren", "penitent_monastery",
            "seraph_gate", "sunken_cathedral", "dynasties").contains(other.identifier().getPath());
        test.assertTrue(gehenaZone ? zone.chunkCount() >= 12 && zone.chunkCount() <= 16 : zone.chunkCount() >= 5 && zone.chunkCount() <= 16, "Exclusion radius " + entry.getKey());
        test.assertTrue(sets.containsKey(other), "Exclusion names a set that does not exist");
        if (sets.getValue(other).placement() instanceof Spread o)
          test.assertTrue(o.exclusions.stream().noneMatch(z -> z.otherSet().unwrapKey().orElseThrow().equals(entry.getKey())), "Exclusion cycle at " + entry.getKey());
      }
    }
    test.assertTrue(ranked >= 7, "Gehena structure sets with exclusions: " + ranked);
  }
}
