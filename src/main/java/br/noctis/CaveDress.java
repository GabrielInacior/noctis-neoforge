package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;

/**
 * The second pass of the Limiar's caves (docs/LIMIAR.md, "Caves, second pass"): what makes a cave read as a place and not as a hole with a few plants. Root and moss curtains, crystal
 * mounds, designed pools (the only standing water of the caves), groves of small glowing mushrooms, tapered spires and joined columns of the biome's own rock, and arches. Each is a
 * placed feature that starts on the floor (or just under the roof) of a cave, like {@link CaveWorks}, and writes at most one chunk beyond its own. Every material is a Noctis block.
 */
final class CaveDress {
  static void init() {
    Wonders.reg("root_curtain", CaveDress::curtain);
    Wonders.reg("crystal_mound", (l, o, r) -> mound(l, o, r, false));
    Wonders.reg("crystal_drip", (l, o, r) -> mound(l, o, r, true));
    Wonders.reg("cave_pool", CaveDress::pool);
    Wonders.reg("mushroom_grove", CaveDress::grove);
    Wonders.reg("spire_floor", (l, o, r) -> spire(l, o, r, false));
    Wonders.reg("spire_ceil", (l, o, r) -> spire(l, o, r, true));
    Wonders.reg("cave_arch", CaveDress::arch);
  }

  static String rock(String bio, RandomSource r) {
    return switch (bio) {
      case "silverroot_hollows" -> "rooted_loam";
      case "moonshaft_caverns" -> r.nextInt(5) == 0 ? "polished_gloamstone" : "moonlime";
      case "mirror_grotto" -> "polished_gloamstone";
      case "mist_halls" -> r.nextInt(4) == 0 ? "cobbled_gloamstone" : "gloamstone";
      case "bone_warrens" -> r.nextInt(3) == 0 ? "gloam_loam" : "cobbled_gloamstone";
      default -> "gloamstone";
    };
  }

  /** Air cells upward (or downward for a roof feature) from the origin, up to max. */
  static int room(CaveWorks.Win w, int x, int y, int z, int dir, int max) {
    int n = 0;
    while (n < max && w.air(x, y + dir * n, z)) n++;
    return n;
  }

  // ------------------------------------------------------------------ curtains
  /** A hanging sheet from the roof: five to eleven strands in a line, longest in the middle, some of them reaching the floor. Silver roots in the hollows, moss in the halls, moon vines in the warrens. */
  static boolean curtain(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new CaveWorks.Win(l, o);
    int x = o.getX(), y = o.getY(), z = o.getZ();
    if (!w.air(x, y, z) || !w.rock(x, y + 1, z)) return false;
    String bio = Wonders.biome(l, o);
    String strand = switch (bio) {
      case "bone_warrens" -> "moon_vine";
      case "mist_halls" -> "hang_moss";
      default -> "silver_root";
    };
    boolean xAxis = r.nextBoolean();
    int len = 5 + r.nextInt(7), hmax = 3 + r.nextInt(7);
    int placed = 0;
    for (int i = -len / 2; i <= len / 2; i++) {
      int px = x + (xAxis ? i : 0), pz = z + (xAxis ? 0 : i);
      int cy = Integer.MIN_VALUE;
      for (int dy = 2; dy >= -3; dy--) if (w.air(px, y + dy, pz) && w.rock(px, y + dy + 1, pz)) {
        cy = y + dy;
        break;
      }
      if (cy == Integer.MIN_VALUE) continue;
      double prof = Math.sin(Math.PI * (i + len / 2.0 + .5) / (len + 1));
      int n = Math.max(1, (int) Math.round(1 + prof * hmax + (r.nextDouble() - .5) * 2.2));
      if (r.nextInt(9) == 0) n += 6;
      for (int k = 0; k < n; k++) {
        if (!w.air(px, cy - k, pz)) break;
        boolean mossy = bio.equals("silverroot_hollows") && k >= 1 && k < n - 1 && r.nextInt(4) == 0;
        w.fill(px, cy - k, pz, Wonders.b(mossy ? "hang_moss" : strand));
      }
      placed++;
    }
    return placed > 1;
  }

