package br.noctis;

import java.util.ArrayDeque;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.particles.DustParticleOptions;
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
  int age;

  SpellLight(ClientLevel world, SpellCue c) {
    this.world = world;
    this.c = c;
    int tint = c.color() & 0xffffff;
    int glint = (((tint & 0xfefefe) >>> 1) + 0x7f7f7f);
    core = new DustParticleOptions(tint, 1.15f);
    edge = new DustParticleOptions(glint, .78f);
    life =
        switch (c.style()) {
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
      var spark =
          switch (c.family()) {
            case 0, 3, 6 -> ParticleTypes.CRIMSON_SPORE;
            case 1, 7 -> ParticleTypes.HAPPY_VILLAGER;
            case 2, 11 -> ParticleTypes.WITCH;
            case 4, 5 -> ParticleTypes.SNOWFLAKE;
            case 8, 9 -> ParticleTypes.FLAME;
            default -> ParticleTypes.END_ROD;
          };
      world.addParticle(spark, v.x, v.y, v.z, 0, .025, 0);
    } else world.addParticle(kind == 0 ? core : edge, v.x, v.y, v.z, 0, 0, 0);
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
