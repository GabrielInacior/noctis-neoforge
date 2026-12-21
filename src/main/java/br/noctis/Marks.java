package br.noctis;

import java.util.ArrayList;
import java.util.List;

/**
 * The player's own waypoints (docs/ATLAS.md section 7): the data, the limits and the rules, pure and without a world so a test runs them.
 * A mark has a name, a dimension, a position, one of {@link #COLORS} and one of {@link #ICONS}, and can be hidden. The list lives in
 * {@link AtlasData.Entry#marks}, per player, on the server, and the client holds a copy it asks to change ({@link AtlasNet.MarkAct}).
 * Nothing the client sends is trusted: names are cleaned, positions bounded, the list capped, a duplicate refused.
 */
final class Marks {
  private Marks() {}

  /** At most this many marks a player has, the automatic death mark included. */
  static final int CAP = 64;
  /** Longest name in characters. */
  static final int NAME = 24;
  /** A new mark within this many blocks of one that already exists in the same dimension is refused (no stacking). */
  static final int APART = 3;
  /** The most changes a player may ask for in one second; the rest are ignored. */
  static final int PER_SECOND = 8;

  /** The twelve colours a mark can have (ARGB), in the order of the colour row of the editor. */
  static final int[] COLORS = {
    0xff6fe0c0, 0xffffd86a, 0xffff8d6a, 0xffe0354f, 0xffe58bd0, 0xffa88bff, 0xff7ab4ff, 0xff8ae068, 0xfff0e8d8, 0xffb09060, 0xff5fd0e8, 0xffc0c0c8
  };
  /** The icons a mark can have: the cell of the atlas sheet of each, in the order of the icon row of the editor. */
  static final int[] ICONS = {Atlas.I_CUSTOM, Atlas.I_STAR, Atlas.I_HOME, Atlas.I_PICK, Atlas.I_SWORD, Atlas.I_TREE, Atlas.I_GEM, Atlas.I_CHEST, Atlas.I_ANCHOR, Atlas.I_CROSS, Atlas.I_DROP, Atlas.I_HEART};
  /** The icon the automatic death mark has: not one of the choices. */
  static final int DEATH_ICON = Atlas.I_DEATH;

  /**
   * One waypoint. {@code y} is -2048 when not known. {@code color} and {@code icon} are indexes into {@link #COLORS} and {@link #ICONS} (the
   * death mark keeps icon 0 and draws {@link #DEATH_ICON}). {@code auto} marks the one the game keeps at the place of the last death.
   */
  record Mark(int id, String name, int dim, int x, int y, int z, int color, int icon, boolean shown, boolean auto) {
    int argb() {
      return COLORS[Math.floorMod(color, COLORS.length)];
    }

    int cell() {
      return auto ? DEATH_ICON : ICONS[Math.floorMod(icon, ICONS.length)];
    }

    Mark with(String name, int color, int icon) {
      return new Mark(id, name, dim, x, y, z, color, icon, shown, auto);
    }

    Mark shown(boolean on) {
      return new Mark(id, name, dim, x, y, z, color, icon, on, auto);
    }
  }

  enum Result {
    OK, FULL, BAD, CLOSE, MISSING
  }

  /** A name as the game keeps it: no control characters or formatting codes, single spaces, trimmed, at most {@link #NAME} characters. */
  static String clean(String raw) {
    if (raw == null) return "";
    var b = new StringBuilder();
    boolean space = true;
    for (int i = 0; i < raw.length() && b.length() < NAME * 3; i++) {
      char c = raw.charAt(i);
      if (c == '§' || c < 32 || c == 127 || Character.isISOControl(c)) continue;
      if (Character.isWhitespace(c)) {
        if (!space) b.append(' ');
        space = true;
        continue;
      }
      space = false;
      b.append(c);
    }
    String s = b.toString().trim();
    return s.length() > NAME ? s.substring(0, NAME).trim() : s;
  }

  /** Whether a dimension number can hold a mark: the real dimensions, not the Hall of Oaths and not an unknown one. */
  static boolean dimOk(int dim) {
    return dim >= 0 && dim < Atlas.DIMS && dim != Atlas.HALL && dim != Atlas.OTHER;
  }

  static boolean posOk(int x, int y, int z) {
    return Math.abs(x) <= 29_999_999 && Math.abs(z) <= 29_999_999 && y >= -2048 && y <= 4096;
  }

  static Mark find(List<Mark> marks, int id) {
    for (var m : marks) if (m.id() == id) return m;
    return null;
  }

  /** The next free id: one more than the highest in the list, or 1. */
  static int nextId(List<Mark> marks) {
    int id = 0;
    for (var m : marks) id = Math.max(id, m.id());
    return id + 1;
  }

  /** Adds a mark. A blank name stays blank: the screens write "Waypoint N" in the player's language. Returns the result; the new mark is the last of the list on success. */
  static Result add(ArrayList<Mark> marks, String name, int dim, int x, int y, int z, int color, int icon) {
    if (!dimOk(dim) || !posOk(x, y, z) || color < 0 || color >= COLORS.length || icon < 0 || icon >= ICONS.length) return Result.BAD;
    if (marks.size() >= CAP) return Result.FULL;
    for (var m : marks) if (m.dim() == dim && Math.abs(m.x() - x) <= APART && Math.abs(m.z() - z) <= APART) return Result.CLOSE;
    marks.add(new Mark(nextId(marks), clean(name), dim, x, y, z, color, icon, true, false));
    return Result.OK;
  }

  /** Renames, recolours or changes the icon of a mark. */
  static Result edit(ArrayList<Mark> marks, int id, String name, int color, int icon) {
    for (int i = 0; i < marks.size(); i++) {
      var m = marks.get(i);
      if (m.id() != id) continue;
      if (color < 0 || color >= COLORS.length || icon < 0 || icon >= ICONS.length) return Result.BAD;
      marks.set(i, m.with(clean(name), color, icon));
      return Result.OK;
    }
    return Result.MISSING;
  }

  static Result show(ArrayList<Mark> marks, int id, boolean on) {
    for (int i = 0; i < marks.size(); i++)
      if (marks.get(i).id() == id) {
        marks.set(i, marks.get(i).shown(on));
        return Result.OK;
      }
    return Result.MISSING;
  }

  static Result remove(ArrayList<Mark> marks, int id) {
    return marks.removeIf(m -> m.id() == id) ? Result.OK : Result.MISSING;
  }

  /** Puts the automatic mark at a place of death, replacing the last one (there is one at most). Not subject to the cap, which it counts against. */
  static void death(ArrayList<Mark> marks, int dim, int x, int y, int z) {
    if (!dimOk(dim) || !posOk(x, y, z)) return;
    int keepShown = 1;
    for (var m : marks) if (m.auto()) keepShown = m.shown() ? 1 : 0;
    marks.removeIf(Mark::auto);
    if (marks.size() >= CAP) marks.removeFirst();
    marks.add(new Mark(nextId(marks), "", dim, x, y, z, 8, 0, keepShown == 1, true));
  }
}
