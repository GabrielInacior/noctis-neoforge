package br.noctis;

import net.minecraft.client.gui.GuiGraphicsExtractor;

/** Pact landscapes match the active oath, even in a preview. */
final class NightFrame {
  static void draw(GuiGraphicsExtractor g, int w, int h, int pact) {
    var active = NoctisClient.current;
    draw(g, w, h, pact, active != null && active.path() == pact ? active.line() : -1);
  }

  static void draw(GuiGraphicsExtractor g, int w, int h, int pact, int line) {
    if (pact <= 0) {
      g.fill(0, 0, w, h, Skin.MORTAL.well());
      return;
    }
    int id = line >= 0 && Bloodline.pact(line) == pact ? line : Bloodline.first(pact);
    var key = UiKit.tex("oaths/" + Bloodline.LINES[id].id());
    g.blit(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, key, 0, 0, 0, 0, w, h, w, h);
    g.fill(0, 0, w, h, 0x90060309);
  }
}
