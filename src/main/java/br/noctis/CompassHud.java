package br.noctis;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;

/**
 * The compass at the top of the screen and the "Discovered" line (docs/ATLAS.md section 3). Per frame it blits one baked strip in 13 slices
 * (one picture, so they batch), a few fills for the dark band behind it, and at most {@link #MAX} marker icons from one sheet each; it builds
 * no string and allocates nothing. Everything that costs more (reading the markers, picking the nearest places, formatting distances, baking the
 * strip when the language changes) runs five times a second.
 */
final class CompassHud {
  private CompassHud() {}

  static final int MAX = 16, H = CompassMath.HEIGHT;
  static final Identifier STRIP = Identifier.fromNamespaceAndPath("noctis", "atlas_compass");
  static final Identifier SMALL = UiKit.tex("atlas_small"), BIG = UiKit.tex("atlas_big");
  /** Cell sizes of the two icon sheets and the number of cells. */
  static final int CS = 9, CB = 15;
  static final int SHEET_S = CS * Atlas.I_COUNT, SHEET_B = CB * Atlas.I_COUNT;

  // ---- the marker cache, rewritten five times a second
  static int n;
  static final int[] icon = new int[MAX], color = new int[MAX], dist = new int[MAX], near = new int[MAX], far = new int[MAX];
  static final double[] wx = new double[MAX], wz = new double[MAX];
  static final boolean[] edge = new boolean[MAX], big = new boolean[MAX];
  static String focusText = "", levelText = "";
  static int focusIndex = -1;
  private static final int[] pick = new int[8];
  /** Waypoints on the strip at most, and the ids already taken while the nearest ones are picked. */
  static final int MARKS = 4;
  private static final int[] pickMark = new int[MARKS];
  private static final long[] pickD2 = new long[8];

  private static DynamicTexture tex;
  private static String lang = "";
  private static int seen = -1, dim = -9;
  private static long refreshed = Long.MIN_VALUE;
  private static String foundLine = "";
  private static long foundShown = Long.MIN_VALUE;

  // ---- counters for the benchmark (docs/ATLAS.md section 6); off unless the capture client turns them on, then two clock reads a frame
  static boolean profile;
  static long profFrames, profNanos, profAlloc, profRefreshes, profRefreshNanos;
  private static com.sun.management.ThreadMXBean mx;

  /** Called on the layer; {@code partial} is the frame's fraction of a tick. */
  static void draw(GuiGraphicsExtractor g, DeltaTracker delta) {
    if (profile) {
      if (mx == null) mx = (com.sun.management.ThreadMXBean) java.lang.management.ManagementFactory.getThreadMXBean();
      long id = Thread.currentThread().threadId(), a0 = mx.getThreadAllocatedBytes(id), t0 = System.nanoTime();
      drawFrame(g, delta);
      profNanos += System.nanoTime() - t0;
      profAlloc += mx.getThreadAllocatedBytes(id) - a0;
      profFrames++;
    } else drawFrame(g, delta);
  }

  private static void drawFrame(GuiGraphicsExtractor g, DeltaTracker delta) {
    var mc = Minecraft.getInstance();
    if (!visible(mc)) return;
    var p = mc.player;
    long now = mc.level.getGameTime();
    if (now - refreshed >= 4 || now < refreshed || AtlasClient.rev() != seen) {
      long r0 = profile ? System.nanoTime() : 0;
      refresh(mc, now);
      if (profile) {
        profRefreshes++;
        profRefreshNanos += System.nanoTime() - r0;
      }
    }
    if (tex == null) return;
    float partial = delta.getGameTimeDeltaPartialTick(false);
    float yaw = p.getViewYRot(partial);
    double px = p.getX(), pz = p.getZ();
    int sw = g.guiWidth();
    int w = Math.min(AtlasConfig.width(), sw - 40) & ~1;
    int x0 = (sw - w) / 2, y0 = top(mc, g.guiHeight());
    strip(g, yaw, x0, y0, w);
    for (int i = 0; i < n; i++) if (i != focusIndex) marker(g, i, yaw, px, pz, x0, y0, w);
    if (focusIndex >= 0) marker(g, focusIndex, yaw, px, pz, x0, y0, w);
    // the notch at the middle
    int cx = x0 + w / 2;
    g.fill(cx - 2, y0 - 3, cx + 3, y0 - 2, 0xffe9d9b8);
    g.fill(cx - 1, y0 - 2, cx + 2, y0 - 1, 0xffe9d9b8);
    g.fill(cx, y0 - 1, cx + 1, y0, 0xffe9d9b8);
    if (!levelText.isEmpty()) g.text(mc.font, levelText, x0 + w + 6, y0 + 4, 0xffd8c89a, true);
    discovered(g, mc, now);
  }

