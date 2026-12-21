package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.*;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.raid.Raider;
import net.neoforged.neoforge.event.entity.living.*;
import net.neoforged.neoforge.event.tick.EntityTickEvent;

final class Clans {
  static final String[] NAMES = {"", T.n("House Vesper"), T.n("Frostfang"), T.n("Dawn Order")};
  static final String[] COLORS = {"", "§c", "§b", "§6"};

  /** A faction's name as a coloured Component. */
  static net.minecraft.network.chat.Component house(int f) {
    return T.col(COLORS[f], T.tr(NAMES[f]));
  }

  static int faction(Entity e) {
    if (e == null || !(e instanceof Raider || e instanceof ArmorStand)) return 0;
    return e.getPersistentData().getIntOr("noctisClan", 0);
  }

  static int rep(ServerPlayer p, int f) {
    int path = get(p, "path");
    return Math.clamp(get(p, "rep" + f) + (path == 0 ? 0 : path == f ? 40 : -20), -100, 100);
  }

  static int standings(ServerPlayer p) {
    return (rep(p, 1) + 100) | ((rep(p, 2) + 100) << 8) | ((rep(p, 3) + 100) << 16);
  }

  static boolean friendly(int f, Entity target) {
    return target instanceof ServerPlayer p ? rep(p, f) >= 0 : faction(target) == f;
  }

  static void target(LivingChangeTargetEvent e) {
    int f = faction(e.getEntity());
    var t = e.getNewAboutToBeSetTarget();
    if (f != 0 && t != null && Sovereigns.boss(e.getEntity()) == 0 && Ladder.friendly(e.getEntity(), f, t))
      e.setCanceled(true);
  }

  static void fallen(LivingDeathEvent e) {
    int f = faction(e.getEntity());
    if (Sovereigns.boss(e.getEntity()) > 0
        || f == 0
        || !(e.getSource().getEntity() instanceof ServerPlayer p)) return;
    if (p.level().dimension() == Gehena.KEY && get(p, "path") == 3 && f == 1)
      Foundry.reward(p, Foundry.item("ichor"));
    for (int i = 1; i <= 3; i++) {
      int d = i == f ? -15 : 4;
      put(p, "rep" + i, Math.clamp(get(p, "rep" + i) + d, -140, 120));
    }
    OathStanding.change(p,(f-1)*4+Math.clamp(e.getEntity().getPersistentData().getIntOr("role",0),0,3),-6);
    say(p, T.tr("%s -15   §7Rival clans +4", house(f)));
  }

  static Raider spawn(ServerLevel l, net.minecraft.core.BlockPos pos, int f, int role) {
    EntityType<? extends Raider> type =
        role == 0 ? EntityType.VINDICATOR : role == 1 ? EntityType.PILLAGER : EntityType.ILLUSIONER;
    var m = type.spawn(l, pos, EntitySpawnReason.EVENT);
    if (m != null) {
      m.setCanJoinRaid(false);
      if (f == 3 && role == 0)
        m.setItemSlot(
            EquipmentSlot.MAINHAND,
            new net.minecraft.world.item.ItemStack(Foundry.item("silver_brand")));
      m.setPersistenceRequired();
      m.getPersistentData().putInt("noctisClan", f);
      m.getPersistentData().putInt("role", role);
      int house = Gehena.house(l, pos);
      String title =
          l.dimension() == Gehena.KEY && Gehena.HOUSE_CLAN[house] == f
              ? Gehena.HOUSE_COLOR[house] + Gehena.HOUSES[house]
              : COLORS[f] + NAMES[f];
      m.setCustomName(
          Component.literal(
              title + " • " + new String[] {"Vanguard", "Ember Shot", "Hexweaver"}[role]));
      m.setCustomNameVisible(true);
      // The raiders, hunters and garrisons of a faction rise with the nearest bound player (docs/MIGHT.md), eased: they come in numbers.
      Might.zoneBody(m, Might.nearestLevel(l, m.position()), Might.RAID_EASE);
    }
    return m;
  }

