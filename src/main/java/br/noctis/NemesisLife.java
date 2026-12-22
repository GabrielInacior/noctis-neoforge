package br.noctis;

import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;

/**
 * The life of a Nemesis when nobody is looking (docs/NEMESIS.md section 11): who trains whom, who is whose blood or lover, rivalries that
 * grow into feuds, a captain that plots against its superior, a veteran that retires, one that is thrown out and takes service in
 * another house, and what is left behind when one dies (an heir, a weapon passed on, kin that swear vengeance, a grave). Also the
 * rules of a recruit: how many a player may hold, what the orders do while the player is away, and what mistreatment costs.
 *
 * <p>Everything above "server" is a pure function of a {@link NemesisData} and the dice it is given, so the tests and the simulation
 * run years in a second. {@code day} is called once per faction per in-game day from {@link Nemesis#dailyTick}; nothing here runs on
 * its own clock. The only door to the world is {@link Hearth}: the settlement a Nemesis calls home. Tests leave it empty.
 */
final class NemesisLife {
  private NemesisLife() {}

  /** Chances per day, written down so the sim and the docs agree with the code. */
  static final double MENTOR_DAY = .10, MENTOR_XP = 6, KIN_BIRTH = .22, LOVER_BIRTH = .08, MENTOR_BIRTH = .35;
  static final double FEUD_DAY = .20, FEUD_DEATH = .65, PLOT_DAY = .004, COUP_DAY = .08, RETIRE_DAY = .02, DEFECT_DAY = .06, VENGEANCE_DAY = .15;
  static final long RETIRE_AGE = 40 * Nemesis.DAY, DEFECT_AFTER = 2 * Nemesis.DAY;
  static final int HEIR_XP = 40, VENGEANCE_XP = 60, COUP_XP = 50;

  // ------------------------------------------------------------------ the doors to the world

  /** The settlement a Nemesis calls home, and what its fate does to that place. The default does nothing. */
  interface Hearth {
    Hearth NONE = new Hearth() {};

    /** Gives it a home when it has none. */
    default void assign(Rec n) {}

    /** The name of its home, or null. */
    default Component place(Rec n) {
      return null;
    }

    /** Its fate reaches the settlement it lived in. {@code step}: rank steps gained (promotion) or lost (death, retirement, humbling). */
    default void effect(Rec n, Fate fate) {}
  }

  enum Fate {
    ROSE,
    FELL,
    RETIRED,
    HUMBLED,
    AVENGED
  }

  /** Set once the server has started; tests that want the real thing leave it, the ones that build their own book never give a Nemesis a home. */
  static Hearth hearth = Hearth.NONE;
  /** Off only in the tests that count on a clan doing nothing of its own accord. */
  static boolean enabled = true;

  static void init() {
    NeoForge.EVENT_BUS.addListener((ServerStartedEvent e) -> hearth = new BrainHearth(e.getServer()));
    NeoForge.EVENT_BUS.addListener((ServerStoppedEvent e) -> hearth = Hearth.NONE);
  }

  // ------------------------------------------------------------------ bonds at birth

  /** A new Nemesis may come with a mentor, a blood relation and a lover (a lover in another house of the same pact is a secret). */
  static void bond(NemesisData d, Rec n, Random rng) {
    int f = n.faction;
    if (n.kin == null && rng.nextDouble() < KIN_BIRTH) {
      var pool = new ArrayList<Rec>();
      for (var o : d.fac[f]) if (o != n && o.kin == null && o.state != State.DEAD) pool.add(o);
      if (!pool.isEmpty()) {
        var o = pool.get(rng.nextInt(pool.size()));
        n.kin = o.id;
        o.kin = n.id;
      }
    }
    if (n.lover == null && n.rank >= 2 && rng.nextDouble() < LOVER_BIRTH) {
      var pool = new ArrayList<Rec>();
      for (int g = 0; g < NemesisData.F; g++)
        if (WorldBrain.bloc(g) == n.bloc() && (g == f || rng.nextBoolean()))
          for (var o : d.fac[g]) if (o != n && o.lover == null && o.rank >= 2 && o.state.seated() && o.id != n.kin) pool.add(o);
      if (!pool.isEmpty()) {
        var o = pool.get(rng.nextInt(pool.size()));
        n.lover = o.id;
        o.lover = n.id;
      }
    }
    if (n.mentor == null && n.rank <= 2 && rng.nextDouble() < MENTOR_BIRTH) {
      var m = mentorFor(d, f, rng);
      if (m != null) n.mentor = m.id;
    }
  }

