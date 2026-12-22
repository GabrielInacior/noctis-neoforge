package br.noctis;

import java.util.Queue;
import java.util.concurrent.ConcurrentLinkedQueue;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.level.ChunkEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Takes the neighbours' trees out of the rooms. A grounded structure places after the vegetation of its own chunk, but a chunk decorated
 * later may still grow a canopy across the border into air the template laid. No generation step runs after all the neighbours, so a chunk
 * that has just become whole is swept once: leaves and logs standing in template air go.
 */
@EventBusSubscriber(modid = "noctis")
final class GroundClean {
  private GroundClean() {}

  private record Job(ServerLevel level, ChunkPos pos) {}

  private static final Queue<Job> QUEUE = new ConcurrentLinkedQueue<>();

  @SubscribeEvent
  static void loaded(ChunkEvent.Load event) {
    if (!event.isNewChunk() || !(event.getLevel() instanceof ServerLevel level)) return;
    for (var structure : event.getChunk().getAllReferences().keySet())
      if (structure instanceof Grounded) {
        QUEUE.add(new Job(level, event.getChunk().getPos()));
        return;
      }
  }

  @SubscribeEvent
  static void tick(ServerTickEvent.Post event) {
    drain(8);
  }

  static void drain(int limit) {
    for (int n = 0; n < limit; n++) {
      Job job = QUEUE.poll();
      if (job == null) return;
      sweep(job.level(), job.pos());
    }
  }

  private static void sweep(ServerLevel level, ChunkPos pos) {
    if (!level.hasChunk(pos.x(), pos.z())) return;
    var box = new BoundingBox(pos.getMinBlockX(), level.getMinY(), pos.getMinBlockZ(), pos.getMaxBlockX(), level.getMaxY(), pos.getMaxBlockZ());
    for (var start : level.structureManager().startsForStructure(pos, s -> s instanceof Grounded)) {
      for (StructurePiece piece : start.getPieces()) {
        if (!(piece instanceof PoolElementStructurePiece pool) || !(pool.getElement() instanceof SinglePoolElement single) || !piece.getBoundingBox().intersects(box)) continue;
        var settings = new StructurePlaceSettings().setRotation(pool.getRotation()).setBoundingBox(box);
        var template = level.getStructureManager().getOrCreate(single.getTemplateLocation());
        for (var cell : template.filterBlocks(pool.getPosition(), settings, Blocks.AIR)) {
          BlockState state = level.getBlockState(cell.pos());
          if (state.isAir()) continue;
          boolean grown = state.is(BlockTags.LEAVES) && !(state.hasProperty(LeavesBlock.PERSISTENT) && state.getValue(LeavesBlock.PERSISTENT)) || state.is(BlockTags.LOGS)
              || state.is(Blocks.VINE) || state.is(Blocks.BROWN_MUSHROOM_BLOCK) || state.is(Blocks.RED_MUSHROOM_BLOCK) || state.is(Blocks.MUSHROOM_STEM);
          if (grown) level.setBlock(cell.pos(), Blocks.AIR.defaultBlockState(), 2 | 16);
        }
      }
    }
  }
}
