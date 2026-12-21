package br.noctis;

import java.util.*;
import java.util.function.Consumer;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The runtime every spell shares (docs/POWERS.md): a particle budget per cast and per tick, delayed releases, projectiles that fly and
 * detonate where they land, ground snares that wait for the first foe, timed fields, aim assist, lunges and the camera kick.
 * Everything is server-side and bounded: the lists below have hard caps and nothing is kept across a server stop.
 */
final class SpellKit {
  private SpellKit() {}

  static final int MAX_LATER = 96, MAX_FLIGHTS = 32, SNARES_EACH = 3, MAX_SNARES = 24, FIELDS_EACH = 4, MAX_FIELDS = 48, PARTICLES = 200;
  /** The true budget: particles one server tick may send for all spells of all players together (docs/POWERS.md 3). */
  static final int TICK_PARTICLES = 700;
  /** Props (ArtFx and PactFx art props) one server tick may spawn, and cues (client drawings and kicks) it may send. */
  static final int TICK_PROPS = 60, TICK_CUES = 40;

  /** Server ticks since start; every timer in this class counts in it so tests can step it. */
  static long clock;

  // ------------------------------------------------------------------ particle budget

  /** Particles sent since {@link #begin}: a cast, a release and a field pulse each get a fresh {@link #PARTICLES}. */
  static int sent;
  /** Everything sent since the last {@link #newTick}: the global budget {@link #TICK_PARTICLES}; the other counters are the same for props and cues. */
  static int tickSent, tickProps, tickCues;
  /** The highest values a tick has reached since {@link #clear}, so a stress test can read what the budget allowed. */
  static int peakParticles, peakProps, peakCues;
  /** Particles that were asked for but refused, for the same test. */
  static long refused;

  static void begin() {
    sent = 0;
  }

  /** Starts a server tick: the global counters are read into the peaks, then zeroed. Called before every tick and by tests. */
  static void newTick() {
    peakParticles = Math.max(peakParticles, tickSent);
    peakProps = Math.max(peakProps, tickProps);
    peakCues = Math.max(peakCues, tickCues);
    tickSent = 0;
    tickProps = 0;
    tickCues = 0;
    sent = 0;
  }

  /** Whether one more prop may be spawned this tick; counts it. */
  static boolean prop() {
    if (tickProps >= TICK_PROPS) return false;
    tickProps++;
    return true;
  }

  /** Whether one more cue may be sent this tick; counts it. */
  static boolean cue() {
    if (tickCues >= TICK_CUES) return false;
    tickCues++;
    return true;
  }

  /** Like {@code sendParticles} but refuses to go past the budget of the current cast. */
  static void dust(ServerLevel l, ParticleOptions o, double x, double y, double z, int n, double dx, double dy, double dz, double v) {
    int k = Math.min(n, Math.min(PARTICLES - sent, TICK_PARTICLES - tickSent));
    if (k < n) refused += n - Math.max(0, k);
    if (k <= 0) return;
    sent += k;
    tickSent += k;
    l.sendParticles(o, x, y, z, k, dx, dy, dz, v);
  }

  static void dust(ServerLevel l, ParticleOptions o, Vec3 at, int n, double spread, double v) {
    dust(l, o, at.x, at.y, at.z, n, spread, spread, spread, v);
  }

  static void ring(ServerLevel l, ParticleOptions o, Vec3 c, double r, int n, double y) {
    for (int i = 0; i < n; i++) {
      double a = i * Math.PI * 2 / n;
      dust(l, o, c.x + Math.cos(a) * r, c.y + y, c.z + Math.sin(a) * r, 1, 0, .03, 0, 0);
    }
  }

  static DustParticleOptions tint(int rgb, float size) {
    return new DustParticleOptions(rgb, size);
  }

  // ------------------------------------------------------------------ delayed releases

  record Later(long when, ServerLevel level, ServerPlayer p, Runnable run) {}

  static final ArrayList<Later> LATER = new ArrayList<>();

