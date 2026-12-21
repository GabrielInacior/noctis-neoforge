package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.client.Minecraft;
import net.minecraft.world.level.GameType;

/**
 * The power fantasy on screen (docs/MIGHT.md): the HUD readout, aura and threat word at several levels for the three pacts, then the
 * Build panel of the Blood Web. -PnoctisShowcase=might. Shots: run/screenshots/showcase_might_*.png. Never shipped.
 */
final class MightShowcase {
  static final int[][] SCENES = {{2, 1}, {2, 40}, {2, 100}, {1, 1}, {1, 100}, {3, 1}, {3, 100}};
  static final int STEP = 160;

  static void tick(Minecraft mc, int time) {
    Showcase.setup(mc, time);
    int k = (time - 40) / STEP, at = (time - 40) % STEP;
    if (time < 40) return;
    if (k >= SCENES.length) {
      if (at > 20) mc.stop();
      return;
    }
    int pact = SCENES[k][0], level = SCENES[k][1];
    String name = new String[] {"", "vampire", "werewolf", "hunter"}[pact] + "_L" + level;
    mc.getToastManager().clear();
    mc.gui.getChat().clearMessages(false);
    if (at == 0)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.CREATIVE);
        for (var e : net.minecraft.world.entity.EquipmentSlot.values()) p.setItemSlot(e, net.minecraft.world.item.ItemStack.EMPTY);
        p.setItemSlot(net.minecraft.world.entity.EquipmentSlot.MAINHAND, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.IRON_SWORD));
        put(p, "path", pact);
        put(p, "line", Bloodline.linesOf(pact)[0] + 1);
        put(p, "blevel", level);
        data(p).remove("web");
        Web.reset(p);
        WebShowcase.walk(p, 1, 4);
        Web.sync(p);
        Might.apply(p);
        p.setHealth(p.getMaxHealth());
        MightNet.send(p, true);
        p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 180, 0, true);
        var golem = net.minecraft.world.entity.EntityType.IRON_GOLEM.create(p.level(), net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
        golem.snapTo(2.5, -60, 4.5, 0, 0);
        golem.addTag("mightgolem");
        golem.setNoAi(true);
        p.level().addFreshEntity(golem);
      });
    if (at == 30) mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_FRONT);
    if (at == 80) Showcase.shot(mc, "might_" + name);
    if (at == 84) mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
    if (at == 88)
      Showcase.run(mc, p -> {
        p.teleportTo(p.level(), .5, -60, .5, java.util.Set.of(), 0, 0, true);
        for (var g : p.level().getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(30), e -> e.entityTags().contains("mightgolem"))) g.snapTo(.5, -60, 5.5, 0, 0);
      });
    if (at == 120) Showcase.shot(mc, "might_" + name + "_look");
    if (at == 124) {
      var s = new WebScreen();
      s.summary = true;
      mc.setScreen(s);
    }
    if (at == 140) Showcase.shot(mc, "might_" + name + "_build");
    if (at == 146) mc.setScreen(null);
  }
}
