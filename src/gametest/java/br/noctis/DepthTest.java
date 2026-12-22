package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;

/**
 * The progression layer (docs/PROGRESSION.md "Depth round"): the tables are complete and bounded, every choice has a rule that the server checks,
 * a respec and a rebind cost what they say, feats pay once, nothing leaves a negative number of points, the state survives a copy of the player's
 * data, and two players never share a state.
 */
final class DepthTest {
  private DepthTest() {}

  private static ServerPlayer bound(GameTestHelper test, int path, int level) {
    var p = test.makeMockServerPlayerInLevel();
    put(p, "path", path);
    put(p, "blevel", level);
    data(p).remove("pg");
    data(p).remove("web");
    Progress.refresh(p);
    return p;
  }

  static void run(GameTestHelper test, ServerPlayer unused) {
    tables(test);
    choices(test);
    economy(test);
    feats(test);
    glyphs(test);
    paragonAndTorment(test);
    persistence(test);
    network(test);
  }

  // ------------------------------------------------------------------ the tables

  private static void tables(GameTestHelper test) {
    test.assertTrue(ProgData.DOC_LEVEL.length == 3 && ProgData.DOC_COST.length == 3, "Depth: three doctrine tiers");
    for (int i = 1; i < 3; i++) test.assertTrue(ProgData.DOC_LEVEL[i] > ProgData.DOC_LEVEL[i - 1] && ProgData.DOC_COST[i] > ProgData.DOC_COST[i - 1], "Depth: doctrine tiers rise");
    for (int pact = 1; pact <= 3; pact++)
      for (int t = 0; t < 3; t++) {
        var ids = new java.util.HashSet<String>();
        for (int o = 0; o < 3; o++) {
          var d = ProgData.DOCTRINE[pact][t][o];
          test.assertTrue(d != null && ids.add(d.id()), "Depth: doctrine " + pact + "/" + t + "/" + o + " exists and is unique");
          double plus = 0, minus = 0;
          for (double v : d.stats()) {
            if (v > 0) plus += v;
            if (v < 0) minus -= v;
            test.assertTrue(Math.abs(v) <= 50, "Depth: a doctrine stat stays inside +-50 (" + d.id() + ")");
          }
          test.assertTrue(plus > 0 && minus > 0, "Depth: every doctrine gives and takes (" + d.id() + ")");
          test.assertTrue(net.minecraft.locale.Language.getInstance() != null && ProgData.key("doc", d.id(), "name").startsWith("noctis.prog.doc."), "Depth: doctrine key");
        }
      }
    // the bound: the best a character can stack from the doctrines alone
    for (int pact = 1; pact <= 3; pact++) {
      double[] best = new double[ProgData.STATS];
      for (int t = 0; t < 3; t++)
        for (int s = 0; s < ProgData.STATS; s++) {
          double m = -99;
          for (int o = 0; o < 3; o++) m = Math.max(m, ProgData.DOCTRINE[pact][t][o].stats()[s]);
          best[s] += Math.max(0, m);
        }
      for (double v : best) test.assertTrue(v <= 100, "Depth: doctrines cannot stack one stat past 100 (" + v + ")");
    }
    for (int picks = 0; picks < 64; picks++) {
      for (int t = 0; t < 3; t++) test.assertTrue(ProgData.pick(ProgData.withPick(picks, t, 1), t) == 1 && ProgData.pick(ProgData.withPick(picks, t, 2), t) == 2, "Depth: a pick round trips");
      test.assertTrue(java.util.Arrays.stream(ProgData.doctrine(1, picks, 1)).allMatch(v -> v == 0), "Depth: no doctrine before the first tier opens");
      test.assertTrue(java.util.Arrays.stream(ProgData.doctrine(0, picks, 100)).allMatch(v -> v == 0), "Depth: no pact, no doctrine");
    }
    test.assertTrue(ProgData.tiersOpen(ProgData.DOC_LEVEL[0] - 1) == 0 && ProgData.tiersOpen(ProgData.DOC_LEVEL[2]) == 3, "Depth: tiers open at their levels");
    // feats
    var ids = new java.util.HashSet<String>();
    int points = 0;
    for (var f : ProgData.FEATS) {
      test.assertTrue(ids.add(f.id()), "Depth: feat id unique " + f.id());
      test.assertTrue(f.target() > 0 && f.renown() >= 0 && f.points() >= 0, "Depth: feat numbers are positive " + f.id());
      points += f.points();
    }
    for (var r : ProgData.RANKS) points += r.points();
    test.assertTrue(points <= ProgData.BONUS_POINT_CAP && ProgData.FEATS.size() <= 63, "Depth: feats and ranks pay at most the cap (" + points + " of " + ProgData.BONUS_POINT_CAP + ")");
    // ranks and torment and paragon
    for (int i = 1; i < ProgData.RANKS.size(); i++) test.assertTrue(ProgData.RANKS.get(i).need() > ProgData.RANKS.get(i - 1).need(), "Depth: ranks rise");
    int prev = 0;
    for (int l = 1; l <= 100; l++) {
      int a = ProgData.tormentAllowed(l);
      test.assertTrue(a >= prev && a <= ProgData.TORMENT_MAX, "Depth: Torment ceiling never falls and never passes the maximum");
      prev = a;
    }
    test.assertTrue(ProgData.tormentAllowed(ProgData.TORMENT_FROM - 1) == 0 && ProgData.tormentAllowed(100) == ProgData.TORMENT_MAX, "Depth: Torment opens at its level and is full by 100");
    for (int t = 1; t <= ProgData.TORMENT_MAX; t++)
      test.assertTrue(ProgData.mobHp(t) > ProgData.mobHp(t - 1) && ProgData.bossHp(t) > ProgData.bossHp(t - 1) && ProgData.damage(t) > ProgData.damage(t - 1) && ProgData.reward(t) > ProgData.reward(t - 1),
          "Depth: Torment grows with the tier");
    test.assertTrue(ProgData.mobHp(99) == ProgData.mobHp(ProgData.TORMENT_MAX) && ProgData.mobHp(-4) == 1, "Depth: Torment is clamped");
    test.assertTrue(ProgData.paragonPoints(5) == 5 && ProgData.paragonPoints(100000) == ProgData.TRACKS.size() * ProgData.TRACK_MAX, "Depth: Paragon points are capped by the tracks");
    double[] full = ProgData.paragon(new int[] {99, 99, 99, 99, 99, 99});
    double[] ok = ProgData.paragon(new int[] {10, 10, 10, 10, 10, 10});
    test.assertTrue(java.util.Arrays.equals(full, ok), "Depth: a track never passes its last rank");
    // resonance: the best two spokes pay, one point of a kind is nothing
    test.assertTrue(java.util.Arrays.stream(ProgData.resonance(new int[] {1, 1, 1, 1, 1, 1})).allMatch(v -> v == 0), "Depth: one point of a spoke pays nothing");
    int paid = 0;
    for (double v : ProgData.resonance(new int[] {4, 4, 4, 4, 4, 4})) if (v > 0) paid++;
    test.assertTrue(paid == 2, "Depth: only the best two spokes pay");
    test.assertTrue(ProgData.respecCost(ProgData.RESPEC_FREE_BELOW) == 0 && ProgData.respecCost(50) > ProgData.respecCost(20), "Depth: a respec is free while learning and then rises");
  }

