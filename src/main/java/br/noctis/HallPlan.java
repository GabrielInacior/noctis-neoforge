package br.noctis;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.phys.Vec3;

/**
 * What tools/hall_build.py wrote about the Hall of Oaths (data/noctis/hall/plan.json): the templates to place, where a visitor
 * lands, and for each oath its domain: altar, manifestation, particles, sounds, residents and reactions. Positions in the file
 * are relative to the Hall's centre with y counted from its floor; everything here is already in world coordinates.
 */
final class HallPlan {
  private HallPlan() {}

  record Piece(String id, BlockPos at) {}

  /** A particle source: {@code particle} is an id, "dust:rrggbb[:size]" or "orbit:...:radius"; also a sound when {@code sound} is set. */
  record Emitter(Vec3 at, String particle, int count, Vec3 spread, double speed, int every, String sound, float volume, float pitch) {}

  record Resident(Vec3 at, String rig, String kind, float scale, double radius, float yaw, Vec3 centre) {}

  record Domain(int line, int[] bounds, BlockPos door, BlockPos altar, BlockPos front, Vec3 manifest, float manifestYaw, List<Emitter> emitters, List<Emitter> sounds,
      List<Resident> residents, List<Emitter> approach, List<Emitter> swear) {
    boolean within(double x, double z, double margin) {
      return x >= bounds[0] - margin && x <= bounds[2] + 1 + margin && z >= bounds[1] - margin && z <= bounds[3] + 1 + margin;
    }
  }

  record Lectern(BlockPos pos, String book) {}

  record Plan(List<Piece> pieces, BlockPos spawn, BlockPos returnStone, Map<Integer, Domain> domains, List<Lectern> lecterns,
      Map<Integer, Vec3> sockets, List<Emitter> emitters, List<Emitter> sounds) {}

  private static Plan cached;

  static Plan get(MinecraftServer server) {
    if (cached == null) {
      var id = Identifier.fromNamespaceAndPath("noctis", "hall/plan.json");
      try (var in = server.getResourceManager().getResourceOrThrow(id).openAsReader()) {
        cached = read(JsonParser.parseReader(in).getAsJsonObject());
      } catch (IOException e) {
        throw new IllegalStateException("The Hall of Oaths has no plan", e);
      }
    }
    return cached;
  }

  static int line(String id) {
    for (int i = 0; i < Bloodline.LINES.length; i++) if (Bloodline.LINES[i].id().equals(id)) return i;
    return -1;
  }

  private static BlockPos pos(JsonArray a) {
    return new BlockPos(a.get(0).getAsInt(), Hall.FLOOR + a.get(1).getAsInt(), a.get(2).getAsInt());
  }

  /** The middle of a cell. */
  private static Vec3 centre(JsonArray a) {
    return new Vec3(a.get(0).getAsDouble() + .5, Hall.FLOOR + a.get(1).getAsDouble() + .5, a.get(2).getAsDouble() + .5);
  }

  private static Vec3 feet(JsonArray a) {
    return new Vec3(a.get(0).getAsInt() + .5, Hall.FLOOR + a.get(1).getAsInt(), a.get(2).getAsInt() + .5);
  }

  private static List<Emitter> emitters(JsonArray list) {
    var out = new ArrayList<Emitter>();
    for (var e : list) {
      var o = e.getAsJsonObject();
      var d = o.has("d") ? o.getAsJsonArray("d") : null;
      out.add(new Emitter(centre(o.getAsJsonArray("at")), o.has("p") && o.get("p").isJsonPrimitive() && o.get("p").getAsJsonPrimitive().isString() ? o.get("p").getAsString() : "",
          o.has("n") ? o.get("n").getAsInt() : 0, d == null ? Vec3.ZERO : new Vec3(d.get(0).getAsDouble(), d.get(1).getAsDouble(), d.get(2).getAsDouble()),
          o.has("s") ? o.get("s").getAsDouble() : 0, o.has("t") ? o.get("t").getAsInt() : 0, o.has("id") ? o.get("id").getAsString() : "",
          o.has("v") ? o.get("v").getAsFloat() : 1, o.has("pi") ? o.get("pi").getAsFloat() : o.has("p") && o.get("p").getAsJsonPrimitive().isNumber() ? o.get("p").getAsFloat() : 1));
    }
    return out;
  }

  private static Plan read(JsonObject root) {
    var pieces = new ArrayList<Piece>();
    for (var e : root.getAsJsonArray("pieces")) {
      var o = e.getAsJsonObject();
      pieces.add(new Piece(o.get("id").getAsString(), pos(o.getAsJsonArray("at"))));
    }
    var domains = new LinkedHashMap<Integer, Domain>();
    for (var entry : root.getAsJsonObject("domains").entrySet()) {
      int line = line(entry.getKey());
      var o = entry.getValue().getAsJsonObject();
      var residents = new ArrayList<Resident>();
      for (var e : o.getAsJsonArray("dwellers")) {
        var r = e.getAsJsonObject();
        var c = r.getAsJsonArray("c");
        residents.add(new Resident(feet(r.getAsJsonArray("at")), r.get("rig").getAsString(), r.get("kind").getAsString(), r.get("scale").getAsFloat(), r.get("r").getAsDouble(),
            r.get("yaw").getAsFloat(), c == null ? null : new Vec3(c.get(0).getAsInt() + .5, 0, c.get(1).getAsInt() + .5)));
      }
      var b = o.getAsJsonArray("bounds");
      var front = o.getAsJsonArray("front");
      domains.put(line, new Domain(line, new int[] {b.get(0).getAsInt(), b.get(1).getAsInt(), b.get(2).getAsInt(), b.get(3).getAsInt()}, pos(o.getAsJsonArray("door")), pos(o.getAsJsonArray("altar")),
          new BlockPos(front.get(0).getAsInt(), 0, front.get(1).getAsInt()), feet(o.getAsJsonArray("manifest")), o.get("manifestYaw").getAsFloat(),
          emitters(o.getAsJsonArray("emitters")), emitters(o.getAsJsonArray("sounds")), residents, emitters(o.getAsJsonArray("approach")), emitters(o.getAsJsonArray("swear"))));
    }
    var lecterns = new ArrayList<Lectern>();
    for (var e : root.getAsJsonArray("lecterns")) {
      var o = e.getAsJsonObject();
      lecterns.add(new Lectern(pos(o.getAsJsonArray("pos")), o.get("book").getAsString()));
    }
    var sockets = new LinkedHashMap<Integer, Vec3>();
    for (var entry : root.getAsJsonObject("sockets").entrySet()) {
      var a = entry.getValue().getAsJsonArray();
      sockets.put(line(entry.getKey()), new Vec3(a.get(0).getAsDouble() + .5, Hall.FLOOR + a.get(1).getAsDouble(), a.get(2).getAsDouble() + .5));
    }
    var core = root.getAsJsonObject("core");
    return new Plan(pieces, pos(root.getAsJsonArray("spawn")), pos(root.getAsJsonArray("return")), domains, lecterns, sockets,
        emitters(core.getAsJsonArray("emitters")), emitters(core.getAsJsonArray("sounds")));
  }
}
