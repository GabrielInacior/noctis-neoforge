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

  /* The stalls, tents and canopies where the world generator put them: NOCTIS_STALL_TOWNS is a ground probe jsonl (same seed as the
     world). Counts, in the blocks as they stand, the open roof edges, the snow layers hanging over nothing, and the roof pieces that
     would still accept snow (which covers snowfall too); then photographs each kind from the side, along the ridge and from above. */
  private record Subject(String kind, BlockPos at, boolean alongX) {}

  private static final List<Subject> SUBJECTS = new ArrayList<>();
  private static final int LOAD = 200, VIEW = 70;
  private static int town, clock;
  private static volatile boolean surveyed;

  private static void towns(Minecraft mc, int time) {
    mc.options.renderDistance().set(12);
    if (LIST.isEmpty()) {
      try {
        for (String l : Files.readAllLines(Path.of(System.getenv("NOCTIS_STALL_TOWNS")))) if (l.contains("\"box\"")) LIST.add(new String[] {l});
      } catch (Exception ex) {
        throw new RuntimeException(ex);
      }
    }
    if (time < 40) return;
    if (town >= LIST.size()) {
      mc.stop();
      return;
    }
    var o = com.google.gson.JsonParser.parseString(LIST.get(town)[0]).getAsJsonObject();
    var box = o.getAsJsonArray("box");
    String id = o.get("id").getAsString(), dim = o.get("dim").getAsString();
    int x0 = box.get(0).getAsInt(), y0 = box.get(1).getAsInt(), z0 = box.get(2).getAsInt(), x1 = box.get(3).getAsInt(), y1 = box.get(4).getAsInt(), z1 = box.get(5).getAsInt();
    int ph = clock++;
    if (ph == 0) {
      SUBJECTS.clear();
      surveyed = false;
      Showcase.run(mc, p -> {
        var level = p.level().getServer().getLevel(net.minecraft.resources.ResourceKey.create(Registries.DIMENSION, net.minecraft.resources.Identifier.parse(GroundShots.dim(dim))));
        p.setGameMode(GameType.SPECTATOR);
        p.getAbilities().flying = true;
        p.onUpdateAbilities();
        p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 100000, 0, false, false));
        level.getServer().clockManager().setTotalTicks(level.registryAccess().getOrThrow(net.minecraft.world.clock.WorldClocks.OVERWORLD), 6000);
        for (int cx = x0 >> 4; cx <= x1 >> 4; cx++)
          for (int cz = z0 >> 4; cz <= z1 >> 4; cz++) level.getChunk(cx, cz);
        p.teleportTo(level, (x0 + x1) / 2.0, y1 + 20, (z0 + z1) / 2.0, Set.of(), 0, 60, true);
      });
    }
    if (ph == LOAD) Showcase.run(mc, p -> survey(p.level(), id, x0, y0, z0, x1, y1, z1));
    if (ph > LOAD + 2 && !surveyed) {
      clock--;                                          // a big town takes longer than a tick to count
      return;
    }
    if (ph > LOAD + 2) {
      int k = (ph - LOAD - 3) / VIEW, t = (ph - LOAD - 3) % VIEW;
      if (k >= SUBJECTS.size() * 3) {
        town++;
        clock = 0;
        return;
      }
      var sub = SUBJECTS.get(k / 3);
      String view = k % 3 == 0 ? "side" : k % 3 == 1 ? "end" : "above";
      if (t == 0) Showcase.run(mc, p -> look(p, sub, view));
      if (t == VIEW - 3 && mc.player != null)
        System.out.println("NOCTIS CAM " + id + " " + mc.player.level().dimension().identifier() + " " + mc.player.blockPosition().toShortString() + " subject " + sub.at().toShortString());
      if (t == VIEW - 3) Showcase.shot(mc, "town_" + id + "_" + (k / 3) + sub.kind() + "_" + view);
    }
  }

  private static void survey(net.minecraft.server.level.ServerLevel level, String id, int x0, int y0, int z0, int x1, int y1, int z1) {
    int ridges = 0, roofs = 0, open = 0, snow = 0, snowable = 0;
    var found = new java.util.LinkedHashMap<String, List<Subject>>();
    var snowState = net.minecraft.world.level.block.Blocks.SNOW.defaultBlockState();
    for (BlockPos q : BlockPos.betweenClosed(x0, y0, z0, x1, y1 + 2, z1)) {
      String n = name(level, q);
      if (n.equals("air")) continue;
      if (n.equals("snow") || n.equals("rime_snow")) {
        var below = level.getBlockState(q.below());
        String b = name(level, q.below());
        if (!b.equals("snow") && !b.equals("rime_snow") && (below.isAir() || !level.getBlockState(q).canSurvive(level, q) || b.contains("_tent_"))) {
          snow++;
          if (snow < 4) System.out.println("NOCTIS STALL SNOW " + id + " " + q.toShortString() + " on " + b);
        }
        continue;
      }
      if ((n.contains("_tent_") || n.endsWith("_market_stall") || n.endsWith("hide_tent")) && level.getBlockState(q.above()).isAir() && snowState.canSurvive(level, q.above()))
        snowable++;
      if (n.endsWith("_tent_ridge")) {
        ridges++;
        var axis = facing(level, q).getAxis() == net.minecraft.core.Direction.Axis.Z ? net.minecraft.core.Direction.EAST : net.minecraft.core.Direction.SOUTH;
        if (name(level, q.relative(axis.getOpposite())).equals(n)) continue;
        int run = 1;
        while (name(level, q.relative(axis, run)).equals(n)) run++;
        add(found, n.replace("_tent_ridge", "tent") + (run > 8 ? "long" : ""), new Subject("", q.immutable().relative(axis, run / 2), axis == net.minecraft.core.Direction.EAST));
      } else if (n.endsWith("_tent_roof")) {
        roofs++;
        var high = facing(level, q).getOpposite();
        var side = q.relative(high);
        boolean closed = name(level, side.above()).contains("_tent_r") || name(level, side).contains("_tent_r") || level.getBlockState(side).isSolid();
        if (!closed) {
          open++;
          if (open < 4) System.out.println("NOCTIS STALL OPEN " + id + " " + q.toShortString());
        }
      } else if (n.endsWith("_market_stall") || n.endsWith("hide_tent")) {
        add(found, n, new Subject("", q.immutable().above(), true));
      } else if (n.endsWith("_wool") && level.getBlockState(q.below()).isAir() && level.getBlockState(q.below(2)).isAir() && level.getBlockState(q.above()).isAir()) {
        add(found, "cloth", new Subject("", q.immutable(), true));
      }
    }
    System.out.println("NOCTIS STALL " + id + " ridges=" + ridges + " slopes=" + roofs + " open=" + open + " floatingSnow=" + snow + " roofsTakingSnow=" + snowable);
    for (var e : found.entrySet()) {
      var all = e.getValue();
      int take = e.getKey().equals("cloth") ? 2 : 1;
      for (int i = 0; i < take && i < all.size(); i++) {
        var s = all.get(i == 0 ? all.size() / 2 : 0);
        SUBJECTS.add(new Subject(e.getKey(), s.at(), s.alongX()));
      }
    }
    surveyed = true;
  }

  private static void add(java.util.Map<String, List<Subject>> map, String key, Subject s) {
    map.computeIfAbsent(key, k -> new ArrayList<>()).add(s);
  }

  private static void look(net.minecraft.server.level.ServerPlayer p, Subject s, String view) {
    var level = (net.minecraft.server.level.ServerLevel) p.level().getServer().getPlayerList().getPlayer(p.getUUID()).level();
    BlockPos at = s.at();
    int ground = at.getY() - 1;
    for (int i = 0; i < 14 && !level.getBlockState(new BlockPos(at.getX(), ground, at.getZ())).isSolidRender(); i++) ground--;
    boolean small = s.kind().endsWith("_market_stall") || s.kind().endsWith("hide_tent");
    double x = at.getX() + .5, y = at.getY() + .5, z = at.getZ() + .5, eye = Math.min(ground + 2.7, y);
    double far = small ? 3.5 : s.kind().endsWith("long") ? 12 : 8;
    double[] dir = s.alongX() ? new double[] {0, 1} : new double[] {1, 0};
    if (view.equals("end")) dir = new double[] {dir[1], dir[0]};
    if (view.equals("above")) dir = new double[] {.6, .8};
    // the first camera with a clear line to the roof: the wanted side, the other, then nearer
    double cx = x + dir[0] * far, cz = z + dir[1] * far, cy = view.equals("above") ? y + far * .8 : eye;
    search:
    for (double part : new double[] {1, .75, .55, .4, .3})
      for (int sign : new int[] {1, -1}) {
        double reach = far * part * (view.equals("above") ? .7 : 1);
        double tx = x + sign * dir[0] * reach, tz = z + sign * dir[1] * reach, ty = view.equals("above") ? y + far * part * .8 : eye;
        if (clear(level, tx, ty, tz, x, y - .6, z)) {
          cx = tx;
          cy = ty;
          cz = tz;
          break search;
        }
      }
    double dx = x - cx, dy = y - (view.equals("above") ? 1 : .6) - cy, dz = z - cz;
    p.teleportTo(level, cx, cy - 1.6, cz, Set.of(), (float) Math.toDegrees(Math.atan2(-dx, dz)), (float) Math.toDegrees(Math.atan2(-dy, Math.hypot(dx, dz))), true);
  }

  private static boolean clear(net.minecraft.server.level.ServerLevel level, double ax, double ay, double az, double bx, double by, double bz) {
    double len = Math.sqrt((bx - ax) * (bx - ax) + (by - ay) * (by - ay) + (bz - az) * (bz - az));
    for (double d = 0; d < len - 3; d += .25) {
      var p = BlockPos.containing(ax + (bx - ax) * d / len, ay + (by - ay) * d / len, az + (bz - az) * d / len);
      var state = level.getBlockState(p);
      if (state.isSolidRender() || d < .5 && !state.isAir()) return false;
    }
    return true;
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
