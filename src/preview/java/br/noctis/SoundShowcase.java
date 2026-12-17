package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.GameType;

/** Puts the player in each situation that should start a loop or a track and prints what is playing. -PnoctisShowcase=soundcheck */
final class SoundShowcase {
  static void tick(Minecraft mc, int time) {
    Showcase.setup(mc, time);
    if (time == 70)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.SURVIVAL);
        cmd(p, "difficulty easy");
        cmd(p, "gamerule spawn_mobs false");
      });
    if (time > 80 && time < 200) health(mc, 5);
    if (time == 190) report(mc, "low health");
    if (time >= 200 && time < 310) health(mc, 2);
    if (time == 300) report(mc, "critical health");
    if (time >= 310) health(mc, 20);
    if (time == 320) Showcase.run(mc, p -> {
      cmd(p, "fill -3 -60 -3 3 -55 3 noctis:blood");
      p.teleportTo(p.level(), .5, -59, .5, java.util.Set.of(), 0, 0, true);
    });
    if (time >= 320 && time < 410) Showcase.run(mc, p -> p.setAirSupply(300));
    if (time == 400) report(mc, "inside blood");
    if (time == 410) Showcase.run(mc, p -> {
      cmd(p, "fill -3 -60 -3 3 -55 3 air");
      cmd(p, "time set 18000");
      cmd(p, "weather clear");
      p.teleportTo(p.level(), 20.5, -60, 20.5, java.util.Set.of(), 0, 0, true);
    });
    if (time == 540) {
      report(mc, "overworld night");
      for (String b : new String[] {"bone_mass", "sinew_block", "ash_sand", "sorrow_ice"}) {
        var block = BuiltInRegistries.BLOCK.getValue(Identifier.fromNamespaceAndPath("noctis", b));
        System.out.println("NOCTIS SOUND step on " + b + " -> " + block.defaultBlockState().getSoundType().getStepSound().location());
      }
    }
    if (time == 550) Showcase.run(mc, p -> {
      p.setGameMode(GameType.CREATIVE);
      cmd(p, "execute in noctis:limiar run tp @a 0 200 0");
    });
    if (time == 720) {
      var music = net.neoforged.neoforge.client.ClientHooks.selectMusic(mc.getSituationalMusic(), null);
      System.out.println("NOCTIS SOUND in " + mc.level.dimension().identifier() + " music -> " + (music == null ? "none" : music.sound().value().location()));
      mc.stop();
    }
  }

  static void cmd(net.minecraft.server.level.ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  static void health(Minecraft mc, float h) {
    Showcase.run(mc, p -> p.setHealth(h));
  }

  static void report(Minecraft mc, String when) {
    var b = new StringBuilder("NOCTIS SOUND " + when + " ->");
    for (var loop : new SoundLoops.Loop[] {SoundLoops.LOW, SoundLoops.CRITICAL, SoundLoops.UNDER, SoundLoops.NIGHT})
      if (loop.live != null && mc.getSoundManager().isActive(loop.live)) b.append(' ').append(loop.id).append('@').append(String.format(java.util.Locale.ROOT, "%.2f", loop.live.getVolume()));
    System.out.println(b);
  }
}
