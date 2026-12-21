package br.noctis;

import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;

/**
 * The small drawing kit of the world map screen: the glyph sheet, buttons, switches and the panel look (docs/ATLAS.md section 8). Everything is
 * drawn from fills, the pact panel nine-slice ({@link UiKit}) and two sheets; no widget objects, so a frame allocates nothing here.
 */
final class MapUi {
  private MapUi() {}

  /** The glyph sheet (textures/gui/atlas_ui.png, tools/atlas_icons.py): 11 px cells, the glyph is the middle 9. */
  static final Identifier UI = UiKit.tex("atlas_ui");
  static final int CELL = 11, GLYPHS = 23, SHEET = CELL * GLYPHS;
  static final int G_EYE = 0, G_EYE_OFF = 1, G_TRASH = 2, G_PENCIL = 3, G_PLUS = 4, G_LOCATE = 5, G_FILTER = 6, G_SCROLL = 7, G_SEARCH = 8, G_BOOK = 9, G_LAYERS = 10, G_CLOSE = 11, G_CUBE = 12, G_FLAT = 13,
      G_ROSE = 14, G_CHECK = 15, G_UP = 16, G_DOWN = 17, G_LEFT = 18, G_RIGHT = 19, G_PIN = 20, G_FLAG = 21, G_COG = 22;

  // the colours of the chrome: parchment ink on a dark violet, with the gold of the pact for what is lit
  static final int INK = 0xffe9d9b8, MUTED = 0xffa8998a, DIM = 0xff6f6258, GOLD = 0xffe3ad66, RED = 0xffff8d8d, GREEN = 0xff9cdeb2, PANEL = 0xe0140f18, PANEL_HI = 0xf01e1624, EDGE = 0xff4a3442;

  static void glyph(GuiGraphicsExtractor g, int idx, int x, int y, int tint) {
    g.blit(RenderPipelines.GUI_TEXTURED, UI, x, y, idx * CELL, 0, CELL, CELL, SHEET, CELL, tint);
  }

  /** A glyph centred in a box. */
  static void glyphIn(GuiGraphicsExtractor g, int idx, int x, int y, int w, int h, int tint) {
    glyph(g, idx, x + (w - CELL) / 2, y + (h - CELL) / 2, tint);
  }

  /** The pictures of the map (16 px cells, in colour, never tinted): a place, a mark or a panel button. */
  static final Identifier ART = UiKit.tex("atlas_art");
  static final int ART_CELL = 16;

  /** A picture centred on a point; {@code plate} (an ARGB, 0 for none) puts a dark rounded plate in that colour under it, so the owner's colour survives and a dark picture reads on a dark map. */
  static void art(GuiGraphicsExtractor g, int idx, int cx, int cy, int plate) {
    int x = cx - 8, y = cy - 8;
    if (plate != 0) {
      // a rounded plate in three non overlapping bands (overlapping translucent fills would double up): dark glass under a tint of the owner's colour
      int c = alpha(plate, 0xa8);
      g.fill(x + 3, y, x + 13, y + 1, 0xd0100a14);
      g.fill(x + 3, y + 15, x + 13, y + 16, 0xd0100a14);
      g.fill(x + 1, y + 1, x + 15, y + 15, 0xd0100a14);
      g.fill(x, y + 3, x + 1, y + 13, 0xd0100a14);
      g.fill(x + 15, y + 3, x + 16, y + 13, 0xd0100a14);
      g.fill(x + 2, y + 2, x + 14, y + 14, c);
    }
    g.blit(RenderPipelines.GUI_TEXTURED, ART, x, y, idx * ART_CELL, 0, ART_CELL, ART_CELL, ART_CELL * Atlas.A_COUNT, ART_CELL);
  }

  /** The dark glass behind a block of the chrome: a fill with a thin lit edge, so it reads over bright snow and dark caves alike. */
  static void glass(GuiGraphicsExtractor g, int x, int y, int w, int h, boolean lit) {
    g.fill(x, y, x + w, y + h, lit ? PANEL_HI : PANEL);
    int e = lit ? GOLD : EDGE;
    g.fill(x, y, x + w, y + 1, e);
    g.fill(x, y + h - 1, x + w, y + h, e);
    g.fill(x, y, x + 1, y + h, e);
    g.fill(x + w - 1, y, x + w, y + h, e);
    g.fill(x + 1, y + 1, x + w - 1, y + 2, 0x30ffffff);
  }

  /** A square or wide button: dark glass, lit when hovered or on. Returns nothing; the caller registers the hit. */
  static void button(GuiGraphicsExtractor g, int x, int y, int w, int h, boolean over, boolean on) {
    g.fill(x, y, x + w, y + h, on ? 0xf03a2a1c : over ? 0xf02a2034 : PANEL);
    int e = on ? GOLD : over ? 0xffb89878 : EDGE;
    g.fill(x, y, x + w, y + 1, e);
    g.fill(x, y + h - 1, x + w, y + h, e);
    g.fill(x, y, x + 1, y + h, e);
    g.fill(x + w - 1, y, x + w, y + h, e);
    if (over || on) g.fill(x + 1, y + 1, x + w - 1, y + 2, 0x30ffffff);
  }

  /** A switch: a small box with a tick when on. */
  static void box(GuiGraphicsExtractor g, int x, int y, boolean on, boolean over) {
    g.fill(x, y, x + 9, y + 9, over ? 0xff3a2e48 : 0xff231a2c);
    int e = on ? GOLD : over ? 0xffb89878 : 0xff5a4658;
    g.fill(x, y, x + 9, y + 1, e);
    g.fill(x, y + 8, x + 9, y + 9, e);
    g.fill(x, y, x + 1, y + 9, e);
    g.fill(x + 8, y, x + 9, y + 9, e);
    if (on) glyph(g, G_CHECK, x - 1, y - 1, GOLD);
  }

  /** A thin scroll bar along the right edge of a list. */
  static void scrollbar(GuiGraphicsExtractor g, int x, int y, int h, int scroll, int max, int view) {
    if (max <= 0) return;
    g.fill(x, y, x + 2, y + h, 0x60000000);
    int bar = Math.max(10, h * view / (view + max));
    int by = y + (h - bar) * scroll / max;
    g.fill(x, by, x + 2, by + bar, 0xffa88c6c);
  }

  /** A line of text cut to a width with an ellipsis, so a long name or a long translation never runs into its neighbour. */
  static String fit(Font font, String s, int w) {
    return UiKit.fit(font, s, w);
  }

  /** A distance for a label: "93 m", "1.2 km". */
  static String distance(double blocks) {
    if (blocks < 1000) return Math.round(blocks) + " m";
    return String.format(java.util.Locale.ROOT, "%.1f km", blocks / 1000.0);
  }

  /** A colour with its alpha replaced. */
  static int alpha(int argb, int a) {
    return a << 24 | argb & 0xffffff;
  }
}