  /** True when the compass may draw: setting, no screen, no F1, the camera is the player (not another mod's cutscene camera) and a world. */
  static boolean visible(Minecraft mc) {
    return mc.player != null
        && mc.level != null
        && mc.screen == null
        && !mc.options.hideGui
        && mc.getCameraEntity() == mc.player
        && AtlasConfig.compass();
  }

  /** Top of the strip. The vanilla boss bars take the top (from y 12, 19 pixels each) and the Nemesis plate sits under them; the strip goes under both. */
  static int top(Minecraft mc, int sh) {
    if (AtlasConfig.place() == AtlasConfig.Place.BOTTOM) return sh - 62;
    int y = 8;
    int bars = 0;
    for (var e : mc.level.entitiesForRendering()) if (e instanceof Dread.Boss b && b.isAlive() && b.distanceToSqr(mc.player) < 96 * 96) bars++;
    if (bars > 0) y += 6 + 19 * Math.min(bars, 4);
    if (NemesisClient.plate.entity() >= 0 && mc.level.getEntity(NemesisClient.plate.entity()) != null) y += 58;
    return y;
  }

  /** The baked strip as 13 slices: 6 fading in, the middle one whole, 6 fading out, over a dark band of the same shape. */
  private static void strip(GuiGraphicsExtractor g, float yaw, int x0, int y0, int w) {
    int sx = CompassMath.sourceX(yaw, w);
    int sl = CompassMath.FADE / CompassMath.SLICES;
    int mid = w - 2 * CompassMath.FADE;
    for (int s = 0; s < CompassMath.SLICES; s++) {
      int a = CompassMath.edgeAlpha(s);
      int bx = x0 + s * sl, ex = x0 + w - (s + 1) * sl;
      int band = (a * 0x4c / 255) << 24;
      g.fill(bx, y0 + 1, bx + sl, y0 + H - 1, band);
      g.fill(ex, y0 + 1, ex + sl, y0 + H - 1, band);
      int tint = a << 24 | 0xffffff;
      g.blit(RenderPipelines.GUI_TEXTURED, STRIP, bx, y0, sx + s * sl, 0, sl, H, CompassMath.TEX_W, H, tint);
      g.blit(RenderPipelines.GUI_TEXTURED, STRIP, ex, y0, sx + w - (s + 1) * sl, 0, sl, H, CompassMath.TEX_W, H, tint);
    }
    g.fill(x0 + CompassMath.FADE, y0 + 1, x0 + CompassMath.FADE + mid, y0 + H - 1, 0x4c000000);
    g.blit(RenderPipelines.GUI_TEXTURED, STRIP, x0 + CompassMath.FADE, y0, sx + CompassMath.FADE, 0, mid, H, CompassMath.TEX_W, H);
    // a thin rule under the ticks, so the strip reads over snow and sky
    g.fill(x0 + CompassMath.FADE, y0 + H - 1, x0 + CompassMath.FADE + mid, y0 + H, 0x80d8ccbc);
  }

