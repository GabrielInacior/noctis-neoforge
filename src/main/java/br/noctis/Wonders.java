package br.noctis;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LanternBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * Landmarks of Gehena, placed as world-generation features: giant ribcages, floating shards,
 * crystal spires, blood falls, colossal trees, luminous fungus giants, ice columns, rime spikes,
 * flesh pillars and fallen giant bones. Each reads the biome under it to choose its materials,
 * and every material is a Noctis block (water is the only vanilla state; the biome colours it).
 * Registered on Evershade.GEN; tools/gehena_world.py wires them into biomes as placed features.
 */
final class Wonders {
  static void init() {
    reg("ribcage", Wonders::ribcage);
    reg("floating_isle", Wonders::isle);
    reg("crystal_spire", Wonders::spire);
    reg("blood_fall", Wonders::bloodfall);
    reg("colossus_tree", Wonders::colossus);
    reg("lumen_cap", Wonders::lumenCap);
    reg("ice_column", Wonders::iceColumn);
    reg("thorn_arch", Wonders::thornArch);
    reg("rime_spike", Wonders::rimeSpike);
    reg("flesh_pillar", Wonders::fleshPillar);
    reg("fallen_bone", Wonders::fallenBone);
    reg("gothic_arch", Wonders::gothicArch);
    reg("gallows", Wonders::gallows);
    reg("dead_tree", Wonders::deadTree);
    reg("blood_vein", Wonders::bloodVein);
    reg("skull_heap", Wonders::skullHeap);
    reg("tor", Wonders::tor);
    reg("pack_trail", Wonders::packTrail);
    Forest.init();
    CaveWorks.init();
  }

  interface Placer {
    boolean place(WorldGenLevel l, BlockPos origin, RandomSource r);
  }

