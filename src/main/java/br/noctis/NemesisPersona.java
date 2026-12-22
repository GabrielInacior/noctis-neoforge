package br.noctis;

import br.noctis.NemesisData.Rec;
import java.util.Random;
import java.util.function.Predicate;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;

/**
 * Who a Nemesis is (docs/NEMESIS.md section 11): the voice it speaks with, the weapon and the fighting style it is known by, what it
 * fears and loves, the three beats of its history (where it came from, what turned it, what it wants), the secret that could be held
 * over it, the colour of its sash, and the names of each faction. Everything here is a pure function of the record: the profile is
 * <b>derived</b> from the seed and the id, never stored, so a record that was made before a table grew still reads the same, and a test
 * can draw a thousand without a world. What is stored (links, scars, trophies, an inherited weapon) lives in {@link Rec} and is
 * changed by {@link NemesisLife}. The texts are English tables run through {@code T.tr} where they are shown. Common side, no client imports.
 */
final class NemesisPersona {
  private NemesisPersona() {}

  // ------------------------------------------------------------------ the tables (index 0 vampires, 1 wolves, 2 hunters)

  /** What it says first: a clipped interjection in front of a line. */
  static final String[][] VOICE = {
    {T.n("Hm."), T.n("Darling."), T.n("Ah."), T.n("Tut."), T.n("Mortal."), T.n("My dear."), T.n("Quietly now."), T.n("Mm.")},
    {T.n("Heh."), T.n("Pup."), T.n("Listen."), T.n("Hrr."), T.n("By the moon."), T.n("Aye."), T.n("Nose up."), T.n("Hah.")},
    {T.n("Child."), T.n("Brother."), T.n("Mark me:"), T.n("It is written:"), T.n("Sinner."), T.n("Hold."), T.n("Know this:"), T.n("Praise be.")}
  };

  /** The weapon it is known by, with an article, as it is named in a line ("it carries %s"). */
  static final String[][] WEAPONS = {
    {T.n("a rapier of black glass"), T.n("a hooked cane-sword"), T.n("twin stilettos"), T.n("a bloodwood glaive"), T.n("a saw-toothed sabre"), T.n("a silver-chased estoc"), T.n("a flail of chain and thorn"), T.n("a parasol with a spear in it"), T.n("a bone-handled cleaver"), T.n("a long knife it calls Courtesy")},
    {T.n("a pair of notched axes"), T.n("a spiked greatclub"), T.n("a whalebone spear"), T.n("a chain with a stone on it"), T.n("a broken ship's oar"), T.n("a hooked hunting knife"), T.n("a rusted two-handed sword"), T.n("claws bound in iron"), T.n("a skinning blade the length of an arm"), T.n("a hammer it carved from a boulder")},
    {T.n("a bell-hammer"), T.n("a mace with a censer on the end"), T.n("a repeating crossbow"), T.n("a longsword wrapped in white cloth"), T.n("a silvered billhook"), T.n("a halberd with a prayer burned in the haft"), T.n("a flail of bronze bells"), T.n("a pair of fire-pots on a pole"), T.n("a lance it will not put down"), T.n("a scourge of nailed rope")}
  };

  /** Fighting styles: name and what the body does about it (see {@link #style}). */
  static final String[][] STYLES = {
    {T.n("duellist"), T.n("brawler"), T.n("ambusher"), T.n("bulwark"), T.n("skirmisher"), T.n("butcher")},
    {T.n("duellist"), T.n("brawler"), T.n("ambusher"), T.n("bulwark"), T.n("skirmisher"), T.n("butcher")},
    {T.n("duellist"), T.n("brawler"), T.n("ambusher"), T.n("bulwark"), T.n("skirmisher"), T.n("butcher")}
  };
  static final String[] STYLE_TEXT = {
    T.n("Fights at arm's length and does not give ground."),
    T.n("Hits harder the worse it is going."),
    T.n("Strikes first and fast, and is quicker than it looks."),
    T.n("Wears everything it owns and walks through the blows."),
    T.n("Light on its feet, and gone when it is hurt."),
    T.n("Slow, heavy and cruel. One blow at a time.")
  };
  static final int DUELLIST = 0, BRAWLER = 1, AMBUSHER = 2, BULWARK = 3, SKIRMISHER = 4, BUTCHER = 5;

