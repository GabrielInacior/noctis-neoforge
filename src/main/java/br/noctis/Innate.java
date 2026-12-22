package br.noctis;

import static br.noctis.Noctis.*;
import static net.minecraft.world.effect.MobEffects.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import br.noctis.Spellcraft.Element;

/**
 * The fifteen innate powers (five for each pact), docs/POWERS.md. Every one works with or without something to aim at: a
 * wave, bolt, dash or leap goes where you point and does its work where it lands; a ground spell lands at the crosshair; a
 * buff or barrier needs no target at all. {@link Powers} pays the cost and keeps the cooldown; this class shapes the cast.
 * All damage goes through {@link Spellcraft#hit}, so friends are never hurt and the player's level and power hook apply.
 */
final class Innate {
  private Innate() {}

  static void init() {
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Innate.tick", Innate::tick));
  }

  /** Casts power {@code slot} of pact {@code f}; returns the creatures struck at once (delayed ones are struck later). */
  static List<LivingEntity> cast(ServerPlayer p, int f, int slot, int tree) {
    SpellKit.begin();
    double reach = (Powers.has(tree, 14) ? 2 : 0) + Bloodline.artReach(p);
    return switch (f * 10 + slot) {
      case 10 -> bloodTide(p, reach);
      case 11 -> nightRush(p, reach);
      case 12 -> gloom(p, reach);
      case 13 -> crimsonWard(p);
      case 14 -> soulHarvest(p, reach);
      case 20 -> rendingHowl(p, reach);
      case 21 -> pounce(p, reach);
      case 22 -> frostRoar(p, reach);
      case 23 -> ironHide(p);
      case 24 -> moonquake(p, reach);
      case 30 -> sunburst(p, reach);
      case 31 -> windStep(p, reach);
      case 32 -> inquest(p, reach);
      case 33 -> sanctuary(p, reach);
      case 34 -> judgment(p, reach);
      default -> List.of();
    };
  }

  // ------------------------------------------------------------------ helpers

  static float power(ServerPlayer p) {
    return Spellcraft.powerMult(p);
  }

  static void snd(ServerLevel l, Vec3 at, SoundEvent e, float vol, float pitch) {
    l.playSound(null, at.x, at.y, at.z, e, SoundSource.PLAYERS, vol, pitch);
  }

  static void cue(ServerPlayer p, SpellCue.Style st, Vec3 a, Vec3 b, double r) {
    int line = Bloodline.line(p);
    int fam = line >= 0 ? line : Bloodline.first(get(p, "path"));
    SpellCue.send(p, new SpellCue(st, Bloodline.LINES[fam].hue(), fam, a, b, (float) Math.clamp(r, .2, 20)));
  }

  /** A cue in an explicit colour (the layered styles are drawn in the colour of the power, not of the bloodline). */
  static void cueC(ServerPlayer p, SpellCue.Style st, int color, Vec3 a, Vec3 b, double r) {
    SpellCue.coloured(p, st, color, a, b, r);
  }

  /** Where a projectile that flies from {@code from} to {@code to} stops: at the first foe within {@code radius} of the line, else at {@code to}. */
  static Vec3 stopAt(ServerPlayer p, Vec3 from, Vec3 to, double radius) {
    var d = to.subtract(from);
    double len = d.length();
    if (len < 1e-3) return to;
    var u = d.scale(1 / len);
    for (double s = 0; s <= len; s += 1) {
      var v = from.add(u.scale(s));
      if (!SpellKit.foes(p, v, radius, 1).isEmpty()) return v;
    }
    return to;
  }

  static void shove(LivingEntity m, Vec3 from, double out, double up) {
    var v = m.position().subtract(from);
    v = new Vec3(v.x, 0, v.z);
    v = v.lengthSqr() < 1e-4 ? new Vec3(0, 0, 0) : v.normalize();
    m.push(v.x * out, up, v.z * out);
    m.hurtMarked = true;
  }

  static void bleed(ServerPlayer p, LivingEntity m, int ticks) {
    m.getPersistentData().putLong("noctisBleed", m.level().getGameTime() + ticks);
    m.getPersistentData().putString("noctisBleedBy", p.getStringUUID());
  }

  static ParticleOptions debris(ServerLevel l, Vec3 at) {
    var state = l.getBlockState(BlockPos.containing(at.x, at.y - .5, at.z));
    if (state.isAir()) state = net.minecraft.world.level.block.Blocks.DIRT.defaultBlockState();
    return new BlockParticleOption(ParticleTypes.BLOCK, state);
  }

  /** A crescent of particles across the direction of travel. */
  static void crescent(ServerLevel l, ParticleOptions o, Vec3 pos, Vec3 dir, double halfWidth, int points) {
    var side = dir.cross(new Vec3(0, 1, 0));
    side = side.lengthSqr() < 1e-4 ? new Vec3(1, 0, 0) : side.normalize();
    for (int k = -points; k <= points; k++) {
      double u = (double) k / points;
      double w = u * halfWidth, back = Math.abs(u) * halfWidth * .45;
      SpellKit.dust(l, o, pos.x + side.x * w - dir.x * back, pos.y + (1 - Math.abs(u)) * .3, pos.z + side.z * w - dir.z * back, 1, .02, .02, .02, 0);
    }
  }

