package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.NemesisData.Rec;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Grafts (docs/NEMESIS.md "Grafts"): when a player fells a Nemesis they may take one of its traits into their own blood. The trait arrives
 * whole: its strength <em>and</em> its weakness. Every living Nemesis of the dead one's clan smells it on the bearer and hits harder. One
 * graft at a time; a new one replaces the old; it can be torn out. The offer is a line of chat with a clickable choice (no screen), answered by
 * {@code /noctis graft take <trait>} within five minutes of the kill.
 *
 * <p>A graft is one number in the progression compound ({@code graft}: bloc x 12 + trait + 1), so it survives death and relog; the offer is
 * kept in memory only. Everything runs from events (and a once a second tick for the conditional ones).
 */
final class Graft {
  private Graft() {}

  /** What a graft gives. */
  enum Perk {
    DRINK(T.n("heal 5% of your blade damage")),
    SLIP(T.n("sneak while sprinting to slip forward")),
    MEND(T.n("slowly mend while in the dark")),
    ROOTED(T.n("take half knockback")),
    FIREPROOF(T.n("shrug off most fire")),
    AMBUSH(T.n("20% more damage in the dark")),
    FURY(T.n("20% more damage below half health")),
    PRIDE(T.n("15% more damage to foes less hale than you")),
    FEAST(T.n("each kill adds 4% damage for 20 s, up to 20%")),
    PACK(T.n("two spirit wolves answer when you drop below 40% health")),
    HIDE(T.n("12% less damage from blows")),
    LONE(T.n("20% more damage when a single foe stands near")),
    SWIFT(T.n("10% faster stride")),
    BLEED(T.n("your blade leaves a bleeding wound")),
    BRAND(T.n("your blade sets the foe alight")),
    SHOT(T.n("25% more damage with bolts and arrows")),
    CLEAN(T.n("poison cannot hold you"));

    final String text;

    Perk(String t) {
      text = t;
    }
  }

  /** What a graft costs. */
  enum Flaw {
    VENOM(T.n("no graft healing while poisoned or withering")),
    DAZE(T.n("slipping leaves you slow for a moment")),
    SUN(T.n("15% less damage in open daylight")),
    FROST(T.n("40% more damage from cold")),
    FLAME(T.n("30% more damage from fire")),
    SILVER(T.n("Order hunters cut you 25% deeper")),
    HEAT(T.n("slow in the Nether and in deserts")),
    HEAVY(T.n("8% slower stride")),
    CLOSE(T.n("12% less damage with your blade")),
    BRITTLE(T.n("12% more damage from magic"));

    final String text;

    Flaw(String t) {
      text = t;
    }
  }

  record Def(Perk perk, Flaw flaw) {}

  private static Def d(Perk p, Flaw f) {
    return new Def(p, f);
  }

  /** [bloc][trait], in the order of {@link NemesisTraits#POOL}. Every trait grafts. */
  static final Def[][] TABLE = {
    {d(Perk.DRINK, Flaw.VENOM), d(Perk.SLIP, Flaw.DAZE), d(Perk.MEND, Flaw.SUN), d(Perk.ROOTED, Flaw.FROST), d(Perk.FIREPROOF, Flaw.SILVER),
        d(Perk.SHOT, Flaw.BRITTLE), d(Perk.SWIFT, Flaw.BRITTLE), d(Perk.PRIDE, Flaw.BRITTLE), d(Perk.FEAST, Flaw.HEAVY), d(Perk.PACK, Flaw.FLAME),
        d(Perk.LONE, Flaw.CLOSE), d(Perk.AMBUSH, Flaw.SUN)},
    {d(Perk.FURY, Flaw.BRITTLE), d(Perk.PACK, Flaw.HEAVY), d(Perk.HIDE, Flaw.FLAME), d(Perk.MEND, Flaw.SUN), d(Perk.SWIFT, Flaw.HEAT),
        d(Perk.PRIDE, Flaw.SILVER), d(Perk.SHOT, Flaw.CLOSE), d(Perk.HIDE, Flaw.HEAVY), d(Perk.FEAST, Flaw.VENOM), d(Perk.LONE, Flaw.BRITTLE),
        d(Perk.PACK, Flaw.CLOSE), d(Perk.BLEED, Flaw.VENOM)},
    {d(Perk.BRAND, Flaw.FLAME), d(Perk.PRIDE, Flaw.CLOSE), d(Perk.HIDE, Flaw.HEAVY), d(Perk.MEND, Flaw.HEAT), d(Perk.SLIP, Flaw.DAZE),
        d(Perk.SHOT, Flaw.CLOSE), d(Perk.ROOTED, Flaw.HEAVY), d(Perk.BRAND, Flaw.SUN), d(Perk.FEAST, Flaw.BRITTLE), d(Perk.CLEAN, Flaw.FROST),
        d(Perk.LONE, Flaw.HEAVY), d(Perk.DRINK, Flaw.VENOM)}
  };

