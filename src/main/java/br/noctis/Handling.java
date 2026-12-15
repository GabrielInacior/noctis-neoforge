package br.noctis;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomData;
import net.neoforged.neoforge.client.extensions.common.IClientItemExtensions;
import net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent;

/**
 * First-person weapon motion. Firearms kick up and back when fired and spin through a reload;
 * scythes and signature weapons lean into a wider arc; guns are held at aim in third person.
 */
final class Handling {
  static void register(RegisterClientExtensionsEvent e) {
    for (var a : Armory.ALL) {
      Item item = Foundry.item(a.id());
      switch (a.family()) {
        case PISTOL, SHOTGUN -> e.registerItem(new Gun(a), item);
        case SCYTHE -> e.registerItem(new Sweep(1.4f), item);
        default -> {}
      }
    }
    for (var l : Bloodline.LINES) {
      Item item = Foundry.item(l.weapon());
      if (l.weapon().equals("silver_flintlock")) e.registerItem(new Gun(Armory.BY_ID.get("flintlock_pistol")), item);
      else if (!l.weapon().equals("sigil_tome")) e.registerItem(new Sweep(1.15f), item);
    }
    e.registerItem(new Gun(Armory.BY_ID.get("double_barrel")), Foundry.item("blunderbuss"));
  }

  static final class Gun implements IClientItemExtensions {
    final Armory.Arm arm;

    Gun(Armory.Arm arm) {
      this.arm = arm;
    }

    @Override
    public HumanoidModel.ArmPose getArmPose(LivingEntity holder, InteractionHand hand, ItemStack stack) {
      return HumanoidModel.ArmPose.CROSSBOW_HOLD;
    }

    @Override
    public boolean applyForgeHandTransform(PoseStack pose, LocalPlayer player, HumanoidArm side, ItemStack stack, float partial, float equip, float swing) {
      float cd = player.getCooldowns().getCooldownPercent(stack, partial);
      if (cd <= 0) return false;
      int shots = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag().getIntOr("shots", 0);
      boolean reloading = shots == 0 && cd < .97f && (arm.family() == Armory.Family.PISTOL && arm.extra() > 1);
      float dir = side == HumanoidArm.RIGHT ? 1 : -1;
      if (reloading) {
        // Drop the gun, spin the cylinder, bring it back.
        float t = 1 - cd;
        float dip = (float) Math.sin(Math.min(1, t * 1.3) * Math.PI);
        pose.translate(0, -.25 * dip, .1 * dip);
        pose.mulPose(Axis.ZP.rotationDegrees(dir * 360 * Math.min(1, t * 1.5f)));
        pose.mulPose(Axis.XP.rotationDegrees(-30 * dip));
        return false;
      }
      // Recoil: a sharp kick in the first moments after the shot, then a slow settle.
      float kick = (float) Math.pow(Math.max(0, cd - .55f) / .45f, 2.2);
      float strength = arm.family() == Armory.Family.SHOTGUN ? 1.6f : arm.tier() >= 4 ? 1.3f : 1f;
      pose.translate(0, .04 * kick * strength, .22 * kick * strength);
      pose.mulPose(Axis.XP.rotationDegrees(28 * kick * strength));
      pose.mulPose(Axis.ZP.rotationDegrees(dir * 6 * kick));
      return false;
    }
  }

  static final class Sweep implements IClientItemExtensions {
    final float reach;

    Sweep(float reach) {
      this.reach = reach;
    }

    @Override
    public boolean applyForgeHandTransform(PoseStack pose, LocalPlayer player, HumanoidArm side, ItemStack stack, float partial, float equip, float swing) {
      if (swing <= 0) return false;
      float dir = side == HumanoidArm.RIGHT ? 1 : -1;
      // A wide horizontal arc instead of a short chop.
      float arc = (float) Math.sin(swing * Math.PI);
      pose.translate(dir * -.15 * arc * reach, .05 * arc, -.1 * arc);
      pose.mulPose(Axis.YP.rotationDegrees(dir * 55 * (swing - .5f) * reach));
      pose.mulPose(Axis.ZP.rotationDegrees(dir * 25 * arc));
      return false;
    }
  }
}
