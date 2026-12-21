package br.noctis;

import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;

/**
 * The plain gear layer (docs/GEAR.md, tools/gear.py, tools/gear_check.py): every tool, armour piece, metal item, mob material and block is
 * registered, translated in both languages, has a model, an item definition and a texture; tools open exactly the blocks their tier should;
 * stats climb with the tier; every recipe the generator writes exists; every drop of the Spoils table resolves to a registered item; and the
 * pure helpers of the small hooks do what the docs say.
 */
final class GearTest {
  private GearTest() {}

  private static int checks;

  private static void ok(GameTestHelper test, boolean condition, String message) {
    checks++;
    test.assertTrue(condition, message);
  }

  private static boolean has(String path) {
    return GearTest.class.getClassLoader().getResource(path) != null;
  }

  private static com.google.gson.JsonObject lang(String name) {
    try (var in = GearTest.class.getResourceAsStream("/assets/noctis/lang/" + name + ".json")) {
      return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }

  private static ItemStack stack(String id) {
    var item = BuiltInRegistries.ITEM.get(Identifier.fromNamespaceAndPath("noctis", id));
    return item.isPresent() ? new ItemStack(item.get().value()) : ItemStack.EMPTY;
  }

  static void run(GameTestHelper test) {
    checks = 0;
    var en = lang("en_us");
    var pt = lang("pt_br");
    Set<String> seen = new HashSet<>();

    // ---- tools: 8 materials x 4 kinds
    ok(test, Gear.TOOLS.length == 8, "Eight tool materials: " + Gear.TOOLS.length);
    for (var m : Gear.TOOLS) {
      for (String kind : Gear.TOOL_KINDS) {
        String id = m.id() + "_" + kind;
        ok(test, seen.add(id), "No duplicate id " + id);
        var s = stack(id);
        ok(test, !s.isEmpty(), "Tool registered: " + id);
        ok(test, s.getMaxDamage() == m.durability(), "Durability " + id + ": " + s.getMaxDamage() + " vs " + m.durability());
        ok(test, s.get(DataComponents.TOOL) != null, "Tool component: " + id);
        asset(test, en, pt, id, "item");
        boolean smith = m.id().equals("gehenite");
        ok(test, has("data/noctis/recipe/" + (smith ? "smithing" : "gear") + "/" + id + ".json"), "Recipe of " + id);
        ok(test, has("assets/noctis/models/item/" + id + ".json"), "Handheld model of " + id);
      }
    }
    // mining tiers: what each tool opens, and what it must not
    for (var m : Gear.TOOLS) {
      var pick = stack(m.id() + "_pickaxe");
      boolean iron = pick.isCorrectToolForDrops(Blocks.IRON_ORE.defaultBlockState());
      boolean diamond = pick.isCorrectToolForDrops(Blocks.DIAMOND_ORE.defaultBlockState());
      boolean obsidian = pick.isCorrectToolForDrops(Blocks.OBSIDIAN.defaultBlockState());
      boolean debris = pick.isCorrectToolForDrops(Blocks.ANCIENT_DEBRIS.defaultBlockState());
      boolean stone = pick.isCorrectToolForDrops(Blocks.STONE.defaultBlockState());
      ok(test, stone && iron, m.id() + " pickaxe mines stone and iron ore");
      switch (m.tier()) {
        case "stone" -> ok(test, !diamond && !obsidian, m.id() + " (stone tier) does not open diamond ore or obsidian");
        case "iron" -> ok(test, diamond && !obsidian && !debris, m.id() + " (iron tier) opens diamond ore, not obsidian");
        default -> ok(test, diamond && obsidian && debris, m.id() + " (diamond tier or better) opens obsidian and ancient debris");
      }
      ok(test, pick.getDestroySpeed(Blocks.STONE.defaultBlockState()) > 1, m.id() + " digs faster than a hand");
      var axe = stack(m.id() + "_axe");
      ok(test, axe.getDestroySpeed(Blocks.OAK_LOG.defaultBlockState()) > 1, m.id() + " axe cuts wood");
      var shovel = stack(m.id() + "_shovel");
      ok(test, shovel.getDestroySpeed(Blocks.DIRT.defaultBlockState()) > 1, m.id() + " shovel digs dirt");
      var hoe = stack(m.id() + "_hoe");
      ok(test, hoe.getDestroySpeed(Blocks.HAY_BLOCK.defaultBlockState()) > 1, m.id() + " hoe cuts hay");
    }
    // the ladder: durability climbs through the tiers, and gehenite beats netherite
    ok(test, Gear.mat("frostgold").durability() < Gear.mat("silver").durability(), "Frostgold wears out before silver");
    ok(test, Gear.mat("silver").durability() < Gear.mat("spirit_iron").durability(), "Silver wears out before spirit iron");
    ok(test, Gear.mat("spirit_iron").durability() < Gear.mat("vermilion").durability(), "Spirit iron wears out before vermilion");
    ok(test, Gear.mat("gehenite").durability() > new ItemStack(net.minecraft.world.item.Items.NETHERITE_PICKAXE).getMaxDamage(), "Gehenite outlasts netherite");
    ok(test, Gear.mat("gehenite").speed() > Gear.mat("vermilion").speed() && Gear.mat("gehenite").bonus() > Gear.mat("moonsteel").bonus(), "Gehenite is the best tool");

    // ---- armour: 11 sets x 4 pieces
    ok(test, Gear.ARMOR.length == 12, "Twelve armour sets: " + Gear.ARMOR.length);
    for (var a : Gear.ARMOR) {
      for (String part : new String[] {"helmet", "chestplate", "leggings", "boots"}) {
        String id = a.id() + "_" + part;
        ok(test, seen.add(id), "No duplicate id " + id);
        var s = stack(id);
        ok(test, !s.isEmpty(), "Armour registered: " + id);
        ok(test, s.get(DataComponents.EQUIPPABLE) != null, "Equippable: " + id);
        asset(test, en, pt, id, "item");
        boolean smith = a.id().equals("gehenite");
        ok(test, has("data/noctis/recipe/" + (smith ? "smithing" : "gear") + "/" + id + ".json"), "Recipe of " + id);
      }
      ok(test, has("assets/noctis/equipment/" + a.id() + ".json"), "Equipment asset of " + a.id());
      ok(test, has("assets/noctis/textures/entity/equipment/humanoid/" + a.id() + ".png"), "Worn layer of " + a.id());
      ok(test, has("assets/noctis/textures/entity/equipment/humanoid_leggings/" + a.id() + ".png"), "Worn leggings layer of " + a.id());
      ok(test, has("data/noctis/tags/item/repairs_" + a.id() + "_armor.json"), "Repair tag of " + a.id());
      ok(test, stack(a.id() + "_chestplate").isValidRepairItem(stack(a.repair())), a.id() + " is repaired with " + a.repair());
    }
    // the tier table: the ore sets climb, and the mob sets sit between them
    String[] order = {"frostgold", "silver", "spirit_iron", "moonsteel", "sunstone", "vermilion", "gehenite"};
    int last = 0;
    float lastTough = -1;
    for (String set : order) {
      var a = Gear.armor(set);
      int pts = Gear.points(a);
      ok(test, pts > last, "Armour points climb: " + set + " " + pts + " > " + last);
      ok(test, a.tough() >= lastTough, "Toughness never falls: " + set);
      last = pts;
      lastTough = a.tough();
    }
    ok(test, Gear.points(Gear.armor("gehenite")) <= 28, "Plain gehenite does not outrun the Exalted bloodline set (28)");
    ok(test, Gear.points(Gear.armor("chitin")) <= Gear.points(Gear.armor("vermilion")), "Chitin does not outrun vermilion");
    ok(test, Gear.points(Gear.armor("wolfhide")) > Gear.points(Gear.armor("shroud")), "Hide protects more than a shroud");

    // ---- metal items, mob materials, blocks
    for (String id : Gear.METAL_ITEMS) {
      ok(test, seen.add(id), "No duplicate id " + id);
      ok(test, !stack(id).isEmpty(), "Metal item registered: " + id);
      asset(test, en, pt, id, "item");
    }
    for (String id : Gear.MOB_DROPS) {
      ok(test, seen.add(id), "No duplicate id " + id);
      ok(test, !stack(id).isEmpty(), "Mob material registered: " + id);
      asset(test, en, pt, id, "item");
    }
    for (String id : Gear.BLOCKS) {
      ok(test, BuiltInRegistries.BLOCK.containsKey(Identifier.fromNamespaceAndPath("noctis", id)), "Block registered: " + id);
      ok(test, !stack(id).isEmpty(), "Block item registered: " + id);
      ok(test, has("assets/noctis/textures/block/" + id + ".png"), "Block texture " + id);
      ok(test, has("assets/noctis/blockstates/" + id + ".json") && has("assets/noctis/models/block/" + id + ".json"), "Block model " + id);
      ok(test, has("data/noctis/loot_table/blocks/" + id + ".json"), "Block loot " + id);
      String key = "block.noctis." + id;
      ok(test, en.has(key) && pt.has(key) && !en.get(key).equals(pt.get(key)), "Block names in both languages: " + id);
    }
    for (String id : Gear.LAMPS) {
      var block = BuiltInRegistries.BLOCK.get(Identifier.fromNamespaceAndPath("noctis", id));
      ok(test, block.isPresent() && !stack(id).isEmpty(), "Lamp registered: " + id);
      int light = block.get().value().defaultBlockState().getLightEmission();
      ok(test, id.startsWith("sunstone") ? light == 15 : light == 12, "Lamp light of " + id + ": " + light);
      ok(test, has("assets/noctis/textures/block/" + id + ".png") && has("assets/noctis/blockstates/" + id + ".json") && has("data/noctis/loot_table/blocks/" + id + ".json") && has("data/noctis/recipe/gear/" + id + ".json"), "Lamp assets and recipe: " + id);
      String key = "block.noctis." + id;
      ok(test, en.has(key) && pt.has(key) && !en.get(key).equals(pt.get(key)), "Lamp names in both languages: " + id);
    }
    ok(test, has("data/noctis/recipe/gear/sunstone_shard_from_sunstone.json") && has("data/noctis/recipe/gear/sunstone_from_shards.json"), "A sunstone breaks into shards and back");
    ok(test, has("data/noctis/recipe/smelting/sunstone_shard_from_smelting_sunstone_gear.json") && has("data/noctis/recipe/smelting/moonsteel_nugget_from_blasting_moonsteel_gear.json"), "Sunstone and moonsteel gear melts down");
    for (String metal : new String[] {"spirit_iron", "frostgold", "vermilion", "gehenite"}) {
      ok(test, has("data/noctis/recipe/gear/" + metal + "_nugget_from_" + metal + "_ingot.json"), "Nugget recipe " + metal);
      ok(test, has("data/noctis/recipe/gear/" + metal + "_ingot_from_nuggets.json"), "Ingot from nuggets " + metal);
    }
    ok(test, has("data/noctis/recipe/smelting/spirit_iron_ingot_from_smelting_raw_spirit_iron.json"), "Raw spirit iron smelts");
    ok(test, has("data/noctis/recipe/smelting/frostgold_ingot_from_blasting_frostgold_ore.json"), "Frostgold ore blasts to an ingot");
    ok(test, has("data/noctis/recipe/smelting/iron_ingot_from_smelting_spirit_iron_ingot.json"), "Spirit iron refines back to iron");

    // ---- drops: every creature of the Spoils table that names a gear material names a registered item; every mob material has sources
    Set<String> sourced = new HashSet<>();
    for (var e : Spoils.TABLE.entrySet()) {
      for (String d : e.getValue()) {
        String item = d.contains(":") ? d.substring(0, d.indexOf(':')) : d;
        ok(test, BuiltInRegistries.ITEM.containsKey(Identifier.fromNamespaceAndPath("noctis", item)) || BuiltInRegistries.ITEM.containsKey(Identifier.parse(item)), "Spoils item resolves: " + e.getKey() + " " + item);
        if (Gear.isMobDrop(item)) sourced.add(item);
      }
    }
    for (String d : Gear.MOB_DROPS) ok(test, sourced.contains(d), "A creature drops " + d);
    for (var boss : Gear.BOSS.values()) ok(test, Gear.isMobDrop((String) boss[0]) && (int) boss[1] > 0, "Boss drop is a mob material");
    for (String d : Gear.MOB_DROPS) ok(test, !java.util.Arrays.stream(Spoils.MATERIALS).anyMatch(r -> r[0].equals(d)), d + " is not an amulet material");

    // ---- hooks: pure helpers
    var level = test.getLevel();
    LivingEntity zombie = EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    LivingEntity cow = EntityType.COW.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    ok(test, Gear.toolMultiplier(stack("silver_pickaxe"), zombie) == Gear.SILVER_TOOL, "Silver tools hit the undead harder");
    ok(test, Gear.toolMultiplier(stack("silver_pickaxe"), cow) == 1, "Silver tools do nothing special against a cow");
    ok(test, Gear.toolMultiplier(stack("spirit_iron_pickaxe"), zombie) == 1, "Only silver has the silver habit");
    ok(test, Gear.toolMultiplier(ItemStack.EMPTY, zombie) == 1, "An empty hand has no habit");
    ok(test, Gear.wardMultiplier(cow, zombie) == 1, "An unarmoured wearer has no ward");
    var info = Gear.info(stack("chitin_boots"));
    ok(test, info != null && info.armor() != null && info.armor().id().equals("chitin"), "Item lookup finds the set of a piece");
    ok(test, Gear.info(new ItemStack(net.minecraft.world.item.Items.DIAMOND_PICKAXE)) == null, "Vanilla items are not gear");
    ok(test, Gear.toolMultiplier(stack("moonsteel_pickaxe"), zombie) == (Gear.night(level, zombie.blockPosition()) ? Gear.MOON_TOOL : 1f), "Moonsteel tools hit harder only at night");
    ok(test, Gear.toolMultiplier(stack("sunstone_pickaxe"), zombie) == 1, "Sunstone tools have no damage multiplier (they burn instead)");
    LivingEntity sunny = EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    LivingEntity skeleton = EntityType.SKELETON.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    sunny.setItemSlot(EquipmentSlot.HEAD, stack("sunstone_helmet"));
    sunny.setItemSlot(EquipmentSlot.CHEST, stack("sunstone_chestplate"));
    sunny.setItemSlot(EquipmentSlot.LEGS, stack("sunstone_leggings"));
    ok(test, !Gear.sunWard(sunny, skeleton) && !skeleton.isOnFire(), "Three sunstone pieces do not burn an attacker");
    sunny.setItemSlot(EquipmentSlot.FEET, stack("sunstone_boots"));
    ok(test, Gear.sunWard(sunny, skeleton) && skeleton.isOnFire(), "The full sunstone set burns an undead attacker");
    ok(test, !Gear.sunWard(sunny, cow) && !cow.isOnFire(), "The full sunstone set leaves a cow alone");
    // a worn full set is a full set; the bloodline sets are not counted
    zombie.setItemSlot(EquipmentSlot.HEAD, stack("boneplate_helmet"));
    zombie.setItemSlot(EquipmentSlot.CHEST, stack("boneplate_chestplate"));
    zombie.setItemSlot(EquipmentSlot.LEGS, stack("boneplate_leggings"));
    ok(test, !Gear.full(zombie, "boneplate") && Gear.pieces(zombie, "boneplate") == 3, "Three pieces are not a full set");
    zombie.setItemSlot(EquipmentSlot.FEET, stack("boneplate_boots"));
    ok(test, Gear.full(zombie, "boneplate"), "Four pieces are a full set");
    LivingEntity attacker = EntityType.SKELETON.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    ok(test, Math.abs(Gear.wardMultiplier(zombie, attacker) - (1 - Gear.BONE_WARD)) < 1e-6f, "Boneplate takes 15% off undead attacks");
    ok(test, Gear.wardMultiplier(zombie, cow) == 1, "Boneplate does nothing against a cow");
    // the craft layer (docs/GEAR.md section 6)
    var enx = lang("en_us");
    var ptx = lang("pt_br");
    for (String id : GearExtras.PLAIN) {
      ok(test, has("assets/noctis/items/" + id + ".json") && has("assets/noctis/textures/item/" + id + ".png"), "Assets of " + id);
      ok(test, enx.has("item.noctis." + id) && ptx.has("item.noctis." + id), "Both languages name " + id);
      ok(test, BuiltInRegistries.ITEM.containsKey(Identifier.fromNamespaceAndPath("noctis", id)), id + " is registered");
      ok(test, has("data/noctis/recipe/gear/" + id + ".json"), "Recipe of " + id);
    }
    var effects = new HashSet<String>();
    for (var t : GearExtras.TONICS) {
      ItemStack tonic = stack(t.id());
      var consumable = tonic.get(DataComponents.CONSUMABLE);
      ok(test, consumable != null, t.id() + " can be drunk");
      ok(test, consumable != null && consumable.onConsumeEffects().size() == 1, t.id() + " has exactly one consume effect");
      ok(test, tonic.getMaxStackSize() == 16, t.id() + " stacks to 16");
      ok(test, effects.add(t.effect()), t.id() + " has an effect no other tonic has");
      ok(test, t.seconds() >= 5 && t.seconds() <= 300 && t.amplifier() <= 1, t.id() + " is inside the safe range");
      asset(test, enx, ptx, t.id(), "tonic");
      ok(test, has("data/noctis/recipe/gear/" + t.id() + ".json"), "Recipe of " + t.id());
    }
    for (var sh : GearExtras.SHEARS) {
      ItemStack shears = stack(sh.id());
      ok(test, shears.getMaxDamage() == sh.durability(), sh.id() + " durability");
      ok(test, shears.is(net.minecraft.world.item.Items.SHEARS.asItem()) || shears.getItem() instanceof net.minecraft.world.item.ShearsItem, sh.id() + " is a pair of shears");
      asset(test, enx, ptx, sh.id(), "shears");
      ok(test, has("data/noctis/recipe/gear/" + sh.id() + ".json"), "Recipe of " + sh.id());
    }
    ok(test, GearExtras.SHEARS[1].durability() > GearExtras.SHEARS[0].durability(), "Moonsilver shears outlast silver shears");
    for (var c : GearExtras.CUBES) {
      var key = Identifier.fromNamespaceAndPath("noctis", c.id());
      ok(test, BuiltInRegistries.BLOCK.containsKey(key) && BuiltInRegistries.ITEM.containsKey(key), c.id() + " is a registered block with an item");
      for (String f : new String[] {"assets/noctis/blockstates/", "assets/noctis/models/block/", "data/noctis/loot_table/blocks/"})
        ok(test, has(f + c.id() + ".json"), f + c.id());
      ok(test, has("assets/noctis/textures/block/" + c.id() + ".png"), "Texture of " + c.id());
      ok(test, enx.has("block.noctis." + c.id()) && ptx.has("block.noctis." + c.id()), "Both languages name " + c.id());
      ok(test, has("data/noctis/recipe/gear/" + c.id() + ".json"), "Recipe of " + c.id());
      var state = BuiltInRegistries.BLOCK.getValue(key).defaultBlockState();
      ok(test, state.requiresCorrectToolForDrops() == c.tool(), c.id() + " tool requirement matches the table");
    }
    System.out.println("NOCTIS GEAR " + checks + " checks passed");
  }

  /** Item definition, model, texture and both names of one item. */
  private static void asset(GameTestHelper test, com.google.gson.JsonObject en, com.google.gson.JsonObject pt, String id, String kind) {
    ok(test, has("assets/noctis/items/" + id + ".json"), "Item definition of " + id);
    ok(test, has("assets/noctis/models/item/" + id + ".json"), "Item model of " + id);
    ok(test, has("assets/noctis/textures/item/" + id + ".png"), "Item texture of " + id);
    String key = "item.noctis." + id;
    ok(test, en.has(key) && pt.has(key), "Both languages name " + id);
    ok(test, !en.get(key).getAsString().isBlank() && !pt.get(key).getAsString().isBlank(), "Names are not blank: " + id);
  }
}
