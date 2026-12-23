package br.noctis;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;

/** The ordinary people of the towns: a composed body by faction, work and face ({@link TownLook#folk}). */
final class TownFolkRenderer extends MobRenderer<TownFolk, TownFolkRenderer.State, PactModel> {
  static final class State extends RigState {
    int act;
  }

  TownFolkRenderer(EntityRendererProvider.Context context) {
    super(context, PactModel.CACHE.computeIfAbsent("dawnwarden_guard0", PactModel::load), .45f);
    addLayer(new RigGlow<>(this));
  }

  @Override
  public State createRenderState() {
    return new State();
  }

  @Override
  public void extractRenderState(TownFolk f, State state, float partial) {
    super.extractRenderState(f, state, partial);
    int faction = f.faction(), face = f.seed();
    var job = f.job();
    state.rig = NemesisModel.ATLAS;
    state.act = f.act();
    state.own = NemesisModel.town((long) faction << 24 | job.ordinal() << 16 | face, () -> TownLook.folk(faction, job, face));
  }

  @Override
  public void submit(State state, com.mojang.blaze3d.vertex.PoseStack pose, net.minecraft.client.renderer.SubmitNodeCollector collector, net.minecraft.client.renderer.state.level.CameraRenderState camera) {
    this.model = state.own;
    super.submit(state, pose, collector, camera);
  }

  @Override
  public Identifier getTextureLocation(State state) {
    return state.own.skin;
  }
}
