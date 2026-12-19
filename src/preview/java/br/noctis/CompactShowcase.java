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
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.lwjgl.glfw.GLFW;

/**
 * Plays the first Tessera (Vesper) end to end in the real client, through the real payloads: the manor wakes by itself for a vampire of
 * Blood Level 25, Maren receives, the player befriends her in three bonds and is given the Tessera, sees it in the Hall in all four
 * states, then comes back as an enemy, meets the siege with a Court out of the chart and the ward, and breaks her.
 * -PnoctisShowcase=compact. Every shot is run/screenshots/showcase_compact_*.png.
 */
final class CompactShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static BlockPos marker = BlockPos.ZERO;
  private static ServerLevel level;
  private static Dread.Boss maren;
  /** -PnoctisShowcase=mole: the same manor, the second path (the Mole) instead of the first and the third. */
  private static boolean mole;
  private static String moleId = "";

  /** -PnoctisShowcase=succession: the gift, the seventh day, the abdication and the heir. */
  private static boolean succession;

  static void succession(Minecraft mc, int time) {
    succession = true;
    tick(mc, time);
  }

  static void mole(Minecraft mc, int time) {
    mole = true;
    tick(mc, time);
  }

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
      System.out.println("NOCTIS COMPACT " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()));
      Showcase.shot(mc, "compact_" + id);
    });
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static void log(String s) {
    System.out.println("NOCTIS COMPACT " + s);
  }

  /** Looks from a spot at a point, from the server side, so that the next client frame shows it. */
  private static void look(ServerPlayer p, ServerLevel l, double x, double y, double z, double tx, double ty, double tz) {
    double dx = tx - x, dz = tz - z, dy = ty - y;
    float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)), pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
    p.teleportTo(l, x, y, z, Set.of(), yaw, pitch, true);
  }

  private static Dread.Boss boss(ServerLevel l) {
    var all = l.getEntitiesOfClass(Dread.Boss.class, new AABB(marker).inflate(80));
    return all.isEmpty() ? null : all.getFirst();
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

  private static void leave(Minecraft mc, int wait) {
    after(wait, () -> mc.setScreen(null));
  }

  /** A real right click at the Countess. */
  private static void use(Minecraft mc, int wait) {
    server(mc, wait, p -> {
      var b = boss((ServerLevel) p.level());
      if (b == null) {
        log("no boss to use");
        return;
      }
      look(p, (ServerLevel) p.level(), b.getX(), b.getY(), b.getZ() + 3.2, b.getX(), b.getY() + 1.6, b.getZ());
    });
    after(15, () -> {
      mc.player.getInventory().setSelectedSlot(8);
      String hit = String.valueOf(mc.hitResult);
      log("right click on " + (hit.length() > 80 ? hit.substring(0, 80) : hit));
      net.minecraft.client.KeyMapping.click(mc.options.keyUse.getKey());
    });
  }

  private static void hall(Minecraft mc, int wait, String id, int how) {
    server(mc, wait, p -> {
      data(p).remove("tess");
      if (how > 0) Compact.set(p, 0, how);
      if (!Hall.inHall(p)) Hall.enter(p);
      var hall = p.level().getServer().getLevel(Hall.KEY);
      double ox = Hall.originX(1) + .5;
      // the crossing, looking up the Vesper nave at its socket under the lantern
      cmd(p, "title @s clear");
      look(p, hall, ox, Hall.FLOOR + 6.2, 1.0, ox, Hall.FLOOR + 7.6, -4.5);
    });
    after(30, () -> Showcase.run(mc, p -> cmd(p, "title @s clear")));
    shot(mc, 30, "hall_" + id);
  }

  // ------------------------------------------------------------------ the Mole

  private static void ask(Minecraft mc, int wait, int action) {
    after(wait, () -> net.neoforged.neoforge.client.network.ClientPacketDistributor.sendToServer(new NemesisNet.Ask(action, Seat.FACTION, moleId)));
  }

  private static void clansKey(Minecraft mc, int wait) {
    after(wait, () -> net.minecraft.client.KeyMapping.click(NemesisClient.CLANS.getKey()));
  }

  private static void clansShow(Minecraft mc, int wait, int tab) {
    after(wait, () -> {
      if (mc.screen instanceof ClansScreen s) s.select(moleId, tab);
      else log("no Clans screen");
    });
  }


  private static NemesisData.Rec moleOf(ServerPlayer p) {
    return Nemesis.data(p.level().getServer()).get(NemesisData.uuid(moleId));
  }

  private static void successionSteps(Minecraft mc) {
    server(mc, 20, p -> {
      p.getInventory().clearContent();
      var d = Nemesis.data(p.level().getServer());
      NemesisData.Rec pick = null;
      for (var r : d.fac[Seat.FACTION]) if (r.rank == 5 && r.state.seated() && (pick == null || Nemesis.power(r) > Nemesis.power(pick))) pick = r;
      // the Mole is the second captain of rank 5, so that the choice of the heir is not the obvious one
      NemesisData.Rec other = null;
      for (var r : d.fac[Seat.FACTION]) if (r.rank == 5 && r != pick && r.state.seated()) other = r;
      Nemesis.know(other, p.getUUID(), 3);
      NemesisVerbs.resolve(d, other, NemesisVerbs.Verb.TURN, p.getUUID(), p.getPlainTextName(), Nemesis.clock(d, level.getGameTime()), 0);
      moleId = other.id.toString();
      log("captains of rank 5: " + pick.name + " power " + Nemesis.power(pick) + ", Mole " + other.name + " power " + Nemesis.power(other) + " claim " + Nemesis.claim(other));
      Seat.gave(level, p);
      Compact.set(p, 0, Compact.GIVEN);
    });
    clansKey(mc, 20);
    clansShow(mc, 30, 0);
    shot(mc, 30, "kin_chart");
    after(5, () -> mc.setScreen(null));
    server(mc, 10, p -> {
      var d = Nemesis.data(p.level().getServer());
      long now = Nemesis.clock(d, level.getGameTime());
      d.elderAt[Seat.FACTION] = now - 8 * Nemesis.DAY;
      log("abdication: " + Seat.succession(d, now) + " heir " + (Seat.heir(d, Seat.FACTION) == null ? "none" : Seat.heir(d, Seat.FACTION).name) + " elder " + d.elder[Seat.FACTION]);
    });
    clansKey(mc, 20);
    clansShow(mc, 30, 0);
    shot(mc, 30, "heir_chart");
    after(5, () -> mc.setScreen(null));
    after(10, () -> net.minecraft.client.KeyMapping.click(DialogueClient.JOURNAL.getKey()));
    after(30, () -> {
      if (mc.screen instanceof JournalScreen j) j.select(4);
      else log("no Journal");
    });
    shot(mc, 30, "heir_journal");
    after(5, () -> mc.setScreen(null));
    after(40, () -> log("done"));
  }

  private static void moleSteps(Minecraft mc) {
    // ---- turn a captain of Vesper, and watch him from the Clans screen
    server(mc, 20, p -> {
      p.getInventory().clearContent();
      Quests.give(p, new net.minecraft.world.item.ItemStack(Foundry.item("silver_ingot"), 40));
      var d = Nemesis.data(p.level().getServer());
      NemesisData.Rec pick = null;
      for (var r : d.fac[Seat.FACTION]) if (r.rank == 4 && r.state.seated() && (pick == null || Nemesis.power(r) > Nemesis.power(pick))) pick = r;
      Nemesis.know(pick, p.getUUID(), 3);
      NemesisVerbs.resolve(d, pick, NemesisVerbs.Verb.TURN, p.getUUID(), p.getPlainTextName(), Nemesis.clock(d, level.getGameTime()), 0);
      moleId = pick.id.toString();
      var m = moleOf(p);
      log("mole " + (m == null ? "none" : m.name + " rank " + m.rank + " loyalty " + m.loyalty + " xp " + m.xp));
      // the player has met the clan: its other captains are known by sight
      for (var r : d.fac[Seat.FACTION]) if (r.rank >= 4) Nemesis.know(r, p.getUUID(), 2);
    });
    clansKey(mc, 30);
    clansShow(mc, 40, 1);
    shot(mc, 40, "mole_file_new");
    ask(mc, 5, NemesisNet.Ask.SUPPLY);
    clansShow(mc, 30, 1);
    shot(mc, 30, "mole_file_supplied");
    server(mc, 5, p -> {
      var m = moleOf(p);
      log("after the supply: loyalty " + m.loyalty + " suspicion " + m.suspicion + " xp " + m.xp);
      m.xp = Nemesis.XP[5] + 10;
    });
    ask(mc, 20, NemesisNet.Ask.FRAME);
    clansShow(mc, 30, 1);
    shot(mc, 30, "mole_framed");
    server(mc, 120, p -> {
      var m = moleOf(p);
      var d = Nemesis.data(p.level().getServer());
      log("after the proof: rank " + m.rank + " suspicion " + m.suspicion + " chronicle " + d.chronicle.stream().map(e -> e.kind.name()).toList());
      // the Prince falls to somebody else's hand; the Mole is ready for the seat
      var prince = Seat.best(d, 6);
      if (prince != null) {
        Nemesis.kill(d, prince, Nemesis.clock(d, level.getGameTime()), 2, "");
        d.pend |= 1 << Seat.FACTION;
      }
      m.xp = Nemesis.XP[6] + 10;
    });
    clansShow(mc, 120, 0);
    shot(mc, 40, "mole_prince_order");
    server(mc, 5, p -> {
      var m = moleOf(p);
      log("the Mole's rank is now " + m.rank + " orders " + m.orders);
      m.loyalty = 78;
    });
    clansShow(mc, 100, 1);
    shot(mc, 40, "mole_prince_file");
    ask(mc, 5, NemesisNet.Ask.STAND_DOWN);
    ask(mc, 20, NemesisNet.Ask.OPEN_SEAT);
    clansShow(mc, 40, 1);
    shot(mc, 40, "mole_orders");
    after(5, () -> mc.setScreen(null));

    // ---- the Seat: asleep
    server(mc, 20, p -> {
      var b = boss(level);
      if (b != null) b.discard();
      put(p, "blevel", 25);
      data(p).remove("tess");
      data(p).remove(Seat.HUNT);
      Nemesis.data(p.level().getServer()).elder[Seat.FACTION] = Seat.ALIVE;
      look(p, level, marker.getX() + .5, marker.getY() + .2, marker.getZ() + 40.5, marker.getX() + .5, marker.getY() + 1.6, marker.getZ() + .5);
    });
    server(mc, 60, p -> look(p, level, marker.getX() + .5, marker.getY() + .2, marker.getZ() + 9.5, marker.getX() + .5, marker.getY() + 1.6, marker.getZ() + .5));
    after(110, () -> log("boss: " + (boss(level) == null ? "none" : "waiting=" + Seat.waiting(boss(level)) + " asleep=" + Seat.asleep(boss(level)) + " court=" + Seat.courtLeft(boss(level)))));
    shot(mc, 5, "maren_asleep");
    use(mc, 10);
    shot(mc, 120, "heist_scene");
    answer(mc, 5, "maren_heist.start.o1");
    shot(mc, 100, "heist_confirm");
    after(5, () -> {
      if (mc.screen instanceof DialogueScreen s) s.confirm(true);
      else log("no confirm box");
    });
    shot(mc, 100, "heist_lifted");
    leave(mc, 5);
    server(mc, 20, p -> {
      var d = Nemesis.data(p.level().getServer());
      log("after the heist: tessera=" + Compact.id(Compact.how(p, 0)) + " item=" + p.getInventory().countItem(Foundry.item("tessera_vesper")) + " elder=" + d.elder[0] + " hunt=" + data(p).getIntOr(Seat.HUNT, 0)
          + " alarm=" + (boss(level) == null ? -1 : boss(level).getPersistentData().getIntOr(Seat.ALARM, 0)));
    });
    shot(mc, 30, "heist_bell");
    server(mc, 5, p -> {
      var b = boss(level);
      if (b != null) b.tickCount = b.getPersistentData().getIntOr(Seat.ALARM, 0) - 20;
    });
    shot(mc, 60, "maren_wakes");
    server(mc, 5, p -> {
      var b = boss(level);
      if (b != null) look(p, level, b.getX() - 1, b.getY() + 2.4, b.getZ() + 7, b.getX(), b.getY() + 1.4, b.getZ());
    });
    shot(mc, 20, "maren_awake");

    // ---- the Journal and the Clans screen afterwards
    server(mc, 20, p -> {
      var b = boss(level);
      if (b != null) b.discard();
      p.teleportTo(level, marker.getX() + .5, marker.getY() + 1, marker.getZ() + 20.5, Set.of(), 180, 0, true);
    });
    after(10, () -> net.minecraft.client.KeyMapping.click(DialogueClient.JOURNAL.getKey()));
    after(30, () -> {
      if (mc.screen instanceof JournalScreen j) j.select(4);
      else log("no Journal");
    });
    shot(mc, 30, "journal_compact");
    after(5, () -> mc.setScreen(null));
    clansKey(mc, 20);
    clansShow(mc, 40, 0);
    shot(mc, 40, "clans_robbed");
    after(5, () -> mc.setScreen(null));

    // ---- the night hunt: a Field Countess near the thief, out in the open
    server(mc, 20, p -> {
      int gx = marker.getX() - 40, gz = marker.getZ() - 40;
      int gy = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, gx, gz);
      p.teleportTo(level, gx + .5, gy, gz + .5, Set.of(), 0, 8, true);
      p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 4000, 0, false, false));
      cmd(p, "time set 14500");
      data(p).putLong(Seat.HUNT_NEXT, 0);
      data(p).putInt(Seat.HUNT, 7);
      boolean came = Seat.hunt(p, level);
      log("night hunt came=" + came + " nights left=" + data(p).getIntOr(Seat.HUNT, 0) + " elder=" + Nemesis.data(p.level().getServer()).elder[0]);
      var b = boss(level);
      if (b != null) look(p, level, b.getX() + 2, b.getY() + 2.6, b.getZ() + 9, b.getX(), b.getY() + 1.4, b.getZ());
    });
    shot(mc, 60, "night_hunt");
    after(60, () -> log("done"));
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 18000");
      cmd(p, "difficulty normal");
      level = p.level().getServer().overworld();
      for (int dx = -8; dx <= 8; dx++) for (int dz = -8; dz <= 8; dz++) level.setChunkForced(dx + 6, dz + 6, true);
      level.getChunk(6, 6);
      p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
      p.setInvulnerable(true);
      p.setHealth(p.getMaxHealth());
      QuestData.of(p.level().getServer()).books.remove(p.getUUID());
      put(p, "path", 1);
      put(p, "blevel", 25);
      put(p, "line", 1);
      put(p, "rep1", 0);
      data(p).remove("tess");
      data(p).remove("bonds");
      var d = Nemesis.data(p.level().getServer());
      d.reset();
      Nemesis.ensureSeeded(d, Seat.FACTION, Nemesis.clock(d, level.getGameTime()));
      log("chart of Vesper: " + d.fac[Seat.FACTION].size() + " Nemeses, court would be " + Seat.pickCourt(d, Seat.FACTION).size());
    });
    server(mc, 80, p -> {
      int gy = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, 100, 100);
      var src = p.level().getServer().createCommandSourceStack().withLevel(level).withPosition(new Vec3(100, gy, 100)).withSuppressedOutput();
      p.level().getServer().getCommands().performPrefixedCommand(src, "place structure noctis:vesper_manor 100 " + gy + " 100");
      log("placed vesper_manor at 100 " + gy + " 100");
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
    // the lair marker the structure came with
    server(mc, 60, p -> {
      var stands = level.getEntitiesOfClass(ArmorStand.class, new AABB(100, -64, 100, 100, 320, 100).inflate(120), a -> a.entityTags().contains("noctis_lair_1"));
      if (stands.isEmpty()) {
        log("NO LAIR MARKER FOUND; the manor is at 100 100");
        marker = new BlockPos(100, level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, 100, 100), 100);
      } else marker = stands.getFirst().blockPosition();
      log("lair marker at " + marker);
      p.setGameMode(net.minecraft.world.level.GameType.SPECTATOR);
      look(p, level, marker.getX() - 38, marker.getY() + 34, marker.getZ() - 46, marker.getX() + 6, marker.getY() + 4, marker.getZ() + 8);
    });
    if (!mole && !succession) shot(mc, 60, "manor_air");
    server(mc, 5, p -> p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL));
    if (mole) {
      moleSteps(mc);
      return;
    }
    if (succession) {
      successionSteps(mc);
      return;
    }

    // ---- the manor wakes for a vampire who walks in: Maren is expecting her
    server(mc, 10, p -> look(p, level, marker.getX() + .5, marker.getY() + .2, marker.getZ() + 9.5, marker.getX() + .5, marker.getY() + 1.6, marker.getZ() + .5));
    shot(mc, 28, "wake_countdown");
    after(110, () -> log("boss after the countdown: " + (boss(level) == null ? "none" : "at " + boss(level).blockPosition() + " waiting=" + Seat.waiting(boss(level)))));
    shot(mc, 5, "maren_receives");

    // ---- the audience: three bonds
    use(mc, 10);
    shot(mc, 120, "audience_start");
    answer(mc, 5, "maren_audience.start.o2");
    answer(mc, 100, "maren_audience.faces.o1");
    answer(mc, 100, "maren_audience.frame.o1");
    shot(mc, 100, "audience_described");
    answer(mc, 5, "maren_audience.described.o1");
    shot(mc, 100, "audience_bond1");
    leave(mc, 5);
    server(mc, 20, p -> {
      log("bond after the first visit: " + Compact.bond(p, 0));
      Quests.give(p, new net.minecraft.world.item.ItemStack(net.minecraft.core.registries.BuiltInRegistries.ITEM.getValue(net.minecraft.resources.Identifier.parse("noctis:mirror_monolith"))));
    });
    use(mc, 20);
    answer(mc, 120, "maren_audience.start.o3");
    answer(mc, 100, "maren_audience.frame.o3");
    shot(mc, 100, "audience_monolith");
    answer(mc, 5, "maren_audience.monolith.o1");
    shot(mc, 100, "audience_look");
    answer(mc, 5, "maren_audience.look.o1");
    shot(mc, 110, "audience_gift");
    leave(mc, 5);
    server(mc, 20, p -> log("after the gift: tessera=" + Compact.id(Compact.how(p, 0)) + " bond=" + Compact.bond(p, 0) + " item=" + p.getInventory().countItem(Foundry.item("tessera_vesper"))
        + " elder=" + Nemesis.data(p.level().getServer()).elder[0] + " esteem=" + WorldBrain.get(p.level().getServer()).esteem(p.getUUID(), 0)));
    shot(mc, 20, "gift_message");

    // ---- the Hall: the four states of a socket
    hall(mc, 20, "empty", 0);
    after(120, () -> {});
    hall(mc, 40, "slain", Compact.SLAIN);
    hall(mc, 40, "stolen", Compact.STOLEN);
    hall(mc, 40, "given", Compact.GIVEN);
    server(mc, 20, p -> {
      if (Hall.inHall(p)) Hall.leave(p);
      Dialogue.close(p);
    });

    // ---- the siege: the same House, this time an enemy
    server(mc, 60, p -> {
      var b = boss(level);
      if (b != null) b.discard();
      data(p).remove("tess");
      data(p).remove("bonds");
      put(p, "rep1", -100);
      var d = Nemesis.data(p.level().getServer());
      d.elder[Seat.FACTION] = Seat.ALIVE;
      p.getInventory().clearContent();
      log("standing now " + OathStanding.standing(p, 0) + " receives=" + Seat.receives(d, p) + " mayWake=" + Seat.mayWake(p));
      look(p, level, marker.getX() + .5, marker.getY() + .2, marker.getZ() + 40.5, marker.getX() + .5, marker.getY() + 1.6, marker.getZ() + .5);
    });
    server(mc, 80, p -> look(p, level, marker.getX() + .5, marker.getY() + .2, marker.getZ() + 9.5, marker.getX() + .5, marker.getY() + 1.6, marker.getZ() + .5));
    shot(mc, 100, "siege_waits");
    server(mc, 5, p -> look(p, level, marker.getX() + .5, marker.getY() + .2, marker.getZ() + 5.5, marker.getX() + .5, marker.getY() + 1.6, marker.getZ() + .5));
    shot(mc, 80, "pre_scene");
    answer(mc, 5, "maren_pre.start.o1");
    shot(mc, 90, "pre_form");
    after(5, () -> {
      if (mc.screen instanceof DialogueScreen s) {
        s.pick(0);
        s.pick(0);
      }
    });
    server(mc, 60, p -> {
      var b = boss(level);
      log("siege: waiting=" + (b != null && Seat.waiting(b)) + " court=" + (b == null ? -1 : Seat.courtLeft(b)) + " warded=" + (b != null && Seat.warded(b)));
      if (b != null) look(p, level, b.getX() + 1, b.getY() + 2.6, b.getZ() + 8, b.getX(), b.getY() + 1.4, b.getZ());
    });
    shot(mc, 30, "siege_court");
    server(mc, 5, p -> {
      var b = boss(level);
      if (b != null) look(p, level, b.getX() - 7, b.getY() + 3.2, b.getZ() + 6, b.getX() + 1, b.getY() + 1.2, b.getZ() - 1);
    });
    shot(mc, 20, "siege_court_side");
    server(mc, 5, p -> {
      var b = boss(level);
      if (b != null) look(p, level, b.getX() + 1, b.getY() + 2.6, b.getZ() + 8, b.getX(), b.getY() + 1.4, b.getZ());
    });
    server(mc, 20, p -> {
      var b = boss(level);
      if (b == null) return;
      float before = b.getHealth();
      b.hurtServer(level, p.damageSources().playerAttack(p), 100);
      log("a blow of 100 with the Court standing took " + (before - b.getHealth()));
      level.getEntitiesOfClass(net.minecraft.world.entity.Mob.class, b.getBoundingBox().inflate(48), m -> m.getPersistentData().contains(Seat.COURT)).forEach(m -> m.kill(level));
    });
    shot(mc, 30, "siege_court_fallen");
    server(mc, 20, p -> {
      var b = boss(level);
      if (b == null) return;
      float before = b.getHealth();
      b.hurtServer(level, p.damageSources().playerAttack(p), 100);
      log("a blow of 100 with the Court fallen took " + (before - b.getHealth()) + " warded=" + Seat.warded(b));
      b.hurtServer(level, p.damageSources().playerAttack(p), 100000);
      if (b.isAlive()) b.kill(level);
    });
    shot(mc, 14, "maren_falls");
    server(mc, 40, p -> log("after the siege: tessera=" + Compact.id(Compact.how(p, 0)) + " item=" + p.getInventory().countItem(Foundry.item("tessera_vesper")) + " elder="
        + Nemesis.data(p.level().getServer()).elder[0] + " esteem=" + WorldBrain.get(p.level().getServer()).esteem(p.getUUID(), 0) + " kin=" + Seat.kin(Nemesis.data(p.level().getServer()), p)
        + " princeBounty=" + Seat.best(Nemesis.data(p.level().getServer()), 6).bounty + " chronicle=" + Nemesis.data(p.level().getServer()).chronicle.size()));
    hall(mc, 20, "slain_after", 0);
    after(60, () -> log("done"));
  }
}
