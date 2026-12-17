package br.noctis;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

/** The Blood Web: drag to pan, scroll to zoom, click a lit node to take it. */
final class WebScreen extends Screen {
  static Web.Sync web;
  double panX, panY, zoom = 1;
  boolean dragging;
  int hover = -1;

  WebScreen() {
    super(T.tr("Blood Web"));
  }

  public boolean isPauseScreen() {
    return false;
  }

  boolean taken(int id) {
    var w = web;
    return w != null && id >> 6 < w.bits().length && (w.bits()[id >> 6] & (1L << (id & 63))) != 0;
  }

  boolean open(int id) {
    if (taken(id)) return false;
    for (int n : Web.LINKS.get(id)) if (taken(n)) return true;
    return false;
  }

  int sx(Web.Node n) {
    return (int) Math.round(width / 2.0 + panX + n.x() * zoom);
  }

  int sy(Web.Node n) {
    return (int) Math.round(height / 2.0 + 10 + panY + n.y() * zoom);
  }

  static final java.util.Map<String, Boolean> HAS = new java.util.HashMap<>();

  static net.minecraft.resources.Identifier tex(String path) {
    return net.minecraft.resources.Identifier.fromNamespaceAndPath(
        "noctis", "textures/gui/web/" + path + ".png");
  }

  static boolean has(String path) {
    return HAS.computeIfAbsent(
        path, p -> Minecraft.getInstance().getResourceManager().getResource(tex(p)).isPresent());
  }

  int pact() {
    var c = NoctisClient.current;
    return c == null || c.path() == 0 ? 1 : c.path();
  }

  void blit(
      GuiGraphicsExtractor g,
      String sheet,
      int x,
      int y,
      int u,
      int v,
      int w,
      int h,
      int tw,
      int th) {
    g.blit(
        net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED,
        tex(sheet),
        x,
        y,
        u,
        v,
        w,
        h,
        tw,
        th);
  }

  /** Each bloodline has its own backdrop behind the web; the pact's chapel before an Oath. */
  String backdrop() {
    if (line() >= 0 && has("backdrop_" + Bloodline.LINES[line()].id())) return "backdrop_" + Bloodline.LINES[line()].id();
    return "chapel_" + pact();
  }

  /** The sworn bloodline (absolute index), or -1. */
  int line() {
    var s = ArtScreen.sync;
    return s == null ? -1 : s.line();
  }

  int level() {
    return web == null ? 1 : web.level();
  }

  /** Lit links and taken core nodes glow in the bloodline's colour (the pact's before an Oath). */
  int clanHue() {
    if (line() >= 0) return 0xff000000 | Bloodline.LINES[line()].hue();
    return pact() == 1 ? 0xffd0142c : pact() == 2 ? 0xff9ad0ff : 0xffe3ad66;
  }

  int gate(int id) {
    if (Web.SLOT_OF.containsKey(id)) {
      int art = Web.artOf(id, pact(), line());
      return art < 0 ? Integer.MAX_VALUE : Arts.ALL.get(art).level();
    }
    return Web.GATE.getOrDefault(id, 1);
  }

  String sigils() {
    if (line() >= 0) {
      String own = "sigils_" + Bloodline.LINES[line()].id();
      if (UiKit.has(own)) return own;
    }
    return "sigils" + pact();
  }

  /** An octagon, the shape of the Grimoire's talent seals. */
  void octagon(GuiGraphicsExtractor g, int r, int color) {
    int cut = Math.max(1, r * 2 / 5);
    for (int j = -r; j <= r; j++) {
      int w = Math.min(r, r + cut - Math.abs(j));
      g.fill(-w, j, w + 1, j + 1, color);
    }
  }

