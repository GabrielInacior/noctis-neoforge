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
    // Props and other headless rigs have no head to turn.
    var head = bones.get("head");
    if (head != null) {
      head.yRot = state.yRot * .014f;
      head.xRot = state.xRot * .014f;
    }
    float speed = Math.min(1, state.walkAnimationSpeed * 2);
    var mark = state instanceof AvatarRenderState a0 ? NoctisClient.mark(a0.id) : null;
    float age = state instanceof RigState ? state.ageInTicks : mark == null ? 20 : state.ageInTicks - mark.start();
    // Movement mode decided by the renderer: swimming and flying replace idle and walk, and
    // breaking blocks plays the dig clip instead of the strike when the rig has one.
    int mode = state instanceof AvatarRenderState a1 ? MODE.getOrDefault(a1.id, 0) : 0;
    boolean swim = (mode & SWIM) != 0 && has("swim"), fly = !swim && (mode & FLY) != 0 && has("fly");
    String hit = (mode & MINE) != 0 && has("mine") ? "mine" : "strike";
    for (var t : tracks) {
      float u, weight = 1;
      switch (t.clip) {
        case "walk" -> {
          if (swim || fly) continue;
          u = (state.walkAnimationPos * .12f) % 1;
          weight = speed;
        }
        case "idle" -> {
          if (swim || fly) continue;
          u = (state.ageInTicks / (20 * t.duration)) % 1;
        }
        case "swim", "fly" -> {
          if (!(t.clip.equals("swim") ? swim : fly)) continue;
          u = (state.ageInTicks / (20 * t.duration)) % 1;
        }
        case "strike", "mine" -> {
          u = state.attackTime;
          if (u <= 0 || !t.clip.equals(hit)) continue;
        }
        case "awaken" -> {
          u = Math.max(0, age / 14);
          if (u >= 1) continue;
        }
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
    if(state instanceof AvatarRenderState avatar){
      float lean=bite(avatar.id);
      bones.get("body").xRot+=lean*.22f;
      if(bones.containsKey("jaw"))bones.get("jaw").xRot+=lean*.65f;
    }
    if (state.isCrouching) {
      bones.get("body").xRot += .36f;
      bones.get("body").y += 1.2f;
    }
  }

  static final int FLY = 1, SWIM = 2, MINE = 4;
  static final java.util.Map<Integer, Integer> MODE = new java.util.HashMap<>();
  static final java.util.Map<String, Boolean> FOUND = new java.util.HashMap<>();

  static boolean exists(String rig) {
    return FOUND.computeIfAbsent(rig, r -> PactModel.class.getResource("/assets/noctis/rigs/" + r + ".json") != null);
  }

  /** Reads what the player is doing: flying, swimming, or breaking a block rather than fighting. */
  static int mode(net.minecraft.client.renderer.entity.state.AvatarRenderState s) {
    var mc = net.minecraft.client.Minecraft.getInstance();
    if (mc.level == null || !(mc.level.getEntity(s.id) instanceof net.minecraft.world.entity.player.Player p)) return 0;
    int m = 0;
    if (p.isInWater() || s.isVisuallySwimming) m |= SWIM;
    if (p.getAbilities().flying || s.isFallFlying || !p.onGround() && !p.isInWater() && p.getDeltaMovement().y > -.6 && p.fallDistance < 3 && !p.onClimbable()) m |= FLY;
    boolean digging = p == mc.player && mc.gameMode != null && mc.gameMode.isDestroying();
    var held = p.getMainHandItem();
    if (digging || s.attackTime > 0 && held.has(net.minecraft.core.component.DataComponents.TOOL) && !held.has(net.minecraft.core.component.DataComponents.WEAPON)) m |= MINE;
    return m;
  }

  static final java.util.Map<net.minecraft.world.entity.Entity,Integer> bites=new java.util.WeakHashMap<>();
  static float bite(int id){
    var l=net.minecraft.client.Minecraft.getInstance().level;
    if(l==null||bites.isEmpty())return 0;
    var who=l.getEntity(id);
    Integer start=bites.get(who);
    if(start==null)return 0;
    int t=who.tickCount-start;
    if(t>=24){bites.remove(who);return 0;}
    return (float)(Math.sin(Math.PI*t/24)*(.8+.2*Math.sin(t*.94)));
  }
  static void render(RenderPlayerEvent.Pre<?> event) {
    var s = event.getRenderState();
    float lean=bite(s.id);if(lean>0){s.xRot+=lean*23;s.isCrouching=true;}
    var mark = NoctisClient.mark(s.id);
    if (mark == null
        || !mark.active()
        || s.isSpectator
        || s.deathTime > 0
        || s.hasPose(net.minecraft.world.entity.Pose.SLEEPING)) return;
    // An invisible form is hidden from everyone else and a ghost to its owner, unless the body is the disguise (the bats).
    boolean ghost = s.isInvisibleToPlayer && !mark.solid();
    if (ghost) {
      var me = net.minecraft.client.Minecraft.getInstance().player;
      if (me == null || me.getId() != s.id) return;
    }
    int f = mark.path();
    // A sworn bloodline brings its own form for each stage (a bat, then a half-form, then the
    // full clan monster); older packs fall back to one form per bloodline, then per pact.
    String id = IDS[f] + (mark.stage() == 1 ? "" : mark.stage());
    if (mark.line() >= 0) {
      String line = "form_" + Bloodline.LINES[mark.line()].id();
      if (exists(line + "_" + Math.max(1, Math.min(3, mark.stage())))) id = line + "_" + Math.max(1, Math.min(3, mark.stage()));
      else if (exists(line)) id = line;
    }
    var model = CACHE.computeIfAbsent(id, PactModel::load);
    MODE.put(s.id, mode(s));
    var stack = event.getPoseStack();
    stack.pushPose();
    stack.mulPose(Axis.YP.rotationDegrees(180 - s.bodyRot));
    // Rigs lie down by themselves in their swim clip. Gliding on an elytra tilts every form that
    // has no wings of its own.
    boolean ownWings = Noctis.winged(f, mark.line(), mark.stage());
    if ((s.isVisuallySwimming && !model.has("swim")) || (s.isFallFlying && !(ownWings && model.has("fly")))) {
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
            ghost ? RenderTypes.entityTranslucent(model.skin) : RenderTypes.entityCutout(model.skin),
            s.lightCoords,
            LivingEntityRenderer.getOverlayCoords(s, 0),
            ghost ? 0x66ffffff : -1,
            null,
            s.outlineColor,
            null);
    // Eyes, runes and embers of the form glow in the dark.
    var glow = RigGlow.FOUND.computeIfAbsent(id, r -> {
      var tex = Identifier.fromNamespaceAndPath("noctis", "textures/entity/" + r + "_glow.png");
      return net.minecraft.client.Minecraft.getInstance().getResourceManager().getResource(tex).isPresent() ? tex : null;
    });
    if (glow != null && !ghost)
      event.getSubmitNodeCollector().submitModel(model, s, stack, RenderTypes.eyes(glow), 0xF000F0, LivingEntityRenderer.getOverlayCoords(s, 0), -1, null, s.outlineColor, null);
    stack.popPose();
    event.setCanceled(true);
  }
}
