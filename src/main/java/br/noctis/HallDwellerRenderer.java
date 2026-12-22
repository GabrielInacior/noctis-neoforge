package br.noctis;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;

/** The residents of the Hall of Oaths, drawn with the rig each was given, unchanged. */
final class HallDwellerRenderer extends MobRenderer<HallDweller, HallDwellerRenderer.State, PactModel> {
  static final class State extends RigState {}

  HallDwellerRenderer(EntityRendererProvider.Context context) {
    super(context, PactModel.CACHE.computeIfAbsent("nightwing_guard0", PactModel::load), .4f);
    addLayer(new RigGlow<>(this));
  }

  @Override
  public State createRenderState() {
    return new State();
  }

  @Override
  public void extractRenderState(HallDweller d, State state, float partial) {
    super.extractRenderState(d, state, partial);
    state.rig = d.rig();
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