  /** Runs {@code r} after {@code ticks} unless the caster has died or left the dimension. A full queue releases at once. */
  static void later(ServerPlayer p, int ticks, Runnable r) {
    if (LATER.size() >= MAX_LATER || ticks <= 0) {
      r.run();
      return;
    }
    LATER.add(new Later(clock + ticks, p.level(), p, r));
  }

  // ------------------------------------------------------------------ projectiles

  interface Step {
    /** Called each tick with the position of the projectile; return true to stop it here (it then arrives). */
    boolean at(Vec3 pos, Vec3 dir, int age);
  }

  static final class Flight {
    ServerPlayer p;
    UUID owner;
    ServerLevel level;
    Vec3 pos, to, dir;
    double speed;
    int age;
    Step step;
    Consumer<Vec3> arrive;
  }

  static final ArrayList<Flight> FLIGHTS = new ArrayList<>();

  /**
   * Flies a projectile from one point to another at {@code speed} blocks a tick. {@code step} draws and strikes along the way;
   * {@code arrive} runs once where it stops (the end, or where {@code step} returned true).
   */
  static void fly(ServerPlayer p, Vec3 from, Vec3 to, double speed, Step step, Consumer<Vec3> arrive) {
    var f = new Flight();
    f.p = p;
    f.owner = p.getUUID();
    f.level = p.level();
    f.pos = from;
    f.to = to;
    f.speed = Math.max(.4, speed);
    f.dir = to.subtract(from).lengthSqr() < 1e-6 ? p.getLookAngle() : to.subtract(from).normalize();
    f.step = step;
    f.arrive = arrive;
    if (FLIGHTS.size() >= MAX_FLIGHTS) {
      arrive.accept(to);
      return;
    }
    FLIGHTS.add(f);
  }

  /** Where a ray from {@code from} along {@code dir} meets a block, or its end. */
  static Vec3 clip(ServerPlayer p, Vec3 from, Vec3 dir, double range) {
    var hit = p.level().clip(new ClipContext(from, from.add(dir.scale(range)), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, p));
    return hit.getType() == HitResult.Type.MISS ? from.add(dir.scale(range)) : hit.getLocation();
  }

  /** The aim point on the ground: the crosshair's block hit, or the ground below where the ray ends. */
  static Vec3 ground(ServerPlayer p, double range) {
    var l = p.level();
    var eye = p.getEyePosition();
    var hit = l.clip(new ClipContext(eye, eye.add(p.getLookAngle().scale(range)), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, p));
    var at = hit.getLocation();
    if (hit.getType() == HitResult.Type.MISS) {
      var down = l.clip(new ClipContext(at, at.add(0, -24, 0), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, p));
      if (down.getType() != HitResult.Type.MISS) at = down.getLocation();
    }
    return at;
  }

  // ------------------------------------------------------------------ snares: a rune that waits for the first foe

  static final class Snare {
    ServerPlayer p;
    UUID owner;
    ServerLevel level;
    Vec3 at;
    float radius;
    long until;
    int color;
    Predicate<LivingEntity> accept;
    Consumer<LivingEntity> effect;
  }

  static final ArrayList<Snare> SNARES = new ArrayList<>();

  /**
   * A single-target spell with nothing to aim at is not wasted: it becomes a rune on the ground where you pointed, and the
   * first foe that steps within {@code radius} (for {@code ticks}) meets the spell. Each caster keeps {@link #SNARES_EACH}.
   */
  static void snare(ServerPlayer p, Vec3 at, float radius, int ticks, int color, Predicate<LivingEntity> accept, Consumer<LivingEntity> effect) {
    var s = new Snare();
    s.p = p;
    s.owner = p.getUUID();
    s.level = p.level();
    s.at = at;
    s.radius = radius;
    s.until = clock + ticks;
    s.color = color;
    s.accept = accept;
    s.effect = effect;
    int mine = 0;
    for (var o : SNARES) if (o.owner.equals(s.owner)) mine++;
    if (mine >= SNARES_EACH)
      for (var it = SNARES.iterator(); it.hasNext(); ) {
        if (it.next().owner.equals(s.owner)) {
          it.remove();
          break;
        }
      }
    while (SNARES.size() >= MAX_SNARES) SNARES.remove(0); // the globally oldest rune fades first
    SNARES.add(s);
    begin();
    ring(s.level, tint(color, 1.1f), at, radius, 14, .1);
    dust(s.level, ParticleTypes.END_ROD, at.x, at.y + .2, at.z, 6, .15, .2, .15, .02);
  }

