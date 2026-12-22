package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.EntityTypeTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.equipment.*;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.material.MapColor;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.ItemAttributeModifierEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The plain gear layer (docs/GEAR.md): pickaxe, axe, shovel and hoe in eight ore materials, full armour sets in six
 * ore materials and five sets made of what monsters leave behind, the missing ingots, nuggets and raw metal, and the
 * few small passives that give each material an identity.
 *
 * <p>The two tables below are the single source of truth for the numbers. tools/gear.py parses the {@code new Mat(...)}
 * and {@code new Armor(...)} lines to write recipes, tags, models, language and the documentation; do not change their
 * shape. Everything else about an item (recipe, tags, icon, equipment asset, name) is data. {@code GearTest} checks the
 * data against these tables from inside the game.
 *
 * <p>Tools and armour here are plain: no pact owns them, no Blood Level asks for them, and they have no rune sockets.
 * The bloodline ladder (Initiate to Eternal) keeps its bonuses, sockets and energy; this layer is the conventional
 * road beside it, and it never touches a bloodline piece.
 */
final class Gear {
  private Gear() {}

  /**
   * One tool material. tier: the vanilla tier it mines as (stone, iron, diamond) or netherite for "everything".
   * axeDmg: the total damage of the axe (the item adds axeDmg - bonus to the attack baseline). hoeSpd: the attack speed
   * modifier of the hoe, as in vanilla (stone -2, iron -1, diamond 0).
   */
  record Mat(String id, String name, String tier, int durability, float speed, float bonus, int ench, float axeDmg, float axeSpd, float hoeSpd, boolean fire, String repair) {}

  static final Mat[] TOOLS = {
    new Mat("frostgold", "Frostgold", "stone", 110, 10.5f, 0.5f, 26, 6.5f, -3.1f, -2.0f, false, "frostgold_ingot"),
    new Mat("silver", "Silver", "iron", 200, 6.5f, 1.5f, 22, 7.5f, -3.1f, -1.5f, false, "silver_ingot"),
    new Mat("spirit_iron", "Spirit Iron", "iron", 420, 6.5f, 2.0f, 14, 8f, -3.1f, -1f, false, "spirit_iron_ingot"),
    new Mat("vermilion", "Vermilion", "diamond", 1250, 8.5f, 3f, 18, 8.5f, -3f, 0f, false, "vermilion_ingot"),
    new Mat("bloodstone", "Bloodstone", "diamond", 1200, 7.5f, 3.5f, 14, 9f, -3f, 0f, false, "bloodstone"),
    new Mat("moonsteel", "Moonsteel", "diamond", 1400, 8f, 3f, 16, 8.5f, -3f, 0f, false, "moonsteel"),
    new Mat("sunstone", "Sunstone", "diamond", 1300, 8.5f, 2.5f, 18, 8f, -3f, 0f, false, "sunstone"),
    new Mat("gehenite", "Gehenite", "netherite", 3200, 11f, 5f, 18, 11f, -3f, 0f, true, "gehenite_ingot"),
  };

  /**
   * One armour set: helmet, chestplate, leggings and boots points, toughness, knockback resistance. mob: made of what
   * monsters drop (repair is that drop), otherwise of an ore material.
   */
  record Armor(String id, String name, boolean mob, int durability, int helmet, int chest, int legs, int boots, float tough, float kb, int ench, boolean fire, String repair) {}

