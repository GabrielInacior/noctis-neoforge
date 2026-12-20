package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.*;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.equipment.*;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.registries.*;

final class Foundry {
  static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks("noctis");
  /** Armour sets in bloodline order (index = Bloodline line); the fifth werewolf line, bjorn, comes last. */
  static final String[] SETS = {
    "vesper", "strigoi", "lilin", "draugr", "frost", "moonhowl", "bloodmaw", "thornhide",
    "dawn", "gunwarden", "arcanum", "nightblade", "bjorn"
  };
  static final String[] METALS = {"bloodstone", "moonsteel", "sunstone"};
  static final String[] TIERS = {"initiate_", "", "ascendant_", "exalted_", "eternal_"};

  /**
   * Armour points per tier as helmet, chestplate, leggings, boots. Iron and diamond keep their vanilla
   * values; the three tiers above netherite (20) climb to 24, 28 and 32, so each smithing step is
   * felt. Toughness rises 0, 2, 3, 4.5, 6.
   */
  static final int[][] DEFENSE = {{2, 6, 5, 2}, {3, 8, 6, 3}, {4, 9, 7, 4}, {5, 10, 8, 5}, {5, 12, 9, 6}};
  static final float[] TOUGHNESS = {0f, 2f, 3f, 4.5f, 6f};
  static final String[] MATERIALS = {"gehenite_ingot", "eclipse_shard", "primordial_core", "trial_writ", "tessera_vesper", "tessera_strigoi", "tessera_lilin", "tessera_draugr", "cellar_key", "verdant_seal", "unpaid_writ", "heirloom_vesper", "heirloom_strigoi", "heirloom_lilin", "heirloom_draugr", "tessera_frost", "tessera_moonhowl", "tessera_bloodmaw", "tessera_thornhide", "tessera_bjorn", "heirloom_frost", "heirloom_moonhowl", "heirloom_bloodmaw", "heirloom_thornhide", "heirloom_bjorn", "tessera_dawn", "tessera_gunwarden", "tessera_arcanum", "tessera_nightblade", "heirloom_dawn", "heirloom_gunwarden", "heirloom_arcanum", "heirloom_nightblade"};
  static final Map<String, DeferredItem<? extends Item>> items = new LinkedHashMap<>();

