package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;

/**
 * The people of the towns (docs/POPULATION.md): spots are read from built blocks, a town gets townsfolk by its size, a keeper for
 * every trade and guards, nobody stands in a wall, the dead are not replaced at once, a fallen town empties, nothing is saved or
 * built, and four peopled towns stay inside the tick budget.
 */
final class PopulaceTest {
  private PopulaceTest() {}

  private static final int SIZE = 40;

  /** What was built, so that it is taken down again: the platforms would shadow the ground later tests read. */
  private static final java.util.Set<BlockPos> BUILT = new java.util.HashSet<>();

  private static void set(ServerLevel l, BlockPos p, BlockState s) {
    BUILT.add(p.immutable());
    l.setBlock(p, s, Block.UPDATE_CLIENTS);
  }

  /** A square of paving with a workshop, a house with beds, stalls, a field, a fire and a sealed stone box. */
  private static void build(ServerLevel l, BlockPos c) {
    int h = SIZE / 2;
    for (int x = -h; x <= h; x++)
      for (int z = -h; z <= h; z++) {
        l.getChunk((c.getX() + x) >> 4, (c.getZ() + z) >> 4);
        for (int y = 0; y < 8; y++) set(l, c.offset(x, y, z), Blocks.AIR.defaultBlockState());
        set(l, c.offset(x, -1, z), Blocks.STONE_BRICKS.defaultBlockState());
      }
    house(l, c.offset(-14, 0, -14), 8);
    house(l, c.offset(6, 0, -14), 8);
    var bed = Blocks.RED_BED.defaultBlockState();
    for (int i = 0; i < 3; i++) {
      var at = c.offset(-12 + i * 2, 0, -12);
      set(l, at, bed.setValue(BedBlock.PART, BedPart.FOOT).setValue(BedBlock.FACING, net.minecraft.core.Direction.SOUTH));
      set(l, at.south(), bed.setValue(BedBlock.PART, BedPart.HEAD).setValue(BedBlock.FACING, net.minecraft.core.Direction.SOUTH));
    }
    set(l, c.offset(8, 0, -12), Blocks.ANVIL.defaultBlockState());
    set(l, c.offset(10, 0, -12), Blocks.BREWING_STAND.defaultBlockState());
    set(l, c.offset(12, 0, -12), Blocks.LECTERN.defaultBlockState());
    for (int i = 0; i < 4; i++) set(l, c.offset(-10 + i * 3, 0, 6), Blocks.BARREL.defaultBlockState());
    set(l, c.offset(0, 0, 0), Blocks.BELL.defaultBlockState());
    set(l, c.offset(3, 0, 3), Blocks.CRAFTING_TABLE.defaultBlockState());
    for (int x = 8; x <= 14; x++)
      for (int z = 8; z <= 14; z++) set(l, c.offset(x, -1, z), Blocks.FARMLAND.defaultBlockState());
    // a sealed box: nobody may appear inside it
    for (int x = -15; x <= -9; x++)
      for (int z = 9; z <= 15; z++)
        for (int y = 0; y <= 4; y++)
          if (x == -15 || x == -9 || z == 9 || z == 15 || y == 4) set(l, c.offset(x, y, z), Blocks.STONE.defaultBlockState());
  }

  private static void house(ServerLevel l, BlockPos at, int w) {
    for (int x = 0; x <= w; x++)
      for (int z = 0; z <= w; z++)
        for (int y = 0; y <= 4; y++)
          if (x == 0 || z == 0 || x == w || z == w || y == 4) set(l, at.offset(x, y, z), Blocks.SPRUCE_PLANKS.defaultBlockState());
    var door = Blocks.SPRUCE_DOOR.defaultBlockState();
    set(l, at.offset(w / 2, 0, w), door);
    set(l, at.offset(w / 2, 1, w), door.setValue(DoorBlock.HALF, DoubleBlockHalf.UPPER));
  }

  private static long blocks(ServerLevel l, BlockPos c) {
    long h = 1;
    int r = SIZE / 2;
    for (int x = -r; x <= r; x++)
      for (int z = -r; z <= r; z++)
        for (int y = -1; y < 8; y++) h = h * 31 + Block.getId(l.getBlockState(c.offset(x, y, z)));
    return h;
  }

  private static List<Mob> bodies(Populace.Town t) {
    var out = new ArrayList<Mob>();
    out.addAll(t.folk.values());
    out.addAll(t.keepers.values());
    return out;
  }

