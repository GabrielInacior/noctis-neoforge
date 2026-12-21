package br.noctis;

import com.mojang.datafixers.util.Either;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePiecesBuilder;
import net.minecraft.world.level.levelgen.structure.structures.JigsawStructure;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * {@code noctis:grounded}: a jigsaw structure that sits on the ground instead of asking the terrain to rise under it.
 *
 * <p>Vanilla's {@code beard_thin} and {@code beard_box} adaptation adds terrain density in a kernel of 12 blocks round every rigid
 * piece. Where the ground falls away more than that (a slope, a cliff, a coast) the density hangs in the air: a slab of dirt and stone
 * floats under the building. The same structures are rigid and sampled for height at one point only, so on a slope half of a 128-block
 * castle stands on air. This type keeps the jigsaw assembly of the same JSON and changes only what the terrain does:
 *
 * <ol>
 *   <li>the whole assembled structure is shifted so its floor layer sits at a quantile of the ground heights sampled under every piece
 *       (not the single centre point);
 *   <li>a site is refused (no structure there) when the ground is too steep for the shape, when too much of it is under water, or when
 *       the pillars needed under the building would be longer than {@code max_fill};
 *   <li>a first piece ({@link GroundPiece} carve) clears terrain above the floor inside the footprint and on a 1:1 embankment round it;
 *   <li>a last piece (fill) extends every column that rests on nothing down to the ground with the block it stands on, so the
 *       structure has real foundations that follow the terrain. No terrain density is added anywhere.
 * </ol>
 *
 * <p>JSON: the jigsaw fields at the top level plus {@code "ground": {layer, max_fill, max_cut, max_wet, pad, depth, quantile, fallback}}.
 * {@code dry} (default false) refuses a start whose chunk centre, or any of four points 11 blocks from it, has a liquid column over the ground
 * (world surface above the ocean floor), so a pack camp, a den or a hold never rises out of a lake or a blood pool; {@code max_wet} bounds the
 * low-lying share of the rest. {@code layer} is the template layer that replaces the top block of the ground (the template's G + 1, equal to minus the start height).
 */
final class Grounded extends Structure {
  record Rules(int layer, int maxFill, int maxCut, int maxWet, int pad, int depth, float quantile, String fallback, boolean dry) {
    static final Codec<Rules> CODEC =
        RecordCodecBuilder.create(
            i ->
                i.group(
                        Codec.INT.fieldOf("layer").forGetter(Rules::layer),
                        Codec.INT.optionalFieldOf("max_fill", 16).forGetter(Rules::maxFill),
                        Codec.INT.optionalFieldOf("max_cut", 12).forGetter(Rules::maxCut),
                        Codec.INT.optionalFieldOf("max_wet", 30).forGetter(Rules::maxWet),
                        Codec.INT.optionalFieldOf("pad", 6).forGetter(Rules::pad),
                        Codec.INT.optionalFieldOf("depth", 40).forGetter(Rules::depth),
                        Codec.FLOAT.optionalFieldOf("quantile", 0.5f).forGetter(Rules::quantile),
                        Codec.STRING.optionalFieldOf("fallback", "minecraft:stone_bricks").forGetter(Rules::fallback),
                        Codec.BOOL.optionalFieldOf("dry", false).forGetter(Rules::dry))
                    .apply(i, Rules::new));
  }

  static final MapCodec<Grounded> CODEC =
      RecordCodecBuilder.mapCodec(
          i ->
              i.group(JigsawStructure.CODEC.forGetter(g -> g.jigsaw), Rules.CODEC.fieldOf("ground").forGetter(g -> g.rules))
                  .apply(i, Grounded::new));
  static final DeferredRegister<StructureType<?>> TYPES = DeferredRegister.create(Registries.STRUCTURE_TYPE, "noctis");
  static final DeferredHolder<StructureType<?>, StructureType<Grounded>> TYPE = TYPES.register("grounded", () -> () -> CODEC);
  static final DeferredRegister<StructurePieceType> PIECES = DeferredRegister.create(Registries.STRUCTURE_PIECE, "noctis");
  static final DeferredHolder<StructurePieceType, StructurePieceType> GROUND_PIECE =
      PIECES.register("ground", () -> (StructurePieceType) (ctx, tag) -> new GroundPiece(tag));

  /** Sites accepted and refused since the game started, by reason (read by the capture scene, never by the game). */
  static final java.util.concurrent.ConcurrentHashMap<String, Integer> OUTCOME = new java.util.concurrent.ConcurrentHashMap<>();

  static final List<String> REFUSED = java.util.Collections.synchronizedList(new ArrayList<>());

  /** Cost counters of the start search (docs/PERFORMANCE.md): calls, sites dropped by the biome and by the water rule, assemblies, and nanoseconds of each stage. */
  static final java.util.concurrent.atomic.LongAdder CALLS = new java.util.concurrent.atomic.LongAdder(),
      BIOME_NO = new java.util.concurrent.atomic.LongAdder(),
      PRE_NO = new java.util.concurrent.atomic.LongAdder(),
      DRY_NO = new java.util.concurrent.atomic.LongAdder(),
      ASSEMBLED = new java.util.concurrent.atomic.LongAdder(),
      DRY_NS = new java.util.concurrent.atomic.LongAdder(),
      ASSEMBLE_NS = new java.util.concurrent.atomic.LongAdder(),
      SURVEY_NS = new java.util.concurrent.atomic.LongAdder(),
      SAMPLES = new java.util.concurrent.atomic.LongAdder(),
      JIGSAW_NS = new java.util.concurrent.atomic.LongAdder();

  /** Where the sites that passed the biome check stood against the corner of their chunk (the cost harness only). */
  static final List<int[]> OFFSETS = java.util.Collections.synchronizedList(new ArrayList<>());

  final JigsawStructure jigsaw;
  final Rules rules;

  Grounded(JigsawStructure jigsaw, Rules rules) {
    super(jigsaw.getModifiedStructureSettings());
    this.jigsaw = jigsaw;
    this.rules = rules;
  }

  static void init(IEventBus bus) {
    TYPES.register(bus);
    PIECES.register(bus);
  }

  /** What the survey of a site decided; exposed so the GameTest and the capture tools can read the same numbers. */
  record Survey(boolean ok, String why, int floorY, int shift, int fillP90, int cutP90, int wetPct, int samples) {}

  @Override
  public Optional<GenerationStub> findGenerationPoint(GenerationContext context) {
    CALLS.increment();
    // The start of the jigsaw projects its height from the noise (3 to 10 ms) before anyone asks for the biome, and most candidate chunks of a
    // rare structure are in the wrong biome. Look at the biome round the chunk first, at several heights; the real check below still decides.
    if (!NO_PRECHECK && !plausibleBiome(context)) {
      PRE_NO.increment();
      return Optional.empty();
    }
    long j0 = System.nanoTime();
    var stub = jigsaw.findGenerationPoint(context);
    JIGSAW_NS.add(System.nanoTime() - j0);
    if (stub.isEmpty()) return stub;
    // Vanilla asks for the biome after findGenerationPoint. Ask first: a site in the wrong biome is dropped anyway, and surveying it would cost
    // two hundred height samples and count as a refusal in the statistics.
    BlockPos at = stub.get().position();
    if (!context.validBiome().test(context.chunkGenerator().getBiomeSource().getNoiseBiome(net.minecraft.core.QuartPos.fromBlock(at.getX()), net.minecraft.core.QuartPos.fromBlock(at.getY()), net.minecraft.core.QuartPos.fromBlock(at.getZ()), context.randomState().sampler())))
    {
      BIOME_NO.increment();
      return Optional.empty();
    }
    if (Perf.ON) OFFSETS.add(new int[] {at.getX() - context.chunkPos().getMinBlockX(), at.getY(), at.getZ() - context.chunkPos().getMinBlockZ()});
    if (rules.dry()) {
      long d0 = System.nanoTime();
      boolean flooded = floodedAround(context);
      DRY_NS.add(System.nanoTime() - d0);
      if (flooded) {
        DRY_NO.increment();
        OUTCOME.merge("flooded", 1, Integer::sum);
        return Optional.empty();
      }
    }
    long a0 = System.nanoTime();
    StructurePiecesBuilder builder = stub.get().getPiecesBuilder();
    List<StructurePiece> pieces = new ArrayList<>(builder.build().pieces());
    ASSEMBLE_NS.add(System.nanoTime() - a0);
    ASSEMBLED.increment();
    if (pieces.isEmpty()) return Optional.empty();
    int floor0 = pieces.get(0).getBoundingBox().minY() + rules.layer() - 1; // the template's G layer, which replaces the top block of the ground
    List<int[]> rects = new ArrayList<>();
    Set<Long> seen = new HashSet<>();
    for (StructurePiece p : pieces) {
      BoundingBox b = p.getBoundingBox();
      long key = ((((long) b.minX() * 31 + b.minZ()) * 31 + b.maxX()) * 31 + b.maxZ()) * 31 + b.minY();
      if (seen.add(key)) rects.add(new int[] {b.minX(), b.minZ(), b.maxX(), b.maxZ(), b.minY()});
    }
    ChunkGenerator gen = context.chunkGenerator();
    int sea = gen.getSeaLevel();
    long s0 = System.nanoTime();
    // The height of a column costs a whole noise evaluation (3 to 10 ms, measured), and a site that cannot be built on is the common case: a
    // coarse pass over a quarter of the columns throws out a hopeless site first, and the full pass reuses every column the coarse pass read.
    Map<Long, Integer> memo = new HashMap<>();
    Ground ground = (x, z) -> memo.computeIfAbsent(((long) x << 32) ^ (z & 0xffffffffL), k -> gen.getBaseHeight(x, z, Heightmap.Types.OCEAN_FLOOR_WG, context.heightAccessor(), context.randomState()));
    Survey coarse = survey(rects, floor0, rules, ground, sea, 2);
    Survey s = hopeless(coarse, rules) ? coarse : survey(rects, floor0, rules, ground, sea, 1);
    SURVEY_NS.add(System.nanoTime() - s0);
    SAMPLES.add(memo.size());
    var self = context.registryAccess().lookupOrThrow(Registries.STRUCTURE).getKey(this);
    OUTCOME.merge((self == null ? "?" : self.getPath()) + (s.ok() ? " accepted" : " refused " + s.why().split(" ")[0]), 1, Integer::sum);
    if (!s.ok() && REFUSED.size() < 4000) REFUSED.add((self == null ? "?" : self.getPath()) + " " + s + " at " + context.chunkPos());
    if (!s.ok()) return Optional.empty();
    builder.offsetPiecesVertically(s.shift());
    BoundingBox all = builder.getBoundingBox();
    if (all.maxY() >= context.heightAccessor().getMaxY() - 2 || all.minY() <= context.heightAccessor().getMinY() + 2) return Optional.empty();
    int[] flat = new int[rects.size() * 5];
    int minX = Integer.MAX_VALUE, minZ = Integer.MAX_VALUE, maxX = Integer.MIN_VALUE, maxZ = Integer.MIN_VALUE;
    for (int k = 0; k < rects.size(); k++) {
      int[] r = rects.get(k);
      flat[k * 5] = r[0];
      flat[k * 5 + 1] = r[1];
      flat[k * 5 + 2] = r[2];
      flat[k * 5 + 3] = r[3];
      flat[k * 5 + 4] = r[4] + s.shift();
      minX = Math.min(minX, r[0]);
      minZ = Math.min(minZ, r[1]);
      maxX = Math.max(maxX, r[2]);
      maxZ = Math.max(maxZ, r[3]);
    }
    BoundingBox zone =
        new BoundingBox(minX - rules.pad(), Math.max(context.heightAccessor().getMinY(), s.floorY() - rules.depth() - rules.layer()), minZ - rules.pad(), maxX + rules.pad(), Math.min(context.heightAccessor().getMaxY(), all.maxY()), maxZ + rules.pad());
    StructurePiecesBuilder out = new StructurePiecesBuilder();
    out.addPiece(new GroundPiece(zone, false, s.floorY(), rules, flat));
    for (StructurePiece p : builder.build().pieces()) out.addPiece(p);
    out.addPiece(new GroundPiece(zone, true, s.floorY(), rules, flat));
    return Optional.of(new GenerationStub(stub.get().position().above(s.shift()), Either.right(out)));
  }

  /** The cost harness can switch the biome precheck off to measure what it saves (-PnoctisNoPre). */
  private static final boolean NO_PRECHECK = Boolean.getBoolean("noctis.nopre");

  /** Heights at which a surface biome may be looked up: the site is not known yet, so the search asks at several (measured sites stand at 38 to 118). */
  private static final int[] PROBE_Y = {40, 64, 90, 118};
  /** Offsets from the chunk corner: the start piece sits up to 26 blocks from it (measured), so a 3 x 3 lattice 32 apart covers the ground it may stand on. */
  private static final int[] PROBE_XZ = {-24, 8, 40};

  /** False only when no point of that lattice, at none of the heights, is in a biome the structure accepts. */
  private boolean plausibleBiome(GenerationContext c) {
    var source = c.chunkGenerator().getBiomeSource();
    var sampler = c.randomState().sampler();
    int x0 = c.chunkPos().getMinBlockX(), z0 = c.chunkPos().getMinBlockZ();
    for (int dx : PROBE_XZ)
      for (int dz : PROBE_XZ)
        for (int y : PROBE_Y)
          if (c.validBiome().test(source.getNoiseBiome(net.minecraft.core.QuartPos.fromBlock(x0 + dx), net.minecraft.core.QuartPos.fromBlock(y), net.minecraft.core.QuartPos.fromBlock(z0 + dz), sampler))) return true;
    return false;
  }

  /** True when the middle of the chunk or one of four points round it has a liquid column over the ground. */
  private static boolean floodedAround(GenerationContext c) {
    int cx = c.chunkPos().getMiddleBlockX(), cz = c.chunkPos().getMiddleBlockZ();
    int[][] at = {{0, 0}, {11, 0}, {-11, 0}, {0, 11}, {0, -11}};
    for (int[] d : at) {
      int top = c.chunkGenerator().getFirstOccupiedHeight(cx + d[0], cz + d[1], Heightmap.Types.WORLD_SURFACE_WG, c.heightAccessor(), c.randomState());
      int floor = c.chunkGenerator().getFirstOccupiedHeight(cx + d[0], cz + d[1], Heightmap.Types.OCEAN_FLOOR_WG, c.heightAccessor(), c.randomState());
      if (top > floor) return true;
    }
    return false;
  }

  interface Ground {
    int height(int x, int z);
  }

  /**
   * Decides where the floor layer goes and whether the site is acceptable. {@code rects} are {minX, minZ, maxX, maxZ, minY} of the
   * pieces; {@code floor0} is the world Y of the floor layer before the shift. Pure function of the heights, so it can be tested.
   */
  static Survey survey(List<int[]> rects, int floor0, Rules rules, Ground ground, int sea) {
    return survey(rects, floor0, rules, ground, sea, 1);
  }

  /** True when a survey is so far outside the limits that a finer one cannot bring the site back (a coarse pass only: a quarter of the columns). */
  static boolean hopeless(Survey s, Rules rules) {
    if (s.ok() || s.samples() == 0) return false;
    return s.fillP90() > rules.maxFill() * 1.6 + 4 || s.cutP90() > rules.maxCut() * 1.6 + 4 || s.wetPct() > rules.maxWet() + 25;
  }

  /** As above with the grid {@code stride} times coarser (1 is the grid of the real survey; 2 reads a quarter of its columns). */
  static Survey survey(List<int[]> rects, int floor0, Rules rules, Ground ground, int sea, int stride) {
    List<Integer> tops = new ArrayList<>();
    List<Integer> bottoms = new ArrayList<>();
    int wet = 0;
    Set<Long> done = new HashSet<>();
    long area = 0;
    for (int[] r : rects) area += (long) (r[2] - r[0] + 1) * (r[3] - r[1] + 1);
    int step = stride * (int) Math.max(6, Math.ceil(Math.sqrt(Math.max(area, 1) / 80.0)));
    int bottomShift = 0;
    for (int[] r : rects) {
      for (int x = r[0]; x <= r[2] + step - 1; x += step) {
        for (int z = r[1]; z <= r[3] + step - 1; z += step) {
          int xx = Math.min(x, r[2]), zz = Math.min(z, r[3]);
          if (!done.add(((long) xx << 32) ^ (zz & 0xffffffffL))) continue;
          int h = ground.height(xx, zz) - 1;
          tops.add(h);
          bottoms.add(r[4]);
          if (h < sea - 1) wet++;
        }
      }
    }
    int n = tops.size();
    if (n == 0) return new Survey(false, "no samples", 0, 0, 0, 0, 0, 0);
    List<Integer> sorted = new ArrayList<>(tops);
    sorted.sort(Integer::compare);
    int floor = sorted.get(Math.min(n - 1, Math.max(0, Math.round(rules.quantile() * (n - 1)))));
    int shift = floor - floor0;
    List<Integer> fills = new ArrayList<>(), cuts = new ArrayList<>();
    for (int k = 0; k < n; k++) {
      int bottom = bottoms.get(k) + shift;
      fills.add(Math.max(0, bottom - 1 - tops.get(k)));
      cuts.add(Math.max(0, tops.get(k) - floor));
    }
    fills.sort(Integer::compare);
    cuts.sort(Integer::compare);
    int p90 = (int) Math.min(n - 1, Math.ceil(n * 0.9) - 1);
    int fillP90 = fills.get(p90), cutP90 = cuts.get(p90);
    int wetPct = wet * 100 / n;
    String why = "";
    if (fillP90 > rules.maxFill()) why = "fill " + fillP90;
    else if (cutP90 > rules.maxCut()) why = "cut " + cutP90;
    else if (wetPct > rules.maxWet()) why = "wet " + wetPct;
    return new Survey(why.isEmpty(), why, floor, shift, fillP90, cutP90, wetPct, n);
  }

  @Override
  public StructureType<?> type() {
    return TYPE.get();
  }

  /** Carve (first) or fill (last) round the footprint of a grounded structure. */
  static final class GroundPiece extends StructurePiece {
    final boolean fill;
    final int floorY;
    final int[] rects;
    final int pad, layer, depth;
    final String fallback;

    GroundPiece(BoundingBox zone, boolean fill, int floorY, Rules rules, int[] rects) {
      super(GROUND_PIECE.get(), 0, zone);
      this.fill = fill;
      this.floorY = floorY;
      this.rects = rects;
      this.pad = rules.pad();
      this.layer = rules.layer();
      this.depth = rules.depth();
      this.fallback = rules.fallback();
    }

    GroundPiece(CompoundTag tag) {
      super(GROUND_PIECE.get(), tag);
      this.fill = tag.getBooleanOr("F", false);
      this.floorY = tag.getIntOr("Y", 0);
      this.rects = tag.getIntArray("R").orElse(new int[0]);
      this.pad = tag.getIntOr("P", 6);
      this.layer = tag.getIntOr("L", 0);
      this.depth = tag.getIntOr("D", 40);
      this.fallback = tag.getStringOr("B", "minecraft:stone_bricks");
    }

    @Override
    protected void addAdditionalSaveData(StructurePieceSerializationContext context, CompoundTag tag) {
      tag.putBoolean("F", fill);
      tag.putInt("Y", floorY);
      tag.putIntArray("R", rects);
      tag.putInt("P", pad);
      tag.putInt("L", layer);
      tag.putInt("D", depth);
      tag.putString("B", fallback);
    }

    /** Chebyshev distance of a column to the nearest footprint rectangle (0 inside), or -1 when farther than the pad. */
    int distance(int x, int z) {
      int best = Integer.MAX_VALUE;
      for (int k = 0; k < rects.length; k += 5) {
        int dx = Math.max(0, Math.max(rects[k] - x, x - rects[k + 2]));
        int dz = Math.max(0, Math.max(rects[k + 1] - z, z - rects[k + 3]));
        best = Math.min(best, Math.max(dx, dz));
        if (best == 0) return 0;
      }
      return best <= pad ? best : -1;
    }

    /** The lowest template Y of the rectangles that contain a column, or Integer.MAX_VALUE. */
    int bottom(int x, int z) {
      int best = Integer.MAX_VALUE;
      for (int k = 0; k < rects.length; k += 5)
        if (x >= rects[k] && x <= rects[k + 2] && z >= rects[k + 1] && z <= rects[k + 3]) best = Math.min(best, rects[k + 4]);
      return best;
    }

    static boolean solid(BlockState s) {
      return !s.isAir() && s.getFluidState().isEmpty() && !s.canBeReplaced();
    }

    @Override
    public void postProcess(WorldGenLevel level, StructureManager structures, ChunkGenerator generator, RandomSource random, BoundingBox chunkBB, ChunkPos chunkPos, BlockPos reference) {
      int x0 = Math.max(chunkBB.minX(), boundingBox.minX()), x1 = Math.min(chunkBB.maxX(), boundingBox.maxX());
      int z0 = Math.max(chunkBB.minZ(), boundingBox.minZ()), z1 = Math.min(chunkBB.maxZ(), boundingBox.maxZ());
      var pos = new BlockPos.MutableBlockPos();
      BlockState fb = BuiltInRegistries.BLOCK.getValue(Identifier.parse(fallback)).defaultBlockState();
      int minY = level.getMinY();
      // A chunk that is already a LevelChunk (a piece placed into a loaded world) may not have this map yet, and asking for it logs "Unprimed heightmap" in development.
      if (!fill && level.getChunk(chunkPos.x(), chunkPos.z()) instanceof net.minecraft.world.level.chunk.ChunkAccess ca && !ca.hasPrimedHeightmap(Heightmap.Types.WORLD_SURFACE_WG))
        Heightmap.primeHeightmaps(ca, java.util.EnumSet.of(Heightmap.Types.WORLD_SURFACE_WG));
      for (int x = x0; x <= x1; x++) {
        for (int z = z0; z <= z1; z++) {
          int d = distance(x, z);
          if (d < 0) continue;
          if (!fill) {
            int top = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z);
            int limit = floorY + d;
            for (int y = top; y > limit; y--) {
              pos.set(x, y, z);
              BlockState s = level.getBlockState(pos);
              if (!s.isAir() && s.getFluidState().isEmpty()) level.setBlock(pos, Blocks.AIR.defaultBlockState(), 2);
            }
          } else if (d == 0) {
            int bottom = bottom(x, z);
            if (bottom == Integer.MAX_VALUE) continue;
            int start = Integer.MIN_VALUE;
            for (int y = bottom; y <= bottom + 24 && y < level.getMaxY(); y++) {
              if (solid(level.getBlockState(pos.set(x, y, z)))) {
                start = y;
                break;
              }
            }
            if (start == Integer.MIN_VALUE) continue;
            bottom = start;
            BlockState below = level.getBlockState(pos.set(x, bottom, z));
            BlockState mat = below.isCollisionShapeFullBlock(level, pos) && !below.hasBlockEntity() ? below : fb;
            if (mat.is(Blocks.GRASS_BLOCK) || mat.is(Blocks.PODZOL) || mat.is(Blocks.MYCELIUM) || mat.is(Blocks.DIRT_PATH) || mat.is(Blocks.COARSE_DIRT)) mat = Blocks.DIRT.defaultBlockState();
            for (int y = bottom - 1, n = 0; y >= minY && n < depth; y--, n++) {
              pos.set(x, y, z);
              BlockState s = level.getBlockState(pos);
              if (solid(s)) break;
              level.setBlock(pos, mat, 2);
            }
          }
        }
      }
    }
  }
}
