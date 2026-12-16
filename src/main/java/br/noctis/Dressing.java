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

  /**
   * Bloodline traits: wolf ears and a tail, pointed ears and fangs, horns, a halo, goggles or a
   * mask, and eyes that glow in the clan's colour, worn all the time once an Oath is sworn. Ears
   * and eyes hide under a helmet; the tail follows the walk.
   */
  void traits(PoseStack pose, SubmitNodeCollector collector, int light, AvatarRenderState s) {
    var mark = NoctisClient.mark(s.id);
    if (mark == null || mark.line() < 0 || mark.active()) return;
    String id = "trait_" + Bloodline.LINES[mark.line()].id();
    if (PactModel.class.getResource("/assets/noctis/rigs/" + id + ".json") == null) return;
    var model = PactModel.CACHE.computeIfAbsent(id, PactModel::load);
    boolean helmet = !s.headEquipment.isEmpty();
    var ears = model.bones.get("ears");
    var eyes = model.bones.get("eyes");
    if (ears != null) ears.visible = !helmet;
    if (eyes != null) eyes.visible = !helmet;
    var tail = model.bones.get("tail");
    if (tail != null) {
      float sway = (float) Math.sin(s.ageInTicks * .09f) * .16f + (float) Math.sin(s.walkAnimationPos * .6f) * .25f * Math.min(1, s.walkAnimationSpeed * 2);
      tail.yRot = sway;
      tail.xRot = s.isCrouching ? .5f : -.05f + .15f * Math.min(1, s.walkAnimationSpeed * 2);
    }
    var glow = RigGlow.FOUND.computeIfAbsent(id, r -> {
      var tex = net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", "textures/entity/" + r + "_glow.png");
      return net.minecraft.client.Minecraft.getInstance().getResourceManager().getResource(tex).isPresent() ? tex : null;
    });
    for (String name : new String[] {"head", "body"}) {
      var bone = model.bones.get(name);
      if (bone == null) continue;
      bone.loadPose(part(name).storePose());
      bone.visible = part(name).visible || name.equals("head");
      collector.submitModelPart(bone, pose, RenderTypes.entityCutout(model.skin), light, OverlayTexture.NO_OVERLAY, null, false, false, -1, null, s.outlineColor);
      if (glow != null && !helmet)
        collector.submitModelPart(bone, pose, RenderTypes.eyes(glow), 0xF000F0, OverlayTexture.NO_OVERLAY, null, false, false, -1, null, s.outlineColor);
    }
  }

  /** Attuned accessories (rings, pendants, belts, pins, charms, relics), tinted with each piece's colour. */
  void worn(PoseStack pose, SubmitNodeCollector collector, int light, AvatarRenderState s) {
    var mc = net.minecraft.client.Minecraft.getInstance();
    if (mc.level == null || !(mc.level.getEntity(s.id) instanceof net.minecraft.world.entity.player.Player who) || NoctisClient.mark(s.id) != null && NoctisClient.mark(s.id).active()) return;
    for (String id : who.getData(Accessories.WORN.get())) {
      var piece = Accessories.BY_ID.get(id);
      if (piece == null) continue;
      String rig = "acc_" + new String[] {"pendant", "ring", "charm", "belt", "pin", "relic"}[piece.cat()];
      var model = PactModel.CACHE.computeIfAbsent(rig, PactModel::load);
      var type = RenderTypes.entityCutout(model.skin);
      for (String name : PARTS) {
        var bone = model.bones.get(name);
        if (bone == null) continue;
        bone.loadPose(part(name).storePose());
        bone.visible = part(name).visible;
        collector.submitModelPart(bone, pose, type, light, OverlayTexture.NO_OVERLAY, null, false, false, 0xff000000 | piece.color(), null, s.outlineColor);
      }
    }
  }

  @Override
  public void submit(PoseStack pose, SubmitNodeCollector collector, int light, AvatarRenderState s, float yRot, float xRot) {
    if (s.isInvisible) return;
    traits(pose, collector, light, s);
    worn(pose, collector, light, s);
    for (var stack : new ItemStack[] {s.headEquipment, s.chestEquipment, s.legsEquipment, s.feetEquipment}) {
      String id = rig(stack);
      if (id == null || id.isEmpty()) continue;
      var model = PactModel.CACHE.computeIfAbsent(id, PactModel::load);
      var type = RenderTypes.entityCutout(model.skin);
      // Gems, runes and embers in <rig>_glow.png render again at full brightness.
      var glow = RigGlow.FOUND.computeIfAbsent(id, r -> {
        var tex = net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", "textures/entity/" + r + "_glow.png");
        return net.minecraft.client.Minecraft.getInstance().getResourceManager().getResource(tex).isPresent() ? tex : null;
      });
      for (String name : PARTS) {
        var bone = model.bones.get(name);
        if (bone == null) continue;
        bone.loadPose(part(name).storePose());
        bone.visible = part(name).visible || name.equals("head");
        collector.submitModelPart(bone, pose, type, light, OverlayTexture.NO_OVERLAY, null, false, stack.hasFoil(), -1, null, s.outlineColor);
        if (glow != null)
          collector.submitModelPart(bone, pose, RenderTypes.eyes(glow), 0xF000F0, OverlayTexture.NO_OVERLAY, null, false, false, -1, null, s.outlineColor);
      }
    }
  }
}
