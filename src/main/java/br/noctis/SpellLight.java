package br.noctis;

import java.util.ArrayDeque;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.phys.Vec3;

/** Local particle choreography. One immutable cue per pulse instead of one packet per point. */
final class SpellLight {
  static final ArrayDeque<SpellLight> active = new ArrayDeque<>();
  static final double TAU = Math.PI * 2;
  static int budget;
  final ClientLevel world;
  final SpellCue c;
  final DustParticleOptions core, edge;
  final int life;
  /** Ticks a BOLT takes to fly from its start to its end. */
  final int flight;
  int age;

  SpellLight(ClientLevel world, SpellCue c) {
    this.world = world;
    this.c = c;
    int tint = c.color() & 0xffffff;
    int glint = (((tint & 0xfefefe) >>> 1) + 0x7f7f7f);
    core = new DustParticleOptions(tint, .7f);
    edge = new DustParticleOptions(glint, .5f);
    flight = Math.clamp(Math.round(c.start().distanceTo(c.end()) / 2.4), 3, 9);
    life =
        switch (c.style()) {
          case BOLT -> flight + 9;
          case BEAM -> 9;
          case LIGHTNING -> 6;
          case CHAIN -> 10;
          case THREAD, ARC -> 7;
          case FIELD -> 20;
          case GATE, CROWN -> 21;
          case SIGIL -> 13;
          default -> 12;
        };
  }

  static void accept(SpellCue c) {
    var l = Minecraft.getInstance().level;
    if (l == null) return;
    if (c.style() == SpellCue.Style.KICK) {
      SpellShake.accept(c);
      return;
    }
    if (active.size() >= 40) active.removeFirst();
    active.addLast(new SpellLight(l, c));
  }

  static void tick(Minecraft mc) {
    if (mc.level == null || mc.player == null) {
      active.clear();
      return;
    }
    if (mc.isPaused()) return;
    budget = switch(mc.options.particles().get()){
      case ALL -> 320; case DECREASED -> 140; case MINIMAL -> 32;
    };
    for (int i = active.size(); i > 0; i--) {
      var fx = active.removeFirst();
      if (fx.world != mc.level) continue;
      if (budget > 0) fx.frame();
      if (++fx.age < fx.life) active.addLast(fx);
    }
    if (!active.isEmpty()) active.addLast(active.removeFirst());
  }

  void dot(Vec3 v, int kind) {
    if (budget <= 0) return;
    budget--;
    if (kind == 2) {
      // each bloodline leaves its own mote (the same ones the server scatters where its props appear)
      var spark = ArtFx.sign(c.family());
      world.addParticle(spark, v.x, v.y, v.z, 0, .025, 0);
    } else world.addParticle(kind == 0 ? core : edge, v.x, v.y, v.z, 0, 0, 0);
  }

  // ------------------------------------------------------------------ the multi-layer projectile, beam, arc and chain

  static int mix(int a, int b, double t) {
    t = Math.clamp(t, 0, 1);
    int r = (int) (((a >> 16) & 255) * (1 - t) + ((b >> 16) & 255) * t), g = (int) (((a >> 8) & 255) * (1 - t) + ((b >> 8) & 255) * t), bl = (int) ((a & 255) * (1 - t) + (b & 255) * t);
    return (r << 16) | (g << 8) | bl;
  }

  /** White-hot tint of the spell colour (the core), the colour itself, and its dark (the tail and the scorch). */
  int hot() {
    return mix(c.color() & 0xffffff, 0xffffff, .7);
  }

  int deep() {
    return mix(c.color() & 0xffffff, 0x000000, .62);
  }

  static DustParticleOptions dust(int rgb, double size) {
    return new DustParticleOptions(rgb, (float) size);
  }

  /** One particle with a velocity, through the same client budget as {@link #dot}. */
  void fx(ParticleOptions o, Vec3 v, double vx, double vy, double vz) {
    if (budget <= 0) return;
    budget--;
    world.addParticle(o, v.x, v.y, v.z, vx, vy, vz);
  }

  Vec3[] frame3(Vec3 axis) {
    Vec3 side = axis.cross(Math.abs(axis.y) > .96 ? new Vec3(1, 0, 0) : new Vec3(0, 1, 0)).normalize();
    return new Vec3[] {side, axis.cross(side).normalize()};
  }

  /** A deterministic jitter in [-1, 1) so a flicker is the same on every client. */
  double noise(int i, int salt) {
    long h = (long) c.color() * 31 + i * 0x9E3779B97F4A7C15L + salt * 0xC2B2AE3D27D4EB4FL + age * 0x165667B19E3779F9L;
    h ^= h >>> 29;
    h *= 0xBF58476D1CE4E5B9L;
    h ^= h >>> 32;
    return ((h & 0xffff) / 32768.0) - 1;
  }

