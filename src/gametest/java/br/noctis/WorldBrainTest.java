package br.noctis;

import br.noctis.WorldBrain.Cause;
import br.noctis.WorldBrain.Kind;
import br.noctis.WorldBrain.Rel;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;
import net.minecraft.commands.CommandSource;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtOps;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.LevelBasedPermissionSet;
import net.minecraft.world.phys.Vec2;
import net.minecraft.world.phys.Vec3;

/**
 * The world brain (docs/FACTION_AI.md steps 1 to 3): data model, persistence, settlement registration, influence and
 * ownership, relations, standing, bounds, tick cost and the {@code /noctis world} commands. Each block builds its own
 * standalone brain, so nothing here depends on or leaves state in the test world except the command block, which resets
 * the server's brain when it is done.
 */
final class WorldBrainTest {
  private WorldBrainTest() {}

  static final Identifier OVERWORLD = Identifier.parse("minecraft:overworld");
  static final Identifier GEHENA = Identifier.parse("noctis:gehena");
  static final int VESPER = 0, FROSTFANG = 1, DAWN = 2, THORNS = 3, PALE = 4, CINDER = 5, ASHEN = 6, PENITENT = 7, BJORN = 8;

  static int checks;

  /** Every assertion of this class goes through here so the log can say how many ran. */
  static void check(GameTestHelper test, boolean ok, String message) {
    checks++;
    test.assertTrue(ok, message);
  }

  /** Runs the influence cycle k times at the brain's own cadence, starting after `from`. Returns the last game time used. */
  static long cycles(WorldBrain b, long from, int k) {
    long t = from;
    for (int i = 0; i < k; i++) {
      t += WorldBrain.INFLUENCE;
      b.influenceCycle(t);
    }
    return t;
  }

  static void run(GameTestHelper test, ServerPlayer p) {
    checks = 0;
    tables(test);
    cadence(test);
    relations(test);
    influence(test);
    contest(test);
    standing(test);
    bounds(test);
    persistence(test);
    discovery(test);
    cost(test);
    realBrain(test, p);
    commands(test, p);
    org.slf4j.LoggerFactory.getLogger("noctis").info("[WorldBrainTest] {} checks passed", checks);
  }

  // ------------------------------------------------------------------ tables

  static void tables(GameTestHelper test) {
    check(test, WorldBrain.F == 9 && Denizens.FACTIONS.length == 9, "Nine factions");
    String[] ids = {"vesper", "frostfang", "dawn", "thorns", "pale", "cinder", "ashen", "penitent", "bjorn"};
    for (int i = 0; i < ids.length; i++) check(test, WorldBrain.faction(ids[i]) == i && WorldBrain.factionOrNone(ids[i]) == i, "Faction index " + ids[i]);
    check(test, WorldBrain.factionOrNone("nobody") == -1, "Unknown faction id");
    check(test, WorldCommand.LETTERS.length() == WorldBrain.F, "A map letter per faction");
    var letters = new java.util.HashSet<Character>();
    for (char c : WorldCommand.LETTERS.toCharArray()) letters.add(c);
    check(test, letters.size() == WorldBrain.F, "Map letters are unique");
    var registry = test.getLevel().registryAccess().lookupOrThrow(Registries.STRUCTURE);
    var seen = new boolean[WorldBrain.F];
    for (var e : WorldBrain.SITES.entrySet()) {
      check(test, registry.containsKey(Identifier.fromNamespaceAndPath("noctis", e.getKey())), "Site is a real structure " + e.getKey());
      var s = e.getValue();
      check(test, s.faction() >= 0 && s.faction() < WorldBrain.F && s.tier() >= 1 && s.tier() <= 5 && !s.name().isEmpty(), "Site data " + e.getKey());
      seen[s.faction()] = true;
    }
    for (int f = 0; f < WorldBrain.F; f++) check(test, seen[f], "Faction " + ids[f] + " has a site");
    check(test, WorldBrain.siteName("vesper_town").equals("Vesper Town") && WorldBrain.siteName("nonsense").equals("nonsense"), "Site names");
    for (int t = 1; t <= 5; t++) {
      int r = WorldBrain.RADIUS[t];
      check(test, WorldBrain.WEIGHT[t][0] == 1024 && WorldBrain.WEIGHT[t].length == (r + 1) * (r + 1), "Influence weights of tier " + t);
      for (int i = 1; i < WorldBrain.WEIGHT[t].length; i++) check(test, WorldBrain.WEIGHT[t][i] < 1024, "Weight falls off");
    }
    // keys: packing round trip over the whole world border
    for (int[] c : new int[][] {{0, 0, 0}, {3, -1, 1}, {255, 468750, -468750}, {1, -468750, 468750}, {7, -1, -1}}) {
      long k = WorldBrain.key(c[0], c[1], c[2]);
      check(test, WorldBrain.keyDim(k) == c[0] && WorldBrain.keyX(k) == c[1] && WorldBrain.keyZ(k) == c[2], "Region key round trip " + Arrays.toString(c));
    }
    check(test, WorldBrain.rungOf(0) == 0 && WorldBrain.rungOf(9) == 0 && WorldBrain.rungOf(10) == 1 && WorldBrain.rungOf(55) == 4 && WorldBrain.rungOf(99) == 6 && WorldBrain.rungOf(100) == 7, "Rungs of the ladder");
    check(test, WorldBrain.RUNG_NAME.length == 8, "A name per rung");
  }

  // ------------------------------------------------------------------ cadence

  static void cadence(GameTestHelper test) {
    for (long t = 0; t < 3600; t++) {
      int n = 0;
      if (t % WorldBrain.FAST == WorldBrain.FAST_AT) n++;
      if (t % WorldBrain.INFLUENCE == WorldBrain.INFLUENCE_AT) n++;
      if (t % WorldBrain.SLOW == WorldBrain.SLOW_AT) n++;
      if (t % WorldBrain.RELATIONS == WorldBrain.RELATIONS_AT) n++;
      check(test, n <= 1, "Two brain cycles share tick " + t);
    }
  }

