package br.noctis;

import static br.noctis.Noctis.*;

import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.EntityTypeTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;

/** The polish pass: enchantments, runes and the Runeforge, accessories, brews, data integration. */
final class PolishTest {
  static Identifier id(String path) {
    return Identifier.fromNamespaceAndPath("noctis", path);
  }

  static void run(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var access = level.registryAccess();

    // ---- data: every registry entry the JSON promised loaded (a bad file would have failed the server)
    var enchants = access.lookupOrThrow(Registries.ENCHANTMENT);
    for (String e : Enchants.SCHOOL.keySet()) test.assertTrue(enchants.get(ResourceKey.create(Registries.ENCHANTMENT, id(e))).isPresent(), "Enchantment " + e);
    test.assertTrue(Enchants.SCHOOL.size() == 19, "Nineteen enchantments");
    for (String adv : new String[] {"road_level_8", "road_level_100", "anvil", "radiant", "amulet", "regalia", "cure", "elder_brew", "set_sanguine", "w_draught", "h_decoction", "oath", "gehena"})
      test.assertTrue(level.getServer().getAdvancements().get(id(adv)) != null, "Advancement " + adv);
    var trades = access.lookupOrThrow(Registries.VILLAGER_TRADE);
    for (String t : new String[] {"farmer/2/garlic_emerald", "cleric/2/emerald_rosewater", "weaponsmith/5/emerald_enchanted_silver_brand", "librarian/3/emerald_and_book_noctis_book", "cartographer/3/emerald_and_compass_dungeon_map", "wandering_trader/emerald_blank_rune"})
      test.assertTrue(trades.get(ResourceKey.create(Registries.VILLAGER_TRADE, id(t))).isPresent(), "Trade " + t);
    for (String t : new String[] {"tier1_rich", "tier2_vault", "tier3_vanilla", "tier4_rich"})
      test.assertTrue(level.getServer().reloadableRegistries().getLootTable(ResourceKey.create(Registries.LOOT_TABLE, id("injects/" + t))) != net.minecraft.world.level.storage.loot.LootTable.EMPTY, "Loot " + t);

    // ---- vanilla tags: Noctis gear takes Protection, Mending, Unbreaking, Sharpness
    var chest = Foundry.item("eternal_vesper_chestplate").getDefaultInstance();
    var blade = Foundry.item("eternal_vesper_blade").getDefaultInstance();
    test.assertTrue(chest.is(ItemTags.CHEST_ARMOR) && Foundry.item("dawn_boots").getDefaultInstance().is(ItemTags.FOOT_ARMOR), "Armour tags");
    test.assertTrue(blade.is(ItemTags.SWORDS), "Sword tag");
    java.util.function.Function<String, net.minecraft.core.Holder<Enchantment>> ench = n -> enchants.getOrThrow(ResourceKey.create(Registries.ENCHANTMENT, Identifier.parse(n)));
    test.assertTrue(ench.apply("minecraft:protection").value().isSupportedItem(chest), "Protection on Noctis armour");
    test.assertTrue(ench.apply("minecraft:mending").value().isSupportedItem(chest) && ench.apply("minecraft:mending").value().isSupportedItem(blade), "Mending on Noctis gear");
    test.assertTrue(ench.apply("minecraft:sharpness").value().isSupportedItem(blade) && ench.apply("noctis:silver_bane").value().isSupportedItem(blade), "Blade enchantments");
    test.assertTrue(ench.apply("noctis:veil").value().isSupportedItem(chest) && !ench.apply("noctis:veil").value().isSupportedItem(blade), "Armour-only enchantment");
    var pistol = Foundry.item("flintlock_pistol").getDefaultInstance();
    test.assertTrue(pistol.isEnchantable() && ench.apply("noctis:quickdraw").value().isSupportedItem(pistol) && ench.apply("noctis:hunters_mark").value().isSupportedItem(pistol), "Guns take enchantments");
    test.assertTrue(!Enchantment.areCompatible(ench.apply("noctis:silver_bane"), ench.apply("minecraft:sharpness")), "Silver Bane excludes Sharpness");
    test.assertTrue(!Enchantment.areCompatible(ench.apply("noctis:hearthfire"), ench.apply("minecraft:fire_protection")), "Hearthfire excludes Fire Protection");
    test.assertTrue(!Enchantment.areCompatible(ench.apply("noctis:quickdraw"), ench.apply("minecraft:quick_charge")), "Quickdraw excludes Quick Charge");
    var ghoul = BuiltInRegistries.ENTITY_TYPE.get(id("ghoul"));
    test.assertTrue(ghoul.isPresent() && ghoul.get().value().builtInRegistryHolder().is(EntityTypeTags.UNDEAD), "Noctis undead are undead");

    // ---- enchanted stacks read back
    var sword = blade.copy();
    sword.enchant(ench.apply("noctis:silver_bane"), 3);
    test.assertTrue(Enchants.level(sword, "silver_bane") == 3 && Enchants.level(sword, "moonlit") == 0, "Enchantment level lookup");

    // ---- runes: quality, sockets, the Runeforge
    var cracked = Runes.stack(Runes.VENOM, Runes.CRACKED);
    test.assertTrue(Runes.rune(cracked) == Runes.VENOM && Runes.quality(cracked) == Runes.CRACKED && Runes.quality(Runes.stack(Runes.VENOM, Runes.PLAIN)) == Runes.PLAIN, "Rune quality");
    test.assertTrue(Runes.ALL.length == 33 && Runes.IDS[Runes.SHADE].equals("shade"), "Thirty-three runes");
    for (String rune : Runes.IDS) test.assertTrue(Runes.rune(Foundry.item("rune_" + rune).getDefaultInstance()) >= 0, "Rune item " + rune);
    int savedPath = get(p, "path"), savedLevel = get(p, "blevel");
    put(p, "path", 1);
    put(p, "blevel", 100);
    var forge = new Forge.RuneMenu(1, p.getInventory(), ContainerLevelAccess.NULL);
    var gear = Foundry.item("eternal_vesper_blade").getDefaultInstance();
    forge.box.setItem(Forge.GEAR, gear);
    // socket: a rune goes in, nothing else changes
    forge.box.setItem(1, Runes.stack(Runes.FANG, Runes.FLAWLESS));
    test.assertTrue(forge.plan(Forge.BTN_SOCKET).ok() && forge.clickMenuButton(p, Forge.BTN_SOCKET), "Socket a rune");
    test.assertTrue(Runes.runes(forge.gear()).equals(List.of(Runes.entry(Runes.FANG, Runes.FLAWLESS))) && forge.box.getItem(1).isEmpty(), "Socketed rune keeps its quality");
    // the same rune twice is refused
    forge.box.setItem(1, Runes.stack(Runes.FANG, Runes.CRACKED));
    test.assertTrue(!forge.plan(Forge.BTN_SOCKET).ok() && !forge.clickMenuButton(p, Forge.BTN_SOCKET) && Runes.runes(forge.gear()).size() == 1, "One rune of each kind per item");
    // a clan rune only into its own pact's gear
    forge.box.setItem(1, Runes.stack(Runes.HEX, Runes.PLAIN));
    var other = Foundry.item("eternal_dawn_blade").getDefaultInstance();
    forge.box.setItem(Forge.GEAR, other);
    test.assertTrue(!forge.plan(Forge.BTN_SOCKET).ok() && Runes.runes(forge.gear()).isEmpty(), "A clan rune refuses foreign gear");
    forge.box.setItem(Forge.GEAR, forge.gear().isEmpty() ? gear : gear);
    // extract and replace need an Ichor and give the rune back at the same quality
    forge.box.setItem(1, ItemStack.EMPTY);
    test.assertTrue(!forge.plan(Forge.BTN_EXTRACT).ok(), "Extract needs Ichor");
    forge.box.setItem(Forge.CATALYST, new ItemStack(Foundry.item("ichor"), 2));
    int before = p.getInventory().countItem(Runes.stack(Runes.FANG, Runes.FLAWLESS).getItem());
    test.assertTrue(forge.clickMenuButton(p, Forge.BTN_EXTRACT), "Extract a rune");
    test.assertTrue(Runes.runes(forge.gear()).isEmpty() && forge.box.getItem(Forge.CATALYST).getCount() == 1 && p.getInventory().countItem(Runes.stack(Runes.FANG, Runes.FLAWLESS).getItem()) == before + 1, "Extract returns the rune and costs one Ichor");
    // merge: three cracked make one plain for free; three plain make a flawless for an Ichor
    for (int i = 1; i <= 3; i++) forge.box.setItem(i, Runes.stack(Runes.GALE, Runes.CRACKED));
    test.assertTrue(forge.clickMenuButton(p, Forge.BTN_MERGE), "Merge cracked runes");
    var merged = forge.box.getItem(1);
    test.assertTrue(Runes.rune(merged) == Runes.GALE && Runes.quality(merged) == Runes.PLAIN && forge.box.getItem(2).isEmpty() && forge.box.getItem(3).isEmpty(), "Cracked merges to Plain");
    for (int i = 1; i <= 3; i++) forge.box.setItem(i, Runes.stack(Runes.GALE, Runes.PLAIN));
    forge.box.setItem(Forge.CATALYST, ItemStack.EMPTY);
    test.assertTrue(!forge.plan(Forge.BTN_MERGE).ok(), "Merging Plain runes needs Ichor");
    forge.box.setItem(Forge.CATALYST, new ItemStack(Foundry.item("ichor")));
    test.assertTrue(forge.clickMenuButton(p, Forge.BTN_MERGE) && Runes.quality(forge.box.getItem(1)) == Runes.FLAWLESS && forge.box.getItem(Forge.CATALYST).isEmpty(), "Plain merges to Flawless");
    for (int i = 1; i <= 3; i++) forge.box.setItem(i, Runes.stack(Runes.GALE, Runes.RADIANT));
    test.assertTrue(!forge.plan(Forge.BTN_MERGE).ok(), "Radiant is the top quality");
    forge.box.setItem(1, Runes.stack(Runes.GALE, Runes.FLAWLESS));
    forge.box.setItem(2, Runes.stack(Runes.GALE, Runes.PLAIN));
    test.assertTrue(!forge.plan(Forge.BTN_MERGE).ok(), "Merging needs three of one quality");
    // quality scales the numbers: Radiant doubles, Cracked halves
    test.assertTrue(Runes.scale(Runes.entry(Runes.VITAE, Runes.RADIANT)) == 2 && Runes.scale(Runes.entry(Runes.VITAE, Runes.CRACKED)) == .5, "Quality scale");

    // ---- Sanguine Anvil: Blood Level gates, costs, exclusive sets
    var anvil = new Forge.AnvilMenu(2, p.getInventory(), ContainerLevelAccess.NULL);
    anvil.box.setItem(0, Foundry.item("eternal_vesper_blade").getDefaultInstance());
    anvil.box.setItem(1, new ItemStack(Foundry.item("blood_vial"), 8));
    anvil.box.setItem(2, new ItemStack(Foundry.item("ichor"), 4));
    var offers = anvil.offers();
    test.assertTrue(!offers.isEmpty() && offers.stream().allMatch(o -> o.holder().unwrapKey().get().identifier().getNamespace().equals("noctis")), "Anvil offers Noctis enchantments");
    test.assertTrue(offers.stream().anyMatch(o -> o.holder().is(id("silver_bane"))) && offers.stream().noneMatch(o -> o.holder().is(id("veil"))), "Anvil offers only what fits");
    int silver = 0;
    for (int i = 0; i < offers.size(); i++) if (offers.get(i).holder().is(id("silver_bane"))) silver = i;
    Polish.survival = true;
    anvil.page.set(silver / Forge.AnvilMenu.PER_PAGE);
    int row = silver % Forge.AnvilMenu.PER_PAGE;
    put(p, "blevel", 1);
    test.assertTrue(anvil.refusal(offers.get(silver)) != null && !anvil.clickMenuButton(p, row), "Blood Level gates the anvil");
    put(p, "blevel", 100);
    test.assertTrue(anvil.refusal(offers.get(silver)) == null && anvil.clickMenuButton(p, row), "Anvil writes the enchantment");
    test.assertTrue(Enchants.level(anvil.box.getItem(0), "silver_bane") == 1 && anvil.box.getItem(1).getCount() == 6 && anvil.box.getItem(2).getCount() == 3, "Anvil costs 2 vials and 1 Ichor at level I");
    var after = anvil.offers();
    test.assertTrue(after.stream().noneMatch(o -> o.holder().is(id("gravebound"))), "Exclusive sets close the offer");
    var next = after.stream().filter(o -> o.holder().is(id("silver_bane"))).findFirst().orElseThrow();
    test.assertTrue(next.level() == 2 && next.bloodLevel() == 18 && next.vials() == 4, "Silver Bane II costs more and opens at level 18");

    // ---- accessories: slots, levels, pacts, sets, detaching
    for (int i = 0; i < 9; i++) data(p).remove("acc" + i);
    test.assertTrue(Accessories.NEW.size() == 32 && Accessories.SETS.size() == 4, "Accessory table");
    for (var piece : Accessories.NEW) test.assertTrue(Foundry.items.containsKey(piece.id()) && Exclusive.EXTRA.containsKey(piece.id()), "Accessory item " + piece.id());
    put(p, "blevel", 1);
    var signet = new ItemStack(Foundry.item("sanguine_signet"));
    test.assertTrue(!Accessories.attune(p, signet) && Accessories.worn(p).isEmpty(), "Accessories need their Blood Level");
    put(p, "blevel", 100);
    test.assertTrue(Accessories.attune(p, signet) && Accessories.worn(p).equals(List.of("sanguine_signet")), "Attune a ring");
    test.assertTrue(Math.abs(Accessories.stat(p, "lifesteal") - .03) < 1e-6, "Ring stat");
    put(p, "path", 2);
    test.assertTrue(!Accessories.attune(p, new ItemStack(Foundry.item("sunburst_pin"))) && Accessories.refusal(p, Accessories.BY_ID.get("sunburst_pin")) != null, "Hunter gear is refused by a werewolf");
    put(p, "path", 1);
    var amulets = new String[] {"sanguine_signet", "crimson_cincture", "bloodrose_clasp", "vein_charm"};
    for (int i = 1; i < 4; i++) test.assertTrue(Accessories.attune(p, new ItemStack(Foundry.item(amulets[i]))), "Attune " + amulets[i]);
    test.assertTrue(Math.abs(Accessories.stat(p, "lifesteal") - .06) < 1e-6 && Accessories.stat(p, "lowHpLifesteal") == 1, "Sanguine set bonus at four pieces");
    test.assertTrue(Accessories.capacity(p) >= 10 && Accessories.energyGain(p) > 1.09f, "Capacity and gain from accessories");
    // a third ring does not exist: the second ring slot takes a second ring, then the oldest is returned
    var fang = new ItemStack(Foundry.item("fang_pendant"));
    test.assertTrue(Accessories.attune(p, fang) && Trinkets.wears(p, "fang_pendant"), "Old amulets still work");
    // detach through the menu without destroying
    var menu = new Accessories.AccMenu(3, p.getInventory());
    int ringSlot = -1;
    for (int i = 0; i < 9; i++) if (menu.acc.getItem(i).is(Foundry.item("sanguine_signet"))) ringSlot = i;
    test.assertTrue(ringSlot >= 0, "The menu shows what is worn");
    var taken = menu.acc.removeItem(ringSlot, 1);
    test.assertTrue(taken.is(Foundry.item("sanguine_signet")) && !Accessories.worn(p).contains("sanguine_signet"), "Detaching returns the very item");
    for (int i = 0; i < 9; i++) data(p).remove("acc" + i);

    // ---- brews: afflictions, cures, the ladder
    put(p, "path", 1);
    p.setHealth(5);
    Brews.afflict(p, Brews.SILVER_POISON, 200, 0);
    test.assertTrue(p.hasEffect(Brews.SILVER_POISON), "Silver Poison lands on a vampire");
    Brews.afflict(p, Brews.BLOOD_FEVER, 200, 0);
    test.assertTrue(p.hasEffect(Brews.BLOOD_FEVER), "Blood Fever");
    p.removeEffect(Brews.SILVER_POISON);
    p.removeEffect(Brews.BLOOD_FEVER);
    test.assertTrue(Brews.CURES.get("antivenom_vial").contains(Brews.SILVER_POISON) && Brews.CURES.get("feverfew_tincture").contains(Brews.MOON_MADNESS) && Brews.CURES.get("rosewater_vial").contains(Brews.GARLIC_BURN), "Every affliction has a cure");
    test.assertTrue(Brews.GATE.get("royal_vintage") == 55 && Brews.GATE.get("vintage_noble") == 8 && Brews.GATE.get("vintage_sire") == 40, "Alchemy ladder");
    test.assertTrue(Brews.POTION.size() >= 12 && Brews.POTION.containsKey("strong_moonfury") && Brews.POTION.containsKey("long_bane"), "Brewing variants registered");
    for (var r : Alchemy.RECIPES) if (r.result().equals("royal_vintage")) test.assertTrue(r.station() == Alchemy.Station.HEMOMANCY, "Royal Vintage is brewed in Hemomancy");

    // ---- energy from gear: accessories, armour sets, runes
    int geLine = get(p, "line"), gePower = get(p, "power");
    for (int i = 0; i < 9; i++) data(p).remove("acc" + i);
    put(p, "path", 1);
    put(p, "line", 1);
    put(p, "blevel", 100);
    test.assertTrue(GearEnergy.energyRegen(p) == 0f && GearEnergy.energyOnHit(p) == 0f, "No gear, no energy");
    test.assertTrue(Accessories.attune(p, new ItemStack(Foundry.item("cinder_charm"))), "Attune a regenerating charm");
    test.assertTrue(Math.abs(GearEnergy.energyRegen(p) - 5f / 60f) < 1e-4f, "Charm regenerates 5 energy a minute");
    test.assertTrue(Accessories.attune(p, new ItemStack(Foundry.item("sanguine_signet"))) && Math.abs(GearEnergy.energyOnHit(p) - .4f) < 1e-4f, "Signet gives energy per hit");
    for (int i = 0; i < 9; i++) data(p).remove("acc" + i);
    var geSlots = new net.minecraft.world.entity.EquipmentSlot[] {net.minecraft.world.entity.EquipmentSlot.HEAD, net.minecraft.world.entity.EquipmentSlot.CHEST, net.minecraft.world.entity.EquipmentSlot.LEGS, net.minecraft.world.entity.EquipmentSlot.FEET};
    var gePieces = new String[] {"helmet", "chestplate", "leggings", "boots"};
    for (int i = 0; i < 4; i++) p.setItemSlot(geSlots[i], Foundry.item("eternal_vesper_" + gePieces[i]).getDefaultInstance());
    test.assertTrue(Math.abs(GearEnergy.energyRegen(p) - 8.8f / 60f) < 1e-3f, "Four Eternal pieces trickle 8.8 energy a minute");
    test.assertTrue(Math.abs(GearEnergy.energyOnHit(p) - 1.7f) < 1e-3f, "The Vesper full set gives energy per hit, scaled by tier");
    p.setItemSlot(geSlots[3], ItemStack.EMPTY);
    test.assertTrue(Math.abs(GearEnergy.energyOnHit(p)) < 1e-3f, "Three pieces make no set");
    for (int i = 0; i < 4; i++) p.setItemSlot(geSlots[i], ItemStack.EMPTY);
    var geBlade = Foundry.item("eternal_vesper_blade").getDefaultInstance();
    Runes.set(geBlade, List.of(Runes.entry(Runes.VITAE, Runes.RADIANT)));
    p.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, geBlade);
    test.assertTrue(Math.abs(GearEnergy.energyRegen(p) - 4f / 60f) < 1e-4f, "A Radiant Vitae rune trickles double");
    put(p, "power", 0);
    GearEnergy.kill(p);
    test.assertTrue(get(p, "power") >= 1, "A Vitae rune gives energy per kill");
    p.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, ItemStack.EMPTY);
    put(p, "path", 0);
    test.assertTrue(GearEnergy.energyRegen(p) == 0f, "No pact, no gear energy");
    put(p, "line", geLine);
    put(p, "power", gePower);

    Polish.survival = false;
    put(p, "path", savedPath);
    put(p, "blevel", savedLevel);
    for (int i = 0; i < 9; i++) data(p).remove("acc" + i);
  }
}
