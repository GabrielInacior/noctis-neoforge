package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.gossip.GossipType;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The Veil is the secrecy that keeps vampires and werewolves alive among mortals. Being seen
 * feeding or changing raises Exposure, which sours villagers and eventually brings Dawn Order
 * hunting parties. Thralls are the safe alternative. The Blood Moon lives here as well.
 */
final class Veil {
  /** Overworld game time until which the Blood Moon lasts. Not persisted across restarts. */
  static long moon;

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Veil.tick", Veil::tick));
    bus.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Post.class, Perf.w("Veil.thrall", Veil::thrall));
    bus.addListener(Veil::death);
  }

  static int exposure(ServerPlayer p) {
    return get(p, "veil");
  }

  static void expose(ServerPlayer p, int n, net.minecraft.network.chat.Component why) {
    if (!p.isCreative()) raise(p, n, why);
  }

  /** Raises Exposure regardless of game mode. Vampires and werewolves only. */
  static void raise(ServerPlayer p, int n, net.minecraft.network.chat.Component why) {
    int path = get(p, "path");
    if (path != 1 && path != 2) return;
    n = Accessories.exposure(p, Enchants.veil(p, n));
    int before = exposure(p), after = Math.min(100, before + n);
    put(p, "veil", after);
    say(p, T.tr("§cThe Veil thins • %s  §7Exposure %s", why, after));
    for (int mark : new int[] {30, 60, 90})
      if (before < mark && after >= mark)
        say(
            p,
            mark == 30
                ? T.tr("§6Villagers grow wary of you.")
                : mark == 60
                    ? T.tr("§6The Dawn Order has your scent. Expect hunters after dark.")
                    : T.tr("§4An Inquisitor rides for you."));
    if (after >= 60) Deeds.award(p, "exposed");
  }

  static void calm(ServerPlayer p, int n) {
    put(p, "veil", Math.max(0, exposure(p) - n));
  }

  static boolean isThrall(LivingEntity e) {
    return e instanceof Villager && e.getPersistentData().contains("noctisThrall");
  }

  static boolean owns(ServerPlayer p, LivingEntity e) {
    return isThrall(e)
        && e.getPersistentData().getStringOr("noctisThrall", "").equals(p.getStringUUID());
  }

  /** Mortals who can see the act. Thralls keep their master's secrets. */
  static int witnesses(ServerPlayer p, LivingEntity except) {
    int n = 0;
    for (var v :
        p.level().getEntitiesOfClass(Villager.class, p.getBoundingBox().inflate(12), v -> v != except))
      if (!isThrall(v) && !v.isSleeping() && v.hasLineOfSight(p)) {
        n++;
        v.getGossips().add(p.getUUID(), GossipType.MINOR_NEGATIVE, 25);
      }
    return n + NpcBrain.watchers(p);
  }

  /** Called after a vampire bite lands. Returns bonus Blood. */
  static int fed(ServerPlayer p, LivingEntity victim) {
    if (!(victim instanceof Villager) && !(victim instanceof Denizens.Denizen) && !(victim instanceof TownFolk)) return 0;
    if (owns(p, victim)) {
      p.level().sendParticles(ParticleTypes.HEART, victim.getX(), victim.getEyeY() + .4, victim.getZ(), 3, .2, .2, .2, 0);
      return 10;
    }
    Ladder.masquerade(p, true);
    int seen = witnesses(p, victim);
    if (seen > 0) {
      buff(p, MobEffects.GLOWING, 300, 0);
      expose(p, 10 + 5 * Math.min(3, seen), T.tr("You were seen feeding."));
    } else if (victim.isSleeping()) say(p, T.tr("§7Unseen. The sleeper will remember only a dream."));
    else expose(p, 4, T.tr("Your victim will talk."));
    return 0;
  }

  static void transformed(ServerPlayer p) {
    if (witnesses(p, null) > 0) expose(p, 12, T.tr("Mortals saw you change."));
    Ladder.masquerade(p, false);
  }

  static void bind(ServerPlayer p, Villager v) {
    v.getPersistentData().putString("noctisThrall", p.getStringUUID());
    v.setCustomName(Component.literal("§cThrall of " + p.getGameProfile().name())); // name-matched by Arts.creature: stays English
    v.setPersistenceRequired();
    v.getGossips().add(p.getUUID(), GossipType.MAJOR_POSITIVE, 20);
    p.level().sendParticles(ParticleTypes.HEART, v.getX(), v.getEyeY() + .5, v.getZ(), 8, .3, .3, .3, 0);
    Deeds.award(p, "thrall");
  }

  /** A thrall bleeds into a nearby basin once a minute. */
  static void thrall(EntityTickEvent.Post e) {
    if (!(e.getEntity() instanceof Villager v)
        || v.tickCount % 1200 != 0
        || !(v.level() instanceof ServerLevel l)
        || !isThrall(v)) return;
    var at = v.blockPosition();
    for (int y = -1; y <= 1; y++)
      for (int x = -3; x <= 3; x++)
        for (int z = -3; z <= 3; z++) {
          var pos = at.offset(x, y, z);
          var state = l.getBlockState(pos);
          if (state.getBlock() instanceof Estate.Basin && state.getValue(Estate.BLOOD) < 4) {
            Estate.fill(l, pos, state);
            l.sendParticles(new DustParticleOptions(0xb0122c, 1), v.getX(), v.getY() + 1, v.getZ(), 8, .2, .3, .2, 0);
            return;
          }
        }
  }

  static boolean bloodMoon(Level l) {
    return l.dimension() == Level.OVERWORLD && l.getGameTime() < moon && !l.isBrightOutside();
  }

  static void riseMoon(ServerLevel l) {
    moon = l.getGameTime() + 12000;
    for (var p : l.players()) {
      say(p, T.tr("§4The Blood Moon rises. Eclipsed horrors walk until dawn."));
      l.playSound(null, p.blockPosition(), SoundEvents.WITHER_SPAWN, SoundSource.AMBIENT, .5f, .6f);
    }
  }

  static boolean eclipsed(LivingEntity e) {
    return e.getPersistentData().getIntOr("noctisEclipsed", 0) == 1;
  }

  static void death(LivingDeathEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l)) return;
    if (e.getSource().getEntity() instanceof ServerPlayer p) {
      if (dead instanceof Villager && !isThrall(dead)) expose(p, 25, T.tr("A mortal lies dead."));
      if (eclipsed(dead) && get(p, "path") != 0) {
        put(p, "xp", get(p, "xp") + 1);
        if (l.getRandom().nextInt(100) < 10) dead.spawnAtLocation(l, Foundry.item("eclipse_shard"));
        Deeds.award(p, "blood_moon");
      }
      if (dead.getPersistentData().getIntOr("noctisInquisitor", 0) == 1) {
        calm(p, 40);
        dead.spawnAtLocation(l, Foundry.item("silver_brand"));
        dead.spawnAtLocation(l, Foundry.item("blank_rune"));
        say(p, T.tr("§6The Inquisitor falls. The trail goes cold.  §7Exposure %s", exposure(p)));
      }
    }
  }

  static BlockPos near(ServerLevel l, ServerPlayer p, int min, int spread) {
    double a = l.getRandom().nextDouble() * Math.PI * 2, r = min + l.getRandom().nextInt(spread);
    var pos =
        l.getHeightmapPos(
            Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
            BlockPos.containing(p.getX() + Math.cos(a) * r, p.getY(), p.getZ() + Math.sin(a) * r));
    return Math.abs(pos.getY() - p.getBlockY()) > 12 ? null : pos;
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 200 != 7) return;
    var l = p.level();
    int path = get(p, "path");
    if (path == 0 || l.getDifficulty() == Difficulty.PEACEFUL || p.isSpectator()) return;
    int veil = exposure(p);
    if (veil > 0 && p.tickCount % 1200 == 7) put(p, "veil", veil - 1);
    boolean night = l.dimension() == Level.OVERWORLD && !l.isBrightOutside();
    // Blood Moon: a steady trickle of eclipsed monsters around every bound player.
    if (bloodMoon(l)) {
      long count =
          l.getEntitiesOfClass(Monster.class, p.getBoundingBox().inflate(40), Veil::eclipsed).size();
      var pos = count < 6 ? near(l, p, 12, 10) : null;
      if (pos != null) {
        EntityType<? extends Monster> type =
            switch (l.getRandom().nextInt(4)) {
              case 0 -> EntityType.HUSK;
              case 1 -> EntityType.STRAY;
              case 2 -> EntityType.SPIDER;
              default -> EntityType.ZOMBIE;
            };
        var m = type.spawn(l, pos, EntitySpawnReason.EVENT);
        if (m != null) {
          m.getPersistentData().putInt("noctisEclipsed", 1);
          m.setCustomName(T.tr("§4Eclipsed %s", m.getType().getDescription()));
          m.getAttribute(Attributes.MAX_HEALTH).setBaseValue(m.getMaxHealth() * 2);
          m.setHealth(m.getMaxHealth());
          buff(m, MobEffects.SPEED, 12000, 0);
          buff(m, MobEffects.FIRE_RESISTANCE, 12000, 0);
          m.setTarget(p);
          l.sendParticles(new DustParticleOptions(0xb0122c, 1.5f), m.getX(), m.getY() + 1, m.getZ(), 20, .4, .7, .4, 0);
        }
      }
    }
    // Hunting parties: only at night in the Overworld, one per five minutes.
    if (veil < 60 || !night || active(p, "hunted")) return;
    var pos = near(l, p, 14, 8);
    if (pos == null) return;
    data(p).putLong("hunted", now(p) + 6000);
    for (int i = 0; i < (veil >= 90 ? 3 : 2); i++) {
      var m = Clans.spawn(l, pos.offset(i * 2 - 2, 0, 0), 3, i);
      if (m != null) m.setTarget(p);
    }
    if (veil >= 90) {
      var boss = Clans.spawn(l, pos.offset(0, 0, 2), 3, 0);
      if (boss != null) {
        boss.getPersistentData().putInt("noctisInquisitor", 1);
        boss.setCustomName(Component.literal("§6Dawn Order • Inquisitor"));
        boss.getAttribute(Attributes.MAX_HEALTH).setBaseValue(70);
        boss.setHealth(70);
        boss.getAttribute(Attributes.SCALE).setBaseValue(1.15);
        boss.getAttribute(Attributes.ARMOR).setBaseValue(8);
        boss.setTarget(p);
      }
    }
    say(p, veil >= 90 ? T.tr("§4The Inquisitor has found you.") : T.tr("§6A Dawn Order hunting party closes in."));
    l.playSound(null, p.blockPosition(), SoundEvents.RAID_HORN.value(), SoundSource.HOSTILE, 8, 1.2f);
  }
}
