package br.noctis;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Random;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

/**
 * Where people can stand in one settlement (docs/POPULATION.md): read once from the blocks of the built town, a few chunks a
 * tick, and kept in memory. A spot is a solid floor with two free blocks over it and at least two open sides; roof tops and
 * sealed pockets are thrown out. Spots are sorted by what stands beside them: a forge, a brewing stand, a counter, a lectern,
 * a field, a bed, a fire or a table. Nothing here changes a block.
 */
final class TownLayout {
  static final int FORGE = 0, BREW = 1, TRADE = 2, STUDY = 3, FARM = 4, SOCIAL = 5, HOME = 6, STREET = 7, KINDS = 8;
  /** Most spots kept of each kind, and the widest a town is read (blocks from the centre). */
  static final int KEEP = 96, MAX_RADIUS = 96, BELOW = 6, ABOVE = 58;

  @SuppressWarnings("unchecked")
  final List<BlockPos>[] spots = new List[KINDS];

  BlockPos gather;
  private final WorldBrain.Settlement s;
  private final int r, x0, z0, w, y0, h;
  /** 0 nothing, 1 a spot, 2 a door or a step: walked through, never stood on. */
  private byte[] cells;
  private byte[] near;
  private int column;

  /** What somebody standing at a station is doing (synced to the body, {@link TownFolk#act}). */
  static final int STAND = 0, TALK = 1, WORK_AT = 2, QUEUE = 3, SIT = 4;

  /** A place somebody belongs to while the town is up and about: where, facing where, doing what, at which kind of place. */
  record Station(BlockPos pos, float yaw, int act, int kind, boolean post) {}

  /** The stations, whole places first to last, so that the first people of a town make crowds and not a thin spread. */
  final List<Station> stations = new ArrayList<>();
  /** Passages out of the town, for the guard pairs. */
  final List<BlockPos> gates = new ArrayList<>();
  @SuppressWarnings("unchecked")
  private final List<BlockPos>[] anchors = new List[KINDS];
  private final List<BlockPos> seats = new ArrayList<>();
  /** Highest water or lava of each column, or MIN_VALUE. */
  private int[] wet;
  /** Cells under the open sky, noted while the chunks are read so that the last pass needs no world. */
  private boolean[] open;
  private java.util.concurrent.CompletableFuture<Void> filling;
  /** Some of the town was not loaded when it was read: it is read again when a player walks in. */
  boolean partial;
  private final List<int[]> chunks = new ArrayList<>();
  private int next;
  private List<BoundingBox> pieces;
  private boolean done;

  TownLayout(ServerLevel l, WorldBrain.Settlement s) {
    this.s = s;
    r = Math.clamp(s.radius, 16, MAX_RADIUS);
    x0 = s.x - r;
    z0 = s.z - r;
    w = r * 2 + 1;
    y0 = Math.max(l.getMinY() + 1, s.y - BELOW);
    h = Math.min(l.getMaxY() - 2, s.y + ABOVE) - y0 + 1;
    cells = new byte[w * w * Math.max(1, h)];
    near = new byte[cells.length];
    open = new boolean[cells.length];
    wet = new int[w * w];
    Arrays.fill(wet, Integer.MIN_VALUE);
    for (int k = 0; k < KINDS; k++) anchors[k] = new ArrayList<>();
    for (int cx = x0 >> 4; cx <= (s.x + r) >> 4; cx++)
      for (int cz = z0 >> 4; cz <= (s.z + r) >> 4; cz++) chunks.add(new int[] {cx, cz});
    int mx = s.x >> 4, mz = s.z >> 4;
    chunks.sort((a, b) -> Integer.compare(Math.abs(a[0] - mx) + Math.abs(a[1] - mz), Math.abs(b[0] - mx) + Math.abs(b[1] - mz)));
    for (int k = 0; k < KINDS; k++) spots[k] = new ArrayList<>();
  }

  boolean done() {
    return done;
  }

