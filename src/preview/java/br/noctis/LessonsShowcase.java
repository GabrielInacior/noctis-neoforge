package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.Denizens.Denizen;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.gui.screens.inventory.MerchantScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.network.protocol.game.ServerboundSelectTradePacket;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import org.lwjgl.glfw.GLFW;

/**
 * Buys, reads, binds and casts a foreign art in a real client, through the real screens and packets, and photographs each step.
 * -PnoctisShowcase=lessons. Shots are run/screenshots/showcase_lessons_*.png; every step prints a "NOCTIS LESSONS" line.
 */
final class LessonsShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static Denizen scholar;
  private static double mouseX = -1, mouseY = -1;

  static void tick(Minecraft mc, int time) {
    if (!built) {
      built = true;
      build(mc);
    }
    if (mouseX >= 0) mouse(mc);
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

  private static void log(String line) {
    System.out.println("NOCTIS LESSONS " + line);
  }

  private static void shot(Minecraft mc, int wait, String id) {
    after(wait, () -> {
      log(id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()));
      Showcase.shot(mc, "lessons_" + id);
    });
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

  /** Holds the pointer over a point given in GUI pixels, so tooltips draw. */
  private static void mouse(Minecraft mc) {
    try {
      for (var axis : new String[] {"xpos", "ypos"}) {
        var f = MouseHandler.class.getDeclaredField(axis);
        f.setAccessible(true);
        var w = mc.getWindow();
        f.setDouble(mc.mouseHandler, axis.equals("xpos") ? mouseX * w.getScreenWidth() / w.getGuiScaledWidth() : mouseY * w.getScreenHeight() / w.getGuiScaledHeight());
      }
    } catch (ReflectiveOperationException e) {
      throw new IllegalStateException(e);
    }
  }

  /** Hovers a point relative to the top left of a container screen of the given size. */
  private static void hover(Minecraft mc, int wait, int imageWidth, int imageHeight, int x, int y) {
    after(wait, () -> {
      mouseX = (mc.getWindow().getGuiScaledWidth() - imageWidth) / 2 + x;
      mouseY = (mc.getWindow().getGuiScaledHeight() - imageHeight) / 2 + y;
    });
  }

  private static void unhover(Minecraft mc, int wait) {
    after(wait, () -> {
      mouseX = 2;
      mouseY = mc.getWindow().getGuiScaledHeight() - 2;
    });
  }

  private static void language(Minecraft mc, int wait, String code) {
    after(wait, () -> {
      mc.getLanguageManager().setSelected(code);
      mc.options.languageCode = code;
      mc.reloadResourcePacks();
    });
  }

  private static void look(Minecraft mc, int wait, float yaw, float pitch) {
    server(mc, wait, p -> p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), yaw, pitch, true));
  }

  private static void answer(Minecraft mc, int wait, String english) {
    after(wait, () -> {
      if (!(mc.screen instanceof DialogueScreen s)) {
        log("no dialogue screen for " + english);
        return;
      }
      var options = s.view.options();
      for (int i = 0; i < options.size(); i++)
        if (options.get(i).text().getContents() instanceof TranslatableContents t && t.getKey().equals(T.key(english))) {
          s.pick(i);
          s.pick(i);
          return;
        }
      log("option not found: " + english);
    });
  }

  private static void library(Minecraft mc, int wait) {
    after(wait, () -> {
      var s = new ArtScreen(1);
      s.focus = Arts.index("crimson_chain");
      mc.setScreen(s);
    });
  }

  private static void build(Minecraft mc) {
    int chain = Arts.index("crimson_chain");
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 18000");
      cmd(p, "weather clear");
      cmd(p, "difficulty easy");
      cmd(p, "kill @e[type=!player]");
      p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
      p.getPersistentData().remove("noctis");
      put(p, "intro", 1);
      put(p, "path", 1);
      put(p, "line", Bloodline.VESPER + 1);
      put(p, "blevel", 12);
      put(p, "power", 100);
      put(p, "oath_lilin", 20);
      QuestData.of(p.level().getServer()).books.remove(p.getUUID());
      var inv = p.getInventory();
      inv.clearContent();
      inv.setItem(9, new ItemStack(Items.EMERALD, 64));
      inv.setItem(10, new ItemStack(Foundry.item("ichor"), 16));
      Web.sync(p);
      Arts.sync(p);
      scholar = Denizens.spawn(p.level(), BlockPos.containing(.5, -60, 3.5), 3, 3, 3);
      scholar.setNoAi(true);
      scholar.snapTo(.5, -60, 3.0, 180, 0);
      scholar.setYHeadRot(180);
      scholar.setYBodyRot(180);
    });
    after(20, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.hideGui = false;
      mc.options.pauseOnLostFocus = false;
    });
    after(5, () -> GLFW.glfwSetWindowSize(mc.getWindow().handle(), 1280, 800));
    after(15, () -> {
      mc.options.guiScale().set(3);
      mc.resizeGui();
    });
    after(10, () -> mc.player.getInventory().setSelectedSlot(5));

    // ---- too young: sneak + right click, and the scholar says why not
    look(mc, 60, 0, 8);
    after(20, () -> mc.options.keyShift.setDown(true));
    after(15, () -> {
      log("sneak right click on " + (mc.hitResult instanceof net.minecraft.world.phys.EntityHitResult e ? e.getEntity().getName().getString() : String.valueOf(mc.hitResult == null ? null : mc.hitResult.getType())));
      KeyMapping.click(mc.options.keyUse.getKey());
    });
    after(15, () -> {
      mc.options.keyShift.setDown(false);
      boolean scrolls = mc.screen instanceof MerchantScreen m && m.getMenu().getOffers().stream().anyMatch(Lessons::isScroll);
      log("too young: screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()) + " scrolls offered=" + scrolls);
      if (mc.screen != null) mc.player.closeContainer();
    });
    shot(mc, 15, "refusal");

    // ---- old enough: talk, choose Trade
    server(mc, 5, p -> {
      put(p, "blevel", 30);
      Web.sync(p);
      Arts.sync(p);
    });
    after(10, () -> {
      mc.gui.getChat().clearMessages(false);
      KeyMapping.click(mc.options.keyUse.getKey());
    });
    answer(mc, 70, "Show me what you have.");
    after(30, () -> {
      if (mc.screen instanceof MerchantScreen m) {
        var offers = m.getMenu().getOffers();
        for (int i = 0; i < offers.size(); i++)
          if (Lessons.isScroll(offers.get(i))) log("offer " + i + " " + Lessons.art(offers.get(i).getResult()).id() + " for " + offers.get(i).getCostA() + " + " + offers.get(i).getCostB());
      } else log("trade did not open: " + mc.screen);
    });
    hover(mc, 5, 276, 166, 81, 67);
    shot(mc, 15, "trade");
    unhover(mc, 3);
    after(5, () -> {
      if (mc.screen instanceof MerchantScreen m) {
        m.getMenu().setSelectionHint(2);
        m.getMenu().tryMoveItems(2);
        mc.getConnection().send(new ServerboundSelectTradePacket(2));
      }
    });
    after(15, () -> {
      if (mc.screen instanceof MerchantScreen m) mc.gameMode.handleContainerInput(m.getMenu().containerId, 2, 0, ContainerInput.QUICK_MOVE, mc.player);
    });
    after(15, () -> {
      if (mc.screen != null) mc.player.closeContainer();
    });
    server(mc, 15, p -> {
      var inv = p.getInventory();
      int found = -1, emeralds = 0;
      for (int i = 0; i < inv.getContainerSize(); i++) {
        if (Lessons.art(inv.getItem(i)) != null) found = i;
        if (inv.getItem(i).is(Items.EMERALD)) emeralds += inv.getItem(i).getCount();
      }
      log("bought " + (found < 0 ? "nothing" : Lessons.art(inv.getItem(found)).id()) + ", emeralds left " + emeralds);
      ItemStack bought = found < 0 ? Lessons.scroll(Arts.ALL.get(chain)) : inv.removeItemNoUpdate(found);
      inv.setItem(0, bought);
      inv.setItem(1, Lessons.scroll(Arts.ALL.get(Arts.index("ice_hide"))));
      inv.setItem(2, Lessons.scroll(Arts.ALL.stream().filter(a -> a.pact() == 3 && Lessons.teachable(a)).findFirst().orElseThrow()));
      inv.setItem(3, new ItemStack(Items.PAPER));
      inv.setItem(4, new ItemStack(Items.WRITABLE_BOOK));
    });

    // ---- the item: icons of the three pacts and the tooltip
    after(15, () -> mc.setScreen(new InventoryScreen(mc.player)));
    hover(mc, 10, 176, 166, 16, 150);
    shot(mc, 20, "scroll");
    unhover(mc, 3);
    after(5, () -> mc.setScreen(null));

    // ---- read it
    server(mc, 5, p -> {
      scholar.discard();
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, -40, true);
    });
    after(20, () -> {
      mc.player.getInventory().setSelectedSlot(0);
    });
    after(10, () -> KeyMapping.click(mc.options.keyUse.getKey()));
    server(mc, 20, p -> log("after reading: taught=" + Lessons.taught(p) + " in hand=" + p.getMainHandItem()));

    // ---- the Art Library
    library(mc, 10);
    unhover(mc, 2);
    shot(mc, 30, "library");
    after(5, () -> {
      if (mc.screen instanceof ArtScreen s) s.equip(0);
    });
    shot(mc, 30, "library_bound");
    after(5, () -> mc.setScreen(null));

    // ---- cast it
    server(mc, 5, p -> {
      log("bound: slot 0 = " + (Arts.slot(p, 0) < 0 ? "none" : Arts.ALL.get(Arts.slot(p, 0)).id()));
      for (int i = 0; i < 3; i++) {
        var z = EntityType.ZOMBIE.create(p.level(), EntitySpawnReason.COMMAND);
        z.snapTo(.5 + (i - 1) * 2.2, -60, 6.5 + (i == 1 ? 0 : 1.5), 180, 0);
        z.setNoAi(true);
        z.setBaby(false);
        z.setSilent(true);
        p.level().addFreshEntity(z);
      }
      put(p, "power", 100);
      p.getInventory().setItem(0, ItemStack.EMPTY);
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 4, true);
    });
    after(10, () -> mc.gui.getChat().clearMessages(false));
    after(30, () -> NoctisClient.command("cast1"));
    shot(mc, 7, "cast");
    server(mc, 3, p -> log("cast: power 100 -> " + get(p, "power") + ", slot waits " + (data(p).getLongOr("cast0", 0) - now(p)) + " ticks"));
    shot(mc, 30, "cast_after");

    // ---- death, then relog: the lesson and its slot must still be there
    server(mc, 5, p -> {
      p.getAbilities().invulnerable = false;
      p.kill(p.level());
    });
    after(50, () -> {
      log("died: screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()));
      mc.player.respawn();
    });
    after(50, () -> mc.setScreen(null));
    server(mc, 20, p -> log("after death: taught=" + Lessons.taught(p) + " slot 0 = " + (Arts.slot(p, 0) < 0 ? "none" : Arts.ALL.get(Arts.slot(p, 0)).id())));
    after(20, () -> {
      var root = mc.getSingleplayerServer().getWorldPath(net.minecraft.world.level.storage.LevelResource.ROOT);
      String id = root.toAbsolutePath().normalize().getFileName().toString();
      log("leaving the world");
      // Otherwise reopening stops at the "experimental settings" question, which nobody is here to answer.
      if (mc.getSingleplayerServer().getWorldData() instanceof net.minecraft.world.level.storage.PrimaryLevelData data) data.withConfirmedWarning(true);
      mc.disconnectWithSavingScreen();
      mc.createWorldOpenFlows().openWorld(id, () -> log("could not reopen the world"));
    });
    server(mc, 120, p -> log("after relog: taught=" + Lessons.taught(p) + " slot 0 = " + (Arts.slot(p, 0) < 0 ? "none" : Arts.ALL.get(Arts.slot(p, 0)).id())));
    after(5, () -> log("after relog, client: taught arts " + (ArtScreen.sync == null ? "no sync" : java.util.Arrays.toString(ArtScreen.sync.taught()))));

    // ---- Portuguese: the Library and the tooltip
    server(mc, 5, p -> {
      cmd(p, "kill @e[type=!player]");
      p.getInventory().setItem(0, Lessons.scroll(Arts.ALL.get(Arts.index("hex_of_frailty"))));
    });
    language(mc, 10, "pt_br");
    library(mc, 70);
    unhover(mc, 2);
    shot(mc, 30, "library_pt");
    after(5, () -> mc.setScreen(new InventoryScreen(mc.player)));
    hover(mc, 10, 176, 166, 16, 150);
    shot(mc, 20, "scroll_pt");
    unhover(mc, 3);
    after(5, () -> mc.setScreen(null));
    language(mc, 10, "en_us");
    after(60, () -> log("done"));
  }
}
