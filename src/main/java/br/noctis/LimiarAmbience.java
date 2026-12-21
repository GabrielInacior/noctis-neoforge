package br.noctis;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.sounds.SoundSource;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * What the Limiar sounds like at night (docs/REALMS.md section 2e). The dimension is a permanent dusk with no cycle, and the first night observation found it
 * silent of wolves: no howl, nothing answering. Now a pack howls out of sight every 45 to 120 seconds, 40 to 75 blocks away (it never lands on the player),
 * and a wolf-pact player is answered twice as often, because the pack knows its own. The voice is the one of the Howl art ({@code art.howl}); the source is a
 * point in the forest, so the sound pans and fades with distance like any other.
 */
final class LimiarAmbience {
  private LimiarAmbience() {}

  private static final Map<UUID, Long> NEXT = new HashMap<>();
  static final int MIN = 900, SPREAD = 1500;
  /** Howls played since the server started (read by the night preview). */
  static int howls;

  static void init() {
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("LimiarAmbience.tick", LimiarAmbience::tick));
  }

  /** Ticks until the next howl for this player: shorter for a wolf-pact player. */
  static int gap(ServerPlayer p, net.minecraft.util.RandomSource r) {
    int g = MIN + r.nextInt(SPREAD);
    return Noctis.get(p, "path") == 2 ? g / 2 : g;
  }

  static void tick(ServerTickEvent.Post e) {
    var server = e.getServer();
    var level = server.getLevel(Noctis.REALM);
    if (level == null || server.getTickCount() % 20 != 7) return;
    long now = level.getGameTime();
    for (var p : level.players()) {
      if (p.isSpectator()) continue;
      long due = NEXT.computeIfAbsent(p.getUUID(), k -> now + 200 + p.getRandom().nextInt(400));
      if (now < due) continue;
      NEXT.put(p.getUUID(), now + gap(p, p.getRandom()));
      howl(level, p);
    }
  }

  /** One howl from a random bearing, 40 to 75 blocks away, over the treetops so that the canopy does not swallow it. */
  static void howl(net.minecraft.server.level.ServerLevel level, ServerPlayer p) {
    var r = p.getRandom();
    double a = r.nextDouble() * Math.PI * 2, d = 40 + r.nextDouble() * 35;
    var at = new BlockPos((int) (p.getX() + Math.cos(a) * d), (int) p.getY() + 8, (int) (p.getZ() + Math.sin(a) * d));
    howls++;
    level.playSound(null, at, Sounds.get("art.howl"), SoundSource.AMBIENT, 5.0f, .7f + r.nextFloat() * .25f);
  }
}