  // ------------------------------------------------------------------ vampires

  /** Blood Tide: a crest of blood races forward, pierces everything in a wide line, and breaks where it ends. */
  static List<LivingEntity> bloodTide(ServerPlayer p, double reach) {
    var l = p.level();
    var dir = SpellKit.assist(p, p.getLookAngle(), 14 + reach);
    var from = p.getEyePosition().add(dir.scale(.8)).add(0, -.7, 0);
    var end = SpellKit.clip(p, from, dir, 13 + reach);
    var blood = SpellKit.tint(0xb0102a, 2.1f);
    var struck = new ArrayList<LivingEntity>();
    float[] drained = {0};
    SpellKit.fly(p, from, end, 2.4, (pos, d, age) -> {
      crescent(l, blood, pos, d, 1.8, 5);
      for (var m : SpellKit.foes(p, pos, 1.7, 8)) {
        if (struck.contains(m) || struck.size() >= 16 || !Spellcraft.hit(p, m, 9, Element.BLOOD)) continue;
        struck.add(m);
        bleed(p, m, 60);
        if (drained[0] < 8) {
          p.heal(1.5f);
          drained[0] += 1.5f;
        }
        SpellKit.dust(l, ParticleTypes.DAMAGE_INDICATOR, m.getX(), m.getEyeY(), m.getZ(), 3, .2, .2, .2, .1);
      }
      return false;
    }, at -> {
      SpellKit.dust(l, blood, at.x, at.y + .3, at.z, 30, .8, .3, .8, .05);
      SpellKit.dust(l, ParticleTypes.CRIMSON_SPORE, at.x, at.y + .5, at.z, 16, .8, .4, .8, .02);
      snd(l, at, SoundEvents.PLAYER_ATTACK_SWEEP, .8f, .6f);
    });
    snd(l, p.position(), SoundEvents.PLAYER_ATTACK_SWEEP, 1f, .5f);
    cue(p, SpellCue.Style.SWEEP, p.getEyePosition().add(0, -.4, 0), p.getEyePosition().add(dir).add(0, -.4, 0), 9 + reach);
    return struck;
  }

  /** Night Rush: dash through shadow, cutting everything in the way, with a moment of being untouchable. */
  static List<LivingEntity> nightRush(ServerPlayer p, double reach) {
    var l = p.level();
    var look = p.getLookAngle();
    var flat = new Vec3(look.x, 0, look.z);
    flat = flat.lengthSqr() < 1e-4 ? new Vec3(0, 0, 1) : flat.normalize();
    var start = p.position();
    var shadow = SpellKit.tint(0x2a1030, 1.5f);
    var struck = new ArrayList<LivingEntity>();
    SpellKit.dust(l, shadow, start.x, start.y + 1, start.z, 24, .35, .6, .35, 0);
    SpellKit.dust(l, ParticleTypes.SMOKE, start.x, start.y + 1, start.z, 12, .3, .6, .3, .04);
    for (double d = .5; d <= 9 + reach; d += .5) {
      var v = start.add(flat.scale(d));
      if (!l.isEmptyBlock(BlockPos.containing(v.x, v.y + .5, v.z)) || !l.isEmptyBlock(BlockPos.containing(v.x, v.y + 1.5, v.z))) break;
      p.teleportTo(v.x, v.y, v.z);
      if ((int) (d * 2) % 3 == 0) SpellKit.dust(l, shadow, v.x, v.y + 1, v.z, 3, .2, .5, .2, 0);
      for (var m : SpellKit.foes(p, v.add(0, 1, 0), 1.6, 6)) if (!struck.contains(m) && struck.size() < 12) struck.add(m);
    }
    for (var m : struck)
      if (Spellcraft.hit(p, m, 8, Element.SHADOW)) {
        buff(m, SLOWNESS, 30, 1);
        SpellKit.dust(l, ParticleTypes.SOUL_FIRE_FLAME, m.getX(), m.getEyeY(), m.getZ(), 6, .2, .3, .2, .02);
      }
    var end = p.position();
    SpellKit.dust(l, shadow, end.x, end.y + 1, end.z, 24, .35, .6, .35, 0);
    SpellKit.dust(l, ParticleTypes.POOF, end.x, end.y + .5, end.z, 10, .3, .3, .3, .03);
    p.invulnerableTime = Math.max(p.invulnerableTime, 8);
    buff(p, SLOW_FALLING, 70, 0);
    buff(p, SPEED, 80, 1);
    snd(l, start, SoundEvents.ENDERMAN_TELEPORT, .8f, .6f);
    // the ribbon of shadow the rush cut through the air, bright at the start where you were and gone where you are
    if (!SpellCue.coloured(p, SpellCue.Style.BEAM, 0x7a3fc0, start.add(0, 1, 0), end.add(0, 1, 0), 1.3)) cue(p, SpellCue.Style.THREAD, start.add(0, 1, 0), end.add(0, 1, 0), 1);
    SpellKit.kick(p, end, .3f, 6);
    return struck;
  }