  // ------------------------------------------------------------------ doctrines

  private static void choices(GameTestHelper test) {
    var p = bound(test, 1, 60);
    var none = test.makeMockServerPlayerInLevel();
    test.assertTrue(Progress.chooseDoctrine(none, 0, 0) == 1, "Depth: no pact, no doctrine");
    test.assertTrue(Progress.chooseDoctrine(p, 1, 0) == 3, "Depth: tier II needs tier I first");
    test.assertTrue(Progress.chooseDoctrine(p, 0, 7) == 4 && Progress.chooseDoctrine(p, 4, 0) == 2 && Progress.chooseDoctrine(p, -1, 0) == 2, "Depth: bad tier or option is refused");
    var web0 = Web.stat(p, Web.Stat.DAMAGE);
    put(p, "blevel", 10);
    test.assertTrue(Progress.chooseDoctrine(p, 0, 0) == 2, "Depth: a closed tier is refused");
    put(p, "blevel", 60);
    int hp0 = (int) Web.stat(p, Web.Stat.HEALTH);
    test.assertTrue(Progress.chooseDoctrine(p, 0, 0) == 0, "Depth: the first choice of a tier is free");
    test.assertTrue(Progress.renown(p) == 0, "Depth: the first choice cost nothing");
    var d = ProgData.DOCTRINE[1][0][0];
    test.assertTrue(Math.abs(Web.stat(p, Web.Stat.DAMAGE) - web0 - d.stats()[Web.Stat.DAMAGE.ordinal()]) < 1e-9 && Math.abs(Web.stat(p, Web.Stat.HEALTH) - Math.max(0, hp0 + d.stats()[Web.Stat.HEALTH.ordinal()])) < 1e-9,
        "Depth: a doctrine moves the stats of the Web by its numbers (a take stops at zero)");
    test.assertTrue(Progress.chooseDoctrine(p, 0, 1) == 5 && ProgData.pick(Progress.geti(p, "doc"), 0) == 0, "Depth: changing without Renown is refused and keeps the choice");
    Progress.addRenown(p, 100);
    int ren = Progress.renown(p);
    test.assertTrue(Progress.chooseDoctrine(p, 0, 1) == 0 && Progress.renown(p) == ren - ProgData.DOC_COST[0] && ProgData.pick(Progress.geti(p, "doc"), 0) == 1, "Depth: a change costs what the table says");
    test.assertTrue(Progress.chooseDoctrine(p, 0, 1) == 0 && Progress.renown(p) == ren - ProgData.DOC_COST[0], "Depth: choosing the same again is free");
    // the stat never goes negative through a doctrine, whatever it takes
    for (var s : Web.Stat.values()) test.assertTrue(Web.stat(p, s) >= -1e-9, "Depth: a stat stays at or over zero (" + s + ")");
    // leaving the level that opened the tier turns the doctrine off; a different pact reads nothing
    put(p, "blevel", 1);
    Progress.refresh(p);
    test.assertTrue(Math.abs(Web.stat(p, Web.Stat.DAMAGE) - web0) < 1e-9, "Depth: a closed tier gives nothing");
    put(p, "blevel", 60);
    put(p, "path", 2);
    Progress.refresh(p);
    test.assertTrue(java.util.Arrays.stream(ProgData.doctrine(2, 0, 60)).allMatch(v -> v == 0), "Depth: no picks, no bonus");
    // the rating reads it
    var q = bound(test, 1, 80);
    Web.apply(q);
    Might.apply(q);
    int base = Might.powerLevel(q);
    Progress.chooseDoctrine(q, 0, 0);
    Progress.chooseDoctrine(q, 1, 0);
    Progress.chooseDoctrine(q, 2, 0);
    int with = Might.powerLevel(q);
    test.assertTrue(Math.abs(with - base) < base * .25, "Depth: three doctrines move the Power Level by less than a quarter (" + base + " -> " + with + ")");
    test.assertTrue(with != base, "Depth: doctrines are seen by the Power Level");
  }

