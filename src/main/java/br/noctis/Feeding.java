package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.Items;

final class Feeding {
  static int capacity(LivingEntity m) {
    if (!(m instanceof Animal || m instanceof Villager || m instanceof Monster)
        || m instanceof Dread.Boss
        || m instanceof Hall.Manifest
        || m.is(net.minecraft.tags.EntityTypeTags.UNDEAD)) return 0;
    return Math.clamp(
        Math.round(
            6 + m.getBbWidth() * m.getBbHeight() * 18 + Math.min(80, m.getMaxHealth()) * .65f),
        8,
        140);
  }

  static int stock(LivingEntity m, long time) {
    var d = m.getPersistentData();
    return Math.clamp(
        d.getIntOr("noctisBlood", capacity(m))
            + Math.max(0, time - d.getLongOr("noctisDrain", time)) / 60,
        0,
        capacity(m));
  }

  static boolean start(ServerPlayer p, LivingEntity m) {
    if (get(p, "feeding") != 0
        || capacity(m) == 0
        || p.isSpectator()
        || !m.isAlive()
        || p.distanceToSqr(m) > 16
        || !p.hasLineOfSight(m)) return false;
    if (stock(m, now(p)) < 5) {
      p.sendOverlayMessage(T.tr("Blood depleted • Allow the prey to recover"));
      return true;
    }
    put(p, "feeding", m.getId() + 1);
    data(p).putString("prey", m.getStringUUID());
    data(p).putLong("biteStart", now(p));
    p.level()
        .playSound(
            null,
            p.blockPosition(),
            Sounds.get("vampire.feed"),
            net.minecraft.sounds.SoundSource.PLAYERS,
            .85f,
            1);
    Ledger.fx(p, 6);
    p.swing(net.minecraft.world.InteractionHand.MAIN_HAND, true);
    return true;
  }

  static void tick(ServerPlayer p) {
    int target = get(p, "feeding");
    if (target == 0) return;
    var l = p.level();
    long t = now(p) - data(p).getLongOr("biteStart", 0);
    if (get(p, "path") != 1
        || !p.isAlive()
        || p.isSpectator()
        || !p.getMainHandItem().isEmpty()
        || t > 24
        || t < 0
        || !(l.getEntity(target - 1) instanceof LivingEntity m)
        || !m.getStringUUID().equals(data(p).getStringOr("prey", ""))
        || !m.isAlive()
        || p.distanceToSqr(m) > 16
        || !p.hasLineOfSight(m)) {
      put(p, "feeding", 0);
      Ledger.fx(p, 7);
      return;
    }
    if (t < 24) {
      var a = m.getEyePosition().add(0, -m.getBbHeight() * .15, 0);
      var b = p.getEyePosition().add(p.getLookAngle().scale(.35)).add(0, -.18, 0);
      for (int i = 0; i < 3; i++) {
        double k = ((t + i * 4) % 12) / 12., arc = Math.sin(Math.PI * k);
        var v =
            a.lerp(b, k).add(.10 * arc * Math.cos(t * .6), .23 * arc, .1 * arc * Math.sin(t * .6));
        l.sendParticles(
            new DustParticleOptions(i == 0 ? 0xff4152 : 0x940c2a, .49f),
            v.x,
            v.y,
            v.z,
            1,
            .012,
            .012,
            .012,
            0);
      }
      if (t % 6 == 0)
        p.sendOverlayMessage(T.tr("§cFeeding  %s", "◆".repeat(1 + (int) t / 6)));
      return;
    }
    put(p, "feeding", 0);
    int left = stock(m, now(p)), amount = Math.min(left, Math.min(44, (capacity(m) + 1) / 2));
    if (amount < 5 || !m.hurtServer(l, p.damageSources().playerAttack(p), 4)) return;
    m.getPersistentData().putInt("noctisBlood", left - amount);
    m.getPersistentData().putLong("noctisDrain", now(p));
    data(p).putLong("bite", now(p) + 100);
    int bonus = Veil.fed(p, m);
    OathStanding.fed(p, m);
    boolean bottle = p.getOffhandItem().is(Items.GLASS_BOTTLE);
    int before = get(p, "power");
    if (bottle) {
      Foundry.consume(p, p.getOffhandItem());
      Foundry.reward(p, Foundry.item("blood_vial"));
    } else gain(p, amount + (skill(p, 0) ? amount / 2 : 0) + bonus);
    p.heal(skill(p, 1) ? 5 : 2);
    if (skill(p, 4)) buff(p, net.minecraft.world.effect.MobEffects.SPEED, 120, 1);
    Deeds.award(p, "feed");
    Quests.onFeed(p, m);
    p.sendOverlayMessage(
        bottle
            ? T.tr("§cBlood Vial §7• %s/%s remaining", left - amount, capacity(m))
            : T.tr("§c+%s Blood §7• %s/%s remaining", get(p, "power") - before, left - amount, capacity(m)));
  }
}
