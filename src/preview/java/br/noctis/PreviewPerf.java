package br.noctis;

import java.io.IOException;
import java.lang.management.ManagementFactory;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.client.event.RenderGuiEvent;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.event.ScreenEvent;

/**
 * The client cost harness (docs/PERFORMANCE.md, "Client"): CPU time and allocation per render call of each Noctis screen, each HUD layer
 * and the whole frame, taken with a {@code nanoTime} pair and {@code ThreadMXBean.getCurrentThreadAllocatedBytes} around the events that
 * wrap them (ScreenEvent.Render.Pre/Post, RenderGuiLayerEvent.Pre/Post, RenderFrameEvent), so no game code carries a clock. Only used by
 * the capture client (-PnoctisShowcase=clientperf); lives in src/preview and never ships.
 *
 * <p>A phase is a named stretch of frames. The first {@link #warm} frames of a phase are dropped (JIT, caches); every frame after that is a sample.
 * What the screen events report is the CPU time of the screen's own extraction of the draw list, which is Noctis code; the vanilla GUI
 * renderer turns that list into vertices later in the frame, and that cost shows only in the {@code frame} series.
 */
@EventBusSubscriber(modid = "noctis", value = Dist.CLIENT)
public final class PreviewPerf {
  private PreviewPerf() {}

  static final boolean ON = System.getProperty("noctis.cperf") != null;
  static final com.sun.management.ThreadMXBean TMX = (com.sun.management.ThreadMXBean) ManagementFactory.getThreadMXBean();

  static final class Series {
    long[] ns = new long[1024], by = new long[1024];
    int n;
    long first;

    void add(long t, long b) {
      if (n == 0) first = t;
      if (n == ns.length) {
        ns = Arrays.copyOf(ns, n * 2);
        by = Arrays.copyOf(by, n * 2);
      }
      ns[n] = t;
      by[n++] = b;
    }
  }

  static String phase = "";
  static boolean rec;
  static int warm = 60, seen;
  static final Map<String, Series> CUR = new LinkedHashMap<>();
  /** Everything, in the order it was taken: phase -> series name -> a printed line. */
  static final Map<String, Map<String, String>> DONE = new LinkedHashMap<>();
  static final StringBuilder JSON = new StringBuilder();

  static void begin(String name, int warmFrames) {
    phase = name;
    warm = warmFrames;
    seen = 0;
    CUR.clear();
    pN = 0;
    rec = true;
  }

  /** Samples taken so far in this phase for the whole-frame series. */
  static int frames() {
    var s = CUR.get("frame");
    return s == null ? 0 : s.n;
  }

  static void add(String key, long ns, long bytes) {
    if (!rec || seen <= warm) return;
    CUR.computeIfAbsent(key, k -> new Series()).add(ns, bytes);
  }

  /** A section the harness times itself (a page build, a layout) under {@code key}. */
  static void note(String key, long ns, long bytes) {
    if (!rec) return;
    CUR.computeIfAbsent(key, k -> new Series()).add(ns, bytes);
  }

  static long alloc() {
    return TMX.getCurrentThreadAllocatedBytes();
  }

  static double pct(long[] sorted, int n, double p) {
    return sorted[Math.min(n - 1, (int) Math.floor(p * n))];
  }

  /** Closes the phase: prints one line per series and keeps it for the file. */
  static void end() {
    rec = false;
    cpuPerFrame();
    var lines = new LinkedHashMap<String, String>();
    for (var e : CUR.entrySet()) {
      var s = e.getValue();
      if (s.n == 0) continue;
      long[] t = Arrays.copyOf(s.ns, s.n), b = Arrays.copyOf(s.by, s.n);
      Arrays.sort(t);
      Arrays.sort(b);
      double sum = 0, bsum = 0;
      for (int i = 0; i < s.n; i++) {
        sum += t[i];
        bsum += b[i];
      }
      String line =
          String.format(
              "n=%d median_us=%.1f p95_us=%.1f max_us=%.1f mean_us=%.1f alloc_median_B=%.0f alloc_mean_B=%.0f first_us=%.1f",
              s.n, pct(t, s.n, .5) / 1e3, pct(t, s.n, .95) / 1e3, t[s.n - 1] / 1e3, sum / s.n / 1e3, pct(b, s.n, .5), bsum / s.n, s.first / 1e3);
      lines.put(e.getKey(), line);
      System.out.println("NOCTIS CPERF " + phase + " " + e.getKey() + " " + line);
      if (JSON.length() > 0) JSON.append(",\n");
      JSON.append(
          String.format(
              "{\"phase\":\"%s\",\"series\":\"%s\",\"n\":%d,\"median_us\":%.2f,\"p95_us\":%.2f,\"max_us\":%.2f,\"mean_us\":%.2f,\"alloc_median_B\":%.0f,\"alloc_mean_B\":%.0f,\"first_us\":%.2f}",
              phase, e.getKey(), s.n, pct(t, s.n, .5) / 1e3, pct(t, s.n, .95) / 1e3, t[s.n - 1] / 1e3, sum / s.n / 1e3, pct(b, s.n, .5), bsum / s.n, s.first / 1e3));
    }
    DONE.put(phase, lines);
  }

  static void write(String extra) {
    String out = System.getProperty("noctis.cperfout");
    if (out == null) return;
    try {
      var p = Path.of(out);
      if (p.getParent() != null) Files.createDirectories(p.getParent());
      Files.writeString(p, "{\"rows\":[\n" + JSON + "\n]" + (extra == null ? "" : "," + extra) + "}\n");
      System.out.println("NOCTIS CPERF wrote " + p.toAbsolutePath().getFileName());
    } catch (IOException ex) {
      ex.printStackTrace();
    }
  }