  static void run(GameTestHelper test, ServerPlayer unused) {
    var l = test.getLevel();
    var brain = WorldBrain.get(l.getServer());
    brain.reset();
    NpcBrain.GROUPS.clear();
    var book = Populace.book(l.getServer());
    book.census.clear();
    Populace.TOWNS.clear();
    var difficulty = l.getDifficulty();

    test.assertTrue(Populace.wanted(3, 0, 1) == 72 && Populace.wanted(3, 40, 1) == 62 && Populace.wanted(5, 0, 0) == 0, "Town size sets the townsfolk, residents thin them, a fallen town has none");
    test.assertTrue(Populace.trades(3, 0).length == 5 && Populace.trades(1, 2).length == 1 && Populace.trades(2, 4).length == 4, "Bigger towns cannot be without more trades");
    for (int f = 0; f < Denizens.FACTIONS.length; f++) {
      test.assertTrue(Populace.jobs(f).length >= 10, "Every faction has its townsfolk " + f);
      for (var job : TownLook.Job.values()) checkBody(test, TownLook.folk(f, job, 7));
      for (int role = 0; role < 5; role++) checkBody(test, TownLook.resident(f, role, 2, 4));
    }

    var c = test.absolutePos(new BlockPos(4, 30, 4));
    build(l, c);
    // earlier tests leave residents and guards about: the town starts empty
    for (var m : l.getEntitiesOfClass(Mob.class, new net.minecraft.world.phys.AABB(c).inflate(96, 48, 96), x -> x instanceof Denizens.Denizen || x instanceof net.minecraft.world.entity.raid.Raider || x instanceof TownFolk)) m.discard();
    var s = brain.settle(WorldBrain.faction("dawn"), l.dimension().identifier(), "dawn_bastion", c.getX(), c.getY(), c.getZ(), SIZE / 2, 3, l.getGameTime());
    long before = blocks(l, c);

    var town = new Populace.Town(s.id);
    town.layout = new TownLayout(l, s);
    long scan0 = System.nanoTime();
    for (int i = 0; i < 100 && !town.layout.done(); i++) town.layout.step(l, 50_000_000, false);
    long scanNs = System.nanoTime() - scan0;
    test.assertTrue(town.layout.done() && town.layout.count() > 40, "The town is read from its blocks (" + town.layout.count() + " spots)");
    for (var list : town.layout.spots)
      for (var p : list) {
        test.assertTrue(TownLayout.standable(l, p), "Every spot is a floor with two free blocks " + p);
        int dx = p.getX() - c.getX(), dz = p.getZ() - c.getZ();
        test.assertTrue(!(dx > -15 && dx < -9 && dz > 9 && dz < 15), "No spot inside a sealed box " + p);
        test.assertTrue(p.getY() < c.getY() + 4, "No spot on a roof " + p);
      }
    test.assertTrue(!town.layout.spots[TownLayout.FORGE].isEmpty() && !town.layout.spots[TownLayout.BREW].isEmpty() && !town.layout.spots[TownLayout.TRADE].isEmpty()
        && !town.layout.spots[TownLayout.HOME].isEmpty() && !town.layout.spots[TownLayout.FARM].isEmpty() && town.layout.gather != null, "Forge, still, counter, bed, field and square are found");

    long now = l.getGameTime() + 100;
    Populace.tend(l, s, town, now, Populace.MAX_FOLK);
    var roles = new java.util.HashSet<Integer>(town.keepers.keySet());
    test.assertTrue(roles.size() == 5, "A town of this size has a keeper for every trade " + roles);
    int want = Populace.wanted(3, 5, 1);
    test.assertTrue(town.folk.size() >= want - 2 && town.folk.size() <= want + 2, "Townsfolk by the size of the town: " + town.folk.size() + " of " + want);
    for (var m : bodies(town)) {
      test.assertTrue(TownLayout.standable(l, m.blockPosition()), "Nobody stands in a wall or in the air " + m.blockPosition());
      test.assertTrue(!m.shouldBeSaved(), "Town bodies are never written to the save");
    }
    if (difficulty != net.minecraft.world.Difficulty.PEACEFUL) {
      test.assertTrue(town.guards.size() >= 3, "A town has guards: " + town.guards.size());
      test.assertTrue(town.guards.stream().allMatch(NpcBrain::isGuard), "The guards keep posts");
    }
    int folk = town.folk.size(), guards = town.guards.size();
    var names = town.folk.values().stream().map(f -> f.getName().getString() + f.job()).sorted().toList();
    test.assertTrue(new java.util.HashSet<>(town.folk.values().stream().map(f -> f.faction() * 1000 + f.job().ordinal() * 100 + f.seed()).toList()).size() > folk / 2, "The townsfolk are not one person many times");
    Populace.tend(l, s, town, now + 20, Populace.MAX_FOLK);
    test.assertTrue(town.folk.size() == folk && town.keepers.size() == 5 && town.guards.size() == guards, "A second pass makes nobody twice");
    test.assertTrue(blocks(l, c) == before, "Peopling a town changes no block");

    // the dead are missed for a while
    var victim = town.folk.get(0);
    Populace.fell(l, victim, null, now);
    victim.discard();
    var smith = town.keepers.get(1);
    Populace.fell(l, smith, null, now);
    smith.discard();
    Populace.tend(l, s, town, now + 40, Populace.MAX_FOLK);
    test.assertTrue(!town.folk.containsKey(0) && !town.keepers.containsKey(1), "The dead are not replaced at once");
    var saved = Populace.load(book.save()).census(s.id);
    test.assertTrue(saved.dead.containsKey(0) && saved.dead.containsKey(1001) && saved.gen.get(0) == 1, "The town remembers its dead across a restart");
    Populace.tend(l, s, town, now + 40 + Populace.REFILL, Populace.MAX_FOLK);
    test.assertTrue(town.folk.containsKey(0) && town.keepers.containsKey(1), "After a day somebody else takes the place");

    // a marker resident who dies leaves a vacancy, and it is filled later
    var resident = Denizens.spawn(l, c.offset(2, 0, -4), s.faction, 2, 3);
    resident.mind.settlement = s.id;
    resident.mind.post = c.offset(2, 0, -4);
    Populace.fell(l, resident, null, now);
    resident.discard();
    test.assertTrue(book.census(s.id).vacancies.size() == 1 && Populace.load(book.save()).census(s.id).vacancies.size() == 1, "A lost resident is written down as a vacancy");
    Populace.tend(l, s, town, now + 80 + Populace.REFILL * 2, Populace.MAX_FOLK);
    test.assertTrue(book.census(s.id).vacancies.isEmpty(), "Somebody takes the post again after the raid is over");
    for (var d : l.getEntitiesOfClass(Denizens.Denizen.class, new net.minecraft.world.phys.AABB(c).inflate(SIZE, 10, SIZE))) if (!d.virtual) d.discard();

    // the places: people stand together, nobody on top of anybody, those at a station hold their pose
    var cellsUsed = new java.util.HashSet<BlockPos>();
    for (var st : town.layout.stations) test.assertTrue(cellsUsed.add(st.pos()), "One station to a spot " + st.pos());
    test.assertTrue(town.layout.stations.size() >= 15, "The town has places where people gather (" + town.layout.stations.size() + ")");
    test.assertTrue(town.folk.values().stream().filter(f -> !f.isRemoved() && f.act() != 0).count() >= 8, "People are at their stations");

    // a raid carries off a townsperson, who is not replaced at once
    var prisoner = town.folk.values().stream().filter(f -> !f.isRemoved()).findFirst().orElseThrow();
    Populace.taken(l, prisoner);
    prisoner.discard();
    Populace.tend(l, s, town, now + 40, Populace.MAX_FOLK);
    test.assertTrue(!town.folk.containsKey(prisoner.index), "Whoever was carried off is missed");

    // the town's fortunes
    long later = now + Populace.REFILL * 4;
    s.state = WorldBrain.SState.FALLEN.ordinal();
    Populace.tend(l, s, town, later, Populace.MAX_FOLK);
    for (var f : new ArrayList<>(town.folk.values())) if (f.isRemoved()) town.folk.values().remove(f);
    test.assertTrue(town.folk.values().stream().allMatch(f -> f.isRemoved()) && town.keepers.values().stream().allMatch(f -> f.isRemoved()), "A fallen town empties");
    s.state = WorldBrain.SState.THRIVING.ordinal();
    Populace.tend(l, s, town, later + Populace.REFILL / 4, Populace.MAX_FOLK);
    test.assertTrue(town.folk.size() > 0 && town.folk.size() < folk, "It fills again slowly: " + town.folk.size() + " of " + folk);
    Populace.tend(l, s, town, later + Populace.REFILL * 2, Populace.MAX_FOLK);

    // the same people come back
    town.send();
    book.census.clear();
    town.everFilled = false;
    Populace.tend(l, s, town, later + Populace.REFILL * 3, Populace.MAX_FOLK);
    test.assertTrue(town.folk.values().stream().map(f -> f.getName().getString() + f.job()).sorted().toList().equals(names), "Waking a town again brings the same people");

    // what is said follows the town
    var speaker = town.folk.values().iterator().next();
    s.state = WorldBrain.SState.BESIEGED.ordinal();
    test.assertTrue(TownBarks.mood(unused, speaker) == TownBarks.Mood.BESIEGED, "A besieged town speaks of the siege");
    s.state = WorldBrain.SState.STARVING.ordinal();
    var m = TownBarks.mood(unused, speaker);
    test.assertTrue(m == TownBarks.Mood.HUNGRY || m == TownBarks.Mood.HATED || m == TownBarks.Mood.BEAST, "A starving town speaks of bread " + m);
    s.state = WorldBrain.SState.THRIVING.ordinal();
    town.send();

    // the budget: four peopled towns, every body ticked as the server would
    var all = new ArrayList<Populace.Town>();
    var mobs = new ArrayList<Mob>();
    String[] hosts = {"vesper", "frostfang", "dawn", "thorns"};
    long passNs = 0;
    Populace.unticked = true;
    for (int i = 0; i < 4; i++) {
      var at = c.offset(0, 0, (i + 1) * (SIZE + 24));
      build(l, at);
      var st = brain.settle(WorldBrain.faction(hosts[i]), l.dimension().identifier(), "vesper_town", at.getX(), at.getY(), at.getZ(), SIZE / 2, 4, l.getGameTime());
      var t = new Populace.Town(st.id);
      t.layout = new TownLayout(l, st);
      while (!t.layout.done()) t.layout.step(l, 50_000_000, false);
      Populace.tend(l, st, t, later, Populace.MAX_FOLK);
      long t0 = System.nanoTime();
      for (int k = 0; k < 20; k++) Populace.tend(l, st, t, later + k * 20, Populace.MAX_FOLK);
      passNs += (System.nanoTime() - t0) / 20;
      all.add(t);
      mobs.addAll(bodies(t));
      mobs.addAll(t.guards);
    }
    Populace.unticked = false;
    for (var mob : mobs) mob.tickCount = 0;
    int ticks = 200;
    for (var mob : mobs) mob.tick();
    long t0 = System.nanoTime();
    for (int k = 0; k < ticks; k++)
      for (var mob : mobs) {
        mob.tickCount++;
        mob.tick();
      }
    double awake = (System.nanoTime() - t0) / 1e6 / ticks;
    for (var t : all) {
      for (var f : t.folk.values()) f.dormantUntil = Long.MAX_VALUE;
      for (var d : t.keepers.values()) d.dormantUntil = Long.MAX_VALUE;
    }
    t0 = System.nanoTime();
    for (int k = 0; k < ticks; k++)
      for (var mob : mobs) {
        mob.tickCount++;
        mob.tick();
      }
    double asleep = (System.nanoTime() - t0) / 1e6 / ticks;
    org.slf4j.LoggerFactory.getLogger("noctis").info("[PopulaceTest] scan {} ms; 4 towns: {} bodies, awake {} ms/tick, dormant {} ms/tick, population pass {} us per second",
        scanNs / 1_000_000, mobs.size(), String.format("%.2f", awake), String.format("%.2f", asleep), passNs / 1000);
    test.assertTrue(mobs.size() >= 80, "Four towns are well peopled: " + mobs.size());
    test.assertTrue(awake < 25, "Perf budget: four peopled towns stay under 25 ms a tick (" + awake + ")");
    test.assertTrue(passNs < 40_000_000, "Perf budget: the population pass of four towns stays under 40 ms a second (" + passNs / 1000 + " us)");

    for (var t : all) t.send();
    // top down, without neighbour updates or drops
    for (var p : BUILT.stream().sorted((a, b) -> b.getY() - a.getY()).toList()) l.setBlock(p, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
    BUILT.clear();
    brain.reset();
    NpcBrain.GROUPS.clear();
    book.census.clear();
  }

  private static void checkBody(GameTestHelper test, NemesisLook.Body body) {
    var parts = NemesisLook.parts();
    for (var piece : body.pieces()) test.assertTrue(parts.containsKey(piece.part()), "The part is drawn: " + piece.part());
  }
}
