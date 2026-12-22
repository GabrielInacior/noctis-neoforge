package br.noctis;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;

/**
 * The player's waypoints (and the place of the followed quest) in the world (docs/ATLAS.md section 7): a small icon floating over the spot, a thin
 * beam to the sky, and when you look near it the name and the distance. Drawn on the HUD from the player's view (a projection of a handful of points),
 * not as world geometry, so it costs a few fills and blits, never a draw call in the world pass. Five times a second the nearest few are picked and their
 * texts formatted and each one's line of sight to the camera is tested against the terrain with one block ray (so a marker behind a hill is not drawn); per frame
 * there is only arithmetic on arrays. The projection uses the game camera (position, angles, field of view), so the third person views work too. At most {@link AtlasConfig#worldMarksMax()} (default 6, hard cap {@link #MAX}).
 */
final class WorldMarks {
  private WorldMarks() {}

  static final int MAX = 12;
  private static int n;
  private static final double[] x = new double[MAX], y = new double[MAX], z = new double[MAX];
  private static final int[] icon = new int[MAX], color = new int[MAX], dist = new int[MAX];
  private static final String[] name = new String[MAX], far = new String[MAX];
  private static final boolean[] quest = new boolean[MAX], hidden = new boolean[MAX];
  /** Blocks of the line of sight tested against the terrain: farther markers are drawn without the test (the world is not loaded out there) and fade out. */
  static final int SIGHT = 200;
  /** Distance in blocks where a marker starts to fade and where it is faintest. */
  static final int FADE_FROM = 250, FADE_TO = 1500;
  private static long refreshed = Long.MIN_VALUE;
  private static int seen = -1;
  private static final int[] taken = new int[MAX];

  private static int fadeFrom = FADE_FROM, fadeTo = FADE_TO;

  static boolean profile;
  static long profFrames, profNanos;

  static void draw(GuiGraphicsExtractor g, DeltaTracker delta) {
    var mc = Minecraft.getInstance();
    // the setting is the first test: with the beacons off (the default) a frame costs this one read
    if (!AtlasConfig.worldMarks()) return;
    if (!AtlasOptions.beaconsActive(true, mc.player != null && mc.level != null, mc.screen != null, mc.options.hideGui, mc.getCameraEntity() == mc.player)) return;
    long t0 = profile ? System.nanoTime() : 0;
    long now = mc.level.getGameTime();
    if (now - refreshed >= 4 || now < refreshed || AtlasClient.rev() != seen) refresh(mc, now);
    if (n > 0) frame(g, mc, delta.getGameTimeDeltaPartialTick(false));
    if (profile) {
      profNanos += System.nanoTime() - t0;
      profFrames++;
    }
  }

  private static void refresh(Minecraft mc, long now) {
    refreshed = now;
    seen = AtlasClient.rev();
    n = 0;
    fadeTo = AtlasOptions.clampFade(AtlasConfig.worldMarksFade());
    fadeFrom = AtlasOptions.fadeFrom(fadeTo);
    int cap = Math.min(AtlasConfig.worldMarksMax(), MAX);
    if (cap <= 0) return;
    int d = Atlas.dim(mc.level);
    double px = mc.player.getX(), pz = mc.player.getZ();
    long bits = AtlasConfig.filters() | 1L << AtlasFilter.MARKERS;
    var st = AtlasClient.state;
    // the followed quest first: the first one in the list, if it has a place in this world
    if (!st.follows().isEmpty()) {
      for (var p : st.points()) {
        if (p.type() != Waypoints.Type.QUEST || p.dim() != d || !p.id().equals(st.follows().getFirst())) continue;
        double yy = p.y() >= 0 ? p.y() : mc.player.getY();
        add(p.x() + .5, yy, p.z() + .5, p.icon(), p.color() != 0 ? p.color() : CompassHud.defaultColor(p.type()), p.label().getString(), px, pz, true);
        break;
      }
    }
    int base = n;
    for (int round = base; round < cap; round++) {
      Marks.Mark best = null;
      double bestD = Double.MAX_VALUE;
      for (var mk : AtlasClient.marks) {
        if (mk.dim() != d || !(AtlasFilter.mark(bits, mk) || mk.auto() && mk.shown() && AtlasFilter.personal(bits))) continue;
        boolean dup = false;
        for (int k = base; k < n; k++) if (taken[k] == mk.id()) dup = true;
        if (dup) continue;
        double dx = mk.x() + .5 - px, dz = mk.z() + .5 - pz, dd = dx * dx + dz * dz;
        if (dd < bestD) {
          bestD = dd;
          best = mk;
        }
      }
      if (best == null) break;
      taken[n] = best.id();
      double yy = best.y() > -2048 ? best.y() : mc.player.getY();
      add(best.x() + .5, yy, best.z() + .5, best.cell(), best.argb(), MapScreen.label(best), px, pz, false);
    }
    sight(mc);
  }