  static void tick(EntityTickEvent.Post e) {
    var ent = e.getEntity();
    if (!(ent instanceof ArmorStand || ent instanceof Raider)
        || ent.tickCount % 40 != 0
        || !(ent.level() instanceof ServerLevel l)) return;
    if (ent instanceof ArmorStand a) {
      if (!a.entityTags().contains("noctis_post")
          || l.getDifficulty() == Difficulty.PEACEFUL
          || l.getNearestPlayer(a, 36) == null) return;
      int home =
          l.dimension() == Gehena.KEY
              ? 1
              : a.entityTags().contains("vesper") ? 1 : a.entityTags().contains("fang") ? 2 : 3;
      var d = a.getPersistentData();
      long time = l.getGameTime();
      if (time < d.getLongOr("nextWar", 0)) return;
      // the garrison of a post belongs to whoever holds the settlement now (Territory); a fallen one has none
      int garrison = Territory.garrisonClan(l, a.blockPosition(), home);
      if (garrison == 0) {
        d.putLong("nextWar", time + 2400);
        return;
      }
      var nearby =
          l.getEntitiesOfClass(Raider.class, a.getBoundingBox().inflate(48), r -> faction(r) > 0);
      if (nearby.size() > 7) return;
      for (int i = 0; i < 3; i++) {
        int role = i;
        if (nearby.stream()
            .noneMatch(
                m -> faction(m) == garrison && m.getPersistentData().getIntOr("role", 0) == role)) {
          var guard = spawn(l, a.blockPosition().offset((i - 1) * 2, 0, 1), garrison, i);
          if (guard != null) NpcBrain.guard(guard, a.blockPosition(), garrison);
        }
      }
      // by night the enemies of the settlement's faction (the war and the border decide who) come to its post
      int enemy = Config.brain() ? Territory.rival(l, a.blockPosition()) : -1;
      if (!l.isBrightOutside() && (enemy >= 0 || !Config.brain())) {
        int rival = enemy >= 0 ? Denizens.FACTIONS[enemy].clan() : l.dimension() == Gehena.KEY ? 3 : (garrison + l.getRandom().nextInt(2)) % 3 + 1;
        for (int i = 0; i < 3; i++) {
          var raider = spawn(l, a.blockPosition().offset((i - 1) * 2, 0, -3), rival, i);
          if (raider != null && enemy >= 0) raider.getPersistentData().putInt("noctisFaction", enemy);
        }
        for (var p : l.players())
          if (p.distanceToSqr(a) < 1600)
            say(p, T.tr("%s §7raids %s§7!", enemy >= 0 ? Denizens.FACTIONS[enemy].title() : house(rival), house(garrison)));
        d.putLong("nextWar", time + 12000);
      } else d.putLong("nextWar", time + 1200);
      return;
    }
    Raider m = (Raider) ent;
    if (Sovereigns.boss(m) > 0) return;
    int f = faction(m);
    if (f == 0) return;
    var enemy = m.getTarget();
    if (enemy != null && Ladder.friendly(m, f, enemy)) {
      m.setTarget(null);
      enemy = null;
    }
    if (enemy == null) {
      var rivals =
          l.getEntitiesOfClass(
              Raider.class,
              m.getBoundingBox().inflate(22),
              r -> faction(r) > 0 && r.isAlive() && Parties.rivals(m, r) && m.hasLineOfSight(r));
      if (!rivals.isEmpty()) {
        enemy = rivals.getFirst();
        m.setTarget(enemy);
      }
    }
    int role = m.getPersistentData().getIntOr("role", 0);
    if (role == 2 && m.tickCount % 120 == 0) {
      for (var p : l.players())
        if (rep(p, f) >= 25 && m.distanceToSqr(p) < 100) {
          buff(p, MobEffects.REGENERATION, 80, 0);
          gain(p, 2);
        }
    }
    if (enemy != null
        && enemy.isAlive()
        && m.hasLineOfSight(enemy)
        && m.distanceToSqr(enemy) < 256) {
      if (role == 1 && m.tickCount % 80 == 0) {
        for (int i = 1; i <= 12; i++) {
          var v = m.getEyePosition().lerp(enemy.getEyePosition(), i / 12.);
          l.sendParticles(ParticleTypes.SMALL_FLAME, v.x, v.y, v.z, 1, .025, .025, .025, 0);
        }
        enemy.igniteForSeconds(2);
      }
      if (role == 2 && m.tickCount % 120 == 0) buff(enemy, MobEffects.SLOWNESS, 50, 0);
      if (role == 0) buff(m, MobEffects.SPEED, 50, 0);
    }
  }
}
