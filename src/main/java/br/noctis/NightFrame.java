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
      g.fill(0, 0, w, h, 0xff160f21);
    } else {
      int id = line >= 0 && Bloodline.pact(line) == pact ? line : Bloodline.first(pact);
      var key = UiKit.tex("oaths/" + Bloodline.LINES[id].id());
      g.blit(
          net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, key, 0, 0, 0, 0, w, h, w, h);
      g.fill(0, 0, w, h, 0x52080410);
    }
    for (int side : new int[] {0, 1}) {
      int x = side == 0 ? 3 : w - 4, y = side == 0 ? 3 : h - 4;
      g.fill(x, 3, x + 1, h - 3, 0xff8d6146);
      g.fill(3, y, w - 3, y + 1, 0xff8d6146);
      for (int cy : new int[] {8, h - 9}) {
        int cx = side == 0 ? 8 : w - 9;
        for (int i = -4; i <= 4; i++) {
          int a = 4 - Math.abs(i);
          g.fill(cx - a, cy + i, cx + a + 1, cy + i + 1, 0xffdaa968);
          if (a > 0) g.fill(cx - a + 1, cy + i, cx + a, cy + i + 1, 0xff701832);
        }
        g.fill(cx, cy - 1, cx + 1, cy + 1, 0xffffdfa2);
      }
    }
  }
}
