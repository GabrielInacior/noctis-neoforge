package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.AABB;
import org.lwjgl.glfw.GLFW;

/**
 * The lodge Elders in the real client, on a flat world (no structure, no Limiar): each one is summoned the way the operator command does,
 * stands waiting (rig, bar hidden), the siege begins (Court raised, bar up), the ward is tested with blows from the places that matter to
 * it (the overlay and particles are what the player sees), and the kit is then watched for a few seconds of a real fight against an
 * invulnerable player. -PnoctisShowcase=lodges, NOCTIS_SEATS=hrodulf,oona,... picks the Elders (default the five wolves; aldric,dorcas,quell,lamb are the hunters). Every shot is
 * run/screenshots/showcase_lodge_*.png.
 */
final class LodgeShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static ServerLevel level;
  private static final double X = 0.5, Z = 0.5;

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

  /** The toasts, the chat and the title card are cleared two ticks before the frame so that they do not cover the scene (the overlay line stays). */
  private static void shot(Minecraft mc, int wait, String id) {
    after(Math.max(1, wait - 2), () -> {
      mc.getToastManager().clear();
      mc.gui.getChat().clearMessages(false);
    });
    after(2, () -> {
      System.out.println("NOCTIS LODGE " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()));
      Showcase.shot(mc, "lodge_" + id);
    });
  }

  private static void log(String s) {
    System.out.println("NOCTIS LODGE " + s);
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static Dread.Boss boss(Seat.Spec s) {
    var all = level.getEntitiesOfClass(Dread.Boss.class, new AABB(X - 60, -80, Z - 60, X + 60, 60, Z + 60), b -> b.kind() == s.kind());
    return all.isEmpty() ? null : all.getFirst();
  }

  private static void look(ServerPlayer p, double x, double y, double z, double tx, double ty, double tz) {
    double dx = tx - x, dz = tz - z, dy = ty - (y + 1.62);
    float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)), pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
    p.teleportTo(level, x, y, z, Set.of(), yaw, pitch, true);
  }

  /** The player stands {@code dist} blocks from the Elder, at angle {@code deg} from the way the Elder faces (0 = in front, 180 = behind). */
  private static void stand(ServerPlayer p, Seat.Spec s, double dist, double deg) {
    var b = boss(s);
    if (b == null) {
      log("no boss for " + s.slug());
      return;
    }
    double yaw = Math.toRadians(b.yBodyRot + deg);
    double x = b.getX() - Math.sin(yaw) * dist, z = b.getZ() + Math.cos(yaw) * dist;
    look(p, x, b.getY(), z, b.getX(), b.getY() + 1.4 + Dread.KINDS[s.kind()].scale() * .4, b.getZ());
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 13000");
      cmd(p, "difficulty normal");
      p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
      p.setInvulnerable(true);
      level = (ServerLevel) p.level();
      Nemesis.data(p.level().getServer()).reset();
    });
    after(60, () -> {
      mc.options.pauseOnLostFocus = false;
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.hideGui = false;
      GLFW.glfwSetWindowSize(mc.getWindow().handle(), 1280, 800);
    });
    after(15, () -> {
      mc.options.guiScale().set(3);
      mc.resizeGui();
    });
    String env = System.getenv().getOrDefault("NOCTIS_SEATS", "hrodulf,oona,dagan,hesper,bjarnulf");
    for (var slug : env.split(",")) {
      Seat.Spec spec = null;
      for (var s : Seat.ALL) if (s.slug().equals(slug.trim())) spec = s;
      if (spec == null) {
        log("unknown seat " + slug);
        continue;
      }
      elder(mc, spec);
    }
    after(30, () -> log("done"));
  }

  /** The two blows of the ward test, each with what the Elder must be put into first, and the damage source. */
  private static void rig(Dread.Boss b, Seat.Spec s, boolean first) {
    var tag = b.getPersistentData();
    switch (s.slug()) {
      case "oona" -> tag.putInt(WolfKit.VEIL_AT, first ? b.tickCount - WolfKit.FULL - 10 : b.tickCount);
      case "dagan" -> tag.putInt(WolfKit.FED, first ? b.tickCount - 400 : b.tickCount);
      default -> {}
    }
  }

  private static void blow(ServerPlayer p, Seat.Spec s, boolean first, String what) {
    var b = boss(s);
    if (b == null) return;
    rig(b, s, first);
    var src = s == Seat.HESPER && first ? level.damageSources().inFire() : s == Seat.DORCAS && !first ? level.damageSources().thrown(p, p) : level.damageSources().playerAttack(p);
    if (s == Seat.LAMB) {
      p.setOnGround(true);
      p.setSprinting(first); // a runner is heard, a walker is not
    }
    float before = b.getHealth();
    b.hurtServer(level, src, 6);
    log(s.slug() + " " + what + ": struck for 6, took " + (before - b.getHealth()));
  }

  private static void elder(Minecraft mc, Seat.Spec s) {
    String id = s.slug();
    after(5, () -> mc.setScreen(null));
    server(mc, 20, p -> {
      put(p, "path", s.pact());
      put(p, "line", s.line());
      put(p, "blevel", 80);
      data(p).remove("tess");
      SceneTalk.close(p);
      p.teleportTo(level, X, -60, Z + 12, Set.of(), 180, 0, true);
    });
    server(mc, 10, p -> {
      p.teleportTo(level, X, -60, Z + 12, Set.of(), 0, 0, true);
      var b = Dread.spawn(level, new net.minecraft.core.BlockPos(0, -60, 0), s.kind(), null);
      if (b == null) {
        log(id + " not spawned");
        return;
      }
      Seat.arrive(level, b, p, false);
      b.yBodyRot = 0;
      b.yHeadRot = 0;
      b.setYRot(0);
      log(id + " spawned " + b.getHealth() + "/" + b.getMaxHealth() + " waiting=" + Seat.waiting(b));
      stand(p, s, 9, 0);
    });
    shot(mc, 30, id + "_wait");
    after(5, () -> mc.setScreen(null));
    server(mc, 5, p -> {
      var b = boss(s);
      if (b != null) Seat.begin(b);
      if (b != null) log(id + " began, court " + Seat.courtLeft(b) + ", warded " + Seat.warded(b));
      stand(p, s, 11, 25);
    });
    shot(mc, 50, id + "_siege");
    // the ward, struck from the wrong place and from the right one; the player steps back for the frame
    server(mc, 5, p -> {
      var b = boss(s);
      if (b == null) return;
      b.setNoAi(true);
      b.getNavigation().stop();
      stand(p, s, s == Seat.BJARNULF ? 8 : 2.5, s == Seat.HRODULF ? 180 : 0);
      blow(p, s, true, "ward A");
      stand(p, s, 7, s == Seat.HRODULF ? 180 : 0);
    });
    shot(mc, 6, id + "_ward_a");
    server(mc, 12, p -> {
      var b = boss(s);
      if (b == null) return;
      stand(p, s, 2.5, 0);
      blow(p, s, false, "ward B");
      stand(p, s, 7, 0);
      b.setNoAi(false);
    });
    shot(mc, 6, id + "_ward_b");
    // a few seconds of the fight itself
    for (char c : new char[] {'a', 'b', 'c'}) {
      server(mc, 90, p -> stand(p, s, 10, 20));
      shot(mc, 10, id + "_fight_" + c);
    }
    // the Elder falls at her own Seat: the Tessera is the player's, and the scene that follows is spoken
    server(mc, 20, p -> {
      var b = boss(s);
      log(id + " end: " + (b == null ? "none" : b.getHealth() + "/" + b.getMaxHealth() + " court " + Seat.courtLeft(b)));
      if (b != null) b.hurtServer(level, level.damageSources().genericKill(), 1e6f);
      log(id + " tessera " + Compact.how(p, s.line()));
    });
    shot(mc, 140, id + "_after");
    after(10, () -> mc.setScreen(null));
    server(mc, 5, p -> {
      SceneTalk.close(p);
      for (var e : level.getEntitiesOfClass(net.minecraft.world.entity.Entity.class, new AABB(X - 80, -80, Z - 80, X + 80, 80, Z + 80), e -> !(e instanceof ServerPlayer))) e.discard();
    });
  }
}
