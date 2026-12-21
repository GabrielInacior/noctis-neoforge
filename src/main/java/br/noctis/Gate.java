package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.InsideBlockEffectApplier;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The Crimson Gate, the only way into Gehena. Build a rectangular frame of Profane Obsidian
 * (inside 2x3 up to 9x12, standing upright), then use an attuned Pilgrim Key on the frame. Blood
 * rises through the frame for six seconds, with thunder and a spiral of sparks, and the gate
 * opens. Step in and stand for three seconds. Arriving in Gehena raises a return gate.
 */
final class Gate {
  static final EnumProperty<Direction.Axis> AXIS = BlockStateProperties.HORIZONTAL_AXIS;

  record Rite(ServerLevel level, List<BlockPos> inside, Direction.Axis axis, BlockPos low, int width, int height, int start) {}

  static final List<Rite> RITES = new ArrayList<>();

  static void init() {
    var frame = Foundry.BLOCKS.registerSimpleBlock("profane_obsidian", p -> p.strength(50, 1200).requiresCorrectToolForDrops().lightLevel(s -> 3).sound(SoundType.STONE));
    Foundry.items.put("profane_obsidian", ITEMS.registerSimpleBlockItem("profane_obsidian", frame));
    var brazier = Foundry.BLOCKS.registerBlock("blood_brazier", Brazier::new, p -> p.strength(3, 6).lightLevel(s -> 15).noOcclusion().sound(SoundType.METAL));
    Foundry.items.put("blood_brazier", ITEMS.registerSimpleBlockItem("blood_brazier", brazier));
    Foundry.BLOCKS.registerBlock("gehena_portal", Portal::new, p -> p.noCollision().strength(-1, 3600000).lightLevel(s -> 12).noLootTable().sound(SoundType.GLASS).noOcclusion());
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("Gate.tick", Gate::tick));
  }

  static Block frame() {
    return Flora.block("profane_obsidian");
  }

  static Block portal() {
    return Flora.block("gehena_portal");
  }

  // ------------------------------------------------------------------ frame detection

  /** Finds the empty interior of a gate frame containing {@code from}, or null. */
  static Rite scan(ServerLevel l, BlockPos clicked, int start) {
    for (var axis : new Direction.Axis[] {Direction.Axis.X, Direction.Axis.Z}) {
      var side = axis == Direction.Axis.X ? Direction.EAST : Direction.SOUTH;
      for (var seed : new BlockPos[] {clicked.above(), clicked.relative(side), clicked.relative(side.getOpposite()), clicked.below()}) {
        if (!l.isEmptyBlock(seed)) continue;
        var cells = new ArrayList<BlockPos>();
        var seen = new HashSet<BlockPos>();
        var queue = new ArrayDeque<BlockPos>(List.of(seed));
        boolean ok = true;
        while (!queue.isEmpty() && ok) {
          var c = queue.poll();
          if (!seen.add(c)) continue;
          var state = l.getBlockState(c);
          if (state.is(frame())) continue;
          if (!state.isAir() && !state.is(portal())) {
            ok = false;
            break;
          }
          cells.add(c);
          if (cells.size() > 108) ok = false;
          for (var d : new Direction[] {Direction.UP, Direction.DOWN, side, side.getOpposite()}) queue.add(c.relative(d));
        }
        if (!ok || cells.isEmpty()) continue;
        int minY = Integer.MAX_VALUE, maxY = Integer.MIN_VALUE, minH = Integer.MAX_VALUE, maxH = Integer.MIN_VALUE;
        for (var c : cells) {
          int h = axis == Direction.Axis.X ? c.getX() : c.getZ();
          minY = Math.min(minY, c.getY());
          maxY = Math.max(maxY, c.getY());
          minH = Math.min(minH, h);
          maxH = Math.max(maxH, h);
        }
        int w = maxH - minH + 1, height = maxY - minY + 1;
        if (w < 2 || height < 3 || w * height != cells.size()) continue;
        var low = axis == Direction.Axis.X ? new BlockPos(minH, minY, seed.getZ()) : new BlockPos(seed.getX(), minY, minH);
        return new Rite(l, cells, axis, low, w, height, start);
      }
    }
    return null;
  }

  /** Called by the Pilgrim Key when used on a block. */
  static InteractionResult key(UseOnContext ctx) {
    var l = ctx.getLevel();
    if (!(l.getBlockState(ctx.getClickedPos()).is(frame()))) return InteractionResult.PASS;
    if (!(ctx.getPlayer() instanceof ServerPlayer p) || !(l instanceof ServerLevel level)) return InteractionResult.SUCCESS;
    if (get(p, "gateStage") < 3 || Noctis.rank(p) < Noctis.GEHENA) {
      say(p, T.tr("§7The frame is cold. Attune the key with the Cinder Heart and the Void Eye, and reach Blood Level %s.", Noctis.GEHENA));
      return InteractionResult.FAIL;
    }
    if (l.dimension() != Level.OVERWORLD && l.dimension() != Gehena.KEY) {
      say(p, T.tr("§7The gate only opens between the Overworld and Gehena."));
      return InteractionResult.FAIL;
    }
    var rite = scan(level, ctx.getClickedPos(), level.getServer().getTickCount());
    if (rite == null) {
      say(p, T.tr("§7Profane Obsidian must enclose an empty upright space, at least 2 wide and 3 tall."));
      return InteractionResult.FAIL;
    }
    for (var r : RITES) if (r.inside.contains(rite.inside.getFirst())) return InteractionResult.SUCCESS;
    RITES.add(rite);
    level.playSound(null, rite.low, SoundEvents.END_PORTAL_FRAME_FILL, SoundSource.BLOCKS, 2, .5f);
    level.playSound(null, rite.low, SoundEvents.WITHER_SPAWN, SoundSource.BLOCKS, .6f, .5f);
    say(p, T.tr("§4The blood remembers the way."));
    Deeds.award(p, "gate");
    return InteractionResult.SUCCESS;
  }

  // ------------------------------------------------------------------ the opening rite

  static void tick(ServerTickEvent.Post e) {
    if (RITES.isEmpty()) return;
    int now = e.getServer().getTickCount();
    RITES.removeIf(r -> rite(r, now - r.start));
  }

  /** Six seconds of blood rising through the frame. Returns true when finished. */
  static boolean rite(Rite r, int t) {
    var l = r.level;
    double cx = 0, cy = 0, cz = 0;
    for (var c : r.inside) {
      cx += c.getX() + .5;
      cy += c.getY() + .5;
      cz += c.getZ() + .5;
    }
    cx /= r.inside.size();
    cy /= r.inside.size();
    cz /= r.inside.size();
    var blood = new DustParticleOptions(0xb0102a, 1.6f);
    var ember = new DustParticleOptions(0xff3a2a, .9f);
    // A spiral climbing the frame.
    for (int k = 0; k < 3; k++) {
      double a = t * .35 + k * Math.PI * 2 / 3, rad = Math.max(r.width, r.height) * .55;
      double u = Math.cos(a) * rad * .5, v = Math.sin(a) * rad * .5;
      double x = r.axis == Direction.Axis.X ? cx + u : cx, z = r.axis == Direction.Axis.X ? cz : cz + u;
      l.sendParticles(ember, x, cy + v, z, 2, .05, .05, .05, 0);
    }
    // Blood fills from the bottom row up.
    int level = Math.min(r.height, t * r.height / 100 + 1);
    for (var c : r.inside)
      if (c.getY() - r.low.getY() < level && l.getRandom().nextInt(3) == 0)
        l.sendParticles(blood, c.getX() + .5, c.getY() + l.getRandom().nextDouble(), c.getZ() + .5, 1, .25, .1, .25, 0);
    if (t % 20 == 0) {
      l.playSound(null, BlockPos.containing(cx, cy, cz), Sounds.get("gate.heartbeat"), SoundSource.BLOCKS, 3, .8f + t / 300f);
      for (var corner : new BlockPos[] {r.low.below(), r.low.above(r.height)}) l.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, corner.getX() + .5, corner.getY() + .5, corner.getZ() + .5, 10, .3, .3, .3, .02);
    }
    if (t == 60 || t == 90) {
      l.playSound(null, BlockPos.containing(cx, cy, cz), SoundEvents.LIGHTNING_BOLT_THUNDER, SoundSource.WEATHER, 1.5f, .5f);
      l.sendParticles(ParticleTypes.EXPLOSION, cx, cy, cz, 3, .5, .5, .5, 0);
    }
    if (t < 120) return false;
    var state = portal().defaultBlockState().setValue(AXIS, r.axis);
    for (var c : r.inside) l.setBlock(c, state, 18);
    l.playSound(null, BlockPos.containing(cx, cy, cz), Sounds.get("gate.open"), SoundSource.BLOCKS, 3, 1);
    l.sendParticles(blood, cx, cy, cz, 200, r.width * .4, r.height * .4, r.width * .4, 0);
    l.sendParticles(ParticleTypes.EXPLOSION_EMITTER, cx, cy, cz, 1, 0, 0, 0, 0);
    return true;
  }

  // ------------------------------------------------------------------ travel

  /** Builds a small gate around {@code low} on arrival, facing the same axis. */
  static void raise(ServerLevel l, BlockPos low) {
    var frame = frame().defaultBlockState();
    for (int h = -1; h <= 2; h++)
      for (int y = -1; y <= 3; y++) {
        var pos = low.offset(h, y, 0);
        boolean edge = h == -1 || h == 2 || y == -1 || y == 3;
        l.setBlock(pos, edge ? frame : portal().defaultBlockState().setValue(AXIS, Direction.Axis.X), 18);
      }
    for (int h = -2; h <= 3; h++)
      for (int z = -2; z <= 2; z++) {
        var floor = low.offset(h, -1, z);
        if (l.isEmptyBlock(floor)) l.setBlock(floor, frame, 3);
        for (int y = 0; y <= 3; y++) {
          var air = low.offset(h, y, z);
          if (z != 0 && !l.getBlockState(air).isAir()) l.setBlock(air, Blocks.AIR.defaultBlockState(), 3);
        }
      }
    l.setBlock(low.offset(-2, 0, 1), Flora.block("blood_brazier").defaultBlockState(), 3);
    l.setBlock(low.offset(3, 0, 1), Flora.block("blood_brazier").defaultBlockState(), 3);
  }

  static BlockPos findGate(ServerLevel l, BlockPos near) {
    for (var pos : BlockPos.betweenClosed(near.offset(-24, -16, -24), near.offset(24, 16, 24)))
      if (l.getBlockState(pos).is(portal())) return pos.immutable();
    return null;
  }

  static void cross(ServerPlayer p) {
    var from = p.level();
    boolean home = from.dimension() == Gehena.KEY;
    var dest = from.getServer().getLevel(home ? Level.OVERWORLD : Gehena.KEY);
    if (dest == null) return;
    int x = p.getBlockX(), z = p.getBlockZ();
    if (!home) {
      put(p, "gateX", x);
      put(p, "gateZ", z);
    } else {
      x = get(p, "gateX");
      z = get(p, "gateZ");
    }
    dest.getChunk(x >> 4, z >> 4);
    var existing = findGate(dest, new BlockPos(x, 64, z));
    BlockPos arrive;
    if (existing != null) arrive = existing;
    else {
      int y = dest.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
      if (y <= dest.getMinY() + 2 || y > 300) y = 80;
      arrive = new BlockPos(x, y + 1, z);
      raise(dest, arrive);
    }
    data(p).putLong("gate", now(p) + 100);
    p.teleportTo(dest, arrive.getX() + .5, arrive.getY(), arrive.getZ() + 1.6, Set.of(), p.getYRot(), p.getXRot(), true);
    dest.sendParticles(new DustParticleOptions(0xb0102a, 1.6f), p.getX(), p.getY() + 1, p.getZ(), 80, .6, 1, .6, 0);
    dest.playSound(null, p.blockPosition(), Sounds.get("gate.travel"), SoundSource.PLAYERS, 1, 1);
    if (!home) {
      say(p, T.tr("§4GEHENA   §f%s", T.tr(Gehena.HOUSES[Gehena.house(dest, p.blockPosition())])));
      Deeds.award(p, "gehena");
    }
  }

  // ------------------------------------------------------------------ blocks

  static class Portal extends Block {
    static final VoxelShape X = Block.box(0, 0, 6, 16, 16, 10), Z = Block.box(6, 0, 0, 10, 16, 16);

    Portal(BlockBehaviour.Properties p) {
      super(p);
      registerDefaultState(defaultBlockState().setValue(AXIS, Direction.Axis.X));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(AXIS);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return s.getValue(AXIS) == Direction.Axis.X ? X : Z;
    }

    /** Stand inside for three seconds. The gate breaks if its frame is broken. */
    @Override
    protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity, InsideBlockEffectApplier fx, boolean precise) {
      if (!(entity instanceof ServerPlayer p) || active(p, "gate")) return;
      long since = data(p).getLongOr("gateIn", 0);
      long t = now(p);
      if (t - data(p).getLongOr("gateSeen", 0) > 5) since = t;
      data(p).putLong("gateIn", since);
      data(p).putLong("gateSeen", t);
      if (t - since == 20) say(p, T.tr("§4The blood pulls at you..."));
      if (t - since >= 60) {
        data(p).remove("gateIn");
        cross(p);
      }
    }

    @Override
    protected BlockState updateShape(BlockState s, net.minecraft.world.level.LevelReader l, net.minecraft.world.level.ScheduledTickAccess t, BlockPos p, Direction d, BlockPos o, BlockState os, RandomSource r) {
      boolean vertical = d.getAxis() == Direction.Axis.Y;
      boolean side = d.getAxis() == s.getValue(AXIS);
      if ((vertical || side) && !os.is(this) && !os.is(frame())) return Blocks.AIR.defaultBlockState();
      return s;
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource r) {
      if (r.nextInt(3) == 0)
        level.addParticle(new DustParticleOptions(0xb0102a, 1.2f), pos.getX() + r.nextDouble(), pos.getY() + r.nextDouble(), pos.getZ() + r.nextDouble(), 0, -.02, 0);
      if (r.nextInt(12) == 0)
        level.addParticle(ParticleTypes.DRIPPING_LAVA, pos.getX() + r.nextDouble(), pos.getY() + .9, pos.getZ() + r.nextDouble(), 0, 0, 0);
      if (r.nextInt(60) == 0) level.playLocalSound(pos, Sounds.get("gate.ambient"), SoundSource.BLOCKS, .6f, .9f + r.nextFloat() * .2f, false);
    }
  }

  static class Brazier extends Block {
    static final VoxelShape SHAPE = Block.box(2, 0, 2, 14, 14, 14);

    Brazier(BlockBehaviour.Properties p) {
      super(p);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE;
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource r) {
      level.addParticle(ParticleTypes.SOUL_FIRE_FLAME, pos.getX() + .5 + (r.nextDouble() - .5) * .4, pos.getY() + 1, pos.getZ() + .5 + (r.nextDouble() - .5) * .4, 0, .03, 0);
      level.addParticle(new DustParticleOptions(0xff2a3a, 1), pos.getX() + .5, pos.getY() + 1.1, pos.getZ() + .5, 0, .05, 0);
      if (r.nextInt(4) == 0) level.addParticle(ParticleTypes.SMOKE, pos.getX() + .5, pos.getY() + 1.2, pos.getZ() + .5, 0, .05, 0);
    }
  }
}