  private static void marker(GuiGraphicsExtractor g, int i, float yaw, double px, double pz, int x0, int y0, int w) {
    float bearing = CompassMath.bearing(wx[i] - px, wz[i] - pz);
    int off = CompassMath.offset(yaw, bearing);
    int half = w / 2 - 6;
    int a = CompassMath.alpha(dist[i], near[i], far[i], 96);
    boolean clamped = false;
    if (off > half || off < -half) {
      if (!edge[i]) return;
      off = off > 0 ? half : -half;
      clamped = true;
    } else if (Math.abs(off) > half - CompassMath.FADE) {
      // fade with the strip at the ends
      a = a * (half - Math.abs(off) + 2) / (CompassMath.FADE + 2);
      if (a < 16) return;
    }
    // the mark sits on the strip, centred on its height, and grows smoothly as you come near: 9 px far away, 15 px within 48 blocks
    // (from the small sheet below 12 px, from the big one above, so the pixels stay crisp)
    float near01 = Math.clamp((160f - Math.max(dist[i], 0)) / 112f, 0f, 1f);
    int size = i == focusIndex ? CB : CS + Math.round((CB - CS) * near01);
    boolean bigSheet = size >= 12;
    int cell = bigSheet ? CB : CS;
    int x = x0 + w / 2 + off - size / 2, y = y0 + (H - size) / 2 + 1;
    int tint = CompassMath.withAlpha(color[i], clamped ? 200 : a);
    int ic = icon[i];
    // a soft dark disc behind the mark keeps it readable over snow and clouds
    g.fill(x + 1, y + size / 2 - 1, x + size - 1, y + size / 2 + 2, CompassMath.withAlpha(0xff000000, a / 5));
    g.blit(RenderPipelines.GUI_TEXTURED, bigSheet ? BIG : SMALL, x, y, ic * cell, 0, size, size, cell, cell, bigSheet ? SHEET_B : SHEET_S, cell, tint);
    if (i == focusIndex && !focusText.isEmpty()) {
      var font = Minecraft.getInstance().font;
      g.centeredText(font, focusText, x + size / 2, y0 + H + 2, CompassMath.withAlpha(0xffe9d9b8, a));
    }
  }

  // ------------------------------------------------------------------ five times a second

  private static void refresh(Minecraft mc, long now) {
    refreshed = now;
    seen = AtlasClient.rev();
    var lm = mc.getLanguageManager().getSelected();
    if (tex == null || !lm.equals(lang)) bake(mc, lm);
    var p = mc.player;
    int d = Atlas.dim(mc.level);
    dim = d;
    int px = (int) p.getX(), pz = (int) p.getZ();
    n = 0;
    focusIndex = -1;
    focusText = "";
    var st = AtlasClient.state;
    // the compass answers to the same switches as the map (the layer switches excepted: turning the markers off on the map keeps the strip)
    long bits = AtlasConfig.filters() | 1L << AtlasFilter.MARKERS;
    String focus = st.follows().isEmpty() ? "" : st.follows().getFirst();
    for (var pt : st.points()) {
      if (pt.dim() != d || n >= MAX - 8) continue;
      if (pt.type() == Waypoints.Type.QUEST && !AtlasFilter.quest(bits, st.follows().contains(pt.id()))) continue;
      if (pt.type() == Waypoints.Type.NEMESIS && !AtlasFilter.nemesis(bits)) continue;
      if (pt.type() == Waypoints.Type.BED && !AtlasFilter.personal(bits)) continue;
      int i = n++;
      wx[i] = pt.x() + .5;
      wz[i] = pt.z() + .5;
      long dx = pt.x() - px, dz = pt.z() - pz;
      dist[i] = (int) Math.sqrt((double) (dx * dx + dz * dz));
      icon[i] = pt.icon();
      color[i] = pt.color() != 0 ? pt.color() : defaultColor(pt.type());
      edge[i] = false;
      near[i] = 96;
      far[i] = 900;
      big[i] = dist[i] < 64;
      if (pt.type() == Waypoints.Type.QUEST) {
        if (pt.id().equals(focus)) {
          edge[i] = true;
          focusIndex = i;
          big[i] = true;
          near[i] = 300;
          far[i] = 3000;
          focusText = dist[i] < 12 ? "" : dist[i] + " m";
        }
      } else if (pt.type() == Waypoints.Type.NEMESIS) {
        int age = pt.age();
        color[i] = CompassMath.withAlpha(color[i], 255 - Math.min(160, age * 12));
      }
    }
    // the player's waypoints: the nearest few, so a long list never crowds the strip
    int shownMarks = 0;
    for (int round = 0; round < MARKS && n < MAX; round++) {
      Marks.Mark best = null;
      long bestD = Long.MAX_VALUE;
      for (var mk : AtlasClient.marks) {
        if (mk.dim() != d || !(AtlasFilter.mark(bits, mk) || mk.auto() && mk.shown() && AtlasFilter.personal(bits))) continue;
        boolean taken = false;
        for (int k = 0; k < shownMarks; k++) if (pickMark[k] == mk.id()) taken = true;
        if (taken) continue;
        long dx = mk.x() - px, dz = mk.z() - pz, dd = dx * dx + dz * dz;
        if (dd < bestD) {
          bestD = dd;
          best = mk;
        }
      }
      if (best == null) break;
      pickMark[shownMarks++] = best.id();
      int i = n++;
      wx[i] = best.x() + .5;
      wz[i] = best.z() + .5;
      dist[i] = (int) Math.sqrt((double) bestD);
      icon[i] = best.cell();
      color[i] = best.argb();
      edge[i] = false;
      big[i] = dist[i] < 64;
      near[i] = 120;
      far[i] = 1600;
    }
    int want = Math.min(AtlasConfig.locations(), 8);
    if (want > 0) {
      var view = AtlasClient.places();
      int c = CompassMath.nearest(view.pos(), d, px, pz, want, pick, pickD2);
      for (int k = 0; k < c && n < MAX; k++) {
        int dd = (int) Math.sqrt(pickD2[k]);
        if (dd > 2000) break;
        var site = view.sites()[pick[k]];
        if (!AtlasFilter.site(bits, site.place(), site.owner())) continue;
        int i = n++;
        wx[i] = site.x() + .5;
        wz[i] = site.z() + .5;
        dist[i] = dd;
        icon[i] = Atlas.icon(site.place().kind());
        color[i] = site.owner() > 0 || site.hue() == 0 ? ownerColor(site.owner()) : site.hue();
        edge[i] = false;
        big[i] = dd < 64;
        near[i] = 120;
        far[i] = 1000;
      }
    }
    levelText = "";
    if (NoctisClient.current != null && NoctisClient.current.path() != 0 && WebScreen.web != null) levelText = TC.s("Lv %s", WebScreen.web.level());
  }

