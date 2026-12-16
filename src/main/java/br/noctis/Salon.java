package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import java.util.function.UnaryOperator;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * The salons, libraries, street furniture and carpets of every faction city. The catalogue is
 * generated: tools/salon.py writes SalonPieces.java (one add(...) per block, from the same table that
 * draws the models), textures, models, blockstates, loot, recipes, names and mineable tags.
 *
 * <p>Kinds: PROP a facing block (seats work through Decor.Prop), LIT a facing block with a lit
 * property that a click toggles and that emits light while lit, TALL a block two high (lower and upper
 * halves, the upper one placed with the lower), TALL_LIT a tall block with a lit property. Lit pieces are
 * placed lit. The box is the north-facing selection shape in pixels, up to 32 high for the tall kinds.
 * fx picks the ambient particles and the sound a click plays (see the constants).
 */
final class Salon {
  enum Kind { PROP, LIT, TALL, TALL_LIT }

  static final int NONE = 0, FLAME = 1, SOUL = 2, INCENSE = 3, EMBER = 4, WATER = 5, BLOOD = 6, KEYS = 7, CHIME = 8, MOTE = 9, ROSE = 10, FORGE = 11;

  record Piece(String id, Kind kind, int light, double seat, int fx, int[] box) {
    boolean lit() {
      return kind == Kind.LIT || kind == Kind.TALL_LIT;
    }

    boolean tall() {
      return kind == Kind.TALL || kind == Kind.TALL_LIT;
    }
  }

  static final List<Piece> ALL = new ArrayList<>();
  static final BooleanProperty LIT = BlockStateProperties.LIT;
  static final EnumProperty<DoubleBlockHalf> HALF = BlockStateProperties.DOUBLE_BLOCK_HALF;

  static void add(String id, Kind kind, int light, double seat, int fx, int... box) {
    ALL.add(new Piece(id, kind, light, seat, fx, box));
  }

  static {
    SalonPieces.register();
  }

  /** Call from the Noctis constructor after Decor.init(), before ITEMS.register(bus). */
  static void init() {
    for (var p : ALL) {
      UnaryOperator<BlockBehaviour.Properties> props =
          b -> {
            b = b.strength(p.id.matches(".*(statue|well|fountain|gravestone|anvil|hearth|fireplace).*") ? 2.5f : 1.5f, 6f)
                .noOcclusion().isViewBlocking((s, l, q) -> false).isSuffocating((s, l, q) -> false);
            String id = p.id;
            if (id.matches(".*(carpet|rug|bedroll|pelt|tent|stall|awning|canopy_bed|bunk|cot).*")) b = b.sound(SoundType.WOOL);
            else if (id.matches(".*(lamp|lantern|censer|sign|rail|anvil|forge|cage|crucible|bellows|gun|armour|ingot).*")) b = b.sound(SoundType.LANTERN);
            else if (id.matches(".*(statue|well|fountain|gravestone|hearth|fireplace|urn|slab|mirror).*")) b = b.sound(SoundType.STONE);
            else if (id.matches(".*(bone|skull|ossuary|totem|ashen_).*")) b = b.sound(SoundType.BONE_BLOCK);
            else b = b.sound(SoundType.WOOD);
            if (p.light > 0)
              b = p.lit() ? b.lightLevel(s -> s.getValue(LIT) ? p.light : 0) : b.lightLevel(s -> p.light);
            return b;
          };
      var holder =
          Foundry.BLOCKS.registerBlock(
              p.id,
              b ->
                  switch (p.kind) {
                    case PROP -> new Furn(b, p);
                    case LIT -> new Glow(b, p);
                    case TALL -> new Tall(b, p);
                    case TALL_LIT -> new TallGlow(b, p);
                  },
              props);
      Foundry.items.put(p.id, ITEMS.registerSimpleBlockItem(p.id, holder));
    }
  }

  static Decor.Piece decor(Piece p) {
    return new Decor.Piece(p.id, 0, Decor.Shape.PROP, p.light, p.seat, lower(p.box), null);
  }

  /** The part of a (possibly 32 pixel tall) box that lies in the lower block. */
  static int[] lower(int[] b) {
    return new int[] {b[0], Math.min(b[1], 16), b[2], b[3], Math.min(b[4], 16), b[5]};
  }

  /** The part of a tall box in the upper block, shifted down by 16 (null when the box ends below it). */
  static int[] upper(int[] b) {
    if (b[4] <= 16) return null;
    return new int[] {b[0], Math.max(b[1] - 16, 0), b[2], b[3], b[4] - 16, b[5]};
  }

