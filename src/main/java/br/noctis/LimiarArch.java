package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * A gate of the old liturgy, the signature of the Shrine Downs (docs/LIMIAR.md): two pillars of polished gloamstone on cobbled feet,
 * a tie beam of ghostwood, a long cap of slabs and a spirit lamp hanging in the middle. Placed on level ground only; the pillars reach the
 * ground even on a slope, so the arch never floats.
 */
final class LimiarArch extends Feature<NoneFeatureConfiguration> {
  LimiarArch() {
    super(NoneFeatureConfiguration.CODEC);
  }

  @Override
  public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
    WorldGenLevel level = ctx.level();
    var random = ctx.random();
    BlockPos o = ctx.origin();
    Direction along = random.nextBoolean() ? Direction.EAST : Direction.SOUTH;
    int span = 2 + random.nextInt(2);
    BlockPos[] feet = {o.relative(along, -span), o.relative(along, span)};
    int base = Integer.MAX_VALUE, top = Integer.MIN_VALUE;
    for (BlockPos f : feet) {
      int y = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, f.getX(), f.getZ());
      var ground = level.getBlockState(new BlockPos(f.getX(), y - 1, f.getZ()));
      if (!ground.is(Fiends.LIMIAR_GROUND) || !level.getFluidState(new BlockPos(f.getX(), y, f.getZ())).isEmpty()) return false;
      base = Math.min(base, y);
      top = Math.max(top, y);
    }
    if (top - base > 2) return false;
    Block post = Flora.block("polished_gloamstone"), foot = Flora.block("cobbled_gloamstone"), cap = Flora.block("polished_gloamstone_slab"),
        beam = Flora.block("ghostwood_planks"), lamp = Flora.block("spirit_lamp"), chiseled = Flora.block("chiseled_gloamstone");
    int height = 5;
    for (BlockPos f : feet) {
      int gy = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, f.getX(), f.getZ());
      for (int y = base - 3; y < gy; y++) set(level, new BlockPos(f.getX(), y, f.getZ()), foot.defaultBlockState());
      for (int h = 0; h < height; h++) {
        BlockState s = h == 0 ? foot.defaultBlockState() : h == height - 1 ? chiseled.defaultBlockState() : post.defaultBlockState();
        set(level, new BlockPos(f.getX(), base + h, f.getZ()), s);
      }
    }
    for (int i = -span - 1; i <= span + 1; i++) {
      BlockPos c = o.relative(along, i);
      // the tie beam sits one block under the cap and runs between the pillars; the cap overhangs by one block on each side
      if (Math.abs(i) <= span) set(level, new BlockPos(c.getX(), base + height - 2, c.getZ()), beam.defaultBlockState());
      set(level, new BlockPos(c.getX(), base + height, c.getZ()), cap.defaultBlockState().setValue(SlabBlock.TYPE, net.minecraft.world.level.block.state.properties.SlabType.BOTTOM));
    }
    set(level, new BlockPos(o.getX(), base + height - 3, o.getZ()), lamp.defaultBlockState());
    return true;
  }

  private void set(WorldGenLevel level, BlockPos pos, BlockState state) {
    if (level.getBlockState(pos).isAir() || level.getBlockState(pos).canBeReplaced() || level.getBlockState(pos).is(Fiends.LIMIAR_GROUND)) setBlock(level, pos, state);
  }
}
