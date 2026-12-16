package br.noctis;

import static br.noctis.Noctis.*;

import java.util.List;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;

/**
 * The Ascension Sigil: a creative-only tool for testing. It raises the holder's Blood Level so
 * arts, Blood Web nodes, gated rites and the bosses' level checks can be reached without grinding.
 * Right-click: one level. Sneak and right-click: ten. Using it in survival does nothing but say why.
 */
final class Sigil {
  static void init() {
    Foundry.items.put(
        "ascension_sigil",
        ITEMS.registerItem("ascension_sigil", p -> new Rod(p.stacksTo(1).rarity(Rarity.EPIC).fireResistant())));
  }

  static final class Rod extends Item {
    Rod(Properties p) {
      super(p);
    }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
      if (!(player instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      if (!p.isCreative()) {
        say(p, T.tr("§7The Sigil is cold. It answers only to those who write the world, not to those who live in it."));
        return InteractionResult.FAIL;
      }
      if (get(p, "path") == 0) {
        say(p, T.tr("§7Bind a pact first: the Sigil raises Blood Level, and the unbound have none."));
        return InteractionResult.FAIL;
      }
      int steps = p.isShiftKeyDown() ? 10 : 1;
      for (int i = 0; i < steps && Web.level(p) < Web.MAX_LEVEL; i++) Web.gainXp(p, Web.need(Web.level(p)) - get(p, "bxp"));
      level.playSound(null, p.blockPosition(), Sounds.get("level.up"), SoundSource.PLAYERS, 1, 1.2f);
      say(p, T.tr("§d✦ Ascension Sigil §7• Blood Level %s", Web.level(p)));
      return InteractionResult.SUCCESS;
    }

    @Override
    public void appendHoverText(
        net.minecraft.world.item.ItemStack stack,
        Item.TooltipContext ctx,
        net.minecraft.world.item.component.TooltipDisplay display,
        java.util.function.Consumer<net.minecraft.network.chat.Component> out,
        net.minecraft.world.item.TooltipFlag flag) {
      out.accept(T.tr("§7Creative only. Right-click: +1 Blood Level."));
      out.accept(T.tr("§7Sneak and right-click: +10 Blood Levels."));
    }
  }
}
