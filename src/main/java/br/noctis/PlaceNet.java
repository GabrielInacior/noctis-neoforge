package br.noctis;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/**
 * The read-only view of a player's discovered places on the client (docs/PLACE_NAMES.md). The server sends the whole list when
 * the player joins and one place at a time as each is discovered; the client only keeps it. A place travels as its parts (the
 * proper noun, the pattern, the title), never as text, so each client renders it in its own language. Nothing the player has
 * not discovered is ever sent. Common code: the cache is a plain static map, written on the client main thread by the payload
 * handler and read by whoever draws the atlas.
 */
final class PlaceNet {
  private PlaceNet() {}

  /** The most places a client keeps and one packet may carry (the world holds at most this many), and the batch a full sync is cut into so that no packet comes near the size limit. */
  static final int MAX = PlaceNames.MAX_PLACES, BATCH = 256;

  /** The places this client knows, by key, in the order they were discovered. Client main thread only. */
  private static final Map<Long, PlaceNames.Place> CLIENT = new LinkedHashMap<>();
  /** Bumped whenever the cache changes, so the map and the compass know when to rebuild what they derived from it. */
  static volatile int version;

  /** A full sync replaces the list, a delta adds to it. */
  record Sync(boolean full, List<PlaceNames.Place> places) implements CustomPacketPayload {
    static final Type<Sync> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "places"));
    static final StreamCodec<FriendlyByteBuf, Sync> CODEC = StreamCodec.of(Sync::write, Sync::read);

    private static void write(FriendlyByteBuf b, Sync s) {
      b.writeBoolean(s.full);
      int n = Math.min(s.places.size(), MAX);
      b.writeVarInt(n);
      for (int i = 0; i < n; i++) {
        var p = s.places.get(i);
        b.writeUtf(p.dim, 64);
        b.writeUtf(p.sid, 96);
        b.writeInt(p.cx);
        b.writeInt(p.cz);
        b.writeInt(p.x);
        b.writeInt(p.y);
        b.writeInt(p.z);
        b.writeVarInt(p.r);
        b.writeUtf(p.proper, 64);
        b.writeVarInt(p.pat);
        b.writeVarInt(p.title + 1);
        b.writeVarInt(p.gender);
        b.writeLong(p.seed);
        b.writeLong(p.first);
      }
    }

    private static Sync read(FriendlyByteBuf b) {
      boolean full = b.readBoolean();
      int n = Math.min(b.readVarInt(), MAX);
      var list = new ArrayList<PlaceNames.Place>(n);
      for (int i = 0; i < n; i++) {
        var dim = b.readUtf(64);
        var sid = b.readUtf(96);
        int cx = b.readInt(), cz = b.readInt(), x = b.readInt(), y = b.readInt(), z = b.readInt(), r = b.readVarInt();
        var proper = b.readUtf(64);
        int pat = b.readVarInt(), title = b.readVarInt() - 1, gender = b.readVarInt();
        long seed = b.readLong(), first = b.readLong();
        // a sid the lexicon does not know (another version) is dropped, not trusted
        if (PlaceGen.lex().struct.containsKey(sid)) list.add(new PlaceNames.Place(dim, sid, cx, cz, x, y, z, r, proper, pat, title, gender, seed, first));
      }
      return new Sync(full, list);
    }

    @Override
    public Type<Sync> type() {
      return TYPE;
    }
  }

  static void register(PayloadRegistrar r) {
    r.playToClient(Sync.TYPE, Sync.CODEC, (msg, ctx) -> apply(msg));
  }

  static void apply(Sync s) {
    if (s.full) CLIENT.clear();
    for (var p : s.places) {
      CLIENT.remove(p.hash());
      CLIENT.put(p.hash(), p);
    }
    while (CLIENT.size() > MAX) CLIENT.remove(CLIENT.keySet().iterator().next());
    version++;
  }

  /** The discovered places with their structure id and position, oldest first (the atlas matches them with its own list). Client main thread; a copy. */
  static List<PlaceNames.Place> places() {
    return new ArrayList<>(CLIENT.values());
  }

  /** The places this client has discovered, oldest first, ready to list on a map. Never null. Client main thread. */
  static List<PlaceNames.Known> known() {
    var out = new ArrayList<PlaceNames.Known>(CLIENT.size());
    for (var p : CLIENT.values()) out.add(p.known());
    return Collections.unmodifiableList(out);
  }

  /** Forgets everything. Called when the client leaves a world (NoctisClient), so the next world, or a server without the mod, starts with an empty map. */
  static void clear() {
    CLIENT.clear();
    version++;
  }

  static void sendAll(ServerPlayer p) {
    if (p.connection == null || !p.connection.hasChannel(Sync.TYPE)) return;
    var reg = PlaceNames.current();
    if (reg == null) return;
    var list = new ArrayList<PlaceNames.Place>();
    for (long h : PlaceNames.seen(p)) {
      var place = reg.byHash(h);
      if (place != null) list.add(place);
    }
    // cut into batches so that a player who has found thousands of places does not make one huge packet: the first one replaces the cache, the rest add to it
    for (int from = 0; from == 0 || from < list.size(); from += BATCH) PacketDistributor.sendToPlayer(p, new Sync(from == 0, list.subList(from, Math.min(list.size(), from + BATCH))));
  }

  static void add(ServerPlayer p, PlaceNames.Place place) {
    if (p.connection == null || !p.connection.hasChannel(Sync.TYPE)) return;
    PacketDistributor.sendToPlayer(p, new Sync(false, List.of(place)));
  }
}