  /** Gloom: a pool of living shadow where you point. Foes in it are weakened, slowed and shrouded; blood and shadow then hit harder. */
  static List<LivingEntity> gloom(ServerPlayer p, double reach) {
    var l = p.level();
    var at = SpellKit.ground(p, 18 + reach);
    float r = (float) (6 + reach);
    var shadow = SpellKit.tint(0x3a1450, 2.3f);
    cue(p, SpellCue.Style.FIELD, at, at, r);
    snd(l, at, SoundEvents.WARDEN_HEARTBEAT, 1f, .6f);
    float pw = power(p);
    var struck = new ArrayList<LivingEntity>();
    var f = SpellKit.field(p, at, r, 140, 10, fld -> {
      var pl = fld.p;
      long gt = fld.level.getGameTime();
      boolean first = SpellKit.clock - fld.start < 2;
      boolean tick = (SpellKit.clock - fld.start) % 20 == 0;
      SpellKit.ring(fld.level, shadow, fld.at, fld.radius, 20, .1);
      SpellKit.dust(fld.level, ParticleTypes.SMOKE, fld.at.x, fld.at.y + .3, fld.at.z, 8, fld.radius * .45, .1, fld.radius * .45, .01);
      SpellKit.dust(fld.level, ParticleTypes.SQUID_INK, fld.at.x, fld.at.y + .6, fld.at.z, 3, fld.radius * .4, .3, fld.radius * .4, .01);
      for (var m : SpellKit.foes(pl, fld.at, fld.radius, 16)) {
        buff(m, WEAKNESS, 30, 0);
        buff(m, SLOWNESS, 30, 1);
        if (first) buff(m, BLINDNESS, 40, 0);
        m.getPersistentData().putLong("noctisGloom", gt + 60);
        if (first && !struck.contains(m)) struck.add(m);
        if (tick) Spellcraft.hit(pl, m, 2f, Element.SHADOW, "gloom", 15);
      }
      if (pl.distanceToSqr(fld.at) <= fld.radius * fld.radius) buff(pl, SPEED, 30, 0);
    });
    f.pulse.accept(f);
    return struck;
  }

  /** Crimson Ward: a shell of blood. It absorbs damage, heals you as you strike, and throws back anything that touches it. */
  static List<LivingEntity> crimsonWard(ServerPlayer p) {
    var l = p.level();
    SpellKit.shield(p, 6 * power(p), 200);
    buff(p, REGENERATION, 160, 0);
    data(p).putLong("sp_lifesteal", now(p) + 160);
    var blood = SpellKit.tint(0xb0102a, 1.4f);
    var struck = new ArrayList<LivingEntity>();
    for (var m : SpellKit.foes(p, p.position(), 3.4, 8)) {
      if (Spellcraft.hit(p, m, 3, Element.BLOOD)) struck.add(m);
      shove(m, p.position(), .8, .25);
    }
    for (int r = 0; r < 3; r++) SpellKit.ring(l, blood, p.position().add(0, r * .65, 0), 1.1, 16, .1);
    SpellKit.ring(l, blood, p.position(), 3.4, 24, .1);
    SpellKit.dust(l, ParticleTypes.CRIMSON_SPORE, p.getX(), p.getY() + 1, p.getZ(), 16, .8, .8, .8, .02);
    snd(l, p.position(), SoundEvents.BEACON_ACTIVATE, .6f, 1.5f);
    SpellKit.kick(p, p.position(), .25f, 6);
    return struck;
  }

