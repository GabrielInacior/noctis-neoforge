package br.noctis;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Gui;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.extensions.common.IClientMobEffectExtensions;
import net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;

/** The two vanilla HUD habits a deep build breaks: a wall of effect squares and a tower of hearts. */
final class QuietHud {
  /**
   * The mod's standing boons carry no particles and are either ambient or renewed every few seconds. A beacon shows its
   * particles and a brew lasts for minutes: both keep their square.
   */
  static boolean passive(MobEffectInstance i) {
    return !i.isVisible() && (i.isAmbient() || !i.isInfiniteDuration() && i.getDuration() <= 600);
  }

  static void effects(RegisterClientExtensionsEvent e) {
    var quiet = new IClientMobEffectExtensions() {
      @Override public boolean isVisibleInGui(MobEffectInstance i) { return !passive(i); }
      @Override public boolean isVisibleInInventory(MobEffectInstance i) { return !passive(i); }
    };
    var ours = BuiltInRegistries.MOB_EFFECT.stream()
        .filter(m -> {
          var ns = BuiltInRegistries.MOB_EFFECT.getKey(m).getNamespace();
          return ns.equals("minecraft") || ns.equals("noctis");
        })
        .toArray(MobEffect[]::new);
    e.registerMobEffect(quiet, ours);
  }

  private static Identifier heart(String name) {
    return Identifier.withDefaultNamespace("hud/heart/" + name);
  }

  /** Above twenty health the hearts stay one row: ten hearts stand for the whole pool, with the number beside them. */
  static void health(RenderGuiLayerEvent.Pre e) {
    if (!e.getName().equals(VanillaGuiLayers.PLAYER_HEALTH) || !Config.compactHealth()) return;
    var mc = Minecraft.getInstance();
    var p = mc.player;
    if (p == null || mc.options.hideGui || mc.gameMode == null || !mc.gameMode.canHurtPlayer()) return;
    float max = p.getMaxHealth(), health = p.getHealth(), extra = p.getAbsorptionAmount();
    if (max <= 20 && max + extra <= 20) return;
    var g = e.getGuiGraphics();
    int x = g.guiWidth() / 2 - 91, y = g.guiHeight() - mc.gui.leftHeight;
    String kind = p.hasEffect(MobEffects.POISON) ? "poisoned_" : p.hasEffect(MobEffects.WITHER) ? "withered_" : p.isFullyFrozen() ? "frozen_" : "";
    String hard = mc.level.getLevelData().isHardcore() ? "hardcore_" : "";
    int halves = health <= 0 ? 0 : Math.max(1, Mth.ceil(health / max * 20));
    boolean low = health <= max * .2f;
    for (int i = 0; i < 10; i++) {
      int hx = x + i * 8, hy = y + (low && (p.tickCount / 2 + i * 3) % 3 == 0 ? 1 : 0);
      g.blitSprite(RenderPipelines.GUI_TEXTURED, heart(hard.isEmpty() ? "container" : "container_hardcore"), hx, hy, 9, 9);
      if (halves > i * 2)
        g.blitSprite(RenderPipelines.GUI_TEXTURED, heart(kind + hard + (halves == i * 2 + 1 ? "half" : "full")), hx, hy, 9, 9);
    }
    var text = String.valueOf(Mth.ceil(health));
    var gold = extra > 0 ? "+" + Mth.ceil(extra) : "";
    int tx = x - mc.font.width(text) - mc.font.width(gold) - 3;
    g.text(mc.font, text, tx, y + 1, low ? Skin.BAD : 0xffffffff);
    if (!gold.isEmpty()) g.text(mc.font, gold, tx + mc.font.width(text), y + 1, 0xffffd34d);
    mc.gui.leftHeight += 10;
    e.setCanceled(true);
  }

  private static java.lang.reflect.Field titleField, subtitleField;
  private static boolean squeezed;

  private static int textWidth(java.lang.reflect.Field f) throws IllegalAccessException {
    var mc = Minecraft.getInstance();
    return f.get(mc.gui) instanceof Component c ? mc.font.width(c) : 0;
  }

  /** Vanilla draws titles at four and subtitles at two times size and never wraps them: a long one is scaled down to fit. */
  static void fitTitle(RenderGuiLayerEvent.Pre e) {
    if (!e.getName().equals(VanillaGuiLayers.TITLE) || e.isCanceled()) return;
    try {
      if (titleField == null) {
        titleField = Gui.class.getDeclaredField("title");
        subtitleField = Gui.class.getDeclaredField("subtitle");
        titleField.setAccessible(true);
        subtitleField.setAccessible(true);
      }
      int wide = Math.max(textWidth(titleField) * 4, textWidth(subtitleField) * 2);
      var g = e.getGuiGraphics();
      int room = g.guiWidth() - 16;
      if (wide <= room) return;
      float k = room / (float) wide, cx = g.guiWidth() / 2f, cy = g.guiHeight() / 2f;
      g.pose().pushMatrix();
      g.pose().translate(cx, cy);
      g.pose().scale(k, k);
      g.pose().translate(-cx, -cy);
      squeezed = true;
    } catch (ReflectiveOperationException ex) {
      // the fields were renamed: titles keep the vanilla size
    }
  }

  static void fitTitleDone(RenderGuiLayerEvent.Post e) {
    if (!squeezed || !e.getName().equals(VanillaGuiLayers.TITLE)) return;
    squeezed = false;
    e.getGuiGraphics().pose().popMatrix();
  }
}