  /** Whether terrain lies between the camera and each marker: one block ray each, five times a second (the markers are at most {@link #MAX}). */
  private static void sight(Minecraft mc) {
    var cam = mc.gameRenderer.getMainCamera().position();
    for (int i = 0; i < n; i++) {
      hidden[i] = false;
      if (dist[i] > SIGHT) continue;
      var to = new net.minecraft.world.phys.Vec3(x[i], y[i] + 3, z[i]);
      var hit = mc.level.clip(new net.minecraft.world.level.ClipContext(cam, to, net.minecraft.world.level.ClipContext.Block.COLLIDER, net.minecraft.world.level.ClipContext.Fluid.NONE, mc.player));
      hidden[i] = hit.getType() == net.minecraft.world.phys.HitResult.Type.BLOCK && hit.getLocation().distanceToSqr(to) > 2.5 * 2.5;
    }
  }

  /** The opacity of a marker by distance: whole up to {@link #FADE_FROM} blocks, faint (about a quarter) from {@link #FADE_TO}. Pure. */
  static int fade(int dist) {
    return fade(dist, FADE_FROM, FADE_TO);
  }

  /** The same with the faintest distance of the setting ({@link AtlasConfig#worldMarksFade()}; the fade starts at {@link AtlasOptions#fadeFrom}). */
  static int fade(int dist, int from, int to) {
    if (dist <= from) return 255;
    if (dist >= to) return 64;
    return 255 - (dist - from) * (255 - 64) / (to - from);
  }

  private static void add(double wx, double wy, double wz, int ic, int col, String label, double px, double pz, boolean q) {
    int i = n++;
    x[i] = wx;
    y[i] = wy;
    z[i] = wz;
    icon[i] = ic;
    color[i] = col;
    name[i] = label;
    quest[i] = q;
    dist[i] = (int) Math.hypot(wx - px, wz - pz);
    far[i] = MapUi.distance(dist[i]);
  }

  /** Projects a world point from the player's eye with the view angles; false behind the view. */
  private static boolean project(double dx, double dy, double dz, float yawDeg, float pitchDeg, float fovY, int w, int h, float[] out) {
    double yaw = Math.toRadians(yawDeg), pitch = Math.toRadians(pitchDeg);
    double cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    double fx = -sy * cp, fy = -sp, fz = cy * cp;
    double lx = cy, lz = sy;
    double ux = fy * lz, uy = fz * lx - fx * lz, uz = -fy * lx;
    double f = dx * fx + dy * fy + dz * fz;
    if (f < 0.3) return false;
    double l = dx * lx + dz * lz, u = dx * ux + dy * uy + dz * uz;
    double t = Math.tan(Math.toRadians(fovY) / 2);
    double nx = -l / f / (t * w / h), ny = u / f / t;
    out[0] = (float) ((nx + 1) / 2 * w);
    out[1] = (float) ((1 - ny) / 2 * h);
    return true;
  }

  private static final float[] a = new float[2], b = new float[2];

