package br.noctis;

import com.google.gson.Gson;
import com.mojang.math.Axis;
import java.io.*;
import java.util.*;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.geom.*;
import net.minecraft.client.model.geom.builders.*;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.neoforged.neoforge.client.event.RenderPlayerEvent;

final class PactModel extends EntityModel<HumanoidRenderState> {
  record Bone(String name, String parent, float[] pivot, float[][] boxes) {}

  record Track(String bone, String clip, float duration, float[][] keys) {}

  record Rig(Bone[] parts, Track[] tracks) {}

  static final String[] IDS = {"", "nightwing", "direwolf", "dawnwarden"};
  static final Map<String, PactModel> CACHE = new HashMap<>();
  final Map<String, ModelPart> bones = new HashMap<>();
  final Track[] tracks;
  final Identifier skin;

  static PactModel load(String id) {
    if (PactModel.class.getResource("/assets/noctis/rigs/" + id + ".json") == null) {
      // A rig still being authored falls back to a stage III form so the game never crashes.
      String fallback = id.contains("hrodulf") || id.contains("fenrath") ? "direwolf3"
          : id.contains("aldric") || id.contains("kael") ? "dawnwarden3" : "nightwing3";
      var model = load(fallback);
      return model;
    }
    try (var stream = PactModel.class.getResourceAsStream("/assets/noctis/rigs/" + id + ".json");
        var reader = new InputStreamReader(Objects.requireNonNull(stream))) {
      var rig = new Gson().fromJson(reader, Rig.class);
      var mesh = new MeshDefinition();
      var map = new HashMap<String, PartDefinition>();
      map.put("root", mesh.getRoot());
      for (var b : rig.parts) {
        var list = CubeListBuilder.create();
        int layer = 0;
        for (float[] c : b.boxes)
          list.texOffs((int) c[0], (int) c[1])
              .addBox(
                  c[2], c[3], c[4], c[5], c[6], c[7], new CubeDeformation(.003f * (layer++ % 10)));
        float[] p = b.pivot;
        map.put(
            b.name,
            map.get(b.parent).addOrReplaceChild(b.name, list, PartPose.offset(p[0], p[1], p[2])));
      }
      return new PactModel(id, rig, LayerDefinition.create(mesh, 256, 256).bakeRoot());
    } catch (IOException ex) {
      throw new UncheckedIOException(ex);
    }
  }

  PactModel(String id, Rig rig, ModelPart root) {
    super(root);
    skin = Identifier.fromNamespaceAndPath("noctis", "textures/entity/" + id + ".png");
    tracks = rig.tracks;
    bones.put("root", root);
    for (var b : rig.parts) bones.put(b.name, bones.get(b.parent).getChild(b.name));
  }

  boolean has(String clip) {
    for (var t : tracks) if (t.clip.equals(clip)) return true;
    return false;
  }

  @Override
  public void setupAnim(HumanoidRenderState state) {
    super.setupAnim(state);
    var head = bones.get("head");
    head.yRot = state.yRot * .014f;
    head.xRot = state.xRot * .014f;
    float speed = Math.min(1, state.walkAnimationSpeed * 2);
    var mark = state instanceof AvatarRenderState a0 ? NoctisClient.mark(a0.id) : null;
    float age = state instanceof RigState ? state.ageInTicks : mark == null ? 20 : state.ageInTicks - mark.start();
    for (var t : tracks) {
      float u, weight = 1;
      switch (t.clip) {
        case "walk" -> {
          u = (state.walkAnimationPos * .12f) % 1;
          weight = speed;
        }
        case "strike" -> {
          u = state.attackTime;
          if (u <= 0) continue;
        }
        case "awaken" -> {
          u = Math.max(0, age / 14);
          if (u >= 1) continue;
        }
        case "idle" -> u = (state.ageInTicks / (20 * t.duration)) % 1;
        default -> {
          // Boss clips play once, driven by the renderer.
          if (!(state instanceof DreadRenderer.State boss) || !t.clip.equals(boss.clip)) continue;
          u = Math.min(.999f, boss.progress);
        }
      }
      float time = u * t.duration;
      var part = bones.get(t.bone);
      var frames = t.keys;
      for (int i = 1; i < frames.length; i++) {
        var a = frames[i - 1];
        var b = frames[i];
        if (time > b[0]) continue;
        float k = (time - a[0]) / Math.max(.0001f, b[0] - a[0]), w = weight * .017453293f;
        part.xRot += (a[1] + (b[1] - a[1]) * k) * w;
        part.yRot += (a[2] + (b[2] - a[2]) * k) * w;
        part.zRot += (a[3] + (b[3] - a[3]) * k) * w;
        break;
      }
    }
    if (state.isCrouching) {
      bones.get("body").xRot += .36f;
      bones.get("body").y += 1.2f;
    }
  }

  static void render(RenderPlayerEvent.Pre<?> event) {
    var s = event.getRenderState();
    var mark = NoctisClient.mark(s.id);
    if (mark == null
        || !mark.active()
        || s.isSpectator
        || s.isInvisibleToPlayer
        || s.deathTime > 0
        || s.hasPose(net.minecraft.world.entity.Pose.SLEEPING)) return;
    int f = mark.path();
    // A sworn bloodline may bring its own form rig, e.g. the Moonhowl wolf on four legs.
    String id = IDS[f] + (mark.stage() == 1 ? "" : mark.stage());
    if (mark.line() >= 0) {
      String line = "form_" + Bloodline.LINES[mark.line()].id();
      if (PactModel.class.getResource("/assets/noctis/rigs/" + line + ".json") != null) id = line;
    }
    var model = CACHE.computeIfAbsent(id, PactModel::load);
    var stack = event.getPoseStack();
    stack.pushPose();
    stack.mulPose(Axis.YP.rotationDegrees(180 - s.bodyRot));
    if (s.isVisuallySwimming || s.isFallFlying) {
      stack.mulPose(Axis.XP.rotationDegrees(-90 - s.xRot));
      stack.translate(0, -.95f, 0);
    }
    float scale = s.scale * .91f;
    stack.scale(-scale, -scale, scale);
    stack.translate(0, -1.501f, 0);
    event
        .getSubmitNodeCollector()
        .submitModel(
            model,
            s,
            stack,
            RenderTypes.entityCutout(model.skin),
            s.lightCoords,
            LivingEntityRenderer.getOverlayCoords(s, 0),
            -1,
            null,
            s.outlineColor,
            null);
    stack.popPose();
    event.setCanceled(true);
  }
}
