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

/**
 * The payloads of the Atlas, in their own class, registered from the shared Ledger registrar (docs/ATLAS.md
 * section 5). The server sends {@link State} (the markers that move and what is followed, about once a second and only when it changed),
 * {@link Sites} (the discovered places, compact) and {@link Found} (one discovery); the client answers with {@link Act}. The client
 * never sends a position the server would take as a fact: a waypoint is checked field by field ({@link Marks}), and a tracked Nemesis is checked against the
 * book of the player who asked.
 */
final class AtlasNet {
  private AtlasNet() {}

  private static <T extends CustomPacketPayload> CustomPacketPayload.Type<T> tid(String path) {
    return new CustomPacketPayload.Type<>(Identifier.fromNamespaceAndPath("noctis", path));
  }

  private static void text(RegistryFriendlyByteBuf b, Component c) {
    ComponentSerialization.TRUSTED_STREAM_CODEC.encode(b, c == null ? Component.empty() : c);
  }

  private static Component text(RegistryFriendlyByteBuf b) {
    return ComponentSerialization.TRUSTED_STREAM_CODEC.decode(b);
  }

  /**
   * A live quest: its group ({@link Atlas.Group} ordinal), its title, what to do now and whether it is ready to hand in, so the Journal and the side
   * panel of the map can list them without opening the Journal.
   */
  record Info(String id, int group, Component title, Component sub, boolean ready, java.util.Map<String, Component> slots) {
    Info(String id, int group, Component title, Component sub, boolean ready) {
      this(id, group, title, sub, ready, java.util.Map.of());
    }

    Info(String id, int group) {
      this(id, group, Component.empty(), Component.empty(), false);
    }
  }

  /** Followed quest ids (the first is the focus), the group of every live quest, the tracked Nemesis ("" for none) and the markers that are not places. */
  record State(List<String> follows, List<Info> quests, String tracked, List<Point> points) implements CustomPacketPayload {
    static final Type<State> TYPE = tid("atlas_state");
    static final StreamCodec<RegistryFriendlyByteBuf, State> CODEC = StreamCodec.of(State::write, State::read);
    static final int MAX = 64, QUESTS = 24;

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
        text(b, q.title());
        text(b, q.sub());
        b.writeBoolean(q.ready());
        DialogueNet.slots(b, q.slots());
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
      int qn = Math.min(QUESTS, b.readVarInt());
      var quests = new ArrayList<Info>();
      for (int i = 0; i < qn; i++) quests.add(new Info(b.readUtf(40), b.readByte(), text(b), text(b), b.readBoolean(), DialogueNet.slots(b)));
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
  record Sites(boolean full, long[] keys, byte[] owners, int[] poses) implements CustomPacketPayload {
    /** A list with no poses (every model then stands on the relief, turned north). */
    Sites(boolean full, long[] keys, byte[] owners) {
      this(full, keys, owners, new int[keys.length]);
    }

    static final Type<Sites> TYPE = tid("atlas_sites");
    static final StreamCodec<ByteBuf, Sites> CODEC =
        StreamCodec.of(
            (b, s) -> {
              b.writeBoolean(s.full);
              ByteBufCodecs.VAR_INT.encode(b, s.keys.length);
              for (int i = 0; i < s.keys.length; i++) {
                b.writeLong(s.keys[i]);
                b.writeByte(s.owners[i]);
                b.writeInt(i < s.poses.length ? s.poses[i] : 0);
              }
            },
            b -> {
              boolean full = b.readBoolean();
              int n = Math.min(Atlas.MAX_FOUND, ByteBufCodecs.VAR_INT.decode(b));
              long[] keys = new long[n];
              byte[] owners = new byte[n];
              int[] poses = new int[n];
              for (int i = 0; i < n; i++) {
                keys[i] = b.readLong();
                owners[i] = b.readByte();
                poses[i] = b.readInt();
              }
              return new Sites(full, keys, owners, poses);
            });

    @Override
    public boolean equals(Object o) {
      return o instanceof Sites s && s.full == full && java.util.Arrays.equals(s.keys, keys) && java.util.Arrays.equals(s.owners, owners) && java.util.Arrays.equals(s.poses, poses);
    }

