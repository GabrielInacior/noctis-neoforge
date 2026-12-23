package br.noctis;

import br.noctis.NemesisLook.Grip;
import com.mojang.blaze3d.vertex.PoseStack;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.client.renderer.entity.state.IllagerRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.monster.illager.AbstractIllager;

/**
 * The one body of a Nemesis, put together from the parts {@link NemesisLook} picked (docs/NEMESIS.md section 13). It is built once
 * for each look and kept (the last 192), so a frame only poses it. The posing is by the grip of the weapon and the fighting style.
 */
final class NemesisModel extends PactModel {
  static final String ATLAS = "nemesis_parts";
  static final Identifier GLOW = Identifier.fromNamespaceAndPath("noctis", "textures/entity/" + ATLAS + "_glow.png");
  private static final float HALF_PI = (float) Math.PI / 2;

  private static final Map<NemesisLook.Spec, NemesisModel> BUILT = new LinkedHashMap<>(64, .75f, true) {
    @Override
    protected boolean removeEldestEntry(Map.Entry<NemesisLook.Spec, NemesisModel> e) {
      return size() > 192;
    }
  };

  /** The body for the look on a name, or null when there is none. */
  static NemesisModel of(int[] look) {
    var spec = NemesisLook.read(look);
    if (spec == null) return null;
    var model = BUILT.get(spec);
    if (model == null) BUILT.put(spec, model = build(NemesisLook.compose(spec)));
    return model;
  }

  private static final Map<String, NemesisModel> CAST = new java.util.HashMap<>();

  /** The body of a named voice (CastLook), or null. */
  static NemesisModel cast(String slug) {
    var body = CastLook.body(slug);
    return body == null ? null : CAST.computeIfAbsent(slug, k -> build(body));
  }

  /** The faces of the towns ({@link TownLook}): built once each and kept, the longest unused thrown out first. */
  private static final Map<Long, NemesisModel> TOWN = new LinkedHashMap<>(64, .75f, true) {
    @Override
    protected boolean removeEldestEntry(Map.Entry<Long, NemesisModel> e) {
      return size() > 384;
    }
  };

  static NemesisModel town(long key, java.util.function.Supplier<NemesisLook.Body> body) {
    var model = TOWN.get(key);
    if (model == null) TOWN.put(key, model = build(body.get()));
    return model;
  }

  private final NemesisLook.Body body;
  private final boolean limp;

  private NemesisModel(NemesisLook.Body body, ModelPart root, PactModel.Rig rig) {
    super(ATLAS, rig, root);
    this.body = body;
    this.limp = body.pieces().stream().anyMatch(p -> p.part().equals("scar.leg"));
  }

