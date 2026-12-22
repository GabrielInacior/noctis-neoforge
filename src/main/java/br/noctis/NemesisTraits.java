package br.noctis;

import java.util.Random;
import java.util.function.Predicate;

/**
 * The data of the Nemesis system that is text and tables (docs/NEMESIS.md sections 2 and 3): the rank names of each pact,
 * the twelve traits of each pact, and the pools of names. Common side, no client imports.
 *
 * <p>Ranks are named per pact (the nine factions share three vocabularies): 0 vampire Houses, 1 werewolf Packs, 2 hunter
 * Orders, the same index as {@link WorldBrain#bloc}. A trait has a perk, a flaw and a tell. Every perk has a counter the
 * player can prepare, every flaw is reachable through play, and the ones marked {@code ambient} change what the Nemesis
 * does outside combat. The first three traits of each pact are played by {@code RaidForces.champion} on the leaders of a
 * raid and by {@link NemesisBody} on every other body; the other nine are played by {@link NemesisBody}.
 */
final class NemesisTraits {
  private NemesisTraits() {}

  static final int COUNT = 12;

  /** The names of the ranks 1 to 6, by pact. */
  static final String[][] RANKS = {
    {T.n("Fledgling"), T.n("Blooded"), T.n("Reeve"), T.n("Primogen"), T.n("Elder"), T.n("Prince")},
    {T.n("Cub"), T.n("Hunter"), T.n("Packguard"), T.n("Packleader"), T.n("Alpha"), T.n("Ancestor")},
    {T.n("Initiate"), T.n("Brother"), T.n("Sergeant"), T.n("Captain"), T.n("Inquisitor"), T.n("Grand Master")}
  };

  /**
   * One trait. {@code weight} is indexed by rank - 1 and is how likely the trait is to be drawn for a Nemesis of that rank
   * (0 never). {@code excl} is a mask of the traits of the same pact it cannot live with (made symmetric below).
   */
  record Trait(String id, String name, String perk, String flaw, String tell, boolean ambient, int[] weight, int excl) {}

  private static int[] w(int low, int mid, int high) {
    return new int[] {low, low, mid, mid, high, high};
  }

  private static int bits(int... i) {
    int m = 0;
    for (int x : i) m |= 1 << x;
    return m;
  }

