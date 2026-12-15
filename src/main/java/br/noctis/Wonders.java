package br.noctis;

import java.util.function.Function;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * Landmarks of Gehena, placed as world-generation features: giant ribcages, floating shards,
 * crystal spires, blood falls, colossal trees, luminous fungus giants and ice columns. Each
 * reads the biome under it to choose its materials. Registered on Evershade.GEN; tools wire
 * them into biomes as placed features.
 */
final class Wonders {
  static void init() {
    reg("ribcage", Wonders::ribcage);
    reg("floating_isle", Wonders::isle);
    reg("crystal_spire", Wonders::spire);
    reg("blood_fall", Wonders::bloodfall);
    reg("colossus_tree", Wonders::colossus);
    reg("lumen_cap", Wonders::lumenCap);
    reg("ice_column", Wonders::iceColumn);
    reg("thorn_arch", Wonders::thornArch);
  }

  interface Placer {
    boolean place(WorldGenLevel l, BlockPos origin, RandomSource r);
  }

  static void reg(String id, Placer placer) {
    Evershade.GEN.register(id, () -> new Feature<NoneFeatureConfiguration>(NoneFeatureConfiguration.CODEC) {
      @Override
      public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        return placer.place(ctx.level(), ctx.origin(), ctx.random());
      }
    });
  }

  static BlockState b(String id) {
    var block = Flora.block(id);
    return block == null || block == Blocks.AIR ? Blocks.STONE.defaultBlockState() : block.defaultBlockState();
  }

  static String biome(WorldGenLevel l, BlockPos p) {
    return l.getBiome(p).unwrapKey().map(k -> k.identifier().getPath()).orElse("");
  }

  static void set(WorldGenLevel l, BlockPos p, BlockState s) {
    if (l.isEmptyBlock(p) || l.getBlockState(p).canBeReplaced()) l.setBlock(p, s, 2);
  }

  static void force(WorldGenLevel l, BlockPos p, BlockState s) {
    l.setBlock(p, s, 2);
  }

  static BlockPos ground(WorldGenLevel l, BlockPos p) {
    return new BlockPos(p.getX(), l.getHeight(Heightmap.Types.WORLD_SURFACE_WG, p.getX(), p.getZ()), p.getZ());
  }

  /** The skeleton of something enormous, half sunk in the ground. */
  static boolean ribcage(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin);
    var bone = Blocks.BONE_BLOCK.defaultBlockState();
    boolean xAxis = r.nextBoolean();
    int len = 14 + r.nextInt(10), height = 9 + r.nextInt(5);
    for (int i = 0; i < len; i++) {
      var spine = base.offset(xAxis ? i : 0, height - (int) (Math.abs(i - len / 2.0) / 3), xAxis ? 0 : i).below(2);
      force(l, spine, bone);
      if (i % 3 == 0) {
        for (int side : new int[] {-1, 1}) {
          for (int k = 0; k <= height; k++) {
            double t = k / (double) height;
            int out = (int) Math.round(Math.sin(t * Math.PI * .9) * (height * .55)) * side;
            var rib = spine.offset(xAxis ? 0 : out, -k, xAxis ? out : 0);
            if (rib.getY() > base.getY() - 3) force(l, rib, bone);
          }
        }
      }
    }
    // A skull at one end.
    var skull = base.offset(xAxis ? -3 : 0, height - 4, xAxis ? 0 : -3);
    for (var p : BlockPos.betweenClosed(skull.offset(-2, -2, -2), skull.offset(2, 2, 2)))
      if (p.distSqr(skull) <= 6 && r.nextInt(5) > 0) force(l, p, bone);
    force(l, skull.offset(xAxis ? -2 : -1, 0, xAxis ? -1 : -2), b("vein_crystal"));
    return true;
  }

  /** A shard of land torn into the sky, trailing roots and crystals. */
  static boolean isle(WorldGenLevel l, BlockPos origin, RandomSource r) {
    String bio = biome(l, origin);
    var top = bio.contains("ivory") ? b("ivorite") : bio.contains("spire") ? b("spirestone") : bio.contains("mirror") ? b("mirrorstone") : b("rosestone");
    var under = bio.contains("spire") ? Blocks.OBSIDIAN.defaultBlockState() : b(bio.contains("ivory") ? "ivorite_bricks" : "veinrock");
    var center = ground(l, origin).above(24 + r.nextInt(20));
    int rad = 4 + r.nextInt(4);
    for (int x = -rad; x <= rad; x++)
      for (int z = -rad; z <= rad; z++) {
        double d = Math.sqrt(x * x + z * z);
        if (d > rad + r.nextDouble()) continue;
        int depth = (int) ((rad - d) * 1.6) + 1;
        force(l, center.offset(x, 0, z), top);
        for (int y = 1; y <= depth; y++) force(l, center.offset(x, -y, z), under);
        if (d < rad - 1 && r.nextInt(5) == 0) set(l, center.offset(x, -depth - 1, z), b(r.nextBoolean() ? "ghostroot" : "blood_vine"));
      }
    set(l, center.above(), b(bio.contains("spire") ? "void_crystal" : "pale_crystal"));
    return true;
  }

  /** A tall spire of glowing crystal ringed with smaller shards. */
  static boolean spire(WorldGenLevel l, BlockPos origin, RandomSource r) {
    String bio = biome(l, origin);
    String crystal = bio.contains("vein") || bio.contains("thorn") || bio.contains("sanguine") ? "vein" : bio.contains("frozen") || bio.contains("glacier") ? "rime" : bio.contains("ember") ? "ember" : bio.contains("spire") ? "void" : "pale";
    var block = crystal.equals("vein") ? b("veinrock") : crystal.equals("rime") ? Blocks.BLUE_ICE.defaultBlockState() : crystal.equals("ember") ? b("ember_coal_block") : crystal.equals("void") ? Blocks.CRYING_OBSIDIAN.defaultBlockState() : Blocks.AMETHYST_BLOCK.defaultBlockState();
    var base = ground(l, origin);
    int h = 10 + r.nextInt(14);
    for (int y = 0; y < h; y++) {
      int w = Math.max(0, (int) ((1 - y / (double) h) * 2.5));
      for (int x = -w; x <= w; x++) for (int z = -w; z <= w; z++) if (Math.abs(x) + Math.abs(z) <= w + 1) force(l, base.offset(x, y, z), block);
    }
    for (int i = 0; i < 6; i++) {
      var p = base.offset(r.nextInt(7) - 3, 0, r.nextInt(7) - 3);
      set(l, ground(l, p), b(crystal + "_crystal"));
    }
    return true;
  }

  /** Blood pours from a cliff into a pool. Uses water; the biome colours it. */
  static boolean bloodfall(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin);
    var pool = base.below();
    for (int x = -2; x <= 2; x++)
      for (int z = -2; z <= 2; z++) {
        if (x * x + z * z > 5) continue;
        force(l, pool.offset(x, -1, z), b("bloodcoral_rock"));
        force(l, pool.offset(x, 0, z), Blocks.WATER.defaultBlockState());
      }
    int h = 6 + r.nextInt(8);
    for (int y = 1; y <= h; y++) {
      force(l, base.offset(2, y, 0), b("veinrock"));
      force(l, base.offset(2, y, 1), b("veinrock"));
      force(l, base.offset(2, y, -1), b("veinrock"));
    }
    force(l, base.offset(1, h, 0), Blocks.WATER.defaultBlockState());
    for (int y = 1; y < h; y += 3) set(l, base.offset(1, y, 1), b("blood_vine"));
    return true;
  }

  /** A colossal tree of the biome's wood with a crown of hanging vines. */
  static boolean colossus(WorldGenLevel l, BlockPos origin, RandomSource r) {
    String bio = biome(l, origin);
    String wood = bio.contains("weeping") ? "mournwood" : bio.contains("mirror") ? "glasswillow" : bio.contains("ember") ? "cinderwood" : bio.contains("glacier") ? "frostpine" : bio.contains("dune") ? "dunecypress" : bio.contains("ivory") ? "bonewood" : "thornwood";
    var log = b(wood + "_log");
    var leaves = b(wood + "_leaves");
    var vine = b(wood.equals("glasswillow") ? "ghostroot" : wood.equals("thornwood") ? "blood_vine" : "grave_moss");
    var base = ground(l, origin);
    int h = 18 + r.nextInt(12);
    for (int y = -2; y < h; y++)
      for (int x = 0; x <= 1; x++) for (int z = 0; z <= 1; z++) force(l, base.offset(x, y, z), log);
    // Roots.
    for (var d : Direction.Plane.HORIZONTAL)
      for (int i = 2; i < 5; i++) force(l, base.relative(d, i).below(i > 3 ? 1 : 0), log);
    // Branches and crown.
    for (int k = 0; k < 5; k++) {
      double a = r.nextDouble() * Math.PI * 2;
      int by = h - 6 + r.nextInt(6), len = 4 + r.nextInt(4);
      var end = base.offset((int) (Math.cos(a) * len), by + len / 2, (int) (Math.sin(a) * len));
      for (int i = 0; i <= len; i++) force(l, base.offset((int) (Math.cos(a) * i), by + i / 2, (int) (Math.sin(a) * i)), log);
      for (var p : BlockPos.betweenClosed(end.offset(-3, -1, -3), end.offset(3, 2, 3)))
        if (p.distSqr(end) <= 9 + r.nextInt(3)) {
          set(l, p, leaves);
          if (p.getY() == end.getY() - 1 && r.nextInt(4) == 0)
            for (int d = 1; d <= 2 + r.nextInt(5); d++) set(l, p.below(d), vine);
        }
    }
    var crown = base.above(h);
    for (var p : BlockPos.betweenClosed(crown.offset(-4, -1, -4), crown.offset(5, 3, 5)))
      if (p.distSqr(crown) <= 18 + r.nextInt(4)) set(l, p, leaves);
    return true;
  }

  /** A giant luminous mushroom for caverns and dark groves. */
  static boolean lumenCap(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = origin;
    for (int i = 0; i < 24 && l.isEmptyBlock(base.below()); i++) base = base.below();
    if (l.isEmptyBlock(base.below())) return false;
    var stem = Blocks.MUSHROOM_STEM.defaultBlockState();
    var cap = b(r.nextBoolean() ? "lantern_fungus" : "frost_lamp_shroom");
    int h = 5 + r.nextInt(6);
    for (int y = 0; y < h; y++) {
      if (!l.isEmptyBlock(base.above(y))) return y > 3;
      force(l, base.above(y), stem);
    }
    int rad = 3 + r.nextInt(2);
    for (int x = -rad; x <= rad; x++)
      for (int z = -rad; z <= rad; z++)
        if (x * x + z * z <= rad * rad) {
          set(l, base.offset(x, h, z), cap);
          if (x * x + z * z >= (rad - 1) * (rad - 1)) set(l, base.offset(x, h - 1, z), cap);
        }
    return true;
  }

  /** Floor-to-ceiling ice columns with frozen bones for the catacombs. */
  static boolean iceColumn(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = origin;
    for (int i = 0; i < 20 && l.isEmptyBlock(base.below()); i++) base = base.below();
    int h = 0;
    while (h < 30 && l.isEmptyBlock(base.above(h))) h++;
    if (h < 4 || h >= 30) return false;
    for (int y = 0; y < h; y++) {
      int w = y < 2 || y > h - 3 ? 1 : 0;
      for (int x = -w; x <= w; x++) for (int z = -w; z <= w; z++) set(l, base.offset(x, y, z), y % 5 == 2 ? Blocks.BLUE_ICE.defaultBlockState() : Blocks.PACKED_ICE.defaultBlockState());
    }
    set(l, base.offset(2, 0, 0), b("rime_crystal"));
    set(l, base.offset(-1, 0, 2), Blocks.BONE_BLOCK.defaultBlockState());
    return true;
  }

  /** An arch of thornwood grown over a path, hung with lamps. */
  static boolean thornArch(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin);
    var log = b("thornwood_log");
    boolean xAxis = r.nextBoolean();
    int span = 6 + r.nextInt(5), h = 6 + r.nextInt(4);
    for (int i = 0; i <= span; i++) {
      double t = i / (double) span;
      int y = (int) Math.round(Math.sin(t * Math.PI) * h);
      var p = base.offset(xAxis ? i : 0, y, xAxis ? 0 : i);
      force(l, p, log);
      force(l, p.above(), log);
      if (i % 3 == 1) set(l, p.below(), b("thornglow_bulb"));
    }
    return true;
  }
}
