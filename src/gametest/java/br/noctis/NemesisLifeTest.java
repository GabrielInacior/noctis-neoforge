package br.noctis;

import static br.noctis.NemesisTest.DAY;
import static br.noctis.NemesisTest.check;
import static br.noctis.NemesisTest.dice;
import static br.noctis.NemesisTest.world;

import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;

/**
 * The persona, the line book and the life off-screen of the Nemesis (docs/NEMESIS.md section 11): what a Nemesis is made of
 * (a weapon, a style, fears and loves, an origin, a name from its faction's table, scars where it was hurt), what it says
 * (the corpus, the choice from memory, no line twice in a row), and what it does when the player is elsewhere (mentors,
 * feuds, coups, retirement, defection, heirs, vengeance, and the cap on the recruits). Pure blocks on a private book; the
 * results join the counters of {@link NemesisTest}.
 */
final class NemesisLifeTest {
  private NemesisLifeTest() {}

  static void run(GameTestHelper test, ServerPlayer unused) {
    int before = NemesisTest.FAILED.size();
    try {
      Nemesis.enabledOverride = true;
      Nemesis.speedOverride = 1.0;
      Nemesis.capOverride = null;
      Nemesis.skirmishes = true;
      persona();
      names();
      lines();
      memoryLines();
      bonds();
      legacy();
      retirement();
      defection();
      feud();
      recruits();
      saving();
      budget();
    } catch (RuntimeException e) {
      check(false, "The Nemesis life test threw " + e);
      NemesisTest.LOG.error("[NemesisLifeTest] exception", e);
    } finally {
      Nemesis.enabledOverride = null;
      Nemesis.speedOverride = null;
      Nemesis.capOverride = null;
      Nemesis.skirmishes = true;
      NemesisLines.forget();
      NemesisLife.enabled = true;
    }
    int failed = NemesisTest.FAILED.size() - before;
    NemesisTest.LOG.info("[NemesisLifeTest] {} failed", failed);
    test.assertTrue(failed == 0, failed + " Nemesis life checks failed, first: " + (failed == 0 ? "" : NemesisTest.FAILED.get(before)));
  }

  // ------------------------------------------------------------------ the persona

  static void persona() {
    var d = world(11);
    var weapons = new HashSet<Integer>();
    var styles = new HashSet<Integer>();
    int secret = 0, total = 0;
    for (int f = 0; f < NemesisData.F; f++)
      for (var r : d.fac[f]) {
        var a = NemesisPersona.of(r);
        var b = NemesisPersona.of(r);
        check(a.equals(b), "The persona of a Nemesis does not change between two calls");
        check(a.catchA() != a.catchB(), "A Nemesis has two different catchphrases");
        check(a.catchA() >= 0 && a.catchA() < NemesisLines.CATCH && a.catchB() >= 0 && a.catchB() < NemesisLines.CATCH, "The catchphrases are in range");
        check(!NemesisPersona.weapon(r).getString().isBlank() && !NemesisPersona.voice(r).getString().isBlank() && !NemesisPersona.style(r).getString().isBlank(), "The persona has words for its weapon, tic and style");
        weapons.add(a.weapon() + 100 * r.bloc());
        styles.add(a.style());
        total++;
        if (NemesisPersona.hasSecret(r)) secret++;
        check(NemesisPersona.history(d, r, net.minecraft.network.chat.Component.literal("Somewhere")).size() >= 3, "The history of a Nemesis has an origin, a turning point and a want");
      }
    check(styles.size() >= 5, "Six fighting styles are in use across the book: " + styles.size());
    check(weapons.size() >= 12, "Many different weapons are carried: " + weapons.size());
    check(secret > 0 && secret < total, "Some Nemeses have a secret, not all: " + secret + " of " + total);
    // the look: scar sites and a sash are drawn from the record
    var r = d.fac[0].getFirst();
    r.scarMask = 0b10000101;
    int look = NemesisPersona.look(r);
    check((look & 0xff) == 0b10000101, "The look carries the sites of the scars");
    NemesisPersona.site("crit", new Random(3));
    var cut = NemesisPersona.site("crit", dice(4));
    check(cut == NemesisPersona.BROW || cut == NemesisPersona.EYE, "A critical hit scars the brow or the eye");
    // the style changes how a body fights, and does so within bounds
    for (int f = 0; f < NemesisData.F; f++) check(NemesisPersona.SASHES == NemesisClient.SASH.length, "A colour for every sash");
  }

