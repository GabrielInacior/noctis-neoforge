package br.noctis;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;

/** Renders a summoned ally with its own rig, falling back to a guard rig while the art is missing. */
final class MinionRenderer extends MobRenderer<Minions.Minion, MinionRenderer.State, PactModel> {
  static final class State extends RigState {
    boolean ghost;
  }

  MinionRenderer(EntityRendererProvider.Context context) {
    super(context, PactModel.CACHE.computeIfAbsent("nightwing_guard0", PactModel::load), .4f);
    addLayer(new RigGlow<>(this));
  }

  @Override
  public State createRenderState() {
    return new State();
  }

  @Override
  public void extractRenderState(Minions.Minion m, State state, float partial) {
    super.extractRenderState(m, state, partial);
    String rig = m.data().rig();
    state.rig = PactModel.class.getResource("/assets/noctis/rigs/" + rig + ".json") != null ? rig : "nightwing_guard" + (m.kind % 3);
    state.attackTime = m.getAttackAnim(partial);
    state.ghost = Minions.GHOSTS.contains(m.data().id());
  }

  /** Spirit wolves and shadow clones are drawn translucent. */
  @Override
  protected net.minecraft.client.renderer.rendertype.RenderType getRenderType(State s, boolean visible, boolean translucent, boolean glowing) {
    if (s.ghost && visible) return net.minecraft.client.renderer.rendertype.RenderTypes.entityTranslucent(getTextureLocation(s));
    return super.getRenderType(s, visible, translucent, glowing);
  }

  @Override
  protected int getModelTint(State s) {
    return s.ghost ? net.minecraft.util.ARGB.color(168, 255, 255, 255) : -1;
  }

  @Override
  public void submit(State state, com.mojang.blaze3d.vertex.PoseStack pose, net.minecraft.client.renderer.SubmitNodeCollector collector, net.minecraft.client.renderer.state.level.CameraRenderState camera) {
    this.model = PactModel.CACHE.computeIfAbsent(state.rig, PactModel::load);
    super.submit(state, pose, collector, camera);
  }

  @Override
  public Identifier getTextureLocation(State state) {
    return PactModel.CACHE.computeIfAbsent(state.rig, PactModel::load).skin;
  }
}
