package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.EntityTickEvent;

/**
 * Architecture and furniture for each clan. Every entry here has a recipe, a model and a texture
 * written by tools/decor.py. Kinds: CUBE full block, GLASS translucent block, PANE glass pane,
 * STAIRS/SLAB/WALL from a base block, and PROP a facing non-full block with an optional seat.
 */
final class Decor {
  enum Shape { CUBE, GLASS, PANE, STAIRS, SLAB, WALL, PROP }

  /** One registered block. box is the selection shape in pixels for props facing north. */
  record Piece(String id, int clan, Shape shape, int light, double seat, int[] box, String base) {}

  static final List<Piece> ALL = new ArrayList<>();
  static final Map<String, Block> BLOCK = new HashMap<>();

  static Piece cube(String id, int clan) {
    return add(new Piece(id, clan, Shape.CUBE, 0, 0, null, null));
  }

  static Piece prop(String id, int clan, int light, double seat, int... box) {
    return add(new Piece(id, clan, Shape.PROP, light, seat, box, null));
  }

  static Piece add(Piece p) {
    ALL.add(p);
    return p;
  }

  static {
    // Building blocks. Existing clan materials get stairs, slabs and walls below.
    cube("vesper_tracery", 1);
    cube("oxblood_velvet", 1);
    cube("rimewood_planks", 2);
    cube("rimewood_log", 2);
    cube("fur_block", 2);
    cube("sun_tiles", 3);
    cube("gilded_trim", 3);
    for (String glass : new String[] {"vesper", "frost", "dawn"}) {
      int clan = glass.equals("vesper") ? 1 : glass.equals("frost") ? 2 : 3;
      add(new Piece(glass + "_stained_glass", clan, Shape.GLASS, 0, 0, null, null));
      add(new Piece(glass + "_stained_glass_pane", clan, Shape.PANE, 0, 0, null, glass + "_stained_glass"));
    }
    for (String base :
        new String[] {"gloom_bricks", "frost_tiles", "amber_masonry", "rimewood_planks", "sun_tiles"}) {
      int clan = base.startsWith("gloom") ? 1 : base.startsWith("frost") || base.startsWith("rime") ? 2 : 3;
      String stem = base.endsWith("bricks") ? base.substring(0, base.length() - 1) : base.endsWith("tiles") ? base.substring(0, base.length() - 1) : base.equals("rimewood_planks") ? "rimewood" : base;
      add(new Piece(stem + "_stairs", clan, Shape.STAIRS, 0, 0, null, base));
      add(new Piece(stem + "_slab", clan, Shape.SLAB, 0, 0, null, base));
      if (!base.equals("rimewood_planks"))
        add(new Piece(stem + "_wall", clan, Shape.WALL, 0, 0, null, base));
    }
    // Every bloodline: its own coloured glass, a lantern that burns its colour, a banner and a
    // signature masonry with stairs and slabs. Colours come from tools/palette.py.
    for (var line : new String[] {
        "vesper", "strigoi", "lilin", "draugr", "frost", "moonhowl", "bloodmaw", "thornhide",
        "dawn", "gunwarden", "arcanum", "nightblade", "bjorn"}) {
      int clan = line.matches("vesper|strigoi|lilin|draugr") ? 1 : line.matches("frost|moonhowl|bloodmaw|thornhide|bjorn") ? 2 : 3;
      if (!line.matches("vesper|frost|dawn")) {
        add(new Piece(line + "_stained_glass", clan, Shape.GLASS, 0, 0, null, null));
        add(new Piece(line + "_stained_glass_pane", clan, Shape.PANE, 0, 0, null, line + "_stained_glass"));
      }
      cube(line + "_bricks", clan);
      // tools/court.py supplies animated crest and votive textures.
      cube(line + "_inlay", clan);
      add(new Piece(line + "_crest", clan, Shape.CUBE, 7, 0, null, null));
      prop(line + "_brazier", clan, 14, 0, 1, 0, 1, 15, 16, 15);
      prop(line + "_pinnacle", clan, 0, 0, 1, 0, 1, 15, 16, 15);
      add(new Piece(line + "_brick_stairs", clan, Shape.STAIRS, 0, 0, null, line + "_bricks"));
      add(new Piece(line + "_brick_slab", clan, Shape.SLAB, 0, 0, null, line + "_bricks"));
      prop(line + "_lantern", clan, 15, 0, 5, 0, 5, 11, 10, 11);
      prop(line + "_banner", clan, 0, 0, 2, 0, 14, 14, 16, 16);
    }
    HallPieces.register();
    // House Vesper: a Victorian manor.
    prop("velvet_chair", 1, 0, .45, 3, 0, 3, 13, 16, 13);
    prop("velvet_throne", 1, 0, .45, 1, 0, 2, 15, 16, 15);
    prop("gothic_candelabra", 1, 14, 0, 4, 0, 4, 12, 16, 12);
    prop("crimson_chandelier", 1, 15, 0, 1, 4, 1, 15, 16, 15);
    prop("wine_rack", 1, 0, 0, 0, 0, 0, 16, 16, 16);
    prop("bat_gargoyle", 1, 0, 0, 2, 0, 2, 14, 15, 14);
    prop("vanity_mirror", 1, 0, 0, 1, 0, 11, 15, 16, 16);
    prop("dining_table", 1, 0, 0, 0, 0, 0, 16, 15, 16);
    // Frostfang: a longhouse of furs, bone and antler.
    prop("fur_rug", 2, 0, 0, 0, 0, 0, 16, 1, 16);
    prop("log_bench", 2, 0, .4, 0, 0, 3, 16, 8, 13);
    prop("antler_chandelier", 2, 14, 0, 1, 5, 1, 15, 16, 15);
    prop("bone_totem", 2, 6, 0, 3, 0, 3, 13, 16, 13);
    prop("wolf_skull_trophy", 2, 0, 0, 3, 2, 10, 13, 14, 16);
    prop("hide_drum", 2, 0, 0, 2, 0, 2, 14, 12, 14);
    prop("hunting_spoils", 2, 0, 0, 0, 0, 12, 16, 16, 16);
    // Dawn Order: a fortified chapel.
    prop("iron_crucifix", 3, 0, 0, 4, 0, 6, 12, 16, 10);
    prop("wall_crucifix", 3, 0, 0, 4, 1, 14, 12, 15, 16);
    prop("chapel_pew", 3, 0, .45, 0, 0, 2, 16, 15, 14);
    prop("holy_water_font", 3, 6, 0, 2, 0, 2, 14, 13, 14);
    prop("brass_candlestick", 3, 12, 0, 5, 0, 5, 11, 14, 11);
    prop("weapon_rack", 3, 0, 0, 0, 0, 12, 16, 16, 16);
    prop("sun_lectern", 3, 4, 0, 2, 0, 2, 14, 15, 14);
    prop("reliquary", 3, 8, 0, 3, 0, 3, 13, 12, 13);
  }

