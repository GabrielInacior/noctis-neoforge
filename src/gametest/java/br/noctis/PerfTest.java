package br.noctis;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import java.lang.management.ManagementFactory;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.levelgen.NoiseBasedChunkGenerator;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The cost harness (docs/PERFORMANCE.md, tools/perf_report.py). Off unless {@code -Dnoctis.perf} is set; then it measures and writes a
 * JSON report to {@code noctis.perfout}. Modes (comma list): {@code gen} (the structure search of /locate on real generators),
 * {@code live} (a populated server running real ticks: ms and allocated bytes per tick, with and without the Noctis population).
 */
final class PerfTest {
  private PerfTest() {}

  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");
  static final JsonObject REPORT = new JsonObject();

  static boolean on(String mode) {
    String v = System.getProperty("noctis.perf");
    if (v == null) return false;
    for (var m : v.split(",")) if (m.equals(mode) || m.equals("all")) return true;
    return false;
  }

  static void run(GameTestHelper test) {
    if (System.getProperty("noctis.perf") == null) {
      test.succeed();
      return;
    }
    REPORT.addProperty("javaVersion", System.getProperty("java.version"));
    REPORT.addProperty("maxHeapMb", Runtime.getRuntime().maxMemory() >> 20);
    if (on("gen")) {
      try {
        gen(test);
      } catch (Throwable t) {
        LOG.error("[Perf] gen failed", t);
        REPORT.addProperty("genError", t.toString());
      }
    }
    if (on("live")) {
      live(test);
      return; // the live scenario finishes the test and writes the report
    }
    write();
    test.succeed();
  }

  static void write() {
    try {
      var out = java.nio.file.Path.of(System.getProperty("noctis.perfout", "build/perf/perf.json"));
      if (out.getParent() != null) java.nio.file.Files.createDirectories(out.getParent());
      java.nio.file.Files.writeString(out, new com.google.gson.GsonBuilder().setPrettyPrinting().create().toJson(REPORT));
      LOG.info("[Perf] report written to {}", out);
    } catch (java.io.IOException e) {
      LOG.warn("[Perf] could not write the report: {}", e.toString());
    }
  }

  // ------------------------------------------------------------------------------------------------ generation: the structure search

  record Dim(String name, ChunkGenerator gen, ChunkGeneratorStructureState state, RandomState rs, long seed) {}

  static List<Dim> dims(GameTestHelper test) {
    var server = test.getLevel().getServer();
    var ra = server.registryAccess();
    var out = new ArrayList<Dim>();
    long seed = Long.getLong("noctis.perfseed", 20261220L);
    // The overworld of the test server is flat; the normal preset gives the real noise generator.
    var stem = ra.lookupOrThrow(Registries.WORLD_PRESET).getOrThrow(WorldPresets.NORMAL).value().overworld().orElseThrow();
    var og = (NoiseBasedChunkGenerator) stem.generator();
    var rs = RandomState.create(og.generatorSettings().value(), ra.lookupOrThrow(Registries.NOISE), seed);
    var st = ChunkGeneratorStructureState.createForNormal(rs, seed, og.getBiomeSource(), ra.lookupOrThrow(Registries.STRUCTURE_SET));
    out.add(new Dim("overworld", og, st, rs, seed));
    for (var key : new ResourceKey[] {Level.NETHER, Level.END, Noctis.REALM, Gehena.KEY}) {
      @SuppressWarnings("unchecked")
      ServerLevel l = server.getLevel((ResourceKey<Level>) key);
      if (l == null) continue;
      var cg = l.getChunkSource().getGenerator();
      var rs2 = RandomState.create(((NoiseBasedChunkGenerator) cg).generatorSettings().value(), ra.lookupOrThrow(Registries.NOISE), seed);
      var st2 = ChunkGeneratorStructureState.createForNormal(rs2, seed, cg.getBiomeSource(), ra.lookupOrThrow(Registries.STRUCTURE_SET));
      out.add(new Dim(key.identifier().getPath(), cg, st2, rs2, seed));
    }
    return out;
  }

