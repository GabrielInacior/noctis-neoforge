package br.noctis;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Preview scene {@code ground} (never shipped): photographs how structures sit in the terrain, from the side. NOCTIS_GROUND is the output of
 * {@code tools/ground_probe.py worst} (one JSON object per line: id, dim, chunk, box, floor); the world seed must be the one the lines came
 * from. Each structure gets two low views from opposite corners and, with NOCTIS_GROUND_ABOVE=1, one from above. Night vision, noon, no GUI.
 */
final class GroundShots {
  private GroundShots() {}

  static final List<JsonObject> LIST = new ArrayList<>();
  static final int SETTLE = 150, VIEW = 150;
  static int views;

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    mc.options.renderDistance().set(16);
    if (LIST.isEmpty()) {
      try {
        for (String l : Files.readAllLines(Path.of(System.getenv("NOCTIS_GROUND")))) if (l.startsWith("{") && l.contains("\"box\"")) LIST.add(JsonParser.parseString(l).getAsJsonObject());
      } catch (Exception ex) {
        throw new RuntimeException(ex);
      }
      views = System.getenv("NOCTIS_GROUND_ABOVE") == null ? 2 : 3;
    }
    if (time < 40) return;
    int per = SETTLE + VIEW * views, k = (time - 40) / per, ph = (time - 40) % per;
    if (k >= LIST.size()) {
      mc.stop();
      return;
    }
    var o = LIST.get(k);
    var box = o.getAsJsonArray("box");
    int x0 = box.get(0).getAsInt(), y0 = box.get(1).getAsInt(), z0 = box.get(2).getAsInt(), x1 = box.get(3).getAsInt(), y1 = box.get(4).getAsInt(), z1 = box.get(5).getAsInt();
    int floor = o.get("floor").getAsInt();
    String id = o.get("id").getAsString();
    int view = ph < SETTLE ? 0 : (ph - SETTLE) / VIEW;
    if (ph == 0 || ph >= SETTLE && (ph - SETTLE) % VIEW == 0) {
      Showcase.run(mc, p -> {
        var key = ResourceKey.create(Registries.DIMENSION, Identifier.parse(dim(o.get("dim").getAsString())));
        var level = p.level().getServer().getLevel(key);
        p.setGameMode(GameType.SPECTATOR);
        p.getAbilities().flying = true;
        p.onUpdateAbilities();
        p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 100000, 0, false, false));
        p.level().getServer().clockManager().setTotalTicks(level.registryAccess().getOrThrow(net.minecraft.world.clock.WorldClocks.OVERWORLD), 6000);
        var chunk = o.getAsJsonArray("chunk");
        level.getChunk(chunk.get(0).getAsInt(), chunk.get(1).getAsInt(), ChunkStatus.FULL);
        double cx = (x0 + x1 + 1) / 2.0, cz = (z0 + z1 + 1) / 2.0;
        double wide = Math.max(x1 - x0, z1 - z0);
        double dist = Math.min(wide * 0.62 + 22, level.dimensionType().hasCeiling() ? 42 : 90);
        double bearing = view == 0 ? 35 : view == 1 ? 215 : 125;
        double px = cx + Math.cos(Math.toRadians(bearing)) * dist, pz = cz + Math.sin(Math.toRadians(bearing)) * dist;
        level.getChunk((int) Math.floor(px) >> 4, (int) Math.floor(pz) >> 4, ChunkStatus.FULL);
        boolean roof = level.dimensionType().hasCeiling();
        int ground = roof ? floor : level.getHeight(Heightmap.Types.MOTION_BLOCKING, (int) Math.floor(px), (int) Math.floor(pz));
        double ty = floor + Math.min(14, (y1 - floor) * 0.3);
        // low: about the height of the floor, so a gap under the walls is visible
        double py = view == 2 ? floor + dist * 0.8 : Math.max(floor + 5, ground + 2);
        if (roof) py = floor + 8;
        // a hill between the camera and the walls hides everything: climb until the near part of the line is clear
        for (int tries = 0; tries < 22 && blocked(level, px, py, pz, cx, ty, cz); tries++) py += 4;
        double dx = cx - px, dz = cz - pz, hd = Math.hypot(dx, dz);
        float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)), pitch = (float) Math.toDegrees(Math.atan2(py - ty, hd));
        p.teleportTo(level, px, py - 1.6, pz, Set.of(), yaw, pitch, true);
      });
    }
    if (ph >= SETTLE && (ph - SETTLE) % VIEW == VIEW - 5 || view == 0 && ph == SETTLE - 2) {
      if (ph != SETTLE - 2) Showcase.shot(mc, "ground_" + id + "_" + view);
    }
  }

  static boolean blocked(net.minecraft.server.level.ServerLevel level, double px, double py, double pz, double tx, double ty, double tz) {
    for (double t = 0; t < 0.6; t += 0.02)
      if (level.getBlockState(BlockPos.containing(px + (tx - px) * t, py + (ty - py) * t, pz + (tz - pz) * t)).isSolid()
          || level.getBlockState(BlockPos.containing(px + (tx - px) * t, py + (ty - py) * t, pz + (tz - pz) * t)).is(net.minecraft.tags.BlockTags.LEAVES)) return true;
    return false;
  }

  static String dim(String d) {
    return d.equals("overworld") || d.equals("the_nether") || d.equals("the_end") ? "minecraft:" + d : "noctis:" + d;
  }
}
