package br.noctis;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Optional;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import net.minecraft.world.level.levelgen.WorldgenRandom;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadType;
import net.minecraft.world.level.levelgen.structure.placement.StructurePlacementType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * {@code noctis:spread}: vanilla's random spread, with the player's rarity settings applied.
 * The spacing and separation written in the structure set are scaled by {@code structureSpacing}
 * and each chosen spot passes a deterministic {@code structureChance} roll (times the set's own
 * {@code chance}), so a world keeps the same layout for the same settings.
 */
final class Spread extends RandomSpreadStructurePlacement {
  static final MapCodec<Spread> CODEC =
      RecordCodecBuilder.<Spread>mapCodec(
              i ->
                  placementCodec(i)
                      .and(
                          i.group(
                              Codec.intRange(0, 4096).fieldOf("spacing").forGetter(s -> s.rawSpacing),
                              Codec.intRange(0, 4096).fieldOf("separation").forGetter(s -> s.rawSeparation),
                              RandomSpreadType.CODEC.optionalFieldOf("spread_type", RandomSpreadType.LINEAR).forGetter(Spread::spreadType)))
                      .apply(i, Spread::new))
          .validate(s -> s.rawSpacing <= s.rawSeparation ? com.mojang.serialization.DataResult.error(() -> "Spacing has to be larger than separation") : com.mojang.serialization.DataResult.success(s));
  static final DeferredRegister<StructurePlacementType<?>> TYPES = DeferredRegister.create(Registries.STRUCTURE_PLACEMENT, "noctis");
  static final DeferredHolder<StructurePlacementType<?>, StructurePlacementType<Spread>> TYPE = TYPES.register("spread", () -> () -> CODEC);

  final int rawSpacing, rawSeparation;

  Spread(
      Vec3i offset,
      FrequencyReductionMethod method,
      float frequency,
      int salt,
      Optional<ExclusionZone> zone,
      int spacing,
      int separation,
      RandomSpreadType type) {
    super(offset, method, frequency, salt, zone, scaled(spacing, 2), Math.min(scaled(spacing, 2) - 1, scaled(separation, 1)), type);
    this.rawSpacing = spacing;
    this.rawSeparation = separation;
  }

  static int scaled(int value, int min) {
    return Math.max(min, (int) Math.round(value * Config.spacing()));
  }

  static void init(IEventBus bus) {
    TYPES.register(bus);
  }

  @Override
  protected boolean isPlacementChunk(ChunkGeneratorStructureState state, int x, int z) {
    if (!super.isPlacementChunk(state, x, z)) return false;
    double p = Config.chance();
    if (p >= 1) return true;
    var random = new WorldgenRandom(new LegacyRandomSource(0L));
    random.setLargeFeatureWithSalt(state.getLevelSeed(), x, z, salt() + 917);
    return random.nextDouble() < p;
  }

  @Override
  public StructurePlacementType<?> type() {
    return TYPE.get();
  }
}
