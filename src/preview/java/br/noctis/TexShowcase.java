package br.noctis;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.world.level.GameType;

/** Capture scene for texture review: run/tex_blocks.txt holds one shot per line, up to eight block ids; ids starting with "m:" are vanilla; a line starting with "top:" lays
 *  the panels flat and looks down. Every panel is 3x3 cubes of one block, four panels per row. -PnoctisShowcase=tex. Never shipped. */
final class TexShowcase {
  static final int Y = -60, Z0 = 20;
  static List<String> lines;

  static void cmd(net.minecraft.server.level.ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  static void build(net.minecraft.server.level.ServerPlayer p, String line) {
    boolean top = line.startsWith("top:");
    String[] ids = (top ? line.substring(4) : line).trim().split("\\s+");
    cmd(p, "fill -20 " + (Y - 1) + " 10 40 " + (Y + 10) + " 45 air");
    cmd(p, "fill -20 " + (Y - 1) + " 10 40 " + (Y - 1) + " 45 grass_block");
    for (int i = 0; i < ids.length; i++) {
      int col = i % 4, row = i / 4;
      int x = col * 4 - 8, id = i;
      String b = ids[id].startsWith("m:") ? "minecraft:" + ids[id].substring(2) : ids[id].contains(":") ? ids[id] : "noctis:" + ids[id];
      if (top) {
        int z = Z0 + row * 4;
        cmd(p, "fill " + x + " " + (Y - 1) + " " + z + " " + (x + 2) + " " + (Y - 1) + " " + (z + 2) + " " + b);
      } else {
        int y = Y + (1 - row) * 4;
        cmd(p, "fill " + x + " " + y + " " + Z0 + " " + (x + 2) + " " + (y + 2) + " " + Z0 + " " + b + (b.endsWith("leaves") ? "[persistent=true]" : ""));
      }
    }
    p.setGameMode(GameType.SPECTATOR);
    if (top) p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), 0.5, Y + 11, Z0 + 2.5, java.util.Set.of(), 0, 85, true);
    else p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), 0.5, Y + 4.2, Z0 - 11.5, java.util.Set.of(), 0, 0, true);
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    Showcase.setup(mc, time);
    if (time == 22) {
      try {
        lines = new ArrayList<>();
        for (String l : Files.readAllLines(Path.of("tex_blocks.txt"))) if (!l.isBlank() && !l.startsWith("#")) lines.add(l);
      } catch (Exception e) {
        throw new RuntimeException(e);
      }
    }
    if (lines == null) return;
    if (time == 25) Showcase.run(mc, p -> cmd(p, "weather clear"));
    for (int s = 0; s < lines.size(); s++) {
      int s0 = 40 + s * 60;
      String line = lines.get(s);
      if (time == s0) Showcase.run(mc, p -> build(p, line));
      if (time == s0 + 1) mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
      if (time == s0 + 35) Showcase.shot(mc, "tex_" + s);
    }
    if (time == 40 + lines.size() * 60 + 20) mc.stop();
  }
}