  private static NemesisModel build(NemesisLook.Body body) {
    var parts = NemesisLook.parts();
    var joints = NemesisLook.joints(body.build());
    var boxes = new LinkedHashMap<String, CubeListBuilder>();
    for (var j : joints) boxes.put(j.name(), CubeListBuilder.create());
    // solid boxes first: a sheet (scar, sash, brand) then lies on the outermost face under it
    record Placed(String bone, float x0, float y0, float x1, float y1, float z0, float z1) {}
    var placed = new java.util.ArrayList<Placed>();
    int n = 0;
    for (var piece : body.pieces())
      for (var c : parts.getOrDefault(piece.part(), java.util.List.of())) {
        if (!c.onto().isEmpty()) continue;
        String bone = piece.bone() == null ? c.bone() : piece.bone();
        float x = c.x() + piece.dx(), y = c.y() + piece.dy(), z = c.z() + piece.dz();
        boxes.get(bone).texOffs(c.u(), c.v()).addBox(x, y, z, c.w(), c.h(), c.d(), new CubeDeformation(c.d() == 0 || c.w() == 0 ? 0 : .004f * (n++ % 12)));
        placed.add(new Placed(bone, x, y, x + c.w(), y + c.h(), z, z + c.d()));
      }
    int layer = 0;
    for (var piece : body.pieces())
      for (var c : parts.getOrDefault(piece.part(), java.util.List.of())) {
        if (c.onto().isEmpty()) continue;
        String bone = piece.bone() == null ? c.bone() : piece.bone();
        float x = c.x() + piece.dx(), y = c.y() + piece.dy();
        float front = 0, back = 0, side = 0;
        for (var p : placed) {
          if (!p.bone.equals(bone)) continue;
          float overY = Math.min(p.y1, y + c.h()) - Math.max(p.y0, y), overX = Math.min(p.x1, x + c.w()) - Math.max(p.x0, x);
          if (overY < c.h() * .5f || overX < c.w() * .5f) continue;
          // on the head only what is as wide as the head counts: a snout or a beard does not push a scar off the face
          if (bone.equals("head") && p.x1 - p.x0 < 8) continue;
          front = Math.min(front, p.z0);
          back = Math.max(back, p.z1);
          side = Math.max(side, p.x1);
        }
        float gap = .12f + .05f * (layer++ % 8);
        var list = boxes.get(bone).texOffs(c.u(), c.v());
        if (c.onto().equals("back")) list.addBox(x, y, back + gap, c.w(), c.h(), 0);
        else if (c.onto().equals("left")) list.addBox(x, y, front - gap, c.w(), c.h(), 0);
        else list.addBox(x, y, front - gap, c.w(), c.h(), 0);
      }
    var mesh = new MeshDefinition();
    var defs = new java.util.HashMap<String, PartDefinition>();
    defs.put("root", mesh.getRoot());
    var bones = new PactModel.Bone[joints.size()];
    for (int i = 0; i < joints.size(); i++) {
      var j = joints.get(i);
      defs.put(j.name(), defs.get(j.parent()).addOrReplaceChild(j.name(), boxes.get(j.name()), PartPose.offset(j.x(), j.y(), j.z())));
      bones[i] = new PactModel.Bone(j.name(), j.parent(), new float[] {j.x(), j.y(), j.z()}, new float[0][]);
    }
    var rig = new PactModel.Rig(bones, new PactModel.Track[0]);
    return new NemesisModel(body, LayerDefinition.create(mesh, NemesisLook.ATLAS, NemesisLook.ATLAS).bakeRoot(), rig);
  }

  /** Draws the body and its glow. The pose is already at the feet, flipped as a vanilla model wants it. */
  void draw(PoseStack pose, SubmitNodeCollector collector, HumanoidRenderState s) {
    collector.submitModel(this, s, pose, RenderTypes.entityCutout(skin), s.lightCoords, LivingEntityRenderer.getOverlayCoords(s, 0), -1, null, s.outlineColor, null);
    collector.submitModel(this, s, pose, RenderTypes.eyes(GLOW), 0xF000F0, LivingEntityRenderer.getOverlayCoords(s, 0), -1, null, s.outlineColor, null);
  }

  // ------------------------------------------------------------------ posing

