package br.noctis;

import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;

/**
 * Shared UI art. Each pact has its own 9-slice panel (32x32, 8px corners) and HUD frame; every
 * art has a 16x16 icon in textures/gui/arts.png, row-major in Arts.ALL order, 16 per row.
 * Everything falls back to flat fills while a texture is missing.
 */
final class UiKit {
  static final Map<String, Boolean> HAS = new HashMap<>();

  static Identifier tex(String path) {
    return Identifier.fromNamespaceAndPath("noctis", "textures/gui/" + path + ".png");
  }

  static boolean has(String path) {
    return HAS.computeIfAbsent(path, p -> Minecraft.getInstance().getResourceManager().getResource(tex(p)).isPresent());
  }

  static void blit(GuiGraphicsExtractor g, String sheet, int x, int y, int u, int v, int w, int h, int tw, int th) {
    g.blit(RenderPipelines.GUI_TEXTURED, tex(sheet), x, y, u, v, w, h, tw, th);
  }

  /** A 9-slice panel in the pact's style. style: 0 plain, 1 highlighted, 2 dim. */
  static void panel(GuiGraphicsExtractor g, int pact, int style, int x, int y, int w, int h) {
    String sheet = "panel_" + Math.max(1, pact);
    if (!has(sheet)) {
      g.fill(x, y, x + w, y + h, style == 1 ? 0xffe3ad66 : 0xff4a3442);
      g.fill(x + 1, y + 1, x + w - 1, y + h - 1, style == 2 ? 0xff100c16 : 0xff1a1222);
      return;
    }
    int v = style * 32, c = 8;
    // corners
    blit(g, sheet, x, y, 0, v, c, c, 32, 96);
    blit(g, sheet, x + w - c, y, 32 - c, v, c, c, 32, 96);
    blit(g, sheet, x, y + h - c, 0, v + 32 - c, c, c, 32, 96);
    blit(g, sheet, x + w - c, y + h - c, 32 - c, v + 32 - c, c, c, 32, 96);
    // edges and centre, tiled
    for (int xx = x + c; xx < x + w - c; xx += 16) {
      int ww = Math.min(16, x + w - c - xx);
      blit(g, sheet, xx, y, c, v, ww, c, 32, 96);
      blit(g, sheet, xx, y + h - c, c, v + 32 - c, ww, c, 32, 96);
    }
    for (int yy = y + c; yy < y + h - c; yy += 16) {
      int hh = Math.min(16, y + h - c - yy);
      blit(g, sheet, x, yy, 0, v + c, c, hh, 32, 96);
      blit(g, sheet, x + w - c, yy, 32 - c, v + c, c, hh, 32, 96);
      for (int xx = x + c; xx < x + w - c; xx += 16)
        blit(g, sheet, xx, yy, c, v + c, Math.min(16, x + w - c - xx), hh, 32, 96);
    }
  }

  /** The 16x16 icon of an art, or a coloured mark when the sheet is missing. */
  static void art(GuiGraphicsExtractor g, int artIndex, int x, int y, int fallback) {
    if (artIndex >= 0 && has("arts")) {
      int rows = (Arts.ALL.size() + 15) / 16;
      blit(g, "arts", x, y, (artIndex % 16) * 16, (artIndex / 16) * 16, 16, 16, 256, rows * 16);
    } else g.fill(x + 4, y + 4, x + 12, y + 12, fallback);
  }
}
