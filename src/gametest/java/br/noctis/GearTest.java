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
    var item = BuiltInRegistries.ITEM.get(id.equals("emerald") || id.equals("lapis_lazuli") ? Identifier.withDefaultNamespace(id) : Identifier.fromNamespaceAndPath("noctis", id));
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
    ok(test, Gear.ARMOR.length == 15, "Fifteen armour sets: " + Gear.ARMOR.length);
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

    // the second round of sets sits inside the tier table (docs/GEAR.md section 7)
    ok(test, Gear.points(Gear.armor("lapis")) > Gear.points(Gear.armor("frostgold")) && Gear.points(Gear.armor("lapis")) < Gear.points(Gear.armor("silver")), "Lapis sits between frostgold and silver");
    ok(test, Gear.points(Gear.armor("emerald")) > Gear.points(Gear.armor("silver")) && Gear.points(Gear.armor("emerald")) < Gear.points(Gear.armor("spirit_iron")), "Emerald sits between silver and spirit iron");
    ok(test, Gear.points(Gear.armor("bloodstone")) > Gear.points(Gear.armor("sunstone")) && Gear.points(Gear.armor("bloodstone")) < Gear.points(Gear.armor("vermilion")), "Bloodstone sits between sunstone and vermilion");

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
    kit(test, enx, ptx);
    craft(test, enx, ptx);
    System.out.println("NOCTIS GEAR " + checks + " checks passed");
  }

  /** The second round (GearKit, tools/gear2.py): edges, ammunition, kits, bandages, worn pieces, pouches, the hook, refined ore, cooking, lanterns, potions. */
  private static void kit(GameTestHelper test, com.google.gson.JsonObject en, com.google.gson.JsonObject pt) {
    var level = test.getLevel();
    java.util.List<String> items = new java.util.ArrayList<>();
    for (var w : GearKit.WHETS) items.add(w.id());
    for (var a : GearKit.AMMO) items.add(a.id());
    for (var w : GearKit.WEARS) items.add(w.id());
    for (String[] p : GearKit.POUCHES) items.add(p[0]);
    java.util.Collections.addAll(items, GearKit.KITS);
    java.util.Collections.addAll(items, GearKit.BANDAGES);
    java.util.Collections.addAll(items, GearKit.TOOLS2);
    java.util.Collections.addAll(items, GearKit.REFINED);
    java.util.Collections.addAll(items, GearKit.FOOD);
    java.util.Collections.addAll(items, "bone_ring", "wolfhide_belt", "membrane_charm", "shroud_pin", "chitin_clasp");
    for (String id : items) {
      ok(test, !stack(id).isEmpty(), "Round-two item registered: " + id);
      asset(test, en, pt, id, "item");
      ok(test, has("data/noctis/recipe/gear/" + id + ".json") || id.equals("raw_beast_meat") || (id.equals("beast_jerky") && has("data/noctis/recipe/smelting/beast_jerky_from_smoking_raw_beast_meat.json")), "Recipe of " + id);
      ok(test, !en.get("item.noctis." + id).equals(pt.get("item.noctis." + id)), "Names differ between languages: " + id);
    }
    for (String id : GearKit.BLOCKS2) {
      ok(test, BuiltInRegistries.BLOCK.containsKey(Identifier.fromNamespaceAndPath("noctis", id)) && !stack(id).isEmpty(), "Block registered: " + id);
      ok(test, has("assets/noctis/blockstates/" + id + ".json") && has("data/noctis/loot_table/blocks/" + id + ".json") && has("data/noctis/recipe/gear/" + id + ".json"), "Block data of " + id);
      ok(test, en.has("block.noctis." + id) && pt.has("block.noctis." + id), "Block names in both languages: " + id);
    }
    for (var l : GearKit.LANTERNS) {
      var block = BuiltInRegistries.BLOCK.getValue(Identifier.fromNamespaceAndPath("noctis", l.id()));
      ok(test, block.defaultBlockState().getLightEmission() == l.light(), "Lantern light of " + l.id());
      ok(test, has("assets/noctis/textures/block/" + l.id() + ".png") && has("assets/noctis/models/block/" + l.id() + "_hanging.json") && has("data/noctis/recipe/gear/" + l.id() + ".json"), "Lantern assets of " + l.id());
      ok(test, en.has("block.noctis." + l.id()) && pt.has("block.noctis." + l.id()), "Lantern names in both languages: " + l.id());
    }
    // edges: deterministic start, length and end; the situation decides the size
    var iron = new ItemStack(net.minecraft.world.item.Items.IRON_SWORD);
    ok(test, GearKit.sharpenable(iron) && GearKit.sharpenable(stack("silver_axe")), "Vanilla swords and plain-gear axes take an edge");
    ok(test, !GearKit.sharpenable(stack("silver_whetstone")) && !GearKit.sharpenable(ItemStack.EMPTY), "A whetstone and an empty hand do not");
    ok(test, GearKit.edgeOf(iron, 1000) == null, "A fresh blade has no edge");
    GearKit.put(iron, "silvered", 1000, false);
    long len = GearKit.edge("silvered").seconds() * 20L;
    ok(test, "silvered".equals(GearKit.edgeOf(iron, 1000)) && "silvered".equals(GearKit.edgeOf(iron, 1000 + len - 1)) && GearKit.edgeOf(iron, 1000 + len) == null, "The edge lasts exactly " + len + " ticks");
    ok(test, GearKit.edgeLeft(iron, 1000 + len - 20) == 20 && GearKit.edgeLeft(iron, 1000 + len + 5) == 0, "Edge time left counts down to zero");
    var zombie = EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    var cow = EntityType.COW.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    ok(test, Math.abs(GearKit.edgeMultiplier("silvered", zombie) - 1.25f) < 1e-6f && GearKit.edgeMultiplier("silvered", cow) == 1, "A silvered edge bites the undead (+25%) and nothing else");
    ok(test, Math.abs(GearKit.edgeMultiplier("keen", cow) - 1.10f) < 1e-6f && Math.abs(GearKit.edgeMultiplier("searing", cow) - 1.08f) < 1e-6f, "Keen and searing edges are flat");
    ok(test, GearKit.edgeMultiplier("bloodied", cow) == 1 && GearKit.edgeMultiplier("nonsense", cow) == 1, "Bloodied is a lifesteal, not damage; unknown kinds do nothing");
    var bench = new ItemStack(net.minecraft.world.item.Items.IRON_SWORD);
    bench.setDamageValue(100);
    GearKit.put(bench, "keen", 0, true);
    ok(test, GearKit.edgeLeft(bench, 0) == GearKit.edge("keen").seconds() * 40L, "The forge bench doubles the edge");
    ok(test, bench.getDamageValue() == 100 - Math.round(bench.getMaxDamage() * GearKit.BENCH_MEND), "The forge bench mends a tenth of the blade");
    ok(test, GearKit.giver(stack("silver_whetstone")).equals("silvered") && GearKit.giver(stack("moonsteel_whetstone")).equals("moonlit") && GearKit.giver(new ItemStack(net.minecraft.world.item.Items.STICK)) == null, "Whetstones give their own edge");
    var kinds = new HashSet<String>();
    for (var w : GearKit.WHETS) {
      ok(test, GearKit.edge(w.edge()) != null && kinds.add(w.edge()), "Each whetstone has an edge no other whetstone has: " + w.id());
      ok(test, stack(w.id()).getMaxDamage() == w.durability(), w.id() + " durability");
    }
    for (var e : GearKit.EDGES) ok(test, e.percent() > 0 && e.percent() <= 25 && e.seconds() >= 60 && e.seconds() <= 300, "Edge " + e.kind() + " is inside the safe range");
    // ammunition: arrow-type, accepted by the bow and by the Hunter's Crossbow, bonus only where it says
    for (var a : GearKit.AMMO) {
      var s = stack(a.id());
      ok(test, s.getItem() instanceof net.minecraft.world.item.ArrowItem && s.is(net.minecraft.tags.ItemTags.ARROWS), a.id() + " is an arrow-type item in the arrows tag");
      var bow = (net.minecraft.world.item.ProjectileWeaponItem) net.minecraft.world.item.Items.BOW;
      ok(test, bow.getAllSupportedProjectiles().test(s), "A bow accepts " + a.id());
      ok(test, a.percent() > 0 && a.percent() <= 40, a.id() + " bonus inside the safe range");
    }
    var hc = stack("hunters_crossbow");
    ok(test, hc.getItem() instanceof net.minecraft.world.item.ProjectileWeaponItem w && w.getAllSupportedProjectiles().test(stack("silver_bolt")) && w.getAllSupportedProjectiles().test(stack("silver_arrow")), "The Hunter's Crossbow accepts silver bolts and arrows");
    ok(test, Math.abs(GearKit.ammoMultiplier(stack("silver_arrow"), zombie) - 1.30f) < 1e-6f && GearKit.ammoMultiplier(stack("silver_arrow"), cow) == 1, "Silver arrows: +30% on the undead only");
    ok(test, Math.abs(GearKit.ammoMultiplier(stack("silver_bolt"), zombie) - 1.40f) < 1e-6f, "Silver bolts: +40% on the undead");
    ok(test, Math.abs(GearKit.ammoMultiplier(stack("sunstone_arrow"), cow) - 1.10f) < 1e-6f && GearKit.ammoMultiplier(new ItemStack(net.minecraft.world.item.Items.ARROW), zombie) == 1, "Sunstone arrows +10%; a plain arrow is unchanged");
    // bandages
    for (String id : GearKit.BANDAGES) {
      var c = stack(id).get(DataComponents.CONSUMABLE);
      ok(test, c != null && c.onConsumeEffects().size() == 2 && stack(id).getMaxStackSize() == 16, id + " heals over time and cures");
    }
    // worn pieces
    ok(test, stack("travelling_cloak").get(DataComponents.EQUIPPABLE).slot() == EquipmentSlot.CHEST && stack("wraith_mantle").get(DataComponents.EQUIPPABLE).slot() == EquipmentSlot.CHEST, "Cloaks are worn on the chest");
    ok(test, stack("miners_headlamp").get(DataComponents.EQUIPPABLE).slot() == EquipmentSlot.HEAD, "The headlamp is worn on the head");
    ok(test, stack("travelling_cloak").is(net.minecraft.tags.ItemTags.FREEZE_IMMUNE_WEARABLES), "The travelling cloak keeps the cold off");
    for (var w : GearKit.WEARS) {
      ok(test, has("assets/noctis/equipment/" + w.id() + ".json") && has("assets/noctis/textures/entity/equipment/humanoid/" + w.id() + ".png"), "Worn layer of " + w.id());
      ok(test, stack(w.id()).isValidRepairItem(stack(w.repair())), w.id() + " is repaired with " + w.repair());
    }
    // pouches: a quiver takes arrows only, a satchel anything
    var quiver = (GearKit.Pouch) stack("batskin_quiver").getItem();
    var satchel = (GearKit.Pouch) stack("hide_satchel").getItem();
    var herbs = (GearKit.Pouch) stack("herb_pouch").getItem();
    ok(test, quiver.accepts(new ItemStack(net.minecraft.world.item.Items.ARROW)) && quiver.accepts(stack("silver_arrow")) && !quiver.accepts(new ItemStack(net.minecraft.world.item.Items.COBBLESTONE)), "A quiver takes arrows and nothing else");
    ok(test, satchel.accepts(new ItemStack(net.minecraft.world.item.Items.COBBLESTONE)), "A satchel takes anything a bundle takes");
    ok(test, herbs.accepts(stack("garlic")) && herbs.accepts(new ItemStack(net.minecraft.world.item.Items.DANDELION)) && !herbs.accepts(new ItemStack(net.minecraft.world.item.Items.IRON_INGOT)), "A herb pouch takes herbs only");
    // the hook: a pull along the line, faster when farther, capped
    var from = new net.minecraft.world.phys.Vec3(0, 64, 0);
    var near = GearKit.pull(from, new net.minecraft.world.phys.Vec3(0, 64, 10));
    var far = GearKit.pull(from, new net.minecraft.world.phys.Vec3(0, 64, 200));
    ok(test, near.z > 0 && Math.abs(near.x) < 1e-9 && near.horizontalDistance() < far.horizontalDistance(), "The hook pulls toward the anchor, harder when it is farther");
    ok(test, far.horizontalDistance() <= GearKit.HOOK_SPEED + 1e-6, "The hook never exceeds its top speed");
    ok(test, GearKit.pull(from, from).equals(net.minecraft.world.phys.Vec3.ZERO), "No anchor, no pull");
    // refined ore: 1 raw + 1 dust makes a lump, and a lump melts to two ingots
    for (String metal : new String[] {"silver", "spirit_iron", "frostgold", "moonsteel"}) {
      String ingot = metal.equals("moonsteel") ? "moonsteel" : metal + "_ingot";
      ok(test, has("data/noctis/recipe/smelting/" + ingot + "_from_smelting_purified_" + metal + ".json") && has("data/noctis/recipe/smelting/" + ingot + "_from_blasting_purified_" + metal + ".json"), "A purified " + metal + " lump melts down");
      var recipe = recipeJson("data/noctis/recipe/smelting/" + ingot + "_from_smelting_purified_" + metal + ".json");
      ok(test, recipe.getAsJsonObject("result").get("count").getAsInt() == 2, "A purified lump melts to two ingots: " + metal);
    }
    ok(test, stack("root_stew").getItem().getDefaultInstance().get(DataComponents.USE_REMAINDER) != null, "The stew leaves the bowl");
    // potions from the brewing stand
    var brewing = level.potionBrewing();
    for (var b : GearKit.BREWS) {
      var potion = GearKit.POTION.get(b.id());
      ok(test, potion != null && potion.isBound(), "Potion registered: " + b.id());
      var base = b.id().equals("holy_water") ? net.minecraft.world.item.alchemy.Potions.WATER : net.minecraft.world.item.alchemy.Potions.AWKWARD;
      var input = net.minecraft.world.item.alchemy.PotionContents.createItemStack(net.minecraft.world.item.Items.POTION, base);
      ok(test, brewing.hasMix(input, stack(b.ingredient())), b.id() + " brews from " + b.ingredient());
      var out = brewing.mix(stack(b.ingredient()), input);
      var contents = out.get(DataComponents.POTION_CONTENTS);
      ok(test, contents != null && contents.is(potion), b.id() + " brews into itself");
      for (String form : new String[] {"potion", "splash_potion", "lingering_potion", "tipped_arrow"})
        ok(test, en.has("item.minecraft." + form + ".effect." + b.id()) && pt.has("item.minecraft." + form + ".effect." + b.id()), "Potion name " + form + " " + b.id() + " in both languages");
      ok(test, b.seconds() > 0 && b.seconds() <= 480 && (b.longSeconds() == 0 || b.longSeconds() > b.seconds()), b.id() + " time inside the range");
      if (b.longSeconds() > 0) ok(test, brewing.hasMix(net.minecraft.world.item.alchemy.PotionContents.createItemStack(net.minecraft.world.item.Items.POTION, potion), new ItemStack(net.minecraft.world.item.Items.REDSTONE)), b.id() + " extends with redstone");
    }
    for (var e : GearKit.EFFECT.entrySet()) {
      String id = e.getKey().equals("holy_water") ? "hallowed" : e.getKey();
      ok(test, e.getValue().isBound() && en.has("effect.noctis." + id) && pt.has("effect.noctis." + id), "Effect registered and named: " + id);
      ok(test, has("assets/noctis/textures/mob_effect/" + id + ".png"), "Effect icon of " + id);
    }
  }

  private static com.google.gson.JsonObject recipeJson(String path) {
    try (var in = GearTest.class.getClassLoader().getResourceAsStream(path)) {
      return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }

  /** The third round (GearCraft, tools/gear3.py): waterskin, Moon Farglass, boss trophies, trim patterns and templates, cape textures. */
  private static void craft(GameTestHelper test, com.google.gson.JsonObject en, com.google.gson.JsonObject pt) {
    var level = test.getLevel();
    // the waterskin: three swallows kept in the damage, never breaks, full at the start
    var skin = stack("waterskin");
    ok(test, !skin.isEmpty() && skin.getMaxDamage() == GearCraft.SIPS && GearCraft.sipsLeft(skin) == GearCraft.SIPS, "A new waterskin holds " + GearCraft.SIPS + " swallows");
    skin.setDamageValue(1);
    ok(test, GearCraft.sipsLeft(skin) == GearCraft.SIPS - 1, "A swallow is one point of damage");
    skin.setDamageValue(GearCraft.SIPS);
    ok(test, GearCraft.sipsLeft(skin) == 0 && !skin.isEmpty(), "An empty skin is still an item");
    ok(test, skin.getItem().getUseAnimation(skin) == net.minecraft.world.item.ItemUseAnimation.DRINK && skin.getItem().getUseDuration(skin, null) == GearCraft.SIP_TICKS, "A swallow is a drink of " + GearCraft.SIP_TICKS + " ticks");
    var drinker = EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    drinker.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.HUNGER, 600));
    drinker.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NAUSEA, 600));
    drinker.setRemainingFireTicks(100);
    GearCraft.swallow(drinker);
    ok(test, !drinker.hasEffect(net.minecraft.world.effect.MobEffects.HUNGER) && !drinker.hasEffect(net.minecraft.world.effect.MobEffects.NAUSEA) && !drinker.isOnFire(), "A swallow clears Hunger, Nausea and fire");
    var skinDef = new com.google.gson.Gson().toJson(recipeJson("assets/noctis/items/waterskin.json"));
    ok(test, skinDef.contains("minecraft:damage") && skinDef.contains("waterskin_empty") && skinDef.contains("waterskin_two") && skinDef.contains("waterskin_one"), "The waterskin picture follows the swallows left");
    // the Moon Farglass is a spyglass for arm pose and use time, with a cone of its own
    var glass = stack("moon_farglass");
    ok(test, glass.getItem() instanceof net.minecraft.world.item.SpyglassItem && glass.getItem() instanceof GearCraft.Farglass, "The Farglass is a spyglass item");
    ok(test, glass.getItem().getUseAnimation(glass) == net.minecraft.world.item.ItemUseAnimation.SPYGLASS && glass.getItem().getUseDuration(glass, null) == 1200, "The Farglass is raised like a spyglass for a minute");
    var eye = new net.minecraft.world.phys.Vec3(0, 0, 0);
    var north = new net.minecraft.world.phys.Vec3(0, 0, -1);
    ok(test, GearCraft.inCone(eye, north, new net.minecraft.world.phys.Vec3(0, 0, -30), 48, 9) && GearCraft.inCone(eye, north, new net.minecraft.world.phys.Vec3(3, 0, -30), 48, 9), "A creature ahead is in the cone");
    ok(test, !GearCraft.inCone(eye, north, new net.minecraft.world.phys.Vec3(10, 0, -30), 48, 9) && !GearCraft.inCone(eye, north, new net.minecraft.world.phys.Vec3(0, 0, 30), 48, 9) && !GearCraft.inCone(eye, north, new net.minecraft.world.phys.Vec3(0, 0, -60), 48, 9), "A creature beside, behind or too far is not");
    ok(test, GearCraft.FARGLASS_ZOOM < .1f * 3 && GearCraft.FARGLASS_ZOOM > .1f, "The Farglass zooms between a spyglass and the plain view");
    // trophies: every Dread boss kind leaves exactly one family's trophy, which is a block without an entity
    ok(test, GearCraft.TROPHIES.length == 7, "Seven trophies");
    for (int kind = 0; kind < Dread.KINDS.length; kind++) ok(test, GearCraft.trophyFor(kind) != null, "Dread kind " + kind + " leaves a trophy");
    int total = 0;
    for (var t : GearCraft.TROPHIES) total += t.kinds().split(",").length;
    ok(test, total == Dread.KINDS.length, "Each boss kind belongs to one trophy: " + total + " of " + Dread.KINDS.length);
    var base = new net.minecraft.core.BlockPos(2, 2, 2);
    for (var t : GearCraft.TROPHIES) {
      var id = Identifier.fromNamespaceAndPath("noctis", t.id());
      ok(test, BuiltInRegistries.BLOCK.containsKey(id) && !stack(t.id()).isEmpty(), "Trophy registered: " + t.id());
      for (String what : new String[] {"assets/noctis/blockstates/" + t.id() + ".json", "assets/noctis/models/block/" + t.id() + ".json", "assets/noctis/models/block/" + t.id() + "_wall.json", "assets/noctis/textures/block/" + t.id() + ".png", "assets/noctis/items/" + t.id() + ".json", "data/noctis/loot_table/blocks/" + t.id() + ".json"})
        ok(test, has(what), "Trophy file " + what);
      ok(test, en.has("block.noctis." + t.id()) && pt.has("block.noctis." + t.id()), "Trophy names in both languages: " + t.id());
      var block = BuiltInRegistries.BLOCK.getValue(id);
      ok(test, !block.defaultBlockState().hasBlockEntity(), t.id() + " has no block entity");
      var floor = block.defaultBlockState();
      var wall = floor.setValue(GearCraft.WALL, true);
      var abs = test.absolutePos(base);
      level.setBlock(abs.below(), Blocks.STONE.defaultBlockState(), 3);
      ok(test, floor.canSurvive(level, abs), t.id() + " stands on stone");
      level.setBlock(abs.below(), Blocks.AIR.defaultBlockState(), 3);
      ok(test, !floor.canSurvive(level, abs), t.id() + " does not float over air");
      level.setBlock(abs.south(), Blocks.STONE.defaultBlockState(), 3);
      ok(test, wall.canSurvive(level, abs), t.id() + " hangs on a wall behind it (north-facing, wall to the south)");
      level.setBlock(abs.south(), Blocks.AIR.defaultBlockState(), 3);
      ok(test, !wall.canSurvive(level, abs), t.id() + " does not hang on air");
      ok(test, wall.getShape(level, abs).bounds().maxY < 1 && floor.getShape(level, abs) != wall.getShape(level, abs), t.id() + " has a floor shape and a wall shape");
    }
    // trim patterns and their templates
    for (var pat : GearCraft.PATTERNS) {
      ok(test, !stack(pat.template()).isEmpty(), "Template registered: " + pat.template());
      asset(test, en, pt, pat.template(), "item");
      ok(test, has("data/noctis/trim_pattern/" + pat.id() + ".json") && has("data/noctis/recipe/gear/" + pat.template() + "_smithing_trim.json") && has("data/noctis/recipe/gear/" + pat.template() + ".json") && has("data/noctis/recipe/gear/" + pat.template() + "_duplicate.json"), "Pattern data of " + pat.id());
      ok(test, has("assets/noctis/textures/trims/entity/humanoid/" + pat.id() + ".png") && has("assets/noctis/textures/trims/entity/humanoid_leggings/" + pat.id() + ".png"), "Trim textures of " + pat.id());
      ok(test, en.has("trim_pattern.noctis." + pat.id()) && pt.has("trim_pattern.noctis." + pat.id()) && en.has("item.noctis." + pat.template() + ".new"), "Trim names of " + pat.id());
    }
    ok(test, has("assets/noctis/atlases/armor_trims.json"), "The trim atlas lists the patterns");
    // the capes of the two cloaks, and the cloak test the renderer uses
    ok(test, GearKit.isCloak("travelling_cloak") && GearKit.isCloak("wraith_mantle") && !GearKit.isCloak("silver_chestplate"), "Only the two cloaks are capes");
    for (String c : new String[] {"travelling_cloak", "wraith_mantle"}) ok(test, has("assets/noctis/textures/entity/cape/" + c + ".png") && has("assets/noctis/textures/entity/equipment/humanoid/" + c + ".png"), "Cape and shoulder layer of " + c);
    ok(test, has("assets/noctis/textures/misc/moon_lens.png"), "The Farglass lens");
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
