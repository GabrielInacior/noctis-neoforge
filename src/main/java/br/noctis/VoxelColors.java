package br.noctis;

import java.util.ArrayList;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.block.BlockStateModelSet;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.geometry.BakedQuad;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The colour of each block on the 3D map: the average of the texture on its top face (so deepslate bricks, spruce planks and every mod block
 * look like themselves), times the tint of the biome for grass, leaves and water. Averages are computed once per block state, on whichever
 * thread asks first; the biome tints of a chunk are read on the client thread ({@link #paint}).
 */
final class VoxelColors {
  private VoxelColors() {}

  private static final int PLAIN = 0, GRASS = 1, FOLIAGE = 2, WATER = 3;

  private record Entry(int rgb, int kind) {}

  private static final ConcurrentHashMap<BlockState, Entry> CACHE = new ConcurrentHashMap<>();
  private static volatile BlockStateModelSet models;

  /** A painter for one chunk, its biome tints sampled now (client thread only) on a 4 by 4 lattice. */
  static VoxelCapture.Paint paint(net.minecraft.client.multiplayer.ClientLevel level, int chunkX, int chunkZ, int y) {
    var set = Minecraft.getInstance().getModelManager().getBlockStateModelSet();
    if (set != models) { // the resources were reloaded
      CACHE.clear();
      models = set;
    }
    int[][] tint = new int[4][16];
    var pos = new BlockPos.MutableBlockPos();
    for (int i = 0; i < 16; i++) {
      pos.set((chunkX << 4) + (i & 3) * 4 + 2, y, (chunkZ << 4) + (i >> 2) * 4 + 2);
      // the biome under each point, not the blend the world renderer makes: that fills a cache for the whole layer and cost more than the capture
      var biome = level.getBiome(pos).value();
      tint[GRASS][i] = biome.getGrassColor(pos.getX(), pos.getZ()) & 0xffffff;
      tint[FOLIAGE][i] = biome.getFoliageColor() & 0xffffff;
      tint[WATER][i] = biome.getWaterColor() & 0xffffff;
    }
    return new VoxelCapture.Paint() {
      @Override
      public int color(BlockState state, int x, int z) {
        var e = entry(set, state);
        return e.kind == PLAIN ? e.rgb : multiply(e.rgb, tint[e.kind][(z >> 2) << 2 | (x >> 2)]);
      }

      @Override
      public int water(int x, int z) {
        // the water texture is a mid grey that the biome colours; a factor keeps it as deep as in the world
        return multiply(0xd8d8d8, tint[WATER][(z >> 2) << 2 | (x >> 2)]);
      }
    };
  }

  static int multiply(int a, int b) {
    return ((a >> 16 & 255) * (b >> 16 & 255) / 255) << 16 | ((a >> 8 & 255) * (b >> 8 & 255) / 255) << 8 | (a & 255) * (b & 255) / 255;
  }

  private static Entry entry(BlockStateModelSet set, BlockState state) {
    var e = CACHE.get(state);
    if (e != null) return e;
    try {
      e = compute(set, state);
    } catch (RuntimeException ex) {
      e = new Entry(VoxelCapture.MAP_COLORS.color(state, 0, 0), PLAIN);
    }
    CACHE.put(state, e);
    return e;
  }

  @SuppressWarnings("deprecation")
  private static Entry compute(BlockStateModelSet set, BlockState state) {
    var fallback = VoxelCapture.MAP_COLORS.color(state, 0, 0);
    if (state.getFluidState().is(FluidTags.LAVA)) return new Entry(0xe86a10, PLAIN);
    var model = set.get(state);
    var parts = new ArrayList<BlockStateModelPart>();
    model.collectParts(RandomSource.create(42L), parts);
    BakedQuad top = null;
    for (var p : parts) {
      for (var q : p.getQuads(Direction.UP)) {
        top = q;
        break;
      }
      if (top == null)
        for (var q : p.getQuads(null))
          if (q.direction() == Direction.UP) {
            top = q;
            break;
          }
      if (top != null) break;
    }
    TextureAtlasSprite sprite = top != null ? top.materialInfo().sprite() : model.particleMaterial().sprite();
    int rgb = average(sprite);
    if (rgb < 0) rgb = fallback;
    var block = state.getBlock();
    if (block instanceof LeavesBlock) rgb = MapSample.lit(rgb | 0xff000000, 236) & 0xffffff; // the gaps between leaves read as shade
    if (top == null || top.materialInfo().tintIndex() < 0) return new Entry(rgb, PLAIN);
    var source = Minecraft.getInstance().getBlockColors().getTintSource(state, top.materialInfo().tintIndex());
    if (source == null) return new Entry(rgb, PLAIN);
    if (state.is(Blocks.GRASS_BLOCK) || state.is(Blocks.SHORT_GRASS) || state.is(Blocks.FERN) || state.is(Blocks.TALL_GRASS)) return new Entry(rgb, GRASS);
    if (block instanceof LeavesBlock && !state.is(Blocks.SPRUCE_LEAVES) && !state.is(Blocks.BIRCH_LEAVES) || state.is(Blocks.VINE)) return new Entry(rgb, FOLIAGE);
    return new Entry(multiply(rgb, source.color(state) & 0xffffff), PLAIN);
  }

  /** The mean of the solid pixels of the first frame of a sprite, or -1 for an empty one. */
  private static int average(TextureAtlasSprite sprite) {
    var contents = sprite.contents();
    var img = contents.getOriginalImage();
    int w = Math.min(contents.width(), img.getWidth()), h = Math.min(contents.height(), img.getHeight());
    long r = 0, g = 0, b = 0;
    int n = 0;
    for (int y = 0; y < h; y++)
      for (int x = 0; x < w; x++) {
        int p = img.getPixel(x, y);
        if ((p >>> 24) < 128) continue;
        r += p >> 16 & 255;
        g += p >> 8 & 255;
        b += p & 255;
        n++;
      }
    return n == 0 ? -1 : (int) (r / n) << 16 | (int) (g / n) << 8 | (int) (b / n);
  }
}