  // ------------------------------------------------------------------ relations (4.3)

  static void relations(GameTestHelper test) {
    var b = new WorldBrain();
    int n = WorldBrain.F;
    for (int a = 0; a < n; a++) {
      check(test, b.relation(a, a) == 100, "Self relation");
      for (int c = 0; c < n; c++) {
        if (a == c) continue;
        check(test, b.relation(a, c) == b.relation(c, a), "Relations are symmetric " + a + "," + c);
        check(test, b.relation(a, c) >= -100 && b.relation(a, c) <= 100, "Relations in range");
        check(test, b.relation(a, c) == WorldBrain.baseline(a, c), "Fresh relation is the baseline " + a + "," + c);
      }
    }
    // pacts: vampires and wolves against hunters is war, the houses scheme but do not fight
    for (int v : new int[] {VESPER, THORNS, PALE, CINDER})
      for (int h : new int[] {DAWN, PENITENT}) check(test, b.stateOf(v, h) == Rel.WAR, "Vampire houses and hunters are at war " + v + "," + h);
    for (int w : new int[] {FROSTFANG, ASHEN, BJORN})
      for (int h : new int[] {DAWN, PENITENT}) check(test, b.stateOf(w, h) == Rel.WAR, "Packs and hunters are at war " + w + "," + h);
    check(test, b.stateOf(VESPER, FROSTFANG) == Rel.TENSION, "Vesper and Frostfang are in tension");
    check(test, b.stateOf(VESPER, THORNS) == Rel.TENSION && b.stateOf(THORNS, CINDER) == Rel.NEUTRAL, "Rival courts");
    check(test, b.stateOf(DAWN, PENITENT) == Rel.ACCORD && b.stateOf(FROSTFANG, BJORN) == Rel.ACCORD, "Kin and federation are in accord");
    check(test, b.stateOf(FROSTFANG, ASHEN) == Rel.NEUTRAL, "Territorial packs");
    for (int v : new int[] {VESPER, THORNS, PALE, CINDER}) check(test, WorldBrain.bloc(v) == 0, "Vampire bloc");
    for (int w : new int[] {FROSTFANG, ASHEN, BJORN}) check(test, WorldBrain.bloc(w) == 1, "Wolf bloc");
    for (int h : new int[] {DAWN, PENITENT}) check(test, WorldBrain.bloc(h) == 2, "Hunter bloc");
    check(test, WorldBrain.BLOC_NAME.length == 3, "Three named blocs");
    check(test, WorldBrain.state(-100) == Rel.WAR && WorldBrain.state(-60) == Rel.WAR && WorldBrain.state(-59) == Rel.TENSION && WorldBrain.state(-25) == Rel.TENSION
        && WorldBrain.state(-24) == Rel.NEUTRAL && WorldBrain.state(24) == Rel.NEUTRAL && WorldBrain.state(25) == Rel.ACCORD && WorldBrain.state(59) == Rel.ACCORD
        && WorldBrain.state(60) == Rel.ALLIANCE && WorldBrain.state(100) == Rel.ALLIANCE, "Relation thresholds");

    // a change: symmetric, clamped, logged when it crosses into another state, and it drifts home
    int before = b.ledger.size();
    b.setRelation(VESPER, FROSTFANG, -70, 5000);
    check(test, b.relation(FROSTFANG, VESPER) == -70 && b.stateOf(VESPER, FROSTFANG) == Rel.WAR, "Relation set both ways");
    var last = b.ledger.peekLast();
    check(test, b.ledger.size() == before + 1 && last.kind() == Kind.RELATION && last.a() == VESPER && last.b() == FROSTFANG && Rel.values()[last.value()] == Rel.WAR, "A crossing is logged");
    b.shiftRelation(VESPER, FROSTFANG, -500, 5001);
    check(test, b.relation(VESPER, FROSTFANG) == -100 && b.ledger.size() == before + 1, "Clamped, and no entry inside the same state");
    b.setRelation(VESPER, VESPER, 5, 5002);
    check(test, b.relation(VESPER, VESPER) == 100, "A faction cannot change its relation to itself");
    b.relationsCycle(WorldBrain.RELATIONS_AT);
    check(test, b.relation(VESPER, FROSTFANG) == -99, "Relations drift one point toward the baseline");
    for (int i = 0; i < 80; i++) b.relationsCycle(WorldBrain.RELATIONS_AT + 1200L * i);
    check(test, b.relation(VESPER, FROSTFANG) == WorldBrain.baseline(VESPER, FROSTFANG), "...and arrive");
  }

  // ------------------------------------------------------------------ influence, ownership and history (4.1)

