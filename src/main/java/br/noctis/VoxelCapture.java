package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.block.SnowLayerBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.PalettedContainer;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Turns a loaded chunk into a {@link VoxelChunk} summary (docs/MAP3D.md). In two steps so that the main thread pays little: {@link #snapshot}
 * copies the block containers of the sections that can matter and the two heightmaps (tens of microseconds), then {@link Snapshot#summarise}
 * runs on any thread. No client imports, so a GameTest runs both on a server chunk.
 */
final class VoxelCapture {
  private VoxelCapture() {}

  /** The colour of a block, as the map paints it. {@code x} and {@code z} are local to the chunk (for biome tint). Called off the main thread. */
  interface Paint {
    /** 0xRRGGBB of the block, seen from above. */
    int color(BlockState state, int x, int z);

    /** 0xRRGGBB of the water of this column. */
    int water(int x, int z);
  }

  static Snapshot snapshot(LevelChunk chunk, int refY) {
    var level = chunk.getLevel();
    boolean roofed = level.dimensionType().hasCeiling();
    boolean islands = level.dimension() == net.minecraft.world.level.Level.END;
    int minY = chunk.getMinY(), maxY = chunk.getMaxY();
    // a roofed dimension is cut a little above the player, on a 16 block step so that neighbouring chunks mostly agree
    int cut = roofed ? Math.clamp((long) Math.floorDiv(refY + 24 + 15, 16) * 16, minY + 32, maxY) : maxY + 1;
    int[] top = new int[256], ground = new int[256];
    int hi = Integer.MIN_VALUE, lo = Integer.MAX_VALUE, highGround = Integer.MIN_VALUE;
    for (int z = 0; z < 16; z++)
      for (int x = 0; x < 16; x++) {
        int i = z << 4 | x;
        int t = chunk.getHeight(Heightmap.Types.WORLD_SURFACE, x, z), g = chunk.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
        top[i] = t < minY ? Integer.MIN_VALUE : t;
        ground[i] = g < minY ? Integer.MIN_VALUE : g;
        if (top[i] != Integer.MIN_VALUE) hi = Math.max(hi, top[i]);
        if (ground[i] != Integer.MIN_VALUE) {
          lo = Math.min(lo, ground[i]);
          highGround = Math.max(highGround, ground[i]);
        }
      }
    if (hi == Integer.MIN_VALUE) return null;
    int from;
    if (roofed) {
      hi = Math.min(hi, cut - 1);
      from = Math.max(minY, cut - 72);
    } else if (islands || lo == Integer.MAX_VALUE) from = minY;
    else from = Math.max(minY, Math.max(lo - VoxelChunk.FLOOR_MARGIN, highGround - VoxelChunk.FLOOR_DEPTH));
    var sections = chunk.getSections();
    @SuppressWarnings("unchecked")
    PalettedContainer<BlockState>[] copy = new PalettedContainer[sections.length];
    for (int s = Math.max(0, (from - minY) >> 4); s < sections.length && s <= (hi - minY) >> 4; s++)
      if (!sections[s].hasOnlyAir()) copy[s] = sections[s].getStates().copy();
    var snap = new Snapshot(copy, minY, from, roofed, islands, top, ground);
    snap.canopy = level.dimension().identifier().toString().equals("noctis:limiar"); // its giant crowns run into one another on the map
    if (roofed) snap.cutAt(cut);
    return snap;
  }

  static final class Snapshot {
    private final PalettedContainer<BlockState>[] sections;
    private final int minY, from;
    final boolean roofed, islands;
    /** Leaves are marked as canopy, for the map's height shading (the Limiar). */
    boolean canopy;
    private final int[] top, ground;

    private Snapshot(PalettedContainer<BlockState>[] sections, int minY, int from, boolean roofed, boolean islands, int[] top, int[] ground) {
      this.sections = sections;
      this.minY = minY;
      this.from = from;
      this.roofed = roofed;
      this.islands = islands;
      this.top = top;
      this.ground = ground;
    }

    private BlockState state(int x, int y, int z) {
      int s = (y - minY) >> 4;
      if (s < 0 || s >= sections.length || sections[s] == null) return null;
      return sections[s].get(x, y & 15, z);
    }

    /** A roofed dimension: the top of each column is the highest thing under the cut, and the ground the first floor under it. */
    private void cutAt(int cut) {
      for (int z = 0; z < 16; z++)
        for (int x = 0; x < 16; x++) {
          int i = z << 4 | x;
          int y = cut - 1;
          while (y > from && !solid(state(x, y, z))) y--;
          top[i] = y;
          int g = y;
          while (g > from && solid(state(x, g, z))) g--; // down through the rock at the cut
          while (g > from && !solid(state(x, g, z))) g--; // and through the cavern to its floor
          ground[i] = g;
        }
    }

    private static boolean solid(BlockState s) {
      return s != null && (s.blocksMotion() || !s.getFluidState().isEmpty());
    }

    byte[] summarise(Paint paint) {
      return VoxelChunk.summarise(new VoxelChunk.Source() {
        @Override
        public int top(int x, int z) {
          return top[z << 4 | x];
        }

        @Override
        public int ground(int x, int z) {
          return ground[z << 4 | x];
        }

        @Override
        public int cell(int x, int y, int z) {
          var s = state(x, y, z);
          if (s == null || s.isAir()) return 0;
          var fluid = s.getFluidState();
          if (s.getBlock() instanceof SnowLayerBlock && s.getValue(SnowLayerBlock.LAYERS) < 5) return VoxelChunk.PAINT | paint.color(s, x, z);
          boolean blocks = s.blocksMotion();
          // flowers, grass, torches and the like would only speckle the land; chorus is the End's forest and is not "solid" to the game
          if (!blocks && fluid.isEmpty() && !s.is(net.minecraft.world.level.block.Blocks.CHORUS_PLANT) && !s.is(net.minecraft.world.level.block.Blocks.CHORUS_FLOWER)) return 0;
          if (!blocks && fluid.is(FluidTags.WATER)) {
            var above = state(x, y + 1, z);
            if (above != null && above.getFluidState().is(FluidTags.WATER)) return VoxelChunk.SOLID | paint.water(x, z);
            // the surface: deeper water is darker, in steps so that the mesh still merges
            int depth = 1;
            BlockState below;
            while (depth < 16 && (below = state(x, y - depth, z)) != null && below.getFluidState().is(FluidTags.WATER)) depth++;
            int light = depth <= 2 ? 256 : depth <= 5 ? 226 : depth <= 10 ? 196 : 170;
            return VoxelChunk.SOLID | MapSample.lit(paint.water(x, z), light);
          }
          return VoxelChunk.SOLID | (canopy && s.is(net.minecraft.tags.BlockTags.LEAVES) ? VoxelChunk.CANOPY : 0) | paint.color(s, x, z) & VoxelChunk.RGB;
        }
      }, from, roofed, islands);
    }
  }

  /** The plain map colours, for tests and as a fall-back. */
  static final Paint MAP_COLORS = new Paint() {
    @Override
    public int color(BlockState state, int x, int z) {
      return state.getMapColor(net.minecraft.world.level.EmptyBlockGetter.INSTANCE, BlockPos.ZERO).col;
    }

    @Override
    public int water(int x, int z) {
      return 0x3f76e4;
    }
  };
}
