package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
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
   */
  enum Trick { LEAP, BURN, FREEZE, FLY, SHRIEK, BURROW, DRAIN, SPLIT, CHARGE, BLINK, SHOOT, BURST, SUMMON, WARD, LASH, MIASMA }

  /** Summoners and the kind they call. */
  static final Map<String, String> MINION = Map.of("willow_wretch", "tear_moth", "vampire_matriarch", "vampire_bat", "packlord_werewolf", "young_werewolf");

  record Kind(String id, String name, String rig, int hp, int dmg, double speed, double scale, boolean flying, int color, Trick trick, String biomes) {
    /**
     * Depth of the place a monster lives in: 0 the Overworld, 1 the outer lands of Gehena, 2 its far
     * lands, 3 its deepest caves and catacombs. The hp, dmg and speed in the table are the Overworld
     * base; Gehena multiplies them for players of level 55 to 100 in Exalted and Eternal gear.
     */
    int tier() {
      if (biomes.contains("overworld")) return 0;
      for (String deep : new String[] {"charnel_fields", "flesh_maw", "vein_caverns", "hollow_deeps", "frozen_catacombs"})
        if (biomes.contains(deep)) return 3;
      for (String far : new String[] {"ivory_wastes", "glacier_of_sorrow", "salt_of_ashes", "penitent_dunes", "obsidian_spires"})
        if (biomes.contains(far)) return 2;
      return 1;
    }

    /** Hit points as spawned. */
    int maxHealth() {
      return Math.round(hp * new float[] {1f, 8f, 12f, 16f}[tier()]);
    }

    /** Melee and ranged damage as spawned. */
    double bite() {
      return dmg * new double[] {1, 4, 5, 6}[tier()];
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
        default -> new float[] {.7f, 2f};
      };
    }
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
    new Kind("grave_herald", "Grave Herald", "fiend_grave_herald", 40, 5, .24, 1.0, false, 0x7a8ab0, Trick.WARD, "overworld:#minecraft:is_overworld")
  };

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
            .add(Attributes.MAX_HEALTH, k.maxHealth())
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
        // Flyers of the open sea have no floor to stand on: they may appear in the air above the water.
        if (KINDS[i].flying() && aquatic(KINDS[i]))
          e.register(h.get(), SpawnPlacementTypes.NO_RESTRICTIONS, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
              (type, level, reason, pos, random) -> level.getDifficulty() != net.minecraft.world.Difficulty.PEACEFUL,
              RegisterSpawnPlacementsEvent.Operation.REPLACE);
        else
          e.register(h.get(), SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
              (type, level, reason, pos, random) -> Monster.checkAnyLightMonsterSpawnRules(type, level, reason, pos, random),
              RegisterSpawnPlacementsEvent.Operation.REPLACE);
      }
    });
  }

  static class Fiend extends Monster {
    final int kind;
    int trickClock;

    @Override
    protected net.minecraft.sounds.SoundEvent getAmbientSound() {
      return Sounds.get("voice." + KINDS[kind].id() + ".ambient");
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
      return Sounds.get("voice." + KINDS[kind].id() + ".hurt");
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
      return Sounds.get("voice." + KINDS[kind].id() + ".death");
    }

    Fiend(EntityType<? extends Monster> type, Level level, int kind) {
      super(type, level);
      this.kind = kind;
      xpReward = 10;
      if (KINDS[kind].flying) setNoGravity(false);
    }

    Kind data() {
      return KINDS[kind];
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
      if (t == null || !t.isAlive()) return;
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
      // Summoned allies leave nothing behind, so a summoner is not a farm.
      if (getPersistentData().contains("noctisChoir")) return;
      Spoils.drop(l, this, data().id(), source.getEntity() instanceof Player);
    }
  }
}
