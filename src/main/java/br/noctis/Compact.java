package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

/**
 * The Compact (docs/LORE.md, docs/PLAN_NEMESIS_CORE.md): one Tessera per Elder, earned by one of three paths. The record is the truth;
 * the item is a keepsake that says so. The record lives in the player's own data ({@code noctis.tess}, two bits per bloodline line, and
 * {@code noctis.bonds}, three bits per line), so it survives death, the Elixir of Oblivion and a relog like the Hall's own rules do.
 * Phase 1 builds the Vesper Tessera only: the other twelve lines are in the record and not yet in the world.
 */
final class Compact {
  private Compact() {}

  static final int NONE = 0, SLAIN = 1, STOLEN = 2, GIVEN = 3;
  /** The lines whose Tessera can be earned today, as bloodline ids. Each gets an item {@code tessera_<id>}. */
  static final String[] OBTAINABLE = {"vesper", "strigoi", "lilin", "draugr", "frost", "moonhowl", "bloodmaw", "thornhide", "dawn", "gunwarden", "arcanum", "nightblade", "bjorn"};

  static String id(int how) {
    return switch (how) {
      case SLAIN -> "slain";
      case STOLEN -> "stolen";
      case GIVEN -> "given";
      default -> "none";
    };
  }

  static int howOf(String id) {
    return switch (id) {
      case "slain" -> SLAIN;
      case "stolen" -> STOLEN;
      case "given" -> GIVEN;
      default -> NONE;
    };
  }

  static long record(Player p) {
    return data(p).getLongOr("tess", 0);
  }

  /** How a player came by a line's Tessera: {@link #NONE}, {@link #SLAIN}, {@link #STOLEN} or {@link #GIVEN}. */
  static int how(Player p, int line) {
    return line < 0 || line > 31 ? NONE : (int) ((record(p) >> (2 * line)) & 3);
  }

  static int count(Player p) {
    int n = 0;
    for (int line = 0; line < Bloodline.LINES.length; line++) if (how(p, line) != NONE) n++;
    return n;
  }

  /** Writes a line's record. A Tessera is only ever earned once: a second path does not overwrite the first. Returns whether it changed. */
  static boolean set(Player p, int line, int how) {
    if (line < 0 || line >= Bloodline.LINES.length || how < SLAIN || how > GIVEN || how(p, line) != NONE) return false;
    data(p).putLong("tess", record(p) | ((long) how << (2 * line)));
    return true;
  }

  /** The Befriend stage reached with an Elder, 0 to 3. */
  static int bond(Player p, int line) {
    return line < 0 || line > 20 ? 0 : (int) ((data(p).getLongOr("bonds", 0) >> (3 * line)) & 7);
  }

  /** Raises the bond with an Elder to at least {@code stage}; it never falls. Returns whether it rose. */
  static boolean bond(Player p, int line, int stage) {
    stage = Math.clamp(stage, 0, 3);
    if (line < 0 || line > 20 || bond(p, line) >= stage) return false;
    long all = data(p).getLongOr("bonds", 0);
    all = (all & ~(7L << (3 * line))) | ((long) stage << (3 * line));
    data(p).putLong("bonds", all);
    return true;
  }

  /** Every Tessera of the player's pact is held: the Corona is full, whichever way each came. */
  static boolean whole(Player p) {
    int pact = get(p, "path");
    if (pact < 1 || pact > 3) return false;
    for (int line : Bloodline.linesOf(pact)) if (how(p, line) == NONE) return false;
    return true;
  }

  static boolean obtainable(int line) {
    for (var id : OBTAINABLE) if (Bloodline.LINES[line].id().equals(id)) return true;
    return false;
  }

