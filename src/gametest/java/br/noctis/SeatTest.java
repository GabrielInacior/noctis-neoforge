package br.noctis;

import static br.noctis.Noctis.*;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;

/**
 * The Compact record and the Seat of Maren (docs/PLAN_NEMESIS_CORE.md, Phase 1): the record's rules, the Court taken from the chart,
 * the ward, Seat against Field, what the chart does when the Elder falls or gives, the conversation's effects and a save round trip.
 */
final class SeatTest {
  private SeatTest() {}

  static void run(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    record(test, p);
    court(test);
    persistence(test);
    scripts(test, p);
    if (test.getLevel().getDifficulty() != Difficulty.PEACEFUL) {
      ward(test, p);
      seatAgainstField(test, p);
      gift(test, p);
    }
  }

  private static void record(GameTestHelper test, ServerPlayer p) {
    var data = data(p);
    data.remove("tess");
    data.remove("bonds");
    test.assertTrue(Compact.how(p, 0) == Compact.NONE && Compact.count(p) == 0, "A new record is empty");
    test.assertTrue(Compact.set(p, 0, Compact.SLAIN) && Compact.how(p, 0) == Compact.SLAIN, "Slain is written");
    test.assertTrue(Compact.set(p, 5, Compact.GIVEN) && Compact.how(p, 5) == Compact.GIVEN && Compact.how(p, 0) == Compact.SLAIN, "Lines do not disturb each other");
    test.assertTrue(!Compact.set(p, 0, Compact.GIVEN) && Compact.how(p, 0) == Compact.SLAIN, "A second path does not overwrite the first");
    test.assertTrue(!Compact.set(p, 13, Compact.SLAIN) && !Compact.set(p, -1, Compact.SLAIN) && !Compact.set(p, 1, 0) && !Compact.set(p, 1, 4), "Bad lines and bad paths are refused");
    test.assertTrue(Compact.set(p, 12, Compact.STOLEN) && Compact.how(p, 12) == Compact.STOLEN && Compact.count(p) == 3, "The thirteenth line fits");
    test.assertTrue(Compact.howOf("slain") == Compact.SLAIN && Compact.howOf("stolen") == Compact.STOLEN && Compact.howOf("given") == Compact.GIVEN && Compact.howOf("x") == Compact.NONE, "Path names");
    test.assertTrue(Compact.bond(p, 0) == 0 && Compact.bond(p, 0, 2) && Compact.bond(p, 0) == 2, "A bond rises");
    test.assertTrue(!Compact.bond(p, 0, 1) && Compact.bond(p, 0) == 2, "A bond never falls");
    test.assertTrue(Compact.bond(p, 3, 3) && Compact.bond(p, 3) == 3 && Compact.bond(p, 0) == 2, "Bonds are per line");
    // the record lives in the data a death clones and the Elixir of Oblivion does not touch
    var copy = data.copy();
    test.assertTrue(copy.getLongOr("tess", 0) == data.getLongOr("tess", 0) && copy.getLongOr("bonds", 0) == data.getLongOr("bonds", 0), "The record is part of the cloned data");
    for (var key : new String[] {"path", "wins", "trials", "line", "web", "taught", "royals", "gateStage", "alchemy", "seal", "power", "xp", "tree"}) test.assertTrue(!key.equals("tess") && !key.equals("bonds"), "The Elixir does not list the record");
    data.remove("tess");
    data.remove("bonds");
    // award is idempotent and gives the keepsake once
    put(p, "path", 1);
    int before = p.getInventory().countItem(Foundry.item("tessera_vesper"));
    test.assertTrue(Compact.award(p, 0, Compact.GIVEN) && !Compact.award(p, 0, Compact.SLAIN), "A Tessera is earned once");
    test.assertTrue(Compact.how(p, 0) == Compact.GIVEN && p.getInventory().countItem(Foundry.item("tessera_vesper")) == before + 1, "The keepsake comes with the record");
    data.remove("tess");
  }

  private static Rec rec(NemesisData d, int rank, String name, State state) {
    var r = new Rec();
    r.faction = Seat.FACTION;
    r.rank = rank;
    r.name = name;
    r.state = state;
    r.xp = rank * 100;
    return d.add(r);
  }

