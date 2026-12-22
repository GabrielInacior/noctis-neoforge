package br.noctis;

import java.util.ArrayList;
import java.util.List;
import java.util.function.IntConsumer;
import java.util.function.IntSupplier;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * The options of the compass and the map in one screen (docs/ATLAS.md section 12), reachable from the map (the cog next to the search box, key P), from
 * the pause menu, from the mod list and from a key that has no default. Every row writes the client setting at once and the HUD reads it on the next frame,
 * so the compass drawn behind the screen is the live preview (the panel stays clear of the strip, above or below it by the position setting). The
 * screen is immediate mode like the map: rows are one table, the geometry is computed each frame from the window, so no layout can leave a dead row.
 * Nothing here talks to a server; the options only change what this client draws.
 */
final class AtlasOptionsScreen extends Screen {
  private static final int RH = 14, CW = 96, INK = MapUi.INK, MUTED = MapUi.MUTED, DIM = MapUi.DIM, GOLD = MapUi.GOLD;

  /**
   * One line of the table. kind: 0 section heading, 1 switch, 2 slider, 3 choice, 4 information (a value text, no control), 5 a slice of a preview (label names the
   * preview, {@code min} is the slice, {@code max} the number of slices: a preview is several rows tall, drawn in pieces so the table keeps one height for every row).
   */
  private record Row(int kind, String label, IntSupplier get, IntConsumer set, int min, int max, int step, String unit, String[] names, Runnable reset) {}

  private final Screen parent;
  private final List<Row> rows = new ArrayList<>();
  private int scroll, scrollMax, px, py, pw, ph, listTop, listBottom, dragRow = -1;

  AtlasOptionsScreen(Screen parent) {
    super(Component.literal(TC.s("Compass and map options")));
    this.parent = parent;
    build();
  }

  // ------------------------------------------------------------------ the table

  private static Row head(String label) {
    return new Row(0, label, null, null, 0, 0, 0, "", null, null);
  }

  private static Row sw(String label, ModConfigSpec.BooleanValue v) {
    return new Row(1, label, () -> AtlasConfig.get(v, v.getDefault()) ? 1 : 0, x -> AtlasConfig.put(v, x == 1), 0, 1, 1, "", null, () -> AtlasConfig.put(v, v.getDefault()));
  }

  private static Row slider(String label, ModConfigSpec.IntValue v, int min, int max, int step, String unit) {
    return new Row(2, label, () -> AtlasConfig.get(v, v.getDefault()), x -> AtlasConfig.put(v, Math.clamp(x, min, max)), min, max, step, unit, null, () -> AtlasConfig.put(v, v.getDefault()));
  }

  private static <E extends Enum<E>> Row choice(String label, ModConfigSpec.EnumValue<E> v, E[] values, String... names) {
    return new Row(3, label, () -> AtlasConfig.get(v, v.getDefault()).ordinal(), x -> AtlasConfig.put(v, values[Math.floorMod(x, values.length)]), 0, values.length - 1, 1, "", names, () -> AtlasConfig.put(v, v.getDefault()));
  }

  private static Row filterBit(String label, int bit) {
    return new Row(1, label, () -> AtlasFilter.on(AtlasConfig.filters(), bit) ? 1 : 0, x -> AtlasConfig.filters(AtlasConfig.filters() & ~(1L << bit) | (long) x << bit), 0, 1, 1, "", null,
        () -> AtlasConfig.filters(AtlasConfig.filters() & ~(1L << bit) | (AtlasFilter.DEFAULT & 1L << bit)));
  }

  private static List<Row> preview(String id, int rows) {
    var l = new ArrayList<Row>();
    for (int i = 0; i < rows; i++) l.add(new Row(5, id, null, null, i, rows, 0, "", null, null));
    return l;
  }

  /** Rows of the beacon preview and of the plate preview. */
  static final int BEACON_ROWS = 5, PLATE_ROWS = 2;

  private static Row key(String label, net.minecraft.client.KeyMapping k) {
    return new Row(4, label, null, null, 0, 0, 0, "", new String[] {k.getTranslatedKeyMessage().getString()}, null);
  }