  /**
   * Core nodes: pact talents as small seals, and the actives (innate powers and library arts) as
   * large octagons in the bloodline's colour with a gold ring once taken.
   */
  void core(GuiGraphicsExtractor g, Web.Node n, int x, int y, int size, boolean got, boolean can) {
    boolean big = n.kind() != Web.Kind.TALENT, over = hover == n.id();
    int clan = clanHue(), r = size / 2;
    int art = n.kind() == Web.Kind.ART ? Web.artOf(n.id(), pact(), line()) : -1;
    boolean empty = n.kind() == Web.Kind.ART && art < 0;
    g.pose().pushMatrix();
    g.pose().translate(x, y);
    String[] sheet = sealSheet(big);
    float icon;
    if (sheet != null) {
      // Painted seal: columns locked, open, taken; one row per bloodline in the *_lines sheets.
      int fs = big ? 34 : 20, row = Integer.parseInt(sheet[1]), rows = Integer.parseInt(sheet[2]);
      int state = got ? 2 : can && !empty ? 1 : 0;
      float sc = size / (float) fs;
      g.pose().pushMatrix();
      g.pose().scale(sc, sc);
      blit(g, sheet[0], -fs / 2, -fs / 2, state * fs, row * fs, fs, fs, fs * 3, fs * rows);
      g.pose().popMatrix();
      // The icon fills the socket: 20 of 34 px on an active seal, 16 of 20 on a talent seal.
      icon = size * (big ? 20f / 34f : 16f / 20f) / 16f;
    } else {
      int rim = got ? 0xffffd27a : over ? 0xffffe5b4 : can ? clan : empty ? 0xff2a1d30 : 0xff4a3442;
      octagon(g, r, 0xff0d0812);
      octagon(g, r - 1, rim);
      octagon(g, r - (big ? 3 : 2), got ? (clan & 0x00ffffff) | 0xff000000 : 0xff150e1c);
      octagon(g, r - (big ? 4 : 3), got ? 0xff2a1520 : 0xff150e1c);
      if (big && got) {
        // A second, inner ring in the bloodline's colour marks an active the player owns.
        octagon(g, r - 2, 0xffffd27a);
        octagon(g, r - 3, clan);
        octagon(g, r - 4, 0xff1c1118);
      }
      icon = (size - (big ? 9 : 6)) / 16f;
    }
    g.pose().pushMatrix();
    g.pose().scale(icon, icon);
    if (n.kind() == Web.Kind.ART) {
      if (!empty) UiKit.art(g, art, -8, -8, clan);
    } else {
      int t = Web.TALENT_OF.get(n.id()), sig = t >= 8 && t <= 11 ? t + 13 : t;
      g.blit(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED,
          net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", "textures/gui/" + sigils() + ".png"),
          -8, -8, sig * 16, 0, 16, 16, 400, 16);
    }
    if (!got && !can) g.fill(-8, -8, 8, 8, 0x9a100a18);
    g.pose().popMatrix();
    if (over) octagon(g, r - 1, 0x26ffffff);
    g.pose().popMatrix();
  }

  /**
   * The painted seal sheet for core nodes as {texture, row, rows}: the sworn bloodline's row of
   * seal_lines / talent_lines, else the pact's seal_p / talent_p, else null (procedural fallback).
   */
  String[] sealSheet(boolean big) {
    String base = big ? "seal" : "talent";
    int l = line();
    if (l >= 0 && Bloodline.pact(l) == pact() && has(base + "_lines")) return new String[] {base + "_lines", String.valueOf(l), String.valueOf(Bloodline.LINES.length)};
    if (has(base + "_" + pact())) return new String[] {base + "_" + pact(), "0", "1"};
    return null;
  }

  public void extractBackground(GuiGraphicsExtractor g, int x, int y, float a) {
    int w = Math.max(width, (int) Math.ceil(height * 1.6));
    int h = Math.max(height, (int) Math.ceil(width / 1.6));
    g.blit(
        net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED,
        tex(backdrop()),
        (width - w) / 2,
        (height - h) / 2,
        0,
        0,
        w,
        h,
        w,
        h);
    // Only the landscape is dimmed. Nodes, links, labels and tooltips are drawn afterwards.
    g.fill(0,0,width,height,0xc20b0814);
  }

