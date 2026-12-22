package br.noctis;

/**
 * The one palette of the GUI (docs/UI.md, "Tokens"). Four materials with the same geometry: the unbound night, the vampire's wine leather and
 * brass, the werewolf's slate and moon silver, the hunter's walnut and aged brass. {@code tools/ui_kit.py} reads this file, so the pixel art and
 * the text colours cannot drift apart: keep one {@code new Skin(...)} per line group with the colours in the order of the record.
 *
 * <p>Screens take their colours from a skin or from the shared constants here, never from a hex literal of their own.
 */
record Skin(
    String name,
    // material, dark to light
    int outline, int dark, int body, int light,
    // surfaces: the window face, its grain (two steps), the recessed well, the raised card and its top edge
    int surface, int grainLight, int grainDark, int well, int card, int cardTop,
    // the metal of the rule and accents
    int metalDark, int metal, int metalLight,
    // the jewel of the crest
    int jewelDark, int jewel, int jewelLight,
    // text: body, headings, secondary, disabled
    int text, int bright, int muted, int faint) {

  static final Skin MORTAL = new Skin("mortal",
      0xff07060c, 0xff131121, 0xff252139, 0xff383354,
      0xff171524, 0xff1b1929, 0xff13111e, 0xff0f0e19, 0xff201d31, 0xff2d2944,
      0xff47406c, 0xff7b70ae, 0xffbdb1ea,
      0xff2e2458, 0xff6a55b8, 0xffc4b2ff,
      0xffd8d4e4, 0xfff4f1ff, 0xffaca7c2, 0xff8c87a6);

  static final Skin VAMPIRE = new Skin("vampire",
      0xff0b0508, 0xff1d0d13, 0xff321722, 0xff4a2733,
      0xff1c1117, 0xff21141b, 0xff180e13, 0xff130a0f, 0xff261820, 0xff37232d,
      0xff5e4224, 0xff96723e, 0xffd3ac68,
      0xff560a18, 0xffb01c32, 0xffee6a70,
      0xffe0d3cc, 0xfffbeee0, 0xffbca6a8, 0xff9a8286);

  static final Skin WEREWOLF = new Skin("werewolf",
      0xff06090c, 0xff14191f, 0xff2a323c, 0xff404b58,
      0xff171b22, 0xff1b2028, 0xff13171d, 0xff0f1217, 0xff20262f, 0xff303845,
      0xff48586c, 0xff7f93ac, 0xffc6d8ee,
      0xff2c4a72, 0xff6f9ccc, 0xffe4f2ff,
      0xffd5dbe3, 0xfff1f7ff, 0xffa8b4c4, 0xff8692a2);

  static final Skin HUNTER = new Skin("hunter",
      0xff0a0603, 0xff1d110a, 0xff372313, 0xff51361f,
      0xff1d140e, 0xff231911, 0xff19100b, 0xff140d08, 0xff281c13, 0xff3b2a1b,
      0xff5c4219, 0xff99762e, 0xffd9b35c,
      0xff6a3a10, 0xffc9862a, 0xffffd884,
      0xffe2d7c5, 0xfffcf1dc, 0xffbaa68c, 0xff988870);

  /** Shared across the four: they mean the same everywhere. */
  static final int GOOD = 0xff8fd8a4, BAD = 0xffee6a70, WARN = 0xffe0b860, ARCANE = 0xffb49cf0;

  static Skin of(int pact) {
    return switch (pact) {
      case 1 -> VAMPIRE;
      case 2 -> WEREWOLF;
      case 3 -> HUNTER;
      default -> MORTAL;
    };
  }

  /** The accent of titles and selection: the light step of the metal. */
  int accent() {
    return metalLight;
  }

  /** A translucent version of a colour, for washes over a surface. */
  static int alpha(int color, int a) {
    return (color & 0xffffff) | a << 24;
  }
}
