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
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.block.state.properties.WoodType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.MapColor;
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

  // ---- Ground pass (0.3): Gehena carries no vanilla terrain. The arrays above keep their order.
  /** Turf with a grass-like top for the surface biomes; LOAMS[i] is the soil under SODS[i]. */
  static final String[] SODS = {"thorn_sod", "gravemoss_sod", "pale_sod", "glimmer_sod", "cinder_sod", "gore_sod"};
  static final String[] LOAMS = {"rose_loam", "grave_loam", "pale_loam", "silver_loam", "char_loam", "charnel_loam"};
  /** Loose ground that falls like sand or gravel; SAND_DUST holds the falling-dust colours. */
  static final String[] SANDS = {"blood_sand", "bone_sand", "ash_sand", "salt_sand", "dune_sand", "ember_gravel"};
  static final int[] SAND_DUST = {0x7a1420, 0xd8cfb4, 0x4a4444, 0xe4e0d8, 0xc89a4a, 0x3a2622};
  /** Snow and ice of the Glacier of Sorrow and the Frozen Catacombs. */
  static final String[] FROST = {"rime_snow_block", "rime_snow", "sorrow_ice", "packed_sorrow_ice", "wailing_ice"};
  /** Blood-stained ground of the pale biomes (tools/gehena_blood.py): the glacier, bone desert, dunes and lake shores are vampires' country too. */
  static final String[] BLOOD_GROUND = {"bloodrime", "frozen_blood", "stained_bone_sand", "rust_sand", "crimson_moss", "rust_sandstone", "stained_ivorite"};
  static final int[] BLOOD_DUST = {0, 0, 0x7e5a50, 0x7e3220, 0, 0, 0};
  /** Rock that replaces deepslate, obsidian, basalt, blackstone, magma, mud and mushroom stems. */
  static final String[] ROCKS = {
    "abyssal_slate", "cobbled_abyssal_slate", "gloomglass", "weeping_gloomglass", "ashen_basalt", "polished_ashen_basalt",
    "smooth_ashen_basalt", "nightstone", "polished_nightstone", "gilded_nightstone", "ember_magma", "blood_mud", "lumen_stem"
  };
  /** Solid glowing crystal, one per cave crystal. */
  static final String[] CRYSTAL_BLOCKS = {"vein_crystal_block", "pale_crystal_block", "rime_crystal_block", "ember_crystal_block", "void_crystal_block"};
  /** Flesh and bone: full blocks of the gore biomes and caves. */
  static final String[] FLESH = {"flesh_block", "veined_flesh", "pustule_block", "marrow_block", "skull_pile", "sinew_block", "bone_mass", "vertebra_block"};
  static final String[] GORE_PLANTS = {"flesh_growth", "eyestalk", "rib_bones", "skull_spike"};
  static final String[] GORE_VINES = {"sinew_vine"};
  static final String[] GORE_CLUSTERS = {"fang_cluster"};
  /** Thin ground cover: blood on the ground, scattered bones and whole skeletons. */
  static final String[] CARPETS = {"blood_splatter", "scattered_bones", "skeleton_remains"};
  /** One luminous plant for every biome that lacked one. */
  static final String[] GLOW_PLANTS = {"bloodbell", "wisp_lily", "marrowlight", "rime_bloom", "void_orchid", "salt_lantern", "clotbloom"};
  /** Rising spikes, the floor twins of SPIKES. */
  static final String[] STALAGMITES = {"blood_stalagmite", "bone_stalagmite", "ice_stalagmite", "obsidian_stalagmite", "flesh_stalagmite"};
  /** Vanilla resources in Gehena rock: DEEP_ORE_DROPS[i] (minecraft ids) drop from DEEP_ORES[i]. */
  static final String[] DEEP_ORES = {"abyssal_coal_ore", "abyssal_iron_ore", "abyssal_gold_ore", "abyssal_diamond_ore"};
  static final String[] DEEP_ORE_DROPS = {"coal", "raw_iron", "raw_gold", "diamond"};

  static void reg(String id, java.util.function.Function<BlockBehaviour.Properties, ? extends Block> f, UnaryOperator<BlockBehaviour.Properties> p) {
    var holder = Foundry.BLOCKS.registerBlock(id, f, p);
    Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
  }

  static Block block(String id) {
    return net.minecraft.core.registries.BuiltInRegistries.BLOCK.getValue(
        net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", id));
  }

  /** Every stone family that gets a brick wall, so Gehena masonry builds like vanilla stone. */
  static final String[] WALLED = {
    "rosestone", "gravemire", "ivorite", "bloodcoral_rock", "mirrorstone", "cinderslate", "spirestone",
    "rimeslate", "saltstone", "dunesandstone", "veinrock", "hollowstone", "catacomb_slate"
  };

  /**
   * The survival kit of each Gehena wood (fence, gate, door, trapdoor, button, pressure plate)
   * and a brick wall for each biome stone. Tags put the woods, stones, soils and sands into the
   * vanilla families, so crafting tables, sticks, chests, furnaces, stone tools and glass work
   * with what Gehena offers.
   */
  static void survival() {
    for (String w : WOODS) {
      UnaryOperator<BlockBehaviour.Properties> wood = p -> p.strength(2, 3).sound(SoundType.WOOD);
      reg(w + "_fence", FenceBlock::new, wood);
      reg(w + "_fence_gate", p -> new FenceGateBlock(WoodType.OAK, p), p -> p.strength(2, 3).sound(SoundType.WOOD).forceSolidOn());
      reg(w + "_door", p -> new DoorBlock(BlockSetType.OAK, p), p -> p.strength(3).sound(SoundType.WOOD).noOcclusion().pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY));
      reg(w + "_trapdoor", p -> new TrapDoorBlock(BlockSetType.OAK, p), p -> p.strength(3).sound(SoundType.WOOD).noOcclusion().isValidSpawn((st, l, q, e) -> false));
      reg(w + "_button", p -> new ButtonBlock(BlockSetType.OAK, 30, p), p -> p.noCollision().strength(.5f).pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY));
      reg(w + "_pressure_plate", p -> new PressurePlateBlock(BlockSetType.OAK, p), p -> p.forceSolidOn().noCollision().strength(.5f).pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY));
    }
    for (String s : WALLED)
      reg(s + "_brick_wall", WallBlock::new, p -> p.strength(1.8f, 6).requiresCorrectToolForDrops().sound(SoundType.DEEPSLATE_BRICKS).forceSolidOn());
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
    survival();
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
    ground();
  }

  static final net.minecraft.world.level.material.PushReaction DESTROY = net.minecraft.world.level.material.PushReaction.DESTROY;

  static final SoundType FLESH_STEP = steps("footstep.flesh", SoundType.SCULK), BONE_STEP = steps("footstep.bone", SoundType.BONE_BLOCK),
      ASH_STEP = steps("footstep.ash", SoundType.SOUL_SAND), ICE_STEP = steps("footstep.glass", SoundType.GLASS);

  /** A vanilla sound type with one of our footsteps. */
  static SoundType steps(String id, SoundType base) {
    return new net.neoforged.neoforge.common.util.DeferredSoundType(1, 1, base::getBreakSound, () -> Sounds.get(id), base::getPlaceSound, base::getHitSound, base::getFallSound);
  }

  /** The ground pass: soils, sands, frost, rock, crystal blocks, flesh and bone, gore dressing, glowing plants and ores. */
  static void ground() {
    for (int i = 0; i < SODS.length; i++) {
      String id = SODS[i];
      boolean gore = id.startsWith("gore"), glow = id.startsWith("glimmer") || id.startsWith("cinder");
      MapColor c = new MapColor[] {MapColor.CRIMSON_NYLIUM, MapColor.COLOR_GRAY, MapColor.TERRACOTTA_WHITE, MapColor.COLOR_LIGHT_BLUE, MapColor.COLOR_BLACK, MapColor.CRIMSON_HYPHAE}[i];
      reg(id, Block::new, p -> p.mapColor(c).strength(.6f).sound(gore ? FLESH_STEP : SoundType.GRASS).lightLevel(s -> glow ? 3 : 0));
    }
    for (int i = 0; i < LOAMS.length; i++) {
      MapColor c = new MapColor[] {MapColor.TERRACOTTA_RED, MapColor.TERRACOTTA_BLACK, MapColor.TERRACOTTA_LIGHT_GRAY, MapColor.TERRACOTTA_CYAN, MapColor.TERRACOTTA_GRAY, MapColor.TERRACOTTA_BROWN}[i];
      reg(LOAMS[i], Block::new, p -> p.mapColor(c).strength(.5f).sound(SoundType.ROOTED_DIRT));
    }
    for (int i = 0; i < SANDS.length; i++) {
      var dust = new net.minecraft.util.ColorRGBA(SAND_DUST[i]);
      boolean gravel = SANDS[i].endsWith("gravel"), ash = SANDS[i].startsWith("ash");
      MapColor c = new MapColor[] {MapColor.COLOR_RED, MapColor.SAND, MapColor.COLOR_GRAY, MapColor.SNOW, MapColor.COLOR_ORANGE, MapColor.COLOR_BLACK}[i];
      reg(SANDS[i], p -> new ColoredFallingBlock(dust, p), p -> p.mapColor(c).strength(gravel ? .6f : .5f)
          .sound(gravel ? SoundType.GRAVEL : ash ? ASH_STEP : SoundType.SAND));
    }
    for (int i = 0; i < BLOOD_GROUND.length; i++) {
      String id = BLOOD_GROUND[i];
      switch (id) {
        case "stained_bone_sand", "rust_sand" -> {
          var dust = new net.minecraft.util.ColorRGBA(BLOOD_DUST[i]);
          reg(id, p -> new ColoredFallingBlock(dust, p), p -> p.mapColor(id.startsWith("rust") ? MapColor.COLOR_RED : MapColor.TERRACOTTA_PINK).strength(.5f).sound(SoundType.SAND));
        }
        case "bloodrime" -> reg(id, Block::new, p -> p.mapColor(MapColor.TERRACOTTA_PINK).strength(.2f).sound(SoundType.SNOW));
        case "frozen_blood" -> reg(id, Block::new, p -> p.mapColor(MapColor.CRIMSON_NYLIUM).friction(.98f).strength(.5f).sound(ICE_STEP));
        case "crimson_moss" -> reg(id, Block::new, p -> p.mapColor(MapColor.CRIMSON_NYLIUM).strength(.1f).sound(SoundType.MOSS));
        case "rust_sandstone", "stained_ivorite" -> reg(id, Block::new, p -> p.mapColor(MapColor.TERRACOTTA_RED).strength(.8f).requiresCorrectToolForDrops().sound(SoundType.STONE));
        default -> throw new IllegalStateException(id);
      }
    }
    reg("rime_snow_block", Block::new, p -> p.mapColor(MapColor.SNOW).strength(.2f).sound(SoundType.SNOW));
    reg("rime_snow", SnowLayerBlock::new, p -> p.mapColor(MapColor.SNOW).replaceable().forceSolidOff().randomTicks().strength(.1f)
        .sound(SoundType.SNOW).isViewBlocking((s, l, q) -> s.getValue(SnowLayerBlock.LAYERS) >= 8).pushReaction(DESTROY));
    reg("sorrow_ice", HalfTransparentBlock::new, p -> p.mapColor(MapColor.ICE).friction(.98f).strength(.5f).sound(ICE_STEP).noOcclusion()
        .isRedstoneConductor((s, l, q) -> false).isValidSpawn((s, l, q, e) -> false));
    reg("packed_sorrow_ice", Block::new, p -> p.mapColor(MapColor.ICE).friction(.98f).strength(.5f).sound(ICE_STEP));
    reg("wailing_ice", Block::new, p -> p.mapColor(MapColor.COLOR_PURPLE).friction(.989f).strength(2.8f).sound(ICE_STEP).lightLevel(s -> 4));
    for (String id : ROCKS) {
      switch (id) {
        case "abyssal_slate" -> reg(id, RotatedPillarBlock::new, p -> p.mapColor(MapColor.DEEPSLATE).strength(3, 6).requiresCorrectToolForDrops().sound(SoundType.DEEPSLATE));
        case "cobbled_abyssal_slate" -> reg(id, Block::new, p -> p.mapColor(MapColor.DEEPSLATE).strength(3.5f, 6).requiresCorrectToolForDrops().sound(SoundType.DEEPSLATE));
        case "gloomglass" -> reg(id, Block::new, p -> p.mapColor(MapColor.COLOR_BLACK).strength(50, 1200).requiresCorrectToolForDrops().sound(SoundType.STONE));
        case "weeping_gloomglass" -> reg(id, Block::new, p -> p.mapColor(MapColor.COLOR_BLACK).strength(50, 1200).requiresCorrectToolForDrops().sound(SoundType.STONE).lightLevel(s -> 10));
        case "ashen_basalt", "polished_ashen_basalt" -> reg(id, RotatedPillarBlock::new, p -> p.mapColor(MapColor.COLOR_GRAY).strength(1.25f, 4.2f).requiresCorrectToolForDrops().sound(SoundType.BASALT));
        case "smooth_ashen_basalt" -> reg(id, Block::new, p -> p.mapColor(MapColor.COLOR_GRAY).strength(1.25f, 4.2f).requiresCorrectToolForDrops().sound(SoundType.BASALT));
        case "nightstone", "polished_nightstone" -> reg(id, Block::new, p -> p.mapColor(MapColor.COLOR_BLACK).strength(1.5f, 6).requiresCorrectToolForDrops().sound(SoundType.STONE));
        case "gilded_nightstone" -> reg(id, Block::new, p -> p.mapColor(MapColor.COLOR_BLACK).strength(1.5f, 6).requiresCorrectToolForDrops().sound(SoundType.GILDED_BLACKSTONE));
        case "ember_magma" -> reg(id, MagmaBlock::new, p -> p.mapColor(MapColor.NETHER).strength(.5f).requiresCorrectToolForDrops().lightLevel(s -> 4)
            .isValidSpawn((s, l, q, e) -> e.fireImmune()).emissiveRendering((s, l, q) -> true));
        case "blood_mud" -> reg(id, MudBlock::new, p -> p.mapColor(MapColor.TERRACOTTA_RED).strength(.5f).sound(SoundType.MUD)
            .isValidSpawn((s, l, q, e) -> true).isRedstoneConductor((s, l, q) -> true).isViewBlocking((s, l, q) -> true).isSuffocating((s, l, q) -> true));
        case "lumen_stem" -> reg(id, RotatedPillarBlock::new, p -> p.mapColor(MapColor.WOOL).strength(.2f).sound(SoundType.STEM).lightLevel(s -> 6));
        default -> throw new IllegalStateException(id);
      }
    }
    for (String id : CRYSTAL_BLOCKS)
      reg(id, Block::new, p -> p.mapColor(MapColor.COLOR_PURPLE).strength(1.5f).requiresCorrectToolForDrops().sound(SoundType.AMETHYST).lightLevel(s -> 10));
    for (String id : FLESH) {
      boolean bone = id.startsWith("bone") || id.startsWith("vertebra") || id.startsWith("skull") || id.startsWith("marrow");
      int light = id.equals("pustule_block") ? 13 : id.equals("veined_flesh") ? 5 : id.equals("marrow_block") ? 3 : 0;
      UnaryOperator<BlockBehaviour.Properties> props = p -> (bone ? p.mapColor(MapColor.SAND).strength(2).requiresCorrectToolForDrops().sound(BONE_STEP)
          : p.mapColor(MapColor.CRIMSON_HYPHAE).strength(.8f).sound(id.equals("pustule_block") ? SoundType.SHROOMLIGHT : FLESH_STEP)).lightLevel(s -> light);
      reg(id, id.equals("sinew_block") || id.equals("bone_mass") || id.equals("vertebra_block") ? RotatedPillarBlock::new : Block::new, props);
    }
    for (String id : GORE_PLANTS) {
      boolean bone = id.startsWith("rib") || id.startsWith("skull");
      reg(id, Plant::new, p -> p.noCollision().strength(bone ? .4f : 0).sound(bone ? SoundType.BONE_BLOCK : SoundType.SCULK).offsetType(BlockBehaviour.OffsetType.XZ)
          .lightLevel(s -> id.equals("eyestalk") ? 10 : 0).pushReaction(DESTROY));
    }
    for (String id : GORE_VINES)
      reg(id, Hanging::new, p -> p.noCollision().instabreak().sound(SoundType.SCULK_VEIN).lightLevel(s -> 4).pushReaction(DESTROY));
    for (String id : GORE_CLUSTERS)
      reg(id, q -> new AmethystClusterBlock(7, 3, q), p -> p.strength(1.5f).noOcclusion().sound(SoundType.BONE_BLOCK).pushReaction(DESTROY));
    for (String id : CARPETS)
      reg(id, CarpetBlock::new, p -> p.mapColor(id.startsWith("blood") ? MapColor.COLOR_RED : MapColor.SAND).strength(.1f).noOcclusion()
          .sound(id.startsWith("blood") ? SoundType.HONEY_BLOCK : SoundType.BONE_BLOCK).pushReaction(DESTROY));
    for (String id : GLOW_PLANTS)
      reg(id, Plant::new, p -> p.noCollision().instabreak().sound(SoundType.GRASS).offsetType(BlockBehaviour.OffsetType.XZ)
          .lightLevel(s -> id.equals("clotbloom") || id.equals("marrowlight") ? 9 : 11).pushReaction(DESTROY));
    for (String id : STALAGMITES)
      reg(id, Rooted::new, p -> p.strength(1.2f).noOcclusion().sound(id.startsWith("ice") ? SoundType.GLASS : id.startsWith("flesh") ? SoundType.SCULK
          : id.startsWith("bone") ? SoundType.BONE_BLOCK : SoundType.POINTED_DRIPSTONE).lightLevel(s -> id.startsWith("blood") ? 5 : 0).pushReaction(DESTROY));
    int[][] xp = {{0, 2}, {0, 0}, {0, 0}, {3, 7}};
    for (int i = 0; i < DEEP_ORES.length; i++) {
      var drops = net.minecraft.util.valueproviders.UniformInt.of(xp[i][0], xp[i][1]);
      reg(DEEP_ORES[i], p -> new DropExperienceBlock(drops, p), p -> p.mapColor(MapColor.DEEPSLATE).strength(4.5f, 3).requiresCorrectToolForDrops().sound(SoundType.DEEPSLATE));
    }
  }

  /** A spike that rises from the block below: stalagmites. */
  static class Rooted extends Hanging {
    Rooted(BlockBehaviour.Properties p) {
      super(p);
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
      var below = level.getBlockState(pos.below());
      return below.is(this) || below.isFaceSturdy(level, pos.below(), Direction.UP);
    }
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
