package br.noctis;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Photographs the people of the towns (docs/POPULATION.md) in a generated world, at eye height inside the markets and squares, by
 * day and by night, with counts and the server tick time printed (NOCTIS PEOPLE ...). -PnoctisPreview -PnoctisShowcase=people
 * -PnoctisNatural -PnoctisNormal; NOCTIS_STRUCTS picks the towns, NOCTIS_PREFIX names the set. The camera places are kept in
 * run/people_cams.txt, so that two builds are photographed from the same places. Never shipped.
 */
final class PeopleShowcase {
  private static final String[] TOWNS = System.getenv().getOrDefault("NOCTIS_STRUCTS", "vesper_town,dawn_bastion,hunter_village,frostfang_lodge").split(",");
  private static final String PREFIX = System.getenv().getOrDefault("NOCTIS_PREFIX", "people");
  private static final int SPAN = 1800, FIRST = 40, VIEWS = 3;
  private static final Path CAMS = Path.of("people_cams.txt");

  private static int town, clock, waited;
  private static volatile boolean arrived, ready;

  private static void cmd(ServerPlayer p, String c) {
    var s = p.level().getServer();
    s.getCommands().performPrefixedCommand(s.createCommandSourceStack().withSuppressedOutput(), c);
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (mc.screen != null) mc.setScreen(null); // a story scene would cover the shot and pause the world
    if (time == 20)
      Showcase.run(mc, p -> {
        cmd(p, "gamerule advance_time false");
        cmd(p, "gamerule advance_weather false");
        cmd(p, "gamerule spawn_mobs false");
        cmd(p, "weather clear");
        cmd(p, "difficulty normal");
        p.setGameMode(GameType.CREATIVE);
        cmd(p, "execute as " + p.getScoreboardName() + " at @s run noctis prologue skip");
      });
    if (time < FIRST) return;
    // the town's own clock: it waits for the server to arrive and to read the town, however long that takes
    int i = town, t = clock;
    if (i >= TOWNS.length) {
      mc.stop();
      return;
    }
    String name = TOWNS[i];
    if (t == 0) {
      arrived = ready = false;
      Showcase.run(mc, p -> {
        arrive(p, name, i);
        arrived = true;
      });
    }
    if (t == 600 && !ready && waited++ < 3000) {
      if (waited % 20 == 0) Showcase.run(mc, p -> {
        var s = settlement(p, name);
        var town = s == null ? null : Populace.TOWNS.get(s.id);
        ready = town != null && town.layout.done() && town.next == null && !town.folk.isEmpty();
      });
      return;
    }
    if (t == 1 && !arrived) return;
    if (++clock == SPAN) {
      clock = 0;
      waited = 0;
      town++;
    }
    for (int v = 0; v < VIEWS; v++) {
      final int view = v;
      if (v == 0 && t == 700) Showcase.run(mc, p -> hover(p, name));
      if (t == 800 + v * 100) Showcase.run(mc, p -> look(p, name, view));
      if (t == 890 + v * 100) Showcase.shot(mc, PREFIX + "_" + name + "_day" + v);
      if (t == 1500 + v * 100) Showcase.run(mc, p -> look(p, name, view));
      if (t == 1590 + v * 100) Showcase.shot(mc, PREFIX + "_" + name + "_night" + v);
    }
    if (t == 1100) Showcase.run(mc, p -> {
      report(p, name, "day");
      cmd(p, "time set 38500"); // the second night: no full moon
      look(p, name, 0);
    });
    if (t == 1450) Showcase.run(mc, p -> report(p, name, "night"));
  }

