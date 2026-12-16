package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.Pose;
import net.neoforged.neoforge.client.event.RenderLivingEvent;

/** A vampire resting in a coffin is inside it: the lid is shut, so nothing of them is drawn. */
final class CoffinClient {
  static void hide(RenderLivingEvent.Pre<?, ?, ?> e) {
    var s = e.getRenderState();
    if (s.pose != Pose.SLEEPING) return;
    var level = Minecraft.getInstance().level;
    if (level != null && Coffin.is(level.getBlockState(BlockPos.containing(s.x, s.y, s.z)))) e.setCanceled(true);
  }
}
