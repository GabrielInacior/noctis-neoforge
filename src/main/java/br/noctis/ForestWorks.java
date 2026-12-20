package br.noctis;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.RandomizableContainer;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.FenceBlock;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.LadderBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.material.Fluids;

/**
 * What lives in and between the Limiar's great trees (docs/REALMS.md 2d): giant mushrooms, tree-top walkways with climbing vines, trunk dens
 * (a felled giant hollowed into a wolf hold), root caves with furnished chambers, and forest brooks with pools. Each is a placed feature that
 * writes inside the {@link Forest.W} window of its origin chunk, like the trees.
 */
final class ForestWorks {
  static void init() {
    Wonders.reg("giant_mushroom", ForestWorks::mushroom);
    Wonders.reg("trunk_den", ForestWorks::trunkDen);
    Wonders.reg("walk_giants", ForestWorks::walkGiants);
    Wonders.reg("root_cave", ForestWorks::rootCave);
    Wonders.reg("forest_brook", ForestWorks::brook);
    LimiarAmbience.init();
  }

  // ------------------------------------------------------------------ small helpers
  static BlockState prop(String id, Direction d) {
    return Wonders.b(id).trySetValue(HorizontalDirectionalBlock.FACING, d);
  }

  static void chest(Forest.W w, WorldGenLevel l, RandomSource r, int x, int y, int z, Direction face, String table) {
    if (!w.in(x, y, z)) return;
    var pos = new BlockPos(x, y, z);
    l.setBlock(pos, Blocks.CHEST.defaultBlockState().setValue(ChestBlock.FACING, face), 2);
    RandomizableContainer.setBlockEntityLootTable(l, r, pos, ResourceKey.create(Registries.LOOT_TABLE, Identifier.fromNamespaceAndPath("noctis", "chests/" + table)));
  }

  /** Fences placed in a worldgen pass have no neighbours updated: join every placed fence to the fences next to it. */
  static void joinFences(Forest.W w, List<int[]> posts) {
    for (int[] p : posts) {
      var s = w.at(p[0], p[1], p[2]);
      if (!(s.getBlock() instanceof FenceBlock)) continue;
      for (Direction d : Direction.Plane.HORIZONTAL) {
        var n = w.at(p[0] + d.getStepX(), p[1], p[2] + d.getStepZ());
        boolean join = n.getBlock() instanceof FenceBlock;
        s = s.setValue(switch (d) {
          case NORTH -> FenceBlock.NORTH;
          case EAST -> FenceBlock.EAST;
          case SOUTH -> FenceBlock.SOUTH;
          default -> FenceBlock.WEST;
        }, join);
      }
      w.put(p[0], p[1], p[2], s);
    }
  }

  static String capOf(String bio, RandomSource r) {
    return switch (bio) {
      case "silverwood" -> "cap_amber";
      case "moon_pinewood" -> "cap_pale";
      case "rootfall" -> "cap_dusk";
      case "fang_thicket" -> "cap_ember";
      case "mist_grove" -> r.nextInt(3) == 0 ? "cap_dusk" : "cap_pale";
      default -> "cap_dusk";
    };
  }

