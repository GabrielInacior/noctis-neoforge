package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.component.Consumables;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.ShearsItem;
import net.minecraft.world.item.consume_effects.ApplyStatusEffectsConsumeEffect;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.material.MapColor;

/**
 * The craft layer around the gear materials (docs/GEAR.md section 6): two alloy ingots and silver dust, silver and moonsilver shears, six tonics
 * brewed from monster materials (a drink with one vanilla effect, glass bottle returned) and twelve decorative blocks of the metals and drops.
 * The tables below are read by tools/gear.py with regular expressions; keep the shape of the {@code new Tonic}, {@code new Shears} and
 * {@code new Cube} lines.
 */
final class GearExtras {
  private GearExtras() {}

  /** Plain crafting materials: silver dust (an ingot grinds to two), moonsilver (moonsteel and silver) and dawngold (frostgold and sunstone). */
  static final String[] PLAIN = {"silver_dust", "moonsilver_ingot", "dawngold_ingot"};

  /** A drink: effect id in the vanilla registry, duration in seconds, amplifier. */
  record Tonic(String id, String effect, int seconds, int amplifier) {}

  static final Tonic[] TONICS = {
    new Tonic("fleetfoot_tonic", "speed", 90, 0),
    new Tonic("nightsight_tonic", "night_vision", 180, 0),
    new Tonic("wraith_draught", "slow_falling", 60, 0),
    new Tonic("bonebinder_salve", "resistance", 45, 0),
    new Tonic("carapace_elixir", "haste", 60, 0),
    new Tonic("sunlit_tonic", "fire_resistance", 120, 0),
  };

  /** Shears: durability (vanilla 238). */
  record Shears(String id, int durability) {}

  static final Shears[] SHEARS = {new Shears("silver_shears", 260), new Shears("moonsilver_shears", 700)};

  /** A decorative cube: hardness, whether it needs a pickaxe, sound. */
  record Cube(String id, float strength, boolean tool, String sound) {}

  static final Cube[] CUBES = {
    new Cube("silver_plating", 3f, true, "metal"),
    new Cube("moonsteel_tiles", 3f, true, "metal"),
    new Cube("chiselled_moonsteel", 3f, true, "metal"),
    new Cube("sunstone_bricks", 3f, true, "stone"),
    new Cube("chiselled_sunstone", 3f, true, "stone"),
    new Cube("frostgold_plating", 3f, true, "metal"),
    new Cube("spirit_iron_lattice", 3f, true, "metal"),
    new Cube("vermilion_tiles", 3f, true, "metal"),
    new Cube("gehenite_bricks", 4f, true, "stone"),
    new Cube("bone_plating", 2f, true, "bone"),
    new Cube("hide_patchwork", .8f, false, "wool"),
    new Cube("chitin_mosaic", 2f, true, "stone"),
  };

  static void init() {
    for (String id : PLAIN) Foundry.items.put(id, ITEMS.registerSimpleItem(id, p -> p));
    for (Tonic t : TONICS) {
      var effect = BuiltInRegistries.MOB_EFFECT.get(Identifier.withDefaultNamespace(t.effect())).orElseThrow();
      var drink =
          Consumables.defaultDrink()
              .onConsume(new ApplyStatusEffectsConsumeEffect(new MobEffectInstance(effect, t.seconds() * 20, t.amplifier())))
              .build();
      var food = new FoodProperties.Builder().nutrition(0).saturationModifier(0f).alwaysEdible().build();
      Foundry.items.put(t.id(), ITEMS.registerSimpleItem(t.id(), p -> p.craftRemainder(Items.GLASS_BOTTLE).food(food, drink).usingConvertsTo(Items.GLASS_BOTTLE).stacksTo(16)));
    }
    for (Shears s : SHEARS)
      Foundry.items.put(s.id(), ITEMS.registerItem(s.id(), p -> new ShearsItem(p.durability(s.durability()).component(net.minecraft.core.component.DataComponents.TOOL, ShearsItem.createToolProperties()))));
    for (Cube c : CUBES) {
      var sound =
          switch (c.sound()) {
            case "metal" -> SoundType.METAL;
            case "bone" -> SoundType.BONE_BLOCK;
            case "wool" -> SoundType.WOOL;
            default -> SoundType.STONE;
          };
      var color = c.id().startsWith("sunstone") ? MapColor.GOLD : c.id().startsWith("moon") ? MapColor.COLOR_LIGHT_BLUE : c.id().startsWith("vermilion") ? MapColor.COLOR_RED
          : c.id().startsWith("gehenite") ? MapColor.COLOR_PURPLE : c.id().startsWith("bone") ? MapColor.SAND : c.id().startsWith("hide") ? MapColor.COLOR_BROWN
          : c.id().startsWith("chitin") ? MapColor.CRIMSON_NYLIUM : c.id().startsWith("spirit") ? MapColor.WARPED_NYLIUM : c.id().startsWith("frost") ? MapColor.SNOW : MapColor.METAL;
      var holder =
          Foundry.BLOCKS.registerSimpleBlock(
              c.id(), p -> {
                p = p.mapColor(color).strength(c.strength(), 6).sound(sound);
                return c.tool() ? p.requiresCorrectToolForDrops() : p;
              });
      Foundry.items.put(c.id(), ITEMS.registerSimpleBlockItem(c.id(), holder));
    }
  }
}
