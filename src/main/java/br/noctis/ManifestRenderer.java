package br.noctis;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;

/** Draws a bloodline's manifestation with its stage III form rig, glowing. */
final class ManifestRenderer extends MobRenderer<Hall.Manifest, ManifestRenderer.State, PactModel> {
  static final class State extends RigState {}

  ManifestRenderer(EntityRendererProvider.Context context) {
    super(context, PactModel.CACHE.computeIfAbsent("nightwing_guard0", PactModel::load), 0f);
    addLayer(new RigGlow<>(this));
  }

  @Override
  public State createRenderState() {
    return new State();
  }

  @Override
  public void extractRenderState(Hall.Manifest m, State state, float partial) {
    super.extractRenderState(m, state, partial);
    String rig = "form_" + Bloodline.LINES[m.line()].id() + "_3";
    state.rig = PactModel.class.getResource("/assets/noctis/rigs/" + rig + ".json") != null ? rig : "nightwing_guard0";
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
