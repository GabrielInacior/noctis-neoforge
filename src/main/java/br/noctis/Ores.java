package br.noctis;

import static br.noctis.Noctis.*;

import java.util.List;
import java.util.function.UnaryOperator;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.valueproviders.UniformInt;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.SmithingTemplateItem;
import net.minecraft.world.level.block.DropExperienceBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

/**
 * Ores and the gear ladder (docs/PROGRESSION.md). Registers the Overworld, Nether and Gehena ores
 * that 0.3 lacked, their raw drops, ingots, nuggets and storage blocks, and the four upgrade
 * templates the smithing table uses to raise pact gear one tier at a time:
 *
 * <pre>
 * Initiate  --pact template + clan mineral-->       Adept
 * Adept     --ascendant template + vermilion-->     Ascendant
 * Ascendant --exalted template + gehenite-->        Exalted
 * Exalted   --eternal template + primordial core--> Eternal
 * </pre>
 *
 * Recipes, loot, tags, worldgen and art are data written by tools/ores.py and tools/gehena_world.py.
 * Smithing keeps every component of the base item, so runes, enchantments and damage survive an
 * upgrade. Block and item ids are new; the 0.3 ids (bloodstone_ore, moonsteel, ...) stay where
 * Foundry and Gehena register them.
 */
final class Ores {
  /** Template ids are TEMPLATES[i] + "_upgrade_template"; index = tier reached - 1. */
  static final String[] TEMPLATES = {"pact", "ascendant", "exalted", "eternal"};

  static final String[] ITEMS_PLAIN = {
    "raw_moonsteel", "moonsteel_nugget", "raw_silver", "silver_ingot", "silver_nugget", "cinnabar",
    "vermilion_ingot", "iolite", "saltpetre"
  };

  static void init() {
    UnaryOperator<BlockBehaviour.Properties> stone =
        p -> p.mapColor(MapColor.STONE).strength(3, 3).requiresCorrectToolForDrops();
    UnaryOperator<BlockBehaviour.Properties> deep =
        p ->
            p.mapColor(MapColor.DEEPSLATE)
                .strength(4.5f, 3)
                .requiresCorrectToolForDrops()
                .sound(SoundType.DEEPSLATE);
    // Overworld: deepslate twins of the three pact ores, and silver in both rocks.
    ore("deepslate_bloodstone_ore", 3, 7, p -> deep.apply(p).lightLevel(s -> 4));
    ore("deepslate_moonsteel_ore", 0, 0, p -> deep.apply(p).lightLevel(s -> 4));
    ore("deepslate_sunstone_ore", 3, 7, p -> deep.apply(p).lightLevel(s -> 4));
    ore("silver_ore", 0, 0, stone);
    ore("deepslate_silver_ore", 0, 0, deep);
    // Nether: cinnabar in netherrack and in blackstone.
    ore(
        "cinnabar_ore",
        2,
        5,
        p -> p.mapColor(MapColor.NETHER).strength(3, 3).requiresCorrectToolForDrops().sound(SoundType.NETHER_ORE));
    ore(
        "blackstone_cinnabar_ore",
        2,
        5,
        p ->
            p.mapColor(MapColor.COLOR_BLACK)
                .strength(3, 6)
                .requiresCorrectToolForDrops()
                .sound(SoundType.GILDED_BLACKSTONE));
    // Gehena: gehenite deep in abyssal slate, iolite in the glacier, saltpetre in the salt flats.
    ore(
        "gehenite_ore",
        0,
        0,
        p ->
            p.mapColor(MapColor.COLOR_BLACK)
                .strength(20, 1200)
                .requiresCorrectToolForDrops()
                .sound(SoundType.ANCIENT_DEBRIS));
    ore(
        "iolite_ore",
        3,
        7,
        p ->
            p.mapColor(MapColor.COLOR_LIGHT_BLUE)
                .strength(3.5f, 6)
                .requiresCorrectToolForDrops()
                .sound(SoundType.DEEPSLATE)
                .lightLevel(s -> 3));
    ore(
        "saltpetre_ore",
        1,
        4,
        p -> p.mapColor(MapColor.SNOW).strength(3, 3).requiresCorrectToolForDrops().sound(SoundType.CALCITE));

    // Storage blocks, nine to one.
    block("bloodstone_block", MapColor.COLOR_RED, 5, SoundType.METAL);
    block("sunstone_block", MapColor.GOLD, 5, SoundType.METAL);
    block("moonsteel_block", MapColor.COLOR_LIGHT_BLUE, 5, SoundType.METAL);
    block("raw_moonsteel_block", MapColor.COLOR_BLUE, 5, SoundType.STONE);
    block("silver_block", MapColor.METAL, 5, SoundType.METAL);
    block("raw_silver_block", MapColor.METAL, 5, SoundType.STONE);
    block("vermilion_block", MapColor.FIRE, 5, SoundType.METAL);
    var gehenite =
        Foundry.BLOCKS.registerSimpleBlock(
            "gehenite_block",
            p ->
                p.mapColor(MapColor.COLOR_PURPLE)
                    .strength(50, 1200)
                    .requiresCorrectToolForDrops()
                    .sound(SoundType.NETHERITE_BLOCK));
    Foundry.items.put(
        "gehenite_block",
        ITEMS.registerSimpleBlockItem("gehenite_block", gehenite, p -> p.fireResistant()));

    for (String id : ITEMS_PLAIN) Foundry.items.put(id, ITEMS.registerSimpleItem(id, p -> p));
    Foundry.items.put("raw_gehenite", ITEMS.registerSimpleItem("raw_gehenite", p -> p.fireResistant()));

    Rarity[] rarity = {Rarity.COMMON, Rarity.UNCOMMON, Rarity.RARE, Rarity.EPIC};
    for (int i = 0; i < TEMPLATES.length; i++) {
      String t = TEMPLATES[i], id = t + "_upgrade_template";
      Rarity r = rarity[i];
      int tier = i;
      Foundry.items.put(
          id,
          ITEMS.registerItem(
              id,
              p ->
                  new SmithingTemplateItem(
                      text(t, "applies_to", true),
                      text(t, "ingredients", true),
                      text(t, "base_slot_description", false),
                      text(t, "additions_slot_description", false),
                      List.of(
                          slot("helmet"), slot("sword"), slot("chestplate"), slot("leggings"),
                          slot("boots")),
                      tier <= 1 ? List.of(slot("ingot"), slot("diamond")) : List.of(slot("ingot")),
                      (tier >= 1 ? p.fireResistant() : p).rarity(r))));
    }
    NeoForge.EVENT_BUS.addListener(Ores::spoils);
  }

