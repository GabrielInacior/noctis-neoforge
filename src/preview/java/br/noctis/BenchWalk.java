package br.noctis;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

/**
 * Preview scene {@code benchwalk} (never shipped): places template files read from anywhere on disk into the flat test world and photographs
 * them from given cameras, so rooms of our structures and of other mods' structures can be compared under the same sky, the same textures and the
 * same camera rules. The files are only read; nothing is copied into the repository or the jar. NOCTIS_BENCH is a text file written by
 * tools/bench_scene.py: {@code place <absolute .nbt path> x y z} and {@code shot name x y z yaw pitch}. Files: showcase_benchwalk_{name}.png
 */
final class BenchWalk {
  private BenchWalk() {}

  record Place(String path, int x, int y, int z, boolean ents) {}

  record View(String name, double x, double y, double z, float yaw, float pitch) {}

  static final List<Place> PLACES = new ArrayList<>();
  static final List<View> VIEWS = new ArrayList<>();
  static volatile boolean done;
  static int t0 = -1;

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
    if (done && t0 < 0) t0 = time + 60;
    if (t0 >= 0 && time >= t0) {
      int k = (time - t0) / 70, ph = (time - t0) % 70;
      if (k >= VIEWS.size()) {
        if (time - t0 > VIEWS.size() * 70 + 10) mc.stop();
        return;
      }
      var v = VIEWS.get(k);
      if (ph == 0)
        Showcase.run(mc, p -> {
          p.getAbilities().flying = true;
          p.onUpdateAbilities();
          p.teleportTo(p.level(), v.x(), v.y(), v.z(), Set.of(), v.yaw(), v.pitch(), true);
        });
      if (ph == 60) Showcase.shot(mc, "benchwalk_" + v.name());
    }
  }

  static void prepare(net.minecraft.server.level.ServerPlayer p) throws Exception {
    var srv = p.level().getServer();
    var level = p.level();
    var cmd = srv.getCommands();
    var src = srv.createCommandSourceStack();
    cmd.performPrefixedCommand(src, "gamerule advance_time false");
    cmd.performPrefixedCommand(src, "time set 6000");
    cmd.performPrefixedCommand(src, "difficulty peaceful");
    for (String line : Files.readAllLines(Path.of(GenScan.env("NOCTIS_BENCH", "build/cc/bench.txt")))) {
      String[] f = line.trim().split("\\s+");
      if (f[0].equals("place") && f.length >= 5) PLACES.add(new Place(f[1].replace('|', ' '), Integer.parseInt(f[2]), Integer.parseInt(f[3]), Integer.parseInt(f[4]), f.length > 5 && f[5].equals("ents")));
      if (f[0].equals("shot") && f.length >= 7)
        VIEWS.add(new View(f[1], Double.parseDouble(f[2]), Double.parseDouble(f[3]), Double.parseDouble(f[4]), Float.parseFloat(f[5]), Float.parseFloat(f[6])));
    }
    for (var pl : PLACES) {
      var tag = NbtIo.readCompressed(Path.of(pl.path()), net.minecraft.nbt.NbtAccounter.unlimitedHeap());
      StructureTemplate tpl = new StructureTemplate();
      tpl.load(level.holderLookup(net.minecraft.core.registries.Registries.BLOCK), tag);
      var size = tpl.getSize();
      for (int cx = pl.x() >> 4; cx <= (pl.x() + size.getX()) >> 4; cx++)
        for (int cz = pl.z() >> 4; cz <= (pl.z() + size.getZ()) >> 4; cz++) level.getChunk(cx, cz);
      var pos = new BlockPos(pl.x(), pl.y(), pl.z());
      tpl.placeInWorld(level, pos, pos, new StructurePlaceSettings().setMirror(Mirror.NONE).setRotation(Rotation.NONE).setIgnoreEntities(!pl.ents()), level.getRandom(), 18);
    }
    System.out.println("NOCTIS BENCH placed " + PLACES.size() + " views " + VIEWS.size());
  }
}