  static int proteges(NemesisData d, Rec m) {
    int c = 0;
    for (var o : d.fac[m.faction]) if (m.id.equals(o.mentor) && o.state != State.DEAD) c++;
    return c;
  }

  private static Rec mentorFor(NemesisData d, int f, Random rng) {
    var pool = new ArrayList<Rec>();
    for (var o : d.fac[f]) if (o.rank >= 3 && o.state.seated() && o.turned == null && proteges(d, o) < 2) pool.add(o);
    return pool.isEmpty() ? null : pool.get(rng.nextInt(pool.size()));
  }

  // ------------------------------------------------------------------ the day

  /** One in-game day of the life of a faction, after the skirmishes and the duels and before the chart is refilled. */
  static void day(NemesisData d, int f, long now, Random rng) {
    if (!enabled) return;
    var list = new ArrayList<>(d.fac[f]);
    mentoring(d, list, f, now, rng);
    feuds(d, list, now, rng);
    plots(d, list, now, rng);
    vengeance(d, list, now, rng);
    retirements(d, list, now, rng);
    defections(d, list, now, rng);
    NemesisBonds.day(d, f, now, rng);
  }

  /** A captain takes a young one under its wing; the young one trains faster for it. */
  static void mentoring(NemesisData d, List<Rec> list, int f, long now, Random rng) {
    for (var m : list) {
      if (m.rank < 3 || m.state != State.ALIVE || m.turned != null || proteges(d, m) >= 2 || rng.nextDouble() >= MENTOR_DAY) continue;
      Rec pick = null;
      for (var o : list) if (o.rank <= 2 && o.mentor == null && o.state == State.ALIVE && o.turned == null && (pick == null || Nemesis.power(o) > Nemesis.power(pick))) pick = o;
      if (pick == null) break;
      pick.mentor = m.id;
      d.log(now, Chron.MENTORED, f, m.name, pick.name, m.rank);
    }
    for (var p : list) {
      var m = d.get(p.mentor);
      if (m != null && m.state == State.ALIVE && p.state == State.ALIVE) Nemesis.gain(p, (int) MENTOR_XP);
    }
  }

  /** Two seated Nemeses of the same rank that were set against each other (a close contest for a seat) fight to the death, sooner or later. */
  static void feuds(NemesisData d, List<Rec> list, long now, Random rng) {
    for (var a : list) {
      if (!a.feud || a.state != State.ALIVE) continue;
      var b = d.get(a.rival);
      if (b == null || !b.feud || b.state != State.ALIVE || !a.id.equals(b.rival)) {
        a.feud = false;
        continue;
      }
      if (a.id.compareTo(b.id) > 0 || rng.nextDouble() >= FEUD_DAY) continue;
      double pa = Nemesis.power(a) + rng.nextGaussian() * Nemesis.DUEL_NOISE, pb = Nemesis.power(b) + rng.nextGaussian() * Nemesis.DUEL_NOISE;
      var w = pa >= pb ? a : b;
      var l = w == a ? b : a;
      w.feud = l.feud = false;
      Nemesis.unlink(d, w);
      Nemesis.gain(w, Nemesis.XP_DUEL + 20);
      w.won++;
      l.lost++;
      if (rng.nextDouble() < FEUD_DEATH) Nemesis.kill(d, l, now, 3, w.name);
      else {
        l.state = State.WOUNDED;
        l.until = now + (3 + rng.nextInt(4)) * Nemesis.DAY;
        l.fear = Math.min(100, l.fear + 15);
        d.log(now, Chron.DUEL_WON, f(w), w.name, l.name, w.rank);
        if (rng.nextInt(2) == 0) NemesisBonds.tie(d, l.id, w.id, NemesisBonds.Rel.DEBT, NemesisBonds.DEBT_W, now);
      }
      d.pend |= 1 << w.faction;
    }
  }

  private static int f(Rec r) {
    return r.faction;
  }

