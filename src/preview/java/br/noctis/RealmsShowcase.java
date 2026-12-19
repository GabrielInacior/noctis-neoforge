package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderSet;
import net.minecraft.core.SectionPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.GameType;

/**
 * Preview scene `realms` (never shipped): flies a spectator to the nearest natural start of each structure named in NOCTIS_STRUCTS (comma list) in
 * the realm named by NOCTIS_DIM (limiar or gehena) and shoots it from two sides: run/screenshots/showcase_realms_<id>_<a|b>.png. Prints
 * "NOCTIS REALM <id> <pos>" for each start found and "NOCTIS REALM MISSING <id>" for each that was not found within 8000 blocks.
 */
final class RealmsShowcase {
  private RealmsShowcase() {}

  private static final int SLOT = 480;
  private static int floorY;
  private static int cx, cz;
  private static boolean big, huge;

  private static double dist() {
    return huge ? 95 : big ? 46 : 27;
  }

  /** Stands the spectator on one side of the structure, at head height above the ground there, looking at its centre. */
  private static void aim(Minecraft mc, int side, double d) {
    Showcase.run(mc, p -> {
      var l = p.level();
      double x = cx + side * d * 0.75, z = cz - d * 0.75;
      int gy = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, cx, cz);
      double ang = Math.atan2(cz - z, cx - x);
      float yaw = (float) Math.toDegrees(ang) - 90f;
      p.teleportTo(l, x, gy + (huge ? 30 : big ? 14 : 8), z, java.util.Set.of(), yaw, big ? 14f : 16f, true);
    });
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    boolean lim = !"gehena".equals(System.getenv("NOCTIS_DIM"));
    String[] ids = System.getenv("NOCTIS_STRUCTS").split(",");
    for (int i = 0; i < ids.length; i++) {
      int t = time - 30 - i * SLOT, idx = i;
      if (t == 0)
        Showcase.run(mc, p -> {
          var l = p.level().getServer().getLevel(lim ? Noctis.REALM : Gehena.KEY);
          p.setGameMode(GameType.SPECTATOR);
          Noctis.put(p, "path", lim ? 2 : 1);
          Noctis.put(p, "line", 1);
          var key = ResourceKey.create(Registries.STRUCTURE, Identifier.fromNamespaceAndPath("noctis", ids[idx]));
          var holder = l.registryAccess().lookupOrThrow(Registries.STRUCTURE).getOrThrow(key);
          var near = l.getChunkSource().getGenerator().findNearestMapStructure(l, HolderSet.direct(holder), new BlockPos(idx * 400, 64, 0), 200, false);
          if (near == null) {
            System.out.println("NOCTIS REALM MISSING " + ids[idx]);
            return;
          }
          var loc = near.getFirst();
          l.getChunk(loc.getX() >> 4, loc.getZ() >> 4);
          var starts = l.structureManager().startsForStructure(SectionPos.of(loc), holder.value());
          var box = starts.isEmpty() ? null : starts.getFirst().getBoundingBox();
          var c = box == null ? loc : box.getCenter();
          int h = box == null ? 20 : box.getYSpan();
          System.out.println("NOCTIS REALM " + ids[idx] + " " + loc + " box " + (box == null ? "?" : box.getXSpan() + "x" + h + "x" + box.getZSpan()));
          cx = c.getX();
          cz = c.getZ();
          floorY = starts.isEmpty() || starts.getFirst().getPieces().isEmpty() ? l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, cx, cz)
              : starts.getFirst().getPieces().get(0).getBoundingBox().minY() + 4;   // the template's floor layer is G = 3 above its bottom; the walker stands on it
          big = box != null && ids[idx].matches("moonhowl_circle|thornhide_grove|ashen_warren|ashen_warcamp");
          huge = ids[idx].equals("ashen_warcamp");
          p.teleportTo(l, cx, 200, cz, java.util.Set.of(), 0f, 0f, true);
        });
      if (t == 100) aim(mc, -1, dist());
      if (t == 160) Showcase.shot(mc, "realms_" + ids[idx] + "_a");
      if (t == 190) aim(mc, 1, dist());
      if (t == 250) Showcase.shot(mc, "realms_" + ids[idx] + "_b");
      // inside: the walker stands in the middle of the template and turns to north, south and west (the den's larder)
      for (int k = 0; k < 3; k++) {
        float yaw = new float[] {180f, 0f, 90f}[k];
        String tag = new String[] {"c", "d", "e"}[k];
        if (t == 290 + k * 60)
          Showcase.run(mc, p -> p.teleportTo(p.level(), cx + .5, floorY + .05, cz + .5, java.util.Set.of(), yaw, 8f, true));
        if (t == 330 + k * 60) Showcase.shot(mc, "realms_" + ids[idx] + "_" + tag);
      }
    }
    if (time > 60 + ids.length * SLOT + 40) mc.stop();
  }
}
