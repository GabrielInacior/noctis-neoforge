package br.noctis;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import br.noctis.NemesisVerbs.Verb;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;

/**
 * Phases 2 to 4 of the Nemesis system: the body (look, size, health, traits in the fight), the rules of the roaming encounters, the
 * trophies, every verb on a beaten Nemesis, the ones that are turned, what the written scenes mean, and what the Clans screen is
 * allowed to tell a player.
 */
final class NemesisBodyTest {
  private NemesisBodyTest() {}

  static final long DAY = Nemesis.DAY;
  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[NemesisBodyTest] FAILED: {}", message);
    }
  }

  static void run(GameTestHelper test, ServerPlayer unused) {
    checks = 0;
    FAILED.clear();
    var s = test.getLevel().getServer();
    try {
      Nemesis.enabledOverride = true;
      Nemesis.speedOverride = 1.0;
      NemesisBody.encounters = false;
      look();
      traitMaths();
      appetite();
      stale();
      verbs();
      turning();
      informers();
      meanings();
      persistence();
      cards();
      openings();
      bodies(test);
      downed(test);
      rankUp(test);
      scenes();
      weaknesses(test);
      reasons();
      quirks(test);
      allyFalls(test);
      veiled(test);
      gaoler(test);
    } catch (RuntimeException e) {
      check(false, "The Nemesis body test threw " + e);
      LOG.error("[NemesisBodyTest] exception", e);
    } finally {
      Nemesis.enabledOverride = null;
      Nemesis.speedOverride = null;
      NemesisBody.encounters = true;
      NemesisBody.LIVE.clear();
      NemesisQuirks.VEILS.clear();
      NemesisBody.ROSE.clear();
      NemesisTalk.SESSIONS.clear();
      Nemesis.FIGHTS.clear();
      Nemesis.data(s).reset();
      WorldBrain.get(s).reset();
    }
    LOG.info("[NemesisBodyTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " Nemesis body checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  static Rec rec(NemesisData d, int f, int rank, int traits) {
    var n = Nemesis.create(d, f, rank, DAY, new Random(7L + f * 31L + rank));
    n.traits = traits;
    return n;
  }

  static void look() {
    var d = new NemesisData();
    var n = rec(d, 0, 4, 0b101);
    n.scars = 2;
    var look = NemesisBody.look(NemesisBody.title(n));
    check(look != null, "a Nemesis name carries its look");
    if (look != null) check(look[0] == 0 && look[1] == 4 && look[2] == 2 && look[3] == NemesisLook.seed(n) && (look[3] & 0xffff) == (n.seed & 0xffff) && look[4] == 0b101, "the look is faction, rank, scars, seed and traits");
    check(NemesisBody.look(net.minecraft.network.chat.Component.literal("Bob")) == null, "an ordinary name has no look");
    check(NemesisBody.look(net.minecraft.network.chat.Component.literal("x").withStyle(s -> s.withInsertion(NemesisBody.INSERT + "1:nope"))) == null, "a damaged look is no look");
    for (int rank = 1; rank <= 6; rank++) {
      n.rank = rank;
      float scale = NemesisBody.scale(n);
      check(scale >= .95f && scale <= 1.12f, "the size of rank " + rank + " stays between 0.95 and 1.12");
    }
  }

  static void traitMaths() {
    var d = new NemesisData();
    var night = rec(d, 0, 3, 1 << 11);
    check(Math.abs(NemesisBody.outgoing(night, false, false, false, false, 1, 1) - 1.25f) < .001f, "night-pledged hits a quarter harder in the dark");
    check(Math.abs(NemesisBody.outgoing(night, true, false, false, false, 1, 1) - .67f) < .001f, "night-pledged loses a third by day");
    var proud = rec(d, 0, 3, 1 << 7);
    check(NemesisBody.outgoing(proud, false, false, false, false, .9f, .4f) > 1, "the proud strike harder while winning");
    check(NemesisBody.outgoing(proud, false, false, false, false, .3f, .9f) == 1, "and not while losing");
    var hollow = rec(d, 0, 3, 1 << 3);
    check(NemesisBody.taken(hollow, false, false, true, false, false) == 1.5f, "frost finds the hollow-boned");
    var unburnt = rec(d, 0, 3, 1 << 4);
    check(NemesisBody.taken(unburnt, false, true, false, false, false) == 0, "fire does nothing to the unburnt");
    check(NemesisBody.taken(unburnt, false, false, false, false, true) == 2, "silver cuts the unburnt twice as deep");
    var lone = rec(d, 1, 3, 1 << 9);
    check(NemesisBody.outgoing(lone, false, false, false, true, 1, 1) > 1.3f, "a lone wolf hits a third harder alone");
    check(NemesisBody.outgoing(lone, false, false, false, false, 1, 1) == 1, "and not in company");
    var iron = rec(d, 1, 3, 1 << 2);
    check(NemesisBody.taken(iron, false, false, false, false, false) < 1, "iron-pelt shrugs off blows");
    check(NemesisBody.taken(iron, false, true, false, false, false) > 1, "and burns");
    var silver = rec(d, 2, 3, 1 << 1);
    check(NemesisBody.outgoing(silver, false, false, true, false, 1, 1) > 1.3f, "silver-sworn cuts shapeshifters deeper");
    check(NemesisBody.outgoing(silver, false, false, false, false, 1, 1) < 1, "and is dull against anybody else");
    var marks = rec(d, 2, 3, 1 << 5);
    check(NemesisBody.outgoing(marks, false, true, false, false, 1, 1) > 1, "a marksman's bolts hit harder");
    check(NemesisBody.outgoing(marks, false, false, false, false, 1, 1) < .7f, "a marksman is weak up close");
    var plate = rec(d, 2, 3, 1 << 2);
    check(Math.abs(NemesisBody.taken(plate, false, false, false, false, false) - .8f) < .001f, "the unyielding take a fifth less");
    var none = rec(d, 0, 3, 0);
    check(NemesisBody.outgoing(none, true, true, true, true, 1, 0) == 1 && NemesisBody.taken(none, false, true, true, true, true) == 1, "no traits, no factors");
  }

  static void appetite() {
    var d = new NemesisData();
    var p = UUID.randomUUID();
    var n = rec(d, 0, 2, 0);
    check(NemesisBody.rankCap(0) == 2 && NemesisBody.rankCap(5) == 2 && NemesisBody.rankCap(10) == 3 && NemesisBody.rankCap(20) == 4 && NemesisBody.rankCap(200) == 5, "the rank that may come follows the Blood Level and stops short of the head");
    check(NemesisBody.appetite(n, p, 4, 0, 0, false, 1, true) == 0, "nobody roams for a level 4 player");
    check(NemesisBody.appetite(n, p, 12, 0, 0, false, 1, true) > 0, "on its own ground it roams for a level 12 player");
    check(NemesisBody.appetite(n, p, 12, 1, 0, false, 1, true) == 0, "on somebody else's ground, with nothing between them, it stays home");
    check(NemesisBody.appetite(n, p, 5, -1, 0, false, 1, false) > 0, "a player who has never met one is found by a minor one of a rival pact");
    check(NemesisBody.appetite(n, p, 5, -1, 0, false, 0, false) == 0, "but not by one of their own pact");
    check(NemesisBody.appetite(rec(d, 0, 4, 0), p, 99, -1, 0, false, 1, false) == 0, "and not by a great one");
    check(NemesisBody.appetite(n, p, 12, 1, 4, false, 1, true) > 0, "a grudge brings it out");
    Nemesis.remember(n, Mem.KILLED_YOU, p, DAY, 0);
    check(NemesisBody.appetite(n, p, 5, 1, 0, false, 0, true) > 0, "unfinished business brings it out, whatever the pact");
    check(NemesisBody.appetite(n, p, 8, 1, 0, true, 1, true) == 0, "a truce keeps it home");
    check(NemesisBody.appetite(rec(d, 0, 3, 0), p, 7, 0, 7, false, 1, true) == 0, "a rank above what the level allows keeps it home");
    n.state = State.WOUNDED;
    check(NemesisBody.appetite(n, p, 30, 0, 7, false, 1, true) == 0, "a wounded one stays home");
    n.state = State.ALIVE;
    n.turned = p;
    check(NemesisBody.appetite(n, p, 30, 0, 7, false, 1, true) == 0, "a turned one does not hunt");
  }

  static void stale() {
    var d = new NemesisData();
    var p = UUID.randomUUID();
    var n = rec(d, 0, 2, 0);
    check(!NemesisBody.stale(n, p, DAY), "the first kill is fresh");
    Nemesis.remember(n, Mem.KILLED_YOU, p, DAY, 0);
    check(NemesisBody.stale(n, p, 2 * DAY), "a second kill inside three days is stale");
    check(!NemesisBody.stale(n, UUID.randomUUID(), 2 * DAY), "of the same player only");
    check(!NemesisBody.stale(n, p, 5 * DAY), "and fresh again after them");
  }

  static void verbs() {
    var p = UUID.randomUUID();
    var d = NemesisTest.one(41, 0);
    var spared = NemesisTest.top(d, 0, 3);
    int fear = spared.fear;
    check(NemesisVerbs.resolve(d, spared, Verb.SPARE, p, "tester", DAY, 5), "spare applies");
    check(spared.state == State.WOUNDED && spared.until == 3 * DAY, "a spared Nemesis lies low for two days");
    check(NemesisBody.remembers(spared, p, Mem.SPARED) && spared.knowledge(p) == 3, "it remembers and is known through");
    check(spared.fear == fear + 15, "it is a little afraid");

    var shamed = NemesisTest.top(d, 0, 4);
    int scars = shamed.scars;
    check(NemesisVerbs.resolve(d, shamed, Verb.HUMILIATE, p, "tester", DAY, 5), "humiliate applies");
    check(shamed.rank == 3 && shamed.scars == scars + 1, "it loses a rank and gains a scar");
    check(shamed.xp <= Nemesis.XP[3], "and the experience that would win the rank straight back");
    check(NemesisBody.remembers(shamed, p, Mem.HUMILIATED), "and remembers who did it");

    var bound = NemesisTest.top(d, 0, 2);
    check(NemesisVerbs.resolve(d, bound, Verb.CAPTURE, p, "tester", DAY, 5), "capture applies");
    check(bound.state == State.CAPTIVE && p.equals(bound.captor), "a captive is held by its captor");
    check(!NemesisVerbs.resolve(d, bound, Verb.CAPTURE, p, "tester", DAY, 5), "it cannot be captured twice");
    check(!NemesisVerbs.resolve(d, bound, Verb.RANSOM, UUID.randomUUID(), "thief", DAY, 5), "only the captor can ransom it");
    check(NemesisVerbs.resolve(d, bound, Verb.INTERROGATE, p, "tester", DAY, 5) && bound.knowledge(p) == 3, "questioning a captive completes its file");
    check(NemesisVerbs.resolve(d, bound, Verb.RANSOM, p, "tester", DAY, 5), "ransom applies");
    check(bound.captor == null && bound.state == State.WOUNDED && NemesisBody.remembers(bound, p, Mem.SPARED), "a ransomed one walks, and remembers it was let go");
    check(NemesisVerbs.ransomSilver(bound) == 4 * bound.rank, "the ransom grows with the rank");

    var mine = NemesisTest.top(d, 0, 5);
    mine.fear = 40;
    check(NemesisVerbs.resolve(d, mine, Verb.TURN, p, "tester", DAY, 5), "turn applies");
    check(p.equals(mine.turned) && mine.state == State.ALIVE && mine.fear == 0 && mine.state.seated(), "a turned one keeps its seat");
    check(Nemesis.leader(d, 0, 5, DAY, x -> false) != mine, "and is never offered to lead a raid");

    var dead = NemesisTest.top(d, 0, 6);
    check(NemesisVerbs.resolve(d, dead, Verb.EXECUTE, p, "tester", DAY, 5), "execute applies");
    check(dead.state == State.DEAD && dead.how == 1 && dead.by.equals("tester"), "an executed Nemesis is dead by the player's hand");
    check(!NemesisVerbs.resolve(d, dead, Verb.SPARE, p, "tester", DAY, 5), "nothing can be done to the dead");

    var out = NemesisTest.top(d, 0, 3);
    check(NemesisVerbs.resolve(d, out, Verb.DISMISS, p, "tester", DAY, 5), "dismiss applies");
    check(out.state == State.EXILED && out.defect == null && out.turned == null, "a dismissed one has no clan and no patron");
  }

  static void turning() {
    var d = new NemesisData();
    var p = UUID.randomUUID();
    var n = rec(d, 0, 3, 0);
    check(NemesisVerbs.cannotTurn(n, p, 0, 99) != null, "a mortal turns nobody");
    check(NemesisVerbs.cannotTurn(n, p, 1, 99) != null, "a stranger cannot be turned");
    Nemesis.know(n, p, 2);
    check(NemesisVerbs.cannotTurn(n, p, 1, NemesisVerbs.turnLevel(n) - 1) != null, "the Blood Level gates it");
    check(NemesisVerbs.cannotTurn(n, p, 1, NemesisVerbs.turnLevel(n)) == null, "a known one can be turned at the level");
    Nemesis.remember(n, Mem.BETRAYED, p, DAY, 0);
    check(NemesisVerbs.cannotTurn(n, p, 1, 99) != null, "not one the player betrayed");
    var head = rec(d, 0, 6, 0);
    Nemesis.know(head, p, 3);
    check(NemesisVerbs.cannotTurn(head, p, 1, 99) != null, "nobody owns the head of a clan");
    var sworn = rec(d, 2, 3, 1 << 6);
    Nemesis.know(sworn, p, 3);
    check(NemesisVerbs.cannotTurn(sworn, p, 3, 99) != null, "the oath-sworn cannot be turned");
  }

  static void informers() {
    var p = UUID.randomUUID();
    int found = 0, kept = 0;
    for (int i = 0; i < 600 && (found == 0 || kept == 0); i++) {
      var d = NemesisTest.one(9, 0);
      var n = NemesisTest.top(d, 0, 4);
      NemesisVerbs.resolve(d, n, Verb.TURN, p, "tester", DAY, 0);
      int before = 0;
      for (var o : d.fac[0]) before += o.knowledge(p);
      if (NemesisVerbs.dayOf(d, n, 2 * DAY, NemesisTest.dice(i))) {
        if (found++ == 0) check(n.state == State.EXILED && n.turned == null && p.equals(n.defect), "a turned one that is found out is exiled and runs to its player");
      } else if (kept++ == 0) {
        int after = 0;
        for (var o : d.fac[0]) after += o.knowledge(p);
        check(after == before + 1, "a day of an informer teaches the player one thing about its clan");
      }
    }
    check(found > 0 && kept > 0, "informers are sometimes found out and usually not");
    var d = new NemesisData();
    var n = rec(d, 0, 3, 0);
    check(NemesisVerbs.refuge(n) == null, "nobody to run to with no history");
    Nemesis.remember(n, Mem.SPARED, p, DAY, 0);
    check(p.equals(NemesisVerbs.refuge(n)), "driven out, it runs to whoever spared it");
    Nemesis.remember(n, Mem.HUMILIATED, p, 2 * DAY, 0);
    check(NemesisVerbs.refuge(n) == null, "but not to somebody who humiliated it afterwards");
    n.turned = p;
    check(NemesisVerbs.summonReady(n, DAY), "a turned one can be called");
    n.summoned = DAY;
    check(!NemesisVerbs.summonReady(n, DAY + 100) && NemesisVerbs.summonReady(n, 2 * DAY), "once a day");
  }

  static void meanings() {
    check(NemesisTalk.meaning(List.of("flag:nem_house_spared", "flag:spared_nemesis", "conscience:-3"), false) == Verb.SPARE, "a spared flag spares");
    check(NemesisTalk.meaning(List.of("flag:nem_pack_finished", "conscience:+2"), false) == Verb.EXECUTE, "a finished flag executes");
    check(NemesisTalk.meaning(List.of("flag:nem_house_ransomed", "give:noctis:silver_ingot*12"), true) == Verb.RANSOM, "a ransomed flag ransoms");
    check(NemesisTalk.meaning(List.of("flag:nem_house_thrall"), true) == Verb.TURN, "a thrall is turned");
    check(NemesisTalk.meaning(List.of("flag:nem_house_broken"), true) == Verb.TURN, "a broken captive is turned");
    check(NemesisTalk.meaning(List.of("flag:nem_order_turncoat", "quest.start:hunt"), false) == Verb.TURN, "a turncoat is turned");
    check(NemesisTalk.meaning(List.of("flag:nem_house_patron"), false) == Verb.TURN, "a patron's client is turned");
    check(NemesisTalk.meaning(List.of("flag:nem_order_absolved"), false) == Verb.DISMISS, "an absolved one leaves");
    check(NemesisTalk.meaning(List.of("flag:nem_house_insulted", "grudge:+2"), false) == null, "an insult decides nothing");
    check(NemesisTalk.meaning(List.of("conscience:+1"), false) == null, "a conscience step decides nothing");
  }

  static void persistence() {
    var d = new NemesisData();
    var n = rec(d, 1, 3, 0b11);
    n.captor = UUID.randomUUID();
    n.turned = UUID.randomUUID();
    n.defect = UUID.randomUUID();
    n.summoned = 123456;
    n.informed = 654321;
    CompoundTag saved = n.save();
    var back = Rec.load(saved);
    check(n.captor.equals(back.captor) && n.turned.equals(back.turned) && n.defect.equals(back.defect), "captor, patron and refuge survive a save");
    check(back.summoned == 123456 && back.informed == 654321, "the clocks of a turned Nemesis survive a save");
  }

  static void cards() {
    var d = new NemesisData();
    var p = UUID.randomUUID();
    var n = rec(d, 0, 3, 0b101);
    Nemesis.seen(n, 0, BlockPos.asLong(10, 64, 20), DAY);
    var card = NemesisNet.card(d, n, p, DAY, 0);
    check(card.knowledge() == 0 && !card.name().getString().contains(n.name), "a stranger has no name in the Clans screen");
    check(card.traits().isEmpty() && card.hidden() == 2 && card.mask() == 0 && card.where().getString().isEmpty(), "nor traits, nor a place");
    Nemesis.know(n, p, 1);
    Nemesis.remember(n, Mem.YOU_FLED, p, DAY, 0);
    card = NemesisNet.card(d, n, p, DAY, 0);
    check(card.name().getString().equals(n.name) && card.traits().isEmpty() && card.here() && card.x() == 10, "knowledge 1 gives the name and where it was seen");
    check(card.memories().size() == 1, "and what happened between the two");
    check(NemesisNet.card(d, n, UUID.randomUUID(), DAY, 0).memories().isEmpty(), "which nobody else is told");
    Nemesis.know(n, p, 2);
    card = NemesisNet.card(d, n, p, DAY, 0);
    check(card.traits().size() == 2 && card.traits().getFirst().flaw().getString().isEmpty(), "knowledge 2 gives the traits without their weaknesses");
    Nemesis.know(n, p, 3);
    card = NemesisNet.card(d, n, p, DAY, 0);
    check(!card.traits().getFirst().flaw().getString().isEmpty(), "knowledge 3 gives the weaknesses");
    var head = rec(d, 0, 6, 0);
    check(NemesisNet.card(d, head, p, DAY, 0).name().getString().equals(head.name), "the head of a clan is no secret");
  }

  static void openings() {
    var d = new NemesisData();
    var p = UUID.randomUUID();
    var n = rec(d, 0, 3, 0);
    check(NemesisTalk.opening(n, p).equals("meet"), "with nothing between them it introduces itself");
    Nemesis.remember(n, Mem.KILLED_YOU, p, DAY, 0);
    check(NemesisTalk.opening(n, p).equals("taunt"), "once it has killed the player it taunts");
    n.defect = p;
    check(NemesisTalk.opening(n, p).equals("defect"), "one that ran to the player asks for shelter");
    for (var kind : Mem.values()) {
      var r = rec(d, 1, 2, 0);
      Nemesis.remember(r, kind, p, DAY, 0);
      check(!NemesisBody.greeting(r, p).getString().isBlank(), "there is a line for " + kind);
    }
  }

  static void scenes() {
    for (var kind : new String[] {"meet", "taunt", "beg", "defect", "captive"})
      for (int bloc = 0; bloc < 3; bloc++) {
        var id = "nem_" + kind + "_" + NemesisTalk.tone(bloc);
        check(DialogueScripts.get(id) != null, "the scene " + id + " is loaded");
      }
  }

  static void bodies(GameTestHelper test) {
    var l = test.getLevel();
    var d = Nemesis.data(l.getServer());
    d.reset();
    int[] factions = {0, 1, 2};
    for (int f : factions)
      for (int rank : new int[] {1, 3, 5}) {
        var n = rec(d, f, rank, 0);
        Mob m = NemesisBody.spawn(l, n, test.absolutePos(new BlockPos(2, 2, 2)));
        check(m != null, "faction " + f + " rank " + rank + " has a body");
        if (m == null) continue;
        check(m.getUUID().equals(n.entity) && Nemesis.bodyOf(d, m) == n, "the body and the record know each other");
        check(Math.abs(m.getMaxHealth() - 30 * NemesisBody.HEALTH[rank]) < 1, "rank " + rank + " has the health of its rank");
        check(Math.abs(m.getAttributeValue(Attributes.SCALE) - NemesisBody.scale(n)) < .001, "rank " + rank + " has the size of its rank");
        check(NemesisBody.look(m.getCustomName()) != null, "the body's name carries its look");
        check(NemesisBody.LIVE.containsKey(m.getUUID()), "the body is being watched");
        NemesisBody.vanish(l, m);
        check(m.isRemoved() && n.entity == null && n.state == State.ALIVE, "a body that leaves takes nothing with it");
      }
    var n = rec(d, 0, 2, 0);
    var t = NemesisBody.trophy(n);
    check(t.is(Foundry.item("nemesis_signet")) && t.getHoverName().getString().contains(n.name), "a vampire leaves a signet with its name on it");
    check(NemesisBody.trophy(rec(d, 1, 2, 0)).is(Foundry.item("nemesis_claws")), "a wolf leaves its claws");
    check(NemesisBody.trophy(rec(d, 2, 2, 0)).is(Foundry.item("nemesis_badge")), "a hunter leaves its badge");
    var p = RaidTest.player(test, 20);
    p.getInventory().clearContent();
    check(NemesisBody.tributeSlot(p, 1) < 0, "no trophy, no trophy tribute");
    p.getInventory().add(t.copy());
    check(NemesisBody.tributeSlot(p, 0) < 0, "a House will not take the signet of a House");
    check(NemesisBody.tributeSlot(p, 1) >= 0, "a Pack takes it as tribute");
    p.getInventory().clearContent();
  }

  /**
   * A Nemesis is made from a fiend, and a fiend of a level-40 world can roll an Elite (about 4 percent) whose virtual health used to be
   * read as the base of the Nemesis's own rise: it came out dozens of times too tough, a hard blow no longer put it on its knees, and
   * the downed test failed about one run in twenty. Every second body here is made an Elite and dressed again, which is that same path.
   */
  static void kneelsEveryTime(GameTestHelper test) {
    var l = test.getLevel();
    var d = Nemesis.data(l.getServer());
    var p = RaidTest.player(test, 40);
    Noctis.put(p, "path", 1);
    double expected = 30 * NemesisBody.HEALTH[3] * Might.zone(40, Might.NEMESIS_HP_EASE, Might.NEMESIS_DMG_EASE)[0];
    for (int i = 0; i < 30; i++) {
      d.reset();
      var n = rec(d, 0, 3, 0);
      Mob m = NemesisBody.spawn(l, n, test.absolutePos(new BlockPos(2, 2, 2)));
      if (m == null) {
        check(false, "no body to bring down in round " + i);
        return;
      }
      if (i % 2 == 1) {
        Might.elite(m, 40, 0);
        m.getPersistentData().remove("noctisNemDressed");
        NemesisBody.dress(m, n);
      }
      check(Math.abs(Might.fullHealth(m) - expected) < 2 && m.getPersistentData().getIntOr("mightElite", 0) == 0, "round " + i + ": the body has the health of its rank, " + Might.fullHealth(m) + " against " + expected);
      m.invulnerableTime = 0;
      m.hurtServer(l, l.damageSources().playerAttack(p), m.getMaxHealth() * 4);
      check(m.isAlive() && NemesisVerbs.downed(m), "round " + i + ": a blow that would have killed it puts it on its knees");
      NemesisBody.vanish(l, m);
    }
    d.reset();
  }

  static void downed(GameTestHelper test) {
    kneelsEveryTime(test);
    var l = test.getLevel();
    var d = Nemesis.data(l.getServer());
    d.reset();
    var p = RaidTest.player(test, 40);
    Noctis.put(p, "path", 1);
    var n = rec(d, 0, 3, 0);
    Mob m = NemesisBody.spawn(l, n, test.absolutePos(new BlockPos(2, 2, 2)));
    if (m == null) {
      check(false, "no body to bring down");
      return;
    }
    var called = (Mob) net.minecraft.world.entity.EntityType.ZOMBIE.create(l, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    called.snapTo(m.getX() + 1, m.getY(), m.getZ(), 0, 0);
    called.setNoAi(true);
    l.addFreshEntity(called);
    NemesisBody.live(m).minions.add(called.getUUID());
    float max = m.getMaxHealth();
    m.invulnerableTime = 0;
    m.hurtServer(l, l.damageSources().playerAttack(p), 4);
    check(!NemesisVerbs.downed(m), "a scratch does not bring it down");
    m.invulnerableTime = 0;
    m.hurtServer(l, l.damageSources().playerAttack(p), max * 4);
    check(m.isAlive(), "a blow that would have killed it does not");
    check(NemesisVerbs.downed(m) && m.isNoAi(), "it is on its knees");
    check(called.isRemoved(), "and what it had called to its side is gone");
    check(p.getUUID().toString().equals(m.getPersistentData().getStringOr(NemesisVerbs.VICTOR, "")), "and it knows who put it there");
    float kneeling = m.getHealth();
    m.invulnerableTime = 0;
    m.hurtServer(l, l.damageSources().playerAttack(p), 50);
    check(m.isAlive() && m.getHealth() == kneeling, "nothing touches it while it kneels");
    check(NemesisVerbs.perform(p, n, Verb.SPARE, m, false), "it can be spared");
    check(m.isRemoved() && n.state == State.WOUNDED && n.entity == null, "a spared one walks away");
    var book = Quests.peek(p);
    check(book == null || !Quests.enabled() || book.ripples.stream().anyMatch(r -> r.id.equals("nemesis_returns")), "and is due to come back");

    var other = rec(d, 0, 2, 0);
    Mob b = NemesisBody.spawn(l, other, test.absolutePos(new BlockPos(3, 2, 2)));
    if (b != null) {
      p.getInventory().clearContent();
      check(!NemesisVerbs.perform(p, other, Verb.CAPTURE, b, false), "nobody is captured without a lead");
      p.getInventory().add(new ItemStack(net.minecraft.world.item.Items.LEAD));
      check(NemesisVerbs.perform(p, other, Verb.CAPTURE, b, false) && other.state == State.CAPTIVE, "with a lead they are");
      check(Quests.count(p, "minecraft:lead") == 0, "and the lead is used");
      check(NemesisVerbs.perform(p, other, Verb.EXECUTE, null, false) && other.state == State.DEAD, "a captive can be executed from its cell");
      check(Quests.count(p, "noctis:nemesis_signet") == 1, "and its trophy is put in the player's hands");
    }

    var friend = rec(d, 1, 2, 0);
    NemesisVerbs.resolve(d, friend, Verb.TURN, p.getUUID(), "tester", Nemesis.clock(d, l.getGameTime()), 0);
    Mob ally = NemesisVerbs.summon(p, friend);
    check(ally != null, "a turned Nemesis comes when it is called");
    if (ally != null) {
      float before = p.getHealth();
      p.invulnerableTime = 0;
      p.hurtServer(l, l.damageSources().mobAttack(ally), 3);
      check(p.getHealth() == before, "and cannot hurt the one it answers to");
      check(NemesisVerbs.summon(p, friend) == null, "and does not come twice in a day");
      NemesisBody.vanish(l, ally);
    }
    p.getInventory().clearContent();
  }

  static void weaknesses(GameTestHelper test) {
    var d = new NemesisData();
    var p = UUID.randomUUID();
    var n = rec(d, 0, 3, 0b101);
    check(!NemesisQuirks.found(n, p, 0), "no weakness is known to begin with");
    check(!NemesisQuirks.learn(d, n, p, 5), "a trait it does not have teaches nothing");
    check(NemesisQuirks.learn(d, n, p, 2) && NemesisQuirks.found(n, p, 2), "a weakness seen working is learned");
    check(!NemesisQuirks.learn(d, n, p, 2), "once");
    var card = NemesisNet.card(d, n, p, DAY, 0);
    check(card.knowledge() == 2 && card.traits().get(0).flaw().getString().isEmpty() && !card.traits().get(1).flaw().getString().isEmpty(), "the file shows the weakness that was found and keeps the other");
    check(NemesisNet.card(d, n, UUID.randomUUID(), DAY, 0).traits().isEmpty(), "what one player found, another has not");
    n.fed = 777;
    var back = Rec.load(n.save());
    check(NemesisQuirks.found(back, p, 2) && !NemesisQuirks.found(back, p, 0) && back.fed == 777, "found weaknesses and the last kill survive a save");
  }

  static void reasons() {
    var d = new NemesisData();
    var p = UUID.randomUUID();
    var seen = new java.util.HashSet<String>();
    for (var kind : Mem.values()) {
      var r = rec(d, 0, 2, 0);
      Nemesis.remember(r, kind, p, 5 * DAY, 0);
      var line = NemesisQuirks.why(r, p, -1, 0).getString();
      check(!line.isBlank() && seen.add(line), "there is its own reason for coming back after " + kind);
    }
    var n = rec(d, 0, 2, 0);
    check(seen.add(NemesisQuirks.why(n, p, 0, 0).getString()), "a reason for being on its ground");
    check(seen.add(NemesisQuirks.why(n, p, -1, 4).getString()), "a reason for a grudge");
    check(seen.add(NemesisQuirks.why(n, p, -1, 0).getString()), "a reason for plain curiosity");
    n.defect = p;
    check(seen.add(NemesisQuirks.why(n, p, -1, 0).getString()), "and for running to the player");
    check(NemesisQuirks.addresses("come out, Valerian!", "Valerian Dusk"), "a first name addresses it");
    check(NemesisQuirks.addresses("valerian dusk is a coward", "Valerian Dusk"), "so does the whole name");
    check(!NemesisQuirks.addresses("the dusk is long", "Valerian Dusk"), "an ordinary word does not");
    check(!NemesisQuirks.vigil(13000) && NemesisQuirks.vigil(18000) && NemesisQuirks.vigil(24000 * 3 + 18000) && !NemesisQuirks.vigil(20000), "the vigil is at midnight");
    var hungry = rec(d, 1, 3, 1 << 11);
    hungry.born = DAY;
    check(!NemesisBody.starving(hungry, 3 * DAY) && NemesisBody.starving(hungry, 5 * DAY), "three days without a kill is hunger");
    hungry.fed = 5 * DAY;
    check(!NemesisBody.starving(hungry, 6 * DAY), "and a kill ends it");
    for (var pool : NemesisTraits.POOL)
      for (var trait : pool) check(!trait.flaw().contains("token") && !trait.perk().contains("three more snares") && !trait.perk().contains("chapel"), trait.id() + " says what the code does");
  }

  static void quirks(GameTestHelper test) {
    var l = test.getLevel();
    var d = Nemesis.data(l.getServer());
    d.reset();
    var p = RaidTest.player(test, 40);
    var pos = test.absolutePos(new BlockPos(2, 2, 2));
    var n = rec(d, 0, 3, 1);
    Mob m = NemesisBody.spawn(l, n, pos);
    if (m == null) {
      check(false, "no blood-drinker");
      return;
    }
    m.setHealth(20);
    m.heal(5);
    check(m.getHealth() == 25, "a blood-drinker heals");
    NemesisBody.live(m).player = p.getUUID();
    m.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.WITHER, 400, 0));
    m.heal(5);
    check(m.getHealth() == 25, "and not while withering");
    NemesisBody.vanish(l, m);

    var iron = rec(d, 2, 3, 1 << 2);
    Mob plate = NemesisBody.spawn(l, iron, pos);
    if (plate != null) {
      var speed = plate.getAttribute(Attributes.MOVEMENT_SPEED);
      double slowed = speed.getBaseValue();
      NemesisBody.dress(plate, iron);
      check(speed.getBaseValue() == slowed && plate.getPersistentData().getIntOr("noctisNemPlate", 0) == 1, "the unyielding are slowed once");
      NemesisBody.vanish(l, plate);
    }

    var sworn = rec(d, 2, 3, 1 << 6);
    Mob s = NemesisBody.spawn(l, sworn, pos);
    if (s != null) {
      NemesisVerbs.down(l, s, sworn, p);
      NemesisVerbs.tickDowned(l, s, sworn, l.getGameTime() + NemesisVerbs.KNEEL + 100);
      check(!s.isRemoved() && NemesisVerbs.downed(s) && sworn.state == State.ALIVE, "the oath-sworn do not get up and run");
      NemesisBody.vanish(l, s);
    }
    var other = rec(d, 2, 3, 0);
    Mob o = NemesisBody.spawn(l, other, pos);
    if (o != null) {
      NemesisVerbs.down(l, o, other, p);
      NemesisVerbs.tickDowned(l, o, other, l.getGameTime() + NemesisVerbs.KNEEL + 100);
      check(o.isRemoved() && other.state == State.HIDING, "anybody else does");
    }

    var held = rec(d, 0, 3, 0);
    Mob h = NemesisBody.spawn(l, held, pos);
    if (h != null) {
      h.getPersistentData().putInt(NemesisBody.AMBIENT, 1);
      h.setTarget(p);
      check(h.getTarget() == null, "one that came looking does not attack before it has spoken");
      NemesisBody.live(h).parleyed = true;
      NemesisBody.live(h).graceUntil = l.getGameTime() + 40;
      h.setTarget(p);
      check(h.getTarget() == null, "nor in the two seconds after");
      p.getAbilities().invulnerable = false; // nothing targets an invulnerable player; the two holds above do not need one
      NemesisBody.live(h).graceUntil = 0;
      h.setTarget(p);
      check(h.getTarget() == p || p.isCreative(), "and then it does");
      NemesisBody.vanish(l, h);
    }
  }

  static void allyFalls(GameTestHelper test) {
    var l = test.getLevel();
    var d = Nemesis.data(l.getServer());
    d.reset();
    var p = RaidTest.player(test, 40);
    long now = Nemesis.clock(d, l.getGameTime());
    var n = rec(d, 0, 2, 0);
    n.turned = p.getUUID();
    Mob m = NemesisVerbs.summon(p, n);
    check(m != null, "a turned Nemesis answers the call");
    if (m == null) return;
    var zombie = (Mob) net.minecraft.world.entity.EntityType.ZOMBIE.create(l, net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    m.invulnerableTime = 0;
    m.hurtServer(l, l.damageSources().mobAttack(zombie), 100000);
    check(m.isRemoved(), "an ally a zombie would have killed leaves the field");
    check(n.state == State.WOUNDED && n.scars == 1 && p.getUUID().equals(n.turned), "it is wounded, scarred and still the player's");
    check(!NemesisVerbs.summonReady(n, now), "and cannot be called while wounded");
    n.state = State.ALIVE;
    check(!NemesisVerbs.summonReady(n, now + 2 * Nemesis.DAY) && NemesisVerbs.summonReady(n, now + NemesisVerbs.ALLY_REST), "nor before three days have passed");
    var lost = rec(d, 0, 2, 0);
    lost.turned = p.getUUID();
    Mob b = NemesisVerbs.summon(p, lost);
    if (b != null) {
      var rival = RaidTest.player(test, 40);
      b.invulnerableTime = 0;
      b.hurtServer(l, l.damageSources().playerAttack(rival), 100000);
      check(lost.state == State.DEAD, "another player can finish an ally");
    }
  }

  static void veiled(GameTestHelper test) {
    var l = test.getLevel();
    var d = Nemesis.data(l.getServer());
    d.reset();
    var p = RaidTest.player(test, 40);
    var n = rec(d, 0, 3, 1 << 10);
    Mob face = NemesisQuirks.veil(p, l, n, test.absolutePos(new BlockPos(2, 2, 2)));
    check(face instanceof Denizens.Denizen, "a Veiled Nemesis comes as a resident");
    if (face == null) return;
    check(NemesisBody.look(face.getCustomName()) == null && Nemesis.bodyOf(d, face) == null, "nothing about the resident says who it is");
    check(face.getUUID().equals(n.entity) && NemesisQuirks.VEILS.containsKey(face.getUUID()), "the record knows where it is");
    face.invulnerableTime = 0;
    face.hurtServer(l, l.damageSources().playerAttack(p), 6);
    check(face.isRemoved() && !NemesisQuirks.VEILS.containsKey(face.getUUID()), "a blow takes the face off");
    var body = NemesisBody.find(l.getServer(), n);
    check(body != null && Nemesis.bodyOf(d, body) == n && NemesisBody.look(body.getCustomName()) != null, "and the Nemesis stands there");
    if (body != null) NemesisBody.vanish(l, body);

    Mob again = NemesisQuirks.veil(p, l, n, test.absolutePos(new BlockPos(2, 2, 2)));
    if (again != null) {
      var out = NemesisQuirks.reveal(l, again, p, NemesisQuirks.Off.LIGHT);
      check(out != null && out.hasEffect(net.minecraft.world.effect.MobEffects.WEAKNESS), "one caught out by a light is caught weak");
      check(NemesisQuirks.found(n, p.getUUID(), 10), "and the player has learned why");
      if (out != null) NemesisBody.vanish(l, out);
    }
  }

  static void gaoler(GameTestHelper test) {
    var s = test.getLevel().getServer();
    var book = Raids.book(s.overworld());
    book.captives.clear();
    var who = UUID.randomUUID();
    book.captives.add(new Raids.Captive(who, 2, 0, 0, 64, 0, "Ana", 0));
    book.captives.add(new Raids.Captive(who, 2, 0, 9, 64, 9, "Rui", 0));
    book.captives.add(new Raids.Captive(who, 5, 0, 5, 64, 5, "Lia", 0));
    check(NemesisQuirks.release(s, 2) == 2, "the keys free everyone the faction holds");
    check(book.captives.size() == 1 && book.captives.getFirst().faction() == 5, "and nobody another faction holds");
    book.captives.clear();
  }

  static void rankUp(GameTestHelper test) {
    var s = test.getLevel().getServer();
    var d = Nemesis.data(s);
    d.reset();
    NemesisBody.ROSE.clear();
    var n = rec(d, 0, 2, 0);
    Nemesis.promote(d, n, 3, DAY, false);
    check(NemesisBody.ROSE.contains(n.id), "a promotion is queued for its sound");
    NemesisBody.announce(s, d);
    check(NemesisBody.ROSE.isEmpty(), "and announced once");
    Nemesis.promote(d, n, 2, DAY, false);
    check(NemesisBody.ROSE.isEmpty(), "a demotion is not a rank-up");
  }
}