  // ------------------------------------------------------------------ crystal mounds
  /** A mound of Block of Moon Crystal one to three high with clusters growing off every free face, and a few stray ones round its foot; from the floor or hung from the roof. */
  static boolean mound(WorldGenLevel l, BlockPos o, RandomSource r, boolean ceil) {
    var w = new CaveWorks.Win(l, o);
    int x = o.getX(), y = o.getY(), z = o.getZ();
    int dir = ceil ? -1 : 1;
    if (!w.air(x, y, z) || !w.rock(x, y - dir, z) || room(w, x, y, z, dir, 8) < 5) return false;
    double R = 1.5 + r.nextDouble() * 1.6;
    var block = Wonders.b("moon_crystal_block");
    int made = 0;
    java.util.List<int[]> cells = new java.util.ArrayList<>();
    for (int dx = -3; dx <= 3; dx++)
      for (int dz = -3; dz <= 3; dz++) {
        double d = Math.hypot(dx, dz) + (r.nextDouble() - .5) * .6;
        if (d > R || !w.air(x + dx, y, z + dz) || !w.rock(x + dx, y - dir, z + dz)) continue;
        int h = Math.max(1, (int) Math.round((R - d) / R * (1 + r.nextInt(3)) + (d < .9 ? 1 : 0)));
        for (int k = 0; k < h; k++) {
          if (!w.air(x + dx, y + dir * k, z + dz)) break;
          w.put(x + dx, y + dir * k, z + dz, block);
          cells.add(new int[] {x + dx, y + dir * k, z + dz});
          made++;
        }
      }
    if (made < 3) return false;
    Direction away = ceil ? Direction.DOWN : Direction.UP;
    Direction[] faces = {away, Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST};
    for (int[] c : cells)
      for (Direction f : faces) {
        if (r.nextInt(100) >= (f == away ? 75 : 45)) continue;
        int px = c[0] + f.getStepX(), py = c[1] + f.getStepY(), pz = c[2] + f.getStepZ();
        if (w.air(px, py, pz)) w.put(px, py, pz, Wonders.b("moon_crystal").setValue(BlockStateProperties.FACING, f));
      }
    for (int i = 0; i < 3 + r.nextInt(3); i++) {
      double a = r.nextDouble() * Math.PI * 2, rr = R + 1 + r.nextDouble() * 2.5;
      int px = x + (int) Math.round(Math.cos(a) * rr), pz = z + (int) Math.round(Math.sin(a) * rr);
      if (w.air(px, y, pz) && w.rock(px, y - dir, pz)) w.put(px, y, pz, Wonders.b("moon_crystal").setValue(BlockStateProperties.FACING, away));
    }
    return true;
  }