  // ------------------------------------------------------------------ fields: a zone that pulses

  static final class Field {
    ServerPlayer p;
    UUID owner;
    ServerLevel level;
    Vec3 at;
    float radius;
    long start, until;
    int period;
    Consumer<Field> pulse;
  }

  static final ArrayList<Field> FIELDS = new ArrayList<>();

  /** Pulses {@code pulse} every {@code period} ticks for {@code ticks}; a caster keeps {@link #FIELDS_EACH}. */
  static Field field(ServerPlayer p, Vec3 at, float radius, int ticks, int period, Consumer<Field> pulse) {
    var f = new Field();
    f.p = p;
    f.owner = p.getUUID();
    f.level = p.level();
    f.at = at;
    f.radius = radius;
    f.start = clock;
    f.until = clock + ticks;
    f.period = Math.max(1, period);
    f.pulse = pulse;
    int mine = 0;
    for (var o : FIELDS) if (o.owner.equals(f.owner)) mine++;
    if (mine >= FIELDS_EACH)
      for (var it = FIELDS.iterator(); it.hasNext(); ) {
        if (it.next().owner.equals(f.owner)) {
          it.remove();
          break;
        }
      }
    // a true global cap: when the list is still full the globally oldest field (of anyone) fades first
    while (FIELDS.size() >= MAX_FIELDS) FIELDS.remove(0);
    FIELDS.add(f);
    return f;
  }

  /** The rake of a melee art: a crescent across the reach, sparks where the claws close. Seen even when nothing is there to hit. */
  static void claw(ServerPlayer p, int color, double reach) {
    var l = p.level();
    var look = p.getLookAngle();
    var tint = tint(color, 1.7f);
    var c = p.position().add(look.x * (reach * .5 + .9), 0, look.z * (reach * .5 + .9));
    Innate.crescent(l, tint, c, look, 1.5, 7);
    dust(l, ParticleTypes.SWEEP_ATTACK, c.x, c.y + 1.05 + look.y, c.z, 1, 0, 0, 0, 0);
    dust(l, ParticleTypes.CRIT, c.x, c.y + 1.05 + look.y, c.z, 12, .5, .4, .5, .25);
  }

  /** A visible streak between two points: dust of the spell's colour along the line with a spark now and then (at most 32 points, budgeted). */
  static void streak(ServerLevel l, int color, Vec3 a, Vec3 b) {
    double len = a.distanceTo(b);
    if (len < .5) return;
    int n = (int) Math.min(32, Math.ceil(len / .7));
    var dust = tint(color, 1.7f);
    for (int i = 1; i <= n; i++) {
      var v = a.lerp(b, (double) i / n);
      dust(l, dust, v.x, v.y, v.z, 2, .05, .05, .05, 0);
      if (i % 3 == 0) dust(l, ParticleTypes.END_ROD, v.x, v.y, v.z, 1, .02, .02, .02, .01);
    }
  }

  /** The small burst where a bolt or beam ends without hitting anyone. */
  static void impact(ServerLevel l, int color, Vec3 at) {
    begin();
    dust(l, tint(color, 1.5f), at.x, at.y, at.z, 10, .3, .3, .3, .02);
    dust(l, ParticleTypes.END_ROD, at.x, at.y, at.z, 6, .1, .1, .1, .14);
    ring(l, tint(color, .9f), at, .9, 8, .05);
  }

  // ------------------------------------------------------------------ aim and movement

  /** Foes around a point (nearest first, at most {@code cap}), through the one friend/foe filter. */
  static List<LivingEntity> foes(ServerPlayer p, Vec3 at, double r, int cap) {
    var list = new ArrayList<>(p.level().getEntitiesOfClass(LivingEntity.class, new AABB(at, at).inflate(r), x -> Spellcraft.foe(p, x) && x.getBoundingBox().distanceToSqr(at) <= r * r));
    list.sort(Comparator.comparingDouble(m -> m.distanceToSqr(at)));
    return list.size() > cap ? new ArrayList<>(list.subList(0, cap)) : list;
  }

