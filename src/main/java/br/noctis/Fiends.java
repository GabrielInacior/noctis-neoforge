package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.FluidTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.block.Block;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.event.entity.RegisterSpawnPlacementsEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The native creatures of Gehena, one or two per region. Each has its own rig, numbers and one
 * signature trick, run from a shared class. Biome spawners in tools/gehena_world.py place them.
 */
final class Fiends {
  /**
   * SUMMON calls up to three small allies (MINION), WARD heals and shields nearby fiends, LASH drags its prey
   * closer, MIASMA fouls the air around it with a poison cloud.
   * The Limiar's own tricks: MIRROR replays the last art its prey cast, FERRY drags prey toward deep water, WEAVE lays a
   * blinding mist and steps into it, SWARM dives in a pack and dazzles, OMEN is no attack at all: a neutral blessing.
   */
  enum Trick { LEAP, BURN, FREEZE, FLY, SHRIEK, BURROW, DRAIN, SPLIT, CHARGE, BLINK, SHOOT, BURST, SUMMON, WARD, LASH, MIASMA, MIRROR, FERRY, WEAVE, SWARM, OMEN }

  /** Summoners and the kind they call. */
  static final Map<String, String> MINION = Map.of("willow_wretch", "tear_moth", "vampire_matriarch", "vampire_bat", "packlord_werewolf", "young_werewolf");

  record Kind(String id, String name, String rig, int hp, int dmg, double speed, double scale, boolean flying, int color, Trick trick, String biomes) {
    /**
     * Depth of the place a monster lives in: 0 the Overworld, 1 the outer lands of Gehena, 2 its far
     * lands, 3 its deepest caves and catacombs. The hp, dmg and speed in the table are the Overworld
     * base; Gehena multiplies them for players of level 55 to 100 in Exalted and Eternal gear.
     */
    int tier() {
      return biomes.contains("overworld") || limiar() ? 0 : gehenaTier(biomes);
    }

    /** True for the creatures that live only in the Limiar (habitats written as "limiar:biome biome"). */
    boolean limiar() {
      return biomes.startsWith("limiar:");
    }

    /** Hit points as spawned. */
    int maxHealth() {
      return Math.round(hp * new float[] {1f, 30f, 34f, 44f}[tier()]);
    }

    /** What a kill is worth in Blood XP: the health this kind had before the rise of the world (docs/MIGHT.md), so the XP road is unchanged. */
    int xpHealth() {
      return Math.round(hp * new float[] {1f, 8f, 12f, 16f}[tier()]);
    }

    /** Melee and ranged damage as spawned. */
    double bite() {
      return dmg * new double[] {1, 5.5, 5.8, 8}[tier()];
    }
    /** Hitbox width and height before scale, fitted to each rig. */
    float[] box() {
      return switch (id) {
        case "blood_leech" -> new float[] {1.1f, .8f};
        case "vampire_bat" -> new float[] {.8f, .9f};
        case "wild_werewolf" -> new float[] {1f, 2.7f};
        case "wendigo" -> new float[] {.9f, 2.2f};
        case "young_werewolf" -> new float[] {.9f, 2f};
        case "scarred_werewolf" -> new float[] {1.2f, 2.9f};
        case "packlord_werewolf" -> new float[] {1.8f, 4.1f};
        case "thorn_stalker" -> new float[] {1f, 1.2f};
        case "spire_gargoyle" -> new float[] {1f, 1.7f};
        case "cinder_imp" -> new float[] {.6f, 1.6f};
        case "ash_revenant" -> new float[] {1.2f, 1.9f};
        case "mirror_double" -> new float[] {.75f, 2.1f};
        case "ferryman" -> new float[] {.8f, 2.4f};
        case "mist_weaver" -> new float[] {1.1f, 2.3f};
        case "lantern_moth" -> new float[] {.9f, .9f};
        case "silver_stag" -> new float[] {1.1f, 1.9f};
        default -> new float[] {.7f, 2f};
      };
    }
  }

  /** Depth tier (1 to 3) of a Gehena biome id, or of a list of them: how hard its natives hit. */
  static int gehenaTier(String biomes) {
    for (String deep : new String[] {"charnel_fields", "flesh_maw", "vein_caverns", "hollow_deeps", "frozen_catacombs"})
      if (biomes.contains(deep)) return 3;
    for (String far : new String[] {"ivory_wastes", "glacier_of_sorrow", "salt_of_ashes", "penitent_dunes", "obsidian_spires"})
      if (biomes.contains(far)) return 2;
    return 1;
  }