  static final Armor[] ARMOR = {
    new Armor("frostgold", "Frostgold", false, 12, 2, 5, 4, 1, 0f, 0f, 26, false, "frostgold_ingot"),
    new Armor("silver", "Silver", false, 14, 2, 5, 5, 2, 0f, 0f, 22, false, "silver_ingot"),
    new Armor("spirit_iron", "Spirit Iron", false, 20, 3, 6, 5, 3, .5f, 0f, 14, false, "spirit_iron_ingot"),
    new Armor("moonsteel", "Moonsteel", false, 30, 3, 7, 6, 3, 1.5f, 0f, 16, false, "moonsteel"),
    new Armor("sunstone", "Sunstone", false, 33, 3, 8, 6, 3, 2f, 0f, 18, false, "sunstone"),
    new Armor("vermilion", "Vermilion", false, 36, 4, 8, 7, 3, 2.5f, .05f, 18, false, "vermilion_ingot"),
    new Armor("gehenite", "Gehenite", false, 46, 5, 9, 8, 4, 4f, .1f, 18, true, "gehenite_ingot"),
    new Armor("wolfhide", "Wolfhide", true, 18, 2, 5, 4, 2, 0f, 0f, 16, false, "werewolf_hide"),
    new Armor("batskin", "Batskin", true, 14, 2, 4, 4, 2, 0f, 0f, 22, false, "bat_membrane"),
    new Armor("shroud", "Wraithshroud", true, 12, 1, 4, 3, 1, 1f, 0f, 26, false, "wraith_shroud"),
    new Armor("boneplate", "Boneplate", true, 24, 3, 6, 5, 3, 1f, .05f, 8, false, "ossified_plate"),
    new Armor("chitin", "Chitin", true, 38, 4, 8, 7, 3, 2.5f, .05f, 12, false, "fiend_chitin"),
    new Armor("bloodstone", "Bloodstone", false, 34, 3, 8, 7, 3, 2f, 0f, 14, false, "bloodstone"),
    new Armor("emerald", "Emerald", false, 24, 2, 6, 5, 3, .5f, 0f, 25, false, "emerald"),
    new Armor("lapis", "Lapis", false, 16, 2, 5, 4, 2, 0f, 0f, 30, false, "lapis_lazuli"),
  };

  static final ArmorType[] PARTS = {ArmorType.HELMET, ArmorType.CHESTPLATE, ArmorType.LEGGINGS, ArmorType.BOOTS};
  static final String[] TOOL_KINDS = {"pickaxe", "axe", "shovel", "hoe"};

  /** Ingots, nuggets and raw lumps the ores never had (spirit iron and frostgold are new metals; vermilion and gehenite had no nugget). */
  static final String[] METAL_ITEMS = {
    "raw_spirit_iron", "spirit_iron_ingot", "spirit_iron_nugget", "raw_frostgold", "frostgold_ingot", "frostgold_nugget", "vermilion_nugget", "gehenite_nugget", "sunstone_shard"
  };
  /** What monsters leave behind for the five mob sets. */
  static final String[] MOB_DROPS = {"werewolf_hide", "bat_membrane", "wraith_shroud", "ossified_plate", "fiend_chitin"};
  /** Storage blocks of the two new metals (the ore items are blocks registered through Ores.block). */
  static final String[] BLOCKS = {"spirit_iron_block", "raw_spirit_iron_block", "frostgold_block", "raw_frostgold_block"};
  /** Glowing cubes of the two gems of the Overworld: the sunstone lamp (light 15) and the moonsteel lamp (light 12). */
  static final String[] LAMPS = {"sunstone_lamp", "moonsteel_lamp"};

  /**
   * Guaranteed boss loot, by Dread kind: item and count. Wolves (Fenrath and the five wolf Elders) leave hide, the vampires
   * bat membrane, Steinar the plates of his unpaid dead, Vharn chitin from the cinders, Nyx and the Seraph shroud.
   */
  static final Map<Integer, Object[]> BOSS = Map.ofEntries(
      Map.entry(5, new Object[] {"werewolf_hide", 3}), Map.entry(2, new Object[] {"werewolf_hide", 5}), Map.entry(9, new Object[] {"werewolf_hide", 5}),
      Map.entry(13, new Object[] {"werewolf_hide", 5}), Map.entry(14, new Object[] {"werewolf_hide", 5}), Map.entry(15, new Object[] {"werewolf_hide", 5}),
      Map.entry(4, new Object[] {"bat_membrane", 3}), Map.entry(1, new Object[] {"bat_membrane", 5}), Map.entry(10, new Object[] {"bat_membrane", 5}),
      Map.entry(11, new Object[] {"bat_membrane", 5}), Map.entry(12, new Object[] {"ossified_plate", 6}), Map.entry(7, new Object[] {"fiend_chitin", 6}),
      Map.entry(8, new Object[] {"wraith_shroud", 6}), Map.entry(0, new Object[] {"wraith_shroud", 8}));