  /** The ground under a point: the top of the first solid block within three blocks below, else the point itself. */
  double groundY(Vec3 at) {
    var pos = BlockPos.containing(at.x, at.y, at.z);
    for (int i = 0; i <= 3; i++) {
      var p = pos.below(i);
      var st = world.getBlockState(p);
      if (!st.getCollisionShape(world, p).isEmpty()) return p.getY() + st.getCollisionShape(world, p).max(net.minecraft.core.Direction.Axis.Y);
    }
    return at.y;
  }

  /**
   * Where something ends: a white flash quad, a flat shock ring that expands, sparks of the house flung in a dome, smoke, and a ground
   * scorch (dark flecks on the block below that linger as smoke). {@code big} scales it for beams and heavy hits.
   */
  void impact(Vec3 at, Vec3 axis, double big) {
    RiteParticle.flash(world, c, at, (float) Math.min(.75, .42 * big), 7); // was .9 x big: at six blocks it was a three block blob that hid the foe
    var spark = ArtFx.sign(c.family());
    double y = groundY(at);
    boolean near = at.y - y < 2.6;
    for (int i = 0; i < 16; i++) {
      double a = TAU * i / 16;
      fx(ParticleTypes.END_ROD, at, Math.cos(a) * .2 * big, .02, Math.sin(a) * .2 * big);
      if (i % 2 == 0) fx(dust(hot(), 1.1), at, Math.cos(a) * .12 * big, .05, Math.sin(a) * .12 * big);
    }
    for (int i = 0; i < 6; i++) {
      double a = noise(i, 3) * Math.PI, e = .15 + Math.abs(noise(i, 4)) * .3;
      fx(spark, at, Math.cos(a) * e, .12 + Math.abs(noise(i, 5)) * .22, Math.sin(a) * e);
    }
    fx(ParticleTypes.POOF, at, 0, .02, 0);
    if (near) {
      int fleck = (int) (14 * big);
      for (int i = 0; i < fleck; i++) {
        double a = TAU * i / fleck + noise(i, 6), r = (.35 + Math.abs(noise(i, 7)) * .9) * big;
        fx(dust(mix(deep(), 0x000000, .3), 1.5), new Vec3(at.x + Math.cos(a) * r, y + .04, at.z + Math.sin(a) * r), 0, 0, 0);
      }
      for (int i = 0; i < 4; i++) fx(ParticleTypes.SMOKE, new Vec3(at.x + noise(i, 8) * .5, y + .1, at.z + noise(i, 9) * .5), 0, .03, 0);
    }
  }

  void bolt() {
    Vec3 axis = c.end().subtract(c.start()).normalize();
    Vec3[] fr = frame3(axis);
    double f = Math.min(1, (age + 1.0) / flight);
    Vec3 head = c.start().lerp(c.end(), f);
    if (age < flight) {
      // the glow: a white core, the colour around it, and a halo that turns
      fx(ParticleTypes.END_ROD, head, 0, 0, 0);
      fx(dust(hot(), 1.3), head.add(noise(1, 1) * .04, noise(2, 1) * .04, noise(3, 1) * .04), 0, 0, 0);
      fx(dust(c.color() & 0xffffff, 2.0), head, 0, 0, 0);
      for (int i = 0; i < 6; i++) {
        double a = TAU * i / 6 + age * .7;
        fx(dust(hot(), .8), head.add(fr[0].scale(Math.cos(a) * .24)).add(fr[1].scale(Math.sin(a) * .24)), 0, 0, 0);
      }
      // the trail: ten points behind the head, each smaller and darker than the one before, a spark now and then that falls
      for (int k = 1; k <= 10; k++) {
        Vec3 t = head.subtract(axis.scale(k * .42));
        if (t.subtract(c.start()).dot(axis) < 0) break;
        double u = k / 10.0, j = .015 * k;
        fx(dust(mix(c.color() & 0xffffff, deep(), u), 1.7 * (1 - u) + .3), t.add(noise(k, 11) * j, noise(k, 12) * j, noise(k, 13) * j), 0, 0, 0);
        if (k % 3 == 0) fx(ArtFx.sign(c.family()), t, noise(k, 14) * .01, -.03, noise(k, 15) * .01);
      }
    }
    if (age == flight - 1) impact(c.end(), axis, Math.max(.8, c.radius()));
    else if (age >= flight && age < flight + 6) {
      // afterglow: embers rise from the scorch
      fx(ArtFx.sign(c.family()), c.end().add(noise(age, 20) * .4, .1, noise(age, 21) * .4), 0, .04, 0);
      fx(dust(deep(), 1.2), c.end().add(noise(age, 22) * .5, .15 + age * .03, noise(age, 23) * .5), 0, .02, 0);
    }
  }

