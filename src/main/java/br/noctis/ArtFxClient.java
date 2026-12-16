package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;

/**
 * The motion of the bloodline art props (see {@link ArtFx.Def}). Entity space is flipped here (y points down, the model's
 * front is -z and turns with the prop's body), so a rise of h blocks is a translation of -h and a forward travel of f blocks
 * a translation of -f along z. Every prop also plays its own idle clip (wings, rings, pages) from its rig.
 */
final class ArtFxClient {
  private ArtFxClient() {}

  private static void up(PoseStack pose, float h) {
    pose.translate(0, -h, 0);
  }

  private static float ease(float x) {
    x = Math.clamp(x, 0, 1);
    return 1 - (1 - x) * (1 - x) * (1 - x);
  }

  private static void spin(PoseStack pose, int axis, float deg) {
    pose.mulPose((axis == 0 ? Axis.XP : axis == 1 ? Axis.YP : Axis.ZP).rotationDegrees(deg));
  }

  static void pose(FxRenderer.State s, PoseStack pose) {
    var d = s.art;
    float t = s.age, life = s.life, left = life - t;
    float z = s.size * d.scale;
    float pop = ease(t / Math.max(1, d.in));
    float over = t < d.in ? 1 + d.over * (float) Math.sin(t / Math.max(1, d.in) * Math.PI) : 1;
    float fade = Math.clamp(left / Math.max(1, d.out), 0, 1);
    switch (d.anim) {
      case ERUPT -> {
        // rises with an overshoot, holds, then sinks; a tilted one (jaws) closes as it comes up
        float rise = pop * over;
        if (d.tilt != 0) pose.mulPose(Axis.XP.rotationDegrees(-d.tilt * (1 - pop)));
        pose.mulPose(Axis.YP.rotationDegrees(t * d.spin));
        float w = z * (.85f + .15f * rise) * fade;
        pose.scale(w, z * rise * fade, w);
      }
      case DROP -> {
        // falls from d.rise blocks, shakes on landing, then sinks into the ground
        float fall = Math.clamp(t / Math.max(1, d.in), 0, 1);
        float shake = t > d.in && t < d.in + 7 ? (float) Math.sin(t * 2.6f) * (d.in + 7 - t) * .4f : 0;
        up(pose, (1 - fall * fall) * d.rise - (1 - fade) * 1.6f * z);
        pose.mulPose(Axis.ZP.rotationDegrees(d.tilt * (1 - fall) + shake));
        pose.scale(z, z, z);
      }
      case GROW -> {
        // pops in with an overshoot, hovers and pulses, thins out; flat props only widen
        float k = pop * fade * over;
        float pulse = 1 + .04f * (float) Math.sin(t * .7f);
        if (d.flat) pose.translate(0, -.03f, 0);
        else up(pose, d.rise + d.drift * Math.min(1, t / Math.max(1, life)));
        pose.mulPose(Axis.YP.rotationDegrees(t * d.spin));
        if (d.flat) pose.scale(z * k * pulse, 1, z * k * pulse);
        else pose.scale(z * k * pulse, z * k * pulse, z * k * pulse);
      }
      case EXPAND -> {
        // a ring that spreads to its full radius over its whole life
        float r = z * ease(t / Math.max(1, life));
        pose.translate(0, -.05f, 0);
        pose.scale(r, Math.max(.3f, fade), r);
      }
      case FLY -> {
        // flies along its heading: speed per tick, optional gravity, tilted to the path, spinning on an axis
        float f = s.vh * t;
        float h = s.vy * t - .5f * d.g * t * t;
        float pitch = (float) Math.toDegrees(Math.atan2(s.vy - d.g * t, Math.max(.001f, s.vh)));
        float k = Math.min(1, t / Math.max(1, d.in)) * Math.clamp(left / Math.max(1, d.out), 0, 1);
        pose.translate(0, -h, -f);
        up(pose, .375f * z);
        pose.mulPose(Axis.XP.rotationDegrees(-pitch));
        if (d.spin != 0) spin(pose, d.axis, t * d.spin);
        pose.scale(z * k, z * k, z * k);
        up(pose, -.375f);
      }
      case THRUST -> {
        // slides forward d.reach blocks and stops; its vy is the pitch in degrees
        float f = d.reach * ease(t / Math.max(1, d.in));
        float k = Math.min(1, t / 1.5f) * fade;
        pose.translate(0, 0, -f);
        up(pose, .375f * z);
        pose.mulPose(Axis.XP.rotationDegrees(-s.vy));
        pose.scale(z * k, z * k, z * k);
        up(pose, -.375f);
      }
      case SWEEP -> {
        // a crescent that reveals itself and swings through d.spin degrees about its middle
        float sweep = ease(t / Math.max(1, d.in));
        up(pose, d.rise);
        pose.mulPose(Axis.ZP.rotationDegrees(s.ph + (sweep - .5f) * d.spin));
        pose.scale(z * Math.max(.05f, sweep), z * (.75f + .25f * sweep) * fade, z);
        up(pose, -.875f);
      }
      case ORBIT -> {
        // circles the spot where it was placed (the server rides it on its caster)
        double a = Math.toRadians(s.ph + t * d.spin);
        float k = pop * fade;
        float bob = .12f * (float) Math.sin(t * .25f + s.ph);
        pose.translate((float) Math.cos(a) * d.reach, -(d.rise + bob), (float) Math.sin(a) * d.reach);
        pose.mulPose(Axis.YP.rotationDegrees(t * d.turn));
        pose.scale(z * k, z * k, z * k);
      }
    }
  }
}
