package br.noctis;

import com.mojang.blaze3d.buffers.GpuBuffer;
import com.mojang.blaze3d.buffers.GpuBufferSlice;
import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.systems.RenderPass;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.textures.FilterMode;
import com.mojang.blaze3d.textures.GpuTextureView;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.ByteBufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.MeshData;
import com.mojang.blaze3d.vertex.VertexFormat;
import java.util.OptionalDouble;
import java.util.OptionalInt;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.block.FluidModel;
import net.minecraft.client.renderer.rendertype.OutputTarget;
import net.minecraft.client.renderer.state.level.LevelRenderState;
import net.minecraft.client.renderer.state.level.WeatherRenderState;
import net.minecraft.client.renderer.texture.AbstractTexture;
import net.minecraft.client.resources.model.sprite.Material;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.CustomWeatherEffectRenderer;
import net.neoforged.neoforge.client.event.RegisterCustomEnvironmentEffectRendererEvent;
import net.neoforged.neoforge.client.event.RegisterFluidModelsEvent;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.joml.Vector4f;

/**
 * Client side of Blood (loaded only by NoctisClient): the fluid's own textures, and the red rain of
 * Gehena. The rain texture of the game is one white file shared by every dimension, so Gehena's
 * dimension type names a custom weather renderer (attribute neoforge:custom_weather_effects =
 * noctis:blood_rain) that draws the same streaks as vanilla, tinted crimson. Splash particles and
 * the rain sound stay vanilla.
 */
final class BloodClient {
  static void init(IEventBus bus) {
    bus.addListener(BloodClient::models);
    bus.addListener(BloodClient::weather);
  }

  static void models(RegisterFluidModelsEvent e) {
    e.register(new FluidModel.Unbaked(
        new Material(Identifier.fromNamespaceAndPath("noctis", "block/blood_still")),
        new Material(Identifier.fromNamespaceAndPath("noctis", "block/blood_flow")),
        new Material(Identifier.fromNamespaceAndPath("noctis", "block/blood_overlay")), null, null),
        Blood.SOURCE, Blood.FLOWING);
  }

  static void weather(RegisterCustomEnvironmentEffectRendererEvent e) {
    e.registerWeatherEffectRenderer(Identifier.fromNamespaceAndPath("noctis", "blood_rain"), new BloodRain());
  }

  /** Vanilla's rain pass (WeatherEffectRenderer.render) with a red vertex colour and no snow. */
  static final class BloodRain implements CustomWeatherEffectRenderer {
    private static final Identifier RAIN = Identifier.withDefaultNamespace("textures/environment/rain.png");
    private static final float[] SIZE_X = new float[1024], SIZE_Z = new float[1024];

    static {
      for (int z = 0; z < 32; z++)
        for (int x = 0; x < 32; x++) {
          float dx = x - 16, dz = z - 16, distance = Mth.length(dx, dz);
          SIZE_X[z * 32 + x] = -dz / distance;
          SIZE_Z[z * 32 + x] = dx / distance;
        }
    }

    @Override
    public boolean renderSnowAndRain(LevelRenderState levelRenderState, WeatherRenderState state, MultiBufferSource bufferSource, Vec3 cam) {
      int count = state.rainColumns.size();
      if (count == 0) return true;
      AbstractTexture rain = Minecraft.getInstance().getTextureManager().getTexture(RAIN);
      RenderTarget target = OutputTarget.WEATHER_TARGET.getRenderTarget();
      GpuTextureView color = target.getColorTextureView();
      GpuTextureView depth = target.getDepthTextureView();
      RenderPipeline pipeline = Minecraft.useShaderTransparency() ? RenderPipelines.WEATHER_DEPTH_WRITE : RenderPipelines.WEATHER_NO_DEPTH_WRITE;
      GpuBuffer vertexBuffer;
      GpuBuffer indexBuffer;
      VertexFormat.IndexType indexType;
      try (ByteBufferBuilder builder = ByteBufferBuilder.exactlySized(count * DefaultVertexFormat.PARTICLE.getVertexSize() * 4)) {
        BufferBuilder quads = new BufferBuilder(builder, VertexFormat.Mode.QUADS, DefaultVertexFormat.PARTICLE);
        float radiusSq = state.radius * state.radius;
        for (var c : state.rainColumns) {
          float rx = (float) (c.x() + 0.5 - cam.x), rz = (float) (c.z() + 0.5 - cam.z);
          float distanceSq = (float) Mth.lengthSquared(rx, rz);
          float alpha = Mth.lerp(Math.min(distanceSq / radiusSq, 1.0F), 1.0F, 0.5F) * state.intensity;
          int tint = ARGB.colorFromFloat(alpha, 1.0F, 0.16F, 0.2F);
          int index = (c.z() - Mth.floor(cam.z) + 16) * 32 + c.x() - Mth.floor(cam.x) + 16;
          float hx = SIZE_X[index] / 2.0F, hz = SIZE_Z[index] / 2.0F;
          float x0 = rx - hx, x1 = rx + hx, z0 = rz - hz, z1 = rz + hz;
          float y1 = (float) (c.topY() - cam.y), y0 = (float) (c.bottomY() - cam.y);
          float u0 = c.uOffset(), u1 = c.uOffset() + 1.0F;
          float v0 = c.bottomY() * 0.25F + c.vOffset(), v1 = c.topY() * 0.25F + c.vOffset();
          quads.addVertex(x0, y1, z0).setUv(u0, v0).setColor(tint).setLight(c.lightCoords());
          quads.addVertex(x1, y1, z1).setUv(u1, v0).setColor(tint).setLight(c.lightCoords());
          quads.addVertex(x1, y0, z1).setUv(u1, v1).setColor(tint).setLight(c.lightCoords());
          quads.addVertex(x0, y0, z0).setUv(u0, v1).setColor(tint).setLight(c.lightCoords());
        }
        try (MeshData mesh = quads.buildOrThrow()) {
          vertexBuffer = pipeline.getVertexFormat().uploadImmediateVertexBuffer(mesh.vertexBuffer());
          RenderSystem.AutoStorageIndexBuffer autoIndices = RenderSystem.getSequentialBuffer(mesh.drawState().mode());
          indexBuffer = autoIndices.getBuffer(mesh.drawState().indexCount());
          indexType = autoIndices.type();
        }
      }
      GpuBufferSlice transforms = RenderSystem.getDynamicUniforms()
          .writeTransform(RenderSystem.getModelViewMatrix(), new Vector4f(1.0F, 1.0F, 1.0F, 1.0F), new Vector3f(), new Matrix4f());
      try (RenderPass pass = RenderSystem.getDevice().createCommandEncoder()
          .createRenderPass(() -> "Blood Rain", color, OptionalInt.empty(), depth, OptionalDouble.empty())) {
        pass.setPipeline(pipeline);
        RenderSystem.bindDefaultUniforms(pass);
        pass.setUniform("DynamicTransforms", transforms);
        pass.bindTexture("Sampler2", Minecraft.getInstance().gameRenderer.lightmap(), RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR));
        pass.setIndexBuffer(indexBuffer, indexType);
        pass.setVertexBuffer(0, vertexBuffer);
        pass.bindTexture("Sampler0", rain.getTextureView(), rain.getSampler());
        pass.drawIndexed(0, 0, count * 6, 1);
      }
      return true;
    }
  }
}