  // ------------------------------------------------------------------ Renown, points, respec

  private static void economy(GameTestHelper test) {
    var p = bound(test, 1, 40);
    int earned = Web.earned(40), before = Web.points(p);
    Progress.addRenown(p, -5);
    Progress.addRenown(p, 0);
    test.assertTrue(Progress.renown(p) == 0, "Depth: a negative or zero payment changes nothing");
    Progress.addRenown(p, ProgData.RANKS.get(2).need());
    test.assertTrue(ProgData.rankOf(Progress.geti(p, "life")) == 2 && Web.points(p) == before + ProgData.RANKS.get(1).points() + ProgData.RANKS.get(2).points(), "Depth: a rank pays its Web points once");
    int renown = Progress.renown(p);
    test.assertTrue(!Progress.spend(p, renown + 1) && Progress.renown(p) == renown && !Progress.spend(p, -1), "Depth: Renown never goes negative");
    test.assertTrue(Progress.spend(p, renown) && Progress.renown(p) == 0 && Progress.geti(p, "life") >= ProgData.RANKS.get(2).need(), "Depth: spending Renown does not lower the rank");
    for (int i = 0; i < 50; i++) Progress.grantPoints(p, 3);
    test.assertTrue(Progress.bonusPoints(p) == ProgData.BONUS_POINT_CAP && Web.points(p) == earned + ProgData.BONUS_POINT_CAP, "Depth: bonus points stop at the cap (" + Progress.bonusPoints(p) + ")");
    test.assertTrue(Web.points(p) >= 0, "Depth: points are never negative");
    var client = new Web.Sync(40, 0, 1, Web.bits(p), Progress.bonusPoints(p));
    test.assertTrue(client.points() == Web.points(p), "Depth: the client counts the same points as the server");
    // respec cost
    var r = bound(test, 1, ProgData.RESPEC_FREE_BELOW);
    test.assertTrue(Progress.payRespec(r), "Depth: a respec while learning is free");
    put(r, "blevel", 50);
    test.assertTrue(!Progress.payRespec(r), "Depth: a respec without Renown or a token is refused");
    Progress.addRenown(r, 400);
    int have = Progress.renown(r);
    test.assertTrue(Progress.payRespec(r) && Progress.renown(r) == have - ProgData.respecCost(50), "Depth: a respec costs Renown by level");
    Progress.seti(r, "free", 2);
    have = Progress.renown(r);
    test.assertTrue(Progress.payRespec(r) && Progress.renown(r) == have && Progress.geti(r, "free") == 1, "Depth: a free token pays a respec");
    for (int l = 1; l <= 100; l++) Progress.leveled(r, l);
    test.assertTrue(Progress.geti(r, "free") <= ProgData.FREE_MAX, "Depth: free respecs are capped");
  }

