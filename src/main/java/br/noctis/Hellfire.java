package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.InsideBlockEffectApplier;
import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.FlowingFluid;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.pathfinder.PathType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.SoundActions;
import net.neoforged.neoforge.fluids.BaseFlowingFluid;
import net.neoforged.neoforge.fluids.FluidType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/**
 * Hellfire: Gehena's own lava. It behaves like lava (it is in the lava fluid tag, burns and
 * hurts what falls in, lights the caves) but flows crimson and violet, so the deep places of
 * Gehena look like nowhere else.
 */
final class Hellfire {
  static final DeferredRegister<FluidType> TYPES = DeferredRegister.create(NeoForgeRegistries.Keys.FLUID_TYPES, "noctis");
  static final DeferredRegister<Fluid> FLUIDS = DeferredRegister.create(Registries.FLUID, "noctis");

  static final DeferredHolder<FluidType, FluidType> TYPE = TYPES.register("hellfire", () -> new FluidType(FluidType.Properties.create()
      .descriptionId("block.noctis.hellfire")
      .canSwim(false)
      .canDrown(false)
      .pathType(PathType.LAVA)
      .adjacentPathType(null)
      .sound(SoundActions.BUCKET_FILL, SoundEvents.BUCKET_FILL_LAVA)
      .sound(SoundActions.BUCKET_EMPTY, SoundEvents.BUCKET_EMPTY_LAVA)
      .lightLevel(15)
      .density(3000)
      .viscosity(6000)
      .temperature(1300)
      .motionScale(0.0023333333333333335D)));

  static DeferredHolder<Fluid, FlowingFluid> SOURCE, FLOWING;

  static BaseFlowingFluid.Properties properties() {
    return new BaseFlowingFluid.Properties(TYPE, SOURCE, FLOWING)
        .block(() -> (LiquidBlock) Flora.block("hellfire"))
        .bucket(() -> Foundry.item("hellfire_bucket"))
        .tickRate(30)
        .slopeFindDistance(2)
        .levelDecreasePerBlock(2)
        .explosionResistance(100);
  }

  static void init(IEventBus bus) {
    SOURCE = FLUIDS.register("hellfire", () -> new BaseFlowingFluid.Source(properties()));
    FLOWING = FLUIDS.register("flowing_hellfire", () -> new BaseFlowingFluid.Flowing(properties()));
    var block = Foundry.BLOCKS.registerBlock("hellfire", p -> new Block(SOURCE.get(), p), p -> p.mapColor(MapColor.COLOR_MAGENTA)
        .replaceable().noCollision().randomTicks().strength(100).lightLevel(s -> 15).pushReaction(PushReaction.DESTROY).noLootTable().liquid());
    Foundry.items.put("hellfire_bucket", ITEMS.registerItem("hellfire_bucket", p -> new BucketItem(SOURCE.get(), p), p -> p.craftRemainder(Items.BUCKET).stacksTo(1)));
    TYPES.register(bus);
    FLUIDS.register(bus);
    net.neoforged.neoforge.common.NeoForge.EVENT_BUS.addListener(Hellfire::convert);
  }

  /**
   * Gehena's deep lava (aquifers, carvers, springs and lakes, some of it hard-coded by the
   * generator) becomes hellfire the first time a chunk is generated. Sections without lava in
   * their palette are skipped, so the scan is cheap.
   */
  static void convert(net.neoforged.neoforge.event.level.ChunkEvent.Load e) {
    if (!e.isNewChunk() || !(e.getLevel() instanceof net.minecraft.server.level.ServerLevel l) || l.dimension() != Gehena.KEY) return;
    var chunk = e.getChunk();
    var still = Flora.block("hellfire").defaultBlockState();
    for (var section : chunk.getSections()) {
      if (section.hasOnlyAir() || !section.maybeHas(st -> st.is(net.minecraft.world.level.block.Blocks.LAVA))) continue;
      for (int y = 0; y < 16; y++)
        for (int z = 0; z < 16; z++)
          for (int x = 0; x < 16; x++) {
            var st = section.getBlockState(x, y, z);
            if (st.is(net.minecraft.world.level.block.Blocks.LAVA))
              section.setBlockState(x, y, z, still.setValue(LiquidBlock.LEVEL, st.getValue(LiquidBlock.LEVEL)), false);
          }
    }
    chunk.markUnsaved();
  }

  /** The liquid block: everything that touches hellfire burns as in lava. */
  static final class Block extends LiquidBlock {
    Block(FlowingFluid fluid, BlockBehaviour.Properties p) {
      super(fluid, p);
    }

    @Override
    protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity, InsideBlockEffectApplier effects, boolean precise) {
      super.entityInside(state, level, pos, entity, effects, precise);
      if (entity.fireImmune()) return;
      entity.lavaIgnite();
      entity.lavaHurt();
    }
  }
}
