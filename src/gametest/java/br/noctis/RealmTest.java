package br.noctis;

import static br.noctis.WorldBrain.F;

import br.noctis.WorldBrain.SState;
import io.netty.buffer.Unpooled;
import java.util.Arrays;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.NbtOps;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.LevelBasedPermissionSet;

/**
 * The living world (docs/FACTION_AI.md section 14): cadences, economy rules, parties, diplomacy, sieges, gossip, the director,
 * territory, persistence with an identical continuation, the network snapshot, the commands, the long run and the cost.
 */
final class RealmTest {
  private RealmTest() {}

  static int checks;

  static final java.util.List<String> failures = new java.util.ArrayList<>();

  /** Every failed check is kept so one run reports them all. */
  static void check(GameTestHelper test, boolean ok, String message) {
    checks++;
    if (!ok) failures.add(message);
  }

  static void run(GameTestHelper test, ServerPlayer p) {
    checks = 0;
    failures.clear();
    cadence(test);
    economy(test);
    caravans(test);
    diplomacy(test);
    sieges(test);
    gossip(test);
    director(test);
    territory(test, p);
    bodies(test, p);
    persistence(test);
    network(test, p);
    commands(test, p);
    longRun(test);
    org.slf4j.LoggerFactory.getLogger("noctis").info("[RealmTest] {} checks, {} failed", checks, failures.size());
    for (var f : failures) org.slf4j.LoggerFactory.getLogger("noctis").error("[RealmTest] FAILED: {}", f);
    test.assertTrue(failures.isEmpty(), "RealmTest: " + failures.size() + " failed, first: " + (failures.isEmpty() ? "" : failures.get(0)));
  }

  // ------------------------------------------------------------------ helpers

  private static int gcd(int a, int b) {
    return b == 0 ? a : gcd(b, a % b);
  }

  /** Two periodic events (period m, phase o) share a tick if and only if their phases agree modulo gcd of the periods. */
  private static boolean collide(int m1, int o1, int m2, int o2) {
    return Math.floorMod(o1 - o2, gcd(m1, m2)) == 0;
  }

  private static String siteOf(int faction, boolean big, int skip) {
    return WorldBrain.SITES.entrySet().stream().filter(e -> e.getValue().faction() == faction && (big ? e.getValue().tier() >= 3 : e.getValue().tier() <= 3)).skip(skip).findFirst().orElseThrow().getKey();
  }

  /** Two towns of faction fa (a tier-4 capital and a tier-2 outlying town) and a capital of fb, dx blocks east. */
  private static WorldBrain pair(int fa, int fb, int dx) {
    var b = new WorldBrain();
    b.realm(Realm.fresh(99));
    b.settle(fa, Sim.OVERWORLD, siteOf(fa, true, 0), 0, 64, 0, 40, 4, 0);
    b.settle(fa, Sim.OVERWORLD, siteOf(fa, false, 3), 400, 64, 0, 40, 2, 0);
    b.settle(fb, Sim.OVERWORLD, siteOf(fb, true, 0), dx, 64, 0, 40, 4, 0);
    return b;
  }

  /** Runs the realm's cycles tick by tick until {@code done} or {@code max} ticks have passed. Returns the game time reached. */
  private static long until(WorldBrain b, Realm r, long from, long max, java.util.function.BooleanSupplier done) {
    long t = from;
    while (t < from + max && !done.getAsBoolean()) r.step(null, b, ++t);
    return t;
  }

  private static Realm realmOf(WorldBrain b) {
    return b.realm((net.minecraft.server.MinecraftServer) null);
  }

  // ------------------------------------------------------------------ cadence