  /**
   * Reads chunks until the time is spent. A chunk that is not loaded is waited for (returns false) unless {@code giveUp}, when it
   * is left out. Returns true if anything was done.
   */
  boolean step(ServerLevel l, long budgetNanos, boolean giveUp) {
    if (done) return false;
    int from = next;
    long t0 = System.nanoTime();
    if (pieces == null) pieces = pieces(l);
    while (next < chunks.size()) {
      var c = chunks.get(next);
      var chunk = l.getChunkSource().getChunkNow(c[0], c[1]);
      if (chunk == null) {
        if (!giveUp) return next > from;
        partial = true;
      } else {
        // one column of blocks at a time, so that a tall town never costs a whole chunk in one tick
        while (column < 256) {
          int x = (c[0] << 4) + (column & 15), z = (c[1] << 4) + (column >> 4);
          column++;
          if (x >= x0 && x < x0 + w && z >= z0 && z < z0 + w) read(l, x, z);
          if (System.nanoTime() - t0 > budgetNanos) return true;
        }
      }
      column = 0;
      next++;
    }
    // the flood fill touches no world: it runs beside the server thread (a generous budget, as in the tests, runs it here)
    if (filling == null) {
      if (budgetNanos > 10_000_000) filling = java.util.concurrent.CompletableFuture.runAsync(this::finish, Runnable::run);
      else filling = java.util.concurrent.CompletableFuture.runAsync(this::finish);
    }
    if (!filling.isDone()) return false;
    filling.join();
    cells = null;
    near = null;
    open = null;
    return done = true;
  }

  /** The boxes of the structure this settlement was found by, so that the wild ground around it is not peopled. Empty when unknown. */
  private List<BoundingBox> pieces(ServerLevel l) {
    var out = new ArrayList<BoundingBox>();
    var registry = l.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    int reach = (r >> 4) + 1;
    for (int cx = (s.x >> 4) - reach; cx <= (s.x >> 4) + reach && out.isEmpty(); cx++)
      for (int cz = (s.z >> 4) - reach; cz <= (s.z >> 4) + reach && out.isEmpty(); cz++) {
        var chunk = l.getChunkSource().getChunkNow(cx, cz);
        if (chunk == null) continue;
        for (var e : chunk.getAllStarts().entrySet()) {
          var id = registry.getKey(e.getKey());
          if (id == null || !id.getPath().equals(s.site) || !e.getValue().isValid()) continue;
          var centre = e.getValue().getBoundingBox().getCenter();
          if (centre.getX() == s.x && centre.getZ() == s.z) for (var p : e.getValue().getPieces()) out.add(p.getBoundingBox());
        }
      }
    return out;
  }

  private int index(int x, int y, int z) {
    return ((y - y0) * w + (z - z0)) * w + (x - x0);
  }

  private boolean in(int x, int y, int z) {
    return x >= x0 && z >= z0 && y >= y0 && x < x0 + w && z < z0 + w && y < y0 + h;
  }

  private void read(ServerLevel l, int x, int z) {
    var at = new BlockPos.MutableBlockPos();
    boolean sky = l.dimensionType().hasSkyLight() && !l.dimensionType().hasCeiling();
    BoundingBox box = null;
    if (pieces != null && !pieces.isEmpty()) {
      for (var p : pieces)
        if (x >= p.minX() && x <= p.maxX() && z >= p.minZ() && z <= p.maxZ()) {
          box = p;
          break;
        }
      if (box == null) {
        // the water beyond the walls still matters: nobody stands about on the bank
        for (int y = y0; y < y0 + h; y++) if (!l.getBlockState(at.set(x, y, z)).getFluidState().isEmpty()) wet[(z - z0) * w + (x - x0)] = y;
        return;
      }
    }
    for (int y = y0; y < y0 + h; y++) {
      var state = l.getBlockState(at.set(x, y, z));
      if (state.isAir()) {
        if (floor(l, at.set(x, y - 1, z)) && clear(l, at.set(x, y + 1, z))) cells[index(x, y, z)] = 1;
        continue;
      }
      if (!state.getFluidState().isEmpty()) wet[(z - z0) * w + (x - x0)] = y;
      int kind = workplace(state);
      if (kind >= 0) {
        mark(x, y, z, kind);
        if (anchors[kind].size() < 4000) anchors[kind].add(new BlockPos(x, y, z));
      }
      if (seat(state) && seats.size() < 400) seats.add(new BlockPos(x, y, z));
      if (state.getBlock() instanceof DoorBlock || state.getBlock() instanceof StairBlock || state.getBlock() instanceof SlabBlock) cells[index(x, y, z)] = 2;
      else if (passable(l, at, state) && floor(l, at.set(x, y - 1, z)) && clear(l, at.set(x, y + 1, z))) cells[index(x, y, z)] = 1;
      // a bottom step or slab is walked over: the free block above it joins the floors
      if ((state.getBlock() instanceof StairBlock || state.getBlock() instanceof SlabBlock) && y + 1 < y0 + h && clear(l, at.set(x, y + 1, z)) && cells[index(x, y + 1, z)] == 0)
        cells[index(x, y + 1, z)] = 2;
    }
    for (int y = y0; y < y0 + h; y++) if (sky && cells[index(x, y, z)] == 1 && l.canSeeSky(at.set(x, y, z))) open[index(x, y, z)] = true;
  }