  static final String[][] FEARS = {
    {T.n("the sun on its face"), T.n("silver, in any shape"), T.n("fire, for it has seen what it does"), T.n("being forgotten"), T.n("the Elder's judgement"), T.n("mirrors that show it as it is"), T.n("the day the Veil breaks"), T.n("its own hunger")},
    {T.n("a silver blade"), T.n("a cage, any cage"), T.n("losing the pack"), T.n("the new moon"), T.n("dying in a bed"), T.n("the smell of burning fur"), T.n("being the last of its litter"), T.n("the cold that does not end")},
    {T.n("the dark between the bells"), T.n("doubt"), T.n("its own sins coming to light"), T.n("the plague"), T.n("a world with no Order"), T.n("a quiet, comfortable death"), T.n("the thing in the cellar of its first church"), T.n("being proven wrong")}
  };

  static final String[][] LOVES = {
    {T.n("old wine and older music"), T.n("a garden nobody is allowed into"), T.n("its sister"), T.n("the long game of the Court"), T.n("fine hands"), T.n("the hour before dawn"), T.n("a portrait that is not of it"), T.n("the sound of a full house")},
    {T.n("the first snow"), T.n("the hunt itself"), T.n("a cub it raised"), T.n("the howl-stone at night"), T.n("raw liver and old stories"), T.n("a river that still runs in winter"), T.n("the pack at one fire"), T.n("a fair fight")},
    {T.n("the sound of the bells"), T.n("a ledger that balances"), T.n("a child's drawing it carries"), T.n("hymns sung badly"), T.n("a clean blade"), T.n("the smell of candle smoke"), T.n("the Order's old rule"), T.n("bread, shared")}
  };

  /** Where it came from. %s is a place. */
  static final String[][] ORIGIN = {
    {T.n("Born in the cellars of %s, the unwanted child of a steward."), T.n("Turned at %s on a night it does not talk about."), T.n("The last of a family that kept the books of %s for two hundred years."), T.n("Came to %s as a guest and never left."), T.n("Raised at %s by a master who taught it manners and nothing else."), T.n("Left for dead in the wells of %s and woke with a new name."), T.n("Served as a page at %s until the day it was not a page any more."), T.n("A defector, whose first House burned. %s took it in.")},
    {T.n("Whelped near %s in the worst winter in memory."), T.n("Found by the pack outside %s, half-starved and already fighting."), T.n("Raised on the borders of %s, where the old law is the only law."), T.n("A cub of %s that bit its own father at the naming."), T.n("Came down from the high country to %s with a story it never tells twice."), T.n("Born under the howl-stone of %s, and has never been farther than three days from it."), T.n("A runt of %s that learned to win by being underestimated."), T.n("Taken as a pup from %s by hunters, and came back.")},
    {T.n("A foundling of %s, raised on the Order's bread and the Order's rod."), T.n("Took the oath at %s because the alternative was worse."), T.n("The younger child of %s's old nobility, sent to the Order to be rid of."), T.n("Lost its family in a raid on %s, and was given a sword instead of a funeral."), T.n("A scribe of %s until the day the books were not enough."), T.n("Won the right to wear the badge at %s in a trial it was supposed to lose."), T.n("A penitent of %s, and still paying."), T.n("Came to %s with a debt and a letter of introduction, and the debt was paid first.")}
  };

  /** What turned it. */
  static final String[][] TURN = {
    {T.n("It killed its own maker and has worn the title since."), T.n("It was betrayed by someone it loved, and learned from it."), T.n("It once let a mortal live, and has never forgiven the mortal."), T.n("It won a bet it should not have, and the bet was a Prince's seat."), T.n("It was starved for a season by its own House, and remembers who held the keys."), T.n("It watched a rival burn and felt nothing, and was frightened by that."), T.n("It fed in public once and was made an example of."), T.n("It was told it would never rise, and set out to prove the speaker wrong.")},
    {T.n("It lost a litter-mate to a silver trap, and has not slept the same since."), T.n("It challenged the old leader and lost, and was left alive to remember it."), T.n("It killed a hunter at nine and counted that as its coming of age."), T.n("It was exiled for one winter and came back with the winter in its eyes."), T.n("It broke a truce for a good reason and still hears the howl of its dead."), T.n("It crossed the ice alone and met something that spoke back."), T.n("It was nursed by an enemy once, and has hated it ever since."), T.n("It led the pack to a feast and the feast was a trap.")},
    {T.n("It lit the pyre of a village that was only sick, and was told it had done well."), T.n("It was the only one to come back from a bad night in the crypts."), T.n("It put an oath above a brother, and the brother is dead."), T.n("It turned a blind eye once, and has never done so since."), T.n("It was nursed through a fever by the very thing it hunts."), T.n("It drew the wrong name from a list and has been correcting the list ever since."), T.n("It once begged for mercy and was refused, and decided nobody would be refused again."), T.n("It failed to save a child, and has been counting ever since.")}
  };

