package br.noctis;

import net.minecraft.client.Minecraft;
import net.neoforged.neoforge.client.event.ViewportEvent;

/** Client side only: the screen shake and field-of-view kick of big spells (Config spellShake / spellShakeScale). */
final class SpellShake {
  private SpellShake() {}

  static float amp;
  static int left, total;

  static void accept(SpellCue c) {
    var mc = Minecraft.getInstance();
    double scale = Config.spellShake();
    if (mc.player == null || scale <= 0) return;
    double d = mc.player.position().distanceTo(c.start());
    float k = (float) (c.radius() * Math.max(0, 1 - d / 30) * scale);
    if (k < .03f) return;
    float now = left <= 0 ? 0 : amp * left / Math.max(1, total);
    if (k >= now) {
      amp = Math.min(k, 1.6f);
      total = left = Math.clamp(c.color(), 4, 24);
    }
  }

  static void tick() {
    if (left > 0) left--;
  }

  private static float fade(double partial) {
    return left <= 0 ? 0 : amp * (float) Math.clamp((left - partial) / Math.max(1, total), 0, 1);
  }

  static void camera(ViewportEvent.ComputeCameraAngles e) {
    float a = fade(e.getPartialTick());
    if (a <= 0) return;
    double t = (Minecraft.getInstance().level == null ? 0 : Minecraft.getInstance().level.getGameTime() + e.getPartialTick());
    e.setRoll(e.getRoll() + (float) Math.sin(t * 2.7) * a * 1.8f);
    e.setPitch(e.getPitch() + (float) Math.sin(t * 3.9 + 1) * a * 1.2f);
    e.setYaw(e.getYaw() + (float) Math.sin(t * 3.1 + 2) * a * .9f);
  }

  static void fov(ViewportEvent.ComputeFov e) {
    float a = fade(e.getPartialTick());
    if (a > 0) e.setFOV(e.getFOV() + a * 4);
  }
}
