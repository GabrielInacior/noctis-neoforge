package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * Preview-only server command (never shipped; the jar excludes Preview*): {@code /waterprobe <structure> <x> <z>} loads the chunks of the structure start
 * at x,z (run {@code forceload add} round it first so the water ticks), then compares the world with the placed templates: how many cells the templates
 * write as air now hold water (source and flowing), which waterlogged blocks the structure's own blocks became, and where water touches template air.
 * Used for docs/INTERIORS_STRUCTURES.md "Water in the rooms" (tools/waterproof.py); the numbers go to the log line {@code WATERPROBE} and the reply.
 */
@EventBusSubscriber(modid = "noctis")
public final class PreviewWaterProbe {
  @SubscribeEvent
  public static void reg(RegisterCommandsEvent e) {
    e.getDispatcher().register(literal("waterprobe")
      .then(argument("id", StringArgumentType.word()).then(argument("x", IntegerArgumentType.integer()).then(argument("z", IntegerArgumentType.integer()).executes(c -> {
        try { return run(c.getSource(), StringArgumentType.getString(c, "id"), IntegerArgumentType.getInteger(c, "x"), IntegerArgumentType.getInteger(c, "z")); }
        catch (Throwable t) { t.printStackTrace(); c.getSource().sendFailure(Component.literal(String.valueOf(t))); return 0; }
      })))));
  }

  static int run(net.minecraft.commands.CommandSourceStack src, String id, int x, int z) throws Exception {
    var level = src.getLevel();
    var reg = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    var chunk = level.getChunk(x >> 4, z >> 4, ChunkStatus.STRUCTURE_STARTS);
    var out = new StringBuilder();
    for (var en : chunk.getAllStarts().entrySet()) {
      var key = reg.getKey(en.getKey());
      if (key == null || !key.getPath().equals(id)) continue;
      var st = en.getValue();
      if (!st.isValid()) continue;
      var bb = st.getBoundingBox();
      out.append("START ").append(key).append(" box ").append(bb).append("\n");
      for (int cx = bb.minX() >> 4; cx <= bb.maxX() >> 4; cx++) for (int cz = bb.minZ() >> 4; cz <= bb.maxZ() >> 4; cz++) level.getChunk(cx, cz, ChunkStatus.FULL);
      var sm = level.getServer().getStructureManager();
      long tA = 0, wA = 0, wAsrc = 0, wAflow = 0, tTot = 0, wTotal = 0, wSrcTotal = 0, wInTemplateSolid = 0, wUnwritten = 0;
      Map<String, Integer> sample = new LinkedHashMap<>();
      var mp = new BlockPos.MutableBlockPos();
      TreeMap<Integer,Integer> yh = new TreeMap<>(); Map<String,Integer> bn = new TreeMap<>(); long adj = 0; List<String> adjS = new ArrayList<>(); Set<Long> airSet = new HashSet<>();
      Set<Long> written = new HashSet<>();
      List<long[]> airCells = new ArrayList<>();
      for (var piece : st.getPieces()) {
        if (!(piece instanceof PoolElementStructurePiece pe)) continue;
        String s = pe.getElement().toString();
        String name = s.substring(s.indexOf("Left[") + 5, s.indexOf("]"));
        var tpl = sm.get(Identifier.parse(name)).orElseThrow();
        var settings = new StructurePlaceSettings().setRotation(pe.getRotation()).setMirror(Mirror.NONE).setRotationPivot(BlockPos.ZERO);
        var origin = pe.getPosition();
        
        for (var blk : List.of(Blocks.AIR, Blocks.CAVE_AIR)) {
          for (var info : tpl.filterBlocks(origin, settings, blk)) {
            tA++;
            long k = info.pos().asLong();
            written.add(k); airSet.add(k);
            var fs = level.getFluidState(info.pos());
            if (fs.is(FluidTags.WATER)) {
              wA++;
              if (fs.isSource()) wAsrc++; else wAflow++;
              if (sample.size() < 400) sample.put(info.pos().toShortString(), fs.getAmount());
            }
          }
        }
        // written non-air cells with water (waterlogged or water blocks)
        for (var info : tpl.filterBlocks(origin, settings, Blocks.WATER)) {
          tTot++;
          written.add(info.pos().asLong());
        }
      }
      for (int xx = bb.minX(); xx <= bb.maxX(); xx++) for (int yy = bb.minY(); yy <= bb.maxY(); yy++) for (int zz = bb.minZ(); zz <= bb.maxZ(); zz++) {
        mp.set(xx, yy, zz);
        var fs = level.getFluidState(mp);
        if (!fs.is(FluidTags.WATER)) continue;
        wTotal++;
        if (fs.isSource()) wSrcTotal++;
        if (!written.contains(mp.asLong())) wUnwritten++;
        yh.merge(yy, 1, Integer::sum);
        { var bs = level.getBlockState(mp); String nm = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(bs.getBlock()).getPath(); bn.merge(nm + (written.contains(mp.asLong()) ? "" : "*"), 1, Integer::sum); }
        if (!airSet.contains(mp.asLong())) {
          for (var d : net.minecraft.core.Direction.values()) {
            if (airSet.contains(mp.relative(d).asLong())) { adj++; if (adjS.size() < 60) adjS.add(xx + "," + yy + "," + zz + (fs.isSource() ? "S" : "F") + d.getName()); break; }
          }
        }
      }
      out.append("template air cells ").append(tA).append(" of which with water now ").append(wA).append(" (source ").append(wAsrc).append(", flowing ").append(wAflow).append(")\n");
      out.append("template water-block cells ").append(tTot).append("\n");
      out.append("water in box ").append(wTotal).append(" sources ").append(wSrcTotal).append(" in cells not written as air/water ").append(wUnwritten).append("\n");
      out.append("water by y ").append(yh).append("\nwater cells (not in air) adjacent to template air ").append(adj).append(" ").append(adjS).append("\n");
      { var bl = new ArrayList<>(bn.entrySet()); bl.sort((a, b) -> b.getValue() - a.getValue()); out.append("blocks that hold water (* = cell not written by template air/water) ").append(bl.subList(0, Math.min(25, bl.size()))).append("\n"); }
      out.append("sample water-in-air cells (level) ").append(sample).append("\n");
      break;
    }
    String o = out.length() == 0 ? "no start of " + id + " in chunk" : out.toString();
    System.out.println("WATERPROBE " + o);
    final String o2 = o;
    src.sendSuccess(() -> Component.literal(o2.replace("\n", " | ")), false);
    return 1;
  }
}
