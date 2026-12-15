package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.EntityModelSet;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.model.player.PlayerCapeModel;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;

/**
 * Capes for bloodline chestplates from the Ascendant tier up. Each set has its own cloth;
 * Eternal pieces have a second, grander one. Uses the vanilla cape model, so it sways.
 */
final class Mantle extends RenderLayer<AvatarRenderState, PlayerModel> {
  static final Map<String, Identifier> FOUND = new HashMap<>();
  final HumanoidModel<AvatarRenderState> model;

  Mantle(RenderLayerParent<AvatarRenderState, PlayerModel> parent, EntityModelSet models) {
    super(parent);
    model = new PlayerCapeModel(models.bakeLayer(ModelLayers.PLAYER_CAPE));
  }

  static Identifier texture(String name) {
    return FOUND.computeIfAbsent(name, n -> {
      var id = Identifier.fromNamespaceAndPath("noctis", "textures/entity/cape/" + n + ".png");
      return Minecraft.getInstance().getResourceManager().getResource(id).isPresent() ? id : null;
    });
  }

  @Override
  public void submit(
      PoseStack pose, SubmitNodeCollector collector, int light, AvatarRenderState state, float yRot, float xRot) {
    if (state.isInvisible || state.chestEquipment.isEmpty()) return;
    int line = Bloodline.lineOf(state.chestEquipment);
    if (line < 0 || Bloodline.signature(state.chestEquipment)) return;
    int tier = Bloodline.tier(Runes.key(state.chestEquipment));
    if (tier < 2) return;
    String set = Bloodline.LINES[line].id();
    var tex = tier == 4 && texture(set + "_eternal") != null ? texture(set + "_eternal") : texture(set);
    if (tex == null) return;
    pose.pushPose();
    pose.translate(0, -.053125f, .06875f);
    collector.submitModel(model, state, pose, RenderTypes.entityCutout(tex), light, OverlayTexture.NO_OVERLAY, state.outlineColor, null);
    pose.popPose();
  }
}
