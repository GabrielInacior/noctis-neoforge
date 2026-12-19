package br.noctis;

import com.mojang.serialization.MapCodec;
import java.util.Optional;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.structures.JigsawStructure;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Structure type {@code noctis:dry_jigsaw}: a jigsaw structure (same fields) that refuses to start where the ground under it is flooded, so a pack camp, a
 * wolf den or a hold never rises out of a lake. The test compares the world surface with the ocean floor under the middle of the chunk and four points
 * round it; any water column at all cancels the start (the placement then simply has no structure in that cell).
 */
final class DryJigsaw extends Structure {
  private static final int REACH = 11;
  static final MapCodec<DryJigsaw> CODEC = JigsawStructure.CODEC.xmap(DryJigsaw::new, d -> d.inner);
  static final DeferredRegister<StructureType<?>> TYPES = DeferredRegister.create(Registries.STRUCTURE_TYPE, "noctis");
  static final DeferredHolder<StructureType<?>, StructureType<DryJigsaw>> TYPE = TYPES.register("dry_jigsaw", () -> () -> CODEC);

  private final JigsawStructure inner;

  DryJigsaw(JigsawStructure inner) {
    super(inner.getModifiedStructureSettings());
    this.inner = inner;
  }

  static void init(IEventBus bus) {
    TYPES.register(bus);
  }

  @Override
  protected Optional<GenerationStub> findGenerationPoint(GenerationContext c) {
    int cx = c.chunkPos().getMiddleBlockX(), cz = c.chunkPos().getMiddleBlockZ();
    int[][] at = {{0, 0}, {REACH, 0}, {-REACH, 0}, {0, REACH}, {0, -REACH}};
    for (int[] d : at) {
      int top = c.chunkGenerator().getFirstOccupiedHeight(cx + d[0], cz + d[1], Heightmap.Types.WORLD_SURFACE_WG, c.heightAccessor(), c.randomState());
      int floor = c.chunkGenerator().getFirstOccupiedHeight(cx + d[0], cz + d[1], Heightmap.Types.OCEAN_FLOOR_WG, c.heightAccessor(), c.randomState());
      if (top > floor) return Optional.empty();
    }
    return inner.findGenerationPoint(c);
  }

  @Override
  public StructureType<?> type() {
    return TYPE.get();
  }
}
