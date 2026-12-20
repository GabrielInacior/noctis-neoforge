package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import java.util.function.UnaryOperator;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.grower.TreeGrower;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.block.state.properties.WoodType;
import net.minecraft.world.level.levelgen.feature.ConfiguredFeature;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Blocks and materials that exist only in the Limiar, the twilight borderland (docs/LIMIAR.md). The arrays below are the
 * contract for tools/limiar_blocks.py (textures, models, loot, recipes, tags, names) and tools/limiar_world.py (worldgen).
 * Gehena has its own blocks in {@link Flora}; nothing here is a recolour of them: the Limiar is stone, wood, glass and silver.
 */
final class Limiar {
  /** Surface and bed: turf with a grass-like top, its soil, loose gravel and mirror-bright sand. */
  static final String[] GROUND = {"twilight_sod", "gloam_loam", "pale_gravel", "mirror_sand", "silver_turf", "heather_turf", "silverwood_duff", "gloam_peat"};
  /** Gloamstone and its masonry. Natural gloamstone drops cobbled gloamstone, like stone does. */
  static final String[] STONE = {"gloamstone", "cobbled_gloamstone", "polished_gloamstone", "gloamstone_bricks", "chiseled_gloamstone"};
  /** Stairs, slabs and walls: base block of each. */
  static final String[][] SHAPES = {
    {"cobbled_gloamstone", "stairs", "slab", "wall"},
    {"polished_gloamstone", "stairs", "slab"},
    {"gloamstone_bricks", "stairs", "slab", "wall"}
  };
  /** Ghostwood: the pale silver-blue timber of the Silverwood and the marshes. */
  static final String WOOD = "ghostwood";
  /** Plants, one cross model each. Light level in {@link #PLANT_LIGHT}. */
  static final String[] PLANTS = {"silverbloom", "wisp_reed", "spirit_lantern", "glow_caps"};
  static final int[] PLANT_LIGHT = {3, 2, 12, 9};
  /** Thin ground cover. */
  static final String MOSS = "mist_moss";
  /** Mirror glass, its pane, the standing monolith and the lamp. */
  static final String GLASS = "mirror_glass", PANE = "mirror_glass_pane", MONOLITH = "mirror_monolith", LAMP = "spirit_lamp";
  /** Ores and what they drop. */
  static final String[] ORES = {"spirit_quartz_ore", "mirror_silver_ore"};
  static final String[] ORE_ITEMS = {"spirit_quartz", "mirror_silver"};
  /** Dropped by spirits; ingredient of the mirror rites. */
  static final String PEARL = "spirit_pearl";
  static final int[] SAND_DUST = {0xcfd6e6, 0xa9b0c0};

  static final ResourceKey<ConfiguredFeature<?, ?>> TREE =
      ResourceKey.create(Registries.CONFIGURED_FEATURE, Identifier.fromNamespaceAndPath("noctis", "limiar/ghostwood_tree"));

