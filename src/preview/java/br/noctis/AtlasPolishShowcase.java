package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;

/**
 * -PnoctisShowcase=atlaspolish: the polish pass of the Atlas (docs/ATLAS.md): the new structure models (five villages, seven ruined portals, castle, town), the
 * declutter of a busy scene, the cathedral and mine pictures, the options screen with the beacon and plate previews at GUI scales 1 to 3 in English and
 * Portuguese, and the server side of the death mark. Never shipped.
 */
final class AtlasPolishShowcase {
  private AtlasPolishShowcase() {}

  static final Object[][] GROUP_A = {
    {"minecraft:village_plains", -150, -140, 0, "Fennick"},
    {"minecraft:village_desert", 0, -150, 0, "Sandmere"},
    {"minecraft:village_savanna", 150, -140, 0, "Acaciaford"},
    {"minecraft:village_snowy", -75, -30, 0, "Rimewick"},
    {"minecraft:village_taiga", 75, -30, 0, "Spruceholm"},
    {"noctis:vesper_castle", -150, 90, 1, "Vaelcrest"},
    {"noctis:vesper_town", 0, 110, 0, "Vharndale"},
    {"noctis:blood_cathedral", 150, 100, 3, "Morrowmere"},
    {"noctis:silver_mine", -60, 220, 0, "Argent Deep"},
    {"noctis:bone_colosseum", 90, 230, 0, "The Ossuary Ring"},
  };

  static final String[] PORTALS = {"ruined_portal", "ruined_portal_desert", "ruined_portal_jungle", "ruined_portal_mountain", "ruined_portal_nether", "ruined_portal_ocean", "ruined_portal_swamp"};

  static int[][] at = new int[0][];

  /** Stages the rows as discovered places over the explored ground. Ids the atlas does not list (ruined portals) are named places only, as the registry of names delivers them. */
  static void stage(Minecraft mc, int cx, int cz, Object[][] rows) {
    var lib = MapMinis.library();
    var store = MapAtlas.current();
    int n = rows.length;
    at = new int[n][2];
    var taken = new ArrayList<int[]>();
    var keys = new ArrayList<Long>();
    var owners = new ArrayList<Byte>();
    var poses = new ArrayList<Integer>();
    var names = new ArrayList<PlaceNames.Place>();
    for (int i = 0; i < n; i++) {
      var row = rows[i];
      String id = (String) row[0];
      int x = cx + (Integer) row[1], z = cz + (Integer) row[2], turn = (Integer) row[3];
      int ns = id.indexOf(':');
      String path = id.substring(ns + 1);
      int type = Atlas.type(id.substring(0, ns), path);
      var big = lib.find(id);
      int half = big == null ? 20 : (int) (big.extent() * MiniPlace.scaleFor(big.extent()) / 2);
      int surface = 70;
      if (store != null) {
        int[] d = AtlasShowcase.dryNear(store, x, z, half, taken);
        x = d[0];
        z = d[1];
        surface = d[2];
        taken.add(new int[] {x, z, half});
      }
      System.out.println("NOCTIS POLISH site " + id + " at " + x + " " + z + " ground " + surface);
      at[i][0] = x - cx;
      at[i][1] = z - cz;
      if (type >= 0) {
        keys.add(Atlas.pack(Atlas.OVERWORLD, type, x, z));
        owners.add((byte) (i % 3 == 0 ? 1 : i % 3 == 1 ? 2 : 0));
        poses.add(big == null || !id.startsWith("noctis:") ? MiniPose.NONE : MiniPose.pack(turn, false, 0, 0, surface - big.ground() - 1));
      }
      names.add(new PlaceNames.Place("minecraft:overworld", id, x >> 4, z >> 4, x, surface, z, 60, (String) row[4], 0, -1, 0, 300L + i, 1));
    }
    AtlasClient.siteKeys = keys.stream().mapToLong(Long::longValue).toArray();
    AtlasClient.siteOwner = new byte[keys.size()];
    for (int i = 0; i < keys.size(); i++) AtlasClient.siteOwner[i] = owners.get(i);
    AtlasClient.sitePose = poses.stream().mapToInt(Integer::intValue).toArray();
    AtlasClient.sitesVersion++;
    PlaceNet.apply(new PlaceNet.Sync(true, names));
  }