  private static void cadence(GameTestHelper test) {
    int[][] realm = {{Realm.PARTY, Realm.PARTY_AT}, {Realm.ECON, Realm.ECON_AT}, {Realm.DIPLO, Realm.DIPLO_AT}, {Realm.DIRECTOR, Realm.DIRECTOR_AT}, {Realm.TALK, Realm.TALK_AT}};
    int[][] others = {
      {WorldBrain.FAST, WorldBrain.FAST_AT}, {WorldBrain.INFLUENCE, WorldBrain.INFLUENCE_AT}, {WorldBrain.SLOW, WorldBrain.SLOW_AT}, {WorldBrain.RELATIONS, WorldBrain.RELATIONS_AT}, {Raids.TICK, Raids.AT}
    };
    for (int i = 0; i < realm.length; i++) {
      for (int j = i + 1; j < realm.length; j++) check(test, !collide(realm[i][0], realm[i][1], realm[j][0], realm[j][1]), "Realm cycles " + i + " and " + j + " never fall on one tick");
      for (var o : others) check(test, !collide(realm[i][0], realm[i][1], o[0], o[1]), "Realm cycle " + i + " never falls on a brain or raid tick (" + o[0] + "@" + o[1] + ")");
    }
    // cycleAt agrees with the table, and every cycle appears the right number of times in a day
    int[] seen = new int[5];
    for (long t = 0; t < 24000; t++) {
      int c = Realm.cycleAt(t);
      if (c >= 0) seen[c]++;
    }
    check(test, seen[Realm.T_ECON] == 20 && seen[Realm.T_DIPLO] == 20 && seen[Realm.T_PARTY] == 240 && seen[Realm.T_DIRECTOR] == 40 && seen[Realm.T_TALK] == 60, "A day holds 20 economy, 20 diplomacy, 240 party, 40 director and 60 talk cycles: " + Arrays.toString(seen));
  }

  // ------------------------------------------------------------------ economy

  private static void economy(GameTestHelper test) {
    for (var e : WorldBrain.SITES.keySet()) {
      int k = Economy.kindOf(e);
      check(test, k >= 0 && k < Economy.PROD.length, "Every site has an economy kind: " + e);
    }
    for (int f = 0; f < F; f++) {
      int bloc = WorldBrain.bloc(f);
      check(test, bloc == 0 ? Economy.CONS[0][Realm.BLOOD] > 0 : Economy.CONS[bloc][Realm.BLOOD] == 0, "Only the courts drink blood");
    }
    var b = pair(0, 2, 1200);
    var r = realmOf(b);
    var capital = Diplomacy.capital(b, 0);
    WorldBrain.Settlement farm = null;
    for (var s : b.settlements.values()) if (s.faction == 0 && s != capital) farm = s;
    check(test, capital != null && farm != null && capital.tier > farm.tier, "The capital is the biggest town");
    var h = r.hold(farm);
    check(test, h != null && h.stock[Realm.FOOD] > 0, "A settlement starts with stores");
    // a starved town is flagged, hungers, and its state follows
    long t = 0;
    for (int i = 0; i < 6; i++) {
      h.stock[Realm.FOOD] = 0; // the road is cut and the fields are bare
      Economy.step(r, b, t += Realm.ECON);
    }
    check(test, (h.shortage & 1) != 0 && h.starve >= 3, "A town with no food is short of it and starves: shortage " + h.shortage + " starve " + h.starve);
    check(test, farm.state == SState.STARVING.ordinal() && h.morale < 70 && h.unrest > 0, "A starving town is in the STARVING state and restless: state " + farm.state + " morale " + h.morale + " unrest " + h.unrest);
    // the capital answers with a caravan, once
    r.hold(capital).stock[Realm.FOOD] += 400;
    b.factions[0].food = 3000;
    h.relieved = 0;
    h.stock[Realm.FOOD] = 0;
    Economy.step(r, b, t += Realm.ECON + Realm.DAY);
    check(test, Parties.heading(r, farm.id), "The capital sends relief to a town that starves");
    int n = r.parties.size();
    h.stock[Realm.FOOD] = 0;
    Economy.step(r, b, t += Realm.ECON);
    check(test, r.parties.size() == n, "Relief is sent once, not every step");
    // a starving town loses its garrison
    int g0 = farm.garrison;
    for (int i = 0; i < 120; i++) {
      h.stock[Realm.FOOD] = 0;
      Economy.step(r, b, t += Realm.ECON);
    }
    check(test, farm.garrison < g0 || g0 <= 4, "Hunger thins the garrison: " + g0 + " to " + farm.garrison);
    check(test, Economy.priceShift(r, 0) >= -10 && Economy.priceShift(r, 0) <= 35, "Prices stay inside their bounds");
    // a faction short of food asks more of a stranger than one that has plenty
    var fed = Realm.fresh(1);
    var hungry = Realm.fresh(1);
    hungry.fac[0].need = 1 | 2;
    fed.fac[0].surplus = 1 | 2 | 4;
    check(test, Economy.priceShift(hungry, 0) > Economy.priceShift(fed, 0), "A hungry faction asks more than a rich one");
    for (int f = 0; f < F; f++) for (int g = 0; g < Realm.G; g++) check(test, Economy.reserve(b, f, g) >= 8, "Every reserve is positive");
  }

  // ------------------------------------------------------------------ caravans and parties

