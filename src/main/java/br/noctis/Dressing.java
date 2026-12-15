package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;

/**
 * 3D armour: crests, pauldrons, collars, tassets, fur mantles and boot cuffs drawn on top of the
 * flat armour texture. Each worn piece may have a rig {@code armor_<tier><set>_<piece>} (or the
 * tierless {@code armor_<set>_<piece>}) whose top-level bones are named after the player's
 * parts; every bone follows its part's pose.
 */
final class Dressing extends RenderLayer<AvatarRenderState, PlayerModel> {
  static final String[] PARTS = {"head", "body", "right_arm", "left_arm", "right_leg", "left_leg"};
  static final Map<String, String> FOUND = new HashMap<>();

  Dressing(RenderLayerParent<AvatarRenderState, PlayerModel> parent) {
    super(parent);
  }

  static String rig(ItemStack stack) {
    if (stack.isEmpty() || Bloodline.lineOf(stack) < 0 || Bloodline.signature(stack)) return null;
    String id = Runes.key(stack);
    return FOUND.computeIfAbsent(id, key -> {
      String piece = key.substring(key.lastIndexOf('_') + 1);
      int line = Bloodline.lineOf(stack);
      String set = Bloodline.LINES[line].id(), tier = Foundry.TIERS[Bloodline.tier(key)];
      for (String name : new String[] {"armor_" + tier + set + "_" + piece, "armor_" + set + "_" + piece})
        if (PactModel.class.getResource("/assets/noctis/rigs/" + name + ".json") != null) return name;
      return "";
    });
  }

  ModelPart part(String name) {
    var m = getParentModel();
    return switch (name) {
      case "head" -> m.head;
      case "body" -> m.body;
      case "right_arm" -> m.rightArm;
      case "left_arm" -> m.leftArm;
      case "right_leg" -> m.rightLeg;
      default -> m.leftLeg;
    };
  }

  @Override
  public void submit(PoseStack pose, SubmitNodeCollector collector, int light, AvatarRenderState s, float yRot, float xRot) {
    if (s.isInvisible) return;
    for (var stack : new ItemStack[] {s.headEquipment, s.chestEquipment, s.legsEquipment, s.feetEquipment}) {
      String id = rig(stack);
      if (id == null || id.isEmpty()) continue;
      var model = PactModel.CACHE.computeIfAbsent(id, PactModel::load);
      var type = RenderTypes.entityCutout(model.skin);
      for (String name : PARTS) {
        var bone = model.bones.get(name);
        if (bone == null) continue;
        bone.loadPose(part(name).storePose());
        bone.visible = part(name).visible || name.equals("head");
        collector.submitModelPart(bone, pose, type, light, OverlayTexture.NO_OVERLAY, null, false, stack.hasFoil(), -1, null, s.outlineColor);
      }
    }
  }
}
