package br.noctis;

import br.noctis.Waypoints.Point;
import io.netty.buffer.ByteBuf;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

/**
 * The payloads of the Atlas, in their own class and their own registrar so the central Ledger registrar is not touched (docs/ATLAS.md
 * section 5). The server sends {@link State} (the markers that move and what is followed, about once a second and only when it changed),
 * {@link Sites} (the discovered places, compact) and {@link Found} (one discovery); the client answers with {@link Act}. The client
 * never sends a position the server would take as a fact: a custom waypoint is its own, and a tracked Nemesis is checked against the
 * book of the player who asked.
 */
@EventBusSubscriber(modid = "noctis")
final class AtlasNet {
  private AtlasNet() {}

  static final String VERSION = "1";

  private static <T extends CustomPacketPayload> CustomPacketPayload.Type<T> tid(String path) {
    return new CustomPacketPayload.Type<>(Identifier.fromNamespaceAndPath("noctis", path));
  }

  private static void text(RegistryFriendlyByteBuf b, Component c) {
    ComponentSerialization.TRUSTED_STREAM_CODEC.encode(b, c == null ? Component.empty() : c);
  }

  private static Component text(RegistryFriendlyByteBuf b) {
    return ComponentSerialization.TRUSTED_STREAM_CODEC.decode(b);
  }

  /** A live quest and its group ({@link Atlas.Group} ordinal), so the Journal can list them by kind. */
  record Info(String id, int group) {}

  /** Followed quest ids (the first is the focus), the group of every live quest, the tracked Nemesis ("" for none) and the markers that are not places. */
  record State(List<String> follows, List<Info> quests, String tracked, List<Point> points) implements CustomPacketPayload {
    static final Type<State> TYPE = tid("atlas_state");
    static final StreamCodec<RegistryFriendlyByteBuf, State> CODEC = StreamCodec.of(State::write, State::read);
    static final int MAX = 64;

    static State none() {
      return new State(List.of(), List.of(), "", List.of());
    }

    private static void write(RegistryFriendlyByteBuf b, State s) {
      b.writeVarInt(s.follows.size());
      for (var f : s.follows) b.writeUtf(f, 40);
      b.writeVarInt(s.quests.size());
      for (var q : s.quests) {
        b.writeUtf(q.id(), 40);
        b.writeByte(q.group());
      }
      b.writeUtf(s.tracked, 40);
      b.writeVarInt(s.points.size());
      for (var p : s.points) {
        b.writeByte(p.type().ordinal());
        b.writeByte(p.icon());
        b.writeByte(p.dim());
        b.writeInt(p.x());
        b.writeVarInt(p.y() + 1);
        b.writeInt(p.z());
        b.writeInt(p.color());
        b.writeVarInt(p.radius());
        b.writeVarInt(p.age());
        b.writeVarInt(p.owner() + 1);
        b.writeByte(p.group());
        b.writeUtf(p.id(), 40);
        text(b, p.label());
        text(b, p.sub());
      }
    }

    private static State read(RegistryFriendlyByteBuf b) {
      int fn = Math.min(AtlasData.FOLLOW, b.readVarInt());
      var follows = new ArrayList<String>();
      for (int i = 0; i < fn; i++) follows.add(b.readUtf(40));
      int qn = Math.min(32, b.readVarInt());
      var quests = new ArrayList<Info>();
      for (int i = 0; i < qn; i++) quests.add(new Info(b.readUtf(40), b.readByte()));
      String tracked = b.readUtf(40);
      int n = Math.min(MAX, b.readVarInt());
      var points = new ArrayList<Point>();
      for (int i = 0; i < n; i++) {
        var type = Waypoints.Type.of(b.readByte());
        int icon = b.readByte(), dim = b.readByte(), x = b.readInt(), y = b.readVarInt() - 1, z = b.readInt(), color = b.readInt(), radius = b.readVarInt(), age = b.readVarInt(), owner = b.readVarInt() - 1,
            group = b.readByte();
        String id = b.readUtf(40);
        points.add(new Point(type, icon, dim, x, y, z, color, radius, age, owner, group, id, text(b), text(b)));
      }
      return new State(follows, quests, tracked, points);
    }

