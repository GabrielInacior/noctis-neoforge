package br.noctis;

import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

/**
 * The art library. A grid of art icons on the left (pact arts or bloodline arts, one list at a
 * time), the selected art's details and modifiers on the right, and the five wheel slots along
 * the bottom. Click an art, then a slot (or press 1-5) to equip it.
 */
final class ArtScreen extends Screen {
  static Arts.Sync sync;
  /** Which list was open last, kept between visits: 0 pact arts, 1 bloodline arts. */
  static int lastList = -1;
  final int pact;
  int hover = -1, hoverSlot = -1, hoverMod = -1, hoverList = -1, hoverNav = -1, focus = -1, scroll, list, maxScroll;

  ArtScreen(int pact) {
    super(Component.literal("Art Library"));
    this.pact = pact;
    list = lastList >= 0 ? lastList : line() >= 0 ? 1 : 0;
  }

  public boolean isPauseScreen() {
    return false;
  }

  static Arts.Art art(int slot) {
    var s = sync;
    if (s == null
        || slot >= s.loadout().length
        || s.loadout()[slot] < 0
        || s.loadout()[slot] >= Arts.ALL.size()) return null;
    return Arts.ALL.get(s.loadout()[slot]);
  }

  static int kindColor(Arts.Kind k) {
    return switch (k) {
      case ATTACK -> 0xffe0354f;
      case FORM -> 0xffa76bff;
      case BUFF -> 0xff58e0a0;
      case CONTROL -> 0xff5fc6ff;
      case SUMMON -> 0xffffb35a;
      case TRAP -> 0xffd9a441;
    };
  }

  static String kindName(Arts.Kind k) {
    String n = k.name().toLowerCase();
    return Character.toUpperCase(n.charAt(0)) + n.substring(1);
  }

  int line() {
    return sync == null ? -1 : sync.line();
  }

  int level() {
    return sync == null ? 1 : sync.level();
  }

  /** An art is known once its node is taken in the Blood Web. */
  boolean known(int art) {
    var w = WebScreen.web;
    if (w == null) return false;
    int[] slots = Web.arts(pact, line());
    for (int k = 0; k < 24; k++)
      if (slots[k] == art) {
        int id = Web.SLOT_NODE[k];
        return id >> 6 < w.bits().length && (w.bits()[id >> 6] & (1L << (id & 63))) != 0;
      }
    return false;
  }

  int mod(int art) {
    return sync == null || art >= sync.mods().length ? -1 : sync.mods()[art];
  }

  int slotOf(int art) {
    for (int i = 0; i < 5; i++) {
      var a = art(i);
      if (a != null && Arts.ALL.indexOf(a) == art) return i;
    }
    return -1;
  }

  List<Arts.Art> shown() {
    if (list == 1 && line() >= 0) return Arts.of(pact, line()).stream().filter(a -> a.line() >= 0).toList();
    return Arts.of(pact).stream().filter(a -> a.line() < 0).toList();
  }

  public void extractBackground(GuiGraphicsExtractor g, int x, int y, float a) {
    NightFrame.draw(g, width, height, pact);
  }

  /** Draws text at full size, or shrinks it to fit the width instead of cutting it. */
  void fit(GuiGraphicsExtractor g, String text, int x, int y, int width, int color) {
    int tw = font.width(text);
    if (tw <= width) {
      g.text(font, text, x, y, color, false);
      return;
    }
    float scale = Math.max(.6f, width / (float) tw);
    g.pose().pushMatrix();
    g.pose().translate(x, y + (1 - scale) * 4);
    g.pose().scale(scale, scale);
    g.text(font, font.plainSubstrByWidth(text, (int) (width / scale)), 0, 0, color, false);
    g.pose().popMatrix();
  }

  int split() {
    return Math.max(150, Math.min(width - 170, (int) (width * .56)));
  }

  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    hover = hoverSlot = hoverMod = hoverList = -1;
    int level = level();
    hoverNav = UiKit.nav(g, font, pact, 2, mx, my, 6, 5);
    String lv = "Blood Level " + level;
    g.text(font, lv, width - 8 - font.width(lv), 9, 0xffe3ad66, false);

