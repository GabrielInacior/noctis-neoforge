package br.noctis;

import static br.noctis.Noctis.*;
import static net.minecraft.world.effect.MobEffects.*;

import java.util.*;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.*;
import net.minecraft.world.entity.monster.Monster;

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
      T.n("Drain 4 HP from nearby monsters. Heal up to 6 HP."),
      T.n("Surge ahead with slow falling and speed."),
      T.n("Weaken and slow nearby monsters."),
      T.n("Gain absorption and regeneration for 8s."),
      T.n("Drain 10 HP from monsters in a wide circle. Heal up to 10 HP.")
    },
    {
      T.n("Howl for 6 damage and repel nearby monsters."),
      T.n("Leap forward and gain Strength II for 4s."),
      T.n("Freeze nearby monsters in place for 5s."),
      T.n("Gain Resistance II and regeneration for 8s."),
      T.n("Slam the ground for 14 damage and throw monsters skyward.")
    },
    {
      T.n("Deal 5 damage and set nearby monsters ablaze."),
      T.n("Bound forward with speed and brief resistance."),
      T.n("Reveal and weaken nearby monsters for 12s."),
      T.n("Gain regeneration II and resistance for 8s."),
      T.n("Brand nearby monsters with light and deal 12 damage.")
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
    double r = (i == 4 ? 9 : i == 2 ? 8 : 5) + (has(t, 14) ? 2 : 0) + Bloodline.artReach(p);
    var targets =
        l.getEntitiesOfClass(
            Monster.class,
            p.getBoundingBox().inflate(r),
            m ->
                (Sovereigns.boss(m) > 0
                        || Clans.faction(m) == 0
                        || !Clans.friendly(Clans.faction(m), p))
                    && m.isAlive()
                    && m.distanceToSqr(p) <= r * r
                    && p.hasLineOfSight(m));
    targets.sort(Comparator.comparingDouble(m -> m.distanceToSqr(p)));
    if (targets.size() > 16) targets = targets.subList(0, 16);
    if (i % 2 == 0 && targets.isEmpty()) {
      say(p, T.tr("§7No monsters in sight."));
      return;
    }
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
    if (i == 1) {
      var v = p.getLookAngle();
      p.push(v.x * 1.15, f == 2 ? .72 : .35, v.z * 1.15);
      p.hurtMarked = true;
      buff(p, SLOW_FALLING, 70, 0);
      buff(p, SPEED, 80, 1);
      if (f == 2) buff(p, STRENGTH, 80, 1);
      if (f == 3) buff(p, RESISTANCE, 80, 0);
    } else if (i == 3) {
      buff(p, REGENERATION, 160, f == 3 ? 1 : 0);
      buff(p, f == 1 ? ABSORPTION : RESISTANCE, 160, f == 3 ? 0 : 1);
    } else {
      int hits = 0;
      for (var m : targets) {
        if (i == 2) {
          if (f == 3) buff(m, GLOWING, 240, 0);
          if (f != 2) buff(m, WEAKNESS, f == 3 ? 240 : 120, 1);
          if (f != 3) buff(m, SLOWNESS, 100, f == 2 ? 6 : 2);
        } else if (m.hurtServer(
            l,
            p.damageSources().playerAttack(p),
            i == 0 ? new int[] {0, 4, 6, 5}[f] : new int[] {0, 10, 14, 12}[f])) {
          hits++;
          if (f == 2) {
            var v = m.position().subtract(p.position()).normalize();
            m.push(v.x * .8, i == 0 ? .25 : .8, v.z * .8);
          }
          if (f == 3) {
            m.igniteForSeconds(i == 0 ? 3 : 6);
            if (i == 4) buff(m, GLOWING, 120, 0);
          }
        }
        l.sendParticles(
            f == 1 ? ParticleTypes.WITCH : f == 2 ? ParticleTypes.SNOWFLAKE : ParticleTypes.END_ROD,
            m.getX(),
            m.getEyeY(),
            m.getZ(),
            12,
            .35,
            .5,
            .35,
            .06);
      }
      if (f == 1 && hits > 0) p.heal(Math.min(i == 0 ? 6 : 10, hits * (i == 0 ? 2 : 4)));
    }
    SpellCue.pact(p,f,i==4?SpellCue.Style.CROWN:SpellCue.Style.SIGIL);
    PactFx.power(p, f, i, targets);
    say(p, T.tr("§6✦ %s", T.tr(NAMES[f][i])));
  }
}
