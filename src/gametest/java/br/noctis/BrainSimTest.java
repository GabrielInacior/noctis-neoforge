package br.noctis;

import net.minecraft.gametest.framework.GameTestHelper;

/**
 * Runs the living world headless over a synthetic world (docs/FACTION_AI.md section 14, tools/brain_sim.py): the invariants of a
 * healthy world over many days, repeatability from the seed, and the cost of every system. With {@code -PnoctisSimOnly} this is
 * the only thing the game test server runs and the report goes to {@code -PnoctisSimOut}.
 */
final class BrainSimTest {
  private BrainSimTest() {}

  static void run(GameTestHelper test) {
    boolean only = System.getProperty("noctis.simonly") != null;
    int days = Integer.getInteger("noctis.simdays", only ? 365 : 100);
    var log = org.slf4j.LoggerFactory.getLogger("noctis");
    var seeds = new java.util.ArrayList<Long>();
    for (var part : System.getProperty("noctis.simseed", "7").split(",")) seeds.add(Long.parseLong(part.trim()));
    var runs = new StringBuilder("{\"runs\":[");
    var failures = new java.util.ArrayList<String>();
    for (long seed : seeds) {
      var b = Sim.world(seed);
      var r = Realm.fresh(seed);
      var rep = Sim.run(b, r, days, seed, true);
      for (var line : rep.lines) log.info("[BrainSim] seed {}: {}", seed, line);
      for (var f : rep.failures) {
        log.warn("[BrainSim] seed {} FAILED: {}", seed, f);
        failures.add("seed " + seed + ": " + f);
      }
      runs.append(runs.length() > 12 ? "," : "").append(Sim.json(rep, b, r));
      if (!only) {
        // the same seed gives the same history
        var rep2 = Sim.run(Sim.world(seed), Realm.fresh(seed), days, seed, false);
        test.assertTrue(rep.chronicleHash == rep2.chronicleHash, "The same seed must give the same chronicle: " + rep.chronicleHash + " against " + rep2.chronicleHash);
        var other = Sim.run(Sim.world(seed + 1), Realm.fresh(seed + 1), days, seed + 1, false);
        test.assertTrue(other.chronicleHash != rep.chronicleHash, "A different seed gives a different history");
      }
    }
    runs.append("]}");
    if (only) {
      try {
        var out = java.nio.file.Path.of(System.getProperty("noctis.simout", "brain_sim_report.json"));
        if (out.getParent() != null) java.nio.file.Files.createDirectories(out.getParent());
        java.nio.file.Files.writeString(out, runs.toString());
      } catch (java.io.IOException e) {
        log.warn("[BrainSim] could not write the report: {}", e.toString());
      }
    }
    test.assertTrue(failures.isEmpty(), "The simulated world broke an invariant: " + failures);
  }
}