  /** The pool: three pacts of twelve. */
  static final Trait[][] POOL = {
    {
      new Trait("drinker", T.n("Blood-drinker"), T.n("Heals a quarter of the damage it deals."), T.n("Cannot heal while poisoned or withering."), T.n("Its wounds close while you watch."), false, w(3, 3, 2), 0),
      new Trait("stepper", T.n("Shadow-stepper"), T.n("Blinks behind its target every eight seconds."), T.n("Is dazed for two seconds after each blink."), T.n("A cold draught stirs the moment before it vanishes."), false, w(3, 3, 2), 0),
      new Trait("mist", T.n("Mist-born"), T.n("Wraps itself in blood mist and mends its wounds."), T.n("The mist burns away in sunlight and rain."), T.n("Red fog gathers at its feet."), false, w(2, 3, 3), 0),
      new Trait("hollow", T.n("Hollow-boned"), T.n("Takes half knockback."), T.n("Takes extra damage from frost."), T.n("It does not stagger when struck."), false, w(2, 3, 3), bits(4)),
      new Trait("unburnt", T.n("Unburnt"), T.n("Cannot be set alight."), T.n("Silver cuts it twice as deep."), T.n("Flames lick it and leave no mark."), false, w(1, 3, 3), bits(3)),
      new Trait("spymaster", T.n("Spymaster"), T.n("Knows where your haven lies and plans raids against it."), T.n("Its plans fail when its spies are caught."), T.n("Letters in its own hand are found on dead scouts."), true, w(0, 3, 3), 0),
      new Trait("coward", T.n("Coward"), T.n("Flees below a third of its health and returns healed in two days."), T.n("Leaves its guard to die and grows more afraid each time it runs."), T.n("Its guards stand a step nearer the door than it does."), true, w(4, 2, 0), bits(7)),
      new Trait("proud", T.n("Proud"), T.n("Strikes harder while it believes it is winning."), T.n("Rushes in recklessly when addressed by its own name."), T.n("It corrects anyone who gets its title wrong."), false, w(1, 3, 3), bits(6, 10)),
      new Trait("gluttonous", T.n("Gluttonous"), T.n("Grows stronger after every feeding."), T.n("Can be baited away from its post with a feast."), T.n("Its table is never empty."), true, w(2, 3, 2), 0),
      new Trait("thrallmaster", T.n("Thrall-master"), T.n("Brings two thralls to every fight."), T.n("Fights wildly when a thrall is freed."), T.n("Its servants wear its sigil on a collar."), false, w(1, 3, 3), 0),
      new Trait("veiled", T.n("Veiled"), T.n("Passes for an ordinary resident until it is struck."), T.n("A lantern or a sunlit window shows it for what it is."), T.n("Residents give it a wide berth."), true, w(2, 3, 2), bits(7)),
      new Trait("nightpledged", T.n("Night-pledged"), T.n("Hits a quarter harder in the dark."), T.n("Loses a third of its strength by day."), T.n("It is gone before sunrise."), false, w(3, 3, 2), 0)
    },
    {
      new Trait("berserker", T.n("Berserker"), T.n("Gains strength and speed below half health."), T.n("Strikes its own packmates when it is hurt badly."), T.n("There is foam on its muzzle after a fight."), false, w(3, 3, 2), 0),
      new Trait("packcaller", T.n("Pack-caller"), T.n("Howls for two runners at seventy and at forty percent health."), T.n("Loses its nerve when the runners are killed first."), T.n("It howls at the moon before a hunt."), false, w(3, 3, 2), bits(9)),
      new Trait("ironpelt", T.n("Iron-pelt"), T.n("Takes much less damage from blows."), T.n("Its pelt is no protection against fire."), T.n("Arrows rattle off its back."), false, w(2, 3, 3), 0),
      new Trait("moonbound", T.n("Moonbound"), T.n("Mends itself under the moon."), T.n("Is weak at noon."), T.n("It watches the sky before it fights."), false, w(2, 3, 3), 0),
      new Trait("snowrunner", T.n("Snow-runner"), T.n("Is never slowed on snow or ice."), T.n("Tires in heat and loses its speed in deserts and the Nether."), T.n("Its tracks vanish in the snow."), false, w(3, 2, 1), 0),
      new Trait("honourbound", T.n("Honour-bound"), T.n("Fears nothing and cannot be driven off."), T.n("Will not strike a player its pack has sworn a truce with."), T.n("It names its challenge before the first blow."), false, w(1, 3, 3), 0),
      new Trait("tracker", T.n("Tracker"), T.n("Follows your scent for days and always finds your last camp."), T.n("Rain and rotten flesh spoil the trail."), T.n("It sniffs at your old campfires."), true, w(2, 3, 2), 0),
      new Trait("denfather", T.n("Den-father"), T.n("Is stronger near its howl-stone."), T.n("Is weaker far from home."), T.n("It is never seen far from the stone."), true, w(0, 3, 3), bits(9)),
      new Trait("carrion", T.n("Carrion-eater"), T.n("Heals from any corpse close by."), T.n("Can be baited with rotten flesh."), T.n("It circles anything dead."), true, w(3, 2, 1), 0),
      new Trait("lonewolf", T.n("Lone wolf"), T.n("Hits a third harder when no packmate is near."), T.n("No reinforcement ever answers its call."), T.n("It walks the border alone."), false, w(2, 3, 1), bits(1, 7, 10)),
      new Trait("cubguard", T.n("Cub-guard"), T.n("Fights twice as hard to protect a younger packmate."), T.n("Can be lured away by hurting a cub."), T.n("Cubs follow it everywhere."), true, w(2, 3, 2), bits(9)),
      new Trait("longfanged", T.n("Long-fanged"), T.n("Its bite leaves a bleeding wound."), T.n("Its bite weakens when it has gone three days without a kill."), T.n("Its jaws are always red."), false, w(2, 3, 3), 0)
    },
    {
      new Trait("zealot", T.n("Zealot"), T.n("Sets its target alight while it can see it."), T.n("Its fervour fails when it loses sight of you."), T.n("It prays aloud while it fights."), false, w(3, 3, 2), bits(11)),
      new Trait("silversworn", T.n("Silver-sworn"), T.n("Its glare weakens shapeshifters and its blade cuts them deeper."), T.n("Its silver blade is dull against anything that is not a shapeshifter."), T.n("Its blade is wrapped in white cloth."), false, w(2, 3, 3), 0),
      new Trait("unyielding", T.n("Unyielding"), T.n("Shrugs off a share of every blow."), T.n("Its heavy plate slows it by a sixth."), T.n("Its armour is dented but never removed."), false, w(2, 3, 3), 0),
      new Trait("devout", T.n("Devout"), T.n("Mends itself within earshot of a bell."), T.n("Keeps a vigil at midnight, and can barely fight while it lasts."), T.n("A bell rings at dusk."), true, w(1, 3, 3), bits(11)),
      new Trait("trapper", T.n("Trapper"), T.n("Throws a snare that roots whoever is still inside it when it closes."), T.n("A ring glints on the ground before the snare closes. Step out of it."), T.n("Wire and cobweb hang from its belt."), true, w(3, 3, 1), 0),
      new Trait("marksman", T.n("Marksman"), T.n("Its bolts pierce shields and armour."), T.n("Fights a third weaker in close combat."), T.n("It always keeps a step back."), false, w(2, 3, 2), 0),
      new Trait("oathsworn", T.n("Oath-sworn"), T.n("Cannot be dominated or charmed."), T.n("Will not run, even beaten: it stays on its knees until you decide."), T.n("It quotes the articles of the Order."), false, w(2, 3, 3), bits(11)),
      new Trait("torchbearer", T.n("Torchbearer"), T.n("Its flares reveal invisible targets and bat forms."), T.n("It is blinded in the dark outside the light of its own flares."), T.n("It never travels without a torch."), false, w(3, 3, 1), 0),
      new Trait("gaoler", T.n("Gaoler"), T.n("Takes captives from the homes it raids."), T.n("Its keys open every cell: kill it and the captives walk free."), T.n("Keys jingle at its belt."), true, w(1, 3, 3), 0),
      new Trait("plaguedoctor", T.n("Plague-doctor"), T.n("Is immune to poison and cures its allies."), T.n("Mends allies only while it stands still."), T.n("A beaked mask hides its face."), false, w(1, 3, 3), 0),
      new Trait("drillmaster", T.n("Drillmaster"), T.n("Allies close to it deal a tenth more damage."), T.n("Its formation breaks and morale falls twice as hard when it is down."), T.n("It shouts the cadence at dawn."), false, w(0, 3, 3), 0),
      new Trait("venal", T.n("Venal"), T.n("Carries a hoard of silver."), T.n("Can be bought: hold three Silver Crowns and use them on it, and it stands aside for a day."), T.n("Its purse is heavier than its sword."), true, w(3, 2, 0), bits(0, 6))
    }
  };

