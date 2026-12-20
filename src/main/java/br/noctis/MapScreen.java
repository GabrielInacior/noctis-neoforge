package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;

/**
 * The world map (docs/ATLAS.md section 4): the terrain the player has seen, as a relief that can be turned, tilted and zoomed, with the places
 * found, the quests followed and the Nemeses met laid on it. The relief is one picture-in-picture pass ({@link MapRenderer}); this class is the
 * camera controls, the markers (projected on the CPU), the tabs and the tooltips. LOW quality or the F key draws the flat map instead: one small
 * picture per tile, no 3D at all.
 */
final class MapScreen extends Screen {
  static final int[] TABS = {Atlas.OVERWORLD, Atlas.LIMIAR, Atlas.NETHER, Atlas.END, Atlas.GEHENA};
  private static final int INK = 0xffe9d9b8, MUTED = 0xffa8998a, GOLD = 0xffe3ad66, RED = 0xffff8d8d;

  /** A marker laid on the map, built when the data changes, never per frame. */
  private record Marker(Waypoints.Type type, int icon, boolean big, double x, double y, double z, int color, String label, String sub, int radius, int age) {}

  // what outlives the screen, so reopening within the grace period costs nothing
  private static MapTiles shared;
  private static int sharedDim = -1;
  private static boolean sharedFlat;
  private static AtlasConfig.Quality sharedQuality;
  private static long closedAt = Long.MIN_VALUE;
  private static final MapCamera[] LAST = new MapCamera[Atlas.DIMS];
  static final double[][] LAST_AT = new double[Atlas.DIMS][];

  /** Benchmark hooks of the capture client: frames drawn, and degrees the heading turns every frame (so every frame renders the relief anew). */
  static long frames;
  static float spin;

  final MapCamera cam;
  private MapStore store;
  private MapTiles tiles;
  private MapRenderer.Scene scene;
  private int dim;
  private boolean flat;
  private final List<Marker> markers = new ArrayList<>();
  private int markersFor = -1, markersDim = -1;
  private final float[] pt = new float[3];
  private final double[] hit = new double[3];
  private boolean hasHit;
  private double pressX, pressY;
  private int pressButton = -1;
  private boolean dragged;
  private int hover = -1;
  private int pact = 1;
  private long lastStamp;
  private int explored;

  MapScreen() {
    super(Component.literal(""));
    var mc = Minecraft.getInstance();
    this.dim = Atlas.dim(mc.level);
    if (dim == Atlas.HALL || dim >= Atlas.HALL) dim = Atlas.OVERWORLD;
    this.flat = AtlasConfig.quality() == AtlasConfig.Quality.LOW;
    this.cam = LAST[dim] != null ? LAST[dim] : fresh(mc);
    closedAt = Long.MIN_VALUE;
    if (NoctisClient.current != null && NoctisClient.current.path() > 0) pact = NoctisClient.current.path();
  }

  private MapCamera fresh(Minecraft mc) {
    var c = new MapCamera();
    c.x = mc.player.getX();
    c.z = mc.player.getZ();
    c.yaw = 0;
    c.pitch = 52;
    c.dist = 420;
    return c;
  }

  @Override
  protected void init() {
    attach();
  }

  /** What the last render drew, for the logs: draw calls, triangles, tiles culled. */
  String stats() {
    return String.format("renders %d, draw calls per render %.1f, triangles per render %.0f, tiles considered %d culled %d, %.2f ms per render on the CPU", scene.renders, scene.renders == 0 ? 0 : (double) scene.draws / scene.renders, (double) scene.triangles, scene.considered, scene.culled, scene.renders == 0 ? 0 : scene.drawNanos / 1e6 / scene.renders);
  }

  /** Switches between the relief and the flat map (the F key). */
  void flat(boolean on) {
    if (on == flat) return;
    flat = on;
    attach();
  }

  /** Points the screen at the tiles of the current tab and mode, reusing the ones still on the card. */
  private void attach() {
    var mc = Minecraft.getInstance();
    store = MapAtlas.store(Atlas.DIM_ID[dim]);
    var q = AtlasConfig.quality();
    cam.flat = flat;
    cam.touch();
    if (shared != null && sharedDim == dim && sharedFlat == flat && sharedQuality == q) tiles = shared;
    else {
      if (shared != null) shared.close();
      int cap = flat ? 420 : q == AtlasConfig.Quality.HIGH ? 380 : 260;
      tiles = shared = new MapTiles(store, flat, cap);
      sharedDim = dim;
      sharedFlat = flat;
      sharedQuality = q;
    }
    scene = new MapRenderer.Scene(cam, tiles, q);
    markersFor = -1;
    explored = (int) Math.min(Integer.MAX_VALUE, store.chunkCount());
  }

