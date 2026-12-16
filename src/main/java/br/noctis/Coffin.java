package br.noctis;

import static br.noctis.Noctis.*;

import com.mojang.serialization.MapCodec;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.Function;
import java.util.function.UnaryOperator;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.storage.LevelData;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraft.world.clock.ClockTimeMarkers;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.util.ClockAdjustment;
import net.neoforged.neoforge.event.entity.player.CanContinueSleepingEvent;
import net.neoforged.neoforge.event.entity.player.CanPlayerSleepEvent;
import net.neoforged.neoforge.event.level.SleepFinishedTimeEvent;

/**
 * Coffins: vampire furniture. A vampire lies in one by day and the sun is skipped to dusk. They are
 * the size of a bed, two blocks long lying down or two blocks tall standing up, in five styles.
 *
 * <p>The lying coffin is a bed in all but name (facing points from the foot to the head block, the
 * head block is where the sleeper lies) and the standing coffin sleeps through the lower block. The
 * game's own sleeping does the work: the coffin only answers when the sleeper may start (a vampire,
 * by day, no hostile nearby), may carry on (until dusk) and what the clock does when everyone is
 * asleep (night, not morning). Models and recipes come from tools/coffin.py.
 */
final class Coffin {
  static final String[] STYLES = {"pine", "vesper", "strigoi", "lilin", "draugr"};
  static final List<String> IDS = new ArrayList<>();
  static final BooleanProperty OCCUPIED = BlockStateProperties.OCCUPIED;
  static final EnumProperty<BedPart> PART = BlockStateProperties.BED_PART;
  static final EnumProperty<DoubleBlockHalf> HALF = BlockStateProperties.DOUBLE_BLOCK_HALF;

  private static final Map<Direction, VoxelShape> LYING_FOOT = shapes(1, 0, 3, 15, 15, 16), LYING_HEAD = shapes(1, 0, 0, 15, 15, 13);
  private static final Map<Direction, VoxelShape> STAND_LOW = shapes(1, 0, 1, 15, 16, 15), STAND_UP = shapes(1, 0, 1, 15, 15, 15);

  static void init() {
    for (String style : STYLES) {
      reg(style + "_coffin", Lying::new);
      reg(style + "_standing_coffin", Standing::new);
    }
    NeoForge.EVENT_BUS.register(Coffin.class);
  }

  private static void reg(String id, Function<BlockBehaviour.Properties, Block> make) {
    UnaryOperator<BlockBehaviour.Properties> props =
        b -> b.strength(2.5f, 6f).sound(SoundType.WOOD).noOcclusion().isViewBlocking((s, l, p) -> false).isSuffocating((s, l, p) -> false);
    var holder = Foundry.BLOCKS.registerBlock(id, make::apply, props);
    Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
    IDS.add(id);
  }

  /** The north-facing box in pixels, turned to the four directions (north is the unrotated one). */
  private static Map<Direction, VoxelShape> shapes(double x0, double y0, double z0, double x1, double y1, double z1) {
    Map<Direction, VoxelShape> out = new EnumMap<>(Direction.class);
    for (var d : Direction.Plane.HORIZONTAL) {
      double[] r =
          switch (d) {
            case SOUTH -> new double[] {16 - x1, 16 - z1, 16 - x0, 16 - z0};
            case WEST -> new double[] {z0, 16 - x1, z1, 16 - x0};
            case EAST -> new double[] {16 - z1, x0, 16 - z0, x1};
            default -> new double[] {x0, z0, x1, z1};
          };
      out.put(d, Block.box(r[0], y0, r[1], r[2], y1, r[3]));
    }
    return out;
  }

  static boolean is(BlockState s) {
    return s.getBlock() instanceof Lying || s.getBlock() instanceof Standing;
  }

  // ------------------------------------------------------------------ who may rest and when
  /** The reason a player may not rest in the coffin at pos right now, or null when they may. */
  private static Component refusal(ServerPlayer p, BlockPos pos) {
    if (!(p.isCreative() || get(p, "path") == 1)) return T.tr("§7The lid will not budge. Only the blood-sworn may lie here.");
    if (p.level().isDarkOutside()) return T.tr("§7The night is for the hunt. Lie down when the sun is up.");
    if (!p.level().isBrightOutside()) return null;
    if (!p.isCreative()) {
      Vec3c c = new Vec3c(pos);
      var near = p.level().getEntitiesOfClass(Monster.class, new AABB(c.x - 8, c.y - 5, c.z - 8, c.x + 8, c.y + 5, c.z + 8), m -> m.isPreventingPlayerRest(p.level(), p));
      if (!near.isEmpty()) return T.tr("§7You cannot rest with enemies this close.");
    }
    return null;
  }

  private record Vec3c(double x, double y, double z) {
    Vec3c(BlockPos p) {
      this(p.getX() + .5, p.getY(), p.getZ() + .5);
    }
  }

