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
import net.minecraft.world.phys.AABB;
import org.lwjgl.glfw.GLFW;

/**
 * Plays the Verdict in the real client: a vampire sworn to Maren with the other three Tesserae in the Corona stands at her altar,
 * befriends her (the Corona is whole), then a second time takes the Tessera by force (the Echo becomes a boss in the Hall, falls, and
 * the oath is lost). -PnoctisShowcase=vault. Every shot is run/screenshots/showcase_vault_*.png.
 */
final class VaultShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static ServerLevel hall;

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

  /** The toasts the setup earns, the chat and the title card are cleared two ticks before the frame so that they do not cover the room. */
  private static void shot(Minecraft mc, int wait, String id) {
    after(Math.max(1, wait - 2), () -> {
      mc.getToastManager().clear();
      mc.gui.getChat().clearMessages(false);
      mc.gui.clearTitles();
    });
    after(2, () -> {
      System.out.println("NOCTIS VAULT " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()));
      Showcase.shot(mc, "vault_" + id);
    });
  }

  private static void log(String s) {
    System.out.println("NOCTIS VAULT " + s);
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static void look(ServerPlayer p, ServerLevel l, double x, double y, double z, double tx, double ty, double tz) {
    double dx = tx - x, dz = tz - z, dy = ty - (y + 1.62);
    float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)), pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
    p.teleportTo(l, x, y, z, Set.of(), yaw, pitch, true);
  }

  private static void answer(Minecraft mc, int wait, String key) {
    after(wait, () -> {
      if (!(mc.screen instanceof DialogueScreen s)) {
        log("no screen for " + key);
        return;
      }
      var options = s.view.options();
      for (int i = 0; i < options.size(); i++)
        if (options.get(i).text().getContents() instanceof TranslatableContents t && t.getKey().equals("noctis.dlg." + key)) {
          s.pick(i);
          s.pick(i);
          return;
        }
      log("option not found: " + key + " of " + options.size());
    });
  }

  private static void pick(Minecraft mc, int wait, int index) {
    after(wait, () -> {
      if (mc.screen instanceof DialogueScreen s) {
        s.pick(index);
        s.pick(index);
      } else log("no screen to pick " + index);
    });
  }

  private static void confirm(Minecraft mc, int wait) {
    after(wait, () -> {
      if (mc.screen instanceof DialogueScreen s) s.confirm(true);
      else log("no confirm box");
    });
  }


  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "difficulty normal");
      p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
      p.setInvulnerable(true);
      put(p, "blevel", 80);
      Nemesis.data(p.level().getServer()).reset();
      hall = p.level().getServer().getLevel(Hall.KEY);
    });
    after(60, () -> {
      mc.options.pauseOnLostFocus = false;
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.hideGui = false;
      mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.FULL);
      GLFW.glfwSetWindowSize(mc.getWindow().handle(), 1280, 800);
    });
    after(15, () -> {
      mc.options.guiScale().set(3);
      mc.resizeGui();
    });

    // ---- a whole Corona opens the Vault
    server(mc, 20, p -> {
      put(p, "path", 1);
      put(p, "line", 1);
      data(p).remove("tess");
      data(p).remove(Vault.DEED);
      data(p).remove("flag:vault_reign");
      for (int k = 0; k < 4; k++) Compact.set(p, k, k == 0 ? Compact.GIVEN : k == 1 ? Compact.SLAIN : Compact.STOLEN);
      Verdict.corona(p);
      if (!Hall.inHall(p)) Hall.enter(p);
      double ox = Hall.originX(1) + .5;
      look(p, hall, ox, Hall.FLOOR + 1, 4.5, ox, Hall.FLOOR, 0.5);
      log("open " + Vault.open(p));
    });
    shot(mc, 40, "door");
    server(mc, 10, p -> {
      Vault.enter(p);
      double ox = Vault.originX(1) + .5;
      look(p, hall, ox, Hall.FLOOR + 1, Vault.R - 3.5, ox, Hall.FLOOR + 3, -(Vault.R - 4));
    });
    shot(mc, 80, "room");
    server(mc, 10, p -> {
      double ox = Vault.originX(1) + .5;
      look(p, hall, ox, Hall.FLOOR + 1, -(Vault.R - 8), ox, Hall.FLOOR + 3, -(Vault.R - 4));
    });
    shot(mc, 30, "throne");
    server(mc, 10, p -> Vault.throne(p));
    shot(mc, 40, "scene");
    pick(mc, 10, 0);
    shot(mc, 30, "steps");
    after(10, () -> mc.setScreen(null));
    server(mc, 10, p -> {
      double ox = Vault.originX(1) + .5;
      look(p, hall, ox + 9, Hall.FLOOR + 1, 2, ox - 6, Hall.FLOOR + 3, -6);
    });
    shot(mc, 30, "ring");
    server(mc, 10, p -> Vault.leave(p));
    after(30, () -> log("done"));
  }
}
