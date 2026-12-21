package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import java.util.function.Supplier;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.*;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.*;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.ItemLike;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.brewing.RegisterBrewingRecipesEvent;
import net.neoforged.neoforge.event.entity.living.LivingEntityUseItemEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Three alchemies. Vampires practise hemomancy at the Hemomancy Table: blood infusions on gear
 * and Vintages only the dead can drink. Werewolves practise druidry at the Druid's Cauldron:
 * herb draughts, salves and beast fetishes. Hunters practise the trade alchemy of the road at
 * the Alchemist's Bench: decoctions that build toxicity, blade oils and bombs. Every station
 * works like the altar: drop the exact ingredients on it and use it with an empty hand.
 * Five crops feed all three. Vanilla brewing stands also brew the shared potions.
 */
final class Alchemy {
  // ------------------------------------------------------------------ effects
  static final DeferredRegister<MobEffect> EFFECTS = DeferredRegister.create(Registries.MOB_EFFECT, "noctis");
  static final DeferredRegister<Potion> POTIONS = DeferredRegister.create(Registries.POTION, "noctis");

  static class Effect extends MobEffect {
    Effect(MobEffectCategory c, int color) {
      super(c, color);
    }
  }

  static DeferredHolder<MobEffect, MobEffect> effect(String id, MobEffectCategory c, int color, java.util.function.UnaryOperator<MobEffect> mods) {
    return EFFECTS.register(id, () -> mods.apply(new Effect(c, color)));
  }

  static Identifier key(String id) {
    return Identifier.fromNamespaceAndPath("noctis", id);
  }