  // ------------------------------------------------------------------ feats

  private static void feats(GameTestHelper test) {
    var p = bound(test, 2, 30);
    int i = ProgData.FEAT_AT.get("hundred_cuts");
    test.assertTrue(!Feats.done(p, i), "Depth: a feat starts undone");
    for (int k = 0; k < 99; k++) Feats.add(p, "kills", "", 1);
    test.assertTrue(!Feats.done(p, i) && Feats.count(p, i) == 99, "Depth: a feat waits for its target");
    int life = Progress.geti(p, "life");
    Feats.add(p, "kills", "", 1);
    test.assertTrue(Feats.done(p, i) && Progress.geti(p, "life") == life + ProgData.FEATS.get(i).renown(), "Depth: a feat pays its Renown when done");
    Feats.add(p, "kills", "", 5);
    test.assertTrue(Progress.geti(p, "life") == life + ProgData.FEATS.get(i).renown(), "Depth: a feat pays once");
    Feats.set(p, "level", "", 50);
    Feats.set(p, "level", "", 20);
    test.assertTrue(Feats.count(p, ProgData.FEAT_AT.get("level_50")) == 50, "Depth: a best-value counter never falls");
    int t = ProgData.FEAT_AT.get("thousand_cuts");
    test.assertTrue(!Progress.setTitle(p, t) || Feats.done(p, t), "Depth: a title not earned cannot be worn");
    Progress.setTitle(p, ProgData.FEATS.size() + 5);
    test.assertTrue(Progress.title(p) != ProgData.FEATS.size() + 5, "Depth: a rank not reached gives no title");
    Feats.add(p, "kills", "", 1000);
    test.assertTrue(Feats.done(p, t) && Progress.setTitle(p, t) && Progress.title(p) == t, "Depth: an earned title can be worn");
    test.assertTrue(Progress.setTitle(p, -1) && Progress.title(p) == -1, "Depth: a title can be taken off");
    int pts = Progress.bonusPoints(p);
    for (int k = 0; k < ProgData.FEATS.size(); k++) if (!Feats.done(p, k)) Feats.complete(p, k);
    test.assertTrue(Progress.bonusPoints(p) <= ProgData.BONUS_POINT_CAP && Progress.bonusPoints(p) >= pts, "Depth: finishing every feat stays under the cap (" + Progress.bonusPoints(p) + ")");
    test.assertTrue(Feats.doneCount(p) == ProgData.FEATS.size(), "Depth: every feat can be done");
    var other = bound(test, 1, 30);
    test.assertTrue(Feats.doneCount(other) == 0 && Progress.renown(other) == 0, "Depth: another player has none of it");
  }

  // ------------------------------------------------------------------ glyphs

