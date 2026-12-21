package br.noctis;

import static br.noctis.Noctis.*;

import java.util.function.Consumer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Entry of the "generic gaps" polish pass: enchantments, runes and the Runeforge, accessories,
 * second-pass alchemy and the Blood Level milestones of the advancement road. One call from
 * Noctis; it must run before {@code Alchemy.init} because the Gehena brews and flasks are
 * registered here and Alchemy skips ids that already exist.
 */
final class Polish {
  /** Blood Levels that have an advancement on the road (data/noctis/advancement/road). */
  static final int[] MILESTONES = {8, 18, 28, 40, 50, 55, 70, 90, 100};

  /** True when the polish systems should treat the player as a survival player (tests flip it). */
  static boolean survival;

  /** Creative players bypass costs and gates, unless a test asks for survival rules. */
  static boolean creative(net.minecraft.world.entity.player.Player p) {
    return p.isCreative() && !survival;
  }

  static void init(IEventBus bus) {
    Brews.init(bus);
    Enchants.init();
    Accessories.init(bus);
    Forge.init(bus);
    GearEnergy.init();
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Polish.tick", Polish::tick));
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 100 != 53 || get(p, "path") == 0) return;
    int level = Web.level(p);
    for (int m : MILESTONES) if (level >= m) Deeds.award(p, "road_level_" + m);
  }

  /** Extra stacks for the creative tab: every rune quality, so testers need no give command. */
  static void tab(Consumer<ItemStack> out) {
    for (int r = 0; r < Runes.IDS.length; r++)
      for (int q : new int[] {Runes.CRACKED, Runes.FLAWLESS, Runes.RADIANT}) out.accept(Runes.stack(r, q));
  }
}
