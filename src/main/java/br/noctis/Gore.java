package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import java.util.function.Function;
import java.util.function.UnaryOperator;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.InsideBlockEffectApplier;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.pathfinder.PathType;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.BlockEntityTypeAddBlocksEvent;
import net.neoforged.neoforge.registries.DeferredBlock;

/**
 * Trophies, remains, blood and working fires for every faction. The table below is the contract
 * for tools/gore.py (textures, models, blockstates, loot, recipes, lang and mineable tags).
 *
 * <p>Kinds: PIKE a head impaled on a tall stake, SPIKE stakes that wound whatever pushes through
 * them, FLOOR a facing prop on the ground, WALL a prop hung on the block behind it, HANG a prop
 * hung from the block above, DECAL a flat stain on the floor, DRIP a stain on a wall. Fires extend
 * the vanilla campfire so flint and steel, fire charges, burning arrows, water, splash potions and
 * shovels all work on them, and the pyre and bone campfire cook food like a campfire.
 */
final class Gore {
  enum Kind { PIKE, SPIKE, FLOOR, WALL, HANG, DECAL, DRIP }

  /** box is the selection shape in pixels for the north-facing model. */
  record Piece(String id, Kind kind, int light, int damage, int[] box) {}

  static final List<Piece> ALL = new ArrayList<>();
  /** Heads on pikes, in the order tools/gore.py draws them. */
  static final String[] HEADS = {"werewolf", "vampire", "ghoul", "hunter", "skull"};
  /** Pact braziers: blood red for vampires, moon blue for werewolves, gold for hunters. */
  static final String[] BRAZIERS = {"bloodfire", "moonfire", "hunter"};
  static final String[] FIRES = {"pyre", "bone_campfire", "bloodfire_brazier", "moonfire_brazier", "hunter_brazier"};
  static final ResourceKey<DamageType> IMPALED =
      ResourceKey.create(Registries.DAMAGE_TYPE, Identifier.fromNamespaceAndPath("noctis", "impaled"));
  static final List<DeferredBlock<? extends Block>> FIRE_BLOCKS = new ArrayList<>();

  static Piece add(String id, Kind kind, int light, int damage, int... box) {
    var p = new Piece(id, kind, light, damage, box);
    ALL.add(p);
    return p;
  }

  static {
    for (String h : HEADS)
      add(h.equals("skull") ? "skull_pike" : h + "_head_pike", Kind.PIKE, 0, 0, 4, 0, 4, 12, 26, 13);
    add("sharpened_stake", Kind.SPIKE, 0, 1, 5, 0, 3, 11, 18, 11);
    add("stake_bundle", Kind.SPIKE, 0, 2, 1, 0, 1, 15, 15, 15);
    add("slumped_skeleton", Kind.FLOOR, 0, 0, 2, 0, 1, 14, 15, 16);
    add("chained_skeleton", Kind.WALL, 0, 0, 1, 0, 10, 15, 16, 16);
    add("bone_pile", Kind.FLOOR, 0, 0, 1, 0, 1, 15, 3, 15);
    add("ribcage", Kind.FLOOR, 0, 0, 1, 0, 0, 15, 12, 16);
    add("gibbet_cage", Kind.HANG, 0, 0, 3, 0, 3, 13, 16, 13);
    add("meat_hook", Kind.HANG, 0, 0, 4, 0, 5, 12, 16, 11);
    add("spilled_blood", Kind.DECAL, 0, 0, 0, 0, 0, 16, 1, 16);
    add("blood_pool", Kind.DECAL, 0, 0, 0, 0, 0, 16, 1, 16);
    add("blood_drip", Kind.DRIP, 0, 0, 0, 0, 15, 16, 16, 16);
    add("bloodied_altar", Kind.FLOOR, 7, 0, 0, 0, 0, 16, 8, 16);
  }