  static void ore(String id, int xpMin, int xpMax, UnaryOperator<BlockBehaviour.Properties> props) {
    var xp = UniformInt.of(xpMin, xpMax);
    var holder = Foundry.BLOCKS.registerBlock(id, p -> new DropExperienceBlock(xp, p), props);
    Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
  }

  static void block(String id, MapColor color, float strength, SoundType sound) {
    var holder =
        Foundry.BLOCKS.registerSimpleBlock(
            id, p -> p.mapColor(color).strength(strength, 6).requiresCorrectToolForDrops().sound(sound));
    Foundry.items.put(id, ITEMS.registerSimpleBlockItem(id, holder));
  }

  private static Component text(String template, String part, boolean blue) {
    var c = Component.translatable("item.noctis.smithing_template." + template + "." + part);
    return blue ? c.withStyle(net.minecraft.ChatFormatting.BLUE) : c;
  }

  private static Identifier slot(String name) {
    return Identifier.withDefaultNamespace("container/slot/" + name);
  }

  /**
   * Templates from bosses, on top of their own loot: trials give the pact template, elders and
   * the Overworld Sovereigns the ascendant one, Vharn two ascendant, Nyx and the Gehena kings the
   * exalted one, the Hollow Seraph two eternal.
   */
  /** A template and how many a boss drops. */
  record Template(String id, int count) {}

  /** What a Dread boss of this kind leaves: trials the pact template, elders (Bjarnulf too) and Vharn the ascendant one, Nyx the exalted one, the Seraph the eternal one. */
  static Template templateOf(int kind) {
    if (kind == 0) return new Template("eternal", 2);
    if (kind <= 3 || kind == 9) return new Template("ascendant", 1);
    if (kind <= 6) return new Template("pact", 2);
    if (kind == 7) return new Template("ascendant", 2);
    return new Template("exalted", 1);
  }

  /** What a Sovereign leaves: the Threshold's the ascendant template, the kings of Gehena two exalted ones. */
  static Template templateOfSovereign(boolean ancient) {
    return ancient ? new Template("exalted", 2) : new Template("ascendant", 1);
  }

  static void spoils(LivingDropsEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l)) return;
    Template t = null;
    if (dead instanceof Dread.Boss boss) t = templateOf(boss.kind());
    else if (Sovereigns.boss(dead) > 0) t = templateOfSovereign(dead.getPersistentData().getIntOr("ancient", 0) == 1);
    if (t == null) return;
    var stack = new ItemStack(Foundry.item(t.id() + "_upgrade_template"), t.count());
    e.getDrops().add(new ItemEntity(l, dead.getX(), dead.getY() + .5, dead.getZ(), stack));
  }
}