  /** A close contest for a seat, just decided: the runner-up and the winner are set against each other. */
  static void contested(NemesisData d, Rec winner, int from, long now) {
    Rec best = null;
    for (var o : d.fac[winner.faction])
      if (o != winner && o.rank == from && o.state == State.ALIVE && o.turned == null && o.rival == null && Math.abs(Nemesis.claim(o) - Nemesis.claim(winner)) <= 25 && (best == null || Nemesis.claim(o) > Nemesis.claim(best))) best = o;
    if (best == null || winner.rival != null) return;
    winner.rival = best.id;
    best.rival = winner.id;
    winner.feud = best.feud = true;
    d.log(now, Chron.FEUD_SWORN, winner.faction, best.name, winner.name, winner.rank);
  }

  /** A captain that was passed over starts to plot against its superior; a plot ripens into a coup (or into the plotter's exile) in a few days. */
  static void plots(NemesisData d, List<Rec> list, long now, Random rng) {
    for (var b : list) {
      if (b.state != State.ALIVE || b.turned != null || b.rank < 2 || b.rank >= Nemesis.MAX_RANK) continue;
      var sup = d.get(b.plot);
      if (sup == null || sup.state == State.DEAD || !sup.state.seated()) {
        b.plot = null;
        if (rng.nextDouble() >= PLOT_DAY) continue;
        Rec above = null;
        for (var o : list) if (o.rank == b.rank + 1 && o.state.seated() && (above == null || Nemesis.power(o) < Nemesis.power(above))) above = o;
        // only the ones with the experience for the next rank, and only the ones not trained by that superior, are ambitious enough
        if (above != null && b.xp >= Nemesis.XP[b.rank + 1] * .6 && !above.id.equals(b.mentor) && !above.id.equals(b.kin) && !above.id.equals(b.lover)) b.plot = above.id;
        continue;
      }
      // a deal with a player (NemesisScenes.betrayal) hurries the plotter and gives it a friend's help
      if (rng.nextDouble() >= (b.dealUntil > now ? COUP_DAY * 2.5 : COUP_DAY)) continue;
      coup(d, b, sup, now, rng);
    }
  }

  /** The plotter strikes. It wins when its power plus the dice beats its superior's; a loss costs it its place (or its life). */
  static void coup(NemesisData d, Rec b, Rec sup, long now, Random rng) {
    b.plot = null;
    double pb = Nemesis.power(b) + 15 + (b.dealUntil > now ? 10 : 0) + rng.nextGaussian() * Nemesis.DUEL_NOISE, ps = Nemesis.power(sup) + rng.nextGaussian() * Nemesis.DUEL_NOISE;
    if (pb > ps) {
      Nemesis.gain(b, COUP_XP);
      Nemesis.kill(d, sup, now, 5, b.name);
      b.usurper = true;
      NemesisScenes.dealPaid(d, b, now);
    } else if (rng.nextBoolean()) Nemesis.kill(d, b, now, 3, sup.name);
    else {
      Nemesis.scar(b);
      Nemesis.exile(d, b, now);
    }
    b.dealWith = null;
    b.dealUntil = 0;
    d.pend |= 1 << b.faction;
  }

  /** A Nemesis that swore vengeance on another one hunts it: a duel off-screen, the avenger's odds a little better for its grief. */
  static void vengeance(NemesisData d, List<Rec> list, long now, Random rng) {
    for (var a : list) {
      if (a.vow == null || a.state != State.ALIVE) continue;
      var t = d.get(a.vow);
      if (t == null || t.state == State.DEAD) {
        a.vow = null;
        continue;
      }
      if (t.state != State.ALIVE || rng.nextDouble() >= VENGEANCE_DAY) continue;
      double pa = Nemesis.power(a) + 10 + rng.nextGaussian() * Nemesis.DUEL_NOISE, pt = Nemesis.power(t) + rng.nextGaussian() * Nemesis.DUEL_NOISE;
      a.vow = null;
      if (pa > pt) {
        Nemesis.gain(a, VENGEANCE_XP);
        d.log(now, Chron.VENGEANCE, a.faction, a.name, t.name, a.rank);
        Nemesis.note(a, NemesisData.Beat.AVENGED, now, null, t.name, 0);
        Nemesis.kill(d, t, now, 3, a.name);
      } else {
        a.state = State.WOUNDED;
        a.until = now + 3 * Nemesis.DAY;
        Nemesis.scar(a);
      }
    }
  }

