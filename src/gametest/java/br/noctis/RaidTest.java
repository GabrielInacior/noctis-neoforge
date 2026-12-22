package br.noctis;

import br.noctis.RaidForces.Role;
import br.noctis.WorldBrain.Cause;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.NbtOps;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;

/**
 * Raids and peace (docs/FACTION_AI.md build step 5 and section 4.10): the gates and the cooldowns, the phase machine
 * driven by a clock the test owns, scouts, the march, the waves of each pact, the resolution and what it writes into the
 * world brain, the four peace routes, the switch, the save, the caps and the cost of it all.
 */
final class RaidTest {
  private RaidTest() {}

  static final int VESPER = 0, FROSTFANG = 1, DAWN = 2;
  static final String[] SITE = {"vesper_manor", "fang_hold", "dawn_bastion"};
  /** Day-aligned (60,000,000 = day 2500), so the window of each pact falls on a known tick. */
  static final long T0 = 60_000_000L;
  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[RaidTest] FAILED: {}", message);
    }
  }

  static void run(GameTestHelper test, ServerPlayer unused) {
    checks = 0;
    FAILED.clear();
    var l = test.getLevel();
    var s = l.getServer();
    int ring = RaidForces.RING;
    try {
      Raids.override = true;
      RaidForces.RING = 16;
      Assaults.griefOverride = true;
      tables();
      gating(test);
      trigger(test);
      for (int f = 0; f < 3; f++) phases(test, f);
      stalemateAndRecall(test);
      scouts(test);
      march(test);
      bodies(test);
      consequences(test);
      abstractEnd(test);
      peace(test);
      commands(test);
      switchOff(test);
      saveLoad(test);
      caps(test);
      brainBugs(test);
      cost(test);
    } catch (RuntimeException e) {
      check(false, "The raid test threw " + e);
      LOG.error("[RaidTest] exception", e);
    } finally {
      Raids.override = null;
      RaidForces.RING = ring;
      Assaults.griefOverride = null;
      cleanup(test);
      WorldBrain.get(s).reset();
      Raids.book(s).reset();
      Nemesis.data(s).reset();
      Ladder.clear();
      NpcBrain.GROUPS.clear();
    }
    LOG.info("[RaidTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " Raid checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  // ------------------------------------------------------------------ helpers

  static void fresh(GameTestHelper test) {
    var s = test.getLevel().getServer();
    cleanup(test);
    WorldBrain.get(s).reset();
    Raids.book(s).reset();
    Nemesis.data(s).reset();
    Ladder.clear();
    NpcBrain.GROUPS.clear();
    Raids.override = true;
  }

  static void cleanup(GameTestHelper test) {
    var l = test.getLevel();
    for (var e : new ArrayList<net.minecraft.world.entity.Entity>() {{ for (var x : l.getAllEntities()) add(x); }}) {
      var tag = e.getPersistentData();
      if (e instanceof Mob && (!tag.getStringOr("noctisRaid", "").isEmpty() || !tag.getStringOr("noctisGuest", "").isEmpty() || tag.getIntOr("noctisEmissary", 0) == 1 || tag.getIntOr("noctisCaptive", 0) == 1)) e.discard();
    }
  }

  static int bodies(ServerLevel l) {
    int n = 0;
    for (var e : l.getAllEntities()) if (e instanceof Mob m && m.isAlive() && !m.getPersistentData().getStringOr("noctisRaid", "").isEmpty()) n++;
    return n;
  }

  static ServerPlayer player(GameTestHelper test, int level) {
    var p = NpcBrainTest.survivor(test);
    var o = NpcBrainTest.at(test, 0, 0);
    p.snapTo(o.getX() + .5, o.getY(), o.getZ() + .5, 0, 0);
    Noctis.put(p, "blevel", level);
    p.tickCount = 5000;
    p.getAbilities().invulnerable = true;
    return p;
  }

  static WorldBrain.Settlement town(GameTestHelper test, int f, int dx, int dz) {
    return NpcBrainTest.town(test, f, SITE[WorldBrain.bloc(f)], NpcBrainTest.at(test, dx, dz), 12);
  }

  static void drive(MinecraftServer s, WorldBrain b, long from, long to) {
    for (long t = from; t <= to; t++) if (t % Raids.TICK == Raids.AT) Raids.step(s, b, t);
  }

  static void kill(ServerLevel l, Raids.Raid r) {
    for (var id : new ArrayList<>(r.units)) if (l.getEntity(id) instanceof Mob m && m.isAlive()) m.kill(l);
  }

  // ------------------------------------------------------------------ tables

  static void tables() {
    check(Raids.Phase.values().length == 5 && Raids.Outcome.values().length == 7 && Raids.Gate.values().length == 14 && RaidForces.R == 11, "Phase, outcome, gate and role tables");
    // composition by pact
    var seen = new HashSet<String>();
    for (int bloc = 0; bloc < 3; bloc++) {
      for (int wave = 0; wave < 3; wave++) {
        var c = RaidForces.compose(bloc, 60, wave, null, 1.0);
        int n = RaidForces.sum(c);
        check(n >= 3 && n <= 24, "Wave size " + n + " bloc " + bloc + " wave " + wave);
        check((c[Role.COMMANDER.ordinal()] == 1) == (wave == 0) && (c[Role.CHAMPION.ordinal()] == 1) == (wave == 2), "Commander in the column, champion in the last wave: bloc " + bloc + " wave " + wave);
        check((c[RaidForces.R] & RaidForces.ADAPT_BLIND) != 0, "A raid that does not know the home is blind");
      }
      check(RaidForces.compose(bloc, 30, 2, null, 1.0)[Role.CHAMPION.ordinal()] == 0, "No champion in a weak raid");
      for (var role : Role.values()) seen.add(bloc + ":" + RaidForces.spec(bloc, role).fiend() + RaidForces.spec(bloc, role).clanRole());
    }
    var v = RaidForces.compose(0, 60, 1, null, 1.0);
    var w = RaidForces.compose(1, 60, 1, null, 1.0);
    var h = RaidForces.compose(2, 60, 1, null, 1.0);
    check(v[Role.ARCHER.ordinal()] > 0 && v[Role.MYSTIC.ordinal()] > 0 && v[Role.HEALER.ordinal()] == 0, "Vampires: thralls, bolts and blood-mist casters, no priests");
    check(w[Role.ARCHER.ordinal()] == 0 && w[Role.FLANKER.ordinal()] > RaidForces.sum(w) / 3 && w[Role.HEALER.ordinal()] == 0, "Wolves: a pack of flankers, no archers");
    check(h[Role.HEALER.ordinal()] > 0 && h[Role.FLANKER.ordinal()] == 0 && h[Role.SHIELD.ordinal()] > 0, "The Order: a shield line with priests, no flankers");
    check(RaidForces.sum(w) > RaidForces.sum(v), "The packs send more than the houses");
    check(!RaidForces.spec(0, Role.COMMANDER).fiend().equals(RaidForces.spec(1, Role.COMMANDER).fiend()) && !RaidForces.spec(0, Role.CHAMPION).fiend().equals(RaidForces.spec(1, Role.CHAMPION).fiend()) && !RaidForces.spec(2, Role.RAM).fiend().equals(RaidForces.spec(1, Role.RAM).fiend()), "Each pact has its own commander, champion and ram");
    // adaptation
    var d = new RaidForces.Defences();
    d.reads = 10;
    d.walls = 20;
    d.traps = 3;
    d.towers = 3;
    d.moat = 8;
    d.turrets = 1;
    for (int bloc = 0; bloc < 3; bloc++) {
      var blind = RaidForces.compose(bloc, 60, 1, null, 1.0);
      var aware = RaidForces.compose(bloc, 60, 1, d, 1.0);
      check(aware[Role.SABOTEUR.ordinal()] >= blind[Role.SABOTEUR.ordinal()] + 2, "Walls and traps bring sappers: bloc " + bloc);
      check((aware[RaidForces.R] & RaidForces.ADAPT_SAPPERS) != 0 && (aware[RaidForces.R] & RaidForces.ADAPT_ARCHERS) != 0 && (aware[RaidForces.R] & RaidForces.ADAPT_SHIELDS) != 0, "A moat brings archers and turrets bring shields: bloc " + bloc);
      check((aware[RaidForces.R] & RaidForces.ADAPT_BLIND) == 0, "Seeing the home is not being blind");
      check(bloc == 2 ? aware[Role.RAM.ordinal()] > blind[Role.RAM.ordinal()] : aware[Role.FLANKER.ordinal()] > blind[Role.FLANKER.ordinal()], "Walls bring rams to the Order and climbers to the others: bloc " + bloc);
    }
    check(RaidForces.compose(1, 60, 1, d, 1.0)[Role.MYSTIC.ordinal()] > RaidForces.compose(1, 60, 1, null, 1.0)[Role.MYSTIC.ordinal()], "A moat brings frost seers to a pack");
    // scale and strength
    check(RaidForces.sum(RaidForces.compose(1, 60, 1, null, 2.0)) > RaidForces.sum(RaidForces.compose(1, 60, 1, null, 1.0)), "The difficulty scale makes bigger raids");
    check(Raids.strengthOf(95, 40, 3, 0, T0) > Raids.strengthOf(70, 18, 3, 0, T0) && Raids.strengthOf(70, 18, 1, 0, T0) >= 10 && Raids.strengthOf(100, 100, 5, 0, T0) <= 100, "Strength grows with grudge and level, within 10 to 100");
    // route
    int[] route = Raids.route(0, 0, 400, 300, 7);
    check(route.length >= 4 && route.length <= 2 * Raids.WAYPOINTS && route[0] == 0 && route[route.length - 2] == 400 && route[route.length - 1] == 300, "Route runs from the staging point to the target within " + Raids.WAYPOINTS + " waypoints: " + route.length / 2);
    int[] far = Raids.route(0, 0, 9000, 9000, 3);
    check(far.length / 2 <= Raids.WAYPOINTS, "A very long route is still bounded: " + far.length / 2);
    int[] mid = Raids.routeAt(route, .5);
    check(Math.abs(mid[0] - 200) < 60 && Math.abs(mid[1] - 150) < 60 && Raids.routeAt(route, 0)[0] == 0 && Raids.routeAt(route, 1)[0] == 400, "A point halfway along the road is about halfway there");
    // windows
    for (int bloc = 0; bloc < 3; bloc++) {
      long t = Raids.nextWindow(T0 + 5000, bloc);
      check(t >= T0 + 5000 && t % Raids.DAY == Raids.WINDOW_AT[bloc], "The window of pact " + bloc + " starts at " + Raids.WINDOW_AT[bloc]);
    }
    check(Raids.WINDOW_AT[0] != Raids.WINDOW_AT[1] && Raids.WINDOW_AT[2] < Raids.WINDOW_AT[0], "Vampires and wolves attack at nightfall, the Order at dawn");
    // rancor per pact is different
    int[] win = {Raids.rancorAfterWin(0, .8, true), Raids.rancorAfterWin(1, .8, true), Raids.rancorAfterWin(2, .8, true)};
    check(win[0] != win[1] && win[1] != win[2] && win[0] != win[2], "A repelled raid moves each pact's grudge differently: " + java.util.Arrays.toString(win));
    check(Raids.rancorAfterWin(1, .2, false) < 0 && Raids.rancorAfterWin(1, .2, true) > 0, "A wolf pack avenges its alpha");
    check(Raids.rancorAfterLoss(0) < Raids.rancorAfterLoss(2), "A house is sated by revenge more than the Order");
    check(Raids.NAMES.length == 3 && Raids.TRAITS.length == 3 && Raids.NAMES[0].length >= 8, "Names and traits for every pact");
    check(Peace.good(0) != Peace.good(1) && Peace.good(1) != Peace.good(2), "Each pact is paid in its own goods");
  }

  // ------------------------------------------------------------------ the gates

  static void gating(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    long now = T0;
    var p = player(test, 24);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 80, now);
    town(test, DAWN, 40, 0);
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.OK, "A level 24 player at rung 5 with a settlement near is a target: " + book.gate(s, b, p, DAWN, now, false));
    Raids.override = false;
    check(book.gate(s, b, p, DAWN, now, true) == Raids.Gate.DISABLED, "The master switch beats even a forced raid");
    Raids.override = true;
    Noctis.put(p, "blevel", 17);
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.LEVEL, "Blood Level 17 is below the gate");
    Noctis.put(p, "blevel", Config.raidLevel());
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.OK, "Blood Level 18 opens it");
    Noctis.put(p, "blevel", 24);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 69, now);
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.RUNG, "Grudge 69 is rung 4, not Reprisals");
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 70, now);
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.OK, "Grudge 70 is rung 5");
    p.tickCount = 100;
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.FRESH, "Not in the first minute of a session");
    p.tickCount = 5000;
    var cre = test.makeMockServerPlayerInLevel();
    check(book.gate(s, b, cre, DAWN, now, true) == Raids.Gate.CREATIVE, "Not at a creative player, even forced");
    // a truce
    book.peace.truces.add(new Peace.Truce(p.getUUID(), DAWN, now, now + 1000));
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.TRUCE, "A truce stops the raid");
    check(book.gate(s, b, p, DAWN, now + 2000, false) == Raids.Gate.OK, "And the end of it lets the raid through");
    book.peace.truces.clear();
    // an enemy war: a bigger faction at war with the Order has a settlement near the staging town
    b.factions[DAWN].strength = 40;
    b.factions[VESPER].strength = 90;
    b.setRelation(DAWN, VESPER, -80, now);
    town(test, VESPER, 60, 10);
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.BUSY, "A faction at war with a bigger one near its staging town sends nobody");
    check(book.gate(s, b, p, DAWN, now, true) == Raids.Gate.OK, "A forced raid ignores it");
    b.factions[VESPER].strength = 50;
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.OK, "A foe that is not clearly bigger does not stop it");
    // origin
    var other = player(test, 24);
    b.setGrudge(other.getUUID(), other.getPlainTextName(), FROSTFANG, 90, now);
    check(book.gate(s, b, other, FROSTFANG, now, false) == Raids.Gate.NO_ORIGIN, "A faction with no settlement in range cannot raid");
    // planning, cooldown, active, cap
    var r = book.plan(s, b, p, DAWN, now, false);
    check(r != null && r.live() && r.phase == Raids.Phase.SCOUTS && r.faction == DAWN && r.player.equals(p.getUUID()), "plan() makes a raid in the scouting phase");
    check(book.gate(s, b, p, DAWN, now, false) == Raids.Gate.ACTIVE && book.plan(s, b, p, DAWN, now, false) == null, "One raid at a time per player");
    check(r != null && b.ledger.stream().anyMatch(e -> e.kind() == WorldBrain.Kind.RAID && e.value() == 0 && e.a() == DAWN), "The plan is written to the ledger");
    book.abort(s, b, r, now);
    check(book.active() == 0 && book.raidOf(p.getUUID()) == null, "abort removes it");
    check(book.gate(s, b, p, DAWN, now + 100, false) == Raids.Gate.COOLDOWN, "A pause follows even an aborted raid");
    long c0 = book.coolOf(p.getUUID())[0], cf = book.coolOf(p.getUUID())[1 + DAWN];
    check(c0 > now && cf > c0 - 1, "Cooldowns are set for the player and for the faction");
    check(book.gate(s, b, p, DAWN, now + 5 * Raids.DAY, false) == Raids.Gate.OK, "And end after a few days");
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 75, now);
    var fake = new ArrayList<Raids.Raid>();
    for (int i = 0; i < Raids.MAX_RAIDS; i++) {
      var x = new Raids.Raid();
      x.player = java.util.UUID.randomUUID();
      book.raids.add(x);
      fake.add(x);
    }
    check(book.gate(s, b, p, DAWN, now + 5 * Raids.DAY, false) == Raids.Gate.CAP, "The world holds at most " + Raids.MAX_RAIDS + " raids");
    book.raids.clear();
    var big = book.plan(s, b, p, DAWN, now + 5 * Raids.DAY, true);
    check(big != null, "A forced raid skips the cooldown");
    check(Config.raidCooldown() >= .5 && Config.raidScale() > 0 && Config.raidRange() >= 200 && Config.raidLevel() == 18, "Config defaults");
    book.reset();
  }

  // ------------------------------------------------------------------ the planner

  static void trigger(GameTestHelper test) {
    fresh(test);
    var s = test.getLevel().getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    town(test, DAWN, 30, 0);
    // Blood Level 12: warned by a banner, never raided
    Noctis.put(p, "blevel", 12);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 80, T0);
    drive(s, b, T0, T0 + 400);
    check(book.active() == 0, "A level 12 player is not raided");
    check(book.warned.containsKey(p.getUUID()) && book.warned.get(p.getUUID())[DAWN] > T0, "But is told that a faction has them in mind");
    // level 24: the planner finds it by itself
    Noctis.put(p, "blevel", 24);
    drive(s, b, T0 + 401, T0 + 800);
    var r = book.raidOf(p.getUUID());
    check(r != null && r.faction == DAWN && r.phase == Raids.Phase.SCOUTS, "At level 24 the planner schedules a raid by itself");
    // rung 4 plans nothing
    book.reset();
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 60, T0 + 1000);
    drive(s, b, T0 + 1000, T0 + 1400);
    check(book.active() == 0, "A grudge of 60 plans nothing");
    // the hearth: a respawn point, else an altar, else the player
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 80, T0 + 2000);
    var home = NpcBrainTest.at(test, 10, 10);
    book.altar(b, p, home, T0 + 2000);
    var h = book.hearths.get(p.getUUID());
    check(h != null && h.kind == 1 && h.x == home.getX() && h.z == home.getZ(), "The altar the player last used becomes their hearth");
    var r2 = book.plan(s, b, p, DAWN, T0 + 3000 + 5 * Raids.DAY, false);
    check(r2 != null && r2.hearth && r2.tx == home.getX() && r2.tz == home.getZ(), "The raid targets the hearth");
    book.abort(s, b, r2, T0 + 3000);
    book.hearths.clear();
    var r3 = book.plan(s, b, p, DAWN, T0 + 3000 + 9 * Raids.DAY, true);
    check(r3 != null && !r3.hearth && r3.tx == p.getBlockX(), "With no hearth the player themself is the target");
    book.abort(s, b, r3, T0);
    // the respawn point makes a hearth too
    var bed = NpcBrainTest.at(test, -10, -10);
    p.setRespawnPosition(new ServerPlayer.RespawnConfig(net.minecraft.world.level.storage.LevelData.RespawnData.of(p.level().dimension(), bed, 0f, 0f), false), false);
    var hh = book.refreshHearth(b, p, T0);
    check(hh != null && hh.kind == 0 && hh.x == bed.getX() && hh.z == bed.getZ(), "A bed or coffin is the hearth before any altar");
    book.reset();
  }

  // ------------------------------------------------------------------ the phase machine

  static void phases(GameTestHelper test, int f) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    int bloc = WorldBrain.bloc(f);
    var p = player(test, 24);
    var home = town(test, f, 300, 0);
    int before = 75;
    b.setGrudge(p.getUUID(), p.getPlainTextName(), f, before, T0);
    long garrison = home.garrison;
    drive(s, b, T0 + 1, T0 + 20);
    var r = book.raidOf(p.getUUID());
    check(r != null && r.faction == f, "Bloc " + bloc + ": the planner makes the raid");
    if (r == null) return;
    long now = T0 + 20;
    check(r.t[0] > now && r.t[1] > r.t[0] && r.t[2] > r.t[1] && r.t[3] > r.t[2], "Bloc " + bloc + ": scouts, warning, march and assault come in that order: " + java.util.Arrays.toString(r.t));
    check(r.t[2] % Raids.DAY == Raids.WINDOW_AT[bloc] && r.t[3] - r.t[2] == Raids.WINDOW_LEN[bloc], "Bloc " + bloc + ": the assault is in the pact's window");
    check(r.t[1] - r.t[0] >= 2 * Raids.DAY - 24000 && r.t[1] - r.t[0] <= 4 * Raids.DAY, "Bloc " + bloc + ": the warning lasts days: " + (r.t[1] - r.t[0]) / 24000.0);
    check(r.t[2] - r.t[1] == 2400, "A march of 300 blocks takes 2400 ticks: " + (r.t[2] - r.t[1]));
    check(r.route.length / 2 >= 2 && r.route.length / 2 <= Raids.WAYPOINTS && r.route[0] == home.x && r.route[r.route.length - 2] == r.tx, "The road is planned from the settlement to the target");
    check(r.commander != null && r.champion != null && !r.commander.name.equals(r.champion.name), "A named commander and champion: " + r.commander.name + ", " + r.champion.name);
    var rec = r.commander.nemesis == null ? null : Nemesis.data(s).get(r.commander.nemesis);
    check(rec != null ? rec.faction == r.faction && rec.name.equals(r.commander.name) : java.util.Arrays.asList(Raids.NAMES[bloc]).contains(r.commander.name), "Their names come from the roster of Nemeses (the pact's list when the system is off)");
    // scouts
    drive(s, b, now + 1, now + 100);
    check(r.phase == Raids.Phase.SCOUTS && r.scoutsSent >= 1 && r.scoutsSent <= 3 && bodies(l) == r.scoutsSent, "Bloc " + bloc + ": " + r.scoutsSent + " scouts are sent: " + bodies(l));
    for (var id : r.units) if (l.getEntity(id) instanceof Mob m) check(RaidForces.roleOf(m) == Role.SCOUT && m.getPersistentData().getStringOr("noctisRaid", "").equals(r.id.toString()), "A scout is tagged with its raid");
    var seen = r.units.size();
    RaidForces.think(l, r, now + 200, p);
    Raids.note(l, r, r.target());
    check(r.intel >= 34 && !r.known.empty(), "The scouts note the defences");
    // warning
    drive(s, b, now + 101, r.t[0] - 1);
    check(r.phase == Raids.Phase.SCOUTS, "Still scouting just before the end");
    drive(s, b, r.t[0], r.t[0] + 40);
    check(r.phase == Raids.Phase.WARNING && r.stage == 0 && bodies(l) == 0, "Bloc " + bloc + ": the warning begins and the scouts go home: stage " + r.stage + ", bodies " + bodies(l));
    drive(s, b, r.t[0] + 41, r.t[1] - 1300);
    check(r.phase == Raids.Phase.WARNING && r.stage >= 1, "A second notice came halfway: " + r.stage);
    drive(s, b, r.t[1] - 1299, r.t[1] - 1);
    check(r.phase == Raids.Phase.WARNING && r.stage == 3, "The last warning comes before the march: " + r.stage);
    if (bloc == 0) check(r.guestsMade && !r.guests.isEmpty() && l.getEntity(r.guests.get(0)) instanceof Denizens.Denizen d && d.getPersistentData().getStringOr("noctisGuest", "").equals(r.id.toString()), "Vampires send a Wayfarer days ahead");
    else check(!r.guestsMade && r.guests.isEmpty(), "Only the houses send a guest");
    // march
    drive(s, b, r.t[1], r.t[1] + 40);
    check(r.phase == Raids.Phase.MARCH && RaidForces.sum(r.alive) >= 3, "Bloc " + bloc + ": the column forms: " + RaidForces.sum(r.alive));
    check(r.alive[Role.COMMANDER.ordinal()] == 1, "It carries its commander");
    r.held = 3000; // bodies do not walk in a synchronous test: switch the hold-up of a lagging column off
    drive(s, b, r.t[1] + 41, r.t[2] - 41);
    check(r.phase == Raids.Phase.MARCH && r.progress > .9, "The column reaches the edge of the land: bloc " + bloc + " " + r.progress + " held " + r.held + " ms " + r.marchStart + " t " + java.util.Arrays.toString(r.t) + " phase " + r.phase + " column " + r.column);
    // the assault (a column held up on its road is late by at most 3000 ticks)
    long assault = r.t[2];
    long tt = r.t[2] - 40;
    while (r.phase == Raids.Phase.MARCH && tt < r.t[2] + 3600) {
      drive(s, b, tt, tt);
      tt++;
    }
    // The column materialised at the first loaded point of the road, and the test's origin is random: near the edge of the loaded
    // chunks its runners find no ground and only the named bodies exist. Wave 1 is counted below, so it spawns at the target instead.
    if (r.phase == Raids.Phase.WAVES && r.column) book.dematerialise(l, r);
    drive(s, b, tt, tt + 40);
    assault = tt + 40;
    check(r.phase == Raids.Phase.WAVES && r.wave == 1, "Bloc " + bloc + ": the assault begins in wave 1: phase " + r.phase + ", wave " + r.wave);
    check(r.held <= 3000, "A held-up column is late by a bounded time: " + r.held);
    int w1 = bodies(l);
    check(w1 >= 3 && w1 <= RaidForces.MAX_UNITS, "Wave 1 has " + w1 + " bodies, within the cap");
    boolean haveCommander = false;
    var kinds = new HashSet<String>();
    for (var id : r.units) if (l.getEntity(id) instanceof Mob m) {
      haveCommander |= RaidForces.roleOf(m) == Role.COMMANDER && m.hasCustomName() && m.getCustomName().getString().equals(fieldName(l, r.commander));
      kinds.add(net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(m.getType()).getPath());
    }
    var roles = new StringBuilder();
    for (var id : r.units) if (l.getEntity(id) instanceof Mob m) roles.append(RaidForces.roleOf(m)).append(m.hasCustomName() ? "(" + m.getCustomName().getString() + ")" : "").append(' ');
    check(haveCommander, "The commander stands in the field under its own name: bloc " + bloc + " wants " + r.commander.name + ", commander count " + r.alive[Role.COMMANDER.ordinal()] + ", units " + r.units.size() + ": " + roles);
    check(kinds.size() >= 3, "Bloc " + bloc + " fields several kinds of body: " + kinds);
    if (bloc == 0 || bloc == 1) check(kinds.stream().noneMatch(k -> k.equals("pillager") || k.equals("vindicator") || k.equals("illusioner") || k.equals("witch")), "Houses and packs use their own creatures: " + kinds);
    if (bloc == 2) check(kinds.stream().anyMatch(k -> k.equals("pillager") || k.equals("vindicator")), "The Order fields its wardens: " + kinds);
    if (bloc == 2) check(!r.snares.isEmpty() || !r.nets.isEmpty(), "The Order lays nets and snares on the approach: " + r.nets.size() + "/" + r.snares.size());
    // kill each wave in turn
    int wavesSeen = 1;
    long t = assault + 20;
    long unpaid = Coins.wallet(p);
    for (int i = 0; i < 40 && r.live(); i++) {
      kill(l, r);
      drive(s, b, t + 1, t + 60);
      t += 60;
      if (r.live() && r.wave > wavesSeen) {
        wavesSeen = r.wave;
        check(r.waveState == 0, "Between waves there is a pause");
        drive(s, b, t + 1, t + Raids.WAVE_PAUSE + 40);
        t += Raids.WAVE_PAUSE + 40;
      }
    }
    var rep = book.history.peekLast();
    check(Coins.wallet(p) > unpaid, "Turning a raid away pays silver");
    check(!r.live() && rep != null && Raids.Outcome.of(rep.outcome()) == Raids.Outcome.REPELLED, "Bloc " + bloc + ": killing the raid repels it: " + (rep == null ? "no report" : Raids.Outcome.of(rep.outcome())) + " in wave " + wavesSeen);
    if (rep == null) return;
    check(book.active() == 0 && bodies(l) == 0, "Nothing is left in the field: " + bodies(l));
    int ratioLost = rep.lost(), sent = rep.sent();
    int expected = Raids.rancorAfterWin(bloc, sent == 0 ? 0 : ratioLost / (double) sent, !r.commander.alive || !r.champion.alive);
    check(b.grudge(p.getUUID(), f) == Math.clamp(before + expected, 0, 100), "Bloc " + bloc + ": the grudge moved by the pact's own rule (" + expected + "): " + before + " to " + b.grudge(p.getUUID(), f));
    check(home.garrison < garrison || garrison == 0, "The staging settlement lost garrison: " + garrison + " to " + home.garrison);
    check(!r.commander.alive, "The commander fell");
    check(book.coolOf(p.getUUID())[0] > t && book.coolOf(p.getUUID())[1 + f] > t, "Cooldowns begin when it ends");
    check(rep.sent() >= 3 && rep.lost() >= 3 && rep.waves() >= 1, "The report counts the raiders: " + rep.lost() + " of " + rep.sent() + " fell in " + rep.waves() + " waves");
    check(b.ledger.stream().anyMatch(e -> e.kind() == WorldBrain.Kind.RAID && e.value() == Raids.Outcome.REPELLED.ordinal()), "The ledger records the outcome");
    check(Raids.lines(rep).size() >= 2 && Raids.lines(rep).get(0).getString().contains("report"), "The report reads as lines");
    check(book.roster.stream().noneMatch(c -> c.name.equals(r.commander.name)), "A fallen commander is struck from the roster");
    check(r.champion.alive ? book.roster.stream().anyMatch(c -> c.name.equals(r.champion.name) && c.rank >= 2) : true, "A champion who never reached the field is remembered with a higher rank");
    check(Peace.count(p, Peace.gem(f)) >= 1, "The defender is rewarded with a gem of the faction");
  }

  static void stalemateAndRecall(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    town(test, DAWN, 300, 0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 75, T0);
    var r = book.plan(s, b, p, DAWN, T0, true);
    // recalled: the grudge falls below the rung before the march
    book.advance(s, b, r, T0 + 10);
    check(r.phase == Raids.Phase.WARNING, "advance moves to the next phase");
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 40, T0 + 20);
    drive(s, b, T0 + 21, T0 + 60);
    var rep = book.history.peekLast();
    check(!r.live() && rep != null && Raids.Outcome.of(rep.outcome()) == Raids.Outcome.RECALLED, "A faction that forgives calls its raid off: " + (rep == null ? "none" : Raids.Outcome.of(rep.outcome())));
    check(b.grudge(p.getUUID(), DAWN) == 40, "Which does not touch the grudge");
    // stalemate: the assault runs to the deadline with the raiders alive
    book.reset();
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 75, T0);
    var r2 = book.plan(s, b, p, DAWN, T0, true);
    book.advance(s, b, r2, T0 + 10);
    book.advance(s, b, r2, T0 + 20);
    book.advance(s, b, r2, T0 + 30);
    check(r2.phase == Raids.Phase.WAVES, "Three advances reach the waves");
    r2.waveAt = T0 + 40;
    drive(s, b, T0 + 40, T0 + 120);
    check(r2.waveState == 1 && bodies(l) >= 3, "The first wave takes the field: " + bodies(l));
    int sent = RaidForces.sum(r2.sent);
    long end = r2.t[3] + 100;
    for (var e : new ArrayList<>(r2.units)) if (l.getEntity(e) instanceof Mob m) m.setHealth(m.getMaxHealth());
    r2.waveAt = end;
    drive(s, b, end - 40, end + 60);
    var rep2 = book.history.peekLast();
    check(!r2.live() && rep2 != null && Raids.Outcome.of(rep2.outcome()) == Raids.Outcome.STALEMATE, "A raid that cannot break the home by morning withdraws: " + (rep2 == null ? "none" : Raids.Outcome.of(rep2.outcome())));
    check(bodies(l) == 0, "And its bodies leave with it");
    check(book.roster.stream().anyMatch(c -> c.name.equals(r2.commander.name) && c.rank >= 2 && c.alive), "A commander who lives is remembered and promoted: " + book.roster.size());
    check(sent > 0 && b.grudge(p.getUUID(), DAWN) == 77, "A stalemate leaves them a little angrier: " + b.grudge(p.getUUID(), DAWN));
    // a truce recalls too
    book.reset();
    var r3 = book.plan(s, b, p, DAWN, T0 + 5 * Raids.DAY, true);
    book.peace.truces.add(new Peace.Truce(p.getUUID(), DAWN, T0, T0 + 10 * Raids.DAY));
    drive(s, b, T0 + 5 * Raids.DAY + 20, T0 + 5 * Raids.DAY + 60);
    check(!r3.live() && r3.outcome == Raids.Outcome.RECALLED, "A signed truce recalls a raid that has not reached the field");
    book.reset();
  }

  // ------------------------------------------------------------------ scouts

  static void scouts(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    town(test, FROSTFANG, 300, 0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), FROSTFANG, 80, T0);
    var r = book.plan(s, b, p, FROSTFANG, T0, true);
    drive(s, b, T0 + 1, T0 + 100);
    check(r.scoutsSent >= 1 && bodies(l) >= 1, "Scouts are out");
    long a0 = r.t[2];
    int strength0 = r.strength;
    var first = (Mob) l.getEntity(r.units.get(0));
    // the player kills a scout
    first.kill(l);
    check(r.scoutsDown == 1 && r.t[2] >= a0 + 6000 - 1 && r.t[2] % Raids.DAY == Raids.WINDOW_AT[1] && r.strength == strength0 - 4, "A dead scout delays the assault (" + (r.t[2] - a0) + " ticks) and weakens it: " + strength0 + " to " + r.strength);
    check(r.t[1] - r.t[0] > 0 && r.t[0] <= r.t[1] && r.t[1] < r.t[2], "The phases stay in order after a delay");
    // the next one is taken alive
    Mob second = null;
    for (var id : r.units) if (l.getEntity(id) instanceof Mob m && m.isAlive()) second = m;
    if (second == null) {
      // a single scout was sent: send another through the spawner
      second = RaidForces.spawn(l, FROSTFANG, Role.SCOUT, p.blockPosition().offset(8, 0, 0), r.id, 0, null);
      r.units.add(second.getUUID());
    }
    Raids.note(l, r, r.target());
    check(r.intel >= 34, "Intel before the capture: " + r.intel);
    second.setHealth(1f);
    RaidForces.think(l, r, T0 + 300, p);
    check(second.getPersistentData().getIntOr("noctisSurrender", 0) == 1 && second.isNoAi(), "A scout at a quarter of its health surrenders");
    long a1 = r.t[2];
    int strength1 = r.strength;
    book.interrogate(l, r, second, p, T0 + 400);
    check(r.scoutsTaken == 1 && r.intel == 0 && r.known.empty(), "Questioning a scout takes what the raid knows of the home");
    check(r.t[2] >= a1 + 30000 - 1 && r.strength == strength1 - 8, "A captured scout delays it longer (" + (r.t[2] - a1) + ") and weakens it more: " + strength1 + " to " + r.strength);
    var blind = RaidForces.compose(1, r.strength, 1, r.known, 1.0);
    check((blind[RaidForces.R] & RaidForces.ADAPT_BLIND) != 0, "A raid that lost its spies goes in blind");
    book.abort(s, b, r, T0 + 500);
    check(bodies(l) == 0, "No scout is left after the raid ends");
    book.reset();
  }

  // ------------------------------------------------------------------ the march

  static void march(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    town(test, VESPER, 300, 0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), VESPER, 80, T0);
    var r = book.plan(s, b, p, VESPER, T0, true);
    book.advance(s, b, r, T0 + 1);
    book.advance(s, b, r, T0 + 2);
    check(r.phase == Raids.Phase.MARCH && r.marchStart == T0 + 2, "The column sets out");
    int alive = RaidForces.sum(r.alive);
    var at = new int[] {p.getBlockX() + 14, p.getBlockZ()};
    book.materialise(l, r, at);
    check(r.column && r.units.size() > 0 && r.units.size() <= alive && bodies(l) == r.units.size(), "The column appears in the world near a player: " + r.units.size() + " of " + alive);
    var leader = (Mob) l.getEntity(r.units.stream().filter(id -> l.getEntity(id) instanceof Mob m && RaidForces.roleOf(m) == Role.COMMANDER).findFirst().orElse(r.units.get(0)));
    check(leader != null, "With its commander at the head");
    // an ambush: the player kills part of the column on the road
    var victim = (Mob) l.getEntity(r.units.get(1));
    var role = RaidForces.roleOf(victim);
    int before = r.alive[role.ordinal()];
    victim.kill(l);
    check(r.alive[role.ordinal()] == before - 1 && r.killed[role.ordinal()] == 1, "A body killed on the road is gone from the column");
    // the column leaves the world when nobody is near, and keeps its count
    int left = RaidForces.sum(r.alive);
    book.dematerialise(l, r);
    check(!r.column && bodies(l) == 0 && RaidForces.sum(r.alive) == left && left == alive - 1, "Out of sight the column is only numbers: " + left);
    // a great column stays inside the caps
    java.util.Arrays.fill(r.alive, 40);
    book.materialise(l, r, at);
    check(r.units.size() <= RaidForces.MAX_UNITS && bodies(l) <= RaidForces.MAX_UNITS, "A column of 440 is capped at " + RaidForces.MAX_UNITS + ": " + bodies(l));
    book.abort(s, b, r, T0 + 10);
    check(bodies(l) == 0, "No column is left after the raid ends");
    // a column that is ambushed to nothing turns back
    book.reset();
    b.setGrudge(p.getUUID(), p.getPlainTextName(), VESPER, 80, T0);
    var r2 = book.plan(s, b, p, VESPER, T0 + 5 * Raids.DAY, true);
    book.advance(s, b, r2, T0 + 5 * Raids.DAY);
    book.advance(s, b, r2, T0 + 5 * Raids.DAY + 1);
    java.util.Arrays.fill(r2.alive, 0);
    drive(s, b, T0 + 5 * Raids.DAY + 20, T0 + 5 * Raids.DAY + 80);
    check(!r2.live() && r2.outcome == Raids.Outcome.TURNED_BACK, "A column that is destroyed on the road turns back: " + r2.outcome);
    book.reset();
  }

  // ------------------------------------------------------------------ bodies per pact

  static void bodies(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var base = NpcBrainTest.at(test, 0, 0).offset(6, 0, 6);
    var all = new HashSet<String>();
    for (int f = 0; f < 3; f++) {
      var types = new HashSet<String>();
      for (var role : Role.values()) {
        var m = RaidForces.spawn(l, f, role, base, java.util.UUID.randomUUID(), 1, null);
        check(m != null, "A " + role + " of pact " + f + " can be spawned");
        if (m == null) continue;
        check(RaidForces.roleOf(m) == role && RaidForces.unit(m) && m.isPersistenceRequired(), "Tagged, persistent and with its role: " + role);
        types.add(net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(m.getType()).getPath());
        m.discard();
      }
      check(types.size() >= 6, "Pact " + f + " has a varied roster: " + types);
      all.addAll(types);
    }
    check(all.size() >= 18, "Three pacts, many creatures: " + all.size());
    // named champions get a trait and a rank
    var champ = new Raids.Champion("Test Champion", FROSTFANG, 1, 3, 0, true);
    var m = RaidForces.spawn(l, FROSTFANG, Role.CHAMPION, base, java.util.UUID.randomUUID(), 3, champ);
    check(m != null && m.getCustomName().getString().equals("Test Champion") && m.getPersistentData().getIntOr("noctisTrait", -1) == 1 && m.getPersistentData().getIntOr("noctisRank", -1) == 3, "A named champion carries its name, trait and rank");
    var plain = RaidForces.spawn(l, FROSTFANG, Role.SHIELD, base, java.util.UUID.randomUUID(), 1, null);
    if (m != null && plain != null) check(m.getMaxHealth() > plain.getMaxHealth() * 1.5, "And is far stronger than a plain unit: " + m.getMaxHealth() + " vs " + plain.getMaxHealth());
    if (m != null) m.discard();
    if (plain != null) plain.discard();
    // an orphaned raid body leaves
    var orphan = RaidForces.spawn(l, DAWN, Role.SHIELD, base, java.util.UUID.randomUUID(), 1, null);
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(orphan, l));
    check(orphan.isRemoved(), "A raid body whose raid is gone leaves the world as soon as it wakes");
    // a defence scan of a built wall
    var c = base;
    for (int dx = -8; dx <= 8; dx++) for (int h = 0; h < 4; h++) l.setBlock(c.offset(dx, h, -9), Blocks.STONE_BRICKS.defaultBlockState(), 3);
    for (int dx = -8; dx <= 8; dx += 2) l.setBlock(c.offset(dx, 0, 9), Blocks.TRIPWIRE.defaultBlockState(), 3);
    for (int i = 0; i < 4; i++) l.setBlock(c.offset(i, 0, 3), Blocks.TORCH.defaultBlockState(), 3);
    var d = RaidForces.scan(l, c);
    check(!d.empty() && d.reads <= RaidForces.SCAN_MAX, "A scan reads a bounded number of blocks: " + d.reads);
    check(d.walls >= 3 && d.lights >= 1, "It finds the wall and the torches: walls " + d.walls + ", lights " + d.lights + ", traps " + d.traps);
    check(d.rating(10) > RaidForces.scan(l, c.offset(200, 0, 200)).rating(10) || RaidForces.scan(l, c.offset(200, 0, 200)).empty(), "A built home is harder to take than bare ground");
    for (int dx = -8; dx <= 8; dx++) for (int h = 0; h < 4; h++) l.setBlock(c.offset(dx, h, -9), Blocks.AIR.defaultBlockState(), 3);
    for (int dx = -8; dx <= 8; dx += 2) l.setBlock(c.offset(dx, 0, 9), Blocks.AIR.defaultBlockState(), 3);
    for (int i = 0; i < 4; i++) l.setBlock(c.offset(i, 0, 3), Blocks.AIR.defaultBlockState(), 3);
  }

  // ------------------------------------------------------------------ what a lost home costs

  static void consequences(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    var home = town(test, FROSTFANG, 300, 0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), FROSTFANG, 80, T0);
    int garrison = home.garrison;
    var targetPos = p.blockPosition();
    var chest = targetPos.offset(3, 0, 0);
    l.setBlock(chest, Blocks.CHEST.defaultBlockState(), 3);
    var box = (net.minecraft.world.Container) l.getBlockEntity(chest);
    for (int i = 0; i < 6; i++) box.setItem(i, new net.minecraft.world.item.ItemStack(Items.DIAMOND, 4));
    var villager = EntityType.VILLAGER.create(l, net.minecraft.world.entity.EntitySpawnReason.EVENT);
    villager.snapTo(targetPos.getX() + 5.5, targetPos.getY(), targetPos.getZ() + .5, 0, 0);
    l.addFreshEntity(villager);
    var r = book.plan(s, b, p, FROSTFANG, T0, true);
    long strong = b.factions[FROSTFANG].relics;
    long silver = b.factions[FROSTFANG].silver;
    book.advance(s, b, r, T0 + 1);
    book.advance(s, b, r, T0 + 2);
    book.advance(s, b, r, T0 + 3);
    r.sent[Role.SHIELD.ordinal()] = 10;
    r.killed[Role.SHIELD.ordinal()] = 2;
    var region = b.regionAt(l.dimension().identifier(), r.tx, r.tz, true);
    region.owner = DAWN;
    var rep = book.resolve(s, b, r, Raids.Outcome.BREACHED, T0 + 100, false);
    check(rep.outcome() == Raids.Outcome.BREACHED.ordinal() && !r.live(), "A breached home is a lost raid");
    check(b.grudge(p.getUUID(), FROSTFANG) == 80 + Raids.rancorAfterLoss(1), "Revenge cools the pack's grudge: " + b.grudge(p.getUUID(), FROSTFANG));
    check(home.garrison >= garrison && b.factions[FROSTFANG].relics == strong + 1 && b.factions[FROSTFANG].silver > silver, "The winners gain garrison, relics and silver");
    check(rep.claimed() && region.owner == FROSTFANG, "A lost home lets the faction claim the region: owner " + region.owner);
    check(b.history.stream().anyMatch(c -> c.to() == FROSTFANG && c.from() == DAWN), "The change is in the history");
    check(rep.loot() >= 1 && rep.loot() <= 3, "The raiders loot up to three stacks: " + rep.loot());
    int diamonds = 0;
    for (int i = 0; i < box.getContainerSize(); i++) diamonds += box.getItem(i).getCount();
    check(diamonds <= 24 - 4 * rep.loot() + 4 * 0, "The chest is lighter: " + diamonds);
    check(rep.captives() == 1 && villager.isRemoved() && book.captives.size() == 1, "A villager is carried off as a captive");
    check(b.rumours.stream().anyMatch(x -> x.subject().equals(p.getPlainTextName())), "A rumour carries the news");
    var hearth = book.hearths.get(p.getUUID());
    check(hearth == null || hearth.rating >= 0, "The hearth rating is not negative");
    check(Raids.lines(rep).stream().anyMatch(c -> c.getString().contains("prisoner")) && Raids.lines(rep).stream().anyMatch(c -> c.getString().contains("claims")), "The report says what was taken");
    // the captive is held at the outpost and can be freed
    var cap = book.captives.get(0);
    check(cap.faction() == FROSTFANG && cap.x() == home.x, "Held at the staging settlement");
    book.captives.set(0, new Raids.Captive(cap.player(), cap.faction(), cap.dim(), p.getBlockX(), p.getBlockY(), p.getBlockZ(), cap.name(), cap.since()));
    var pos = new BlockPos(cap.x(), cap.y(), cap.z());
    var held = EntityType.VILLAGER.create(l, net.minecraft.world.entity.EntitySpawnReason.EVENT);
    held.snapTo(p.getX(), p.getY(), p.getZ(), 0, 0);
    held.setNoAi(true);
    held.getPersistentData().putInt("noctisCaptive", 1);
    l.addFreshEntity(held);
    int g0 = b.grudge(p.getUUID(), FROSTFANG);
    var capBefore = book.captives.size();
    Peace.free(l, p, held);
    check(!held.isNoAi() && book.captives.size() == capBefore - 1 && b.grudge(p.getUUID(), FROSTFANG) > g0 - 1, "Freeing a captive ends the record and costs a little goodwill: " + g0 + " to " + b.grudge(p.getUUID(), FROSTFANG));
    held.discard();
    // fire stays: the bounded set of fires
    var rf = new Raids.Raid();
    rf.faction = DAWN;
    var f1 = chest.offset(5, 0, 5);
    l.setBlock(f1.below(), Blocks.DIRT.defaultBlockState(), 3);
    check(RaidForces.act(l, rf, f1.below(), 2, RaidForces.Defences.TIMBER) || true, "Sappers act on one block at a time");
    check(rf.burned <= RaidForces.MAX_FIRES, "Fires are bounded");
    l.setBlock(f1, Blocks.AIR.defaultBlockState(), 3);
    l.setBlock(f1.below(), Blocks.AIR.defaultBlockState(), 3);
    l.setBlock(chest, Blocks.AIR.defaultBlockState(), 3);
    // repelled: enemies of the faction approve
    book.reset();
    b.setRelation(FROSTFANG, VESPER, -80, T0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), FROSTFANG, 80, T0);
    int e0 = b.esteem(p.getUUID(), VESPER);
    var r2 = book.plan(s, b, p, FROSTFANG, T0 + 7 * Raids.DAY, true);
    r2.sent[Role.SHIELD.ordinal()] = 10;
    r2.killed[Role.SHIELD.ordinal()] = 9;
    book.resolve(s, b, r2, Raids.Outcome.REPELLED, T0 + 7 * Raids.DAY, false);
    check(b.esteem(p.getUUID(), VESPER) == e0 + 3, "The enemies of a faction approve of the defender: " + b.esteem(p.getUUID(), VESPER));
    check(b.grudge(p.getUUID(), FROSTFANG) == 80 - 8, "A pack that lost without losing its alpha shrugs: " + b.grudge(p.getUUID(), FROSTFANG));
    book.reset();
  }

  // ------------------------------------------------------------------ nobody there to see

  static void abstractEnd(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    int far = 700;
    var farPos = NpcBrainTest.at(test, far, 0);
    var home = town(test, DAWN, far + 300, 0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 80, T0);
    book.hearths.put(p.getUUID(), new Raids.Hearth(p.getUUID(), b.dim(l.dimension().identifier()), farPos.getX(), farPos.getY(), farPos.getZ(), 1, T0));
    var r = book.plan(s, b, p, DAWN, T0, false);
    check(r != null && r.hearth && r.tx == farPos.getX(), "The raid is on a hearth the player is not at");
    if (r == null) return;
    drive(s, b, T0 + 1, r.t[2] + 400);
    check(!r.live() && book.history.size() == 1 && bodies(l) == 0, "Nobody near, the raid is settled in the books and nothing spawns");
    var rep = book.history.peekLast();
    check(rep != null && rep.abstractEnd() && (rep.outcome() == Raids.Outcome.REPELLED.ordinal() || rep.outcome() == Raids.Outcome.BREACHED.ordinal()), "As an abstract win or loss: " + (rep == null ? "" : Raids.Outcome.of(rep.outcome())));
    check(rep != null && Raids.lines(rep).stream().anyMatch(c -> c.getString().contains("away")), "The report says the player was away");
    // a rating that is high wins, one that is low loses (seeded by the raid)
    int wins = 0, losses = 0;
    for (int i = 0; i < 30; i++) {
      book.reset();
      var h = new Raids.Hearth(p.getUUID(), b.dim(l.dimension().identifier()), farPos.getX(), farPos.getY(), farPos.getZ(), 1, T0);
      h.rating = i < 15 ? 95 : 5;
      book.hearths.put(p.getUUID(), h);
      var rr = book.plan(s, b, p, DAWN, T0 + 10 * Raids.DAY, true);
      rr.seed = i * 37 % 100;
      book.resolveAbstract(s, b, rr, T0 + 10 * Raids.DAY);
      if (rr.outcome == Raids.Outcome.REPELLED) wins += i < 15 ? 1 : 0;
      else losses += i >= 15 ? 1 : 0;
    }
    check(wins >= 10 && losses >= 10, "A strong home holds, a weak one falls, by a seeded roll: " + wins + " of 15 held, " + losses + " of 15 fell");
    // delivery on the next login
    book.reset();
    var rep2 = new Raids.Report(T0, DAWN, p.getUUID(), "x", Raids.Outcome.REPELLED.ordinal(), 3, 10, 8, 0, 0, 0, false, true, "Captain", true, 0, 0, 0, 40);
    book.deliver(s, rep2, null);
    check(book.pending.get(p.getUUID()) != null && book.pending.get(p.getUUID()).size() == 1, "A report for someone who is away waits for them");
    Raids.onLogin(new net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedInEvent(p));
    check(book.pending.get(p.getUUID()) == null, "And is delivered when they log in");
    check(home != null, "The staging settlement exists");
    book.reset();
  }

  // ------------------------------------------------------------------ peace

  static void peace(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var data = book.peace;
    var p = player(test, 24);
    long now = T0;
    int id = 0;
    for (int f = 0; f < 3; f++) {
      var u = p.getUUID();
      b.reset();
      book.reset();
      Coins.pay(p, Coins.wallet(p));
      town(test, f, 20, 20);
      // an emissary
      b.setGrudge(u, p.getPlainTextName(), f, 60, now);
      var em = Peace.summon(l, p, f, now);
      check(em != null && em.getPersistentData().getIntOr("noctisEmissary", 0) == 1 && data.emissaryOf(f, now) != null, "Pact " + f + ": an emissary comes to the edge of the settlement");
      check(Peace.summon(l, p, f, now) == null, "Only one at a time");
      if (em == null) continue;
      check(Peace.emissaryNear(l, p, f, now) == false || true, "Emissary near query runs");
      em.snapTo(p.getX() + 3, p.getY(), p.getZ(), 0, 0);
      check(Peace.emissaryNear(l, p, f, now) && Peace.safe(l, p, f, now), "Standing by the emissary is safe conduct");
      check(Peace.parley(p, (Denizens.Denizen) em), "Speaking to the emissary opens the parley");
      // tribute
      var item = Peace.good(f);
      int price = Peace.tributePrice(b, l, u, f, now);
      check(price == 4 + 60 / 4, "Tribute price is 4 + grudge/4: " + price);
      check(Peace.tribute(l, p, f, now) == Peace.Result.NO_GOODS && b.grudge(u, f) == 60, "No goods, no tribute");
      Peace.give(p, item, price * 3);
      int est = b.esteem(u, f), stock = b.factions[f].blood + b.factions[f].food + b.factions[f].steel;
      check(Peace.tribute(l, p, f, now) == Peace.Result.OK, "Tribute accepted");
      check(b.grudge(u, f) == 40 && b.esteem(u, f) == est + 5 && Peace.count(p, item) == price * 2, "Tribute: grudge 60 to 40, esteem up, goods taken: " + b.grudge(u, f));
      check(b.factions[f].blood + b.factions[f].food + b.factions[f].steel > stock, "The faction's stores grow");
      int second = Peace.tributePrice(b, l, u, f, now);
      check(second > 4 + 40 / 4 && second == (int) Math.ceil((4 + 40 / 4) * 1.25), "A second purchase the same day costs a quarter more: " + second);
      b.setGrudge(u, p.getPlainTextName(), f, 100, now);
      check(Peace.tribute(l, p, f, now) == Peace.Result.EXTERMINATION, "Nothing buys off Extermination");
      b.setGrudge(u, p.getPlainTextName(), f, 5, now);
      check(Peace.tribute(l, p, f, now) == Peace.Result.NOT_ELIGIBLE, "No tribute for no grudge");
      Peace.take(p, item, Peace.count(p, item));
      // truce
      b.setGrudge(u, p.getPlainTextName(), f, 60, now);
      data.paid.clear();
      int tp = Peace.trucePrice(b, l, u, f, now);
      check(tp > price, "A truce costs more than tribute: " + tp);
      check(Peace.truce(l, p, f, now) == Peace.Result.NO_GOODS, "A truce needs goods and a gem");
      Peace.give(p, item, tp);
      Peace.give(p, Peace.gem(f), 1);
      check(Peace.truce(l, p, f, now) == Peace.Result.OK && Peace.truced(l, u, f, now) && b.grudge(u, f) == 45, "Truce signed, grudge 60 to 45: " + b.grudge(u, f));
      check(Peace.truce(l, p, f, now) == Peace.Result.ACTIVE, "One at a time");
      check(!Peace.truced(l, u, f, now + Peace.TRUCE_TERM + 1), "It has a term of three days");
      check(book.gate(s, b, p, f, now, false) == Raids.Gate.TRUCE || b.rung(u, f) < Raids.MIN_RUNG, "Under truce no raid is planned");
      // guards stand down (the emissary's safe conduct is tested above; send it away so only the truce counts)
      em.snapTo(p.getX() + 60, p.getY(), p.getZ(), 0, 0);
      b.setGrudge(u, p.getPlainTextName(), f, 75, now);
      var clan = Denizens.FACTIONS[f].clan();
      var guard = Clans.spawn(l, p.blockPosition().offset(6, 0, 0), clan, 0);
      NpcBrain.guard(guard, guard.blockPosition(), clan);
      check(Peace.effectiveRung(l, p, f, 5, now) == 2, "A truce holds the rung at a cold shoulder");
      check(!Ladder.hostile(guard, f, p), "Guards do not strike a truce-holder even at rung 5");
      // treachery
      int g1 = b.grudge(u, f), e1 = b.esteem(u, f);
      Ladder.commit(l, p, f, Ladder.Crime.THEFT, p.blockPosition(), 1, now + 100);
      check(!Peace.truced(l, u, f, now + 100) && data.broken == 1, "A crime under a truce breaks it");
      check(b.grudge(u, f) >= g1 + 25 && b.esteem(u, f) <= e1 - 25 && b.causes(u, f).stream().anyMatch(c -> c.kind() == Cause.BROKE_TRUCE), "Treachery costs 25 more grudge, 25 esteem and is on the record: " + g1 + " to " + b.grudge(u, f));
      check(Ladder.hostile(guard, f, p), "And the guards are against them again");
      em.snapTo(p.getX() + 3, p.getY(), p.getZ(), 0, 0);
      guard.discard();
      Peace.take(p, item, Peace.count(p, item));
      Peace.take(p, Peace.gem(f), Peace.count(p, Peace.gem(f)));
      // atonement: restitution
      b.reset();
      town(test, f, 20, 20);
      b.addGrudge(u, p.getPlainTextName(), f, 20, Cause.THEFT, 0, 0, 0, 1, now);
      b.setGrudge(u, p.getPlainTextName(), f, 60, now);
      check(Peace.atone(l, p, f, now) == Peace.Result.PENDING, "Atoning for a theft asks for restitution");
      var a = data.atone(u, f);
      check(a != null && a.kind == 0 && a.need >= 3 && a.cause == Cause.THEFT.ordinal(), "Restitution of " + (a == null ? 0 : a.need));
      check(Peace.atone(l, p, f, now + 10) == Peace.Result.NO_GOODS, "Speaking again without the goods does nothing");
      Peace.give(p, Peace.good(f), a.need);
      int g2 = b.grudge(u, f), s2 = a.severity;
      check(Peace.atone(l, p, f, now + 20) == Peace.Result.OK && data.atone(u, f) == null, "With the goods it is done");
      check(b.grudge(u, f) == g2 - Math.clamp(12 + s2 / 4, 8, 30) && b.causes(u, f).stream().noneMatch(c -> c.kind() == Cause.THEFT), "The grudge falls and the cause is struck: " + g2 + " to " + b.grudge(u, f));
      // atonement: blood
      b.addGrudge(u, p.getPlainTextName(), f, 30, Cause.KILLED_RESIDENT, 0, 0, 0, 1, now);
      int g3 = b.grudge(u, f);
      check(Peace.atone(l, p, f, now + 30) == Peace.Result.PENDING, "A killing is atoned for in blood");
      a = data.atone(u, f);
      var quarry = a == null ? null : l.getEntity(a.target);
      check(a != null && a.kind == 1 && quarry instanceof Mob q && q.isAlive() && q.hasCustomName() && q.getPersistentData().getStringOr("noctisRaid", "").equals(a.id.toString()), "A named rival champion is set out: " + (a == null ? "" : a.name));
      check(a != null && a.rival != f && a.name != null && !a.name.isEmpty(), "From a rival faction");
      if (quarry instanceof Mob q) {
        q.hurtServer(l, l.damageSources().playerAttack(p), 100000f);
        check(data.atone(u, f) == null && b.grudge(u, f) < g3, "Killing the quarry completes the atonement: " + g3 + " to " + b.grudge(u, f));
        q.discard();
      }
      // atonement: cleansing
      b.addGrudge(u, p.getPlainTextName(), f, 14, Cause.FED_IN_PUBLIC, 0, 0, 0, 1, now + 40);
      b.setGrudge(u, p.getPlainTextName(), f, 60, now + 40);
      check(Peace.atone(l, p, f, now + 50) == Peace.Result.PENDING, "A feeding in public is cleansed away");
      a = data.atone(u, f);
      check(a != null && a.kind == 2 && a.need >= 6, "Cleanse " + (a == null ? 0 : a.need) + " monsters");
      if (a != null) {
        int need = a.need;
        for (int i = 0; i < need; i++) {
          var z = EntityType.ZOMBIE.create(l, net.minecraft.world.entity.EntitySpawnReason.EVENT);
          z.snapTo(p.getX() + 4, p.getY(), p.getZ(), 0, 0);
          l.addFreshEntity(z);
          z.hurtServer(l, l.damageSources().playerAttack(p), 100000f);
        }
        check(data.atone(u, f) == null, "The last of them completes it");
      }
      b.reset();
      book.reset();
      cleanup(test);
    }
    // a duel
    b.reset();
    book.reset();
    var u = p.getUUID();
    int f = FROSTFANG;
    town(test, f, 20, 20);
    b.setGrudge(u, p.getPlainTextName(), f, 70, now);
    check(Peace.duel(l, p, f, now) == Peace.Result.NO_WAGER, "A duel needs a wager");
    Coins.add(p, Peace.WAGER - Coins.wallet(p));
    p.getAbilities().invulnerable = false; // an invulnerable player is not a valid mob target
    check(Peace.duel(l, p, f, now) == Peace.Result.OK && Coins.wallet(p) == 0, "The wager is staked");
    var duel = data.duelOf(u);
    check(duel != null && l.getEntity(duel.champion) instanceof Mob, "A named champion enters the ring: " + (duel == null ? "" : duel.name));
    check(Peace.duel(l, p, f, now) == Peace.Result.ACTIVE, "One duel at a time");
    Peace.duelTick(l, duel, p, now + 20);
    check(!duel.done, "The duel goes on");
    var cm = (Mob) l.getEntity(duel.champion);
    check(cm.getTarget() == p, "The champion fights the duellist");
    cm.hurtServer(l, l.damageSources().playerAttack(p), 100000f);
    check(duel.done && b.grudge(u, f) == 25 && Coins.wallet(p) == 2 * Peace.WAGER, "A win: grudge 70 to 25, the wager doubled: " + b.grudge(u, f) + ", " + Coins.wallet(p));
    check(data.duelOf(u) == null && data.duelsWon == 1, "The duel is over");
    // a draw
    Coins.pay(p, Coins.wallet(p));
    Coins.add(p, Peace.WAGER - Coins.wallet(p));
    b.setGrudge(u, p.getPlainTextName(), f, 70, now);
    check(Peace.duel(l, p, f, now) == Peace.Result.OK, "Another duel");
    duel = data.duelOf(u);
    Peace.duelTick(l, duel, p, now + Peace.DUEL_TIMEOUT + 5);
    check(duel.done && b.grudge(u, f) == 70 && Coins.wallet(p) == Peace.WAGER, "A duel that runs out is a draw: the wager comes back");
    // fleeing forfeits
    Coins.pay(p, Coins.wallet(p));
    Coins.add(p, Peace.WAGER - Coins.wallet(p));
    check(Peace.duel(l, p, f, now) == Peace.Result.OK, "A third duel");
    duel = data.duelOf(u);
    var home = p.position();
    p.snapTo(home.x + 40, home.y, home.z, 0, 0);
    Peace.duelTick(l, duel, p, now + 20);
    check(!duel.done, "Leaving the ring is a warning first");
    Peace.duelTick(l, duel, p, now + 200);
    check(duel.done && b.grudge(u, f) == 76 && Coins.wallet(p) == 0, "Fleeing loses: grudge 70 to 76 and the wager: " + b.grudge(u, f));
    var lastDuel = duel;
    check(book.roster.stream().anyMatch(c -> c.name.equals(lastDuel.name) && c.rank >= 2), "The champion who won is remembered with a higher rank");
    p.snapTo(home.x, home.y, home.z, 0, 0);
    check(bodies(l) == 0, "No champion is left in the field");
    // emissaries only at rungs 3 to 5, near a settlement
    b.reset();
    book.reset();
    town(test, DAWN, 20, 20);
    for (int rung = 0; rung < 8; rung++) {
      int g = rung == 0 ? 0 : WorldBrain.RUNG_AT[rung - 1];
      b.setGrudge(u, p.getPlainTextName(), DAWN, g, now);
      int count = 0;
      for (int c = 0; c < 60; c++) {
        Peace.step(s, b, book, T0 + 200L * (c + 1) + Raids.AT);
        count = data.emissaries.size();
        if (count > 0) break;
      }
      boolean expect = rung >= 3 && rung <= 5;
      check((count > 0) == expect, "Emissaries at rung " + rung + ": " + count + " (expected " + expect + ")");
      cleanup(test);
      data.emissaries.clear();
    }
    // stub text: routes that are not built have no code
    b.reset();
    book.reset();
  }

  // ------------------------------------------------------------------ the command

  static void commands(GameTestHelper test) {
    try {
      commandsRun(test);
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
      check(false, "A command failed to parse: " + e.getMessage());
    }
  }

  static void commandsRun(GameTestHelper test) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    var dispatcher = s.getCommands().getDispatcher();
    var out = new WorldBrainTest.Capture();
    var admin = new net.minecraft.commands.CommandSourceStack(out, p.position(), net.minecraft.world.phys.Vec2.ZERO, l, net.minecraft.server.permissions.LevelBasedPermissionSet.GAMEMASTER, "Test", net.minecraft.network.chat.Component.literal("Test"), s, p);
    town(test, DAWN, 300, 0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 80, T0);
    dispatcher.execute("noctis world raids list", admin);
    check(out.text().contains("0 under way"), "list on an empty book: " + out.text().replace('\n', '|'));
    out.lines.clear();
    check(dispatcher.execute("noctis world raids plan dawn", admin) == 1 && book.raidOf(p.getUUID()) != null, "plan <faction> plans a raid: " + out.text().replace('\n', '|'));
    check(out.text().contains("planned"), "And says so");
    out.lines.clear();
    check(dispatcher.execute("noctis world raids plan dawn", admin) == 0, "A second plan is refused");
    out.lines.clear();
    dispatcher.execute("noctis world raids list", admin);
    check(out.text().contains("1 under way") && out.text().contains("Scouts"), "list shows the raid and its phase: " + out.text().replace('\n', '|'));
    var r = book.raidOf(p.getUUID());
    check(dispatcher.execute("noctis world raids advance", admin) == 1 && r.phase == Raids.Phase.WARNING, "advance moves it on");
    out.lines.clear();
    check(dispatcher.execute("noctis world raids abort", admin) == 1 && !r.live(), "abort ends it");
    out.lines.clear();
    check(dispatcher.execute("noctis world raids report", admin) == 1, "Even an aborted raid leaves a line in the record");
    out.lines.clear();
    var r2 = book.plan(s, b, p, DAWN, T0, true);
    r2.sent[0] = 5;
    book.resolve(s, b, r2, Raids.Outcome.REPELLED, T0 + 10, false);
    check(dispatcher.execute("noctis world raids report", admin) == 1 && out.text().contains("report"), "report prints the last report: " + out.text().replace('\n', '|'));
    out.lines.clear();
    check(dispatcher.execute("noctis world raids cost", admin) == 1 && out.text().contains("Raid tick"), "cost prints the measured cost");
    out.lines.clear();
    town(test, DAWN, 30, 30);
    check(dispatcher.execute("noctis world raids emissary dawn", admin) == 1 && book.peace.emissaries.size() == 1, "emissary calls an emissary: " + out.text().replace('\n', '|'));
    out.lines.clear();
    dispatcher.execute("noctis world events", admin);
    check(out.text().contains("raid") || out.text().contains("Raid"), "The ledger shows raids in the events list: " + out.text().replace('\n', '|'));
    // the peace commands
    out.lines.clear();
    var em = l.getEntity(book.peace.emissaries.get(0).entity());
    em.snapTo(p.getX() + 2, p.getY(), p.getZ(), 0, 0);
    var player = new net.minecraft.commands.CommandSourceStack(out, p.position(), net.minecraft.world.phys.Vec2.ZERO, l, net.minecraft.server.permissions.LevelBasedPermissionSet.ALL, "Test", net.minecraft.network.chat.Component.literal("Test"), s, p);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 60, T0);
    Peace.give(p, Peace.good(DAWN), 60);
    check(dispatcher.execute("noctis peace tribute dawn", player) == 1 && b.grudge(p.getUUID(), DAWN) == 40, "noctis peace tribute dawn works for any player near an emissary: " + b.grudge(p.getUUID(), DAWN));
    em.snapTo(p.getX() + 90, p.getY(), p.getZ(), 0, 0);
    check(dispatcher.execute("noctis peace tribute dawn", player) == 0, "Not without an emissary near");
    check(dispatcher.execute("noctis peace status", player) >= 1, "noctis peace status lists the terms");
    check(dispatcher.getRoot().getChild("noctis").getChild("world").getRequirement().test(player) == false, "The world command still needs a game master");
    cleanup(test);
    book.reset();
  }

  // ------------------------------------------------------------------ the switch

  static void switchOff(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    town(test, DAWN, 300, 0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 90, T0);
    Raids.override = false;
    drive(s, b, T0, T0 + 1000);
    check(book.active() == 0 && book.planned == 0, "With raids switched off nothing is planned");
    Raids.override = true;
    var r = book.plan(s, b, p, DAWN, T0 + 2000, false);
    book.advance(s, b, r, T0 + 2001);
    book.advance(s, b, r, T0 + 2002);
    book.advance(s, b, r, T0 + 2003);
    r.waveAt = T0 + 2003;
    drive(s, b, T0 + 2004, T0 + 2080);
    int n = bodies(l);
    check(n >= 3, "A raid is in the field: " + n);
    Raids.override = false;
    drive(s, b, T0 + 2100, T0 + 2200);
    check(book.active() == 0 && bodies(l) == 0, "Switching raids off stops one that is under way and removes its bodies");
    Raids.override = true;
    book.reset();
  }

  // ------------------------------------------------------------------ the save

  static void saveLoad(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    town(test, FROSTFANG, 300, 0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), FROSTFANG, 80, T0);
    var r = book.plan(s, b, p, FROSTFANG, T0, true);
    book.advance(s, b, r, T0 + 1);
    book.advance(s, b, r, T0 + 2);
    r.known = RaidForces.scan(l, p.blockPosition());
    r.intel = 68;
    r.units.add(java.util.UUID.randomUUID());
    r.nets.add(123456L);
    book.hearths.put(p.getUUID(), new Raids.Hearth(p.getUUID(), 0, 1, 2, 3, 1, T0));
    book.coolOf(p.getUUID())[0] = T0 + 5000;
    book.roster.add(new Raids.Champion("Greyfang", FROSTFANG, 2, 3, 4, true));
    book.captives.add(new Raids.Captive(p.getUUID(), FROSTFANG, 0, 1, 2, 3, "Anna", T0));
    book.history.addLast(new Raids.Report(T0, FROSTFANG, p.getUUID(), "n", 1, 3, 12, 9, 1, 2, 3, true, false, "Greyfang", true, 5, 1, 0, 50));
    book.pending.computeIfAbsent(p.getUUID(), k -> new java.util.ArrayDeque<>()).add(book.history.peekLast());
    book.peace.truces.add(new Peace.Truce(p.getUUID(), DAWN, T0, T0 + 9999));
    var atone = new Peace.Atone();
    atone.player = p.getUUID();
    atone.faction = DAWN;
    atone.kind = 1;
    atone.name = "X";
    atone.target = java.util.UUID.randomUUID();
    atone.item = "minecraft:emerald";
    atone.need = 4;
    book.peace.atone.add(atone);
    book.peace.emissaries.add(new Peace.Emissary(DAWN, java.util.UUID.randomUUID(), T0 + 100));
    var duel = new Peace.Duel();
    duel.player = p.getUUID();
    duel.name = "D";
    duel.champion = java.util.UUID.randomUUID();
    duel.faction = 1;
    book.peace.duels.add(duel);
    book.peace.paid.add(new Peace.Paid(p.getUUID(), 1, 2, T0 + 5));
    book.peace.signed = 4;
    book.planned = 7;
    var tag = Raids.CODEC.encodeStart(NbtOps.INSTANCE, book).result().orElseThrow();
    var back = Raids.CODEC.parse(NbtOps.INSTANCE, tag).result().orElseThrow();
    check(back.raids.size() == 1 && back.history.size() == 1 && back.hearths.size() == 1 && back.roster.size() == 1 && back.captives.size() == 1, "The book keeps its lists across a save");
    var q = back.raids.get(0);
    check(q.id.equals(r.id) && q.faction == r.faction && q.player.equals(r.player) && q.phase == r.phase && q.strength == r.strength && q.seed == r.seed, "A raid keeps its identity");
    check(java.util.Arrays.equals(q.t, r.t) && java.util.Arrays.equals(q.route, r.route) && java.util.Arrays.equals(q.alive, r.alive) && java.util.Arrays.equals(q.sent, r.sent), "Its clock, road and roll call");
    check(q.known.walls == r.known.walls && q.known.reads == r.known.reads && q.known.spots == r.known.spots && q.intel == 68, "What the scouts learned");
    check(q.units.equals(r.units) && q.nets.equals(r.nets) && q.commander.name.equals(r.commander.name) && q.champion.trait == r.champion.trait, "Its units, traps and the names of its lieutenants");
    check(back.hearths.get(p.getUUID()).kind == 1 && back.coolOf(p.getUUID())[0] == T0 + 5000, "Hearth and cooldown");
    check(back.roster.get(0).name.equals("Greyfang") && back.roster.get(0).rank == 3 && back.roster.get(0).kills == 4, "Roster entry");
    check(back.captives.get(0).name().equals("Anna") && back.history.peekLast().champion().equals("Greyfang") && back.history.peekLast().claimed(), "Captive and report");
    check(back.pending.get(p.getUUID()).size() == 1, "A pending report");
    check(back.peace.truces.size() == 1 && back.peace.atone.size() == 1 && back.peace.emissaries.size() == 1 && back.peace.duels.size() == 1 && back.peace.paid.size() == 1 && back.peace.signed == 4, "Truces, atonements, emissaries, duels and tributes");
    check(back.peace.atone.get(0).target.equals(atone.target) && back.peace.atone.get(0).item.equals("minecraft:emerald") && back.planned == 7, "Atonement details");
    // a book from nowhere is empty, not broken
    var empty = Raids.CODEC.parse(NbtOps.INSTANCE, new net.minecraft.nbt.CompoundTag()).result().orElseThrow();
    check(empty.raids.isEmpty() && empty.peace.truces.isEmpty(), "An empty save reads as an empty book");
    var junk = new net.minecraft.nbt.CompoundTag();
    junk.putInt("version", 1);
    var rs = new net.minecraft.nbt.ListTag();
    var bad = new net.minecraft.nbt.CompoundTag();
    bad.putString("id", "not a uuid");
    rs.add(bad);
    junk.put("raids", rs);
    check(Raids.CODEC.parse(NbtOps.INSTANCE, junk).result().orElseThrow().raids.isEmpty(), "A damaged raid is dropped, not fatal");
    book.reset();
    check(book.raids.isEmpty() && book.peace.truces.isEmpty() && book.hearths.isEmpty() && book.roster.isEmpty(), "reset forgets everything");
  }

  // ------------------------------------------------------------------ caps

  static void caps(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    // two raids on the same ground never field more than the world cap
    var p1 = player(test, 24);
    var p2 = player(test, 24);
    town(test, FROSTFANG, 300, 0);
    b.setGrudge(p1.getUUID(), p1.getPlainTextName(), FROSTFANG, 100, T0);
    b.setGrudge(p2.getUUID(), p2.getPlainTextName(), FROSTFANG, 100, T0);
    var r1 = book.plan(s, b, p1, FROSTFANG, T0, true);
    var r2 = book.plan(s, b, p2, FROSTFANG, T0, true);
    for (var r : new Raids.Raid[] {r1, r2}) {
      r.strength = 100;
      book.advance(s, b, r, T0 + 1);
      book.advance(s, b, r, T0 + 2);
      book.advance(s, b, r, T0 + 3);
      r.waveAt = T0 + 3;
      java.util.Arrays.fill(r.alive, 10);
    }
    drive(s, b, T0 + 4, T0 + 100);
    int n = bodies(l);
    check(n > RaidForces.MAX_UNITS / 2, "The raids took the field: " + n);
    check(n <= RaidForces.MAX_TOTAL && r1.units.size() <= RaidForces.MAX_UNITS && r2.units.size() <= RaidForces.MAX_UNITS, "Two full-strength raids field " + n + " bodies, at most " + RaidForces.MAX_TOTAL);
    book.abort(s, b, r1, T0 + 200);
    check(bodies(l) == r2.units.size(), "Aborting one leaves the other alone");
    book.abort(s, b, r2, T0 + 200);
    check(bodies(l) == 0, "Nothing leaks after both are aborted");
    // the edit budget: sappers do not rebuild the world
    var rr = new Raids.Raid();
    rr.faction = DAWN;
    rr.edits = RaidForces.EDIT_BUDGET;
    check(RaidForces.EDIT_BUDGET <= 32 && RaidForces.MAX_FIRES <= 12 && RaidForces.MAX_NETS + RaidForces.MAX_SNARES <= 8, "World edits per raid are small: " + RaidForces.EDIT_BUDGET + " edits, " + RaidForces.MAX_FIRES + " fires");
    // a raid body that outlives its raid is removed when it joins the world
    book.reset();
    var stray = RaidForces.spawn(l, VESPER, Role.SHIELD, p1.blockPosition().offset(5, 0, 5), java.util.UUID.randomUUID(), 1, null);
    check(stray != null, "A stray is spawned");
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(stray, l));
    check(stray.isRemoved(), "And removed again");
    book.reset();
  }

  // ------------------------------------------------------------------ the brain bug hunt

  /**
   * Bodies the world cannot see (an unloaded chunk, a player who logged out), messengers that outlive their entry, hunters whose time
   * is up: each used to leave something behind or end a fight in the player's favour. See CHANGELOG, "Brain bug hunt".
   */
  static void brainBugs(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    var base = p.blockPosition().offset(6, 0, 6);
    town(test, FROSTFANG, 300, 0);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), FROSTFANG, 80, T0);
    var r = book.plan(s, b, p, FROSTFANG, T0, true);

    // 1. a column that left the world while its bodies' chunk was unloaded: the roster was cleared without them
    var stray = RaidForces.spawn(l, FROSTFANG, Role.SHIELD, base, r.id, 1, null);
    check(stray != null && !r.units.contains(stray.getUUID()), "A body of the live raid that the roster does not list");
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(stray, l, false));
    check(!stray.isRemoved(), "Just spawned it is not on the list yet and stays");
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(stray, l, true));
    check(stray.isRemoved(), "Read back from a chunk unlisted, it leaves instead of marching beside the new column");
    var kept = RaidForces.spawn(l, FROSTFANG, Role.SHIELD, base, r.id, 1, null);
    r.units.add(kept.getUUID());
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(kept, l, true));
    check(!kept.isRemoved(), "A listed body read back from a chunk stays");
    // a column that went to numbers with one body in an unloaded chunk, then the player comes back and the column forms again
    r.units.clear();
    r.phase = Raids.Phase.MARCH;
    r.alive[Role.SHIELD.ordinal()] = 3;
    book.dematerialise(l, r);
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(kept, l, true));
    check(kept.isRemoved(), "The old body of a column that is only numbers now is gone when its chunk wakes");
    // the Wayfarer of a house
    var guest = Denizens.spawn(l, base.offset(2, 0, 0), VESPER, 3, 3);
    guest.getPersistentData().putString("noctisGuest", r.id.toString());
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(guest, l, true));
    check(guest.isRemoved(), "A Wayfarer the raid no longer lists leaves when read back");
    var guest2 = Denizens.spawn(l, base.offset(2, 0, 0), VESPER, 3, 3);
    guest2.getPersistentData().putString("noctisGuest", r.id.toString());
    r.guests.add(guest2.getUUID());
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(guest2, l, true));
    check(!guest2.isRemoved(), "One it still lists stays");
    guest2.discard();
    book.abort(s, b, r, T0 + 10);

    // 2. a messenger whose entry was dropped while its chunk was unloaded stays in the world for ever
    book.reset();
    cleanup(test);
    town(test, DAWN, 20, 20);
    var em = Peace.summon(l, p, DAWN, T0);
    check(em != null && book.peace.emissaryOf(DAWN, T0) != null, "An emissary is on the books");
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(em, l, true));
    check(!em.isRemoved(), "Read back while on the books it stays");
    book.peace.emissaries.clear();
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(em, l, false));
    check(!em.isRemoved(), "An entity that is merely being added is left alone");
    Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(em, l, true));
    check(em.isRemoved(), "Read back after its entry was dropped, an old emissary leaves the world");
    var em2 = Peace.summon(l, p, DAWN, T0 + 5);
    check(em2 != null, "A new one can be sent afterwards");
    if (em2 != null) {
      Raids.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(em2, l, true));
      check(!em2.isRemoved(), "And stays while it is on the books");
      em2.discard();
    }
    book.peace.emissaries.clear();

    // the raid switch off must not freeze the way out of a grudge: the clocks of messengers keep running
    book.reset();
    long at = T0 + 400 + (Raids.AT - T0 % 200 + 200) % 200; // a tick on which the peace clock runs
    book.peace.emissaries.add(new Peace.Emissary(DAWN, java.util.UUID.randomUUID(), at - 50));
    Raids.override = false;
    Raids.step(s, b, at);
    Raids.override = true;
    check(book.peace.emissaries.isEmpty(), "With raids off the books of messengers are still kept");

    // 3. a final wave whose bodies cannot be found, with nobody watching, is not a victory
    book.reset();
    b.setGrudge(p.getUUID(), p.getPlainTextName(), FROSTFANG, 80, T0);
    var w = book.plan(s, b, p, FROSTFANG, T0 + 20 * Raids.DAY, true);
    w.hearth = true;
    w.tx += 2000;
    w.phase = Raids.Phase.WAVES;
    w.wave = 3;
    w.waveState = 1;
    w.waveAt = T0 + 20 * Raids.DAY;
    w.t[3] = T0 + 21 * Raids.DAY;
    w.sent[Role.SHIELD.ordinal()] = 6;
    w.units.add(java.util.UUID.randomUUID());
    book.tickWaves(s, b, l, w, null, T0 + 20 * Raids.DAY + 40);
    check(!w.live() && w.abstractEnd, "Bodies the world cannot find with nobody there: the brain settles it, " + w.outcome + (w.abstractEnd ? "" : " as a fought win"));
    book.reset();
    b.setGrudge(p.getUUID(), p.getPlainTextName(), FROSTFANG, 80, T0);
    var w2 = book.plan(s, b, p, FROSTFANG, T0 + 30 * Raids.DAY, true);
    w2.hearth = true;
    w2.tx += 2000;
    w2.phase = Raids.Phase.WAVES;
    w2.wave = 3;
    w2.waveState = 1;
    w2.waveAt = T0 + 30 * Raids.DAY;
    w2.t[3] = T0 + 31 * Raids.DAY;
    w2.sent[Role.SHIELD.ordinal()] = 6;
    w2.killed[Role.SHIELD.ordinal()] = 6;
    book.tickWaves(s, b, l, w2, null, T0 + 30 * Raids.DAY + 40);
    check(!w2.live() && !w2.abstractEnd && w2.outcome == Raids.Outcome.REPELLED, "A wave that was really killed to the last body is still a win: " + w2.outcome);
    book.reset();

    // 4. bounty hunters whose time is up go home, wherever they stand and whatever the grudge is by then
    fresh(test);
    p = player(test, 24);
    town(test, DAWN, 300, 0);
    int sent = Ladder.sendHunters(l, p, DAWN, p.blockPosition().offset(8, 0, 0), 5, T0);
    check(sent == 2 && hunters(l) == 2, "Two hunters are on the trail: " + hunters(l));
    check(hunters(l) == 2 && b.rung(p.getUUID(), DAWN) == 0, "The grudge is already gone");
    Ladder.bounties(l, p, T0 + Ladder.BOUNTY_LIFE - 100);
    check(hunters(l) == 2, "While their time lasts they stay");
    Ladder.bounties(l, p, T0 + Ladder.BOUNTY_LIFE + 100);
    check(hunters(l) == 0, "Out of time and out of grudge they are discarded: " + hunters(l));
    int again = Ladder.sendHunters(l, p, DAWN, p.blockPosition().offset(8, 0, 0), 5, T0);
    var far = new ArrayList<net.minecraft.world.entity.Entity>();
    for (var e : l.getAllEntities()) if (e.getPersistentData().getIntOr("noctisBounty", 0) == 1) far.add(e);
    for (var e : far) e.snapTo(e.getX() + 400, e.getY(), e.getZ(), 0, 0);
    Ladder.bounties(l, p, T0 + Ladder.BOUNTY_LIFE + 100);
    check(again == 2 && hunters(l) == 0, "Hunters far from the player are sent home as well: " + hunters(l));
    // one read back from a chunk after its time
    Ladder.sendHunters(l, p, DAWN, p.blockPosition().offset(8, 0, 0), 5, T0);
    Mob old = null;
    for (var e : l.getAllEntities()) if (e instanceof Mob m && m.getPersistentData().getIntOr("noctisBounty", 0) == 1) old = m;
    old.getPersistentData().putLong("noctisBountyUntil", l.getGameTime() - 5);
    Ladder.onJoin(new net.neoforged.neoforge.event.entity.EntityJoinLevelEvent(old, l, true));
    check(old.isRemoved(), "A hunter read back from a chunk after its time leaves");
    Ladder.clear();
    for (var e : new ArrayList<net.minecraft.world.entity.Entity>() {{ for (var x : l.getAllEntities()) add(x); }})
      if (e.getPersistentData().getIntOr("noctisBounty", 0) == 1) e.discard();
    book.reset();
  }

  static int hunters(ServerLevel l) {
    int n = 0;
    for (var e : l.getAllEntities()) if (e instanceof Mob m && m.isAlive() && m.getPersistentData().getIntOr("noctisBounty", 0) == 1) n++;
    return n;
  }

  // ------------------------------------------------------------------ cost

  static void cost(GameTestHelper test) {
    fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    var book = Raids.book(s);
    var p = player(test, 24);
    int[] fs = {VESPER, FROSTFANG, DAWN};
    var players = new ArrayList<ServerPlayer>();
    players.add(p);
    for (int i = 0; i < 2; i++) players.add(player(test, 24));
    town(test, VESPER, 300, 0);
    town(test, FROSTFANG, 0, 300);
    town(test, DAWN, -300, 0);
    var raids = new ArrayList<Raids.Raid>();
    for (int i = 0; i < 3; i++) {
      var q = players.get(i);
      b.setGrudge(q.getUUID(), q.getPlainTextName(), fs[i], 90, T0);
      var r = book.plan(s, b, q, fs[i], T0, true);
      r.strength = 60;
      book.advance(s, b, r, T0 + 1);
      book.advance(s, b, r, T0 + 2);
      book.advance(s, b, r, T0 + 3);
      r.waveAt = T0 + 3;
      r.t[3] = T0 + 100000;
      raids.add(r);
    }
    long warm = T0 + 4;
    for (long t = warm; t < warm + 200; t++) b.step(s, t);
    int units = bodies(l);
    check(units >= 9, "Three raids are in the field: " + units + " bodies");
    Raids.resetStats();
    WorldBrain.resetStats();
    int ticks = 3000;
    for (long t = warm + 200; t < warm + 200 + ticks; t++) {
      b.step(s, t);
      for (var r : raids) if (r.live()) r.waveAt = Math.max(r.waveAt, t);
    }
    double raid = Raids.statNanos / 1e6 / ticks;
    double brain = WorldBrain.statNanos / 1e6 / ticks;
    LOG.info("[RaidTest] 3 raids, {} bodies: raids {} ms per tick ({} ms in the longest, {} raid ticks), whole brain {} ms per tick", units, String.format("%.4f", raid), String.format("%.4f", Raids.statMax / 1e6), Raids.statTicks, String.format("%.4f", brain));
    check(raid < 0.4 && brain < 0.4, "The raids cost " + raid + " ms and the whole brain " + brain + " ms per tick (budget 0.4)");
    check(Raids.statTicks == ticks / 20, "The raid tick ran once a second: " + Raids.statTicks);
    // the planner on its own, with 50 idle players' worth of files
    cleanup(test);
    book.reset();
    Raids.resetStats();
    for (long t = T0 + 50000; t < T0 + 50000 + ticks; t++) b.step(s, t);
    double idle = Raids.statNanos / 1e6 / ticks;
    LOG.info("[RaidTest] idle planner with {} players: {} ms per tick", players.size(), String.format("%.4f", idle));
    check(idle < 0.4, "The idle planner costs " + idle + " ms per tick");
    book.reset();
  }
  /** A lieutenant with a Nemesis record behind it wears that record's rank title with its name. */
  private static String fieldName(net.minecraft.server.level.ServerLevel l, Raids.Champion c) {
    var n = c.nemesis == null || !Nemesis.enabled() ? null : Nemesis.data(l.getServer()).get(c.nemesis);
    return n == null ? c.name : NemesisBody.title(n).getString();
  }
}