  /** Call from the Noctis constructor with the mod bus, before ITEMS.register(bus). */
  static void init(IEventBus bus) {
    for (var p : ALL) {
      UnaryOperator<BlockBehaviour.Properties> props =
          b -> {
            b = b.noOcclusion().isViewBlocking((s, l, q) -> false).isSuffocating((s, l, q) -> false);
            b = switch (p.kind) {
              case PIKE, SPIKE -> b.strength(1.5f).sound(SoundType.WOOD);
              case DECAL, DRIP -> b.strength(.2f).noCollision().sound(SoundType.HONEY_BLOCK).pushReaction(PushReaction.DESTROY);
              case HANG -> b.strength(2f, 6f).sound(SoundType.CHAIN).pushReaction(PushReaction.DESTROY);
              default -> b.strength(p.id.contains("altar") ? 3f : 1.2f, 6f).sound(p.id.contains("altar") ? SoundType.STONE : SoundType.BONE_BLOCK);
            };
            if (p.kind == Kind.SPIKE) b = b.noCollision().pushReaction(PushReaction.DESTROY);
            if (p.kind == Kind.WALL) b = b.pushReaction(PushReaction.DESTROY);
            if (p.light > 0) b = b.lightLevel(s -> p.light);
            return b;
          };
      reg(p.id, b -> p.kind == Kind.SPIKE ? new Spike(b, p) : new Prop(b, p), props);
    }
    UnaryOperator<BlockBehaviour.Properties> wood =
        b -> b.strength(2f).sound(SoundType.WOOD).noOcclusion().ignitedByLava()
            .lightLevel(s -> s.getValue(BlockStateProperties.LIT) ? 15 : 0);
    FIRE_BLOCKS.add(reg("pyre", Pyre::new, wood));
    FIRE_BLOCKS.add(reg("bone_campfire", b -> new BoneFire(b), b -> wood.apply(b).sound(SoundType.BONE_BLOCK)));
    for (int i = 0; i < BRAZIERS.length; i++) {
      int kind = i;
      FIRE_BLOCKS.add(reg(BRAZIERS[i] + "_brazier", b -> new Brazier(b, kind),
          b -> b.strength(3.5f, 6f).sound(SoundType.LANTERN).noOcclusion()
              .lightLevel(s -> s.getValue(BlockStateProperties.LIT) ? 15 : 0)));
    }
    bus.addListener(Gore::campfires);
  }

  static <B extends Block> DeferredBlock<B> reg(String id, Function<BlockBehaviour.Properties, B> f, UnaryOperator<BlockBehaviour.Properties> p) {
    var holder = Foundry.BLOCKS.registerBlock(id, f, p);
    Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
    return holder;
  }

  /** The vanilla campfire block entity cooks, smokes and keeps state for every Noctis fire. */
  static void campfires(BlockEntityTypeAddBlocksEvent e) {
    e.modify(BlockEntityType.CAMPFIRE, FIRE_BLOCKS.stream().map(DeferredBlock::get).toArray(Block[]::new));
  }

  static DamageSource impaled(Level l) {
    return new DamageSource(l.registryAccess().lookupOrThrow(Registries.DAMAGE_TYPE).getOrThrow(IMPALED));
  }

  /** North-facing box rotated about the block centre, as in Decor.Prop. */
  static Map<Direction, VoxelShape> shapes(int[] b) {
    Map<Direction, VoxelShape> out = new EnumMap<>(Direction.class);
    for (var d : Direction.Plane.HORIZONTAL) {
      double x0 = b[0], z0 = b[2], x1 = b[3], z1 = b[5];
      double[] r =
          switch (d) {
            case SOUTH -> new double[] {16 - x1, 16 - z1, 16 - x0, 16 - z0};
            case WEST -> new double[] {z0, 16 - x1, z1, 16 - x0};
            case EAST -> new double[] {16 - z1, x0, 16 - z0, x1};
            default -> new double[] {x0, z0, x1, z1};
          };
      out.put(d, Block.box(r[0], b[1], r[1], r[2], b[4], r[3]));
    }
    return out;
  }

