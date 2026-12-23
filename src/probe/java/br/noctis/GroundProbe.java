package br.noctis;

import com.google.gson.Gson;
import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Real-worldgen probe (tools/ground_probe.py, docs/TOOLS.md). Never shipped: compiled only with -PnoctisProbe. On a dedicated server it finds
 * instances of every noctis structure in every dimension, generates them to FULL through the real generator and measures from the actual blocks
 * how each one sits: air or water under its base, terrain inside its rooms, how deep it is buried, overlaps, missing jigsaw tiles and what a
 * walker coming from the natural ground can reach. One JSON line per instance goes to -Dnoctis.probe=<file>.
 */
@EventBusSubscriber(modid = "noctis")
final class GroundProbe {
  private GroundProbe() {}

  static final String OUT = System.getProperty("noctis.probe");
  static final int PER = Integer.getInteger("noctis.probe.per", 2);
  static final int RADIUS = Integer.getInteger("noctis.probe.radius", 320);
  static final boolean LOCATE_ONLY = Boolean.getBoolean("noctis.probe.locate"); // only the "located" lines: does it exist at all?
  static final int MAX_CAND = Integer.getInteger("noctis.probe.cand", 900);

  record Job(ServerLevel level, String id, ChunkPos cp) {}

  static final Deque<Job> JOBS = new ArrayDeque<>();
  static final Deque<ServerLevel> LEVELS = new ArrayDeque<>();
  static PrintWriter out;
  static int wait = 40, done;

  @SubscribeEvent
  static void started(ServerStartedEvent e) throws Exception {
    if (OUT == null) return;
    out = new PrintWriter(Files.newBufferedWriter(Path.of(OUT), StandardCharsets.UTF_8), true);
    for (ServerLevel l : e.getServer().getAllLevels()) {
      LEVELS.add(l);
    }
  }

  @SubscribeEvent
  static void tick(ServerTickEvent.Post e) {
    if (OUT == null || out == null || --wait > 0) return;
    MinecraftServer server = e.getServer();
    try {
      if (!JOBS.isEmpty()) {
        Job j = JOBS.poll();
        long t = System.currentTimeMillis();
        probe(j);
        System.out.println("NOCTIS PROBE " + (++done) + " " + j.id() + " " + j.cp() + " " + (System.currentTimeMillis() - t) + " ms, " + JOBS.size() + " left");
        // unloading runs on the ticks between jobs; without them the heap fills with every structure's chunks
        wait = Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory() > Runtime.getRuntime().maxMemory() / 2 ? 60 : 10;
        return;
      }
      if (!LEVELS.isEmpty()) {
        locate(LEVELS.poll());
        return;
      }
      out.println(new Gson().toJson(Map.of("kind", "outcome", "id", "_outcome", "counts", new TreeMap<>(Grounded.OUTCOME))));
      out.close();
      out = null;
      System.out.println("NOCTIS PROBE DONE " + done);
      server.halt(false);
    } catch (Throwable t) {
      t.printStackTrace();
      wait = 2;
    }
  }

  static boolean wanted(String id) {
    String f = System.getProperty("noctis.probe.ids", "");
    return f.isEmpty() || Arrays.asList(f.split(",")).contains(id);
  }