  static int defaultColor(Waypoints.Type t) {
    return switch (t) {
      case QUEST -> 0xffffd86a;
      case NEMESIS -> 0xffe0354f;
      case BED -> 0xff9ccbef;
      case MARK -> 0xff6fe0c0;
      default -> 0xfff0e8d8;
    };
  }

  /** Colour of a faction (the owner byte is faction plus one; 0 is nobody): the colour of its § code, or parchment. */
  static int ownerColor(int owner) {
    if (owner <= 0 || owner > Denizens.FACTIONS.length) return 0xfff0e8d8;
    var code = Denizens.FACTIONS[owner - 1].color();
    var f = code.length() > 1 ? net.minecraft.ChatFormatting.getByCode(code.charAt(1)) : null;
    return f == null || f.getColor() == null ? 0xfff0e8d8 : 0xff000000 | f.getColor();
  }

  /** Bakes the strip for the language: the four letters come from the language file (pt_br reads L for East and O for West). */
  private static void bake(Minecraft mc, String language) {
    lang = language;
    String no = TC.k("noctis.ui.atlas.compass.n", "N"), ea = TC.k("noctis.ui.atlas.compass.e", "E"), so = TC.k("noctis.ui.atlas.compass.s", "S"), we = TC.k("noctis.ui.atlas.compass.w", "W");
    int[] px = CompassBake.bake(no, ea, so, we);
    if (tex == null) {
      tex = new DynamicTexture("noctis_compass", CompassMath.TEX_W, H, true);
      mc.getTextureManager().register(STRIP, tex);
    }
    var img = tex.getPixels();
    for (int y = 0; y < H; y++) for (int x = 0; x < CompassMath.TEX_W; x++) img.setPixel(x, y, px[y * CompassMath.TEX_W + x]);
    tex.upload();
  }

  // ------------------------------------------------------------------ "Discovered"

