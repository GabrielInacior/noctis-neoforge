package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.Quest.Kind;
import br.noctis.Quest.Objective;
import br.noctis.Quest.State;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.GameType;

/**
 * The Atlas on screen (docs/ATLAS.md): -PnoctisShowcase=atlas. The compass with three followed quests, a tracked Nemesis and places, and the
 * Discovered line; the world map (part 4) and the Journal. The client state is staged here (the server side is covered by AtlasTest); options.txt
 * decides the language. Shots: run/screenshots/showcase_atlas_*.png. Never shipped.
 */
final class AtlasShowcase {
  static final String Q1 = "11111111-1111-1111-1111-111111111111", Q2 = "22222222-2222-2222-2222-222222222222", Q3 = "33333333-3333-3333-3333-333333333333", Q4 = "44444444-4444-4444-4444-444444444444";

  static void view(Minecraft mc, double x, double y, double z, float yaw, float pitch) {
    Showcase.run(mc, p -> p.teleportTo(p.level(), x, y, z, java.util.Set.of(), yaw, pitch, true));
  }

  static int ox0(Minecraft mc) {
    return (int) mc.player.getX();
  }

  static int oz0(Minecraft mc) {
    return (int) mc.player.getZ();
  }

  static AtlasNet.State staged(int ox, int oz) {
    var pts =
        List.of(
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_QUEST, Atlas.OVERWORLD, ox + 40, -2048, oz + 190, 0xffffd86a, 0, 0, -1, 0, Q1, Component.translatable("noctis.quest.cull.house.title.3"), T.tr("Slay %s", "4 Fiends")),
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_AREA, Atlas.OVERWORLD, ox - 160, -2048, oz + 90, 0xff8ac0ff, 40, 0, -1, 2, Q2, Component.translatable("noctis.quest.supply.order.title.4"), T.tr("Recover %s", "the old ledger")),
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_QUEST, Atlas.OVERWORLD, ox + 400, -2048, oz - 80, 0xffff9a6a, 0, 0, -1, 3, Q3, Component.translatable("noctis.quest.relic.order.title.1"), T.tr("Return to %s", "Brother Aldric")),
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_QUEST, Atlas.OVERWORLD, ox - 330, -2048, oz - 200, 0xffffd86a, 0, 0, -1, 1, Q4, Component.translatable("noctis.quest.amends.house.title.1"), T.tr("Bring %s to %s", "the letter", "the ferryman")),
            new Waypoints.Point(Waypoints.Type.NEMESIS, Atlas.I_NEMESIS, Atlas.OVERWORLD, ox + 90, -2048, oz + 60, 0xffe0354f, 120, 2, 0, 0, "n1", Component.literal("Vael"), Component.empty()),
            new Waypoints.Point(Waypoints.Type.BED, Atlas.I_BED, Atlas.OVERWORLD, ox - 20, -2048, oz - 30, 0, 0, 0, -1, 0, "", T.tr("Your respawn point"), Component.empty()));
    var info = List.of(
        new AtlasNet.Info(Q1, 0, Component.translatable("noctis.quest.cull.house.title.3"), T.tr("Slay %s", "4 Fiends"), false),
        new AtlasNet.Info(Q2, 2, Component.translatable("noctis.quest.supply.order.title.4"), T.tr("Recover %s", "the old ledger"), false),
        new AtlasNet.Info(Q3, 3, Component.translatable("noctis.quest.relic.order.title.1"), T.tr("Return to %s", "Brother Aldric"), true),
        new AtlasNet.Info(Q4, 1, Component.translatable("noctis.quest.amends.house.title.1"), T.tr("Bring %s to %s", "the letter", "the ferryman"), false));
    return new AtlasNet.State(List.of(Q1, Q2, Q3), info, "n1", pts);
  }

  /** The named places a player would have discovered near the staged sites (the registry of names, as PlaceNet delivers it to the client): the first five match the staged atlas sites, the last two the atlas does not list. */
  static void named(int ox, int oz) {
    var l = new java.util.ArrayList<PlaceNames.Place>();
    String d = "minecraft:overworld";
    l.add(new PlaceNames.Place(d, "noctis:vesper_town", (ox + 120) >> 4, (oz + 40) >> 4, ox + 118, 70, oz + 44, 60, "Vharndale", 0, -1, 0, 11L, 1));
    l.add(new PlaceNames.Place(d, "noctis:blood_cathedral", (ox - 90) >> 4, (oz + 160) >> 4, ox - 88, 70, oz + 158, 50, "Morrowmere", 0, 2, 0, 12L, 1));
    l.add(new PlaceNames.Place(d, "noctis:moonhowl_circle", (ox + 200) >> 4, (oz - 20) >> 4, ox + 204, 70, oz - 18, 40, "Ashenholt", 0, -1, 0, 13L, 1));
    l.add(new PlaceNames.Place(d, "noctis:hunter_village", (ox - 180) >> 4, (oz - 100) >> 4, ox - 176, 70, oz - 96, 60, "Kirkbarrow", 0, -1, 0, 14L, 1));
    l.add(new PlaceNames.Place(d, "minecraft:village_plains", (ox + 260) >> 4, (oz + 190) >> 4, ox + 262, 70, oz + 188, 60, "Fennick", 0, -1, 0, 15L, 1));
    l.add(new PlaceNames.Place(d, "minecraft:desert_pyramid", (ox - 300) >> 4, (oz + 60) >> 4, ox - 300, 70, oz + 60, 20, "Sethmoor", 0, -1, 0, 16L, 1));
    l.add(new PlaceNames.Place(d, "noctis:vesper_castle", (ox + 330) >> 4, (oz + 330) >> 4, ox + 330, 70, oz + 330, 80, "Vaelcrest", 0, 1, 0, 17L, 1));
    PlaceNet.apply(new PlaceNet.Sync(true, l));
  }

  /** Waypoints around the spawn for the captures. */
  static void marks(int ox, int oz) {
    var l = new java.util.ArrayList<Marks.Mark>();
    Marks.add(l, "Home", Atlas.OVERWORLD, ox + 60, -2048, oz - 70, 2, 2);
    Marks.add(l, "Iron vein", Atlas.OVERWORLD, ox + 180, -2048, oz + 140, 5, 3);
    Marks.add(l, "Wolf den", Atlas.OVERWORLD, ox - 120, -2048, oz + 20, 4, 4);
    Marks.add(l, "Old oak", Atlas.OVERWORLD, ox + 10, -2048, oz + 110, 3, 5);
    Marks.add(l, "Treasure", Atlas.OVERWORLD, ox - 220, -2048, oz - 120, 6, 7);
    Marks.death(l, Atlas.OVERWORLD, ox - 30, -2048, oz - 140);
    AtlasClient.marks = java.util.List.copyOf(l);
    AtlasClient.version++;
  }

  /** The centre of the captured region: the first dry hilly spot in a spiral from the spawn (found on the server at the start of the scene). */
  static volatile int CX, CZ;

  static void findLand(net.minecraft.server.level.ServerPlayer p) {
    var level = p.level();
    int bestScore = -1, bx = 0, bz = 0;
    for (int r = 0; r <= 14; r++)
      for (int k = 0; k < Math.max(1, r * 8); k++) {
        double a = k * Math.PI * 2 / Math.max(1, r * 8);
        int x = (int) Math.round(Math.cos(a) * r * 112), z = (int) Math.round(Math.sin(a) * r * 112);
        int lo = 999, hi = -999;
        boolean dry = true;
        for (int[] d : new int[][] {{0, 0}, {90, 0}, {-90, 0}, {0, 90}, {0, -90}, {60, 60}, {-60, -60}}) {
          int h = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, x + d[0], z + d[1]);
          if (!level.getBlockState(new net.minecraft.core.BlockPos(x + d[0], h - 1, z + d[1])).getFluidState().isEmpty()) dry = false;
          lo = Math.min(lo, h);
          hi = Math.max(hi, h);
        }
        // mostly dry land with some relief: the spread of heights counts, water counts against
        int score = (hi - lo) * 2 + (dry ? 40 : 0) + (lo > 62 ? 20 : 0);
        if (score > bestScore) {
          bestScore = score;
          bx = x;
          bz = z;
        }
      }
    CX = bx;
    CZ = bz;
    System.out.println("NOCTIS ATLAS LAND centre " + bx + " " + bz + " score " + bestScore);
    if (bestScore >= 0) return;
    System.out.println("NOCTIS ATLAS LAND none found, using the spawn");
  }

  /** The player flies a ring so the terrain around the spawn is captured; true once the ring is done at {@code open}. */
  static int ring(Minecraft mc, int time) {
    if (time == 15)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.CREATIVE);
        put(p, "path", 1);
        put(p, "line", 1);
        put(p, "blevel", 17);
        p.getAbilities().flying = true;
        p.onUpdateAbilities();
        if (Boolean.getBoolean("noctis.normal")) findLand(p);
      });
    int[][] ring = {{0, 0}, {110, 0}, {200, 80}, {200, 200}, {110, 260}, {0, 250}, {-110, 260}, {-200, 200}, {-200, 80}, {-110, 0}, {0, -110}, {110, -150}, {0, -200}, {-110, -150}, {0, 0}};
    int t0 = 40, gap = 32;
    if (time >= t0 && (time - t0) % gap == 0 && (time - t0) / gap < ring.length) {
      int[] at = ring[(time - t0) / gap];
      Showcase.run(mc, p -> p.teleportTo(p.level(), CX + at[0] + .5, 190, CZ + at[1] + .5, java.util.Set.of(), 30, 10, true));
    }
    int open = t0 + gap * ring.length + 60;
    if (time == open - 20) {
      int cx = CX, cz = CZ;
      AtlasClient.state = staged(cx, cz);
      AtlasClient.siteKeys = new long[] {Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "vesper_town"), cx + 120, cz + 40), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "blood_cathedral"), cx - 90, cz + 160), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "moonhowl_circle"), cx + 200, cz - 20), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "hunter_village"), cx - 180, cz - 100), Atlas.pack(Atlas.OVERWORLD, Atlas.type("minecraft", "village_plains"), cx + 260, cz + 190)};
      AtlasClient.siteOwner = new byte[] {1, 1, 2, 4, 0};
      AtlasClient.sitesVersion++;
      named(cx, cz);
      marks(cx, cz);
    }
    return open;
  }

  static void view(MapScreen m, float yaw, float pitch, float dist, double x, double z) {
    m.cam.x = CX + x;
    m.cam.z = CZ + z;
    m.cam.yaw = yaw;
    m.cam.pitch = pitch;
    m.zoom(dist);
    m.cam.touch();
  }

  static void size(Minecraft mc, int w, int h, int scale) {
    org.lwjgl.glfw.GLFW.glfwSetWindowSize(mc.getWindow().handle(), w, h);
    mc.options.guiScale().set(scale);
    mc.resizeGui();
  }

  /** -PnoctisShowcase=atlasmap: the block map with every panel, the editor and the menu, at several GUI scales, in English and Portuguese. */
  static void map(Minecraft mc, int time) {
    mc.options.hideGui = false;
    int open = ring(mc, time);
    if (time == open) mc.setScreen(new MapScreen());
    if (!(mc.screen instanceof MapScreen m)) return;
    int t = time - open;
    if (t == 5) {
      view(m, 20, 48, 380, 40, 60);
      m.showPanel(MapScreen.P_QUESTS);
    }
    if (t == 90) Showcase.shot(mc, "atlas_map_quests");
    if (t == 92) m.showPanel(MapScreen.P_FILTERS);
    if (t == 110) Showcase.shot(mc, "atlas_map_filters");
    if (t == 112) m.showPanel(MapScreen.P_MARKS);
    if (t == 130) Showcase.shot(mc, "atlas_map_marks");
    if (t == 132) {
      m.showPanel(-1);
      view(m, -35, 34, 240, 90, 50);
    }
    if (t == 170) Showcase.shot(mc, "atlas_map_low_angle");
    if (t == 172) {
      view(m, 0, 90, 700, 40, 60);
      m.bits(AtlasConfig.filters() | 1L << AtlasFilter.GRID);
    }
    if (t == 200) Showcase.shot(mc, "atlas_map_top_grid");
    if (t == 202) {
      m.bits(AtlasFilter.DEFAULT);
      view(m, 20, 52, 380, 40, 60);
      m.showPanel(MapScreen.P_LEGEND);
    }
    if (t == 220) Showcase.shot(mc, "atlas_map_legend");
    if (t == 222) {
      m.showPanel(MapScreen.P_QUESTS);
      m.showEditor(0);
    }
    if (t == 235) Showcase.shot(mc, "atlas_map_editor");
    if (t == 237) {
      mc.setScreen(new MapScreen());
    }
    if (t == 245 && mc.screen instanceof MapScreen n) {
      view(n, 20, 48, 380, 40, 60);
      n.showMenu(1, 330, 220);
    }
    if (t == 260) Showcase.shot(mc, "atlas_map_menu");
    if (t == 262 && mc.screen instanceof MapScreen n) {
      n.showMenu(2, 0, 0);
      n.query("old");
      mc.setScreen(new MapScreen());
    }
    if (t == 270 && mc.screen instanceof MapScreen n) {
      view(n, 20, 48, 380, 40, 60);
      n.showPanel(-1);
      n.query("o");
    }
    if (t == 290) Showcase.shot(mc, "atlas_map_search");
    // GUI scales 1, 2 and 3 of a 1280 by 720 window, in English and then in Portuguese, with the filters panel (the Restore button must stay visible) and at scale 3 the keys overlay
    if (t == 292) size(mc, 1280, 720, 1);
    if (t == 320 && mc.screen instanceof MapScreen n) {
      view(n, 20, 48, 380, 40, 60);
      n.query("");
      n.showPanel(MapScreen.P_FILTERS);
    }
    if (t == 345) Showcase.shot(mc, "atlas_map_en_scale1");
    if (t == 347) size(mc, 1280, 720, 2);
    if (t == 375) Showcase.shot(mc, "atlas_map_en_scale2");
    if (t == 377) size(mc, 1280, 720, 3);
    if (t == 405) Showcase.shot(mc, "atlas_map_en_scale3");
    if (t == 407 && mc.screen instanceof MapScreen n) n.helpOn(true);
    if (t == 420) Showcase.shot(mc, "atlas_map_en_keys");
    if (t == 422 && mc.screen instanceof MapScreen n) {
      n.helpOn(false);
      mc.getLanguageManager().setSelected("pt_br");
      mc.options.languageCode = "pt_br";
      mc.reloadResourcePacks();
    }
    if (t == 470 && !(mc.screen instanceof MapScreen)) mc.setScreen(new MapScreen());
    if (t == 480 && mc.screen instanceof MapScreen n) {
      view(n, 20, 48, 380, 40, 60);
      n.showPanel(MapScreen.P_QUESTS);
    }
    if (t == 520) Showcase.shot(mc, "atlas_map_pt_quests");
    if (t == 522 && mc.screen instanceof MapScreen n) n.showPanel(MapScreen.P_FILTERS);
    if (t == 540) Showcase.shot(mc, "atlas_map_pt_scale3");
    if (t == 542) size(mc, 1280, 720, 2);
    if (t == 565) Showcase.shot(mc, "atlas_map_pt_scale2");
    if (t == 567) size(mc, 1280, 720, 1);
    if (t == 590) Showcase.shot(mc, "atlas_map_pt_scale1");
    if (t == 592) size(mc, 1280, 720, 3);
    if (t == 615 && mc.screen instanceof MapScreen n) {
      n.showPanel(MapScreen.P_MARKS);
      n.showEditor(2);
    }
    if (t == 635) Showcase.shot(mc, "atlas_map_pt_editor");
    if (t == 640) mc.stop();
  }

  /** The discovered structures of the miniatures scene: id, offset from the centre, quarter turns, name. The ground height comes from the map under each. */
  /** Where each staged structure ended up, blocks from the centre of the scene. */
  static int[][] miniAt = new int[0][];

  /** The camera on the staged structure {@code i}. */
  static void viewSite(MapScreen m, int i, float yaw, float pitch, float dist) {
    view(m, yaw, pitch, dist, miniAt[i][0], miniAt[i][1]);
  }

  static final Object[][] MINI_SITES = {
    {"noctis:vesper_castle", 110, 50, 1, "Vaelcrest"},
    {"noctis:blood_cathedral", -100, 110, 3, "Morrowmere"},
    {"noctis:vesper_town", 0, 175, 0, "Vharndale"},
    {"noctis:hunter_village", -170, -30, 2, "Kirkbarrow"},
    {"noctis:bone_colosseum", 150, -120, 0, "The Ossuary Ring"},
    {"noctis:moonhowl_circle", -80, -100, 1, "Ashenholt"},
    {"noctis:witchfinder_spire", -10, -170, 0, "Greywatch"},
    {"noctis:pack_camp", 40, -50, 3, "Fangmoor"},
    {"noctis:strigoi_crypt", -190, 120, 1, "Hollowmere"},
    {"minecraft:village_plains", 190, 30, 0, "Fennick"},
    {"noctis:werewolf_den", 130, 150, 2, "Ashenfall"},
  };

  /**
   * The nearest spot to (x, z) on explored dry land, fairly flat over a footprint of {@code half} blocks each way, and at least {@code apart} blocks from every spot in
   * {@code taken} (x, z, half): {x, z, ground height}. Falls back to the spot itself.
   */
  static int[] dryNear(MapStore store, int x, int z, int half, java.util.List<int[]> taken) {
    int h = Math.max(6, half * 45 / 100);
    int[][] probe = {{0, 0}, {h, 0}, {-h, 0}, {0, h}, {0, -h}, {h, h}, {-h, -h}, {h, -h}, {-h, h}};
    int[] best = {x, z, 70};
    double bestScore = Double.MAX_VALUE;
    for (int r = 0; r <= 320; r += 8)
      for (int k = 0; k < (r == 0 ? 1 : Math.max(8, r / 6)); k++) {
        double a = k * Math.PI * 2 / (r == 0 ? 1 : Math.max(8, r / 6));
        int px = x + (int) Math.round(Math.cos(a) * r), pz = z + (int) Math.round(Math.sin(a) * r);
        boolean ok = true;
        for (var t : taken) {
          int need = half + t[2] + 14;
          if (Math.abs(px - t[0]) < need && Math.abs(pz - t[1]) < need) ok = false;
        }
        if (!ok) continue;
        int lo = 999, hi = -999, wet = 0, unknown = 0;
        for (int[] d : probe) {
          int smp = store.sample(Math.floorDiv(px + d[0], MapSample.STEP), Math.floorDiv(pz + d[1], MapSample.STEP));
          if (!MapSample.known(smp)) {
            unknown++;
            continue;
          }
          if (MapSample.water(smp)) wet++;
          lo = Math.min(lo, MapSample.height(smp));
          hi = Math.max(hi, MapSample.height(smp));
        }
        if (unknown > 0 || hi < lo) continue;
        double score = wet * 100 + (hi - lo) * 4 + r * 0.25;
        if (score < bestScore) {
          bestScore = score;
          int smp = store.sample(Math.floorDiv(px, MapSample.STEP), Math.floorDiv(pz, MapSample.STEP));
          best = new int[] {px, pz, MapSample.height(smp)};
        }
      }
    return best;
  }

  /** Stages eleven discovered structures with poses, as the server would send them, over the terrain the ring flight explored. */
  static void stageMinis(Minecraft mc, int cx, int cz) {
    var lib = MapMinis.library();
    var store = MapAtlas.current();
    int n = MINI_SITES.length;
    miniAt = new int[n][2];
    var taken = new java.util.ArrayList<int[]>();
    long[] keys = new long[n];
    byte[] owners = new byte[n];
    int[] poses = new int[n];
    var names = new java.util.ArrayList<PlaceNames.Place>();
    for (int i = 0; i < n; i++) {
      var row = MINI_SITES[i];
      String id = (String) row[0];
      int x = cx + (Integer) row[1], z = cz + (Integer) row[2], turn = (Integer) row[3];
      int ns = id.indexOf(':');
      int type = Atlas.type(id.substring(0, ns), id.substring(ns + 1));
      int surface = 70;
      if (store != null) {
        var big = lib.find(id);
        int[] d = dryNear(store, x, z, big == null ? 20 : (int) (big.extent() * MiniPlace.scaleFor(big.extent()) / 2), taken);
        x = d[0];
        z = d[1];
        surface = d[2];
        taken.add(new int[] {x, z, big == null ? 20 : (int) (big.extent() * MiniPlace.scaleFor(big.extent()) / 2)});
      }
      System.out.println("NOCTIS MINIS site " + id + " at " + x + " " + z + " ground " + surface + " store " + (store != null));
      miniAt[i][0] = x - cx;
      miniAt[i][1] = z - cz;
      keys[i] = Atlas.pack(Atlas.OVERWORLD, type, x, z);
      owners[i] = (byte) (i % 3 == 0 ? 1 : i % 3 == 1 ? 2 : 0);
      var mini = lib.find(id);
      poses[i] = mini == null || !id.startsWith("noctis:") ? MiniPose.NONE : MiniPose.pack(turn, false, 0, 0, surface - mini.ground() - 1);
      names.add(new PlaceNames.Place("minecraft:overworld", id, x >> 4, z >> 4, x, surface, z, 60, (String) row[4], 0, -1, 0, 100L + i, 1));
    }
    AtlasClient.siteKeys = keys;
    AtlasClient.siteOwner = owners;
    AtlasClient.sitePose = poses;
    AtlasClient.sitesVersion++;
    PlaceNet.apply(new PlaceNet.Sync(true, names));
    marks(cx, cz);
  }

  /** -PnoctisShowcase=atlasminis: the structure models on the block map, near and far, from above, with the switch off, with the icon hidden, and in Portuguese. */
  static void minis(Minecraft mc, int time) {
    mc.options.hideGui = false;
    int open = ring(mc, time);
    if (time == open - 5) stageMinis(mc, CX, CZ);
    if (time == open) mc.setScreen(new MapScreen());
    if (!(mc.screen instanceof MapScreen m)) return;
    int t = time - open;
    if (t == 1) {
      // the settings file keeps what an earlier run left (the benchmark ends with the models off): start from the defaults
      AtlasConfig.filters(AtlasFilter.DEFAULT);
      AtlasConfig.put(AtlasConfig.MODEL_HIDES_ICON, false);
      m.bits(AtlasFilter.DEFAULT);
    }
    if (t == 5) {
      view(m, 20, 52, 640, 0, 60);
      m.showPanel(-1);
    }
    if (t == 90) {
      System.out.println("NOCTIS MINIS library " + MapMinis.library().size() + " error '" + MapMinis.error + "'");
      Showcase.shot(mc, "atlas_minis_default");
    }
    if (t == 92) viewSite(m, 0, 25, 50, 300);
    if (t == 140) Showcase.shot(mc, "atlas_minis_castle");
    if (t == 142) viewSite(m, 1, -30, 50, 270);
    if (t == 190) Showcase.shot(mc, "atlas_minis_cathedral");
    if (t == 192) viewSite(m, 2, 10, 52, 250);
    if (t == 240) Showcase.shot(mc, "atlas_minis_village");
    if (t == 242) viewSite(m, 4, 15, 50, 380);
    if (t == 290) Showcase.shot(mc, "atlas_minis_colosseum");
    if (t == 292) viewSite(m, 3, -20, 56, 150);
    if (t == 340) Showcase.shot(mc, "atlas_minis_hunter_village");
    if (t == 342) viewSite(m, 7, 30, 58, 100);
    if (t == 390) Showcase.shot(mc, "atlas_minis_camp");
    if (t == 392) viewSite(m, 6, -10, 55, 330);
    if (t == 440) Showcase.shot(mc, "atlas_minis_spire");
    if (t == 442) viewSite(m, 8, 40, 58, 110);
    if (t == 490) Showcase.shot(mc, "atlas_minis_crypt");
    if (t == 492) viewSite(m, 5, 0, 58, 100);
    if (t == 540) Showcase.shot(mc, "atlas_minis_circle");
    if (t == 542) view(m, 0, 90, 520, 0, 0);
    if (t == 590) Showcase.shot(mc, "atlas_minis_top");
    if (t == 592) view(m, 20, 50, 1100, 0, 0);
    if (t == 710) Showcase.shot(mc, "atlas_minis_far");
    if (t == 712) view(m, 20, 48, 560, 0, 60);
    if (t == 714) m.bits(AtlasConfig.filters() & ~(1L << AtlasFilter.MODELS));
    if (t == 760) Showcase.shot(mc, "atlas_minis_off");
    if (t == 762) {
      m.bits(AtlasConfig.filters() | 1L << AtlasFilter.MODELS);
      AtlasConfig.put(AtlasConfig.MODEL_HIDES_ICON, true);
      viewSite(m, 0, 25, 40, 200);
    }
    if (t == 810) Showcase.shot(mc, "atlas_minis_icon_hidden");
    if (t == 812) {
      AtlasConfig.put(AtlasConfig.MODEL_HIDES_ICON, false);
      mc.getLanguageManager().setSelected("pt_br");
      mc.options.languageCode = "pt_br";
      mc.reloadResourcePacks();
    }
    if (t == 860 && !(mc.screen instanceof MapScreen)) mc.setScreen(new MapScreen());
    if (t == 865 && mc.screen instanceof MapScreen n) {
      view(n, 20, 48, 560, 0, 60);
      n.showPanel(MapScreen.P_FILTERS);
    }
    if (t == 900 && mc.screen instanceof MapScreen n) n.scrollTo(MapScreen.P_FILTERS, 4000);
    if (t == 920) Showcase.shot(mc, "atlas_minis_pt");
    if (t == 922 && mc.screen instanceof MapScreen n) {
      n.showPanel(-1);
      viewSite(n, 0, 25, 40, 330);
    }
    if (t == 970) {
      System.out.println("NOCTIS MINIS stats " + m.miniStats());
      mc.stop();
    }
  }

  /** Stages 80 discovered structures on a grid over the explored ground (every id of the file in turn, every turn), for the benchmark of the models. */
  static void stageMany(Minecraft mc, int cx, int cz) {
    var lib = MapMinis.library();
    var ids = new java.util.ArrayList<>(lib.byId().keySet());
    java.util.Collections.sort(ids);
    int n = 80;
    long[] keys = new long[n];
    byte[] owners = new byte[n];
    int[] poses = new int[n];
    var store = MapAtlas.current();
    for (int i = 0; i < n; i++) {
      String id = ids.get(i * 7 % ids.size());
      int x = cx - 270 + (i % 9) * 68, z = cz - 220 + (i / 9) * 60;
      int ns = id.indexOf(':');
      keys[i] = Atlas.pack(Atlas.OVERWORLD, Atlas.type(id.substring(0, ns), id.substring(ns + 1)), x, z);
      int surface = 70;
      if (store != null) {
        int smp = store.sample(Math.floorDiv(x, 2), Math.floorDiv(z, 2));
        if (MapSample.known(smp)) surface = MapSample.height(smp);
      }
      var mini = lib.find(id);
      poses[i] = mini == null || !id.startsWith("noctis:") ? MiniPose.NONE : MiniPose.pack(i & 3, false, 0, 0, surface - mini.ground() - 1);
    }
    AtlasClient.siteKeys = keys;
    AtlasClient.siteOwner = owners;
    AtlasClient.sitePose = poses;
    AtlasClient.sitesVersion++;
  }

  /** -PnoctisShowcase=atlasminibench: the cost of the models. 80 places, the cap of each quality, the view turning every frame (so every frame renders the picture anew), models on and then off. */
  static void miniBench(Minecraft mc, int time) {
    mc.options.hideGui = false;
    int open = ring(mc, time);
    if (time == open - 5) stageMany(mc, CX, CZ);
    if (time == open) {
      mc.options.enableVsync().set(false);
      mc.options.framerateLimit().set(260);
    }
    var qs = new AtlasConfig.Quality[] {AtlasConfig.Quality.MEDIUM, AtlasConfig.Quality.HIGH};
    for (int i = 0; i < qs.length; i++) {
      for (int pass = 0; pass < 2; pass++) {
        int t = open + 5 + (i * 2 + pass) * 330;
        boolean on = pass == 0;
        if (time == t) {
          System.gc();
          heap0 = used();
          AtlasConfig.put(AtlasConfig.MAP_QUALITY, qs[i]);
          AtlasConfig.filters(on ? AtlasFilter.DEFAULT : AtlasFilter.DEFAULT & ~(1L << AtlasFilter.MODELS));
          mc.setScreen(new MapScreen());
          MapScreen.spin = 0f;
        }
        if (time == t + 5 && mc.screen instanceof MapScreen m) view(m, 20, 48, 520, 0, 0);
        if (time == t + 120 && mc.screen instanceof MapScreen m) {
          System.out.println("NOCTIS MINIBENCH " + qs[i] + (on ? " models" : " no models") + " warm: " + m.miniStats());
          MapScreen.spin = 0.6f;
          benchStart(mc);
        }
        if (time == t + 270 && mc.screen instanceof MapScreen m) {
          benchReport(mc, "map " + qs[i] + (on ? " with models" : " without models"));
          MapScreen.spin = 0f;
          System.out.println("NOCTIS MINIBENCH " + qs[i] + (on ? " models" : " no models") + " draw " + m.stats());
          System.out.println("NOCTIS MINIBENCH " + qs[i] + (on ? " models" : " no models") + " models " + m.miniStats());
          var tiles = MapScreen.sharedTiles();
          System.gc();
          System.out.println("NOCTIS MINIBENCH " + qs[i] + (on ? " models" : " no models") + " java heap +" + (used() - heap0) / 1024 + " KB retained while open (after a full collection)");
          mc.setScreen(null);
        }
      }
    }
    if (time == open + 5 + 4 * 330 + 20) {
      AtlasConfig.filters(AtlasFilter.DEFAULT);
      System.gc();
      System.out.println("NOCTIS MINIBENCH after closing: resident=" + MapScreen.resident() + ", java heap +" + (used() - heap0) / 1024 + " KB retained");
      mc.stop();
    }
  }

  /** The spot standing on dry ground nearest to (x, z): the first column in a growing square whose top block is not under water and is above the sea. */
  static int[] dry(net.minecraft.server.level.ServerLevel level, int x, int z) {
    for (int r = 0; r <= 90; r += 3)
      for (int dz = -r; dz <= r; dz += 3)
        for (int dx = -r; dx <= r; dx += 3) {
          if (Math.max(Math.abs(dx), Math.abs(dz)) != r) continue;
          int h = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, x + dx, z + dz);
          if (h > 64 && level.getBlockState(new net.minecraft.core.BlockPos(x + dx, h - 1, z + dz)).getFluidState().isEmpty()) return new int[] {x + dx, h, z + dz};
        }
    return new int[] {x, level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, x, z), z};
  }

  /** On dry ground near a spot, looking at the horizon: found on the server (the ground height under the feet). */
  static void stand(Minecraft mc, double x, double z, float yaw, float pitch) {
    Showcase.run(mc, p -> {
      var at = dry(p.level() instanceof net.minecraft.server.level.ServerLevel l ? l : null, (int) x, (int) z);
      p.getAbilities().flying = false;
      p.onUpdateAbilities();
      p.teleportTo(p.level(), at[0] + .5, at[1], at[2] + .5, java.util.Set.of(), yaw, pitch, true);
    });
  }

  /** -PnoctisShowcase=atlasworld: the waypoints in the world from the ground, first person and third person (the beacons are opt-in, so the scene turns them on). */
  static void world(Minecraft mc, int time) {
    mc.options.hideGui = false;
    int open = ring(mc, time);
    if (time == open) mc.setScreen(null);
    int t = time - open;
    if (t == 1) AtlasConfig.put(AtlasConfig.WORLD_MARKS, true);
    if (t == 5) stand(mc, CX + 60, CZ - 20, 180, 3); // Home, 50 blocks north
    if (t == 70) Showcase.shot(mc, "atlas_world_ground_a");
    if (t == 72) stand(mc, CX + 60, CZ - 20, -37, 2); // the Iron vein, 200 blocks south east
    if (t == 130) Showcase.shot(mc, "atlas_world_ground_b");
    if (t == 132) {
      mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK);
      stand(mc, CX + 60, CZ - 20, 180, 8);
    }
    if (t == 190) Showcase.shot(mc, "atlas_world_third_person");
    if (t == 192) {
      mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
      stand(mc, CX + 60, CZ - 20, 21, 2); // the Old oak, 130 blocks south
    }
    if (t == 250) Showcase.shot(mc, "atlas_world_ground_c");
    if (t == 255) mc.stop();
  }

  /** -PnoctisShowcase=atlasbench: the benchmark of the block map (wall clock over counters, vsync off, the same view turning every frame; one pass per quality). */
  static void bench(Minecraft mc, int time) {
    mc.options.hideGui = false;
    int open = ring(mc, time);
    if (time == open) mc.setScreen(new MapScreen());
    if (time == open + 5 && mc.screen instanceof MapScreen m) view(m, 20, 48, 380, 40, 60);
    if (time == open + 80) Showcase.shot(mc, "atlas_map_en");
    if (time == open + 85) {
      var st = MapAtlas.current();
      if (st != null) {
        st.maintain(true);
        st.drain();
        long chunks = st.chunkCount(), bytes = st.diskBytes();
        System.out.println("NOCTIS ATLAS DISK chunks=" + chunks + " bytes=" + bytes + " per_chunk=" + (chunks == 0 ? 0 : bytes / chunks) + " " + MapAtlas.summary());
      }
      if (mc.screen instanceof MapScreen m) System.out.println("NOCTIS ATLAS DRAW " + m.stats());
      var tiles = MapScreen.sharedTiles();
      System.out.println("NOCTIS ATLAS TILES " + (tiles == null ? "none" : tiles.stats()));
    }
    if (time == open + 87) mc.setScreen(null);
    if (time == open + 88) {
      // the cost with the map closed and nothing to read: what runs on every client tick
      MapScreen.idle(Long.MAX_VALUE);
      long c0 = System.nanoTime();
      int n = 200000;
      long now = mc.level.getGameTime();
      for (int i = 0; i < n; i++) {
        MapAtlas.step(mc);
        MapScreen.idle(now);
      }
      long dt = System.nanoTime() - c0;
      System.out.println("NOCTIS ATLAS CLOSED resident=" + MapScreen.resident() + " per tick " + (dt / n) + " ns (map capture step and the free check; the sweep every 20th tick included)");
    }
    int b0 = open + 95;
    if (time == b0) {
      mc.options.enableVsync().set(false);
      mc.options.framerateLimit().set(260);
      mc.setScreen(null);
      Showcase.run(mc, p -> p.teleportTo(p.level(), CX + 40.5, 190, CZ + 60.5, java.util.Set.of(), 20, 30, true));
    }
    if (time == b0 + 20) benchStart(mc);
    // the waypoints in the world: icon, beam, and the name and distance of the one near the middle
    if (time == b0 + 30) Showcase.run(mc, p -> p.teleportTo(p.level(), CX + 40.5, 170, CZ + 40.5, java.util.Set.of(), 0, 25, true));
    if (time == b0 + 60) Showcase.shot(mc, "atlas_world_marks");
    if (time == b0 + 120) benchReport(mc, "world, compass and world markers");
    var qs = AtlasConfig.Quality.values();
    for (int i = 0; i < qs.length; i++) {
      int t = b0 + 130 + i * 260;
      if (time == t) {
        System.gc();
        heap0 = used();
        AtlasConfig.MAP_QUALITY.set(qs[i]);
        mc.setScreen(new MapScreen());
        MapScreen.spin = 0f;
      }
      if (time == t + 5 && mc.screen instanceof MapScreen m) view(m, 20, 48, 380, 40, 60);
      if (time == t + 90 && mc.screen instanceof MapScreen) {
        MapScreen.spin = 0.6f;
        benchStart(mc);
      }
      if (time == t + 230 && mc.screen instanceof MapScreen m) {
        benchReport(mc, "map " + qs[i]);
        MapScreen.spin = 0f;
        System.out.println("NOCTIS ATLAS BENCH " + qs[i] + " draw " + m.stats());
        var tiles = MapScreen.sharedTiles();
        System.gc();
        System.out.println("NOCTIS ATLAS BENCH " + qs[i] + " tiles " + (tiles == null ? "none" : tiles.stats()) + "; java heap +" + (used() - heap0) / 1024 + " KB retained while open (after a full collection)");
        mc.setScreen(null);
      }
    }
    if (time == b0 + 130 + qs.length * 260 + 140) {
      System.gc();
      System.out.println("NOCTIS ATLAS BENCH after closing: resident=" + MapScreen.resident() + ", java heap +" + (used() - heap0) / 1024 + " KB retained over the last start (after a full collection)");
      mc.stop();
    }
  }

  static long heap0, wall0, frames0, mapFrames0, cFrames0, cNanos0, cAlloc0, cRef0, cRefN0, wFrames0, wNanos0;

  static long used() {
    var rt = Runtime.getRuntime();
    return rt.totalMemory() - rt.freeMemory();
  }

  static void benchStart(Minecraft mc) {
    CompassHud.profile = true;
    WorldMarks.profile = true;
    wFrames0 = WorldMarks.profFrames;
    wNanos0 = WorldMarks.profNanos;
    wall0 = System.nanoTime();
    mapFrames0 = MapScreen.frames;
    cFrames0 = CompassHud.profFrames;
    cNanos0 = CompassHud.profNanos;
    cAlloc0 = CompassHud.profAlloc;
    cRef0 = CompassHud.profRefreshes;
    cRefN0 = CompassHud.profRefreshNanos;
  }

  static void benchReport(Minecraft mc, String label) {
    double secs = (System.nanoTime() - wall0) / 1e9;
    long mf = MapScreen.frames - mapFrames0, cf = CompassHud.profFrames - cFrames0, ref = CompassHud.profRefreshes - cRef0;
    String line = String.format("NOCTIS ATLAS BENCH %s: %.1f s, map frames %d (%.0f per second, %.2f ms each)", label, secs, mf, mf / secs, mf == 0 ? 0 : 1000 * secs / mf);
    if (cf > 0)
      line += String.format("; compass frames %d: %.0f ns and %.1f bytes allocated a frame (draw only, whole layer), refresh %d times, %.1f us each", cf, (CompassHud.profNanos - cNanos0) / (double) cf, (CompassHud.profAlloc - cAlloc0) / (double) cf, ref, ref == 0 ? 0 : (CompassHud.profRefreshNanos - cRefN0) / 1000.0 / ref);
    long wf = WorldMarks.profFrames - wFrames0;
    if (wf > 0) line += String.format("; world markers: %d frames, %.0f ns a frame (the whole layer, with the five-a-second refresh)", wf, (WorldMarks.profNanos - wNanos0) / (double) wf);
    System.out.println(line);
  }

  static void cmd(Minecraft mc, String command) {
    Showcase.run(mc, p -> {
      var srv = p.level().getServer();
      srv.getCommands().performPrefixedCommand(srv.createCommandSourceStack(), "execute at @p run " + command);
    });
  }

  /** -PnoctisShowcase=atlascompass: the compass in the Skyrim style and the coloured style at GUI scales 1 to 3 over a bright snow floor and inside a dark cave. */
  static void styles(Minecraft mc, int raw) {
    mc.options.hideGui = false;
    int open = ring(mc, raw);
    if (raw < open) return;
    int t = raw - open;
    if (t == 2) mc.setScreen(null);
    if (t == 5) stand(mc, CX + 60, CZ - 20, -80, 3);
    if (t == 40) {
      cmd(mc, "fill ~-24 ~-1 ~-24 ~24 ~-1 ~24 minecraft:snow_block");
      cmd(mc, "fill ~-24 ~ ~-24 ~24 ~ ~24 minecraft:air");
    }
    if (t == 45) stand(mc, CX + 60, CZ - 20, -80, 58);
    if (t == 46) size(mc, 1280, 720, 2);
    if (t == 90) Showcase.shot(mc, "atlas_style_snow_skyrim_s2");
    if (t == 92) size(mc, 1280, 720, 1);
    if (t == 115) Showcase.shot(mc, "atlas_style_snow_skyrim_s1");
    if (t == 117) size(mc, 1280, 720, 3);
    if (t == 140) Showcase.shot(mc, "atlas_style_snow_skyrim_s3");
    if (t == 142) {
      size(mc, 1280, 720, 2);
      AtlasConfig.put(AtlasConfig.COMPASS_STYLE, AtlasOptions.Style.COLOURED);
      AtlasClient.version++;
    }
    if (t == 165) Showcase.shot(mc, "atlas_style_snow_coloured_s2");
    if (t == 167) {
      AtlasConfig.put(AtlasConfig.COMPASS_STYLE, AtlasOptions.Style.SKYRIM);
      AtlasConfig.put(AtlasConfig.COMPASS_DOT, true);
      AtlasClient.version++;
    }
    if (t == 190) Showcase.shot(mc, "atlas_style_snow_dots_s2");
    if (t == 192) {
      AtlasConfig.put(AtlasConfig.COMPASS_DOT, false);
      AtlasClient.version++;
      cmd(mc, "fill ~-9 ~-1 ~-9 ~9 ~7 ~9 minecraft:deepslate hollow");
    }
    if (t == 200) cmd(mc, "tp @p ~ ~ ~ -80 6");
    if (t == 240) Showcase.shot(mc, "atlas_style_cave_skyrim_s2");
    if (t == 242) size(mc, 1280, 720, 1);
    if (t == 265) Showcase.shot(mc, "atlas_style_cave_skyrim_s1");
    if (t == 267) size(mc, 1280, 720, 3);
    if (t == 290) Showcase.shot(mc, "atlas_style_cave_skyrim_s3");
    if (t == 292) {
      size(mc, 1280, 720, 2);
      AtlasConfig.put(AtlasConfig.COMPASS_STYLE, AtlasOptions.Style.COLOURED);
      AtlasClient.version++;
    }
    if (t == 315) Showcase.shot(mc, "atlas_style_cave_coloured_s2");
    if (t == 320) {
      AtlasConfig.put(AtlasConfig.COMPASS_STYLE, AtlasOptions.Style.SKYRIM);
      mc.stop();
    }
  }

  /** -PnoctisShowcase=atlasoptions: the compact compass at GUI scales 1 to 3, with every distance, the options screen at the three scales (compass at the top and at the bottom, English and Portuguese) and the cost of a compass that is off. */
  static void options(Minecraft mc, int raw) {
    mc.options.hideGui = false;
    int open = ring(mc, raw);
    if (raw < open) return;
    int time = raw - open + 20;
    if (time == 20) mc.setScreen(null);
    if (time == 22) stand(mc, CX + 60, CZ - 20, -80, 3);
    if (time == 20) System.out.println("NOCTIS ATLAS DEFAULTS compass=" + AtlasConfig.compass() + " worldMarks=" + AtlasConfig.worldMarks() + " vanillaBars=" + AtlasConfig.vanillaBars() + " width=" + AtlasConfig.width() + "% opacity=" + AtlasConfig.opacity() + " distances=" + AtlasConfig.distances());
    if (time == 60) size(mc, 1280, 720, 2);
    if (time == 80) Showcase.shot(mc, "atlas_compass_s2");
    if (time == 82) size(mc, 1280, 720, 1);
    if (time == 100) Showcase.shot(mc, "atlas_compass_s1");
    if (time == 102) size(mc, 1280, 720, 3);
    if (time == 120) Showcase.shot(mc, "atlas_compass_s3");
    if (time == 122) {
      size(mc, 1280, 720, 2);
      AtlasConfig.put(AtlasConfig.COMPASS_DISTANCES, AtlasOptions.Distances.ALL);
      AtlasConfig.put(AtlasConfig.COMPASS_OPACITY, 70);
      AtlasClient.version++;
    }
    if (time == 145) Showcase.shot(mc, "atlas_compass_all_distances");
    if (time == 147) {
      AtlasConfig.put(AtlasConfig.COMPASS_DISTANCES, AtlasOptions.Distances.FOCUS);
      AtlasConfig.put(AtlasConfig.COMPASS_OPACITY, 100);
      mc.setScreen(new AtlasOptionsScreen(null));
    }
    if (time == 170) Showcase.shot(mc, "atlas_options_s2");
    if (time == 172) size(mc, 1280, 720, 1);
    if (time == 195) Showcase.shot(mc, "atlas_options_s1");
    if (time == 197) size(mc, 1280, 720, 3);
    if (time == 220) Showcase.shot(mc, "atlas_options_s3");
    if (time == 222 && mc.screen instanceof AtlasOptionsScreen o) o.scrollTo(16);
    if (time == 240) Showcase.shot(mc, "atlas_options_s3_world");
    if (time == 242 && mc.screen instanceof AtlasOptionsScreen o) {
      AtlasConfig.put(AtlasConfig.COMPASS_PLACE, AtlasConfig.Place.BOTTOM);
      o.scrollTo(0);
      size(mc, 1280, 720, 2);
    }
    if (time == 265) Showcase.shot(mc, "atlas_options_bottom_s2");
    if (time == 267) {
      AtlasConfig.put(AtlasConfig.COMPASS_PLACE, AtlasConfig.Place.TOP);
      mc.getLanguageManager().setSelected("pt_br");
      mc.options.languageCode = "pt_br";
      mc.reloadResourcePacks();
    }
    if (time == 330 && !(mc.screen instanceof AtlasOptionsScreen)) mc.setScreen(new AtlasOptionsScreen(null));
    if (time == 345 && mc.screen instanceof AtlasOptionsScreen o) o.scrollTo(7);
    if (time == 360) Showcase.shot(mc, "atlas_options_pt_s2");
    if (time == 362) size(mc, 1280, 720, 3);
    if (time == 385) Showcase.shot(mc, "atlas_options_pt_s3");
    if (time == 387) size(mc, 1280, 720, 1);
    if (time == 410) Showcase.shot(mc, "atlas_options_pt_s1");
    if (time == 412) {
      size(mc, 1280, 720, 2);
      mc.setScreen(null);
    }
    if (time == 440) Showcase.shot(mc, "atlas_compass_pt_s2");
    // the cost of a compass that is off: no frame is counted, nothing is read
    if (time == 450) {
      AtlasConfig.put(AtlasConfig.COMPASS, false);
      CompassHud.profile = true;
      CompassHud.profFrames = 0;
      WorldMarks.profile = true;
      WorldMarks.profFrames = 0;
    }
    if (time == 600) {
      System.out.println("NOCTIS ATLAS OFF compass=off beacons=" + AtlasConfig.worldMarks() + " compassFramesCounted=" + CompassHud.profFrames + " beaconFramesCounted=" + WorldMarks.profFrames);
      AtlasConfig.put(AtlasConfig.COMPASS, true);
      CompassHud.profFrames = 0;
      CompassHud.profNanos = 0;
    }
    if (time == 750) {
      System.out.println("NOCTIS ATLAS ON compassFramesCounted=" + CompassHud.profFrames + " nsPerFrame=" + (CompassHud.profFrames == 0 ? 0 : CompassHud.profNanos / CompassHud.profFrames));
      CompassHud.profile = false;
      WorldMarks.profile = false;
      mc.stop();
    }
  }

  /** Stages the player and the client state of the compass scenes: a creative player, three followed quests, a Nemesis, places and waypoints. */
  static void stageScene(Minecraft mc, int time) {
    if (time == 15)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.CREATIVE);
        put(p, "path", 1);
        put(p, "line", 1);
        put(p, "blevel", 17);
        p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 15, 4, true);
      });
    if (time == 30) {
      int ox = (int) mc.player.getX(), oz = (int) mc.player.getZ();
      AtlasClient.state = staged(ox, oz);
      AtlasClient.siteKeys =
          new long[] {Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "vesper_town"), ox + 120, oz + 40), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "blood_cathedral"), ox - 90, oz + 260), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "moonhowl_circle"), ox + 300, oz - 20), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "hunter_village"), ox - 400, oz - 100)};
      AtlasClient.siteOwner = new byte[] {1, 1, 2, 4};
      AtlasClient.sitesVersion++;
      named(ox, oz);
      AtlasClient.version++;
    }
    if (time == 31) marks(ox0(mc), oz0(mc));
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = false;
    stageScene(mc, time);
    if (time == 60) Showcase.shot(mc, "atlas_compass_a");
    if (time == 62) view(mc, .5, -60, .5, -50, 4);
    if (time == 80) Showcase.shot(mc, "atlas_compass_b");
    if (time == 82) view(mc, .5, -60, .5, 150, 4);
    if (time == 100) Showcase.shot(mc, "atlas_compass_c");
    if (time == 102) {
      view(mc, .5, -60, .5, 10, 4);
      AtlasClient.foundKey = Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "vesper_town"), 120, 40);
      AtlasClient.foundOwner = 1;
      AtlasClient.foundAt = mc.level.getGameTime();
    }
    if (time == 130) Showcase.shot(mc, "atlas_discovered");
    // the Journal with followed quests
    if (time == 135)
      Showcase.run(mc, p -> {
        var srv = Quests.server(p);
        Quests.enabledOverride = true;
        String[] templates = {"cull", "supply", "relic", "cull", "supply"};
        for (int i = 0; i < templates.length; i++) {
          var q = new Quest();
          q.template = templates[i];
          q.objectives.add(Objective.of(Kind.KILL_MOB).goal(4 + i));
          q.refreshStage();
          Quests.book(srv, p).quests.add(q);
          q.state = State.ACTIVE;
        }
        var data = AtlasData.of(srv);
        AtlasServer.sync(srv, p, data.entry(p.getUUID(), srv.overworld().getGameTime()));
        Journals.changed(p);
      });
    if (time == 160) DialogueClient.open();
    if (time == 200) Showcase.shot(mc, "atlas_journal");
    // the experience bar against the vanilla Locator Bar: survival, ten levels, and a mob that transmits a waypoint (the thing that makes vanilla show the locator)
    if (time == 205) mc.setScreen(null);
    if (time == 210)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.SURVIVAL);
        p.giveExperienceLevels(12);
        p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 10, 4, true);
        var s = p.level().getServer();
        s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), "execute at @p run summon minecraft:zombie ^ ^ ^6 {NoAI:1b,Silent:1b,PersistenceRequired:1b,attributes:[{id:\"minecraft:waypoint_transmit_range\",base:200}]}");
      });
    if (time == 260) {
      System.out.println("NOCTIS ATLAS LOCATOR waypoints=" + mc.player.connection.getWaypointManager().hasWaypoints() + " level=" + mc.player.experienceLevel);
      Showcase.shot(mc, "atlas_hud_survival");
    }
    if (time == 265) mc.stop();
  }
}
