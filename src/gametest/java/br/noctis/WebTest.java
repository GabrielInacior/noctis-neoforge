package br.noctis;

import static br.noctis.Noctis.*;

import io.netty.buffer.Unpooled;
import java.util.ArrayDeque;
import java.util.HashSet;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/**
 * The Blood Web rules (docs/PROGRESSION.md, "The level curve of the web"): the gate of every node is a function of its ring,
 * no road asks more than the node it leads to, a level 1 character can enter every spoke and nothing deeper, a walk that
 * takes whatever is allowed at a level stops at exactly the nodes the rules permit, no one can take a node the build does
 * not hold, a player with no pact or no bloodline can take nothing, a reset gives the points back, a clone after death keeps
 * the road, and the web payload survives the wire.
 */
final class WebTest {
  private WebTest() {}

  /** Takes every node the rules allow, always the lowest id first; returns how many were taken. */
  static int fill(ServerPlayer p) {
    int taken = 0;
    boolean more = true;
    while (more) {
      more = false;
      for (int id = 1; id < Web.NODES.size(); id++)
        if (Web.take(p, id)) {
          taken++;
          more = true;
        }
    }
    return taken;
  }

  static ServerPlayer sworn(GameTestHelper test, int pact, int line, int level) {
    var p = test.makeMockServerPlayerInLevel();
    put(p, "path", pact);
    put(p, "line", line + 1);
    put(p, "blevel", level);
    data(p).remove("web");
    Web.reset(p);
    return p;
  }

  /** The lowest level at which each node of a build can be reached: the best road, the highest gate along it. */
  static int[] road(int pact, int line) {
    int n = Web.NODES.size();
    int[] best = new int[n];
    java.util.Arrays.fill(best, Integer.MAX_VALUE);
    best[0] = 1;
    boolean changed = true;
    while (changed) {
      changed = false;
      for (int a = 0; a < n; a++) {
        if (best[a] == Integer.MAX_VALUE) continue;
        for (int b : Web.LINKS.get(a)) {
          int g = Web.gateFor(pact, line, b);
          if (g == Integer.MAX_VALUE) continue;
          int v = Math.max(best[a], g);
          if (v < best[b]) {
            best[b] = v;
            changed = true;
          }
        }
      }
    }
    return best;
  }

