package br.noctis;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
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
 *
 * <p>Vanilla lets a set keep clear of one other set ({@code exclusion_zone}). {@code exclusions} is a list of
 * the same {@code {other_set, chunk_count}} entries, so a set can keep clear of all the sets that outrank it: this is
 * how Gehena keeps every pair of structures at least 12 to 16 chunks apart (tools/spacing.py, tools/gehena_census.py).
 * The sets must form a strict ranking (a set only names sets above it), or the lookups would recurse forever.
 */
final class Spread extends RandomSpreadStructurePlacement {
  /** The two numbers of a spread, read from the same object as its other fields (the record builder takes at most three more). */
  static final MapCodec<com.mojang.datafixers.util.Pair<Integer, Integer>> DISTANCES = RecordCodecBuilder.mapCodec(
      j -> j.group(Codec.intRange(0, 4096).fieldOf("spacing").forGetter(com.mojang.datafixers.util.Pair::getFirst),
              Codec.intRange(0, 4096).fieldOf("separation").forGetter(com.mojang.datafixers.util.Pair::getSecond))
          .apply(j, com.mojang.datafixers.util.Pair::of));
  static final MapCodec<Spread> CODEC =
      RecordCodecBuilder.<Spread>mapCodec(
              i ->
                  placementCodec(i)
                      .and(
                          i.group(
                              DISTANCES.forGetter(s -> com.mojang.datafixers.util.Pair.of(s.rawSpacing, s.rawSeparation)),
                              RandomSpreadType.CODEC.optionalFieldOf("spread_type", RandomSpreadType.LINEAR).forGetter(Spread::spreadType),
                              ExclusionZone.CODEC.listOf().optionalFieldOf("exclusions", List.of()).forGetter(Spread::zones)))
                      .apply(i, Spread::new))
          .validate(s -> s.rawSpacing <= s.rawSeparation ? com.mojang.serialization.DataResult.error(() -> "Spacing has to be larger than separation") : com.mojang.serialization.DataResult.success(s));
  static final DeferredRegister<StructurePlacementType<?>> TYPES = DeferredRegister.create(Registries.STRUCTURE_PLACEMENT, "noctis");
  static final DeferredHolder<StructurePlacementType<?>, StructurePlacementType<Spread>> TYPE = TYPES.register("spread", () -> () -> CODEC);

  final int rawSpacing, rawSeparation;
  final List<ExclusionZone> exclusions;

  Spread(
      Vec3i offset,
      FrequencyReductionMethod method,
      float frequency,
      int salt,
      Optional<ExclusionZone> zone,
      com.mojang.datafixers.util.Pair<Integer, Integer> distances,
      RandomSpreadType type,
      List<ExclusionZone> exclusions) {
    this(offset, method, frequency, salt, zone, distances.getFirst(), distances.getSecond(), type, exclusions, true);
  }

  private Spread(
      Vec3i offset,
      FrequencyReductionMethod method,
      float frequency,
      int salt,
      Optional<ExclusionZone> zone,
      int spacing,
      int separation,
      RandomSpreadType type,
      List<ExclusionZone> exclusions,
      boolean unused) {
    super(offset, method, frequency, salt, zone, scaled(spacing, 2), Math.min(scaled(spacing, 2) - 1, scaled(separation, 1)), type);
    this.rawSpacing = spacing;
    this.rawSeparation = separation;
    this.exclusions = exclusions;
  }

  List<ExclusionZone> zones() {
    return exclusions;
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
  @SuppressWarnings("deprecation")
  public boolean applyInteractionsWithOtherStructures(ChunkGeneratorStructureState state, int x, int z) {
    if (!super.applyInteractionsWithOtherStructures(state, x, z)) return false;
    for (var zone : exclusions) if (state.hasStructureChunkInRange(zone.otherSet(), x, z, zone.chunkCount())) return false;
    return true;
  }

  @Override
  public StructurePlacementType<?> type() {
    return TYPE.get();
  }
}
