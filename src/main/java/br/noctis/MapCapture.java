package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Reads a loaded chunk into the 64 {@link MapSample}s the world map keeps (docs/ATLAS.md section 4). Common code with no client imports, so a
 * GameTest can run it against a real server chunk. It looks at about 70 block states per sample at worst (a water column) and 3 on dry
 * ground, so a chunk costs a few dozen microseconds; the client spreads the chunks over ticks with a budget.
 */
final class MapCapture {
  private MapCapture() {}

  /** The samples of a chunk, or null when it holds nothing worth keeping (every column empty). {@code refY} is the height of the player, for dimensions with a roof. */
  static int[] sample(LevelChunk chunk, int refY) {
    var level = chunk.getLevel();
    boolean roof = level.dimensionType().hasCeiling();
    int minY = chunk.getMinY(), maxY = chunk.getMaxY();
    var pos = new BlockPos.MutableBlockPos();
    int bx = chunk.getPos().getMinBlockX(), bz = chunk.getPos().getMinBlockZ();
    var out = new int[MapSample.CHUNK_SAMPLES];
    int known = 0;
    for (int j = 0; j < MapSample.PER_CHUNK; j++)
      for (int i = 0; i < MapSample.PER_CHUNK; i++) {
        int x = i * MapSample.STEP, z = j * MapSample.STEP;
        int s = roof ? roofed(chunk, pos, bx + x, bz + z, refY, minY, maxY) : open(chunk, pos, x, z, bx, bz, minY);
        out[j * MapSample.PER_CHUNK + i] = s;
        if (s != 0) known++;
      }
    return known == 0 ? null : out;
  }

  private static int open(LevelChunk chunk, BlockPos.MutableBlockPos pos, int x, int z, int bx, int bz, int minY) {
    int hg = chunk.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
    if (hg < minY) return 0;
    int hs = chunk.getHeight(Heightmap.Types.WORLD_SURFACE, x, z);
    boolean canopy = false;
    int canopyColor = 0;
    if (hs > hg) {
      var top = chunk.getBlockState(pos.set(bx + x, hs, bz + z));
      if (top.getBlock() instanceof LeavesBlock) {
        canopy = true;
        canopyColor = top.getMapColor(chunk, pos).id;
      }
    }
    // a tree trunk is a spike on a map: read the ground under it and call it a canopy
    if (!canopy) {
      var top = chunk.getBlockState(pos.set(bx + x, hg, bz + z));
      if (top.is(BlockTags.LOGS)) {
        int y = hg;
        while (y > minY && chunk.getBlockState(pos.set(bx + x, y, bz + z)).is(BlockTags.LOGS)) y--;
        hg = y;
        canopy = true;
        canopyColor = MapColor.PLANT.id;
      }
    }
    return column(chunk, pos, bx + x, bz + z, hg, minY, canopy, canopyColor);
  }

  /** A dimension with a roof (the Nether): the floor nearest the player's height, found by stepping out of rock and then down to the first floor. */
  private static int roofed(LevelChunk chunk, BlockPos.MutableBlockPos pos, int x, int z, int refY, int minY, int maxY) {
    int y = Math.clamp(refY, minY + 1, maxY - 1);
    int guard = 0;
    while (y < maxY - 1 && solid(chunk, pos, x, y, z) && guard++ < 40) y++;
    if (solid(chunk, pos, x, y, z)) return 0;
    guard = 0;
    while (y > minY && !solid(chunk, pos, x, y - 1, z) && guard++ < 160) y--;
    return y <= minY ? 0 : column(chunk, pos, x, z, y - 1, minY, false, 0);
  }

  private static boolean solid(LevelChunk chunk, BlockPos.MutableBlockPos pos, int x, int y, int z) {
    var s = chunk.getBlockState(pos.set(x, y, z));
    return s.blocksMotion() || !s.getFluidState().isEmpty();
  }

  /** The sample of the column whose top block is at {@code hg}: land, or a water column read down to its bed. */
  private static int column(LevelChunk chunk, BlockPos.MutableBlockPos pos, int x, int z, int hg, int minY, boolean canopy, int canopyColor) {
    BlockState state = chunk.getBlockState(pos.set(x, hg, z));
    boolean water = state.getFluidState().is(FluidTags.WATER);
    int top = hg + 1;
    if (water) {
      int y = hg;
      while (y > minY && chunk.getBlockState(pos.set(x, y, z)).getFluidState().is(FluidTags.WATER)) y--;
      int depth = hg - y;
      var bed = chunk.getBlockState(pos.set(x, y, z));
      return MapSample.pack(top, bed.getMapColor(chunk, pos).id, true, depth, false);
    }
    int id = state.getMapColor(chunk, pos).id;
    // glass and the like have no map colour: the block under it speaks
    for (int y = hg - 1; id == 0 && y >= minY && y > hg - 8; y--) id = chunk.getBlockState(pos.set(x, y, z)).getMapColor(chunk, pos).id;
    if (canopy && canopyColor != 0) return MapSample.pack(top, canopyColor, false, 0, true);
    return MapSample.pack(top, id, false, 0, false);
  }
}
