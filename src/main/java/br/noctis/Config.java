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

  static final ModConfigSpec.BooleanValue RAID_DAMAGE =
      B.comment(
              "Whether raiders may break blocks and set fires (lights, fences, crops, planks, doors, glass). Off by default: a raid",
              "fights and opens doors but leaves what you built. When on, it still obeys the mobGriefing gamerule, and every break",
              "and fire is posted as a NeoForge event that claim mods can cancel. Fire then spreads by the game's own fire rules.")
          .define("raidBlockDamage", false);

  static final ModConfigSpec SPEC = B.build();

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
  static volatile Boolean raidDamageTest;

  static boolean raidBlockDamage() {
    if (raidDamageTest != null) return raidDamageTest;
    try {
      return RAID_DAMAGE.get();
    } catch (IllegalStateException | NullPointerException e) {
      return false;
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

  static boolean raids() {
    try {
      return RAIDS.get() && WORLD_BRAIN.get();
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