  private static void frame(GuiGraphicsExtractor g, Minecraft mc, float partial) {
    int w = g.guiWidth(), h = g.guiHeight();
    var cam = mc.gameRenderer.getMainCamera();
    var pos = cam.position();
    float yaw = cam.yRot(), pitch = cam.xRot(), fov = cam.getFov();
    double ex = pos.x, ey = pos.y, ez = pos.z;
    var font = mc.font;
    // the compass strip (when it is at the top) and the boss bars keep their room: a marker never draws over them
    int minY = AtlasConfig.compass() && AtlasConfig.place() == AtlasConfig.Place.TOP ? CompassHud.top(mc, h) + CompassMath.HEIGHT + 8 : 8;
    int shown = 0, label = -1, labelD = Integer.MAX_VALUE;
    int[] px = ix, py = iy;
    for (int i = 0; i < n && shown < MAX; i++) {
      px[i] = Integer.MIN_VALUE;
      if (dist[i] < 4 || dist[i] > 6000 || hidden[i]) continue;
      double dx = x[i] - ex, dz = z[i] - ez;
      // the icon floats three blocks over the ground of the spot
      if (!project(dx, y[i] + 3 - ey, dz, yaw, pitch, fov, w, h, a)) continue;
      int sx = Math.round(a[0]), sy = Math.round(a[1]);
      if (sx < 8 || sx > w - 8 || sy < minY || sy > h - 8) continue;
      px[i] = sx;
      py[i] = sy;
      shown++;
      int cx = sx - w / 2, cy = sy - h / 2, d2 = cx * cx + cy * cy;
      if (d2 < (h / 5) * (h / 5) && d2 < labelD) {
        labelD = d2;
        label = i;
      }
    }
    for (int i = 0; i < n; i++) {
      if (px[i] == Integer.MIN_VALUE) continue;
      int sx = px[i], sy = py[i];
      int alpha = (dist[i] < 12 ? 120 + dist[i] * 10 : 255) * fade(dist[i], fadeFrom, fadeTo) / 255;
      // the beam: from the spot up to the icon, fading upward
      boolean beam = project(x[i] - ex, y[i] - ey, z[i] - ez, yaw, pitch, fov, w, h, b);
      int by = beam ? Math.round(b[1]) : Integer.MIN_VALUE;
      beacon(g, sx, sy, by, Math.max(minY, Math.min(sy, beam ? by : sy) - 40), h, icon[i], color[i], alpha);
    }
    // the name and the distance, below the icon, for the one marker nearest the middle of the view only (the others stay clean); the plate covers the beam
    if (label >= 0) {
      plate(g, font, px[label], py[label], name[label], far[label], fade(dist[label], fadeFrom, fadeTo));
    }
  }

  /**
   * One beacon: the beam from the spot on the ground ({@code groundY}, or MIN_VALUE for none) up to the icon at ({@code sx}, {@code sy}), starting no higher than {@code top} and ending no
   * lower than {@code bottom}, then the icon. Shared with the preview of the options screen, so what the screen shows is what the world draws.
   */
  static void beacon(GuiGraphicsExtractor g, int sx, int sy, int groundY, int top, int bottom, int ic, int col, int alpha) {
    int y0 = top, y1 = Math.min(bottom, Math.max(sy, groundY));
    if (groundY != Integer.MIN_VALUE && y1 > y0) g.fillGradient(sx, y0, sx + 1, y1, CompassMath.withAlpha(col, 0), CompassMath.withAlpha(col, Math.min(alpha, 150)));
    g.blit(RenderPipelines.GUI_TEXTURED, CompassHud.SMALL, sx - CompassHud.CS / 2, sy - CompassHud.CS / 2, ic * CompassHud.CS, 0, CompassHud.CS, CompassHud.CS, CompassHud.SHEET_S, CompassHud.CS, CompassMath.withAlpha(col, alpha));
  }

  /** The name and the distance in a plate below the icon (the plate covers the beam). Height {@link #PLATE_H}. */
  static void plate(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, int sx, int sy, String label, String distance, int alpha) {
    int tw = Math.max(font.width(label), font.width(distance));
    int y0 = sy + CompassHud.CS / 2 + 3;
    g.fill(sx - tw / 2 - 4, y0, sx + tw / 2 + 4, y0 + PLATE_H, CompassMath.withAlpha(0xff120d0a, Math.min(alpha, 0xc0)));
    g.centeredText(font, label, sx, y0 + 3, CompassMath.withAlpha(0xfff4e8cc, alpha));
    g.centeredText(font, distance, sx, y0 + 13, CompassMath.withAlpha(0xffb8aa94, alpha));
  }

  static final int PLATE_H = 24;

  private static final int[] ix = new int[MAX], iy = new int[MAX];

  static void reset() {
    n = 0;
    refreshed = Long.MIN_VALUE;
    seen = -1;
  }
}