  void beam() {
    Vec3 axis = c.end().subtract(c.start()).normalize();
    Vec3[] fr = frame3(axis);
    double len = c.start().distanceTo(c.end());
    double step = Math.max(.5, len / 44);
    double u = (age + 1.0) / life;
    for (double d = 0; d <= len; d += step) {
      Vec3 v = c.start().add(axis.scale(d));
      double w = 1 - Math.abs(d / len - u) * 3;   // a bright pulse runs down the beam
      if (age < 5 && ((int) (d / step)) % 2 == 0) fx(dust(c.color() & 0xffffff, 1.9 - age * .25), v.add(fr[0].scale(noise((int) (d * 4), 31) * .14)).add(fr[1].scale(noise((int) (d * 4), 32) * .14)), 0, 0, 0);
      if (age < 4 || w > 0) fx(dust(hot(), age < 4 ? 1.0 : 1.4), v, 0, 0, 0);
      double a = d * 1.6 + age * 1.3;
      fx(dust(mix(c.color() & 0xffffff, 0xffffff, .35), .7), v.add(fr[0].scale(Math.cos(a) * .2)).add(fr[1].scale(Math.sin(a) * .2)), 0, 0, 0);
      if (age == 0 && ((int) (d / step)) % 3 == 0) fx(ParticleTypes.END_ROD, v, 0, 0, 0);
    }
    if (age == 0) {
      RiteParticle.flash(world, c, c.start().add(axis.scale(.5)), .4f, 6);   // the muzzle
      for (int i = 0; i < 8; i++) fx(ArtFx.sign(c.family()), c.start().add(axis.scale(.6)), axis.x * .3 + noise(i, 40) * .1, axis.y * .3 + noise(i, 41) * .1, axis.z * .3 + noise(i, 42) * .1);
    }
    if (age == 1) impact(c.end(), axis, 1.2);
  }

  void lightning() {
    Vec3 axis = c.end().subtract(c.start()).normalize();
    Vec3[] fr = frame3(axis);
    double len = c.start().distanceTo(c.end());
    int segs = Math.clamp((int) (len / .9), 3, 14);
    Vec3 prev = c.start();
    for (int i = 1; i <= segs; i++) {
      double f = (double) i / segs, env = Math.sin(Math.PI * f) * Math.min(.5, .12 + len * .03);
      Vec3 v = c.start().lerp(c.end(), f).add(fr[0].scale(noise(i, 50) * env)).add(fr[1].scale(noise(i, 51) * env));
      if (i == segs) v = c.end();
      for (int k = 1; k <= 3; k++) {
        Vec3 m = prev.lerp(v, k / 3.0);
        fx(dust(hot(), .9), m, 0, 0, 0);
        if (k == 3) fx(dust(c.color() & 0xffffff, 1.9), m, 0, 0, 0);
      }
      if (i % 3 == 1 && age < 4) fx(ParticleTypes.ELECTRIC_SPARK, v, noise(i, 52) * .1, noise(i, 53) * .1, noise(i, 54) * .1);
      if (i % 4 == 2) {
        // a fork: a short spur that wanders off the main line
        Vec3 dir = axis.scale(.5).add(fr[0].scale(noise(i, 55))).add(fr[1].scale(noise(i, 56))).normalize();
        for (int k = 1; k <= 3; k++) fx(dust(mix(c.color() & 0xffffff, 0xffffff, .3), 1.1 - k * .2), v.add(dir.scale(k * .45)), 0, 0, 0);
      }
      prev = v;
    }
    if (age == 0) {
      RiteParticle.flash(world, c, c.end(), .4f, 5);
      for (int i = 0; i < 6; i++) fx(ParticleTypes.ELECTRIC_SPARK, c.end(), noise(i, 57) * .25, Math.abs(noise(i, 58)) * .2, noise(i, 59) * .25);
    }
  }

  void chain() {
    Vec3 axis = c.end().subtract(c.start()).normalize();
    Vec3[] fr = frame3(axis);
    double len = c.start().distanceTo(c.end());
    double sag = Math.min(1.1, len * .14), form = Math.min(1, (age + 1.0) / 4);
    int links = Math.clamp((int) (len / .4), 3, 32);
    boolean full = age >= 4;
    for (int i = 0; i <= links; i++) {
      double f = (double) i / links;
      if (f > form + .02) break;
      if (full && (i + age) % 2 != 0) continue;   // once formed it only needs half the links drawn each tick
      Vec3 v = c.start().lerp(c.end(), f).add(0, -sag * 4 * f * (1 - f), 0);
      Vec3 turn = (i % 2 == 0) ? fr[0] : fr[1];     // links alternate their plane like a real chain
      double flash = age < 2 ? 1.2 : 0;
      fx(dust(i % 2 == 0 ? hot() : c.color() & 0xffffff, 1.2 + flash * .3), v.add(turn.scale(.07)), 0, 0, 0);
      fx(dust(deep(), 1.0), v.subtract(turn.scale(.07)), 0, 0, 0);
      if (i % 5 == 2 && age < 8) fx(ArtFx.sign(c.family()), v, 0, -.04, 0);   // drips
    }
    if (age == 3) impact(c.end(), axis, .7);
  }