  /** An old captain that has seen enough lays its arms down and leaves its weapon to an heir. */
  static void retirements(NemesisData d, List<Rec> list, long now, Random rng) {
    for (var n : list) {
      if (n.state != State.ALIVE || n.turned != null || n.rank < 4 || n.rank >= Nemesis.MAX_RANK || n.scars < 2 || now - n.born < RETIRE_AGE || rng.nextDouble() >= RETIRE_DAY) continue;
      retire(d, n, now);
    }
  }

  static void retire(NemesisData d, Rec n, long now) {
    if (n.state == State.DEAD || n.state == State.RETIRED) return;
    n.state = State.RETIRED;
    n.left = now;
    n.usurper = false;
    n.entity = null;
    Nemesis.note(n, NemesisData.Beat.RETIRED, now, null, "", n.rank);
    Nemesis.unlink(d, n);
    d.log(now, Chron.RETIRED, n.faction, n.name, "", n.rank);
    legacy(d, n, now, 0, "", null);
    hearth.effect(n, Fate.RETIRED);
    d.pend |= 1 << n.faction;
    d.setDirty();
  }

  /**
   * A Nemesis thrown out of its clan (exiled, not turned, nobody's recruit) and two days gone takes service in another house of its pact,
   * humbled to the lowest rank. Its record moves to the new faction's list; a house at its cap takes nobody.
   */
  static void defections(NemesisData d, List<Rec> list, long now, Random rng) {
    for (var n : list) {
      if (n.state != State.EXILED || n.turned != null || n.defect != null || now - n.until < DEFECT_AFTER || rng.nextDouble() >= DEFECT_DAY) continue;
      var homes = new ArrayList<Integer>();
      for (int g = 0; g < NemesisData.F; g++) if (g != n.faction && WorldBrain.bloc(g) == n.bloc() && d.seeded[g]) homes.add(g);
      if (homes.isEmpty()) continue;
      defect(d, n, homes.get(rng.nextInt(homes.size())), now);
    }
  }

  static boolean defect(NemesisData d, Rec n, int to, long now) {
    int from = n.faction;
    if (from == to || WorldBrain.bloc(to) != n.bloc() || d.fac[to].size() >= Nemesis.cap() && !Nemesis.room(d, to, false)) return false;
    d.fac[from].remove(n);
    for (var o : d.fac[from]) {
      if (n.id.equals(o.rival)) o.rival = null;
      if (n.id.equals(o.plot)) o.plot = null;
    }
    n.faction = to;
    d.fac[to].add(n);
    n.rank = 1;
    n.xp = 0;
    n.state = State.ALIVE;
    n.fear = 0;
    n.mentor = null;
    n.rival = null;
    n.feud = false;
    n.plot = null;
    n.home = null;
    n.usurper = false;
    n.ranked = now;
    n.epithet = NemesisData.Epithet.NONE;
    d.log(now, Chron.DEFECTED, to, n.name, "", 1);
    d.pend |= 1 << from | 1 << to;
    d.setDirty();
    return true;
  }

  // ------------------------------------------------------------------ what is left behind

  /**
   * A Nemesis died or retired. Its protégés and kin lose it; the best of them inherits the weapon and some of its experience; the ones who
   * loved it swear vengeance (on the Nemesis that killed it, or, for a player's kill, a bounty on the player's head and a memory that
   * brings them to the door). {@code how} is the way it ended (see {@link Nemesis#kill}); {@code killer} is the player behind it, if any.
   */
  static void legacy(NemesisData d, Rec n, long now, int how, String by, UUID killer) {
    n.left = now;
    // the people who loved it, and the ones it stood beside, swear to find a player who killed it (before the ties of teaching are cut below)
    if (how == 1 && killer != null) NemesisFate.sworn(d, n, killer, by, now);
    var heirs = new ArrayList<Rec>();
    for (var o : d.fac[n.faction]) if (o != n && o.state.seated() && o.state != State.CAPTIVE && (n.id.equals(o.mentor) || n.id.equals(o.kin) && o.id.equals(n.kin))) heirs.add(o);
    Rec heir = null;
    for (var o : heirs) if (heir == null || Nemesis.power(o) > Nemesis.power(heir)) heir = o;
    var lover = d.get(n.lover);
    var kinship = new ArrayList<Rec>(heirs);
    if (lover != null && lover.state != State.DEAD && !kinship.contains(lover)) kinship.add(lover);
    for (var o : d.fac[n.faction]) if (n.id.equals(o.mentor)) o.mentor = null;
    if (heir != null) {
      heir.weapon = NemesisPersona.of(n).weapon();
      heir.heirloom = n.name;
      Nemesis.gain(heir, HEIR_XP);
      d.log(now, Chron.LEGACY, n.faction, heir.name, n.name, heir.rank);
    }
    boolean sworn = false;
    for (var o : kinship) {
      if (o.state == State.DEAD || o.state == State.RETIRED) continue;
      if (how == 1 && killer != null) {
        Nemesis.remember(o, Mem.YOU_KILLED_KIN, killer, now, 0);
        o.bounty = Math.min(500, o.bounty + 25 + 15 * n.rank);
        sworn = true;
      } else if ((how == 3 || how == 5 || how == 6) && !by.isEmpty()) {
        for (var k : d.fac[n.faction]) if (k.name.equals(by) && k != o && k.state != State.DEAD) o.vow = k.id;
        sworn |= o.vow != null;
      }
    }
    if (sworn) d.log(now, Chron.VENGEANCE, n.faction, kinship.getFirst().name, n.name, kinship.getFirst().rank);
    n.mentor = null;
    n.plot = null;
    n.vow = null;
    d.setDirty();
  }