  @Override
  public boolean isPauseScreen() {
    return false;
  }

  @Override
  public boolean isInGameUi() {
    return true;
  }

  /** Whenever the screen goes away, however it was closed: remember the view and start the clock that frees the card. */
  @Override
  public void removed() {
    LAST[dim] = cam;
    var level = Minecraft.getInstance().level;
    closedAt = level == null ? 0 : level.getGameTime();
  }

  /** Called once a tick (AtlasMod): frees the card a few seconds after the map closed. Free when nothing was ever opened: a null check. */
  static void idle(long now) {
    if (shared == null || closedAt == Long.MIN_VALUE) return;
    if (now - closedAt >= MapTiles.GRACE_TICKS || now < closedAt) {
      shared.close();
      shared = null;
      sharedDim = -1;
      closedAt = Long.MIN_VALUE;
    }
  }

  static boolean resident() {
    return shared != null;
  }

  static MapTiles sharedTiles() {
    return shared;
  }

  // ------------------------------------------------------------------ markers

  private void rebuild() {
    markers.clear();
    var st = AtlasClient.state;
    for (var p : st.points()) {
      if (p.dim() != dim) continue;
      double y = p.y() >= 0 ? p.y() : groundAt(p.x(), p.z());
      boolean big = p.type() != Waypoints.Type.SITE;
      int color = p.color() != 0 ? p.color() : CompassHud.defaultColor(p.type());
      markers.add(new Marker(p.type(), p.icon(), big, p.x() + .5, y, p.z() + .5, color, p.label().getString(), p.sub().getString(), p.radius(), p.age()));
    }
    long[] keys = AtlasClient.siteKeys;
    byte[] owners = AtlasClient.siteOwner;
    for (int i = 0; i < keys.length; i++) {
      long k = keys[i];
      if (Atlas.packDim(k) != dim) continue;
      var place = Atlas.place(Atlas.packType(k));
      if (place == null) continue;
      int owner = i < owners.length ? owners[i] : 0;
      int color = CompassHud.ownerColor(owner);
      String sub = owner > 0 && owner <= Denizens.FACTIONS.length ? T.tr(Denizens.FACTIONS[owner - 1].name()).getString() : "";
      if (!place.elder().isEmpty()) {
        int line = Atlas.line(place.elder());
        if (line >= 0) color = 0xff000000 | Bloodline.LINES[line].hue();
        sub = TC.s("Seat of an Elder") + (sub.isEmpty() ? "" : "  -  " + sub);
      }
      markers.add(new Marker(Waypoints.Type.SITE, Atlas.icon(place.kind()), false, Atlas.packX(k) + .5, groundAt(Atlas.packX(k), Atlas.packZ(k)), Atlas.packZ(k) + .5, color, T.tr(place.name()).getString(), sub, 0, 0));
    }
    markersFor = AtlasClient.version;
    markersDim = dim;
  }

  private double groundAt(int x, int z) {
    int s = store.sample(Math.floorDiv(x, 2), Math.floorDiv(z, 2));
    return MapSample.known(s) ? MapSample.height(s) : 64;
  }

  // ------------------------------------------------------------------ drawing

