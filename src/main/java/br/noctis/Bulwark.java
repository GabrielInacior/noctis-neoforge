package br.noctis;

import static br.noctis.Noctis.*;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;

/**
 * The Guard spoke of the Blood Web does something no number of the vanilla armour attribute can (docs/MIGHT.md "The Guard spoke").
 * Vanilla armour stops at 30 and magic ignores it, so a Guard build used to be strictly beaten by a Might and Arcana one. Two rules,
 * both scaled by the share of the Guard spoke a character owns (full at {@link #GUARD_NODES} nodes):
 * <ul>
 * <li><b>Warded Plate</b>: part of the worn armour turns blows that armour cannot stop (magic, a boss's spells).</li>
 * <li><b>Grit</b>: every blow taken from a creature adds a stack (up to {@link #GRIT_MAX}, {@link #GRIT_TICKS} ticks, refreshed by each new
 * one) and every stack adds to all the damage the character deals. Standing in the fight is the build.</li>
 * </ul>
 * Both fail against a foe more than {@link #OUTMATCH} levels above the character: nobody holds a line against that. The first
 * {@link #FLOOR_NODES} Guard nodes give nothing, and the two rules only wake while the Guard spoke is deeper than the Arcana spoke (or complete), so a
 * character who only walked through the spoke on the way to its arts does not have them by accident.
 * All constants are plain literals so tools/might_sim.py reads them.
 */
final class Bulwark {
  private Bulwark() {}

  static final double WARD_PER_ARMOR = .0045;
  static final double WARD_CAP = .135;
  static final double GRIT_PER = .03;
  static final int GRIT_MAX = 5;
  static final int GRIT_TICKS = 120;
  static final int GUARD_NODES = 20;
  static final int FLOOR_NODES = 6;
  static final int SPOKE_COMPLETE = 29;
  static final int OUTMATCH = 10;

  /** How much of the two rules a character owns: 0 with no Guard node, 1 from {@link #GUARD_NODES} nodes. */
  static double share(int nodes) {
    return Math.clamp((nodes - FLOOR_NODES) / (double) (GUARD_NODES - FLOOR_NODES), 0, 1);
  }

  /** Share of an armour-ignoring blow the plate turns. */
  static double ward(double armor, int nodes) {
    return Math.min(WARD_CAP, Math.max(0, armor) * WARD_PER_ARMOR) * share(nodes);
  }

  /** Extra damage dealt with this many stacks. */
  static double grit(int stacks, int nodes) {
    return GRIT_PER * Math.clamp(stacks, 0, GRIT_MAX) * share(nodes);
  }

  static int nodes(ServerPlayer p) {
    if (get(p, "path") == 0) return 0;
    var spoke = Web.totals(p).spoke();
    return counted(spoke[4], spoke[3]);
  }

  /** The Guard nodes that count: none while the Arcana spoke is as deep or deeper, unless the Guard spoke is complete. */
  static int counted(int guard, int arcana) {
    return guard > arcana || guard >= SPOKE_COMPLETE ? guard : 0;
  }

  /** The Blood Level a foe stands for: a Dread's table level, a Sovereign's gate, a scaled mob's zone, 0 when it has none. */
  static int foeLevel(net.minecraft.world.entity.Entity e) {
    if (e instanceof Dread.Boss b) return Dread.LEVEL[b.kind()];
    if (Sovereigns.boss(e) > 0) return e.level().dimension() == Gehena.KEY ? Noctis.GEHENA_KINGS : Noctis.STAGE_3;
    return e.getPersistentData().getIntOr("mightZone", 0);
  }

  static boolean outmatched(ServerPlayer p, net.minecraft.world.entity.Entity foe) {
    return foeLevel(foe) - Web.level(p) > OUTMATCH;
  }

  private record Stacks(int n, long until) {}

  private static final Map<UUID, Stacks> GRIT = new ConcurrentHashMap<>();

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Bulwark::incoming);
    bus.addListener(Bulwark::outgoing);
    bus.addListener(LivingDamageEvent.Post.class, Bulwark::taken);
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent e) -> GRIT.remove(e.getEntity().getUUID()));
  }

  static int stacks(ServerPlayer p) {
    var s = GRIT.get(p.getUUID());
    return s == null || s.until < now(p) ? 0 : s.n;
  }

  static void incoming(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || get(p, "path") == 0) return;
    var src = e.getSource();
    if (!src.is(DamageTypeTags.BYPASSES_ARMOR) || src.is(DamageTypeTags.BYPASSES_INVULNERABILITY) || !(src.getEntity() instanceof LivingEntity a) || outmatched(p, a)) return;
    double w = ward(p.getAttributeValue(Attributes.ARMOR), nodes(p));
    if (w > 0) e.setAmount((float) (e.getAmount() * (1 - w)));
  }

  static void outgoing(LivingIncomingDamageEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getEntity() == p) return;
    int n = stacks(p);
    if (n > 0 && !outmatched(p, e.getEntity())) e.setAmount((float) (e.getAmount() * (1 + grit(n, nodes(p)))));
  }

  static void taken(LivingDamageEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || get(p, "path") == 0 || e.getHealthDamage() <= 0) return;
    if (!(e.getSource().getEntity() instanceof LivingEntity a) || a == p || nodes(p) <= 0) return;
    add(p);
  }

  /** One more stack of Grit; a telegraph when it reaches the top. */
  static void add(ServerPlayer p) {
    int was = stacks(p), n = Math.min(GRIT_MAX, was + 1);
    GRIT.put(p.getUUID(), new Stacks(n, now(p) + GRIT_TICKS));
    if (n == GRIT_MAX && was < GRIT_MAX) {
      var l = p.level();
      l.playSound(null, p.blockPosition(), SoundEvents.ANVIL_LAND, SoundSource.PLAYERS, .25f, 1.6f);
      l.sendParticles(ParticleTypes.ENCHANTED_HIT, p.getX(), p.getY() + 1, p.getZ(), 16, .4, .5, .4, .1);
      p.sendOverlayMessage(T.tr("§bGrit at its height"));
    }
  }
}