  /** Marks every cell beside a workplace with its kind (one bit each, the last kind wins the street). */
  private void mark(int x, int y, int z, int kind) {
    for (int dx = -1; dx <= 1; dx++)
      for (int dz = -1; dz <= 1; dz++)
        for (int dy = -1; dy <= 1; dy++)
          if (in(x + dx, y + dy, z + dz)) near[index(x + dx, y + dy, z + dz)] |= (byte) (1 << kind);
  }

  /** Is this a floor to stand on: a full top face, a path or a field. Never a fire, magma, leaves or a fence. */
  static boolean floor(BlockGetter l, BlockPos p) {
    var s = l.getBlockState(p);
    if (s.isAir() || !s.getFluidState().isEmpty()) return false;
    if (s.is(Blocks.DIRT_PATH) || s.is(Blocks.FARMLAND) || s.is(Blocks.SOUL_SAND)) return true;
    if (s.is(BlockTags.LEAVES) || s.is(Blocks.MAGMA_BLOCK) || s.is(BlockTags.CAMPFIRES) || s.is(Blocks.CACTUS)) return false;
    return s.isFaceSturdy(l, p, Direction.UP);
  }

  private static boolean passable(BlockGetter l, BlockPos p, BlockState s) {
    if (!s.getFluidState().isEmpty() || s.is(BlockTags.FIRE) || s.is(Blocks.COBWEB) || s.is(Blocks.POWDER_SNOW) || s.is(Blocks.SWEET_BERRY_BUSH) || s.is(BlockTags.PORTALS)) return false;
    var shape = s.getCollisionShape(l, p);
    return shape.isEmpty() || shape.max(Direction.Axis.Y) <= .13;
  }

  private static boolean clear(BlockGetter l, BlockPos p) {
    var s = l.getBlockState(p);
    return s.isAir() || passable(l, p, s);
  }

  /** Can a person be put here now: a floor, and two free blocks. */
  static boolean standable(BlockGetter l, BlockPos p) {
    return clear(l, p) && clear(l, p.above()) && floor(l, p.below());
  }

  /** What kind of work or rest a block offers, or -1. */
  static int workplace(BlockState s) {
    Block b = s.getBlock();
    if (b instanceof BedBlock || Coffin.is(s)) return HOME;
    if (s.is(BlockTags.ANVIL) || b == Blocks.SMITHING_TABLE || b == Blocks.BLAST_FURNACE || b == Blocks.FURNACE || b == Blocks.GRINDSTONE || b == Blocks.STONECUTTER) return FORGE;
    if (b == Blocks.BREWING_STAND || b == Blocks.CAULDRON || b == Blocks.WATER_CAULDRON || b == Blocks.LAVA_CAULDRON) return BREW;
    if (b == Blocks.BARREL || b == Blocks.LOOM || b == Blocks.CARTOGRAPHY_TABLE || b == Blocks.FLETCHING_TABLE || b == Blocks.SMOKER) return TRADE;
    if (b == Blocks.LECTERN || b == Blocks.ENCHANTING_TABLE || b == Blocks.BOOKSHELF || b == Blocks.CHISELED_BOOKSHELF) return STUDY;
    if (b == Blocks.FARMLAND || b == Blocks.COMPOSTER || b == Blocks.HAY_BLOCK) return FARM;
    if (b == Blocks.BELL || b == Blocks.CAKE || s.is(BlockTags.CAMPFIRES) || b == Blocks.CRAFTING_TABLE) return SOCIAL;
    var id = BuiltInRegistries.BLOCK.getKey(b);
    if (!id.getNamespace().equals("noctis")) return -1;
    String path = id.getPath();
    if (path.endsWith("_table") || path.endsWith("_stool") || path.endsWith("_bench")) return SOCIAL;
    if (path.endsWith("_counter") || path.endsWith("_stall") || path.endsWith("_crate")) return TRADE;
    if (path.endsWith("_bookshelf")) return STUDY;
    if (path.contains("anvil") || path.contains("forge")) return FORGE;
    return -1;
  }