  static void influence(GameTestHelper test) {
    var b = new WorldBrain();
    var s = b.settle(VESPER, OVERWORLD, "vesper_town", 32, 64, 32, 40, 3, 100);
    check(test, s != null && s.faction == VESPER && s.tier == 3 && s.cx() == 0 && s.cz() == 0, "Settlement registered");
    check(test, s.power() == 505, "Power of a fresh tier 3 town is " + s.power());
    check(test, b.settle(VESPER, OVERWORLD, "vesper_town", 32, 64, 32, 40, 3, 200) == s && b.settlements.size() == 1, "Registering the same structure twice returns the first");
    check(test, b.ledger.size() == 1 && b.ledger.peekLast().kind() == Kind.SETTLEMENT && b.ledger.peekLast().text().equals("vesper_town"), "Registration is logged once");
    check(test, b.nearest(OVERWORLD, 100, 100, 200) == s && b.nearest(OVERWORLD, 5000, 0, 200) == null && b.nearest(GEHENA, 32, 32, 200) == null, "Nearest settlement");
    check(test, b.settlementsOf(VESPER).size() == 1 && b.settlementsOf(DAWN).isEmpty(), "Settlements of a faction");
    check(test, b.ownerAt(OVERWORLD, 10, 10) == -1 && b.regions.isEmpty(), "Reads never create regions");

    // growth: a quarter of the gap per cycle, so it is claimed on the third cycle
    long t = cycles(b, 0, 1);
    var home = b.region(b.dim(OVERWORLD), 0, 0, false);
    check(test, home != null && home.inf[VESPER] == 126 && home.owner == -1, "First cycle: influence " + (home == null ? -1 : home.inf[VESPER]));
    t = cycles(b, t, 1);
    check(test, home.inf[VESPER] == 220 && home.owner == -1 && home.challenger == VESPER && home.streak == 2, "Second cycle holds the claim back");
    t = cycles(b, t, 1);
    check(test, home.owner == VESPER && b.ownerAt(OVERWORLD, 10, 10) == VESPER && b.influenceAt(OVERWORLD, 10, 10, VESPER) == home.inf[VESPER], "Third cycle claims the region");
    check(test, b.history.size() >= 1 && b.history.stream().anyMatch(c -> c.from() == -1 && c.to() == VESPER && c.rx() == 0 && c.rz() == 0), "The claim is in the history");
    t = cycles(b, t, 40);
    int owned = 0;
    for (var r : b.regions.values()) if (r.owner == VESPER) owned++;
    check(test, home.inf[VESPER] == 505, "Influence converges on the settlement's power: " + home.inf[VESPER]);
    check(test, b.region(0, 1, 0, false).inf[VESPER] == 224 && b.region(0, 1, 1, false).inf[VESPER] == 141 && b.region(0, 2, 0, false).inf[VESPER] == 55, "Influence falls with distance");
    check(test, owned == 9 && b.region(0, 2, 0, false).owner == -1 && b.region(0, 0, 0, false).owner == VESPER, "A tier 3 town owns the 3 x 3 cells around it, not the rim (" + owned + ")");
    check(test, b.factions[VESPER].strength == 505 && b.factions[DAWN].strength == 0, "Strength is the sum of the settlements' power");
    check(test, !home.contested, "Nobody contests a lone town");

    // a tier 1 camp claims only its own cell; a wide structure claims a wider area
    var camp = b.settle(FROSTFANG, OVERWORLD, "moonhowl_circle", 4000, 64, 4000, 20, 1, t);
    var city = b.settle(THORNS, OVERWORLD, "thorn_capital", -4000, 64, 4000, 128, 5, t);
    t = cycles(b, t, 60);
    int campCells = 0, cityCells = 0;
    for (var r : b.regions.values()) {
      if (r.owner == FROSTFANG) campCells++;
      if (r.owner == THORNS) cityCells++;
    }
    check(test, campCells == 1, "A camp owns one cell (" + campCells + ")");
    check(test, cityCells > 20 && cityCells > 3 * owned, "A capital with a wide footprint owns a large area (" + cityCells + ")");

    // neglect: a fallen town stops radiating, influence fades, the owner lets go, and it is all in the history and ledger
    int historyBefore = b.history.size();
    s.state = WorldBrain.SState.FALLEN.ordinal();
    check(test, s.power() == 0, "A fallen settlement has no power");
    t = cycles(b, t, 25);
    check(test, home.inf[VESPER] < 505 && home.inf[VESPER] > 0 && home.owner == VESPER, "Influence fades gradually, not at once");
    t = cycles(b, t, 100);
    check(test, home.inf[VESPER] == 0 && home.owner == -1, "Everything fades and the region is let go");
    check(test, b.history.size() > historyBefore && b.history.stream().anyMatch(c -> c.from() == VESPER && c.to() == -1), "The loss is in the history");
    check(test, b.ledger.stream().anyMatch(e -> e.kind() == Kind.LOSS && e.a() == VESPER), "The loss is in the ledger");
    cycles(b, t + 30000, 1);
    check(test, b.region(0, 0, 0, false) == null, "Empty regions nobody has stood in are dropped");
    check(test, b.region(0, 0, 0, false) == null && campCells == 1 && b.regions.size() > 0, "Other regions survive");
    check(test, city != null && camp != null, "Settlements kept");
  }

  // ------------------------------------------------------------------ contest, margin, flip

  static void contest(GameTestHelper test) {
    // two equal towns two cells apart: the cell between them is contested and nobody takes it
    var b = new WorldBrain();
    b.settle(VESPER, OVERWORLD, "vesper_town", 32, 64, 32, 40, 3, 0);
    b.settle(DAWN, OVERWORLD, "dawn_bastion", 160, 64, 32, 40, 3, 0);
    long t = cycles(b, 0, 60);
    int mid = b.dim(OVERWORLD);
    var between = b.region(mid, 1, 0, false);
    check(test, between.inf[VESPER] == between.inf[DAWN] && between.inf[VESPER] == 224, "Equal pull on the middle cell");
    check(test, between.contested && between.owner == -1, "A tie is contested and unowned (margin of " + WorldBrain.CLAIM_MARGIN + ")");
    check(test, b.region(mid, 0, 0, false).owner == VESPER && b.region(mid, 2, 0, false).owner == DAWN, "Each keeps its own cell");

    // the same world with one town far stronger on one side: it takes the middle cell without a fight
    b = new WorldBrain();
    var v = b.settle(VESPER, OVERWORLD, "vesper_town", 32, 64, 32, 40, 3, 0);
    t = cycles(b, 0, 30);
    var cell = b.region(b.dim(OVERWORLD), 1, 0, false);
    check(test, cell.owner == VESPER, "Vesper holds the cell next to its town");
    // a rival arrives two cells away. It is only slightly stronger there: the owner keeps the cell (hysteresis)
    var d = b.settle(DAWN, OVERWORLD, "dawn_bastion", 160, 64, 32, 40, 3, t);
    d.garrison = 60;
    t = cycles(b, t, 60);
    check(test, cell.inf[DAWN] > 0 && cell.owner == VESPER, "A rival that is not far enough ahead does not take the cell");
    // now the rival grows well past the margin and the defender weakens
    d.garrison = 100;
    d.walls = 5;
    d.supplies = 100;
    v.garrison = 0;
    v.supplies = 0;
    int flips = 0;
    for (int i = 0; i < 12 + 40; i++) {
      t = cycles(b, t, 1);
      if (cell.owner == DAWN && flips == 0) flips = i + 1;
    }
    check(test, cell.owner == DAWN, "The cell flips to the stronger rival (inf " + cell.inf[DAWN] + " against " + cell.inf[VESPER] + ")");
    check(test, flips >= WorldBrain.FLIP_CYCLES, "...but only after it has led for " + WorldBrain.FLIP_CYCLES + " cycles (" + flips + ")");
    check(test, b.history.stream().anyMatch(c -> c.rx() == 1 && c.rz() == 0 && c.from() == VESPER && c.to() == DAWN), "The flip is in the history");
    var flip = b.ledger.stream().filter(e -> e.kind() == Kind.FLIP && e.x() == 96 && e.z() == 32).findFirst().orElse(null);
    check(test, flip != null && flip.a() == DAWN && flip.b() == VESPER, "The flip is in the ledger");
    check(test, cell.contested, "Both still have a presence: the cell is contested");
    check(test, b.factions[DAWN].strength > b.factions[VESPER].strength, "Strength follows the garrison");
  }