  private static void discovered(GuiGraphicsExtractor g, Minecraft mc, long now) {
    if (!AtlasConfig.line() || AtlasClient.foundAt == Long.MIN_VALUE) return;
    long age = now - AtlasClient.foundAt;
    if (age < 0 || age > AtlasClient.FOUND_TICKS) return;
    if (foundShown != AtlasClient.foundAt) {
      foundShown = AtlasClient.foundAt;
      var site = AtlasPlaces.byAtlasKey(AtlasClient.places(), AtlasClient.foundKey);
      foundLine = site == null ? "" : TC.s("Discovered: %s", site.name().getString());
    }
    if (foundLine.isEmpty()) return;
    int a = age < 10 ? (int) (age * 25) : age > AtlasClient.FOUND_TICKS - 20 ? (int) ((AtlasClient.FOUND_TICKS - age) * 12) : 255;
    if (a < 8) return;
    int sh = g.guiHeight();
    var pose = g.pose();
    pose.pushMatrix();
    pose.translate(16, sh - 96);
    pose.scale(1.5f, 1.5f);
    g.text(mc.font, foundLine, 0, 0, CompassMath.withAlpha(0xffe9d9b8, a), true);
    pose.popMatrix();
  }

  // ------------------------------------------------------------------ the vanilla locator bar

  private static java.lang.invoke.MethodHandle prioritiseXp;
  private static boolean reflected;

  /** Whether vanilla would show the experience bar right now instead of the locator (it does for five seconds after the experience changes): its private {@code willPrioritizeExperienceInfo}, read by reflection once. */
  private static boolean xpPriority(Minecraft mc) {
    if (!reflected) {
      reflected = true;
      try {
        var m = net.minecraft.client.gui.Gui.class.getDeclaredMethod("willPrioritizeExperienceInfo");
        m.setAccessible(true);
        prioritiseXp = java.lang.invoke.MethodHandles.lookup().unreflect(m);
      } catch (ReflectiveOperationException | RuntimeException e) {
        prioritiseXp = null; // the fallback below: the locator is hidden and so is the number, the experience bar never flashes
      }
    }
    if (prioritiseXp == null) return false;
    try {
      return (boolean) prioritiseXp.invoke(mc.gui);
    } catch (Throwable e) {
      return false;
    }
  }

  /**
   * Vanilla 26.1 draws a Locator Bar where the experience bar is whenever the client holds any waypoint (other players, a server). The Atlas has its own
   * compass, so that bar is always cancelled. Its three layers behave as vanilla's {@code Gui} draws them: the bar background, the level number, the fill.
   * What was decided (docs/ATLAS.md section 2):
   * <ul>
   *   <li>with waypoints and the locator showing, all three layers are cancelled: no bar, no floating number (the earlier version drew the empty experience
   *       background and left the number, an empty bar with a number over it);</li>
   *   <li>for the five seconds after the experience changes vanilla itself shows the experience bar, with fill and number, and nothing is touched;</li>
   *   <li>on a horse or another jumpable mount nothing is touched;</li>
   *   <li>without waypoints vanilla shows the experience bar all the time and nothing is touched, unless the setting {@code hideExperienceBar} is on, which
   *       hides the bar and the number in every case (the owner's "leave only the compass and the map");</li>
   *   <li>Blood Level stays on the compass and the power resource on the plate left of the hotbar, so nothing the pact needs is lost.</li>
   * </ul>
   */
  static void locator(RenderGuiLayerEvent.Pre e) {
    var name = e.getName();
    boolean bar = name.equals(VanillaGuiLayers.CONTEXTUAL_INFO_BAR_BACKGROUND) || name.equals(VanillaGuiLayers.CONTEXTUAL_INFO_BAR);
    if (!bar && !name.equals(VanillaGuiLayers.EXPERIENCE_LEVEL)) return;
    var mc = Minecraft.getInstance();
    if (mc.player == null || mc.gameMode == null || mc.player.connection == null) return;
    if (mc.player.jumpableVehicle() != null) return;
    if (AtlasConfig.hideXp()) {
      e.setCanceled(true);
      return;
    }
    if (!mc.player.connection.getWaypointManager().hasWaypoints()) return;
    if (xpPriority(mc)) return;
    e.setCanceled(true);
  }

  /** Forgets the baked picture so the next frame bakes again (after a resource reload or leaving the world). */
  static void reset() {
    if (tex != null) {
      Minecraft.getInstance().getTextureManager().release(STRIP);
      tex = null;
    }
    lang = "";
    refreshed = Long.MIN_VALUE;
    n = 0;
  }
}
