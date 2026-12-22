package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

/**
 * The Path screen: the progression layer in the style of the Blood Web and Art Library menus (docs/PROGRESSION.md "Depth round"). Five tabs:
 * Sheet (rank, Renown, the numbers of the character and how they grew, resonance), Doctrine (the three tiers of choices), Glyphs (what the mastery
 * of each art can carry), Feats (the goals, their rewards and the titles) and Torment (the difficulty tiers and the Paragon tracks).
 * Everything is read from {@link ProgressNet#state} and the shared tables in {@link ProgData}; a click sends one {@link ProgressNet.Act} and the
 * server answers with the new state. Scales: all positions follow the window size, text is cut or wrapped to its box (checked at GUI scales 1 to 3).
 */
final class ProgressScreen extends Screen {
  static final String[] TABS = {T.n("Sheet"), T.n("Doctrine"), T.n("Glyphs"), T.n("Feats"), T.n("Torment")};
  static int lastTab;
  final int pact;
  private final Skin skin;
  private final int GOLD, TEXT, DIM, FAINT;
  private static final int RED = Skin.BAD, GREEN = Skin.GOOD;
  private static final int TOP = 39;
  int tab = lastTab, scroll, maxScroll, art = -1, slot, hoverNav = -1, glyphScroll, glyphMax, listRight;
  private final List<Hit> hits = new ArrayList<>();
  private int lastMx, lastMy;

  private record Hit(int x, int y, int w, int h, Runnable click, Runnable alt) {
    boolean at(int mx, int my) {
      return mx >= x && mx < x + w && my >= y && my < y + h;
    }
  }

  ProgressScreen(int pact) {
    super(T.tr("Path"));
    this.pact = pact;
    skin = Skin.of(pact);
    GOLD = skin.accent();
    TEXT = skin.text();
    DIM = skin.muted();
    FAINT = skin.faint();
  }

  public boolean isPauseScreen() {
    return false;
  }

  public void extractBackground(GuiGraphicsExtractor g, int x, int y, float a) {
    NightFrame.draw(g, width, height, pact);
  }

  static ProgressNet.State st() {
    return ProgressNet.state;
  }

  void act(int op, int a, int b, int c) {
    var p = Minecraft.getInstance().player;
    if (p != null) p.connection.send(new net.minecraft.network.protocol.common.ServerboundCustomPayloadPacket(new ProgressNet.Act(op, a, b, c)));
  }

  int level() {
    var w = WebScreen.web;
    return w == null ? 1 : w.level();
  }

  /** Lines a text takes when wrapped to {@code w}. Nothing on this screen is ever cut: boxes grow to what they hold. */
  int lines(String s, int w) {
    return UiKit.split(font, s, w).size();
  }

  /** Wrapped text; returns the y after it. Stops at {@code limit} so nothing is drawn over the border. */
  int wrap(GuiGraphicsExtractor g, String s, int x, int y, int w, int color, int limit) {
    for (var line : UiKit.split(font, s, w)) {
      if (y + 9 > limit) break;
      g.text(font, line, x, y, color, false);
      y += 10;
    }
    return y;
  }