  // ------------------------------------------------------------------ giant mushrooms
  /** A stalk of pale fungus, five to twenty blocks, under a domed cap whose colour is the forest's: amber, pale, dusk or ember. The caps glow, so a mushroom wood is lit from above. */
  static boolean mushroom(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = Forest.site(l, o);
    if (g == null) return false;
    var w = new Forest.W(l, o);
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    String bio = Wonders.biome(l, g);
    var capState = Wonders.b(capOf(bio, r));
    var stalk = Wonders.b("fungus_stalk");
    int h = 5 + r.nextInt(8);
    if (r.nextInt(6) == 0) h += 8;
    int thick = h > 11 ? 2 : 1;
    int cx = gx, cz = gz;
    for (int y = -1; y < h; y++) {
      if (y > 3 && y % 4 == 0 && r.nextInt(3) == 0) {
        if (r.nextBoolean()) cx += r.nextInt(3) - 1;
        else cz += r.nextInt(3) - 1;
      }
      for (int dx = 0; dx < thick; dx++)
        for (int dz = 0; dz < thick; dz++) w.root(cx + dx, gy + y, cz + dz, stalk);
    }
    double cr = Math.min(8.5, 3 + h * .34 + r.nextDouble() * 1.6);
    int capH = Math.max(2, (int) (cr * .55));
    double mx = cx + (thick - 1) / 2.0 + .5, mz = cz + (thick - 1) / 2.0 + .5;
    int ri = (int) Math.ceil(cr);
    for (int dy = 0; dy <= capH; dy++)
      for (int dx = -ri; dx <= ri; dx++)
        for (int dz = -ri; dz <= ri; dz++) {
          double d = Math.hypot(dx - (thick - 1) / 2.0, dz - (thick - 1) / 2.0);
          double e = Math.pow(d / cr, 2) + Math.pow((double) dy / (capH + .4), 2);
          if (e > 1) continue;
          double inner = Math.pow(d / (cr - 1.3), 2) + Math.pow((double) dy / Math.max(.6, capH - 1.2), 2);
          if (dy > 0 && inner < 1) continue;   // a shell: hollow under the dome
          w.log(cx + dx, gy + h + dy, cz + dz, capState);
        }
    // lichen hangs from the rim, and a few small caps stand in the lee
    for (int i = 0; i < 5; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      w.vine(cx + (int) Math.round(Math.cos(a) * (cr - .6)), gy + h - 1, cz + (int) Math.round(Math.sin(a) * (cr - .6)), 2 + r.nextInt(4));
    }
    for (int i = 0; i < 4; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      Wonders.dress(l, new BlockPos(cx + (int) Math.round(Math.cos(a) * 3), gy, cz + (int) Math.round(Math.sin(a) * 3)), Wonders.b("glow_caps"));
    }
    return true;
  }

