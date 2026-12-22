package br.noctis;

import static br.noctis.Noctis.*;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingSwapItemsEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The Ultimate Art of each pact, the prize of the first Capstone Trial ({@link Capstones}): charged by blows and kills, released by sneaking and
 * swapping hands (or {@code /noctis ultimate}). Vampire <b>Red Eclipse</b> (a drinking dark that follows), werewolf <b>Primal Moon</b> (grow,
 * hit harder, every blow a shockwave), hunter <b>Dawn Judgement</b> (waves of silver light on every foe in sight). Trial ranks II and III
 * make them longer and add a wave.
 */
final class Ultimate {
  private Ultimate() {}

  static final int FULL = 100, PER_HIT = 3, PER_KILL = 6, COOLDOWN = 900;
  static final double RANK_CHARGE = 1.3;
  static final String[] NAMES = {"", T.n("Red Eclipse"), T.n("Primal Moon"), T.n("Dawn Judgement")};

  private static final class State {
    double charge;
    long ready, moonUntil;
    boolean told;
  }

  private static final Map<UUID, State> STATE = new HashMap<>();
  private static boolean busy;

  private static State state(ServerPlayer p) {
    return STATE.computeIfAbsent(p.getUUID(), k -> new State());
  }

  static Component name(int pact) {
    return T.tr(NAMES[Math.clamp(pact, 1, 3)]);
  }

  /** Empties the charge and the rest (the preview client stages the same player twice). */
  static void forget(UUID id) {
    STATE.remove(id);
  }

