package br.noctis;

import static br.noctis.Noctis.*;

import java.util.HashMap;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraft.world.level.material.FlowingFluid;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.HitResult;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.SoundActions;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.level.ChunkEvent;
import net.neoforged.neoforge.fluids.BaseFlowingFluid;
import net.neoforged.neoforge.fluids.FluidType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/**
 * Blood: the only liquid of Gehena that is not fire. It is water for every rule that asks (it is in
 * the water fluid tag: swimming, drowning, boats, farmland, fire, aquatic creatures) but it is red,
 * thick and drinkable by vampires. Gehena has no water at all: the dimension's default fluid is
 * blood, water that features or players put there is turned into blood, and the dimension is dotted
 * with lakes, springs and meandering streams of it (tools/gehena_world.py). Art: tools/blood.py.
 */
final class Blood {
  static final DeferredRegister<FluidType> TYPES = DeferredRegister.create(NeoForgeRegistries.Keys.FLUID_TYPES, "noctis");
  static final DeferredRegister<Fluid> FLUIDS = DeferredRegister.create(Registries.FLUID, "noctis");
  static final DeferredRegister<Feature<?>> FEATURES = DeferredRegister.create(Registries.FEATURE, "noctis");

  static final DeferredHolder<FluidType, FluidType> TYPE = TYPES.register("blood", () -> new FluidType(FluidType.Properties.create()
      .descriptionId("block.noctis.blood")
      .fallDistanceModifier(0F)
      .canExtinguish(true)
      .canConvertToSource(true)
      .supportsBoating(true)
      .sound(SoundActions.BUCKET_FILL, SoundEvents.BUCKET_FILL)
      .sound(SoundActions.BUCKET_EMPTY, SoundEvents.BUCKET_EMPTY)
      .sound(SoundActions.FLUID_VAPORIZE, SoundEvents.FIRE_EXTINGUISH)
      .canHydrate(true)
      .isWaterLike(true)
      .density(1100)
      .viscosity(1200)));

  static DeferredHolder<Fluid, FlowingFluid> SOURCE, FLOWING;

  static BaseFlowingFluid.Properties properties() {
    return new BaseFlowingFluid.Properties(TYPE, SOURCE, FLOWING)
        .block(() -> (LiquidBlock) Flora.block("blood"))
        .bucket(() -> Foundry.item("blood_bucket"))
        .tickRate(5)
        .slopeFindDistance(4)
        .levelDecreasePerBlock(1)
        .explosionResistance(100);
  }

  static void init(IEventBus bus) {
    SOURCE = FLUIDS.register("blood", () -> new BaseFlowingFluid.Source(properties()));
    FLOWING = FLUIDS.register("flowing_blood", () -> new BaseFlowingFluid.Flowing(properties()));
    Foundry.BLOCKS.registerBlock("blood", p -> new LiquidBlock(SOURCE.get(), p), p -> p.mapColor(MapColor.COLOR_RED)
        .replaceable().noCollision().strength(100).pushReaction(PushReaction.DESTROY).noLootTable().liquid());
    Foundry.items.put("blood_bucket", ITEMS.registerItem("blood_bucket", p -> new BucketItem(SOURCE.get(), p), p -> p.craftRemainder(Items.BUCKET).stacksTo(1)));
    FEATURES.register("blood_stream", Brook::new);
    TYPES.register(bus);
    FLUIDS.register(bus);
    FEATURES.register(bus);
    NeoForge.EVENT_BUS.addListener(Blood::convert);
    NeoForge.EVENT_BUS.addListener(Blood::neighbor);
    NeoForge.EVENT_BUS.addListener(Blood::drink);
    NeoForge.EVENT_BUS.addListener(Blood::bottle);
  }

  static BlockState state() {
    return Flora.block("blood").defaultBlockState();
  }

  // ---------------------------------------------------------------- no water in Gehena

  /** Water, flowing water and anything that holds water (waterlogged blocks, kelp, bubble columns). */
  static boolean watery(BlockState st) {
    var fluid = st.getFluidState().getType();
    return fluid == Fluids.WATER || fluid == Fluids.FLOWING_WATER;
  }

  /** The blood that replaces a watery state: a liquid block keeps its level, a waterlogged block dries, a water plant becomes blood. */
  static BlockState swap(BlockState st) {
    if (st.getBlock() instanceof LiquidBlock) return state().setValue(LiquidBlock.LEVEL, st.getValue(LiquidBlock.LEVEL));
    if (st.hasProperty(BlockStateProperties.WATERLOGGED)) return st.setValue(BlockStateProperties.WATERLOGGED, false);
    return state();
  }

  /**
   * Water that features, structures or vanilla pieces hard-code into a new Gehena chunk becomes
   * blood. Sections without water in their palette are skipped, so the scan is cheap.
   */
  static void convert(ChunkEvent.Load e) {
    if (!e.isNewChunk() || !(e.getLevel() instanceof ServerLevel l) || l.dimension() != Gehena.KEY) return;
    var chunk = e.getChunk();
    for (var section : chunk.getSections()) {
      if (section.hasOnlyAir() || !section.maybeHas(Blood::watery)) continue;
      for (int y = 0; y < 16; y++)
        for (int z = 0; z < 16; z++)
          for (int x = 0; x < 16; x++) {
            var st = section.getBlockState(x, y, z);
            if (watery(st)) section.setBlockState(x, y, z, swap(st), false);
          }
    }
    chunk.markUnsaved();
  }

