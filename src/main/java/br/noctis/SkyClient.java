package br.noctis;

import com.mojang.blaze3d.buffers.GpuBuffer;
import com.mojang.blaze3d.buffers.GpuBufferSlice;
import com.mojang.blaze3d.systems.RenderPass;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.ByteBufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.MeshData;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexFormat;
import com.mojang.math.Axis;
import java.util.OptionalDouble;
import java.util.OptionalInt;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.material.FogType;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;
import net.neoforged.neoforge.common.NeoForge;
import org.joml.Matrix4f;
import org.joml.Matrix4fStack;
import org.joml.Vector3f;
import org.joml.Vector4f;

/**
 * What Gehena and the Limiar look like from the client: Gehena's permanent blood moon and the Hollow Mist, the Limiar's pale moon.
 *
 * <p>The vanilla moon is drawn from a shared sprite atlas and cannot be recoloured per dimension, so
 * Gehena parks the vanilla moon underground ({@code moon_angle 180}) and this class draws its own
 * moon, with its own textures and a halo, right after the vanilla sky. It uses the same additive
 * celestial pipeline, so it behaves like any heavenly body: stars and clouds are not hidden by it.
 *
 * <p>The mist is a fog distance, not a texture: it only shortens the distance fog of the terrain, so
 * the sky and the moon stay crisp above it. It eases in and out so crossing the Gate is felt.
 */
final class SkyClient {
  private static final Identifier MOON = Identifier.fromNamespaceAndPath("noctis", "textures/environment/blood_moon.png");
  private static final Identifier HALO = Identifier.fromNamespaceAndPath("noctis", "textures/environment/blood_halo.png");

  /** The Limiar's moon: pale and silver, with a thin ring in its halo (tools/limiar_moon.py). */
  private static final Identifier PALE_MOON = Identifier.fromNamespaceAndPath("noctis", "textures/environment/pale_moon.png");
  private static final Identifier PALE_HALO = Identifier.fromNamespaceAndPath("noctis", "textures/environment/pale_halo.png");

  /** The moon never moves: a fixed spot about 35 degrees above the horizon. */
  static final float MOON_ANGLE = (float) Math.toRadians(306);
  static final float MOON_SIZE = 20f, HALO_SIZE = 78f;
  /** The pale moon hangs lower and is half as large again: about 26 degrees above the horizon. */
  static final float PALE_ANGLE = (float) Math.toRadians(296);
  static final float PALE_SIZE = 30f, PALE_HALO_SIZE = 112f;

  /** Visibility, in blocks, per mist level (the render distance clamps these from above). */
  static final float MEDIUM_END = 58f, MEDIUM_START = 6f, DENSE_END = 20f;

  private static GpuBuffer quad;
  /** 0 = clear, 1 = medium, 2 = dense; eased toward the target so crossing the Gate is felt. */
  private static float mist;
  private static long last;

  static void init() {
    NeoForge.EVENT_BUS.addListener(SkyClient::afterSky);
    NeoForge.EVENT_BUS.addListener(SkyClient::fog);
    NeoForge.EVENT_BUS.addListener(SkyClient::fogColor);
  }

  static boolean inGehena() {
    var mc = Minecraft.getInstance();
    return mc.level != null && mc.level.dimension().equals(Gehena.KEY);
  }

  static boolean inLimiar() {
    var mc = Minecraft.getInstance();
    return mc.level != null && mc.level.dimension().equals(Noctis.REALM);
  }

  // ------------------------------------------------------------------ the moon

  private static GpuBuffer quad() {
    if (quad == null) {
      VertexFormat format = DefaultVertexFormat.POSITION_TEX;
      try (ByteBufferBuilder bytes = ByteBufferBuilder.exactlySized(4 * format.getVertexSize())) {
        BufferBuilder b = new BufferBuilder(bytes, VertexFormat.Mode.QUADS, format);
        b.addVertex(-1.0F, 0.0F, -1.0F).setUv(1.0F, 1.0F);
        b.addVertex(1.0F, 0.0F, -1.0F).setUv(0.0F, 1.0F);
        b.addVertex(1.0F, 0.0F, 1.0F).setUv(0.0F, 0.0F);
        b.addVertex(-1.0F, 0.0F, 1.0F).setUv(1.0F, 0.0F);
        try (MeshData mesh = b.buildOrThrow()) {
          quad = RenderSystem.getDevice().createBuffer(() -> "Blood moon quad", 32, mesh.vertexBuffer());
        }
      }
    }
    return quad;
  }

