package br.noctis;

import br.noctis.NemesisData.Beat;
import br.noctis.NemesisData.BeatRec;
import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Entry;
import br.noctis.NemesisData.Epithet;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Memory;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The Nemesis engine (docs/NEMESIS.md sections 2 to 5): a chart of six ranks with a fixed number of seats per faction, the
 * power of an individual, the events that change it (the player is killed, flees or wins; a raid ends or loses its leader),
 * the daily work of a faction (experience, healing, fear, off-screen skirmishes and weekly duels, succession) and the lookup
 * the raid planner uses to take its commander and champion from the roster instead of inventing them.
 *
 * <p>Everything above the "server" section is a pure function of a {@link NemesisData} and a clock in ticks, so the tests can
 * run three hundred days in a second and a fixed seed gives the same history. The clock passed in is the game time plus the
 * days the {@code sim} command skipped ({@link NemesisData#skew}). The daily work of each faction falls on its own slot of
 * the day, and one faction at most is served per check (a check is once a second), so nothing runs in one big tick.
 */
final class Nemesis {
  private Nemesis() {}

  static final long DAY = 24000L;
  /** The check runs every EVERY ticks at offset AT (it never coincides with the world brain's cycles). */
  static final int EVERY = 20, AT = 13;
  /** Seats per rank, indexed by rank (rank 1 is unlimited), and the experience a Nemesis needs to stand in a seat of the rank. */
  static final int[] SEATS = {0, Integer.MAX_VALUE, 8, 6, 4, 2, 1};
  static final int[] XP = {0, 0, 60, 160, 320, 560, 900};
  static final int MAX_RANK = 6, CHART = 21;
  /** Fear above HIDE sends a Nemesis into hiding for a day; above EXILE it leaves the clan (the Prince never does). */
  static final int HIDE = 60, EXILE = 75;
  /** Experience: the player is killed, the player flees, a raid led (plus a breached home), a repelled raid, a week's duel won, the daily post and settlement. */
  static final int XP_KILL = 80, XP_FLED = 25, XP_RAID = 60, XP_BREACH = 40, XP_REPELLED = -20, XP_DUEL = 40, XP_POST = 8, XP_COMMAND = 20;
  /** A rival pair must be within this much power; a week's duel happens to a rank with this chance; the dice of a duel have this spread. */
  static final double DUEL_GAP = 60, DUEL_CHANCE = .35, DUEL_NOISE = 25;
  /** Off-screen skirmishes: the chance a faction fights on a day, that its leader wins, dies if he wins or loses, is wounded after a loss. */
  static final double SKIRMISH = .25, SKIRMISH_WIN = .6, DEATH_WIN = .05, DEATH_LOSS = .125, WOUND_LOSS = .3, LESSER_DEATH = .04;
  /** The first slot of a faction's daily work and the gap between factions (ticks into the day). */
  static final long SLOT0 = 1200, SLOT_GAP = 2600;

  /** Tests set these to force the switches, the pace and the cap regardless of the config. */
  static Boolean enabledOverride;
  static Double speedOverride;
  static Integer capOverride;
  /** Off-screen skirmishes of the daily tick; the tests that count events exactly turn them off. */
  static boolean skirmishes = true;

  static boolean enabled() {
    return enabledOverride != null ? enabledOverride : Config.nemesis();
  }

  static double speed() {
    return speedOverride != null ? speedOverride : Config.nemesisSpeed();
  }

  static int cap() {
    return Math.max(CHART + 1, capOverride != null ? capOverride : Config.nemesisMax());
  }

  // ------------------------------------------------------------------ power and experience

  /** power = 40 rank + xp / 20 + 6 traits + 4 scars + 8 kills - fear. */
  static double power(Rec n) {
    return 40.0 * n.rank + n.xp / 20.0 + 6.0 * Integer.bitCount(n.traits) + 4.0 * n.scars + 8.0 * n.kills - n.fear;
  }

  /** Experience scaled by the pace of the config; a loss is not scaled and never goes below nothing. */
  static void gain(Rec n, int xp) {
    n.xp = xp > 0 ? n.xp + (int) Math.round(xp * speed()) : Math.max(0, n.xp + xp);
  }

  static void scar(Rec n) {
    n.scars = Math.min(99, n.scars + 1);
    earn(n, Epithet.SCARRED, "");
    // a scar nobody saw happen lands where the seed puts it
    if (n.scarMask != 0xff) scar(n, Math.floorMod(n.seed >>> 3, 8) == 0 ? 0 : Math.floorMod(n.seed + n.scars * 5, NemesisPersona.SITES));
  }

  /** A scar that was seen to happen, at a site (NemesisPersona.FACE and the rest); a site that is marked already is not marked twice. */
  static void scar(Rec n, int site) {
    n.scarMask |= 1 << Math.floorMod(site, NemesisPersona.SITES);
    note(n, Beat.SCARRED, -1, null, "", Math.floorMod(site, NemesisPersona.SITES));
  }

  /** The beats of a life, at most 14 (the oldest forgotten). A negative {@code now} says the clock is not known here: the beat is dated from the last one. */
  static void note(Rec n, Beat kind, long now, UUID who, String a, int num) {
    long day = now >= 0 ? now / DAY : n.hist.isEmpty() ? Math.max(n.born, n.ranked) / DAY : n.hist.peekLast().day;
    n.hist.addLast(new BeatRec(day, kind, who, a == null ? "" : a, num));
    while (n.hist.size() > NemesisData.HIST) n.hist.removeFirst();
  }

  /** An epithet is only changed to a Slayer's, or given when it has none. */
  static void earn(Rec n, Epithet e, String arg) {
    if (n.epithet == Epithet.NONE || e == Epithet.SLAYER) {
      n.epithet = e;
      n.epithetArg = arg;
    }
  }

  static void know(Rec n, UUID player, int level) {
    if (player == null) return;
    int have = n.known.getOrDefault(player, 0);
    if (level <= have) return;
    if (have == 0 && level >= 1) note(n, Beat.MET, -1, player, "", 0);
    if (!n.known.containsKey(player) && n.known.size() >= NemesisData.KNOWN) {
      UUID drop = null;
      int low = 99;
      for (var e : n.known.entrySet()) if (e.getValue() < low) {
        low = e.getValue();
        drop = e.getKey();
      }
      if (drop != null) n.known.remove(drop);
    }
    n.known.put(player, Math.min(3, level));
  }

  static void remember(Rec n, Mem kind, UUID player, long now, long pos) {
    remember(n, kind, player, now, pos, -1);
  }

  /** As above, with the dimension index where it happened (WorldBrain#dim), so that a line can say how far away it was. Some kinds leave a beat in its life, and a mercy starts to ripen. */
  static void remember(Rec n, Mem kind, UUID player, long now, long pos, int dim) {
    var m = new Memory(kind, player, now, pos);
    m.dim = dim;
    n.memory.addLast(m);
    while (n.memory.size() > NemesisData.MEMORIES) n.memory.removeFirst();
    Beat beat = switch (kind) {
      case KILLED_YOU -> Beat.KILLED_YOU;
      case YOU_FLED -> Beat.YOU_FLED;
      case SPARED -> Beat.SPARED;
      case HUMILIATED -> Beat.HUMBLED;
      case YOU_KILLED_KIN -> Beat.LOST_KIN;
      default -> null;
    };
    if (beat != null) note(n, beat, now, player, "", 0);
    if (kind == Mem.SPARED) NemesisFate.spared(n, player, now);
  }

  static void seen(Rec n, int dim, long pos, long now) {
    n.seenDim = dim;
    n.seenPos = pos;
    n.seenAt = now;
  }

  // ------------------------------------------------------------------ the book: creating and pruning

  /**
   * Makes room for one more record of a faction: the oldest dead go first, then the oldest exiled, and, when {@code fledglings}
   * (the newcomer is of rank 2 or more), the weakest living fledgling. Returns false when nobody can be forgotten.
   */
  static boolean room(NemesisData d, int f, boolean fledglings) {
    while (d.fac[f].size() >= cap()) {
      var v = victim(d, f, fledglings);
      if (v == null) return false;
      d.remove(v);
    }
    return true;
  }

  /** Keeps a faction at its cap: only the dead and the exiled are forgotten. */
  static void prune(NemesisData d, int f) {
    while (d.fac[f].size() > cap()) {
      var v = victim(d, f, false);
      if (v == null) return;
      d.remove(v);
    }
  }

  private static Rec victim(NemesisData d, int f, boolean fledglings) {
    Rec best = null;
    for (var r : d.fac[f]) if (r.state == State.DEAD && (best == null || r.diedAt < best.diedAt)) best = r;
    if (best != null) return best;
    for (var r : d.fac[f]) if ((r.state == State.EXILED || r.state == State.RETIRED) && (best == null || Math.max(r.until, r.left) < Math.max(best.until, best.left))) best = r;
    if (best != null || !fledglings) return best;
    for (var r : d.fac[f]) if (r.rank == 1 && r.state == State.ALIVE && (best == null || power(r) < power(best))) best = r;
    return best;
  }

  /**
   * A new Nemesis of a faction at a rank: a name nobody holds, the traits drawn for the rank, the experience of its seat.
   * Returns null when the faction is at its cap and nobody can be forgotten. The dice are the ones it is given.
   */
  static Rec create(NemesisData d, int f, int rank, long now, Random rng) {
    if (!room(d, f, rank >= 2)) return null;
    int bloc = WorldBrain.bloc(f);
    var r = new Rec();
    r.id = new UUID(rng.nextLong(), rng.nextLong());
    r.faction = f;
    r.rank = Math.clamp(rank, 1, MAX_RANK);
    r.xp = XP[r.rank];
    r.traits = NemesisTraits.draw(bloc, r.rank, rng);
    r.name = NemesisPersona.name(f, rng, d::nameTaken);
    r.seed = rng.nextInt();
    r.born = r.ranked = now;
    d.add(r);
    note(r, Beat.RAISED, now, null, "", r.rank);
    NemesisLife.bond(d, r, rng);
    return r;
  }

  /** The chart of a faction is drawn the first time anything needs it: every seat from rank 2 to the Prince is held. */
  static void ensureSeeded(NemesisData d, int f, long now) {
    if (d.seeded[f]) return;
    d.seeded[f] = true;
    d.lastDay[f] = now / DAY;
    var rng = d.rnd();
    for (int r = MAX_RANK; r >= 2; r--) while (d.seated(f, r) < SEATS[r]) if (create(d, f, r, now, rng) == null) break;
    d.setDirty();
  }

  // ------------------------------------------------------------------ the chart: promotion and succession

  static boolean holdsSeat(Rec n) {
    return n.state.seated();
  }

  /** Ends the rivalry of a Nemesis (both sides). */
  static void unlink(NemesisData d, Rec n) {
    if (n.rival != null) {
      var o = d.get(n.rival);
      if (o != null && n.id.equals(o.rival)) o.rival = null;
      n.rival = null;
    }
  }

  /** A Nemesis takes a rank. {@code usurper} marks one who jumped a rank: it is less stable and gets a rival. */
  static void promote(NemesisData d, Rec n, int rank, long now, boolean usurper) {
    int old = n.rank;
    if (rank != old) unlink(d, n);
    n.rank = Math.clamp(rank, 1, MAX_RANK);
    n.ranked = now;
    n.usurper = usurper;
    if (n.rank == MAX_RANK && old < MAX_RANK && now < d.avengeUntil[n.faction] && d.avenger[n.faction] != null) {
      Seat.avenge(n, d, n.faction, d.avenger[n.faction], now);
      remember(n, Mem.YOU_KILLED_KIN, d.avenger[n.faction], now, 0);
    }
    if (n.rank > old) {
      note(n, Beat.PROMOTED, now, null, "", n.rank);
      d.log(now, usurper ? Chron.USURPED : Chron.PROMOTED, n.faction, n.name, "", n.rank);
      NemesisBody.rose(n);
      NemesisLife.hearth.effect(n, NemesisLife.Fate.ROSE);
      if (n.turned == null) NemesisLife.contested(d, n, old, now);
      if (usurper) {
        earn(n, Epithet.USURPER, "");
        Rec rival = null;
        for (var o : d.fac[n.faction]) if (o != n && o.rank == n.rank && o.state.seated() && o.rival == null && (rival == null || power(o) > power(rival))) rival = o;
        if (rival != null && n.rival == null) {
          n.rival = rival.id;
          rival.rival = n.id;
        }
      }
    }
    d.setDirty();
  }

  /** What a seat is awarded by: power, and the patronage of a player to a Mole who still serves (Mole.bonus). */
  static double claim(Rec n) {
    return power(n) + Mole.bonus(n) + (n.heir ? Seat.HEIR_BONUS : 0);
  }

  /** The seated Nemesis of a rank with the most power and at least the experience asked for, or null. A captive is never promoted. */
  private static Rec best(List<Rec> list, int rank, int minXp) {
    Rec best = null;
    for (var r : list) if (r.rank == rank && r.state.seated() && r.state != State.CAPTIVE && r.xp >= minXp && (best == null || claim(r) > claim(best))) best = r;
    return best;
  }

  /**
   * Succession (section 4, point 6), top down so that a vacancy pulls the chain up: a seat is taken by the most powerful of
   * the rank below who has the experience; failing that by the most powerful two ranks below with four fifths of it, who is
   * marked a usurper; a vacant seat of rank 2 is taken by a fledgling or by a grunt who earned a name; the Prince's seat is
   * never left empty (the strongest of the chart is acclaimed, or a stranger takes it). Returns how many seats were filled.
   */
  static int fill(NemesisData d, int f, long now) {
    ensureSeeded(d, f, now);
    var list = d.fac[f];
    int filled = 0;
    var rng = d.rnd();
    // a pass that fills a low rank can give a higher one the candidate it lacked, so the pass is repeated while it makes progress
    for (int pass = 0, last = -1; pass < 3 && filled != last; pass++) {
      last = filled;
      for (int r = MAX_RANK; r >= 2; r--) {
        while (d.seated(f, r) < SEATS[r]) {
          // an Orphaned House leaves the Prince's seat empty for three days (Seat#orphan)
          if (r == MAX_RANK && now < d.orphanUntil[f]) break;
          var pick = best(list, r - 1, XP[r]);
          boolean usurper = false;
          if (pick == null && r >= 3) {
            pick = best(list, r - 2, (int) Math.ceil(XP[r] * .8));
            usurper = pick != null;
          }
          if (pick == null && r == MAX_RANK) {
            // the Prince's seat is never left empty: the strongest of the highest rank that has anyone is acclaimed
            for (int k = MAX_RANK - 1; k >= 2 && pick == null; k--) pick = best(list, k, 0);
            usurper = pick != null && (pick.rank < r - 1 || pick.xp < XP[r]);
          }
          if (pick == null && (r == 2 || r == MAX_RANK)) {
            pick = create(d, f, r, now, rng);
            if (pick == null) break;
            d.log(now, Chron.NAMED, f, pick.name, "", r);
            filled++;
            continue;
          }
          if (pick == null) break;
          promote(d, pick, r, now, usurper);
          filled++;
        }
      }
    }
    if (filled > 0) d.setDirty();
    return filled;
  }

  /** Experience alone raises a Nemesis one rank when the seat above is empty. Returns whether it rose. */
  static boolean rise(NemesisData d, Rec n, long now) {
    int r = n.rank + 1;
    if (r > MAX_RANK || !holdsSeat(n) || n.state == State.CAPTIVE || n.xp < XP[r] || d.seated(n.faction, r) >= SEATS[r]) return false;
    promote(d, n, r, now, false);
    d.pend |= 1 << n.faction;
    return true;
  }

  // ------------------------------------------------------------------ events

  /** A Nemesis dies: it keeps its record (the chronicle and the record remember) but not its seat. */
  static void kill(NemesisData d, Rec n, long now, int how, String by) {
    kill(d, n, now, how, by, null);
  }

  /** As {@link #kill(NemesisData, Rec, long, int, String)}; {@code killer} is the player behind it, whose name the kin will remember. */
  static void kill(NemesisData d, Rec n, long now, int how, String by, UUID killer) {
    if (n.state == State.DEAD) return;
    n.state = State.DEAD;
    n.how = how;
    n.by = by;
    n.diedAt = now;
    n.entity = null;
    n.usurper = false;
    unlink(d, n);
    switch (how) {
      case 1 -> d.log(now, Chron.SLAIN, n.faction, n.name, by, n.rank);
      case 2 -> d.log(now, Chron.FELL_RAID, n.faction, n.name, by, n.rank);
      case 3 -> d.log(now, Chron.DUEL_DEAD, n.faction, by, n.name, n.rank);
      case 5 -> d.log(now, Chron.COUP, n.faction, by, n.name, n.rank);
      case 6 -> {}
      default -> d.log(now, Chron.SLAIN_OTHER, n.faction, n.name, by, n.rank);
    }
    note(n, Beat.DEFEATED, now, killer, by, how);
    NemesisBonds.grief(d, n, now, how, by);
    d.pend |= 1 << n.faction;
    d.setDirty();
    NemesisLife.legacy(d, n, now, how, by, killer);
    NemesisLife.hearth.effect(n, NemesisLife.Fate.FELL);
    Quests.nemesisDied(n.id, how, by);
  }

  /** Leaves the clan: the seat is vacant and the name stays on the record. The Prince never flees. */
  static void exile(NemesisData d, Rec n, long now) {
    exile(d, n, now, false);
  }

  /** As {@link #exile(NemesisData, Rec, long)}; {@code framed} says that a Mole's forged proof drove it out, which the chronicle tells differently. */
  static void exile(NemesisData d, Rec n, long now, boolean framed) {
    if (n.state == State.EXILED || n.state == State.DEAD) return;
    n.state = State.EXILED;
    n.until = now;
    note(n, Beat.EXILED, now, null, "", framed ? 1 : 0);
    n.defect = NemesisVerbs.refuge(n);
    n.usurper = false;
    unlink(d, n);
    d.log(now, framed ? Chron.FRAMED : Chron.EXILED, n.faction, n.name, "", n.rank);
    d.pend |= 1 << n.faction;
    d.setDirty();
  }

  /**
   * The player was killed by an individual of faction f. If the killer is not a Nemesis yet it becomes one: a name, two traits,
   * rank 2 when that seat is vacant else rank 1. The killer gains 80 experience, a kill, a memory, a one in three scar and
   * a rank step when it has the experience and the seat above is free. Returns the Nemesis (null when the faction is at its cap).
   */
  static Rec playerKilled(NemesisData d, Rec n, int f, UUID player, String pname, long now, long pos, int dim) {
    ensureSeeded(d, f, now);
    var rng = d.rnd();
    if (n == null) {
      n = create(d, f, d.seated(f, 2) < SEATS[2] ? 2 : 1, now, rng);
      if (n == null) return null;
      d.log(now, Chron.NAMED, f, n.name, "", n.rank);
    }
    gain(n, XP_KILL);
    n.kills++;
    if (rng.nextDouble() < .3) scar(n);
    n.fear = Math.max(0, n.fear - 5);
    earn(n, Epithet.SLAYER, pname);
    remember(n, Mem.KILLED_YOU, player, now, pos, dim);
    n.marks |= NemesisArc.BRAND;
    know(n, player, 1);
    seen(n, dim, pos, now);
    d.log(now, Chron.KILLED_PLAYER, f, n.name, pname, n.rank);
    rise(d, n, now);
    d.setDirty();
    return n;
  }

  /** The player left a fight with it alive: +25 experience, a little braver, remembers it, and the player now knows it was a fight (knowledge 2). */
  static void playerFled(NemesisData d, Rec n, UUID player, String pname, long now, long pos, int dim) {
    if (n.state == State.DEAD) return;
    gain(n, XP_FLED);
    n.fear = Math.max(0, n.fear - 5);
    remember(n, Mem.YOU_FLED, player, now, pos, dim);
    know(n, player, 2);
    seen(n, dim, pos, now);
    d.log(now, Chron.DROVE_OFF, n.faction, n.name, pname, n.rank);
    rise(d, n, now);
    d.setDirty();
  }

  /**
   * The player killed it. It is dead and its seat is vacant; the captains of its faction (rank 3 and up) are afraid (+10) and
   * remember a death among their own; the player knows it (2). Returns how many captains were frightened.
   */
  static int playerWon(NemesisData d, Rec n, UUID player, String pname, long now, long pos, int dim) {
    if (n.state == State.DEAD) return 0;
    seen(n, dim, pos, now);
    know(n, player, 2);
    kill(d, n, now, 1, pname, player);
    int scared = 0;
    for (var o : d.fac[n.faction]) {
      if (o == n || o.rank < 3 || !o.state.seated()) continue;
      o.fear = Math.min(100, o.fear + 10);
      remember(o, Mem.YOU_KILLED_KIN, player, now, pos);
      scared++;
    }
    Mole.shaken(d, n.faction, player, 8);
    return scared;
  }

  /** How a raid ended for its leaders. */
  enum Result {
    WON,
    BREACHED,
    STALEMATE,
    REPELLED
  }

  /**
   * A raid ended with the Nemesis still alive: it led one more raid; a win is +60 experience, a breached home +40 more, a stalemate
   * half, a repelled raid -20 with a one in three scar and a one in three wound of one to three days.
   */
  static void raidEnd(NemesisData d, Rec n, Result result, long now, Random rng) {
    if (n.state == State.DEAD) return;
    n.raids++;
    switch (result) {
      case WON -> gain(n, XP_RAID);
      case BREACHED -> gain(n, XP_RAID + XP_BREACH);
      case STALEMATE -> gain(n, XP_RAID / 2);
      case REPELLED -> {
        gain(n, XP_REPELLED);
        if (rng.nextDouble() < .3) scar(n);
        if (rng.nextDouble() < WOUND_LOSS) wound(n, now, 1 + rng.nextInt(3));
      }
    }
    if (n.raids >= 5) earn(n, Epithet.WARLORD, "");
    d.setDirty();
  }

  static void wound(Rec n, long now, int days) {
    if (n.state != State.ALIVE) return;
    n.state = State.WOUNDED;
    n.until = now + days * DAY;
  }

  // ------------------------------------------------------------------ the daily work of a faction

  /**
   * One in-game day of a faction, in the order of the simulation of tools/nemesis_sim.py: everyone wakes if their time is up,
   * earns experience (the post, and half of the captains a settlement), loses two points of fear and may hide or leave; the
   * faction may fight a skirmish off-screen; on its weekly day two rivals may duel; then the chart is refilled and the book
   * trimmed. {@code day} is the logical day (the weekday of the duels is {@code (day + faction) mod 7}).
   */
  static void dailyTick(NemesisData d, int f, long day, long now) {
    ensureSeeded(d, f, now);
    var rng = d.rnd();
    var list = d.fac[f];
    for (var n : new ArrayList<>(list)) {
      if (n.state == State.DEAD || n.state == State.EXILED || n.state == State.RETIRED) continue;
      if ((n.state == State.WOUNDED || n.state == State.HIDING) && now >= n.until) n.state = State.ALIVE;
      if (n.state == State.ALIVE) gain(n, XP_POST + (n.rank >= 3 && rng.nextBoolean() ? XP_COMMAND : 0));
      n.fear = NemesisQuirks.is(n, 1, 5) ? 0 : Math.max(0, n.fear - 2);
      if (n.fear > EXILE && n.rank < MAX_RANK) exile(d, n, now);
      else if (n.fear > HIDE && n.state == State.ALIVE) {
        n.state = State.HIDING;
        n.until = now + DAY;
        d.log(now, Chron.HIDES, f, n.name, "", n.rank);
      }
    }
    var elder = Seat.ofFaction(f);
    if (elder != null) Seat.succession(d, elder, now);
    if (skirmishes) skirmish(d, f, now, rng);
    if (Math.floorMod(day + f, 7) == 0) duels(d, f, now, rng);
    NemesisLife.day(d, f, now, rng);
    fill(d, f, now);
    prune(d, f);
    d.pend &= ~(1 << f);
    d.setDirty();
  }

  /** An off-screen fight of the faction with a rival: its strongest captain leads it. */
  static void skirmish(NemesisData d, int f, long now, Random rng) {
    if (rng.nextDouble() >= SKIRMISH) return;
    var list = d.fac[f];
    Rec lead = null;
    double top = -1e9;
    for (var n : list) {
      if (n.state != State.ALIVE || n.rank < 3 || n.rank > 5) continue;
      double p = power(n) + rng.nextDouble() * 30;
      if (p > top) {
        top = p;
        lead = n;
      }
    }
    if (lead != null) {
      boolean win = rng.nextDouble() < SKIRMISH_WIN;
      raidEndQuiet(d, lead, win, now, rng);
      if (rng.nextDouble() < (win ? DEATH_WIN : DEATH_LOSS)) kill(d, lead, now, 2, "");
    }
    // lesser units fall too
    var pool = new ArrayList<Rec>();
    for (var n : list) if (n.state != State.DEAD && n.state != State.EXILED && n.state != State.RETIRED) pool.add(n);
    for (int i = 0; i < 2 && !pool.isEmpty(); i++) {
      var n = pool.remove(rng.nextInt(pool.size()));
      if (n.rank <= 2 && rng.nextDouble() < LESSER_DEATH && n.state != State.DEAD) kill(d, n, now, 2, "");
    }
  }

  /** A skirmish counts as a raid for its leader's experience, scars and wounds, but not as one of the raids it led for the player. */
  private static void raidEndQuiet(NemesisData d, Rec n, boolean win, long now, Random rng) {
    if (win) gain(n, XP_RAID);
    else {
      gain(n, XP_REPELLED);
      if (rng.nextDouble() < .3) scar(n);
      if (rng.nextDouble() < WOUND_LOSS) wound(n, now, 1 + rng.nextInt(3));
    }
  }

  /** Rivals of the same rank with a similar power are linked, and a pair may fight a duel. */
  static void duels(NemesisData d, int f, long now, Random rng) {
    var list = d.fac[f];
    for (int r = 2; r <= MAX_RANK; r++) {
      var pool = new ArrayList<Rec>();
      for (var n : list) if (n.rank == r && n.state == State.ALIVE) pool.add(n);
      if (pool.size() < 2) continue;
      pool.sort(Comparator.comparingDouble(Nemesis::power).reversed().thenComparing(n -> n.name));
      for (int i = 0; i + 1 < pool.size(); i++) {
        var a = pool.get(i);
        var b = pool.get(i + 1);
        if (a.rival == null && b.rival == null && Math.abs(power(a) - power(b)) <= DUEL_GAP) {
          a.rival = b.id;
          b.rival = a.id;
        }
      }
      if (rng.nextDouble() >= DUEL_CHANCE) continue;
      Rec a = null, b = null;
      for (var n : pool) {
        var o = d.get(n.rival);
        if (o != null && o.rank == r && o.state == State.ALIVE && pool.contains(o)) {
          a = n;
          b = o;
          break;
        }
      }
      if (a == null) {
        a = pool.remove(rng.nextInt(pool.size()));
        b = pool.get(rng.nextInt(pool.size()));
        if (Math.abs(power(a) - power(b)) > DUEL_GAP) continue;
      }
      duel(d, a, b, now, rng);
    }
  }

  /** A favour owed tilts a duel: a Nemesis the player has done a favour for fights with fifteen points more. */
  static double tilt(Rec n) {
    for (var m : n.memory) if (m.kind == Mem.FAVOUR) return 15;
    return 0;
  }

  /** Power and noise decide. The winner earns 40 experience and a one in three scar; the loser dies once in three or is wounded for two to five days and is a little afraid. */
  static void duel(NemesisData d, Rec a, Rec b, long now, Random rng) {
    double pa = power(a) + tilt(a) - (a.usurper ? 10 : 0) + rng.nextGaussian() * DUEL_NOISE;
    double pb = power(b) + tilt(b) - (b.usurper ? 10 : 0) + rng.nextGaussian() * DUEL_NOISE;
    var w = pa > pb ? a : b;
    var l = w == a ? b : a;
    gain(w, XP_DUEL);
    if (rng.nextDouble() < .4) scar(w);
    w.won++;
    l.lost++;
    w.usurper = false;
    if (w.won >= 2) earn(w, Epithet.UNBROKEN, "");
    w.rival = null;
    l.rival = null;
    if (rng.nextDouble() < .35) kill(d, l, now, 3, w.name);
    else {
      l.state = State.WOUNDED;
      l.until = now + (2 + rng.nextInt(4)) * DAY;
      l.fear = Math.min(100, l.fear + 10);
      d.log(now, Chron.DUEL_WON, w.faction, w.name, l.name, w.rank);
      // a life left to a beaten rival is a debt (NemesisBonds), unless the winner spared it for nothing
      if (rng.nextInt(2) == 0) NemesisBonds.tie(d, l.id, w.id, NemesisBonds.Rel.DEBT, NemesisBonds.DEBT_W, now);
    }
    d.pend |= 1 << w.faction;
    d.setDirty();
  }

  // ------------------------------------------------------------------ the check, once a second

  /** Slot of a faction's daily work, ticks into the day. */
  static long slot(int f) {
    return SLOT0 + f * SLOT_GAP;
  }

  /**
   * The check: on its tick of the second it serves one faction at most, a faction whose day has come and whose slot has passed
   * (the oldest owed days first, never more than a week behind), else one with a vacancy waiting. Returns the faction served
   * or -1. Cheap on every other tick.
   */
  static int check(NemesisData d, long now) {
    if (Math.floorMod(now, EVERY) != AT) return -1;
    long day = now / DAY, into = now % DAY;
    for (int f = 0; f < NemesisData.F; f++) {
      if (into < slot(f)) continue;
      if (!d.seeded[f]) {
        // a world meeting the system for the first time: no catch-up, the first day is today
        dailyTick(d, f, day, now);
        d.lastDay[f] = day;
        return f;
      }
      if (d.lastDay[f] >= day) continue;
      d.lastDay[f] = Math.min(Math.max(d.lastDay[f] + 1, day - 6), day);
      dailyTick(d, f, d.lastDay[f], now);
      return f;
    }
    if (d.pend != 0) {
      int f = Integer.numberOfTrailingZeros(d.pend);
      d.pend &= ~(1 << f);
      if (d.seeded[f]) {
        fill(d, f, now);
        prune(d, f);
      }
      d.setDirty();
      return f;
    }
    return -1;
  }

  // ------------------------------------------------------------------ the roster for the raid planner

  /**
   * A living Nemesis of the faction to lead a raid: the rank asked for, else the nearest one below, else the nearest above (never
   * the Prince), the most powerful of them; one who is hiding, wounded, captive, exiled, dead or already out is not offered.
   * When no one is free a fresh grunt who earned a name is made and enters the roster. Null only when the faction is at its cap
   * and nobody can be forgotten.
   */
  static Rec leader(NemesisData d, int f, int want, long now, Predicate<Rec> busy) {
    ensureSeeded(d, f, now);
    Rec best = null;
    int bd = 99;
    for (var n : d.fac[f]) {
      if (n.state != State.ALIVE || n.turned != null || n.rank >= MAX_RANK || busy.test(n)) continue;
      int dist = Math.abs(n.rank - want) * 2 + (n.rank > want ? 1 : 0);
      if (NemesisQuirks.is(n, 0, 5) || NemesisQuirks.is(n, 2, 8)) dist -= 2;
      if (dist < bd || dist == bd && power(n) > power(best)) {
        best = n;
        bd = dist;
      }
    }
    if (best != null) return best;
    var rng = d.rnd();
    var g = create(d, f, 1, now, rng);
    if (g != null) d.log(now, Chron.NAMED, f, g.name, "", 1);
    return g;
  }

  // ------------------------------------------------------------------ text

  static String rankKey(int bloc, int rank) {
    return NemesisTraits.RANKS[Math.clamp(bloc, 0, 2)][Math.clamp(rank, 1, MAX_RANK) - 1];
  }

  static Component rankName(int bloc, int rank) {
    return T.tr(rankKey(bloc, rank));
  }

  /** The name in the colour of its faction. */
  static Component name(Rec n) {
    return T.col(Denizens.FACTIONS[n.faction].color(), Component.literal(n.name));
  }

  /** Rank and name: "Prince Valerian Dusk" without the faction. */
  static Component plain(Rec n) {
    return Component.empty().append(rankName(n.bloc(), n.rank)).append(" ").append(name(n));
  }

  static Component epithetText(Rec n) {
    return switch (n.epithet) {
      case SLAYER -> T.tr("Slayer of %s", n.epithetArg);
      case USURPER -> T.tr("the Usurper");
      case SCARRED -> T.tr("the Scarred");
      case UNBROKEN -> T.tr("the Unbroken");
      case WARLORD -> T.tr("the Warlord");
      case AVENGER -> T.tr("the Avenger");
      default -> Component.empty();
    };
  }

  /** A line of the chronicle in the reader's language. */
  static Component line(Entry e) {
    int bloc = WorldBrain.bloc(e.faction);
    return switch (e.kind) {
      case NAMED -> T.tr("%s earned a name among the %s.", e.a, Denizens.FACTIONS[e.faction].title());
      case PROMOTED -> T.tr("%s rose to %s.", e.a, rankName(bloc, e.n));
      case USURPED -> T.tr("%s seized the rank of %s.", e.a, rankName(bloc, e.n));
      case KILLED_PLAYER -> T.tr("%s killed %s.", e.a, e.b);
      case DROVE_OFF -> T.tr("%s drove %s away.", e.a, e.b);
      case SLAIN -> T.tr("%s was slain by %s.", e.a, e.b);
      case FELL_RAID -> T.tr("%s fell in a raid.", e.a);
      case DUEL_DEAD -> T.tr("%s killed %s in a duel for the rank.", e.a, e.b);
      case DUEL_WON -> T.tr("%s defeated %s in a duel.", e.a, e.b);
      case EXILED -> T.tr("%s fled the clan.", e.a);
      case HIDES -> T.tr("%s went into hiding.", e.a);
      case SLAIN_OTHER -> T.tr("%s met their end.", e.a);
      case ELDER_FELL -> e.b.isEmpty() ? T.tr("%s, Elder of the House, fell in the Seat.", e.a) : T.tr("%s, Elder of the House, was slain by %s.", e.a, e.b);
      case ELDER_GAVE -> T.tr("%s, Elder of the House, gave %s a place at the table.", e.a, e.b);
      case FRAMED -> T.tr("%s was condemned on a forged proof and fled the clan.", e.a);
      case ELDER_ROBBED -> T.tr("%s, Elder of the House, was robbed of the Tessera in sleep by %s.", e.a, e.b);
      case ELDER_ABDICATED -> T.tr("%s, Elder of the House, abdicated and named %s heir.", e.a, e.b);
      case MENTORED -> T.tr("%s took %s under its wing.", e.a, e.b);
      case FEUD_SWORN -> T.tr("%s and %s were set against each other for the seat.", e.a, e.b);
      case COUP -> T.tr("%s struck down %s and took the place.", e.a, e.b);
      case RETIRED -> T.tr("%s laid down arms and left the service.", e.a);
      case LEGACY -> T.tr("%s took up the weapon of %s.", e.a, e.b);
      case LOVERS -> T.tr("%s and %s were seen together.", e.a, e.b);
      case DEFECTED -> T.tr("%s took service in the %s.", e.a, Denizens.FACTIONS[e.faction].title());
      case CHALLENGED -> T.tr("%s challenged %s to single combat.", e.a, e.b);
      case EXECUTED_BY_CLAN -> T.tr("%s was condemned by its own clan.", e.a);
      case VENGEANCE -> T.tr("%s swore vengeance for %s.", e.a, e.b);
      case ALLIED -> T.tr("%s and %s swore to stand together.", e.a, e.b);
      case BETRAYAL -> T.tr("%s betrayed %s.", e.a, e.b);
      case DEBT_PAID -> T.tr("%s repaid the life it owed %s.", e.a, e.b);
      case GHOST -> e.b.isEmpty() ? T.tr("The ghost of %s was seen at its grave.", e.a) : T.tr("The ghost of %s was seen, and %s did not sleep.", e.a, e.b);
      case ADAPTED -> T.tr("%s learned to shrug off %s.", e.a, T.tr(NemesisArc.CLASS_NAME[Math.floorMod(e.n, NemesisArc.CLASSES)]));
      case ROBBED -> T.tr("%s took a trophy from %s.", e.a, e.b);
      case POISONED -> T.tr("%s poisoned the people around %s.", e.a, e.b);
      case AVENGER_SWORN -> T.tr("%s swore to find %s.", e.a, e.b);
      case SPARED_RETURNS -> T.tr("%s, once spared, left the clan to serve the one who spared it.", e.a);
      case SPARED_TURNS -> T.tr("%s, once spared, turned on the one who spared it.", e.a);
      case MOLE_FOUND -> e.b.isEmpty() ? T.tr("%s was found out as a traitor and fled the clan.", e.a) : T.tr("%s, a traitor, sold its master to the House and fled.", e.a);
    };
  }

  // ------------------------------------------------------------------ server: the book, the tick, the events

  static NemesisData data(MinecraftServer s) {
    return NemesisData.of(s);
  }

  /** The engine clock: the game time plus the days the sim command skipped. */
  static long clock(NemesisData d, long gameTime) {
    return gameTime + d.skew;
  }

  /** Measured cost of the check since the server started: nanoseconds, ticks seen, the longest single tick, factions served. */
  static long statNanos, statTicks, statMax, statServed;

  static void resetStats() {
    statNanos = statTicks = statMax = statServed = 0;
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("Nemesis.onTick", Nemesis::onTick));
    bus.addListener(Nemesis::onDeath);
    bus.addListener(Nemesis::onHurt);
    NemesisFate.init();
    bus.addListener((RegisterCommandsEvent e) -> NemesisCommand.register(e.getDispatcher()));
  }

  /** The overworld clock drives the check. Early out on 19 ticks of 20. */
  static void onTick(ServerTickEvent.Post e) {
    if (!enabled()) return;
    var server = e.getServer();
    long gt = server.overworld().getGameTime();
    if (Math.floorMod(gt, EVERY) != AT) return;
    long t0 = System.nanoTime();
    var d = data(server);
    if (check(d, clock(d, gt)) >= 0) statServed++;
    flee(server, gt);
    long dt = System.nanoTime() - t0;
    statTicks++;
    statNanos += dt;
    if (dt > statMax) statMax = dt;
  }

  /** The faction an individual fights for, or -1: a raid unit, a guard, a bounty hunter, or the body of a Nemesis. */
  static int factionOf(Entity e) {
    var tag = e.getPersistentData();
    int f = -1;
    if (RaidForces.unit(e)) f = tag.getIntOr("noctisRaidF", -1);
    else if (tag.getIntOr("noctisGuard", 0) == 1 || tag.getIntOr("noctisBounty", 0) == 1) f = tag.getIntOr("noctisFaction", -1);
    return f >= 0 && f < NemesisData.F ? f : -1;
  }

  /** The Nemesis a body belongs to, if the book still has it. */
  static Rec bodyOf(NemesisData d, Entity e) {
    return d.get(NemesisData.uuid(e.getPersistentData().getStringOr("noctisNemesis", "")));
  }

  /** Ties a body to its Nemesis: a tag, the link in the record, its name above its head. */
  static void link(Rec n, Mob m) {
    m.getPersistentData().putString("noctisNemesis", n.id.toString());
    n.entity = m.getUUID();
    NemesisBody.dress(m, n);
    m.setCustomName(NemesisBody.title(n));
    m.setCustomNameVisible(true);
    m.setPersistenceRequired();
  }

  static int dim(ServerLevel l) {
    return WorldBrain.get(l).dim(l.dimension().identifier());
  }

  /** The player died to a faction's fighter: the signature loop of the system. */
  static void onDeath(LivingDeathEvent e) {
    if (!enabled() || !(e.getEntity().level() instanceof ServerLevel l) || l.isClientSide()) return;
    var victim = e.getEntity();
    var server = l.getServer();
    if (victim instanceof ServerPlayer p) {
      if (!(e.getSource().getEntity() instanceof Mob m)) {
        // the player died to something else in the middle of a fight with a Nemesis: that is a flight
        var fight = FIGHTS.remove(p.getUUID());
        if (fight != null && l.getGameTime() - fight.at < 600 && l.getEntity(fight.mob) instanceof Mob body && body.isAlive()) fled(server, l, p, body, l.getGameTime());
        return;
      }
      FIGHTS.remove(p.getUUID());
      var d = data(server);
      long now = clock(d, l.getGameTime());
      var n = bodyOf(d, m);
      int f = n != null ? n.faction : factionOf(m);
      if (f < 0) return;
      boolean again = NemesisBody.stale(n, p.getUUID(), now);
      n = playerKilled(d, n, f, p.getUUID(), p.getPlainTextName(), now, m.blockPosition().asLong(), dim(l));
      if (n == null) return;
      if (n.memory.peekLast() != null) n.memory.peekLast().note = NemesisScenes.noteOf(p);
      if (again) gain(n, -XP_KILL * 3 / 4);
      link(n, m);
      NemesisBody.slew(p, m);
      Noctis.say(p, T.tr("§c%s has your name now, and will not forget it.", plain(n)));
      return;
    }
    if (!(victim instanceof Mob m)) return;
    var tag = m.getPersistentData().getStringOr("noctisNemesis", "");
    if (tag.isEmpty()) return;
    // a raid's commander or champion is settled by the raid (Raids.unitDied), everything else here
    if (RaidForces.unit(m) && (RaidForces.roleOf(m) == RaidForces.Role.COMMANDER || RaidForces.roleOf(m) == RaidForces.Role.CHAMPION)) return;
    var d = data(server);
    var n = bodyOf(d, m);
    FIGHTS.values().removeIf(x -> x.mob.equals(m.getUUID()));
    if (n == null) return;
    long now = clock(d, l.getGameTime());
    if (e.getSource().getEntity() instanceof ServerPlayer p) {
      won(server, l, p, n, m.blockPosition(), now);
      net.minecraft.world.level.block.Block.popResource(l, m.blockPosition(), NemesisBody.trophy(n));
      NemesisArc.returnLoot(l, d, n, m.blockPosition());
    }
    else {
      kill(d, n, now, 4, "");
    }
    if (n.state == State.DEAD && n.rank >= 3) NemesisLife.bury(l, n, m.blockPosition());
  }

  /** The player killed a Nemesis (a body in the world or the commander of a raid): the world takes notice. */
  static void won(MinecraftServer server, ServerLevel l, ServerPlayer p, Rec n, BlockPos at, long now) {
    var d = data(server);
    int scared = playerWon(d, n, p.getUUID(), p.getPlainTextName(), now, at.asLong(), dim(l));
    if (n.rank >= 3) {
      var b = WorldBrain.get(l);
      b.addGrudge(p.getUUID(), p.getPlainTextName(), n.faction, (n.rank - 2) * 3, WorldBrain.Cause.OTHER, dim(l), at.getX(), at.getZ(), 0, l.getGameTime());
      b.addRumour(WorldBrain.Cause.OTHER, p.getPlainTextName(), 20 + 8 * n.rank, dim(l), at.getX(), at.getZ(), l.getGameTime(), 1 << n.faction);
    }
    Sounds.to(p, "nemesis.fall", 1, 1);
    Rewards.pay(p, (long) Rewards.NEMESIS * n.rank, T.tr("%s is dead", plain(n)));
    Noctis.say(p, T.tr("§a%s is dead. %s of its clan are afraid.", plain(n), scared));
  }

  /** A raid's commander or champion died: by the player or in the fray. */
  static void raidDeath(MinecraftServer server, UUID id, ServerLevel l, UUID killer, BlockPos at, long gameNow) {
    if (!enabled()) return;
    var d = data(server);
    var n = d.get(id);
    if (n == null || n.state == State.DEAD) return;
    long now = clock(d, gameNow);
    var p = killer == null ? null : server.getPlayerList().getPlayer(killer);
    if (p != null) {
      won(server, l, p, n, at, now);
      Quests.give(p, NemesisBody.trophy(n));
    } else kill(d, n, now, 2, "");
  }

  /** A raid ended with its leaders alive. */
  static void raidEnd(MinecraftServer server, UUID id, Result result, long gameNow) {
    if (!enabled()) return;
    var d = data(server);
    var n = d.get(id);
    if (n == null) return;
    raidEnd(d, n, result, clock(d, gameNow), d.rnd());
  }

  // ---- fights: a body of a Nemesis that the player hit and then left alive

  record Fight(UUID mob, long at) {}

  /** Runtime only: who hit which body of a Nemesis last. At most 32 players. */
  static final Map<UUID, Fight> FIGHTS = new HashMap<>();

  static void onHurt(LivingDamageEvent.Post e) {
    if (!enabled() || FIGHTS.size() > 32) return;
    if (e.getSource().getEntity() instanceof ServerPlayer p && e.getEntity() instanceof Mob m && !m.getPersistentData().getStringOr("noctisNemesis", "").isEmpty() && m.isAlive())
      opened(p, m);
  }

  /** The first blow of a fight, or the first after twelve quiet seconds, is answered in the voice of the Nemesis' kind. */
  private static void opened(ServerPlayer p, Mob m) {
    long now = m.level().getGameTime();
    var last = FIGHTS.put(p.getUUID(), new Fight(m.getUUID(), now));
    if (last != null && last.mob.equals(m.getUUID()) && now - last.at < 240) return;
    if (!(m.level() instanceof ServerLevel l)) return;
    Rec n;
    try {
      n = data(l.getServer()).get(UUID.fromString(m.getPersistentData().getStringOr("noctisNemesis", "")));
    } catch (IllegalArgumentException bad) {
      return;
    }
    if (n == null) return;
    int bloc = WorldBrain.bloc(n.faction);
    l.playSound(null, m.getX(), m.getY(), m.getZ(), Sounds.get("nemesis.taunt." + (bloc == 0 ? "vampire" : bloc == 1 ? "wolf" : "hunter")), net.minecraft.sounds.SoundSource.HOSTILE, 1.7f, .95f + l.getRandom().nextFloat() * .1f);
  }

  /** Once a second: a fight left more than ten seconds ago with the body still standing is a flight when the player is far or gone. */
  private static void flee(MinecraftServer server, long gt) {
    if (FIGHTS.isEmpty()) return;
    var it = FIGHTS.entrySet().iterator();
    while (it.hasNext()) {
      var e = it.next();
      var f = e.getValue();
      if (gt - f.at < 200) continue;
      var p = server.getPlayerList().getPlayer(e.getKey());
      if (p == null || gt - f.at > 6000 || !(p.level() instanceof ServerLevel l)) {
        it.remove();
        continue;
      }
      var body = l.getEntity(f.mob);
      if (body instanceof Mob m && m.isAlive() && p.distanceToSqr(m) < 32 * 32) continue;
      it.remove();
      if (body instanceof Mob m && m.isAlive()) fled(server, l, p, m, gt);
    }
  }

  private static void fled(MinecraftServer server, ServerLevel l, ServerPlayer p, Mob body, long gt) {
    var d = data(server);
    var n = bodyOf(d, body);
    if (n == null) return;
    playerFled(d, n, p.getUUID(), p.getPlainTextName(), clock(d, gt), body.blockPosition().asLong(), dim(l));
    if (n.memory.peekLast() != null) n.memory.peekLast().note = NemesisScenes.noteOf(p);
    Noctis.say(p, T.tr("§7%s will remember that you ran.", plain(n)));
  }
}