  /**
   * A link between two nodes: one rotated 1-px quad instead of a fill per pixel, and nothing at
   * all when both ends are off the same side of the screen.
   */
  void line(GuiGraphicsExtractor g, int x0, int y0, int x1, int y1, int color) {
    if (x0 < 0 && x1 < 0 || y0 < 0 && y1 < 0 || x0 >= width && x1 >= width || y0 >= height && y1 >= height) return;
    float dx = x1 - x0, dy = y1 - y0, len = (float) Math.sqrt(dx * dx + dy * dy);
    if (len < .5f) return;
    g.pose().pushMatrix();
    g.pose().translate(x0 + .5f, y0 + .5f);
    g.pose().rotate((float) Math.atan2(dy, dx));
    g.fill(0, 0, Math.round(len), 1, color);
    g.pose().popMatrix();
  }

  void diamond(GuiGraphicsExtractor g, int x, int y, int r, int color) {
    for (int j = -r; j <= r; j++) {
      int w = r - Math.abs(j);
      g.fill(x - w, y + j, x + w + 1, y + j + 1, color);
    }
  }

  static long perfNanos, perfFrames;

  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    long t0 = System.nanoTime();
    draw(g, mx, my);
    if (PERF && ++perfFrames % 60 == 0) {
      perfNanos += System.nanoTime() - t0;
      System.out.println("NOCTIS WEBPERF zoom=" + zoom + " ms=" + (System.nanoTime() - t0) / 1e6);
    }
  }

  static final boolean PERF = Boolean.getBoolean("noctis.perf");

  void draw(GuiGraphicsExtractor g, int mx, int my) {
    hover = -1;
    for (var e : Web.EDGES) {
      var a = Web.NODES.get(e[0]);
      var b = Web.NODES.get(e[1]);
      boolean lit = taken(a.id()) && taken(b.id());
      boolean near = taken(a.id()) || taken(b.id());
      int litC = clanHue();
      line(g, sx(a), sy(a), sx(b), sy(b), lit ? litC : near ? 0xff7a4a56 : 0xff35263a);
      if (lit) line(g, sx(a), sy(a) + 1, sx(b), sy(b) + 1, litC & 0x80ffffff);
    }
    g.nextStratum();
    for (var n : Web.NODES) {
      int x = sx(n), y = sy(n);
      int size = WebLayout.diameter(n, zoom);
      int r = size / 2;
      if (x + r < 0 || x - r >= width || y + r < 26 || y - r >= height - 16) continue;
      if (Math.hypot(mx - x, my - y) <= r + .5 && my >= 26 && my < height - 16) hover = n.id();
      int hue = n.spoke() < 0 ? 0xffe3ad66 : 0xff000000 | Web.SPOKE_HUE[n.spoke()];
      boolean got = taken(n.id()), can = open(n.id()) && level() >= gate(n.id());
      if (n.kind() == Web.Kind.TALENT || n.kind() == Web.Kind.ACTIVE || n.kind() == Web.Kind.ART) {
        if (size >= 10) {
          core(g, n, x, y, size, got, can);
          continue;
        }
      }
      String frames = "frames_" + pact();
      if (size < 10) {
        int radius = r;
        diamond(
            g,
            x,
            y,
            radius,
            hover == n.id() ? 0xffffffff : got ? 0xffffcb78 : can ? hue : 0xff78637a);
        if (radius >= 2) diamond(g, x, y, radius - 1, got ? hue : 0xff17101e);
        continue;
      }
      if (has(frames) && has("icons")) {
        // Frames: minor 20, notable 26, keystone 34 px; columns locked, open, taken.
        int fs =
            n.kind() == Web.Kind.KEYSTONE || n.kind() == Web.Kind.ORIGIN
                ? 34
                : n.kind() == Web.Kind.NOTABLE || n.kind() == Web.Kind.BOON ? 26 : 20;
        int fv = fs == 20 ? 0 : fs == 26 ? 20 : 46;
        int state = got ? 2 : can ? 1 : 0;
        g.pose().pushMatrix();
        g.pose().translate(x, y);
        float sc = size / (float) fs;
        g.pose().scale(sc, sc);
        blit(g, frames, -fs / 2, -fs / 2, state * fs, fv, fs, fs, 102, 80);
        int iu, iv;
        if (n.kind() == Web.Kind.BOON) {
          var holder = Web.effect(Web.boonEffect(Web.BOONS.get(n.id()), pact()));
          if (holder != null)
            g.blitSprite(
                net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED,
                net.minecraft.client.gui.Gui.getMobEffectSprite(holder),
                -9,
                -9,
                18,
                18);
          if (!got && !can) g.fill(-8, -8, 8, 8, 0x90100a18);
          g.pose().popMatrix();
          continue;
        } else if (n.kind() == Web.Kind.KEYSTONE) {
          iu = n.spoke() * 16;
          iv = 16;
        } else if (n.kind() == Web.Kind.ORIGIN) {
          iu = 6 * 16;
          iv = 16;
        } else {
          iu = n.stats()[0].ordinal() * 16;
          iv = n.kind() == Web.Kind.NOTABLE ? 32 : 0;
        }

        blit(g, "icons", -8, -8, iu, iv, 16, 16, 256, 48);
        if (!got && !can) g.fill(-8, -8, 8, 8, 0x90100a18);
        if (hover == n.id()) g.fill(-fs / 2, -fs / 2, fs / 2, fs / 2, 0x30ffffff);
        g.pose().popMatrix();
        continue;
      }
      diamond(g, x, y, r - 1, got ? 0xffffe5b4 : can ? 0xffc0907a : 0xff2a1d30);
      diamond(g, x, y, r - 2, got ? hue : can ? (hue & 0x00ffffff) | 0x90000000 : 0xff15101d);
      if (n.kind() == Web.Kind.KEYSTONE) diamond(g, x, y, r - 4, got ? 0xffffffff : 0xff3a2a40);
      if (hover == n.id()) diamond(g, x, y, r - 1, 0x50ffffff);
    }
    var w = web;
    int level = w == null ? 1 : w.level(), points = w == null ? 0 : w.points();
    if (zoom >= .95)
      for (int s = 0; s < 6; s++) {
        double angle = Math.toRadians(-90 + s * 60);
        int lx = (int) (width / 2.0 + panX + Math.cos(angle) * (455 + Web.CORE) * zoom),
            ly = (int) (height / 2.0 + 10 + panY + Math.sin(angle) * (455 + Web.CORE) * zoom);
        g.centeredText(
            font, Component.literal(TC.s(Web.SPOKES[s])), lx, ly, 0xff000000 | Web.SPOKE_HUE[s]);
      }
    g.nextStratum();
    if (my < 26 || my >= height - 16) hover = -1;
    g.fill(0, 0, width, 26, 0xff100a18);
    g.fill(0, 25, width, 26, 0xff75503c);
    g.fill(0, height - 17, width, height - 16, 0xff75503c);
    for (int u : new int[] {10, width - 11})
      for (int v : new int[] {25, height - 17}) {
        diamond(g, u, v, 3, 0xffd89b5e);
        diamond(g, u, v, 2, 0xff751737);
      }
    hoverNav = UiKit.nav(g, font, pact(), 1, mx, my, 6, 5);
    // Level and points share the space right of the shortcut tabs; the level sits centred in the gap.
    String pts = points == 1 ? TC.s("%s point", points) : TC.s("%s points", points);
    int ptsX = width - 8 - font.width(pts), navEnd = 6 + UiKit.navWidth(font);
    g.text(font, pts, ptsX, 9, points > 0 ? 0xff9cdeb2 : 0xffac91a2);
    int gap = ptsX - navEnd - 16, lc = (navEnd + ptsX) / 2;
    String short1 = TC.s("Blood Level %s", level);
    String full = short1 + (level < Web.MAX_LEVEL && w != null ? "   " + w.xp() + " / " + w.need() : "");
    String text = font.width(full) <= gap ? full : font.width(short1) <= gap ? short1 : TC.s("Lv %s", level);
    g.centeredText(font, Component.literal(text), lc, 5, 0xffffe5b4);
    if (w != null && level < Web.MAX_LEVEL) {
      int half = Math.max(20, Math.min(80, gap / 2));
      g.fill(lc - half, 16, lc + half, 19, 0xff3a2430);
      g.fill(lc - half, 16, lc - half + 2 * half * w.xp() / Math.max(1, w.need()), 19, 0xffe0354f);
    }
    g.fill(0, height - 16, width, height, 0xee100a18);
    String hint = TC.s("Drag to move  •  Scroll to zoom  •  F whole web  •  R reset  •  Tab next screen");
    if (font.width(hint) > width - 16) hint = font.plainSubstrByWidth(hint, width - 28) + "…";
    g.centeredText(
        font,
        Component.literal(hint),
        width / 2,
        height - 12,
        0xff8a7a8a);
    if (line() < 0) {
      // A pact with no bloodline: the web stays dark until an Oath gives the blood a school.
      g.fill(0, height / 2 - 26, width, height / 2 + 26, 0xd0100a18);
      g.centeredText(font, Component.literal(TC.s("Your blood has no school yet")), width / 2, height / 2 - 14, 0xffe3ad66);
      int ny = height / 2 + 2;
      for (var s : font.split(Component.literal(TC.s("Swear the Oath of a bloodline to open the Blood Web, your form, powers and arts.")), Math.min(width - 40, 420))) {
        g.centeredText(font, s, width / 2, ny, 0xffd3c1bf);
        ny += 10;
      }
      return;
    }
    if (hover >= 0) {
      var n = Web.NODES.get(hover);
      var lines = new ArrayList<Component>();
      if (n.kind() == Web.Kind.TALENT || n.kind() == Web.Kind.ACTIVE || n.kind() == Web.Kind.ART) {
        coreTooltip(g, n, lines, points, mx, my);
        return;
      }
      String title = n.name() != null ? TC.s(n.name()) : TC.s("Minor Node");
      lines.add(
          Component.literal(title).withColor(n.spoke() < 0 ? 0xe3ad66 : Web.SPOKE_HUE[n.spoke()]));
      for (int i = 0; i < n.stats().length; i++) {
        var st = n.stats()[i];
        double v = n.values()[i];
        String num = v == Math.rint(v) ? String.valueOf((int) v) : String.valueOf(v);
        lines.add(Component.literal("+" + num + st.unit + " " + TC.s(st.label)).withColor(0xd3c1bf));
      }
      if (n.kind() == Web.Kind.BOON) {
        var holder = Web.effect(Web.boonEffect(Web.BOONS.get(n.id()), pact()));
        if (holder != null)
          lines.add(
              T.tr("Permanent %s", Component.translatable(holder.value().getDescriptionId()).withColor(0x9cdeb2))
                  .withColor(0xffd84a));
      } else if (n.info() != null) lines.add(Component.literal(TC.s(n.info())).withColor(0xffd84a));
      lines.add(
          Component.literal(
                  taken(n.id())
                      ? TC.s("Taken")
                      : open(n.id())
                          ? points > 0 ? TC.s("Click to take") : TC.s("No points left")
                          : TC.s("Not connected"))
              .withColor(taken(n.id()) ? 0x9cdeb2 : 0x8a7a8a));
      g.setComponentTooltipForNextFrame(font, lines, mx, my);
    }
  }

  int hoverNav = -1;

  void coreTooltip(GuiGraphicsExtractor g, Web.Node n, List<Component> lines, int points, int mx, int my) {
    int need = gate(n.id());
    if (n.kind() == Web.Kind.ART) {
      int art = Web.artOf(n.id(), pact(), line());
      if (art < 0) {
        lines.add(Component.literal(TC.s("Bloodline art")).withColor(0xac91a2));
        lines.add(Component.literal(TC.s("Swear an Oath: your bloodline's arts fill these seals.")).withColor(0x8a7a8a));
      } else {
        var a = Arts.ALL.get(art);
        lines.add(Component.literal(a.label()).withColor(ArtScreen.kindColor(a.kind()) & 0xffffff));
        lines.add(Component.literal(TC.s("Active art  •  %s  •  %s", ArtScreen.kindName(a.kind()), TC.s(Web.SPOKES[n.spoke()]))).withColor(0xac91a2));
        for (var s : font.split(Component.literal(a.text()), 220)) lines.add(Component.literal(toText(s)).withColor(0xd3c1bf));
        lines.add(Component.literal(TC.s("%s energy  •  %ss", a.cost(), a.cooldown())).withColor(0xd3c1bf));
        if (a.kind() == Arts.Kind.FORM && NoctisClient.current != null) {
          double k = a.id().equals("ancient_form") || a.id().equals("primal_form") ? 1.5 : 1;
          String gain = FormStats.describe(pact(), line(), NoctisClient.current.stage(), k);
          for (var s : font.split(Component.literal(TC.s("While it lasts: %s", gain)), 220)) lines.add(Component.literal(toText(s)).withColor(0x9cdeb2));
        }
      }
    } else {
      int t = Web.TALENT_OF.get(n.id()), f = pact();
      lines.add(Component.literal(Noctis.title(f, t)).withColor(clanHue() & 0xffffff));
      lines.add(Component.literal(n.kind() == Web.Kind.ACTIVE ? TC.s("Active power") : TC.s("Pact talent")).withColor(0xac91a2));
      for (var s : font.split(Component.literal(Noctis.description(f, t)), 220)) lines.add(Component.literal(toText(s)).withColor(0xd3c1bf));
    }
    boolean got = taken(n.id());
    lines.add(Component.literal(
            got ? TC.s("Taken")
                : need != Integer.MAX_VALUE && level() < need ? TC.s("Needs Blood Level %s", need)
                : !open(n.id()) ? TC.s("Not connected")
                : points > 0 ? TC.s("Click to take") : TC.s("No points left"))
        .withColor(got ? 0x9cdeb2 : level() < need ? 0xe0354f : 0x8a7a8a));
    g.setComponentTooltipForNextFrame(font, lines, mx, my);
  }

  static String toText(net.minecraft.util.FormattedCharSequence seq) {
    var sb = new StringBuilder();
    seq.accept((i, style, cp) -> {
      sb.appendCodePoint(cp);
      return true;
    });
    return sb.toString();
  }

  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    if (hoverNav >= 0) {
      if (hoverNav != 1) UiKit.go(hoverNav, pact());
      return true;
    }
    if (event.button() == 0 && hover >= 0 && open(hover)) {
      var p = Minecraft.getInstance().player;
      if (p != null) p.connection.sendCommand("noctis web " + hover);
      return true;
    }
    dragging = event.button() == 0;
    return true;
  }

  public boolean mouseReleased(MouseButtonEvent event) {
    dragging = false;
    return true;
  }

  public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
    if (dragging) {
      hover = -1;
      panX += dx;
      panY += dy;
      clampPan();
    }
    return true;
  }

  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    hover = -1;
    double old = zoom;
    zoom = Math.clamp(zoom * (sy > 0 ? 1.15 : 1 / 1.15), .20, 2.2);
    panX = (panX - (x - width / 2.0)) * zoom / old + (x - width / 2.0);
    panY = (panY - (y - height / 2.0 - 10)) * zoom / old + (y - height / 2.0 - 10);
    clampPan();
    return true;
  }

  /** The map cannot be dragged away: its centre may leave the middle of the screen only by what zoom adds. */
  void clampPan() {
    double reach = Math.max(0, Web.radius() * zoom - Math.min(width, height) * .28);
    double len = Math.hypot(panX, panY);
    if (len > reach) {
      double k = len == 0 ? 0 : reach / len;
      panX *= k;
      panY *= k;
    }
  }

  void fitMap() {
    zoom = Math.max(.20, Math.min(1, Math.min((width - 30) / (800.0 + 2 * Web.CORE), (height - 60) / (800.0 + 2 * Web.CORE))));
    panX = 0;
    panY = -5;
    hover = -1;
  }

  public boolean keyPressed(KeyEvent e) {
    if (NoctisClient.WEB_FIT.matches(e)) {
      fitMap();
      return true;
    }
    if (NoctisClient.WEB_RECENTER.matches(e)) {
      panX = panY = 0;
      zoom = 1;
      clampPan();
      return true;
    }
    if (UiKit.navKey(e, 1, pact())) return true;
    return super.keyPressed(e);
  }
}