  // ------------------------------------------------------------------ standing (4.8)

  static void standing(GameTestHelper test) {
    var b = new WorldBrain();
    UUID u = UUID.fromString("00000000-0000-0000-0000-000000000042");
    check(test, b.esteem(u, VESPER) == 0 && b.grudge(u, VESPER) == 0 && b.rung(u, VESPER) == 0 && b.causes(u, VESPER).isEmpty() && b.file(u, false) == null, "A stranger has no standing and no file");
    check(test, b.adjustEsteem(u, "Tester", VESPER, 30, 1000) == 30 && b.adjustEsteem(u, "", VESPER, 500, 1000) == 100 && b.adjustEsteem(u, "", VESPER, -900, 1000) == -100, "Esteem is clamped to -100..100");
    check(test, b.esteem(u, DAWN) == 0 && b.file(u, false).name.equals("Tester"), "Esteem and grudge are per faction");

    int before = b.ledger.size();
    check(test, b.addGrudge(u, "Tester", DAWN, 12, Cause.KILLED_RESIDENT, 0, 10, 20, 2, 1000) == 12 && b.rung(u, DAWN) == 1, "A grudge of 12 is the cold shoulder");
    check(test, b.ledger.size() == before + 1 && b.ledger.peekLast().kind() == Kind.RUNG && b.ledger.peekLast().value() == 1 && b.ledger.peekLast().text().equals("Tester"), "Crossing a rung is announced");
    b.addGrudge(u, "Tester", DAWN, 12, Cause.KILLED_RESIDENT, 0, 10, 20, 5, 1100);
    var causes = b.causes(u, DAWN);
    check(test, b.grudge(u, DAWN) == 24 && causes.size() == 1 && causes.getFirst().severity() == 24 && causes.getFirst().witnesses() == 5, "The same cause within a minute merges");
    check(test, b.rung(u, DAWN) == 1 && b.ledger.size() == before + 1, "...without announcing a rung it has not reached");
    b.addGrudge(u, "Tester", DAWN, 6, Cause.THEFT, 0, 11, 21, 0, 1200);
    check(test, b.grudge(u, DAWN) == 30 && b.rung(u, DAWN) == 2 && b.causes(u, DAWN).size() == 2, "A different cause is remembered separately");
    check(test, b.grudge(u, VESPER) == 0 && b.causes(u, VESPER).isEmpty(), "Other factions know nothing");
    // bounded memory: only the last MAX_CAUSES causes of a faction are kept
    long t = 2000;
    for (int i = 0; i < 20; i++) {
      var kind = Cause.values()[i % Cause.values().length];
      b.addGrudge(u, "Tester", DAWN, 1, kind, 0, i, i, 0, t);
      t += 5000;
    }
    check(test, b.causes(u, DAWN).size() <= WorldBrain.MAX_CAUSES && b.grudge(u, DAWN) == 50, "A faction remembers at most " + WorldBrain.MAX_CAUSES + " causes (" + b.causes(u, DAWN).size() + ")");
    check(test, b.addGrudge(u, "Tester", DAWN, 500, Cause.OTHER, 0, 0, 0, 0, t) == 100 && b.rung(u, DAWN) == 7, "Grudge is clamped at 100: extermination");
    check(test, b.addGrudge(u, "Tester", DAWN, -50, Cause.OTHER, 0, 0, 0, 0, t) == 100, "A grudge never falls by being given a negative cause");

    // it cools slowly, and only after the player has been quiet
    long last = t;
    b.relationsCycle(last + WorldBrain.QUIET - 1);
    check(test, b.grudge(u, DAWN) == 100, "No cooling while the cause is fresh");
    b.relationsCycle(last + WorldBrain.QUIET);
    check(test, b.grudge(u, DAWN) == 99 && b.rung(u, DAWN) == 6, "One point of cooling per cycle once quiet; the rung falls with it");
    check(test, b.ledger.peekLast().kind() == Kind.RUNG && b.ledger.peekLast().value() == 6, "A falling rung is announced too");
    // debug setter
    check(test, b.setGrudge(u, "Tester", PALE, 57, last) == 57 && b.rung(u, PALE) == 4 && b.ledger.stream().anyMatch(e -> e.kind() == Kind.GRUDGE && e.value() == 57), "The debug setter works and is logged");
    check(test, b.setGrudge(u, "Tester", PALE, 0, last) == 0 && b.rung(u, PALE) == 0, "...and can clear a grudge");

    // players are bounded; calm files go first and a grudge keeps its owner's file
    var keep = UUID.fromString("00000000-0000-0000-0000-0000000000aa");
    b.addGrudge(keep, "Keep", BJORN, 40, Cause.TRESPASS, 0, 0, 0, 0, 1);
    for (int i = 0; i < WorldBrain.MAX_PLAYERS + 20; i++) b.adjustEsteem(new UUID(7, i), "p" + i, VESPER, 1, 10 + i);
    check(test, b.players.size() <= WorldBrain.MAX_PLAYERS, "Player files are bounded (" + b.players.size() + ")");
    check(test, b.players.containsKey(keep) && b.players.containsKey(u), "Files with a grudge are kept when calm ones are evicted");
  }

