package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;

final class Vitals {
  static final Identifier ICONS =
      Identifier.fromNamespaceAndPath("noctis", "textures/gui/vitals.png");

  static void food(RenderGuiLayerEvent.Pre e) {
    if (!e.getName().equals(VanillaGuiLayers.FOOD_LEVEL)) return;
    var mc = Minecraft.getInstance();
    var p = mc.player;
    var a = NoctisClient.current;
    if (p == null
        || a == null
        || mc.options.hideGui
        || p.isSpectator()
        || p.isCreative()
        || p.isPassenger()
        || a.path() == 0
        || a.path() == 3) return;
    boolean wolf = a.path() == 2;
    var g = e.getGuiGraphics();
    int y = g.guiHeight() - mc.gui.rightHeight, x = g.guiWidth() / 2 + 91;
    int cap = a.cap();
    int units = (int) Math.ceil(a.energy() * 20.0 / cap);
    for (int r = 0; r < (wolf ? 2 : 1); r++) {
      int row = !wolf ? 0 : r == 0 ? 1 : 2;
      for (int i = 0; i < 10; i++) {
        int value = Math.clamp((row == 1 ? p.getFoodData().getFoodLevel() : units) - i * 2, 0, 2);
        int pulse = value == 0 && i == 0 && p.tickCount % 20 < 6 ? 1 : 0;
        g.blit(
            RenderPipelines.GUI_TEXTURED,
            ICONS,
            x - 9 - i * 8,
            y - r * 10 - pulse,
            value * 9,
            row * 9,
            9,
            9,
            27,
            27);
      }
    }
    mc.gui.rightHeight += wolf ? 20 : 10;
    e.setCanceled(true);
  }
}