  /** What an item is: a tool or an armour piece of a table row. */
  record Info(Mat mat, Armor armor, String kind, ArmorType part) {}

  static final Map<Item, Info> INFO = new IdentityHashMap<>();

  static boolean isMobDrop(String id) {
    for (String d : MOB_DROPS) if (d.equals(id)) return true;
    return false;
  }

  static Mat mat(String id) {
    for (var m : TOOLS) if (m.id.equals(id)) return m;
    return null;
  }

  static Armor armor(String id) {
    for (var a : ARMOR) if (a.id.equals(id)) return a;
    return null;
  }

  /** Total points of a set. */
  static int points(Armor a) {
    return a.helmet + a.chest + a.legs + a.boots;
  }

  static TagKey<Block> incorrect(String mat) {
    return TagKey.create(Registries.BLOCK, Identifier.fromNamespaceAndPath("noctis", "incorrect_for_" + mat + "_tool"));
  }

  static TagKey<Item> itemTag(String path) {
    return TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("noctis", path));
  }

  static ToolMaterial toolMaterial(Mat m) {
    return new ToolMaterial(incorrect(m.id), m.durability, m.speed, m.bonus, m.ench, itemTag(m.id + "_tool_materials"));
  }

  static ArmorMaterial armorMaterial(Armor a) {
    var defense = new EnumMap<ArmorType, Integer>(ArmorType.class);
    defense.put(ArmorType.HELMET, a.helmet);
    defense.put(ArmorType.CHESTPLATE, a.chest);
    defense.put(ArmorType.LEGGINGS, a.legs);
    defense.put(ArmorType.BOOTS, a.boots);
    defense.put(ArmorType.BODY, a.chest);
    var sound =
        switch (a.id) {
          case "frostgold", "silver" -> ArmorMaterials.GOLD.equipSound();
          case "spirit_iron" -> ArmorMaterials.IRON.equipSound();
          case "moonsteel", "vermilion" -> ArmorMaterials.DIAMOND.equipSound();
          case "gehenite" -> ArmorMaterials.NETHERITE.equipSound();
          case "boneplate", "chitin" -> ArmorMaterials.TURTLE_SCUTE.equipSound();
          default -> ArmorMaterials.LEATHER.equipSound();
        };
    return new ArmorMaterial(
        a.durability,
        defense,
        a.ench,
        sound,
        a.tough,
        a.kb,
        itemTag("repairs_" + a.id + "_armor"),
        ResourceKey.create(EquipmentAssets.ROOT_ID, Identifier.fromNamespaceAndPath("noctis", a.id)));
  }

  static void init() {
    for (String id : METAL_ITEMS) {
      boolean fire = id.startsWith("gehenite");
      Foundry.items.put(id, ITEMS.registerSimpleItem(id, p -> fire ? p.fireResistant() : p));
    }
    for (String id : MOB_DROPS) Foundry.items.put(id, ITEMS.registerSimpleItem(id, p -> p));
    Ores.block("spirit_iron_block", MapColor.COLOR_LIGHT_BLUE, 5, SoundType.METAL);
    Ores.block("raw_spirit_iron_block", MapColor.COLOR_GRAY, 5, SoundType.STONE);
    Ores.block("frostgold_block", MapColor.ICE, 5, SoundType.METAL);
    Ores.block("raw_frostgold_block", MapColor.SNOW, 5, SoundType.STONE);
    for (String id : LAMPS) {
      boolean sun = id.startsWith("sunstone");
      int light = sun ? 15 : 12;
      var color = sun ? MapColor.GOLD : MapColor.COLOR_LIGHT_BLUE;
      var holder = Foundry.BLOCKS.registerSimpleBlock(id, p -> p.mapColor(color).strength(.6f).sound(SoundType.GLASS).lightLevel(state -> light));
      Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
    }

    GearExtras.init();

    for (Mat m : TOOLS) {
      var material = toolMaterial(m);
      for (String kind : TOOL_KINDS) {
        String id = m.id + "_" + kind;
        Rarity rarity = m.fire ? Rarity.RARE : m.durability >= 1000 ? Rarity.UNCOMMON : Rarity.COMMON;
        var holder =
            ITEMS.registerItem(
                id,
                p -> {
                  p = p.rarity(rarity);
                  if (m.fire) p = p.fireResistant();
                  return switch (kind) {
                    case "pickaxe" -> new Item(p.pickaxe(material, 1f, -2.8f));
                    case "axe" -> new AxeItem(material, m.axeDmg - m.bonus, m.axeSpd, p);
                    case "shovel" -> new ShovelItem(material, 1.5f, -3f, p);
                    default -> new HoeItem(material, -m.bonus, m.hoeSpd, p);
                  };
                });
        Foundry.items.put(id, holder);
      }
    }
    for (Armor a : ARMOR) {
      var material = armorMaterial(a);
      for (var type : PARTS) {
        String id = a.id + "_" + type.getName();
        Rarity rarity = a.fire ? Rarity.RARE : points(a) >= 20 ? Rarity.UNCOMMON : Rarity.COMMON;
        Foundry.items.put(id, ITEMS.registerSimpleItem(id, p -> (a.fire ? p.fireResistant() : p).rarity(rarity).humanoidArmor(material, type)));
      }
    }

    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Gear::attributes);
    bus.addListener(Gear::incoming);
    bus.addListener(Gear::dealt);
    bus.addListener(Gear::breakSpeed);
    bus.addListener(Gear::tooltip);
    bus.addListener(Gear::bossDrops);
    bus.addListener(Gear::vanillaDrops);
    bus.addListener(PlayerTickEvent.Post.class, Perf.w("Gear.tick", Gear::tick));
  }

  /** Looks the registered items up once, after the registries are filled (called from the first use). */
  private static void index() {
    if (!INFO.isEmpty()) return;
    for (Mat m : TOOLS) for (String kind : TOOL_KINDS) INFO.put(Foundry.item(m.id + "_" + kind), new Info(m, null, kind, null));
    for (Armor a : ARMOR) for (var type : PARTS) INFO.put(Foundry.item(a.id + "_" + type.getName()), new Info(null, a, null, type));
  }

  static Info info(ItemStack stack) {
    if (stack.isEmpty()) return null;
    index();
    return INFO.get(stack.getItem());
  }

  /** The set of an armour stack, or null. */
  static Armor setOf(ItemStack stack) {
    var i = info(stack);
    return i == null ? null : i.armor;
  }

  /** True when all four pieces of the set are worn. */
  static boolean full(LivingEntity e, String set) {
    for (var slot : new EquipmentSlot[] {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
      var a = setOf(e.getItemBySlot(slot));
      if (a == null || !a.id.equals(set)) return false;
    }
    return true;
  }

  /** Number of worn pieces of one set. */
  static int pieces(LivingEntity e, String set) {
    int n = 0;
    for (var slot : new EquipmentSlot[] {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
      var a = setOf(e.getItemBySlot(slot));
      if (a != null && a.id.equals(set)) n++;
    }
    return n;
  }

  // ------------------------------------------------------------------ passives of the armour pieces (attributes, shown in the tooltip)

  /** An extra attribute of a set, per piece. {@code bootsOnly} puts it on the boots alone. */
  record Passive(Holder<Attribute> attribute, double amount, boolean bootsOnly) {}

  static List<Passive> passives(String set) {
    return switch (set) {
      case "wolfhide" -> List.of(new Passive(Attributes.SNEAKING_SPEED, .1, false));
      case "batskin" -> List.of(new Passive(Attributes.JUMP_STRENGTH, .04, false), new Passive(Attributes.FALL_DAMAGE_MULTIPLIER, -.1, false));
      case "shroud" -> List.of(new Passive(Attributes.SAFE_FALL_DISTANCE, 1, false));
      case "chitin" -> List.of(new Passive(Attributes.MOVEMENT_EFFICIENCY, .15, false), new Passive(Attributes.STEP_HEIGHT, .25, true));
      case "vermilion" -> List.of(new Passive(Attributes.BURNING_TIME, -.125, false));
      case "sunstone" -> List.of(new Passive(Attributes.BURNING_TIME, -.2, false));
      case "moonsteel" -> List.of(new Passive(Attributes.SNEAKING_SPEED, .05, false));
      case "emerald" -> List.of(new Passive(Attributes.LUCK, .5, false));
      case "lapis" -> List.of(new Passive(Attributes.OXYGEN_BONUS, .5, false), new Passive(Attributes.SUBMERGED_MINING_SPEED, .15, false));
      default -> List.of();
    };
  }

  static void attributes(ItemAttributeModifierEvent e) {
    var i = info(e.getItemStack());
    if (i == null || i.armor == null) return;
    var slot = i.part.getSlot();
    for (var p : passives(i.armor.id)) {
      if (p.bootsOnly && i.part != ArmorType.BOOTS) continue;
      var id = Identifier.fromNamespaceAndPath("noctis", "gear_" + i.armor.id + "_" + i.part.getName() + "_" + p.attribute.getRegisteredName().replace(':', '_').replace('.', '_'));
      e.addModifier(p.attribute, new AttributeModifier(id, p.amount, AttributeModifier.Operation.ADD_VALUE), EquipmentSlotGroup.bySlot(slot));
    }
  }

  // ------------------------------------------------------------------ small hooks

  /** Damage a silver tool adds against vampires, werewolves and the undead. */
  static final float SILVER_TOOL = 1.25f;
  /** Share of damage a silver armour piece takes off an attack by a vampire or werewolf. */
  static final float SILVER_WARD = .04f;
  /** Share of damage the full Boneplate set takes off an attack by the undead. */
  static final float BONE_WARD = .15f;
  /** Damage a moonsteel tool adds under an open night sky (and in the Threshold). */
  static final float MOON_TOOL = 1.15f;
  /** Seconds a sunstone tool sets the undead alight for, and seconds an undead attacker burns against the full sunstone set. */
  static final float SUN_BURN = 3f;
  static final float SUN_WARD_BURN = 4f;

  /** Night as the moonsteel hooks mean it: the Threshold, or the open sky after dark. */
  static boolean night(net.minecraft.world.level.Level level, net.minecraft.core.BlockPos pos) {
    return level.dimension() == Noctis.REALM || (!level.isBrightOutside() && level.canSeeSky(pos));
  }

  static boolean isUndead(LivingEntity m) {
    return m.is(EntityTypeTags.UNDEAD);
  }

  /** The held tool of a silver material that strikes silver's foes harder, as a multiplier (1 when nothing applies). */
  static float toolMultiplier(ItemStack held, LivingEntity target) {
    var i = info(held);
    if (i == null || i.mat == null) return 1;
    if (i.mat.id.equals("silver") && (Bloodline.silverFoe(target) || isUndead(target))) return SILVER_TOOL;
    if (i.mat.id.equals("moonsteel") && night(target.level(), target.blockPosition())) return MOON_TOOL;
    return 1;
  }

  /** The multiplier on damage taken by a wearer, from the worn sets and the attacker. */
  static float wardMultiplier(LivingEntity wearer, LivingEntity attacker) {
    float k = 1;
    if (attacker == null) return k;
    int silver = pieces(wearer, "silver");
    if (silver > 0 && Bloodline.silverFoe(attacker)) k *= 1 - SILVER_WARD * silver;
    if (isUndead(attacker) && full(wearer, "boneplate")) k *= 1 - BONE_WARD;
    return k;
  }

  /** The full sunstone set burns an undead attacker: returns whether it did. */
  static boolean sunWard(LivingEntity wearer, LivingEntity attacker) {
    if (attacker == null || !isUndead(attacker) || !full(wearer, "sunstone")) return false;
    attacker.igniteForSeconds(SUN_WARD_BURN);
    return true;
  }

  static void incoming(LivingIncomingDamageEvent e) {
    var src = e.getSource();
    if (src.getDirectEntity() instanceof LivingEntity attacker) {
      float k = toolMultiplier(attacker.getMainHandItem(), e.getEntity());
      if (k != 1) e.setAmount(e.getAmount() * k);
    }
    if (src.getEntity() instanceof LivingEntity attacker) {
      float k = wardMultiplier(e.getEntity(), attacker);
      if (k != 1) e.setAmount(e.getAmount() * k);
      sunWard(e.getEntity(), attacker);
    }
  }

  /** Bloodstone tools: a strike that draws blood restores a little health, at most once a second. Sunstone tools set the undead alight. */
  static void dealt(LivingDamageEvent.Post e) {
    if (!(e.getSource().getDirectEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0) return;
    var i = info(p.getMainHandItem());
    if (i == null || i.mat == null) return;
    if (i.mat.id.equals("sunstone") && isUndead(e.getEntity())) e.getEntity().igniteForSeconds(SUN_BURN);
    if (!i.mat.id.equals("bloodstone")) return;
    long t = p.level().getGameTime();
    if (t - p.getPersistentData().getLongOr("noctisBleed", -100) < 20) return;
    p.getPersistentData().putLong("noctisBleed", t);
    p.heal(1);
  }

  /** Mining speed hooks: moonsteel at night and in the Threshold, sunstone in daylight under the open sky, vermilion in the Nether. */
  static void breakSpeed(PlayerEvent.BreakSpeed e) {
    var i = info(e.getEntity().getMainHandItem());
    if (i == null || i.mat == null) return;
    var level = e.getEntity().level();
    float k = 1;
    switch (i.mat.id) {
      case "moonsteel" -> {
        if (level.dimension() == Noctis.REALM || !level.isBrightOutside()) k = 1.25f;
      }
      case "sunstone" -> {
        var pos = e.getPosition();
        if (level.isBrightOutside() && pos.isPresent() && level.canSeeSky(pos.get().above())) k = 1.25f;
      }
      case "vermilion" -> {
        if (level.dimension() == net.minecraft.world.level.Level.NETHER) k = 1.3f;
      }
      default -> {}
    }
    if (k != 1) e.setNewSpeed(e.getNewSpeed() * k);
  }

  /** Set bonuses, checked twice a second: Wraithshroud slows a fall while sneaking, Chitin shakes off poison. */
  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 10 != 3) return;
    var head = setOf(p.getItemBySlot(EquipmentSlot.HEAD));
    if (head == null) return;
    if (head.id.equals("shroud") && !p.onGround() && p.isShiftKeyDown() && p.getDeltaMovement().y < -.2 && full(p, "shroud"))
      p.addEffect(new net.minecraft.world.effect.MobEffectInstance(MobEffects.SLOW_FALLING, 30, 0, true, false, true));
    else if (head.id.equals("chitin") && p.hasEffect(MobEffects.POISON) && full(p, "chitin")) p.removeEffect(MobEffects.POISON);
    else if (head.id.equals("bloodstone") && p.hasEffect(Brews.BLEEDING) && full(p, "bloodstone")) p.removeEffect(Brews.BLEEDING);
    else if (head.id.equals("moonsteel") && full(p, "moonsteel") && night(p.level(), p.blockPosition()))
      p.addEffect(new net.minecraft.world.effect.MobEffectInstance(MobEffects.SPEED, 50, 0, true, false, true));
  }

  // ------------------------------------------------------------------ tooltips

  /** Lines of the passives that are not attribute modifiers (those the game lists by itself). */
  static final Map<String, String> TOOL_LINE = Map.of(
      "silver", T.n("Strikes vampires, werewolves and the undead 25% harder."),
      "bloodstone", T.n("A strike that draws blood restores 1 health, once a second."),
      "moonsteel", T.n("Digs 25% faster at night and in the Threshold."),
      "sunstone", T.n("Digs 25% faster in daylight under the open sky."),
      "vermilion", T.n("Digs 30% faster in the Nether."),
      "gehenite", T.n("Fireproof: it survives fire and lava."));
  /** A second line for tools whose habit has two parts. */
  static final Map<String, String> TOOL_LINE2 = Map.of(
      "moonsteel", T.n("Strikes 15% harder under the open night sky."),
      "sunstone", T.n("Strikes set the undead alight."));
  static final Map<String, String> SET_LINE = Map.ofEntries(
      Map.entry("bloodstone", T.n("Full set: Bleeding cannot take hold.")),
      Map.entry("emerald", T.n("Each piece: +0.5 luck.")),
      Map.entry("lapis", T.n("Each piece: breathe longer and mine faster under water.")),
      Map.entry("silver", T.n("Each piece: attacks by vampires and werewolves hurt 4% less.")),
      Map.entry("frostgold", T.n("Powder snow cannot freeze the wearer.")),
      Map.entry("shroud", T.n("Full set: sneak while falling to float down slowly.")),
      Map.entry("boneplate", T.n("Full set: the undead strike 15% softer.")),
      Map.entry("chitin", T.n("Full set: poison cannot take hold.")),
      Map.entry("sunstone", T.n("Full set: undead that strike you catch fire.")),
      Map.entry("moonsteel", T.n("Full set: Speed I under the open night sky.")),
      Map.entry("gehenite", T.n("Fireproof: it survives fire and lava.")));

  static void tooltip(ItemTooltipEvent e) {
    var i = info(e.getItemStack());
    if (i == null) return;
    var tip = e.getToolTip();
    int at = Math.min(1, tip.size());
    String line = i.mat != null ? TOOL_LINE.get(i.mat.id) : SET_LINE.get(i.armor.id);
    if (line != null) tip.add(at, T.tr(line).withStyle(ChatFormatting.GRAY));
    String line2 = i.mat != null ? TOOL_LINE2.get(i.mat.id) : null;
    if (line2 != null) tip.add(at + (line != null ? 1 : 0), T.tr(line2).withStyle(ChatFormatting.GRAY));
  }

  // ------------------------------------------------------------------ drops

  /** Bosses leave their guaranteed share of the mob materials on top of their own loot. */
  static void bossDrops(LivingDropsEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l) || !(dead instanceof Dread.Boss boss)) return;
    var drop = BOSS.get(boss.kind());
    if (drop == null) return;
    var stack = new ItemStack(Foundry.item((String) drop[0]), (int) drop[1]);
    e.getDrops().add(new ItemEntity(l, dead.getX(), dead.getY() + .5, dead.getZ(), stack));
  }

  /** Vanilla spiders, bats and spirits give chitin, membrane and shroud to anyone, so the early sets are not behind a pact: percent chances, looting adds 7 a level. */
  static void vanillaDrops(LivingDropsEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l) || !(e.getSource().getEntity() instanceof Player)) return;
    var type = dead.getType();
    String item = null;
    int chance = 0;
    if (type == EntityType.SPIDER || type == EntityType.CAVE_SPIDER || type == EntityType.SILVERFISH || type == EntityType.ENDERMITE) {
      item = "fiend_chitin";
      chance = type == EntityType.SPIDER ? 18 : 10;
    } else if (type == EntityType.PHANTOM || type == EntityType.VEX) {
      item = "wraith_shroud";
      chance = 30;
    } else if (type == EntityType.BAT) {
      item = "bat_membrane";
      chance = 20;
    }
    if (item == null) return;
    chance += 7 * Spoils.looting(l, e.getSource());
    if (l.getRandom().nextInt(100) < chance) e.getDrops().add(new ItemEntity(l, dead.getX(), dead.getY(), dead.getZ(), new ItemStack(Foundry.item(item))));
  }
}