  static void init() {
    // ---- ground
    reg("twilight_sod", Block::new, p -> p.mapColor(MapColor.COLOR_LIGHT_BLUE).strength(.6f).sound(SoundType.GRASS));
    // one turf per landscape: the Shrine Downs keep the sod, each other biome has its own ground (docs/LIMIAR.md)
    reg("silver_turf", Block::new, p -> p.mapColor(MapColor.SNOW).strength(.6f).sound(SoundType.GRASS));
    reg("heather_turf", Block::new, p -> p.mapColor(MapColor.COLOR_PURPLE).strength(.6f).sound(SoundType.GRASS));
    reg("silverwood_duff", Block::new, p -> p.mapColor(MapColor.WARPED_WART_BLOCK).strength(.6f).sound(SoundType.ROOTED_DIRT));
    reg("gloam_peat", Block::new, p -> p.mapColor(MapColor.COLOR_BLACK).strength(.5f).sound(SoundType.MUD));
    reg("gloam_loam", Block::new, p -> p.mapColor(MapColor.TERRACOTTA_BLUE).strength(.5f).sound(SoundType.ROOTED_DIRT));
    reg("pale_gravel", p -> new ColoredFallingBlock(new net.minecraft.util.ColorRGBA(SAND_DUST[1]), p),
        p -> p.mapColor(MapColor.COLOR_LIGHT_GRAY).strength(.6f).sound(SoundType.GRAVEL));
    reg("mirror_sand", p -> new ColoredFallingBlock(new net.minecraft.util.ColorRGBA(SAND_DUST[0]), p),
        p -> p.mapColor(MapColor.SNOW).strength(.5f).sound(SoundType.SAND));
    // ---- stone
    UnaryOperator<BlockBehaviour.Properties> stone = p -> p.mapColor(MapColor.COLOR_BLUE).strength(1.5f, 6).requiresCorrectToolForDrops().sound(SoundType.STONE);
    for (String s : STONE) reg(s, Block::new, stone);
    for (String[] row : SHAPES)
      for (int i = 1; i < row.length; i++) {
        String base = row[0];
        switch (row[i]) {
          case "stairs" -> reg(base + "_stairs", p -> new StairBlock(Flora.block(base).defaultBlockState(), p), stone);
          case "slab" -> reg(base + "_slab", SlabBlock::new, stone);
          default -> reg(base + "_wall", WallBlock::new, p -> stone.apply(p).forceSolidOn());
        }
      }
    // ---- ghostwood
    UnaryOperator<BlockBehaviour.Properties> wood = p -> p.mapColor(MapColor.COLOR_LIGHT_GRAY).strength(2).sound(SoundType.WOOD);
    reg(WOOD + "_log", RotatedPillarBlock::new, wood);
    reg("stripped_" + WOOD + "_log", RotatedPillarBlock::new, wood);
    reg(WOOD + "_planks", Block::new, wood);
    reg(WOOD + "_stairs", p -> new StairBlock(Flora.block(WOOD + "_planks").defaultBlockState(), p), wood);
    reg(WOOD + "_slab", SlabBlock::new, wood);
    reg(WOOD + "_fence", FenceBlock::new, wood);
    reg(WOOD + "_fence_gate", p -> new FenceGateBlock(WoodType.OAK, p), p -> wood.apply(p).forceSolidOn());
    reg(WOOD + "_door", p -> new DoorBlock(BlockSetType.OAK, p), p -> p.strength(3).sound(SoundType.WOOD).noOcclusion().pushReaction(PushReaction.DESTROY));
    reg(WOOD + "_trapdoor", p -> new TrapDoorBlock(BlockSetType.OAK, p), p -> p.strength(3).sound(SoundType.WOOD).noOcclusion().isValidSpawn((st, l, q, e) -> false));
    reg(WOOD + "_button", p -> new ButtonBlock(BlockSetType.OAK, 30, p), p -> p.noCollision().strength(.5f).pushReaction(PushReaction.DESTROY));
    reg(WOOD + "_pressure_plate", p -> new PressurePlateBlock(BlockSetType.OAK, p), p -> p.forceSolidOn().noCollision().strength(.5f).pushReaction(PushReaction.DESTROY));
    reg(WOOD + "_leaves", p -> new UntintedParticleLeavesBlock(.01f, ParticleTypes.GLOW, p),
        p -> p.mapColor(MapColor.COLOR_LIGHT_BLUE).strength(.2f).randomTicks().sound(SoundType.GRASS).noOcclusion()
            .isSuffocating((s, l, q) -> false).isViewBlocking((s, l, q) -> false).lightLevel(s -> 2));
    reg(WOOD + "_sapling", p -> new SaplingBlock(new TreeGrower("ghostwood", Optional.empty(), Optional.of(TREE), Optional.empty()), p),
        p -> p.noCollision().randomTicks().instabreak().sound(SoundType.GRASS).pushReaction(PushReaction.DESTROY));
    // ---- plants
    for (int i = 0; i < PLANTS.length; i++) {
      int light = PLANT_LIGHT[i];
      reg(PLANTS[i], Flora.Plant::new, p -> p.noCollision().instabreak().sound(SoundType.GRASS).offsetType(BlockBehaviour.OffsetType.XZ)
          .lightLevel(s -> light).pushReaction(PushReaction.DESTROY));
    }
    // ---- the forests (tools/limiar_forest.py): the dark bark of the Elder trees, the moon fern and the hanging moon vine
    reg("elderwood_log", RotatedPillarBlock::new, p -> p.mapColor(MapColor.COLOR_BROWN).strength(2.4f).sound(SoundType.WOOD));
    reg("moon_fern", Flora.Plant::new, p -> p.noCollision().instabreak().sound(SoundType.GRASS).offsetType(BlockBehaviour.OffsetType.XZ)
        .lightLevel(s -> 1).pushReaction(PushReaction.DESTROY));
    reg("moon_vine", Flora.Hanging::new, p -> p.noCollision().instabreak().sound(SoundType.CAVE_VINES).lightLevel(s -> 4).pushReaction(PushReaction.DESTROY));
    // ---- forest variety (tools/limiar_forest2.py): a leaf, a floor and a fungus for each of the five forests
    Object[][] leaves = {{"amberwood_leaves", ParticleTypes.FIREFLY, 3, MapColor.GOLD}, {"russet_leaves", ParticleTypes.WHITE_ASH, 0, MapColor.COLOR_ORANGE},
        {"silver_needles", ParticleTypes.SNOWFLAKE, 2, MapColor.SNOW}, {"duskleaf", ParticleTypes.PORTAL, 2, MapColor.COLOR_PURPLE},
        {"plumleaf", ParticleTypes.PORTAL, 4, MapColor.COLOR_MAGENTA}, {"thornleaf", ParticleTypes.CRIMSON_SPORE, 1, MapColor.CRIMSON_NYLIUM},
        {"mistleaf", ParticleTypes.WHITE_ASH, 2, MapColor.COLOR_LIGHT_GRAY}};
    for (Object[] lf : leaves) {
      var particle = (net.minecraft.core.particles.ParticleOptions) lf[1];
      int light = (Integer) lf[2];
      var color = (MapColor) lf[3];
      reg((String) lf[0], p -> new UntintedParticleLeavesBlock(.012f, particle, p),
          p -> p.mapColor(color).strength(.2f).randomTicks().sound(SoundType.GRASS).noOcclusion()
              .isSuffocating((s, l, q) -> false).isViewBlocking((s, l, q) -> false).lightLevel(s -> light));
    }
    for (String g : new String[] {"elder_litter", "needle_mat", "root_mat", "thorn_litter", "mist_turf", "deep_moss"})
      reg(g, Block::new, p -> p.mapColor(MapColor.COLOR_BROWN).strength(.6f).sound(g.equals("deep_moss") ? SoundType.MOSS : g.equals("root_mat") ? SoundType.ROOTED_DIRT : SoundType.GRASS));
    reg("fungus_stalk", Block::new, p -> p.mapColor(MapColor.TERRACOTTA_WHITE).strength(.6f).sound(SoundType.STEM));
    Object[][] caps = {{"cap_dusk", 9, MapColor.COLOR_PURPLE}, {"cap_ember", 0, MapColor.COLOR_RED}, {"cap_pale", 10, MapColor.COLOR_LIGHT_BLUE}, {"cap_amber", 8, MapColor.GOLD}};
    for (Object[] cp : caps) {
      int light = (Integer) cp[1];
      var color = (MapColor) cp[2];
      reg((String) cp[0], Block::new, p -> p.mapColor(color).strength(.6f).sound(SoundType.FUNGUS).lightLevel(s -> light));
    }
    reg("hang_moss", Flora.Hanging::new, p -> p.noCollision().instabreak().sound(SoundType.MOSS).lightLevel(s -> 0).pushReaction(PushReaction.DESTROY));
    // ---- the caves (tools/limiar_caves_blocks.py): a wall of roots, a wall of limestone, a hanging silver root, a bundle of moon crystals and a block of them
    reg("rooted_loam", Block::new, p -> p.mapColor(MapColor.TERRACOTTA_BLUE).strength(.6f).sound(SoundType.ROOTED_DIRT));
    reg("moonlime", Block::new, p -> p.mapColor(MapColor.TERRACOTTA_WHITE).strength(1.3f, 5).requiresCorrectToolForDrops().sound(SoundType.CALCITE));
    reg("silver_root", Flora.Hanging::new, p -> p.noCollision().instabreak().sound(SoundType.HANGING_ROOTS).lightLevel(s -> 8).pushReaction(PushReaction.DESTROY));
    reg("moon_crystal_block", Block::new, p -> p.mapColor(MapColor.COLOR_PURPLE).strength(1.5f).requiresCorrectToolForDrops().sound(SoundType.AMETHYST).lightLevel(s -> 8));
    reg("moon_crystal", q -> new AmethystClusterBlock(7, 3, q), p -> p.mapColor(MapColor.COLOR_PURPLE).strength(1.5f).noOcclusion().sound(SoundType.AMETHYST_CLUSTER)
        .lightLevel(s -> 9).pushReaction(PushReaction.DESTROY));
    reg(MOSS, CarpetBlock::new, p -> p.mapColor(MapColor.COLOR_LIGHT_BLUE).strength(.1f).noOcclusion().sound(SoundType.MOSS_CARPET).pushReaction(PushReaction.DESTROY));
    // ---- glass, monolith, lamp
    reg(GLASS, TransparentBlock::new, p -> p.strength(.4f).sound(SoundType.GLASS).noOcclusion().isValidSpawn((s, l, q, e) -> false)
        .isRedstoneConductor((s, l, q) -> false).isSuffocating((s, l, q) -> false).isViewBlocking((s, l, q) -> false));
    reg(PANE, IronBarsBlock::new, p -> p.strength(.4f).sound(SoundType.GLASS).noOcclusion());
    reg(MONOLITH, Monolith::new, p -> p.mapColor(MapColor.COLOR_LIGHT_BLUE).strength(2.5f, 8).requiresCorrectToolForDrops().sound(SoundType.AMETHYST)
        .noOcclusion().lightLevel(s -> 5));
    reg(LAMP, Block::new, p -> p.mapColor(MapColor.COLOR_LIGHT_BLUE).strength(.4f).sound(SoundType.GLASS).lightLevel(s -> 15));
    // ---- ores and materials
    for (int i = 0; i < ORES.length; i++) {
      var xp = net.minecraft.util.valueproviders.UniformInt.of(i == 0 ? 1 : 0, i == 0 ? 4 : 2);
      reg(ORES[i], p -> new DropExperienceBlock(xp, p), p -> p.mapColor(MapColor.COLOR_BLUE).strength(3, 3).requiresCorrectToolForDrops().sound(SoundType.STONE)
          .lightLevel(s -> 3));
      String item = ORE_ITEMS[i];
      Foundry.items.put(item, ITEMS.registerSimpleItem(item, p -> p));
    }
    Foundry.items.put(PEARL, ITEMS.registerSimpleItem(PEARL, p -> p));
  }