  // ------------------------------------------------------------------ trunk den
  /** The stump of a giant that fell a thousand years ago, seven blocks across and fifteen to twenty-two tall, hollowed into a hold: a ground chamber with a hearth, bedding, bones,
   *  a larder and a chest; a ladder to a watch deck with a second chest; lamps set in the walls; root buttresses outside. */
  static boolean trunkDen(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = Forest.site(l, o);
    if (g == null) return false;
    var w = new Forest.W(l, o);
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    if (!Forest.firm(w, gx, gy, gz, -4, 4, -4, 4, 3)) return false;
    var log = Forest.wood(w.logId, Direction.Axis.Y);
    int H = 15 + r.nextInt(8);
    Direction door = Direction.from2DDataValue(r.nextInt(4));
    for (int y = -3; y <= H; y++)
      for (int dx = -4; dx <= 4; dx++)
        for (int dz = -4; dz <= 4; dz++) {
          double d = Math.hypot(dx, dz);
          if (d > 4.45) continue;
          int rim = H - (Math.floorMod((gx + dx) * 31 + (gz + dz) * 17, 5) == 0 ? 3 : Math.floorMod((gx + dx) * 7 + (gz + dz) * 13, 3) == 0 ? 1 : 0);
          if (d > 2.75) {
            if (y <= rim) w.root(gx + dx, gy + y, gz + dz, log);
          } else if (y >= 0) w.air(gx + dx, gy + y, gz + dz);
          else if (d <= 2.75) w.put(gx + dx, gy + y, gz + dz, Wonders.b(y == -1 ? "gloam_peat" : "gloam_loam"));
        }
    // buttress roots: planks of wood flaring out and sinking back into the earth
    int roots = 6 + r.nextInt(3);
    double a0 = r.nextDouble() * Math.PI * 2;
    for (int k = 0; k < roots; k++) {
      double a = a0 + k * Math.PI * 2 / roots + (r.nextDouble() - .5) * .4;
      double rdx = Math.cos(a), rdz = Math.sin(a);
      int len = 4 + r.nextInt(4);
      for (int s = 0; s <= len; s++) {
        double u = (double) s / len;
        int hgt = 1 + (int) Math.round(4 * Math.pow(1 - u, 1.4));
        int x = gx + (int) Math.round(rdx * (4 + s)), z = gz + (int) Math.round(rdz * (4 + s));
        int sy = w.ground(x, z);
        if (sy == Integer.MIN_VALUE) continue;
        for (int y = sy - 2; y < sy + hgt - 1; y++) w.root(x, y, z, log);
        w.root(x, sy + hgt - 1, z, Forest.wood(w.logId, Math.abs(rdx) > Math.abs(rdz) ? Direction.Axis.X : Direction.Axis.Z));
      }
    }
    // the doorway: two wide, three tall, cut through the wall on the door side; a stake and a pike on each side outside
    int lx = door.getAxis() == Direction.Axis.X ? 0 : 1, lz = door.getAxis() == Direction.Axis.X ? 1 : 0;
    for (int k = 2; k <= 5; k++)
      for (int lat = -1; lat <= 0; lat++)
        for (int y = 0; y <= 2; y++) {
          if (y == 2 && lat == -1 && k == 5) continue;
          w.air(gx + door.getStepX() * k + lx * lat, gy + y, gz + door.getStepZ() * k + lz * lat);
        }
    for (int lat : new int[] {-3, 2}) {
      int px = gx + door.getStepX() * 6 + lx * lat, pz = gz + door.getStepZ() * 6 + lz * lat;
      int py = w.ground(px, pz);
      if (py != Integer.MIN_VALUE) w.put(px, py, pz, prop("werewolf_head_pike", door));
    }
    // arrow slits and lamps in the walls
    for (Direction d : Direction.Plane.HORIZONTAL) {
      if (d == door) continue;
      for (int y : new int[] {5, 6, 11, 12}) w.air(gx + d.getStepX() * 3, gy + y, gz + d.getStepZ() * 3);
      w.air(gx + d.getStepX() * 4, gy + 5, gz + d.getStepZ() * 4);
      w.air(gx + d.getStepX() * 4, gy + 6, gz + d.getStepZ() * 4);
    }
    var lamp = Wonders.b("spirit_lamp");
    for (int y : new int[] {3, 9}) {
      w.put(gx + door.getOpposite().getStepX() * 3 + lx, gy + y, gz + door.getOpposite().getStepZ() * 3 + lz, lamp);
      w.put(gx + lx * -3, gy + y, gz + lz * -3, lamp);
    }
    // ground chamber (lateral cells run along lx, lz; the back is the wall opposite the door)
    int fx = door.getStepX(), fz = door.getStepZ();
    Direction back = door.getOpposite();
    Direction latPos = door.getAxis() == Direction.Axis.X ? Direction.SOUTH : Direction.EAST;
    w.put(gx, gy, gz, Wonders.b("bone_campfire").trySetValue(BlockStateProperties.LIT, false));
    int[][] pallet = {{-2, -1}, {-1, 2}, {2, 1}, {1, -2}};
    for (int[] p : pallet) {
      if (door.getAxis() == Direction.Axis.X ? p[1] == 0 || p[1] == -1 : p[0] == 0 || p[0] == -1) continue;
      if (p[0] * lx + p[1] * lz == 2 || p[0] * lx + p[1] * lz == -2) continue;   // the ladder and the shroom stand there
      w.put(gx + p[0], gy, gz + p[1], prop("frost_fur_pallet", Direction.from2DDataValue(r.nextInt(4))));
    }
    int[][] bones = {{2, -2}, {-2, 2}, {0, 2}, {0, -2}, {2, 2}, {-2, -2}};
    for (int[] p : bones) {
      if (Math.hypot(p[0], p[1]) > 2.7) continue;
      if (w.at(gx + p[0], gy, gz + p[1]).isAir()) w.put(gx + p[0], gy, gz + p[1], prop("bone_pile", Direction.from2DDataValue(r.nextInt(4))));
    }
    int bx = gx + back.getStepX() * 2, bz = gz + back.getStepZ() * 2;
    w.put(bx + lx * -1, gy, bz + lz * -1, prop("frost_drying_rack", door));
    w.put(bx + lx, gy, bz + lz, prop("frost_pelt_rack", door));
    w.put(gx + lx * -2, gy, gz + lz * -2, prop("frost_lamp_shroom", door));
    chest(w, l, r, bx, gy, bz, door, "dungeons/werewolf_den_rich");
    // the ladder climbs the wall on the positive side to the watch deck; the deck leaves a hole over it
    int ladX = gx + lx * 2, ladZ = gz + lz * 2;
    var ladder = Blocks.LADDER.defaultBlockState().setValue(LadderBlock.FACING, latPos.getOpposite());
    for (int y = 0; y <= 8; y++) w.put(ladX, gy + y, ladZ, ladder);
    for (int dx = -3; dx <= 3; dx++)
      for (int dz = -3; dz <= 3; dz++) {
        if (Math.hypot(dx, dz) > 2.75) continue;
        if (gx + dx == ladX && gz + dz == ladZ) continue;
        w.put(gx + dx, gy + 7, gz + dz, Wonders.b("ghostwood_planks"));
      }
    // upstairs: bedding, a second chest, a bone pile and a trophy
    w.put(bx, gy + 8, bz, prop("frost_fur_pallet", door));
    chest(w, l, r, gx + lx * -2 - fx, gy + 8, gz + lz * -2 - fz, door, "dungeons/werewolf_den_common");
    w.put(gx + fx * 2 + lx, gy + 8, gz + fz * 2 + lz, prop("bone_pile", door));
    w.put(gx + fx * 2 - lx, gy + 8, gz + fz * 2 - lz, prop("wolf_skull_trophy", back));
    // moss and light round the foot, lichen from the rim
    for (int i = 0; i < 8; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      Wonders.dress(l, new BlockPos(gx + (int) Math.round(Math.cos(a) * 6), gy, gz + (int) Math.round(Math.sin(a) * 6)), Wonders.b(r.nextInt(3) == 0 ? "glow_caps" : "moon_fern"));
    }
    for (int i = 0; i < 7; i++) {
      double a = r.nextDouble() * Math.PI * 2;
      w.vine(gx + (int) Math.round(Math.cos(a) * 4.3), gy + H - 2, gz + (int) Math.round(Math.sin(a) * 4.3), 3 + r.nextInt(7));
    }
    return true;
  }