  /** A grave for a Nemesis that died where a body can be put: a block of dark stone and a candle. Returns whether it was placed. */
  static boolean bury(ServerLevel l, Rec n, BlockPos at) {
    if (n.graveDim >= 0 || !net.neoforged.neoforge.event.EventHooks.canEntityGrief(l, null)) return false;
    int x = at.getX(), z = at.getZ();
    int y = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
    var base = new BlockPos(x, y, z);
    var floor = l.getBlockState(base.below());
    if (!floor.isFaceSturdy(l, base.below(), net.minecraft.core.Direction.UP) || !l.getBlockState(base).canBeReplaced() || !l.getBlockState(base.above()).canBeReplaced() || !l.getFluidState(base).isEmpty()) return false;
    l.setBlock(base, Blocks.POLISHED_BLACKSTONE_BRICKS.defaultBlockState(), 3);
    l.setBlock(base.above(), Blocks.BLACK_CANDLE.defaultBlockState(), 3);
    n.grave = base.asLong();
    n.graveDim = WorldBrain.get(l).dim(l.dimension().identifier());
    return true;
  }

  // ------------------------------------------------------------------ the ones that are yours

  /** How many Nemeses a player may hold at once: one, two from Blood Level 20, three from 35. */
  static int maxRecruits(int level) {
    return level >= 35 ? 3 : level >= 20 ? 2 : 1;
  }

  static int recruits(NemesisData d, UUID player) {
    int c = 0;
    for (var l : d.fac) for (var r : l) if (player.equals(r.turned) && r.state != State.DEAD) c++;
    return c;
  }

  /** What a recruit does while the player is elsewhere. Bits 12 to 14 of {@link Rec#orders}. */
  enum Post {
    STAY(T.n("Keep to the clan"), T.n("Stays where it is and keeps its place.")),
    SPY(T.n("Spy on the clan"), T.n("Listens at every door. The clan watches it more closely for it.")),
    HUNT(T.n("Hunt a rival"), T.n("Goes after one named enemy and settles it off-screen.")),
    GUARD(T.n("Watch your haven"), T.n("Comes to your side when a raid strikes your haven, without being asked."));
    final String label, text;

    Post(String label, String text) {
      this.label = label;
      this.text = text;
    }

    static Post of(int i) {
      return i >= 0 && i < values().length ? values()[i] : STAY;
    }
  }

  static Post post(Rec n) {
    return Post.of((n.orders >> 12) & 7);
  }

  static void post(Rec n, Post p) {
    n.orders = (n.orders & ~(7 << 12)) | p.ordinal() << 12;
  }

