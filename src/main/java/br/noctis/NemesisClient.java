package br.noctis;

import br.noctis.NemesisNet.Ask;
import br.noctis.NemesisNet.Pages;
import br.noctis.NemesisNet.Plate;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.entity.IllusionerRenderer;
import net.minecraft.client.renderer.entity.PillagerRenderer;
import net.minecraft.client.renderer.entity.VindicatorRenderer;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.context.ContextKey;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import net.neoforged.neoforge.client.renderstate.RegisterRenderStateModifiersEvent;
import net.neoforged.neoforge.common.NeoForge;
import org.lwjgl.glfw.GLFW;

/** The client end of the Nemesis system: the Clans key, the strip for the Nemesis in front of you and the look on its name (tracking a Nemesis is the Atlas' job: compass and map, docs/ATLAS.md section 5). */
final class NemesisClient {
  private NemesisClient() {}

  static final KeyMapping CLANS = new KeyMapping("key.noctis.clans", GLFW.GLFW_KEY_UNKNOWN, NoctisClient.CATEGORY);

  static Plate plate = Plate.none();

  static void init() {
    NeoForge.EVENT_BUS.addListener((ClientTickEvent.Post e) -> {
      var mc = Minecraft.getInstance();
      if (mc.player == null) {
        plate = Plate.none();
        return;
      }
      while (CLANS.consumeClick()) if (mc.screen == null) open();
    });
  }

  static void open() {
    ClientPacketDistributor.sendToServer(new Ask(Ask.OPEN, -1, ""));
  }

  static void register(RegisterClientPayloadHandlersEvent e) {
    e.register(Pages.TYPE, (msg, ctx) -> pages(msg));
    e.register(Plate.TYPE, (msg, ctx) -> plate = msg);
  }

  static void pages(Pages p) {
    var mc = Minecraft.getInstance();
    if (mc.screen instanceof ClansScreen s) s.update(p);
    else if (p.open() && mc.screen == null) mc.setScreen(new ClansScreen(p));
  }

  // ------------------------------------------------------------------ the HUD

  static void hud(RegisterGuiLayersEvent e) {
    e.registerAboveAll(
        Identifier.fromNamespaceAndPath("noctis", "nemesis_plate"),
        (g, delta) -> {
          var mc = Minecraft.getInstance();
          if (mc.player == null || mc.level == null || mc.options.hideGui || mc.getDebugOverlay().showDebugScreen() || mc.screen != null) return;
          if (plate.entity() >= 0 && mc.level.getEntity(plate.entity()) instanceof LivingEntity body && body.isAlive()) strip(g, mc, body);
        });
  }

  /**
   * The vanilla boss bars take the top of the screen (from y 12, 19 pixels each); the plate sits below them instead of on top of their text.
   * Every Dread boss in range carries a bar, so they are counted, as many as fit above the middle of the screen.
   */
  private static int bossBars(Minecraft mc) {
    int n = 0;
    for (var e : mc.level.entitiesForRendering())
      if (e instanceof Dread.Boss b && b.isAlive() && b.distanceToSqr(mc.player) < 96 * 96) n++;
    return n == 0 ? 0 : 6 + 19 * Math.min(n, 4);
  }

  private static String traitLine() {
    String line;
    if (plate.downed()) line = TC.s("On their knees. Use them to decide.");
    else if (plate.mine()) line = TC.s("Fights for you");
    else {
      var parts = new StringBuilder();
      for (var t : plate.traits()) {
        if (parts.length() > 0) parts.append("  ·  ");
        parts.append(t.getString());
      }
      for (int i = 0; i < plate.hidden(); i++) {
        if (parts.length() > 0) parts.append("  ·  ");
        parts.append("?");
      }
      line = parts.toString();
    }
    return line;
  }

  private static void strip(GuiGraphicsExtractor g, Minecraft mc, LivingEntity body) {
    var font = mc.font;
    int sw = mc.getWindow().getGuiScaledWidth();
    int w = Math.min(210, sw - 24), x = (sw - w) / 2, y = 6 + bossBars(mc);
    String epithet = plate.epithet().getString(), name = plate.name().getString(), line = traitLine();
    var rows = font.split(Component.literal(line), w);
    var names = font.split(Component.literal(name), w);
    var epithets = epithet.isBlank() ? java.util.List.<net.minecraft.util.FormattedCharSequence>of() : font.split(Component.literal(epithet), w);
    // one quiet plate behind the whole block, so it reads over snow and sky
    UiKit.hud(g, x - 5, y - 4, w + 10, 18 + names.size() * 11 + epithets.size() * 10 + rows.size() * 10 + 4, 0, 0xb0);
    for (var row : names) {
      g.text(font, row, (sw - font.width(row)) / 2, y, Skin.MORTAL.bright(), true);
      y += 11;
    }
    for (var row : epithets) {
      g.text(font, row, (sw - font.width(row)) / 2, y, Skin.MORTAL.muted(), true);
      y += 10;
    }
    var skin = Skin.of(NoctisClient.current == null ? 0 : NoctisClient.current.path());
    float hp = Math.clamp(body.getHealth() / body.getMaxHealth(), 0, 1);
    UiKit.bar(g, skin, x, y, w, 4, hp, plate.color());
    int notch = x + (int) (w * NemesisVerbs.FALLS_AT);
    g.fill(notch, y - 1, notch + 1, y + 5, skin.accent());
    y += 8;
    // rank pips
    UiKit.pips(g, skin, x + w / 2 - (Nemesis.MAX_RANK * 7 - 2) / 2, y - 1, plate.rank(), Nemesis.MAX_RANK, plate.color());
    y += 8;
    for (var row : rows) {
      g.text(font, row, (sw - font.width(row)) / 2, y, plate.downed() ? Skin.MORTAL.accent() : Skin.MORTAL.text(), true);
      y += 10;
    }
  }

  // ------------------------------------------------------------------ the look on the name, for the renderers (NemesisModel)

  static final ContextKey<int[]> LOOK = new ContextKey<>(Identifier.fromNamespaceAndPath("noctis", "nemesis_look"));

  static void modifiers(RegisterRenderStateModifiersEvent e) {
    e.registerEntityModifier(FiendRenderer.class, (Fiends.Fiend m, FiendRenderer.State s) -> tag(m, s));
    e.registerEntityModifier(PillagerRenderer.class, (m, s) -> tag(m, s));
    e.registerEntityModifier(IllusionerRenderer.class, (m, s) -> tag(m, s));
    e.registerEntityModifier(VindicatorRenderer.class, (m, s) -> tag(m, s));
  }

  private static void tag(Entity e, EntityRenderState s) {
    s.setRenderData(LOOK, NemesisBody.look(e.getCustomName()));
  }
}
