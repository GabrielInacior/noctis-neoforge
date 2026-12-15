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
    super(Component.literal("Blood Web"));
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
    return net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", "textures/gui/web/" + path + ".png");
  }

  static boolean has(String path) {
    return HAS.computeIfAbsent(path, p -> Minecraft.getInstance().getResourceManager().getResource(tex(p)).isPresent());
  }

  int pact() {
    var c = NoctisClient.current;
    return c == null || c.path() == 0 ? 1 : c.path();
  }

  void blit(GuiGraphicsExtractor g, String sheet, int x, int y, int u, int v, int w, int h, int tw, int th) {
    g.blit(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, tex(sheet), x, y, u, v, w, h, tw, th);
  }

  public void extractBackground(GuiGraphicsExtractor g, int x, int y, float a) {
    g.fill(0, 0, width, height, 0xf0080510);
    String bg = "bg_" + pact();
    if (has(bg)) {
      // The ritual ground drifts at half the pan speed behind the web.
      int bx = (int) (width / 2.0 + panX * .5 - 256 * Math.max(.8, zoom)), by = (int) (height / 2.0 + 10 + panY * .5 - 256 * Math.max(.8, zoom));
      int size = (int) (512 * Math.max(.8, zoom));
      g.blit(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, tex(bg), bx, by, 0, 0, size, size, size, size);
      return;
    }
    // Faint spokes of colour behind the web.
    for (int s = 0; s < 6; s++) {
      double angle = Math.toRadians(-90 + s * 60);
      int hue = Web.SPOKE_HUE[s] & 0xffffff;
      for (int r = 20; r < 420; r += 6) {
        int px = (int) (width / 2.0 + panX + Math.cos(angle) * r * zoom), py = (int) (height / 2.0 + 10 + panY + Math.sin(angle) * r * zoom);
        g.fill(px - 2, py - 2, px + 3, py + 3, 0x14000000 | hue);
      }
    }
  }

  void line(GuiGraphicsExtractor g, int x0, int y0, int x1, int y1, int color) {
    int steps = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
    for (int i = 0; i <= steps; i += 1) {
      int u = x0 + (x1 - x0) * i / Math.max(1, steps), v = y0 + (y1 - y0) * i / Math.max(1, steps);
      g.fill(u, v, u + 1, v + 1, color);
    }
  }

  void diamond(GuiGraphicsExtractor g, int x, int y, int r, int color) {
    for (int j = -r; j <= r; j++) {
      int w = r - Math.abs(j);
      g.fill(x - w, y + j, x + w + 1, y + j + 1, color);
    }
  }

  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    hover = -1;
    for (var e : Web.EDGES) {
      var a = Web.NODES.get(e[0]);
      var b = Web.NODES.get(e[1]);
      boolean lit = taken(a.id()) && taken(b.id());
      boolean near = taken(a.id()) || taken(b.id());
      int litC = pact() == 1 ? 0xffd0142c : pact() == 2 ? 0xff9ad0ff : 0xffe3ad66;
      line(g, sx(a), sy(a), sx(b), sy(b), lit ? litC : near ? 0xff7a4a56 : 0xff35263a);
      if (lit) line(g, sx(a), sy(a) + 1, sx(b), sy(b) + 1, litC & 0x80ffffff);
    }
    for (var n : Web.NODES) {
      int x = sx(n), y = sy(n);
      int r = (int) Math.round((n.kind() == Web.Kind.KEYSTONE ? 9 : n.kind() == Web.Kind.NOTABLE ? 6 : n.kind() == Web.Kind.ORIGIN ? 7 : 4) * Math.max(.7, zoom));
      if (Math.hypot(mx - x, my - y) <= r + 2) hover = n.id();
      int hue = n.spoke() < 0 ? 0xffe3ad66 : 0xff000000 | Web.SPOKE_HUE[n.spoke()];
      boolean got = taken(n.id()), can = open(n.id());
      String frames = "frames_" + pact();
      if (has(frames) && has("icons")) {
        // Frames: minor 20, notable 26, keystone 34 px; columns locked, open, taken.
        int fs = n.kind() == Web.Kind.KEYSTONE || n.kind() == Web.Kind.ORIGIN ? 34 : n.kind() == Web.Kind.NOTABLE ? 26 : 20;
        int fv = fs == 20 ? 0 : fs == 26 ? 20 : 46;
        int state = got ? 2 : can ? 1 : 0;
        g.pose().pushMatrix();
        g.pose().translate(x, y);
        float sc = (float) Math.max(.6, Math.min(1.4, zoom));
        g.pose().scale(sc, sc);
        blit(g, frames, -fs / 2, -fs / 2, state * fs, fv, fs, fs, 102, 80);
        int iu, iv;
        if (n.kind() == Web.Kind.BOON) {
          blit(g, frames, -fs / 2, -fs / 2, state * fs, fv, fs, fs, 102, 80);
          var holder = Web.effect(Web.boonEffect(Web.BOONS.get(n.id()), pact()));
          if (holder != null) g.blitSprite(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, net.minecraft.client.gui.Gui.getMobEffectSprite(holder), -9, -9, 18, 18);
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
        if (!got && !can) g.fill(-8, -8, 8, 8, 0x00000000);
        blit(g, "icons", -8, -8, iu, iv, 16, 16, 256, 48);
        if (!got && !can) g.fill(-8, -8, 8, 8, 0x90100a18);
        if (hover == n.id()) g.fill(-fs / 2, -fs / 2, fs / 2, fs / 2, 0x30ffffff);
        g.pose().popMatrix();
        continue;
      }
      diamond(g, x, y, r + 2, got ? 0xffffe5b4 : can ? 0xffc0907a : 0xff2a1d30);
      diamond(g, x, y, r, got ? hue : can ? (hue & 0x00ffffff) | 0x90000000 : 0xff15101d);
      if (n.kind() == Web.Kind.KEYSTONE) diamond(g, x, y, r - 4, got ? 0xffffffff : 0xff3a2a40);
      if (hover == n.id()) diamond(g, x, y, r + 3, 0x50ffffff);
    }
    var w = web;
    int level = w == null ? 1 : w.level(), points = w == null ? 0 : w.points();
    g.fill(0, 0, width, 26, 0xd0100a18);
    g.text(font, pact() == 1 ? "BLOOD WEB • The Red Rite" : pact() == 2 ? "BLOOD WEB • Circle of the Moon" : "BLOOD WEB • The Hunter's Codex", 8, 9, 0xffe3ad66);
    g.centeredText(font, Component.literal("Blood Level " + level + (level < Web.MAX_LEVEL && w != null ? "   " + w.xp() + " / " + w.need() : "")), width / 2, 5, 0xffffe5b4);
    if (w != null && level < Web.MAX_LEVEL) {
      g.fill(width / 2 - 80, 16, width / 2 + 80, 19, 0xff3a2430);
      g.fill(width / 2 - 80, 16, width / 2 - 80 + 160 * w.xp() / Math.max(1, w.need()), 19, 0xffe0354f);
    }
    g.text(font, points + " points", width - 70, 9, points > 0 ? 0xff9cdeb2 : 0xffac91a2);
    g.centeredText(font, Component.literal("Drag to pan  •  Scroll to zoom  •  Click a lit node"), width / 2, height - 12, 0xff8a7a8a);
    for (int s = 0; s < 6; s++) {
      var a = Web.NODES.get(Web.KEY[s]);
      double angle = Math.toRadians(-90 + s * 60);
      int lx = (int) (width / 2.0 + panX + Math.cos(angle) * 420 * zoom), ly = (int) (height / 2.0 + 10 + panY + Math.sin(angle) * 420 * zoom);
      g.centeredText(font, Component.literal(Web.SPOKES[s]), lx, ly, 0xff000000 | Web.SPOKE_HUE[s]);
    }
    if (hover >= 0) {
      var n = Web.NODES.get(hover);
      var lines = new ArrayList<Component>();
      String title = n.name() != null ? n.name() : "Minor Node";
      lines.add(Component.literal(title).withColor(n.spoke() < 0 ? 0xe3ad66 : Web.SPOKE_HUE[n.spoke()]));
      for (int i = 0; i < n.stats().length; i++) {
        var st = n.stats()[i];
        double v = n.values()[i];
        String num = v == Math.rint(v) ? String.valueOf((int) v) : String.valueOf(v);
        lines.add(Component.literal("+" + num + st.unit + " " + st.label).withColor(0xd3c1bf));
      }
      if (n.kind() == Web.Kind.BOON) {
        var holder = Web.effect(Web.boonEffect(Web.BOONS.get(n.id()), pact()));
        if (holder != null) lines.add(Component.literal("Permanent ").withColor(0xffd84a).append(Component.translatable(holder.value().getDescriptionId()).withColor(0x9cdeb2)));
      } else if (n.info() != null) lines.add(Component.literal(n.info()).withColor(0xffd84a));
      lines.add(Component.literal(taken(n.id()) ? "Taken" : open(n.id()) ? points > 0 ? "Click to take" : "No points left" : "Not connected").withColor(taken(n.id()) ? 0x9cdeb2 : 0x8a7a8a));
      g.setComponentTooltipForNextFrame(font, lines, mx, my);
    }
  }

  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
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
      panX += dx;
      panY += dy;
    }
    return true;
  }

  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    double old = zoom;
    zoom = Math.clamp(zoom * (sy > 0 ? 1.15 : 1 / 1.15), .35, 2.2);
    panX = (panX - (x - width / 2.0)) * zoom / old + (x - width / 2.0);
    panY = (panY - (y - height / 2.0 - 10)) * zoom / old + (y - height / 2.0 - 10);
    return true;
  }

  public boolean keyPressed(KeyEvent e) {
    if (NoctisClient.WEB.matches(e)) {
      onClose();
      return true;
    }
    return super.keyPressed(e);
  }
}