  private void build() {
    rows.add(head(T.n("Compass")));
    rows.add(sw(T.n("Show the compass"), AtlasConfig.COMPASS));
    rows.add(choice(T.n("Position"), AtlasConfig.COMPASS_PLACE, AtlasConfig.Place.values(), T.n("Top"), T.n("Bottom")));
    rows.add(slider(T.n("Width"), AtlasConfig.COMPASS_WIDTH, 15, 70, 1, "%"));
    rows.add(slider(T.n("Opacity"), AtlasConfig.COMPASS_OPACITY, 25, 100, 5, "%"));
    rows.add(choice(T.n("Icon style"), AtlasConfig.COMPASS_STYLE, AtlasOptions.Style.values(), T.n("Skyrim (white)"), T.n("Coloured")));
    rows.add(sw(T.n("Colour dot under waypoints"), AtlasConfig.COMPASS_DOT));
    rows.add(choice(T.n("Distances"), AtlasConfig.COMPASS_DISTANCES, AtlasOptions.Distances.values(), T.n("Off"), T.n("Followed quest"), T.n("Every marker")));
    rows.add(choice(T.n("Blood Level"), AtlasConfig.BLOOD_LEVEL, AtlasOptions.Side.values(), T.n("Off"), T.n("Right of the strip"), T.n("Left of the strip")));
    rows.add(head(T.n("The compass shows")));
    rows.add(sw(T.n("Quest places"), AtlasConfig.COMPASS_QUESTS));
    rows.add(sw(T.n("Discovered places"), AtlasConfig.COMPASS_PLACES));
    rows.add(slider(T.n("Places at once"), AtlasConfig.COMPASS_LOCATIONS, 0, 8, 1, ""));
    rows.add(sw(T.n("The Nemesis you track"), AtlasConfig.COMPASS_NEMESIS));
    rows.add(sw(T.n("Your waypoints"), AtlasConfig.COMPASS_MARKS));
    rows.add(sw(T.n("Where you fell, your bed"), AtlasConfig.COMPASS_DEATH));
    rows.add(sw(T.n("The Discovered line"), AtlasConfig.DISCOVERY_LINE));
    rows.add(sw(T.n("Title when a place is found"), Config.PLACE_TITLES));
    rows.add(head(T.n("In the world")));
    rows.add(sw(T.n("Waypoint beacons"), AtlasConfig.WORLD_MARKS));
    rows.add(slider(T.n("Beacons at once"), AtlasConfig.WORLD_MARKS_MAX, 1, 16, 1, ""));
    rows.add(slider(T.n("Beacons fade out by"), AtlasConfig.WORLD_MARKS_FADE, 300, 5000, 100, " m"));
    rows.addAll(preview("beacons", BEACON_ROWS));
    rows.add(sw(T.n("Make a waypoint where you fall"), AtlasConfig.DEATH_MARK));
    rows.add(choice(T.n("Pact power plate"), AtlasConfig.POWER_PLATE, AtlasOptions.Plate.values(), T.n("Left"), T.n("Right"), T.n("Off")));
    rows.addAll(preview("plate", PLATE_ROWS));
    rows.add(sw(T.n("Keep the vanilla bars"), AtlasConfig.VANILLA_BARS));
    rows.add(sw(T.n("Hide the experience bar"), AtlasConfig.HIDE_XP));
    rows.add(head(T.n("Map")));
    rows.add(choice(T.n("Quality"), AtlasConfig.MAP_QUALITY, AtlasConfig.Quality.values(), T.n("Low"), T.n("Medium"), T.n("High")));
    rows.add(choice(T.n("Names"), AtlasConfig.MAP_LABELS, AtlasOptions.Declutter.values(), T.n("Few"), T.n("Normal"), T.n("Many")));
    rows.add(slider(T.n("Terrain memory"), AtlasConfig.MAP_CACHE_MB, 8, 512, 8, " MB"));
    rows.add(slider(T.n("Disk cache"), AtlasConfig.MAP_DISK_MB, 8, 2048, 32, " MB"));
    rows.add(sw(T.n("Real blocks in 3D"), AtlasConfig.MAP_VOXELS));
    rows.add(slider(T.n("3D detail"), AtlasConfig.MAP_DETAIL, 50, 200, 25, "%"));
    rows.add(filterBit(T.n("Structure models"), AtlasFilter.MODELS));
    rows.add(sw(T.n("Hide the icon on a close model"), AtlasConfig.MODEL_HIDES_ICON));
    rows.add(filterBit(T.n("Grid at the start"), AtlasFilter.GRID));
    rows.add(filterBit(T.n("Fog of war at the start"), AtlasFilter.FOG));
    rows.add(sw(T.n("Key hints bar"), AtlasConfig.MAP_HINTS));
    rows.add(sw(T.n("Open the side panel"), AtlasConfig.MAP_PANEL));
    rows.add(head(T.n("Keys (change them in Controls)")));
    rows.add(key(T.n("Open the map"), AtlasMod.MAP));
    rows.add(key(T.n("Show or hide the compass"), AtlasMod.COMPASS));
    rows.add(key(T.n("Waypoint where you stand"), AtlasMod.MARK));
    rows.add(key(T.n("Follow or unfollow quest"), AtlasMod.FOLLOW));
    rows.add(key(T.n("These options"), AtlasMod.OPTIONS));
  }

