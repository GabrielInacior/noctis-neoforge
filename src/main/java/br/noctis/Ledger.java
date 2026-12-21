package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

record Ledger(
    int entity,
    int path,
    int tree,
    int xp,
    int energy,
    int seal,
    int delay,
    long timers,
    int rep,
    long oaths,
    long orders)
    implements CustomPacketPayload {
  Ledger(
      int entity,
      int path,
      int tree,
      int xp,
      int energy,
      int seal,
      int delay,
      long timers,
      int rep) {
    this(entity, path, tree, xp, energy, seal, delay, timers, rep, 0L, 0L);
  }

  int standing(int i) {
    return (int) ((i < 8 ? oaths >>> (i * 8) : orders >>> ((i - 8) * 8)) & 255) - 100;
  }

  static final Type<Ledger> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "ledger"));
  static final StreamCodec<FriendlyByteBuf, Ledger> CODEC =
      StreamCodec.of(
          (b, l) -> {
            b.writeVarInt(l.entity);
            b.writeVarInt(l.path);
            b.writeVarInt(l.tree);
            b.writeVarInt(l.xp);
            b.writeVarInt(l.energy);
            b.writeVarInt(l.seal);
            b.writeVarInt(l.delay);
            b.writeLong(l.timers);
            b.writeInt(l.rep);
            b.writeLong(l.oaths);
            b.writeLong(l.orders);
          },
          b ->
              new Ledger(
                  b.readVarInt(),
                  b.readVarInt(),
                  b.readVarInt(),
                  b.readVarInt(),
                  b.readVarInt(),
                  b.readVarInt(),
                  b.readVarInt(),
                  b.readLong(),
                  b.readInt(),
                  b.readLong(),
                  b.readLong()));

  public Type<Ledger> type() {
    return TYPE;
  }

  static void register(RegisterPayloadHandlersEvent e) {
    var r = e.registrar("18");
    DialogueNet.register(r);
    NemesisNet.register(r);
    RealmNet.register(r);
    PlaceNet.register(r);
    MightNet.register(r);
    AtlasNet.register(r);
    r.playToClient(SpellCue.TYPE, SpellCue.CODEC)
        .playToClient(TYPE, CODEC)
        .playToClient(Web.Sync.TYPE, Web.Sync.CODEC)
        .playToClient(Arts.Sync.TYPE, Arts.Sync.CODEC)
        .playToClient(Forms.State.TYPE, Forms.State.CODEC)
        .playToClient(Guide.Sync.TYPE, Guide.Sync.CODEC);
  }

  static void open(ServerPlayer p) {
    screen(p, -1);
  }

  static void wheel(ServerPlayer p) {
    screen(p, get(p, "path") == 0 ? -1 : -2);
  }

  static void screen(ServerPlayer p, int mode) {
    if (mode != -3 && get(p, "path") == 0) {
      say(p, T.tr("§6Use the Noctis Atlas to learn how to bind a pact."));
      return;
    }
    if (p.connection != null && p.connection.hasChannel(TYPE))
      PacketDistributor.sendToPlayer(
          p,
          new Ledger(
              mode,
              get(p, "path"),
              get(p, "tree"),
              get(p, "xp"),
              get(p, "power"),
              get(p, "seal") | Noctis.cap(p) << 8 | Noctis.stage(p) << 20,
              (int) Math.max(0, data(p).getLongOr("cool", 0) - now(p)) | Veil.exposure(p) << 16,
              Powers.delays(p)
                  | ((long) get(p, "gateStage") << 50)
                  | ((long) get(p, "royals") << 52)
                  | ((long) get(p, "alchemy") << 55),
              Clans.standings(p)
                  | (get(p, "wins") << 24)
                  | (active(p, "end") ? 1 << 27 : 0)
                  | (Veil.bloodMoon(p.level()) ? 1 << 28 : 0)
                  | (Bloodline.line(p) < 0 ? 0 : Bloodline.place(Bloodline.line(p)) + 1) << 29,
              OathStanding.pack(p, 0, 8),
              OathStanding.pack(p, 8, 5)));
  }

  /** Tells the player and everyone watching which body the player is in: xp is the rig stage, energy non-zero while transformed, delay 1 when the body shows through Invisibility. */
  static void form(ServerPlayer p) {
    int body = Forms.body(p);
    if (p.connection != null && p.connection.hasChannel(TYPE))
      PacketDistributor.sendToPlayersTrackingEntityAndSelf(
          p,
          new Ledger(
              p.getId(), get(p, "path"), 0, body > 0 ? body : Noctis.stage(p), body > 0 ? get(p, "path") : 0,
              Bloodline.line(p) + 1, Forms.bodyShowsWhileInvisible(p) ? 1 : 0, 0, 0));
  }

  static void fx(ServerPlayer p, int index) {
    if (p.connection != null && p.connection.hasChannel(TYPE))
      PacketDistributor.sendToPlayersTrackingEntityAndSelf(
          p, new Ledger(p.getId(), get(p, "path"), index + 1, 0, 0, 0, 0, 0, 0));
  }

  /** Energy capacity computed by the server. The low byte of the field is the seal. */
  int cap() {
    return Math.max(1, seal >> 8 & 0xfff);
  }

  /** Form cooldown in ticks. The upper half of the field carries Exposure. */
  int cooldown() {
    return delay & 0xffff;
  }

  int exposure() {
    return delay >> 16 & 127;
  }

  /** Sworn bloodline index, or -1. */
  int line() {
    int v = rep >>> 29 & 7;
    if (v == 0 || path == 0) return -1;
    int[] all = Bloodline.linesOf(path);
    return all[Math.min(v - 1, all.length - 1)];
  }

  boolean bloodMoon() {
    return (rep & 1 << 28) != 0;
  }

  int stage() {
    return Math.max(1, seal >> 20 & 3);
  }

  int blessing() {
    return seal & 255;
  }

  int points() {
    return Math.max(0, Math.min(16, xp / 5) - Integer.bitCount(tree));
  }
}
