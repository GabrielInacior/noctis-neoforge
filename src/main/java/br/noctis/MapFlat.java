package br.noctis;

import java.util.function.IntBinaryOperator;

/**
 * The flat map (quality LOW, and the fallback): one picture of 64 by 64 pixels per tile, a pixel for every lattice cell (two blocks), the same
 * colours and the same light as the relief, so the two modes agree. Pure, run on the worker thread.
 */
final class MapFlat {
  private MapFlat() {}

  static final int SIZE = MapMesh.TILE_CELLS;

  /** ARGB pixels, row by row from the north west corner. Unexplored cells are fog; the light uses the height of the neighbours across the tile edge too. */
  static int[] render(IntBinaryOperator at, int tx, int tz) {
    int ox = tx * SIZE, oz = tz * SIZE;
    var out = new int[SIZE * SIZE];
    for (int j = 0; j < SIZE; j++)
      for (int i = 0; i < SIZE; i++) {
        int s = at.applyAsInt(ox + i, oz + j);
        if (!MapSample.known(s)) {
          out[j * SIZE + i] = 0; // transparent: the haze of the screen shows, no tile outline
          continue;
        }
        int h = MapSample.height(s) + (MapSample.canopy(s) ? MapMesh.CANOPY_LIFT : 0);
        float hx0 = neighbour(at, ox + i - 1, oz + j, h), hx1 = neighbour(at, ox + i + 1, oz + j, h);
        float hz0 = neighbour(at, ox + i, oz + j - 1, h), hz1 = neighbour(at, ox + i, oz + j + 1, h);
        float dx = (hx1 - hx0) / (2 * MapSample.STEP) * MapMesh.EXAGGERATION, dz = (hz1 - hz0) / (2 * MapSample.STEP) * MapMesh.EXAGGERATION;
        int light = MapSample.water(s) ? 256 : MapMesh.light(dx, dz);
        int c = MapSample.lit(MapSample.base(s), light);
        // a cell with unexplored neighbours fades to the fog
        int unknown = 0;
        if (!MapSample.known(at.applyAsInt(ox + i - 1, oz + j))) unknown++;
        if (!MapSample.known(at.applyAsInt(ox + i + 1, oz + j))) unknown++;
        if (!MapSample.known(at.applyAsInt(ox + i, oz + j - 1))) unknown++;
        if (!MapSample.known(at.applyAsInt(ox + i, oz + j + 1))) unknown++;
        out[j * SIZE + i] = unknown == 0 ? c : MapSample.mix(c, MapMesh.FOG, unknown * 18);
      }
    return out;
  }

  private static float neighbour(IntBinaryOperator at, int lx, int lz, float own) {
    int s = at.applyAsInt(lx, lz);
    return MapSample.known(s) ? MapSample.height(s) + (MapSample.canopy(s) ? MapMesh.CANOPY_LIFT : 0) : own;
  }
}
