package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.DeathScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.GameType;
import org.lwjgl.glfw.GLFW;

/**
 * Plays the Nemesis loop in a real client, in survival: waits for the director to send one, answers its first words, beats it with
 * the attack key, uses it on its knees, spares it from the choice screen and reads the Clans screen; then meets the same one again,
 * loses, respawns and reads the Clans screen again; last, catches an Iron-pelt out with fire. Nothing here calls the choice or the
 * encounter directly unless a wait timed out, and that is printed. -PnoctisShowcase=nemesisplay, shots showcase_nem_play_*.png.
 */
final class NemesisPlay {
  private record Step(int delay, int timeout, BooleanSupplier until, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static volatile UUID body, rec;
  private static volatile boolean downed, dead;
  private static volatile String state = "";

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
    var s = STEPS.get(at);
    idle++;
    if (s.until != null) {
      boolean ok = s.until.getAsBoolean();
      if (!ok && idle < s.timeout) return;
      System.out.println("NOCTIS PLAY step " + at + (ok ? " reached after " + idle + " ticks" : " TIMED OUT after " + idle + " ticks"));
    } else if (idle < s.delay) return;
    idle = 0;
    at++;
    if (s.run != null) s.run.run();
  }

  private static void after(int wait, Runnable run) {
    STEPS.add(new Step(wait, 0, null, run));
  }

  private static void until(int timeout, BooleanSupplier cond, Runnable run) {
    STEPS.add(new Step(0, timeout, cond, run));
  }

  private static void server(Minecraft mc, int wait, Consumer<ServerPlayer> task) {
    after(wait, () -> Showcase.run(mc, task));
  }