  /** Facing decoration. Supports: floor for decals, the block behind for walls, above for hangers. */
  static class Prop extends HorizontalDirectionalBlock {
    static final EnumProperty<Direction> FACING = HorizontalDirectionalBlock.FACING;
    static final com.mojang.serialization.MapCodec<Prop> CODEC =
        com.mojang.serialization.MapCodec.unit(() -> { throw new UnsupportedOperationException(); });
    final Piece piece;
    final Map<Direction, VoxelShape> shapes;

    Prop(BlockBehaviour.Properties props, Piece piece) {
      super(props);
      this.piece = piece;
      this.shapes = shapes(piece.box);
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
      Direction face = ctx.getClickedFace();
      var state =
          defaultBlockState()
              .setValue(FACING, piece.kind == Kind.WALL || piece.kind == Kind.DRIP
                  ? (face.getAxis().isHorizontal() ? face : ctx.getHorizontalDirection().getOpposite())
                  : ctx.getHorizontalDirection().getOpposite());
      return canSurvive(state, ctx.getLevel(), ctx.getClickedPos()) ? state : null;
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return shapes.getOrDefault(s.getValue(FACING), Shapes.block());
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
      return switch (piece.kind) {
        case DECAL -> level.getBlockState(pos.below()).isFaceSturdy(level, pos.below(), Direction.UP);
        case WALL, DRIP -> {
          var back = pos.relative(state.getValue(FACING).getOpposite());
          yield level.getBlockState(back).isFaceSturdy(level, back, state.getValue(FACING));
        }
        case HANG -> {
          var up = level.getBlockState(pos.above());
          yield up.isFaceSturdy(level, pos.above(), Direction.DOWN) || up.is(Blocks.IRON_CHAIN)
              || up.getBlock() instanceof FenceBlock || up.getBlock() instanceof WallBlock || up.getBlock() instanceof IronBarsBlock;
        }
        default -> true;
      };
    }

    @Override
    protected BlockState updateShape(BlockState s, LevelReader l, ScheduledTickAccess t, BlockPos p, Direction d, BlockPos o, BlockState os, RandomSource r) {
      return canSurvive(s, l, p) ? s : Blocks.AIR.defaultBlockState();
    }
  }

  /** Sharpened stakes: no collision, but anything that pushes through them is slowed and wounded. */
  static class Spike extends Prop {
    Spike(BlockBehaviour.Properties props, Piece piece) {
      super(props, piece);
    }

    @Override
    protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity, InsideBlockEffectApplier effects, boolean precise) {
      if (!(entity instanceof LivingEntity)) return;
      entity.makeStuckInBlock(state, new Vec3(.85, .8, .85));
      if (!(level instanceof ServerLevel server)) return;
      Vec3 moved = entity.isClientAuthoritative() ? entity.getKnownMovement() : entity.oldPosition().subtract(entity.position());
      if (Math.abs(moved.x) >= .003 || Math.abs(moved.z) >= .003 || Math.abs(moved.y) >= .08)
        entity.hurtServer(server, impaled(level), piece.damage);
    }

    @Override
    public PathType getBlockPathType(BlockState state, BlockGetter level, BlockPos pos, Mob mob) {
      return PathType.DAMAGING;
    }

