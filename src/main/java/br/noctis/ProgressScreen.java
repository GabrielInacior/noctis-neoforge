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
  static final int GOLD = 0xffe3ad66, TEXT = 0xffd3c1bf, DIM = 0xffac91a2, RED = 0xffe0354f, GREEN = 0xff58e0a0, FAINT = 0xff7a6a7a;

  final int pact;
  int tab = lastTab, scroll, maxScroll, art = -1, slot, hoverNav = -1;
  private final List<Hit> hits = new ArrayList<>();

  private record Hit(int x, int y, int w, int h, Runnable click, Runnable alt) {
    boolean at(int mx, int my) {
      return mx >= x && mx < x + w && my >= y && my < y + h;
    }
  }

  ProgressScreen(int pact) {
    super(T.tr("Path"));
    this.pact = pact;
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

  void text(GuiGraphicsExtractor g, String s, int x, int y, int w, int color) {
    g.text(font, UiKit.fit(font, s, w), x, y, color, false);
  }

  /** Wrapped text; returns the y after it. Stops at {@code limit} so nothing is drawn over the border. */
  int wrap(GuiGraphicsExtractor g, String s, int x, int y, int w, int color, int limit) {
    for (var line : font.split(Component.literal(s), w)) {
      if (y + 9 > limit) break;
      g.text(font, line, x, y, color, false);
      y += 10;
    }
    return y;
  }

  void bar(GuiGraphicsExtractor g, int x, int y, int w, double frac, int color) {
    g.fill(x, y, x + w, y + 5, 0xff120c16);
    int f = (int) Math.round((w - 2) * Math.clamp(frac, 0, 1));
    g.fill(x + 1, y + 1, x + 1 + f, y + 4, color);
  }

  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    hits.clear();
    hoverNav = UiKit.nav(g, font, pact, 4, mx, my, 6, 5);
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
    // tabs
    int tx = 6, ty = 25;
    for (int i = 0; i < TABS.length; i++) {
      String label = TC.s(TABS[i]);
      int w = font.width(label) + 16;
      final int idx = i;
      boolean over = UiKit.button(g, font, pact, label, tx, ty, w, 15, mx, my, true);
      if (i == tab) g.fill(tx + 3, ty + 13, tx + w - 3, ty + 14, GOLD);
      hits.add(new Hit(tx, ty, w, 15, () -> {
        tab = idx;
        lastTab = idx;
        scroll = 0;
      }, null));
      tx += w + 3;
    }
    int top = 44, bottom = height - 6;
    UiKit.panel(g, pact, 2, 4, top, width - 8, bottom - top);
    if (s == null) {
      wrap(g, TC.s("Waiting for your character's records. Open the Pact Menu once if this stays empty."), 14, top + 12, width - 28, DIM, bottom);
      return;
    }
    int x = 12, w = width - 24;
    g.enableScissor(6, top + 3, width - 6, bottom - 2);
    switch (tab) {
      case 0 -> sheet(g, s, x, top + 8 - scroll, w, bottom);
      case 1 -> doctrine(g, s, x, top + 8 - scroll, w, bottom, mx, my);
      case 2 -> glyphs(g, s, x, top + 8, w, bottom, mx, my);
      case 3 -> feats(g, s, x, top + 8 - scroll, w, bottom, mx, my);
      default -> torment(g, s, x, top + 8 - scroll, w, bottom, mx, my);
    }
    g.disableScissor();
    UiKit.scrollbar(g, width - 9, top + 4, bottom - top - 8, scroll, maxScroll, bottom - top);
  }

  // ------------------------------------------------------------------ sheet

  void sheet(GuiGraphicsExtractor g, ProgressNet.State s, int x, int y, int w, int bottom) {
    int col = Math.max(120, (w - 14) / 2), x2 = x + col + 14, y0 = y;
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
      text(g, TC.s("%s more Renown for %s", ProgData.RANKS.get(rank + 1).need() - s.life(), ProgData.str("rank", Integer.toString(rank + 1), "")), x, y, col, DIM);
      y += 11;
    }
    text(g, TC.s("To spend: %s Renown  •  free respecs: %s", s.renown(), s.free()), x, y, col, TEXT);
    y += 11;
    text(g, TC.s("A respec now costs %s Renown", ProgData.respecCost(level())), x, y, col, DIM);
    y += 14;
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
      text(g, TC.s("Green: growth since your last milestone"), x, y + 2, col, FAINT);
      y += 14;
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
      text(g, TC.s("Tier %s: %s", ProgData.roman(t + 1), ProgData.str("doc", ProgData.DOCTRINE[pactNo][t][o].id(), "name")), x, y, col, TEXT);
      y += 10;
    }
    if (!any) {
      text(g, TC.s("Nothing yet. The first doctrine opens at Blood Level %s.", ProgData.DOC_LEVEL[0]), x, y, col, FAINT);
      y += 10;
    }
    // right column
    int y2 = y0;
    g.text(font, TC.s("Power by Blood Level"), x2, y2, GOLD, false);
    y2 += 12;
    int max = 1;
    for (int v : s.history()) max = Math.max(max, v);
    int bw = Math.max(6, Math.min(18, (col - 10) / 10 - 2)), base = y2 + 40;
    for (int i = 0; i < 10; i++) {
      int v = i < s.history().length ? s.history()[i] : 0;
      int bh = v <= 0 ? 1 : Math.max(2, (int) Math.round(38.0 * v / max));
      int bx = x2 + i * (bw + 2);
      g.fill(bx, base - bh, bx + bw, base, v > 0 ? 0xffb7384f : 0xff2a1d2c);
      if (v > 0) g.fill(bx, base - bh, bx + bw, base - bh + 1, 0xffffd0d8);
    }
    g.text(font, "10", x2, base + 2, FAINT, false);
    String hundred = "100";
    g.text(font, hundred, x2 + 9 * (bw + 2) + bw - font.width(hundred), base + 2, FAINT, false);
    y2 = base + 16;
    g.text(font, TC.s("Resonance"), x2, y2, GOLD, false);
    y2 += 12;
    y2 = wrap(g, TC.s("Arts, Callings and worn sets of one spoke. The best two spokes pay."), x2, y2, w - col - 14, FAINT, y2 + 60) + 2;
    int[] rp = s.resonance();
    var bonus = ProgData.resonance(rp);
    for (int sp = 0; sp < 6; sp++) {
      int pts = sp < rp.length ? rp[sp] : 0, step = ProgData.resonanceStep(pts);
      int cx = x2;
      g.text(font, TC.s(Web.SPOKES[sp]), cx, y2, step > 0 ? TEXT : DIM, false);
      for (int k = 0; k < 3; k++) g.fill(cx + 70 + k * 8, y2 + 1, cx + 76 + k * 8, y2 + 7, k < step ? GOLD : 0xff2a1d2c);
      double val = bonus[ProgData.RES_STAT[sp].ordinal()];
      String line = val > 0 ? ProgData.line(ProgData.RES_STAT[sp], val) : TC.s("%s points", pts);
      text(g, line, cx + 98, y2, Math.max(20, w - col - 14 - 98), val > 0 ? GREEN : FAINT);
      y2 += 11;
    }
    // Wearing a rank title
    y2 += 4;
    if (rank > 0) {
      int ti = ProgData.FEATS.size() + rank;
      boolean worn = s.title() == ti;
      String label = worn ? TC.s("Title worn: %s", ProgData.str("rank", Integer.toString(rank), "")) : TC.s("Wear the title %s", ProgData.str("rank", Integer.toString(rank), ""));
      int bw2 = Math.min(w - col - 14, font.width(label) + 14);
      UiKit.button(g, font, pact, label, x2, y2, bw2, 14, -1, -1, true);
      hits.add(new Hit(x2, y2, bw2, 14, () -> act(ProgressNet.OP_TITLE, worn ? -1 : ti, 0, 0), null));
      y2 += 16;
    }
    maxScroll = Math.max(0, Math.max(y, y2) - y0 - (bottom - y0 - 10));
  }

  // ------------------------------------------------------------------ doctrine

  void doctrine(GuiGraphicsExtractor g, ProgressNet.State s, int x, int y, int w, int bottom, int mx, int my) {
    int y0 = y, pactNo = Math.clamp(pact, 1, 3), lv = level();
    String[] roman = {"I", "II", "III"};
    y = wrap(g, TC.s("Three oaths of the blood, one at each age. Each gives and takes: pick the one that fits how you fight."), x, y, w, DIM, y + 400);
    y = wrap(g, TC.s("Swearing the first time is free. Changing a sworn doctrine costs Renown."), x, y, w, FAINT, y + 400) + 4;
    int gap = 6, cw = (w - gap * 2) / 3, lines = cw < 170 ? 4 : 2, ch = 19 + 10 * lines + 4 + 10 * 5 + 8;
    for (int t = 0; t < 3; t++) {
      boolean open = lv >= ProgData.DOC_LEVEL[t], prev = t == 0 || ProgData.pick(s.doctrine(), t - 1) >= 0;
      g.text(font, TC.s("Tier %s", roman[t]) + "  " + (open ? "" : TC.s("opens at Blood Level %s", ProgData.DOC_LEVEL[t])), x, y, open ? GOLD : FAINT, false);
      if (open) {
        String cost = TC.s("Change: %s Renown", ProgData.DOC_COST[t]);
        g.text(font, cost, x + w - font.width(cost), y, DIM, false);
      }
      y += 11;
      int picked = ProgData.pick(s.doctrine(), t);
      for (int o = 0; o < 3; o++) {
        int cx = x + o * (cw + gap);
        var d = ProgData.DOCTRINE[pactNo][t][o];
        boolean mine = picked == o, usable = open && prev;
        boolean over = usable && mx >= cx && mx < cx + cw && my >= y && my < y + ch && my < bottom;
        UiKit.panel(g, pact, mine ? 1 : over ? 0 : 2, cx, y, cw, ch);
        String sworn = TC.s("Sworn");
        text(g, ProgData.str("doc", d.id(), "name"), cx + 7, y + 7, cw - 14 - (mine ? font.width(sworn) + 6 : 0), usable ? 0xffffe5b4 : FAINT);
        wrap(g, ProgData.str("doc", d.id(), "text"), cx + 7, y + 19, cw - 14, usable ? DIM : FAINT, y + 19 + 10 * lines);
        int ty = y + 19 + 10 * lines + 4;
        for (var stat : Web.Stat.values()) {
          double v = d.stats()[stat.ordinal()];
          if (v == 0) continue;
          text(g, ProgData.line(stat, v), cx + 7, ty, cw - 14, !usable ? FAINT : v > 0 ? GREEN : RED);
          ty += 10;
        }
        if (mine) g.text(font, sworn, cx + cw - 7 - font.width(sworn), y + 7, GOLD, false);
        if (usable && !mine) {
          final int tier = t, opt = o;
          hits.add(new Hit(cx, y, cw, ch, () -> act(ProgressNet.OP_DOCTRINE, tier, opt, 0), null));
        }
      }
      y += ch + 8;
    }
    maxScroll = Math.max(0, y - y0 - (bottom - y0 - 10));
  }

  // ------------------------------------------------------------------ glyphs

  int masteryRank(int art) {
    var sy = ArtScreen.sync;
    return sy == null || art < 0 || art >= sy.mastery().length ? 0 : Mastery.levelOfXp(sy.mastery()[art]);
  }

  void glyphs(GuiGraphicsExtractor g, ProgressNet.State s, int x, int y, int w, int bottom, int mx, int my) {
    var sy = ArtScreen.sync;
    int split = Math.max(150, Math.min(w / 2, 230));
    text(g, TC.s("Glyphs are written by use: rank %s of an art opens a slot, rank %s a second.", ProgData.GLYPH_RANK[0], ProgData.GLYPH_RANK[1]), x, y, w, DIM);
    y += 12;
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
    int rowH = 17, listH = bottom - y - 8, per = Math.max(1, listH / rowH), first = Math.clamp(scroll / rowH, 0, Math.max(0, arts.size() - per));
    maxScroll = Math.max(0, (arts.size() - per) * rowH);
    for (int k = first; k < Math.min(arts.size(), first + per); k++) {
      int ai = arts.get(k), ry = y + (k - first) * rowH;
      var a = Arts.ALL.get(ai);
      boolean sel = ai == art, over = mx >= x && mx < x + split && my >= ry && my < ry + rowH - 1;
      g.fill(x, ry, x + split, ry + rowH - 1, sel ? 0xff3a2538 : over ? 0xff2a1d2c : 0xff1a1222);
      UiKit.art(g, ai, x + 1, ry, ArtScreen.kindColor(a.kind()));
      text(g, a.label(), x + 20, ry + 4, split - 62, sel ? 0xffffe5b4 : TEXT);
      int rk = masteryRank(ai), pk = s.glyphsOf(ai);
      for (int sl = 0; sl < 2; sl++)
        g.fill(x + split - 38 + sl * 10, ry + 4, x + split - 31 + sl * 10, ry + 11, sl >= Glyphs.slots(rk) ? 0xff120c16 : Glyphs.at(pk, sl) >= 0 ? GOLD : 0xff5a4560);
      String r = Integer.toString(rk);
      g.text(font, r, x + split - 12, ry + 4, rk >= 5 ? GOLD : DIM, false);
      final int target = ai;
      hits.add(new Hit(x, ry, split, rowH - 1, () -> art = target, null));
    }
    // detail
    int dx = x + split + 12, dw = w - split - 12, dy = y;
    var a = Arts.ALL.get(art);
    int rk = masteryRank(art), pk = s.glyphsOf(art), open = Glyphs.slots(rk);
    g.text(font, a.label(), dx, dy, 0xffffe5b4, false);
    dy += 11;
    text(g, TC.s("Mastery rank %s of %s", rk, Mastery.MAX) + "  •  " + ArtScreen.kindName(a.kind()), dx, dy, dw, DIM);
    dy += 13;
    if (open == 0) {
      dy = wrap(g, TC.s("Reach mastery rank %s with this art to open its first glyph slot.", ProgData.GLYPH_RANK[0]), dx, dy, dw, FAINT, bottom);
    }
    for (int sl = 0; sl < 2; sl++) {
      boolean on = sl < open, sel = slot == sl;
      int gi = Glyphs.at(pk, sl);
      int sw = Math.min(dw / 2 - 3, 150), sx = dx + sl * (sw + 6);
      UiKit.panel(g, pact, !on ? 2 : sel ? 1 : 0, sx, dy, sw, 22);
      String label = !on ? TC.s("Slot %s: rank %s", sl + 1, ProgData.GLYPH_RANK[sl]) : gi < 0 ? TC.s("Slot %s: empty", sl + 1) : ProgData.str("glyph", ProgData.GLYPHS.get(gi).id(), "name");
      text(g, label, sx + 6, dy + 7, sw - 12, !on ? FAINT : gi < 0 ? DIM : GOLD);
      if (on) {
        final int slotNo = sl;
        hits.add(new Hit(sx, dy, sw, 22, () -> slot = slotNo, () -> act(ProgressNet.OP_GLYPH, art, slotNo, -1)));
      }
    }
    dy += 28;
    if (open > 0) {
      text(g, TC.s("Click a glyph to set it in the chosen slot. Right-click a slot to empty it. Changing a filled slot costs %s Renown a rank.", ProgData.GLYPH_REBIND), dx, dy, dw, FAINT);
      dy += 12;
      int gh = dw > 380 ? 24 : 24 + 10;
      for (int i = 0; i < ProgData.GLYPHS.size() && dy + gh <= bottom - 4; i++) {
        var gl = ProgData.GLYPHS.get(i);
        boolean fits = Glyphs.allowed(a, gl), worn = Glyphs.at(pk, 0) == i || Glyphs.at(pk, 1) == i;
        boolean over = fits && mx >= dx && mx < dx + dw && my >= dy && my < dy + gh - 1;
        g.fill(dx, dy, dx + dw, dy + gh - 1, worn ? 0xff3a2538 : over ? 0xff2a1d2c : 0xff1a1222);
        int nameW = Math.min(90, dw / 3);
        text(g, ProgData.str("glyph", gl.id(), "name"), dx + 5, dy + 3, nameW, !fits ? FAINT : worn ? GOLD : TEXT);
        wrap(g, ProgData.str("glyph", gl.id(), "text"), dx + 5 + nameW + 4, dy + 3, dw - nameW - 14, fits ? DIM : FAINT, dy + gh - 1);
        text(g, gl.attack() ? TC.s("Attacks only") : TC.s("Any art"), dx + 5, dy + 13, nameW, FAINT);
        if (fits) {
          final int gi = i;
          hits.add(new Hit(dx, dy, dw, gh - 1, () -> act(ProgressNet.OP_GLYPH, art, slot, gi), null));
        }
        dy += gh;
      }
    }
  }

  // ------------------------------------------------------------------ feats

  void feats(GuiGraphicsExtractor g, ProgressNet.State s, int x, int y, int w, int bottom, int mx, int my) {
    int y0 = y, done = Long.bitCount(s.feats());
    g.text(font, TC.s("%s of %s feats done", done, ProgData.FEATS.size()), x, y, GOLD, false);
    String pts = TC.s("Web points from feats and ranks: %s of %s", s.bonus(), ProgData.BONUS_POINT_CAP);
    g.text(font, UiKit.fit(font, pts, w / 2), x + w - Math.min(w / 2, font.width(pts)), y, DIM, false);
    y += 14;
    int cols = w >= 330 ? 2 : 1, gap = 6, cw = (w - gap * (cols - 1)) / cols, ch = 40;
    List<Integer> order = new ArrayList<>();
    for (int i = 0; i < ProgData.FEATS.size(); i++) if (!s.done(i)) order.add(i);
    for (int i = 0; i < ProgData.FEATS.size(); i++) if (s.done(i)) order.add(i);
    for (int k = 0; k < order.size(); k++) {
      int i = order.get(k), cx = x + (k % cols) * (cw + gap), cy = y + (k / cols) * (ch + 4);
      if (cy + ch < y0 - 100 || cy > bottom + 40) continue;
      var f = ProgData.FEATS.get(i);
      boolean ok = s.done(i), worn = s.title() == i;
      boolean over = ok && f.title() && mx >= cx && mx < cx + cw && my >= cy && my < cy + ch;
      UiKit.panel(g, pact, ok ? 1 : 2, cx, cy, cw, ch);
      text(g, ProgData.str("feat", f.id(), "name"), cx + 7, cy + 5, cw - 14 - (f.title() ? 40 : 0), ok ? 0xffffe5b4 : TEXT);
      if (f.title()) {
        String tag = worn ? TC.s("Worn") : TC.s("Title");
        g.text(font, tag, cx + cw - 7 - font.width(tag), cy + 5, worn ? GREEN : over ? 0xffffe5b4 : GOLD, false);
      }
      text(g, ProgData.str("feat", f.id(), "text"), cx + 7, cy + 16, cw - 14, ok ? DIM : FAINT);
      int cnt = Math.min(s.count(i), f.target());
      String pay = (f.points() > 0 ? TC.s("%s point", f.points()) + "  " : "") + f.renown() + " " + TC.s("Renown");
      String prog = ok ? TC.s("Done") : cnt + "/" + f.target();
      String right = prog + "  •  " + pay;
      int rw = Math.min(font.width(right), cw / 2 + 10);
      bar(g, cx + 7, cy + 29, cw - 14 - rw - 8, ok ? 1 : cnt / (double) f.target(), ok ? GREEN : 0xff8d6146);
      g.text(font, UiKit.fit(font, right, rw), cx + cw - 7 - rw, cy + 27, ok ? GREEN : DIM, false);
      if (ok && f.title()) {
        final int ti = i;
        hits.add(new Hit(cx, cy, cw, ch, () -> act(ProgressNet.OP_TITLE, worn ? -1 : ti, 0, 0), null));
      }
    }
    y += (order.size() + cols - 1) / cols * (ch + 4);
    maxScroll = Math.max(0, y - y0 - (bottom - y0 - 10));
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
        UiKit.panel(g, pact, sel ? 1 : over ? 0 : on ? 0 : 2, cx, y, cw, 16);
        g.centeredText(font, Component.literal(t == 0 ? "0" : ProgData.roman(t)), cx + cw / 2, y + 4, sel ? 0xffffe5b4 : on ? TEXT : FAINT);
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
        text(g, l, x, y, w, t > 0 ? TEXT : DIM);
        y += 10;
      }
    }
    y += 10;
    g.text(font, TC.s("Paragon"), x, y, GOLD, false);
    y += 12;
    if (lv < Web.MAX_LEVEL && s.paragon() == 0) {
      y = wrap(g, TC.s("At Blood Level %s all experience turns to Paragon ranks. Each rank is one point for the tracks below, small and capped.", Web.MAX_LEVEL), x, y, w, FAINT, bottom + 400);
    } else {
      int cost = ProgData.paragonCost(s.paragon() + 1);
      text(g, TC.s("Paragon rank %s  •  %s of %s experience", s.paragon(), s.paragonXp(), cost), x, y, w, TEXT);
      y += 10;
      bar(g, x, y, Math.min(w, 220), s.paragonXp() / (double) cost, 0xffa76bff);
      y += 10;
      int left = ProgData.paragonPoints(s.paragon()) - ProgData.spentOn(s.tracks());
      text(g, TC.s("Points to spend: %s. Taking one back costs 5 Renown.", left), x, y, w, DIM);
      y += 13;
      for (int i = 0; i < ProgData.TRACKS.size(); i++) {
        var tr = ProgData.TRACKS.get(i);
        int r = i < s.tracks().length ? s.tracks()[i] : 0;
        g.text(font, ProgData.str("track", tr.id(), ""), x, y + 3, TEXT, false);
        for (int k = 0; k < ProgData.TRACK_MAX; k++) g.fill(x + 90 + k * 9, y + 3, x + 97 + k * 9, y + 10, k < r ? 0xffa76bff : 0xff2a1d2c);
        String val = ProgData.line(tr.stat(), tr.per() * r);
        text(g, r == 0 ? ProgData.line(tr.stat(), tr.per()) + " " + TC.s("a rank") : val, x + 90 + ProgData.TRACK_MAX * 9 + 8, y + 3, Math.max(30, w - 90 - ProgData.TRACK_MAX * 9 - 50), r == 0 ? FAINT : GREEN);
        final int ti = i;
        int bx = x + w - 34;
        boolean plus = left > 0 && r < ProgData.TRACK_MAX, minus = r > 0;
        UiKit.button(g, font, pact, "+", bx, y, 15, 14, mx, my, plus);
        UiKit.button(g, font, pact, "-", bx + 17, y, 15, 14, mx, my, minus);
        if (plus) hits.add(new Hit(bx, y, 15, 14, () -> act(ProgressNet.OP_TRACK, ti, 1, 0), null));
        if (minus) hits.add(new Hit(bx + 17, y, 15, 14, () -> act(ProgressNet.OP_TRACK, ti, -1, 0), null));
        y += 17;
      }
    }
    maxScroll = Math.max(0, y - y0 - (bottom - y0 - 10));
  }

  // ------------------------------------------------------------------ input

  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    if (hoverNav >= 0) {
      if (hoverNav != 4) UiKit.go(hoverNav, pact);
      return true;
    }
    if (event.y() < 44) return true;
    for (int i = hits.size() - 1; i >= 0; i--) {
      var h = hits.get(i);
      if (h.at((int) event.x(), (int) event.y())) {
        var r = event.button() == 1 && h.alt != null ? h.alt : h.click;
        if (r != null) r.run();
        return true;
      }
    }
    return true;
  }

  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    scroll = Math.clamp(scroll - (int) (sy * 24), 0, maxScroll);
    return true;
  }

  public boolean keyPressed(KeyEvent e) {
    if (UiKit.navKey(e, 4, pact)) return true;
    return super.keyPressed(e);
  }
}