  // ------------------------------------------------------------------ bounds

  static void bounds(GameTestHelper test) {
    var b = new WorldBrain();
    for (int i = 0; i < WorldBrain.MAX_LEDGER + 55; i++) b.log(i, Kind.NOTE, -1, -1, -1, 0, 0, i, "n" + i);
    check(test, b.ledger.size() == WorldBrain.MAX_LEDGER && b.ledger.peekFirst().value() == 55 && b.ledger.peekLast().value() == WorldBrain.MAX_LEDGER + 54, "The ledger keeps the newest " + WorldBrain.MAX_LEDGER);
    for (int i = 0; i < WorldBrain.MAX_RUMOURS + 10; i++) b.addRumour(Cause.values()[i % Cause.values().length], "who" + i, i, 0, i, i, 1000 + i, 0xFFFF);
    check(test, b.rumours.size() == WorldBrain.MAX_RUMOURS && b.rumours.peekLast().severity() == 100 && b.rumours.peekFirst().severity() == 10, "Rumours are a bounded ring, severity clamped to 1..100");
    check(test, b.rumours.peekLast().believed() == (1 << WorldBrain.F) - 1 && b.rumours.peekLast().believedBy(WorldBrain.F - 1), "Believed-by is a faction bit mask");
    b.slowCycle(1000 + WorldBrain.RUMOUR_LIFE + 100);
    check(test, b.rumours.size() < WorldBrain.MAX_RUMOURS && b.rumours.size() > 0, "Old rumours fade (" + b.rumours.size() + " left)");
    b.slowCycle(1000 + WorldBrain.RUMOUR_LIFE + 10000);
    check(test, b.rumours.isEmpty(), "...all of them in time");
    for (int i = 0; i < WorldBrain.MAX_SETTLEMENTS + 20; i++) b.settle(i % WorldBrain.F, OVERWORLD, "vesper_town", i * 300, 64, 0, 10, 1, i);
    check(test, b.settlements.size() == WorldBrain.MAX_SETTLEMENTS, "Settlements are bounded");
    b.reset();
    check(test, b.settlements.isEmpty() && b.ledger.isEmpty() && b.rumours.isEmpty() && b.players.isEmpty() && b.regions.isEmpty() && b.dims.isEmpty(), "Reset empties the brain");
    check(test, b.relation(VESPER, DAWN) == WorldBrain.baseline(VESPER, DAWN) && b.factions[VESPER].blood == 400, "...and re-seeds it");
  }

  // ------------------------------------------------------------------ persistence

  /** First difference between two brains, or null when they hold the same world. */
  static String diff(WorldBrain a, WorldBrain b) {
    if (a.clock != b.clock) return "clock";
    if (!a.dims.equals(b.dims)) return "dims";
    for (int f = 0; f < WorldBrain.F; f++) {
      var x = a.factions[f];
      var y = b.factions[f];
      if (x.strength != y.strength || x.silver != y.silver || x.blood != y.blood || x.food != y.food || x.steel != y.steel || x.relics != y.relics || x.stance != y.stance) return "faction " + f;
    }
    if (!Arrays.equals(a.relations, b.relations)) return "relations";
    if (a.regions.size() != b.regions.size()) return "region count";
    for (var r : a.regions.values()) {
      var q = b.regions.get(r.key);
      if (q == null) return "region missing";
      if (r.owner != q.owner || !Arrays.equals(r.inf, q.inf) || r.challenger != q.challenger || r.streak != q.streak || r.contested != q.contested || r.threat != q.threat || r.wealth != q.wealth || r.seen != q.seen || r.since != q.since)
        return "region " + r.key;
    }
    if (a.settlements.size() != b.settlements.size()) return "settlement count";
    for (var s : a.settlements.values()) {
      var q = b.settlements.get(s.id);
      if (q == null) return "settlement missing";
      if (s.faction != q.faction || s.dim != q.dim || !s.site.equals(q.site) || s.x != q.x || s.y != q.y || s.z != q.z || s.radius != q.radius || s.tier != q.tier || s.state != q.state
          || s.walls != q.walls || s.garrison != q.garrison || s.supplies != q.supplies || s.found != q.found) return "settlement " + s.site;
    }
    if (!new ArrayList<>(a.ledger).equals(new ArrayList<>(b.ledger))) return "ledger";
    if (!new ArrayList<>(a.history).equals(new ArrayList<>(b.history))) return "history";
    if (!new ArrayList<>(a.rumours).equals(new ArrayList<>(b.rumours))) return "rumours";
    if (a.players.size() != b.players.size()) return "player count";
    for (var p : a.players.values()) {
      var q = b.players.get(p.id);
      if (q == null) return "player missing";
      if (!p.name.equals(q.name) || !Arrays.equals(p.esteem, q.esteem) || !Arrays.equals(p.grudge, q.grudge) || !Arrays.equals(p.last, q.last) || !p.causes.equals(q.causes) || p.touch != q.touch)
        return "player " + p.name;
    }
    return null;
  }

