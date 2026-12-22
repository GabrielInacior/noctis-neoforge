package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import org.lwjgl.glfw.GLFW;

/**
 * Photographs the Hall of Oaths: the arrival, the rotunda, every domain from its door, from above a corner and at its altar, and
 * last an aerial cutaway with the roofs taken off. -PnoctisShowcase=hall; -Pnoctis.hallonly=a,b limits it (system property
 * noctis.ids). Shots are run/screenshots/showcase_hall_*.png.
 */
final class HallShowcase {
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

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static ServerLevel hall(ServerPlayer p) {
    return p.level().getServer().getLevel(Hall.KEY);
  }

  /** Eye at {@code eye}, looking at {@code to}. */
  private static void view(Minecraft mc, String id, int wait, Vec3 eye, Vec3 to) {
    server(mc, 2, p -> {
      double dx = to.x - eye.x, dy = to.y - eye.y, dz = to.z - eye.z;
      float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)), pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
      p.getAbilities().flying = true;
      p.onUpdateAbilities();
      p.teleportTo(hall(p), eye.x, eye.y - 1.62, eye.z, Set.of(), yaw, pitch, true);
    });
    after(wait, () -> {
      mc.getToastManager().clear();
      mc.gui.getChat().clearMessages(false);
      mc.gui.clearTitles();
      mc.options.hideGui = true;
    });
    after(2, () -> Showcase.shot(mc, "hall_" + id));
  }

  private static Vec3 v(double x, double y, double z) {
    return new Vec3(x + .5, Hall.FLOOR + y, z + .5);
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      p.setGameMode(GameType.SPECTATOR);
      put(p, "path", 1);
      HallBuilder.finish(hall(p));
      Hall.arrive(p, hall(p));
    });
    after(40, () -> {
      mc.options.pauseOnLostFocus = false;
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.hideGui = true;
      mc.options.renderDistance().set(14);
      mc.options.fov().set(80);
      mc.options.gamma().set(.5);
      GLFW.glfwSetWindowSize(mc.getWindow().handle(), 1280, 800);
    });
    after(100, () -> {});
    String only = System.getProperty("noctis.ids", "");
    var want = only.isEmpty() ? null : java.util.Set.of(only.split(","));
    if (want == null || want.contains("core")) {
      view(mc, "00_arrival", 100, v(0, 8.6, 45), v(0, 9.5, 0));
      view(mc, "00b_organ", 40, v(0, 7.6, 40), v(0, 18, 52));
      view(mc, "00c_organ_far", 40, v(0, 1.7, -4), v(0, 13, 52));
      view(mc, "01_stair", 50, v(3, 8.6, 41), v(-2, 5, 0));
      view(mc, "02_brink", 60, v(5, 2.6, 22), v(-3, 3, -10));
      view(mc, "03_deep", 50, v(-12, -4.4, 6), v(2, 6, -3));
      view(mc, "04_north", 60, v(0, 4, 12), v(0, 6, -60));
      view(mc, "05_west", 40, v(-28, 2.6, 2), v(-80, 4, 0));
      view(mc, "05b_thresholds", 60, v(-50, 2.6, 2), v(-68, 4, -8));
      view(mc, "05c_window", 60, v(-58, 5, 3), v(-62, 2, -30));
      view(mc, "05d_wolfway", 60, v(1, 2.6, -48), v(0, 6, -90));
      view(mc, "05e_huntway", 60, v(48, 2.6, -2), v(90, 5, 2));
      view(mc, "05f_balcony", 40, v(10, 12.6, 12), v(-18, 8, -8));
      view(mc, "06_outside", 100, v(72, 68, 72), v(0, 4, -26));
    }
    var lines = new String[] {"vesper", "strigoi", "lilin", "draugr", "frost", "moonhowl", "bloodmaw", "thornhide", "bjorn", "dawn", "gunwarden", "arcanum", "nightblade"};
    for (var line : lines) {
      if (want != null && !want.contains(line)) continue;
      // positions in the domain's own axes: u from its door to the back, v to the right
      for (var shot : new double[][] {{2, 0, 6, 24, 0, 5}, {4, -5, 10, 22, 4, 1}, {16, 4, 4.5, 27, 0, 5}}) {
        String name = shot[0] == 2 ? "a_wide" : shot[0] == 4 ? "b_corner" : "c_altar";
        server(mc, 1, p -> {});
        var eye = new Vec3[2];
        server(mc, 2, p -> {
          var d = HallPlan.get(p.level().getServer()).domains().get(HallPlan.line(line));
          var door = d.door();
          double fx = -d.front().getX(), fz = -d.front().getZ(), rx = -fz, rz = fx;
          double scale = line.equals("bjorn") ? 1.15 : 1;
          eye[0] = new Vec3(door.getX() + .5 + fx * shot[0] * scale + rx * shot[1], door.getY() - 1 + shot[2], door.getZ() + .5 + fz * shot[0] * scale + rz * shot[1]);
          eye[1] = new Vec3(door.getX() + .5 + fx * shot[3] * scale + rx * shot[4], door.getY() - 1 + shot[5], door.getZ() + .5 + fz * shot[3] * scale + rz * shot[4]);
          double dx = eye[1].x - eye[0].x, dy = eye[1].y - eye[0].y, dz = eye[1].z - eye[0].z;
          float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)), pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
          p.getAbilities().flying = true;
          p.onUpdateAbilities();
          p.teleportTo(hall(p), eye[0].x, eye[0].y - 1.62, eye[0].z, Set.of(), yaw, pitch, true);
        });
        after(shot[0] == 2 ? 90 : 45, () -> {
          mc.getToastManager().clear();
          mc.gui.getChat().clearMessages(false);
          mc.gui.clearTitles();
          mc.options.hideGui = true;
        });
        after(2, () -> Showcase.shot(mc, "hall_" + line + "_" + name));
      }
    }
    if (want == null || want.contains("cut")) {
      server(mc, 5, p -> {
        var l = hall(p);
        var pos = new BlockPos.MutableBlockPos();
        for (int x = -125; x <= 125; x++)
          for (int z = -165; z <= 70; z++)
            for (int y = Hall.FLOOR + 12; y < Hall.FLOOR + 62; y++)
              if (!l.getBlockState(pos.set(x, y, z)).isAir()) l.setBlock(pos, Blocks.AIR.defaultBlockState(), 2 | 16);
      });
      view(mc, "07_cutaway", 200, v(0, 115, 40), v(0, 0, -45));
      view(mc, "08_cut_vamp", 80, v(-78, 65, 45), v(-78, 0, -2));
      view(mc, "09_cut_wolf", 80, v(45, 72, -40), v(-2, 0, -100));
      view(mc, "10_cut_hunt", 80, v(78, 65, 45), v(78, 0, -2));
    }
    after(20, () -> {});
  }
}
