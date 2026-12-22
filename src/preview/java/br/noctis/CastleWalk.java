package br.noctis;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

/**
 * Preview scene {@code castlewalk} (never shipped): finds the first naturally generated start of a structure (NOCTIS_WALK_ID, default
 * crimson_castle) within NOCTIS_SCAN_R chunks, generates its chunks, and photographs it from a list of waypoints given in the template's own
 * coordinates (NOCTIS_WAYPOINTS, a text file, one "name x y z yaw pitch" per line; tools/castle_walk.py writes it). The start piece's position
 * and rotation carry the template frame into the world. Files: run/screenshots/showcase_castlewalk_{name}.png
 */
final class CastleWalk {
  private CastleWalk() {}

  record View(String name, double x, double y, double z, float yaw, float pitch) {}

  static volatile boolean done;
  static final List<View> VIEWS = Collections.synchronizedList(new ArrayList<>());
  static int t0 = -1;
  /** NOCTIS_WALK_LIGHT=1: night vision and conduit power on the camera, so a drowned interior is readable. */
  static final boolean LIGHT = GenScan.env("NOCTIS_WALK_LIGHT", "").equals("1");
  /** NOCTIS_DRY_TICKS: keep the world running this many ticks after the last view. NOCTIS_DRY_PROBE="x1 y1 z1 x2 y2 z2; ...": template boxes whose fluid cells are counted (placed template mode, origin 0,-60,0). */
  static final int DRY_TICKS = Integer.parseInt(GenScan.env("NOCTIS_DRY_TICKS", "0"));
  static final int[][] DRY_BOX = dryBox();

  static int[][] dryBox() {
    String v = GenScan.env("NOCTIS_DRY_PROBE", "");
    if (v.isEmpty()) return null;
    String[] boxes = v.split(";");
    int[][] res = new int[boxes.length][6];
    int[] base = {0, -60, 0};
    for (int j = 0; j < boxes.length; j++) {
      String[] f = boxes[j].trim().split("\\s+");
      for (int i = 0; i < 6; i++) res[j][i] = Integer.parseInt(f[i]) + base[i % 3];
    }
    return res;
  }
  static volatile ServerLevel TARGET;

  /** Opens the written book of the lectern nearest to the camera (within 4 cells) in the vanilla book screen (preview only). The client's lectern has no book data (a reader gets it
   *  from the menu), so the stack is read from the integrated server's block entity and the screen is opened on the client thread. */
  static void openBook(Minecraft mc, View v) {
    var srv = mc.getSingleplayerServer();
    if (srv == null) return;
    srv.execute(() -> {
      var lv = TARGET != null ? TARGET : srv.overworld();
      BlockPos base = BlockPos.containing(v.x(), v.y(), v.z());
      BlockPos best = null;
      double bd = 1e9;
      for (BlockPos p : BlockPos.betweenClosed(base.offset(-4, -3, -4), base.offset(4, 3, 4))) {
        if (lv.getBlockEntity(p) instanceof net.minecraft.world.level.block.entity.LecternBlockEntity le && le.hasBook()) {
          double d = p.distSqr(base);
          if (d < bd) { bd = d; best = p.immutable(); }
        }
      }
      if (best == null) { System.out.println("NOCTIS BOOK none near " + v.name()); return; }
      var stack = ((net.minecraft.world.level.block.entity.LecternBlockEntity) lv.getBlockEntity(best)).getBook().copy();
      final BlockPos at = best;
      mc.execute(() -> {
        var acc = net.minecraft.client.gui.screens.inventory.BookViewScreen.BookAccess.fromItem(stack);
        if (acc == null) { System.out.println("NOCTIS BOOK not a book " + v.name()); return; }
        mc.setScreen(new net.minecraft.client.gui.screens.inventory.BookViewScreen(acc));
        System.out.println("NOCTIS BOOK " + v.name() + " pages=" + acc.getPageCount() + " at " + at.getX() + "," + at.getY() + "," + at.getZ()
            + " name=[" + stack.getHoverName().getString() + "] lang=" + mc.options.languageCode + " lore=" + stack.getOrDefault(net.minecraft.core.component.DataComponents.LORE, net.minecraft.world.item.component.ItemLore.EMPTY).lines().stream().map(net.minecraft.network.chat.Component::getString).toList()
            + " title=[" + stack.getOrDefault(net.minecraft.core.component.DataComponents.WRITTEN_BOOK_CONTENT, net.minecraft.world.item.component.WrittenBookContent.EMPTY).title().raw() + "]");
      });
    });
  }

