package br.noctis;

import static br.noctis.Noctis.*;

import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.GameType;

/**
 * The Atlas on screen (docs/ATLAS.md): -PnoctisShowcase=atlas. The compass with three followed quests, a tracked Nemesis and places, and the
 * Discovered line; the world map (part 4) and the Journal. The client state is staged here (the server side is covered by AtlasTest); options.txt
 * decides the language. Shots: run/screenshots/showcase_atlas_*.png. Never shipped.
 */
final class AtlasShowcase {
  static final String Q1 = "11111111-1111-1111-1111-111111111111", Q2 = "22222222-2222-2222-2222-222222222222", Q3 = "33333333-3333-3333-3333-333333333333";

  static void view(Minecraft mc, double x, double y, double z, float yaw, float pitch) {
    Showcase.run(mc, p -> p.teleportTo(p.level(), x, y, z, java.util.Set.of(), yaw, pitch, true));
  }

  static AtlasNet.State staged(int ox, int oz) {
    var pts =
        List.of(
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_QUEST, Atlas.OVERWORLD, ox + 40, -60, oz + 190, 0xffffd86a, 0, 0, -1, 0, Q1, Component.literal("Hunt"), Component.empty()),
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_AREA, Atlas.OVERWORLD, ox - 160, -60, oz + 90, 0xff8ac0ff, 40, 0, -1, 2, Q2, Component.literal("Supply"), Component.empty()),
            new Waypoints.Point(Waypoints.Type.QUEST, Atlas.I_QUEST, Atlas.OVERWORLD, ox + 400, -60, oz - 80, 0xffff9a6a, 0, 0, -1, 3, Q3, Component.literal("Relic"), Component.empty()),
            new Waypoints.Point(Waypoints.Type.NEMESIS, Atlas.I_NEMESIS, Atlas.OVERWORLD, ox + 90, -60, oz + 60, 0xffe0354f, 120, 2, 0, 0, "n1", Component.literal("Vael"), Component.empty()),
            new Waypoints.Point(Waypoints.Type.DEATH, Atlas.I_DEATH, Atlas.OVERWORLD, ox - 30, -60, oz - 140, 0, 0, 0, -1, 0, "", Component.literal("Where you fell"), Component.empty()));
    return new AtlasNet.State(List.of(Q1, Q2, Q3), List.of(), "n1", pts);
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = false;
    if (time == 15)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.CREATIVE);
        put(p, "path", 1);
        put(p, "line", 1);
        put(p, "blevel", 17);
        p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 15, 4, true);
      });
    if (time == 30) {
      int ox = (int) mc.player.getX(), oz = (int) mc.player.getZ();
      AtlasClient.state = staged(ox, oz);
      AtlasClient.siteKeys =
          new long[] {Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "vesper_town"), ox + 120, oz + 40), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "blood_cathedral"), ox - 90, oz + 260), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "moonhowl_circle"), ox + 300, oz - 20), Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "hunter_village"), ox - 400, oz - 100)};
      AtlasClient.siteOwner = new byte[] {1, 1, 2, 4};
      AtlasClient.version++;
    }
    if (time == 60) Showcase.shot(mc, "atlas_compass_a");
    if (time == 62) view(mc, .5, -60, .5, -50, 4);
    if (time == 80) Showcase.shot(mc, "atlas_compass_b");
    if (time == 82) view(mc, .5, -60, .5, 150, 4);
    if (time == 100) Showcase.shot(mc, "atlas_compass_c");
    if (time == 102) {
      view(mc, .5, -60, .5, 10, 4);
      AtlasClient.foundKey = Atlas.pack(Atlas.OVERWORLD, Atlas.type("noctis", "vesper_town"), 120, 40);
      AtlasClient.foundOwner = 1;
      AtlasClient.foundAt = mc.level.getGameTime();
    }
    if (time == 130) Showcase.shot(mc, "atlas_discovered");
    if (time == 140) mc.stop();
  }
}