  // ------------------------------------------------------------------ the pass over what was read

  private void finish() {
    var seen = new byte[cells.length];
    var queue = new ArrayDeque<Integer>();
    var part = new ArrayList<Integer>();
    var kept = new ArrayList<Integer>();
    int[] lowest = new int[w * w];
    Arrays.fill(lowest, Integer.MAX_VALUE);
    for (int i = 0; i < cells.length; i++) {
      if (!open[i]) continue;
      int c = i / w % w * w + i % w;
      lowest[c] = Math.min(lowest[c], y0 + i / w / w);
    }
    // parts of the town that hang together; one with no bed, door-side work or table is a roof or a pocket
    for (int i = 0; i < cells.length; i++) {
      if (cells[i] == 0 || seen[i] != 0) continue;
      part.clear();
      queue.add(i);
      seen[i] = 1;
      boolean lived = false;
      while (!queue.isEmpty()) {
        int c = queue.poll();
        part.add(c);
        if (near[c] != 0) lived = true;
        int x = x0 + c % w, z = z0 + c / w % w, y = y0 + c / w / w;
        for (int d = 0; d < 4; d++) {
          int nx = x + (d == 0 ? 1 : d == 1 ? -1 : 0), nz = z + (d == 2 ? 1 : d == 3 ? -1 : 0);
          for (int ny = y - 1; ny <= y + 1; ny++) {
            if (!in(nx, ny, nz)) continue;
            int n = index(nx, ny, nz);
            if (cells[n] == 0 || seen[n] != 0) continue;
            seen[n] = 1;
            queue.add(n);
          }
        }
      }
      if (part.size() >= 12 && (lived || part.size() >= 400)) kept.addAll(part);
    }
    var rng = new Random(s.id.getMostSignificantBits());
    Collections.shuffle(kept, rng);
    BlockPos best = null;
    double bd = Double.MAX_VALUE;
    for (int n = 0; n < kept.size(); n++) {
      int c = kept.get(n);
      if (cells[c] != 1) continue;
      int x = x0 + c % w, z = z0 + c / w % w, y = y0 + c / w / w;
      // a spot high over the open ground beside it is a roof or a wall top
      if (open[c] && high(lowest, x, y, z) || bank(x, y, z)) {
        kept.set(n, -1);
        continue;
      }
      int sides = 0;
      for (int d = 0; d < 4; d++) {
        int nx = x + (d == 0 ? 1 : d == 1 ? -1 : 0), nz = z + (d == 2 ? 1 : d == 3 ? -1 : 0);
        if (in(nx, y, nz) && cells[index(nx, y, nz)] != 0) sides++;
      }
      if (sides < 2) {
        kept.set(n, -1);
        continue;
      }
      var p = new BlockPos(x, y, z);
      boolean any = false;
      for (int k = 0; k < STREET; k++)
        if ((near[c] & 1 << k) != 0) {
          any = true;
          if (spots[k].size() < KEEP) spots[k].add(p);
        }
      if (!any && open[c] && spots[STREET].size() < KEEP * 3) spots[STREET].add(p);
      if (open[c] && sides == 4) {
        double d = Math.hypot(x - s.x, z - s.z) + (near[c] & 1 << SOCIAL) * -.5 + Math.abs(y - s.y) * 2;
        if (d < bd) {
          bd = d;
          best = p;
        }
      }
    }
    // a town without sky (the Nether's ceiling, a hall): its open floors are its streets
    if (spots[STREET].isEmpty())
      for (int c : kept) {
        if (spots[STREET].size() >= KEEP * 3) break;
        if (c >= 0 && cells[c] == 1 && near[c] == 0) spots[STREET].add(new BlockPos(x0 + c % w, y0 + c / w / w, z0 + c / w % w));
      }
    gather = best != null ? best : spots[STREET].isEmpty() ? null : spots[STREET].getFirst();
    // the square is where the stalls and tables stand thickest under the sky, nearest the middle among equals
    var lively = new ArrayList<>(spots[TRADE]);
    lively.addAll(spots[SOCIAL]);
    int most = 0;
    double near = 0;
    for (var p : lively) {
      if (!open(p)) continue;
      int n = 0;
      for (var q : lively) if (q.distSqr(p) < 144) n++;
      double d = Math.hypot(p.getX() - s.x, p.getZ() - s.z);
      if (n > most || n == most && d < near) {
        most = n;
        near = d;
        gather = p;
      }
    }
    var good = new java.util.HashSet<BlockPos>();
    for (int c : kept) if (c >= 0 && cells[c] == 1) good.add(new BlockPos(x0 + c % w, y0 + c / w / w, z0 + c / w % w));
    findGates(good);
    place(good, rng);
  }

