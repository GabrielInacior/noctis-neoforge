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
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePiecesBuilder;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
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
 *   <li>a last piece (fill) extends every column that rests on nothing down to the ground with the block it stands on, and banks the
 *       natural ground up against the outer walls (an apron of falling slope), so the structure has real foundations that follow the
 *       terrain and never stands on a sheer plinth. No terrain density is added anywhere.
 * </ol>
 *
 * <p>Every dry structure generates in the last decoration step (tools/grounding.py): the carve then removes the trees already grown on its
 * site instead of having trees, disks, springs and basalt columns grow into its rooms afterwards.
 *
 * <p>Survey, carve, fill and apron all follow the {@link Footprint}: the columns the templates really build on at floor level, not the
 * rectangles of the pieces (a jigsaw tile is mostly empty, and a dungeon is mostly underground).
 *
 * <p>{@code anchor: true} is for structures at an absolute height (Nether, End): nothing is surveyed, moved or carved; the columns at the
 * bottom of the structure get a pier down to whatever is solid (through air or the lava sea), and over the End void an inverted crag of
 * {@code fallback} that is deepest in the middle, so the building stands on a torn-off island instead of hanging as a flat slab.
 *
 * <p>JSON: the jigsaw fields at the top level plus {@code "ground": {layer, max_fill, max_cut, max_wet, pad, depth, quantile, fallback}}.
 * {@code dry} (default false) refuses a start whose chunk centre, or any of four points 11 blocks from it, has a liquid column over the ground
 * (world surface above the ocean floor), so a pack camp, a den or a hold never rises out of a lake or a blood pool; {@code max_wet} bounds the
 * low-lying share of the rest. {@code layer} is the template layer that replaces the top block of the ground (the template's G + 1, equal to minus the start height).
 */
final class Grounded extends Structure {
  record Rules(int layer, int maxFill, int maxCut, int maxWet, int pad, int depth, float quantile, String fallback, boolean dry, boolean anchor) {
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
                        Codec.BOOL.optionalFieldOf("dry", false).forGetter(Rules::dry),
                        Codec.BOOL.optionalFieldOf("anchor", false).forGetter(Rules::anchor))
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
    if (rules.anchor()) return anchored(context, stub.get(), builder, pieces);
    Footprint foot = Footprint.of(context.structureTemplateManager(), pieces, floor0);
    if (foot.built == 0) return Optional.empty();
    ChunkGenerator gen = context.chunkGenerator();
    int sea = gen.getSeaLevel();
    long s0 = System.nanoTime();
    // The height of a column costs a whole noise evaluation (3 to 10 ms, measured), and a site that cannot be built on is the common case: a
    // coarse pass over a quarter of the columns throws out a hopeless site first, and the full pass reuses every column the coarse pass read.
    Map<Long, Integer> memo = new HashMap<>();
    Ground ground = (x, z) -> memo.computeIfAbsent(((long) x << 32) ^ (z & 0xffffffffL), k -> gen.getBaseHeight(x, z, Heightmap.Types.OCEAN_FLOOR_WG, context.heightAccessor(), context.randomState()));
    Survey coarse = survey(foot, floor0, rules, ground, sea, 2);
    Survey s = hopeless(coarse, rules) ? coarse : survey(foot, floor0, rules, ground, sea, 1);
    SURVEY_NS.add(System.nanoTime() - s0);
    SAMPLES.add(memo.size());
    var self = context.registryAccess().lookupOrThrow(Registries.STRUCTURE).getKey(this);
    OUTCOME.merge((self == null ? "?" : self.getPath()) + (s.ok() ? " accepted" : " refused " + s.why().split(" ")[0]), 1, Integer::sum);
    if (!s.ok() && REFUSED.size() < 4000) REFUSED.add((self == null ? "?" : self.getPath()) + " " + s + " at " + context.chunkPos());
    if (!s.ok()) return Optional.empty();
    builder.offsetPiecesVertically(s.shift());
    BoundingBox all = builder.getBoundingBox();
    if (all.maxY() >= context.heightAccessor().getMaxY() - 2 || all.minY() <= context.heightAccessor().getMinY() + 2) return Optional.empty();
    // The embankment reaches as far as the drop it has to cover (one and a half blocks down per block out), within reason.
    int pad = Math.min(MAX_PAD, Math.max(rules.pad(), (int) Math.ceil(s.fillP90() / APRON_SLOPE) + TERRACE + 2));
    BoundingBox zone =
        new BoundingBox(foot.x0 - pad, Math.max(context.heightAccessor().getMinY(), s.floorY() - rules.depth() - rules.layer()), foot.z0 - pad,
            foot.x0 + foot.w - 1 + pad, Math.min(context.heightAccessor().getMaxY(), all.maxY()), foot.z0 + foot.d - 1 + pad);
    int[] low = new int[foot.low.length];
    for (int k = 0; k < low.length; k++) low[k] = foot.low[k] == Footprint.NONE ? Footprint.NONE : foot.low[k] + s.shift() - s.floorY();
    StructurePiecesBuilder out = new StructurePiecesBuilder();
    out.addPiece(new GroundPiece(zone, false, s.floorY(), rules, pad, foot, low));
    for (StructurePiece p : builder.build().pieces()) out.addPiece(p);
    out.addPiece(new GroundPiece(zone, true, s.floorY(), rules, pad, foot, low));
    return Optional.of(new GenerationStub(stub.get().position().above(s.shift()), Either.right(out)));
  }

  /** An absolute-height structure: keep its place, add the piers or the crag under it. */
  private Optional<GenerationStub> anchored(GenerationContext context, GenerationStub stub, StructurePiecesBuilder builder, List<StructurePiece> pieces) {
    int floor0 = Footprint.base(context.structureTemplateManager(), pieces);
    Footprint foot = Footprint.of(context.structureTemplateManager(), pieces, floor0);
    if (foot.built == 0) return Optional.of(new GenerationStub(stub.position(), Either.right(builder)));
    int[] low = new int[foot.low.length];
    for (int k = 0; k < low.length; k++) low[k] = foot.low[k] == Footprint.NONE ? Footprint.NONE : foot.low[k] - floor0;
    BoundingBox all = builder.getBoundingBox();
    BoundingBox zone = new BoundingBox(foot.x0, Math.max(context.heightAccessor().getMinY(), floor0 - rules.depth()), foot.z0,
        foot.x0 + foot.w - 1, Math.min(context.heightAccessor().getMaxY(), all.maxY()), foot.z0 + foot.d - 1);
    StructurePiecesBuilder out = new StructurePiecesBuilder();
    for (StructurePiece p : builder.build().pieces()) out.addPiece(p);
    out.addPiece(new GroundPiece(zone, true, floor0, rules, 0, foot, low));
    return Optional.of(new GenerationStub(stub.position(), Either.right(out)));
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

  static final int MAX_PAD = 16, TERRACE = 2, DROWNED = 70; // max_wet from here up: built to stand in the water
  static final double APRON_SLOPE = 1.4;

  /** Template layers round the floor that make a column part of the building at ground level. */
  private static final int BELOW = 1, ABOVE = 3;

  /** The solid cells of one template, by local column; computed once for each loaded template. */
  private static final Map<net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate, int[][]> SOLID = java.util.Collections.synchronizedMap(new java.util.WeakHashMap<>());

  /** {x, z, y...} of every column of a template that holds a solid block. */
  private static int[][] solidColumns(net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate t) {
    int[][] known = SOLID.get(t);
    if (known != null) return known;
    CompoundTag tag = t.save(new CompoundTag());
    var pal = tag.getListOrEmpty("palette");
    if (pal.isEmpty()) pal = tag.getListOrEmpty("palettes").getListOrEmpty(0);
    boolean[] solid = new boolean[pal.size()];
    boolean[] jigsaw = new boolean[pal.size()];
    for (int i = 0; i < solid.length; i++) {
      String n = pal.getCompoundOrEmpty(i).getStringOr("Name", "");
      jigsaw[i] = n.equals("minecraft:jigsaw");
      solid[i] = !airName(n);
    }
    Map<Long, List<Integer>> columns = new java.util.LinkedHashMap<>();
    var blocks = tag.getListOrEmpty("blocks");
    for (int i = 0; i < blocks.size(); i++) {
      CompoundTag b = blocks.getCompoundOrEmpty(i);
      int state = b.getIntOr("state", 0);
      if (jigsaw[state]) {
        String fin = b.getCompoundOrEmpty("nbt").getStringOr("final_state", "minecraft:air");
        if (airName(fin)) continue;
      } else if (!solid[state]) continue;
      var p = b.getListOrEmpty("pos");
      columns.computeIfAbsent(((long) p.getIntOr(0, 0) << 32) | p.getIntOr(2, 0), k -> new ArrayList<>()).add(p.getIntOr(1, 0));
    }
    int[][] out = new int[columns.size()][];
    int n = 0;
    for (var e : columns.entrySet()) {
      int[] c = new int[e.getValue().size() + 2];
      c[0] = (int) (e.getKey() >> 32);
      c[1] = e.getKey().intValue();
      for (int k = 0; k < e.getValue().size(); k++) c[k + 2] = e.getValue().get(k);
      out[n++] = c;
    }
    SOLID.put(t, out);
    return out;
  }

  private static boolean airName(String n) {
    return n.equals("minecraft:air") || n.equals("minecraft:cave_air") || n.equals("minecraft:structure_void") || n.startsWith("minecraft:water") || n.startsWith("minecraft:lava");
  }

  /**
   * The ground plan of an assembled structure before it is shifted: a grid over the columns that hold any block, with the lowest block of
   * each column and whether the column is built at floor level (which is what stands on the ground).
   */
  static final class Footprint {
    static final int NONE = Integer.MIN_VALUE;
    final int x0, z0, w, d, built;
    final int[] low;
    final boolean[] floor;

    private Footprint(int x0, int z0, int w, int d, int[] low, boolean[] floor) {
      this.x0 = x0;
      this.z0 = z0;
      this.w = w;
      this.d = d;
      this.low = low;
      this.floor = floor;
      int n = 0;
      for (boolean f : floor) if (f) n++;
      this.built = n;
    }

    /** The level most columns start at (the lowest of the structure's usual bottoms), for a structure that has no ground line of its own. */
    static int base(net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager templates, List<StructurePiece> pieces) {
      Map<Integer, Integer> histogram = new HashMap<>();
      for (int[] c : columns(templates, pieces, 0).values()) histogram.merge(c[2], 1, Integer::sum);
      return histogram.entrySet().stream().max(Map.Entry.comparingByValue()).map(Map.Entry::getKey).orElse(0);
    }

    private static Map<Long, int[]> columns(net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager templates, List<StructurePiece> pieces, int floor0) {
      Map<Long, int[]> columns = new HashMap<>(); // {x, z, lowest y, built at floor level}
      for (StructurePiece piece : pieces) {
        if (piece instanceof PoolElementStructurePiece pool && pool.getElement() instanceof SinglePoolElement single) {
          var settings = new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setRotation(pool.getRotation());
          BlockPos at = pool.getPosition();
          for (int[] c : solidColumns(templates.getOrCreate(single.getTemplateLocation()))) {
            BlockPos p = net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.calculateRelativePosition(settings, new BlockPos(c[0], 0, c[1])).offset(at);
            int[] col = columns.computeIfAbsent(((long) p.getX() << 32) ^ (p.getZ() & 0xffffffffL), k -> new int[] {p.getX(), p.getZ(), Integer.MAX_VALUE, 0});
            for (int k = 2; k < c.length; k++) {
              int y = at.getY() + c[k];
              col[2] = Math.min(col[2], y);
              if (y >= floor0 - BELOW && y <= floor0 + ABOVE) col[3] = 1;
            }
          }
        }
      }
      return columns;
    }

    static Footprint of(net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager templates, List<StructurePiece> pieces, int floor0) {
      Map<Long, int[]> columns = columns(templates, pieces, floor0);
      int minX = Integer.MAX_VALUE, minZ = Integer.MAX_VALUE, maxX = Integer.MIN_VALUE, maxZ = Integer.MIN_VALUE;
      for (int[] c : columns.values()) {
        if (c[3] == 0) continue;
        minX = Math.min(minX, c[0]);
        maxX = Math.max(maxX, c[0]);
        minZ = Math.min(minZ, c[1]);
        maxZ = Math.max(maxZ, c[1]);
      }
      if (minX > maxX) return new Footprint(0, 0, 0, 0, new int[0], new boolean[0]);
      int w = maxX - minX + 1, d = maxZ - minZ + 1;
      int[] low = new int[w * d];
      boolean[] floor = new boolean[w * d];
      java.util.Arrays.fill(low, NONE);
      for (int[] c : columns.values()) {
        int x = c[0] - minX, z = c[1] - minZ;
        if (x < 0 || z < 0 || x >= w || z >= d) continue;
        low[x * d + z] = c[2];
        floor[x * d + z] = c[3] == 1;
      }
      return new Footprint(minX, minZ, w, d, low, floor);
    }
  }

  /** The survey over the real ground plan: a lattice of the columns built at floor level. */
  static Survey survey(Footprint foot, int floor0, Rules rules, Ground ground, int sea, int stride) {
    int step = stride * (int) Math.max(3, Math.ceil(Math.sqrt(foot.built / 220.0)));
    List<int[]> points = new ArrayList<>();
    for (int x = 0; x < foot.w; x += step)
      for (int z = 0; z < foot.d; z += step)
        if (foot.floor[x * foot.d + z]) points.add(new int[] {foot.x0 + x, foot.z0 + z, Math.max(floor0 - BELOW, foot.low[x * foot.d + z])});
    return judge(points, floor0, rules, ground, sea);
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
    Set<Long> done = new HashSet<>();
    long area = 0;
    for (int[] r : rects) area += (long) (r[2] - r[0] + 1) * (r[3] - r[1] + 1);
    int step = stride * (int) Math.max(6, Math.ceil(Math.sqrt(Math.max(area, 1) / 80.0)));
    List<int[]> points = new ArrayList<>();
    for (int[] r : rects) {
      for (int x = r[0]; x <= r[2] + step - 1; x += step) {
        for (int z = r[1]; z <= r[3] + step - 1; z += step) {
          int xx = Math.min(x, r[2]), zz = Math.min(z, r[3]);
          if (done.add(((long) xx << 32) ^ (zz & 0xffffffffL))) points.add(new int[] {xx, zz, r[4]});
        }
      }
    }
    return judge(points, floor0, rules, ground, sea);
  }

  /** {x, z, template bottom before the shift} samples against the ground. */
  private static Survey judge(List<int[]> points, int floor0, Rules rules, Ground ground, int sea) {
    int n = points.size();
    if (n == 0) return new Survey(false, "no samples", 0, 0, 0, 0, 0, 0);
    int[] tops = new int[n];
    int wet = 0;
    for (int k = 0; k < n; k++) {
      int h = ground.height(points.get(k)[0], points.get(k)[1]) - 1;
      tops[k] = h;
      if (h < sea - 1) wet++;
    }
    int[] sorted = tops.clone();
    java.util.Arrays.sort(sorted);
    int floor = sorted[Math.min(n - 1, Math.max(0, Math.round(rules.quantile() * (n - 1))))];
    // a wet site is floored at the water line (piers go down to the bed), unless the structure is meant to stand drowned
    if (wet * 10 > n && floor < sea - 1 && rules.maxWet() < DROWNED) floor = sea - 1;
    int shift = floor - floor0;
    int[] fills = new int[n], cuts = new int[n];
    for (int k = 0; k < n; k++) {
      fills[k] = Math.max(0, points.get(k)[2] + shift - 1 - tops[k]);
      cuts[k] = Math.max(0, tops[k] - floor);
    }
    java.util.Arrays.sort(fills);
    java.util.Arrays.sort(cuts);
    int p90 = (int) Math.min(n - 1, Math.ceil(n * 0.9) - 1), p98 = (int) Math.min(n - 1, Math.ceil(n * 0.98) - 1);
    int fillP90 = fills[p90], cutP90 = cuts[p90];
    int wetPct = wet * 100 / n;
    String why = "";
    if (fillP90 > rules.maxFill()) why = "fill " + fillP90;
    else if (cutP90 > rules.maxCut()) why = "cut " + cutP90;
    else if (wetPct > rules.maxWet()) why = "wet " + wetPct;
    // a corner over a ravine: nine tenths flat does not excuse a tower standing on a forty block pillar
    else if (fills[p98] > rules.maxFill() + 10) why = "gorge " + fills[p98];
    return new Survey(why.isEmpty(), why, floor, shift, fillP90, cutP90, wetPct, n);
  }

  @Override
  public StructureType<?> type() {
    return TYPE.get();
  }

  /** Carve (first) or fill and bank up (last) round the footprint of a grounded structure. */
  static final class GroundPiece extends StructurePiece {
    final boolean fill;
    final int floorY;
    /** The ground plan: origin and size of the grid, and for each column the lowest block relative to the floor (NONE where empty). */
    final int gx, gz, gw, gd;
    final int[] low;
    /** Which columns are built at floor level. */
    final int[] mask;
    final int pad, depth;
    final String fallback;
    final boolean anchor;
    /** Distance of each column of the grid grown by the pad to the building, in thirds of a block (3 straight, 4 diagonal). */
    private volatile short[] distance;

    GroundPiece(BoundingBox zone, boolean fill, int floorY, Rules rules, int pad, Footprint foot, int[] low) {
      super(GROUND_PIECE.get(), 0, zone);
      this.fill = fill;
      this.floorY = floorY;
      this.gx = foot.x0;
      this.gz = foot.z0;
      this.gw = foot.w;
      this.gd = foot.d;
      this.low = low;
      this.mask = new int[(foot.floor.length + 31) / 32];
      for (int k = 0; k < foot.floor.length; k++) if (foot.floor[k]) mask[k >> 5] |= 1 << (k & 31);
      this.pad = pad;
      this.depth = rules.depth();
      this.fallback = rules.fallback();
      this.anchor = rules.anchor();
    }

    GroundPiece(CompoundTag tag) {
      super(GROUND_PIECE.get(), tag);
      this.fill = tag.getBooleanOr("F", false);
      this.floorY = tag.getIntOr("Y", 0);
      int[] g = tag.getIntArray("G").orElse(new int[4]);
      this.gx = g[0];
      this.gz = g[1];
      this.gw = g[2];
      this.gd = g[3];
      this.low = tag.getIntArray("LW").orElse(new int[gw * gd]);
      this.mask = tag.getIntArray("M").orElse(new int[(gw * gd + 31) / 32]);
      this.pad = tag.getIntOr("P", 6);
      this.depth = tag.getIntOr("D", 40);
      this.fallback = tag.getStringOr("B", "minecraft:stone_bricks");
      this.anchor = tag.getBooleanOr("A", false);
    }

    @Override
    protected void addAdditionalSaveData(StructurePieceSerializationContext context, CompoundTag tag) {
      tag.putBoolean("F", fill);
      tag.putInt("Y", floorY);
      tag.putIntArray("G", new int[] {gx, gz, gw, gd});
      tag.putIntArray("LW", low);
      tag.putIntArray("M", mask);
      tag.putInt("P", pad);
      tag.putInt("D", depth);
      tag.putString("B", fallback);
      tag.putBoolean("A", anchor);
    }

    private boolean built(int k) {
      return (mask[k >> 5] >>> (k & 31) & 1) != 0;
    }

    private short[] distances() {
      short[] known = distance;
      if (known != null) return known;
      int w = gw + 2 * pad, d = gd + 2 * pad;
      short[] a = new short[w * d];
      java.util.Arrays.fill(a, Short.MAX_VALUE);
      for (int x = 0; x < gw; x++)
        for (int z = 0; z < gd; z++) if (built(x * gd + z)) a[(x + pad) * d + z + pad] = 0;
      // two chamfer passes
      for (int x = 0; x < w; x++)
        for (int z = 0; z < d; z++) {
          int i = x * d + z, v = a[i];
          if (x > 0) {
            v = Math.min(v, a[i - d] + 3);
            if (z > 0) v = Math.min(v, a[i - d - 1] + 4);
            if (z < d - 1) v = Math.min(v, a[i - d + 1] + 4);
          }
          if (z > 0) v = Math.min(v, a[i - 1] + 3);
          a[i] = (short) Math.min(v, Short.MAX_VALUE);
        }
      for (int x = w - 1; x >= 0; x--)
        for (int z = d - 1; z >= 0; z--) {
          int i = x * d + z, v = a[i];
          if (x < w - 1) {
            v = Math.min(v, a[i + d] + 3);
            if (z > 0) v = Math.min(v, a[i + d - 1] + 4);
            if (z < d - 1) v = Math.min(v, a[i + d + 1] + 4);
          }
          if (z < d - 1) v = Math.min(v, a[i + 1] + 3);
          a[i] = (short) Math.min(v, Short.MAX_VALUE);
        }
      distance = a;
      return a;
    }

    static boolean solid(BlockState s) {
      return !s.isAir() && s.getFluidState().isEmpty() && !s.canBeReplaced();
    }

    /** Solid and not part of a tree: what a bank of earth may rest on. */
    private static boolean earth(BlockState s) {
      return solid(s) && !s.is(net.minecraft.tags.BlockTags.LEAVES) && !s.is(net.minecraft.tags.BlockTags.LOGS);
    }

    @Override
    public void postProcess(WorldGenLevel level, StructureManager structures, ChunkGenerator generator, RandomSource random, BoundingBox chunkBB, ChunkPos chunkPos, BlockPos reference) {
      int x0 = Math.max(chunkBB.minX(), boundingBox.minX()), x1 = Math.min(chunkBB.maxX(), boundingBox.maxX());
      int z0 = Math.max(chunkBB.minZ(), boundingBox.minZ()), z1 = Math.min(chunkBB.maxZ(), boundingBox.maxZ());
      var pos = new BlockPos.MutableBlockPos();
      BlockState fb = BuiltInRegistries.BLOCK.getValue(Identifier.parse(fallback)).defaultBlockState();
      int minY = level.getMinY();
      short[] dist = distances();
      int w = gw + 2 * pad, d = gd + 2 * pad;
      for (int x = x0; x <= x1; x++) {
        for (int z = z0; z <= z1; z++) {
          int ax = x - gx + pad, az = z - gz + pad;
          if (ax < 0 || az < 0 || ax >= w || az >= d) continue;
          double away = dist[ax * d + az] / 3.0;
          if (away > pad) continue;
          if (!fill) {
            int top = level.getHeight(Heightmap.Types.WORLD_SURFACE, x, z); // the final map: trees are already standing
            int limit = floorY + (int) away;
            for (int y = top; y > limit; y--) {
              pos.set(x, y, z);
              BlockState s = level.getBlockState(pos);
              if (!s.isAir() && s.getFluidState().isEmpty()) level.setBlock(pos, Blocks.AIR.defaultBlockState(), 2);
            }
            continue;
          }
          int ix = x - gx, iz = z - gz;
          int lowest = ix >= 0 && iz >= 0 && ix < gw && iz < gd ? low[ix * gd + iz] : Footprint.NONE;
          if (anchor) {
            if (lowest != Footprint.NONE && lowest <= ABOVE) crag(level, pos, x, z, ix, iz, floorY + lowest, fb, minY);
          } else if (lowest != Footprint.NONE && lowest <= ABOVE) pillar(level, pos, x, z, floorY + lowest, fb, minY);
          else if (away > 0) bank(level, pos, x, z, away, minY);
        }
      }
    }

    /** Foundation under one column of the building: the block it stands on, down to solid ground. */
    private void pillar(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int bottom, BlockState fb, int minY) {
      BlockState below = level.getBlockState(pos.set(x, bottom, z));
      if (below.isAir() || !below.getFluidState().isEmpty()) return;
      BlockState mat = below.isCollisionShapeFullBlock(level, pos) && !below.hasBlockEntity() ? below : fb;
      if (mat.is(Blocks.GRASS_BLOCK) || mat.is(Blocks.PODZOL) || mat.is(Blocks.MYCELIUM) || mat.is(Blocks.DIRT_PATH) || mat.is(Blocks.COARSE_DIRT)) mat = Blocks.DIRT.defaultBlockState();
      if (mat.getBlock() instanceof net.minecraft.world.level.block.FallingBlock) mat = fb;
      for (int y = bottom - 1, n = 0; y >= minY && n < depth; y--, n++) {
        pos.set(x, y, z);
        if (earth(level.getBlockState(pos))) break; // a trunk or a canopy already grown under the floor is not a foundation
        level.setBlock(pos, mat, 2);
      }
    }

    /** Under an absolute-height structure: a pier to solid ground, or over the void a crag that thins towards the outline. */
    private void crag(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int ix, int iz, int bottom, BlockState fb, int minY) {
      BlockState below = level.getBlockState(pos.set(x, bottom, z));
      if (below.isAir() || !below.getFluidState().isEmpty()) return;
      int to = Integer.MIN_VALUE;
      for (int y = bottom - 1, n = 0; y >= minY && n < depth; y--, n++) {
        if (solid(level.getBlockState(pos.set(x, y, z)))) {
          to = y + 1;
          break;
        }
      }
      if (to == Integer.MIN_VALUE) { // nothing below: how far this column is inside the outline decides how deep the rock hangs
        int inside = 1;
        out:
        for (; inside < 20; inside++)
          for (int[] d : RING) {
            int nx = ix + d[0] * inside, nz = iz + d[1] * inside;
            if (nx < 0 || nz < 0 || nx >= gw || nz >= gd || low[nx * gd + nz] == Footprint.NONE) break out;
          }
        long h = net.minecraft.util.Mth.getSeed(x >> 1, 0, z >> 1) >>> 16;
        to = Math.max(minY, bottom - Math.min(depth, 1 + inside * 3 / 2 + (int) (h % 4)));
      }
      for (int y = bottom - 1; y >= to; y--) level.setBlock(pos.set(x, y, z), fb, 2);
    }

    private static final int[][] RING = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};

    /** The apron: natural ground raised against the walls, a short terrace and then a slope that falls until it meets the land. */
    private void bank(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, double away, int minY) {
      int jitter = (int) (net.minecraft.util.Mth.getSeed(x, 0, z) >>> 16 & 1);
      int target = floorY - 1 - (away <= TERRACE ? 0 : (int) Math.ceil((away - TERRACE) * APRON_SLOPE) + jitter);
      if (earth(level.getBlockState(pos.set(x, target, z)))) return; // the land is already as high as the bank
      int ground = Integer.MIN_VALUE;
      for (int y = target - 1, n = 0; y >= minY && n < depth; y--, n++) {
        if (earth(level.getBlockState(pos.set(x, y, z)))) {
          ground = y;
          break;
        }
      }
      if (ground == Integer.MIN_VALUE) return;
      BlockState top = level.getBlockState(pos.set(x, ground, z));
      if (!top.isCollisionShapeFullBlock(level, pos) || top.hasBlockEntity()) return;
      BlockState under = level.getBlockState(pos.set(x, ground - 1, z));
      if (!earth(under) || !under.isCollisionShapeFullBlock(level, pos) || under.hasBlockEntity()) under = top;
      if (under.getBlock() instanceof net.minecraft.world.level.block.FallingBlock) under = Blocks.STONE.defaultBlockState();
      BlockState cap = top.is(Blocks.DIRT_PATH) ? under : top;
      for (int y = ground; y <= target; y++) {
        pos.set(x, y, z);
        BlockState put = y == target ? cap : under;
        if (put.getBlock() instanceof net.minecraft.world.level.block.FallingBlock && y > ground + 1 && !solid(level.getBlockState(pos.below()))) put = under;
        level.setBlock(pos, put, 2);
      }
    }
  }
}