    public Type<State> type() {
      return TYPE;
    }
  }

  /**
   * The discovered places as the packed longs of {@link Atlas#pack} and, for each, the faction that holds the ground plus one (0 for
   * none). {@code full} replaces the client's list, otherwise the entries are added.
   */
  record Sites(boolean full, long[] keys, byte[] owners) implements CustomPacketPayload {
    static final Type<Sites> TYPE = tid("atlas_sites");
    static final StreamCodec<ByteBuf, Sites> CODEC =
        StreamCodec.of(
            (b, s) -> {
              b.writeBoolean(s.full);
              ByteBufCodecs.VAR_INT.encode(b, s.keys.length);
              for (int i = 0; i < s.keys.length; i++) {
                b.writeLong(s.keys[i]);
                b.writeByte(s.owners[i]);
              }
            },
            b -> {
              boolean full = b.readBoolean();
              int n = Math.min(Atlas.MAX_FOUND, ByteBufCodecs.VAR_INT.decode(b));
              long[] keys = new long[n];
              byte[] owners = new byte[n];
              for (int i = 0; i < n; i++) {
                keys[i] = b.readLong();
                owners[i] = b.readByte();
              }
              return new Sites(full, keys, owners);
            });

    @Override
    public boolean equals(Object o) {
      return o instanceof Sites s && s.full == full && java.util.Arrays.equals(s.keys, keys) && java.util.Arrays.equals(s.owners, owners);
    }

    @Override
    public int hashCode() {
      return java.util.Arrays.hashCode(keys) * 31 + java.util.Arrays.hashCode(owners);
    }

    public Type<Sites> type() {
      return TYPE;
    }
  }

  /** One place has just been discovered: the client shows the line and plays the sound. */
  record Found(long key, int owner) implements CustomPacketPayload {
    static final Type<Found> TYPE = tid("atlas_found");
    static final StreamCodec<ByteBuf, Found> CODEC = StreamCodec.composite(ByteBufCodecs.LONG, Found::key, ByteBufCodecs.VAR_INT, Found::owner, Found::new);

    public Type<Found> type() {
      return TYPE;
    }
  }

  /** What the player asks: a custom waypoint at a place (or none), to track or stop tracking a Nemesis, or the full list of places again. */
  record Act(int action, String id, int dim, int x, int z) implements CustomPacketPayload {
    static final int WAYPOINT = 0, CLEAR = 1, TRACK = 2, UNTRACK = 3, SITES = 4, FOLLOW = 5;
    static final Type<Act> TYPE = tid("atlas_act");
    static final StreamCodec<ByteBuf, Act> CODEC =
        StreamCodec.composite(
            ByteBufCodecs.VAR_INT, Act::action, ByteBufCodecs.stringUtf8(40), Act::id, ByteBufCodecs.VAR_INT, Act::dim, ByteBufCodecs.INT, Act::x, ByteBufCodecs.INT, Act::z, Act::new);

    public Type<Act> type() {
      return TYPE;
    }
  }

  @SubscribeEvent
  static void register(RegisterPayloadHandlersEvent e) {
    var r = e.registrar(VERSION);
    r.playToClient(State.TYPE, State.CODEC).playToClient(Sites.TYPE, Sites.CODEC).playToClient(Found.TYPE, Found.CODEC).playToServer(Act.TYPE, Act.CODEC, (msg, ctx) -> {
      if (ctx.player() instanceof ServerPlayer p) AtlasServer.act(p, msg);
    });
  }

  static boolean reachable(ServerPlayer p) {
    return p.connection != null && p.connection.hasChannel(State.TYPE);
  }

  static void send(ServerPlayer p, CustomPacketPayload payload) {
    if (p.connection != null && p.connection.hasChannel(payload.type())) PacketDistributor.sendToPlayer(p, payload);
  }
}