  private static void caravans(GameTestHelper test) {
    var b = pair(0, 2, 1200);
    var r = realmOf(b);
    var from = Diplomacy.capital(b, 0);
    WorldBrain.Settlement to = null;
    for (var s : b.settlements.values()) if (s.faction == 0 && s != from) to = s;
    float[] cargo = new float[Realm.G];
    cargo[Realm.FOOD] = 40;
    var hold = r.hold(to);
    float before = hold.stock[Realm.FOOD];
    var p = Parties.caravan(r, b, 0, from, to, cargo, 0, 0);
    check(test, p != null && Parties.heading(r, to.id) && p.len > 100, "A caravan is made and heads for its town");
    long t = until(b, r, 0, 400_000, () -> p.gone);
    boolean delivered = hold.stock[Realm.FOOD] > before + 10;
    check(test, p.gone && (delivered || r.count[Realm.Stat.CARAVANS_LOST.ordinal()] > 0), "A caravan arrives or is lost, and then it is gone");
    // a caravan that is robbed does not deliver
    var q = Parties.caravan(r, b, 0, from, to, cargo, 0, t);
    float mid = hold.stock[Realm.FOOD];
    int raided = r.count[Realm.Stat.CARAVANS_RAIDED.ordinal()];
    Parties.loseTo(r, b, q, 2, t);
    r.parties.remove(q);
    check(test, hold.stock[Realm.FOOD] <= mid + 0.01f && r.count[Realm.Stat.CARAVANS_RAIDED.ordinal()] > raided, "A raided caravan delivers nothing and is counted");
    // the party list is bounded
    var many = Realm.fresh(3);
    for (int i = 0; i < 100; i++) Parties.caravan(many, b, 0, from, to, cargo, 0, 0);
    check(test, many.parties.size() <= Realm.MAX_PARTIES, "No more than " + Realm.MAX_PARTIES + " parties travel at once: " + many.parties.size());
  }

  // ------------------------------------------------------------------ diplomacy

  private static void diplomacy(GameTestHelper test) {
    var b = pair(0, 2, 1500);
    var r = realmOf(b);
    int natural = WorldBrain.baseline(0, 2);
    check(test, b.relation(0, 2) == natural, "Rivals start at their natural relation");
    // a truce lifts the relation and keeps it above the natural value through the brain's own drift
    var truce = Diplomacy.sign(r, b, Realm.TRUCE, 0, 2, 0, 6, -1, 0);
    check(test, truce != null && r.treaty(0, 2, Realm.TRUCE) != null && r.between(2, 0) == truce, "A truce is signed between two factions and found from either side");
    for (int i = 1; i <= 6; i++) b.relationsCycle((long) i * WorldBrain.RELATIONS);
    check(test, b.relation(0, 2) >= Math.min(0, natural), "The brain's drift does not undo a truce: " + b.relation(0, 2) + " against " + natural);
    check(test, Diplomacy.sign(r, b, Realm.TRUCE, 0, 2, 0, 6, -1, 0) == null, "A pair holds one truce at a time");
    // a war pins relations low and survives drift
    var w = new Realm.War();
    w.a = 0;
    w.b = 2;
    w.goal = Realm.PLUNDER;
    r.wars.add(w);
    r.treaties.clear();
    Diplomacy.relax(r, b, 0, 2, 0);
    for (int i = 7; i <= 14; i++) b.relationsCycle((long) i * WorldBrain.RELATIONS);
    check(test, r.atWar(0, 2) && r.atWar(2, 0) && b.relation(0, 2) <= -40, "A war holds the relation low through the brain's drift: " + b.relation(0, 2));
    // peace: the relation climbs back
    r.wars.clear();
    Diplomacy.sign(r, b, Realm.TRUCE, 0, 2, 0, 8, -1, 0);
    for (int i = 15; i <= 40; i++) b.relationsCycle((long) i * WorldBrain.RELATIONS);
    check(test, !r.atWar(0, 2) && b.relation(0, 2) > -62, "After the war the relation recovers: " + b.relation(0, 2));
    // treaties expire
    r.treaties.clear();
    check(test, Diplomacy.sign(r, b, Realm.ACCORD, 0, 2, 0, 1, -1, 0) != null, "An accord is signed");
    Diplomacy.step(null, r, b, 5L * Realm.DAY);
    check(test, r.treaty(0, 2, Realm.ACCORD) == null || b.relation(0, 2) >= 20, "An accord ends at its day unless the two still like each other");
    // the treaty list is bounded
    var many = Realm.fresh(4);
    for (int i = 0; i < 300; i++) Diplomacy.sign(many, b, Realm.TRIBUTE, i % F, (i + 1) % F, 0, 5, 0, 5);
    check(test, many.treaties.size() <= Realm.MAX_TREATIES, "Treaties are bounded: " + many.treaties.size());
    // tribute moves goods
    var tr = Realm.fresh(5);
    b.factions[2].food = 400;
    int fa = b.factions[0].food;
    Diplomacy.sign(tr, b, Realm.TRIBUTE, 0, 2, 0, 5, Realm.FOOD, 40);
    int paidBy = b.factions[2].food;
    Diplomacy.step(null, tr, b, 12L * Realm.DIPLO);
    check(test, b.factions[2].food < paidBy && b.factions[0].food > fa, "A tribute moves goods from the beaten to the victor");
  }

