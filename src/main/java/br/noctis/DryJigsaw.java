package br.noctis;

import com.mojang.datafixers.util.Either;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePiecesBuilder;
import net.minecraft.world.level.levelgen.structure.structures.JigsawStructure;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Structure type {@code noctis:dry_jigsaw}: a jigsaw structure (same fields) that refuses to start where the ground under it is flooded, so a pack camp, a
 * wolf den or a hold never rises out of a lake. The test compares the world surface with the ocean floor under the middle of the chunk and four points
 * round it; any water column at all cancels the start (the placement then simply has no structure in that cell).
 */
final class DryJigsaw extends Structure {
  private static final int REACH = 11;

  /**
   * Optional {@code "pad"} in the structure JSON: the template stands on a round pad of {@code radius} whose floor layer is {@code layer} above the
   * template's bottom. Where it is set, the terrain round the pad is shaped instead of leaving the template's skirt standing: ground lower than the pad
   * is filled by an embankment, ground higher is cut back, both on a slope of {@code slope} blocks of height per block of distance over {@code margin} blocks.
   * {@code top}, {@code body} and {@code deep} are the blocks of the embankment and of the fill under the pad. The site is refused when the ground at the
   * edge of the margin is more than {@code max_drop} blocks away from the pad's floor.
   */
  record Pad(int layer, float radius, int margin, float slope, int maxDrop, String top, String body, String deep) {
    static final Codec<Pad> CODEC = RecordCodecBuilder.create(i -> i.group(
        Codec.INT.fieldOf("layer").forGetter(Pad::layer),
        Codec.FLOAT.fieldOf("radius").forGetter(Pad::radius),
        Codec.INT.optionalFieldOf("margin", 14).forGetter(Pad::margin),
        Codec.FLOAT.optionalFieldOf("slope", 0.8f).forGetter(Pad::slope),
        Codec.INT.optionalFieldOf("max_drop", 12).forGetter(Pad::maxDrop),
        Codec.STRING.fieldOf("top").forGetter(Pad::top),
        Codec.STRING.fieldOf("body").forGetter(Pad::body),
        Codec.STRING.fieldOf("deep").forGetter(Pad::deep)).apply(i, Pad::new));
  }

