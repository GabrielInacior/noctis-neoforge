package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.GameType;

/**
 * Epic "mobs 17": every creature of the mod in rows of six at the same scale and light, vanilla neighbours first.
 * -PnoctisShowcase=mobs, NOCTIS_MOBS=ref,fiends,bosses,npcs,minions (default all), NOCTIS_MOBS_ROW=6, NOCTIS_MOBS_TAG=before.
 * Shots: run/screenshots/showcase_mobs_<tag>_<group>_<row>.png. Preview only (the class name keeps it out of the JAR).
 */
final class MobsShowcase {
  private static final int STEP = 56;
  private static List<String[]> rows;
  private static List<String> names;

  private static void build() {
    rows = new ArrayList<>();
    names = new ArrayList<>();
    String groups = System.getenv().getOrDefault("NOCTIS_MOBS", "ref,fiends,bosses,npcs,minions");
    int per = Integer.parseInt(System.getenv().getOrDefault("NOCTIS_MOBS_ROW", "3"));
    for (String g : groups.split(",")) {
      List<String> all = new ArrayList<>();
      switch (g) {
        case "ref" -> all.addAll(List.of("v:zombie", "v:skeleton", "v:husk", "v:pillager", "v:wolf", "v:piglin"));
        case "fiends" -> {
          for (var k : Fiends.KINDS) all.add("f:" + k.id());
        }
        case "bosses" -> {
          for (int i = 0; i < Dread.KINDS.length; i++) all.add("b:" + i);
        }
        case "npcs" -> {
          for (int f = 0; f < Denizens.FACTIONS.length; f++)
            for (int r = 0; r < 5; r++) all.add("n:" + f + ":" + r);
        }
        case "clans" -> {
          for (int f = 1; f <= 3; f++)
            for (String r : new String[] {"Vanguard", "Ember Shot", "Hexweaver"}) all.add("c:" + f + ":" + r);
          for (int f = 1; f <= 3; f++) all.add("c:" + f + ":*king");
        }
        case "minions" -> {
          for (var k : Minions.KINDS) all.add("m:" + k.id());
        }
        default -> {}
      }
      int pr = per;
      for (int i = 0; i < all.size(); i += pr) {
        rows.add(all.subList(i, Math.min(all.size(), i + pr)).toArray(new String[0]));
        names.add(g + "_" + String.format("%02d", i / pr));
      }
    }
  }

  static void tick(Minecraft mc, int time) {
    mc.options.hideGui = true;
    if (rows == null) build();
    if (time == 20)
      Showcase.run(mc, p -> {
        var src = p.level().getServer().createCommandSourceStack();
        var cmd = p.level().getServer().getCommands();
        cmd.performPrefixedCommand(src, "gamerule advance_time false");
        cmd.performPrefixedCommand(src, "time set 6000");
        cmd.performPrefixedCommand(src, "difficulty normal");
        p.setGameMode(GameType.SPECTATOR);
      });
    String tag = System.getenv().getOrDefault("NOCTIS_MOBS_TAG", "a");
    for (int k = 0; k < rows.size(); k++) {
      int start = 40 + k * STEP;
      String[] row = rows.get(k);
      boolean big = names.get(k).startsWith("bosses");
      if (time == start)
        Showcase.run(mc, p -> {
          var l = p.level();
          l.getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(300)).forEach(Entity::discard);
          double gap = big ? 5.0 : 2.2;
          double x0 = -(row.length - 1) * gap / 2;
          for (int i = 0; i < row.length; i++) {
            Entity e = make(l, row[i], x0 + i * gap);
            if (e == null) continue;
            e.setInvulnerable(true);
            if (e instanceof Mob m) {
              m.setNoAi(true);
              m.setSilent(true);
            }
            e.setYRot(0);
            if (e instanceof LivingEntity le) {
              le.yBodyRot = 0;
              le.yHeadRot = 0;
            }
          }
          double dist = row.length * gap / 2 / 1.1 + (big ? 5 : 1.8);
          p.teleportTo(l, .5, big ? -57.4 : -58.4, dist, java.util.Set.of(), 180, big ? 8 : 3, true);
        });
      if (time == start + 30)
        Showcase.run(mc, p -> p.level().getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(300)).forEach(Entity::clearFire));
      if (time == start + 40) Showcase.shot(mc, "mobs_" + tag + "_" + names.get(k));
    }
    if (time == 40 + rows.size() * STEP + 10) mc.stop();
  }

  private static Entity make(net.minecraft.server.level.ServerLevel l, String spec, double x) {
    String[] s = spec.split(":");
    Entity e = null;
    var why = EntitySpawnReason.TRIGGERED;
    switch (s[0]) {
      case "v" -> {
        var t = switch (s[1]) {
          case "zombie" -> EntityType.ZOMBIE;
          case "skeleton" -> EntityType.SKELETON;
          case "husk" -> EntityType.HUSK;
          case "pillager" -> EntityType.PILLAGER;
          case "wolf" -> EntityType.WOLF;
          default -> EntityType.PIGLIN;
        };
        e = t.create(l, why);
        if (e != null) e.snapTo(x, -60, 0, 0, 0);
        if (e != null) l.addFreshEntity(e);
      }
      case "f" -> {
        for (int q = 0; q < Fiends.KINDS.length; q++)
          if (Fiends.KINDS[q].id().equals(s[1])) e = Fiends.HOLDERS.get(q).get().create(l, why);
        if (e != null) {
          e.snapTo(x, Fiends.KINDS[indexOf(s[1])].flying() ? -59 : -60, 0, 0, 0);
          if (Fiends.KINDS[indexOf(s[1])].flying()) e.setNoGravity(true);
          l.addFreshEntity(e);
        }
      }
      case "c" -> {
        int f = Integer.parseInt(s[1]);
        var v = EntityType.VINDICATOR.create(l, why);
        if (v != null) {
          v.snapTo(x, -60, 0, 0, 0);
          v.setCustomName(net.minecraft.network.chat.Component.literal(
              s[2].equals("*king") ? Clans.COLORS[f] + Sovereigns.TITLES[f] : Clans.COLORS[f] + Clans.NAMES[f] + " \u2022 " + s[2]));
          l.addFreshEntity(v);
        }
        e = v;
      }
      case "b" -> e = Dread.spawn(l, new BlockPos((int) Math.floor(x), -60, 0), Integer.parseInt(s[1]), null);
      case "n" -> e = Denizens.spawn(l, new BlockPos((int) Math.floor(x), -60, 0), Integer.parseInt(s[1]), Integer.parseInt(s[2]), 2);
      case "m" -> {
        for (int q = 0; q < Minions.KINDS.length; q++)
          if (Minions.KINDS[q].id().equals(s[1])) e = Minions.HOLDERS.get(q).get().create(l, EntitySpawnReason.MOB_SUMMONED);
        if (e != null) {
          e.snapTo(x, Minions.KINDS[0].flying() ? -60 : -60, 0, 0, 0);
          if (e instanceof Minions.Minion mm) mm.until = Long.MAX_VALUE;
          l.addFreshEntity(e);
        }
      }
      default -> {}
    }
    return e;
  }

  private static int indexOf(String id) {
    for (int i = 0; i < Fiends.KINDS.length; i++) if (Fiends.KINDS[i].id().equals(id)) return i;
    return 0;
  }
}
