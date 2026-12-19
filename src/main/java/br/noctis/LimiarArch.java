package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * A trilith of the old moon-rites, the signature of the Standing Downs (docs/REALMS.md): two thick uprights of cobbled and polished gloamstone, a
 * heavy lintel across them, a smaller capstone, a spirit lamp under the lintel and a lit moon rune on the ground between the uprights. Placed on level
 * ground only; the uprights reach the ground even on a slope, so the stones never float.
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
    Direction across = along.getClockWise();
    int span = 2 + random.nextInt(2);
    int base = Integer.MAX_VALUE, top = Integer.MIN_VALUE;
    for (int side = -1; side <= 1; side += 2)
      for (int w = 0; w < 2; w++) {
        BlockPos f = o.relative(along, side * span).relative(across, w);
        int y = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, f.getX(), f.getZ());
        var ground = level.getBlockState(new BlockPos(f.getX(), y - 1, f.getZ()));
        if (!ground.is(Fiends.LIMIAR_GROUND) || !level.getFluidState(new BlockPos(f.getX(), y, f.getZ())).isEmpty()) return false;
        base = Math.min(base, y);
        top = Math.max(top, y);
      }
    if (top - base > 2) return false;
    Block rough = Flora.block("cobbled_gloamstone"), post = Flora.block("polished_gloamstone"), cap = Flora.block("gloamstone"), lamp = Flora.block("spirit_lamp"),
        rune = Flora.block("frost_rune_stone");
    int height = 5;
    for (int side = -1; side <= 1; side += 2)
      for (int w = 0; w < 2; w++) {
        BlockPos f = o.relative(along, side * span).relative(across, w);
        int gy = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, f.getX(), f.getZ());
        for (int y = base - 3; y < gy; y++) set(level, new BlockPos(f.getX(), y, f.getZ()), rough.defaultBlockState());
        for (int h = 0; h < height; h++) set(level, new BlockPos(f.getX(), base + h, f.getZ()), (h == 0 || (h + w + side) % 3 == 0 ? rough : post).defaultBlockState());
      }
    // the lintel overhangs the uprights by one block at each end, two blocks wide; a capstone sits on its middle
    for (int i = -span - 1; i <= span + 1; i++)
      for (int w = 0; w < 2; w++) set(level, o.relative(along, i).relative(across, w).atY(base + height), (Math.abs(i) <= span ? post : rough).defaultBlockState());
    for (int i = -1; i <= 1; i++) set(level, o.relative(along, i).relative(across, random.nextInt(2)).atY(base + height + 1), cap.defaultBlockState());
    set(level, o.relative(across, 0).atY(base + height - 1), lamp.defaultBlockState());
    BlockPos r = o.relative(across, 1).atY(base);
    if (level.getBlockState(r).isAir() && level.getBlockState(r.below()).is(Fiends.LIMIAR_GROUND))
      setBlock(level, r, rune.defaultBlockState().trySetValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.HORIZONTAL_FACING, along)
          .trySetValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.LIT, true));
    return true;
  }

  private void set(WorldGenLevel level, BlockPos pos, BlockState state) {
    if (level.getBlockState(pos).isAir() || level.getBlockState(pos).canBeReplaced() || level.getBlockState(pos).is(Fiends.LIMIAR_GROUND)) setBlock(level, pos, state);
  }
}