  /** Water a player's bucket, a dispenser or a waterlogging block puts into Gehena turns into blood on the spot. */
  static void neighbor(BlockEvent.NeighborNotifyEvent e) {
    if (!(e.getLevel() instanceof ServerLevel l) || l.dimension() != Gehena.KEY) return;
    var st = e.getState();
    if (watery(st)) l.setBlock(e.getPos(), swap(st), 3);
  }

  // ---------------------------------------------------------------- drinking and bottling

  /** The Blood source block the player is looking at within reach, or null. */
  static BlockPos target(Player p) {
    var from = p.getEyePosition();
    var to = from.add(p.getLookAngle().scale(p.blockInteractionRange()));
    var hit = p.level().clip(new ClipContext(from, to, ClipContext.Block.OUTLINE, ClipContext.Fluid.SOURCE_ONLY, p));
    if (hit.getType() != HitResult.Type.BLOCK) return null;
    var pos = hit.getBlockPos();
    return p.level().getFluidState(pos).getType() == SOURCE.get() ? pos : null;
  }

  /** An empty main hand on a Blood source: a vampire drinks a little, anyone else is sickened. */
  static void drink(PlayerInteractEvent.RightClickBlock e) {
    if (e.getHand() != InteractionHand.MAIN_HAND || !e.getItemStack().isEmpty()) return;
    var player = e.getEntity();
    if (player.isSpectator() || target(player) == null) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    if (!(player instanceof ServerPlayer p) || active(p, "drink")) return;
    data(p).putLong("drink", now(p) + 16);
    if (get(p, "path") != 1) {
      buff(p, MobEffects.NAUSEA, 100, 0);
      p.sendOverlayMessage(T.tr("§7The blood turns your stomach."));
      return;
    }
    if (get(p, "power") >= cap(p)) {
      p.sendOverlayMessage(T.tr("§7You have drunk your fill."));
      return;
    }
    gain(p, 3);
    var level = p.level();
    level.playSound(null, p.blockPosition(), Sounds.get("vampire.feed"), SoundSource.PLAYERS, .5f, 1.4f);
    var eye = p.getEyePosition().add(p.getLookAngle().scale(.6));
    level.sendParticles(new DustParticleOptions(0x8a0018, 1.0f), eye.x, eye.y - .2, eye.z, 8, .15, .1, .15, 0);
  }

  /** A Glass Bottle on Blood fills a Blood Vial and leaves the source untouched: a lake is an endless reserve. */
  static void bottle(PlayerInteractEvent.RightClickItem e) {
    if (!e.getItemStack().is(Items.GLASS_BOTTLE)) return;
    var player = e.getEntity();
    if (player.isSpectator() || target(player) == null) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    if (!(player instanceof ServerPlayer p)) return;
    Foundry.consume(p, e.getItemStack());
    Foundry.reward(p, Foundry.item("blood_vial"));
    p.level().playSound(null, p.blockPosition(), SoundEvents.BOTTLE_FILL, SoundSource.PLAYERS, 1, .8f);
  }

  // ---------------------------------------------------------------- streams

  /**
   * A meandering stream of blood: two arms wander away from a headwater pool, each following the
   * ground, 3 to 5 blocks wide and 2 to 3 deep, and each ends in a round pool. The blood sits below
   * the banks, the bed is blood mud, and any gap in the walls is sealed so nothing runs away. All of
   * it stays inside the 3x3 chunks a feature may write, so a stream is cut short at the edge and
   * simply ends in a pool there. Wired by tools/gehena_world.py as noctis:blood_stream.
   */
  static final class Brook extends Feature<NoneFeatureConfiguration> {
    Brook() {
      super(NoneFeatureConfiguration.CODEC);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
      WorldGenLevel l = ctx.level();
      RandomSource r = ctx.random();
      BlockPos o = ctx.origin();
      int cx = o.getX() & ~15, cz = o.getZ() & ~15;
      Run run = new Run(l, cx - 10, cx + 25, cz - 10, cz + 25);
      run.depth = 2 + r.nextInt(2);
      int[] head = run.probe(o.getX() + .5, o.getZ() + .5, 3.0);
      if (head == null || head[1] - (head[0] - 1) > 3) return false;
      int start = head[0] - 1;
      run.claim(o.getX() + .5, o.getZ() + .5, 3.0, start);
      double heading = r.nextDouble() * Math.PI * 2;
      for (int arm = 0; arm < 2; arm++) {
        double a = heading + (arm == 0 ? 0 : Math.PI + (r.nextDouble() - .5) * .8), curve = 0;
        double px = o.getX() + .5, pz = o.getZ() + .5, lastX = px, lastZ = pz;
        int level = start, steps = 24 + r.nextInt(24), made = 0;
        double phase = r.nextDouble() * 6;
        for (int i = 1; i <= steps; i++) {
          curve = Math.max(-.2, Math.min(.2, curve + (r.nextDouble() - .5) * .14));
          a += curve;
          px += Math.cos(a);
          pz += Math.sin(a);
          double rad = 1.9 + .5 * Math.sin(i * .37 + phase);
          int[] pr = run.probe(px, pz, rad);
          if (pr == null) break;
          int wt = Math.min(level, pr[0] - 1);
          if (pr[1] - wt > 3) break;
          level = wt;
          run.claim(px, pz, rad, wt);
          lastX = px;
          lastZ = pz;
          made++;
        }
        if (made < 8) continue;
        int[] pr = run.probe(lastX, lastZ, 3.4);
        if (pr == null) continue;
        int wt = Math.min(level, pr[0] - 1);
        if (pr[1] - wt <= 3) run.claim(lastX, lastZ, 3.4, wt);
      }
      if (run.water.size() < 40) return false;
      run.build(state(), Flora.block("blood_mud").defaultBlockState());
      return true;
    }