  // ------------------------------------------------------------------ sieges

  private static void sieges(GameTestHelper test) {
    var b = pair(0, 2, 700);
    var r = realmOf(b);
    for (var s : b.settlements.values()) if (s.faction == 0) s.garrison = 60;
    var w = new Realm.War();
    w.a = 0;
    w.b = 2;
    w.goal = Realm.CLAIM;
    w.start = 0;
    r.wars.add(w);
    Diplomacy.campaign(r, b, w, 0);
    check(test, r.sieges.isEmpty(), "The last holds of a faction are not besieged");
    b.settle(2, Sim.OVERWORLD, siteOf(2, false, 1), 900, 64, 300, 40, 3, 0);
    b.settle(2, Sim.OVERWORLD, siteOf(2, false, 2), 300, 64, 500, 40, 3, 0);
    Diplomacy.invalidate();
    Diplomacy.campaign(r, b, w, 0);
    check(test, r.sieges.size() == 1 && r.sieges.get(0).phase == Realm.MUSTER && r.siegeOf(r.sieges.get(0).target) != null, "A war with a way to a town opens one siege, mustering");
    Diplomacy.campaign(r, b, w, 0);
    check(test, r.sieges.size() == 1, "One siege per war");
    var siege = r.sieges.get(0);
    var target = b.settlements.get(siege.target);
    boolean sawMarch = false, sawInvest = false;
    long t = 0;
    for (int i = 0; i < 700_000 && !r.sieges.isEmpty(); i++) {
      r.step(null, b, ++t);
      if (!r.sieges.isEmpty()) {
        if (r.sieges.get(0).phase == Realm.MARCH) sawMarch = true;
        if (r.sieges.get(0).phase == Realm.INVEST) {
          sawInvest = true;
          check(test, target.state == SState.BESIEGED.ordinal(), "The town under siege shows it");
        }
      }
    }
    check(test, sawMarch, "The host marches before it besieges");
    check(test, sawInvest || r.count[Realm.Stat.SIEGES.ordinal()] > 0, "The siege reaches the town");
    check(test, r.sieges.isEmpty(), "A siege ends, by assault, by relief, or by exhaustion");
    check(test, target.state != SState.BESIEGED.ordinal(), "A town is not left besieged when the siege is over");
    for (var s : b.settlements.values()) check(test, s.garrison >= 0 && s.garrison <= 100, "Garrisons stay in bounds");
  }

  // ------------------------------------------------------------------ gossip

  private static void gossip(GameTestHelper test) {
    var b = pair(0, 2, 800);
    var r = realmOf(b);
    Gossip.start(r, Realm.W_WAR, 0, 2, 20, 0, 0);
    check(test, r.whispers.size() == 1, "A whisper starts");
    for (int i = 1; i < 200; i++) Gossip.step(null, r, b, (long) i * Realm.TALK);
    check(test, r.whispers.size() <= Realm.MAX_WHISPERS, "Whispers are bounded");
    // what a faction says depends on how far the news came, not on the truth
    var sure = Realm.fresh(6);
    Gossip.start(sure, Realm.W_WAR, 1, 3, 100, 4, 0);
    var s1 = Gossip.talk(sure, 4, 0);
    var far = Realm.fresh(6);
    Gossip.start(far, Realm.W_WAR, 1, 3, 100, 4, 0);
    var old = far.whispers.removeLast();
    far.whispers.addLast(new Realm.Whisper(old.kind(), old.a(), old.b(), old.truth(), old.heard(), old.origin(), old.time(), 5));
    var s2 = Gossip.talk(far, 4, 0);
    var lie = Realm.fresh(6);
    Gossip.start(lie, Realm.W_WAR, 1, 3, 0, 4, 0);
    var s3 = Gossip.talk(lie, 4, 0);
    check(test, s1 != null && s2 != null && s3 != null, "A faction that has heard something tells it");
    if (s1 != null && s2 != null && s3 != null)
      check(test, !s1.getString().equals(s2.getString()) && s3.getString().equals(s1.getString()), "The telling follows the hops, not the truth: a lie sounds as sure as news from the first hand");
    check(test, Gossip.talk(Realm.fresh(7), 4, 0) == null, "A faction with nothing to tell says nothing");
  }

