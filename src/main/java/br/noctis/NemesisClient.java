package br.noctis;

import br.noctis.NemesisNet.Ask;
import br.noctis.NemesisNet.Pages;
import br.noctis.NemesisNet.Plate;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.IllusionerRenderer;
import net.minecraft.client.renderer.entity.PillagerRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.VindicatorRenderer;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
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
import org.joml.Vector3f;
import org.lwjgl.glfw.GLFW;

/** The client end of the Nemesis system: the Clans key, the strip for the Nemesis in front of you, the tracking line and the scars. */
final class NemesisClient {
  private NemesisClient() {}

  static final KeyMapping CLANS = new KeyMapping("key.noctis.clans", GLFW.GLFW_KEY_I, NoctisClient.CATEGORY);

  static Plate plate = Plate.none();
  /** The Nemesis the player asked to be pointed at: its name and where it was last seen. Null when nobody is tracked. */
  static String trackId, trackName;
  static int trackX, trackZ;
  static Object trackLevel;

  static void init() {
    NeoForge.EVENT_BUS.addListener((ClientTickEvent.Post e) -> {
      var mc = Minecraft.getInstance();
      if (mc.player == null) {
        plate = Plate.none();
        trackId = null;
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
    for (var c : p.cards())
      if (c.id().equals(trackId)) {
        if (c.here()) {
          trackX = c.x();
          trackZ = c.z();
        } else trackId = null;
      }
    if (mc.screen instanceof ClansScreen s) s.update(p);
    else if (p.open() && mc.screen == null) mc.setScreen(new ClansScreen(p));
  }

  static void track(String id, String name, int x, int z) {
    trackId = id;
    trackName = name;
    trackX = x;
    trackZ = z;
    trackLevel = Minecraft.getInstance().level;
  }

  // ------------------------------------------------------------------ the HUD

  static void hud(RegisterGuiLayersEvent e) {
    e.registerAboveAll(
        Identifier.fromNamespaceAndPath("noctis", "nemesis_plate"),
        (g, delta) -> {
          var mc = Minecraft.getInstance();
          if (mc.player == null || mc.level == null || mc.options.hideGui || mc.getDebugOverlay().showDebugScreen() || mc.screen != null) return;
          if (plate.entity() >= 0 && mc.level.getEntity(plate.entity()) instanceof LivingEntity body && body.isAlive()) strip(g, mc, body);
          if (trackId != null) {
            if (trackLevel != mc.level) trackId = null;
            else marker(g, mc);
          }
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

  private static void strip(GuiGraphicsExtractor g, Minecraft mc, LivingEntity body) {
    var font = mc.font;
    int sw = mc.getWindow().getGuiScaledWidth();
    int w = Math.min(210, sw - 24), x = (sw - w) / 2, y = 6 + bossBars(mc);
    String name = plate.name().getString();
    g.centeredText(font, Component.literal(UiKit.fit(font, name, w)), sw / 2, y, 0xffffe5b4);
    y += 11;
    String epithet = plate.epithet().getString();
    if (!epithet.isBlank()) {
      g.centeredText(font, Component.literal(UiKit.fit(font, epithet, w)), sw / 2, y, 0xffac91a2);
      y += 10;
    }
    g.fill(x, y, x + w, y + 5, 0xc0100a12);
    float hp = Math.clamp(body.getHealth() / body.getMaxHealth(), 0, 1);
    g.fill(x + 1, y + 1, x + 1 + (int) ((w - 2) * hp), y + 4, plate.color());
    int notch = x + 1 + (int) ((w - 2) * NemesisVerbs.FALLS_AT);
    g.fill(notch, y, notch + 1, y + 5, 0xffe3ad66);
    y += 8;
    // rank pips
    int pip = x + w / 2 - (Nemesis.MAX_RANK * 7 - 3) / 2;
    for (int i = 0; i < Nemesis.MAX_RANK; i++) {
      int px = pip + i * 7;
      g.fill(px, y, px + 4, y + 4, i < plate.rank() ? plate.color() : 0x60ffffff);
    }
    y += 8;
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
    for (var row : font.split(Component.literal(line), w)) {
      g.text(font, row, (sw - font.width(row)) / 2, y, plate.downed() ? 0xffe3ad66 : 0xffcbb9c4, true);
      y += 10;
    }
  }

  private static void marker(GuiGraphicsExtractor g, Minecraft mc) {
    var p = mc.player;
    double dx = trackX + .5 - p.getX(), dz = trackZ + .5 - p.getZ();
    int dist = (int) Math.sqrt(dx * dx + dz * dz);
    double to = Math.toDegrees(Math.atan2(-dx, dz));
    double turn = ((to - p.getYRot()) % 360 + 540) % 360 - 180;
    String[] arrows = {"↑", "↗", "→", "↘", "↓", "↙", "←", "↖"};
    String arrow = arrows[Math.floorMod((int) Math.round(turn / 45), 8)];
    String text = dist < 12 ? TC.s("%s was seen here", trackName) : TC.s("%s  %s  %s m", arrow, trackName, dist);
    int sw = mc.getWindow().getGuiScaledWidth();
    var font = mc.font;
    int w = font.width(text) + 8, x = 4, y = 4;
    if (w > sw / 3 && sw < 400) y = 52;
    g.fill(x, y, x + w, y + 13, 0xa0100a12);
    g.fill(x, y, x + 2, y + 13, 0xffc0283c);
    g.text(font, text, x + 5, y + 3, 0xffe8dbe2, false);
  }

  // ------------------------------------------------------------------ scars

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

  /** The rig of a Nemesis of the Orders: the heads of the clan wear the full form, the rest the guard's. Null for anything else. */
  static String orderRig(int[] look) {
    if (look == null || WorldBrain.bloc(look[0]) != 2) return null;
    if (look[1] >= 5) return PactModel.IDS[3] + "3";
    return PactModel.IDS[3] + "_guard" + ((look[4] & (1 << 5)) != 0 ? 1 : look[1] >= 3 ? 2 : 0);
  }

  /** Whether there is anything to draw on a body: a scar, a sash or a trophy. */
  static boolean adorned(int[] look) {
    return look != null && look.length >= 6 && (look[2] > 0 || look[5] != 0);
  }

  /** The layer that draws the marks of a fiend that is a Nemesis: its scars where it was hurt, its sash and its trophies. */
  static final class Scars extends RenderLayer<FiendRenderer.State, PactModel> {
    Scars(RenderLayerParent<FiendRenderer.State, PactModel> parent) {
      super(parent);
    }

    @Override
    public void submit(PoseStack pose, SubmitNodeCollector collector, int light, FiendRenderer.State state, float yaw, float pitch) {
      var look = state.getRenderData(LOOK);
      if (!adorned(look) || state.isInvisible) return;
      var model = PactModel.CACHE.computeIfAbsent(state.rig, PactModel::load);
      model.setupAnim(state);
      scars(model, pose, collector, look);
    }
  }

  /** Sash colours, indexed by NemesisPersona's sash (0 to 11): dark and worn, none of them a vanilla dye. */
  static final int[] SASH = {0xff7a1626, 0xff2b3a6b, 0xffbfb59a, 0xff4a5a2c, 0xffa5762a, 0xff53307a, 0xff1f5b5e, 0xff8a4a22, 0xff1a1618, 0xff56606b, 0xff5a1030, 0xffc79a2e};
  /** The strokes of each site on the front of the bone it belongs to, as x1, y1, x2, y2 in the unit square of that face (y down). */
  private static final float[][] HEAD = {{.12f, .44f, .42f, .88f}, {0, 0, 0, 0}, {.22f, .12f, .80f, .24f}, {.08f, .92f, .92f, .985f}};
  private static final float[][] CHEST = {{.14f, .12f, .86f, .78f}, {.0f, .30f, .22f, .64f}, {.72f, .56f, .94f, .80f}};
  private static final float[][] LEG = {{.10f, .20f, .90f, .62f}};

  /** The scars (one stroke a site), the eye patch, the sash and the trophies, in the pose the bones have now. */
  static void scars(PactModel model, PoseStack pose, SubmitNodeCollector collector, int[] look) {
    int mask = look.length >= 6 ? look[5] & 0xff : 0;
    int sash = look.length >= 6 ? look[5] >> 8 & 15 : 0, trophies = look.length >= 6 ? look[5] >> 12 & 7 : 0;
    // an old record has a count and no sites: its scars go to the face, the brow and the chest
    if (mask == 0 && look[2] > 0) mask = look[2] >= 3 ? 0b10101 : look[2] == 2 ? 0b101 : 1;
    boolean dressed = look.length >= 6 && look[5] != 0;
    if (mask == 0 && !dressed) return;
    var faces = faces(model);
    var head = faces[0];
    var chest = faces[1];
    var leg = faces[2];
    boolean flip = (look[3] & 1) == 1;
    int fm = mask, fs = sash, ft = trophies;
    collector.submitCustomGeometry(pose, RenderTypes.debugQuads(), (at, out) -> {
      if (chest != null && dressed) {
        quad(at, out, chest, new float[][] {{.0f, .06f}, {.28f, .0f}, {1f, .78f}, {.94f, 1f}}, SASH[Math.floorMod(fs, SASH.length)]);
        for (int i = 0; i < ft; i++) {
          float x = .12f + i * .115f;
          quad(at, out, chest, new float[][] {{x, .88f}, {x + .075f, .88f}, {x + .075f, .985f}, {x, .985f}}, i % 2 == 0 ? 0xffe6dcc2 : 0xffbcb298);
        }
      }
      if (head != null) {
        for (int site = 0; site < 4; site++) {
          if ((fm & 1 << site) == 0) continue;
          if (site == NemesisPersona.EYE) {
            quad(at, out, head, new float[][] {{.52f, .30f}, {.84f, .30f}, {.84f, .54f}, {.52f, .54f}}, 0xff0e0a0c);
            quad(at, out, head, new float[][] {{.0f, .24f}, {1f, .30f}, {1f, .34f}, {.0f, .28f}}, 0xff0e0a0c);
          } else {
            var s = HEAD[site];
            stroke(at, out, head, flip ? new float[] {1 - s[0], s[1], 1 - s[2], s[3]} : s, 0xffd98a7e);
          }
        }
      }
      if (chest != null) {
        for (int k = 0; k < 3; k++) if ((fm & 1 << NemesisPersona.CHEST + k) != 0) stroke(at, out, chest, CHEST[k], k == 0 ? 0xffd98a7e : 0xffc26a62);
      }
      if (leg != null && (fm & 1 << NemesisPersona.LEG) != 0) stroke(at, out, leg, LEG[0], 0xffc26a62);
    });
  }

  /** The fronts of the first cube of the head, chest and right leg bones, each as three corners (top left, top right, bottom left); null where the rig has no such bone. */
  private static Vector3f[][] faces(PactModel model) {
    var found = new Vector3f[3][];
    model.root().visit(new PoseStack(), (p, path, index, cube) -> {
      if (index != 0) return;
      int slot = path.endsWith("/head") ? 0 : path.endsWith("/chest") ? 1 : path.endsWith("/legR") ? 2 : -1;
      if (slot < 0 || found[slot] != null) return;
      float z = cube.minZ / 16f - .006f;
      found[slot] = new Vector3f[] {
        p.pose().transformPosition(new Vector3f(cube.minX / 16f, cube.minY / 16f, z)),
        p.pose().transformPosition(new Vector3f(cube.maxX / 16f, cube.minY / 16f, z)),
        p.pose().transformPosition(new Vector3f(cube.minX / 16f, cube.maxY / 16f, z))
      };
    });
    return found;
  }

  private static void stroke(PoseStack.Pose at, com.mojang.blaze3d.vertex.VertexConsumer out, Vector3f[] face, float[] s, int color) {
    float dx = s[2] - s[0], dy = s[3] - s[1], len = (float) Math.sqrt(dx * dx + dy * dy);
    if (len < .001f) return;
    float nx = -dy / len * .045f, ny = dx / len * .045f;
    quad(at, out, face, new float[][] {{s[0] - nx, s[1] - ny}, {s[0] + nx, s[1] + ny}, {s[2] + nx, s[3] + ny}, {s[2] - nx, s[3] - ny}}, color);
  }

  /** A quad in the unit square of a face, drawn from both sides. */
  private static void quad(PoseStack.Pose at, com.mojang.blaze3d.vertex.VertexConsumer out, Vector3f[] face, float[][] q, int color) {
    var o = face[0];
    var u = new Vector3f(face[1]).sub(o);
    var v = new Vector3f(face[2]).sub(o);
    for (int k = 0; k < 4; k++) vertex(at, out, o, u, v, q[k], color);
    for (int k = 3; k >= 0; k--) vertex(at, out, o, u, v, q[k], color);
  }

  private static void vertex(PoseStack.Pose at, com.mojang.blaze3d.vertex.VertexConsumer out, Vector3f o, Vector3f u, Vector3f v, float[] q, int color) {
    var p = new Vector3f(o).add(new Vector3f(u).mul(q[0])).add(new Vector3f(v).mul(q[1]));
    out.addVertex(at, p.x, p.y, p.z).setColor(color);
  }
}