  @Override
  public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
    // what the map does not know is a dusk-brown haze, darker toward the corners, like the clouds round the edge of an old map
    g.fillGradient(0, 0, width, height, 0xff231d17, 0xff120f0c);
  }

  /** The aged paper frame and the soft shadow inside it: drawn after the relief, before the markers. 8 fills and 4 gradients, no texture. */
  private void frame(GuiGraphicsExtractor g) {
    int sh = Math.max(18, Math.min(width, height) / 12);
    g.fillGradient(0, 0, width, sh, 0xc0120d0a, 0x00120d0a);
    g.fillGradient(0, height - sh, width, height, 0x00120d0a, 0xd0120d0a);
    // sides: a horizontal gradient is drawn as a few strips (fillGradient is vertical only)
    for (int i = 0; i < sh; i += 2) {
      int a = (int) (0xb0 * (1 - i / (float) sh));
      int c = a << 24 | 0x120d0a;
      g.fill(i, sh, i + 2, height - sh, c);
      g.fill(width - i - 2, sh, width - i, height - sh, c);
    }
    int paper = 0xffcdb98e, edge = 0xff7a6644, ink = 0xff3a2e1c;
    int b = 5;
    g.fill(0, 0, width, b, paper);
    g.fill(0, height - b, width, height, paper);
    g.fill(0, 0, b, height, paper);
    g.fill(width - b, 0, width, height, paper);
    g.fill(b, b, width - b, b + 1, edge);
    g.fill(b, height - b - 1, width - b, height - b, edge);
    g.fill(b, b, b + 1, height - b, edge);
    g.fill(width - b - 1, b, width - b, height - b, edge);
    g.fill(0, 0, width, 1, ink);
    g.fill(0, height - 1, width, height, ink);
    g.fill(0, 0, 1, height, ink);
    g.fill(width - 1, 0, width, height, ink);
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    var mc = Minecraft.getInstance();
    frames++;
    if (spin != 0) cam.yaw += spin;
    if (markersFor != AtlasClient.version || markersDim != dim) rebuild();
    cam.width = width;
    cam.height = height;
    cam.touch();
    boolean changed = tiles.pump();
    if (flat) drawFlat(g);
    else {
      long stamp = stamp();
      lastStamp = stamp;
      var area = new net.minecraft.client.gui.navigation.ScreenRectangle(0, 0, width, height);
      g.submitPictureInPictureRenderState(new MapRenderer.View(0, 0, width, height, area, scene, stamp));
    }
    frame(g);
    drawMarkers(g, mx, my);
    chrome(g, mx, my);
    if (changed) explored = (int) Math.min(Integer.MAX_VALUE, store.chunkCount());
  }

  /** What the relief picture depends on; when it is the same as the last frame the old picture is used again. */
  private long stamp() {
    long h = 17;
    h = h * 31 + Float.floatToIntBits(cam.yaw);
    h = h * 31 + Float.floatToIntBits(cam.pitch);
    h = h * 31 + Float.floatToIntBits(cam.dist);
    h = h * 31 + Double.doubleToLongBits(cam.x);
    h = h * 31 + Double.doubleToLongBits(cam.z);
    h = h * 31 + Double.doubleToLongBits(cam.ground);
    h = h * 31 + width * 7919L + height;
    h = h * 31 + tiles.version;
    h = h * 31 + (Minecraft.getInstance().getWindow().getGuiScale() * 13);
    return h;
  }

  private void drawFlat(GuiGraphicsExtractor g) {
    float s = height / (cam.dist * 1.2f);
    float h = (float) Math.toRadians(cam.yaw);
    var pose = g.pose();
    pose.pushMatrix();
    pose.translate(width / 2f, height / 2f);
    pose.rotate(-h);
    pose.scale(s, s);
    pose.translate((float) -cam.x, (float) -cam.z);
    int radius = Math.clamp((int) Math.ceil(cam.dist * 1.1 / MapMesh.TILE_BLOCKS) + 1, 2, 22);
    int ctx = Math.floorDiv((int) Math.floor(cam.x), MapMesh.TILE_BLOCKS), ctz = Math.floorDiv((int) Math.floor(cam.z), MapMesh.TILE_BLOCKS);
    double reach = (Math.hypot(width, height) / 2 / s) + MapMesh.TILE_BLOCKS;
    for (int ring = 0; ring <= radius; ring++)
      for (int dz = -ring; dz <= ring; dz++)
        for (int dx = -ring; dx <= ring; dx++) {
          if (Math.max(Math.abs(dx), Math.abs(dz)) != ring) continue;
          int tx = ctx + dx, tz = ctz + dz;
          double cx = tx * MapMesh.TILE_BLOCKS + 64 - cam.x, cz = tz * MapMesh.TILE_BLOCKS + 64 - cam.z;
          if (Math.hypot(cx, cz) > reach) continue;
          var tile = tiles.want(tx, tz, 1, ring * 10 + Math.abs(dx) + Math.abs(dz));
          if (tile != null && tile.tex != null)
            g.blit(RenderPipelines.GUI_TEXTURED, tile.texId, tx * MapMesh.TILE_BLOCKS, tz * MapMesh.TILE_BLOCKS, 0, 0, MapMesh.TILE_BLOCKS, MapMesh.TILE_BLOCKS, MapFlat.SIZE, MapFlat.SIZE, MapFlat.SIZE, MapFlat.SIZE);
        }
    pose.popMatrix();
  }

  private boolean at(Marker m, float[] out) {
    return cam.project(m.x, m.y * (flat ? 0 : MapMesh.EXAGGERATION) + (flat ? 0 : 2), m.z, out);
  }

  private void drawMarkers(GuiGraphicsExtractor g, int mx, int my) {
    var mc = Minecraft.getInstance();
    hover = -1;
    float best = 11f * 11f;
    // rings first, under the icons
    for (var m : markers) if (m.type() == Waypoints.Type.NEMESIS && m.radius() > 0) ring(g, m);
    for (int i = 0; i < markers.size(); i++) {
      var m = markers.get(i);
      if (!at(m, pt)) continue;
      float dx = pt[0] - mx, dy = pt[1] - my, d2 = dx * dx + dy * dy;
      if (d2 < best) {
        best = d2;
        hover = i;
      }
    }
    for (int i = 0; i < markers.size(); i++) {
      var m = markers.get(i);
      if (!at(m, pt)) continue;
      int a = m.type() == Waypoints.Type.NEMESIS ? Math.max(90, 255 - m.age() * 12) : 255;
      icon(g, m.big(), m.icon(), Math.round(pt[0]), Math.round(pt[1]), CompassMath.withAlpha(m.color(), i == hover ? 255 : a), i == hover);
    }
    labels(g);
    // the player
    if (dim == Atlas.dim(mc.level) && cam.project(mc.player.getX(), (flat ? 0 : (mc.player.getY() * MapMesh.EXAGGERATION)), mc.player.getZ(), pt)) {
      var pose = g.pose();
      pose.pushMatrix();
      pose.translate(Math.round(pt[0]), Math.round(pt[1]));
      pose.rotate((float) Math.toRadians(mc.player.getYRot() + 180f - cam.yaw));
      g.blit(RenderPipelines.GUI_TEXTURED, CompassHud.BIG, -CompassHud.CB / 2, -CompassHud.CB / 2, Atlas.I_PLAYER * CompassHud.CB, 0, CompassHud.CB, CompassHud.CB, CompassHud.SHEET_B, CompassHud.CB, 0xfff0e8d8);
      pose.popMatrix();
    }
  }

  /** Rectangles of the labels already placed this frame (x0, y0, x1, y1), so two names never overprint. */
  private final int[] taken = new int[4 * 40];

  /**
   * Names beside the places, like the map of Skyrim: the nearest ones to the camera target first, at most 14, none over another, none when the
   * view is too far out to read them. The text is the string the marker already holds, nothing is built here.
   */
  private void labels(GuiGraphicsExtractor g) {
    if (cam.dist > (flat ? 1500 : 1000) || markers.isEmpty()) return;
    int n = 0, shown = 0;
    // markers are few (a few dozen); the order of the list is places first, so a quick pass in list order with the collision test is enough
    for (int i = 0; i < markers.size() && shown < 14; i++) {
      var m = markers.get(i);
      if (m.label().isEmpty()) continue;
      if (!at(m, pt)) continue;
      int w = font.width(m.label()), x = Math.round(pt[0]) + (m.big() ? 9 : 7), y = Math.round(pt[1]) - 4;
      if (x < 6 || y < 28 || x + w > width - 6 || y > height - 22) continue;
      boolean clash = false;
      for (int k = 0; k < n; k += 4) if (x < taken[k + 2] && x + w > taken[k] && y < taken[k + 3] && y + 9 > taken[k + 1]) clash = true;
      if (clash) continue;
      if (n + 4 <= taken.length) {
        taken[n++] = x - 1;
        taken[n++] = y - 1;
        taken[n++] = x + w + 1;
        taken[n++] = y + 10;
      }
      g.text(font, m.label(), x, y, 0xfff4e8cc, true);
      shown++;
    }
  }

  private void ring(GuiGraphicsExtractor g, Marker m) {
    int a = Math.max(60, 190 - m.age() * 8);
    int c = CompassMath.withAlpha(m.color(), a);
    int n = 96;
    float px = 0, pz = 0;
    double ry = flat ? 0 : (m.y() + 1) * MapMesh.EXAGGERATION; // the ring lies flat at the height of the marker, like a disc on the map
    for (int k = 0; k <= n; k++) {
      double t = k * Math.PI * 2 / n;
      double x = m.x() + Math.cos(t) * m.radius(), z = m.z() + Math.sin(t) * m.radius();
      if (!cam.project(x, ry, z, pt)) {
        px = pz = 0;
        continue;
      }
      // dashes: every other pair of points is joined, in steps of a pixel along the segment
      if (px != 0 && (k & 3) < 2) {
        int steps = Math.max(1, (int) Math.min(40, Math.hypot(pt[0] - px, pt[1] - pz)));
        for (int i = 0; i <= steps; i++) {
          int x0 = Math.round(px + (pt[0] - px) * i / steps), y0 = Math.round(pz + (pt[1] - pz) * i / steps);
          g.fill(x0, y0, x0 + 2, y0 + 2, c);
        }
      }
      px = pt[0];
      pz = pt[1];
    }
  }

  private void icon(GuiGraphicsExtractor g, boolean big, int ic, int cx, int cy, int tint, boolean lit) {
    int cell = big ? CompassHud.CB : CompassHud.CS;
    int x = cx - cell / 2, y = cy - cell / 2;
    if (lit) g.fill(x - 2, y - 2, x + cell + 2, y + cell + 2, 0x60ffffff);
    g.blit(RenderPipelines.GUI_TEXTURED, big ? CompassHud.BIG : CompassHud.SMALL, x, y, ic * cell, 0, cell, cell, big ? CompassHud.SHEET_B : CompassHud.SHEET_S, cell, tint);
  }

  private void chrome(GuiGraphicsExtractor g, int mx, int my) {
    var mc = Minecraft.getInstance();
    // the tabs along the top
    int tw = 78, gap = 3, total = TABS.length * tw + (TABS.length - 1) * gap, x0 = (width - total) / 2;
    for (int i = 0; i < TABS.length; i++) {
      int x = x0 + i * (tw + gap);
      boolean over = mx >= x && mx < x + tw && my >= 6 && my < 24;
      boolean on = TABS[i] == dim;
      UiKit.panel(g, pact, on ? 1 : over ? 0 : 2, x, 6, tw, 18);
      g.centeredText(font, Component.literal(UiKit.fit(font, T.tr(Atlas.DIM_NAME[TABS[i]]).getString(), tw - 8)), x + tw / 2, 11, on || over ? 0xffffe5b4 : MUTED);
    }
    if (explored == 0) g.centeredText(font, TC.s("Nothing explored here yet."), width / 2, height / 2 - 4, MUTED);
    // the cursor's place
    hasHit = false;
    if (!flat && cam.pick(mx, my, store::sample, hit)) hasHit = true;
    else if (flat) {
      float s = height / (cam.dist * 1.2f);
      double h = Math.toRadians(cam.yaw), X = (mx - width / 2.0) / s, Y = (my - height / 2.0) / s;
      // inverse of the flat transform: world offset = R(h)^-1 * screen offset
      hit[0] = cam.x + X * Math.cos(h) - Y * Math.sin(h);
      hit[2] = cam.z + X * Math.sin(h) + Y * Math.cos(h);
      hasHit = true;
    }
    String coords = hasHit ? "X " + (int) Math.floor(hit[0]) + "  Z " + (int) Math.floor(hit[2]) : "";
    g.text(font, coords, width - 8 - font.width(coords), height - 14, MUTED, true);
    String hint = TC.s("Drag: turn   Right-drag: move   Wheel: zoom   T: top view   F: flat map   Click: waypoint   C: clear   R: recentre");
    var rows = font.split(Component.literal(hint), width - 16 - font.width(coords) - 8);
    int y = height - 6 - rows.size() * 10;
    for (var r : rows) {
      g.text(font, r, 8, y, MUTED, true);
      y += 10;
    }
    // the tooltip of the marker under the cursor
    if (hover >= 0 && hover < markers.size()) {
      var m = markers.get(hover);
      int w = Math.max(font.width(m.label()), font.width(m.sub())) + 12;
      int h = m.sub().isEmpty() ? 18 : 29;
      int tx = Math.min(width - w - 4, mx + 12), ty = Math.min(height - h - 4, my + 10);
      UiKit.panel(g, pact, 0, tx, ty, w, h);
      g.text(font, m.label(), tx + 6, ty + 5, 0xffffe5b4, false);
      if (!m.sub().isEmpty()) g.text(font, m.sub(), tx + 6, ty + 17, MUTED, false);
    }
    if (flat) g.text(font, TC.s("Flat map"), 8, 30, MUTED, true);
  }

  // ------------------------------------------------------------------ input

  @Override
  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    double mx = event.x(), my = event.y();
    int tw = 78, gap = 3, total = TABS.length * tw + (TABS.length - 1) * gap, x0 = (width - total) / 2;
    if (event.button() == 0 && my >= 6 && my < 24)
      for (int i = 0; i < TABS.length; i++) {
        int x = x0 + i * (tw + gap);
        if (mx >= x && mx < x + tw) {
          switchTo(TABS[i]);
          return true;
        }
      }
    pressX = mx;
    pressY = my;
    pressButton = event.button();
    dragged = false;
    return true;
  }

  private void switchTo(int d) {
    if (d == dim) return;
    LAST[dim] = cam;
    dim = d;
    var saved = LAST[dim];
    if (saved != null) {
      cam.x = saved.x;
      cam.z = saved.z;
      cam.yaw = saved.yaw;
      cam.pitch = saved.pitch;
      cam.dist = saved.dist;
    } else {
      var at = LAST_AT[dim];
      cam.x = at == null ? 0 : at[0];
      cam.z = at == null ? 0 : at[1];
    }
    attach();
    DialogueClient.sound("journal.ink", .3f, 1.2f);
  }

  @Override
  public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
    if (pressButton < 0) return true;
    if (!dragged && Math.hypot(event.x() - pressX, event.y() - pressY) < 4) return true;
    dragged = true;
    if (pressButton == 0) {
      cam.yaw += (float) dx * 0.35f;
      if (!flat) cam.pitch = Math.clamp(cam.pitch + (float) dy * 0.25f, MapCamera.MIN_PITCH, MapCamera.MAX_PITCH);
      cam.touch();
    } else {
      cam.pan((float) dx, (float) dy);
    }
    return true;
  }

  @Override
  public boolean mouseReleased(MouseButtonEvent event) {
    if (event.button() == pressButton && !dragged && pressButton == 0) click(event.x(), event.y());
    pressButton = -1;
    return true;
  }

  private void click(double mx, double my) {
    if (hover >= 0 && hover < markers.size() && markers.get(hover).type() == Waypoints.Type.CUSTOM) {
      AtlasClient.ask(new AtlasNet.Act(AtlasNet.Act.CLEAR, "", dim, 0, 0));
      return;
    }
    if (hasHit) {
      AtlasClient.ask(new AtlasNet.Act(AtlasNet.Act.WAYPOINT, "", dim, (int) Math.floor(hit[0]), (int) Math.floor(hit[2])));
      DialogueClient.sound("journal.ink", .4f, 1.4f);
    }
  }

  @Override
  public boolean mouseScrolled(double mx, double my, double sx, double sy) {
    cam.dist = Math.clamp(cam.dist * (float) Math.pow(0.88, sy), MapCamera.MIN_DIST, MapCamera.MAX_DIST);
    cam.touch();
    return true;
  }

  @Override
  public boolean keyPressed(KeyEvent e) {
    int k = e.key();
    if (k == 256 || AtlasMod.MAP.matches(e)) {
      onClose();
      return true;
    }
    float step = cam.dist * 0.04f;
    switch (k) {
      case 84 -> { // T
        cam.pitch = cam.pitch > 80 ? 52 : 90;
        cam.touch();
      }
      case 70 -> { // F
        flat = !flat;
        attach();
      }
      case 82 -> { // R
        var p = Minecraft.getInstance().player;
        if (dim == Atlas.dim(Minecraft.getInstance().level)) {
          cam.x = p.getX();
          cam.z = p.getZ();
          cam.touch();
        }
      }
      case 67 -> { // C
        AtlasClient.ask(new AtlasNet.Act(AtlasNet.Act.CLEAR, "", dim, 0, 0));
      }
      case 87, 265 -> cam.pan(0, step * 6); // W, up
      case 83, 264 -> cam.pan(0, -step * 6);
      case 65, 263 -> cam.pan(step * 6, 0);
      case 68, 262 -> cam.pan(-step * 6, 0);
      case 81 -> { // Q
        cam.yaw -= 8;
        cam.touch();
      }
      case 69 -> { // E
        cam.yaw += 8;
        cam.touch();
      }
      case 61, 334 -> mouseScrolled(0, 0, 0, 1);
      case 45, 333 -> mouseScrolled(0, 0, 0, -1);
      default -> {
        if (k >= 49 && k <= 53) switchTo(TABS[k - 49]);
        else return super.keyPressed(e);
      }
    }
    return true;
  }
}
