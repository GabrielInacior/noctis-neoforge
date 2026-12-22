package br.noctis;

import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * Settings in config/noctis-common.toml. Structure rarity works like Minecraft's: a spacing in
 * chunks per structure, scaled here, and a chance that a chosen spot really generates.
 */
final class Config {
  static final ModConfigSpec.Builder B = new ModConfigSpec.Builder();

  static final ModConfigSpec.DoubleValue SPACING =
      B.comment(
              "Multiplies the distance between Noctis structures. 1.0 is the default rarity (about as rare as",
              "vanilla temples and villages together), 2.0 puts them twice as far apart (about four times rarer),",
              "0.5 packs them closer. Only affects chunks generated after the change.")
          .defineInRange("structureSpacing", 1.0, 0.25, 8.0);

  static final ModConfigSpec.DoubleValue CHANCE =
      B.comment(
              "Chance, from 0 to 1, that a spot chosen for a Noctis structure really generates. Lower it for",
              "emptier worlds without changing how far apart the structures that do appear are.")
          .defineInRange("structureChance", 1.0, 0.0, 1.0);

  static final ModConfigSpec.BooleanValue WORLD_BRAIN =
      B.comment(
              "The world brain (docs/FACTION_AI.md): a server-side record of faction settlements, territories,",
              "relations and what each player owes each faction. Set false to switch it off completely.")
          .define("worldBrain", true);

  static final ModConfigSpec.BooleanValue TOWNSFOLK =
      B.comment(
              "The people of the towns (docs/POPULATION.md): townsfolk, keepers for trades without one and extra guards,",
              "made while a player is near a settlement and never saved. Needs worldBrain.")
          .define("townsfolk", true);

  static final ModConfigSpec.BooleanValue RAIDS =
      B.comment(
              "Staged faction raids on a player's home (docs/FACTION_AI.md 4.9): scouts, a long warning, a march, three",
              "waves and an aftermath. Needs worldBrain. Set false to stop all raids and recall the ones under way.")
          .define("raids", true);

  static final ModConfigSpec.DoubleValue RAID_SCALE =
      B.comment("Multiplies the number of raiders in every wave (0.25 to 3.0). 1.0 is the designed strength.")
          .defineInRange("raidScale", 1.0, 0.25, 3.0);

  static final ModConfigSpec.DoubleValue RAID_COOLDOWN =
      B.comment(
              "Multiplies the pause between two raids on the same player: two in-game days between any two raids and three",
              "between two raids of the same faction at 1.0.")
          .defineInRange("raidCooldownScale", 1.0, 0.5, 8.0);

  static final ModConfigSpec.IntValue RAID_RANGE =
      B.comment("Farthest a faction will march on a home, in blocks from its nearest settlement.")
          .defineInRange("raidRange", 800, 200, 960);

  static final ModConfigSpec.IntValue RAID_LEVEL =
      B.comment("Blood Level a player needs before a faction will really march on them (earlier they only hang war banners).")
          .defineInRange("raidMinLevel", 18, 1, 100);

  static final ModConfigSpec.BooleanValue TOWN_RAIDS =
      B.comment(
              "Wars may send armies against towns (docs/FACTION_AI.md section 15): an ultimatum, a muster, a march and an",
              "assault with lasting consequences. Set false and no settlement is ever attacked.")
          .define("townRaids", true);

  static final ModConfigSpec.DoubleValue RAID_FREQUENCY =
      B.comment("How often raids happen, on towns and on homes: 0 turns them off, 0.5 halves them, 2.0 doubles them.")
          .defineInRange("raidFrequency", 1.0, 0.0, 3.0);

  static final ModConfigSpec.IntValue TOWN_RAID_MAX =
      B.comment("Most attacks on towns under way in the whole world at once.").defineInRange("townRaidMaxActive", 2, 1, 6);

  static final ModConfigSpec.IntValue TOWN_RAID_GRACE =
      B.comment("In-game days at the start of a world in which no town is attacked.").defineInRange("townRaidGraceDays", 12, 0, 200);

  static final ModConfigSpec.IntValue TOWN_RAID_COOLDOWN =
      B.comment("In-game days a town is left alone after an attack on it ends.").defineInRange("townRaidCooldownDays", 90, 1, 400);

  static final ModConfigSpec.DoubleValue TOWN_RAID_WARNING =
      B.comment("In-game days between the ultimatum and the muster of the host.").defineInRange("townRaidWarningDays", 1.5, 0.25, 7.0);

  static final ModConfigSpec.BooleanValue RAID_GRIEFING =
      B.comment(
              "Let raiders of a home raid break and burn blocks (still subject to mobGriefing and to claim mods). Off by default:",
              "a raid never damages a player's build.")
          .define("raidGriefing", false);

