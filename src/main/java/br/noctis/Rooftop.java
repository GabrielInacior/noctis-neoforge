package br.noctis;

/**
 * Roof family of the thirteen bloodlines. Textures, models, states, recipes and tags come from
 * tools/rooftop.py. Call {@code Rooftop.init()} in the Noctis constructor before {@code Decor.init()};
 * the pieces join {@link Decor#ALL}, so Decor registers blocks and items and the architecture tab lists them.
 */
final class Rooftop {
  static final String[] LINES = {
    "vesper", "strigoi", "lilin", "draugr", "frost", "moonhowl", "bloodmaw", "thornhide",
    "dawn", "gunwarden", "arcanum", "nightblade", "bjorn"
  };

  static void init() {
    for (String line : LINES) {
      int clan = line.matches("vesper|strigoi|lilin|draugr") ? 1 : line.matches("frost|moonhowl|bloodmaw|thornhide|bjorn") ? 2 : 3;
      String sh = line + "_shingle";
      Decor.cube(sh, clan);
      Decor.add(new Decor.Piece(sh + "_stairs", clan, Decor.Shape.STAIRS, 0, 0, null, sh));
      Decor.add(new Decor.Piece(sh + "_slab", clan, Decor.Shape.SLAB, 0, 0, null, sh));
      Decor.add(new Decor.Piece(line + "_eave_stairs", clan, Decor.Shape.STAIRS, 0, 0, null, sh));
      // Selection boxes for the props, north-facing, in pixels: x0 y0 z0 x1 y1 z1.
      Decor.prop(line + "_ridge_cap", clan, 0, 0, 0, 0, 2, 16, 10, 14);
      Decor.prop(line + "_ridge_half", clan, 0, 0, 0, 0, 1, 16, 11, 16);
      Decor.prop(line + "_ridge_end", clan, 0, 0, 3, 0, 2, 13, 14, 16);
      Decor.prop(line + "_finial", clan, 0, 0, 4, 0, 4, 12, 16, 12);
      Decor.prop(line + "_weathervane", clan, 0, 0, 1, 0, 5, 15, 16, 11);
      Decor.prop(line + "_eave_bracket", clan, 0, 0, 5, 5, 2, 11, 16, 16);
      Decor.prop(line + "_gutter", clan, 0, 0, 0, 8, 0, 16, 16, 6);
    }
  }
}