  static void afterSky(RenderLevelStageEvent.AfterSky e) {
    boolean limiar = inLimiar();
    if (!limiar && !inGehena()) return;
    float clear = e.getLevelRenderState().skyRenderState.rainBrightness;   // storms dim the moon like the vanilla one
    if (clear <= 0.01f) return;
    var poseStack = new PoseStack();
    poseStack.mulPose(Axis.YP.rotationDegrees(-90.0F));
    poseStack.mulPose(Axis.XP.rotation(limiar ? PALE_ANGLE : MOON_ANGLE));
    if (limiar) {
      draw(poseStack, PALE_HALO, PALE_HALO_SIZE, 99.0F, 0.8f * clear);
      draw(poseStack, PALE_MOON, PALE_SIZE, 100.0F, clear);
      return;
    }
    draw(poseStack, HALO, HALO_SIZE, 99.0F, 0.9f * clear);
    draw(poseStack, MOON, MOON_SIZE, 100.0F, clear);
  }

  private static void draw(PoseStack pose, Identifier texture, float size, float height, float alpha) {
    var mc = Minecraft.getInstance();
    var tex = mc.getTextureManager().getTexture(texture);
    Matrix4fStack stack = RenderSystem.getModelViewStack();
    stack.pushMatrix();
    stack.mul(pose.last().pose());
    stack.translate(0.0F, height, 0.0F);
    stack.scale(size, 1.0F, size);
    GpuBufferSlice transforms = RenderSystem.getDynamicUniforms().writeTransform(stack, new Vector4f(1.0F, 1.0F, 1.0F, alpha), new Vector3f(), new Matrix4f());
    var color = mc.getMainRenderTarget().getColorTextureView();
    var depth = mc.getMainRenderTarget().getDepthTextureView();
    var indices = RenderSystem.getSequentialBuffer(VertexFormat.Mode.QUADS);
    try (RenderPass pass = RenderSystem.getDevice().createCommandEncoder().createRenderPass(() -> "Blood moon", color, OptionalInt.empty(), depth, OptionalDouble.empty())) {
      pass.setPipeline(RenderPipelines.CELESTIAL);
      RenderSystem.bindDefaultUniforms(pass);
      pass.setUniform("DynamicTransforms", transforms);
      pass.bindTexture("Sampler0", tex.getTextureView(), tex.getSampler());
      pass.setVertexBuffer(0, quad());
      pass.setIndexBuffer(indices.getBuffer(6), indices.type());
      pass.drawIndexed(0, 0, 6, 1);
    }
    stack.popMatrix();
  }

  // ------------------------------------------------------------------ the mist

  /** The mist this player lives in: 0 clear, 1 medium, 2 dense. */
  static float target() {
    var mc = Minecraft.getInstance();
    var p = mc.player;
    if (p == null || !inGehena()) return 0f;
    if (p.isCreative() || p.isSpectator() || p.hasEffect(Mist.WARD)) return 0f;
    var sync = ArtScreen.sync;
    int line = sync == null ? -1 : sync.line();
    if (line < 0) return 2f;                       // no school: a mortal to the mist
    return switch (Bloodline.pact(line)) {
      case 1 -> 0f;                                // vampires: Gehena is theirs
      case 2 -> beast(p) ? 0f : 1f;               // werewolves: all nose in beast form, half-blind as men
      default -> 2f;                               // hunters are only men
    };
  }

  /** True while the player is in an active transformation (a werewolf in beast form sees Gehena clearly). */
  static boolean beast(net.minecraft.world.entity.player.Player p) {
    var m = NoctisClient.mark(p.getId());
    return m != null && m.active();
  }

  /**
   * Night vision (a vampire's sight in Gehena, a charm, a potion) makes vanilla scale the fog colour until its brightest channel is 1.0
   * (FogRenderer.computeFogColor): a deep red haze turns into a vivid pink wall and stays that way. Inside the Noctis realms the fog keeps
   * the colour the biome gives it, whatever the eyes see, so the light is brightened (the lightmap) and the air is not.
   */
  private static int dbg;