  void bar(GuiGraphicsExtractor g, int x, int y, int w, double frac, int color) {
    UiKit.bar(g, skin, x, y, w, 4, frac, color);
  }

  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    hits.clear();
    lastMx = mx;
    lastMy = my;
    hoverNav = UiKit.nav(g, font, pact, 3, mx, my, 6, 5);
    var s = st();
    int rank = s == null ? 0 : s.rank();
    String head = s == null ? "" : TC.s("Renown %s", s.renown());
    int room = width - 8 - (6 + UiKit.navWidth(font) + 6);
    if (s != null && font.width(head) + font.width(ProgData.str("rank", Integer.toString(rank), "")) + 14 <= room) {
      int rx = width - 8 - font.width(head);
      g.text(font, head, rx, 9, GOLD, false);
      String rn = ProgData.str("rank", Integer.toString(rank), "");
      g.text(font, rn, rx - 10 - font.width(rn), 9, 0xff000000 | ProgData.RANKS.get(rank).hue(), false);
    } else if (s != null && font.width(head) <= room) g.text(font, head, width - 8 - font.width(head), 9, GOLD, false);
    int top = TOP, bottom = height - 6;
    UiKit.pane(g, skin, 4, top, width - 8, bottom - top);
    // tabs: the selected one runs into the pane
    int total = 0;
    for (var t : TABS) total += font.width(TC.s(t)) + 2;
    int pad = Math.clamp((width - 20 - total) / TABS.length, 8, 18);
    int tx = 8, ty = TOP - UiKit.TAB_H + 2;
    for (int i = 0; i < TABS.length; i++) {
      String label = TC.s(TABS[i]);
      int w = font.width(label) + pad;
      final int idx = i;
      UiKit.tab(g, font, skin, label, tx, ty, w, i == tab, UiKit.inside(mx, my, tx, ty, w, UiKit.TAB_H - 2));
      hits.add(new Hit(tx, ty, w, UiKit.TAB_H - 2, () -> {
        tab = idx;
        lastTab = idx;
        scroll = 0;
      }, null));
      tx += w + 2;
    }
    if (s == null) {
      wrap(g, TC.s("Waiting for your character's records. Open the Pact Menu once if this stays empty."), 14, top + 12, width - 28, DIM, bottom);
      return;
    }
    int x = 14, w = width - 28;
    g.enableScissor(6, top + 3, width - 6, bottom - 2);
    switch (tab) {
      case 0 -> sheet(g, s, x, top + 8 - scroll, w, bottom);
      case 1 -> doctrine(g, s, x, top + 8 - scroll, w, bottom, mx, my);
      case 2 -> glyphs(g, s, x, top + 8, w, bottom, mx, my);
      case 3 -> feats(g, s, x, top + 8 - scroll, w, bottom, mx, my);
      default -> torment(g, s, x, top + 8 - scroll, w, bottom, mx, my);
    }
    g.disableScissor();
    UiKit.scrollbar(g, skin, width - 10, top + 4, bottom - top - 8, scroll, maxScroll, bottom - top);
  }

  // ------------------------------------------------------------------ sheet

  void sheet(GuiGraphicsExtractor g, ProgressNet.State s, int x, int y, int w, int bottom) {
    boolean one = w < 400;
    int col = one ? w : (w - 14) / 2, x2 = one ? x : x + col + 14, rw = one ? w : w - col - 14, y0 = y;
    var pulse = MightClient.pulse;
    int rank = s.rank();
    // rank
    g.text(font, TC.s("Renown rank"), x, y, GOLD, false);
    y += 12;
    g.text(font, ProgData.str("rank", Integer.toString(rank), ""), x, y, 0xff000000 | ProgData.RANKS.get(rank).hue(), false);
    String life = TC.s("%s earned", s.life());
    g.text(font, life, x + col - font.width(life), y, DIM, false);
    y += 11;
    double frac = rank + 1 >= ProgData.RANKS.size() ? 1 : (s.life() - ProgData.RANKS.get(rank).need()) / (double) (ProgData.RANKS.get(rank + 1).need() - ProgData.RANKS.get(rank).need());
    bar(g, x, y, col, frac, GOLD);
    y += 9;
    if (rank + 1 < ProgData.RANKS.size()) {
      y = wrap(g, TC.s("%s more Renown for %s", ProgData.RANKS.get(rank + 1).need() - s.life(), ProgData.str("rank", Integer.toString(rank + 1), "")), x, y, col, DIM, bottom + 400) + 1;
    }
    y = wrap(g, TC.s("To spend: %s Renown  •  free respecs: %s", s.renown(), s.free()), x, y, col, TEXT, bottom + 400) + 1;
    y = wrap(g, TC.s("A respec now costs %s Renown", ProgData.respecCost(level())), x, y, col, DIM, bottom + 400) + 4;
    // numbers
    g.text(font, TC.s("Your numbers"), x, y, GOLD, false);
    y += 12;
    if (pulse != null) {
      int[] was = s.sheet().length == 5 ? s.sheet() : null;
      String[] names = {TC.s("Power Level"), TC.s("Health"), TC.s("Damage a hit"), TC.s("Speed"), TC.s("Blows turned away")};
      String[] vals = {String.format(java.util.Locale.ROOT, "%,d", pulse.power()), Integer.toString(pulse.hp()), String.format(java.util.Locale.ROOT, "%.1f", pulse.hit() / 10.0), pulse.speed() + "%", pulse.reduction() + "%"};
      int[] now = {pulse.power(), pulse.hp(), pulse.hit(), pulse.speed(), pulse.reduction()};
      for (int i = 0; i < 5; i++) {
        g.text(font, names[i], x, y, DIM, false);
        int vx = x + col - font.width(vals[i]);
        g.text(font, vals[i], vx, y, TEXT, false);
        if (was != null && was[i] > 0 && now[i] > was[i]) {
          String d = "+" + (i == 2 ? String.format(java.util.Locale.ROOT, "%.1f", (now[i] - was[i]) / 10.0) : Integer.toString(now[i] - was[i]));
          int dx = vx - 6 - font.width(d);
          if (dx > x + font.width(names[i]) + 6) g.text(font, d, dx, y, GREEN, false);
        }
        y += 10;
      }
      y = wrap(g, TC.s("Green: growth since your last milestone"), x, y + 2, col, DIM, bottom + 400) + 4;
    }
    // doctrines worn
    g.text(font, TC.s("Sworn"), x, y, GOLD, false);
    y += 12;
    int pactNo = Math.clamp(pact, 1, 3);
    boolean any = false;
    for (int t = 0; t < 3; t++) {
      int o = ProgData.pick(s.doctrine(), t);
      if (o < 0 || level() < ProgData.DOC_LEVEL[t]) continue;
      any = true;
      y = wrap(g, TC.s("Tier %s: %s", ProgData.roman(t + 1), ProgData.str("doc", ProgData.DOCTRINE[pactNo][t][o].id(), "name")), x, y, col, TEXT, bottom + 400);
    }
    if (!any) {
      y = wrap(g, TC.s("Nothing yet. The first doctrine opens at Blood Level %s.", ProgData.DOC_LEVEL[0]), x, y, col, FAINT, bottom + 400);
    }
    // right column
    int y2 = one ? y + 8 : y0;
    g.text(font, TC.s("Power by Blood Level"), x2, y2, GOLD, false);
    y2 += 12;
    int max = 1;
    for (int v : s.history()) max = Math.max(max, v);
    int bw = Math.max(6, Math.min(18, (col - 10) / 10 - 2)), base = y2 + 40;
    for (int i = 0; i < 10; i++) {
      int v = i < s.history().length ? s.history()[i] : 0;
      int bh = v <= 0 ? 1 : Math.max(2, (int) Math.round(38.0 * v / max));
      int bx = x2 + i * (bw + 2);
      g.fill(bx, base - bh, bx + bw, base, v > 0 ? skin.metal() : Skin.alpha(skin.cardTop(), 0xc0));
      if (v > 0) g.fill(bx, base - bh, bx + bw, base - bh + 1, skin.metalLight());
    }
    g.text(font, "10", x2, base + 2, FAINT, false);
    String hundred = "100";
    g.text(font, hundred, x2 + 9 * (bw + 2) + bw - font.width(hundred), base + 2, FAINT, false);
    y2 = base + 16;
    g.text(font, TC.s("Resonance"), x2, y2, GOLD, false);
    y2 += 12;
    y2 = wrap(g, TC.s("Arts, Callings and worn sets of one spoke. The best two spokes pay."), x2, y2, rw, FAINT, y2 + 400) + 2;
    int[] rp = s.resonance();
    var bonus = ProgData.resonance(rp);
    for (int sp = 0; sp < 6; sp++) {
      int pts = sp < rp.length ? rp[sp] : 0, step = ProgData.resonanceStep(pts);
      g.text(font, TC.s(Web.SPOKES[sp]), x2, y2, step > 0 ? TEXT : DIM, false);
      UiKit.pips(g, skin, x2 + 70, y2 + 1, step, 3, GOLD);
      double val = bonus[ProgData.RES_STAT[sp].ordinal()];
      String line = val > 0 ? ProgData.line(ProgData.RES_STAT[sp], val) : TC.s("%s points", pts);
      // beside the pips when it fits there, on its own indented line when it does not
      if (font.width(line) <= rw - 98) g.text(font, line, x2 + 98, y2, val > 0 ? GREEN : FAINT, false);
      else y2 = wrap(g, line, x2 + 8, y2 + 10, rw - 8, val > 0 ? GREEN : FAINT, y2 + 400) - 10;
      y2 += 11;
    }
    // Wearing a rank title
    y2 += 4;
    if (rank > 0) {
      int ti = ProgData.FEATS.size() + rank;
      boolean worn = s.title() == ti;
      String label = worn ? TC.s("Title worn: %s", ProgData.str("rank", Integer.toString(rank), "")) : TC.s("Wear the title %s", ProgData.str("rank", Integer.toString(rank), ""));
      int bw2 = Math.min(rw, font.width(label) + 14);
      UiKit.button(g, font, skin, label, x2, y2, bw2, 15, lastMx, lastMy, true);
      hits.add(new Hit(x2, y2, bw2, 15, () -> act(ProgressNet.OP_TITLE, worn ? -1 : ti, 0, 0), null));
      y2 += 16;
    }
    maxScroll = Math.max(0, Math.max(y, y2) - y0 - (bottom - y0 - 10) + 4);
  }

  // ------------------------------------------------------------------ doctrine

  void doctrine(GuiGraphicsExtractor g, ProgressNet.State s, int x, int y, int w, int bottom, int mx, int my) {
    int y0 = y, pactNo = Math.clamp(pact, 1, 3), lv = level();
    String[] roman = {"I", "II", "III"};
    y = wrap(g, TC.s("Three oaths of the blood, one at each age. Each gives and takes: pick the one that fits how you fight."), x, y, w, DIM, y + 400);
    y = wrap(g, TC.s("Swearing the first time is free. Changing a sworn doctrine costs Renown."), x, y, w, FAINT, y + 400) + 4;
    int gap = 6, cols = (w - gap * 2) / 3 >= 120 ? 3 : 1, cw = (w - gap * (cols - 1)) / cols;
    for (int t = 0; t < 3; t++) {
      boolean open = lv >= ProgData.DOC_LEVEL[t], prev = t == 0 || ProgData.pick(s.doctrine(), t - 1) >= 0;
      String head = TC.s("Tier %s", roman[t]) + (open ? "" : "  " + TC.s("opens at Blood Level %s", ProgData.DOC_LEVEL[t]));
      String cost = open ? TC.s("Change: %s Renown", ProgData.DOC_COST[t]) : "";
      g.text(font, head, x, y, open ? GOLD : FAINT, false);
      if (open) {
        if (font.width(head) + font.width(cost) + 8 > w) y += 10;
        g.text(font, cost, x + w - font.width(cost), y, DIM, false);
      }
      y += 11;
      int picked = ProgData.pick(s.doctrine(), t);
      // every card of a tier takes the height of the fullest one
      int ch = 0;
      for (int o = 0; o < 3; o++) ch = Math.max(ch, doctrineHeight(ProgData.DOCTRINE[pactNo][t][o], cw));
      for (int o = 0; o < 3; o++) {
        int cx = x + (o % cols) * (cw + gap), cy = y + (o / cols) * (ch + 4);
        var d = ProgData.DOCTRINE[pactNo][t][o];
        boolean mine = picked == o, usable = open && prev;
        boolean over = usable && mx >= cx && mx < cx + cw && my >= cy && my < cy + ch && my < bottom;
        UiKit.card(g, skin, cx, cy, cw, ch, mine, over);
        int ty = wrap(g, ProgData.str("doc", d.id(), "name"), cx + 7, cy + 7, cw - 14, usable ? skin.bright() : FAINT, cy + ch) + 2;
        ty = wrap(g, ProgData.str("doc", d.id(), "text"), cx + 7, ty, cw - 14, usable ? DIM : FAINT, cy + ch) + 4;
        for (var stat : Web.Stat.values()) {
          double v = d.stats()[stat.ordinal()];
          if (v == 0) continue;
          ty = wrap(g, ProgData.line(stat, v), cx + 7, ty, cw - 14, !usable ? FAINT : v > 0 ? GREEN : RED, cy + ch);
        }
        String sworn = TC.s("Sworn");
        if (mine) g.text(font, sworn, cx + cw - 7 - font.width(sworn), cy + ch - 13, GOLD, false);
        if (usable && !mine) {
          final int tier = t, opt = o;
          hits.add(new Hit(cx, cy, cw, ch, () -> act(ProgressNet.OP_DOCTRINE, tier, opt, 0), null));
        }
      }
      y += (3 + cols - 1) / cols * (ch + 4) + 4;
    }
    maxScroll = Math.max(0, y - y0 - (bottom - y0 - 10));
  }

  private int doctrineHeight(ProgData.Doctrine d, int cw) {
    int n = lines(ProgData.str("doc", d.id(), "name"), cw - 14) + lines(ProgData.str("doc", d.id(), "text"), cw - 14);
    for (var stat : Web.Stat.values()) if (d.stats()[stat.ordinal()] != 0) n += lines(ProgData.line(stat, d.stats()[stat.ordinal()]), cw - 14);
    return 7 + n * 10 + 6 + 13;
  }

  // ------------------------------------------------------------------ glyphs

  int masteryRank(int art) {
    var sy = ArtScreen.sync;
    return sy == null || art < 0 || art >= sy.mastery().length ? 0 : Mastery.levelOfXp(sy.mastery()[art]);
  }

  void glyphs(GuiGraphicsExtractor g, ProgressNet.State s, int x, int y, int w, int bottom, int mx, int my) {
    var sy = ArtScreen.sync;
    int split = Math.max(150, Math.min(w / 2, 230));
    int below = wrap(g, TC.s("Glyphs are written by use: rank %s of an art opens a slot, rank %s a second.", ProgData.GLYPH_RANK[0], ProgData.GLYPH_RANK[1]), x, y, w, DIM, bottom);
    y = below + 2;
    // the arts the player has used
    List<Integer> arts = new ArrayList<>();
    if (sy != null)
      for (int i = 0; i < Arts.ALL.size() && i < sy.mastery().length; i++) if (sy.mastery()[i] > 0 && Arts.ALL.get(i).kind() != Arts.Kind.FORM) arts.add(i);
    if (arts.isEmpty()) {
      wrap(g, TC.s("Cast an art a few times and it will show up here."), x, y + 6, w, FAINT, bottom);
      maxScroll = 0;
      return;
    }
    if (art < 0 || !arts.contains(art)) art = arts.get(0);
    int rowH = 24, listH = bottom - y - 8, per = Math.max(1, listH / rowH), first = Math.clamp(scroll / rowH, 0, Math.max(0, arts.size() - per));
    maxScroll = Math.max(0, (arts.size() - per) * rowH);
    split = Math.max(130, Math.min(w * 2 / 5, 220));
    listRight = x + split;
    for (int k = first; k < Math.min(arts.size(), first + per); k++) {
      int ai = arts.get(k), ry = y + (k - first) * rowH;
      var a = Arts.ALL.get(ai);
      boolean sel = ai == art, over = mx >= x && mx < x + split && my >= ry && my < ry + rowH - 1;
      UiKit.row(g, skin, x, ry, split, rowH - 1, sel, over);
      UiKit.art(g, ai, x + 2, ry + 3, ArtScreen.kindColor(a.kind()));
      var name = UiKit.split(font, a.label(), split - 58);
      int ny = ry + (name.size() > 1 ? 2 : 7);
      for (int n = 0; n < Math.min(2, name.size()); n++) g.text(font, name.get(n), x + 21, ny + n * 10, sel ? skin.bright() : TEXT, false);
      int rk = masteryRank(ai), pk = s.glyphsOf(ai);
      for (int sl = 0; sl < 2; sl++)
        if (sl < Glyphs.slots(rk)) UiKit.pips(g, skin, x + split - 32 + sl * 8, ry + 9, Glyphs.at(pk, sl) >= 0 ? 1 : 0, 1, GOLD);
      String r = Integer.toString(rk);
      g.text(font, r, x + split - 3 - font.width(r), ry + 8, rk >= 5 ? GOLD : DIM, false);
      final int target = ai;
      hits.add(new Hit(x, ry, split, rowH - 1, () -> {
        art = target;
        glyphScroll = 0;
      }, null));
    }
    // detail: it scrolls on its own, so no glyph is ever squeezed or left out
    int dx = x + split + 10, dw = w - split - 10, dy = y - glyphScroll, top0 = y;
    var a = Arts.ALL.get(art);
    int rk = masteryRank(art), pk = s.glyphsOf(art), open = Glyphs.slots(rk);
    g.enableScissor(dx - 2, top0 - 1, dx + dw + 2, bottom - 3);
    dy = wrap(g, a.label(), dx, dy, dw, skin.bright(), bottom + 900) + 1;
    dy = wrap(g, TC.s("Mastery rank %s of %s", rk, Mastery.MAX) + "  •  " + ArtScreen.kindName(a.kind()), dx, dy, dw, DIM, bottom + 900) + 3;
    if (open == 0) dy = wrap(g, TC.s("Reach mastery rank %s with this art to open its first glyph slot.", ProgData.GLYPH_RANK[0]), dx, dy, dw, FAINT, bottom + 900) + 3;
    boolean stack = dw < 220;
    int sw = stack ? dw : Math.min(dw / 2 - 3, 150), sh = 22;
    String[] labels = new String[2];
    for (int sl = 0; sl < 2; sl++) {
      int gi = Glyphs.at(pk, sl);
      labels[sl] = sl >= open ? TC.s("Slot %s: rank %s", sl + 1, ProgData.GLYPH_RANK[sl]) : gi < 0 ? TC.s("Slot %s: empty", sl + 1) : ProgData.str("glyph", ProgData.GLYPHS.get(gi).id(), "name");
      sh = Math.max(sh, lines(labels[sl], sw - 12) * 10 + 12);
    }
    for (int sl = 0; sl < 2; sl++) {
      boolean on = sl < open, sel = slot == sl;
      int gi = Glyphs.at(pk, sl);
      int sx = stack ? dx : dx + sl * (sw + 6), sy2 = stack ? dy + sl * (sh + 3) : dy;
      UiKit.card(g, skin, sx, sy2, sw, sh, on && sel, on && UiKit.inside(mx, my, sx, sy2, sw, sh));
      wrap(g, labels[sl], sx + 6, sy2 + 7, sw - 12, !on ? FAINT : gi < 0 ? DIM : GOLD, sy2 + sh);
      if (on && sy2 >= top0 - 4 && sy2 < bottom - 8) {
        final int slotNo = sl;
        hits.add(new Hit(sx, sy2, sw, sh, () -> slot = slotNo, () -> act(ProgressNet.OP_GLYPH, art, slotNo, -1)));
      }
    }
    dy += (stack ? 2 * (sh + 3) : sh) + 6;
    if (open > 0) {
      dy = wrap(g, TC.s("Click a glyph to set it in the chosen slot. Right-click a slot to empty it. Changing a filled slot costs %s Renown a rank.", ProgData.GLYPH_REBIND), dx, dy, dw, FAINT, bottom + 900) + 4;
      for (int i = 0; i < ProgData.GLYPHS.size(); i++) {
        var gl = ProgData.GLYPHS.get(i);
        boolean fits = Glyphs.allowed(a, gl), worn = Glyphs.at(pk, 0) == i || Glyphs.at(pk, 1) == i;
        String name = ProgData.str("glyph", gl.id(), "name"), desc = ProgData.str("glyph", gl.id(), "text"), kind = gl.attack() ? TC.s("Attacks only") : TC.s("Any art");
        boolean beside = font.width(name) + font.width(kind) + 16 <= dw;
        int gh = 6 + (lines(name, dw - 10) + lines(desc, dw - 10) + (beside ? 0 : 1)) * 10;
        boolean over = fits && my >= top0 && my < bottom - 3 && mx >= dx && mx < dx + dw && my >= dy && my < dy + gh - 1;
        UiKit.row(g, skin, dx, dy, dw, gh - 1, worn, over);
        int ty = wrap(g, name, dx + 5, dy + 3, dw - 10, !fits ? FAINT : worn ? GOLD : TEXT, dy + gh);
        if (beside) g.text(font, kind, dx + dw - 5 - font.width(kind), dy + 3, FAINT, false);
        else ty = wrap(g, kind, dx + 5, ty, dw - 10, FAINT, dy + gh);
        wrap(g, desc, dx + 5, ty, dw - 10, fits ? DIM : FAINT, dy + gh + 2);
        if (fits && dy + gh > top0 && dy < bottom - 3) {
          final int gi = i;
          int hy = Math.max(dy, top0), hh = Math.min(dy + gh - 1, bottom - 3) - hy;
          if (hh > 0) hits.add(new Hit(dx, hy, dw, hh, () -> act(ProgressNet.OP_GLYPH, art, slot, gi), null));
        }
        dy += gh;
      }
    }
    g.disableScissor();
    glyphMax = Math.max(0, dy + glyphScroll - top0 - (bottom - top0 - 6));
    glyphScroll = Math.min(glyphScroll, glyphMax);
    UiKit.scrollbar(g, skin, dx + dw + 1, top0, bottom - top0 - 4, glyphScroll, glyphMax, bottom - top0);
  }

  // ------------------------------------------------------------------ feats

  void feats(GuiGraphicsExtractor g, ProgressNet.State s, int x, int y, int w, int bottom, int mx, int my) {
    int y0 = y, done = Long.bitCount(s.feats());
    g.text(font, TC.s("%s of %s feats done", done, ProgData.FEATS.size()), x, y, GOLD, false);
    String pts = TC.s("Web points from feats and ranks: %s of %s", s.bonus(), ProgData.BONUS_POINT_CAP);
    int left = font.width(TC.s("%s of %s feats done", done, ProgData.FEATS.size()));
    if (left + font.width(pts) + 8 <= w) g.text(font, pts, x + w - font.width(pts), y, DIM, false);
    else y = wrap(g, pts, x, y + 11, w, DIM, bottom) - 10;
    y += 14;
    int cols = w >= 380 ? 2 : 1, gap = 6, cw = (w - gap * (cols - 1)) / cols;
    List<Integer> order = new ArrayList<>();
    for (int i = 0; i < ProgData.FEATS.size(); i++) if (!s.done(i)) order.add(i);
    for (int i = 0; i < ProgData.FEATS.size(); i++) if (s.done(i)) order.add(i);
    // a card holds its whole name, goal and reward; the two cards of a row share the taller height
    for (int k = 0; k < order.size(); k += cols) {
      int ch = 0;
      for (int c = 0; c < cols && k + c < order.size(); c++) ch = Math.max(ch, featHeight(s, order.get(k + c), cw));
      if (y + ch >= y0 - 20 && y <= bottom + 20)
        for (int c = 0; c < cols && k + c < order.size(); c++) featCard(g, s, order.get(k + c), x + c * (cw + gap), y, cw, ch, y0, bottom, mx, my);
      y += ch + 4;
    }
    maxScroll = Math.max(0, y - y0 - (bottom - y0 - 10));
  }

  private String featPay(ProgressNet.State s, int i) {
    var f = ProgData.FEATS.get(i);
    int cnt = Math.min(s.count(i), f.target());
    String pay = (f.points() > 0 ? TC.s("%s point", f.points()) + "  " : "") + f.renown() + " " + TC.s("Renown");
    return (s.done(i) ? TC.s("Done") : cnt + "/" + f.target()) + "  •  " + pay;
  }

  private int featTag(ProgressNet.State s, int i) {
    return ProgData.FEATS.get(i).title() ? font.width(s.title() == i ? TC.s("Worn") : TC.s("Title")) + 6 : 0;
  }

  private int featHeight(ProgressNet.State s, int i, int cw) {
    var f = ProgData.FEATS.get(i);
    int n = lines(ProgData.str("feat", f.id(), "name"), cw - 14 - featTag(s, i)) + lines(ProgData.str("feat", f.id(), "text"), cw - 14) + lines(featPay(s, i), cw - 14);
    return 5 + n * 10 + 1 + 8 + 4;
  }

  private void featCard(GuiGraphicsExtractor g, ProgressNet.State s, int i, int cx, int cy, int cw, int ch, int y0, int bottom, int mx, int my) {
    var f = ProgData.FEATS.get(i);
    boolean ok = s.done(i), worn = s.title() == i;
    boolean over = ok && f.title() && mx >= cx && mx < cx + cw && my >= cy && my < cy + ch;
    UiKit.card(g, skin, cx, cy, cw, ch, false, over);
    if (ok) g.fill(cx + 1, cy + 2, cx + 3, cy + ch - 2, GREEN);
    if (f.title()) {
      String tag = worn ? TC.s("Worn") : TC.s("Title");
      g.text(font, tag, cx + cw - 7 - font.width(tag), cy + 5, worn ? GREEN : over ? skin.bright() : GOLD, false);
    }
    int ty = wrap(g, ProgData.str("feat", f.id(), "name"), cx + 7, cy + 5, cw - 14 - featTag(s, i), ok ? skin.bright() : TEXT, cy + ch) + 1;
    ty = wrap(g, ProgData.str("feat", f.id(), "text"), cx + 7, ty, cw - 14, ok ? DIM : FAINT, cy + ch);
    int cnt = Math.min(s.count(i), f.target());
    bar(g, cx + 7, ty + 1, cw - 14, ok ? 1 : cnt / (double) f.target(), ok ? GREEN : skin.metal());
    wrap(g, featPay(s, i), cx + 7, ty + 8, cw - 14, ok ? GREEN : DIM, cy + ch + 2);
    if (ok && f.title() && cy + ch > y0 && cy < bottom) {
      final int ti = i;
      hits.add(new Hit(cx, cy, cw, ch, () -> act(ProgressNet.OP_TITLE, worn ? -1 : ti, 0, 0), null));
    }
  }

  // ------------------------------------------------------------------ torment and paragon

  void torment(GuiGraphicsExtractor g, ProgressNet.State s, int x, int y, int w, int bottom, int mx, int my) {
    int y0 = y, lv = level(), allowed = Math.min(ProgData.tormentAllowed(lv), s.tmax());
    g.text(font, TC.s("Torment"), x, y, GOLD, false);
    y += 12;
    if (lv < ProgData.TORMENT_FROM) {
      y = wrap(g, TC.s("Torment opens at Blood Level %s. Foes grow tougher and pay more, tier by tier.", ProgData.TORMENT_FROM), x, y, w, FAINT, bottom + 400);
    } else {
      y = wrap(g, TC.s("Choose how hard the world fights you. A tier opens when you fell a boss or a Nemesis in the one below, and each five Blood Levels lift the ceiling."), x, y, w, DIM, bottom + 400);
      y += 2;
      int cw = Math.max(18, Math.min(34, (w - 11 * 3) / 11));
      for (int t = 0; t <= ProgData.TORMENT_MAX; t++) {
        int cx = x + t * (cw + 3);
        boolean on = t <= allowed, sel = s.torment() == t;
        boolean over = on && mx >= cx && mx < cx + cw && my >= y && my < y + 16;
        String num = t == 0 ? "0" : ProgData.roman(t);
        if (sel) UiKit.primary(g, font, skin, num, cx, y, cw, 16, mx, my);
        else UiKit.button(g, font, skin, num, cx, y, cw, 16, mx, my, on);
        if (on) {
          final int tier = t;
          hits.add(new Hit(cx, y, cw, 16, () -> act(ProgressNet.OP_TORMENT, tier, 0, 0), null));
        }
      }
      y += 22;
      int t = s.torment();
      String[] lines = {
        TC.s("Monsters: %s%% health", Math.round(ProgData.mobHp(t) * 100)),
        TC.s("Bosses: %s%% health", Math.round(ProgData.bossHp(t) * 100)),
        TC.s("Damage you take from monsters: %s%%", Math.round(ProgData.damage(t) * 100)),
        TC.s("Renown and Paragon from kills: %s%%", Math.round(ProgData.reward(t) * 100)),
        TC.s("Elites among natives: +%s%% a tier", Math.round(ProgData.T_ELITE * 100))};
      for (var l : lines) {
        y = wrap(g, l, x, y, w, t > 0 ? TEXT : DIM, bottom + 900);
      }
    }
    y += 10;
    g.text(font, TC.s("Paragon"), x, y, GOLD, false);
    y += 12;
    if (lv < Web.MAX_LEVEL && s.paragon() == 0) {
      y = wrap(g, TC.s("At Blood Level %s all experience turns to Paragon ranks. Each rank is one point for the tracks below, small and capped.", Web.MAX_LEVEL), x, y, w, FAINT, bottom + 400);
    } else {
      int cost = ProgData.paragonCost(s.paragon() + 1);
      y = wrap(g, TC.s("Paragon rank %s  •  %s of %s experience", s.paragon(), s.paragonXp(), cost), x, y, w, TEXT, bottom + 900);
      bar(g, x, y, Math.min(w, 220), s.paragonXp() / (double) cost, Skin.ARCANE);
      y += 10;
      int left = ProgData.paragonPoints(s.paragon()) - ProgData.spentOn(s.tracks());
      y = wrap(g, TC.s("Points to spend: %s. Taking one back costs 5 Renown.", left), x, y, w, DIM, bottom + 900) + 3;
      for (int i = 0; i < ProgData.TRACKS.size(); i++) {
        var tr = ProgData.TRACKS.get(i);
        int r = i < s.tracks().length ? s.tracks()[i] : 0;
        g.text(font, ProgData.str("track", tr.id(), ""), x, y + 3, TEXT, false);
        UiKit.pips(g, skin, x + 90, y + 4, r, ProgData.TRACK_MAX, Skin.ARCANE);
        String val = ProgData.line(tr.stat(), tr.per() * r);
        String worth = r == 0 ? ProgData.line(tr.stat(), tr.per()) + " " + TC.s("a rank") : val;
        int vx = x + 90 + ProgData.TRACK_MAX * 9 + 8, extra = 0;
        if (font.width(worth) <= x + w - 40 - vx) g.text(font, worth, vx, y + 3, r == 0 ? FAINT : GREEN, false);
        else extra = wrap(g, worth, x + 8, y + 15, w - 8, r == 0 ? FAINT : GREEN, bottom + 900) - y - 15;
        final int ti = i;
        int bx = x + w - 34;
        boolean plus = left > 0 && r < ProgData.TRACK_MAX, minus = r > 0;
        UiKit.button(g, font, skin, "+", bx, y, 15, 14, mx, my, plus);
        UiKit.button(g, font, skin, "-", bx + 17, y, 15, 14, mx, my, minus);
        if (plus) hits.add(new Hit(bx, y, 15, 14, () -> act(ProgressNet.OP_TRACK, ti, 1, 0), null));
        if (minus) hits.add(new Hit(bx + 17, y, 15, 14, () -> act(ProgressNet.OP_TRACK, ti, -1, 0), null));
        y += 17 + extra;
      }
    }
    maxScroll = Math.max(0, y - y0 - (bottom - y0 - 10));
  }

  // ------------------------------------------------------------------ input

  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    if (hoverNav >= 0) {
      if (hoverNav != 3) UiKit.go(hoverNav, pact);
      return true;
    }
    for (int i = hits.size() - 1; i >= 0; i--) {
      var h = hits.get(i);
      // content scrolled above the pane is clipped away, so it is not clickable; the tab strip is
      if (h.at((int) event.x(), (int) event.y()) && (i < TABS.length || event.y() >= TOP + 3)) {
        var r = event.button() == 1 && h.alt != null ? h.alt : h.click;
        if (r != null) r.run();
        return true;
      }
    }
    return true;
  }

  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    if (tab == 2 && x > listRight) glyphScroll = Math.clamp(glyphScroll - (int) (sy * 24), 0, glyphMax);
    else scroll = Math.clamp(scroll - (int) (sy * 24), 0, maxScroll);
    return true;
  }

  public boolean keyPressed(KeyEvent e) {
    if (UiKit.navKey(e, 3, pact)) return true;
    return super.keyPressed(e);
  }
}
