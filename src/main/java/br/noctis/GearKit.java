package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.ItemTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.arrow.AbstractArrow;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.*;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.component.BundleContents;
import net.minecraft.world.item.component.Consumable;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.consume_effects.ApplyStatusEffectsConsumeEffect;
import net.minecraft.world.item.consume_effects.RemoveStatusEffectsConsumeEffect;
import net.minecraft.world.item.equipment.ArmorMaterial;
import net.minecraft.world.item.equipment.ArmorMaterials;
import net.minecraft.world.item.equipment.ArmorType;
import net.minecraft.world.item.equipment.EquipmentAssets;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.LadderBlock;
import net.minecraft.world.level.block.LanternBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.ItemAttributeModifierEvent;
import net.neoforged.neoforge.event.brewing.RegisterBrewingRecipesEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;

/**
 * The second round of the plain gear layer (docs/GEAR.md section 7): edges (whetstones and quenching), repair kits, ammunition, bandages,
 * cloaks and a headlamp, pouches, rope and a grappling hook, lanterns, the forge bench, cooking, refined ore, drop-material charms and the
 * brewing-stand potions made from monster drops.
 *
 * <p>The tables below are read by tools/gear2.py with regular expressions (recipes, models, language, tags): keep the shape of the
 * {@code new Edge}, {@code new Whet}, {@code new Ammo}, {@code new Wear}, {@code new Brew2} and {@code new Lantern} lines. Everything here is plain
 * gear: no pact owns it and none of it changes an art, a Web value or a Power Level; edges and ammunition are a few percent on a situation,
 * for a few minutes, and weapons of a bloodline (the Armory and every Noctis blade) cannot be edged at all.
 */
final class GearKit {
  private GearKit() {}

  // ------------------------------------------------------------------ edges: what a whetstone or a quench leaves on a blade for a while
  /** A temporary state of a weapon. percent: extra damage (percent of the blow) in the edge's situation; seconds: how long it lasts. */
  record Edge(String kind, String name, int percent, int seconds) {}

  static final Edge[] EDGES = {
    new Edge("keen", T.n("Keen"), 10, 150),
    new Edge("silvered", T.n("Silvered"), 25, 150),
    new Edge("moonlit", T.n("Moonlit"), 20, 200),
    new Edge("sunlit", T.n("Sunlit"), 15, 150),
    new Edge("searing", T.n("Searing"), 8, 150),
    new Edge("blessed", T.n("Blessed"), 20, 300),
    new Edge("bloodied", T.n("Bloodied"), 5, 180),
  };

  /** A whetstone: the edge it gives and how many edges it can still put on a blade. */
  record Whet(String id, String edge, int durability) {}

  static final Whet[] WHETS = {
    new Whet("spirit_iron_whetstone", "keen", 24),
    new Whet("silver_whetstone", "silvered", 20),
    new Whet("moonsteel_whetstone", "moonlit", 24),
    new Whet("sunstone_whetstone", "sunlit", 24),
    new Whet("vermilion_whetstone", "searing", 30),
  };

  /** Ticks a whetstone rests between two uses, and the share of a blade's durability the forge bench mends. */
  static final int WHET_COOLDOWN = 400;
  static final float BENCH_MEND = .10f;

  static Edge edge(String kind) {
    for (var e : EDGES) if (e.kind.equals(kind)) return e;
    return null;
  }

  static final String EDGE_TAG = "noctis_edge";

  // ------------------------------------------------------------------ ammunition
  /** Arrow-type ammunition: kind of bonus and its size in percent. Crossbows and bows take them like arrows. */
  record Ammo(String id, String kind, int percent) {}

  static final Ammo[] AMMO = {
    new Ammo("silver_arrow", "silver", 30),
    new Ammo("silver_bolt", "silver", 40),
    new Ammo("sunstone_arrow", "sun", 10),
    new Ammo("moonsteel_arrow", "moon", 20),
  };

  // ------------------------------------------------------------------ worn pieces that are not a set: two cloaks and a headlamp
  /** id, slot (chest or head), defense points, toughness, durability (the vanilla factor), enchantability, repair item id. */
  record Wear(String id, String slot, int points, float tough, int durability, int ench, String repair) {}

  static final Wear[] WEARS = {
    new Wear("travelling_cloak", "chest", 2, 0f, 14, 18, "werewolf_hide"),
    new Wear("wraith_mantle", "chest", 2, .5f, 10, 26, "wraith_shroud"),
    new Wear("miners_headlamp", "head", 1, 0f, 14, 12, "moonsteel_nugget"),
  };

  // ------------------------------------------------------------------ lanterns (placeable light, hang or stand)
  record Lantern(String id, int light) {}

