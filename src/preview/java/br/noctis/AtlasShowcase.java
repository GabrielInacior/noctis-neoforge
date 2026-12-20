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
  static final String Q1 = "11111111-1111-1111-1111-111111111111", Q2 = "22222222-2222-2222-2222-222222222222", Q3 = "33333333-3333-3333-3333-333333333333";

  static void view(Minecraft mc, double x, double y, double z, float yaw, float pitch) {
    Showcase.run(mc, p -> p.teleportTo(p.level(), x, y, z, java.util.Set.of(), yaw, pitch, true));
  }

  static AtlasNet.State staged(int ox, int oz) {
    var pts =
        List.of(
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_QUEST, Atlas.OVERWORLD, ox + 40, -60, oz + 190, 0xffffd86a, 0, 0, -1, 0, Q1, Component.literal("Hunt"), Component.empty()),
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_AREA, Atlas.OVERWORLD, ox - 160, -60, oz + 90, 0xff8ac0ff, 40, 0, -1, 2, Q2, Component.literal("Supply"), Component.empty()),
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_QUEST, Atlas.OVERWORLD, ox + 400, -60, oz - 80, 0xffff9a6a, 0, 0, -1, 3, Q3, Component.literal("Relic"), Component.empty()),
            new Waypoints.Point(Waypoints.Type.NEMESIS, Atlas.I_NEMESIS, Atlas.OVERWORLD, ox + 90, -60, oz + 60, 0xffe0354f, 120, 2, 0, 0, "n1", Component.literal("Vael"), Component.empty()),
            new Waypoints.Point(Waypoints.Type.DEATH, Atlas.I_DEATH, Atlas.OVERWORLD, ox - 30, -60, oz - 140, 0, 0, 0, -1, 0, "", Component.literal("Where you fell"), Component.empty()));
    return new AtlasNet.State(List.of(Q1, Q2, Q3), List.of(), "n1", pts);
  }

  /** The world map in a natural world: the player flies a ring so the terrain is captured, then the screen is opened and photographed. */
  static void map(Minecraft mc, int time) {
    mc.options.hideGui = false;
    if (time == 15)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.CREATIVE);
        put(p, "path", 1);
        put(p, "line", 1);
        put(p, "blevel", 17);
        p.getAbilities().flying = true;
        p.onUpdateAbilities();
      });
    // fly a ring around the spawn so the chunks around it are loaded and captured
    int[][] ring = {{0, 0}, {110, 0}, {200, 80}, {200, 200}, {110, 260}, {0, 250}, {-110, 260}, {-200, 200}, {-200, 80}, {-110, 0}, {0, -110}, {110, -150}, {0, -200}, {-110, -150}, {0, 0}};
    int t0 = 40, gap = 32;
    if (time >= t0 && (time - t0) % gap == 0 && (time - t0) / gap < ring.length) {
      int[] at = ring[(time - t0) / gap];
      Showcase.run(mc, p -> p.teleportTo(p.level(), at[0] + .5, 150, at[1] + .5, java.util.Set.of(), 30, 10, true));
    }
    int open = t0 + gap * ring.length + 60;
    if (time == open - 20) {
      int ox = 0, oz = 0;
      var st = staged(ox, oz);
      AtlasClient.state = st;
      AtlasClient.siteKeys = new long[] {Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "vesper_town"), ox + 120, oz + 40), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "blood_cathedral"), ox - 90, oz + 160), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "moonhowl_circle"), ox + 200, oz - 20), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "hunter_village"), ox - 180, oz - 100)};
      AtlasClient.siteOwner = new byte[] {1, 1, 2, 4};
      AtlasClient.version++;
    }
    if (time == open) mc.setScreen(new MapScreen());
    if (time == open + 5 && mc.screen instanceof MapScreen m) {
      m.cam.x = 40;
      m.cam.z = 60;
      m.cam.yaw = 20;
      m.cam.pitch = 48;
      m.cam.dist = 380;
      m.cam.touch();
    }
    if (time == open + 80) Showcase.shot(mc, "atlas_map_en");
    if (time == open + 82 && mc.screen instanceof MapScreen m) {
      m.cam.pitch = 90;
      m.cam.yaw = 0;
      m.cam.touch();
    }
    if (time == open + 100) Showcase.shot(mc, "atlas_map_top");
    if (time == open + 102 && mc.screen instanceof MapScreen m) {
      m.cam.pitch = 34;
      m.cam.dist = 260;
      m.cam.yaw = -35;
      m.cam.x = 100;
      m.cam.z = 50;
      m.cam.touch();
    }
    if (time == open + 120) Showcase.shot(mc, "atlas_map_low_angle");
    if (time == open + 122 && mc.screen instanceof MapScreen m) {
      m.cam.dist = 520;
      m.cam.pitch = 52;
      m.cam.yaw = 20;
      m.cam.x = 40;
      m.cam.z = 60;
      m.cam.touch();
      m.flat(true);
    }
    if (time == open + 140) Showcase.shot(mc, "atlas_map_flat");
    if (time == open + 142) {
      mc.setScreen(null);
      mc.getLanguageManager().setSelected("pt_br");
      mc.options.languageCode = "pt_br";
      mc.reloadResourcePacks();
    }
    if (time == open + 200) mc.setScreen(new MapScreen());
    if (time == open + 205 && mc.screen instanceof MapScreen m) {
      m.cam.x = 40;
      m.cam.z = 60;
      m.cam.yaw = 20;
      m.cam.pitch = 48;
      m.cam.dist = 380;
      m.cam.touch();
    }
    if (time == open + 280) Showcase.shot(mc, "atlas_map_pt");
    if (time == open + 285) {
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
    if (time == open + 287) mc.setScreen(null);
    if (time == open + 288) {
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
    // ---- the benchmark: wall clock over counters, vsync off, the same view turning every frame; one pass per quality
    int b0 = open + 295;
    if (time == b0) {
      mc.options.enableVsync().set(false);
      mc.options.framerateLimit().set(260);
      mc.setScreen(null);
      Showcase.run(mc, p -> p.teleportTo(p.level(), 40.5, 150, 60.5, java.util.Set.of(), 20, 30, true));
    }
    if (time == b0 + 20) benchStart(mc);
    if (time == b0 + 120) benchReport(mc, "world, compass only");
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
      if (time == t + 5 && mc.screen instanceof MapScreen m) {
        m.cam.x = 40;
        m.cam.z = 60;
        m.cam.pitch = 48;
        m.cam.dist = 380;
        m.cam.touch();
      }
      if (time == t + 90 && mc.screen instanceof MapScreen m) {
        MapScreen.spin = 0.6f;
        benchStart(mc);
      }
      if (time == t + 230 && mc.screen instanceof MapScreen m) {
        benchReport(mc, "map " + qs[i]);
        MapScreen.spin = 0f;
        System.out.println("NOCTIS ATLAS BENCH " + qs[i] + " draw " + m.stats());
        var tiles = MapScreen.sharedTiles();
        System.out.println("NOCTIS ATLAS BENCH " + qs[i] + " tiles " + (tiles == null ? "none" : tiles.stats()) + "; java heap +" + (used() - heap0) / 1024 + " KB while open");
        mc.setScreen(null);
      }
    }
    if (time == b0 + 130 + qs.length * 260 + 140) {
      System.out.println("NOCTIS ATLAS BENCH after closing: resident=" + MapScreen.resident() + ", java heap +" + (used() - heap0) / 1024 + " KB over the last start");
      mc.stop();
    }
  }

  static long heap0, wall0, frames0, mapFrames0, cFrames0, cNanos0, cAlloc0, cRef0, cRefN0;

  static long used() {
    var rt = Runtime.getRuntime();
    return rt.totalMemory() - rt.freeMemory();
  }

  static void benchStart(Minecraft mc) {
    CompassHud.profile = true;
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
    System.out.println(line);
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = false;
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
      AtlasClient.version++;
    }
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