  static void fogColor(ViewportEvent.ComputeFogColor e) {
    var mc = Minecraft.getInstance();
    if (mc.level == null) return;
    var cam = e.getCamera();
    if (System.getProperty("noctis.debugfog") != null && (dbg++ % 120) == 0) {
      var le0 = cam.entity() instanceof net.minecraft.world.entity.LivingEntity x ? x : null;
      System.out.println("NOCTIS FOGFIX enter entity=" + cam.entity() + " nv=" + (le0 == null ? null : le0.getEffect(net.minecraft.world.effect.MobEffects.NIGHT_VISION)) + " fluid=" + cam.getFluidInCamera() + " event=" + e.getRed() + "," + e.getGreen() + "," + e.getBlue());
    }
    if (!(cam.entity() instanceof net.minecraft.world.entity.LivingEntity le)
        || le.hasEffect(net.minecraft.world.effect.MobEffects.DARKNESS)
        || (cam.getFluidInCamera() != FogType.NONE && cam.getFluidInCamera() != FogType.ATMOSPHERIC)) return;   // air is NONE here; water, lava and snow keep their own fog
    var nv = le.getEffect(net.minecraft.world.effect.MobEffects.NIGHT_VISION);
    if (nv == null) return;
    // the bloodline's own sight is ambient and has no particles: it never washes the fog out, anywhere; a potion or charm only spares the realms
    if (!(nv.isAmbient() && !nv.isVisible()) && !(inGehena() || inLimiar())) return;
    float pt = (float) e.getPartialTick();
    var probe = cam.attributeProbe();
    int fog = probe.getValue(net.minecraft.world.attribute.EnvironmentAttributes.FOG_COLOR, pt);
    int sky = probe.getValue(net.minecraft.world.attribute.EnvironmentAttributes.SKY_COLOR, pt);
    float skyEnd = Math.min(probe.getValue(net.minecraft.world.attribute.EnvironmentAttributes.SKY_FOG_END_DISTANCE, pt) / 16.0F,
        (float) mc.options.getEffectiveRenderDistance());
    float mix = net.minecraft.util.Mth.clampedLerp(skyEnd / 32.0F, 0.25F, 1.0F);
    mix = 1.0F - (float) Math.pow(mix, 0.25);
    int c = net.minecraft.util.ARGB.srgbLerp(mix, fog, sky);
    if (System.getProperty("noctis.debugfog") != null) System.out.println("NOCTIS FOGFIX in " + e.getRed() + "," + e.getGreen() + "," + e.getBlue() + " out " + net.minecraft.util.ARGB.redFloat(c) + "," + net.minecraft.util.ARGB.greenFloat(c) + "," + net.minecraft.util.ARGB.blueFloat(c) + " fog " + Integer.toHexString(fog) + " sky " + Integer.toHexString(sky));
    e.setRed(net.minecraft.util.ARGB.redFloat(c));
    e.setGreen(net.minecraft.util.ARGB.greenFloat(c));
    e.setBlue(net.minecraft.util.ARGB.blueFloat(c));
  }

  static void fog(ViewportEvent.RenderFog e) {
    long now = System.nanoTime();
    float dt = last == 0 ? 0f : Math.min(0.25f, (now - last) / 1e9f);
    last = now;
    mist += (target() - mist) * (1f - (float) Math.exp(-dt / 0.7f));
    if (mist < 0.01f || e.getType() != FogType.ATMOSPHERIC) return;
    float end = e.getFarPlaneDistance(), start = e.getNearPlaneDistance();
    float a = Math.min(1f, mist);                  // clear -> medium
    float b = Math.max(0f, mist - 1f);             // medium -> dense
    float toEnd = Math.min(end, end + (MEDIUM_END - end) * a);
    toEnd += (DENSE_END - toEnd) * b;
    float toStart = Math.min(start, start + (MEDIUM_START - start) * a);
    toStart -= toStart * b;
    e.setFarPlaneDistance(Math.min(end, Math.max(8f, toEnd)));
    e.setNearPlaneDistance(Math.max(0f, toStart));
  }
}
