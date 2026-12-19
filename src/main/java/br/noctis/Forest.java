package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * The trees of the Limiar's forests (docs/REALMS.md): redwood-scale Elder giants with buttress roots, hollow trunks and layered crowns; moon pines;
 * Rootfall trees standing on arching roots; thorn trees; mist willows; fallen giants and root stumps. All of them are placed as features
 * ({@link Wonders#reg}); each writes at most 16 blocks away from its origin (one chunk beyond the chunk it is placed in), which {@link W} enforces.
 * Logs are {@code elderwood_log} (giants) and {@code ghostwood_log}; leaves are persistent and chosen by forest ({@link W#main}), so a crown never decays.
 */
final class Forest {
  static void init() {
    Wonders.reg("elder_giant", Forest::elderGiant);
    Wonders.reg("elder_tree", Forest::elderTree);
    Wonders.reg("moon_pine", Forest::moonPine);
    Wonders.reg("rootfall_tree", Forest::rootfallTree);
    Wonders.reg("thorn_tree", Forest::thornTree);
    Wonders.reg("mist_willow", Forest::mistWillow);
    Wonders.reg("fallen_giant", Forest::fallenGiant);
    Wonders.reg("root_stump", Forest::rootStump);
    ForestWorks.init();
  }

  /** A bounded writer: nothing is written farther than 15 blocks outside the chunk of the origin, and the sky limit is respected. */
  static final class W {
    final WorldGenLevel l;
    final int minX, maxX, minZ, maxZ, top;
    final BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
    /** The leaves of the forest under the origin: a main kind and an accent that shows in patches (docs/REALMS.md 2d). */
    final BlockState main, accent;
    final int accentPct, patchSeed;
    /** The bark of the trunks of the forest: dark furrowed elderwood, mournwood under the Rootfall, thornwood in the thicket, pale ghostwood in the pines and the mist. */
    final String logId;
    /** What hangs from the crowns: moon lichen, green moss, or both. */
    final String vineA, vineB;

    W(WorldGenLevel l, BlockPos o) {
      this.l = l;
      minX = (o.getX() & ~15) - 15;
      maxX = (o.getX() & ~15) + 30;
      minZ = (o.getZ() & ~15) - 15;
      maxZ = (o.getZ() & ~15) + 30;
      top = l.getMaxY() - 2;
      String bio = Wonders.biome(l, o);
      String[] set = LEAF_SETS.getOrDefault(bio, LEAF_SETS.get(""));
      main = leafState(set[0]);
      accent = set[1] == null ? main : leafState(set[1]);
      accentPct = Integer.parseInt(set[2]);
      patchSeed = (o.getX() * 73856093) ^ (o.getZ() * 19349663);
      vineA = bio.equals("silverwood") || bio.equals("mist_grove") ? "hang_moss" : "moon_vine";
      vineB = bio.equals("mist_grove") || bio.equals("fang_thicket") ? "moon_vine" : vineA;
      logId = switch (bio) {
        case "rootfall" -> "mournwood_log";
        case "fang_thicket" -> "thornwood_log";
        case "moon_pinewood", "mist_grove" -> "ghostwood_log";
        default -> "elderwood_log";
      };
    }

    boolean in(int x, int y, int z) {
      return x >= minX && x <= maxX && z >= minZ && z <= maxZ && y < top && y > l.getMinY();
    }

    int height(int x, int z) {
      return in(x, 0, z) ? l.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) : Integer.MIN_VALUE;
    }

    /** A log (or any wood block) over air, leaves, plants and snow; never over terrain. */
    void log(int x, int y, int z, BlockState s) {
      if (!in(x, y, z)) return;
      var cur = l.getBlockState(m.set(x, y, z));
      if (cur.isAir() || cur.canBeReplaced() || cur.is(BlockTags.LEAVES)) l.setBlock(m, s, 2);
    }

    /** Wood that may also bite into the ground (roots and the foot of a trunk). */
    void root(int x, int y, int z, BlockState s) {
      if (!in(x, y, z)) return;
      var cur = l.getBlockState(m.set(x, y, z));
      if (cur.isAir() || cur.canBeReplaced() || cur.is(BlockTags.LEAVES) || !cur.is(BlockTags.LOGS) && cur.getFluidState().isEmpty()) l.setBlock(m, s, 2);
    }

    void leaf(int x, int y, int z) {
      if (!in(x, y, z)) return;
      var cur = l.getBlockState(m.set(x, y, z));
      if (cur.isAir() || cur.canBeReplaced()) l.setBlock(m, accentAt(x, y, z) ? accent : main, 2);
    }

    /** Accent leaves come in patches of about three blocks (a hash of the coarse cell) with a few stray leaves among the main kind. */
    boolean accentAt(int x, int y, int z) {
      if (accent == main) return false;
      int h = ((x >> 1) * 374761393 + (y >> 1) * 668265263 + (z >> 1) * 2147483647 + patchSeed) * 1274126177;
      h ^= h >>> 13;
      int fine = (x * 31 + y * 17 + z * 7) & 15;
      return Math.floorMod(h, 100) < accentPct || fine == 0 && accentPct > 0;
    }

    /** A forced write inside the window (decks, floors, furniture). */
    void put(int x, int y, int z, BlockState s) {
      if (in(x, y, z)) l.setBlock(m.set(x, y, z), s, 2);
    }

    BlockState at(int x, int y, int z) {
      return in(x, y, z) ? l.getBlockState(m.set(x, y, z)) : net.minecraft.world.level.block.Blocks.BEDROCK.defaultBlockState();
    }

    /** The first free cell above the true ground (leaves, logs and plants do not count as ground); MIN_VALUE outside the window. */
    int ground(int x, int z) {
      if (!in(x, 0, z)) return Integer.MIN_VALUE;
      int y = l.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z);
      for (int i = 0; i < 90 && y > l.getMinY() + 2; i++, y--) {
        var s = l.getBlockState(m.set(x, y - 1, z));
        if (s.isSolid() && !s.is(BlockTags.LEAVES) && !s.is(BlockTags.LOGS) && !s.canBeReplaced() && s.getFluidState().isEmpty()) return y;
      }
      return y;
    }

    void air(int x, int y, int z) {
      if (in(x, y, z)) l.setBlock(m.set(x, y, z), net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 2);
    }

    /** A ragged disc of leaves; {@code gap} is the chance that a cell of the rim is left out. */
    void disc(int cx, int y, int cz, double rad, RandomSource r, double gap) {
      int ri = (int) Math.ceil(rad);
      for (int dx = -ri; dx <= ri; dx++)
        for (int dz = -ri; dz <= ri; dz++) {
          double d = Math.sqrt(dx * dx + dz * dz);
          if (d > rad + .3) continue;
          if (d > rad - 1.2 && r.nextDouble() < gap) continue;
          leaf(cx + dx, y, cz + dz);
        }
    }

    void blob(int cx, int cy, int cz, double rad, RandomSource r) {
      int ri = (int) Math.ceil(rad);
      for (int dy = -ri; dy <= ri; dy++)
        for (int dx = -ri; dx <= ri; dx++)
          for (int dz = -ri; dz <= ri; dz++) {
            double d = Math.sqrt(dx * dx + dy * dy * 1.4 + dz * dz);
            if (d > rad + .2 || (d > rad - 1 && r.nextInt(4) == 0)) continue;
            leaf(cx + dx, cy + dy, cz + dz);
          }
    }

    /** A hanging vine of the Limiar from a leaf or log; the strand grows downward while the way is clear. */
    void vine(int x, int y, int z, int len) {
      var s = Wonders.b(((x * 7 + z * 13) & 1) == 0 ? vineA : vineB);
      for (int i = 0; i < len; i++) {
        if (!in(x, y - i, z)) return;
        m.set(x, y - i, z);
        if (!l.getBlockState(m).isAir()) return;
        l.setBlock(m, s, 2);
      }
    }
  }

  /** Leaves per forest: {main, accent, percent of accent}. */
  static final java.util.Map<String, String[]> LEAF_SETS = java.util.Map.of(
      "", new String[] {"ghostwood_leaves", null, "0"},
      "silverwood", new String[] {"amberwood_leaves", "russet_leaves", "28"},
      "moon_pinewood", new String[] {"silver_needles", "ghostwood_leaves", "22"},
      "rootfall", new String[] {"duskleaf", "plumleaf", "30"},
      "fang_thicket", new String[] {"thornleaf", "russet_leaves", "14"},
      "mist_grove", new String[] {"mistleaf", "ghostwood_leaves", "24"});

  static BlockState leafState(String id) {
    return Wonders.b(id).trySetValue(LeavesBlock.PERSISTENT, true);
  }

  static BlockState wood(String id, Direction.Axis a) {
    return Wonders.axis(id, a);
  }

  /** The standing ground of a tree: the surface under the origin, firm and dry, with nothing already growing there. */
  static BlockPos site(WorldGenLevel l, BlockPos o) {
    var g = Wonders.ground(l, o);
    var below = l.getBlockState(g.below());
    if (!l.getBlockState(g).isAir() || !below.isSolid() || !below.getFluidState().isEmpty() || below.is(BlockTags.LOGS) || below.is(BlockTags.LEAVES)) return null;
    return g;
  }

  /** The four footings of a wide trunk must all stand on ground; a giant never straddles a drop. */
  static boolean firm(W w, int gx, int gy, int gz, int x0, int x1, int z0, int z1, int tol) {
    for (int x = x0; x <= x1; x += Math.max(1, x1 - x0))
      for (int z = z0; z <= z1; z += Math.max(1, z1 - z0)) {
        int h = w.height(gx + x, gz + z);
        if (Math.abs(h - gy) > tol) return false;
      }
    return true;
  }

  // ------------------------------------------------------------------ Elder giant: the redwood of the Limiar
  /** 56 to 103 blocks tall, a trunk four wide that narrows to two, buttress roots, branches under a crown of stepped tiers, and sometimes a hollow with a door. */
  static boolean elderGiant(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = site(l, o);
    if (g == null) return false;
    return giant(new W(l, o), l, g, r, -1) > 0;
  }

  /** The giant itself, at an explicit footing and inside an explicit writer window; returns its height or -1 when the site is refused. */
  static int giant(W w, WorldGenLevel l, BlockPos g, RandomSource r, int fixedH) {
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    if (!firm(w, gx, gy, gz, -1, 2, -1, 2, 2)) return -1;
    int H = fixedH > 0 ? fixedH : 56 + r.nextInt(48);
    H = Math.min(H, l.getMaxY() - gy - 12);
    if (H < 40) return -1;
    var log = wood(w.logId, Direction.Axis.Y);
    // trunk: four wide below, corners trimmed in the middle, two wide high, one at the tip; it sinks two blocks so the foot is in the earth
    for (int y = -3; y <= H; y++) {
      double t = (double) Math.max(y, 0) / H;
      for (int dx = -1; dx <= 2; dx++)
        for (int dz = -1; dz <= 2; dz++) {
          boolean corner = (dx == -1 || dx == 2) && (dz == -1 || dz == 2);
          boolean inner = dx >= 0 && dx <= 1 && dz >= 0 && dz <= 1;
          if (t > .92 && !(dx == 0 && dz == 0)) continue;
          if (t > .78 && !inner) continue;
          if (t > .48 && corner) continue;
          w.root(gx + dx, gy + y, gz + dz, log);
        }
    }
    // buttress roots: planks of wood that flare from the trunk and sink into the ground, following the terrain
    int roots = 5 + r.nextInt(4);
    double a0 = r.nextDouble() * Math.PI * 2;
    for (int k = 0; k < roots; k++) {
      double a = a0 + k * Math.PI * 2 / roots + (r.nextDouble() - .5) * .5;
      double dx = Math.cos(a), dz = Math.sin(a);
      int len = 6 + r.nextInt(7);
      for (int s = 0; s <= len; s++) {
        double u = (double) s / len;
        int hgt = 1 + (int) Math.round(7 * Math.pow(1 - u, 1.5));
        double px = .5 + dx * (2.2 + s), pz = .5 + dz * (2.2 + s);
        for (int wd = 0; wd < (u < .55 ? 2 : 1); wd++) {
          int x = gx + (int) Math.floor(px - dz * wd * .9), z = gz + (int) Math.floor(pz + dx * wd * .9);
          int sy = w.height(x, z);
          if (sy == Integer.MIN_VALUE) continue;
          for (int y = sy - 2; y < sy + hgt - 1; y++) w.root(x, y, z, log);
          w.root(x, sy + hgt - 1, z, wood(w.logId, Math.abs(dx) > Math.abs(dz) ? Direction.Axis.X : Direction.Axis.Z));
        }
      }
    }
    // a hollow: a two-by-two room at the foot with a door and a little light
    if (r.nextInt(100) < 40) {
      for (int y = 0; y <= 8; y++)
        for (int dx = 0; dx <= 1; dx++)
          for (int dz = 0; dz <= 1; dz++) w.air(gx + dx, gy + y, gz + dz);
      var d = Direction.from2DDataValue(r.nextInt(4));
      for (int y = 0; y <= 1; y++)
        for (int k = 0; k <= 1; k++) {
          int x = d.getAxis() == Direction.Axis.X ? (d.getStepX() > 0 ? 2 : -1) : k, z = d.getAxis() == Direction.Axis.Z ? (d.getStepZ() > 0 ? 2 : -1) : k;
          w.air(gx + x, gy + y, gz + z);
        }
      for (int dx = 0; dx <= 1; dx++)
        for (int dz = 0; dz <= 1; dz++) {
          l.setBlock(new BlockPos(gx + dx, gy - 1, gz + dz), Wonders.b("silverwood_duff"), 2);
          if (r.nextInt(3) == 0) Wonders.dress(l, new BlockPos(gx + dx, gy, gz + dz), Wonders.b(r.nextBoolean() ? "glow_caps" : "silverbloom"));
        }
      w.log(gx, gy + 4, gz, Wonders.b("spirit_lamp"));
    }
    // branches climbing the upper trunk, each ending in a clump of leaves
    int y0 = (int) (H * .46);
    int nb = 8 + r.nextInt(6);
    for (int k = 0; k < nb; k++) {
      double a = r.nextDouble() * Math.PI * 2;
      int by = y0 + r.nextInt(Math.max(1, (int) (H * .42)));
      int len = 4 + r.nextInt(6);
      double bx = gx + .5 + Math.cos(a) * 1.8, bz = gz + .5 + Math.sin(a) * 1.8;
      int cy = gy + by;
      for (int s = 0; s < len; s++) {
        bx += Math.cos(a);
        bz += Math.sin(a);
        if (s % 3 == 2) cy += r.nextInt(3) == 0 ? 1 : 0;
        w.log((int) Math.floor(bx), cy, (int) Math.floor(bz), wood(w.logId, Math.abs(Math.cos(a)) > Math.abs(Math.sin(a)) ? Direction.Axis.X : Direction.Axis.Z));
        if (s % 4 == 3) w.blob((int) Math.floor(bx), cy + 1, (int) Math.floor(bz), 2.3, r);
      }
      w.blob((int) Math.floor(bx), cy + 1, (int) Math.floor(bz), 3.2, r);
    }
    // the crown: stepped tiers like a spruce the size of a hill, every third layer left open so light falls through in shafts
    int cb = (int) (H * .52);
    for (int y = cb; y <= H + 5; y++) {
      double u = (double) (y - cb) / (H + 5 - cb);
      double rad = 2.2 + 9.5 * Math.pow(1 - u, .85);
      int rel = y - cb;
      if (rel % 6 == 0) rad += 2.2;
      else if (rel % 6 == 1) rad += 1;
      if (rel % 3 == 2 && rel % 6 != 2) continue;
      w.disc(gx, gy + y, gz, rad, r, .35);
    }
    // moon vines drip from the lowest tier
    for (int i = 0; i < 10; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      int rr = 5 + r.nextInt(6);
      int x = gx + (int) Math.round(Math.cos(a) * rr), z = gz + (int) Math.round(Math.sin(a) * rr);
      for (int y = gy + cb + 2; y >= gy + cb - 4; y--)
        if (l.getBlockState(new BlockPos(x, y, z)).is(BlockTags.LEAVES) && l.getBlockState(new BlockPos(x, y - 1, z)).isAir()) {
          w.vine(x, y - 1, z, 3 + r.nextInt(7));
          break;
        }
    }
    return H;
  }

  // ------------------------------------------------------------------ Elder tree: the lesser trees of the great wood
  /** 26 to 46 blocks: a two-wide trunk, a few buttresses, a full round-topped crown of two or three tiers. */
  static boolean elderTree(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = site(l, o);
    if (g == null) return false;
    var w = new W(l, o);
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    if (!firm(w, gx, gy, gz, 0, 1, 0, 1, 2)) return false;
    int H = 26 + r.nextInt(21);
    var log = wood(w.logId, Direction.Axis.Y);
    for (int y = -2; y <= H; y++)
      for (int dx = 0; dx <= 1; dx++)
        for (int dz = 0; dz <= 1; dz++) {
          if (y > H * .8 && !(dx == 0 && dz == 0)) continue;
          w.root(gx + dx, gy + y, gz + dz, log);
        }
    for (int k = 0; k < 3 + r.nextInt(3); k++) {
      double a = r.nextDouble() * Math.PI * 2;
      for (int s = 0; s < 4; s++) {
        int x = gx + (int) Math.floor(.5 + Math.cos(a) * (1.7 + s)), z = gz + (int) Math.floor(.5 + Math.sin(a) * (1.7 + s));
        int sy = w.height(x, z);
        for (int y = sy - 1; y < sy + 3 - s - (s > 2 ? 0 : 0); y++) w.root(x, y, z, log);
      }
    }
    int cb = (int) (H * .5);
    for (int y = cb; y <= H + 3; y++) {
      double u = (double) (y - cb) / (H + 3 - cb);
      double rad = 2.5 + 5.5 * Math.sin(Math.PI * Math.min(1, (1 - u) * .85 + .15));
      if ((y - cb) % 4 == 3) continue;
      w.disc(gx, gy + y, gz, rad, r, .3);
    }
    for (int k = 0; k < 5; k++) {
      double a = r.nextDouble() * Math.PI * 2;
      int by = cb + r.nextInt(Math.max(1, H / 3));
      for (int s = 1; s <= 4; s++) w.log(gx + (int) Math.round(Math.cos(a) * (1 + s)), gy + by, gz + (int) Math.round(Math.sin(a) * (1 + s)),
          wood(w.logId, Math.abs(Math.cos(a)) > Math.abs(Math.sin(a)) ? Direction.Axis.X : Direction.Axis.Z));
    }
    return true;
  }

  // ------------------------------------------------------------------ Moon pine
  /** 28 to 54 blocks, slim, a crown of tiers that narrow evenly to a needle tip, ghostwood trunk. */
  static boolean moonPine(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = site(l, o);
    if (g == null) return false;
    var w = new W(l, o);
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    int H = 28 + r.nextInt(27);
    boolean wide = r.nextInt(3) == 0;
    var log = wood("ghostwood_log", Direction.Axis.Y);
    for (int y = -1; y <= H; y++) {
      w.root(gx, gy + y, gz, log);
      if (wide && y < H * .85) {
        w.root(gx + 1, gy + y, gz, log);
        w.root(gx, gy + y, gz + 1, log);
        w.root(gx + 1, gy + y, gz + 1, log);
      }
    }
    double lean = r.nextDouble() * Math.PI * 2;
    for (int y = 8; y <= H + 3; y++) {   // bare trunk below the first tier, so a walker passes under the pines
      double u = (double) y / (H + 3);
      double rad = 1.2 + 5.6 * Math.pow(1 - u, .9);
      int rel = y % 3;
      if (rel == 2) continue;                  // a gap between tiers: light and sky show through
      if (rel == 1) rad = Math.max(.6, rad - 1.6);
      w.disc(gx, gy + y, gz, rad, r, .3);
    }
    w.leaf(gx, gy + H + 4, gz);
    w.leaf(gx, gy + H + 5, gz);
    return true;
  }

  // ------------------------------------------------------------------ Rootfall tree
  /** 34 to 62 blocks, a three-wide trunk standing on arches of root you can walk under, a flat layered crown with hanging vines. */
  static boolean rootfallTree(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = site(l, o);
    if (g == null) return false;
    var w = new W(l, o);
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    if (!firm(w, gx, gy, gz, -1, 1, -1, 1, 2)) return false;
    int H = 34 + r.nextInt(29);
    H = Math.min(H, l.getMaxY() - gy - 12);
    var log = wood(w.logId, Direction.Axis.Y);
    for (int y = 4; y <= H; y++)   // the trunk starts above the ground: the arches carry it
      for (int dx = -1; dx <= 1; dx++)
        for (int dz = -1; dz <= 1; dz++) {
          if (y > H * .8 && (dx != 0 || dz != 0)) continue;
          w.root(gx + dx, gy + y, gz + dz, log);
        }
    int arches = 6 + r.nextInt(3);
    double a0 = r.nextDouble() * Math.PI * 2;
    for (int k = 0; k < arches; k++) {
      double a = a0 + k * Math.PI * 2 / arches + (r.nextDouble() - .5) * .45;
      double dx = Math.cos(a), dz = Math.sin(a);
      double reach = 8 + r.nextInt(6);
      int ys = 9 + r.nextInt(5);
      for (double t = 0; t <= 1.001; t += .025) {
        double hh = ys * Math.pow(Math.cos(t * Math.PI / 2), .65);
        double d = 1.3 + reach * t;
        int x = gx + (int) Math.floor(dx * d + .5), z = gz + (int) Math.floor(dz * d + .5);
        int y = gy + (int) Math.round(hh) + (t > .93 ? -1 : 0);
        int thick = t < .55 ? 2 : 1;
        for (int u = 0; u < thick; u++)
          for (int v = 0; v < thick; v++) w.root(x + u, y + v - (thick - 1), z + v, log);
        if (t > .9) for (int yy = y; yy > y - 3; yy--) w.root(x, yy, z, log);
      }
      // under the arch the floor is mossy
      for (int s = 2; s < reach; s += 2) {
        int x = gx + (int) Math.floor(dx * (1.3 + s) + .5), z = gz + (int) Math.floor(dz * (1.3 + s) + .5);
        if (r.nextInt(2) == 0) Wonders.dress(l, new BlockPos(x, gy, z), Wonders.b(r.nextBoolean() ? "moon_fern" : "mist_moss"));
      }
    }
    int top = gy + H;
    for (int layer = 0; layer < 3; layer++) {
      int y = top - layer * 6;
      double rad = layer == 0 ? 6 : layer == 1 ? 9 : 7.5;
      for (int th = 0; th < 3; th++) w.disc(gx, y + th - (layer == 1 ? 1 : 0), gz, rad - Math.abs(th - 1) * 1.2, r, .3);
      if (layer > 0) for (int k = 0; k < 4; k++) {
        double a = r.nextDouble() * Math.PI * 2;
        for (int s = 2; s < rad - 1; s++) w.log(gx + (int) Math.round(Math.cos(a) * s), y - 1, gz + (int) Math.round(Math.sin(a) * s),
            wood(w.logId, Math.abs(Math.cos(a)) > Math.abs(Math.sin(a)) ? Direction.Axis.X : Direction.Axis.Z));
      }
    }
    for (int i = 0; i < 14; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      int rr = 3 + r.nextInt(7);
      int x = gx + (int) Math.round(Math.cos(a) * rr), z = gz + (int) Math.round(Math.sin(a) * rr);
      for (int y = top - 12; y <= top - 8; y++)
        if (l.getBlockState(new BlockPos(x, y, z)).is(BlockTags.LEAVES) && l.getBlockState(new BlockPos(x, y - 1, z)).isAir()) {
          w.vine(x, y - 1, z, 4 + r.nextInt(9));
          break;
        }
    }
    return true;
  }

  // ------------------------------------------------------------------ Thorn tree
  /** 9 to 17 blocks: a crooked trunk, bare thorn-spikes of wood on its sides, long arms with flat plates of leaves. */
  static boolean thornTree(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = site(l, o);
    if (g == null) return false;
    var w = new W(l, o);
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    int H = 9 + r.nextInt(9);
    var log = wood("thornwood_log", Direction.Axis.Y);
    int x = gx, z = gz;
    for (int y = -1; y <= H; y++) {
      w.root(x, gy + y, z, log);
      if (y > 2 && r.nextInt(3) == 0) {
        if (r.nextBoolean()) x += r.nextInt(3) - 1;
        else z += r.nextInt(3) - 1;
        w.root(x, gy + y, z, log);
      }
      if (y > 1 && r.nextInt(4) == 0) {
        var d = Direction.from2DDataValue(r.nextInt(4));
        w.log(x + d.getStepX(), gy + y, z + d.getStepZ(), wood("thornwood_log", d.getAxis()));
      }
    }
    int arms = 3 + r.nextInt(3);
    for (int k = 0; k < arms; k++) {
      double a = r.nextDouble() * Math.PI * 2;
      int by = gy + H / 2 + r.nextInt(Math.max(1, H / 2));
      int len = 4 + r.nextInt(5);
      double bx = x + .5, bz = z + .5;
      int cy = by;
      for (int s = 0; s < len; s++) {
        bx += Math.cos(a);
        bz += Math.sin(a);
        if (s % 3 == 2) cy--;
        w.log((int) Math.floor(bx), cy, (int) Math.floor(bz), wood("thornwood_log", Math.abs(Math.cos(a)) > Math.abs(Math.sin(a)) ? Direction.Axis.X : Direction.Axis.Z));
      }
      w.disc((int) Math.floor(bx), cy + 1, (int) Math.floor(bz), 3.2, r, .4);
      w.disc((int) Math.floor(bx), cy, (int) Math.floor(bz), 2.2, r, .3);
      if (r.nextInt(3) == 0) w.vine((int) Math.floor(bx), cy - 1, (int) Math.floor(bz), 2 + r.nextInt(4));
    }
    w.disc(x, gy + H + 1, z, 3.6, r, .35);
    w.disc(x, gy + H, z, 2.6, r, .3);
    return true;
  }

  // ------------------------------------------------------------------ Mist willow
  /** 16 to 27 blocks: a two-wide trunk, a broad crown from which curtains of leaves and moon vines fall to the ground. */
  static boolean mistWillow(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = site(l, o);
    if (g == null) return false;
    var w = new W(l, o);
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    int H = 16 + r.nextInt(12);
    var log = wood("ghostwood_log", Direction.Axis.Y);
    for (int y = -1; y <= H; y++)
      for (int dx = 0; dx <= 1; dx++)
        for (int dz = 0; dz <= 1; dz++) {
          if (y > H - 3 && (dx != 0 || dz != 0)) continue;
          w.root(gx + dx, gy + y, gz + dz, log);
        }
    for (int k = 0; k < 5; k++) {
      double a = r.nextDouble() * Math.PI * 2;
      for (int s = 0; s < 6; s++) w.log(gx + (int) Math.floor(.5 + Math.cos(a) * (1.5 + s)), gy + H - 4 + s / 3, gz + (int) Math.floor(.5 + Math.sin(a) * (1.5 + s)),
          wood("ghostwood_log", Math.abs(Math.cos(a)) > Math.abs(Math.sin(a)) ? Direction.Axis.X : Direction.Axis.Z));
    }
    for (int th = 0; th < 4; th++) w.disc(gx, gy + H - 1 + th, gz, th == 0 ? 7 : th == 3 ? 4.5 : 7.5 - th * .6, r, .3);
    // curtains from the rim of the crown
    for (int k = 0; k < 40; k++) {
      double a = r.nextDouble() * Math.PI * 2;
      int rr = 4 + r.nextInt(4);
      int x = gx + (int) Math.round(Math.cos(a) * rr), z = gz + (int) Math.round(Math.sin(a) * rr);
      int len = 3 + r.nextInt(Math.max(1, H - 6));
      for (int i = 1; i <= len; i++) {
        if (!l.getBlockState(new BlockPos(x, gy + H - 1 - i, z)).isAir()) break;
        if (i % 4 == 3 && r.nextInt(2) == 0) w.vine(x, gy + H - 1 - i, z, 2 + r.nextInt(3));
        else w.leaf(x, gy + H - 1 - i, z);
      }
    }
    return true;
  }

  // ------------------------------------------------------------------ fallen giant and root stump
  /** A trunk that fell long ago: 12 to 24 blocks of two-by-two log along the ground, mossy on top, with toadstools in its lee. */
  static boolean fallenGiant(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = site(l, o);
    if (g == null) return false;
    var w = new W(l, o);
    boolean xAxis = r.nextBoolean();
    int len = 12 + r.nextInt(13);
    int gx = g.getX() - (xAxis ? len / 2 : 0), gz = g.getZ() - (xAxis ? 0 : len / 2);
    int y = g.getY();
    var log = wood(w.logId, xAxis ? Direction.Axis.X : Direction.Axis.Z);
    for (int i = 0; i < len; i++) {
      int x = gx + (xAxis ? i : 0), z = gz + (xAxis ? 0 : i);
      int hh = Math.max(w.height(x, z), w.height(x + (xAxis ? 0 : 1), z + (xAxis ? 1 : 0)));
      if (hh == Integer.MIN_VALUE) continue;
      if (hh > y + 1) y = hh - 1;
      else if (hh < y - 1) y = Math.max(hh, y - 1);
      for (int u = 0; u <= 1; u++)
        for (int v = 0; v <= 1; v++) {
          int xx = x + (xAxis ? 0 : u), zz = z + (xAxis ? u : 0);
          if (i < 2 && r.nextInt(3) == 0) continue;   // a splintered end
          w.log(xx, y + v, zz, log);
          for (int d = 1; d <= 2; d++) w.log(xx, y - d, zz, log);
        }
      if (r.nextInt(3) != 0) Wonders.dress(l, new BlockPos(x, y + 2, z), Wonders.b("mist_moss"));
      if (i % 5 == 2) Wonders.dress(l, new BlockPos(x + (xAxis ? 0 : 2), y, z + (xAxis ? 2 : 0)), Wonders.b(r.nextBoolean() ? "glow_caps" : "moon_fern"));
    }
    return true;
  }

  /** A stump of a giant: two-by-two, three to six high, with root arches that dip back into the earth. */
  static boolean rootStump(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = site(l, o);
    if (g == null) return false;
    var w = new W(l, o);
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    int h = 3 + r.nextInt(4);
    var log = wood(w.logId, Direction.Axis.Y);
    for (int y = -1; y < h; y++)
      for (int dx = 0; dx <= 1; dx++)
        for (int dz = 0; dz <= 1; dz++) if (y < h - 1 || r.nextInt(3) != 0) w.root(gx + dx, gy + y, gz + dz, log);
    int arches = 4 + r.nextInt(3);
    double a0 = r.nextDouble() * Math.PI * 2;
    for (int k = 0; k < arches; k++) {
      double a = a0 + k * Math.PI * 2 / arches;
      double reach = 4 + r.nextInt(4);
      for (double t = 0; t <= 1.001; t += .06) {
        double hh = (h - 1) * Math.pow(Math.cos(t * Math.PI / 2), .6);
        int x = gx + (int) Math.floor(.5 + Math.cos(a) * (1.3 + reach * t)), z = gz + (int) Math.floor(.5 + Math.sin(a) * (1.3 + reach * t));
        int sy = w.height(x, z);
        if (sy == Integer.MIN_VALUE) continue;
        w.root(x, Math.max(gy + (int) Math.round(hh), sy - 1 + (t > .8 ? 0 : 1)), z, log);
      }
    }
    Wonders.dress(l, new BlockPos(gx, gy + h, gz), Wonders.b("glow_caps"));
    return true;
  }
}
