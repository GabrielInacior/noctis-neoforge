package br.noctis;

import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;

/**
 * Every reward in money that is not a shop's price, in pennies, in one place (docs/TRADE.md, "Where money comes from"). The income
 * simulation (tools/income_sim.py) reads these lines: keep one constant to a line.
 */
final class Rewards {
  private Rewards() {}

  /** A journal quest, by tier 1 to 5, before the template's own factor. */
  static final int[] QUEST = {0, 50, 90, 150, 240, 360};
  /** A step of a story thread, times its act (1 to 6). */
  static final int THREAD_STEP = 25;
  /** The close of a story thread, times its act. */
  static final int THREAD_DONE = 100;
  /** A scene of a town character or of a pact chain, by the number of the chapter. */
  static final int[] SCENE = {0, 30, 50, 90, 180};
  /** A noble's contract: this times (3 + 2 x rank). */
  static final int CONTRACT = 14;
  /** A contract of the Order's board. */
  static final int BOUNTY_BOARD = 120;
  /** A trial of the realms, won. */
  static final int TRIAL = 200;
  /** The Capstone Trials of levels 90, 95 and 100. */
  static final int[] CAPSTONE = {0, 1500, 2500, 4000};
  /** A Sovereign, to each player at the kill. */
  static final int SOVEREIGN = 900;
  /** An Elder's piece won without blood (a slain Elder pays by its kill). */
  static final int ELDER = 1500;
  /** A Nemesis, times its rank (1 to 6). */
  static final int NEMESIS = 100;
  /** A raid turned away: per attacker sent, and the most. */
  static final int RAID_EACH = 15;
  static final int RAID_MAX = 1500;
  /** An attack on a town: one unit of the old share is this much. */
  static final int ASSAULT = 20;
  /** A spared Nemesis repaying, times (2 + its rank). */
  static final int FAVOUR = 40;
  /** The first night. */
  static final int PROLOGUE = 100;

  /** Puts money in the wallet and says why. Nothing happens for nothing. */
  static void pay(ServerPlayer p, long amount, Component why) {
    if (amount <= 0) return;
    Coins.add(p, amount);
    p.level().playSound(null, p.blockPosition(), SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, .7f, 1.5f);
    Noctis.say(p, T.tr("§6+%s §7• %s", Coins.words(amount), why));
  }

  static boolean paid(ServerPlayer p, String key) {
    return Noctis.data(p).getCompoundOrEmpty("paidFor").getBooleanOr(key, false);
  }

  /** Pays once for {@code key}, for the life of the character. */
  static boolean once(ServerPlayer p, String key, long amount, Component why) {
    if (amount <= 0 || paid(p, key)) return false;
    var data = Noctis.data(p);
    var all = data.getCompoundOrEmpty("paidFor");
    all.putBoolean(key, true);
    data.put("paidFor", all);
    pay(p, amount, why);
    return true;
  }

  /** What a dialogue scene is worth: the chapters of the town characters and of the pact chains, nothing else. */
  static int scene(DialogueScripts.Script sc) {
    var kind = sc.tag("kind:");
    if (!kind.equals("arc") && !kind.equals("chain")) return 0;
    var arc = sc.tag("arc:");
    return arc.isEmpty() || !Character.isDigit(arc.charAt(0)) ? 0 : SCENE[Math.clamp(arc.charAt(0) - '0', 1, SCENE.length - 1)];
  }
}
