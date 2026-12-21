package br.noctis;

import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Consumer;
import net.minecraft.network.protocol.common.ClientboundCustomPayloadPacket;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Cost counters of the server tick, off unless {@code -Dnoctis.perf} is set (docs/PERFORMANCE.md, tools/perf_report.py). When off,
 * {@link #w} hands back the very listener it was given, so there is no wrapper, no clock read and no allocation in a normal run.
 * When on, every wrapped tick listener adds its nanoseconds to a per-tick slot that the cost harness reads and clears after each tick.
 * Listeners run on the server thread, so the slots need no locks.
 */
final class Perf {
  private Perf() {}

  static final boolean ON = System.getProperty("noctis.perf") != null;
  static final int MAX = 256;
  static final String[] NAMES = new String[MAX];
  /** Nanoseconds spent in each system during the current tick, and the calls (entities and players call a handler more than once a tick). */
  static final long[] NS = new long[MAX];
  static final int[] CALLS = new int[MAX];
  private static final ConcurrentHashMap<String, Integer> IDS = new ConcurrentHashMap<>();
  static volatile int count;

  /** A listener that is timed under {@code name} when the cost harness is on, and the listener itself when it is not. */
  static <T> Consumer<T> w(String name, Consumer<T> listener) {
    if (!ON) return listener;
    int id = id(name);
    return e -> {
      long t = System.nanoTime();
      try {
        listener.accept(e);
      } finally {
        NS[id] += System.nanoTime() - t;
        CALLS[id]++;
      }
    };
  }

  /** Start of a timed section inside a handler: the clock when on, zero when off. */
  static long t() {
    return ON ? System.nanoTime() : 0;
  }

  /** End of a section started with {@link #t}, added to {@code name}. */
  static void end(String name, long t0) {
    if (!ON) return;
    int id = id(name);
    NS[id] += System.nanoTime() - t0;
    CALLS[id]++;
  }

  static synchronized int id(String name) {
    Integer id = IDS.get(name);
    if (id == null) {
      id = count;
      if (id >= MAX) return MAX - 1;
      NAMES[id] = name;
      IDS.put(name, id);
      count = id + 1;
    }
    return id;
  }

  // ------------------------------------------------------------------------------------------------ the network

  /** Bytes and packets sent to clients, by payload id (counted at the send, with the size of the packet as the wire codec writes it, before compression). */
  static final ConcurrentHashMap<String, long[]> NET = new ConcurrentHashMap<>();

  /** Every payload of Noctis goes to a client through here: the plain NeoForge send, plus a count when the cost harness is on. */
  static void send(ServerPlayer p, CustomPacketPayload payload) {
    if (ON) count(p, payload, 1);
    PacketDistributor.sendToPlayer(p, payload);
  }

  /** The same for a payload that goes to a player and to everyone watching the player. */
  static void sendTracking(ServerPlayer p, CustomPacketPayload payload) {
    if (ON) {
      int watchers = 1;
      for (var o : p.level().players()) if (o != p && o.distanceToSqr(p) < 128 * 128) watchers++;
      count(p, payload, watchers);
    }
    PacketDistributor.sendToPlayersTrackingEntityAndSelf(p, payload);
  }

  private static void count(ServerPlayer p, CustomPacketPayload payload, int recipients) {
    int size = 0;
    var buf = new net.minecraft.network.RegistryFriendlyByteBuf(io.netty.buffer.Unpooled.buffer(), p.level().registryAccess());
    try {
      ClientboundCustomPayloadPacket.GAMEPLAY_STREAM_CODEC.encode(buf, new ClientboundCustomPayloadPacket(payload));
      size = buf.readableBytes();
    } catch (RuntimeException e) {
      size = -1;
    } finally {
      buf.release();
    }
    var c = NET.computeIfAbsent(payload.type().id().toString(), k -> new long[3]);
    synchronized (c) {
      c[0] += recipients;
      c[1] += (long) Math.max(size, 0) * recipients;
      c[2] = Math.max(c[2], size);
    }
  }
}