  /** Walks each structure set outward until every noctis structure in it has PER starts (or the radius and candidate budget run out). */
  static void locate(ServerLevel level) {
    var state = level.getChunkSource().getGeneratorState();
    var reg = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    long seed = state.getLevelSeed();
    for (var set : state.possibleStructureSets()) {
      if (!(set.value().placement() instanceof RandomSpreadStructurePlacement rs)) continue;
      Map<String, Integer> need = new TreeMap<>();
      for (var entry : set.value().structures()) {
        Identifier k = reg.getKey(entry.structure().value());
        if (k != null && k.getNamespace().equals("noctis") && wanted(k.getPath()) && possible(level, entry.structure().value())) need.put(k.getPath(), PER);
      }
      if (need.isEmpty()) continue;
      Set<String> all = new TreeSet<>(need.keySet());
      int sp = rs.spacing(), cand = 0;
      Map<String, Integer> nearest = new HashMap<>(); // chunks from the origin to the first start found
      search:
      for (int ring = 0; ring * sp <= RADIUS; ring++)
        for (int cx = -ring; cx <= ring; cx++)
          for (int cz = -ring; cz <= ring; cz++) {
            if (Math.max(Math.abs(cx), Math.abs(cz)) != ring) continue;
            ChunkPos pc = rs.getPotentialStructureChunk(seed, cx * sp, cz * sp);
            if (!set.value().placement().isStructureChunk(state, pc.x(), pc.z())) continue;
            if (++cand > MAX_CAND) break search;
            var ch = level.getChunk(pc.x(), pc.z(), ChunkStatus.STRUCTURE_STARTS);
            for (var s : ch.getAllStarts().entrySet()) {
              if (!s.getValue().isValid() || !s.getValue().getChunkPos().equals(pc)) continue;
              Identifier k = reg.getKey(s.getKey());
              if (k == null || !need.containsKey(k.getPath())) continue;
              nearest.merge(k.getPath(), Math.max(Math.abs(pc.x()), Math.abs(pc.z())), Math::min);
              if (!LOCATE_ONLY) JOBS.add(new Job(level, k.getPath(), pc));
              if (need.merge(k.getPath(), -1, Integer::sum) <= 0) need.remove(k.getPath());
            }
            if (need.isEmpty()) break search;
          }
      for (String id : all) {
        int found = PER - need.getOrDefault(id, 0);
        out.println(new Gson().toJson(Map.of("kind", "located", "id", id, "dim", level.dimension().identifier().getPath(), "found", found, "candidates", cand, "seed", seed, "nearest", nearest.getOrDefault(id, -1))));
      }
    }
  }

  static boolean possible(ServerLevel level, Structure s) {
    var biomes = level.getChunkSource().getGenerator().getBiomeSource().possibleBiomes();
    return s.biomes().stream().anyMatch(biomes::contains);
  }

  // ------------------------------------------------------------ one instance

  record Cell(boolean solid, BlockState state) {}

  static final Map<Identifier, List<Object[]>> TEMPLATES = new HashMap<>();

  /** Template cells as {BlockPos local, BlockState}; jigsaws become their final state. */
  static List<Object[]> cells(ServerLevel level, Identifier id) {
    return TEMPLATES.computeIfAbsent(id, k -> {
      StructureTemplate t = level.getStructureManager().getOrCreate(k);
      CompoundTag tag = t.save(new CompoundTag());
      var blocks = level.registryAccess().lookupOrThrow(Registries.BLOCK);
      ListTag pal = tag.getListOrEmpty("palette");
      if (pal.isEmpty()) pal = tag.getListOrEmpty("palettes").getListOrEmpty(0);
      List<BlockState> states = new ArrayList<>();
      for (int i = 0; i < pal.size(); i++) states.add(net.minecraft.nbt.NbtUtils.readBlockState(blocks, pal.getCompoundOrEmpty(i)));
      List<Object[]> out2 = new ArrayList<>();
      ListTag list = tag.getListOrEmpty("blocks");
      for (int i = 0; i < list.size(); i++) {
        CompoundTag b = list.getCompoundOrEmpty(i);
        ListTag p = b.getListOrEmpty("pos");
        BlockState s = states.get(b.getIntOr("state", 0));
        if (s.is(Blocks.JIGSAW)) {
          String fin = b.getCompoundOrEmpty("nbt").getStringOr("final_state", "minecraft:air");
          int br = fin.indexOf('[');
          Block blk = BuiltInRegistries.BLOCK.getValue(Identifier.parse(br < 0 ? fin : fin.substring(0, br)));
          s = blk.defaultBlockState();
        }
        if (s.is(Blocks.STRUCTURE_VOID)) continue;
        out2.add(new Object[] {new BlockPos(p.getIntOr(0, 0), p.getIntOr(1, 0), p.getIntOr(2, 0)), s});
      }
      return out2;
    });
  }

