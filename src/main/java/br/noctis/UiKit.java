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

  /** The identifiers of the GUI sheets, made once: a panel draws dozens of tiles from one sheet and used to build (and validate) the same Identifier for each. */
  private static final java.util.concurrent.ConcurrentHashMap<String, Identifier> TEX = new java.util.concurrent.ConcurrentHashMap<>();

  static Identifier tex(String path) {
    var id = TEX.get(path);
    if (id == null) TEX.put(path, id = Identifier.fromNamespaceAndPath("noctis", "textures/gui/" + path + ".png"));
    return id;
  }

  private static final String[] PANELS = {"panel_1", "panel_1", "panel_2", "panel_3", "panel_4", "panel_5", "panel_6", "panel_7"};

  static boolean has(String path) {
    return HAS.computeIfAbsent(path, p -> Minecraft.getInstance().getResourceManager().getResource(tex(p)).isPresent());
  }

  private record SplitKey(String text, int width) {}

  private static final java.util.HashMap<SplitKey, java.util.List<net.minecraft.util.FormattedCharSequence>> SPLITS = new java.util.HashMap<>();

  /**
   * {@code font.split} of a plain text, remembered. The screens wrap the same few texts every frame (the words under the Bonds graph, the help of a
   * slot, the doctrine texts), and each wrap builds a component, walks the glyphs and allocates the rows. The key is the final text of the language
   * in use and the width, so a change of language or window gives other keys; the cache is cleared on every resource reload, when the font can change,
   * and when it holds 600 texts. Render thread only.
   */
  static java.util.List<net.minecraft.util.FormattedCharSequence> split(net.minecraft.client.gui.Font font, String text, int width) {
    var key = new SplitKey(text, width);
    var rows = SPLITS.get(key);
    if (rows == null) {
      if (SPLITS.size() >= 600) SPLITS.clear();
      rows = font.split(net.minecraft.network.chat.Component.literal(text), width);
      SPLITS.put(key, rows);
    }
    return rows;
  }

  static void dropSplits() {
    SPLITS.clear();
  }

  static void blit(GuiGraphicsExtractor g, String sheet, int x, int y, int u, int v, int w, int h, int tw, int th) {
    g.blit(RenderPipelines.GUI_TEXTURED, tex(sheet), x, y, u, v, w, h, tw, th);
  }

  /**
   * A 9-slice panel in the pact's style. style: 0 plain, 1 highlighted, 2 dim.
   *
   * <p>A panel is one blit of a texture baked for its size ({@link PanelBake}). When that is not possible it is drawn as tiles, and then the
   * panel is up to several hundred tiles, and the GUI layering of the game puts every new element above the highest element it overlaps
   * by comparing it with <i>all</i> the elements of its stratum: tiles that touch but do not overlap never find an overlap, so each tile was
   * compared with every tile before it (a full-screen panel was 43 percent of the render thread, docs/PERFORMANCE.md). A new stratum after each
   * row, and one when the panel is done, keeps the comparisons to a row and keeps the content drawn on top from being compared with the tiles.
   * Nothing moves: a later stratum is drawn above an earlier one, and the content was always drawn after the panel.
   */
  static void panel(GuiGraphicsExtractor g, int pact, int style, int x, int y, int w, int h) {
    String sheet = PANELS[Math.clamp(pact, 1, PANELS.length - 1)];
    if (!has(sheet)) {
      g.fill(x, y, x + w, y + h, style == 1 ? 0xffe3ad66 : 0xff4a3442);
      g.fill(x + 1, y + 1, x + w - 1, y + h - 1, style == 2 ? 0xff100c16 : 0xff1a1222);
      return;
    }
    var baked = PanelBake.get(sheet, style, w, h);
    if (baked != null) {
      g.blit(RenderPipelines.GUI_TEXTURED, baked, x, y, 0, 0, w, h, w, h);
      return;
    }
    var t = tex(sheet);
    var p = RenderPipelines.GUI_TEXTURED;
    int v = style * 32, c = 8;
    // corners
    g.blit(p, t, x, y, 0, v, c, c, 32, 96);
    g.blit(p, t, x + w - c, y, 32 - c, v, c, c, 32, 96);
    g.blit(p, t, x, y + h - c, 0, v + 32 - c, c, c, 32, 96);
    g.blit(p, t, x + w - c, y + h - c, 32 - c, v + 32 - c, c, c, 32, 96);
    // edges and centre, tiled
    for (int xx = x + c; xx < x + w - c; xx += 16) {
      int ww = Math.min(16, x + w - c - xx);
      g.blit(p, t, xx, y, c, v, ww, c, 32, 96);
      g.blit(p, t, xx, y + h - c, c, v + 32 - c, ww, c, 32, 96);
    }
    boolean big = w * h > 64 * 40;
    for (int yy = y + c; yy < y + h - c; yy += 16) {
      int hh = Math.min(16, y + h - c - yy);
      g.blit(p, t, x, yy, 0, v + c, c, hh, 32, 96);
      g.blit(p, t, x + w - c, yy, 32 - c, v + c, c, hh, 32, 96);
      for (int xx = x + c; xx < x + w - c; xx += 16) g.blit(p, t, xx, yy, c, v + c, Math.min(16, x + w - c - xx), hh, 32, 96);
      if (big) g.nextStratum();
    }
    if (big) g.nextStratum();
  }

  static final String[] NAV = {T.n("Pact Menu"), T.n("Blood Web"), T.n("Arts"), T.n("Guide"), T.n("Path")};

  static net.minecraft.client.KeyMapping navKey(int i) {
    return i == 0 ? NoctisClient.BOOK : i == 1 ? NoctisClient.WEB : i == 2 ? NoctisClient.LIBRARY : i == 3 ? NoctisClient.GUIDE : NoctisClient.PATH;
  }

  /** Width of the shared navigation bar, for layouts that need to leave room for it. */
  static int navWidth(net.minecraft.client.gui.Font font) {
    int w = 0;
    for (int i = 0; i < NAV.length; i++) w += tabWidth(font, i) + 3;
    return w - 3;
  }

  static int tabWidth(net.minecraft.client.gui.Font font, int i) {
    return font.width(TC.s(NAV[i])) + 14 + keyWidth(font, i) + 6;
  }

  static int keyWidth(net.minecraft.client.gui.Font font, int i) {
    return Math.max(9, font.width(navKey(i).getTranslatedKeyMessage().getString()) + 4);
  }

  /**
   * The bar of shortcuts shared by the Grimoire, Blood Web, Art Library and Guide: one tab per screen,
   * each with its key on a keycap. Returns the tab under the mouse, or -1.
   */
  static int nav(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, int pact, int current, int mx, int my, int x, int y) {
    int hot = -1;
    for (int i = 0; i < NAV.length; i++) {
      int w = tabWidth(font, i);
      boolean over = mx >= x && mx < x + w && my >= y && my < y + 16;
      if (over) hot = i;
      panel(g, pact, i == current ? 1 : over ? 0 : 2, x, y, w, 16);
      g.text(font, TC.s(NAV[i]), x + 7, y + 4, i == current ? 0xffffe5b4 : over ? 0xffffe5b4 : 0xffac91a2, false);
      String key = navKey(i).getTranslatedKeyMessage().getString();
      int kw = keyWidth(font, i), kx = x + w - kw - 6;
      g.fill(kx, y + 3, kx + kw, y + 13, 0xff2a1d2c);
      g.fill(kx, y + 12, kx + kw, y + 13, 0xff120c16);
      g.centeredText(font, net.minecraft.network.chat.Component.literal(key), kx + kw / 2, y + 4, i == current ? 0xffe3ad66 : 0xff8a7a8a);
      x += w + 3;
    }
    return hot;
  }

  /** Opens one of the four Noctis screens (the Pact Menu, Blood Web, Art Library and the Guide). */
  static void go(int target, int pact) {
    var mc = Minecraft.getInstance();
    if (target == 0) {
      mc.setScreen(null);
      NoctisClient.command("");
    } else if (target == 1) mc.setScreen(new WebScreen());
    else if (target == 3) GuideScreen.open(null);
    else if (target == 4) mc.setScreen(new ProgressScreen(pact));
    else mc.setScreen(new ArtScreen(pact));
  }

  /** Switches screens when one of the three shortcut keys is pressed; true if handled. */
  static boolean navKey(net.minecraft.client.input.KeyEvent e, int current, int pact) {
    for (int i = 0; i < NAV.length; i++)
      if (navKey(i).matches(e)) {
        if (i == current) Minecraft.getInstance().setScreen(null);
        else go(i, pact);
        return true;
      }
    if (NoctisClient.CYCLE.matches(e)) {
      // The cycle key moves through the four screens.
      go((current + 1) % NAV.length, pact);
      return true;
    }
    return false;
  }

  /** The 16x16 icon of an art, or a coloured mark when the sheet is missing. */
  static void art(GuiGraphicsExtractor g, int artIndex, int x, int y, int fallback) {
    if (artIndex >= 0 && has("arts")) {
      int rows = (Arts.ALL.size() + 15) / 16;
      blit(g, "arts", x, y, (artIndex % 16) * 16, (artIndex / 16) * 16, 16, 16, 256, rows * 16);
    } else g.fill(x + 4, y + 4, x + 12, y + 12, fallback);
  }

  // ---------------------------------------------------------------------------------------------
  // Reusable widgets for the full-screen menus (the Guide uses them first; the other screens follow).
  // ---------------------------------------------------------------------------------------------

  /** A thin scroll bar: {@code pos} and {@code max} are in pixels of content, {@code view} the visible height. */
  static void scrollbar(GuiGraphicsExtractor g, int x, int y, int h, int pos, int max, int view) {
    if (max <= 0) return;
    g.fill(x, y, x + 3, y + h, 0xff120c16);
    int knob = Math.max(10, h * view / (view + max));
    int ky = y + (h - knob) * Math.clamp(pos, 0, max) / max;
    g.fill(x, ky, x + 3, ky + knob, 0xff8d6146);
    g.fill(x, ky, x + 2, ky + knob - 1, 0xffdaa968);
  }

  /** A pact-styled button with a centred label. Returns whether the mouse is over it. */
  static boolean button(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, int pact, String label, int x, int y, int w, int h, int mx, int my, boolean enabled) {
    boolean over = enabled && mx >= x && mx < x + w && my >= y && my < y + h;
    panel(g, pact, over ? 1 : enabled ? 0 : 2, x, y, w, h);
    g.centeredText(font, net.minecraft.network.chat.Component.literal(label), x + w / 2, y + (h - 8) / 2, over ? 0xffffe5b4 : enabled ? 0xffd3c1bf : 0xff7a6a7a);
    return over;
  }

  /** A small keycap showing a key name, as in the navigation bar. */
  static int keycap(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, String key, int x, int y, int color) {
    int w = Math.max(9, font.width(key) + 4);
    g.fill(x, y, x + w, y + 10, 0xff2a1d2c);
    g.fill(x, y + 9, x + w, y + 10, 0xff120c16);
    g.centeredText(font, net.minecraft.network.chat.Component.literal(key), x + w / 2, y + 1, color);
    return w;
  }

  /** Cuts text to a pixel width and marks the cut with an ellipsis, so a long title never just stops mid-word. */
  static String fit(net.minecraft.client.gui.Font font, String s, int w) {
    if (font.width(s) <= w) return s;
    int e = font.width("...");
    return font.plainSubstrByWidth(s, Math.max(0, w - e)) + "...";
  }

  /** Frame behind a text box. The box itself is a vanilla EditBox drawn without its own border. */
  static void searchBox(GuiGraphicsExtractor g, int pact, int x, int y, int w, int h, boolean focused) {
    panel(g, pact, focused ? 1 : 2, x, y, w, h);
  }

  /**
   * A simple table of single-line cells: a header row in gold, zebra rows, columns of the given widths.
   * Returns the height used. Longer text is cut to fit its column.
   */
  static int table(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, int x, int y, int[] widths, String[] head, java.util.List<String[]> rows) {
    int total = 0;
    for (int w : widths) total += w;
    int yy = y;
    if (head != null) {
      g.fill(x, yy, x + total, yy + 12, 0xff2a1d2c);
      int cx = x;
      for (int c = 0; c < widths.length; c++) {
        g.text(font, fit(font, head[c], widths[c] - 6), cx + 3, yy + 2, 0xffe3ad66, false);
        cx += widths[c];
      }
      yy += 12;
    }
    int n = 0;
    for (var row : rows) {
      if (n++ % 2 == 0) g.fill(x, yy, x + total, yy + 12, 0x20ffe5b4);
      int cx = x;
      for (int c = 0; c < widths.length; c++) {
        g.text(font, fit(font, row[c], widths[c] - 6), cx + 3, yy + 2, 0xffd3c1bf, false);
        cx += widths[c];
      }
      yy += 12;
    }
    return yy - y;
  }
}
