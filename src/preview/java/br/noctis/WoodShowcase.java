package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.world.level.GameType;

/** Capture scene of the Limiar and Gehena woods in daylight, each booth next to a vanilla one. -PnoctisShowcase=woods. Never shipped. */
final class WoodShowcase {
  /** {prefix of the plank/door/fence family, log, stripped log} per booth; three shots of four booths, the first of each a vanilla reference. */
  static final String[][][] SHOTS = {
      {{"minecraft:oak", "minecraft:oak_log", "minecraft:stripped_oak_log"}, {"noctis:ghostwood", "noctis:ghostwood_log", "noctis:stripped_ghostwood_log"},
          {"noctis:thornwood", "noctis:thornwood_log", "noctis:stripped_thornwood_log"}, {"noctis:mournwood", "noctis:mournwood_log", "noctis:stripped_mournwood_log"}},
      {{"minecraft:spruce", "minecraft:spruce_log", "minecraft:stripped_spruce_log"}, {"noctis:bonewood", "noctis:bonewood_log", "noctis:stripped_bonewood_log"},
          {"noctis:glasswillow", "noctis:glasswillow_log", "noctis:stripped_glasswillow_log"}, {"noctis:cinderwood", "noctis:cinderwood_log", "noctis:stripped_cinderwood_log"}},
      {{"minecraft:crimson", "minecraft:crimson_stem", "minecraft:stripped_crimson_stem"}, {"noctis:frostpine", "noctis:frostpine_log", "noctis:stripped_frostpine_log"},
          {"noctis:dunecypress", "noctis:dunecypress_log", "noctis:stripped_dunecypress_log"}, {"minecraft:warped", "minecraft:warped_stem", "minecraft:stripped_warped_stem"}}};
  static final int Y = -60, Z0 = 20, STEP = 6;

  static void cmd(net.minecraft.server.level.ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  static void booth(net.minecraft.server.level.ServerPlayer p, int x, int z, String[] b) {
    String w = b[0], planks = w + "_planks";
    cmd(p, "fill " + x + " " + Y + " " + z + " " + (x + 4) + " " + (Y + 3) + " " + z + " " + planks);
    cmd(p, "fill " + x + " " + Y + " " + z + " " + x + " " + (Y + 3) + " " + z + " " + b[1]);
    cmd(p, "fill " + (x + 4) + " " + Y + " " + z + " " + (x + 4) + " " + (Y + 3) + " " + z + " " + b[1]);
    cmd(p, "fill " + (x + 1) + " " + (Y + 2) + " " + z + " " + (x + 3) + " " + (Y + 2) + " " + z + " " + b[2] + "[axis=x]");
    cmd(p, "setblock " + (x + 2) + " " + Y + " " + z + " " + w + "_door[half=lower,facing=south]");
    cmd(p, "setblock " + (x + 2) + " " + (Y + 1) + " " + z + " " + w + "_door[half=upper,facing=south]");
    cmd(p, "setblock " + (x + 1) + " " + (Y + 1) + " " + (z + 1) + " " + w + "_trapdoor[facing=south,half=bottom,open=true]");
    cmd(p, "setblock " + (x + 3) + " " + (Y + 1) + " " + (z + 1) + " " + w + "_trapdoor[facing=south,half=bottom,open=true]");
    cmd(p, "setblock " + x + " " + Y + " " + (z + 1) + " " + w + "_fence");
    cmd(p, "setblock " + (x + 4) + " " + Y + " " + (z + 1) + " " + w + "_fence");
    cmd(p, "fill " + (x + 1) + " " + Y + " " + (z + 2) + " " + (x + 3) + " " + Y + " " + (z + 2) + " " + w + "_slab");
    cmd(p, "setblock " + (x + 1) + " " + Y + " " + (z + 3) + " " + w + "_stairs[facing=north]");
    cmd(p, "setblock " + (x + 3) + " " + Y + " " + (z + 3) + " " + w + "_stairs[facing=north]");
    cmd(p, "setblock " + (x + 2) + " " + Y + " " + (z + 3) + " " + w + "_fence_gate[facing=north]");
    cmd(p, "setblock " + (x + 2) + " " + (Y + 4) + " " + z + " " + b[1] + "[axis=y]");
    cmd(p, "setblock " + (x + 1) + " " + (Y + 4) + " " + z + " " + b[2] + "[axis=y]");
    cmd(p, "setblock " + (x + 3) + " " + (Y + 4) + " " + z + " " + planks);
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    Showcase.setup(mc, time);
    if (time == 25)
      Showcase.run(mc, p -> {
        cmd(p, "weather clear");
        cmd(p, "fill -20 " + Y + " 10 40 " + (Y + 8) + " 40 air");
        p.setGameMode(GameType.CREATIVE);
        for (int s = 0; s < SHOTS.length; s++)
          for (int i = 0; i < 4; i++) booth(p, i * STEP - 9, Z0 + s * 0, SHOTS[s][i]);
      });
    // the three rows are rebuilt in the same place, one per shot, so every shot has the same light and camera
    for (int s = 0; s < SHOTS.length; s++) {
      int s0 = 40 + s * 70, row = s;
      if (time == s0)
        Showcase.run(mc, p -> {
          cmd(p, "fill -20 " + Y + " 10 40 " + (Y + 8) + " 40 air");
          for (int i = 0; i < 4; i++) booth(p, i * STEP - 9, Z0, SHOTS[row][i]);
          p.setGameMode(GameType.SPECTATOR);
          p.teleportTo((net.minecraft.server.level.ServerLevel) p.level(), 2.5, Y + 2.6, Z0 - 11.5, java.util.Set.of(), 0, 6, true);
        });
      if (time == s0 + 1) mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
      if (time == s0 + 40) Showcase.shot(mc, "woods_" + row);
    }
    if (time == 40 + SHOTS.length * 70 + 20) mc.stop();
  }
}
