package br.noctis;

/** Client-side alias of {@link T#s}: plain Strings for screens that draw and measure text. */
final class TC {
  private TC() {}

  static String s(String en, Object... args) {
    return T.s(en, args);
  }

  static String k(String key, String en, Object... args) {
    return T.sk(key, en, args);
  }
}
