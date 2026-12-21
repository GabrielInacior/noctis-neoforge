package br.noctis;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

/** A server-confirmed visual event. No client input or gameplay mutation. */
record SpellCue(Style style, int color, int family, Vec3 start, Vec3 end, float radius)
    implements CustomPacketPayload {
  enum Style {
    WAVE,
    FIELD,
    ARC,
    THREAD,
    CROWN,
    GATE,
    SHARDS,
    SWEEP,
    SIGIL,
    /** Not a drawing: a camera kick. color = ticks, radius = strength, start = the centre. Appended last so the wire order of the others stays. */
    KICK
  }

  static final Type<SpellCue> TYPE =
      new Type<>(Identifier.fromNamespaceAndPath("noctis", "spell_cue"));
  static final StreamCodec<FriendlyByteBuf, SpellCue> CODEC =
      StreamCodec.of(
          (b, c) -> {
            b.writeEnum(c.style);
            b.writeInt(c.color);
            b.writeByte(c.family);
            write(b, c.start);
            write(b, c.end);
            b.writeFloat(c.radius);
          },
          b ->
              new SpellCue(
                  b.readEnum(Style.class),
                  b.readInt(),
                  b.readUnsignedByte(),
                  read(b),
                  read(b),
                  b.readFloat()));

  static void write(FriendlyByteBuf b, Vec3 v) {
    b.writeDouble(v.x);
    b.writeDouble(v.y);
    b.writeDouble(v.z);
  }

  static Vec3 read(FriendlyByteBuf b) {
    return new Vec3(b.readDouble(), b.readDouble(), b.readDouble());
  }

  public Type<SpellCue> type() {
    return TYPE;
  }

  static void send(
      ServerPlayer p, Style style, Spellcraft.Spell s, Vec3 start, Vec3 end, double radius) {
    send(
        p,
        new SpellCue(style, s.color(), s.line(), start, end, (float) Math.clamp(radius, .2, 20)));
  }

  static void send(ServerPlayer p, SpellCue c) {
    if (!SpellKit.cue()) return; // the per-tick cue budget
    if (p.connection == null || !p.connection.hasChannel(TYPE)) return;
    for (var watcher : p.level().players()) {
      if (watcher.connection != null
          && watcher.connection.hasChannel(TYPE)
          && Math.min(watcher.distanceToSqr(c.start), watcher.distanceToSqr(c.end)) <= 48 * 48)
        PacketDistributor.sendToPlayer(watcher, c);
    }
  }

  static void pact(ServerPlayer p, int pact, Style style) {
    int line = Bloodline.line(p);
    int family = line >= 0 ? line : Bloodline.first(pact);
    send(
        p,
        new SpellCue(
            style, Bloodline.LINES[family].hue(), family, p.position(), p.position(), 1.2f));
  }
}