  static final MapCodec<DryJigsaw> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
      JigsawStructure.CODEC.forGetter(d -> d.inner), Pad.CODEC.optionalFieldOf("pad").forGetter(d -> d.pad)).apply(i, DryJigsaw::new));
  static final DeferredRegister<StructureType<?>> TYPES = DeferredRegister.create(Registries.STRUCTURE_TYPE, "noctis");
  static final DeferredHolder<StructureType<?>, StructureType<DryJigsaw>> TYPE = TYPES.register("dry_jigsaw", () -> () -> CODEC);
  static final DeferredRegister<StructurePieceType> PIECES = DeferredRegister.create(Registries.STRUCTURE_PIECE, "noctis");
  static final DeferredHolder<StructurePieceType, StructurePieceType> PAD_PIECE = PIECES.register("pad", () -> (StructurePieceType) (ctx, tag) -> new PadPiece(tag));

  private final JigsawStructure inner;
  private final Optional<Pad> pad;

  DryJigsaw(JigsawStructure inner, Optional<Pad> pad) {
    super(inner.getModifiedStructureSettings());
    this.inner = inner;
    this.pad = pad;
  }

  static void init(IEventBus bus) {
    TYPES.register(bus);
    PIECES.register(bus);
  }

  @Override
  protected Optional<GenerationStub> findGenerationPoint(GenerationContext c) {
    int cx = c.chunkPos().getMiddleBlockX(), cz = c.chunkPos().getMiddleBlockZ();
    int[][] at = {{0, 0}, {REACH, 0}, {-REACH, 0}, {0, REACH}, {0, -REACH}};
    for (int[] d : at) {
      int top = c.chunkGenerator().getFirstOccupiedHeight(cx + d[0], cz + d[1], Heightmap.Types.WORLD_SURFACE_WG, c.heightAccessor(), c.randomState());
      int floor = c.chunkGenerator().getFirstOccupiedHeight(cx + d[0], cz + d[1], Heightmap.Types.OCEAN_FLOOR_WG, c.heightAccessor(), c.randomState());
      if (top > floor) return Optional.empty();
    }
    var stub = inner.findGenerationPoint(c);
    if (stub.isEmpty() || pad.isEmpty()) return stub;
    Pad p = pad.get();
    StructurePiecesBuilder builder = stub.get().getPiecesBuilder();
    List<StructurePiece> pieces = builder.build().pieces();
    if (pieces.isEmpty()) return stub;
    BoundingBox bb = pieces.get(0).getBoundingBox();
    int floorY = bb.minY() + p.layer();
    int px = (bb.minX() + bb.maxX()) / 2, pz = (bb.minZ() + bb.maxZ()) / 2;
    // the ground round the edge of the margin: refuse a site that is a cliff or a hollow, not a slope
    double ring = p.radius() + p.margin();
    for (int k = 0; k < 8; k++) {
      int gx = px + (int) Math.round(ring * Math.cos(k * Math.PI / 4)), gz = pz + (int) Math.round(ring * Math.sin(k * Math.PI / 4));
      int g = c.chunkGenerator().getFirstOccupiedHeight(gx, gz, Heightmap.Types.WORLD_SURFACE_WG, c.heightAccessor(), c.randomState()) - 1;
      if (Math.abs(g - floorY) > p.maxDrop() + Math.round(p.slope() * p.margin())) return Optional.empty();
    }
    var out = new StructurePiecesBuilder();
    for (StructurePiece sp : pieces) out.addPiece(sp);
    int m = p.margin();
    out.addPiece(new PadPiece(new BoundingBox(px - (int) p.radius() - m, c.heightAccessor().getMinY() + 1, pz - (int) p.radius() - m, px + (int) p.radius() + m, bb.maxY(), pz + (int) p.radius() + m),
        px, pz, floorY, bb.minY(), p));
    return Optional.of(new GenerationStub(stub.get().position(), Either.right(out)));
  }

  /** Shapes the terrain round a pad: an embankment under and outside it where the ground is lower, a cut where it is higher. */
  static final class PadPiece extends StructurePiece {
    final int cx, cz, floorY, bottomY;
    final Pad pad;

    PadPiece(BoundingBox zone, int cx, int cz, int floorY, int bottomY, Pad pad) {
      super(PAD_PIECE.get(), 0, zone);
      this.cx = cx;
      this.cz = cz;
      this.floorY = floorY;
      this.bottomY = bottomY;
      this.pad = pad;
    }

    PadPiece(CompoundTag tag) {
      super(PAD_PIECE.get(), tag);
      this.cx = tag.getIntOr("X", 0);
      this.cz = tag.getIntOr("Z", 0);
      this.floorY = tag.getIntOr("Y", 0);
      this.bottomY = tag.getIntOr("B", 0);
      this.pad = new Pad(tag.getIntOr("L", 3), tag.getFloatOr("R", 13f), tag.getIntOr("M", 14), tag.getFloatOr("S", .8f), tag.getIntOr("D", 12),
          tag.getStringOr("T", "minecraft:dirt"), tag.getStringOr("O", "minecraft:dirt"), tag.getStringOr("E", "minecraft:stone"));
    }

    @Override
    protected void addAdditionalSaveData(StructurePieceSerializationContext context, CompoundTag tag) {
      tag.putInt("X", cx);
      tag.putInt("Z", cz);
      tag.putInt("Y", floorY);
      tag.putInt("B", bottomY);
      tag.putInt("L", pad.layer());
      tag.putFloat("R", pad.radius());
      tag.putInt("M", pad.margin());
      tag.putFloat("S", pad.slope());
      tag.putInt("D", pad.maxDrop());
      tag.putString("T", pad.top());
      tag.putString("O", pad.body());
      tag.putString("E", pad.deep());
    }

    private static BlockState block(String id) {
      return BuiltInRegistries.BLOCK.getValue(Identifier.parse(id)).defaultBlockState();
    }

    private static boolean solid(BlockState s) {
      return !s.isAir() && s.getFluidState().isEmpty() && !s.canBeReplaced() && !s.is(net.minecraft.tags.BlockTags.LEAVES) && !s.is(net.minecraft.tags.BlockTags.LOGS);
    }

    @Override
    public void postProcess(WorldGenLevel level, StructureManager structures, ChunkGenerator generator, RandomSource random, BoundingBox chunkBB, ChunkPos chunkPos, BlockPos reference) {
      int x0 = Math.max(chunkBB.minX(), boundingBox.minX()), x1 = Math.min(chunkBB.maxX(), boundingBox.maxX());
      int z0 = Math.max(chunkBB.minZ(), boundingBox.minZ()), z1 = Math.min(chunkBB.maxZ(), boundingBox.maxZ());
      BlockState top = block(pad.top()), body = block(pad.body()), deep = block(pad.deep());
      var pos = new BlockPos.MutableBlockPos();
      for (int x = x0; x <= x1; x++) {
        for (int z = z0; z <= z1; z++) {
          double r = Math.hypot(x - cx, z - cz), e = r - pad.radius();
          if (e > pad.margin()) continue;
          int ground = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) - 1;
          if (ground < level.getSeaLevel() - 2 && !solid(level.getBlockState(pos.set(x, ground, z)))) continue;   // water or blood: leave it
          // a ragged edge: the slope wobbles by a block or two so the embankment does not read as a cone
          int jitter = (int) (((x * 73856093L) ^ (z * 19349663L)) >>> 7 & 3) - 1;
          int reach = e <= 0 ? 0 : (int) (e * pad.slope()) + jitter;
          if (e > 0 && e < 1.5) reach = Math.max(0, reach);
          int want = floorY - reach;                 // the surface the embankment leaves, where the ground is lower
          int cut = floorY + Math.max(0, reach) + (e <= 0 ? 0 : 0);   // the highest ground that may stay, where it is higher
          if (e <= 0) {
            // under the pad: the template's skirt is there; fill only what lies below it, down to the ground
            for (int y = bottomY - 1; y > ground && y >= level.getMinY(); y--) {
              pos.set(x, y, z);
              if (!solid(level.getBlockState(pos))) level.setBlock(pos, y > bottomY - 3 ? body : deep, 2);
            }
            continue;
          }
          if (ground < want) {
            for (int y = want; y > ground && y >= level.getMinY(); y--) {
              pos.set(x, y, z);
              if (!solid(level.getBlockState(pos))) level.setBlock(pos, y == want ? top : y > want - 3 ? body : deep, 2);
            }
          } else if (ground > cut) {
            for (int y = ground; y > cut; y--) {
              pos.set(x, y, z);
              if (!level.getBlockState(pos).isAir()) level.setBlock(pos, Blocks.AIR.defaultBlockState(), 2);
            }
            pos.set(x, cut, z);
            if (solid(level.getBlockState(pos))) level.setBlock(pos, top, 2);
          }
        }
      }
    }
  }

  @Override
  public StructureType<?> type() {
    return TYPE.get();
  }
}
