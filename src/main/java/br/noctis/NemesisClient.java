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

/** The client end of the Nemesis system: the Clans key, the strip for the Nemesis in front of you and the scars (tracking a Nemesis is the Atlas' job: compass and map, docs/ATLAS.md section 5). */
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

  /** The marks of the depth round in the look: the brand (a kill), the cloak (a taken trophy) and the plating of the counters it learned (0 to 3). */
  static boolean branded(int[] look) {
    return look != null && look.length >= 6 && (look[5] >> 15 & 1) != 0;
  }

  static boolean cloaked(int[] look) {
    return look != null && look.length >= 6 && (look[5] >> 16 & 1) != 0;
  }

  static int plated(int[] look) {
    return look == null || look.length < 6 ? 0 : look[5] >> 17 & 3;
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
    boolean dressed = look.length >= 6 && (look[5] & 0x7fff) != 0;
    boolean brand = branded(look), cloak = cloaked(look);
    int plate = plated(look);
    if (mask == 0 && !dressed && !brand && !cloak && plate == 0) return;
    // three layers stand off the bone by a hair more each, so what is drawn later is on top and nothing fights for the same plane
    var under = faces(model, 0);
    var faces = faces(model, 1);
    var over = faces(model, 2);
    var back = under[3];
    var head = faces[0];
    var chest = faces[1];
    var leg = faces[2];
    var chestUnder = under[1];
    var chestOver = over[1];
    boolean flip = (look[3] & 1) == 1;
    int fm = mask, fs = sash, ft = trophies;
    collector.submitCustomGeometry(pose, RenderTypes.debugQuads(), (at, out) -> {
      if (cloak && back != null) {
        // a cloak taken from a trophy: the back of the chest down to the knees, and a lighter hem
        quad(at, out, back, new float[][] {{-.04f, -.02f}, {1.04f, -.02f}, {1.12f, 1.5f}, {-.12f, 1.5f}}, 0xff2a1a22);
        quad(at, out, back, new float[][] {{-.12f, 1.40f}, {1.12f, 1.40f}, {1.12f, 1.5f}, {-.12f, 1.5f}}, 0xff7a3a42);
      }
      if (chestUnder != null && plate > 0) {
        // plating of a counter it learned: a pauldron, then a breastplate frame, then a second pauldron and rivets
        int steel = 0xff5f666f, edge = 0xff30343a, light = 0xff9ca3ac;
        quad(at, out, chestUnder, new float[][] {{-.10f, -.10f}, {.38f, -.10f}, {.38f, .22f}, {-.10f, .22f}}, steel);
        quad(at, out, chestUnder, new float[][] {{-.10f, .19f}, {.38f, .19f}, {.38f, .25f}, {-.10f, .25f}}, edge);
        quad(at, out, chestUnder, new float[][] {{-.10f, -.10f}, {.38f, -.10f}, {.38f, -.05f}, {-.10f, -.05f}}, light);
        if (plate >= 2) {
          for (var r : new float[][] {{.18f, .28f, .82f, .34f}, {.24f, .70f, .76f, .76f}, {.18f, .28f, .24f, .76f}, {.76f, .28f, .82f, .76f}}) {
            quad(at, out, chestUnder, new float[][] {{r[0], r[1]}, {r[2], r[1]}, {r[2], r[3]}, {r[0], r[3]}}, steel);
          }
          quad(at, out, chestUnder, new float[][] {{.18f, .28f}, {.82f, .28f}, {.82f, .31f}, {.18f, .31f}}, light);
        }
        if (plate >= 3) {
          quad(at, out, chestUnder, new float[][] {{.62f, -.10f}, {1.10f, -.10f}, {1.10f, .22f}, {.62f, .22f}}, steel);
          quad(at, out, chestUnder, new float[][] {{.62f, .19f}, {1.10f, .19f}, {1.10f, .25f}, {.62f, .25f}}, edge);
          quad(at, out, chestUnder, new float[][] {{.62f, -.10f}, {1.10f, -.10f}, {1.10f, -.05f}, {.62f, -.05f}}, light);
          for (int i = 0; i < 3; i++) quad(at, out, chestUnder, new float[][] {{.34f + i * .16f, .62f}, {.39f + i * .16f, .62f}, {.39f + i * .16f, .67f}, {.34f + i * .16f, .67f}}, light);
        }
      }
      if (chestOver != null && brand) {
        // the brand: four ember strokes and a slash, a tally of the ones it has killed
        for (int i = 0; i < 4; i++) quad(at, out, chestOver, new float[][] {{.16f + i * .09f, .50f}, {.19f + i * .09f, .50f}, {.19f + i * .09f, .72f}, {.16f + i * .09f, .72f}}, 0xffe8962f);
        quad(at, out, chestOver, new float[][] {{.12f, .66f}, {.14f, .62f}, {.46f, .52f}, {.44f, .56f}}, 0xffe8962f);
      }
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
  private static Vector3f[][] faces(PactModel model, int layer) {
    var found = new Vector3f[6][];
    float push = .006f + layer * .006f;
    // the torso is the first box of its bone, but the bone also holds plates and belts that stand in front of and behind it: the face is
    // pushed out to the outermost of them, so that what is drawn is not buried in the model
    var torso = new Object[2][];
    float[][] box = new float[2][];
    model.root().visit(new PoseStack(), (p, path, index, cube) -> {
      int t = path.endsWith("/chest") ? 0 : path.endsWith("/body") ? 1 : -1;
      if (t >= 0) {
        if (index == 0) {
          torso[t] = new Object[] {new org.joml.Matrix4f(p.pose())};
          box[t] = new float[] {cube.minX, cube.maxX, cube.minY, cube.maxY, cube.minZ, cube.maxZ};
        } else if (box[t] != null) {
          box[t][4] = Math.min(box[t][4], cube.minZ);
          box[t][5] = Math.max(box[t][5], cube.maxZ);
        }
        return;
      }
      if (index != 0) return;
      int slot = path.endsWith("/head") ? 0 : path.endsWith("/legR") ? 2 : -1;
      if (slot < 0 || found[slot] != null) return;
      float z = cube.minZ / 16f - push;
      found[slot] = new Vector3f[] {
        p.pose().transformPosition(new Vector3f(cube.minX / 16f, cube.minY / 16f, z)),
        p.pose().transformPosition(new Vector3f(cube.maxX / 16f, cube.minY / 16f, z)),
        p.pose().transformPosition(new Vector3f(cube.minX / 16f, cube.maxY / 16f, z))
      };
    });
    int t = torso[0] != null ? 0 : torso[1] != null ? 1 : -1;
    if (t >= 0) {
      var m = (org.joml.Matrix4f) torso[t][0];
      var x = box[t];
      float zf = x[4] / 16f - push, zb = x[5] / 16f + push + .01f;
      found[1] = new Vector3f[] {
        m.transformPosition(new Vector3f(x[0] / 16f, x[2] / 16f, zf), new Vector3f()),
        m.transformPosition(new Vector3f(x[1] / 16f, x[2] / 16f, zf), new Vector3f()),
        m.transformPosition(new Vector3f(x[0] / 16f, x[3] / 16f, zf), new Vector3f())
      };
      // the back, seen from behind: its top left is the +x side
      found[3] = new Vector3f[] {
        m.transformPosition(new Vector3f(x[1] / 16f, x[2] / 16f, zb), new Vector3f()),
        m.transformPosition(new Vector3f(x[0] / 16f, x[2] / 16f, zb), new Vector3f()),
        m.transformPosition(new Vector3f(x[1] / 16f, x[3] / 16f, zb), new Vector3f())
      };
    }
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
