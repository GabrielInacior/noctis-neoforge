package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

/**
 * What the world remembers of a choice (docs/DIALOGUE_FLAGS.md, "Echoes"): the table tools/echo_data.py gives each remembered flag an owner
 * (a faction, or all vampires, werewolves or hunters), a regard of -1, 0 or +1 and one remark. A resident of the owner may say the remark as a
 * greeting, and the sum of the regard moves the prices of its traders by three percent a step, up to fifteen either way.
 */
final class Echoes {
  private Echoes() {}

  static final int STEP = 3, CAP = 5;

  static boolean concerns(String owner, int faction) {
    var f = Denizens.FACTIONS[faction];
    if (f.id().equals(owner)) return true;
    return switch (owner) {
      case "house" -> f.clan() == 1;
      case "pack" -> f.clan() == 2;
      case "order" -> f.clan() == 3;
      default -> false;
    };
  }

  private static List<Story.Echo> heard(ServerPlayer p, int faction) {
    var out = new ArrayList<Story.Echo>();
    var b = Quests.peek(p);
    if (b == null) return out;
    for (var e : Story.echoes()) if (b.flags.contains(e.flag()) && concerns(e.owner(), faction)) out.add(e);
    return out;
  }

  /** The regard the faction holds from the player's past choices, -{@link #CAP} to {@link #CAP}. */
  static int regard(ServerPlayer p, int faction) {
    int sum = 0;
    for (var e : heard(p, faction)) sum += e.valence();
    return Math.clamp(sum, -CAP, CAP);
  }

  /** A remark about something the player did, or null. */
  static Component remark(ServerPlayer p, int faction, java.util.Random rng) {
    var all = heard(p, faction);
    return all.isEmpty() ? null : Component.translatable(all.get(rng.nextInt(all.size())).key());
  }
}