  static final ModConfigSpec.BooleanValue NEMESIS =
      B.comment(
              "The Nemesis system (docs/NEMESIS.md): named individuals of the nine factions who rise through a rank chart,",
              "lead raids, remember the player and are replaced when they fall. Set false to stop the engine and the raid hook.")
          .define("nemesis", true);

  static final ModConfigSpec.BooleanValue PLACE_NAMES =
      B.comment(
              "Proper names for every structure (docs/PLACE_NAMES.md): villages, castles, camps, dungeons and ruins get a name that is",
              "kept for the life of the world, and quests, dialogue and rumours use it. Set false to go back to type names only.")
          .define("placeNames", true);

  static final ModConfigSpec.BooleanValue PLACE_TITLES =
      B.comment("Show the name of a place as a title when a player first comes to it. Needs placeNames. Set false for silent discovery.")
          .define("placeTitles", true);

  static final ModConfigSpec.DoubleValue NEMESIS_SPEED =
      B.comment("Multiplies the experience a Nemesis earns, so ranks change slower (0.25) or faster (4.0). 1.0 is the designed pace.")
          .defineInRange("nemesisPromotionSpeed", 1.0, 0.25, 4.0);

  static final ModConfigSpec.IntValue NEMESIS_MAX =
      B.comment(
              "Most Nemeses (living and remembered dead) one faction keeps. The chart has 21 seats, so this is never",
              "below 22; the oldest dead or exiled are forgotten first.")
          .defineInRange("nemesisMaxPerFaction", 24, 22, 64);

  static final ModConfigSpec.BooleanValue QUESTS =
      B.comment(
              "The quest engine (docs/DIALOGUE.md): offers, objectives, decisions with ripples, the conscience axis and the rewards of",
              "quests. Set false to stop every quest hook and tick (the saved quests stay as they are).")
          .define("quests", true);

  static final ModConfigSpec.DoubleValue QUEST_XP =
      B.comment("Scales the daily limit on the Blood XP quests can pay (20 percent of the level at 1.0). 0.25 to 4.0.")
          .defineInRange("questXpCap", 1.0, 0.25, 4.0);

  static final ModConfigSpec.BooleanValue MENU_MUSIC =
      B.comment("Play the Noctis theme on the title screen instead of the Minecraft menu music.").define("menuMusic", true);

  static final ModConfigSpec.BooleanValue TITLE_SCENE =
      B.comment(
              "The Noctis title screen (docs/TITLE.md): the blood moon over the castle and the Noctis logo, also blurred behind the",
              "menus opened from it. Set false for the Minecraft panorama and logo. Client side.")
          .define("titleScene", true);

  static final ModConfigSpec.BooleanValue MIGHT_AURA =
      B.comment("Power aura: a few soft particles around a bound player from the second Power Level tier (docs/MIGHT.md). Client side; at most 15 particles a second (tier 1: 2.5, tier 2: 3.3, tiers 3 and 4: 10, tier 5: 15 plus a glow every two seconds).")
          .define("mightAura", true);

  static final ModConfigSpec.BooleanValue MIGHT_HUD =
      B.comment("A small Power Level readout under the hearts and the level-up flash. Client side.")
          .define("mightHud", true);

  static final ModConfigSpec.BooleanValue COMPACT_HEALTH =
      B.comment("Above twenty health, draw one row of hearts with the number beside it instead of stacking rows. Client side.")
          .define("compactHealth", true);

  static final ModConfigSpec.BooleanValue MIGHT_THREAT =
      B.comment("A word under the crosshair telling how a creature compares with you (weaker, even, stronger, far stronger). The server skips the scan of the creature in sight when its copy of this switch is off.")
          .define("mightThreat", true);
  static final ModConfigSpec.BooleanValue SPELL_SHAKE =
      B.comment(
              "Screen shake and a field-of-view kick when a big spell lands (client side only, docs/POWERS.md).",
              "Set false for none at all.")
          .define("spellShake", true);

  static final ModConfigSpec.DoubleValue SPELL_SHAKE_SCALE =
      B.comment("How strong the spell shake is, from 0 (none) to 1.5. 1.0 is the designed strength.")
          .defineInRange("spellShakeScale", 1.0, 0.0, 1.5);

  static final ModConfigSpec.BooleanValue SPELL_PVP =
      B.comment(
              "Whether spells may hurt other players (docs/POWERS.md 1.1). Off by default: spells never hurt another player.",
              "When true, a spell hurts a player only if both players are flagged duellists (Spellcraft.duel) and vanilla PvP allows it.")
          .define("spellPvp", false);

  static final ModConfigSpec.DoubleValue OVERWORLD_SPAWNS =
      B.comment(
              "Share of the Overworld spawn attempts the Noctis monsters keep, from 0 (none) to 1 (the designed rate).",
              "They follow the vanilla light rules there in any case (docs/BALANCE.md).")
          .defineInRange("overworldSpawnScale", 1.0, 0.0, 1.0);

