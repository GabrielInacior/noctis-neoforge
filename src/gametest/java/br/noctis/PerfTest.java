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
import net.minecraft.network.protocol.common.ClientboundCustomPayloadPacket;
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

  /** The populations of the live scenario; the cost harness scales them with -D properties (-PnoctisPerfPop=denizens,nemeses,bodies). */
  static final int DENIZENS = Integer.getInteger("noctis.perfdenizens", 200), NEMESES = Integer.getInteger("noctis.perfnem", 40), BODIES = Integer.getInteger("noctis.perfbodies", 8);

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
    if (on("memory")) {
      try {
        memory(test);
      } catch (Throwable t) {
        LOG.error("[Perf] memory failed", t);
        REPORT.addProperty("memoryError", t.toString());
      }
    }
    if (on("scale")) {
      try {
        scale(test);
      } catch (Throwable t) {
        LOG.error("[Perf] scale failed", t);
        REPORT.addProperty("scaleError", t.toString());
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

  record Dim(String name, ResourceKey<Level> key, ChunkGenerator gen, ChunkGeneratorStructureState state, RandomState rs, long seed) {}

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
    out.add(new Dim("overworld", Level.OVERWORLD, og, st, rs, seed));
    for (var key : new ResourceKey[] {Level.NETHER, Level.END, Noctis.REALM, Gehena.KEY}) {
      @SuppressWarnings("unchecked")
      ServerLevel l = server.getLevel((ResourceKey<Level>) key);
      if (l == null) continue;
      var cg = l.getChunkSource().getGenerator();
      var rs2 = RandomState.create(((NoiseBasedChunkGenerator) cg).generatorSettings().value(), ra.lookupOrThrow(Registries.NOISE), seed);
      var st2 = ChunkGeneratorStructureState.createForNormal(rs2, seed, cg.getBiomeSource(), ra.lookupOrThrow(Registries.STRUCTURE_SET));
      out.add(new Dim(key.identifier().getPath(), (ResourceKey<Level>) key, cg, st2, rs2, seed));
    }
    return out;
  }

  /**
   * The work of {@code /locate structure} for one structure on one generator, without loading the world's chunks: the same candidate chunks
   * in the same ring order, and for each the real {@code createStructures} of the generator on an empty chunk (every member of the structure's
   * set is tried in the order its weights draw, as the game does, until one makes a valid start).
   */
  static JsonObject probe(GameTestHelper test, Dim d, Holder<Structure> s, int radius) {
    var server = test.getLevel().getServer();
    var ra = server.registryAccess();
    var tm = server.getStructureManager();
    var sm = test.getLevel().structureManager();
    var factory = net.minecraft.world.level.chunk.PalettedContainerFactory.create(ra);
    long cells = 0, restricted = 0, real = 0, nanosGen = 0, maxCell = 0;
    long g0 = Grounded.CALLS.sum(), a0 = Grounded.ASSEMBLED.sum(), asNs0 = Grounded.ASSEMBLE_NS.sum(), svNs0 = Grounded.SURVEY_NS.sum(), dry0 = Grounded.DRY_NS.sum(), bn0 = Grounded.BIOME_NO.sum(), smp0 = Grounded.SAMPLES.sum(), jg0 = Grounded.JIGSAW_NS.sum(), pn0 = Grounded.PRE_NO.sum();
    ChunkPos found = null;
    var key = d.key();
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
            var chunk = new net.minecraft.world.level.chunk.ProtoChunk(target, net.minecraft.world.level.chunk.UpgradeData.EMPTY, test.getLevel(), factory, null);
            long t1 = System.nanoTime();
            d.gen().createStructures(ra, d.state(), sm, chunk, tm, key);
            long dt = System.nanoTime() - t1;
            nanosGen += dt;
            maxCell = Math.max(maxCell, dt);
            var start = chunk.getStartForStructure(s.value());
            if (start != null && start.isValid()) {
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
    o.addProperty("found", found != null);
    if (found != null) o.addProperty("foundAtBlock", found.getMiddleBlockX() + "," + found.getMiddleBlockZ());
    o.addProperty("candidateChunks", restricted);
    o.addProperty("createStructuresMs", nanosGen / 1e6);
    o.addProperty("slowestChunkMs", maxCell / 1e6);
    o.addProperty("totalMs", (System.nanoTime() - t00) / 1e6);
    o.addProperty("groundedCalls", Grounded.CALLS.sum() - g0);
    o.addProperty("groundedBiomeRejects", Grounded.BIOME_NO.sum() - bn0);
    o.addProperty("groundedAssemblies", Grounded.ASSEMBLED.sum() - a0);
    o.addProperty("assembleMs", (Grounded.ASSEMBLE_NS.sum() - asNs0) / 1e6);
    o.addProperty("surveyMs", (Grounded.SURVEY_NS.sum() - svNs0) / 1e6);
    o.addProperty("dryMs", (Grounded.DRY_NS.sum() - dry0) / 1e6);
    o.addProperty("surveySamples", Grounded.SAMPLES.sum() - smp0);
    synchronized (Grounded.OFFSETS) {
      int[] lo = {9999, 9999, 9999}, hi = {-9999, -9999, -9999};
      for (var off : Grounded.OFFSETS) for (int i = 0; i < 3; i++) { lo[i] = Math.min(lo[i], off[i]); hi[i] = Math.max(hi[i], off[i]); }
      o.addProperty("siteOffsetMin", java.util.Arrays.toString(lo));
      o.addProperty("siteOffsetMax", java.util.Arrays.toString(hi));
      o.addProperty("siteOffsets", Grounded.OFFSETS.size());
      Grounded.OFFSETS.clear();
    }
    o.addProperty("biomePrecheckRejects", Grounded.PRE_NO.sum() - pn0);
    o.addProperty("jigsawStartMs", (Grounded.JIGSAW_NS.sum() - jg0) / 1e6);
    o.addProperty("groundedCallsInProbe", Grounded.CALLS.sum() - g0);
    return o;
  }

  /**
   * What a chunk that /locate loads costs in heap while the thread that asked is blocked and nothing unloads: 20 000 empty prototype chunks
   * (what a candidate chunk is at the structure-starts stage), then the same count with the real structure starts of the nearest 300 candidates.
   */
  static void memory(GameTestHelper test) {
    var ra = test.getLevel().getServer().registryAccess();
    var factory = net.minecraft.world.level.chunk.PalettedContainerFactory.create(ra);
    var hold = new ArrayList<Object>();
    long base = heapAfterGc();
    int n = Integer.getInteger("noctis.perfchunks", 20000);
    for (int i = 0; i < n; i++) hold.add(new net.minecraft.world.level.chunk.ProtoChunk(new ChunkPos(i % 200, i / 200), net.minecraft.world.level.chunk.UpgradeData.EMPTY, test.getLevel(), factory, null));
    long after = heapAfterGc();
    var o = new JsonObject();
    o.addProperty("emptyProtoChunks", n);
    o.addProperty("bytesPerEmptyProtoChunk", (after - base) / n);
    // the same chunks with a structure start from a set of giants
    var d = dims(test).getFirst();
    var structures = ra.lookupOrThrow(Registries.STRUCTURE);
    var tm = test.getLevel().getServer().getStructureManager();
    var sm = test.getLevel().structureManager();
    var s = structures.get(ResourceKey.create(Registries.STRUCTURE, Identifier.fromNamespaceAndPath("noctis", "black_cathedral"))).orElseThrow();
    long b2 = heapAfterGc();
    int made = 0;
    var starts = new ArrayList<Object>();
    outer:
    for (int r = 0; r < 60 && made < 12; r++)
      for (var pl : d.state().getPlacementsForStructure(s))
        if (pl instanceof RandomSpreadStructurePlacement rsp)
          for (int x = -r; x <= r && made < 12; x++)
            for (int z = -r; z <= r && made < 12; z++) {
              if (!(x == -r || x == r || z == -r || z == r)) continue;
              var target = rsp.getPotentialStructureChunk(d.seed(), rsp.spacing() * x, rsp.spacing() * z);
              var chunk = new net.minecraft.world.level.chunk.ProtoChunk(target, net.minecraft.world.level.chunk.UpgradeData.EMPTY, test.getLevel(), factory, null);
              d.gen().createStructures(ra, d.state(), sm, chunk, tm, Level.OVERWORLD);
              for (var e : chunk.getAllStarts().values()) if (e.isValid()) { starts.add(e); made++; }
              hold.add(chunk);
            }
    long after2 = heapAfterGc();
    o.addProperty("validStartsHeld", made);
    o.addProperty("bytesPerStartAndChunk", made == 0 ? 0 : (after2 - b2) / made);
    long perChunk = (after - base) / n;
    o.addProperty("extrapolated145000HoldersGb", round(145000.0 * perChunk / (1L << 30)));
    REPORT.add("chunkMemory", o);
    LOG.info("[Perf] memory: {}", o);
    hold.clear();
  }

  static long heapAfterGc() {
    for (int i = 0; i < 3; i++) System.gc();
    return Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory();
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
        if (Boolean.getBoolean("noctis.perfwarm")) { // the same search again: the template cache, the noise and the JIT are warm now
          var w = probe(test, d, s, radius);
          o.addProperty("warmTotalMs", w.get("totalMs").getAsDouble());
          o.addProperty("warmCreateStructuresMs", w.get("createStructuresMs").getAsDouble());
          o.addProperty("warmSurveyMs", w.get("surveyMs").getAsDouble());
        }
        LOG.info("[Perf] locate {} in {}: {}", id.getPath(), d.name(), o);
        arr.add(o);
      }
    }
    REPORT.add("locate", arr);
  }

  // ------------------------------------------------------------------------------------------------ live server ticks

  static final com.sun.management.ThreadMXBean TMX = (com.sun.management.ThreadMXBean) ManagementFactory.getThreadMXBean();

  /** A simulated player on a real connection (an embedded channel) that has every Noctis channel open, so the server's sends are not skipped. */
  static net.minecraft.server.level.ServerPlayer player(GameTestHelper test, int n) {
    var server = test.getLevel().getServer();
    var cookie = net.minecraft.server.network.CommonListenerCookie.createInitial(new com.mojang.authlib.GameProfile(new java.util.UUID(0x5EEDL, n), "perf-" + n), false);
    var player = new net.minecraft.server.level.ServerPlayer(server, test.getLevel(), cookie.gameProfile(), cookie.clientInformation()) {
      @Override
      public net.minecraft.world.level.GameType gameMode() {
        return net.minecraft.world.level.GameType.SURVIVAL;
      }
    };
    var connection = new net.minecraft.network.Connection(net.minecraft.network.protocol.PacketFlow.SERVERBOUND);
    new io.netty.channel.embedded.EmbeddedChannel(connection);
    net.neoforged.neoforge.network.registration.NetworkRegistry.configureMockConnection(connection);
    server.getPlayerList().placeNewPlayer(connection, player, cookie);
    player.getAbilities().invulnerable = false;
    return player;
  }

  /** What one phase of the scenario cost, tick by tick. */
  static final class Phase {
    final String name;
    final int skip;
    final long[] total, bytes;
    final long[][] sys;
    int n;

    Phase(String name, int ticks, int skip) {
      this.name = name;
      this.skip = skip;
      total = new long[ticks];
      bytes = new long[ticks];
      sys = new long[Perf.MAX][];
    }
  }

  @SuppressWarnings("unchecked")
  static final java.util.Map<String, long[]>[] netPhase = new java.util.Map[4];

  /** The payload counts of the phase that ends now, and a fresh count for the next. */
  static java.util.Map<String, long[]> snapshotNet() {
    var m = new java.util.HashMap<String, long[]>();
    for (var e : Perf.NET.entrySet()) m.put(e.getKey(), e.getValue().clone());
    Perf.NET.clear();
    return m;
  }

  /** Explains a slow tick: a thread looks at the server thread every 2 ms; the stacks of a tick that took over 40 ms are summarised in the log. */
  static final java.util.List<StackTraceElement[]> SAMPLES = new java.util.concurrent.CopyOnWriteArrayList<>();
  static volatile boolean sampling;

  static void startSampler(Thread server) {
    sampling = true;
    var t = new Thread(() -> {
      while (sampling) {
        try {
          Thread.sleep(2);
        } catch (InterruptedException e) {
          return;
        }
        var st = server.getStackTrace();
        if (st.length > 0 && SAMPLES.size() < 400) SAMPLES.add(st);
      }
    }, "perf-sampler");
    t.setDaemon(true);
    t.start();
  }

  static void explain(long ms) {
    var top = new java.util.TreeMap<String, Integer>();
    for (var st : SAMPLES) {
      String noctis = "-", leaf = st[0].getClassName() + "." + st[0].getMethodName();
      for (int i = 0; i < st.length; i++) if (st[i].getClassName().startsWith("br.noctis")) { noctis = st[i].getClassName().substring(10) + "." + st[i].getMethodName() + ":" + st[i].getLineNumber(); }
      // the deepest frame of the mod: where the time is spent inside it; the leaf says what it was doing
      top.merge(noctis + "  <- leaf " + leaf, 1, Integer::sum);
    }
    var rows = new ArrayList<>(top.entrySet());
    rows.sort((a, b) -> b.getValue() - a.getValue());
    var sb = new StringBuilder();
    for (int i = 0; i < Math.min(6, rows.size()); i++) sb.append("\n    ").append(rows.get(i).getValue()).append(" samples  ").append(rows.get(i).getKey());
    LOG.info("[Perf] slow tick of {} ms, {} samples:{}", ms, SAMPLES.size(), sb);
  }

  static Phase cur;
  static long t0, b0;
  static int[] callsAcc = new int[Perf.MAX];

  static JsonObject stats(long[] a, int from, int to, double scale) {
    var c = java.util.Arrays.copyOfRange(a, from, to);
    var o = new JsonObject();
    o.addProperty("mean", round(mean(c) / scale));
    o.addProperty("p50", round(pct(c, .5) / scale));
    o.addProperty("p95", round(pct(c, .95) / scale));
    o.addProperty("p99", round(pct(c, .99) / scale));
    o.addProperty("max", round(pct(c, 1) / scale));
    return o;
  }

  /** The size of a tag as the region files hold it (compressed). */
  /** The median wall time of {@code n} runs of a task: one stalled run (a GC, a busy machine) moves a median far less than a mean or a maximum. */
  static long medianNs(int n, Runnable task) {
    var t = new long[n];
    for (int i = 0; i < n; i++) {
      long t0 = System.nanoTime();
      task.run();
      t[i] = System.nanoTime() - t0;
    }
    java.util.Arrays.sort(t);
    return t[n / 2];
  }

  static long nbtBytes(net.minecraft.nbt.CompoundTag t) {
    try {
      var out = new java.io.ByteArrayOutputStream();
      net.minecraft.nbt.NbtIo.writeCompressed(t, out);
      return out.size();
    } catch (java.io.IOException e) {
      return -1;
    }
  }

  static double round(double v) {
    return Math.round(v * 1000.0) / 1000.0;
  }

  static JsonObject report(Phase ph) {
    int to = ph.n, from = Math.min(ph.skip, Math.max(0, to - 10));
    var o = new JsonObject();
    o.addProperty("phase", ph.name);
    o.addProperty("ticks", to - from);
    o.add("tickMs", stats(ph.total, from, to, 1e6));
    o.add("allocKb", stats(ph.bytes, from, to, 1024.0));
    var sys = new JsonObject();
    long[] mod = new long[to - from];
    for (int id = 0; id < Perf.count; id++) {
      if (ph.sys[id] == null) continue;
      var a = java.util.Arrays.copyOfRange(ph.sys[id], from, to);
      long sum = 0;
      for (long v : a) sum += v;
      if (sum == 0) continue;
      var so = stats(ph.sys[id], from, to, 1e6);
      sys.add(Perf.NAMES[id], so);
      if (!Perf.NAMES[id].startsWith(">")) for (int i = 0; i < a.length; i++) mod[i] += a[i]; // a name that starts with ">" is a part of another section
    }
    o.add("systems", sys);
    o.add("modListenersMs", stats(mod, 0, mod.length, 1e6));
    return o;
  }

  static void live(GameTestHelper test) {
    int phaseTicks = Integer.getInteger("noctis.perfticks", 600);
    int[] lengths = {phaseTicks, 2 * phaseTicks + 100, phaseTicks, phaseTicks};
    String[] names = {"A vanilla crowd, 30 players without a pact", "B Noctis population", "C alarm over the town", "D combat: ten players cast arts"};
    var level = test.getLevel();
    var server = level.getServer();
    var tid = Thread.currentThread().threadId();
    var phases = new Phase[4];
    for (int i = 0; i < 4; i++) phases[i] = new Phase(names[i], lengths[i], 40);
    cur = null;
    startSampler(Thread.currentThread());
    var tickers = new ArrayList<net.minecraft.server.level.ServerPlayer>();
    NeoForge.EVENT_BUS.addListener(EventPriority.HIGHEST, (ServerTickEvent.Pre e) -> {
      t0 = System.nanoTime();
      b0 = TMX.getThreadAllocatedBytes(tid);
      // the simulated players have no entry in the server's connection list, so nothing would tick them: do what that list does
      for (var p : tickers) p.doTick();
    });
    NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, (ServerTickEvent.Post e) -> {
      long dt = System.nanoTime() - t0, db = TMX.getThreadAllocatedBytes(tid) - b0;
      if (dt > 40_000_000L && cur != null) explain(dt / 1_000_000);
      SAMPLES.clear();
      var ph = cur;
      if (ph != null && ph.n < ph.total.length) {
        ph.total[ph.n] = dt;
        ph.bytes[ph.n] = db;
        for (int id = 0; id < Perf.count; id++) {
          if (ph.sys[id] == null) ph.sys[id] = new long[ph.total.length];
          ph.sys[id][ph.n] = Perf.NS[id];
          callsAcc[id] += Perf.CALLS[id];
        }
        ph.n++;
      }
      java.util.Arrays.fill(Perf.NS, 0);
      java.util.Arrays.fill(Perf.CALLS, 0);
    });
    var home = test.absolutePos(new BlockPos(2, 2, 2));
    int cx = home.getX() >> 4, cz = home.getZ() >> 4;
    for (int x = -6; x <= 6; x++) for (int z = -6; z <= 6; z++) level.setChunkForced(cx + x, cz + z, true);
    // Phase A: a vanilla crowd and 30 players without a pact.
    var players = new ArrayList<net.minecraft.server.level.ServerPlayer>();
    for (int i = 0; i < 30; i++) {
      var p = player(test, i);
      p.snapTo(home.getX() + (i % 6) * 3 + .5, home.getY(), home.getZ() + (i / 6) * 3 + .5, 0, 0);
      players.add(p);
    }
    var types = new EntityType<?>[] {EntityType.COW, EntityType.SHEEP, EntityType.VILLAGER, EntityType.SPIDER};
    for (int i = 0; i < 240; i++) {
      var e = types[i % types.length].create(level, EntitySpawnReason.TRIGGERED);
      e.snapTo(home.getX() + (i % 24) * 2 - 20 + .5, home.getY(), home.getZ() + (i / 24) * 2 - 20 + .5, 0, 0);
      level.addFreshEntity(e);
    }
    REPORT.addProperty("vanillaMobs", 240);
    REPORT.addProperty("players", 30);
    tickers.addAll(players);
    var oldDifficulty = server.getWorldData().getDifficulty();
    server.setDifficulty(net.minecraft.world.Difficulty.NORMAL, true);
    REPORT.addProperty("difficulty", "normal");
    cur = phases[0];
    long at1 = lengths[0] + 40, at2 = at1 + lengths[1] + 20, at3 = at2 + lengths[2] + 20, at4 = at3 + lengths[3] + 20;
    test.runAtTickTime(at1 - 30, () -> {
      // Phase B: 20 of the players take a pact and a Blood Web, a town of 200 residents and 20 guards stands beside them, the world has its nine
      // factions, 40 Nemesis (eight with a body), and the realm's parties (the 48 that the realm allows) travel a road through the players.
      Nemesis.enabledOverride = true;
      Nemesis.speedOverride = 1.0;
      for (int i = 0; i < 20; i++) {
        var p = players.get(i);
        Noctis.put(p, "path", 1 + i % 3);
        Noctis.put(p, "line", Bloodline.LINES.length == 0 ? 0 : 1 + i % Bloodline.LINES.length);
        Noctis.data(p).putInt("xp", 4000);
        int n = 0;
        for (var node : Web.NODES) {
          if (n++ >= 90) break;
          Web.grant(p, node.id());
        }
        Web.sync(p);
        Arts.sync(p);
      }
      var b = WorldBrain.get(server);
      b.reset();
      NpcBrain.GROUPS.clear();
      Sim.populate(b, 7L, null);
      var town = NpcBrainTest.town(test, 0, "dawn_bastion", home, 60);
      for (int i = 0; i < DENIZENS; i++) Denizens.spawn(level, home.offset((i % 20) * 2 - 20, 0, (i / 20) * 2 + 30), i % 9, i % 5, 1 + i % 4);
      for (int i = 0; i < 20; i++) {
        var r = Clans.spawn(level, home.offset(i * 2 - 20, 0, 50), 3, i % 3);
        if (r != null) NpcBrain.guard(r, r.blockPosition(), 3);
      }
      var realm = b.realm(server);
      var dim = level.dimension().identifier();
      var rng = new java.util.Random(11);
      int made = 0;
      for (int f = 0; f < WorldBrain.F && made < 48; f++) {
        var from = b.settle(f, dim, siteOf(f, true), home.getX() - 90, 64, home.getZ() + 6 * f - 20, 40, 4, 0);
        var to = b.settle(f, dim, siteOf(f, false), home.getX() + 90, 64, home.getZ() + 6 * f - 20, 40, 2, 0);
        for (int k = 0; k < 6 && made < 48; k++) {
          var cargo = new float[Realm.G];
          cargo[Realm.FOOD] = 40;
          var party = Parties.caravan(realm, b, f, from, to, cargo, 0, level.getGameTime());
          if (party != null) {
            party.at = .3 + .4 * (k / 6.0);
            made++;
          }
        }
      }
      REPORT.addProperty("parties", realm.parties.size());
      var d = Nemesis.data(server);
      int bodies = 0;
      for (int i = 0; i < NEMESES; i++) {
        var rec = Nemesis.create(d, i % WorldBrain.F, 2 + i % 5, Nemesis.clock(d, level.getGameTime()), rng);
        if (rec != null && bodies < BODIES && rec.bloc() != 2) {
          if (NemesisBody.spawn(level, rec, home.offset(i, 0, -20)) != null) bodies++;
        }
      }
      var around = new net.minecraft.world.phys.AABB(home).inflate(150);
      REPORT.addProperty("denizensSpawned", level.getEntitiesOfClass(Denizens.Denizen.class, around).size());
      REPORT.addProperty("guardsSpawned", level.getEntitiesOfClass(net.minecraft.world.entity.raid.Raider.class, around).size());
      REPORT.addProperty("nemesisRecords", d.byId.size());
      REPORT.addProperty("nemesisBodies", bodies);
      NpcBrain.resetStats();
      WorldBrain.resetStats();
      Realm.resetStats();
      Nemesis.resetStats();
      netPhase[0] = snapshotNet();
      cur = phases[1];
      REPORT.addProperty("noctisPopulation", "20 pact players with 90 web nodes, 200 denizens, 20 guards, 9 factions (Sim.populate), 48 parties, 40 Nemesis records");
    });
    test.runAtTickTime(at2 - 30, () -> {
      var town = WorldBrain.get(server).settlements.values().stream().filter(s -> s.site.equals("dawn_bastion")).findFirst().orElseThrow();
      netPhase[1] = snapshotNet();
      NpcBrain.raise(level, town, NpcBrain.Alarm.CRIME, home, null, level.getGameTime());
      cur = phases[2];
    });
    test.runAtTickTime(at3 - 30, () -> {
      netPhase[2] = snapshotNet();
      cur = phases[3];
    });
    // phase D: ten players cast an art every 15 ticks, round and round their bloodline
    for (long t = at3 - 30; t < at4 - 30; t += 15) {
      long when = t;
      test.runAtTickTime(when, () -> {
        if (cur != phases[3]) return;
        for (int i = 0; i < 10; i++) {
          var p = players.get(i);
          int line = Noctis.get(p, "line") - 1;
          var arts = new ArrayList<Spellcraft.Spell>();
          for (var sp : Spellcraft.ALL) if (sp.line() == line) arts.add(sp);
          if (arts.isEmpty()) continue;
          SpellKit.newTick();
          Spellcraft.cast(p, arts.get((int) ((when / 15 + i) % arts.size())), null);
        }
      });
    }
    test.runAtTickTime(at4, () -> {
      netPhase[3] = snapshotNet();
      server.setDifficulty(oldDifficulty, true);
      var arr = new JsonArray();
      for (var ph : phases) {
        var o = report(ph);
        arr.add(o);
        LOG.info("[Perf] live {}: tick {} ms, mod listeners {} ms", ph.name, o.get("tickMs"), o.get("modListenersMs"));
      }
      REPORT.add("live", arr);
      var sys = new JsonObject();
      sys.addProperty("worldBrainCyclesMsPerTick", WorldBrain.statTicks == 0 ? 0 : WorldBrain.statNanos / 1e6 / WorldBrain.statTicks);
      sys.addProperty("worldBrainMaxMs", WorldBrain.statMaxNanos / 1e6);
      sys.addProperty("npcBrainMsPerTick", NpcBrain.averageMs());
      sys.addProperty("npcBrainThinks", NpcBrain.statThinks);
      sys.addProperty("npcBrainMaxMs", NpcBrain.statMaxNanos / 1e6);
      sys.addProperty("residents", NpcBrain.residents());
      sys.addProperty("guards", NpcBrain.guards());
      sys.addProperty("nemesisCheckMsMean", Nemesis.statTicks == 0 ? 0 : Nemesis.statNanos / 1e6 / Nemesis.statTicks);
      sys.addProperty("nemesisCheckMaxMs", Nemesis.statMax / 1e6);
      var realmCycles = new JsonObject();
      for (int i = 0; i < 5; i++) {
        var c = new JsonObject();
        c.addProperty("calls", Realm.CALLS[i]);
        c.addProperty("meanMs", Realm.CALLS[i] == 0 ? 0 : round(Realm.NANOS[i] / 1e6 / Realm.CALLS[i]));
        c.addProperty("maxMs", round(Realm.MAXN[i] / 1e6));
        realmCycles.add(Realm.labelOf(i), c);
      }
      sys.add("realmCycles", realmCycles);
      REPORT.add("systems", sys);
      var calls = new JsonObject();
      for (int id = 0; id < Perf.count; id++) if (callsAcc[id] > 0) calls.addProperty(Perf.NAMES[id], callsAcc[id]);
      REPORT.add("callsTotal", calls);
      // the network: packets and bytes per payload id, per phase (phase A has no pact, so nothing is sent), as bytes per player per minute
      var netJson = new JsonObject();
      for (int ph = 1; ph < 4; ph++) {
        var po = new JsonObject();
        double minutes = Math.max(1, phases[ph].n) / 1200.0;
        long all = 0;
        for (var e : new java.util.TreeMap<>(netPhase[ph]).entrySet()) {
          var v = e.getValue();
          var o = new JsonObject();
          o.addProperty("packets", v[0]);
          o.addProperty("bytes", v[1]);
          o.addProperty("largest", v[2]);
          o.addProperty("packetsPerPlayerPerMinute", round(v[0] / 30.0 / minutes));
          o.addProperty("bytesPerPlayerPerMinute", round(v[1] / 30.0 / minutes));
          po.add(e.getKey(), o);
          all += v[1];
        }
        po.addProperty("_totalBytesPerPlayerPerMinute", round(all / 30.0 / minutes));
        netJson.add(names[ph], po);
      }
      REPORT.add("network", netJson);
      var mem = new JsonObject();
      System.gc();
      mem.addProperty("heapUsedMbAfterGc", (Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory()) >> 20);
      REPORT.add("memory", mem);
      REPORT.addProperty("nemesisSavedBytes", nbtBytes(NemesisData.toTag(Nemesis.data(server))));
      Nemesis.enabledOverride = null;
      Nemesis.speedOverride = null;
      sampling = false;
      write();
      for (var p : players) p.connection.onDisconnect(new net.minecraft.network.DisconnectionDetails(net.minecraft.network.chat.Component.literal("perf done")));
      test.succeed();
    });
  }

  private static String siteOf(int faction, boolean big) {
    return WorldBrain.SITES.entrySet().stream().filter(e -> e.getValue().faction() == faction && (big ? e.getValue().tier() >= 3 : e.getValue().tier() <= 3)).map(java.util.Map.Entry::getKey).findFirst().orElseThrow();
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

  // ------------------------------------------------------------------ the scale sweeps (headless, deterministic)

  static JsonObject spread(long[] ns, int n) {
    var a = java.util.Arrays.copyOf(ns, n);
    java.util.Arrays.sort(a);
    var o = new JsonObject();
    o.addProperty("n", n);
    if (n == 0) return o;
    o.addProperty("meanMs", round(java.util.Arrays.stream(a).average().orElse(0) / 1e6));
    o.addProperty("p50Ms", round(a[n / 2] / 1e6));
    o.addProperty("p95Ms", round(a[Math.min(n - 1, (int) (n * .95))] / 1e6));
    o.addProperty("maxMs", round(a[n - 1] / 1e6));
    return o;
  }

  static long compressedBytes(net.minecraft.nbt.Tag t) {
    var c = new net.minecraft.nbt.CompoundTag();
    c.put("d", t);
    return nbtBytes(c);
  }

  static void scale(GameTestHelper test) {
    var server = test.getLevel().getServer();
    var out = new JsonObject();
    if (on("scale") && !Boolean.getBoolean("noctis.perfnoscale")) {
      for (var step : System.getProperty("noctis.perfsteps", "nemesis,brain,growth,dimensions").split(",")) {
        try {
          out.add(step, switch (step) {
            case "nemesis" -> nemesisScale(test);
            case "brain" -> brainScale();
            case "growth" -> growth();
            default -> dimensions(test);
          });
        } catch (Throwable t) {
          LOG.error("[Perf] scale step " + step + " failed", t);
          out.addProperty(step + "Error", t.toString());
        }
      }
    }
    REPORT.add("scale", out);
  }

  /** The Nemesis book at 3 sizes: the per-faction cap of the config minimum, its maximum (64) and a forced 112; what the daily tick, the check, the pages and the saved tag cost. */
  static JsonObject nemesisScale(GameTestHelper test) {
    var out = new JsonArray();
    var server = test.getLevel().getServer();
    var level = test.getLevel();
    var p = player(test, 90);
    for (int cap : new int[] {22, 64, 112}) {
      Nemesis.capOverride = cap;
      var o = new JsonObject();
      long h0 = heapAfterGc();
      var d = new NemesisData();
      long day = 100, now = day * Nemesis.DAY + Nemesis.slot(8) + 5;
      var once = new long[9];
      for (int f = 0; f < 9; f++) {
        long t0 = System.nanoTime();
        Nemesis.dailyTick(d, f, day, now);
        once[f] = System.nanoTime() - t0;
      }
      // thirty more days, every faction; what a long game costs per day
      var daily = new long[30 * 9];
      int k = 0;
      long alloc0 = TMX.getCurrentThreadAllocatedBytes();
      for (int dd = 1; dd <= 30; dd++)
        for (int f = 0; f < 9; f++) {
          long t0 = System.nanoTime();
          Nemesis.dailyTick(d, f, day + dd, now + dd * Nemesis.DAY);
          daily[k++] = System.nanoTime() - t0;
        }
      // the roster fills by need and settles near 200 whatever the cap; force it to the cap to see the cost of a full book
      var forced = new java.util.Random(9);
      for (int f = 0; f < 9; f++)
        for (int guard = 0; guard < cap + 20; guard++) {
          if (Nemesis.create(d, f, 1 + guard % Nemesis.MAX_RANK, now, forced) == null) break;
        }
      var full = new long[9 * 10];
      k = 0;
      for (int dd = 1; dd <= 10; dd++)
        for (int f = 0; f < 9; f++) {
          long t0 = System.nanoTime();
          Nemesis.dailyTick(d, f, day + 31 + dd, now + (31 + dd) * Nemesis.DAY);
          full[k++] = System.nanoTime() - t0;
        }
      o.add("dailyTickFullBook", spread(full, k));
      o.addProperty("capPerFaction", cap);
      o.addProperty("persons", d.byId.size());
      o.addProperty("allocKbPerDailyTick", round((TMX.getCurrentThreadAllocatedBytes() - alloc0) / 1024.0 / k));
      o.add("firstDailyTick", spread(once, 9));
      o.add("dailyTick", spread(daily, k));
      // the check that runs every tick: an early return on 19 of 20 ticks
      var chk = new long[2000];
      for (int i = 0; i < chk.length; i++) {
        long t0 = System.nanoTime();
        Nemesis.check(d, now + 31L * Nemesis.DAY + i);
        chk[i] = System.nanoTime() - t0;
      }
      o.add("check", spread(chk, chk.length));
      long h1 = heapAfterGc();
      o.addProperty("heapBytesPerPerson", d.byId.isEmpty() ? 0 : (h1 - h0) / d.byId.size());
      var tag = NemesisData.toTag(d);
      o.addProperty("encodeMsNemesis", round(medianNs(7, () -> NemesisData.toTag(d)) / 1e6));
      o.addProperty("savedBytesCompressed", nbtBytes(tag));
      o.addProperty("savedBytesPerPerson", d.byId.isEmpty() ? 0 : nbtBytes(tag) / d.byId.size());
      long[] enc = new long[1];
      var codec = ClientboundCustomPayloadPacket.GAMEPLAY_STREAM_CODEC;
      // the pages payload for the player: encoded size and build time, of the server's own book filled to the same size
      var live = Nemesis.data(server);
      var nb = new long[9];
      long bytes = 0, maxBytes = 0;
      for (int f = 0; f < 9; f++) {
        Nemesis.ensureSeeded(live, f, level.getGameTime());
        for (int guard = 0; guard < cap + 20; guard++) if (Nemesis.create(live, f, 1 + guard % Nemesis.MAX_RANK, level.getGameTime(), forced) == null) break;
        long t0 = System.nanoTime();
        var pages = NemesisNet.pages(p, f, true);
        nb[f] = System.nanoTime() - t0;
        var buf = new net.minecraft.network.RegistryFriendlyByteBuf(io.netty.buffer.Unpooled.buffer(), server.registryAccess());
        codec.encode(buf, new ClientboundCustomPayloadPacket(pages));
        bytes += buf.readableBytes();
        maxBytes = Math.max(maxBytes, buf.readableBytes());
      }
      o.add("pagesBuild", spread(nb, 9));
      o.addProperty("pagesBytesAllFactions", bytes);
      o.addProperty("pagesBytesLargest", maxBytes);
      o.addProperty("liveBookPersons", live.byId.size());
      out.add(o);
      // leave the server's book empty again
      for (var id : new ArrayList<>(live.byId.keySet())) live.remove(live.byId.get(id));
    }
    Nemesis.capOverride = null;
    var wrap = new JsonObject();
    wrap.add("sizes", out);
    return wrap;
  }

  /** The world brain at 50, 200 and 512 settlements (its cap): per cycle p50/p95/max, allocation per tick, and the saved size. Three days at 24 000 ticks, headless. */
  static JsonObject brainScale() {
    var out = new JsonArray();
    for (int target : new int[] {50, 200, 512}) {
      var o = new JsonObject();
      var b = new WorldBrain();
      var rng = new java.util.Random(3);
      int n = 0;
      var sites = new ArrayList<>(WorldBrain.SITES.keySet());
      java.util.Collections.sort(sites);
      while (b.settlements.size() < target && n++ < target * 20) {
        var site = sites.get(rng.nextInt(sites.size()));
        var info = WorldBrain.SITES.get(site);
        var dim = info.faction() % 3 == 1 ? Sim.LIMIAR : info.faction() % 3 == 2 ? Sim.GEHENA : Sim.OVERWORLD;
        b.settle(info.faction(), dim, site, rng.nextInt(8000) - 4000, 64, rng.nextInt(8000) - 4000, 20 + info.tier() * 12, info.tier(), 0);
      }
      var r = Realm.fresh(0xC0FFEEL);
      b.realm(r);
      var names = new String[] {"economy", "parties", "diplomacy", "director", "gossip"};
      var samples = new long[7][4000];
      int[] cnt = new int[7];
      String[] all = {"economy", "parties", "diplomacy", "director", "gossip", "brain.influence", "brain.slow+relations"};
      long base = r.clock / Realm.DAY * Realm.DAY;
      long alloc0 = TMX.getCurrentThreadAllocatedBytes(), wall = System.nanoTime();
      long ticks = 3L * Realm.DAY;
      for (long t = base + 1; t <= base + ticks; t++) {
        if (t % WorldBrain.INFLUENCE == WorldBrain.INFLUENCE_AT) {
          long t0 = System.nanoTime();
          b.influenceCycle(t);
          if (cnt[5] < 4000) samples[5][cnt[5]++] = System.nanoTime() - t0;
        }
        if (t % WorldBrain.SLOW == WorldBrain.SLOW_AT || t % WorldBrain.RELATIONS == WorldBrain.RELATIONS_AT) {
          long t0 = System.nanoTime();
          if (t % WorldBrain.SLOW == WorldBrain.SLOW_AT) b.slowCycle(t);
          if (t % WorldBrain.RELATIONS == WorldBrain.RELATIONS_AT) b.relationsCycle(t);
          if (cnt[6] < 4000) samples[6][cnt[6]++] = System.nanoTime() - t0;
        }
        int c = Realm.cycleAt(t);
        long t0 = System.nanoTime();
        r.step(null, b, t);
        if (c >= 0 && cnt[c] < 4000) samples[c][cnt[c]++] = System.nanoTime() - t0;
      }
      wall = System.nanoTime() - wall;
      o.addProperty("settlements", b.settlements.size());
      o.addProperty("allocKbPerTick", round((TMX.getCurrentThreadAllocatedBytes() - alloc0) / 1024.0 / ticks));
      o.addProperty("wallMsPerTickMean", round(wall / 1e6 / ticks));
      o.addProperty("parties", r.parties.size());
      var cycles = new JsonObject();
      for (int i = 0; i < 7; i++) cycles.add(all[i], spread(samples[i], cnt[i]));
      o.add("cycles", cycles);
      final var rr = r;
      final var bb = b;
      o.addProperty("encodeMsRealm", round(medianNs(7, () -> Realm.CODEC.encodeStart(net.minecraft.nbt.NbtOps.INSTANCE, rr)) / 1e6));
      o.addProperty("encodeMsBrain", round(medianNs(7, () -> WorldBrain.CODEC.encodeStart(net.minecraft.nbt.NbtOps.INSTANCE, bb)) / 1e6));
      o.addProperty("realmSavedBytes", compressedBytes(Realm.CODEC.encodeStart(net.minecraft.nbt.NbtOps.INSTANCE, r).result().orElseThrow()));
      o.addProperty("brainSavedBytes", compressedBytes(WorldBrain.CODEC.encodeStart(net.minecraft.nbt.NbtOps.INSTANCE, b).result().orElseThrow()));
      out.add(o);
    }
    var wrap = new JsonObject();
    wrap.add("sizes", out);
    wrap.addProperty("note", "MAX_SETTLEMENTS 512 and MAX_PARTIES 48 are the caps; 1000 is not reachable by design");
    return wrap;
  }

  /** 365 game days of the brain (50 settlements, the Sim world) and of the Nemesis book (cap 24): the size of what is saved, at 8 points. */
  static JsonObject growth() {
    var out = new JsonArray();
    var b = Sim.world(7L);
    var r = Realm.fresh(0xC0FFEEL);
    b.realm(r);
    var d = new NemesisData();
    long base = 0;
    int[] marks = {1, 7, 30, 90, 180, 270, 365};
    int mi = 0;
    long t = 0;
    for (int day = 1; day <= 365; day++) {
      for (int k = 0; k < Realm.DAY; k++) {
        t++;
        if (t % WorldBrain.INFLUENCE == WorldBrain.INFLUENCE_AT) b.influenceCycle(t);
        if (t % WorldBrain.SLOW == WorldBrain.SLOW_AT) b.slowCycle(t);
        if (t % WorldBrain.RELATIONS == WorldBrain.RELATIONS_AT) b.relationsCycle(t);
        r.step(null, b, t);
      }
      for (int f = 0; f < 9; f++) Nemesis.dailyTick(d, f, day, t);
      if (mi < marks.length && day == marks[mi]) {
        mi++;
        var o = new JsonObject();
        o.addProperty("day", day);
        o.addProperty("realmBytes", compressedBytes(Realm.CODEC.encodeStart(net.minecraft.nbt.NbtOps.INSTANCE, r).result().orElseThrow()));
        o.addProperty("brainBytes", compressedBytes(WorldBrain.CODEC.encodeStart(net.minecraft.nbt.NbtOps.INSTANCE, b).result().orElseThrow()));
        o.addProperty("nemesisBytes", nbtBytes(NemesisData.toTag(d)));
        o.addProperty("nemesisPersons", d.byId.size());
        o.addProperty("nemesisChronicle", d.chronicle.size());
        o.addProperty("realmChronicle", r.chronicle.size());
        o.addProperty("realmWhispers", r.whispers.size());
        o.addProperty("parties", r.parties.size());
        out.add(o);
      }
    }
    var wrap = new JsonObject();
    wrap.add("points", out);
    return wrap;
  }

  /** A hash of every block state of a chunk (state ids of this run's registry), for before and after comparisons of the same jar's data. */
  static long blockHash(net.minecraft.world.level.chunk.ChunkAccess ch) {
    long h = 7;
    for (var sec : ch.getSections()) {
      if (sec.hasOnlyAir()) {
        h = h * 31 + 1;
        continue;
      }
      for (int y = 0; y < 16; y++) for (int z = 0; z < 16; z++) for (int x = 0; x < 16; x++) h = h * 31 + net.minecraft.world.level.block.Block.getId(sec.getBlockState(x, y, z));
    }
    return h;
  }

  /** What each dimension costs: chunks generated one status at a time over a 7 x 7 area, a teleport, and what runs there while nobody is in it. */
  static JsonObject dimensions(GameTestHelper test) {
    var server = test.getLevel().getServer();
    var out = new JsonArray();
    int idx = 0;
    var statuses = new net.minecraft.world.level.chunk.status.ChunkStatus[] {net.minecraft.world.level.chunk.status.ChunkStatus.STRUCTURE_STARTS, net.minecraft.world.level.chunk.status.ChunkStatus.BIOMES,
        net.minecraft.world.level.chunk.status.ChunkStatus.NOISE, net.minecraft.world.level.chunk.status.ChunkStatus.SURFACE, net.minecraft.world.level.chunk.status.ChunkStatus.CARVERS,
        net.minecraft.world.level.chunk.status.ChunkStatus.FEATURES, net.minecraft.world.level.chunk.status.ChunkStatus.LIGHT, net.minecraft.world.level.chunk.status.ChunkStatus.FULL};
    for (var level : server.getAllLevels()) {
      var o = new JsonObject();
      o.addProperty("dimension", level.dimension().identifier().toString());
      o.addProperty("generator", level.getChunkSource().getGenerator().getClass().getSimpleName());
      o.addProperty("worldSeed", level.getSeed());
      if (level.dimension().identifier().getPath().equals("hall") || level.dimension().identifier().getPath().contains("test")) {
        out.add(o);
        continue;
      }
      int bx = 6000 + 400 * Math.floorMod(level.dimension().identifier().toString().hashCode(), 40), bz = 6000; // by name, not by order: the order of the levels is not stable and the area decides the blocks
      var steps = new JsonObject();
      var cache = level.getChunkSource();
      long total = 0;
      int rad = Integer.getInteger("noctis.perfdimr", 3), side = 2 * rad + 1, cells = side * side;
      for (var st : statuses) {
        long t0 = System.nanoTime();
        for (int dx = -rad; dx <= rad; dx++) for (int dz = -rad; dz <= rad; dz++) cache.getChunk(bx + dx, bz + dz, st, true);
        long ns = System.nanoTime() - t0;
        total += ns;
        steps.addProperty(st.toString(), round(ns / 1e6 / cells));
        // what the blocks are after the surface and after everything: a rewrite of the world data must leave these two numbers alone
        if (st == net.minecraft.world.level.chunk.status.ChunkStatus.SURFACE || st == net.minecraft.world.level.chunk.status.ChunkStatus.FULL) {
          // the outer two rings are left out of the final hash: the chunks outside the area are decorated or not depending on thread timing, and they write into the ring
          int in = st == net.minecraft.world.level.chunk.status.ChunkStatus.FULL ? Math.max(0, rad - 2) : rad;
          long h = 1125899906842597L;
          for (int dx = -in; dx <= in; dx++) for (int dz = -in; dz <= in; dz++) h = h * 31 + blockHash(cache.getChunk(bx + dx, bz + dz, st, true));
          o.addProperty("blocksHash_" + st, Long.toHexString(h));
          if (st == net.minecraft.world.level.chunk.status.ChunkStatus.SURFACE) {
            var each = new StringBuilder();
            for (int dx = -rad; dx <= rad; dx++) for (int dz = -rad; dz <= rad; dz++) each.append(Long.toHexString(blockHash(cache.getChunk(bx + dx, bz + dz, st, true)) & 0xffffff)).append(' ');
            o.addProperty("surfaceChunks", each.toString().trim());
          }
        }
      }
      o.add("msPerChunkByStatus", steps);
      o.addProperty("msPerChunkTotal", round(total / 1e6 / cells));
      o.addProperty("seaLevel", level.getSeaLevel());
      // what the chunks hold: the structures that started and the blocks that are not stone or air in the centre chunk column
      int starts = 0;
      for (int dx = -3; dx <= 3; dx++) for (int dz = -3; dz <= 3; dz++) {
        var ch = cache.getChunkNow(bx + dx, bz + dz);
        if (ch != null) for (var e : ch.getAllStarts().values()) if (e.isValid()) starts++;
      }
      o.addProperty("validStructureStartsIn49Chunks", starts);
      out.add(o);
    }
    var wrap = new JsonObject();
    wrap.add("levels", out);
    return wrap;
  }
}