  // ------------------------------------------------------------------ the director

  private static void director(GameTestHelper test) {
    var b = Sim.world(5);
    var r = Realm.fresh(5);
    b.realm(r);
    long now = 20 * Realm.DAY;
    long day = now / Realm.DAY;
    int calm = Director.weight(r, b, Director.PLAGUE, 0, now, day);
    for (var s : b.settlements.values()) if (s.faction == 0) r.hold(s).starve = 6;
    r.fac[0].famine = 8;
    check(test, Director.weight(r, b, Director.PLAGUE, 0, now, day) > calm, "Hunger makes plague likelier");
    r.fac[0].need = 0;
    r.fac[0].hope = 70;
    check(test, Director.weight(r, b, Director.FESTIVAL, 0, now, day) > 0, "A faction in good heart may hold a festival");
    var war = new Realm.War();
    war.a = 0;
    war.b = 1;
    r.wars.add(war);
    check(test, Director.weight(r, b, Director.FESTIVAL, 0, now, day) == 0, "A faction at war holds no festival");
    r.wars.clear();
    check(test, Director.weight(r, b, Director.COUP, 0, now, day) == 0, "A calm court has no coup");
    r.fac[0].anger = 60;
    r.fac[0].fear = 40;
    check(test, Director.weight(r, b, Director.COUP, 0, now, day) > 0, "An angry, frightened court may have a coup");
    var e = Director.start(null, r, b, Director.FEAST, 0, now, day);
    check(test, e != null && r.events.contains(e) && e.phase == 0, "An event begins with its omen");
    int guard = 0;
    long t = now;
    while (!r.events.isEmpty() && guard++ < 400) {
      t += Realm.DIRECTOR;
      r.lastEvent = t + 10 * Realm.DAY; // no new event may start while the first one finishes
      Director.step(null, r, b, t);
    }
    check(test, r.events.isEmpty(), "An event resolves and leaves the list");
    for (int i = 0; i < 40; i++) {
      Director.start(null, r, b, i % Director.KINDS, i % F, t, t / Realm.DAY);
      check(test, r.events.size() <= Realm.MAX_EVENTS, "The event list is bounded");
    }
  }

  // ------------------------------------------------------------------ territory

  private static void territory(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var server = level.getServer();
    var b = WorldBrain.get(server);
    var r = Realm.book(server);
    var dim = level.dimension().identifier();
    b.reset();
    r.reset();
    var s = b.settle(0, dim, siteOf(0, true, 0), 1000, 64, 1000, 40, 3, 0);
    var h = r.hold(s);
    check(test, h != null, "The real realm keeps a hold for a town of the real brain");
    int unrest = h.unrest;
    Territory.deed(level, p, 0, Ladder.Crime.MURDER, new BlockPos(1005, 64, 1005), 2, level.getGameTime());
    check(test, h.unrest > unrest && r.fac[0].anger > 0, "A murder in the town makes it restless and angers its faction");
    s.state = SState.FALLEN.ordinal();
    check(test, Territory.garrisonClan(level, new BlockPos(1004, 64, 1004), 1) == 0, "A fallen town keeps no garrison at its posts");
    s.state = SState.THRIVING.ordinal();
    check(test, Territory.garrisonClan(level, new BlockPos(1004, 64, 1004), 1) == Denizens.FACTIONS[0].clan(), "A town's posts are manned by the faction that holds it now");
    s.faction = 2;
    check(test, Territory.garrisonClan(level, new BlockPos(1004, 64, 1004), 1) == Denizens.FACTIONS[2].clan(), "A conquered town's posts follow the conqueror");
    s.faction = 0;
    b.settle(2, dim, siteOf(2, true, 0), 1300, 64, 1000, 40, 3, 0);
    b.setRelation(0, 2, -80, 0);
    Diplomacy.invalidate();
    check(test, Territory.rival(level, new BlockPos(1004, 64, 1004)) == 2, "The night raiders at a post are the faction its owner is at odds with");
    b.setRelation(0, 2, 40, 0);
    check(test, Territory.rival(level, new BlockPos(1004, 64, 1004)) != 2, "Friends send no raiders");
    r.fac[0].need = 3;
    check(test, Economy.priceShift(r, 0) >= 15, "A faction that lacks food and blood raises its prices");
    b.reset();
    r.reset();
  }