  // ------------------------------------------------------------------ walkway between two giants
  /** Two giants a bridge apart. At half their height a deck of ghostwood runs from trunk to trunk between rails and lamps, each trunk wears a platform, and a hatch on the far side
   *  of each platform is the head of a hanging vine that climbs to the ground. */
  static boolean walkGiants(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new Forest.W(l, o);
    int cx = (o.getX() & ~15) + 8, cz = (o.getZ() & ~15) + 8;
    boolean alongX = r.nextBoolean();
    int sep = 17 + r.nextInt(3);
    int jit = r.nextInt(3) - 1;
    var p1 = alongX ? new BlockPos(cx - sep / 2, 0, cz + jit) : new BlockPos(cx + jit, 0, cz - sep / 2);
    var p2 = alongX ? new BlockPos(cx - sep / 2 + sep, 0, cz + jit) : new BlockPos(cx + jit, 0, cz - sep / 2 + sep);
    var g1 = Forest.site(l, p1);
    var g2 = Forest.site(l, p2);
    if (g1 == null || g2 == null || Math.abs(g1.getY() - g2.getY()) > 3) return false;
    int h1 = Forest.giant(w, l, g1, r, -1);
    if (h1 < 0) return false;
    int h2 = Forest.giant(w, l, g2, r, -1);
    if (h2 < 0) return true;   // one giant stands; the walkway has no second pillar
    int hb = Math.min(g1.getY(), g2.getY()) + (int) (Math.min(h1, h2) * .5);
    var planks = Wonders.b("ghostwood_planks");
    var fence = Wonders.b("ghostwood_fence");
    var lamp = Wonders.b("spirit_lamp");
    var beam = Forest.wood("ghostwood_log", alongX ? Direction.Axis.Z : Direction.Axis.X);
    List<int[]> posts = new ArrayList<>();
    var ends = new BlockPos[] {g1, g2};
    // platforms round both trunks (the trunk is 4 wide at the foot and narrower above: anything inside 2.5 of the centre is wood or air)
    for (int e = 0; e < 2; e++) {
      var g = ends[e];
      int tx = g.getX(), tz = g.getZ();
      boolean towardsPositive = (e == 0);   // the bridge leaves the platform towards the other trunk
      for (int dx = -5; dx <= 6; dx++)
        for (int dz = -5; dz <= 6; dz++) {
          double ddx = dx - .5, ddz = dz - .5;
          if (Math.abs(ddx) <= 2.1 && Math.abs(ddz) <= 2.1) continue;
          if (Math.max(Math.abs(ddx), Math.abs(ddz)) > 5.1) continue;
          w.put(tx + dx, hb, tz + dz, planks);
          for (int y = hb + 1; y <= hb + 3; y++) if (w.at(tx + dx, y, tz + dz).is(BlockTags.LEAVES)) w.air(tx + dx, y, tz + dz);
          boolean edge = Math.max(Math.abs(ddx), Math.abs(ddz)) > 4.1;
          int along = alongX ? dx : dz, across = alongX ? dz : dx;
          boolean gap = Math.abs(along - (towardsPositive ? 5 : -4)) <= 1 && across >= -1 && across <= 2;   // where the bridge arrives
          boolean hatchSide = Math.abs(along - (towardsPositive ? -4 : 5)) <= 1 && across >= 0 && across <= 1;
          if (edge && !gap && !hatchSide) {
            w.put(tx + dx, hb + 1, tz + dz, fence);
            posts.add(new int[] {tx + dx, hb + 1, tz + dz});
          }
        }
      // the hatch and the climbing vine
      int along = towardsPositive ? -4 : 5;
      int hx = tx + (alongX ? along : 0) + (alongX ? 0 : 0), hz = tz + (alongX ? 0 : along);
      if (!alongX) {
        hx = tx;
        hz = tz + along;
      }
      w.air(hx, hb, hz);
      w.put(hx, hb + 2, hz, planks);
      var vine = Wonders.b("moon_vine");
      for (int y = hb + 1; y > g.getY(); y--) {
        if (!w.in(hx, y, hz)) break;
        var cur = w.at(hx, y, hz);
        if (!cur.isAir() && !cur.is(BlockTags.LEAVES) && !cur.canBeReplaced()) break;
        w.put(hx, y, hz, vine);
      }
    }
    // the deck between the trunks
    int a0 = (alongX ? g1.getX() : g1.getZ()) + 6, a1 = (alongX ? g2.getX() : g2.getZ()) - 5;
    for (int a = a0 - 1; a <= a1 + 1; a++)
      for (int c = -1; c <= 2; c++) {
        int x = alongX ? a : g1.getX() + c, z = alongX ? g1.getZ() + c : a;
        // the second giant's column of ground may be offset by the jitter; the deck follows the first trunk's line and the platforms overlap it
        w.put(x, hb, z, planks);
        for (int y = hb + 1; y <= hb + 3; y++) if (w.at(x, y, z).is(BlockTags.LEAVES)) w.air(x, y, z);
        if (c == -1 || c == 2) {
          w.put(x, hb + 1, z, fence);
          posts.add(new int[] {x, hb + 1, z});
          if ((a - a0) % 5 == 2) w.put(x, hb + 2, z, lamp);
        }
        if ((a - a0) % 4 == 0 && (c == -1 || c == 2)) w.put(x, hb - 1, z, beam);
      }
    // beams under the deck, across its width
    for (int a = a0; a <= a1; a += 4)
      for (int c = 0; c <= 1; c++) w.put(alongX ? a : g1.getX() + c, hb - 1, alongX ? g1.getZ() + c : a, beam);
    joinFences(w, posts);
    return true;
  }

