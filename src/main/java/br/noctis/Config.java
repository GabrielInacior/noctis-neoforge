package br.noctis;

import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * Settings in config/noctis-common.toml. Structure rarity works like Minecraft's: a spacing in
 * chunks per structure, scaled here, and a chance that a chosen spot really generates.
 */
final class Config {
  static final ModConfigSpec.Builder B = new ModConfigSpec.Builder();

  static final ModConfigSpec.DoubleValue SPACING =
      B.comment(
              "Multiplies the distance between Noctis structures. 1.0 is the default rarity (about as rare as",
              "vanilla temples and villages together), 2.0 puts them twice as far apart (about four times rarer),",
              "0.5 packs them closer. Only affects chunks generated after the change.")
          .defineInRange("structureSpacing", 1.0, 0.25, 8.0);

  static final ModConfigSpec.DoubleValue CHANCE =
      B.comment(
              "Chance, from 0 to 1, that a spot chosen for a Noctis structure really generates. Lower it for",
              "emptier worlds without changing how far apart the structures that do appear are.")
          .defineInRange("structureChance", 1.0, 0.0, 1.0);

  static final ModConfigSpec SPEC = B.build();

  static double spacing() {
    try {
      return SPACING.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static double chance() {
    try {
      return CHANCE.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }
}
