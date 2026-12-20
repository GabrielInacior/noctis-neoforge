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
  static volatile ServerLevel TARGET;

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (time == 20) {
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.SPECTATOR);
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
      if (k >= VIEWS.size()) {
        if (time - t0 > VIEWS.size() * 90 + 10) mc.stop();
        return;
      }
      var v = VIEWS.get(k);
      if (ph == 0)
        Showcase.run(mc, p -> {
          p.getAbilities().flying = true;
          p.onUpdateAbilities();
          p.teleportTo(TARGET != null ? TARGET : (ServerLevel) p.level(), v.x(), v.y(), v.z(), Set.of(), v.yaw(), v.pitch(), true);
        });
      if (ph == 75) Showcase.shot(mc, "castlewalk_" + v.name());
    }
  }

  static void prepare(net.minecraft.server.level.ServerPlayer p) throws Exception {
    var srv = p.level().getServer();
    ServerLevel level = srv.getLevel(GenScan.env("NOCTIS_WALK_DIM", "overworld").equals("nether") ? net.minecraft.world.level.Level.NETHER : net.minecraft.world.level.Level.OVERWORLD);
    TARGET = level;
    String place = GenScan.env("NOCTIS_WALK_PLACE", "");
    if (!place.isEmpty()) {          // a single template placed in the flat world at (0, -60, 0): waypoints are template coordinates, no rotation
      var tpl = level.getStructureManager().get(net.minecraft.resources.Identifier.parse("noctis:" + place)).orElseThrow();
      BlockPos at = new BlockPos(0, -60, 0);
      tpl.placeInWorld(level, at, at, new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings().setIgnoreEntities(true), level.getRandom(), 18);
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
    String want = GenScan.env("NOCTIS_WALK_ID", "crimson_castle");
    int R = Integer.parseInt(GenScan.env("NOCTIS_SCAN_R", "400"));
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
      System.out.println("NOCTIS CASTLE none found within " + R);
      return;
    }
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
