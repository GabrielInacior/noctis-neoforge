package br.noctis;

/**
 * Where a discovered structure stands and how it is turned, in one int (docs/ATLAS.md section 13): what the server knows from the structure start and
 * the client needs to put the miniature on the map. Pure arithmetic, no client imports.
 *
 * <pre>
 *  bits 0-1    turn: quarter turns clockwise seen from above (the start piece's Rotation: 0 none, 1 clockwise 90, 2 180, 3 counter clockwise 90)
 *  bit  2      mirror: the structure is flipped east to west before it turns (the jigsaw structures never are; the flag is carried so the maths is complete)
 *  bit  3      known: the server sent a pose (0 means "no pose": the miniature stands on the relief, turned north)
 *  bits 4-11   offset x of the start piece's centre from the place's centre, blocks, plus 128
 *  bits 12-19  offset z, the same
 *  bits 20-31  world y of the template's lowest layer, plus 64 (so -64 to 4031)
 * </pre>
 *
 * A template turned by {@code turn} quarter turns maps a point {@code (x, z)} measured from the turning point (x east, z south) to {@code (-z, x)} for one turn,
 * {@code (-x, -z)} for two and {@code (z, -x)} for three: the same as {@code StructureTemplate} does for {@code Rotation.CLOCKWISE_90} and so on.
 */
final class MiniPose {
  private MiniPose() {}

  static final int NONE = 0;

  static int pack(int turn, boolean mirror, int ox, int oz, int y0) {
    return (turn & 3) | (mirror ? 4 : 0) | 8 | (Math.clamp(ox, -128, 127) + 128) << 4 | (Math.clamp(oz, -128, 127) + 128) << 12 | (Math.clamp(y0 + 64, 0, 4095)) << 20;
  }

  static boolean known(int p) {
    return (p & 8) != 0;
  }

  static int turn(int p) {
    return p & 3;
  }

  static boolean mirror(int p) {
    return (p & 4) != 0;
  }

  static int ox(int p) {
    return (p >>> 4 & 255) - 128;
  }

  static int oz(int p) {
    return (p >>> 12 & 255) - 128;
  }

  static int y0(int p) {
    return (p >>> 20) - 64;
  }

  /** The east part of a point {@code (x, z)} measured from the turning point once mirrored (x flipped) and turned. */
  static float rx(float x, float z, int turn, boolean mirror) {
    float mx = mirror ? -x : x;
    return switch (turn & 3) {
      case 1 -> -z;
      case 2 -> -mx;
      case 3 -> z;
      default -> mx;
    };
  }

  /** The south part, the same transform. */
  static float rz(float x, float z, int turn, boolean mirror) {
    float mx = mirror ? -x : x;
    return switch (turn & 3) {
      case 1 -> mx;
      case 2 -> -z;
      case 3 -> -mx;
      default -> z;
    };
  }

  /** Which way a wall faces in the world after the turn: 0 west, 1 north, 2 east, 3 south, from the side it faced in the template. */
  static int face(int face, int turn, boolean mirror) {
    // the outward normal of each face: west (-1,0), north (0,-1), east (1,0), south (0,1)
    float nx = face == 0 ? -1 : face == 2 ? 1 : 0, nz = face == 1 ? -1 : face == 3 ? 1 : 0;
    float wx = rx(nx, nz, turn, mirror), wz = rz(nx, nz, turn, mirror);
    return wx < -0.5f ? 0 : wx > 0.5f ? 2 : wz < -0.5f ? 1 : 3;
  }
}