  static final Kind[] KINDS = {
    new Kind("thorn_stalker", "Thorn Stalker", "fiend_thorn_stalker", 30, 6, .34, 1.0, false, 0xb0143c, Trick.LEAP, "thornlands charnel_fields"),
    new Kind("mourner", "Mourner", "fiend_mourner", 26, 5, .24, 1.0, false, 0x5a4a6a, Trick.SHRIEK, "weeping_grove"),
    new Kind("blood_leech", "Blood Leech", "fiend_blood_leech", 22, 4, .3, .9, false, 0x8a0018, Trick.DRAIN, "sanguine_sea vein_caverns flesh_maw"),
    new Kind("ivory_ghoul", "Ivory Ghoul", "fiend_ivory_ghoul", 34, 6, .28, 1.05, false, 0xe8e0c8, Trick.CHARGE, "ivory_wastes charnel_fields"),
    new Kind("glass_wraith", "Glass Wraith", "fiend_glass_wraith", 24, 5, .3, 1.0, true, 0x9fb7ff, Trick.BLINK, "mirror_lakes hollow_deeps"),
    new Kind("cinder_imp", "Cinder Imp", "fiend_cinder_imp", 18, 4, .36, .8, false, 0xff6a1e, Trick.BURN, "ember_fen"),
    new Kind("spire_gargoyle", "Spire Gargoyle", "fiend_spire_gargoyle", 40, 7, .3, 1.1, true, 0x4a3a6a, Trick.FLY, "obsidian_spires"),
    new Kind("frost_wight", "Frost Wight", "fiend_frost_wight", 32, 6, .26, 1.05, false, 0x9adfff, Trick.FREEZE, "glacier_of_sorrow frozen_catacombs"),
    new Kind("ash_revenant", "Ash Revenant", "fiend_ash_revenant", 36, 7, .25, 1.1, false, 0x8a8f99, Trick.SPLIT, "salt_of_ashes"),
    new Kind("dune_flagellant", "Dune Flagellant", "fiend_dune_flagellant", 30, 6, .3, 1.0, false, 0xe0b040, Trick.BURROW, "penitent_dunes"),
    // The Overworld's own horrors.
    new Kind("feral_vampire", "Feral Vampire", "fiend_feral_vampire", 28, 5, .32, 1.0, false, 0xb0102a, Trick.DRAIN, "overworld:#minecraft:is_forest"),
    new Kind("wild_werewolf", "Wild Werewolf", "fiend_wild_werewolf", 34, 7, .36, 1.1, false, 0x6a5a4a, Trick.LEAP, "overworld:#minecraft:is_taiga"),
    new Kind("ghoul", "Ghoul", "fiend_ghoul", 26, 5, .27, 1.0, false, 0x6f7a5a, Trick.CHARGE, "overworld:minecraft:swamp"),
    new Kind("vampire_bat", "Vampire Bat", "fiend_vampire_bat", 14, 4, .3, .7, true, 0x3a1018, Trick.FLY, "overworld:#minecraft:is_overworld"),
    new Kind("zealot_hunter", "Zealot Hunter", "fiend_zealot_hunter", 30, 6, .3, 1.0, false, 0xe0a040, Trick.BURN, "overworld:minecraft:plains"),
    new Kind("wendigo", "Wendigo", "fiend_wendigo", 40, 8, .34, 1.25, false, 0xcfe6ff, Trick.FREEZE, "overworld:#minecraft:spawns_snow_foxes"),
    new Kind("wailing_spirit", "Wailing Spirit", "fiend_wailing_spirit", 20, 4, .28, 1.0, true, 0xbfe6ff, Trick.SHRIEK, "overworld:#minecraft:is_overworld"),
    new Kind("plague_zombie", "Plague Zombie", "fiend_plague_zombie", 26, 5, .25, 1.0, false, 0x7a8a4a, Trick.DRAIN, "overworld:#minecraft:is_overworld"),
    new Kind("bloated_corpse", "Bloated Corpse", "fiend_bloated_corpse", 30, 4, .2, 1.15, false, 0x8a9a5a, Trick.BURST, "overworld:minecraft:swamp"),
    new Kind("grave_knight", "Grave Knight", "fiend_grave_knight", 44, 8, .27, 1.1, false, 0x5a5a6a, Trick.CHARGE, "overworld:#minecraft:is_overworld"),
    new Kind("crypt_archer", "Crypt Archer", "fiend_crypt_archer", 22, 3, .3, 1.0, false, 0xd8d0b8, Trick.SHOOT, "overworld:#minecraft:is_overworld"),
    // Second roster: three or more natives for every Gehena region.
    new Kind("briar_hound", "Briar Hound", "fiend_briar_hound", 22, 5, .38, 1.0, false, 0x9a1838, Trick.LEAP, "thornlands"),
    new Kind("rose_widow", "Rose Widow", "fiend_rose_widow", 24, 4, .26, 1.0, false, 0xd23a5a, Trick.SHOOT, "thornlands"),
    new Kind("willow_wretch", "Willow Wretch", "fiend_willow_wretch", 46, 7, .2, 1.0, false, 0x6a5a7a, Trick.SUMMON, "weeping_grove"),
    new Kind("tear_moth", "Tear Moth", "fiend_tear_moth", 12, 3, .3, 1.0, true, 0xb8a8e8, Trick.DRAIN, "weeping_grove"),
    new Kind("drowned_sailor", "Drowned Sailor", "fiend_drowned_sailor", 38, 7, .22, 1.0, false, 0x4a6a6a, Trick.LASH, "sanguine_sea"),
    new Kind("gore_manta", "Gore Manta", "fiend_gore_manta", 30, 6, .3, 1.0, true, 0xa01830, Trick.FLY, "sanguine_sea"),
    new Kind("ossuary_brute", "Ossuary Brute", "fiend_ossuary_brute", 56, 9, .2, 1.0, false, 0xd8d0b8, Trick.CHARGE, "ivory_wastes"),
    new Kind("bone_chorister", "Bone Chorister", "fiend_bone_chorister", 20, 3, .22, 1.0, false, 0xf0ead0, Trick.WARD, "ivory_wastes"),
    new Kind("shard_dancer", "Shard Dancer", "fiend_shard_dancer", 22, 6, .34, 1.0, false, 0xc8d8ff, Trick.BLINK, "mirror_lakes"),
    new Kind("glass_heron", "Glass Heron", "fiend_glass_heron", 18, 5, .28, 1.0, true, 0xdfe9ff, Trick.SHOOT, "mirror_lakes"),
    new Kind("ember_toad", "Ember Toad", "fiend_ember_toad", 30, 5, .26, 1.0, false, 0xe8742a, Trick.LEAP, "ember_fen"),
    new Kind("fen_wisp", "Fen Wisp", "fiend_fen_wisp", 10, 4, .34, 1.0, true, 0xffb04a, Trick.BURN, "ember_fen"),
    new Kind("obsidian_sentinel", "Obsidian Sentinel", "fiend_obsidian_sentinel", 70, 10, .18, 1.0, false, 0x3a2a5a, Trick.CHARGE, "obsidian_spires"),
    new Kind("spire_harpy", "Spire Harpy", "fiend_spire_harpy", 24, 5, .3, 1.0, true, 0x8a4aa0, Trick.SHRIEK, "obsidian_spires"),
    new Kind("rime_wraith", "Rime Wraith", "fiend_rime_wraith", 22, 5, .28, 1.0, true, 0xc8f0ff, Trick.FREEZE, "glacier_of_sorrow frozen_catacombs"),
    new Kind("winter_hound", "Winter Hound", "fiend_winter_hound", 24, 6, .38, 1.0, false, 0xd8ecff, Trick.LEAP, "glacier_of_sorrow"),
    new Kind("ice_ghoul", "Ice Ghoul", "fiend_ice_ghoul", 36, 6, .27, 1.0, false, 0x7ab0c8, Trick.DRAIN, "frozen_catacombs"),
    new Kind("frozen_knight", "Frozen Knight", "fiend_frozen_knight", 52, 9, .2, 1.0, false, 0xa8d0f0, Trick.CHARGE, "frozen_catacombs"),
    new Kind("salt_husk", "Salt Husk", "fiend_salt_husk", 34, 6, .22, 1.0, false, 0xe8e4e0, Trick.BURST, "salt_of_ashes"),
    new Kind("crystal_scorpion", "Crystal Scorpion", "fiend_crystal_scorpion", 28, 7, .32, 1.0, false, 0xd8d0f0, Trick.SHOOT, "salt_of_ashes"),
    new Kind("dune_scarab", "Dune Scarab", "fiend_dune_scarab", 26, 5, .3, 1.0, false, 0xd8a828, Trick.CHARGE, "penitent_dunes"),
    new Kind("censer_monk", "Censer Monk", "fiend_censer_monk", 30, 5, .24, 1.0, false, 0xe0b040, Trick.WARD, "penitent_dunes"),
    new Kind("charnel_crow", "Charnel Crow", "fiend_charnel_crow", 14, 4, .34, 1.0, true, 0x6a6a74, Trick.FLY, "charnel_fields"),
    new Kind("pit_butcher", "Pit Butcher", "fiend_pit_butcher", 60, 10, .2, 1.0, false, 0x8a8f99, Trick.CHARGE, "charnel_fields"),
    new Kind("gore_crawler", "Gore Crawler", "fiend_gore_crawler", 30, 6, .3, 1.0, false, 0xb02838, Trick.LEAP, "flesh_maw"),
    new Kind("sinew_flayer", "Sinew Flayer", "fiend_sinew_flayer", 34, 6, .28, 1.0, false, 0xc04050, Trick.DRAIN, "flesh_maw"),
    new Kind("vein_spinner", "Vein Spinner", "fiend_vein_spinner", 26, 5, .3, 1.0, false, 0x9a1030, Trick.LASH, "vein_caverns"),
    new Kind("clot_golem", "Clot Golem", "fiend_clot_golem", 64, 8, .18, 1.0, false, 0x6a0a1a, Trick.SPLIT, "vein_caverns"),
    new Kind("lantern_angler", "Lantern Angler", "fiend_lantern_angler", 24, 6, .28, 1.0, true, 0x8ab8ff, Trick.BLINK, "hollow_deeps"),
    new Kind("echo_wretch", "Echo Wretch", "fiend_echo_wretch", 32, 8, .3, 1.0, false, 0xa8b8d8, Trick.CHARGE, "hollow_deeps"),
    // Variants of the Overworld families: rarer and deeper in their biome lists.
    new Kind("feral_scout", "Feral Scout", "fiend_feral_scout", 20, 4, .38, 1.0, false, 0xb8a0a8, Trick.LEAP, "overworld:#minecraft:is_forest"),
    new Kind("feral_brute", "Feral Brute", "fiend_feral_brute", 52, 8, .26, 1.0, false, 0x8a2a30, Trick.CHARGE, "overworld:minecraft:dark_forest"),
    new Kind("vampire_matriarch", "Vampire Matriarch", "fiend_vampire_matriarch", 60, 7, .28, 1.0, false, 0xc01838, Trick.SUMMON, "overworld:minecraft:dark_forest"),
    new Kind("young_werewolf", "Young Werewolf", "fiend_young_werewolf", 22, 5, .4, 1.0, false, 0x8a7a66, Trick.LEAP, "overworld:#minecraft:is_taiga"),
    new Kind("scarred_werewolf", "Scarred Werewolf", "fiend_scarred_werewolf", 48, 9, .32, 1.0, false, 0x5a4a3a, Trick.CHARGE, "overworld:#minecraft:is_taiga"),
    new Kind("packlord_werewolf", "Packlord", "fiend_packlord_werewolf", 80, 10, .3, 1.0, false, 0xc8b8a0, Trick.SUMMON, "overworld:minecraft:old_growth_pine_taiga"),
    new Kind("gravedigger", "Gravedigger", "fiend_gravedigger", 34, 6, .26, 1.0, false, 0x6a7a4a, Trick.BURROW, "overworld:#minecraft:is_forest"),
    new Kind("swamp_ghoul", "Swamp Ghoul", "fiend_swamp_ghoul", 30, 5, .28, 1.0, false, 0x5a8a4a, Trick.DRAIN, "overworld:minecraft:swamp"),
    new Kind("plague_doctor", "Plague Doctor", "fiend_plague_doctor", 32, 4, .26, 1.0, false, 0x8aa040, Trick.MIASMA, "overworld:#minecraft:is_jungle"),
    new Kind("plague_hulk", "Plague Hulk", "fiend_plague_hulk", 70, 8, .2, 1.0, false, 0x9aaa50, Trick.CHARGE, "overworld:minecraft:swamp"),
    new Kind("zealot_marksman", "Zealot Marksman", "fiend_zealot_marksman", 24, 4, .3, 1.0, false, 0xf0c060, Trick.SHOOT, "overworld:minecraft:plains"),
    new Kind("zealot_pyrebearer", "Zealot Pyre-Bearer", "fiend_zealot_pyrebearer", 46, 7, .24, 1.0, false, 0xff8a30, Trick.BURN, "overworld:#minecraft:is_savanna"),
    new Kind("crypt_arbalist", "Crypt Arbalist", "fiend_crypt_arbalist", 30, 4, .26, 1.0, false, 0xc8c0a8, Trick.SHOOT, "overworld:#minecraft:is_overworld"),
    new Kind("pyre_archer", "Pyre Archer", "fiend_pyre_archer", 26, 3, .3, 1.0, false, 0xff7a2a, Trick.SHOOT, "overworld:minecraft:desert"),
    new Kind("grave_champion", "Grave Champion", "fiend_grave_champion", 70, 10, .25, 1.0, false, 0x6a6a7a, Trick.CHARGE, "overworld:#minecraft:is_overworld"),
    new Kind("grave_herald", "Grave Herald", "fiend_grave_herald", 40, 5, .24, 1.0, false, 0x7a8ab0, Trick.WARD, "overworld:#minecraft:is_overworld"),
    // The Limiar's own ecology (docs/LIMIAR.md): spirits of the twilight borderland, no Gehena blood and no Overworld mobs.
    new Kind("mirror_double", "Mirror Double", "fiend_mirror_double", 38, 6, .3, 1.0, false, 0xcfe0ff, Trick.MIRROR, "limiar:shrine_downs wraith_moors pale_heath fang_thicket"),
    new Kind("ferryman", "Ferryman Wraith", "fiend_ferryman", 52, 7, .22, 1.0, false, 0x6a7ab0, Trick.FERRY, "limiar:mirror_shallows gloam_marsh spirit_fen"),
    new Kind("mist_weaver", "Mist Weaver", "fiend_mist_weaver", 34, 5, .26, 1.0, false, 0xb8c4d8, Trick.WEAVE, "limiar:wraith_moors gloam_marsh mist_grove"),
    new Kind("lantern_moth", "Lantern Moth", "fiend_lantern_moth", 10, 3, .34, 1.0, true, 0xc8f4d8, Trick.SWARM, "limiar:silverwood spirit_fen mist_grove rootfall"),
    new Kind("silver_stag", "Silver Stag", "fiend_silver_stag", 30, 0, .38, 1.0, false, 0xdfe9ff, Trick.OMEN, "limiar:silverwood pale_heath shrine_downs moon_pinewood mist_grove")
  };

