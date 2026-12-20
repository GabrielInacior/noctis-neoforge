package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;

/**
 * The Callings: what a character becomes by leaning on one spoke of the Blood Web. A spoke has three tiers, reached when
 * {@link #FROM} of its nodes are taken (hubs, minors, notables, boons and keystone; the pact core and the art seals do not
 * count). Each tier is a rule, not a number: it turns a state the fight already has (bleeding foes, a kill, a foe that
 * has not seen you, energy, the dark) into damage or safety. Totals are cached with the stats in {@link Web#totals}.
 * Server side only; the screen reads {@link #tier} from the synced nodes and {@link #name}/{@link #text} for words.
 */
final class Callings {
  private Callings() {}

  /** Nodes of a spoke taken for tier 1, 2 and 3. A focused build has two spokes at tier 3 near level 90. */
  static final int[] FROM = {5, 12, 22};

  static final String[][] NAME = {
    {T.n("Second Wind"), T.n("Thick Skin"), T.n("Red Tide")},
    {T.n("Butcher"), T.n("Momentum"), T.n("Carnage")},
    {T.n("Hunter's Eye"), T.n("First Blood"), T.n("Steady Hand")},
    {T.n("Open Palm"), T.n("Overcharge"), T.n("Wellspring")},
    {T.n("Stance"), T.n("Plate"), T.n("Oath Thorns")},
    {T.n("Ambusher"), T.n("Slipstream"), T.n("Night's Edge")}
  };

  static final String[][] TEXT = {
    {T.n("Health regeneration doubles below half health."), T.n("Take 5% less damage."), T.n("Kills heal 5% of your maximum health.")},
    {T.n("Deal 10% more damage to bleeding creatures."), T.n("Each kill adds 6% damage for 8 seconds, up to five kills."), T.n("Critical hits make the creature bleed.")},
    {T.n("Deal 10% more damage to creatures more than 8 blocks away."), T.n("Deal 20% more damage to a creature at full health."), T.n("Gain 8% critical chance.")},
    {T.n("Cooldowns recover 4% faster."), T.n("Arts deal 10% more damage while your energy is above half."), T.n("Gain 15% more energy from every source.")},
    {T.n("Gain 15% knockback resistance."), T.n("Armor from the Web counts 12% more."), T.n("Attackers take 15% of the damage you take.")},
    {T.n("Deal 12% more damage to creatures that are not looking at you."), T.n("Gain 4% movement speed and 1.5% lifesteal."), T.n("Deal 20% more damage while invisible, sneaking or in the dark.")}
  };

  /** Highest tier of a spoke, 0 to 3, from the nodes taken. */
  static int tier(Player p, int spoke) {
    return Web.totals(p).tier()[spoke];
  }

  /** Tier from a count of nodes. */
  static int tierOf(int taken) {
    int t = 0;
    for (int need : FROM) if (taken >= need) t++;
    return t;
  }

  static String name(int spoke, int tier) {
    return NAME[spoke][tier - 1];
  }

  static String text(int spoke, int tier) {
    return TEXT[spoke][tier - 1];
  }

  /** Damage a player deals: every calling that turns a state of the fight into damage. */
  static float damage(ServerPlayer p, LivingEntity target, float amount, boolean art, boolean ranged, boolean crit) {
    var t = Web.totals(p).tier();
    if (t[1] >= 1 && target.getPersistentData().getLongOr("noctisBleed", 0) > target.level().getGameTime()) amount *= 1.1f;
    if (t[1] >= 2) amount *= 1 + .06f * momentum(p);
    if (t[2] >= 1 && p.distanceTo(target) > 8) amount *= 1.1f;
    if (t[2] >= 2 && target.getHealth() >= target.getMaxHealth()) amount *= 1.2f;
    if (t[3] >= 2 && art && get(p, "power") * 2 > Noctis.cap(p)) amount *= 1.1f;
    if (t[5] >= 1 && !(target instanceof Mob m && m.getTarget() == p)) amount *= 1.12f;
    if (t[5] >= 3 && (p.isInvisible() || p.isCrouching() || p.level().getMaxLocalRawBrightness(p.blockPosition()) <= 4)) amount *= 1.2f;
    if (t[1] >= 3 && crit) target.getPersistentData().putLong("noctisBleed", target.level().getGameTime() + 80);
    if (t[1] >= 3 && crit) target.getPersistentData().putString("noctisBleedBy", p.getStringUUID());
    return amount;
  }

  /** Extra critical chance, in percent. */
  static double crit(Player p) {
    return tier(p, 2) >= 3 ? 8 : 0;
  }

  /** Damage a player takes. */
  static float taken(ServerPlayer p, DamageSource source, float amount) {
    if (tier(p, 0) >= 2) amount *= .95f;
    if (tier(p, 4) >= 3 && !source.is(DamageTypes.THORNS) && source.getEntity() instanceof LivingEntity attacker && attacker != p && amount > 0)
      attacker.hurtServer(p.level(), p.damageSources().thorns(p), amount * .15f);
    return amount;
  }

  static void killed(ServerPlayer p) {
    var t = Web.totals(p).tier();
    if (t[0] >= 3) p.heal(p.getMaxHealth() * .05f);
    if (t[1] >= 2) {
      int stacks = Math.min(5, momentum(p) + 1);
      data(p).putInt("momentum", stacks);
      data(p).putLong("momentumEnd", now(p) + 160);
    }
  }

  /** Stacks of Momentum still running. */
  static int momentum(ServerPlayer p) {
    return data(p).getLongOr("momentumEnd", 0) > now(p) ? get(p, "momentum") : 0;
  }

  /** Regeneration per second, after Second Wind. */
  static double regen(Player p, double regen) {
    return tier(p, 0) >= 1 && p.getHealth() < p.getMaxHealth() * .5f ? regen * 2 : regen;
  }

  static double knockback(Player p) {
    return tier(p, 4) >= 1 ? 15 : 0;
  }

  static double armor(Player p, double armor) {
    return tier(p, 4) >= 2 ? armor * 1.12 : armor;
  }

  static double speed(Player p) {
    return tier(p, 5) >= 2 ? 4 : 0;
  }

  static double lifesteal(Player p) {
    return tier(p, 5) >= 2 ? 1.5 : 0;
  }

  static double cooldown(Player p) {
    return tier(p, 3) >= 1 ? 4 : 0;
  }

  static double energy(Player p) {
    return tier(p, 3) >= 3 ? 15 : 0;
  }

  /** One line per spoke the build leans on, for the Web screen: "Might II: Momentum". */
  static java.util.List<String> lines(int[] tier) {
    var out = new java.util.ArrayList<String>();
    for (int s = 0; s < 6; s++) if (tier[s] > 0) out.add(TC.s(Web.SPOKES[s]) + " " + "I".repeat(tier[s]) + ": " + TC.s(name(s, tier[s])));
    return out;
  }
}
