package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.npc.villager.Villager;

/** Personal debts are stored separately from the three historic pact scores. */
final class OathStanding {
  static final int[] PATRONS = {0, 4, 8, 2, 1, 3, 6, 10, 12};

  static int standing(ServerPlayer p, int line) {
    int base = Clans.rep(p, Bloodline.pact(line));
    return Math.clamp(
        base + get(p, "oath_" + Bloodline.LINES[line].id()) + (Bloodline.line(p) == line ? 10 : 0),
        -100,
        100);
  }

  static int worst(ServerPlayer p, int pact) {
    int result = 100;
    for (int line : Bloodline.linesOf(pact)) result = Math.min(result, standing(p, line));
    return result;
  }

  static void change(ServerPlayer p, int line, int amount) {
    String key = "oath_" + Bloodline.LINES[line].id();
    put(p, key, Math.clamp(get(p, key) + amount, -200, 200));
  }

  static long pack(ServerPlayer p, int start, int count) {
    long bits = 0;
    for (int i = 0; i < count; i++) bits |= (long) (standing(p, start + i) + 100) << (8 * i);
    return bits;
  }

  static void kill(ServerPlayer p, LivingEntity dead) {
    if (dead instanceof Denizens.Denizen citizen) {
      int line = PATRONS[citizen.faction()];
      change(p, line, -32);
      say(p, T.tr("§c%s  −32 • Killing a resident", Bloodline.LINES[line].title()));
    } else if (dead instanceof Villager) {
      change(p, 8, -18);
      change(p, 7, -9);
      change(p, 6, 3);
      say(p, T.tr("§cDawn Order −18 • Thornhide −9"));
    } else if (dead instanceof Fiends.Fiend foe && !active(p, "oathHunt")) {
      int index =
          switch (Fiends.KINDS[foe.kind].trick().name()) {
            case "SHOOT", "BURN" -> 9;
            case "LEAP", "CHARGE" -> 5;
            case "SHRIEK", "BLINK" -> 11;
            default -> Math.floorMod(foe.kind, 12);
          };
      change(p, index, 2);
      data(p).putLong("oathHunt", now(p) + 200);
      p.sendOverlayMessage(
          T.tr("§a%s +2  ·  Bounty", Bloodline.LINES[index].title()));
    }
  }

  static void fed(ServerPlayer p, LivingEntity victim) {
    if (victim instanceof Villager) {
      int severity = Veil.witnesses(p, victim) > 0 ? 12 : 4;
      change(p, 8, -severity);
      change(p, 9, -severity / 2);
      change(p, 1, 2);
      say(p, T.tr("§cDawn Order −%s • Gunwardens −%s §a• Strigoi +2", severity, severity / 2));
    }
  }
}