    int split = split(), top = 26, bottom = height - 50;
    // Left: pact arts, then the bloodline's arts, as two sections of large icons in one scroll.
    if (focus < 0) {
      var first = art(0) != null ? art(0) : Arts.of(pact).isEmpty() ? null : Arts.of(pact).get(0);
      if (first != null) focus = Arts.ALL.indexOf(first);
    }
    var pactArts = Arts.of(pact).stream().filter(a -> a.line() < 0).toList();
    var ownArts = line() < 0 ? List.<Arts.Art>of() : Arts.of(pact, line()).stream().filter(a -> a.line() >= 0).toList();
    int gx = 10, gw = split - 20, cell = 38, cols = Math.max(1, gw / cell);
    int rowsA = (pactArts.size() + cols - 1) / cols, rowsB = Math.max(1, (ownArts.size() + cols - 1) / cols);
    int content = 14 + rowsA * cell + 8 + 14 + rowsB * cell;
    maxScroll = Math.max(0, content - (bottom - top - 8));
    scroll = Math.clamp(scroll, 0, maxScroll);
    UiKit.panel(g, pact, 2, 4, top, split - 8, bottom - top + 3);
    g.enableScissor(6, top + 3, split - 6, bottom);
    int y0 = top + 6 - scroll;
    g.text(font, "Pact arts", gx, y0, 0xffac91a2, false);
    grid(g, pactArts, gx, y0 + 13, cols, cell, mx, my, top + 3, bottom, level);
    int y1 = y0 + 13 + rowsA * cell + 8;
    if (line() >= 0) {
      g.text(font, Bloodline.LINES[line()].name() + " arts", gx, y1, 0xff000000 | Bloodline.LINES[line()].hue(), false);
      grid(g, ownArts, gx, y1 + 13, cols, cell, mx, my, top + 3, bottom, level);
    } else g.text(font, "Swear an Oath to learn your bloodline's arts.", gx, y1, 0xff7a6a7a, false);
    g.disableScissor();
    if (maxScroll > 0) {
      int track = bottom - top - 8, thumb = Math.max(9, track * track / (track + maxScroll)), y = top + 4 + (track - thumb) * scroll / maxScroll;
      g.fill(split - 9, y, split - 7, y + thumb, 0xffe3ad66);
    }

    // Right: details of the hovered or selected art.
    int px = split, pw = width - 6 - split, py = top;
    UiKit.panel(g, pact, 0, px, py, pw, bottom - py + 3);
    int show = hover >= 0 ? hover : focus;
    if (show < 0) {
      int yy = py + 14;
      for (var s : font.split(Component.literal("Choose an art to read it. Then click a slot below, or press 1 to 5, to equip it."), pw - 20)) {
        g.text(font, s, px + 10, yy, 0xffac91a2, false);
        yy += 10;
      }
    } else {
      var a = Arts.ALL.get(show);
      boolean open = known(show);
      g.pose().pushMatrix();
      g.pose().translate(px + 9, py + 9);
      g.pose().scale(2, 2);
      UiKit.art(g, show, 0, 0, kindColor(a.kind()));
      g.pose().popMatrix();
      fit(g, a.name(), px + 46, py + 10, pw - 54, 0xffffe5b4);
      fit(g, kindName(a.kind()) + " • " + a.archetype(), px + 46, py + 22, pw - 54, kindColor(a.kind()));
      int cy = py + 46, cx = px + 9;
      for (String chip : new String[] {a.cost() + " energy", a.cooldown() + "s", open ? "Learned" : "Blood Web"}) {
        int w = font.width(chip) + 8;
        if (cx + w > px + pw - 6) break;
        g.fill(cx, cy, cx + w, cy + 12, 0xff241a2a);
        g.text(font, chip, cx + 4, cy + 2, chip.equals("Blood Web") ? 0xffe0354f : 0xffd3c1bf, false);
        cx += w + 3;
      }
      int yy = cy + 18;
      for (var s : font.split(Component.literal(a.info()), pw - 18)) {
        if (yy > bottom - 10) break;
        g.text(font, s, px + 9, yy, 0xffd3c1bf, false);
        yy += 10;
      }
      var spell = a.line() < 0 ? null : Spellcraft.of(a.id());
      if (spell != null && yy < bottom - 30) {
        yy += 4;
        g.text(font, "Modifier", px + 9, yy, 0xffac91a2, false);
        yy += 12;
        for (int m = 0; m < spell.mods().length && yy + 18 <= bottom; m++) {
          var mod = spell.mods()[m];
          boolean chosen = mod(show) == m, over = show == focus && mx >= px + 6 && mx < px + pw - 6 && my >= yy && my < yy + 18;
          if (over) {
            hoverMod = m;
            g.setTooltipForNextFrame(font, Component.literal(mod.info), mx, my);
          }
          UiKit.panel(g, pact, chosen || over ? 1 : 2, px + 6, yy, pw - 12, 18);
          g.fill(px + 11, yy + 6, px + 17, yy + 12, chosen ? 0xffe3ad66 : 0xff3a2a40);
          fit(g, mod.name, px + 22, yy + 5, pw - 32, chosen ? 0xffffe5b4 : 0xffd3c1bf);
          yy += 20;
        }
      }
      if (show != focus) g.text(font, "Click to select", px + 9, bottom - 9, 0xff8a7a8a, false);
      else if (open) g.text(font, "Press 1 - 5 to equip", px + 9, bottom - 9, 0xff8a7a8a, false);
      else g.text(font, "Learn it in the Blood Web (J)", px + 9, bottom - 9, 0xffe0354f, false);
    }