  static final DeferredHolder<MobEffect, MobEffect> BEAST_STRENGTH = effect("beast_strength", MobEffectCategory.BENEFICIAL, 0x8a5a2a,
      e -> e.addAttributeModifier(Attributes.ATTACK_DAMAGE, key("effect.beast_strength"), 3, AttributeModifier.Operation.ADD_VALUE)
          .addAttributeModifier(Attributes.SCALE, key("effect.beast_size"), .08, AttributeModifier.Operation.ADD_MULTIPLIED_BASE));
  static final DeferredHolder<MobEffect, MobEffect> MOONFURY = effect("moonfury", MobEffectCategory.BENEFICIAL, 0xb9c8ff,
      e -> e.addAttributeModifier(Attributes.ATTACK_SPEED, key("effect.moonfury"), .2, AttributeModifier.Operation.ADD_MULTIPLIED_BASE)
          .addAttributeModifier(Attributes.MOVEMENT_SPEED, key("effect.moonfury_speed"), .15, AttributeModifier.Operation.ADD_MULTIPLIED_BASE));
  static final DeferredHolder<MobEffect, MobEffect> BARKSKIN = effect("barkskin", MobEffectCategory.BENEFICIAL, 0x6f5a2a,
      e -> e.addAttributeModifier(Attributes.ARMOR, key("effect.barkskin"), 6, AttributeModifier.Operation.ADD_VALUE)
          .addAttributeModifier(Attributes.KNOCKBACK_RESISTANCE, key("effect.barkskin_root"), .3, AttributeModifier.Operation.ADD_VALUE));
  static final DeferredHolder<MobEffect, MobEffect> WILDHEART = effect("wildheart", MobEffectCategory.BENEFICIAL, 0x4f9a2e, e -> e);
  static final DeferredHolder<MobEffect, MobEffect> SUNSHIELD = effect("sunshield", MobEffectCategory.BENEFICIAL, 0xffd84a, e -> e);
  static final DeferredHolder<MobEffect, MobEffect> BLOODLUST = effect("bloodlust", MobEffectCategory.BENEFICIAL, 0xc0182f, e -> e);
  static final DeferredHolder<MobEffect, MobEffect> MISTFORM = effect("mistform", MobEffectCategory.BENEFICIAL, 0x9aa0b0,
      e -> e.addAttributeModifier(Attributes.MOVEMENT_SPEED, key("effect.mist"), .3, AttributeModifier.Operation.ADD_MULTIPLIED_BASE)
          .addAttributeModifier(Attributes.SAFE_FALL_DISTANCE, key("effect.mist_fall"), 20, AttributeModifier.Operation.ADD_VALUE));
  static final DeferredHolder<MobEffect, MobEffect> CRIMSON_VIGOR = effect("crimson_vigor", MobEffectCategory.BENEFICIAL, 0x9a1028,
      e -> e.addAttributeModifier(Attributes.MAX_HEALTH, key("effect.vigor"), 8, AttributeModifier.Operation.ADD_VALUE));
  static final DeferredHolder<MobEffect, MobEffect> STORMHEART = effect("stormheart", MobEffectCategory.BENEFICIAL, 0x6a8aff,
      e -> e.addAttributeModifier(Attributes.ATTACK_DAMAGE, key("effect.stormheart"), .25, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
  static final DeferredHolder<MobEffect, MobEffect> OWLSIGHT = effect("owlsight", MobEffectCategory.BENEFICIAL, 0xd9b070, e -> e);
  static final DeferredHolder<MobEffect, MobEffect> GARLIC_WARD = effect("garlic_ward", MobEffectCategory.BENEFICIAL, 0xf0ead0, e -> e);
  static final DeferredHolder<MobEffect, MobEffect> BANE = effect("bane", MobEffectCategory.HARMFUL, 0x5a2a6a, e -> e);

  // ------------------------------------------------------------------ potions
  static DeferredHolder<Potion, Potion> potion(String id, Supplier<MobEffectInstance> effect) {
    return POTIONS.register(id, () -> new Potion(id, effect.get()));
  }

  static final DeferredHolder<Potion, Potion> P_GARLIC = potion("garlic_ward", () -> new MobEffectInstance(GARLIC_WARD, 4800));
  static final DeferredHolder<Potion, Potion> P_BANE = potion("bane", () -> new MobEffectInstance(BANE, 400));
  static final DeferredHolder<Potion, Potion> P_OWLSIGHT = potion("owlsight", () -> new MobEffectInstance(OWLSIGHT, 4800));
  static final DeferredHolder<Potion, Potion> P_BARKSKIN = potion("barkskin", () -> new MobEffectInstance(BARKSKIN, 3600));

  // ------------------------------------------------------------------ crops
  static final String[] CROPS = {"garlic", "wolfsbane", "nightshade", "mandrake", "moonpetal"};

  static class Crop extends CropBlock {
    static final IntegerProperty AGE = BlockStateProperties.AGE_3;
    final String seed;

    Crop(Properties p, String seed) {
      super(p);
      this.seed = seed;
    }

    @Override
    protected IntegerProperty getAgeProperty() {
      return AGE;
    }

    @Override
    public int getMaxAge() {
      return 3;
    }

    @Override
    protected ItemLike getBaseSeedId() {
      return Foundry.item(seed);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
      b.add(AGE);
    }

    /** Moonpetal only grows under the night sky; nightshade only in shade. */
    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource r) {
      String id = Runes.key(new ItemStack(this));
      if (id.startsWith("moonpetal") && level.isBrightOutside()) return;
      if (id.startsWith("nightshade") && level.getMaxLocalRawBrightness(pos) > 11) return;
      super.randomTick(state, level, pos, r);
    }
  }

  // ------------------------------------------------------------------ station recipes
  enum Station { HEMOMANCY, CAULDRON, BENCH }

  record Recipe(Station station, String result, int count, String info, String... ingredients) {
    net.minecraft.network.chat.MutableComponent desc() {
      return T.k("noctis.alch." + result, info);
    }

    String text() {
      return TC.k("noctis.alch." + result, info);
    }
  }

  static final List<Recipe> RECIPES = new ArrayList<>();

  static void r(Station s, String result, int count, String info, String... in) {
    RECIPES.add(new Recipe(s, result, count, info, in));
  }

  static {
    // Hemomancy: Vintages for the dead.
    r(Station.HEMOMANCY, "vintage_noble", 1, "Bloodlust: 15% lifesteal for 3 minutes. Vampires only.", "noctis:blood_vial", "noctis:blood_vial", "noctis:bloodrose_petal", "noctis:vampire_fang");
    r(Station.HEMOMANCY, "vintage_eclipse", 1, "Sunshield: the sun cannot burn you for 5 minutes. Vampires only.", "noctis:blood_vial", "noctis:nightshade", "noctis:sunstone", "minecraft:glowstone_dust");
    r(Station.HEMOMANCY, "vintage_mist", 1, "Mistform: invisible, fast and weightless for 30 seconds. Vampires only.", "noctis:blood_vial", "noctis:nightshade", "noctis:ectoplasm");
    r(Station.HEMOMANCY, "vintage_sire", 1, "Crimson Vigor: 4 extra hearts for 5 minutes. Vampires only.", "noctis:blood_vial", "noctis:blood_vial", "noctis:ichor", "minecraft:golden_apple");
    r(Station.HEMOMANCY, "sigil_mist", 2, "Blood sigil: step 8 blocks through shadow.", "noctis:blood_vial", "minecraft:paper", "minecraft:ender_pearl");
    r(Station.HEMOMANCY, "sigil_bats", 2, "Blood sigil: release a swarm that blinds and withers foes ahead.", "noctis:blood_vial", "minecraft:paper", "minecraft:phantom_membrane");
    // Druidry: herbs, fetishes and moon draughts.
    r(Station.CAULDRON, "beast_draught", 1, "Beast Strength: +3 damage and a larger frame for 3 minutes.", "noctis:wolfsbane", "noctis:mandrake", "noctis:beast_pelt", "minecraft:water_bucket");
    r(Station.CAULDRON, "moon_draught", 1, "Moonfury: faster attacks and stride for 3 minutes.", "noctis:moonpetal", "noctis:moonpetal", "minecraft:sweet_berries", "minecraft:water_bucket");
    r(Station.CAULDRON, "barkskin_salve", 1, "Barkskin: +6 armor and rooted footing for 3 minutes.", "noctis:mandrake", "minecraft:oak_log", "minecraft:moss_block", "minecraft:honey_bottle");
    r(Station.CAULDRON, "wildheart_salve", 1, "Wildheart: strong regeneration while on grass or moss for 3 minutes.", "noctis:moonpetal", "minecraft:moss_block", "minecraft:glow_berries", "minecraft:honey_bottle");
    r(Station.CAULDRON, "fetish_wolf", 1, "Offhand fetish: +10% speed and pack instinct.", "minecraft:bone", "noctis:beast_pelt", "noctis:wolfsbane", "noctis:moonsteel");
    r(Station.CAULDRON, "fetish_bear", 1, "Offhand fetish: +4 armor and +2 hearts.", "minecraft:bone", "minecraft:leather", "noctis:mandrake", "minecraft:honeycomb");
    r(Station.CAULDRON, "fetish_stag", 1, "Offhand fetish: slow regeneration outdoors.", "minecraft:bone", "minecraft:leather", "noctis:moonpetal", "minecraft:oak_sapling");
    r(Station.CAULDRON, "rootstone", 2, "Druid stone: roots every foe within 6 blocks.", "minecraft:cobblestone", "noctis:mandrake", "minecraft:vine");
    r(Station.CAULDRON, "spiritstone", 1, "Druid stone: calls two spirit wolves for 30 seconds.", "minecraft:cobblestone", "noctis:moonpetal", "minecraft:bone", "minecraft:bone");
    // Road alchemy: decoctions, oils, bombs.
    r(Station.BENCH, "mender_decoction", 1, "Rapid regeneration for 20s. Toxicity 25.", "noctis:garlic", "minecraft:glistering_melon_slice", "minecraft:potion");
    r(Station.BENCH, "stormheart_decoction", 1, "Stormheart: +25% damage for 2 minutes. Toxicity 35.", "noctis:wolfsbane", "noctis:ember_core", "minecraft:redstone", "minecraft:potion");
    r(Station.BENCH, "owlsight_decoction", 1, "Owlsight: night vision and +15% crit chance for 4 minutes. Toxicity 20.", "noctis:nightshade", "minecraft:spider_eye", "minecraft:glowstone_dust", "minecraft:potion");
    r(Station.BENCH, "garlic_decoction", 1, "Garlic Ward: vampires that strike you burn for 4 minutes. Toxicity 15.", "noctis:garlic", "noctis:garlic", "minecraft:potion");
    r(Station.BENCH, "vampire_oil", 1, "Blade oil, 40 hits: +50% damage to vampires.", "noctis:garlic", "noctis:garlic", "minecraft:glass_bottle", "minecraft:iron_nugget");
    r(Station.BENCH, "beast_oil", 1, "Blade oil, 40 hits: +50% damage to werewolves and beasts.", "noctis:wolfsbane", "noctis:wolfsbane", "minecraft:glass_bottle", "minecraft:iron_nugget");
    r(Station.BENCH, "necrophage_oil", 1, "Blade oil, 40 hits: +50% damage to the undead.", "noctis:grave_dust", "noctis:sunstone", "minecraft:glass_bottle", "minecraft:iron_nugget");
    r(Station.BENCH, "void_oil", 1, "Blade oil, 40 hits: +50% damage to creatures of the End and Gehena.", "minecraft:chorus_fruit", "noctis:eclipse_shard", "minecraft:glass_bottle", "minecraft:iron_nugget");
    r(Station.BENCH, "silver_dust_bomb", 3, "Bomb: 8 damage, doubled against vampires and werewolves.", "minecraft:gunpowder", "noctis:moonsteel", "minecraft:iron_nugget");
    r(Station.BENCH, "dancing_star", 3, "Bomb: a burst of fire that ignites the ground.", "minecraft:gunpowder", "minecraft:blaze_powder", "minecraft:fire_charge");
    r(Station.BENCH, "moon_dust", 3, "Bomb: reveals and slows everything for 15s, ending invisibility.", "minecraft:gunpowder", "noctis:moonpetal", "minecraft:glowstone_dust");
    r(Station.BENCH, "samum", 3, "Bomb: blinds and stuns everything nearby for 4s.", "minecraft:gunpowder", "noctis:nightshade", "noctis:grave_dust");
  }

  static final String[] OILS = {"vampire_oil", "beast_oil", "necrophage_oil", "void_oil"};
  static final String[] BOMBS = {"silver_dust_bomb", "dancing_star", "moon_dust", "samum"};
  static final String[] FETISHES = {"fetish_wolf", "fetish_bear", "fetish_stag"};

  static void init(IEventBus bus) {
    EFFECTS.register(bus);
    POTIONS.register(bus);
    // Crops: garlic is planted directly, the others from seeds.
    for (String crop : CROPS) {
      String seed = crop.equals("garlic") ? "garlic" : crop + "_seeds";
      var block =
          Foundry.BLOCKS.registerBlock(
              crop + "_crop",
              p -> new Crop(p, seed),
              p -> p.noCollision().randomTicks().instabreak().sound(net.minecraft.world.level.block.SoundType.CROP).noOcclusion()
                  .pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY));
      if (crop.equals("garlic"))
        Foundry.items.put("garlic", ITEMS.registerItem("garlic", p -> new BlockItem(block.get(), p.food(new FoodProperties(2, .3f, false)).useItemDescriptionPrefix())));
      else {
        Foundry.items.put(seed, ITEMS.registerItem(seed, p -> new BlockItem(block.get(), p.useItemDescriptionPrefix())));
        Foundry.items.put(crop, ITEMS.registerSimpleItem(crop, p -> crop.equals("nightshade") ? p.food(new FoodProperties(1, .1f, true)) : p));
      }
    }
    // Stations.
    for (String id : new String[] {"hemomancy_table", "druids_cauldron", "alchemists_bench"}) {
      var block = Foundry.BLOCKS.registerSimpleBlock(id, p -> p.strength(2.5f, 6).noOcclusion().lightLevel(s -> id.startsWith("hemo") ? 7 : id.startsWith("druid") ? 5 : 4));
      Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, block));
    }
    var braid = Foundry.BLOCKS.registerSimpleBlock("garlic_braid", p -> p.strength(.5f).noCollision().noOcclusion().sound(net.minecraft.world.level.block.SoundType.CROP));
    Foundry.items.put("garlic_braid", ITEMS.registerSimpleBlockItem("garlic_braid", braid));
    // Products.
    for (var r : RECIPES) {
      if (Foundry.items.containsKey(r.result)) continue;
      boolean drink = r.result.startsWith("vintage") || r.result.endsWith("draught") || r.result.endsWith("decoction");
      boolean salve = r.result.endsWith("salve");
      if (drink || salve)
        Foundry.items.put(r.result, ITEMS.registerItem(r.result, p -> new Draught(p.stacksTo(drink ? 8 : 16), r.result)));
      else if (Arrays.asList(BOMBS).contains(r.result))
        Foundry.items.put(r.result, ITEMS.registerItem(r.result, p -> new Bomb(p.stacksTo(16), r.result)));
      else if (Arrays.asList(OILS).contains(r.result))
        Foundry.items.put(r.result, ITEMS.registerItem(r.result, p -> new Oil(p.stacksTo(16), r.result)));
      else if (r.result.startsWith("sigil") || r.result.endsWith("stone"))
        Foundry.items.put(r.result, ITEMS.registerItem(r.result, p -> new Charm(p.stacksTo(16), r.result)));
      else Foundry.items.put(r.result, ITEMS.registerSimpleItem(r.result, p -> p.stacksTo(1)));
    }
    var events = NeoForge.EVENT_BUS;
    events.addListener(Alchemy::brewing);
    events.addListener(Alchemy::station);
    events.addListener(Alchemy::grass);
    events.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Alchemy.tick", Alchemy::tick));
    events.addListener(Alchemy::eaten);
    events.addListener(Alchemy::outgoing);
    events.addListener(Alchemy::tooltip);
  }

  // ------------------------------------------------------------------ brewing stand

  static void brewing(RegisterBrewingRecipesEvent e) {
    var b = e.getBuilder();
    b.addMix(Potions.AWKWARD, Foundry.item("garlic"), P_GARLIC);
    b.addMix(Potions.AWKWARD, Foundry.item("wolfsbane"), P_BANE);
    b.addMix(Potions.AWKWARD, Foundry.item("nightshade"), P_OWLSIGHT);
    b.addMix(Potions.AWKWARD, Foundry.item("mandrake"), P_BARKSKIN);
  }

  // ------------------------------------------------------------------ stations

  static Station stationOf(BlockState s) {
    var item = s.getBlock().asItem();
    if (item == Foundry.item("hemomancy_table")) return Station.HEMOMANCY;
    if (item == Foundry.item("druids_cauldron")) return Station.CAULDRON;
    if (item == Foundry.item("alchemists_bench")) return Station.BENCH;
    return null;
  }

  static void station(net.neoforged.neoforge.event.entity.player.PlayerInteractEvent.RightClickBlock e) {
    var l = e.getLevel();
    var pos = e.getPos();
    var station = stationOf(l.getBlockState(pos));
    if (station == null || e.getHand() != InteractionHand.MAIN_HAND) return;
    if (station == Station.HEMOMANCY && !e.getItemStack().isEmpty()) return; // infusion path below
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    if (!(e.getEntity() instanceof ServerPlayer p) || !(l instanceof ServerLevel level)) return;
    int need = station == Station.HEMOMANCY ? 1 : station == Station.CAULDRON ? 2 : 3;
    if (get(p, "path") != need) {
      say(p, T.tr(new String[] {"", T.n("§7Only vampires know hemomancy."), T.n("§7Only werewolves know the druid's craft."), T.n("§7Only hunters know road alchemy.")}[need]));
      return;
    }
    var drops = level.getEntitiesOfClass(ItemEntity.class, new AABB(pos).inflate(.6, 1.2, .6));
    var offered = new ArrayList<String>();
    for (var d : drops) for (int i = 0; i < d.getItem().getCount(); i++) offered.add(Rites.id(d.getItem()));
    Collections.sort(offered);
    Recipe found = null;
    for (var r : RECIPES) {
      if (r.station != station) continue;
      var want = new ArrayList<>(List.of(r.ingredients));
      Collections.sort(want);
      if (want.equals(offered)) found = r;
    }
    if (found == null) {
      say(p, offered.isEmpty() ? T.tr("§7Drop the ingredients on the station, then use it. Your Codex lists every recipe.") : T.tr("§7Nothing answers to that mixture."));
      return;
    }
    for (var d : drops) d.discard();
    for (String in : found.ingredients)
      if (in.equals("minecraft:water_bucket")) Foundry.reward(p, Items.BUCKET);
      else if (in.equals("minecraft:potion") || in.equals("minecraft:honey_bottle")) Foundry.reward(p, Items.GLASS_BOTTLE);
    Foundry.reward(p, new ItemStack(Foundry.item(found.result), found.count).getItem());
    for (int i = 1; i < found.count; i++) Foundry.reward(p, Foundry.item(found.result));
    int hue = station == Station.HEMOMANCY ? 0xc0182f : station == Station.CAULDRON ? 0x4f9a2e : 0xd9b070;
    level.sendParticles(new DustParticleOptions(hue, 1.3f), pos.getX() + .5, pos.getY() + 1.1, pos.getZ() + .5, 30, .3, .3, .3, 0);
    level.sendParticles(station == Station.CAULDRON ? ParticleTypes.HAPPY_VILLAGER : ParticleTypes.WITCH, pos.getX() + .5, pos.getY() + 1.2, pos.getZ() + .5, 12, .3, .3, .3, .05);
    level.playSound(null, pos, Sounds.get("alchemy.brew"), SoundSource.BLOCKS, 1, station == Station.HEMOMANCY ? .8f : station == Station.CAULDRON ? 1f : 1.2f);
    Deeds.award(p, "alchemy");
  }

  // ------------------------------------------------------------------ seeds from grass

  static void grass(net.neoforged.neoforge.event.level.block.BreakBlockEvent e) {
    var s = e.getState();
    if (!(e.getLevel() instanceof ServerLevel l) || e.getPlayer().isCreative()) return;
    if (!s.is(Blocks.SHORT_GRASS) && !s.is(Blocks.TALL_GRASS) && !s.is(Blocks.FERN)) return;
    var r = l.getRandom();
    if (r.nextInt(12) != 0) return;
    String[] drops = {"garlic", "wolfsbane_seeds", "nightshade_seeds", "mandrake_seeds", "moonpetal_seeds"};
    Block.popResource(l, e.getPos(), new ItemStack(Foundry.item(drops[r.nextInt(drops.length)])));
  }

  // ------------------------------------------------------------------ consumables

  /** Draughts and salves. Vintages answer only to vampires, decoctions add toxicity. */
  static class Draught extends Item {
    final String id;

    Draught(Properties p, String id) {
      super(p);
      this.id = id;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      int path = get(p, "path");
      if (id.startsWith("vintage") && path != 1) {
        say(p, T.tr("§7The living cannot stomach a Vintage."));
        return InteractionResult.FAIL;
      }
      int tox = switch (id) {
        case "mender_decoction" -> 25;
        case "stormheart_decoction" -> 35;
        case "owlsight_decoction" -> 20;
        case "garlic_decoction" -> 15;
        default -> 0;
      };
      if (tox > 0) {
        int cap = path == 3 ? 100 + (Bloodline.is(p, Bloodline.ARCANUM) ? 40 : 0) : 40;
        if (get(p, "tox") + tox > cap) {
          say(p, T.tr("§2Toxicity would exceed your tolerance (%s / %s).", get(p, "tox"), cap));
          return InteractionResult.FAIL;
        }
        put(p, "tox", get(p, "tox") + tox);
      }
      switch (id) {
        case "vintage_noble" -> buff(p, BLOODLUST, 3600, 0);
        case "vintage_eclipse" -> buff(p, SUNSHIELD, 6000, 0);
        case "vintage_mist" -> {
          buff(p, MISTFORM, 600, 0);
          buff(p, MobEffects.INVISIBILITY, 600, 0);
        }
        case "vintage_sire" -> {
          buff(p, CRIMSON_VIGOR, 6000, 0);
          p.heal(8);
        }
        case "beast_draught" -> buff(p, BEAST_STRENGTH, 3600, 0);
        case "moon_draught" -> buff(p, MOONFURY, 3600, 0);
        case "barkskin_salve" -> buff(p, BARKSKIN, 3600, 0);
        case "wildheart_salve" -> buff(p, WILDHEART, 3600, 0);
        case "mender_decoction" -> buff(p, MobEffects.REGENERATION, 400, 2);
        case "stormheart_decoction" -> buff(p, STORMHEART, 2400, 0);
        case "owlsight_decoction" -> {
          buff(p, OWLSIGHT, 4800, 0);
          buff(p, MobEffects.NIGHT_VISION, 4800, 0);
        }
        case "garlic_decoction" -> buff(p, GARLIC_WARD, 4800, 0);
        default -> {}
      }
      p.level().playSound(null, p.blockPosition(), id.endsWith("salve") ? SoundEvents.HONEY_DRINK.value() : SoundEvents.GENERIC_DRINK.value(), SoundSource.PLAYERS, 1, 1);
      Foundry.consume(p, p.getItemInHand(hand));
      if (!p.isCreative() && !id.endsWith("salve")) Foundry.reward(p, Items.GLASS_BOTTLE);
      return InteractionResult.SUCCESS;
    }
  }

  /** Blade oils: coat the weapon in the other hand for 40 hits. */
  static class Oil extends Item {
    final String id;

    Oil(Properties p, String id) {
      super(p);
      this.id = id;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var blade = p.getItemInHand(hand == InteractionHand.MAIN_HAND ? InteractionHand.OFF_HAND : InteractionHand.MAIN_HAND);
      if (blade.isEmpty() || blade.get(DataComponents.WEAPON) == null && blade.get(DataComponents.TOOL) == null) {
        say(p, T.tr("§7Hold a weapon in your other hand to oil it."));
        return InteractionResult.FAIL;
      }
      CustomData.update(DataComponents.CUSTOM_DATA, blade, t -> {
        t.putString("noctisOil", id);
        t.putInt("noctisOilHits", 40 + (Bloodline.is(p, Bloodline.ARCANUM) ? 20 : 0));
      });
      Foundry.consume(p, p.getItemInHand(hand));
      p.level().playSound(null, p.blockPosition(), SoundEvents.HONEYCOMB_WAX_ON, SoundSource.PLAYERS, 1, .8f);
      say(p, T.tr("§6%s • blade coated", p.getItemInHand(hand).getHoverName()));
      return InteractionResult.SUCCESS;
    }
  }

  static boolean vampire(LivingEntity m) {
    return m instanceof ServerPlayer t ? get(t, "path") == 1 : Clans.faction(m) == 1 || Gehena.HOUSE_CLAN[Math.max(0, m.getPersistentData().getIntOr("noctisHouse", 1) - 1)] == 1 && m.getPersistentData().contains("noctisHouse");
  }

  static boolean werewolf(LivingEntity m) {
    return m instanceof ServerPlayer t ? get(t, "path") == 2 : Clans.faction(m) == 2 || m instanceof net.minecraft.world.entity.animal.wolf.Wolf;
  }

  static void outgoing(LivingIncomingDamageEvent e) {
    var target = e.getEntity();
    if (e.getSource().getEntity() instanceof LivingEntity attacker && e.getSource().getDirectEntity() == attacker) {
      var blade = attacker.getMainHandItem();
      var tag = blade.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
      String oil = tag.getStringOr("noctisOil", "");
      if (!oil.isEmpty()) {
        boolean match = switch (oil) {
          case "vampire_oil" -> vampire(target);
          case "beast_oil" -> werewolf(target) || target instanceof net.minecraft.world.entity.animal.Animal;
          case "necrophage_oil" -> target.is(net.minecraft.tags.EntityTypeTags.UNDEAD);
          default -> target.level().dimension() == Level.END || target.level().dimension() == Gehena.KEY || target instanceof net.minecraft.world.entity.monster.EnderMan;
        };
        if (match) e.setAmount(e.getAmount() * 1.5f);
        int hits = tag.getIntOr("noctisOilHits", 0) - 1;
        CustomData.update(DataComponents.CUSTOM_DATA, blade, t -> {
          if (hits <= 0) {
            t.remove("noctisOil");
            t.remove("noctisOilHits");
          } else t.putInt("noctisOilHits", hits);
        });
      }
      if (attacker.hasEffect(OWLSIGHT) && attacker.getRandom().nextFloat() < .15f) e.setAmount(e.getAmount() * 1.5f);
      if (attacker.hasEffect(BLOODLUST)) attacker.heal(e.getAmount() * .15f);
    }
    // Garlic ward and garlic braids: vampires that strike burn.
    if (target.hasEffect(GARLIC_WARD) && e.getSource().getEntity() instanceof LivingEntity a && vampire(a)) {
      a.igniteForSeconds(3);
      a.hurtServer((ServerLevel) target.level(), target.damageSources().magic(), 2);
    }
    if (target.hasEffect(BANE) && (vampire(target) || werewolf(target))) e.setAmount(e.getAmount() * 1.25f);
  }

  /** Eating garlic sickens vampires; eating wolfsbane poisons werewolves. */
  static void eaten(LivingEntityUseItemEvent.Finish e) {
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    var item = e.getItem();
    if (item.is(Foundry.item("garlic")) && get(p, "path") == 1) {
      p.hurtServer(p.level(), p.damageSources().magic(), 4);
      buff(p, MobEffects.NAUSEA, 200, 0);
      buff(p, MobEffects.WEAKNESS, 400, 1);
      say(p, T.tr("§cGarlic! Your blood boils."));
    }
    if (item.is(Foundry.item("nightshade")) && get(p, "path") != 1) buff(p, MobEffects.POISON, 100, 0);
  }

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 40 != 17) return;
    // Toxicity fades.
    if (get(p, "tox") > 0) put(p, "tox", Math.max(0, get(p, "tox") - 2));
    if (get(p, "tox") > 80) buff(p, MobEffects.NAUSEA, 60, 0);
    // Wildheart regenerates on living ground.
    if (p.hasEffect(WILDHEART)) {
      var floor = p.level().getBlockState(p.blockPosition().below());
      if (floor.is(Blocks.GRASS_BLOCK) || floor.is(Blocks.MOSS_BLOCK) || floor.is(Blocks.PODZOL)) p.heal(2);
    }
    // Garlic braids weaken vampires within 6 blocks.
    if (get(p, "path") == 1 && !p.isCreative()) {
      var at = p.blockPosition();
      boolean braid = false;
      var braidItem = Foundry.item("garlic_braid");
      for (var pos : BlockPos.betweenClosed(at.offset(-6, -3, -6), at.offset(6, 3, 6)))
        if (p.level().getBlockState(pos).getBlock().asItem() == braidItem) {
          braid = true;
          break;
        }
      if (braid) {
        buff(p, MobEffects.WEAKNESS, 60, 1);
        buff(p, MobEffects.SLOWNESS, 60, 0);
        Brews.afflict(p, Brews.GARLIC_BURN, 80, 0);
      }
    }
    // Fetishes in the off hand.
    var off = Runes.key(p.getOffhandItem());
    if (off.equals("fetish_wolf")) buff(p, MobEffects.SPEED, 60, 0);
    if (off.equals("fetish_bear")) {
      buff(p, MobEffects.RESISTANCE, 60, 0);
      buff(p, MobEffects.HEALTH_BOOST, 60, 0);
    }
    if (off.equals("fetish_stag") && p.level().canSeeSky(p.blockPosition()) && p.tickCount % 120 == 17) p.heal(1);
  }

  // ------------------------------------------------------------------ bombs and charms

  static Vec3 aim(ServerPlayer p, double range) {
    var from = p.getEyePosition();
    var to = from.add(p.getLookAngle().scale(range));
    var hit = p.level().clip(new net.minecraft.world.level.ClipContext(from, to, net.minecraft.world.level.ClipContext.Block.COLLIDER, net.minecraft.world.level.ClipContext.Fluid.NONE, p));
    return hit.getLocation();
  }

  static class Bomb extends Item {
    final String id;

    Bomb(Properties p, String id) {
      super(p);
      this.id = id;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var stack = p.getItemInHand(hand);
      if (p.getCooldowns().isOnCooldown(stack)) return InteractionResult.FAIL;
      p.getCooldowns().addCooldown(stack, 30);
      var l = p.level();
      var at = aim(p, 14);
      var from = p.getEyePosition();
      for (int i = 1; i <= 14; i++) {
        var v = from.lerp(at, i / 14.).add(0, Math.sin(i / 14. * Math.PI) * 1.2, 0);
        l.sendParticles(ParticleTypes.SMOKE, v.x, v.y, v.z, 1, 0, 0, 0, 0);
      }
      l.playSound(null, BlockPos.containing(at), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.PLAYERS, .8f, 1.3f);
      l.sendParticles(ParticleTypes.EXPLOSION, at.x, at.y + .3, at.z, 1, 0, 0, 0, 0);
      for (var m : l.getEntitiesOfClass(LivingEntity.class, new AABB(at, at).inflate(3.5), x -> Bloodline.foe(x, p))) {
        switch (id) {
          case "silver_dust_bomb" -> {
            m.hurtServer(l, p.damageSources().explosion(p, p), vampire(m) || werewolf(m) ? 16 : 8);
            if (vampire(m) || werewolf(m)) Brews.afflict(m, Brews.SILVER_POISON, 160, 0);
          }
          case "dancing_star" -> {
            m.hurtServer(l, p.damageSources().explosion(p, p), 6);
            m.igniteForSeconds(6);
          }
          case "moon_dust" -> {
            if (werewolf(m)) Brews.afflict(m, Brews.MOON_MADNESS, 200, 0);
            m.removeEffect(MobEffects.INVISIBILITY);
            buff(m, MobEffects.GLOWING, 300, 0);
            buff(m, MobEffects.SLOWNESS, 300, 1);
          }
          default -> {
            buff(m, MobEffects.BLINDNESS, 80, 0);
            buff(m, MobEffects.SLOWNESS, 80, 9);
          }
        }
      }
      var cloud = id.equals("dancing_star") ? ParticleTypes.FLAME : id.equals("moon_dust") ? ParticleTypes.END_ROD : id.equals("samum") ? ParticleTypes.POOF : ParticleTypes.WHITE_ASH;
      l.sendParticles(cloud == null ? ParticleTypes.WHITE_ASH : cloud, at.x, at.y + .5, at.z, 50, 1.5, .6, 1.5, .05);
      if (id.equals("dancing_star"))
        for (var pos : BlockPos.betweenClosed(BlockPos.containing(at).offset(-1, -1, -1), BlockPos.containing(at).offset(1, 1, 1)))
          if (l.isEmptyBlock(pos) && !l.isEmptyBlock(pos.below())) l.setBlockAndUpdate(pos, Blocks.FIRE.defaultBlockState());
      Foundry.consume(p, stack);
      return InteractionResult.SUCCESS;
    }
  }

  static class Charm extends Item {
    final String id;

    Charm(Properties p, String id) {
      super(p);
      this.id = id;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      var stack = p.getItemInHand(hand);
      if (p.getCooldowns().isOnCooldown(stack)) return InteractionResult.FAIL;
      int need = id.startsWith("sigil") ? 1 : 2;
      if (get(p, "path") != need) {
        say(p, need == 1 ? T.tr("§7Only vampire blood wakes a sigil.") : T.tr("§7Only a werewolf can call on a druid stone."));
        return InteractionResult.FAIL;
      }
      p.getCooldowns().addCooldown(stack, 100);
      var l = p.level();
      switch (id) {
        case "sigil_mist" -> {
          var at = aim(p, 8);
          var back = p.getLookAngle().scale(-.6);
          l.sendParticles(ParticleTypes.LARGE_SMOKE, p.getX(), p.getY() + 1, p.getZ(), 20, .3, .5, .3, .02);
          p.teleportTo(at.x + back.x, at.y, at.z + back.z);
          l.sendParticles(ParticleTypes.LARGE_SMOKE, at.x, at.y + 1, at.z, 20, .3, .5, .3, .02);
          l.playSound(null, p.blockPosition(), SoundEvents.ENDERMAN_TELEPORT, SoundSource.PLAYERS, .7f, .6f);
        }
        case "sigil_bats" -> swarmSigil(p);
        case "rootstone" -> Bloodline.art(p, Bloodline.THORNHIDE, -1);
        default -> Bloodline.art(p, Bloodline.MOONHOWL, -1);
      }
      Foundry.consume(p, stack);
      return InteractionResult.SUCCESS;
    }
  }

  /** The Blood sigil of bats: the old Strigoi swarm, now through the one damage method (friends spared, power hook, armour, hit caps). */
  static void swarmSigil(ServerPlayer p) {
    var l = p.level();
    var look = p.getLookAngle();
    SpellKit.begin();
    for (var m : SpellKit.cone(p, 7, .5, 12)) {
      buff(m, MobEffects.BLINDNESS, 80, 0);
      buff(m, MobEffects.WITHER, 100, 1);
      Spellcraft.legacyHit(p, m, 4, Bloodline.STRIGOI);
    }
    for (int i = 0; i < 40; i++) {
      var v = look.scale(1 + i * .15).add(p.getRandom().nextGaussian() * .4, p.getRandom().nextGaussian() * .3, p.getRandom().nextGaussian() * .4);
      SpellKit.dust(l, ParticleTypes.SQUID_INK, p.getX() + v.x, p.getEyeY() + v.y, p.getZ() + v.z, 1, 0, 0, 0, .02);
    }
    buff(p, MobEffects.INVISIBILITY, 80, 0);
    buff(p, MobEffects.SPEED, 80, 1);
    l.playSound(null, p.blockPosition(), Sounds.get("art.bat_swarm"), SoundSource.PLAYERS, 1.5f, 1);
  }

  static void tooltip(ItemTooltipEvent e) {
    var stack = e.getItemStack();
    String id = Runes.key(stack);
    var tip = e.getToolTip();
    for (var r : RECIPES)
      if (r.result.equals(id)) {
        tip.add(r.desc().withColor(0xa8a0b0));
        tip.add((r.station == Station.HEMOMANCY ? T.tr("Hemomancy") : r.station == Station.CAULDRON ? T.tr("Druidry") : T.tr("Road alchemy")).withColor(r.station == Station.HEMOMANCY ? 0xc0182f : r.station == Station.CAULDRON ? 0x4f9a2e : 0xd9b070));
        break;
      }
    var tag = stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag();
    if (tag.contains("noctisOil"))
      tip.add(T.tr("Coated: %s • %s hits", Foundry.item(tag.getStringOr("noctisOil", "")).getDefaultInstance().getHoverName(), tag.getIntOr("noctisOilHits", 0)).withColor(0xd9b070));
  }

  /** Sunshield blocks the vampire's burn; checked by Noctis' sun logic. */
  static boolean sunshield(Player p) {
    return p.hasEffect(SUNSHIELD) || Enchants.sunward(p) || Vault.unbound(p);
  }
}
