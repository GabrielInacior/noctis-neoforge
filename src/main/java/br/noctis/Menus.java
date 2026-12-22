package br.noctis;

/**
 * What a player may open (docs/UI.md, menu flow). The same rule draws the tabs, answers the keys and lays out the inventory
 * buttons, so a locked screen cannot be reached by any way in.
 */
final class Menus {
  static final int PACT = 0, WEB = 1, ARTS = 2, GUIDE = 3, PATH = 4;

  private Menus() {}

  /** The Pact Menu and the Guide are open to everyone; the Web, the Arts and the Path need a pact and a bloodline. */
  static boolean allowed(int screen, int path, int line) {
    return screen == PACT || screen == GUIDE || path > 0 && line >= 0;
  }
}