  /** Fiends a quest may ask for in Gehena: the Limiar's spirits never cross the mirror. */
  static Kind[] gehenaQuestKinds() {
    return Arrays.stream(KINDS).filter(k -> !k.limiar()).toArray(Kind[]::new);
  }

  /** Quarry a quest may ask for in the Limiar: its spirits and the strays and scarred wolves of the packs, never an Overworld or Gehena monster. */
  static Kind[] limiarQuestKinds() {
    return Arrays.stream(KINDS).filter(k -> k.limiar() || k.id().equals("wild_werewolf") || k.id().equals("scarred_werewolf")).toArray(Kind[]::new);
  }

  /** Blocks the Limiar's land creatures stand on when they spawn naturally (data/noctis/tags/block/limiar_ground.json). */
  static final TagKey<Block> LIMIAR_GROUND = TagKey.create(Registries.BLOCK, Identifier.fromNamespaceAndPath("noctis", "limiar_ground"));

  /** The call of each Limiar creature is a voice that already exists: no new audio. */
  static String voice(Kind k) {
    return switch (k.id()) {
      case "mirror_double" -> "glass_wraith";
      case "ferryman" -> "drowned_sailor";
      case "mist_weaver" -> "mourner";
      case "lantern_moth" -> "tear_moth";
      case "silver_stag" -> "bone_chorister";
      default -> k.id();
    };
  }

