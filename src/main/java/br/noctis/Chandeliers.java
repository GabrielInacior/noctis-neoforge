package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Grand chandeliers: one block per bloodline whose 3D model is three blocks across (see
 * tools/chandeliers.py). They hang from a chain, glow at full brightness and have a small
 * collision so the ring never blocks a doorway; the ring is visual only.
 */
final class Chandeliers {
  static final String[] LINES = {"vesper", "strigoi", "lilin", "draugr", "frost", "moonhowl", "bloodmaw", "thornhide", "dawn", "gunwarden", "arcanum", "nightblade", "bjorn"};

  static void init() {
    for (String line : LINES) {
      String id = line + "_grand_chandelier";
      var holder = Foundry.BLOCKS.registerBlock(id, Chandelier::new, p -> p.strength(1.2f).sound(SoundType.CHAIN).noOcclusion().lightLevel(s -> 15).pushReaction(PushReaction.DESTROY));
      Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
    }
  }

  static final class Chandelier extends Block {
    static final VoxelShape SHAPE = Block.box(3, 2, 3, 13, 16, 13);
    static final VoxelShape HUB = Block.box(5, 4, 5, 11, 16, 11);

    Chandelier(BlockBehaviour.Properties p) {
      super(p);
    }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return SHAPE;
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
      return HUB;
    }
  }
}