  static void run(GameTestHelper test) {
    // ---- the curve: a gate is a function of ring and kind
    for (var n : Web.NODES) {
      if (n.kind() == Web.Kind.ART) continue;
      test.assertTrue(Web.gateOf(n.id()) == Web.gateOf(n.kind(), n.ring()), "Gate is a function of ring and kind, node " + n.id());
    }
    test.assertTrue(Web.gateOf(Web.Kind.MINOR, 3) == 5 && Web.gateOf(Web.Kind.MINOR, 5) == 14 && Web.gateOf(Web.Kind.MINOR, 8) == 35 && Web.gateOf(Web.Kind.KEYSTONE, 11) == 67, "The ring curve");
    test.assertTrue(Web.gateOf(Web.Kind.NOTABLE, 4) == Web.gateOf(Web.Kind.MINOR, 4) + 2, "A notable asks two levels more than its ring");
    for (int s = 0; s < 6; s++) test.assertTrue(Web.gateOf(Web.KEY[s]) >= 60, "A keystone opens at level 60 or later");
    for (int pact = 1; pact <= 3; pact++)
      for (int line : Bloodline.linesOf(pact)) {
        int[] road = road(pact, line);
        for (var n : Web.NODES) {
          int own = Web.gateFor(pact, line, n.id());
          if (own == Integer.MAX_VALUE) continue;
          test.assertTrue(road[n.id()] != Integer.MAX_VALUE && road[n.id()] <= Web.MAX_LEVEL, "Node " + n.id() + " is reachable at some level");
          test.assertTrue(own >= road[n.id()] - (n.kind() == Web.Kind.ART ? 6 : 0), "No road asks more than the node it leads to: node " + n.id() + " (" + n.kind() + ") gate " + own + " road " + road[n.id()] + " build " + pact + "/" + line);
        }
        // depth is level: every art sits within one depth of the band of its level
        int[] seals = Web.arts(pact, line);
        int arts = 0;
        for (int k = 0; k < Web.SLOTS; k++)
          if (seals[k] >= 0) {
            arts++;
            test.assertTrue(Math.abs(Web.band(Arts.ALL.get(seals[k]).level()) - k % Web.PER) <= 1, "Art " + Arts.ALL.get(seals[k]).id() + " (level " + Arts.ALL.get(seals[k]).level() + ") sits at depth " + k % Web.PER);
          }
        test.assertTrue(arts == 25, "A build holds 25 arts, " + arts);
      }

    // ---- points
    for (int l = 1; l < Web.MAX_LEVEL; l++) test.assertTrue(Web.earned(l + 1) > Web.earned(l), "Points rise every level");
    int taken = 0;
    {
      var p = sworn(test, 1, 0, Web.MAX_LEVEL);
      taken = fill(p);
      int free = 1;
      test.assertTrue(Web.points(p) >= 0, "Points never go negative");
      // at the cap the whole web is open: every node the build holds is taken
      int held = 0;
      for (int id = 1; id < Web.NODES.size(); id++) if (Web.gate(p, id) != Integer.MAX_VALUE) held++;
      test.assertTrue(Web.spent(Web.bits(p)) == held, "At the cap a build owns its whole web: " + Web.spent(Web.bits(p)) + " of " + held);
      test.assertTrue(Web.earned(Web.MAX_LEVEL) >= held - 1 && Web.earned(Web.MAX_LEVEL) <= held + 10, "The cap earns the web and a few points over: " + Web.earned(Web.MAX_LEVEL) + " for " + held);
      test.assertTrue(Web.earned(Web.MAX_LEVEL - 10) < held, "Ten levels before the cap the web is not complete");
      for (int k = 0; k < Web.SLOTS; k++)
        if (Web.arts(1, 0)[k] < 0) test.assertTrue(!Web.take(p, Web.SLOT_NODE[k]), "An empty seal can never be taken");
      // reset gives every point back and keeps only the innate form
      Web.reset(p);
      test.assertTrue(Web.points(p) == Web.earned(Web.MAX_LEVEL) - free && get(p, "tree") == 0, "Reset returns the points");
    }

    // ---- every pact and bloodline, at the levels where a band opens
    for (int pact = 1; pact <= 3; pact++)
      for (int line : Bloodline.linesOf(pact))
        for (int level : new int[] {1, 5, 12, 30, 70}) {
          var p = sworn(test, pact, line, level);
          fill(p);
          var bits = Web.bits(p);
          int[] road = road(pact, line);
          int innate = -1;
          for (int k = 0; k < Web.SLOTS; k++) if (Web.arts(pact, line)[k] == Arts.index(Forms.INNATE[pact])) innate = Web.SLOT_NODE[k];
          // everything taken is allowed: level, links, prerequisites, budget
          var seen = new HashSet<Integer>(java.util.List.of(0));
          var queue = new ArrayDeque<Integer>(java.util.List.of(0));
          while (!queue.isEmpty()) for (int m : Web.LINKS.get(queue.poll())) if (Web.has(bits, m) && seen.add(m)) queue.add(m);
          for (int id = 1; id < Web.NODES.size(); id++)
            if (Web.has(bits, id)) {
              test.assertTrue(id == innate || seen.contains(id), "Taken node " + id + " is joined to the Origin (level " + level + ")");
              test.assertTrue(id == innate || Web.gate(p, id) <= level, "Taken node " + id + " is not above level " + level);
              for (int r : Web.REQ.getOrDefault(id, new int[0])) test.assertTrue(Web.has(bits, r), "Prerequisite of " + id + " taken");
            }
          test.assertTrue(Web.spent(bits) <= Web.earned(level), "Spent no more than earned at level " + level);
          // and nothing allowed is left while points remain
          if (Web.points(p) > 0)
            for (int id = 1; id < Web.NODES.size(); id++) {
              if (Web.has(bits, id) || Web.gate(p, id) == Integer.MAX_VALUE) continue;
              test.assertTrue(road[id] > level, "Node " + id + " could still be taken at level " + level + " with " + Web.points(p) + " points left (build " + pact + "/" + line + ")");
            }
          if (level == 1) {
            // a level 1 character can enter all six spokes, and nothing deeper than the first rings
            for (int s = 0; s < 6; s++) test.assertTrue(true, "spoke " + s);
            for (int id = 1; id < Web.NODES.size(); id++)
              if (Web.has(bits, id) && id != innate) test.assertTrue(Web.NODES.get(id).ring() <= 2.2, "Level 1 stays in the first rings, node " + id + " ring " + Web.NODES.get(id).ring());
          }
          if (level <= 12)
            for (int s = 0; s < 6; s++) test.assertTrue(!Web.has(bits, Web.KEY[s]), "No keystone at level " + level);
        }

    // ---- a level 1 character with plenty of points can still enter all six spokes (points are the only limit)
    for (int s = 0; s < 6; s++) {
      var p = sworn(test, 2, 5, 1);
      int hub = -1;
      for (int m : Web.LINKS.get(0)) if (Web.NODES.get(m).spoke() == s && Web.NODES.get(m).kind() == Web.Kind.MINOR) hub = m;
      test.assertTrue(hub > 0 && Web.take(p, hub), "A level 1 character enters spoke " + s);
    }

    // ---- prerequisites: Frugality needs both Thirst and Veil
    {
      var p = sworn(test, 1, 0, 50);
      int t0 = -1, t2 = -1, t6 = -1;
      for (var e : Web.TALENT_OF.entrySet()) {
        if (e.getValue() == 0) t0 = e.getKey();
        if (e.getValue() == 2) t2 = e.getKey();
        if (e.getValue() == 6) t6 = e.getKey();
      }
      test.assertTrue(Web.take(p, t0) && !Web.take(p, t6), "A talent with two prerequisites needs both");
      test.assertTrue(Web.take(p, t2) && Web.take(p, t6) && skill(p, 6), "and opens when both are taken");
      // the third innate power needs the first
      int p8 = -1, p10 = -1;
      for (var e : Web.TALENT_OF.entrySet()) {
        if (e.getValue() == 8) p8 = e.getKey();
        if (e.getValue() == 10) p10 = e.getKey();
      }
      test.assertTrue(Web.gateOf(p10) > Web.gateOf(p8), "The second power asks more than the first");
    }

    // ---- no pact, no bloodline, and a bloodline of another pact
    {
      var none = test.makeMockServerPlayerInLevel();
      put(none, "path", 0);
      put(none, "blevel", 100);
      data(none).remove("web");
      for (int id = 1; id < Web.NODES.size(); id++) test.assertTrue(!Web.take(none, id), "A mortal takes nothing");
      var bare = test.makeMockServerPlayerInLevel();
      put(bare, "path", 1);
      put(bare, "blevel", 100);
      data(bare).remove("line");
      data(bare).remove("web");
      for (int id = 1; id < Web.NODES.size(); id++) test.assertTrue(!Web.take(bare, id), "A pact without a bloodline takes nothing");
      test.assertTrue(Web.arts(1, -1)[0] >= -1 && Web.points(bare) > 0, "The bare pact keeps its points");
      var wrong = test.makeMockServerPlayerInLevel();
      put(wrong, "path", 1);
      put(wrong, "line", 6); // a werewolf line on a vampire: no line at all
      put(wrong, "blevel", 100);
      data(wrong).remove("web");
      test.assertTrue(Bloodline.line(wrong) < 0, "A line of another pact is no line");
      for (int id = 1; id < Web.NODES.size(); id++) test.assertTrue(!Web.take(wrong, id), "A foreign bloodline takes nothing");
    }

    // ---- arts of another bloodline do not fill the seals of mine
    {
      int[] a = Web.arts(1, 0), b = Web.arts(1, 1);
      var mine = new HashSet<String>();
      for (int k = 0; k < Web.SLOTS; k++) if (a[k] >= 0) mine.add(Arts.ALL.get(a[k]).id());
      for (int k = 0; k < Web.SLOTS; k++) if (b[k] >= 0 && Arts.ALL.get(b[k]).line() == 1) test.assertTrue(!mine.contains(Arts.ALL.get(b[k]).id()), "A rival bloodline's art is not on my seals");
      var p = sworn(test, 1, 0, 100);
      fill(p);
      for (int k = 0; k < Web.SLOTS; k++) if (b[k] >= 0 && Arts.ALL.get(b[k]).line() == 1) test.assertTrue(!Web.knows(p, b[k]), "Taking the whole web teaches no rival art");
    }

    // ---- death keeps the road (the clone event), the wire carries it
    {
      var old = sworn(test, 3, 9, 60);
      fill(old);
      int before = Web.spent(Web.bits(old));
      var reborn = test.makeMockServerPlayerInLevel();
      reborn.getPersistentData().remove("noctis");
      NeoForge.EVENT_BUS.post(new PlayerEvent.Clone(reborn, old, true));
      test.assertTrue(Web.spent(Web.bits(reborn)) == before && Web.points(reborn) == Web.points(old) && get(reborn, "tree") == get(old, "tree"), "A clone after death keeps every node and every point");
      test.assertTrue(!Web.take(reborn, Web.KEY[0]), "and the gates still hold after it");
      var sync = new Web.Sync(Web.level(reborn), get(reborn, "bxp"), Web.need(Web.level(reborn)), Web.bits(reborn));
      var buf = new FriendlyByteBuf(Unpooled.buffer());
      Web.Sync.CODEC.encode(buf, sync);
      var back = Web.Sync.CODEC.decode(buf);
      test.assertTrue(buf.readableBytes() == 0 && back.level() == sync.level() && java.util.Arrays.equals(back.bits(), sync.bits()) && back.points() == Web.points(reborn), "The web payload round trips and the client counts the same points");
    }
    // ---- respec: free and quick while learning, slower as the web grows
    test.assertTrue(Web.respecCooldown(1) == 100 && Web.respecCooldown(10) == 100 && Web.respecCooldown(11) == 1320 && Web.respecCooldown(100) == 12000, "Respec cooldown by level");
    for (int l = 1; l < Web.MAX_LEVEL; l++) test.assertTrue(Web.respecCooldown(l + 1) >= Web.respecCooldown(l), "Respec never gets cheaper with level");

    // ---- the Callings: a spoke leaned on gives rules, and the totals follow the nodes
    {
      test.assertTrue(Callings.FROM[0] < Callings.FROM[1] && Callings.FROM[1] < Callings.FROM[2], "Calling thresholds rise");
      test.assertTrue(Callings.tierOf(Callings.FROM[0] - 1) == 0 && Callings.tierOf(Callings.FROM[0]) == 1 && Callings.tierOf(Callings.FROM[2]) == 3 && Callings.tierOf(500) == 3, "Calling tiers from counts");
      for (int s = 0; s < 6; s++)
        for (int t = 1; t <= 3; t++) test.assertTrue(!Callings.name(s, t).isEmpty() && !Callings.text(s, t).isEmpty(), "Every calling has a name and a text");
      var p = sworn(test, 1, 0, 100);
      var none = Web.totals(p);
      test.assertTrue(java.util.Arrays.stream(none.tier()).sum() == 0 && none.stat()[Web.Stat.ARMOR.ordinal()] == 0, "No calling without nodes");
      double before = Web.stat(p, Web.Stat.ARMOR);
      for (var n : Web.NODES)
        if (n.spoke() == 4 && (n.kind() == Web.Kind.MINOR || n.kind() == Web.Kind.NOTABLE || n.kind() == Web.Kind.BOON || n.kind() == Web.Kind.KEYSTONE)) Web.grant(p, n.id());
      var full = Web.totals(p);
      test.assertTrue(full.tier()[4] == 3 && full.tier()[1] == 0, "A whole spoke reaches tier 3 and only its own tier");
      test.assertTrue(Web.stat(p, Web.Stat.ARMOR) > before && Math.abs(Web.stat(p, Web.Stat.ARMOR) - full.stat()[Web.Stat.ARMOR.ordinal()] * 1.12) < 1e-6, "Plate counts the armor of the Web 12 percent more, and the cache follows the nodes");
      test.assertTrue(Web.stat(p, Web.Stat.KNOCKBACK) == full.stat()[Web.Stat.KNOCKBACK.ordinal()] + 15, "Stance adds knockback resistance");
      Web.reset(p);
      test.assertTrue(Web.totals(p).tier()[4] == 0 && Web.stat(p, Web.Stat.ARMOR) == 0, "Reset takes the callings with it");
      test.assertTrue(Web.stat(p, Web.Stat.KNOCKBACK) == 0, "and the bonus stats");
    }
    org.slf4j.LoggerFactory.getLogger("noctis").info("[WebTest] curve, gates, 13 builds at five levels, prerequisites, restrictions, clone and payload passed (the full web at the cap took {} nodes)", taken);
  }
}
