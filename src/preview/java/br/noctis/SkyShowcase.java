package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;

/**
 * Capture scene for Gehena's sky and mist: the permanent blood moon, then the Hollow Mist as a mortal,
 * a vampire, a werewolf and a mortal carrying the Veilglass Lens. Never shipped.
 */
final class SkyShowcase {
  static final String BIOME = System.getProperty("noctis.skybiome", "thornlands");
  static BlockPos spot;

  /** Each phase: pact, line (0 = none, else line + 1), lens, shot name. */
  static final Object[][] PHASES = {
    {1, 1, false, "moon_vampire", -22f},    // the moon, with no mist in the way
    {1, 1, false, "moon_wide", -8f},
    {0, 0, false, "mist_mortal", -4f},
    {2, 5, false, "mist_werewolf", -4f},
    {1, 1, false, "mist_vampire", -4f},
    {0, 0, true, "mist_lens", -4f},
  };

  static void sky(Minecraft mc, int time) {
    mc.options.hideGui = true;
    Showcase.setup(mc, time);
    if (time == 36) mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
    if (time == 35)
      Showcase.run(mc, p -> {
        var l = p.level().getServer().getLevel(Gehena.KEY);
        var found = l.findClosestBiome3d(h -> h.unwrapKey().map(k -> k.identifier().getPath().equals(BIOME)).orElse(false), new BlockPos(0, 80, 0), 6400, 32, 64);
        var at = found == null ? new BlockPos(0, 80, 0) : found.getFirst();
        l.getChunk(at.getX() >> 4, at.getZ() >> 4);
        int y = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, at.getX(), at.getZ());
        spot = new BlockPos(at.getX(), y, at.getZ());
        System.out.println("NOCTIS SKY SPOT " + BIOME + " " + spot);
        p.setGameMode(GameType.SURVIVAL);
        p.teleportTo(l, at.getX() + .5, y + 1, at.getZ() + .5, java.util.Set.of(), -90f, -20f, true);
      });
    for (int i = 0; i < PHASES.length; i++) {
      int start = 180 + i * 110, n = i;
      var ph = PHASES[i];
      if (time == start)
        Showcase.run(mc, p -> {
          put(p, "path", (int) ph[0]);
          put(p, "line", (int) ph[1]);
          if ((boolean) ph[2]) {
            if (!p.getInventory().contains(s -> s.is(Mist.WARDS))) p.getInventory().add(new ItemStack(Foundry.item(Mist.LENS)));
          } else p.getInventory().clearContent();
          p.removeAllEffects();
          if (spot != null) p.teleportTo(p.level().getServer().getLevel(Gehena.KEY), spot.getX() + .5, spot.getY() + 1, spot.getZ() + .5, java.util.Set.of(), -90f, (float) ph[4], true);
          Arts.sync(p);
        });
      if (time == start + 95) Showcase.shot(mc, "sky_" + ph[3]);
    }
    if (time == 180 + PHASES.length * 110 + 10) mc.stop();
  }
}
