package br.noctis;

import com.mojang.blaze3d.ProjectionType;
import com.mojang.blaze3d.pipeline.BlendFunction;
import com.mojang.blaze3d.pipeline.ColorTargetState;
import com.mojang.blaze3d.pipeline.DepthStencilState;
import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexFormat;
import java.util.OptionalDouble;
import java.util.OptionalInt;
import net.minecraft.client.gui.navigation.ScreenRectangle;
import net.minecraft.client.gui.render.pip.PictureInPictureRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.ProjectionMatrixBuffer;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.state.gui.pip.PictureInPictureRenderState;
import net.minecraft.resources.Identifier;
import org.joml.FrustumIntersection;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.joml.Vector4f;

/**
 * Draws the relief of the world map into the picture-in-picture target of the screen (docs/ATLAS.md section 4): one pass, one pipeline, one
 * draw call per visible tile, from buffers that stay on the card. The map re-renders only when its {@link View#stamp} changes (the camera, the
 * size, a tile uploaded); a still map costs one textured quad.
 */
final class MapRenderer extends PictureInPictureRenderer<MapRenderer.View> {
  /** The relief pipeline: the vanilla position-colour shader, triangles, depth test and depth write, no culling (the skirts and the winding do not matter). */
  static final RenderPipeline PIPELINE =
      RenderPipeline.builder(RenderPipelines.MATRICES_PROJECTION_SNIPPET)
          .withLocation(Identifier.fromNamespaceAndPath("noctis", "pipeline/atlas_map"))
          .withVertexShader("core/position_color")
          .withFragmentShader("core/position_color")
          .withColorTargetState(new ColorTargetState(BlendFunction.TRANSLUCENT))
          .withVertexFormat(DefaultVertexFormat.POSITION_COLOR, VertexFormat.Mode.TRIANGLES)
          .withDepthStencilState(DepthStencilState.DEFAULT)
          .withCull(false)
          .build();

  /** What the screen hands the renderer: the area, and the scene to draw. */
  record View(int x0, int y0, int x1, int y1, float scale, ScreenRectangle scissorArea, ScreenRectangle bounds, Scene scene, long stamp) implements PictureInPictureRenderState {
    View(int x0, int y0, int x1, int y1, ScreenRectangle scissor, Scene scene, long stamp) {
      this(x0, y0, x1, y1, 1f, scissor, PictureInPictureRenderState.getBounds(x0, y0, x1, y1, scissor), scene, stamp);
    }
  }

  /** The camera and the tiles of the map being shown, and what the last draw did (for the numbers in docs/ATLAS.md). */
  static final class Scene {
    final MapCamera camera;
    final MapTiles tiles;
    final AtlasConfig.Quality quality;
    /** Counters of the last render of the picture. */
    int drawn, culled, considered, triangles;
    long drawNanos, draws, renders;

    Scene(MapCamera camera, MapTiles tiles, AtlasConfig.Quality quality) {
      this.camera = camera;
      this.tiles = tiles;
      this.quality = quality;
    }
  }

  private final ProjectionMatrixBuffer projectionBuffer = new ProjectionMatrixBuffer("noctis atlas map");
  private final Matrix4f modelView = new Matrix4f(), culling = new Matrix4f();
  private final FrustumIntersection frustum = new FrustumIntersection();
  private final Vector4f white = new Vector4f(1, 1, 1, 1);
  private final Vector3f zero = new Vector3f();
  private final Matrix4f identity = new Matrix4f();
  private long lastStamp = Long.MIN_VALUE;

  MapRenderer(MultiBufferSource.BufferSource source) {
    super(source);
  }

  @Override
  public Class<View> getRenderStateClass() {
    return View.class;
  }

  @Override
  protected boolean textureIsReadyToBlit(View state) {
    return state.stamp() == lastStamp;
  }

