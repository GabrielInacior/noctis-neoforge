package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.Quest.Kind;
import br.noctis.Quest.Objective;
import br.noctis.Quest.State;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;
import org.lwjgl.glfw.GLFW;

/**
 * The client cost scene (docs/PERFORMANCE.md, "Client"): -PnoctisShowcase=clientperf -PnoctisClientPerf=<groups>. It stages one state after
 * another, opens the screen, and lets {@link PreviewPerf} take 400 frames of CPU time and allocation. The groups (comma list, default all
 * but atlas): hud, web, clans, journal, guide, spells, nemesis, lang, atlas. Never shipped.
 */
final class PerfShowcase {
  interface Step {
    /** True when the step is over. Called once a client tick until then. */
    boolean run(Minecraft mc);
  }

  static final List<Step> STEPS = new ArrayList<>();
  static int at, tickInStep, local;
  static boolean built;
  static final int FRAMES = Integer.getInteger("noctis.cperfframes", 400);

  static boolean group(String g) {
    String s = System.getProperty("noctis.cperfgroups", "hud,web,clans,journal,guide,spells,nemesis,lang");
    for (var x : s.split(",")) if (x.trim().equals(g)) return true;
    return false;
  }

  static void tick(Minecraft mc, int time) {
    if (!built) {
      built = true;
      build(mc);
    }
    mc.options.hideGui = false;
    mc.getToastManager().clear();
    if (time < 20) return;
    if (time == 20) {
      mc.options.enableVsync().set(false);
      mc.options.framerateLimit().set(260);
      mc.options.inactivityFpsLimit().set(net.minecraft.client.InactivityFpsLimit.MINIMIZED);
      mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
      mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN);
    }
    if (at >= STEPS.size()) {
      PreviewPerf.write(startupJson);
      System.out.println("NOCTIS CPERF done");
      mc.stop();
      return;
    }
    tickInStep++;
    if (STEPS.get(at).run(mc)) {
      at++;
      tickInStep = 0;
    }
  }

  // ----------------------------------------------------------------------------------------------- step builders

  static void once(Runnable r) {
    STEPS.add(mc -> {
      r.run();
      return true;
    });
  }

  static void wait(int ticks) {
    STEPS.add(mc -> tickInStep >= ticks);
  }

  static void server(java.util.function.Consumer<ServerPlayer> task) {
    once(() -> Showcase.run(Minecraft.getInstance(), task));
  }

  /** Waits until a condition holds (or 400 ticks have passed, and says so). */
  static void until(String what, java.util.function.BooleanSupplier ok) {
    STEPS.add(mc -> {
      if (ok.getAsBoolean()) return true;
      if (tickInStep > 400) {
        System.out.println("NOCTIS CPERF timeout waiting for " + what);
        return true;
      }
      return false;
    });
  }

  /** Records FRAMES frames after the warm-up, under {@code name}. */
  private static final String SHOTS = System.getProperty("noctis.cshots");
  private static final java.util.Set<String> SHOT_DONE = new java.util.HashSet<>();
  private static final java.util.Set<String> SHOT_OF = java.util.Set.of("web.L90.zoom1", "web.L1.fit_overview", "clans.tab0", "clans.tab2", "bonds.still", "bonds.focus", "path.tab0", "path.tab2", "path.tab4", "journal.tab0", "guide.first_page_steady", "arts.screen", "atlas.map_MEDIUM_still", "atlas.map_HIGH_still");

  static void phase(String name) {
    phase(name, FRAMES, null, 60, 0);
  }

  /** The same, but lasting at least {@code minTicks} client ticks (the frames come far faster than the ticks, and the tick series needs samples). */
  static void phase(String name, int minTicks) {
    phase(name, FRAMES, null, 60, minTicks);
  }

  /** The same with a hook that runs once a client tick while the phase records, the number of frames, the warm-up and the least number of ticks. */
  static void phase(String name, int frames, Runnable perTick, int warm, int minTicks) {
    STEPS.add(mc -> {
      if (tickInStep == 1) {
        System.gc();
        PreviewPerf.begin(name, warm);
      }
      if (perTick != null) perTick.run();
      // the screens as they are drawn, to be compared before and after a change of the drawing code (-Dnoctis.cshots=<prefix>)
      if (SHOTS != null && PreviewPerf.frames() >= 120 && SHOT_OF.contains(name) && SHOT_DONE.add(name)) Showcase.shot(mc, SHOTS + "_" + name);
      if ((PreviewPerf.frames() >= frames && tickInStep >= minTicks) || tickInStep > 2400) {
        PreviewPerf.end();
        return true;
      }
      return false;
    });
  }

  static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  /** Puts the mouse over a point of the window given in GUI pixels (the capture window has no focus, so the cursor itself is not moved: the handler is told). */
  static void mouse(Minecraft mc, double gx, double gy) {
    double sc = mc.getWindow().getGuiScale();
    try {
      var m = net.minecraft.client.MouseHandler.class.getDeclaredMethod("onMove", long.class, double.class, double.class);
      m.setAccessible(true);
      m.invoke(mc.mouseHandler, mc.getWindow().handle(), gx * sc, gy * sc);
    } catch (ReflectiveOperationException ex) {
      ex.printStackTrace();
    }
  }

  static void stage(int pact, int line, int level, boolean survival) {
    server(p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "time set 6000");
      cmd(p, "difficulty peaceful");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "kill @e[type=!player]");
      p.setGameMode(survival ? GameType.SURVIVAL : GameType.CREATIVE);
      put(p, "path", pact);
      put(p, "line", Bloodline.linesOf(pact)[line] + 1);
      put(p, "blevel", level);
      data(p).remove("web");
      Web.reset(p);
      WebShowcase.walk(p, 1, 4);
      Web.sync(p);
      Arts.sync(p);
      Might.apply(p);
      p.setHealth(p.getMaxHealth());
      MightNet.send(p, true);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 0, true);
    });
    wait(25);
  }

  // ----------------------------------------------------------------------------------------------- the scene

  static void build(Minecraft mc) {
    once(() -> startup(Minecraft.getInstance()));
    if (group("hud")) hud();
    if (group("web")) web();
    if (group("clans")) clans();
    if (group("bonds")) bonds();
    if (group("path")) path();
    if (group("journal")) journal();
    if (group("guide")) guide();
    if (group("spells")) spells();
    if (group("nemesis")) nemesis();
    if (group("atlas")) atlas();
    if (group("lang")) lang();
  }

  static String startupJson;

  /** Heap and textures after the game has loaded, the reload time, and the time to the title screen. */
  static void startup(Minecraft mc) {
    long up = System.currentTimeMillis() - java.lang.management.ManagementFactory.getRuntimeMXBean().getStartTime();
    System.gc();
    System.gc();
    var rt = Runtime.getRuntime();
    long heap = rt.totalMemory() - rt.freeMemory();
    long textures = 0, bytes = 0, noctisTex = 0, noctisBytes = 0, atlases = 0, atlasBytes = 0;
    long big = 0;
    String bigName = "";
    try {
      var f = net.minecraft.client.renderer.texture.TextureManager.class.getDeclaredField("byPath");
      f.setAccessible(true);
      @SuppressWarnings("unchecked")
      var map = (java.util.Map<net.minecraft.resources.Identifier, net.minecraft.client.renderer.texture.AbstractTexture>) f.get(mc.getTextureManager());
      for (var e : map.entrySet()) {
        var tex = e.getValue();
        try {
          var g = tex.getTexture();
          long b = 0;
          for (int m = 0; m < g.getMipLevels(); m++) b += (long) g.getWidth(m) * g.getHeight(m) * g.getDepthOrLayers() * 4;
          textures++;
          bytes += b;
          if (e.getKey().getNamespace().equals("noctis")) {
            noctisTex++;
            noctisBytes += b;
          }
          if (tex instanceof net.minecraft.client.renderer.texture.TextureAtlas) {
            atlases++;
            atlasBytes += b;
            System.out.println("NOCTIS CPERF atlas " + e.getKey() + " " + g.getWidth(0) + "x" + g.getHeight(0) + " mips=" + g.getMipLevels() + " " + b / 1024 + " KB");
          }
          if (b > big) {
            big = b;
            bigName = e.getKey().toString();
          }
        } catch (IllegalStateException ex) {
          // not uploaded yet
        }
      }
    } catch (ReflectiveOperationException ex) {
      ex.printStackTrace();
    }
    int blocks = net.minecraft.core.registries.BuiltInRegistries.BLOCK.size(), items = net.minecraft.core.registries.BuiltInRegistries.ITEM.size();
    int nb = 0, ni = 0;
    for (var b : net.minecraft.core.registries.BuiltInRegistries.BLOCK) if (net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(b).getNamespace().equals("noctis")) nb++;
    for (var b : net.minecraft.core.registries.BuiltInRegistries.ITEM) if (net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(b).getNamespace().equals("noctis")) ni++;
    String line =
        String.format(
            "\"startup\":{\"jvm_to_ready_ms\":%d,\"heap_after_gc_MB\":%.1f,\"max_heap_MB\":%d,\"textures\":%d,\"texture_MB\":%.1f,\"noctis_textures\":%d,\"noctis_texture_MB\":%.1f,\"atlases\":%d,\"atlas_MB\":%.1f,\"biggest\":\"%s\",\"biggest_KB\":%d,\"blocks\":%d,\"noctis_blocks\":%d,\"items\":%d,\"noctis_items\":%d}",
            up, heap / 1048576.0, rt.maxMemory() / 1048576, textures, bytes / 1048576.0, noctisTex, noctisBytes / 1048576.0, atlases, atlasBytes / 1048576.0, bigName, big / 1024, blocks, nb, items, ni);
    startupJson = line;
    System.out.println("NOCTIS CPERF startup " + line);
  }

  // ----------------------------------------------------------------------------------------------- hud, might, nemesis plate

  static void hud() {
    stage(1, 0, 90, true);
    once(() -> mouse(Minecraft.getInstance(), 5, 5));
    phase("hud.world_plain", 100);
    // a creature in sight: the threat word, and the aura (third person shows the particles)
    server(p -> {
      var golem = net.minecraft.world.entity.EntityType.IRON_GOLEM.create(p.level(), net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
      golem.snapTo(.5, -60, 5.5, 0, 0);
      golem.addTag("mightgolem");
      golem.setNoAi(true);
      p.level().addFreshEntity(golem);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 0, true);
    });
    wait(40);
    phase("hud.might_threat", 100);
    once(() -> Minecraft.getInstance().options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK));
    wait(10);
    phase("hud.might_aura_thirdperson", 100);
    once(() -> Minecraft.getInstance().options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON));
  }

  static void nemesis() {
    stage(1, 0, 90, true);
    server(p -> {
      NemesisBody.encounters = false;
      NemesisShowcase.history(p);
      var l = p.level();
      var d = Nemesis.data(l.getServer());
      var n = Nemesis.create(d, 0, 5, 0, new java.util.Random(5));
      if (n != null) {
        n.scars = 3;
        var m = NemesisBody.spawn(l, n, net.minecraft.core.BlockPos.containing(.5, -60, 5));
        if (m != null) {
          m.setNoAi(true);
          m.snapTo(.5, -60, 4.5, 180, 0);
          NemesisBody.live(m).parleyed = true;
        }
      }
      p.teleportTo(l, .5, -60, .5, java.util.Set.of(), 0, 6, true);
    });
    wait(60);
    phase("nemesis.plate_in_sight", 100);
    server(p -> cmd(p, "kill @e[type=!player]"));
    wait(20);
  }


  // ----------------------------------------------------------------------------------------------- the Blood Web

  static WebScreen webScreen() {
    return Minecraft.getInstance().screen instanceof WebScreen w ? w : null;
  }

  static void openWeb() {
    once(() -> Minecraft.getInstance().setScreen(new WebScreen()));
    wait(10);
  }

  static void close() {
    once(() -> {
      var mc = Minecraft.getInstance();
      mc.setScreen(null);
      mouse(mc, 3, 3);
    });
    wait(5);
  }

  static void web() {
    for (int level : new int[] {1, 90}) {
      stage(1, 0, level, false);
      openWeb();
      String n = "web.L" + level;
      once(() -> webScreen().zoom = 1);
      wait(5);
      phase(n + ".zoom1");
      once(() -> webScreen().fitMap());
      wait(5);
      phase(n + ".fit_overview");
      once(() -> webScreen().zoom = 2.2);
      wait(5);
      phase(n + ".zoom2.2");
      once(() -> {
        var w = webScreen();
        w.zoom = 1;
        w.panX = 0;
        w.panY = 0;
        // the mouse over the revealed notable node nearest to the middle of the screen
        Web.Node best = null;
        double bd = 1e9;
        for (var node : Web.NODES) {
          if (!w.shown(node.id()) || node.kind() == Web.Kind.TALENT || node.kind() == Web.Kind.ACTIVE || node.kind() == Web.Kind.ART || node.kind() == Web.Kind.ORIGIN) continue;
          int x = w.sx(node), y = w.sy(node);
          if (x < 40 || x > w.width - 40 || y < 50 || y > w.height - 40) continue;
          double d = Math.hypot(x - w.width / 2.0, y - w.height / 2.0) - (node.kind() == Web.Kind.NOTABLE ? 25 : 0);
          if (d < bd) {
            bd = d;
            best = node;
          }
        }
        if (best != null) {
          mouse(Minecraft.getInstance(), w.sx(best), w.sy(best));
          System.out.println("NOCTIS CPERF hover node " + best.id() + " " + best.name() + " at " + w.sx(best) + "," + w.sy(best));
        } else System.out.println("NOCTIS CPERF hover: no node found");
      });
      wait(8);
      once(() -> System.out.println("NOCTIS CPERF hover is on node " + webScreen().hover));
      phase(n + ".hover_tooltip");
      once(() -> {
        var w = webScreen();
        mouse(Minecraft.getInstance(), 3, 3);
        w.summary = true;
      });
      wait(5);
      phase(n + ".build_panel");
      close();
    }
    // the screens one level up: Grimoire and the arts
    stage(1, 0, 90, false);
    once(() -> Minecraft.getInstance().setScreen(new ArtScreen(1)));
    wait(10);
    phase("arts.screen");
    close();
  }

  // ----------------------------------------------------------------------------------------------- Clans

  static void clans() {
    stage(1, 0, 40, false);
    server(p -> {
      NemesisBody.encounters = false;
      NemesisShowcase.history(p);
    });
    wait(10);
    once(() -> KeyMapping.click(NemesisClient.CLANS.getKey()));
    until("the Clans screen", () -> Minecraft.getInstance().screen instanceof ClansScreen);
    wait(20);
    for (int tab = 0; tab < 5; tab++) {
      int t = tab;
      once(() -> {
        if (Minecraft.getInstance().screen instanceof ClansScreen s) s.show(t, t == 1);
      });
      wait(8);
      phase("clans.tab" + tab);
    }
    close();
  }

  // ----------------------------------------------------------------------------------------------- Bonds and Path (the depth rounds of 22/12/2026)

  /** The Bonds tab of the Clans screen over a book with 70 days of life in it (the graph is what the 240 edges of the book make), still and with a person pointed at. */
  static void bonds() {
    stage(1, 0, 40, false);
    server(p -> {
      NemesisBody.encounters = false;
      Nemesis2Showcase.world(p);
    });
    wait(10);
    once(() -> KeyMapping.click(NemesisClient.CLANS.getKey()));
    until("the Clans screen", () -> Minecraft.getInstance().screen instanceof ClansScreen);
    wait(20);
    once(() -> {
      if (Minecraft.getInstance().screen instanceof ClansScreen s) s.show(ClansScreen.BONDS, false);
    });
    wait(8);
    phase("bonds.still");
    once(() -> {
      if (Minecraft.getInstance().screen instanceof ClansScreen s) s.focus(s.busiest(), 0);
    });
    wait(8);
    phase("bonds.focus");
    once(() -> {
      if (Minecraft.getInstance().screen instanceof ClansScreen s) s.show(ClansScreen.WORLD, false);
    });
    wait(8);
    phase("bonds.world_tab");
    close();
  }

  /** The Path screen, every tab, at Blood Level 90 with a doctrine, glyphs and some feats. */
  static void path() {
    stage(1, 0, 90, false);
    server(p -> {
      Progress.chooseDoctrine(p, 0, 0);
      Progress.addRenown(p, 4000);
      Progress.sync(p);
    });
    wait(10);
    once(() -> Minecraft.getInstance().setScreen(new ProgressScreen(1)));
    until("the Path screen", () -> Minecraft.getInstance().screen instanceof ProgressScreen);
    wait(20);
    for (int tab = 0; tab < ProgressScreen.TABS.length; tab++) {
      int t = tab;
      once(() -> {
        if (Minecraft.getInstance().screen instanceof ProgressScreen s) s.tab = t;
      });
      wait(8);
      phase("path.tab" + tab);
    }
    close();
  }

  // ----------------------------------------------------------------------------------------------- Journal

  static void journal() {
    stage(1, 0, 40, false);
    server(p -> {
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
    wait(10);
    once(DialogueClient::open);
    until("the Journal", () -> Minecraft.getInstance().screen instanceof JournalScreen);
    wait(20);
    for (int t = 0; t < 5; t++) {
      int tab = t;
      once(() -> {
        if (Minecraft.getInstance().screen instanceof JournalScreen j) j.select(tab);
      });
      wait(8);
      phase("journal.tab" + tab);
    }
    close();
  }

  // ----------------------------------------------------------------------------------------------- Guide

  static void guide() {
    stage(1, 0, 40, false);
    once(() -> GuideScreen.open(1));
    until("the Guide", () -> Minecraft.getInstance().screen instanceof GuideScreen);
    wait(20);
    phase("guide.first_page_steady");
    // every page of the Guide: build the layout (timed by hand), then let the frames render it
    var ids = new ArrayList<String>();
    STEPS.add(mc -> {
      if (!(mc.screen instanceof GuideScreen g)) return true;
      if (tickInStep == 1) {
        ids.addAll(Guide.index().pages.keySet());
        System.out.println("NOCTIS CPERF guide pages " + ids.size());
        PreviewPerf.begin("guide.all_pages", 0);
      }
      int i = tickInStep - 1;
      if (i >= ids.size()) {
        PreviewPerf.end();
        return true;
      }
      long t = System.nanoTime(), b = PreviewPerf.alloc();
      g.go(ids.get(i), false);
      g.laid();
      PreviewPerf.note("guide.page_build", System.nanoTime() - t, PreviewPerf.alloc() - b);
      return false;
    });
    // the second visit of every page: the parsed pages are cached by now, the laid-out page is not (it is built again on every move)
    STEPS.add(mc -> {
      if (!(mc.screen instanceof GuideScreen g)) return true;
      if (tickInStep == 1) PreviewPerf.begin("guide.all_pages_again", 0);
      int i = tickInStep - 1;
      if (i >= ids.size()) {
        PreviewPerf.end();
        return true;
      }
      long t = System.nanoTime(), b = PreviewPerf.alloc();
      g.go(ids.get(i), false);
      g.laid();
      PreviewPerf.note("guide.page_build", System.nanoTime() - t, PreviewPerf.alloc() - b);
      return false;
    });
    // typing in the search box: the first keystroke builds the haystack of every page
    STEPS.add(mc -> {
      if (!(mc.screen instanceof GuideScreen g)) return true;
      if (tickInStep == 1) PreviewPerf.begin("guide.search", 0);
      String[] typed = {"b", "bl", "blo", "bloo", "blood", "blood w", "blood we", "blood web", "moon", "moonlight", "silver"};
      int i = tickInStep - 1;
      if (i >= typed.length) {
        PreviewPerf.end();
        return true;
      }
      if (i == 0) g.haystack = null;
      long t = System.nanoTime(), b = PreviewPerf.alloc();
      g.search.setValue(typed[i]);
      g.results();
      PreviewPerf.note(i == 0 ? "guide.search_first_keystroke(with_haystack)" : "guide.search_keystroke", System.nanoTime() - t, PreviewPerf.alloc() - b);
      return false;
    });
    wait(5);
    phase("guide.search_results_shown");
    close();
  }

  // ----------------------------------------------------------------------------------------------- spells

  static int cast;

  static void spells() {
    stage(1, 0, 90, false);
    server(p -> SpellShowcase.stage(p, 1, Bloodline.linesOf(1)[0], true, false));
    wait(30);
    once(() -> Minecraft.getInstance().options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK));
    wait(10);
    String[] arts = {"blood_bolt", "crimson_chain", "hex_of_frailty", "moon_eclipse"};
    Runnable caster =
        () -> {
          var mc = Minecraft.getInstance();
          PreviewPerf.peak(mc);
          if (PerfShowcase.tickInStep % 8 != 0) return;
          int k = cast++;
          Showcase.run(mc, p -> {
            for (int i = 0; i < 5; i++) data(p).remove("cast" + i);
            data(p).remove("lock");
            put(p, "power", 4000);
            p.setHealth(p.getMaxHealth());
            if (k % 3 == 2) Powers.cast(p, k / 3 % 5);
            else {
              var spell = Spellcraft.of(arts[k % arts.length]);
              if (spell != null) Spellcraft.cast(p, spell, null);
              else Arts.cast(p, Arts.ALL.get(Arts.index(arts[k % arts.length])));
            }
          });
        };
    phase("spells.casting_every_8_ticks", FRAMES, caster, 60, 300);
    once(() -> System.out.println("NOCTIS CPERF spells peak active lights " + PreviewPerf.peakLights + ", particles " + PreviewPerf.peakParticles));
    once(() -> Minecraft.getInstance().options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON));
    server(p -> {
      cmd(p, "kill @e[type=!player]");
      SpellKit.clear();
    });
    wait(40);
  }

  // ----------------------------------------------------------------------------------------------- Atlas: compass, markers, map

  static void atlas() {
    STEPS.add(mc -> {
      // the ring of the capture: flies the player over terrain so the map has something to draw, then stages the places and marks
      int open = AtlasShowcase.ring(mc, tickInStep + 14);
      if (tickInStep + 14 > open) {
        var l = new ArrayList<Marks.Mark>(AtlasClient.marks);
        for (int i = 0; i < 56; i++) {
          double a = i * 2.399963;
          int r = 40 + i * 9;
          Marks.add(l, "Mark " + i, Atlas.OVERWORLD, AtlasShowcase.CX + (int) (Math.cos(a) * r), -2048, AtlasShowcase.CZ + (int) (Math.sin(a) * r), 1 + i % 6, 1 + i % 8);
        }
        AtlasClient.marks = List.copyOf(l);
        AtlasClient.version++;
        AtlasShowcase.stageMany(mc, AtlasShowcase.CX, AtlasShowcase.CZ);
        return true;
      }
      return false;
    });
    once(() -> Minecraft.getInstance().setScreen(null));
    server(p -> p.teleportTo(p.level(), AtlasShowcase.CX + 40.5, 190, AtlasShowcase.CZ + 60.5, java.util.Set.of(), 20, 30, true));
    wait(40);
    phase("atlas.compass_and_world_marks_64_marks", 200);
    for (var q : new AtlasConfig.Quality[] {AtlasConfig.Quality.MEDIUM, AtlasConfig.Quality.HIGH}) {
      once(() -> {
        AtlasConfig.put(AtlasConfig.MAP_QUALITY, q);
        var mc = Minecraft.getInstance();
        mc.setScreen(new MapScreen());
        MapScreen.spin = 0f;
      });
      wait(5);
      once(() -> {
        if (Minecraft.getInstance().screen instanceof MapScreen m) AtlasShowcase.view(m, 20, 48, 380, 40, 60);
      });
      wait(60);
      phase("atlas.map_" + q + "_still");
      once(() -> MapScreen.spin = 0.6f);
      phase("atlas.map_" + q + "_turning");
      once(() -> {
        MapScreen.spin = 0f;
        Minecraft.getInstance().setScreen(null);
      });
      wait(5);
    }
  }

  // ----------------------------------------------------------------------------------------------- language change and reload

  static volatile long reloadNs;
  static volatile boolean reloaded;

  static void reload(String lang) {
    once(() -> {
      var mc = Minecraft.getInstance();
      reloaded = false;
      // a debug logger makes the manager build the profiled reload, which logs how long every listener took
      org.apache.logging.log4j.core.config.Configurator.setLevel("net.minecraft.server.packs.resources.ReloadableResourceManager", org.apache.logging.log4j.Level.DEBUG);
      long t0 = System.nanoTime();
      if (lang != null) {
        mc.getLanguageManager().setSelected(lang);
        mc.options.languageCode = lang;
      }
      mc.reloadResourcePacks().thenRun(() -> {
        reloadNs = System.nanoTime() - t0;
        reloaded = true;
      });
    });
    STEPS.add(mc -> {
      if (!reloaded) return false;
      System.out.println("NOCTIS CPERF reload " + (lang == null ? "same language" : lang) + " " + reloadNs / 1_000_000 + " ms");
      PreviewPerf.rows("reload." + (lang == null ? "same" : lang), reloadNs);
      return true;
    });
    wait(10);
  }

  static void lang() {
    stage(1, 0, 90, false);
    reload(null);
    for (String lang : new String[] {"pt_br", "en_us"}) {
      reload(lang);
      // the first frames after a change of language: caches of text rebuild here
      once(() -> Minecraft.getInstance().setScreen(new WebScreen()));
      phase(lang + ".web_first_frames", 100, null, 0, 0);
      once(() -> Minecraft.getInstance().setScreen(null));
      once(() -> GuideScreen.open(1));
      until("the Guide", () -> Minecraft.getInstance().screen instanceof GuideScreen);
      phase(lang + ".guide_first_frames", 100, null, 0, 0);
      close();
    }
  }
}