  /** Water or lava just below, a few steps away: a bank, a moat's edge, a quay outside the wall. */
  private boolean bank(int x, int y, int z) {
    for (int dx = -3; dx <= 3; dx++)
      for (int dz = -3; dz <= 3; dz++) {
        int cx = x + dx - x0, cz = z + dz - z0;
        if (cx < 0 || cz < 0 || cx >= w || cz >= w) continue;
        int top = wet[cz * w + cx];
        if (top >= y - 3 && top <= y - 1) return true;
      }
    return false;
  }

  /** A roofed way with walls to both sides and the sky before and behind: the outermost of those are the gates. */
  private void findGates(java.util.Set<BlockPos> good) {
    var found = new ArrayList<BlockPos>();
    for (var p : good) {
      int i = index(p.getX(), p.getY(), p.getZ());
      if (open[i]) continue;
      for (int axis = 0; axis < 2; axis++)
        if (sky(p, axis, 1) && sky(p, axis, -1) && wall(p, 1 - axis, 1) && wall(p, 1 - axis, -1)) {
          found.add(p);
          break;
        }
    }
    found.sort((a, b) -> Double.compare(Math.hypot(b.getX() - s.x, b.getZ() - s.z), Math.hypot(a.getX() - s.x, a.getZ() - s.z)));
    for (var p : found)
      if (gates.size() < 3 && gates.stream().allMatch(g -> g.distSqr(p) > 256)) gates.add(p);
  }

  private boolean sky(BlockPos p, int axis, int dir) {
    for (int k = 1; k <= 4; k++) {
      int x = p.getX() + (axis == 0 ? k * dir : 0), z = p.getZ() + (axis == 1 ? k * dir : 0);
      if (!in(x, p.getY(), z) || cells[index(x, p.getY(), z)] == 0) return false;
      if (open[index(x, p.getY(), z)]) return true;
    }
    return false;
  }

  private boolean wall(BlockPos p, int axis, int dir) {
    for (int k = 1; k <= 3; k++) {
      int x = p.getX() + (axis == 0 ? k * dir : 0), z = p.getZ() + (axis == 1 ? k * dir : 0);
      if (in(x, p.getY(), z) && cells[index(x, p.getY(), z)] == 0) return true;
    }
    return false;
  }

  // ------------------------------------------------------------------ the places where people gather and work