  /** The work of {@code /locate structure} for one structure on one generator, without loading chunks: the same candidates in the same order. */
  static JsonObject probe(GameTestHelper test, Dim d, Holder<Structure> s, int radius) {
    var server = test.getLevel().getServer();
    var ra = server.registryAccess();
    var tm = server.getStructureManager();
    var heights = test.getLevel(); // the height accessor only supplies min y and height
    long cells = 0, restricted = 0, valid = 0, real = 0, nanosCheck = 0, nanosGen = 0;
    long g0 = Grounded.CALLS.sum(), a0 = Grounded.ASSEMBLED.sum(), asNs0 = Grounded.ASSEMBLE_NS.sum(), svNs0 = Grounded.SURVEY_NS.sum(), dry0 = Grounded.DRY_NS.sum(), bn0 = Grounded.BIOME_NO.sum();
    ChunkPos found = null;
    long maxCheck = 0;
    var placements = d.state().getPlacementsForStructure(s);
    var t00 = System.nanoTime();
    outer:
    for (int r = 0; r <= radius; r++) {
      for (var pl : placements) {
        if (!(pl instanceof RandomSpreadStructurePlacement rsp)) continue;
        int spacing = rsp.spacing();
        for (int x = -r; x <= r; x++) {
          boolean xe = x == -r || x == r;
          for (int z = -r; z <= r; z++) {
            if (!(xe || z == -r || z == r)) continue;
            var target = rsp.getPotentialStructureChunk(d.seed(), spacing * x, spacing * z);
            cells++;
            if (!pl.applyAdditionalChunkRestrictions(target.x(), target.z(), d.seed())) continue;
            restricted++;
            var ctx = new Structure.GenerationContext(ra, d.gen(), d.gen().getBiomeSource(), d.rs(), tm, d.seed(), target, heights, s.value().biomes()::contains);
            long t0 = System.nanoTime();
            boolean ok = s.value().findValidGenerationPoint(ctx).isPresent();
            long dt = System.nanoTime() - t0;
            nanosCheck += dt;
            maxCheck = Math.max(maxCheck, dt);
            if (!ok) continue;
            valid++;
            // /locate now loads the chunk to STRUCTURE_STARTS: the start is generated for real (and may be another structure of the set)
            long t1 = System.nanoTime();
            var start = s.value().generate(s, Level.OVERWORLD, ra, d.gen(), d.gen().getBiomeSource(), d.rs(), tm, d.seed(), target, 0, heights, s.value().biomes()::contains);
            nanosGen += System.nanoTime() - t1;
            if (start.isValid() && pl.isStructureChunk(d.state(), target.x(), target.z())) {
              real++;
              found = target;
              break outer;
            }
          }
        }
      }
    }
    var o = new JsonObject();
    o.addProperty("dimension", d.name());
    o.addProperty("structure", s.unwrapKey().map(k -> k.identifier().getPath()).orElse("?"));
    o.addProperty("type", s.value().type().getClass().getSimpleName());
    o.addProperty("radius", radius);
    o.addProperty("cells", cells);
    o.addProperty("afterFrequency", restricted);
    o.addProperty("validStarts", valid);
    o.addProperty("found", found != null);
    if (found != null) o.addProperty("foundAtBlock", found.getMiddleBlockX() + "," + found.getMiddleBlockZ());
    o.addProperty("checkMs", nanosCheck / 1e6);
    o.addProperty("maxCheckMs", maxCheck / 1e6);
    o.addProperty("generateMs", nanosGen / 1e6);
    o.addProperty("totalMs", (System.nanoTime() - t00) / 1e6);
    o.addProperty("groundedCalls", Grounded.CALLS.sum() - g0);
    o.addProperty("groundedBiomeRejects", Grounded.BIOME_NO.sum() - bn0);
    o.addProperty("groundedAssemblies", Grounded.ASSEMBLED.sum() - a0);
    o.addProperty("assembleMs", (Grounded.ASSEMBLE_NS.sum() - asNs0) / 1e6);
    o.addProperty("surveyMs", (Grounded.SURVEY_NS.sum() - svNs0) / 1e6);
    o.addProperty("dryMs", (Grounded.DRY_NS.sum() - dry0) / 1e6);
    return o;
  }