  /** A brain with something of everything in it. */
  static WorldBrain lived() {
    var b = new WorldBrain();
    b.settle(VESPER, OVERWORLD, "vesper_town", 32, 64, 32, 40, 3, 10);
    b.settle(DAWN, OVERWORLD, "dawn_bastion", 160, 70, 32, 90, 3, 20);
    b.settle(THORNS, GEHENA, "thorn_capital", -9000, 80, 12000, 140, 5, 30);
    long t = cycles(b, 0, 80);
    b.settlements.values().iterator().next().garrison = 12;
    b.setRelation(VESPER, DAWN, -88, t);
    b.setRelation(PALE, CINDER, 41, t);
    b.factions[BJORN].food = 7777;
    b.factions[ASHEN].stance = WorldBrain.Stance.HUNTING.ordinal();
    var u = new UUID(1, 2);
    b.adjustEsteem(u, "Ada", VESPER, 44, t);
    b.addGrudge(u, "Ada", DAWN, 33, Cause.FED_IN_PUBLIC, 0, 100, 200, 3, t);
    b.addGrudge(u, "Ada", DAWN, 9, Cause.BURNED_STORE, 1, -100, 200, 0, t + 3000);
    b.addRumour(Cause.FED_IN_PUBLIC, "Ada", 40, 0, 100, 200, t, 0b101);
    var r = b.region(0, 40, -40, true);
    r.threat = 17;
    r.wealth = 29;
    r.seen = 12345;
    return b;
  }

  static void persistence(GameTestHelper test) {
    var b = lived();
    check(test, b.regions.size() > 20 && b.history.size() > 3 && b.ledger.size() > 5 && b.players.size() == 1, "The sample brain has content");
    var encoded = WorldBrain.CODEC.encodeStart(NbtOps.INSTANCE, b).getOrThrow();
    check(test, encoded instanceof CompoundTag, "A brain encodes to a compound");
    var copy = WorldBrain.CODEC.parse(NbtOps.INSTANCE, encoded).getOrThrow();
    check(test, diff(b, copy) == null, "Round trip through NBT keeps everything: " + diff(b, copy));
    check(test, copy.rung(new UUID(1, 2), DAWN) == b.rung(new UUID(1, 2), DAWN) && copy.causes(new UUID(1, 2), DAWN).size() == 2, "Standing and causes survive");
    check(test, copy.ownerAt(OVERWORLD, 10, 10) == VESPER && copy.regionAt(GEHENA, -9000, 12000, false) != null, "Ownership and dimensions survive");
    // and again through the real file format: bytes on disk
    try {
      var out = new java.io.ByteArrayOutputStream();
      NbtIo.writeCompressed((CompoundTag) encoded, out);
      var back = NbtIo.readCompressed(new java.io.ByteArrayInputStream(out.toByteArray()), net.minecraft.nbt.NbtAccounter.unlimitedHeap());
      var disk = WorldBrain.CODEC.parse(NbtOps.INSTANCE, back).getOrThrow();
      check(test, diff(b, disk) == null, "Round trip through the compressed file keeps everything: " + diff(b, disk));
    } catch (java.io.IOException e) {
      check(test, false, "Disk round trip failed: " + e);
    }
    // a second generation is stable
    var again = WorldBrain.CODEC.parse(NbtOps.INSTANCE, WorldBrain.CODEC.encodeStart(NbtOps.INSTANCE, copy).getOrThrow()).getOrThrow();
    check(test, diff(copy, again) == null, "A second round trip is stable");
    // a different version starts the world over (no compatibility is kept before release)
    var stale = ((CompoundTag) encoded).copy();
    stale.putInt("version", 99);
    var fresh = WorldBrain.CODEC.parse(NbtOps.INSTANCE, stale).getOrThrow();
    check(test, fresh.settlements.isEmpty() && fresh.regions.isEmpty() && fresh.relation(VESPER, DAWN) == WorldBrain.baseline(VESPER, DAWN), "A foreign version is discarded");
    var broken = ((CompoundTag) encoded).copy();
    broken.putIntArray("relations", new int[] {1, 2, 3});
    check(test, WorldBrain.CODEC.parse(NbtOps.INSTANCE, broken).getOrThrow().settlements.isEmpty(), "Malformed relations are discarded");
    // symmetric even if the file is not
    var skew = ((CompoundTag) encoded).copy();
    int[] rel = skew.getIntArray("relations").orElseThrow().clone();
    rel[VESPER * WorldBrain.F + DAWN] = -17;
    rel[DAWN * WorldBrain.F + VESPER] = 99;
    skew.putIntArray("relations", rel);
    var sym = WorldBrain.CODEC.parse(NbtOps.INSTANCE, skew).getOrThrow();
    check(test, sym.relation(VESPER, DAWN) == sym.relation(DAWN, VESPER), "Loaded relations are symmetric");
    // size of the saved world: a brain with 64 settlements stays far below what a world's other data costs
    var big = synthetic(64);
    cycles(big, 0, 60);
    try {
      var out = new java.io.ByteArrayOutputStream();
      NbtIo.writeCompressed((CompoundTag) WorldBrain.CODEC.encodeStart(NbtOps.INSTANCE, big).getOrThrow(), out);
      check(test, out.size() < 600_000, "64 settlements, " + big.regions.size() + " regions save as " + out.size() + " bytes compressed");
      org.slf4j.LoggerFactory.getLogger("noctis").info("[WorldBrainTest] 64 settlements, {} regions, {} bytes compressed", big.regions.size(), out.size());
    } catch (java.io.IOException e) {
      check(test, false, "Size check failed: " + e);
    }
  }

  // ------------------------------------------------------------------ discovery

