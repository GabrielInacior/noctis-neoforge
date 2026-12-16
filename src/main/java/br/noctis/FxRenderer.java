package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;

/**
 * Draws a boss-attack prop and animates it by code: lances rise with a little overshoot, blades fall and shake on
 * impact, claws sweep, circles unfurl and turn, rings expand, orbs spin and pulse, pillars shoot up and thin out.
 */
final class FxRenderer extends MobRenderer<Fx.Prop, FxRenderer.State, PactModel> {
  static final class State extends RigState {
    Fx.Shape shape = Fx.Shape.LANCE;
    float age, life = 20, size = 1;
    /** Bloodline art prop (null for the boss props): its behaviour, travel speed, start angle. */
    ArtFx.Def art;
    float vh, vy, ph;
  }

  FxRenderer(EntityRendererProvider.Context context) {
    super(context, PactModel.CACHE.computeIfAbsent("fx_lance_violet", PactModel::load), 0f);
    addLayer(new RigGlow<>(this));
  }

  @Override
  public State createRenderState() {
    return new State();
  }

  @Override
  public void extractRenderState(Fx.Prop p, State state, float partial) {
    super.extractRenderState(p, state, partial);
    state.shape = p.shape();
    state.art = p.art();
    state.vh = p.getEntityData().get(Fx.Prop.VH);
    state.vy = p.getEntityData().get(Fx.Prop.VY);
    state.ph = p.getEntityData().get(Fx.Prop.PH);
    state.rig = state.art != null ? state.art.rigId() : Fx.rig(state.shape, p.palette());
    state.age = p.tickCount + partial;
    state.life = p.getEntityData().get(Fx.Prop.LIFE);
    state.size = p.getEntityData().get(Fx.Prop.SIZE);
  }

  /** Entity space is flipped here (y points down), so a rise of h blocks is a translation of -h. */
  private static void up(PoseStack pose, float h) {
    pose.translate(0, -h, 0);
  }

  private static float ease(float x) {
    x = Math.clamp(x, 0, 1);
    return 1 - (1 - x) * (1 - x) * (1 - x);
  }

