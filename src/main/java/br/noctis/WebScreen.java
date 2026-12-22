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
    for (int r : Web.req(id)) if (!taken(r)) return false;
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

  private static final java.util.concurrent.ConcurrentHashMap<String, net.minecraft.resources.Identifier> TEX = new java.util.concurrent.ConcurrentHashMap<>();

  /** The identifier of a sheet of the web, made once: a frame draws hundreds of nodes and each one used to build and validate its own. */
  static net.minecraft.resources.Identifier tex(String path) {
    var id = TEX.get(path);
    if (id == null) TEX.put(path, id = net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", "textures/gui/web/" + path + ".png"));
    return id;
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
    return Web.gateFor(pact(), line(), id);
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
      g.blit(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, UiKit.tex(sigils()), -8, -8, sig * 16, 0, 16, 16, 400, 16);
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
  void line(GuiGraphicsExtractor g, int x0, int y0, int x1, int y1, int color, int thick) {
    if (x0 < 0 && x1 < 0 || y0 < 0 && y1 < 0 || x0 >= width && x1 >= width || y0 >= height && y1 >= height) return;
    float dx = x1 - x0, dy = y1 - y0, len = (float) Math.sqrt(dx * dx + dy * dy);
    if (len < .5f) return;
    g.pose().pushMatrix();
    g.pose().translate(x0 + .5f, y0 + .5f);
    g.pose().rotate((float) Math.atan2(dy, dx));
    g.fill(0, -(thick / 2), Math.round(len), thick - thick / 2, color);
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
    refresh();
    int drawn = 0;
    var thread = Skin.of(pact());
    for (var e : Web.EDGES) {
      var a = Web.NODES.get(e[0]);
      var b = Web.NODES.get(e[1]);
      boolean lit = taken(a.id()) && taken(b.id());
      boolean near = taken(a.id()) || taken(b.id());
      boolean seen = shown(a.id()) && shown(b.id());
      int litC = clanHue();
      // the kit's thread: a dark casing with a core of the material; a taken link wears the line's colour
      if (lit || near) line(g, sx(a), sy(a), sx(b), sy(b), thread.outline(), 3);
      line(g, sx(a), sy(a), sx(b), sy(b), lit ? litC : near ? thread.metalDark() : seen ? thread.cardTop() : thread.card(), 1);
      // the game layers every new element by comparing it with all the earlier ones of its stratum (a new stratum is drawn above the old ones,
      // which is the order they were drawn in anyway), so a thousand links in one stratum cost a million comparisons
      if (++drawn % 24 == 0) g.nextStratum();
    }
    g.nextStratum();
    var next = nextUp();
    for (var n : Web.NODES) {
      int x = sx(n), y = sy(n);
      int size = WebLayout.diameter(n, zoom);
      int r = size / 2;
      if (x + r < 0 || x - r >= width || y + r < 26 || y - r >= height - 16) continue;
      if (Math.hypot(mx - x, my - y) <= r + .5 && my >= 26 && my < height - 16) hover = n.id();
      if (!shown(n.id())) {
        diamond(g, x, y, Math.max(1, Math.min(3, r / 3)), hover == n.id() ? 0xff9a7aa0 : 0xff2d2236);
        if (++drawn % 12 == 0) g.nextStratum();
        continue;
      }
      paintNode(g, n, x, y, size);
      overlay(g, n, x, y, size, next);
      if (++drawn % 12 == 0) g.nextStratum();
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
    var skin = Skin.of(pact());
    g.fill(0, 0, width, 26, skin.body());
    g.fill(0, 26, width, 27, skin.outline());
    UiKit.rule(g, skin, 0, 25, width);
    hoverNav = UiKit.nav(g, font, pact(), 1, mx, my, 6, 5);
    // Level and points share the space right of the shortcut tabs; the level sits centred in the gap.
    String pts = points == 1 ? TC.s("%s point", points) : TC.s("%s points", points);
    int ptsX = width - 8 - font.width(pts), navEnd = 6 + UiKit.navWidth(font);
    // a long translation on a small window leaves no room beside the tabs: both drop to the row under the bar
    boolean under = ptsX - navEnd - 16 < font.width(TC.s("Lv %s", level));
    g.text(font, pts, ptsX, under ? 32 : 9, points > 0 ? Skin.GOOD : skin.muted(), under);
    if (under) {
      String lv = TC.s("Lv %s", level);
      g.text(font, lv, ptsX - 10 - font.width(lv), 32, skin.bright(), true);
    }
    int gap = ptsX - navEnd - 16, lc = (navEnd + ptsX) / 2;
    String short1 = TC.s("Blood Level %s", level);
    String full = short1 + (level < Web.MAX_LEVEL && w != null ? "   " + w.xp() + " / " + w.need() : "");
    String text = font.width(full) <= gap ? full : font.width(short1) <= gap ? short1 : TC.s("Lv %s", level);
    if (!under) g.centeredText(font, Component.literal(text), lc, 5, skin.bright());
    if (!under && w != null && level < Web.MAX_LEVEL) {
      int half = Math.max(20, Math.min(80, gap / 2));
      UiKit.bar(g, skin, lc - half, 16, 2 * half, 3, w.xp() / (double) Math.max(1, w.need()), Skin.BAD);
    }
    g.fill(0, height - 17, width, height, skin.body());
    g.fill(0, height - 18, width, height - 17, skin.outline());
    UiKit.rule(g, skin, 0, height - 17, width);
    String hint = TC.s("Drag  •  Scroll zoom  •  F fit  •  R centre  •  S filter  •  B build  •  N next up");
    g.centeredText(
        font,
        Component.literal(hint),
        width / 2,
        height - 11,
        skin.muted());
    if (line() >= 0) {
      drawMap(g);
      drawButtons(g, mx, my);
      if (summary) drawSummary(g, points);
      if (buttonAt(mx, my) >= 0 || overMap(mx, my)) hover = -1;
    }
    if (line() < 0) {
      // A pact with no bloodline: the web stays dark until an Oath gives the blood a school.
      int nw = Math.min(width - 16, 440);
      UiKit.window(g, skin, (width - nw) / 2, height / 2 - 30, nw, 62);
      g.centeredText(font, Component.literal(TC.s("Your blood has no school yet")), width / 2, height / 2 - 16, skin.accent());
      int ny = height / 2;
      for (var s : font.split(Component.literal(TC.s("Swear the Oath of a bloodline to open the Blood Web, your form, powers and arts.")), Math.min(width - 40, 420))) {
        g.centeredText(font, s, width / 2, ny, skin.text());
        ny += 10;
      }
      return;
    }
    if (hover >= 0) {
      var n = Web.NODES.get(hover);
      var lines = new ArrayList<Component>();
      if (!shown(hover)) {
        lines.add(Component.literal(TC.s("Beyond your reach")).withColor(0x8a7a8a));
        int need = gate(hover);
        if (need != Integer.MAX_VALUE) lines.add(Component.literal(TC.s("Opens at Blood Level %s", need)).withColor(0xd3c1bf));
        lines.add(Component.literal(TC.s("Take the nodes that lead here first")).withColor(0x8a7a8a));
        UiKit.tooltip(g, font, Skin.of(pact()), lines, mx, my);
        return;
      }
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
      if (n.spoke() >= 0 && (n.kind() == Web.Kind.MINOR || n.kind() == Web.Kind.NOTABLE || n.kind() == Web.Kind.BOON || n.kind() == Web.Kind.KEYSTONE)) {
        var tot = Web.totals(web == null ? new long[] {1} : web.bits());
        int sp = n.spoke(), have = tot.spoke()[sp];
        if (n.ring() == 0 && n.kind() == Web.Kind.MINOR) {
          lines.add(Component.literal(TC.s("Calling of %s", TC.s(Web.SPOKES[sp]))).withColor(0xe3ad66));
          for (int t = 1; t <= 3; t++) {
            boolean got = tot.tier()[sp] >= t;
            lines.add(Component.literal(TC.s("%s nodes: %s", Callings.FROM[t - 1], TC.s(Callings.name(sp, t)))).withColor(got ? 0x9cdeb2 : 0xac91a2));
            for (var part : font.split(Component.literal(TC.s(Callings.text(sp, t))), 220)) lines.add(Component.literal(toText(part)).withColor(got ? 0xd3c1bf : 0x8a7a8a));
          }
        } else if (tot.tier()[sp] < 3) {
          lines.add(Component.literal(TC.s("Calling of %s: %s of %s nodes", TC.s(Web.SPOKES[sp]), have, Callings.FROM[tot.tier()[sp]])).withColor(0xac91a2));
        }
      }
      var why = reason(n.id());
      lines.add(why != null ? why : Component.literal(TC.s("Click to take")).withColor(0xffd27a));
      UiKit.tooltip(g, font, Skin.of(pact()), lines, mx, my);
    }
  }


  /** Draws one revealed node: seal, frame and icon, lit or dim by what the player can do with it. */
  void paintNode(GuiGraphicsExtractor g, Web.Node n, int x, int y, int size) {
    int r = size / 2;
    int hue = n.spoke() < 0 ? 0xffe3ad66 : 0xff000000 | Web.SPOKE_HUE[n.spoke()];
    boolean got = taken(n.id()), can = open(n.id()) && level() >= gate(n.id());
    if (n.kind() == Web.Kind.TALENT || n.kind() == Web.Kind.ACTIVE || n.kind() == Web.Kind.ART) {
      if (size >= 10) {
        core(g, n, x, y, size, got, can);
        return;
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
      return;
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
      // the ring is drawn a little larger than the icon it holds, so the state of a node reads at a glance
      g.pose().pushMatrix();
      g.pose().scale(1.3f, 1.3f);
      blit(g, frames, -fs / 2, -fs / 2, state * fs, fv, fs, fs, 102, 80);
      g.pose().popMatrix();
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
        return;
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
      return;
    }
    diamond(g, x, y, r - 1, got ? 0xffffe5b4 : can ? 0xffc0907a : 0xff2a1d30);
    diamond(g, x, y, r - 2, got ? hue : can ? (hue & 0x00ffffff) | 0x90000000 : 0xff15101d);
    if (n.kind() == Web.Kind.KEYSTONE) diamond(g, x, y, r - 4, got ? 0xffffffff : 0xff3a2a40);
    if (hover == n.id()) diamond(g, x, y, r - 1, 0x50ffffff);
  }

  // ------------------------------------------------------------------ fog, next up, filter

  /** Links from the road the player has walked (taken nodes joined to the Origin) to every node. */
  int[] dist = new int[Web.NODES.size()];
  long[] seen = new long[0];
  int seenLevel = -1;
  List<Integer> nextCache = List.of();

  /** Recomputes the fog when the taken nodes or the level changed. */
  void refresh() {
    var w = web;
    long[] bits = w == null ? new long[] {1} : w.bits();
    if (seenLevel == level() && java.util.Arrays.equals(seen, bits)) return;
    seen = bits.clone();
    seenLevel = level();
    var d = dist;
    java.util.Arrays.fill(d, Integer.MAX_VALUE);
    var queue = new ArrayDeque<Integer>();
    var road = new boolean[d.length];
    road[0] = true;
    queue.add(0);
    while (!queue.isEmpty()) {
      int u = queue.poll();
      for (int v : Web.LINKS.get(u)) if (!road[v] && taken(v)) {
        road[v] = true;
        queue.add(v);
      }
    }
    for (int i = 0; i < d.length; i++) if (road[i]) {
      d[i] = 0;
      queue.add(i);
    }
    while (!queue.isEmpty()) {
      int u = queue.poll();
      for (int v : Web.LINKS.get(u)) if (d[v] == Integer.MAX_VALUE) {
        d[v] = d[u] + 1;
        queue.add(v);
      }
    }
    nextCache = null;
  }

  /**
   * Fog of war: a node is shown when it is taken, touches the road, or lies within three links of it and asks at most
   * twelve levels more than the player has. Everything else is a dim silhouette, so deep and restricted skills never
   * crowd the first screen, and an empty seal of another build is never shown.
   */
  boolean shown(int id) {
    if (taken(id)) return true;
    var n = Web.NODES.get(id);
    if (n.kind() == Web.Kind.ART && Web.artOf(id, pact(), line()) < 0) return false;
    int d = dist[id];
    return d <= 1 || d <= 3 && gate(id) <= level() + FOG_LEVELS;
  }

  static final int FOG_LEVELS = 12;

  static final int OK = 0, TAKEN = 1, EMPTY = 2, LEVEL = 3, FIRST = 4, LINK = 5, POINTS = 6;

  /** Why a node cannot be taken, as a code (no allocation: the map and the next-up list ask this for every node). */
  int block(int id) {
    if (taken(id)) return TAKEN;
    int need = gate(id);
    if (need == Integer.MAX_VALUE) return EMPTY;
    if (level() < need) return LEVEL;
    for (int r : Web.req(id)) if (!taken(r)) return FIRST;
    if (!open(id)) return LINK;
    var w = web;
    return w == null || w.points() <= 0 ? POINTS : OK;
  }

  /** What blocks a node, or null when it can be taken now. Builds text: used for the tooltip of one node. */
  Component reason(int id) {
    int code = block(id);
    return switch (code) {
      case OK -> null;
      case TAKEN -> Component.literal(TC.s("Taken")).withColor(0x9cdeb2);
      case EMPTY -> Component.literal(TC.s("Nothing is bound to this seal for your blood")).withColor(0x8a7a8a);
      case LEVEL -> Component.literal(TC.s("Needs Blood Level %s", gate(id))).withColor(0xe0354f);
      case FIRST -> {
        for (int r : Web.req(id)) if (!taken(r)) yield Component.literal(TC.s("Take %s first", title(r))).withColor(0xe0354f);
        yield null;
      }
      case LINK -> Component.literal(TC.s("Not connected: take a node beside it first")).withColor(0x8a7a8a);
      default -> Component.literal(TC.s("No points left")).withColor(0x8a7a8a);
    };
  }

  /** Name of a node for messages. */
  String title(int id) {
    var n = Web.NODES.get(id);
    if (n.kind() == Web.Kind.TALENT || n.kind() == Web.Kind.ACTIVE) return Noctis.title(pact(), Web.TALENT_OF.get(id));
    if (n.kind() == Web.Kind.ART) {
      int art = Web.artOf(id, pact(), line());
      return art < 0 ? TC.s("Bloodline art") : Arts.ALL.get(art).label();
    }
    return n.name() != null ? TC.s(n.name()) : TC.s("Minor Node");
  }

  /** Takeable now: open, level reached, prerequisites met, something on the seal, a point to spend. */
  boolean takeable(int id) {
    return block(id) == OK;
  }

  /** A node the player could take if there were points. Next up shows these. */
  boolean reachable(int id) {
    int code = block(id);
    return code == OK || code == POINTS;
  }

  /** The nodes worth taking next, best first: seals, talents and powers, then notables, keystones and boons, then stat nodes of the filter. */
  List<Integer> nextUp() {
    if (nextCache != null) return nextCache;
    var out = new ArrayList<Integer>();
    for (var n : Web.NODES) if (n.id() > 0 && !taken(n.id()) && reachable(n.id())) out.add(n.id());
    out.sort(Comparator.comparingInt((Integer id) -> -priority(id)).thenComparingInt(id -> dist[id]).thenComparingInt(id -> id));
    nextCache = out.size() > 5 ? new ArrayList<>(out.subList(0, 5)) : out;
    return nextCache;
  }

  int priority(int id) {
    var n = Web.NODES.get(id);
    int base = switch (n.kind()) {
      case ART, ACTIVE, TALENT -> 30;
      case KEYSTONE -> 28;
      case NOTABLE, BOON -> 20;
      default -> 5;
    };
    return base + (matches(n) ? 40 : 0) - Web.NODES.get(id).kind().ordinal() / 4;
  }

  /** Stat filter: -1 shows everything, otherwise the ordinal of the Web.Stat the player is looking for. */
  int filter = -1;
  boolean summary;

  boolean matches(Web.Node n) {
    if (filter < 0) return false;
    for (var st : n.stats()) if (st.ordinal() == filter) return true;
    return false;
  }

  void cycleFilter(int step) {
    int count = Web.Stat.values().length;
    filter = Math.floorMod(filter + 1 + step, count + 1) - 1;
    nextCache = null;
  }

  String filterLabel() {
    return filter < 0 ? TC.s("Filter: all") : TC.s("Filter: %s", TC.s(Web.Stat.values()[filter].label));
  }

  /** Marks that sit over a painted node: the next-up pulse, the level a locked node asks, the stat filter. */
  void overlay(GuiGraphicsExtractor g, Web.Node n, int x, int y, int size, List<Integer> next) {
    int r = size / 2 + 2;
    int id = n.id();
    if (filter >= 0) {
      if (matches(n)) ring(g, x, y, r + 1, 0xffffe5b4);
      else if (!taken(id)) g.fill(x - size / 2, y - size / 2, x + size / 2 + 1, y + size / 2 + 1, 0x90100a18);
    }
    if (next.contains(id)) {
      float pulse = .55f + .45f * (float) Math.sin(System.currentTimeMillis() / 260.0);
      ring(g, x, y, r, ((int) (pulse * 255) << 24) | 0xffd27a);
    } else if (!taken(id) && open(id) && zoom >= .7 && level() < gate(id) && gate(id) != Integer.MAX_VALUE && Web.req(id).length == 0) {
      g.centeredText(font, Component.literal(TC.s("Lv %s", gate(id))), x, y + size / 2 + 2, 0xffb0485a);
    }
  }

  void ring(GuiGraphicsExtractor g, int x, int y, int r, int color) {
    g.fill(x - r, y - r, x + r + 1, y - r + 1, color);
    g.fill(x - r, y + r, x + r + 1, y + r + 1, color);
    g.fill(x - r, y - r, x - r + 1, y + r + 1, color);
    g.fill(x + r, y - r, x + r + 1, y + r + 1, color);
  }

  // ------------------------------------------------------------------ build summary and minimap

  /** The totals of every taken node: what the character is made of. */
  void drawSummary(GuiGraphicsExtractor g, int points) {
    var tot = Web.totals(web == null ? new long[] {1} : web.bits());
    int taken = 0, keys = 0, arts = 0, boons = 0;
    for (var n : Web.NODES) {
      if (n.id() == 0 || !taken(n.id())) continue;
      taken++;
      if (n.kind() == Web.Kind.KEYSTONE) keys++;
      if (n.kind() == Web.Kind.ART) arts++;
      if (n.kind() == Web.Kind.BOON) boons++;
    }
    var head = new ArrayList<String>();
    head.add(TC.s("Your build"));
    var mp = MightClient.pulse;
    if (mp != null && pact() != 0) {
      head.add(TC.s("Power Level %s  •  %s", String.format(java.util.Locale.ROOT, "%,d", mp.power()), TC.s(Might.TIER_NAME[Math.clamp(mp.tier(), 0, Might.TIER_NAME.length - 1)])));
      head.add(TC.s("%s damage a hit  •  %s swings a second  •  %s health", number(mp.hit() / 10.0), number(mp.swings() / 100.0), mp.hp()));
      head.add(TC.s("Speed %s%%  •  damage taken -%s%%  •  critical %s%%", mp.speed(), mp.reduction(), mp.crit()));
      head.add(TC.s("Lifesteal %s%%  •  regeneration %s a second", mp.steal(), number(mp.regen() / 10.0)));
    }
    head.add(TC.s("%s nodes  •  %s arts  •  %s keystones  •  %s boons", taken, arts, keys, boons));
    var callings = Callings.lines(tot.tier());
    if (callings.isEmpty()) head.add(TC.s("No calling yet: take %s nodes of one spoke", Callings.FROM[0]));
    else head.addAll(callings);
    int lead = -1;
    for (int s = 0; s < 6; s++) if (tot.tier()[s] < 3 && (lead < 0 || tot.spoke()[s] > tot.spoke()[lead])) lead = s;
    if (lead >= 0)
      head.add(TC.s("%s: %s of %s nodes to %s", TC.s(Web.SPOKES[lead]), tot.spoke()[lead], Callings.FROM[tot.tier()[lead]], TC.s(Callings.name(lead, tot.tier()[lead] + 1))));
    var stats = new ArrayList<String>();
    for (var st : Web.Stat.values()) {
      double v = tot.stat()[st.ordinal()];
      if (v > 0) stats.add(TC.s(st.label) + " +" + number(v) + st.unit);
    }
    int colW = 0, headW = 0;
    for (var l : stats) colW = Math.max(colW, font.width(l));
    for (var l : head) headW = Math.max(headW, font.width(l));
    int cols = stats.size() > 6 ? 2 : 1;
    int w = Math.min(width - 16, Math.max(headW, cols * colW + (cols - 1) * 12) + 20), inner = w - 20;
    if (cols == 2 && 2 * colW + 12 > inner) cols = 1;
    int rows = (stats.size() + cols - 1) / cols, x = width - w - 8, y = 46;
    var skin = Skin.of(pact());
    var lines = new ArrayList<net.minecraft.util.FormattedCharSequence>();
    for (var l : head) lines.addAll(UiKit.split(font, l, inner));
    int total = (lines.size() + rows + 1) * 10 + 2;
    String spend = points > 0 ? TC.s("%s points to spend", points) : TC.s("No points to spend");
    // A long build on a small window scrolls inside its window; the words are never shrunk or cut.
    int h = Math.min(total + 16, height - y - 22), view = h - 16;
    summaryMax = Math.max(0, total - view);
    summaryScroll = Math.clamp(summaryScroll, 0, summaryMax);
    summaryBox = new int[] {x, y, w, h};
    UiKit.window(g, skin, x, y, w, h);
    g.enableScissor(x + 6, y + 8, x + w - 6, y + h - 8);
    int yy = y + 9 - summaryScroll;
    for (int i = 0; i < lines.size(); i++) {
      g.text(font, lines.get(i), x + 10, yy, i == 0 ? skin.accent() : skin.text(), false);
      yy += 10;
    }
    for (int i = 0; i < stats.size(); i++) g.text(font, stats.get(i), x + 10 + (i / rows) * (colW + 12), yy + (i % rows) * 10, skin.text(), false);
    g.text(font, spend, x + 10, yy + rows * 10 + 2, points > 0 ? Skin.GOOD : skin.muted(), false);
    g.disableScissor();
    UiKit.scrollbar(g, skin, x + w - 7, y + 8, view, summaryScroll, summaryMax, view);
  }

  private int summaryScroll, summaryMax;
  private int[] summaryBox;

  static String number(double v) {
    return v == Math.rint(v) ? String.valueOf((int) v) : String.format(java.util.Locale.ROOT, "%.2f", v).replaceAll("0+$", "").replaceAll("\\.$", "");
  }

  static final int MAP = 72;

  int mapX() {
    return 8;
  }

  int mapY() {
    return height - 16 - 6 - MAP;
  }

  /** The whole web at one pixel a node, the part on screen as a frame; click or drag to jump. */
  void drawMap(GuiGraphicsExtractor g) {
    int x0 = mapX(), y0 = mapY();
    var skin = Skin.of(pact());
    UiKit.well(g, skin, x0 - 2, y0 - 2, MAP + 4, MAP + 4);
    double k = (MAP - 4) / (2 * (Web.radius() - 70));
    int cx = x0 + MAP / 2, cy = y0 + MAP / 2;
    int dots = 0;
    for (var n : Web.NODES) {
      if (!shown(n.id())) continue;
      if (++dots % 24 == 0) g.nextStratum();
      int col = taken(n.id()) ? 0xffffcb78 : takeable(n.id()) ? 0xff9cdeb2 : 0xff4a3a52;
      int px = cx + (int) Math.round(n.x() * k), py = cy + (int) Math.round(n.y() * k);
      g.fill(px, py, px + (taken(n.id()) || n.kind() == Web.Kind.KEYSTONE ? 2 : 1), py + (taken(n.id()) || n.kind() == Web.Kind.KEYSTONE ? 2 : 1), col);
    }
    double wx0 = (-width / 2.0 - panX) / zoom, wx1 = (width / 2.0 - panX) / zoom;
    double wy0 = (-height / 2.0 - 10 - panY) / zoom, wy1 = (height / 2.0 - 10 - panY) / zoom;
    int ax = Math.max(x0, cx + (int) Math.round(wx0 * k)), bx = Math.min(x0 + MAP - 1, cx + (int) Math.round(wx1 * k));
    int ay = Math.max(y0, cy + (int) Math.round(wy0 * k)), by = Math.min(y0 + MAP - 1, cy + (int) Math.round(wy1 * k));
    if (bx > ax && by > ay) {
      g.fill(ax, ay, bx, ay + 1, skin.text());
      g.fill(ax, by, bx, by + 1, skin.text());
      g.fill(ax, ay, ax + 1, by, skin.text());
      g.fill(bx, ay, bx + 1, by + 1, skin.text());
    }
  }

  boolean overMap(double mx, double my) {
    return mx >= mapX() && mx < mapX() + MAP && my >= mapY() && my < mapY() + MAP;
  }

  void jumpTo(double mx, double my) {
    double k = (MAP - 4) / (2 * (Web.radius() - 70));
    double wx = (mx - mapX() - MAP / 2.0) / k, wy = (my - mapY() - MAP / 2.0) / k;
    panX = -wx * zoom;
    panY = -wy * zoom;
    clampPan();
  }

  /** Centres the screen on a node at a readable zoom. */
  void focus(int id) {
    var n = Web.NODES.get(id);
    zoom = Math.max(zoom, 1);
    panX = -n.x() * zoom;
    panY = -n.y() * zoom;
    clampPan();
  }

  int focusAt = -1;

  // buttons under the top bar: filter, build, next up
  int[] buttonX = new int[3], buttonW = new int[3];

  String[] buttonText() {
    return new String[] {filterLabel(), summary ? TC.s("Hide build") : TC.s("Build"), TC.s("Next up")};
  }

  int buttonAt(double mx, double my) {
    if (my < 30 || my >= 44) return -1;
    for (int i = 0; i < 3; i++) if (mx >= buttonX[i] && mx < buttonX[i] + buttonW[i]) return i;
    return -1;
  }

  void drawButtons(GuiGraphicsExtractor g, int mx, int my) {
    var text = buttonText();
    var skin = Skin.of(pact());
    int x = 8;
    int over = buttonAt(mx, my);
    for (int i = 0; i < 3; i++) {
      buttonX[i] = x;
      buttonW[i] = font.width(text[i]) + 14;
      boolean on = i == 0 && filter >= 0 || i == 1 && summary;
      UiKit.part(g, skin, on ? over == i ? UiKit.Part.BUTTON_PRIMARY_HOVER : UiKit.Part.BUTTON_PRIMARY : over == i ? UiKit.Part.BUTTON_HOVER : UiKit.Part.BUTTON, x, 30, buttonW[i], 14);
      g.text(font, text[i], x + 7, 33, on || over == i ? skin.bright() : skin.text(), false);
      x += buttonW[i] + 4;
    }
  }

  void press(int button) {
    switch (button) {
      case 0 -> cycleFilter(1);
      case 1 -> summary = !summary;
      default -> {
        var list = nextUp();
        if (list.isEmpty()) return;
        focusAt = (focusAt + 1) % list.size();
        focus(list.get(focusAt));
      }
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
    var why = reason(n.id());
    lines.add(why != null ? why : Component.literal(TC.s("Click to take")).withColor(0xffd27a));
    UiKit.tooltip(g, font, Skin.of(pact()), lines, mx, my);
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
    if (event.button() == 0 && line() >= 0) {
      int b = buttonAt(event.x(), event.y());
      if (b >= 0) {
        press(b);
        return true;
      }
      if (overMap(event.x(), event.y())) {
        jumpTo(event.x(), event.y());
        mapDrag = true;
        return true;
      }
    }
    if (event.button() == 0 && hover >= 0 && takeable(hover)) {
      var p = Minecraft.getInstance().player;
      if (p != null) p.connection.sendCommand("noctis web " + hover);
      return true;
    }
    dragging = event.button() == 0;
    return true;
  }

  boolean mapDrag;

  public boolean mouseReleased(MouseButtonEvent event) {
    dragging = false;
    mapDrag = false;
    return true;
  }

  public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
    if (mapDrag) {
      jumpTo(event.x(), event.y());
      return true;
    }
    if (dragging) {
      hover = -1;
      panX += dx;
      panY += dy;
      clampPan();
    }
    return true;
  }

  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    var b = summaryBox;
    if (summary && b != null && x >= b[0] && x < b[0] + b[2] && y >= b[1] && y < b[1] + b[3]) {
      summaryScroll = Math.clamp(summaryScroll - (int) (sy * 20), 0, summaryMax);
      return true;
    }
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
    double span = 2 * (Web.radius() - 70) + 50;
    zoom = Math.max(.20, Math.min(1, Math.min((width - 30) / span, (height - 60) / span)));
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
    if (e.key() == org.lwjgl.glfw.GLFW.GLFW_KEY_S) {
      cycleFilter(1);
      return true;
    }
    if (e.key() == org.lwjgl.glfw.GLFW.GLFW_KEY_B) {
      summary = !summary;
      return true;
    }
    if (e.key() == org.lwjgl.glfw.GLFW.GLFW_KEY_N) {
      press(2);
      return true;
    }
    if (UiKit.navKey(e, 1, pact())) return true;
    return super.keyPressed(e);
  }
}