  /** What it wants. */
  static final String[][] AMBITION = {
    {T.n("It wants the Prince's seat, and means to be asked for it."), T.n("It wants to be left alone with its library."), T.n("It wants one more century and a quiet funeral."), T.n("It wants every name on its list to answer for it."), T.n("It wants the House to remember it kindly."), T.n("It wants the Elder's ear, and nothing else.")},
    {T.n("It wants the howl-stone to be its own."), T.n("It wants a pack that will outlast it."), T.n("It wants a rival's pelt on its wall."), T.n("It wants the winter to end."), T.n("It wants to see the sea."), T.n("It wants a death that is worth a song.")},
    {T.n("It wants the Grand Master's chair, and a cleaner Order."), T.n("It wants to find the one who sold the Order's secrets."), T.n("It wants a day with no new names on the list."), T.n("It wants to be forgiven, and does not know by whom."), T.n("It wants the monsters gone and a farm to retire to."), T.n("It wants proof that it was right.")}
  };

  /** What it would not like known (the lever of a blackmail). One list for the three blocs. */
  static final String[] SECRETS = {
    T.n("It loves somebody in a rival clan, and meets them in secret."),
    T.n("It once ran from a battle and let a friend take the blame."),
    T.n("It owes more silver than it will ever earn, to somebody who is not patient."),
    T.n("It keeps a relic it was told to destroy."),
    T.n("It has a living kin among the ones it was ordered to hunt."),
    T.n("It does not believe a word of what its clan believes.")
  };
  static final int SECRET_LOVER = 0, SECRET_COWARD = 1, SECRET_DEBT = 2, SECRET_RELIC = 3, SECRET_KIN = 4, SECRET_FAITHLESS = 5;

  /** The eight places a blow can leave a mark, and how a mark is told of. */
  static final int FACE = 0, EYE = 1, BROW = 2, NECK = 3, CHEST = 4, ARM = 5, HAND = 6, LEG = 7, SITES = 8;
  static final String[] SITE_TEXT = {
    T.n("a scar across the cheek"), T.n("a ruined eye"), T.n("a split brow"), T.n("a ring of marks at the throat"), T.n("a long scar across the chest"), T.n("a scarred arm"), T.n("a mangled hand"), T.n("a limp it hides badly")
  };

  /** The colour of the sash: the index of the sash part ({@code tools/nemesis_parts.py}). */
  static final int SASHES = 12;

  // ------------------------------------------------------------------ the profile

  /** What a record's seed says it is. {@code weapon} is already the inherited one when the record holds one. */
  record Profile(int voice, int weapon, int style, int fear, int love, int catchA, int catchB, int origin, int turn, int ambition, int secret, int sash) {}

  private static Random dice(Rec n) {
    long z = n.seed * 0x9E3779B97F4A7C15L + n.id.getLeastSignificantBits() * 0xBF58476D1CE4E5B9L + 0x5eed;
    z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
    z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
    return new Random(z ^ (z >>> 31));
  }

  /** The persona of a record: the same for the same record, always. */
  static Profile of(Rec n) {
    var r = dice(n);
    int bloc = n.bloc();
    int voice = r.nextInt(VOICE[bloc].length);
    int weapon = r.nextInt(WEAPONS[bloc].length);
    int style = r.nextInt(STYLE_TEXT.length);
    int fear = r.nextInt(FEARS[bloc].length);
    int love = r.nextInt(LOVES[bloc].length);
    int a = r.nextInt(NemesisLines.CATCH);
    int b = r.nextInt(NemesisLines.CATCH - 1);
    if (b >= a) b++;
    int origin = r.nextInt(ORIGIN[bloc].length);
    int turn = r.nextInt(TURN[bloc].length);
    int ambition = r.nextInt(AMBITION[bloc].length);
    int secret = r.nextInt(SECRETS.length);
    int sash = r.nextInt(SASHES);
    if (n.weapon >= 0) weapon = n.weapon % WEAPONS[bloc].length;
    // a marksman of the Orders is known by its crossbow (the body shoots one: an inherited weapon rides on its back instead)
    else if (bloc == 2 && (n.traits & 1 << 5) != 0) weapon = NemesisLook.CROSSBOW;
    return new Profile(voice, weapon, style, fear, love, a, b, origin, turn, ambition, secret, sash);
  }

