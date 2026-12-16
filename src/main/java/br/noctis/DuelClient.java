package br.noctis;

import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.entity.state.ArmedEntityRenderState;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.event.RenderHandEvent;
import net.neoforged.neoforge.client.event.RenderLivingEvent;

/**
 * Twin Kukris are two daggers that split: one in each hand. The item is a single stack in the main
 * hand; while the other hand is empty the client draws the second dagger there, in first person
 * (with a short delay, so the blows alternate) and in third person for every player who is seen.
 */
final class DuelClient {
  static boolean pair(ItemStack s) {
    return !s.isEmpty() && BuiltInRegistries.ITEM.getKey(s.getItem()).getPath().equals("twin_kukris");
  }

  /** First person: the second dagger in the off hand, swung a beat after the first. */
  static void hand(RenderHandEvent e) {
    var mc = Minecraft.getInstance();
    var p = mc.player;
    if (e.getHand() != InteractionHand.MAIN_HAND || p == null || p.isScoping() || p.isInvisible()) return;
    var stack = p.getMainHandItem();
    if (!pair(stack) || !p.getOffhandItem().isEmpty()) return;
    HumanoidArm arm = p.getMainArm().getOpposite();
    int invert = arm == HumanoidArm.RIGHT ? 1 : -1;
    float swing = e.getSwingProgress();
    float attack = swing <= 0 ? 0 : Mth.clamp((swing - .3f) / .7f, 0, 1);
    var ps = e.getPoseStack();
    ps.pushPose();
    ps.translate(invert * 0.56f, -0.52f + e.getEquipProgress() * -0.6f, -0.72f);
    ps.translate(
        invert * -0.4f * Mth.sin(Mth.sqrt(attack) * (float) Math.PI),
        0.2f * Mth.sin(Mth.sqrt(attack) * (float) (Math.PI * 2)),
        -0.2f * Mth.sin(attack * (float) Math.PI));
    ps.mulPose(Axis.YP.rotationDegrees(invert * (45f + Mth.sin(attack * attack * (float) Math.PI) * -20f)));
    float turn = Mth.sin(Mth.sqrt(attack) * (float) Math.PI);
    ps.mulPose(Axis.ZP.rotationDegrees(invert * turn * -20f));
    ps.mulPose(Axis.XP.rotationDegrees(turn * -80f));
    ps.mulPose(Axis.YP.rotationDegrees(invert * -45f));
    mc.getEntityRenderDispatcher()
        .getItemInHandRenderer()
        .renderItem(
            p,
            stack,
            arm == HumanoidArm.RIGHT ? ItemDisplayContext.FIRST_PERSON_RIGHT_HAND : ItemDisplayContext.FIRST_PERSON_LEFT_HAND,
            ps,
            e.getSubmitNodeCollector(),
            e.getPackedLight());
    ps.popPose();
  }

  /** Third person, for every player: the second dagger appears in the empty hand and the arm lifts to hold it. */
  static void body(RenderLivingEvent.Pre<?, ?, ?> e) {
    if (!(e.getRenderState() instanceof ArmedEntityRenderState s)) return;
    var main = s.getMainHandItemStack();
    if (!pair(main)) return;
    boolean left = s.mainArm == HumanoidArm.RIGHT;
    if (!(left ? s.leftHandItemStack : s.rightHandItemStack).isEmpty()) return;
    var target = left ? s.leftHandItemState : s.rightHandItemState;
    // The state is rebuilt from the same stack: the model resolver reads it for the matching hand.
    Minecraft.getInstance()
        .getItemModelResolver()
        .updateForTopItem(
            target,
            main,
            left ? ItemDisplayContext.THIRD_PERSON_LEFT_HAND : ItemDisplayContext.THIRD_PERSON_RIGHT_HAND,
            Minecraft.getInstance().level,
            null,
            0);
    if (left) {
      s.leftHandItemStack = main.copy();
      s.leftArmPose = HumanoidModel.ArmPose.ITEM;
    } else {
      s.rightHandItemStack = main.copy();
      s.rightArmPose = HumanoidModel.ArmPose.ITEM;
    }
  }
}