  /** Foes in a cone in front of the caster that the caster could see (nearest first). */
  static List<LivingEntity> cone(ServerPlayer p, double range, double cos, int cap) {
    var look = p.getLookAngle();
    var eye = p.getEyePosition();
    var list = new ArrayList<LivingEntity>();
    for (var m : foes(p, p.position(), range, 64)) {
      var to = m.getBoundingBox().getCenter().subtract(eye);
      if (to.lengthSqr() > 1e-4 && to.normalize().dot(look) >= cos && p.hasLineOfSight(m)) list.add(m);
      if (list.size() >= cap) break;
    }
    return list;
  }

  /**
   * Aim assist: the direction toward the foe nearest the crosshair (within about seven degrees and in line of sight), or the
   * look itself. A shot that would have grazed past a creature now finds it.
   */
  static Vec3 assist(ServerPlayer p, Vec3 look, double range) {
    var best = pick(p, look, range);
    return best == null ? look : best.getBoundingBox().getCenter().subtract(p.getEyePosition()).normalize();
  }

  /** The foe closest to the line of sight (a hand's width of slack, growing about six degrees with distance) in line of sight, or null. */
  static LivingEntity pick(ServerPlayer p, Vec3 look, double range) {
    var eye = p.getEyePosition();
    LivingEntity best = null;
    double bestScore = Double.MAX_VALUE;
    for (var m : foes(p, p.position(), range, 48)) {
      var box = m.getBoundingBox();
      double along = box.getCenter().subtract(eye).dot(look);
      if (along < .5 || along > range) continue;
      double miss = Math.sqrt(box.distanceToSqr(eye.add(look.scale(along))));
      if (miss > .5 + along * .105) continue;
      double score = miss / (along + 2);
      if (score < bestScore && p.hasLineOfSight(m)) {
        bestScore = score;
        best = m;
      }
    }
    return best;
  }

  /** Steps the caster forward along the ground up to {@code dist} blocks; stops at walls and ledges. Returns blocks moved. */
  static double lunge(ServerPlayer p, double dist) {
    var l = p.level();
    var look = p.getLookAngle();
    var flat = new Vec3(look.x, 0, look.z);
    if (flat.lengthSqr() < 1e-4) return 0;
    flat = flat.normalize();
    var start = p.position();
    double moved = 0;
    for (double d = .5; d <= dist; d += .5) {
      var v = start.add(flat.scale(d));
      if (!l.isEmptyBlock(BlockPos.containing(v.x, v.y + .5, v.z)) || !l.isEmptyBlock(BlockPos.containing(v.x, v.y + 1.5, v.z))) break;
      if (l.isEmptyBlock(BlockPos.containing(v.x, v.y - .5, v.z)) && l.isEmptyBlock(BlockPos.containing(v.x, v.y - 1.5, v.z))) break;
      p.teleportTo(v.x, v.y, v.z);
      moved = d;
    }
    return moved;
  }

  // ------------------------------------------------------------------ shields

  /**
   * Absorption that really lasts: since 1.21 {@code setAbsorptionAmount} is clamped to the max_absorption attribute (0 by default), so
   * every plain call was a no-op. The vanilla Absorption effect raises the cap and fills it (four points a level), so a ward of
   * {@code amount} points is the effect at the level that holds it, for {@code ticks}.
   */
  static void shield(ServerPlayer p, float amount, int ticks) {
    int amp = Math.clamp((int) Math.ceil(amount / 4f) - 1, 0, 9);
    Noctis.buff(p, net.minecraft.world.effect.MobEffects.ABSORPTION, ticks, amp);
    p.setAbsorptionAmount(Math.max(p.getAbsorptionAmount(), Math.min(amount, 4f * (amp + 1))));
  }

  // ------------------------------------------------------------------ the camera kick

  /** A short screen shake and field-of-view kick for players near {@code at}; the client honours its own config toggle. */
  static void kick(ServerPlayer p, Vec3 at, float strength, int ticks) {
    SpellCue.send(p, new SpellCue(SpellCue.Style.KICK, ticks, 0, at, at, strength));
  }

