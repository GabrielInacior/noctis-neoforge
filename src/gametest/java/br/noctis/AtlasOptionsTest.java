package br.noctis;

import static br.noctis.AtlasTest.check;

/** The options of the compass and the map (docs/ATLAS.md section 12): defaults, clamps, and the gates that make a switched off compass or beacon cost nothing. */
final class AtlasOptionsTest {
  private AtlasOptionsTest() {}

  static void run() {
    defaults();
    sizes();
    gates();
    fades();
    icons();
    plate();
    follow();
    mapIcons();
  }

  private static void plate() {
    check(AtlasConfig.POWER_PLATE.getDefault() == AtlasOptions.Plate.LEFT && AtlasConfig.DEATH_MARK.getDefault(), "The power plate stays left of the hotbar and the death mark is on by default");
    // 640 wide: the hotbar spans 229..411; the plate is 56 wide
    check(AtlasOptions.plateX(640, AtlasOptions.Plate.LEFT, 0, 0, false) == 169, "Left: right against the hotbar when the offhand slot is empty");
    check(AtlasOptions.plateX(640, AtlasOptions.Plate.LEFT, 30, 0, false) == 139, "Left: past the offhand slot of a right-handed player");
    check(AtlasOptions.plateX(640, AtlasOptions.Plate.RIGHT, 30, 24, false) == 441, "Right: past the attack indicator of a right-handed player");
    check(AtlasOptions.plateX(640, AtlasOptions.Plate.RIGHT, 30, 0, true) == 447, "Right: past the offhand slot of a left-handed player");
    check(AtlasOptions.plateX(300, AtlasOptions.Plate.LEFT, 30, 0, false) == -1 && AtlasOptions.plateX(300, AtlasOptions.Plate.RIGHT, 30, 24, false) == -1, "A narrow window has no room beside the hotbar: the plate moves up");
    for (int w = 200; w < 1000; w += 7)
      for (var side : new AtlasOptions.Plate[] {AtlasOptions.Plate.LEFT, AtlasOptions.Plate.RIGHT}) {
        int x = AtlasOptions.plateX(w, side, 30, 24, false);
        check(x == -1 || x >= 3 && x + 56 <= w - 3, "The plate is on the screen at width " + w + " " + side);
      }
  }

  private static void follow() {
    var none = AtlasNet.State.none();
    check(AtlasOptions.followTarget(none) == null, "Nothing to follow, nothing to do");
    var two = new AtlasNet.State(java.util.List.of(), java.util.List.of(new AtlasNet.Info("a", 1), new AtlasNet.Info("b", 2)), "", java.util.List.of());
    var t = AtlasOptions.followTarget(two);
    check(t != null && t[0].equals("a") && t[1].equals("start"), "With none followed the key follows the first live quest");
    var one = new AtlasNet.State(java.util.List.of("b", "a"), two.quests(), "", java.util.List.of());
    t = AtlasOptions.followTarget(one);
    check(t != null && t[0].equals("b") && t[1].equals("stop"), "With some followed the key stops following the focused one (the first)");
  }

  private static void mapIcons() {
    var cathedral = Atlas.place(Atlas.type("noctis", "blood_cathedral"));
    var mine = Atlas.place(Atlas.type("noctis", "silver_mine"));
    var town = Atlas.place(Atlas.type("noctis", "vesper_town"));
    check(Atlas.mapIconFor(cathedral, 0) == Atlas.V_CATHEDRAL && Atlas.art(Atlas.V_CATHEDRAL) == Atlas.A_CATHEDRAL, "A cathedral has its own picture on the map");
    check(Atlas.mapIconFor(mine, -1) == Atlas.V_MINE && Atlas.art(Atlas.V_MINE) == Atlas.A_MINE, "A mine has its own picture on the map");
    check(Atlas.mapIconFor(town, 0) == Atlas.iconFor(town, 0), "Other places keep the icon of their kind");
    check(Atlas.iconFor(cathedral, 0) < Atlas.I_COUNT && Atlas.iconFor(mine, -1) < Atlas.I_COUNT, "The compass keeps icons that have a cell on its sheet");
    check(Atlas.V_CATHEDRAL >= Atlas.I_COUNT && Atlas.V_MINE >= Atlas.I_COUNT, "The map-only icons cannot be mistaken for a compass icon");
    check(Atlas.A_CATHEDRAL < Atlas.A_COUNT && Atlas.A_MINE < Atlas.A_COUNT && Atlas.A_FLAG < Atlas.A_COUNT && Atlas.A_LAYERS < Atlas.A_COUNT && Atlas.A_SEARCH < Atlas.A_COUNT, "Every picture is a cell of the sheet");
  }