  // ------------------------------------------------------------------ pools
  /**
   * A designed pool: a basin one or two deep sunk in a level floor, a rim of the biome's sand or gravel, reeds, flowers and a lantern round it, and on a wide one an islet with a mirror monolith or
   * a spire of glass. Its surface lies one block under the floor, so the rim holds it. This is the only water in a cave (the aquifers are dry, tools/limiar_world.py).
   */
  static boolean pool(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new CaveWorks.Win(l, o);
    int x = o.getX(), y0 = o.getY(), z = o.getZ();
    if (!w.air(x, y0, z) || !w.rock(x, y0 - 1, z) || room(w, x, y0, z, 1, 6) < 5) return false;
    String bio = Wonders.biome(l, o);
    boolean wide = bio.equals("mirror_grotto");
    double rx = 2.4 + r.nextDouble() * (wide ? 3.6 : 2.4), rz = 2.4 + r.nextDouble() * (wide ? 3.6 : 2.4), rot = r.nextDouble() * Math.PI, ph = r.nextDouble() * 6.3;
    int R = (int) Math.ceil(Math.max(rx, rz)) + 2;
    boolean[][] in = new boolean[2 * R + 1][2 * R + 1];
    int cells = 0, kept = 0;
    for (int dx = -R; dx <= R; dx++)
      for (int dz = -R; dz <= R; dz++) {
        double u = dx * Math.cos(rot) + dz * Math.sin(rot), v = -dx * Math.sin(rot) + dz * Math.cos(rot);
        double e = Math.hypot(u / rx, v / rz), wob = 1 + .2 * Math.sin(3 * Math.atan2(dz, dx) + ph);
        if (e > wob) continue;
        cells++;
        int px = x + dx, pz = z + dz;
        boolean ok = w.in(px, y0, pz) && w.air(px, y0, pz) && w.air(px, y0 + 1, pz) && w.rock(px, y0 - 1, pz) && w.rock(px, y0 - 2, pz);
        if (ok) {
          in[dx + R][dz + R] = true;
          kept++;
        }
      }
    if (cells < 12 || kept < cells * 3 / 4) return false;
    var water = Blocks.WATER.defaultBlockState();
    String rimName = switch (bio) {
      case "mirror_grotto" -> "mirror_sand";
      case "silverroot_hollows" -> "deep_moss";
      case "moonshaft_caverns" -> "silver_turf";
      default -> "pale_gravel";
    };
    var rim = Wonders.b(rimName);
    var bed = Wonders.b(bio.equals("silverroot_hollows") ? "gloam_peat" : "mirror_sand");
    // the rim ring: every non-pool neighbour of a pool cell. A neighbour whose floor lies lower is raised to the rim so the water cannot leave.
    for (int dx = -R; dx <= R; dx++)
      for (int dz = -R; dz <= R; dz++) {
        if (in[dx + R][dz + R]) continue;
        boolean next = false;
        for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) {
          int qx = dx + a + R, qz = dz + b + R;
          if (qx >= 0 && qz >= 0 && qx < in.length && qz < in.length && in[qx][qz]) next = true;
        }
        if (!next) continue;
        int px = x + dx, pz = z + dz;
        if (w.air(px, y0, pz) && !w.rock(px, y0 - 1, pz)) {
          for (int dy = -1; dy >= -4 && !w.rock(px, y0 + dy, pz); dy--) w.put(px, y0 + dy, pz, rim);
        } else if (w.rock(px, y0 - 1, pz) && w.air(px, y0, pz)) {
          if (r.nextInt(5) > 0) w.put(px, y0 - 1, pz, rim);
        }
      }
    int islandX = Integer.MIN_VALUE, islandZ = 0;
    if (rx > 3.7 && rz > 3.7 && r.nextInt(2) == 0 && in[R][R]) {
      islandX = x;
      islandZ = z;
    }
    for (int dx = -R; dx <= R; dx++)
      for (int dz = -R; dz <= R; dz++) {
        if (!in[dx + R][dz + R]) continue;
        int px = x + dx, pz = z + dz;
        if (px == islandX && pz == islandZ) continue;
        boolean deep = w.rock(px, y0 - 3, pz) && Math.hypot(dx / rx, dz / rz) < .75;
        w.put(px, y0 - 1, pz, water);
        if (deep) {
          w.put(px, y0 - 2, pz, water);
          w.put(px, y0 - 3, pz, bed);
        } else w.put(px, y0 - 2, pz, bed);
      }
    // an islet: a stone with a monolith or a spire of mirror glass, three clusters at its foot on a grotto
    if (islandX != Integer.MIN_VALUE) {
      w.put(x, y0 - 1, z, Wonders.b("polished_gloamstone"));
      if (r.nextInt(3) > 0) w.put(x, y0, z, ForestWorks.prop("mirror_monolith", Direction.from2DDataValue(r.nextInt(4))));
      else for (int k = 0; k < 3; k++) w.put(x, y0 + k, z, Wonders.b("mirror_glass"));
    }
    // the shore: reeds, flowers, moss, a lantern or two for light
    int lit = 0;
    for (int dx = -R - 1; dx <= R + 1; dx++)
      for (int dz = -R - 1; dz <= R + 1; dz++) {
        int qx = dx + R, qz = dz + R;
        if (qx >= 0 && qz >= 0 && qx < in.length && qz < in.length && in[qx][qz]) continue;
        boolean near = false;
        for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) {
          int ax = dx + a + R, az = dz + b + R;
          if (ax >= 0 && az >= 0 && ax < in.length && az < in.length && in[ax][az]) near = true;
        }
        if (!near) continue;
        int px = x + dx, pz = z + dz;
        if (!w.air(px, y0, pz) || !w.rock(px, y0 - 1, pz)) continue;
        int k = r.nextInt(12);
        String p = k < 4 ? "wisp_reed" : k < 6 ? "silverbloom" : k < 8 ? "mist_moss" : k == 8 && lit < 3 ? "spirit_lantern" : k == 9 ? "moon_fern" : null;
        if (p == null) continue;
        if (p.equals("spirit_lantern")) lit++;
        w.fill(px, y0, pz, Wonders.b(p));
      }
    return true;
  }

  // ------------------------------------------------------------------ mushroom groves
  /** Five to nine small pale or dusk mushrooms (stalk one to three, cap a plus or a disc) in a patch of deep moss, with glow caps and ferns between. Each cap is a lamp. */
  static boolean grove(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new CaveWorks.Win(l, o);
    int x = o.getX(), y0 = o.getY(), z = o.getZ();
    if (!w.air(x, y0, z) || !w.rock(x, y0 - 1, z) || room(w, x, y0, z, 1, 9) < 6) return false;
    String bio = Wonders.biome(l, o);
    int n = 5 + r.nextInt(5), made = 0;
    var stalk = Wonders.b("fungus_stalk");
    for (int i = 0; i < n; i++) {
      double a = r.nextDouble() * Math.PI * 2, rr = r.nextDouble() * 6;
      int px = x + (int) Math.round(Math.cos(a) * rr), pz = z + (int) Math.round(Math.sin(a) * rr);
      int fy = Integer.MIN_VALUE;
      for (int dy = 2; dy >= -2; dy--) if (w.air(px, y0 + dy, pz) && w.rock(px, y0 + dy - 1, pz)) {
        fy = y0 + dy;
        break;
      }
      if (fy == Integer.MIN_VALUE) continue;
      int h = 1 + r.nextInt(3), cr = h >= 3 ? 2 : 1;
      var cap = Wonders.b(CaveWorks.capFor(bio, r));
      boolean free = true;
      for (int dx = -cr; dx <= cr && free; dx++) for (int dz = -cr; dz <= cr && free; dz++) if (!w.air(px + dx, fy + h, pz + dz)) free = false;
      for (int k = 0; k < h + 2 && free; k++) if (!w.air(px, fy + k, pz)) free = false;
      if (!free) continue;
      for (int k = 0; k < h; k++) w.put(px, fy + k, pz, stalk);
      for (int dx = -cr; dx <= cr; dx++)
        for (int dz = -cr; dz <= cr; dz++) {
          if (cr == 1 && Math.abs(dx) + Math.abs(dz) == 2) continue;
          if (cr == 2 && Math.abs(dx) == 2 && Math.abs(dz) == 2) continue;
          w.put(px + dx, fy + h, pz + dz, cap);
        }
      w.put(px, fy + h + 1, pz, cap);
      if (cr == 2) for (int dx = -1; dx <= 1; dx++) for (int dz = -1; dz <= 1; dz++) w.fill(px + dx, fy + h + 1, pz + dz, cap);
      made++;
    }
    if (made < 2) return false;
    var moss = Wonders.b("deep_moss");
    for (int dx = -6; dx <= 6; dx++)
      for (int dz = -6; dz <= 6; dz++) {
        double d = Math.hypot(dx, dz);
        if (d > 6.2 || r.nextInt(100) > 80 - d * 7 || !w.air(x + dx, y0, z + dz) || !w.rock(x + dx, y0 - 1, z + dz)) continue;
        if (bio.equals("silverroot_hollows") && r.nextInt(2) == 0) w.put(x + dx, y0 - 1, z + dz, moss);
        int k = r.nextInt(8);
        w.fill(x + dx, y0, z + dz, Wonders.b(k < 2 ? "glow_caps" : k < 4 ? "moon_fern" : k == 4 ? "spirit_lantern" : "mist_moss"));
      }
    return true;
  }

  // ------------------------------------------------------------------ spires
  /** A tapered spire of the biome's rock rising from the floor or hanging from the roof, two to twelve blocks, thick or thin; where roof and floor are close it is a column with a waist. */
  static boolean spire(WorldGenLevel l, BlockPos o, RandomSource r, boolean ceil) {
    var w = new CaveWorks.Win(l, o);
    int x = o.getX(), y = o.getY(), z = o.getZ();
    int dir = ceil ? -1 : 1;
    if (!w.air(x, y, z) || !w.rock(x, y - dir, z)) return false;
    int clear = room(w, x, y, z, dir, 26);
    if (clear < 4) return false;
    String bio = Wonders.biome(l, o);
    var mat = Wonders.b(rock(bio, r));
    var tip = Wonders.b(bio.equals("mirror_grotto") ? "mirror_glass" : bio.equals("moonshaft_caverns") ? "polished_gloamstone" : rock(bio, r));
    boolean big = r.nextInt(4) == 0, column = clear <= 16 && r.nextInt(3) == 0 && w.rock(x, y + dir * clear, z);
    int h = column ? clear : Math.min(clear - 1, 3 + r.nextInt(big ? 11 : 6));
    double base = big ? 2.0 + r.nextDouble() : .9 + r.nextDouble() * .9;
    if (column) base = 1.1 + r.nextDouble() * .9;
    for (int k = 0; k < h; k++) {
      double t = (double) k / h;
      double rad = column ? base * (.65 + .45 * Math.abs(2 * t - 1)) : base * Math.pow(1 - t, .9) + .3;
      int ri = (int) Math.ceil(rad);
      for (int dx = -ri; dx <= ri; dx++)
        for (int dz = -ri; dz <= ri; dz++) {
          if (Math.hypot(dx, dz) > rad + .1) continue;
          if (k == 0) for (int dy = 1; dy <= 3 && !w.rock(x + dx, y - dir * dy, z + dz); dy++) w.bite(x + dx, y - dir * dy, z + dz, mat);   // the foot reaches the rock
          boolean last = !column && k >= h - 1;
          if (column && k >= h - 1) w.bite(x + dx, y + dir * k, z + dz, mat);
          else w.fill(x + dx, y + dir * k, z + dz, last ? tip : mat);
        }
    }
    return true;
  }

  // ------------------------------------------------------------------ arches
  /**
   * An arch over the floor: a root of the forest above in the hollows (elderwood, with silver roots hanging under it), a bridge of limestone in the moonshaft caverns, a lintel of
   * dressed stone in the halls with a lamp on the crown. Eight to fourteen blocks of span, four to six high, two wide, its feet in the floor.
   */
  static boolean arch(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new CaveWorks.Win(l, o);
    int x = o.getX(), y0 = o.getY(), z = o.getZ();
    if (!w.air(x, y0, z) || !w.rock(x, y0 - 1, z)) return false;
    String bio = Wonders.biome(l, o);
    boolean xAxis = r.nextBoolean();
    int span = 8 + r.nextInt(7), half = span / 2, H = 4 + r.nextInt(3);
    if (room(w, x, y0, z, 1, H + 3) < H + 3) return false;
    var axisY = xAxis ? Direction.Axis.X : Direction.Axis.Z;
    BlockState mat = switch (bio) {
      case "silverroot_hollows" -> Wonders.axis("elderwood_log", axisY);
      case "moonshaft_caverns" -> Wonders.b("moonlime");
      case "mist_halls" -> Wonders.b("gloamstone_bricks");
      case "mirror_grotto" -> Wonders.b("polished_gloamstone");
      default -> null;
    };
    if (mat == null) return false;
    java.util.List<int[]> cells = new java.util.ArrayList<>();
    int bad = 0, prev = 0;
    for (int u = -half; u <= half; u++) {
      double t = (u + half) / (double) span;
      int yc = (int) Math.round(H * Math.pow(Math.sin(Math.PI * t), .75));
      int px = x + (xAxis ? u : 0), pz = z + (xAxis ? 0 : u);
      int fy = Integer.MIN_VALUE;
      for (int dy = 3; dy >= -3; dy--) if (w.air(px, y0 + dy, pz) && w.rock(px, y0 + dy - 1, pz)) {
        fy = y0 + dy;
        break;
      }
      boolean foot = u <= -half + 1 || u >= half - 1;
      if (foot && fy == Integer.MIN_VALUE) return false;
      for (int wd = 0; wd < 2; wd++)
        for (int k = Math.min(prev, yc); k <= Math.max(prev, yc) + 1; k++) {
          int cx = px + (xAxis ? 0 : wd), cz = pz + (xAxis ? wd : 0), cy = y0 + k;
          if (u == -half) continue;
          if (!w.in(cx, cy, cz)) return false;
          if (!w.air(cx, cy, cz) && !(foot && k <= 1)) bad++;
          cells.add(new int[] {cx, cy, cz});
        }
      prev = yc;
    }
    if (bad > 2) return false;
    for (int[] c : cells) w.put(c[0], c[1], c[2], mat);
    // dress: roots or lamps under and on the crown
    int mid = cells.size() / 2;
    int[] crown = cells.get(mid);
    for (int[] c : cells) {
      if (!w.air(c[0], c[1] - 1, c[2]) || c[1] - y0 < 3) continue;
      if (bio.equals("silverroot_hollows") && r.nextInt(3) == 0) for (int k = 1, n = 1 + r.nextInt(4); k <= n && w.air(c[0], c[1] - k, c[2]); k++) w.fill(c[0], c[1] - k, c[2], Wonders.b("silver_root"));
      else if (bio.equals("moonshaft_caverns") && r.nextInt(6) == 0) w.fill(c[0], c[1] - 1, c[2], Wonders.b("moon_crystal").setValue(BlockStateProperties.FACING, Direction.DOWN));
    }
    for (int[] c : cells) if (c[1] >= crown[1] - 1 && w.air(c[0], c[1] + 1, c[2]) && r.nextInt(3) == 0) w.fill(c[0], c[1] + 1, c[2], Wonders.b(r.nextInt(3) == 0 ? "silverbloom" : "mist_moss"));
    if (bio.equals("mist_halls") || bio.equals("mirror_grotto")) w.fill(crown[0], crown[1] + 1, crown[2], Wonders.b("spirit_lamp"));
    return true;
  }
}
