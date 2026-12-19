package br.noctis;

import java.util.HashMap;
import java.util.Map;
import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.level.ChunkEvent;

/**
 * Gehena has no vanilla terrain. The noise settings, surface rules, features and carvers place only Noctis blocks
 * (tools/gehena_census.py section b checks it), but structure templates, pieces from other mods and the odd hard-coded
 * block still carry dirt, grass, sand, gravel, stone, snow and ice. When a chunk of Gehena is generated for the first time,
 * those terrain blocks become the ground of the biome they stand in: its sod, loam, sand, gravel, mud and stone. Only plain
 * terrain is touched; walls, bricks, glass, furniture and every other building block of a structure are left as designed.
 * The same trick turns water into blood ({@link Blood}) and lava into hellfire ({@link Hellfire}).
 */
final class Purity {
  /** The ground of one biome. */
  record Kit(String sod, String loam, String sand, String gravel, String mud, String stone) {}

  /** What a vanilla terrain block is for. */
  enum Role { SOD, LOAM, SAND, GRAVEL, MUD, STONE, SLATE, COBBLED_SLATE, BASALT, SMOOTH_BASALT, SNOW, SNOW_LAYER, ICE, PACKED_ICE, BLUE_ICE }

  static final Map<String, Kit> KITS = new HashMap<>();
  static final Kit DEFAULT = new Kit("thorn_sod", "rose_loam", "blood_sand", "ember_gravel", "blood_mud", "rosestone");
  static final Map<Block, Role> ROLES = new HashMap<>();

  static {
    KITS.put("thornlands", DEFAULT);
    KITS.put("weeping_grove", new Kit("gravemoss_sod", "grave_loam", "blood_sand", "ember_gravel", "blood_mud", "gravemire"));
    KITS.put("sanguine_sea", new Kit("gore_sod", "charnel_loam", "blood_sand", "bone_sand", "blood_mud", "bloodcoral_rock"));
    KITS.put("charnel_fields", new Kit("gore_sod", "charnel_loam", "bone_sand", "bone_sand", "blood_mud", "abyssal_slate"));
    KITS.put("ivory_wastes", new Kit("crimson_moss", "charnel_loam", "stained_bone_sand", "bone_sand", "blood_mud", "ivorite"));
    KITS.put("mirror_lakes", new Kit("crimson_moss", "blood_mud", "stained_bone_sand", "bone_sand", "blood_mud", "mirrorstone"));
    KITS.put("ember_fen", new Kit("cinder_sod", "char_loam", "ember_gravel", "ember_gravel", "char_loam", "cinderslate"));
    KITS.put("obsidian_spires", new Kit("nightstone", "nightstone", "ash_sand", "ash_sand", "nightstone", "spirestone"));
    KITS.put("glacier_of_sorrow", new Kit("bloodrime", "charnel_loam", "stained_bone_sand", "bone_sand", "blood_mud", "rimeslate"));
    KITS.put("salt_of_ashes", new Kit("blood_sand", "charnel_loam", "blood_sand", "salt_sand", "ash_sand", "saltstone"));
    KITS.put("penitent_dunes", new Kit("crimson_moss", "charnel_loam", "rust_sand", "blood_sand", "blood_mud", "rust_sandstone"));
    KITS.put("vein_caverns", new Kit("gore_sod", "charnel_loam", "blood_sand", "bone_sand", "blood_mud", "veinrock"));
    KITS.put("flesh_maw", new Kit("gore_sod", "charnel_loam", "blood_sand", "bone_sand", "blood_mud", "flesh_block"));
    KITS.put("hollow_deeps", new Kit("crimson_moss", "charnel_loam", "stained_bone_sand", "bone_sand", "blood_mud", "hollowstone"));
    KITS.put("frozen_catacombs", new Kit("bloodrime", "charnel_loam", "stained_bone_sand", "bone_sand", "blood_mud", "catacomb_slate"));

    for (Block b : new Block[] {Blocks.GRASS_BLOCK, Blocks.MYCELIUM, Blocks.PODZOL, Blocks.CRIMSON_NYLIUM, Blocks.WARPED_NYLIUM, Blocks.MOSS_BLOCK})
      ROLES.put(b, Role.SOD);
    for (Block b : new Block[] {Blocks.DIRT, Blocks.COARSE_DIRT, Blocks.ROOTED_DIRT, Blocks.CLAY}) ROLES.put(b, Role.LOAM);
    for (Block b : new Block[] {Blocks.SAND, Blocks.RED_SAND, Blocks.SOUL_SAND, Blocks.SOUL_SOIL}) ROLES.put(b, Role.SAND);
    ROLES.put(Blocks.GRAVEL, Role.GRAVEL);
    ROLES.put(Blocks.MUD, Role.MUD);
    for (Block b : new Block[] {Blocks.STONE, Blocks.COBBLESTONE, Blocks.MOSSY_COBBLESTONE, Blocks.GRANITE, Blocks.DIORITE, Blocks.ANDESITE, Blocks.TUFF,
        Blocks.NETHERRACK})
      ROLES.put(b, Role.STONE);
    ROLES.put(Blocks.DEEPSLATE, Role.SLATE);
    ROLES.put(Blocks.COBBLED_DEEPSLATE, Role.COBBLED_SLATE);
    ROLES.put(Blocks.BASALT, Role.BASALT);
    ROLES.put(Blocks.SMOOTH_BASALT, Role.SMOOTH_BASALT);
    ROLES.put(Blocks.SNOW_BLOCK, Role.SNOW);
    ROLES.put(Blocks.SNOW, Role.SNOW_LAYER);
    ROLES.put(Blocks.ICE, Role.ICE);
    ROLES.put(Blocks.PACKED_ICE, Role.PACKED_ICE);
    ROLES.put(Blocks.BLUE_ICE, Role.BLUE_ICE);
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(Purity::convert);
  }