  static MutableComponent weapon(Rec n) {
    return T.tr(WEAPONS[n.bloc()][of(n).weapon]);
  }

  static MutableComponent voice(Rec n) {
    return T.tr(VOICE[n.bloc()][of(n).voice]);
  }

  static MutableComponent style(Rec n) {
    var p = of(n);
    var name = T.tr(STYLES[n.bloc()][p.style]);
    return p.style == AMBUSHER ? T.tr("An %s. %s", name, T.tr(STYLE_TEXT[p.style])) : T.tr("A %s. %s", name, T.tr(STYLE_TEXT[p.style]));
  }

  /** The lines of its history: where it came from, what turned it, what it wants, whose it is. {@code place} is where it was born. */
  static java.util.List<Component> history(NemesisData d, Rec n, Component place) {
    var p = of(n);
    int bloc = n.bloc();
    var out = new java.util.ArrayList<Component>();
    out.add(T.tr(ORIGIN[bloc][p.origin], place));
    out.add(T.tr(TURN[bloc][p.turn]));
    out.add(T.tr(AMBITION[bloc][p.ambition]));
    var mentor = d.get(n.mentor);
    if (mentor != null) out.add(T.tr("Trained by %s.", mentor.name));
    var kin = d.get(n.kin);
    if (kin != null) out.add(T.tr("Blood of %s.", kin.name));
    if (!n.heirloom.isEmpty()) out.add(T.tr("Carries the weapon of %s.", n.heirloom));
    return out;
  }

  /**
   * What its fighting style does to the body (once, when it is dressed): the duellist stands firm, the brawler hits harder, the ambusher is
   * quick, the bulwark is armoured, the skirmisher is fast and lightly armoured, the butcher heavy and slow. All small: a fight is told apart, not changed.
   */
  static void fight(net.minecraft.world.entity.Mob m, Rec n) {
    switch (of(n).style) {
      case DUELLIST -> scale(m, net.minecraft.world.entity.ai.attributes.Attributes.KNOCKBACK_RESISTANCE, 0, .3);
      case BRAWLER -> scale(m, net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE, 1.08, 0);
      case AMBUSHER -> scale(m, net.minecraft.world.entity.ai.attributes.Attributes.MOVEMENT_SPEED, 1.08, 0);
      case BULWARK -> scale(m, net.minecraft.world.entity.ai.attributes.Attributes.ARMOR, 1, 4);
      case SKIRMISHER -> {
        scale(m, net.minecraft.world.entity.ai.attributes.Attributes.MOVEMENT_SPEED, 1.12, 0);
        scale(m, net.minecraft.world.entity.ai.attributes.Attributes.ARMOR, .5, 0);
      }
      default -> {
        scale(m, net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE, 1.12, 0);
        scale(m, net.minecraft.world.entity.ai.attributes.Attributes.MOVEMENT_SPEED, .92, 0);
      }
    }
  }

  private static void scale(net.minecraft.world.entity.Mob m, net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> a, double mul, double add) {
    var at = m.getAttribute(a);
    if (at != null) at.setBaseValue(at.getBaseValue() * (mul == 0 ? 1 : mul) + add);
  }

  /** The secret of this Nemesis in words. */
  static Component secret(Rec n) {
    return T.tr(SECRETS[of(n).secret()]);
  }

  static boolean hasSecret(Rec n) {
    return n.lover != null || of(n).secret != SECRET_LOVER;
  }

  // ------------------------------------------------------------------ the look (what the client draws)

  /** The sash, the scar sites, the trophies, the weapon, the style and the temper, packed as the client reads them (NemesisLook). */
  static int look(Rec n) {
    int trophies = Math.min(7, n.trophies.size());
    return (n.scarMask & 0xff) | (of(n).sash & 15) << 8 | trophies << 12 | NemesisArc.look(n) | NemesisLook.bits(n);
  }

  /** The site a blow leaves a mark on, by what dealt it: fire burns the face, a blade the face or the chest, an arrow the arm. */
  static int site(String how, Random rng) {
    return switch (how) {
      case "fire" -> rng.nextBoolean() ? FACE : NECK;
      case "silver" -> rng.nextBoolean() ? CHEST : HAND;
      case "arrow" -> rng.nextBoolean() ? ARM : LEG;
      case "axe" -> rng.nextBoolean() ? ARM : BROW;
      case "crit" -> rng.nextBoolean() ? BROW : EYE;
      default -> rng.nextInt(SITES);
    };
  }

  // ------------------------------------------------------------------ names