    // Bottom: the five wheel slots, like a hotbar.
    int step = 44, sx0 = width / 2 - 5 * step / 2 + 2, sy = height - 44;
    for (int i = 0; i < 5; i++) {
      int x = sx0 + i * step;
      boolean over = mx >= x && mx < x + 40 && my >= sy && my < sy + 40;
      if (over) hoverSlot = i;
      var a = art(i);
      UiKit.panel(g, pact, over ? 1 : 0, x, sy, 40, 40);
      g.pose().pushMatrix();
      g.pose().translate(x + 4, sy + 4);
      g.pose().scale(2, 2);
      UiKit.art(g, a == null ? -1 : Arts.ALL.indexOf(a), 0, 0, 0xff4a3442);
      g.pose().popMatrix();
      g.fill(x + 29, sy + 28, x + 37, sy + 37, 0xff100a18);
      g.text(font, "" + (i + 1), x + 31, sy + 29, 0xffe3ad66, false);
      if (over) {
        String name = a == null ? Powers.NAMES[pact][i] : a.name();
        g.setTooltipForNextFrame(font, Component.literal(name + "  •  click to equip the selected art  •  right-click to restore"), mx, my);
      }
    }
    if (hover >= 0 && hover != focus) g.setTooltipForNextFrame(font, Component.literal(Arts.ALL.get(hover).name()), mx, my);
  }

  void grid(GuiGraphicsExtractor g, List<Arts.Art> arts, int gx, int gy, int cols, int cell, int mx, int my, int clipTop, int clipBottom, int level) {
    for (int i = 0; i < arts.size(); i++) {
      var a = arts.get(i);
      int idx = Arts.index(a.id()), x = gx + (i % cols) * cell, y = gy + (i / cols) * cell;
      boolean open = known(idx), over = mx >= x && mx < x + 36 && my >= y && my < y + 36 && my >= clipTop && my < clipBottom;
      if (over) hover = idx;
      int frame = focus == idx ? 0xffffe5b4 : over ? 0xffc0907a : open ? kindColor(a.kind()) : 0xff2a1e30;
      g.fill(x, y, x + 36, y + 36, frame);
      g.fill(x + 1, y + 1, x + 35, y + 35, 0xff150e1c);
      g.pose().pushMatrix();
      g.pose().translate(x + 2, y + 2);
      g.pose().scale(2, 2);
      UiKit.art(g, idx, 0, 0, kindColor(a.kind()));
      g.pose().popMatrix();
      if (!open) {
        g.fill(x + 1, y + 1, x + 35, y + 35, 0xb8100a18);
        String need = "Lv " + a.level();
        // Locked arts are learned in the Blood Web; the number is the Blood Level they need.
        g.text(font, need, x + 18 - font.width(need) / 2, y + 14, 0xffac91a2, false);
      }
      int slot = slotOf(idx);
      if (slot >= 0) {
        g.fill(x + 26, y + 25, x + 35, y + 35, 0xff100a18);
        g.text(font, "" + (slot + 1), x + 28, y + 26, 0xffe3ad66, false);
      }
      if (a.line() >= 0 && mod(idx) >= 0) g.fill(x + 30, y + 3, x + 33, y + 6, 0xffe3ad66);
    }
  }

  void equip(int slot) {
    var p = Minecraft.getInstance().player;
    if (p == null || focus < 0 || !known(focus)) return;
    p.connection.sendCommand("noctis equip " + (slot + 1) + " " + focus);
  }

  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    var p = Minecraft.getInstance().player;
    if (p == null) return true;
    if (hoverNav >= 0) {
      if (hoverNav != 2) UiKit.go(hoverNav, pact);
    } else if (hover >= 0) focus = hover;
    else if (hoverSlot >= 0) {
      if (event.button() == 1) p.connection.sendCommand("noctis equip " + (hoverSlot + 1) + " -1");
      else equip(hoverSlot);
    } else if (hoverMod >= 0 && focus >= 0)
      p.connection.sendCommand("noctis modify " + focus + " " + (mod(focus) == hoverMod ? -1 : hoverMod));
    return true;
  }

  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    scroll = Math.clamp(scroll - (int) (sy * 24), 0, maxScroll);
    return true;
  }

  public boolean keyPressed(KeyEvent e) {
    if (UiKit.navKey(e, 2, pact)) return true;
    if (e.key() >= 49 && e.key() <= 53) {
      equip(e.key() - 49);
      return true;
    }
    return super.keyPressed(e);
  }
}
