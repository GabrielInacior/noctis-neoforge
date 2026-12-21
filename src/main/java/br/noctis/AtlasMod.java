package br.noctis;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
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
  static final KeyMapping MAP = new KeyMapping("key.noctis.map", GLFW.GLFW_KEY_M, NoctisClient.CATEGORY);
  /** Drops a waypoint where the player stands (in the world and on the map screen). */
  static final KeyMapping MARK = new KeyMapping("key.noctis.waypoint", GLFW.GLFW_KEY_B, NoctisClient.CATEGORY);
  /** Opens the options of the compass and the map; no default key, so it never takes one from the player. */
  static final KeyMapping OPTIONS = new KeyMapping("key.noctis.atlas_options", GLFW.GLFW_KEY_UNKNOWN, NoctisClient.CATEGORY);

  public AtlasMod(IEventBus bus, ModContainer container) {
    container.registerConfig(ModConfig.Type.CLIENT, AtlasConfig.SPEC, "noctis-atlas.toml");
    container.registerExtensionPoint(net.neoforged.neoforge.client.gui.IConfigScreenFactory.class, (mod, parent) -> new AtlasOptionsScreen(parent));
    bus.addListener(AtlasMod::keys);
    bus.addListener(AtlasMod::layers);
    bus.addListener(AtlasMod::pip);
    bus.addListener(AtlasMod::pipelines);
    NeoForge.EVENT_BUS.addListener(CompassHud::locator);
    NeoForge.EVENT_BUS.addListener(AtlasMod::tick);
    NeoForge.EVENT_BUS.addListener(AtlasMod::out);
    NeoForge.EVENT_BUS.addListener(AtlasMod::pause);
  }

  static void keys(RegisterKeyMappingsEvent e) {
    e.register(COMPASS);
    e.register(MAP);
    e.register(MARK);
    e.register(OPTIONS);
  }

  /** A small button on the pause menu (top right, clear of the menu's own buttons) that opens the options of the compass and the map. */
  static void pause(net.neoforged.neoforge.client.event.ScreenEvent.Init.Post e) {
    if (!(e.getScreen() instanceof net.minecraft.client.gui.screens.PauseScreen screen)) return;
    var mc = Minecraft.getInstance();
    if (mc.level == null) return;
    int w = Math.min(150, Math.max(90, mc.font.width(TC.s("Compass and map options")) + 16));
    e.addListener(net.minecraft.client.gui.components.Button.builder(Component.literal(TC.s("Compass and map options")), b -> mc.setScreen(new AtlasOptionsScreen(screen))).bounds(screen.width - w - 6, 6, w, 20).build());
  }

  static void layers(RegisterGuiLayersEvent e) {
    e.registerAboveAll(Identifier.fromNamespaceAndPath("noctis", "atlas_compass"), CompassHud::draw);
    e.registerAboveAll(Identifier.fromNamespaceAndPath("noctis", "atlas_world_marks"), WorldMarks::draw);
  }

  static void pip(net.neoforged.neoforge.client.event.RegisterPictureInPictureRenderersEvent e) {
    e.register(MapRenderer.View.class, MapRenderer::new);
  }

  static void pipelines(net.neoforged.neoforge.client.event.RegisterRenderPipelinesEvent e) {
    e.registerPipeline(MapRenderer.PIPELINE);
    e.registerPipeline(MapRenderer.WATER);
  }

  static void out(ClientPlayerNetworkEvent.LoggingOut e) {
    CompassHud.reset();
    WorldMarks.reset();
    if (MapScreen.resident()) MapScreen.idle(Long.MAX_VALUE);
  }

  static void tick(ClientTickEvent.Post e) {
    var mc = Minecraft.getInstance();
    if (mc.level != null) MapScreen.idle(mc.level.getGameTime());
    while (MAP.consumeClick()) {
      if (mc.player == null || mc.level == null || mc.screen != null) continue;
      if (Atlas.dim(mc.level) >= Atlas.HALL) mc.player.sendOverlayMessage(T.tr("The Hall of Oaths is on no map."));
      else mc.setScreen(new MapScreen());
    }
    while (MARK.consumeClick()) {
      if (mc.player == null || mc.level == null || mc.screen != null) continue;
      if (Atlas.dim(mc.level) >= Atlas.HALL) mc.player.sendOverlayMessage(T.tr("The Hall of Oaths is on no map."));
      else AtlasClient.ask(AtlasNet.MarkAct.here("", 0, 0));
    }
    while (OPTIONS.consumeClick()) {
      if (mc.player == null || mc.screen != null) continue;
      mc.setScreen(new AtlasOptionsScreen(null));
    }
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
