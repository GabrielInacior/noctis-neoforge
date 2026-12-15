package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.resources.Identifier;
import net.minecraft.util.context.ContextKey;

/** Draws every Dread boss with the rig named by its kind and feeds the active attack clip. */
final class DreadRenderer extends MobRenderer<Dread.Boss, DreadRenderer.State, PactModel> {
  /** Boss render state. NeoForge clears render-data maps after extraction, so use fields. */
  /** Boss render state. NeoForge clears render-data maps after extraction, so use fields. */
  static final class State extends RigState {
    String clip;
    float progress;
    boolean ward;
  }

  DreadRenderer(EntityRendererProvider.Context context) {
    super(context, PactModel.CACHE.computeIfAbsent("nightwing3", PactModel::load), .7f);
    addLayer(new RigGlow<>(this));
  }

  @Override
  public State createRenderState() {
    return new State();
  }

  static PactModel rig(State state) {
    return PactModel.CACHE.computeIfAbsent(state.rig, PactModel::load);
  }

  @Override
  public void extractRenderState(Dread.Boss boss, State state, float partial) {
    super.extractRenderState(boss, state, partial);
    int clip = boss.clip();
    state.rig = boss.kindData().rig();
    state.ward = boss.shielded();
    state.attackTime = boss.getAttackAnim(partial);
    if (clip > 0 && clip < Dread.CLIPS.length) {
      String name = Dread.CLIPS[clip];
      state.clip = name;
      state.progress = (boss.tickCount - boss.clipStart + partial) / Dread.LENGTH[clip];
      // Rigs without a dedicated clip fall back to repeated strikes.
      if (!rig(state).has(name)) state.attackTime = Math.min(.99f, (state.progress * 3) % 1);
    } else {
      state.clip = null;
      state.progress = 0;
    }
  }

  @Override
  public void submit(
      State state,
      PoseStack pose,
      net.minecraft.client.renderer.SubmitNodeCollector collector,
      net.minecraft.client.renderer.state.level.CameraRenderState camera) {
    this.model = rig(state);
    super.submit(state, pose, collector, camera);
  }

  @Override
  public Identifier getTextureLocation(State state) {
    return rig(state).skin;
  }
}