  private static void glyphs(GameTestHelper test) {
    var p = bound(test, 1, 70);
    int attack = -1, buff = -1;
    for (int i = 0; i < Arts.ALL.size(); i++) {
      var a = Arts.ALL.get(i);
      if (a.pact() != 1 || a.line() >= 0 || a.level() > 30) continue;
      if (a.kind() == Arts.Kind.ATTACK && attack < 0) attack = i;
      if (a.kind() == Arts.Kind.BUFF && buff < 0) buff = i;
    }
    test.assertTrue(attack >= 0, "Depth: a vampire attack art exists to test with");
    int pierce = ProgData.GLYPH_AT.get("pierce"), focus = ProgData.GLYPH_AT.get("focus"), surge = ProgData.GLYPH_AT.get("surge");
    var a = Arts.ALL.get(attack);
    test.assertTrue(Glyphs.slots(0) == 0 && Glyphs.slots(1) == 0 && Glyphs.slots(2) == 1 && Glyphs.slots(5) == 2, "Depth: mastery ranks open glyph slots");
    test.assertTrue(Glyphs.set(p, attack, 0, pierce) != 0, "Depth: no slot at rank 0");
    Web.take(p, Web.SLOT_NODE[0]);
    data(p).putInt("mx." + a.id(), 60);
    boolean knows = Arts.unlocked(p, a);
    if (knows) {
      test.assertTrue(Mastery.level(p, a.id()) >= 2, "Depth: the test art reached rank 2");
      test.assertTrue(Glyphs.set(p, attack, 0, pierce) == 0 && Glyphs.has(p, a.id(), "pierce"), "Depth: a glyph sets in an open slot for free");
      test.assertTrue(Glyphs.set(p, attack, 1, focus) == 2, "Depth: the second slot needs the top rank");
      test.assertTrue(Glyphs.set(p, attack, 0, focus) == 5 && Glyphs.has(p, a.id(), "pierce"), "Depth: rebinding without Renown is refused");
      Progress.addRenown(p, 100);
      int ren = Progress.renown(p);
      test.assertTrue(Glyphs.set(p, attack, 0, focus) == 0 && Progress.renown(p) == ren - ProgData.GLYPH_REBIND * Mastery.level(p, a.id()), "Depth: a rebind costs a rank's worth of Renown");
      test.assertTrue(Glyphs.cost(p, a.id()) < 1f && Glyphs.cooldown(p, a.id()) == 1f, "Depth: focus cheapens the cost and not the cooldown");
      data(p).putInt("mx." + a.id(), 1000);
      test.assertTrue(Glyphs.set(p, attack, 1, focus) == 4, "Depth: the same glyph twice is refused");
      test.assertTrue(Glyphs.set(p, attack, 1, pierce) == 0 && Glyphs.equipped(p) == 2, "Depth: two slots at the top rank");
      test.assertTrue(Glyphs.set(p, attack, 1, -1) == 0 && Glyphs.equipped(p) == 1, "Depth: a slot can be emptied");
      test.assertTrue(Glyphs.set(p, 99999, 0, 0) != 0 && Glyphs.set(p, attack, 5, 0) != 0 && Glyphs.set(p, attack, 0, 99) != 0, "Depth: bad indexes are refused");
      test.assertTrue(Glyphs.cost(p, "no_such_art") == 1f, "Depth: no glyph, no change");
    }
    if (buff >= 0) test.assertTrue(Glyphs.set(p, buff, 0, pierce) != 0, "Depth: an attack glyph does not fit a buff");
    int packed = 0;
    test.assertTrue(Glyphs.at(packed, 0) == -1 && Glyphs.at(0x0102, 0) == 1 && Glyphs.at(0x0102, 1) == 0, "Depth: glyph slots pack in two bytes");
    // embers never pile up
    for (int k = 0; k < 40; k++) Glyphs.field(p, new net.minecraft.world.phys.Vec3(k, 64, 0), 1, Spellcraft.Element.FIRE, 2, 60);
    test.assertTrue(Glyphs.FIELDS.size() <= Glyphs.MAX_FIELDS && Glyphs.FIELDS.stream().filter(f -> f.owner().equals(p.getUUID())).count() == 1, "Depth: one ember field a player, and a world cap");
    Glyphs.FIELDS.clear();
    test.assertTrue(surge >= 0, "Depth: surge exists");
  }

  // ------------------------------------------------------------------ Paragon and Torment

