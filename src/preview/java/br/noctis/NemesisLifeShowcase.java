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
 * Photographs the Nemesis persons of 20/12/2026: the dossier in the Clans screen (persona, history, ties, wanted bar, chronicle), a
 * recruit with its post, the duel challenge, a parley that answers from memory, the execution and the ambush, in English and in
 * Portuguese. -PnoctisShowcase=nemlife. Every shot is run/screenshots/showcase_nlife_*.png.
 */
final class NemesisLifeShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static final Mob[] bodies = new Mob[3];
  private static final Rec[] recs = new Rec[3];
  private static String capId = "", recruitId = "";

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
      System.out.println("NOCTIS NLIFE " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName())
          + " gui=" + mc.getWindow().getGuiScaledWidth() + "x" + mc.getWindow().getGuiScaledHeight());
      Showcase.shot(mc, "nlife_" + id);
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
      else System.out.println("NOCTIS NLIFE no Clans screen for tab " + tab);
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
      } else System.out.println("NOCTIS NLIFE no dialogue to answer");
    });
  }

  private static void select(Minecraft mc, int wait, java.util.function.Supplier<String> id, int tab) {
    after(wait, () -> {
      if (mc.screen instanceof ClansScreen s) s.select(id.get(), tab);
      else System.out.println("NOCTIS NLIFE no Clans screen to select on");
    });
  }

  private static void scroll(Minecraft mc, int wait, int amount) {
    after(wait, () -> {
      if (mc.screen instanceof ClansScreen s) s.scrollBy(amount);
    });
  }

  /** A captain with a past, a lieutenant it trained, a rival, a recruit of the player's, and a chronicle to tell. */
  private static void history(ServerPlayer p) {
    var s = p.level().getServer();
    var d = Nemesis.data(s);
    d.reset();
    NemesisLife.enabled = false;
    long now = Nemesis.clock(d, p.level().getGameTime());
    for (int f = 0; f < NemesisData.F; f++) Nemesis.ensureSeeded(d, f, now);
    var me = p.getUUID();
    int dim = WorldBrain.get(s).dim(p.level().dimension().identifier());
    var list = new ArrayList<>(d.fac[0]);
    list.sort((a, b) -> b.rank - a.rank);
    Rec cap = null, mate = null, pupil = null, rival = null, mine = null;
    for (var n : list) {
      if (n.rank == 5 && cap == null) cap = n;
      else if (n.rank == 5 && rival == null) rival = n;
      else if (n.rank == 4 && mate == null) mate = n;
      else if (n.rank == 3 && pupil == null) pupil = n;
      else if (n.rank == 3 && mine == null) mine = n;
    }
    if (cap == null || mate == null || pupil == null || mine == null || rival == null) return;
    capId = cap.id.toString();
    recruitId = mine.id.toString();
    cap.scars = 3;
    cap.kills = 4;
    cap.scarMask = 0b00100101;
    cap.trophies.add("Brindle");
    cap.heirloom = "";
    cap.bounty = 60;
    cap.mentor = null;
    cap.rival = rival.id;
    rival.rival = cap.id;
    cap.feud = rival.feud = true;
    cap.vow = mate.id;
    pupil.mentor = cap.id;
    cap.kin = mate.id;
    mate.kin = cap.id;
    Nemesis.earn(cap, NemesisData.Epithet.SLAYER, p.getPlainTextName());
    Nemesis.know(cap, me, 3);
    Nemesis.know(mate, me, 2);
    Nemesis.know(rival, me, 1);
    Nemesis.know(pupil, me, 1);
    Nemesis.remember(cap, Mem.KILLED_YOU, me, now, 0);
    cap.memory.peekLast().note = "Silver Spear";
    Nemesis.remember(cap, Mem.KILLED_FRIEND, me, now, 0);
    Nemesis.remember(cap, Mem.YOU_FLED, me, now, 0);
    Nemesis.remember(cap, Mem.DECLINED, me, now, 0);
    Nemesis.seen(cap, dim, BlockPos.asLong(312, 70, -184), now);
    d.log(now - 9 * Nemesis.DAY, NemesisData.Chron.MENTORED, 0, cap.name, pupil.name, cap.rank);
    d.log(now - 5 * Nemesis.DAY, NemesisData.Chron.FEUD_SWORN, 0, rival.name, cap.name, cap.rank);
    d.log(now - 2 * Nemesis.DAY, NemesisData.Chron.KILLED_PLAYER, 0, cap.name, p.getPlainTextName(), cap.rank);
    Nemesis.know(mine, me, 3);
    NemesisVerbs.resolve(d, mine, Verb.TURN, me, p.getPlainTextName(), now, 0);
    NemesisLife.post(mine, NemesisLife.Post.HUNT);
    mine.vow = rival.id;
    mine.loyalty = 72;
    NemesisLife.enabled = true;
    d.setDirty();
  }

  private static void stand(ServerPlayer p, int slot, Rec n, int scars, double x, double z) {
    var l = p.level();
    var m = NemesisBody.spawn(l, n, BlockPos.containing(x, -60, z));
    if (m == null) return;
    m.setNoAi(true);
    m.snapTo(x, -60, z, 180, 0);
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
    look(mc, wait, pitch, 0);
  }

  private static void look(Minecraft mc, int wait, float pitch, float yaw) {
    after(wait, () -> {
      mc.player.getInventory().setSelectedSlot(5);
      mc.player.setYRot(yaw);
      mc.player.setXRot(pitch);
    });
  }

  private static Rec cap(ServerPlayer p) {
    return Nemesis.data(p.level().getServer()).get(NemesisData.uuid(capId));
  }

  private static void scene(ServerPlayer p, NemesisEncounters.Kind kind) {
    var n = cap(p);
    if (n == null) return;
    NemesisTalk.testing = false;
    stand(p, 0, n, n.scars, .5, 3);
    if (bodies[0] == null) return;
    var lv = NemesisBody.live(bodies[0]);
    lv.kind = kind;
    lv.parleyed = false;
    if (kind == NemesisEncounters.Kind.PARLEY) NemesisTalk.meet(p, bodies[0], n);
    else if (!NemesisScenes.meet(p, bodies[0], n, lv)) System.out.println("NOCTIS NLIFE scene " + kind + " did not open");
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

    // ---- the dossier of a captain the player knows well, English
    clans(mc, 20);
    select(mc, 20, () -> capId, 1);
    shot(mc, 40, "en_dossier1");
    scroll(mc, 5, 150);
    shot(mc, 20, "en_dossier2");
    scroll(mc, 5, 150);
    shot(mc, 20, "en_dossier3");
    select(mc, 5, () -> recruitId, 1);
    shot(mc, 25, "en_recruit");
    tab(mc, 5, 0, false);
    shot(mc, 20, "en_order");
    close(mc, 5);

    // ---- the scenes
    server(mc, 10, p -> scene(p, NemesisEncounters.Kind.PARLEY));
    shot(mc, 170, "en_memory");
    close(mc, 5);
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      clear(p);
      scene(p, NemesisEncounters.Kind.DUEL);
    });
    shot(mc, 170, "en_duel");
    close(mc, 5);
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      clear(p);
      scene(p, NemesisEncounters.Kind.EXECUTION);
    });
    shot(mc, 170, "en_execution");
    close(mc, 5);
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      clear(p);
      scene(p, NemesisEncounters.Kind.BLACKMAIL);
    });
    shot(mc, 170, "en_blackmail");
    close(mc, 5);
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      clear(p);
      var n = cap(p);
      if (n != null) {
        NemesisBody.encounters = true;
        var m = NemesisBody.encounter(p, (net.minecraft.server.level.ServerLevel) p.level(), n, p.level().getGameTime(), NemesisEncounters.Kind.AMBUSH);
        NemesisBody.encounters = false;
        System.out.println("NOCTIS NLIFE ambush body " + (m != null));
      }
    });
    look(mc, 12, 4, 180);
    shot(mc, 60, "en_ambush");
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      p.level().getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(40)).forEach(m -> {
        if (NemesisBody.LIVE.containsKey(m.getUUID())) NemesisBody.vanish(p.level(), m);
        else m.discard();
      });
      clear(p);
    });

    // ---- Portuguese
    language(mc, 10, "pt_br");
    scale(mc, 60, 1280, 800, 3);
    server(mc, 10, NemesisLifeShowcase::history);
    clans(mc, 20);
    select(mc, 20, () -> capId, 1);
    shot(mc, 40, "pt_dossier1");
    scroll(mc, 5, 150);
    shot(mc, 20, "pt_dossier2");
    select(mc, 5, () -> recruitId, 1);
    shot(mc, 25, "pt_recruit");
    close(mc, 5);
    server(mc, 10, p -> scene(p, NemesisEncounters.Kind.PARLEY));
    shot(mc, 170, "pt_memory");
    close(mc, 5);
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      clear(p);
      scene(p, NemesisEncounters.Kind.DUEL);
    });
    shot(mc, 170, "pt_duel");
    close(mc, 5);
    server(mc, 10, p -> {
      NemesisTalk.SESSIONS.clear();
      clear(p);
    });
    language(mc, 10, "en_us");
    after(60, () -> System.out.println("NOCTIS NLIFE done"));
  }
}
