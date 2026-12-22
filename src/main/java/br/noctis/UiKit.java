package br.noctis;

import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;

/**
 * The components of every Noctis screen (docs/UI.md): window, well, pane, card, button, tab, row, chip, keycap, bar, scrollbar, divider and
 * tooltip, each with its own art in textures/gui/ui/&lt;skin&gt;.png (tools/ui_kit.py) and its colours in {@link Skin}. Screens draw with these and
 * make no frames of their own. Every art has a 16x16 icon in textures/gui/arts.png, row-major in Arts.ALL order, 16 per row.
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

  // ------------------------------------------------------------------ the components (docs/UI.md; art in tools/ui_kit.py)

  /** A component of the sheet textures/gui/ui/&lt;skin&gt;.png. The order is the cell order of tools/ui_kit.py. */
  enum Part {
    BUTTON, BUTTON_HOVER, BUTTON_DOWN, BUTTON_OFF, BUTTON_PRIMARY, BUTTON_PRIMARY_HOVER, CARD, CARD_HOVER, CARD_ON, WELL, PANE, TAB, TOOLTIP,
    CHIP, KEYCAP, WELL_FOCUS;

    final int u = ordinal() % 5 * 24, v = 54 + ordinal() / 5 * 24;
  }

  private static final int SHEET_W = 128, SHEET_H = 152;

  private static String sheet(Skin s) {
    return "ui/" + s.name();
  }

  /**
   * A nine-slice, as one blit of a texture baked for its size ({@link PanelBake}). When that is not possible it is drawn as tiles. The GUI puts
   * every new element above the highest element it overlaps by comparing it with all of its stratum, and tiles that only touch are compared with
   * every tile before them (docs/PERFORMANCE.md): a new stratum after each row, and one when the component is done, keeps that to a row.
   */
  private static void nine(GuiGraphicsExtractor g, String sheet, int u, int v, int size, int b, int x, int y, int w, int h) {
    if (w <= 0 || h <= 0) return;
    var baked = PanelBake.get(sheet, u, v, size, b, w, h);
    if (baked != null) {
      g.blit(RenderPipelines.GUI_TEXTURED, baked, x, y, 0, 0, w, h, w, h);
      return;
    }
    int bx = Math.min(b, w / 2), by = Math.min(b, h / 2), c = size - 2 * b;
    for (int dy = 0; dy < h; ) {
      boolean top = dy < by, foot = dy >= h - by;
      int sv = top ? dy : foot ? size - (h - dy) : b, th = top ? by - dy : foot ? h - dy : Math.min(c, h - by - dy);
      for (int dx = 0; dx < w; ) {
        boolean left = dx < bx, right = dx >= w - bx;
        int su = left ? dx : right ? size - (w - dx) : b, tw = left ? bx - dx : right ? w - dx : Math.min(c, w - bx - dx);
        blit(g, sheet, x + dx, y + dy, u + su, v + sv, tw, th, SHEET_W, SHEET_H);
        dx += tw;
      }
      dy += th;
      if (w * h > 64 * 40) g.nextStratum();
    }
  }

  static void part(GuiGraphicsExtractor g, Skin s, Part p, int x, int y, int w, int h) {
    nine(g, sheet(s), p.u, p.v, 22, 3, x, y, w, h);
  }

  /** The window: the only ornate element of a screen. Content starts {@link #PAD} pixels in. */
  static void window(GuiGraphicsExtractor g, Skin s, int x, int y, int w, int h) {
    nine(g, sheet(s), 0, 0, 52, 10, x, y, w, h);
    blit(g, sheet(s), x + (w - 13) / 2, y, 54, 0, 13, 9, SHEET_W, SHEET_H);
  }

  /** The window's padding: nothing is drawn closer to its edge than this. */
  static final int PAD = 10;

  /** The dim laid over the world behind a window. */
  static void shade(GuiGraphicsExtractor g, int width, int height) {
    g.fill(0, 0, width, height, 0xb0050308);
  }

  /**
   * The one box of the HUD: a translucent plate in the pact's material with its corners cut, an optional 2 pixel accent bar at the left and no
   * frame. {@code alpha} is the plate's opacity (0-255).
   */
  static void hud(GuiGraphicsExtractor g, int x, int y, int w, int h, int accent, int alpha) {
    var s = Skin.of(NoctisClient.current == null ? 0 : NoctisClient.current.path());
    int c = Skin.alpha(s.outline(), alpha), rim = Skin.alpha(s.metalDark(), alpha);
    g.fill(x + 1, y + 1, x + w - 1, y + h - 1, c);
    g.fill(x + 1, y, x + w - 1, y + 1, rim);
    g.fill(x + 1, y + h - 1, x + w - 1, y + h, rim);
    g.fill(x, y + 1, x + 1, y + h - 1, rim);
    g.fill(x + w - 1, y + 1, x + w, y + h - 1, rim);
    if (accent != 0) g.fill(x + 1, y + 2, x + 2, y + h - 2, accent);
  }

  /** A recessed content area. */
  static void well(GuiGraphicsExtractor g, Skin s, int x, int y, int w, int h) {
    part(g, s, Part.WELL, x, y, w, h);
  }

  /** The surface under a tab strip (or a plain raised area). */
  static void pane(GuiGraphicsExtractor g, Skin s, int x, int y, int w, int h) {
    part(g, s, Part.PANE, x, y, w, h);
  }

  static void card(GuiGraphicsExtractor g, Skin s, int x, int y, int w, int h, boolean on, boolean over) {
    part(g, s, on ? Part.CARD_ON : over ? Part.CARD_HOVER : Part.CARD, x, y, w, h);
  }

  /** A button with a centred label. Returns whether the mouse is over it. */
  static boolean button(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, Skin s, String label, int x, int y, int w, int h, int mx, int my, boolean enabled) {
    boolean over = enabled && inside(mx, my, x, y, w, h);
    part(g, s, !enabled ? Part.BUTTON_OFF : over ? Part.BUTTON_HOVER : Part.BUTTON, x, y, w, h);
    caption(g, font, label, x, y, w, h, !enabled ? s.faint() : over ? s.bright() : s.text());
    return over;
  }

  /** The one action a screen wants you to take. */
  static boolean primary(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, Skin s, String label, int x, int y, int w, int h, int mx, int my) {
    boolean over = inside(mx, my, x, y, w, h);
    part(g, s, over ? Part.BUTTON_PRIMARY_HOVER : Part.BUTTON_PRIMARY, x, y, w, h);
    caption(g, font, label, x, y, w, h, s.bright());
    return over;
  }

  /** A label centred in a box; a translation that is too long is scaled down to 75 percent and then cut. */
  static void caption(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, String label, int x, int y, int w, int h, int color) {
    int tw = font.width(label), room = w - 6;
    if (tw <= room) {
      g.text(font, label, x + (w - tw + 1) / 2, y + (h - 8) / 2, color, false);
      return;
    }
    float k = room / (float) tw;
    // a tall enough widget takes two lines before the words get small
    if (k < .75f && h >= 18) {
      var rows = split(font, label, room);
      if (rows.size() == 2) {
        for (int i = 0; i < 2; i++) g.text(font, rows.get(i), x + (w - font.width(rows.get(i))) / 2, y + (h - 18) / 2 + i * 9, color, false);
        return;
      }
    }
    g.pose().pushMatrix();
    g.pose().translate(x + w / 2f, y + h / 2f);
    g.pose().scale(k, k);
    g.text(font, label, -tw / 2, -4, color, false);
    g.pose().popMatrix();
  }

  static boolean inside(double mx, double my, int x, int y, int w, int h) {
    return mx >= x && mx < x + w && my >= y && my < y + h;
  }

  /** The height of a tab. The pane it opens starts at {@code y + TAB_H - 2}, so the selected tab runs into it. */
  static final int TAB_H = 16;

  /**
   * One tab: the selected one is the same surface as the pane below, the others are only words (a wash on hover). Draw the pane first.
   */
  static void tab(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, Skin s, String label, int x, int y, int w, boolean selected, boolean over) {
    if (selected) part(g, s, Part.TAB, x, y, w, TAB_H);
    else if (over) g.fill(x + 1, y + 2, x + w - 1, y + TAB_H - 3, Skin.alpha(s.metalLight(), 0x1c));
    caption(g, font, label, x, y, w, TAB_H - 1, selected || over ? s.bright() : s.muted());
  }

  /** A list row: no border; a wash on hover, a wash and a 2 pixel accent bar when selected. */
  static void row(GuiGraphicsExtractor g, Skin s, int x, int y, int w, int h, boolean selected, boolean over) {
    if (selected) {
      g.fill(x, y, x + w, y + h, Skin.alpha(s.metalLight(), 0x26));
      g.fill(x, y, x + 1, y + h, s.metalLight());
      g.fill(x + 1, y, x + 2, y + h, s.metal());
    } else if (over) g.fill(x, y, x + w, y + h, Skin.alpha(s.metalLight(), 0x14));
  }

  /** A small rounded label; returns its width. */
  static int chip(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, Skin s, String text, int x, int y, int color) {
    int w = font.width(text) + 9;
    part(g, s, Part.CHIP, x, y, w, 13);
    g.text(font, text, x + 5, y + 3, color, false);
    return w;
  }

  static int keyWidth(net.minecraft.client.gui.Font font, String key) {
    return Math.max(10, font.width(key) + 5);
  }

  /** A small quiet keycap showing a key name. Returns its width. */
  static int keycap(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, Skin s, String key, int x, int y) {
    int w = keyWidth(font, key);
    part(g, s, Part.KEYCAP, x, y, w, 11);
    g.text(font, key, x + (w - font.width(key) + 1) / 2, y + 2, s.muted(), false);
    return w;
  }

  /** A progress bar in a shallow groove. */
  static void bar(GuiGraphicsExtractor g, Skin s, int x, int y, int w, int h, double frac, int color) {
    g.fill(x, y, x + w, y + h, 0x90000000 | (s.outline() & 0xffffff));
    g.fill(x, y + h, x + w, y + h + 1, Skin.alpha(s.cardTop(), 0xc0));
    int f = (int) Math.round(w * Math.clamp(frac, 0, 1));
    if (f <= 0) return;
    g.fill(x, y, x + f, y + h, color);
    g.fill(x, y, x + f, y + 1, QuickCast.lift(color, .35f));
    if (h > 3) g.fill(x, y + h - 1, x + f, y + h, QuickCast.lift(color, -.3f));
  }

  /** A row of small square pips, {@code on} of {@code max} filled. */
  static void pips(GuiGraphicsExtractor g, Skin s, int x, int y, int on, int max, int color) {
    for (int i = 0; i < max; i++) {
      int px = x + i * 7;
      g.fill(px, y, px + 5, y + 5, 0x90000000 | (s.outline() & 0xffffff));
      if (i < on) {
        g.fill(px + 1, y + 1, px + 4, y + 4, color);
        g.fill(px + 1, y + 1, px + 3, y + 2, QuickCast.lift(color, .4f));
      } else g.fill(px + 1, y + 4, px + 5, y + 5, Skin.alpha(s.cardTop(), 0xc0));
    }
  }

  static void check(GuiGraphicsExtractor g, Skin s, int x, int y, boolean on) {
    blit(g, sheet(s), x, y, on ? 64 : 54, 20, 9, 9, SHEET_W, SHEET_H);
  }

  /** The 8x10 padlock. */
  static void lock(GuiGraphicsExtractor g, Skin s, int x, int y) {
    blit(g, sheet(s), x, y, 74, 20, 8, 10, SHEET_W, SHEET_H);
  }

  /** The 7x7 close mark. */
  static void cross(GuiGraphicsExtractor g, Skin s, int x, int y) {
    blit(g, sheet(s), x, y, 84, 20, 7, 7, SHEET_W, SHEET_H);
  }

  /** An 18x18 item slot. */
  static void slot(GuiGraphicsExtractor g, Skin s, int x, int y) {
    blit(g, sheet(s), x, y, 94, 20, 18, 18, SHEET_W, SHEET_H);
  }

  /** A plain 1 pixel rule. */
  static void rule(GuiGraphicsExtractor g, Skin s, int x, int y, int w) {
    g.fill(x, y, x + w, y + 1, Skin.alpha(s.metalDark(), 0xb0));
  }

  /** A rule with the small central motif of the material. Use sparingly: once under a window title. */
  static void divider(GuiGraphicsExtractor g, Skin s, int x, int y, int w) {
    int mid = x + w / 2;
    rule(g, s, x, y, mid - 7 - x);
    rule(g, s, mid + 7, y, x + w - mid - 7);
    blit(g, sheet(s), mid - 4, y - 2, 54, 12, 9, 5, SHEET_W, SHEET_H);
  }

  /** A section heading: the accent colour and a short rule under it. Returns the y of the first line below. */
  static int heading(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, Skin s, String text, int x, int y, int w) {
    shrunk(g, font, text, x, y, w, s.accent());
    rule(g, s, x, y + 10, w);
    return y + 14;
  }

  /** The tooltip style of a material: sprites noctis:tooltip/&lt;name&gt;_background and _frame. */
  static Identifier tip(Skin s) {
    return Identifier.fromNamespaceAndPath("noctis", s.name());
  }

  static void tooltip(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, Skin s, java.util.List<net.minecraft.network.chat.Component> lines, int mx, int my) {
    var rows = new java.util.ArrayList<net.minecraft.util.FormattedCharSequence>();
    for (var line : lines) rows.addAll(font.split(line, Math.max(120, Math.min(220, g.guiWidth() / 2))));
    g.setTooltipForNextFrame(font, rows, mx, my, tip(s));
  }

  static void tooltip(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, Skin s, String text, int mx, int my) {
    tooltip(g, font, s, java.util.List.of(net.minecraft.network.chat.Component.literal(text)), mx, my);
  }

  static final String[] NAV = {T.n("Pact Menu"), T.n("Blood Web"), T.n("Arts"), T.n("Guide"), T.n("Path")};

  static net.minecraft.client.KeyMapping navKey(int i) {
    return i == 0 ? NoctisClient.BOOK : i == 1 ? NoctisClient.WEB : i == 2 ? NoctisClient.LIBRARY : i == 3 ? NoctisClient.GUIDE : NoctisClient.PATH;
  }

  private static boolean offered(int i) {
    var l = NoctisClient.current;
    return Menus.allowed(i, l == null ? 0 : l.path(), l == null ? -1 : l.line());
  }

  private static String keyName(net.minecraft.client.KeyMapping key) {
    return key.isUnbound() ? "" : key.getTranslatedKeyMessage().getString();
  }

  /** Width of the shared navigation bar, for layouts that need to leave room for it. */
  static int navWidth(net.minecraft.client.gui.Font font) {
    int w = 0;
    for (int i = 0; i < NAV.length; i++) if (offered(i)) w += tabWidth(font, i) + 2;
    return w - 2;
  }

  static int tabWidth(net.minecraft.client.gui.Font font, int i) {
    String key = keyName(navKey(i));
    return font.width(TC.s(NAV[i])) + (key.isEmpty() ? 10 : keyWidth(font, key) + 13);
  }

  /**
   * The bar of shortcuts shared by the Grimoire, Blood Web, Art Library, Guide and Path: one quiet strip, the screen you are on raised, each
   * with its key on a keycap. Returns the entry under the mouse, or -1.
   */
  static int nav(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, int pact, int current, int mx, int my, int x, int y) {
    var s = Skin.of(pact);
    int hot = -1;
    well(g, s, x - 2, y - 2, navWidth(font) + 4, 19);
    for (int i = 0; i < NAV.length; i++) {
      if (!offered(i)) continue;
      int w = tabWidth(font, i);
      boolean over = inside(mx, my, x, y, w, 15);
      if (over) hot = i;
      if (i == current) card(g, s, x, y, w, 15, true, false);
      else if (over) card(g, s, x, y, w, 15, false, true);
      g.text(font, TC.s(NAV[i]), x + 5, y + 4, i == current || over ? s.bright() : s.muted(), false);
      String key = keyName(navKey(i));
      if (!key.isEmpty()) keycap(g, font, s, key, x + w - keyWidth(font, key) - 3, y + 2);
      x += w + 2;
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
    else if (target == 3) GuideScreen.openFromHub();
    else if (target == 4) mc.setScreen(new ProgressScreen(pact));
    else mc.setScreen(new ArtScreen(pact));
  }

  static final String[] WORLD = {T.n("Map"), T.n("Journal"), T.n("Factions")};

  static int worldWidth(net.minecraft.client.gui.Font font) {
    int w = 0;
    for (var t : WORLD) w += font.width(TC.s(t)) + 12;
    return w - 2;
  }

  /** The tabs of the world side (the map key opens it). Returns the entry under the mouse, or -1. */
  static int worldNav(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, int pact, int current, int mx, int my, int x, int y) {
    var s = Skin.of(pact);
    int hot = -1;
    well(g, s, x - 2, y - 2, worldWidth(font) + 4, 19);
    for (int i = 0; i < WORLD.length; i++) {
      int w = font.width(TC.s(WORLD[i])) + 10;
      boolean over = inside(mx, my, x, y, w, 15);
      if (over) hot = i;
      if (i == current) card(g, s, x, y, w, 15, true, false);
      else if (over) card(g, s, x, y, w, 15, false, true);
      g.text(font, TC.s(WORLD[i]), x + 5, y + 4, i == current || over ? s.bright() : s.muted(), false);
      x += w + 2;
    }
    return hot;
  }

  static void goWorld(int target) {
    var mc = Minecraft.getInstance();
    if (target == 0) mc.setScreen(new MapScreen());
    else {
      // the server sends the pages and the client opens them when no screen is in the way
      mc.setScreen(null);
      if (target == 1) DialogueClient.open();
      else NemesisClient.open();
    }
  }

  /** Switches screens when one of the three shortcut keys is pressed; true if handled. */
  static boolean navKey(net.minecraft.client.input.KeyEvent e, int current, int pact) {
    for (int i = 0; i < NAV.length; i++)
      if (offered(i) && navKey(i).matches(e)) {
        if (i == current) Minecraft.getInstance().setScreen(null);
        else go(i, pact);
        return true;
      }
    if (NoctisClient.CYCLE.matches(e)) {
      // The cycle key moves through the four screens.
      int next = (current + 1) % NAV.length;
      while (!offered(next)) next = (next + 1) % NAV.length;
      go(next, pact);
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
  static void scrollbar(GuiGraphicsExtractor g, Skin s, int x, int y, int h, int pos, int max, int view) {
    if (max <= 0) return;
    g.fill(x, y, x + 3, y + h, 0x60000000);
    int knob = Math.max(10, h * view / (view + max));
    int ky = y + (h - knob) * Math.clamp(pos, 0, max) / max;
    g.fill(x, ky, x + 3, ky + knob, s.metalDark());
    g.fill(x, ky, x + 2, ky + knob - 1, s.metal());
  }

  /** One line set smaller when it is wider than its room. Nothing is cut. */
  static void shrunk(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, String s, int x, int y, int room, int color) {
    float k = Math.min(1f, room / (float) Math.max(1, font.width(s)));
    g.pose().pushMatrix();
    g.pose().translate(x, y + (1 - k) * 4);
    g.pose().scale(k, k);
    g.text(font, s, 0, 0, color, false);
    g.pose().popMatrix();
  }


  /** The well behind a text box. The box itself is a vanilla EditBox drawn without its own border. */
  static void searchBox(GuiGraphicsExtractor g, Skin s, int x, int y, int w, int h, boolean focused) {
    part(g, s, focused ? Part.WELL_FOCUS : Part.WELL, x, y, w, h);
  }

  /**
   * A simple table of single-line cells: a header row in gold, zebra rows, columns of the given widths.
   * Returns the height used. Longer text is set smaller to fit its column.
   */
  static int table(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, Skin s, int x, int y, int[] widths, String[] head, java.util.List<String[]> rows) {
    int total = 0;
    for (int w : widths) total += w;
    int yy = y;
    if (head != null) {
      g.fill(x, yy, x + total, yy + 12, Skin.alpha(s.metal(), 0x30));
      int cx = x;
      for (int c = 0; c < widths.length; c++) {
        shrunk(g, font, head[c], cx + 3, yy + 2, widths[c] - 6, s.accent());
        cx += widths[c];
      }
      yy += 12;
    }
    int n = 0;
    for (var row : rows) {
      if (n++ % 2 == 0) g.fill(x, yy, x + total, yy + 12, Skin.alpha(s.bright(), 0x0c));
      int cx = x;
      for (int c = 0; c < widths.length; c++) {
        shrunk(g, font, row[c], cx + 3, yy + 2, widths[c] - 6, s.text());
        cx += widths[c];
      }
      yy += 12;
    }
    return yy - y;
  }
}
