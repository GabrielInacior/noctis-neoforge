package br.noctis;

import static br.noctis.NoctisClient.*;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.neoforged.neoforge.client.event.InputEvent;

/** The wheel belongs to Minecraft until a player chooses to scroll arts. */
final class QuickCast {
  static int selected, oath = -1;
  static boolean spells;
  static double fraction;
  static int hintUntil;
  /** The active form's counter, sent once a second by the server; null or art < 0 when no form is on. */
  static Forms.State form;

  static void reveal() {
    var p = Minecraft.getInstance().player;
    if (p != null) hintUntil = p.tickCount + 44;
  }

  static void reset() {
    selected = 0;
    oath = -1;
    hintUntil = 0;
    spells = false;
    fraction = 0;
    form = null;
  }

  static boolean open(int slot) {
    return current != null
        && current.line() >= 0
        && (Powers.has(current.tree(), Powers.ACTIVE[slot]) || ArtScreen.art(slot) != null);
  }

  static void settle() {
    if (current == null || current.line() < 0) {
      reset();
      return;
    }
    if (oath != current.line()) {
      reset();
      oath = current.line();
    }
    if (!open(selected)) selected = 0;
  }

  static void select(int delta) {
    for (int n = 1; n <= 5; n++) {
      int next = Math.floorMod(selected + delta * n, 5);
      if (open(next)) {
        selected = next;
        reveal();
        return;
      }
    }
  }

  static void scroll(InputEvent.MouseScrollingEvent e) {
    var mc = Minecraft.getInstance();
    if (mc.screen != null
        || mc.player == null
        || mc.player.isSpectator()
        || !mc.player.isAlive()
        || e.getScrollDeltaY() == 0) return;
    settle();
    if (!spells) return;
    e.setCanceled(true);
    double value = e.getScrollDeltaY();
    if (value * fraction < 0) fraction = 0;
    fraction += value;
    int steps = (int) fraction;
    fraction -= steps;
    for (int n = 0; n < Math.min(Math.abs(steps), 32); n++) select(steps > 0 ? -1 : 1);
  }

  static void cast() {
    settle();
    if (!open(selected)) {
      command("");
      return;
    }
    if (!spells) reveal();
    spells = true;
    command("cast" + (selected + 1));
  }

  static void toggle() {
    settle();
    if (!open(selected)) {
      command("");
      return;
    }
    spells = !spells;
    reveal();
    fraction = 0;
  }

  /** Lightens (amount > 0) or darkens (< 0) an ARGB colour. */
  static int lift(int argb, float amount) {
    int r = argb >> 16 & 255, gr = argb >> 8 & 255, b = argb & 255;
    float t = Math.abs(amount), target = amount > 0 ? 255 : 0;
    r = Math.round(r + (target - r) * t);
    gr = Math.round(gr + (target - gr) * t);
    b = Math.round(b + (target - b) * t);
    return 0xff000000 | r << 16 | gr << 8 | b;
  }

  /** A small pill over the plate: the form's icon, the time it has left (or the endless mark) and a thin bar. */
  static void formCounter(GuiGraphicsExtractor g, Minecraft mc, int x, int y, int tint) {
    var f = form;
    if (f == null || f.art() < 0 || f.art() >= Arts.ALL.size()) return;
    boolean endless = f.left() == Forms.FOREVER;
    g.fill(x, y, x + 56, y + 18, 0xd0100a18);
    g.fill(x, y, x + 56, y + 1, tint);
    g.pose().pushMatrix();
    g.pose().translate(x + 2, y + 2);
    g.pose().scale(.875f, .875f);
    UiKit.art(g, f.art(), 0, 0, tint);
    g.pose().popMatrix();
    String text;
    if (endless) text = "\u221e";
    else {
      int s = (f.left() + 19) / 20;
      text = s >= 60 ? (s / 60) + ":" + String.format("%02d", s % 60) : s + "s";
    }
    int lowColor = !endless && f.left() < 100 && mc.player.tickCount / 4 % 2 == 0 ? 0xffff6a5a : 0xffffefda;
    g.text(mc.font, text, x + 20, y + 4, lowColor, false);
    float k = endless ? 1 : f.total() <= 0 ? 0 : Math.clamp(f.left() / (float) f.total(), 0, 1);
    g.fill(x + 20, y + 14, x + 54, y + 16, 0xff241a2a);
    g.fill(x + 20, y + 14, x + 20 + Math.round(34 * k), y + 16, endless ? lift(tint, .3f) : tint);
    for (int i = 0; i < f.mastery(); i++) g.fill(x + 44 + i * 2, y + 4, x + 45 + i * 2, y + 6, 0xffe3ad66);
  }