  @Override
  public void setupAnim(HumanoidRenderState s) {
    super.setupAnim(s);
    ModelPart root = root(), torso = bones.get("body"), head = bones.get("head"), armR = bones.get("armR"), armL = bones.get("armL"),
        legR = bones.get("legR"), legL = bones.get("legL"), weapon = bones.get("weapon"), weaponL = bones.get("weaponL"), back = bones.get("back"),
        cape = bones.get("cape"), tail = bones.get("tail"), jaw = bones.get("jaw");
    Grip grip = body.grip();
    int style = body.style();
    float speed = Math.min(1, s.walkAnimationSpeed * 2), step = s.walkAnimationPos * .6662f, age = s.ageInTicks;
    float t = Math.clamp(s.attackTime, 0, 1), hit = (float) Math.sin(t * Math.PI), wind = (float) Math.sin(Math.sqrt(t) * Math.PI);
    float breath = (float) Math.sin(age * .08f);

    // the legs: a lamed one drags
    legR.xRot = (float) Math.cos(step) * 1.2f * speed * (limp ? .35f : 1);
    legL.xRot = (float) Math.cos(step + Math.PI) * 1.2f * speed;
    if (limp) {
      legR.zRot = .06f;
      root.zRot = .05f * speed * Math.max(0, (float) Math.sin(step));
    }
    float swingR = (float) Math.cos(step + Math.PI) * .5f * speed, swingL = (float) Math.cos(step) * .7f * speed;

    // the weapon at rest
    float rx = -.25f, rz = .12f, lx = 0, lz = -.12f, wx = .5f, wz = -.4f;
    switch (grip) {
      case ONE -> {
        rx = -.35f;
        rz = .2f;
        wx = .5f;
        wz = -.7f;
      }
      case THRUST -> {
        rx = -.55f;
        rz = .3f;
        wx = 2.6f;
        wz = .75f;
      }
      case DUAL -> {
        rx = lx = -.35f;
        rz = .3f;
        lz = -.3f;
        wx = 2.7f;
        wz = .7f;
      }
      case TWO -> {
        rx = -.85f;
        rz = .15f;
        wx = .3f;
        wz = -.55f;
      }
      case POLE -> {
        rx = -.65f;
        rz = .2f;
        wx = .65f;
        wz = -.24f;
      }
      case FLAIL -> {
        rx = -.5f;
        rz = .25f;
        wx = .95f;
        wz = -.7f;
      }
      case CROSSBOW -> {
        rx = -1.0f;
        lx = -.95f;
        rz = -.25f;
        lz = .5f;
        wx = HALF_PI + 1.0f;
        wz = 0;
      }
      case IDLE -> {
        rx = -.3f;
        rz = .1f;
        lx = -.55f;
        lz = .05f;
        wx = .3f;
        wz = -.12f;
      }
      case CLAWS -> {
        rx = lx = -.2f;
        rz = .3f;
        lz = -.3f;
        wx = wz = 0;
      }
    }
    boolean bothBusy = grip == Grip.CROSSBOW;
    armR.xRot = rx + swingR * (grip == Grip.POLE ? .25f : .6f) + breath * .02f;
    armR.zRot = rz + breath * .03f;
    armL.xRot = lx + (bothBusy ? 0 : grip == Grip.IDLE ? swingL * .3f : swingL) - breath * .02f;
    armL.zRot = lz - breath * .03f;
    weapon.xRot = wx;
    weapon.zRot = wz;
    weaponL.xRot = grip == Grip.DUAL ? wx : grip == Grip.IDLE ? .55f : 0;
    weaponL.zRot = grip == Grip.DUAL ? -wz : 0;
    // a chained head hangs and sways
    if (grip == Grip.FLAIL) weapon.zRot += breath * .08f + (float) Math.sin(step) * .2f * speed;

    // how it stands
    float lean = 0;
    switch (style) {
      case NemesisPersona.DUELLIST -> {
        torso.yRot = .3f;
        armR.z = -1.5f;
        armL.z = 1.5f;
        if (grip == Grip.ONE || grip == Grip.THRUST) {
          armL.xRot = .45f;
          armL.zRot = -.2f;
        }
        legR.z = -1.5f;
        legL.z = 1.5f;
      }
      case NemesisPersona.BRAWLER -> {
        lean = .16f;
        armL.zRot -= .22f;
        armR.zRot += .12f;
        legR.zRot += .09f;
        legL.zRot -= .09f;
      }
      case NemesisPersona.AMBUSHER -> {
        lean = .36f;
        legR.xRot -= .25f;
        legL.xRot += .2f;
      }
      case NemesisPersona.BULWARK -> {
        legR.zRot += .1f;
        legL.zRot -= .1f;
        armL.xRot = -.7f + swingL * .2f;
        armL.zRot = -.1f;
      }
      case NemesisPersona.SKIRMISHER -> {
        lean = .1f;
        root.y += (float) Math.abs(Math.sin(age * .14f)) * -.6f;
        legR.xRot -= .2f;
        legL.xRot += .22f;
        legR.zRot += .08f;
        legL.zRot -= .08f;
      }
      case NemesisPersona.BUTCHER -> {
        lean = .2f;
        head.y += 1;
        armL.zRot -= .15f;
        legR.zRot += .06f;
        legL.zRot -= .06f;
      }
      default -> {}
    }

    // the blow
    if (t > 0) {
      switch (grip) {
        case ONE -> {
          armR.xRot = lerp(hit, armR.xRot, -1.0f) - wind * 1.4f;
          armR.yRot = (float) Math.sin(t * Math.PI * 2) * .5f;
          weapon.xRot = lerp(hit, wx, 1.9f);
          weapon.zRot = lerp(hit, wz, 0);
          torso.yRot += (float) Math.sin(Math.sqrt(t) * Math.PI * 2) * .25f;
        }
        case THRUST -> {
          armR.xRot = lerp(wind, armR.xRot, -1.55f);
          armR.z -= hit * 2.5f;
          weapon.xRot = lerp(wind, wx, HALF_PI + 1.55f);
          weapon.zRot = lerp(wind, wz, 0);
          lean += hit * .2f;
          legR.xRot -= hit * .7f;
        }
        case DUAL -> {
          float a = (float) Math.sin(Math.min(1, t * 1.8f) * Math.PI), b = (float) Math.sin(Math.max(0, t * 1.8f - .8f) * Math.PI);
          armR.xRot -= a * 1.6f;
          armL.xRot -= b * 1.6f;
          armR.yRot = -a * .6f;
          armL.yRot = b * .6f;
          weapon.xRot = lerp(a, wx, 1.6f);
          weaponL.xRot = lerp(b, wx, 1.6f);
        }
        case TWO -> {
          float up = t < .4f ? t / .4f : Math.max(0, 1 - (t - .4f) / .3f), down = t < .4f ? 0 : (float) Math.sin((t - .4f) / .6f * Math.PI);
          armR.xRot = lerp(up, armR.xRot, -2.9f) + down * .2f;
          armL.xRot = lerp(Math.max(up, down), armL.xRot, -2.6f * up - .9f * down);
          armL.zRot = lerp(Math.max(up, down), armL.zRot, .45f);
          weapon.xRot = lerp(Math.max(up, down), wx, up > down ? .2f : 2.4f);
          weapon.zRot = lerp(Math.max(up, down), wz, 0);
          lean += down * .35f - up * .12f;
        }
        case POLE -> {
          float draw = t < .35f ? t / .35f : 0, out = t >= .35f ? (float) Math.sin((t - .35f) / .65f * Math.PI) : 0;
          armR.xRot = lerp(Math.max(draw, out), armR.xRot, -.3f * draw - 1.45f * out);
          armR.z += draw * 2 - out * 3;
          armL.xRot = lerp(Math.max(draw, out), armL.xRot, -1.35f);
          armL.zRot = lerp(Math.max(draw, out), armL.zRot, .5f);
          float level = HALF_PI - armR.xRot;
          weapon.xRot = lerp(Math.max(draw, out), wx, level);
          lean += out * .22f;
          legR.xRot -= out * .6f;
        }
        case FLAIL -> {
          armR.xRot = lerp(hit, armR.xRot, -2.3f);
          weapon.yRot = t * (float) Math.PI * 4;
          weapon.xRot = lerp(hit, wx, 1.7f);
          torso.yRot += (float) Math.sin(t * Math.PI * 2) * .3f;
        }
        case CROSSBOW -> {
          armR.xRot -= hit * .2f;
          armL.xRot -= hit * .2f;
        }
        case IDLE -> armR.xRot -= wind * 1.2f;
        case CLAWS -> {
          armR.xRot -= wind * 1.7f;
          armL.xRot -= wind * 1.5f;
          armR.yRot = -hit * .7f;
          armL.yRot = hit * .7f;
          lean += hit * .15f;
        }
      }
    }
    // a raised and aimed crossbow, or a charge of it
    if (s instanceof IllagerRenderState i && grip == Grip.CROSSBOW
        && (i.armPose == AbstractIllager.IllagerArmPose.CROSSBOW_HOLD || i.armPose == AbstractIllager.IllagerArmPose.CROSSBOW_CHARGE)) {
      armR.xRot = -HALF_PI + head.xRot;
      armL.xRot = -HALF_PI + head.xRot;
      armR.yRot = head.yRot - .1f;
      armL.yRot = head.yRot + .5f;
      weapon.xRot = HALF_PI - armR.xRot + head.xRot;
    }

    if (lean != 0) {
      torso.xRot = lean;
      // the hips go back with the lean; the arms and the head follow the shoulders
      float back12 = 12 * (float) Math.sin(lean);
      legR.z += back12;
      legL.z += back12;
      jaw.xRot += lean * .3f;
    }
    if (s.isCrouching) {
      legR.z += 4;
      legL.z += 4;
    }
    back.zRot = .55f;
    cape.xRot = .08f + speed * .7f + (float) Math.sin(age * .06f) * .03f + Math.max(0, -lean) + lean * -.4f;
    tail.xRot = -.55f + speed * .3f - lean;
    tail.yRot = (float) Math.sin(age * .11f) * .35f;
    jaw.xRot += hit * .5f + Math.max(0, breath) * .05f;
    // height
    root.yScale = body.height();
    root.y += 24 * (1 - body.height());
    if (s instanceof TownFolkRenderer.State town && town.act != 0 && speed < .1f) pose(town.act, age, head, torso, armR, armL, legR, legL, root);
  }

