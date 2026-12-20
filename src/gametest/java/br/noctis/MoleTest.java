package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import br.noctis.NemesisVerbs.Verb;
import java.util.UUID;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;

/**
 * The Mole (docs/PLAN_NEMESIS_CORE.md, Phase 2): loyalty, suspicion and patronage on the chart, the deeds (supply, frame, Orders), the
 * rate at which a Mole is found out by rank, the save, and the heist at the Seat with the hunt that follows it.
 */
final class MoleTest {
  private MoleTest() {}

  static final long DAY = Nemesis.DAY;

  static void run(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
    patronage(test);
    loyalty(test);
    discovery(test);
    deeds(test, p);
    orders(test);
    persistence(test);
    if (test.getLevel().getDifficulty() != Difficulty.PEACEFUL) heist(test, p);
  }

  private static Rec rec(NemesisData d, int rank, String name, int xp) {
    var r = new Rec();
    r.faction = Seat.FACTION;
    r.rank = rank;
    r.name = name;
    r.xp = xp;
    return d.add(r);
  }

  private static Rec mole(NemesisData d, int rank, String name, UUID owner) {
    var r = rec(d, rank, name, Nemesis.XP[Math.min(6, rank + 1)]);
    Nemesis.know(r, owner, 3);
    NemesisVerbs.resolve(d, r, Verb.TURN, owner, "tester", DAY, 0);
    return r;
  }

  /** Forty points of power decide a contest that power alone would lose, and only while the loyalty holds. */
  private static void patronage(GameTestHelper test) {
    var owner = UUID.randomUUID();
    for (int loyalty : new int[] {60, 49}) {
      var d = new NemesisData();
      d.seeded[Seat.FACTION] = true;
      rec(d, 5, "Rival", 900);
      var m = mole(d, 5, "Mole", owner);
      m.xp = 900;
      var rival = d.find("Rival");
      rival.xp = 900;
      rival.scars = 5;
      m.loyalty = loyalty;
      double gap = Nemesis.power(rival) - Nemesis.power(m);
      // the Prince's seat is empty: one of the two takes it
      Nemesis.fill(d, Seat.FACTION, 3 * DAY);
      var prince = d.fac[Seat.FACTION].stream().filter(r -> r.rank == 6 && r.state.seated()).findFirst().orElse(null);
      test.assertTrue(prince != null, "The Prince's seat is never left empty");
      test.assertTrue(gap > 0 && gap < Mole.PATRONAGE, "The rival is stronger by less than the patronage: " + gap);
      if (loyalty >= Mole.STRONG) test.assertTrue(prince == m, "A loyal Mole beats a stronger rival to the seat above");
      else test.assertTrue(prince == rival, "A cold Mole does not: the patronage needs loyalty 50 (" + loyalty + ")");
    }
    test.assertTrue(Mole.bonus(new Rec()) == 0, "Nobody else has a patron");
  }

  /** Loyalty drifts with rank, falls with violence, rises with a supply, and under 20 the Mole sells. */
  private static void loyalty(GameTestHelper test) {
    var owner = UUID.randomUUID();
    var d = new NemesisData();
    var low = mole(d, 2, "Low", owner);
    var high = mole(d, 5, "High", owner);
    test.assertTrue(low.loyalty == Mole.START && high.loyalty == Mole.START && low.suspicion == 0, "A turned one starts at " + Mole.START);
    var never = new java.util.Random(1) {
      @Override
      public double nextDouble() {
        return .999;
      }
    };
    Mole.day(d, low, DAY, never);
    Mole.day(d, high, DAY, never);
    test.assertTrue(low.loyalty == Mole.START - 1 && high.loyalty == Mole.START - 2, "The higher the rank, the faster it cools: " + low.loyalty + ", " + high.loyalty);
    int before = high.loyalty;
    Mole.shaken(d, Seat.FACTION, owner, 8);
    test.assertTrue(high.loyalty == before - 8 && high.suspicion == Mole.SHAKEN_SUSPICION, "Violence against its clan cools it and draws eyes");
    Mole.shaken(d, Seat.FACTION, UUID.randomUUID(), 8);
    test.assertTrue(high.loyalty == before - 8, "Another player's violence is not its master's");
    high.loyalty = Mole.SELLS;
    test.assertTrue(Mole.day(d, high, 2 * DAY, never) == Mole.Day.SOLD, "Under " + Mole.SELLS + " it sells its master before the clan can find it");
    // killing one of its own clan through the engine shakes it
    var victim = rec(d, 3, "Victim", 200);
    int cool = low.loyalty;
    Nemesis.playerWon(d, victim, owner, "tester", 3 * DAY, 0, 0);
    test.assertTrue(low.loyalty < cool, "A kill in its clan costs loyalty");
    // dismissed or executed, nothing of the arrangement is left
    var gone = mole(d, 4, "Gone", owner);
    NemesisVerbs.resolve(d, gone, Verb.DISMISS, owner, "tester", 4 * DAY, 0);
    test.assertTrue(gone.turned == null && gone.loyalty == 0 && gone.orders == 0 && !Mole.is(gone), "A dismissed Mole is nobody's");
  }