  static final Lantern[] LANTERNS = {
    new Lantern("silver_lantern", 15),
    new Lantern("moonsteel_lantern", 13),
    new Lantern("sunstone_lantern", 15),
  };

  // ------------------------------------------------------------------ the rest, by id
  static final String[] KITS = {"armourers_kit", "hidewrights_kit"};
  static final String[] BANDAGES = {"bandage", "hunters_dressing"};
  /** Pouches: id and the item tag they accept (empty: anything a bundle takes). */
  static final String[][] POUCHES = {{"hide_satchel", ""}, {"batskin_quiver", "quiver_ammo"}, {"herb_pouch", "pouch_herbs"}};
  static final String[] TOOLS2 = {"rope", "grappling_hook"};
  static final String[] REFINED = {"purified_silver", "purified_spirit_iron", "purified_frostgold", "purified_moonsteel"};
  static final String[] FOOD = {"raw_beast_meat", "beast_jerky", "root_stew"};
  static final String[] BLOCKS2 = {"rope_ladder", "forge_bench"};

  /** A brewing-stand potion made from a monster drop: effect id, seconds (and the long form), the drop, and the attribute story told in the docs. */
  record Brew2(String id, String ingredient, int seconds, int longSeconds) {}

  static final Brew2[] BREWS = {
    new Brew2("shroud_step", "wraith_shroud", 180, 480),
    new Brew2("stoneskin", "ossified_plate", 120, 300),
    new Brew2("chitin_ward", "fiend_chitin", 180, 480),
    new Brew2("night_eyes", "bat_membrane", 180, 480),
    new Brew2("wolf_sense", "werewolf_hide", 180, 480),
    new Brew2("holy_water", "silver_dust", 6, 0),
  };

  // ================================================================== effects of the potions
  /** One beneficial effect of the brewing-stand potions: attribute changes are set at registration, the rest ticks here. */
  static class Boon extends MobEffect {
    final String id;
    final int interval;

    Boon(String id, MobEffectCategory category, int color, int interval) {
      super(category, color);
      this.id = id;
      this.interval = interval;
    }

    @Override
    public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
      return duration % interval == 0;
    }