  // ------------------------------------------------------------------ ticking

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("SpellKit.tick", SpellKit::tick));
    bus.addListener((ServerTickEvent.Pre e) -> newTick());
    bus.addListener((ServerStoppedEvent e) -> clear());
  }

  static void clear() {
    LATER.clear();
    FLIGHTS.clear();
    SNARES.clear();
    FIELDS.clear();
    clock = 0;
    tickSent = tickProps = tickCues = peakParticles = peakProps = peakCues = 0;
    sent = 0;
    refused = 0;
  }

  static void tick(ServerTickEvent.Post e) {
    step(e.getServer());
  }

  /** A caster still in play: alive, in the world and not logged out (a respawned or cloned player is a new instance, the old one is removed). */
  static boolean live(net.minecraft.server.players.PlayerList players, ServerPlayer p) {
    return p != null && p.isAlive() && !p.isRemoved() && !p.hasDisconnected();
  }

  /** One server tick of everything in this class. Index loops, so a release may queue another without upsetting the walk. */
  static void step(net.minecraft.server.MinecraftServer server) {
    clock++;
    if (LATER.isEmpty() && FLIGHTS.isEmpty() && SNARES.isEmpty() && FIELDS.isEmpty()) return;
    var players = server.getPlayerList();
    for (int i = 0; i < LATER.size(); ) {
      var t = LATER.get(i);
      if (t.when > clock) {
        i++;
        continue;
      }
      LATER.remove(i);
      if (!live(players, t.p) || t.p.level() != t.level) continue;
      begin();
      try {
        t.run.run();
      } catch (RuntimeException ex) {
        System.err.println("[noctis] spell release failed: " + ex);
      }
    }
    for (int i = 0; i < FLIGHTS.size(); ) {
      var f = FLIGHTS.get(i);
      if (!live(players, f.p) || f.p.level() != f.level) {
        FLIGHTS.remove(i);
        continue;
      }
      begin();
      double left = f.to.distanceTo(f.pos);
      double move = Math.min(f.speed, left);
      f.pos = f.pos.add(f.dir.scale(move));
      boolean done;
      try {
        done = f.step.at(f.pos, f.dir, f.age++) || move >= left - 1e-6;
      } catch (RuntimeException ex) {
        System.err.println("[noctis] spell flight failed: " + ex);
        done = true;
      }
      if (!done) {
        i++;
        continue;
      }
      FLIGHTS.remove(i);
      try {
        f.arrive.accept(f.pos);
      } catch (RuntimeException ex) {
        System.err.println("[noctis] spell landing failed: " + ex);
      }
    }
    for (int i = 0; i < SNARES.size(); ) {
      var s = SNARES.get(i);
      var p = s.p;
      if (!live(players, p) || p.level() != s.level || s.until < clock) {
        SNARES.remove(i);
        continue;
      }
      if (clock % 10 == 0) {
        begin();
        ring(s.level, tint(s.color, .9f), s.at, s.radius, 10, .08);
      }
      var prey = clock % 3 != 0 ? java.util.Optional.<LivingEntity>empty() : foes(p, s.at, s.radius, 6).stream().filter(s.accept).findFirst();
      if (prey.isEmpty()) {
        i++;
        continue;
      }
      SNARES.remove(i);
      begin();
      dust(s.level, tint(s.color, 1.5f), s.at.x, s.at.y + .4, s.at.z, 24, .5, .4, .5, .02);
      try {
        s.effect.accept(prey.get());
      } catch (RuntimeException ex) {
        System.err.println("[noctis] spell snare failed: " + ex);
      }
    }
    for (int i = 0; i < FIELDS.size(); ) {
      var f = FIELDS.get(i);
      if (!live(players, f.p) || f.p.level() != f.level || f.until < clock) {
        FIELDS.remove(i);
        continue;
      }
      i++;
      if ((clock - f.start) % f.period != 0) continue;
      begin();
      try {
        f.pulse.accept(f);
      } catch (RuntimeException ex) {
        System.err.println("[noctis] spell field failed: " + ex);
      }
    }
  }
}
