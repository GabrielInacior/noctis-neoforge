package br.noctis;

import static br.noctis.Hall.*;
import static net.minecraft.world.level.block.Blocks.*;

import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Half;

/** Additive retrofit for the original four altar locations. Coordinates are local to the hall. */
final class OathVault {
  final Site s;
  final int pact;
  final boolean wolf, hunter;
  final BlockState wall, rib, roof, trim, light, stair, floor, post;
  final String kit;

  static BlockState of(Block b) {
    return b.defaultBlockState();
  }

  OathVault(Site site, int path) {
    s = site;
    pact = path;
    wolf = path == 2;
    hunter = path == 3;
    kit = wolf ? "frost" : hunter ? "dawn" : "vesper";
    wall = of(wolf ? STONE_BRICKS : hunter ? CALCITE : DEEPSLATE_BRICKS);
    rib = of(wolf ? STRIPPED_SPRUCE_LOG : hunter ? POLISHED_TUFF : POLISHED_BLACKSTONE_BRICKS);
    roof = of(wolf ? DARK_PRISMARINE : hunter ? WAXED_CUT_COPPER : CRIMSON_PLANKS);
    trim = of(wolf ? POLISHED_ANDESITE : hunter ? SMOOTH_QUARTZ : CHISELED_TUFF_BRICKS);
    light = of(wolf ? SEA_LANTERN : OCHRE_FROGLIGHT);
    stair = of(wolf ? SPRUCE_STAIRS : hunter ? QUARTZ_STAIRS : POLISHED_BLACKSTONE_BRICK_STAIRS);
    floor = of(theme(path).floor());
    post = piece(kit, "pillar", rib);
  }

  BlockState step(Direction d, boolean upper) {
    return with(with(stair, "facing", d), "half", upper ? Half.TOP : Half.BOTTOM);
  }

  void build() {
    for (int k = 0; k < 4; k++) nave(k);
    crossing();
    // Carry the pendant chains out to the lantern ribs.
    for(int axis=0;axis<4;axis++){
      for(int j=0;j<6;j++){
        s.put(axis,5,j,19,rib);
        s.put(axis,5,-j,19,rib);
      }
    }
    // Broken octagonal corona above the crossing, with eight lit pendants.
    for (int x = -5; x <= 5; x++)
      for (int z = -5; z <= 5; z++) {
        int a = Math.abs(x), b = Math.abs(z);
        if (Math.max(a, b) < 5 && a + b != 7 || a + b > 7) continue;
        boolean vertex = a == 0 || b == 0 || a == 4 && b == 3;
        s.abs(x, 11, z, vertex ? light : rib);
        if (vertex) {
          for (int y = 12; y <= 19; y++) s.abs(x, y, z, of(IRON_CHAIN));
          s.abs(x, 10, z, of(IRON_CHAIN));
          s.abs(x, 9, z, with(of(wolf ? SOUL_LANTERN : LANTERN), "hanging", true));
        }
      }
    // Accessible way out, with a lit arch visible from spawn.
    for (int x = 4; x <= 6; x++) {
      for (int y = 1; y <= 4; y++) s.abs(x, y, 6, y == 4 ? trim : x == 5 ? rib : post);
      s.abs(x, 5, 6, x == 5 ? light : step(x == 4 ? Direction.EAST : Direction.WEST, false));
    }
  }

