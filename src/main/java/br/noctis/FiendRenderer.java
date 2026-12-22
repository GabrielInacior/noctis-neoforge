package br.noctis;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.resources.Identifier;

/** Renders a Gehena fiend with its rig, falling back to a guard rig while the art is missing. */
final class FiendRenderer extends MobRenderer<Fiends.Fiend, FiendRenderer.State, PactModel> {
  static final class State extends RigState {}

  FiendRenderer(EntityRendererProvider.Context context) {
    super(context, PactModel.CACHE.computeIfAbsent("nightwing_guard0", PactModel::load), .5f);
    addLayer(new RigGlow<>(this));
  }

  @Override
  public State createRenderState() {
    return new State();
  }

  @Override
  public void extractRenderState(Fiends.Fiend fiend, State state, float partial) {
    super.extractRenderState(fiend, state, partial);
    String rig = fiend.data().rig();
    state.rig = PactModel.class.getResource("/assets/noctis/rigs/" + rig + ".json") != null ? rig : "nightwing_guard" + (fiend.kind % 3);
    state.attackTime = fiend.getAttackAnim(partial);
    state.own = NemesisModel.of(NemesisBody.look(fiend.getCustomName()));
    if (state.own != null) state.rig = NemesisModel.ATLAS;
  }

  @Override
  public void submit(State state, com.mojang.blaze3d.vertex.PoseStack pose, net.minecraft.client.renderer.SubmitNodeCollector collector, net.minecraft.client.renderer.state.level.CameraRenderState camera) {
    this.model = state.own != null ? state.own : PactModel.CACHE.computeIfAbsent(state.rig, PactModel::load);
    super.submit(state, pose, collector, camera);
  }

  @Override
  public Identifier getTextureLocation(State state) {
    return state.own != null ? state.own.skin : PactModel.CACHE.computeIfAbsent(state.rig, PactModel::load).skin;
  }
}