  static void reg(String id, Placer placer) {
    Evershade.GEN.register(id, () -> new Feature<NoneFeatureConfiguration>(NoneFeatureConfiguration.CODEC) {
      @Override
      public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        return placer.place(ctx.level(), ctx.origin(), ctx.random());
      }
    });
  }

  static BlockState b(String id) {
    var block = Flora.block(id);
    if (block == null || block == Blocks.AIR) block = Flora.block("abyssal_slate");
    return block.defaultBlockState();
  }

  /** A pillar block (bone mass, logs, basalt) laid along an axis. */
  static BlockState axis(String id, Direction.Axis a) {
    return b(id).trySetValue(RotatedPillarBlock.AXIS, a);
  }

  static String biome(WorldGenLevel l, BlockPos p) {
    return l.getBiome(p).unwrapKey().map(k -> k.identifier().getPath()).orElse("");
  }

  static void set(WorldGenLevel l, BlockPos p, BlockState s) {
    if (l.isEmptyBlock(p) || l.getBlockState(p).canBeReplaced()) l.setBlock(p, s, 2);
  }

  static void force(WorldGenLevel l, BlockPos p, BlockState s) {
    l.setBlock(p, s, 2);
  }

  /** A plant, carpet or cluster that needs solid ground: placed on the surface only where it holds. */
  static void dress(WorldGenLevel l, BlockPos p, BlockState s) {
    var at = ground(l, p);
    if (l.isEmptyBlock(at) && s.canSurvive(l, at)) l.setBlock(at, s, 2);
  }

  static BlockPos ground(WorldGenLevel l, BlockPos p) {
    return new BlockPos(p.getX(), l.getHeight(Heightmap.Types.WORLD_SURFACE_WG, p.getX(), p.getZ()), p.getZ());
  }

  /** Bones, blood and skeletons strewn around a landmark. */
  static void strew(WorldGenLevel l, BlockPos center, RandomSource r, int radius, int n, boolean gore) {
    String[] kinds = gore ? new String[] {"blood_splatter", "scattered_bones", "skeleton_remains", "rib_bones", "flesh_growth", "blood_splatter"}
        : new String[] {"scattered_bones", "skeleton_remains", "rib_bones", "scattered_bones"};
    for (int i = 0; i < n; i++) {
      var p = center.offset(r.nextInt(radius * 2 + 1) - radius, 0, r.nextInt(radius * 2 + 1) - radius);
      dress(l, p, b(kinds[r.nextInt(kinds.length)]));
    }
  }

  /**
   * Where a landmark of {@code len} blocks along one axis starts, given that coordinate of its origin: centred on the origin and never
   * flush with the low edge of the chunk. A feature may write one chunk beyond its own, and a ribcage grown one way from an origin
   * near the far edge reached two ("Detected setBlock in a far chunk").
   */
  static int start(int coord, int len) {
    return (coord & ~15) + Math.max(1, coord & 15) - len / 2;
  }

  static BlockPos anchor(WorldGenLevel l, BlockPos origin, boolean xAxis, int len) {
    int y = ground(l, origin).getY();
    return xAxis ? new BlockPos(start(origin.getX(), len), y, origin.getZ()) : new BlockPos(origin.getX(), y, start(origin.getZ(), len));
  }

  /** The skeleton of something enormous, half sunk in the ground. */
  static boolean ribcage(WorldGenLevel l, BlockPos origin, RandomSource r) {
    String bio = biome(l, origin);
    boolean gore = bio.contains("charnel") || bio.contains("thorn") || bio.contains("sanguine");
    boolean xAxis = r.nextBoolean();
    var along = xAxis ? Direction.Axis.X : Direction.Axis.Z;
    var spineBone = axis("vertebra_block", along);
    var rib = axis("bone_mass", Direction.Axis.Y);
    int len = 14 + r.nextInt(10), height = 9 + r.nextInt(5);
    var base = anchor(l, origin, xAxis, len);
    for (int i = 0; i < len; i++) {
      var spine = base.offset(xAxis ? i : 0, height - (int) (Math.abs(i - len / 2.0) / 3), xAxis ? 0 : i).below(2);
      force(l, spine, spineBone);
      if (gore && r.nextInt(4) == 0) set(l, spine.above(), b(r.nextBoolean() ? "flesh_block" : "sinew_block"));
      if (i % 3 == 0) {
        for (int side : new int[] {-1, 1}) {
          for (int k = 0; k <= height; k++) {
            double t = k / (double) height;
            int out = (int) Math.round(Math.sin(t * Math.PI * .9) * (height * .55)) * side;
            var p = spine.offset(xAxis ? 0 : out, -k, xAxis ? out : 0);
            if (p.getY() > base.getY() - 3) force(l, p, rib);
            // Flesh still clings to the ribs of fresh kills; sinew hangs from them.
            if (gore && k > 1 && k < height - 1 && r.nextInt(7) == 0) set(l, p.offset(xAxis ? 0 : -side, 0, xAxis ? -side : 0), b("sinew_vine"));
          }
        }
      }
    }
    // The skull at one end: a dome of skull piles with glowing eye sockets and a row of fangs.
    var skull = base.offset(xAxis ? -3 : 0, height - 4, xAxis ? 0 : -3);
    for (var p : BlockPos.betweenClosed(skull.offset(-2, -2, -2), skull.offset(2, 2, 2)))
      if (p.distSqr(skull) <= 6 && r.nextInt(6) > 0) force(l, p, b(p.getY() < skull.getY() ? "bone_mass" : "skull_pile"));
    var face = xAxis ? Direction.WEST : Direction.NORTH;
    var side = face.getClockWise();
    var eye = skull.relative(face, 2);
    force(l, eye.relative(side), b("vein_crystal_block"));
    force(l, eye.relative(side, -1), b("vein_crystal_block"));
    for (int k = -1; k <= 1; k++)
      set(l, eye.below(2).relative(side, k).relative(face), b("fang_cluster").trySetValue(net.minecraft.world.level.block.AmethystClusterBlock.FACING, Direction.DOWN));
    strew(l, base.offset(xAxis ? len / 2 : 0, 0, xAxis ? 0 : len / 2), r, len / 2 + 3, 18, gore);
    return true;
  }

  /** A shard of land torn into the sky, trailing roots and crystals. */
  static boolean isle(WorldGenLevel l, BlockPos origin, RandomSource r) {
    String bio = biome(l, origin);
    String top, soil, rock, crystal;
    if (bio.contains("ivory")) {
      top = "crimson_moss"; soil = "charnel_loam"; rock = "ivorite"; crystal = "vein_crystal";
    } else if (bio.contains("spire")) {
      top = "nightstone"; soil = "spirestone"; rock = "gloomglass"; crystal = "void_crystal";
    } else if (bio.contains("mirror")) {
      top = "crimson_moss"; soil = "blood_mud"; rock = "nightstone"; crystal = "vein_crystal";
    } else if (bio.contains("charnel")) {
      top = "gore_sod"; soil = "charnel_loam"; rock = "bone_mass"; crystal = "vein_crystal";
    } else {
      top = "thorn_sod"; soil = "rose_loam"; rock = "rosestone"; crystal = "vein_crystal";
    }
    var center = ground(l, origin).above(24 + r.nextInt(20));
    int rad = 4 + r.nextInt(4);
    for (int x = -rad; x <= rad; x++)
      for (int z = -rad; z <= rad; z++) {
        double d = Math.sqrt(x * x + z * z);
        if (d > rad + r.nextDouble()) continue;
        int depth = (int) ((rad - d) * 1.6) + 1;
        force(l, center.offset(x, 0, z), b(top));
        for (int y = 1; y <= depth; y++) force(l, center.offset(x, -y, z), b(y < 3 ? soil : y == depth && r.nextInt(3) == 0 ? crystal + "_block" : rock));
        if (d < rad - 1 && r.nextInt(5) == 0)
          for (int k = 1; k <= 1 + r.nextInt(4); k++) set(l, center.offset(x, -depth - k, z), b(r.nextBoolean() ? "ghostroot" : bio.contains("charnel") ? "sinew_vine" : "blood_vine"));
      }
    set(l, center.above(), b(crystal));
    set(l, center.offset(1, 1, -1), b(bio.contains("spire") ? "void_orchid" : bio.contains("ivory") ? "marrowlight" : "bloodbell"));
    return true;
  }

  /** A tall spire of glowing crystal ringed with smaller shards. */
  static boolean spire(WorldGenLevel l, BlockPos origin, RandomSource r) {
    String bio = biome(l, origin);
    String crystal = bio.contains("vein") || bio.contains("thorn") || bio.contains("sanguine") || bio.contains("maw") || bio.contains("glacier") || bio.contains("mirror")
        || bio.contains("dune") || bio.contains("salt") ? "vein" : bio.contains("frozen") ? "rime" : bio.contains("ember") ? "ember" : bio.contains("spire") ? "void" : "pale";
    var block = b(crystal + "_crystal_block");
    var collar = b(crystal.equals("void") ? "weeping_gloomglass" : crystal.equals("ember") ? "ember_magma" : crystal.equals("rime") ? "wailing_ice"
        : crystal.equals("vein") ? (bio.contains("glacier") ? "frozen_blood" : "veined_flesh") : "hollowstone");
    var base = ground(l, origin);
    int h = 10 + r.nextInt(14);
    for (int y = -2; y < h; y++) {
      int w = Math.max(0, (int) ((1 - Math.max(0, y) / (double) h) * 2.5));
      for (int x = -w; x <= w; x++)
        for (int z = -w; z <= w; z++)
          if (Math.abs(x) + Math.abs(z) <= w + 1) force(l, base.offset(x, y, z), y < 2 && Math.abs(x) + Math.abs(z) > w - 1 ? collar : block);
    }
    for (int i = 0; i < 8; i++) {
      var p = ground(l, base.offset(r.nextInt(9) - 4, 0, r.nextInt(9) - 4));
      if (r.nextInt(3) == 0) {
        force(l, p.below(), collar);
        set(l, p, b(crystal + "_crystal"));
      } else set(l, p, b(crystal + "_crystal"));
    }
    return true;
  }

  /** Blood pours from a cliff of veined rock into a pool rimmed with blood mud. Uses water; the biome colours it. */
  static boolean bloodfall(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin);
    var pool = base.below();
    for (int x = -3; x <= 3; x++)
      for (int z = -3; z <= 3; z++) {
        int d = x * x + z * z;
        if (d > 10) continue;
        if (d > 5) {
          force(l, pool.offset(x, 0, z), b("blood_mud"));
          if (r.nextInt(3) == 0) dress(l, pool.offset(x, 1, z), b("blood_splatter"));
          continue;
        }
        force(l, pool.offset(x, -1, z), b("bloodcoral_rock"));
        force(l, pool.offset(x, 0, z), Blood.state());
      }
    int h = 6 + r.nextInt(8);
    for (int y = 1; y <= h; y++)
      for (int z = -1; z <= 1; z++) force(l, base.offset(3, y, z), b(r.nextInt(4) == 0 ? "veined_flesh" : "veinrock"));
    force(l, base.offset(2, h, 0), Blood.state());
    for (int y = 1; y < h; y += 3) set(l, base.offset(2, y, 1), b("blood_vine"));
    for (int y = 2; y < h; y += 4) set(l, base.offset(2, y, -1), b("pustule_block"));
    strew(l, base, r, 5, 8, true);
    set(l, ground(l, base.offset(-2, 0, 2)), b("clotbloom"));
    return true;
  }

  /** A colossal tree of the biome's wood with a crown of hanging vines. */
  static boolean colossus(WorldGenLevel l, BlockPos origin, RandomSource r) {
    String bio = biome(l, origin);
    String wood = bio.contains("weeping") ? "mournwood" : bio.contains("mirror") ? "glasswillow" : bio.contains("ember") ? "cinderwood" : bio.contains("glacier") ? "frostpine" : bio.contains("dune") ? "dunecypress" : bio.contains("ivory") ? "bonewood" : "thornwood";
    var log = b(wood + "_log");
    var leaves = b(wood + "_leaves");
    var vine = b(wood.equals("glasswillow") ? "ghostroot" : wood.equals("thornwood") ? "blood_vine" : wood.equals("frostpine") ? "rime_icicle_vine" : "grave_moss");
    var lamp = b(wood.equals("thornwood") ? "thornglow_bulb" : wood.equals("glasswillow") ? "spiritwisp_block" : wood.equals("frostpine") ? "frost_lamp_shroom" : "lantern_fungus");
    var base = ground(l, origin);
    int h = 18 + r.nextInt(12);
    for (int y = -2; y < h; y++)
      for (int x = 0; x <= 1; x++) for (int z = 0; z <= 1; z++) force(l, base.offset(x, y, z), log);
    // Roots.
    for (var d : Direction.Plane.HORIZONTAL)
      for (int i = 2; i < 5; i++) force(l, base.relative(d, i).below(i > 3 ? 1 : 0), axis(wood + "_log", d.getAxis()));
    // Branches and crown.
    for (int k = 0; k < 5; k++) {
      double a = r.nextDouble() * Math.PI * 2;
      int by = h - 6 + r.nextInt(6), len = 4 + r.nextInt(4);
      var end = base.offset((int) (Math.cos(a) * len), by + len / 2, (int) (Math.sin(a) * len));
      for (int i = 0; i <= len; i++) force(l, base.offset((int) (Math.cos(a) * i), by + i / 2, (int) (Math.sin(a) * i)), log);
      for (var p : BlockPos.betweenClosed(end.offset(-3, -1, -3), end.offset(3, 2, 3)))
        if (p.distSqr(end) <= 9 + r.nextInt(3)) {
          set(l, p, leaves);
          if (p.getY() == end.getY() - 1 && r.nextInt(4) == 0) {
            int drop = 2 + r.nextInt(5);
            for (int d = 1; d <= drop; d++) set(l, p.below(d), vine);
            if (r.nextInt(3) == 0) set(l, p.below(drop + 1), lamp);
          }
        }
    }
    var crown = base.above(h);
    for (var p : BlockPos.betweenClosed(crown.offset(-4, -1, -4), crown.offset(5, 3, 5)))
      if (p.distSqr(crown) <= 18 + r.nextInt(4)) set(l, p, leaves);
    return true;
  }

  /** A giant luminous mushroom for caverns and dark groves; in the Maw it is a stalk of sinew under a pustule cap. */
  static boolean lumenCap(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = origin;
    for (int i = 0; i < 24 && l.isEmptyBlock(base.below()); i++) base = base.below();
    if (l.isEmptyBlock(base.below())) return false;
    String bio = biome(l, base);
    boolean maw = bio.contains("maw");
    var stem = maw ? b("sinew_block") : b("lumen_stem");
    var cap = b(maw ? "pustule_block" : bio.contains("frozen") || bio.contains("glacier") || bio.contains("hollow") || r.nextInt(3) == 0 ? "frost_lamp_shroom" : "lantern_fungus");
    var rim = maw ? b("flesh_block") : cap;
    int h = 5 + r.nextInt(6);
    for (int y = 0; y < h; y++) {
      if (!l.isEmptyBlock(base.above(y))) return y > 3;
      force(l, base.above(y), stem);
    }
    int rad = 3 + r.nextInt(2);
    for (int x = -rad; x <= rad; x++)
      for (int z = -rad; z <= rad; z++)
        if (x * x + z * z <= rad * rad) {
          boolean edge = x * x + z * z >= (rad - 1) * (rad - 1);
          set(l, base.offset(x, h, z), edge ? rim : cap);
          if (edge) {
            set(l, base.offset(x, h - 1, z), rim);
            if (r.nextInt(4) == 0) set(l, base.offset(x, h - 2, z), b(maw ? "sinew_vine" : "ghostroot"));
          }
        }
    return true;
  }

  /** Floor-to-ceiling columns of sorrow ice with frozen bones for the catacombs. */
  static boolean iceColumn(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = origin;
    for (int i = 0; i < 20 && l.isEmptyBlock(base.below()); i++) base = base.below();
    int h = 0;
    while (h < 30 && l.isEmptyBlock(base.above(h))) h++;
    if (h < 4 || h >= 30) return false;
    for (int y = 0; y < h; y++) {
      int w = y < 2 || y > h - 3 ? 1 : 0;
      for (int x = -w; x <= w; x++) for (int z = -w; z <= w; z++) set(l, base.offset(x, y, z), y % 5 == 2 ? b("wailing_ice") : b("packed_sorrow_ice"));
    }
    set(l, base.offset(2, 0, 0), b("rime_crystal"));
    set(l, base.offset(-1, 0, 2), axis("bone_mass", Direction.Axis.Y));
    set(l, base.offset(-2, 0, -1), b("skeleton_remains"));
    return true;
  }

  /** An arch of thornwood grown over a path, hung with lamps. */
  static boolean thornArch(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin);
    var log = b("thornwood_log");
    boolean xAxis = r.nextBoolean();
    int span = 6 + r.nextInt(5), h = 6 + r.nextInt(4);
    for (int i = 0; i <= span; i++) {
      double t = i / (double) span;
      int y = (int) Math.round(Math.sin(t * Math.PI) * h);
      var p = base.offset(xAxis ? i : 0, y, xAxis ? 0 : i);
      force(l, p, log);
      force(l, p.above(), log);
      if (i % 3 == 1) set(l, p.below(), b("thornglow_bulb"));
      else if (r.nextInt(3) == 0) set(l, p.below(), b("blood_vine"));
    }
    dress(l, base.offset(xAxis ? span / 2 : 1, 0, xAxis ? 1 : span / 2), b("skull_spike"));
    return true;
  }

  /** A tapering spike of packed sorrow ice with a wailing-ice core, like the vanilla ice spike. */
  static boolean rimeSpike(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin).below();
    int h = 9 + r.nextInt(14), rad = 2 + r.nextInt(2);
    double lean = (r.nextDouble() - .5) * .25, leanZ = (r.nextDouble() - .5) * .25;
    for (int y = -3; y < h; y++) {
      double w = rad * (1 - Math.max(0, y) / (double) h) + .4;
      int cx = (int) Math.round(lean * y), cz = (int) Math.round(leanZ * y);
      for (int x = -rad; x <= rad; x++)
        for (int z = -rad; z <= rad; z++) {
          double d = Math.sqrt(x * x + z * z);
          if (d > w + r.nextDouble() * .4) continue;
          force(l, base.offset(cx + x, y, cz + z), d < .7 && y % 4 != 3 ? b("vein_crystal_block") : b("frozen_blood"));
        }
    }
    for (int i = 0; i < 5; i++) dress(l, base.offset(r.nextInt(9) - 4, 1, r.nextInt(9) - 4), b(r.nextBoolean() ? "vein_crystal" : "clotbloom"));
    return true;
  }

  /** A column of living flesh from cave floor to ceiling, studded with pustules and fangs. */
  static boolean fleshPillar(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = origin;
    for (int i = 0; i < 20 && l.isEmptyBlock(base.below()); i++) base = base.below();
    int h = 0;
    while (h < 34 && l.isEmptyBlock(base.above(h))) h++;
    if (h < 5 || h >= 34) return false;
    double phase = r.nextDouble() * 6;
    for (int y = -1; y <= h; y++) {
      double t = y / (double) h;
      double w = 1.2 + 1.3 * (Math.abs(t - .5) * 2) + .35 * Math.sin(y * .8 + phase);
      int rw = (int) Math.ceil(w);
      for (int x = -rw; x <= rw; x++)
        for (int z = -rw; z <= rw; z++) {
          double d = Math.sqrt(x * x + z * z);
          if (d > w) continue;
          var p = base.offset(x, y, z);
          boolean skin = d > w - 1;
          String m = !skin ? "sinew_block" : r.nextInt(9) == 0 ? "pustule_block" : r.nextInt(4) == 0 ? "veined_flesh" : "flesh_block";
          if (y < 0 || y >= h) force(l, p, b(m));
          else set(l, p, b(m));
        }
    }
    for (int i = 0; i < 6; i++) {
      var p = base.offset(r.nextInt(7) - 3, 0, r.nextInt(7) - 3);
      if (l.isEmptyBlock(p) && !l.isEmptyBlock(p.below())) l.setBlock(p, b(r.nextBoolean() ? "fang_cluster" : "eyestalk"), 2);
    }
    return true;
  }

  /** A giant femur lying half sunk in the ground, cracked open on its marrow. */
  static boolean fallenBone(WorldGenLevel l, BlockPos origin, RandomSource r) {
    boolean xAxis = r.nextBoolean();
    var along = xAxis ? Direction.Axis.X : Direction.Axis.Z;
    int len = 10 + r.nextInt(8);
    var base = anchor(l, origin, xAxis, len).below();
    int crack = 3 + r.nextInt(Math.max(1, len - 6));
    for (int i = 0; i < len; i++) {
      boolean end = i < 2 || i >= len - 2;
      int rad = end ? 2 : 1;
      for (int u = -rad; u <= rad; u++)
        for (int v = -rad; v <= rad; v++) {
          if (u * u + v * v > rad * rad + (end ? 1 : 0)) continue;
          var p = base.offset(xAxis ? i : u, v, xAxis ? u : i);
          boolean core = u == 0 && v == 0;
          force(l, p, core && Math.abs(i - crack) <= 1 ? b("marrow_block") : end ? b("bone_mass") : axis("bone_mass", along));
        }
      if (Math.abs(i - crack) <= 1) force(l, base.offset(xAxis ? i : 0, 1, xAxis ? 0 : i), b("marrow_block"));
    }
    strew(l, base.offset(xAxis ? len / 2 : 0, 1, xAxis ? 0 : len / 2), r, len / 2 + 2, 10, biome(l, origin).contains("charnel"));
    return true;
  }

  /** The stone of a biome's masonry: ruins in every region are built of the rock the region is cut from. */
  static String stone(String bio) {
    return bio.contains("weeping") ? "gravemire" : bio.contains("sanguine") ? "bloodcoral_rock" : bio.contains("charnel") ? "catacomb_slate"
        : bio.contains("ivory") ? "ivorite" : bio.contains("mirror") ? "veinrock" : bio.contains("ember") ? "cinderslate" : bio.contains("spire") ? "spirestone"
        : bio.contains("salt") ? "saltstone" : "rosestone";
  }

  static String deadWood(String bio) {
    // red-tinged dead trees: the bleached and sun-scorched lands no longer grow pale or olive snags
    return bio.contains("weeping") ? "mournwood" : bio.contains("ember") || bio.contains("salt") ? "cinderwood" : "thornwood";
  }

  /** A pointed arch of a fallen cathedral: two clustered piers, a ring of stairs-and-blocks, half of it gone, a chain and a lantern at the apex. */
  static boolean gothicArch(WorldGenLevel l, BlockPos origin, RandomSource r) {
    String bio = biome(l, origin), st = stone(bio);
    boolean xAxis = r.nextBoolean();
    var base = anchor(l, origin, xAxis, 9).offset(xAxis ? 1 : 0, 0, xAxis ? 0 : 1);
    if (!l.getBlockState(base.below()).isSolid()) return false;
    var bricks = b(st + "_bricks");
    var plain = b(st);
    int span = 6, h = 6 + r.nextInt(2);
    boolean ruinedRight = r.nextInt(3) > 0;
    int[][] ring = {{1, -1}, {1, 0}, {2, 0}, {2, 1}, {3, 1}, {3, 2}, {4, 1}, {4, 0}, {5, 0}, {5, -1}};
    for (int side = 0; side < 2; side++) {
      int u0 = side == 0 ? 0 : span;
      int top = side == 1 && ruinedRight ? h - 2 - r.nextInt(2) : h;
      for (int w = 0; w < 2; w++)
        for (int y = -3; y < top; y++) {
          var p = base.offset(xAxis ? u0 : w, y, xAxis ? w : u0);
          force(l, p, y == top - 1 || y < 1 ? plain : y % 3 == 2 ? plain : bricks);
        }
    }
    int apexU = -1;
    for (int[] c : ring) {
      boolean gone = (ruinedRight && c[0] >= 3 && (c[0] > 3 || r.nextInt(3) > 0)) || (r.nextInt(5) == 0 && c[1] > 0);
      if (gone) continue;
      for (int w = 0; w < 2; w++) {
        var p = base.offset(xAxis ? c[0] : w, h + c[1], xAxis ? w : c[0]);
        force(l, p, c[1] == 2 || c[1] == 1 && c[0] == 3 ? plain : bricks);
        if (r.nextInt(4) == 0) set(l, p.below(), b("blood_vine"));
      }
      if (c[0] == 3 && c[1] == 1) apexU = c[0];
    }
    if (apexU >= 0) {
      var a = base.offset(xAxis ? apexU : 0, h, xAxis ? 0 : apexU);
      force(l, a, Blocks.IRON_CHAIN.defaultBlockState());
      force(l, a.below(), Blocks.LANTERN.defaultBlockState().setValue(LanternBlock.HANGING, true));
    }
    strew(l, base.offset(xAxis ? 3 : 1, 0, xAxis ? 1 : 3), r, 5, 7, true);
    return true;
  }

  /** A gallows: post and beam of black timber, two chains, a lantern on one and a cage of skulls on the other. */
  static boolean gallows(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin);
    if (!l.getBlockState(base.below()).isSolid()) return false;
    String wood = deadWood(biome(l, origin));
    var d = Direction.Plane.HORIZONTAL.getRandomDirection(r);
    int h = 6 + r.nextInt(2);
    for (int y = -2; y < h; y++) force(l, base.above(y), axis(wood + "_log", Direction.Axis.Y));
    for (int i = 1; i <= 4; i++) force(l, base.above(h).relative(d, i), axis(wood + "_log", d.getAxis()));
    force(l, base.above(h), axis(wood + "_log", Direction.Axis.Y));
    force(l, base.above(h - 1).relative(d), b(wood + "_stairs").trySetValue(net.minecraft.world.level.block.StairBlock.FACING, d.getOpposite())
        .trySetValue(net.minecraft.world.level.block.StairBlock.HALF, net.minecraft.world.level.block.state.properties.Half.TOP));
    var chain = Blocks.IRON_CHAIN.defaultBlockState();
    var lamp = base.above(h).relative(d, 2);
    for (int j = 1; j <= 3; j++) force(l, lamp.below(j), chain);
    force(l, lamp.below(4), Blocks.LANTERN.defaultBlockState().setValue(LanternBlock.HANGING, true));
    var cage = base.above(h).relative(d, 4);
    for (int j = 1; j <= 2; j++) force(l, cage.below(j), chain);
    force(l, cage.below(3), b("skull_pile"));
    for (var q : Direction.Plane.HORIZONTAL) dress(l, base.relative(q, 1 + r.nextInt(2)), b(r.nextBoolean() ? "scattered_bones" : "blood_splatter"));
    dress(l, base.relative(d.getClockWise(), 2), b("skeleton_remains"));
    return true;
  }

  /** A bare, twisted tree: a leaning trunk, hooked limbs, roots gripping the ground and a few vines of blood. */
  static boolean deadTree(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin);
    if (!l.getBlockState(base.below()).isSolid()) return false;
    String bio = biome(l, origin), wood = deadWood(bio);
    int h = 5 + r.nextInt(6);
    int cx = base.getX(), cz = base.getZ(), dx = r.nextInt(3) - 1, dz = r.nextInt(3) - 1;
    for (int y = -1; y < h; y++) {
      if (y > 1 && y % 3 == 0 && r.nextInt(2) == 0) {
        force(l, new BlockPos(cx, base.getY() + y, cz), axis(wood + "_log", Direction.Axis.Y));
        if (r.nextBoolean()) cx += dx; else cz += dz;
      }
      force(l, new BlockPos(cx, base.getY() + y, cz), axis(wood + "_log", Direction.Axis.Y));
    }
    var top = new BlockPos(cx, base.getY() + h - 1, cz);
    // a thick foot: the trunk spreads over a second block for its first two layers
    var foot = Direction.Plane.HORIZONTAL.getRandomDirection(r);
    for (int y = 0; y < 2; y++) set(l, base.above(y).relative(foot), axis(wood + "_log", Direction.Axis.Y));
    // limbs: they leave the trunk low and climb, hooking upward; the crown splits in two
    for (int k = 0, n = 4 + r.nextInt(3); k < n; k++) {
      var d = Direction.Plane.HORIZONTAL.getRandomDirection(r);
      var q = new BlockPos(top.getX(), base.getY() + 2 + r.nextInt(Math.max(1, h - 2)), top.getZ());
      int len = 2 + r.nextInt(4);
      for (int i = 1; i <= len; i++) {
        q = q.relative(d);
        set(l, q, axis(wood + "_log", d.getAxis()));
        if (i > 1 && r.nextInt(5) < 3) {
          q = q.above();
          set(l, q, axis(wood + "_log", Direction.Axis.Y));
        }
        if (i == len && r.nextInt(3) == 0) set(l, q.below(), b("blood_vine"));
      }
    }
    for (int i = 1; i <= 2; i++) set(l, top.above(i), axis(wood + "_log", Direction.Axis.Y));
    for (var d : Direction.Plane.HORIZONTAL)
      if (r.nextInt(3) > 0) {
        var q = base.relative(d);
        var g = ground(l, q);
        if (l.getBlockState(g.below()).isSolid()) set(l, g, axis(wood + "_log", d.getAxis()));
      }
    dress(l, base.relative(Direction.Plane.HORIZONTAL.getRandomDirection(r), 2), b(r.nextBoolean() ? "crimson_fern" : "scattered_bones"));
    return true;
  }

  /** A vein of the world: a ribbon of veined flesh winding over the ground for a few dozen blocks, with blood on its edges. */
  static boolean bloodVein(WorldGenLevel l, BlockPos origin, RandomSource r) {
    int minX = (origin.getX() & ~15) - 14, maxX = (origin.getX() & ~15) + 29, minZ = (origin.getZ() & ~15) - 14, maxZ = (origin.getZ() & ~15) + 29;
    double x = origin.getX(), z = origin.getZ(), a = r.nextDouble() * Math.PI * 2;
    int n = 22 + r.nextInt(22), wide = r.nextInt(3) == 0 ? 1 : 0;
    String bio = biome(l, origin);
    var core = b("veined_flesh");
    var rim = b(bio.contains("dune") || bio.contains("salt") ? "blood_sand" : "blood_mud");
    for (int i = 0; i < n; i++) {
      a += (r.nextDouble() - .5) * .7;
      x += Math.cos(a);
      z += Math.sin(a);
      int bx = (int) Math.floor(x), bz = (int) Math.floor(z);
      if (bx < minX || bx > maxX || bz < minZ || bz > maxZ) break;
      for (int ox = -wide; ox <= wide; ox++)
        for (int oz = -wide; oz <= wide; oz++) {
          var g = ground(l, new BlockPos(bx + ox, 0, bz + oz)).below();
          var cur = l.getBlockState(g);
          if (!cur.isSolid() || cur.getBlock() instanceof net.minecraft.world.level.block.LeavesBlock || cur.is(Blocks.BEDROCK)) continue;
          force(l, g, core);
        }
      for (int side = -1; side <= 1; side += 2) {
        if (r.nextInt(3) != 0) continue;
        int sx = bx + (int) Math.round(-Math.sin(a) * (2 + wide) * side), sz = bz + (int) Math.round(Math.cos(a) * (2 + wide) * side);
        if (sx < minX || sx > maxX || sz < minZ || sz > maxZ) continue;
        var g = ground(l, new BlockPos(sx, 0, sz));
        var cur = l.getBlockState(g.below());
        if (cur.isSolid() && !(cur.getBlock() instanceof net.minecraft.world.level.block.LeavesBlock)) {
          force(l, g.below(), rim);
          if (r.nextInt(2) == 0) dress(l, g, b("blood_splatter"));
        }
      }
    }
    return true;
  }

  /** A heap of skulls and bone, left where something fed for a long time. */
  static boolean skullHeap(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin);
    if (!l.getBlockState(base.below()).isSolid()) return false;
    int rad = 3 + r.nextInt(2);
    for (int y = -1; y <= rad; y++) {
      int w = rad - Math.max(0, y);
      for (int x = -w; x <= w; x++)
        for (int z = -w; z <= w; z++) {
          if (x * x + z * z > w * w + 1 || (y > 0 && r.nextInt(5) == 0)) continue;
          force(l, base.offset(x, y, z), y < 1 && r.nextInt(3) == 0 ? axis("bone_mass", Direction.Axis.Y) : b(r.nextInt(6) == 0 ? "marrow_block" : "skull_pile"));
        }
    }
    dress(l, base.above(rad + 1), b("skull_spike"));
    strew(l, base, r, rad + 3, 9, true);
    return true;
  }

  /** A tor of the wolf country: tiers of dark stone piled like a cairn made by the land itself, capped with heather and lit with lantern flowers. */
  static boolean tor(WorldGenLevel l, BlockPos origin, RandomSource r) {
    var base = ground(l, origin);
    if (!l.getBlockState(base.below()).isSolid()) return false;
    var dark = b("gloamstone");
    var cobbled = b("cobbled_gloamstone");
    int tiers = 3 + r.nextInt(3), rad = 3 + r.nextInt(2), cx = 0, cz = 0, y = -2;
    for (int t = 0; t < tiers; t++) {
      int h = (t == 0 ? 4 : 2) + r.nextInt(2), rr = Math.max(1, rad - t);
      cx += r.nextInt(3) - 1;
      cz += r.nextInt(3) - 1;
      for (int dy = 0; dy < h; dy++)
        for (int x = -rr; x <= rr; x++)
          for (int z = -rr; z <= rr; z++) {
            if (x * x + z * z > rr * rr + 1 || (dy > 0 && r.nextInt(7) == 0)) continue;
            force(l, base.offset(cx + x, y + dy, cz + z), r.nextInt(4) == 0 ? cobbled : dark);
          }
      y += h - 1;
    }
    var cap = base.offset(cx, y + 1, cz);
    force(l, cap, b("heather_turf"));
    for (int i = 0; i < 4; i++) {
      var q = base.offset(r.nextInt(9) - 4, 0, r.nextInt(9) - 4);
      dress(l, q, b(r.nextInt(3) == 0 ? "spirit_lantern" : "silverbloom"));
      if (r.nextInt(3) == 0) dress(l, q.offset(1, 0, 0), b("bone_pile"));
    }
    return true;
  }

  /** A pack trail: a worn ribbon of loam and gravel the wolves have trodden between dens, with a bone dropped here and there. */
  static boolean packTrail(WorldGenLevel l, BlockPos origin, RandomSource r) {
    int minX = (origin.getX() & ~15) - 14, maxX = (origin.getX() & ~15) + 29, minZ = (origin.getZ() & ~15) - 14, maxZ = (origin.getZ() & ~15) + 29;
    double x = origin.getX(), z = origin.getZ(), a = r.nextDouble() * Math.PI * 2;
    int n = 26 + r.nextInt(18);
    var loam = b("gloam_loam");
    var gravel = b("pale_gravel");
    for (int i = 0; i < n; i++) {
      a += (r.nextDouble() - .5) * .5;
      x += Math.cos(a);
      z += Math.sin(a);
      int bx = (int) Math.floor(x), bz = (int) Math.floor(z);
      if (bx < minX || bx > maxX || bz < minZ || bz > maxZ) break;
      for (int ox = 0; ox <= 1; ox++) {
        var g = ground(l, new BlockPos(bx + ox, 0, bz)).below();
        var cur = l.getBlockState(g);
        if (!cur.isSolid() || cur.getBlock() instanceof net.minecraft.world.level.block.LeavesBlock || cur.is(Blocks.BEDROCK) || cur.getFluidState().isSource()) continue;
        force(l, g, r.nextInt(3) == 0 ? gravel : loam);
      }
      if (i % 7 == 3) dress(l, ground(l, new BlockPos(bx + 2, 0, bz)), b(r.nextBoolean() ? "bone_pile" : "scattered_bones"));
    }
    return true;
  }
}
