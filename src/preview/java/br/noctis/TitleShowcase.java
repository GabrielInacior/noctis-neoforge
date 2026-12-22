package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import org.lwjgl.glfw.GLFW;

/**
 * Photographs the title screen at several window sizes and GUI scales and measures its cost, without opening a world.
 * -PnoctisPreview -PnoctisShowcase=title. Shots: run/screenshots/showcase_title_*.png; lines start with NOCTIS TITLE.
 * Never shipped.
 */
final class TitleShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at, idle;

  static void tick(Minecraft mc) {
    if (STEPS.isEmpty()) build(mc);
    if (mc.getOverlay() != null) return;
    if (at >= STEPS.size()) {
      mc.stop();
      return;
    }
    if (++idle < STEPS.get(at).delay) return;
    idle = 0;
    STEPS.get(at++).run.run();
  }

  private static void after(int wait, Runnable r) {
    STEPS.add(new Step(wait, r));
  }

  private static void size(Minecraft mc, int width, int height, int scale) {
    after(5, () -> {
      GLFW.glfwRestoreWindow(mc.getWindow().handle());
      GLFW.glfwSetWindowPos(mc.getWindow().handle(), 0, 40);
      GLFW.glfwSetWindowSize(mc.getWindow().handle(), width, height);
    });
    after(8, () -> {
      mc.options.guiScale().set(scale);
      mc.resizeGui();
    });
  }

  private static void shot(Minecraft mc, int wait, String name) {
    after(wait, () -> mc.getToastManager().clear());
    after(2, () -> {
      var w = mc.getWindow();
      System.out.println("NOCTIS TITLE shot " + name + " window=" + w.getWidth() + "x" + w.getHeight()
          + " gui=" + w.getGuiScaledWidth() + "x" + w.getGuiScaledHeight() + " scale=" + w.getGuiScale()
          + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()));
      Showcase.shot(mc, "title_" + name);
    });
  }

  private static void build(Minecraft mc) {
    after(1, () -> {
      mc.options.pauseOnLostFocus = false;
      mc.options.enableVsync().set(false);
      mc.options.framerateLimit().set(260);
    });
    size(mc, 1280, 720, 3);
    after(80, () -> {});                       // the first fade
    shot(mc, 1, "1280x720_g3");
    after(40, () -> {});
    shot(mc, 1, "1280x720_g3_later");
    size(mc, 1280, 720, 1);
    shot(mc, 20, "1280x720_g1");
    size(mc, 854, 480, 2);
    shot(mc, 20, "854x480_g2");
    size(mc, 1920, 1080, 4);
    shot(mc, 20, "1920x1080_g4");
    size(mc, 1920, 1080, 3);
    shot(mc, 20, "1920x1080_g3");
    size(mc, 1920, 1080, 2);
    shot(mc, 20, "1920x1080_g2");
    size(mc, 2560, 1080, 4);
    shot(mc, 20, "2560x1080_g4");
    size(mc, 1280, 720, 3);
    after(20, TitleScene::strike);
    after(1, () -> Showcase.shot(mc, "title_lightning"));
    after(30, () -> {});
    after(1, () -> GLFW.glfwSetCursorPos(mc.getWindow().handle(), 20, 40));
    shot(mc, 40, "mouse_left");
    after(1, () -> GLFW.glfwSetCursorPos(mc.getWindow().handle(), 1260, 700));
    shot(mc, 40, "mouse_right");
    after(5, () -> mc.setScreen(new OptionsScreen(mc.screen, mc.options, false)));
    shot(mc, 30, "options");
    after(5, () -> mc.setScreen(new TitleScreen()));
    // cost: frames per second and time spent drawing, scene on and off
    size(mc, 1920, 1080, 3);
    for (int round = 0; round < 3; round++) {
      for (boolean on : new boolean[] {true, false}) {
        after(5, () -> Config.TITLE_SCENE.set(on));
        after(60, () -> {
          TitleScene.nanos = 0;
          TitleScene.frames = 0;
        });
        after(60, () -> System.out.println("NOCTIS TITLE perf scene=" + on + " fps=" + mc.getFps()
            + " cpu_us_per_frame=" + (TitleScene.frames == 0 ? 0 : TitleScene.nanos / TitleScene.frames / 1000) + " frames=" + TitleScene.frames));
      }
    }
    shot(mc, 10, "off");
    after(5, () -> Config.TITLE_SCENE.set(true));
  }
}