  static final ModConfigSpec.BooleanValue GENTLE_START =
      B.comment(
              "Hold the stronger Noctis monsters back in a young world near its spawn point. The full roster returns with whichever",
              "comes first: gentleStartDays of world time, 2000 blocks from spawn, or a nearby player at Blood Level 18.")
          .define("gentleStart", true);

  static final ModConfigSpec.DoubleValue GENTLE_DAYS =
      B.comment("In-game days until the gentle start is over everywhere.").defineInRange("gentleStartDays", 12.0, 0.0, 200.0);

  static final ModConfigSpec.DoubleValue LOOT_COINS =
      B.comment("Scales the money found in chests (docs/TRADE.md). 0 puts none there.").defineInRange("chestCoinScale", 1.0, 0.0, 4.0);

  static final ModConfigSpec.BooleanValue VANILLA_COINS =
      B.comment("Whether vanilla chests may hold silver coins.").define("vanillaChestCoins", true);

  static final ModConfigSpec.DoubleValue PURSES =
      B.comment("Scales the purses that humanoid enemies drop. 0 turns them off.").defineInRange("enemyPurseScale", 1.0, 0.0, 4.0);

  static final ModConfigSpec SPEC = B.build();

  static double lootScale() {
    try {
      return LOOT_COINS.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1;
    }
  }

  static boolean vanillaCoins() {
    try {
      return VANILLA_COINS.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static double purseScale() {
    try {
      return PURSES.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1;
    }
  }

  static double overworldSpawnScale() {
    try {
      return OVERWORLD_SPAWNS.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static boolean gentleStart() {
    try {
      return GENTLE_START.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static double gentleStartDays() {
    try {
      return GENTLE_DAYS.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 12.0;
    }
  }

  /** Test seam for the GameTest: a non-null value replaces the config. */
  static volatile Boolean spellPvpTest;

  static boolean spellPvp() {
    if (spellPvpTest != null) return spellPvpTest;
    try {
      return SPELL_PVP.get();
    } catch (IllegalStateException | NullPointerException e) {
      return false;
    }
  }

  static double spellShake() {
    try {
      return SPELL_SHAKE.get() ? SPELL_SHAKE_SCALE.get() : 0;
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static double spacing() {
    try {
      return SPACING.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static boolean placeNames() {
    try {
      return PLACE_NAMES.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static boolean placeTitles() {
    try {
      return PLACE_TITLES.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static boolean townsfolk() {
    try {
      return TOWNSFOLK.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static boolean brain() {
    try {
      return WORLD_BRAIN.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static double chance() {
    try {
      return CHANCE.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static boolean townRaids() {
    try {
      return TOWN_RAIDS.get() && WORLD_BRAIN.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static double raidFrequency() {
    try {
      return RAID_FREQUENCY.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static int townRaidMaxActive() {
    try {
      return TOWN_RAID_MAX.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 2;
    }
  }

  static int townRaidGraceDays() {
    try {
      return TOWN_RAID_GRACE.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 12;
    }
  }

  static int townRaidCooldownDays() {
    try {
      return TOWN_RAID_COOLDOWN.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 90;
    }
  }

  static double townRaidWarningDays() {
    try {
      return TOWN_RAID_WARNING.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.5;
    }
  }

  static boolean raidGriefing() {
    try {
      return RAID_GRIEFING.get();
    } catch (IllegalStateException | NullPointerException e) {
      return false;
    }
  }

  static boolean raids() {
    try {
      return RAIDS.get() && RAID_FREQUENCY.get() > 0 && WORLD_BRAIN.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static double raidScale() {
    try {
      return RAID_SCALE.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static double raidCooldown() {
    try {
      return RAID_COOLDOWN.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static int raidRange() {
    try {
      return RAID_RANGE.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 800;
    }
  }

  static int raidLevel() {
    try {
      return RAID_LEVEL.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 18;
    }
  }

  static boolean nemesis() {
    try {
      return NEMESIS.get() && WORLD_BRAIN.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static double nemesisSpeed() {
    try {
      return NEMESIS_SPEED.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static int nemesisMax() {
    try {
      return NEMESIS_MAX.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 24;
    }
  }

  static boolean quests() {
    try {
      return QUESTS.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static double questXp() {
    try {
      return QUEST_XP.get();
    } catch (IllegalStateException | NullPointerException e) {
      return 1.0;
    }
  }

  static boolean titleScene() {
    try {
      return TITLE_SCENE.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static boolean mightAura() {
    try {
      return MIGHT_AURA.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static boolean mightHud() {
    try {
      return MIGHT_HUD.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static boolean compactHealth() {
    try {
      return COMPACT_HEALTH.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }

  static boolean mightThreat() {
    try {
      return MIGHT_THREAT.get();
    } catch (IllegalStateException | NullPointerException e) {
      return true;
    }
  }
}