    /** One stream under construction: ground heights read once, channel columns collected, then written. */
    private static final class Run {
      final WorldGenLevel l;
      final int x0, x1, z0, z1;
      final Map<Long, Integer> ground = new HashMap<>();
      final Map<Long, Integer> water = new HashMap<>();
      int depth = 2;

      Run(WorldGenLevel l, int x0, int x1, int z0, int z1) {
        this.l = l;
        this.x0 = x0;
        this.x1 = x1;
        this.z0 = z0;
        this.z1 = z1;
      }

      static long key(int x, int z) {
        return ((long) x << 32) ^ (z & 0xffffffffL);
      }

      /** Top solid block of a column, or MIN_VALUE if the column is outside the region, wet, hollow or part of a structure. */
      int top(int x, int z) {
        if (x < x0 || x > x1 || z < z0 || z > z1) return Integer.MIN_VALUE;
        long k = key(x, z);
        Integer cached = ground.get(k);
        if (cached != null) return cached;
        int y = l.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) - 1;
        var pos = new BlockPos(x, y, z);
        var s = l.getBlockState(pos);
        boolean ok = y > l.getMinY() + 8 && s.isSolid() && s.getFluidState().isEmpty() && !l.getChunk(pos).hasAnyStructureReferences();
        int value = ok ? y : Integer.MIN_VALUE;
        ground.put(k, value);
        return value;
      }

      /** {lowest top within rad + 1.2 of the point, top at the point}, or null if any of those columns is unusable. */
      int[] probe(double px, double pz, double rad) {
        int lo = Integer.MAX_VALUE, reach = (int) Math.ceil(rad + 1.2), cx = (int) Math.floor(px), cz = (int) Math.floor(pz);
        for (int dx = -reach; dx <= reach; dx++)
          for (int dz = -reach; dz <= reach; dz++) {
            int x = cx + dx, z = cz + dz;
            if (Math.hypot(x + .5 - px, z + .5 - pz) > rad + 1.2) continue;
            int t = top(x, z);
            if (t == Integer.MIN_VALUE) return null;
            lo = Math.min(lo, t);
          }
        return new int[] {lo, top(cx, cz)};
      }

      void claim(double px, double pz, double rad, int wt) {
        int reach = (int) Math.ceil(rad), cx = (int) Math.floor(px), cz = (int) Math.floor(pz);
        for (int dx = -reach; dx <= reach; dx++)
          for (int dz = -reach; dz <= reach; dz++) {
            int x = cx + dx, z = cz + dz;
            if (Math.hypot(x + .5 - px, z + .5 - pz) > rad) continue;
            long k = key(x, z);
            Integer old = water.get(k);
            if (old == null || wt < old) water.put(k, wt);
          }
      }

      void put(int x, int y, int z, BlockState s) {
        var pos = new BlockPos(x, y, z);
        if (l.ensureCanWrite(pos)) l.setBlock(pos, s, 2);
      }

      void build(BlockState blood, BlockState bed) {
        var air = Blocks.AIR.defaultBlockState();
        for (var e : water.entrySet()) {
          int x = (int) (e.getKey() >> 32), z = (int) (long) e.getKey(), wt = e.getValue(), g = ground.get(e.getKey());
          for (int y = g; y > wt; y--) put(x, y, z, air);
          for (int y = wt; y > wt - depth; y--) put(x, y, z, blood);
          put(x, wt - depth, z, bed);
        }
        int[][] around = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        for (var e : water.entrySet()) {
          int x = (int) (e.getKey() >> 32), z = (int) (long) e.getKey(), wt = e.getValue();
          for (int[] d : around)
            for (int y = wt; y > wt - depth; y--) {
              var pos = new BlockPos(x + d[0], y, z + d[1]);
              if (!l.ensureCanWrite(pos)) continue;
              var s = l.getBlockState(pos);
              if (!s.isSolid() && s.getFluidState().isEmpty()) l.setBlock(pos, bed, 2);
            }
        }
      }
    }
  }
}
