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
  static final Identifier SMALL = UiKit.tex("atlas_small"), BIG = UiKit.tex("atlas_big"), GLYPH = UiKit.tex("atlas_glyph");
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
  /** Opacity factor of the frame (0 to 255), and the side of the Blood Level readout, both read from the settings every frame (two cached values). */
  private static int op = 255;
  private static AtlasOptions.Distances distMode = AtlasOptions.Distances.FOCUS;
  private static AtlasOptions.Side levelSide = AtlasOptions.Side.RIGHT;
  /** Distance texts under the markers, when the setting asks for all of them: formatted five times a second, drawn every frame. */
  static final String[] dtext = new String[MAX];
  /** The Skyrim style: the grey of each marker (brightness tells the state) and the colour dot under a waypoint (0 for none), both set in the refresh. */
  static final int[] tone = new int[MAX], dot = new int[MAX];
  private static boolean sky = true;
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
    // compass off: one boolean and nothing else (no clock read, no projection, no allocation, not even the frame counter of the profile)
    if (!AtlasConfig.compass()) return;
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
    int w = AtlasOptions.stripWidth(AtlasConfig.width(), sw);
    int x0 = (sw - w) / 2, y0 = top(mc, g.guiHeight());
    op = AtlasOptions.opacity(AtlasConfig.opacity());
    strip(g, yaw, x0, y0, w);
    for (int i = 0; i < n; i++) if (i != focusIndex) marker(g, i, yaw, px, pz, x0, y0, w);
    if (focusIndex >= 0) marker(g, focusIndex, yaw, px, pz, x0, y0, w);
    // the notch at the middle
    int cx = x0 + w / 2;
    var kit = Skin.of(NoctisClient.current == null ? 0 : NoctisClient.current.path());
    int nc = AtlasOptions.fade(0xff, op) << 24 | kit.metalLight() & 0xffffff;
    g.fill(cx - 2, y0 - 3, cx + 3, y0 - 2, nc);
    g.fill(cx - 1, y0 - 2, cx + 2, y0 - 1, nc);
    g.fill(cx, y0 - 1, cx + 1, y0, nc);
    if (!levelText.isEmpty()) {
      int lc = AtlasOptions.fade(0xff, op) << 24 | 0xd8c89a;
      if (levelSide == AtlasOptions.Side.LEFT) g.text(mc.font, levelText, x0 - 6 - mc.font.width(levelText), y0 + 2, lc, true);
      else g.text(mc.font, levelText, x0 + w + 6, y0 + 2, lc, true);
    }
    discovered(g, mc, now);
  }

  /** True when the compass may draw: setting, no screen, no F1, the camera is the player (not another mod's cutscene camera) and a world. */
  static boolean visible(Minecraft mc) {
    return AtlasOptions.compassActive(AtlasConfig.compass(), mc.player != null && mc.level != null, mc.screen != null, mc.screen instanceof AtlasOptionsScreen, mc.options.hideGui, mc.getCameraEntity() == mc.player);
  }

  /** Top of the strip. The vanilla boss bars take the top (from y 12, 19 pixels each) and the Nemesis plate sits under them; the strip goes under both. */
  static int top(Minecraft mc, int sh) {
    if (AtlasConfig.place() == AtlasConfig.Place.BOTTOM) return sh - 62;
    return 8 + topExtra;
  }

  /** Pixels the boss bars and the Nemesis plate take at the top, found five times a second (a loop over every entity in view does not belong in a frame). */
  private static int topExtra;

  private static void measureTop(Minecraft mc) {
    int y = 0;
    int bars = 0;
    for (var e : mc.level.entitiesForRendering()) if (e instanceof Dread.Boss b && b.isAlive() && b.distanceToSqr(mc.player) < 96 * 96) bars++;
    if (bars > 0) y += 6 + 19 * Math.min(bars, 4);
    if (NemesisClient.plate.entity() >= 0 && mc.level.getEntity(NemesisClient.plate.entity()) != null) y += 58;
    topExtra = y;
  }

  /** The baked strip as 13 slices: 6 fading in, the middle one whole, 6 fading out, over a dark band of the same shape. */
  private static void strip(GuiGraphicsExtractor g, float yaw, int x0, int y0, int w) {
    int sx = CompassMath.sourceX(yaw, w);
    int sl = CompassMath.FADE / CompassMath.SLICES;
    int mid = w - 2 * CompassMath.FADE;
    var kit = Skin.of(NoctisClient.current == null ? 0 : NoctisClient.current.path());
    int ground = kit.outline() & 0xffffff, rule = kit.metal() & 0xffffff;
    for (int s = 0; s < CompassMath.SLICES; s++) {
      int a = CompassMath.edgeAlpha(s);
      int bx = x0 + s * sl, ex = x0 + w - (s + 1) * sl;
      a = AtlasOptions.fade(a, op);
      int band = (a * 0xc0 / 255) << 24 | ground;
      int line = (a * 0xc0 / 255) << 24 | rule;
      for (int ex2 : new int[] {bx, ex}) {
        g.fill(ex2, y0, ex2 + sl, y0 + 1, line);
        g.fill(ex2, y0 + H - 1, ex2 + sl, y0 + H, line);
      }
      g.fill(bx, y0 + 1, bx + sl, y0 + H - 1, band);
      g.fill(ex, y0 + 1, ex + sl, y0 + H - 1, band);
      int tint = a << 24 | 0xffffff;
      g.blit(RenderPipelines.GUI_TEXTURED, STRIP, bx, y0, sx + s * sl, 0, sl, H, CompassMath.TEX_W, H, tint);
      g.blit(RenderPipelines.GUI_TEXTURED, STRIP, ex, y0, sx + w - (s + 1) * sl, 0, sl, H, CompassMath.TEX_W, H, tint);
    }
    g.fill(x0 + CompassMath.FADE, y0 + 1, x0 + CompassMath.FADE + mid, y0 + H - 1, AtlasOptions.fade(0xc0, op) << 24 | ground);
    g.blit(RenderPipelines.GUI_TEXTURED, STRIP, x0 + CompassMath.FADE, y0, sx + CompassMath.FADE, 0, mid, H, CompassMath.TEX_W, H, AtlasOptions.fade(255, op) << 24 | 0xffffff);
    // the two brass rules of the kit, so the strip reads over snow and sky
    g.fill(x0 + CompassMath.FADE, y0, x0 + CompassMath.FADE + mid, y0 + 1, AtlasOptions.fade(0xc0, op) << 24 | rule);
    g.fill(x0 + CompassMath.FADE, y0 + H - 1, x0 + CompassMath.FADE + mid, y0 + H, AtlasOptions.fade(0xc0, op) << 24 | rule);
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
    // the mark sits on the strip, centred on its height: 9 px from the small sheet, the one size (the strip is a thin band, so no mark grows out of it)
    int size = CS;
    int x = x0 + w / 2 + off - size / 2, y = y0 + (H - size) / 2;
    a = AtlasOptions.fade(a, op);
    if (sky) {
      // white and pale grey pictograms with a soft shadow in the sheet; brightness says the state; the followed quest has a halo that breathes gently
      int al = clamped ? AtlasOptions.fade(200, op) : a;
      if (i == focusIndex) {
        float pulse = 0.78f + 0.22f * (float) Math.sin(System.nanoTime() / 3.5e8);
        al = (int) (al * pulse);
        g.fill(x - 1, y - 1, x + size + 1, y + size + 1, CompassMath.withAlpha(0xffffffff, al / 9));
      }
      g.blit(RenderPipelines.GUI_TEXTURED, GLYPH, x, y, icon[i] * CS, 0, size, size, CS, CS, SHEET_S, CS, CompassMath.withAlpha(tone[i], al));
      if (dot[i] != 0) g.fill(x + size / 2 - 1, y0 + H, x + size / 2 + 1, y0 + H + 2, CompassMath.withAlpha(dot[i], a));
    } else {
      int tint = CompassMath.withAlpha(color[i], clamped ? AtlasOptions.fade(200, op) : a);
      // a soft dark disc behind the mark keeps it readable over snow and clouds
      g.fill(x + 1, y + size / 2 - 1, x + size - 1, y + size / 2 + 2, CompassMath.withAlpha(0xff000000, a / 5));
      g.blit(RenderPipelines.GUI_TEXTURED, SMALL, x, y, icon[i] * CS, 0, size, size, CS, CS, SHEET_S, CS, tint);
    }
    if (i == focusIndex && !focusText.isEmpty() && distMode != AtlasOptions.Distances.OFF) {
      var font = Minecraft.getInstance().font;
      g.centeredText(font, focusText, x + size / 2, y0 + H + 2, CompassMath.withAlpha(0xfff0f0f0, a));
    } else if (i != focusIndex && distMode == AtlasOptions.Distances.ALL && dtext[i] != null) {
      var font = Minecraft.getInstance().font;
      g.centeredText(font, dtext[i], x + size / 2, y0 + H + 2, CompassMath.withAlpha(0xffbcbcbc, a * 3 / 4));
    }
  }

  // ------------------------------------------------------------------ five times a second

  private static void refresh(Minecraft mc, long now) {
    refreshed = now;
    seen = AtlasClient.rev();
    measureTop(mc);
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
    distMode = AtlasConfig.distances();
    sky = AtlasConfig.style() == AtlasOptions.Style.SKYRIM;
    boolean wpDot = AtlasConfig.dot();
    levelSide = AtlasConfig.bloodLevel();
    boolean cq = AtlasConfig.get(AtlasConfig.COMPASS_QUESTS, true), cn = AtlasConfig.get(AtlasConfig.COMPASS_NEMESIS, true), cm = AtlasConfig.get(AtlasConfig.COMPASS_MARKS, true),
        cd = AtlasConfig.get(AtlasConfig.COMPASS_DEATH, true), cp = AtlasConfig.get(AtlasConfig.COMPASS_PLACES, true);
    String focus = st.follows().isEmpty() ? "" : st.follows().getFirst();
    for (var pt : st.points()) {
      if (pt.dim() != d || n >= MAX - 8) continue;
      if (pt.type() == Waypoints.Type.QUEST && (!cq || !AtlasFilter.quest(bits, st.follows().contains(pt.id())))) continue;
      if (pt.type() == Waypoints.Type.NEMESIS && (!cn || !AtlasFilter.nemesis(bits))) continue;
      if (pt.type() == Waypoints.Type.BED && (!cd || !AtlasFilter.personal(bits))) continue;
      int i = n++;
      wx[i] = pt.x() + .5;
      wz[i] = pt.z() + .5;
      long dx = pt.x() - px, dz = pt.z() - pz;
      dist[i] = (int) Math.sqrt((double) (dx * dx + dz * dz));
      icon[i] = pt.type() == Waypoints.Type.QUEST && pt.icon() == Atlas.I_QUEST && !st.follows().contains(pt.id()) ? Atlas.I_QUEST_OFF : pt.icon();
      color[i] = pt.color() != 0 ? pt.color() : defaultColor(pt.type());
      dot[i] = 0;
      tone[i] = switch (pt.type()) {
        case QUEST -> pt.icon() == Atlas.I_QUEST_DONE ? 0xffb4b4b4 : pt.id().equals(focus) ? 0xfff6f6f6 : st.follows().contains(pt.id()) ? 0xffd0d0d0 : 0xff868686;
        case NEMESIS -> 0xffe8e8e8;
        default -> 0xffc4c4c4;
      };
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
        tone[i] = CompassMath.withAlpha(tone[i], 255 - Math.min(160, age * 12));
      }
    }
    // the player's waypoints: the nearest few, so a long list never crowds the strip
    int shownMarks = 0;
    for (int round = 0; round < MARKS && n < MAX && (cm || cd); round++) {
      Marks.Mark best = null;
      long bestD = Long.MAX_VALUE;
      for (var mk : AtlasClient.marks) {
        if (mk.dim() != d || !(cm && !mk.auto() && AtlasFilter.mark(bits, mk) || cd && mk.auto() && mk.shown() && AtlasFilter.personal(bits))) continue;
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
      icon[i] = sky && !best.auto() ? Atlas.I_CUSTOM : best.cell();
      color[i] = best.argb();
      tone[i] = best.auto() ? 0xffc4c4c4 : 0xffeeeeee;
      dot[i] = wpDot && !best.auto() ? best.argb() : 0;
      edge[i] = false;
      big[i] = dist[i] < 64;
      near[i] = 120;
      far[i] = 1600;
    }
    int want = cp ? Math.min(AtlasConfig.locations(), 8) : 0;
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
        icon[i] = Atlas.iconFor(site.place(), AtlasFilter.realmOf(site.owner()));
        color[i] = site.owner() > 0 || site.hue() == 0 ? ownerColor(site.owner()) : site.hue();
        tone[i] = 0xffdcdcdc;
        dot[i] = 0;
        edge[i] = false;
        big[i] = dd < 64;
        near[i] = 120;
        far[i] = 1000;
      }
    }
    for (int i = 0; i < n; i++) dtext[i] = distMode == AtlasOptions.Distances.ALL && dist[i] >= 12 ? dist[i] + " m" : null;
    levelText = "";
    if (levelSide != AtlasOptions.Side.OFF && NoctisClient.current != null && NoctisClient.current.path() != 0 && WebScreen.web != null) levelText = TC.s("Lv %s", WebScreen.web.level());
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

  private static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");
  private static java.lang.invoke.MethodHandle prioritiseXp;
  private static boolean reflected;
  /** How the experience flash is decided, for the log and the tests: "vanilla" (its own method, by reflection) or "watch" (the {@link XpWatch} below). */
  static String xpMode = "unknown";
  private static final CompassMath.XpWatch WATCH = new CompassMath.XpWatch();

  /**
   * Looks for the vanilla method once, with the exact name first and then by shape (a private method with no argument that returns boolean and has "Experience"
   * and "Prioritize" in its name, in case Mojang renames it), and logs what was found. Nothing here can throw: when no method is found the {@link XpWatch}
   * decides, so the experience bar still flashes after the experience changes. Returns the mode.
   */
  static String selfCheck() {
    if (reflected) return xpMode;
    reflected = true;
    try {
      java.lang.reflect.Method found = null;
      try {
        found = net.minecraft.client.gui.Gui.class.getDeclaredMethod("willPrioritizeExperienceInfo");
      } catch (NoSuchMethodException e) {
        for (var m : net.minecraft.client.gui.Gui.class.getDeclaredMethods())
          if (m.getParameterCount() == 0 && m.getReturnType() == boolean.class && m.getName().contains("Experience") && m.getName().contains("Priorit")) found = m;
      }
      if (found != null) {
        found.setAccessible(true);
        prioritiseXp = java.lang.invoke.MethodHandles.lookup().unreflect(found);
        xpMode = "vanilla";
        LOG.info("[Atlas] locator bar: using the vanilla method {} to know when the experience bar shows", found.getName());
        return xpMode;
      }
    } catch (ReflectiveOperationException | RuntimeException | LinkageError e) {
      LOG.warn("[Atlas] locator bar: the vanilla experience method could not be used ({})", e.toString());
    }
    prioritiseXp = null;
    xpMode = "watch";
    LOG.warn("[Atlas] locator bar: the vanilla method for the experience flash was not found in this Minecraft; the Atlas follows the experience itself (the bar shows for five seconds after it changes)");
    return xpMode;
  }

  /** Whether the experience bar should show right now instead of the locator (five seconds after the experience changes). */
  private static boolean xpPriority(Minecraft mc) {
    selfCheck();
    if (prioritiseXp != null) {
      try {
        return (boolean) prioritiseXp.invoke(mc.gui);
      } catch (Throwable e) {
        prioritiseXp = null;
        xpMode = "watch";
        LOG.warn("[Atlas] locator bar: the vanilla experience method failed ({}); the Atlas follows the experience itself from now on", e.toString());
      }
    }
    return WATCH.sample(mc.level == null ? 0 : mc.level.getGameTime(), mc.player.totalExperience, mc.player.experienceLevel);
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
    if (AtlasOptions.vanillaBars(AtlasConfig.vanillaBars())) return;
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
    WATCH.reset();
    if (tex != null) {
      Minecraft.getInstance().getTextureManager().release(STRIP);
      tex = null;
    }
    lang = "";
    refreshed = Long.MIN_VALUE;
    n = 0;
  }
}
