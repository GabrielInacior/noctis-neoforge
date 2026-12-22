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
      if (box == null) return;
    }
    for (int y = y0; y < y0 + h; y++) {
      var state = l.getBlockState(at.set(x, y, z));
      if (state.isAir()) {
        if (floor(l, at.set(x, y - 1, z)) && clear(l, at.set(x, y + 1, z))) cells[index(x, y, z)] = 1;
        continue;
      }
      int kind = workplace(state);
      if (kind >= 0) mark(x, y, z, kind);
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
    for (int c : kept) {
      if (cells[c] != 1) continue;
      int x = x0 + c % w, z = z0 + c / w % w, y = y0 + c / w / w;
      // a spot high over the open ground beside it is a roof or a wall top
      if (open[c] && high(lowest, x, y, z)) continue;
      int sides = 0;
      for (int d = 0; d < 4; d++) {
        int nx = x + (d == 0 ? 1 : d == 1 ? -1 : 0), nz = z + (d == 2 ? 1 : d == 3 ? -1 : 0);
        if (in(nx, y, nz) && cells[index(nx, y, nz)] != 0) sides++;
      }
      if (sides < 2) continue;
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
        if (cells[c] == 1 && near[c] == 0) spots[STREET].add(new BlockPos(x0 + c % w, y0 + c / w / w, z0 + c / w % w));
      }
    gather = best != null ? best : spots[STREET].isEmpty() ? null : spots[STREET].getFirst();
    if (!spots[SOCIAL].isEmpty()) gather = spots[SOCIAL].getFirst();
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
