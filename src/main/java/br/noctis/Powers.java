package br.noctis;

import static br.noctis.Noctis.*;
import static net.minecraft.world.effect.MobEffects.*;

import java.util.*;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.*;

final class Powers {
  static final String[][] NAMES = {
    {},
    {T.n("Blood Tide"), T.n("Night Rush"), T.n("Gloom"), T.n("Crimson Ward"), T.n("Soul Harvest")},
    {T.n("Rending Howl"), T.n("Pounce"), T.n("Frost Roar"), T.n("Iron Hide"), T.n("Moonquake")},
    {T.n("Sunburst"), T.n("Wind Step"), T.n("Inquest"), T.n("Sanctuary"), T.n("Judgment")}
  };
  static final String[][] INFO = {
    {},
    {
      T.n("A crest of blood sweeps 13 blocks, piercing everything for 9 damage and leaving it bleeding. Heal 1.5 per foe."),
      T.n("Dash 9 blocks through shadow, cutting everything in your path for 8 damage. Untouchable for a moment."),
      T.n("A pool of shadow where you aim for 7s: foes inside are weakened, slowed and shrouded. Blood and shadow hit the shrouded for 40% more."),
      T.n("A shell of blood for 8s: absorption, regeneration and 15% lifesteal, and a pulse that throws back what touches you."),
      T.n("Souls rise in a wide circle, then tear free for 12 damage each. Heal, gain absorption and 3 energy per kill.")
    },
    {
      T.n("A cone of sound for 7 damage that hurls monsters back, weakens them and makes them flee."),
      T.n("Leap to where you aim and land in a shockwave for 9 damage. Strength II for 4s."),
      T.n("A roar of winter within 8 blocks: 5 damage and a deep freeze. Frozen foes shatter under heavy blows."),
      T.n("Fur like iron for 8s: Resistance II, a ward, thorns and no knockback."),
      T.n("Mark the ground, then split it with three widening shocks, 10 to 14 damage by ring, that throw monsters skyward.")
    },
    {
      T.n("Hurl a ball of sunlight that bursts in holy fire for 8 damage, doubled against the undead."),
      T.n("Step through the air to where you aim, leaving a silver snare that bursts for 8 damage."),
      T.n("A sweep of lantern light reveals, weakens and marks every monster within 14 blocks. Night vision for you."),
      T.n("Hallow the ground for 8s: you and your allies mend inside it, and the unholy burn."),
      T.n("Draw a seal where you aim: a pillar of light falls on it for 17 damage and leaves the ground burning.")
    }
  };
  static final int[] COST = {10, 12, 15, 20, 32}, CD = {5, 7, 13, 22, 30};
  static final int[] ACTIVE = {-1, 8, 9, 10, 11};

  static boolean has(int bits, int i) {
    return i < 0 || (bits & (1 << i)) != 0;
  }

  static int cost(int tree, int i) {
    return COST[i] - (has(tree, 12) ? 2 : 0);
  }

  static int cooldown(int tree, int i) {
    return CD[i] - (has(tree, 13) ? 1 : 0) - (i > 0 && has(tree, 15 + i) ? CD[i] / 3 : 0);
  }

  static long delays(ServerPlayer p) {
    long val = 0;
    for (int i = 0; i < 5; i++)
      val |= (long) Math.clamp(data(p).getLongOr("cast" + i, 0) - now(p), 0, 1023) << (10 * i);
    return val;
  }

  static void cast(ServerPlayer p, int i) {
    int f = get(p, "path"), t = get(p, "tree");
    // Without a bloodline the blood has no school: no powers and no arts until an Oath is sworn.
    if (f != 0 && Bloodline.line(p) < 0) {
      Noctis.schoolless(p);
      return;
    }
    int lib = Arts.slot(p, i);
    if (lib >= 0 && f != 0 && !p.isSpectator() && p.isAlive()) {
      var art = Arts.ALL.get(lib);
      int price = Math.max(1, Math.round((Arts.cost(p, art) * Mastery.cost(p, art.id()) - Bloodline.artDiscount(p)) * Trinkets.artCost(p)));
      if (active(p, "cast" + i) || active(p, "lock") || get(p, "power") < price) {
        say(p, T.tr("§7Check your energy and cooldown."));
        return;
      }
      boolean cast;
      Mastery.begin(p, art);
      try {
        cast = Arts.cast(p, art);
      } finally {
        Mastery.end();
      }
      if (!cast) {
        say(p, T.tr("§7No target in sight."));
        return;
      }
      gain(p, -price);
      data(p).putLong("lock", now(p) + 10);
      data(p).putLong("cast" + i, now(p) + Math.round(20 * Arts.cooldown(p, art) * Web.cooldown(p) * Mastery.cooldown(p, art.id())));
      Mastery.gain(p, art, 1);
      // Equipped arts already dispatch their own shape. Do not overlay the innate slot effect.
      say(p, T.tr("§6✦ %s", art.title()));
      return;
    }
    if (f == 0 || p.isSpectator() || !p.isAlive() || !has(t, ACTIVE[i])) {
      say(p, T.tr("§7Learn this art in the Pact Menu."));
      return;
    }
    int price = Math.max(1, Math.round((cost(t, i) - Bloodline.artDiscount(p)) * Trinkets.artCost(p)));
    if (Web.keystone(p, 3) && get(p, "power") < price && p.getHealth() > (price - get(p, "power")) / 2f + 1) {
      // Overflow: pay the shortfall in blood.
      p.hurtServer(p.level(), p.damageSources().magic(), (price - get(p, "power")) / 2f);
      put(p, "power", price);
    }
    if (active(p, "cast" + i) || active(p, "lock") || get(p, "power") < price) {
      say(p, T.tr("§7Check your energy and cooldown."));
      return;
    }
    var l = p.level();
    // No target is needed: every power is a wave, dash, leap, ground spell or ward that works wherever it is cast.
    gain(p, -price);
    data(p).putLong("lock", now(p) + 10);
    data(p).putLong("cast" + i, now(p) + Math.round(20 * cooldown(t, i) * Web.cooldown(p)));
    Web.casting(p);
    if (has(t, 15)) p.heal(2);
    Ledger.fx(p, i);
    l.playSound(
        null,
        p.blockPosition(),
        Sounds.get("innate."+f+"."+i),
        SoundSource.PLAYERS,
        .65f,
        1.3f - i * .11f);
    var targets = Innate.cast(p, f, i, t);
    SpellCue.pact(p,f,i==4?SpellCue.Style.CROWN:SpellCue.Style.SIGIL);
    PactFx.power(p, f, i, targets);
    say(p, T.tr("§6✦ %s", T.tr(NAMES[f][i])));
  }
}
