package br.noctis;

import static br.noctis.Noctis.*;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/**
 * What the client needs to show a Power Level: the rating, its tier, the numbers of the character sheet and how the creature under
 * the crosshair compares. The server computes all of it (a boss's real health is virtual and a mob's attributes are not all synced);
 * the client only draws. One payload, about 40 bytes, sent when something changed and at least every five seconds.
 */
final class MightNet {
  private MightNet() {}

  /**
   * level, power and tier; the sheet: max health, damage per hit (tenths), swings a second (hundredths), speed (percent of a mortal's), damage
   * taken less (percent, from armour and ward), critical chance, lifesteal and regeneration a second (tenths); the target: entity id or -1,
   * its power and how it reads (see {@link Might#threat}).
   */
  record Pulse(int level, int power, int tier, int hp, int hit, int swings, int speed, int reduction, int crit, int steal, int regen,
      int target, int targetPower, int reading) implements CustomPacketPayload {
    static final Type<Pulse> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "might"));
    static final StreamCodec<FriendlyByteBuf, Pulse> CODEC =
        StreamCodec.of(
            (b, s) -> {
              b.writeVarInt(s.level);
              b.writeVarInt(s.power);
              b.writeVarInt(s.tier);
              b.writeVarInt(s.hp);
              b.writeVarInt(s.hit);
              b.writeVarInt(s.swings);
              b.writeVarInt(s.speed);
              b.writeVarInt(s.reduction);
              b.writeVarInt(s.crit);
              b.writeVarInt(s.steal);
              b.writeVarInt(s.regen);
              b.writeVarInt(s.target + 1);
              b.writeVarInt(s.targetPower);
              b.writeVarInt(s.reading);
            },
            b -> new Pulse(b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt(),
                b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt() - 1, b.readVarInt(), b.readVarInt()));

    public Type<Pulse> type() {
      return TYPE;
    }

    /** The same pulse without the target: what is compared to decide whether anything changed. */
    Pulse sheet() {
      return new Pulse(level, power, tier, hp, hit, swings, speed, reduction, crit, steal, regen, -1, 0, 0);
    }
  }

  static void register(PayloadRegistrar r) {
    r.playToClient(Pulse.TYPE, Pulse.CODEC);
  }

  private record Sent(Pulse pulse, int target, long at) {}

  private static final Map<UUID, Sent> SENT = new ConcurrentHashMap<>();

  static void logout(PlayerEvent.PlayerLoggedOutEvent e) {
    SENT.remove(e.getEntity().getUUID());
  }

  /** The living creature nearest the line of sight within 28 blocks, or null. */
  private static LivingEntity lookedAt(ServerPlayer p) {
    var look = p.getLookAngle();
    var eye = p.getEyePosition();
    LivingEntity best = null;
    double bestDot = .985;
    for (var e : p.level().getEntities(p, new AABB(eye, eye.add(look.scale(28))).inflate(1.5), x -> x instanceof LivingEntity le && le.isAlive() && !le.isSpectator())) {
      var to = e.getBoundingBox().getCenter().subtract(eye);
      double d = to.length();
      if (d < .5 || d > 28) continue;
      double dot = to.scale(1 / d).dot(look);
      if (dot > bestDot && p.hasLineOfSight(e)) {
        best = (LivingEntity) e;
        bestDot = dot;
      }
    }
    return best;
  }

  /** The pulse of a player right now. */
  static Pulse build(ServerPlayer p) {
    var st = Might.stats(p);
    int power = Might.rating(st);
    double take = (1 - st.ward()) * (1 - Might.mitigation(Math.min(30, st.armor()), st.tough(), Might.REF_HIT));
    int reading = 0, targetPower = 0, target = -1;
    LivingEntity best = Config.mightThreat() ? lookedAt(p) : null;   // the server skips the scan when the threat word is switched off
    if (best != null) {
      target = best.getId();
      targetPower = Might.powerLevel(best);
      reading = Might.threat(power, targetPower);
    }
    return new Pulse(
        Web.level(p), power, Might.tier(power), (int) Math.round(p.getMaxHealth()),
        (int) Math.round(p.getAttributeValue(Attributes.ATTACK_DAMAGE) * 10),
        (int) Math.round(p.getAttributeValue(Attributes.ATTACK_SPEED) * 100),
        Might.stridePercent(p),
        (int) Math.round(100 * (1 - take)), (int) Math.round(100 * Math.min(1, st.crit())), (int) Math.round(100 * st.steal()),
        (int) Math.round(st.regen() * 10), target, targetPower, reading);
  }

  /** Sends the pulse when the sheet changed, the target changed, a force was asked for, or five seconds passed. */
  static void send(ServerPlayer p, boolean force) {
    if (p.connection == null || !p.connection.hasChannel(Pulse.TYPE)) return;
    var now = build(p);
    var old = SENT.get(p.getUUID());
    long time = p.level().getGameTime();
    if (!force && old != null && old.pulse.sheet().equals(now.sheet()) && old.target == now.target() && time - old.at < 100) return;
    SENT.put(p.getUUID(), new Sent(now, now.target(), time));
    PacketDistributor.sendToPlayer(p, now);
  }
}
