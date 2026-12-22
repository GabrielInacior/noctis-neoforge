package br.noctis;

import br.noctis.Quest.Kind;
import br.noctis.Quest.State;
import br.noctis.QuestTemplates.Context;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * The two kinds of quest (docs/QUESTS.md): every template can be finished through the game's own hooks, accepting never puts anything near the
 * player, a targeted ground raises its pack only when travelled to, and every creature a quest may name spawns somewhere by itself.
 */
final class HuntTest {
  private static final Logger LOG = LoggerFactory.getLogger("noctis-test");
  static final List<String> FAILED = new ArrayList<>();

  static void check(boolean ok, String message) {
    if (!ok) {
      FAILED.add(message);
      LOG.error("[HuntTest] FAILED: {}", message);
    }
  }

  static void run(GameTestHelper test) {
    FAILED.clear();
    var s = test.getLevel().getServer();
    try {
      Quests.enabledOverride = true;
      Nemesis.enabledOverride = true;
      QuestFamilies.darkOverride = true;
      RaidTest.fresh(test);
      QuestData.of(s).reset();
      obtainable(test);
      walk(test);
      open(test);
      targeted(test);
      relicAgain(test);
      flooded(test);
      longList();
    } catch (RuntimeException e) {
      check(false, "The hunt test threw " + e);
      LOG.error("[HuntTest] exception", e);
    } finally {
      for (var d : DialogueTest.BODIES) d.discard();
      DialogueTest.BODIES.clear();
      Hunt.nestOverride = null;
      QuestFamilies.darkOverride = null;
      Quests.enabledOverride = null;
      Nemesis.enabledOverride = null;
      Quests.DEAD.clear();
      QuestData.of(s).reset();
      Nemesis.data(s).reset();
      RaidTest.cleanup(test);
      WorldBrain.get(s).reset();
    }
    LOG.info("[HuntTest] {} failed", FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " hunt checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  private static void load(GameTestHelper test, int x, int z) {
    for (int dx = -3; dx <= 3; dx++) for (int dz = -3; dz <= 3; dz++) test.getLevel().getChunk((x >> 4) + dx, (z >> 4) + dz);
  }

  static void obtainable(GameTestHelper test) {
    var s = test.getLevel().getServer();
    // the test's Overworld is flat plains: only Gehena and the Limiar can be asked what their biomes spawn
    for (var realm : List.of("gehena", "limiar")) {
      var kinds = Hunt.quarry(s, realm);
      check(kinds.size() >= 4, "too few creatures live in " + realm + " for a cull: " + kinds.size());
      for (var k : kinds) check(Hunt.where(s, "noctis:" + k.id()).getString().length() > 10, "no place written for " + k.id());
    }
    var f = Denizens.FACTIONS[0];
    for (var realm : List.of("gehena", "limiar", "overworld"))
      for (var want : Denizens.wants(realm, f)) check(Hunt.material(want) != null && !new ItemStack(Foundry.item(want)).isEmpty(), "a contract asks for " + want + ", which is no item");
    for (var goods : DialogueQuests.SUPPLY)
      for (var item : goods) check(Hunt.supply(item) != null && !new ItemStack(Quests.itemOf(item)).isEmpty(), "No source written for " + item);
    for (var item : List.of("minecraft:emerald", "minecraft:iron_ingot", QuestTemplates.SILVER)) check(Hunt.supply(item) != null, "No source written for " + item);
  }

  /** Every template, offered, accepted and driven to READY by what a player and the world can do. */
  static void walk(GameTestHelper test) {
    var s = test.getLevel().getServer();
    for (var tpl : QuestTemplates.ALL.values()) {
      QuestData.of(s).reset();
      var p = DialogueTest.player(test, 60, tpl.id.equals("masquerade") ? 1 : (tpl.pacts & 2) != 0 ? 1 : 3);
      WorldBrain.get(test.getLevel()).adjustEsteem(p.getUUID(), "t", 0, 60, 0);
      Noctis.put(p, "trials", 3);
      Noctis.put(p, "wins", 7);
      var d = DialogueTest.npc(test, p, 0, 1);
      var target = UUID.randomUUID();
      int x = p.getBlockX() + 2, z = p.getBlockZ() + 2;
      load(test, x, z);
      var ctx = Context.NONE.faction(0).nemesis(target, "Corvin").npc(d.getUUID(), "Elda").mob("minecraft:zombie").count(3)
          .item(tpl.id.equals("rivalry") ? "minecraft:paper" : tpl.id.equals("relic") ? "noctis:grave_dust" : "", tpl.id.equals("relic") ? 1 : 3)
          .place(test.getLevel().dimension().identifier().toString(), x, 0, z, 16);
      var params = ctx.toParams();
      var q = Quests.tryOffer(s, p, tpl.id, d.getUUID(), params, Quests.clock(s)).quest();
      check(q != null, "offer of " + tpl.id);
      if (q == null) continue;
      check(Quests.accept(p, q), "accept of " + tpl.id);
      var b = Quests.book(s, p);
      for (int step = 0; step < 60 && q.state == State.ACTIVE; step++) {
        var o = DialogueQuests.current(q);
        if (o == null) break;
        check(DialogueQuests.describe(q, o) != null && !DialogueQuests.summary(p, q).getString().isBlank(), "a journal line for " + tpl.id);
        switch (o.kind) {
          case KILL_MOB -> {
            var m = EntityType.ZOMBIE.create(test.getLevel(), EntitySpawnReason.EVENT);
            m.snapTo(x, p.getY(), z, 0, 0);
            Quests.onKill(p, m);
          }
          case KILL_NEMESIS -> Quests.onNemesisDead(s, target, p.getUUID(), Quests.clock(s));
          case DELIVER_ITEM -> {
            p.getInventory().add(new ItemStack(Quests.itemOf(Quests.norm(o.key)), o.goal));
            Quests.deliver(p, d.getUUID());
          }
          case FETCH_ITEM -> {
            DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
            var key = Quests.norm(o.key);
            var found = test.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(x - 24, -64, z - 24, x + 24, 320, z + 24), e -> Quests.idOf(e.getItem()).equals(key));
            check(!found.isEmpty(), "the thing to fetch exists for " + tpl.id);
            for (var e : found) {
              p.getInventory().add(e.getItem().copy());
              Quests.onPickup(p, e.getItem().copy(), e.getItem().getCount());
              e.discard();
            }
          }
          case REACH_PLACE, SURVIVE -> {
            p.snapTo(x + .5, p.getY(), z + .5, 0, 0);
            Quests.tickPlayer(s, p, b, Quests.clock(s), false);
          }
          case ESCORT -> {
            d.snapTo(x + .5, p.getY(), z + .5, 0, 0);
            Quests.tickPlayer(s, p, b, Quests.clock(s), false);
          }
          case TALK_TO -> Quests.talk(p, d.getUUID(), o.key);
          case CHOOSE -> Quests.decide(p, q.id.toString(), o.key, "walk", QuestData.Weight.MAJOR);
          case PROTECT -> Quests.onRaid(s, p.getUUID(), 0, Raids.Outcome.REPELLED);
          case SABOTAGE -> {
            var held = new ItemStack(Quests.itemOf(Quests.norm(o.key)));
            Quests.onUse(p, held, new net.minecraft.core.BlockPos(x, p.getBlockY(), z));
          }
          default -> check(false, "the walker knows no way to do " + o.kind + " (" + tpl.id + "): add one, with a source in the game");
        }
      }
      check(q.state == State.READY || q.state == State.COMPLETED, tpl.id + " can be finished, stopped " + q.state + " at " + (DialogueQuests.current(q) == null ? "-" : DialogueQuests.current(q).kind));
      Hunt.dismiss(q);
      d.discard();
    }
  }