  /** The Noctis block that takes the place of a vanilla terrain block in a biome, or null for a block that is left alone. */
  static Block target(Block vanilla, String biome) {
    Role role = ROLES.get(vanilla);
    if (role == null) return null;
    Kit k = KITS.getOrDefault(biome, DEFAULT);
    return Flora.block(
        switch (role) {
          case SOD -> k.sod;
          case LOAM -> k.loam;
          case SAND -> k.sand;
          case GRAVEL -> k.gravel;
          case MUD -> k.mud;
          case STONE -> k.stone;
          case SLATE -> "abyssal_slate";
          case COBBLED_SLATE -> "cobbled_abyssal_slate";
          case BASALT -> "ashen_basalt";
          case SMOOTH_BASALT -> "smooth_ashen_basalt";
          case SNOW -> biome.equals("frozen_catacombs") || biome.equals("glacier_of_sorrow") ? "bloodrime" : "rime_snow_block";
          case SNOW_LAYER -> "rime_snow";
          case ICE -> "sorrow_ice";
          case PACKED_ICE -> biome.equals("glacier_of_sorrow") ? "frozen_blood" : "packed_sorrow_ice";
          case BLUE_ICE -> "wailing_ice";
        });
  }

  private static <T extends Comparable<T>> BlockState with(BlockState to, Property<T> p, BlockState from) {
    return to.setValue(p, from.getValue(p));
  }

  /** The new block keeps every property the old one had and the new one has (axis, layers). */
  static BlockState swap(BlockState from, Block to) {
    BlockState st = to.defaultBlockState();
    for (Property<?> p : from.getProperties()) if (st.hasProperty(p)) st = with(st, p, from);
    return st;
  }

  static String biomeName(Holder<Biome> biome) {
    return biome.unwrapKey().map(k -> k.identifier().getPath()).orElse("");
  }

  static void convert(ChunkEvent.Load e) {
    if (!e.isNewChunk() || !(e.getLevel() instanceof ServerLevel l) || l.dimension() != Gehena.KEY) return;
    var chunk = e.getChunk();
    boolean changed = false;
    for (var section : chunk.getSections()) {
      if (section.hasOnlyAir() || !section.maybeHas(st -> ROLES.containsKey(st.getBlock()))) continue;
      for (int y = 0; y < 16; y++)
        for (int z = 0; z < 16; z++)
          for (int x = 0; x < 16; x++) {
            var st = section.getBlockState(x, y, z);
            if (!ROLES.containsKey(st.getBlock())) continue;
            var to = target(st.getBlock(), biomeName(section.getNoiseBiome(x >> 2, y >> 2, z >> 2)));
            if (to == null) continue;
            section.setBlockState(x, y, z, swap(st, to), false);
            changed = true;
          }
    }
    if (changed) chunk.markUnsaved();
  }
}