  /** The recruit's work for one day, after {@link Mole#day}. Returns a line for the player's note or null. */
  static Component recruitDay(NemesisData d, Rec n, long now, Random rng) {
    switch (post(n)) {
      case SPY -> {
        n.suspicion = Math.min(100, n.suspicion + 4);
        int learned = 0;
        for (var o : d.fac[n.faction])
          if (o != n && o.state.seated() && o.knowledge(n.turned) < 3 && learned < 2 && rng.nextBoolean()) {
            Nemesis.know(o, n.turned, o.knowledge(n.turned) + 1);
            learned++;
          }
        return learned == 0 ? null : T.tr("%s has learned more of the clan's captains.", n.name);
      }
      case HUNT -> {
        var t = d.get(n.vow);
        if (t == null || t.state == State.DEAD) {
          n.vow = null;
          return null;
        }
        if (n.state != State.ALIVE || t.state != State.ALIVE || t == n) return null;
        double pa = Nemesis.power(n) + n.loyalty / 4.0 + rng.nextGaussian() * Nemesis.DUEL_NOISE, pt = Nemesis.power(t) + rng.nextGaussian() * Nemesis.DUEL_NOISE;
        if (pa > pt) {
          Nemesis.gain(n, VENGEANCE_XP);
          n.vow = null;
          Nemesis.kill(d, t, now, 3, n.name);
          return T.tr("%s hunted %s down and killed it.", n.name, t.name);
        }
        n.state = State.WOUNDED;
        n.until = now + 3 * Nemesis.DAY;
        n.loyalty = Math.max(0, n.loyalty - 5);
        Nemesis.scar(n);
        return T.tr("%s was beaten by %s and is wounded.", n.name, t.name);
      }
      default -> {
        return null;
      }
    }
  }

  /** What a recruit's loyalty pays for being mistreated: beaten back in a fight it was called to, called on twice in a day, or sent after its own blood. */
  static void mistreated(Rec n, int by) {
    if (n.turned != null) n.loyalty = Math.max(0, n.loyalty - by);
  }

  /** Who a recruit sent to hunt goes after: its own rival if it has one alive, else the strongest seated Nemesis of its clan that it holds no bond with. */
  static UUID huntTarget(NemesisData d, Rec n) {
    var r = d.get(n.rival);
    if (r != null && r.state == State.ALIVE && !dear(d, n, r)) return r.id;
    Rec best = null;
    for (var o : d.fac[n.faction]) if (o != n && o.state == State.ALIVE && o.turned == null && o.rank < Nemesis.MAX_RANK && !dear(d, n, o) && (best == null || Nemesis.power(o) > Nemesis.power(best))) best = o;
    return best == null ? null : best.id;
  }

  /** Whether sending a recruit after a Nemesis is a betrayal of the recruit (its blood, its lover, its mentor or its protégé). */
  static boolean dear(NemesisData d, Rec recruit, Rec target) {
    return target.id.equals(recruit.kin) || target.id.equals(recruit.lover) || target.id.equals(recruit.mentor) || recruit.id.equals(target.mentor);
  }

  // ------------------------------------------------------------------ server: the hearth

  /** The settlements of the world brain as a hearth. */
  static final class BrainHearth implements Hearth {
    private final MinecraftServer server;

    BrainHearth(MinecraftServer server) {
      this.server = server;
    }

    private WorldBrain.Settlement home(Rec n) {
      return n.home == null ? null : WorldBrain.get(server).settlements.get(n.home);
    }

    @Override
    public void assign(Rec n) {
      if (n.home != null && home(n) != null) return;
      var list = WorldBrain.get(server).settlementsOf(n.faction);
      n.home = list.isEmpty() ? null : list.get(Math.floorMod(n.seed ^ n.id.hashCode(), list.size())).id;
    }

    @Override
    public Component place(Rec n) {
      var st = home(n);
      return st == null ? null : PlaceNames.shortLabel(st.id, st.site);
    }

    @Override
    public void effect(Rec n, Fate fate) {
      var st = home(n);
      if (st == null) return;
      int step = Math.max(1, n.rank);
      switch (fate) {
        case ROSE -> {
          st.garrison = Math.min(100, st.garrison + step);
          st.supplies = Math.min(100, st.supplies + 2);
        }
        case FELL, HUMBLED -> {
          st.garrison = Math.max(0, st.garrison - 2 * step);
          if (st.garrison < 12 && st.state == WorldBrain.SState.THRIVING.ordinal()) st.state = WorldBrain.SState.STRAINED.ordinal();
        }
        case RETIRED -> st.garrison = Math.max(0, st.garrison - step);
        case AVENGED -> st.garrison = Math.min(100, st.garrison + 2 * step);
      }
      WorldBrain.get(server).setDirty();
    }
  }

  /** The name of the place a Nemesis calls home, or a stand-in for one that has none. */
  static Component place(Rec n) {
    hearth.assign(n);
    var p = hearth.place(n);
    return p != null ? p : T.tr("the Wilds");
  }
}
