package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.Denizens.Denizen;
import br.noctis.Quest.State;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import org.lwjgl.glfw.GLFW;

/**
 * Plays the conversation, the Journal and the tracker through the real payloads and photographs them, in English and then in
 * Portuguese at other GUI scales. -PnoctisShowcase=dialogue. Every shot is run/screenshots/showcase_dlg_*.png.
 */
final class DialogueShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static Denizen bellamy, lucan;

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
      System.out.println("NOCTIS DIALOGUE " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName())
          + " gui=" + mc.getWindow().getGuiScaledWidth() + "x" + mc.getWindow().getGuiScaledHeight());
      Showcase.shot(mc, "dlg_" + id);
    });
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static Denizen resident(ServerPlayer p, int role, double x) {
    var d = Denizens.spawn(p.level(), BlockPos.containing(x, -60, 3.5), 0, role, 3);
    d.setNoAi(true);
    d.snapTo(x, -60, 3.5, 180, 0);
    d.setYHeadRot(180);
    d.setYBodyRot(180);
    return d;
  }

  private static void talk(Minecraft mc, int wait, java.util.function.Supplier<Denizen> who) {
    server(mc, wait, p -> Dialogue.open(p, who.get()));
  }

  /** Clicks the answer whose text has this translation key, as the player would (skipping the typing first). */
  private static void answer(Minecraft mc, int wait, String key) {
    after(wait, () -> {
      if (!(mc.screen instanceof DialogueScreen s)) {
        System.out.println("NOCTIS DIALOGUE no screen for " + key);
        return;
      }
      var options = s.view.options();
      for (int i = 0; i < options.size(); i++)
        if (options.get(i).text().getContents() instanceof TranslatableContents t && t.getKey().equals(key)) {
          s.pick(i);
          s.pick(i);
          return;
        }
      System.out.println("NOCTIS DIALOGUE option not found: " + key);
    });
  }

  private static void say(Minecraft mc, int wait, String english) {
    answer(mc, wait, T.key(english));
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

  private static void reset(ServerPlayer p) {
    var data = QuestData.of(p.level().getServer());
    data.books.remove(p.getUUID());
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 18000");
      cmd(p, "weather clear");
      cmd(p, "difficulty peaceful");
      cmd(p, "kill @e[type=!player]");
      p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
      put(p, "path", 1);
      put(p, "line", Bloodline.VESPER + 1);
      put(p, "blevel", 25);
      reset(p);
    });
    after(20, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN);
      mc.options.hideGui = false;
    });
    scale(mc, 5, 1280, 800, 3);
    server(mc, 10, p -> {
      bellamy = resident(p, 0, .5);
      lucan = resident(p, 1, 2.5);
      Dialogue.cast(bellamy, "bellamy");
      Dialogue.cast(lucan, "lucan");
    });

    // ---- English, scale 3
    // the first conversation is opened with a real right click, and the Journal below with its real key
    after(30, () -> {
      mc.player.getInventory().setSelectedSlot(5);
      mc.player.setYRot(0);
      mc.player.setXRot(8);
    });
    after(10, () -> {
      System.out.println("NOCTIS DIALOGUE right click on " + (mc.hitResult instanceof net.minecraft.world.phys.EntityHitResult e ? e.getEntity().getName().getString() : String.valueOf(mc.hitResult == null ? null : mc.hitResult.getType())) + " at " + mc.player.position() + " yaw " + mc.player.getYRot());
      net.minecraft.client.KeyMapping.click(mc.options.keyUse.getKey());
    });
    shot(mc, 70, "en_hub");
    say(mc, 5, "You have something on your mind.");
    shot(mc, 130, "en_scene_locked");
    answer(mc, 5, "noctis.dlg.bellamy_1.start.o4");
    leave(mc, 40);

    server(mc, 10, p -> {
      var b = Quests.book(Quests.server(p), p);
      b.seen.add("bellamy_1");
      b.seen.add("bellamy_2");
      b.resume.put("bellamy_3", "explain");
    });
    talk(mc, 10, () -> bellamy);
    say(mc, 40, "Where were we?");
    shot(mc, 150, "en_scene_defining");
    answer(mc, 5, "noctis.dlg.bellamy_3.explain.o3");
    shot(mc, 25, "en_confirm");
    after(5, () -> {
      if (mc.screen instanceof DialogueScreen s) s.confirm(true);
    });
    shot(mc, 140, "en_after_defining");
    leave(mc, 5);

    // ---- work: offer and accept a cull from Lucan
    server(mc, 10, p -> {
      var q = DialogueQuests.offer(p, lucan, "cull");
      System.out.println("NOCTIS DIALOGUE cull offer " + (q == null ? "none" : q.id));
    });
    talk(mc, 10, () -> lucan);
    say(mc, 40, "I am looking for work.");
    shot(mc, 190, "en_offer");
    say(mc, 5, "I will do it.");
    shot(mc, 110, "en_accepted");
    leave(mc, 5);

    // some progress, a finished quest and a second live one for the Journal
    server(mc, 10, p -> {
      var s = Quests.server(p);
      var b = Quests.book(s, p);
      for (var q : b.quests)
        if (q.state == State.ACTIVE && q.template.equals("cull")) {
          var o = q.objectives.getFirst();
          Quests.progress(s, p, b, q, o, Math.max(1, o.goal * 2 / 5), Quests.clock(s));
        }
      var q = DialogueQuests.offer(p, bellamy, "supply");
      if (q != null) Quests.accept(p, q);
      var old = DialogueQuests.offer(p, bellamy, "relic");
      if (old == null) {
        put(p, "blevel", 40);
        old = DialogueQuests.offer(p, bellamy, "relic");
      }
      if (old != null) {
        Quests.accept(p, old);
        Quests.abandon(p, old);
      }
      Journals.changed(p);
    });
    shot(mc, 50, "en_tracker");

    after(5, () -> net.minecraft.client.KeyMapping.click(DialogueClient.JOURNAL.getKey()));
    shot(mc, 30, "en_journal");
    after(5, () -> {
      if (mc.screen instanceof JournalScreen j) j.askAbandon();
    });
    shot(mc, 15, "en_journal_abandon");
    leave(mc, 5);
    after(10, DialogueClient::open);
    after(25, () -> {
      if (mc.screen instanceof JournalScreen j) j.select(2);
    });
    shot(mc, 15, "en_journal_finished");
    after(5, () -> {
      if (mc.screen instanceof JournalScreen j) j.select(3);
    });
    shot(mc, 15, "en_journal_choices");
    leave(mc, 5);

    // ---- Portuguese, scale 2
    language(mc, 10, "pt_br");
    scale(mc, 60, 1280, 800, 2);
    server(mc, 10, p -> {
      var b = Quests.book(Quests.server(p), p);
      b.seen.remove("bellamy_1");
      b.seen.remove("bellamy_2");
      b.seen.remove("bellamy_3");
      b.resume.clear();
    });
    talk(mc, 20, () -> bellamy);
    shot(mc, 70, "pt2_hub");
    say(mc, 5, "You have something on your mind.");
    shot(mc, 160, "pt2_scene_locked");
    leave(mc, 5);
    after(10, DialogueClient::open);
    shot(mc, 30, "pt2_journal");
    leave(mc, 5);

    // ---- Portuguese, scale 4: the smallest screen the game allows
    scale(mc, 10, 1280, 960, 4);
    server(mc, 10, p -> {
      var b = Quests.book(Quests.server(p), p);
      b.seen.add("bellamy_1");
      b.seen.add("bellamy_2");
      b.seen.remove("bellamy_3");
      b.decisions.clear();
      b.resume.clear();
      b.resume.put("bellamy_3", "explain");
    });
    talk(mc, 20, () -> bellamy);
    say(mc, 40, "Where were we?");
    shot(mc, 170, "pt4_scene_defining");
    answer(mc, 5, "noctis.dlg.bellamy_3.explain.o3");
    shot(mc, 25, "pt4_confirm");
    after(5, () -> {
      if (mc.screen instanceof DialogueScreen s) s.confirm(false);
    });
    leave(mc, 25);
    after(10, DialogueClient::open);
    shot(mc, 30, "pt4_journal");
    leave(mc, 5);
    shot(mc, 30, "pt4_tracker");

    // ---- Portuguese, scale 3: an offer
    scale(mc, 10, 1280, 800, 3);
    server(mc, 10, p -> {
      var s = Quests.server(p);
      var b = Quests.book(s, p);
      b.quests.removeIf(q -> lucan.getUUID().equals(q.giver));
      DialogueQuests.offer(p, lucan, "cull");
    });
    talk(mc, 10, () -> lucan);
    say(mc, 40, "I am looking for work.");
    shot(mc, 220, "pt3_offer");
    leave(mc, 5);

    language(mc, 10, "en_us");
    after(60, () -> System.out.println("NOCTIS DIALOGUE done"));
  }
}
