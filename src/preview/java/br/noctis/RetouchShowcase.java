package br.noctis;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;

/**
 * Preview scene `retouch` (never shipped): lays every structure template out in a flat creative world (run/retouch/layout.json, written by
 * tools/retouch_layout.py), labels each one, saves, keeps an untouched copy of the region files (run/retouch/pristine) and leaves the game
 * open for hand edits. tools/retouch_apply.py reads the world back after the game is closed.
 */
final class RetouchShowcase {
  private RetouchShowcase() {}

  static JsonObject layout;
  static int next, labelNext;
  static boolean done;

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = false;
    if (done) return;
    if (time == 10) {
      try {
        layout = JsonParser.parseString(Files.readString(mc.gameDirectory.toPath().resolve("retouch/layout.json"))).getAsJsonObject();
      } catch (IOException e) {
        throw new IllegalStateException("run retouch_layout.py first", e);
      }
      Showcase.run(mc, p -> {
        var l = p.level();
        var src = l.getServer().createCommandSourceStack();
        var cmd = l.getServer().getCommands();
        for (var c : new String[] {"gamerule advance_time false", "time set 6000", "difficulty peaceful", "weather clear", "setworldspawn 0 -60 -40"})
          cmd.performPrefixedCommand(src, c);
        p.setGameMode(GameType.CREATIVE);
        p.getAbilities().flying = true;
        p.onUpdateAbilities();
        var hub = layout.getAsJsonArray("hub");
        p.teleportTo(l, hub.get(0).getAsInt() + .5, hub.get(1).getAsInt(), hub.get(2).getAsInt() + .5, java.util.Set.of(), 0, 10, true);
      });
    }
    if (time < 40) return;
    var placements = layout.getAsJsonArray("placements");
    var labels = layout.getAsJsonArray("labels");
    if (next < placements.size()) {
      Showcase.run(mc, p -> {
        var l = p.level();
        var mgr = l.getStructureManager();
        for (int n = 0; n < 4 && next < placements.size(); n++, next++) {
          var o = placements.get(next).getAsJsonObject();
          var template = mgr.get(Identifier.parse(o.get("res").getAsString())).orElseThrow(() -> new IllegalStateException("missing template " + o));
          var pos = new BlockPos(o.get("x").getAsInt(), o.get("y").getAsInt(), o.get("z").getAsInt());
          var settings = new StructurePlaceSettings().setIgnoreEntities(false);
          // Flag 18: no neighbour updates, so every state stays exactly as the template wrote it.
          template.placeInWorld(l, pos, pos, settings, l.getRandom(), 18);
          // The jigsaw connectors of a tiled dungeon show as the block they turn into when the structure generates.
          for (var info : template.filterBlocks(pos, settings, Blocks.JIGSAW)) {
            var tag = info.nbt();
            if (tag == null) continue;
            var fin = tag.getStringOr("final_state", "minecraft:air");
            try {
              var state = net.minecraft.commands.arguments.blocks.BlockStateParser.parseForBlock(l.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.BLOCK), fin, false).blockState();
              l.setBlock(info.pos(), state, 18);
            } catch (Exception ex) {
              System.out.println("NOCTIS RETOUCH jigsaw state " + fin + ": " + ex.getMessage());
            }
          }
        }
      });
      if (next % 80 < 4) System.out.println("NOCTIS RETOUCH placed " + next + " of " + placements.size());
      return;
    }
    if (labelNext < labels.size()) {
      int from = labelNext;
      labelNext = labels.size();
      Showcase.run(mc, p -> {
        var l = p.level();
        var src = l.getServer().createCommandSourceStack();
        var cmd = l.getServer().getCommands();
        for (int i = from; i < labels.size(); i++) {
          var o = labels.get(i).getAsJsonObject();
          String name = o.get("label").getAsString().replace("\"", "");
          cmd.performPrefixedCommand(src, String.format(java.util.Locale.ROOT,
              "summon armor_stand %d %d %d {Invisible:1b,Marker:1b,NoGravity:1b,Tags:[\"noctis_retouch_label\"],CustomName:\"%s\",CustomNameVisible:1b}",
              o.get("x").getAsInt() - 2, o.get("y").getAsInt() + 3, o.get("z").getAsInt() - 2, name));
        }
      });
      return;
    }
    done = true;
    Showcase.run(mc, p -> {
      var server = p.level().getServer();
      server.saveEverything(false, true, true);
      try {
        var world = server.getWorldPath(net.minecraft.world.level.storage.LevelResource.ROOT);
        var to = mc.gameDirectory.toPath().resolve("retouch/pristine/region");
        Files.createDirectories(to);
        try (var files = Files.list(world.resolve("dimensions/minecraft/overworld/region"))) {
          for (var f : (Iterable<Path>) files::iterator) Files.copy(f, to.resolve(f.getFileName()), StandardCopyOption.REPLACE_EXISTING);
        }
        System.out.println("NOCTIS RETOUCH READY world=" + world.toAbsolutePath().normalize());
      } catch (IOException e) {
        System.out.println("NOCTIS RETOUCH pristine copy failed: " + e);
      }
      p.sendSystemMessage(net.minecraft.network.chat.Component.literal("Retouch world ready. Labels float at each structure; see docs/RETOUCH_MAP.md for coordinates."));
    });
  }
}
