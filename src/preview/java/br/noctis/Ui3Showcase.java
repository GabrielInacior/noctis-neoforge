package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import org.lwjgl.glfw.GLFW;

/**
 * Walks every Noctis screen and HUD and photographs it (docs/UI.md). -PnoctisShowcase=ui3. Shots:
 * run/screenshots/showcase_ui_<pass>_<name>.png. Passes come from the file run/ui3.txt (one "name width height scale lang" per line;
 * default a_en), and -Dnoctis.ids is not used. Never shipped.
 */
final class Ui3Showcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static boolean built;
  private static int at, idle;
  private static String tag = "a";
  private static Set<String> only;
  private static Denizens.Denizen bellamy, lucan;

  private static final class Set<T> extends java.util.HashSet<T> {}

  static void tick(Minecraft mc, int time) {
    if (!built) {
      built = true;
      build(mc);
    }
    if (time < 40 || mc.getOverlay() != null) return;
    if (at >= STEPS.size()) {
      mc.stop();
      return;
    }
    if (++idle < STEPS.get(at).delay) return;
    idle = 0;
    try {
      STEPS.get(at++).run.run();
    } catch (RuntimeException ex) {
      System.out.println("NOCTIS UI step failed " + ex);
      ex.printStackTrace();
    }
  }

  private static void after(int wait, Runnable r) {
    STEPS.add(new Step(wait, r));
  }

  private static void server(Minecraft mc, int wait, java.util.function.Consumer<ServerPlayer> task) {
    after(wait, () -> Showcase.run(mc, task));
  }

  private static void shot(Minecraft mc, int wait, String name) {
    var t = tag;
    after(wait, () -> mc.getToastManager().clear());
    after(3, () -> {
      System.out.println("NOCTIS UI " + t + " " + name + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName())
          + " gui=" + mc.getWindow().getGuiScaledWidth() + "x" + mc.getWindow().getGuiScaledHeight());
      Showcase.shot(mc, "ui_" + t + "_" + name);
    });
  }

  private static void open(Minecraft mc, int wait, java.util.function.Supplier<net.minecraft.client.gui.screens.Screen> s) {
    after(wait, () -> mc.setScreen(s.get()));
  }

  private static void close(Minecraft mc) {
    after(4, () -> mc.setScreen(null));
  }

  private static void window(Minecraft mc, int width, int height, int scale) {
    after(5, () -> GLFW.glfwSetWindowSize(mc.getWindow().handle(), width, height));
    after(12, () -> {
      mc.options.guiScale().set(scale);
      mc.resizeGui();
    });
  }

  private static void language(Minecraft mc, String code) {
    after(5, () -> {
      mc.getLanguageManager().setSelected(code);
      mc.options.languageCode = code;
      mc.reloadResourcePacks();
    });
    after(100, () -> {});
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static Denizens.Denizen resident(ServerPlayer p, int role, double x) {
    var d = Denizens.spawn(p.level(), BlockPos.containing(x, -60, 3.5), 0, role, 3);
    d.setNoAi(true);
    d.snapTo(x, -60, 3.5, 180, 0);
    d.setYHeadRot(180);
    d.setYBodyRot(180);
    return d;
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 13000");
      cmd(p, "weather clear");
      cmd(p, "kill @e[type=!player]");
      NemesisBody.encounters = false;
      p.setGameMode(GameType.CREATIVE);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
      PathShowcase.character(p, 60);
      NemesisShowcase.history(p);
      bellamy = resident(p, 0, .5);
      lucan = resident(p, 1, 2.5);
      Dialogue.cast(bellamy, "bellamy");
      Dialogue.cast(lucan, "lucan");
      var q = DialogueQuests.offer(p, lucan, "cull");
      if (q != null) Quests.accept(p, q);
      var q2 = DialogueQuests.offer(p, bellamy, "supply");
      if (q2 != null) Quests.accept(p, q2);
      Journals.changed(p);
    });
    after(20, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN);
      mc.options.pauseOnLostFocus = false;
      mc.options.hideGui = false;
    });
    var spec = new ArrayList<String>();
    try {
      var f = mc.gameDirectory.toPath().resolve("ui3.txt");
      if (java.nio.file.Files.exists(f)) spec.addAll(java.nio.file.Files.readAllLines(f));
    } catch (java.io.IOException ex) {
      throw new java.io.UncheckedIOException(ex);
    }
    if (spec.isEmpty()) spec.add("a 1280 800 3 en_us");
    String lang = "en_us";
    for (var line : spec) {
      var t = line.trim().split("\\s+");
      if (t.length < 5) continue;
      tag = t[0];
      if (!t[4].equals(lang)) {
        language(mc, t[4]);
        lang = t[4];
      }
      only = null;
      if (t.length > 5) {
        only = new Set<>();
        only.addAll(java.util.Arrays.asList(t[5].split(",")));
      }
      window(mc, Integer.parseInt(t[1]), Integer.parseInt(t[2]), Integer.parseInt(t[3]));
      walk(mc);
    }
    if (!lang.equals("en_us")) language(mc, "en_us");
  }

  private static boolean want(String group) {
    return only == null || only.contains(group);
  }

  private static Grimoire book(Minecraft mc) {
    return mc.screen instanceof Grimoire g ? g : null;
  }

  private static void walk(Minecraft mc) {
    if (want("book")) {
      server(mc, 5, p -> {
        p.setGameMode(GameType.CREATIVE);
        menu(p);
      });
      shot(mc, 25, "book_pact");
      after(2, () -> { if (book(mc) != null) book(mc).page = 3; });
      shot(mc, 8, "book_oaths");
      after(2, () -> { if (book(mc) != null) book(mc).page = 4; });
      shot(mc, 8, "book_journey");
      close(mc);
      server(mc, 3, Ledger::wheel);
      shot(mc, 20, "wheel");
      close(mc);
    }
    if (want("web")) {
      open(mc, 5, WebScreen::new);
      after(4, () -> { if (mc.screen instanceof WebScreen s) s.fitMap(); });
      shot(mc, 20, "web_fit");
      after(2, () -> { if (mc.screen instanceof WebScreen s) { s.zoom = 1.6; s.press(2); } });
      shot(mc, 18, "web_close");
      after(2, () -> { if (mc.screen instanceof WebScreen s) s.summary = true; });
      shot(mc, 10, "web_build");
      close(mc);
    }
    if (want("arts")) {
      open(mc, 5, () -> new ArtScreen(1));
      shot(mc, 20, "arts");
      close(mc);
    }
    if (want("guide")) {
      after(5, () -> GuideScreen.open(null));
      shot(mc, 25, "guide_home");
      after(2, () -> GuideScreen.openPage("alchemy"));
      shot(mc, 15, "guide_page");
      close(mc);
    }
    if (want("path")) {
      open(mc, 5, () -> new ProgressScreen(1));
      for (int t = 0; t < 5; t++) {
        int tab = t;
        after(4, () -> { if (mc.screen instanceof ProgressScreen s) { s.tab = tab; s.scroll = 0; } });
        shot(mc, 12, "path" + t);
      }
      close(mc);
    }
    if (want("codex")) {
      after(5, () -> CodexScreen.open(1));
      after(3, () -> { if (mc.screen instanceof CodexScreen s) { s.chapter = 2; s.entry = 1; } });
      shot(mc, 12, "codex");
      after(2, () -> CodexScreen.open(0));
      shot(mc, 12, "codex_atlas");
      close(mc);
    }
    if (want("clans")) {
      after(5, () -> net.minecraft.client.KeyMapping.click(NemesisClient.CLANS.getKey()));
      shot(mc, 45, "clans0");
      for (int t = 1; t < 7; t++) {
        int tab = t;
        after(3, () -> { if (mc.screen instanceof ClansScreen s) s.show(tab, tab == 1 || tab == 6); });
        shot(mc, 22, "clans" + t);
      }
      close(mc);
    }
    if (want("journal")) {
      after(5, DialogueClient::open);
      shot(mc, 30, "journal");
      for (int t = 1; t < 4; t++) {
        int tab = t;
        after(3, () -> { if (mc.screen instanceof JournalScreen j) j.select(tab); });
        shot(mc, 10, "journal" + t);
      }
      close(mc);
    }
    if (want("dialogue")) {
      server(mc, 8, p -> Dialogue.open(p, bellamy));
      shot(mc, 80, "dialogue");
      close(mc);
      open(mc, 8, () -> new HallScreen(Bloodline.VESPER, null));
      shot(mc, 20, "hall");
      close(mc);
    }
    if (want("map")) {
      open(mc, 8, MapScreen::new);
      shot(mc, 70, "map");
      close(mc);
      open(mc, 5, () -> new AtlasOptionsScreen(null));
      shot(mc, 20, "options");
      close(mc);
    }
    if (want("forge")) {
      server(mc, 5, p -> {
        p.setGameMode(GameType.SURVIVAL);
        for (int i = 0; i < 9; i++) data(p).remove("acc" + i);
        for (String id : new String[] {"sanguine_signet", "crimson_cincture", "bloodrose_clasp", "vein_charm"})
          Accessories.attune(p, new ItemStack(Foundry.item(id)));
        Accessories.open(p);
      });
      shot(mc, 25, "accessories");
      close(mc);
      server(mc, 5, p -> {
        var gear = Foundry.item("eternal_vesper_blade").getDefaultInstance();
        Runes.set(gear, java.util.List.of(Runes.entry(Runes.FANG, Runes.FLAWLESS)));
        p.openMenu(new SimpleMenuProvider((id, inv, pl) -> {
          var m = new Forge.RuneMenu(id, inv, ContainerLevelAccess.NULL);
          m.box.setItem(Forge.GEAR, gear);
          m.box.setItem(2, Runes.stack(Runes.VITAE, Runes.RADIANT));
          m.box.setItem(Forge.CATALYST, new ItemStack(Foundry.item("ichor"), 3));
          return m;
        }, Component.literal("Runeforge")));
      });
      shot(mc, 25, "runeforge");
      close(mc);
      server(mc, 5, p -> p.openMenu(new SimpleMenuProvider((id, inv, pl) -> {
        var m = new Forge.AnvilMenu(id, inv, ContainerLevelAccess.NULL);
        m.box.setItem(0, Foundry.item("eternal_vesper_blade").getDefaultInstance());
        m.box.setItem(1, new ItemStack(Foundry.item("blood_vial"), 12));
        m.box.setItem(2, new ItemStack(Foundry.item("ichor"), 6));
        return m;
      }, Component.literal("Sanguine Anvil"))));
      shot(mc, 25, "anvil");
      close(mc);
      open(mc, 10, () -> new net.minecraft.client.gui.screens.inventory.InventoryScreen(mc.player));
      shot(mc, 15, "inventory");
      close(mc);
      open(mc, 5, () -> new net.minecraft.client.gui.screens.PauseScreen(true));
      shot(mc, 10, "pause");
      close(mc);
    }
    if (want("hud")) {
      server(mc, 5, p -> {
        p.setGameMode(GameType.SURVIVAL);
        put(p, "power", 62);
        data(p).remove("end");
        Web.sync(p);
        Ledger.screen(p, -3);
      });
      shot(mc, 60, "hud");
      after(3, QuickCast::toggle);
      shot(mc, 8, "hud_spells");
      after(3, QuickCast::toggle);
      server(mc, 3, p -> Progress.spike(p, 100));
      shot(mc, 15, "hud_spike");
    }
  }
}