  /** The poses of the townsfolk at their stations. */
  private static void pose(int act, float age, ModelPart head, ModelPart torso, ModelPart armR, ModelPart armL, ModelPart legR, ModelPart legL, ModelPart root) {
    switch (act) {
      case TownLayout.TALK -> {
        float turn = (float) Math.sin(age * .045f);
        head.yRot += turn * .35f;
        head.xRot += Math.max(0, (float) Math.sin(age * .21f)) * .12f;
        if (turn > .2f) armR.xRot = -.7f + (float) Math.sin(age * .2f) * .3f;
        if (turn < -.6f) armL.xRot = -.5f + (float) Math.sin(age * .17f) * .2f;
      }
      case TownLayout.WORK_AT -> {
        float beat = (float) Math.sin(age * .3f);
        armR.xRot = -1.15f + beat * .55f;
        armL.xRot = -.75f - beat * .15f;
        armR.zRot = .05f;
        armL.zRot = -.05f;
        head.xRot += .3f;
        torso.xRot += .08f;
      }
      case TownLayout.QUEUE -> {
        armR.xRot = -.1f;
        armL.xRot = -.55f;
        armL.zRot = .1f;
        head.yRot += (float) Math.sin(age * .03f) * .25f;
        root.zRot += (float) Math.sin(age * .025f) * .02f;
      }
      case TownLayout.SIT -> {
        root.y += 5.5f;
        legR.xRot = -1.45f;
        legL.xRot = -1.45f;
        legR.yRot = .12f;
        legL.yRot = -.12f;
        armR.xRot = -.6f;
        armL.xRot = -.6f;
        head.yRot += (float) Math.sin(age * .04f) * .3f;
      }
      default -> {}
    }
  }

  private static float lerp(float k, float a, float b) {
    return a + (b - a) * Math.clamp(k, 0, 1);
  }
}
