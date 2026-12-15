package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import java.util.function.UnaryOperator;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Blocks that exist only in Gehena. Every biome has its own stone and masonry, every forest its
 * own wood, and the caves their own glowing growths, hanging vines and stalactites. The
 * tables below are the contract for tools/flora.py (art, models, loot, recipes, worldgen).
 */
final class Flora {
  /** Wood kits: log, stripped log, planks, leaves, stairs, slab, door-less fence-less on purpose. */
  static final String[] WOODS = {"thornwood", "mournwood", "bonewood", "glasswillow", "cinderwood", "frostpine", "dunecypress"};
  /** Stone kits per biome: natural stone, bricks, stairs and slab of the bricks. */
  static final String[] STONES = {
    "rosestone", "gravemire", "ivorite", "bloodcoral_rock", "mirrorstone", "cinderslate", "spirestone",
    "rimeslate", "saltstone", "dunesandstone", "veinrock", "hollowstone", "catacomb_slate"
  };
  /** Ground plants (cross models): one or two per biome. */
  static final String[] PLANTS = {
    "thorn_bramble", "crimson_fern", "mourning_lily", "gravecap", "bone_reed", "pale_thistle",
    "veinkelp_tuft", "mirror_lotus", "ember_bloom", "ash_fern", "spire_thorn", "frost_lichen",
    "salt_crust_flower", "penitent_sage", "dune_candle"
  };
  /** Hanging plants that grow down from ceilings and leaves. */
  static final String[] VINES = {"grave_moss", "blood_vine", "rime_icicle_vine", "ghostroot"};
  /** Glowing cave growths (amethyst-cluster shape, light 9-14). */
  static final String[] CRYSTALS = {"vein_crystal", "pale_crystal", "rime_crystal", "ember_crystal", "void_crystal"};
  /** Stalactites: pointed hanging spikes with no fall damage logic, decoration only. */
  static final String[] SPIKES = {"blood_stalactite", "bone_stalactite", "ice_stalactite", "obsidian_stalactite"};
  /** Unique ores of Gehena. */
  static final String[] ORES = {"hemolite_ore", "umbral_quartz_ore"};
  static final String[] ORE_ITEMS = {"hemolite", "umbral_quartz"};
  /** Glowing blocks: biome light sources. */
  static final String[] LIGHTS = {"thornglow_bulb", "lantern_fungus", "frost_lamp_shroom", "ember_coal_block", "spiritwisp_block"};

  static void reg(String id, java.util.function.Function<BlockBehaviour.Properties, ? extends Block> f, UnaryOperator<BlockBehaviour.Properties> p) {
    var holder = Foundry.BLOCKS.registerBlock(id, f, p);
    Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
  }