  /**
   * The Elder's piece goes to a player: the record, the keepsake in the inventory, and the words. Idempotent. Returns whether this call
   * was the one that earned it.
   */
  static boolean award(ServerPlayer p, int line, int how) {
    if (!set(p, line, how)) return false;
    if (obtainable(line)) Quests.give(p, new ItemStack(Foundry.item("tessera_" + Bloodline.LINES[line].id())));
    var l = Bloodline.LINES[line];
    say(p, switch (how) {
      case SLAIN -> T.tr("§6The Tessera of %s is yours, broken from the Seat. It will be cracked and red in the Hall.", l.title());
      case STOLEN -> T.tr("§6The Tessera of %s is yours, taken in the dark. It will be veiled in the Hall.", l.title());
      default -> T.tr("§6The Tessera of %s is yours, given freely. It will be clear and steady in the Hall.", l.title());
    });
    // a Slain Tessera was already paid by the kill itself; the quiet paths pay the boss share here, once
    if (how != SLAIN) Web.gainXp(p, (int) Math.round(Web.need(Web.level(p)) * Web.BOSS_SHARE));
    p.level().playSound(null, p.blockPosition(), Sounds.get("rite.complete"), SoundSource.PLAYERS, 1.2f, 1.3f);
    if (how == GIVEN) Kin.inherit(p, line);
    Verdict.corona(p);
    return true;
  }

  // ------------------------------------------------------------------ the Elders in the chart

  /** The Elder of a faction's House, or null when it has none that is built yet. Phase 4 and later fill in the others. */
  static String elderName(int faction) {
    var s = Seat.ofFaction(faction);
    return s == null ? null : s.name();
  }

  /** One line under the Order of a Clans screen: where the House's Elder stands. Empty when the House has no Elder in the game yet. */
  static Component elderLine(NemesisData d, int faction) {
    var name = elderName(faction);
    if (name == null) return Component.empty();
    Component who = T.tr(name);
    return switch (d.elder[faction]) {
      case Seat.DEAD -> T.tr("%s, Elder of the House, is dead. The Seat is a bare room.", who);
      case Seat.ROBBED -> T.tr("%s, Elder of the House, was robbed of the Tessera. The Elder is awake, and knows who.", who);
      case Seat.KIN -> T.tr("%s, Elder of the House, has named you kin and waits at the table for an heir.", who);
      case Seat.ABDICATED -> {
        var heir = Seat.heir(d, faction);
        yield heir == null ? T.tr("%s, Elder of the House, has abdicated and keeps a chair by the fire.", who) : T.tr("%s, Elder of the House, has abdicated. %s is the heir.", who, heir.name);
      }
      case Seat.SPENT -> T.tr("%s, Elder of the House, has given up the chase and keeps to the chair.", who);
      default -> T.tr("%s, Elder of the House, keeps the Seat above the Prince.", who);
    };
  }

  // ------------------------------------------------------------------ the Journal

  /** The Elders by bloodline line (docs/LORE.md section 5). */
  static final String[] ELDERS = {T.n("Countess Maren"), T.n("Baba Rada"), T.n("Mother Naamah"), T.n("Steinar Unpaid"), T.n("Hrodulf"), T.n("Oona Who Answers"), T.n("Dagan the Lean"), T.n("Hesper Rootbound"), T.n("Grandmaster Aldric"), T.n("Marshal Dorcas Reed"), T.n("Magister Quell"), T.n("Mister Lamb"), T.n("Jarl Bjarnulf")};

  /** The chapters of the Compact tab: one for each Elder of the player's pact, in the order of the Hall's arms. */
  static java.util.List<DialogueNet.Chapter> chapters(ServerPlayer p) {
    var out = new java.util.ArrayList<DialogueNet.Chapter>();
    int pact = get(p, "path");
    if (pact < 1 || pact > 3) return out;
    var d = Nemesis.data(((ServerLevel) p.level()).getServer());
    for (int line : Bloodline.linesOf(pact)) {
      int how = how(p, line);
      var lines = new java.util.ArrayList<Component>();
      Component state;
      if (obtainable(line)) {
        var elder = Seat.ofLine(line);
        int f = elder == null ? -1 : elder.faction();
        state = f < 0 ? Component.empty() : elderLine(d, f);
        if (how != NONE)
          lines.add(switch (how) {
            case SLAIN -> T.tr("You broke the Tessera from the Seat after a siege. It is cracked and red in the Hall.");
            case STOLEN -> T.tr("You lifted the Tessera while the Elder slept. It is veiled in the Hall.");
            default -> T.tr("The Elder gave you the Tessera freely. It is clear and steady in the Hall.");
          });
        else {
          lines.add(T.tr("Kill: break the Court of the House and strike the Elder down at the Seat."));
          lines.add(elder != null && !elder.charted() ? T.tr("Betray: put the Elder to sleep with a gift, and lift the Tessera in the dark.") : T.tr("Betray: turn a Nemesis of the House, help it to the Prince's seat, and have it open the Seat while the Elder sleeps."));
          lines.add(chapterBefriend(line));
        }
        if (bond(p, line) > 0 && how == NONE) lines.add(T.tr("Bond with %s: stage %s of 3.", T.tr(ELDERS[line]), bond(p, line)));
        if (f >= 0) moleLines(p, d, f, lines);
        // the ledger: what the chart recorded of the Elder, in order
        if (f >= 0)
          for (var e : d.chronicle)
            if (e.faction == f && (e.kind == NemesisData.Chron.ELDER_FELL || e.kind == NemesisData.Chron.ELDER_GAVE || e.kind == NemesisData.Chron.ELDER_ROBBED || e.kind == NemesisData.Chron.ELDER_ABDICATED))
              lines.add(T.tr("Day %s: %s", e.time / Nemesis.DAY, Nemesis.line(e)));
        int nights = Noctis.data(p).getIntOr(Seat.HUNT, 0);
        if (nights > 0) lines.add(T.tr("The Elder is hunting you. %s more nights before the House gives it up.", nights));
      } else {
        state = T.tr("The Seat of %s is not open yet.", T.tr(ELDERS[line]));
        lines.add(T.tr("Its road will be written when its House is built."));
      }
      out.add(new DialogueNet.Chapter(line, how, bond(p, line), T.tr(ELDERS[line]), state, lines));
    }
    return out;
  }