  static boolean vegetation(BlockState s) {
    if (s.is(BlockTags.LEAVES) || s.is(BlockTags.LOGS)) return true;
    return !s.isAir() && s.getFluidState().isEmpty() && (s.getBlock() instanceof net.minecraft.world.level.block.VegetationBlock || s.canBeReplaced());
  }

  /** Something that holds weight: has a collision shape and is not part of a tree. */
  static boolean ground(ServerLevel l, BlockPos p) {
    BlockState s = l.getBlockState(p);
    return !s.isAir() && !vegetation(s) && !s.getCollisionShape(l, p).isEmpty();
  }

  static boolean passable(net.minecraft.world.level.BlockGetter l, BlockPos p) {
    BlockState s = l.getBlockState(p);
    if (s.getBlock() instanceof net.minecraft.world.level.block.DoorBlock || s.getBlock() instanceof net.minecraft.world.level.block.TrapDoorBlock
        || s.getBlock() instanceof net.minecraft.world.level.block.FenceGateBlock) return true;
    if (s.getFluidState().is(net.minecraft.tags.FluidTags.LAVA)) return false; 
    if (s.is(BlockTags.CLIMBABLE)) return true; // a ladder is a thin full height plate: a body passes and climbs
    var shape = s.getCollisionShape(l, p);
    return shape.isEmpty() || shape.max(net.minecraft.core.Direction.Axis.Y) <= 0.6; // step height: slabs, candles, pots
  }

  /** Walked up without a jump, so no head room is needed over the start. */
  static boolean steppy(net.minecraft.world.level.BlockGetter l, BlockPos p) {
    BlockState s = l.getBlockState(p);
    return s.is(BlockTags.STAIRS) || s.is(BlockTags.SLABS);
  }

  static boolean climbable(net.minecraft.world.level.BlockGetter l, BlockPos p) {
    BlockState s = l.getBlockState(p);
    return s.is(BlockTags.CLIMBABLE) || s.getFluidState().is(net.minecraft.tags.FluidTags.WATER);
  }

  static int surface(ServerLevel l, int x, int z, int from) {
    var p = new BlockPos.MutableBlockPos();
    for (int y = from; y > l.getMinY(); y--) if (ground(l, p.set(x, y, z))) return y;
    return l.getMinY();
  }

  static long xz(int x, int z) {
    return ((long) x << 32) ^ (z & 0xffffffffL);
  }

