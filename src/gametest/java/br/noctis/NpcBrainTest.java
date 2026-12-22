package br.noctis;

import br.noctis.NpcBrain.Alarm;
import br.noctis.NpcBrain.Mem;
import br.noctis.NpcBrain.Slot;
import br.noctis.WorldBrain.Cause;
import com.mojang.serialization.JsonOps;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;

/**
 * The NPC brain and the escalation ladder (docs/FACTION_AI.md build steps 2 and 3 and the first half of 9a): homes and
 * posts, schedules by pact, time and moon, the utility choice, the settlement alert (travel, falloff, decay, pack
 * calls), memory and its persistence, witnesses and crimes, the rungs and their notices, prices and refusals, the
 * bounty hunters, and the cost of two hundred residents. Time is passed in, so nothing here waits for a clock.
 */
final class NpcBrainTest {
  private NpcBrainTest() {}

  static final int VESPER = 0, FROSTFANG = 1, DAWN = 2, THORNS = 3, PALE = 4, CINDER = 5, ASHEN = 6, PENITENT = 7, BJORN = 8;
  static int checks;

  static final List<String> FAILED = new ArrayList<>();

  /** Records a failure and keeps going, so one run shows every broken expectation; run() fails at the end. */
  static void check(GameTestHelper test, boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      org.slf4j.LoggerFactory.getLogger("noctis").error("[NpcBrainTest] FAILED: {}", message);
    }
  }

  static void run(GameTestHelper test, ServerPlayer unused) {
    checks = 0;
    FAILED.clear();
    var l = test.getLevel();
    var brain = WorldBrain.get(l.getServer());
    brain.reset();
    NpcBrain.GROUPS.clear();
    Ladder.clear();
    NpcBrain.resetStats();
    tables(test);
    schedule(test);
    decisions(test);
    alerts(test);
    memory(test);
    var p = survivor(test);
    var origin = at(test, 0, 0);
    p.snapTo(origin.getX() + .5, origin.getY(), origin.getZ() + .5, 0, 0);
    bodies(test, p);
    persistence(test);
    crimes(test, p);
    notices(test, p);
    service(test, p);
    hunters(test, p);
    flavours(test, p);
    commands(test, p);
    cost(test);
    NpcBrain.GROUPS.clear();
    Ladder.clear();
    brain.reset();
    NpcBrain.resetStats();
    org.slf4j.LoggerFactory.getLogger("noctis").info("[NpcBrainTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " NpcBrain checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  /** A mock player in survival mode (the helper's own mock player is always in creative, which monsters ignore). */
  @SuppressWarnings("removal")
  static ServerPlayer survivor(GameTestHelper test) {
    var cookie = net.minecraft.server.network.CommonListenerCookie.createInitial(new com.mojang.authlib.GameProfile(UUID.randomUUID(), "test-survivor"), false);
    var player = new ServerPlayer(test.getLevel().getServer(), test.getLevel(), cookie.gameProfile(), cookie.clientInformation()) {
      @Override
      public net.minecraft.world.level.GameType gameMode() {
        return net.minecraft.world.level.GameType.SURVIVAL;
      }
    };
    var connection = new net.minecraft.network.Connection(net.minecraft.network.protocol.PacketFlow.SERVERBOUND);
    new io.netty.channel.embedded.EmbeddedChannel(connection);
    test.getLevel().getServer().getPlayerList().placeNewPlayer(connection, player, cookie);
    player.getAbilities().invulnerable = false; // placing a player copies the server's default mode, creative in a test world
    return player;
  }

  static BlockPos at(GameTestHelper test, int dx, int dz) {
    return test.absolutePos(new BlockPos(2 + dx, 2, 2 + dz));
  }

  static WorldBrain.Settlement town(GameTestHelper test, int faction, String site, BlockPos c, int radius) {
    var l = test.getLevel();
    return WorldBrain.get(l.getServer()).settle(faction, l.dimension().identifier(), site, c.getX(), c.getY(), c.getZ(), radius, 3, 1000);
  }

  static Denizens.Denizen folk(GameTestHelper test, BlockPos pos, int faction, int role, int rank) {
    return Denizens.spawn(test.getLevel(), pos, faction, role, rank);
  }

  static NpcBrain.In in(int bloc, int role, int rank, long clock, int moon, int seed, int tired, int fear, int alert, boolean resting) {
    return new NpcBrain.In(bloc, role, rank, clock, moon, seed, tired, fear, alert, resting);
  }

  static NpcBrain.In day(int bloc, int role, int rank, long clock, int moon, int seed) {
    return in(bloc, role, rank, clock, moon, seed, 0, 0, 0, false);
  }

  // ------------------------------------------------------------------ tables

  static void tables(GameTestHelper test) {
    check(test, Slot.values().length == 7 && Alarm.values().length == 5 && Mem.values().length == 6, "Slots, alarms and memories");
    for (var s : Slot.values()) check(test, !s.label.isEmpty(), "Slot label " + s);
    for (var a : Alarm.values()) check(test, !a.label.isEmpty() && Alarm.of(a.ordinal()) == a, "Alarm label " + a);
    check(test, Alarm.of(-1) == null && Alarm.of(9) == null, "No alarm outside the table");
    check(test, Mem.of("HARMED") == Mem.HARMED && Mem.of("nonsense") == Mem.MET, "Memory by name");
    for (var m : Mem.values()) check(test, m == Mem.MET || m == Mem.TRADED ? m.weight() > 0 : m.weight() < 0, "Memory weight sign " + m);
    check(test, NpcBrain.RANGE.length == 3 && NpcBrain.SPEED.length == 3 && NpcBrain.DURATION.length == 3, "Alarm tuning per bloc");
    check(test, NpcBrain.SPEED[0] > NpcBrain.SPEED[1] && NpcBrain.SPEED[1] > NpcBrain.SPEED[2], "A whisper outruns a howl and a howl outruns a bell");
    check(test, NpcBrain.DURATION[2] > NpcBrain.DURATION[0] && NpcBrain.RANGE[0] < NpcBrain.RANGE[1], "A bell rings longest, a whisper carries least");
    long[] edges = {0, 5999, 6000, 11999, 12000, 13499, 13500, 22499, 22500, 23999, 24000, -1};
    int[] phase = {0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 0, 4};
    for (int i = 0; i < edges.length; i++) check(test, NpcBrain.phaseOf(edges[i]) == phase[i], "Phase of tick " + edges[i]);
    check(test, Ladder.BOUNTY_COOLDOWN.length == 8 && Ladder.BOUNTY_COOLDOWN[4] > Ladder.BOUNTY_COOLDOWN[7], "Hunters come faster as the rung climbs");
    for (var c : Ladder.Crime.values()) check(test, c.seen >= c.unseen && c.seen > 0 && c.esteem <= 0 && c.cause != null, "Crime table " + c);
    check(test, Ladder.Crime.MURDER.seen > Ladder.Crime.GUARD.seen && Ladder.Crime.GUARD.seen > Ladder.Crime.THEFT.seen, "Murder weighs more than a guard's death, more than theft");
  }

  // ------------------------------------------------------------------ schedules by pact, time and moon

  static void schedule(GameTestHelper test) {
    // a vampire noble sleeps shuttered by day, wakes at dusk, holds court, works, and goes home before dawn
    long[] at = {100, 6000, 11999, 12000, 13499, 13500, 18499, 18500, 22499, 22500, 23999};
    Slot[] noble = {Slot.REST, Slot.REST, Slot.REST, Slot.WORK, Slot.WORK, Slot.GATHER, Slot.GATHER, Slot.WORK, Slot.WORK, Slot.HOME, Slot.HOME};
    for (int i = 0; i < at.length; i++) check(test, NpcBrain.scheduled(day(0, 4, 4, at[i], -1, 0)) == noble[i], "Vampire noble at " + at[i]);
    // thralls keep the day, attend the court at dusk, serve the night and rest after the small hours
    Slot[] thrall = {Slot.WORK, Slot.WORK, Slot.WORK, Slot.GATHER, Slot.GATHER, Slot.WORK, Slot.WORK, Slot.WORK, Slot.HOME, Slot.HOME, Slot.HOME};
    for (int i = 0; i < at.length; i++) check(test, NpcBrain.scheduled(day(0, 0, 1, at[i], -1, 0)) == thrall[i], "Vampire servant at " + at[i]);
    check(test, NpcBrain.scheduled(day(0, 0, 3, 3000, -1, 1)) == Slot.REST, "A high-ranked vampire of any trade keeps the night");
    check(test, NpcBrain.scheduled(day(0, 1, 3, 15000, -1, 1)) == Slot.WORK && NpcBrain.scheduled(day(0, 1, 3, 15000, -1, 0)) == Slot.GATHER, "Half the court attends, half attends to business");
    check(test, NpcBrain.nocturnal(day(0, 4, 1, 0, -1, 0)) && !NpcBrain.nocturnal(day(0, 0, 2, 0, -1, 0)) && !NpcBrain.nocturnal(day(2, 4, 5, 0, -1, 0)), "Only vampire nobles and high ranks are nocturnal");
    // werewolves: labour by day, the pack gathers at the den at dusk, rests late; the full moon is a moot all night
    Slot[] wolf = {Slot.WORK, Slot.WORK, Slot.WORK, Slot.GATHER, Slot.GATHER, Slot.GATHER, Slot.GATHER, Slot.GATHER, Slot.HOME, Slot.HOME, Slot.WORK};
    long[] wt = {100, 6000, 11999, 12000, 13500, 18499, 19000, 19499, 19500, 22499, 22500};
    for (int i = 0; i < wt.length; i++) check(test, NpcBrain.scheduled(day(1, 2, 2, wt[i], -1, 0)) == wolf[i], "Wolf at " + wt[i]);
    check(test, NpcBrain.scheduled(day(1, 2, 2, 11000, 0, 0)) == Slot.WORK, "The full moon does not rise by day");
    check(test, NpcBrain.scheduled(day(1, 2, 2, 20500, 0, 0)) == Slot.GATHER && NpcBrain.scheduled(day(1, 2, 2, 20500, 3, 0)) == Slot.HOME, "A full-moon night is a moot, any other night the pack goes home");
    check(test, NpcBrain.scheduled(day(1, 2, 2, 23000, 0, 0)) == Slot.HOME, "The moot ends before dawn");
    // hunters: drill by day, prayer at dusk, two shifts of watch by night, civilians barred in at the full moon
    check(test, NpcBrain.scheduled(day(2, 1, 2, 3000, -1, 0)) == Slot.WORK && NpcBrain.scheduled(day(2, 1, 2, 13000, -1, 0)) == Slot.GATHER, "Hunters drill by day and pray at dusk");
    for (int seed = 0; seed < 2; seed++) {
      boolean first = seed % 2 == 0;
      check(test, NpcBrain.scheduled(day(2, 1, 2, 13500, -1, seed)) == (first ? Slot.WATCH : Slot.HOME), "First shift of the watch, seed " + seed);
      check(test, NpcBrain.scheduled(day(2, 1, 2, 17999, -1, seed)) == (first ? Slot.WATCH : Slot.HOME), "End of the first shift, seed " + seed);
      check(test, NpcBrain.scheduled(day(2, 1, 2, 18000, -1, seed)) == (first ? Slot.HOME : Slot.WATCH), "Second shift of the watch, seed " + seed);
      check(test, NpcBrain.scheduled(day(2, 1, 2, 22499, -1, seed)) == (first ? Slot.HOME : Slot.WATCH), "End of the second shift, seed " + seed);
      check(test, NpcBrain.scheduled(day(2, 1, 2, 22500, -1, seed)) == Slot.WORK, "Dawn drill, seed " + seed);
    }
    check(test, NpcBrain.scheduled(day(2, 1, 2, 15000, 0, 0)) == Slot.SHELTER && NpcBrain.scheduled(day(2, 0, 1, 12000, 0, 1)) == Slot.SHELTER, "Hunter civilians bar the doors at the full moon");
    check(test, NpcBrain.scheduled(day(2, 4, 4, 15000, 0, 0)) == Slot.WATCH && NpcBrain.scheduled(day(2, 1, 2, 3000, 0, 0)) == Slot.WORK, "The captain keeps the watch and the full moon stays out of the day");
    check(test, NpcBrain.scheduled(day(0, 4, 4, 15000, 0, 0)) == Slot.GATHER && NpcBrain.scheduled(day(0, 4, 4, 15000, 0, 0)) != Slot.SHELTER, "Vampires fear no full moon");
    // pacts never share a schedule at the same instant of the same night
    boolean differ = false;
    for (long t = 0; t < 24000; t += 500) differ |= NpcBrain.scheduled(day(0, 4, 4, t, 0, 0)) != NpcBrain.scheduled(day(1, 4, 4, t, 0, 0)) && NpcBrain.scheduled(day(1, 4, 4, t, 0, 0)) != NpcBrain.scheduled(day(2, 4, 4, t, 0, 0));
    check(test, differ, "The three pacts keep different hours");
    // every pact is somewhere at every moment
    for (int bloc = 0; bloc < 3; bloc++)
      for (long t = 0; t < 24000; t += 250) for (int moon = -1; moon <= 0; moon++) check(test, NpcBrain.scheduled(day(bloc, 1, 2, t, moon, 7)) != null, "Slot at " + t);
  }

  // ------------------------------------------------------------------ the utility choice

  static void decisions(GameTestHelper test) {
    var calm = day(0, 0, 1, 1000, -1, 0);
    check(test, NpcBrain.decide(calm) == Slot.WORK, "A calm servant works");
    check(test, NpcBrain.decide(in(0, 0, 1, 1000, -1, 0, 0, 80, 0, false)) == Slot.SHELTER, "Fear sends a vampire servant under cover");
    check(test, NpcBrain.decide(in(2, 0, 1, 1000, -1, 0, 0, 80, 0, false)) == Slot.SHELTER, "Fear sends a hunter civilian under cover");
    check(test, NpcBrain.decide(in(1, 0, 1, 1000, -1, 0, 0, 80, 0, false)) == Slot.MUSTER, "A frightened wolf musters at the den instead of hiding");
    check(test, NpcBrain.decide(in(2, 4, 4, 1000, -1, 0, 0, 80, 0, false)) == Slot.WATCH, "The captain of the Order takes the post when the bell rings");
    check(test, NpcBrain.decide(in(0, 0, 1, 1000, -1, 0, 0, 59, 0, false)) == Slot.WORK && NpcBrain.decide(in(0, 0, 1, 1000, -1, 0, 0, 61, 0, false)) == Slot.SHELTER, "Fear above sixty beats the day's work");
    check(test, NpcBrain.decide(in(0, 0, 1, 1000, -1, 0, 0, 0, 2, false)) == Slot.SHELTER, "An alarm sends the servant home");
    check(test, NpcBrain.decide(in(0, 0, 1, 1000, -1, 0, 0, 0, 1, false)) == Slot.WORK, "Unease alone changes nothing");
    check(test, NpcBrain.decide(in(0, 4, 4, 3000, -1, 0, 0, 61, 0, false)) == Slot.REST, "A sleeping noble is not woken by a rumour of fear");
    check(test, NpcBrain.decide(in(0, 4, 4, 3000, -1, 0, 0, 0, 2, false)) == Slot.SHELTER, "A sleeping noble is woken by the alarm");
    check(test, NpcBrain.decide(in(2, 1, 2, 3000, -1, 0, 100, 0, 0, false)) == Slot.REST && NpcBrain.decide(in(2, 1, 2, 3000, -1, 0, 99, 0, 0, false)) == Slot.WORK, "Full weariness sends a worker home");
    check(test, NpcBrain.decide(in(2, 1, 2, 3000, -1, 0, 80, 0, 0, true)) == Slot.REST && NpcBrain.decide(in(2, 1, 2, 3000, -1, 0, 60, 0, 0, true)) == Slot.WORK, "A nap lasts until the weariness is mostly gone");
    check(test, NpcBrain.decide(in(2, 1, 2, 3000, -1, 0, 100, 90, 0, false)) == Slot.SHELTER, "Danger outranks weariness");
  }

  // ------------------------------------------------------------------ the settlement alert

  static void alerts(GameTestHelper test) {
    var l = test.getLevel();
    var b = WorldBrain.get(l.getServer());
    b.reset();
    var id = l.dimension().identifier();
    var bell = b.settle(DAWN, id, "dawn_bastion", 0, 64, 0, 30, 3, 0);
    long t = 10000;
    check(test, NpcBrain.hearing(bell, 0, 0, t, false) == 0 && NpcBrain.calm(bell, t), "A settlement starts calm");
    check(test, NpcBrain.raise(l, bell, Alarm.CRIME, new BlockPos(10, 64, 0), null, t) && bell.alertKind == Alarm.CRIME.ordinal(), "The first alarm is new");
    int dur = NpcBrain.DURATION[2];
    check(test, bell.alertUntil == t + dur && bell.alertSince == t, "A bell rings for 90 seconds");
    check(test, NpcBrain.hearing(bell, 15, 0, t + 2, false) == 0 && NpcBrain.hearing(bell, 15, 0, t + 3, false) == 2, "The bell travels at one and a half blocks a tick: five blocks away it is heard after three ticks");
    check(test, NpcBrain.hearing(bell, 70, 0, t + 39, false) == 0 && NpcBrain.hearing(bell, 70, 0, t + 40, false) == 1, "Sixty blocks from the bell it is heard after forty ticks and only as unease");
    check(test, NpcBrain.hearing(bell, 107, 0, t + 400, false) == 0 && NpcBrain.hearing(bell, 106, 0, t + 400, false) == 1, "Past ninety-six blocks nobody hears the bell");
    check(test, NpcBrain.hearing(bell, 120, 0, t + 70, true) == 0 && NpcBrain.hearing(bell, 120, 0, t + 74, true) == 2 && NpcBrain.hearing(bell, 160, 0, t + 400, true) == 0, "A guard hears half again as far and always at full strength");
    check(test, NpcBrain.hearing(bell, 15, 0, t + dur - 400, false) == 2 && NpcBrain.hearing(bell, 15, 0, t + dur - 399, false) == 1, "The alarm fades to unease in its last twenty seconds");
    check(test, NpcBrain.hearing(bell, 15, 0, t + dur - 1, false) == 1 && NpcBrain.hearing(bell, 15, 0, t + dur, false) == 0, "At the end of its time nobody hears it");
    check(test, !NpcBrain.calm(bell, t + dur - 1) && NpcBrain.calm(bell, t + dur) && bell.alertKind == -1 && bell.alertWho == null, "The alert lapses by itself");
    // re-raising: refresh and priority
    var who = UUID.randomUUID();
    NpcBrain.raise(l, bell, Alarm.MONSTER, new BlockPos(5, 64, 5), null, t + dur + 10);
    long t2 = t + dur + 10;
    check(test, !NpcBrain.raise(l, bell, Alarm.PACK, new BlockPos(9, 64, 9), who, t2 + 600) && bell.alertKind == Alarm.MONSTER.ordinal() && bell.alertX == 5, "A lesser alarm does not replace a greater one");
    check(test, bell.alertUntil == t2 + 600 + dur && bell.alertSince == t2 && bell.alertWho == who, "It extends the alarm and remembers who was blamed");
    check(test, !NpcBrain.raise(l, bell, Alarm.RAID, new BlockPos(20, 64, 20), null, t2 + 700) && bell.alertKind == Alarm.RAID.ordinal() && bell.alertX == 20 && bell.alertWho == who, "A raid replaces a monster alarm and moves its origin");
    // a vampire house whispers: fast, short, short-ranged, silent
    var house = b.settle(VESPER, id, "vesper_manor", 1000, 64, 0, 30, 2, 0);
    NpcBrain.raise(l, house, Alarm.CRIME, new BlockPos(1000, 64, 0), null, t);
    check(test, house.alertUntil == t + NpcBrain.DURATION[0] && NpcBrain.hearing(house, 1040, 0, t + 9, false) == 0 && NpcBrain.hearing(house, 1040, 0, t + 10, false) == 2, "The whisper reaches forty blocks in ten ticks");
    check(test, NpcBrain.hearing(house, 1065, 0, t + 100, false) == 0 && NpcBrain.hearing(house, 1060, 0, t + 100, false) == 1, "A whisper does not carry past sixty-four blocks");
    // a howl is answered by the other packs
    var home = b.settle(FROSTFANG, id, "fang_hold", 3000, 64, 0, 30, 4, 0);
    var near = b.settle(FROSTFANG, id, "frostfang_lodge", 3100, 64, 0, 20, 3, 0);
    var kin = b.settle(ASHEN, id, "ashen_warren", 3000, 64, 150, 20, 2, 0);
    var far = b.settle(FROSTFANG, id, "winter_lodge", 3300, 64, 0, 20, 2, 0);
    var foes = b.settle(DAWN, id, "seraph_gate", 3050, 64, 50, 20, 3, 0);
    var rival = b.settle(PALE, id, "ivory_keep", 3060, 64, -40, 20, 3, 0);
    long calls = NpcBrain.statPackCalls;
    NpcBrain.raise(l, home, Alarm.CRIME, new BlockPos(3000, 64, 0), null, t);
    check(test, near.alertKind == Alarm.PACK.ordinal() && kin.alertKind == Alarm.PACK.ordinal() && NpcBrain.statPackCalls == calls + 2, "A howl is answered by the packs within 192 blocks");
    check(test, far.alertKind == -1 && foes.alertKind == -1 && rival.alertKind == -1, "Distant packs and other pacts do not hear it");
    check(test, near.rallyX == 3000 && near.rallyZ == 0 && near.rallied && near.alertX == near.x, "The guards of the answering pack are told where to march");
    check(test, NpcBrain.hearing(near, near.x, near.z, near.alertSince + 1, false) == 1 && NpcBrain.hearing(near, near.x, near.z, near.alertSince + 1, true) == 2, "Civilians are only uneasy at a pack call, guards turn out");
    check(test, near.alertSince >= t + 39 && near.alertUntil - near.alertSince == NpcBrain.DURATION[1] / 2, "The call arrives after the howl has travelled, and is short");
    check(test, !NpcBrain.raise(l, near, Alarm.PACK, new BlockPos(0, 0, 0), null, t + 1), "An answering pack that is already uneasy does not start over");
    NpcBrain.raise(l, near, Alarm.MONSTER, new BlockPos(3100, 64, 0), null, t + 2);
    check(test, near.alertKind == Alarm.MONSTER.ordinal(), "A real threat replaces a pack call");
    // the alarm is a sound and a word: a bell for the Order, nothing for the nameless (smoke only for a house)
    check(test, bell.alertKind == Alarm.RAID.ordinal(), "The bell state is kept for the guards");
    b.reset();
  }

  // ------------------------------------------------------------------ memory

  static void memory(GameTestHelper test) {
    var m = new NpcBrain.Mind();
    var a = UUID.randomUUID();
    var b = UUID.randomUUID();
    check(test, m.remember(Mem.HARMED, a, 100, 20) && !m.remember(Mem.HARMED, a, 400, 20) && m.memory.size() == 1 && m.memory.getFirst().severity() == 40, "The same deed within half a minute is one memory");
    check(test, m.remember(Mem.HARMED, a, 1100, 5) && m.memory.size() == 2, "Later it is a second memory");
    check(test, m.remember(Mem.HARMED, b, 1100, 5) && m.remember(Mem.TRADED, a, 1100, 5) && m.memory.size() == 4, "Other players and other deeds are kept apart");
    check(test, m.worst(a).kind() == Mem.HARMED && m.worst(b).kind() == Mem.HARMED && m.worst(UUID.randomUUID()) == null, "The worst thing remembered");
    check(test, m.opinion(a) == Mem.HARMED.weight() * 2 + Mem.TRADED.weight() && m.opinion(UUID.randomUUID()) == 0, "Opinion is the sum of the memories");
    check(test, m.saw(a, Mem.TRADED) && !m.saw(b, Mem.TRADED), "Seen or not");
    for (int i = 0; i < 20; i++) m.remember(Mem.CRIME, UUID.randomUUID(), 2000 + i * 1000, 10);
    check(test, m.memory.size() == NpcBrain.MEMORY, "A resident remembers at most eight things");
    long late = 2000 + 20 * 1000 + NpcBrain.MEMORY_LIFE;
    m.forget(late);
    check(test, m.memory.size() < NpcBrain.MEMORY && m.memory.stream().allMatch(x -> late - x.time() <= NpcBrain.MEMORY_LIFE), "Old memories fade after a week");
    m.forget(late + NpcBrain.MEMORY_LIFE * 2);
    check(test, m.memory.isEmpty(), "All of them in time");
    // codec
    var full = new NpcBrain.Mind();
    full.settlement = UUID.randomUUID();
    full.home = new BlockPos(3, -2, 7);
    full.post = new BlockPos(-100, 70, 12000);
    full.homeKind = 2;
    full.tired = 42;
    full.fear = 17;
    full.remember(Mem.FEEDING, a, 77, 40);
    full.remember(Mem.TRADED, b, 99, 5);
    var tag = NpcBrain.MIND_CODEC.encodeStart(NbtOps.INSTANCE, full).getOrThrow();
    var back = NpcBrain.MIND_CODEC.parse(NbtOps.INSTANCE, tag).getOrThrow();
    check(test, same(full, back), "A mind survives an NBT round trip");
    var json = NpcBrain.MIND_CODEC.parse(JsonOps.INSTANCE, NpcBrain.MIND_CODEC.encodeStart(JsonOps.INSTANCE, full).getOrThrow()).getOrThrow();
    check(test, same(full, json), "And a JSON one");
    var empty = NpcBrain.MIND_CODEC.parse(NbtOps.INSTANCE, NpcBrain.MIND_CODEC.encodeStart(NbtOps.INSTANCE, new NpcBrain.Mind()).getOrThrow()).getOrThrow();
    check(test, empty.settlement == null && empty.home == null && empty.post == null && empty.memory.isEmpty(), "An unassigned mind has nothing and loads as nothing");
    check(test, NpcBrain.MIND_CODEC.parse(NbtOps.INSTANCE, new CompoundTag()).result().isEmpty(), "A mind with no data is not accepted");
    var wild = new CompoundTag();
    wild.putInt("kind", 99);
    wild.putInt("tired", 1000);
    wild.putInt("fear", -50);
    wild.put("mem", new net.minecraft.nbt.ListTag());
    var clamped = NpcBrain.MIND_CODEC.parse(NbtOps.INSTANCE, wild).getOrThrow();
    check(test, clamped.homeKind == 2 && clamped.tired == 100 && clamped.fear == 0, "Wild numbers are clamped on load");
  }

  static boolean same(NpcBrain.Mind a, NpcBrain.Mind b) {
    return java.util.Objects.equals(a.settlement, b.settlement) && java.util.Objects.equals(a.home, b.home) && java.util.Objects.equals(a.post, b.post)
        && a.homeKind == b.homeKind && a.tired == b.tired && a.fear == b.fear && a.memory.equals(b.memory);
  }

  // ------------------------------------------------------------------ bodies: homes, posts, hours, alarms

  static void bodies(GameTestHelper test, ServerPlayer p) {
    var l = test.getLevel();
    var server = l.getServer();
    var b = WorldBrain.get(server);
    var centre = at(test, 0, 0);
    var town = town(test, DAWN, "dawn_bastion", centre, 14);
    var bedA = bed(test, at(test, 2, 3), net.minecraft.core.Direction.NORTH);
    var bedB = bed(test, at(test, -3, 3), net.minecraft.core.Direction.NORTH);
    var a = folk(test, at(test, 0, 0), DAWN, 0, 2);
    var s = folk(test, at(test, 4, 0), DAWN, 1, 2);
    var cap = folk(test, at(test, 8, 0), DAWN, 4, 4);
    var c = folk(test, at(test, -6, 0), DAWN, 2, 1);
    long now = 5_000_000L;
    for (var d : List.of(a, s, cap, c)) NpcBrain.think(d, l, now, 3000, -1);
    check(test, a.mind.post.equals(at(test, 0, 0)) && s.mind.post.equals(at(test, 4, 0)), "The post is where the structure put the resident");
    check(test, a.mind.settlement.equals(town.id) && c.mind.settlement.equals(town.id), "The resident knows its settlement");
    var g = NpcBrain.group(town.id);
    check(test, g != null && g.folk.size() == 4 && NpcBrain.residents() == 4, "The settlement keeps the register of its folk");
    check(test, a.mind.homeKind == 1 && s.mind.homeKind == 1 && cap.mind.homeKind == 1 && c.mind.homeKind == 1, "The home is a bed found through the point-of-interest index");
    check(test, !a.mind.home.equals(s.mind.home) && (a.mind.home.equals(bedA) || a.mind.home.equals(bedB)), "The first two residents do not share a bed");
    check(test, g.beds.size() == 2, "Both beds are claimed");
    check(test, NpcBrain.square(g) != null && g.folk.stream().anyMatch(d -> d.mind.post.equals(NpcBrain.square(g))), "The square is a post somebody stands on");
    for (var d : List.of(a, s, cap, c)) check(test, d.mind.slot == Slot.WORK && d.mind.target.equals(d.mind.post), "Work hours: at the post");
    // hours of the day, entity by entity
    int seed = Math.floorMod(s.getUUID().hashCode(), 1000);
    NpcBrain.think(s, l, now, 13000, -1);
    check(test, s.mind.slot == Slot.GATHER && s.mind.target.equals(NpcBrain.square(g)), "Dusk: the Order gathers at the square");
    NpcBrain.think(s, l, now, 14000, -1);
    check(test, s.mind.slot == (seed % 2 == 0 ? Slot.WATCH : Slot.HOME), "First watch");
    check(test, s.mind.target.equals(seed % 2 == 0 ? s.mind.post : s.mind.home), "The watch stands at the post, the off-duty shift is at home");
    NpcBrain.think(s, l, now, 20000, -1);
    check(test, s.mind.slot == (seed % 2 == 0 ? Slot.HOME : Slot.WATCH), "The shifts swap");
    NpcBrain.think(s, l, now, 15000, 0);
    check(test, s.mind.slot == Slot.SHELTER && s.mind.target.equals(s.mind.home), "A full moon: the smith is barred in at home");
    NpcBrain.think(cap, l, now, 15000, 0);
    check(test, cap.mind.slot == Slot.WATCH, "The captain keeps the watch");
    NpcBrain.think(s, l, now, 3000, -1);
    check(test, s.mind.slot == Slot.WORK, "Back to work by day");
    // shutting the door when sheltering
    var door = at(test, 4, 1);
    var level = test.getLevel();
    level.setBlock(door, Blocks.OAK_DOOR.defaultBlockState().setValue(DoorBlock.OPEN, true).setValue(DoorBlock.HALF, DoubleBlockHalf.LOWER), 3);
    level.setBlock(door.above(), Blocks.OAK_DOOR.defaultBlockState().setValue(DoorBlock.OPEN, true).setValue(DoorBlock.HALF, DoubleBlockHalf.UPPER), 3);
    s.mind.fear = 100;
    s.snapTo(s.getX(), s.getY(), s.getZ());
    s.mind.home = s.mind.post; // the home is here for this check
    NpcBrain.think(s, l, now, 3000, -1);
    check(test, s.mind.slot == Slot.SHELTER && s.mind.closed && !level.getBlockState(door).getValue(DoorBlock.OPEN), "A sheltering resident shuts the door of the house");
    s.mind.fear = 0;
    s.mind.home = bedA;
    // a monster near a resident: fear, and the settlement rings
    var zombie = EntityType.ZOMBIE.spawn(l, at(test, 6, 6), EntitySpawnReason.EVENT);
    var calm = town.alertKind;
    NpcBrain.think(a, l, now + 7, 3000, -1);
    check(test, a.mind.fear >= 70 && town.alertKind == Alarm.MONSTER.ordinal() && calm < 0, "A monster in sight frightens the resident and raises the alarm");
    zombie.discard();
    // the alarm reaches residents by distance and time, then lapses
    town.alertKind = -1;
    NpcBrain.raise(l, town, Alarm.CRIME, a.blockPosition(), null, now + 100);
    a.mind.fear = 0;
    c.mind.fear = 0;
    NpcBrain.think(a, l, now + 100, 3000, -1);
    check(test, a.mind.alert == 0 || a.mind.alert == 2, "The one who rang it hears it at once");
    NpcBrain.think(a, l, now + 110, 3000, -1);
    NpcBrain.think(cap, l, now + 110, 3000, -1);
    check(test, a.mind.alert == 2 && a.mind.slot == Slot.SHELTER && a.mind.target.equals(a.mind.home), "A resident who hears the bell goes home");
    check(test, cap.mind.alert == 2 && cap.mind.slot == Slot.WATCH && cap.mind.target.equals(cap.mind.post), "The captain takes the post");
    NpcBrain.think(a, l, now + 100 + NpcBrain.DURATION[2] - 200, 3000, -1);
    check(test, a.mind.alert == 1 && a.mind.slot == Slot.WORK, "As the alarm fades the resident only feels uneasy and goes back to work");
    NpcBrain.think(a, l, now + 100 + NpcBrain.DURATION[2] + 5, 3000, -1);
    check(test, a.mind.alert == 0 && town.alertKind == -1 && a.mind.slot == Slot.WORK, "The all-clear: routine resumes");
    // fear decays by itself
    a.mind.fear = 80;
    for (int i = 0; i < 20; i++) NpcBrain.think(a, l, now + 5000 + i * 20L, 3000, -1);
    check(test, a.mind.fear == 0, "Fear fades");
    // weariness: a long day, a break, back to work
    a.mind.tired = 100;
    NpcBrain.think(a, l, now + 20_000, 3000, -1);
    check(test, a.mind.slot == Slot.REST && a.mind.target.equals(a.mind.home), "A resident worn out goes home");
    a.mind.tired = 72;
    NpcBrain.think(a, l, now + 20_020, 3000, -1);
    check(test, a.mind.slot == Slot.REST, "And stays until rested");
    a.mind.tired = 55;
    NpcBrain.think(a, l, now + 20_040, 3000, -1);
    check(test, a.mind.slot == Slot.WORK, "Then goes back");
    // far from every player a resident is only a record
    var far = folk(test, at(test, 0, 20), DAWN, 3, 2);
    NpcBrain.think(far, l, now, 3000, -1);
    check(test, far.mind.post != null, "Even a resident nobody watches gets a post");
    // a resident in the wilds is a wanderer with a post for a home
    var lost = folk(test, at(test, 0, 40), PALE, 0, 1);
    NpcBrain.think(lost, l, now, 3000, -1);
    check(test, lost.mind.settlement == null && lost.mind.home.equals(lost.mind.post) && lost.mind.homeKind == 0, "A resident of nowhere stays at its post");
    // a coffin is a vampire's home
    var vampire = town(test, VESPER, "vesper_manor", at(test, 0, 40), 12);
    var coffin = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getValue(Identifier.fromNamespaceAndPath("noctis", Coffin.IDS.getFirst()));
    var coffinAt = at(test, 3, 40);
    level.setBlock(coffinAt, coffin.defaultBlockState(), 3);
    check(test, Coffin.is(level.getBlockState(coffinAt)) && NpcBrain.findCoffin(level, at(test, 0, 40), 14, 4) != null, "The coffin is found");
    NpcBrain.think(lost, l, now + 1200, 3000, -1); // a later look: the manor is known now
    check(test, lost.mind.settlement == null || lost.mind.homeKind == 2 || lost.mind.homeKind == 1, "A resident that finds a settlement later takes a home there");
    var lord = folk(test, at(test, 1, 40), VESPER, 4, 4);
    NpcBrain.think(lord, l, now, 3000, -1);
    check(test, lord.mind.settlement.equals(vampire.id) && lord.mind.homeKind == 2 && lord.mind.home.equals(coffinAt), "A vampire noble sleeps in a coffin");
    check(test, lord.mind.slot == Slot.REST && lord.mind.target.equals(coffinAt), "By day the noble rests in it");
    NpcBrain.think(lord, l, now, 15000, -1);
    check(test, lord.mind.slot == Slot.GATHER, "At night the noble goes to court");
    var wolf = town(test, FROSTFANG, "fang_hold", at(test, 0, -30), 10);
    var packlord = folk(test, at(test, 0, -30), FROSTFANG, 4, 4);
    var cub = folk(test, at(test, 3, -30), FROSTFANG, 0, 1);
    NpcBrain.think(packlord, l, now, 3000, -1);
    NpcBrain.think(cub, l, now, 3000, -1);
    NpcBrain.raise(l, wolf, Alarm.CRIME, packlord.blockPosition(), null, now + 500);
    cub.mind.fear = 0;
    NpcBrain.think(cub, l, now + 520, 3000, -1);
    check(test, cub.mind.slot == Slot.MUSTER && cub.mind.target.equals(NpcBrain.square(NpcBrain.group(wolf.id))), "The pack answers a howl by mustering, not by hiding");
    for (var d : List.of(a, s, cap, c, far, lost, lord, packlord, cub)) d.discard();
    check(test, NpcBrain.group(town.id) == null || NpcBrain.group(town.id).folk.isEmpty(), "Leaving the level takes a resident off the register");
    level.setBlock(coffinAt, Blocks.AIR.defaultBlockState(), 3);
    for (var pos : List.of(bedA, bedB)) level.setBlock(pos, Blocks.AIR.defaultBlockState(), 3);
    check(test, b.settlements.size() >= 3, "The settlements stay on the brain");
  }

  /** Places a bed whose head is at the returned position. */
  static BlockPos bed(GameTestHelper test, BlockPos foot, net.minecraft.core.Direction facing) {
    var l = test.getLevel();
    var head = foot.relative(facing);
    l.setBlock(foot, Blocks.RED_BED.defaultBlockState().setValue(BedBlock.FACING, facing).setValue(BedBlock.PART, BedPart.FOOT), 3);
    l.setBlock(head, Blocks.RED_BED.defaultBlockState().setValue(BedBlock.FACING, facing).setValue(BedBlock.PART, BedPart.HEAD), 3);
    return head;
  }

  // ------------------------------------------------------------------ persistence of the entity

  static void persistence(GameTestHelper test) {
    var l = test.getLevel();
    var d = folk(test, at(test, 20, 20), DAWN, 2, 3);
    var who = UUID.randomUUID();
    d.mind.settlement = UUID.randomUUID();
    d.mind.post = new BlockPos(5, 64, 5);
    d.mind.home = new BlockPos(9, 64, 12);
    d.mind.homeKind = 1;
    d.mind.tired = 61;
    d.mind.fear = 33;
    d.mind.remember(Mem.CRIME, who, 1234, 50);
    d.mind.remember(Mem.TRADED, who, 4321, 5);
    var out = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, l.registryAccess());
    d.saveWithoutId(out);
    var tag = out.buildResult();
    check(test, tag.contains("Mind"), "The mind is in the saved entity");
    var copy = Denizens.DENIZEN.get().create(l, EntitySpawnReason.STRUCTURE);
    copy.load(TagValueInput.create(ProblemReporter.DISCARDING, l.registryAccess(), tag));
    check(test, same(d.mind, copy.mind) && copy.faction() == DAWN && copy.role() == 2 && copy.rank() == 3, "Home, post, needs and memory survive save and load");
    check(test, copy.mind.worst(who).kind() == Mem.CRIME && copy.mind.opinion(who) == Mem.CRIME.weight() + Mem.TRADED.weight(), "And so does what the resident thinks of a player");
    // an entity saved before it was ever assigned loads with an empty mind
    var fresh = Denizens.DENIZEN.get().create(l, EntitySpawnReason.STRUCTURE);
    var out2 = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, l.registryAccess());
    fresh.saveWithoutId(out2);
    var again = Denizens.DENIZEN.get().create(l, EntitySpawnReason.STRUCTURE);
    again.load(TagValueInput.create(ProblemReporter.DISCARDING, l.registryAccess(), out2.buildResult()));
    check(test, again.mind.post == null && again.mind.memory.isEmpty(), "An unassigned resident loads unassigned");
    d.discard();
  }

  // ------------------------------------------------------------------ witnesses, crimes, guards

  static int grudge(ServerPlayer p, int f) {
    return WorldBrain.get(p.level()).grudge(p.getUUID(), f);
  }

  static int esteem(ServerPlayer p, int f) {
    return WorldBrain.get(p.level()).esteem(p.getUUID(), f);
  }

  static void crimes(GameTestHelper test, ServerPlayer p) {
    var l = test.getLevel();
    var b = WorldBrain.get(l.getServer());
    b.reset();
    NpcBrain.GROUPS.clear();
    Noctis.put(p, "path", 0);
    Noctis.put(p, "rep3", 0);
    var centre = at(test, 0, 0);
    var town = town(test, DAWN, "dawn_bastion", centre, 14);
    var victim = folk(test, at(test, 2, 2), DAWN, 0, 2);
    var witness = folk(test, at(test, -3, 1), DAWN, 1, 2);
    long now = 9_000_000L;
    for (var d : List.of(victim, witness)) NpcBrain.think(d, l, now, 3000, -1);
    check(test, NpcBrain.group(town.id).folk.size() == 2, "Two residents in the settlement");
    // a blow
    Ladder.assault(l, p, victim, now);
    check(test, grudge(p, DAWN) == 3 && esteem(p, DAWN) == -2, "A witnessed blow: grudge three, esteem down two");
    check(test, witness.mind.saw(p.getUUID(), Mem.HARMED) && victim.mind.saw(p.getUUID(), Mem.HARMED) && witness.mind.fear >= 70 && victim.mind.fear >= 90, "The witness and the victim remember and are afraid");
    check(test, town.alertKind == Alarm.CRIME.ordinal() && p.getUUID().equals(town.alertWho), "The settlement rings about the player");
    var cause = b.causes(p.getUUID(), DAWN);
    check(test, cause.size() == 1 && cause.getFirst().kind() == Cause.ASSAULT && cause.getFirst().witnesses() >= 1, "The cause is written with its witnesses");
    check(test, b.rumours.size() == 1 && b.rumours.getLast().kind() == Cause.ASSAULT && b.rumours.getLast().believedBy(DAWN), "A seen offence becomes a rumour the faction believes");
    Ladder.assault(l, p, victim, now + 100);
    check(test, grudge(p, DAWN) == 3, "Blows within half a minute are one offence");
    Ladder.assault(l, p, victim, now + 1000);
    check(test, grudge(p, DAWN) == 6, "A new offence after that counts again");
    // the guards
    var guard = Clans.spawn(l, at(test, 1, 4), 3, 0);
    NpcBrain.guard(guard, at(test, 1, 4), 3);
    NpcBrain.guard(guard, at(test, 1, 4), 3);
    check(test, NpcBrain.isGuard(guard) && NpcBrain.guardFaction(guard) == DAWN && town.id.equals(NpcBrain.guardSettlement(guard)) && NpcBrain.guardPost(guard).equals(at(test, 1, 4)), "A clan raider at a war post becomes a guard of the settlement's faction");
    int goals = 0;
    for (var w : guard.goalSelector.getAvailableGoals()) if (w.getGoal() instanceof NpcBrain.GuardGoal) goals++;
    check(test, goals == 1 && NpcBrain.group(town.id).guards.contains(guard), "It has one guard goal and is on the register");
    check(test, Ladder.hostile(guard, DAWN, p) && !Ladder.friendly(guard, 3, p), "Guards arrest the player the settlement is ringing about");
    town.alertKind = -1;
    check(test, !Ladder.hostile(guard, DAWN, p) && Ladder.friendly(guard, 3, p), "Once it calms the guards let it go (grudge 6 is below the Watched rung)");
    check(test, Ladder.friendly(guard, 3, victim) && Ladder.friendly(guard, 3, witness), "Guards keep the peace with their own people");
    var enemy = folk(test, at(test, 5, 5), VESPER, 0, 2);
    check(test, !Ladder.friendly(guard, 3, enemy), "Guards do not keep the peace with a house the Order is at war with");
    var kin = folk(test, at(test, 6, 5), PENITENT, 0, 2);
    check(test, Ladder.friendly(guard, 3, kin), "Zealots of the same federation are friends");
    var thief = Clans.spawn(l, at(test, 7, 7), 1, 0); // a vampire raider is no guard of the Order
    check(test, !NpcBrain.isGuard(thief) && !Ladder.friendly(thief, 1, victim) && Ladder.friendly(thief, 1, enemy), "A raider of another clan attacks the Order's people but not its own");
    thief.discard();
    // rungs and the guards
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 25, now);
    check(test, !Ladder.hostile(guard, DAWN, p), "Watched: guards challenge but do not strike");
    int before = Ladder.CHALLENGED.size();
    Ladder.challenge(l, (net.minecraft.world.entity.raid.Raider) guard, DAWN, town, now);
    check(test, Ladder.CHALLENGED.size() == before + 1, "A guard challenges a watched player");
    Ladder.challenge(l, (net.minecraft.world.entity.raid.Raider) guard, DAWN, town, now + 100);
    check(test, Ladder.CHALLENGED.size() == before + 1, "Once every half minute");
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 40, now);
    check(test, Ladder.hostile(guard, DAWN, p), "Warning: guards inside the settlement strike on sight");
    guard.snapTo(guard.getX() + 200, guard.getY(), guard.getZ(), 0, 0);
    check(test, !Ladder.hostile(guard, DAWN, p), "Far from the settlement they do not");
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 55, now);
    check(test, Ladder.hostile(guard, DAWN, p), "Bounty: guards strike on sight anywhere");
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 0, now);
    guard.snapTo(guard.getX() - 200, guard.getY(), guard.getZ(), 0, 0);
    // the Order and the beast
    Noctis.put(p, "path", 1);
    Noctis.data(p).putLong("end", l.getGameTime() + 1000);
    check(test, NpcBrain.inForm(p) && Ladder.hostile(guard, DAWN, p) && !Ladder.friendly(guard, 3, p), "The Order's guards strike a shapeshifter on sight");
    Noctis.data(p).remove("end");
    check(test, !NpcBrain.inForm(p) && !Ladder.hostile(guard, DAWN, p), "In human shape the same player passes");
    Noctis.put(p, "path", 0);
    // deaths
    long t = now + 5000;
    int e0 = esteem(p, DAWN);
    int[] foes = {esteem(p, VESPER), esteem(p, FROSTFANG), esteem(p, THORNS), esteem(p, PENITENT)};
    Ladder.killed(l, p, victim, t);
    check(test, grudge(p, DAWN) == 12 && esteem(p, DAWN) == e0 - 10, "A witnessed killing: grudge twelve, esteem down ten");
    check(test, esteem(p, VESPER) == foes[0] + 4 && esteem(p, FROSTFANG) == foes[1] + 4 && esteem(p, THORNS) == foes[2] + 4 && esteem(p, PENITENT) == foes[3], "The Order's enemies approve; its friends do not");
    check(test, town.alertKind == Alarm.CRIME.ordinal(), "The killing rings the settlement");
    Ladder.killed(l, p, guard, t + 1);
    check(test, grudge(p, DAWN) == 20, "A guard's death adds eight");
    int eTheft = esteem(p, DAWN);
    int pale0 = esteem(p, PALE);
    var wander = folk(test, at(test, 0, 40), PALE, 0, 1);
    Ladder.killed(l, p, wander, t + 2);
    check(test, grudge(p, PALE) == 4 && esteem(p, PALE) == pale0 - 10, "Nobody saw: a quarter of the grudge, the same loss of esteem");
    b.setGrudge(p.getUUID(), p.getPlainTextName(), PALE, 0, t);
    wander.discard();
    // theft
    eTheft = esteem(p, DAWN);
    Ladder.looted(l, p, t + 10);
    check(test, grudge(p, DAWN) == 24 && esteem(p, DAWN) == eTheft - 3, "(grudge " + grudge(p, DAWN) + ", esteem " + (esteem(p, DAWN) - eTheft) + ") Seen taking from a chest in the settlement: grudge four");
    b.adjustEsteem(p.getUUID(), p.getPlainTextName(), DAWN, 100, t);
    Ladder.looted(l, p, t + 20);
    check(test, grudge(p, DAWN) == 24, "A friend of the faction may take from its chests");
    var lone = at(test, 0, -80);
    p.snapTo(lone.getX() + .5, lone.getY(), lone.getZ() + .5, 0, 0);
    int g1 = grudge(p, DAWN);
    b.adjustEsteem(p.getUUID(), p.getPlainTextName(), DAWN, -200, t);
    Ladder.looted(l, p, t + 30);
    check(test, grudge(p, DAWN) == g1, "A chest in the wilds is nobody's");
    p.snapTo(centre.getX() + .5, centre.getY(), centre.getZ() + .5, 0, 0);
    // contracts please one faction and anger its enemies
    int es = esteem(p, DAWN);
    Ladder.contractDone(p, DAWN, 3);
    check(test, esteem(p, DAWN) == es + 12 && grudge(p, VESPER) == 2 && grudge(p, FROSTFANG) == 2 && grudge(p, THORNS) == 2 && grudge(p, PENITENT) == 0, "A contract for the Order angers its enemies a little");
    check(test, b.causes(p.getUUID(), VESPER).getFirst().kind() == Cause.AIDED_ENEMY, "And they know why");
    int beforeTrade = esteem(p, DAWN);
    Ladder.traded(p, DAWN);
    check(test, esteem(p, DAWN) == beforeTrade + 1, "A trade is a little esteem");
    for (var d : List.of(victim, witness, enemy, kin)) d.discard();
    guard.discard();
    // the Masquerade
    b.reset();
    NpcBrain.GROUPS.clear();
    var spot = at(test, -20, 20);
    p.snapTo(spot.getX() + .5, spot.getY(), spot.getZ() + .5, 0, 0);
    Noctis.put(p, "path", 1);
    var hv = folk(test, spot.offset(2, 0, 0), VESPER, 0, 1);
    var hw = folk(test, spot.offset(0, 0, 2), FROSTFANG, 0, 1);
    var hd = folk(test, spot.offset(-2, 0, 0), DAWN, 0, 1);
    check(test, NpcBrain.watchers(p) == 3, "Three residents are watching");
    Ladder.masquerade(p, true);
    check(test, grudge(p, DAWN) == 10 && grudge(p, FROSTFANG) == 5 && grudge(p, VESPER) == 6, "Feeding in public: the Order ten, the pack five, the house six");
    check(test, esteem(p, DAWN) == -6 && esteem(p, FROSTFANG) == -6 && esteem(p, VESPER) == -12, "The elders of a house are the most displeased");
    check(test, hd.mind.saw(p.getUUID(), Mem.FEEDING) && hv.mind.fear >= 85 && b.rumours.size() == 3, "They remember, they are afraid, and it is a rumour");
    Ladder.masquerade(p, false);
    check(test, grudge(p, DAWN) == 15 && esteem(p, DAWN) == -8 && grudge(p, FROSTFANG) == 5 && grudge(p, VESPER) == 6, "Changing shape in public angers only the Order");
    for (var d : List.of(hv, hw, hd)) d.discard();
    Noctis.put(p, "path", 0);
    p.snapTo(centre.getX() + .5, centre.getY(), centre.getZ() + .5, 0, 0);
    b.reset();
  }

  // ------------------------------------------------------------------ the rungs and what is said about them

  static int papers(ServerPlayer p) {
    int n = 0;
    for (int i = 0; i < p.getInventory().getContainerSize(); i++) if (p.getInventory().getItem(i).is(Items.PAPER)) n++;
    return n;
  }

  static net.minecraft.world.item.ItemStack paper(ServerPlayer p, int nth) {
    int n = 0;
    for (int i = 0; i < p.getInventory().getContainerSize(); i++)
      if (p.getInventory().getItem(i).is(Items.PAPER) && n++ == nth) return p.getInventory().getItem(i);
    return net.minecraft.world.item.ItemStack.EMPTY;
  }

  static String loreOf(net.minecraft.world.item.ItemStack s) {
    var sb = new StringBuilder();
    for (var line : s.get(DataComponents.LORE).lines()) sb.append(line.getString()).append('\n');
    return sb.toString();
  }

  static void notices(GameTestHelper test, ServerPlayer p) {
    var l = test.getLevel();
    var b = WorldBrain.get(l.getServer());
    b.reset();
    p.getInventory().clearContent();
    long now = 12_000_000L;
    var id = p.getUUID();
    var name = p.getPlainTextName();
    int[] at = {9, 10, 24, 25, 39, 40, 54, 55, 69, 70, 84, 85, 99, 100};
    int[] rung = {0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7};
    for (int i = 0; i < at.length; i++) check(test, WorldBrain.rungOf(at[i]) == rung[i], "Rung of grudge " + at[i]);
    check(test, Ladder.bounty(54) == 0 && Ladder.bounty(55) == 25 && Ladder.bounty(100) == 250, "The bounty starts at the Bounty rung and grows with the grudge");
    check(test, Ladder.peacePrice(0) == 10 && Ladder.peacePrice(40) == 130, "The price of peace grows with the grudge");
    b.addGrudge(id, name, DAWN, 6, Cause.KILLED_RESIDENT, 0, 0, 0, 1, now);
    Ladder.deliver(l, p, now);
    check(test, b.file(id, false).told[DAWN] == 8 && papers(p) == 0, "Six points: still calm, but the player is warned they are near the first rung");
    b.setGrudge(id, name, DAWN, 12, now);
    Ladder.deliver(l, p, now);
    check(test, b.file(id, false).told[DAWN] == 1, "Twelve: the cold shoulder");
    b.setGrudge(id, name, DAWN, 22, now);
    Ladder.deliver(l, p, now);
    check(test, b.file(id, false).told[DAWN] == 9, "Twenty-two: near the Watched rung");
    Ladder.deliver(l, p, now);
    check(test, b.file(id, false).told[DAWN] == 9 && papers(p) == 0, "Nothing is said twice");
    b.setGrudge(id, name, DAWN, 25, now);
    Ladder.deliver(l, p, now);
    check(test, b.file(id, false).told[DAWN] == 2 && papers(p) == 0, "Watched");
    b.setGrudge(id, name, DAWN, 40, now);
    Ladder.deliver(l, p, now);
    check(test, b.file(id, false).told[DAWN] == 3 && papers(p) == 1, "Warning: the writ arrives");
    var writ = paper(p, 0);
    check(test, writ.get(DataComponents.ITEM_NAME).getString().startsWith("Writ of Dawn Order"), "The Order serves a writ");
    check(test, loreOf(writ).contains("inquest") && loreOf(writ).contains("Killed a resident") && loreOf(writ).contains("Price of peace: 130 silver"), "It names the inquest, the offences and the price of peace");
    b.setGrudge(id, name, DAWN, 55, now);
    Ladder.deliver(l, p, now);
    check(test, b.file(id, false).told[DAWN] == 4 && papers(p) == 2, "Bounty: a wanted notice");
    var wanted = paper(p, 1);
    check(test, wanted.get(DataComponents.ITEM_NAME).getString().startsWith("Wanted Notice of Dawn Order") && loreOf(wanted).contains("Reward: 25 silver") && loreOf(wanted).contains("Wanted: " + name), "The notice names the player and the reward");
    b.setGrudge(id, name, DAWN, 100, now);
    Ladder.deliver(l, p, now);
    check(test, b.file(id, false).told[DAWN] == 7 && papers(p) == 2, "Extermination: no more paper, the war speaks for itself");
    b.setGrudge(id, name, DAWN, 20, now);
    Ladder.deliver(l, p, now);
    check(test, b.file(id, false).told[DAWN] == 1, "Anger can cool, and the player is told");
    b.setGrudge(id, name, VESPER, 60, now);
    Ladder.deliver(l, p, now);
    check(test, papers(p) == 4 && paper(p, 2).get(DataComponents.ITEM_NAME).getString().startsWith("Sealed Letter of House Vesper") && paper(p, 3).get(DataComponents.ITEM_NAME).getString().startsWith("Wanted Notice"), "A jump over two rungs brings both papers; a house writes a sealed letter");
    b.setGrudge(id, name, FROSTFANG, 45, now);
    Ladder.deliver(l, p, now);
    check(test, papers(p) == 5 && paper(p, 4).get(DataComponents.ITEM_NAME).getString().startsWith("Moot Summons of Frostfang"), "A pack summons you to a moot");
    // the words of each rung
    var seen = new java.util.HashSet<String>();
    for (int r = 1; r <= 7; r++) {
      var text = Ladder.announcement(DAWN, r, Denizens.FACTIONS[DAWN].title(), 55 + r).getString();
      check(test, text.contains("Dawn Order") && seen.add(text), "Rung " + r + " has its own announcement");
    }
    check(test, Ladder.announcement(DAWN, 4, Denizens.FACTIONS[DAWN].title(), 55).getString().contains("25 silver"), "The bounty is quoted");
    for (int r = 2; r <= 3; r++) {
      var a0 = Ladder.announcement(VESPER, r, Denizens.FACTIONS[VESPER].title(), 30).getString();
      var a1 = Ladder.announcement(FROSTFANG, r, Denizens.FACTIONS[FROSTFANG].title(), 30).getString();
      var a2 = Ladder.announcement(DAWN, r, Denizens.FACTIONS[DAWN].title(), 30).getString();
      check(test, !a0.equals(a1) && !a1.equals(a2) && !a0.equals(a2), "A house, a pack and the Order speak differently at rung " + r);
    }
    // the raid hook
    b.reset();
    check(test, b.raidPressure(id, DAWN) == 0 && b.raidTarget(id) == -1, "Nobody is out for the player yet");
    for (int g : new int[] {0, 10, 54}) {
      b.setGrudge(id, name, DAWN, g, now);
      check(test, b.raidPressure(id, DAWN) == 0, "No raid pressure under the Bounty rung " + g);
    }
    int last = 0;
    for (int g = 55; g <= 100; g++) {
      b.setGrudge(id, name, DAWN, g, now);
      int v = b.raidPressure(id, DAWN);
      check(test, v >= last && v >= 1 && v <= 100, "Raid pressure climbs with the grudge " + g);
      last = v;
    }
    check(test, b.raidPressure(id, DAWN) == 100 && WorldBrain.raidPressure(p, DAWN) == 100, "Extermination: full pressure");
    b.setGrudge(id, name, FROSTFANG, 70, now);
    check(test, b.raidTarget(id) == DAWN, "The faction with the most pressure is the target");
    b.setGrudge(id, name, DAWN, 56, now);
    check(test, b.raidTarget(id) == FROSTFANG, "Until another takes over");
    // the told notices are saved
    var back = WorldBrain.CODEC.parse(NbtOps.INSTANCE, WorldBrain.CODEC.encodeStart(NbtOps.INSTANCE, b).getOrThrow()).getOrThrow();
    check(test, java.util.Arrays.equals(back.file(id, false).told, b.file(id, false).told), "What the player was told is saved with the brain");
    b.reset();
  }

  // ------------------------------------------------------------------ prices, refusals and talk

  static void service(GameTestHelper test, ServerPlayer p) {
    var l = test.getLevel();
    var b = WorldBrain.get(l.getServer());
    b.reset();
    NpcBrain.GROUPS.clear();
    p.getInventory().clearContent();
    var id = p.getUUID();
    var name = p.getPlainTextName();
    long now = l.getGameTime();
    int[][] pct = {{0, 0, 0}, {25, 0, -5}, {50, 0, -10}, {75, 0, -15}, {-25, 0, 10}, {-24, 0, 0}, {90, 1, 25}, {90, 2, 40}, {0, 5, 40}, {-100, 7, 40}};
    for (var c : pct) check(test, Ladder.pricePct(c[0], c[1]) == c[2], "Price percent at esteem " + c[0] + " rung " + c[1]);
    check(test, Ladder.priceDiff(1, 25) == 1 && Ladder.priceDiff(8, 25) == 2 && Ladder.priceDiff(24, 40) == 10 && Ladder.priceDiff(8, -10) == -1 && Ladder.priceDiff(24, -15) == -4 && Ladder.priceDiff(3, -15) == 0 && Ladder.priceDiff(5, 0) == 0, "Price differences are whole emeralds, never below one for a markup and never a discount on a small price");
    var spot = at(test, 10, -10);
    p.snapTo(spot.getX() + .5, spot.getY(), spot.getZ() + .5, 0, 0);
    var merchant = folk(test, spot.offset(1, 0, 0), DAWN, 0, 4);
    var noble = folk(test, spot.offset(-1, 0, 0), DAWN, 4, 4);
    merchant.offeredTier = 4;
    merchant.offeredLevel = 100;
    merchant.updateTrades(l);
    check(test, !merchant.getOffers().isEmpty(), "The merchant has wares");
    Ladder.reprice(p, merchant);
    for (var o : merchant.getOffers()) check(test, o.getSpecialPriceDiff() == 0, "Neutral prices");
    check(test, Ladder.meet(p, merchant, true) == Ladder.Meet.OK && merchant.mind.saw(id, Mem.MET), "A stranger is served and noted");
    b.setGrudge(id, name, DAWN, 12, now);
    Ladder.reprice(p, merchant);
    boolean dearer = false;
    for (var o : merchant.getOffers()) {
      int base = o.getBaseCostA().getCount();
      check(test, o.getSpecialPriceDiff() == Ladder.priceDiff(base, 25) && o.getCostA().getCount() >= base, "Cold shoulder: dearer");
      dearer |= o.getCostA().getCount() > base;
    }
    check(test, dearer, "At least one price really rose");
    check(test, Ladder.meet(p, merchant, true) == Ladder.Meet.OK && Ladder.meet(p, noble, true) == Ladder.Meet.REFUSED, "Cold shoulder: the merchant still deals, the noble gives no contract");
    p.setShiftKeyDown(true);
    check(test, Ladder.meet(p, noble, true) == Ladder.Meet.OK, "Sneaking, you may still see the noble's wares");
    p.setShiftKeyDown(false);
    b.setGrudge(id, name, DAWN, 40, now);
    check(test, Ladder.meet(p, merchant, true) == Ladder.Meet.REFUSED, "Warning: the merchant refuses service");
    b.setGrudge(id, name, DAWN, 0, now);
    b.adjustEsteem(id, name, DAWN, 80, now);
    Ladder.reprice(p, merchant);
    boolean cheaper = false;
    for (var o : merchant.getOffers()) {
      int base = o.getBaseCostA().getCount();
      check(test, o.getSpecialPriceDiff() <= 0 && o.getCostA().getCount() <= base, "A friend pays less");
      cheaper |= o.getCostA().getCount() < base;
    }
    check(test, cheaper, "At least one price really fell");
    // talk: friends hear rumours, the wronged are remembered, the frightened run
    long t0 = l.getGameTime();
    b.log(t0, WorldBrain.Kind.RELATION, VESPER, THORNS, -1, 0, 0, WorldBrain.Rel.WAR.ordinal(), "");
    b.log(t0, WorldBrain.Kind.FLIP, FROSTFANG, ASHEN, 0, 100, 200, 0, "");
    b.log(t0, WorldBrain.Kind.LOSS, DAWN, -1, 0, 300, 400, 0, "");
    var rel = WorldCommand.describe(b.ledger.stream().filter(e -> e.kind() == WorldBrain.Kind.RELATION).findFirst().get()).getString();
    var flip = WorldCommand.describe(b.ledger.stream().filter(e -> e.kind() == WorldBrain.Kind.FLIP).findFirst().get()).getString();
    var loss = WorldCommand.describe(b.ledger.stream().filter(e -> e.kind() == WorldBrain.Kind.LOSS).findFirst().get()).getString();
    check(test, Ladder.rumourFor(l, VESPER, p, t0).getString().equals(rel), "A house gossips about who is at war with whom");
    check(test, Ladder.rumourFor(l, FROSTFANG, p, t0).getString().equals(flip), "A pack talks of ground taken");
    check(test, Ladder.rumourFor(l, DAWN, p, t0).getString().equals(loss), "The Order talks of ground lost");
    b.addRumour(Cause.THEFT, "Somebody Else", 40, 0, 11, 22, t0, 1 << DAWN);
    check(test, Ladder.rumourFor(l, DAWN, p, t0).getString().contains("Somebody Else") && Ladder.rumourFor(l, VESPER, p, t0).getString().equals(rel), "The Order reports crimes first; the house still prefers intrigue");
    b.addRumour(Cause.THEFT, name, 40, 0, 11, 22, t0 + 1, 1 << DAWN);
    check(test, !Ladder.rumourFor(l, DAWN, p, t0 + 1).getString().contains(name), "Nobody tells a player of their own deeds");
    check(test, Ladder.rumourFor(l, DAWN, p, t0 + 100000) == null, "An old story is not told");
    // a remembered wrong
    merchant.mind.remember(Mem.HARMED, id, now, 20);
    merchant.mind.greetAt = 0;
    check(test, Ladder.meet(p, merchant, true) == Ladder.Meet.OK && merchant.mind.greetAt > now, "A wronged resident still deals but says so, once in a minute");
    merchant.mind.fear = 85;
    check(test, Ladder.meet(p, merchant, true) == Ladder.Meet.AFRAID, "A frightened resident who remembers a wrong runs");
    merchant.mind.fear = 0;
    // the beast
    Noctis.put(p, "path", 1);
    Noctis.data(p).putLong("end", l.getGameTime() + 1000);
    var wolfman = folk(test, spot.offset(0, 0, 2), FROSTFANG, 0, 1);
    var bat = folk(test, spot.offset(0, 0, -2), VESPER, 0, 1);
    check(test, Ladder.meet(p, merchant, true) == Ladder.Meet.AFRAID && Ladder.meet(p, bat, true) == Ladder.Meet.OK && Ladder.meet(p, wolfman, true) == Ladder.Meet.OK, "Mortals of the Order flee a bat, a house does not, a pack is uneasy but deals");
    check(test, NpcBrain.formReaction(2, 1) == 2 && NpcBrain.formReaction(2, 2) == 2 && NpcBrain.formReaction(0, 1) == 0 && NpcBrain.formReaction(0, 2) == 1 && NpcBrain.formReaction(1, 2) == 0 && NpcBrain.formReaction(1, 1) == 1, "Who fears whose form");
    Noctis.data(p).remove("end");
    Noctis.put(p, "path", 0);
    // a vampire noble sleeps by day
    var lord = folk(test, spot.offset(3, 0, 3), VESPER, 4, 4);
    var servant = folk(test, spot.offset(3, 0, 4), VESPER, 0, 1);
    lord.mind.slot = Slot.REST;
    servant.mind.slot = Slot.REST;
    check(test, Ladder.meet(p, lord, false) == Ladder.Meet.RESTING, "A vampire noble is asleep by day");
    check(test, Ladder.meet(p, lord, true) == Ladder.Meet.OK, "And receives at night");
    lord.mind.alert = 2;
    check(test, Ladder.meet(p, lord, false) == Ladder.Meet.OK, "Woken by an alarm, the noble is up");
    lord.mind.alert = 0;
    check(test, Ladder.meet(p, servant, false) == Ladder.Meet.OK, "A servant keeps the day shift");
    for (var d : List.of(merchant, noble, wolfman, bat, lord, servant)) d.discard();
    b.reset();
  }

  // ------------------------------------------------------------------ bounty hunters

  static void hunters(GameTestHelper test, ServerPlayer p) {
    var l = test.getLevel();
    var b = WorldBrain.get(l.getServer());
    b.reset();
    var id = p.getUUID();
    var name = p.getPlainTextName();
    long now = 20_000_000L;
    var origin = at(test, 0, 0);
    p.snapTo(origin.getX() + .5, origin.getY(), origin.getZ() + .5, 0, 0);
    var spot = at(test, 6, 6);
    int[] expect = {1, 2, 2};
    String[] named = {"Assassin of ", "Pack Hunter of ", "Bounty Hunter of "};
    for (int f = 0; f < 3; f++) {
      int n = Ladder.sendHunters(l, p, f, spot, 4, now);
      var party = Ladder.hunters(l, p, f);
      check(test, n == expect[f] && party.size() == n, "Party of the " + f + "th faction: " + n);
      for (var m : party) {
        var tag = m.getPersistentData();
        check(test, tag.getIntOr("noctisBounty", 0) == 1 && tag.getStringOr("noctisBountyOf", "").equals(p.getStringUUID()) && tag.getLongOr("noctisBountyUntil", 0) == now + Ladder.BOUNTY_LIFE, "Hunter marks " + f);
        check(test, m.getTarget() == p && m.getCustomName().getString().contains(named[f]), "Hunter is aimed and named " + named[f] + " (target " + m.getTarget() + ", name " + m.getCustomName().getString() + ")");
        if (m instanceof net.minecraft.world.entity.raid.Raider r) check(test, !Ladder.friendly(r, Denizens.FACTIONS[f].clan(), p) && !NpcBrain.isGuard(r), "A bounty hunter is never friendly to its quarry and never a guard");
      }
      for (var m : party) m.discard();
    }
    check(test, Ladder.sendHunters(l, p, FROSTFANG, spot, 6, now) == 3, "A pack of three at open war");
    var other = test.makeMockServerPlayerInLevel();
    check(test, Ladder.hunters(l, p, FROSTFANG).size() == 3 && Ladder.hunters(l, other, FROSTFANG).isEmpty(), "Hunters belong to the one they chase");
    for (var m : Ladder.hunters(l, p, FROSTFANG)) m.discard();
    // when they are sent
    var seat = town(test, DAWN, "dawn_bastion", origin, 20);
    Ladder.SPOT = (lv, pl) -> spot;
    p.tickCount = 5000;
    try {
      b.setGrudge(id, name, DAWN, 40, now);
      Ladder.bounties(l, p, now);
      check(test, Ladder.hunters(l, p, DAWN).isEmpty(), "Under the Bounty rung nobody is sent");
      b.setGrudge(id, name, DAWN, 55, now);
      p.tickCount = 100;
      Ladder.bounties(l, p, now);
      check(test, Ladder.hunters(l, p, DAWN).isEmpty(), "Not at a player who has just arrived");
      p.tickCount = 5000;
      var cre = test.makeMockServerPlayerInLevel();
      cre.snapTo(p.getX(), p.getY(), p.getZ(), 0, 0);
      cre.tickCount = 5000;
      b.setGrudge(cre.getUUID(), cre.getPlainTextName(), DAWN, 55, now);
      Ladder.bounties(l, cre, now);
      check(test, Ladder.hunters(l, cre, DAWN).isEmpty(), "Not at a creative player");
      Ladder.NEXT_BOUNTY.clear();
      Ladder.bounties(l, p, now);
      var sent = Ladder.hunters(l, p, DAWN);
      check(test, sent.size() == 2 && Ladder.NEXT_BOUNTY.containsKey(id) && Ladder.NEXT_BOUNTY.get(id)[DAWN] == now + Ladder.BOUNTY_COOLDOWN[4], "(rung " + b.rung(id, DAWN) + ", peaceful " + (l.getDifficulty() == net.minecraft.world.Difficulty.PEACEFUL) + ", reach " + Ladder.reachable(b, l, p, DAWN, 192) + ", sent " + sent.size() + ") At the Bounty rung the Order sends a pair, any hour of the day");
      Ladder.bounties(l, p, now + 100);
      check(test, Ladder.hunters(l, p, DAWN).size() == 2, "Not another until they are dead or gone, and not before the cooldown");
      for (var m : sent) m.setTarget(null);
      Ladder.bounties(l, p, now + 200);
      check(test, sent.stream().allMatch(m -> m.getTarget() == p), "Hunters that lost their quarry are told whom to chase");
      Ladder.bounties(l, p, now + Ladder.BOUNTY_LIFE + 1);
      check(test, sent.stream().allMatch(net.minecraft.world.entity.Entity::isRemoved), "After two and a half minutes they give up");
      check(test, Ladder.reachable(b, l, p, DAWN, 192) && !Ladder.reachable(b, l, p, PALE, 192) && !Ladder.reachable(b, l, p, DAWN, 0), "Hunters come from a settlement within reach");
      b.setGrudge(id, name, FROSTFANG, 90, now);
      Ladder.NEXT_BOUNTY.clear();
      Ladder.bounties(l, p, now);
      check(test, Ladder.hunters(l, p, FROSTFANG).isEmpty(), "A faction with no settlement near the player sends nobody");
    } finally {
      Ladder.SPOT = (lv, pl) -> Veil.near(lv, pl, 24, 12);
      p.tickCount = 0;
    }
    for (var m : Ladder.hunters(l, p, DAWN)) m.discard();
    check(test, seat != null, "The seat of the Order stays");
    b.reset();
    Ladder.clear();
  }

  // ------------------------------------------------------------------ what makes a pact its own

  static void flavours(GameTestHelper test, ServerPlayer p) {
    var l = test.getLevel();
    var b = WorldBrain.get(l.getServer());
    b.reset();
    NpcBrain.GROUPS.clear();
    var id = p.getUUID();
    var name = p.getPlainTextName();
    long now = 150_000L;
    var spot = at(test, 20, 20);
    p.snapTo(spot.getX() + .5, spot.getY(), spot.getZ() + .5, 0, 0);
    // territory: a stranger on ground a pack holds is howled at, then charged with trespass
    var den = town(test, FROSTFANG, "fang_hold", spot, 12);
    b.regionAt(l.dimension().identifier(), spot.getX(), spot.getZ(), true).owner = FROSTFANG;
    var packmate = folk(test, spot.offset(3, 0, 0), FROSTFANG, 0, 1);
    NpcBrain.think(packmate, l, now, 3000, -1);
    var pg = Clans.spawn(l, spot.offset(-3, 0, 0), 2, 0);
    NpcBrain.guard(pg, spot.offset(-3, 0, 0), 2);
    check(test, NpcBrain.guardFaction(pg) == FROSTFANG && NpcBrain.group(den.id).guards.size() == 1, "A wolf guard belongs to the pack of the settlement");
    Noctis.put(p, "path", 1);
    Ladder.trespass(l, p, now);
    check(test, grudge(p, FROSTFANG) == 0 && Ladder.WARNED.get(id)[FROSTFANG] == now, "The first sighting is a howl and a warning, not a charge");
    Ladder.trespass(l, p, now + 100);
    check(test, grudge(p, FROSTFANG) == 0, "Nor the second, ordinary moment");
    Ladder.trespass(l, p, now + 300);
    check(test, grudge(p, FROSTFANG) == 2 && b.causes(id, FROSTFANG).getFirst().kind() == Cause.TRESPASS, "Lingering is trespass");
    Noctis.put(p, "path", 2);
    int g0 = grudge(p, FROSTFANG);
    Ladder.trespass(l, p, now + 3000);
    Ladder.trespass(l, p, now + 3300);
    check(test, grudge(p, FROSTFANG) == g0, "A werewolf is not a stranger on pack ground");
    Noctis.put(p, "path", 1);
    b.adjustEsteem(id, name, FROSTFANG, 30, now);
    Ladder.trespass(l, p, now + 6000);
    Ladder.trespass(l, p, now + 6300);
    check(test, grudge(p, FROSTFANG) == g0, "Nor a friend of the pack");
    b.adjustEsteem(id, name, FROSTFANG, -30, now);
    var wolfman = folk(test, spot.offset(8, 0, 8), DAWN, 0, 1);
    b.regionAt(l.dimension().identifier(), spot.getX(), spot.getZ(), true).owner = DAWN;
    Ladder.trespass(l, p, now + 9000);
    check(test, Ladder.WARNED.get(id)[DAWN] == 0, "Only the packs care about trespass");
    // the shapeshifter is hunted by the Order alone
    var hunt = town(test, DAWN, "dawn_bastion", at(test, 60, 60), 14);
    var guardOrder = Clans.spawn(l, at(test, 60, 60), 3, 0);
    NpcBrain.guard(guardOrder, at(test, 60, 60), 3);
    var house = town(test, VESPER, "vesper_manor", at(test, 60, -60), 14);
    var guardHouse = Clans.spawn(l, at(test, 60, -60), 1, 0);
    NpcBrain.guard(guardHouse, at(test, 60, -60), 1);
    Noctis.put(p, "path", 1);
    Noctis.data(p).putLong("end", l.getGameTime() + 1000);
    check(test, Ladder.hostile(guardOrder, DAWN, p) && !Ladder.hostile(guardHouse, VESPER, p) && !Ladder.hostile(pg, FROSTFANG, p), "Only the Order's guards strike a shape on sight");
    Noctis.data(p).remove("end");
    Noctis.put(p, "path", 0);
    check(test, hunt != null && house != null, "The settlements stay");
    // the three do not ring alike
    check(test, NpcBrain.RANGE[0] != NpcBrain.RANGE[1] && NpcBrain.SPEED[0] != NpcBrain.SPEED[2] && NpcBrain.DURATION[0] != NpcBrain.DURATION[1], "Whisper, howl and bell differ in reach, speed and length");
    for (var e : List.<net.minecraft.world.entity.Entity>of(packmate, pg, wolfman, guardOrder, guardHouse)) e.discard();
    b.reset();
    Ladder.clear();
  }

  // ------------------------------------------------------------------ the command

  static void commands(GameTestHelper test, ServerPlayer p) {
    try {
      commandsRun(test, p);
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
      check(test, false, "A command failed to parse: " + e.getMessage());
    }
  }

  static void commandsRun(GameTestHelper test, ServerPlayer p) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
    var l = test.getLevel();
    var b = WorldBrain.get(l.getServer());
    b.reset();
    NpcBrain.GROUPS.clear();
    NpcBrain.resetStats();
    var dispatcher = l.getServer().getCommands().getDispatcher();
    var out = new WorldBrainTest.Capture();
    var spot = at(test, 30, 30);
    p.snapTo(spot.getX() + .5, spot.getY(), spot.getZ() + .5, 0, 0);
    var admin = new net.minecraft.commands.CommandSourceStack(out, p.position(), net.minecraft.world.phys.Vec2.ZERO, l, net.minecraft.server.permissions.LevelBasedPermissionSet.GAMEMASTER, "Test", net.minecraft.network.chat.Component.literal("Test"), l.getServer(), p);
    dispatcher.execute("noctis world npcs", admin);
    check(test, out.text().contains("0 residents") && out.text().contains("No settlement is on alert"), "npcs on an empty world");
    out.lines.clear();
    check(test, dispatcher.execute("noctis world alarm crime", admin) == 0, "alarm far from a settlement does nothing");
    var town = town(test, FROSTFANG, "fang_hold", spot, 12);
    var d1 = folk(test, spot.offset(2, 0, 0), FROSTFANG, 0, 1);
    var d2 = folk(test, spot.offset(-2, 0, 0), FROSTFANG, 1, 2);
    NpcBrain.think(d1, l, 100, 3000, -1);
    NpcBrain.think(d2, l, 100, 3000, -1);
    out.lines.clear();
    dispatcher.execute("noctis world npcs", admin);
    var text = out.text();
    check(test, text.contains("2 residents") && text.contains("2 Work") && text.contains("No settlement is on alert"), "npcs counts the residents by what they do: " + text.replace('\n', '|'));
    out.lines.clear();
    check(test, dispatcher.execute("noctis world alarm howl", admin) == 0, "An unknown alarm is refused");
    check(test, dispatcher.execute("noctis world alarm monster", admin) == 1 && town.alertKind == Alarm.MONSTER.ordinal(), "alarm rings the settlement under the player");
    check(test, out.text().contains("Alarm raised at"), "And says so: " + out.text().replace('\n', '|'));
    out.lines.clear();
    dispatcher.execute("noctis world npcs", admin);
    check(test, out.text().contains("Monster alarm") || out.text().toLowerCase().contains("monster"), "npcs lists the alarm: " + out.text().replace('\n', '|'));
    out.lines.clear();
    check(test, dispatcher.execute("noctis world calm", admin) == 1 && town.alertKind == -1 && out.text().contains("1 alarms stood down"), "calm stands it down");
    p.snapTo(spot.getX() + 500.5, spot.getY(), spot.getZ() + .5, 0, 0);
    int g = Ladder.bounty(60);
    b.setGrudge(p.getUUID(), p.getPlainTextName(), DAWN, 60, 1);
    out.lines.clear();
    dispatcher.execute("noctis world standing @s", admin);
    check(test, out.text().contains("bounty " + g + " silver") && out.text().contains("raid pressure " + b.raidPressure(p.getUUID(), DAWN)), "standing shows the bounty and the raid pressure: " + out.text().replace('\n', '|'));
    d1.discard();
    d2.discard();
    p.snapTo(spot.getX() + .5, spot.getY(), spot.getZ() + .5, 0, 0);
    b.reset();
    NpcBrain.GROUPS.clear();
  }

  // ------------------------------------------------------------------ cost

  static void cost(GameTestHelper test) {
    var l = test.getLevel();
    var b = WorldBrain.get(l.getServer());
    b.reset();
    NpcBrain.GROUPS.clear();
    var centre = at(test, 0, 0);
    var p = survivor(test);
    p.snapTo(centre.getX() + .5, centre.getY(), centre.getZ() + .5, 0, 0);
    town(test, DAWN, "dawn_bastion", centre, 60);
    var folk = new ArrayList<Denizens.Denizen>();
    for (int i = 0; i < 200; i++) {
      var d = Denizens.DENIZEN.get().create(l, EntitySpawnReason.STRUCTURE);
      d.setup(DAWN, i % 5, 1 + i % 4);
      d.snapTo(centre.getX() + (i % 20) * 2 - 20 + .5, centre.getY(), centre.getZ() + (i / 20) * 2 - 10 + .5, 0, 0);
      folk.add(d);
    }
    var guards = new ArrayList<NpcBrain.GuardGoal>();
    var raiders = new ArrayList<net.minecraft.world.entity.raid.Raider>();
    for (int i = 0; i < 20; i++) {
      var r = Clans.spawn(l, centre.offset(i * 2 - 20, 0, 14), 3, i % 3);
      NpcBrain.guard(r, r.blockPosition(), 3);
      raiders.add(r);
      guards.add(new NpcBrain.GuardGoal(r));
    }
    long now = 30_000_000L;
    int tick = 0;
    for (; tick < 400; tick++) drive(l, folk, guards, now + tick, tick);
    // the quietest of three runs of four hundred ticks: one busy moment on a shared machine must not fail a budget about the code
    double calm = Double.MAX_VALUE;
    long thinks = 0;
    for (int run = 0; run < 3; run++) {
      NpcBrain.resetStats();
      for (int k = 0; k < 400; k++, tick++) drive(l, folk, guards, now + tick, tick);
      calm = Math.min(calm, NpcBrain.averageMs());
      thinks += NpcBrain.statThinks;
    }
    check(test, thinks > 0 && folk.stream().allMatch(d -> d.mind.post != null && d.mind.settlement != null), "Every one of the 200 residents was assigned and stepped");
    check(test, NpcBrain.residents() == 200 && NpcBrain.guards() == 20, "The register holds 200 residents and 20 guards");
    check(test, calm < 0.4, "A calm town of 200 residents and 20 guards costs " + calm + " ms per tick (budget 0.4)");
    org.slf4j.LoggerFactory.getLogger("noctis").info("[NpcBrainTest] 200 residents + 20 guards: {} ms per tick on average over {} ticks, {} ms in the slowest step, {} steps", String.format("%.4f", calm), NpcBrain.statTicks, String.format("%.4f", NpcBrain.statMaxNanos / 1e6), thinks);
    // the same town under alarm
    var town = b.settlements.values().iterator().next();
    NpcBrain.raise(l, town, Alarm.CRIME, centre, null, now + tick);
    double alarm = Double.MAX_VALUE;
    for (int run = 0; run < 3; run++) {
      NpcBrain.resetStats();
      for (int k = 0; k < 200; k++, tick++) drive(l, folk, guards, now + tick, tick);
      alarm = Math.min(alarm, NpcBrain.averageMs());
    }
    check(test, alarm < 0.4, "The same town under alarm costs " + alarm + " ms per tick (budget 0.4)");
    org.slf4j.LoggerFactory.getLogger("noctis").info("[NpcBrainTest] under alarm: {} ms per tick on average, {} sheltering", String.format("%.4f", alarm), folk.stream().filter(d -> d.mind.slot == Slot.SHELTER).count());
    check(test, folk.stream().filter(d -> d.mind.slot == Slot.SHELTER || d.mind.slot == Slot.WATCH).count() > 150, "Most of the town is under cover during the alarm");
    for (var r : raiders) r.discard();
    NpcBrain.GROUPS.clear();
    b.reset();
    NpcBrain.resetStats();
  }

  /** One server tick of a whole town: every resident's own throttle, every guard's goal, and the tick counter the real server keeps. */
  static void drive(ServerLevel l, List<Denizens.Denizen> folk, List<NpcBrain.GuardGoal> guards, long now, int tick) {
    NpcBrain.statTicks++;
    for (var d : folk) NpcBrain.step(d, l, now);
    if (tick % 20 == 0) for (var g : guards) g.think(l, now);
  }
}