  /** The daily chance of being found out follows the rank curve and is a risk, not a coin flip. */
  private static void discovery(GameTestHelper test) {
    var d = new NemesisData();
    var owner = UUID.randomUUID();
    int[] found = new int[7];
    int days = 20000;
    for (int rank = 1; rank <= 6; rank++) {
      var r = rec(d, rank, "R" + rank, 0);
      for (int i = 0; i < days; i++) {
        r.turned = owner;
        r.state = State.ALIVE;
        r.loyalty = 80;
        r.suspicion = 0;
        if (Mole.day(d, r, DAY, NemesisTest.dice(i * 7L + rank)) != Mole.Day.KEPT) found[rank]++;
      }
    }
    double lo = found[1] / (double) days, hi = found[6] / (double) days;
    test.assertTrue(lo > .02 && lo < .045, "A low rank is found out about 3 percent of days: " + lo);
    test.assertTrue(hi > .09 && hi < .13, "A Prince about 11 percent: " + hi);
    test.assertTrue(found[1] < found[4] && found[4] < found[6], "It rises with rank");
    var watched = rec(d, 4, "Watched", 0);
    watched.suspicion = 100;
    test.assertTrue(Mole.chance(watched) > Mole.FOUND[4] + .05, "Suspicion adds to it");
  }

  private static void deeds(GameTestHelper test, ServerPlayer p) {
    var d = new NemesisData();
    d.seeded[Seat.FACTION] = true;
    var owner = p.getUUID();
    p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
    var m = mole(d, 4, "Climber", owner);
    // frame: needs the seat above to be held, knowledge, and someone free to drive out
    test.assertTrue(Mole.cannotFrame(d, m, owner) != null, "A seat above that is not full has nobody to frame");
    rec(d, 5, "Above", 600);
    rec(d, 5, "Other", 600);
    // rank 5 has two seats: both are held, so the proof is possible
    test.assertTrue(Mole.cannotFrame(d, m, owner) == null, "A held seat above can be framed");
    m.known.put(owner, 2);
    test.assertTrue(Mole.cannotFrame(d, m, owner) != null, "It takes full knowledge of the Mole");
    m.known.put(owner, 3);
    var framed = Mole.frame(d, m, 5 * DAY);
    test.assertTrue(framed != null && framed.state == State.EXILED && framed.defect == null, "The one framed is driven out");
    test.assertTrue(d.chronicle.stream().anyMatch(e -> e.kind == Chron.FRAMED), "The chronicle tells it as a forged proof");
    test.assertTrue(m.suspicion >= Mole.FRAME_SUSPICION, "A forged proof draws eyes");
    test.assertTrue(Mole.cannotFrame(d, m, owner) != null, "With a vacancy above, no further proof is needed");
    // supply: once a day
    m.loyalty = 40;
    int xp = m.xp;
    p.getInventory().clearContent();
    boolean survival = !p.isCreative();
    if (survival) test.assertTrue(Mole.supply(p, m, 6 * DAY) != null, "Supply takes silver");
    p.getInventory().add(new net.minecraft.world.item.ItemStack(Foundry.item("silver_ingot"), 20));
    test.assertTrue(Mole.supply(p, m, 6 * DAY) == null && m.loyalty == 40 + Mole.SUPPLY_LOYALTY && m.xp > xp, "A supply feeds loyalty and experience");
    test.assertTrue(Mole.supply(p, m, 6 * DAY + 100) != null && (!survival || p.getInventory().countItem(Foundry.item("silver_ingot")) == 20 - Mole.SUPPLY_SILVER), "Only once a day, and the silver is not taken twice");
    test.assertTrue(Mole.supply(p, m, 7 * DAY + 1) == null, "The next day it works again");
    test.assertTrue(Mole.supply(test.makeMockServerPlayerInLevel(), m, 9 * DAY) != null, "Not somebody else's Mole");
    p.getInventory().clearContent();
    // the climb text names what is missing
    test.assertTrue(Mole.climb(d, m).getString().length() > 10, "The climb is told in words");
    // a climb: supply and a vacancy take it up a rank at the next tick of the chart
    m.xp = Nemesis.XP[5];
    Nemesis.fill(d, Seat.FACTION, 8 * DAY);
    test.assertTrue(m.rank == 5, "With the experience and an empty seat the Mole rises: " + m.rank);
  }