  /** Rest in the coffin at pos (the head or the lower half). Handles the dimensions that have no day. */
  private static InteractionResult rest(BlockState state, Level level, BlockPos pos, Player player) {
    if (level.isClientSide()) return InteractionResult.SUCCESS_SERVER;
    var p = (ServerPlayer) player;
    if (state.getValue(OCCUPIED)) {
      p.sendOverlayMessage(Component.translatable("block.minecraft.bed.occupied"));
      return InteractionResult.SUCCESS_SERVER;
    }
    var denied = refusal(p, pos);
    if (denied != null) {
      p.sendOverlayMessage(denied);
      return InteractionResult.SUCCESS_SERVER;
    }
    if (level.dimensionType().hasFixedTime()) {
      // No sun here, nothing to skip: the coffin only becomes the place you wake after death.
      p.setRespawnPosition(new ServerPlayer.RespawnConfig(LevelData.RespawnData.of(level.dimension(), pos, p.getYRot(), p.getXRot()), false), true);
      return InteractionResult.SUCCESS_SERVER;
    }
    p.startSleepInBed(pos).ifLeft(problem -> {
      if (problem.message() != null) p.sendOverlayMessage(problem.message());
    });
    return InteractionResult.SUCCESS_SERVER;
  }

  @SubscribeEvent
  public static void canSleep(CanPlayerSleepEvent e) {
    if (!is(e.getState())) return;
    var vanilla = e.getProblem();
    // Too far away is the game's own answer and stays; everything else is ours.
    if (vanilla == Player.BedSleepingProblem.TOO_FAR_AWAY) return;
    var refusal = refusal(e.getEntity(), e.getPos());
    e.setProblem(refusal == null ? null : new Player.BedSleepingProblem(refusal));
  }

  @SubscribeEvent
  public static void canContinue(CanContinueSleepingEvent e) {
    var pos = e.getEntity().getSleepingPos();
    if (pos.isEmpty() || !is(e.getEntity().level().getBlockState(pos.get()))) return;
    // A coffin sleeper rises at dusk, and never in a dimension without a sun.
    e.setContinueSleeping(!e.getEntity().level().isDarkOutside());
  }

  /** When every sleeper is a vampire in a coffin it is day, and the day skips to dusk. */
  @SubscribeEvent
  public static void finished(SleepFinishedTimeEvent e) {
    var level = e.getLevel();
    if (level instanceof ServerLevel sl && sl.isBrightOutside()) e.setAdjustment(new ClockAdjustment.Marker(ClockTimeMarkers.NIGHT));
  }

  /** A vampire's first moment awake. */
  static void rose(ServerPlayer p) {
    p.sendOverlayMessage(T.tr("§7Dusk. The hunt begins."));
  }

  // ------------------------------------------------------------------ shared bed behaviour
  private abstract static class Base extends HorizontalDirectionalBlock {
    static final MapCodec<Base> CODEC = MapCodec.unit(() -> {
      throw new UnsupportedOperationException();
    });

    Base(Properties props) {
      super(props);
    }

    @Override
    protected MapCodec<? extends HorizontalDirectionalBlock> codec() {
      return CODEC;
    }

    @Override
    public boolean isBed(BlockState state, BlockGetter level, BlockPos pos, LivingEntity sleeper) {
      return true;
    }

    @Override
    public Direction getBedDirection(BlockState state, LevelReader level, BlockPos pos) {
      return state.getValue(FACING);
    }

    @Override
    public Optional<ServerPlayer.RespawnPosAngle> getRespawnPosition(BlockState state, EntityType<?> type, LevelReader level, BlockPos pos, float yaw) {
      return BedBlock.findStandUpPosition(type, level, pos, state.getValue(FACING), yaw).map(v -> ServerPlayer.RespawnPosAngle.of(v, pos, 0f));
    }

    abstract BlockPos other(BlockState state, BlockPos pos);

    @Override
    public void setBedOccupied(BlockState state, Level level, BlockPos pos, LivingEntity sleeper, boolean occupied) {
      level.setBlock(pos, state.setValue(OCCUPIED, occupied), 3);
      var o = other(state, pos);
      var os = level.getBlockState(o);
      if (os.is(this)) level.setBlock(o, os.setValue(OCCUPIED, occupied), 3);
      level.playSound(null, pos, occupied ? SoundEvents.WOODEN_TRAPDOOR_CLOSE : SoundEvents.WOODEN_TRAPDOOR_OPEN, SoundSource.BLOCKS, .8f, occupied ? .6f : .75f);
      if (!occupied && sleeper instanceof ServerPlayer sp && get(sp, "path") == 1) rose(sp);
    }

    @Override
    public void animateTick(BlockState s, Level l, BlockPos pos, RandomSource r) {
      if (s.getValue(OCCUPIED) && r.nextInt(14) == 0)
        l.addParticle(net.minecraft.core.particles.ParticleTypes.SMOKE, pos.getX() + .5, pos.getY() + 1.0, pos.getZ() + .5, 0, .01, 0);
    }
  }