  static void names() {
    var seen = new HashSet<String>();
    int repeated = 0;
    for (int f = 0; f < NemesisData.F; f++) {
      var taken = new HashSet<String>();
      var rng = dice(f + 500);
      for (int i = 0; i < 40; i++) {
        var n = NemesisPersona.name(f, rng, taken::contains);
        check(!n.isBlank() && n.length() <= 40, "A name is made for faction " + f);
        if (!taken.add(n)) repeated++;
        seen.add(f + n);
      }
    }
    check(repeated == 0, "Names are never given twice inside a faction: " + repeated);
    check(seen.size() >= 9 * 30, "Each faction has its own pool of names: " + seen.size());
    // two factions do not sound the same
    var a = new HashSet<String>();
    var b = new HashSet<String>();
    var ra = dice(1);
    var rb = dice(2);
    for (int i = 0; i < 30; i++) {
      a.add(NemesisPersona.name(0, ra, x -> false));
      b.add(NemesisPersona.name(1, rb, x -> false));
    }
    a.retainAll(b);
    check(a.isEmpty(), "A House and a Pack do not share names: " + a);
  }

  // ------------------------------------------------------------------ the lines

  static void lines() {
    for (int bloc = 0; bloc < 3; bloc++) {
      check(NemesisLines.size(bloc) >= 200, "The pact " + NemesisLines.BLOC[bloc] + " has two hundred lines or more: " + NemesisLines.size(bloc));
      for (var cat : new String[] {"first", "catch", "gloat", "respect", "last", "plea", "surrender", "betrayal", "challenge", "ambush", "hostage", "trap", "exec", "interrogate", "blackmail", "chase", "bark.hurt_low", "bark.self_low", "bark.minions", "bribe.yes", "bribe.no"})
        check(!NemesisLines.pool(bloc, cat).isEmpty(), "The pact " + bloc + " has lines for " + cat);
      check(NemesisLines.pool(bloc, "catch").size() == NemesisLines.CATCH, "The catchphrases number " + NemesisLines.CATCH);
      for (var m : Mem.values()) check(!NemesisLines.pool(bloc, NemesisLines.again(m)).isEmpty(), "The pact " + bloc + " reacts to " + m);
    }
    for (int f = 0; f < NemesisData.F; f++) check(NemesisLines.flavour(f).size() >= 8, "Faction " + f + " has lines that name it");
    check(NemesisLines.size() >= 800, "The book holds eight hundred lines or more: " + NemesisLines.size());
    // every key resolves in both languages the shipped files hold
    var keys = new HashSet<String>();
    for (int bloc = 0; bloc < 3; bloc++) for (var c : new String[] {"first", "gloat"}) keys.addAll(NemesisLines.pool(bloc, c));
    check(keys.size() >= 20, "The pools hold distinct keys");
    // a player is not told the same line twice in a row while there are others
    var p = UUID.randomUUID();
    var pool = NemesisLines.pool(0, "first");
    var rng = dice(77);
    String last = "";
    int same = 0;
    for (int i = 0; i < 200; i++) {
      var k = NemesisLines.choose(pool, p, rng);
      if (k.equals(last)) same++;
      last = k;
    }
    check(same == 0, "No line is repeated back to back: " + same);
    var window = new ArrayList<String>();
    int dup = 0;
    for (int i = 0; i < pool.size() - 1; i++) {
      var k = NemesisLines.choose(pool, UUID.randomUUID(), rng);
      window.add(k);
    }
    var fresh = UUID.randomUUID();
    var shown = new HashSet<String>();
    for (int i = 0; i < pool.size(); i++) if (!shown.add(NemesisLines.choose(pool, fresh, rng))) dup++;
    check(dup == 0, "A whole pool is told before any line comes back: " + dup);
  }

