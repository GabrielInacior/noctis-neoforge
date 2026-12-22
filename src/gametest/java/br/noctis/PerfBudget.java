package br.noctis;

import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;

/**
 * The cost budgets of docs/PERFORMANCE.md that can be enforced without a live crowd: the Nemesis book, the world brain and the repeated payloads.
 * The thresholds are about 40 times what a quiet machine measures, so only a real regression (a scan that became quadratic, a payload sent again every
 * tick) breaks them; the live percentiles are checked by tools/perf_report.py budget.
 */
final class PerfBudget {
  private PerfBudget() {}

  static void run(GameTestHelper test, ServerPlayer p) {
    // a full Nemesis book: 9 factions at the cap, 20 days
    Nemesis.capOverride = 40;
    try {
      var d = new NemesisData();
      var rng = new java.util.Random(4);
      long day = 100, now = day * Nemesis.DAY + Nemesis.slot(8) + 5;
      for (int f = 0; f < 9; f++) Nemesis.dailyTick(d, f, day, now);
      for (int f = 0; f < 9; f++) for (int g = 0; g < 60; g++) if (Nemesis.create(d, f, 1 + g % Nemesis.MAX_RANK, now, rng) == null) break;
      long worst = 0, total = 0;
      int n = 0;
      for (int dd = 1; dd <= 20; dd++)
        for (int f = 0; f < 9; f++) {
          long t0 = System.nanoTime();
          Nemesis.dailyTick(d, f, day + dd, now + dd * Nemesis.DAY);
          long dt = System.nanoTime() - t0;
          worst = Math.max(worst, dt);
          total += dt;
          n++;
        }
      test.assertTrue(d.byId.size() >= 300, "Perf budget: the Nemesis book holds a full roster (" + d.byId.size() + ")");
      test.assertTrue(worst < 400_000_000L, "Perf budget: one Nemesis daily tick of a full book stays under 400 ms (" + worst / 1_000_000 + " ms)");
      test.assertTrue(total / n < 40_000_000L, "Perf budget: the Nemesis daily tick averages under 40 ms (" + total / n / 1000 + " us)");
      long t0 = System.nanoTime();
      for (int i = 0; i < 2000; i++) Nemesis.check(d, now + 30L * Nemesis.DAY + i);
      test.assertTrue((System.nanoTime() - t0) / 2000 < 400_000L, "Perf budget: the per-tick Nemesis check averages under 0.4 ms");
      // the depth round: the graph of a full book, the part of it a player may see, and a recall built from a memory
      var everyone = new java.util.ArrayList<NemesisData.Rec>();
      for (var l : d.fac) everyone.addAll(l);
      var me = java.util.UUID.nameUUIDFromBytes("perf".getBytes());
      for (var r : everyone) {
        Nemesis.know(r, me, 3);
        Nemesis.remember(r, NemesisData.Mem.KILLED_YOU, me, now, 0);
      }
      t0 = System.nanoTime();
      int edges = 0;
      for (int i = 0; i < 20; i++) edges = NemesisBonds.edges(d, everyone).size();
      long edgeNs = (System.nanoTime() - t0) / 20;
      test.assertTrue(edgeNs < 40_000_000L, "Perf budget: the graph of a full book is read in under 40 ms (" + edgeNs / 1000 + " us, " + edges + " edges, " + everyone.size() + " persons)");
      var links = new java.util.ArrayList<NemesisNet.Link>();
      var outer = new java.util.ArrayList<NemesisNet.Outer>();
      var pageCards = new java.util.ArrayList<java.util.List<NemesisNet.Card>>();
      for (int f = 0; f < 9; f++) {
        var cards = new java.util.ArrayList<NemesisNet.Card>();
        for (var r : d.fac[f]) cards.add(NemesisNet.card(d, r, me, now, 0));
        pageCards.add(cards);
      }
      // the plate over a head is built from the lite card, every ten ticks for every player near a Nemesis: it must say the same as the full card, for less
      boolean same = true;
      for (var r : everyone) {
        var full = NemesisNet.card(d, r, me, now, 0);
        var lite = NemesisNet.card(d, r, me, now, 0, true);
        same &= full.name().getString().equals(lite.name().getString()) && full.rankName().getString().equals(lite.rankName().getString()) && full.epithet().getString().equals(lite.epithet().getString())
            && full.knowledge() == lite.knowledge() && full.mine() == lite.mine() && full.hidden() == lite.hidden() && full.traits().size() == lite.traits().size() && full.rank() == lite.rank();
      }
      long fullNs = PerfTest.medianNs(9, () -> { for (var r : everyone) NemesisNet.card(d, r, me, now, 0); });
      long liteNs = PerfTest.medianNs(9, () -> { for (var r : everyone) NemesisNet.card(d, r, me, now, 0, true); });
      test.assertTrue(same, "Perf budget: the lite card says what a plate shows, as the full card does");
      test.assertTrue(liteNs < fullNs, "Perf budget: the lite card costs less than the full card (" + liteNs / 1000 + " us against " + fullNs / 1000 + " us for " + everyone.size() + " cards)");
      NemesisTest.LOG.info("[PerfBudget] cards: full {} us, lite {} us for {} cards", fullNs / 1000, liteNs / 1000, everyone.size());
      t0 = System.nanoTime();
      for (int f = 0; f < 9; f++) {
        // the page of one clan: the edges that touch it, cut to what the player knows
        links.clear();
        outer.clear();
        NemesisNet.bonds(d, me, new java.util.ArrayList<>(d.fac[f]), pageCards.get(f), links, outer);
      }
      long pageNs = (System.nanoTime() - t0) / 9;
      test.assertTrue(pageNs < 40_000_000L, "Perf budget: the edges of a clan's page are built in under 40 ms (" + pageNs / 1000 + " us, " + links.size() + " links)");
      var one = everyone.get(0);
      t0 = System.nanoTime();
      var said = 0;
      var why = one.memory.size() + " memories, " + one.state + ", rank " + one.rank + ", grammar " + NemesisRecall.keys().size();
      for (int i = 0; i < 2000; i++) if (NemesisRecall.compose(d, one, me, "Ayla", now + i * 100L, null, new java.util.Random(i)) != null) said++;
      long recallNs = (System.nanoTime() - t0) / 2000;
      test.assertTrue(said > 1000 && recallNs < 400_000L, "Perf budget: a recall is composed in under 0.4 ms (" + recallNs / 1000 + " us, " + said + " of 2000 composed; " + why + ")");
      // saving: the book is written to NBT on every save of the world, so its time and its size are budgets too (the median of seven writes, not one sample)
      long encodeNs = PerfTest.medianNs(7, () -> NemesisData.toTag(d));
      long saved = PerfTest.nbtBytes(NemesisData.toTag(d));
      test.assertTrue(encodeNs < 100_000_000L, "Perf budget: writing a full Nemesis book takes under 100 ms (median of seven: " + encodeNs / 1000 + " us)");
      test.assertTrue(saved < 400_000L, "Perf budget: a full Nemesis book saves in under 400 KB (" + saved + " bytes)");
      NemesisTest.LOG.info("[PerfBudget] save: Nemesis book {} us, {} bytes", encodeNs / 1000, saved);
      NemesisTest.LOG.info("[PerfBudget] depth: graph {} us ({} edges), clan page edges {} us, recall {} us", edgeNs / 1000, edges, pageNs / 1000, recallNs / 1000);
    } finally {
      Nemesis.capOverride = null;
    }
    // the world brain at its cap: 512 settlements, two days of cycles, headless
    var b = new WorldBrain();
    var rng = new java.util.Random(3);
    var sites = new java.util.ArrayList<>(WorldBrain.SITES.keySet());
    java.util.Collections.sort(sites);
    for (int i = 0; b.settlements.size() < WorldBrain.MAX_SETTLEMENTS && i < 20000; i++) {
      var site = sites.get(rng.nextInt(sites.size()));
      var info = WorldBrain.SITES.get(site);
      b.settle(info.faction(), Sim.OVERWORLD, site, rng.nextInt(8000) - 4000, 64, rng.nextInt(8000) - 4000, 20 + info.tier() * 12, info.tier(), 0);
    }
    var r = Realm.fresh(0xC0FFEEL);
    b.realm(r);
    long worstCycle = 0, all = System.nanoTime();
    long ticks = 2L * Realm.DAY;
    for (long t = 1; t <= ticks; t++) {
      long c0 = System.nanoTime();
      if (t % WorldBrain.INFLUENCE == WorldBrain.INFLUENCE_AT) b.influenceCycle(t);
      if (t % WorldBrain.SLOW == WorldBrain.SLOW_AT) b.slowCycle(t);
      if (t % WorldBrain.RELATIONS == WorldBrain.RELATIONS_AT) b.relationsCycle(t);
      r.step(null, b, t);
      worstCycle = Math.max(worstCycle, System.nanoTime() - c0);
    }
    all = System.nanoTime() - all;
    test.assertTrue(b.settlements.size() > 300, "Perf budget: the brain holds hundreds of settlements (" + b.settlements.size() + ")");
    test.assertTrue(worstCycle < 400_000_000L, "Perf budget: no brain or realm cycle at 512 settlements takes 400 ms (" + worstCycle / 1_000_000 + " ms)");
    test.assertTrue(all / ticks < 400_000L, "Perf budget: the brain averages under 0.4 ms per tick at 512 settlements (" + all / ticks + " ns)");
    // the progression layer: the cached bonus vector is read on every stat lookup, and recomputed once a second per player
    var q = test.makeMockServerPlayerInLevel();
    Noctis.put(q, "path", 1);
    Noctis.put(q, "blevel", 90);
    Progress.chooseDoctrine(q, 0, 0);
    long t2 = System.nanoTime();
    double sum = 0;
    for (int i = 0; i < 200_000; i++) sum += Progress.bonus(q, Web.Stat.values()[i % Web.Stat.values().length]);
    long read = (System.nanoTime() - t2) / 200_000;
    t2 = System.nanoTime();
    for (int i = 0; i < 20_000; i++) Progress.refresh(q);
    long refresh = (System.nanoTime() - t2) / 20_000;
    test.assertTrue(read < 5_000 && sum == sum, "Perf budget: reading the progression bonus costs under 5 us (" + read + " ns)");
    test.assertTrue(refresh < 400_000, "Perf budget: recomputing the progression bonus (doctrines, Paragon, resonance) costs under 0.4 ms (" + refresh / 1000 + " us)");
    long t3 = System.nanoTime();
    for (int i = 0; i < 20_000; i++) ProgressNet.state(q);
    test.assertTrue((System.nanoTime() - t3) / 20_000 < 400_000, "Perf budget: building the Path payload costs under 0.4 ms");
    Progress.forget(q.getUUID());
    // a repeated payload is not sent again until it changes or its refresh comes
    p.tickCount = 5000;
    var same = new Ledger(-3, 1, 0, 0, 0, 0, 0, 0L, 0);
    boolean first = Ledger.news(Ledger.HUD, p, same), again = Ledger.news(Ledger.HUD, p, same);
    p.tickCount += Ledger.REFRESH;
    boolean refreshed = Ledger.news(Ledger.HUD, p, same);
    boolean changed = Ledger.news(Ledger.HUD, p, new Ledger(-3, 1, 0, 0, 7, 0, 0, 0L, 0));
    test.assertTrue(first && !again && refreshed && changed, "Perf budget: an unchanged HUD update is held back until it changes or the refresh comes");
    Ledger.HUD.remove(p.getUUID());
    DialogueScripts.preload();
    test.assertTrue(DialogueScripts.scripts().size() > 300, "Perf budget: the dialogue scripts load (" + DialogueScripts.scripts().size() + ")");
    // the story tables the preload thread builds: after it, the first Story step of a player reads them instead of building them (it cost 2.7 to 5 ms in the live profile)
    Story.load();
    long storyNs = PerfTest.medianNs(7, Story::delivered);
    test.assertTrue(Story.delivered().size() > 30 && storyNs < 1_000_000L, "Perf budget: the delivered story scenes are a list that is built once (" + Story.delivered().size() + " scenes, " + storyNs / 1000 + " us to read)");
    // the client draws hundreds of texts a frame through T.s: it keeps what it derives from the English text, and still answers the same
    test.assertTrue(T.s("%s of %s", 3, "x").equals("3 of x") && T.s("%s of %s", 4, "y").equals("4 of y"), "Perf budget: T.s with arguments formats every call afresh");
    test.assertTrue(T.s("40% damage").equals("40% damage") && T.s("§7Quiet.").equals("§7Quiet.") && T.s("Quiet.").equals("Quiet."), "Perf budget: T.s keeps a bare percent sign and the leading colour code");
    test.assertTrue(T.format("%2$s %1$s", "a", "b").equals("b a") && T.format("%5d and %% and %s", "z").equals("%5d and % and z"), "Perf budget: the formatter reads %n$s and %% and leaves %5d as typed");
    test.assertTrue(T.key("Blood Level %s").equals(T.key("Blood Level %s")) && T.key("Blood Level %s").startsWith("noctis.t.blood_level_s."), "Perf budget: the key of an English text is stable (" + T.key("Blood Level %s") + ")");
    long t1 = System.nanoTime();
    int len = 0;
    for (int i = 0; i < 200_000; i++) len += T.s("Drag  •  Scroll zoom  •  F fit  •  R centre  •  S filter  •  B build  •  N next up").length() + T.s("%s points", i & 7).length();
    long per = (System.nanoTime() - t1) / 400_000;
    test.assertTrue(len > 0 && per < 20_000, "Perf budget: a repeated T.s costs well under 20 us (" + per + " ns)");
  }
}