  // ------------------------------------------------------------------ party bodies

  private static void bodies(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var server = level.getServer();
    var b = WorldBrain.get(server);
    var r = Realm.book(server);
    b.reset();
    r.reset();
    var dim = level.dimension().identifier();
    int px = p.getBlockX(), pz = p.getBlockZ();
    var from = b.settle(0, dim, siteOf(0, true, 0), px - 70, 64, pz, 40, 4, 0);
    var to = b.settle(0, dim, siteOf(0, false, 3), px + 70, 64, pz, 40, 2, 0);
    float[] cargo = new float[Realm.G];
    cargo[Realm.FOOD] = 30;
    var party = Parties.caravan(r, b, 0, from, to, cargo, 0, 0);
    check(test, party != null, "A caravan for the body test");
    if (party == null) return;
    party.at = 0.5;
    Parties.step(server, r, b, 100);
    boolean peaceful = level.getDifficulty() == net.minecraft.world.Difficulty.PEACEFUL;
    check(test, peaceful || !party.bodies.isEmpty(), "A caravan that passes a player steps into the world as bodies: " + party.bodies.size() + " (difficulty " + level.getDifficulty() + ")");
    int tagged = 0, guards = 0;
    net.minecraft.world.entity.Mob victim = null;
    for (var id : party.bodies) {
      var e = level.getEntity(id);
      if (e instanceof net.minecraft.world.entity.Mob m && m.getPersistentData().getStringOr("noctisParty", "").equals(party.id.toString())) {
        tagged++;
        if (m.getPersistentData().getIntOr("noctisGuard", 0) == 1) {
          guards++;
          victim = m;
        }
        check(test, Parties.anchorOf(m) != null, "A party's body knows the point it walks to");
      }
    }
    check(test, peaceful || (tagged == party.bodies.size() && tagged >= 2 && guards >= 1), "Every body is tagged with its party, and the caravan has guards: " + tagged + " bodies, " + guards + " guards");
    check(test, Parties.bodyCount(r) == party.bodies.size(), "The body count matches the party");
    org.slf4j.LoggerFactory.getLogger("noctis").info("[RealmTest] caravan bodies: {} ({} guards), difficulty {}", party.bodies.size(), guards, level.getDifficulty());
    if (victim != null) {
      int grudge = b.grudge(p.getUUID(), 0);
      int raided = r.count[Realm.Stat.CARAVANS_RAIDED.ordinal()];
      Parties.robbed(level, r, b, party, victim, p, level.getGameTime());
      check(test, b.grudge(p.getUUID(), 0) > grudge || b.esteem(p.getUUID(), 0) < 0 || r.count[Realm.Stat.CARAVANS_RAIDED.ordinal()] > raided, "Robbing a caravan costs the player with its faction");
    }
    // the bodies of a party that no longer exists are not kept
    for (var id : new java.util.ArrayList<>(party.bodies)) {
      var e = level.getEntity(id);
      if (e != null) e.discard();
    }
    party.bodies.clear();
    r.parties.clear();
    b.reset();
    r.reset();
  }

  // ------------------------------------------------------------------ persistence

  /** A hash of everything the brain decides on, independent of the order its maps iterate in. */
  private static long fingerprint(WorldBrain b) {
    long h = 17;
    for (int i = 0; i < F * F; i++) h = h * 31 + b.relations[i] * 7 + b.bias[i];
    for (int f = 0; f < F; f++) h = h * 31 + b.factions[f].strength + 3 * b.factions[f].food + 5 * b.factions[f].steel + 7 * b.factions[f].silver + b.factions[f].stance;
    var regions = new java.util.TreeMap<Long, WorldBrain.Region>();
    for (var r : b.regions.values()) regions.put(r.key, r);
    for (var r : regions.values()) h = h * 31 + r.key + 3 * r.owner + Arrays.hashCode(r.inf) + (r.contested ? 1 : 0);
    var settlements = new java.util.TreeMap<String, WorldBrain.Settlement>();
    for (var s : b.settlements.values()) settlements.put(s.id.toString(), s);
    for (var s : settlements.values()) h = h * 31 + s.faction * 13 + s.state * 17 + s.garrison * 19 + s.supplies * 23 + s.walls * 29;
    return h;
  }