  /** The symmetric exclusion mask of a trait. */
  static int excl(int bloc, int i) {
    int m = POOL[bloc][i].excl;
    for (int j = 0; j < COUNT; j++) if ((POOL[bloc][j].excl & (1 << i)) != 0) m |= 1 << j;
    return m;
  }

  /** The traits of a mask, as a list of indexes. */
  static int[] of(int mask) {
    int[] out = new int[Integer.bitCount(mask)];
    int k = 0;
    for (int i = 0; i < COUNT; i++) if ((mask & (1 << i)) != 0) out[k++] = i;
    return out;
  }

  /** How many traits a Nemesis of this rank draws: two, and a third from rank 3 up by chance (always from rank 5). */
  static int count(int rank, Random rng) {
    return rank >= 5 ? 3 : rank >= 3 ? 2 + rng.nextInt(2) : 2;
  }

  /**
   * Draws the traits of a new Nemesis by weight without replacement, never two that cannot live together. Returns the
   * mask. The draw uses only the random source it is given, so a seed gives the same Nemesis.
   */
  static int draw(int bloc, int rank, Random rng) {
    int want = count(rank, rng), mask = 0, banned = 0;
    for (int k = 0; k < want; k++) {
      int total = 0;
      for (int i = 0; i < COUNT; i++) if (((mask | banned) & (1 << i)) == 0) total += POOL[bloc][i].weight[rank - 1];
      if (total <= 0) break;
      int roll = rng.nextInt(total);
      for (int i = 0; i < COUNT; i++) {
        if (((mask | banned) & (1 << i)) != 0) continue;
        roll -= POOL[bloc][i].weight[rank - 1];
        if (roll < 0) {
          mask |= 1 << i;
          banned |= excl(bloc, i);
          break;
        }
      }
    }
    return mask;
  }

  /** The first of the three traits that RaidForces.champion codes (0 to 2) that the mask holds, or -1. */
  static int coded(int mask) {
    for (int i = 0; i < 3; i++) if ((mask & (1 << i)) != 0) return i;
    return -1;
  }

  // ------------------------------------------------------------------ names

  static final String[][] FIRST = {
    {"Valerian", "Isolde", "Cassian", "Seraphine", "Lucan", "Morwen", "Aurelio", "Ysolde", "Corvin", "Lucia", "Dorian", "Evander", "Narcissa", "Octavian"},
    {"Skaldra", "Hrolf", "Veyra", "Fenrik", "Ulfgar", "Sigrun", "Bjarn", "Ragna", "Torvald", "Hilda", "Gunnar", "Astrid", "Leif", "Yrsa"},
    {"Aldous", "Maren", "Edric", "Beatrix", "Tomas", "Ignatius", "Helena", "Gideon", "Isabeau", "Roland", "Sabine", "Anselm", "Cecily", "Matthias"}
  };
  static final String[][] LAST = {
    {"Dusk", "Vane", "Morrow", "Ash", "Thorne", "Veil", "Crane", "Black", "Nightwick", "Ravenscar", "Hollow", "Silvermere", "Blackwood", "Sable"},
    {"Ironpelt", "Bonecleaver", "Nightmane", "Redmaw", "Hollowhowl", "Coldpaw", "Stormhide", "Ashmane", "Frostjaw", "Greymantle", "Moonscar", "Bloodtooth", "Snowrunner", "Oakenfang"},
    {"Crane", "Voss", "Thorn", "Reld", "Hale", "Marsh", "Wren", "Ashworth", "Calloway", "Draycott", "Fenn", "Holloway", "Kestrel", "Varden"}
  };

  /** A name nobody holds yet (the predicate says who holds one). After a hundred tries a numeral is added. */
  static String name(int bloc, Random rng, Predicate<String> taken) {
    String n = "";
    for (int i = 0; i < 100; i++) {
      n = FIRST[bloc][rng.nextInt(FIRST[bloc].length)] + " " + LAST[bloc][rng.nextInt(LAST[bloc].length)];
      if (!taken.test(n)) return n;
    }
    for (int k = 2; ; k++) if (!taken.test(n + " " + k)) return n + " " + k;
  }
}
