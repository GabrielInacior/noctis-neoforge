package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import org.lwjgl.glfw.GLFW;

/**
 * Photographs the story: a scene of the campaign (Hallam Wick in the Hall), the Journal chapters of the threads, and the Chronicle of
 * the reign, in English and in Portuguese. -PnoctisShowcase=story. Every shot is run/screenshots/showcase_story_*.png.
 */
final class StoryShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;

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
      System.out.println("NOCTIS STORY " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()) + " gui=" + mc.getWindow().getGuiScaledWidth() + "x" + mc.getWindow().getGuiScaledHeight());
      Showcase.shot(mc, "story_" + id);
    });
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

  private static void leave(Minecraft mc, int wait) {
    after(wait, () -> mc.setScreen(null));
  }

  private static void pickFirst(Minecraft mc, int wait) {
    after(wait, () -> {
      if (mc.screen instanceof DialogueScreen s) {
        s.pick(0);
        s.pick(0);
      } else System.out.println("NOCTIS STORY no dialogue screen");
    });
  }

  private static void state(ServerPlayer p) {
    var s = Quests.server(p);
    var b = Quests.book(s, p);
    b.seen.clear();
    b.flags.clear();
    for (var f : new String[] {"vow_remember", "w_hallam_asked", "w_name_true", "story_tess_1", "story_tess_2", "story_major_given", "reg_in_door", "w_register_read", "reg_copy", "hos_held", "des_hid", "lb_saved", "w_enough_1", "w_enough_2", "ferryman_released"}) b.flags.add(f);
    for (var id : new String[] {"w_vow_vampire", "w_pane_1", "w_hallam_1", "w_hallam_2", "w_hallam_3", "reg_1", "reg_2", "hos_1", "des_1", "lb_1", "w_trial_over", "w_trial_limiar", "ferryman_4"}) b.seen.add(id);
    Journals.changed(p);
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      var s = p.level().getServer();
      var c = s.createCommandSourceStack();
      for (var cmd : new String[] {"gamerule advance_time false", "gamerule spawn_mobs false", "time set 18000", "weather clear", "difficulty peaceful", "kill @e[type=!player]"}) s.getCommands().performPrefixedCommand(c, cmd);
      p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
      put(p, "path", 1);
      put(p, "line", Bloodline.VESPER + 1);
      put(p, "blevel", 25);
      Quests.enabledOverride = true;
      QuestData.of(s).books.remove(p.getUUID());
      state(p);
    });
    after(20, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN);
    });
    scale(mc, 5, 1280, 800, 3);

    // ---- English: a scene, then its choice, then the Journal chapters, then the Chronicle
    server(mc, 10, p -> {
      var b = QuestData.of(p.level().getServer()).books.get(p.getUUID());
      b.seen.remove("w_hallam_2");
      b.resume.clear();
      Story.open(p, DialogueScripts.get("w_hallam_2"));
    });
    shot(mc, 160, "en_scene");
    pickFirst(mc, 5);
    shot(mc, 120, "en_scene_next");
    leave(mc, 5);
    after(10, DialogueClient::open);
    after(25, () -> {
      if (mc.screen instanceof JournalScreen j) j.select(4);
    });
    shot(mc, 20, "en_journal");
    leave(mc, 5);
    server(mc, 10, p -> {
      Noctis.data(p).putInt(Verdict.ENDING, 3);
      var book = Story.chronicle(p);
      p.setItemInHand(InteractionHand.MAIN_HAND, book);
      p.openItemGui(book, InteractionHand.MAIN_HAND);
    });
    after(40, () -> {
      if (!(mc.screen instanceof net.minecraft.client.gui.screens.inventory.BookViewScreen))
        Showcase.run(mc, p -> p.openItemGui(p.getItemInHand(InteractionHand.MAIN_HAND), InteractionHand.MAIN_HAND));
    });
    shot(mc, 60, "en_chronicle");
    leave(mc, 5);

    // ---- Portuguese, the same three
    language(mc, 10, "pt_br");
    scale(mc, 60, 1280, 800, 3);
    server(mc, 10, p -> {
      var b = QuestData.of(p.level().getServer()).books.get(p.getUUID());
      b.seen.remove("w_hallam_2");
      b.resume.clear();
      Story.open(p, DialogueScripts.get("w_hallam_2"));
    });
    shot(mc, 160, "pt_scene");
    leave(mc, 5);
    after(10, DialogueClient::open);
    after(25, () -> {
      if (mc.screen instanceof JournalScreen j) j.select(4);
    });
    shot(mc, 20, "pt_journal");
    leave(mc, 5);
    server(mc, 10, p -> {
      var book = Story.chronicle(p);
      p.setItemInHand(InteractionHand.MAIN_HAND, book);
      p.openItemGui(book, InteractionHand.MAIN_HAND);
    });
    shot(mc, 60, "pt_chronicle");
    leave(mc, 5);
    language(mc, 10, "en_us");
    after(60, () -> System.out.println("NOCTIS STORY done"));
  }
}