  private static void persistence(GameTestHelper test) {
    var b = Sim.world(21);
    var r = Realm.fresh(21);
    Sim.run(b, r, 45, 21, false);
    check(test, r.count[Realm.Stat.WARS.ordinal()] > 0 || !r.chronicle.isEmpty(), "Forty-five days of simulation made history");
    var rt = Realm.CODEC.encodeStart(NbtOps.INSTANCE, r).getOrThrow();
    var bt = WorldBrain.CODEC.encodeStart(NbtOps.INSTANCE, b).getOrThrow();
    var r2 = Realm.CODEC.parse(NbtOps.INSTANCE, rt).getOrThrow();
    var b2 = WorldBrain.CODEC.parse(NbtOps.INSTANCE, bt).getOrThrow();
    check(test, Realm.CODEC.encodeStart(NbtOps.INSTANCE, r2).getOrThrow().equals(rt), "The realm survives a round trip through NBT unchanged");
    check(test, fingerprint(b2) == fingerprint(b), "The brain, with its lasting pull on relations, survives a round trip unchanged");
    check(test, r2.sieges.size() == r.sieges.size() && r2.parties.size() == r.parties.size() && r2.treaties.size() == r.treaties.size(), "The sieges, parties and treaties are all back");
    for (var s : r2.sieges) if (s.party != null) check(test, Parties.byId(r2, s.party) != null, "A siege finds its host after a reload");
    // the continuation is the same: the saved random stream makes the next twenty days identical
    var rep1 = Sim.run(b, r, 20, 21, false);
    var rep2 = Sim.run(b2, r2, 20, 21, false);
    check(test, rep1.chronicleHash == rep2.chronicleHash && Arrays.equals(r.count, r2.count), "After a reload the world continues exactly as it would have: " + rep1.chronicleHash + " against " + rep2.chronicleHash);
    var junk = new net.minecraft.nbt.CompoundTag();
    junk.putInt("v", 99);
    check(test, Realm.CODEC.parse(NbtOps.INSTANCE, junk).result().isPresent(), "A realm with nothing in it still loads");
    var bad = new net.minecraft.nbt.CompoundTag();
    var list = new net.minecraft.nbt.ListTag();
    var x = new net.minecraft.nbt.CompoundTag();
    x.putIntArray("v", new int[] {9, 99, -4, 1, 1, 1});
    x.putLongArray("l", new long[] {0, 5});
    list.add(x);
    bad.put("treaties", list);
    var parsed = Realm.CODEC.parse(NbtOps.INSTANCE, bad).result();
    check(test, parsed.isPresent() && parsed.get().treaties.isEmpty(), "A treaty with impossible factions is dropped, not loaded");
  }

  // ------------------------------------------------------------------ network

  private static void network(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var server = level.getServer();
    var b = WorldBrain.get(server);
    var r = Realm.book(server);
    b.reset();
    r.reset();
    var dim = level.dimension().identifier();
    b.settle(0, dim, siteOf(0, true, 0), p.getBlockX() + 100, 64, p.getBlockZ() + 100, 40, 3, 0);
    Diplomacy.sign(r, b, Realm.TRUCE, 0, 1, 0, 5, -1, 0);
    r.write(0, Realm.Ch.TRUCE, 0, 1, -1, 0, 0, 5, "");
    var snap = RealmNet.snap(p);
    check(test, snap != null && snap.grid().length == RealmNet.SIDE * RealmNet.SIDE && snap.rows().size() == F, "The snapshot has a full grid and a row for each of the nine");
    check(test, snap.treaties().size() == 1 && !snap.chronicle().isEmpty() && !snap.marks().isEmpty(), "The snapshot carries the treaties, the chronicle and the towns");
    var access = level.registryAccess();
    var out = new RegistryFriendlyByteBuf(Unpooled.buffer(), access);
    RealmNet.Snap.CODEC.encode(out, snap);
    byte[] first = new byte[out.readableBytes()];
    out.getBytes(out.readerIndex(), first);
    var in = new RegistryFriendlyByteBuf(Unpooled.wrappedBuffer(first), access);
    var back = RealmNet.Snap.CODEC.decode(in);
    check(test, in.readableBytes() == 0, "The snapshot is read to the last byte");
    var again = new RegistryFriendlyByteBuf(Unpooled.buffer(), access);
    RealmNet.Snap.CODEC.encode(again, back);
    byte[] second = new byte[again.readableBytes()];
    again.getBytes(again.readerIndex(), second);
    check(test, Arrays.equals(first, second), "The snapshot writes the same bytes after a round trip");
    check(test, first.length < 12000, "The snapshot is small: " + first.length + " bytes");
    RealmNet.send(p); // a player with no channel gets nothing and no exception
    b.reset();
    r.reset();
  }