  static Block block(String id) {
    return net.minecraft.core.registries.BuiltInRegistries.BLOCK.getValue(
        net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", id));
  }

  static void init() {
    for (String w : WOODS) {
      boolean ice = w.equals("frostpine"), glow = w.equals("cinderwood") || w.equals("glasswillow");
      UnaryOperator<BlockBehaviour.Properties> wood = p -> p.strength(2).sound(SoundType.WOOD).lightLevel(s -> glow ? 3 : 0);
      reg(w + "_log", RotatedPillarBlock::new, wood);
      reg("stripped_" + w + "_log", RotatedPillarBlock::new, wood);
      reg(w + "_planks", Block::new, wood);
      reg(w + "_leaves", p -> new UntintedParticleLeavesBlock(.02f, ice ? ParticleTypes.SNOWFLAKE : w.equals("cinderwood") ? ParticleTypes.WHITE_ASH : ParticleTypes.CRIMSON_SPORE, p),
          p -> p.strength(.2f).randomTicks().sound(SoundType.GRASS).noOcclusion().isSuffocating((s, l, q) -> false).isViewBlocking((s, l, q) -> false).lightLevel(s -> w.equals("glasswillow") ? 6 : 0));
      reg(w + "_stairs", p -> new StairBlock(block(w + "_planks").defaultBlockState(), p), wood);
      reg(w + "_slab", SlabBlock::new, wood);
    }
    for (String s : STONES) {
      boolean coral = s.startsWith("bloodcoral"), vein = s.startsWith("vein");
      UnaryOperator<BlockBehaviour.Properties> stone = p -> p.strength(1.8f, 6).requiresCorrectToolForDrops().lightLevel(x -> vein ? 4 : 0).sound(coral ? SoundType.CORAL_BLOCK : SoundType.DEEPSLATE);
      reg(s, Block::new, stone);
      reg(s + "_bricks", Block::new, stone);
      reg(s + "_brick_stairs", p -> new StairBlock(block(s + "_bricks").defaultBlockState(), p), stone);
      reg(s + "_brick_slab", SlabBlock::new, stone);
    }
    for (String id : PLANTS)
      reg(id, Plant::new, p -> p.noCollision().instabreak().sound(SoundType.GRASS).offsetType(BlockBehaviour.OffsetType.XZ)
          .lightLevel(s -> id.equals("ember_bloom") || id.equals("mirror_lotus") || id.equals("dune_candle") ? 8 : id.equals("gravecap") ? 5 : 0)
          .pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY));
    for (String id : VINES)
      reg(id, Hanging::new, p -> p.noCollision().instabreak().sound(SoundType.CAVE_VINES).lightLevel(s -> id.equals("ghostroot") || id.equals("blood_vine") ? 7 : 0)
          .pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY));
    for (String id : SPIKES)
      reg(id, Hanging::new, p -> p.strength(1.2f).noOcclusion().sound(id.startsWith("ice") ? SoundType.GLASS : SoundType.POINTED_DRIPSTONE)
          .lightLevel(s -> id.startsWith("blood") ? 5 : 0).pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY));
    for (String id : CRYSTALS)
      reg(id, p -> new AmethystClusterBlock(7, 3, p), p -> p.strength(1.5f).noOcclusion().sound(SoundType.AMETHYST_CLUSTER).lightLevel(s -> 12)
          .pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY));
    for (int i = 0; i < ORES.length; i++) {
      reg(ORES[i], Block::new, p -> p.strength(3.5f, 6).requiresCorrectToolForDrops().sound(SoundType.DEEPSLATE).lightLevel(s -> 5));
      String item = ORE_ITEMS[i];
      Foundry.items.put(item, ITEMS.registerSimpleItem(item, p -> p));
    }
    for (String id : LIGHTS)
      reg(id, Block::new, p -> p.strength(1).lightLevel(s -> 15).sound(id.contains("fungus") || id.contains("shroom") ? SoundType.SHROOMLIGHT : id.contains("coal") ? SoundType.STONE : SoundType.GLASS));
  }

  /** A small plant that sits on any solid ground block. */
  static class Plant extends Block {
    static final VoxelShape SHAPE = Block.box(2, 0, 2, 14, 13, 14);

    Plant(BlockBehaviour.Properties p) {
      super(p);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE.move(s.getOffset(p));
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
      return level.getBlockState(pos.below()).isFaceSturdy(level, pos.below(), Direction.UP);
    }

    @Override
    protected BlockState updateShape(BlockState s, LevelReader l, ScheduledTickAccess t, BlockPos p, Direction d, BlockPos o, BlockState os, RandomSource r) {
      return canSurvive(s, l, p) ? s : Blocks.AIR.defaultBlockState();
    }
  }

  /** Hangs from the block above: vines, roots and stalactites. */
  static class Hanging extends Block {
    static final VoxelShape SHAPE = Block.box(3, 0, 3, 13, 16, 13);

    Hanging(BlockBehaviour.Properties p) {
      super(p);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE;
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return net.minecraft.world.phys.shapes.Shapes.empty();
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
      var above = level.getBlockState(pos.above());
      return above.is(this) || above.isFaceSturdy(level, pos.above(), Direction.DOWN) || above.is(net.minecraft.tags.BlockTags.LEAVES);
    }

    @Override
    protected BlockState updateShape(BlockState s, LevelReader l, ScheduledTickAccess t, BlockPos p, Direction d, BlockPos o, BlockState os, RandomSource r) {
      return canSurvive(s, l, p) ? s : Blocks.AIR.defaultBlockState();
    }
  }
}
