package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;

/**
 * Preview scene `structs` (never shipped): -PnoctisIds=velvet_caravan,winter_moot places each template (ids may be paths such as
 * towns/vesper_town/market_arcade) in the flat world and takes two oblique shots of each, one from the south-west and one from the
 * north-east, plus a top view. Files: run/screenshots/showcase_struct_<id>_<a|b|top>.png
 */
final class StructShowcase {
  private StructShowcase() {}

  private static final int SLOT = 160;

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    String[] ids = System.getProperty("noctis.ids", "velvet_caravan").split(",");
    if (time == 20) {
      Showcase.run(mc, p -> {
        var l = p.level();
        var cmd = l.getServer().getCommands();
        var src = l.getServer().createCommandSourceStack();
        cmd.performPrefixedCommand(src, "gamerule advance_time false");
        cmd.performPrefixedCommand(src, "time set 6000");
        cmd.performPrefixedCommand(src, "difficulty peaceful");
        p.setGameMode(GameType.SPECTATOR);
        for (int i = 0; i < ids.length; i++) {
          var template = l.getStructureManager().get(Identifier.parse("noctis:" + ids[i])).orElseThrow(() -> new IllegalStateException("missing template"));
          var pos = new BlockPos(i * SLOT, -60, 0);
          template.placeInWorld(l, pos, pos, new StructurePlaceSettings().setIgnoreEntities(true), l.getRandom(), 18);
        }
      });
    }
    for (int i = 0; i < ids.length; i++) {
      int t = time - 60 - i * 90;
      int idx = i;
      if (t == 0 || t == 30 || t == 60) {
        int view = t / 30;
        Showcase.run(mc, p -> {
          var template = p.level().getStructureManager().get(Identifier.parse("noctis:" + ids[idx])).orElseThrow(() -> new IllegalStateException("missing template"));
          var s = template.getSize();
          double cx = idx * SLOT + s.getX() / 2.0, cz = s.getZ() / 2.0, cy = -60 + s.getY() * 0.4;
          double d = Math.max(s.getX(), s.getZ()) * 0.62 + 4;
          double h = view == 2 ? Math.max(s.getX(), s.getZ()) * 1.05 + 8 : s.getY() * 0.75 + 4;
          double px = view == 0 ? cx - d : view == 1 ? cx + d : cx + 0.01, pz = view == 0 ? cz - d : view == 1 ? cz + d : cz + 0.01;
          double py = -60 + h;
          double dx = cx - px, dz = cz - pz, dist = Math.hypot(dx, dz);
          float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
          float pitch = (float) Math.toDegrees(Math.atan2(py - cy, Math.max(dist, 0.01)));
          p.teleportTo(p.level(), px, py, pz, java.util.Set.of(), yaw, view == 2 ? 89f : pitch, true);
        });
      }
      if (t == 20 || t == 50 || t == 80)
        Showcase.shot(mc, "struct_" + ids[i].replace('/', '_') + "_" + (t == 20 ? "a" : t == 50 ? "b" : "top"));
    }
    if (time > 60 + ids.length * 90 + 40) mc.stop();
  }
}