  /** The last art a player cast and when: the Mirror Double plays it back at them. */
  record Echo(Spellcraft.Spell spell, long at) {}

  static final Map<UUID, Echo> ECHOES = new java.util.concurrent.ConcurrentHashMap<>();

  /** Called from Spellcraft.cast: remembers the art. */
  static void noted(Player p, Spellcraft.Spell s) {
    ECHOES.put(p.getUUID(), new Echo(s, p.level().getGameTime()));
  }

  /**
   * Natural spawn rule of the Limiar's creatures: never in Peaceful, no light rule (the Limiar is a permanent dusk), land
   * creatures on the Limiar ground blocks only, the ferryman within a few blocks of water, the stag a little rarer. Spawners,
   * eggs and commands are not restricted.
   */
  static boolean limiarSpawn(String id, net.minecraft.world.level.ServerLevelAccessor level, EntitySpawnReason reason, BlockPos pos, net.minecraft.util.RandomSource random) {
    if (level.getDifficulty() == net.minecraft.world.Difficulty.PEACEFUL && !id.equals("silver_stag")) return false;
    if (reason != EntitySpawnReason.NATURAL && reason != EntitySpawnReason.CHUNK_GENERATION) return true;
    if (!level.getBlockState(pos.below()).is(LIMIAR_GROUND)) return false;
    if (id.equals("ferryman")) {
      for (BlockPos q : BlockPos.betweenClosed(pos.offset(-5, -2, -5), pos.offset(5, 0, 5)))
        if (level.getFluidState(q).is(FluidTags.WATER)) return true;
      return false;
    }
    return !id.equals("silver_stag") || random.nextInt(3) == 0;
  }

  static int indexOf(String id) {
    for (int i = 0; i < KINDS.length; i++) if (KINDS[i].id().equals(id)) return i;
    return -1;
  }

  /** Creatures of the Sanguine Sea and the Mirror Lakes breathe water. */
  static boolean aquatic(Kind k) {
    return k.biomes().contains("sanguine_sea") || k.biomes().contains("mirror_lakes");
  }