  private static void reg(String id, java.util.function.Function<BlockBehaviour.Properties, ? extends Block> f, UnaryOperator<BlockBehaviour.Properties> p) {
    Flora.reg(id, f, p);
  }

  /** A standing mirror: a slim stele with a polished face. The face looks the way the block faces. */
  static class Monolith extends HorizontalDirectionalBlock {
    static final com.mojang.serialization.MapCodec<Monolith> CODEC =
        com.mojang.serialization.MapCodec.unit(() -> { throw new UnsupportedOperationException(); });
    static final Map<Direction, VoxelShape> SHAPES = new EnumMap<>(Direction.class);

    static {
      SHAPES.put(Direction.NORTH, Block.box(2, 0, 5, 14, 16, 11));
      SHAPES.put(Direction.SOUTH, Block.box(2, 0, 5, 14, 16, 11));
      SHAPES.put(Direction.WEST, Block.box(5, 0, 2, 11, 16, 14));
      SHAPES.put(Direction.EAST, Block.box(5, 0, 2, 11, 16, 14));
    }

    Monolith(BlockBehaviour.Properties p) {
      super(p);
      registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected com.mojang.serialization.MapCodec<? extends HorizontalDirectionalBlock> codec() {
      return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(net.minecraft.world.item.context.BlockPlaceContext c) {
      return defaultBlockState().setValue(FACING, c.getHorizontalDirection().getOpposite());
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPES.get(s.getValue(FACING));
    }
  }
}