  private static int mobs(ServerPlayer p) {
    return p.level().getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(160)).size();
  }

  static void open(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = DialogueTest.player(test, 20, 1);
    var d = DialogueTest.npc(test, p, 0, 1);
    load(test, p.getBlockX(), p.getBlockZ());
    Hunt.nestOverride = false;
    var q = DialogueQuests.offer(p, d, "cull");
    check(q != null, "an open cull");
    if (q == null) return;
    int before = mobs(p);
    Quests.accept(p, q);
    var b = Quests.book(s, p);
    for (int i = 0; i < 20; i++) DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    check(mobs(p) == before, "an open search summons nothing");
    check(!Hunt.targeted(q) && Waypoints.target(s, p, q) == null, "and marks nothing");
    var o = q.objectives.getFirst();
    var m = (Mob) BuiltInRegistries.ENTITY_TYPE.getValue(Identifier.parse(o.key)).create(test.getLevel(), EntitySpawnReason.EVENT);
    m.snapTo(p.getX() + 900, p.getY(), p.getZ() - 700, 0, 0);
    Quests.onKill(p, m);
    check(o.progress == 1, "any kill counts, wherever it happens");
  }

  static void targeted(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = DialogueTest.player(test, 20, 1);
    var d = DialogueTest.npc(test, p, 0, 1);
    Hunt.nestOverride = true;
    var q = DialogueQuests.offer(p, d, "cull");
    check(q != null && Hunt.targeted(q), "a nest");
    if (q == null) return;
    var o = q.objectives.getFirst();
    check(Math.hypot(o.x() - d.getX(), o.z() - d.getZ()) > Hunt.WAKE + 48, "the ground is a journey from the giver");
    load(test, p.getBlockX(), p.getBlockZ());
    int before = mobs(p);
    Quests.accept(p, q);
    var b = Quests.book(s, p);
    for (int i = 0; i < 20; i++) DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    check(mobs(p) == before && Hunt.pack(test.getLevel(), o.x(), o.z(), Hunt.packKey(q)).isEmpty(), "accepting raises nothing");
    var mark = Waypoints.target(s, p, q);
    check(mark != null && mark.radius() == Hunt.AREA, "the area is marked");
    // the player arrives
    o.at(o.dim, p.getBlockX(), 0, p.getBlockZ(), Hunt.AREA);
    if (o.key.matches(".*(zombie|skeleton|spider)")) {
      QuestFamilies.darkOverride = false;
      DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
      check(Hunt.pack(test.getLevel(), o.x(), o.z(), Hunt.packKey(q)).isEmpty(), "night creatures wait for the night");
      QuestFamilies.darkOverride = true;
    }
    DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    var pack = Hunt.pack(test.getLevel(), o.x(), o.z(), Hunt.packKey(q));
    check(pack.size() == Math.min(Hunt.PACK, o.goal), "the pack rises on arrival: " + pack.size() + " of " + o.goal);
    if (pack.isEmpty()) return;
    for (var m : pack) check(m.distanceTo(p) >= Hunt.NEAR - 8, "nothing appears beside the player: " + m.distanceTo(p));
    check(pack.stream().anyMatch(Mob::hasCustomName), "with a leader");
    DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    check(Hunt.pack(test.getLevel(), o.x(), o.z(), Hunt.packKey(q)).size() == pack.size(), "and only once");
    var current = pack.getFirst();
    var first = new EntityJoinLevelEvent(current, test.getLevel(), true);
    Hunt.joined(first);
    check(!first.isCanceled(), "a member saved with the world comes back");
    var strayed = pack.getFirst();
    strayed.snapTo(o.x() + 400, p.getY(), o.z(), 0, 0);
    Quests.onKill(p, strayed);
    check(o.progress == 1, "a member that strayed still counts");
    var outsider = (Mob) strayed.getType().create(test.getLevel(), EntitySpawnReason.EVENT);
    outsider.snapTo(o.x() + 400, p.getY(), o.z(), 0, 0);
    Quests.onKill(p, outsider);
    check(o.progress == 1, "a kill elsewhere does not");
    var old = Hunt.packKey(q);
    pack.forEach(Mob::discard);
    for (int i = 0; i < Hunt.REGATHER + 2; i++) DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    var again = Hunt.pack(test.getLevel(), o.x(), o.z(), Hunt.packKey(q));
    check(!Hunt.packKey(q).equals(old) && again.size() == Math.min(Hunt.PACK, o.goal - o.progress), "the rest gather again: " + again.size());
    current.getPersistentData().putString(Hunt.TAG, old);
    var stale = new EntityJoinLevelEvent(current, test.getLevel(), true);
    Hunt.joined(stale);
    check(stale.isCanceled(), "a leftover of an older pack is refused");
    Quests.abandon(p, q);
    check(Hunt.pack(test.getLevel(), o.x(), o.z(), Hunt.packKey(q)).isEmpty(), "abandoning clears the ground");
  }

  static void relicAgain(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = DialogueTest.player(test, 30, 1);
    var d = DialogueTest.npc(test, p, 0, 3);
    int x = p.getBlockX() + 2, z = p.getBlockZ() + 2;
    load(test, x, z);
    var ctx = Context.NONE.faction(0).item("noctis:grave_dust", 1).place(test.getLevel().dimension().identifier().toString(), x, 0, z, 10);
    WorldBrain.get(test.getLevel()).adjustEsteem(p.getUUID(), "t", 0, 30, 0);
    Noctis.put(p, "trials", 3);
    Noctis.put(p, "wins", 7);
    var q = Quests.tryOffer(s, p, "relic", d.getUUID(), ctx.toParams(), Quests.clock(s)).quest();
    check(q != null, "a relic");
    if (q == null) return;
    Quests.accept(p, q);
    var b = Quests.book(s, p);
    var reach = q.objectives.getFirst();
    Quests.progress(s, p, b, q, reach, reach.goal, Quests.clock(s));
    DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    var area = new AABB(x - 24, -64, z - 24, x + 24, 320, z + 24);
    var found = test.getLevel().getEntitiesOfClass(ItemEntity.class, area);
    check(!found.isEmpty(), "the relic is laid");
    var stack = new ItemStack(Quests.itemOf("noctis:grave_dust"));
    found.forEach(ItemEntity::discard);
    Quests.onPickup(p, stack, 1);
    // carried off and lost before the turn-in
    check(!Quests.turnIn(p, q) && q.state == State.ACTIVE, "without it there is no turn-in");
    q.param("placed", "0");
    DialogueQuests.tickPlayer(s, p, b, Quests.clock(s) + 400);
    check(!test.getLevel().getEntitiesOfClass(ItemEntity.class, area).isEmpty(), "and it can be found again");
    test.getLevel().getEntitiesOfClass(ItemEntity.class, area).forEach(ItemEntity::discard);
    Quests.abandon(p, q);
  }

  /** A camp that turns out to be all water moves its mark instead of waiting for ever. */
  static void flooded(GameTestHelper test) {
    var p = DialogueTest.player(test, 20, 1);
    var l = test.getLevel();
    int x = p.getBlockX() + 400, z = p.getBlockZ() + 400;
    for (int dx = -40; dx <= 40; dx += 8) for (int dz = -40; dz <= 40; dz += 8) l.getChunk((x + dx) >> 4, (z + dz) >> 4);
    for (int dx = -36; dx <= 36; dx += 6)
      for (int dz = -36; dz <= 36; dz += 6) {
        int y = l.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x + dx, z + dz);
        l.setBlock(new net.minecraft.core.BlockPos(x + dx, y, z + dz), net.minecraft.world.level.block.Blocks.WATER.defaultBlockState(), 2);
      }
    var q = new Quest();
    q.objectives.add(Quest.Objective.of(Kind.KILL_MOB).at(l.dimension().identifier().toString(), x, 0, z, Hunt.AREA));
    check(Hunt.moved(p, q, q.objectives.getFirst(), x, z, new java.util.Random(1)), "an unusable ground moves");
    check(Math.hypot(q.objectives.getFirst().x() - x, q.objectives.getFirst().z() - z) >= 70, "to somewhere else");
  }

  static void longList() {
    var q = new Quest();
    var ids = new ArrayList<String>();
    for (int i = 0; i < 6; i++) ids.add(UUID.randomUUID().toString());
    q.param("foes", String.join(",", ids));
    check(QuestFamilies.foes(Quest.load(q.save())).size() == 6, "a whole siege wave is remembered");
  }
}
