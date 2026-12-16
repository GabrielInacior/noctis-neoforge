package br.noctis;

import static br.noctis.Hall.*;
import static net.minecraft.world.level.block.Blocks.*;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Half;

/**
 * The werewolf hall: a timber-and-stone rotunda with five naves, one to each Oath, so the whole hall
 * is a five-pointed star. Naves are laid out at 72 degrees; walls, floors and roofs are written by
 * inverse mapping (every world column asks which nave it belongs to, so a turned nave has no holes),
 * and single objects (pillars, pews, the altar) are placed by forward mapping, once each.
 *
 * Coordinates: x and z are relative to the hall origin; a nave has u along its axis from the centre
 * and v across it; y is relative to the hall floor.
 */
final class StarHall {
  static final int R0 = 11;
  static final double RING = 1.6;
  static final int U0 = 12, END = 38, HALF = 5, WALL = 7, SPAN = END + 3;
  static final int N = 5;

  final ServerLevel l;
  final int ox;
  final Site s;
  final int[] lines = Bloodline.linesOf(2);
  final String[] ids = new String[N];
  final double[] cos = new double[N], sin = new double[N];
  final Theme t = theme(2);
  final BlockState floor, accent, base, back, pillar, roof, carpet, brazier, chain, lantern, glow;
  final String lead;

  StarHall(ServerLevel level, int originX) {
    l = level;
    ox = originX;
    s = new Site(level, originX);
    for (int k = 0; k < N; k++) {
      double a = Math.toRadians(-90 + 72 * k);
      cos[k] = Math.cos(a);
      sin[k] = Math.sin(a);
      ids[k] = Bloodline.LINES[lines[k]].id();
    }
    lead = ids[0];
    floor = t.floor().defaultBlockState();
    accent = t.accent().defaultBlockState();
    base = t.base().defaultBlockState();
    back = t.back().defaultBlockState();
    pillar = t.pillar().defaultBlockState();
    roof = DARK_OAK_PLANKS.defaultBlockState();
    carpet = t.carpet().defaultBlockState();
    brazier = with(Flora.block(t.brazier()).defaultBlockState(), "lit", true);
    chain = IRON_CHAIN.defaultBlockState();
    lantern = with(SOUL_LANTERN.defaultBlockState(), "hanging", true);
    glow = with(net.minecraft.world.level.block.Blocks.LIGHT.defaultBlockState(), "level", 13);
  }

  /** Builds the hall once; the caller writes the seal. */
  static void build(ServerLevel l, int ox) {
    for (int cx = (ox - 56) >> 4; cx <= (ox + 56) >> 4; cx++) for (int cz = -4; cz <= 3; cz++) l.getChunk(cx, cz);
    new StarHall(l, ox).run();
  }

  // ------------------------------------------------------------------ geometry

  double u(int k, int x, int z) {
    return x * cos[k] + z * sin[k];
  }

  double v(int k, int x, int z) {
    return -x * sin[k] + z * cos[k];
  }

  /** World cell of a point (u, v) of nave k. */
  int[] at(int k, double u, double v) {
    return new int[] {(int) Math.round(u * cos[k] - v * sin[k]), (int) Math.round(u * sin[k] + v * cos[k])};
  }

  static Direction snap(double dx, double dz) {
    return Math.abs(dx) >= Math.abs(dz) ? (dx > 0 ? Direction.EAST : Direction.WEST) : (dz > 0 ? Direction.SOUTH : Direction.NORTH);
  }

  Direction out(int k) {
    return snap(cos[k], sin[k]);
  }

  Direction in(int k) {
    return out(k).getOpposite();
  }

  /** The side of nave k at v = sign, looking back toward the axis. */
  Direction toAxis(int k, int sign) {
    return snap(sin[k] * sign, -cos[k] * sign);
  }

  void put(int x, int y, int z, BlockState st) {
    s.abs(x, y, z, st);
  }

  void putAt(int k, double u, double v, int y, BlockState st) {
    int[] p = at(k, u, v);
    put(p[0], y, p[1], st);
  }

  static BlockState or(BlockState st, BlockState fallback) {
    return st.isAir() ? fallback : st;
  }

  BlockState own(String id, String kind, BlockState fallback) {
    return piece(id, kind, fallback);
  }

  BlockState optional(String id, String kind) {
    return piece(id, kind, AIR.defaultBlockState());
  }