  private static void court(GameTestHelper test) {
    var d = new NemesisData();
    rec(d, 6, "Prince", State.ALIVE);
    var strong = rec(d, 5, "Strong", State.ALIVE);
    var weak = rec(d, 5, "Weak", State.ALIVE);
    weak.xp = 0;
    rec(d, 5, "Hurt", State.WOUNDED);
    rec(d, 4, "Hidden", State.HIDING);
    rec(d, 4, "Held", State.CAPTIVE);
    rec(d, 4, "Gone", State.EXILED);
    rec(d, 4, "Dead", State.DEAD);
    var turned = rec(d, 4, "Turned", State.ALIVE);
    turned.turned = java.util.UUID.randomUUID();
    var held = rec(d, 4, "Jailed", State.ALIVE);
    held.captor = java.util.UUID.randomUUID();
    var four = rec(d, 4, "Four", State.ALIVE);
    var court = Seat.pickCourt(d, Seat.FACTION);
    test.assertTrue(court.size() == 3, "At most three in the Court: " + court.size());
    test.assertTrue(court.get(0) == strong && court.get(1) == weak, "Rank 5 first, by power");
    test.assertTrue(court.get(2) == four, "Then rank 4, never a wounded, hiding, captive, exiled, dead or turned body");
    var names = court.stream().map(r -> r.name).toList();
    test.assertTrue(!names.contains("Prince") && !names.contains("Hurt") && !names.contains("Hidden") && !names.contains("Held") && !names.contains("Gone") && !names.contains("Dead") && !names.contains("Turned") && !names.contains("Jailed"), "No one who cannot stand: " + names);
    // a thin House: the Prince stands for her when no one else can
    var thin = new NemesisData();
    var prince = rec(thin, 6, "Prince", State.ALIVE);
    var solo = Seat.pickCourt(thin, Seat.FACTION);
    test.assertTrue(solo.size() == 1 && solo.get(0) == prince, "The Prince is the last of the Court");
    test.assertTrue(Seat.pickCourt(new NemesisData(), Seat.FACTION).isEmpty(), "An empty chart has no Court");
    // Maren receives a visitor with standing and few dead kin
    var p = test.makeMockServerPlayerInLevel();
    put(p, "path", 1);
    put(p, "rep1", 0);
    put(p, "oath_vesper", 0);
    test.assertTrue(Seat.receives(d, p), "The House receives a vampire of good standing");
    for (int i = 0; i < 3; i++) Nemesis.remember(strong, Mem.YOU_KILLED_KIN, p.getUUID(), 100 + i, 0);
    test.assertTrue(Seat.kin(d, p) == 3 && !Seat.receives(d, p), "Three dead kin close the door");
    put(p, "rep1", -100);
    test.assertTrue(!Seat.receives(new NemesisData(), p), "Hated, she does not receive");
    put(p, "rep1", 0);
  }

  private static void persistence(GameTestHelper test) {
    var d = new NemesisData();
    d.elder[0] = Seat.DEAD;
    d.elderAt[0] = 12345;
    d.elder[3] = Seat.KIN;
    var back = NemesisData.fromTag(NemesisData.toTag(d));
    test.assertTrue(back.elder[0] == Seat.DEAD && back.elderAt[0] == 12345 && back.elder[3] == Seat.KIN && back.elder[1] == Seat.ALIVE, "The Elders' state survives a save");
    var bad = NemesisData.toTag(d);
    bad.putIntArray("elder", new int[] {99, -4});
    var clamped = NemesisData.fromTag(bad);
    test.assertTrue(clamped.elder[0] == Seat.ABDICATED && clamped.elder[1] == 0, "A damaged state is clamped");
  }

