package br.noctis;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;

/**
 * The player's waypoints (and the place of the followed quest) in the world (docs/ATLAS.md section 7): a small icon floating over the spot, a thin
 * beam to the sky, and when you look near it the name and the distance. Drawn on the HUD from the player's view (a projection of a handful of points),
 * not as world geometry, so it costs a few fills and blits, never a draw call in the world pass. Five times a second the nearest few are picked and their
 * texts formatted; per frame there is only arithmetic on arrays. At most {@link AtlasConfig#worldMarksMax()} (default 6, hard cap {@link #MAX}).
 */
final class WorldMarks {
  private WorldMarks() {}

  static final int MAX = 12;
  private static int n;
  private static final double[] x = new double[MAX], y = new double[MAX], z = new double[MAX];
  private static final int[] icon = new int[MAX], color = new int[MAX], dist = new int[MAX];
  private static final String[] name = new String[MAX], far = new String[MAX];
  private static final boolean[] quest = new boolean[MAX];
  private static long refreshed = Long.MIN_VALUE;
  private static int seen = -1;
  private static final int[] taken = new int[MAX];

  static boolean profile;
  static long profFrames, profNanos;

  static void draw(GuiGraphicsExtractor g, DeltaTracker delta) {
    var mc = Minecraft.getInstance();
    if (mc.player == null || mc.level == null || mc.screen != null || mc.options.hideGui || !AtlasConfig.worldMarks() || mc.getCameraEntity() != mc.player) return;
    if (!mc.options.getCameraType().isFirstPerson()) return;
    long t0 = profile ? System.nanoTime() : 0;
    long now = mc.level.getGameTime();
    if (now - refreshed >= 4 || now < refreshed || AtlasClient.version != seen) refresh(mc, now);
    if (n > 0) frame(g, mc, delta.getGameTimeDeltaPartialTick(false));
    if (profile) {
      profNanos += System.nanoTime() - t0;
      profFrames++;
    }
  }

  private static void refresh(Minecraft mc, long now) {
    refreshed = now;
    seen = AtlasClient.version;
    n = 0;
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
    var p = mc.player;
    int w = g.guiWidth(), h = g.guiHeight();
    float yaw = p.getViewYRot(partial), pitch = p.getViewXRot(partial);
    float fov = mc.options.fov().get();
    double ex = p.getX(), ey = p.getEyeY(), ez = p.getZ();
    var font = mc.font;
    int shown = 0;
    for (int i = 0; i < n && shown < MAX; i++) {
      if (dist[i] < 4 || dist[i] > 6000) continue;
      double dx = x[i] - ex, dz = z[i] - ez;
      // the icon floats three blocks over the ground of the spot
      if (!project(dx, y[i] + 3 - ey, dz, yaw, pitch, fov, w, h, a)) continue;
      int ix = Math.round(a[0]), iy = Math.round(a[1]);
      if (ix < 8 || ix > w - 8 || iy < 8 || iy > h - 8) continue;
      shown++;
      int alpha = dist[i] < 12 ? 120 + dist[i] * 10 : 255;
      // the beam: from the spot to a tall point above it, fading upward
      if (project(dx, y[i] - ey, dz, yaw, pitch, fov, w, h, b)) {
        int by = Math.round(b[1]);
        int y0 = Math.max(0, Math.min(iy, by) - 40), y1 = Math.min(h, Math.max(iy, by));
        if (y1 > y0) g.fillGradient(ix, y0, ix + 1, y1, CompassMath.withAlpha(color[i], 0), CompassMath.withAlpha(color[i], Math.min(alpha, 150)));
      }
      g.blit(RenderPipelines.GUI_TEXTURED, CompassHud.SMALL, ix - CompassHud.CS / 2, iy - CompassHud.CS / 2, icon[i] * CompassHud.CS, 0, CompassHud.CS, CompassHud.CS, CompassHud.SHEET_S, CompassHud.CS, CompassMath.withAlpha(color[i], alpha));
      // the name and the distance only when the spot is near the middle of the view
      int cx = ix - w / 2, cyy = iy - h / 2;
      if (cx * cx + cyy * cyy < (h / 4) * (h / 4)) {
        int tw = Math.max(font.width(name[i]), font.width(far[i]));
        g.fill(ix - tw / 2 - 3, iy + 7, ix + tw / 2 + 3, iy + 28, 0x70000000);
        g.centeredText(font, name[i], ix, iy + 9, CompassMath.withAlpha(0xfff4e8cc, alpha));
        g.centeredText(font, far[i], ix, iy + 19, CompassMath.withAlpha(0xffb8aa94, alpha));
      }
    }
  }

  static void reset() {
    n = 0;
    refreshed = Long.MIN_VALUE;
    seen = -1;
  }
}
