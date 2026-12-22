package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.GameType;

/** The verbs, the Capstone Capstones and an Ultimate Art in the world. -PnoctisShowcase=verbs. Shots: run/screenshots/showcase_verbs_*.png. Never shipped. */
final class VerbsShowcase {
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
    // cleared one tick before the grab: the frame that is saved was drawn before this step runs
    after(Math.max(1, wait - 1), () -> {
      mc.getToastManager().clear();
      mc.gui.getChat().clearMessages(false);
      if (!id.startsWith("dawn") && !id.startsWith("red")) mc.gui.clearTitles();
    });
    after(2, () -> {
      mc.getToastManager().clear();
      Showcase.shot(mc, "verbs_" + id);
    });
  }

  private static void command(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  /** A fresh character on an empty spot, looking down the +z axis. */
  private static void stage(ServerPlayer p, int pact, double x, String doctrine) {
    command(p, "kill @e[type=!player]");
    Verbs.forget(p.getUUID());
    Ultimate.forget(p.getUUID());
    p.setGameMode(GameType.CREATIVE);
    put(p, "path", pact);
    put(p, "blevel", 100);
    data(p).remove("web");
    data(p).remove("pg");
    data(p).remove("trialwait");
    Web.reset(p);
    for (int t = 1; t < 3; t++)
      for (int o = 0; o < 3; o++)
        if (ProgData.DOCTRINE[pact][t][o].id().equals(doctrine)) Progress.seti(p, "doc", ProgData.withPick(0, t, o));
    Progress.changed(p);
    Web.sync(p);
    Arts.sync(p);
    p.teleportTo(p.level(), x, -60, .5, java.util.Set.of(), 0, 32, true);
    p.setHealth(p.getMaxHealth());
  }

  private static void foes(ServerPlayer p, double ahead, int n) {
    for (int i = 0; i < n; i++) {
      var z = EntityType.HUSK.create(p.level(), EntitySpawnReason.TRIGGERED);
      double a = (i - (n - 1) / 2.0) * 1.8;
      z.snapTo(p.getX() + a, p.getY(), p.getZ() + ahead + Math.abs(a) * .3, 180, 0);
      z.setNoAi(true);
      z.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).setBaseValue(2000);
      z.setHealth(2000);
      p.level().addFreshEntity(z);
    }
  }

  private static Arts.Art art(int pact) {
    for (var a : Arts.ALL) if (a.pact() == pact && a.kind() == Arts.Kind.ATTACK) return a;
    throw new IllegalStateException("no art");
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
    after(10, () -> {
      mc.options.pauseOnLostFocus = false;
      mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
      org.lwjgl.glfw.GLFW.glfwSetWindowSize(mc.getWindow().handle(), 1280, 800);
    });
    server(mc, 5, p -> {
      command(p, "difficulty normal");
      command(p, "gamerule spawn_mobs false");
      command(p, "time set 13000");
    });
    // Crimson Tide: the third quick kill
    server(mc, 10, p -> stage(p, 1, 200.5, "crimson_sovereign"));
    server(mc, 20, p -> foes(p, 5, 5));
    server(mc, 30, p -> {
      var any = p.level().getEntitiesOfClass(net.minecraft.world.entity.monster.zombie.Husk.class, p.getBoundingBox().inflate(20));
      for (int i = 0; i < 3; i++) Verbs.kill(p, any.getFirst());
    });
    shot(mc, 4, "crimson_tide");
    // Storm Howl
    server(mc, 30, p -> stage(p, 2, 300.5, "howl_of_storms"));
    server(mc, 20, p -> foes(p, 6, 3));
    server(mc, 30, p -> Verbs.art(p, art(2)));
    shot(mc, 4, "storm_howl");
    // Trap Field
    server(mc, 30, p -> stage(p, 3, 400.5, "master_of_traps"));
    server(mc, 20, p -> foes(p, 9, 3));
    server(mc, 30, p -> Verbs.art(p, art(3)));
    shot(mc, 8, "trap_field");
    // The three trials
    for (int pact = 1; pact <= 3; pact++) {
      int q = pact;
      server(mc, 30, p -> {
        stage(p, q, 500.5 + q * 100, "none");
        put(p, "blevel", 90);
      });
      server(mc, 30, p -> {
        if (!Capstones.start(p)) System.out.println("NOCTIS TRIAL refused " + q);
        var r = Capstones.run(p.getUUID());
        if (r != null && q == 3) for (int i = 0; i < 2; i++) r.lit[i] = p.level().getGameTime() + 2000;
        if (r != null && q == 1) r.nextAdds = p.level().getGameTime() + 5;
      });
      after(20, () -> mc.gui.getChat().clearMessages(false));
      shot(mc, 75, "trial_" + q);
      server(mc, 5, p -> {
        var r = Capstones.run(p.getUUID());
        if (r != null) Capstones.end(r, false, null);
      });
    }
    // an Ultimate Art: Dawn Judgement
    server(mc, 30, p -> {
      stage(p, 3, 1000.5, "none");
      Progress.seti(p, "ult", 3);
      foes(p, 7, 5);
    });
    server(mc, 30, p -> {
      Ultimate.gain(p, 1000);
      Ultimate.fire(p);
    });
    shot(mc, 6, "dawn_judgement");
    server(mc, 30, p -> {
      stage(p, 1, 1100.5, "none");
      Progress.seti(p, "ult", 1);
      foes(p, 7, 5);
    });
    server(mc, 30, p -> {
      Ultimate.gain(p, 1000);
      Ultimate.fire(p);
    });
    shot(mc, 30, "red_eclipse");
    after(10, () -> {});
  }
}