  // ------------------------------------------------------------------ shared behaviour
  /** A click on a lit piece lights or douses it; a click on an instrument or a clock makes its sound. */
  static InteractionResult use(Piece p, BlockState state, Level level, BlockPos pos, Player player) {
    if (p.fx == KEYS || p.fx == CHIME) {
      if (!level.isClientSide()) {
        float pitch = p.fx == KEYS ? (float) Math.pow(2, (level.getRandom().nextInt(13) - 6) / 12.0) : .7f + level.getRandom().nextInt(3) * .12f;
        level.playSound(null, pos, p.fx == KEYS ? SoundEvents.NOTE_BLOCK_HARP.value() : SoundEvents.NOTE_BLOCK_BELL.value(), SoundSource.BLOCKS, 1.2f, pitch);
        if (p.fx == KEYS) ((net.minecraft.server.level.ServerLevel) level).sendParticles(ParticleTypes.NOTE, pos.getX() + .5, pos.getY() + 1.1, pos.getZ() + .5, 1, 0, 0, 0, 1);
      }
      return InteractionResult.SUCCESS;
    }
    if (!p.lit()) return InteractionResult.PASS;
    if (!level.isClientSide()) {
      boolean on = !state.getValue(LIT);
      level.setBlock(pos, state.setValue(LIT, on), 3);
      if (state.hasProperty(HALF)) {
        var other = pos.relative(state.getValue(HALF) == DoubleBlockHalf.LOWER ? Direction.UP : Direction.DOWN);
        var os = level.getBlockState(other);
        if (os.is(state.getBlock())) level.setBlock(other, os.setValue(LIT, on), 3);
      }
      level.playSound(null, pos, on ? SoundEvents.FLINTANDSTEEL_USE : SoundEvents.FIRE_EXTINGUISH, SoundSource.BLOCKS, .6f, on ? 1.1f : 1.4f);
    }
    return InteractionResult.SUCCESS;
  }

  static void ambient(Piece p, boolean lit, boolean upperHalf, Level level, BlockPos pos, RandomSource r) {
    if (p.lit() && !lit) return;
    if (p.tall() && p.fx != WATER && p.fx != MOTE && p.fx != BLOOD && !upperHalf) return;
    double x = pos.getX() + .5 + (r.nextDouble() - .5) * .3, z = pos.getZ() + .5 + (r.nextDouble() - .5) * .3;
    double y = pos.getY() + (p.tall() ? .45 : .7);
    switch (p.fx) {
      case FLAME -> {
        if (r.nextInt(3) == 0) level.addParticle(ParticleTypes.SMALL_FLAME, x, y, z, 0, .01, 0);
        if (r.nextInt(9) == 0) level.addParticle(ParticleTypes.SMOKE, x, y + .2, z, 0, .03, 0);
      }
      case SOUL -> {
        if (r.nextInt(3) == 0) level.addParticle(ParticleTypes.SOUL_FIRE_FLAME, x, y, z, 0, .01, 0);
      }
      case INCENSE -> {
        if (r.nextInt(2) == 0) level.addParticle(ParticleTypes.CAMPFIRE_COSY_SMOKE, x, y, z, 0, .035, 0);
      }
      case EMBER, FORGE -> {
        if (r.nextInt(2) == 0) level.addParticle(ParticleTypes.FLAME, x, y, z, 0, .02, 0);
        if (r.nextInt(6) == 0) level.addParticle(p.fx == FORGE ? ParticleTypes.LAVA : ParticleTypes.SMOKE, x, y, z, 0, .02, 0);
      }
      case WATER -> {
        if (r.nextInt(2) == 0) level.addParticle(ParticleTypes.FALLING_WATER, x, y + .3, z, 0, 0, 0);
      }
      case BLOOD -> {
        if (r.nextInt(2) == 0) level.addParticle(new DustParticleOptions(0xa0101c, .9f), x, y + .3, z, 0, -.02, 0);
      }
      case MOTE -> {
        if (r.nextInt(8) == 0) level.addParticle(ParticleTypes.ENCHANT, x, y + .6, z, 0, .05, 0);
      }
      case ROSE -> {
        if (r.nextInt(14) == 0) level.addParticle(new DustParticleOptions(0xc41f4a, .7f), x, y + .5, z, 0, -.02, 0);
      }
      default -> {}
    }
  }

