package br.noctis;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.UUID;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.NbtOps;
import net.minecraft.world.entity.Mob;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.raid.Raider;
import net.neoforged.neoforge.event.tick.EntityTickEvent;

/**
 * Attacks on settlements. The first section reproduces the owner's complaint (a raid every time he arrives at a town) against
 * the war posts of the structures; the rest holds the rules of docs/FACTION_AI.md section 15.
 */
final class AssaultTest {
  private AssaultTest() {}

  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[AssaultTest] FAILED: {}", message);
    }
  }

  static final List<net.minecraft.world.entity.Entity> BODIES = new ArrayList<>();
  static final int VESPER = 0, DAWN = 2;

  static void run(GameTestHelper test) {
    checks = 0;
    FAILED.clear();
    var s = test.getLevel().getServer();
    var difficulty = s.getWorldData().getDifficulty();
    try {
      s.setDifficulty(Difficulty.NORMAL, true);
      arrival(test);
      gates(test);
      choices(test);
      outcomes(test);
      live(test);
      grief(test);
      measure(System.getProperty("noctis.raidonly") != null ? new long[] {7, 11, 13} : new long[] {7});
    } catch (RuntimeException e) {
      check(false, "The assault test threw " + e);
      LOG.error("[AssaultTest] exception", e);
    } finally {
      Assaults.override = null;
      Assaults.graceOverride = -1;
      Assaults.griefOverride = null;
      for (var e : BODIES) e.discard();
      BODIES.clear();
      RaidTest.cleanup(test);
      s.setDifficulty(difficulty, true);
      test.setTime(6000);
      test.getLevel().updateSkyBrightness();
      WorldBrain.get(s).reset();
      Realm.book(s).reset();
      NpcBrain.GROUPS.clear();
    }
    LOG.info("[AssaultTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " Assault checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  /** A player walks into a town of the Dawn Order at night, in peacetime: nobody may attack it, however often he comes back. */
  static void arrival(GameTestHelper test) {
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    b.reset();
    Realm.book(s).reset();
    var p = RaidTest.player(test, 30);
    var at = p.blockPosition();
    var dim = l.dimension().identifier();
    b.settle(2, dim, "dawn_bastion", at.getX(), at.getY(), at.getZ(), 40, 3, 0);
    b.settle(0, dim, "vesper_manor", at.getX() + 400, at.getY(), at.getZ(), 40, 3, 0);
    var stands = new ArrayList<ArmorStand>();
    for (int i = 0; i < 3; i++) {
      var a = new ArmorStand(l, at.getX() + .5 + i * 3, at.getY(), at.getZ() + 2.5);
      a.addTag("noctis_post");
      l.addFreshEntity(a);
      stands.add(a);
    }
    int raids = 0, days = 10;
    var seen = new HashSet<UUID>();
    var box = stands.getFirst().getBoundingBox().inflate(64);
    for (int step = 0; step < days * 4; step++) {
      test.setTime(18000);
      l.updateSkyBrightness();
      for (var a : stands) {
        a.tickCount = 40;
        // a new visit a quarter of a day later: the post's own clock has passed
        a.getPersistentData().putLong("nextWar", Math.max(0, a.getPersistentData().getLongOr("nextWar", 0) - 6000));
        Clans.tick(new EntityTickEvent.Post(a));
      }
      var fresh = l.getEntitiesOfClass(Raider.class, box, x -> Clans.faction(x) > 0 && Clans.faction(x) != 3 && !seen.contains(x.getUUID()));
      if (!fresh.isEmpty()) raids++;
      for (var x : l.getEntitiesOfClass(Raider.class, box, x -> Clans.faction(x) > 0)) {
        seen.add(x.getUUID());
        x.discard();
      }
    }
    for (var a : stands) a.discard();
    LOG.info("[AssaultTest] arrival at a peaceful town: {} unprovoked raids in {} visits", raids, days * 4);
    check(raids == 0, "A town at peace is never attacked because a player arrived: " + raids + " raids in " + days * 4 + " visits");
  }


  // ------------------------------------------------------------------ a small war to play with

  /** A war of House Vesper on the Dawn Order, the Order's town at the player's feet, two more holds and the host's home away east. */
  private record War(WorldBrain b, Realm r, Realm.War war, WorldBrain.Settlement town, WorldBrain.Settlement home, ServerPlayer p, long now) {}

  private static War war(GameTestHelper test) {
    var l = test.getLevel();
    var s = l.getServer();
    var b = WorldBrain.get(s);
    b.reset();
    var r = Realm.book(s);
    r.reset();
    var p = RaidTest.player(test, 30);
    var at = p.blockPosition();
    var dim = l.dimension().identifier();
    var town = b.settle(DAWN, dim, "dawn_bastion", at.getX(), at.getY(), at.getZ(), 40, 3, 0);
    b.settle(DAWN, dim, "dawn_chapel", at.getX(), at.getY(), at.getZ() + 900, 30, 2, 0);
    b.settle(DAWN, dim, "hunter_village", at.getX(), at.getY(), at.getZ() - 900, 30, 2, 0);
    var home = b.settle(VESPER, dim, "vesper_manor", at.getX() + 500, at.getY(), at.getZ(), 40, 3, 0);
    home.garrison = 60;
    town.garrison = 30;
    var w = new Realm.War();
    w.a = VESPER;
    w.b = DAWN;
    w.goal = Realm.CLAIM;
    w.start = 30 * Realm.DAY;
    r.wars.add(w);
    Diplomacy.invalidate();
    Assaults.override = true;
    Assaults.graceOverride = 0;
    return new War(b, r, w, town, home, p, 30 * Realm.DAY);
  }

  private static Realm.Siege open(War x, long now) {
    var s = Assaults.open(x.p.level().getServer(), x.r, x.b, x.war, x.home, x.town, 240, Diplomacy.strength(x.b, DAWN), now);
    return s;
  }

  // ------------------------------------------------------------------ rarity

  static void gates(GameTestHelper test) {
    var x = war(test);
    Assaults.graceOverride = -1;
    check(!Assaults.mayOpen(x.r, x.war, Realm.DAY * 2), "No town is attacked in the first days of a world");
    Assaults.graceOverride = 0;
    check(Assaults.mayOpen(x.r, x.war, x.now), "Later a war may open an attack");
    Assaults.override = false;
    check(!Assaults.mayOpen(x.r, x.war, x.now), "The switch stops every attack");
    Assaults.override = true;
    Diplomacy.campaign(x.p.level().getServer(), x.r, x.b, x.war, x.now);
    check(x.r.sieges.size() == 1 && x.r.sieges.getFirst().phase == Realm.ULTIMATUM, "An attack starts as an ultimatum: " + x.r.sieges.size());
    var s = x.r.sieges.getFirst();
    var t = x.b.settlements.get(s.target);
    check(s.told.containsKey(x.p.getUUID()), "A player near the town hears the ultimatum");
    check(x.r.chronicle.stream().anyMatch(c -> c.kind() == Realm.Ch.ULTIMATUM), "The ultimatum is written in the chronicle");
    var other = new Realm.War();
    other.a = 1;
    other.b = 3;
    check(!Assaults.mayOpen(x.r, other, x.now + 100), "Two ultimatums are days apart, anywhere");
    // the whole course: days of warning, muster, march, and only then a fight or the books
    long t0 = x.now, t1 = t0;
    int[] first = new int[5];
    while (!x.r.sieges.isEmpty() && t1 < t0 + 40 * Realm.DAY) {
      t1++;
      if (t1 % Realm.DIPLO == Realm.DIPLO_AT || t1 % Realm.PARTY == Realm.PARTY_AT) {
        int phase = x.r.sieges.getFirst().phase;
        if (first[phase] == 0) first[phase] = (int) (t1 - t0);
        x.r.step(null, x.b, t1);
      }
    }
    check(x.r.sieges.isEmpty(), "The attack ends");
    long took = t1 - t0;
    LOG.info("[AssaultTest] from ultimatum to end: {} ticks; muster at {}, march at {}", took, first[Realm.MUSTER], first[Realm.MARCH]);
    check(took >= Realm.DAY, "There is at least a day to react: " + took);
    check(x.r.townCool.getOrDefault(t.id, 0L) > t1 + 20 * Realm.DAY, "The town is left alone for weeks after");
    check(!Assaults.rested(null, x.r, x.b, t, t1), "And cannot be chosen again");
    check(Assaults.rested(null, x.r, x.b, t, t1 + 400 * Realm.DAY), "Until its cooldown runs out");
    var tag = Realm.CODEC.encodeStart(NbtOps.INSTANCE, x.r).getOrThrow();
    var back = Realm.CODEC.parse(NbtOps.INSTANCE, tag).getOrThrow();
    check(back.townCool.equals(x.r.townCool) && back.playerCool.equals(x.r.playerCool) && back.lastAssault == x.r.lastAssault, "Cooldowns survive a reload");
    x.r.playerCool.put(x.p.getUUID(), t1 + 5 * Realm.DAY);
    var near = x.b.settlements.values().stream().filter(o -> o.faction == DAWN && !o.id.equals(t.id) && Math.abs(o.z - x.p.getBlockZ()) < 1200).findFirst().orElse(null);
    check(near == null || !Assaults.rested(x.p.level().getServer(), x.r, x.b, near, t1), "A player who just lived through one is not sent another nearby");
  }

  // ------------------------------------------------------------------ what a player can do

  static void choices(GameTestHelper test) {
    var x = war(test);
    var s = open(x, x.now);
    String code = Assaults.code(s);
    check(Assaults.side(x.p, code, Assaults.DEFEND) && s.side.get(x.p.getUUID()) == Assaults.DEFEND, "A side can be taken");
    int before = Assaults.defence(s, x.town);
    check(Assaults.warn(x.p, code) && Assaults.defence(s, x.town) > before + 20, "A warned town defends better");
    check(!Assaults.warn(x.p, code), "A town is warned once");
    int force = s.force;
    check(!Assaults.sabotage(x.p, code), "Sabotage needs the host's home or column");
    x.p.snapTo(x.home.x, x.p.getY(), x.home.z, 0, 0);
    check(Assaults.sabotage(x.p, code) && s.force < force, "Sabotage weakens the host: " + force + " to " + s.force);
    check(!Assaults.sabotage(x.p, code), "Sabotage works once");
    var silver = Foundry.item("silver_ingot");
    check(!Assaults.pay(x.p, code), "No silver, no deal");
    var paid = false;
    for (int i = 0; i < 40 && !paid; i++) {
      s.flags &= ~Assaults.PARLEYED;
      x.p.getInventory().add(new net.minecraft.world.item.ItemStack(silver, 48));
      paid = Assaults.pay(x.p, code);
    }
    check(paid && x.r.sieges.isEmpty(), "A host can be bought off");
    check(x.r.news.stream().anyMatch(n -> n.tier() == Assaults.Tier.WITHDRAWN), "Its end is told as a withdrawal");
    x.p.getInventory().clearContent();
  }

  // ------------------------------------------------------------------ consequences

  static void outcomes(GameTestHelper test) {
    for (var tier : new Assaults.Tier[] {Assaults.Tier.SACKED, Assaults.Tier.HELD, Assaults.Tier.PYRRHIC, Assaults.Tier.CRUSHED}) {
      var x = war(test);
      var s = open(x, x.now);
      s.side.put(x.p.getUUID(), Assaults.DEFEND);
      int esteem = x.b.esteem(x.p.getUUID(), DAWN), garrison = x.town.garrison;
      Assaults.settle(x.r, x.b, s, x.war, x.town, tier, x.now + 100);
      var hold = x.r.hold(x.town);
      var scar = x.r.scars.peekLast();
      var news = x.r.news.peekLast();
      check(x.r.sieges.isEmpty() && scar != null && scar.tier == tier && news != null && news.tier() == tier, "An attack ends as " + tier);
      check(Assaults.lines(news).size() >= 3, "With a summary for those who had a part");
      check(x.b.esteem(x.p.getUUID(), DAWN) > esteem, "The defender's friend is thought better of: " + tier);
      if (tier == Assaults.Tier.SACKED) {
        check(x.town.faction == VESPER && x.town.state == WorldBrain.SState.OCCUPIED.ordinal(), "A sacked town in a war over land changes hands");
        check(scar.dead > 0 && !scar.prisoners.isEmpty() && hold.losses > 0, "People die and are carried off");
        check(Assaults.surcharge(x.r, x.town) >= 20, "Prices rise in a sacked town: " + Assaults.surcharge(x.r, x.town));
        check(news.silver() == 0, "A lost defence pays nothing");
        // recovery
        int losses = hold.losses, price = Assaults.surcharge(x.r, x.town);
        long t = x.now;
        for (int i = 0; i < 400; i++) Economy.step(x.r, x.b, t += Realm.ECON);
        check(hold.losses < losses && Assaults.surcharge(x.r, x.town) < price, "A town recovers with time: " + losses + " to " + hold.losses);
        // the prisoners can be freed
        x.p.snapTo(x.home.x, x.p.getY(), x.home.z, 0, 0);
        var captive = Denizens.spawn((net.minecraft.server.level.ServerLevel) x.p.level(), x.p.blockPosition(), DAWN, 0, 1);
        BODIES.add(captive);
        captive.getPersistentData().putString(Assaults.CAPTIVE, x.town.id.toString());
        captive.getPersistentData().putString("noctisName", scar.prisoners.getFirst());
        int held = scar.prisoners.size();
        check(Assaults.free((net.minecraft.server.level.ServerLevel) x.p.level(), x.p, captive) && scar.prisoners.size() == held - 1, "A prisoner can be freed");
      } else {
        check(x.town.faction == DAWN, "A town that holds keeps its owner: " + tier);
        check(news.silver() > 0, "Defenders are paid: " + tier);
        if (tier == Assaults.Tier.PYRRHIC) check(hold.losses > 0 && x.town.garrison < garrison && scar.dead > 0, "A costly victory costs");
        if (tier == Assaults.Tier.CRUSHED) check(x.war.score <= -30, "A crushed host turns the war: " + x.war.score);
      }
      var tag = Realm.CODEC.encodeStart(NbtOps.INSTANCE, x.r).getOrThrow();
      var back = Realm.CODEC.parse(NbtOps.INSTANCE, tag).getOrThrow();
      check(tag.equals(Realm.CODEC.encodeStart(NbtOps.INSTANCE, back).getOrThrow()) && back.scars.size() == x.r.scars.size() && back.news.size() == x.r.news.size(), "Scars and news survive a reload: " + tier);
    }
  }

  // ------------------------------------------------------------------ the fight in front of a player

  static void live(GameTestHelper test) {
    var l = test.getLevel();
    var s = l.getServer();
    for (boolean defended : new boolean[] {true, false}) {
      var x = war(test);
      var siege = open(x, x.now);
      siege.phase = Realm.INVEST;
      siege.told.clear();
      // a player who has not been told gets the notice first
      check(!Assaults.due(s, x.r, x.b, siege, x.war, x.town, 30, x.now + 10) && siege.told.containsKey(x.p.getUUID()) && siege.phase == Realm.INVEST, "No fight starts on a player who has just arrived");
      check(Assaults.due(s, x.r, x.b, siege, x.war, x.town, 30, x.now + 10 + Assaults.NOTICE) && siege.phase == Realm.ASSAULT, "After the notice the assault begins");
      check(!siege.foes.isEmpty() && !siege.guards.isEmpty(), "Attackers and guards take the field");
      if (defended) siege.side.put(x.p.getUUID(), Assaults.DEFEND);
      else x.p.snapTo(x.p.getX() + 100, x.p.getY(), x.p.getZ(), 0, 0);
      long now = x.now + 3000;
      for (int i = 0; i < 2000 && !x.r.sieges.isEmpty(); i++) {
        now += 20;
        for (var id : new ArrayList<>(defended ? siege.foes : siege.guards)) if (l.getEntity(id) instanceof Mob m && m.isAlive()) m.kill(l);
        Assaults.fight(s, x.r, x.b, siege, now);
      }
      var scar = x.r.scars.peekLast();
      check(x.r.sieges.isEmpty() && scar != null, "The fight ends");
      if (scar != null) check(defended ? scar.tier != Assaults.Tier.SACKED : scar.tier == Assaults.Tier.SACKED, (defended ? "Killing every wave saves the town: " : "Guards dead and nobody at the heart loses it: ") + scar.tier);
      x.p.snapTo(x.town.x + .5, x.p.getY(), x.town.z + .5, 0, 0);
    }
  }

  // ------------------------------------------------------------------ builds are safe

  static void grief(GameTestHelper test) {
    var x = war(test);
    var l = test.getLevel();
    var at = x.p.blockPosition().offset(3, 3, 3);
    l.setBlock(at, net.minecraft.world.level.block.Blocks.TORCH.defaultBlockState(), 2);
    check(!Assaults.mayDamage(l, null, at), "By default raiders damage nothing");
    Assaults.griefOverride = true;
    check(Assaults.mayDamage(l, null, at), "A server may allow it");
    Assaults.griefOverride = null;
    l.setBlock(at, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 3);
  }

  // ------------------------------------------------------------------ the long run

  /** A year of the living world: how often each town is attacked and how the attacks end. */
  static void measure(long[] seeds) {
    Assaults.override = null;
    Assaults.graceOverride = -1;
    for (long seed : seeds) {
      var b = Sim.world(seed);
      var r = Realm.fresh(seed);
      b.realm(r);
      var perTown = new HashMap<UUID, Integer>();
      var known = new HashSet<UUID>();
      var tiers = new java.util.TreeMap<Assaults.Tier, Integer>();
      var when = new HashMap<UUID, List<String>>();
      var seenScars = new HashSet<Assaults.Scar>();
      int maxAtOnce = 0;
      long days = 365, first = -1;
      for (long t = 1; t <= days * Realm.DAY; t++) {
        if (t % WorldBrain.INFLUENCE == WorldBrain.INFLUENCE_AT) b.influenceCycle(t);
        if (t % WorldBrain.SLOW == WorldBrain.SLOW_AT) b.slowCycle(t);
        if (t % WorldBrain.RELATIONS == WorldBrain.RELATIONS_AT) b.relationsCycle(t);
        r.step(null, b, t);
        if (t % 1200 == 1000) {
          maxAtOnce = Math.max(maxAtOnce, r.sieges.size());
          for (var x : r.sieges) if (known.add(x.id)) {
            perTown.merge(x.target, 1, Integer::sum);
            when.computeIfAbsent(x.target, k -> new ArrayList<>()).add((t / Realm.DAY) + ":" + x.attacker + "v" + x.defender);
            if (first < 0) first = t / Realm.DAY;
          }
          for (var c : r.scars) if (seenScars.add(c)) tiers.merge(c.tier, 1, Integer::sum);
          for (var c : r.chronicle) if (c.kind() == Realm.Ch.SIEGE_WITHDRAWN && c.time() > t - 1200) tiers.merge(Assaults.Tier.WITHDRAWN, 1, Integer::sum);
        }
      }
      int towns = b.settlements.size(), max = 0;
      for (var v : perTown.values()) max = Math.max(max, v);
      LOG.info("[AssaultTest] seed {}: {} towns, {} attacks in {} days ({} per town per year, worst town {}), first on day {}, {} at once at most, outcomes {}", seed, towns, known.size(), days,
          String.format(java.util.Locale.ROOT, "%.2f", known.size() / (double) towns), max, first, maxAtOnce, tiers);
      for (var v : when.values()) if (v.size() >= 3) LOG.info("[AssaultTest] repeated town: {}", v);
      check(known.size() <= towns / 2, "Attacks are rare: " + known.size() + " in a year over " + towns + " towns");
      check(max <= 3, "No town is attacked again and again (never twice within three months): " + max);
      check(maxAtOnce <= 2, "The world cap holds: " + maxAtOnce);
      check(first < 0 || first >= 12, "Nothing early: first on day " + first);
      check(known.size() >= 3, "The world still has its wars: " + known.size());
    }
  }
}