  static void draw(GuiGraphicsExtractor g, Minecraft mc, Ledger a) {
    // Reserve the left margin of the hotbar. A left-handed player has the offhand on the right.
    boolean left = mc.player.getMainArm() == net.minecraft.world.entity.HumanoidArm.LEFT;
    int gap = mc.player.getOffhandItem().isEmpty() ? 0 : 30;
    var side = AtlasConfig.plate();
    int indicator = mc.options.attackIndicator().get() == net.minecraft.client.AttackIndicatorStatus.HOTBAR ? 24 : 0;
    // the plate sits left of the hotbar (past the offhand slot of a right-handed player) or right of it (past the offhand slot of a left-handed one, or the attack indicator); with no room it moves up a row
    int x = AtlasOptions.plateX(g.guiWidth(), side == AtlasOptions.Plate.OFF ? AtlasOptions.Plate.LEFT : side, gap, indicator, left), y = g.guiHeight() - 22;
    if (x < 0) {
      x = side == AtlasOptions.Plate.RIGHT ? Math.max(3, g.guiWidth() - 59) : g.guiWidth() / 2 - 151;
      y -= 25;
    }
    int tint =
        0xff000000 | (a.line() < 0 ? Grimoire.HUE[a.path()] : Bloodline.LINES[a.line()].hue());
    int energy =
        switch (a.path()) {
          case 1 -> 0xffed3e55;
          case 2 -> 0xff78d8ff;
          default -> 0xffffca55;
        };
    // The plate is pixel art, one frame per bloodline (tools/hud.py). Before an Oath only the
    // text and bar part of the frame is shown.
    if (side == AtlasOptions.Plate.OFF) {
      formCounter(g, mc, x, y - (hintUntil > mc.player.tickCount ? 34 : 20), tint);
      return;
    }
    String frame = "plate_" + (a.line() < 0 ? Bloodline.LINES[(a.path() - 1) * 4].id() : Bloodline.LINES[a.line()].id());
    if (a.line() < 0) UiKit.blit(g, frame, x + 21, y, 21, 0, 35, 22, 56, 22);
    else UiKit.blit(g, frame, x, y, 0, 0, 56, 22, 56, 22);
    int bar = Math.clamp((a.energy() * 30 + a.cap() - 1) / a.cap(), 0, 30);
    if (bar > 0) {
      g.fill(x + 22, y + 15, x + 22 + bar, y + 18, energy);
      g.fill(x + 22, y + 15, x + 22 + bar, y + 16, lift(energy, .45f));
      g.fill(x + 22, y + 17, x + 22 + bar, y + 18, lift(energy, -.35f));
      if (bar < 30) g.fill(x + 22 + bar, y + 15, x + 23 + bar, y + 18, lift(energy, .7f));
    }
    for (int tick = 1; tick < 5; tick++) g.fill(x + 22 + tick * 6, y + 15, x + 23 + tick * 6, y + 18, 0x6606020a);
    g.centeredText(
        mc.font,
        net.minecraft.network.chat.Component.literal("" + a.energy()),
        x + 37,
        y + 4,
        0xffffefda);
    if (a.exposure() > 0)
      g.fill(x + 22, y + 19, x + 22 + (a.exposure() * 30 + 99) / 100, y + 20, 0xffff8037);
    formCounter(g, mc, x, y - (hintUntil > mc.player.tickCount ? 34 : 20), tint);
    if (a.line() < 0) return;
    var art = ArtScreen.art(selected);
    if (art == null)
      UiKit.blit(
          g,
          "sigils_" + Bloodline.LINES[a.line()].id(),
          x + 3,
          y + 3,
          16 * Grimoire.ICONS[selected],
          0,
          16,
          16,
          400,
          16);
    else UiKit.art(g, Arts.ALL.indexOf(art), x + 3, y + 3, tint);
    int seconds = ((int) (a.timers() >>> (selected * 10) & 1023) + 19) / 20;
    if (seconds > 0) {
      g.fill(x + 2, y + 2, x + 20, y + 20, 0xb60d0711);
      g.centeredText(
          mc.font,
          net.minecraft.network.chat.Component.literal("" + seconds),
          x + 11,
          y + 7,
          0xffffead0);
    }
    if (spells) g.fill(x + 4, y + 19, x + 18, y + 20, tint);
    // A small pulsing gem on the corner when the Blood Web has points to spend: no text, no panel.
    var web = WebScreen.web;
    if (web != null && Web.earned(web.level()) - Web.spent(web.bits()) > 0) {
      int pulse = 150 + (int) (105 * (0.5 + 0.5 * Math.sin(mc.player.tickCount * 0.2)));
      int gem = (pulse << 24) | 0xffd36a;
      int gx = x + 17, gy = y + 1;
      g.fill(gx + 2, gy, gx + 3, gy + 5, gem);
      g.fill(gx, gy + 2, gx + 5, gy + 3, gem);
      g.fill(gx + 1, gy + 1, gx + 4, gy + 4, gem);
      g.fill(gx + 2, gy + 2, gx + 3, gy + 3, 0xffffffff);
    }
    int ticks = hintUntil - mc.player.tickCount;
    if (ticks <= 0) return;
    String label = art == null ? TC.s(Powers.NAMES[a.path()][selected]) : art.label();
    String hint =
        spells
            ? TC.s("%s  ·  %s Items", label, SCROLL.getTranslatedKeyMessage().getString())
            : TC.s("Item scrolling");
    hint = mc.font.plainSubstrByWidth(hint, 134);
    int alpha = Math.min(255, ticks * 32);
    g.fill(x, y - 14, x + mc.font.width(hint) + 8, y - 2, ((alpha * 2 / 3) << 24) | 0x100d17);
    g.text(mc.font, hint, x + 4, y - 12, (alpha << 24) | 0xffefd9);
  }
}
