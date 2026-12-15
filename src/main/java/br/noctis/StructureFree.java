package br.noctis;

import com.mojang.serialization.MapCodec;
import java.util.stream.Stream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.levelgen.placement.PlacementContext;
import net.minecraft.world.level.levelgen.placement.PlacementModifier;
import net.minecraft.world.level.levelgen.placement.PlacementModifierType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Placement filter {@code noctis:outside_structure}: a surface feature (a tree, a wonder, a
 * spire) is skipped in any chunk that a structure's bounding box touches, so cities and
 * fortresses are never overgrown or buried. Chunk structure references already say which
 * structures overlap a chunk by the time features run, and they live in the region the
 * feature is being placed in, so no other chunk has to be loaded.
 */
final class StructureFree extends PlacementModifier {
  static final MapCodec<StructureFree> CODEC = MapCodec.unit(new StructureFree());
  static final DeferredRegister<PlacementModifierType<?>> TYPES = DeferredRegister.create(Registries.PLACEMENT_MODIFIER_TYPE, "noctis");
  static final DeferredHolder<PlacementModifierType<?>, PlacementModifierType<StructureFree>> TYPE = TYPES.register("outside_structure", () -> () -> CODEC);

  static void init(IEventBus bus) {
    TYPES.register(bus);
  }

  @Override
  public Stream<BlockPos> getPositions(PlacementContext context, RandomSource random, BlockPos origin) {
    return context.getLevel().getChunk(origin).hasAnyStructureReferences() ? Stream.empty() : Stream.of(origin);
  }

  @Override
  public PlacementModifierType<?> type() {
    return TYPE.get();
  }
}