  void nave(int k) {
    String id = Bloodline.LINES[(pact - 1) * 4 + k].id();
    var grain = piece(id, "bricks", wall);
    var art =
        Flora.block(
            wolf
                ? "frost_moon"
                : hunter ? "dawn_sun" : k % 2 == 0 ? "vesper_chalice" : "vesper_moon");
    for (int u = 8; u <= 28; u++) {
      boolean bay = (u - 8) % 5 == 0;
      for (int v = -9; v <= 9; v++) {
        int a = Math.abs(v), sign = v < 0 ? -1 : 1;
        Direction inside = s.toAxis(k, sign);
        int y = wolf ? 24 - a : hunter ? 20 - (a * a / 12) : 29 - a * 2;
        if (a <= 6) {
          // Remove the former flat beams, retaining the chandelier drops.
          for (int h = 13; h <= 15; h++) s.put(k, u, v, h, of(AIR));
          if (a == 0 && u % 4 == 0 && u >= 12 && u <= 20)
            for (int h = 13; h < y; h++) s.put(k, u, v, h, of(IRON_CHAIN));
          if (bay || u == 27) {
            int rise = wolf ? 18 - a : hunter ? 16 - a * a / 6 : 21 - 2 * a;
            for (int j = rise; j < y; j++)
              s.put(
                  k,
                  u,
                  v,
                  j,
                  j == rise && a > 0
                      ? step(inside.getOpposite(), true)
                      : j == rise + 1 ? trim : rib);
          }
        }
        if (a == 7) {
          for (int h = 1; h <= Math.max(15, y); h++)
            s.put(
                k, u, v, h, h == 2 || h == 10 || h == 15 ? trim : h < 3 ? rib : bay ? grain : wall);
        }
        if (a <= 7 && u == 28) {
          int end = 30 - a * 2;
          for (int h = Math.max(19, y + 1); h <= end + 1; h++) s.put(k, u, v, h, of(AIR));
          for (int h = end + 1; h <= y; h++) s.put(k, u, v, h, wall);
          s.put(k, u, v, y, rib);
          if (a == 0) s.put(k, u, v, y + 1, piece(kit, wolf ? "pinnacle" : "roof_cross", trim));
          continue;
        }
        if (a == 9 && !bay) continue;
        s.put(k, u, v, y, bay || a == 0 ? rib : roof);
        if (!wolf && !hunter) s.put(k, u, v, y + 1, bay ? trim : of(NETHER_BRICKS));
        if (a > 0)
          s.put(
              k,
              u,
              v,
              y + (wolf || hunter ? 1 : 2),
              with(
                  of(
                      wolf
                          ? DARK_PRISMARINE_STAIRS
                          : hunter ? WAXED_CUT_COPPER_STAIRS : DEEPSLATE_TILE_STAIRS),
                  "facing",
                  inside));
        if (a == 0 && bay)
          s.put(k, u, v, y + 1, piece(kit, wolf ? "pinnacle" : "roof_cross", trim));
      }
      for (int sign : new int[] {-1, 1}) {
        Direction face = s.toAxis(k, sign);
        if (bay) {
          for (int y = 1; y <= 15; y++) {
            s.put(k, u, sign * 6, y, y == 1 || y == 10 || y == 14 ? trim : rib);
            s.put(k, u, sign * 8, y, y == 2 || y == 10 ? trim : rib);
          }
          for (int j = 0; j <= 3; j++) {
            int h = 10 - j * 2;
            s.put(k, u, sign * (9 + j), h, rib);
            s.put(k, u, sign * (9 + j), h + 1, step(face, false));
          }
          for (int h = -2; h <= 6; h++) s.put(k, u, sign * 12, h, h == 5 ? light : wall);
          s.put(k, u, sign * 12, 7, piece(kit, "pinnacle", trim));
        }
        if ((u - 8) % 4 == 2) {
          for (int h = 1; h <= 12; h++)
            s.put(k, u, sign * 4, h, h == 1 || h == 11 ? trim : wolf ? rib : post);
          for (int j = 0; j < 4; j++) {
            int h = wolf ? 10 + j : hunter ? 11 + j / 2 : 10 + j * 2;
            s.put(k, u, sign * (4 - j), h, step(face.getOpposite(), true));
            for (int dy = 1; dy <= (hunter ? 1 : 2); dy++) s.put(k, u, sign * (4 - j), h + dy, rib);
          }
        }
        if (u >= 10 && u <= 24 && (u - 10) % 5 == 0) {
          for (int j = -1; j <= 1; j++) {
            for (int h = 4; h <= 8; h++) {
              var state =
                  art.defaultBlockState()
                      .setValue(Lancet.PART, (h - 4) * 3 + 1 - (k == 0 || k == 3 ? j : -j));
              for (var d : Direction.Plane.HORIZONTAL)
                state = with(state, d.getName(), d.getAxis() != face.getAxis());
              s.put(k, u + j, sign * 7, h, state);
            }
            s.put(k, u + j, sign * 7, 3, trim);
            s.put(k, u + j, sign * 7, 9, j == 0 ? light : rib);
          }
        }
      }
    }
    // Transverse steps must leave the altar face and its two approach blocks clear.
    for (int v = -4; v <= 4; v++)
      for (int j = 0; j <= 1; j++) {
        s.put(k, 20 + 2 * j, v, 1 + j, step(s.toCrossing(k).getOpposite(), false));
        s.put(k, 20 + 2 * j, v, 2 + j, of(AIR));
      }
    for (int side : new int[] {-1, 1}) {
      for (int h = 1; h < 19; h++) s.put(k, 27, side * 5, h, h % 5 == 0 ? trim : rib);
      for (int j = 0; j < 6; j++) {
        s.put(k, 27, side * (5 - j), 18 + j, trim);
        s.put(k, 27, side * (5 - j), 19 + j, rib);
      }
    }
    for (int v = -5; v <= 5; v++) {
      int a = Math.abs(v);
      for (int y = 1; y <= 11; y++) s.put(k, 8, v, y, of(AIR));
      if (a == 5) for (int y = 1; y <= 12; y++) s.put(k, 8, v, y, y == 1 || y == 11 ? trim : post);
      if (a == 4) {
        s.put(k, 8, v, 2, light);
        s.put(k, 8, v, 3, piece(kit, "brazier", trim));
        s.put(k, 8, v, 1, rib);
      }
    }
    // Furnish the sides according to the pact.
    for (int side : new int[] {-1, 1})
      for (int u : new int[] {11, 14, 17}) {
        for (int v : new int[] {2, 3}) {
          var seat =
              wolf
                  ? of(SPRUCE_STAIRS)
                  : piece(kit, v == 2 ? "pew_middle" : side < 0 ? "pew_left" : "pew_right", rib);
          s.put(
              k,
              u,
              v * side,
              1,
              with(
                  seat,
                  "facing",
                  wolf ? s.toAxis(k, side).getOpposite() : s.toCrossing(k).getOpposite()));
        }
      }
    for (int u = 8; u <= 19; u++)
      for (int v = -1; v <= 1; v++)
        s.put(k, u, v, 1, of(wolf ? GRAY_CARPET : hunter ? BLUE_CARPET : RED_CARPET));
  }

