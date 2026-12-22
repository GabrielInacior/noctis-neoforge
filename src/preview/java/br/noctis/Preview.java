package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.client.*;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.world.level.*;
import net.minecraft.world.level.levelgen.*;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;

@EventBusSubscriber(modid = "noctis", value = Dist.CLIENT)
public final class Preview {
  static boolean opened;
  static int time;
  static Minecraft mc;

  static void shot(String id) {
    Screenshot.grab(
        mc.gameDirectory,
        id + ".png",
        mc.getMainRenderTarget(),
        1,
        c -> System.out.println("NOCTIS SHOT " + c));
  }

  static void server(int f, int mode) {
    var s = mc.getSingleplayerServer();
    var id = mc.player.getUUID();
    s.execute(
        () -> {
          var p = s.getPlayerList().getPlayer(id);
          put(p, "path", f);
          put(p, "power", 94);
          put(p, "xp", 63);
          put(p, "tree", 0xF4F);
          if (mode == 1) menu(p);
          else if (mode == 2) Ledger.wheel(p);
          else {
            data(p).remove("cool");
            transform(p);
          }
        });
  }

  static void place(int i) {
    var s = mc.getSingleplayerServer();
    var id = mc.player.getUUID();
    s.execute(
        () -> {
          var p = s.getPlayerList().getPlayer(id);
          var l = p.level();
          String site =
              new String[] {"blood_cathedral", "vesper_city", "hunter_village", "fang_hold"}[i];
          var a =
              l.getStructureManager()
                  .get(net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", site))
                  .orElseThrow();
          int n = a.getSize().getX() / 2;
          int x = i * 100;
          var pos = new net.minecraft.core.BlockPos(x - n, -60, 0);
          a.placeInWorld(
              l,
              pos,
              pos,
              new net.minecraft.world.level.levelgen.structure.templatesystem
                      .StructurePlaceSettings()
                  .setIgnoreEntities(false),
              l.getRandom(),
              2);
          p.setGameMode(GameType.CREATIVE);
          p.getAbilities().flying = true;
          p.onUpdateAbilities();
          p.teleportTo(l, x + 0.5, -59, -8, java.util.Set.of(), 180, 0, true);
        });
  }

  static void view(double x, double y, double z, float yaw, float pitch) {
    var s = mc.getSingleplayerServer();
    var id = mc.player.getUUID();
    s.execute(
        () -> {
          var p = s.getPlayerList().getPlayer(id);
          p.getAbilities().flying = true;
          p.onUpdateAbilities();
          p.teleportTo(p.level(), x, y, z, java.util.Set.of(), yaw, pitch, true);
        });
  }

  @SubscribeEvent
  public static void tick(ClientTickEvent.Post e) {
    mc = Minecraft.getInstance();
    if (mc.getOverlay() != null) return;
    if ("title".equals(System.getProperty("noctis.showcase"))) { // stays on the title screen: no world
      if (time > 0 || mc.screen instanceof TitleScreen) {
        time++;
        TitleShowcase.tick(mc);
      }
      return;
    }
    if (!opened && mc.screen instanceof TitleScreen) {
      opened = true;
      mc.options.pauseOnLostFocus = false;
      mc.createWorldOpenFlows()
          .createFreshLevel(
              System.getProperty("noctis.world", "Noctis_" + System.currentTimeMillis()),
              new LevelSettings(
                  "Preview",
                  GameType.CREATIVE,
                  LevelSettings.DifficultySettings.DEFAULT,
                  true,
                  WorldDataConfiguration.DEFAULT),
              new WorldOptions(Long.getLong("noctis.seed", System.getenv("NOCTIS_SEED") == null ? 26012026L : Long.parseLong(System.getenv("NOCTIS_SEED"))), Boolean.getBoolean("noctis.natural"), false),
              Boolean.getBoolean("noctis.normal") ? WorldPresets::createNormalWorldDimensions : WorldPresets::createFlatWorldDimensions,
              mc.screen);
    }
    if (!opened || mc.player == null || mc.level == null) return;
    if (time == 0 && mc.screen != null) return;
    time++;
    String showcase = System.getProperty("noctis.showcase", "");
    if (!showcase.isEmpty()) {
      Showcase.tick(mc, time, showcase);
      return;
    }
    if (Boolean.getBoolean("noctis.natural")) {
      if (time == 15) {
        var srv = mc.getSingleplayerServer();
        var id = mc.player.getUUID();
        srv.execute(
            () -> {
              var player = srv.getPlayerList().getPlayer(id);
              var realm = srv.getLevel(REALM);
              var registry =
                  realm
                      .registryAccess()
                      .lookupOrThrow(net.minecraft.core.registries.Registries.STRUCTURE);
              for (String name :
                  new String[] {
                    "blood_cathedral",
                    "vesper_city",
                    "hunter_village",
                    "fang_hold",
                    "capela",
                    "circulo",
                    "scarlet_belfry",
                    "ember_bastion",
                    "winter_lodge"
                  }) {
                var key =
                    net.minecraft.resources.ResourceKey.create(
                        net.minecraft.core.registries.Registries.STRUCTURE,
                        net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", name));
                var near =
                    realm
                        .getChunkSource()
                        .getGenerator()
                        .findNearestMapStructure(
                            realm,
                            net.minecraft.core.HolderSet.direct(registry.getOrThrow(key)),
                            net.minecraft.core.BlockPos.ZERO,
                            10,
                            false);
                System.out.println("NOCTIS GENERATED " + name + " " + near);
                if (near == null) continue;
                if (name.equals("blood_cathedral")) {
                  var loc = near.getFirst();
                  realm.getChunkAt(loc);

                  var start =
                      realm
                          .structureManager()
                          .startsForStructure(
                              net.minecraft.core.SectionPos.of(loc),
                              registry.getOrThrow(key).value());
                  if (start.isEmpty()) {
                    System.out.println("NOCTIS missing start " + loc);
                    continue;
                  }
                  var box = start.getFirst().getBoundingBox();
                  System.out.println("NOCTIS BOUNDS " + box);
                  var center = box.getCenter();
                  realm.getChunkAt(center);
                  System.out.println(
                      "NOCTIS FLOOR "
                          + realm.getBlockState(
                              new net.minecraft.core.BlockPos(
                                  center.getX(), box.minY() + 12, center.getZ())));
                  player.getAbilities().flying = true;
                  player.onUpdateAbilities();
                  player.teleportTo(
                      realm,
                      center.getX() - 36,
                      box.minY() + 43,
                      center.getZ() - 57,
                      java.util.Set.of(),
                      -31,
                      19,
                      true);
                }
              }
            });
        mc.options.hideGui = true;
        mc.options.fov().set(65);
      }
      if (time == 255) shot("natural");
      if (time == 266) view(91, 107, -21, 35, 21);
      if (time == 310) shot("trees");
      for (int f = 1; f <= 3; f++) {
        int t = time - 320 - (f - 1) * 45;
        if (t == 0) {
          int path = f;
          mc.options.hideGui = false;
          var srv = mc.getSingleplayerServer();
          var id = mc.player.getUUID();
          srv.execute(
              () -> {
                var p = srv.getPlayerList().getPlayer(id);
                p.setGameMode(GameType.SURVIVAL);
                p.getAbilities().mayfly = true;
                p.getAbilities().flying = true;
                p.onUpdateAbilities();
                put(p, "path", path);
                put(p, "xp", 37);
                put(p, "power", 87);
                put(p, "tree", 261);
              });
        }
        if (t == 39) shot("hud" + f);
      }
      if (time == 464) {
        mc.options.hideGui = true;
        var srv = mc.getSingleplayerServer();
        var id = mc.player.getUUID();
        srv.execute(
            () -> {
              var p = srv.getPlayerList().getPlayer(id);
              p.setGameMode(GameType.CREATIVE);
              p.getAbilities().flying = true;
              p.onUpdateAbilities();
              var l = srv.getLevel(Gehena.KEY);
              for (String name : new String[] {"thorn_court", "ivory_keep", "cinder_palace"}) {
                var key =
                    net.minecraft.resources.ResourceKey.create(
                        net.minecraft.core.registries.Registries.STRUCTURE,
                        net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", name));
                var near =
                    l.getChunkSource()
                        .getGenerator()
                        .findNearestMapStructure(
                            l,
                            net.minecraft.core.HolderSet.direct(
                                l.registryAccess()
                                    .lookupOrThrow(
                                        net.minecraft.core.registries.Registries.STRUCTURE)
                                    .getOrThrow(key)),
                            net.minecraft.core.BlockPos.ZERO,
                            12,
                            false);
                System.out.println("NOCTIS GEHENA " + name + " " + near);
                if (near != null && name.equals("thorn_court")) {
                  var loc = near.getFirst();
                  l.getChunkAt(loc);
                  var start =
                      l.structureManager()
                          .startsForStructure(
                              net.minecraft.core.SectionPos.of(loc),
                              l.registryAccess()
                                  .lookupOrThrow(net.minecraft.core.registries.Registries.STRUCTURE)
                                  .getOrThrow(key)
                                  .value());
                  if (start.isEmpty()) continue;
                  var box = start.getFirst().getBoundingBox();
                  var c = box.getCenter();
                  p.teleportTo(
                      l,
                      c.getX() - 40,
                      box.minY() + 52,
                      c.getZ() - 56,
                      java.util.Set.of(),
                      -34,
                      25,
                      true);
                }
              }
            });
      }
      if (time == 685) shot("gehena");
      if (time == 710) mc.stop();
      return;
    }
    if (time == 10) {
      place(0);
      mc.options.setCameraType(CameraType.THIRD_PERSON_FRONT);
      mc.options.fov().set(42);
      mc.options.hideGui = true;
    }
    for (int f = 1; f <= 3; f++) {
      int t = time - 90 - (f - 1) * 115;
      if (t == 0) server(f, 0);
      if (t == 38) shot("form" + f);
      if (t == 48) server(f, 1);
      if (t == 63) shot("tree" + f);
      if (t == 65 && mc.screen instanceof Grimoire b) {
        b.page = 2;
        b.selected = 8;
      }
      if (t == 79) shot("arts" + f);
      if (t == 82) server(f, 2);
      if (t == 97) shot("wheel" + f);
      if (t == 103) {
        mc.setScreen(null);
        mc.options.hideGui = true;
      }
    }
    if (time == 424) server(3, 1);
    if (time == 430 && mc.screen instanceof Grimoire g) {
      g.page = 4;
      g.lands = true;
      g.chapterIndex = 5;
    }
    if (time == 436) shot("journey");
    if (time == 439) mc.setScreen(null);
    if (time == 440) {
      var s = mc.getSingleplayerServer();
      var id = mc.player.getUUID();
      s.execute(
          () -> {
            var p = s.getPlayerList().getPlayer(id);
            data(p).remove("end");
            put(p, "path", 0);
            scale(p, 0);
            Ledger.form(p);
          });
      mc.options.setCameraType(CameraType.FIRST_PERSON);
      mc.options.fov().set(60);
      view(-26, -38, -42, -22, -3);
    }
    if (time == 485) shot("cathedral");
    if (time == 492) view(.5, -57, 9, 0, -19);
    if (time == 537) shot("nave");
    for (int i = 1; i <= 3; i++) {
      int t = time - 550 - (i - 1) * 110;
      if (t == 0) place(i);
      if (t == 38) view(i * 100 - 32, -27, -35, -24, 23);
      if (t == 94) shot("town" + i);
    }
    if (time == 890) {
      mc.options.hideGui = false;
      var inv =
          new net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen(
              mc.player, mc.level.enabledFeatures(), false);
      mc.setScreen(inv);
      var tab =
          net.minecraft.core.registries.BuiltInRegistries.CREATIVE_MODE_TAB.getValue(
              net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", "grimoire"));
      System.out.println(
          "NOCTIS TAB "
              + tab.getDisplayItems().size()
              + " / "
              + (Foundry.items.size() + relics.size()));
      if (tab.getDisplayItems().size() != Foundry.items.size() + relics.size())
        throw new IllegalStateException("Creative tab incomplete");
      try {
        var choose =
            inv.getClass()
                .getDeclaredMethod("selectTab", net.minecraft.world.item.CreativeModeTab.class);
        choose.setAccessible(true);
        choose.invoke(inv, tab);
      } catch (ReflectiveOperationException ex) {
        throw new RuntimeException(ex);
      }
    }
    if (time == 910) shot("creative");
    if (time == 925) mc.stop();
  }
}
