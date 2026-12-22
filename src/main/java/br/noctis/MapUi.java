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

  // the ink of the chrome is the neutral palette; its surfaces are the reader's material (docs/UI.md)
  static final int INK = Skin.MORTAL.bright(), MUTED = Skin.MORTAL.muted(), DIM = Skin.MORTAL.faint(), GOLD = Skin.MORTAL.accent(), RED = Skin.BAD, GREEN = Skin.GOOD, EDGE = Skin.MORTAL.metalDark();

  static Skin skin() {
    return Skin.of(NoctisClient.current == null ? 0 : NoctisClient.current.path());
  }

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

  /** The surface behind a block of the chrome, so it reads over bright snow and dark caves alike; {@code lit} is the raised card of a selection. */
  static void glass(GuiGraphicsExtractor g, int x, int y, int w, int h, boolean lit) {
    if (lit) UiKit.card(g, skin(), x, y, w, h, false, true);
    else UiKit.pane(g, skin(), x, y, w, h);
  }

  /** A square or wide button. Returns nothing; the caller registers the hit. */
  static void button(GuiGraphicsExtractor g, int x, int y, int w, int h, boolean over, boolean on) {
    UiKit.part(g, skin(), on ? over ? UiKit.Part.BUTTON_PRIMARY_HOVER : UiKit.Part.BUTTON_PRIMARY : over ? UiKit.Part.BUTTON_HOVER : UiKit.Part.BUTTON, x, y, w, h);
  }

  /** A switch: a small box with a tick when on. */
  static void box(GuiGraphicsExtractor g, int x, int y, boolean on, boolean over) {
    UiKit.check(g, skin(), x, y, on);
    if (over) g.fill(x, y + 10, x + 9, y + 11, skin().metalLight());
  }

  /** A thin scroll bar along the right edge of a list. */
  static void scrollbar(GuiGraphicsExtractor g, int x, int y, int h, int scroll, int max, int view) {
    UiKit.scrollbar(g, skin(), x, y, h, scroll, max, view);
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
