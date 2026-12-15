package br.noctis;

import com.mojang.serialization.MapCodec;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.IntegerProperty;

/** One normal glass pane per block. Art is derived from the arrangement, never the item stack. */
final class Lancet extends IronBarsBlock {
  static final IntegerProperty PART = IntegerProperty.create("part", 0, 30);
  static final MapCodec<Lancet> CODEC = simpleCodec(Lancet::new);
  static final String[] IDS = {"vesper_chalice", "vesper_moon", "frost_moon", "dawn_sun"};

  static void init() {
    for (String id : IDS) {
      var b =
          Foundry.BLOCKS.registerBlock(
              id,
              Lancet::new,
              p ->
                  p.strength(.35f)
                      .noOcclusion()
                      .sound(SoundType.GLASS)
                      .isViewBlocking((s, l, v) -> false));
      Foundry.items.put(id, Noctis.ITEMS.registerSimpleBlockItem(id, b));
    }
  }

  Lancet(BlockBehaviour.Properties props) {
    super(props);
    registerDefaultState(defaultBlockState().setValue(PART, 15));
  }

  @Override
  public MapCodec<Lancet> codec() {
    return CODEC;
  }

  @Override
  protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
    super.createBlockStateDefinition(b);
    b.add(PART);
  }

  @Override
  public void setPlacedBy(
      Level l, BlockPos pos, BlockState state, LivingEntity by, ItemStack stack) {
    if (!l.isClientSide()) l.scheduleTick(pos, this, 1);
  }

  @Override
  protected BlockState updateShape(
      BlockState s,
      LevelReader l,
      ScheduledTickAccess ticks,
      BlockPos p,
      Direction side,
      BlockPos other,
      BlockState next,
      RandomSource rng) {
    if (!l.isClientSide())
      ticks.scheduleTick(p, this, 1);
    return super.updateShape(s, l, ticks, p, side, other, next, rng);
  }

  // A tile change uses flag 16 to avoid recursively scheduling its neighbours.
  @Override
  protected void tick(BlockState s, ServerLevel l, BlockPos p, RandomSource rng) {
    boolean alongX = l.getBlockState(p.east()).is(this) || l.getBlockState(p.west()).is(this);
    var axis = alongX ? Direction.WEST : Direction.NORTH;
    Set<BlockPos> panes = new HashSet<>();
    var todo = new ArrayDeque<BlockPos>();
    todo.add(p);
    while (!todo.isEmpty() && panes.size() <= 256) {
      BlockPos v = todo.removeFirst();
      if (panes.contains(v) || !l.hasChunkAt(v) || !l.getBlockState(v).is(this)) continue;
      panes.add(v);
      todo.add(v.relative(axis));
      todo.add(v.relative(axis.getOpposite()));
      todo.add(v.above());
      todo.add(v.below());
    }
    // Oversized walls are left unchanged to avoid overlapping updates at the flood-fill boundary.
    if (panes.size() > 256) return;
    var order =
        Comparator.<BlockPos>comparingInt(BlockPos::getY)
            .thenComparingInt(v -> alongX ? -v.getX() : -v.getZ());
    var sorted = panes.stream().sorted(order).toList();
    for (int height : new int[] {5, 3})
      for (var v : sorted) {
        if (!panes.contains(v)) continue;
        boolean fits = true;
        for (int k = 0; k < 3 * height; k++)
          if (!panes.contains(v.relative(axis, k % 3).above(k / 3))) {
            fits = false;
            break;
          }
        if (!fits) continue;
        for (int k = 0; k < 3 * height; k++) {
          var target = v.relative(axis, k % 3).above(k / 3);
          paint(l, target, height == 5 ? k : 16 + k);
          panes.remove(target);
        }
      }
    for (var v : sorted)
      if (panes.contains(v)) {
        boolean a = panes.contains(v.relative(axis.getOpposite())),
            b = panes.contains(v.relative(axis));
        boolean below = panes.contains(v.below()), above = panes.contains(v.above());
        int id =
            a || b
                ? (!a ? 25 : !b ? 27 : 26)
                : above || below ? (!below ? 28 : !above ? 30 : 29) : 15;
        paint(l, v, id);
      }
  }

  private void paint(ServerLevel l, BlockPos v, int part) {
    var state = l.getBlockState(v);
    if (state.is(this) && state.getValue(PART) != part)
      l.setBlock(v, state.setValue(PART, part), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
  }

  @Override
  protected BlockState rotate(BlockState state, Rotation rot) {
    var rotated = super.rotate(state, rot);
    Direction right =
        state.getValue(EAST) || state.getValue(WEST) ? Direction.WEST : Direction.NORTH;
    Direction rotatedRight = rot.rotate(right);
    if (rotatedRight == Direction.EAST || rotatedRight == Direction.SOUTH) {
      int k = state.getValue(PART);
      if (k < 15) k = k / 3 * 3 + 2 - k % 3;
      else if (k >= 16 && k < 25) k = (k - 16) / 3 * 3 + 18 - (k - 16) % 3;
      else if (k >= 25 && k <= 27) k = 52 - k;
      rotated = rotated.setValue(PART, k);
    }
    return rotated;
  }
}
