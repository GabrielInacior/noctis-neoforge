package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerPlayer;
import org.lwjgl.glfw.GLFW;

/**
 * Photographs the living world in a real client: the Clans screen World tab after seventy simulated days (English and Portuguese, at
 * the top and scrolled), a caravan with its guards on the road, a war host before a besieged town and a burning town. The realm is primed with
 * the synthetic world of the simulation, put in the flat world's dimension. -PnoctisShowcase=realm. Every shot is
 * run/showcase_realm_*.png. Never shipped.
 */
final class RealmShowcase {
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
    after(Math.max(1, wait - 4), () -> mc.getToastManager().clear());
    after(4, () -> {
      System.out.println("NOCTIS REALM " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName())
          + " gui=" + mc.getWindow().getGuiScaledWidth() + "x" + mc.getWindow().getGuiScaledHeight());
      Showcase.shot(mc, "realm_" + id);
    });
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static void language(Minecraft mc, int wait, String code) {
    after(wait, () -> {
      mc.getLanguageManager().setSelected(code);
      mc.options.languageCode = code;
      mc.reloadResourcePacks();
    });
  }

  private static void look(Minecraft mc, int wait, float yaw, float pitch) {
    after(wait, () -> {
      mc.player.setYRot(yaw);
      mc.player.setXRot(pitch);
    });
  }

  /** A settlement of faction {@code f} at an offset from the player, for the scenes that need a road or a town in front of the camera. */
  private static WorldBrain.Settlement town(ServerPlayer p, WorldBrain b, int f, String site, int dx, int dz, int tier) {
    return b.settle(f, p.level().dimension().identifier(), site, p.getBlockX() + dx, 64, p.getBlockZ() + dz, 30, tier, 0);
  }

  /** Puts the player {@code back} blocks away from the first party in sight, {@code side} to one side, looking at it; kind 1 frames the party at the middle of its bodies. */
  private static void frame(ServerPlayer p, int back, int side, int kind) {
    var l = p.level();
    cmd(p, "kill @e[type=minecraft:slime]");
    var r = Realm.book(l.getServer());
    double x = 0, z = 0;
    int n = 0;
    for (var party : r.parties) {
      for (var id : party.bodies) {
        var e = l.getEntity(id);
        if (e != null) {
          x += e.getX();
          z += e.getZ();
          n++;
        }
      }
      if (n > 0) break;
    }
    if (n == 0) {
      System.out.println("NOCTIS REALM frame: no bodies");
      return;
    }
    x /= n;
    z /= n;
    double px = x - side, pz = z - back;
    float yaw = (float) (Math.toDegrees(Math.atan2(-(x - px), z - pz)));
    p.teleportTo(l, px, -60, pz, java.util.Set.of(), yaw, 8, true);
    System.out.println("NOCTIS REALM frame " + n + " bodies at " + (int) x + "," + (int) z + " from " + (int) px + "," + (int) pz + " yaw " + (int) yaw);
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 6000");
      cmd(p, "weather clear");
      cmd(p, "kill @e[type=!player]");
      p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      var s = p.level().getServer();
      var b = WorldBrain.get(s);
      var r = Realm.book(s);
      b.reset();
      r.reset();
      r.seeded = true;
      r.seed = 7;
      r.rs = 7 ^ 0x5DEECE66DL;
      r.clock = p.level().getGameTime() / Realm.DAY * Realm.DAY;
      Sim.populate(b, 7, p.level().dimension().identifier());
      var rep = Sim.run(b, r, 70, 7, false);
      for (var line : rep.lines) System.out.println("NOCTIS REALM sim " + line);
      System.out.println("NOCTIS REALM primed: " + b.settlements.size() + " settlements, " + r.wars.size() + " wars, " + r.sieges.size() + " sieges, "
          + r.treaties.size() + " treaties, " + r.parties.size() + " parties");
    });
    after(20, () -> mc.options.hideGui = true);
    // the Clans screen, World tab
    after(20, () -> net.minecraft.client.KeyMapping.click(NemesisClient.CLANS.getKey()));
    after(20, () -> {
      if (mc.screen instanceof ClansScreen s) s.show(ClansScreen.WORLD, false);
      else System.out.println("NOCTIS REALM no Clans screen");
    });
    shot(mc, 90, "world_en");
    after(10, () -> {
      if (mc.screen instanceof ClansScreen s) s.scroll = 400;
    });
    shot(mc, 12, "world_en_scrolled");
    language(mc, 5, "pt_br");
    after(80, () -> {
      if (mc.screen instanceof ClansScreen s) s.show(ClansScreen.WORLD, false);
      else if (mc.screen == null) {
        net.minecraft.client.KeyMapping.click(NemesisClient.CLANS.getKey());
      }
    });
    after(30, () -> {
      if (mc.screen instanceof ClansScreen s) s.show(ClansScreen.WORLD, false);
    });
    shot(mc, 60, "world_pt");
    language(mc, 5, "en_us");
    after(80, () -> mc.setScreen(null));
    // a caravan on the road, with its guards
    server(mc, 20, p -> {
      var s = p.level().getServer();
      var b = WorldBrain.get(s);
      var r = Realm.book(s);
      cmd(p, "kill @e[type=!player]");
      r.parties.clear();
      var from = town(p, b, 0, "vesper_city", -70, 36, 4);
      var to = town(p, b, 0, "vesper_manor", 70, 36, 2);
      float[] cargo = new float[Realm.G];
      cargo[Realm.FOOD] = 60;
      cargo[Realm.BLOOD] = 40;
      var party = Parties.caravan(r, b, 0, from, to, cargo, 0, r.clock);
      if (party == null) {
        System.out.println("NOCTIS REALM no caravan");
        return;
      }
      party.at = 0.5;
      Parties.step(s, r, b, r.clock);
      System.out.println("NOCTIS REALM caravan bodies " + party.bodies.size());
    });
    server(mc, 10, p -> frame(p, 7, 5, 0));
    shot(mc, 40, "caravan");
    // a war host before a besieged town
    server(mc, 10, p -> {
      var s = p.level().getServer();
      var b = WorldBrain.get(s);
      var r = Realm.book(s);
      cmd(p, "kill @e[type=!player]");
      r.parties.clear();
      var home = town(p, b, 5, "cinder_palace", 45, 50, 3);
      var target = town(p, b, 2, "dawn_chapel", 0, 95, 2);
      target.state = WorldBrain.SState.BESIEGED.ordinal();
      var host = Parties.warband(r, b, 5, home, target, 9, null, r.clock);
      if (host != null) {
        host.at = 0.5;
        Parties.step(s, r, b, r.clock);
        System.out.println("NOCTIS REALM war host bodies " + host.bodies.size());
      }
    });
    server(mc, 30, p -> {
      var r = Realm.book(p.level().getServer());
      System.out.println("NOCTIS REALM war host bodies later " + (r.parties.isEmpty() ? -1 : r.parties.get(0).bodies.size()));
      frame(p, 12, 6, 1);
    });
    shot(mc, 40, "war_host");
    // a burning town: a few walls and the smoke column over them
    server(mc, 5, p -> {
      var s = p.level().getServer();
      var b = WorldBrain.get(s);
      var r = Realm.book(s);
      cmd(p, "kill @e[type=!player]");
      r.parties.clear();
      for (var st : b.settlements.values()) if (st.state == WorldBrain.SState.BESIEGED.ordinal()) st.state = WorldBrain.SState.THRIVING.ordinal();
      int px = p.getBlockX(), pz = p.getBlockZ();
      var burn = town(p, b, 6, "ashen_warren", 0, 0, 2);
      p.teleportTo(p.level(), px + .5, -60, pz - 26 + .5, java.util.Set.of(), 0, 4, true);
      var l = p.level();
      for (int[] h : new int[][] {{-8, 8}, {5, 12}, {-2, 20}, {9, 3}}) {
        cmd(p, "fill " + (px + h[0]) + " -60 " + (pz + h[1]) + " " + (px + h[0] + 5) + " -57 " + (pz + h[1] + 4) + " minecraft:spruce_planks hollow");
        cmd(p, "setblock " + (px + h[0] + 2) + " -56 " + (pz + h[1] + 2) + " minecraft:campfire");
      }
      cmd(p, "fill " + (px - 12) + " -60 " + (pz + 26) + " " + (px + 14) + " -58 " + (pz + 26) + " minecraft:cobblestone");
      burn.state = WorldBrain.SState.BURNING.ordinal();
      System.out.println("NOCTIS REALM burning " + burn.site + " at " + burn.x + "," + burn.z + " state " + burn.state + " level " + l.dimension());
    });
    look(mc, 5, 0, -4);
    for (int i = 0; i < 6; i++) server(mc, 6, p -> Territory.smoke(p.level(), WorldBrain.get(p.level().getServer()), p));
    shot(mc, 12, "burning");
    after(5, () -> mc.stop());
  }
}