  static void probe(Job j) throws Exception {
    ServerLevel level = j.level();
    var reg = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    Structure structure = reg.getValue(Identifier.fromNamespaceAndPath("noctis", j.id()));
    StructureStart start = level.getChunk(j.cp().x(), j.cp().z(), ChunkStatus.STRUCTURE_STARTS).getStartForStructure(structure);
    if (start == null || !start.isValid()) return;
    BoundingBox box = start.getBoundingBox();
    List<PoolElementStructurePiece> pieces = new ArrayList<>();
    for (StructurePiece p : start.getPieces()) if (p instanceof PoolElementStructurePiece pp) pieces.add(pp);
    if (pieces.isEmpty()) return;
    BoundingBox body = BoundingBox.encapsulatingBoxes(pieces.stream().map(StructurePiece::getBoundingBox).toList()).orElse(box);
    int M = 60;
    for (int cx = (body.minX() - M) >> 4; cx <= (body.maxX() + M) >> 4; cx++)
      for (int cz = (body.minZ() - M) >> 4; cz <= (body.maxZ() + M) >> 4; cz++) level.getChunk(cx, cz, ChunkStatus.FULL);
    GroundClean.drain(Integer.MAX_VALUE); // the game does this on the next ticks

    Map<BlockPos, Cell> cells = new HashMap<>();
    for (var piece : pieces) {
      if (!(piece.getElement() instanceof SinglePoolElement single)) continue;
      var set = new StructurePlaceSettings().setRotation(piece.getRotation());
      for (Object[] c : cells(level, single.getTemplateLocation())) {
        BlockPos w = StructureTemplate.calculateRelativePosition(set, (BlockPos) c[0]).offset(piece.getPosition());
        BlockState s = (BlockState) c[1];
        cells.put(w, new Cell(!s.isAir() && s.getFluidState().isEmpty(), s));
      }
    }
    if (cells.isEmpty()) return;

    // columns of the footprint and their lowest solid template cell
    Map<Long, Integer> low = new HashMap<>(), top = new HashMap<>();
    for (var e : cells.entrySet()) {
      if (!e.getValue().solid()) continue;
      BlockPos p = e.getKey();
      long k = xz(p.getX(), p.getZ());
      low.merge(k, p.getY(), Math::min);
      top.merge(k, p.getY(), Math::max);
    }

    var startPiece = pieces.get(0);
    int floorY;
    String mode;
    var res = level.getServer().getResourceManager().getResource(Identifier.fromNamespaceAndPath("noctis", "worldgen/structure/" + j.id() + ".json"));
    var json = JsonParser.parseReader(new InputStreamReader(res.orElseThrow().open(), StandardCharsets.UTF_8)).getAsJsonObject();
    if (structure instanceof Grounded g && g.rules.door() > 0) {
      floorY = startPiece.getBoundingBox().minY() + g.rules.door() - 1;
      mode = "anchored";
    } else if (structure instanceof Grounded g && !g.rules.anchor()) {
      floorY = startPiece.getBoundingBox().minY() + g.rules.layer() - 1;
      mode = "grounded";
    } else if (json.has("project_start_to_heightmap")) {
      int sh = json.getAsJsonObject("start_height").get("absolute").getAsInt();
      floorY = startPiece.getBoundingBox().minY() + Math.max(0, -1 - sh);
      mode = "projected";
    } else {
      Map<Integer, Integer> hist = new HashMap<>();
      for (int y : low.values()) hist.merge(y, 1, Integer::sum);
      floorY = hist.entrySet().stream().max(Map.Entry.comparingByValue()).orElseThrow().getKey();
      mode = "absolute";
    }

    // 1. what is under every base column
    int base = 0, floating = 0, floatAir = 0, floatWater = 0, floatLava = 0, floatTree = 0, floatVoid = 0, maxGap = 0, carried = 0;
    long gapSum = 0;
    BlockPos worst = null;
    var m = new BlockPos.MutableBlockPos();
    for (var e : low.entrySet()) {
      int x = (int) (e.getKey() >> 32), z = e.getKey().intValue(), y0 = e.getValue();
      if (y0 > floorY + 1 || mode.equals("anchored") && y0 > startPiece.getBoundingBox().minY() + 3) continue;
      base++;
      int gap = 0;
      boolean air = false, water = false, lava = false, tree = false, end = true;
      for (int y = y0 - 1; y >= level.getMinY() && gap < 64; y--) {
        m.set(x, y, z);
        if (ground(level, m)) {
          end = false;
          break;
        }
        BlockState s = level.getBlockState(m);
        if (s.getFluidState().is(net.minecraft.tags.FluidTags.LAVA)) lava = true;
        else if (!s.getFluidState().isEmpty()) water = true;
        else if (vegetation(s)) tree = true;
        else air = true;
        gap++;
      }
      if (gap == 0 && !end) continue;
      floating++;
      gapSum += gap;
      if (gap > maxGap) {
        maxGap = gap;
        worst = new BlockPos(x, y0 - 1, z);
      }
      if (end) floatVoid++;
      else if (lava) floatLava++;
      else if (water) floatWater++;
      else if (tree) floatTree++;
      else if (air) floatAir++;
    }

    // 2. what got into the template's air
    int airCells = 0, roofed = 0, inTerrain = 0, inTerrainRoofed = 0, inFluid = 0, inPlant = 0, inTree = 0;
    Map<String, Integer> plants = new HashMap<>();
    Map<String, Integer> intruders = new HashMap<>();
    for (var e : cells.entrySet()) {
      BlockPos p = e.getKey();
      if (!e.getValue().state().isAir() || p.getY() <= floorY) continue;
      airCells++;
      boolean roof = top.getOrDefault(xz(p.getX(), p.getZ()), Integer.MIN_VALUE) > p.getY();
      if (roof) roofed++;
      BlockState s = level.getBlockState(p);
      if (s.isAir()) continue;
      if (!s.getFluidState().isEmpty()) inFluid++;
      else if (vegetation(s)) {
        inPlant++;
        if (s.is(BlockTags.LEAVES) || s.is(BlockTags.LOGS)) inTree++;
        plants.merge(BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath(), 1, Integer::sum);
      }
      else if (natural(s)) {
        inTerrain++;
        if (roof) inTerrainRoofed++;
        intruders.merge(BuiltInRegistries.BLOCK.getKey(s.getBlock()).getPath(), 1, Integer::sum);
      }
    }

    // 3. the ground round the footprint: buried or standing on a plinth
    Set<Long> ring = new HashSet<>();
    for (long k : low.keySet()) {
      int x = (int) (k >> 32), z = (int) k;
      for (int[] d : new int[][] {{2, 0}, {-2, 0}, {0, 2}, {0, -2}}) if (!low.containsKey(xz(x + d[0], z + d[1]))) ring.add(xz(x + d[0], z + d[1]));
    }
    int buried = 0, perched = 0, buryMax = 0, dropMax = 0, ringWet = 0;
    boolean roofedWorld = level.dimensionType().hasCeiling();
    for (long k : ring) {
      int x = (int) (k >> 32), z = (int) k;
      int h = surface(level, x, z, roofedWorld ? floorY + 24 : Math.min(level.getMaxY() - 1, body.maxY() + 40));
      int d = h - floorY;
      if (d >= 3) buried++;
      if (d <= -3) perched++;
      buryMax = Math.max(buryMax, d);
      if (h > level.getMinY()) dropMax = Math.max(dropMax, -d);
      if (!level.getBlockState(m.set(x, floorY + 1, z)).getFluidState().isEmpty()) ringWet++;
    }

    // 4. missing jigsaw tiles
    var pools = level.registryAccess().lookupOrThrow(Registries.TEMPLATE_POOL);
    String pre = "dungeons/" + j.id() + "/";
    int expect = (int) pools.keySet().stream().filter(k -> k.getNamespace().equals("noctis") && k.getPath().startsWith(pre)).count();
    List<String> absent = new ArrayList<>();
    if (expect > 0) {
      expect++;
      Set<String> placed = new HashSet<>();
      for (var pp : pieces) if (pp.getElement() instanceof SinglePoolElement se) placed.add(se.getTemplateLocation().getPath().replace("/v/", "/").replaceAll("_v\\d+$", ""));
      for (var k : pools.keySet()) if (k.getNamespace().equals("noctis") && k.getPath().startsWith(pre) && !placed.contains(k.getPath())) absent.add(k.getPath().substring(pre.length()));
      Collections.sort(absent);
    }

    // 5. overlap with any other start
    Set<String> overlaps = new TreeSet<>();
    for (int cx = body.minX() >> 4; cx <= body.maxX() >> 4; cx++)
      for (int cz = body.minZ() >> 4; cz <= body.maxZ() >> 4; cz++)
        for (StructureStart o : level.structureManager().startsForStructure(new ChunkPos(cx, cz), s -> true)) {
          if (o.getStructure() == structure && o.getChunkPos().equals(j.cp())) continue;
          Identifier k = reg.getKey(o.getStructure());
          if (k.getPath().startsWith("mineshaft") || k.getPath().startsWith("trial")) continue;
          for (var op : o.getPieces()) {
            if (op instanceof Grounded.GroundPiece) continue;
            if (pieces.stream().anyMatch(p -> p.getBoundingBox().intersects(op.getBoundingBox()))) {
              overlaps.add(k.getPath());
              break;
            }
          }
        }

    // 6. a walker from the natural ground outside: what it reaches
    int rim = mode.equals("anchored") ? 56 : 8; // the far end of a causeway
    BoundingBox walk = new BoundingBox(body.minX() - rim, Math.max(level.getMinY() + 1, body.minY() - 4), body.minZ() - rim, body.maxX() + rim, Math.min(level.getMaxY() - 2, body.maxY() + 4), body.maxZ() + rim);
    Set<BlockPos> seen = new HashSet<>();
    Deque<BlockPos> q = new ArrayDeque<>();
    for (int x = walk.minX(); x <= walk.maxX(); x++)
      for (int z = walk.minZ(); z <= walk.maxZ(); z++) {
        if (x != walk.minX() && x != walk.maxX() && z != walk.minZ() && z != walk.maxZ()) continue;
        for (int y = Math.min(walk.maxY(), floorY + 30); y >= walk.minY(); y--) {
          BlockPos p = new BlockPos(x, y, z);
          if (stands(level, p) && !vegetation(level.getBlockState(p.below()))) {
            seen.add(p);
            q.add(p);
            break;
          }
        }
      }
    // a player tunnels through netherrack to the forecourt: the walk may start on it
    if (mode.equals("anchored") && level.dimensionType().hasCeiling())
      for (long k : low.keySet()) {
        int x = (int) (k >> 32), z = (int) k;
        for (int[] d : new int[][] {{3, 0}, {-3, 0}, {0, 3}, {0, -3}}) {
          BlockPos p = new BlockPos(x + d[0], floorY + 1, z + d[1]);
          if (!low.containsKey(xz(p.getX(), p.getZ())) && walk.isInside(p) && stands(level, p) && seen.add(p)) q.add(p);
        }
      }
    int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
    while (!q.isEmpty() && seen.size() < 900_000) {
      BlockPos p = q.poll();
      for (int[] d : dirs)
        for (int dy = 1; dy >= -3; dy--) {
          BlockPos n = p.offset(d[0], dy, d[1]);
          if (!walk.isInside(n) || !stands(level, n)) continue;
          if (dy == 1 && !passable(level, p.above(2)) && !steppy(level, n.below())) continue;
          if (dy < 0 && !passable(level, p.offset(d[0], 1, d[1]))) continue;
          if (seen.add(n)) q.add(n);
          break;
        }
      // a hatch in the floor over a ladder, and stepping down onto the top rung
      if (level.getBlockState(p.below()).getBlock() instanceof net.minecraft.world.level.block.TrapDoorBlock && climbable(level, p.below(2)) && walk.isInside(p.below(2)) && seen.add(p.below(2))) q.add(p.below(2));
      if (climbable(level, p.below()) && walk.isInside(p.below()) && seen.add(p.below())) q.add(p.below());
      for (int dy : new int[] {1, -1}) {
        BlockPos n = p.offset(0, dy, 0);
        if ((climbable(level, p) || climbable(level, n)) && walk.isInside(n) && passable(level, n) && passable(level, n.above()) && seen.add(n)) q.add(n);
      }
    }
    // 6b. the same walk as if the land outside the templates were open air over a flat floor: what the templates themselves allow
    final int flat = floorY;
    final var outer = level;
    var ideal = new net.minecraft.world.level.BlockGetter() {
      public net.minecraft.world.level.block.entity.BlockEntity getBlockEntity(BlockPos p) { return null; }
      public BlockState getBlockState(BlockPos p) {
        if (cells.containsKey(p)) return outer.getBlockState(p);
        return p.getY() <= flat ? Blocks.STONE.defaultBlockState() : Blocks.AIR.defaultBlockState();
      }
      public net.minecraft.world.level.material.FluidState getFluidState(BlockPos p) { return getBlockState(p).getFluidState(); }
      public int getHeight() { return outer.getHeight(); }
      public int getMinY() { return outer.getMinY(); }
    };
    Set<BlockPos> open = new HashSet<>();
    for (int x = walk.minX(); x <= walk.maxX(); x++)
      for (int z = walk.minZ(); z <= walk.maxZ(); z++)
        if ((x == walk.minX() || x == walk.maxX() || z == walk.minZ() || z == walk.maxZ()) && stands(ideal, new BlockPos(x, floorY + 1, z))) {
          open.add(new BlockPos(x, floorY + 1, z));
        }
    q.addAll(open);
    while (!q.isEmpty() && open.size() < 900_000) {
      BlockPos p = q.poll();
      for (int[] d : dirs)
        for (int dy = 1; dy >= -3; dy--) {
          BlockPos n = p.offset(d[0], dy, d[1]);
          if (!walk.isInside(n) || !stands(ideal, n)) continue;
          if (dy == 1 && !passable(ideal, p.above(2)) && !steppy(ideal, n.below())) continue;
          if (dy < 0 && !passable(ideal, p.offset(d[0], 1, d[1]))) continue;
          if (open.add(n)) q.add(n);
          break;
        }
      for (int dy : new int[] {1, -1}) {
        BlockPos n = p.offset(0, dy, 0);
        if ((climbable(ideal, p) || climbable(ideal, n)) && walk.isInside(n) && passable(ideal, n) && passable(ideal, n.above()) && open.add(n)) q.add(n);
      }
    }
    int chestIdeal = 0, floorsIdeal = 0;
    List<String> shut = new ArrayList<>();
    for (var e : cells.entrySet()) {
      BlockPos p = e.getKey();
      BlockState t = e.getValue().state();
      if (t.is(Blocks.CHEST) || t.is(Blocks.TRAPPED_CHEST) || t.is(Blocks.BARREL)) {
        boolean near = false;
        for (int dx = -3; dx <= 3 && !near; dx++)
          for (int dy = -3; dy <= 2 && !near; dy++)
            for (int dz = -3; dz <= 3 && !near; dz++)
              near = Math.abs(dx) + Math.abs(dz) <= 4 && open.contains(p.offset(dx, dy, dz));
        if (near) chestIdeal++;
        else if (shut.size() < 6) shut.add((p.getX() - body.minX()) + "," + (p.getY() - floorY) + "," + (p.getZ() - body.minZ()));
      }
      if (t.isAir() && p.getY() > floorY && open.contains(p)) {
        Cell under = cells.get(p.below()), over = cells.get(p.above());
        if (under != null && under.solid() && over != null && over.state().isAir()) floorsIdeal++;
      }
    }
    int chests = 0, chestOk = 0, floors = 0, floorsOk = 0, lampHead = 0;
    for (var e : cells.entrySet()) {
      BlockPos p = e.getKey();
      BlockState t = e.getValue().state();
      if (t.is(Blocks.CHEST) || t.is(Blocks.TRAPPED_CHEST) || t.is(Blocks.BARREL)) {
        chests++;
        search:
        for (int dx = -3; dx <= 3; dx++)
          for (int dy = -3; dy <= 2; dy++)
            for (int dz = -3; dz <= 3; dz++)
              if (Math.abs(dx) + Math.abs(dz) <= 4 && seen.contains(p.offset(dx, dy, dz))) {
                chestOk++;
                break search;
              }
      }
      if (t.isAir() && p.getY() > floorY) {
        Cell under = cells.get(p.below()), over = cells.get(p.above());
        if (under != null && under.solid() && over != null && over.state().isAir()) {
          floors++;
          if (seen.contains(p)) floorsOk++;
        }
      }
      if (t.getBlock() instanceof net.minecraft.world.level.block.LanternBlock) {
        Cell b1 = cells.get(p.below()), b2 = cells.get(p.below(2));
        if (b1 != null && b1.state().isAir() && b2 != null && b2.solid() && t.getValue(net.minecraft.world.level.block.LanternBlock.HANGING)) lampHead++;
      }
    }

    Map<String, Object> r = new LinkedHashMap<>();
    r.put("kind", "instance");
    r.put("id", j.id());
    r.put("dim", level.dimension().identifier().getPath());
    r.put("seed", level.getSeed());
    r.put("chunk", new int[] {j.cp().x(), j.cp().z()});
    r.put("box", new int[] {body.minX(), body.minY(), body.minZ(), body.maxX(), body.maxY(), body.maxZ()});
    r.put("floor", floorY);
    r.put("mode", mode);
    r.put("pieces", pieces.size());
    r.put("expect", expect);
    r.put("missing", absent);
    r.put("base", base);
    r.put("floating", floating);
    r.put("fAir", floatAir);
    r.put("fWater", floatWater);
    r.put("fLava", floatLava);
    r.put("fTree", floatTree);
    r.put("fVoid", floatVoid);
    r.put("maxGap", maxGap);
    if (worst != null) {
      List<String> column = new ArrayList<>();
      for (int y = worst.getY() + 2; y >= worst.getY() - Math.min(maxGap, 10) - 1; y--)
        column.add(y + " " + BuiltInRegistries.BLOCK.getKey(level.getBlockState(worst.atY(y)).getBlock()).getPath() + (cells.containsKey(worst.atY(y)) ? " (template)" : ""));
      r.put("column", column);
    }
    r.put("meanGap", floating == 0 ? 0 : gapSum / floating);
    r.put("worst", worst == null ? null : new int[] {worst.getX(), worst.getY(), worst.getZ()});
    r.put("air", airCells);
    r.put("roofed", roofed);
    r.put("inTerrain", inTerrain);
    r.put("inTerrainRoofed", inTerrainRoofed);
    r.put("inFluid", inFluid);
    r.put("inPlant", inPlant);
    r.put("inTree", inTree);
    r.put("plants", plants.entrySet().stream().sorted((a, b) -> b.getValue() - a.getValue()).limit(4).map(x -> x.getKey() + ":" + x.getValue()).toList());
    r.put("intruders", intruders.entrySet().stream().sorted((a, b) -> b.getValue() - a.getValue()).limit(3).map(x -> x.getKey() + ":" + x.getValue()).toList());
    r.put("ring", ring.size());
    r.put("buried", buried);
    r.put("perched", perched);
    r.put("buryMax", buryMax);
    r.put("dropMax", dropMax);
    r.put("ringWet", ringWet);
    r.put("overlap", overlaps);
    r.put("chests", chests);
    r.put("chestsReached", chestOk);
    r.put("floors", floors);
    r.put("floorsReached", floorsOk);
    r.put("chestsIdeal", chestIdeal);
    r.put("floorsIdeal", floorsIdeal);
    for (StructurePiece gp : start.getPieces()) if (gp instanceof Grounded.GroundPiece ground && ground.way.length > 0) r.put("way", ground.way);
    r.put("shut", shut);
    r.put("lampHead", lampHead);
    out.println(new Gson().toJson(r));
  }