    @Override
    public PathType getAdjacentBlockPathType(BlockState state, BlockGetter level, BlockPos pos, Mob mob, PathType original) {
      return PathType.DAMAGING_IN_NEIGHBOR;
    }
  }

  /** A low fire of bones on a bed of embers. Cooks four items like a campfire. */
  static class BoneFire extends CampfireBlock {
    BoneFire(BlockBehaviour.Properties p) {
      super(true, 1, p);
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource r) {
      super.animateTick(state, level, pos, r);
      if (!state.getValue(LIT)) return;
      if (r.nextInt(3) == 0)
        level.addParticle(ParticleTypes.FLAME, pos.getX() + .3 + r.nextDouble() * .4, pos.getY() + .4, pos.getZ() + .3 + r.nextDouble() * .4, 0, .015, 0);
      if (r.nextInt(6) == 0)
        level.addParticle(ParticleTypes.WHITE_ASH, pos.getX() + r.nextDouble(), pos.getY() + .6, pos.getZ() + r.nextDouble(), 0, .02, 0);
    }
  }

  /**
   * Iron bowl of pact fire. Lit and doused like a campfire, but burns coloured flame and does not
   * cook. kind: 0 blood, 1 moon, 2 hunter gold.
   */
  static class Brazier extends CampfireBlock {
    static final VoxelShape SHAPE = Shapes.or(Block.box(2, 0, 2, 14, 2, 14), Block.box(6, 2, 6, 10, 8, 10), Block.box(1, 8, 1, 15, 13, 15));
    static final int[] DUST = {0xff1a2a, 0x8fd8ff, 0xffd24a};
    final int kind;

    Brazier(BlockBehaviour.Properties p, int kind) {
      super(false, 1, p);
      this.kind = kind;
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE;
    }

    @Override
    protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
      return InteractionResult.TRY_WITH_EMPTY_HAND;
    }

    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
      return level.isClientSide() ? null : super.getTicker(level, state, type);
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource r) {
      super.animateTick(state, level, pos, r);
      if (!state.getValue(LIT)) return;
      double x = pos.getX() + .5, y = pos.getY() + .9, z = pos.getZ() + .5;
      for (int i = 0; i < 2; i++) {
        double dx = (r.nextDouble() - .5) * .5, dz = (r.nextDouble() - .5) * .5;
        switch (kind) {
          case 0 -> level.addParticle(new DustParticleOptions(DUST[0], 1.3f), x + dx, y + r.nextDouble() * .3, z + dz, 0, .06, 0);
          case 1 -> level.addParticle(ParticleTypes.SOUL_FIRE_FLAME, x + dx, y, z + dz, 0, .02, 0);
          default -> level.addParticle(ParticleTypes.FLAME, x + dx, y, z + dz, 0, .02, 0);
        }
      }
      if (r.nextInt(2) == 0)
        level.addParticle(new DustParticleOptions(DUST[kind], .8f), x + (r.nextDouble() - .5) * .3, y + .5, z + (r.nextDouble() - .5) * .3, 0, .08, 0);
      if (kind == 0 && r.nextInt(3) == 0)
        level.addParticle(ParticleTypes.CRIMSON_SPORE, x, y + .4, z, 0, .02, 0);
      if (r.nextInt(5) == 0) level.addParticle(ParticleTypes.SMOKE, x, y + .6, z, 0, .04, 0);
    }
  }

  /**
   * Two blocks tall: a heap of logs and straw round a stake. A real fire: it burns and ignites
   * whatever stands in it, lights the night at 15, smokes like a signal and cooks four items.
   */
  static class Pyre extends CampfireBlock {
    static final EnumProperty<DoubleBlockHalf> HALF = BlockStateProperties.DOUBLE_BLOCK_HALF;
    static final VoxelShape LOWER = Shapes.or(Block.box(0, 0, 0, 16, 8, 16), Block.box(6, 8, 6, 10, 16, 10));
    static final VoxelShape UPPER = Shapes.or(Block.box(6, 0, 6, 10, 16, 10), Block.box(2, 9, 6.5, 14, 11, 9.5));

    Pyre(BlockBehaviour.Properties p) {
      super(true, 2, p);
      registerDefaultState(defaultBlockState().setValue(HALF, DoubleBlockHalf.LOWER));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      super.createBlockStateDefinition(b);
      b.add(HALF);
    }

    static boolean lower(BlockState s) {
      return s.getValue(HALF) == DoubleBlockHalf.LOWER;
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
      var pos = ctx.getClickedPos();
      var level = ctx.getLevel();
      if (pos.getY() >= level.getMaxY() || !level.getBlockState(pos.above()).canBeReplaced(ctx)) return null;
      var s = super.getStateForPlacement(ctx);
      return s == null ? null : s.setValue(HALF, DoubleBlockHalf.LOWER);
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity by, ItemStack stack) {
      var up = pos.above();
      level.setBlock(up, state.setValue(HALF, DoubleBlockHalf.UPPER).setValue(WATERLOGGED, level.getFluidState(up).is(Fluids.WATER)), 3);
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
      if (lower(state)) return true;
      var below = level.getBlockState(pos.below());
      if (state.getBlock() != this) return true;
      return below.is(this) && lower(below);
    }

    /** The halves share LIT: lighting or dousing either one spreads to the other. */
    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos, Direction dir, BlockPos other, BlockState otherState, RandomSource r) {
      boolean low = lower(state);
      if (dir.getAxis() == Direction.Axis.Y && low == (dir == Direction.UP)) {
        if (!otherState.is(this) || lower(otherState) == low) return Blocks.AIR.defaultBlockState();
        if (state.getValue(WATERLOGGED)) ticks.scheduleTick(pos, Fluids.WATER, Fluids.WATER.getTickDelay(level));
        return otherState.getValue(LIT) != state.getValue(LIT) ? state.setValue(LIT, otherState.getValue(LIT)) : state;
      }
      if (!low && dir == Direction.DOWN) return state;
      return super.updateShape(state, level, ticks, pos, dir, other, otherState, r);
    }

    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
      if (!level.isClientSide() && player.preventsBlockDrops() && !lower(state)) {
        var low = pos.below();
        var s = level.getBlockState(low);
        if (s.is(this) && lower(s)) {
          level.setBlock(low, s.getValue(WATERLOGGED) ? Blocks.WATER.defaultBlockState() : Blocks.AIR.defaultBlockState(), 35);
          level.levelEvent(player, 2001, low, Block.getId(s));
        }
      }
      return super.playerWillDestroy(level, pos, state, player);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return lower(s) ? LOWER : UPPER;
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
      return lower(state) ? super.newBlockEntity(pos, state) : null;
    }

    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
      return lower(state) ? super.getTicker(level, state, type) : null;
    }

    /** Food goes on the heap whichever half is clicked. */
    @Override
    protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
      if (lower(state)) return super.useItemOn(stack, state, level, pos, player, hand, hit);
      var low = level.getBlockState(pos.below());
      return low.is(this) ? super.useItemOn(stack, low, level, pos.below(), player, hand, hit) : InteractionResult.TRY_WITH_EMPTY_HAND;
    }

    @Override
    protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity, InsideBlockEffectApplier effects, boolean precise) {
      super.entityInside(state, level, pos, entity, effects, precise);
      if (state.getValue(LIT) && entity instanceof LivingEntity && !entity.fireImmune() && level instanceof ServerLevel)
        entity.igniteForSeconds(4);
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource r) {
      if (!state.getValue(LIT)) return;
      boolean low = lower(state);
      if (low) super.animateTick(state, level, pos, r);
      else if (r.nextInt(16) == 0)
        level.playLocalSound(pos.getX() + .5, pos.getY() + .5, pos.getZ() + .5, SoundEvents.FIRE_AMBIENT, SoundSource.BLOCKS, 1 + r.nextFloat(), r.nextFloat() * .7f + .3f, false);
      for (int i = 0; i < (low ? 3 : 2); i++) {
        double x = pos.getX() + .5 + (r.nextDouble() - .5) * (low ? .9 : .45);
        double z = pos.getZ() + .5 + (r.nextDouble() - .5) * (low ? .9 : .45);
        level.addParticle(ParticleTypes.FLAME, x, pos.getY() + (low ? .5 : 0) + r.nextDouble() * .5, z, 0, .03, 0);
      }
      if (!low && r.nextInt(3) == 0)
        level.addParticle(ParticleTypes.LARGE_SMOKE, pos.getX() + .5, pos.getY() + .9, pos.getZ() + .5, 0, .05, 0);
      if (r.nextInt(4) == 0)
        level.addParticle(ParticleTypes.LAVA, pos.getX() + .5, pos.getY() + (low ? .6 : .3), pos.getZ() + .5, 0, 0, 0);
    }
  }
}
