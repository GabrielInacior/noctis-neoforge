package br.noctis;

/**
 * The rules that put names on the map without overprinting each other or the icons (docs/ATLAS.md section 4, "Label declutter"): the places a name may take
 * round its icon, the rectangle test, the short form of a long name for a far view and the key that decides who is placed first. Pure arithmetic with no client
 * imports, so a GameTest runs it; {@link MapScreen} owns the arrays and the drawing.
 */
final class MapLabels {
  private MapLabels() {}

  /** Height of a name's plate in pixels, and the slack kept round it. */
  static final int HEIGHT = 11, PAD = 2;
  /** The slots round an icon in the order they are tried: right, left, above, below (all touching the icon), then the four corners, a few pixels away and joined to the icon by a thin line. */
  static final int SLOTS = 8, FIRST_LEADER = 4;
  /** The longest short name, in characters. */
  static final int SHORT_MAX = 26;

  /**
   * The top left corner of a name of width {@code w} in slot {@code k} for an icon centred on ({@code cx}, {@code cy}) with a radius of {@code r} pixels: {@code out[0]} is x
   * and {@code out[1]} is the y of the text.
   */
  static void slot(int k, int cx, int cy, int r, int w, int[] out) {
    int ty = cy - 4;
    switch (k) {
      case 0 -> {
        out[0] = cx + r;
        out[1] = ty;
      }
      case 1 -> {
        out[0] = cx - r - w;
        out[1] = ty;
      }
      case 2 -> {
        out[0] = cx - w / 2;
        out[1] = cy - r - 10;
      }
      case 3 -> {
        out[0] = cx - w / 2;
        out[1] = cy + r + 1;
      }
      case 4 -> {
        out[0] = cx + r + 5;
        out[1] = cy - r - 12;
      }
      case 5 -> {
        out[0] = cx + r + 5;
        out[1] = cy + r + 3;
      }
      case 6 -> {
        out[0] = cx - r - 5 - w;
        out[1] = cy - r - 12;
      }
      default -> {
        out[0] = cx - r - 5 - w;
        out[1] = cy + r + 3;
      }
    }
  }

  /** Whether a slot is joined to its icon by a line. */
  static boolean leader(int k) {
    return k >= FIRST_LEADER;
  }

  /**
   * Whether the plate at ({@code x}, {@code y}) of width {@code w} overlaps one of the {@code n} ints of {@code taken} (rectangles as x0, y0, x1, y1) other than the ones
   * owned by marker {@code self} ({@code owner[k / 4]}, -1 for a plate of a name). The plate is grown by {@link #PAD} sideways and by one pixel up and down.
   */
  static boolean clash(int[] taken, int[] owner, int n, int self, int x, int y, int w) {
    for (int k = 0; k < n; k += 4) {
      if (owner[k >> 2] == self) continue;
      if (x - PAD < taken[k + 2] && x + w + PAD > taken[k] && y - 1 < taken[k + 3] && y + HEIGHT - 1 > taken[k + 1]) return true;
    }
    return false;
  }

  /**
   * The short form of a name for a far view: what comes before " of " ("Castle Vharndale of the Ashen Court" is "Castle Vharndale"), cut at a word with an ellipsis
   * when it is still longer than {@link #SHORT_MAX}. The proper name is never dropped: it is always in the first words. A name with no such clause comes back as it is.
   */
  static String shorten(String name) {
    if (name == null) return "";
    int of = name.indexOf(" of ");
    String s = of > 3 ? name.substring(0, of) : name;
    if (s.length() <= SHORT_MAX) return s;
    int cut = s.lastIndexOf(' ', SHORT_MAX - 1);
    return (cut > 6 ? s.substring(0, cut) : s.substring(0, SHORT_MAX - 1)) + "\u2026";
  }

  /**
   * The order names are placed in: a higher rank first, then nearer the middle of the screen, then the marker's index. The hovered marker (rank 255) goes before everything.
   * Lower numbers first.
   */
  static long key(int rank, int centre2, int index) {
    return (long) (255 - Math.clamp(rank, 0, 255)) << 40 | (long) Math.min(0xfffff, centre2) << 14 | index & 0x3fff;
  }

  static int index(long key) {
    return (int) (key & 0x3fff);
  }

  /** The point of the plate's edge nearest to an icon at ({@code cx}, {@code cy}), for the end of a leader line. */
  static void leaderEnd(int cx, int cy, int x, int y, int w, int[] out) {
    out[0] = Math.clamp(cx, x, x + w);
    out[1] = Math.clamp(cy, y, y + HEIGHT - 2);
  }
}