  static void gen(GameTestHelper test) {
    var ra = test.getLevel().getServer().registryAccess();
    var structures = ra.lookupOrThrow(Registries.STRUCTURE);
    int radius = Integer.getInteger("noctis.perfradius", 40);
    String only = System.getProperty("noctis.perfstructures", "");
    var arr = new JsonArray();
    var warm = true;
    for (var d : dims(test)) {
      for (var s : structures.listElements().toList()) {
        var id = s.key().identifier();
        if (!id.getNamespace().equals("noctis")) continue;
        if (!only.isEmpty() && !List.of(only.split(",")).contains(id.getPath())) continue;
        // only the structures that can exist in this dimension
        if (d.state().getPlacementsForStructure(s).isEmpty()) continue;
        if (warm) { // the first structure pays the class loading, the template cache and the JIT: do one throwaway pass, small
          probe(test, d, s, 2);
          warm = false;
        }
        var o = probe(test, d, s, radius);
        LOG.info("[Perf] locate {} in {}: {}", id.getPath(), d.name(), o);
        arr.add(o);
      }
    }
    REPORT.add("locate", arr);
  }

  // ------------------------------------------------------------------------------------------------ live server ticks

  static final com.sun.management.ThreadMXBean TMX = (com.sun.management.ThreadMXBean) ManagementFactory.getThreadMXBean();
  static long[] nanos, bytes;
  static int tickNo;
  static long t0, b0;