  /** First and last names by faction, in the manner of each: courtly, wintry, ascetic. Twelve of each, so 144 a faction. */
  static final String[][] FIRST = {
    {"Valerian", "Isolde", "Cassian", "Seraphine", "Lucan", "Morwen", "Aurelio", "Ysolde", "Corvin", "Lucia", "Dorian", "Evander"},
    {"Skaldra", "Hrolf", "Veyra", "Fenrik", "Ulfgar", "Sigrun", "Bjarn", "Ragna", "Torvald", "Hilda", "Gunnar", "Astrid"},
    {"Aldous", "Maren", "Edric", "Beatrix", "Tomas", "Ignatius", "Helena", "Gideon", "Isabeau", "Roland", "Sabine", "Anselm"},
    {"Elowen", "Thessaly", "Rowan", "Briony", "Aelfric", "Lysandra", "Oberon", "Wynne", "Tamsin", "Fenwick", "Ysmay", "Heron"},
    {"Aurelian", "Calpurnia", "Octavian", "Livia", "Marcellus", "Valeria", "Lucius", "Aemilia", "Severin", "Portia", "Tiberius", "Narcissa"},
    {"Ignatia", "Brand", "Kindra", "Ashur", "Pyrrha", "Cinder", "Emberlin", "Soot", "Kael", "Sorrel", "Torrin", "Vesna"},
    {"Hravn", "Sunniva", "Orm", "Thyra", "Geir", "Eydis", "Ketil", "Runa", "Halvard", "Siv", "Brand", "Vigdis"},
    {"Cecily", "Matthias", "Ottoline", "Benedict", "Perpetua", "Cuthbert", "Hesper", "Lazarus", "Mercy", "Ambrose", "Clement", "Verity"},
    {"Eirik", "Solveig", "Arnulf", "Gudrun", "Bjornar", "Ingrid", "Thorbrand", "Freya", "Haakon", "Aslaug", "Ragnvald", "Sigrid"}
  };
  static final String[][] LAST = {
    {"Dusk", "Vane", "Morrow", "Ash", "Thorne", "Veil", "Crane", "Black", "Nightwick", "Ravenscar", "Hollow", "Sable"},
    {"Ironpelt", "Bonecleaver", "Nightmane", "Redmaw", "Hollowhowl", "Coldpaw", "Stormhide", "Frostjaw", "Greymantle", "Moonscar", "Bloodtooth", "Snowrunner"},
    {"Crane", "Voss", "Thorn", "Reld", "Hale", "Marsh", "Wren", "Ashworth", "Calloway", "Draycott", "Fenn", "Holloway"},
    {"Briar", "Nettlewick", "Thornfield", "Hollyhock", "Bramble", "Wildgrave", "Hawthorne", "Sloe", "Mistletoe", "Bindweed", "Foxglove", "Hemlock"},
    {"Pallor", "Vesperine", "Frostwell", "Argent", "Whitlock", "Glasse", "Winterbourne", "Hoarfrost", "Lumen", "Alabaster", "Sepulchre", "Quill"},
    {"Cinderlow", "Brandwick", "Kilnfire", "Ashgrove", "Smeltmoor", "Slagwell", "Embercroft", "Soothill", "Burnwood", "Flintmere", "Pyre", "Coalbrook"},
    {"Ashmane", "Greyfang", "Cindermaw", "Duskpaw", "Ravenhide", "Gloamfur", "Smokejaw", "Hollowrib", "Bleakmoor", "Rootclaw", "Wolfsbane", "Thornpelt"},
    {"Penance", "Mourne", "Lament", "Thorn", "Ashpenny", "Contrite", "Vigil", "Sackcloth", "Mercer", "Redemption", "Sorrow", "Kneeler"},
    {"Bjornsson", "Axeholt", "Ironhelm", "Longship", "Fjordsen", "Hammerfell", "Oakenshield", "Stormhall", "Frostborn", "Wolfsbane", "Skullsplit", "Mead-Hall"}
  };

  /** A name nobody holds yet, in the manner of the faction. After a hundred tries a numeral is added. */
  static String name(int faction, Random rng, Predicate<String> taken) {
    int f = Math.clamp(faction, 0, FIRST.length - 1);
    String n = "";
    for (int i = 0; i < 100; i++) {
      n = FIRST[f][rng.nextInt(FIRST[f].length)] + " " + LAST[f][rng.nextInt(LAST[f].length)];
      if (!taken.test(n)) return n;
    }
    for (int k = 2; ; k++) if (!taken.test(n + " " + k)) return n + " " + k;
  }
}
