package br.noctis;

/** Use square bounds including the frame, with room for pixel rounding during pan. */
final class WebLayout {
  private static final double[] clearance = new double[Web.NODES.size()];

  static {
    java.util.Arrays.fill(clearance, Double.MAX_VALUE);
    for (var a : Web.NODES)
      for (var b : Web.NODES)
        if (a.id() != b.id()) {
          double gap = Math.max(Math.abs((double) a.x() - b.x()), Math.abs((double) a.y() - b.y()));
          clearance[a.id()] = Math.min(clearance[a.id()], gap);
        }
  }

  static int diameter(Web.Node n, double zoom) {
    int base =
        switch (n.kind()) {
          case MINOR -> 12;
          case NOTABLE, BOON -> 16;
          case KEYSTONE -> 22;
          case ORIGIN -> 20;
          case TALENT -> 16;
          case ACTIVE, ART -> 26;
        };
    int limit = Math.max(1, (int) Math.floor(clearance[n.id()] * zoom) - 2);
    int size = Math.min(limit, (int) Math.round(base * Math.min(1.33, zoom)));
    // Tiny nodes use an odd diamond. Even frames align the atlas to integer pixels.
    return size < 10 ? Math.max(1, (size - 1) | 1) : size & ~1;
  }
}