  private static void defaults() {
    check(AtlasConfig.COMPASS.getDefault() && AtlasConfig.COMPASS_QUESTS.getDefault() && AtlasConfig.COMPASS_PLACES.getDefault() && AtlasConfig.COMPASS_NEMESIS.getDefault()
        && AtlasConfig.COMPASS_MARKS.getDefault() && AtlasConfig.COMPASS_DEATH.getDefault(), "The compass and every kind of marker on it are on by default");
    check(!AtlasConfig.WORLD_MARKS.getDefault(), "The beacons in the world are off by default (owner decision, opt-in)");
    check(!AtlasConfig.VANILLA_BARS.getDefault() && !AtlasConfig.HIDE_XP.getDefault(), "The vanilla bars are left to the compass by default and the experience bar is not hidden");
    check(AtlasConfig.COMPASS_STYLE.getDefault() == AtlasOptions.Style.SKYRIM && !AtlasConfig.COMPASS_DOT.getDefault(), "The compass is white (Skyrim style) with no colour dot by default");
    check(AtlasConfig.COMPASS_DISTANCES.getDefault() == AtlasOptions.Distances.FOCUS, "Only the followed quest has a distance by default");
    check(AtlasConfig.BLOOD_LEVEL.getDefault() == AtlasOptions.Side.RIGHT && AtlasConfig.MAP_LABELS.getDefault() == AtlasOptions.Declutter.NORMAL, "Blood Level on the right, normal label density");
    check(AtlasConfig.COMPASS_OPACITY.getDefault() == 100 && AtlasConfig.COMPASS_WIDTH.getDefault() == 34 && AtlasConfig.WORLD_MARKS_FADE.getDefault() == 1500, "Opacity 100, 34 percent wide, beacons faint at 1500 blocks");
    check(AtlasOptions.Declutter.FEW.labels < AtlasOptions.Declutter.NORMAL.labels && AtlasOptions.Declutter.NORMAL.labels < AtlasOptions.Declutter.MANY.labels, "The label densities are ordered");
  }

  private static void sizes() {
    // a share of the screen, kept between the limits and short of the screen edges
    check(AtlasOptions.stripWidth(34, 640) == 216, "34 percent of a 640 pixel GUI is 216: " + AtlasOptions.stripWidth(34, 640));
    check(AtlasOptions.stripWidth(70, 4000) == AtlasOptions.MAX_STRIP, "never wider than the baked picture");
    check(AtlasOptions.stripWidth(15, 400) == AtlasOptions.MIN_STRIP, "never narrower than 140 pixels on a normal window");
    check(AtlasOptions.stripWidth(34, 100) <= 60 && AtlasOptions.stripWidth(34, 100) % 2 == 0, "a tiny window shrinks it and the width stays even");
    check(AtlasOptions.stripWidth(-5, 640) == AtlasOptions.stripWidth(15, 640) && AtlasOptions.stripWidth(900, 640) == AtlasOptions.stripWidth(70, 640), "out of range settings are clamped");
    check(AtlasOptions.opacity(100) == 255 && AtlasOptions.opacity(0) == 25 * 255 / 100 && AtlasOptions.opacity(500) == 255, "opacity runs from a quarter to whole");
    check(AtlasOptions.fade(200, 255) == 200 && AtlasOptions.fade(200, 128) == 100, "opacity scales an alpha");
  }

  private static void gates() {
    // compass off: false whatever the rest says, for all 32 combinations (the setting is the first test)
    boolean offAlways = true, onNeeds = true;
    for (int m = 0; m < 32; m++) {
      boolean world = (m & 1) != 0, screen = (m & 2) != 0, preview = (m & 4) != 0, hide = (m & 8) != 0, cam = (m & 16) != 0;
      offAlways &= !AtlasOptions.compassActive(false, world, screen, preview, hide, cam);
      boolean want = world && (!screen || preview) && !hide && cam;
      onNeeds &= AtlasOptions.compassActive(true, world, screen, preview, hide, cam) == want;
      offAlways &= !AtlasOptions.beaconsActive(false, world, screen, hide, cam);
      onNeeds &= AtlasOptions.beaconsActive(true, world, screen, hide, cam) == (world && !screen && !hide && cam);
    }
    check(offAlways, "A compass or a beacon that is switched off is never drawn, in any of 32 situations");
    check(onNeeds, "When on, they draw in a world with no screen (the compass also over its own options screen, as the preview), no F1 and the player's camera");
    check(AtlasOptions.vanillaBars(true) && !AtlasOptions.vanillaBars(false), "The vanilla bars switch is the setting");
  }