  /** Soul Harvest: souls rise in a wide circle, then are torn out of everything inside it and into you. */
  static List<LivingEntity> soulHarvest(ServerPlayer p, double reach) {
    var l = p.level();
    float r = (float) (9 + reach);
    var at = p.position();
    var mist = SpellKit.tint(0x9a1a4a, 1.8f);
    cue(p, SpellCue.Style.FIELD, at, at, r);
    snd(l, at, SoundEvents.SOUL_ESCAPE.value(), 1f, .7f);
    SpellKit.field(p, at, r, 14, 2, fld -> {
      double shrink = 1 - (double) (SpellKit.clock - fld.start) / 14;
      for (int k = 0; k < 3; k++) {
        double a = (SpellKit.clock - fld.start) * .5 + k * Math.PI * 2 / 3;
        SpellKit.dust(fld.level, ParticleTypes.SOUL, fld.at.x + Math.cos(a) * fld.radius * shrink, fld.at.y + .3 + (1 - shrink) * 1.6, fld.at.z + Math.sin(a) * fld.radius * shrink, 1, .05, .1, .05, .02);
      }
      SpellKit.ring(fld.level, mist, fld.at, fld.radius * Math.max(.2, shrink), 14, .1);
    });
    SpellKit.later(p, 14, () -> {
      var struck = new ArrayList<LivingEntity>();
      float healed = 0;
      int kills = 0;
      var soul = SpellKit.tint(0xb0102a, 1.4f);
      for (var m : SpellKit.foes(p, p.position(), r, 24)) {
        if (!p.hasLineOfSight(m) && m.distanceToSqr(p) > 9) continue;
        if (!Spellcraft.hit(p, m, 12, Element.BLOOD)) continue;
        struck.add(m);
        if (healed < 14) {
          p.heal(2.5f);
          healed += 2.5f;
        }
        if (!m.isAlive()) kills++;
        for (int k = 1; k <= 6; k++) {
          var v = m.getEyePosition().lerp(p.getEyePosition(), k / 6.0);
          SpellKit.dust(l, k % 2 == 0 ? ParticleTypes.SOUL : soul, v.x, v.y, v.z, 1, 0, 0, 0, 0);
        }
      }
      if (kills > 0) gain(p, 3 * kills);
      // even a circle with nothing in it leaves a shroud of the souls it called
      SpellKit.shield(p, Math.min(8, 3 + 2 * struck.size()) * power(p), 200);
      SpellKit.ring(l, soul, p.position(), r, 36, .15);
      SpellKit.dust(l, ParticleTypes.SOUL_FIRE_FLAME, p.getX(), p.getY() + 1, p.getZ(), 20, .5, .8, .5, .05);
      cue(p, SpellCue.Style.WAVE, p.position(), p.position(), r);
      snd(l, p.position(), SoundEvents.WITHER_SHOOT, .7f, 1.5f);
      SpellKit.kick(p, p.position(), .7f, 10);
      PactFx.power(p, 1, 4, struck);
    });
    return List.of();
  }

  // ------------------------------------------------------------------ werewolves

  /** Rending Howl: a cone of sound that hurls monsters back, scatters them and makes them flee. */
  static List<LivingEntity> rendingHowl(ServerPlayer p, double reach) {
    var l = p.level();
    double range = 9 + reach;
    var look = p.getLookAngle();
    var struck = new ArrayList<LivingEntity>();
    for (var m : SpellKit.cone(p, range, .45, 16))
      if (Spellcraft.hit(p, m, 7, Element.PHYS)) {
        struck.add(m);
        shove(m, p.position(), 1.3, .3);
        buff(m, WEAKNESS, 60, 0);
        if (m instanceof Mob mob) mob.setTarget(null);
      }
    var eye = p.getEyePosition().add(0, -.3, 0);
    for (int k = 1; k <= 3; k++) {
      double d = range * k / 3;
      int delay = k * 2;
      SpellKit.later(p, delay, () -> {
        for (int a = -6; a <= 6; a++) {
          var v = look.yRot(a * .1f).scale(d);
          SpellKit.dust(l, ParticleTypes.SONIC_BOOM, eye.x + v.x, eye.y + v.y, eye.z + v.z, 1, 0, 0, 0, 0);
          if (a % 3 == 0) SpellKit.dust(l, ParticleTypes.WHITE_ASH, eye.x + v.x, eye.y + v.y, eye.z + v.z, 6, .3, .2, .3, .05);
        }
      });
    }
    snd(l, p.position(), Sounds.get("art.howl"), 1.4f, .7f);
    snd(l, p.position(), SoundEvents.WARDEN_SONIC_BOOM, .5f, 1.3f);
    cue(p, SpellCue.Style.SWEEP, eye, eye.add(look), range);
    SpellKit.kick(p, p.position(), .6f, 8);
    return struck;
  }

  /** Pounce: a feral leap to the crosshair that lands as a shockwave. */
  static List<LivingEntity> pounce(ServerPlayer p, double reach) {
    var l = p.level();
    var at = SpellKit.clip(p, p.getEyePosition(), p.getLookAngle(), 12 + reach);
    var to = at.subtract(p.position());
    double flat = Math.sqrt(to.x * to.x + to.z * to.z);
    double speed = Math.clamp(flat * .13, .75, 1.9);
    var dir = flat < .5 ? new Vec3(p.getLookAngle().x, 0, p.getLookAngle().z).normalize() : new Vec3(to.x / flat, 0, to.z / flat);
    p.push(dir.x * speed, .62 + Math.min(.35, Math.max(0, to.y) * .05), dir.z * speed);
    p.hurtMarked = true;
    data(p).putLong("ipounce", now(p) + 60);
    data(p).putLong("ipounceAt", now(p));
    buff(p, STRENGTH, 80, 1);
    buff(p, SLOW_FALLING, 6, 0);
    SpellKit.dust(l, ParticleTypes.WHITE_ASH, p.getX(), p.getY() + .2, p.getZ(), 14, .5, .1, .5, .05);
    SpellKit.dust(l, debris(l, p.position()), p.getX(), p.getY() + .2, p.getZ(), 16, .4, .1, .4, .1);
    snd(l, p.position(), Sounds.get("boss.roar"), 1.2f, .8f);
    cueC(p, SpellCue.Style.BOLT, 0xe9f0ff, p.position().add(0, .6, 0), p.position().add(dir.scale(Math.min(flat, 10)).add(0, .6, 0)), .9);
    return List.of();
  }

