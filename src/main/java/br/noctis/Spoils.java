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
      if (r.nextInt(100) < chance) dead.spawnAtLocation(l, new ItemStack(Foundry.item(k[0]), k[0].equals("silver_shot") ? 2 + r.nextInt(4) : 1));
    }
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