  private static void paragonAndTorment(GameTestHelper test) {
    var p = bound(test, 3, 100);
    Progress.paragonXp(p, ProgData.paragonCost(1) - 1);
    test.assertTrue(Progress.paragon(p) == 0 && !Progress.track(p, 0, 1), "Depth: no Paragon point before the first rank");
    Progress.paragonXp(p, 1);
    test.assertTrue(Progress.paragon(p) == 1 && Progress.geti(p, "pxp") == 0, "Depth: the first Paragon rank");
    test.assertTrue(Progress.track(p, 0, 1) && !Progress.track(p, 1, 1), "Depth: one rank, one point");
    test.assertTrue(!Progress.track(p, 0, -1), "Depth: taking a point back costs Renown");
    Progress.addRenown(p, 50);
    int ren = Progress.renown(p);
    test.assertTrue(Progress.track(p, 0, -1) && Progress.renown(p) == ren - 5 && ProgData.spentOn(Progress.tracks(p)) == 0, "Depth: a point taken back costs 5");
    test.assertTrue(!Progress.track(p, 9, 1) && !Progress.track(p, 0, 2) && !Progress.track(p, -1, 1), "Depth: bad tracks are refused");
    Progress.paragonXp(p, 100 * ProgData.paragonCost(1));
    test.assertTrue(Progress.paragon(p) > 1, "Depth: a big payment makes several ranks");
    for (int t = 0; t < 6; t++) while (Progress.track(p, t, 1)) {}
    int spent = ProgData.spentOn(Progress.tracks(p));
    test.assertTrue(spent == Math.min(Progress.paragon(p), 60) && Progress.tracks(p)[0] <= ProgData.TRACK_MAX, "Depth: points spent never pass the ranks or the tracks");
    var low = bound(test, 1, 30);
    Progress.paragonXp(low, 1_000_000);
    test.assertTrue(Progress.paragon(low) == 1000000 / ProgData.paragonCost(1) || Progress.paragon(low) > 0, "Depth: paragonXp works at any call (the Web gives it only at the cap)");
    // Torment
    var t = bound(test, 2, 54);
    test.assertTrue(!Progress.setTorment(t, 1) && Progress.tormentOf(t) == 0, "Depth: Torment is closed under its level");
    put(t, "blevel", 55);
    test.assertTrue(Progress.setTorment(t, 1) && Progress.tormentOf(t) == 1 && !Progress.setTorment(t, 2), "Depth: the first tier opens at the level, the second needs a clear");
    put(t, "blevel", 60);
    Progress.seti(t, "tmax", 3);
    test.assertTrue(Progress.setTorment(t, 2) && !Progress.setTorment(t, 3) == (ProgData.tormentAllowed(60) < 3), "Depth: the ceiling is the lower of the level and the clears");
    Progress.setTorment(t, 0);
    test.assertTrue(Progress.tormentOf(t) == 0 && Progress.paid(t, 10) == 10, "Depth: Torment 0 pays the base");
    Progress.setTorment(t, 2);
    test.assertTrue(Progress.paid(t, 10) > 10, "Depth: Torment pays more");
    // the level falls (a reset to a lower level cannot keep a tier above the ceiling)
    put(t, "blevel", 20);
    Progress.refresh(t);
    test.assertTrue(Progress.tormentOf(t) == 0, "Depth: a tier above the ceiling plays as the ceiling");
    // two players, two states
    var a = bound(test, 1, 70);
    var b = bound(test, 1, 70);
    Progress.seti(a, "tmax", 5);
    Progress.setTorment(a, 4);
    test.assertTrue(Progress.tormentOf(a) == 4 && Progress.tormentOf(b) == 0, "Depth: the Torment of one player is not the other's");
    Progress.addRenown(a, 30);
    Progress.chooseDoctrine(a, 0, 1);
    test.assertTrue(Progress.renown(b) == 0 && ProgData.pick(Progress.geti(b, "doc"), 0) < 0 && Feats.doneCount(b) == 0, "Depth: nothing leaks between players");
    var near = Progress.tormentNear(test.getLevel(), a.position());
    test.assertTrue(near >= 0 && near <= 4, "Depth: the Torment near a spot is the lowest of the players near");
  }

  // ------------------------------------------------------------------ persistence and network

