package br.noctis;

import java.util.TreeMap;

/**
 * Where each tile's quads sit in the one texel buffer of the 3D map (docs/MAP3D.md): a first-fit allocator over {@code capacity} units with
 * neighbouring holes joined again. One buffer for all tiles means it is bound once a frame and not once a tile. Pure arithmetic.
 */
final class VoxelArena {
  /** Start of each hole to its length. */
  private final TreeMap<Integer, Integer> holes = new TreeMap<>();
  private int capacity, used;

  VoxelArena(int capacity) {
    this.capacity = capacity;
    holes.put(0, capacity);
  }

  int capacity() {
    return capacity;
  }

  int used() {
    return used;
  }

  /** The start of {@code n} free units, or -1 when no hole is long enough. */
  int alloc(int n) {
    if (n <= 0) throw new IllegalArgumentException("size " + n);
    for (var e : holes.entrySet()) {
      int at = e.getKey(), len = e.getValue();
      if (len < n) continue;
      holes.remove(at);
      if (len > n) holes.put(at + n, len - n);
      used += n;
      return at;
    }
    return -1;
  }

  /** Gives back what {@link #alloc} returned. */
  void free(int at, int n) {
    var below = holes.floorEntry(at);
    var above = holes.ceilingEntry(at);
    if (n <= 0 || at < 0 || at + n > capacity || below != null && below.getKey() + below.getValue() > at || above != null && at + n > above.getKey())
      throw new IllegalStateException("freeing " + n + " at " + at + " twice or out of range");
    used -= n;
    if (above != null && at + n == above.getKey()) {
      n += above.getValue();
      holes.remove(above.getKey());
    }
    if (below != null && below.getKey() + below.getValue() == at) {
      at = below.getKey();
      n += below.getValue();
    }
    holes.put(at, n);
  }

  /** Makes the arena longer; what is allocated stays where it is. */
  void grow(int to) {
    if (to <= capacity) return;
    int old = capacity;
    capacity = to;
    used += to - old;
    free(old, to - old);
  }
}
