package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/**
 * The two payloads of the progression layer (docs/PROGRESSION.md "Depth round"), registered in the Ledger's registrar:
 * {@link State} (server to client, everything the Path screen shows, sent when something changed and at most once a second) and
 * {@link Act} (client to server, one request: sworn doctrine, set glyph, chosen title, a Paragon point, a Torment tier). The server
 * re-checks every Act against the real state ({@link Progress}), so a modified client gains nothing by asking.
 */
final class ProgressNet {
  private ProgressNet() {}

  /** The last state the client received (null before the first). Only the client thread writes it. */
  static volatile State state;

  static final int OP_DOCTRINE = 0, OP_GLYPH = 1, OP_TITLE = 2, OP_TRACK = 3, OP_TORMENT = 4;

  record State(int renown, int life, int bonus, int doctrine, long feats, int[] counters, int title, int paragon, int paragonXp, int[] tracks, int torment, int tmax,
      int[] glyphs, int free, int[] sheet, int[] history, int[] resonance) implements CustomPacketPayload {
    static final Type<State> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "progress"));
    static final StreamCodec<FriendlyByteBuf, State> CODEC =
        StreamCodec.of(
            (b, s) -> {
              b.writeVarInt(s.renown);
              b.writeVarInt(s.life);
              b.writeVarInt(s.bonus);
              b.writeVarInt(s.doctrine);
              b.writeLong(s.feats);
              b.writeVarIntArray(s.counters);
              b.writeVarInt(s.title + 1);
              b.writeVarInt(s.paragon);
              b.writeVarInt(s.paragonXp);
              b.writeVarIntArray(s.tracks);
              b.writeVarInt(s.torment);
              b.writeVarInt(s.tmax);
              b.writeVarIntArray(s.glyphs);
              b.writeVarInt(s.free);
              b.writeVarIntArray(s.sheet);
              b.writeVarIntArray(s.history);
              b.writeVarIntArray(s.resonance);
            },
            b -> new State(b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readLong(), b.readVarIntArray(), b.readVarInt() - 1, b.readVarInt(), b.readVarInt(),
                b.readVarIntArray(), b.readVarInt(), b.readVarInt(), b.readVarIntArray(), b.readVarInt(), b.readVarIntArray(), b.readVarIntArray(), b.readVarIntArray()));

    public Type<State> type() {
      return TYPE;
    }

    boolean done(int feat) {
      return (feats & 1L << feat) != 0;
    }

    int count(int feat) {
      return feat < counters.length ? counters[feat] : 0;
    }

    /** The glyphs of an art (both slots packed), 0 when none. The list is pairs: art index, packed slots. */
    int glyphsOf(int art) {
      for (int i = 0; i + 1 < glyphs.length; i += 2) if (glyphs[i] == art) return glyphs[i + 1];
      return 0;
    }

    int rank() {
      return ProgData.rankOf(life);
    }
  }

  record Act(int op, int a, int b, int c) implements CustomPacketPayload {
    static final Type<Act> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "progress_act"));
    static final StreamCodec<FriendlyByteBuf, Act> CODEC =
        StreamCodec.of(
            (b, s) -> {
              b.writeVarInt(s.op);
              b.writeVarInt(s.a + 1);
              b.writeVarInt(s.b + 1);
              b.writeVarInt(s.c + 1);
            },
            b -> new Act(b.readVarInt(), b.readVarInt() - 1, b.readVarInt() - 1, b.readVarInt() - 1));

    public Type<Act> type() {
      return TYPE;
    }
  }

  static void register(PayloadRegistrar r) {
    r.playToClient(State.TYPE, State.CODEC).playToServer(Act.TYPE, Act.CODEC, (msg, ctx) -> {
      if (ctx.player() instanceof ServerPlayer p) act(p, msg);
    });
  }

  /** One request from a client, checked against the truth. Anything out of range or not allowed is refused with the reason, and the client is told the real state again. */
  static void act(ServerPlayer p, Act m) {
    if (get(p, "path") == 0) return;
    net.minecraft.network.chat.Component why = null;
    switch (m.op) {
      case OP_DOCTRINE -> why = Progress.why(Progress.chooseDoctrine(p, m.a, m.b));
      case OP_GLYPH -> why = Glyphs.why(Glyphs.set(p, m.a, m.b, m.c));
      case OP_TITLE -> {
        if (!Progress.setTitle(p, m.a)) why = T.tr("§7That title is not yours yet.");
      }
      case OP_TRACK -> {
        if (!Progress.track(p, m.a, m.b)) why = T.tr("§7That cannot be changed now.");
      }
      case OP_TORMENT -> {
        if (!Progress.setTorment(p, m.a)) why = T.tr("§7That Torment is not open to you.");
      }
      default -> {}
    }
    if (why != null) say(p, why);
    Progress.sync(p);
  }

  static State state(ServerPlayer p) {
    var pg = Progress.pg(p);
    int n = ProgData.FEATS.size();
    int[] counters = new int[n];
    for (int i = 0; i < n; i++) counters[i] = Feats.count(p, i);
    var gl = new java.util.ArrayList<Integer>();
    for (int i = 0; i < Arts.ALL.size(); i++) {
      int pk = Glyphs.packed(p, Arts.ALL.get(i).id());
      if (pk != 0) {
        gl.add(i);
        gl.add(pk);
      }
    }
    int[] hist = pg.getIntArray("hist").orElse(new int[10]);
    return new State(Progress.renown(p), pg.getIntOr("life", 0), Progress.bonusPoints(p), pg.getIntOr("doc", 0), pg.getLongOr("feats", 0), counters, Progress.title(p),
        Progress.paragon(p), pg.getIntOr("pxp", 0), Progress.tracks(p), pg.getIntOr("tor", 0), Progress.tmax(p), gl.stream().mapToInt(Integer::intValue).toArray(), pg.getIntOr("free", 0),
        pg.getIntArray("sp").orElse(new int[0]), java.util.Arrays.copyOf(hist, 10), Progress.resonance(p));
  }
}
