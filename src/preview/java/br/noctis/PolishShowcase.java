package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;

/** Capture scene for the polish pass: Accessories, Runeforge and Sanguine Anvil screens. Never shipped. */
final class PolishShowcase {
  static void craft(Minecraft mc, int time) {
    mc.options.hideGui = false;
    if (time == 20)
      Showcase.run(mc, p -> {
        p.setGameMode(GameType.SURVIVAL);
        put(p, "path", 1);
        put(p, "line", 1);
        put(p, "blevel", 100);
        put(p, "power", 90);
        for (int i = 0; i < 9; i++) data(p).remove("acc" + i);
        for (String id : new String[] {"sanguine_signet", "crimson_cincture", "bloodrose_clasp", "vein_charm", "fang_pendant", "garnet_signet", "eclipse_reliquary"})
          Accessories.attune(p, new ItemStack(Foundry.item(id)));
        Accessories.open(p);
      });
    if (time == 50) Showcase.shot(mc, "polish_accessories");
    if (time == 56) mc.setScreen(null);
    if (time == 60)
      Showcase.run(mc, p -> {
        var gear = Foundry.item("eternal_vesper_blade").getDefaultInstance();
        Runes.set(gear, java.util.List.of(Runes.entry(Runes.FANG, Runes.FLAWLESS)));
        p.openMenu(new SimpleMenuProvider((id, inv, pl) -> {
          var m = new Forge.RuneMenu(id, inv, ContainerLevelAccess.NULL);
          m.box.setItem(Forge.GEAR, gear);
          m.box.setItem(2, Runes.stack(Runes.VITAE, Runes.RADIANT));
          m.box.setItem(Forge.CATALYST, new ItemStack(Foundry.item("ichor"), 3));
          return m;
        }, Component.literal("Runeforge")));
      });
    if (time == 90) Showcase.shot(mc, "polish_runeforge");
    if (time == 96) mc.setScreen(null);
    if (time == 100)
      Showcase.run(mc, p -> p.openMenu(new SimpleMenuProvider((id, inv, pl) -> {
        var m = new Forge.AnvilMenu(id, inv, ContainerLevelAccess.NULL);
        m.box.setItem(0, Foundry.item("eternal_vesper_blade").getDefaultInstance());
        m.box.setItem(1, new ItemStack(Foundry.item("blood_vial"), 12));
        m.box.setItem(2, new ItemStack(Foundry.item("ichor"), 6));
        return m;
      }, Component.literal("Sanguine Anvil"))));
    if (time == 130) Showcase.shot(mc, "polish_anvil");
    if (time == 136) mc.stop();
  }
}
