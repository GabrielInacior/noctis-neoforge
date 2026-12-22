package br.noctis;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.resources.Identifier;

/** Faction people: rig npc_<faction>_<role>, else the faction's guard rig while art is missing. */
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
    var f = Denizens.FACTIONS[d.faction()];
    String base = "npc_" + f.id() + "_" + Denizens.ROLES[d.role()];
    int var = d.variant();
    String rig = var > 0 ? base + "_" + var : base;
    if (PactModel.class.getResource("/assets/noctis/rigs/" + rig + ".json") == null) rig = base;
    if (PactModel.class.getResource("/assets/noctis/rigs/" + rig + ".json") == null) rig = "npc_" + f.id();
    if (PactModel.class.getResource("/assets/noctis/rigs/" + rig + ".json") == null)
      rig = PactModel.IDS[f.clan()] + "_guard" + Math.min(2, d.role() % 3);
    state.rig = rig;
    // a named voice of the story has a body of its own (CastLook)
    state.own = NemesisModel.cast(CastLook.slug(d.getCustomName()));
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