  // ------------------------------------------------------------------ root cave
  /** A mound of roots and earth with a low doorway framed in wood, and a furnished chamber inside: bedding, a hearth, bones, light, a chest, hanging lichen. */
  static boolean rootCave(WorldGenLevel l, BlockPos o, RandomSource r) {
    var g = Forest.site(l, o);
    if (g == null) return false;
    var w = new Forest.W(l, o);
    int gx = g.getX(), gy = g.getY(), gz = g.getZ();
    if (!Forest.firm(w, gx, gy, gz, -6, 6, -6, 6, 5)) return false;
    String bio = Wonders.biome(l, g);
    String top = switch (bio) {
      case "rootfall" -> "root_mat";
      case "fang_thicket" -> "thorn_litter";
      case "moon_pinewood" -> "needle_mat";
      case "mist_grove" -> "mist_turf";
      default -> "elder_litter";
    };
    Direction door = Direction.from2DDataValue(r.nextInt(4));
    var log = Forest.wood(w.logId, Direction.Axis.Y);
    // the mound
    for (int dx = -7; dx <= 7; dx++)
      for (int dz = -7; dz <= 7; dz++) {
        double d2 = (dx * dx + dz * dz) / 46.0;
        if (d2 >= 1) continue;
        int topY = gy + (int) Math.round(5 * (1 - d2)) - 1;
        int sy = w.ground(gx + dx, gz + dz);
        if (sy == Integer.MIN_VALUE) continue;
        for (int y = sy - 1; y <= topY; y++) w.put(gx + dx, y, gz + dz, Wonders.b(y == topY ? top : y == topY - 1 && r.nextInt(3) == 0 ? "gloam_peat" : "gloam_loam"));
        for (int y = Math.max(topY + 1, sy); y <= sy + 6; y++) if (w.at(gx + dx, y, gz + dz).canBeReplaced() || w.at(gx + dx, y, gz + dz).is(BlockTags.LEAVES)) w.air(gx + dx, y, gz + dz);
      }
    // the chamber: an ellipsoid dug down one block, a floor of peat and fur
    for (int dx = -4; dx <= 4; dx++)
      for (int dz = -4; dz <= 4; dz++)
        for (int y = -1; y <= 4; y++) {
          double e = Math.pow(dx / 3.7, 2) + Math.pow((y - .2) / 3.3, 2) + Math.pow(dz / 3.7, 2);
          if (e > 1 && !(y == -1 && Math.hypot(dx, dz) < 3.7)) continue;
          if (y == -1) w.put(gx + dx, gy - 1, gz + dz, Wonders.b(Math.hypot(dx, dz) < 2.2 ? "fur_block" : "gloam_peat"));
          else w.air(gx + dx, gy + y, gz + dz);
        }
    // the tunnel and its frame of logs
    int lx = door.getAxis() == Direction.Axis.X ? 0 : 1, lz = door.getAxis() == Direction.Axis.X ? 1 : 0;
    for (int k = 3; k <= 7; k++)
      for (int lat = -1; lat <= 0; lat++) {
        int x = gx + door.getStepX() * k + lx * lat, z = gz + door.getStepZ() * k + lz * lat;
        for (int y = -1; y <= 3; y++) {
          if (y == -1) w.put(x, gy - 1, z, Wonders.b("gloam_peat"));
          else if (y <= 2) w.air(x, gy + y, z);
        }
      }
    for (int lat : new int[] {-2, 1}) {
      int x = gx + door.getStepX() * 7 + lx * lat, z = gz + door.getStepZ() * 7 + lz * lat;
      for (int y = 0; y <= 2; y++) w.root(x, gy + y, z, log);
    }
    for (int lat = -2; lat <= 1; lat++) w.root(gx + door.getStepX() * 7 + lx * lat, gy + 3, gz + door.getStepZ() * 7 + lz * lat, Forest.wood(w.logId, door.getAxis() == Direction.Axis.X ? Direction.Axis.Z : Direction.Axis.X));
    // furnishing
    w.put(gx, gy, gz, Wonders.b("bone_campfire").trySetValue(BlockStateProperties.LIT, false));
    int[][] bed = {{-2, -1}, {-1, 2}, {2, 1}, {1, -2}};
    for (int[] p : bed) {
      if (door.getAxis() == Direction.Axis.X ? (p[0] * door.getStepX() > 0 && Math.abs(p[1]) < 2) : (p[1] * door.getStepZ() > 0 && Math.abs(p[0]) < 2)) continue;
      w.put(gx + p[0], gy, gz + p[1], prop("frost_fur_pallet", Direction.from2DDataValue(r.nextInt(4))));
    }
    for (int[] p : new int[][] {{-3, 0}, {3, 0}, {0, 3}, {0, -3}, {2, -2}}) {
      if (w.at(gx + p[0], gy, gz + p[1]).isAir() && (door.getStepX() * p[0] + door.getStepZ() * p[1]) < 3) w.put(gx + p[0], gy, gz + p[1], prop("bone_pile", Direction.from2DDataValue(r.nextInt(4))));
    }
    Direction back = door.getOpposite();
    chest(w, l, r, gx + back.getStepX() * 3, gy, gz + back.getStepZ() * 3, door, r.nextInt(3) == 0 ? "dungeons/werewolf_den_rich" : "dungeons/werewolf_den_common");
    w.put(gx + back.getStepX() * 2 + lx * 2, gy, gz + back.getStepZ() * 2 + lz * 2, prop("frost_lamp_shroom", door));
    w.put(gx + back.getStepX() * 2 + lx * -2, gy, gz + back.getStepZ() * 2 + lz * -2, prop("frost_drying_rack", door));
    w.put(gx + lx * 3, gy + 2, gz + lz * 3, Wonders.b("spirit_lamp"));
    w.put(gx + lx * -3, gy + 2, gz + lz * -3, Wonders.b("spirit_lamp"));
    for (int i = 0; i < 6; i++) w.vine(gx + r.nextInt(5) - 2, gy + 3, gz + r.nextInt(5) - 2, 1 + r.nextInt(2));
    // outside: a skull on a post at each side of the door
    for (int lat : new int[] {-3, 2}) {
      int x = gx + door.getStepX() * 8 + lx * lat, z = gz + door.getStepZ() * 8 + lz * lat;
      int sy = w.ground(x, z);
      if (sy != Integer.MIN_VALUE) w.put(x, sy, z, prop("werewolf_head_pike", door));
    }
    return true;
  }

