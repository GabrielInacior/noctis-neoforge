package br.noctis;

import net.minecraft.client.gui.GuiGraphicsExtractor;

/** Full viewport dusk with a silhouette cut from stepped roofs. */
final class NightFrame {
  static void draw(GuiGraphicsExtractor g, int w, int h, int pact) {
    int sky =
        switch (pact) {
          case 1 -> 0x580e24;
          case 2 -> 0x183860;
          case 3 -> 0x513125;
          default -> 0x332048;
        };
    g.fill(0, 0, w, h, 0xff090814);
    for (int i = 0; i < 32; i++) g.fill(0, h * i / 32, w, h * (i + 1) / 32, (i * 7 << 24) | sky);
    for (int i = 1; i < w / 3; i++) {
      int x = (i * 1973 ^ i * i * 19) & 0x7fffffff;
      x %= w;
      int y = Math.floorMod(i * i * 127 + 13 * i, h * 3 / 4);
      g.fill(x, y, x + 1, y + 1, i % 7 == 0 ? 0xffce9468 : 0xff704455);
    }
    for (int x = -5; x < w; x += 13) {
      int k = (x + 23) * 131;
      int roof = h - h / 7 - Math.floorMod(k * k, Math.max(1, h / 5));
      g.fill(x, roof, x + 13, h, 0xff100c19);
      for (int j = 0; j < 7; j++)
        g.fill(x + j, roof - 3 * j - 3, x + 13 - j, roof - 3 * j, 0xff100c19);
      g.fill(x + 6, roof - 27, x + 7, roof, 0xff100c19);
      for (int j = 0; j < 3; j++)
        g.fill(x + 3 + j * 3, roof + 4, x + 4 + j * 3, roof + 8, j == 1 ? 0xffe39955 : 0xff813750);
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