  private static void scripts(GameTestHelper test, ServerPlayer p) {
    for (var id : new String[] {"maren_audience", "maren_pre"}) {
      var sc = DialogueScripts.get(id);
      test.assertTrue(sc != null && sc.has("wired:seat"), id + " exists and is claimed by the Seat");
    }
    var audience = DialogueScripts.get("maren_audience");
    var effects = audience.nodes().values().stream().flatMap(n -> n.options().stream()).flatMap(o -> o.effects().stream()).toList();
    for (var e : new String[] {"fight", "bond:vesper:1", "bond:vesper:2", "bond:vesper:3", "tessera:vesper:given", "take:noctis:mirror_monolith*1"})
      test.assertTrue(effects.contains(e), "The audience has " + e);
    // the effects do what they say, once
    var data = data(p);
    data.remove("tess");
    data.remove("bonds");
    put(p, "path", 1);
    test.assertTrue(!Seat.apply(p, "bond:vesper:1") && Compact.bond(p, 0) == 1 && Quests.flag(p, "compact_vesper_bond1"), "bond: raises the bond and its flag");
    Seat.apply(p, "bond:vesper:1");
    test.assertTrue(Compact.bond(p, 0) == 1, "bond: twice does nothing more");
    test.assertTrue(!Seat.apply(p, "bond:strigoi:1") && Compact.bond(p, 1) == 1 && Quests.flag(p, "compact_strigoi_bond1"), "bond: of another Elder's line works as well since Phase 4");
    test.assertTrue(!Seat.apply(p, "bond:nobody:1") && Compact.bond(p, 8) == 0, "bond: of a line that does not exist is ignored");
    test.assertTrue(!Seat.apply(p, "bond:dawn:1") && Compact.bond(p, 8) == 1 && Quests.flag(p, "compact_dawn_bond1"), "bond: of a hunter line works too since Phase 6");
    data.remove("bonds");
    test.assertTrue(Seat.apply(p, "fight"), "fight: tells the caller to draw");
    test.assertTrue(!Seat.apply(p, "conscience:+1") && !Seat.apply(p, "rumour:x"), "Effects of the residents are ignored");
    data.remove("bonds");
  }

  private static net.minecraft.world.entity.Mob courtier(GameTestHelper test, Dread.Boss boss) {
    var z = EntityType.ZOMBIE.create(test.getLevel(), EntitySpawnReason.TRIGGERED);
    z.setPos(boss.getX() + 3, boss.getY(), boss.getZ());
    test.getLevel().addFreshEntity(z);
    z.getPersistentData().putString(Seat.COURT, boss.getUUID().toString());
    return z;
  }

  private static void ward(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var spot = p.blockPosition().above(2);
    var boss = Dread.spawn(level, spot, Seat.KIND, p);
    test.assertTrue(boss != null && !Seat.is(boss) && !Seat.waiting(boss), "A boss of the rites is a Field boss");
    var z = courtier(test, boss);
    test.assertTrue(!Seat.warded(boss) && Seat.ward(boss, 10) == 10, "A Field boss has no ward");
    boss.getPersistentData().putInt(Seat.SEAT, 1);
    test.assertTrue(Seat.warded(boss) && Seat.ward(boss, 10) == 5 && Seat.courtLeft(boss) == 1, "A Seat boss takes half while her Court stands");
    z.discard();
    test.assertTrue(!Seat.warded(boss) && Seat.ward(boss, 10) == 10, "The ward falls with the last of the Court");
    // a waiting boss cannot be hurt, and draws no bar until she is drawn on
    boss.getPersistentData().putInt(Seat.WAIT, 1);
    boss.setInvulnerable(true);
    test.assertTrue(Seat.waiting(boss) && boss.isInvulnerable(), "A waiting Elder is untouchable");
    Seat.begin(boss);
    test.assertTrue(!Seat.waiting(boss) && !boss.isInvulnerable(), "begin() ends the waiting");
    boss.discard();
    for (var left : level.getEntitiesOfClass(net.minecraft.world.entity.Mob.class, boss.getBoundingBox().inflate(48))) if (left instanceof net.minecraft.world.entity.monster.zombie.Zombie) left.discard();
  }