  /** Stalls with a seller and a queue, circles of talk in the squares and taverns, sitters, hands at the forges and fields. */
  private void place(java.util.Set<BlockPos> good, Random rng) {
    var used = new java.util.HashSet<BlockPos>();
    var places = new ArrayList<BlockPos>();
    int[] order = {SOCIAL, TRADE, FORGE, BREW, FARM, STUDY};
    int[] most = {10, 16, 6, 4, 6, 3};
    // the square first, then the stalls nearest to it, so the middle of the town is the busiest
    if (gather != null) circle(gather, SOCIAL, 6, good, used, places);
    for (int k = 0; k < order.length; k++) {
      int kind = order[k], done = 0;
      var list = new ArrayList<>(anchors[kind]);
      var centre = gather != null ? gather : new BlockPos(s.x, s.y, s.z);
      list.sort((a, b) -> a.distSqr(centre) != b.distSqr(centre) ? Double.compare(a.distSqr(centre), b.distSqr(centre)) : Long.compare(a.asLong(), b.asLong()));
      for (var a : list) {
        if (done >= most[k]) break;
        if (places.stream().anyMatch(p -> p.distSqr(a) < 36)) continue;
        boolean made = switch (kind) {
          case TRADE -> stall(a, good, used, places, rng);
          case SOCIAL -> circle(a, kind, 4, good, used, places);
          default -> hands(a, kind, kind == FARM ? 3 : 2, good, used, places);
        };
        if (made) done++;
      }
    }
    nearFirst();
  }

  /** Where each place's stations begin in {@link #stations}. */
  private final List<Integer> starts = new ArrayList<>();

  /**
   * Whole places, those under the open sky and nearest the square first: a town's people fill its middle to the brim before the
   * back rooms, so the crowd is where a visitor looks.
   */
  private void nearFirst() {
    var places = new ArrayList<List<Station>>();
    for (int k = 0; k < starts.size(); k++) places.add(new ArrayList<>(stations.subList(starts.get(k), k + 1 < starts.size() ? starts.get(k + 1) : stations.size())));
    var centre = gather != null ? gather : new BlockPos(s.x, s.y, s.z);
    places.sort((a, b) -> {
      var p = a.getFirst().pos();
      var q = b.getFirst().pos();
      int sky = Boolean.compare(!open(p), !open(q));
      return sky != 0 ? sky : Double.compare(p.distSqr(centre), q.distSqr(centre));
    });
    stations.clear();
    for (var p : places) stations.addAll(p);
  }

  /** Under the sky or a few steps from it: a stall's awning is still out of doors. */
  private boolean open(BlockPos p) {
    for (int dx = -3; dx <= 3; dx += 3)
      for (int dz = -3; dz <= 3; dz += 3)
        if (in(p.getX() + dx, p.getY(), p.getZ() + dz) && open[index(p.getX() + dx, p.getY(), p.getZ() + dz)]) return true;
    return false;
  }

  private static float facing(BlockPos from, BlockPos to) {
    return (float) Math.toDegrees(Math.atan2(-(to.getX() - from.getX()), to.getZ() - from.getZ()));
  }

  /** Free floor around a thing, nearest first. */
  private List<BlockPos> ring(BlockPos a, int min, int max, java.util.Set<BlockPos> good, java.util.Set<BlockPos> used) {
    var out = new ArrayList<BlockPos>();
    for (int dx = -max; dx <= max; dx++)
      for (int dz = -max; dz <= max; dz++)
        for (int dy = -1; dy <= 1; dy++) {
          if (Math.max(Math.abs(dx), Math.abs(dz)) < min) continue;
          var p = a.offset(dx, dy, dz);
          if (good.contains(p) && !used.contains(p)) out.add(p);
        }
    out.sort((p, q) -> p.distSqr(a) != q.distSqr(a) ? Double.compare(p.distSqr(a), q.distSqr(a)) : Long.compare(p.asLong(), q.asLong()));
    return out;
  }

  private void stand(BlockPos p, float yaw, int act, int kind, boolean post, java.util.Set<BlockPos> used) {
    used.add(p);
    stations.add(new Station(p, yaw, act, kind, post));
  }

