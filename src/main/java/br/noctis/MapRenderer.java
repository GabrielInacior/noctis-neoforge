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

  /** The water pipeline: the same shader, blended, depth tested but not written, so the sheets of water show the bed and the walls under them and never hide each other. */
  static final RenderPipeline WATER =
      RenderPipeline.builder(RenderPipelines.MATRICES_PROJECTION_SNIPPET)
          .withLocation(Identifier.fromNamespaceAndPath("noctis", "pipeline/atlas_map_water"))
          .withVertexShader("core/position_color")
          .withFragmentShader("core/position_color")
          .withColorTargetState(new ColorTargetState(BlendFunction.TRANSLUCENT))
          .withVertexFormat(DefaultVertexFormat.POSITION_COLOR, VertexFormat.Mode.TRIANGLES)
          .withDepthStencilState(new DepthStencilState(com.mojang.blaze3d.platform.CompareOp.LESS_THAN_OR_EQUAL, false))
          .withCull(false)
          .build();

  /** The real-block tiles of the 3D map (docs/MAP3D.md) as 16 byte vertices, the path for where the packed one does not work. */
  static final RenderPipeline VOXEL = vertices("atlas_map3d");

  private static RenderPipeline vertices(String name) {
    return RenderPipeline.builder(RenderPipelines.MATRICES_PROJECTION_SNIPPET)
        .withLocation(Identifier.fromNamespaceAndPath("noctis", "pipeline/" + name))
        .withVertexShader(Identifier.fromNamespaceAndPath("noctis", "core/map3d"))
        .withFragmentShader(Identifier.fromNamespaceAndPath("noctis", "core/map3d"))
        .withColorTargetState(new ColorTargetState(BlendFunction.TRANSLUCENT))
        .withVertexFormat(DefaultVertexFormat.POSITION_COLOR, VertexFormat.Mode.QUADS)
        .withDepthStencilState(DepthStencilState.DEFAULT)
        .withCull(false)
        .build();
  }

  /** The same tiles from a texel buffer, 8 bytes a quad and no vertex buffer (vertex pulling, as the game draws its clouds). */
  static final RenderPipeline VOXEL_PACKED = packed("atlas_map3d_packed");

  private static RenderPipeline packed(String name) {
    return RenderPipeline.builder(RenderPipelines.MATRICES_PROJECTION_SNIPPET)
        .withLocation(Identifier.fromNamespaceAndPath("noctis", "pipeline/" + name))
        .withVertexShader(Identifier.fromNamespaceAndPath("noctis", "core/map3dq"))
        .withFragmentShader(Identifier.fromNamespaceAndPath("noctis", "core/map3d"))
        .withColorTargetState(ColorTargetState.DEFAULT)
        .withVertexFormat(DefaultVertexFormat.EMPTY, VertexFormat.Mode.QUADS)
        .withUniform("Quads", com.mojang.blaze3d.shaders.UniformType.TEXEL_BUFFER, com.mojang.blaze3d.textures.TextureFormat.RGBA8)
        .withDepthStencilState(DepthStencilState.DEFAULT)
        .withCull(false)
        .build();
  }

  /** The most quads of one tile the packed path can hold (two texels each); 0 when its shader does not work here. {@code -Dnoctis.map3d.expanded} forces 0. */
  static int packedQuads() {
    if (Boolean.getBoolean("noctis.map3d.expanded")) return 0;
    try {
      if (maxTexels < 0) maxTexels = org.lwjgl.opengl.GL11.glGetInteger(0x8C2B); // GL_MAX_TEXTURE_BUFFER_SIZE
      return RenderSystem.getDevice().precompilePipeline(VOXEL_PACKED).isValid() ? maxTexels / 2 : 0;
    } catch (RuntimeException e) {
      return 0;
    }
  }

  private static int maxTexels = -1;
  private final Vector3f offset = new Vector3f();
  private final Matrix4f corner = new Matrix4f();

  /** Set by the preview benchmark: the time the card spends in the map's pass, by a timer query that stalls the frame to read it. */
  static boolean profile;
  static long gpuNanos, gpuPasses;
  private static int query;

  private static void timeStart() {
    if (!profile) return;
    if (query == 0) query = org.lwjgl.opengl.GL15.glGenQueries();
    org.lwjgl.opengl.GL15.glBeginQuery(0x88BF, query); // GL_TIME_ELAPSED
  }

  private static void timeEnd() {
    if (!profile) return;
    org.lwjgl.opengl.GL15.glEndQuery(0x88BF);
    gpuNanos += org.lwjgl.opengl.GL33.glGetQueryObjecti64(query, 0x8866); // GL_QUERY_RESULT
    gpuPasses++;
  }

  /** How long a tile takes to rise out of the ground when it first comes to the map, in milliseconds. */
  static final long RISE_MS = 420;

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
    /** The models of the structures and how the frame picked them (set by the screen; null or empty draws none). */
    MiniPlace.Layer layer = MiniPlace.Layer.EMPTY;
    /** The real-block tiles, or null for the column relief. */
    VoxelTiles voxels;
    final MiniPlace.Stats minis = new MiniPlace.Stats();
    /** Counters of the last render of the picture. */
    int drawn, culled, considered, triangles;
    /** True when a tile was still rising at the last render: the picture must be drawn again next frame. */
    boolean animating;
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
  private final Matrix4f rise = new Matrix4f();
  private final Vector4f fade = new Vector4f(1, 1, 1, 1);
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
    if (scene.voxels != null) {
      renderVoxels(state, scene, cam, px);
      scene.renders++;
      scene.drawNanos += System.nanoTime() - t0;
      return;
    }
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
          if (tile != null && tile.vb != null && tile.indexCount + tile.waterCount > 0) {
            if (n < visible.length) visible[n++] = tile;
            if (n >= cap) break outer;
          }
        }
    }
    int tris = 0;
    boolean rising = false;
    var device = RenderSystem.getDevice();
    RenderSystem.setProjectionMatrix(projectionBuffer.getBuffer(cam.projection()), cam.flat ? ProjectionType.ORTHOGRAPHIC : ProjectionType.PERSPECTIVE);
    cam.modelView(modelView);
    var transforms = RenderSystem.getDynamicUniforms().writeTransform(modelView, white, zero, identity);
    var color = RenderSystem.outputColorTextureOverride;
    var depth = RenderSystem.outputDepthTextureOverride;
    if (color == null || depth == null) return;
    long now = System.nanoTime();
    int modelCount = prepareModels(scene, now);
    // a tile that is new rises from its own floor: its transform is written before the pass opens (a uniform cannot be written inside one)
    for (int i = 0; i < n; i++) {
      var t = visible[i];
      slices[i] = null;
      float grow = Math.min(1f, (now - t.bornAt) / (RISE_MS * 1_000_000f));
      if (grow < 1f && t.bornAt != 0) {
        rising = true;
        float e = 1f - (1f - grow) * (1f - grow);
        rise.set(modelView).translate(0, t.minY * (1f - e), 0).scale(1, Math.max(0.02f, e), 1);
        slices[i] = RenderSystem.getDynamicUniforms().writeTransform(rise, fade.set(1, 1, 1, e), zero, identity);
      }
    }
    timeStart();
    try (var pass = device.createCommandEncoder().createRenderPass(() -> "noctis atlas map", color, OptionalInt.empty(), depth, OptionalDouble.empty())) {
      // the land first, then the models of the structures, then the water over it
      for (int w = 0; w < 2; w++) {
        if (w == 1 && modelCount > 0) {
          pass.setPipeline(PIPELINE);
          RenderSystem.bindDefaultUniforms(pass);
          for (int i = 0; i < modelCount; i++) {
            var e = modelEntry[i];
            pass.setUniform("DynamicTransforms", modelSlice[i]);
            pass.setVertexBuffer(0, e.vb);
            pass.setIndexBuffer(e.ib, VertexFormat.IndexType.INT);
            pass.drawIndexed(0, 0, e.indexCount, 1);
            tris += e.indexCount / 3;
            scene.minis.triangles += e.indexCount / 3;
            scene.minis.draws++;
            modelEntry[i] = null;
          }
        }
        pass.setPipeline(w == 0 ? PIPELINE : WATER);
        RenderSystem.bindDefaultUniforms(pass);
        pass.setUniform("DynamicTransforms", transforms);
        for (int i = 0; i < n; i++) {
          var t = visible[i];
          int count = w == 0 ? t.indexCount : t.waterCount;
          if (count <= 0) continue;
          if (slices[i] != null) pass.setUniform("DynamicTransforms", slices[i]);
          pass.setVertexBuffer(0, t.vb);
          pass.setIndexBuffer(t.ib, VertexFormat.IndexType.INT);
          pass.drawIndexed(0, w == 0 ? 0 : t.indexCount, count, 1);
          tris += count / 3;
          if (slices[i] != null) pass.setUniform("DynamicTransforms", transforms);
        }
      }
    }
    timeEnd();
    for (int i = 0; i < n; i++) visible[i] = null;
    scene.animating = rising || scene.minis.pending > 0;
    scene.drawn = n;
    scene.triangles = tris;
    scene.draws += n * 2;
    scene.renders++;
    scene.drawNanos += System.nanoTime() - t0;
  }

  /** The real world: the tiles of the quadtree that are in view, each drawn without the side faces the eye cannot see. */
  private void renderVoxels(View state, Scene scene, MapCamera cam, float guiScale) {
    var voxels = scene.voxels;
    var eye = cam.eye();
    var mc = net.minecraft.client.Minecraft.getInstance();
    double pixels = cam.height * guiScale / (2 * Math.tan(Math.toRadians(cam.fov / 2)));
    double fine = (scene.quality == AtlasConfig.Quality.HIGH ? 1.3 : 2.2) * 100 / AtlasConfig.get(AtlasConfig.MAP_DETAIL, 100);
    double radius = Math.min(cam.dist * 3.2, scene.quality == AtlasConfig.Quality.HIGH ? 3600 : 2400);
    voxels.packedQuads = packedQuads();
    voxels.select(frustum, eye.x, eye.y, eye.z, cam.x, cam.z, radius, pixels, fine);
    var color = RenderSystem.outputColorTextureOverride;
    var depth = RenderSystem.outputDepthTextureOverride;
    if (color == null || depth == null) return;
    RenderSystem.setProjectionMatrix(projectionBuffer.getBuffer(cam.projection()), ProjectionType.PERSPECTIVE);
    cam.modelView(modelView);
    int n = voxels.visible.size(), most = 0;
    if (voxelSlices.length < n) voxelSlices = new com.mojang.blaze3d.buffers.GpuBufferSlice[n * 2];
    for (int i = 0; i < n; i++) {
      var t = voxels.visible.get(i);
      float side = VoxelMesh.tileBlocks(t.level);
      placeModel.set(modelView).translate(t.tx * side, 0, t.tz * side);
      // the tile's corner, for the tint patches of a giant canopy (map3d.fsh)
      corner.identity().m20((t.tx * side) % 4096).m22((t.tz * side) % 4096);
      voxelSlices[i] = RenderSystem.getDynamicUniforms().writeTransform(placeModel, white, offset.set(t.step, t.lo, t.step), corner);
      most = Math.max(most, t.first[VoxelMesh.FACES]);
    }
    int modelCount = prepareModels(scene, System.nanoTime());
    var quads = RenderSystem.getSequentialBuffer(VertexFormat.Mode.QUADS);
    var indices = most == 0 ? null : quads.getBuffer(most * 6);
    int tris = 0, draws = 0;
    timeStart();
    try (var pass = RenderSystem.getDevice().createCommandEncoder().createRenderPass(() -> "noctis atlas map 3d", color, OptionalInt.empty(), depth, OptionalDouble.empty())) {
      if (indices != null) {
        pass.setIndexBuffer(indices, quads.type());
        RenderPipeline bound = null;
        for (int i = 0; i < n; i++) {
          var t = voxels.visible.get(i);
          float side = VoxelMesh.tileBlocks(t.level), x0 = t.tx * side, z0 = t.tz * side;
          var want = t.packed ? VOXEL_PACKED : VOXEL;
          if (bound != want) {
            pass.setPipeline(want);
            RenderSystem.bindDefaultUniforms(pass);
            bound = want;
            // one buffer for every packed tile, bound once: binding one a tile cost the driver 10 us a draw
            if (t.packed) pass.setUniform("Quads", voxels.quadBuffer);
          }
          pass.setUniform("DynamicTransforms", voxelSlices[i]);
          int base = t.packed ? t.at : 0;
          if (!t.packed) pass.setVertexBuffer(0, t.vb);
          int from = 0, to = 0;
          for (int f = 0; f < VoxelMesh.FACES; f++) {
            boolean seen = switch (f) {
              case VoxelMesh.WEST -> eye.x < x0 + side;
              case VoxelMesh.EAST -> eye.x > x0;
              case VoxelMesh.NORTH -> eye.z < z0 + side;
              case VoxelMesh.SOUTH -> eye.z > z0;
              default -> true;
            };
            // neighbouring ranges that are both drawn become one call
            if (seen && to == t.first[f]) to = t.first[f + 1];
            else if (seen) {
              if (to > from) {
                pass.drawIndexed((base + from) * 4, 0, (to - from) * 6, 1);
                draws++;
                tris += (to - from) * 2;
              }
              from = t.first[f];
              to = t.first[f + 1];
            }
          }
          if (to > from) {
            pass.drawIndexed((base + from) * 4, 0, (to - from) * 6, 1);
            draws++;
            tris += (to - from) * 2;
          }
        }
      }
      if (modelCount > 0) {
        pass.setPipeline(PIPELINE);
        RenderSystem.bindDefaultUniforms(pass);
        for (int i = 0; i < modelCount; i++) {
          var e = modelEntry[i];
          pass.setUniform("DynamicTransforms", modelSlice[i]);
          pass.setVertexBuffer(0, e.vb);
          pass.setIndexBuffer(e.ib, VertexFormat.IndexType.INT);
          pass.drawIndexed(0, 0, e.indexCount, 1);
          tris += e.indexCount / 3;
          scene.minis.triangles += e.indexCount / 3;
          scene.minis.draws++;
          modelEntry[i] = null;
        }
      }
    }
    timeEnd();
    scene.animating = voxels.busy || scene.minis.pending > 0;
    scene.drawn = n;
    scene.triangles = tris;
    scene.draws += draws;
  }

  private com.mojang.blaze3d.buffers.GpuBufferSlice[] voxelSlices = new com.mojang.blaze3d.buffers.GpuBufferSlice[64];

  /** The models of this render: the mesh and the transform of each, written before the pass opens (a uniform cannot be written inside one). */
  private final MapMinis.Entry[] modelEntry = new MapMinis.Entry[96];
  private final com.mojang.blaze3d.buffers.GpuBufferSlice[] modelSlice = new com.mojang.blaze3d.buffers.GpuBufferSlice[96];
  private final Matrix4f placeModel = new Matrix4f();
  /** How far a model is lifted off the plane it stands on, blocks: enough that its faces never share a plane with the relief columns of the real structure under it. */
  static final float LIFT = 0.45f;

  /** Looks up (and builds, a few a frame) the meshes of the models the screen picked and writes their transforms. Returns how many will be drawn. */
  private int prepareModels(Scene scene, long now) {
    var st = scene.minis;
    st.pending = st.drawn = st.full = st.coarse = st.block = st.triangles = st.draws = 0;
    var layer = scene.layer;
    if (layer == null || layer.pickN == 0) return 0;
    var cache = scene.tiles.minis;
    cache.frame++;
    cache.buildsLeft = MapMinis.Cache.BUILDS_PER_RENDER;
    float ex = scene.camera.ex;
    int m = 0;
    for (int k = 0; k < layer.pickN && m < modelEntry.length; k++) {
      var p = layer.items[layer.pick[k]];
      var e = cache.get(p.mini, p.turn, p.mirror, p.lod);
      p.shown = false;
      if (e == null) {
        st.pending++;
        continue;
      }
      if (e.vb == null || e.indexCount == 0) continue;
      float s = p.scale();
      placeModel.set(modelView).translate((float) p.x, (p.base + LIFT) * ex, (float) p.z).scale(s, s * ex * MiniPlace.VS, s);
      modelSlice[m] = RenderSystem.getDynamicUniforms().writeTransform(placeModel, white, zero, identity);
      modelEntry[m++] = e;
      p.shown = true;
      st.drawn++;
      if (p.lod == MiniPick.FULL) st.full++;
      else if (p.lod == MiniPick.COARSE) st.coarse++;
      else st.block++;
    }
    st.renders++;
    return m;
  }

  /** Scratch list of the tiles of one render, so nothing is allocated for it. */
  private final MapTiles.Tile[] scratch = new MapTiles.Tile[256];
  private final com.mojang.blaze3d.buffers.GpuBufferSlice[] slices = new com.mojang.blaze3d.buffers.GpuBufferSlice[256];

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