  private static void orders(GameTestHelper test) {
    var owner = UUID.randomUUID();
    var d = new NemesisData();
    var prince = mole(d, 5, "Prince", owner);
    test.assertTrue(Mole.cannotOrder(prince, owner, Mole.STAND) != null, "Only the head of a clan gives orders");
    prince.rank = 6;
    test.assertTrue(Mole.cannotOrder(prince, owner, Mole.STAND) == null && Mole.cannotOrder(prince, owner, Mole.OPEN) == null, "A loyal Prince takes both Orders");
    prince.faction = 99; // every real House has a Seat since Phase 6
    test.assertTrue(Mole.cannotOrder(prince, owner, Mole.OPEN) != null && Mole.cannotOrder(prince, owner, Mole.STAND) == null, "Only a House with a Seat can open one");
    prince.faction = Seat.FACTION;
    prince.loyalty = 30;
    test.assertTrue(Mole.cannotOrder(prince, owner, Mole.STAND) != null, "Thin loyalty will not risk an order");
    prince.loyalty = 70;
    test.assertTrue(!Mole.puppet(d, owner, Seat.FACTION) && !Mole.seatOpen(d, owner, Seat.FACTION), "No Order, no effect");
    test.assertTrue(Mole.toggle(prince, Mole.STAND) && Mole.puppet(d, owner, Seat.FACTION) && !Mole.puppet(d, UUID.randomUUID(), Seat.FACTION), "Standing down is for its own patron");
    test.assertTrue(Mole.toggle(prince, Mole.OPEN) && Mole.seatOpen(d, owner, Seat.FACTION), "The Seat opens");
    prince.loyalty = 40;
    test.assertTrue(!Mole.puppet(d, owner, Seat.FACTION) && !Mole.seatOpen(d, owner, Seat.FACTION), "Orders lapse when the loyalty does");
    prince.loyalty = 70;
    test.assertTrue(!Mole.toggle(prince, Mole.STAND) && !Mole.puppet(d, owner, Seat.FACTION), "An Order can be recalled");
    // the rank announced is remembered inside the Orders
    test.assertTrue(Mole.announced(prince) == 5, "The rank announced is kept in the record");
    Mole.announce(prince);
    test.assertTrue(Mole.announced(prince) == 6 && Mole.order(prince, Mole.OPEN), "Announcing a rank does not touch an Order");
  }

  private static void persistence(GameTestHelper test) {
    var owner = UUID.randomUUID();
    var d = new NemesisData();
    var m = mole(d, 4, "Saved", owner);
    m.loyalty = 77;
    m.suspicion = 31;
    m.orders |= Mole.STAND;
    m.gifted = 12345;
    var back = NemesisData.fromTag(NemesisData.toTag(d));
    var b = back.find("Saved");
    test.assertTrue(b != null && b.loyalty == 77 && b.suspicion == 31 && Mole.order(b, Mole.STAND) && b.gifted == 12345 && owner.equals(b.turned), "The Mole's numbers survive a save");
    var tag = NemesisData.toTag(d);
    var list = tag.getListOrEmpty("recs");
    ((net.minecraft.nbt.CompoundTag) list.get(0)).putIntArray("mole", new int[] {900, -5, -1});
    var clamped = NemesisData.fromTag(tag).find("Saved");
    test.assertTrue(clamped.loyalty == 100 && clamped.suspicion == 0 && clamped.orders == 0, "A damaged record is clamped");
  }

