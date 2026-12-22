package br.noctis;

import java.util.List;

/**
 * Where the structure models stand on the map (docs/ATLAS.md section 13): the placed models of a view and the rules that put a discovered place on the relief.
 * Pure of client imports, so a GameTest runs it. {@link MapMinis} holds what lives on the card.
 */
final class MiniPlace {
  private MiniPlace() {}

  /** A model placed on the map: where its turning point is in the world, how it is turned, and the height of the plane it stands on. The state below is the screen's, set each frame. */
  static final class Placed {
    final MiniData.Mini mini;
    final double x, z;
    final float base;
    final int turn;
    final boolean mirror;
    /** What this frame draws ({@link MiniPick#SKIP}, BLOCK or FULL), the size on the screen in GUI pixels, and whether the mesh was on the card when it was drawn. */
    byte lod;
    float pixels;
    boolean shown;

    Placed(MiniData.Mini mini, double x, double z, float base, int turn, boolean mirror) {
      this.mini = mini;
      this.x = x;
      this.z = z;
      this.base = base;
      this.turn = turn;
      this.mirror = mirror;
    }

    /** The scale of the model on the map: a small structure is drawn a little larger than life so it reads (a shrine of 17 blocks is a speck beside a castle of 120). */
    float scale() {
      return scaleFor(mini.extent());
    }

    /** The height above the plane of the highest point the model draws at this level of detail, blocks, before the scale. */
    float topNow() {
      return (lod >= MiniPick.COARSE ? mini.maxHeight() : Math.max(mini.blockHeight(), mini.maxHeight() * 0.5f)) * scale() * VS;
    }
  }

  /** The enlargement of a model of this footprint: 1 from {@link #FULL_SIZE} blocks up, more below, never more than twice. */
  static float scaleFor(int extent) {
    return extent >= FULL_SIZE ? 1f : Math.min(2f, 1f + (FULL_SIZE - extent) / (float) FULL_SIZE * 1.1f);
  }

  static final int FULL_SIZE = 40;
  /** Heights of a model are drawn at this share of the height of the relief (which is exaggerated by {@link MapMesh#EXAGGERATION}): a tower still stands out of the land and a castle does not become a wall of bars. */
  static final float VS = 0.8f;

  /** The models of the current view, with the scratch arrays of the renderer (so a frame allocates nothing). */
  static final class Layer {
    final Placed[] items;
    final int n;
    final int version;
    final float[] dist2;
    final byte[] lod;
    final long[] keys;
    /** What the frame picked (indices into items, nearest first) and how many. */
    final int[] pick;
    int pickN;

    Layer(List<Placed> list, int version) {
      this.items = list.toArray(new Placed[0]);
      this.n = items.length;
      this.version = version;
      this.dist2 = new float[n];
      this.lod = new byte[n];
      this.keys = new long[n];
      this.pick = new int[n];
    }

    static final Layer EMPTY = new Layer(List.of(), 0);

    /** The placed model of a site (the index in the merged list of places), or null. */
  }

  /** Counters of the last render of the layer, for the logs and docs/ATLAS.md. */
  static final class Stats {
    int placed, drawn, full, coarse, block, skipped, culled, triangles, draws, pending;
    long renders, nanos;

    void reset() {
      placed = drawn = full = coarse = block = skipped = culled = triangles = draws = pending = 0;
    }
  }

  /**
   * The ground height (blocks) a miniature without a pose from the server stands on: the median of the relief round its footprint, so the roof of
   * the real structure (which the relief also holds) does not lift it. {@code known} says whether a sample exists at a lattice cell.
   */
  static float ringBase(java.util.function.IntBinaryOperator sample, double x, double z, int radius, float fallback) {
    int[] h = new int[8];
    int n = 0;
    for (int k = 0; k < 8; k++) {
      double a = k * Math.PI / 4;
      int s = sample.applyAsInt(Math.floorDiv((int) Math.round(x + Math.cos(a) * radius), MapSample.STEP), Math.floorDiv((int) Math.round(z + Math.sin(a) * radius), MapSample.STEP));
      if (MapSample.known(s) && !MapSample.water(s)) h[n++] = MapSample.height(s);
    }
    if (n == 0) return fallback;
    java.util.Arrays.sort(h, 0, n);
    return h[n / 2];
  }

  /**
   * The model of a discovered place for the current world: placed at its pose. A model of a real template with no pose is not placed (null: only its icon and name show) because it
   * could be turned the wrong way; a generic model of a vanilla type (no orientation of its own) stands on the relief. Null also when the place has no model.
   */
  static Placed place(MiniData.Library lib, AtlasPlaces.Site site, java.util.function.IntBinaryOperator sample) {
    var mini = lib.find(site.place().id());
    if (mini == null) return null;
    int pose = site.pose();
    boolean known = MiniPose.known(pose);
    // a model of a real template is built in one orientation: with no pose from the server it could stand turned the wrong way, so it is not drawn (the icon and the name are) until the pose arrives; the server retries when the chunk loads
    if (mini.surface() && !known) return null;
    // the pose is measured from the key of the atlas, which is the centre of the structure's box; a named place carries its own settlement centre
    int kx = site.atlasKey() != 0 ? Atlas.packX(site.atlasKey()) : site.x(), kz = site.atlasKey() != 0 ? Atlas.packZ(site.atlasKey()) : site.z();
    double x = kx + (known ? MiniPose.ox(pose) : 0) + 0.5, z = kz + (known ? MiniPose.oz(pose) : 0) + 0.5;
    float base;
    if (known && mini.surface()) base = MiniPose.y0(pose) + mini.ground() + 1;
    else base = ringBase(sample, x, z, mini.extent() / 2 + 6, site.y() >= 0 ? site.y() : 64);
    return new Placed(mini, x, z, base, known ? MiniPose.turn(pose) : 0, known && MiniPose.mirror(pose));
  }
}
