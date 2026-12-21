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

  /** One line of the table. kind: 0 section heading, 1 switch, 2 slider, 3 choice, 4 information (a value text, no control). */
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
    rows.add(sw(T.n("Keep the vanilla bars"), AtlasConfig.VANILLA_BARS));
    rows.add(sw(T.n("Hide the experience bar"), AtlasConfig.HIDE_XP));
    rows.add(head(T.n("Map")));
    rows.add(choice(T.n("Quality"), AtlasConfig.MAP_QUALITY, AtlasConfig.Quality.values(), T.n("Low"), T.n("Medium"), T.n("High")));
    rows.add(choice(T.n("Names"), AtlasConfig.MAP_LABELS, AtlasOptions.Declutter.values(), T.n("Few"), T.n("Normal"), T.n("Many")));
    rows.add(slider(T.n("Terrain memory"), AtlasConfig.MAP_CACHE_MB, 8, 512, 8, " MB"));
    rows.add(slider(T.n("Disk cache"), AtlasConfig.MAP_DISK_MB, 8, 2048, 32, " MB"));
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
    MapUi.glass(g, px, py, pw, ph, false);
    g.text(font, MapUi.fit(font, TC.s("Compass and map options"), pw - 16), px + 8, py + 6, GOLD, false);
    g.fill(px + 6, py + 17, px + pw - 6, py + 18, MapUi.EDGE);
    g.enableScissor(px + 1, listTop - 2, px + pw - 1, listBottom);
    int cx = px + pw - 10 - CW;
    for (int i = 0; i < rows.size(); i++) {
      int y = listTop + i * RH - scroll;
      if (y + RH < listTop - 2 || y > listBottom) continue;
      var r = rows.get(i);
      boolean over = r.kind() != 0 && r.kind() != 4 && mx >= px + 4 && mx < px + pw - 8 && my >= y && my < y + RH && my >= listTop && my < listBottom;
      if (r.kind() == 0) {
        g.text(font, MapUi.fit(font, TC.s(r.label()), pw - 24), px + 8, y + 3, GOLD, false);
        g.fill(px + 8, y + RH - 2, px + pw - 8, y + RH - 1, 0x40e3ad66);
        continue;
      }
      if (over) g.fill(px + 4, y, px + pw - 8, y + RH, 0x30ffffff);
      g.text(font, MapUi.fit(font, TC.s(r.label()), cx - px - 14), px + 10, y + 3, over ? INK : 0xffd8cdbd, false);
      int v = r.get() == null ? 0 : r.get().getAsInt();
      switch (r.kind()) {
        case 1 -> MapUi.box(g, cx + CW - 9, y + 2, v == 1, over);
        case 2 -> {
          int tw = 46, tx = cx + CW - tw;
          String text = v + r.unit();
          g.text(font, text, tx - 4 - font.width(text), y + 3, MUTED, false);
          g.fill(tx, y + 6, tx + tw, y + 8, 0xff3a2e48);
          int hx = tx + (v - r.min()) * (tw - 4) / Math.max(1, r.max() - r.min());
          g.fill(hx, y + 2, hx + 4, y + 12, over || dragRow == i ? GOLD : 0xffb89878);
        }
        case 3 -> {
          MapUi.button(g, cx, y + 1, CW, RH - 2, over, false);
          String name = TC.s(r.names()[Math.clamp(v, 0, r.names().length - 1)]);
          g.centeredText(font, MapUi.fit(font, name, CW - 8), cx + CW / 2, y + 3, over ? INK : MUTED);
        }
        default -> g.text(font, MapUi.fit(font, r.names()[0], CW), cx + CW - Math.min(CW, font.width(r.names()[0])), y + 3, MUTED, false);
      }
    }
    g.disableScissor();
    MapUi.scrollbar(g, px + pw - 6, listTop, listBottom - listTop, scroll, scrollMax, listBottom - listTop);
    int by = py + ph - 20, bw = (pw - 24) / 2;
    boolean o1 = mx >= px + 8 && mx < px + 8 + bw && my >= by && my < by + 16, o2 = mx >= px + 16 + bw && mx < px + 16 + 2 * bw && my >= by && my < by + 16;
    MapUi.button(g, px + 8, by, bw, 16, o1, false);
    g.centeredText(font, MapUi.fit(font, TC.s("Restore the defaults"), bw - 6), px + 8 + bw / 2, by + 4, o1 ? INK : MUTED);
    MapUi.button(g, px + 16 + bw, by, bw, 16, o2, false);
    g.centeredText(font, MapUi.fit(font, TC.s("Done"), bw - 6), px + 16 + bw + bw / 2, by + 4, o2 ? INK : MUTED);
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
