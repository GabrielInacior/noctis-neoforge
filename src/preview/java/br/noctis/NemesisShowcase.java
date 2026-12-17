package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisVerbs.Verb;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Mob;
import org.lwjgl.glfw.GLFW;

/**
 * Photographs the Nemesis system in a real client: the Clans screen and its five pages, the three kinds of body with their scars and
 * the strip over them, a written scene, the choice over a beaten Nemesis and its confirmation, in English and in Portuguese at GUI
 * scales 2 to 4. -PnoctisShowcase=nemesis. Every shot is run/screenshots/showcase_nem_*.png.
 */
final class NemesisShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static final Mob[] bodies = new Mob[3];
  private static final Rec[] recs = new Rec[3];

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
      System.out.println("NOCTIS NEMESIS " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName())
          + " gui=" + mc.getWindow().getGuiScaledWidth() + "x" + mc.getWindow().getGuiScaledHeight());
      Showcase.shot(mc, "nem_" + id);
    });
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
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

  private static void clans(Minecraft mc, int wait) {
    after(wait, () -> net.minecraft.client.KeyMapping.click(NemesisClient.CLANS.getKey()));
  }

  private static void tab(Minecraft mc, int wait, int tab, boolean pick) {
    after(wait, () -> {
      if (mc.screen instanceof ClansScreen s) s.show(tab, pick);
      else System.out.println("NOCTIS NEMESIS no Clans screen for tab " + tab);
    });
  }

  private static void close(Minecraft mc, int wait) {
    after(wait, () -> mc.setScreen(null));
  }

  private static void pick(Minecraft mc, int wait, int fromEnd) {
    after(wait, () -> {
      if (mc.screen instanceof DialogueScreen s) {
        int i = s.view.options().size() - fromEnd;
        s.pick(i);
        s.pick(i);
      } else System.out.println("NOCTIS NEMESIS no dialogue to answer");
    });
  }

  /** Gives the first House a history with the player, so that every state of the screen is on one page. */
  private static void history(ServerPlayer p) {
    var s = p.level().getServer();
    var d = Nemesis.data(s);
    d.reset();
    long now = Nemesis.clock(d, p.level().getGameTime());
    for (int f = 0; f < NemesisData.F; f++) Nemesis.ensureSeeded(d, f, now);
    var me = p.getUUID();
    int dim = WorldBrain.get(s).dim(p.level().dimension().identifier());
    var list = new ArrayList<>(d.fac[0]);
    list.sort((a, b) -> b.rank - a.rank);
    int i = 0;
    for (var n : list) {
      int k = switch (n.rank) {
        case 6 -> 1;
        case 5 -> 3;
        case 4 -> 2;
        case 3 -> i % 3 == 0 ? 0 : 2;
        default -> i % 2 == 0 ? 1 : 0;
      };
      if (k > 0) Nemesis.know(n, me, k);
      if (n.rank == 5 && k == 3) {
        n.scars = 2;
        n.kills = 3;
        Nemesis.earn(n, NemesisData.Epithet.SLAYER, p.getPlainTextName());
        Nemesis.remember(n, Mem.KILLED_YOU, me, now, 0);
        Nemesis.remember(n, Mem.YOU_FLED, me, now, 0);
        Nemesis.seen(n, dim, BlockPos.asLong(312, 70, -184), now);
      }
      i++;
    }
    Rec a = null, b = null;
    for (var n : list) if (n.rank == 4) {
      if (a == null) a = n;
      else if (b == null) b = n;
    }
    if (a != null && b != null) {
      a.rival = b.id;
      b.rival = a.id;
    }
    for (var n : list) if (n.rank == 2 && n.knowledge(me) > 0) {
      NemesisVerbs.resolve(d, n, Verb.CAPTURE, me, p.getPlainTextName(), now, 0);
      break;
    }
    for (var n : list) if (n.rank == 3 && n.knowledge(me) >= 2) {
      NemesisVerbs.resolve(d, n, Verb.TURN, me, p.getPlainTextName(), now, 0);
      break;
    }
    Nemesis.data(s).setDirty();
  }

  private static void stand(ServerPlayer p, int slot, int faction, int rank, int scars, double x) {
    var l = p.level();
    var d = Nemesis.data(l.getServer());
    Rec n = null;
    for (var r : d.fac[faction]) if (r.rank == rank && r.state == NemesisData.State.ALIVE && r.turned == null) {
      n = r;
      break;
    }
    if (n == null) n = Nemesis.create(d, faction, rank, 0, new java.util.Random(5 + slot));
    if (n == null) return;
    n.scars = scars;
    var m = NemesisBody.spawn(l, n, BlockPos.containing(x, -60, 4));
    if (m == null) return;
    m.setNoAi(true);
    m.snapTo(x, -60, 4.5, 180, 0);
    m.setYHeadRot(180);
    m.setYBodyRot(180);
    NemesisBody.live(m).parleyed = true;
    bodies[slot] = m;
    recs[slot] = n;
  }

  private static void clear(ServerPlayer p) {
    for (int i = 0; i < 3; i++) {
      if (bodies[i] != null && !bodies[i].isRemoved()) NemesisBody.vanish(p.level(), bodies[i]);
      bodies[i] = null;
    }
  }

  private static void look(Minecraft mc, int wait, float pitch) {
    after(wait, () -> {
      mc.player.getInventory().setSelectedSlot(5);
      mc.player.setYRot(0);
      mc.player.setXRot(pitch);
    });
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      NemesisBody.encounters = false;
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 13000");
      cmd(p, "weather clear");
      cmd(p, "kill @e[type=!player]");
      p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
      put(p, "path", 1);
      put(p, "line", Bloodline.VESPER + 1);
      put(p, "blevel", 40);
      history(p);
    });
    after(20, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN);
      mc.options.hideGui = false;
    });
    scale(mc, 5, 1280, 800, 3);

    // ---- the Clans screen, English, scale 3, opened with its key
    clans(mc, 20);
    shot(mc, 50, "en_order");
    tab(mc, 5, 1, true);
    shot(mc, 30, "en_file");
    tab(mc, 5, 2, false);
    shot(mc, 20, "en_land");
    tab(mc, 5, 3, false);
    shot(mc, 20, "en_feuds");
    tab(mc, 5, 4, false);
    shot(mc, 20, "en_chronicle");
    close(mc, 5);

    // ---- the bodies
    server(mc, 10, p -> {
      stand(p, 0, 0, 5, 3, -1.7);
      stand(p, 1, 1, 4, 2, .5);
      stand(p, 2, 2, 3, 1, 2.7);
    });
    look(mc, 10, 2);
    shot(mc, 70, "en_bodies");
    server(mc, 5, p -> {
      clear(p);
      stand(p, 0, 0, 5, 3, .5);
      if (bodies[0] != null) bodies[0].snapTo(.5, -60, 2.6, 180, 0);
    });
    look(mc, 10, -8);
    shot(mc, 60, "en_scars");

    // ---- a written scene
    server(mc, 5, p -> {
      if (bodies[0] != null) NemesisTalk.meet(p, bodies[0], recs[0]);
    });
    shot(mc, 170, "en_taunt");
    close(mc, 5);
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      if (bodies[0] != null) NemesisVerbs.down(p.level(), bodies[0], recs[0], p);
    });
    shot(mc, 50, "en_downed");
    server(mc, 5, p -> {
      if (bodies[0] != null) NemesisTalk.judge(p, bodies[0], recs[0]);
    });
    shot(mc, 140, "en_judge");
    pick(mc, 5, 1);
    shot(mc, 30, "en_confirm");
    close(mc, 5);
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      clear(p);
    });

    // ---- Portuguese, scale 2
    language(mc, 10, "pt_br");
    scale(mc, 60, 1280, 800, 2);
    server(mc, 10, NemesisShowcase::history);
    clans(mc, 20);
    shot(mc, 50, "pt2_order");
    tab(mc, 5, 1, true);
    shot(mc, 30, "pt2_file");
    tab(mc, 5, 3, false);
    shot(mc, 20, "pt2_feuds");
    close(mc, 5);

    // ---- Portuguese, scale 4: the smallest screen the game allows
    scale(mc, 10, 1280, 960, 4);
    clans(mc, 30);
    shot(mc, 50, "pt4_order");
    tab(mc, 5, 1, true);
    shot(mc, 30, "pt4_file");
    tab(mc, 5, 4, false);
    shot(mc, 20, "pt4_chronicle");
    close(mc, 5);
    server(mc, 10, p -> stand(p, 0, 0, 4, 1, .5));
    server(mc, 20, p -> {
      if (bodies[0] != null) {
        NemesisVerbs.down(p.level(), bodies[0], recs[0], p);
        NemesisTalk.judge(p, bodies[0], recs[0]);
      }
    });
    shot(mc, 160, "pt4_judge");
    close(mc, 5);
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      clear(p);
    });

    language(mc, 10, "en_us");
    after(60, () -> System.out.println("NOCTIS NEMESIS done"));
  }
}
