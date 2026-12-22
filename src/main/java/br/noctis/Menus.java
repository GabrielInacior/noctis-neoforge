package br.noctis;

/**
 * What a player may open (docs/UI.md, menu flow). The same rule draws the tabs, answers the keys and lays out the inventory
 * buttons, so a locked screen cannot be reached by any way in.
 */
final class Menus {
  static final int PACT = 0, WEB = 1, ARTS = 2, PATH = 3;

  private Menus() {}

  /** The Pact Menu is open to everyone; the Web, the Arts and the Path need a pact and a bloodline. The Guide is not a menu: only its book opens it. */
  static boolean allowed(int screen, int path, int line) {
    return screen == PACT || path > 0 && line >= 0;
  }
}
