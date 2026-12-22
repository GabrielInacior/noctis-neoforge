package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.server.level.ServerPlayer;

/**
 * Photographs an attack on a town in a real client (docs/FACTION_AI.md section 15): the ultimatum with its choices, the
 * assault, the battle report with the occupier's banner, the report in Portuguese and the prisoners at the raiders' home.
 * -PnoctisShowcase=raids in a flat world. Every shot is run/screenshots/showcase_raids_*.png. Never shipped.
 */
final class RaidShowcase {
  private record Step(int delay, Runnable run) {}

  private static final List<Step> STEPS = new ArrayList<>();
  private static int at = 0, idle = 0;
  private static boolean built;
  private static Realm.Siege siege;
  private static WorldBrain.Settlement town, home;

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
    // a new character is greeted by the story: close whatever is open before the picture
    after(Math.max(1, wait - 6), () -> {
      mc.setScreen(null);
      mc.getToastManager().clear();
    });
    after(6, () -> Showcase.shot(mc, "raids_" + id));
  }

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack().withSuppressedOutput(), c);
  }

  private static void clearChat(Minecraft mc, int wait) {
    after(wait, () -> mc.gui.getChat().clearMessages(true));
  }

  private static void language(Minecraft mc, int wait, String code) {
    after(wait, () -> {
      mc.getLanguageManager().setSelected(code);
      mc.options.languageCode = code;
      mc.reloadResourcePacks();
    });
  }

  private static void build(Minecraft mc) {
    server(mc, 1, p -> {
      cmd(p, "gamerule advance_time false");
      cmd(p, "gamerule spawn_mobs false");
      cmd(p, "time set 6000");
      cmd(p, "weather clear");
      cmd(p, "difficulty normal");
      cmd(p, "kill @e[type=!player]");
      p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
      p.teleportTo(p.level(), .5, -60, -20.5, java.util.Set.of(), 0, 10, true);
      for (int[] h : new int[][] {{-14, 4}, {9, 4}, {-12, 16}, {8, 17}})
        cmd(p, "fill " + h[0] + " -60 " + h[1] + " " + (h[0] + 5) + " -56 " + (h[1] + 4) + " minecraft:spruce_planks hollow");
      var s = p.level().getServer();
      var b = WorldBrain.get(s);
      var r = Realm.book(s);
      b.reset();
      r.reset();
      r.seeded = true;
      var dim = p.level().dimension().identifier();
      town = b.settle(2, dim, "dawn_bastion", 0, -60, 10, 30, 2, 0);
      b.settle(2, dim, "dawn_chapel", 0, -60, 900, 30, 2, 0);
      b.settle(2, dim, "hunter_village", 0, -60, -900, 30, 2, 0);
      home = b.settle(0, dim, "vesper_manor", 300, -60, 10, 40, 3, 0);
      town.garrison = 30;
      home.garrison = 60;
      var war = new Realm.War();
      war.a = 0;
      war.b = 2;
      war.goal = Realm.CLAIM;
      war.start = p.level().getGameTime();
      r.wars.add(war);
      Diplomacy.invalidate();
      Assaults.override = true;
      Assaults.graceOverride = 0;
    });
    clearChat(mc, 120);
    server(mc, 5, p -> {
      var s = p.level().getServer();
      var r = Realm.book(s);
      var b = WorldBrain.get(s);
      siege = Assaults.open(s, r, b, r.wars.getFirst(), home, town, 260, Diplomacy.strength(b, 2), p.level().getGameTime());
      System.out.println("NOCTIS RAIDS siege " + Assaults.code(siege));
    });
    shot(mc, 20, "ultimatum_en");
    server(mc, 5, p -> {
      var s = p.level().getServer();
      Assaults.side(p, Assaults.code(siege), Assaults.DEFEND);
      siege.phase = Realm.INVEST;
      Assaults.start((net.minecraft.server.level.ServerLevel) p.level(), Realm.book(s), WorldBrain.get(s), siege, town, p.level().getGameTime());
    });
    clearChat(mc, 2);
    server(mc, 2, p -> p.teleportTo(p.level(), town.x - 8.5, -59, town.z + .5, java.util.Set.of(), -90, 6, true));
    shot(mc, 50, "assault_en");
    clearChat(mc, 2);
    server(mc, 5, p -> {
      var s = p.level().getServer();
      var l = (net.minecraft.server.level.ServerLevel) p.level();
      var r = Realm.book(s);
      var b = WorldBrain.get(s);
      Assaults.cleanup(l, siege);
      Assaults.settle(r, b, siege, r.wars.getFirst(), town, Assaults.Tier.SACKED, l.getGameTime());
      p.teleportTo(p.level(), town.x + .5, -60, town.z - 14.5, java.util.Set.of(), 0, 8, true);
    });
    shot(mc, 150, "report_en");
    language(mc, 5, "pt_br");
    server(mc, 100, p -> {
      var r = Realm.book(p.level().getServer());
      var news = r.scars.getFirst();
      var n = new Assaults.News(p.getUUID(), town.id, town.site, 0, 2, news.tier, Assaults.WAR, news.dead, news.prisoners.size(), Assaults.DEFEND, 0, 3, true, 14, 5);
      for (var line : Assaults.lines(n)) Noctis.say(p, line);
    });
    shot(mc, 20, "report_pt");
    clearChat(mc, 5);
    language(mc, 5, "en_us");
    server(mc, 100, p -> p.teleportTo(p.level(), home.x + .5, -60, home.z - 9.5, java.util.Set.of(), 0, 8, true));
    shot(mc, 160, "prisoners_en");
    after(5, () -> mc.stop());
  }
}