  @Override
  protected void scale(State s, PoseStack pose) {
    if (s.art != null) {
      ArtFxClient.pose(s, pose);
      return;
    }
    float t = s.age, left = s.life - s.age, z = s.size;
    switch (s.shape) {
      case LANCE -> {
        // up with overshoot, hold, then sink
        float rise = ease(t / 5f) * (t < 5 ? 1 + .12f * (float) Math.sin(t / 5f * Math.PI) : 1);
        float sink = Math.clamp(left / 6f, 0, 1);
        pose.scale(z * (.8f + .2f * rise) * sink, z * 1.7f * rise * sink, z * (.8f + .2f * rise) * sink);
        pose.mulPose(Axis.YP.rotationDegrees(s.age * 1.5f));
      }
      case BLADE -> {
        // a fall of eight ticks, a shake on impact, a slow sink
        float fall = Math.clamp(t / 8f, 0, 1);
        float h = (1 - fall * fall) * 9f;
        float shake = t > 8 && t < 14 ? (float) Math.sin(t * 2.4f) * (14 - t) * .5f : 0;
        float sink = left < 8 ? (1 - left / 8f) * 1.2f : 0;
        up(pose, h - sink);
        pose.mulPose(Axis.XP.rotationDegrees(shake));
        pose.mulPose(Axis.ZP.rotationDegrees(shake * .6f));
        pose.scale(z * 1.5f, z * 1.5f, z * 1.5f);
      }
      case CLAW -> {
        // a quick sweep that reveals the strips top to bottom, then thins and vanishes
        float sweep = ease(t / 4f);
        float thin = Math.clamp(left / 6f, 0, 1);
        pose.mulPose(Axis.ZP.rotationDegrees(-26));
        up(pose, .1f);
        pose.scale(z * 1.6f * thin, z * 1.6f * sweep, z * 1.6f);
      }
      case SIGIL -> {
        float grow = ease(t / 6f), fade = Math.clamp(left / 8f, 0, 1);
        pose.translate(0, -.03f, 0);
        pose.mulPose(Axis.YP.rotationDegrees(s.age * 3f));
        pose.scale(z * grow * fade, 1, z * grow * fade);
      }
      case RING -> {
        float r = z * ease(t / s.life);
        pose.translate(0, -.05f, 0);
        pose.scale(r, 1, r);
      }
      case ORB -> {
        float in = ease(t / 4f), out = Math.clamp(left / 4f, 0, 1);
        float pulse = 1 + .12f * (float) Math.sin(s.age * .9f);
        up(pose, .75f);
        pose.mulPose(Axis.YP.rotationDegrees(s.age * 14f));
        pose.mulPose(Axis.XP.rotationDegrees(s.age * 9f));
        pose.scale(z * in * out * pulse, z * in * out * pulse, z * in * out * pulse);
        up(pose, -.75f);
      }
      case PILLAR -> {
        float shoot = ease(t / 3f), thin = Math.clamp(left / 8f, 0, 1);
        pose.scale(z * thin * (1 + .06f * (float) Math.sin(s.age)), z * 1.8f * shoot, z * thin * (1 + .06f * (float) Math.sin(s.age)));
      }
      case FEATHER -> {
        // drifts down in six ticks, swaying, then thins away
        float fall = ease(t / 6f), thin = Math.clamp(left / 5f, 0, 1);
        up(pose, (1 - fall) * 3f);
        pose.mulPose(Axis.ZP.rotationDegrees((float) Math.sin(t * .55f) * 16 * (1 - fall * .5f)));
        pose.mulPose(Axis.XP.rotationDegrees((float) Math.cos(t * .4f) * 10));
        pose.scale(z * 1.1f * thin, z * 1.1f * thin, z * 1.1f * thin);
      }
      case THORN -> {
        // erupts with overshoot, holds, then recedes
        float rise = ease(t / 4f) * (t < 4 ? 1 + .18f * (float) Math.sin(t / 4f * Math.PI) : 1);
        float out = Math.clamp(left / 6f, 0, 1);
        pose.mulPose(Axis.YP.rotationDegrees(s.age * 2f));
        pose.scale(z * (.85f + .15f * rise) * out, z * 1.4f * rise * out, z * (.85f + .15f * rise) * out);
      }
      case ICICLE -> {
        // shoots up fast to the height its size gives it, with a little overshoot, then sinks
        float shoot = ease(t / 3f) * (t < 3 ? 1 + .15f * (float) Math.sin(t / 3f * Math.PI) : 1);
        float sink = Math.clamp(left / 6f, 0, 1);
        pose.scale(z * .9f * sink, z * 1.7f * shoot * sink, z * .9f * sink);
      }
      case SUNBLADE -> {
        // descends from above, plants itself and pulses with light
        float fall = ease(t / 10f), pulse = t > 10 ? 1 + .06f * (float) Math.sin((t - 10) * .5f) : 1;
        float sink = left < 8 ? (1 - left / 8f) * 1.6f : 0;
        up(pose, (1 - fall) * 8f - sink);
        pose.mulPose(Axis.YP.rotationDegrees(s.age * .8f));
        pose.scale(z * pulse, z * pulse, z * pulse);
      }
      case TENDRIL -> {
        // rises writhing, stretches and sways, then thins
        float rise = ease(t / 6f), thin = Math.clamp(left / 6f, 0, 1);
        pose.mulPose(Axis.ZP.rotationDegrees((float) Math.sin(t * .7f) * 12));
        pose.mulPose(Axis.XP.rotationDegrees((float) Math.cos(t * .9f) * 12));
        pose.scale(z * (1 + .1f * (float) Math.sin(t * 1.1f)) * thin, z * 1.5f * rise * (1 + .1f * (float) Math.sin(t * .8f)) * thin, z * thin);
      }
      case FANG -> {
        // the jaw opens wide, snaps shut in two ticks and shakes, then fades
        float snap = ease((t - 1) / 2.5f), thin = Math.clamp(left / 4f, 0, 1);
        pose.mulPose(Axis.XP.rotationDegrees(-38 * (1 - snap)));
        pose.scale(z * 1.2f * thin, z * (1.7f - .6f * snap) * thin, z * 1.2f * thin);
      }
      case STAKE -> {
        // drops in, shudders on landing, then stands and burns
        float fall = Math.clamp(t / 4f, 0, 1);
        float shake = t > 4 && t < 9 ? (float) Math.sin(t * 3f) * (9 - t) * .6f : 0;
        float sink = left < 6 ? (1 - left / 6f) * 1.4f : 0;
        up(pose, (1 - fall * fall) * 5f - sink);
        pose.mulPose(Axis.ZP.rotationDegrees(shake));
        pose.scale(z * (1 + .03f * (float) Math.sin(s.age * 1.3f)), z, z * (1 + .03f * (float) Math.sin(s.age * 1.3f)));
      }
      case GEYSER -> {
        // shoots up in three ticks, then falls back while it widens and wobbles
        float shoot = ease(t / 3f), fall = Math.clamp(left / 10f, 0, 1);
        float wide = 1 + (1 - fall) * .5f + .05f * (float) Math.sin(t * 1.5f);
        pose.scale(z * wide, z * 2f * shoot * fall, z * wide);
      }
      case RIFT -> {
        // opens, spins up faster and faster, then collapses in on itself
        float open = ease(t / 8f), close = Math.clamp(left / 8f, 0, 1);
        float pulse = 1 + .08f * (float) Math.sin(t * .9f);
        pose.mulPose(Axis.YP.rotationDegrees(t * (4 + t * .35f)));
        pose.scale(z * open * close * pulse, z * open * close, z * open * close * pulse);
      }
      case AXE -> {
        // falls tilted in eight ticks, bites in, shakes in its haft, then sinks
        float fall = Math.clamp(t / 8f, 0, 1);
        float shake = t > 8 && t < 18 ? (float) Math.sin(t * 2.6f) * (18 - t) * .8f : 0;
        float sink = left < 8 ? (1 - left / 8f) * 1.6f : 0;
        up(pose, (1 - fall * fall) * 10f - sink);
        pose.mulPose(Axis.ZP.rotationDegrees((1 - fall) * 40 + shake));
        pose.scale(z * 1.2f, z * 1.2f, z * 1.2f);
      }
    }
  }

