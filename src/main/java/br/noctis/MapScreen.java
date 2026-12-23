package br.noctis;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.CharacterEvent;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;

/**
 * The world map (docs/ATLAS.md sections 4, 7 and 8): the terrain the player has seen as a relief of blocks that can be turned, tilted and zoomed with
 * a little inertia, with the places found, the quests, the Nemeses met and the player's own waypoints laid on it. The relief is one
 * picture-in-picture pass ({@link MapRenderer}); this class is the camera, the markers (projected on the CPU), the chrome (tabs, a side panel with
 * the quest list, the filters, the waypoints and the legend, the controls, the scale, the hints) and the two pop-ups (the context menu and the waypoint
 * editor). The chrome is immediate mode: every frame registers the rectangles that can be clicked, so a layout change can never leave a dead button.
 * LOW quality or the F key draws the flat map instead: one small picture per tile, no 3D at all.
 */
final class MapScreen extends Screen {
  static final int[] TABS = {Atlas.OVERWORLD, Atlas.LIMIAR, Atlas.NETHER, Atlas.END, Atlas.GEHENA};
  private static final int INK = MapUi.INK, MUTED = MapUi.MUTED, GOLD = MapUi.GOLD, DIM = MapUi.DIM;
  static final int P_QUESTS = 0, P_FILTERS = 1, P_MARKS = 2, P_LEGEND = 3;

  /** A marker laid on the map, built when the data or the filters change, never per frame. {@code ref} is a place type or a waypoint id; {@code id} a quest or Nemesis id. */
  private record Marker(Waypoints.Type type, int icon, boolean big, double x, double y, double z, int dim, int color, String label, String sub, int radius, int age, int ref, String id, boolean followed, boolean shown, int owner, MiniPlace.Placed mini) {}

  /** A rectangle that answers clicks: the left action, the right action, and the line a tooltip shows when the mouse rests on it. */
  private record Hit(int x, int y, int w, int h, Runnable left, Runnable right, String tip) {
    boolean at(double mx, double my) {
      return mx >= x && mx < x + w && my >= y && my < y + h;
    }
  }

  private record Item(String label, int glyph, int color, Runnable run) {}

  // what outlives the screen, so reopening within the grace period costs nothing
  private static MapTiles shared;
  private static VoxelTiles sharedVoxels;
  private VoxelTiles voxels;
  /** True when this map draws the real blocks (the 3D map with the setting on). */
  private boolean real;
  private static int sharedDim = -1;
  private static boolean sharedFlat;
  private static AtlasConfig.Quality sharedQuality;
  private static long closedAt = Long.MIN_VALUE;
  private static final MapCamera[] LAST = new MapCamera[Atlas.DIMS];
  static final double[][] LAST_AT = new double[Atlas.DIMS][];
  private static int panelTabMemory = Integer.MIN_VALUE;

  /** Benchmark hooks of the capture client: frames drawn, and degrees the heading turns every frame (so every frame renders the relief anew). */
  static long frames;
  static float spin;

  final MapCamera cam;
  private MapStore store;
  private MapTiles tiles;
  private MapRenderer.Scene scene;
  private int dim;
  private boolean flat;
  private long bits;
  private final List<Marker> markers = new ArrayList<>();
  /** The structure models of the markers that are on the map, and the number of the list (the picture is drawn again when it changes). */
  private MiniPlace.Layer minis = MiniPlace.Layer.EMPTY;
  private int miniVersion;
  /** Every live quest that has a place, in any world and whatever the filters say: the quest list and its menu read it. */
  private final Map<String, Marker> questAt = new HashMap<>();
  private int markersFor = -1, markersDim = -1;
  private long markersBits;
  private String markersQuery = "";
  private final float[] pt = new float[3], pt2 = new float[3];
  private final double[] hit = new double[3];
  private boolean hasHit;
  private double pressX, pressY;
  private int pressButton = -1;
  private boolean dragged;
  private int hover = -1;
  private int pact = 1;
  private int explored;
  // ---- the camera's inertia and flights
  private float vYaw, vPitch, vPanX, vPanY, distTarget;
  private double goX, goZ;
  private boolean going;
  private long lastNanos;
  // ---- the chrome
  private int panelTab;
  private final float[] scroll = new float[4];
  private final int[] scrollMax = new int[4];
  private int px, py, pw, ph;
  private EditBox search, nameBox;
  private final List<Hit> hits = new ArrayList<>();
  private final List<Hit> modal = new ArrayList<>();
  private String tip = "";
  private List<Item> menu;
  private int menuX, menuY, menuW;
  private boolean editing;
  private int editId, editDim, editX, editY, editZ, editColor, editIcon;
  private boolean hints;
  /** The overlay with every shortcut (H or F1): the hint line is one short line and the full list lives here. */
  private boolean help;
  private float helpScroll;
  private Marks.Mark editMark;
  private long toastUntil;
  private String toast = "";
  private int lastMx, lastMy;

  MapScreen() {
    super(Component.literal(""));
    var mc = Minecraft.getInstance();
    VoxelAtlas.refresh(mc);
    this.dim = Atlas.dim(mc.level);
    if (dim == Atlas.HALL || dim >= Atlas.HALL) dim = Atlas.OVERWORLD;
    this.flat = AtlasConfig.quality() == AtlasConfig.Quality.LOW;
    this.cam = LAST[dim] != null ? LAST[dim] : fresh(mc);
    this.distTarget = cam.dist;
    closedAt = Long.MIN_VALUE;
    this.bits = AtlasConfig.filters();
    this.hints = AtlasConfig.hints();
    this.panelTab = panelTabMemory != Integer.MIN_VALUE ? panelTabMemory : AtlasConfig.panel() ? P_QUESTS : -1;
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
    String q = search == null ? "" : search.getValue();
    search = new EditBox(font, 0, 0, 110, 14, Component.literal(TC.s("Search places and quests")));
    search.setBordered(false);
    search.setMaxLength(32);
    search.setHint(Component.literal(TC.s("Search")).withStyle(EditBox.SEARCH_HINT_STYLE));
    search.setValue(q);
    addRenderableWidget(search);
    String n = nameBox == null ? "" : nameBox.getValue();
    nameBox = new EditBox(font, 0, 0, 120, 14, Component.literal(TC.s("Name")));
    nameBox.setMaxLength(Marks.NAME);
    nameBox.setHint(Component.literal(TC.s("Name")).withStyle(EditBox.SEARCH_HINT_STYLE));
    nameBox.setValue(n);
    nameBox.setVisible(false);
    addRenderableWidget(nameBox);
    attach();
  }

  /** The structure models of the last render, for the logs and the benchmark: placed, drawn (whole and one block), skipped by size, culled by the screen, waiting for a mesh, triangles, and what the cache holds. */
  String miniStats() {
    var st = scene.minis;
    var c = tiles.minis;
    return String.format("models placed %d, drawn %d (whole %d, coarse %d, one block %d), too small %d, off screen %d, waiting %d, %d triangles, %d draw calls; cache %d meshes, %d KB on the card, %d built in %.1f ms", st.placed, st.drawn, st.full, st.coarse, st.block, st.skipped, st.culled, st.pending, st.triangles, st.draws, c.count(), c.gpuBytes() / 1024, c.builds, c.buildNanos / 1e6);
  }

  /** Closes the tiles the screens share, as leaving the map for five seconds does (the preview, between benchmark runs). */
  static void forget() {
    closedAt = 0;
    idle(Long.MAX_VALUE);
  }

  /** Throws away the tiles on the card, so that they are meshed and uploaded again (the preview's comparison of the two vertex paths). */
  void dropVoxels() {
    if (voxels != null) voxels.drop();
  }

