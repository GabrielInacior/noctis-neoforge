package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * What the Limiar's caves hold that no vanilla placement can make (docs/LIMIAR.md, "Caves"): giant cave mushrooms, root pillars from floor to ceiling,
 * moon shafts that open a cave to the sky, standing-stone rings, and the nests of the wolf warrens. Each is a placed feature ({@link Wonders#reg}) that
 * starts on the floor of a cave (the placement of tools/limiar_caves.py scans down for it) and writes at most one chunk beyond its own. Every material is a
 * Noctis block; water is the only vanilla state and a shaft refuses to open under any.
 */
final class CaveWorks {
  static void init() {
    Wonders.reg("cave_mushroom", CaveWorks::mushroom);
    Wonders.reg("root_pillar", CaveWorks::rootPillar);
    Wonders.reg("moon_shaft", CaveWorks::moonShaft);
    Wonders.reg("standing_ring", CaveWorks::standingRing);
    Wonders.reg("warren_nest", CaveWorks::warrenNest);
    // set pieces: a template stamped on a real cave floor (tools/limiar_cave_pieces.py). name, radius of the footprint, height cleared above the floor, block that fills a dip under it
    Wonders.reg("piece_wolf_warren", (l, o, r) -> piece(l, o, r, "wolf_warren", 7, 5, "gloam_peat"));
    Wonders.reg("piece_spirit_spring", (l, o, r) -> piece(l, o, r, "spirit_spring", 7, 6, "mirror_sand"));
    Wonders.reg("piece_stone_hollow", (l, o, r) -> piece(l, o, r, "stone_hollow", 7, 7, "gloamstone"));
    Wonders.reg("piece_hunter_camp", (l, o, r) -> piece(l, o, r, "hunter_camp", 6, 5, "gloam_loam"));
    Wonders.reg("piece_moon_shrine", (l, o, r) -> piece(l, o, r, "moon_shrine", 8, 8, "mirror_sand"));
    Wonders.reg("piece_hunter_mine", (l, o, r) -> piece(l, o, r, "hunter_mine", 8, 6, "gloam_loam"));
    Wonders.reg("piece_spirit_hollow", (l, o, r) -> piece(l, o, r, "spirit_hollow", 8, 10, "rooted_loam"));
    CaveDress.init();
  }

  // ------------------------------------------------------------------ set pieces
  /**
   * Stamps the template {@code noctis:cave/<name>} (odd square footprint, its floor layer at y 1 so the cell under the origin is its y 1 and every prop stands on full blocks) on a cave floor.
   * The site must be a dry floor of rock that stays within three blocks up or two blocks down over the footprint disc, with the ceiling at least {@code height + 1} above; the volume above the
   * floor is then cleared, a dip under the floor layer is filled with {@code fill}, and the template is placed with its air ignored (so the cave wall survives round the props) and a random
   * quarter turn. Lecterns, chests and spawners come with their block entities. Not placed in a chunk another piece touched (the placed feature's own rarity keeps them apart).
   */
  static boolean piece(WorldGenLevel l, BlockPos o, RandomSource r, String name, int radius, int height, String fill) {
    var w = new Win(l, o);
    int x = o.getX(), y0 = o.getY(), z = o.getZ();
    if (!w.air(x, y0, z) || !w.rock(x, y0 - 1, z)) return false;
    var tm = l.getLevel().getServer().getStructureManager();
    var opt = tm.get(net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", "cave/" + name));
    if (opt.isEmpty()) return false;
    var tpl = opt.get();
    int sx = tpl.getSize().getX(), sz = tpl.getSize().getZ();
    int cells = 0, bad = 0;
    int[] floor = new int[(2 * radius + 1) * (2 * radius + 1)];
    for (int dx = -radius; dx <= radius; dx++)
      for (int dz = -radius; dz <= radius; dz++) {
        if (Math.hypot(dx, dz) > radius + .5) continue;
        cells++;
        int fy = Integer.MIN_VALUE;
        for (int y = y0 + 3; y >= y0 - 3; y--) if (w.rock(x + dx, y - 1, z + dz) && !w.rock(x + dx, y, z + dz)) {
          fy = y;
          break;
        }
        if (fy == Integer.MIN_VALUE || !w.at(x + dx, fy, z + dz).getFluidState().isEmpty() || !w.at(x + dx, fy + height, z + dz).getFluidState().isEmpty()) bad++;
        else if (w.up(x + dx, fy, z + dz, height + 2) < Math.min(height + 1, 3)) bad++;
        if (!w.in(x + dx, y0, z + dz)) return false;
      }
    if (bad > cells / 4) return false;
    // liquids anywhere in the volume refuse the site
    for (int dx = -radius; dx <= radius; dx += 2)
      for (int dz = -radius; dz <= radius; dz += 2)
        for (int dy = -1; dy <= height; dy += 2) if (!w.at(x + dx, y0 + dy, z + dz).getFluidState().isEmpty()) return false;
    var fillState = Wonders.b(fill);
    for (int dx = -radius; dx <= radius; dx++)
      for (int dz = -radius; dz <= radius; dz++) {
        if (Math.hypot(dx, dz) > radius + .5) continue;
        for (int dy = 0; dy < height; dy++) if (w.rock(x + dx, y0 + dy, z + dz)) w.put(x + dx, y0 + dy, z + dz, Blocks.AIR.defaultBlockState());
        for (int dy = -1; dy >= -6 && !w.rock(x + dx, y0 + dy, z + dz); dy--) w.put(x + dx, y0 + dy, z + dz, fillState);
      }
    var rot = net.minecraft.world.level.block.Rotation.values()[r.nextInt(4)];
    var pivot = new BlockPos(sx / 2, 0, sz / 2);
    var set = new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setRotation(rot).setRotationPivot(pivot).setRandom(r).setIgnoreEntities(false)
        .addProcessor(net.minecraft.world.level.levelgen.structure.templatesystem.BlockIgnoreProcessor.STRUCTURE_AND_AIR);
    var corner = new BlockPos(x - sx / 2, y0 - 2, z - sz / 2);                                              // the template's y 1 is the floor layer, so y 0 is the second layer under
    return tpl.placeInWorld(l, corner, corner, set, r, 2);
  }

  /** The window a decoration may write in: its own chunk and one on each side. */
  static final class Win {
    final WorldGenLevel l;
    final int minX, maxX, minZ, maxZ;
    final BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();

    Win(WorldGenLevel l, BlockPos o) {
      this.l = l;
      minX = (o.getX() & ~15) - 15;
      maxX = (o.getX() & ~15) + 30;
      minZ = (o.getZ() & ~15) - 15;
      maxZ = (o.getZ() & ~15) + 30;
    }

    boolean in(int x, int y, int z) {
      return x >= minX && x <= maxX && z >= minZ && z <= maxZ && y > l.getMinY() + 1 && y < l.getMaxY() - 2;
    }

    BlockState at(int x, int y, int z) {
      return in(x, y, z) ? l.getBlockState(m.set(x, y, z)) : Blocks.BEDROCK.defaultBlockState();
    }

    boolean air(int x, int y, int z) {
      return at(x, y, z).isAir();
    }

    /** Rock a cave floor or ceiling is made of: solid, dry, not a plant or a carpet. */
    boolean rock(int x, int y, int z) {
      var s = at(x, y, z);
      return s.isSolid() && !s.canBeReplaced() && s.getFluidState().isEmpty() && !s.is(Blocks.BEDROCK);
    }

    void put(int x, int y, int z, BlockState s) {
      if (in(x, y, z)) l.setBlock(m.set(x, y, z), s, 2);
    }

    /** Only into air. */
    void fill(int x, int y, int z, BlockState s) {
      if (in(x, y, z) && l.getBlockState(m.set(x, y, z)).isAir()) l.setBlock(m, s, 2);
    }

    /** Into air or into rock (the foot and the crown of a pillar bite into the stone), never into fluid or bedrock. */
    void bite(int x, int y, int z, BlockState s) {
      if (!in(x, y, z)) return;
      var cur = l.getBlockState(m.set(x, y, z));
      if (cur.isAir() || cur.canBeReplaced() || (cur.isSolid() && cur.getFluidState().isEmpty() && !cur.is(Blocks.BEDROCK))) l.setBlock(m, s, 2);
    }

    int up(int x, int y, int z, int max) {
      int n = 0;
      while (n < max && air(x, y + n, z)) n++;
      return n;
    }
  }

  static String capFor(String bio, RandomSource r) {
    return switch (bio) {
      case "silverroot_hollows" -> r.nextInt(3) == 0 ? "cap_dusk" : "cap_pale";
      case "mist_halls" -> r.nextInt(5) == 0 ? "cap_dusk" : "cap_pale";
      default -> "cap_pale";
    };
  }

  // ------------------------------------------------------------------ cave mushrooms
  /** A stalk of pale fungus under a domed cap that glows: three to nine blocks of stalk, a cap two to four blocks wide on each side. It stops short of the ceiling. */
  static boolean mushroom(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new Win(l, o);
    int x = o.getX(), y = o.getY(), z = o.getZ();
    if (!w.air(x, y, z) || !w.rock(x, y - 1, z)) return false;
    int clear = w.up(x, y, z, 24);
    if (clear < 7) return false;
    int cr = 2 + r.nextInt(3);
    int capH = cr >= 3 ? 3 : 2;
    int h = Math.min(3 + r.nextInt(7), clear - capH - 2);
    if (h < 2) return false;
    // the cap must have room: every cell of its footprint at the cap layer is air, else it shrinks
    for (int tries = 0; tries < 3; tries++) {
      boolean free = true;
      for (int dx = -cr; dx <= cr && free; dx++)
        for (int dz = -cr; dz <= cr && free; dz++)
          if (Math.hypot(dx, dz) <= cr + .5 && !w.air(x + dx, y + h, z + dz)) free = false;
      if (free) break;
      if (--cr < 2) return false;
    }
    var stalk = Wonders.b("fungus_stalk");
    var cap = Wonders.b(capFor(Wonders.biome(l, o), r));
    for (int i = 0; i < h; i++) w.put(x, y + i, z, stalk);
    for (int dy = 0; dy <= capH; dy++)
      for (int dx = -cr - 1; dx <= cr + 1; dx++)
        for (int dz = -cr - 1; dz <= cr + 1; dz++) {
          double d = Math.hypot(dx, dz);
          double e = Math.pow(d / (cr + .4), 2) + Math.pow((double) dy / (capH + .4), 2);
          if (e > 1) continue;
          double inner = Math.pow(d / Math.max(.8, cr - 1.1), 2) + Math.pow((double) dy / Math.max(.6, capH - 1.1), 2);
          if (dy > 0 && inner < 1 && !(dx == 0 && dz == 0)) continue;   // a shell: hollow under the dome
          w.fill(x + dx, y + h + dy, z + dz, cap);
        }
    // lichen hangs from the rim and glow caps crowd the foot
    for (int i = 0; i < 4 + cr; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      int rx = x + (int) Math.round(Math.cos(a) * (cr - .4)), rz = z + (int) Math.round(Math.sin(a) * (cr - .4));
      for (int k = 0, len = 1 + r.nextInt(3); k < len; k++) w.fill(rx, y + h - 1 - k, rz, Wonders.b(r.nextBoolean() ? "hang_moss" : "silver_root"));
    }
    for (int i = 0; i < 5; i++) {
      int gx = x + r.nextInt(5) - 2, gz = z + r.nextInt(5) - 2;
      if (w.air(gx, y, gz) && w.rock(gx, y - 1, gz)) w.fill(gx, y, gz, Wonders.b(r.nextInt(3) == 0 ? "spirit_lantern" : "glow_caps"));
    }
    return true;
  }

  // ------------------------------------------------------------------ root pillars
  /** The root of a giant of the forest above, come down through the rock: a pillar of elderwood that flares into the floor and into the ceiling, with buttress roots along the floor, silver roots hanging
   *  from the crown and moss at the foot. Five to twenty-eight blocks tall. */
  static boolean rootPillar(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new Win(l, o);
    int x = o.getX(), y0 = o.getY(), z = o.getZ();
    if (!w.air(x, y0, z) || !w.rock(x, y0 - 1, z)) return false;
    int up = w.up(x, y0, z, 30);
    if (up < 6 || up > 28 || !w.rock(x, y0 + up, z)) return false;
    int yc = y0 + up;
    var log = Wonders.axis("elderwood_log", Direction.Axis.Y);
    double base = 1.2 + r.nextDouble() * .7;
    for (int y = y0 - 1; y <= yc + 1; y++) {
      double t = Math.max(0, Math.min(1, (double) (y - y0) / up));
      double rad = base + 2.0 * Math.pow(1 - t, 3) + 1.7 * Math.pow(t, 4) + (r.nextDouble() - .5) * .3;
      int ri = (int) Math.ceil(rad);
      for (int dx = -ri; dx <= ri; dx++)
        for (int dz = -ri; dz <= ri; dz++) {
          if (Math.hypot(dx, dz) > rad) continue;
          if (y < y0 || y >= yc) w.bite(x + dx, y, z + dz, log);   // the foot and the crown bite into the rock
          else w.fill(x + dx, y, z + dz, log);
        }
    }
    // buttress roots along the floor, sinking back into it
    int arms = 3 + r.nextInt(3);
    double a0 = r.nextDouble() * Math.PI * 2;
    for (int k = 0; k < arms; k++) {
      double a = a0 + k * Math.PI * 2 / arms + (r.nextDouble() - .5) * .5;
      double dx = Math.cos(a), dz = Math.sin(a);
      var axis = Math.abs(dx) > Math.abs(dz) ? Direction.Axis.X : Direction.Axis.Z;
      for (int s = 3, len = 5 + r.nextInt(4); s <= len; s++) {
        int px = x + (int) Math.round(dx * s), pz = z + (int) Math.round(dz * s);
        // the arm follows the floor: it lies on the first rock below, one cell deep
        int fy = y0;
        while (fy > y0 - 3 && w.air(px, fy - 1, pz)) fy--;
        if (!w.rock(px, fy - 1, pz) || !w.air(px, fy, pz)) continue;
        if (s < len - 1) w.fill(px, fy, pz, Wonders.axis("elderwood_log", axis));
        else w.bite(px, fy - 1, pz, Wonders.axis("elderwood_log", axis));
      }
    }
    // silver roots hang from the crown, moss and caps crowd the foot
    for (int i = 0; i < 9; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      int rr = 2 + r.nextInt(3);
      int px = x + (int) Math.round(Math.cos(a) * rr), pz = z + (int) Math.round(Math.sin(a) * rr);
      for (int y = yc - 1; y > yc - 3; y--) if (w.air(px, y, pz) && w.rock(px, y + 1, pz)) {
        for (int k = 0, len = 2 + r.nextInt(5); k < len; k++) w.fill(px, y - k, pz, Wonders.b("silver_root"));
        break;
      }
    }
    for (int i = 0; i < 12; i++) {
      int px = x + r.nextInt(9) - 4, pz = z + r.nextInt(9) - 4;
      if (w.air(px, y0, pz) && w.rock(px, y0 - 1, pz)) w.fill(px, y0, pz, Wonders.b(new String[] {"mist_moss", "mist_moss", "glow_caps", "moon_fern"}[r.nextInt(4)]));
    }
    return true;
  }

  // ------------------------------------------------------------------ moon shafts
  /** A well of rock opened from the ceiling of a cave up to the open sky: a bore three to six blocks across that widens into a funnel at the top, so moonlight falls into the cave as a disc on the
   *  floor. Under the beam the floor turns to silver turf, with moss, ferns and flowers. The forest that grew over the mouth is cut back. Each cave dresses its mouth in its own way (a ring of
   *  dressed stones and a lamp, elderwood roots hung with silver roots, glass shards, cairns of the warren). It never opens under water. Placed at the top-layer step, after the trees. */
  static boolean moonShaft(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new Win(l, o);
    int x = o.getX(), y0 = o.getY(), z = o.getZ();
    if (!w.air(x, y0, z) || !w.rock(x, y0 - 1, z)) return false;
    int up = w.up(x, y0, z, 24);
    if (up < 3) return false;
    int yc = y0 + up;                                                       // the first solid cell above
    int top = l.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x, z);
    int len = top - yc;
    if (len < 5 || len > 120) return false;
    String bio = Wonders.biome(l, o);
    for (int[] d : new int[][] {{0, 0}, {2, 0}, {-2, 0}, {0, 2}, {0, -2}}) {                            // water on top: no
      var t = w.at(x + d[0], top - 1, z + d[1]);
      if (!t.getFluidState().isEmpty() || !w.at(x + d[0], top, z + d[1]).getFluidState().isEmpty()) return false;
    }
    for (int[] d : new int[][] {{6, 0}, {-6, 0}, {0, 6}, {0, -6}})
      if (!w.in(x + d[0], 70, z + d[1]) || !w.at(x + d[0], l.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x + d[0], z + d[1]), z + d[1]).getFluidState().isEmpty()) return false;
    double base = 2.0 + r.nextDouble() * 1.3, phase = r.nextDouble() * 6.3;
    double[] radius = new double[len + 2];
    for (int i = 0; i < radius.length; i++) {
      int fromTop = len + 1 - i;
      radius[i] = base + .55 * Math.sin(i * .45 + phase) + (fromTop < 6 ? (6 - fromTop) * .55 : 0) + (i < 3 ? (3 - i) * .4 : 0);
    }
    // the bore may not touch a fluid, bedrock or the edge of the window
    for (int i = 0; i < radius.length; i++) {
      int ri = (int) Math.ceil(radius[i]) + 1;
      for (int dx = -ri; dx <= ri; dx++)
        for (int dz = -ri; dz <= ri; dz++) {
          if (Math.hypot(dx, dz) > radius[i] + 1) continue;
          int px = x + dx, pz = z + dz;
          if (!w.in(px, yc + i, pz)) return false;
          var s = w.at(px, yc + i, pz);
          if (!s.getFluidState().isEmpty() || s.is(Blocks.BEDROCK)) return false;
        }
    }
    for (int i = 0; i < radius.length; i++) {
      int ri = (int) Math.ceil(radius[i]);
      for (int dx = -ri; dx <= ri; dx++)
        for (int dz = -ri; dz <= ri; dz++) {
          if (Math.hypot(dx, dz) > radius[i]) continue;
          if (i == 0 && Math.hypot(dx, dz) > radius[i] - .3) continue;
          w.put(x + dx, yc + i, z + dz, Blocks.AIR.defaultBlockState());
        }
    }
    int topR = (int) Math.ceil(radius[len + 1]) + 2;
    // the forest that grew over the mouth: leaves and trunks inside the funnel and a ring round it are cut away
    for (int dx = -topR - 3; dx <= topR + 3; dx++)
      for (int dz = -topR - 3; dz <= topR + 3; dz++) {
        double d = Math.hypot(dx, dz);
        if (d > topR + 3) continue;
        int px = x + dx, pz = z + dz;
        for (int y = top; y <= top + 40; y++) {
          if (!w.in(px, y, pz)) break;
          var s = w.at(px, y, pz);
          if (s.is(BlockTags.LEAVES) || (d <= topR && s.is(BlockTags.LOGS))) w.put(px, y, pz, Blocks.AIR.defaultBlockState());
        }
      }
    // the lit patch under the beam: a disc wide as the bore, edged with moss
    var turf = Wonders.b(bio.equals("silverroot_hollows") ? "deep_moss" : "silver_turf");
    int disc = (int) Math.ceil(base + 2.2);
    for (int dx = -disc; dx <= disc; dx++)
      for (int dz = -disc; dz <= disc; dz++) {
        double d = Math.hypot(dx, dz);
        if (d > base + 1.6 + (((dx * 7 + dz * 13) & 3) == 0 ? .8 : 0) || !w.air(x + dx, y0, z + dz) || !w.rock(x + dx, y0 - 1, z + dz)) continue;
        w.put(x + dx, y0 - 1, z + dz, d < base + .6 || r.nextInt(3) > 0 ? turf : Wonders.b("deep_moss"));
        if (r.nextInt(3) > 0) w.fill(x + dx, y0, z + dz, Wonders.b(new String[] {"mist_moss", "silverbloom", "moon_fern", "silverbloom", "mist_moss", "silverbloom"}[r.nextInt(6)]));
      }
    // the mouth, dressed by the cave it opens into
    for (int i = 0; i < 7; i++) {
      double a = phase + i * Math.PI * 2 / 7 + (r.nextDouble() - .5) * .4;
      int px = x + (int) Math.round(Math.cos(a) * topR), pz = z + (int) Math.round(Math.sin(a) * topR);
      int gy = l.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, px, pz);
      if (!w.in(px, gy, pz) || !w.air(px, gy, pz) || !w.rock(px, gy - 1, pz) || w.at(px, gy - 1, pz).is(BlockTags.LEAVES)) continue;
      int h = 1 + r.nextInt(2);
      switch (bio) {
        case "silverroot_hollows" -> {                                      // root stubs of the forest standing at the rim, a lamp-flower between
          for (int k = 0; k < h + 1; k++) w.fill(px, gy + k, pz, Wonders.axis("elderwood_log", Direction.Axis.Y));
          if (i % 2 == 0) w.fill(px, gy + h + 1, pz, Wonders.b("moon_fern"));
        }
        case "mirror_grotto" -> {                                           // shards of mirror glass
          for (int k = 0; k < h + 1; k++) w.fill(px, gy + k, pz, Wonders.b("mirror_glass"));
        }
        case "bone_warrens" -> {                                            // a cairn and a bone
          w.fill(px, gy, pz, Wonders.b("cobbled_gloamstone"));
          if (r.nextBoolean()) w.fill(px, gy + 1, pz, ForestWorks.prop("bone_pile", Direction.from2DDataValue(r.nextInt(4))));
        }
        default -> {                                                        // dressed stones; the first one carries a lamp
          for (int k = 0; k < h; k++) w.fill(px, gy + k, pz, Wonders.b(k == h - 1 ? "polished_gloamstone" : "cobbled_gloamstone"));
          if (i == 0 || (bio.equals("mist_halls") && i == 3)) w.fill(px, gy + h, pz, Wonders.b("spirit_lamp"));
        }
      }
    }
    // roots, lichen and moss on the walls of the bore, going down into the cave
    for (int i = 0; i < 12; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      int px = x + (int) Math.round(Math.cos(a) * (base + 1.4)), pz = z + (int) Math.round(Math.sin(a) * (base + 1.4));
      for (int y = yc; y < yc + 4; y++) if (w.air(px, y, pz) && w.rock(px, y + 1, pz)) {
        String hang = bio.equals("bone_warrens") ? "moon_vine" : bio.equals("mist_halls") ? "hang_moss" : (r.nextBoolean() ? "silver_root" : "hang_moss");
        for (int k = 0, n = 1 + r.nextInt(bio.equals("silverroot_hollows") ? 7 : 4); k < n; k++) w.fill(px, y - k, pz, Wonders.b(hang));
        break;
      }
    }
    return true;
  }

  // ------------------------------------------------------------------ standing rings
  /** An old circle of menhirs, the stones of the Pale Heath brought under the hill: seven to ten uprights of cobbled gloamstone with polished tops, a few lintels, and in the middle a mirror monolith on a
   *  polished plinth in a disc of pale gravel, with lanterns at the feet of two stones. Needs level floor and a ceiling at least eight blocks over. */
  static boolean standingRing(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new Win(l, o);
    int x = o.getX(), y0 = o.getY(), z = o.getZ();
    if (!w.air(x, y0, z) || !w.rock(x, y0 - 1, z)) return false;
    int R = 5 + r.nextInt(2);
    int n = 7 + r.nextInt(4);
    int[] fy = new int[n], hs = new int[n], sx = new int[n], sz = new int[n];
    double a0 = r.nextDouble() * Math.PI * 2;
    int placed = 0;
    for (int i = 0; i < n; i++) {
      double a = a0 + i * Math.PI * 2 / n;
      sx[i] = x + (int) Math.round(Math.cos(a) * R);
      sz[i] = z + (int) Math.round(Math.sin(a) * R);
      int f = Integer.MIN_VALUE;
      for (int y = y0 + 2; y >= y0 - 2; y--) if (w.air(sx[i], y, sz[i]) && w.rock(sx[i], y - 1, sz[i])) {
        f = y;
        break;
      }
      fy[i] = f;
      if (f != Integer.MIN_VALUE) placed++;
    }
    if (placed < n - 3) return false;                                     // the floor is too broken for a ring
    int clear = 99;
    for (int dx = -R; dx <= R; dx += 2)
      for (int dz = -R; dz <= R; dz += 2) if (Math.hypot(dx, dz) <= R + 1) clear = Math.min(clear, w.up(x + dx, y0, z + dz, 12));
    if (clear < 8) return false;
    var rough = Wonders.b("cobbled_gloamstone");
    var top = Wonders.b("polished_gloamstone");
    for (int i = 0; i < n; i++) {
      if (fy[i] == Integer.MIN_VALUE || r.nextInt(7) == 0) {
        fy[i] = Integer.MIN_VALUE;
        continue;
      }
      hs[i] = 3 + r.nextInt(3) + (r.nextInt(4) == 0 ? 1 : 0);
      for (int k = 0; k < hs[i]; k++) w.put(sx[i], fy[i] + k, sz[i], k == hs[i] - 1 ? top : rough);
    }
    for (int i = 0; i < n; i++) {
      int j = (i + 1) % n;
      if (fy[i] == Integer.MIN_VALUE || fy[j] == Integer.MIN_VALUE || r.nextInt(3) != 0) continue;
      int ty = Math.max(fy[i] + hs[i], fy[j] + hs[j]);                      // the lintel rests on the taller stone's top
      if (Math.abs((fy[i] + hs[i]) - (fy[j] + hs[j])) > 1) continue;
      int steps = Math.max(Math.abs(sx[j] - sx[i]), Math.abs(sz[j] - sz[i]));
      for (int s = 0; s <= steps; s++) {
        int px = sx[i] + Math.round((float) (sx[j] - sx[i]) * s / steps), pz = sz[i] + Math.round((float) (sz[j] - sz[i]) * s / steps);
        w.fill(px, ty, pz, Wonders.b("gloamstone_bricks"));
      }
    }
    // the middle: a plinth, the monolith, a disc of pale gravel and moss
    for (int dx = -3; dx <= 3; dx++)
      for (int dz = -3; dz <= 3; dz++) {
        double d = Math.hypot(dx, dz);
        if (d > 3.4 || !w.air(x + dx, y0, z + dz) || !w.rock(x + dx, y0 - 1, z + dz)) continue;
        w.put(x + dx, y0 - 1, z + dz, d < 1.5 ? Wonders.b("polished_gloamstone") : Wonders.b("pale_gravel"));
        if (d >= 1.5 && r.nextInt(3) == 0) w.fill(x + dx, y0, z + dz, Wonders.b(r.nextInt(3) == 0 ? "silverbloom" : "mist_moss"));
      }
    w.put(x, y0, z, ForestWorks.prop("mirror_monolith", Direction.from2DDataValue(r.nextInt(4))));
    for (int i = 0, lit = 0; i < n && lit < 2; i++) {
      if (fy[i] == Integer.MIN_VALUE) continue;
      int px = sx[i] + (int) Math.signum((double) (x - sx[i])), pz = sz[i] + (int) Math.signum((double) (z - sz[i]));
      if (w.air(px, fy[i], pz) && w.rock(px, fy[i] - 1, pz)) {
        w.fill(px, fy[i], pz, Wonders.b("spirit_lantern"));
        lit++;
        i += 2;
      }
    }
    return true;
  }

  // ------------------------------------------------------------------ warren nests
  /** A pup's nest in a wolf warren: the floor under it turns to peat, a pallet of fur lies in the middle, bones are piled round it and gnawed bones are scattered. */
  static boolean warrenNest(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new Win(l, o);
    int x = o.getX(), y = o.getY(), z = o.getZ();
    if (!w.air(x, y, z) || !w.rock(x, y - 1, z) || w.up(x, y, z, 4) < 3) return false;
    for (int dx = -2; dx <= 2; dx++)
      for (int dz = -2; dz <= 2; dz++) {
        double d = Math.hypot(dx, dz);
        if (d > 2.3 || !w.rock(x + dx, y - 1, z + dz) || !w.air(x + dx, y, z + dz)) continue;
        w.put(x + dx, y - 1, z + dz, Wonders.b("gloam_peat"));
      }
    w.fill(x, y, z, ForestWorks.prop("frost_fur_pallet", Direction.from2DDataValue(r.nextInt(4))));
    int bones = 3 + r.nextInt(3);
    for (int i = 0; i < bones; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      int px = x + (int) Math.round(Math.cos(a) * 2), pz = z + (int) Math.round(Math.sin(a) * 2);
      if ((px != x || pz != z) && w.air(px, y, pz) && w.rock(px, y - 1, pz)) w.fill(px, y, pz, ForestWorks.prop("bone_pile", Direction.from2DDataValue(r.nextInt(4))));
    }
    for (int i = 0; i < 3; i++) {
      int px = x + r.nextInt(5) - 2, pz = z + r.nextInt(5) - 2;
      if (w.air(px, y, pz) && w.rock(px, y - 1, pz)) w.fill(px, y, pz, Wonders.b(new String[] {"scattered_bones", "skeleton_remains", "scattered_bones"}[r.nextInt(3)]));
    }
    if (r.nextInt(3) == 0) {
      int px = x + (r.nextBoolean() ? 3 : -3), pz = z + r.nextInt(3) - 1;
      if (w.air(px, y, pz) && w.rock(px, y - 1, pz)) w.fill(px, y, pz, ForestWorks.prop("bone_campfire", Direction.from2DDataValue(r.nextInt(4))).trySetValue(BlockStateProperties.LIT, false));
    }
    return true;
  }
}