  static int roofY(int av) {
    return 14 + (WALL - av);
  }

  static int archY(double av) {
    return 11 - (int) (av * av / 6.0);
  }

  // ------------------------------------------------------------------ the five-pointed star on the floor

  static final double[][] STAR = new double[10][2];

  static {
    for (int j = 0; j < 10; j++) {
      double a = Math.toRadians(-90 + 36 * j), r = j % 2 == 0 ? 9.6 : 3.9;
      STAR[j] = new double[] {Math.cos(a) * r, Math.sin(a) * r};
    }
  }

  static boolean inStar(double x, double z) {
    boolean inside = false;
    for (int i = 0, j = STAR.length - 1; i < STAR.length; j = i++) {
      double xi = STAR[i][0], zi = STAR[i][1], xj = STAR[j][0], zj = STAR[j][1];
      if ((zi > z) != (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) inside = !inside;
    }
    return inside;
  }

  // ------------------------------------------------------------------ build

  void run() {
    for (int x = -SPAN; x <= SPAN; x++)
      for (int z = -SPAN; z <= SPAN; z++) {
        double r = Math.hypot(x, z);
        if (r <= R0 + RING) rotunda(x, z, r);
        else {
          for (int k = 0; k < N; k++) {
            double uu = u(k, x, z), vv = v(k, x, z);
            int ui = (int) Math.round(uu), vi = (int) Math.round(vv);
            if (uu > 0 && ui <= END + 1 && Math.abs(vi) <= WALL) {
              nave(k, x, z, ui, vi);
              break;
            }
          }
        }
        underside(x, z, r);
      }
    for (int k = 0; k < N; k++) furnish(k);
    centre();
  }

  /** Floating: the star tapers to a point beneath, like the cross of the other halls. */
  void underside(int x, int z, double r) {
    double e = R0 + 2 - r;
    for (int k = 0; k < N; k++) {
      double uu = u(k, x, z);
      if (uu > 0 && uu < END + 2) e = Math.max(e, Math.min(END + 2 - uu, WALL + 1.5 - Math.abs(v(k, x, z))));
    }
    for (int d = 1; d <= 16 && e >= d * .9; d++) put(x, -1 - d, z, (x + z + d) % 5 == 0 ? accent : base);
  }

  // ------------------------------------------------------------------ the rotunda

  void rotunda(int x, int z, double r) {
    put(x, -1, z, base);
    BlockState ground;
    if (r <= R0) {
      ground = inStar(x, z) ? own(lead, "inlay", accent) : r > R0 - 1.2 || (r > 10 - .6 && r < 10 + .4) ? accent : floor;
      if (r < 2.4) ground = own(lead, "inlay", accent);
    } else ground = accent;
    put(x, 0, z, ground);
    // Nearest nave axis (for the arches) and nearest gap (for the windows).
    int ka = 0;
    double av = 1e9;
    for (int k = 0; k < N; k++)
      if (u(k, x, z) > 0 && Math.abs(v(k, x, z)) < av) {
        av = Math.abs(v(k, x, z));
        ka = k;
      }
    if (r > R0) {
      int top = av <= WALL + .5 ? Math.max(15, roofY((int) Math.round(av))) : 15;
      double phi = Math.toDegrees(Math.atan2(z, x)) + 90;  // 0 at the north axis
      double gap = ((phi % 72) + 72) % 72 - 36;            // -36..36 from the previous axis; 0 is the bisector
      var brick = own(ids[ka], "bricks", back);
      for (int y = 1; y <= top; y++) {
        BlockState b = y == 1 || y == 10 || y == 15 ? accent : brick;
        if (av <= 5.5) {
          int ay = archY(av);
          if (y <= ay) continue;
          if (y == ay + 1) b = accent;
        } else if (av <= 7.5) b = y % 5 == 0 ? accent : pillar;
        else if (Math.abs(gap) <= 10 && y >= 5 && y <= 12) {
          int gapIndex = Math.floorMod((int) Math.floor(phi / 72.0), N);
          b = y == 9 ? glass(lines[gapIndex], 'C') : glass(lines[gapIndex], 'A');
        }
        put(x, y, z, b);
      }
    }
    // A conical timber roof with a smoke vent open to the stars.
    if (r >= 2.7) {
      int yr = 16 + (int) Math.round((R0 + RING - r) * 1.05);
      put(x, yr, z, roof);
      put(x, yr - 1, z, roof);
      for (int k = 0; k < N; k++)
        if (u(k, x, z) > 0 && Math.abs(v(k, x, z)) < .6) put(x, yr - 2, z, pillar);
    }
  }

  // ------------------------------------------------------------------ a nave

  void nave(int k, int x, int z, int ui, int vi) {
    int av = Math.abs(vi), m = ui - U0;
    String id = ids[k];
    var bricks = own(id, "bricks", back);
    var armInlay = own(id, "inlay", accent);
    var clanGlass = own(id, "stained_glass", GLASS.defaultBlockState());
    put(x, -1, z, base);
    boolean aisle = av >= 4;
    put(x, 0, z, av >= 6 ? accent : aisle ? ((ui + vi) % 6 == 0 && av == 5 ? armInlay : bricks) : (ui + vi) % 6 == 0 ? armInlay : floor);
    // Side walls: masonry with windows between the piers.
    if (av >= 6 && ui <= END) {
      int bay = Math.floorMod(m, 4);
      boolean window = (bay == 1 || bay == 2) && ui > U0 + 1 && ui < END - 2;
      for (int y = 1; y <= 13; y++) {
        BlockState b = y == 1 || y == 10 ? accent : bricks;
        if (bay == 0 && y > 1) b = pillar;
        if (window && y >= 6 && y <= 12) b = y == 9 && bay == 1 ? glass(lines[k], 'C') : clanGlass;
        put(x, y, z, b);
      }
    }
    // The end wall: a gable with the great window, lit from behind.
    if (ui >= END) {
      int top = roofY(av);
      for (int y = 1; y <= top; y++) put(x, y, z, ui == END + 1 ? back : bricks);
      if (ui == END && av <= 4) {
        char[][] mural = mural(lines[k]);
        for (int row = 0; row < 13; row++) {
          char c = mural[row][vi + 4];
          if (c == '.') continue;
          int y = 6 + (12 - row);
          put(x, y, z, glass(lines[k], c));
        }
      }
      if (ui == END + 1 && av <= 4) {
        char[][] mural = mural(lines[k]);
        for (int row = 0; row < 13; row++) {
          char c = mural[row][vi + 4];
          if (c != '.') put(x, 6 + (12 - row), z, backing(lines[k], c));
        }
      }
    }
    // The roof: timber over a stone gable, with trusses showing inside.
    int ry = roofY(av);
    if (ui <= END + 1) {
      put(x, ry, z, av == 0 ? pillar : roof);
      put(x, ry - 1, z, roof);
      if (Math.floorMod(m, 4) == 0 && ui < END - 1) put(x, ry - 2, z, pillar);
    }
    if (Math.floorMod(m, 4) == 0 && av <= HALF && ui < END - 1) put(x, 13, z, with(pillar, "axis", Direction.Axis.X));
    // Runner, dais and altar steps.
    int d0 = END - 8;
    if (av <= 1 && ui >= U0 - 2 && ui < d0) put(x, 1, z, carpet);
    if (ui >= d0 && ui < END && av <= HALF) put(x, 1, z, ui == d0 ? accent : floor);
    if (ui >= d0 + 2 && ui < END && av <= HALF - 1) put(x, 2, z, ui == d0 + 2 ? accent : floor);
    if (ui >= END - 5 && ui < END && av <= 3) put(x, 3, z, ui == END - 5 || av == 3 ? accent : armInlay);
  }

  // ------------------------------------------------------------------ single objects of a nave

  void furnish(int k) {
    String id = ids[k];
    int line = lines[k];
    var shaft = own(id, "pillar", pillar);
    var plinth = own(id, "plinth", pillar);
    var capital = own(id, "capital", accent);
    var corbel = own(id, "corbel", accent);
    // Colonnade: plinth, shaft, capital and corbel under the trusses.
    for (int u = U0 + 2; u <= END - 5; u += 4)
      for (int side : new int[] {-4, 4}) {
        putAt(k, u, side, 1, plinth);
        for (int y = 2; y <= 10; y++) putAt(k, u, side, y, shaft);
        putAt(k, u, side, 11, capital);
        putAt(k, u, side, 12, corbel);
        int sign = side > 0 ? 1 : -1;
        putAt(k, u, side + sign, 5, with(piece(id, "sconce", LANTERN.defaultBlockState()), "facing", toAxis(k, sign)));
      }
    // Banners on the inner wall face, between the piers.
    for (int u = U0 + 3; u <= END - 6; u += 4)
      for (int sign : new int[] {-1, 1})
        putAt(k, u, sign * 6, 7, with(Flora.block(id + "_banner").defaultBlockState(), "facing", toAxis(k, sign)));
    // Chandeliers hang on chains from the ridge.
    for (int u = U0 + 4; u <= END - 6; u += 4) {
      for (int y = 10; y <= 19; y++) putAt(k, u, 0, y, chain);
      putAt(k, u, 0, 9, Flora.block(id + "_grand_chandelier").defaultBlockState());
      putAt(k, u, 0, 4, glow);
    }
    // Pews face the altar; furniture and votives stand in the aisles.
    for (int u = U0 + 3; u <= END - 10; u += 3) {
      var facing = out(k);
      putAt(k, u, -3, 1, with(piece(id, "pew_left", floor), "facing", facing));
      putAt(k, u, -2, 1, with(piece(id, "pew_middle", floor), "facing", facing));
      putAt(k, u, 2, 1, with(piece(id, "pew_middle", floor), "facing", facing));
      putAt(k, u, 3, 1, with(piece(id, "pew_right", floor), "facing", facing));
    }
    String[] pieces = {"armchair", "desk", "hutch", "armchair", "settle"};
    int n = 0;
    for (int u = U0 + 3; u <= END - 11; u += 3, n++)
      for (int sign : new int[] {-1, 1}) {
        putAt(k, u, sign * 5, 1, with(optional(id, pieces[(n + (sign > 0 ? 1 : 0)) % pieces.length]), "facing", toAxis(k, sign)));
        if (n % 2 == 0) putAt(k, u + 1, sign * 5, 1, with(piece(id, "votives", CANDLE.defaultBlockState()), "facing", toAxis(k, sign)));
        putAt(k, u, sign * 6, 5, with(optional(id, "crest"), "facing", toAxis(k, sign)));
      }
    // The apse: the altar, braziers, votives and the manifestation of the clan's elder behind it.
    int d0 = END - 8;
    putAt(k, d0 + 3, 0, 3, with(Flora.block(id + "_oath_altar").defaultBlockState(), "facing", in(k)));
    for (int side : new int[] {-3, 3}) {
      putAt(k, d0 + 3, side, 3, brazier);
      putAt(k, d0 + 4, side * 2 / 3 * 2, 3, with(piece(id, "votives", CANDLE.defaultBlockState()), "facing", in(k)));
    }
    int[] m = at(k, END - 3, 0);
    float yaw = (float) Math.toDegrees(Math.atan2(cos[k], -sin[k]));
    manifest(l, ox + m[0] + .5, FLOOR + 4, m[1] + .5, line, yaw);
    // The cross and pinnacles that crown the gable.
    putAt(k, END, 0, roofY(0) + 1, piece(id, "roof_cross", accent));
    for (int sign : new int[] {-1, 1}) putAt(k, END, sign * WALL, roofY(WALL) + 1, piece(id, "pinnacle", accent));
  }

  // ------------------------------------------------------------------ the crossing's own objects

  void centre() {
    // A beam across the smoke vent carries the lead clan's great chandelier.
    for (int zz = -3; zz <= 3; zz++) put(0, 27, zz, with(pillar, "axis", Direction.Axis.Z));
    for (int y = 19; y <= 26; y++) put(0, y, 0, chain);
    put(0, 18, 0, Flora.block(lead + "_grand_chandelier").defaultBlockState());
    put(0, 4, 0, glow);
    // Five hearth lanterns on chains, one on every axis.
    for (int k = 0; k < N; k++) {
      int[] p = at(k, 6, 0);
      int yr = 16 + (int) Math.round((R0 + RING - 6) * 1.05);
      for (int y = 14; y < yr - 2; y++) put(p[0], y, p[1], chain);
      put(p[0], 13, p[1], lantern);
      int[] b = at(k, 3.6, 0);
      put(b[0], 1, b[1], brazier);
    }
    // The way out: the return stone between two braziers, in the rotunda's corner.
    put(5, 1, 5, Flora.block("hall_return_stone").defaultBlockState());
    put(4, 1, 5, brazier);
    put(6, 1, 5, brazier);
  }
}