  /** The heist: the Court is sent home, she sleeps, the Tessera is lifted, the bell rings, she wakes, and she hunts the thief. */
  private static void heist(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var s = level.getServer();
    var d = Nemesis.data(s);
    d.reset();
    put(p, "path", 1);
    Noctis.data(p).remove("tess");
    Noctis.data(p).remove(Seat.HUNT);
    p.getInventory().clearContent();
    var prince = mole(d, 5, "Prince", p.getUUID());
    prince.rank = 6;
    prince.faction = Seat.FACTION;
    rec(d, 4, "Knight", 300);
    var spot = p.blockPosition().above(2);
    var boss = Dread.spawn(level, spot, Seat.KIND, p);
    // without the Order the manor is not asleep
    Seat.arrive(level, boss, p);
    test.assertTrue(Seat.waiting(boss) && !Seat.asleep(boss), "A closed Seat does not sleep");
    boss.getPersistentData().remove(Seat.WAIT);
    boss.getPersistentData().remove(Seat.SEAT);
    boss.getPersistentData().remove(Seat.SIEGE);
    boss.setInvulnerable(false);
    Mole.toggle(prince, Mole.OPEN);
    Seat.arrive(level, boss, p);
    test.assertTrue(Seat.asleep(boss) && Seat.waiting(boss) && boss.isInvulnerable(), "An open Seat finds her asleep and untouchable");
    test.assertTrue(Seat.courtLeft(boss) == 0 && !Seat.warded(boss), "and nobody of the Court at her side");
    // lifting it
    Seat.heist(p, boss);
    test.assertTrue(Compact.how(p, 0) == Compact.STOLEN && p.getInventory().countItem(Foundry.item("tessera_vesper")) == 1, "The Tessera is Stolen, with its keepsake");
    test.assertTrue(d.elder[0] == Seat.ROBBED && d.chronicle.stream().anyMatch(e -> e.kind == Chron.ELDER_ROBBED), "The Elder is Robbed in the chart and the chronicle");
    test.assertTrue(!Mole.order(prince, Mole.OPEN) && !Mole.seatOpen(d, p.getUUID(), 0), "The Prince's Order is spent");
    test.assertTrue(Noctis.data(p).getIntOr(Seat.HUNT, 0) == Seat.HUNT_NIGHTS, "She will hunt for seven nights");
    test.assertTrue(boss.getPersistentData().getIntOr(Seat.ALARM, 0) > boss.tickCount, "The alarm is set");
    test.assertTrue(Seat.alarm(boss, level) && Seat.asleep(boss), "She sleeps through the first moments of the bell");
    boss.tickCount += Seat.ALARM_TICKS + 1;
    test.assertTrue(!Seat.alarm(boss, level) && !Seat.asleep(boss) && !Seat.waiting(boss) && !boss.isInvulnerable(), "In ninety seconds she wakes");
    Seat.heist(p, boss);
    test.assertTrue(Compact.count(p) == 1, "A second lift gives nothing");
    // the hunt: a Field boss once a night, seven nights, and then the House is done
    boss.discard();
    Noctis.data(p).putLong(Seat.HUNT_NEXT, 0);
    Noctis.data(p).putInt(Seat.HUNT, 2);
    var guard = level.getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(96));
    for (var g : guard) g.discard();
    // the hunt needs somewhere to stand in front of the player: a floor of stone under the open air around them
    for (int dx = -30; dx <= 30; dx++)
      for (int dz = -30; dz <= 30; dz++) {
        var floor = p.blockPosition().offset(dx, -1, dz);
        level.setBlock(floor, net.minecraft.world.level.block.Blocks.STONE.defaultBlockState(), 2);
        level.setBlock(floor.above(), net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 2);
        level.setBlock(floor.above(2), net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 2);
      }
    test.assertTrue(Seat.hunt(p, level), "On the night she comes");
    var hunter = level.getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(96)).stream().findFirst().orElse(null);
    test.assertTrue(hunter != null, "a boss comes");
    test.assertTrue(!Seat.is(hunter), "a Field boss");
    test.assertTrue(Noctis.data(p).getIntOr(Seat.HUNT, 0) == 1, "and a night is spent: " + Noctis.data(p).getIntOr(Seat.HUNT, 0));
    test.assertTrue(!Seat.hunt(p, level), "Not twice in one night");
    hunter.discard();
    Noctis.data(p).putLong(Seat.HUNT_NEXT, 0);
    test.assertTrue(Seat.hunt(p, level) && d.elder[0] == Seat.SPENT, "The last night ends the chase in the chart");
    for (var g : level.getEntitiesOfClass(Dread.Boss.class, p.getBoundingBox().inflate(96))) g.discard();
    // killing the Robbed Elder in the Field ends the hunt and closes the chart
    d.elder[0] = Seat.ROBBED;
    Noctis.data(p).putInt(Seat.HUNT, 3);
    var field = Dread.spawn(level, spot, Seat.KIND, p);
    field.die(p.damageSources().playerAttack(p));
    test.assertTrue(d.elder[0] == Seat.DEAD && Noctis.data(p).getIntOr(Seat.HUNT, 0) == 0, "Killing the Robbed Elder ends the hunt and the Elder is dead in the chart");
    test.assertTrue(Compact.how(p, 0) == Compact.STOLEN, "and the Tessera stays Stolen: the first path is never overwritten");
    field.discard();
    // exposure: a Mole of rank 4 or more sends the Elder out for three nights
    d.reset();
    Noctis.data(p).remove(Seat.HUNT);
    var knight = mole(d, 4, "Knight", p.getUUID());
    Mole.exposed(s, d, p, knight, true, 9 * DAY);
    test.assertTrue(Noctis.data(p).getIntOr(Seat.HUNT, 0) == 3 && d.chronicle.stream().anyMatch(e -> e.kind == Chron.MOLE_FOUND && e.b.equals("sold")), "A Mole found out sends the Elder for three nights, and the chronicle says it sold");
    d.reset();
    Noctis.data(p).remove(Seat.HUNT);
    Noctis.data(p).remove("tess");
    p.getInventory().clearContent();
  }
}