  static void turnPage(Minecraft mc, View v) {
    int page = 2;
    var m = java.util.regex.Pattern.compile("_p(\\d+)$").matcher(v.name());
    if (m.find()) page = Integer.parseInt(m.group(1));
    if (mc.screen instanceof net.minecraft.client.gui.screens.inventory.BookViewScreen bv) bv.setPage(page - 1);
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (time == 20) {
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.SPECTATOR);
        if (LIGHT) {
          p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 1000000, 0, false, false));
          p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.CONDUIT_POWER, 1000000, 0, false, false));
        }
        try {
          prepare(p);
        } catch (Throwable t) {
          t.printStackTrace();
        }
        done = true;
      });
    }
    if (done && t0 < 0) t0 = time;
    if (t0 >= 0) {
      int k = (time - t0) / 90, ph = (time - t0) % 90;
      if (DRY_BOX != null && time % 200 == 0)                           // NOCTIS_DRY_PROBE: count the fluid cells in each box every 10 seconds of server time
        Showcase.run(mc, p -> {
          var lv = TARGET != null ? TARGET : (ServerLevel) p.level();
          var mp = new BlockPos.MutableBlockPos();
          StringBuilder sb = new StringBuilder("NOCTIS DRY t=" + (time - t0));
          for (int[] bx : DRY_BOX) {
            int n = 0;
            for (int x = bx[0]; x <= bx[3]; x++)
              for (int y = bx[1]; y <= bx[4]; y++)
                for (int z = bx[2]; z <= bx[5]; z++) {
                  mp.set(x, y, z);
                  if (!lv.getFluidState(mp).isEmpty()) n++;
                }
            sb.append(" fluid_cells=").append(n);
          }
          System.out.println(sb);
        });
      if (k >= VIEWS.size()) {
        if (time - t0 > VIEWS.size() * 90 + 10 + DRY_TICKS) mc.stop();
        return;
      }
      var v = VIEWS.get(k);
      if (ph == 0)
        Showcase.run(mc, p -> {
          p.getAbilities().flying = true;
          p.onUpdateAbilities();
          p.teleportTo(TARGET != null ? TARGET : (ServerLevel) p.level(), v.x(), v.y(), v.z(), Set.of(), v.yaw(), v.pitch(), true);
        });
      if (v.name().startsWith("book_") && ph == 40) openBook(mc, v);                  // a view named book_*: the lectern within four cells is opened, so the page is photographed as a reader sees it
      if (v.name().startsWith("book_") && ph == 55) turnPage(mc, v);                  // page N of a view named book_<x>_pN (default 2: the first entries; page 1 is the title page)
      if (ph == 75) Showcase.shot(mc, "castlewalk_" + v.name());
      if (v.name().startsWith("book_") && ph == 88) mc.setScreen(null);
    }
  }

  /**
   * NOCTIS_NATURAL_PROBE=1: what natural generation did to a single-template structure. Prints "NOCTIS PROBE id": the template's explicit air cells (rooms) and how many of
   * them are solid (buried) or fluid (flooded) in the world, the lower doors of the building with the terrain surface two cells in front of each (dy = surface - door floor:
   * 0 is level with the ground; above 1 the door is sunk; below -2 it is hung over a drop), and the surface relief round the footprint.
   */
  static void probe(ServerLevel level, String id, PoolElementStructurePiece pe, net.minecraft.world.level.levelgen.structure.BoundingBox bb, net.minecraft.world.level.levelgen.structure.BoundingBox whole) {
    var tpl = level.getStructureManager().get(net.minecraft.resources.Identifier.parse("noctis:" + id)).orElse(null);
    if (tpl == null) {
      System.out.println("NOCTIS PROBE " + id + " no single template");
      return;
    }
    var settings = new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setRotation(pe.getRotation()).setMirror(Mirror.NONE);
    var airs = tpl.filterBlocks(pe.getPosition(), settings, net.minecraft.world.level.block.Blocks.AIR);
    var fb = tpl.getBoundingBox(settings, pe.getPosition());
    for (int x = (fb.minX() >> 4) - 1; x <= (fb.maxX() >> 4) + 1; x++)           // the ring of chunks round the footprint, so the surface heights below are real terrain
      for (int z = (fb.minZ() >> 4) - 1; z <= (fb.maxZ() >> 4) + 1; z++) level.getChunk(x, z, ChunkStatus.FULL);
    int buried = 0, flooded = 0;
    StringBuilder buriedList = new StringBuilder();
    int[] byBand = new int[4];                                                  // buried air by height above the piece origin: <4, 4..11, 12..23, 24+
    for (var info : airs) {
      var st = level.getBlockState(info.pos());
      if (!level.getFluidState(info.pos()).isEmpty()) flooded++;
      else if (!st.isAir() && st.isSolidRender()) {
        buried++;
        if (buried <= 6) buriedList.append(" [").append(info.pos().getX() - pe.getPosition().getX()).append(',').append(info.pos().getY() - pe.getPosition().getY()).append(',')
            .append(info.pos().getZ() - pe.getPosition().getZ()).append(' ').append(st.getBlock().getDescriptionId().replace("block.", "")).append(']');
        int h = info.pos().getY() - pe.getPosition().getY();
        byBand[h < 4 ? 0 : h < 12 ? 1 : h < 24 ? 2 : 3]++;
      }
    }
    StringBuilder doors = new StringBuilder();
    int nd = 0, sunk = 0, hung = 0;
    var mp = new BlockPos.MutableBlockPos();
    int base = pe.getPosition().getY();
    double cx = (fb.minX() + fb.maxX()) / 2.0, cz = (fb.minZ() + fb.maxZ()) / 2.0;
    for (int x = fb.minX(); x <= fb.maxX(); x++)
      for (int z = fb.minZ(); z <= fb.maxZ(); z++)
        for (int y = base - 2; y <= base + 6; y++) {
          mp.set(x, y, z);
          var st = level.getBlockState(mp);
          if (!st.is(net.minecraft.tags.BlockTags.DOORS) || st.getValue(net.minecraft.world.level.block.DoorBlock.HALF) != net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER) continue;
          var dir = st.getValue(net.minecraft.world.level.block.DoorBlock.FACING);
          int sg = ((x + dir.getStepX() - cx) * dir.getStepX() + (z + dir.getStepZ() - cz) * dir.getStepZ()) >= 0 ? 1 : -1;      // the side of the door that faces away from the centre
          int fx = x + dir.getStepX() * 3 * sg, fz = z + dir.getStepZ() * 3 * sg;
          if (fx >= fb.minX() + 1 && fx <= fb.maxX() - 1 && fz >= fb.minZ() + 1 && fz <= fb.maxZ() - 1) continue;         // not an outer door: three cells out is still inside the footprint
          int dy = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.OCEAN_FLOOR_WG, fx, fz) - y;
          nd++;
          if (dy > 1) sunk++;
          if (dy < -2) hung++;
          if (nd <= 10) doors.append(" [").append(x - fb.minX()).append(',').append(y - base).append(',').append(z - fb.minZ()).append(" dy=").append(dy).append(']');
        }
    // openings in the outer wall at ground level: a two-high passable gap on the footprint's edge, solid above one of its tangent neighbours, passable one cell inward and solid
    // underfoot; the surface three cells out is compared with the floor (dy as for doors). An arch or a gate counts like a door.
    int no = 0, osunk = 0, ohung = 0, olevel = 0;
    StringBuilder ops = new StringBuilder();
    java.util.TreeMap<Integer, Integer> dyHist = new java.util.TreeMap<>();
    for (int x = fb.minX(); x <= fb.maxX(); x++)
      for (int z = fb.minZ(); z <= fb.maxZ(); z++) {
        boolean edgeX = x == fb.minX() || x == fb.maxX(), edgeZ = z == fb.minZ() || z == fb.maxZ();
        if (edgeX == edgeZ && !edgeX) continue;
        if (edgeX && edgeZ) continue;
        int ox = edgeX ? (x == fb.minX() ? -1 : 1) : 0, oz = edgeZ ? (z == fb.minZ() ? -1 : 1) : 0;      // outward step
        for (int y = base; y <= base + 3; y++) {
          mp.set(x, y, z);
          if (!pass(level, mp) || !pass(level, mp.set(x, y + 1, z))) continue;
          if (!level.getBlockState(mp.set(x, y - 1, z)).blocksMotion()) continue;
          if (!pass(level, mp.set(x - ox, y, z - oz)) || !pass(level, mp.set(x - ox, y + 1, z - oz))) continue;
          int tx = oz != 0 ? 1 : 0, tz = ox != 0 ? 1 : 0;
          if (!(level.getBlockState(mp.set(x + tx, y + 1, z + tz)).blocksMotion() || level.getBlockState(mp.set(x - tx, y + 1, z - tz)).blocksMotion())) continue;
          int dy = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.OCEAN_FLOOR_WG, x + ox * 3, z + oz * 3) - y;
          no++;
          if (dy > 1) osunk++; else if (dy < -2) ohung++; else olevel++;
          dyHist.merge(dy, 1, Integer::sum);
          if (no <= 6) ops.append(" [").append(x - fb.minX()).append(',').append(y - base).append(',').append(z - fb.minZ()).append(" dy=").append(dy).append(']');
          break;
        }
      }
    System.out.println(walk(level, id, fb, base));
    if (whole != null && !GenScan.env("NOCTIS_WALK_WHOLE", "").equals("0"))        // phase 11: a dungeon-engine building is walked as a whole too (the start piece alone is a box inside it: its rooms are entered from the tiles round it); NOCTIS_WALK_WHOLE=0 turns it off
      System.out.println(walk(level, id + "+whole", whole, whole.minY() + 8));
    int lo = Integer.MAX_VALUE, hi = Integer.MIN_VALUE;
    for (int x = fb.minX() - 4; x <= fb.maxX() + 4; x += 4)
      for (int z = fb.minZ() - 4; z <= fb.maxZ() + 4; z += 4) {
        int h = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.OCEAN_FLOOR_WG, x, z);
        lo = Math.min(lo, h);
        hi = Math.max(hi, h);
      }
    boolean wet = level.getFluidState(new BlockPos((int) cx, base + 2, (int) cz)).is(net.minecraft.tags.FluidTags.WATER);
    System.out.println("NOCTIS PROBE " + id + " air=" + airs.size() + " buried=" + buried + " bands(<4,<12,<24,24+)=" + Arrays.toString(byBand) + buriedList + " flooded=" + flooded + " doors=" + nd + " sunk=" + sunk + " hung=" + hung + doors
        + " openings=" + no + " (level " + olevel + ", sunk " + osunk + ", hung " + ohung + ", dy histogram " + dyHist + ")" + ops
        + " ground_round_footprint=" + lo + ".." + hi + " origin_y=" + base + " centre_wet=" + wet);
  }

  /**
   * Walks the real world from outside: a flood fill over standing cells (two free cells, solid or a ladder underfoot) from the terrain ring four cells round the footprint,
   * through doors, gates and trapdoors, up steps of one block, down drops of three and up and down ladders. Prints how many of the chests (and barrels) inside the footprint it
   * reached: the entrances and the stairs as natural generation left them, which the template-only audit cannot see.
   */
  static String walk(ServerLevel level, String id, net.minecraft.world.level.levelgen.structure.BoundingBox fb, int base) {
    int x0 = fb.minX() - 8, x1 = fb.maxX() + 8, z0 = fb.minZ() - 8, z1 = fb.maxZ() + 8, y0 = base - 12, y1 = Math.min(fb.maxY() + 2, level.getMaxY() - 2);
    int sx = x1 - x0 + 1, sy = y1 - y0 + 1, sz = z1 - z0 + 1;
    boolean[] seen = new boolean[sx * sy * sz];
    ArrayDeque<int[]> q = new ArrayDeque<>();
    var mp = new BlockPos.MutableBlockPos();
    for (int x = x0 + 4; x <= x1 - 4; x++)
      for (int z = z0 + 4; z <= z1 - 4; z++) {
        boolean ring = x == x0 + 4 || x == x1 - 4 || z == z0 + 4 || z == z1 - 4;
        if (!ring) continue;
        int y = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.OCEAN_FLOOR_WG, x, z);
        if (y < y0 || y > y1 - 3 || !standable(level, mp.set(x, y, z))) continue;
        seen[((x - x0) * sy + (y - y0)) * sz + (z - z0)] = true;
        q.add(new int[] {x, y, z});
      }
    int starts = q.size(), n = 0;
    int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
    while (!q.isEmpty()) {
      int[] c = q.poll();
      n++;
      if (climb(level, mp.set(c[0], c[1], c[2]))) {                              // up and down a ladder column
        for (int dy = -1; dy <= 1; dy += 2) {
          int ny = c[1] + dy;
          if (ny < y0 || ny > y1 || !pass(level, mp.set(c[0], ny, c[2])) || !pass(level, mp.set(c[0], ny + 1, c[2]))) continue;
          int k = ((c[0] - x0) * sy + (ny - y0)) * sz + (c[2] - z0);
          if (!seen[k]) { seen[k] = true; q.add(new int[] {c[0], ny, c[2]}); }
        }
      }
      if (c[1] - 1 >= y0 && (level.getBlockState(mp.set(c[0], c[1] - 1, c[2])).is(net.minecraft.tags.BlockTags.TRAPDOORS) || climb(level, mp.set(c[0], c[1] - 1, c[2])))) {      // a hatch in the floor over a ladder: open it and climb down
        mp.set(c[0], c[1] - 1, c[2]);
        if (standable(level, mp)) {
          int k = ((c[0] - x0) * sy + (c[1] - 1 - y0)) * sz + (c[2] - z0);
          if (!seen[k]) { seen[k] = true; q.add(new int[] {c[0], c[1] - 1, c[2]}); }
        }
      }
      for (int[] d : dirs) {
        int nx = c[0] + d[0], nz = c[2] + d[1];
        if (nx < x0 || nx > x1 || nz < z0 || nz > z1) continue;
        for (int dy = 1; dy >= -3; dy--) {
          int ny = c[1] + dy;
          if (ny < y0 || ny > y1 - 2) continue;
          if (!standable(level, mp.set(nx, ny, nz))) continue;
          if (!OLD && dy <= -2 && !stepBlock(level, mp.set(nx, ny - 1, nz)) && (!pass(level, mp.set(nx, c[1], nz)) || !pass(level, mp.set(nx, c[1] + 1, nz)))) continue;   // phase 10: a real drop must not clip the edge, the column beside us at our own level has to be free (a flight of stairs under a sloping ceiling is walked down, so stairs and slabs are exempt)
          if (dy == 1 && !stepBlock(level, mp.set(nx, ny - 1, nz)) && !pass(level, mp.set(c[0], c[1] + 2, c[2]))) continue;   // a full block needs a jump (head room); a stair or slab does not
          int k = ((nx - x0) * sy + (ny - y0)) * sz + (nz - z0);
          if (!seen[k]) { seen[k] = true; q.add(new int[] {nx, ny, nz}); }
          break;
        }
      }
    }
    if (GenScan.env("NOCTIS_WALK_BLOCKERS", "").equals("1")) {       // phase 10: what stops the walk at its frontier: for every reached cell, the neighbour at the same level that is not standable, by the block that is the reason
      java.util.Map<String, Integer> why = new java.util.HashMap<>();
      for (int x = fb.minX(); x <= fb.maxX(); x++)
        for (int z = fb.minZ(); z <= fb.maxZ(); z++)
          for (int y = Math.max(y0, base); y <= y1 - 2; y++) {
            if (!seen[((x - x0) * sy + (y - y0)) * sz + (z - z0)]) continue;
            for (int[] d : dirs) {
              int nx = x + d[0], nz = z + d[1];
              if (nx < x0 || nx > x1 || nz < z0 || nz > z1) continue;
              if (seen[((nx - x0) * sy + (y - y0)) * sz + (nz - z0)] || standable(level, mp.set(nx, y, nz))) continue;
              String key;
              if (lowHeight(level, mp.set(nx, y, nz)) < 0) key = "feet:" + level.getBlockState(mp).getBlock().getDescriptionId();
              else if (!pass(level, mp.set(nx, y + 1, nz))) key = "head:" + level.getBlockState(mp).getBlock().getDescriptionId();
              else key = "floor:" + level.getBlockState(mp.set(nx, y - 1, nz)).getBlock().getDescriptionId();
              why.merge(key.replace("block.minecraft.", "mc.").replace("block.noctis.", "n."), 1, Integer::sum);
            }
          }
      var top = new ArrayList<>(why.entrySet());
      top.sort((a, b) -> b.getValue() - a.getValue());
      StringBuilder sb = new StringBuilder("NOCTIS BLOCKERS " + id);
      for (int i = 0; i < Math.min(40, top.size()); i++) sb.append(' ').append(top.get(i).getKey()).append('=').append(top.get(i).getValue());
      System.out.println(sb);
    }
    String trace = GenScan.env("NOCTIS_WALK_TRACE", "");          // phase 10: "x,y,z;x,y,z" in template coordinates: print what the walker thinks of each cell (the flat placement of one template)
    if (!trace.isEmpty()) {
      for (String c3 : trace.split(";")) {
        String[] f = c3.trim().split(",");
        int tx = fb.minX() + Integer.parseInt(f[0].trim()), ty = base + Integer.parseInt(f[1].trim()), tz = fb.minZ() + Integer.parseInt(f[2].trim());
        boolean sn = tx >= x0 && tx <= x1 && tz >= z0 && tz <= z1 && ty >= y0 && ty <= y1 && seen[((tx - x0) * sy + (ty - y0)) * sz + (tz - z0)];
        System.out.println("NOCTIS TRACE " + c3.trim() + " seen=" + sn + " standable=" + standable(level, mp.set(tx, ty, tz)) + " feet=" + level.getBlockState(mp.set(tx, ty, tz)).getBlock().getDescriptionId()
            + " head=" + level.getBlockState(mp.set(tx, ty + 1, tz)).getBlock().getDescriptionId() + " floor=" + level.getBlockState(mp.set(tx, ty - 1, tz)).getBlock().getDescriptionId());
      }
    }
    int chests = 0, reached = 0, barrels = 0, barrelsReached = 0, inside = 0, loose = 0, shut = 0;
    StringBuilder lost = new StringBuilder();
    for (int x = fb.minX(); x <= fb.maxX(); x++)
      for (int z = fb.minZ(); z <= fb.maxZ(); z++)
        for (int y = y0; y <= y1; y++) if (seen[((x - x0) * sy + (y - y0)) * sz + (z - z0)]) inside++;
    for (int x = fb.minX(); x <= fb.maxX(); x++)
      for (int z = fb.minZ(); z <= fb.maxZ(); z++)
        for (int y = Math.max(y0, base - 8); y <= y1 - 2; y++) {
          var st = level.getBlockState(mp.set(x, y, z));
          if (!(st.getBlock() instanceof net.minecraft.world.level.block.ChestBlock) && !st.is(net.minecraft.world.level.block.Blocks.BARREL)) continue;
          boolean barrel = st.is(net.minecraft.world.level.block.Blocks.BARREL);
          if (barrel) barrels++; else chests++;
          boolean ok = false, near = false;
          for (int dx = -1; dx <= 1; dx++)
            for (int dz = -1; dz <= 1; dz++)
              for (int dy = -1; dy <= 1; dy++) {
                int nx = x + dx, ny = y + dy, nz = z + dz;
                if (nx < x0 || nx > x1 || nz < z0 || nz > z1 || ny < y0 || ny > y1) continue;
                if (!seen[((nx - x0) * sy + (ny - y0)) * sz + (nz - z0)]) continue;
                near = true;                                                        // the old rule: any reached standing cell in the 3 x 3 x 3 block (kept as `loose`)
                if (Math.abs(dx) + Math.abs(dz) == 1 || (dx == 0 && dz == 0 && dy == 1)) ok = true;   // phase 10, the strict rule: beside the container (one below, level or one above) or standing on it
              }
          if (near && !barrel) loose++;
          if (ok && !barrel && level.getBlockState(mp.set(x, y + 1, z)).isRedstoneConductor(level, mp)) { ok = false; shut++; }     // a lid under a full block does not open
          if (ok) { if (barrel) barrelsReached++; else reached++; }
          else if (!barrel && lost.length() < 200) lost.append(" [").append(x - fb.minX()).append(',').append(y - base).append(',').append(z - fb.minZ()).append(']');
        }
    return "NOCTIS WALK " + id + " starts=" + starts + " standing_cells=" + n + " inside_standing=" + inside  + " chests=" + chests + " reached=" + reached + " loose=" + loose + " lid_blocked=" + shut + " barrels=" + barrels + " reached=" + barrelsReached + " chests_unreached" + lost;
  }

  static boolean stepBlock(ServerLevel level, BlockPos pos) {
    var st = level.getBlockState(pos);
    return st.is(net.minecraft.tags.BlockTags.STAIRS) || st.is(net.minecraft.tags.BlockTags.SLABS) || st.getBlock().getDescriptionId().contains("stair") || st.getBlock().getDescriptionId().contains("slab");
  }

  static boolean climb(ServerLevel level, BlockPos pos) {
    var st = level.getBlockState(pos);
    return st.is(net.minecraft.tags.BlockTags.CLIMBABLE) || st.getBlock().getDescriptionId().contains("ladder");
  }

  /** Two free cells (doors, gates and trapdoors count as free) with a solid block or a ladder at the feet. Phase 10: collision is read from the block's collision shape (a wall sign, a
   *  carpet-high or a candle-high block no longer stops the walker; blocksMotion said a sign did), and a low block (at most half a block: a candle, a lantern, a pot) in the feet cell
   *  is stepped over. */
  static final boolean OLD = GenScan.env("NOCTIS_WALK_OLD", "").equals("1");       // the phase 9 rules (blocksMotion, no step-down check), kept to compare

  static boolean standableOld(ServerLevel level, BlockPos.MutableBlockPos pos) {
    if (!passOld(level, pos)) return false;
    int x = pos.getX(), y = pos.getY(), z = pos.getZ();
    if (!passOld(level, pos.set(x, y + 1, z))) return false;
    if (climb(level, pos.set(x, y, z))) return true;
    var below = level.getBlockState(pos.set(x, y - 1, z));
    return below.blocksMotion() || below.is(net.minecraft.tags.BlockTags.SLABS) || below.is(net.minecraft.tags.BlockTags.STAIRS) || below.is(net.minecraft.tags.BlockTags.CLIMBABLE) || below.getBlock().getDescriptionId().contains("ladder");
  }

  static boolean passOld(ServerLevel level, BlockPos pos) {
    var st = level.getBlockState(pos);
    String d = st.getBlock().getDescriptionId();
    if (st.is(net.minecraft.tags.BlockTags.DOORS) || st.is(net.minecraft.tags.BlockTags.FENCE_GATES) || st.is(net.minecraft.tags.BlockTags.TRAPDOORS) || d.contains("door") || d.contains("gate") || d.contains("hatch") || d.contains("portcullis"))
      return level.getFluidState(pos).isEmpty();
    return !st.blocksMotion() && level.getFluidState(pos).isEmpty();
  }

  static boolean standable(ServerLevel level, BlockPos.MutableBlockPos pos) {
    if (OLD) return standableOld(level, pos);
    int x = pos.getX(), y = pos.getY(), z = pos.getZ();
    double low = lowHeight(level, pos.set(x, y, z));
    if (low < 0) return false;                                                       // a tall obstacle in the feet cell
    if (!pass(level, pos.set(x, y + 1, z))) return false;
    if (low > 0.2 && !pass(level, pos.set(x, y + 2, z))) return false;               // standing on a half block needs head room one cell higher
    if (climb(level, pos.set(x, y, z))) return true;
    var below = level.getBlockState(pos.set(x, y - 1, z));
    return footing(level, pos) || below.is(net.minecraft.tags.BlockTags.CLIMBABLE) || below.getBlock().getDescriptionId().contains("ladder");     // the top of a ladder: a player steps in and climbs down (phase 9: the cellar of the bloodmaw camp and the spawner room of the monastery hang under a hatch)
  }

  /** The block at pos holds a surface a body can stand on: a collision shape reaching at least 0.4 of the cell (slab, stair, bed, full block), or a stair or slab by name. */
  static boolean footing(ServerLevel level, BlockPos pos) {
    var st = level.getBlockState(pos);
    var shape = st.getCollisionShape(level, pos);
    if (shape.isEmpty()) return false;
    return shape.max(net.minecraft.core.Direction.Axis.Y) >= 0.4 || st.is(net.minecraft.tags.BlockTags.SLABS) || st.is(net.minecraft.tags.BlockTags.STAIRS);
  }

  /** Phase 12: water one block deep is walked through (the ankle-deep flood of the drowned abbey crypt, the wet drifts of the mines): a still water block with nothing to bump into in the
   *  feet cell and no fluid in the cell over it. Deeper water stays a swim, which the walker does not do. */
  static boolean wadeable(ServerLevel level, BlockPos pos) {
    if (!level.getFluidState(pos).is(net.minecraft.tags.FluidTags.WATER)) return false;
    if (!level.getBlockState(pos).getCollisionShape(level, pos).isEmpty()) return false;
    return level.getFluidState(pos.above()).isEmpty();
  }

  /** -1 when the cell is blocked for the feet, else the height of what lies in it (0 = free): a low block is stepped over. */
  static double lowHeight(ServerLevel level, BlockPos pos) {
    if (pass(level, pos)) return 0;
    var st = level.getBlockState(pos);
    if (!level.getFluidState(pos).isEmpty()) return wadeable(level, pos) ? 0 : -1;
    var shape = st.getCollisionShape(level, pos);
    double h = shape.isEmpty() ? 0 : shape.max(net.minecraft.core.Direction.Axis.Y);
    return h <= 0.5 && !st.is(net.minecraft.tags.BlockTags.FENCES) && !st.is(net.minecraft.tags.BlockTags.WALLS) ? h : -1;
  }

  /** Free of collision (a door, gate or wooden trapdoor can be opened by hand; an iron one cannot) and without fluid. */
  static boolean pass(ServerLevel level, BlockPos pos) {
    if (OLD) return passOld(level, pos);
    var st = level.getBlockState(pos);
    String d = st.getBlock().getDescriptionId();
    if (d.contains("iron_door") || d.contains("iron_trapdoor")) return pressNear(level, pos);       // phase 10: an iron door needs redstone; phase 11: a button, lever or plate within two cells is that redstone (the castle's treasury doors)
    if (st.is(net.minecraft.tags.BlockTags.DOORS) || st.is(net.minecraft.tags.BlockTags.FENCE_GATES) || st.is(net.minecraft.tags.BlockTags.TRAPDOORS) || d.contains("door") || d.contains("gate") || d.contains("hatch") || d.contains("portcullis"))
      return level.getFluidState(pos).isEmpty();
    if (st.is(net.minecraft.tags.BlockTags.CLIMBABLE) || d.contains("ladder")) return level.getFluidState(pos).isEmpty();                    // a ladder rung is a place to be (its collision plate is a hand hold, not a wall)
    return !hitsBody(st.getCollisionShape(level, pos)) && level.getFluidState(pos).isEmpty();
  }

  /** A button, a lever or a pressure plate within two cells of pos: whoever stands at an iron door can open it. */
  static boolean pressNear(ServerLevel level, BlockPos pos) {
    var mp = new BlockPos.MutableBlockPos();
    for (int dx = -2; dx <= 2; dx++)
      for (int dy = -2; dy <= 2; dy++)
        for (int dz = -2; dz <= 2; dz++) {
          var st = level.getBlockState(mp.set(pos.getX() + dx, pos.getY() + dy, pos.getZ() + dz));
          if (st.is(net.minecraft.tags.BlockTags.BUTTONS) || st.is(net.minecraft.world.level.block.Blocks.LEVER) || st.is(net.minecraft.tags.BlockTags.PRESSURE_PLATES)) return level.getFluidState(pos).isEmpty();
        }
    return false;
  }

  /** The collision shape meets the body of a player standing in the middle of the cell (0.6 wide). A plate on a wall, a rail or a thin pole to one side does not. */
  static final net.minecraft.world.phys.shapes.VoxelShape BODY = net.minecraft.world.phys.shapes.Shapes.box(0.2, 0.0, 0.2, 0.8, 1.0, 0.8);

  static boolean hitsBody(net.minecraft.world.phys.shapes.VoxelShape shape) {
    return !shape.isEmpty() && net.minecraft.world.phys.shapes.Shapes.joinIsNotEmpty(shape, BODY, net.minecraft.world.phys.shapes.BooleanOp.AND);
  }


  static void prepare(net.minecraft.server.level.ServerPlayer p) throws Exception {
    var srv = p.level().getServer();
    ServerLevel level = levelOf(srv, GenScan.env("NOCTIS_WALK_DIM", "overworld"));
    TARGET = level;
    String place = GenScan.env("NOCTIS_WALK_PLACE", "");
    if (place.contains(",")) {       // several templates, probe only: placed 200 cells apart in the flat world, each walked from outside (NOCTIS WALK lines)
      int i = 0;
      for (String id : place.split(",")) {
        var t2 = level.getStructureManager().get(net.minecraft.resources.Identifier.parse("noctis:" + id.trim())).orElseThrow();
        BlockPos at2 = new BlockPos(i++ * 200, -60, 0);
        var ps = new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setIgnoreEntities(true);
        t2.placeInWorld(level, at2, at2, ps, level.getRandom(), 18);
        if (GenScan.env("NOCTIS_WAYPOINTS", "").isEmpty()) System.out.println(walk(level, id.trim() + "(flat)", t2.getBoundingBox(ps, at2), at2.getY()));
      }
      String wf = GenScan.env("NOCTIS_WAYPOINTS", "");
      if (!wf.isEmpty()) {                 // with a waypoint file the templates are photographed: a line "name x y z yaw pitch id" belongs to template `id` (200 cells apart, in the order of NOCTIS_WALK_PLACE)
        java.util.List<String> order = new ArrayList<>();
        for (String id : place.split(",")) order.add(id.trim());
        for (String line : Files.readAllLines(Path.of(wf))) {
          String[] f = line.trim().split("\\s+");
          if (f.length < 7 || !order.contains(f[6])) continue;
          VIEWS.add(new View(f[0], order.indexOf(f[6]) * 200 + Double.parseDouble(f[1]), -60 + Double.parseDouble(f[2]), Double.parseDouble(f[3]), Float.parseFloat(f[4]), Float.parseFloat(f[5])));
        }
        System.out.println("NOCTIS CASTLE views " + VIEWS.size());
      }
      return;
    }
    if (!place.isEmpty()) {          // a single template placed in the flat world at (0, -60, 0): waypoints are template coordinates, no rotation
      var tpl = level.getStructureManager().get(net.minecraft.resources.Identifier.parse("noctis:" + place)).orElseThrow();
      BlockPos at = new BlockPos(0, -60, 0);
      tpl.placeInWorld(level, at, at, new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setIgnoreEntities(true), level.getRandom(), 18);
      if (GenScan.env("NOCTIS_WALK_DRAIN", "").equals("1")) {        // a drowned interior photographed as if drained: every fluid cell of the template's box becomes air (capture only)
        var sz = tpl.getSize();
        var mp = new BlockPos.MutableBlockPos();
        int n = 0;
        for (int x = 0; x < sz.getX(); x++)
          for (int y = 0; y < sz.getY(); y++)
            for (int z = 0; z < sz.getZ(); z++) {
              mp.set(at.getX() + x, at.getY() + y, at.getZ() + z);
              if (level.getFluidState(mp).isEmpty()) continue;
              level.setBlock(mp, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 18);
              n++;
            }
        System.out.println("NOCTIS DRAINED " + n);
      }
      for (String line : Files.readAllLines(Path.of(GenScan.env("NOCTIS_WAYPOINTS", "build/cc/waypoints.txt")))) {
        String[] f = line.trim().split("\\s+");
        if (f.length < 6) continue;
        VIEWS.add(new View(f[0], at.getX() + Double.parseDouble(f[1]), at.getY() + Double.parseDouble(f[2]), at.getZ() + Double.parseDouble(f[3]), Float.parseFloat(f[4]), Float.parseFloat(f[5])));
      }
      System.out.println("NOCTIS CASTLE views " + VIEWS.size());
      return;
    }
    var cmd = srv.getCommands();
    var src = srv.createCommandSourceStack();
    cmd.performPrefixedCommand(src, "gamerule advance_time false");
    cmd.performPrefixedCommand(src, "time set 6000");
    cmd.performPrefixedCommand(src, "difficulty peaceful");
    int R = Integer.parseInt(GenScan.env("NOCTIS_SCAN_R", "400"));
    String[] ids = GenScan.env("NOCTIS_WALK_ID", "crimson_castle").split(",");         // several ids: probe only (NOCTIS_NATURAL_PROBE=1), no cameras
    for (String want : ids) {                                                         // "gehena:thorn_court": the dimension before the colon (overworld, nether, end, limiar, gehena)
      int c = want.indexOf(':');
      locate(c < 0 ? level : levelOf(srv, want.substring(0, c).trim()), (c < 0 ? want : want.substring(c + 1)).trim(), R, ids.length == 1);
    }
  }

  static ServerLevel levelOf(net.minecraft.server.MinecraftServer srv, String dim) {
    return srv.getLevel(dim.equals("nether") ? net.minecraft.world.level.Level.NETHER : dim.equals("end") ? net.minecraft.world.level.Level.END : dim.equals("limiar") ? Noctis.REALM
        : dim.equals("gehena") ? Gehena.KEY : net.minecraft.world.level.Level.OVERWORLD);
  }

  static void locate(ServerLevel level, String want, int R, boolean views) throws Exception {
    var state = level.getChunkSource().getGeneratorState();
    long seed = state.getLevelSeed();
    var reg = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    PoolElementStructurePiece first = null;
    outer:
    for (var set : state.possibleStructureSets()) {
      var pl = set.value().placement();
      if (!(pl instanceof RandomSpreadStructurePlacement rs)) continue;
      boolean has = false;
      for (var entry : set.value().structures()) {
        var k = entry.structure().unwrapKey();
        if (k.isPresent() && k.get().identifier().getPath().equals(want)) has = true;
      }
      if (!has) continue;
      int sp = rs.spacing(), n = R / sp + 1;
      for (int ring = 0; ring <= n; ring++)
        for (int cx = -ring; cx <= ring; cx++)
          for (int cz = -ring; cz <= ring; cz++) {
            if (Math.max(Math.abs(cx), Math.abs(cz)) != ring) continue;
            ChunkPos pc = rs.getPotentialStructureChunk(seed, cx * sp, cz * sp);
            if (!pl.isStructureChunk(state, pc.x(), pc.z())) continue;
            var ch = level.getChunk(pc.x(), pc.z(), ChunkStatus.STRUCTURE_STARTS);
            for (var e : ch.getAllStarts().entrySet()) {
              var st = e.getValue();
              var key = reg.getKey(e.getKey());
              if (key == null || !key.getPath().equals(want) || !st.isValid() || !st.getChunkPos().equals(pc)) continue;
              PoolElementStructurePiece pe = null;
              for (var pc2 : st.getPieces()) if (pc2 instanceof PoolElementStructurePiece q) { pe = q; break; }
              if (pe != null) {
                first = pe;
                var bb = st.getBoundingBox();
                System.out.println("NOCTIS CASTLE start " + want + " chunk " + pc.x() + "," + pc.z() + " box " + bb.minX() + "," + bb.minY() + "," + bb.minZ() + " to " + bb.maxX() + "," + bb.maxY() + "," + bb.maxZ()
                    + " rotation " + pe.getRotation() + " pos " + pe.getPosition());
                for (int x = bb.minX() >> 4; x <= bb.maxX() >> 4; x++)
                  for (int z = bb.minZ() >> 4; z <= bb.maxZ() >> 4; z++) level.getChunk(x, z, ChunkStatus.FULL);
                int np = 0;
                for (var pp : st.getPieces()) { np++; var b2 = pp.getBoundingBox(); System.out.println("NOCTIS PIECE " + b2.minX() + "," + b2.minY() + "," + b2.minZ() + " to " + b2.maxX() + "," + b2.maxY() + "," + b2.maxZ()); }
                System.out.println("NOCTIS PIECES " + np);
                net.minecraft.world.level.levelgen.structure.BoundingBox whole = null;         // phase 11: the boxes of the pool pieces only (the carve and fill pieces of Grounded are not the building)
                for (var pp : st.getPieces()) if (pp instanceof PoolElementStructurePiece) whole = whole == null ? pp.getBoundingBox() : new net.minecraft.world.level.levelgen.structure.BoundingBox(
                    Math.min(whole.minX(), pp.getBoundingBox().minX()), Math.min(whole.minY(), pp.getBoundingBox().minY()), Math.min(whole.minZ(), pp.getBoundingBox().minZ()),
                    Math.max(whole.maxX(), pp.getBoundingBox().maxX()), Math.max(whole.maxY(), pp.getBoundingBox().maxY()), Math.max(whole.maxZ(), pp.getBoundingBox().maxZ()));
                if (GenScan.env("NOCTIS_NATURAL_PROBE", "").equals("1")) probe(level, want, pe, bb, whole);
                if (GenScan.env("NOCTIS_WATER_PROBE", "").equals("1")) {
                  int nw = 0, ns = 0, nIn = 0;
                  var mp = new BlockPos.MutableBlockPos();
                  for (int x = bb.minX(); x <= bb.maxX(); x++)
                    for (int y = bb.minY(); y <= bb.maxY(); y++)
                      for (int z = bb.minZ(); z <= bb.maxZ(); z++) {
                        mp.set(x, y, z);
                        var fs = level.getFluidState(mp);
                        if (!fs.is(net.minecraft.tags.FluidTags.WATER)) continue;
                        nw++;
                        boolean inPiece = false;
                        for (var pp : st.getPieces()) if (pp.getBoundingBox().isInside(mp)) { inPiece = true; break; }
                        if (fs.isSource()) ns++;
                        if (inPiece && nIn++ < 90000) System.out.println("NW " + x + " " + y + " " + z + (fs.isSource() ? " S " : " F ") + level.getBlockState(mp).getBlock().getDescriptionId());
                      }
                  System.out.println("NOCTIS WATER total " + nw + " sources " + ns);
                }
                break outer;
              }
            }
          }
    }
    System.out.println("NOCTIS CASTLE outcomes " + Grounded.OUTCOME);
    for (var r : Grounded.REFUSED) if (r.contains(want)) System.out.println("NOCTIS CASTLE refused " + r);
    if (first == null) {
      System.out.println("NOCTIS CASTLE none found within " + R + " for " + want);
      return;
    }
    if (!views) return;
    double sx = Double.parseDouble(GenScan.env("NOCTIS_START_X", "43")), sz = Double.parseDouble(GenScan.env("NOCTIS_START_Z", "43"));
    BlockPos origin = first.getPosition();
    Rotation rot = first.getRotation();
    int k = rot.ordinal();
    int off = Integer.parseInt(GenScan.env("NOCTIS_START_OFFSET_Y", "0"));
    for (String line : Files.readAllLines(Path.of(GenScan.env("NOCTIS_WAYPOINTS", "build/cc/waypoints.txt")))) {
      String[] f = line.trim().split("\\s+");
      if (f.length < 6) continue;
      double lx = Double.parseDouble(f[1]) - sx, ly = Double.parseDouble(f[2]), lz = Double.parseDouble(f[3]) - sz;
      var v = StructureTemplate.transform(new net.minecraft.world.phys.Vec3(lx, ly, lz), Mirror.NONE, rot, BlockPos.ZERO);
      VIEWS.add(new View(f[0], origin.getX() + v.x, origin.getY() + off + ly, origin.getZ() + v.z, (float) (Double.parseDouble(f[4]) + 90 * k), Float.parseFloat(f[5])));
    }
    System.out.println("NOCTIS CASTLE views " + VIEWS.size());
  }
}
