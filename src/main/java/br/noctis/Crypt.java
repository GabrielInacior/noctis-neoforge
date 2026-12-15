package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import java.util.function.UnaryOperator;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockBehaviour;

/**
 * Dungeon furnishings for the giant structures of tools/dungeons.py: sarcophagi, torture devices,
 * bone thrones, ritual floors, organ pipes, great chandeliers, grotesques, ruined columns, treasure
 * and the ossuary masonry of the catacombs. The table below is the contract for tools/crypt.py,
 * which writes textures, models, blockstates, loot, recipes, names and mineable tags.
 *
 * <p>Shapes: CUBE a full block, GLASS a translucent block, PANE its glass pane, PROP a facing
 * non-full block (the Decor prop, so seats work) whose box is the north-facing selection shape.
 */
final class Crypt {
  enum Shape { CUBE, GLASS, PANE, PROP }

  record Piece(String id, Shape shape, int light, double seat, int[] box) {}

  static final List<Piece> ALL = new ArrayList<>();

  static void add(String id, Shape shape, int light, double seat, int... box) {
    ALL.add(new Piece(id, shape, light, seat, box));
  }

  static {
    add("ossuary_wall", Shape.CUBE, 0, 0);
    add("crypt_rune_floor", Shape.CUBE, 7, 0);
    add("grave_stained_glass", Shape.GLASS, 0, 0);
    add("grave_stained_glass_pane", Shape.PANE, 0, 0);
    add("sarcophagus", Shape.PROP, 0, 0, 0, 0, 0, 16, 12, 16);
    add("open_sarcophagus", Shape.PROP, 0, 0, 0, 0, 0, 16, 12, 16);
    add("iron_maiden", Shape.PROP, 0, 0, 1, 0, 3, 15, 16, 13);
    add("torture_rack", Shape.PROP, 0, 0, 0, 0, 0, 16, 10, 16);
    add("bone_throne", Shape.PROP, 0, .5, 1, 0, 1, 15, 16, 15);
    add("ritual_circle", Shape.PROP, 9, 0, 0, 0, 0, 16, 1, 16);
    add("organ_pipes", Shape.PROP, 0, 0, 0, 0, 4, 16, 16, 16);
    add("great_chandelier", Shape.PROP, 15, 0, 0, 4, 0, 16, 16, 16);
    add("grotesque_statue", Shape.PROP, 0, 0, 2, 0, 2, 14, 16, 14);
    add("broken_column", Shape.PROP, 0, 0, 2, 0, 2, 14, 16, 14);
    add("cobwebbed_shelf", Shape.PROP, 0, 0, 0, 0, 0, 16, 16, 16);
    add("treasure_pile", Shape.PROP, 0, 0, 0, 0, 0, 16, 6, 16);
    add("crypt_urn", Shape.PROP, 0, 0, 4, 0, 4, 12, 12, 12);
    add("skull_candles", Shape.PROP, 12, 0, 2, 0, 2, 14, 10, 14);
  }

  /** Call from the Noctis constructor after Decor.init(), before ITEMS.register(bus). */
  static void init() {
    for (var p : ALL) {
      UnaryOperator<BlockBehaviour.Properties> props =
          b -> {
            boolean glass = p.shape == Shape.GLASS || p.shape == Shape.PANE;
            b = b.strength(glass ? .3f : p.id.contains("treasure") ? 1f : 2.5f, 6f);
            if (p.light > 0) b = b.lightLevel(s -> p.light);
            if (p.shape != Shape.CUBE)
              b = b.noOcclusion().isViewBlocking((s, l, q) -> false).isSuffocating((s, l, q) -> false);
            if (glass) b = b.sound(SoundType.GLASS).isRedstoneConductor((s, l, q) -> false);
            else if (p.id.matches(".*(rack|shelf).*")) b = b.sound(SoundType.WOOD);
            else if (p.id.matches(".*(maiden|chandelier).*")) b = b.sound(SoundType.CHAIN);
            else if (p.id.matches(".*(bone|ossuary|skull).*")) b = b.sound(SoundType.BONE_BLOCK);
            else if (p.id.contains("treasure")) b = b.sound(SoundType.METAL);
            else b = b.sound(SoundType.STONE);
            return b;
          };
      var holder =
          switch (p.shape) {
            case CUBE -> Foundry.BLOCKS.registerSimpleBlock(p.id, props);
            case GLASS -> Foundry.BLOCKS.registerBlock(p.id, TransparentBlock::new, props);
            case PANE -> Foundry.BLOCKS.registerBlock(p.id, IronBarsBlock::new, props);
            case PROP ->
                Foundry.BLOCKS.registerBlock(
                    p.id,
                    b -> new Decor.Prop(b, new Decor.Piece(p.id, 0, Decor.Shape.PROP, p.light, p.seat, p.box, null)),
                    props);
          };
      Foundry.items.put(p.id, ITEMS.registerSimpleBlockItem(p.id, holder));
    }
  }
}