  // ------------------------------------------------------------------ commands

  private static void commands(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var server = level.getServer();
    var dispatcher = server.getCommands().getDispatcher();
    var b = WorldBrain.get(server);
    var r = Realm.book(server);
    b.reset();
    r.reset();
    var dim = level.dimension().identifier();
    int n = 0;
    for (var e : WorldBrain.SITES.entrySet()) {
      int f = e.getValue().faction();
      b.settle(f, dim, e.getKey(), 200 * (f + 1) + e.getKey().length() * 7, 64, 100 * f + n * 30, 40, e.getValue().tier(), 0);
      if (++n >= 20) break;
    }
    var out = new WorldBrainTest.Capture();
    var admin = WorldBrainTest.source(test, out, LevelBasedPermissionSet.GAMEMASTER, p);
    var plain = WorldBrainTest.source(test, new WorldBrainTest.Capture(), LevelBasedPermissionSet.ALL, p);
    String[] words = {"economy", "economy vesper", "relations", "treaties", "wars", "parties", "director", "chronicle", "chronicle 5", "whispers", "cost", "simulate 3"};
    for (var w : words) {
      out.lines.clear();
      try {
        int res = dispatcher.execute("noctis world " + w, admin);
        check(test, res >= 0 && !out.lines.isEmpty(), "/noctis world " + w + " answers (" + out.lines.size() + " lines)");
      } catch (com.mojang.brigadier.exceptions.CommandSyntaxException ex) {
        check(test, false, "/noctis world " + w + " threw " + ex.getMessage());
      }
    }
    out.lines.clear();
    try {
      dispatcher.execute("noctis world economy", admin);
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException ignored) {
    }
    check(test, out.text().contains("House Vesper") && out.text().contains("Dawn Order"), "economy lists the factions");
    long chron = r.chronicle.size();
    long clock = r.clock;
    try {
      dispatcher.execute("noctis world simulate 5", admin);
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException ignored) {
    }
    check(test, r.chronicle.size() == chron && r.clock == clock, "simulate works on a copy and leaves the real world alone");
    boolean refused = false;
    try {
      dispatcher.execute("noctis world economy", plain);
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException ex) {
      refused = true;
    }
    check(test, refused, "A player without permission cannot read the realm");
    b.reset();
    r.reset();
  }

  // ------------------------------------------------------------------ the long run and its cost

  private static void longRun(GameTestHelper test) {
    var log = org.slf4j.LoggerFactory.getLogger("noctis");
    long seed = 7;
    var b = Sim.world(seed);
    var r = Realm.fresh(seed);
    int days = Integer.getInteger("noctis.simdays", 120);
    var rep = Sim.run(b, r, days, seed, true);
    for (var line : rep.lines) log.info("[RealmTest] {}", line);
    check(test, rep.failures.isEmpty(), "The simulated " + days + " days kept every invariant: " + rep.failures);
    var rep2 = Sim.run(Sim.world(seed), Realm.fresh(seed), days, seed, false);
    check(test, rep.chronicleHash == rep2.chronicleHash, "The same seed gives the same chronicle");
    var rep3 = Sim.run(Sim.world(seed + 1), Realm.fresh(seed + 1), days, seed + 1, false);
    check(test, rep3.chronicleHash != rep.chronicleHash, "Another seed gives another chronicle");
    double total = 0;
    for (int i = 0; i < 5; i++) total += rep.costMs[i];
    log.info("[RealmTest] realm cost {} ms per tick over {} days (economy {}, parties {}, diplomacy {}, director {}, talk {})", String.format("%.5f", total), days, String.format("%.5f", rep.costMs[0]), String.format("%.5f", rep.costMs[1]),
        String.format("%.5f", rep.costMs[2]), String.format("%.5f", rep.costMs[3]), String.format("%.5f", rep.costMs[4]));
    check(test, total < 0.05, "The realm costs under 0.05 ms per tick on average: " + total);
  }
}