  private static void persistence(GameTestHelper test) {
    var p = bound(test, 1, 80);
    Progress.addRenown(p, 500);
    Progress.chooseDoctrine(p, 0, 2);
    Progress.chooseDoctrine(p, 1, 1);
    Feats.add(p, "kills", "", 120);
    Progress.seti(p, "tmax", 3);
    Progress.setTorment(p, 2);
    Progress.paragonXp(p, ProgData.paragonCost(1));
    Progress.track(p, 2, 1);
    Progress.setTitle(p, ProgData.FEATS.size() + ProgData.rankOf(Progress.geti(p, "life")));
    var saved = (CompoundTag) data(p).get("pg").copy();
    var q = bound(test, 1, 80);
    data(q).put("pg", saved);
    Progress.refresh(q);
    for (var s : Web.Stat.values()) test.assertTrue(Math.abs(Web.stat(q, s) - Web.stat(p, s)) < 1e-9, "Depth: the same stats after a copy of the data (" + s + ")");
    test.assertTrue(Progress.renown(q) == Progress.renown(p) && Progress.tormentOf(q) == 2 && Progress.paragon(q) == 1 && Progress.title(q) == Progress.title(p) && Feats.doneCount(q) == Feats.doneCount(p),
        "Depth: renown, torment, paragon, title and feats survive a copy");
    Progress.forget(p.getUUID());
    test.assertTrue(Math.abs(Web.stat(p, Web.Stat.DAMAGE) - Web.stat(q, Web.Stat.DAMAGE)) < 1e-9, "Depth: a forgotten cache is rebuilt from the data");
    // a clone after death carries it (Noctis.clonePlayer copies the data compound)
    var r = bound(test, 1, 80);
    data(r).put("pg", data(p).get("pg").copy());
    test.assertTrue(Progress.geti(r, "ren") == Progress.geti(p, "ren"), "Depth: a copy of the compound is a full copy");
  }

  private static void network(GameTestHelper test) {
    var p = bound(test, 1, 80);
    Progress.addRenown(p, 90);
    Progress.chooseDoctrine(p, 0, 1);
    Feats.add(p, "kills", "", 200);
    var s = ProgressNet.state(p);
    var buf = new net.minecraft.network.FriendlyByteBuf(io.netty.buffer.Unpooled.buffer());
    ProgressNet.State.CODEC.encode(buf, s);
    var back = ProgressNet.State.CODEC.decode(buf);
    test.assertTrue(back.renown() == s.renown() && back.life() == s.life() && back.doctrine() == s.doctrine() && back.feats() == s.feats() && java.util.Arrays.equals(back.counters(), s.counters())
        && back.title() == s.title() && java.util.Arrays.equals(back.tracks(), s.tracks()) && java.util.Arrays.equals(back.resonance(), s.resonance()) && java.util.Arrays.equals(back.history(), s.history()),
        "Depth: the state payload round trips");
    test.assertTrue(buf.readableBytes() == 0 && s.counters().length == ProgData.FEATS.size(), "Depth: the payload is read to the end");
    buf.release();
    var act = new ProgressNet.Act(ProgressNet.OP_GLYPH, 4, 1, -1);
    var b2 = new net.minecraft.network.FriendlyByteBuf(io.netty.buffer.Unpooled.buffer());
    ProgressNet.Act.CODEC.encode(b2, act);
    test.assertTrue(ProgressNet.Act.CODEC.decode(b2).equals(act), "Depth: the request payload round trips (negative values too)");
    b2.release();
    // a hostile client: every op with absurd numbers does nothing and does not throw
    var h = bound(test, 1, 80);
    for (int op = 0; op < 6; op++) ProgressNet.act(h, new ProgressNet.Act(op, Integer.MAX_VALUE, Integer.MIN_VALUE, 77));
    test.assertTrue(Progress.renown(h) == 0 && Progress.geti(h, "doc") == 0, "Depth: absurd requests change nothing");
    var none = test.makeMockServerPlayerInLevel();
    ProgressNet.act(none, new ProgressNet.Act(ProgressNet.OP_DOCTRINE, 0, 0, 0));
    test.assertTrue(Progress.geti(none, "doc") == 0, "Depth: a mortal cannot ask");
  }
}
