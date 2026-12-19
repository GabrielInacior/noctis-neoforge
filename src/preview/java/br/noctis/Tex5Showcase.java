package br.noctis;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;

/** Capture scene for the texture round-five review, driven by run/tex5.txt (one shot per line, '#' comments):
 *  "blocks <over|gehena|limiar> <wall|top> id id ..." builds 3x3 panels (ids starting "m:" are vanilla) on a platform in that dimension;
 *  "blocks over glass ids" is a wall of 3x3 panels with white concrete behind the left column and black behind the right one (translucency check);
 *  "hotbar item1 .. item9" fills the hotbar with noctis items (or m:vanilla) in survival and shoots the HUD;
 *  "inv item1 .. itemN" fills the inventory and opens the inventory screen;
 *  "ground item1 .. item9" drops the items on the grass in a row (no pickup, no despawn) and shoots them from above (round eight);
 *  "held fp|fps|tp item" (fps = first person with an attack swing, two extra shots) holds one item and shoots first person or third person (front).
 *  -PnoctisShowcase=tex5. Never shipped. */
final class Tex5Showcase {
  static final int PY = 200, Z0 = 20;
  static List<String> lines;

  static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c.startsWith("item ") ? "execute as " + p.getStringUUID() + " run " + c : c);
  }

  static String dimId(String d) {
    return d.equals("gehena") ? "noctis:gehena" : d.equals("limiar") ? "noctis:limiar" : "minecraft:overworld";
  }

  static ServerLevel level(ServerPlayer p, String d) {
    var srv = p.level().getServer();
    return d.equals("gehena") ? srv.getLevel(Gehena.KEY) : d.equals("limiar") ? srv.getLevel(Noctis.REALM) : srv.getLevel(net.minecraft.world.level.Level.OVERWORLD);
  }

  static int baseY(String d) {
    return d.equals("over") ? -60 : PY;
  }

  static String item(String s) {
    return s.startsWith("m:") ? "minecraft:" + s.substring(2) : s.contains(":") ? s : "noctis:" + s;
  }

  static void go(ServerPlayer p, String d, double x, double y, double z, float yaw, float pitch) {
    p.teleportTo(level(p, d), x, y, z, java.util.Set.of(), yaw, pitch, true);
  }

  static void arrive(ServerPlayer p, String[] t) {
    String d = t[1];
    p.setGameMode(GameType.SPECTATOR);
    int y = baseY(d);
    go(p, d, 0.5, y + 4.2, Z0 - 11.5, 0, 0);
    // chunk loading kick: ask for the area by moving there; the fill happens later in build()
  }

  static void build(ServerPlayer p, String[] t) {
    String d = t[1];
    boolean top = t[2].equals("top");
    boolean glass = t[2].equals("glass");
    int Y = baseY(d);
    String in = "execute in " + dimId(d) + " run ";
    cmd(p, in + "fill -20 " + (Y - 1) + " 10 40 " + (Y + 10) + " 45 air");
    cmd(p, in + "fill -20 " + (Y - 1) + " 10 40 " + (Y - 1) + " 45 " + (d.equals("over") ? "grass_block" : "minecraft:stone"));
    for (int i = 3; i < t.length; i++) {
      int k = i - 3, col = k % 4, row = k / 4, x = col * 4 - 8;
      String b = item(t[i]);
      if (glass) {
        int y = Y + (1 - row) * 4;
        cmd(p, in + "fill " + x + " " + y + " " + (Z0 + 1) + " " + x + " " + (y + 2) + " " + (Z0 + 1) + " minecraft:white_concrete");
        cmd(p, in + "fill " + (x + 2) + " " + y + " " + (Z0 + 1) + " " + (x + 2) + " " + (y + 2) + " " + (Z0 + 1) + " minecraft:black_concrete");
        cmd(p, in + "fill " + x + " " + y + " " + Z0 + " " + (x + 2) + " " + (y + 2) + " " + Z0 + " " + b);
      } else if (top) {
        int z = Z0 + row * 4;
        cmd(p, in + "fill " + x + " " + (Y - 1) + " " + z + " " + (x + 2) + " " + (Y - 1) + " " + (z + 2) + " " + b);
      } else {
        int y = Y + (1 - row) * 4;
        cmd(p, in + "fill " + x + " " + y + " " + Z0 + " " + (x + 2) + " " + (y + 2) + " " + Z0 + " " + b + (b.endsWith("leaves") ? "[persistent=true]" : ""));
      }
    }
    if (top) go(p, d, 0.5, Y + 11, Z0 + 2.5, 0, 85);
    else go(p, d, 0.5, Y + 4.2, Z0 - 11.5, 0, 0);
  }

  static void give(ServerPlayer p, String[] t, boolean inventory) {
    p.getInventory().clearContent();
    for (int i = 1; i < t.length; i++) {
      int slot = inventory ? (i - 1 < 9 ? 27 + 0 : 0) : 0;
      String where = inventory ? (i - 1 < 27 ? "inventory." + (i - 1) : "hotbar." + (i - 28)) : "hotbar." + (i - 1);
      if (!inventory && i - 1 > 8) break;
      if (inventory && i - 1 > 35) break;
      cmd(p, "item replace entity @s " + where + " with " + item(t[i]));
    }
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = false;
    if (time == 20)
      Showcase.run(mc, p -> {
        cmd(p, "gamerule advance_time false");
        cmd(p, "time set 6000");
        cmd(p, "difficulty peaceful");
        cmd(p, "gamerule send_command_feedback false");
        cmd(p, "weather clear");
      });
    if (time == 22) {
      try {
        lines = new ArrayList<>();
        for (String l : Files.readAllLines(Path.of("tex5.txt"))) if (!l.isBlank() && !l.startsWith("#")) lines.add(l.trim());
      } catch (Exception e) {
        throw new RuntimeException(e);
      }
    }
    if (lines == null) return;
    int cur = (time - 40) / 200;
    for (int s = Math.max(cur, 0); s < Math.min(cur + 1, lines.size()); s++) {
      String[] t = lines.get(s).split("\\s+");
      int s0 = 40 + s * 200;
      String kind = t[0];
      String name = "tex5_" + s;
      if (kind.equals("blocks")) {
        mc.options.hideGui = true;
        if (time == s0) Showcase.run(mc, p -> arrive(p, t));
        if (time == s0 + (t[1].equals("over") ? 5 : 90)) Showcase.run(mc, p -> build(p, t));
        if (time == s0 + 1) mc.options.setCameraType(CameraType.FIRST_PERSON);
        if (time == s0 + (t[1].equals("over") ? 45 : 150)) Showcase.shot(mc, name);
      } else if (kind.equals("hotbar") || kind.equals("inv")) {
        boolean inv = kind.equals("inv");
        if (time == s0) Showcase.run(mc, p -> {
          go(p, "over", 0.5, -60, 0.5, 200, 20);
          p.setGameMode(GameType.SURVIVAL);
          give(p, t, inv);
        });
        if (time == s0 + 1) {
          mc.options.setCameraType(CameraType.FIRST_PERSON);
          mc.options.hideGui = false;
        }
        if (inv && time == s0 + 20) mc.setScreen(new InventoryScreen(mc.player));
        if (time == s0 + 45) Showcase.shot(mc, name);
        if (inv && time == s0 + 50) mc.setScreen(null);
        if (!inv && time == s0 + 60) Showcase.run(mc, p -> p.getInventory().setSelectedSlot(1));
        if (!inv && time == s0 + 90) Showcase.shot(mc, name + "_b");
      } else if (kind.equals("ground")) {
        mc.options.hideGui = true;
        if (time == s0) Showcase.run(mc, p -> {
          p.setGameMode(GameType.SPECTATOR);
          go(p, "over", 0.5, -60, 0.5, 0, 0);
        });
        if (time == s0 + 10) Showcase.run(mc, p -> {
          for (int i = 1; i < t.length && i < 10; i++) {
            double x = 0.5 + (i - 5) * 0.75;
            cmd(p, "summon item " + x + " -60.5 20.5 {Item:{id:\"" + item(t[i]) + "\",count:1},Age:-32768,PickupDelay:32767,Motion:[0.0,0.0,0.0]}");
          }
        });
        if (time == s0 + 30) Showcase.run(mc, p -> go(p, "over", 0.5, -58.9, 18.6, 0, 52));
        if (time == s0 + 31) mc.options.setCameraType(CameraType.FIRST_PERSON);
        if (time == s0 + 90) Showcase.shot(mc, name);
      } else if (kind.equals("held")) {
        boolean fp = t[1].startsWith("fp");
        boolean swing = t[1].equals("fps");
        if (time == s0) Showcase.run(mc, p -> {
          go(p, "over", 0.5, -60, 0.5, 200, 15);
          p.setGameMode(GameType.SURVIVAL);
          p.getInventory().clearContent();
          cmd(p, "item replace entity @s hotbar.0 with " + item(t[2]));
          p.getInventory().setSelectedSlot(0);
        });
        if (time == s0 + 1) {
          mc.options.setCameraType(fp ? CameraType.FIRST_PERSON : CameraType.THIRD_PERSON_FRONT);
          mc.options.hideGui = !fp ? true : false;
        }
        if (swing && time == s0 + 40) mc.player.swing(net.minecraft.world.InteractionHand.MAIN_HAND);
        if (swing && time == s0 + 42) Showcase.shot(mc, name + "_b");
        if (time == s0 + 45) Showcase.shot(mc, name);
        if (swing && time == s0 + 47) Showcase.shot(mc, name + "_c");
      }
    }
    if (time == 40 + lines.size() * 200 + 20) mc.stop();
  }
}