  static void register(IEventBus bus) {
    for (String id :
        new String[] {
          "bloodstone_ore",
          "moonsteel_ore",
          "sunstone_ore",
          "blood_press",
          "pact_altar",
          "gloom_bricks",
          "frost_tiles",
          "amber_masonry",
          "runeforge"
        }) {
      var block =
          BLOCKS.registerSimpleBlock(
              id,
              p ->
                  p.strength(3f, 6f)
                      .requiresCorrectToolForDrops()
                      .lightLevel(s -> id.endsWith("altar") ? 10 : id.equals("runeforge") ? 7 : id.endsWith("_ore") ? 4 : 0));
      items.put(id, ITEMS.registerSimpleBlockItem(id, block));
    }
    BLOCKS.register(bus);
    Sovereigns.init();
    for (int f = 1; f <= 3; f++) {
      String id = Sovereigns.TROPHIES[f];
      items.put(id, ITEMS.registerSimpleItem(id, p -> p));
    }
    for (String id : METALS) items.put(id, ITEMS.registerSimpleItem(id, p -> p));
    items.put("blood_vial", ITEMS.registerItem("blood_vial", p -> new Vial(p.stacksTo(16))));
    items.put("ichor", ITEMS.registerSimpleItem("ichor", p -> p));
    for (String id : NemesisBody.TROPHIES) items.put(id, ITEMS.registerSimpleItem(id, p -> p.stacksTo(16)));
    items.put(
        "silver_brand",
        ITEMS.registerSimpleItem("silver_brand", p -> p.sword(ToolMaterial.IRON, 3.5f, -2.4f)));
    for (String id : MATERIALS) items.put(id, ITEMS.registerSimpleItem(id, p -> id.startsWith("tessera_") ? p.stacksTo(1).rarity(Rarity.RARE) : p));
    for (String clan : SETS)
      for (int tier = 0; tier < TIERS.length; tier++) {
        String set = TIERS[tier] + clan;
        int rank = tier;
        var base =
            tier == 0
                ? ArmorMaterials.IRON
                : tier == 1 ? ArmorMaterials.DIAMOND : ArmorMaterials.NETHERITE;
        var defense = new java.util.EnumMap<ArmorType, Integer>(base.defense());
        defense.put(ArmorType.HELMET, DEFENSE[tier][0]);
        defense.put(ArmorType.CHESTPLATE, DEFENSE[tier][1]);
        defense.put(ArmorType.LEGGINGS, DEFENSE[tier][2]);
        defense.put(ArmorType.BOOTS, DEFENSE[tier][3]);
        var material =
            new ArmorMaterial(
                16 + 12 * tier,
                defense,
                17 + 2 * tier,
                base.equipSound(),
                TOUGHNESS[tier],
                tier * .04f,
                base.repairIngredient(),
                ResourceKey.create(
                    EquipmentAssets.ROOT_ID, Identifier.fromNamespaceAndPath("noctis", set)));
        int sockets = tier < 2 ? 1 : tier < 4 ? 2 : 3;
        for (var type :
            List.of(ArmorType.HELMET, ArmorType.CHESTPLATE, ArmorType.LEGGINGS, ArmorType.BOOTS)) {
          String id = set + "_" + type.getName();
          items.put(
              id,
              ITEMS.registerSimpleItem(
                  id, p -> (rank >= 3 ? p.fireResistant() : p).humanoidArmor(material, type)));
          Runes.SOCKETS.put(id, sockets);
        }
        String id = set + "_blade";
        items.put(
            id,
            ITEMS.registerSimpleItem(
                id,
                p ->
                    (rank >= 3 ? p.fireResistant() : p)
                        .sword(
                            rank == 0
                                ? ToolMaterial.IRON
                                : rank == 1 ? ToolMaterial.DIAMOND : ToolMaterial.NETHERITE,
                            3f + rank * .5f + (rank > 2 ? rank - 2 : 0),
                            -2.4f)));
        Runes.SOCKETS.put(id, sockets);
      }
    NeoForge.EVENT_BUS.addListener(Foundry::rite);
    NeoForge.EVENT_BUS.addListener(Foundry::silver);
  }

  static Item item(String id) {
    return items.get(id).get();
  }

  static void reward(ServerPlayer p, Item item) {
    var stack = new ItemStack(item);
    if (!p.addItem(stack)) p.drop(stack, false);
  }

  static void consume(ServerPlayer p, ItemStack stack) {
    if (!p.isCreative()) stack.shrink(1);
  }

  static class Vial extends Item {
    Vial(Properties p) {
      super(p);
    }

    public InteractionResult use(Level l, Player player, InteractionHand hand) {
      if (player instanceof ServerPlayer p) {
        if (get(p, "path") != 1) {
          say(p, T.tr("§7Only vampires drink blood. A powered Blood Press can refine it."));
          return InteractionResult.FAIL;
        }
        if (get(p, "power") >= cap(p)) return InteractionResult.FAIL;
        gain(p, 25);
        consume(p, p.getItemInHand(hand));
        if (!p.isCreative()) reward(p, Items.GLASS_BOTTLE);
      }
      return InteractionResult.SUCCESS;
    }
  }

