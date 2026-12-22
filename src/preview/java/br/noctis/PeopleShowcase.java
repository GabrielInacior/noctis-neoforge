package br.noctis;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Photographs the people of the towns (docs/POPULATION.md) in a generated world: for each town an overview and two street views,
 * by day and by night, with the counts and the server tick time printed (NOCTIS PEOPLE ...). -PnoctisShowcase=people
 * -PnoctisNatural -PnoctisNormal; NOCTIS_STRUCTS picks the towns. Shots are run/screenshots/showcase_people_*.png. Never shipped.
 */
final class PeopleShowcase {
  private static final String[] TOWNS = System.getenv().getOrDefault("NOCTIS_STRUCTS", "vesper_town,dawn_bastion,frostfang_lodge,bjornheim_steading,hunter_village").split(",");
  /** Ticks of one town: arrive, scan and fill, day shots, night shots. */
  private static final int SPAN = 1850, FIRST = 40;
  private static BlockPos at;
  private static UUIDHolder town = new UUIDHolder();

  private static final class UUIDHolder {
    java.util.UUID id;
  }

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
    int i = (time - FIRST) / SPAN, t = (time - FIRST) % SPAN;
    if (time < FIRST) return;
    if (i >= TOWNS.length) {
      mc.stop();
      return;
    }
    String name = TOWNS[i];
    if (t == 0) Showcase.run(mc, p -> arrive(p, name, i));
    if (t == 900) Showcase.run(mc, p -> overview(p, name));
    if (t == 980) Showcase.shot(mc, "people_" + name + "_day");
    if (t == 1000) Showcase.run(mc, p -> street(p, 0));
    if (t == 1080) Showcase.shot(mc, "people_" + name + "_day_street");
    if (t == 1100) Showcase.run(mc, p -> street(p, 1));
    if (t == 1180) Showcase.shot(mc, "people_" + name + "_day_street2");
    if (t == 1200) Showcase.run(mc, p -> {
      cmd(p, "time set 14500");
      overview(p, name);
    });
    if (t == 1640) Showcase.run(mc, p -> {
      report(p, name, "night");
      overview(p, name);
    });
    if (t == 1680) Showcase.shot(mc, "people_" + name + "_night");
    if (t == 1700) Showcase.run(mc, p -> street(p, 0));
    if (t == 1800) Showcase.shot(mc, "people_" + name + "_night_street");
  }

  private static void arrive(ServerPlayer p, String name, int i) {
    var srv = p.level().getServer();
    var l = srv.overworld();
    cmd(p, "time set 3000");
    town.id = null;
    p.setGameMode(GameType.CREATIVE);
    var reg = l.registryAccess().lookupOrThrow(Registries.STRUCTURE);
    var holder = reg.get(ResourceKey.create(Registries.STRUCTURE, Identifier.fromNamespaceAndPath("noctis", name)));
    if (holder.isEmpty()) return;
    var found = l.getChunkSource().getGenerator().findNearestMapStructure(l, net.minecraft.core.HolderSet.direct(holder.get()), new BlockPos(i * 2000, 80, 0), 120, false);
    if (found == null) {
      System.out.println("NOCTIS PEOPLE not found " + name);
      return;
    }
    at = found.getFirst();
    l.getChunk(at.getX() >> 4, at.getZ() >> 4);
    int y = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.WORLD_SURFACE, at.getX(), at.getZ());
    p.getAbilities().flying = true;
    p.onUpdateAbilities();
    p.teleportTo(l, at.getX() + .5, y + 30, at.getZ() + .5, java.util.Set.of(), 0, 40, true);
    System.out.println("NOCTIS PEOPLE " + name + " at " + at.getX() + " " + y + " " + at.getZ());
  }

  /** The settlement under the camera. */
  private static WorldBrain.Settlement settlement(ServerPlayer p, String name) {
    var b = WorldBrain.get(p.level().getServer());
    WorldBrain.Settlement best = null;
    for (var s : b.settlements.values())
      if (s.site.equals(name) && (best == null || p.distanceToSqr(s.x, s.y, s.z) < p.distanceToSqr(best.x, best.y, best.z))) best = s;
    if (best != null) town.id = best.id;
    return best;
  }

  private static List<Mob> people(ServerPlayer p) {
    var out = new ArrayList<Mob>();
    var l = (ServerLevel) p.level();
    var box = new net.minecraft.world.phys.AABB(p.blockPosition()).inflate(140, 80, 140);
    out.addAll(l.getEntitiesOfClass(TownFolk.class, box));
    out.addAll(l.getEntitiesOfClass(Denizens.Denizen.class, box));
    return out;
  }

  /** The person with the most company, out under the sky: {@code n} picks the next crowd elsewhere. */
  private static Mob crowd(ServerPlayer p, int n) {
    var all = people(p);
    var l = (ServerLevel) p.level();
    var ranked = all.stream().filter(m -> l.canSeeSky(m.blockPosition().above())).sorted(Comparator.comparingLong((Mob m) -> -all.stream().filter(o -> o.distanceToSqr(m) < 81).count())).toList();
    if (ranked.isEmpty()) ranked = all;
    if (ranked.isEmpty()) return null;
    var first = ranked.getFirst();
    if (n == 0) return first;
    return ranked.stream().filter(m -> m.distanceToSqr(first) > 400).findFirst().orElse(first);
  }

  private static void look(ServerPlayer p, Vec3 from, Vec3 to) {
    double dx = to.x - from.x, dz = to.z - from.z, dy = to.y - (from.y + 1.62);
    float yaw = (float) (Math.toDegrees(Math.atan2(-dx, dz))), pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.hypot(dx, dz)));
    p.getAbilities().flying = true;
    p.onUpdateAbilities();
    p.teleportTo(p.level(), from.x, from.y, from.z, java.util.Set.of(), yaw, pitch, true);
  }

  /** A free camera place around a target with a clear line to it, at a height above it. */
  private static Vec3 vantage(ServerPlayer p, Vec3 target, double dist, double up) {
    var l = (ServerLevel) p.level();
    Vec3 best = null;
    double free = -1;
    for (int k = 0; k < 16; k++) {
      double a = k * Math.PI / 8;
      var eye = target.add(Math.cos(a) * dist, up, Math.sin(a) * dist);
      var hit = l.clip(new ClipContext(target, eye, ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, p));
      double d = hit.getType() == HitResult.Type.MISS ? dist : hit.getLocation().distanceTo(target) - 1;
      if (d > free) {
        free = d;
        best = hit.getType() == HitResult.Type.MISS ? eye : target.add(eye.subtract(target).normalize().scale(Math.max(2, d)));
      }
    }
    return best.add(0, -1.62, 0);
  }

  private static void overview(ServerPlayer p, String name) {
    var s = settlement(p, name);
    var t = s == null ? null : Populace.TOWNS.get(s.id);
    var m = crowd(p, 0);
    var target = m != null ? m.position().add(0, 1, 0) : t != null && t.layout.gather != null ? Vec3.atCenterOf(t.layout.gather) : p.position();
    look(p, vantage(p, target, 22, 16), target);
    if (p.level() instanceof ServerLevel l && NpcBrain.clock(l) < 12000) report(p, name, "day");
  }

  private static void street(ServerPlayer p, int n) {
    var m = crowd(p, n);
    if (m == null) return;
    var target = m.position().add(0, 1.1, 0);
    look(p, vantage(p, target, 7, 1.4), target);
  }

  private static void report(ServerPlayer p, String name, String when) {
    var s = settlement(p, name);
    var t = s == null ? null : Populace.TOWNS.get(s.id);
    var box = s == null ? null : new net.minecraft.world.phys.AABB(s.x - s.radius - 16, s.y - 16, s.z - s.radius - 16, s.x + s.radius + 16, s.y + 80, s.z + s.radius + 16);
    var l = (ServerLevel) p.level();
    int folk = 0, denizens = 0, guards = 0, stuck = 0;
    if (s != null) {
      for (var f : l.getEntitiesOfClass(TownFolk.class, box)) {
        folk++;
        if (!TownLayout.standable(l, f.blockPosition()) && l.getBlockState(f.blockPosition().above()).isSuffocating(l, f.blockPosition().above())) stuck++;
      }
      denizens = l.getEntitiesOfClass(Denizens.Denizen.class, box).size();
      guards = l.getEntitiesOfClass(net.minecraft.world.entity.raid.Raider.class, box, NpcBrain::isGuard).size();
    }
    System.out.println("NOCTIS PEOPLE " + name + " " + when + " settlement=" + (s != null) + " tier=" + (s == null ? 0 : s.tier) + " radius=" + (s == null ? 0 : s.radius)
        + " spots=" + (t == null ? 0 : t.layout.count()) + " folk=" + folk + " keepers=" + (t == null ? 0 : t.keepers.size()) + " residents=" + denizens + " guards=" + guards
        + " suffocating=" + stuck + " towns_awake=" + Populace.TOWNS.size() + " tick_ms=" + String.format("%.2f", l.getServer().getAverageTickTimeNanos() / 1e6)
        + " populace_ms=" + String.format("%.3f", Populace.statNanos / 1e6 / Math.max(1, Populace.statTicks)) + " populace_max_ms=" + String.format("%.2f", Populace.statMaxNanos / 1e6));
  }
}