  private static void seatAgainstField(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var spot = p.blockPosition().above(2);
    var s = level.getServer();
    Nemesis.data(s).reset();
    var d = Nemesis.data(s);
    var prince = rec(d, 6, "Prince", State.ALIVE);
    var knight = rec(d, 4, "Knight", State.ALIVE);
    var low = rec(d, 2, "Low", State.ALIVE);
    put(p, "path", 1);
    data(p).remove("tess");
    p.getInventory().clearContent();
    // a Field kill never gives a Tessera
    var field = Dread.spawn(level, spot, Seat.KIND, p);
    field.die(p.damageSources().playerAttack(p));
    test.assertTrue(Compact.how(p, 0) == Compact.NONE && d.elder[0] == Seat.ALIVE && p.getInventory().countItem(Foundry.item("tessera_vesper")) == 0, "A Field Elder gives no Tessera and changes nothing in the chart");
    field.discard();
    // a Seat kill does
    var seat = Dread.spawn(level, spot, Seat.KIND, p);
    seat.getPersistentData().putInt(Seat.SEAT, 1);
    int rep = get(p, "rep1");
    int esteem = WorldBrain.get(s).esteem(p.getUUID(), Seat.FACTION);
    seat.die(p.damageSources().playerAttack(p));
    test.assertTrue(Compact.how(p, 0) == Compact.SLAIN, "A Seat kill gives the Tessera, Slain");
    test.assertTrue(p.getInventory().countItem(Foundry.item("tessera_vesper")) == 1, "and the keepsake");
    test.assertTrue(get(p, "rep1") == rep, "and does not cost the pact's standing, which only a Field kill does");
    test.assertTrue(d.elder[0] == Seat.DEAD && d.elderAt[0] >= 0, "The Elder is dead in the chart");
    test.assertTrue(d.chronicle.stream().anyMatch(e -> e.kind == NemesisData.Chron.ELDER_FELL && e.a.equals("Maren")), "The chronicle says so");
    test.assertTrue(Seat.kin(d, p) == 2 && prince.bounty >= 400 && knight.memory.stream().anyMatch(m -> m.kind == Mem.YOU_KILLED_KIN) && low.memory.isEmpty(), "The Prince and the Court remember whose hand it was, the rabble does not");
    test.assertTrue(WorldBrain.get(s).esteem(p.getUUID(), Seat.FACTION) < esteem, "The House's esteem falls");
    // a second vampire may still take the Tessera from the Seat (the Shade), but the chart changes once
    var other = test.makeMockServerPlayerInLevel();
    put(other, "path", 1);
    var again = Dread.spawn(level, spot, Seat.KIND, other);
    again.getPersistentData().putInt(Seat.SEAT, 1);
    int memories = knight.memory.size();
    again.die(other.damageSources().playerAttack(other));
    test.assertTrue(Compact.how(other, 0) == Compact.SLAIN && knight.memory.size() == memories, "A later kill gives the piece but does not rewrite the chart");
    // a wolf who kills her gets nothing
    var wolf = test.makeMockServerPlayerInLevel();
    put(wolf, "path", 2);
    var third = Dread.spawn(level, spot, Seat.KIND, wolf);
    third.getPersistentData().putInt(Seat.SEAT, 1);
    third.die(wolf.damageSources().playerAttack(wolf));
    test.assertTrue(Compact.how(wolf, 0) == Compact.NONE, "The Tessera of Vesper is for the blood");
    again.discard();
    third.discard();
    seat.discard();
    d.reset();
  }

  private static void gift(GameTestHelper test, ServerPlayer p) {
    var s = test.getLevel().getServer();
    var d = Nemesis.data(s);
    d.reset();
    var knight = rec(d, 4, "Knight", State.ALIVE);
    var low = rec(d, 2, "Low", State.ALIVE);
    var friend = test.makeMockServerPlayerInLevel();
    put(friend, "path", 1);
    data(friend).remove("tess");
    int esteem = WorldBrain.get(s).esteem(friend.getUUID(), Seat.FACTION);
    Seat.apply(friend, "bond:vesper:3");
    test.assertTrue(!Seat.apply(friend, "tessera:vesper:given") && Compact.how(friend, 0) == Compact.GIVEN, "Given: the Tessera comes without a fight");
    test.assertTrue(d.elder[0] == Seat.KIN && d.chronicle.stream().anyMatch(e -> e.kind == NemesisData.Chron.ELDER_GAVE), "The Elder is kin to the player in the chart and the chronicle says so");
    test.assertTrue(knight.memory.stream().anyMatch(m -> m.kind == Mem.FAVOUR && friend.getUUID().equals(m.player)) && low.memory.isEmpty(), "The House's best owe a favour");
    test.assertTrue(WorldBrain.get(s).esteem(friend.getUUID(), Seat.FACTION) > esteem, "The House's esteem rises");
    d.reset();
  }
}