  @Override
  protected void renderToTexture(View state, PoseStack poseStack) {
    lastStamp = state.stamp();
    var scene = state.scene();
    var cam = scene.camera;
    long t0 = System.nanoTime();
    cam.width = Math.max(1, state.x1() - state.x0());
    cam.height = Math.max(1, state.y1() - state.y0());
    cam.touch();
    cam.update();
    // the tiles in view, nearest the target first, up to the cap
    culling.set(cam.viewProjection());
    frustum.set(culling, false);
    var eye = cam.eye();
    float px = (float) net.minecraft.client.Minecraft.getInstance().getWindow().getGuiScale();
    int cap = scene.quality == AtlasConfig.Quality.HIGH ? 220 : 150;
    int radius = Math.clamp((int) Math.ceil(cam.dist * (cam.flat ? 1.4 : 3.2) / MapMesh.TILE_BLOCKS), 2, 20);
    int ctx = Math.floorDiv((int) Math.floor(cam.x), MapMesh.TILE_BLOCKS), ctz = Math.floorDiv((int) Math.floor(cam.z), MapMesh.TILE_BLOCKS);
    var visible = scratch;
    int n = 0;
    scene.considered = scene.culled = 0;
    float ex = MapMesh.EXAGGERATION;
    outer:
    for (int ring = 0; ring <= radius; ring++) {
      for (int dz = -ring; dz <= ring; dz++)
        for (int dx = -ring; dx <= ring; dx++) {
          if (Math.max(Math.abs(dx), Math.abs(dz)) != ring) continue;
          int tx = ctx + dx, tz = ctz + dz;
          scene.considered++;
          float minX = tx * MapMesh.TILE_BLOCKS, minZ = tz * MapMesh.TILE_BLOCKS;
          var tile = scene.tiles.get(tx, tz);
          float minY = tile != null && tile.ready() ? tile.minY : 0, maxY = tile != null && tile.ready() ? tile.maxY : 140;
          if (!frustum.testAab(minX, minY * ex, minZ, minX + MapMesh.TILE_BLOCKS, maxY * ex, minZ + MapMesh.TILE_BLOCKS)) {
            scene.culled++;
            continue;
          }
          float cx = minX + MapMesh.TILE_BLOCKS / 2f - eye.x, cz = minZ + MapMesh.TILE_BLOCKS / 2f - eye.z, cy = (minY + maxY) / 2f * ex - eye.y;
          int step = MapMesh.lodFor(tileScreenPixels(cam, (float) Math.sqrt(cx * cx + cy * cy + cz * cz)) * px, scene.quality);
          int prio = ring * 10 + Math.abs(dx) + Math.abs(dz);
          tile = scene.tiles.want(tx, tz, step, prio);
          if (tile != null && tile.vb != null && tile.indexCount > 0) {
            if (n < visible.length) visible[n++] = tile;
            if (n >= cap) break outer;
          }
        }
    }
    int tris = 0;
    var device = RenderSystem.getDevice();
    RenderSystem.setProjectionMatrix(projectionBuffer.getBuffer(cam.projection()), cam.flat ? ProjectionType.ORTHOGRAPHIC : ProjectionType.PERSPECTIVE);
    cam.modelView(modelView);
    var transforms = RenderSystem.getDynamicUniforms().writeTransform(modelView, white, zero, identity);
    var color = RenderSystem.outputColorTextureOverride;
    var depth = RenderSystem.outputDepthTextureOverride;
    if (color == null || depth == null) return;
    try (var pass = device.createCommandEncoder().createRenderPass(() -> "noctis atlas map", color, OptionalInt.empty(), depth, OptionalDouble.empty())) {
      pass.setPipeline(PIPELINE);
      RenderSystem.bindDefaultUniforms(pass);
      pass.setUniform("DynamicTransforms", transforms);
      for (int i = 0; i < n; i++) {
        var t = visible[i];
        pass.setVertexBuffer(0, t.vb);
        pass.setIndexBuffer(t.ib, VertexFormat.IndexType.SHORT);
        pass.drawIndexed(0, 0, t.indexCount, 1);
        tris += t.indexCount / 3;
        visible[i] = null;
      }
    }
    scene.drawn = n;
    scene.triangles = tris;
    scene.draws += n;
    scene.renders++;
    scene.drawNanos += System.nanoTime() - t0;
  }

  /** Scratch list of the tiles of one render, so nothing is allocated for it. */
  private final MapTiles.Tile[] scratch = new MapTiles.Tile[256];

  /** About how many screen pixels one tile spans at a distance: the detail follows it. */
  static double tileScreenPixels(MapCamera cam, float distance) {
    if (cam.flat) return MapMesh.TILE_BLOCKS * cam.height / (cam.dist * 1.2f);
    return MapMesh.TILE_BLOCKS * cam.height / (2f * Math.max(1f, distance) * (float) Math.tan(Math.toRadians(cam.fov / 2)));
  }

  @Override
  protected String getTextureLabel() {
    return "noctis atlas map";
  }

  @Override
  public void close() {
    projectionBuffer.close();
    super.close();
  }
}
