package br.noctis;

import static br.noctis.Noctis.*;

import com.google.gson.JsonObject;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The verbs of the doctrines (docs/PROGRESSION.md "Verbs"): each tier II and III doctrine gives something new to do (on a kill, a dodge, an
 * art, a stance, a counter, an execution, a summon), telegraphed with a line over the hot bar, a sound and particles. The triggers and numbers
 * are data (tools/verb_data.py, read from doctrines.json); this class is the only place they run. Nothing is scanned every tick: all but the
 * stance and the dodge (one flag read a player a tick) run from events, and every area query goes through {@link SpellKit#foes} with a cap.
 *
 * <p>Damage a verb deals goes through {@link Spellcraft#hit} one tick later (never from inside the damage event that caused it), so friend
 * filtering, the caster's spell power and the per-hit ceiling apply; the numbers in the data are base damage, like an art's.
 */
final class Verbs {
  private Verbs() {}

  /** Dodge: a sneak pressed within this many ticks of sprinting. */
  static final int SPRINT_GRACE = 8;

  /** Everything a character's verbs remember between events. */
  static final class Mem {
    final Map<String, Long> ready = new HashMap<>();
    long kills, lastKill = -1000, streak;
    int frenzy;
    long frenzyUntil;
    long ambushUntil, resonanceUntil;
    float resonance;
    UUID mark;
    int markHits;
    long markUntil;
    int lastKind, order;
    long orderUntil;
    boolean smite;
    int still;
    Vec3 at = Vec3.ZERO;
    boolean sneaking;
    long sprinted = -1000;
  }

  private static final Map<UUID, Mem> MEM = new HashMap<>();
  /** Set while a verb's own damage is being dealt: a verb never triggers a verb. */
  private static boolean busy;

  static Mem mem(ServerPlayer p) {
    return MEM.computeIfAbsent(p.getUUID(), k -> new Mem());
  }

  static void forget(UUID id) {
    MEM.remove(id);
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Verbs::struck);
    bus.addListener(Verbs::outgoing);
    bus.addListener(LivingDamageEvent.Pre.class, Verbs::lethal);
    bus.addListener(LivingDamageEvent.Post.class, Verbs::dealt);
    bus.addListener(Verbs::died);
    bus.addListener(PlayerTickEvent.Post.class, Perf.w("Verbs.tick", Verbs::tick));
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent e) -> forget(e.getEntity().getUUID()));
  }

  // ------------------------------------------------------------------ which verbs a character has

  /** The numbers of the verb {@code id} if the character swore it in an open tier, else null. */
  static JsonObject of(ServerPlayer p, String id) {
    int pact = get(p, "path");
    if (pact < 1 || pact > 3) return null;
    int picks = Progress.geti(p, "doc"), open = ProgData.tiersOpen(Web.level(p));
    for (int t = 1; t < open; t++) {
      int o = ProgData.pick(picks, t);
      if (o >= 0 && o < 3 && ProgData.DOCTRINE[pact][t][o].id().equals(id)) return ProgData.DOCTRINE[pact][t][o].verb();
    }
    return null;
  }

  private static double n(JsonObject v, String k) {
    return v.has(k) ? v.get(k).getAsDouble() : 0;
  }

  private static boolean ready(ServerPlayer p, String id, int cooldown) {
    var m = mem(p);
    long t = now(p);
    if (m.ready.getOrDefault(id, 0L) > t) return false;
    m.ready.put(id, t + cooldown);
    return true;
  }

  // ------------------------------------------------------------------ helpers

  static boolean boss(LivingEntity t) {
    return t instanceof Dread.Boss || Sovereigns.boss(t) > 0 || t.getPersistentData().getIntOr("noctisTrial", 0) > 0;
  }

  /** The telegraph: the verb's name over the hot bar, a sound and a ring of particles. */
  static void cue(ServerPlayer p, String id, SoundEvent sound, ParticleOptions o, double radius) {
    var l = p.level();
    p.sendOverlayMessage(T.tr("§d✦ %s", ProgData.text("verb", id, "name")));
    l.playSound(null, p.blockPosition(), sound, SoundSource.PLAYERS, .7f, 1.1f);
    SpellKit.begin();
    SpellKit.ring(l, o, p.position(), radius, 18, .15);
  }

  /** One hit of a verb on a foe, one tick from now. */
  static void strike(ServerPlayer p, LivingEntity t, double base, Spellcraft.Element el) {
    SpellKit.later(p, 1, () -> hit(p, t, (float) base, el));
  }

  private static void hit(ServerPlayer p, LivingEntity t, float base, Spellcraft.Element el) {
    var art = Mastery.current();
    boolean was = busy;
    Mastery.end();
    busy = true;
    try {
      Spellcraft.hit(p, t, base, el);
    } finally {
      busy = was;
      if (art != null) Mastery.begin(p, art);
    }
  }

  /** Damage to every foe around a point (at most {@code cap}), one tick from now. */
  static void nova(ServerPlayer p, Vec3 at, double r, int cap, double base, Spellcraft.Element el) {
    for (var f : SpellKit.foes(p, at, r, cap)) strike(p, f, base, el);
  }

  private static void shove(LivingEntity from, LivingEntity t, double strength) {
    t.knockback(strength, from.getX() - t.getX(), from.getZ() - t.getZ());
    t.hurtMarked = true;
  }

  private static boolean blade(net.minecraft.world.damagesource.DamageSource s, ServerPlayer p) {
    return s.is(DamageTypes.PLAYER_ATTACK) && s.getDirectEntity() == p;
  }

  private static boolean shot(net.minecraft.world.damagesource.DamageSource s, ServerPlayer p) {
    return s.is(DamageTypeTags.IS_PROJECTILE) && s.getDirectEntity() != null && s.getDirectEntity() != p;
  }

  // ------------------------------------------------------------------ damage the player takes

  static void struck(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || get(p, "path") == 0 || !(e.getSource().getEntity() instanceof LivingEntity a) || a == p) return;
    var vigil = of(p, "last_watch");
    if (vigil != null && mem(p).still >= n(vigil, "hold")) e.setAmount((float) (e.getAmount() * (1 - n(vigil, "reduce"))));
    var rip = of(p, "silver_bulwark");
    if (rip != null && p.isShiftKeyDown() && ready(p, "silver_bulwark", (int) n(rip, "cooldown"))) {
      e.setAmount((float) (e.getAmount() * (1 - n(rip, "reduce"))));
      cue(p, "silver_bulwark", SoundEvents.ANVIL_LAND, ParticleTypes.END_ROD, 1.4);
      strike(p, a, n(rip, "base"), Spellcraft.Element.SILVER);
    }
  }

  /** The last word: after armour and ward, a blow that would kill meets Refuse Death; a blow that takes much health meets Retort. */
  static void lethal(LivingDamageEvent.Pre e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || get(p, "path") == 0 || e.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return;
    float taken = e.getNewDamage();
    var last = of(p, "unbroken");
    if (last != null && taken >= p.getHealth() + p.getAbsorptionAmount() && ready(p, "unbroken", (int) n(last, "cooldown"))) {
      e.setNewDamage(0);
      p.setHealth((float) Math.max(1, p.getMaxHealth() * n(last, "health")));
      SpellKit.later(p, 1, () -> SpellKit.shield(p, (float) (p.getMaxHealth() * n(last, "shield")), 200)); // after the blow has settled the absorption
      cue(p, "unbroken", SoundEvents.BEACON_ACTIVATE, ParticleTypes.TOTEM_OF_UNDYING, n(last, "radius"));
      for (var f : SpellKit.foes(p, p.position(), n(last, "radius"), 12)) {
        buff(f, MobEffects.SLOWNESS, 60, 3);
        shove(p, f, 1.1);
      }
      return;
    }
    var rt = of(p, "immortal_husk");
    if (rt != null && taken >= p.getMaxHealth() * n(rt, "threshold") && e.getSource().getEntity() instanceof LivingEntity && ready(p, "immortal_husk", (int) n(rt, "cooldown"))) {
      cue(p, "immortal_husk", Sounds.get("art.blood_impact"), SpellKit.tint(0xb0102a, 1.6f), n(rt, "radius"));
      for (var f : SpellKit.foes(p, p.position(), n(rt, "radius"), 8)) {
        shove(p, f, 1.0);
        strike(p, f, n(rt, "base"), Spellcraft.Element.BLOOD);
      }
      SpellKit.later(p, 1, () -> SpellKit.shield(p, (float) (p.getMaxHealth() * n(rt, "shield")), 120));
    }
  }

  // ------------------------------------------------------------------ damage the player deals

  static void outgoing(LivingIncomingDamageEvent e) {
    if (busy || !(e.getSource().getEntity() instanceof ServerPlayer p) || e.getEntity() == p || get(p, "path") == 0) return;
    var t = e.getEntity();
    var src = e.getSource();
    var m = mem(p);
    var ex = of(p, "sanguine_tyrant");
    if (ex != null && boss(t) && t.getHealth() < t.getMaxHealth() * n(ex, "bossBelow")) e.setAmount((float) (e.getAmount() * (1 + n(ex, "bossBonus"))));
    if (blade(src, p)) {
      var step = of(p, "eternal_night");
      if (step != null && m.ambushUntil > now(p)) {
        m.ambushUntil = 0;
        e.setAmount((float) (e.getAmount() * (1 + n(step, "bonus"))));
        SpellKit.begin();
        SpellKit.dust(p.level(), ParticleTypes.CRIT, t.getX(), t.getY() + 1, t.getZ(), 24, .4, .5, .4, .3);
        p.level().playSound(null, t.blockPosition(), SoundEvents.PLAYER_ATTACK_CRIT, SoundSource.PLAYERS, 1, .7f);
      }
    }
  }

  static void dealt(LivingDamageEvent.Post e) {
    if (busy || !(e.getSource().getEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0 || get(p, "path") == 0) return;
    var t = e.getEntity();
    var src = e.getSource();
    if (t == p || !Spellcraft.foe(p, t)) return;
    boolean blade = blade(src, p), shot = shot(src, p);
    var m = mem(p);
    var ex = of(p, "sanguine_tyrant");
    if (ex != null && !boss(t) && t.isAlive() && t.getHealth() <= t.getMaxHealth() * n(ex, "below")) execute(p, t);
    if (blade) {
      var res = of(p, "elder_mind");
      if (res != null && m.resonanceUntil > now(p)) {
        m.resonanceUntil = 0;
        double base = n(res, "base") + n(res, "perCost") * m.resonance;
        cue(p, "elder_mind", SoundEvents.AMETHYST_BLOCK_RESONATE, SpellKit.tint(0xa76bff, 1.6f), n(res, "radius"));
        nova(p, t.position(), n(res, "radius"), (int) n(res, "max"), base, Spellcraft.Element.ARCANE);
      }
      var fr = of(p, "bloodmoon_frenzy");
      if (fr != null && m.frenzy >= n(fr, "max") && m.frenzyUntil > now(p)) {
        double rake = Math.min(12, e.getHealthDamage() / Math.max(1, Spellcraft.powerMult(p)) * n(fr, "share"));
        int hits = 0;
        for (var f : SpellKit.foes(p, t.position(), n(fr, "radius"), (int) n(fr, "targets") + 1)) {
          if (f == t || hits++ >= n(fr, "targets")) continue;
          strike(p, f, rake, Spellcraft.Element.PHYS);
          SpellKit.begin();
          SpellKit.dust(p.level(), ParticleTypes.SWEEP_ATTACK, f.getX(), f.getY() + 1, f.getZ(), 1, 0, 0, 0, 0);
        }
      }
    }
    if (blade || shot) {
      var mq = of(p, "deadeye_doctrine");
      if (mq != null) {
        if (!t.getUUID().equals(m.mark) || m.markUntil < now(p)) {
          m.mark = t.getUUID();
          m.markHits = 0;
        }
        m.markUntil = now(p) + (int) n(mq, "window");
        if (++m.markHits >= n(mq, "hits")) {
          m.markHits = 0;
          cue(p, "deadeye_doctrine", SoundEvents.PLAYER_ATTACK_CRIT, SpellKit.tint(0xdfe8ff, 1.5f), 1);
          SpellKit.begin();
          SpellKit.dust(p.level(), ParticleTypes.ENCHANTED_HIT, t.getX(), t.getY() + 1, t.getZ(), 30, .4, .6, .4, .4);
          strike(p, t, n(mq, "base"), Spellcraft.Element.SILVER);
        } else {
          SpellKit.begin();
          SpellKit.ring(p.level(), SpellKit.tint(0xdfe8ff, .9f), t.position().add(0, t.getBbHeight() + .2, 0), .3, 6 * m.markHits, 0);
        }
      }
      var order = of(p, "hand_of_the_order");
      if (order != null) order(p, t, order, blade ? 1 : 2);
    }
  }

  /** Order: a hit of the other kind is one turn; after the last turn the next hit is the smite. */
  static void order(ServerPlayer p, LivingEntity t, JsonObject v, int kind) {
    var m = mem(p);
    if (m.orderUntil < now(p)) {
      m.order = 0;
      m.lastKind = 0;
      m.smite = false;
    }
    m.orderUntil = now(p) + (int) n(v, "window");
    if (m.smite) {
      m.smite = false;
      m.order = 0;
      cue(p, "hand_of_the_order", SoundEvents.BEACON_POWER_SELECT, ParticleTypes.END_ROD, 2);
      SpellKit.begin();
      for (int i = 0; i < 8; i++) SpellKit.dust(p.level(), ParticleTypes.END_ROD, t.getX(), t.getY() + i * .5, t.getZ(), 4, .1, .1, .1, .02);
      strike(p, t, n(v, "base"), Spellcraft.Element.HOLY);
      p.heal((float) (p.getMaxHealth() * n(v, "heal")));
    } else if (m.lastKind != 0 && m.lastKind != kind && ++m.order >= n(v, "turns")) {
      m.smite = true;
      p.sendOverlayMessage(T.tr("§eThe Order is ready: your next hit smites"));
      p.level().playSound(null, p.blockPosition(), Sounds.get("ui.art_equip"), SoundSource.PLAYERS, .8f, 1.6f);
    }
    m.lastKind = kind;
  }

  private static void execute(ServerPlayer p, LivingEntity t) {
    SpellKit.later(p, 1, () -> {
      if (!t.isAlive()) return;
      var l = p.level();
      l.playSound(null, t.blockPosition(), SoundEvents.ANVIL_LAND, SoundSource.PLAYERS, .35f, .6f);
      SpellKit.begin();
      SpellKit.dust(l, SpellKit.tint(0x8a0018, 2f), t.getX(), t.getY() + 1, t.getZ(), 30, .3, .7, .3, .05);
      p.sendOverlayMessage(T.tr("§d✦ %s", ProgData.text("verb", "sanguine_tyrant", "name")));
      boolean was = busy;
      busy = true;
      try {
        t.invulnerableTime = 0;
        t.hurtServer(l, p.damageSources().indirectMagic(p, p), (float) (t.getHealth() * Might.virtualScale(t) * 4 + 20));
      } finally {
        busy = was;
      }
    });
  }

  // ------------------------------------------------------------------ kills

  static void died(LivingDeathEvent e) {
    if (e.getSource().getEntity() instanceof ServerPlayer p && get(p, "path") != 0 && e.getEntity() instanceof Enemy) kill(p, e.getEntity());
  }

  static void kill(ServerPlayer p, LivingEntity victim) {
    var m = mem(p);
    long t = now(p);
    var thrall = of(p, "dominion");
    if (thrall != null && ready(p, "dominion", (int) n(thrall, "cooldown"))) {
      cue(p, "dominion", SoundEvents.BEACON_ACTIVATE, SpellKit.tint(0x5a0a3a, 1.6f), 1.5);
      SpellKit.later(p, 1, () -> Minions.spawn(p, "shadow_clone", 0, 1, (int) n(thrall, "life"), 1f));
    }
    var tide = of(p, "crimson_sovereign");
    if (tide != null) {
      m.streak = t - m.lastKill <= n(tide, "window") ? m.streak + 1 : 1;
      if (m.streak >= n(tide, "every")) {
        m.streak = 0;
        cue(p, "crimson_sovereign", Sounds.get("art.blood_impact"), SpellKit.tint(0xe51839, 2f), n(tide, "radius"));
        SpellCue.send(p, new SpellCue(SpellCue.Style.WAVE, 0xe51839, 0, p.position(), p.position(), (float) n(tide, "radius")));
        nova(p, p.position(), n(tide, "radius"), (int) n(tide, "max"), n(tide, "base"), Spellcraft.Element.BLOOD);
        p.heal((float) (p.getMaxHealth() * n(tide, "heal")));
      }
    }
    var fr = of(p, "bloodmoon_frenzy");
    if (fr != null) {
      m.frenzy = m.frenzyUntil > t ? (int) Math.min(n(fr, "max"), m.frenzy + 1) : 1;
      m.frenzyUntil = t + (int) n(fr, "window");
      buff(p, MobEffects.SPEED, (int) n(fr, "window"), m.frenzy >= 3 ? 1 : 0);
      buff(p, MobEffects.HASTE, (int) n(fr, "window"), m.frenzy >= n(fr, "max") ? 1 : 0);
      p.sendOverlayMessage(T.tr("§c✦ Frenzy %s", m.frenzy));
      if (m.frenzy == (int) n(fr, "max")) cue(p, "bloodmoon_frenzy", SoundEvents.BEACON_POWER_SELECT, SpellKit.tint(0xff5030, 1.6f), 2);
    }
    var pack = of(p, "spirit_of_the_pack");
    if (pack != null && ++m.kills % (int) n(pack, "every") == 0) {
      int count = (int) n(pack, "count");
      cue(p, "spirit_of_the_pack", Sounds.get("art.shadowstep"), SpellKit.tint(0x7ae8ff, 1.6f), 2);
      SpellKit.later(p, 1, () -> {
        for (int i = 0; i < count; i++) Minions.spawn(p, "spirit_wolf", i, count, (int) n(pack, "life"), 1f);
      });
    }
    m.lastKill = t;
  }

  // ------------------------------------------------------------------ arts

  /** Called by {@link Mastery#gain} for every cast that went through. */
  static void art(ServerPlayer p, Arts.Art a) {
    if (get(p, "path") == 0) return;
    var m = mem(p);
    var res = of(p, "elder_mind");
    if (res != null && ready(p, "elder_mind", (int) n(res, "cooldown"))) {
      m.resonanceUntil = now(p) + (int) n(res, "window");
      m.resonance = Arts.cost(p, a);
      p.sendOverlayMessage(T.tr("§dYour blood resonates: strike with the blade"));
    }
    var howl = of(p, "howl_of_storms");
    if (howl != null) {
      var foes = SpellKit.foes(p, p.position(), n(howl, "radius"), (int) n(howl, "targets"));
      if (!foes.isEmpty() && ready(p, "howl_of_storms", (int) n(howl, "cooldown"))) {
        cue(p, "howl_of_storms", Sounds.get("art.blood_impact"), SpellKit.tint(0x8ad0ff, 1.6f), 2);
        for (var f : foes) {
          SpellKit.begin();
          for (int i = 0; i < 10; i++) SpellKit.dust(p.level(), ParticleTypes.ELECTRIC_SPARK, f.getX(), f.getY() + 4 - i * .4, f.getZ(), 3, .12, .1, .12, .02);
          p.level().playSound(null, f.blockPosition(), SoundEvents.LIGHTNING_BOLT_IMPACT, SoundSource.PLAYERS, .5f, 1.4f);
          strike(p, f, n(howl, "base"), Spellcraft.Element.STORM);
        }
      }
    }
    var traps = of(p, "master_of_traps");
    if (traps != null && ready(p, "master_of_traps", (int) n(traps, "cooldown"))) {
      var c = SpellKit.ground(p, 16);
      cue(p, "master_of_traps", Sounds.get("ui.art_equip"), SpellKit.tint(0xc8a050, 1.4f), 2);
      int count = (int) n(traps, "count");
      for (int i = 0; i < count; i++) {
        double ang = i * Math.PI * 2 / count;
        var at = c.add(Math.cos(ang) * 2.2, 0, Math.sin(ang) * 2.2);
        SpellKit.snare(p, at, (float) n(traps, "radius"), (int) n(traps, "life"), 0xc8a050, f -> Spellcraft.foe(p, f), f -> {
          buff(f, MobEffects.SLOWNESS, 60, 3);
          hit(p, f, (float) n(traps, "base"), Spellcraft.Element.SILVER);
        });
      }
    }
  }

  // ------------------------------------------------------------------ dodge and stances

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || get(p, "path") == 0) return;
    var m = mem(p);
    if (p.isSprinting()) m.sprinted = now(p);
    boolean sneak = p.isShiftKeyDown();
    if (sneak && !m.sneaking && now(p) - m.sprinted <= SPRINT_GRACE) dodge(p);
    m.sneaking = sneak;
    if (p.tickCount % 5 != 2) return;
    boolean moved = p.position().distanceToSqr(m.at) > .02;
    m.at = p.position();
    stance(p, moved ? 0 : 5);
  }

  /** {@code stillFor} ticks more without moving (0: the character moved). Runs the two stances. */
  static void stance(ServerPlayer p, int stillFor) {
    var m = mem(p);
    m.still = stillFor == 0 ? 0 : m.still + stillFor;
    if (m.still == 0) return;
    var vigil = of(p, "last_watch");
    if (vigil != null && m.still >= n(vigil, "hold")) {
      if (m.still - 5 < n(vigil, "hold")) cue(p, "last_watch", SoundEvents.BEACON_ACTIVATE, ParticleTypes.END_ROD, n(vigil, "radius"));
      if (m.still % 20 == 0) {
        SpellKit.begin();
        SpellKit.ring(p.level(), SpellKit.tint(0xdfe8ff, 1f), p.position(), n(vigil, "radius"), 24, .1);
        nova(p, p.position(), n(vigil, "radius"), (int) n(vigil, "targets"), n(vigil, "base"), Spellcraft.Element.SILVER);
      }
    }
    var well = of(p, "lunar_warden");
    if (well != null && p.isShiftKeyDown() && m.still >= n(well, "hold") && ready(p, "lunar_warden", (int) n(well, "cooldown"))) moonwell(p, well);
  }

  private static void moonwell(ServerPlayer p, JsonObject v) {
    var at = p.position();
    double r = n(v, "radius");
    cue(p, "lunar_warden", SoundEvents.AMETHYST_BLOCK_RESONATE, SpellKit.tint(0x9ab8ff, 1.6f), r);
    SpellKit.field(p, at, (float) r, (int) n(v, "life"), 20, f -> {
      SpellKit.begin();
      SpellKit.ring(f.level, SpellKit.tint(0x9ab8ff, 1.3f), f.at, r, 28, .1);
      SpellKit.dust(f.level, ParticleTypes.END_ROD, f.at.x, f.at.y + .2, f.at.z, 8, r / 2, .1, r / 2, .02);
      for (var ally : f.level.getEntitiesOfClass(LivingEntity.class, new net.minecraft.world.phys.AABB(f.at, f.at).inflate(r),
          x -> x == p || x instanceof Minions.Minion mm && p.getUUID().equals(mm.owner) || x instanceof ServerPlayer o && !Spellcraft.foe(p, o)))
        ally.heal((float) (ally.getMaxHealth() * n(v, "heal")));
    });
  }

  /** A sneak pressed while sprinting. */
  static void dodge(ServerPlayer p) {
    var step = of(p, "eternal_night");
    if (step != null && ready(p, "eternal_night", (int) n(step, "cooldown"))) {
      var from = p.position();
      SpellKit.begin();
      SpellKit.dust(p.level(), ParticleTypes.LARGE_SMOKE, from.x, from.y + 1, from.z, 24, .3, .6, .3, .02);
      SpellKit.lunge(p, n(step, "dist"));
      buff(p, MobEffects.INVISIBILITY, (int) n(step, "hidden"), 0);
      mem(p).ambushUntil = now(p) + (int) n(step, "window");
      cue(p, "eternal_night", Sounds.get("art.shadowstep"), ParticleTypes.LARGE_SMOKE, 1);
    }
    var pounce = of(p, "primal_apex");
    if (pounce != null) {
      var t = SpellKit.pick(p, p.getLookAngle(), n(pounce, "range"));
      if (t != null && ready(p, "primal_apex", (int) n(pounce, "cooldown"))) pounce(p, t, pounce);
    }
    var charge = of(p, "artificer");
    if (charge != null && ready(p, "artificer", (int) n(charge, "cooldown"))) {
      var at = p.position();
      var look = p.getLookAngle();
      p.push(-look.x * n(charge, "back") * .25, .25, -look.z * n(charge, "back") * .25);
      p.hurtMarked = true;
      cue(p, "artificer", Sounds.get("art.shadowstep"), SpellKit.tint(0xc8a050, 1.4f), 1);
      SpellKit.snare(p, at, (float) n(charge, "radius"), (int) n(charge, "life"), 0xff8a30, f -> Spellcraft.foe(p, f), f -> {
        buff(f, MobEffects.SLOWNESS, 60, 3);
        f.igniteForSeconds(4);
        SpellKit.begin();
        SpellKit.dust((net.minecraft.server.level.ServerLevel) f.level(), ParticleTypes.FLAME, f.getX(), f.getY() + .5, f.getZ(), 30, .5, .3, .5, .08);
        f.level().playSound(null, f.blockPosition(), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.PLAYERS, .6f, 1.4f);
        hit(p, f, (float) n(charge, "base"), Spellcraft.Element.FIRE);
      });
    }
  }

  private static void pounce(ServerPlayer p, LivingEntity t, JsonObject v) {
    var dir = t.position().subtract(p.position()).multiply(1, 0, 1);
    var to = dir.lengthSqr() > 1 ? t.position().subtract(dir.normalize().scale(1.4)) : p.position();
    var l = p.level();
    var box = p.getDimensions(p.getPose()).makeBoundingBox(to);
    if (!l.noCollision(p, box) || l.getBlockState(BlockPos.containing(to.x, to.y - 1, to.z)).isAir()) to = t.position();
    SpellKit.streak(l, 0xff6a30, p.position().add(0, 1, 0), to.add(0, 1, 0));
    p.teleportTo(to.x, to.y, to.z);
    p.fallDistance = 0;
    cue(p, "primal_apex", SoundEvents.GENERIC_EXPLODE.value(), SpellKit.tint(0xff6a30, 1.8f), n(v, "radius"));
    for (var f : SpellKit.foes(p, to, n(v, "radius"), (int) n(v, "max"))) {
      f.push(0, .5, 0);
      f.hurtMarked = true;
      strike(p, f, n(v, "base"), Spellcraft.Element.PHYS);
    }
  }

  /** The verbs a character holds now, by id (screens of tests). */
  static List<String> held(ServerPlayer p) {
    var out = new java.util.ArrayList<String>();
    int pact = get(p, "path");
    if (pact < 1 || pact > 3) return out;
    for (int t = 1; t < 3; t++)
      for (int o = 0; o < 3; o++)
        if (of(p, ProgData.DOCTRINE[pact][t][o].id()) != null) out.add(ProgData.DOCTRINE[pact][t][o].id());
    return out;
  }
}
