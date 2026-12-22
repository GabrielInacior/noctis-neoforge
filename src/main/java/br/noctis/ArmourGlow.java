package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.object.armorstand.ArmorStandArmorModel;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.ArmorModelSet;
import net.minecraft.client.renderer.entity.ArmorStandRenderer;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.ArmorStandRenderState;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

/**
 * Glow and relief of the plain-gear armour sets (docs/GEAR.md "Armour art"), worn by players and by armour stands.
 *
 * <p>Glow: the equipment asset system has no emissive layer, so the pixels of {@code textures/entity/equipment/humanoid_glow/<set>.png} and
 * {@code humanoid_leggings_glow/<set>.png} (the 64x32 layout of the worn layers: ember veins, runes, rays, eyes) are drawn again over the armour
 * at full brightness on the same model, as {@link RigGlow} does for creatures.
 *
 * <p>Relief: a set that has a rig {@code armor_<set>_<piece>} (tools/gear_armour_rigs.py: horns, crests, pauldrons, tassets, drawn like the 3D
 * bloodline regalia of {@link Dressing}) gets its cubes drawn on top of the flat layer, each bone following the part it is named after, plus the
 * rig's own {@code _glow.png}. A set without any of these files costs one cached lookup.
 */
final class ArmourGlow<S extends HumanoidRenderState, M extends HumanoidModel<S>> extends RenderLayer<S, M> {
  private static final String[] PIECES = {"helmet", "chestplate", "leggings", "boots"};
  private static final EquipmentSlot[] SLOTS = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
  static final Map<String, Identifier> FOUND = new HashMap<>();
  static final Map<String, String> RIGS = new HashMap<>();

  /** The armour meshes, one baked root per slot (only the parts of that slot), inflated by 0.15 so the glow never loses the depth test to the armour. */
  private final ArmorModelSet<ModelPart> models;
  private final ArmorModelSet<ModelPart> small;

  ArmourGlow(RenderLayerParent<S, M> parent, ArmorModelSet<ModelPart> models, ArmorModelSet<ModelPart> small) {
    super(parent);
    this.models = models;
    this.small = small == null ? models : small;
  }

  private static final CubeDeformation INNER = new CubeDeformation(.65f), OUTER = new CubeDeformation(1.15f);

  static void layers(EntityRenderersEvent.AddLayers e) {
    for (var type : e.getSkins()) {
      var renderer = e.getPlayerRenderer(type);
      if (renderer != null) {
        var set = PlayerModel.createArmorMeshSet(INNER, OUTER).map(mesh -> LayerDefinition.create(mesh, 64, 32).bakeRoot());
        renderer.addLayer(new ArmourGlow<AvatarRenderState, PlayerModel>(renderer, set, null));
      }
    }
    EntityRenderer<ArmorStand, ?> stand = e.getRenderer(EntityType.ARMOR_STAND);
    if (stand instanceof ArmorStandRenderer r) {
      var defs = ArmorStandArmorModel.createArmorLayerSet(INNER, OUTER);
      r.addLayer(new ArmourGlow<ArmorStandRenderState, ArmorStandArmorModel>(r, defs.map(LayerDefinition::bakeRoot),
          defs.map(d -> d.apply(HumanoidModel.BABY_TRANSFORMER).bakeRoot())));
    }
  }

  /** The plain-gear set of a stack worn in `slot` ("gehenite" for noctis:gehenite_helmet in the head slot), or null. */
  static String setOf(ItemStack stack, int slot) {
    if (stack.isEmpty()) return null;
    var id = BuiltInRegistries.ITEM.getKey(stack.getItem());
    if (!id.getNamespace().equals("noctis")) return null;
    String path = id.getPath(), suffix = "_" + PIECES[slot];
    return path.endsWith(suffix) ? path.substring(0, path.length() - suffix.length()) : null;
  }

  static Identifier texture(String set, boolean leggings) {
    String key = set + (leggings ? "/l" : "/h");
    return FOUND.computeIfAbsent(key, k -> {
      var id = Identifier.fromNamespaceAndPath("noctis", "textures/entity/equipment/" + (leggings ? "humanoid_leggings_glow/" : "humanoid_glow/") + set + ".png");
      return Minecraft.getInstance().getResourceManager().getResource(id).isPresent() ? id : null;
    });
  }

  private net.minecraft.client.model.geom.ModelPart part(String name) {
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

  /** The rig id of a plain-gear piece ("armor_gehenite_helmet") when the set draws relief, else "". */
  static String rig(String set, int slot) {
    return RIGS.computeIfAbsent(set + "_" + PIECES[slot], k -> {
      String name = "armor_" + k;
      return PactModel.class.getResource("/assets/noctis/rigs/" + name + ".json") != null ? name : "";
    });
  }

  @Override
  public void submit(PoseStack pose, SubmitNodeCollector collector, int light, S state, float yRot, float xRot) {
    var gear = new ItemStack[] {state.headEquipment, state.chestEquipment, state.legsEquipment, state.feetEquipment};
    boolean isSmall = state instanceof ArmorStandRenderState a && a.isSmall;
    for (int slot = 0; slot < 4; slot++) {
      String set = setOf(gear[slot], slot);
      if (set == null) continue;
      var tex = texture(set, slot == 2);
      if (tex != null) {
        var root = (isSmall ? small : models).get(SLOTS[slot]);
        for (String name : Dressing.PARTS) {
          if (!root.hasChild(name)) continue;
          var bone = root.getChild(name);
          bone.loadPose(part(name).storePose());
          bone.visible = part(name).visible || name.equals("head");
          collector.order(3).submitModelPart(bone, pose, RenderTypes.eyes(tex), 0xF000F0, OverlayTexture.NO_OVERLAY, null, false, false, -1, null, state.outlineColor);
        }
      }
      String rig = rig(set, slot);
      if (rig.isEmpty()) continue;
      var model = PactModel.CACHE.computeIfAbsent(rig, PactModel::load);
      var type = RenderTypes.entityCutout(model.skin);
      var glow = RigGlow.FOUND.computeIfAbsent(rig, r -> {
        var id = Identifier.fromNamespaceAndPath("noctis", "textures/entity/" + r + "_glow.png");
        return Minecraft.getInstance().getResourceManager().getResource(id).isPresent() ? id : null;
      });
      for (String name : Dressing.PARTS) {
        var bone = model.bones.get(name);
        if (bone == null) continue;
        bone.loadPose(part(name).storePose());
        bone.visible = part(name).visible || name.equals("head");
        collector.submitModelPart(bone, pose, type, light, OverlayTexture.NO_OVERLAY, null, false, gear[slot].hasFoil(), -1, null, state.outlineColor);
        if (glow != null)
          collector.submitModelPart(bone, pose, RenderTypes.eyes(glow), 0xF000F0, OverlayTexture.NO_OVERLAY, null, false, false, -1, null, state.outlineColor);
      }
    }
  }
}