  static void rite(PlayerInteractEvent.RightClickBlock e) {
    var pos = e.getPos();
    var l = e.getLevel();
    var held = e.getItemStack();
    var block = l.getBlockState(pos).getBlock().asItem();
    if (block != item("blood_press") && block != item("pact_altar")) return;
    if (e.getEntity().isShiftKeyDown() || e.getHand() != InteractionHand.MAIN_HAND) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    if (block == item("blood_press")) {
      if (!l.hasNeighborSignal(pos) || !held.is(item("blood_vial"))) {
        say(p, T.tr("§7Supply a redstone signal, then insert a Blood Vial."));
        return;
      }
      consume(p, held);
      reward(p, item("ichor"));
      put(p, "alchemy", 1);
      if (!p.isCreative()) reward(p, Items.GLASS_BOTTLE);
    } else {
      if (held.is(Items.ENDER_EYE)) {
        if (get(p, "path") == 0) {
          say(p, T.tr("§7Bind a pact first."));
          return;
        }
        if (l.dimension() == Gehena.KEY) {
          int house = Gehena.gem(Gehena.house(p.level(), pos));
          if (!p.getOffhandItem().is(item(Gehena.ORES[house]))) {
            say(p, T.tr("§7Carry the local gem in your offhand: %s", item(Gehena.ORES[house]).getDefaultInstance().getHoverName()));
            return;
          }
          if (Sovereigns.summon(p, pos, house + 1) != null) {
            consume(p, held);
            consume(p, p.getOffhandItem());
          }
          return;
        }
        for (int f = 1; f <= 3; f++)
          if (p.getOffhandItem().is(item(METALS[f - 1]))) {
            if (Sovereigns.summon(p, pos, f) != null) {
              consume(p, held);
              consume(p, p.getOffhandItem());
            }
            return;
          }
        say(p, T.tr("§7Hold Bloodstone, Moonsteel or Sunstone in your offhand."));
        return;
      }
      if (!held.is(item("ichor")) || get(p, "path") == 0) {
        say(p, T.tr("§7Offer Ichor after binding a pact. Put a clan mineral in your offhand to earn favor."));
        return;
      }
      if (active(p, "rite")) {
        say(p, T.tr("§7The altar needs 60 seconds between offerings."));
        return;
      }
      int clan = 0;
      var off = p.getOffhandItem();
      for (int i = 0; i < 3; i++) if (off.is(item(METALS[i]))) clan = i + 1;
      consume(p, held);
      data(p).putLong("rite", now(p) + 1200);
      if (clan == 0) {
        gain(p, 60);
        buff(p, net.minecraft.world.effect.MobEffects.REGENERATION, 200, 1);
        say(p, T.tr("§dRite of Renewal • +60 energy"));
      } else {
        consume(p, off);
        put(p, "rep" + clan, Math.min(120, get(p, "rep" + clan) + 15));
        say(p, T.tr("§6Rite of Accord • %s +15", T.tr(Clans.NAMES[clan])));
      }
      Ledger.fx(p, 3);
    }
    p.level()
        .sendParticles(
            ParticleTypes.ENCHANT,
            pos.getX() + .5,
            pos.getY() + 1,
            pos.getZ() + .5,
            60,
            .6,
            .75,
            .6,
            .3);
  }

  static void silver(net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent e) {
    if (!(e.getSource().getDirectEntity() instanceof LivingEntity attacker)
        || !attacker.getMainHandItem().is(item("silver_brand"))) return;
    int f =
        e.getEntity() instanceof ServerPlayer target
            ? get(target, "path")
            : Clans.faction(e.getEntity());
    if (f == 1 || f == 2) {
      e.setAmount(e.getAmount() * (f == 1 ? 1.5f : 1.8f));
      buff(e.getEntity(), net.minecraft.world.effect.MobEffects.WEAKNESS, 60, 0);
    }
  }

  /** Only a vampire set's own helmet (any tier) keeps the sun off; any other headgear merely slows the burn. */
  static boolean vampireHelm(Player p) {
    var head = p.getItemBySlot(EquipmentSlot.HEAD);
    if (head.isEmpty()) return false;
    for (int line = 0; line < 4; line++)
      for (String tier : TIERS) if (head.is(item(tier + SETS[line] + "_helmet"))) return true;
    return false;
  }

  static void drops(ServerPlayer p) {
    if (p.getRandom().nextInt(5) == 0) reward(p, item("blood_vial"));
    int f = get(p, "path"), line = Bloodline.line(p);
    if (f == 0 || line < 0) return;
    for (int rank = 0; rank < TIERS.length; rank++) {
      String set = TIERS[rank] + SETS[line];
      if (p.getMainHandItem().is(item(set + "_blade"))) gain(p, 2 + rank * 2);
      if (p.getItemBySlot(EquipmentSlot.HEAD).is(item(set + "_helmet"))
          && p.getItemBySlot(EquipmentSlot.CHEST).is(item(set + "_chestplate"))
          && p.getItemBySlot(EquipmentSlot.LEGS).is(item(set + "_leggings"))
          && p.getItemBySlot(EquipmentSlot.FEET).is(item(set + "_boots")))
        buff(
            p, net.minecraft.world.effect.MobEffects.RESISTANCE, 60 + rank * 40, rank >= 2 ? 1 : 0);
    }
  }
}