  /** Scrolls so that a row is at the top of the list (the capture scene). */
  void scrollTo(int row) {
    scroll = row * RH;
  }

  int rowCount() {
    return rows.size();
  }

  // ------------------------------------------------------------------ geometry

  private void layout() {
    pw = Math.min(290, width - 12);
    px = (width - pw) / 2;
    // clear of the compass: the strip is at the top (about 40 pixels with its distance text) or just over the hotbar
    boolean bottom = AtlasConfig.place() == AtlasConfig.Place.BOTTOM;
    int top = bottom ? 8 : 40, bot = bottom ? height - 72 : height - 8;
    py = top;
    ph = Math.max(110, bot - top);
    listTop = py + 24;
    listBottom = py + ph - 24;
    scrollMax = Math.max(0, rows.size() * RH - (listBottom - listTop));
    scroll = Math.clamp(scroll, 0, scrollMax);
  }

  @Override
  public boolean isPauseScreen() {
    return false;
  }

  /** No dimming and no blur: the world and the compass behind the panel are the preview. */
  @Override
  public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {}

  @Override
  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    layout();
    UiKit.window(g, MapUi.skin(), px, py, pw, ph);
    UiKit.shrunk(g, font, TC.s("Compass and map options"), px + 9, py + 8, pw - 18, GOLD);
    UiKit.rule(g, MapUi.skin(), px + 9, py + 18, pw - 18);
    g.enableScissor(px + 1, listTop - 2, px + pw - 1, listBottom);
    int cx = px + pw - 10 - CW;
    for (int i = 0; i < rows.size(); i++) {
      int y = listTop + i * RH - scroll;
      if (y + RH < listTop - 2 || y > listBottom) continue;
      var r = rows.get(i);
      if (r.kind() == 5) {
        g.enableScissor(px + 1, Math.max(y, listTop), px + pw - 1, Math.min(y + RH, listBottom));
        preview(g, r.label(), px + 8, y - r.min() * RH, pw - 16, r.min());
        g.disableScissor();
        continue;
      }
      boolean over = r.kind() != 0 && r.kind() != 4 && mx >= px + 4 && mx < px + pw - 8 && my >= y && my < y + RH && my >= listTop && my < listBottom;
      if (r.kind() == 0) {
        UiKit.shrunk(g, font, TC.s(r.label()), px + 8, y + 3, pw - 24, GOLD);
        UiKit.rule(g, MapUi.skin(), px + 8, y + RH - 2, pw - 16);
        continue;
      }
      if (over) UiKit.row(g, MapUi.skin(), px + 4, y, pw - 12, RH, false, true);
      UiKit.shrunk(g, font, TC.s(r.label()), px + 10, y + 3, cx - px - 14, over ? INK : MapUi.skin().text());
      int v = r.get() == null ? 0 : r.get().getAsInt();
      switch (r.kind()) {
        case 1 -> MapUi.box(g, cx + CW - 9, y + 2, v == 1, over);
        case 2 -> {
          int tw = 46, tx = cx + CW - tw;
          String text = v + r.unit();
          g.text(font, text, tx - 4 - font.width(text), y + 3, MUTED, false);
          UiKit.bar(g, MapUi.skin(), tx, y + 6, tw, 2, (v - r.min()) / (double) Math.max(1, r.max() - r.min()), MapUi.skin().metal());
          int hx = tx + (v - r.min()) * (tw - 4) / Math.max(1, r.max() - r.min());
          UiKit.part(g, MapUi.skin(), over || dragRow == i ? UiKit.Part.BUTTON_HOVER : UiKit.Part.BUTTON, hx - 1, y + 2, 6, 11);
        }
        case 3 -> {
          MapUi.button(g, cx, y + 1, CW, RH - 2, over, false);
          String name = TC.s(r.names()[Math.clamp(v, 0, r.names().length - 1)]);
          UiKit.caption(g, font, name, cx, y, CW, 14, over ? INK : MUTED);
        }
        default -> UiKit.shrunk(g, font, r.names()[0], cx + CW - Math.min(CW, font.width(r.names()[0])), y + 3, CW, MUTED);
      }
    }
    g.disableScissor();
    MapUi.scrollbar(g, px + pw - 6, listTop, listBottom - listTop, scroll, scrollMax, listBottom - listTop);
    int by = py + ph - 20, bw = (pw - 24) / 2;
    boolean o1 = mx >= px + 8 && mx < px + 8 + bw && my >= by && my < by + 16, o2 = mx >= px + 16 + bw && mx < px + 16 + 2 * bw && my >= by && my < by + 16;
    MapUi.button(g, px + 8, by, bw, 16, o1, false);
    UiKit.caption(g, font, TC.s("Restore the defaults"), px + 8, by, bw, 16, o1 ? INK : MUTED);
    MapUi.button(g, px + 16 + bw, by, bw, 16, o2, false);
    UiKit.caption(g, font, TC.s("Done"), px + 16 + bw, by, bw, 16, o2 ? INK : MUTED);
  }

  // ------------------------------------------------------------------ previews

  /**
   * A preview drawn in slices: this is slice {@code part} of the block whose top left is ({@code x}, {@code y0}); the scissor of the list cuts what does not belong
   * to the row. The beacons are drawn by the same code as in the world ({@link WorldMarks#beacon}) with the fade of the setting; the plate by a hotbar drawn small.
   */
  private void preview(GuiGraphicsExtractor g, String id, int x, int y0, int w, int part) {
    if (id.equals("beacons")) beacons(g, x, y0, w);
    else plate(g, x, y0, w);
  }

  private void beacons(GuiGraphicsExtractor g, int x, int y0, int w) {
    int h = BEACON_ROWS * RH - 2;
    g.fillGradient(x, y0, x + w, y0 + h, 0xff1c1a34, 0xff0d0b18);
    int ground = y0 + 54;
    g.fill(x, ground, x + w, ground + 1, 0xff3a2e48);
    int to = AtlasOptions.clampFade(AtlasConfig.worldMarksFade()), from = AtlasOptions.fadeFrom(to);
    int[] dist = {60, (from + to) / 2, to};
    int[] icon = {Atlas.I_CUSTOM, Atlas.I_QUEST, Atlas.I_CUSTOM};
    int[] col = {0xff6fe0c0, 0xffffd86a, 0xff6fe0c0};
    boolean on = AtlasConfig.worldMarks();
    for (int i = 0; i < 3; i++) {
      int sx = x + w * (2 * i + 1) / 6, sy = y0 + 10;
      int alpha = WorldMarks.fade(dist[i], from, to);
      WorldMarks.beacon(g, sx, sy, ground, y0 + 1, ground, icon[i], col[i], alpha);
      if (i == 1) WorldMarks.plate(g, font, sx, sy, TC.s("Waypoint"), MapUi.distance(dist[i]), alpha);
      g.centeredText(font, MapUi.distance(dist[i]), sx, ground + 4, i == 1 ? MUTED : DIM);
    }
    if (!on) {
      g.fill(x, y0, x + w, y0 + h, 0xb0100a14);
      g.centeredText(font, TC.s("Off"), x + w / 2, y0 + h / 2 - 4, MUTED);
    }
  }

  private void plate(GuiGraphicsExtractor g, int x, int y0, int w) {
    int h = PLATE_ROWS * RH - 2;
    g.fill(x, y0, x + w, y0 + h, 0xff100c1c);
    int cx = x + w / 2, bw = 91, by = y0 + h / 2 - 5;
    g.fill(cx - bw / 2 - 1, by - 1, cx + bw / 2 + 1, by + 11, 0xff4a3e5a);
    g.fill(cx - bw / 2, by, cx + bw / 2, by + 10, 0xff241c30);
    for (int i = 1; i < 9; i++) g.fill(cx - bw / 2 + i * bw / 9, by, cx - bw / 2 + i * bw / 9 + 1, by + 10, 0xff4a3e5a);
    var side = AtlasConfig.plate();
    if (side == AtlasOptions.Plate.OFF) {
      g.text(font, TC.s("Off"), cx + bw / 2 + 8, by + 1, DIM, false);
      return;
    }
    int px0 = side == AtlasOptions.Plate.LEFT ? cx - bw / 2 - 4 - 28 : cx + bw / 2 + 4;
    g.fill(px0 - 1, by - 1, px0 + 29, by + 11, 0xffb89878);
    g.fill(px0, by, px0 + 28, by + 10, 0xff3a1424);
    g.fill(px0 + 3, by + 3, px0 + 17, by + 7, 0xffd03a52);
    g.fill(px0 + 19, by + 3, px0 + 25, by + 7, 0xffe3ad66);
  }

  // ------------------------------------------------------------------ input

  private int rowAt(double my) {
    if (my < listTop || my >= listBottom) return -1;
    int i = (int) (my - listTop + scroll) / RH;
    return i >= 0 && i < rows.size() ? i : -1;
  }

  private void slide(Row r, double mx) {
    int tw = 46, tx = px + pw - 10 - tw;
    double f = Math.clamp((mx - tx - 2) / (tw - 4), 0, 1);
    int v = r.min() + (int) Math.round(f * (r.max() - r.min()) / r.step()) * r.step();
    r.set().accept(Math.clamp(v, r.min(), r.max()));
    AtlasClient.version++;
  }

  @Override
  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    layout();
    double mx = event.x(), my = event.y();
    int by = py + ph - 20, bw = (pw - 24) / 2;
    if (my >= by && my < by + 16) {
      if (mx >= px + 8 && mx < px + 8 + bw) {
        for (var r : rows) if (r.reset() != null) r.reset().run();
        AtlasClient.version++;
      } else if (mx >= px + 16 + bw && mx < px + 16 + 2 * bw) onClose();
      return true;
    }
    int i = rowAt(my);
    if (i < 0 || mx < px + 4 || mx >= px + pw - 8) return true;
    var r = rows.get(i);
    int v = r.get() == null ? 0 : r.get().getAsInt();
    switch (r.kind()) {
      case 1 -> {
        r.set().accept(1 - v);
        AtlasClient.version++;
      }
      case 3 -> {
        r.set().accept(Math.floorMod(v + (event.button() == 1 ? -1 : 1), r.max() + 1));
        AtlasClient.version++;
      }
      case 2 -> {
        dragRow = i;
        slide(r, mx);
      }
      default -> {}
    }
    return true;
  }

  @Override
  public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
    if (dragRow >= 0 && dragRow < rows.size()) slide(rows.get(dragRow), event.x());
    return true;
  }

  @Override
  public boolean mouseReleased(MouseButtonEvent event) {
    dragRow = -1;
    return true;
  }

  @Override
  public boolean mouseScrolled(double mx, double my, double sx, double sy) {
    scroll = Math.clamp(scroll - (int) Math.signum(sy) * RH * 2, 0, scrollMax);
    return true;
  }

  @Override
  public boolean keyPressed(KeyEvent e) {
    if (e.key() == AtlasMod.OPTIONS.getKey().getValue() && e.key() > 0) {
      onClose();
      return true;
    }
    return super.keyPressed(e);
  }

  @Override
  public void onClose() {
    Minecraft.getInstance().setScreen(parent);
  }
}
