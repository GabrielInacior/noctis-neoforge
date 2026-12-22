package br.noctis;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;

/**
 * Faction people: a body composed for the person out of its faction, trade and rank ({@link TownLook#resident}), so that no two
 * counters in a market look alike; a named voice of the story keeps its own ({@link CastLook}).
 */
final class DenizenRenderer extends MobRenderer<Denizens.Denizen, DenizenRenderer.State, PactModel> {
  static final class State extends RigState {}

  DenizenRenderer(EntityRendererProvider.Context context) {
    super(context, PactModel.CACHE.computeIfAbsent("dawnwarden_guard0", PactModel::load), .5f);
    addLayer(new RigGlow<>(this));
  }

  @Override
  public State createRenderState() {
    return new State();
  }

  @Override
  public void extractRenderState(Denizens.Denizen d, State state, float partial) {
    super.extractRenderState(d, state, partial);
    state.rig = NemesisModel.ATLAS;
    state.own = NemesisModel.cast(CastLook.slug(d.getCustomName()));
    if (state.own == null) {
      int f = d.faction(), role = d.role(), rank = d.rank(), face = d.face();
      state.own = NemesisModel.town(1L << 40 | (long) f << 24 | role << 16 | rank << 8 | face, () -> TownLook.resident(f, role, rank, face));
    }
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