  private static void arrive(ServerPlayer p, String name, int i) {
    var srv = p.level().getServer();
    var l = srv.overworld();
    cmd(p, "time set 4000");
    p.setGameMode(GameType.CREATIVE);
    var reg = l.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    var holder = reg.get(ResourceKey.create(Registries.STRUCTURE, Identifier.fromNamespaceAndPath("noctis", name)));
    if (holder.isEmpty()) return;
    int slot = java.util.List.of("vesper_town", "dawn_bastion", "frostfang_lodge", "bjornheim_steading", "hunter_village").indexOf(name);
    var found = l.getChunkSource().getGenerator().findNearestMapStructure(l, net.minecraft.core.HolderSet.direct(holder.get()), new BlockPos(Math.max(0, slot) * 2000, 80, 0), 120, false);
    if (found == null) {
      System.out.println("NOCTIS PEOPLE not found " + name);
      return;
    }
    var at = found.getFirst();
    l.getChunk(at.getX() >> 4, at.getZ() >> 4);
    int y = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, at.getX(), at.getZ());
    fly(p, l, new Vec3(at.getX() + .5, y + 24, at.getZ() + .5), 0, 40);
    System.out.println("NOCTIS PEOPLE " + name + " at " + at.getX() + " " + y + " " + at.getZ());
  }

  private static void fly(ServerPlayer p, ServerLevel l, Vec3 to, float yaw, float pitch) {
    p.getAbilities().flying = true;
    p.onUpdateAbilities();
    p.teleportTo(l, to.x, to.y, to.z, java.util.Set.of(), yaw, pitch, true);
  }

  private static WorldBrain.Settlement settlement(ServerPlayer p, String name) {
    var b = WorldBrain.get(p.level().getServer());
    WorldBrain.Settlement best = null;
    for (var s : b.settlements.values())
      if (s.site.equals(name) && (best == null || p.distanceToSqr(s.x, s.y, s.z) < p.distanceToSqr(best.x, best.y, best.z))) best = s;
    return best;
  }

  private static List<String> camsOf(String name) throws IOException {
    var lines = Files.exists(CAMS) ? Files.readAllLines(CAMS) : new ArrayList<String>();
    return lines.stream().filter(s -> s.startsWith(name + " ")).toList();
  }

  /** High over the places to be photographed: far enough that people may appear, near enough that the town puts them there. */
  private static void hover(ServerPlayer p, String name) {
    try {
      var mine = camsOf(name);
      var s = settlement(p, name);
      double x = s == null ? p.getX() : s.x, y = s == null ? p.getY() : s.y, z = s == null ? p.getZ() : s.z;
      if (!mine.isEmpty()) {
        x = mine.stream().mapToDouble(l -> Double.parseDouble(l.split(" ")[4])).average().orElse(x);
        y = mine.stream().mapToDouble(l -> Double.parseDouble(l.split(" ")[5])).average().orElse(y);
        z = mine.stream().mapToDouble(l -> Double.parseDouble(l.split(" ")[6])).average().orElse(z);
      }
      fly(p, (ServerLevel) p.level(), new Vec3(x, y + 36, z), 0, 70);
    } catch (IOException ex) {
      System.out.println("NOCTIS PEOPLE cameras " + ex);
    }
  }

  /** The stored camera place of a view, chosen the first time from where the people of the town are. */
  private static void look(ServerPlayer p, String name, int view) {
    try {
      if (camsOf(name).isEmpty()) {
        var lines = Files.exists(CAMS) ? new ArrayList<>(Files.readAllLines(CAMS)) : new ArrayList<String>();
        lines.addAll(choose(p, name));
        Files.write(CAMS, lines);
      }
      var mine = camsOf(name);
      if (mine.isEmpty()) {
        System.out.println("NOCTIS PEOPLE no camera for " + name);
        return;
      }
      var a = mine.get(Math.min(view, mine.size() - 1)).split(" ");
      var from = new Vec3(Double.parseDouble(a[1]), Double.parseDouble(a[2]), Double.parseDouble(a[3]));
      var to = new Vec3(Double.parseDouble(a[4]), Double.parseDouble(a[5]), Double.parseDouble(a[6]));
      double dx = to.x - from.x, dz = to.z - from.z, dy = to.y - (from.y + 1.62);
      fly(p, (ServerLevel) p.level(), from, (float) Math.toDegrees(Math.atan2(-dx, dz)), (float) -Math.toDegrees(Math.atan2(dy, Math.hypot(dx, dz))));
    } catch (IOException ex) {
      System.out.println("NOCTIS PEOPLE cameras " + ex);
    }
  }

  /** Three groups of people, each seen from the side that shows the most of them with nothing in the way. */
  private static List<String> choose(ServerPlayer p, String name) {
    var l = (ServerLevel) p.level();
    var s = settlement(p, name);
    if (s == null) return List.of();
    var box = new net.minecraft.world.phys.AABB(s.x - s.radius - 16, s.y - 16, s.z - s.radius - 16, s.x + s.radius + 16, s.y + 80, s.z + s.radius + 16);
    var people = new ArrayList<Vec3>();
    for (var e : l.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, box, e -> e instanceof TownFolk || e instanceof Denizens.Denizen)) people.add(e.position());
    people.sort(java.util.Comparator.<Vec3>comparingDouble(v -> v.x).thenComparingDouble(v -> v.z));
    var ranked = people.stream().sorted(java.util.Comparator.comparingLong((Vec3 a) -> -people.stream().filter(b -> b.distanceToSqr(a) < 49).count())).toList();
    var targets = new ArrayList<Vec3>();
    var out = new ArrayList<String>();
    for (var target : ranked) {
      if (out.size() == VIEWS) break;
      if (targets.stream().anyMatch(b -> b.distanceToSqr(target) < 196)) continue;
      var aim = target.add(0, 1.2, 0);
      Vec3 best = null;
      int score = 2;
      for (int d = 6; d <= 9; d++)
        for (int k = 0; k < 24; k++) {
          double turn = k * Math.PI / 12;
          var eye = target.add(Math.cos(turn) * d, 2.2, Math.sin(turn) * d);
          var at = BlockPos.containing(eye);
          if (!l.getBlockState(at).isAir() || !l.getBlockState(at.above()).isAir()) continue;
          var view = aim.subtract(eye).normalize();
          if (l.clip(new ClipContext(eye, eye.add(view.scale(3)), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, p)).getType() != HitResult.Type.MISS) continue;
          int seen = 0;
          for (var q : people) {
            var head = q.add(0, 1.4, 0);
            double far = head.distanceTo(eye);
            if (far < 2.5 || far > 20 || head.subtract(eye).normalize().dot(view) < .78) continue;
            if (l.clip(new ClipContext(eye, head, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, p)).getType() == HitResult.Type.MISS) seen++;
          }
          if (seen > score) {
            score = seen;
            best = eye;
          }
        }
      if (best == null) continue;
      targets.add(target);
      out.add(name + " " + best.x + " " + (best.y - 1.62) + " " + best.z + " " + aim.x + " " + aim.y + " " + aim.z);
      System.out.println("NOCTIS PEOPLE camera " + name + " sees " + score + " of " + people.size());
    }
    return out;
  }

  private static void report(ServerPlayer p, String name, String when) {
    var s = settlement(p, name);
    var t = s == null ? null : Populace.TOWNS.get(s.id);
    var l = (ServerLevel) p.level();
    int folk = 0, denizens = 0, guards = 0, near = 0;
    if (s != null) {
      var box = new net.minecraft.world.phys.AABB(s.x - s.radius - 16, s.y - 16, s.z - s.radius - 16, s.x + s.radius + 16, s.y + 80, s.z + s.radius + 16);
      for (var f : l.getEntitiesOfClass(TownFolk.class, box)) {
        folk++;
        if (f.distanceToSqr(p) < 24 * 24) near++;
      }
      denizens = l.getEntitiesOfClass(Denizens.Denizen.class, box).size();
      guards = l.getEntitiesOfClass(net.minecraft.world.entity.raid.Raider.class, box, NpcBrain::isGuard).size();
    }
    if (t != null) {
      var slots = new java.util.EnumMap<NpcBrain.Slot, Integer>(NpcBrain.Slot.class);
      int posed = 0, at = 0, mine = 0;
      for (var f : t.folk.values()) {
        slots.merge(f.slot, 1, Integer::sum);
        if (f.act() != 0) posed++;
        if (f.station != null) {
          mine++;
          if (f.blockPosition().distSqr(f.station.pos()) < 3) at++;
        }
      }
      var kinds = new int[TownLayout.KINDS];
      for (var st : t.layout.stations) kinds[st.kind()]++;
      System.out.println("NOCTIS PEOPLE " + name + " " + when + " stations=" + t.layout.stations.size() + " by_kind=" + java.util.Arrays.toString(kinds) + " with_station=" + mine + " at_it=" + at + " posed=" + posed + " slots=" + slots);
    }
    System.out.println("NOCTIS PEOPLE " + PREFIX + " " + name + " " + when + " settlement=" + (s != null) + " spots=" + (t == null ? 0 : t.layout.count()) + " folk=" + folk
        + " folk_within_24=" + near + " residents=" + denizens + " guards=" + guards + " tick_ms=" + String.format("%.2f", l.getServer().getAverageTickTimeNanos() / 1e6)
        + " populace_ms=" + String.format("%.3f", Populace.statNanos / 1e6 / Math.max(1, Populace.statTicks)) + " populace_max_ms=" + String.format("%.2f", Populace.statMaxNanos / 1e6));
  }
}