  static Object[][] portals() {
    var l = new ArrayList<Object[]>();
    int[][] spots = {{-170, -60}, {-60, -60}, {50, -60}, {160, -60}, {-110, 60}, {0, 60}, {110, 60}};
    String[] nm = {"Cinder Arch", "Dune Gate", "Vine Door", "Cairn Frame", "Netherlip", "Tide Gate", "Mire Arch"};
    for (int i = 0; i < 7; i++) l.add(new Object[] {"minecraft:" + PORTALS[i], spots[i][0], spots[i][1], 0, nm[i]});
    return l.toArray(new Object[0][]);
  }

  /** Twenty four names in a space of about 170 blocks: the busy scene of the declutter. */
  static void crowd(int cx, int cz) {
    String[] ids = {"noctis:vesper_town", "noctis:vesper_castle", "noctis:blood_cathedral", "noctis:hunter_village", "noctis:moonhowl_circle", "noctis:pack_camp", "noctis:strigoi_crypt",
        "noctis:werewolf_den", "noctis:witchfinder_spire", "noctis:dawn_chapel", "noctis:ivory_keep", "noctis:thorn_court", "noctis:cinder_palace", "noctis:ashen_warcamp", "noctis:moon_shrine",
        "noctis:vesper_manor", "noctis:fang_hold", "noctis:frostfang_lodge", "noctis:lantern_hospice", "noctis:wolf_den", "noctis:scarlet_belfry", "noctis:velvet_caravan", "noctis:bone_basilica", "noctis:pale_necropolis"};
    String[] nm = {"Vharndale", "Vaelcrest", "Morrowmere", "Kirkbarrow", "Ashenholt", "Fangmoor", "Hollowmere", "Greywolf", "Greywatch", "Dawnward", "Saint Orrin", "Thornwick", "Cinderhall", "Ashenfall", "Moonlit",
        "Thirteen Hours", "Longfang", "Frostfang", "Lanternside", "Marrow", "Scarlet Hour", "Velvetroad", "Drownedbone", "Palewick"};
    var keys = new long[ids.length];
    var names = new ArrayList<PlaceNames.Place>();
    for (int i = 0; i < ids.length; i++) {
      int ns = ids[i].indexOf(':');
      int x = cx + (i % 6) * 34 - 85 + (i * 7 % 5), z = cz + (i / 6) * 38 - 60 + (i * 11 % 7);
      keys[i] = Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", ids[i].substring(ns + 1)), x, z);
      names.add(new PlaceNames.Place("minecraft:overworld", ids[i], x >> 4, z >> 4, x, 70, z, 40, nm[i], 0, -1, 0, 500L + i, 1));
    }
    AtlasClient.siteKeys = keys;
    AtlasClient.siteOwner = new byte[ids.length];
    for (int i = 0; i < ids.length; i++) AtlasClient.siteOwner[i] = (byte) (1 + i % 3);
    AtlasClient.sitePose = new int[ids.length];
    AtlasClient.sitesVersion++;
    PlaceNet.apply(new PlaceNet.Sync(true, names));
  }

  static void look(MapScreen m, float yaw, float pitch, float dist, int i) {
    AtlasShowcase.view(m, yaw, pitch, dist, at[i][0], at[i][1]);
  }

  static void look(MapScreen m, float yaw, float pitch, float dist, double x, double z) {
    AtlasShowcase.view(m, yaw, pitch, dist, x, z);
  }

