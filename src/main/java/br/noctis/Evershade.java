package br.noctis;

import java.util.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.levelgen.feature.*;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.*;

/**
 * Registry of the Overworld town materials of the old Evershade (sable_log, dusk_sod, night_road, vesper_lamp and the rest, still used by the
 * town templates) and the home of the feature register (Wonders, LimiarArch). The old world feature of the same name was removed with the
 * rebuilt Limiar.
 */
final class Evershade {
  static final DeferredRegister<Feature<?>> GEN =
      DeferredRegister.create(Registries.FEATURE, "noctis");
  static final Map<String, DeferredBlock<Block>> materials = new HashMap<>();

  static void init(IEventBus bus) {
    for (String key :
        new String[] {
          "sable_log",
          "garnet_leaves",
          "wine_leaves",
          "pale_leaves",
          "dusk_sod",
          "mourning_grass",
          "heart_bloom",
          "night_road",
          "vesper_lamp",
          "ghost_bloom"
        }) {
      boolean plant = key.endsWith("grass") || key.endsWith("bloom"),
          leaves = key.endsWith("leaves");
      var block =
          Foundry.BLOCKS.registerSimpleBlock(
              key,
              p -> {
                if (leaves) p.noOcclusion().strength(.25f).sound(SoundType.GRASS);
                else if (plant) p.noOcclusion().noCollision().instabreak().sound(SoundType.GRASS);
                else if (key.endsWith("sod")) p.strength(.6f).sound(SoundType.GRASS);
                else p.strength(1.8f).sound(key.endsWith("log") ? SoundType.WOOD : SoundType.STONE);
                return p.lightLevel(s -> key.endsWith("lamp") ? 15 : key.endsWith("bloom") ? 8 : 0);
              });
      materials.put(key, block);
      Foundry.items.put(key, Noctis.ITEMS.registerSimpleBlockItem(key, block));
    }
    GEN.register("limiar_arch", LimiarArch::new);
    Wonders.init();
    GEN.register(bus);
  }

  private Evershade() {}

  static Block mat(String n) {
    return materials.get(n).get();
  }
}
