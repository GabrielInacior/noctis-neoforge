package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.AABB;
import org.lwjgl.glfw.GLFW;

/**
 * Plays the three Gehena Seats in the real client: the key opens the pocket room, the Elder receives, an audience is opened by a real
 * right click, then the siege begins (Court out of the chart, ward up) and the kit is watched for a few seconds. -PnoctisShowcase=seats.
 * Every shot is run/screenshots/showcase_seats_*.png.
 */
final class SeatsShowcase {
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
      System.out.println("NOCTIS SEATS " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()));
      Showcase.shot(mc, "seats_" + id);
    });
  }

  private static void log(String s) {
    System.out.println("NOCTIS SEATS " + s);
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static Dread.Boss boss(ServerLevel l, Seat.Spec s) {
    var all = l.getEntitiesOfClass(Dread.Boss.class, new AABB(SeatArena.originX(s) - 40, SeatArena.FLOOR - 4, -40, SeatArena.originX(s) + 40, SeatArena.FLOOR + 30, 40), b -> b.kind() == s.kind());
    return all.isEmpty() ? null : all.getFirst();
  }

  private static void look(ServerPlayer p, ServerLevel l, double x, double y, double z, double tx, double ty, double tz) {
    double dx = tx - x, dz = tz - z, dy = ty - (y + 1.62);
    float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)), pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
    p.teleportTo(l, x, y, z, Set.of(), yaw, pitch, true);
  }

  /** From the player's own cell, or from a spot nearer the Elder, looking at the Elder. */
  private static void watch(ServerPlayer p, Seat.Spec s, double back, double up) {
    var b = boss(hall, s);
    if (b == null) {
      log("no boss for " + s.slug());
      return;
    }
    look(p, hall, SeatArena.originX(s) + .5, SeatArena.FLOOR + 1 + up, b.getZ() + back, b.getX(), b.getY() + 1.3, b.getZ());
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

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "difficulty normal");
      p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
      p.setInvulnerable(true);
      put(p, "path", 1);
      put(p, "blevel", 80);
      put(p, "line", 1);
      put(p, "rep1", 0);
      data(p).remove("tess");
      data(p).remove("bonds");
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
    for (var s : new Seat.Spec[] {Seat.RADA, Seat.NAAMAH, Seat.STEINAR}) elder(mc, s);
    after(30, () -> log("done"));
  }

  private static void elder(Minecraft mc, Seat.Spec s) {
    String id = s.slug();
    // the key's door, as the operator command: the room is built, the Elder is at home
    server(mc, 20, p -> {
      log(id + " enter " + SeatArena.enter(p, s));
    });
    server(mc, 50, p -> {
      log(id + " in " + p.level().dimension().identifier() + " at " + p.blockPosition() + ", boss " + boss(hall, s));
      look(p, hall, SeatArena.originX(s) + .5, SeatArena.FLOOR + 3.2, SeatArena.reach(s) - 2.5, SeatArena.originX(s) + .5, SeatArena.FLOOR + 3, 0);
    });
    shot(mc, 20, id + "_room");
    server(mc, 5, p -> watch(p, s, 5.5, 0));
    shot(mc, 25, id + "_elder");
    // a real right click at the Elder
    server(mc, 5, p -> watch(p, s, 3.2, 0));
    after(15, () -> {
      mc.player.getInventory().setSelectedSlot(8);
      net.minecraft.client.KeyMapping.click(mc.options.keyUse.getKey());
    });
    shot(mc, 40, id + "_audience");
    after(10, () -> mc.setScreen(null));
    // the siege: the Court out of the chart, the ward up
    server(mc, 10, p -> {
      var b = boss(hall, s);
      if (b != null) Seat.begin(b);
      watch(p, s, 8, 0);
    });
    shot(mc, 50, id + "_siege");
    server(mc, 80, p -> watch(p, s, 8, 0));
    shot(mc, 20, id + "_kit_a");
    server(mc, 70, p -> watch(p, s, 8, 0));
    shot(mc, 20, id + "_kit_b");
    server(mc, 70, p -> watch(p, s, 8, 0));
    shot(mc, 20, id + "_kit_c");
    // the room is left as it was: the Elder and the Court go home
    server(mc, 20, p -> {
      var b = boss(hall, s);
      log(id + " end: boss " + (b == null ? "none" : b.getHealth()));
      cmd(p, "kill @e[type=!player,x=" + SeatArena.originX(s) + ",y=" + SeatArena.FLOOR + ",z=0,distance=..60]");
      Hall.leave(p);
    });
  }
}