  // ---------------------------------------------------------------------------------------------------- the events

  private static long fT, fB, sT, sB, gT, gB, lT, lB;

  private static long pT, pB, pC, pC0, pT0;
  private static int pN;

  @SubscribeEvent
  public static void framePre(RenderFrameEvent.Pre e) {
    if (!rec) return;
    seen++;
    fT = System.nanoTime();
    fB = alloc();
    // the whole frame, from one frame start to the next: the vanilla GUI renderer, the world and the swap included, and every allocation of
    // the render thread in between. The thread's CPU clock is too coarse for one frame, so it is averaged over the phase.
    if (seen > warm) {
      if (pN > 0) add("period(frame to frame)", fT - pT, fB - pB);
      else {
        pC0 = TMX.getCurrentThreadCpuTime();
        pT0 = fT;
      }
      pN++;
      pT = fT;
      pB = fB;
      pC = TMX.getCurrentThreadCpuTime();
    }
  }

  /** Called when a phase closes: the mean CPU the render thread spent per frame in it, as a series of one sample. */
  static void cpuPerFrame() {
    if (pN > 1) {
      long cpu = (pC - pC0) / (pN - 1), wall = (pT - pT0) / (pN - 1);
      var s = CUR.computeIfAbsent("thread_cpu_per_frame(mean)", k -> new Series());
      s.add(cpu, 0);
      System.out.println("NOCTIS CPERF " + phase + " thread cpu per frame " + cpu / 1000 + " us of " + wall / 1000 + " us wall (" + (pN - 1) + " frames)");
    }
    pN = 0;
  }

  @SubscribeEvent
  public static void framePost(RenderFrameEvent.Post e) {
    if (!rec) return;
    add("frame", System.nanoTime() - fT, alloc() - fB);
  }

  @SubscribeEvent
  public static void screenPre(ScreenEvent.Render.Pre e) {
    if (!rec) return;
    sT = System.nanoTime();
    sB = alloc();
  }

  @SubscribeEvent
  public static void screenPost(ScreenEvent.Render.Post e) {
    if (!rec) return;
    add("screen:" + e.getScreen().getClass().getSimpleName(), System.nanoTime() - sT, alloc() - sB);
  }

  @SubscribeEvent
  public static void guiPre(RenderGuiEvent.Pre e) {
    if (!rec) return;
    gT = System.nanoTime();
    gB = alloc();
  }

  @SubscribeEvent
  public static void guiPost(RenderGuiEvent.Post e) {
    if (!rec) return;
    add("gui(all layers)", System.nanoTime() - gT, alloc() - gB);
  }

  @SubscribeEvent
  public static void layerPre(RenderGuiLayerEvent.Pre e) {
    if (!rec) return;
    lT = System.nanoTime();
    lB = alloc();
  }

  @SubscribeEvent
  public static void layerPost(RenderGuiLayerEvent.Post e) {
    if (!rec) return;
    var id = e.getName();
    if (!id.getNamespace().equals("noctis")) return;
    add("layer:" + id.getPath(), System.nanoTime() - lT, alloc() - lB);
  }

  static int peakLights, peakParticles;

  /** Highest number of live spell cues and of particles seen by the harness' tick hook. */
  static void peak(net.minecraft.client.Minecraft mc) {
    peakLights = Math.max(peakLights, SpellLight.active.size());
    try {
      peakParticles = Math.max(peakParticles, Integer.parseInt(mc.particleEngine.countParticles().trim()));
    } catch (NumberFormatException ex) {
      // the string is not a number in this build
    }
  }

  /** A single measured duration (a reload) as a row of its own. */
  static void rows(String name, long ns) {
    System.out.println("NOCTIS CPERF " + name + " ms=" + ns / 1e6);
    if (JSON.length() > 0) JSON.append(",\n");
    JSON.append(String.format("{\"phase\":\"%s\",\"series\":\"once\",\"n\":1,\"median_us\":%.2f,\"p95_us\":%.2f,\"max_us\":%.2f,\"mean_us\":%.2f,\"alloc_median_B\":0,\"alloc_mean_B\":0,\"first_us\":%.2f}", name, ns / 1e3, ns / 1e3, ns / 1e3, ns / 1e3, ns / 1e3));
  }

  private static long tT, tB;
  static long titleMs;

  @SubscribeEvent
  public static void tickPre(net.neoforged.neoforge.client.event.ClientTickEvent.Pre e) {
    if (titleMs == 0 && net.minecraft.client.Minecraft.getInstance().getOverlay() == null) {
      titleMs = System.currentTimeMillis() - ManagementFactory.getRuntimeMXBean().getStartTime();
      System.out.println("NOCTIS CPERF jvm to first tick without the loading overlay: " + titleMs + " ms");
    }
    if (!rec) return;
    tT = System.nanoTime();
    tB = alloc();
  }

  @SubscribeEvent
  public static void tickPost(net.neoforged.neoforge.client.event.ClientTickEvent.Post e) {
    if (!rec || seen <= warm) return;
    CUR.computeIfAbsent("clienttick", k -> new Series()).add(System.nanoTime() - tT, alloc() - tB);
  }

  /** Names of every phase done, for the harness's own summary. */
  static List<String> phases() {
    return new ArrayList<>(DONE.keySet());
  }
}