  void polar(double angle, double radius, double y, int kind) {
    dot(c.start().add(Math.cos(angle) * radius, y, Math.sin(angle) * radius), kind);
  }

  void frame() {
    double u = (age + 1.0) / life,
        r = c.radius(),
        twist = (c.family() % 2 == 0 ? 1 : -1) * age * .17;
    if(age==0)RiteParticle.show(world,c,life);
    int arms = 4 + c.family() % 4;
    switch (c.style()) {
      case BOLT -> bolt();
      case BEAM -> beam();
      case LIGHTNING -> lightning();
      case CHAIN -> chain();
      case WAVE, SHARDS -> {
        double front = r * (1 - Math.pow(1 - u, 3));
        for (int i = 0; i < arms; i++) {
          double a = TAU * i / arms + twist * .48;
          for (int k = 0; k < 5; k++) {
            double y =
                c.style() == SpellCue.Style.SHARDS
                    ? Math.sin(u * Math.PI) * (1.8 - k * .24)
                    : .18 + .36 * Math.sin(u * Math.PI);
            polar(a + k * .048, front * (1 - k * .032), y, k == 0 ? 1 : 0);
          }
          if (age % 3 == 0) polar(a, front, .45, 2);
        }
        if (age == 2 || age == 7)
          for (int i = 0; i < 48; i++) polar(TAU * i / 48, r, .10, i % 4 == 0 ? 1 : 0);
      }
      case FIELD, SIGIL -> {
        // Counter-rotating seal, fixed outer border, points rising at each vertex.
        for (int j = 0; j < arms; j++) {
          double a = TAU * j / arms;
          for (int i = 0; i < 3; i++)
            polar(a + TAU * (i + age % 4 * 3) / (arms * 12), r, .13, i == 0 ? 1 : 0);
          double b = a - twist * .34;
          polar(b, .76 * r, .18, 1);
          if (age % 3 == 0) polar(a, r, .2 + u * .7, 2);
          if (age % 2 == 0) {
            double t = (age % 12) / 12.0;
            Vec3 v = c.start().add(Math.cos(a) * r, .16, Math.sin(a) * r);
            double next = a + TAU * 2 / arms;
            dot(v.lerp(c.start().add(Math.cos(next) * r, .16, Math.sin(next) * r), t), 0);
          }
        }
      }
      case GATE, CROWN -> {
        for (int i = 0; i < arms; i++) {
          double a = twist * 1.5 + i * TAU / arms;
          for (int k = 0; k < 3; k++) {
            double rise = Math.max(0, u - .028 * k);
            double reach =
                c.style() == SpellCue.Style.GATE
                    ? 1.25 - .95 * rise
                    : .62 + .32 * Math.sin(2 * Math.PI * rise);
            polar(a - k * .13, reach, .08 + rise * 2.45, k == 0 ? 1 : 0);
          }
          if (age % 4 == 0) polar(a, 1, .1 + u * 2, 2);
        }
      }
      case ARC, THREAD -> {
        Vec3 axis = c.end().subtract(c.start()).normalize();
        Vec3 side =
            axis.cross(Math.abs(axis.y) > .96 ? new Vec3(1, 0, 0) : new Vec3(0, 1, 0)).normalize();
        Vec3 up = axis.cross(side);
        int samples = Math.clamp((int) (c.start().distanceTo(c.end()) * 4), 12, 72);
        for (int i = 1; i <= samples; i++) {
          double f = (double) i / samples;
          if (age > 0 && Math.abs(f - u) > .16) continue;
          double a = f * TAU * 3 + age * .45;
          double w = Math.sin(Math.PI * f) * (c.style() == SpellCue.Style.ARC ? .26 : .13);
          Vec3 pos = c.start().lerp(c.end(), f);
          if (age == 0) dot(pos, 1);
          dot(pos.add(side.scale(Math.cos(a) * w)).add(up.scale(Math.sin(a) * w)), 0);
        }
        if (age == life - 1)
          for (int i = 0; i < 10; i++)
            dot(c.end().add(.28 * Math.cos(i * TAU / 10), .32 * Math.sin(i * TAU / 10), 0), i % 3);
      }
      case SWEEP -> {
        Vec3 axis = c.end().subtract(c.start()).normalize();
        for (int i = -9; i <= 9; i++) {
          Vec3 v = axis.yRot(i * .058f);
          dot(
              c.start().add(v.scale(r * u)).add(0, .24 * Math.sin(i * .35 + u * 4), 0),
              i % 3 == 0 ? 1 : 0);
        }
      }
    }
  }
}
