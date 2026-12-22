package br.noctis;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;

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
    KICK,
    /** A projectile drawn on the client: a glow core with a halo, a tapered trail that fades from white-hot to the dark of its colour, and an impact (flash, shock ring, sparks, ground scorch) where it ends. */
    BOLT,
    /** A piercing beam: a bright core, a coloured sheath, a helix and a pulse that runs down it, a muzzle flash and an impact. */
    BEAM,
    /** A jagged arc with forks between two points (storm and arcane chains). */
    LIGHTNING,
    /** A sagging chain of links that forms from the first foe to the next (blood, shadow, nature and the other chains). */
    CHAIN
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

  static boolean send(
      ServerPlayer p, Style style, Spellcraft.Spell s, Vec3 start, Vec3 end, double radius) {
    return send(
        p,
        new SpellCue(style, tone(style, s), s.line(), start, end, (float) Math.clamp(radius, .2, 20)));
  }

  /** The colour a layered projectile is drawn in: blood spells are crimson whatever the colour of their bloodline (Lilin is violet). */
  static int tone(Style style, Spellcraft.Spell s) {
    boolean layered = style == Style.BOLT || style == Style.BEAM || style == Style.CHAIN || style == Style.LIGHTNING;
    return layered && Spellcraft.element(s) == Spellcraft.Element.BLOOD ? 0xd01838 : s.color();
  }

  /** Sends the cue to every client within 48 blocks. Returns false when it was not sent (cue budget spent or no client), so the caller can draw a cheaper server-side fallback. */
  static boolean send(ServerPlayer p, SpellCue c) {
    if (!SpellKit.cue()) return false; // the per-tick cue budget
    if (p.connection == null || !p.connection.hasChannel(TYPE)) return false;
    for (var watcher : p.level().players()) {
      if (watcher.connection != null
          && watcher.connection.hasChannel(TYPE)
          && Math.min(watcher.distanceToSqr(c.start), watcher.distanceToSqr(c.end)) <= 48 * 48)
        Perf.send(watcher, c);
    }
    return true;
  }

  /** A cue in an explicit colour, in the hue family of the caster's bloodline: for the arts and powers that have no spell of their own (the pact arts, the innate powers). */
  static boolean coloured(ServerPlayer p, Style style, int color, Vec3 start, Vec3 end, double radius) {
    int line = Bloodline.line(p);
    int family = line >= 0 ? line : Bloodline.first(Noctis.get(p, "path"));
    return send(p, new SpellCue(style, color, family, start, end, (float) Math.clamp(radius, .2, 20)));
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
