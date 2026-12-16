package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.server.level.ServerPlayer;

/**
 * Energy that arrives on its own. Before this, only kills, bites and relics filled the bar, so a
 * werewolf who had not fought yet could never afford a form. Every pact now has a baseline that
 * suits it, and gear, runes, accessories and the Blood Web add to it from {@link GearEnergy}.
 *
 * <p>Per minute, before multipliers from the Web and accessories: a vampire is nourished by
 * darkness (8, and 3 in daylight), a werewolf by the moon and the wild (18 at night, 8 by day,
 * +10 in beast form), a hunter by discipline (12, 16 while holding a weapon of their craft).
 */
final class PassiveEnergy {
  private PassiveEnergy() {}

  /** Called once a second for every player with a pact. */
  static void tick(ServerPlayer p) {
    int f = get(p, "path");
    if (f == 0 || p.isSpectator() || !p.isAlive()) return;
    var l = p.level();
    boolean night = !l.isBrightOutside() || l.dimension().equals(Gehena.KEY);
    double perMinute =
        switch (f) {
          case 1 -> night || !l.canSeeSky(p.blockPosition()) ? 8 : 3;
          case 2 -> (night ? 18 : 8) + (active(p, "end") ? 10 : 0);
          default -> p.getMainHandItem().isEmpty() ? 12 : 16;
        };
    double perSecond = perMinute / 60.0 + GearEnergy.energyRegen(p);
    GearEnergy.give(p, perSecond);
  }
}