  /** What the Journal says of the third road, in the words of each Elder's own asking. */
  static Component chapterBefriend(int line) {
    return switch (line) {
      case 1 -> T.tr("Befriend: be held in esteem, tell her the truth about the cellar, hold her hatch for a night, and answer what she is owed.");
      case 2 -> T.tr("Befriend: be held in esteem, read three sentences with her, and answer the word she cannot write.");
      case 3 -> T.tr("Befriend: be held in esteem, bring him the saddle for the horse he must never find, and say aloud what he is owed.");
      case 4 -> T.tr("Befriend: sit at his cairns, lay a stone for a son, face him honestly in the snow, and answer what he is owed.");
      case 5 -> T.tr("Befriend: be held in esteem, sing back three of her answers, and tell her the name she has lost.");
      case 6 -> T.tr("Befriend: come to him fed, hunt a night beside him without taking the kill, and say what a famine is owed.");
      case 7 -> T.tr("Befriend: carry her water to the roots, cut nothing for a night, and say what a tree is owed.");
      case 8 -> T.tr("Befriend: be held in esteem, read three sentences twice with him, and answer the question about Alys Marrable that he cannot put to himself.");
      case 9 -> T.tr("Befriend: wait out a long silence on her watchtower, hold your fire for the one right shot, and say what a deputy is owed.");
      case 10 -> T.tr("Befriend: be held in esteem, answer his exam the way a student would, and say the word that fits him.");
      case 11 -> T.tr("Befriend: pass what is asked of you without a word, keep your hand quiet, and say what a man like him is owed.");
      case 12 -> T.tr("Befriend: be held in esteem, sit at his hearth, drink what you are given, and answer the toast he asks.");
      default -> T.tr("Befriend: be held in esteem, and give her three things: your words, a mirror, and the answer she asks.");
    };
  }

  /** What the Journal tells of a player's Mole in a House: who, how high, how loyal, how watched, and what is next. */
  static void moleLines(ServerPlayer p, NemesisData d, int faction, java.util.List<Component> lines) {
    var m = Mole.of(d, p.getUUID(), faction);
    if (m == null) return;
    lines.add(T.tr("Your Mole is %s: loyalty %s, %s.", NemesisBody.title(m), m.loyalty, Mole.watched(m.suspicion)));
    lines.add(Mole.climb(d, m));
    if (Mole.order(m, Mole.STAND)) lines.add(T.tr("The clan stands down and will not raid you."));
    if (Mole.order(m, Mole.OPEN)) lines.add(T.tr("The Court has been sent home. The Seat is open."));
  }

  // ------------------------------------------------------------------ the Hall

