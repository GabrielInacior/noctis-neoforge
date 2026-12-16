package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

/**
 * What creatures leave behind. Every hostile creature drops a material with a use in the
 * mod's progression: amulets (Trinkets), alchemy, rites, contracts and the Gehena gear chain.
 */
final class Spoils {
  /** Materials and their display names. Art is written by tools/spoils.py. */
  static final String[][] MATERIALS = {
    {"vampire_fang", "Vampire Fang"}, {"beast_pelt", "Beast Pelt"}, {"grave_dust", "Grave Dust"},
    {"ectoplasm", "Ectoplasm"}, {"rime_heart", "Rime Heart"}, {"cursed_bone", "Cursed Bone"},
    {"ember_core", "Ember Core"}, {"zealot_sigil", "Zealot's Sigil"}
  };

  /** creature id -> material, chance in percent, extra drops "item:chance". */
  static final Map<String, String[]> TABLE = new HashMap<>();

  static {
    t("feral_vampire", "vampire_fang:45", "blood_vial:35");
    t("vampire_bat", "vampire_fang:15", "blood_vial:20");
    t("wild_werewolf", "beast_pelt:50", "moonsteel:20");
    t("ghoul", "grave_dust:55", "cursed_bone:15");
    t("plague_zombie", "grave_dust:45", "nightshade_seeds:10");
    t("bloated_corpse", "grave_dust:70", "blood_vial:20");
    t("grave_knight", "cursed_bone:45", "blank_rune:12", "bloodstone:20");
    t("crypt_archer", "cursed_bone:40", "silver_shot:30");
    t("wailing_spirit", "ectoplasm:55");
    t("zealot_hunter", "zealot_sigil:45", "silver_shot:40", "sunstone:20");
    t("wendigo", "rime_heart:40", "beast_pelt:25");
    // Gehena: house gems for Gehenite and Exalted gear, plus the creature's material.
    t("thorn_stalker", "royal_garnet:35", "beast_pelt:30", "hemolite:15");
    t("mourner", "ectoplasm:50", "royal_garnet:25");
    t("blood_leech", "blood_vial:60", "hemolite:30");
    t("ivory_ghoul", "veil_silver:35", "cursed_bone:40");
    t("glass_wraith", "ectoplasm:45", "veil_silver:30", "umbral_quartz:15");
    t("cinder_imp", "ember_core:45", "cinder_opal:30");
    t("spire_gargoyle", "ember_core:30", "umbral_quartz:25", "eclipse_shard:8");
    t("frost_wight", "rime_heart:40", "veil_silver:30");
    t("ash_revenant", "ember_core:35", "cinder_opal:35", "eclipse_shard:6");
    t("dune_flagellant", "zealot_sigil:40", "cinder_opal:30");
    // Second roster. Gehena creatures pay in house gems, the Overworld variants in rarer versions of the family drops.
    t("briar_hound", "royal_garnet:30", "beast_pelt:35", "hemolite:15");
    t("rose_widow", "royal_garnet:35", "vampire_fang:25", "blood_vial:30");
    t("willow_wretch", "ectoplasm:40", "royal_garnet:30", "nightshade_seeds:20");
    t("tear_moth", "ectoplasm:35", "royal_garnet:15");
    t("drowned_sailor", "cursed_bone:40", "blood_vial:35", "hemolite:25");
    t("gore_manta", "blood_vial:50", "hemolite:30");
    t("ossuary_brute", "cursed_bone:70", "veil_silver:30", "bloodstone:15");
    t("bone_chorister", "cursed_bone:50", "veil_silver:35", "ectoplasm:30");
    t("shard_dancer", "veil_silver:40", "umbral_quartz:20");
    t("glass_heron", "veil_silver:35", "umbral_quartz:15", "ectoplasm:20");
    t("ember_toad", "ember_core:50", "cinder_opal:30");
    t("fen_wisp", "ember_core:40", "cinder_opal:25", "ectoplasm:20");
    t("obsidian_sentinel", "umbral_quartz:40", "cinder_opal:35", "eclipse_shard:10");
    t("spire_harpy", "umbral_quartz:25", "ember_core:30", "eclipse_shard:6");
    t("rime_wraith", "rime_heart:45", "ectoplasm:35", "veil_silver:25");
    t("winter_hound", "rime_heart:30", "beast_pelt:50");
    t("ice_ghoul", "rime_heart:35", "grave_dust:40", "veil_silver:25");
    t("frozen_knight", "rime_heart:40", "cursed_bone:40", "veil_silver:30", "eclipse_shard:6");
    t("salt_husk", "grave_dust:45", "cinder_opal:30", "zealot_sigil:20");
    t("crystal_scorpion", "umbral_quartz:30", "cinder_opal:30", "eclipse_shard:5");
    t("dune_scarab", "zealot_sigil:30", "cinder_opal:35", "ember_core:25");
    t("censer_monk", "zealot_sigil:50", "sunstone:20", "cinder_opal:30");
    t("charnel_crow", "cursed_bone:30", "vampire_fang:15", "grave_dust:25");
    t("pit_butcher", "cursed_bone:55", "blood_vial:35", "bloodstone:25", "hemolite:15");
    t("gore_crawler", "blood_vial:45", "hemolite:30");
    t("sinew_flayer", "blood_vial:40", "vampire_fang:30", "hemolite:30");
    t("vein_spinner", "blood_vial:45", "hemolite:35");
    t("clot_golem", "blood_vial:60", "bloodstone:30", "hemolite:30", "eclipse_shard:5");
    t("lantern_angler", "ectoplasm:40", "veil_silver:30", "umbral_quartz:25");
    t("echo_wretch", "ectoplasm:30", "beast_pelt:25", "veil_silver:35", "umbral_quartz:20");
    t("feral_scout", "vampire_fang:35", "blood_vial:25");
    t("feral_brute", "vampire_fang:55", "blood_vial:40", "bloodstone:15");
    t("vampire_matriarch", "vampire_fang:80", "blood_vial:60", "bloodstone:35", "blank_rune:20");
    t("young_werewolf", "beast_pelt:40");
    t("scarred_werewolf", "beast_pelt:60", "moonsteel:30");
    t("packlord_werewolf", "beast_pelt:90", "moonsteel:50", "blank_rune:20");
    t("gravedigger", "grave_dust:55", "cursed_bone:25", "nightshade_seeds:20");
    t("swamp_ghoul", "grave_dust:50", "nightshade_seeds:20", "blood_vial:15");
    t("plague_doctor", "grave_dust:50", "blank_rune:25", "nightshade_seeds:30");
    t("plague_hulk", "grave_dust:75", "blood_vial:25", "cursed_bone:25");
    t("zealot_marksman", "zealot_sigil:45", "silver_shot:55");
    t("zealot_pyrebearer", "zealot_sigil:55", "ember_core:35", "sunstone:25");
    t("crypt_arbalist", "cursed_bone:45", "silver_shot:35");
    t("pyre_archer", "cursed_bone:40", "ember_core:30", "silver_shot:25");
    t("grave_champion", "cursed_bone:60", "bloodstone:35", "blank_rune:20", "moonsteel:20");
    t("grave_herald", "cursed_bone:50", "blank_rune:30", "ectoplasm:30");
    // The Limiar: its own materials (spirit pearls, spirit quartz, mirror silver) plus a few vanilla trinkets.
    t("mirror_double", "mirror_silver:55", "spirit_pearl:8", "ectoplasm:30", "amethyst_shard:25");
    t("ferryman", "spirit_pearl:30", "ectoplasm:45", "cursed_bone:20", "ender_pearl:6");
    t("mist_weaver", "spirit_quartz:45", "ectoplasm:35", "silverbloom:20");
    t("lantern_moth", "ectoplasm:20", "glowstone_dust:45", "silverbloom:10");
    t("silver_stag", "spirit_pearl:100", "silverbloom:60", "spirit_quartz:35");
  }