  private static void shot(Minecraft mc, int wait, String id) {
    after(Math.max(1, wait - 4), () -> mc.getToastManager().clear());
    after(4, () -> {
      System.out.println("NOCTIS PLAY shot " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()) + " state=" + state);
      Showcase.shot(mc, "nem_play_" + id);
    });
  }

  private static void say(Minecraft mc, String what) {
    after(1, () -> System.out.println("NOCTIS PLAY " + what));
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  private static Rec record(ServerPlayer p) {
    return rec == null ? null : Nemesis.data(p.level().getServer()).get(rec);
  }

  /** Reads what the server knows about the Nemesis of the scene, once a tick. */
  private static void watch(Minecraft mc) {
    Showcase.run(mc, p -> {
      var d = Nemesis.data(p.level().getServer());
      UUID found = null;
      for (var e : NemesisBody.LIVE.entrySet()) {
        if (!(p.level().getEntity(e.getKey()) instanceof Mob m) || !m.isAlive()) continue;
        var n = Nemesis.bodyOf(d, m);
        if (n == null || rec != null && !n.id.equals(rec)) continue;
        found = e.getKey();
        rec = n.id;
        downed = NemesisVerbs.downed(m);
        break;
      }
      body = found;
      dead = !p.isAlive();
      var n = record(p);
      state = n == null ? "" : n.name + " rank " + n.rank + " " + n.state + " traits " + Integer.toBinaryString(n.traits) + " memories " + n.memory.size();
    });
  }

  private static Entity find(Minecraft mc) {
    if (body == null || mc.level == null) return null;
    for (var e : mc.level.entitiesForRendering()) if (e.getUUID().equals(body)) return e;
    return null;
  }

  private static void aim(Minecraft mc, Entity e) {
    double dx = e.getX() - mc.player.getX(), dz = e.getZ() - mc.player.getZ();
    double dy = e.getY() + e.getBbHeight() * .6 - mc.player.getEyeY();
    mc.player.setYRot((float) (Math.toDegrees(Math.atan2(dz, dx)) - 90));
    mc.player.setXRot((float) -Math.toDegrees(Math.atan2(dy, Math.hypot(dx, dz))));
  }

  private static int beat = 0;

  /** One tick of fighting: face it, close the distance if it keeps away, press attack when the swing is ready. */
  private static void fight(Minecraft mc) {
    watch(mc);
    var e = find(mc);
    if (e == null || mc.screen != null) return;
    aim(mc, e);
    if (++beat % 16 == 0) {
      if (mc.player.distanceTo(e) < 3.6) KeyMapping.click(mc.options.keyAttack.getKey());
      else if (beat % 48 == 0) Showcase.run(mc, p -> {
        if (body != null && p.level().getEntity(body) instanceof Mob m) m.teleportTo(p.getX(), p.getY(), p.getZ() + 2.4);
      });
    }
  }

  private static void clans(Minecraft mc, int wait) {
    after(wait, () -> KeyMapping.click(NemesisClient.CLANS.getKey()));
  }

  private static void tab(Minecraft mc, int wait, int tab, boolean pick) {
    after(wait, () -> {
      if (mc.screen instanceof ClansScreen s) s.show(tab, pick);
      else System.out.println("NOCTIS PLAY no Clans screen for tab " + tab);
    });
  }

  private static void close(Minecraft mc, int wait) {
    after(wait, () -> {
      if (mc.screen != null) mc.screen.onClose();
    });
  }

  private static boolean talking(Minecraft mc) {
    watch(mc);
    var e = find(mc);
    if (e != null && mc.screen == null) aim(mc, e);
    return mc.screen instanceof DialogueScreen;
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      NemesisBody.encounters = false;
      cmd(p, "difficulty normal");
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "gamerule keep_inventory true");
      cmd(p, "time set 14500");
      cmd(p, "weather clear");
      cmd(p, "kill @e[type=!player]");
      p.setGameMode(GameType.SURVIVAL);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 1000000, 0, false, false));
      put(p, "path", 1);
      put(p, "line", Bloodline.VESPER + 1);
      put(p, "blevel", 12);
      var tag = Noctis.data(p);
      tag.remove("nemMet");
      tag.remove("nemNext");
      tag.remove("nemHint");
      Nemesis.data(p.level().getServer()).reset();
    });
    after(20, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.hideGui = false;
      GLFW.glfwSetWindowSize(mc.getWindow().handle(), 1280, 800);
    });
    after(15, () -> {
      mc.options.guiScale().set(3);
      mc.resizeGui();
      mc.player.getInventory().setSelectedSlot(0);
    });

    // ---- before anything has happened
    clans(mc, 20);
    shot(mc, 50, "01_clans_before");
    close(mc, 5);

    // ---- 1. somebody comes looking, by the director alone
    server(mc, 5, p -> {
      p.getInventory().setItem(0, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.NETHERITE_SWORD));
      p.setItemSlot(EquipmentSlot.CHEST, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.NETHERITE_CHESTPLATE));
      p.setItemSlot(EquipmentSlot.LEGS, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.NETHERITE_LEGGINGS));
      p.setItemSlot(EquipmentSlot.FEET, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.NETHERITE_BOOTS));
      p.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 1000000, 3, false, false));
      p.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, 1000000, 3, false, false));
      NemesisBody.encounters = true;
    });
    say(mc, "waiting for the director");
    until(7200, () -> {
      watch(mc);
      return body != null;
    }, () -> Showcase.run(mc, p -> {
      if (body == null) {
        System.out.println("NOCTIS PLAY the director sent nobody in six minutes; forcing one");
        var d = Nemesis.data(p.level().getServer());
        Nemesis.ensureSeeded(d, 3, 0);
        var pick = NemesisBody.choose(p.level().getServer(), d, p, p.level());
        if (pick != null) NemesisBody.encounter(p, p.level(), pick, p.level().getGameTime());
      }
    }));
    until(1800, () -> talking(mc), null);
    server(mc, 1, p -> NemesisBody.encounters = false);
    shot(mc, 130, "02_first_words");
    close(mc, 5);

    // ---- 2. the fight, to its knees
    until(100, () -> {
      fight(mc);
      return false;
    }, null);
    shot(mc, 1, "03_fight");
    until(6000, () -> {
      fight(mc);
      return downed;
    }, null);
    until(40, () -> {
      var e = find(mc);
      if (e != null) aim(mc, e);
      return false;
    }, null);
    shot(mc, 1, "04_on_its_knees");

    // ---- 3. the choice, with the use key
    after(5, () -> KeyMapping.click(mc.options.keyUse.getKey()));
    until(200, () -> talking(mc), null);
    shot(mc, 140, "05_the_choice");
    after(5, () -> {
      if (mc.screen instanceof DialogueScreen s) {
        int i = s.view.options().size() - 5;
        s.pick(i);
        s.pick(i);
      } else System.out.println("NOCTIS PLAY no choice to make");
    });
    until(300, () -> {
      watch(mc);
      return state.contains("WOUNDED");
    }, null);
    shot(mc, 30, "06_spared");

    // ---- 4. the Clans screen has changed
    clans(mc, 10);
    shot(mc, 50, "07_clans_after");
    tab(mc, 5, 1, true);
    shot(mc, 30, "08_file_after");
    close(mc, 5);

    // ---- 5. it comes back, says why, and this time the player loses
    server(mc, 10, p -> {
      var n = record(p);
      if (n == null) return;
      n.state = State.ALIVE;
      n.until = 0;
      Noctis.data(p).remove("nemNext");
      p.removeEffect(MobEffects.RESISTANCE);
      p.removeEffect(MobEffects.REGENERATION);
      for (var slot : new EquipmentSlot[] {EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) p.setItemSlot(slot, net.minecraft.world.item.ItemStack.EMPTY);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      NemesisBody.encounter(p, p.level(), n, p.level().getGameTime());
    });
    until(1800, () -> talking(mc), null);
    shot(mc, 130, "09_why_it_came_back");
    close(mc, 5);
    server(mc, 5, p -> p.setHealth(2));
    until(3600, () -> {
      watch(mc);
      var e = find(mc);
      if (e != null && mc.screen == null) {
        aim(mc, e);
        if (mc.player.distanceTo(e) > 3 && ++beat % 60 == 0) Showcase.run(mc, p -> {
          if (body != null && p.level().getEntity(body) instanceof Mob m) m.teleportTo(p.getX(), p.getY(), p.getZ() + 1.6);
          if (p.getHealth() > 2) p.setHealth(2);
        });
      }
      return dead || mc.screen instanceof DeathScreen;
    }, null);
    shot(mc, 40, "10_killed");
    after(10, () -> {
      mc.player.respawn();
      mc.setScreen(null);
    });
    until(400, () -> {
      watch(mc);
      return !dead && mc.player != null && mc.player.isAlive() && !(mc.screen instanceof DeathScreen);
    }, null);
    clans(mc, 40);
    shot(mc, 50, "11_clans_after_death");
    tab(mc, 5, 1, true);
    shot(mc, 30, "12_file_after_death");
    tab(mc, 5, 4, false);
    shot(mc, 20, "13_chronicle");
    close(mc, 5);

    // ---- 6. a weakness, found by making it work
    server(mc, 10, p -> {
      var l = p.level();
      cmd(p, "kill @e[type=!player]");
      p.teleportTo(l, .5, -60, .5, java.util.Set.of(), 0, 8, true);
      p.setHealth(p.getMaxHealth());
      p.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, 1000000, 4, false, false));
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 1000000, 0, false, false));
      var d = Nemesis.data(l.getServer());
      Rec n = null;
      for (var r : d.fac[3]) if (r.state == State.ALIVE && r.rank == 2 && r.bloc() == 1) {
        n = r;
        break;
      }
      if (n == null) for (int f = 0; f < NemesisData.F && n == null; f++) if (WorldBrain.bloc(f) == 1) {
        Nemesis.ensureSeeded(d, f, 0);
        for (var r : d.fac[f]) if (r.state == State.ALIVE && r.rank == 2) n = r;
      }
      if (n == null) return;
      n.traits = 1 << 2;
      rec = n.id;
      body = null;
      var m = NemesisBody.spawn(l, n, BlockPos.containing(.5, -60, 3));
      if (m == null) return;
      m.setNoAi(true);
      m.snapTo(.5, -60, 2.8, 180, 0);
      NemesisBody.live(m).parleyed = true;
      m.igniteForSeconds(30);
    });
    until(400, () -> {
      watch(mc);
      var e = find(mc);
      if (e != null) {
        aim(mc, e);
        if (++beat % 25 == 0 && beat > 60) KeyMapping.click(mc.options.keyAttack.getKey());
      }
      return false;
    }, null);
    shot(mc, 1, "14_weakness_found");
    server(mc, 5, p -> {
      if (body != null && p.level().getEntity(body) instanceof Mob m) NemesisBody.vanish(p.level(), m);
    });
    clans(mc, 20);
    shot(mc, 50, "15_clans_weakness_order");
    after(5, () -> {
      if (mc.screen instanceof ClansScreen s && rec != null) {
        s.selected = rec.toString();
        s.tab = 1;
      }
    });
    shot(mc, 40, "16_file_weakness");
    close(mc, 5);
    say(mc, "done");
  }
}
