package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;

/** Optional capture scenes, selected with -PnoctisShowcase=bosses|menus. Never shipped. */
final class Showcase {
  static ServerPlayer player(Minecraft mc) {
    return mc.getSingleplayerServer().getPlayerList().getPlayer(mc.player.getUUID());
  }

  static void run(Minecraft mc, java.util.function.Consumer<ServerPlayer> task) {
    var s = mc.getSingleplayerServer();
    s.execute(() -> task.accept(player(mc)));
  }

  static void shot(Minecraft mc, String id) {
    Screenshot.grab(mc.gameDirectory, "showcase_" + id + ".png", mc.getMainRenderTarget(), 1,
        c -> System.out.println("NOCTIS SHOT " + c));
  }

  static void tick(Minecraft mc, int time, String mode) {
    mc.options.hideGui = mode.equals("bosses");
    if (mode.equals("bosses")) bosses(mc, time);
    else if (mode.equals("menus")) menus(mc, time);
    else if (mode.equals("gehena")) gehena(mc, time);
    else if (mode.equals("fiends")) fiends(mc, time);
  }

  static void bosses(Minecraft mc, int time) {
    int n = Dread.KINDS.length;
    if (time == 20)
      run(mc, p -> {
        var l = p.level();
        l.getServer().getCommands().performPrefixedCommand(l.getServer().createCommandSourceStack(), "gamerule advance_time false");
        l.getServer().getCommands().performPrefixedCommand(l.getServer().createCommandSourceStack(), "time set 6000");
        l.getServer().getCommands().performPrefixedCommand(l.getServer().createCommandSourceStack(), "difficulty normal");
        p.setGameMode(GameType.SPECTATOR);
      });
    // One boss at a time: spawn, frame it, capture idle, force an attack, capture the tell.
    for (int k = 0; k < n; k++) {
      int start = 40 + k * 90, kind = k;
      if (time == start)
        run(mc, p -> {
          var l = p.level();
          l.getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(200)).forEach(b -> b.discard());
          var at = new BlockPos(kind * 40, -60, 0);
          var boss = Dread.spawn(l, at, kind, null);
          boss.setNoAi(true);
          boss.setYRot(-25);
          boss.yBodyRot = -25;
          boss.yHeadRot = -25;
          double dist = 3.5 + Dread.KINDS[kind].scale() * 3.2;
          p.teleportTo(l, kind * 40 + .5 + dist * .35, -59 + Dread.KINDS[kind].scale() * 1.4, dist, java.util.Set.of(), 160, 8, true);
        });
      if (time == start + 30) shot(mc, "boss_" + k + "_idle");
      if (time == start + 34)
        run(mc, p -> p.level().getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(200)).forEach(b -> {
          int[] pool = b.kindData().pools()[2];
          b.getEntityData().set(Dread.Boss.ATTACK, pool[pool.length - 1]);
        }));
      if (time == start + 34 + 22) shot(mc, "boss_" + k + "_attack");
    }
    if (time == 40 + n * 90 + 10) mc.stop();
  }

  /** Each Gehena fiend at dusk, framed from the front, then mid-strike. */
  static void fiends(Minecraft mc, int time) {
    mc.options.hideGui = true;
    int n = Fiends.KINDS.length;
    if (time == 20)
      run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        p.level().getServer().getCommands().performPrefixedCommand(src, "gamerule advance_time false");
        p.level().getServer().getCommands().performPrefixedCommand(src, "time set 13500");
        p.level().getServer().getCommands().performPrefixedCommand(src, "difficulty normal");
        p.setGameMode(GameType.SPECTATOR);
      });
    for (int k = 0; k < n; k++) {
      int start = 40 + k * 60, kind = k;
      if (time == start)
        run(mc, p -> {
          var l = p.level();
          l.getEntitiesOfClass(Fiends.Fiend.class, p.getBoundingBox().inflate(300)).forEach(f -> f.discard());
          var f = Fiends.HOLDERS.get(kind).get().create(l, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
          f.snapTo(kind * 30 + .5, -60, .5, -25, 0);
          f.setNoAi(true);
          f.yBodyRot = -25;
          f.yHeadRot = -25;
          l.addFreshEntity(f);
          p.teleportTo(l, kind * 30 + 1.6, -58.4, 3.8, java.util.Set.of(), 160, 12, true);
        });
      if (time == start + 26) shot(mc, "fiend_" + k + "_idle");
      if (time == start + 30)
        run(mc, p -> p.level().getEntitiesOfClass(Fiends.Fiend.class, p.getBoundingBox().inflate(300)).forEach(f -> f.swing(net.minecraft.world.InteractionHand.MAIN_HAND)));
      if (time == start + 34) shot(mc, "fiend_" + k + "_strike");
    }
    if (time == 40 + n * 60 + 10) mc.stop();
  }

  static final String[] BIOMES = {
    "thornlands", "weeping_grove", "sanguine_sea", "ivory_wastes", "mirror_lakes", "ember_fen",
    "obsidian_spires", "glacier_of_sorrow", "salt_of_ashes", "penitent_dunes"
  };

  /** Flies to each Gehena surface biome and photographs it from above the treeline. */
  static void gehena(Minecraft mc, int time) {
    mc.options.hideGui = true;
    for (int i = 0; i < BIOMES.length; i++) {
      int start = 20 + i * 140, b = i;
      if (time == start)
        run(mc, p -> {
          var srv = p.level().getServer();
          var l = srv.getLevel(Gehena.KEY);
          p.setGameMode(GameType.SPECTATOR);
          var found = l.findClosestBiome3d(h -> h.unwrapKey().map(k -> k.identifier().getPath().equals(BIOMES[b])).orElse(false), new BlockPos(b * 900, 80, 0), 6400, 32, 64);
          if (found == null) {
            System.out.println("NOCTIS BIOME MISSING " + BIOMES[b]);
            return;
          }
          var at = found.getFirst();
          l.getChunk(at.getX() >> 4, at.getZ() >> 4);
          int y = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, at.getX(), at.getZ());
          System.out.println("NOCTIS BIOME " + BIOMES[b] + " at " + at.getX() + " " + y + " " + at.getZ());
          p.teleportTo(l, at.getX() + .5, y + 14, at.getZ() + .5, java.util.Set.of(), 35, 28, true);
        });
      if (time == start + 120) shot(mc, "gehena_" + BIOMES[b]);
    }
    if (time == 20 + BIOMES.length * 140 + 10) mc.stop();
  }

  static void menus(Minecraft mc, int time) {
    for (int line = 0; line < Bloodline.LINES.length; line++) {
      int start = 30 + line * 24, l = line;
      if (time == start)
        run(mc, p -> {
          put(p, "path", Bloodline.pact(l));
          put(p, "line", l + 1);
          put(p, "xp", 63);
          put(p, "trials", 1);
          put(p, "wins", 7);
          put(p, "tree", 0xF4F);
          put(p, "power", 90);
          menu(p);
        });
      if (time == start + 14) shot(mc, "menu_" + Bloodline.LINES[l].id());
    }
    int c = 30 + Bloodline.LINES.length * 24;
    for (int clan = 1; clan <= 3; clan++) {
      int at = c + (clan - 1) * 20, k = clan;
      if (time == at) {
        mc.setScreen(null);
        CodexScreen.open(k);
      }
      if (time == at + 4 && mc.screen instanceof CodexScreen s) {
        s.chapter = 2;
        s.entry = 1;
      }
      if (time == at + 10) shot(mc, "codex" + k);
    }
    int w = c + 70;
    if (time == w) {
      mc.setScreen(null);
      run(mc, p -> {
        put(p, "path", 1);
        put(p, "line", 3);
        Web.gainXp(p, 30000);
        for (int n = 1; n < 40; n++) Web.take(p, n);
        Arts.equip(p, 0, Arts.index("blood_rapier"));
        Arts.equip(p, 1, Arts.index("hemorrhage_lance"));
        Arts.sync(p);
      });
    }
    if (time == w + 10) mc.setScreen(new WebScreen());
    if (time == w + 20) shot(mc, "web");
    if (time == w + 24) mc.setScreen(new ArtScreen(1));
    if (time == w + 34) shot(mc, "arts");
    if(time==w+38){var map=new WebScreen();mc.setScreen(map);map.fitMap();}
    if(time==w+46)shot(mc,"overview");
    if(time==w+50 && mc.screen instanceof WebScreen map)map.zoom=.65;
    if(time==w+56)shot(mc,"midzoom");
    if(time==w+60 && mc.screen instanceof WebScreen map)map.zoom=2.2;
    if(time==w+66)shot(mc,"closeup");
    if(time==w+72)mc.stop();
  }
}