  // ------------------------------------------------------------------ the four block classes
  /** A facing prop. Decor.Prop provides facing, selection shape and seats. */
  static class Furn extends Decor.Prop {
    final Piece sp;

    Furn(BlockBehaviour.Properties props, Piece p) {
      super(props, decor(p));
      sp = p;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState s, Level l, BlockPos pos, Player pl, BlockHitResult hit) {
      var r = use(sp, s, l, pos, pl);
      return r == InteractionResult.PASS ? super.useWithoutItem(s, l, pos, pl, hit) : r;
    }

    @Override
    public void animateTick(BlockState s, Level l, BlockPos pos, RandomSource r) {
      ambient(sp, true, true, l, pos, r);
    }
  }

  /** A facing prop with a lit property. */
  static class Glow extends Decor.Prop {
    final Piece sp;

    Glow(BlockBehaviour.Properties props, Piece p) {
      super(props, decor(p));
      sp = p;
      registerDefaultState(defaultBlockState().setValue(LIT, true));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      super.createBlockStateDefinition(b);
      b.add(LIT);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState s, Level l, BlockPos pos, Player pl, BlockHitResult hit) {
      return use(sp, s, l, pos, pl);
    }

    @Override
    public void animateTick(BlockState s, Level l, BlockPos pos, RandomSource r) {
      ambient(sp, s.getValue(LIT), true, l, pos, r);
    }
  }

  /** Two blocks high. The lower half is placed by the player, the upper half follows. */
  static class Tall extends Decor.Prop {
    final Piece sp;
    final Map<Direction, VoxelShape> lo, hi;

    Tall(BlockBehaviour.Properties props, Piece p) {
      super(props, decor(p));
      sp = p;
      lo = Gore.shapes(lower(p.box));
      var u = upper(p.box);
      hi = u == null ? null : Gore.shapes(u);
      registerDefaultState(defaultBlockState().setValue(HALF, DoubleBlockHalf.LOWER));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      super.createBlockStateDefinition(b);
      b.add(HALF);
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
      level.setBlock(pos.above(), state.setValue(HALF, DoubleBlockHalf.UPPER), 3);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      var d = s.getValue(FACING);
      if (s.getValue(HALF) == DoubleBlockHalf.LOWER) return lo.getOrDefault(d, Shapes.block());
      return hi == null ? Shapes.empty() : hi.getOrDefault(d, Shapes.block());
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos, Direction dir, BlockPos other, BlockState otherState, RandomSource r) {
      boolean low = state.getValue(HALF) == DoubleBlockHalf.LOWER;
      if (dir.getAxis() == Direction.Axis.Y && low == (dir == Direction.UP)) {
        if (!otherState.is(this) || (otherState.getValue(HALF) == DoubleBlockHalf.LOWER) == low) return Blocks.AIR.defaultBlockState();
        return state;
      }
      return state;
    }

    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
      if (!level.isClientSide() && player.preventsBlockDrops() && state.getValue(HALF) == DoubleBlockHalf.UPPER) {
        var low = pos.below();
        var s = level.getBlockState(low);
        if (s.is(this) && s.getValue(HALF) == DoubleBlockHalf.LOWER) {
          level.setBlock(low, Blocks.AIR.defaultBlockState(), 35);
          level.levelEvent(player, 2001, low, Block.getId(s));
        }
      }
      return super.playerWillDestroy(level, pos, state, player);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState s, Level l, BlockPos pos, Player pl, BlockHitResult hit) {
      return use(sp, s, l, pos, pl);
    }

    @Override
    public void animateTick(BlockState s, Level l, BlockPos pos, RandomSource r) {
      ambient(sp, true, s.getValue(HALF) == DoubleBlockHalf.UPPER, l, pos, r);
    }
  }

  /** A tall piece that burns: the halves share the lit property. */
  static class TallGlow extends Tall {
    TallGlow(BlockBehaviour.Properties props, Piece p) {
      super(props, p);
      registerDefaultState(defaultBlockState().setValue(LIT, true));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      super.createBlockStateDefinition(b);
      b.add(LIT);
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity by, ItemStack stack) {
      level.setBlock(pos.above(), state.setValue(HALF, DoubleBlockHalf.UPPER).setValue(LIT, state.getValue(LIT)), 3);
    }

    @Override
    public void animateTick(BlockState s, Level l, BlockPos pos, RandomSource r) {
      ambient(sp, s.getValue(LIT), s.getValue(HALF) == DoubleBlockHalf.UPPER, l, pos, r);
    }
  }
}