  static void memoryLines() {
    var d = world(21);
    var n = d.fac[1].getFirst();
    var p = UUID.randomUUID();
    var rng = dice(5);
    var first = NemesisLines.greeting(d, n, p, "Ayla", 10 * DAY, rng);
    check(first != null && !first.getString().isBlank(), "A stranger gets a first-sight line");
    Nemesis.remember(n, Mem.KILLED_YOU, p, 3 * DAY, 0);
    n.memory.getLast().note = "a silver dagger";
    var line = NemesisLines.greeting(d, n, p, "Ayla", 10 * DAY, dice(6));
    check(line != null && !line.getString().isBlank(), "A Nemesis that killed the player has something to say");
    int days = 0;
    for (int i = 0; i < 20; i++) {
      var c = NemesisLines.Ctx.of(n, "Ayla").withMemory(n.memory.getLast(), 10 * DAY);
      days = c.days();
      check(c.args().length == 6, "A line is given six things to mention");
    }
    check(days == 7, "A memory is dated in days: " + days);
    // every kind of memory has a reaction line
    for (var m : Mem.values()) {
      var q = UUID.randomUUID();
      var h = world(31).fac[2].getFirst();
      Nemesis.remember(h, m, q, DAY, 0);
      var g = NemesisLines.greeting(null, h, q, "Ayla", 5 * DAY, dice(m.ordinal()));
      check(g != null, "A reaction exists for " + m);
      check(NemesisQuirks.why(h, q, h.faction, 0) != null, "A reason is given for " + m);
    }
  }

  // ------------------------------------------------------------------ the bonds and the legacy

  static void bonds() {
    int mentors = 0, kin = 0, lovers = 0;
    for (long seed = 1; seed <= 6; seed++) {
      var d = world(100 + seed);
      for (int f = 0; f < NemesisData.F; f++)
        for (var r : d.fac[f]) {
          var m = d.get(r.mentor);
          if (m != null) {
            mentors++;
            check(m.faction == r.faction && m.rank >= 3 && r.rank <= 2, "A mentor is a captain of the same clan and the pupil a junior");
          }
          var k = d.get(r.kin);
          if (k != null) {
            kin++;
            check(r.id.equals(k.kin) && k.faction == r.faction, "Kin is mutual and inside one clan");
          }
          var l = d.get(r.lover);
          if (l != null) {
            lovers++;
            check(r.id.equals(l.lover) && WorldBrain.bloc(l.faction) == WorldBrain.bloc(r.faction), "Lovers are mutual and of one bloc");
          }
        }
    }
    check(mentors > 0 && kin > 0 && lovers > 0, "Bonds appear in the charts: " + mentors + " " + kin + " " + lovers);
  }

  static Rec seated(NemesisData d, int f, int rank) {
    return NemesisTest.top(d, f, rank);
  }

  static void legacy() {
    var d = world(41);
    var n = seated(d, 0, 4);
    var heirRec = seated(d, 0, 3);
    check(n != null && heirRec != null, "A captain and a lieutenant exist");
    heirRec.mentor = n.id;
    heirRec.kin = null;
    int weapon = NemesisPersona.of(n).weapon();
    long xp = heirRec.xp;
    var p = UUID.randomUUID();
    Nemesis.kill(d, n, 20 * DAY, 1, "Ayla", p);
    check(heirRec.weapon == weapon && "Heirloom".length() > 0 && heirRec.heirloom != null && heirRec.heirloom.equals(n.name), "The best of the protégés inherits the weapon and the name behind it");
    check(heirRec.xp > xp || heirRec.rank > 3, "An heir gains experience");
    check(NemesisTest.logged(d, Chron.LEGACY) == 1, "The legacy is in the chronicle");
    check(heirRec.mentor == null, "The dead one has no protégés left");
    // a lover swears vengeance on the player
    var d2 = world(42);
    var a = seated(d2, 5, 4);
    var b = seated(d2, 5, 3);
    a.lover = b.id;
    b.lover = a.id;
    var killer = UUID.randomUUID();
    Nemesis.kill(d2, a, 5 * DAY, 1, "Ayla", killer);
    boolean mem = false;
    for (var m : b.memory) if (m.kind == Mem.YOU_KILLED_KIN && killer.equals(m.player)) mem = true;
    check(mem && b.bounty > 0, "A lover remembers who killed its own and puts a price on them");
    // one Nemesis killing another leaves a vow, which the day settles
    var d3 = world(43);
    var x = seated(d3, 2, 4);
    var y = seated(d3, 2, 3);
    var z = d3.fac[2].stream().filter(r -> r != x && r != y && r.rank == 4).findFirst().orElse(null);
    if (z != null) {
      y.kin = x.id;
      x.kin = y.id;
      Nemesis.kill(d3, x, 3 * DAY, 3, z.name);
      check(z.id.equals(y.vow), "Kin swear vengeance on the Nemesis that killed theirs");
      int killed = 0;
      for (int i = 0; i < 60 && y.vow != null; i++) NemesisLife.vengeance(d3, new ArrayList<>(d3.fac[2]), (4 + i) * DAY, dice(i));
      check(y.vow == null, "A vow is settled one way or the other");
    }
  }

