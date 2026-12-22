package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.Denizens.Denizen;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.input.MouseButtonInfo;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import org.lwjgl.glfw.GLFW;

/**
 * The counter in a real client, every state, driven with real clicks and keys. -PnoctisShowcase=trade. Shots are
 * run/screenshots/showcase_trade_*.png.
 */
final class TradeShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static Denizen merchant, smith, pack, order;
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

  private static void shot(Minecraft mc, int wait, String id) {
    // toasts have to be gone from the frame that is grabbed, not only from the queue
    after(wait, () -> mc.getToastManager().clear());
    after(3, () -> {
      System.out.println("NOCTIS TRADESHOT " + id + " screen=" + (mc.screen == null ? "none" : mc.screen.getClass().getSimpleName()) + " gui=" + mc.getWindow().getGuiScaledWidth() + "x" + mc.getWindow().getGuiScaledHeight());
      if (mc.screen instanceof ShopScreen s) {
        var e = mc.level.getEntity(s.view.entity());
        System.out.println("NOCTIS TRADESHOT entity " + s.view.entity() + " = " + (e == null ? "not on the client" : e.getType().toShortString() + " alive=" + e.isAlive() + " pose=" + e.getPose() + " invisible=" + e.isInvisible() + " at " + e.blockPosition()));
      }
      mc.getToastManager().clear();
      Showcase.shot(mc, "trade_" + id);
    });
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack(), c);
  }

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

  // ---- the screen's own layout (ShopScreen.init)
  private static int[] box(Minecraft mc) {
    int width = mc.getWindow().getGuiScaledWidth(), height = mc.getWindow().getGuiScaledHeight();
    int w = Math.min(width - 8, 408), h = Math.min(height - 8, 268);
    return new int[] {(width - w) / 2, (height - h) / 2, w, h};
  }

  private static int[] cell(Minecraft mc, int i) {
    int[] b = box(mc);
    int colW = b[2] >= 380 ? 126 : 100, gridW = b[2] - 26 - colW, cols = Math.max(1, (gridW - 4) / 36);
    int left = b[0] + 10 + (gridW - cols * 36) / 2;
    return new int[] {left + (i % cols) * 36 + 18, b[1] + 91 + (i / cols) * 32 + 14};
  }

  private static void hover(Minecraft mc, int wait, java.util.function.Supplier<int[]> where) {
    after(wait, () -> {
      var p = where.get();
      mouseX = p[0];
      mouseY = p[1];
    });
  }

  private static void away(Minecraft mc, int wait) {
    hover(mc, wait, () -> new int[] {1, 1});
  }

  private static void click(Minecraft mc, int wait, java.util.function.Supplier<int[]> where, int button, int mods) {
    after(wait, () -> {
      if (mc.screen == null) return;
      var p = where.get();
      mc.screen.mouseClicked(new MouseButtonEvent(p[0], p[1], new MouseButtonInfo(button, mods)), false);
    });
  }

  private static void key(Minecraft mc, int wait, int key) {
    after(wait, () -> {
      if (mc.screen != null) mc.screen.keyPressed(new KeyEvent(key, 0, 0));
    });
  }

  private static ShopScreen screen(Minecraft mc) {
    return mc.screen instanceof ShopScreen s ? s : null;
  }

  private static int indexWhere(Minecraft mc, java.util.function.Predicate<TradeNet.Row> which) {
    var s = screen(mc);
    if (s != null) {
      var rows = s.view.tabs().getFirst().rows();
      for (int i = 0; i < rows.size(); i++) if (which.test(rows.get(i))) return i;
    }
    return 0;
  }

  private static void open(Minecraft mc, int wait, java.util.function.Supplier<Denizen> who) {
    server(mc, wait, p -> {
      var d = who.get();
      d.snapTo(.5, -60, 3.0, 180, 0);
      Market.open(p, d);
    });
  }

  private static void close(Minecraft mc, int wait) {
    after(wait, () -> mc.setScreen(null));
    server(mc, 5, p -> {
      for (var d : new Denizen[] {merchant, smith, pack}) d.snapTo(30, -60, 30, 0, 0);
    });
  }

  private static void language(Minecraft mc, int wait, String code) {
    after(wait, () -> {
      mc.getLanguageManager().setSelected(code);
      mc.options.languageCode = code;
      mc.reloadResourcePacks();
    });
  }

  private static void size(Minecraft mc, int wait, int w, int h, int scale) {
    after(wait, () -> GLFW.glfwSetWindowSize(mc.getWindow().handle(), w, h));
    after(15, () -> {
      mc.options.guiScale().set(scale);
      mc.resizeGui();
    });
  }

  private static Denizen spawn(ServerPlayer p, int faction, int role, int rank, double x) {
    var d = Denizens.spawn(p.level(), BlockPos.containing(x, -60, 6.5), faction, role, rank);
    d.setNoAi(true);
    d.setInvulnerable(true);
    d.snapTo(x, -60, 6.5, 180, 0);
    d.setYHeadRot(180);
    d.setYBodyRot(180);
    return d;
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 6000");
      cmd(p, "weather clear");
      cmd(p, "kill @e[type=!player]");
      p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
      p.getAbilities().invulnerable = true;
      p.onUpdateAbilities();
      p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 8, true);
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 100000, 0, false, false));
      p.getPersistentData().remove("noctis");
      put(p, "intro", 1);
      put(p, "path", 1);
      put(p, "line", Bloodline.VESPER + 1);
      put(p, "blevel", 24);
      put(p, "oath_vesper", 30);
      var inv = p.getInventory();
      inv.clearContent();
      inv.setItem(9, new ItemStack(Foundry.item("vampire_fang"), 40));
      inv.setItem(10, new ItemStack(Foundry.item("beast_pelt"), 12));
      inv.setItem(11, new ItemStack(Foundry.item("garlic"), 30));
      inv.setItem(12, new ItemStack(Foundry.item("silver_ingot"), 9));
      inv.setItem(13, new ItemStack(Items.IRON_INGOT, 24));
      inv.setItem(14, new ItemStack(Foundry.item("bloodstone"), 16));
      var worn = new ItemStack(Items.IRON_SWORD);
      worn.setDamageValue(140);
      inv.setItem(0, worn);
      var pick = new ItemStack(Items.DIAMOND_PICKAXE);
      pick.setDamageValue(900);
      inv.setItem(1, pick);
      inv.setItem(2, new ItemStack(Foundry.item("initiate_vesper_blade")));
      Coins.pay(p, Coins.wallet(p));
      Coins.add(p, 3_842);
      Web.sync(p);
      merchant = spawn(p, 0, 0, 3, .5);
      smith = spawn(p, 0, 1, 3, 30.5);
      pack = spawn(p, 1, 0, 2, 32.5);
    });
    after(20, () -> {
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.hideGui = false;
      mc.options.pauseOnLostFocus = false;
    });
    language(mc, 5, "pt_br");
    size(mc, 40, 854, 480, 4);

    // buy: the counter, the card, the basket, a sealed ware
    open(mc, 40, () -> merchant);
    away(mc, 30);
    shot(mc, 20, "buy_small");
    size(mc, 5, 1280, 720, 3);
    shot(mc, 30, "buy");
    hover(mc, 5, () -> cell(mc, 1));
    shot(mc, 15, "card");
    click(mc, 5, () -> cell(mc, 0), 0, 0);
    click(mc, 4, () -> cell(mc, 0), 0, 0);
    click(mc, 4, () -> cell(mc, 1), 0, 2);
    click(mc, 4, () -> cell(mc, 2), 0, 0);
    away(mc, 3);
    shot(mc, 15, "basket");
    hover(mc, 3, () -> cell(mc, indexWhere(mc, TradeNet.Row::locked)));
    shot(mc, 15, "sealed");
    away(mc, 3);
    key(mc, 3, GLFW.GLFW_KEY_SPACE);
    shot(mc, 6, "paid_coins");
    shot(mc, 30, "paid");
    size(mc, 5, 854, 480, 4);
    hover(mc, 30, () -> cell(mc, 7));
    shot(mc, 20, "card_small");
    size(mc, 5, 1280, 720, 3);

    // sell
    key(mc, 20, GLFW.GLFW_KEY_2);
    click(mc, 10, () -> cell(mc, 0), 0, 1);
    click(mc, 4, () -> cell(mc, 1), 0, 2);
    away(mc, 3);
    shot(mc, 15, "sell");
    hover(mc, 3, () -> cell(mc, 0));
    shot(mc, 15, "sell_card");
    away(mc, 3);
    key(mc, 5, GLFW.GLFW_KEY_SPACE);
    shot(mc, 20, "sold");

    // orders
    key(mc, 20, GLFW.GLFW_KEY_3);
    shot(mc, 15, "orders");

    // the smith mends
    open(mc, 10, () -> smith);
    key(mc, 30, GLFW.GLFW_KEY_4);
    shot(mc, 15, "repair");
    key(mc, 5, GLFW.GLFW_KEY_1);
    hover(mc, 10, () -> cell(mc, indexWhere(mc, r -> r.icon().getMaxDamage() > 0)));
    shot(mc, 15, "gear_card");

    // a dear purchase asks twice: a basket of the smith's best
    for (int i = 0; i < 19; i++) {
      int nth = i;
      click(mc, 3, () -> cell(mc, nth), 0, 0);
    }
    key(mc, 8, GLFW.GLFW_KEY_SPACE);
    away(mc, 2);
    shot(mc, 8, "short");
    close(mc, 5);
    // with a full purse the same basket is asked twice
    server(mc, 10, p -> Coins.add(p, 40_000));
    open(mc, 10, () -> smith);
    for (int i = 0; i < 19; i++) {
      int nth = i;
      click(mc, 3, () -> cell(mc, nth), 0, 0);
    }
    key(mc, 8, GLFW.GLFW_KEY_SPACE);
    away(mc, 2);
    shot(mc, 8, "confirm");
    close(mc, 10);

    // what a deed pays, before it is taken: a chapter's first page, then the Journal's chapters
    server(mc, 5, p -> {
      put(p, "path", 1);
      var b = Quests.book(Quests.server(p), p);
      Quests.setFlag(b, "story_sworn");
      Journals.changed(p);
      var sc = Story.delivered().stream().filter(x -> Rewards.scene(x) > 0).findFirst().orElseThrow();
      b.seen.remove(sc.id());
      b.resume.clear();
      Story.open(p, sc);
    });
    away(mc, 30);
    shot(mc, 160, "dialogue_pays");
    close(mc, 10);
    after(20, DialogueClient::open);
    after(25, () -> {
      if (mc.screen instanceof JournalScreen j) j.select(4);
    });
    shot(mc, 30, "journal_pays");
    close(mc, 10);

    // night, the back room
    server(mc, 5, p -> cmd(p, "time set 18000"));
    open(mc, 10, () -> merchant);
    key(mc, 30, GLFW.GLFW_KEY_TAB);
    away(mc, 3);
    shot(mc, 20, "back_room");
    close(mc, 10);

    // every house's own trade, at its own counter
    server(mc, 5, p -> {
      put(p, "path", 1);
      put(p, "blevel", 90);
      Coins.add(p, 120_000);
    });
    var houses = new int[][] {{0, 3}, {1, 0}, {2, 1}, {3, 2}, {4, 4}, {5, 1}, {6, 0}, {7, 0}, {8, 0}};
    var names = new String[] {"furnisher", "hunt", "arms", "apothecary", "relics", "mines", "provisions", "seeds", "builder"};
    var keepers = new Denizen[houses.length];
    server(mc, 5, p -> {
      for (int i = 0; i < houses.length; i++) keepers[i] = spawn(p, houses[i][0], houses[i][1], 4, .5 + i * 2);
    });
    for (int i = 0; i < houses.length; i++) {
      int n = i;
      // a house serves its own pact and turns a rival away
      server(mc, 5, p -> {
        put(p, "path", Denizens.FACTIONS[houses[n][0]].clan());
        put(p, "line", 0);
      });
      open(mc, 20, () -> keepers[n]);
      away(mc, 10);
      shot(mc, 20, "house_" + names[n]);
      close(mc, 10);
    }
    // a category filter and the search box, at the narrowest window
    size(mc, 5, 854, 480, 4);
    server(mc, 5, p -> put(p, "path", 2));
    open(mc, 20, () -> keepers[8]);
    after(20, () -> {
      if (mc.screen instanceof ShopScreen s && !s.search("telh")) System.out.println("NOCTIS TRADESHOT no search box");
    });
    away(mc, 3);
    shot(mc, 15, "builder_small");
    close(mc, 10);

    // the wallet under the inventory, survival and creative, at two scales
    for (int scale : new int[] {2, 4}) {
      size(mc, 10, scale == 2 ? 854 : 1280, scale == 2 ? 480 : 960, scale);
      server(mc, 5, p -> p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL));
      after(20, () -> mc.setScreen(new net.minecraft.client.gui.screens.inventory.InventoryScreen(mc.player)));
      away(mc, 10);
      shot(mc, 20, "wallet_" + scale);
      close(mc, 10);
      server(mc, 5, p -> p.setGameMode(net.minecraft.world.level.GameType.CREATIVE));
      after(20, () -> mc.setScreen(new net.minecraft.client.gui.screens.inventory.InventoryScreen(mc.player)));
      after(10, () -> {
        if (mc.screen instanceof net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen c) {
          try {
            var m = net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen.class.getDeclaredMethod("selectTab", net.minecraft.world.item.CreativeModeTab.class);
            m.setAccessible(true);
            m.invoke(c, net.minecraft.core.registries.BuiltInRegistries.CREATIVE_MODE_TAB.getValueOrThrow(net.minecraft.world.item.CreativeModeTabs.INVENTORY));
          } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
          }
        }
      });
      away(mc, 5);
      shot(mc, 20, "wallet_creative_" + scale);
      close(mc, 10);
      server(mc, 5, p -> p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL));
    }
    size(mc, 5, 1280, 720, 3);

    // another people, another counter, English
    language(mc, 5, "en_us");
    server(mc, 30, p -> {
      cmd(p, "time set 6000");
      put(p, "path", 2);
      put(p, "line", 0);
      // the last shots follow a walk among rivals: the customer must be alive and the keeper at the counter
      p.setInvulnerable(true);
      p.setHealth(p.getMaxHealth());
      pack.setInvulnerable(true);
      pack.snapTo(p.getX(), p.getY(), p.getZ() + 3, 180, 0);
    });
    open(mc, 20, () -> pack);
    away(mc, 30);
    shot(mc, 20, "frostfang_en");
    size(mc, 5, 1280, 800, 2);
    shot(mc, 30, "large_en");
  }
}
