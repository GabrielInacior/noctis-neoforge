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
    super(T.tr("Art Library"));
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

  /** An art of another bloodline: it came from a lesson, and costs more to cast. */
  static boolean foreign(Arts.Art a) {
    var s = sync;
    return s != null && a.line() >= 0 && a.line() != s.line();
  }

  /** The energy an art asks of this player before modifiers and mastery, as the screens print it. */
  static int cost(Arts.Art a) {
    return foreign(a) ? Math.round(a.cost() * Lessons.ENERGY) : a.cost();
  }

  static int cooldown(Arts.Art a) {
    return foreign(a) ? Math.round(a.cooldown() * Lessons.COOLDOWN) : a.cooldown();
  }

  static boolean taught(int art) {
    var s = sync;
    if (s == null) return false;
    for (int i : s.taught()) if (i == art) return true;
    return false;
  }

  /** The foreign arts this player was taught, in the order they were learned. */
  static List<Arts.Art> foreignArts() {
    var s = sync;
    if (s == null) return List.of();
    return java.util.Arrays.stream(s.taught()).filter(i -> i >= 0 && i < Arts.ALL.size()).mapToObj(Arts.ALL::get).filter(ArtScreen::foreign).toList();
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
    return TC.s(switch (k) {
      case ATTACK -> T.n("Attack");
      case FORM -> T.n("Form");
      case BUFF -> T.n("Buff");
      case CONTROL -> T.n("Control");
      case SUMMON -> T.n("Summon");
      case TRAP -> T.n("Trap");
    });
  }

  int line() {
    return sync == null ? -1 : sync.line();
  }

  int level() {
    return sync == null ? 1 : sync.level();
  }

  /** An art is known once its node is taken in the Blood Web, or once somebody has taught it. */
  boolean known(int art) {
    if (taught(art)) return true;
    var w = WebScreen.web;
    if (w == null) return false;
    int[] slots = Web.arts(pact, line());
    for (int k = 0; k < Web.SLOTS; k++)
      if (slots[k] == art) {
        int id = Web.SLOT_NODE[k];
        return id >> 6 < w.bits().length && (w.bits()[id >> 6] & (1L << (id & 63))) != 0;
      }
    return false;
  }

  /** Mastery experience of an art, from the last sync. */
  int masteryXp(int art) {
    return sync == null || art < 0 || art >= sync.mastery().length ? 0 : sync.mastery()[art];
  }

  /** The form bound to the form slot, or null. */
  static Arts.Art formArt() {
    var s = sync;
    return s == null || s.form() < 0 || s.form() >= Arts.ALL.size() ? null : Arts.ALL.get(s.form());
  }

  int mod(int art) {
    return sync == null || art >= sync.mods().length ? -1 : sync.mods()[art];
  }

  int slotOf(int art) {
    for (int i = 0; i < 5; i++) {
      var a = art(i);
      if (a != null && Arts.ALL.indexOf(a) == art) return i;
    }
    return sync != null && sync.form() == art ? 5 : -1;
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
    // the level takes what the shortcut tabs leave: the full label, a short one, or nothing
    int room = width - 8 - (6 + UiKit.navWidth(font) + 6);
    String lv = TC.s("Blood Level %s", level);
    if (font.width(lv) > room) lv = TC.s("Lv %s", level);
    if (font.width(lv) <= room) g.text(font, lv, width - 8 - font.width(lv), 9, 0xffe3ad66, false);

    int split = split(), top = 26, bottom = height - 50;
    // Left: pact arts, then the bloodline's arts, as two sections of large icons in one scroll.
    if (focus < 0) {
      var first = art(0) != null ? art(0) : Arts.of(pact).isEmpty() ? null : Arts.of(pact).get(0);
      if (first != null) focus = Arts.ALL.indexOf(first);
    }
    var pactArts = Arts.of(pact).stream().filter(a -> a.line() < 0).toList();
    var ownArts = line() < 0 ? List.<Arts.Art>of() : Arts.of(pact, line()).stream().filter(a -> a.line() >= 0).toList();
    var taken = line() < 0 ? List.<Arts.Art>of() : foreignArts();
    int gx = 10, gw = split - 20, cell = 38, cols = Math.max(1, gw / cell);
    int rowsA = (pactArts.size() + cols - 1) / cols, rowsB = Math.max(1, (ownArts.size() + cols - 1) / cols);
    int rowsF = (taken.size() + cols - 1) / cols, above = taken.isEmpty() ? 0 : 13 + rowsF * cell + 8;
    int content = above + 14 + rowsA * cell + 8 + 14 + rowsB * cell;
    maxScroll = Math.max(0, content - (bottom - top - 8));
    scroll = Math.clamp(scroll, 0, maxScroll);
    UiKit.panel(g, pact, 2, 4, top, split - 8, bottom - top + 3);
    g.enableScissor(6, top + 3, split - 6, bottom);
    int y0 = top + 6 - scroll;
    // Foreign arts come first: there are few of them, and each one was paid for.
    if (!taken.isEmpty()) {
      g.text(font, TC.s("Foreign arts"), gx, y0, 0xffe3ad66, false);
      grid(g, taken, gx, y0 + 13, cols, cell, mx, my, top + 3, bottom, level);
      y0 += above;
    }
    g.text(font, TC.s("Pact arts"), gx, y0, 0xffac91a2, false);
    grid(g, pactArts, gx, y0 + 13, cols, cell, mx, my, top + 3, bottom, level);
    int y1 = y0 + 13 + rowsA * cell + 8;
    if (line() >= 0) {
      g.text(font, TC.s("%s arts", Bloodline.LINES[line()].label()), gx, y1, 0xff000000 | Bloodline.LINES[line()].hue(), false);
      grid(g, ownArts, gx, y1 + 13, cols, cell, mx, my, top + 3, bottom, level);
    } else g.text(font, TC.s("Swear an Oath to learn your bloodline's arts."), gx, y1, 0xff7a6a7a, false);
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
      for (var s : font.split(Component.literal(TC.s("Choose an art to read it. Then click a slot below, or press 1 to 5, to equip it.")), pw - 20)) {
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
      fit(g, a.label(), px + 46, py + 10, pw - 54, 0xffffe5b4);
      fit(g, kindName(a.kind()) + " • " + TC.s(a.archetype()), px + 46, py + 22, pw - 54, kindColor(a.kind()));
      int cy = py + 46, cx = px + 9;
      if (foreign(a)) {
        var from = Bloodline.LINES[a.line()];
        g.fill(px + 9, cy - 3, px + pw - 9, cy + 9, 0xff241a2a);
        g.fill(px + 9, cy - 3, px + 11, cy + 9, 0xff000000 | from.hue());
        fit(g, TC.s("Foreign art • %s", from.label()), px + 15, cy - 1, pw - 28, 0xffe3ad66);
        cy += 14;
      }
      String state = !open ? TC.s("Blood Web") : foreign(a) ? null : TC.s("Learned"); // the foreign bar already says it is learned
      for (String chip : new String[] {TC.s("%s energy", cost(a)), cooldown(a) + "s", state}) {
        if (chip == null) continue;
        int w = font.width(chip) + 8;
        if (cx + w > px + pw - 6) {
          if (cx == px + 9) break;
          cx = px + 9;
          cy += 15;
        }
        g.fill(cx, cy, cx + w, cy + 12, 0xff241a2a);
        g.text(font, chip, cx + 4, cy + 2, chip.equals(TC.s("Blood Web")) ? 0xffe0354f : 0xffd3c1bf, false);
        cx += w + 3;
      }
      int yy = cy + 18;
      for (var s : font.split(Component.literal(a.text()), pw - 18)) {
        if (yy > bottom - 10) break;
        g.text(font, s, px + 9, yy, 0xffd3c1bf, false);
        yy += 10;
      }
      var spell = a.line() < 0 ? null : Spellcraft.of(a.id());
      if (spell != null && yy < bottom - 30) {
        yy += 4;
        g.text(font, TC.s("Modifier"), px + 9, yy, 0xffac91a2, false);
        yy += 12;
        for (int m = 0; m < spell.mods().length && yy + 18 <= bottom; m++) {
          var mod = spell.mods()[m];
          boolean chosen = mod(show) == m, over = show == focus && mx >= px + 6 && mx < px + pw - 6 && my >= yy && my < yy + 18;
          if (over) {
            hoverMod = m;
            g.setTooltipForNextFrame(font, Component.literal(mod.text()), mx, my);
          }
          UiKit.panel(g, pact, chosen || over ? 1 : 2, px + 6, yy, pw - 12, 18);
          g.fill(px + 11, yy + 6, px + 17, yy + 12, chosen ? 0xffe3ad66 : 0xff3a2a40);
          fit(g, mod.label(), px + 22, yy + 5, pw - 32, chosen ? 0xffffe5b4 : 0xffd3c1bf);
          yy += 20;
        }
      }
      if (open && yy < bottom - 34) {
        int xp = masteryXp(show), lvl = Mastery.levelOfXp(xp);
        yy = Math.max(yy + 6, bottom - 56);
        g.text(font, TC.s("Mastery") + "  " + TC.s(Mastery.NAMES[lvl]), px + 9, yy, 0xffe3ad66, false);
        int bw = pw - 20, filled = lvl >= Mastery.MAX ? bw : bw * Mastery.into(xp) / Math.max(1, Mastery.span(xp));
        g.fill(px + 9, yy + 11, px + 9 + bw, yy + 15, 0xff100a18);
        g.fill(px + 9, yy + 11, px + 9 + filled, yy + 15, kindColor(a.kind()));
        for (int k = 1; k < Mastery.MAX; k++) g.fill(px + 9 + bw * k / Mastery.MAX, yy + 11, px + 10 + bw * k / Mastery.MAX, yy + 15, 0xff000000);
        String perk = a.kind() == Arts.Kind.FORM
            ? TC.s("Lasts +%s%%, never ends at the top", (int) (50 * lvl))
            : TC.s("+%s%% damage  -%s%% cost  -%s%% cooldown", 7 * lvl, 5 * lvl, 6 * lvl);
        fit(g, perk, px + 9, yy + 18, pw - 18, 0xffac91a2);
      }
      if (yy > bottom - 8) {} // a long description and three modifiers fill the panel: no room for the hint
      else {
        String hint = show != focus ? TC.s("Click to select") : !open ? TC.s("Learn it in the Blood Web (J)") : a.kind() == Arts.Kind.FORM ? TC.s("Press 1 - 5 or click the form slot") : TC.s("Press 1 - 5 to equip");
        int ink = show == focus && !open ? 0xffe0354f : 0xff8a7a8a;
        // translations are longer than the English: wrap upwards from the foot of the panel while there is room, shrink otherwise
        var rows = font.split(Component.literal(hint), pw - 18);
        int hy = bottom - 9 - (rows.size() - 1) * 9;
        if (rows.size() == 1 || hy >= yy - 2) for (var row : rows) {
          g.text(font, row, px + 9, hy, ink, false);
          hy += 9;
        } else fit(g, hint, px + 9, bottom - 9, pw - 18, ink);
      }
    }

    // Bottom: the five wheel slots, like a hotbar, and the form slot set apart on the right.
    int step = 44, sx0 = width / 2 - 6 * step / 2 + 2 - 8, sy = height - 44;
    for (int i = 0; i < 6; i++) {
      int x = sx0 + i * step + (i == 5 ? 12 : 0);
      boolean over = mx >= x && mx < x + 40 && my >= sy && my < sy + 40;
      if (over) hoverSlot = i;
      var a = i == 5 ? formArt() : art(i);
      UiKit.panel(g, pact, over ? 1 : 0, x, sy, 40, 40);
      if (i == 5) g.fill(x - 7, sy + 4, x - 5, sy + 36, 0xff5c3a68);
      g.pose().pushMatrix();
      g.pose().translate(x + 4, sy + 4);
      g.pose().scale(2, 2);
      UiKit.art(g, a == null ? -1 : Arts.ALL.indexOf(a), 0, 0, 0xff4a3442);
      g.pose().popMatrix();
      g.fill(x + 29, sy + 28, x + 37, sy + 37, 0xff100a18);
      g.text(font, i == 5 ? "V" : "" + (i + 1), x + 31, sy + 29, i == 5 ? 0xffa76bff : 0xffe3ad66, false);
      if (over) {
        String name = i == 5 ? (a == null ? TC.s("Form slot") : TC.s("Form slot") + ": " + a.label()) : a == null ? TC.s(Powers.NAMES[pact][i]) : a.label();
        g.setTooltipForNextFrame(font, Component.literal(TC.s("%s  •  click to equip the selected art  •  right-click to restore", name)), mx, my);
      }
    }
    if (hover >= 0 && hover != focus) g.setTooltipForNextFrame(font, Component.literal(Arts.ALL.get(hover).label()), mx, my);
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
        // Locked arts are learned in the Blood Web: a padlock, never a level number.
        g.fill(x + 14, y + 17, x + 22, y + 25, 0xff6a5468);
        g.fill(x + 15, y + 11, x + 17, y + 17, 0xff6a5468);
        g.fill(x + 19, y + 11, x + 21, y + 17, 0xff6a5468);
        g.fill(x + 15, y + 10, x + 21, y + 12, 0xff6a5468);
        g.fill(x + 17, y + 20, x + 19, y + 23, 0xff150e1c);
      } else {
        int lv = Mastery.levelOfXp(masteryXp(idx));
        for (int k = 0; k < Mastery.MAX; k++) g.fill(x + 3 + k * 5, y + 31, x + 6 + k * 5, y + 33, k < lv ? 0xffe3ad66 : 0xff3a2a40);
      }
      if (foreign(a)) {
        // A folded corner in the colour of the house it came from.
        int hue = 0xff000000 | Bloodline.LINES[a.line()].hue();
        for (int k = 0; k < 9; k++) {
          g.fill(x + 1, y + 1 + k, x + 10 - k, y + 2 + k, hue);
          g.fill(x + 9 - k, y + 1 + k, x + 10 - k, y + 2 + k, 0xffffe5b4);
        }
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
    // A form can only live in the form slot, and an art never in it.
    boolean form = Arts.ALL.get(focus).kind() == Arts.Kind.FORM;
    if (form) slot = 5;
    else if (slot == 5) return;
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
    int pick = NoctisClient.pick(e);
    if (pick >= 0) {
      equip(pick);
      return true;
    }
    return super.keyPressed(e);
  }
}