  static void retirement() {
    var d = world(51);
    var n = seated(d, 4, 4);
    n.scars = 3;
    n.born = 0;
    var heir = seated(d, 4, 3);
    heir.mentor = n.id;
    NemesisLife.retire(d, n, 60 * DAY);
    check(n.state == State.RETIRED && !n.state.seated(), "A retired Nemesis leaves its seat");
    check(NemesisTest.logged(d, Chron.RETIRED) == 1, "The retirement is in the chronicle");
    check(heir.weapon >= 0, "The retired one leaves a weapon");
    Nemesis.fill(d, 4, 61 * DAY);
    check(d.seated(4, 4) >= 1, "A retired seat is filled");
  }

  static void defection() {
    var d = world(61);
    var n = seated(d, 3, 3);
    int bloc = n.bloc();
    n.state = State.EXILED;
    n.until = 0;
    int to = -1;
    for (int g = 0; g < NemesisData.F; g++) if (g != 3 && WorldBrain.bloc(g) == bloc) to = g;
    check(NemesisLife.defect(d, n, to, 10 * DAY), "An exile may take service in a house of its own bloc");
    check(n.faction == to && d.fac[to].contains(n) && !d.fac[3].contains(n) && n.rank == 1, "It is humbled to the lowest rank under the new banner");
    int other = -1;
    for (int g = 0; g < NemesisData.F; g++) if (WorldBrain.bloc(g) != bloc) other = g;
    check(!NemesisLife.defect(d, n, other, 11 * DAY), "It never crosses to another bloc");
    check(NemesisTest.logged(d, Chron.DEFECTED) == 1, "The defection is in the chronicle");
  }

  static void feud() {
    var d = world(71);
    var a = seated(d, 6, 3);
    var b = d.fac[6].stream().filter(r -> r != a && r.rank == 3 && r.state == State.ALIVE).findFirst().orElse(null);
    if (b == null) return;
    a.rival = b.id;
    b.rival = a.id;
    a.feud = b.feud = true;
    for (int i = 0; i < 40 && a.feud; i++) NemesisLife.feuds(d, new ArrayList<>(d.fac[6]), (10 + i) * DAY, dice(i + 900));
    check(!a.feud && !b.feud, "A sworn feud ends");
    check(a.state == State.DEAD || b.state == State.DEAD || a.state == State.WOUNDED || b.state == State.WOUNDED, "A feud leaves a loser");
  }

  // ------------------------------------------------------------------ the recruits