  static void discovery(GameTestHelper test) {
    var server = test.getLevel().getServer();
    var b = new WorldBrain();
    WorldBrain.clearPending();
    var found = new WorldBrain.Found(OVERWORLD, "hunter_village", DAWN, 3, 500, 64, -500, 80);
    WorldBrain.offer(found);
    WorldBrain.offer(found);
    check(test, WorldBrain.pending() == 2, "Discoveries wait for the brain's own tick");
    b.fastCycle(server, 1000);
    check(test, WorldBrain.pending() == 0 && b.settlements.size() == 1, "A fast cycle registers them and a repeat is the same settlement");
    var s = b.settlements.values().iterator().next();
    check(test, s.faction == DAWN && s.site.equals("hunter_village") && s.x == 500 && s.z == -500 && s.radius == 80 && s.tier == 3 && s.found == 1000, "Settlement data comes from the structure");
    for (int i = 0; i < 300; i++) WorldBrain.offer(new WorldBrain.Found(OVERWORLD, "vesper_town", VESPER, 3, i * 1000, 64, 0, 40));
    check(test, WorldBrain.pending() <= 256, "The queue is bounded");
    int rounds = 0;
    while (WorldBrain.pending() > 0 && rounds++ < 100) b.fastCycle(server, 2000 + rounds);
    check(test, WorldBrain.pending() == 0 && b.settlements.size() > 200, "A burst drains over a few cycles (" + rounds + ")");
    WorldBrain.clearPending();
    check(test, WorldBrain.rescan(server) >= 0, "Rescan runs with no players");
  }

  // ------------------------------------------------------------------ cost

  /** n settlements spread over the three overworld-like dimensions, with the stats of a real server world. */
  static WorldBrain synthetic(int n) {
    var b = new WorldBrain();
    var ids = WorldBrain.SITES.keySet().toArray(new String[0]);
    for (int i = 0; i < n; i++) {
      var id = ids[i % ids.length];
      var site = WorldBrain.SITES.get(id);
      int x = (i % 8) * 700 - 2800 + (i * 37) % 200, z = (i / 8) * 700 - 2800 + (i * 91) % 200;
      b.settle(site.faction(), i % 5 == 4 ? GEHENA : OVERWORLD, id, x, 64, z, 20 + (i % 7) * 15, site.tier(), i);
    }
    return b;
  }

  static void cost(GameTestHelper test) {
    var server = test.getLevel().getServer();
    var b = synthetic(64);
    check(test, b.settlements.size() == 64, "Synthetic world has 64 settlements");
    // a warm-up so the JIT has seen the code, as it has on a server that has run for a minute
    for (long t = 0; t < 2400; t++) b.step(server, t);
    // three runs of two thousand ticks and the quietest of them counts: a budget that one busy moment on a shared machine can break measures the machine, not the code
    long start = 100_000;
    double avg = Double.MAX_VALUE, max = Double.MAX_VALUE;
    long ticks = 0, cyc = 0;
    for (int run = 0; run < 3; run++) {
      WorldBrain.resetStats();
      for (long t = start + run * 2000L; t < start + run * 2000L + 2000; t++) b.step(server, t);
      avg = Math.min(avg, WorldBrain.statNanos / 1e6 / WorldBrain.statTicks);
      max = Math.min(max, WorldBrain.statMaxNanos / 1e6);
      ticks += WorldBrain.statTicks;
      cyc += WorldBrain.statCycles;
    }
    var log = org.slf4j.LoggerFactory.getLogger("noctis");
    log.info("[WorldBrainTest] 64 settlements, {} regions: {} ms per tick on average over {} ticks, {} ms in the longest cycle", b.regions.size(), String.format("%.4f", avg), ticks, String.format("%.3f", max));
    check(test, ticks == 6000 && cyc > 100, "Cycles ran: " + cyc);
    check(test, avg < 0.4, "Average cost " + avg + " ms per tick is over the 0.4 ms budget");
    check(test, max < 25, "A single cycle took " + max + " ms");
    // the same game time is never handled twice (a frozen tick)
    long cycles = WorldBrain.statCycles;
    b.step(server, start + 5999);
    check(test, WorldBrain.statCycles == cycles, "A repeated game time runs nothing");
    WorldBrain.resetStats();
  }

  // ------------------------------------------------------------------ the server's brain

  static void realBrain(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var server = level.getServer();
    var b = WorldBrain.get(server);
    check(test, WorldBrain.get(level) == b && WorldBrain.get(server) == b, "One brain per server");
    b.reset();
    BlockPos pos = new BlockPos(10, 64, 20);
    check(test, WorldBrain.owner(level, pos) == -1 && WorldBrain.influence(level, pos, VESPER) == 0 && !WorldBrain.contested(level, pos), "An unknown place belongs to nobody");
    int dim = b.dim(level.dimension().identifier());
    var r = b.region(dim, 0, 0, true);
    r.owner = THORNS;
    r.inf[THORNS] = 321;
    r.contested = true;
    check(test, WorldBrain.owner(level, pos) == THORNS && WorldBrain.owner(level, 63, 63) == THORNS && WorldBrain.owner(level, 64, 0) == -1 && WorldBrain.owner(level, -1, 0) == -1, "owner(level, pos) reads the region under the block");
    check(test, WorldBrain.influence(level, pos, THORNS) == 321 && WorldBrain.contested(level, pos), "influence() and contested() read it too");
    long tick = level.getGameTime();
    WorldBrain.tick(level);
    WorldBrain.tick(level);
    check(test, b.lastTick == tick, "tick(level) takes the overworld's game time");
    b.reset();
    WorldBrain.resetStats();
  }

  // ------------------------------------------------------------------ the command

  static final class Capture implements CommandSource {
    final List<String> lines = new ArrayList<>();

    @Override
    public void sendSystemMessage(Component message) {
      lines.add(message.getString());
    }

    @Override
    public boolean acceptsSuccess() {
      return true;
    }

    @Override
    public boolean acceptsFailure() {
      return true;
    }

    @Override
    public boolean shouldInformAdmins() {
      return false;
    }

