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
 * the oath is lost). -PnoctisShowcase=verdict. Every shot is run/screenshots/showcase_verdict_*.png.
 */
final class VerdictShowcase {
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

  private static void shot(Minecraft mc, int wait, String id) {
    after(wait, () -> {
      System.out.println("NOCTIS VERDICT " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()));
      Showcase.shot(mc, "verdict_" + id);
    });
  }

  private static void log(String s) {
    System.out.println("NOCTIS VERDICT " + s);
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

  private static BlockPos altar;

  private static Dread.Boss echo() {
    var all = hall.getEntitiesOfClass(Dread.Boss.class, new AABB(Hall.originX(1) - 40, Hall.FLOOR - 4, -40, Hall.originX(1) + 40, Hall.FLOOR + 30, 40));
    return all.isEmpty() ? null : all.getFirst();
  }

  /** Looks at the altar of Vesper from three blocks toward the crossing. */
  private static void stand(ServerPlayer p) {
    double ox = Hall.originX(1) + .5;
    double dx = ox - (altar.getX() + .5), dz = .5 - (altar.getZ() + .5);
    double len = Math.max(.001, Math.sqrt(dx * dx + dz * dz));
    look(p, hall, altar.getX() + .5 + dx / len * 3, Hall.FLOOR + 1, altar.getZ() + .5 + dz / len * 3, altar.getX() + .5, Hall.FLOOR + 2, altar.getZ() + .5);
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

  private static void prepare(Minecraft mc, int wait) {
    server(mc, wait, p -> {
      put(p, "path", 1);
      put(p, "line", 1);
      data(p).remove(Verdict.ORPHANED);
      data(p).remove(Verdict.ENDING);
      data(p).remove(Verdict.UNTIL);
      data(p).remove("tess");
      Compact.set(p, 1, Compact.SLAIN);
      Compact.set(p, 2, Compact.STOLEN);
      Compact.set(p, 3, Compact.GIVEN);
      if (!Hall.inHall(p)) Hall.enter(p);
      log("ready " + Verdict.ready(p) + " at " + p.level().dimension().identifier());
    });
    server(mc, 40, p -> {
      if (altar == null) {
        var found = new BlockPos[1];
        double ox = Hall.originX(1);
        for (int x = (int) ox - 30; x <= ox + 30 && found[0] == null; x++)
          for (int z = -30; z <= 30 && found[0] == null; z++)
            for (int y = Hall.FLOOR; y <= Hall.FLOOR + 3; y++) {
              var pos = new BlockPos(x, y, z);
              if (Hall.lineOfAltar(net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(hall.getBlockState(pos).getBlock()).getPath()) == 0) {
                found[0] = pos;
                break;
              }
            }
        altar = found[0];
        log("altar of Vesper at " + altar);
      }
      stand(p);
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

    // ---- the answer that befriends: say what she wanted
    prepare(mc, 20);
    server(mc, 20, p -> log("opened " + (Elders.open(p, 0, altar) != null)));
    shot(mc, 50, "start");
    pick(mc, 20, 2);
    shot(mc, 30, "want_confirm");
    confirm(mc, 10);
    shot(mc, 60, "want");
    after(10, () -> mc.setScreen(null));
    server(mc, 20, p -> {
      log("after befriend: tessera " + Compact.how(p, 0) + " ending " + data(p).getIntOr(Verdict.ENDING, 0));
      double ox = Hall.originX(1) + .5;
      look(p, hall, ox, Hall.FLOOR + 6.2, 1.0, ox, Hall.FLOOR + 7.6, -4.5);
    });
    after(2, () -> mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN));
    shot(mc, 40, "corona");
    after(2, () -> mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.FULL));

    // ---- the answer that kills: the Echo steps down and the Hall stops protecting
    prepare(mc, 20);
    server(mc, 20, p -> log("opened " + (Elders.open(p, 0, altar) != null)));
    shot(mc, 30, "start_again");
    pick(mc, 20, 0);
    shot(mc, 30, "take_confirm");
    confirm(mc, 10);
    shot(mc, 60, "take");
    after(10, () -> mc.setScreen(null));
    server(mc, 40, p -> {
      var b = echo();
      log("echo " + (b == null ? "none" : "alive, owner marked " + b.getPersistentData().getIntOr(Verdict.TAG, 0) + " lifted " + Verdict.lifted(p)));
      if (b != null) look(p, hall, b.getX(), Hall.FLOOR + 1, b.getZ() + 9, b.getX(), b.getY() + 1.3, b.getZ());
    });
    shot(mc, 50, "fight");
    server(mc, 120, p -> {
      var b = echo();
      if (b != null) look(p, hall, b.getX(), Hall.FLOOR + 1, b.getZ() + 9, b.getX(), b.getY() + 1.3, b.getZ());
    });
    shot(mc, 20, "fight_b");
    server(mc, 20, p -> {
      var b = echo();
      if (b != null) {
        b.hurtServer(hall, hall.damageSources().playerAttack(p), 100000f);
        if (b.isAlive()) {
          b.setHealth(0.0f);
          b.die(hall.damageSources().playerAttack(p));
        }
      }
      log("echo struck, alive " + (b != null && b.isAlive()));
    });
    server(mc, 60, p -> {
      log("after kill: tessera " + Compact.how(p, 0) + " orphaned " + Verdict.orphaned(p) + " ending " + data(p).getIntOr(Verdict.ENDING, 0) + " lifted " + Verdict.lifted(p));
      double ox = Hall.originX(1) + .5;
      look(p, hall, ox, Hall.FLOOR + 6.2, 1.0, ox, Hall.FLOOR + 7.6, -4.5);
    });
    shot(mc, 40, "fell_chat");
    after(2, () -> mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN));
    shot(mc, 20, "fell_corona");
    after(2, () -> mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.FULL));
    server(mc, 20, p -> stand(p));
    server(mc, 10, p -> log("echo silent: " + (Elders.open(p, 0, altar) == null)));
    shot(mc, 20, "silent");
    server(mc, 10, p -> Hall.leave(p));
    after(30, () -> log("done"));
  }
}
