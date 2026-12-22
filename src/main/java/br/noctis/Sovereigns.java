package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.*;
import net.minecraft.world.BossEvent;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.raid.Raider;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;

final class Sovereigns {
  static final String[] TITLES = {
    "", "Lysenne, Red Abbess", "Skoll, Winter King", "Morrow, the Last Dawn"
  };
  static final String[] TROPHIES = {"", "vesper_heart", "fang_crown", "dawn_sigil"};
  static final Map<Raider, ServerBossEvent> bars = new WeakHashMap<>();

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Post.class, Perf.w("Sovereigns.tick", Sovereigns::tick));
    bus.addListener(Sovereigns::tough);
    bus.addListener(Sovereigns::death);
    bus.addListener(Sovereigns::leave);
  }

  static int boss(net.minecraft.world.entity.Entity entity) {
    return entity instanceof Raider ? entity.getPersistentData().getIntOr("noctisBoss", 0) : 0;
  }

  /** Damage multiplier of the slam: the Threshold's Sovereigns (level 28) and the kings of Gehena (level 70). */
  static final float THRESHOLD_SLAM = 1.3f, KING_SLAM = 1.35f;

  static Raider summon(ServerPlayer p, BlockPos pos, int f) {
    var l = p.level();
    boolean ancient = l.dimension() == Gehena.KEY;
    if ((!ancient && l.dimension() != REALM)
        || Noctis.rank(p) < (ancient ? Noctis.GEHENA_KINGS : Noctis.STAGE_3)
        || l.getDifficulty() == Difficulty.PEACEFUL) {
      say(p, T.tr("§7Requires Blood Level %s in the Threshold or Blood Level %s in Gehena. Peaceful mode disables bosses.", Noctis.STAGE_3, Noctis.GEHENA_KINGS));
      return null;
    }
    if (!l.getEntitiesOfClass(Raider.class, p.getBoundingBox().inflate(80), m -> boss(m) > 0)
        .isEmpty()) {
      say(p, T.tr("§7A Sovereign is already awake."));
      return null;
    }
    var at = pos.above();
    for (int i = 0; i < 3; i++)
      if (!l.isEmptyBlock(at.above(i))) {
        say(p, T.tr("§7Clear three blocks above the altar."));
        return null;
      }
    var m = Clans.spawn(l, at, f, 0);
    if (m == null) return null;
    m.getPersistentData().putInt("noctisBoss", f);
    if (ancient) m.getPersistentData().putInt("ancient", 1);
    m.setCustomName(
        Component.literal(Clans.COLORS[f] + (ancient ? Gehena.KINGS[f - 1] : TITLES[f])));
    // The Threshold's Sovereigns are the wall before Stage III (level 28); the kings of Gehena wait at level 70.
    // Health beyond the 1024 game limit is virtual: incoming damage shrinks by the same ratio.
    int virtual = ancient ? 40400 + f * 200 : 8750 + f * 50;
    m.getAttribute(Attributes.MAX_HEALTH).setBaseValue(Math.min(1024, virtual));
    m.getPersistentData().putInt("virtualHp", virtual);
    m.setHealth(m.getMaxHealth());
    m.getAttribute(Attributes.ARMOR).setBaseValue(7);
    m.getAttribute(Attributes.SCALE).setBaseValue(1.4);
    m.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(.29);
    l.playSound(null,at,Sounds.get("sovereign."+(f+(ancient?3:0))+".spawn"),net.minecraft.sounds.SoundSource.HOSTILE,2,1);
    m.setTarget(p);
    return m;
  }

  static void clear(Raider m) {
    var bar = bars.remove(m);
    if (bar != null) bar.removeAllPlayers();
  }

  static void leave(EntityLeaveLevelEvent e) {
    if (e.getEntity() instanceof Raider m && e.getLevel() instanceof ServerLevel) clear(m);
  }

  static void death(LivingDeathEvent e) {
    int f = boss(e.getEntity());
    if (f == 0) return;
    var m = (Raider) e.getEntity();
    clear(m);
    if (m.level() instanceof ServerLevel l) {
      boolean ancient = m.getPersistentData().getIntOr("ancient", 0) == 1;
      m.spawnAtLocation(l, Foundry.item(ancient ? Gehena.DROPS[f - 1] : TROPHIES[f]));
      // the hoard it sat on, and a share for everyone who stood against it (once in full; see Rewards.boss)
      long now = l.getServer().overworld().getGameTime();
      for (var p : l.players())
        if (p.distanceToSqr(m) < 1600 && get(p, "path") != 0)
          Rewards.boss(p, (ancient ? "king" : "sovereign") + f, m.getName(), ancient ? "silver_hoard" : "silver_strongbox", now);
      if (ancient) {
        for (var p : l.players())
          if (p.distanceToSqr(m) < 1600 && get(p, "path") != 0) {
            int b = 1 << (f - 1);
            if ((get(p, "royals") & b) == 0) {
              put(p, "royals", get(p, "royals") | b);
              put(p, "xp", get(p, "xp") + 15);
              say(p, T.tr("§5Dynasty broken • +15 Blood XP"));
            }
          }
        return;
      }
      for (var p : l.players())
        if (p.distanceToSqr(m) < 1600 && get(p, "path") != 0) {
          int bit = 1 << (f - 1);
          if ((get(p, "wins") & bit) == 0) {
            put(p, "wins", get(p, "wins") | bit);
            put(p, "xp", get(p, "xp") + 10);
            say(p, T.tr("§6Sovereign defeated • +10 Blood XP"));
            if (get(p, "wins") == 7)
              say(p, T.tr("§dCrown of Twilight • All three Sovereigns defeated. +20 capacity."));
          }
        }
    }
  }

  /** Health past the game's 1024 limit is paid for with tougher skin: damage is cut by the same ratio. */
  static void tough(net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent e) {
    int virtual = e.getEntity().getPersistentData().getIntOr("virtualHp", 0);
    if (virtual > 1024) e.setAmount((float) (e.getAmount() * 1024f / virtual / (boss(e.getEntity()) > 0 ? Might.partyFactor(e.getEntity()) : 1)));
  }

  static void tick(EntityTickEvent.Post event) {
    if (!(event.getEntity() instanceof Raider m)
        || !(m.level() instanceof ServerLevel l)
        || !m.isAlive()) return;
    int f = boss(m);
    if (f == 0) return;
    var bar =
        bars.computeIfAbsent(
            m,
            x ->
                new ServerBossEvent(
                    x.getUUID(),
                    x.getDisplayName(),
                    f == 1
                        ? BossEvent.BossBarColor.RED
                        : f == 2 ? BossEvent.BossBarColor.BLUE : BossEvent.BossBarColor.YELLOW,
                    BossEvent.BossBarOverlay.NOTCHED_10));
    float hp = m.getHealth() / m.getMaxHealth();
    bar.setProgress(hp);
    if (m.tickCount % 10 == 0) {
      for (var p : l.players()) {
        if (m.distanceToSqr(p) < 2304) bar.addPlayer(p);
        else bar.removePlayer(p);
      }
    }
    boolean ancient = m.getPersistentData().getIntOr("ancient", 0) == 1;
    int period = (hp > .55 ? 120 : hp > .25 ? 90 : 70) - (ancient ? 12 : 0);
    int t = m.tickCount % period;
    if (t == 1) {
      if(m.tickCount>1)l.playSound(null,m.blockPosition(),Sounds.get("sovereign."+(f+(ancient?3:0))+".warning"),net.minecraft.sounds.SoundSource.HOSTILE,1.4f,1);
      var d = m.getPersistentData();
      d.putDouble("cx", m.getX());
      d.putDouble("cy", m.getY());
      d.putDouble("cz", m.getZ());
    }
    if (t > 31 || t == 0) return;
    var d = m.getPersistentData();
    double cx = d.getDoubleOr("cx", m.getX()),
        cy = d.getDoubleOr("cy", m.getY()),
        cz = d.getDoubleOr("cz", m.getZ());
    double radius = (hp < .25 ? 8 : 6) + (ancient ? 1 : 0);
    if (t % 4 == 1) {
      for (int i = 0; i < 32; i++) {
        double a = i * Math.PI / 16 + t * .045;
        l.sendParticles(
            f == 1
                ? ParticleTypes.WITCH
                : f == 2 ? ParticleTypes.SOUL_FIRE_FLAME : ParticleTypes.FLAME,
            cx + Math.cos(a) * radius,
            cy + .3,
            cz + Math.sin(a) * radius,
            1,
            0,
            0,
            0,
            .01);
      }
    }
    if (t == 30) {
      l.sendParticles(ParticleTypes.EXPLOSION, cx, cy + .5, cz, 4, 1, 0, 1, 0);
      for (var p : l.players()) {
        if (p.isSpectator()
            || p.isCreative()
            || !p.isAlive()
            || p.distanceToSqr(cx, cy, cz) > radius * radius
            || !m.hasLineOfSight(p)) continue;
        // The slam is magic: armour above twenty points would shave it to nothing, and it is the telegraphed part of the fight.
        float slam = (hp < .25 ? 9 : 6) * (ancient ? KING_SLAM : THRESHOLD_SLAM);
        if (p.hurtServer(l, p.damageSources().indirectMagic(m, m), Math.min(slam, p.getMaxHealth() * Dread.HIT_CAP))) {
          if (f == 1) {
            gain(p, -10);
            Might.healBoss(m, 6);
          }
          if (f == 2) {
            buff(p, MobEffects.SLOWNESS, 70, 1);
            p.push(0, .48, 0);
            p.hurtMarked = true;
          }
          if (f == 3) p.igniteForSeconds(4);
        }
      }
      if (ancient) {
        if (f == 1) buff(m, MobEffects.REGENERATION, 65, 1);
        if (f == 2) buff(m, MobEffects.RESISTANCE, 70, 1);
        if (f == 3) buff(m, MobEffects.STRENGTH, 60, 0);
        if (hp < .55 && !m.getPersistentData().contains("court")) {
          m.getPersistentData().putInt("court", 1);
          for (int side : new int[] {-1, 1})
            Clans.spawn(l, m.blockPosition().offset(side * 2, 0, 0), 1, side < 0 ? 1 : 2);
        }
      }
      if (hp <= .55) buff(m, MobEffects.SPEED, 40, 0);
    }
  }
}