  static void lang(Minecraft mc, String code) {
    mc.getLanguageManager().setSelected(code);
    mc.options.languageCode = code;
    mc.reloadResourcePacks();
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = false;
    int open = AtlasShowcase.ring(mc, time);
    if (time == open - 5) {
      AtlasShowcase.marks(AtlasShowcase.CX, AtlasShowcase.CZ);
      AtlasClient.state = AtlasShowcase.staged(AtlasShowcase.CX, AtlasShowcase.CZ);
      stage(mc, AtlasShowcase.CX, AtlasShowcase.CZ, GROUP_A);
    }
    if (time == open) {
      AtlasConfig.filters(AtlasFilter.DEFAULT);
      AtlasConfig.put(AtlasConfig.MODEL_HIDES_ICON, false);
      mc.setScreen(new MapScreen());
    }
    if (time < open) return;
    int t = time - open;
    if (mc.screen instanceof MapScreen m) {
      if (t == 3) {
        m.bits(AtlasFilter.DEFAULT);
        m.showPanel(-1);
        look(m, 20, 52, 700, 0, 60);
      }
      if (t == 70) {
        System.out.println("NOCTIS POLISH library " + MapMinis.library().size() + " error '" + MapMinis.error + "'");
        Showcase.shot(mc, "atlas_polish_overview");
      }
      if (t == 72) look(m, 15, 50, 520, 0, -90);
      if (t == 120) Showcase.shot(mc, "atlas_polish_villages");
      if (t == 122) look(m, 25, 48, 230, 0);
      if (t == 170) Showcase.shot(mc, "atlas_polish_village_plains");
      if (t == 172) look(m, 25, 48, 230, 1);
      if (t == 220) Showcase.shot(mc, "atlas_polish_village_desert");
      if (t == 222) look(m, 25, 48, 230, 2);
      if (t == 270) Showcase.shot(mc, "atlas_polish_village_savanna");
      if (t == 272) look(m, 25, 48, 230, 3);
      if (t == 320) Showcase.shot(mc, "atlas_polish_village_snowy");
      if (t == 322) look(m, 25, 48, 230, 4);
      if (t == 370) Showcase.shot(mc, "atlas_polish_village_taiga");
      if (t == 372) look(m, 25, 48, 300, 5);
      if (t == 420) Showcase.shot(mc, "atlas_polish_castle");
      if (t == 422) look(m, 25, 48, 300, 6);
      if (t == 470) Showcase.shot(mc, "atlas_polish_town");
      if (t == 472) look(m, 25, 48, 300, 7);
      if (t == 520) Showcase.shot(mc, "atlas_polish_cathedral");
      if (t == 522) look(m, 25, 48, 260, 8);
      if (t == 570) Showcase.shot(mc, "atlas_polish_mine");
      if (t == 572) look(m, 0, 52, 760, 0, 90);
      if (t == 574) m.bits(AtlasConfig.filters() & ~(1L << AtlasFilter.MODELS));
      if (t == 620) Showcase.shot(mc, "atlas_polish_icons");
      if (t == 622) {
        m.bits(AtlasConfig.filters() | 1L << AtlasFilter.MODELS);
        stage(mc, AtlasShowcase.CX, AtlasShowcase.CZ, portals());
        look(m, 20, 50, 400, 0, 0);
      }
      if (t == 680) Showcase.shot(mc, "atlas_polish_portals");
      if (t == 682) look(m, 30, 46, 140, 0);
      if (t == 730) Showcase.shot(mc, "atlas_polish_portal_plain");
      if (t == 732) look(m, 30, 46, 140, 4);
      if (t == 780) Showcase.shot(mc, "atlas_polish_portal_nether");
      if (t == 782) {
        crowd(AtlasShowcase.CX, AtlasShowcase.CZ);
        look(m, 0, 62, 330, 0, 0);
      }
      if (t == 840) Showcase.shot(mc, "atlas_polish_crowd_mid");
      if (t == 842) look(m, 0, 62, 620, 0, 0);
      if (t == 890) Showcase.shot(mc, "atlas_polish_crowd_far");
      if (t == 892) {
        AtlasConfig.put(AtlasConfig.MAP_LABELS, AtlasOptions.Declutter.MANY);
        look(m, 0, 62, 420, 0, 0);
      }
      if (t == 940) Showcase.shot(mc, "atlas_polish_crowd_many");
      if (t == 942) {
        AtlasConfig.put(AtlasConfig.MAP_LABELS, AtlasOptions.Declutter.NORMAL);
        m.showPanel(MapScreen.P_FILTERS);
        m.scrollTo(MapScreen.P_FILTERS, 4000);
        look(m, 0, 62, 420, 0, 0);
      }
      if (t == 990) Showcase.shot(mc, "atlas_polish_panel_layers");
      if (t == 992) {
        m.showPanel(-1);
        AtlasShowcase.size(mc, 1280, 720, 1);
      }
      if (t == 1030) Showcase.shot(mc, "atlas_polish_map_s1");
      if (t == 1032) AtlasShowcase.size(mc, 1280, 720, 3);
      if (t == 1070) Showcase.shot(mc, "atlas_polish_map_s3");
      if (t == 1072) {
        AtlasShowcase.size(mc, 1280, 720, 2);
        mc.setScreen(new AtlasOptionsScreen(m));
        AtlasConfig.put(AtlasConfig.WORLD_MARKS, true);
      }
    }
    if (mc.screen instanceof AtlasOptionsScreen o) {
      int r = t - 1072;
      if (r == 5) o.scrollTo(18);
      if (r == 40) Showcase.shot(mc, "atlas_polish_options_s2");
      if (r == 42) AtlasShowcase.size(mc, 1280, 720, 1);
      if (r == 80) Showcase.shot(mc, "atlas_polish_options_s1");
      if (r == 82) AtlasShowcase.size(mc, 1280, 720, 3);
      if (r == 118) o.scrollTo(20);
      if (r == 120) Showcase.shot(mc, "atlas_polish_options_s3");
      if (r == 122) {
        AtlasShowcase.size(mc, 1280, 720, 2);
        o.scrollTo(26);
        AtlasConfig.put(AtlasConfig.POWER_PLATE, AtlasOptions.Plate.RIGHT);
        AtlasConfig.put(AtlasConfig.WORLD_MARKS_FADE, 800);
        AtlasConfig.put(AtlasConfig.DEATH_MARK, false);
      }
      if (r == 160) {
        Showcase.shot(mc, "atlas_polish_options_plate_right");
        // the setting reached the server (the integrated one): read it from the player's file there
        Showcase.run(mc, p -> System.out.println("NOCTIS POLISH death mark on the server: " + AtlasData.of(Quests.server(p)).entry(p.getUUID(), 0).deathMark));
      }
      if (r == 162) {
        AtlasConfig.put(AtlasConfig.POWER_PLATE, AtlasOptions.Plate.OFF);
        AtlasConfig.put(AtlasConfig.WORLD_MARKS, false);
      }
      if (r == 190) Showcase.shot(mc, "atlas_polish_options_plate_off");
      if (r == 192) {
        AtlasConfig.put(AtlasConfig.POWER_PLATE, AtlasOptions.Plate.LEFT);
        AtlasConfig.put(AtlasConfig.WORLD_MARKS, true);
        AtlasConfig.put(AtlasConfig.WORLD_MARKS_FADE, 1500);
        AtlasConfig.put(AtlasConfig.DEATH_MARK, true);
        lang(mc, "pt_br");
      }
      if (r == 250 && mc.screen instanceof AtlasOptionsScreen) o.scrollTo(18);
      if (r == 270) Showcase.shot(mc, "atlas_polish_options_pt_s2");
      if (r == 272) AtlasShowcase.size(mc, 1280, 720, 3);
      if (r == 300) Showcase.shot(mc, "atlas_polish_options_pt_s3");
      if (r == 302) {
        AtlasShowcase.size(mc, 1280, 720, 1);
        Showcase.run(mc, p -> System.out.println("NOCTIS POLISH death mark on the server after turning it on: " + AtlasData.of(Quests.server(p)).entry(p.getUUID(), 0).deathMark));
      }
      if (r == 330) Showcase.shot(mc, "atlas_polish_options_pt_s1");
      if (r == 332) {
        AtlasShowcase.size(mc, 1280, 720, 2);
        mc.setScreen(new MapScreen());
      }
      return;
    }
    if (mc.screen instanceof MapScreen m && t > 1500) {
      int r = t - 1500;
      if (r == 5) m.showPanel(MapScreen.P_FILTERS);
      if (r == 40) Showcase.shot(mc, "atlas_polish_map_pt_s2");
      if (r == 42) AtlasShowcase.size(mc, 1280, 720, 3);
      if (r == 80) Showcase.shot(mc, "atlas_polish_map_pt_s3");
      if (r == 82) AtlasShowcase.size(mc, 1280, 720, 1);
      if (r == 120) Showcase.shot(mc, "atlas_polish_map_pt_s1");
      if (r == 125) mc.stop();
    }
  }
}