  // ------------------------------------------------------------------ brook
  /** A stream that winds across the window of a chunk, two or three blocks wide, with a pool part of the way and mossy banks. Water stands at the level of the lowest bank nearby and a
   *  wall of peat holds it wherever a bank is lower. */
  static boolean brook(WorldGenLevel l, BlockPos o, RandomSource r) {
    var w = new Forest.W(l, o);
    int cx = (o.getX() & ~15) + 8, cz = (o.getZ() & ~15) + 8;
    double ang = r.nextDouble() * Math.PI * 2;
    double dx = Math.cos(ang), dz = Math.sin(ang);
    double ph = r.nextDouble() * 6.28, amp = 3 + r.nextDouble() * 3, fr = .22 + r.nextDouble() * .12;
    int steps = 40;
    Map<Long, Integer> level = new HashMap<>();
    List<int[]> cells = new ArrayList<>();
    int poolAt = 12 + r.nextInt(14);
    for (int i = 0; i <= steps; i++) {
      double t = i - steps / 2.0;
      double lat = Math.sin(t * fr + ph) * amp;
      double px = cx + dx * t - dz * lat, pz = cz + dz * t + dx * lat;
      double rad = (i >= poolAt - 2 && i <= poolAt + 2) ? 3.2 : 1.35 + .4 * Math.sin(i * .5);
      int ri = (int) Math.ceil(rad);
      for (int ox = -ri; ox <= ri; ox++)
        for (int oz = -ri; oz <= ri; oz++) {
          if (Math.hypot(ox, oz) > rad) continue;
          int x = (int) Math.floor(px) + ox, z = (int) Math.floor(pz) + oz;
          if (!w.in(x, 0, z)) continue;
          long key = ((long) x << 32) ^ (z & 0xffffffffL);
          if (level.containsKey(key)) continue;
          int gy = w.ground(x, z);
          if (gy == Integer.MIN_VALUE) continue;
          level.put(key, gy);
          cells.add(new int[] {x, z, i});
        }
    }
    if (cells.size() < 40) return false;
    // water level of a cell: one below the lowest ground within two cells of it along the stream, so the water never stands above a bank
    Map<Long, Integer> wl = new HashMap<>();
    for (int[] c : cells) {
      int lo = Integer.MAX_VALUE;
      for (int[] d : cells) if (Math.abs(d[2] - c[2]) <= 2 && Math.abs(d[0] - c[0]) <= 3 && Math.abs(d[1] - c[1]) <= 3) lo = Math.min(lo, level.get(((long) d[0] << 32) ^ (d[1] & 0xffffffffL)));
      wl.put(((long) c[0] << 32) ^ (c[1] & 0xffffffffL), lo - 1);
    }
    var water = Blocks.WATER.defaultBlockState();
    for (int[] c : cells) {
      long key = ((long) c[0] << 32) ^ (c[1] & 0xffffffffL);
      int y = wl.get(key);
      int gy = level.get(key);
      for (int yy = y + 1; yy <= gy + 1; yy++) w.air(c[0], yy, c[1]);
      w.put(c[0], y - 1, c[1], Wonders.b(c[2] >= poolAt - 2 && c[2] <= poolAt + 2 ? "gloam_peat" : "gloam_loam"));
      w.put(c[0], y, c[1], water);
      l.scheduleTick(new BlockPos(c[0], y, c[1]), Fluids.WATER, 0);
    }
    // keep the water in: any neighbour that is not water and has no solid block at the water's level gets a wall of peat; the banks get moss
    for (int[] c : cells) {
      long key = ((long) c[0] << 32) ^ (c[1] & 0xffffffffL);
      int y = wl.get(key);
      for (Direction d : Direction.Plane.HORIZONTAL) {
        int nx = c[0] + d.getStepX(), nz = c[1] + d.getStepZ();
        if (wl.containsKey(((long) nx << 32) ^ (nz & 0xffffffffL))) continue;
        var cur = w.at(nx, y, nz);
        if (!cur.isSolid()) {
          for (int yy = y; yy >= y - 1; yy--) if (!w.at(nx, yy, nz).isSolid()) w.put(nx, yy, nz, Wonders.b("gloam_peat"));
        }
        // the bank: moss on the first dry block and a plant now and then
        int bg = w.ground(nx, nz);
        if (bg != Integer.MIN_VALUE && bg - 1 >= y && w.at(nx, bg - 1, nz).isSolid() && r.nextInt(3) != 0) {
          w.put(nx, bg - 1, nz, Wonders.b("deep_moss"));
          if (r.nextInt(3) == 0 && w.at(nx, bg, nz).isAir()) Wonders.dress(l, new BlockPos(nx, bg, nz), Wonders.b(r.nextBoolean() ? "moon_fern" : "wisp_reed"));
        }
      }
    }
    return true;
  }
}
