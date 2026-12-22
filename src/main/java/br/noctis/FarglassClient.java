package br.noctis;

import com.mojang.blaze3d.pipeline.RenderPipeline;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;

/**
 * The look through the Moon Farglass: a fivefold zoom that closes in over a few ticks, and a scope ring of its own (textures/misc/moon_lens.png)
 * with black outside the circle. Vanilla draws the spyglass scope only for {@code Items.SPYGLASS}, so this is a separate layer. First person only.
 */
final class FarglassClient {
  private FarglassClient() {}

  static final Identifier SCOPE = Identifier.fromNamespaceAndPath("noctis", "textures/misc/moon_lens.png");
  /** How far into the look the glass is, 0 to 1, smoothed with the frame time. */
  private static float eased;

  private static boolean on(Minecraft mc) {
    return mc.player != null && mc.options.getCameraType().isFirstPerson() && GearCraft.looking(mc.player);
  }

  static void fov(ViewportEvent.ComputeFov e) {
    var mc = Minecraft.getInstance();
    eased = on(mc) ? Math.min(1f, eased + .18f) : Math.max(0f, eased - .3f);
    if (eased > 0) e.setFOV(e.getFOV() * Mth.lerp(eased, 1f, GearCraft.FARGLASS_ZOOM));
  }

  static void hud(RegisterGuiLayersEvent e) {
    e.registerAboveAll(Identifier.fromNamespaceAndPath("noctis", "farglass_scope"), (g, delta) -> {
      var mc = Minecraft.getInstance();
      if (eased <= 0 || mc.player == null || !on(mc)) return;
      draw(g, Math.min(1f, eased * 1.1f));
    });
  }

  private static void draw(GuiGraphicsExtractor g, float k) {
    float src = Math.min(g.guiWidth(), g.guiHeight());
    float ratio = Math.min(g.guiWidth() / src, g.guiHeight() / src) * Mth.lerp(k, .5f, 1.125f);
    int size = Mth.floor(src * ratio);
    int left = (g.guiWidth() - size) / 2, top = (g.guiHeight() - size) / 2, right = left + size, bottom = top + size;
    g.blit(RenderPipelines.GUI_TEXTURED, SCOPE, left, top, 0f, 0f, size, size, size, size);
    RenderPipeline fill = RenderPipelines.GUI;
    g.fill(fill, 0, bottom, g.guiWidth(), g.guiHeight(), 0xff000000);
    g.fill(fill, 0, 0, g.guiWidth(), top, 0xff000000);
    g.fill(fill, 0, top, left, bottom, 0xff000000);
    g.fill(fill, right, top, g.guiWidth(), bottom, 0xff000000);
  }
}