  private static void icons() {
    var castle = Atlas.place(Atlas.type("noctis", "vesper_castle"));
    var town = Atlas.place(Atlas.type("noctis", "vesper_town"));
    check(castle != null && town != null && castle.kind() == Atlas.Kind.CASTLE && town.kind() == Atlas.Kind.TOWN, "The test places exist");
    if (castle == null || town == null) return;
    int v = Atlas.iconFor(castle, 0), w = Atlas.iconFor(castle, 1), h = Atlas.iconFor(castle, 2), none = Atlas.iconFor(castle, -1);
    check(v == Atlas.I_V_CASTLE && w == Atlas.I_W_DEN && h == Atlas.I_H_POST && none == Atlas.I_CASTLE, "A castle takes the shape of its culture, and the plain castle when nobody holds it");
    check(v != w && w != h && v != h && v != Atlas.I_CASTLE && w != Atlas.I_CASTLE && h != Atlas.I_CASTLE, "The four castle icons are four different shapes");
    check(Atlas.iconFor(town, 0) == Atlas.I_TOWN && Atlas.iconFor(town, 2) == Atlas.I_TOWN, "A town keeps its icon under any realm (the colour says who holds it)");
    var boss = Atlas.place(Atlas.type("noctis", "blood_citadel"));
    check(boss != null && Atlas.iconFor(boss, 1) == Atlas.I_BOSS && Atlas.iconFor(boss, -1) == Atlas.I_BOSS, "A boss arena is the horned skull whoever holds it");
    check(Atlas.nemesisIcon(1) == Atlas.I_NEM_LOW && Atlas.nemesisIcon(2) == Atlas.I_NEM_LOW && Atlas.nemesisIcon(3) == Atlas.I_NEMESIS && Atlas.nemesisIcon(4) == Atlas.I_NEMESIS
        && Atlas.nemesisIcon(5) == Atlas.I_NEM_HIGH && Atlas.nemesisIcon(6) == Atlas.I_NEM_HIGH, "A Nemesis icon says its rank in three tiers");
    // the two sheets hold one cell for every icon number
    try {
      for (var sheet : new String[][] {{"atlas_small", "9"}, {"atlas_big", "15"}}) {
        try (var in = AtlasOptionsTest.class.getResourceAsStream("/assets/noctis/textures/gui/" + sheet[0] + ".png")) {
          var img = javax.imageio.ImageIO.read(in);
          int cell = Integer.parseInt(sheet[1]);
          check(img.getHeight() == cell && img.getWidth() == cell * Atlas.I_COUNT, sheet[0] + " has " + Atlas.I_COUNT + " cells of " + cell + " pixels: " + img.getWidth() + "x" + img.getHeight());
          // every cell holds something, and no two of the new cells are the same picture
          var seen = new java.util.HashSet<String>();
          boolean empty = false, dup = false;
          for (int i = 0; i < Atlas.I_COUNT; i++) {
            var sb = new StringBuilder();
            int lit = 0;
            for (int y = 0; y < cell; y++) for (int x = 0; x < cell; x++) {
              int argb = img.getRGB(i * cell + x, y), a = argb >>> 24;
              // lit fill, dark outline or nothing: the picture, not only its silhouette
              sb.append(a == 0 ? '.' : (argb >> 16 & 255) > 128 ? '#' : 'o');
              if (a != 0) lit++;
            }
            if (lit == 0) empty = true;
            if (i >= Atlas.I_QUEST_OFF && !seen.add(sb.toString())) dup = true;
          }
          check(!empty && !dup, sheet[0] + ": no empty cell and no repeated new icon");
        }
      }
    } catch (java.io.IOException | RuntimeException e) {
      check(false, "The icon sheets could not be read: " + e);
    }
  }

  private static void fades() {
    check(AtlasOptions.fadeFrom(1500) == 250 && AtlasOptions.fadeFrom(300) == 60 && AtlasOptions.fadeFrom(5000) == 833, "The fade starts a sixth of the way, never before 60 blocks");
    check(AtlasOptions.clampFade(0) == 300 && AtlasOptions.clampFade(99999) == 5000, "The fade distance is clamped");
    check(WorldMarks.fade(100, 60, 300) == 255 - 40 * 191 / 240 && WorldMarks.fade(300, 60, 300) == 64 && WorldMarks.fade(50, 60, 300) == 255, "The fade follows the setting");
    int prev = 256;
    boolean mono = true;
    for (int d = 0; d <= 6000; d += 50) {
      int a = WorldMarks.fade(d, AtlasOptions.fadeFrom(3000), 3000);
      mono &= a <= prev && a >= 64;
      prev = a;
    }
    check(mono, "A beacon only gets fainter with distance and never vanishes");
  }
}
