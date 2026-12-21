package br.noctis;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.IntArrayTag;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessorType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Gives the item frames and paintings of a placed template the block position they save with. A template cannot carry it (it is where the piece
 * lands), and a frame read without one logs "Block-attached entity at invalid position: null" for each of them (docs/PERFORMANCE.md).
 */
final class FrameFix extends StructureProcessor {
  static final MapCodec<FrameFix> CODEC = MapCodec.unit(new FrameFix());
  private static final DeferredRegister<StructureProcessorType<?>> TYPES = DeferredRegister.create(Registries.STRUCTURE_PROCESSOR, "noctis");
  static final StructureProcessorType<FrameFix> TYPE = () -> CODEC;

  static void register(IEventBus bus) {
    TYPES.register("frame_fix", () -> TYPE);
    TYPES.register(bus);
  }

  @Override
  protected StructureProcessorType<?> getType() {
    return TYPE;
  }

  @Override
  public StructureTemplate.StructureEntityInfo processEntity(
      LevelReader level, BlockPos seed, StructureTemplate.StructureEntityInfo raw, StructureTemplate.StructureEntityInfo placed, StructurePlaceSettings settings, StructureTemplate template) {
    var id = placed.nbt.getStringOr("id", "");
    if (!id.equals("minecraft:item_frame") && !id.equals("minecraft:glow_item_frame") && !id.equals("minecraft:painting")) return placed;
    var nbt = placed.nbt.copy();
    var at = BlockPos.containing(placed.pos);
    nbt.put("block_pos", new IntArrayTag(new int[] {at.getX(), at.getY(), at.getZ()}));
    return new StructureTemplate.StructureEntityInfo(placed.pos, placed.blockPos, nbt);
  }
}