  static void t(String creature, String... drops) {
    TABLE.put(creature, drops);
  }

  static void init() {
    for (var m : MATERIALS) Foundry.items.put(m[0], ITEMS.registerSimpleItem(m[0], p -> p));
    NeoForge.EVENT_BUS.addListener(Spoils::vanilla);
  }

  static void drop(ServerLevel l, LivingEntity dead, String creature, boolean byPlayer) {
    var table = TABLE.get(creature);
    if (table == null) return;
    var r = l.getRandom();
    for (String d : table) {
      String[] k = d.split(":");
      int chance = Integer.parseInt(k[1]) + (byPlayer ? 0 : -15);
      if (r.nextInt(100) < chance) dead.spawnAtLocation(l, new ItemStack(drop(k[0]), k[0].equals("silver_shot") ? 2 + r.nextInt(4) : 1));
    }
  }

  /** A drop by id: a Noctis item, or else a vanilla one (glowstone dust, amethyst shard, ender pearl). */
  static net.minecraft.world.item.Item drop(String id) {
    if (Foundry.items.containsKey(id)) return Foundry.item(id);
    var item = net.minecraft.core.registries.BuiltInRegistries.ITEM.getValue(net.minecraft.resources.Identifier.withDefaultNamespace(id));
    return item == net.minecraft.world.item.Items.AIR ? Foundry.item("ectoplasm") : item;
  }

  /** Vanilla undead and spirits feed the same economy when a bound player kills them. */
  static void vanilla(LivingDropsEvent e) {
    var dead = e.getEntity();
    if (!(dead.level() instanceof ServerLevel l) || !(e.getSource().getEntity() instanceof Player p) || get(p, "path") == 0) return;
    var type = dead.getType();
    String item = null;
    int chance = 0;
    if (type == EntityType.ZOMBIE || type == EntityType.HUSK || type == EntityType.DROWNED || type == EntityType.ZOMBIE_VILLAGER) {
      item = "grave_dust";
      chance = 12;
    } else if (type == EntityType.SKELETON || type == EntityType.STRAY || type == EntityType.BOGGED || type == EntityType.WITHER_SKELETON) {
      item = "cursed_bone";
      chance = type == EntityType.WITHER_SKELETON ? 40 : 10;
    } else if (type == EntityType.PHANTOM || type == EntityType.VEX) {
      item = "ectoplasm";
      chance = 35;
    } else if (type == EntityType.BLAZE || type == EntityType.MAGMA_CUBE) {
      item = "ember_core";
      chance = 15;
    } else if (type == EntityType.WITCH || type == EntityType.EVOKER) {
      item = "blank_rune";
      chance = 25;
    }
    if (item != null && l.getRandom().nextInt(100) < chance)
      e.getDrops().add(new ItemEntity(l, dead.getX(), dead.getY(), dead.getZ(), new ItemStack(Foundry.item(item))));
  }
}