  static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, "noctis");
  static final List<DeferredHolder<EntityType<?>, EntityType<Fiend>>> HOLDERS = new ArrayList<>();

  static void init(IEventBus bus) {
    for (int i = 0; i < KINDS.length; i++) {
      var k = KINDS[i];
      int kind = i;
      HOLDERS.add(TYPES.register(k.id, () -> EntityType.Builder.<Fiend>of((t, l) -> new Fiend(t, l, kind), MobCategory.MONSTER)
          .sized(k.box()[0] * (float) k.scale, k.box()[1] * (float) k.scale)
          .eyeHeight(k.box()[1] * .85f * (float) k.scale)
          .clientTrackingRange(10)
          .build(ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath("noctis", k.id)))));
    }
    TYPES.register(bus);
    bus.addListener((EntityAttributeCreationEvent e) -> {
      for (int i = 0; i < KINDS.length; i++) {
        var k = KINDS[i];
        e.put(HOLDERS.get(i).get(), Monster.createMonsterAttributes()
            .add(Attributes.MAX_HEALTH, Math.min(1024, k.maxHealth()))
            .add(Attributes.ATTACK_DAMAGE, k.bite())
            .add(Attributes.MOVEMENT_SPEED, k.speed)
            .add(Attributes.FOLLOW_RANGE, 32)
            .add(Attributes.ARMOR, Math.min(24, k.hp / 8.0 * (1 + k.tier() * .7)))
            .add(Attributes.FLYING_SPEED, .5)
            .build());
      }
    });
    bus.addListener((RegisterSpawnPlacementsEvent e) -> {
      for (int i = 0; i < HOLDERS.size(); i++) {
        var h = HOLDERS.get(i);
        if (KINDS[i].limiar()) {
          String id = KINDS[i].id();
          e.register(h.get(), SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
              (type, level, reason, pos, random) -> limiarSpawn(id, level, reason, pos, random),
              RegisterSpawnPlacementsEvent.Operation.REPLACE);
        }
        // Flyers of the open sea have no floor to stand on: they may appear in the air above the water.
        else if (KINDS[i].flying() && aquatic(KINDS[i])) {
          Kind kind = KINDS[i];
          e.register(h.get(), SpawnPlacementTypes.NO_RESTRICTIONS, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
              (type, level, reason, pos, random) -> SpawnGate.air(kind, level, reason, pos, random),
              RegisterSpawnPlacementsEvent.Operation.REPLACE);
        }
        // Creatures of the blood seas and lakes spawn in the blood (it is in the water fluid tag) or on dry ground beside it.
        else if (aquatic(KINDS[i])) {
          Kind kind = KINDS[i];
          e.register(h.get(), (level, pos, type) -> SpawnPlacementTypes.ON_GROUND.isSpawnPositionOk(level, pos, type)
                  || SpawnPlacementTypes.IN_WATER.isSpawnPositionOk(level, pos, type), Heightmap.Types.OCEAN_FLOOR,
              (type, level, reason, pos, random) -> SpawnGate.land(kind, type, level, reason, pos, random),
              RegisterSpawnPlacementsEvent.Operation.REPLACE);
        }
        else {
          Kind kind = KINDS[i];
          e.register(h.get(), SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
              (type, level, reason, pos, random) -> SpawnGate.land(kind, type, level, reason, pos, random),
              RegisterSpawnPlacementsEvent.Operation.REPLACE);
        }
      }
    });
  }

  static class Fiend extends Monster {
    final int kind;
    int trickClock;
    /** The Mist Weaver's mist: where it lies and until when (game time). */
    net.minecraft.world.phys.Vec3 mistAt;
    long mistEnd;

    @Override
    protected net.minecraft.sounds.SoundEvent getAmbientSound() {
      return Sounds.get("voice." + voice(KINDS[kind]) + ".ambient");
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
      return Sounds.get("voice." + voice(KINDS[kind]) + ".hurt");
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
      return Sounds.get("voice." + voice(KINDS[kind]) + ".death");
    }

    Fiend(EntityType<? extends Monster> type, Level level, int kind) {
      super(type, level);
      this.kind = kind;
      xpReward = 10;
      if (KINDS[kind].flying) setNoGravity(false);
      if (!level.isClientSide()) {
        getPersistentData().putInt("xpHp", KINDS[kind].xpHealth());
        if (KINDS[kind].maxHealth() > 1024) getPersistentData().putInt("virtualHp", KINDS[kind].maxHealth());
      }
    }

    Kind data() {
      return KINDS[kind];
    }

    /**
     * The fiends of the Overworld rosters also haunt Gehena (tools/gehena_world.py ECOLOGY). Their table numbers are the
     * Overworld base, so a natural spawn, egg or spawner in Gehena scales them to the tier of the biome they stand in, as
     * the registered attributes do for the natives.
     */
    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty, EntitySpawnReason reason, SpawnGroupData group) {
      var out = super.finalizeSpawn(level, difficulty, reason, group);
      if (data().tier() == 0 && !data().limiar() && level.getLevel().dimension() == Gehena.KEY) {
        int tier = gehenaTier(level.getBiome(blockPosition()).unwrapKey().map(k -> k.identifier().getPath()).orElse(""));
        var id = Identifier.fromNamespaceAndPath("noctis", "gehena_tier");
        getPersistentData().putInt("xpHp", Math.round(data().hp * new float[] {1f, 8f, 12f, 16f}[tier]));
        Might.setHealth(this, data().hp * new float[] {1f, 30f, 34f, 44f}[tier]);
        gehenaMod(Attributes.ATTACK_DAMAGE, id, new float[] {1f, 5.5f, 5.8f, 8f}[tier] - 1);
        gehenaMod(Attributes.ARMOR, id, tier * .7f);
      } else if (data().tier() == 0 && !level.getLevel().isClientSide()) {
        // The world rises with the nearest bound player, up to the level the Overworld and the Limiar were made for.
        int near = Might.nearestLevel(level.getLevel(), position());
        Might.zoneBody(this, Math.min(near, Might.NATIVE_CAP), 1.0);
        Might.elite(this, near, getRandom().nextDouble()); // past the native cap a share of them are Elites (docs/MIGHT.md 6.5)
      }
      return out;
    }

    private void gehenaMod(net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> attribute, Identifier id, double by) {
      var instance = getAttribute(attribute);
      if (instance != null && !instance.hasModifier(id))
        instance.addPermanentModifier(new net.minecraft.world.entity.ai.attributes.AttributeModifier(id, by, net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_MULTIPLIED_BASE));
    }

    @Override
    public boolean canBreatheUnderwater() {
      return aquatic(KINDS[kind]);
    }

    /** Longer swings so the rig's strike clip plays at its designed pace. */
    @Override
    public int getCurrentSwingDuration() {
      return 10;
    }

    @Override
    protected void registerGoals() {
      // registerGoals runs inside the Mob constructor, before `kind` is set: read the kind from the entity type.
      if (net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(getType()).getPath().equals("silver_stag")) {
        // The omen is shy: it keeps its distance, bolts when hurt and never hunts.
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(1, new PanicGoal(this, 1.7));
        goalSelector.addGoal(2, new AvoidEntityGoal<>(this, Player.class, 6f, 1.0, 1.4));
        goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, .7));
        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 12));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));
        return;
      }
      goalSelector.addGoal(0, new FloatGoal(this));
      goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.1, false));
      goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, .8));
      goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 12));
      goalSelector.addGoal(7, new RandomLookAroundGoal(this));
      targetSelector.addGoal(1, new HurtByTargetGoal(this));
      targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    @Override
    public boolean causeFallDamage(double distance, float multiplier, DamageSource source) {
      return !data().flying && super.causeFallDamage(distance, multiplier, source);
    }

    @Override
    protected void customServerAiStep(ServerLevel l) {
      super.customServerAiStep(l);
      var t = getTarget();
      var k = data();
      if (tickCount % 10 == 0) l.sendParticles(new DustParticleOptions(k.color, .9f), getX(), getY() + getBbHeight() * .6, getZ(), 1, .2, .3, .2, 0);
      if (k.trick == Trick.OMEN) {
        omen(l);
        return;
      }
      if (mistAt != null) mist(l);
      if (t == null || !t.isAlive()) return;
      // The ferryman keeps what the water takes: a swimmer in its reach sinks into the dark and cannot kick free.
      if (k.trick == Trick.FERRY && t.isInWater() && distanceToSqr(t) < 400 && tickCount % 20 == 0) {
        buff(t, MobEffects.DARKNESS, 100, 0);
        buff(t, MobEffects.SLOWNESS, 60, 1);
        t.setDeltaMovement(t.getDeltaMovement().add(0, -.12, 0));
        t.hurtMarked = true;
        l.sendParticles(ParticleTypes.BUBBLE_COLUMN_UP, t.getX(), t.getY() + .3, t.getZ(), 10, .3, .1, .3, .02);
      }
      trickClock++;
      double dist = distanceToSqr(t);
      // Flyers hover a little above their prey.
      if (k.flying) {
        var want = t.position().add(0, 2.5, 0).subtract(position());
        setDeltaMovement(getDeltaMovement().scale(.8).add(want.normalize().scale(.06)));
        hurtMarked = true;
      }
      if (trickClock < 80) return;
      switch (k.trick) {
        case LEAP -> {
          if (dist < 100 && dist > 9 && onGround()) {
            var to = t.position().subtract(position());
            setDeltaMovement(to.x * .18, .6, to.z * .18);
            hurtMarked = true;
            trickClock = 0;
          }
        }
        case BURN -> {
          if (dist < 64) {
            for (int i = 1; i <= 10; i++) {
              var v = getEyePosition().lerp(t.getEyePosition(), i / 10.);
              l.sendParticles(ParticleTypes.FLAME, v.x, v.y, v.z, 1, .05, .05, .05, 0);
            }
            t.igniteForSeconds(4);
            trickClock = 0;
          }
        }
        case FREEZE -> {
          if (dist < 36) {
            buff(t, MobEffects.SLOWNESS, 80, 2);
            t.setTicksFrozen(Math.min(t.getTicksRequiredToFreeze() + 60, t.getTicksFrozen() + 120));
            l.sendParticles(ParticleTypes.SNOWFLAKE, t.getX(), t.getY() + 1, t.getZ(), 30, .4, .6, .4, .05);
            trickClock = 0;
          }
        }
        case FLY -> {
          if (dist < 144) {
            var to = t.position().subtract(position()).normalize();
            setDeltaMovement(to.scale(1.1));
            hurtMarked = true;
            trickClock = 40;
          }
        }
        case SHRIEK -> {
          if (dist < 100) {
            for (var p : l.getEntitiesOfClass(Player.class, getBoundingBox().inflate(10))) {
              buff(p, MobEffects.DARKNESS, 80, 0);
              buff(p, MobEffects.WEAKNESS, 80, 0);
            }
            l.playSound(null, blockPosition(), Sounds.get("boss.seraph_choir"), SoundSource.HOSTILE, .8f, 1.5f);
            trickClock = 0;
          }
        }
        case BURROW -> {
          if (dist < 256 && dist > 16) {
            l.sendParticles(ParticleTypes.CAMPFIRE_COSY_SMOKE, getX(), getY() + .2, getZ(), 12, .3, .1, .3, .02);
            var behind = t.position().add(t.getLookAngle().scale(-2));
            teleportTo(behind.x, t.getY(), behind.z);
            l.sendParticles(ParticleTypes.CAMPFIRE_COSY_SMOKE, getX(), getY() + .2, getZ(), 12, .3, .1, .3, .02);
            trickClock = 0;
          }
        }
        case DRAIN -> {
          if (dist < 25 && t.hurtServer(l, damageSources().mobAttack(this), 3)) {
            heal(3);
            l.sendParticles(new DustParticleOptions(0x8a0018, 1.2f), t.getX(), t.getEyeY(), t.getZ(), 10, .2, .2, .2, 0);
            trickClock = 40;
          }
        }
        case SPLIT -> {
          if (getHealth() < getMaxHealth() * .5f && !getPersistentData().contains("split")) {
            getPersistentData().putBoolean("split", true);
            for (int i = 0; i < 2; i++) {
              var child = HOLDERS.get(kind).get().create(l, EntitySpawnReason.MOB_SUMMONED);
              if (child == null) continue;
              child.snapTo(getX() + (i * 2 - 1), getY(), getZ(), getYRot(), 0);
              child.getPersistentData().putBoolean("split", true);
              child.getAttribute(Attributes.SCALE).setBaseValue(.6);
              child.getAttribute(Attributes.MAX_HEALTH).setBaseValue(12);
              child.setHealth(12);
              l.addFreshEntity(child);
            }
            l.sendParticles(ParticleTypes.WHITE_ASH, getX(), getY() + 1, getZ(), 40, .5, .8, .5, .05);
            trickClock = 0;
          }
        }
        case CHARGE -> {
          if (dist < 144 && dist > 16 && onGround()) {
            var to = t.position().subtract(position()).normalize();
            setDeltaMovement(to.x * 1.2, .1, to.z * 1.2);
            hurtMarked = true;
            trickClock = 0;
          }
        }
        case SHOOT -> {
          if (dist < 400 && hasLineOfSight(t)) {
            var arrow = new net.minecraft.world.entity.projectile.arrow.Arrow(l, this, new ItemStack(net.minecraft.world.item.Items.ARROW), null);
            var to = t.getEyePosition().subtract(getEyePosition());
            arrow.setPos(getX(), getEyeY() - .1, getZ());
            arrow.shoot(to.x, to.y + to.length() * .12, to.z, 1.8f, 4);
            arrow.setBaseDamage(3);
            arrow.igniteForSeconds(t.getRandom().nextInt(3) == 0 ? 4 : 0);
            l.addFreshEntity(arrow);
            l.playSound(null, blockPosition(), net.minecraft.sounds.SoundEvents.SKELETON_SHOOT, net.minecraft.sounds.SoundSource.HOSTILE, 1, 1);
            trickClock = 40;
          }
        }
        case BURST -> {}
        case SUMMON -> {
          String minion = MINION.get(k.id());
          int idx = minion == null ? -1 : indexOf(minion);
          if (idx >= 0 && dist < 576) {
            int alive = l.getEntitiesOfClass(Fiend.class, getBoundingBox().inflate(24), f -> f.getPersistentData().getIntOr("noctisChoir", -1) == getId()).size();
            for (int i = 0; i < 2 && alive + i < 3; i++) {
              var child = HOLDERS.get(idx).get().create(l, EntitySpawnReason.MOB_SUMMONED);
              if (child == null) continue;
              child.snapTo(getX() + (random.nextDouble() - .5) * 3, getY() + (KINDS[idx].flying ? 1 : 0), getZ() + (random.nextDouble() - .5) * 3, getYRot(), 0);
              child.getPersistentData().putInt("noctisChoir", getId());
              child.xpReward = 0;
              child.setTarget(t);
              l.addFreshEntity(child);
            }
            l.sendParticles(new DustParticleOptions(k.color, 1.4f), getX(), getY() + 1.2, getZ(), 24, .6, .6, .6, 0);
            l.playSound(null, blockPosition(), Sounds.get("boss.seraph_choir"), SoundSource.HOSTILE, .6f, 1.2f);
            trickClock = -40;
          }
        }
        case WARD -> {
          boolean any = false;
          for (var f : l.getEntitiesOfClass(Fiend.class, getBoundingBox().inflate(10), x -> x != this && x.isAlive())) {
            if (f.getHealth() < f.getMaxHealth()) f.heal(4);
            buff(f, MobEffects.RESISTANCE, 100, 0);
            l.sendParticles(new DustParticleOptions(k.color, 1f), f.getX(), f.getY() + f.getBbHeight() + .3, f.getZ(), 6, .3, .3, .3, 0);
            any = true;
          }
          heal(1);
          l.sendParticles(ParticleTypes.END_ROD, getX(), getY() + getBbHeight() + .2, getZ(), 8, .4, .3, .4, .02);
          trickClock = any ? 20 : 40;
        }
        case LASH -> {
          if (dist < 144 && dist > 9 && hasLineOfSight(t)) {
            var pull = position().subtract(t.position()).normalize().scale(.9);
            t.setDeltaMovement(t.getDeltaMovement().add(pull.x, .25, pull.z));
            t.hurtMarked = true;
            buff(t, MobEffects.SLOWNESS, 30, 1);
            for (int i = 1; i <= 12; i++) {
              var v = getEyePosition().lerp(t.getEyePosition(), i / 12.);
              l.sendParticles(new DustParticleOptions(k.color, 1f), v.x, v.y, v.z, 1, .03, .03, .03, 0);
            }
            l.playSound(null, blockPosition(), net.minecraft.sounds.SoundEvents.CHAIN_HIT, SoundSource.HOSTILE, 1, .8f);
            trickClock = 0;
          }
        }
        case MIASMA -> {
          if (dist < 49) {
            l.sendParticles(ParticleTypes.SNEEZE, getX(), getY() + 1, getZ(), 40, 1.4, .6, 1.4, .02);
            for (var p : l.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(4), x -> x == t || x instanceof Player)) {
              buff(p, MobEffects.POISON, 80, 0);
              buff(p, MobEffects.SLOWNESS, 60, 0);
            }
            trickClock = 0;
          }
        }
        case MIRROR -> mirror(l, t, dist);
        case FERRY -> {
          if (dist < 256 && hasLineOfSight(t)) {
            // Toward the nearest water within 12 blocks of the prey; with none in reach, it simply drags them to its pole.
            BlockPos water = nearestWater(l, t.blockPosition(), 12);
            var goal = water == null ? position() : net.minecraft.world.phys.Vec3.atBottomCenterOf(water);
            var pull = new Vec3(goal.x - t.getX(), 0, goal.z - t.getZ());
            if (pull.lengthSqr() > .04) pull = pull.normalize().scale(.9);
            t.setDeltaMovement(t.getDeltaMovement().add(pull.x, .25, pull.z));
            t.hurtMarked = true;
            buff(t, MobEffects.SLOWNESS, 40, 1);
            for (int i = 1; i <= 12; i++) {
              var v = getEyePosition().lerp(t.getEyePosition(), i / 12.);
              l.sendParticles(new DustParticleOptions(0xc8e0ff, 1f), v.x, v.y, v.z, 1, .03, .03, .03, 0);
            }
            l.playSound(null, blockPosition(), net.minecraft.sounds.SoundEvents.CHAIN_HIT, SoundSource.HOSTILE, 1, .6f);
            trickClock = 0;
          }
        }
        case WEAVE -> {
          if (dist < 576) {
            mistAt = t.position();
            mistEnd = l.getGameTime() + 120;
            mist(l);
            stepNear(l, t, 4);
            trickClock = 0;
          }
        }
        case SWARM -> {
          // A moth dives like any flyer, but a flight strikes together: the closer its kin, the harder each sting.
          if (dist < 144) {
            var to = t.position().add(0, t.getBbHeight() * .6, 0).subtract(position()).normalize();
            setDeltaMovement(to.scale(.9));
            hurtMarked = true;
            if (dist < 9) {
              int flock = Math.min(4, l.getEntitiesOfClass(Fiend.class, getBoundingBox().inflate(6), f -> f != this && f.kind == kind && f.isAlive()).size());
              buff(t, MobEffects.GLOWING, 100, 0);
              buff(t, MobEffects.BLINDNESS, 30 + flock * 10, 0);
              if (flock > 0) t.hurtServer(l, damageSources().mobAttack(this), flock);
              l.sendParticles(ParticleTypes.GLOW, t.getX(), t.getEyeY(), t.getZ(), 8, .3, .3, .3, .02);
            }
            trickClock = 40;
          }
        }
        case OMEN -> {}
        case BLINK -> {
          if (dist < 400) {
            l.sendParticles(ParticleTypes.REVERSE_PORTAL, getX(), getY() + 1, getZ(), 20, .3, .6, .3, .05);
            var side = new Vec3(t.getLookAngle().z, 0, -t.getLookAngle().x).scale(random.nextBoolean() ? 3 : -3);
            teleportTo(t.getX() + side.x, t.getY() + 1, t.getZ() + side.z);
            trickClock = 20;
          }
        }
      }
    }

    /** The Mirror Double plays the prey's last art back at them, or, with none to copy, strikes with their own reflection. */
    private void mirror(ServerLevel l, LivingEntity t, double dist) {
      if (dist >= 400 || !hasLineOfSight(t)) return;
      var echo = t instanceof Player pl ? ECHOES.get(pl.getUUID()) : null;
      var from = getEyePosition();
      l.sendParticles(ParticleTypes.REVERSE_PORTAL, getX(), getY() + 1, getZ(), 16, .3, .6, .3, .04);
      if (echo != null && l.getGameTime() - echo.at() < 1200) {
        var s = echo.spell();
        float dmg = Math.max(2f, Math.min(10f, s.dmg() * .6f));
        var style = switch (s.shape()) {
          case BOLT, LANCE -> SpellCue.Style.THREAD;
          case CONE -> SpellCue.Style.SWEEP;
          case NOVA, BURST -> SpellCue.Style.WAVE;
          case ZONE, TRAP -> SpellCue.Style.FIELD;
          case CHAIN -> SpellCue.Style.ARC;
          default -> SpellCue.Style.SIGIL;
        };
        if (s.shape() == Spellcraft.Shape.DASH || s.shape() == Spellcraft.Shape.BLINK) stepNear(l, t, 2);
        if (t instanceof ServerPlayer sp) SpellCue.send(sp, style, s, from, t.getEyePosition(), Math.max(1.5, s.size()));
        l.sendParticles(new DustParticleOptions(s.color(), 1.3f), t.getX(), t.getEyeY(), t.getZ(), 14, .3, .3, .3, 0);
        t.hurtServer(l, damageSources().magic(), dmg);
        l.playSound(null, blockPosition(), net.minecraft.sounds.SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 1.2f, .8f);
      } else {
        // Nothing to copy: the reflection of their own weapon arm. Weakness, and a small cut.
        buff(t, MobEffects.WEAKNESS, 60, 0);
        t.hurtServer(l, damageSources().magic(), 3);
        l.sendParticles(ParticleTypes.END_ROD, t.getX(), t.getEyeY(), t.getZ(), 10, .3, .3, .3, .02);
      }
      trickClock = 0;
    }

    /** The mist's upkeep: it drifts for six seconds, blinds whoever stands in it and mends the weaver. */
    private void mist(ServerLevel l) {
      if (mistAt == null) return;
      if (l.getGameTime() > mistEnd) {
        mistAt = null;
        return;
      }
      if (tickCount % 5 == 0) {
        l.sendParticles(ParticleTypes.CLOUD, mistAt.x, mistAt.y + .6, mistAt.z, 14, 1.8, .5, 1.8, .01);
        l.sendParticles(new DustParticleOptions(0xdde6f4, 1.8f), mistAt.x, mistAt.y + 1, mistAt.z, 6, 1.6, .6, 1.6, 0);
      }
      if (tickCount % 10 == 0) {
        for (var p : l.getEntitiesOfClass(Player.class, new net.minecraft.world.phys.AABB(mistAt, mistAt).inflate(3.5, 2, 3.5))) {
          buff(p, MobEffects.BLINDNESS, 40, 0);
          buff(p, MobEffects.DARKNESS, 80, 0);
        }
        if (position().distanceToSqr(mistAt) < 25) heal(1);
      }
    }

    /** Steps through the mist to a safe standing place about {@code range} blocks from the prey. */
    private void stepNear(ServerLevel l, LivingEntity t, double range) {
      for (int tries = 0; tries < 8; tries++) {
        double a = random.nextDouble() * Math.PI * 2;
        double x = t.getX() + Math.cos(a) * range, z = t.getZ() + Math.sin(a) * range;
        var ground = l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, BlockPos.containing(x, t.getY(), z));
        if (Math.abs(ground.getY() - t.getY()) > 3 || !l.getFluidState(ground.below()).isEmpty()) continue;
        l.sendParticles(ParticleTypes.CLOUD, getX(), getY() + 1, getZ(), 14, .3, .6, .3, .04);
        teleportTo(x, ground.getY(), z);
        l.sendParticles(ParticleTypes.CLOUD, getX(), getY() + 1, getZ(), 14, .3, .6, .3, .04);
        return;
      }
    }

    /** The nearest water surface within {@code r} blocks of {@code c} (a block of water with air above it), or null. */
    private static BlockPos nearestWater(ServerLevel l, BlockPos c, int r) {
      BlockPos best = null;
      double bd = Double.MAX_VALUE;
      for (BlockPos q : BlockPos.betweenClosed(c.offset(-r, -3, -r), c.offset(r, 2, r))) {
        if (!l.getFluidState(q).is(FluidTags.WATER) || !l.getFluidState(q.above()).isEmpty() || !l.isEmptyBlock(q.above())) continue;
        double d = q.distSqr(c);
        if (d < bd) {
          bd = d;
          best = q.immutable();
        }
      }
      return best;
    }

    /** The Silver Stag: a slow blessing on whoever walks near it, and a silver trail where it goes. */
    private void omen(ServerLevel l) {
      if (tickCount % 4 == 0) l.sendParticles(new DustParticleOptions(0xdfe9ff, 1.1f), getX(), getY() + .2, getZ(), 1, .25, .05, .25, 0);
      if (tickCount % 40 == 0) l.sendParticles(ParticleTypes.END_ROD, getX(), getY() + 1.9, getZ(), 3, .3, .2, .3, .01);
      if (tickCount % 20 != 0) return;
      for (var p : l.getEntitiesOfClass(Player.class, getBoundingBox().inflate(10), x -> !x.isSpectator())) {
        buff(p, MobEffects.REGENERATION, 80, 0);
        buff(p, MobEffects.NIGHT_VISION, 260, 0);
        l.sendParticles(ParticleTypes.END_ROD, p.getX(), p.getY() + 1, p.getZ(), 2, .3, .5, .3, .01);
      }
    }

    /** Hurt, the omen blinks 8 to 12 blocks away in a flurry of silver and runs. */
    @Override
    public boolean hurtServer(ServerLevel l, DamageSource source, float amount) {
      boolean hit = super.hurtServer(l, source, amount);
      if (hit && isAlive() && data().trick() == Trick.OMEN) {
        l.sendParticles(ParticleTypes.END_ROD, getX(), getY() + 1, getZ(), 24, .4, .8, .4, .06);
        for (int tries = 0; tries < 8; tries++) {
          double a = random.nextDouble() * Math.PI * 2, r = 8 + random.nextDouble() * 4;
          double x = getX() + Math.cos(a) * r, z = getZ() + Math.sin(a) * r;
          var ground = l.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, BlockPos.containing(x, getY(), z));
          if (Math.abs(ground.getY() - getY()) > 4 || !l.getFluidState(ground.below()).isEmpty()) continue;
          teleportTo(x, ground.getY(), z);
          break;
        }
        l.sendParticles(ParticleTypes.END_ROD, getX(), getY() + 1, getZ(), 24, .4, .8, .4, .06);
        buff(this, MobEffects.SPEED, 80, 1);
      }
      return hit;
    }

    @Override
    public void die(DamageSource source) {
      super.die(source);
      if (!(level() instanceof ServerLevel l)) return;
      if (data().trick() == Trick.BURST) {
        // A cloud of rot when it bursts.
        l.sendParticles(ParticleTypes.SNEEZE, getX(), getY() + 1, getZ(), 60, 1.2, .8, 1.2, .02);
        for (var p : l.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(3.5), x -> x != this)) {
          buff(p, MobEffects.POISON, 120, 1);
          buff(p, MobEffects.NAUSEA, 100, 0);
        }
      }
      // Killing the omen is a theft: the dusk turns away from its killer for ten seconds.
      if (data().trick() == Trick.OMEN && source.getEntity() instanceof ServerPlayer killer) {
        buff(killer, MobEffects.DARKNESS, 200, 0);
        buff(killer, MobEffects.WEAKNESS, 200, 0);
        say(killer, T.tr("§7The silver stag falls. The dusk turns away from you."));
      }
      // Summoned allies leave nothing behind, so a summoner is not a farm.
      if (getPersistentData().contains("noctisChoir")) return;
      Spoils.drop(l, this, data().id(), source.getEntity() instanceof Player, Spoils.looting(l, source));
    }
  }
}
