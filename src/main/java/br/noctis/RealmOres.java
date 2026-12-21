package br.noctis;

import static br.noctis.Noctis.*;

import java.util.function.UnaryOperator;
import net.minecraft.util.valueproviders.UniformInt;
import net.minecraft.world.level.block.DropExperienceBlock;
import net.minecraft.world.level.block.RedStoneOreBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;

/**
 * The ores of the two realms (docs/ORES.md): a variant of every vanilla ore family for Gehena (abyssal slate, vampires) and for the
 * Limiar (gloamstone, werewolves), plus the three pact minerals redrawn for the Limiar's rock. Vanilla ores are never placed in either
 * realm any more; these blocks take their place.
 *
 * <p>This table is the single source of truth for hardness, blast resistance, experience, light and sound. tools/realm_ores.py parses
 * the {@code new Ore(...)} lines below to write loot, tags, models, language and the documentation; do not change their shape. Drops,
 * tool tiers, placement and the rest are data (loot_table/blocks, tags, worldgen) written by that tool. {@code br.noctis.OreTest}
 * checks the data against this table from inside the game.
 */
final class RealmOres {
  /** hardness, blast resistance, experience range, light (a lit redstone ore adds to it), sound: "deepslate" or "stone". */
  record Ore(String id, String realm, String family, float hard, float blast, int xpMin, int xpMax, int light, String sound, boolean redstone) {}

  static final Ore[] ALL = {
    // Gehena: hosts are abyssal slate, so harder than deepslate ore (4.5) and one tool tier above the vanilla twin where it pays.
    new Ore("abyssal_coal_ore", "gehena", "coal", 5f, 6f, 1, 4, 2, "deepslate", false),
    new Ore("abyssal_copper_ore", "gehena", "copper", 5f, 6f, 0, 0, 0, "deepslate", false),
    new Ore("abyssal_iron_ore", "gehena", "iron", 5f, 6f, 0, 1, 0, "deepslate", false),
    new Ore("abyssal_gold_ore", "gehena", "gold", 5f, 6f, 0, 2, 2, "deepslate", false),
    new Ore("abyssal_redstone_ore", "gehena", "redstone", 5f, 6f, 2, 6, 2, "deepslate", true),
    new Ore("abyssal_lapis_ore", "gehena", "lapis", 5f, 6f, 3, 7, 1, "deepslate", false),
    new Ore("abyssal_diamond_ore", "gehena", "diamond", 5.5f, 6f, 5, 9, 3, "deepslate", false),
    new Ore("abyssal_emerald_ore", "gehena", "emerald", 5.5f, 6f, 5, 9, 2, "deepslate", false),
    // Limiar: gloamstone hosts (hardness 1.5), so the ores are harder than the stone ones of the Overworld (3.0) but softer than Gehena's.
    new Ore("gloam_coal_ore", "limiar", "coal", 3.5f, 5f, 0, 2, 0, "stone", false),
    new Ore("gloam_copper_ore", "limiar", "copper", 3.5f, 5f, 0, 0, 0, "stone", false),
    new Ore("spirit_iron_ore", "limiar", "iron", 3.5f, 5f, 0, 0, 2, "stone", false),
    new Ore("frostgold_ore", "limiar", "gold", 3.5f, 5f, 0, 1, 0, "stone", false),
    new Ore("moonlit_redstone_ore", "limiar", "redstone", 3.5f, 5f, 1, 5, 2, "stone", true),
    new Ore("silverroot_lapis_ore", "limiar", "lapis", 3.5f, 5f, 2, 5, 1, "stone", false),
    new Ore("silverroot_diamond_ore", "limiar", "diamond", 4f, 5f, 3, 7, 3, "stone", false),
    new Ore("cliff_emerald_ore", "limiar", "emerald", 4f, 5f, 4, 8, 1, "stone", false),
    new Ore("gloam_bloodstone_ore", "limiar", "bloodstone", 3.5f, 5f, 3, 7, 4, "stone", false),
    new Ore("gloam_moonsteel_ore", "limiar", "moonsteel", 3.5f, 5f, 0, 0, 4, "stone", false),
    new Ore("gloam_sunstone_ore", "limiar", "sunstone", 3.5f, 5f, 3, 7, 4, "stone", false),
  };

  /** Redstone ore of a realm: vanilla behaviour (lights when touched, dust particles) with its own experience range and a faint glow when dark. */
  static final class Redstone extends RedStoneOreBlock {
    private final UniformInt xp;

    Redstone(UniformInt xp, BlockBehaviour.Properties p) {
      super(p);
      this.xp = xp;
    }

    @Override
    public int getExpDrop(
        net.minecraft.world.level.block.state.BlockState state,
        net.minecraft.world.level.LevelAccessor level,
        net.minecraft.core.BlockPos pos,
        net.minecraft.world.level.block.entity.@org.jspecify.annotations.Nullable BlockEntity blockEntity,
        net.minecraft.world.entity.@org.jspecify.annotations.Nullable Entity breaker,
        net.minecraft.world.item.ItemStack tool) {
      return xp.sample(level.getRandom());
    }
  }

  static void init() {
    for (Ore o : ALL) {
      var xp = UniformInt.of(o.xpMin(), o.xpMax());
      var sound = o.sound().equals("deepslate") ? SoundType.DEEPSLATE : SoundType.STONE;
      MapColor color = o.realm().equals("gehena") ? MapColor.DEEPSLATE : MapColor.COLOR_BLUE;
      UnaryOperator<BlockBehaviour.Properties> props =
          p -> {
            p = p.mapColor(color).strength(o.hard(), o.blast()).requiresCorrectToolForDrops().sound(sound);
            if (o.redstone()) {
              int dark = o.light();
              p = p.randomTicks().lightLevel(s -> s.getValue(RedStoneOreBlock.LIT) ? 9 : dark);
            } else if (o.light() > 0) {
              int light = o.light();
              p = p.lightLevel(s -> light);
            }
            return p;
          };
      var holder =
          o.redstone()
              ? Foundry.BLOCKS.registerBlock(o.id(), p -> new Redstone(xp, p), props)
              : Foundry.BLOCKS.registerBlock(o.id(), p -> new DropExperienceBlock(xp, p), props);
      Foundry.items.put(o.id(), ITEMS.registerSimpleBlockItem(o.id(), holder));
    }
  }
}
