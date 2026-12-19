package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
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
  static final String[] OBTAINABLE = {"vesper"};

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
    return true;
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
    for (int k = 0; k < 4; k++) {
      int line = (pact - 1) * 4 + k;
      int[] d = Hall.DIRS[k];
      double cx = Hall.originX(pact) + .5 + d[0] * 5, cz = .5 + d[1] * 5, cy = Hall.FLOOR + 7.6;
      // the plane of the tile faces the crossing: it spans the axis perpendicular to the nave
      double px = -d[1], pz = d[0];
      socket(p, l, cx, cy, cz, px, pz, how(p, line), p.tickCount);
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
