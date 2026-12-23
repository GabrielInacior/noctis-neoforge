package br.noctis;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

/**
 * Preview scene {@code stalls} (never shipped): places template files high in the air one by one and photographs a point of each from eye
 * level. NOCTIS_STALLS lists one view per line: {@code name|template.nbt|camX,camY,camZ|atX,atY,atZ}, coordinates in the template.
 */
final class StallShots {
  private StallShots() {}

  static final List<String[]> LIST = new ArrayList<>();
  static final int PER = 90;

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (System.getenv("NOCTIS_STALL_TOWNS") != null) {
      towns(mc, time);
      return;
    }
    if (LIST.isEmpty()) {
      try {
        for (String l : Files.readAllLines(Path.of(System.getenv("NOCTIS_STALLS")))) if (!l.isBlank()) LIST.add(l.split("\\|"));
      } catch (Exception ex) {
        throw new RuntimeException(ex);
      }
    }
    if (time < 40) return;
    int k = (time - 40) / PER, ph = (time - 40) % PER;
    if (k >= LIST.size()) {
      mc.stop();
      return;
    }
    String[] v = LIST.get(k);
    BlockPos origin = new BlockPos(k * 160, 120, 0);
    if (ph == 0) {
      Showcase.run(mc, p -> {
        var level = p.level();
        p.setGameMode(GameType.SPECTATOR);
        p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 100000, 0, false, false));
        level.getServer().clockManager().setTotalTicks(level.registryAccess().getOrThrow(net.minecraft.world.clock.WorldClocks.OVERWORLD), 6000);
        try {
          var template = new StructureTemplate();
          template.load(level.holderLookup(Registries.BLOCK), NbtIo.readCompressed(Path.of(v[1]), NbtAccounter.unlimitedHeap()));
          template.placeInWorld(level, origin, origin, new StructurePlaceSettings().setIgnoreEntities(true), level.getRandom(), 2 | 16);
        } catch (Exception ex) {
          throw new RuntimeException(ex);
        }
        double[] c = xyz(v[2]), t = xyz(v[3]);
        double dx = t[0] - c[0], dy = t[1] - c[1], dz = t[2] - c[2];
        float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)), pitch = (float) Math.toDegrees(Math.atan2(-dy, Math.hypot(dx, dz)));
        p.teleportTo(level, origin.getX() + c[0], origin.getY() + c[1] - 1.6, origin.getZ() + c[2], Set.of(), yaw, pitch, true);
      });
    }
    if (ph == PER - 5) Showcase.shot(mc, "stall_" + v[0]);
  }

  /* The same stalls where the world generator put them: NOCTIS_STALL_TOWNS is a ground probe jsonl (same seed as the world). Counts the
     open roof edges in the blocks as they stand, after jigsaw rotation and the terrain passes, and photographs the longest ridge. */
  private static void towns(Minecraft mc, int time) {
    if (LIST.isEmpty()) {
      try {
        for (String l : Files.readAllLines(Path.of(System.getenv("NOCTIS_STALL_TOWNS")))) if (l.contains("\"box\"")) LIST.add(new String[] {l});
      } catch (Exception ex) {
        throw new RuntimeException(ex);
      }
    }
    if (time < 40) return;
    int per = 400, k = (time - 40) / per, ph = (time - 40) % per;
    if (k >= LIST.size()) {
      mc.stop();
      return;
    }
    var o = com.google.gson.JsonParser.parseString(LIST.get(k)[0]).getAsJsonObject();
    var box = o.getAsJsonArray("box");
    String id = o.get("id").getAsString();
    if (ph == 0) {
      Showcase.run(mc, p -> {
        var level = p.level();
        p.setGameMode(GameType.SPECTATOR);
        p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 100000, 0, false, false));
        level.getServer().clockManager().setTotalTicks(level.registryAccess().getOrThrow(net.minecraft.world.clock.WorldClocks.OVERWORLD), 6000);
        p.teleportTo(level, (box.get(0).getAsInt() + box.get(3).getAsInt()) / 2.0, box.get(4).getAsInt() + 20, (box.get(2).getAsInt() + box.get(5).getAsInt()) / 2.0, Set.of(), 0, 60, true);
        for (int cx = box.get(0).getAsInt() >> 4; cx <= box.get(3).getAsInt() >> 4; cx++)
          for (int cz = box.get(2).getAsInt() >> 4; cz <= box.get(5).getAsInt() >> 4; cz++) level.getChunk(cx, cz);
      });
    }
    if (ph == 200) {
      Showcase.run(mc, p -> {
        var level = p.level();
        int ridges = 0, roofs = 0, open = 0, best = 0;
        BlockPos at = null;
        boolean alongX = true;
        for (BlockPos q : BlockPos.betweenClosed(box.get(0).getAsInt(), box.get(1).getAsInt(), box.get(2).getAsInt(), box.get(3).getAsInt(), box.get(4).getAsInt(), box.get(5).getAsInt())) {
          String n = name(level, q);
          if (n.endsWith("_tent_ridge")) {
            ridges++;
            var axis = facing(level, q).getAxis() == net.minecraft.core.Direction.Axis.Z ? net.minecraft.core.Direction.EAST : net.minecraft.core.Direction.SOUTH;
            int run = 1;
            while (name(level, q.relative(axis, run)).endsWith("_tent_ridge")) run++;
            if (run > best) {
              best = run;
              at = q.immutable().relative(axis, run / 2);
              alongX = axis == net.minecraft.core.Direction.EAST;
            }
          } else if (n.endsWith("_tent_roof")) {
            roofs++;
            var high = facing(level, q).getOpposite();
            var side = q.relative(high);
            boolean closed = name(level, side.above()).contains("_tent_r") || name(level, side).contains("_tent_r") || level.getBlockState(side).isSolid();
            if (!closed) {
              open++;
              if (open < 4) System.out.println("NOCTIS STALL OPEN " + id + " " + q.toShortString());
            }
          }
        }
        System.out.println("NOCTIS STALL " + id + " ridges=" + ridges + " slopes=" + roofs + " open=" + open);
        if (at == null) return;
        double x = at.getX() + .5, y = at.getY(), z = at.getZ() + .5;
        double cx = alongX ? x - 5 : x + 7, cy = y - 2.8, cz = alongX ? z + 7 : z - 5;
        double dx = x - cx, dy = y - 1.6 - cy, dz = z - cz;
        p.teleportTo(level, cx, cy - 1.6, cz, Set.of(), (float) Math.toDegrees(Math.atan2(-dx, dz)), (float) Math.toDegrees(Math.atan2(-dy, Math.hypot(dx, dz))), true);
      });
    }
    if (ph == per - 5) Showcase.shot(mc, "town_" + id);
  }

  private static String name(net.minecraft.server.level.ServerLevel level, BlockPos p) {
    return net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(level.getBlockState(p).getBlock()).getPath();
  }

  private static net.minecraft.core.Direction facing(net.minecraft.server.level.ServerLevel level, BlockPos p) {
    return level.getBlockState(p).getValue(net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING);
  }

  private static double[] xyz(String s) {
    String[] a = s.split(",");
    return new double[] {Double.parseDouble(a[0]), Double.parseDouble(a[1]), Double.parseDouble(a[2])};
  }
}
