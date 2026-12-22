package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.*;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.*;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.util.context.ContextKey;
import net.minecraft.world.entity.raid.Raider;
import net.neoforged.neoforge.client.event.*;
import net.neoforged.neoforge.client.renderstate.RegisterRenderStateModifiersEvent;

final class Appearance extends RenderLayer<AvatarRenderState, PlayerModel> {
  static final ContextKey<String> FORM =
      new ContextKey<>(Identifier.fromNamespaceAndPath("noctis", "guard"));

  static final ContextKey<String> CAST = new ContextKey<>(Identifier.fromNamespaceAndPath("noctis", "cast"));

  Appearance(RenderLayerParent<AvatarRenderState, PlayerModel> parent) {
    super(parent);
  }

  static void layers(EntityRenderersEvent.AddLayers e) {
    for (var type : e.getSkins()) {
      var renderer = e.getPlayerRenderer(type);
      if (renderer != null) {
        renderer.addLayer(new Appearance(renderer));
        renderer.addLayer(new Mantle(renderer, e.getEntityModels()));
        renderer.addLayer(new Dressing(renderer));
      }
    }
    net.minecraft.client.renderer.entity.EntityRenderer<?, ?> standRenderer = e.getRenderer(net.minecraft.world.entity.EntityType.ARMOR_STAND);
    if (standRenderer instanceof net.minecraft.client.renderer.entity.ArmorStandRenderer stand)
      stand.addLayer(new Mantle.OnStand(stand, e.getEntityModels()));
  }

  public void submit(
      PoseStack pose,
      SubmitNodeCollector collector,
      int light,
      AvatarRenderState s,
      float yaw,
      float pitch) {
    var m = NoctisClient.mark(s.id);
    if (m == null || m.active() || s.isSpectator || s.isInvisible) return;
    var tex =
        Identifier.fromNamespaceAndPath(
            "noctis", "textures/entity/mark" + m.path() + m.stage() + ".png");
    pose.pushPose();
    pose.scale(1.009f, 1.009f, 1.009f);
    renderColoredCutoutModel(getParentModel(), tex, pose, collector, light, s, -1, 1);
    pose.popPose();
  }

  static void modifiers(RegisterRenderStateModifiersEvent e) {
    e.registerEntityModifier(net.minecraft.client.renderer.entity.WanderingTraderRenderer.class, (net.minecraft.world.entity.npc.wanderingtrader.WanderingTrader m, net.minecraft.client.renderer.entity.state.VillagerRenderState s) -> {
      var slug = CastLook.slug(m.getCustomName());
      if (slug != null) s.setRenderData(CAST, slug);
    });
    e.registerEntityModifier(PillagerRenderer.class, Appearance::tag);
    e.registerEntityModifier(IllusionerRenderer.class, Appearance::tag);
    e.registerEntityModifier(VindicatorRenderer.class, Appearance::tag);
  }

  static void tag(Raider mob, IllagerRenderState s) {
    if (!mob.hasCustomName()) return;
    if (NemesisBody.look(mob.getCustomName()) != null) return; // a Nemesis has a body of its own (NemesisModel)
    String name = mob.getCustomName().getString();
    for (int f = 1; f <= 3; f++)
      if (name.equals(Clans.COLORS[f] + Sovereigns.TITLES[f])
          || name.equals(Clans.COLORS[f] + Gehena.KINGS[f - 1])) {
        s.setRenderData(FORM, PactModel.IDS[f] + "3");
        return;
      }
    for (int i = 0; i < Gehena.HOUSES.length; i++)
      if (name.startsWith(Gehena.HOUSE_COLOR[i] + Gehena.HOUSES[i] + " • ")) {
        s.setRenderData(
            FORM,
            PactModel.IDS[Gehena.HOUSE_CLAN[i]]
                + "_guard"
                + (name.endsWith("Vanguard") ? 0 : name.endsWith("Shot") ? 1 : 2));
        return;
      }
    for (int f = 1; f <= 3; f++)
      if (name.startsWith(Clans.COLORS[f] + Clans.NAMES[f] + " • ")) {
        s.setRenderData(
            FORM,
            PactModel.IDS[f]
                + "_guard"
                + (name.endsWith("Vanguard") ? 0 : name.endsWith("Shot") ? 1 : 2));
        return;
      }
  }

  static void npc(RenderLivingEvent.Pre<?, ?, ?> e) {
    var voice = NemesisModel.cast(e.getRenderState().getRenderData(CAST));
    if (voice != null && !e.getRenderState().isInvisible) {
      voice(e, voice);
      return;
    }
    if (!(e.getRenderState() instanceof IllagerRenderState s) || s.isInvisible) return;
    var own = NemesisModel.of(s.getRenderData(NemesisClient.LOOK));
    var id = s.getRenderData(FORM);
    if (own == null && id == null) return;
    var model = own != null ? own : PactModel.CACHE.computeIfAbsent(id, PactModel::load);
    var pose = e.getPoseStack();
    pose.pushPose();
    pose.mulPose(Axis.YP.rotationDegrees(180 - s.bodyRot));
    pose.scale(-.92f * s.scale, -.92f * s.scale, .92f * s.scale);
    pose.translate(0, -1.501f, 0);
    if (own != null) own.draw(pose, e.getSubmitNodeCollector(), s);
    else
      e.getSubmitNodeCollector()
          .submitModel(
              model,
              s,
              pose,
              RenderTypes.entityCutout(model.skin),
              s.lightCoords,
              LivingEntityRenderer.getOverlayCoords(s, 0),
              -1,
              null,
              s.outlineColor,
              null);
    pose.popPose();
    e.setCanceled(true);
  }

  /** A voice whose entity is not shaped like a person to the renderer (Wenna is a trader): the pose is copied to a person's state. */
  private static void voice(RenderLivingEvent.Pre<?, ?, ?> e, NemesisModel model) {
    var from = e.getRenderState();
    var s = new net.minecraft.client.renderer.entity.state.HumanoidRenderState();
    s.ageInTicks = from.ageInTicks;
    s.bodyRot = from.bodyRot;
    s.yRot = from.yRot;
    s.xRot = from.xRot;
    s.walkAnimationPos = from.walkAnimationPos;
    s.walkAnimationSpeed = from.walkAnimationSpeed;
    s.lightCoords = from.lightCoords;
    s.scale = from.scale;
    s.outlineColor = from.outlineColor;
    var pose = e.getPoseStack();
    pose.pushPose();
    pose.mulPose(Axis.YP.rotationDegrees(180 - s.bodyRot));
    pose.scale(-.92f * s.scale, -.92f * s.scale, .92f * s.scale);
    pose.translate(0, -1.501f, 0);
    model.draw(pose, e.getSubmitNodeCollector(), s);
    pose.popPose();
    // the name over the head is the renderer's to draw, and it is cancelled with the body
    if (from.nameTag != null) e.getSubmitNodeCollector().submitNameTag(pose, from.nameTagAttachment, 0, from.nameTag, !from.isDiscrete, from.lightCoords, from.distanceToCameraSq, net.minecraft.client.Minecraft.getInstance().gameRenderer.getGameRenderState().levelRenderState.cameraRenderState);
    e.setCanceled(true);
  }
}