  static final double SMELL = 1.2;
  static final long OFFER_TICKS = 6000;

  record Offer(Component name, int bloc, int faction, int mask, long until) {}

  private static final Map<UUID, Offer> OFFERS = new HashMap<>();
  private static final Map<UUID, long[]> FEAST = new HashMap<>();
  private static final Map<UUID, Long> READY = new HashMap<>();
  private static final Map<UUID, Boolean> SNEAK = new HashMap<>();
  private static final Map<UUID, Long> SPRINTED = new HashMap<>();

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.bus.api.EventPriority.HIGH, LivingDeathEvent.class, Graft::died);
    bus.addListener(Graft::incoming);
    bus.addListener((net.neoforged.neoforge.event.entity.living.LivingKnockBackEvent k) -> {
      if (k.getEntity() instanceof ServerPlayer p && has(p, Perk.ROOTED)) k.setStrength(k.getStrength() * .5f);
    });
    bus.addListener(Graft::outgoing);
    bus.addListener(LivingDamageEvent.Post.class, Graft::dealt);
    bus.addListener(PlayerTickEvent.Post.class, Perf.w("Graft.tick", Graft::tick));
    bus.addListener(net.neoforged.neoforge.event.RegisterCommandsEvent.class, Graft::commands);
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent e) -> {
      var id = e.getEntity().getUUID();
      OFFERS.remove(id);
      FEAST.remove(id);
      READY.remove(id);
      SNEAK.remove(id);
      SPRINTED.remove(id);
    });
  }

  // ------------------------------------------------------------------ the state

  /** The graft a character carries, or null. */
  static Def of(ServerPlayer p) {
    int g = Progress.geti(p, "graft") - 1;
    return g < 0 || g >= 36 || get(p, "path") == 0 ? null : TABLE[g / 12][g % 12];
  }

  static boolean has(ServerPlayer p, Perk k) {
    var d = of(p);
    return d != null && d.perk == k;
  }

  static boolean bears(ServerPlayer p, Flaw f) {
    var d = of(p);
    return d != null && d.flaw == f;
  }

  static int faction(ServerPlayer p) {
    return of(p) == null ? -1 : Progress.geti(p, "graftF") - 1;
  }

  static Component describe(Def d) {
    return T.tr("§a%s §7• §c%s", T.tr(d.perk.text), T.tr(d.flaw.text));
  }

  // ------------------------------------------------------------------ the kill and the offer

  /** Runs before the Nemesis engine settles the death, so the record is still whole. */
  static void died(LivingDeathEvent e) {
    if (!(e.getEntity() instanceof Mob m) || m.level().isClientSide() || !(e.getSource().getEntity() instanceof ServerPlayer p) || get(p, "path") == 0) return;
    if (m.getPersistentData().getStringOr("noctisNemesis", "").isEmpty()) return;
    var server = p.level().getServer();
    var rec = Nemesis.bodyOf(Nemesis.data(server), m);
    if (rec != null) offer(p, rec);
  }

  static void offer(ServerPlayer p, Rec n) {
    if (n.traits == 0) return;
    OFFERS.put(p.getUUID(), new Offer(Nemesis.plain(n), n.bloc(), n.faction, n.traits, now(p) + OFFER_TICKS));
    say(p, T.tr("§5✦ The blood of %s is still warm. Take one of its strengths, flaw and all?", Nemesis.plain(n)));
    for (int i : NemesisTraits.of(n.traits)) {
      var t = NemesisTraits.POOL[n.bloc()][i];
      var cmd = "/noctis graft take " + i;
      say(p, Component.empty().append(T.tr("§d[Graft %s] ", T.tr(t.name()))).append(describe(TABLE[n.bloc()][i]))
          .withStyle(s -> s.withClickEvent(new ClickEvent.RunCommand(cmd)).withHoverEvent(new HoverEvent.ShowText(T.tr(t.perk())))));
    }
  }

  static boolean take(ServerPlayer p, int trait) {
    var o = OFFERS.get(p.getUUID());
    if (o == null || o.until < now(p) || trait < 0 || trait >= NemesisTraits.COUNT || (o.mask & (1 << trait)) == 0 || get(p, "path") == 0) {
      say(p, T.tr("§7There is no such blood left to take."));
      return false;
    }
    OFFERS.remove(p.getUUID());
    Progress.seti(p, "graft", o.bloc * 12 + trait + 1);
    Progress.seti(p, "graftF", o.faction + 1);
    say(p, T.tr("§d✦ You carry the %s of %s now: %s", T.tr(NemesisTraits.POOL[o.bloc][trait].name()), o.name, describe(TABLE[o.bloc][trait])));
    say(p, T.tr("§7Its clan will smell it on you."));
    var l = p.level();
    l.playSound(null, p.blockPosition(), Sounds.get("art.blood_impact"), SoundSource.PLAYERS, 1, .6f);
    SpellKit.begin();
    SpellKit.dust(l, SpellKit.tint(0x8a0018, 2f), p.getX(), p.getY() + 1, p.getZ(), 60, .5, .9, .5, .05);
    Progress.dirty(p);
    return true;
  }

  static void drop(ServerPlayer p) {
    if (of(p) == null) return;
    Progress.seti(p, "graft", 0);
    Progress.seti(p, "graftF", 0);
    say(p, T.tr("§7The graft is torn out."));
  }

  static void commands(net.neoforged.neoforge.event.RegisterCommandsEvent e) {
    var root = net.minecraft.commands.Commands.literal("noctis").then(net.minecraft.commands.Commands.literal("graft")
        .executes(c -> {
          var p = c.getSource().getPlayerOrException();
          var d = of(p);
          if (d == null) say(p, T.tr("§7You carry no graft. Fell a Nemesis and take one."));
          else say(p, describe(d));
          return 1;
        })
        .then(net.minecraft.commands.Commands.literal("take").then(net.minecraft.commands.Commands.argument("trait", com.mojang.brigadier.arguments.IntegerArgumentType.integer(0, 11))
            .executes(c -> take(c.getSource().getPlayerOrException(), com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(c, "trait")) ? 1 : 0)))
        .then(net.minecraft.commands.Commands.literal("remove").executes(c -> {
          drop(c.getSource().getPlayerOrException());
          return 1;
        })));
    e.getDispatcher().register(root);
  }

  // ------------------------------------------------------------------ the effects

  private static boolean dark(ServerPlayer p) {
    return !p.level().isBrightOutside() || Bloodline.dark(p);
  }

  private static boolean poisoned(ServerPlayer p) {
    return p.hasEffect(MobEffects.POISON) || p.hasEffect(MobEffects.WITHER);
  }

  private static boolean blade(net.minecraft.world.damagesource.DamageSource s, ServerPlayer p) {
    return s.is(DamageTypes.PLAYER_ATTACK) && s.getDirectEntity() == p;
  }

  private static boolean shot(net.minecraft.world.damagesource.DamageSource s, ServerPlayer p) {
    return s.is(DamageTypeTags.IS_PROJECTILE) && s.getDirectEntity() != null && s.getDirectEntity() != p;
  }

  /** The multiplier a graft puts on a blow the bearer deals. Pure enough for the tests. */
  static float dealtFactor(ServerPlayer p, LivingEntity t, boolean blade, boolean shot) {
    var g = of(p);
    if (g == null) return 1;
    float k = 1;
    switch (g.perk) {
      case AMBUSH -> {
        if (dark(p)) k *= 1.2f;
      }
      case FURY -> {
        if (p.getHealth() < p.getMaxHealth() * .5f) k *= 1.2f;
      }
      case PRIDE -> {
        if (p.getHealth() / p.getMaxHealth() > t.getHealth() / t.getMaxHealth()) k *= 1.15f;
      }
      case FEAST -> {
        var f = FEAST.get(p.getUUID());
        if (f != null && f[1] > now(p)) k *= 1 + .04f * f[0];
      }
      case LONE -> {
        if (SpellKit.foes(p, p.position(), 8, 3).size() <= 1) k *= 1.2f;
      }
      case SHOT -> {
        if (shot) k *= 1.25f;
      }
      default -> {}
    }
    if (g.flaw == Flaw.CLOSE && blade) k *= .88f;
    if (g.flaw == Flaw.SUN && p.level().isBrightOutside() && p.level().canSeeSky(p.blockPosition())) k *= .85f;
    return k;
  }

  static void outgoing(LivingIncomingDamageEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getEntity() == p || of(p) == null) return;
    var src = e.getSource();
    float k = dealtFactor(p, e.getEntity(), blade(src, p), shot(src, p));
    if (k != 1) e.setAmount(e.getAmount() * k);
  }

  static void incoming(LivingIncomingDamageEvent e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || e.getSource().is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return;
    var g = of(p);
    var src = e.getSource();
    var a = src.getEntity();
    // the clan of the dead smells it
    if (g != null && a instanceof Mob m && Nemesis.factionOf(m) == faction(p) && !m.getPersistentData().getStringOr("noctisNemesis", "").isEmpty())
      e.setAmount((float) (e.getAmount() * SMELL));
    if (g == null) return;
    float k = 1;
    boolean fire = src.is(DamageTypeTags.IS_FIRE), cold = src.is(DamageTypeTags.IS_FREEZING), magic = src.is(DamageTypeTags.BYPASSES_ARMOR) && a != null;
    if (g.perk == Perk.FIREPROOF && fire) k *= .25f;
    if (g.perk == Perk.HIDE && a instanceof LivingEntity && !magic) k *= .88f;
    if (g.flaw == Flaw.FLAME && fire) k *= 1.3f;
    if (g.flaw == Flaw.FROST && cold) k *= 1.4f;
    if (g.flaw == Flaw.BRITTLE && magic) k *= 1.12f;
    if (g.flaw == Flaw.SILVER && a instanceof LivingEntity l && Nemesis.factionOf(l) >= 0 && WorldBrain.bloc(Nemesis.factionOf(l)) == 2) k *= 1.25f;
    if (k != 1) e.setAmount(e.getAmount() * k);
  }

  static void dealt(LivingDamageEvent.Post e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0 || e.getEntity() == p || !blade(e.getSource(), p)) return;
    var g = of(p);
    if (g == null) return;
    var t = e.getEntity();
    if (g.perk == Perk.DRINK && !(g.flaw == Flaw.VENOM && poisoned(p)) && !poisoned(p))
      p.heal((float) Math.min(e.getHealthDamage() * Might.virtualScale(t) * .05, p.getMaxHealth() * .03));
    if (g.perk == Perk.BLEED) buff(t, MobEffects.WITHER, 60, 0);
    if (g.perk == Perk.BRAND) t.igniteForSeconds(3);
  }

  /** A kill feeds the feast. */
  static void kill(ServerPlayer p) {
    if (!has(p, Perk.FEAST)) return;
    var f = FEAST.computeIfAbsent(p.getUUID(), k -> new long[2]);
    f[0] = f[1] > now(p) ? Math.min(5, f[0] + 1) : 1;
    f[1] = now(p) + 400;
  }

  static void slip(ServerPlayer p) {
    var g = of(p);
    if (g == null || g.perk != Perk.SLIP || READY.getOrDefault(p.getUUID(), 0L) > now(p)) return;
    READY.put(p.getUUID(), now(p) + 160);
    var at = p.position();
    SpellKit.begin();
    SpellKit.dust(p.level(), ParticleTypes.LARGE_SMOKE, at.x, at.y + 1, at.z, 16, .3, .5, .3, .02);
    SpellKit.lunge(p, 5);
    p.level().playSound(null, p.blockPosition(), Sounds.get("art.shadowstep"), SoundSource.PLAYERS, .8f, 1.2f);
    if (g.flaw == Flaw.DAZE) buff(p, MobEffects.SLOWNESS, 30, 1);
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || get(p, "path") == 0 || Progress.geti(p, "graft") == 0) return;
    var id = p.getUUID();
    if (p.isSprinting()) SPRINTED.put(id, now(p));
    boolean sneak = p.isShiftKeyDown();
    if (sneak && !SNEAK.getOrDefault(id, false) && now(p) - SPRINTED.getOrDefault(id, -1000L) <= Verbs.SPRINT_GRACE) slip(p);
    SNEAK.put(id, sneak);
    if (p.tickCount % 20 == 9) second(p);
  }

  /** The once a second part: the standing effects. */
  static void second(ServerPlayer p) {
    var g = of(p);
    if (g == null) return;
    if (g.perk == Perk.MEND && dark(p) && !poisoned(p) && p.getHealth() < p.getMaxHealth()) p.heal(p.getMaxHealth() * .004f);
    if (g.perk == Perk.CLEAN) p.removeEffect(MobEffects.POISON);
    if (g.perk == Perk.SWIFT) buff(p, MobEffects.SPEED, 30, 0);
    if (g.flaw == Flaw.HEAVY) buff(p, MobEffects.SLOWNESS, 30, 0);
    if (g.flaw == Flaw.HEAT && (p.level().dimension() == net.minecraft.world.level.Level.NETHER
        || p.level().getBiome(p.blockPosition()).value().getBaseTemperature() >= 1.5f)) buff(p, MobEffects.SLOWNESS, 30, 0);
    if (g.perk == Perk.PACK && p.getHealth() < p.getMaxHealth() * .4f && READY.getOrDefault(p.getUUID(), 0L) <= now(p)) {
      READY.put(p.getUUID(), now(p) + 1200);
      for (int i = 0; i < 2; i++) Minions.spawn(p, "spirit_wolf", i, 2, 240, 1f);
      p.sendOverlayMessage(T.tr("§dThe grafted blood calls the pack"));
    }
  }
}
