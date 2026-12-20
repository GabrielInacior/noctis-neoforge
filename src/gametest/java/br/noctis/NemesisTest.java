package br.noctis;

import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Epithet;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import br.noctis.RaidForces.Role;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtOps;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.LevelBasedPermissionSet;
import net.minecraft.world.phys.Vec2;

/**
 * The Nemesis system, phase 1 (docs/NEMESIS.md): the tables, the Order chart and its seats, promotion by experience, the
 * succession chain and the usurper rule, the events of the player (killed, fled, won), rival duels with a fixed seed, fear and
 * exile, the cap and the pruning, the save and reload, what each player knows, the hook into the raid planner, the commands, the
 * cost of the check, and the 300-day ecosystem of tools/nemesis_sim.py replayed on the real engine. Most blocks build their own
 * book ({@code new NemesisData()}, a fixed seed) and so touch nothing of the world; the raid and command blocks use the server's
 * and reset it when they are done.
 */
final class NemesisTest {
  private NemesisTest() {}

  static final long DAY = Nemesis.DAY;
  static final int VESPER = 0, FROSTFANG = 1, DAWN = 2, BJORN = 8;
  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[NemesisTest] FAILED: {}", message);
    }
  }

  static void run(GameTestHelper test, ServerPlayer unused) {
    checks = 0;
    FAILED.clear();
    var s = test.getLevel().getServer();
    try {
      Nemesis.enabledOverride = true;
      Nemesis.speedOverride = 1.0;
      Nemesis.capOverride = null;
      Nemesis.skirmishes = true;
      tables();
      chart();
      promotion();
      succession();
      usurper();
      events();
      duels();
      fear();
      caps();
      persistence();
      knowledge();
      checkTick();
      raidHook(test);
      commands(test);
      budget();
      ecosystem();
    } catch (RuntimeException e) {
      check(false, "The Nemesis test threw " + e);
      LOG.error("[NemesisTest] exception", e);
    } finally {
      Nemesis.enabledOverride = null;
      Nemesis.speedOverride = null;
      Nemesis.capOverride = null;
      Nemesis.skirmishes = true;
      Nemesis.FIGHTS.clear();
      Raids.override = null;
      Nemesis.data(s).reset();
      RaidTest.cleanup(test);
      Raids.book(s).reset();
      WorldBrain.get(s).reset();
    }
    LOG.info("[NemesisTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " Nemesis checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  // ------------------------------------------------------------------ helpers

  /** A book with a fixed seed and every faction's chart drawn. */
  static NemesisData world(long seed) {
    var d = new NemesisData();
    d.seed = seed;
    for (int f = 0; f < NemesisData.F; f++) Nemesis.ensureSeeded(d, f, DAY);
    return d;
  }

  /** A book with only one faction's chart drawn (cheaper for the loops that need thousands). */
  static NemesisData one(long seed, int f) {
    var d = new NemesisData();
    d.seed = seed;
    Nemesis.ensureSeeded(d, f, DAY);
    return d;
  }

  /** Dice for the loops that try many seeds: java.util.Random with small neighbouring seeds is correlated, so the seed is mixed first. */
  static Random dice(long i) {
    long z = (i + 1) * 0x9E3779B97F4A7C15L;
    z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
    z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
    return new Random(z ^ (z >>> 31));
  }

  static List<Rec> ranked(NemesisData d, int f, int rank) {
    var out = new ArrayList<Rec>();
    for (var r : d.fac[f]) if (r.rank == rank && r.state.seated()) out.add(r);
    return out;
  }

  static Rec top(NemesisData d, int f, int rank) {
    Rec best = null;
    for (var r : ranked(d, f, rank)) if (best == null || Nemesis.power(r) > Nemesis.power(best)) best = r;
    return best;
  }

  static void setXp(NemesisData d, int f, int rank, int xp) {
    for (var r : ranked(d, f, rank)) r.xp = xp;
  }

  static boolean full(NemesisData d, int f) {
    for (int r = 2; r <= 6; r++) if (d.seated(f, r) != Nemesis.SEATS[r]) return false;
    return true;
  }

  static int logged(NemesisData d, Chron kind) {
    int n = 0;
    for (var e : d.chronicle) if (e.kind == kind) n++;
    return n;
  }

  static final UUID PLAYER = new UUID(11, 22), OTHER = new UUID(33, 44);

  // ------------------------------------------------------------------ tables

  static void tables() {
    check(Nemesis.SEATS[6] == 1 && Nemesis.SEATS[5] == 2 && Nemesis.SEATS[4] == 4 && Nemesis.SEATS[3] == 6 && Nemesis.SEATS[2] == 8 && Nemesis.SEATS[1] == Integer.MAX_VALUE, "Seats per rank are 6:1, 5:2, 4:4, 3:6, 2:8 and rank 1 unlimited");
    check(Nemesis.XP[2] == 60 && Nemesis.XP[3] == 160 && Nemesis.XP[4] == 320 && Nemesis.XP[5] == 560 && Nemesis.XP[6] == 900, "Experience costs 60, 160, 320, 560, 900");
    check(Nemesis.CHART == 21 && NemesisData.F == 9, "Twenty-one seats, nine factions");
    var names = new HashSet<String>();
    for (int b = 0; b < 3; b++) for (int r = 1; r <= 6; r++) check(names.add(NemesisTraits.RANKS[b][r - 1]), "Rank names are all different: " + NemesisTraits.RANKS[b][r - 1]);
    check(NemesisTraits.RANKS[0][5].equals("Prince") && NemesisTraits.RANKS[1][5].equals("Ancestor") && NemesisTraits.RANKS[2][5].equals("Grand Master") && NemesisTraits.RANKS[1][4].equals("Alpha"), "The rank names are the ones of the design");
    // a rank name belongs to the pact, not to the faction: House Vesper, Thorns, Pale and Cinder are all vampires
    check(WorldBrain.bloc(0) == 0 && WorldBrain.bloc(3) == 0 && WorldBrain.bloc(4) == 0 && WorldBrain.bloc(5) == 0, "Four houses are vampires");
    check(WorldBrain.bloc(1) == 1 && WorldBrain.bloc(6) == 1 && WorldBrain.bloc(8) == 1 && WorldBrain.bloc(2) == 2 && WorldBrain.bloc(7) == 2, "Three packs, two orders");
    check(Nemesis.rankKey(WorldBrain.bloc(8), 6).equals("Ancestor") && Nemesis.rankKey(WorldBrain.bloc(7), 4).equals("Captain"), "Ranks are named per pact");
    String[][] first = {{"drinker", "stepper", "mist"}, {"berserker", "packcaller", "ironpelt"}, {"zealot", "silversworn", "unyielding"}};
    for (int b = 0; b < 3; b++) {
      var pool = NemesisTraits.POOL[b];
      check(pool.length == 12, "Twelve traits for pact " + b);
      var ids = new HashSet<String>();
      var texts = new HashSet<String>();
      int ambient = 0;
      for (int i = 0; i < 12; i++) {
        var t = pool[i];
        check(ids.add(t.id()) && texts.add(t.perk()) && texts.add(t.flaw()), "Trait ids and texts are unique: " + t.id());
        check(!t.name().isEmpty() && !t.perk().isEmpty() && !t.flaw().isEmpty() && !t.tell().isEmpty(), "Perk, flaw and tell are written: " + t.id());
        check(t.weight().length == 6 && java.util.Arrays.stream(t.weight()).sum() > 0, "A weight by rank: " + t.id());
        if (t.ambient()) ambient++;
        check((NemesisTraits.excl(b, i) & (1 << i)) == 0, "A trait does not exclude itself: " + t.id());
        for (int j = 0; j < 12; j++) check(((NemesisTraits.excl(b, i) >> j) & 1) == ((NemesisTraits.excl(b, j) >> i) & 1), "Exclusion is symmetric: " + t.id() + " " + pool[j].id());
      }
      check(ambient >= 3, "Some traits change behaviour outside combat in pact " + b + ": " + ambient);
      for (int i = 0; i < 3; i++) check(pool[i].id().equals(first[b][i]), "The first three traits of pact " + b + " keep the coded behaviour: " + pool[i].id());
      // draws
      var seen = new HashSet<Integer>();
      for (int k = 0; k < 3000; k++) {
        int rank = 1 + k % 6;
        int mask = NemesisTraits.draw(b, rank, dice(k * 31L + b));
        int n = Integer.bitCount(mask);
        boolean ok = n >= 2 && n <= 3 && (rank >= 5 ? n == 3 : true);
        for (int i = 0; i < 12 && ok; i++) if ((mask & (1 << i)) != 0 && (NemesisTraits.excl(b, i) & mask) != 0) ok = false;
        if (!ok) check(false, "A draw of pact " + b + " rank " + rank + " is not valid: " + Integer.toBinaryString(mask));
        for (int i = 0; i < 12; i++) if ((mask & (1 << i)) != 0) seen.add(i);
        check(mask == NemesisTraits.draw(b, rank, dice(k * 31L + b)) || !ok, "The same dice give the same traits");
      }
      check(seen.size() == 12, "Every trait of pact " + b + " can be drawn: " + seen.size());
    }
    var taken = new HashSet<String>();
    for (int i = 0; i < 400; i++) check(taken.add(NemesisTraits.name(i % 3, dice(i), taken::contains)), "Names are unique");
  }

  // ------------------------------------------------------------------ the chart

  static void chart() {
    var d = world(1);
    for (int f = 0; f < NemesisData.F; f++) {
      check(full(d, f) && d.fac[f].size() == 21, "A drawn chart is full: faction " + f);
      for (var r : d.fac[f]) check(r.xp == Nemesis.XP[r.rank] && Integer.bitCount(r.traits) >= 2 && r.state == State.ALIVE && !r.name.isEmpty(), "Each seat holder has the xp of its rank, traits and a name");
    }
    check(Nemesis.fill(d, VESPER, DAY) == 0, "Nothing to fill in a full chart");
    // the seat of the rank above is full: experience alone does not raise anyone
    var five = top(d, VESPER, 5);
    five.xp = 5000;
    check(!Nemesis.rise(d, five, DAY) && five.rank == 5 && d.seated(VESPER, 6) == 1, "No promotion into a full rank");
    // the Prince dies: the seat is vacant, then it is taken by rise
    var prince = top(d, VESPER, 6);
    Nemesis.kill(d, prince, DAY, 4, "");
    check(d.seated(VESPER, 6) == 0 && prince.state == State.DEAD && d.get(prince.id) == prince, "A dead Prince leaves the seat vacant and the record");
    check(Nemesis.rise(d, five, DAY) && five.rank == 6 && d.seated(VESPER, 6) == 1, "Experience raises a Nemesis into a vacant seat");
    // seats are never exceeded whatever happens
    var rng = new Random(5);
    for (int i = 0; i < 400; i++) {
      var f = rng.nextInt(NemesisData.F);
      var live = new ArrayList<Rec>();
      for (var r : d.fac[f]) if (r.state.seated()) live.add(r);
      if (rng.nextInt(3) > 0 && !live.isEmpty()) Nemesis.kill(d, live.get(rng.nextInt(live.size())), DAY + i, 4, "");
      else Nemesis.fill(d, f, DAY + i);
      for (int r = 2; r <= 6; r++) if (d.seated(f, r) > Nemesis.SEATS[r]) check(false, "Seat limit broken: faction " + f + " rank " + r + " " + d.seated(f, r));
      Nemesis.prune(d, f);
    }
    check(true, "400 random kills and fills never exceeded a seat");
    for (int f = 0; f < NemesisData.F; f++) {
      // fresh grunts have no experience, so a deep vacancy takes a few rounds of earning, never a single call
      for (int round = 0; round < 6 && !full(d, f); round++) {
        for (int r = 2; r <= 5; r++) setXp(d, f, r, 900);
        Nemesis.fill(d, f, DAY + 1000 + round);
      }
      check(full(d, f), "A chart refills completely once the ranks below have the experience: faction " + f + " " + NemesisCommand.chart(d, f));
    }
  }

  // ------------------------------------------------------------------ promotion by experience

  static void promotion() {
    var d = world(2);
    var rng = d.rnd();
    // a fledgling needs 60 to stand in rank 2, and a free seat
    var g = Nemesis.create(d, VESPER, 1, DAY, rng);
    g.xp = 100;
    check(!Nemesis.rise(d, g, DAY), "A full rank 2 takes no one, whatever the experience");
    g.xp = 59;
    Nemesis.kill(d, top(d, VESPER, 2), DAY, 4, "");
    check(!Nemesis.rise(d, g, DAY) && g.rank == 1, "59 experience is not enough for rank 2");
    g.xp = 60;
    check(Nemesis.rise(d, g, DAY) && g.rank == 2 && logged(d, Chron.PROMOTED) == 1, "60 experience is");
    // every step of the chart costs what the table says
    int[] cost = {0, 0, 60, 160, 320, 560, 900};
    for (int r = 3; r <= 6; r++) {
      var x = Nemesis.create(d, FROSTFANG, 1, DAY, rng);
      x.rank = r - 1;
      x.mentor = x.kin = null;
      x.xp = cost[r] - 1;
      Nemesis.kill(d, top(d, FROSTFANG, r), DAY, 4, "");
      // x holds a seat of rank r-1 on top of the chart; it is the only one of that rank who matters here
      check(!Nemesis.rise(d, x, DAY), "One short of " + cost[r] + " is not enough for rank " + r);
      x.xp = cost[r];
      boolean seat = d.seated(FROSTFANG, r) < Nemesis.SEATS[r];
      check(seat && Nemesis.rise(d, x, DAY) && x.rank == r, "Exactly " + cost[r] + " raises to rank " + r);
      Nemesis.fill(d, FROSTFANG, DAY);
      Nemesis.kill(d, x, DAY, 4, "");
      Nemesis.fill(d, FROSTFANG, DAY);
      Nemesis.prune(d, FROSTFANG);
    }
    // the pace of the config scales gains, not losses
    var n = Nemesis.create(d, DAWN, 1, DAY, rng);
    n.xp = 0;
    Nemesis.speedOverride = 2.0;
    Nemesis.gain(n, 80);
    check(n.xp == 160, "Double pace doubles a gain: " + n.xp);
    Nemesis.speedOverride = .25;
    Nemesis.gain(n, 80);
    check(n.xp == 180, "A quarter pace quarters it: " + n.xp);
    Nemesis.gain(n, -500);
    check(n.xp == 0, "A loss is not scaled and stops at nothing");
    Nemesis.speedOverride = 1.0;
    // the most powerful candidate gets a vacant seat
    var e = world(3);
    Nemesis.kill(e, top(e, DAWN, 2), DAY, 4, "");
    var weak = Nemesis.create(e, DAWN, 1, DAY, e.rnd());
    var strong = Nemesis.create(e, DAWN, 1, DAY, e.rnd());
    weak.xp = 200;
    strong.xp = 100;
    strong.kills = 3;
    Nemesis.fill(e, DAWN, DAY);
    check(strong.rank == 2 && weak.rank == 1, "The more powerful fledgling takes the seat: power " + Nemesis.power(strong) + " against " + Nemesis.power(weak));
  }

  // ------------------------------------------------------------------ succession

  static void succession() {
    var d = world(4);
    int f = FROSTFANG;
    setXp(d, f, 2, 160);
    setXp(d, f, 3, 320);
    setXp(d, f, 4, 560);
    setXp(d, f, 5, 900);
    var prince = top(d, f, 6);
    var heir = top(d, f, 5);
    var captain = top(d, f, 4);
    var newPrince = heir;
    Nemesis.kill(d, prince, DAY, 4, "");
    Nemesis.kill(d, captain, DAY, 4, "");
    check(d.seated(f, 6) == 0 && d.seated(f, 4) == 3, "A Prince and a Packleader are dead");
    int before = logged(d, Chron.PROMOTED), named = logged(d, Chron.NAMED);
    int filled = Nemesis.fill(d, f, DAY * 2);
    check(full(d, f), "The chain fills every seat");
    check(newPrince.rank == 6 && !newPrince.usurper && newPrince.epithet != Epithet.USURPER, "The strongest Alpha becomes Ancestor, not as a usurper");
    check(logged(d, Chron.PROMOTED) - before == 6 && logged(d, Chron.NAMED) - named == 2 && filled == 8, "Six promotions down the chain and two names: " + filled);
    check(ranked(d, f, 5).contains(top(d, f, 5)) && ranked(d, f, 5).size() == 2, "Two Alphas again");
    // the one promoted into rank 5 came from rank 4 (it had the experience)
    boolean fromBelow = false;
    for (var r : ranked(d, f, 5)) if (r != null && r.ranked == DAY * 2) fromBelow = true;
    check(fromBelow, "A Packleader rose to Alpha");
    // a vacancy waits for someone who qualifies: the experience of the rank below decides
    var e = world(5);
    Nemesis.kill(e, top(e, VESPER, 5), DAY, 4, "");
    check(e.seated(VESPER, 5) == 1, "One Elder fell");
    Nemesis.fill(e, VESPER, DAY);
    check(e.seated(VESPER, 5) == 1 && e.seated(VESPER, 4) == 4, "With no Primogen who has 560, the seat stays empty");
    setXp(e, VESPER, 4, 560);
    setXp(e, VESPER, 3, 320);
    setXp(e, VESPER, 2, 160);
    Nemesis.fill(e, VESPER, DAY);
    check(full(e, VESPER), "Once one has the experience, it is filled and the chain below with it");
  }

  static void usurper() {
    // the Prince falls and the Elders have not the experience: the strongest is acclaimed as a usurper
    var d = world(6);
    int f = VESPER;
    var heir = top(d, f, 5);
    Nemesis.kill(d, top(d, f, 6), DAY, 4, "");
    Nemesis.fill(d, f, DAY * 3);
    check(heir.rank == 6 && heir.usurper && heir.epithet == Epithet.USURPER, "An Elder with too little experience takes the empty throne as a usurper");
    check(logged(d, Chron.USURPED) == 1 && d.seated(f, 6) == 1, "The chronicle says so and the throne is never empty");
    // two ranks down: a Primogen with four fifths of the experience jumps to a seat two above
    var e = world(7);
    var kill = new ArrayList<Rec>(ranked(e, f, 5));
    kill.addAll(ranked(e, f, 6));
    for (var r : kill) Nemesis.kill(e, r, DAY, 4, "");
    setXp(e, f, 4, 560);
    setXp(e, f, 3, 320);
    setXp(e, f, 2, 160);
    var jumper = top(e, f, 4);
    jumper.xp = 720;
    Nemesis.fill(e, f, DAY * 2);
    check(jumper.rank == 6 && jumper.usurper, "The Primogen with four fifths of 900 jumps two ranks and is a usurper");
    var others = ranked(e, f, 5);
    check(others.size() == 2 && !others.get(0).usurper, "The Elders chosen from the rank below with the full cost are not usurpers");
    check(full(e, f), "And the chart is full again");
    // a usurper makes a rival among its peers when there is one
    var x = world(8);
    for (var r : ranked(x, f, 4)) Nemesis.kill(x, r, DAY, 4, "");
    setXp(x, f, 3, 100);
    setXp(x, f, 2, 256);
    Nemesis.fill(x, f, DAY);
    var seat4 = ranked(x, f, 4);
    check(seat4.size() == 4 && seat4.stream().allMatch(r -> r.usurper), "Four Primogens taken from two ranks down with four fifths of the cost are all usurpers");
    var u = seat4.stream().filter(r -> r.rival != null).findFirst().orElse(null);
    var peer = u == null ? null : x.get(u.rival);
    check(peer != null && peer.rank == 4 && u.id.equals(peer.rival), "A usurper has a rival of its own rank, both ways");
    Nemesis.kill(x, peer, DAY, 4, "");
    check(u.rival == null, "A dead rival is no longer a rival");
  }

  // ------------------------------------------------------------------ events

  static void events() {
    var d = world(9);
    int f = BJORN;
    setXp(d, f, 2, 160);
    setXp(d, f, 3, 320);
    setXp(d, f, 4, 560);
    // killed by a nobody: it becomes someone
    var n = Nemesis.playerKilled(d, null, f, PLAYER, "Aldric", DAY, 77L, 0);
    check(n != null && n.faction == f && d.get(n.id) == n && n.rank == 1, "The killer of a player enters the book at rank 1 when rank 2 is full");
    check(Integer.bitCount(n.traits) == 2 && !n.name.isEmpty() && n.epithet == Epithet.SLAYER && n.epithetArg.equals("Aldric") && n.kills == 1 && n.xp == 80, "Two traits, the Slayer epithet, a kill and 80 experience");
    check(n.memory.size() == 1 && n.memory.peekLast().kind == Mem.KILLED_YOU && PLAYER.equals(n.memory.peekLast().player) && n.knowledge(PLAYER) >= 1, "It remembers and is known");
    check(logged(d, Chron.NAMED) == 1 && logged(d, Chron.KILLED_PLAYER) == 1, "The chronicle has the name and the kill");
    check(n.rank == 1 && d.seated(f, 2) == 8, "With no seat free it stays a fledgling");
    Nemesis.kill(d, top(d, f, 2), DAY, 4, "");
    Nemesis.playerKilled(d, n, f, PLAYER, "Aldric", DAY + 1, 78L, 0);
    check(n.rank == 2 && n.kills == 2 && n.xp == 160 && d.seated(f, 2) == 8, "Killing again with a seat free and the experience raises it");
    // a vacant seat of rank 2 gives a new killer rank 2
    Nemesis.kill(d, top(d, f, 2), DAY, 4, "");
    var m = Nemesis.playerKilled(d, null, f, PLAYER, "Aldric", DAY + 2, 5L, 0);
    check(m.rank == 2 && d.seated(f, 2) == 8, "With rank 2 vacant a new killer takes it");
    // memory is a ring of 16
    for (int i = 0; i < 20; i++) Nemesis.playerKilled(d, n, f, PLAYER, "Aldric", DAY + 10 + i, i, 0);
    check(n.memory.size() == NemesisData.MEMORIES && n.kills == 22, "Memories are a ring of sixteen: " + n.memory.size());
    // fleeing
    var h = top(d, f, 3);
    h.fear = 8;
    int xp = h.xp;
    Nemesis.playerFled(d, h, PLAYER, "Aldric", DAY + 50, 9L, 0);
    check(h.xp == xp + 25 && h.fear == 3 && h.memory.peekLast().kind == Mem.YOU_FLED && h.knowledge(PLAYER) == 2 && logged(d, Chron.DROVE_OFF) == 1, "A flight is +25 experience, -5 fear, a memory and knowledge 2");
    Nemesis.playerFled(d, h, PLAYER, "Aldric", DAY + 51, 9L, 0);
    check(h.fear == 0, "Fear does not go below nothing");
    // winning: dead, vacancy, fear among the captains, the player knows it
    var victim = top(d, f, 4);
    var captain = ranked(d, f, 3).get(0);
    int fear = captain.fear;
    int scared = Nemesis.playerWon(d, victim, PLAYER, "Aldric", DAY + 60, 3L, 0);
    check(victim.state == State.DEAD && victim.how == 1 && victim.by.equals("Aldric") && victim.diedAt == DAY + 60 && d.get(victim.id) == victim, "A Nemesis the player kills is dead on the record");
    check(d.seated(f, 4) == 3 && (d.pend & (1 << f)) != 0, "Its seat is vacant and waits for the next free tick");
    check(scared >= 10 && captain.fear == fear + 10 && captain.memory.peekLast().kind == Mem.YOU_KILLED_KIN, "The captains of its clan are afraid and remember: " + scared);
    check(victim.knowledge(PLAYER) == 2 && logged(d, Chron.SLAIN) == 1, "The player knows it and the chronicle says who slew it");
    check(Nemesis.playerWon(d, victim, PLAYER, "Aldric", DAY + 61, 3L, 0) == 0, "A dead Nemesis cannot be killed twice");
    int pending = d.pend;
    Nemesis.fill(d, f, DAY + 62);
    check(d.seated(f, 4) == 4, "The next fill gives the seat to a successor");
    check(pending != 0, "The vacancy had been flagged");
    // raids: the experience of a led raid
    var l = top(d, f, 5);
    int x0 = l.xp;
    Nemesis.raidEnd(d, l, Nemesis.Result.BREACHED, DAY + 70, new Random(1));
    check(l.xp == x0 + 100 && l.raids == 1, "A breached home is +60 and +40: " + (l.xp - x0));
    Nemesis.raidEnd(d, l, Nemesis.Result.WON, DAY + 70, new Random(1));
    check(l.xp == x0 + 160, "A raid led is +60");
    Nemesis.raidEnd(d, l, Nemesis.Result.STALEMATE, DAY + 70, new Random(1));
    check(l.xp == x0 + 190, "A stalemate is half");
    int x1 = l.xp;
    Nemesis.raidEnd(d, l, Nemesis.Result.REPELLED, DAY + 70, new Random(1));
    check(l.xp == x1 - 20 && l.raids == 4, "A repelled raid costs 20");
    int wounded = 0, scarred = 0;
    for (int i = 0; i < 400; i++) {
      var t = Nemesis.create(d, f, 1, DAY, dice(i));
      if (t == null) break;
      Nemesis.raidEnd(d, t, Nemesis.Result.REPELLED, DAY, dice(i));
      if (t.state == State.WOUNDED) wounded++;
      if (t.scars > 0) scarred++;
      d.remove(t);
    }
    check(wounded > 50 && wounded < 190 && scarred > 50 && scarred < 190, "A repelled raid wounds and scars about a third of the time: " + wounded + ", " + scarred);
    Nemesis.raidEnd(d, victim, Nemesis.Result.WON, DAY, new Random(1));
    check(victim.raids == 0 || victim.state == State.DEAD, "The dead lead no raids");
  }

  // ------------------------------------------------------------------ duels

  static void duels() {
    var d = world(10);
    int f = DAWN;
    var a = ranked(d, f, 3).get(0);
    var b = ranked(d, f, 3).get(1);
    a.kills = 10;
    check(Nemesis.power(a) > Nemesis.power(b) + 70, "The test pair is unequal");
    // the same dice give the same duel
    var d2 = world(10);
    var a2 = d2.get(a.id);
    var b2 = d2.get(b.id);
    check(a2 != null && b2 != null, "Seeded charts with the same seed are the same people");
    a2.kills = 10;
    Nemesis.duel(d, a, b, DAY, new Random(42));
    Nemesis.duel(d2, a2, b2, DAY, new Random(42));
    check(a.won == a2.won && a.state == a2.state && b.state == b2.state && b.xp == b2.xp && b.until == b2.until, "A duel with a fixed seed has a fixed outcome");
    // statistics of many duels
    int strongWins = 0, deaths = 0, wounds = 0;
    for (int i = 0; i < 1000; i++) {
      var e = one(i, f);
      var x = ranked(e, f, 3).get(0);
      var y = ranked(e, f, 3).get(1);
      x.kills = 6;
      x.mentor = y.mentor = x.kin = y.kin = null;
      int xpBefore = x.xp, ypBefore = y.xp;
      Nemesis.duel(e, x, y, DAY, dice(i));
      var w = x.won == 1 ? x : y;
      var l = w == x ? y : x;
      if (w == x) strongWins++;
      check(w.won == 1 && l.lost == 1 && l.won == 0, "One winner, one loser");
      check(w.xp == (w == x ? xpBefore : ypBefore) + 40, "The winner earns 40");
      if (l.state == State.DEAD) {
        deaths++;
        if (!(l.how == 3 && l.by.equals(w.name))) check(false, "The loser died by the winner's hand");
      } else if (l.state == State.WOUNDED) {
        wounds++;
        long days = (l.until - DAY) / DAY;
        if (days < 2 || days > 5 || l.fear < 10) check(false, "The wounded loser is out two to five days and afraid: " + days);
      } else check(false, "The loser is dead or wounded");
    }
    check(strongWins > 800, "The stronger wins most duels: " + strongWins + " of 1000");
    check(deaths > 250 && deaths < 450 && deaths + wounds == 1000, "About a third of the losers die: " + deaths);
    // the weekly duel: only on the faction's day of the week; rivals of near power are linked first
    var w = world(11);
    Nemesis.skirmishes = false;
    for (int day = 1; day <= 6; day++) Nemesis.dailyTick(w, VESPER, day, day * DAY);
    check(w.fac[VESPER].stream().mapToInt(r -> r.won).sum() == 0 && w.fac[VESPER].stream().allMatch(r -> r.rival == null), "No duel and no rivalry before the faction's weekday");
    Nemesis.dailyTick(w, VESPER, 7, 7 * DAY);
    check(w.fac[VESPER].stream().anyMatch(r -> r.rival != null), "On its weekday rivals of near power are linked");
    int linked = 0;
    for (var r : w.fac[VESPER]) if (r.rival != null) {
      var o = w.get(r.rival);
      if (o != null && r.id.equals(o.rival) && o.rank == r.rank) linked++;
    }
    check(linked >= 2, "A rivalry is mutual and between equals of rank: " + linked);
    Nemesis.skirmishes = true;
    // a favour tilts the duel
    int favoured = 0;
    for (int i = 0; i < 400; i++) {
      var u = one(i, f);
      var x = ranked(u, f, 2).get(0);
      var y = ranked(u, f, 2).get(1);
      x.kills = y.kills;
      x.traits = y.traits;
      Nemesis.remember(x, Mem.FAVOUR, PLAYER, DAY, 0);
      if (i == 0) check(Nemesis.tilt(x) == 15 && Nemesis.tilt(y) == 0, "A favour owed is worth fifteen points of power in a duel");
      Nemesis.duel(u, x, y, DAY, dice(i));
      if (x.won == 1) favoured++;
    }
    check(favoured > 230 && favoured < 330, "The one the player helped wins more, not always: " + favoured + " of 400");
  }

  // ------------------------------------------------------------------ fear and exile

  static void fear() {
    var d = world(13);
    int f = VESPER;
    Nemesis.skirmishes = false;
    var hider = ranked(d, f, 3).get(0);
    var leaver = ranked(d, f, 3).get(1);
    var calm = ranked(d, f, 3).get(2);
    var prince = top(d, f, 6);
    hider.fear = 63;
    leaver.fear = 78;
    calm.fear = 64;
    prince.fear = 100;
    setXp(d, f, 2, 160);
    long now = 2 * DAY;
    Nemesis.dailyTick(d, f, 2, now);
    check(hider.fear == 61 && hider.state == State.HIDING && hider.until == now + DAY, "Above 60 a Nemesis hides for a day");
    check(leaver.fear == 76 && leaver.state == State.EXILED, "Above 75 it is exiled");
    check(calm.state == State.HIDING && prince.fear == 98 && prince.state != State.EXILED && prince.state != State.DEAD, "The Prince may hide but never leaves the clan");
    check(logged(d, Chron.EXILED) == 1 && logged(d, Chron.HIDES) >= 2, "The chronicle records both");
    check(d.seated(f, 3) == 6 && ranked(d, f, 3).stream().noneMatch(r -> r == leaver), "An exile's seat is refilled the same day");
    check(leaver.rank == 3 && d.get(leaver.id) == leaver, "The exile keeps its name and rank on the record");
    // hiding ends when the day is up and the fear has fallen
    NemesisLife.enabled = false;
    for (int day = 3; day <= 6; day++) Nemesis.dailyTick(d, f, day, day * DAY);
    NemesisLife.enabled = true;
    check(hider.fear < 60 && hider.state == State.ALIVE, "Fear fades two a day and the hiding Nemesis returns: " + hider.fear + " " + hider.state);
    // a hiding Nemesis does not lead raids and earns nothing meanwhile
    var e = world(14);
    var a = ranked(e, f, 3).get(0);
    a.state = State.HIDING;
    a.until = 9 * DAY;
    var lead = Nemesis.leader(e, f, 3, DAY, x -> false);
    check(lead != null && lead != a && lead.state == State.ALIVE, "A hiding Nemesis is not offered for a raid");
    int xp = a.xp;
    Nemesis.dailyTick(e, f, 2, 2 * DAY);
    check(a.xp == xp && a.state == State.HIDING, "And earns nothing while it hides");
    Nemesis.skirmishes = true;
  }

  // ------------------------------------------------------------------ cap and pruning

  static void caps() {
    var d = world(15);
    int f = DAWN;
    check(Nemesis.cap() == 24 && d.fac[f].size() == 21, "The default cap is 24 and a chart holds 21");
    var rng = d.rnd();
    for (int i = 0; i < 3; i++) check(Nemesis.create(d, f, 1, DAY, rng) != null, "Three fledglings fit");
    check(d.fac[f].size() == 24 && Nemesis.create(d, f, 1, DAY, rng) == null, "A fourth does not: the cap holds");
    // a seat holder may push out the weakest fledgling
    var weak = d.fac[f].stream().filter(r -> r.rank == 1).min(java.util.Comparator.comparingDouble(Nemesis::power)).orElseThrow();
    weak.xp = 0;
    d.fac[f].stream().filter(r -> r.rank == 1 && r != weak).forEach(r -> r.xp = 100);
    var seat = Nemesis.create(d, f, 2, DAY, rng);
    check(seat != null && d.fac[f].size() == 24 && d.get(weak.id) == null, "A newcomer of rank 2 pushes out the weakest fledgling");
    d.remove(seat);
    // the dead go first, the oldest first
    var dead = new ArrayList<Rec>();
    for (var r : new ArrayList<>(d.fac[f])) if (r.rank == 1) d.remove(r);
    for (int i = 0; i < 3; i++) dead.add(Nemesis.create(d, f, 1, DAY, rng));
    Nemesis.kill(d, dead.get(2), 30 * DAY, 4, "");
    Nemesis.kill(d, dead.get(0), 10 * DAY, 4, "");
    Nemesis.kill(d, dead.get(1), 20 * DAY, 4, "");
    var fresh = Nemesis.create(d, f, 1, DAY, rng);
    check(fresh != null && d.fac[f].size() == 24 && d.get(dead.get(0).id) == null && d.get(dead.get(1).id) != null && d.get(dead.get(2).id) != null, "The oldest dead is forgotten first");
    // exiles go after the dead
    Nemesis.exile(d, ranked(d, f, 2).get(0), 40 * DAY);
    Nemesis.fill(d, f, 40 * DAY);
    Nemesis.create(d, f, 1, DAY, rng);
    check(d.fac[f].size() <= 24 && d.get(dead.get(1).id) == null, "The next oldest dead goes next");
    // a bigger cap holds more
    Nemesis.capOverride = 30;
    int before = d.fac[f].size();
    for (int i = 0; i < 10; i++) Nemesis.create(d, f, 1, DAY, rng);
    check(d.fac[f].size() == 30 && before < 30, "A cap of 30 holds 30");
    Nemesis.capOverride = 22;
    check(Nemesis.cap() == 22, "The smallest cap is 22");
    Nemesis.capOverride = 5;
    check(Nemesis.cap() == 22, "A smaller one is read as 22 (the chart needs 21 seats)");
    Nemesis.dailyTick(d, f, 5, 5 * DAY);
    check(d.fac[f].size() <= 22 || d.fac[f].stream().noneMatch(r -> r.state == State.DEAD || r.state == State.EXILED), "The daily work prunes to the cap");
    Nemesis.capOverride = null;
    // the chronicle is a ring of 200, the memories of 12, the known players 64
    var e = new NemesisData();
    for (int i = 0; i < 300; i++) e.log(i, Chron.NAMED, 0, "n" + i, "", 2);
    check(e.chronicle.size() == 200 && e.chronicle.peekFirst().a.equals("n100") && e.chronicle.peekLast().a.equals("n299"), "The chronicle keeps the last 200");
    var r = Nemesis.create(e, 0, 1, 0, e.rnd());
    for (int i = 0; i < 100; i++) Nemesis.know(r, new UUID(i, i), 1 + i % 3);
    check(r.known.size() == NemesisData.KNOWN, "At most 64 players are known: " + r.known.size());
    check(Nemesis.create(e, 1, 1, 0, e.rnd()) != null, "Each faction has its own cap");
  }

  // ------------------------------------------------------------------ save and reload

  static void persistence() {
    var d = world(16);
    Nemesis.skirmishes = true;
    for (int day = 2; day <= 40; day++) for (int f = 0; f < 9; f++) Nemesis.dailyTick(d, f, day, day * DAY);
    var n = Nemesis.playerKilled(d, null, VESPER, PLAYER, "Aldric", 41 * DAY, 12345L, 1);
    Nemesis.playerFled(d, top(d, VESPER, 3), OTHER, "Bea", 41 * DAY, 99L, 0);
    Nemesis.playerWon(d, top(d, FROSTFANG, 4), PLAYER, "Aldric", 42 * DAY, 5L, 0);
    n.home = new UUID(1, 2);
    n.entity = new UUID(3, 4);
    n.bounty = 25;
    d.skew = 3 * DAY;
    d.pend = 5;
    d.log(1, Chron.HIDES, 3, "x", "y", 4);
    var a = NemesisData.toTag(d);
    var back = NemesisData.fromTag(a);
    var b = NemesisData.toTag(back);
    check(a.equals(b), "NBT to object to NBT is equal");
    check(back.byId.size() == d.byId.size() && back.chronicle.size() == d.chronicle.size() && back.skew == d.skew && back.pend == d.pend && back.seed == d.seed && back.roll == d.roll, "Counts, clock, seed and flags survive");
    var m = back.get(n.id);
    check(m != null && m.name.equals(n.name) && m.traits == n.traits && m.epithet == n.epithet && m.epithetArg.equals("Aldric") && m.rank == n.rank && m.xp == n.xp && m.kills == n.kills && m.bounty == 25 && n.home.equals(m.home) && n.entity.equals(m.entity) && m.seenPos == 12345L && m.seenDim == 1, "One record survives field by field");
    check(m.knowledge(PLAYER) == n.knowledge(PLAYER) && m.memory.size() == n.memory.size() && m.memory.peekLast().kind == Mem.KILLED_YOU, "Knowledge and memories survive");
    for (int f = 0; f < 9; f++) check(back.seeded[f] == d.seeded[f] && back.lastDay[f] == d.lastDay[f], "Bookkeeping of faction " + f);
    // through the real codec and a compressed file
    var enc = NemesisData.CODEC.encodeStart(NbtOps.INSTANCE, d).getOrThrow();
    var dec = NemesisData.CODEC.parse(NbtOps.INSTANCE, enc).getOrThrow();
    check(enc.equals(NemesisData.toTag(dec)), "The codec round trip is equal");
    try {
      var out = new java.io.ByteArrayOutputStream();
      NbtIo.writeCompressed((CompoundTag) enc, out);
      var in = NbtIo.readCompressed(new java.io.ByteArrayInputStream(out.toByteArray()), net.minecraft.nbt.NbtAccounter.unlimitedHeap());
      check(NemesisData.toTag(NemesisData.fromTag(in)).equals(a), "A compressed file round trip is equal (" + out.size() + " bytes)");
    } catch (java.io.IOException e) {
      check(false, "Compressed write failed " + e);
    }
    // old or damaged data never crashes
    check(NemesisData.fromTag(new CompoundTag()).byId.isEmpty(), "An empty tag is a fresh book");
    var wrong = a.copy();
    wrong.putInt("version", 99);
    check(NemesisData.fromTag(wrong).byId.isEmpty(), "An unknown version is a fresh book");
    var damaged = a.copy();
    var recs = damaged.getListOrEmpty("recs");
    var junk = new CompoundTag();
    junk.putInt("v", 7);
    junk.putString("id", "not-a-uuid");
    junk.putString("rv", "???");
    recs.add(junk);
    recs.add(new CompoundTag());
    damaged.put("recs", recs);
    var survived = NemesisData.fromTag(damaged);
    check(survived.byId.size() >= d.byId.size() && survived.byId.values().stream().allMatch(r -> r.rank >= 1 && r.rank <= 6 && r.faction >= 0 && r.faction < 9 && r.state != null), "A damaged entry is read with defaults and clamped, not thrown");
    var wild = new CompoundTag();
    wild.putIntArray("v", new int[] {99, -5, 9, 9, 9, 9, 500, 400, 0x7FFF0000, 0, -5, 77});
    wild.putInt("f", 77);
    var rec = Rec.load(wild);
    check(rec.rank == 6 && rec.xp == 0 && rec.scars == 99 && rec.fear == 100 && rec.faction == 8 && rec.state == State.ALIVE && rec.traits == 0, "Wild numbers are clamped");
    var tiny = new CompoundTag();
    tiny.putInt("version", 1);
    check(NemesisData.fromTag(tiny).chronicle.isEmpty(), "A book with only a version is empty");
  }

  // ------------------------------------------------------------------ knowledge

  static void knowledge() {
    var d = world(17);
    var n = ranked(d, VESPER, 4).get(0);
    check(n.knowledge(PLAYER) == 0 && n.knowledge(OTHER) == 0, "Nobody knows it at first");
    Nemesis.know(n, PLAYER, 2);
    check(n.knowledge(PLAYER) == 2 && n.knowledge(OTHER) == 0, "Knowledge is per player");
    Nemesis.know(n, PLAYER, 1);
    check(n.knowledge(PLAYER) == 2, "It never goes down");
    Nemesis.know(n, PLAYER, 9);
    check(n.knowledge(PLAYER) == 3, "Three is the most");
    Nemesis.know(n, null, 3);
    check(n.known.size() == 1, "A nobody knows nothing");
    var m = ranked(d, VESPER, 3).get(0);
    Nemesis.playerKilled(d, m, VESPER, PLAYER, "A", DAY, 0, 0);
    check(m.knowledge(PLAYER) == 1, "Meeting it when it kills the player is level 1");
    Nemesis.playerFled(d, m, PLAYER, "A", DAY, 0, 0);
    check(m.knowledge(PLAYER) == 2 && m.knowledge(OTHER) == 0, "Surviving a fight is level 2, for that player only");
    // the book keeps it for each player
    var back = NemesisData.fromTag(NemesisData.toTag(d));
    check(back.get(m.id).knowledge(PLAYER) == 2 && back.get(m.id).knowledge(OTHER) == 0 && back.get(n.id).knowledge(PLAYER) == 3, "And it survives a reload");
  }

  // ------------------------------------------------------------------ the once-a-second check

  static void checkTick() {
    var d = new NemesisData();
    d.seed = 99;
    long day = 10;
    for (int f = 0; f < 9; f++) {
      Nemesis.ensureSeeded(d, f, DAY);
      d.lastDay[f] = day - 1;
    }
    Nemesis.skirmishes = false;
    // before the first slot nothing runs, even though every day is owed
    long t = day * DAY + 100;
    t += Math.floorMod(Nemesis.AT - t, 20);
    check(Nemesis.check(d, t) == -1, "Nothing before the slot of the first faction");
    // only on the second's tick
    check(Nemesis.check(d, day * DAY + Nemesis.slot(0) + 1) == -1, "Only on the tick of the second");
    // one faction per check, in order, and each day once
    var served = new ArrayList<Integer>();
    long now = day * DAY + Nemesis.slot(8) + 5;
    now += Math.floorMod(Nemesis.AT - now, 20);
    for (int i = 0; i < 12; i++) {
      int f = Nemesis.check(d, now + i * 20L);
      if (f >= 0) served.add(f);
    }
    check(served.equals(List.of(0, 1, 2, 3, 4, 5, 6, 7, 8)), "One faction at most per check, each once: " + served);
    for (int f = 0; f < 9; f++) check(d.lastDay[f] == day, "Faction " + f + " is up to date");
    // a world that was away for a month catches up at most a week
    d.lastDay[3] = day - 30;
    long t2 = (day + 1) * DAY + Nemesis.slot(8) + 5;
    t2 += Math.floorMod(Nemesis.AT - t2, 20);
    int days = 0;
    for (int i = 0; i < 40; i++) if (Nemesis.check(d, t2 + i * 20L) == 3) days++;
    check(days >= 6 && days <= 8, "A long absence is caught up by at most a week: " + days);
    // a vacancy flagged by an event is filled on a free tick
    var e = world(18);
    for (int f = 0; f < 9; f++) e.lastDay[f] = 50;
    setXp(e, DAWN, 3, 320);
    setXp(e, DAWN, 2, 160);
    Nemesis.kill(e, top(e, DAWN, 4), 50 * DAY + 5, 4, "");
    check((e.pend & (1 << DAWN)) != 0 && e.seated(DAWN, 4) == 3, "A death flags the vacancy");
    long t3 = 50 * DAY + 100;
    t3 += Math.floorMod(Nemesis.AT - t3, 20);
    check(Nemesis.check(e, t3) == DAWN && e.seated(DAWN, 4) == 4 && e.pend == 0, "The next check fills it");
    // a fresh world seeds each faction on its own slot, no catch-up
    var g = new NemesisData();
    long t4 = 400 * DAY + Nemesis.slot(1) + 3;
    t4 += Math.floorMod(Nemesis.AT - t4, 20);
    int first = Nemesis.check(g, t4);
    int second = Nemesis.check(g, t4 + 20);
    check(first == 0 && second == 1 && g.seeded[0] && g.seeded[1] && !g.seeded[2] && g.lastDay[0] == 400, "A new world draws one chart per check and starts today: " + first + "," + second);
    Nemesis.skirmishes = true;
  }

  // ------------------------------------------------------------------ the raid hook

  static void raidHook(GameTestHelper test) {
    RaidTest.fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var nd = Nemesis.data(s);
    nd.reset();
    long t0 = RaidTest.T0;
    var p = RaidTest.player(test, 24);
    var q = RaidTest.player(test, 24);
    var w = RaidTest.player(test, 24);
    RaidTest.town(test, DAWN, 300, 0);
    for (var x : List.of(p, q, w)) b.setGrudge(x.getUUID(), x.getPlainTextName(), DAWN, 90, t0);
    var r = book.plan(s, b, p, DAWN, t0, true);
    check(r != null && r.commander != null && r.champion != null, "A raid is planned");
    var cmd = nd.get(r.commander.nemesis);
    var chp = nd.get(r.champion.nemesis);
    check(cmd != null && chp != null && cmd != chp && cmd.faction == DAWN && chp.faction == DAWN, "Commander and champion of a raid are roster Nemeses of the faction");
    check(cmd.rank >= 2 && cmd.rank <= 4 && chp.rank >= 2 && chp.rank <= 5 && chp.rank >= cmd.rank, "Of the rank the strength of the raid asks for: " + cmd.rank + " and " + chp.rank + " at strength " + r.strength);
    check(r.commander.name.equals(cmd.name) && r.commander.mask == (cmd.traits & 7) && r.champion.mask == (chp.traits & 7), "The raid carries their names and their coded traits");
    check(cmd.state == State.ALIVE && nd.fac[DAWN].contains(cmd) && Nemesis.rankKey(WorldBrain.bloc(DAWN), cmd.rank).length() > 0, "They stand in the roster");
    // a second raid never borrows a leader already out
    var r2 = book.plan(s, b, q, DAWN, t0, true);
    check(r2 != null && r2.commander.nemesis != null && !HashSetOf(r.commander.nemesis, r.champion.nemesis).contains(r2.commander.nemesis) && !HashSetOf(r.commander.nemesis, r.champion.nemesis).contains(r2.champion.nemesis) && !r2.commander.nemesis.equals(r2.champion.nemesis), "A leader who is out is not offered to another raid");
    // bodies carry the link
    var pos = NpcBrainTest.at(test, 5, 5);
    var body = RaidForces.spawn(l, DAWN, Role.COMMANDER, pos, r.id, 0, r.commander);
    check(body != null && body.getPersistentData().getStringOr("noctisNemesis", "").equals(cmd.id.toString()) && body.getPersistentData().getIntOr("noctisTraits", -1) == r.commander.mask && body.getCustomName().getString().equals(NemesisBody.title(cmd).getString()) && body.getCustomName().getString().contains(cmd.name), "The body carries the Nemesis id, its traits and its name under its rank title");
    // killed in the fray: dead on the roster, the seat is vacant
    int seats = nd.seated(DAWN, cmd.rank);
    r.units.add(body.getUUID());
    book.unitDied(l, r, body, false, t0 + 10);
    check(cmd.state == State.DEAD && cmd.how == 2 && !r.commander.alive && nd.seated(DAWN, cmd.rank) == seats - 1, "A commander who falls in a raid is dead on the roster");
    for (int k = 2; k < cmd.rank; k++) setXp(nd, DAWN, k, Nemesis.XP[k + 1]);
    Nemesis.fill(nd, DAWN, t0 + 11);
    check(nd.seated(DAWN, cmd.rank) == Nemesis.SEATS[cmd.rank], "And is succeeded by someone with the experience");
    body.discard();
    // killed by the player: the player's own raid, the Nemesis is dead by the player
    var body2 = RaidForces.spawn(l, DAWN, Role.CHAMPION, NpcBrainTest.at(test, 6, 6), r.id, 2, r.champion);
    r.units.add(body2.getUUID());
    book.unitDied(l, r, body2, true, t0 + 20);
    check(chp.state == State.DEAD && chp.how == 1 && chp.by.equals(p.getPlainTextName()) && chp.knowledge(p.getUUID()) >= 2, "A champion the player kills is dead by the player, who knows it");
    body2.discard();
    // survivors earn: a breached home is +100, a repelled raid -20
    var c2 = nd.get(r2.commander.nemesis);
    int x2 = c2.xp;
    book.resolve(s, b, r2, Raids.Outcome.BREACHED, t0 + 100, true);
    check(c2.xp == x2 + 100 && c2.raids == 1, "The commander of a raid that breached earns 100: " + (c2.xp - x2));
    var r3 = book.plan(s, b, w, DAWN, t0 + 200, true);
    var c3 = nd.get(r3.commander.nemesis);
    int x3 = c3.xp, rd3 = c3.raids;
    book.resolve(s, b, r3, Raids.Outcome.REPELLED, t0 + 300, true);
    check(c3.xp == x3 - 20 && c3.raids == rd3 + 1, "The commander of a repelled raid loses 20: " + (c3.xp - x3));
    // aborted raids change nothing
    var r4 = book.plan(s, b, q, DAWN, t0 + 400, true);
    var c4 = nd.get(r4.commander.nemesis);
    int x4 = c4.xp, rd4 = c4.raids;
    book.abort(s, b, r4, t0 + 500);
    check(c4.xp == x4 && c4.raids == rd4, "An aborted raid is nobody's win");
    // the old roster of Raids still works and the Champion class still builds by hand
    var old = new Raids.Champion("Test", FROSTFANG, 2, 3, 0, true);
    check(old.nemesis == null && old.mask == 4 && Raids.Champion.load(old.save()).mask == 4 && Raids.Champion.load(r.commander.save()).nemesis.equals(cmd.id), "Raids.Champion still builds by hand and its link survives a save");
    // no free Nemesis: a fresh grunt who earns a name enters the roster
    var fresh = new NemesisData();
    fresh.seed = 3;
    Nemesis.ensureSeeded(fresh, BJORN, DAY);
    for (var x : fresh.fac[BJORN]) x.state = State.HIDING;
    int count = fresh.fac[BJORN].size();
    var grunt = Nemesis.leader(fresh, BJORN, 3, DAY, x -> false);
    check(grunt != null && grunt.rank == 1 && fresh.fac[BJORN].contains(grunt) && fresh.fac[BJORN].size() == count + 1 && logged(fresh, Chron.NAMED) == 1, "With no one free, a fresh grunt earns a name and enters the roster");
    // switched off: the old invention
    Nemesis.enabledOverride = false;
    var r5 = book.plan(s, b, q, DAWN, t0 + 600, true);
    check(r5 != null && r5.commander.nemesis == null && r5.champion.nemesis == null, "With the system off the raid invents its lieutenants as before: " + (r5 == null ? "no raid" : r5.commander.name + " " + r5.commander.nemesis));
    Nemesis.enabledOverride = true;
    RaidTest.fresh(test);
  }

  private static HashSet<UUID> HashSetOf(UUID... ids) {
    return new HashSet<>(List.of(ids));
  }

  // ------------------------------------------------------------------ the commands

  static void commands(GameTestHelper test) {
    try {
      commandsRun(test);
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
      check(false, "A command failed to parse: " + e.getMessage());
    }
  }

  static void commandsRun(GameTestHelper test) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
    RaidTest.fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var d = Nemesis.data(s);
    d.reset();
    var p = RaidTest.player(test, 24);
    var dispatcher = s.getCommands().getDispatcher();
    var out = new WorldBrainTest.Capture();
    var admin = new net.minecraft.commands.CommandSourceStack(out, p.position(), Vec2.ZERO, l, LevelBasedPermissionSet.GAMEMASTER, "Test", net.minecraft.network.chat.Component.literal("Test"), s, p);
    check(dispatcher.execute("noctis nemesis list", admin) == 1 && out.text().contains("House Vesper") && out.text().contains("no chart yet"), "list on an empty book: " + out.text().replace('\n', '|'));
    out.lines.clear();
    check(dispatcher.execute("noctis nemesis list vesper", admin) == 1 && d.fac[VESPER].size() == 21 && out.lines.size() >= 22 && out.text().contains("Prince"), "list <faction> draws the chart: " + out.lines.size() + " lines");
    out.lines.clear();
    var prince = top(d, VESPER, 6);
    check(dispatcher.execute("noctis nemesis inspect " + prince.name, admin) == 1 && out.text().contains(prince.name) && out.text().contains("Power") && out.text().contains("perk:") && out.text().contains(prince.id.toString()), "inspect by name: " + out.text().replace('\n', '|'));
    out.lines.clear();
    check(dispatcher.execute("noctis nemesis inspect " + prince.id, admin) == 1 && out.text().contains(prince.name), "inspect by id");
    out.lines.clear();
    check(dispatcher.execute("noctis nemesis inspect Nobody Atall", admin) == 0 && out.text().contains("No single Nemesis"), "inspect of nobody fails");
    out.lines.clear();
    var five = top(d, VESPER, 5);
    check(dispatcher.execute("noctis nemesis promote " + five.name, admin) == 0 && five.rank == 5 && out.text().contains("full"), "promote into a full rank is refused");
    out.lines.clear();
    check(dispatcher.execute("noctis nemesis kill " + prince.name, admin) == 1 && prince.state == State.DEAD && d.seated(VESPER, 6) == 0, "kill makes the seat vacant");
    check(dispatcher.execute("noctis nemesis kill " + prince.name, admin) == 0, "kill twice is refused");
    check(dispatcher.execute("noctis nemesis promote " + five.name, admin) == 1 && five.rank == 6 && five.xp >= 900, "promote takes the vacant seat");
    out.lines.clear();
    check(dispatcher.execute("noctis nemesis spawn vesper 2", admin) == 0 && d.fac[VESPER].size() == 21, "spawn into a full rank is refused");
    check(dispatcher.execute("noctis nemesis spawn vesper 1", admin) == 1 && d.fac[VESPER].stream().anyMatch(r -> r.rank == 1), "spawn at rank 1 makes a fledgling");
    check(dispatcher.execute("noctis nemesis spawn bjorn", admin) == 0 || d.fac[BJORN].size() >= 21, "spawn on an undrawn faction draws its chart first");
    boolean bad = false;
    try {
      dispatcher.execute("noctis nemesis spawn nowhere", admin);
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
      bad = true;
    }
    check(!bad && d.fac[VESPER].size() >= 21, "An unknown faction is a failure message, not a crash");
    out.lines.clear();
    long skew = d.skew;
    int day0 = d.chronicle.size();
    check(dispatcher.execute("noctis nemesis sim 30", admin) >= 1 && d.skew == skew + 30 * DAY && out.text().contains("30 days passed"), "sim 30 passes thirty days: " + out.text().replace('\n', '|'));
    check(d.chronicle.size() > day0 && d.fac[VESPER].size() >= 21, "The thirty days wrote history");
    for (int f = 0; f < 9; f++) check(d.seated(f, 6) == 1 && d.seated(f, 2) <= 8 && d.seated(f, 3) <= 6, "Seats hold after the sim: faction " + f);
    out.lines.clear();
    check(dispatcher.execute("noctis nemesis cost", admin) == 1, "cost runs");
    check(dispatcher.execute("noctis nemesis reset", admin) == 1 && d.byId.isEmpty() && d.chronicle.isEmpty() && d.skew == 0 && !d.seeded[0], "reset forgets everything, the skipped days too");
    // not for everyone
    boolean refused = false;
    try {
      dispatcher.execute("noctis nemesis list", new net.minecraft.commands.CommandSourceStack(new WorldBrainTest.Capture(), p.position(), Vec2.ZERO, l, LevelBasedPermissionSet.ALL, "Test", net.minecraft.network.chat.Component.literal("Test"), s, p));
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
      refused = true;
    }
    check(refused, "A plain player may not use it");
    d.reset();
  }

  // ------------------------------------------------------------------ cost

  static void budget() {
    // 2000 consecutive ticks with a faction's daily work in the middle, nine charts full
    var d = world(19);
    Nemesis.skirmishes = true;
    long day = 30;
    for (int f = 0; f < 9; f++) d.lastDay[f] = day - 1;
    long start = day * DAY + Nemesis.slot(0) - 1000;
    Nemesis.check(d, start); // warm up
    long t0 = System.nanoTime();
    int served = 0;
    for (long t = start; t < start + 2000; t++) if (Nemesis.check(d, t) >= 0) served++;
    double ms = (System.nanoTime() - t0) / 1e6 / 2000;
    LOG.info("[NemesisTest] 2000 ticks with a faction's day inside: {} ms per tick, {} served", String.format("%.5f", ms), served);
    check(served >= 1 && ms < .2, "2000 ticks cost " + ms + " ms per tick (budget 0.2)");
    // a whole day with all nine factions full and a weekday for duels: the average and the slowest single check
    var e = world(20);
    for (int f = 0; f < 9; f++) e.lastDay[f] = 6;
    for (int f = 0; f < 9; f++) for (var r : e.fac[f]) r.xp += 400;
    long base = 7 * DAY;
    long worst = 0, sum = 0;
    int ran = 0;
    for (long t = base; t < base + DAY; t++) {
      long a = System.nanoTime();
      int f = Nemesis.check(e, t);
      long dt = System.nanoTime() - a;
      sum += dt;
      if (f >= 0) {
        ran++;
        worst = Math.max(worst, dt);
      }
    }
    double avg = sum / 1e6 / DAY;
    LOG.info("[NemesisTest] a full day, 9 factions full: {} ms per tick on average, {} ms for the slowest check, {} factions served", String.format("%.5f", avg), String.format("%.4f", worst / 1e6), ran);
    check(ran == 9 && avg < .2, "A whole day costs " + avg + " ms per tick (budget 0.2), served " + ran);
    check(worst / 1e6 < 20, "No single check is a big tick: " + worst / 1e6 + " ms");
    // the heavy day: every faction owes a week at once, still one faction per check
    var g = world(21);
    for (int f = 0; f < 9; f++) g.lastDay[f] = 0;
    long t1 = 100 * DAY + Nemesis.slot(8) + 10;
    t1 += Math.floorMod(Nemesis.AT - t1, 20);
    int maxPerCheck = 0;
    for (int i = 0; i < 200; i++) {
      var before = g.lastDay.clone();
      Nemesis.check(g, t1 + i * 20L);
      int changed = 0;
      for (int f = 0; f < 9; f++) if (before[f] != g.lastDay[f]) changed++;
      maxPerCheck = Math.max(maxPerCheck, changed);
    }
    check(maxPerCheck == 1, "Nine factions owing months are served one per check: " + maxPerCheck);
  }

  // ------------------------------------------------------------------ the ecosystem

  /** tools/nemesis_sim.py replayed on the real engine: nine factions, the daily work, and the three signature events of the player. */
  static double[] ecosystemRun(long seed, double eventsPerDay, int days, boolean report) {
    var d = new NemesisData();
    d.seed = seed;
    var rng = new Random(seed * 7919 + 13);
    Nemesis.speedOverride = 1.0;
    Nemesis.skirmishes = true;
    long[] vacancies = new long[7];
    int samples = 0, worstRun = 0, worstRunAfter = 0, deadTotal = 0;
    int[] run = new int[9], runAfter = new int[9];
    long afterVac = 0;
    for (int day = 1; day <= days; day++) {
      long now = day * DAY;
      for (int f = 0; f < 9; f++) {
        Nemesis.dailyTick(d, f, day, now);
        if (day > 20) {
          for (int r = 2; r <= 5; r++) afterVac += Nemesis.SEATS[r] - d.seated(f, r);
          runAfter[f] = d.seated(f, 6) == 0 ? runAfter[f] + 1 : 0;
          worstRunAfter = Math.max(worstRunAfter, runAfter[f]);
        }
      }
      int events = (int) eventsPerDay + (rng.nextDouble() < eventsPerDay % 1 ? 1 : 0);
      for (int k = 0; k < events; k++) {
        int f = rng.nextInt(9);
        var live = new ArrayList<Rec>();
        for (var r : d.fac[f]) if (r.state == State.ALIVE) live.add(r);
        if (live.isEmpty()) continue;
        var n = live.get(rng.nextInt(live.size()));
        double ev = rng.nextDouble();
        if (ev < .45) Nemesis.playerKilled(d, n, f, PLAYER, "Aldric", now, 1, 0);
        else if (ev < .7) Nemesis.playerFled(d, n, PLAYER, "Aldric", now, 1, 0);
        else if (n.rank >= 2) Nemesis.playerWon(d, n, PLAYER, "Aldric", now, 1, 0);
        else Nemesis.kill(d, n, now, 4, "");
      }
      if (day > 20) {
        samples++;
        for (int f = 0; f < 9; f++) {
          for (int r = 2; r <= 5; r++) vacancies[r] += Nemesis.SEATS[r] - d.seated(f, r);
          run[f] = d.seated(f, 6) == 0 ? run[f] + 1 : 0;
          worstRun = Math.max(worstRun, run[f]);
          if (d.fac[f].size() > Nemesis.cap()) check(false, "A faction exceeded its cap in the simulation: " + d.fac[f].size());
          for (int r = 2; r <= 6; r++) if (d.seated(f, r) > Nemesis.SEATS[r]) check(false, "A seat limit was exceeded in the simulation");
        }
      }
    }
    for (var n : d.byId.values()) if (n.state == State.DEAD) deadTotal++;
    double[] fill = new double[7];
    long seats = 0, vac = 0;
    for (int r = 2; r <= 5; r++) {
      fill[r] = 100.0 * (1 - vacancies[r] / (double) ((long) samples * 9 * Nemesis.SEATS[r]));
      seats += (long) samples * 9 * Nemesis.SEATS[r];
      vac += vacancies[r];
    }
    double overall = 100.0 * (1 - vac / (double) seats), after = 100.0 * (1 - afterVac / (double) seats);
    if (report)
      LOG.info("[NemesisTest] ecosystem seed {} {} events/day {} days: seats filled before the daily refill r2 {} r3 {} r4 {} r5 {} (all {}), after the refill {}, worst gap of the Prince {} days, dead kept {}, chronicle {}",
          seed, eventsPerDay, days, String.format("%.1f", fill[2]), String.format("%.1f", fill[3]), String.format("%.1f", fill[4]), String.format("%.1f", fill[5]), String.format("%.1f", overall), String.format("%.1f", after), worstRun, deadTotal, d.chronicle.size());
    return new double[] {fill[2], fill[3], fill[4], fill[5], overall, worstRun, worstRunAfter, after};
  }

  static void ecosystem() {
    for (long seed : new long[] {1, 2, 3}) {
      var r = ecosystemRun(seed, .4, 300, true);
      check(r[0] >= 95 && r[1] >= 95 && r[2] >= 95 && r[3] >= 95, "Seats of rank 2 to 5 are filled at least 95 percent (seed " + seed + "): " + String.format("%.1f %.1f %.1f %.1f", r[0], r[1], r[2], r[3]));
      check(r[5] <= 3 && r[6] <= 3, "The Prince's seat is never empty more than 3 days in a row (seed " + seed + "): " + r[5] + " " + r[6]);
    }
    var busy = ecosystemRun(4, 6, 300, true);
    check(busy[4] >= 95 && busy[5] <= 3, "With six events a day the seats still hold: " + String.format("%.1f", busy[4]) + " and a gap of " + busy[5]);
    var quiet = ecosystemRun(5, 0, 300, true);
    check(quiet[4] >= 95 && quiet[5] <= 3, "With no player at all the world still turns: " + String.format("%.1f", quiet[4]));
    // the same seed gives the same history
    var a = ecosystemRun(6, .4, 120, false);
    var b = ecosystemRun(6, .4, 120, false);
    check(java.util.Arrays.equals(a, b), "The simulation is deterministic");
  }
}