  /** What the last render drew, for the logs: draw calls, triangles, tiles culled. */
  String stats() {
    if (voxels != null) return String.format("renders %d, draw calls per render %.1f, triangles of the last render %d, %.2f ms per render on the CPU; %s", scene.renders, scene.renders == 0 ? 0 : (double) scene.draws / scene.renders, scene.triangles, scene.renders == 0 ? 0 : scene.drawNanos / 1e6 / scene.renders, voxels.stats());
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
    store = MapAtlas.store(Atlas.DIM_ID[dim]);
    var q = AtlasConfig.quality();
    cam.flat = flat;
    cam.touch();
    if (shared != null && sharedDim == dim && sharedFlat == flat && sharedQuality == q) tiles = shared;
    else {
      if (shared != null) shared.close();
      int cap = flat ? 420 : q == AtlasConfig.Quality.HIGH ? 380 : 260;
      tiles = shared = new MapTiles(store, flat, cap, dim == Atlas.OVERWORLD ? 158 : Integer.MAX_VALUE);
      sharedDim = dim;
      sharedFlat = flat;
      sharedQuality = q;
    }
    real = !flat && AtlasConfig.voxels();
    cam.ex = real ? 1f : MapMesh.EXAGGERATION;
    cam.touch();
    var vs = real ? VoxelAtlas.store(Atlas.DIM_ID[dim]) : null;
    if (sharedVoxels != null && sharedVoxels.store != vs) {
      sharedVoxels.close();
      sharedVoxels = null;
    }
    if (real && sharedVoxels == null) sharedVoxels = new VoxelTiles(vs, (q == AtlasConfig.Quality.HIGH ? 320L : 160L) << 20);
    voxels = sharedVoxels;
    scene = new MapRenderer.Scene(cam, tiles, q);
    scene.voxels = voxels;
    if (real) cam.ground = targetGround(cam.ground);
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

  /** Whenever the screen goes away, however it was closed: remember the view and the panel and start the clock that frees the card. */
  @Override
  public void removed() {
    LAST[dim] = cam;
    panelTabMemory = panelTab;
    AtlasConfig.panel(panelTab >= 0);
    var level = Minecraft.getInstance().level;
    closedAt = level == null ? 0 : level.getGameTime();
  }

  /** Called once a tick (AtlasMod): frees the card a few seconds after the map closed. Free when nothing was ever opened: a null check. */
  static void idle(long now) {
    if (shared == null || closedAt == Long.MIN_VALUE) return;
    // a map that replaced another one (or was opened again) keeps the card, whatever order the screens were swapped in
    if (now != Long.MAX_VALUE && Minecraft.getInstance().screen instanceof MapScreen) return;
    if (now - closedAt >= MapTiles.GRACE_TICKS || now < closedAt) {
      shared.close();
      shared = null;
      if (sharedVoxels != null) sharedVoxels.close();
      sharedVoxels = null;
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

  // ---- hooks for the capture client and the tests: the screen put in a state without a mouse
  void showPanel(int p) {
    panelTab = p;
  }

  void showEditor(int id) {
    var m = Marks.find(AtlasClient.marks, id);
    if (m != null) openEditor(id, m.dim(), m.x(), m.y(), m.z());
    else openEditor(0, dim, (int) cam.x, (int) groundAt((int) cam.x, (int) cam.z), (int) cam.z);
  }

  void showMenu(int id, int x, int y) {
    var m = Marks.find(AtlasClient.marks, id);
    if (m != null) openMarkMenu(m, x, y);
  }

  /** Opens or closes the overlay with every key (the capture scene). */
  void helpOn(boolean on) {
    help = on;
    helpScroll = 0;
  }

  void query(String q) {
    search.setValue(q);
  }

  void bits(long b) {
    setBits(b);
  }

  /** Sets the zoom at once and as the target (the capture scene: the smooth zoom would pull a distance written to the camera back). */
  void zoom(float dist) {
    distTarget = Math.clamp(dist, MapCamera.MIN_DIST, MapCamera.MAX_DIST);
    cam.dist = distTarget;
    cam.touch();
  }

  void scrollTo(int tab, int y) {
    scroll[tab] = y;
  }

  private void setBits(long b) {
    bits = b;
    AtlasConfig.filters(b);
    markersFor = -1;
  }

  private void toast(String s) {
    toast = s;
    toastUntil = System.nanoTime() + 2_500_000_000L;
  }

  // ------------------------------------------------------------------ markers

  /** The label of a waypoint as the player reads it: the name, or "Waypoint N" in their language, or "Where you fell" for the automatic one. */
  static String label(Marks.Mark m) {
    if (m.auto()) return TC.s("Where you fell");
    return m.name().isEmpty() ? TC.s("Waypoint %s", m.id()) : m.name();
  }

  private void rebuild() {
    markers.clear();
    questAt.clear();
    var st = AtlasClient.state;
    String query = search == null ? "" : search.getValue();
    markersQuery = query;
    markersBits = bits;
    for (var p : st.points()) {
      double y = p.y() >= 0 ? p.y() : p.dim() == dim ? groundAt(p.x(), p.z()) : 64;
      boolean big = p.type() != Waypoints.Type.SITE;
      int color = p.color() != 0 ? p.color() : CompassHud.defaultColor(p.type());
      boolean followed = p.type() == Waypoints.Type.QUEST && st.follows().contains(p.id());
      var m = new Marker(p.type(), p.type() == Waypoints.Type.QUEST && p.icon() == Atlas.I_QUEST && !followed ? Atlas.I_QUEST_OFF : p.icon(), big, p.x() + .5, y, p.z() + .5, p.dim(), color, p.label().getString(), p.sub().getString(), p.radius(), p.age(), 0, p.id(), followed, true, p.owner() + 1, null);
      if (p.type() == Waypoints.Type.QUEST) questAt.put(p.id(), m);
      if (p.dim() != dim) continue;
      if (p.type() == Waypoints.Type.QUEST) {
        if (!AtlasFilter.quest(bits, followed)) continue;
      } else if (p.type() == Waypoints.Type.NEMESIS) {
        if (!AtlasFilter.nemesis(bits)) continue;
      } else if (p.type() == Waypoints.Type.BED && !AtlasFilter.personal(bits)) continue;
      if (keep(m, query)) markers.add(m);
    }
    var lib = MapMinis.library();
    boolean models = MiniPick.active(bits, flat, AtlasConfig.quality(), lib.size() > 0);
    var placed = new ArrayList<MiniPlace.Placed>();
    for (var site : AtlasClient.places().sites()) {
      if (site.dim() != dim) continue;
      var place = site.place();
      int owner = site.owner();
      if (!AtlasFilter.site(bits, place, owner)) continue;
      int color = owner > 0 ? CompassHud.ownerColor(owner) : site.hue() != 0 ? site.hue() : CompassHud.ownerColor(0);
      var sub = new StringBuilder(site.noun().getString());
      if (owner > 0 && owner <= Denizens.FACTIONS.length) sub.append(sub.isEmpty() ? "" : "  -  ").append(T.tr(Denizens.FACTIONS[owner - 1].name()).getString());
      if (!place.elder().isEmpty()) {
        int line = Atlas.line(place.elder());
        if (line >= 0) color = 0xff000000 | Bloodline.LINES[line].hue();
        sub.insert(0, TC.s("Seat of an Elder") + (sub.isEmpty() ? "" : "  -  "));
      }
      var model = models ? MiniPlace.place(lib, site, store::sample) : null;
      var m = new Marker(Waypoints.Type.SITE, Atlas.mapIconFor(place, AtlasFilter.realmOf(owner)), false, site.x() + .5, groundAt(site.x(), site.z()), site.z() + .5, dim, color, site.name().getString(), sub.toString(), 0, 0, AtlasPlaces.rank(place), "", false, true, owner, model);
      if (keep(m, query)) {
        markers.add(m);
        if (model != null) placed.add(model);
      }
    }
    for (var mk : AtlasClient.marks) {
      if (mk.dim() != dim) continue;
      boolean visible = AtlasFilter.mark(bits, mk) || mk.auto() && mk.shown() && AtlasFilter.personal(bits);
      if (!visible) continue;
      double y = mk.y() > -2048 ? mk.y() : groundAt(mk.x(), mk.z());
      var m = new Marker(Waypoints.Type.MARK, mk.cell(), true, mk.x() + .5, y, mk.z() + .5, dim, mk.argb(), label(mk), "", 0, 0, mk.id(), "", false, mk.shown(), 0, null);
      if (keep(m, query)) markers.add(m);
    }
    minis = placed.isEmpty() ? MiniPlace.Layer.EMPTY : new MiniPlace.Layer(placed, ++miniVersion);
    scene.layer = minis;
    markersFor = AtlasClient.rev();
    markersDim = dim;
  }

  /** The search box and the "explored ground only" switch. */
  private boolean keep(Marker m, String query) {
    if (!AtlasFilter.name(query, m.label() + " " + m.sub())) return false;
    return !AtlasFilter.on(bits, AtlasFilter.EXPLORED_ONLY) || MapSample.known(store.sample(Math.floorDiv((int) m.x(), 2), Math.floorDiv((int) m.z(), 2)));
  }

  private double groundAt(int x, int z) {
    if (voxels != null) {
      int top = voxels.store.top(x, z);
      if (top != Integer.MIN_VALUE) return top;
    }
    int s = store.sample(Math.floorDiv(x, 2), Math.floorDiv(z, 2));
    return MapSample.known(s) ? MapSample.height(s) : 64;
  }

  /** The height of a lattice cell as the flat samples pack it, from the real blocks when there are any: what the mouse ray and the model bases read. */
  private int heightSample(int lx, int lz) {
    if (voxels != null) {
      int top = voxels.store.top(lx * MapSample.STEP, lz * MapSample.STEP);
      if (top != Integer.MIN_VALUE) return MapSample.pack(top, 1, false, 0, false);
    }
    return store.sample(lx, lz);
  }

  /** The height the camera looks at over the real world: the middle one of five columns round the target (so a tower does not lift the view), raised when a hill stands between the eye and it. */
  private double targetGround(double fallback) {
    int[] h = new int[5];
    int n = 0;
    for (int[] d : new int[][] {{0, 0}, {24, 0}, {-24, 0}, {0, 24}, {0, -24}}) {
      int s = heightSample(Math.floorDiv((int) cam.x + d[0], MapSample.STEP), Math.floorDiv((int) cam.z + d[1], MapSample.STEP));
      if (MapSample.known(s)) h[n++] = MapSample.height(s);
    }
    if (n == 0) return fallback;
    java.util.Arrays.sort(h, 0, n);
    double ground = h[n / 2];
    // the eye and its line to the target stay above the land, so a low view behind a hill does not look from inside it
    double yr = Math.toRadians(cam.yaw), pr = Math.toRadians(cam.pitch), horiz = Math.cos(pr) * cam.dist, up = Math.sin(pr) * cam.dist;
    for (double f = 0.4; f <= 1.01; f += 0.15) {
      int x = (int) (cam.x - Math.sin(yr) * horiz * f), z = (int) (cam.z + Math.cos(yr) * horiz * f);
      int s = heightSample(Math.floorDiv(x, MapSample.STEP), Math.floorDiv(z, MapSample.STEP));
      if (MapSample.known(s)) ground = Math.max(ground, MapSample.height(s) + 10 - up * f);
    }
    return ground;
  }

  // ------------------------------------------------------------------ drawing

  @Override
  public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
    // what the map does not know is a dusk-brown haze, darker toward the corners, like the clouds round the edge of an old map
    g.fillGradient(0, 0, width, height, 0xff231d17, 0xff120f0c);
  }

  /** The frame and the soft shadow inside it: drawn after the relief, before the markers. */
  private void frame(GuiGraphicsExtractor g) {
    int sh = Math.max(18, Math.min(width, height) / 12);
    g.fillGradient(0, 0, width, sh, 0xc0120d0a, 0x00120d0a);
    g.fillGradient(0, height - sh, width, height, 0x00120d0a, 0xd0120d0a);
    for (int i = 0; i < sh; i += 2) {
      int a = (int) (0xb0 * (1 - i / (float) sh));
      int c = a << 24 | 0x120d0a;
      g.fill(i, sh, i + 2, height - sh, c);
      g.fill(width - i - 2, sh, width - i, height - sh, c);
    }
    var s = MapUi.skin();
    // the frame of the kit, quiet: outline, one brass rule, outline
    rim(g, 0, s.outline());
    rim(g, 1, s.dark());
    rim(g, 2, s.metalDark());
    rim(g, 3, s.outline());
    for (int[] c : new int[][] {{1, 1}, {width - 6, 1}, {1, height - 6}, {width - 6, height - 6}}) {
      g.fill(c[0], c[1], c[0] + 5, c[1] + 5, s.outline());
      g.fill(c[0] + 1, c[1] + 1, c[0] + 4, c[1] + 4, s.metal());
      g.fill(c[0] + 2, c[1] + 2, c[0] + 3, c[1] + 3, s.metalLight());
    }
  }

  private void rim(GuiGraphicsExtractor g, int i, int c) {
    g.fill(i, i, width - i, i + 1, c);
    g.fill(i, height - i - 1, width - i, height - i, c);
    g.fill(i, i, i + 1, height - i, c);
    g.fill(width - i - 1, i, width - i, height - i, c);
  }

  /** Drifting bands of haze over the unknown: the fog layer. A few gradients, no texture. */
  private void fog(GuiGraphicsExtractor g) {
    double t = System.nanoTime() / 1e9;
    for (int i = 0; i < 4; i++) {
      float ph = (float) ((i * 0.27 + t * 0.012) % 1.0);
      int y = (int) (ph * (height + 80)) - 80;
      g.fillGradient(0, y, width, y + 40, 0x00201a14, 0x14201a14);
      g.fillGradient(0, y + 40, width, y + 80, 0x14201a14, 0x00201a14);
    }
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    frames++;
    long now = System.nanoTime();
    float dt = lastNanos == 0 ? 0.016f : Math.min(0.1f, (now - lastNanos) / 1e9f);
    lastNanos = now;
    animate(dt);
    if (spin != 0) cam.yaw += spin;
    if (markersFor != AtlasClient.rev() || markersDim != dim || markersBits != bits || !markersQuery.equals(search.getValue())) rebuild();
    cam.width = width;
    cam.height = height;
    cam.touch();
    boolean changed = tiles.pump();
    if (voxels != null) changed |= voxels.pump();
    if (!AtlasFilter.on(bits, AtlasFilter.TERRAIN)) {
      // no terrain: the haze alone, so the markers and the grid stand on their own
    } else if (flat) drawFlat(g);
    else {
      selectMinis();
      long stamp = stamp();
      var area = new net.minecraft.client.gui.navigation.ScreenRectangle(0, 0, width, height);
      g.submitPictureInPictureRenderState(new MapRenderer.View(0, 0, width, height, area, scene, stamp));
    }
    if (AtlasFilter.on(bits, AtlasFilter.FOG)) fog(g);
    frame(g);
    if (AtlasFilter.on(bits, AtlasFilter.GRID)) grid(g);
    hits.clear();
    modal.clear();
    tip = "";
    boolean blocked = menu != null || editing;
    int cx = blocked ? -1000 : mx, cy = blocked ? -1000 : my;
    drawMarkers(g, cx, cy);
    chrome(g, cx, cy);
    if (!blocked) {
      for (int i = hits.size() - 1; i >= 0; i--) {
        var h = hits.get(i);
        if (h.at(mx, my) && !h.tip().isEmpty()) {
          tip = h.tip();
          break;
        }
      }
      if (tip.isEmpty() && hover >= 0 && hover < markers.size() && !onChrome(mx, my)) tipFor(markers.get(hover));
      if (!tip.isEmpty()) hoverTip(g, mx, my);
    }
    if (menu != null) drawMenu(g, mx, my);
    if (editing) drawEditor(g, mx, my);
    toastLine(g);
    if (help) helpOverlay(g);
    super.extractRenderState(g, mx, my, delta);
    if (changed) explored = (int) Math.min(Integer.MAX_VALUE, store.chunkCount());
  }

  /** Whether the mouse is over a piece of the chrome that is not the bare map. */
  private boolean onChrome(int mx, int my) {
    for (int i = hits.size() - 1; i >= 0; i--) if (hits.get(i).at(mx, my)) return true;
    return false;
  }

  /**
   * Picks the structure models of this frame: each placed model gets its level of detail from its size on the screen, the nearest ones up to the cap of the quality
   * are kept (see {@link MiniPick}). With the switch off, the flat map or the lowest quality this is one test. No allocation: the arrays belong to the layer.
   */
  private void selectMinis() {
    var layer = minis;
    scene.layer = layer;
    layer.pickN = 0;
    var st = scene.minis;
    st.placed = layer.n;
    if (layer.n == 0 || !MiniPick.active(bits, flat, AtlasConfig.quality(), true)) {
      for (int i = 0; i < layer.n; i++) layer.items[i].lod = MiniPick.SKIP;
      return;
    }
    var eye = cam.eye();
    float ex = cam.ex;
    st.skipped = st.culled = 0;
    for (int i = 0; i < layer.n; i++) {
      var p = layer.items[i];
      p.lod = MiniPick.SKIP;
      // the real blocks stand there already: the model is only for a place whose ground the map has not seen
      if (voxels != null && voxels.store.chunk((int) Math.floor(p.x) >> 4, (int) Math.floor(p.z) >> 4) != null) {
        layer.lod[i] = MiniPick.SKIP;
        layer.dist2[i] = 0;
        continue;
      }
      double dx = p.x - eye.x, dy = (p.base + p.mini.maxHeight() * 0.3) * ex - eye.y, dz = p.z - eye.z;
      float d2 = (float) (dx * dx + dy * dy + dz * dz);
      layer.dist2[i] = d2;
      layer.lod[i] = MiniPick.SKIP;
      if (!cam.project(p.x, (p.base + p.mini.maxHeight() * 0.3) * ex, p.z, pt)) continue;
      float reach = Math.max(40f, p.pixels);
      if (pt[0] < -reach || pt[0] > width + reach || pt[1] < -reach || pt[1] > height + reach) {
        st.culled++;
        continue;
      }
      // the size on the screen: the longer of the two spans of the footprint, projected (so the view angle and the perspective count)
      float half = p.mini.extent() * p.scale() * 0.5f;
      double gy = (p.base + p.mini.maxHeight() * 0.1) * ex;
      float span = 0;
      if (cam.project(p.x - half, gy, p.z, pt) && cam.project(p.x + half, gy, p.z, pt2)) span = (float) Math.hypot(pt2[0] - pt[0], pt2[1] - pt[1]);
      if (cam.project(p.x, gy, p.z - half, pt) && cam.project(p.x, gy, p.z + half, pt2)) span = Math.max(span, (float) Math.hypot(pt2[0] - pt[0], pt2[1] - pt[1]));
      p.pixels = span;
      layer.lod[i] = MiniPick.lod(p.pixels);
      if (layer.lod[i] == MiniPick.SKIP) st.skipped++;
    }
    layer.pickN = MiniPick.select(layer.dist2, layer.lod, layer.n, MiniPick.cap(AtlasConfig.quality()), layer.keys, layer.pick);
    for (int k = 0; k < layer.pickN; k++) layer.items[layer.pick[k]].lod = layer.lod[layer.pick[k]];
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
    // real blocks: drawn again when a tile is uploaded or a summary changes (building shows while the map is open); a still map is one picture
    if (voxels != null) h = h * 31 + voxels.version * 7L + voxels.store.revision() * 1009L;
    h = h * 31 + minis.version * 131L + minis.pickN;
    h = h * 31 + (Minecraft.getInstance().getWindow().getGuiScale() * 13);
    if (scene.animating) h = h * 31 + frames;
    return h;
  }

  /** The inertia of the camera and its flights: runs once a frame, a few multiplications. */
  private void animate(float dt) {
    boolean touched = false;
    if (pressButton < 0) {
      float k = (float) Math.exp(-dt * 5.5);
      if (Math.abs(vYaw) > 0.02f || Math.abs(vPitch) > 0.02f) {
        cam.yaw += vYaw * dt;
        if (!flat) cam.pitch = Math.clamp(cam.pitch + vPitch * dt, MapCamera.MIN_PITCH, MapCamera.MAX_PITCH);
        vYaw *= k;
        vPitch *= k;
        touched = true;
      }
      if (Math.abs(vPanX) > 0.3f || Math.abs(vPanY) > 0.3f) {
        cam.pan(vPanX * dt, vPanY * dt);
        vPanX *= k;
        vPanY *= k;
        touched = true;
      }
    }
    if (Math.abs(distTarget - cam.dist) > 0.05f) {
      cam.dist += (distTarget - cam.dist) * (1f - (float) Math.exp(-dt * 13));
      touched = true;
    }
    if (going) {
      double f = 1 - Math.exp(-dt * 8);
      cam.x += (goX - cam.x) * f;
      cam.z += (goZ - cam.z) * f;
      if (Math.abs(goX - cam.x) < 0.5 && Math.abs(goZ - cam.z) < 0.5) going = false;
      touched = true;
    }
    if (real) {
      double want = targetGround(cam.ground);
      if (Math.abs(want - cam.ground) > 0.5) {
        cam.ground += (want - cam.ground) * (1 - Math.exp(-dt * 6));
        touched = true;
      }
    }
    if (touched) cam.touch();
  }

  private void flyTo(double x, double z) {
    goX = x;
    goZ = z;
    going = true;
    vPanX = vPanY = 0;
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
    return cam.project(m.x, markerY(m) * (flat ? 0 : cam.ex) + (flat ? 0 : 2), m.z, out);
  }

  /** The height a marker floats at: the ground, or above the model of the structure when one is drawn there. */
  private static double markerY(Marker m) {
    var p = m.mini();
    return p == null || p.lod == MiniPick.SKIP ? m.y() : p.base + p.topNow() + 1.5;
  }

  /** The grid: lines on the ground plane every 16, 128 or 512 blocks by the zoom, dotted, with the coordinate of the heavy ones. */
  private void grid(GuiGraphicsExtractor g) {
    int stepB = cam.dist < 260 ? 16 : cam.dist < 1100 ? 128 : 512;
    double reach = cam.dist * (flat ? 1.0 : 1.7);
    double y = flat ? 0 : cam.ground * cam.ex;
    int x0 = (int) Math.floor((cam.x - reach) / stepB) * stepB, x1 = (int) Math.ceil((cam.x + reach) / stepB) * stepB;
    int z0 = (int) Math.floor((cam.z - reach) / stepB) * stepB, z1 = (int) Math.ceil((cam.z + reach) / stepB) * stepB;
    int lines = 0;
    for (int x = x0; x <= x1 && lines < 40; x += stepB, lines++) gridLine(g, x, z0, x, z1, y, stepB);
    lines = 0;
    for (int z = z0; z <= z1 && lines < 40; z += stepB, lines++) gridLine(g, x0, z, x1, z, y, stepB);
  }

  private final float[] p2 = new float[3];

  private void gridLine(GuiGraphicsExtractor g, int ax, int az, int bx, int bz, double y, int step) {
    boolean major = Math.floorMod(ax == bx ? ax : az, step * 4) == 0;
    int c = major ? 0xb0f0e0c0 : 0x70f0e0c0;
    int n = 24;
    float lx = Float.NaN, lz = 0;
    for (int i = 0; i <= n; i++) {
      double x = ax + (bx - ax) * (double) i / n, z = az + (bz - az) * (double) i / n;
      if (!cam.project(x, y, z, p2)) {
        lx = Float.NaN;
        continue;
      }
      if (!Float.isNaN(lx) && (i & 1) == 0) {
        int steps = (int) Math.min(40, Math.hypot(p2[0] - lx, p2[1] - lz) / 3);
        for (int k = 0; k <= steps; k++) {
          int x0 = Math.round(lx + (p2[0] - lx) * k / Math.max(1, steps)), y0 = Math.round(lz + (p2[1] - lz) * k / Math.max(1, steps));
          if (x0 > 6 && x0 < width - 6 && y0 > 6 && y0 < height - 6) g.fill(x0, y0, x0 + 1, y0 + 1, c);
        }
      }
      lx = p2[0];
      lz = p2[1];
    }
    if (major && cam.project(ax, y, az, p2) && p2[0] > 34 && p2[0] < width - 40 && p2[1] > 30 && p2[1] < height - 30) g.text(font, Integer.toString(ax == bx ? ax : az), Math.round(p2[0]) + 2, Math.round(p2[1]) + 2, 0xa0f0e0c0, true);
  }

  private void drawMarkers(GuiGraphicsExtractor g, int mx, int my) {
    var mc = Minecraft.getInstance();
    hover = -1;
    if (!AtlasFilter.on(bits, AtlasFilter.MARKERS)) return;
    float best = 11f * 11f;
    for (var m : markers) if (m.type() == Waypoints.Type.NEMESIS && m.radius() > 0) ring(g, m);
    for (int i = 0; i < markers.size(); i++) {
      var m = markers.get(i);
      if (!at(m, pt) || !inMap(pt)) continue;
      float dx = pt[0] - mx, dy = pt[1] - my, d2 = dx * dx + dy * dy;
      if (d2 < best && !overChrome(pt[0], pt[1])) {
        best = d2;
        hover = i;
      }
      // a drawn model is a target too: the pointer on its body picks the place, as on its icon
      var model = m.mini();
      if (model != null && model.shown && model.lod >= MiniPick.COARSE && cam.project(model.x, (model.base + model.mini.maxHeight() * 0.4f * model.scale() * MiniPlace.VS) * cam.ex, model.z, pt2)) {
        float r = Math.max(12f, Math.min(60f, model.pixels * 0.3f)), mx2 = pt2[0] - mx, my2 = pt2[1] - my, dm = mx2 * mx2 + my2 * my2;
        if (dm < r * r && 100f + dm / (r * r) < best && !overChrome(pt2[0], pt2[1])) {
          best = 100f + dm / (r * r);
          hover = i;
        }
      }
    }
    int placed = 0;
    for (int i = 0; i < markers.size(); i++) {
      var m = markers.get(i);
      if (!at(m, pt) || !inMap(pt)) continue;
      if (++placed % 8 == 0) g.nextStratum(); // a new stratum is drawn above the old ones, the order the icons were drawn in; it keeps the layering of the game from comparing every icon with every other
      int a = m.type() == Waypoints.Type.NEMESIS ? Math.max(90, 255 - m.age() * 12) : m.shown() ? 255 : 110;
      boolean lit = i == hover || m.followed();
      var model = m.mini();
      if (model != null && model.shown && model.lod >= MiniPick.COARSE && AtlasConfig.modelHidesIcon() && MiniPick.replacesIcon(model.pixels) && i != hover) continue;
      icon(g, m.big(), m.icon(), Math.round(pt[0]), Math.round(pt[1]), CompassMath.withAlpha(m.color(), i == hover ? 255 : a), lit, m.followed());
    }
    if (AtlasFilter.on(bits, AtlasFilter.LABELS)) labels(g);
    // the player
    if (dim == Atlas.dim(mc.level) && cam.project(mc.player.getX(), (flat ? 0 : (mc.player.getY() * cam.ex)), mc.player.getZ(), pt)) {
      var pose = g.pose();
      pose.pushMatrix();
      pose.translate(Math.round(pt[0]), Math.round(pt[1]));
      pose.rotate((float) Math.toRadians(mc.player.getYRot() + 180f - cam.yaw));
      g.blit(RenderPipelines.GUI_TEXTURED, CompassHud.BIG, -CompassHud.CB / 2, -CompassHud.CB / 2, Atlas.I_PLAYER * CompassHud.CB, 0, CompassHud.CB, CompassHud.CB, CompassHud.SHEET_B, CompassHud.CB, 0xfff0e8d8);
      pose.popMatrix();
    }
  }

  /** The part of the screen the map shows: inside the frame, below the tabs and above the readout. */
  private boolean inMap(float[] p) {
    return p[0] > 34 && p[0] < width - 8 && p[1] > 28 && p[1] < height - 24;
  }

  /** Whether a screen point is under the panel or the rail, so a marker hidden by them is not the one the mouse picks. */
  private boolean overChrome(float x, float y) {
    if (x < 30) return true;
    if (panelTab >= 0 && x >= px && x < px + pw && y >= py && y < py + ph) return true;
    return y < 28 || y > height - 24;
  }

  /** Rectangles taken this frame (x0, y0, x1, y1): the icons of the markers in view first, then the plates of the names as they are placed; {@code takenOwner} is the marker an icon belongs to, -1 for a plate. */
  private final int[] taken = new int[4 * 200];
  private final int[] takenOwner = new int[200];
  private final long[] cand = new long[512];
  private final int[] slotAt = new int[2];
  private final int[] lead = new int[2];
  /** Hashes of the names written this frame, so the same name twice in a crowd (several "Village") is written once, on the nearest to the middle. */
  private final int[] written = new int[64];

  /** How much a marker's name matters when names crowd: the followed quest and the tracked Nemesis first, then waypoints, then places by {@link AtlasPlaces#rank}. */
  private static int prio(Marker m) {
    return switch (m.type()) {
      case QUEST -> m.followed() ? 100 : 56;
      case NEMESIS -> 90;
      case MARK -> m.shown() ? 80 : 20;
      case BED -> 50;
      case SITE -> m.ref();
    };
  }

  /** The radius of a marker's icon on the screen, for the room it takes and the side its name starts on. */
  private static int iconRadius(Marker m) {
    return Atlas.art(m.icon()) >= 0 ? 11 : m.big() ? 9 : 7;
  }

  /**
   * Names beside the places, on a dark plate so they read on any ground. When the view is far out only the names of high rank are candidates (towns and
   * strongholds first, then bosses, then the rest as the camera comes down); the marker under the cursor always gets its name. Candidates are
   * sorted by rank (then by nearness to the middle of the screen) and placed one by one in the first free slot of {@link MapLabels#SLOTS}: right, left, above,
   * below, then the four corners (those are joined to the icon by a thin line). A slot is free when it overprints no plate already placed, **no icon of any
   * marker in view** and nothing of the chrome. Seen from far away a name that finds no room is tried again in its short form ({@link MapLabels#shorten}: "Castle
   * Vharndale" for "Castle Vharndale of the Ashen Court"; the proper name is never cut), and the same name twice is written once. At most 8, 18 or 36 names by the setting.
   * No allocation but the sort.
   */
  private void labels(GuiGraphicsExtractor g) {
    if (cam.dist > (flat ? 1500 : 1000) || markers.isEmpty()) return;
    var detail = AtlasConfig.labels();
    int minRank = Math.max(0, (cam.dist > (flat ? 900 : 620) ? 62 : cam.dist > (flat ? 520 : 380) ? 44 : 0) + detail.rankShift);
    if (cam.dist <= (flat ? 520 : 380) && detail.rankShift > 0) minRank = 0;
    boolean far = cam.dist > (flat ? 520 : 380);
    int nc = 0, n = 0;
    // the icons in view are obstacles for every name but their own
    int icons = 0;
    for (int i = 0; i < markers.size() && icons < takenOwner.length - 40; i++) {
      var m = markers.get(i);
      if (!at(m, pt) || !inMap(pt)) continue;
      int r = iconRadius(m), cx = Math.round(pt[0]), cy = Math.round(pt[1]);
      taken[n++] = cx - r + 2;
      taken[n++] = cy - r + 2;
      taken[n++] = cx + r - 2;
      taken[n++] = cy + r - 2;
      takenOwner[icons++] = i;
    }
    for (int i = 0; i < markers.size() && nc < cand.length; i++) {
      var m = markers.get(i);
      if (m.label().isEmpty() || (i != hover && prio(m) < minRank)) continue;
      if (!at(m, pt) || !inMap(pt)) continue;
      float dx = pt[0] - width / 2f, dy = pt[1] - height / 2f;
      // sort key: higher rank first, then nearer the middle of the screen; the hovered marker before everything
      cand[nc++] = MapLabels.key(i == hover ? 255 : Math.min(254, prio(m)), (int) (dx * dx + dy * dy), i);
    }
    java.util.Arrays.sort(cand, 0, nc);
    int shown = 0, texts = 0;
    for (int c = 0; c < nc && shown < detail.labels; c++) {
      int i = MapLabels.index(cand[c]);
      var m = markers.get(i);
      if (!at(m, pt)) continue;
      int hash = m.label().hashCode();
      boolean twice = false;
      for (int k = 0; k < texts; k++) if (written[k] == hash) twice = true;
      if (twice && i != hover) continue;
      int r = iconRadius(m), cx = Math.round(pt[0]), cy = Math.round(pt[1]);
      String text = m.label();
      int w = font.width(text), slot = -1, bx = 0, by = 0;
      // the whole name first; far away, a name that finds no room is tried again short
      for (int form = 0; form < 2 && slot < 0; form++) {
        if (form == 1) {
          String sh = far ? MapLabels.shorten(m.label()) : text;
          if (sh.equals(text)) break;
          text = sh;
          w = font.width(text);
        }
        for (int k = 0; k < MapLabels.SLOTS && slot < 0; k++) {
          MapLabels.slot(k, cx, cy, r, w, slotAt);
          int x = slotAt[0], y = slotAt[1];
          if (x < 34 || y < 30 || x + w > width - 6 || y > height - 28) continue;
          if (panelTab >= 0 && x < px + pw + 4 && x + w > px && y < py + ph && y + 9 > py) continue;
          if (x + w > width - 150 && y > height - 70) continue;
          if (MapLabels.clash(taken, takenOwner, n, i, x, y, w)) continue;
          slot = k;
          bx = x;
          by = y;
        }
      }
      if (slot < 0 && i == hover) {
        // the name under the pointer is always written, over whatever is there
        MapLabels.slot(0, cx, cy, r, w, slotAt);
        slot = 0;
        bx = Math.clamp(slotAt[0], 34, Math.max(34, width - 6 - w));
        by = Math.clamp(slotAt[1], 30, Math.max(30, height - 28));
      }
      if (slot < 0) continue;
      if (n + 4 <= taken.length && n / 4 < takenOwner.length) {
        takenOwner[n / 4] = -1;
        taken[n++] = bx - MapLabels.PAD;
        taken[n++] = by - 1;
        taken[n++] = bx + w + MapLabels.PAD;
        taken[n++] = by + MapLabels.HEIGHT - 1;
      }
      if (texts < written.length) written[texts++] = hash;
      if (MapLabels.leader(slot)) {
        MapLabels.leaderEnd(cx, cy, bx, by, w, lead);
        line(g, cx, cy, lead[0], lead[1], r - 3, i == hover ? 0xd0ffe5b4 : 0x90d8c8a8);
      }
      g.fill(bx - 2, by - 1, bx + w + 2, by + 10, i == hover ? 0xd0201810 : 0x90140f0a);
      g.text(font, text, bx, by, i == hover ? 0xffffe5b4 : m.shown() ? 0xfff4e8cc : 0xff9a8e80, true);
      shown++;
    }
  }

  /** A thin dotted line of one pixel dots from an icon's edge ({@code skip} pixels out of its middle) to a plate, for a name that could not stand beside its icon. */
  private static void line(GuiGraphicsExtractor g, int x0, int y0, int x1, int y1, int skip, int color) {
    double len = Math.hypot(x1 - x0, y1 - y0);
    if (len < skip + 3) return;
    int steps = (int) Math.min(40, len);
    for (int k = 0; k <= steps; k++) {
      double f = (double) k / steps;
      if (f * len < skip) continue;
      int x = (int) Math.round(x0 + (x1 - x0) * f), y = (int) Math.round(y0 + (y1 - y0) * f);
      g.fill(x, y, x + 1, y + 1, color);
    }
  }

  private void ring(GuiGraphicsExtractor g, Marker m) {
    int a = Math.max(60, 190 - m.age() * 8);
    int c = CompassMath.withAlpha(m.color(), a);
    int n = 96, dots = 0;
    float px = 0, pz = 0;
    double ry = flat ? 0 : (m.y() + 1) * cam.ex; // the ring lies flat at the height of the marker, like a disc on the map
    for (int k = 0; k <= n; k++) {
      double t = k * Math.PI * 2 / n;
      double x = m.x() + Math.cos(t) * m.radius(), z = m.z() + Math.sin(t) * m.radius();
      if (!cam.project(x, ry, z, pt)) {
        px = pz = 0;
        continue;
      }
      if (px != 0 && (k & 3) < 2) {
        int steps = Math.max(1, (int) Math.min(40, Math.hypot(pt[0] - px, pt[1] - pz)));
        for (int i = 0; i <= steps; i++) {
          int x0 = Math.round(px + (pt[0] - px) * i / steps), y0 = Math.round(pz + (pt[1] - pz) * i / steps);
          g.fill(x0, y0, x0 + 2, y0 + 2, c);
          if (++dots % 24 == 0) g.nextStratum(); // the game compares each new element with all the earlier ones of its stratum
        }
      }
      px = pt[0];
      pz = pt[1];
    }
  }

  private void icon(GuiGraphicsExtractor g, boolean big, int ic, int cx, int cy, int tint, boolean lit, boolean pinned) {
    int art = Atlas.art(ic);
    if (art >= 0) {
      if (lit) g.fill(cx - 10, cy - 10, cx + 10, cy + 10, pinned ? 0x70ffd86a : 0x60ffffff);
      MapUi.art(g, art, cx, cy, tint);
      return;
    }
    int cell = big ? CompassHud.CB : CompassHud.CS;
    int x = cx - cell / 2, y = cy - cell / 2;
    if (lit) g.fill(x - 2, y - 2, x + cell + 2, y + cell + 2, pinned ? 0x70ffd86a : 0x60ffffff);
    g.blit(RenderPipelines.GUI_TEXTURED, big ? CompassHud.BIG : CompassHud.SMALL, x, y, ic * cell, 0, cell, cell, big ? CompassHud.SHEET_B : CompassHud.SHEET_S, cell, tint);
  }

  // ------------------------------------------------------------------ the chrome

  /** Opens the options; closing them comes back to the map. */
  private void options() {
    minecraft.setScreen(new AtlasOptionsScreen(this));
  }

  private int railY(int i) {
    return 30 + i * 23;
  }

  private void chrome(GuiGraphicsExtractor g, int mx, int my) {
    var mc = Minecraft.getInstance();
    g.nextStratum(); // the chrome is drawn above the map and the icons; a stratum of its own keeps its elements from being compared with theirs
    // ---- the tabs and the search box at the top
    int searchW = Math.clamp(width / 7, 56, 120);
    int sx = width - 10 - searchW;
    int avail = sx - 44;
    int here = Atlas.dim(mc.level);
    int[] tw = new int[TABS.length];
    int gap = 3, total = 0;
    for (int i = 0; i < TABS.length; i++) {
      tw[i] = font.width(T.tr(Atlas.DIM_SHORT[TABS[i]]).getString()) + 12;
      total += tw[i] + (i > 0 ? gap : 0);
    }
    // when they do not all fit, every tab gives up the same share of its padding
    int squeeze = total > avail ? (total - avail + TABS.length - 1) / TABS.length : 0;
    if (squeeze > 0) {
      total = 0;
      for (int i = 0; i < TABS.length; i++) {
        tw[i] -= squeeze;
        total += tw[i] + (i > 0 ? gap : 0);
      }
    }
    int x0 = Math.max(36, Math.min((width - total) / 2, sx - 8 - total)), x = x0;
    for (int i = 0; i < TABS.length; i++) {
      boolean over = mx >= x && mx < x + tw[i] && my >= 6 && my < 24;
      boolean on = TABS[i] == dim;
      MapUi.button(g, x, 6, tw[i], 18, over, on);
      UiKit.caption(g, font, T.tr(Atlas.DIM_SHORT[TABS[i]]).getString(), x, 6, tw[i], 18, on || over ? 0xffffe5b4 : MUTED);
      if (TABS[i] == here) g.fill(x + tw[i] - 6, 8, x + tw[i] - 3, 11, 0xff9cdeb2);
      final int d = TABS[i];
      final int n = i + 1;
      hits.add(new Hit(x, 6, tw[i], 18, () -> switchTo(d), null, TC.s("Show this world (%s)", n)));
      x += tw[i] + gap;
    }
    UiKit.searchBox(g, MapUi.skin(), sx - 4, 6, searchW + 8, 18, search.isFocused());
    MapUi.art(g, Atlas.A_SEARCH, sx + searchW - 5, 15, 0);
    search.setX(sx + 2);
    search.setY(10);
    search.setWidth(searchW - 14);
    search.setVisible(!editing);
    hits.add(new Hit(sx - 4, 6, searchW + 8, 18, () -> focus(search), null, TC.s("Search places, quests and waypoints (/)")));
    // the options: a cog in the top left corner, left of the world tabs
    boolean cogOver = mx >= 8 && mx < 28 && my >= 5 && my < 25;
    MapUi.button(g, 8, 5, 20, 20, cogOver, false);
    MapUi.glyphIn(g, MapUi.G_COG, 8, 5, 20, 20, cogOver ? INK : MUTED);
    hits.add(new Hit(8, 5, 20, 20, this::options, null, TC.s("Options of the compass and the map")));
    int wx = 34, wy = height - 21;
    UiKit.worldNav(g, font, NoctisClient.current == null ? 0 : NoctisClient.current.path(), 0, mx, my, wx, wy);
    for (int i = 0, tx = wx; i < UiKit.WORLD.length; i++) {
      int bw = font.width(TC.s(UiKit.WORLD[i])) + 10, target = i;
      if (i > 0) hits.add(new Hit(tx, wy, bw, 15, () -> UiKit.goWorld(target), null, TC.s(UiKit.WORLD[i])));
      tx += bw + 2;
    }
    // ---- the rail of buttons on the left
    String[] tips = {TC.s("Quests"), TC.s("Filters"), TC.s("Waypoints"), TC.s("Legend")};
    int[] glyphs = {MapUi.G_SCROLL, MapUi.G_FILTER, MapUi.G_FLAG, MapUi.G_BOOK};
    int[] arts = {Atlas.A_QUESTS, Atlas.A_FILTER, Atlas.A_FLAG, Atlas.A_LEGEND};
    for (int i = 0; i < 4; i++) {
      int y = railY(i);
      boolean over = mx >= 8 && mx < 28 && my >= y && my < y + 20;
      MapUi.button(g, 8, y, 20, 20, over, panelTab == i);
      if (arts[i] >= 0) MapUi.art(g, arts[i], 18, y + 10, 0);
      else MapUi.glyphIn(g, glyphs[i], 8, y, 20, 20, panelTab == i ? GOLD : over ? INK : MUTED);
      if (i == P_FILTERS && AtlasFilter.changed(bits) > 0) {
        String n = Integer.toString(AtlasFilter.changed(bits));
        int bw = font.width(n) + 4;
        g.fill(30 - bw, y - 2, 30, y + 8, 0xffe3ad66);
        g.text(font, n, 32 - bw, y - 1, 0xff1a1222, false);
      }
      final int p = i;
      hits.add(new Hit(8, y, 20, 20, () -> panel(p), null, tips[i]));
    }
    int ty = railY(4) + 6;
    tool(g, mx, my, 8, ty, MapUi.G_LOCATE, false, TC.s("Centre on you"), this::locate);
    tool(g, mx, my, 8, ty + 23, flat ? MapUi.G_FLAT : MapUi.G_CUBE, flat, flat ? TC.s("Flat map: switch to the relief") : TC.s("Relief: switch to the flat map"), () -> flat(!flat));
    tool(g, mx, my, 8, ty + 46, MapUi.G_ROSE, cam.pitch > 85 && !flat, TC.s("Top view"), () -> {
      if (flat) return;
      cam.pitch = cam.pitch > 80 ? 52 : 90;
      vPitch = 0;
      cam.touch();
    });
    tool(g, mx, my, 8, ty + 69, MapUi.G_PIN, false, TC.s("Waypoint at your position"), () -> AtlasClient.ask(AtlasNet.MarkAct.here("", 0, 0)));
    // ---- the side panel
    if (panelTab >= 0) panel(g, mx, my);
    // ---- the place under the mouse
    hasHit = false;
    if (my > 28 && my < height - 24 && !(panelTab >= 0 && mx < px + pw && mx > px - 4) && mx > 30) {
      if (!flat && cam.pick(mx, my, this::heightSample, hit)) hasHit = true;
      else if (flat) {
        float s = height / (cam.dist * 1.2f);
        double h = Math.toRadians(cam.yaw), X = (mx - width / 2.0) / s, Y = (my - height / 2.0) / s;
        hit[0] = cam.x + X * Math.cos(h) - Y * Math.sin(h);
        hit[2] = cam.z + X * Math.sin(h) + Y * Math.cos(h);
        hit[1] = groundAt((int) hit[0], (int) hit[2]);
        hasHit = true;
      }
    }
    readout(g);
    controls(g, mx, my);
    if (explored == 0) g.centeredText(font, Component.literal(TC.s("Nothing explored here yet.")), width / 2, height / 2 - 4, MUTED);
    if (hints) hintLine(g);
  }

  private void tool(GuiGraphicsExtractor g, int mx, int my, int x, int y, int glyph, boolean on, String tip, Runnable run) {
    boolean over = mx >= x && mx < x + 20 && my >= y && my < y + 20;
    MapUi.button(g, x, y, 20, 20, over, on);
    int art = glyph == MapUi.G_LOCATE ? Atlas.A_LOCATE : glyph == MapUi.G_ROSE ? Atlas.A_ROSE : -1;
    if (art >= 0) MapUi.art(g, art, x + 10, y + 10, 0);
    else MapUi.glyphIn(g, glyph, x, y, 20, 20, on ? GOLD : over ? INK : MUTED);
    hits.add(new Hit(x, y, 20, 20, run, null, tip));
  }

  private void focus(EditBox box) {
    setFocused(box);
    box.setFocused(true);
  }

  private void panel(int p) {
    panelTab = panelTab == p ? -1 : p;
    DialogueClient.sound("journal.ink", .25f, 1.3f);
  }

  private void locate() {
    var mc = Minecraft.getInstance();
    int here = Atlas.dim(mc.level);
    if (here != dim && here < Atlas.HALL) switchTo(here);
    flyTo(mc.player.getX(), mc.player.getZ());
    distTarget = Math.min(distTarget, 520);
  }

  /** The line under the mouse: the place on the ground, its height, the biome when it is near enough to be loaded, the world. */
  private void readout(GuiGraphicsExtractor g) {
    var mc = Minecraft.getInstance();
    int y = height - 13;
    String s = "";
    if (hasHit) {
      int bx = (int) Math.floor(hit[0]), bz = (int) Math.floor(hit[2]);
      s = "X " + bx + "  Z " + bz;
      if (hit[1] > -64) s += "  Y " + (int) hit[1];
      if (dim == Atlas.dim(mc.level) && mc.level.hasChunk(bx >> 4, bz >> 4)) {
        var biome = mc.level.getBiome(new net.minecraft.core.BlockPos(bx, (int) Math.max(hit[1], mc.level.getMinY()), bz));
        var key = biome.unwrapKey();
        if (key.isPresent()) s += "  " + Component.translatable("biome." + key.get().identifier().getNamespace() + "." + key.get().identifier().getPath()).getString();
      }
    }
    String world = T.tr(Atlas.DIM_NAME[dim]).getString();
    int w = font.width(s);
    // the world tabs hold the bottom left corner
    int left = Math.max(panelTab >= 0 ? px + pw + 8 : 34, 42 + UiKit.worldWidth(font));
    g.text(font, s, left, y, MUTED, true);
    g.text(font, world, left + w + (w > 0 ? 10 : 0), y, GOLD, true);
  }

  /** The keys, on a dim strip above the readout: the longest of three texts that fits beside the controls; the last, "H: all the keys", always fits (the full list is the help overlay). */
  private void hintLine(GuiGraphicsExtractor g) {
    // the world tabs hold the bottom left corner
    int left = Math.max(panelTab >= 0 ? px + pw + 8 : 34, 42 + UiKit.worldWidth(font));
    int room = width - 136 - left;
    String[] all = {TC.s("Drag: turn   Right-drag: move   Wheel: zoom   Click: waypoint   Right-click: menu   F1: all keys"), TC.s("Drag: turn   Wheel: zoom   Click: waypoint   F1: all keys"), TC.s("F1: all keys")};
    String hint = all[all.length - 1];
    for (var h : all)
      if (font.width(h) <= room) {
        hint = h;
        break;
      }
    int w = Math.min(font.width(hint), Math.max(40, room));
    g.fill(left - 3, height - 25, left + w + 3, height - 14, 0x80100a14);
    UiKit.shrunk(g, font, hint, left, height - 23, w, MUTED);
    hits.add(new Hit(left - 3, height - 25, w + 6, 11, () -> help = true, null, TC.s("Show all the keys (F1)")));
  }

  /** The list of every shortcut, one line each (wrapped when drawn). */
  private static String[] keyList() {
    return new String[] {
      TC.s("Drag: turn and tilt the map"), TC.s("Right-drag or arrows: move the map"), TC.s("Wheel, + and -: zoom"), TC.s("Click the map: new waypoint"), TC.s("Right-click: menu"),
      TC.s("A and D: turn"), TC.s("1 to 5: choose the world"), TC.s("/: search, Esc: clear it"), TC.s("Tab: show or hide the panel"), TC.s("F1: all the keys")
    };
  }

  /** The overlay with every key: a glass panel over the map, closed by F1, Esc or a click. Scrolls with the wheel when the window is too small. */
  private void helpOverlay(GuiGraphicsExtractor g) {
    g.fill(0, 0, width, height, 0x90000000);
    int w = Math.min(width - 24, 340);
    var lines = new ArrayList<net.minecraft.util.FormattedCharSequence>();
    for (var k : keyList()) lines.addAll(font.split(Component.literal(k), w - 20));
    int full = lines.size() * 11 + 30;
    int h = Math.min(height - 24, full);
    int x = (width - w) / 2, y = (height - h) / 2;
    UiKit.window(g, MapUi.skin(), x, y, w, h);
    g.text(font, TC.s("Keys"), x + 10, y + 9, GOLD, false);
    UiKit.rule(g, MapUi.skin(), x + 10, y + 19, w - 20);
    int view = h - 26, max = Math.max(0, full - 30 - view + 4);
    helpScroll = Math.clamp(helpScroll, 0, max);
    g.enableScissor(x + 1, y + 22, x + w - 1, y + h - 4);
    int ty = y + 24 - (int) helpScroll;
    for (var l : lines) {
      g.text(font, l, x + 10, ty, MUTED, false);
      ty += 11;
    }
    g.disableScissor();
    if (max > 0) MapUi.scrollbar(g, x + w - 5, y + 22, view, (int) helpScroll, max, view);
  }

  /** The zoom buttons and the scale ruler at the bottom right. */
  private void controls(GuiGraphicsExtractor g, int mx, int my) {
    int bx = width - 10 - 20, by = height - 38;
    tool(g, mx, my, bx, by, MapUi.G_PLUS, false, TC.s("Zoom in (+)"), () -> zoom(1));
    tool(g, mx, my, bx - 23, by, MapUi.G_DOWN, false, TC.s("Zoom out (-)"), () -> zoom(-1));
    // scale: a bar for a round number of blocks, about 80 px at the target
    double per = blocksPerPixel();
    if (per > 0) {
      double target = per * 80;
      double mag = Math.pow(10, Math.floor(Math.log10(target)));
      double nice = target / mag >= 5 ? 5 * mag : target / mag >= 2 ? 2 * mag : mag;
      int len = (int) Math.round(nice / per);
      int x1 = width - 12, x0 = x1 - len, y = by - 8;
      g.fill(x0, y, x1, y + 2, 0xffe9d9b8);
      g.fill(x0, y - 3, x0 + 1, y + 2, 0xffe9d9b8);
      g.fill(x1 - 1, y - 3, x1, y + 2, 0xffe9d9b8);
      g.fill(x0 + len / 2, y - 2, x0 + len / 2 + 1, y, 0xffe9d9b8);
      String label = MapUi.distance(nice);
      g.text(font, label, x1 - font.width(label), y - 13, INK, true);
    }
  }

  private void zoom(int dir) {
    distTarget = Math.clamp(distTarget * (float) Math.pow(0.8, dir), MapCamera.MIN_DIST, MapCamera.MAX_DIST);
  }

  private final float[] sa = new float[3], sb = new float[3];

  /** How many blocks one screen pixel is at the target: from two ground points a hundred blocks apart across the view. */
  private double blocksPerPixel() {
    if (flat) return cam.dist * 1.2 / height;
    double y = cam.ground * cam.ex, c = Math.cos(Math.toRadians(cam.yaw)), s = Math.sin(Math.toRadians(cam.yaw));
    if (!cam.project(cam.x, y, cam.z, sa) || !cam.project(cam.x + c * 100, y, cam.z + s * 100, sb)) return 0;
    double px = Math.hypot(sb[0] - sa[0], sb[1] - sa[1]);
    return px < 2 ? 0 : 100.0 / px;
  }

  // ------------------------------------------------------------------ the side panel

  private void panel(GuiGraphicsExtractor g, int mx, int my) {
    pw = Math.clamp(width * 26 / 100, 158, 250);
    px = 34;
    py = 28;
    ph = height - 28 - 40;
    // the panel swallows the clicks that land on it; registered first so the rows over it win
    hits.add(new Hit(px, py, pw, ph, () -> {}, () -> {}, ""));
    MapUi.glass(g, px, py, pw, ph, false);
    String[] titles = {TC.s("Quests"), TC.s("Filters"), TC.s("Waypoints"), TC.s("Legend")};
    g.text(font, titles[panelTab], px + 8, py + 6, GOLD, false);
    g.fill(px + 6, py + 17, px + pw - 6, py + 18, 0xff4a3442);
    // the Restore button of the filters stays at the foot of the panel, outside the scrolling list, so a short window never hides it
    int foot = panelTab == P_FILTERS ? 24 : 0;
    int top = py + 22, view = ph - 26 - foot;
    int bottom = top + view;
    g.enableScissor(px + 1, top, px + pw - 1, bottom);
    int used = switch (panelTab) {
      case P_QUESTS -> quests(g, mx, my, top - (int) scroll[0], top, bottom);
      case P_FILTERS -> filters(g, mx, my, top - (int) scroll[1], top, bottom);
      case P_MARKS -> marksList(g, mx, my, top - (int) scroll[2], top, bottom);
      default -> legend(g, top - (int) scroll[3]);
    };
    g.disableScissor();
    scrollMax[panelTab] = Math.max(0, used - view);
    scroll[panelTab] = Math.clamp(scroll[panelTab], 0, scrollMax[panelTab]);
    MapUi.scrollbar(g, px + pw - 4, top, view, (int) scroll[panelTab], scrollMax[panelTab], view);
    if (foot > 0) {
      int x = px + 8, w = pw - 16, y = bottom + 4;
      boolean over = mx >= x && mx < x + w && my >= y && my < y + 16;
      g.fill(px + 6, bottom + 1, px + pw - 6, bottom + 2, 0xff4a3442);
      MapUi.button(g, x, y, w, 16, over, false);
      UiKit.caption(g, font, TC.s("Restore the defaults"), x, y, w, 16, over ? INK : MUTED);
      hits.add(new Hit(x, y, w, 16, () -> setBits(AtlasFilter.DEFAULT), null, ""));
    }
  }

  private boolean inView(int y, int h, int top, int bottom) {
    return y + h > top && y < bottom;
  }

  private int quests(GuiGraphicsExtractor g, int mx, int my, int y, int top, int bottom) {
    int y0 = y;
    var st = AtlasClient.state;
    var mc = Minecraft.getInstance();
    int x = px + 8, w = pw - 16;
    g.text(font, TC.s("Followed: %s of %s", st.follows().size(), AtlasData.FOLLOW), x, y, MUTED, false);
    y += 12;
    if (st.quests().isEmpty()) {
      for (var r : font.split(Component.literal(TC.s("You have no quests. Talk to the people of a town to be given some.")), w)) {
        g.text(font, r, x, y, DIM, false);
        y += 10;
      }
      return y - y0;
    }
    int here = Atlas.dim(mc.level);
    for (var grp : Atlas.Group.values()) {
      boolean any = false;
      for (var q : st.quests()) {
        if (q.group() != grp.ordinal()) continue;
        if (!any) {
          any = true;
          y += 3;
          if (inView(y, 11, top, bottom)) {
            g.fill(x, y + 4, x + 4, y + 7, groupColor(grp));
            g.text(font, TC.s(grp.label), x + 8, y + 1, groupColor(grp), false);
          }
          y += 13;
        }
        boolean followed = st.follows().contains(q.id());
        var titles = font.split(q.title(), w - 62);
        var subs = font.split(q.sub(), w - 16);
        int rowH = 4 + 10 * (titles.size() + subs.size());
        if (inView(y, rowH + 2, top, bottom)) {
          int vy = Math.max(y, top), vh = Math.min(rowH, bottom - vy);
          boolean over = mx >= x - 2 && mx < x + w + 2 && my >= vy && my < vy + vh;
          if (over) g.fill(x - 3, y - 1, x + w + 3, y + rowH + 1, 0x30ffffff);
          boolean pinOver = over && mx < x + 13;
          MapUi.glyph(g, MapUi.G_PIN, x, y + 5, followed ? 0xffffd86a : pinOver ? INK : DIM);
          if (!followed) g.fill(x + 4, y + 9, x + 7, y + 12, 0xff140f18);
          var mk = questAt.get(q.id());
          String dist = "";
          if (mk != null && mk.dim() == here) dist = MapUi.distance(Math.hypot(mk.x() - mc.player.getX(), mk.z() - mc.player.getZ()));
          else if (mk != null) dist = T.tr(Atlas.DIM_SHORT[mk.dim()]).getString();
          int dw = font.width(dist);
          if (dw > 0) g.text(font, dist, x + w - dw, y + 1, MUTED, false);
          int ty = y + 1;
          for (var line : titles) {
            g.text(font, line, x + 15, ty, q.ready() ? 0xff9cdeb2 : followed ? INK : 0xffcbbfae, false);
            ty += 10;
          }
          for (var line : subs) {
            g.text(font, line, x + 15, ty + 1, mk == null ? DIM : MUTED, false);
            ty += 10;
          }
          if (vh > 0) {
            final var qq = q;
            hits.add(new Hit(x - 2, vy, 15, vh, () -> AtlasClient.ask(new AtlasNet.Act(AtlasNet.Act.FOLLOW, qq.id(), 0, 0, 0)), null, followed ? TC.s("Stop following") : TC.s("Follow this quest")));
            hits.add(new Hit(x + 13, vy, w - 11, vh, () -> {
              var m2 = questAt.get(qq.id());
              if (m2 == null) toast(TC.s("This quest has no place on the map."));
              else {
                if (m2.dim() != dim) switchTo(m2.dim());
                flyTo(m2.x(), m2.z());
              }
            }, () -> openQuestMenu(qq, mx, my), mk == null ? TC.s("This quest has no place on the map.") : TC.s("Click to centre the map on it, right-click for more")));
          }
        }
        y += rowH + 3;
      }
    }
    return y - y0 + 4;
  }

  private static int groupColor(Atlas.Group grp) {
    return switch (grp) {
      case MAIN -> 0xffffd86a;
      case PACT -> 0xff8ac0ff;
      case FACTION -> 0xffff9a6a;
      case NEMESIS -> 0xffe0354f;
      default -> 0xffc0b8c8;
    };
  }

  private int filters(GuiGraphicsExtractor g, int mx, int my, int y, int top, int bottom) {
    int y0 = y;
    int x = px + 8, w = pw - 16;
    y = head(g, TC.s("Places"), x, y, top, bottom);
    String[] realm = {TC.s("Vampire realms"), TC.s("Werewolf realms"), TC.s("Hunter realms")};
    int[] realmColor = {0xffd03a52, 0xff8ab0e0, 0xffe0b050};
    for (int i = 0; i < 3; i++) y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.VAMPIRE + i, realm[i], -1, realmColor[i]);
    for (var c : AtlasFilter.Cat.values()) {
      int ic = switch (c) {
        case TOWNS -> Atlas.I_TOWN;
        case BOSSES -> Atlas.I_LAIR;
        case DUNGEONS -> Atlas.I_DUNGEON;
        case RUINS -> Atlas.I_RUIN;
        case WORLD -> Atlas.I_PORTAL;
      };
      y = row(g, mx, my, x, y, w, top, bottom, c.bit(), TC.s(c.label), ic, 0xffe9d9b8);
    }
    y += 4;
    y = head(g, TC.s("Quests and people"), x, y, top, bottom);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.QUESTS_ALL, TC.s("Every quest, not only the followed"), Atlas.I_QUEST, 0xffffd86a);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.NEMESIS, TC.s("Nemeses"), Atlas.I_NEMESIS, 0xffe0354f);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.PERSONAL, TC.s("Where you fell and your bed"), Atlas.I_DEATH, 0xffd8d0e0);
    y += 4;
    y = head(g, TC.s("Waypoints"), x, y, top, bottom);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.MARKS, TC.s("Your waypoints"), Atlas.I_CUSTOM, 0xff6fe0c0);
    if (inView(y, 26, top, bottom)) {
      for (int i = 0; i < Marks.COLORS.length; i++) {
        int cx = x + (i % 6) * 15 + 1, cy = y + (i / 6) * 13;
        boolean on = AtlasFilter.on(bits, AtlasFilter.COLOR0 + i);
        boolean over = mx >= cx && mx < cx + 13 && my >= cy && my < cy + 11 && my >= top && my < bottom;
        g.fill(cx, cy, cx + 13, cy + 11, over ? 0xffe9d9b8 : on ? 0xff9a8a70 : 0xff3a2e3c);
        g.fill(cx + 1, cy + 1, cx + 12, cy + 10, on ? Marks.COLORS[i] : MapUi.alpha(Marks.COLORS[i], 70));
        final int bit = AtlasFilter.COLOR0 + i;
        if (cy + 11 > top && cy < bottom) hits.add(new Hit(cx, Math.max(cy, top), 13, Math.min(11, bottom - Math.max(cy, top)), () -> setBits(AtlasFilter.flip(bits, bit)), () -> solo(bit), TC.s("Show or hide waypoints of this colour (right-click: only this colour)")));
      }
    }
    y += 30;
    y = head(g, TC.s("Ground"), x, y, top, bottom);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.EXPLORED_ONLY, TC.s("Only markers on explored ground"), -1, 0);
    y += 4;
    if (inView(y, 16, top, bottom)) {
      MapUi.art(g, Atlas.A_LAYERS, x + 8, y + 6, 0);
      g.text(font, TC.s("Layers"), x + 20, y + 2, 0xffb89878, false);
    }
    y += 17;
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.TERRAIN, TC.s("Terrain"), -1, 0);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.MODELS, TC.s("Structure models"), -1, 0);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.MARKERS, TC.s("Markers"), -1, 0);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.LABELS, TC.s("Names"), -1, 0);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.GRID, TC.s("Grid"), -1, 0);
    y = row(g, mx, my, x, y, w, top, bottom, AtlasFilter.FOG, TC.s("Fog"), -1, 0);
    y += 6;
    return y - y0;
  }

  /** Right-click on a colour chip: only that colour stays on (and again to bring them all back). */
  private void solo(int bit) {
    long colors = 0;
    for (int i = 0; i < Marks.COLORS.length; i++) colors |= 1L << (AtlasFilter.COLOR0 + i);
    long only = bits & ~colors | 1L << bit;
    setBits((bits & colors) == (1L << bit) ? bits | colors : only);
  }

  private int head(GuiGraphicsExtractor g, String s, int x, int y, int top, int bottom) {
    if (inView(y, 10, top, bottom)) g.text(font, s, x, y, 0xffb89878, false);
    return y + 12;
  }

  private int row(GuiGraphicsExtractor g, int mx, int my, int x, int y, int w, int top, int bottom, int bit, String label, int icon, int tint) {
    var words = font.split(Component.literal(label), w - 16 - (icon >= 0 ? 12 : tint != 0 ? 8 : 0));
    int rh = 4 + 10 * words.size();
    if (inView(y, rh, top, bottom)) {
      boolean on = AtlasFilter.on(bits, bit);
      int vy = Math.max(y, top), vh = Math.min(rh, bottom - vy);
      boolean over = mx >= x - 2 && mx < x + w + 2 && my >= vy && my < vy + vh;
      if (over) g.fill(x - 3, y - 1, x + w + 3, y + rh - 1, 0x28ffffff);
      MapUi.box(g, x, y + 1, on, over);
      int tx = x + 14;
      if (icon >= 0) {
        g.blit(RenderPipelines.GUI_TEXTURED, CompassHud.SMALL, tx, y + 2, icon * CompassHud.CS, 0, CompassHud.CS, CompassHud.CS, CompassHud.SHEET_S, CompassHud.CS, on ? tint : MapUi.alpha(tint, 90));
        tx += 12;
      } else if (tint != 0) {
        g.fill(tx, y + 4, tx + 4, y + 8, on ? tint : MapUi.alpha(tint, 90));
        tx += 8;
      }
      for (int i = 0; i < words.size(); i++) g.text(font, words.get(i), tx, y + 3 + i * 10, on ? INK : DIM, false);
      if (vh > 0) hits.add(new Hit(x - 2, vy, w + 4, vh, () -> setBits(AtlasFilter.flip(bits, bit)), null, ""));
    }
    return y + rh + 1;
  }

  private int marksList(GuiGraphicsExtractor g, int mx, int my, int y, int top, int bottom) {
    int y0 = y;
    int x = px + 8, w = pw - 16;
    var list = AtlasClient.marks;
    if (inView(y, 16, top, bottom)) {
      int vy = Math.max(y, top), vh = Math.min(16, bottom - vy);
      boolean over = mx >= x && mx < x + w && my >= vy && my < vy + vh;
      MapUi.button(g, x, y, w, 16, over, false);
      MapUi.glyph(g, MapUi.G_PLUS, x + 3, y + 2, over ? GOLD : MUTED);
      UiKit.shrunk(g, font, TC.s("New waypoint at the view centre"), x + 17, y + 4, w - 20, over ? INK : MUTED);
      hits.add(new Hit(x, vy, w, vh, () -> openEditor(0, dim, (int) cam.x, (int) groundAt((int) cam.x, (int) cam.z), (int) cam.z), null, ""));
    }
    y += 20;
    if (inView(y, 10, top, bottom)) g.text(font, TC.s("%s of %s waypoints", list.size(), Marks.CAP), x, y, DIM, false);
    y += 13;
    if (list.isEmpty()) {
      for (var r : font.split(Component.literal(TC.s("Click the map to place a waypoint, or use the pin button to mark where you stand.")), w)) {
        if (inView(y, 10, top, bottom)) g.text(font, r, x, y, DIM, false);
        y += 10;
      }
      return y - y0;
    }
    var pl = Minecraft.getInstance().player;
    int here = Atlas.dim(Minecraft.getInstance().level);
    for (var m : list) {
      if (inView(y, 20, top, bottom)) {
        int vy = Math.max(y, top), vh = Math.min(20, bottom - vy);
        boolean over = mx >= x - 2 && mx < x + w + 2 && my >= vy && my < vy + vh;
        if (over) g.fill(x - 3, y - 1, x + w + 3, y + 19, 0x30ffffff);
        int eyeX = x + w - 12;
        boolean eyeOver = over && mx >= eyeX - 2;
        g.fill(x, y + 2, x + 3, y + 16, m.argb());
        int tint = m.shown() ? m.argb() : MapUi.alpha(m.argb(), 90);
        g.blit(RenderPipelines.GUI_TEXTURED, CompassHud.SMALL, x + 6, y + 5, m.cell() * CompassHud.CS, 0, CompassHud.CS, CompassHud.CS, CompassHud.SHEET_S, CompassHud.CS, tint);
        String dist = m.dim() == here ? MapUi.distance(Math.hypot(m.x() + .5 - pl.getX(), m.z() + .5 - pl.getZ())) : T.tr(Atlas.DIM_SHORT[m.dim()]).getString();
        int dw = font.width(dist);
        UiKit.shrunk(g, font, label(m), x + 19, y + 2, w - 36, m.shown() ? INK : DIM);
        g.text(font, dist, x + 19, y + 11, DIM, false);
        MapUi.glyph(g, m.shown() ? MapUi.G_EYE : MapUi.G_EYE_OFF, eyeX, y + 4, eyeOver ? GOLD : m.shown() ? MUTED : DIM);
        if (vh > 0) {
          final var mm = m;
          hits.add(new Hit(eyeX - 2, vy, 16, vh, () -> AtlasClient.ask(AtlasNet.MarkAct.show(mm.id(), !mm.shown())), null, mm.shown() ? TC.s("Hide on the map and the compass") : TC.s("Show again")));
          hits.add(new Hit(x - 2, vy, w - 14, vh, () -> {
            if (mm.dim() != dim) switchTo(mm.dim());
            flyTo(mm.x() + .5, mm.z() + .5);
          }, () -> openMarkMenu(mm, mx, my), TC.s("Click to centre the map on it, right-click for more")));
        }
      }
      y += 21;
    }
    return y - y0 + 4;
  }

  private int legend(GuiGraphicsExtractor g, int y) {
    int y0 = y, x = px + 8, w = pw - 16;
    Object[][] rows = {
      {Atlas.I_QUEST, 0xffffd86a, TC.s("A place a quest sends you to")},
      {Atlas.I_QUEST_OFF, 0xffffd86a, TC.s("A quest you do not follow")},
      {Atlas.I_QUEST_DONE, 0xff9cdeb2, TC.s("A quest ready to hand in")},
      {Atlas.I_AREA, 0xff8ac0ff, TC.s("An area to search or clear")},
      {Atlas.I_TOWN, 0xffe9d9b8, TC.s("Town or settlement")},
      {Atlas.I_CASTLE, 0xffe9d9b8, TC.s("Castle or stronghold")},
      {Atlas.I_V_CASTLE, 0xffe0354f, TC.s("A stronghold of the vampire courts")},
      {Atlas.I_W_DEN, 0xff9ccbef, TC.s("A den of the werewolf clans")},
      {Atlas.I_H_POST, 0xffe3ad66, TC.s("A post of the hunter orders")},
      {Atlas.I_BOSS, 0xffe9d9b8, TC.s("The arena of a boss")},
      {Atlas.V_CATHEDRAL, 0xffe9d9b8, TC.s("A cathedral")},
      {Atlas.V_MINE, 0xffe9d9b8, TC.s("A mine")},
      {Atlas.I_CRYPT, 0xffe9d9b8, TC.s("Crypt or necropolis")},
      {Atlas.I_LAIR, 0xffe9d9b8, TC.s("Seat of an Elder or a lair")},
      {Atlas.I_DUNGEON, 0xffe9d9b8, TC.s("Dungeon, mine or forge")},
      {Atlas.I_PORTAL, 0xffe9d9b8, TC.s("Gate or portal")},
      {Atlas.I_CAMP, 0xffe9d9b8, TC.s("Camp or caravan")},
      {Atlas.I_SHRINE, 0xffe9d9b8, TC.s("Shrine or chapel")},
      {Atlas.I_RUIN, 0xffe9d9b8, TC.s("Ruin")},
      {Atlas.I_NEM_LOW, 0xffe0354f, TC.s("A lesser Nemesis (rank 1 or 2)")},
      {Atlas.I_NEMESIS, 0xffe0354f, TC.s("A Nemesis, last seen here (the ring grows as the sighting ages)")},
      {Atlas.I_NEM_HIGH, 0xffe0354f, TC.s("A great Nemesis (rank 5 or 6)")},
      {Atlas.I_DEATH, 0xffd8d0e0, TC.s("Where you fell")},
      {Atlas.I_BED, 0xff9ccbef, TC.s("Your bed or respawn point")},
      {Atlas.I_CUSTOM, 0xff6fe0c0, TC.s("Your own waypoint")},
      {Atlas.I_PLAYER, 0xfff0e8d8, TC.s("You, facing the way you face")},
    };
    for (var r : rows) {
      int ic = (Integer) r[0], col = (Integer) r[1];
      var lines = font.split(Component.literal((String) r[2]), w - 22);
      if (Atlas.art(ic) >= 0) MapUi.art(g, Atlas.art(ic), x + 8, y + 7, col);
      else g.blit(RenderPipelines.GUI_TEXTURED, CompassHud.BIG, x, y, ic * CompassHud.CB, 0, CompassHud.CB, CompassHud.CB, CompassHud.SHEET_B, CompassHud.CB, col);
      int ty = y + (lines.size() == 1 ? 3 : 0);
      for (var l : lines) {
        g.text(font, l, x + 21, ty, MUTED, false);
        ty += 10;
      }
      y += Math.max(18, lines.size() * 10 + 2);
    }
    y += 4;
    for (var r : font.split(Component.literal(TC.s("A place is drawn in the colour of the house that held it when you saw it. The throne of an Elder takes the Elder's own colour. Ground you have not seen is dark.")), w)) {
      g.text(font, r, x, y, DIM, false);
      y += 10;
    }
    y += 6;
    g.text(font, TC.s("Buttons"), x, y, 0xffb89878, false);
    y += 12;
    Object[][] tools = {
      {MapUi.G_SCROLL, TC.s("Quests")}, {MapUi.G_FILTER, TC.s("Filters")}, {MapUi.G_FLAG, TC.s("Waypoints")}, {MapUi.G_BOOK, TC.s("Legend")},
      {MapUi.G_LOCATE, TC.s("Centre on you")}, {MapUi.G_CUBE, TC.s("Relief or flat map")}, {MapUi.G_ROSE, TC.s("Top view")}, {MapUi.G_PIN, TC.s("Waypoint at your position")}
    };
    for (var t : tools) {
      var lines = font.split(Component.literal((String) t[1]), w - 22);
      MapUi.glyph(g, (Integer) t[0], x + 2, y + (lines.size() > 1 ? 4 : 1), MUTED);
      int ty = y + 1;
      for (var l : lines) {
        g.text(font, l, x + 21, ty, MUTED, false);
        ty += 10;
      }
      y += Math.max(14, lines.size() * 10 + 3);
    }
    y += 4;
    g.text(font, TC.s("Controls"), x, y, 0xffb89878, false);
    y += 12;
    for (var k : keyList())
      for (var r : font.split(Component.literal(k), w)) {
        g.text(font, r, x, y, MUTED, false);
        y += 10;
      }
    return y - y0 + 6;
  }

  // ------------------------------------------------------------------ tooltips

  private void tipFor(Marker m) {
    var mc = Minecraft.getInstance();
    var b = new StringBuilder(m.label());
    if (!m.sub().isEmpty()) b.append('\n').append(m.sub());
    if (dim == Atlas.dim(mc.level)) {
      b.append('\n').append(MapUi.distance(Math.hypot(m.x() - mc.player.getX(), m.z() - mc.player.getZ())));
      if (Math.abs(m.y() - mc.player.getY()) > 20 && m.type() != Waypoints.Type.SITE) b.append(m.y() > mc.player.getY() ? "  ^" : "  v");
    }
    if (m.followed()) b.append('\n').append(TC.s("Followed"));
    else if (m.type() == Waypoints.Type.QUEST) b.append('\n').append(TC.s("Not followed"));
    if (m.type() == Waypoints.Type.NEMESIS && AtlasClient.state.tracked().equals(m.id())) b.append('\n').append(TC.s("Tracked"));
    if (m.type() == Waypoints.Type.MARK && !m.shown()) b.append('\n').append(TC.s("Hidden"));
    b.append('\n').append(TC.s("Click for more"));
    tip = b.toString();
  }

  private void hoverTip(GuiGraphicsExtractor g, int mx, int my) {
    var lines = tip.split("\n");
    int w = 0;
    for (var l : lines) w = Math.max(w, font.width(l));
    w = Math.min(w, Math.max(120, width / 3));
    var rows = new ArrayList<net.minecraft.util.FormattedCharSequence>();
    var tone = new ArrayList<Integer>();
    for (int i = 0; i < lines.length; i++)
      for (var r : font.split(Component.literal(lines[i]), w)) {
        rows.add(r);
        tone.add(i == 0 ? 0xffffe5b4 : i == lines.length - 1 && lines.length > 1 ? DIM : MUTED);
      }
    int h = rows.size() * 10 + 8;
    int x = Math.min(width - w - 16, mx + 12), y = Math.min(height - h - 4, my + 12);
    if (y < 4) y = 4;
    MapUi.glass(g, x, y, w + 10, h, false);
    for (int i = 0; i < rows.size(); i++) g.text(font, rows.get(i), x + 5, y + 4 + i * 10, tone.get(i), false);
  }

  private void toastLine(GuiGraphicsExtractor g) {
    if (System.nanoTime() > toastUntil || toast.isEmpty()) return;
    int w = font.width(toast) + 14;
    int x = (width - w) / 2, y = 30;
    MapUi.glass(g, x, y, w, 16, true);
    g.text(font, toast, x + 7, y + 4, INK, false);
  }

  // ------------------------------------------------------------------ the menu and the editor

  private void openMenu(int x, int y, List<Item> items) {
    menu = items;
    int w = 60;
    for (var it : items) w = Math.max(w, font.width(it.label()) + 30);
    menuW = Math.min(w, width / 2);
    menuX = Math.min(x, width - menuW - 6);
    menuY = Math.min(y, height - items.size() * 15 - 12);
    closeEditor();
  }

  private void drawMenu(GuiGraphicsExtractor g, int mx, int my) {
    int h = menu.size() * 15 + 6;
    MapUi.glass(g, menuX, menuY, menuW, h, true);
    for (int i = 0; i < menu.size(); i++) {
      var it = menu.get(i);
      int y = menuY + 3 + i * 15;
      boolean over = mx >= menuX + 2 && mx < menuX + menuW - 2 && my >= y && my < y + 15;
      if (over) g.fill(menuX + 2, y, menuX + menuW - 2, y + 15, 0x40ffffff);
      MapUi.glyph(g, it.glyph(), menuX + 5, y + 2, over ? GOLD : it.color());
      UiKit.shrunk(g, font, it.label(), menuX + 20, y + 4, menuW - 28, over ? 0xffffe5b4 : INK);
      modal.add(new Hit(menuX + 2, y, menuW - 4, 15, it.run(), null, ""));
    }
  }

  private void openMarkMenu(Marks.Mark m, int x, int y) {
    var items = new ArrayList<Item>();
    items.add(new Item(TC.s("Edit waypoint"), MapUi.G_PENCIL, MUTED, () -> openEditor(m.id(), m.dim(), m.x(), m.y(), m.z())));
    items.add(new Item(m.shown() ? TC.s("Hide") : TC.s("Show"), m.shown() ? MapUi.G_EYE_OFF : MapUi.G_EYE, MUTED, () -> AtlasClient.ask(AtlasNet.MarkAct.show(m.id(), !m.shown()))));
    items.add(new Item(TC.s("Centre the map here"), MapUi.G_LOCATE, MUTED, () -> {
      if (m.dim() != dim) switchTo(m.dim());
      flyTo(m.x() + .5, m.z() + .5);
    }));
    items.add(new Item(TC.s("Delete"), MapUi.G_TRASH, MapUi.RED, () -> AtlasClient.ask(AtlasNet.MarkAct.delete(m.id()))));
    openMenu(x, y, items);
  }

  private void openQuestMenu(AtlasNet.Info q, int x, int y) {
    var items = new ArrayList<Item>();
    boolean followed = AtlasClient.followed(q.id());
    items.add(new Item(followed ? TC.s("Stop following") : TC.s("Follow this quest"), MapUi.G_PIN, MUTED, () -> AtlasClient.ask(new AtlasNet.Act(AtlasNet.Act.FOLLOW, q.id(), 0, 0, 0))));
    var mk = questAt.get(q.id());
    if (mk != null)
      items.add(new Item(TC.s("Centre the map here"), MapUi.G_LOCATE, MUTED, () -> {
        if (mk.dim() != dim) switchTo(mk.dim());
        flyTo(mk.x(), mk.z());
      }));
    openMenu(x, y, items);
  }

  /** The menu of a marker (left or right click) or of the bare ground (right click). */
  private void contextMenu(int mx, int my, boolean onGround) {
    var items = new ArrayList<Item>();
    if (hover >= 0 && hover < markers.size()) {
      var m = markers.get(hover);
      switch (m.type()) {
        case MARK -> {
          var mk = Marks.find(AtlasClient.marks, m.ref());
          if (mk != null) {
            openMarkMenu(mk, mx, my);
            return;
          }
        }
        case QUEST -> items.add(new Item(m.followed() ? TC.s("Stop following") : TC.s("Follow this quest"), MapUi.G_PIN, MUTED, () -> AtlasClient.ask(new AtlasNet.Act(AtlasNet.Act.FOLLOW, m.id(), 0, 0, 0))));
        case NEMESIS -> {
          boolean tracked = AtlasClient.state.tracked().equals(m.id());
          items.add(new Item(tracked ? TC.s("Stop tracking") : TC.s("Track on the compass"), MapUi.G_ROSE, MUTED, () -> AtlasClient.ask(new AtlasNet.Act(tracked ? AtlasNet.Act.UNTRACK : AtlasNet.Act.TRACK, m.id(), 0, 0, 0))));
        }
        default -> {
        }
      }
      items.add(new Item(TC.s("Centre the map here"), MapUi.G_LOCATE, MUTED, () -> flyTo(m.x(), m.z())));
      int ax = (int) Math.floor(m.x()), az = (int) Math.floor(m.z()), ay = (int) m.y();
      items.add(new Item(TC.s("Place a waypoint here"), MapUi.G_PLUS, MUTED, () -> openEditor(0, dim, ax, ay, az)));
      openMenu(mx, my, items);
      return;
    }
    if (!hasHit || !onGround) return;
    int bx = (int) Math.floor(hit[0]), bz = (int) Math.floor(hit[2]), by = (int) hit[1];
    items.add(new Item(TC.s("Place a waypoint here"), MapUi.G_PLUS, MUTED, () -> openEditor(0, dim, bx, by, bz)));
    items.add(new Item(TC.s("Centre the map here"), MapUi.G_LOCATE, MUTED, () -> flyTo(bx + .5, bz + .5)));
    items.add(new Item(TC.s("Copy the coordinates"), MapUi.G_SCROLL, MUTED, () -> {
      Minecraft.getInstance().keyboardHandler.setClipboard(bx + " " + by + " " + bz);
      toast(TC.s("Copied: %s", bx + " " + by + " " + bz));
    }));
    openMenu(mx, my, items);
  }

  private void openEditor(int id, int d, int x, int y, int z) {
    editing = true;
    menu = null;
    editId = id;
    editDim = d;
    editX = x;
    editY = y;
    editZ = z;
    editMark = id == 0 ? null : Marks.find(AtlasClient.marks, id);
    editColor = editMark == null ? 0 : editMark.color();
    editIcon = editMark == null ? 0 : editMark.icon();
    nameBox.setValue(editMark == null ? "" : editMark.name());
    nameBox.setVisible(true);
    focus(nameBox);
    search.setFocused(false);
  }

  private void closeEditor() {
    editing = false;
    nameBox.setVisible(false);
    nameBox.setFocused(false);
  }

  private void saveEditor() {
    String name = nameBox.getValue();
    if (editId == 0) AtlasClient.ask(AtlasNet.MarkAct.add(editDim, editX, editY, editZ, name, editColor, editIcon));
    else AtlasClient.ask(AtlasNet.MarkAct.edit(editId, name, editColor, editIcon));
    closeEditor();
    DialogueClient.sound("journal.ink", .4f, 1.4f);
  }

  private void drawEditor(GuiGraphicsExtractor g, int mx, int my) {
    int w = 188, h = 172;
    int x = (width - w) / 2, y = Math.max(30, (height - h) / 2 - 10);
    g.fill(0, 0, width, height, 0x80000000);
    UiKit.window(g, MapUi.skin(), x, y, w, h);
    g.text(font, editId == 0 ? TC.s("New waypoint") : TC.s("Edit waypoint"), x + 9, y + 8, GOLD, false);
    UiKit.rule(g, MapUi.skin(), x + 9, y + 18, w - 18);
    int nx = x + 10, ny = y + 25;
    UiKit.searchBox(g, MapUi.skin(), nx - 3, ny - 4, w - 17, 17, nameBox.isFocused());
    nameBox.setX(nx);
    nameBox.setY(ny);
    nameBox.setWidth(w - 24);
    nameBox.setBordered(false);
    g.text(font, TC.s("Colour"), x + 8, y + 45, MUTED, false);
    for (int i = 0; i < Marks.COLORS.length; i++) {
      int cx = x + 8 + (i % 6) * 29, cy = y + 56 + (i / 6) * 14;
      boolean on = i == editColor, over = mx >= cx && mx < cx + 27 && my >= cy && my < cy + 12;
      g.fill(cx, cy, cx + 27, cy + 12, on ? INK : over ? MUTED : MapUi.skin().outline());
      g.fill(cx + 1, cy + 1, cx + 26, cy + 11, Marks.COLORS[i]);
      final int k = i;
      modal.add(new Hit(cx, cy, 27, 12, () -> editColor = k, null, ""));
    }
    g.text(font, TC.s("Icon"), x + 8, y + 87, MUTED, false);
    for (int i = 0; i < Marks.ICONS.length; i++) {
      int cx = x + 8 + (i % 6) * 29, cy = y + 98 + (i / 6) * 16;
      boolean on = i == editIcon, over = mx >= cx && mx < cx + 27 && my >= cy && my < cy + 15;
      MapUi.button(g, cx, cy, 27, 15, over, on);
      g.blit(RenderPipelines.GUI_TEXTURED, CompassHud.SMALL, cx + 9, cy + 2, Marks.ICONS[i] * CompassHud.CS, 0, CompassHud.CS, CompassHud.CS, CompassHud.SHEET_S, CompassHud.CS, Marks.COLORS[editColor]);
      final int k = i;
      modal.add(new Hit(cx, cy, 27, 15, () -> editIcon = k, null, ""));
    }
    int by = y + h - 20;
    String pos = "X " + editX + "  Z " + editZ + "  - " + T.tr(Atlas.DIM_SHORT[editDim]).getString();
    UiKit.shrunk(g, font, pos, x + 8, y + h - 34, w - 16, DIM);
    int bw = (w - 16 - 8) / 3;
    String del = TC.s("Delete");
    String[] labels = {editId == 0 ? TC.s("Place") : TC.s("Save"), editId == 0 ? TC.s("Cancel") : del, editId == 0 ? "" : TC.s("Cancel")};
    for (int i = 0; i < 3; i++) {
      if (labels[i].isEmpty()) continue;
      int bx = x + 8 + i * (bw + 4);
      boolean over = mx >= bx && mx < bx + bw && my >= by && my < by + 16;
      MapUi.button(g, bx, by, bw, 16, over, i == 0);
      UiKit.caption(g, font, labels[i], bx, by, bw, 16, i == 0 ? GOLD : labels[i].equals(del) ? MapUi.RED : INK);
      final int k = i;
      modal.add(new Hit(bx, by, bw, 16, () -> {
        if (k == 0) saveEditor();
        else if (k == 1 && editId != 0) {
          AtlasClient.ask(AtlasNet.MarkAct.delete(editId));
          closeEditor();
        } else closeEditor();
      }, null, ""));
    }
  }

  // ------------------------------------------------------------------ input

  @Override
  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    double mx = event.x(), my = event.y();
    lastMx = (int) mx;
    lastMy = (int) my;
    if (help) {
      help = false;
      return true;
    }
    if (menu != null) {
      for (int i = modal.size() - 1; i >= 0; i--) {
        var h = modal.get(i);
        if (h.at(mx, my)) {
          menu = null;
          if (event.button() == 0) h.left().run();
          return true;
        }
      }
      menu = null;
      return true;
    }
    if (editing) {
      if (nameBox.isVisible() && mx >= nameBox.getX() - 3 && mx < nameBox.getX() + nameBox.getWidth() + 3 && my >= nameBox.getY() - 3 && my < nameBox.getY() + 14) {
        focus(nameBox);
        nameBox.mouseClicked(event, twice);
        return true;
      }
      for (int i = modal.size() - 1; i >= 0; i--) {
        var h = modal.get(i);
        if (h.at(mx, my)) {
          if (event.button() == 0) h.left().run();
          return true;
        }
      }
      return true;
    }
    if (search.isVisible() && mx >= search.getX() - 4 && mx < search.getX() + search.getWidth() + 14 && my >= 6 && my < 24) {
      focus(search);
      search.mouseClicked(event, twice);
      return true;
    }
    if (search.isFocused()) search.setFocused(false);
    for (int i = hits.size() - 1; i >= 0; i--) {
      var h = hits.get(i);
      if (!h.at(mx, my)) continue;
      var run = event.button() == 0 ? h.left() : event.button() == 1 ? h.right() : null;
      if (run != null) run.run();
      return true;
    }
    pressX = mx;
    pressY = my;
    pressButton = event.button();
    dragged = false;
    vYaw = vPitch = vPanX = vPanY = 0;
    going = false;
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
    distTarget = cam.dist;
    going = false;
    attach();
    DialogueClient.sound("journal.ink", .3f, 1.2f);
  }

  @Override
  public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
    if (editing || menu != null) return true;
    if (search.isFocused() && pressButton < 0) return search.mouseDragged(event, dx, dy);
    if (pressButton < 0) return true;
    if (!dragged && Math.hypot(event.x() - pressX, event.y() - pressY) < 4) return true;
    dragged = true;
    if (pressButton == 0) {
      cam.yaw += (float) dx * 0.35f;
      if (!flat) cam.pitch = Math.clamp(cam.pitch + (float) dy * 0.25f, MapCamera.MIN_PITCH, MapCamera.MAX_PITCH);
      vYaw = (float) dx * 0.35f * 30f + vYaw * 0.5f;
      vPitch = (float) dy * 0.25f * 30f + vPitch * 0.5f;
      cam.touch();
    } else {
      cam.pan((float) dx, (float) dy);
      vPanX = (float) dx * 30f + vPanX * 0.5f;
      vPanY = (float) dy * 30f + vPanY * 0.5f;
    }
    return true;
  }

  @Override
  public boolean mouseReleased(MouseButtonEvent event) {
    if (event.button() == pressButton && !dragged) {
      if (pressButton == 0) click(event.x(), event.y());
      else if (pressButton == 1) contextMenu((int) event.x(), (int) event.y(), true);
    }
    if (dragged && pressButton == 0) {
      // a throw: whatever speed the last drag had carries on, and fades
      vYaw = Math.clamp(vYaw, -240f, 240f);
      vPitch = Math.clamp(vPitch, -120f, 120f);
    }
    if (dragged && pressButton == 1) {
      vPanX = Math.clamp(vPanX, -1800f, 1800f);
      vPanY = Math.clamp(vPanY, -1800f, 1800f);
    }
    pressButton = -1;
    return true;
  }

  /** A left click on the map: a marker opens its menu, the bare ground opens the editor for a new waypoint. */
  private void click(double mx, double my) {
    if (hover >= 0 && hover < markers.size()) {
      contextMenu((int) mx, (int) my, false);
      return;
    }
    if (hasHit) openEditor(0, dim, (int) Math.floor(hit[0]), (int) hit[1], (int) Math.floor(hit[2]));
  }

  @Override
  public boolean mouseScrolled(double mx, double my, double sx, double sy) {
    if (help) {
      helpScroll -= (float) sy * 22f;
      return true;
    }
    if (menu != null || editing) return true;
    if (panelTab >= 0 && mx >= px && mx < px + pw && my >= py && my < py + ph) {
      scroll[panelTab] = Math.clamp(scroll[panelTab] - (float) sy * 22f, 0, scrollMax[panelTab]);
      return true;
    }
    zoom((int) Math.signum(sy));
    return true;
  }

  @Override
  public boolean charTyped(CharacterEvent e) {
    if (nameBox.isFocused()) return nameBox.charTyped(e);
    if (search.isFocused()) return search.charTyped(e);
    return super.charTyped(e);
  }

  @Override
  public boolean keyPressed(KeyEvent e) {
    int k = e.key();
    if (editing) {
      if (k == 256) closeEditor();
      else if (k == 257 || k == 335) saveEditor();
      else nameBox.keyPressed(e);
      return true;
    }
    if (menu != null) {
      if (k == 256) menu = null;
      return true;
    }
    if (search.isFocused()) {
      if (k == 256 || k == 257 || k == 335) {
        if (k == 256 && !search.getValue().isEmpty()) search.setValue("");
        else search.setFocused(false);
        return true;
      }
      return search.keyPressed(e);
    }
    if (help) {
      if (k == 256 || k == 290 || AtlasMod.MAP.matches(e)) help = false;
      return true;
    }
    if (k == 256 || AtlasMod.MAP.matches(e)) {
      if (k == 256 && !search.getValue().isEmpty()) {
        search.setValue("");
        return true;
      }
      onClose();
      return true;
    }
    if (AtlasMod.MARK.matches(e)) {
      AtlasClient.ask(AtlasNet.MarkAct.here("", 0, 0));
      toast(TC.s("Waypoint placed where you stand."));
      return true;
    }
    float step = cam.dist * 0.04f;
    switch (k) {
      case 290 -> help = true; // F1
      case 258 -> panelTab = panelTab >= 0 ? -1 : P_QUESTS; // Tab
      case 47 -> focus(search); // /
      case 265 -> cam.pan(0, step * 6);
      case 264 -> cam.pan(0, -step * 6);
      case 263 -> cam.pan(step * 6, 0);
      case 262 -> cam.pan(-step * 6, 0);
      case 65 -> { // A
        cam.yaw -= 8;
        cam.touch();
      }
      case 68 -> { // D
        cam.yaw += 8;
        cam.touch();
      }
      case 61, 334 -> zoom(1);
      case 45, 333 -> zoom(-1);
      default -> {
        if (k >= 49 && k <= 53) switchTo(TABS[k - 49]);
        else return super.keyPressed(e);
      }
    }
    return true;
  }
}
