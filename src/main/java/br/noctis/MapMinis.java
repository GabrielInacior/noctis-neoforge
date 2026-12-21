package br.noctis;

import com.mojang.blaze3d.buffers.GpuBuffer;
import com.mojang.blaze3d.systems.RenderSystem;
import it.unimi.dsi.fastutil.longs.Long2ObjectOpenHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.Identifier;
import org.lwjgl.system.MemoryUtil;

/**
 * The structure miniatures on the world map, client side (docs/ATLAS.md section 13): loads the baked file once, holds the models that are placed on the
 * map of the current world and keeps the meshes on the card. Only places the player has discovered are ever placed here (the list is built from the discovered
 * places of the atlas), so the fog of war holds. The rules that pick and shape the models are pure and tested ({@link MiniPick}, {@link MiniPose},
 * {@link MiniBuild}).
 */
final class MapMinis {
  private MapMinis() {}

  private static MiniData.Library library;
  private static boolean tried;
  /** Why the file did not load, or empty. */
  static String error = "";

  /** The models of the baked file, loaded on first use. An empty library when the file is missing or damaged (the map then has no models, nothing else changes). */
  static MiniData.Library library() {
    if (library != null) return library;
    if (tried) return MiniData.Library.EMPTY;
    tried = true;
    try (var in = Minecraft.getInstance().getResourceManager().getResourceOrThrow(Identifier.fromNamespaceAndPath("noctis", "atlas/minis.bin")).open()) {
      library = MiniData.parse(in.readAllBytes());
    } catch (java.io.IOException | RuntimeException e) {
      error = e.toString();
      library = MiniData.Library.EMPTY;
    }
    return library;
  }

  /** One mesh on the card. */
  static final class Entry {
    GpuBuffer vb, ib;
    int indexCount, vertices;
    float top, radius;
    long used;

    void free() {
      if (vb != null) vb.close();
      if (ib != null) ib.close();
      vb = null;
      ib = null;
    }
  }

  /** The meshes on the card, by miniature, turn, mirror and detail. Held by the tiles of the map, freed with them. */
  static final class Cache {
    static final int CAP = 220, BUILDS_PER_RENDER = 6;
    private final Long2ObjectOpenHashMap<Entry> map = new Long2ObjectOpenHashMap<>();
    int buildsLeft = BUILDS_PER_RENDER;
    long builds, bytes, frame;
    long buildNanos;

    static long key(MiniData.Mini m, int turn, boolean mirror, byte lod) {
      return (long) m.slot() << 5 | (long) lod << 3 | (mirror ? 4 : 0) | turn;
    }

    /** The mesh, built and uploaded when missing; null when this render has already built its share (it comes next render). */
    Entry get(MiniData.Mini m, int turn, boolean mirror, byte lod) {
      long k = key(m, turn, mirror, lod);
      var e = map.get(k);
      if (e != null) {
        e.used = frame;
        return e;
      }
      if (buildsLeft <= 0) return null;
      buildsLeft--;
      long t0 = System.nanoTime();
      var mesh = MiniBuild.build(m, turn, mirror, lod);
      e = upload(mesh);
      e.used = frame;
      buildNanos += System.nanoTime() - t0;
      builds++;
      bytes += mesh.bytes();
      if (map.size() >= CAP) evict();
      map.put(k, e);
      return e;
    }

    private void evict() {
      long[] oldest = {Long.MAX_VALUE};
      long[] which = {Long.MIN_VALUE};
      for (var en : map.long2ObjectEntrySet()) {
        if (en.getValue().used < oldest[0] && en.getValue().used != frame) {
          oldest[0] = en.getValue().used;
          which[0] = en.getLongKey();
        }
      }
      if (which[0] != Long.MIN_VALUE) {
        var gone = map.remove(which[0]);
        if (gone != null) gone.free();
      }
    }

    int count() {
      return map.size();
    }

    long gpuBytes() {
      long b = 0;
      for (var e : map.values()) b += (e.vb == null ? 0 : e.vb.size()) + (e.ib == null ? 0 : e.ib.size());
      return b;
    }

    void close() {
      for (var e : map.values()) e.free();
      map.clear();
    }

    private static Entry upload(MiniBuild.Mesh m) {
      var e = new Entry();
      e.top = m.top();
      e.radius = m.radius();
      e.vertices = m.vertices();
      e.indexCount = m.indices();
      if (m.vertices() == 0 || m.indices() == 0) return e;
      var device = RenderSystem.getDevice();
      var vbuf = MemoryUtil.memAlloc(Math.max(16, m.vb().length));
      var ibuf = MemoryUtil.memAlloc(Math.max(4, m.indices() * 4));
      try {
        vbuf.put(m.vb()).flip();
        for (int i = 0; i < m.indices(); i++) ibuf.putInt(m.ib()[i]);
        ibuf.flip();
        e.vb = device.createBuffer(() -> "noctis atlas model vertices", GpuBuffer.USAGE_VERTEX, vbuf);
        e.ib = device.createBuffer(() -> "noctis atlas model indices", GpuBuffer.USAGE_INDEX, ibuf);
      } finally {
        MemoryUtil.memFree(vbuf);
        MemoryUtil.memFree(ibuf);
      }
      return e;
    }
  }
}
