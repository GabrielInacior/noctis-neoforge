package br.noctis;

import static br.noctis.Noctis.*;

import java.util.List;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;

/**
 * The in-game guide. One Codex per pact, cheap to craft before choosing. The text lives here so
 * the server and the screen agree. Recipes list ingredient ids followed by the result.
 */
final class Codex {
  record Entry(String title, String icon, String text, String... recipe) {}

  record Chapter(String title, String icon, List<Entry> entries) {}

  static final String[] BOOKS = {"", "codex_vesper", "codex_frost", "codex_dawn"};
  static final String[] TITLES = {"", "Codex Sanguinis", "Codex Lupinus", "Codex Aurorae"};

  static void init() {
    for (int f = 1; f <= 3; f++) {
      int clan = f;
      Foundry.items.put(BOOKS[f], ITEMS.registerItem(BOOKS[f], p -> new Book(p.stacksTo(1), clan)));
    }
  }

  static class Book extends Item {
    final int clan;

    Book(Properties p, int clan) {
      super(p);
      this.clan = clan;
    }

    @Override
    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (level.isClientSide()) CodexScreen.open(clan);
      else if (user instanceof ServerPlayer p) Deeds.award(p, "codex");
      return InteractionResult.SUCCESS;
    }
  }

  static Entry e(String title, String icon, String text, String... recipe) {
    return new Entry(title, icon, text, recipe);
  }

  static List<Chapter> chapters(int clan) {
    String relic = new String[] {"", "calice", "presa", "medalha"}[clan];
    String metal = Foundry.METALS[clan - 1], set = Foundry.SETS[(clan - 1) * 4];
    Chapter pact =
        switch (clan) {
          case 1 ->
              new Chapter(
                  "The Vampire",
                  "calice",
                  List.of(
                      e("The Crimson Chalice", "calice", "Drink, and the sun becomes your enemy. Blood replaces hunger. You gain 2 hearts per stage, move faster in darkness and fall farther unharmed.", "minecraft:bowl", "minecraft:redstone", "minecraft:spider_eye", "noctis:calice"),
                      e("Feeding", "blood_vial", "Sneak and use an empty hand on an animal or villager. A glass bottle in your offhand fills a Blood Vial instead. A sleeping villager never remembers. A waking one talks, and witnesses raise your Exposure."),
                      e("Sunlight", "vesper_helmet", "Open sky by day burns you. A helmet, a roof, rain or your Nightwing form protect you. The Rite of the Shroud holds the sun back for five minutes."),
                      e("The Coffin", "coffin", "Rest in a Coffin to heal fully, calm your Exposure and set your return point. Alone in the world, you sleep through the day.", "minecraft:dark_oak_planks", "minecraft:dark_oak_planks", "minecraft:red_wool", "noctis:bloodstone", "noctis:coffin"),
                      e("Thralls", "blood_vial", "The Rite of Binding makes a villager yours. A Thrall never exposes you, gives 10 more Blood per bite and bleeds into a Blood Basin within 3 blocks once a minute."),
                      e("Crimson Scythe", "crimson_scythe", "Your signature weapon. Use it to Reap: a wide arc that heals you for each foe struck.", "noctis:vesper_blade", "noctis:vesper_heart", "noctis:ichor", "noctis:bloodstone", "noctis:bloodstone", "noctis:crimson_scythe")));
          case 2 ->
              new Chapter(
                  "The Werewolf",
                  "presa",
                  List.of(
                      e("The Moon Fang", "presa", "Bite down and the beast wakes. Fury comes from the kill. You gain 1 attack damage per stage, 2 armor in darkness and 2 hearts at stage III.", "minecraft:bone", "minecraft:leather", "minecraft:amethyst_shard", "noctis:presa"),
                      e("Fury", "moonsteel", "Every monster you kill feeds your Fury. You still eat. Darkness quickens you, and the Direwolf form turns Fury into raw strength."),
                      e("The Howl Stone", "howl_stone", "In darkness, spend 20 Fury at a Howl Stone to call a hunt: a pack of glowing monsters and 30 seconds of Strength and Speed. The stone rests 90 seconds.", "minecraft:stone", "minecraft:bone", "noctis:moonsteel", "noctis:howl_stone"),
                      e("Silver", "silver_brand", "The Silver Brand of the Dawn Order wounds you far more deeply than steel. Break their line before they reach you."),
                      e("Moonclaw", "moonclaw", "Your signature weapon, fast as a paw. Use it to Lunge and your next blow lands 6 harder.", "noctis:frost_blade", "noctis:fang_crown", "noctis:ichor", "noctis:moonsteel", "noctis:moonsteel", "noctis:moonclaw")));
          default ->
              new Chapter(
                  "The Hunter",
                  "medalha",
                  List.of(
                      e("The Dawn Medallion", "medalha", "Swear the oath and stay human. Focus returns with time and with every kill. You gain armor and attack speed per stage and strike clan guards 15% harder.", "minecraft:iron_ingot", "minecraft:gold_ingot", "minecraft:coal", "noctis:medalha"),
                      e("The Bounty Board", "bounty_board", "Take a contract, slay the marked monsters and return. Each pays 3 renown, 40 Focus, emeralds and Ichor. Every third contract adds a Blank Rune.", "minecraft:oak_planks", "minecraft:paper", "minecraft:iron_nugget", "noctis:bounty_board"),
                      e("Warding Lantern", "warding_lantern", "A lantern of sunstone burns the undead and rival clan guards within 8 blocks. Ring your camp with them.", "minecraft:lantern", "noctis:sunstone", "minecraft:gold_nugget", "noctis:warding_lantern"),
                      e("Silver Brand", "silver_brand", "Silver deals 1.5x damage to vampires and 1.8x to werewolves and weakens them.", "minecraft:iron_sword", "minecraft:quartz", "noctis:moonsteel", "noctis:silver_brand"),
                      e("Sunlance", "sunlance", "Your signature weapon with long reach. Use it to cast a Sunbolt that ignites and reveals.", "noctis:dawn_blade", "noctis:dawn_sigil", "noctis:ichor", "noctis:sunstone", "noctis:sunstone", "noctis:sunlance")));
        };
    return List.of(
        new Chapter(
            "First Night",
            "grimorio",
            List.of(
                e("Three Pacts", "grimorio", "A soul may hold one pact: Vampire, Werewolf or Hunter. Craft a relic and use it. The Grimoire of Pacts (K) holds your skills, R opens Quick Arts and V takes your form."),
                e("Renown", relic, "Every monster you kill is 1 renown. Every 5 renown is a skill point, up to 16. Bosses pay far more. Renown alone is not enough to grow: see The Ladder."),
                e("Elixir of Oblivion", "elixir", "Sneak and drink to erase your pact, renown and skills and choose again."))),
        pact,
        new Chapter("Bloodlines", "oath_" + Bloodline.LINES[(clan - 1) * 4].id(), lines(clan)),
        new Chapter(
            "The Ladder",
            "primordial_core",
            List.of(
                e("I • Fledgling", relic, "Bind a pact. Reach 5 renown, craft the Threshold Mirror and take a Seal at the chapel or the stone circle."),
                e("II • Awakened", "blank_rune", "20 renown and one Trial. Perform a Trial rite at a Pact Altar and slay what answers. Capacity rises to 120 and your form resists damage."),
                e("III • Ascended", "vesper_heart", "50 renown and all three Sovereigns of the Threshold. Capacity rises to 140 and your form heals you."),
                e("IV • The Nether", "cinder_heart", "Attune the Pilgrim Key in the Overworld at 5 renown, then perform the Rite of Cinders in the Nether. Vharn's Cinder Heart attunes the key."),
                e("V • The End", "void_eye", "Perform the Rite of the Void in the End. Nyx flies and wards herself behind her choir. Her Void Eye completes the key."),
                e("VI • Gehena", "pilgrim_key", "At 20 renown the attuned key opens Gehena, the realm of the dynasties. Break their rulers for Gehenite and Exalted gear."),
                e("VII • Eternal", "primordial_core", "Offer two Eclipse Shards, Gehenite and Ichor in Gehena to wake the Hollow Seraph. Its Primordial Cores forge Eternal gear."))),
        new Chapter(
            "Gear and Runes",
            "runeforge",
            List.of(
                e("Five Tiers", set + "_chestplate", "Initiate, Adept, Ascendant, Exalted and Eternal. Only your own clan's gear answers you: its blade restores energy on kills and a full set grants your clan's set bonus."),
                e("Initiate Gear", "initiate_" + set + "_chestplate", "Crafted at the table from iron and your pact's mineral: bloodstone, moonsteel or sunstone, mined in the Overworld (dark forests and swamps, mountains and taiga, plains and deserts)."),
                e("Smithing Ladder", "pact_upgrade_template", "Every later tier is a smithing-table upgrade that keeps runes and enchantments: template, the previous piece and one material. Templates are found in chests and dropped by bosses, and can be copied like netherite templates."),
                e("Adept", "pact_upgrade_template", "Pact Upgrade Template and your pact's mineral."),
                e("Ascendant", "ascendant_upgrade_template", "Ascendant Template and a Vermilion Ingot: four cinnabar from the Nether and a gold ingot."),
                e("Exalted", "exalted_upgrade_template", "Exalted Template and a Gehenite Ingot, smelted from raw gehenite deep in Gehena's abyssal slate."),
                e("Eternal", "eternal_upgrade_template", "Eternal Template and a Primordial Core of the Hollow Seraph."),
                e("The Runeforge", "runeforge", "Hold socketed gear, a rune in your offhand, and use the forge. Flint in the offhand pries the last rune loose. Sockets: 1, 1, 2, 2, 3 by tier. Signature weapons hold 3.", "minecraft:obsidian", "minecraft:obsidian", "minecraft:amethyst_block", "minecraft:smithing_table", "noctis:ichor", "noctis:runeforge"),
                e("Blank Runes", "blank_rune", "Each rune is a Blank Rune and a reagent. Set gems glow on the item. The Rite of Inscription carves one at random.", "minecraft:smooth_stone", "minecraft:amethyst_shard", "noctis:ichor", "noctis:blank_rune"),
                e("Rune Table", "rune_vitae", "Vitae: melon slice. Fang: flint, bone. Aegis: iron block. Gale: feather, sugar. Leech: Blood Vial, spider eye. Ember: blaze powder. Rime: packed ice. Thorn: cactus, berries. Umbra: ender pearl. Haste: sugar, redstone. Ward: obsidian, lapis. Fortune: emerald."))),
        new Chapter(
            "The Estate",
            "blood_basin",
            List.of(
                e("Blood Basin", "blood_basin", "Fills from any creature that dies within 4 blocks, up to 4 measures. Bottle it for Blood Vials. A comparator reads its level.", "minecraft:cauldron", "noctis:bloodstone", "minecraft:iron_ingot", "noctis:blood_basin"),
                e("Automatic Ichor", "blood_press", "Place a Blood Press beside a Basin and pulse redstone into the Basin. Each pulse presses one measure into Ichor, into a chest or hopper under the press if there is one.", "minecraft:piston", "minecraft:redstone", "minecraft:glass", "minecraft:iron_ingot", "noctis:bloodstone", "noctis:blood_press"),
                e("Bloodrose", "bloodrose_seeds", "Heart Blooms yield seeds. Bloodroses grow only in dim light. Three petals and a bottle make a Blood Vial without a victim.", "noctis:bloodrose_petal", "noctis:bloodrose_petal", "noctis:bloodrose_petal", "minecraft:glass_bottle", "noctis:blood_vial"),
                e("Pact Altar", "pact_altar", "The heart of every rite. Offer Ichor for 60 energy, or with a clan mineral in your offhand for standing.", "minecraft:obsidian", "minecraft:obsidian", "minecraft:amethyst_shard", "minecraft:gold_ingot", "noctis:ichor", "noctis:pact_altar"))),
        new Chapter("Rites", "pact_altar", rites()),
        new Chapter(clan == 1 ? "Hemomancy" : clan == 2 ? "Druidry" : "Road Alchemy", clan == 1 ? "hemomancy_table" : clan == 2 ? "druids_cauldron" : "alchemists_bench", alchemy(clan)),
        new Chapter(
            "Arts and the Web",
            "grimorio",
            List.of(
                e("The Art Library", "grimorio", "Press L. Your pact teaches twelve shared arts and your bloodline twelve more, opening as your Blood Level rises. Click an art, then one of the five wheel slots. Right-click a slot to restore its innate art."),
                e("Modifiers", "blank_rune", "Every bloodline art offers three modifiers: Potency, Expanse, Echo, Swift, Frugal, Leech, Linger, Hemorrhage, Frostbite, Searing, Venom or Shatter. Choose one in the library; change it freely."),
                e("Blood Level", "blood_vial", "Every kill feeds your Blood Level, up to 100. Tougher creatures teach more. Each level is one point for the Blood Web."),
                e("The Blood Web", "primordial_core", "Press J. Take nodes that touch what you already own. Six spokes: Vitality, Might, Precision, Arcana, Guard and Shadow, each ending in a keystone that changes how you fight."))),
        new Chapter(
            "Sacred Architecture",
            "vesper_chalice",
            List.of(
                e("Lancets", "vesper_chalice", "Set fifteen matching panes in a flat window, three across and five high. The full scene appears as the last piece clicks into place."),
                e("Rose Windows", "vesper_moon", "Nine matching panes in a square form a rose. Lay a single row or column for a continuous border. Separate scenes with stone mullions."),
                e("Choir Stalls", "vesper_pew_middle", "Face the altar when laying out the choir. Use the pew to take a seat. Sneak to stand again."))),
        new Chapter(
            "The Crimson Gate",
            "profane_obsidian",
            List.of(
                e("Profane Obsidian", "profane_obsidian", "Combine obsidian, two blood vials and either ichor or hemolite. Build an upright frame around an empty space at least 2 wide and 3 tall.", "minecraft:obsidian", "noctis:blood_vial", "noctis:blood_vial", "noctis:ichor", "noctis:profane_obsidian"),
                e("Opening the Gate", "pilgrim_key", "With the Pilgrim Key attuned by the Cinder Heart and the Void Eye, and 20 renown, use the key on the frame. Blood rises for six seconds and the gate opens. Stand in it for three seconds to cross."),
                e("The Return", "blood_brazier", "Arriving in Gehena raises a gate beside you with two Blood Braziers. Walk back through it to return to where you left."))),
        new Chapter(
            "Bestiary of Gehena",
            "eclipse_shard",
            bestiary()),
        new Chapter(
            "The Veil",
            "veil_charm",
            List.of(
                e("Exposure", "veil_charm", "Vampires and werewolves must not be seen. Feeding or changing before waking villagers raises Exposure. It fades by 1 each minute."),
                e("Consequences", "silver_brand", "At 30 villagers sour on you. At 60 a Dawn Order party hunts you each night. At 90 an Inquisitor leads it. Killing the Inquisitor cools the trail by 40."),
                e("Staying Hidden", "coffin", "Feed on sleepers. Keep Thralls. Rest in your Coffin. The Rite of Purity washes away 50 Exposure."),
                e("Blood Moon", "eclipse_shard", "Raised by rite. Until dawn, Eclipsed monsters stalk every bound soul. They pay double renown and drop Eclipse Shards."))),
        new Chapter(
            "Clans and Enmity",
            "fang_crown",
            List.of(
                e("Standing", "vesper_heart", "You begin at +40 with your clan and -20 with its rivals. Each guard you kill costs 15 standing with that clan."),
                e("Elders", "elder_heart", "At -60 standing a clan sends its elder for you by night. You may also call one by rite. Each drops an Elder Heart for a permanent extra heart, up to three."),
                e("Countess Maren", "vesper_heart", "Elder of Vesper. Her drain needs line of sight: break it. She dashes through you as mist and calls vexes."),
                e("Hrodulf the Alpha", "fang_crown", "Alpha of Frostfang. Leave the circle before he lands. His howl slows you, so keep your distance when he rears."),
                e("Grandmaster Aldric", "dawn_sigil", "Master of the Dawn Order. His volleys follow the lines on the ground. Step between them."))),
        new Chapter(
            "Bosses",
            "eclipse_shard",
            List.of(
                e("Reading a Fight", "eclipse_shard", "Every attack is drawn on the ground first. Rings land where they are drawn. A growing ring must be jumped. A line is a charge or a volley."),
                e("The Trials", "blank_rune", "The Gorged One drains and floods the floor. Fenrath leaps and charges. Witchfinder Kael shoots in fans and burns the ground. Any one opens stage II."),
                e("The Sovereigns", "vesper_heart", "At 20 renown, use an Eye of Ender on a Pact Altar in the Threshold with a clan mineral in your offhand."),
                e("The Hollow Seraph", "primordial_core", "It flies. At each third of its health it wards itself until the Hollow Choir is dead. In its last phase it dives: watch for the red line."))));
  }

  static List<Entry> lines(int clan) {
    var list = new java.util.ArrayList<Entry>();
    list.add(e("Swearing an Oath", "oath_" + Bloodline.LINES[(clan - 1) * 4].id(), "After binding your pact, craft the Oath of one bloodline and use it. The oath decides your passive gifts, your signature weapon and which armour answers you. The Elixir of Oblivion breaks it."));
    for (int i = (clan - 1) * 4; i < clan * 4; i++) {
      var l = Bloodline.LINES[i];
      String mineral = "noctis:" + Foundry.METALS[clan - 1];
      list.add(e(l.name(), "oath_" + l.id(), "\"" + l.motto() + "\" " + l.passive() + " Home: " + l.home() + ".", "minecraft:paper", mineral, Bloodline.REAGENT[i], "noctis:oath_" + l.id()));
      list.add(e(l.weaponName(), l.weapon(), l.art() + ": " + l.artInfo() + " Set bonus: " + l.bonus(), "noctis:" + l.id() + "_blade", "noctis:" + new String[] {"vesper_heart", "fang_crown", "dawn_sigil"}[clan - 1], "noctis:ichor", mineral, mineral, "noctis:" + l.weapon()));
    }
    if (clan == 3) list.add(e("Silver Shot", "silver_shot", "Firearms fire Silver Shot. The Blunderbuss sprays seven pellets at close range and any hunter can use it.", "minecraft:iron_nugget", "minecraft:iron_nugget", "minecraft:gunpowder", "minecraft:quartz", "noctis:silver_shot"));
    return list;
  }

  static List<Entry> alchemy(int clan) {
    var list = new java.util.ArrayList<Entry>();
    var station = clan == 1 ? Alchemy.Station.HEMOMANCY : clan == 2 ? Alchemy.Station.CAULDRON : Alchemy.Station.BENCH;
    String block = clan == 1 ? "hemomancy_table" : clan == 2 ? "druids_cauldron" : "alchemists_bench";
    list.add(e(clan == 1 ? "The Hemomancy Table" : clan == 2 ? "The Druid's Cauldron" : "The Alchemist's Bench", block,
        "Drop the exact ingredients on the station and use it with an empty hand. "
            + (clan == 1 ? "Vintages feed only the dead." : clan == 2 ? "Draughts, salves, fetishes and druid stones." : "Decoctions build Toxicity; oils coat the blade in your other hand for 40 hits; bombs are thrown where you look.")));
    list.add(e("Crops", "garlic", "Garlic, wolfsbane, nightshade, mandrake and moonpetal seeds fall from cut grass. Moonpetal grows only under the night sky, nightshade only in shade. Garlic sickens vampires; a Garlic Braid weakens any vampire near it."));
    for (var r : Alchemy.RECIPES) {
      if (r.station() != station) continue;
      var recipe = new java.util.ArrayList<>(List.of(r.ingredients()));
      recipe.add("noctis:" + r.result());
      list.add(new Entry(Foundry.item(r.result()).getDefaultInstance().getHoverName().getString(), r.result(), r.info(), recipe.toArray(String[]::new)));
    }
    return list;
  }

  static List<Entry> bestiary() {
    var list = new java.util.ArrayList<Entry>();
    for (var k : Fiends.KINDS)
      list.add(e(k.name(), "eclipse_shard", (k.biomes().startsWith("overworld:")
          ? "Stalks the Overworld: " + k.biomes().substring(10).replace("#minecraft:is_", "").replace("#minecraft:spawns_snow_foxes", "snowy lands").replace("minecraft:", "").replace('_', ' ')
          : "Haunts " + k.biomes().replace('_', ' ').replace(" ", ", ")) + ". " + switch (k.trick()) {
        case LEAP -> "Pounces from a distance.";
        case BURN -> "Spits fire.";
        case FREEZE -> "Its touch freezes.";
        case FLY -> "Dives from the sky.";
        case SHRIEK -> "Its wail darkens your sight.";
        case BURROW -> "Vanishes into the sand and rises behind you.";
        case DRAIN -> "Drinks your blood.";
        case SPLIT -> "Breaks into two when wounded.";
        case CHARGE -> "Charges in a straight line.";
        case BLINK -> "Blinks beside you.";
        case SHOOT -> "Looses arrows, some of them burning.";
        case BURST -> "Bursts into a cloud of rot when it dies.";
        case SUMMON -> "Calls its kin to its side.";
        case WARD -> "Heals and shields the creatures around it.";
        case LASH -> "Drags you closer on a chain or a thread.";
        case MIASMA -> "Fouls the air with a poison cloud.";
      } + " " + k.hp() / 2 + " hearts."));
    return list;
  }

  static List<Entry> rites() {
    var list = new java.util.ArrayList<Entry>();
    list.add(e("How to Perform", "pact_altar", "Drop the exact offerings on a Pact Altar. Light the needed candles within 3 blocks. Use any Codex or the Grimoire on the altar."));
    for (var r : Rites.ALL) {
      var recipe = new java.util.ArrayList<>(List.of(r.offerings()));
      recipe.add("noctis:pact_altar");
      list.add(new Entry(r.name(), r.offerings()[0].substring(r.offerings()[0].indexOf(':') + 1), r.candles() + " candles. " + r.info(), recipe.toArray(String[]::new)));
    }
    return list;
  }
}