  static void slam(ServerPlayer p) {
    SpellKit.begin();
    var l = p.level();
    var at = p.position();
    for (var m : SpellKit.foes(p, at, 3.8, 16))
      if (Spellcraft.hit(p, m, 9, Element.PHYS)) {
        shove(m, at, .9, .45);
        buff(m, WEAKNESS, 40, 0);
      }
    SpellKit.ring(l, SpellKit.tint(0xd9ecff, 1.2f), at, 3.8, 28, .12);
    SpellKit.dust(l, debris(l, at), at.x, at.y + .2, at.z, 30, 1.6, .15, 1.6, .15);
    SpellKit.dust(l, ParticleTypes.POOF, at.x, at.y + .3, at.z, 10, 1.2, .1, 1.2, .05);
    snd(l, at, SoundEvents.GENERIC_EXPLODE.value(), .9f, 1.3f);
    cue(p, SpellCue.Style.WAVE, at, at, 3.8);
    SpellKit.kick(p, at, .7f, 8);
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !data(p).contains("ipounce")) return;
    long gt = now(p);
    if (gt > data(p).getLongOr("ipounce", 0)) {
      data(p).remove("ipounce");
      return;
    }
    if (p.onGround() && gt - data(p).getLongOr("ipounceAt", 0) >= 4) {
      data(p).remove("ipounce");
      slam(p);
    }
  }

  /** Frost Roar: a roar of winter. Everything around you is frozen in place, which makes it brittle for the next heavy blow. */
  static List<LivingEntity> frostRoar(ServerPlayer p, double reach) {
    var l = p.level();
    float r = (float) (8 + reach);
    var struck = new ArrayList<LivingEntity>();
    for (var m : SpellKit.foes(p, p.position(), r, 24))
      if (Spellcraft.hit(p, m, 5, Element.FROST)) {
        struck.add(m);
        buff(m, SLOWNESS, 80, 6);
        buff(m, WEAKNESS, 80, 0);
        SpellKit.dust(l, ParticleTypes.SNOWFLAKE, m.getX(), m.getY() + 1, m.getZ(), 14, .3, .5, .3, .06);
      }
    var ice = SpellKit.tint(0xbfe6ff, 1.8f);
    for (int k = 1; k <= 3; k++) {
      double rr = r * k / 3;
      SpellKit.later(p, (k - 1) * 3, () -> {
        SpellKit.ring(l, ice, p.position(), rr, (int) (rr * 5), .15);
        SpellKit.ring(l, ParticleTypes.SNOWFLAKE, p.position(), rr, (int) (rr * 3), .6);
      });
    }
    snd(l, p.position(), SoundEvents.PLAYER_HURT_FREEZE, 1.2f, .5f);
    snd(l, p.position(), Sounds.get("art.howl"), .9f, 1.4f);
    cue(p, SpellCue.Style.WAVE, p.position(), p.position(), r);
    SpellKit.kick(p, p.position(), .5f, 8);
    return struck;
  }

  /** Iron Hide: fur like iron. Resistance, a ward, thorns that bite what bites you, and no knockback. */
  static List<LivingEntity> ironHide(ServerPlayer p) {
    var l = p.level();
    buff(p, RESISTANCE, 160, 1);
    buff(p, REGENERATION, 100, 0);
    SpellKit.shield(p, 6 * power(p), 200);
    data(p).putLong("sp_thorns", now(p) + 160);
    data(p).putLong("sp_knockres", now(p) + 160);
    var ash = SpellKit.tint(0x9aa4b0, 1.3f);
    for (int r = 0; r < 3; r++) SpellKit.ring(l, ash, p.position().add(0, r * .6, 0), 1, 14, .1);
    SpellKit.dust(l, ParticleTypes.ELECTRIC_SPARK, p.getX(), p.getY() + 1, p.getZ(), 18, .6, .8, .6, .15);
    snd(l, p.position(), SoundEvents.ANVIL_LAND, .5f, 1.4f);
    snd(l, p.position(), SoundEvents.SHIELD_BLOCK.value(), .8f, .7f);
    SpellKit.kick(p, p.position(), .25f, 6);
    return List.of();
  }

  /** Moonquake: the ground is marked, then splits in three widening shocks that throw everything skyward. */
  static List<LivingEntity> moonquake(ServerPlayer p, double reach) {
    var l = p.level();
    var at = SpellKit.ground(p, 14 + reach);
    float r = (float) (7.5 + reach * .5);
    cue(p, SpellCue.Style.FIELD, at, at, r);
    snd(l, at, SoundEvents.WARDEN_SONIC_CHARGE, 1f, .6f);
    var moon = SpellKit.tint(0xdfe6ff, 1.7f);
    SpellKit.ring(l, moon, at, r, 36, .15);
    SpellKit.dust(l, debris(l, at), at.x, at.y + .2, at.z, 20, r * .3, .1, r * .3, .05);
    float[] dmg = {10, 10, 14};
    for (int k = 0; k < 3; k++) {
      final int n = k;
      double inner = n == 0 ? 0 : r * (n) / 3.0 - .6, outer = r * (n + 1) / 3.0;
      SpellKit.later(p, 10 + n * 6, () -> {
        for (var m : SpellKit.foes(p, at, outer, 24)) {
          double d = Math.sqrt(m.distanceToSqr(at));
          if (d < inner) continue;
          if (Spellcraft.hit(p, m, dmg[n], Element.PHYS)) {
            shove(m, at, .35, .5 + n * .1);
            buff(m, SLOWNESS, 20, 1);
          }
        }
        SpellKit.ring(l, moon, at, outer, (int) (outer * 6), .15);
        SpellKit.dust(l, debris(l, at), at.x, at.y + .3, at.z, 24, outer * .5, .2, outer * .5, .2);
        SpellKit.dust(l, ParticleTypes.POOF, at.x, at.y + .3, at.z, 8, outer * .4, .1, outer * .4, .04);
        snd(l, at, SoundEvents.GENERIC_EXPLODE.value(), .8f, .7f + n * .15f);
        cue(p, SpellCue.Style.WAVE, at, at, outer);
        SpellKit.kick(p, at, .7f + n * .2f, 8);
        if (n == 2) PactFx.power(p, 2, 4, SpellKit.foes(p, at, outer, 8));
      });
    }
    return List.of();
  }

  // ------------------------------------------------------------------ hunters

  /** Sunburst: a ball of sunlight flies to the first creature or wall and detonates in holy fire. */
  static List<LivingEntity> sunburst(ServerPlayer p, double reach) {
    var l = p.level();
    var dir = SpellKit.assist(p, p.getLookAngle(), 20 + reach);
    var from = p.getEyePosition().add(dir.scale(.9)).add(0, -.3, 0);
    var end = SpellKit.clip(p, from, dir, 20 + reach);
    var gold = SpellKit.tint(0xf5c542, 1.9f);
    var struck = new ArrayList<LivingEntity>();
    // the ball itself is the layered projectile of the cue (core, halo, tapered trail, impact); the server keeps only a spark so a client without the cue still sees it
    boolean drawn = SpellCue.coloured(p, SpellCue.Style.BOLT, 0xf5c542, from, stopAt(p, from, end, .9), 1.0);
    SpellKit.fly(p, from, end, 1.9, (pos, d, age) -> {
      if (!drawn) {
        SpellKit.dust(l, ParticleTypes.END_ROD, pos.x, pos.y, pos.z, 2, .05, .05, .05, .01);
        SpellKit.dust(l, gold, pos.x, pos.y, pos.z, 3, .12, .12, .12, 0);
      }
      return !SpellKit.foes(p, pos, .9, 1).isEmpty();
    }, at -> {
      for (var m : SpellKit.foes(p, at, 3.4, 16))
        if (Spellcraft.hit(p, m, 8, Element.HOLY)) {
          struck.add(m);
          m.igniteForSeconds(3);
          if (m.distanceToSqr(at) < 9) buff(m, BLINDNESS, 30, 0);
          shove(m, at, .5, .3);
        }
      SpellKit.dust(l, ParticleTypes.EXPLOSION, at.x, at.y, at.z, 1, 0, 0, 0, 0);
      SpellKit.dust(l, ParticleTypes.END_ROD, at.x, at.y, at.z, 30, .2, .2, .2, .35);
      SpellKit.ring(l, gold, at, 3.4, 24, .1);
      SpellKit.dust(l, ParticleTypes.FLAME, at.x, at.y + .2, at.z, 18, 1.2, .2, 1.2, .03);
      snd(l, at, SoundEvents.GENERIC_EXPLODE.value(), .7f, 1.6f);
      snd(l, at, SoundEvents.FIRECHARGE_USE, 1f, .8f);
      cue(p, SpellCue.Style.SHARDS, at, at, 3.4);
      SpellKit.kick(p, at, .35f, 6);
      if (!struck.isEmpty()) PactFx.power(p, 3, 0, struck);
    });
    snd(l, p.position(), SoundEvents.FIRECHARGE_USE, .8f, 1.2f);
    return List.of();
  }

  /** Wind Step: step through the air to the crosshair, leaving a silver snare where you stood. */
  static List<LivingEntity> windStep(ServerPlayer p, double reach) {
    var l = p.level();
    var origin = p.position();
    var eye = p.getEyePosition();
    var look = p.getLookAngle();
    var feet = origin;
    for (double d = .5; d <= 10 + reach; d += .5) {
      var cand = eye.add(look.scale(d)).add(0, -p.getEyeHeight(), 0);
      if (!l.noCollision(p, p.getBoundingBox().move(cand.subtract(origin)))) break;
      feet = cand;
    }
    var gold = SpellKit.tint(0xf5c542, 1.8f);
    SpellKit.dust(l, ParticleTypes.CLOUD, origin.x, origin.y + .5, origin.z, 14, .3, .5, .3, .05);
    SpellKit.dust(l, gold, origin.x, origin.y + 1, origin.z, 14, .3, .6, .3, 0);
    p.teleportTo(feet.x, feet.y, feet.z);
    p.fallDistance = 0;
    for (int k = 1; k <= 8; k++) {
      var v = origin.add(0, 1, 0).lerp(feet.add(0, 1, 0), k / 8.0);
      SpellKit.dust(l, ParticleTypes.CLOUD, v.x, v.y, v.z, 1, .05, .05, .05, 0);
    }
    SpellKit.dust(l, ParticleTypes.CLOUD, feet.x, feet.y + .5, feet.z, 14, .3, .5, .3, .05);
    buff(p, SPEED, 60, 1);
    buff(p, RESISTANCE, 24, 0);
    var mine = origin;
    SpellKit.snare(p, mine, 2.4f, 200, 0xe8eefc, m -> true, m -> {
      for (var x : SpellKit.foes(p, mine, 3, 12)) {
        if (Spellcraft.hit(p, x, 8, Element.SILVER)) {
          x.push(0, .6, 0);
          x.hurtMarked = true;
        }
      }
      SpellKit.dust(l, ParticleTypes.EXPLOSION, mine.x, mine.y + .3, mine.z, 1, 0, 0, 0, 0);
      SpellKit.dust(l, ParticleTypes.CRIT, mine.x, mine.y + .5, mine.z, 24, .8, .3, .8, .3);
      snd(l, mine, SoundEvents.GENERIC_EXPLODE.value(), .6f, 1.5f);
      cue(p, SpellCue.Style.SHARDS, mine, mine, 3);
    });
    snd(l, origin, SoundEvents.ENDERMAN_TELEPORT, .6f, 1.7f);
    cue(p, SpellCue.Style.GATE, origin, origin, 1);
    cue(p, SpellCue.Style.GATE, feet, feet, 1);
    return List.of();
  }

  /** Inquest: a sweep of lantern light. Everything unholy within sight and beyond it is shown, weakened and marked for the hunt. */
  static List<LivingEntity> inquest(ServerPlayer p, double reach) {
    var l = p.level();
    float r = (float) (14 + reach * 2);
    var gold = SpellKit.tint(0xf5c542, 1.2f);
    var struck = new ArrayList<LivingEntity>();
    for (var m : SpellKit.foes(p, p.position(), r, 24)) {
      buff(m, GLOWING, 200, 0);
      buff(m, WEAKNESS, 200, 0);
      m.removeEffect(INVISIBILITY);
      m.getPersistentData().putLong("noctisMarked", m.level().getGameTime() + 160);
      struck.add(m);
      SpellKit.dust(l, gold, m.getX(), m.getEyeY() + .7, m.getZ(), 6, .15, .15, .15, 0);
    }
    buff(p, NIGHT_VISION, 240, 0);
    for (int k = 1; k <= 4; k++) {
      double rr = r * k / 4;
      SpellKit.later(p, k * 2, () -> SpellKit.ring(l, gold, p.position(), rr, (int) Math.min(40, rr * 4), 1.0));
    }
    SpellKit.dust(l, ParticleTypes.END_ROD, p.getX(), p.getEyeY(), p.getZ(), 20, .4, .4, .4, .08);
    snd(l, p.position(), SoundEvents.BELL_BLOCK, .9f, 1.5f);
    cue(p, SpellCue.Style.WAVE, p.position(), p.position(), r);
    SpellKit.kick(p, p.position(), .2f, 6);
    return struck;
  }

  /** Sanctuary: hallowed ground under your feet. You and your allies mend inside it, and the unholy burn. */
  static List<LivingEntity> sanctuary(ServerPlayer p, double reach) {
    var l = p.level();
    float r = (float) (5 + reach);
    var at = p.position();
    var gold = SpellKit.tint(0xf5c542, 1.8f);
    cue(p, SpellCue.Style.FIELD, at, at, r);
    var struck = new ArrayList<LivingEntity>();
    var f = SpellKit.field(p, at, r, 160, 20, fld -> {
      var pl = fld.p;
      SpellKit.ring(fld.level, gold, fld.at, fld.radius, 28, .1);
      SpellKit.dust(fld.level, ParticleTypes.END_ROD, fld.at.x, fld.at.y + .3, fld.at.z, 6, fld.radius * .4, .2, fld.radius * .4, .02);
      for (double a = 0; a < Math.PI * 2; a += Math.PI / 2) SpellKit.dust(fld.level, ParticleTypes.END_ROD, fld.at.x + Math.cos(a) * fld.radius, fld.at.y + 1.2, fld.at.z + Math.sin(a) * fld.radius, 3, .03, .8, .03, .01);
      for (var e : fld.level.getEntitiesOfClass(LivingEntity.class, new net.minecraft.world.phys.AABB(fld.at, fld.at).inflate(fld.radius), x -> x.isAlive() && x.getBoundingBox().distanceToSqr(fld.at) <= fld.radius * fld.radius)) {
        boolean ally = e instanceof ServerPlayer pp && !pp.isSpectator() && !Spellcraft.foe(pl, pp) || e instanceof TamableAnimal t && t.isOwnedBy(pl);
        if (ally) {
          buff(e, REGENERATION, 50, 1);
          buff(e, RESISTANCE, 50, 0);
        } else if (Spellcraft.foe(pl, e) && (e.is(net.minecraft.tags.EntityTypeTags.UNDEAD) || Alchemy.vampire(e) || Bloodline.silverFoe(e))) {
          if (Spellcraft.hit(pl, e, 3.5f, Element.HOLY, "sanctuary", 15)) {
            e.igniteForSeconds(2);
            shove(e, fld.at, .5, .15);
            if (!struck.contains(e)) struck.add(e);
          }
        }
      }
    });
    f.pulse.accept(f);
    snd(l, at, SoundEvents.BEACON_ACTIVATE, .9f, 1.2f);
    snd(l, at, SoundEvents.AMETHYST_BLOCK_RESONATE, .8f, .9f);
    return struck;
  }

  /** Judgment: a seal is drawn where you point; a moment later a pillar of light falls on it and leaves it burning. */
  static List<LivingEntity> judgment(ServerPlayer p, double reach) {
    var l = p.level();
    var at = SpellKit.ground(p, 24 + reach);
    float r = (float) (4.5 + reach * .5);
    var gold = SpellKit.tint(0xf5c542, 1.9f);
    cue(p, SpellCue.Style.FIELD, at, at, r);
    SpellKit.ring(l, gold, at, r, 30, .12);
    snd(l, at, SoundEvents.BEACON_ACTIVATE, 1f, .6f);
    SpellKit.field(p, at, r, 16, 4, fld -> {
      double up = (SpellKit.clock - fld.start) / 16.0;
      SpellKit.ring(fld.level, gold, fld.at, fld.radius * (1 - up * .4), 18, .1 + up * 2);
      SpellKit.dust(fld.level, ParticleTypes.END_ROD, fld.at.x, fld.at.y + 22, fld.at.z, 2, .2, 1.5, .2, 0);
    });
    SpellKit.later(p, 16, () -> {
      var struck = new ArrayList<LivingEntity>();
      for (var m : SpellKit.foes(p, at, r, 24))
        if (Spellcraft.hit(p, m, 17, Element.HOLY)) {
          struck.add(m);
          m.igniteForSeconds(4);
          buff(m, BLINDNESS, 60, 0);
        }
      // the pillar is one beam from the clouds; the old column of sparks is the fallback
      if (!SpellCue.coloured(p, SpellCue.Style.BEAM, 0xfff0a8, at.add(0, 30, 0), at, Math.max(1.6, r * .4)))
        for (int y = 0; y < 24; y += 2) SpellKit.dust(l, ParticleTypes.END_ROD, at.x, at.y + y, at.z, 4, .35, .5, .35, .02);
      SpellKit.dust(l, ParticleTypes.FLAME, at.x, at.y + .3, at.z, 24, r * .4, .2, r * .4, .04);
      SpellKit.ring(l, gold, at, r, 36, .15);
      snd(l, at, SoundEvents.LIGHTNING_BOLT_THUNDER, .8f, 1.4f);
      snd(l, at, SoundEvents.BEACON_POWER_SELECT, 1f, 1.2f);
      cue(p, SpellCue.Style.SHARDS, at, at, r);
      SpellKit.kick(p, at, 1f, 12);
      PactFx.power(p, 3, 4, struck);
      // the ground keeps burning for four seconds
      SpellKit.field(p, at, r, 80, 20, fld -> {
        SpellKit.dust(fld.level, ParticleTypes.FLAME, fld.at.x, fld.at.y + .2, fld.at.z, 14, fld.radius * .45, .1, fld.radius * .45, .02);
        for (var m : SpellKit.foes(fld.p, fld.at, fld.radius, 16)) {
          if (Spellcraft.hit(fld.p, m, 3, Element.HOLY, "judgment", 15)) m.igniteForSeconds(2);
        }
      });
    });
    return List.of();
  }
}