  static double charge(ServerPlayer p) {
    return state(p).charge;
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(LivingDamageEvent.Post.class, Ultimate::dealt);
    bus.addListener(Ultimate::died);
    bus.addListener(LivingSwapItemsEvent.Hands.class, Ultimate::swap);
    bus.addListener(PlayerTickEvent.Post.class, Perf.w("Ultimate.tick", Ultimate::tick));
    bus.addListener(net.neoforged.neoforge.event.RegisterCommandsEvent.class, e -> e.getDispatcher().register(net.minecraft.commands.Commands.literal("noctis")
        .then(net.minecraft.commands.Commands.literal("ultimate").executes(c -> fire(c.getSource().getPlayerOrException()) ? 1 : 0))));
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent e) -> {
      if (e.getEntity() instanceof ServerPlayer p) {
        calm(p);
        STATE.remove(p.getUUID());
      }
    });
  }

  static void gain(ServerPlayer p, double n) {
    if (Capstones.won(p) <= 0 || get(p, "path") == 0) return;
    var s = state(p);
    s.charge = Math.min(FULL, s.charge + n * (Capstones.won(p) >= 2 ? RANK_CHARGE : 1));
    if (s.charge >= FULL && !s.told) {
      s.told = true;
      p.sendOverlayMessage(T.tr("§6✦ %s is ready: sneak and swap hands", name(get(p, "path"))));
      p.level().playSound(null, p.blockPosition(), SoundEvents.BEACON_POWER_SELECT, SoundSource.PLAYERS, .8f, 1.5f);
    }
  }

  static void dealt(LivingDamageEvent.Post e) {
    if (busy || !(e.getSource().getEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0 || e.getEntity() == p || get(p, "path") == 0) return;
    var src = e.getSource();
    boolean blade = src.is(DamageTypes.PLAYER_ATTACK) && src.getDirectEntity() == p;
    boolean shot = src.is(DamageTypeTags.IS_PROJECTILE) && src.getDirectEntity() != p;
    if (!blade && !shot || !Spellcraft.foe(p, e.getEntity())) return;
    gain(p, PER_HIT);
    var s = STATE.get(p.getUUID());
    if (blade && s != null && s.moonUntil > now(p)) {
      var t = e.getEntity();
      SpellKit.begin();
      SpellKit.ring(p.level(), SpellKit.tint(0xc8d8ff, 1.6f), t.position(), 3.5, 20, .2);
      for (var f : SpellKit.foes(p, t.position(), 3.5, 6)) if (f != t) strike(p, f, 7, Spellcraft.Element.PHYS);
    }
  }

  static void died(LivingDeathEvent e) {
    if (e.getSource().getEntity() instanceof ServerPlayer p && e.getEntity() instanceof net.minecraft.world.entity.monster.Enemy) gain(p, PER_KILL);
  }

  static void swap(LivingSwapItemsEvent.Hands e) {
    if (e.getEntity() instanceof ServerPlayer p && p.isShiftKeyDown() && get(p, "path") != 0 && Capstones.won(p) > 0) {
      e.setCanceled(true);
      fire(p);
    }
  }

  private static void strike(ServerPlayer p, net.minecraft.world.entity.LivingEntity t, double base, Spellcraft.Element el) {
    SpellKit.later(p, 1, () -> {
      var art = Mastery.current();
      Mastery.end();
      boolean was = busy;
      busy = true;
      try {
        Spellcraft.hit(p, t, (float) base, el);
      } finally {
        busy = was;
        if (art != null) Mastery.begin(p, art);
      }
    });
  }

  static boolean fire(ServerPlayer p) {
    int rank = Capstones.won(p), pact = get(p, "path");
    if (rank <= 0 || pact == 0) {
      say(p, T.tr("§7Win a Capstone Trial to learn an Ultimate Art."));
      return false;
    }
    var s = state(p);
    if (s.charge < FULL || s.ready > now(p)) {
      p.sendOverlayMessage(T.tr("§7%s: charge %s%%, rest %s s", name(pact), (int) s.charge, Math.max(0, (s.ready - now(p) + 19) / 20)));
      return false;
    }
    s.charge = 0;
    s.told = false;
    s.ready = now(p) + COOLDOWN;
    var l = p.level();
    Progress.play(p, name(pact).copy().withStyle(net.minecraft.ChatFormatting.LIGHT_PURPLE), Component.empty(), .6f);
    switch (pact) {
      case 1 -> {
        int ticks = 160 + 40 * (rank - 1);
        buff(p, MobEffects.SPEED, ticks, 1);
        SpellKit.field(p, p.position(), 12, ticks, 10, f -> {
          f.at = p.position();
          SpellKit.begin();
          SpellKit.ring(l, SpellKit.tint(0x8a0018, 2.2f), f.at, 12, 48, 2.5);
          SpellKit.dust(l, ParticleTypes.LARGE_SMOKE, f.at.x, f.at.y + 4, f.at.z, 20, 5, .5, 5, .01);
          int hit = 0;
          for (var foe : SpellKit.foes(p, f.at, 12, 8)) {
            SpellKit.streak(l, 0xb0102a, foe.position().add(0, 1, 0), p.position().add(0, 1, 0));
            strike(p, foe, 5, Spellcraft.Element.BLOOD);
            hit++;
          }
          if (hit > 0) p.heal(p.getMaxHealth() * Math.min(.06f, .02f * hit));
        });
      }
      case 2 -> {
        int ticks = 200 + 40 * (rank - 1);
        s.moonUntil = now(p) + ticks;
        modify(p, Attributes.SCALE, "ult_scale", .35, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
        modify(p, Attributes.ATTACK_DAMAGE, "ult_claws", .3, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
        buff(p, MobEffects.SPEED, ticks, 1);
        l.playSound(null, p.blockPosition(), SoundEvents.BEACON_ACTIVATE, SoundSource.PLAYERS, 2, .5f);
        l.sendParticles(ParticleTypes.END_ROD, p.getX(), p.getY() + 2, p.getZ(), 80, .5, 2, .5, .15);
      }
      default -> {
        int waves = 3 + (rank >= 3 ? 1 : 0);
        for (int w = 0; w < waves; w++) SpellKit.later(p, 1 + w * 20, () -> {
          SpellKit.begin();
          l.playSound(null, p.blockPosition(), SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.PLAYERS, 2, 1.3f);
          for (var foe : SpellKit.foes(p, p.position(), 16, 16)) {
            for (int i = 0; i < 12; i++) SpellKit.dust(l, ParticleTypes.END_ROD, foe.getX(), foe.getY() + i * .6, foe.getZ(), 2, .15, .1, .15, .01);
            strike(p, foe, rank >= 2 ? 20 : 16, Spellcraft.Element.HOLY);
          }
        });
      }
    }
    return true;
  }

  private static void modify(ServerPlayer p, net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> a, String id, double v, AttributeModifier.Operation op) {
    Bloodline.modifier(p, a, id, v, op);
  }

  /** Takes back the body of the Primal Moon. */
  static void calm(ServerPlayer p) {
    modify(p, Attributes.SCALE, "ult_scale", 0, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
    modify(p, Attributes.ATTACK_DAMAGE, "ult_claws", 0, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 10 != 3) return;
    var s = STATE.get(p.getUUID());
    if (s != null && s.moonUntil != 0 && s.moonUntil <= now(p)) {
      s.moonUntil = 0;
      calm(p);
    }
  }
}