  static boolean stands(net.minecraft.world.level.BlockGetter l, BlockPos p) {
    if (!passable(l, p) || !passable(l, p.above())) return false;
    BlockState below = l.getBlockState(p.below());
    return climbable(l, p) || climbable(l, p.below()) || !below.getCollisionShape(l, p.below()).isEmpty() && !below.getFluidState().is(net.minecraft.tags.FluidTags.LAVA);
  }

  static final IdentityHashMap<BlockState, Boolean> NATURAL = new IdentityHashMap<>();

  /** Blocks the terrain and its features are made of (vanilla and the realms' own ground). */
  static boolean natural(BlockState s) {
    return NATURAL.computeIfAbsent(s, st -> {
      if (st.is(BlockTags.DIRT) || st.is(BlockTags.SAND) || st.is(BlockTags.BASE_STONE_OVERWORLD) || st.is(BlockTags.BASE_STONE_NETHER) || st.is(BlockTags.TERRACOTTA)
          || st.is(Blocks.GRAVEL) || st.is(Blocks.CLAY) || st.is(Blocks.SNOW_BLOCK) || st.is(Blocks.SANDSTONE) || st.is(Blocks.PACKED_ICE) || st.is(Blocks.ICE) || st.is(Blocks.END_STONE)
          || st.is(Blocks.SNOW) || st.is(Blocks.DEEPSLATE) || st.is(Blocks.NETHERRACK) || st.is(Blocks.SOUL_SAND) || st.is(Blocks.SOUL_SOIL) || st.is(Blocks.BASALT) || st.is(Blocks.BLACKSTONE)) return true;
      Identifier id = BuiltInRegistries.BLOCK.getKey(st.getBlock());
      return id.getNamespace().equals("noctis") && id.getPath().matches(".*(stone|soil|turf|loam|ash|sand|mud|moss|flesh|bone_block|slate|rock|earth|salt|ice|_ore)$") && !id.getPath().matches(".*(brick|cobble|polished|chiseled|smooth).*");
    });
  }
}
