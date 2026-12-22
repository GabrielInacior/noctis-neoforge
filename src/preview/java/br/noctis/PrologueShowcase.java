package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;

/** Photographs the first hour (docs/LORE.md, "Story third round"). -PnoctisShowcase=prologue; shots run/screenshots/showcase_prologue_*.png. */
final class PrologueShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;

  static void tick(Minecraft mc, int time) {
    if (!built) {
      built = true;
      build(mc);
    }
    if (time < 60 || mc.getOverlay() != null) return;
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
      System.out.println("NOCTIS PROLOGUE " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()));
      Showcase.shot(mc, "prologue_" + id);
    });
  }

  private static void pick(Minecraft mc, int wait, int index) {
    after(wait, () -> {
      if (mc.screen instanceof DialogueScreen s) {
        s.pick(index);
      } else System.out.println("NOCTIS PROLOGUE no dialogue screen");
    });
  }

  private static void confirm(Minecraft mc, int wait) {
    after(wait, () -> {
      if (mc.screen instanceof DialogueScreen s) s.confirm(true);
    });
  }

  private static void face(ServerPlayer p, Entity e) {
    if (e == null) return;
    double dx = e.getX() - p.getX(), dz = e.getZ() - p.getZ();
    float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
    p.teleportTo(p.level(), p.getX(), p.getY(), p.getZ(), java.util.Set.of(), yaw, 4, true);
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      var s = p.level().getServer();
      var c = s.createCommandSourceStack();
      for (var cmd : new String[] {"gamerule send_command_feedback false", "gamerule advance_time false", "gamerule spawn_mobs false", "time set 14000", "weather clear", "difficulty normal", "kill @e[type=!player]"}) s.getCommands().performPrefixedCommand(c, cmd);
      p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
      p.getInventory().clearContent();
      p.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, 100000, 4, false, false));
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 4, true);
      Noctis.put(p, "path", 0);
      Noctis.put(p, Prologue.STAGE, Prologue.WAITING);
      Noctis.put(p, Prologue.SINCE, 0);
      QuestData.of(s).books.remove(p.getUUID());
    });
    after(20, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.guiScale().set(3);
      mc.resizeGui();
    });
    server(mc, 20, Prologue::begin);
    shot(mc, 115, "1_bell");
    // the warden arrives at 160 ticks; her words open a moment later
    after(52, () -> {});
    server(mc, 2, p -> face(p, Prologue.state(p).mentor));
    shot(mc, 8, "2_warden");
    shot(mc, 110, "3_words");
    pick(mc, 5, 1);
    pick(mc, 80, 0);
    after(20, () -> mc.setScreen(null));
    server(mc, 5, p -> face(p, Prologue.state(p).mentor));
    shot(mc, 50, "4_hunt");
    server(mc, 40, p -> {
      // end the hunt for the camera
      for (int i = 0; i < 8 && Trials.running(p); i++) {
        for (var id : Trials.RUNS.get(p.getUUID()).foes) {
          var e = p.level().getEntity(id);
          if (e != null) e.discard();
        }
        Trials.tick(p, p.level().getGameTime());
      }
    });
    shot(mc, 30, "5_after");
    // she explains, then offers the keys
    after(200, () -> {});
    pick(mc, 5, 0);
    pick(mc, 80, 0);
    after(60, () -> mc.setScreen(null));
    shot(mc, 200, "6_choice");
    pick(mc, 5, 0);
    shot(mc, 20, "7_confirm");
    confirm(mc, 5);
    shot(mc, 60, "7_taken");
    after(60, () -> mc.setScreen(null));
    server(mc, 40, p -> p.teleportTo(p.level(), p.getX(), p.getY(), p.getZ(), java.util.Set.of(), 180, 8, true));
    shot(mc, 80, "8_guide");
    server(mc, 5, p -> Noctis.put(p, "path", 1));
    after(60, DialogueClient::open);
    after(30, () -> {
      if (mc.screen instanceof JournalScreen j) j.select(4);
    });
    shot(mc, 30, "9_journal");
    after(30, () -> System.out.println("NOCTIS PROLOGUE done"));
  }
}