  /**
   * The Corona of the Hall of Oaths hangs a socket under the lantern at the end of each nave, and each socket is the Tessera of that
   * nave's bloodline. Drawn for one player at a time out of particles, from the player's own record, so that two players in the same
   * Hall each see their own pieces: an empty socket is four grey corners, a Slain one is cracked and red, a Stolen one is veiled and
   * dark, a Given one is clear and steady.
   */
  static void hall(ServerPlayer p, ServerLevel l) {
    int pact = get(p, "path");
    if (pact < 1 || pact > 3 || p.tickCount % 5 != 0) return;
    int[] lines = Bloodline.linesOf(pact);
    for (int k = 0; k < lines.length; k++) {
      int line = lines[k];
      // the cross halls have four naves on the axes; the wolves' star has five at 72 degrees (StarHall)
      double dx = pact == 2 ? Math.cos(Math.toRadians(-90 + 72 * k)) : Hall.DIRS[k][0], dz = pact == 2 ? Math.sin(Math.toRadians(-90 + 72 * k)) : Hall.DIRS[k][1];
      double cx = Hall.originX(pact) + .5 + dx * 5, cz = .5 + dz * 5, cy = Hall.FLOOR + 7.6;
      // the plane of the tile faces the crossing: it spans the axis perpendicular to the nave
      socket(p, l, cx, cy, cz, -dz, dx, how(p, line), p.tickCount);
    }
  }

  static void socket(ServerPlayer p, ServerLevel l, double cx, double cy, double cz, double px, double pz, int how, int t) {
    var grey = new DustParticleOptions(0x5a5560, .8f);
    var red = new DustParticleOptions(0xd0283c, 1.0f);
    var dark = new DustParticleOptions(0x4a2a78, 1.0f);
    var clear = new DustParticleOptions(0xfff0c0, 1.0f);
    double half = .62;
    if (how == NONE) {
      for (int sx = -1; sx <= 1; sx += 2)
        for (int sy = -1; sy <= 1; sy += 2)
          for (int i = 0; i < 3; i++) {
            double ox = sx * half, oy = sy * half;
            l.sendParticles(p, grey, true, false, cx + px * (ox - sx * i * .12), cy + oy - sy * i * .12, cz + pz * (ox - sx * i * .12), 1, 0, 0, 0, 0);
          }
      return;
    }
    var edge = how == SLAIN ? red : how == STOLEN ? dark : clear;
    for (int i = 0; i < 20; i++) {
      double s = -half + (2 * half) * i / 19.0;
      // a Slain tile has a gap in its upper right corner where it was broken from the Seat
      boolean gap = how == SLAIN && s > half * .45;
      for (int side = 0; side < 4; side++) {
        if (gap && (side == 0 || side == 3)) continue;
        double ox = side < 2 ? s : (side == 2 ? -half : half), oy = side < 2 ? (side == 0 ? half : -half) : s;
        double jx = how == STOLEN ? (l.getRandom().nextDouble() - .5) * .12 : 0, jy = how == STOLEN ? (l.getRandom().nextDouble() - .5) * .12 : 0;
        l.sendParticles(p, edge, true, false, cx + px * (ox + jx), cy + oy + jy, cz + pz * (ox + jx), 1, 0, 0, 0, 0);
      }
    }
    // the face of the tile: a chalice of light for Vesper, drawn from a handful of points
    double[][] glyph = {{0, .22}, {-.16, .26}, {.16, .26}, {-.1, .1}, {.1, .1}, {0, -.02}, {0, -.14}, {-.1, -.24}, {.1, -.24}};
    for (var g : glyph) {
      var dust = how == SLAIN ? new DustParticleOptions(0xff6a3a, 1.1f) : how == STOLEN ? new DustParticleOptions(0x8a5ad0, 1.0f) : new DustParticleOptions(0xffd860, 1.2f);
      l.sendParticles(p, dust, true, false, cx + px * g[0], cy + g[1], cz + pz * g[0], 1, 0, 0, 0, 0);
    }
    if (how == SLAIN && t % 15 == 0) l.sendParticles(p, ParticleTypes.FALLING_LAVA, true, false, cx + px * (half * .7), cy + half * .9, cz + pz * (half * .7), 1, 0, 0, 0, 0);
    if (how == STOLEN && t % 10 == 0) l.sendParticles(p, ParticleTypes.SMOKE, true, false, cx, cy - half, cz, 2, .25, .05, .25, .004);
    if (how == GIVEN && t % 20 == 0) l.sendParticles(p, ParticleTypes.END_ROD, true, false, cx, cy, cz, 1, .4, .4, .05, .01);
  }
}