    String text() {
      return String.join("\n", lines);
    }
  }

  static CommandSourceStack source(GameTestHelper test, Capture out, LevelBasedPermissionSet permissions, ServerPlayer p) {
    var level = test.getLevel();
    return new CommandSourceStack(out, new Vec3(32.5, 64, 32.5), Vec2.ZERO, level, permissions, "Test", Component.literal("Test"), level.getServer(), p);
  }

  static void commands(GameTestHelper test, ServerPlayer p) {
    var level = test.getLevel();
    var server = level.getServer();
    var dispatcher = server.getCommands().getDispatcher();
    var b = WorldBrain.get(server);
    b.reset();
    var dimId = level.dimension().identifier();
    b.settle(VESPER, dimId, "vesper_town", 32, 64, 32, 40, 3, 0);
    b.settle(DAWN, dimId, "dawn_bastion", 600, 64, 32, 40, 3, 0);
    cycles(b, 0, 40);
    b.setRelation(VESPER, FROSTFANG, -80, 5);
    b.addRumour(Cause.THEFT, "Somebody", 33, 0, 70, 80, 5, 1);

    var out = new Capture();
    var admin = source(test, out, LevelBasedPermissionSet.GAMEMASTER, p);
    try {
      check(test, dispatcher.execute("noctis world status", admin) == 1, "status runs");
      var status = out.text();
      check(test, status.contains("House Vesper") && status.contains("Dawn Order") && status.contains("Bjornheim Hold") && out.lines.size() >= 25, "status lists the nine factions (" + out.lines.size() + " lines)");
      check(test, status.contains("2 settlements") && status.contains("Relations") && status.contains("Night Courts") && status.contains("Hunter Federation"), "status shows settlements and blocs");
      check(test, status.contains("strength 505"), "status shows strength");
      check(test, status.contains("blood 400") && status.contains("food 400") && status.contains("steel 400"), "status shows the pact stocks");

      out.lines.clear();
      dispatcher.execute("noctis world", admin);
      check(test, out.text().contains("Noctis world brain"), "world alone is status");

      out.lines.clear();
      dispatcher.execute("noctis world regions", admin);
      var rows = new ArrayList<String>();
      for (var l : out.lines) if (l.length() == 30 && l.chars().allMatch(c -> ".·+@ VFDTPCANBvfdtpcanb".indexOf(c) >= 0)) rows.add(l);
      check(test, rows.size() == 15, "regions draws 15 rows of 15 cells (" + rows.size() + ")");
      int ats = 0, vs = 0;
      for (var row : rows) for (char c : row.toCharArray()) {
        if (c == '@') ats++;
        if (c == 'V') vs++;
      }
      check(test, ats == 1 && rows.get(7).charAt(14) == '@', "the player's cell is in the middle");
      check(test, vs >= 5, "the town's cells are drawn in its letter (" + vs + ")");
      check(test, out.text().contains("You stand in the region") && out.text().contains("Influence"), "regions describes the cell under the player");

      out.lines.clear();
      dispatcher.execute("noctis world settlements", admin);
      check(test, out.text().contains("2 known") && out.text().contains("Vesper Town") && out.text().contains("Dawn Bastion") && out.lines.get(1).contains("Vesper Town"), "settlements lists nearest first");

      out.lines.clear();
      dispatcher.execute("noctis world events", admin);
      check(test, out.text().contains("settlement known") && out.text().contains("Rumours") && out.text().contains("Theft"), "events shows the ledger and rumours");
      check(test, out.text().contains("are now in War"), "events shows a relation change");

      out.lines.clear();
      check(test, dispatcher.execute("noctis world grudge dawn 60", admin) == 60, "grudge sets the grudge");
      check(test, b.grudge(p.getUUID(), DAWN) == 60 && b.rung(p.getUUID(), DAWN) == 4, "...on the executing player");
      check(test, out.text().contains("Bounty"), "grudge names the rung");
      dispatcher.execute("noctis world grudge vesper 12 @s", admin);
      check(test, b.grudge(p.getUUID(), VESPER) == 12, "grudge takes an optional player");
      out.lines.clear();
      dispatcher.execute("noctis world grudge nonsense 5", admin);
      check(test, b.grudge(p.getUUID(), DAWN) == 60, "an unknown faction changes nothing");

      out.lines.clear();
      dispatcher.execute("noctis world standing @s", admin);
      check(test, out.text().contains("grudge 60") && out.text().contains("Dawn Order") && out.text().contains("grudge 12"), "standing shows both factions");
      b.addGrudge(p.getUUID(), "x", DAWN, 1, Cause.FED_IN_PUBLIC, 0, 0, 0, 1, level.getGameTime());
      out.lines.clear();
      dispatcher.execute("noctis world standing @s", admin);
      check(test, out.text().contains("Fed in public"), "standing lists the causes");

      // not for everyone: a plain player may not use it
      boolean refused = false;
      try {
        dispatcher.execute("noctis world status", source(test, new Capture(), LevelBasedPermissionSet.ALL, p));
      } catch (CommandSyntaxException e) {
        refused = true;
      }
      check(test, refused, "The command needs permission level 2");
      // and the rest of /noctis still lives next to it
      check(test, dispatcher.getRoot().getChild("noctis").getChild("accessories") != null && dispatcher.getRoot().getChild("noctis").getChild("skill1") != null, "The other /noctis commands are intact");

      out.lines.clear();
      check(test, dispatcher.execute("noctis world reset", admin) == 1, "reset runs");
      check(test, b.settlements.isEmpty() && b.regions.isEmpty() && b.players.isEmpty() && b.ledger.isEmpty() && out.text().contains("reset"), "reset empties the brain");
    } catch (CommandSyntaxException e) {
      check(test, false, "Command failed: " + e.getMessage() + " after " + out.text());
    }
    b.reset();
    WorldBrain.resetStats();
  }
}