  void crossing() {
    // Octagonal drum. The lodge has an open smoke vent, the order a copper dome,
    // the vampire court a tall lantern with a ribbed spire.
    for (int x = -10; x <= 10; x++)
      for (int z = -10; z <= 10; z++) {
        int a = Math.abs(x), b = Math.abs(z), d = Math.max(a, b);
        int r = Math.max(d, (a + b + 1) * 5 / 7);
        boolean spoke = x == 0 || z == 0 || a == b;
        if (d <= 7) {
          double radius = Math.hypot(x, z);
          boolean jewel = spoke && Math.abs(radius - 4) < .45;
          var stone = wolf ? of(BLUE_ICE) : hunter ? of(WAXED_CUT_COPPER) : of(RED_NETHER_BRICKS);
          s.abs(
              x,
              0,
              z,
              radius < 1
                  ? piece(kit, "inlay", trim)
                  : jewel
                      ? light
                      : Math.abs(radius - 4) < .5
                          ? trim
                          : Math.abs(radius - 3) < .5 || spoke && radius < 5 ? stone : floor);
          s.abs(x, 19, z, of(AIR));
        }
        if (r > 10) continue;
        if (r == 10) {
          for (int y = 21; y <= (wolf ? 24 : hunter ? 27 : 32); y++)
            s.abs(
                x,
                y,
                z,
                y % 5 == 1
                    ? trim
                    : spoke || ((x + z) & 3) == 0
                        ? rib
                        : of(
                            wolf
                                ? CYAN_STAINED_GLASS
                                : hunter ? YELLOW_STAINED_GLASS : RED_STAINED_GLASS));
        }
        if (wolf && r < 3) continue;
        int h =
            wolf
                ? 34 - r
                : hunter ? 27 + (int) Math.round(Math.sqrt(100 - r * r)) : 32 + 2 * (10 - r);
        int bottom = wolf ? 24 : hunter ? 27 : 32;
        for (int y = h - (wolf ? 0 : 1); y <= h; y++) s.abs(x, y, z, spoke ? trim : roof);
        if (r == 3 && wolf) s.abs(x, h + 1, z, rib);
        if (spoke && r == 9) s.abs(x, bottom + 1, z, light);
      }
    for (int y = 13; y <= (wolf ? 25 : hunter ? 36 : 31); y++) s.abs(0, y, 0, of(IRON_CHAIN));
    for (int j = -7; j <= 7; j++) {
      for (int axis = 0; axis < 2; axis++) {
        int x = axis == 0 ? j : 0, z = axis == 0 ? 0 : j;
        int h = 25 - Math.abs(j);
        s.abs(x, h, z, rib);
        s.abs(x, h + 1, z, trim);
      }
    }
    for (int k = 0; k < 4; k++)
      for (int side : new int[] {-1, 1}) {
        for (int j = 0; j <= 7; j++) {
          int y =
              wolf ? 11 + j : hunter ? 12 + (int) Math.sqrt(49 - (7 - j) * (7 - j)) : 11 + j * 2;
          int v = side * (7 - j);
          for (int h = y; h <= Math.max(22, y + 1); h++) s.put(k, 7, v, h, h == y ? trim : rib);
          if (j > 0) s.put(k, 7, v, y - 1, step(s.toAxis(k, side).getOpposite(), true));
          if (j == 2) {
            for (int h = 8; h < y - 1; h++) s.put(k, 7, v, h, of(IRON_CHAIN));
            s.put(k, 7, v, 7, with(of(wolf ? SOUL_LANTERN : LANTERN), "hanging", true));
          }
        }
        for (int y = 1; y <= 12; y++) {
          s.put(k, 7, side * 7, y, y == 1 || y == 10 ? trim : rib);
          s.put(k, 7, side * 6, y, y == 1 || y == 10 ? trim : post);
        }
        for (int j = 0; j < 4; j++) {
          s.put(k, 6, side * (6 - j), 10 + j, rib);
          s.put(k, 6, side * (6 - j), 11 + j, trim);
        }
        if (wolf) {
          for (int j = 0; j < 5; j++) {
            s.put(k, 6, side * (6 - j), 4 + j, of(BONE_BLOCK));
            if (j % 2 == 0) s.put(k, 6, side * (6 - j), 5 + j,
                with(of(QUARTZ_STAIRS),"facing",s.toAxis(k,side).getOpposite()));
          }
          for (int h = 1; h <= 3; h++) s.put(k, 6, side * 6, h, of(SPRUCE_LOG));
        } else if (hunter) {
          for (int h = 1; h <= 10; h++)
            s.put(k, 6, side * 6, h, h == 3 || h == 9 ? of(WAXED_COPPER_BLOCK) : of(QUARTZ_PILLAR));
          s.put(k, 6, side * 5, 4, with(of(LANTERN), "hanging", true));
          s.put(k, 6, side * 5, 5, of(IRON_BARS));
        } else {
          for (int h = 1; h <= 10; h++) s.put(k, 6, side * 6, h, h == 2 || h == 9 ? trim : post);
          s.put(k, 6, side * 5, 4, with(piece(kit, "sconce", light), "facing", s.toAxis(k, side)));
        }
      }
  }
}