  // ------------------------------------------------------------------ lying: two blocks long, like a bed
  static final class Lying extends Base {
    Lying(Properties props) {
      super(props);
      registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH).setValue(PART, BedPart.FOOT).setValue(OCCUPIED, false));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(FACING, PART, OCCUPIED);
    }

    static Direction toward(BedPart part, Direction facing) {
      return part == BedPart.FOOT ? facing : facing.getOpposite();
    }

    @Override
    BlockPos other(BlockState state, BlockPos pos) {
      return pos.relative(toward(state.getValue(PART), state.getValue(FACING)));
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
      Direction facing = ctx.getHorizontalDirection();
      BlockPos head = ctx.getClickedPos().relative(facing);
      Level level = ctx.getLevel();
      return level.getBlockState(head).canBeReplaced(ctx) && level.getWorldBorder().isWithinBounds(head) ? defaultBlockState().setValue(FACING, facing) : null;
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity by, ItemStack stack) {
      if (!level.isClientSide()) level.setBlock(pos.relative(state.getValue(FACING)), state.setValue(PART, BedPart.HEAD), 3);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return (s.getValue(PART) == BedPart.HEAD ? LYING_HEAD : LYING_FOOT).get(s.getValue(FACING));
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos, Direction dir, BlockPos nbPos, BlockState nb, RandomSource r) {
      if (dir == toward(state.getValue(PART), state.getValue(FACING)))
        return nb.is(this) && nb.getValue(PART) != state.getValue(PART) ? state.setValue(OCCUPIED, nb.getValue(OCCUPIED)) : Blocks.AIR.defaultBlockState();
      return super.updateShape(state, level, ticks, pos, dir, nbPos, nb, r);
    }

    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
      if (!level.isClientSide() && player.preventsBlockDrops() && state.getValue(PART) == BedPart.FOOT) {
        var head = pos.relative(state.getValue(FACING));
        var hs = level.getBlockState(head);
        if (hs.is(this) && hs.getValue(PART) == BedPart.HEAD) {
          level.setBlock(head, Blocks.AIR.defaultBlockState(), 35);
          level.levelEvent(player, 2001, head, Block.getId(hs));
        }
      }
      return super.playerWillDestroy(level, pos, state, player);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (state.getValue(PART) != BedPart.HEAD) {
        pos = pos.relative(state.getValue(FACING));
        state = level.getBlockState(pos);
        if (!state.is(this)) return InteractionResult.CONSUME;
      }
      return rest(state, level, pos, player);
    }
  }

  // ------------------------------------------------------------------ standing: two blocks tall
  static final class Standing extends Base {
    Standing(Properties props) {
      super(props);
      registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH).setValue(HALF, DoubleBlockHalf.LOWER).setValue(OCCUPIED, false));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(FACING, HALF, OCCUPIED);
    }

    @Override
    BlockPos other(BlockState state, BlockPos pos) {
      return state.getValue(HALF) == DoubleBlockHalf.LOWER ? pos.above() : pos.below();
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
      var pos = ctx.getClickedPos();
      var level = ctx.getLevel();
      if (pos.getY() >= level.getMaxY() || !level.getBlockState(pos.above()).canBeReplaced(ctx)) return null;
      return defaultBlockState().setValue(FACING, ctx.getHorizontalDirection().getOpposite());
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity by, ItemStack stack) {
      if (!level.isClientSide()) level.setBlock(pos.above(), state.setValue(HALF, DoubleBlockHalf.UPPER), 3);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return (s.getValue(HALF) == DoubleBlockHalf.LOWER ? STAND_LOW : STAND_UP).get(s.getValue(FACING));
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos, Direction dir, BlockPos nbPos, BlockState nb, RandomSource r) {
      boolean low = state.getValue(HALF) == DoubleBlockHalf.LOWER;
      if (dir.getAxis() == Direction.Axis.Y && low == (dir == Direction.UP))
        return nb.is(this) && (nb.getValue(HALF) == DoubleBlockHalf.LOWER) != low ? state.setValue(OCCUPIED, nb.getValue(OCCUPIED)) : Blocks.AIR.defaultBlockState();
      return state;
    }

    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
      if (!level.isClientSide() && player.preventsBlockDrops() && state.getValue(HALF) == DoubleBlockHalf.UPPER) {
        var low = pos.below();
        var ls = level.getBlockState(low);
        if (ls.is(this) && ls.getValue(HALF) == DoubleBlockHalf.LOWER) {
          level.setBlock(low, Blocks.AIR.defaultBlockState(), 35);
          level.levelEvent(player, 2001, low, Block.getId(ls));
        }
      }
      return super.playerWillDestroy(level, pos, state, player);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (state.getValue(HALF) == DoubleBlockHalf.UPPER) {
        pos = pos.below();
        state = level.getBlockState(pos);
        if (!state.is(this)) return InteractionResult.CONSUME;
      }
      return rest(state, level, pos, player);
    }
  }
}
