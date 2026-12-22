package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;

/**
 * Mastery: every art grows with use. A freshly learned art is at level 0; each cast earns mastery
 * experience, and at {@link #MAX} the art is mastered. A higher level makes an art hit harder, cost
 * less, recover faster, last longer and, for summons, call more creatures. Forms are the one art
 * whose duration is not a multiplier: it grows with mastery until, at the top, it never ends.
 *
 * <p>The experience is stored per art as {@code mx.<id>} in the player's data. Levels are derived,
 * never stored, so the thresholds below can be tuned freely. Casting code sets the art being cast
 * with {@link #begin} so that deeper helpers (damage, buffs, summons) can read its mastery without
 * every signature carrying it; {@link #end} must follow in a finally block.
 */
final class Mastery {
  static final int MAX = 5;
  /** Experience needed to reach each level 1..5. */
  static final int[] NEED = {6, 20, 50, 100, 180};
  static final String[] NAMES = {
    T.n("Novice"), T.n("Apprentice"), T.n("Adept"), T.n("Expert"), T.n("Master"), T.n("Paragon")
  };

  private Mastery() {}

  // ------------------------------------------------------------------ data

  static int xp(Player p, String id) {
    return data(p).getIntOr("mx." + id, 0);
  }

  static int levelOfXp(int xp) {
    int level = 0;
    for (int i = 0; i < MAX; i++) if (xp >= NEED[i]) level = i + 1;
    return level;
  }

  static int level(Player p, String id) {
    return levelOfXp(xp(p, id));
  }

  static int level(Player p, Arts.Art a) {
    return level(p, a.id());
  }

  /** Experience gained at the current level and what the next one needs, for progress bars. */
  static int into(int xp) {
    int level = levelOfXp(xp);
    return level == 0 ? xp : xp - NEED[level - 1];
  }

  static int span(int xp) {
    int level = levelOfXp(xp);
    if (level >= MAX) return 1;
    return NEED[level] - (level == 0 ? 0 : NEED[level - 1]);
  }

  /** Award experience; announces each new level. */
  static void gain(ServerPlayer p, Arts.Art a, int amount) {
    if (a == null || amount <= 0) return;
    Glyphs.cast(p, a);
    Feats.cast(p);
    int before = xp(p, a.id());
    if (levelOfXp(before) >= MAX) return;
    int after = before + amount;
    data(p).putInt("mx." + a.id(), after);
    int was = levelOfXp(before), now = levelOfXp(after);
    if (now > was) {
      p.level().playSound(null, p.blockPosition(), Sounds.get("ui.art_equip"), SoundSource.PLAYERS, .8f, 1.3f);
      say(p, T.tr("§6✦ %s §7mastery rises: §f%s", a.title(), T.tr(NAMES[now])));
      Arts.sync(p);
      if (now >= MAX) Feats.mastered(p);
    }
  }

  /** Experience of every art, in Arts.ALL order, for the client's library. */
  static int[] snapshot(Player p) {
    int[] out = new int[Arts.ALL.size()];
    for (int i = 0; i < out.length; i++) out[i] = xp(p, Arts.ALL.get(i).id());
    return out;
  }

  // ------------------------------------------------------------------ the art being cast

  private static Arts.Art current;
  private static ServerPlayer caster;

  static void begin(ServerPlayer p, Arts.Art a) {
    current = a;
    caster = p;
  }

  static void end() {
    current = null;
    caster = null;
  }

  static Arts.Art current() {
    return current;
  }

  // ------------------------------------------------------------------ effects of a level

  /** Damage multiplier: +7% a level, +35% at Paragon. */
  static float dmg(Player p, String id) {
    return 1 + .07f * level(p, id);
  }

  /** Energy cost multiplier: -5% a level. */
  static float cost(Player p, String id) {
    return (1 - .05f * level(p, id)) * Glyphs.cost(p, id);
  }

  /** Cooldown multiplier: -6% a level, so Paragon recovers 30% faster. */
  static float cooldown(Player p, String id) {
    return (1 - .06f * level(p, id)) * Glyphs.cooldown(p, id);
  }

  /** Duration multiplier for timed effects: +12% a level. */
  static float duration(Player p, String id) {
    return 1 + .12f * level(p, id);
  }

  /** Extra creatures a summon calls: one at level 2, two at level 4. */
  static int extra(Player p, String id) {
    return level(p, id) / 2;
  }

  /** The multipliers of the art being cast right now, or 1 outside a cast. */
  static float dmg() {
    return current == null ? 1 : dmg(caster, current.id());
  }

  static float duration() {
    return current == null ? 1 : duration(caster, current.id());
  }

  static int extra() {
    return current == null ? 0 : extra(caster, current.id());
  }

  /** How a form's length grows: +50% a level, and no end at all at the top. */
  static float formDuration(int level) {
    return 1 + .5f * level;
  }

  static boolean mastered(Player p, String id) {
    return level(p, id) >= MAX;
  }
}
