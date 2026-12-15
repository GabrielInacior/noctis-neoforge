package br.noctis;

import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

/**
 * The art library. Left: your pact's shared arts. Right: your bloodline's arts. Click an art, then
 * a wheel slot to equip it. Bloodline arts show three modifiers; click one to choose it.
 */
final class ArtScreen extends Screen {
  static Arts.Sync sync;
  final int pact;
  int picked = -1, hover = -1, hoverSlot = -1, hoverMod = -1, focus = -1, scroll;

  ArtScreen(int pact) {
    super(Component.literal("Art Library"));
    this.pact = pact;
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

  int line() {
    return sync == null ? -1 : sync.line();
  }

  int mod(int art) {
    return sync == null || art >= sync.mods().length ? -1 : sync.mods()[art];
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

  /** Card width adapts so two columns per side always fit. */
  int cw() {
    return Math.min(150, (width - 24) / 4 - 4);
  }

  void card(GuiGraphicsExtractor g, Arts.Art a, int x, int y, int mx, int my, int level) {
    int idx = Arts.index(a.id());
    boolean open = level >= a.level();
    int w = cw();
    boolean hot = mx >= x && mx < x + w && my >= y && my < y + 26;
    if (hot) hover = idx;
    int border =
        picked == idx
            ? 0xffffe5b4
            : focus == idx
                ? 0xffe3ad66
                : hot ? 0xffc0907a : open ? kindColor(a.kind()) : 0xff3a2a40;
    UiKit.panel(g, pact, picked == idx || focus == idx || hot ? 1 : open ? 0 : 2, x, y, w, 26);
    g.fill(x + 3, y + 3, x + 4, y + 23, kindColor(a.kind()));
    UiKit.art(g, idx, x + 5, y + 5, kindColor(a.kind()));
    if (!open) g.fill(x + 5, y + 5, x + 21, y + 21, 0xa0100a18);
    fit(g, a.name(), x + 24, y + 4, w - 28, open ? 0xffffe5b4 : 0xff7a6a7a);
    String sub =
        open
            ? a.archetype() + " • " + a.cost() + " / " + a.cooldown() + "s"
            : "Blood Level " + a.level();
    fit(g, sub, x + 24, y + 15, w - 28, open ? 0xffac91a2 : 0xff5a4a5a);
    if (a.line() >= 0 && mod(idx) >= 0) g.fill(x + w - 8, y + 4, x + w - 4, y + 8, 0xffe3ad66);
  }

  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    int level = sync == null ? 1 : sync.level();
    hover = -1;
    hoverSlot = -1;
    hoverMod = -1;
    var shared = Arts.of(pact).stream().filter(a -> a.line() < 0).toList();
    var own =
        line() < 0
            ? List.<Arts.Art>of()
            : Arts.of(pact, line()).stream().filter(a -> a.line() >= 0).toList();
    int cx = width / 2;
    g.centeredText(
        font, Component.literal("ART LIBRARY  •  Blood Level " + level), cx, 8, 0xffe3ad66);
    int w = cw(), left = cx - 2 * (w + 4) - 4;
    g.text(font, "Pact arts", left, 22, 0xffac91a2, false);
    g.text(
        font,
        line() < 0
            ? "Swear an Oath to learn bloodline arts"
            : Bloodline.LINES[line()].name() + " arts",
        cx + 4,
        22,
        line() < 0 ? 0xff7a6a7a : 0xff000000 | Bloodline.LINES[line()].hue(),
        false);
    maxScroll = Math.max(0, ((Math.max(shared.size(), own.size()) + 1) / 2) * 29 + 132 - height);
    scroll = Math.min(scroll, maxScroll);
    if (maxScroll > 0) {
      int track = height - 132,
          thumb = Math.max(9, track * track / (track + maxScroll)),
          y = 33 + (track - thumb) * scroll / maxScroll;
      g.fill(width - 8, 33, width - 6, 33 + track, 0xff493341);
      g.fill(width - 8, y, width - 6, y + thumb, 0xffe3ad66);
    }
    g.enableScissor(0, 32, width, height - 98);
    for (int i = 0; i < shared.size(); i++)
      card(g, shared.get(i), left + (i % 2) * (w + 4), 34 + (i / 2) * 29 - scroll, mx, my, level);
    for (int i = 0; i < own.size(); i++)
      card(g, own.get(i), cx + 4 + (i % 2) * (w + 4), 34 + (i / 2) * 29 - scroll, mx, my, level);
    g.disableScissor();
    if (my < 32 || my >= height - 98) hover = -1;
    // Footer: wheel slots and the focused art's details and modifiers.
    int fy = height - 92;
    UiKit.panel(g, pact, 0, 2, fy - 6, width - 4, 94);
    for (int i = 0; i < 5; i++) {
      int step = Math.min(66, (width - 16) / 5);
      int x = cx - 5 * step / 2 + i * step, y = fy;
      boolean hot = mx >= x && mx < x + step - 3 && my >= y && my < y + 26;
      if (hot) hoverSlot = i;
      var a = art(i);
      UiKit.panel(g, pact, hot ? 1 : 0, x, y, step - 3, 26);
      UiKit.art(g, a == null ? -1 : Arts.ALL.indexOf(a), x + 4, y + 5, 0xff4a3442);
      g.text(font, "" + (i + 1), x + step - 12, y + 3, 0xffe3ad66, false);
      String name = a == null ? Powers.NAMES[pact][i] : a.name();
      fit(g, name, x + 22, y + 14, step - 27, a == null ? 0xffac91a2 : kindColor(a.kind()));
    }
    int show = hover >= 0 ? hover : focus;
    if (show >= 0) {
      var a = Arts.ALL.get(show);
      int tx = 8, tw = Math.max(120, cx - 16);
      g.text(
          font,
          font.plainSubstrByWidth(
              a.name()
                  + "  •  "
                  + a.cost()
                  + " energy  •  "
                  + a.cooldown()
                  + "s  •  Lv "
                  + a.level(),
              tw),
          tx,
          fy + 32,
          kindColor(a.kind()),
          false);
      int yy = fy + 44;
      for (var ln : font.split(Component.literal(a.info()), tw)) {
        g.text(font, ln, tx, yy, 0xffd3c1bf, false);
        yy += 10;
      }
      var spell = a.line() < 0 ? null : Spellcraft.of(a.id());
      if (spell != null) {
        g.text(font, "Modifier", cx + 4, fy + 32, 0xffac91a2, false);
        for (int m = 0; m < spell.mods().length; m++) {
          var mod = spell.mods()[m];
          int bw = Math.min(92, (width - cx - 12) / 3 - 4);
          int x = cx + 4 + m * (bw + 4), y = fy + 44;
          boolean hot = mx >= x && mx < x + bw && my >= y && my < y + 30 && show == focus;
          if (hot) {
            hoverMod = m;
            g.setTooltipForNextFrame(font, Component.literal(mod.name + " • " + mod.info), mx, my);
          }
          boolean chosen = mod(show) == m;
          UiKit.panel(g, pact, chosen || hot ? 1 : 2, x, y, bw, 30);
          g.text(
              font,
              font.plainSubstrByWidth(mod.name, bw - 8),
              x + 4,
              y + 4,
              chosen ? 0xffffe5b4 : 0xffd3c1bf,
              false);
          g.text(font, font.plainSubstrByWidth(mod.info, bw - 8), x + 4, y + 16, 0xff8a7a8a, false);
        }
      }
    } else {
      int yy = fy + 36;
      for (var ln :
          font.split(
              Component.literal(
                  "Click an art to inspect it, then a slot to equip it. Right-click a slot to"
                      + " restore its innate art."),
              width - 40)) {
        g.centeredText(font, ln, cx, yy, 0xffac91a2);
        yy += 10;
      }
    }
  }

  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    var p = Minecraft.getInstance().player;
    if (p == null) return true;
    int level = sync == null ? 1 : sync.level();
    if (hover >= 0) {
      focus = hover;
      picked = level >= Arts.ALL.get(hover).level() ? hover : -1;
    } else if (hoverSlot >= 0) {
      if (event.button() == 1) p.connection.sendCommand("noctis equip " + (hoverSlot + 1) + " -1");
      else if (picked >= 0) {
        p.connection.sendCommand("noctis equip " + (hoverSlot + 1) + " " + picked);
        picked = -1;
      }
    } else if (hoverMod >= 0 && focus >= 0) {
      p.connection.sendCommand(
          "noctis modify " + focus + " " + (mod(focus) == hoverMod ? -1 : hoverMod));
    }
    return true;
  }

  int maxScroll;

  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    scroll = Math.clamp(scroll - (int) (sy * 18), 0, maxScroll);
    return true;
  }

  public boolean keyPressed(KeyEvent e) {
    if (NoctisClient.LIBRARY.matches(e)) {
      onClose();
      return true;
    }
    return super.keyPressed(e);
  }
}