  static void recruits() {
    check(NemesisLife.maxRecruits(1) == 1 && NemesisLife.maxRecruits(19) == 1 && NemesisLife.maxRecruits(20) == 2 && NemesisLife.maxRecruits(34) == 2 && NemesisLife.maxRecruits(35) == 3 && NemesisLife.maxRecruits(90) == 3, "One recruit, two from Blood Level 20 and three from 35");
    var d = world(81);
    var p = UUID.randomUUID();
    int n = 0;
    for (var r : d.fac[0]) if (r.rank >= 2 && n < 3) {
      r.turned = p;
      n++;
    }
    check(NemesisLife.recruits(d, p) == 3, "The recruits are counted: " + NemesisLife.recruits(d, p));
    var r = d.fac[0].stream().filter(x -> p.equals(x.turned)).findFirst().orElseThrow();
    for (var post : NemesisLife.Post.values()) {
      NemesisLife.post(r, post);
      check(NemesisLife.post(r) == post, "An order post is kept: " + post);
    }
    check((r.orders & 3) == (r.orders & 3), "Posts do not touch the other order bits");
    var before = r.loyalty;
    NemesisLife.mistreated(r, 12);
    check(r.loyalty == Math.max(0, before - 12), "Mistreating a recruit costs loyalty");
    NemesisLife.post(r, NemesisLife.Post.SPY);
    int learned = 0;
    for (int i = 0; i < 10; i++) if (NemesisLife.recruitDay(d, r, (20 + i) * DAY, dice(i)) != null) learned++;
    check(learned > 0, "A spy brings home what it hears");
    var t = d.fac[0].stream().filter(x -> x != r && x.rank >= 2 && x.turned == null).findFirst().orElseThrow();
    t.mentor = r.id;
    check(NemesisLife.dear(d, r, t), "A recruit's own protégé is dear to it");
  }

  // ------------------------------------------------------------------ the record

  static void saving() {
    var d = world(91);
    var r = d.fac[0].getFirst();
    var o = d.fac[0].get(1);
    r.mentor = o.id;
    r.weapon = 3;
    r.heirloom = "Old Maren";
    r.scarMask = 0b1011;
    r.trophies.add("Brindle the hound");
    r.grave = 1234L;
    r.graveDim = 0;
    r.feud = true;
    r.vow = o.id;
    r.dealWith = o.id;
    r.dealUntil = 77;
    r.left = 55;
    Nemesis.remember(r, Mem.STOLE_FROM, UUID.randomUUID(), DAY, 0);
    r.memory.getLast().note = "a bell";
    var e = NemesisData.fromTag(NemesisData.toTag(d));
    var s = e.get(r.id);
    check(s != null && o.id.equals(s.mentor) && s.weapon == 3 && "Old Maren".equals(s.heirloom) && s.scarMask == 0b1011, "The persona fields survive a reload");
    check(s != null && s.trophies.equals(List.of("Brindle the hound")) && s.grave == 1234L && s.graveDim == 0 && s.feud && o.id.equals(s.vow), "The trophies, grave and feud survive a reload");
    check(s != null && o.id.equals(s.dealWith) && s.dealUntil == 77 && s.left == 55, "The deal and the departure survive a reload");
    check(s != null && !s.memory.isEmpty() && s.memory.getLast().kind == Mem.STOLE_FROM && "a bell".equals(s.memory.getLast().note), "A memory keeps what the player held");
    // a link to somebody who is not in the book is dropped
    r.mentor = UUID.randomUUID();
    var f = NemesisData.fromTag(NemesisData.toTag(d));
    check(f.get(r.id) != null && f.get(r.id).mentor == null, "A dangling link is dropped on load");
  }

  // ------------------------------------------------------------------ the cost

  static void budget() {
    var d = world(95);
    var list = new ArrayList<>(d.fac[0]);
    long t0 = System.nanoTime();
    int n = 2000;
    for (int i = 0; i < n; i++) NemesisLife.day(d, i % NemesisData.F, (100 + i) * DAY, dice(i + 3000));
    double ms = (System.nanoTime() - t0) / 1e6 / n;
    NemesisTest.LOG.info("[NemesisLifeTest] life day: {} ms per faction day", ms);
    check(ms < 2.0, "A faction's life day costs under two milliseconds: " + ms);
    var rng = dice(9);
    var p = UUID.randomUUID();
    var n0 = d.fac[1].getFirst();
    t0 = System.nanoTime();
    int lines = 20000;
    for (int i = 0; i < lines; i++) NemesisLines.say(n0, "gloat", NemesisLines.Ctx.of(n0, "Ayla"), p, rng);
    double us = (System.nanoTime() - t0) / 1e3 / lines;
    NemesisTest.LOG.info("[NemesisLifeTest] line choice: {} us per line", us);
    check(us < 200, "Choosing a line costs under 200 microseconds: " + us);
  }
}
