package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.EntityModelSet;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.model.player.PlayerCapeModel;
import net.minecraft.client.model.object.armorstand.ArmorStandArmorModel;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.ArmorStandRenderState;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;

/**
 * Capes for bloodline chestplates from the Ascendant tier up, and for the two plain cloaks (travelling cloak, wraith mantle). Each set
 * has its own cloth; Eternal pieces have a second, grander one. Uses the vanilla cape model, so it sways with the wearer.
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

  /** A cape of the plain gear layer: texture under textures/entity/cape and whether it is drawn see-through (the shroud). */
  record Plain(Identifier texture, boolean ghost) {}

  /** The cape a chest item hangs behind its wearer, or null: a bloodline chestplate from the Ascendant tier up, or one of the two plain cloaks. */
  static Plain capeOf(net.minecraft.world.item.ItemStack chest) {
    if (chest.isEmpty()) return null;
    String worn = GearKit.wornId(chest);
    if (GearKit.isCloak(worn)) {
      var tex = texture(worn);
      return tex == null ? null : new Plain(tex, worn.equals("wraith_mantle"));
    }
    int line = Bloodline.lineOf(chest);
    if (line < 0 || Bloodline.signature(chest)) return null;
    int tier = Bloodline.tier(Runes.key(chest));
    if (tier < 2) return null;
    String set = Bloodline.LINES[line].id();
    var tex = tier == 4 && texture(set + "_eternal") != null ? texture(set + "_eternal") : texture(set);
    return tex == null ? null : new Plain(tex, false);
  }

  static net.minecraft.client.renderer.rendertype.RenderType type(Plain c) {
    return c.ghost() ? RenderTypes.entityTranslucent(c.texture()) : RenderTypes.entityCutout(c.texture());
  }

  @Override
  public void submit(
      PoseStack pose, SubmitNodeCollector collector, int light, AvatarRenderState state, float yRot, float xRot) {
    if (state.isInvisible) return;
    var cape = capeOf(state.chestEquipment);
    if (cape == null) return;
    pose.pushPose();
    pose.translate(0, -.053125f, .06875f);
    collector.submitModel(model, state, pose, type(cape), light, OverlayTexture.NO_OVERLAY, state.outlineColor, null);
    pose.popPose();
  }

  /**
   * The same capes on an armour stand. A stand has no walking, so the cape hangs at the vanilla rest angle; it uses the
   * player's cape model with a default state (the shroud and the travelling cloak are items people put on stands to show them).
   */
  static final class OnStand extends RenderLayer<ArmorStandRenderState, ArmorStandArmorModel> {
    final HumanoidModel<AvatarRenderState> model;
    final AvatarRenderState rest = new AvatarRenderState();

    OnStand(RenderLayerParent<ArmorStandRenderState, ArmorStandArmorModel> parent, EntityModelSet models) {
      super(parent);
      model = new PlayerCapeModel(models.bakeLayer(ModelLayers.PLAYER_CAPE));
      model.setupAnim(rest);
    }

    @Override
    public void submit(PoseStack pose, SubmitNodeCollector collector, int light, ArmorStandRenderState state, float yRot, float xRot) {
      if (state.isInvisible) return;
      var cape = capeOf(state.chestEquipment);
      if (cape == null) return;
      pose.pushPose();
      pose.translate(0, -.053125f, .06875f);
      collector.submitModel(model, rest, pose, type(cape), light, OverlayTexture.NO_OVERLAY, state.outlineColor, null);
      pose.popPose();
    }
  }
}
