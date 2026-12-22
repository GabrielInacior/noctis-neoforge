package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;

/**
 * Emissive pass for rigged creatures: eyes, runes, magma seams and gems in
 * {@code <rig>_glow.png} render at full brightness and count as emissive for shader packs.
 */
final class RigGlow<S extends RigState> extends RenderLayer<S, PactModel> {
  static final Map<String, Identifier> FOUND = new HashMap<>();

  RigGlow(RenderLayerParent<S, PactModel> parent) {
    super(parent);
  }

  @Override
  public void submit(PoseStack pose, SubmitNodeCollector collector, int light, S state, float yRot, float xRot) {
    var tex = FOUND.computeIfAbsent(state.rig, r -> {
      var id = Identifier.fromNamespaceAndPath("noctis", "textures/entity/" + r + "_glow.png");
      return Minecraft.getInstance().getResourceManager().getResource(id).isPresent() ? id : null;
    });
    if (tex == null || state.isInvisible) return;
    var model = state.own != null ? state.own : PactModel.CACHE.computeIfAbsent(state.rig, PactModel::load);
    collector.submitModel(model, state, pose, RenderTypes.eyes(tex), 0xF000F0, OverlayTexture.NO_OVERLAY, state.outlineColor, null);
  }
}
