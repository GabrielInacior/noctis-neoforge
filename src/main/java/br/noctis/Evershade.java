package br.noctis;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.*;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.*;

final class Evershade extends Feature<NoneFeatureConfiguration> {
  static final DeferredRegister<Feature<?>> GEN =
      DeferredRegister.create(Registries.FEATURE, "noctis");
  static final Map<String, DeferredBlock<Block>> materials = new HashMap<>();

  static void init(IEventBus bus) {
    for (String key :
        new String[] {
          "sable_log",
          "garnet_leaves",
          "wine_leaves",
          "pale_leaves",
          "dusk_sod",
          "mourning_grass",
          "heart_bloom",
          "night_road",
          "vesper_lamp",
          "ghost_bloom"
        }) {
      boolean plant = key.endsWith("grass") || key.endsWith("bloom"),
          leaves = key.endsWith("leaves");
      var block =
          Foundry.BLOCKS.registerSimpleBlock(
              key,
              p -> {
                if (leaves) p.noOcclusion().strength(.25f).sound(SoundType.GRASS);
                else if (plant) p.noOcclusion().noCollision().instabreak().sound(SoundType.GRASS);
                else if (key.endsWith("sod")) p.strength(.6f).sound(SoundType.GRASS);
                else p.strength(1.8f).sound(key.endsWith("log") ? SoundType.WOOD : SoundType.STONE);
                return p.lightLevel(s -> key.endsWith("lamp") ? 15 : key.endsWith("bloom") ? 8 : 0);
              });
      materials.put(key, block);
      Foundry.items.put(key, Noctis.ITEMS.registerSimpleBlockItem(key, block));
    }
    GEN.register("evershade", Evershade::new);
    Wonders.init();
    GEN.register(bus);
  }

  private Evershade() {
    super(NoneFeatureConfiguration.CODEC);
  }

  static Block mat(String n) {
    return materials.get(n).get();
  }

  static void set(WorldGenLevel l, BlockPos p, Block b) {
    l.setBlock(p, b.defaultBlockState(), 2);
  }

  static int dist(int v, int t) {
    int u =
        Math.floorMod(v - (int) Math.round(9 * Math.sin(t * .042) + 3 * Math.sin(t * .123)), 96);
    return Math.min(u, 96 - u);
  }

  static int road(int x, int z) {
    return Math.min(dist(x, z), dist(z, x));
  }

  static void grown(WorldGenLevel l, BlockPos p, Block b) {
    if (l.isEmptyBlock(p) || l.getBlockState(p).is(BlockTags.REPLACEABLE)) set(l, p, b);
  }

  static void crown(
      WorldGenLevel l, BlockPos p, int radius, boolean pale, net.minecraft.util.RandomSource r) {
    for (int i = -radius; i <= radius; i++)
      for (int j = -radius; j <= radius; j++) {
        int d = i * i + j * j;
        if (d > radius * radius + r.nextInt(3)) continue;
        for (int k = -1; k <= 1; k++) {
          if (k == 1 && d > radius * radius - 3) continue;
          if (k < 0 && d > radius * radius - 2 && r.nextBoolean()) continue;
          var q = p.offset(i, k, j);
          grown(
              l,
              q,
              mat(
                  pale
                      ? "pale_leaves"
                      : k < 0 || r.nextInt(5) == 0 ? "wine_leaves" : "garnet_leaves"));
          if (k == -1 && d >= radius * radius - 2 && r.nextInt(6) == 0) {
            int drop = r.nextInt(3) + 1;
            for (int a = 1; a <= drop; a++)
              grown(l, q.below(a), mat(pale ? "pale_leaves" : "wine_leaves"));
            if (r.nextInt(6) == 0) grown(l, q.below(drop + 1), mat("vesper_lamp"));
          }
        }
      }
  }

  static void tree(
      WorldGenLevel l, BlockPos base, net.minecraft.util.RandomSource r, boolean pale) {
    int h = 7 + r.nextInt(6);
    Block log = mat("sable_log");
    for (int y = 0; y < h + 2; y++) if (!l.getBlockState(base.above(y)).canBeReplaced()) return;
    for (int y = 0; y < h; y++) set(l, base.above(y), log);
    for (int[] v : new int[][] {{1, 0}, {0, 1}, {-1, 0}, {0, -1}}) {
      int y = h - 5 + r.nextInt(3), len = 2 + r.nextInt(2);
      if (road(base.getX() + v[0] * len, base.getZ() + v[1] * len) < 3) continue;
      grown(l, base.offset(v[0], 0, v[1]), log);
      for (int i = 1; i <= len; i++) {
        var p = base.offset(v[0] * i, y + i - 1, v[1] * i);
        grown(l, p, log);
        grown(l, p.above(), log);
      }
      crown(l, base.offset(v[0] * len, y + len + 1, v[1] * len), 2, pale, r);
    }
    crown(l, base.above(h), 3, pale, r);
  }

  static void post(WorldGenLevel l, BlockPos p) {
    set(l, p, Blocks.CHISELED_DEEPSLATE);
    for (int y = 1; y < 5; y++) set(l, p.above(y), Blocks.DARK_OAK_FENCE);
    set(l, p.above(4), mat("vesper_lamp"));
    set(l, p.above(5), Blocks.DEEPSLATE_TILE_SLAB);
  }

  public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
    var l = ctx.level();
    var r = ctx.random();
    int ox = ctx.origin().getX() & ~15, oz = ctx.origin().getZ() & ~15;
    // Ground cover and roads are calculated from world coordinates across chunk seams.
    for (int dx = 0; dx < 16; dx++)
      for (int dz = 0; dz < 16; dz++) {
        int x = ox + dx, z = oz + dz, y = l.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z);
        if (y < 42 || y > 294) continue;
        BlockPos p = new BlockPos(x, y, z);
        if (l.getBlockState(p.below()).is(Blocks.SNOW)
            || l.getBlockState(p.below()).is(Blocks.SHORT_GRASS)
            || l.getBlockState(p.below()).is(Blocks.FERN)) p = p.below();
        var floor = l.getBlockState(p.below());
        if (!floor.is(Blocks.GRASS_BLOCK)
            && !floor.is(Blocks.DIRT)
            && !floor.is(Blocks.PODZOL)
            && !floor.is(Blocks.COARSE_DIRT)) continue;
        int distance = road(x, z);
        if (distance <= 1) {
          set(l, p.below(), r.nextInt(6) == 0 ? Blocks.MOSSY_COBBLESTONE : mat("night_road"));
          if (l.getBlockState(p).canBeReplaced()) set(l, p, Blocks.AIR);
          continue;
        }
        String id = l.getBiome(p).unwrapKey().orElseThrow().identifier().getPath();
        boolean pale =
            id.equals("ivory_wastes") || id.equals("vale_lunar") || id.equals("gilded_hollow");
        if (!pale) set(l, p.below(), mat("dusk_sod"));
        if (distance == 3
            && ((dist(x, z) == 3 && Math.floorMod(z, 22) == 0)
                || (dist(z, x) == 3 && Math.floorMod(x, 22) == 0))) {
          if (l.getBlockState(p).canBeReplaced()) post(l, p);
          continue;
        }
        if (distance > 4 && r.nextInt(id.equals("ashen_moor") ? 150 : 64) == 0) {
          tree(l, p, r, pale);
          continue;
        }
        if (r.nextInt(28) == 0) grown(l, p, mat(pale ? "ghost_bloom" : "heart_bloom"));
        else if (!pale && r.nextInt(5) == 0) grown(l, p, mat("mourning_grass"));
      }
    return true;
  }
}
