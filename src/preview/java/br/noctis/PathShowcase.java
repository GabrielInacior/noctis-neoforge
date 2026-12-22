package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;
import org.lwjgl.glfw.GLFW;

/**
 * The Path screen (docs/PROGRESSION.md "Depth round"): a mid-game and a late character, every tab, GUI scales 1 to 3, then the power spike
 * cue and the Web with feat points. -PnoctisShowcase=path. Shots: run/screenshots/showcase_path_*.png. Never shipped.
 */
final class PathShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static boolean built;
  private static int at, idle;

  private static void after(int wait, Runnable r) {
    STEPS.add(new Step(wait, r));
  }

  private static void server(Minecraft mc, int wait, java.util.function.Consumer<ServerPlayer> task) {
    after(wait, () -> Showcase.run(mc, task));
  }

  private static void shot(Minecraft mc, int wait, String id) {
    after(wait, () -> {
      mc.getToastManager().clear();
      Showcase.shot(mc, "path_" + id);
    });
  }

  private static void scale(Minecraft mc, int wait, int s) {
    after(wait, () -> {
      mc.options.guiScale().set(s);
      mc.resizeGui();
    });
  }

  private static void tab(Minecraft mc, int wait, int t) {
    after(wait, () -> {
      mc.getToastManager().clear();
      if (mc.screen instanceof ProgressScreen ps) {
        ps.tab = t;
        ps.scroll = 0;
      }
    });
  }

  private static void character(ServerPlayer p, int level) {
    p.setGameMode(GameType.CREATIVE);
    put(p, "path", 1);
    put(p, "line", Bloodline.linesOf(1)[0] + 1);
    put(p, "blevel", level);
    data(p).remove("web");
    data(p).remove("pg");
    Web.reset(p);
    WebShowcase.walk(p, 1, 3);
    int n = 0;
    for (var a : Arts.of(1)) {
      if (a.level() > Math.min(level, 60) || a.kind() == Arts.Kind.FORM || n >= 9) continue;
      data(p).putInt("mx." + a.id(), n % 3 == 0 ? 400 : n % 3 == 1 ? 60 : 12);
      n++;
    }
    Progress.addRenown(p, level >= 100 ? 1500 : 140);
    Progress.chooseDoctrine(p, 0, 0);
    if (level >= 50) Progress.chooseDoctrine(p, 1, 1);
    if (level >= 80) Progress.chooseDoctrine(p, 2, 2);
    Feats.add(p, "kills", "", level >= 100 ? 1400 : 340);
    Feats.add(p, "nemesis", "", level >= 100 ? 7 : 1);
    Feats.set(p, "level", "", level);
    Feats.add(p, "elites", "", 12);
    var pu = MightNet.build(p);
    Progress.pg(p).putIntArray("sp", new int[] {Math.max(1, pu.power() * 88 / 100), Math.max(1, pu.hp() - 7), Math.max(1, pu.hit() * 9 / 10), Math.max(1, pu.speed() - 4), Math.max(0, pu.reduction() - 3)});
    int[] hist = new int[10];
    for (int i = 0; i < Math.min(10, level / 10); i++) hist[i] = 500 + i * i * 150 + i * 400;
    Progress.pg(p).putIntArray("hist", hist);
    int slot = 0;
    for (var a : Arts.of(1)) {
      if (a.kind() != Arts.Kind.ATTACK || !data(p).contains("mx." + a.id()) || slot >= 2) continue;
      Glyphs.set(p, Arts.ALL.indexOf(a), 0, slot == 0 ? ProgData.GLYPH_AT.get("pierce") : ProgData.GLYPH_AT.get("siphon"));
      slot++;
    }
    if (level >= 100) {
      Progress.paragonXp(p, 140000);
      for (int t = 0; t < 4; t++) Progress.track(p, t, 1);
      Progress.track(p, 3, 1);
      Progress.seti(p, "tmax", 5);
      Progress.setTorment(p, 3);
      Progress.setTitle(p, ProgData.FEAT_AT.get("thousand_cuts"));
    }
    Progress.changed(p);
    Web.sync(p);
    Arts.sync(p);
    Might.apply(p);
    MightNet.send(p, true);
    Progress.sync(p);
  }

  static void tick(Minecraft mc, int time) {
    Showcase.setup(mc, time);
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
    STEPS.get(at++).run.run();
  }

  private static void build(Minecraft mc) {
    after(5, () -> {
      mc.options.pauseOnLostFocus = false;
      GLFW.glfwSetWindowSize(mc.getWindow().handle(), 1280, 800);
    });
    scale(mc, 15, 2);
    server(mc, 5, p -> character(p, 100));
    after(40, () -> mc.setScreen(new ProgressScreen(1)));
    for (int t = 0; t < 5; t++) {
      tab(mc, 12, t);
      shot(mc, 14, "L100_tab" + t);
    }
    // the small and the big GUI
    for (int s : new int[] {1, 3}) {
      scale(mc, 12, s);
      for (int t : new int[] {0, 1, 2}) {
        tab(mc, 10, t);
        shot(mc, 12, "scale" + s + "_tab" + t);
      }
    }
    scale(mc, 12, 2);
    // a mid-game character
    server(mc, 5, p -> character(p, 55));
    after(30, () -> mc.setScreen(new ProgressScreen(1)));
    tab(mc, 12, 0);
    shot(mc, 14, "L55_tab0");
    tab(mc, 12, 1);
    shot(mc, 14, "L55_tab1");
    tab(mc, 12, 4);
    shot(mc, 14, "L55_tab4");
    after(10, () -> mc.setScreen(null));
    // the power spike cue
    server(mc, 10, p -> {
      Progress.spike(p, 100);
    });
    shot(mc, 14, "spike");
    after(60, () -> {});
  }
}
