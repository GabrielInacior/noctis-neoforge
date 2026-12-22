package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import org.lwjgl.glfw.GLFW;

/**
 * Photographs the Nemesis depth round of 22/12/2026: the Bonds tab of the Clans screen (graph, filters, edge list), the file of a Nemesis
 * that holds a temper, a counter it learned, its ties, what it told the player and the timeline of its life, in English and in Portuguese,
 * at GUI scales 1 to 3. -PnoctisShowcase=nemesis2. Every shot is run/screenshots/showcase_n2_*.png.
 */
final class Nemesis2Showcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static String focusId = "", fileId = "";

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
      System.out.println("NOCTIS N2 " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName())
          + " gui=" + mc.getWindow().getGuiScaledWidth() + "x" + mc.getWindow().getGuiScaledHeight());
      Showcase.shot(mc, "n2_" + id);
    });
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

  private static void open(Minecraft mc, int wait) {
    after(wait, () -> net.minecraft.client.KeyMapping.click(NemesisClient.CLANS.getKey()));
  }

  private static void tab(Minecraft mc, int wait, int tab) {
    after(wait, () -> {
      if (mc.screen instanceof ClansScreen s) s.show(tab, false);
      else System.out.println("NOCTIS N2 no Clans screen for tab " + tab);
    });
  }

  private static void focus(Minecraft mc, int wait, java.util.function.Supplier<String> id, int off) {
    after(wait, () -> {
      if (mc.screen instanceof ClansScreen s) s.focus(id.get().isEmpty() ? "" : s.busiest(), off);
    });
  }

  private static void select(Minecraft mc, int wait, java.util.function.Supplier<String> id, int tab) {
    after(wait, () -> {
      if (mc.screen instanceof ClansScreen s) s.select(s.busiest(), tab);
    });
  }

  private static void scroll(Minecraft mc, int wait, int amount) {
    after(wait, () -> {
      if (mc.screen instanceof ClansScreen s) s.scrollBy(amount);
    });
  }

  private static void close(Minecraft mc, int wait) {
    after(wait, () -> mc.setScreen(null));
  }

  /** A world with sixty days of life in it, the player has met many of its people, and one of them has a temper, a grudge and a past. */
  private static void world(ServerPlayer p) {
    var s = p.level().getServer();
    var d = Nemesis.data(s);
    d.reset();
    NemesisLife.enabled = false;
    var rng = new Random(2212);
    for (int f = 0; f < NemesisData.F; f++) Nemesis.ensureSeeded(d, f, 0);
    for (int day = 1; day <= 70; day++) {
      for (int f = 0; f < NemesisData.F; f++) Nemesis.dailyTick(d, f, day, day * Nemesis.DAY);
      if (day % 3 == 0) {
        var live = new ArrayList<Rec>();
        for (var r : d.fac[rng.nextInt(NemesisData.F)]) if (r.state == NemesisData.State.ALIVE && r.rank >= 2) live.add(r);
        if (!live.isEmpty()) {
          var v = live.get(rng.nextInt(live.size()));
          if (day % 2 == 0) Nemesis.playerKilled(d, v, v.faction, p.getUUID(), p.getPlainTextName(), day * Nemesis.DAY, 1, 0);
          else Nemesis.kill(d, v, day * Nemesis.DAY, 3, live.get(rng.nextInt(live.size())).name);
        }
      }
    }
    d.skew = 71L * Nemesis.DAY - p.level().getGameTime();
    long now = Nemesis.clock(d, p.level().getGameTime());
    var me = p.getUUID();
    Rec best = null;
    int bestDegree = -1;
    for (var l : d.fac) for (var r : l) {
      if (r.state != NemesisData.State.ALIVE) continue;
      Nemesis.know(r, me, 2 + (r.id.hashCode() & 1));
      int deg = NemesisBonds.degree(d, r);
      if (r.rank >= 3) {
        // the people the player has fought: a few memories each, so a file has quotes and a timeline to show
        Nemesis.know(r, me, 3);
        // plates of two counters, a brand and a cloak: what the portrait and the body show
        r.counters = 2 | 3 << 2;
        r.marks = NemesisArc.BRAND | NemesisArc.CLOAK;
        r.lootName = "Brindle";
        Nemesis.remember(r, Mem.KILLED_YOU, me, now - 3 * Nemesis.DAY, 0);
        r.memory.peekLast().note = "Silver Spear";
        Nemesis.remember(r, Mem.USED_SILVER, me, now - 2 * Nemesis.DAY, 0);
        Nemesis.remember(r, Mem.TOOK_FROM_YOU, me, now - Nemesis.DAY, 0);
        r.memory.peekLast().note = "Golden Apple";
        for (int k = 0; k < 8 && r.quotes.size() < 2; k++) NemesisLines.greeting(d, r, me, p.getPlainTextName(), now, new Random(k * 7L + r.id.hashCode()));
      }
      if (deg > bestDegree) {
        bestDegree = deg;
        best = r;
      }
    }
    if (best != null) {
      focusId = best.id.toString();
      fileId = focusId;
      Nemesis.know(best, me, 3);
      Nemesis.remember(best, Mem.KILLED_YOU, me, now - 3 * Nemesis.DAY, 0);
      best.memory.peekLast().note = "Silver Spear";
      Nemesis.remember(best, Mem.USED_SILVER, me, now - 2 * Nemesis.DAY, 0);
      Nemesis.remember(best, Mem.TOOK_FROM_YOU, me, now - Nemesis.DAY, 0);
      best.memory.peekLast().note = "Golden Apple";
    }
    System.out.println("NOCTIS N2 graph: " + d.bonds.size() + " stored bonds, focus degree " + bestDegree + " " + (best == null ? "?" : best.name));
    NemesisLife.enabled = true;
    d.setDirty();
  }

  private static final net.minecraft.world.entity.Mob[] bodies = new net.minecraft.world.entity.Mob[2];

  /** Two marked bodies a few blocks in front of the player, one seen from the front and one from behind. */
  private static void stand(ServerPlayer p) {
    var d = Nemesis.data(p.level().getServer());
    var pick = new ArrayList<Rec>();
    for (var l : d.fac) for (var r : l) if (r.state == NemesisData.State.ALIVE && r.rank >= 3 && r.rank <= 4 && r.counters != 0 && r.faction == 2) pick.add(r);
    for (int i = 0; i < 2 && i < pick.size(); i++) {
      var m = NemesisBody.spawn((net.minecraft.server.level.ServerLevel) p.level(), pick.get(i * 7 % pick.size()), net.minecraft.core.BlockPos.containing(-1.2 + i * 2.4, -60, 4));
      if (m == null) continue;
      m.setNoAi(true);
      m.snapTo(-1.2 + i * 2.4, -60, 4, i == 0 ? 0 : 180, 0);
      m.setYHeadRot(i == 0 ? 0 : 180);
      m.setYBodyRot(i == 0 ? 0 : 180);
      NemesisBody.live(m).parleyed = true;
      bodies[i] = m;
    }
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      NemesisBody.encounters = false;
      p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
      put(p, "path", 1);
      put(p, "line", Bloodline.VESPER + 1);
      put(p, "blevel", 40);
      world(p);
    });
    after(20, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN);
    });
    for (int sc = 3; sc >= 1; sc--) {
      int w = sc == 3 ? 1280 : sc == 2 ? 1280 : 1280;
      int h = 800;
      scale(mc, 5, w, h, sc);
      open(mc, 20);
      tab(mc, 8, ClansScreen.BONDS);
      shot(mc, 30, "en_bonds_s" + sc);
      focus(mc, 5, () -> focusId, 0);
      shot(mc, 20, "en_bonds_focus_s" + sc);
      if (sc == 3) {
        focus(mc, 5, () -> "", 0b1111111110);
        shot(mc, 20, "en_bonds_filtered_s" + sc);
        focus(mc, 5, () -> "", 0);
        select(mc, 5, () -> fileId, 1);
        shot(mc, 25, "en_file1");
        scroll(mc, 5, 160);
        shot(mc, 20, "en_file2");
        scroll(mc, 5, 160);
        shot(mc, 20, "en_file3");
        scroll(mc, 5, 160);
        shot(mc, 20, "en_file4");
      }
      close(mc, 5);
    }
    // the bodies in the world: the left one has its back to the player (the cloak), the right one faces it (plates, brand)
    server(mc, 10, Nemesis2Showcase::stand);
    after(20, () -> {
      mc.options.hideGui = true;
      mc.player.setYRot(0);
      mc.player.setXRot(6);
    });
    shot(mc, 40, "bodies");
    after(5, () -> mc.options.hideGui = false);
    server(mc, 10, p -> {
      for (int i = 0; i < 2; i++) if (bodies[i] != null && !bodies[i].isRemoved()) NemesisBody.vanish(p.level(), bodies[i]);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
    });
    language(mc, 10, "pt_br");
    for (int sc = 3; sc >= 1; sc--) {
      scale(mc, 40, 1280, 800, sc);
      open(mc, 20);
      tab(mc, 8, ClansScreen.BONDS);
      focus(mc, 5, () -> focusId, 0);
      shot(mc, 30, "pt_bonds_s" + sc);
      if (sc == 3) {
        select(mc, 5, () -> fileId, 1);
        shot(mc, 25, "pt_file1");
        scroll(mc, 5, 160);
        shot(mc, 20, "pt_file2");
        scroll(mc, 5, 160);
        shot(mc, 20, "pt_file3");
        scroll(mc, 5, 160);
        shot(mc, 20, "pt_file4");
      }
      close(mc, 5);
    }
    language(mc, 10, "en_us");
    after(60, () -> System.out.println("NOCTIS N2 done"));
  }
}