  static void live(GameTestHelper test) {
    int phaseTicks = Integer.getInteger("noctis.perfticks", 600);
    var level = test.getLevel();
    var tid = Thread.currentThread().threadId();
    nanos = new long[phaseTicks * 3];
    bytes = new long[phaseTicks * 3];
    tickNo = -1;
    NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, (ServerTickEvent.Pre e) -> {
      t0 = System.nanoTime();
      b0 = TMX.getThreadAllocatedBytes(tid);
    });
    NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, (ServerTickEvent.Post e) -> {
      if (tickNo >= 0 && tickNo < nanos.length) {
        nanos[tickNo] = System.nanoTime() - t0;
        bytes[tickNo] = TMX.getThreadAllocatedBytes(tid) - b0;
      }
    });
    var home = test.absolutePos(new BlockPos(2, 2, 2));
    int cx = home.getX() >> 4, cz = home.getZ() >> 4;
    for (int x = -5; x <= 5; x++) for (int z = -5; z <= 5; z++) level.setChunkForced(cx + x, cz + z, true);
    // Phase A: a vanilla crowd and two players without a pact.
    var players = new ArrayList<net.minecraft.server.level.ServerPlayer>();
    for (int i = 0; i < 2; i++) {
      var p = NpcBrainTest.survivor(test);
      p.snapTo(home.getX() + 3 * i + .5, home.getY(), home.getZ() + .5, 0, 0);
      players.add(p);
    }
    var types = new EntityType<?>[] {EntityType.COW, EntityType.SHEEP, EntityType.VILLAGER, EntityType.SPIDER};
    for (int i = 0; i < 240; i++) {
      var e = types[i % types.length].create(level, EntitySpawnReason.TRIGGERED);
      e.snapTo(home.getX() + (i % 24) * 2 - 20 + .5, home.getY(), home.getZ() + (i / 24) * 2 - 10 + .5, 0, 0);
      level.addFreshEntity(e);
    }
    REPORT.addProperty("phaseTicks", phaseTicks);
    REPORT.addProperty("vanillaMobs", 240);
    tickNo = 0;
    test.runAtTickTime(phaseTicks + 2, () -> {
      // Phase B: the same server with the Noctis population: pact players with a Blood Web, a town of 200 residents and 20 guards.
      for (int i = 0; i < 2; i++) {
        var p = players.get(i);
        Noctis.put(p, "path", 1 + i);
        Noctis.put(p, "line", i == 0 ? 1 : Bloodline.BLOODMAW + 1);
        Noctis.data(p).putInt("xp", 4000);
        int n = 0;
        for (var node : Web.NODES) {
          if (n++ >= 70) break;
          Web.grant(p, node.id());
        }
      }
      var b = WorldBrain.get(level.getServer());
      b.reset();
      NpcBrain.GROUPS.clear();
      var centre = home;
      NpcBrainTest.town(test, 0, "dawn_bastion", centre, 60);
      for (int i = 0; i < 200; i++) {
        var dn = Denizens.spawn(level, centre.offset((i % 20) * 2 - 20, 0, (i / 20) * 2 - 10 + 30), i % 9, i % 5, 1 + i % 4);
        if (dn == null) continue;
      }
      for (int i = 0; i < 20; i++) {
        var r = Clans.spawn(level, centre.offset(i * 2 - 20, 0, 50), 3, i % 3);
        if (r != null) NpcBrain.guard(r, r.blockPosition(), 3);
      }
      NpcBrain.resetStats();
      WorldBrain.resetStats();
      REPORT.addProperty("noctisPopulation", "2 pact players with 70 web nodes, 200 denizens, 20 guards, 1 settlement");
      tickNo = phaseTicks; // the first phase B tick is recorded at index phaseTicks
    });
    test.runAtTickTime(2L * phaseTicks + 4, () -> {
      // Phase C: raise an alarm over the town (shelter, guards, pack calls), the busiest the brain gets without a raid
      var town = WorldBrain.get(level.getServer()).settlements.values().iterator().next();
      NpcBrain.raise(level, town, NpcBrain.Alarm.CRIME, home, null, level.getGameTime());
      tickNo = 2 * phaseTicks;
    });
    test.runAtTickTime(3L * phaseTicks + 6, () -> {
      var phases = new JsonArray();
      String[] names = {"vanilla crowd, players without a pact", "plus the Noctis population", "plus an alarm over the town"};
      for (int ph = 0; ph < 3; ph++) {
        var n = java.util.Arrays.copyOfRange(nanos, ph * phaseTicks + 40, (ph + 1) * phaseTicks); // skip the first 40 ticks of a phase: chunks, JIT, spawns settling
        var by = java.util.Arrays.copyOfRange(bytes, ph * phaseTicks + 40, (ph + 1) * phaseTicks);
        var o = new JsonObject();
        o.addProperty("phase", names[ph]);
        o.addProperty("ticks", n.length);
        o.addProperty("meanMs", mean(n) / 1e6);
        o.addProperty("medianMs", pct(n, .5) / 1e6);
        o.addProperty("p95Ms", pct(n, .95) / 1e6);
        o.addProperty("p99Ms", pct(n, .99) / 1e6);
        o.addProperty("maxMs", pct(n, 1) / 1e6);
        o.addProperty("meanKbPerTick", mean(by) / 1024.0);
        o.addProperty("medianKbPerTick", pct(by, .5) / 1024.0);
        phases.add(o);
        LOG.info("[Perf] live {}: {}", names[ph], o);
      }
      REPORT.add("live", phases);
      var sys = new JsonObject();
      sys.addProperty("worldBrainMsPerTick", WorldBrain.statTicks == 0 ? 0 : WorldBrain.statNanos / 1e6 / WorldBrain.statTicks);
      sys.addProperty("worldBrainMaxMs", WorldBrain.statMaxNanos / 1e6);
      sys.addProperty("npcBrainMsPerTick", NpcBrain.averageMs());
      sys.addProperty("npcBrainThinks", NpcBrain.statThinks);
      sys.addProperty("residents", NpcBrain.residents());
      sys.addProperty("guards", NpcBrain.guards());
      REPORT.add("systems", sys);
      var mem = new JsonObject();
      System.gc();
      mem.addProperty("heapUsedMbAfterGc", (Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory()) >> 20);
      REPORT.add("memory", mem);
      write();
      for (var p : players) p.connection.onDisconnect(new net.minecraft.network.DisconnectionDetails(net.minecraft.network.chat.Component.literal("perf done")));
      test.succeed();
    });
  }

  static double mean(long[] a) {
    double s = 0;
    for (long v : a) s += v;
    return a.length == 0 ? 0 : s / a.length;
  }

  static double pct(long[] a, double q) {
    if (a.length == 0) return 0;
    var c = a.clone();
    java.util.Arrays.sort(c);
    return c[(int) Math.min(c.length - 1, Math.floor(q * (c.length - 1) + (q >= 1 ? 0 : .5)))];
  }
}