    @Override
    public int hashCode() {
      return (java.util.Arrays.hashCode(keys) * 31 + java.util.Arrays.hashCode(owners)) * 31 + java.util.Arrays.hashCode(poses);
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

  /** The player's waypoints, the whole list (at most {@link Marks#CAP}), sent when they change and at login. */
  record MarkList(List<Marks.Mark> marks) implements CustomPacketPayload {
    static final Type<MarkList> TYPE = tid("atlas_marks");
    static final StreamCodec<ByteBuf, MarkList> CODEC =
        StreamCodec.of(
            (b, l) -> {
              ByteBufCodecs.VAR_INT.encode(b, l.marks.size());
              for (var m : l.marks) {
                ByteBufCodecs.VAR_INT.encode(b, m.id());
                ByteBufCodecs.stringUtf8(Marks.NAME * 4).encode(b, m.name());
                b.writeByte(m.dim());
                b.writeInt(m.x());
                ByteBufCodecs.VAR_INT.encode(b, m.y() + 2048);
                b.writeInt(m.z());
                b.writeByte(m.color());
                b.writeByte(m.icon());
                b.writeByte((m.shown() ? 1 : 0) | (m.auto() ? 2 : 0));
              }
            },
            b -> {
              int n = Math.min(Marks.CAP, ByteBufCodecs.VAR_INT.decode(b));
              var out = new ArrayList<Marks.Mark>();
              for (int i = 0; i < n; i++) {
                int id = ByteBufCodecs.VAR_INT.decode(b);
                String name = ByteBufCodecs.stringUtf8(Marks.NAME * 4).decode(b);
                int dim = b.readByte(), x = b.readInt(), y = ByteBufCodecs.VAR_INT.decode(b) - 2048, z = b.readInt(), color = b.readByte(), icon = b.readByte(), flags = b.readByte();
                out.add(new Marks.Mark(id, name, dim, x, y, z, color, icon, (flags & 1) != 0, (flags & 2) != 0));
              }
              return new MarkList(out);
            });

    public Type<MarkList> type() {
      return TYPE;
    }
  }

  /**
   * What the player asks to change in the waypoints: {@code ADD} at a position the client names, {@code HERE} at the player's own place (the
   * server reads it), {@code EDIT} the name, colour and icon, {@code SHOW} to hide or show, {@code DELETE}. The server checks every field.
   */
  record MarkAct(int op, int id, int dim, int x, int y, int z, String name, int color, int icon, boolean shown) implements CustomPacketPayload {
    static final int ADD = 0, HERE = 1, EDIT = 2, SHOW = 3, DELETE = 4;
    static final Type<MarkAct> TYPE = tid("atlas_mark_act");
    static final StreamCodec<ByteBuf, MarkAct> CODEC =
        StreamCodec.of(
            (b, m) -> {
              b.writeByte(m.op);
              ByteBufCodecs.VAR_INT.encode(b, m.id);
              b.writeByte(m.dim);
              b.writeInt(m.x);
              ByteBufCodecs.VAR_INT.encode(b, m.y + 2048);
              b.writeInt(m.z);
              ByteBufCodecs.stringUtf8(Marks.NAME * 4).encode(b, m.name);
              b.writeByte(m.color);
              b.writeByte(m.icon);
              b.writeBoolean(m.shown);
            },
            b -> new MarkAct(b.readByte(), ByteBufCodecs.VAR_INT.decode(b), b.readByte(), b.readInt(), ByteBufCodecs.VAR_INT.decode(b) - 2048, b.readInt(), ByteBufCodecs.stringUtf8(Marks.NAME * 4).decode(b), b.readByte(), b.readByte(), b.readBoolean()));

    static MarkAct add(int dim, int x, int y, int z, String name, int color, int icon) {
      return new MarkAct(ADD, 0, dim, x, y, z, name, color, icon, true);
    }

    static MarkAct here(String name, int color, int icon) {
      return new MarkAct(HERE, 0, 0, 0, 0, 0, name, color, icon, true);
    }

    static MarkAct edit(int id, String name, int color, int icon) {
      return new MarkAct(EDIT, id, 0, 0, 0, 0, name, color, icon, true);
    }

    static MarkAct show(int id, boolean on) {
      return new MarkAct(SHOW, id, 0, 0, 0, 0, "", 0, 0, on);
    }

    static MarkAct delete(int id) {
      return new MarkAct(DELETE, id, 0, 0, 0, 0, "", 0, 0, true);
    }

    public Type<MarkAct> type() {
      return TYPE;
    }
  }

  /**
   * What the player asks: to track or stop tracking a Nemesis, to follow a quest, the full list of places again, or to set a preference the server must honour
   * ({@code PREF}: {@code id} names it, {@code x} is 0 or 1; the only one is {@link #PREF_DEATH}, whether to make a waypoint where the player falls).
   */
  record Act(int action, String id, int dim, int x, int z) implements CustomPacketPayload {
    static final int TRACK = 2, UNTRACK = 3, SITES = 4, FOLLOW = 5, PREF = 6;
    static final String PREF_DEATH = "death";
    static final Type<Act> TYPE = tid("atlas_act");
    static final StreamCodec<ByteBuf, Act> CODEC =
        StreamCodec.composite(
            ByteBufCodecs.VAR_INT, Act::action, ByteBufCodecs.stringUtf8(40), Act::id, ByteBufCodecs.VAR_INT, Act::dim, ByteBufCodecs.INT, Act::x, ByteBufCodecs.INT, Act::z, Act::new);

    public Type<Act> type() {
      return TYPE;
    }
  }

  /** Called by the Ledger registrar (network version "19"): one registrar for the whole mod. */
  static void register(net.neoforged.neoforge.network.registration.PayloadRegistrar r) {
    r.playToClient(State.TYPE, State.CODEC).playToClient(Sites.TYPE, Sites.CODEC).playToClient(Found.TYPE, Found.CODEC).playToClient(MarkList.TYPE, MarkList.CODEC).playToServer(Act.TYPE, Act.CODEC, (msg, ctx) -> {
      if (ctx.player() instanceof ServerPlayer p) AtlasServer.act(p, msg);
    }).playToServer(MarkAct.TYPE, MarkAct.CODEC, (msg, ctx) -> {
      if (ctx.player() instanceof ServerPlayer p) AtlasServer.mark(p, msg);
    });
  }

  static boolean reachable(ServerPlayer p) {
    return p.connection != null && p.connection.hasChannel(State.TYPE);
  }

  static void send(ServerPlayer p, CustomPacketPayload payload) {
    if (p.connection != null && p.connection.hasChannel(payload.type())) Perf.send(p, payload);
  }
}
