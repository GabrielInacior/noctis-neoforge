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
  static final String[] TITLES = {T.n("Noctis Atlas"), T.n("Codex Sanguinis"), T.n("Codex Lupinus"), T.n("Codex Aurorae")};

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
      if (level.isClientSide()) GuideScreen.open(clan);
      else if (user instanceof ServerPlayer p) Deeds.award(p, "codex");
      return InteractionResult.SUCCESS;
    }
  }

  static Entry e(String title, String icon, String text, String... recipe) {
    return new Entry(title, icon, text, recipe);
  }

  static List<Chapter> chapters(int clan) {
    if(clan==0){
      var atlas=new java.util.ArrayList<>(chapters(1));
      atlas.add(1,new Chapter(T.n("Oath Standing"),"oath_"+Bloodline.LINES[0].id(),List.of(
        e(T.n("Twelve Houses"),"grimorio",T.n("K opens your Pact Menu after binding. Oaths shows all twelve houses. Your own oath grants +10. Contracts help both the patron and its pact. Hunting fiends earns bounties.")),
        e(T.n("Consequences"),"blood_vial",T.n("Residents remember murder. Witnesses make feeding on villagers more costly. Below zero, patrons refuse trade. At -60, an elder can hunt you at night. New offers open at 25, 50 and 75.")))));
      for(int f=2;f<=3;f++){
        var extra=chapters(f);
        int at=f==2?4:6;
        atlas.add(at,extra.get(1));atlas.add(at+1,new Chapter(TC.s("%s Oaths", pactName(f)),extra.get(2).icon(),lines(f)));
        atlas.add(extra.get(7));
      }
      atlas.set(3,new Chapter(TC.s("Vampire Oaths"),atlas.get(3).icon(),lines(1)));
      return atlas;
    }
    String relic = new String[] {"", "calice", "presa", "medalha"}[clan];
    String metal = Foundry.METALS[clan - 1], set = Foundry.SETS[(clan - 1) * 4];
    Chapter pact =
        switch (clan) {
          case 1 ->
              new Chapter(
                  T.n("The Vampire"),
                  "calice",
                  List.of(
                      e(T.n("The Crimson Chalice"), "calice", T.n("Drink, and the sun becomes your enemy. Blood replaces hunger. You gain 2 hearts per stage, move faster in darkness and fall farther unharmed."), "minecraft:bowl", "minecraft:redstone", "minecraft:spider_eye", "noctis:calice"),
                      e(T.n("Feeding"), "blood_vial", T.n("Sneak and use an empty hand on an animal, villager or living monster. Stay close for the bite. Larger prey hold more blood and recover slowly. A glass bottle in your offhand fills a Blood Vial instead. A sleeping villager never remembers. A waking one talks, and witnesses raise your Exposure.")),
                      e(T.n("Sunlight"), "vesper_helmet", T.n("Open sky by day burns you. A helmet, a roof, rain or your Nightwing form protect you. The Rite of the Shroud holds the sun back for five minutes.")),
                      e(T.n("The Coffin"), "coffin", T.n("Rest in a Coffin to heal fully, calm your Exposure and set your return point. Alone in the world, you sleep through the day."), "minecraft:dark_oak_planks", "minecraft:dark_oak_planks", "minecraft:red_wool", "noctis:bloodstone", "noctis:coffin"),
                      e(T.n("Thralls"), "blood_vial", T.n("The Rite of Binding makes a villager yours. A Thrall never exposes you, gives 10 more Blood per bite and bleeds into a Blood Basin within 3 blocks once a minute.")),
                      e(T.n("Crimson Scythe"), "crimson_scythe", T.n("Your signature weapon. Use it to Reap: a wide arc that heals you for each foe struck."), "noctis:vesper_blade", "noctis:vesper_heart", "noctis:ichor", "noctis:bloodstone", "noctis:bloodstone", "noctis:crimson_scythe")));
          case 2 ->
              new Chapter(
                  T.n("The Werewolf"),
                  "presa",
                  List.of(
                      e(T.n("The Moon Fang"), "presa", T.n("Bite down and the beast wakes. Fury comes from the kill. You gain 1 attack damage per stage, 2 armor in darkness and 2 hearts at stage III."), "minecraft:bone", "minecraft:leather", "minecraft:amethyst_shard", "noctis:presa"),
                      e(T.n("Fury"), "moonsteel", T.n("Every monster you kill feeds your Fury. You still eat. Darkness quickens you, and the Direwolf form turns Fury into raw strength.")),
                      e(T.n("The Howl Stone"), "howl_stone", T.n("In darkness, spend 20 Fury at a Howl Stone to call a hunt: a pack of glowing monsters and 30 seconds of Strength and Speed. The stone rests 90 seconds."), "minecraft:stone", "minecraft:bone", "noctis:moonsteel", "noctis:howl_stone"),
                      e(T.n("Silver"), "silver_brand", T.n("The Silver Brand of the Dawn Order wounds you far more deeply than steel. Break their line before they reach you.")),
                      e(T.n("Moonclaw"), "moonclaw", T.n("Your signature weapon, fast as a paw. Use it to Lunge and your next blow lands 6 harder."), "noctis:frost_blade", "noctis:fang_crown", "noctis:ichor", "noctis:moonsteel", "noctis:moonsteel", "noctis:moonclaw")));
          default ->
              new Chapter(
                  T.n("The Hunter"),
                  "medalha",
                  List.of(
                      e(T.n("The Dawn Medallion"), "medalha", T.n("Swear the oath and stay human. Focus returns with time and with every kill. You gain armor and attack speed per stage and strike clan guards 15% harder."), "minecraft:iron_ingot", "minecraft:gold_ingot", "minecraft:coal", "noctis:medalha"),
                      e(T.n("The Bounty Board"), "bounty_board", T.n("Take a contract, slay the marked monsters and return. Each pays 3 Blood XP, 40 Focus, emeralds and Ichor. Every third contract adds a Blank Rune."), "minecraft:oak_planks", "minecraft:paper", "minecraft:iron_nugget", "noctis:bounty_board"),
                      e(T.n("Warding Lantern"), "warding_lantern", T.n("A lantern of sunstone burns the undead and rival clan guards within 8 blocks. Ring your camp with them."), "minecraft:lantern", "noctis:sunstone", "minecraft:gold_nugget", "noctis:warding_lantern"),
                      e(T.n("Silver Brand"), "silver_brand", T.n("Silver deals 1.5x damage to vampires and 1.8x to werewolves and weakens them."), "minecraft:iron_sword", "minecraft:quartz", "noctis:moonsteel", "noctis:silver_brand"),
                      e(T.n("Sunlance"), "sunlance", T.n("Your signature weapon with long reach. Use it to cast a Sunbolt that ignites and reveals."), "noctis:dawn_blade", "noctis:dawn_sigil", "noctis:ichor", "noctis:sunstone", "noctis:sunstone", "noctis:sunlance")));
        };
    return List.of(
        new Chapter(
            T.n("First Night"),
            "grimorio",
            List.of(
                e(T.n("Three Pacts"), "grimorio", T.n("A soul may hold one pact: Vampire, Werewolf or Hunter. Craft a relic and use it. K opens your Pact Menu once bound. Tap R to cast. Scroll to change arts. G toggles item scrolling. X opens Quick Arts. V transforms.")),
                e(T.n("Blood Level"), relic, TC.s("Every kill earns Blood XP in proportion to the victim's health, and Blood XP raises your Blood Level. Each level gives two points for the Blood Web, and every fifth level one more. Each dimension pays best inside its own level range; bosses pay far more. Levels open the road: Seals at %s, Stage II at %s, elder rites at %s, Stage III at %s, the Crimson Gate at %s and the kings of Gehena at %s. See The Ladder.", Noctis.FIRST_STEPS, Noctis.STAGE_2, Noctis.ELDERS, Noctis.STAGE_3, Noctis.GEHENA, Noctis.GEHENA_KINGS)),
                e(T.n("Elixir of Oblivion"), "elixir", T.n("Sneak and drink to erase your pact and skills and choose again.")))),
        pact,
        new Chapter(T.n("Bloodlines"), "oath_" + Bloodline.LINES[(clan - 1) * 4].id(), lines(clan)),
        new Chapter(
            T.n("The Ladder"),
            "primordial_core",
            List.of(
                e(T.n("I • Fledgling"), relic, TC.s("Bind a pact. At Blood Level %s craft the Threshold Mirror and take a Seal at the chapel or the stone circle.", Noctis.FIRST_STEPS)),
                e(T.n("II • Awakened"), "blank_rune", TC.s("Blood Level %s and one Trial. Perform a Trial rite at a Pact Altar and slay what answers. Capacity rises to 120 and your form resists damage.", Noctis.STAGE_2)),
                e(T.n("III • Ascended"), "vesper_heart", TC.s("Blood Level %s and all three Sovereigns of the Threshold. Capacity rises to 140 and your form heals you.", Noctis.STAGE_3)),
                e(T.n("IV • The Nether"), "cinder_heart", TC.s("Attune the Pilgrim Key in the Overworld at Blood Level %s, then perform the Rite of Cinders in the Nether. Vharn's Cinder Heart attunes the key.", Noctis.FIRST_STEPS)),
                e(T.n("V • The End"), "void_eye", T.n("Perform the Rite of the Void in the End. Nyx flies and wards herself behind her choir. Her Void Eye completes the key.")),
                e(T.n("VI • Gehena"), "pilgrim_key", TC.s("At Blood Level %s the attuned key opens Gehena, the realm of the dynasties. At Blood Level %s its kings answer your challenge: break them for Gehenite and Exalted gear.", Noctis.GEHENA, Noctis.GEHENA_KINGS)),
                e(T.n("VII • Eternal"), "primordial_core", TC.s("At Blood Level %s, offer two Eclipse Shards, Gehenite and Ichor in Gehena to wake the Hollow Seraph. Its Primordial Cores forge Eternal gear.", Noctis.SERAPH)))),
        new Chapter(
            T.n("Gear and Runes"),
            "runeforge",
            List.of(
                e(T.n("Five Tiers"), set + "_chestplate", T.n("Initiate, Adept, Ascendant, Exalted and Eternal. Only your own clan's gear answers you: its blade restores energy on kills and a full set grants your clan's set bonus.")),
                e(T.n("Initiate Gear"), "initiate_" + set + "_chestplate", T.n("Crafted at the table from iron and your pact's mineral: bloodstone, moonsteel or sunstone, mined in the Overworld (dark forests and swamps, mountains and taiga, plains and deserts).")),
                e(T.n("Smithing Ladder"), "pact_upgrade_template", T.n("Every later tier is a smithing-table upgrade that keeps runes and enchantments: template, the previous piece and one material. Templates are found in chests and dropped by bosses, and can be copied like netherite templates.")),
                e(T.n("Adept"), "pact_upgrade_template", T.n("Pact Upgrade Template and your pact's mineral.")),
                e(T.n("Ascendant"), "ascendant_upgrade_template", T.n("Ascendant Template and a Vermilion Ingot: four cinnabar from the Nether and a gold ingot.")),
                e(T.n("Exalted"), "exalted_upgrade_template", T.n("Exalted Template and a Gehenite Ingot, smelted from raw gehenite deep in Gehena's abyssal slate.")),
                e(T.n("Eternal"), "eternal_upgrade_template", T.n("Eternal Template and a Primordial Core of the Hollow Seraph.")),
                e(T.n("The Runeforge"), "runeforge", T.n("Hold socketed gear, a rune in your offhand, and use the forge. Flint in the offhand pries the last rune loose. Sockets: 1, 1, 2, 2, 3 by tier. Signature weapons hold 3."), "minecraft:obsidian", "minecraft:obsidian", "minecraft:amethyst_block", "minecraft:smithing_table", "noctis:ichor", "noctis:runeforge"),
                e(T.n("Blank Runes"), "blank_rune", T.n("Each rune is a Blank Rune and a reagent. Set gems glow on the item. The Rite of Inscription carves one at random."), "minecraft:smooth_stone", "minecraft:amethyst_shard", "noctis:ichor", "noctis:blank_rune"),
                e(T.n("Rune Table"), "rune_vitae", T.n("Vitae: melon slice. Fang: flint, bone. Aegis: iron block. Gale: feather, sugar. Leech: Blood Vial, spider eye. Ember: blaze powder. Rime: packed ice. Thorn: cactus, berries. Umbra: ender pearl. Haste: sugar, redstone. Ward: obsidian, lapis. Fortune: emerald.")))),
        new Chapter(
            T.n("The Estate"),
            "blood_basin",
            List.of(
                e(T.n("Blood Basin"), "blood_basin", T.n("Fills from any creature that dies within 4 blocks, up to 4 measures. Bottle it for Blood Vials. A comparator reads its level."), "minecraft:cauldron", "noctis:bloodstone", "minecraft:iron_ingot", "noctis:blood_basin"),
                e(T.n("Automatic Ichor"), "blood_press", T.n("Place a Blood Press beside a Basin and pulse redstone into the Basin. Each pulse presses one measure into Ichor, into a chest or hopper under the press if there is one."), "minecraft:piston", "minecraft:redstone", "minecraft:glass", "minecraft:iron_ingot", "noctis:bloodstone", "noctis:blood_press"),
                e(T.n("Bloodrose"), "bloodrose_seeds", T.n("Heart Blooms yield seeds. Bloodroses grow only in dim light. Three petals and a bottle make a Blood Vial without a victim."), "noctis:bloodrose_petal", "noctis:bloodrose_petal", "noctis:bloodrose_petal", "minecraft:glass_bottle", "noctis:blood_vial"),
                e(T.n("Pact Altar"), "pact_altar", T.n("The heart of every rite. Offer Ichor for 60 energy, or with a clan mineral in your offhand for standing."), "minecraft:obsidian", "minecraft:obsidian", "minecraft:amethyst_shard", "minecraft:gold_ingot", "noctis:ichor", "noctis:pact_altar"))),
        new Chapter(T.n("Rites"), "pact_altar", rites()),
        new Chapter(clan == 1 ? T.n("Hemomancy") : clan == 2 ? T.n("Druidry") : T.n("Road Alchemy"), clan == 1 ? "hemomancy_table" : clan == 2 ? "druids_cauldron" : "alchemists_bench", alchemy(clan)),
        new Chapter(
            T.n("Arts and the Web"),
            "grimorio",
            List.of(
                e(T.n("The Art Library"), "grimorio", T.n("Open Arts from the Pact Menu. Your pact teaches twelve shared arts and your bloodline twelve more, opening as your Blood Level rises. Click an art, then one of the five wheel slots. Right-click a slot to restore its innate art.")),
                e(T.n("Modifiers"), "blank_rune", T.n("Every bloodline art offers three modifiers: Potency, Expanse, Echo, Swift, Frugal, Leech, Linger, Hemorrhage, Frostbite, Searing, Venom or Shatter. Choose one in the library; change it freely.")),
                e(T.n("Points and Levels"), "blood_vial", T.n("Every kill earns Blood XP, and your Blood Level rises up to 100. Tougher creatures teach more. Each level gives two points for the Blood Web, and every fifth level gives one more.")),
                e(T.n("The Blood Web"), "primordial_core", T.n("Open the Blood Web from the Pact Menu. Take nodes that touch what you already own. Six spokes: Vitality, Might, Precision, Arcana, Guard and Shadow, each ending in a keystone that changes how you fight.")))),
        new Chapter(
            T.n("Sacred Architecture"),
            "vesper_chalice",
            List.of(
                e(T.n("Lancets"), "vesper_chalice", T.n("Set fifteen matching panes in a flat window, three across and five high. The full scene appears as the last piece clicks into place.")),
                e(T.n("Rose Windows"), "vesper_moon", T.n("Nine matching panes in a square form a rose. Lay a single row or column for a continuous border. Separate scenes with stone mullions.")),
                e(T.n("Choir Stalls"), "vesper_pew_middle", T.n("Face the altar when laying out the choir. Use the pew to take a seat. Sneak to stand again.")))),
        new Chapter(
            T.n("The Crimson Gate"),
            "profane_obsidian",
            List.of(
                e(T.n("Profane Obsidian"), "profane_obsidian", T.n("Combine obsidian, two blood vials and either ichor or hemolite. Build an upright frame around an empty space at least 2 wide and 3 tall."), "minecraft:obsidian", "noctis:blood_vial", "noctis:blood_vial", "noctis:ichor", "noctis:profane_obsidian"),
                e(T.n("Opening the Gate"), "pilgrim_key", TC.s("With the Pilgrim Key attuned by the Cinder Heart and the Void Eye, and Blood Level %s, use the key on the frame. Blood rises for six seconds and the gate opens. Stand in it for three seconds to cross.", Noctis.GEHENA)),
                e(T.n("The Return"), "blood_brazier", T.n("Arriving in Gehena raises a gate beside you with two Blood Braziers. Walk back through it to return to where you left.")),
                e(T.n("The Hollow Mist"), "veilglass_lens", T.n("Gehena hangs under a blood moon that never sets, and a mist that only its masters pierce. Vampires see it as it is. Werewolves smell their way through a medium mist. Mortals and hunters are all but blind in it.")),
                e(T.n("Veilglass Lens"), "veilglass_lens", T.n("Carry a lens in your inventory and the mist parts for you. It is made from gold, ichor and an Eye of Ender, so it needs the End first."), "minecraft:gold_ingot", "noctis:ichor", "minecraft:ender_eye", "noctis:veilglass_lens"))),
        new Chapter(
            T.n("Bestiary of Gehena"),
            "eclipse_shard",
            bestiary()),
        new Chapter(
            T.n("The Craft"),
            "runeforge",
            List.of(
                e(T.n("Runes and Sockets"), "rune_vitae", T.n("Gear has one to three sockets by tier. Set a rune at the Runeforge. Each rune is Cracked (half strength), Plain, Flawless (one and a half) or Radiant (double). Clan runes only fit gear of their bloodline.")),
                e(T.n("Merging Runes"), "blank_rune", T.n("Three runes of one kind and one quality become one of the next. Cracked to Plain is free. Plain to Flawless and Flawless to Radiant cost an Ichor. Taking a rune back out also costs an Ichor.")),
                e(T.n("The Sanguine Anvil"), "sanguine_anvil", T.n("Pays Blood Vials and Ichor to write enchantments of blood, wild and hunt onto gear. Level I needs Blood Level 8, II needs 18, III 28, IV 40 and V 50. Your own pact's school is stronger."), "minecraft:anvil", "noctis:bloodstone", "noctis:ichor", "noctis:sanguine_anvil"),
                e(T.n("Accessories"), "sanguine_signet", T.n("Use one to attune it, or sneak and use (or the inventory button) to open the Accessories screen. Nine slots: two amulets, two rings, two charms, a belt, a cloak pin and a relic. Four matching pieces of a set add a bonus.")),
                e(T.n("Afflictions"), "antivenom_vial", T.n("Silver Poison, Garlic Burn, Blood Fever, Moon Madness and Bleeding strike when you are careless. Antivenom cures Silver Poison and Bleeding, Rosewater cures Garlic Burn, and a Feverfew Tincture cures Blood Fever and Moon Madness.")))),
        new Chapter(
            T.n("The Veil"),
            "veil_charm",
            List.of(
                e(T.n("Exposure"), "veil_charm", T.n("Vampires and werewolves must not be seen. Feeding or changing before waking villagers raises Exposure. It fades by 1 each minute.")),
                e(T.n("Consequences"), "silver_brand", T.n("At 30 villagers sour on you. At 60 a Dawn Order party hunts you each night. At 90 an Inquisitor leads it. Killing the Inquisitor cools the trail by 40.")),
                e(T.n("Staying Hidden"), "coffin", T.n("Feed on sleepers. Keep Thralls. Rest in your Coffin. The Rite of Purity washes away 50 Exposure.")),
                e(T.n("Blood Moon"), "eclipse_shard", T.n("Raised by rite. Until dawn, Eclipsed monsters stalk every bound soul. They pay double Blood XP and drop Eclipse Shards.")))),
        new Chapter(
            T.n("Clans and Enmity"),
            "fang_crown",
            List.of(
                e(T.n("Standing"), "vesper_heart", T.n("You begin at +40 with your clan and -20 with its rivals. Each guard you kill costs 15 standing with that clan.")),
                e(T.n("Elders"), "elder_heart", TC.s("At -60 standing a clan sends its elder for you by night. You may also call one by rite from Blood Level %s. Each drops an Elder Heart for a permanent extra heart, up to three.", Noctis.ELDERS)),
                e(T.n("Countess Maren"), "vesper_heart", T.n("Elder of Vesper. Her drain needs line of sight: break it. She dashes through you as mist and calls vexes.")),
                e(T.n("Hrodulf the Alpha"), "fang_crown", T.n("Alpha of Frostfang. Leave the circle before he lands. His howl slows you, so keep your distance when he rears.")),
                e(T.n("Grandmaster Aldric"), "dawn_sigil", T.n("Master of the Dawn Order. His volleys follow the lines on the ground. Step between them.")))),
        new Chapter(
            T.n("Bosses"),
            "eclipse_shard",
            List.of(
                e(T.n("Reading a Fight"), "eclipse_shard", T.n("Every attack is drawn on the ground first. Rings land where they are drawn. A growing ring must be jumped. A line is a charge or a volley.")),
                e(T.n("The Trials"), "blank_rune", T.n("The Gorged One drains and floods the floor. Fenrath leaps and charges. Witchfinder Kael shoots in fans and burns the ground. Any one opens stage II.")),
                e(T.n("The Sovereigns"), "vesper_heart", TC.s("At Blood Level %s, use an Eye of Ender on a Pact Altar in the Threshold with a clan mineral in your offhand.", Noctis.STAGE_3)),
                e(T.n("The Hollow Seraph"), "primordial_core", T.n("It flies. At each third of its health it wards itself until the Hollow Choir is dead. In its last phase it dives: watch for the red line.")))));
  }

  static List<Entry> lines(int clan) {
    var list = new java.util.ArrayList<Entry>();
    list.add(e(T.n("Swearing an Oath"), "oath_" + Bloodline.LINES[(clan - 1) * 4].id(), T.n("After binding your pact, craft the Oath of one bloodline and use it. The oath decides your passive gifts, your signature weapon and which armour answers you. The Elixir of Oblivion breaks it.")));
    for (int i : Bloodline.linesOf(clan)) {
      var l = Bloodline.LINES[i];
      String mineral = "noctis:" + Foundry.METALS[clan - 1];
      list.add(e(l.label(), "oath_" + l.id(), TC.s("\"%s\" %s Home: %s.", l.s("motto"), l.s("passive"), l.s("home")), "minecraft:paper", mineral, Bloodline.REAGENT[i], "noctis:oath_" + l.id()));
      list.add(e(l.s("weaponName"), l.weapon(), TC.s("%s: %s Set bonus: %s", l.s("art"), l.s("artInfo"), l.s("bonus")), "noctis:" + l.id() + "_blade", "noctis:" + new String[] {"vesper_heart", "fang_crown", "dawn_sigil"}[clan - 1], "noctis:ichor", mineral, mineral, "noctis:" + l.weapon()));
    }
    if (clan == 3) list.add(e(T.n("Silver Shot"), "silver_shot", T.n("Firearms fire Silver Shot. The Blunderbuss sprays seven pellets at close range and any hunter can use it."), "minecraft:iron_nugget", "minecraft:iron_nugget", "minecraft:gunpowder", "minecraft:quartz", "noctis:silver_shot"));
    return list;
  }

  static List<Entry> alchemy(int clan) {
    var list = new java.util.ArrayList<Entry>();
    var station = clan == 1 ? Alchemy.Station.HEMOMANCY : clan == 2 ? Alchemy.Station.CAULDRON : Alchemy.Station.BENCH;
    String block = clan == 1 ? "hemomancy_table" : clan == 2 ? "druids_cauldron" : "alchemists_bench";
    list.add(e(clan == 1 ? T.n("The Hemomancy Table") : clan == 2 ? T.n("The Druid's Cauldron") : T.n("The Alchemist's Bench"), block,
        TC.s("Drop the exact ingredients on the station and use it with an empty hand.") + " "
            + TC.s(clan == 1 ? T.n("Vintages feed only the dead.") : clan == 2 ? T.n("Draughts, salves, fetishes and druid stones.") : T.n("Decoctions build Toxicity; oils coat the blade in your other hand for 40 hits; bombs are thrown where you look."))));
    list.add(e(T.n("Crops"), "garlic", T.n("Garlic, wolfsbane, nightshade, mandrake and moonpetal seeds fall from cut grass. Moonpetal grows only under the night sky, nightshade only in shade. Garlic sickens vampires; a Garlic Braid weakens any vampire near it.")));
    for (var r : Alchemy.RECIPES) {
      if (r.station() != station) continue;
      var recipe = new java.util.ArrayList<>(List.of(r.ingredients()));
      recipe.add("noctis:" + r.result());
      list.add(new Entry(Foundry.item(r.result()).getDefaultInstance().getHoverName().getString(), r.result(), r.text(), recipe.toArray(String[]::new)));
    }
    return list;
  }

  /** A biome token from Fiends.KINDS in the client's language. */
  static String biomeName(String token) {
    if (token.startsWith("#minecraft:is_"))
      return TC.s(switch (token.substring(14)) {
        case "overworld" -> T.n("the Overworld");
        case "taiga" -> T.n("taiga");
        case "forest" -> T.n("forest");
        case "savanna" -> T.n("savanna");
        case "jungle" -> T.n("jungle");
        default -> token.substring(14);
      });
    if (token.equals("#minecraft:spawns_snow_foxes")) return TC.s(T.n("snowy lands"));
    if (token.startsWith("minecraft:")) return T.s(net.minecraft.network.chat.Component.translatable("biome.minecraft." + token.substring(10)).getString());
    return net.minecraft.network.chat.Component.translatable("biome.noctis." + token).getString();
  }

  static List<Entry> bestiary() {
    var list = new java.util.ArrayList<Entry>();
    for (var k : Fiends.KINDS) {
      String where = k.biomes().startsWith("overworld:")
          ? TC.s("Stalks the Overworld: %s", biomeName(k.biomes().substring(10)))
          : k.limiar()
              ? TC.s("Drifts in the Threshold: %s", String.join(", ", java.util.Arrays.stream(k.biomes().substring(7).split(" ")).map(Codex::biomeName).toList()))
              : TC.s("Haunts %s", String.join(", ", java.util.Arrays.stream(k.biomes().split(" ")).map(Codex::biomeName).toList()));
      String trick = TC.s(switch (k.trick()) {
        case LEAP -> T.n("Pounces from a distance.");
        case BURN -> T.n("Spits fire.");
        case FREEZE -> T.n("Its touch freezes.");
        case FLY -> T.n("Dives from the sky.");
        case SHRIEK -> T.n("Its wail darkens your sight.");
        case BURROW -> T.n("Vanishes into the sand and rises behind you.");
        case DRAIN -> T.n("Drinks your blood.");
        case SPLIT -> T.n("Breaks into two when wounded.");
        case CHARGE -> T.n("Charges in a straight line.");
        case BLINK -> T.n("Blinks beside you.");
        case SHOOT -> T.n("Looses arrows, some of them burning.");
        case BURST -> T.n("Bursts into a cloud of rot when it dies.");
        case SUMMON -> T.n("Calls its kin to its side.");
        case WARD -> T.n("Heals and shields the creatures around it.");
        case LASH -> T.n("Drags you closer on a chain or a thread.");
        case MIASMA -> T.n("Fouls the air with a poison cloud.");
        case MIRROR -> T.n("Replays the last art you cast, against you.");
        case FERRY -> T.n("Drags you toward deep water and pulls you under.");
        case WEAVE -> T.n("Weaves a blinding mist and steps into it.");
        case SWARM -> T.n("Dives in a flight and dazzles with its light.");
        case OMEN -> T.n("Shy and silver. Its presence soothes. Do not hunt it.");
      });
      list.add(e(net.minecraft.network.chat.Component.translatable("entity.noctis." + k.id()).getString(), "eclipse_shard",
          TC.s("%s. %s %s hearts.", where, trick, k.hp() / 2)));
    }
    return list;
  }

  static List<Entry> rites() {
    var list = new java.util.ArrayList<Entry>();
    list.add(e(T.n("How to Perform"), "pact_altar", T.n("Drop the exact offerings on a Pact Altar. Light the needed candles within 3 blocks. Use any Codex or the Noctis Atlas on the altar.")));
    for (var r : Rites.ALL) {
      var recipe = new java.util.ArrayList<>(List.of(r.offerings()));
      recipe.add("noctis:pact_altar");
      list.add(new Entry(TC.s(r.name()), r.offerings()[0].substring(r.offerings()[0].indexOf(':') + 1), TC.s("%s candles. %s", r.candles(), TC.s(r.info())), recipe.toArray(String[]::new)));
    }
    return list;
  }
}