  static void init() {
    for (var p : ALL) {
      var props =
          (java.util.function.UnaryOperator<BlockBehaviour.Properties>)
              b -> {
                b = b.strength(p.shape == Shape.GLASS || p.shape == Shape.PANE ? .3f : 2f, 6f);
                if (p.light > 0) b = b.lightLevel(s -> p.light);
                if (p.shape == Shape.GLASS || p.shape == Shape.PANE || p.shape == Shape.PROP)
                  b = b.noOcclusion().isViewBlocking((s, l, q) -> false).isSuffocating((s, l, q) -> false);
                if (p.shape == Shape.GLASS || p.shape == Shape.PANE)
                  b = b.sound(SoundType.GLASS).isRedstoneConductor((s, l, q) -> false);
                if (p.id.contains("rimewood") || p.id.contains("bench") || p.id.contains("pew") || p.id.contains("rack") || p.id.contains("chair") || p.id.contains("table") || p.id.contains("throne"))
                  b = b.sound(SoundType.WOOD);
                if (p.id.matches(".*_(runner|valance|tent_roof|tent_ridge|curtain|settle)") || p.id.contains("fur") || p.id.contains("velvet")) b = b.sound(SoundType.WOOL);
                return b;
              };
      var holder =
          switch (p.shape) {
            case CUBE -> Foundry.BLOCKS.registerSimpleBlock(p.id, props);
            case GLASS -> Foundry.BLOCKS.registerBlock(p.id, TransparentBlock::new, props);
            case PANE -> Foundry.BLOCKS.registerBlock(p.id, IronBarsBlock::new, props);
            case STAIRS ->
                Foundry.BLOCKS.registerBlock(
                    p.id, b -> new StairBlock(base(p.base).defaultBlockState(), b), props);
            case SLAB -> Foundry.BLOCKS.registerBlock(p.id, SlabBlock::new, props);
            case WALL -> Foundry.BLOCKS.registerBlock(p.id, WallBlock::new, props);
            case PROP -> Foundry.BLOCKS.registerBlock(p.id, b -> new Prop(b, p), props);
          };
      Foundry.items.put(p.id, ITEMS.registerSimpleBlockItem(p.id, holder));
    }
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Post.class, Perf.w("Decor.seats", Decor::seats));
  }

  /** Resolved while blocks register, so the base must be registered earlier in the same pass. */
  static Block base(String id) {
    return net.minecraft.core.registries.BuiltInRegistries.BLOCK.getValue(
        net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", id));
  }

  /** A facing prop. Seats spawn an invisible marker the player rides. */
  static class Prop extends HorizontalDirectionalBlock {
    static final EnumProperty<Direction> FACING = HorizontalDirectionalBlock.FACING;
    static final com.mojang.serialization.MapCodec<Prop> CODEC =
        com.mojang.serialization.MapCodec.unit(() -> { throw new UnsupportedOperationException(); });
    final Piece piece;
    final Map<Direction, VoxelShape> shapes = new EnumMap<>(Direction.class);

    Prop(BlockBehaviour.Properties props, Piece piece) {
      super(props);
      this.piece = piece;
      int[] b = piece.box;
      for (var d : Direction.Plane.HORIZONTAL) {
        double x0 = b[0], z0 = b[2], x1 = b[3], z1 = b[5];
        // Rotate the north-facing box around the block centre.
        double[] r =
            switch (d) {
              case SOUTH -> new double[] {16 - x1, 16 - z1, 16 - x0, 16 - z0};
              case WEST -> new double[] {z0, 16 - x1, z1, 16 - x0};
              case EAST -> new double[] {16 - z1, x0, 16 - z0, x1};
              default -> new double[] {x0, z0, x1, z1};
            };
        shapes.put(d, Block.box(r[0], b[1], r[1], r[2], b[4], r[3]));
      }
      registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH));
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
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
      return defaultBlockState().setValue(FACING, ctx.getHorizontalDirection().getOpposite());
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return shapes.getOrDefault(s.getValue(FACING), Shapes.block());
    }

    @Override
    protected InteractionResult useWithoutItem(
        BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (piece.seat <= 0) return InteractionResult.PASS;
      if (!(level instanceof ServerLevel l) || player.isPassenger()) return InteractionResult.SUCCESS;
      var taken =
          l.getEntitiesOfClass(
              ArmorStand.class,
              new net.minecraft.world.phys.AABB(pos),
              a -> a.entityTags().contains("noctis_seat"));
      if (!taken.isEmpty()) return InteractionResult.SUCCESS;
      var seat = EntityType.ARMOR_STAND.create(l, EntitySpawnReason.TRIGGERED);
      if (seat == null) return InteractionResult.SUCCESS;
      // A rider sits on the top of its vehicle, so the top of the stand goes at the seat surface.
      seat.snapTo(pos.getX() + .5, pos.getY() + piece.seat - seat.getBbHeight(), pos.getZ() + .5,
          state.getValue(FACING).toYRot(), 0);
      seat.setInvisible(true);
      seat.setNoGravity(true);
      seat.setInvulnerable(true);
      seat.setSilent(true);
      seat.addTag("noctis_seat");
      l.addFreshEntity(seat);
      player.startRiding(seat);
      return InteractionResult.SUCCESS;
    }
  }

  /** Seats vanish once empty or when their block is gone. */
  static void seats(EntityTickEvent.Post e) {
    if (!(e.getEntity() instanceof ArmorStand a)
        || a.tickCount % 10 != 0
        || !a.entityTags().contains("noctis_seat")
        || a.level().isClientSide()) return;
    var below = a.level().getBlockState(BlockPos.containing(a.getX(), a.getY() + a.getBbHeight() - .2, a.getZ()));
    if (a.getPassengers().isEmpty() || !(below.getBlock() instanceof Prop)) a.discard();
  }
}