  private boolean stall(BlockPos a, java.util.Set<BlockPos> good, java.util.Set<BlockPos> used, List<BlockPos> places, Random rng) {
    var near = ring(a, 1, 2, good, used);
    if (near.isEmpty()) return false;
    places.add(a);
    starts.add(stations.size());
    var seller = near.getFirst();
    int sx = Integer.signum(seller.getX() - a.getX()), sz = Integer.signum(seller.getZ() - a.getZ());
    // the queue runs out from the side with the most room
    int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
    List<BlockPos> line = List.of();
    for (var d : dirs) {
      var l = new ArrayList<BlockPos>();
      for (int k = 1; k <= 5 && l.size() < 3; k++)
        for (int dy = -1; dy <= 1; dy++) {
          var p = a.offset(d[0] * k, dy, d[1] * k);
          if (good.contains(p) && !used.contains(p) && !p.equals(seller)) {
            l.add(p);
            break;
          }
        }
      if (l.size() > line.size()) line = l;
    }
    stand(seller, line.isEmpty() ? facing(seller, a) : facing(seller, line.getFirst()), WORK_AT, TRADE, true, used);
    for (var p : line) stand(p, facing(p, a), QUEUE, TRADE, false, used);
    int browsers = 0;
    for (var p : ring(a, 1, 3, good, used)) {
      if (browsers >= 2) break;
      if (used.stream().anyMatch(u -> u.distSqr(p) < 2)) continue;
      stand(p, facing(p, a), TALK, TRADE, false, used);
      browsers++;
    }
    return true;
  }

  /** People round a table, a fire or the middle of the square, some on the seats beside it. */
  private boolean circle(BlockPos a, int kind, int n, java.util.Set<BlockPos> good, java.util.Set<BlockPos> used, List<BlockPos> places) {
    int before = stations.size();
    for (var seat : seats) {
      if (stations.size() - before >= 3) break;
      if (seat.distSqr(a) > 16 || used.contains(seat)) continue;
      stand(seat, facing(seat, a), SIT, kind, false, used);
    }
    var near = ring(a, 0, 4, good, used);
    for (var centre : near) {
      var round = ring(centre, 1, 2, good, used);
      if (round.size() < 3) continue;
      var picked = new ArrayList<BlockPos>();
      for (var p : round) {
        if (picked.size() >= n) break;
        if (picked.stream().allMatch(q -> q.distSqr(p) >= 2)) picked.add(p);
      }
      for (var p : picked) stand(p, facing(p, centre), TALK, kind, false, used);
      used.add(centre);
      break;
    }
    if (stations.size() == before) return false;
    places.add(a);
    starts.add(before);
    return true;
  }

  private boolean hands(BlockPos a, int kind, int n, java.util.Set<BlockPos> good, java.util.Set<BlockPos> used, List<BlockPos> places) {
    int made = 0;
    for (var p : ring(a, kind == FARM ? 0 : 1, kind == FARM ? 3 : 2, good, used)) {
      if (made >= n) break;
      if (used.stream().anyMatch(u -> u.distSqr(p) < (kind == FARM ? 5 : 2))) continue;
      stand(p, p.equals(a) ? 0 : facing(p, a), WORK_AT, kind, made == 0, used);
      made++;
    }
    if (made == 0) return false;
    places.add(a);
    starts.add(stations.size() - made);
    return true;
  }

  static boolean seat(BlockState s) {
    var id = BuiltInRegistries.BLOCK.getKey(s.getBlock());
    if (!id.getNamespace().equals("noctis")) return false;
    String p = id.getPath();
    return p.endsWith("_stool") || p.endsWith("_bench") || p.endsWith("_chair");
  }

  private boolean high(int[] lowest, int x, int y, int z) {
    for (int dx = -5; dx <= 5; dx++)
      for (int dz = -5; dz <= 5; dz++) {
        int cx = x + dx - x0, cz = z + dz - z0;
        if (cx < 0 || cz < 0 || cx >= w || cz >= w) continue;
        if (lowest[cz * w + cx] < y - 3) return true;
      }
    return false;
  }

  /** The spot number {@code n} of a kind, falling back to the street and the square; null when the town has nowhere to stand. */
  BlockPos pick(int kind, int n) {
    var list = spots[kind];
    if (list.isEmpty()) list = spots[STREET];
    return list.isEmpty() ? gather : list.get(Math.floorMod(n, list.size()));
  }

  /** A spot near the square: the crowd stands around it, not on one block. */
  BlockPos around(int n) {
    if (gather == null) return pick(STREET, n);
    var near = new ArrayList<BlockPos>();
    for (int k : new int[] {SOCIAL, STREET})
      for (var p : spots[k]) if (p.distSqr(gather) <= 100) near.add(p);
    return near.isEmpty() ? gather : near.get(Math.floorMod(n * 7, near.size()));
  }

  int count() {
    int n = 0;
    for (var l : spots) n += l.size();
    return n;
  }
}