  /** Flying props leave their spawn point far behind: widen the box the frustum test uses. */
  @Override
  protected net.minecraft.world.phys.AABB getBoundingBoxForCulling(Fx.Prop p) {
    var def = p.art();
    if (def == null) return super.getBoundingBoxForCulling(p);
    float reach = (Math.abs(p.getEntityData().get(Fx.Prop.VH)) + Math.abs(p.getEntityData().get(Fx.Prop.VY))) * p.getEntityData().get(Fx.Prop.LIFE) + def.reach + 3 * p.getEntityData().get(Fx.Prop.SIZE) * Math.max(1, def.span / 2) + 4;
    return p.getBoundingBox().inflate(reach);
  }

  /** Art props are drawn lit: at night a dark texture (draugr, nightblade, strigoi) would vanish against the sky. */
  @Override
  protected int getBlockLightLevel(Fx.Prop p, net.minecraft.core.BlockPos pos) {
    return p.art() != null ? 14 : super.getBlockLightLevel(p, pos);
  }

  @Override
  protected int getSkyLightLevel(Fx.Prop p, net.minecraft.core.BlockPos pos) {
    return p.art() != null ? Math.max(12, super.getSkyLightLevel(p, pos)) : super.getSkyLightLevel(p, pos);
  }

  @Override
  protected net.minecraft.client.renderer.rendertype.RenderType getRenderType(State s, boolean visible, boolean translucent, boolean glowing) {
    if (s.art != null && s.art.ghost) return net.minecraft.client.renderer.rendertype.RenderTypes.entityTranslucent(getTextureLocation(s));
    return super.getRenderType(s, visible, translucent, glowing);
  }

  /** Ghost props (spectral bears, afterimages) are drawn translucent and fade out with their life. */
  @Override
  protected int getModelTint(State s) {
    if (s.art == null || !s.art.ghost) return -1;
    float fade = Math.clamp((s.life - s.age) / Math.max(1f, s.art.out), 0, 1);
    return net.minecraft.util.ARGB.color((int) (255 * s.art.alpha * fade), 255, 255, 255);
  }

  @Override
  public void submit(State state, PoseStack pose, net.minecraft.client.renderer.SubmitNodeCollector collector, net.minecraft.client.renderer.state.level.CameraRenderState camera) {
    this.model = PactModel.CACHE.computeIfAbsent(state.rig, PactModel::load);
    super.submit(state, pose, collector, camera);
  }

  @Override
  public Identifier getTextureLocation(State state) {
    return PactModel.CACHE.computeIfAbsent(state.rig, PactModel::load).skin;
  }
}
