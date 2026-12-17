package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import org.lwjgl.glfw.GLFW;

/**
 * Photographs the conversations with the Elders of the Hall of Oaths in the real client, through the real payloads, in English and
 * in Portuguese, and the Art Library's top bar in Portuguese. -PnoctisShowcase=elders. Shots are run/screenshots/showcase_elder_*.png.
 */
final class ElderShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static BlockPos target;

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
    STEPS.get(at++).run.run();
  }

  private static void after(int wait, Runnable run) {
    STEPS.add(new Step(wait, run));
  }

  private static void server(Minecraft mc, int wait, java.util.function.Consumer<ServerPlayer> task) {
    after(wait, () -> Showcase.run(mc, task));
  }

  private static void shot(Minecraft mc, int wait, String id) {
    after(wait, () -> {
      System.out.println("NOCTIS ELDER " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName())
          + " gui=" + mc.getWindow().getGuiScaledWidth() + "x" + mc.getWindow().getGuiScaledHeight());
      Showcase.shot(mc, "elder_" + id);
    });
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static BlockPos altar(ServerLevel hall, int line) {
    int pact = Bloodline.pact(line), k = Bloodline.place(line);
    if (pact == 2) {
      int[] a = new StarHall(hall, Hall.originX(pact)).at(k, StarHall.END - 5, 0);
      return new BlockPos(Hall.originX(pact) + a[0], Hall.FLOOR + 3, a[1]);
    }
    return new Hall.Site(hall, Hall.originX(pact)).at(k, 23, 0, 3);
  }

  /** Puts the player in front of an altar of the Hall, looking at it. */
  private static void stand(ServerPlayer p, int line) {
    var hall = p.level().getServer().getLevel(Hall.KEY);
    var a = altar(hall, line);
    int pact = Bloodline.pact(line);
    double dx = Hall.originX(pact) + .5 - (a.getX() + .5), dz = .5 - (a.getZ() + .5), len = Math.sqrt(dx * dx + dz * dz);
    double x = a.getX() + .5 + dx / len * 2.6, z = a.getZ() + .5 + dz / len * 2.6;
    float yaw = (float) Math.toDegrees(Math.atan2(dx, -dz));
    p.teleportTo(hall, x, a.getY(), z, Set.of(), yaw, 22, true);
  }

  private static void visit(Minecraft mc, int wait, int pact, int sworn) {
    server(mc, wait, p -> {
      Dialogue.close(p);
      if (Hall.inHall(p)) Hall.leave(p);
      put(p, "path", pact);
      put(p, "line", sworn);
      System.out.println("NOCTIS ELDER enter pact " + pact + " " + Hall.enter(p));
    });
  }

  private static void at(Minecraft mc, int wait, int line) {
    server(mc, wait, p -> stand(p, line));
  }

  private static void speak(Minecraft mc, int wait, int line) {
    server(mc, wait, p -> {
      var s = Elders.open(p, line, altar((ServerLevel) p.level(), line));
      System.out.println("NOCTIS ELDER open " + line + " " + (s == null ? "none" : s.script));
    });
  }

  /** Clicks the answer whose text has this translation key, as the player would (skipping the typing first). */
  private static void answer(Minecraft mc, int wait, String key) {
    after(wait, () -> {
      if (!(mc.screen instanceof DialogueScreen s)) {
        System.out.println("NOCTIS ELDER no screen for " + key);
        return;
      }
      var options = s.view.options();
      for (int i = 0; i < options.size(); i++)
        if (options.get(i).text().getContents() instanceof TranslatableContents t && t.getKey().equals("noctis.dlg." + key)) {
          s.pick(i);
          s.pick(i);
          return;
        }
      System.out.println("NOCTIS ELDER option not found: " + key);
    });
  }

  private static void leave(Minecraft mc, int wait) {
    after(wait, () -> mc.setScreen(null));
  }

  private static void scale(Minecraft mc, int wait, int width, int height, int scale) {
    after(wait, () -> GLFW.glfwSetWindowSize(mc.getWindow().handle(), width, height));
    after(15, () -> {
      mc.options.guiScale().set(scale);
      mc.resizeGui();
    });
  }

  private static void language(Minecraft mc, int wait, String code) {
    after(wait, () -> {
      mc.getLanguageManager().setSelected(code);
      mc.options.languageCode = code;
      mc.reloadResourcePacks();
    });
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 18000");
      p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
      QuestData.of(p.level().getServer()).books.remove(p.getUUID());
      put(p, "blevel", 25);
    });
    after(20, () -> {
      mc.options.pauseOnLostFocus = false;
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN);
      mc.options.hideGui = false;
    });
    scale(mc, 5, 1280, 800, 3);

    // ---- English: Countess Maren, opened with a real right click on her altar
    visit(mc, 10, 1, 0);
    at(mc, 200, 0);
    server(mc, 5, p -> target = altar((ServerLevel) p.level(), 0));
    after(100, () -> {
      mc.player.getInventory().setSelectedSlot(5);
      mc.player.lookAt(net.minecraft.commands.arguments.EntityAnchorArgument.Anchor.EYES, new net.minecraft.world.phys.Vec3(target.getX() + .5, target.getY() + .6, target.getZ() + .5));
    });
    after(20, () -> {
      String hit = mc.hitResult instanceof net.minecraft.world.phys.BlockHitResult b ? b.getBlockPos() + " " + mc.level.getBlockState(b.getBlockPos()) : String.valueOf(mc.hitResult);
      System.out.println("NOCTIS ELDER right click on " + hit + " wanted " + target + " at " + mc.player.position());
      net.minecraft.client.KeyMapping.click(mc.options.keyUse.getKey());
    });
    shot(mc, 130, "en_vesper_first");
    after(5, () -> {
      if (mc.screen instanceof DialogueScreen s) s.preview();
    });
    shot(mc, 30, "en_vesper_arms");
    after(5, () -> {
      if (mc.screen instanceof HallScreen h) h.onClose();
    });
    answer(mc, 20, "oath_vesper_first.start.o4");
    shot(mc, 130, "en_vesper_decide");
    answer(mc, 5, "oath_vesper_first.decide.o1");
    shot(mc, 30, "en_vesper_confirm");
    after(5, () -> {
      if (mc.screen instanceof DialogueScreen s) s.confirm(false);
    });
    leave(mc, 25);

    // ---- English: Baba Rada, refused and then visited again
    at(mc, 20, 1);
    speak(mc, 60, 1);
    answer(mc, 110, "oath_strigoi_first.start.o1");
    shot(mc, 150, "en_strigoi_gives");
    answer(mc, 5, "oath_strigoi_first.gives.o4");
    answer(mc, 100, "oath_strigoi_first.decide.o3");
    shot(mc, 110, "en_strigoi_refused");
    leave(mc, 5);
    speak(mc, 30, 1);
    shot(mc, 160, "en_strigoi_return");
    leave(mc, 5);

    // ---- Portuguese: Jarl Bjarnulf, before and after the oath
    language(mc, 10, "pt_br");
    visit(mc, 70, 2, 0);
    at(mc, 200, Bloodline.BJORN);
    speak(mc, 120, Bloodline.BJORN);
    answer(mc, 110, "oath_bjorn_first.start.o3");
    shot(mc, 180, "pt_bjorn_wants");
    leave(mc, 5);
    server(mc, 20, p -> put(p, "line", Bloodline.BJORN + 1));
    speak(mc, 20, Bloodline.BJORN);
    shot(mc, 160, "pt_bjorn_own");
    leave(mc, 5);

    // ---- Portuguese, GUI scale 2: Mister Lamb, all the way through the oath
    scale(mc, 10, 1280, 800, 2);
    visit(mc, 20, 3, 0);
    at(mc, 200, Bloodline.NIGHTBLADE);
    speak(mc, 120, Bloodline.NIGHTBLADE);
    answer(mc, 120, "oath_nightblade_first.start.o4");
    answer(mc, 110, "oath_nightblade_first.decide.o1");
    shot(mc, 40, "pt_nightblade_confirm");
    after(5, () -> {
      if (mc.screen instanceof DialogueScreen s) s.confirm(true);
    });
    shot(mc, 160, "pt_nightblade_sworn");
    after(5, () -> {
      if (mc.screen instanceof DialogueScreen s) {
        s.pick(0);
        s.pick(0);
      }
    });
    server(mc, 120, p -> System.out.println("NOCTIS ELDER after the oath: line=" + Bloodline.line(p) + " in " + p.level().dimension().identifier()));

    // ---- Portuguese: the Art Library's top bar, at three GUI scales
    after(20, () -> mc.setScreen(new ArtScreen(3)));
    shot(mc, 40, "pt_arts_bar_2");
    scale(mc, 5, 1280, 800, 3);
    shot(mc, 40, "pt_arts_bar_3");
    scale(mc, 5, 1920, 1080, 3);
    shot(mc, 40, "pt_arts_bar_wide");
    leave(mc, 5);

    language(mc, 10, "en_us");
    after(60, () -> System.out.println("NOCTIS ELDER done"));
  }
}
