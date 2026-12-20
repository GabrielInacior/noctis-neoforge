package br.noctis;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.Identifier;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.common.NeoForge;
import org.lwjgl.glfw.GLFW;

/**
 * Client entry of the Atlas: the settings file, the two keys, the compass layer and the hook that swaps the vanilla locator bar for the
 * experience bar. A second client {@code @Mod} class of the same mod, so none of the shared classes (NoctisClient, Ledger) changed.
 */
@Mod(value = "noctis", dist = Dist.CLIENT)
public final class AtlasMod {
  static final KeyMapping COMPASS = new KeyMapping("key.noctis.compass", GLFW.GLFW_KEY_O, NoctisClient.CATEGORY);

  public AtlasMod(IEventBus bus, ModContainer container) {
    container.registerConfig(ModConfig.Type.CLIENT, AtlasConfig.SPEC, "noctis-atlas.toml");
    bus.addListener(AtlasMod::keys);
    bus.addListener(AtlasMod::layers);
    NeoForge.EVENT_BUS.addListener(CompassHud::locator);
    NeoForge.EVENT_BUS.addListener(AtlasMod::tick);
    NeoForge.EVENT_BUS.addListener(AtlasMod::out);
  }

  static void keys(RegisterKeyMappingsEvent e) {
    e.register(COMPASS);
  }

  static void layers(RegisterGuiLayersEvent e) {
    e.registerAboveAll(Identifier.fromNamespaceAndPath("noctis", "atlas_compass"), CompassHud::draw);
  }

  static void out(ClientPlayerNetworkEvent.LoggingOut e) {
    CompassHud.reset();
  }

  static void tick(ClientTickEvent.Post e) {
    var mc = Minecraft.getInstance();
    while (COMPASS.consumeClick()) {
      if (mc.player == null || mc.screen != null) continue;
      boolean on = !AtlasConfig.compass();
      try {
        AtlasConfig.COMPASS.set(on);
        AtlasConfig.COMPASS.save();
      } catch (IllegalStateException | NullPointerException ex) {
        // the settings are not loaded yet: nothing to flip
      }
      mc.player.sendOverlayMessage(on ? T.tr("Compass on") : T.tr("Compass off"));
    }
  }
}