    @Override
    public boolean applyEffectTick(ServerLevel level, LivingEntity e, int amp) {
      switch (id) {
        case "chitin_ward" -> e.removeEffect(MobEffects.POISON);
        case "night_eyes" -> glow(level, e, 14, false);
        case "wolf_sense" -> glow(level, e, 16, true);
        case "holy_water" -> {
          if (Alchemy.vampire(e) || Alchemy.werewolf(e) || Gear.isUndead(e)) {
            e.hurtServer(level, level.damageSources().magic(), 2f);
            level.sendParticles(ParticleTypes.END_ROD, e.getX(), e.getY() + 1, e.getZ(), 5, .3, .4, .3, .02);
          } else {
            e.removeEffect(Brews.BLEEDING);
            e.removeEffect(MobEffects.POISON);
          }
        }
        default -> {}
      }
      return true;
    }
  }

  /** Night Eyes shows every monster near you for three seconds; Wolf Sense shows the wounded (below 60% health) of any kind. */
  static void glow(ServerLevel level, LivingEntity e, int range, boolean wounded) {
    for (var t : level.getEntitiesOfClass(LivingEntity.class, e.getBoundingBox().inflate(range), x -> x != e && x.isAlive())) {
      boolean hit = wounded ? t.getHealth() < t.getMaxHealth() * .6f : t instanceof Monster;
      if (hit) t.addEffect(new MobEffectInstance(MobEffects.GLOWING, 60, 0, false, false, false));
    }
  }

  static final Map<String, DeferredHolder<MobEffect, MobEffect>> EFFECT = new LinkedHashMap<>();
  static final Map<String, DeferredHolder<Potion, Potion>> POTION = new LinkedHashMap<>();

  static Identifier key(String s) {
    return Identifier.fromNamespaceAndPath("noctis", "gear." + s);
  }

  private static void effects() {
    var add = AttributeModifier.Operation.ADD_VALUE;
    var total = AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL;
    EFFECT.put("shroud_step", Brews.EFFECTS.register("shroud_step", () -> new Boon("shroud_step", MobEffectCategory.BENEFICIAL, 0xaac8e4, 20)
        .addAttributeModifier(Attributes.SAFE_FALL_DISTANCE, key("shroud_step_fall"), 4, add)
        .addAttributeModifier(Attributes.SNEAKING_SPEED, key("shroud_step_sneak"), .3, add)));
    EFFECT.put("stoneskin", Brews.EFFECTS.register("stoneskin", () -> new Boon("stoneskin", MobEffectCategory.BENEFICIAL, 0xcfc3a0, 20)
        .addAttributeModifier(Attributes.ARMOR, key("stoneskin_armor"), 4, add)
        .addAttributeModifier(Attributes.KNOCKBACK_RESISTANCE, key("stoneskin_kb"), .4, add)
        .addAttributeModifier(Attributes.MOVEMENT_SPEED, key("stoneskin_slow"), -.05, total)));
    EFFECT.put("chitin_ward", Brews.EFFECTS.register("chitin_ward", () -> new Boon("chitin_ward", MobEffectCategory.BENEFICIAL, 0xa04050, 20)
        .addAttributeModifier(Attributes.ARMOR_TOUGHNESS, key("chitin_ward_tough"), 3, add)));
    EFFECT.put("night_eyes", Brews.EFFECTS.register("night_eyes", () -> new Boon("night_eyes", MobEffectCategory.BENEFICIAL, 0x9a58d8, 40)));
    EFFECT.put("wolf_sense", Brews.EFFECTS.register("wolf_sense", () -> new Boon("wolf_sense", MobEffectCategory.BENEFICIAL, 0xd2b48c, 40)));
    EFFECT.put("holy_water", Brews.EFFECTS.register("hallowed", () -> new Boon("holy_water", MobEffectCategory.NEUTRAL, 0xf4f8ff, 20)));
    for (var b : BREWS) {
      var effect = EFFECT.get(b.id());
      POTION.put(b.id(), Brews.POTIONS.register(b.id(), () -> new Potion(b.id(), new MobEffectInstance(effect, b.seconds() * 20))));
      if (b.longSeconds() > 0)
        POTION.put("long_" + b.id(), Brews.POTIONS.register("long_" + b.id(), () -> new Potion(b.id(), new MobEffectInstance(effect, b.longSeconds() * 20))));
    }
  }

  static void brewing(RegisterBrewingRecipesEvent e) {
    var b = e.getBuilder();
    for (var br : BREWS) {
      var base = POTION.get(br.id());
      if (br.id().equals("holy_water")) b.addMix(Potions.WATER, Foundry.item(br.ingredient()), base);
      else b.addMix(Potions.AWKWARD, Foundry.item(br.ingredient()), base);
      if (br.longSeconds() > 0) b.addMix(base, Items.REDSTONE, POTION.get("long_" + br.id()));
    }
  }

  // ================================================================== registration
  static final TagKey<Item> QUIVER = Gear.itemTag("quiver_ammo");
  static final TagKey<Item> HERBS = Gear.itemTag("pouch_herbs");
  static final Map<String, ArmorMaterial> WEAR_MATERIAL = new HashMap<>();

  static ArmorMaterial material(Wear w) {
    var defense = new EnumMap<ArmorType, Integer>(ArmorType.class);
    for (var t : ArmorType.values()) defense.put(t, w.points());
    return new ArmorMaterial(w.durability(), defense, w.ench(), ArmorMaterials.LEATHER.equipSound(), w.tough(), 0f, Gear.itemTag("repairs_" + w.id() + "_armor"),
        ResourceKey.create(EquipmentAssets.ROOT_ID, Identifier.fromNamespaceAndPath("noctis", w.id())));
  }

  static void init(IEventBus bus) {
    effects();
    for (var w : WHETS) Foundry.items.put(w.id(), ITEMS.registerItem(w.id(), p -> new Whetstone(p.stacksTo(1).durability(w.durability()), w)));
    for (String k : KITS) Foundry.items.put(k, ITEMS.registerItem(k, p -> new Kit(p.stacksTo(1).durability(4), k.startsWith("hide"))));
    for (var a : AMMO) Foundry.items.put(a.id(), ITEMS.registerItem(a.id(), ArrowItem::new));
    for (String id : BANDAGES) {
      boolean field = id.equals("hunters_dressing");
      Foundry.items.put(id, ITEMS.registerSimpleItem(id, p -> {
        var effects = new ArrayList<MobEffectInstance>();
        effects.add(new MobEffectInstance(MobEffects.REGENERATION, field ? 100 : 160, field ? 1 : 0));
        var c = Consumable.builder().consumeSeconds(1.6f).animation(ItemUseAnimation.EAT).hasConsumeParticles(false)
            .onConsume(new ApplyStatusEffectsConsumeEffect(effects))
            .onConsume(new RemoveStatusEffectsConsumeEffect(field ? HolderSet.direct(Brews.BLEEDING, Brews.SILVER_POISON) : HolderSet.direct(Brews.BLEEDING)))
            .build();
        return p.stacksTo(16).component(DataComponents.CONSUMABLE, c);
      }));
    }
    for (var w : WEARS) {
      var m = material(w);
      WEAR_MATERIAL.put(w.id(), m);
      var type = w.slot().equals("head") ? ArmorType.HELMET : ArmorType.CHESTPLATE;
      Foundry.items.put(w.id(), ITEMS.registerSimpleItem(w.id(), p -> p.rarity(Rarity.UNCOMMON).humanoidArmor(m, type)));
    }
    for (String[] pouch : POUCHES)
      Foundry.items.put(pouch[0], ITEMS.registerItem(pouch[0], p -> new Pouch(p.stacksTo(1).component(DataComponents.BUNDLE_CONTENTS, BundleContents.EMPTY), pouch[1])));
    Foundry.items.put("rope", ITEMS.registerSimpleItem("rope", p -> p));
    Foundry.items.put("grappling_hook", ITEMS.registerItem("grappling_hook", p -> new Hook(p.stacksTo(1).durability(120))));
    for (String id : REFINED) Foundry.items.put(id, ITEMS.registerSimpleItem(id, p -> p));
    Foundry.items.put("raw_beast_meat", ITEMS.registerSimpleItem("raw_beast_meat", p -> p.food(new FoodProperties.Builder().nutrition(3).saturationModifier(.3f).build())));
    Foundry.items.put("beast_jerky", ITEMS.registerSimpleItem("beast_jerky", p -> p.food(new FoodProperties.Builder().nutrition(7).saturationModifier(.8f).build())));
    Foundry.items.put("root_stew", ITEMS.registerSimpleItem("root_stew", p -> p.stacksTo(1).food(new FoodProperties.Builder().nutrition(9).saturationModifier(.8f).build()).usingConvertsTo(Items.BOWL)));
    for (var l : LANTERNS) {
      var color = l.id().startsWith("sunstone") ? MapColor.GOLD : l.id().startsWith("moon") ? MapColor.COLOR_LIGHT_BLUE : MapColor.METAL;
      var holder = Foundry.BLOCKS.registerBlock(l.id(), LanternBlock::new,
          p -> p.mapColor(color).forceSolidOn().strength(3.5f).sound(SoundType.LANTERN).lightLevel(s -> l.light()).noOcclusion().pushReaction(PushReaction.DESTROY));
      Foundry.items.put(l.id(), ITEMS.registerSimpleBlockItem(l.id(), holder));
    }
    var ladder = Foundry.BLOCKS.registerBlock("rope_ladder", LadderBlock::new, p -> p.strength(.4f).sound(SoundType.LADDER).noOcclusion().pushReaction(PushReaction.DESTROY));
    Foundry.items.put("rope_ladder", ITEMS.registerSimpleBlockItem("rope_ladder", ladder));
    var bench = Foundry.BLOCKS.registerBlock("forge_bench", Bench::new, p -> p.mapColor(MapColor.METAL).strength(3.5f, 6).sound(SoundType.ANVIL).requiresCorrectToolForDrops());
    Foundry.items.put("forge_bench", ITEMS.registerSimpleBlockItem("forge_bench", bench));

    var events = NeoForge.EVENT_BUS;
    events.addListener(GearKit::incoming);
    events.addListener(GearKit::dealt);
    events.addListener(GearKit::quench);
    events.addListener(GearKit::attributes);
    events.addListener(GearKit::tooltip);
    events.addListener(GearKit::brewing);
    events.addListener(PlayerTickEvent.Post.class, Perf.w("GearKit.tick", GearKit::tick));
  }

  // ================================================================== edges
  /** The edge kind on a stack, or null when it has none or it has run out at game time {@code now}. */
  static String edgeOf(ItemStack stack, long now) {
    if (stack.isEmpty()) return null;
    var data = stack.get(DataComponents.CUSTOM_DATA);
    if (data == null) return null;
    var tag = data.copyTag().getCompoundOrEmpty(EDGE_TAG);
    return tag.getLongOr("until", 0) > now ? tag.getStringOr("kind", null) : null;
  }

  /** Ticks left on the edge of a stack (0 when there is none). */
  static long edgeLeft(ItemStack stack, long now) {
    var data = stack.get(DataComponents.CUSTOM_DATA);
    if (data == null) return 0;
    return Math.max(0, data.copyTag().getCompoundOrEmpty(EDGE_TAG).getLongOr("until", 0) - now);
  }

  /** Which weapons take an edge: anything with a weapon component that is vanilla or plain gear; never a bloodline blade or an Armory weapon. */
  static boolean sharpenable(ItemStack s) {
    if (s.isEmpty() || !s.has(DataComponents.WEAPON)) return false;
    var id = BuiltInRegistries.ITEM.getKey(s.getItem());
    return id.getNamespace().equals("minecraft") || Gear.info(s) != null;
  }

  /** Puts an edge on a weapon for its full time (twice as long at the forge bench, which also mends a tenth of the blade). */
  static void put(ItemStack weapon, String kind, long now, boolean bench) {
    var e = edge(kind);
    long until = now + (long) e.seconds() * 20 * (bench ? 2 : 1);
    CustomData.update(DataComponents.CUSTOM_DATA, weapon, t -> {
      var tag = new net.minecraft.nbt.CompoundTag();
      tag.putString("kind", kind);
      tag.putLong("until", until);
      t.put(EDGE_TAG, tag);
    });
    if (bench && weapon.isDamageableItem()) weapon.setDamageValue(Math.max(0, weapon.getDamageValue() - Math.round(weapon.getMaxDamage() * BENCH_MEND)));
  }

  /** The multiplier of an edge on a blow against {@code target}: the situation decides, never the wielder. */
  static float edgeMultiplier(String kind, LivingEntity target) {
    var e = edge(kind);
    if (e == null) return 1;
    float k = 1 + e.percent() / 100f;
    var level = target.level();
    return switch (kind) {
      case "keen", "searing" -> k;
      case "silvered", "blessed" -> Bloodline.silverFoe(target) || Gear.isUndead(target) ? k : 1;
      case "moonlit" -> Gear.night(level, target.blockPosition()) ? k : 1;
      case "sunlit" -> level.isBrightOutside() && level.canSeeSky(target.blockPosition()) ? k : 1;
      default -> 1;
    };
  }

  /** The multiplier of an arrow-type ammunition on a hit against {@code target} (1 for anything else). */
  static float ammoMultiplier(ItemStack ammo, LivingEntity target) {
    for (var a : AMMO) {
      if (!BuiltInRegistries.ITEM.getKey(ammo.getItem()).getPath().equals(a.id())) continue;
      float k = 1 + a.percent() / 100f;
      return switch (a.kind()) {
        case "silver" -> Bloodline.silverFoe(target) || Gear.isUndead(target) ? k : 1;
        case "moon" -> Gear.night(target.level(), target.blockPosition()) ? k : 1;
        default -> k;
      };
    }
    return 1;
  }

  static void incoming(LivingIncomingDamageEvent e) {
    var direct = e.getSource().getDirectEntity();
    var target = e.getEntity();
    if (direct instanceof AbstractArrow arrow) {
      float k = ammoMultiplier(arrow.getPickupItemStackOrigin(), target);
      if (k != 1) e.setAmount(e.getAmount() * k);
    } else if (direct instanceof LivingEntity att) {
      var held = att.getMainHandItem();
      String kind = edgeOf(held, target.level().getGameTime());
      if (kind != null) {
        float k = edgeMultiplier(kind, target);
        if (k != 1) e.setAmount(e.getAmount() * k);
      }
    }
  }

  static void dealt(LivingDamageEvent.Post e) {
    if (e.getHealthDamage() <= 0) return;
    var direct = e.getSource().getDirectEntity();
    var target = e.getEntity();
    if (direct instanceof AbstractArrow arrow) {
      if (BuiltInRegistries.ITEM.getKey(arrow.getPickupItemStackOrigin().getItem()).getPath().equals("sunstone_arrow")) target.igniteForSeconds(4);
    } else if (direct instanceof ServerPlayer p) {
      String kind = edgeOf(p.getMainHandItem(), p.level().getGameTime());
      if (kind == null) return;
      switch (kind) {
        case "searing" -> target.igniteForSeconds(2);
        case "sunlit" -> {
          if (Gear.isUndead(target)) target.igniteForSeconds(3);
        }
        case "bloodied" -> p.heal(Math.min(1f, e.getHealthDamage() * .05f));
        default -> {}
      }
    }
  }

  // ------------------------------------------------------------------ the three kinds of thing that put an edge on a blade
  /** The edge a held item would give, or null: a whetstone, a bottle of holy water, or a Blood Vial. */
  static String giver(ItemStack s) {
    if (s.getItem() instanceof Whetstone w) return w.whet.edge();
    if (s.is(Items.POTION)) {
      var c = s.get(DataComponents.POTION_CONTENTS);
      if (c != null && c.is(POTION.get("holy_water"))) return "blessed";
    }
    if (s.is(Foundry.item("blood_vial"))) return "bloodied";
    return null;
  }

  /** What is left in the hand after the edge is given: a whetstone loses a use, a bottle comes back empty, a vial too. */
  static void spend(ServerPlayer p, ItemStack giver, InteractionHand hand, boolean bench) {
    if (p.isCreative()) return;
    if (giver.getItem() instanceof Whetstone) {
      if (!bench) giver.hurtAndBreak(1, p, hand);
    } else {
      giver.shrink(1);
      Foundry.reward(p, Items.GLASS_BOTTLE);
    }
  }

  static class Whetstone extends Item {
    final Whet whet;

    Whetstone(Properties p, Whet whet) {
      super(p);
      this.whet = whet;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      var other = user.getItemInHand(hand == InteractionHand.MAIN_HAND ? InteractionHand.OFF_HAND : InteractionHand.MAIN_HAND);
      var self = user.getItemInHand(hand);
      if (!sharpenable(other)) {
        if (user instanceof ServerPlayer p) say(p, T.tr("§7Hold the weapon in your other hand, then use the whetstone."));
        return InteractionResult.FAIL;
      }
      if (user.getCooldowns().isOnCooldown(self)) return InteractionResult.FAIL;
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      put(other, whet.edge(), level.getGameTime(), false);
      spend(p, self, hand, false);
      p.getCooldowns().addCooldown(self, WHET_COOLDOWN);
      level.playSound(null, p.blockPosition(), SoundEvents.GRINDSTONE_USE, SoundSource.PLAYERS, .8f, 1.3f);
      p.level().sendParticles(ParticleTypes.CRIT, p.getX(), p.getEyeY() - .3, p.getZ(), 8, .3, .2, .3, .1);
      say(p, T.tr("§a%s • %s edge", other.getHoverName(), T.tr(edge(whet.edge()).name())));
      return InteractionResult.SUCCESS;
    }
  }

  /** Shift and use a bottle of holy water or a Blood Vial with a weapon in the other hand: the quench. */
  static void quench(PlayerInteractEvent.RightClickItem e) {
    var p = e.getEntity();
    if (!p.isShiftKeyDown() || giver(e.getItemStack()) == null || e.getItemStack().getItem() instanceof Whetstone) return;
    var other = p.getItemInHand(e.getHand() == InteractionHand.MAIN_HAND ? InteractionHand.OFF_HAND : InteractionHand.MAIN_HAND);
    if (!sharpenable(other)) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    if (!(p instanceof ServerPlayer sp)) return;
    String kind = giver(e.getItemStack());
    put(other, kind, sp.level().getGameTime(), false);
    spend(sp, e.getItemStack(), e.getHand(), false);
    sp.level().playSound(null, sp.blockPosition(), SoundEvents.GENERIC_EXTINGUISH_FIRE, SoundSource.PLAYERS, .8f, 1.2f);
    sp.level().sendParticles(ParticleTypes.CLOUD, sp.getX(), sp.getEyeY() - .3, sp.getZ(), 8, .2, .2, .2, .02);
    say(sp, T.tr("§a%s • %s edge", other.getHoverName(), T.tr(edge(kind).name())));
  }

  /** The forge bench: with a whetstone, holy water or a Blood Vial in one hand and a weapon in the other, the edge lasts twice as long, costs the stone nothing and mends a tenth of the blade. */
  static class Bench extends Block {
    Bench(Properties p) {
      super(p);
    }

    @Override
    protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, net.minecraft.world.phys.BlockHitResult hit) {
      var otherHand = hand == InteractionHand.MAIN_HAND ? InteractionHand.OFF_HAND : InteractionHand.MAIN_HAND;
      var other = player.getItemInHand(otherHand);
      ItemStack giverStack, weapon;
      InteractionHand giverHand;
      if (giver(stack) != null && sharpenable(other)) {
        giverStack = stack;
        weapon = other;
        giverHand = hand;
      } else if (sharpenable(stack) && giver(other) != null) {
        giverStack = other;
        weapon = stack;
        giverHand = otherHand;
      } else return InteractionResult.TRY_WITH_EMPTY_HAND;
      if (!(player instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      String kind = giver(giverStack);
      put(weapon, kind, level.getGameTime(), true);
      spend(p, giverStack, giverHand, true);
      level.playSound(null, pos, SoundEvents.ANVIL_USE, SoundSource.BLOCKS, .6f, 1.4f);
      p.level().sendParticles(ParticleTypes.LAVA, pos.getX() + .5, pos.getY() + 1.1, pos.getZ() + .5, 4, .2, .05, .2, 0);
      say(p, T.tr("§6%s • %s edge, honed at the bench", weapon.getHoverName(), T.tr(edge(kind).name())));
      return InteractionResult.SUCCESS;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
      if (player instanceof ServerPlayer p) say(p, T.tr("§7Forge Bench • hold a whetstone, holy water or a Blood Vial in one hand and a weapon in the other."));
      return InteractionResult.SUCCESS;
    }
  }

  // ================================================================== repair kits
  /** Share of a piece's durability a kit mends on every worn piece. */
  static final float KIT_MEND = .25f;

  static boolean kitFits(boolean hides, ItemStack piece) {
    var a = Gear.setOf(piece);
    if (a != null) return a.mob() == hides;
    var id = BuiltInRegistries.ITEM.getKey(piece.getItem()).getPath();
    for (var w : WEARS) if (w.id().equals(id)) return hides == !id.equals("miners_headlamp");
    return false;
  }

  static class Kit extends Item {
    final boolean hides;

    Kit(Properties p, boolean hides) {
      super(p);
      this.hides = hides;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      int n = 0;
      for (var slot : new EquipmentSlot[] {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
        var piece = user.getItemBySlot(slot);
        if (kitFits(hides, piece) && piece.isDamaged()) n++;
      }
      if (n == 0) {
        if (user instanceof ServerPlayer p) say(p, hides ? T.tr("§7Nothing you wear of hide, bone or shroud needs mending.") : T.tr("§7Nothing you wear of metal or gem needs mending."));
        return InteractionResult.FAIL;
      }
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      for (var slot : new EquipmentSlot[] {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
        var piece = p.getItemBySlot(slot);
        if (kitFits(hides, piece) && piece.isDamaged()) piece.setDamageValue(Math.max(0, piece.getDamageValue() - Math.round(piece.getMaxDamage() * KIT_MEND)));
      }
      p.getItemInHand(hand).hurtAndBreak(1, p, hand);
      level.playSound(null, p.blockPosition(), SoundEvents.ANVIL_USE, SoundSource.PLAYERS, .5f, 1.6f);
      say(p, T.tr("§a%s pieces mended", n));
      return InteractionResult.SUCCESS;
    }
  }

  // ================================================================== pouches
  /** A bundle that takes only what its tag names (arrows for a quiver, herbs for a pouch); an empty tag means anything a bundle takes. */
  static class Pouch extends BundleItem {
    final TagKey<Item> only;

    Pouch(Properties p, String tag) {
      super(p);
      this.only = tag.isEmpty() ? null : Gear.itemTag(tag);
    }

    boolean accepts(ItemStack s) {
      return s.isEmpty() || only == null || s.is(only);
    }

    @Override
    public boolean overrideStackedOnOther(ItemStack bundle, net.minecraft.world.inventory.Slot slot, net.minecraft.world.inventory.ClickAction action, Player player) {
      if (!accepts(slot.getItem())) return false;
      return super.overrideStackedOnOther(bundle, slot, action, player);
    }

    @Override
    public boolean overrideOtherStackedOnMe(ItemStack bundle, ItemStack other, net.minecraft.world.inventory.Slot slot, net.minecraft.world.inventory.ClickAction action, Player player, net.minecraft.world.entity.SlotAccess access) {
      if (!accepts(other)) return false;
      return super.overrideOtherStackedOnMe(bundle, other, slot, action, player, access);
    }
  }

  // ================================================================== the grappling hook
  /** Reach of the hook in blocks and the strongest speed it gives, in blocks a tick. */
  static final double HOOK_REACH = 24, HOOK_SPEED = 1.5;
  static final int HOOK_COOLDOWN = 40;

  /** The velocity that carries a player from {@code from} toward {@code to}: along the line, faster the farther the anchor, never above {@link #HOOK_SPEED}. */
  static Vec3 pull(Vec3 from, Vec3 to) {
    var d = to.subtract(from);
    double len = d.length();
    if (len < 1e-6) return Vec3.ZERO;
    double speed = Math.min(HOOK_SPEED, .5 + len * .06);
    return d.scale(speed / len).add(0, .15, 0);
  }

  static class Hook extends Item {
    Hook(Properties p) {
      super(p);
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (user.getCooldowns().isOnCooldown(user.getItemInHand(hand))) return InteractionResult.FAIL;
      var from = user.getEyePosition();
      var to = from.add(user.getLookAngle().scale(HOOK_REACH));
      var hit = level.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, user));
      if (hit.getType() != HitResult.Type.BLOCK) return InteractionResult.FAIL;
      if (!(user instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      p.setDeltaMovement(pull(p.position(), hit.getLocation()));
      p.hurtMarked = true;
      p.resetFallDistance();
      p.getCooldowns().addCooldown(p.getItemInHand(hand), HOOK_COOLDOWN);
      p.getItemInHand(hand).hurtAndBreak(1, p, hand);
      level.playSound(null, p.blockPosition(), SoundEvents.CROSSBOW_SHOOT, SoundSource.PLAYERS, .8f, 1.5f);
      ((ServerLevel) level).sendParticles(ParticleTypes.CRIT, hit.getLocation().x, hit.getLocation().y, hit.getLocation().z, 6, .1, .1, .1, .05);
      return InteractionResult.SUCCESS;
    }
  }

  // ================================================================== worn effects
  /** The two cloaks hang from the shoulders as a cape (Mantle.java draws it on players and armour stands). */
  static boolean isCloak(String id) {
    return id.equals("travelling_cloak") || id.equals("wraith_mantle");
  }

  static String wornId(ItemStack s) {
    return s.isEmpty() ? "" : BuiltInRegistries.ITEM.getKey(s.getItem()).getPath();
  }

  static void attributes(ItemAttributeModifierEvent e) {
    String id = wornId(e.getItemStack());
    var add = AttributeModifier.Operation.ADD_VALUE;
    if (id.equals("travelling_cloak")) e.addModifier(Attributes.SNEAKING_SPEED, new AttributeModifier(key("cloak_sneak"), .1, add), EquipmentSlotGroup.CHEST);
    else if (id.equals("wraith_mantle")) e.addModifier(Attributes.SAFE_FALL_DISTANCE, new AttributeModifier(key("mantle_fall"), 2, add), EquipmentSlotGroup.CHEST);
  }

  /** Twice a second: the headlamp shows the dark, the mantle slows a fall while sneaking and hides a sneaking wearer in the dark. */
  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 10 != 7) return;
    var level = p.level();
    if (wornId(p.getItemBySlot(EquipmentSlot.HEAD)).equals("miners_headlamp") && level.getMaxLocalRawBrightness(p.blockPosition()) < 7) {
      p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 260, 0, true, false, false));
      if (p.tickCount % 200 == 7) p.getItemBySlot(EquipmentSlot.HEAD).hurtAndBreak(1, p, EquipmentSlot.HEAD);
    }
    if (wornId(p.getItemBySlot(EquipmentSlot.CHEST)).equals("wraith_mantle")) {
      if (!p.onGround() && p.isShiftKeyDown() && p.getDeltaMovement().y < -.2) p.addEffect(new MobEffectInstance(MobEffects.SLOW_FALLING, 30, 0, true, false, true));
      if (p.onGround() && p.isShiftKeyDown() && level.getMaxLocalRawBrightness(p.blockPosition()) < 5)
        p.addEffect(new MobEffectInstance(MobEffects.INVISIBILITY, 30, 0, true, false, false));
    }
  }

  // ================================================================== tooltips and the creative tab
  static void tooltip(ItemTooltipEvent e) {
    var stack = e.getItemStack();
    var tip = e.getToolTip();
    if (stack.getItem() instanceof Whetstone w) {
      var ed = edge(w.whet.edge());
      tip.add(Math.min(1, tip.size()), T.tr("Hold a weapon in the other hand and use: %s edge, +%s%%, %s seconds.", T.tr(ed.name()), ed.percent(), ed.seconds()).withStyle(net.minecraft.ChatFormatting.GRAY));
    }
    var player = e.getEntity();
    if (player != null) {
      long now = player.level().getGameTime();
      String kind = edgeOf(stack, now);
      if (kind != null)
        tip.add(Math.min(1, tip.size()), T.tr("%s edge • %s s left", T.tr(edge(kind).name()), (edgeLeft(stack, now) + 19) / 20).withStyle(net.minecraft.ChatFormatting.GOLD));
    }
  }

  /** Creative-tab kind of the new items, or null when the generic rules decide. */
  static CreativeTabs.Kind kind(String path) {
    for (var w : WHETS) if (w.id().equals(path)) return CreativeTabs.Kind.ARSENAL;
    for (var a : AMMO) if (a.id().equals(path)) return CreativeTabs.Kind.ARSENAL;
    for (String k : KITS) if (k.equals(path)) return CreativeTabs.Kind.ARSENAL;
    if (path.equals("grappling_hook")) return CreativeTabs.Kind.ARSENAL;
    for (String b : BANDAGES) if (b.equals(path)) return CreativeTabs.Kind.ALCHEMY;
    for (String f : FOOD) if (f.equals(path)) return CreativeTabs.Kind.ALCHEMY;
    for (String r : REFINED) if (r.equals(path)) return CreativeTabs.Kind.MATERIALS;
    if (path.equals("rope")) return CreativeTabs.Kind.MATERIALS;
    return null;
  }
}
