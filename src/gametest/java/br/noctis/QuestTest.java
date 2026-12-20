package br.noctis;

import br.noctis.Quest.Kind;
import br.noctis.Quest.Objective;
import br.noctis.Quest.State;
import br.noctis.QuestData.Book;
import br.noctis.QuestData.Weight;
import br.noctis.QuestTemplates.Context;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtOps;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.LevelBasedPermissionSet;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec2;
import net.neoforged.neoforge.common.NeoForge;

/**
 * The quest engine, phase D1 (docs/DIALOGUE.md): the tables and the difficulty functions, every transition of the state machine and the
 * illegal ones, the offers and their refusals, the caps (5, 12, 50, 200), every objective kind that has a hook (the real events are
 * posted where they exist), the rewards with the daily limit and the repeat rule, decisions, the conscience axis, ripples (once, in
 * order, across a save), the world resolving quests (a Nemesis killed elsewhere, a giver that dies, a settlement that falls), the
 * saved book field by field and damaged, the commands, and the cost of the tick. Most blocks use the server's quest book (the engine
 * reads it from the server) and reset it when they are done.
 */
final class QuestTest {
  private QuestTest() {}

  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");
  static final long DAY = Quest.DAY;
  static final UUID GIVER = new UUID(1, 2);

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[QuestTest] FAILED: {}", message);
    }
  }

  static void run(GameTestHelper test, ServerPlayer unused) {
    checks = 0;
    FAILED.clear();
    var s = test.getLevel().getServer();
    try {
      Quests.enabledOverride = true;
      Nemesis.enabledOverride = true;
      Nemesis.speedOverride = 1.0;
      RaidTest.fresh(test);
      QuestData.of(s).reset();
      tables();
      stateMachine();
      stages();
      offers(test);
      caps(test);
      objectives(test);
      rewards(test);
      decisions(test);
      conscience(test);
      ripples(test);
      handlers(test);
      world(test);
      persistence();
      commands(test);
      budget(test);
    } catch (RuntimeException e) {
      check(false, "The quest test threw " + e);
      LOG.error("[QuestTest] exception", e);
    } finally {
      Quests.enabledOverride = null;
      Nemesis.enabledOverride = null;
      Nemesis.speedOverride = null;
      QuestRipples.HANDLERS.remove("t_count");
      QuestRipples.HANDLERS.remove("t_boom");
      Quests.DEAD.clear();
      QuestData.of(s).reset();
      Raids.override = null;
      Nemesis.data(s).reset();
      RaidTest.cleanup(test);
      Raids.book(s).reset();
      WorldBrain.get(s).reset();
    }
    LOG.info("[QuestTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " quest checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  // ------------------------------------------------------------------ helpers

  static ServerPlayer player(GameTestHelper test, int level, int path) {
    var p = RaidTest.player(test, level);
    Noctis.put(p, "path", path);
    Noctis.put(p, "bxp", 0);
    p.getInventory().clearContent();
    p.getAbilities().instabuild = false; // a placed player copies the test world's creative abilities: a full inventory would swallow items
    return p;
  }

  static Quest mk(Kind kind, int goal) {
    var q = new Quest();
    q.template = "hunt";
    q.days = 2;
    q.objectives.add(Objective.of(kind).goal(goal));
    q.refreshStage();
    return q;
  }

  /** A quest of the player's book, accepted, with the objectives given. */
  static Quest active(GameTestHelper test, ServerPlayer p, String template, Objective... objectives) {
    var s = test.getLevel().getServer();
    var b = Quests.book(s, p);
    var q = new Quest();
    q.template = template;
    q.giver = GIVER;
    q.days = 5;
    q.power = 100;
    q.offeredAt = Quests.clock(s);
    for (var o : objectives) q.objectives.add(o);
    q.refreshStage();
    b.quests.add(q);
    q.accept(Quests.clock(s));
    return q;
  }

  static Book book(GameTestHelper test, ServerPlayer p) {
    return Quests.book(test.getLevel().getServer(), p);
  }

  static String ctxNpc(UUID id) {
    return id.toString();
  }

  // ------------------------------------------------------------------ tables and difficulty

  static void tables() {
    check(QuestTemplates.ids().equals(List.of("hunt", "rivalry", "succession", "defence", "amends", "bounty", "supply", "relic", "masquerade", "cull", "escort", "funeral")), "Twelve families in the order of the design");
    for (var t : QuestTemplates.ALL.values()) {
      var q = new Quest();
      q.template = t.id;
      q.params.put("targetName", "Corvin");
      check(t.title.apply(q).getString().length() > 0 && t.minTier >= 1 && t.maxTier <= 5 && t.minTier <= t.maxTier && t.pacts != 0 && t.blocs != 0, "Template is complete: " + t.id);
      check(t.daysAt(1) == t.daysLow && t.daysAt(5) == t.daysHigh, "Days at the ends of the tiers: " + t.id);
    }
    check(Quests.SHARE[1] == .052 && Quests.SHARE[2] == .060 && Quests.SHARE[3] == .068 && Quests.SHARE[4] == .032 && Quests.SHARE[5] == .028, "Tier shares of tools/quest_sim.py");
    check(Quests.DAILY_CAP == .20 && Quests.REPEAT == .5 && QuestData.ACTIVE == 5 && QuestData.OFFERED == 12 && QuestData.FINISHED == 50 && QuestData.DECISIONS == 200, "Daily cap, repeat, and the four caps");
    check(Quests.tierForLevel(1) == 1 && Quests.tierForLevel(12) == 1 && Quests.tierForLevel(13) == 2 && Quests.tierForLevel(25) == 3 && Quests.tierForLevel(37) == 4 && Quests.tierForLevel(49) == 5 && Quests.tierForLevel(100) == 5 && Quests.tierForLevel(0) == 1, "Tier by level: 1 + (level - 1) / 12");
    check(Quests.tierCap(49, 1, 100, false) == 3 && Quests.tierCap(49, 2, 100, false) == 4 && Quests.tierCap(49, 3, 100, false) == 5 && Quests.tierCap(5, 3, 100, false) == 1, "The pact stage plus two caps the tier");
    check(Quests.tierCap(49, 3, 0, true) == 2 && Quests.tierCap(49, 3, 30, true) == 5 && Quests.tierCap(49, 3, 29, true) == 4 && Quests.tierCap(49, 3, -20, true) == 1 && Quests.tierCap(49, 3, -90, true) == 1 && Quests.tierCap(49, 3, 0, false) == 5, "Esteem 10 n - 20 opens tier n, and never below 1");
    double pp = Quests.playerPower(1, 0, 20);
    check(pp == 50, "Player power at level 1: " + pp);
    check(Quests.playerPower(49, 0, 20) == 210 && Quests.playerPower(1, 20, 40) == 50 + 30 + 10, "Level, armour (capped) and health move the power");
    check(Quests.danger(30, 50) == Quests.Danger.EASY && Quests.danger(50, 50) == Quests.Danger.FAIR && Quests.danger(65, 50) == Quests.Danger.HARD && Quests.danger(80, 50) == Quests.Danger.DEADLY, "Danger lines easy, fair, hard, deadly");
    check(Quests.reachable(30, 50) && Quests.reachable(70, 50) && !Quests.reachable(29, 50) && !Quests.reachable(71, 50), "Reach 0.6 to 1.4 of the player's power");
    check(Quests.recommendedLevel(50) == 1 && Quests.recommendedLevel(220) == 52 && Quests.recommendedLevel(1000) == 100 && Quests.recommendedLevel(0) == 1, "Recommended level");
    check(Quests.defaultPower(3) == 140, "Default target power of a tier");
    for (var d : Quests.Danger.values()) check(!d.text().getString().isEmpty(), "Danger text " + d);
    check(Quests.conscienceName(-2).getString().equals("Mercy") && Quests.conscienceName(2).getString().equals("Ruthless"), "The ends of the conscience axis have names");
    // the Fx strings of the dialogue scripts
    var fx = Quests.Fx.parse(List.of("conscience:+1", "flag:a", "unflag:b", "esteem:+4", "grudge:-2", "ripple:6d:nemesis_returns", "ripple:x:y", "nonsense", "conscience:zz"));
    check(fx.conscience() == 1 && fx.flags().equals(List.of("a")) && fx.unflags().equals(List.of("b")) && fx.esteem() == 4 && fx.grudge() == -2 && fx.ripples().size() == 1 && fx.ripples().getFirst().days() == 6 && fx.ripples().getFirst().id().equals("nemesis_returns") && fx.faction() == -1, "Dialogue effect strings parse and bad ones are ignored");
    check(Quests.Fx.parse(List.of("esteem:3:-5")).faction() == 3 && Quests.Fx.parse(List.of("esteem:3:-5")).esteem() == -5, "esteem:faction:delta");
  }

  // ------------------------------------------------------------------ the state machine

  static void stateMachine() {
    long t = 1000;
    // the happy road: OFFERED -> ACTIVE -> READY -> COMPLETED
    var q = mk(Kind.CRAFT, 1);
    check(q.state == State.OFFERED && !q.state.live() && q.state.open(), "A quest begins OFFERED");
    check(!q.turnIn(t) && !q.abandon(t) && !q.fail(t, "x", false) && !q.ready(t) && !q.reopen() && !q.lapseDeadline(t), "Nothing but accept or decline or lapse works on an offer");
    check(q.accept(t) && q.state == State.ACTIVE && q.acceptedAt == t && q.deadline == t + 2 * DAY, "accept: ACTIVE with the deadline from now");
    check(!q.accept(t) && !q.decline(t) && !q.lapseOffer(t + 9 * DAY) && q.state == State.ACTIVE, "accept twice, decline and lapse of an offer do nothing to an active quest");
    check(!q.ready(t) && q.state == State.ACTIVE, "Not ready while an objective is open");
    var o = q.objectives.getFirst();
    check(q.bump(o, 1) && o.done() && q.ready(t) && q.state == State.READY && !q.ready(t), "Objective met: ACTIVE to READY once");
    check(!q.bump(o, 1) && o.progress == 1, "A finished objective takes no more");
    check(q.turnIn(t + 5) && q.state == State.COMPLETED && q.resolvedAt == t + 5 && !q.byWorld && !q.partial, "turnIn: COMPLETED, full credit");
    check(!q.turnIn(t) && !q.abandon(t) && !q.fail(t, "x", false) && !q.completePartial(t, "x") && !q.lapseDeadline(t + 99 * DAY) && !q.force(t) && !q.reopen() && q.state == State.COMPLETED, "A completed quest cannot be turned in twice, abandoned, failed or expired");
    // decline and lapse
    q = mk(Kind.CRAFT, 1);
    check(q.decline(t) && q.state == State.EXPIRED && q.why.equals("declined") && !q.decline(t) && !q.accept(t), "decline: EXPIRED, once, and it cannot be accepted after");
    q = mk(Kind.CRAFT, 1);
    q.offeredAt = t;
    check(!q.lapseOffer(t + Quest.OFFER_LIFE - 1) && q.lapseOffer(t + Quest.OFFER_LIFE) && q.state == State.EXPIRED && q.why.equals("lapsed") && !q.lapseOffer(t + 9 * DAY), "An offer lapses after three days, once");
    q = mk(Kind.CRAFT, 1);
    check(q.withdraw(t, "target_dead") && q.state == State.EXPIRED && q.byWorld && !q.withdraw(t, "again"), "withdraw: the world closes an offer");
    // deadline
    q = mk(Kind.CRAFT, 1);
    q.accept(t);
    check(!q.lapseDeadline(t + 2 * DAY - 1) && q.lapseDeadline(t + 2 * DAY) && q.state == State.EXPIRED && q.why.equals("deadline") && !q.lapseDeadline(t + 3 * DAY), "The deadline expires an active quest, once");
    q = mk(Kind.CRAFT, 1);
    q.days = 0;
    q.accept(t);
    check(q.deadline == 0 && !q.lapseDeadline(t + 999 * DAY), "No deadline means never");
    q = mk(Kind.CRAFT, 1);
    q.accept(t);
    q.bump(q.objectives.getFirst(), 1);
    q.ready(t);
    check(q.state == State.READY && q.lapseDeadline(t + 3 * DAY) && q.state == State.EXPIRED, "A ready quest still expires when it is not turned in");
    // abandon, fail
    q = mk(Kind.CRAFT, 1);
    q.accept(t);
    check(q.abandon(t) && q.state == State.ABANDONED && !q.abandon(t) && !q.fail(t, "x", false) && !q.turnIn(t), "abandon: ABANDONED, once");
    q = mk(Kind.CRAFT, 1);
    q.accept(t);
    check(q.fail(t, "died", false) && q.state == State.FAILED && q.why.equals("died") && !q.byWorld && !q.fail(t, "again", true) && q.why.equals("died"), "fail: FAILED, once, the first reason stays");
    q = mk(Kind.CRAFT, 1);
    check(!q.fail(t, "x", false) && !q.abandon(t), "An offer cannot fail or be abandoned, only declined or withdrawn");
    // the world
    q = mk(Kind.CRAFT, 1);
    q.accept(t);
    check(q.completePartial(t, "target_dead") && q.state == State.COMPLETED && q.partial && q.byWorld && !q.completePartial(t, "again"), "completePartial: COMPLETED with half credit, once");
    q = mk(Kind.CRAFT, 1);
    q.accept(t);
    check(q.fail(t, "giver_dead", true) && q.byWorld && q.state == State.FAILED, "The world can fail a quest");
    q = mk(Kind.CRAFT, 1);
    q.accept(t);
    q.bump(q.objectives.getFirst(), 1);
    q.ready(t);
    check(q.completePartial(t, "giver_dead") && q.partial, "A ready quest whose giver died is paid as partial");
    q = mk(Kind.CRAFT, 1);
    q.accept(t);
    check(q.force(t) && q.state == State.COMPLETED && q.objectives.getFirst().done() && !q.partial && !q.force(t), "force fills every objective and completes at full credit, once");
    // reopen
    q = mk(Kind.CRAFT, 1);
    q.accept(t);
    q.bump(q.objectives.getFirst(), 1);
    q.ready(t);
    q.objectives.getFirst().progress = 0;
    check(q.reopen() && q.state == State.ACTIVE && !q.reopen(), "reopen: READY back to ACTIVE when what was counted is gone");
    // an offer with an objective already met on accept goes straight to READY
    q = mk(Kind.CRAFT, 1);
    q.objectives.getFirst().progress = 1;
    q.accept(t);
    check(q.state == State.READY, "A quest whose objectives are already met is READY at once");
    // all seven states are reached and open/live/finished make sense
    int open = 0, live = 0, fin = 0;
    for (var st : State.values()) {
      if (st.open()) open++;
      if (st.live()) live++;
      if (st.finished()) fin++;
    }
    check(State.values().length == 7 && open == 3 && live == 2 && fin == 4 && State.of(99) == State.OFFERED && Kind.values().length == 15, "Seven states, fifteen kinds");
    // save round trip of a quest with every field set
    q = new Quest();
    q.template = "relic";
    q.tier = 4;
    q.giver = new UUID(5, 6);
    q.settlement = new UUID(7, 8);
    q.faction = 3;
    q.days = 9;
    q.power = 321;
    q.deadline = 111;
    q.offeredAt = 22;
    q.acceptedAt = 33;
    q.resolvedAt = 44;
    q.byWorld = q.partial = q.paid = true;
    q.why = "fallen";
    q.state = State.FAILED;
    q.objectives.add(Objective.of(Kind.FETCH_ITEM).key("minecraft:diamond").npc(new UUID(9, 9)).at("minecraft:overworld", 10, -4, 30, 12).goal(3).stage(1).optional().consume());
    q.objectives.add(Objective.of(Kind.SURVIVE).goal(30).stage(0));
    q.objectives.getFirst().progress = 2;
    q.param("targetName", "Corvin");
    q.param("exclusive", "seat");
    q.choices.add("a:b");
    q.flags.add("kept_trophy");
    q.plan.xp = 77;
    q.plan.silver = 5;
    q.plan.boost = 9;
    q.plan.esteem(2, 6).grudge(3, -4).item("minecraft:emerald", 3);
    q.plan.art = "x";
    q.plan.unlocks.add("page_1");
    var tag = q.save();
    var back = Quest.load(tag);
    check(back.save().equals(tag) && back.id.equals(q.id) && back.state == State.FAILED && back.objectives.getFirst().npc.equals(new UUID(9, 9).toString()) && back.objectives.getFirst().consume && back.objectives.getFirst().optional && back.objectives.getFirst().x() == 10 && back.objectives.getFirst().y() == -4 && back.plan.items.getFirst().equals("minecraft:emerald*3") && back.plan.esteem.getFirst()[1] == 6 && back.plan.grudge.getFirst()[1] == -4, "A quest survives NBT field by field");
    var wild = new CompoundTag();
    wild.putIntArray("v", new int[] {99, 99, 99, 99, 9999, -5, 7, 7, 7});
    wild.putString("id", "junk");
    var w = Quest.load(wild);
    check(w.tier == 5 && w.faction == WorldBrain.F - 1 && w.state == State.OFFERED && w.days == 365 && w.power == 0 && w.objectives.isEmpty(), "Wild numbers are clamped");
    check(Quest.load(new CompoundTag()).state == State.OFFERED, "An empty tag is a fresh offer");
  }

  static void stages() {
    var q = new Quest();
    q.objectives.add(Objective.of(Kind.TALK_TO).stage(0));
    q.objectives.add(Objective.of(Kind.CRAFT).goal(2).stage(1));
    q.objectives.add(Objective.of(Kind.CHOOSE).stage(1).optional());
    q.refreshStage();
    q.accept(10);
    var a = q.objectives.get(0);
    var b = q.objectives.get(1);
    var c = q.objectives.get(2);
    check(q.stage == 0 && q.listens(a) && !q.listens(b), "Only the objectives of the current stage listen");
    check(!q.bump(b, 1) && b.progress == 0, "A later stage takes no progress");
    check(q.bump(a, 1) && q.stage == 1 && q.listens(b) && q.listens(c) && !q.ready(10), "Finishing a stage opens the next one");
    q.bump(b, 2);
    check(q.ready(10) && q.state == State.READY, "An optional objective does not hold the quest back");
    check(q.lastStage() == 1, "The last stage");
  }

  // ------------------------------------------------------------------ offers

  static void offers(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    long now = Quests.clock(s);
    var nd = Nemesis.data(s);
    var target = Nemesis.create(nd, 0, 3, now, nd.rnd());
    var ctx = Context.NONE.faction(0).nemesis(target.id, target.name).tier(0, (int) Nemesis.power(target));
    var brain = WorldBrain.get(s);
    // esteem 0 allows tier 2 only, though the level (20) and the stage would allow 2 or 3
    var r = Quests.tryOffer(s, p, "hunt", GIVER, ctx.toParams(), now);
    check(r.quest() != null && r.quest().state == State.OFFERED && r.quest().tier == Math.min(2, Quests.tierForLevel(20)) && r.quest().giver.equals(GIVER) && r.quest().faction == 0, "A hunt is offered at the tier the level and esteem allow: " + (r.quest() == null ? r.why() : r.quest().tier));
    var q = r.quest();
    check(q.objectives.size() == 1 && q.objectives.getFirst().kind == Kind.KILL_NEMESIS && q.objectives.getFirst().key.equals(target.id.toString()) && q.param("targetName").equals(target.name) && q.days == 7 && q.offeredAt == now, "It asks for the Nemesis, with the name and the deadline");
    check(q.plan.xp > 0 && q.plan.silver > 0 && !q.plan.esteem.isEmpty() && q.plan.esteem.getFirst()[0] == 0, "The reward plan is computed at the offer: xp " + q.plan.xp + ", silver " + q.plan.silver);
    int expect = (int) Math.round(Web.need(20) * Quests.SHARE[q.tier] * 1.0 * Quests.DANGER_PAY[Quests.danger(q.power, Quests.playerPower(p)).ordinal()]);
    check(q.plan.xp == expect, "XP is the share of the level's need, by tier and danger: " + q.plan.xp + " vs " + expect);
    check(Quests.tryOffer(s, p, "hunt", GIVER, ctx.toParams(), now).why().equals("dup"), "The same quest twice is refused: a generator may call again");
    brain.adjustEsteem(p.getUUID(), "x", 0, 40, now);
    var hi = Quests.tryOffer(s, p, "bounty", GIVER, ctx.tier(5, 200).toParams(), now);
    check(hi.quest() != null && hi.quest().tier == Math.min(5, Quests.tierForLevel(20)), "A generator may ask for a tier, never above what the player can be offered: " + (hi.quest() == null ? hi.why() : hi.quest().tier));
    // refusals
    check(Quests.tryOffer(s, p, "nothing", GIVER, Map0(), now).why().equals("unknown"), "Unknown template");
    check(Quests.tryOffer(s, p, "hunt", GIVER, Context.NONE.faction(0).toParams(), now).why().equals("ctx"), "A hunt with no target lacks its context");
    Quests.enabledOverride = false;
    check(Quests.tryOffer(s, p, "hunt", GIVER, ctx.toParams(), now).why().equals("off"), "The switch off refuses");
    Quests.enabledOverride = true;
    var mortal = player(test, 20, 0);
    check(Quests.tryOffer(s, mortal, "hunt", GIVER, ctx.toParams(), now).why().equals("pact") && Quests.tryOffer(s, mortal, "supply", GIVER, Context.NONE.toParams(), now).quest() != null, "A mortal is not offered a hunt but may be offered a supply quest");
    check(Quests.tryOffer(s, p, "masquerade", GIVER, Context.NONE.faction(1).npc(new UUID(3, 3), "W").toParams(), now).why().equals("bloc"), "A Masquerade quest is a court's business, not a pack's");
    var low = player(test, 1, 1);
    check(Quests.tryOffer(s, low, "relic", GIVER, Context.NONE.toParams(), now).why().equals("tier"), "A level 1 player is below tier 2 for a relic");
    // cooldown after completion and after abandoning
    var c = Quests.tryOffer(s, p, "supply", GIVER, Context.NONE.npc(new UUID(4, 4), "Aunt").toParams(), now).quest();
    check(c != null && Quests.accept(p, c) && Quests.complete(p, c) && c.state == State.COMPLETED && c.paid, "An operator completion pays");
    check(Quests.tryOffer(s, p, "supply", GIVER, Context.NONE.npc(new UUID(4, 5), "Uncle").toParams(), now).why().equals("cool"), "A template cools down after a completion");
    var e = Quests.tryOffer(s, p, "cull", GIVER, Context.NONE.toParams(), now).quest();
    check(e != null && Quests.accept(p, e) && Quests.abandon(p, e) && e.state == State.ABANDONED && Quests.tryOffer(s, p, "cull", GIVER, Context.NONE.toParams(), now).why().equals("cool"), "Abandoning keeps the template away for two days");
    check(!Quests.abandon(p, e) && !Quests.complete(p, e) && !Quests.turnIn(p, e) && !Quests.accept(p, e), "An abandoned quest is closed for good");
    // accept on a lapsed offer expires it
    var lp = Quests.tryOffer(s, p, "funeral", GIVER, Context.NONE.place("minecraft:overworld", 0, 64, 0, 8).toParams(), now).quest();
    lp.offeredAt = now - 4 * DAY;
    check(lp != null && !Quests.accept(p, lp) && lp.state == State.EXPIRED, "Accepting an offer that has lapsed expires it");
    // decline
    var dq = Quests.tryOffer(s, p, "defence", GIVER, Context.NONE.npc(new UUID(6, 6), "Cap").toParams(), now).quest();
    check(dq != null && Quests.decline(p, dq) && dq.state == State.EXPIRED && !Quests.decline(p, dq), "Declining closes an offer once");
    // the objectives of every template build for a full context
    var full = Context.NONE.faction(0).nemesis(target.id, "T").rival(new UUID(8, 8), "R").npc(new UUID(9, 9), "N").item("minecraft:iron_ingot", 3).place("minecraft:overworld", 5, 64, 5, 10).settlement(new UUID(2, 2), "Town").tier(0, 0);
    for (var id : QuestTemplates.ids()) {
      var o = QuestTemplates.get(id).build.apply(full, 2);
      check(o != null && !o.isEmpty() && o.size() <= Quest.MAX_OBJECTIVES, "Template builds objectives: " + id);
    }
    check(QuestTemplates.get("hunt").build.apply(Context.NONE, 1) == null && QuestTemplates.get("escort").build.apply(Context.NONE.npc(new UUID(1, 1), "x"), 1) == null && QuestTemplates.get("funeral").build.apply(Context.NONE, 1) == null, "Families that need a target, a place or a person say so");
    var ctx2 = Context.of(full.toParams());
    check(ctx2.equals(full), "A context survives the string map: " + ctx2);
    check(Context.of(java.util.Map.of("faction", "zz", "x", "")).faction() == -1, "A bad number in the map is the default");
    QuestData.of(s).reset();
  }

  private static java.util.Map<String, String> Map0() {
    return java.util.Map.of();
  }

  // ------------------------------------------------------------------ caps

  static void caps(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    long now = Quests.clock(s);
    var b = Quests.book(s, p);
    // twelve offers, the oldest lapses for the thirteenth
    var made = new ArrayList<Quest>();
    for (int i = 0; i < 13; i++) {
      var r = Quests.tryOffer(s, p, "supply", GIVER, Context.NONE.settlement(new UUID(77, i), "T" + i).npc(new UUID(5, i), "N").toParams(), now + i);
      check(r.quest() != null, "Offer " + i + " is made: " + r.why());
      if (r.quest() != null) made.add(r.quest());
    }
    check(b.count(State.OFFERED) == 12 && made.getFirst().state == State.EXPIRED && made.getFirst().why.equals("crowded") && made.getLast().state == State.OFFERED, "At twelve offers the oldest lapses for a new one");
    // five active quests
    int accepted = 0;
    for (var q : made) if (q.state == State.OFFERED && Quests.accept(p, q)) accepted++;
    check(accepted == QuestData.ACTIVE && b.live() == 5 && b.count(State.OFFERED) == 7, "Only five quests can be active: " + accepted);
    // fifty finished
    var d = new Book();
    for (int i = 0; i < 60; i++) {
      var q = mk(Kind.CRAFT, 1);
      q.template = "x" + i;
      q.state = State.COMPLETED;
      q.resolvedAt = i;
      d.quests.add(q);
    }
    d.trimFinished();
    boolean oldestGone = d.quests.stream().noneMatch(q -> q.resolvedAt < 10);
    check(d.finished() == 50 && oldestGone && d.quests.stream().anyMatch(q -> q.resolvedAt == 59), "Fifty finished quests are kept, the oldest dropped");
    var pinned = mk(Kind.CRAFT, 1);
    pinned.state = State.COMPLETED;
    pinned.resolvedAt = -5;
    d.quests.add(pinned);
    d.ripples.add(new QuestData.Ripple(5, "x", pinned.id.toString(), 0));
    d.trimFinished();
    check(d.quests.contains(pinned) && d.finished() == 50, "A finished quest that a ripple still needs is not dropped");
    // 200 decisions, never dropping one with a ripple pending
    QuestData.of(s).reset();
    var b2 = Quests.book(s, p);
    for (int i = 0; i < 3; i++) Quests.decide(p, null, "keep" + i, "o", Weight.MAJOR, new Quests.Fx(0, List.of(), List.of(), -1, 0, 0, List.of(new Quests.Fx.Spec(30, "t_none"))));
    for (int i = 0; i < 230; i++) Quests.decide(p, null, "n" + i, "o", i % 2 == 0 ? Weight.MAJOR : Weight.DEFINING);
    boolean kept = b2.decision(1) != null && b2.decision(2) != null && b2.decision(3) != null;
    check(b2.decisions.size() == 200 && kept && !b2.decidedAnywhere("n0") && b2.decidedAnywhere("n229"), "The log holds 200 and keeps entries whose ripple is pending: " + b2.decisions.size());
    check(b2.ripples.size() == 3, "The three ripples are pending");
    // 64 ripples at most, QuestData.FLAGS flags
    for (int i = 0; i < 70; i++) Quests.scheduleRipple(b2, 1000 + i, "t_none", "", 0);
    check(b2.ripples.size() == QuestData.RIPPLES, "At most 64 ripples are pending: " + b2.ripples.size());
    for (int i = 0; i < QuestData.FLAGS + 40; i++) Quests.setFlag(b2, "f" + i);
    check(b2.flags.size() == QuestData.FLAGS && !Quests.setFlag(b2, "one_more") && Quests.setFlag(b2, "f0"), "At most QuestData.FLAGS flags; one already set still counts as set");
    QuestData.of(s).reset();
  }

  // ------------------------------------------------------------------ objectives

  static void objectives(GameTestHelper test) {
    var s = test.getLevel().getServer();
    var l = test.getLevel();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    var other = player(test, 20, 1);
    var b = book(test, p);
    var bus = NeoForge.EVENT_BUS;
    var here = p.blockPosition();
    // KILL_MOB by type, through the real death event
    var q = active(test, p, "cull", Objective.of(Kind.KILL_MOB).key("minecraft:zombie").goal(3));
    var zombie = EntityType.ZOMBIE.create(l, EntitySpawnReason.TRIGGERED);
    var skeleton = EntityType.SKELETON.create(l, EntitySpawnReason.TRIGGERED);
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(zombie, p.damageSources().playerAttack(p)));
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(skeleton, p.damageSources().playerAttack(p)));
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(zombie, other.damageSources().playerAttack(other)));
    check(q.objectives.getFirst().progress == 1 && q.state == State.ACTIVE, "A kill counts for the killer and the type only: " + q.objectives.getFirst().progress);
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(zombie, p.damageSources().playerAttack(p)));
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(zombie, p.damageSources().playerAttack(p)));
    check(q.state == State.READY, "Three zombies make it READY (giver set: turn-in waits)");
    // a tag, a faction mark, a place
    var q2 = active(test, p, "cull", Objective.of(Kind.KILL_MOB).key("#minecraft:undead").goal(1));
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(skeleton, p.damageSources().playerAttack(p)));
    check(q2.state == State.READY, "An entity tag works as a key");
    var q3 = active(test, p, "cull", Objective.of(Kind.KILL_MOB).key("faction:2").goal(1));
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(zombie, p.damageSources().playerAttack(p)));
    check(q3.state == State.ACTIVE, "A plain zombie is not a faction's fighter");
    zombie.getPersistentData().putInt("noctisGuard", 1);
    zombie.getPersistentData().putInt("noctisFaction", 2);
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(zombie, p.damageSources().playerAttack(p)));
    check(q3.state == State.READY, "A guard of the faction counts for faction:N");
    zombie.getPersistentData().remove("noctisGuard");
    var q4 = active(test, p, "cull", Objective.of(Kind.KILL_MOB).key("minecraft:zombie").goal(1).at(l.dimension().identifier().toString(), here.getX() + 200, here.getY(), here.getZ(), 20));
    zombie.setPos(here.getX(), here.getY(), here.getZ());
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(zombie, p.damageSources().playerAttack(p)));
    check(q4.state == State.ACTIVE, "A kill outside the region does not count");
    zombie.setPos(here.getX() + 200, here.getY(), here.getZ());
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(zombie, p.damageSources().playerAttack(p)));
    check(q4.state == State.READY, "A kill inside the region counts");
    // CRAFT, BREW, FEED, FETCH_ITEM by their events
    var qc = active(test, p, "x", Objective.of(Kind.CRAFT).key("minecraft:diamond_sword").goal(2));
    bus.post(new net.neoforged.neoforge.event.entity.player.PlayerEvent.ItemCraftedEvent(p, new ItemStack(Items.IRON_SWORD), new net.minecraft.world.SimpleContainer(1)));
    check(qc.objectives.getFirst().progress == 0, "Crafting something else does not count");
    bus.post(new net.neoforged.neoforge.event.entity.player.PlayerEvent.ItemCraftedEvent(p, new ItemStack(Items.DIAMOND_SWORD, 2), new net.minecraft.world.SimpleContainer(1)));
    check(qc.state == State.READY, "Crafting counts by stack size");
    var qb = active(test, p, "x", Objective.of(Kind.BREW).key("minecraft:potion").goal(1));
    bus.post(new net.neoforged.neoforge.event.brewing.PlayerBrewedPotionEvent(p, new ItemStack(Items.POTION)));
    check(qb.state == State.READY, "Taking a potion from the brewing stand counts");
    var qf = active(test, p, "x", Objective.of(Kind.FEED).key("minecraft:cow").goal(1));
    var cow = EntityType.COW.create(l, EntitySpawnReason.TRIGGERED);
    Quests.onFeed(p, zombie);
    check(qf.state == State.ACTIVE, "Feeding on the wrong victim does not count");
    Quests.onFeed(p, cow);
    check(qf.state == State.READY, "Feeding on the right victim counts");
    var qp = active(test, p, "x", Objective.of(Kind.FETCH_ITEM).key("minecraft:diamond").goal(3).consume());
    var drop = new ItemEntity(l, p.getX(), p.getY(), p.getZ(), new ItemStack(Items.DIAMOND, 1));
    bus.post(new net.neoforged.neoforge.event.entity.player.ItemEntityPickupEvent.Post(p, drop, new ItemStack(Items.DIAMOND, 3)));
    check(qp.objectives.getFirst().progress == 2, "A pickup counts what left the stack: " + qp.objectives.getFirst().progress);
    bus.post(new net.neoforged.neoforge.event.entity.player.ItemEntityPickupEvent.Post(p, new ItemEntity(l, p.getX(), p.getY(), p.getZ(), new ItemStack(Items.EMERALD, 1)), new ItemStack(Items.EMERALD, 3)));
    check(qp.objectives.getFirst().progress == 2, "Another item does not count");
    bus.post(new net.neoforged.neoforge.event.entity.player.ItemEntityPickupEvent.Post(p, new ItemEntity(l, p.getX(), p.getY(), p.getZ(), new ItemStack(Items.DIAMOND, 1)), new ItemStack(Items.DIAMOND, 2)));
    check(qp.state == State.READY, "Enough pickups make it READY");
    // the item was consumed before the turn-in: nothing is paid, the quest goes back, then it works with the items back
    check(!Quests.turnIn(p, qp) && qp.state == State.ACTIVE && qp.objectives.getFirst().progress == 0 && !qp.paid, "A turn-in without the item held is refused and the quest goes back to ACTIVE");
    p.getInventory().add(new ItemStack(Items.DIAMOND, 3));
    qp.objectives.getFirst().progress = 3;
    qp.ready(0);
    check(Quests.turnIn(p, qp) && qp.state == State.COMPLETED && Quests.count(p, "minecraft:diamond") == 0 && qp.paid, "The turn-in takes the relic and pays");
    // SABOTAGE
    var qs = active(test, p, "x", Objective.of(Kind.SABOTAGE).key("minecraft:fermented_spider_eye").goal(1).at(l.dimension().identifier().toString(), here.getX(), here.getY(), here.getZ(), 4));
    var eye = new ItemStack(Items.FERMENTED_SPIDER_EYE, 2);
    Quests.onUse(p, eye, here.offset(30, 0, 0));
    check(qs.state == State.ACTIVE && eye.getCount() == 2, "Using it too far from the place does nothing");
    Quests.onUse(p, eye, here.offset(1, 0, 1));
    check(qs.state == State.READY && eye.getCount() == 1, "Using it at the place counts and takes one");
    // TALK_TO and CHOOSE (dialogue effects)
    var npc = new UUID(42, 43);
    var qt = active(test, p, "x", Objective.of(Kind.TALK_TO).key("node_a").npc(npc).goal(1));
    Quests.talk(p, new UUID(1, 1), "node_a");
    Quests.talk(p, npc, "node_b");
    check(qt.state == State.ACTIVE, "Another NPC or another node does not count");
    Quests.talk(p, npc, "node_a");
    check(qt.state == State.READY, "Talking to the NPC at the node counts");
    var qch = active(test, p, "x", Objective.of(Kind.CHOOSE).key("fork").goal(1));
    check(Quests.decide(p, qch.id.toString(), "other", "o", Weight.MINOR) == Quests.Decided.RECORDED && qch.state == State.ACTIVE, "Another node is not the choice");
    check(Quests.decide(p, qch.id.toString(), "fork", "left", Weight.MAJOR) == Quests.Decided.RECORDED && qch.state == State.READY, "A decision at the node meets a CHOOSE objective");
    // DELIVER_ITEM: parts, wrong NPC, nothing in hand
    var qd = active(test, p, "x", Objective.of(Kind.DELIVER_ITEM).key("minecraft:iron_ingot").npc(npc).goal(5));
    check(Quests.deliver(p, new UUID(1, 1)) == 0 && Quests.deliver(p, npc) == 0, "Nothing is handed over by someone who holds nothing, or to the wrong NPC");
    p.getInventory().add(new ItemStack(Items.IRON_INGOT, 3));
    check(Quests.deliver(p, new UUID(1, 1)) == 0 && Quests.count(p, "minecraft:iron_ingot") == 3, "The wrong NPC takes nothing");
    check(Quests.deliver(p, npc) == 3 && qd.objectives.getFirst().progress == 3 && Quests.count(p, "minecraft:iron_ingot") == 0, "A delivery can come in parts");
    p.getInventory().add(new ItemStack(Items.IRON_INGOT, 4));
    check(Quests.deliver(p, npc) == 2 && qd.state == State.READY && Quests.count(p, "minecraft:iron_ingot") == 2, "Only what the objective still needs is taken");
    // PROTECT through the raid resolution
    var qr = active(test, p, "defence", Objective.of(Kind.PROTECT).key("2").goal(1));
    Quests.onRaid(s, p.getUUID(), 5, Raids.Outcome.REPELLED);
    check(qr.state == State.ACTIVE, "A raid of another faction does not count");
    Quests.onRaid(s, p.getUUID(), 2, Raids.Outcome.ABORTED);
    check(qr.state == State.ACTIVE, "An aborted raid is nobody's win");
    Quests.onRaid(s, p.getUUID(), 2, Raids.Outcome.REPELLED);
    check(qr.state == State.READY, "A repelled raid meets PROTECT");
    var qr2 = active(test, p, "defence", Objective.of(Kind.PROTECT).goal(1));
    Quests.onRaid(s, p.getUUID(), 4, Raids.Outcome.BREACHED);
    check(qr2.state == State.FAILED && qr2.why.equals("raid_breached") && qr2.byWorld, "A breached home fails the quest");
    // REACH_PLACE, SURVIVE, ESCORT, OBSERVE on the tick
    long now = Quests.clock(s);
    String dim = l.dimension().identifier().toString();
    var qa = active(test, p, "x", Objective.of(Kind.REACH_PLACE).at(dim, here.getX() + 100, here.getY(), here.getZ(), 6));
    Quests.tickPlayer(s, p, b, now, true);
    check(qa.state == State.ACTIVE, "Far from the place nothing happens");
    var qa2 = active(test, p, "x", Objective.of(Kind.REACH_PLACE).at(dim, here.getX(), here.getY(), here.getZ(), 6));
    Quests.tickPlayer(s, p, b, now, true);
    check(qa2.state == State.READY, "Entering the place meets REACH_PLACE");
    var qa3 = active(test, p, "x", Objective.of(Kind.REACH_PLACE).at("minecraft:the_nether", here.getX(), here.getY(), here.getZ(), 6));
    Quests.tickPlayer(s, p, b, now, true);
    check(qa3.state == State.ACTIVE, "A place in another dimension is not here");
    var qv = active(test, p, "funeral", Objective.of(Kind.SURVIVE).goal(3).at(dim, here.getX(), here.getY(), here.getZ(), 5));
    Quests.tickPlayer(s, p, b, now, false);
    Quests.tickPlayer(s, p, b, now, false);
    check(qv.objectives.getFirst().progress == 2, "A vigil counts the seconds spent in the place");
    p.setPos(here.getX() + 50, here.getY(), here.getZ());
    Quests.tickPlayer(s, p, b, now, false);
    check(qv.objectives.getFirst().progress == 0, "Leaving the place breaks the vigil");
    p.setPos(here.getX(), here.getY(), here.getZ());
    for (int i = 0; i < 3; i++) Quests.tickPlayer(s, p, b, now, false);
    check(qv.state == State.READY, "Three seconds in the place complete it");
    var qv2 = active(test, p, "funeral", Objective.of(Kind.SURVIVE).goal(30).at(dim, here.getX(), here.getY(), here.getZ(), 5));
    Quests.tickPlayer(s, p, b, now, false);
    Quests.onLogout(p);
    check(qv2.objectives.getFirst().progress == 0, "A logout breaks the vigil");
    // ESCORT
    var villager = EntityType.VILLAGER.spawn(l, here.offset(3, 0, 3), EntitySpawnReason.EVENT);
    var qe = active(test, p, "escort", Objective.of(Kind.ESCORT).npc(villager.getUUID()).at(dim, here.getX() + 40, here.getY(), here.getZ(), 6));
    Quests.tickPlayer(s, p, b, now, false);
    check(qe.state == State.ACTIVE, "The escorted NPC has not arrived");
    villager.setPos(here.getX() + 40, here.getY(), here.getZ());
    Quests.tickPlayer(s, p, b, now, false);
    check(qe.state == State.READY, "The escorted NPC arrived alive");
    var qe2 = active(test, p, "escort", Objective.of(Kind.ESCORT).npc(villager.getUUID()).at(dim, here.getX() + 90, here.getY(), here.getZ(), 6));
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(villager, l.damageSources().generic()));
    check(qe2.state == State.FAILED && qe2.why.equals("npc_dead") && qe2.byWorld, "An escort fails when the NPC dies (a real death event)");
    villager.discard();
    // OBSERVE: a Nemesis in sight, and a dwell in a place
    var nd = Nemesis.data(s);
    var rec = Nemesis.create(nd, 1, 2, now, nd.rnd());
    var body = EntityType.ZOMBIE.spawn(l, here.offset(4, 0, 0), EntitySpawnReason.EVENT);
    rec.entity = body.getUUID();
    var qo = active(test, p, "x", Objective.of(Kind.OBSERVE).key(rec.id.toString()).goal(2));
    int know = rec.knowledge(p.getUUID());
    for (int i = 0; i < 2; i++) Quests.tickPlayer(s, p, b, now, false);
    boolean sight = p.hasLineOfSight(body);
    check(!sight || qo.state == State.READY, "A Nemesis in sight is observed (line of sight " + sight + ")");
    check(!sight || rec.knowledge(p.getUUID()) > know, "Observing raises what the player knows of it");
    body.discard();
    var qo2 = active(test, p, "x", Objective.of(Kind.OBSERVE).goal(2).at(dim, here.getX(), here.getY(), here.getZ(), 8));
    for (int i = 0; i < 2; i++) Quests.tickPlayer(s, p, b, now, false);
    check(qo2.state == State.READY, "Dwelling in a place observes it");
    // player death: a vigil fails, the rest keep their progress
    var qk = active(test, p, "cull", Objective.of(Kind.KILL_MOB).key("minecraft:zombie").goal(5));
    qk.objectives.getFirst().progress = 2;
    var qsv = active(test, p, "funeral", Objective.of(Kind.SURVIVE).goal(30).at(dim, here.getX(), here.getY(), here.getZ(), 5));
    Quests.onPlayerDeath(p);
    check(qk.state == State.ACTIVE && qk.objectives.getFirst().progress == 2 && qsv.state == State.FAILED && qsv.why.equals("died") && !qsv.byWorld, "The player's death fails a vigil and keeps the other quests as they were");
    // the engine off: events change nothing
    var qx = active(test, p, "cull", Objective.of(Kind.KILL_MOB).key("minecraft:zombie").goal(1));
    Quests.enabledOverride = false;
    bus.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(zombie, p.damageSources().playerAttack(p)));
    Quests.enabledOverride = true;
    check(qx.state == State.ACTIVE, "With the engine off the hooks do nothing");
    // an auto turn-in: no giver
    var auto = new Quest();
    auto.template = "cull";
    auto.objectives.add(Objective.of(Kind.CRAFT).goal(1));
    auto.refreshStage();
    b.quests.add(auto);
    auto.accept(now);
    Quests.onCraft(p, new ItemStack(Items.STICK));
    check(auto.state == State.COMPLETED && auto.paid, "A quest nobody gave turns itself in");
    zombie.discard();
    skeleton.discard();
    other.getInventory().clearContent();
  }

  // ------------------------------------------------------------------ rewards

  static Quest done(GameTestHelper test, ServerPlayer p, String template, int xp) {
    var s = test.getLevel().getServer();
    var q = new Quest();
    q.template = template;
    q.state = State.COMPLETED;
    q.plan.xp = xp;
    book(test, p).quests.add(q);
    return q;
  }

  static void rewards(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    var b = book(test, p);
    long t = 100 * DAY;
    int level = Web.level(p);
    int cap = Quests.dailyCap(level);
    check(cap == Math.round(Web.need(level) * .2f) && cap > 0, "The daily cap is 20 percent of the level's need: " + cap);
    // full pay, once
    var q = done(test, p, "hunt", 100);
    q.plan.silver = 3;
    q.plan.esteem(0, 6).grudge(0, -4).item("minecraft:emerald", 2);
    q.plan.unlocks.add("page");
    var brain = WorldBrain.get(s);
    brain.setGrudge(p.getUUID(), "x", 0, 20, t);
    int xp0 = Noctis.get(p, "bxp");
    var paid = Quests.settle(s, p, b, q, t);
    check(paid != null && paid.xp() == 100 && Noctis.get(p, "bxp") == xp0 + 100 && !paid.repeat() && !paid.capped() && b.xpToday == 100, "Full pay: " + paid);
    check(Quests.count(p, QuestTemplates.SILVER) == 3 && Quests.count(p, "minecraft:emerald") == 2, "Silver and items reach the inventory");
    check(brain.esteem(p.getUUID(), 0) == 6 && brain.grudge(p.getUUID(), 0) == 16, "Esteem and grudge move through the brain");
    check(b.flags.contains("unlock:page") && b.lastDone.get("hunt") == t, "An unlock becomes a flag and the template is remembered");
    check(Quests.settle(s, p, b, q, t) == null && Noctis.get(p, "bxp") == xp0 + 100 && Quests.count(p, QuestTemplates.SILVER) == 3, "Paying twice pays nothing");
    check(!Quests.turnIn(p, q) && !Quests.complete(p, q), "A completed quest cannot be turned in again");
    // a repeat inside the week pays half; after the week it pays in full
    var q2 = done(test, p, "hunt", 100);
    paid = Quests.settle(s, p, b, q2, t + 3 * DAY);
    check(paid != null && paid.repeat() && paid.xp() == 50, "A repeat of a template inside a week pays half: " + paid);
    var q3 = done(test, p, "hunt", 100);
    paid = Quests.settle(s, p, b, q3, t + 3 * DAY + 8 * DAY);
    check(paid != null && !paid.repeat() && paid.xp() == 100, "After the week it pays in full again: " + paid);
    // the daily cap: another day, different templates
    long day2 = t + 30 * DAY;
    int per = Math.max(1, cap * 6 / 10);
    var a = done(test, p, "supply", per);
    var c = done(test, p, "cull", per);
    var d = done(test, p, "escort", per);
    var pa = Quests.settle(s, p, b, a, day2);
    var pc = Quests.settle(s, p, b, c, day2 + 100);
    var pd = Quests.settle(s, p, b, d, day2 + 200);
    check(pa.xp() == per && pc.xp() == cap - per && pc.capped() && pd.xp() == 0 && pd.capped() && b.xpToday == cap, "The third quest of the day is cut to what is left of the cap: " + pa.xp() + ", " + pc.xp() + ", " + pd.xp() + " of " + cap);
    var e = done(test, p, "funeral", per);
    check(Quests.settle(s, p, b, e, day2 + DAY).xp() == per, "The next day pays again");
    // a partial pays half, no items, no unlocks, half the silver
    var f = done(test, p, "relic", 80);
    f.partial = true;
    f.plan.silver = 4;
    f.plan.item("minecraft:emerald", 5);
    f.plan.unlocks.add("nope");
    int sil = Quests.count(p, QuestTemplates.SILVER), em = Quests.count(p, "minecraft:emerald");
    paid = Quests.settle(s, p, b, f, day2 + 5 * DAY);
    check(paid.xp() == 40 && Quests.count(p, QuestTemplates.SILVER) == sil + 2 && Quests.count(p, "minecraft:emerald") == em && !b.flags.contains("unlock:nope"), "A partial pays half and no items: " + paid);
    // a full inventory: the reward lands at the feet
    p.getInventory().clearContent();
    for (int i = 0; i < p.getInventory().getContainerSize(); i++) p.getInventory().setItem(i, new ItemStack(Items.COBBLESTONE, 64));
    var g = done(test, p, "amends", 0);
    g.plan.silver = 7;
    g.plan.item("minecraft:diamond", 3);
    for (var it : test.getLevel().getEntitiesOfClass(ItemEntity.class, p.getBoundingBox().inflate(4))) it.discard();
    Quests.settle(s, p, b, g, day2 + 9 * DAY);
    int onGround = 0;
    for (var it : test.getLevel().getEntitiesOfClass(ItemEntity.class, p.getBoundingBox().inflate(4))) {
      if (Quests.idOf(it.getItem()).equals(QuestTemplates.SILVER)) onGround += it.getItem().getCount();
      if (Quests.idOf(it.getItem()).equals("minecraft:diamond")) onGround += it.getItem().getCount() * 100;
    }
    check(onGround == 7 + 300, "With a full inventory the rewards drop at the feet, none lost: " + onGround);
    for (var it : test.getLevel().getEntitiesOfClass(ItemEntity.class, p.getBoundingBox().inflate(4))) it.discard();
    p.getInventory().clearContent();
    // a mortal gains no XP but is not blocked
    var m = player(test, 20, 0);
    var mb = book(test, m);
    var mq = done(test, m, "supply", 50);
    var mp = Quests.settle(s, m, mb, mq, t);
    check(mp != null && mp.xp() == 0 && mq.paid && mb.xpToday == 0, "A mortal has no Blood XP to gain");
    // the art: taught or given as a scroll
    Arts.Art art = null;
    for (var x : Arts.ALL) if (Lessons.teachable(x) && Lessons.foreign(p, x)) {
      art = x;
      break;
    }
    if (art != null) {
      Quests.teach(p, b, art.id());
      boolean scroll = false;
      if (Foundry.items.containsKey(Lessons.SCROLL)) for (int i = 0; i < p.getInventory().getContainerSize(); i++) if (Lessons.art(p.getInventory().getItem(i)) == art) scroll = true;
      check(Lessons.knows(p, art) || scroll, "An art is taught, or given as a scroll");
    }
    // the settlement's stores
    var town = RaidTest.town(test, 2, 300, 0);
    town.supplies = 10;
    var sq = done(test, p, "supply", 0);
    sq.settlement = town.id;
    sq.plan.boost = 12;
    Quests.settle(s, p, b, sq, day2 + 10 * DAY);
    check(town.supplies == 22, "A supply quest raises the stores of the settlement: " + town.supplies);
    // unpaid quests are claimed on the next tick (a world resolution while the player was away)
    var away = done(test, p, "bounty", 30);
    away.partial = true;
    away.byWorld = true;
    check(Quests.claim(s, p, b, day2 + 11 * DAY) == 1 && away.paid && Quests.claim(s, p, b, day2 + 11 * DAY) == 0, "A quest that completed while the player was away is paid once, when they return");
    p.getInventory().clearContent();
    QuestData.of(s).reset();
  }

  // ------------------------------------------------------------------ decisions

  static void decisions(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    var b = book(test, p);
    var q = active(test, p, "succession", Objective.of(Kind.CHOOSE).key("pick").goal(1));
    var q2 = active(test, p, "succession", Objective.of(Kind.CHOOSE).key("other").goal(1));
    String id = q.id.toString();
    check(Quests.decide(p, "00000000-0000-0000-0000-000000000000", "n", "o", Weight.MAJOR) == Quests.Decided.UNKNOWN, "A decision in a quest that does not exist is UNKNOWN");
    check(Quests.decide(p, id, "flavour", "a", Weight.MINOR) == Quests.Decided.RECORDED && q.choices.contains("flavour:a") && b.decisions.isEmpty(), "A minor decision lives in its quest only");
    check(Quests.decide(p, id, "flavour", "a", Weight.MINOR) == Quests.Decided.DUPLICATE && q.choices.size() == 1, "A minor decision is recorded once");
    check(Quests.decide(p, id, "ally", "elda", Weight.MAJOR) == Quests.Decided.RECORDED && b.decisions.size() == 1 && b.decisions.peekLast().quest.equals(id) && b.decisions.peekLast().weight == Weight.MAJOR, "A major decision goes into the log with its quest");
    check(Quests.decide(p, id, "ally", "marta", Weight.MAJOR) == Quests.Decided.DUPLICATE && b.decisions.size() == 1, "The same node of the same quest is decided once, whatever the option");
    check(Quests.decide(p, q2.id.toString(), "ally", "marta", Weight.MAJOR) == Quests.Decided.RECORDED && b.decisions.size() == 2, "Another quest may have its own decision at that node");
    check(Quests.decide(p, id, "fate", "spare", Weight.DEFINING) == Quests.Decided.RECORDED && b.decisions.peekLast().weight == Weight.DEFINING, "A defining decision is recorded");
    check(Quests.decide(p, q2.id.toString(), "fate", "kill", Weight.DEFINING) == Quests.Decided.DUPLICATE && Quests.decide(p, null, "fate", "kill", Weight.DEFINING) == Quests.Decided.DUPLICATE && b.decisions.size() == 3, "A defining decision cannot be run again, in any quest or outside one");
    check(Quests.needsConfirmation(Weight.DEFINING) && !Quests.needsConfirmation(Weight.MAJOR), "Only a defining decision asks for confirmation");
    check(Quests.decide(p, null, "free", "a", Weight.MAJOR) == Quests.Decided.RECORDED && Quests.decide(p, null, "free", "b", Weight.MAJOR) == Quests.Decided.DUPLICATE, "A decision outside a quest is recorded once too");
    check(Quests.decide(p, null, "free2", "b", Weight.MINOR) == Quests.Decided.RECORDED && b.decisions.size() == 4, "A minor decision outside a quest has nothing to record");
    Quests.enabledOverride = false;
    check(Quests.decide(p, null, "off", "b", Weight.MAJOR) == Quests.Decided.OFF, "Off, no decision is recorded");
    Quests.enabledOverride = true;
    // flags and effects only on a recorded decision
    int esteem0 = WorldBrain.get(s).esteem(p.getUUID(), 3);
    q.faction = 3;
    var fx = new Quests.Fx(0, List.of("backed_a"), List.of(), -1, 5, 0, List.of());
    Quests.decide(p, id, "fx1", "a", Weight.MAJOR, fx);
    check(b.flags.contains("backed_a") && WorldBrain.get(s).esteem(p.getUUID(), 3) == esteem0 + 5, "A recorded decision applies its flags and esteem (to the quest's faction)");
    Quests.decide(p, id, "fx1", "a", Weight.MAJOR, fx);
    check(WorldBrain.get(s).esteem(p.getUUID(), 3) == esteem0 + 5, "A repeat applies no effect");
    // the exclusive thread: backing one closes the others, with a line, as FAILED or withdrawn
    QuestData.of(s).reset();
    long clk = Quests.clock(s);
    var e1 = Quests.tryOffer(s, p, "supply", GIVER, Context.NONE.npc(new UUID(1, 9), "A").settlement(new UUID(2, 9), "A").toParams(), clk).quest();
    var e2 = Quests.tryOffer(s, p, "cull", GIVER, Context.NONE.toParams(), clk).quest();
    var e3 = Quests.tryOffer(s, p, "defence", GIVER, Context.NONE.npc(new UUID(1, 10), "B").toParams(), clk).quest();
    var e4 = Quests.tryOffer(s, p, "amends", GIVER, Context.NONE.npc(new UUID(1, 11), "C").toParams(), clk).quest();
    Quests.accept(p, e1);
    Quests.accept(p, e2);
    check(e1.state == State.ACTIVE && e2.state == State.ACTIVE, "Two quests are active before the thread is chosen");
    for (var e : List.of(e1, e2, e3, e4)) e.param("exclusive", "seat");
    Quests.accept(p, e3);
    check(e3.state == State.ACTIVE && e1.state == State.FAILED && e1.why.equals("closed") && e1.byWorld && e2.state == State.FAILED && e4.state == State.EXPIRED && e4.why.equals("closed") && e4.byWorld, "Accepting one closes the others of the thread: active ones fail with a reason, offers are withdrawn");
    QuestData.of(s).reset();
  }

  static void conscience(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    check(Quests.conscience(p) == 0, "A fresh conscience is even");
    Quests.decide(p, null, "free", "o", Weight.MINOR, new Quests.Fx(1, List.of("minor_flag"), List.of(), 0, 9, 0, List.of(new Quests.Fx.Spec(1, "t_none"))));
    check(Quests.conscience(p) == 0 && Quests.flag(p, "minor_flag") && book(test, p).ripples.isEmpty() && WorldBrain.get(s).esteem(p.getUUID(), 0) == 0, "A minor decision outside a quest is stored nowhere, so only its flags apply");
    for (int i = 0; i < 4; i++) Quests.decide(p, null, "c" + i, "o", Weight.MAJOR, new Quests.Fx(1, List.of(), List.of(), -1, 0, 0, List.of()));
    check(Quests.conscience(p) == 2, "Four steps toward ruthless stop at +2: " + Quests.conscience(p));
    check(Quests.decide(p, null, "m1", "o", Weight.MAJOR, new Quests.Fx(1, List.of(), List.of(), -1, 0, 0, List.of())) == Quests.Decided.RECORDED && Quests.conscience(p) == 2, "It does not go past the last step");
    Quests.decide(p, null, "m1", "o", Weight.MAJOR, new Quests.Fx(-2, List.of(), List.of(), -1, 0, 0, List.of()));
    check(Quests.conscience(p) == 2, "A repeated decision does not move it");
    check(Quests.extraHunger(p) == 1, "A ruthless vampire's blood drains faster");
    Noctis.put(p, "path", 2);
    check(Quests.extraHunger(p) == 0, "Only a vampire has the hunger");
    Noctis.put(p, "path", 1);
    for (int i = 0; i < 6; i++) Quests.decide(p, null, "k" + i, "o", Weight.MAJOR, new Quests.Fx(-1, List.of(), List.of(), -1, 0, 0, List.of()));
    check(Quests.conscience(p) == -2 && Quests.extraHunger(p) == 0, "Six steps toward mercy stop at -2, and the hunger is gone");
    // kills and quests do not move it
    var q = active(test, p, "cull", Objective.of(Kind.KILL_MOB).goal(1));
    var z = EntityType.ZOMBIE.create(test.getLevel(), EntitySpawnReason.TRIGGERED);
    NeoForge.EVENT_BUS.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(z, p.damageSources().playerAttack(p)));
    Quests.complete(p, q);
    check(Quests.conscience(p) == -2, "Kills and completions never move the conscience");
    var other = player(test, 20, 1);
    check(Quests.conscience(other) == 0, "The axis is the player's own");
    QuestData.of(s).reset();
  }

  // ------------------------------------------------------------------ ripples

  static final List<String> FIRED = new ArrayList<>();

  static void ripples(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    var b = book(test, p);
    FIRED.clear();
    QuestRipples.on("t_count", (srv, pl, bk, r, now) -> {
      FIRED.add(r.arg);
      return Quests.title(new Quest());
    });
    QuestRipples.on("t_boom", (srv, pl, bk, r, now) -> {
      FIRED.add("boom");
      throw new IllegalStateException("handler failed");
    });
    // ordering: three ripples inserted out of order fire by day
    Quests.scheduleRipple(b, 300, "t_count", "c", 0);
    Quests.scheduleRipple(b, 100, "t_count", "a", 0);
    Quests.scheduleRipple(b, 200, "t_count", "b", 0);
    Quests.scheduleRipple(b, 200, "t_count", "b2", 0);
    check(QuestRipples.fireDue(s, p, b, 50) == 0 && FIRED.isEmpty(), "Nothing fires before its day");
    check(QuestRipples.fireDue(s, p, b, 250) == 3 && FIRED.equals(List.of("a", "b", "b2")), "Ripples fire in the order of their days, ties in the order scheduled: " + FIRED);
    check(QuestRipples.fireDue(s, p, b, 250) == 0 && FIRED.size() == 3 && b.ripples.size() == 1, "A ripple fires exactly once");
    // survives a save, fires once on the reloaded book, and is gone from the next save
    var saved = QuestData.toTag(QuestData.of(s));
    var loaded = QuestData.fromTag(saved);
    var lb = loaded.get(p.getUUID());
    check(lb != null && lb.ripples.size() == 1 && lb.ripples.getFirst().id.equals("t_count") && lb.ripples.getFirst().when == 300 && lb.ripples.getFirst().arg.equals("c"), "A pending ripple survives a save and a load");
    check(QuestRipples.fireDue(s, p, lb, 400) == 1 && FIRED.equals(List.of("a", "b", "b2", "c")) && QuestData.fromTag(QuestData.toTag(loaded)).get(p.getUUID()).ripples.isEmpty(), "It fires once after the load and is gone from the next save");
    // a handler that throws still fired once; an unknown handler is dropped
    FIRED.clear();
    b.ripples.clear(); // the ripple of day 300 fired on the reloaded copy, not here
    Quests.scheduleRipple(b, 10, "t_boom", "", 0);
    Quests.scheduleRipple(b, 11, "no_such_handler", "", 0);
    check(QuestRipples.fireDue(s, p, b, 20) == 2 && FIRED.equals(List.of("boom")) && b.ripples.isEmpty() && QuestRipples.fireDue(s, p, b, 99) == 0, "A handler that throws, and one that does not exist, fire once and are gone");
    // through the API: days, and the decision link
    b.ripples.clear();
    long now = Quests.clock(s);
    check(Quests.ripple(p, 2, "t_count") && b.ripples.getFirst().when == now + 2 * DAY, "Quests.ripple schedules in days");
    Quests.decide(p, null, "rip", "o", Weight.MAJOR, new Quests.Fx(0, List.of(), List.of(), -1, 0, 0, List.of(new Quests.Fx.Spec(.5, "t_count"))));
    var link = b.ripples.getLast();
    check(link.decision == b.decisions.peekLast().seq && link.when == now + DAY / 2 && b.pending(b.decisions.peekLast()), "A decision's ripple is linked to it, so the log keeps it");
    // the tick fires due ripples, tells nothing for a player who is not asked, and the engine off holds them
    b.ripples.clear();
    Quests.scheduleRipple(b, now - 5, "t_count", "tick", 0);
    FIRED.clear();
    Quests.tickPlayer(s, p, b, now, false);
    check(FIRED.equals(List.of("tick")) && b.ripples.isEmpty(), "The quest tick fires what is due");
    QuestData.of(s).reset();
  }

  static void handlers(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    var b = book(test, p);
    var nd = Nemesis.data(s);
    var brain = WorldBrain.get(s);
    long game = Quests.clock(s);
    long now = Nemesis.clock(nd, game);
    // spared: favour, silver, a favour owed, lower grudge
    var n = Nemesis.create(nd, 1, 3, now, nd.rnd());
    Nemesis.remember(n, NemesisData.Mem.SPARED, p.getUUID(), now, 0);
    brain.setGrudge(p.getUUID(), "x", 1, 30, game);
    var d1 = new QuestData.Decision();
    d1.seq = ++b.seq;
    d1.node = "spare";
    b.decisions.add(d1);
    var r1 = new QuestData.Ripple(game, "nemesis_returns", "", d1.seq);
    int esteem = brain.esteem(p.getUUID(), 1);
    var line = QuestRipples.HANDLERS.get("nemesis_returns").fire(s, p, b, r1, game);
    check(line != null && d1.outcome.equals("favour") && n.memory.peekLast().kind == NemesisData.Mem.FAVOUR && brain.esteem(p.getUUID(), 1) == esteem + 6 && brain.grudge(p.getUUID(), 1) == 24 && Quests.count(p, QuestTemplates.SILVER) == 5, "A spared Nemesis comes back with a favour: " + (line == null ? "no line" : line.getString()));
    check(NemesisData.Mem.values().length == 17 && Nemesis.tilt(n) == 15, "The favour tilts its duels");
    // humiliated later than spared: a knife
    p.getInventory().clearContent();
    Nemesis.remember(n, NemesisData.Mem.HUMILIATED, p.getUUID(), now + 10, 0);
    var d2 = new QuestData.Decision();
    d2.seq = ++b.seq;
    b.decisions.add(d2);
    int xp = n.xp, bounty = n.bounty, grudge = brain.grudge(p.getUUID(), 1);
    line = QuestRipples.HANDLERS.get("nemesis_returns").fire(s, p, b, new QuestData.Ripple(game, "nemesis_returns", "", d2.seq), game);
    check(line != null && d2.outcome.equals("knife") && n.xp > xp && n.bounty > bounty && brain.grudge(p.getUUID(), 1) == grudge + 8 && Quests.count(p, QuestTemplates.SILVER) == 0, "A humiliated Nemesis comes back with a knife: bounty up, grudge up, no silver");
    // nobody to come back
    var other = player(test, 20, 1);
    var ob = book(test, other);
    var d3 = new QuestData.Decision();
    d3.seq = ++ob.seq;
    ob.decisions.add(d3);
    line = QuestRipples.HANDLERS.get("nemesis_returns").fire(s, other, ob, new QuestData.Ripple(game, "nemesis_returns", "", d3.seq), game);
    check(line != null && d3.outcome.equals("none"), "With no one to come back the ripple says so");
    // succession: the backed candidate is promoted when its seat is free
    Nemesis.ensureSeeded(nd, 2, now);
    NemesisData.Rec seat = null, cand = null, rival = null;
    for (var x : nd.fac[2]) if (x.rank == 3 && x.state.seated() && seat == null) seat = x;
    for (var x : nd.fac[2]) if (x.rank == 2 && x.state.seated()) {
      if (cand == null) cand = x;
      else if (rival == null) rival = x;
    }
    Nemesis.kill(nd, seat, now, 4, "");
    var sq = active(test, p, "succession", Objective.of(Kind.CHOOSE).key("succession_pick"));
    sq.param("target", cand.id.toString());
    sq.param("rival", rival.id.toString());
    b.flags.add("backed_marta");
    var d4 = new QuestData.Decision();
    d4.seq = ++b.seq;
    b.decisions.add(d4);
    line = QuestRipples.HANDLERS.get("succession_resolves").fire(s, p, b, new QuestData.Ripple(game, "succession_resolves", sq.id.toString(), d4.seq), game);
    check(line != null && d4.outcome.equals("promoted") && rival.rank == 3 && cand.rank == 2 && nd.seated(2, 3) == Nemesis.SEATS[3], "The candidate the player backed is promoted into the free seat");
    b.flags.clear();
    var d5 = new QuestData.Decision();
    d5.seq = ++b.seq;
    b.decisions.add(d5);
    line = QuestRipples.HANDLERS.get("succession_resolves").fire(s, p, b, new QuestData.Ripple(game, "succession_resolves", sq.id.toString(), d5.seq), game);
    check(line != null && d5.outcome.equals("none") && cand.rank == 2, "Backing nobody promotes nobody");
    b.flags.add("backed_elda");
    var d6 = new QuestData.Decision();
    d6.seq = ++b.seq;
    b.decisions.add(d6);
    line = QuestRipples.HANDLERS.get("succession_resolves").fire(s, p, b, new QuestData.Ripple(game, "succession_resolves", sq.id.toString(), d6.seq), game);
    check(line != null && d6.outcome.equals("taken") && cand.rank == 2, "A seat that was filled meanwhile is told, not forced");
    // the witness talks: a rumour and a hunter grudge
    int rumours = brain.rumours.size();
    var d7 = new QuestData.Decision();
    d7.seq = ++b.seq;
    b.decisions.add(d7);
    int g = brain.grudge(p.getUUID(), 2);
    line = QuestRipples.HANDLERS.get("witness_talks").fire(s, p, b, new QuestData.Ripple(game, "witness_talks", "", d7.seq), game);
    boolean raised = false;
    for (int f = 0; f < WorldBrain.F; f++) if (WorldBrain.bloc(f) == 2 && brain.grudge(p.getUUID(), f) > 0) raised = true;
    check(line != null && d7.outcome.equals("hunters_alerted") && brain.rumours.size() == rumours + 1 && raised, "A talking witness raises a rumour and the hunters' grudge");
    var d8 = new QuestData.Decision();
    d8.seq = ++b.seq;
    b.decisions.add(d8);
    line = QuestRipples.HANDLERS.get("young_remember").fire(s, p, b, new QuestData.Ripple(game, "young_remember", "", d8.seq), game);
    check(line != null && d8.outcome.equals("rumour") && brain.rumours.size() == rumours + 2, "The young remember: a rumour");
    p.getInventory().clearContent();
    QuestData.of(s).reset();
  }

  // ------------------------------------------------------------------ the world resolves quests

  static void world(GameTestHelper test) {
    var s = test.getLevel().getServer();
    var l = test.getLevel();
    QuestData.of(s).reset();
    var p1 = player(test, 20, 1);
    var p2 = player(test, 20, 1);
    var nd = Nemesis.data(s);
    long game = Quests.clock(s);
    long now = Nemesis.clock(nd, game);
    var target = Nemesis.create(nd, 0, 3, now, nd.rnd());
    String id = target.id.toString();
    var a1 = active(test, p1, "hunt", Objective.of(Kind.KILL_NEMESIS).key(id).goal(1));
    a1.plan.xp = 100;
    a1.plan.silver = 4;
    var a2 = active(test, p2, "hunt", Objective.of(Kind.KILL_NEMESIS).key(id).goal(1));
    a2.plan.xp = 100;
    a2.plan.silver = 4;
    var off = new Quest();
    off.template = "bounty";
    off.offeredAt = game;
    off.objectives.add(Objective.of(Kind.KILL_NEMESIS).key(id));
    book(test, p1).quests.add(off);
    int bxp1 = Noctis.get(p1, "bxp"), bxp2 = Noctis.get(p2, "bxp");
    // p1 kills it: p1's quest is READY (turn-in pays), p2's completes as a partial and pays half at once; the offer is withdrawn
    Nemesis.kill(nd, target, now, 1, p1.getPlainTextName());
    check(Quests.DEAD.size() >= 1, "The Nemesis engine queued the death for the quests");
    Quests.onNemesisDead(s, target.id, p1.getUUID(), game);
    Quests.DEAD.clear();
    check(a1.state == State.READY && !a1.partial && !a1.paid && Noctis.get(p1, "bxp") == bxp1, "The player who killed the target has a READY quest, nothing paid before the turn-in");
    check(a2.state == State.COMPLETED && a2.partial && a2.byWorld && a2.paid && a2.why.equals("target_dead") && Noctis.get(p2, "bxp") == bxp2 + 50, "A quest whose target died to someone else completes as a partial and pays half: " + (Noctis.get(p2, "bxp") - bxp2));
    check(off.state == State.EXPIRED && off.why.equals("target_dead") && off.byWorld, "An offer for a dead target is withdrawn");
    Quests.onNemesisDead(s, target.id, p1.getUUID(), game);
    check(a2.state == State.COMPLETED && Noctis.get(p2, "bxp") == bxp2 + 50 && a1.state == State.READY, "A second death event changes nothing");
    check(Quests.turnIn(p1, a1) && a1.state == State.COMPLETED && !a1.partial && Noctis.get(p1, "bxp") == bxp1 + 100, "The turn-in pays in full");
    check(!Quests.turnIn(p1, a1) && Noctis.get(p1, "bxp") == bxp1 + 100, "And once");
    // the queued path: a Nemesis that dies in a raid (no player) closes an active hunt with a partial
    var t2 = Nemesis.create(nd, 0, 3, now, nd.rnd());
    var a3 = active(test, p1, "hunt", Objective.of(Kind.KILL_NEMESIS).key(t2.id.toString()).goal(1));
    a3.plan.xp = 60;
    Nemesis.kill(nd, t2, now, 2, "");
    Quests.drain(s);
    check(a3.state == State.COMPLETED && a3.partial && a3.paid, "The Nemesis engine's death hook reaches the quests through the queue");
    // a target mentioned by a quest that is not a hunt: the quest fails
    var t3 = Nemesis.create(nd, 0, 3, now, nd.rnd());
    var a4 = active(test, p1, "rivalry", Objective.of(Kind.CRAFT).goal(1));
    a4.param("target", t3.id.toString());
    Quests.onNemesisDead(s, t3.id, null, game);
    check(a4.state == State.FAILED && a4.why.equals("target_dead") && a4.byWorld, "A quest that concerns the dead fails with a reason");
    // the giver dies: an offer is withdrawn, an active quest fails, a ready quest is paid as partial. A real death event for a villager.
    var villager = EntityType.VILLAGER.spawn(l, NpcBrainTest.at(test, 3, 3), EntitySpawnReason.EVENT);
    var vid = villager.getUUID();
    var gOff = new Quest();
    gOff.template = "supply";
    gOff.giver = vid;
    gOff.offeredAt = game;
    gOff.objectives.add(Objective.of(Kind.CRAFT));
    book(test, p1).quests.add(gOff);
    var gAct = active(test, p1, "supply", Objective.of(Kind.CRAFT).goal(4));
    gAct.giver = vid;
    var gReady = active(test, p1, "supply", Objective.of(Kind.CRAFT).goal(1));
    gReady.giver = vid;
    gReady.plan.xp = 80;
    gReady.bump(gReady.objectives.getFirst(), 1);
    gReady.ready(game);
    var other = active(test, p1, "supply", Objective.of(Kind.CRAFT).goal(4));
    int bx = Noctis.get(p1, "bxp");
    NeoForge.EVENT_BUS.post(new net.neoforged.neoforge.event.entity.living.LivingDeathEvent(villager, l.damageSources().generic()));
    check(gOff.state == State.EXPIRED && gOff.why.equals("giver_dead") && gAct.state == State.FAILED && gAct.why.equals("giver_dead") && gReady.state == State.COMPLETED && gReady.partial && gReady.paid && Noctis.get(p1, "bxp") == bx + 40 && other.state == State.ACTIVE, "A giver who dies closes its offers, fails its active quests and pays the ready ones at half (a real death event)");
    villager.discard();
    // a replaced giver: quests name the new body
    var old = new UUID(70, 71);
    var fresh = new UUID(72, 73);
    var rq = active(test, p1, "supply", Objective.of(Kind.DELIVER_ITEM).key("minecraft:iron_ingot").npc(old).goal(2));
    rq.giver = old;
    check(Quests.onNpcReplaced(s, old, fresh) >= 1 && rq.giver.equals(fresh) && rq.objectives.getFirst().npc.equals(fresh.toString()), "A replaced giver is renamed in its quests");
    Quests.onNpcDead(s, old, game);
    check(rq.state == State.ACTIVE, "The old body's death no longer matters");
    Quests.onNpcDead(s, fresh, game);
    check(rq.state == State.FAILED, "The new body's death does");
    // an NPC an objective depends on dies
    var dq = active(test, p1, "amends", Objective.of(Kind.TALK_TO).npc(new UUID(80, 81)));
    dq.giver = new UUID(82, 83);
    Quests.onNpcDead(s, new UUID(80, 81), game);
    check(dq.state == State.FAILED && dq.why.equals("npc_dead"), "A quest that needs a talk with the dead fails");
    // a settlement falls: by the call, and by the tick that looks at the brain
    var town = RaidTest.town(test, 0, 300, 0);
    var sOff = new Quest();
    sOff.template = "defence";
    sOff.settlement = town.id;
    sOff.offeredAt = game;
    sOff.objectives.add(Objective.of(Kind.PROTECT));
    book(test, p1).quests.add(sOff);
    var sAct = active(test, p1, "defence", Objective.of(Kind.PROTECT));
    sAct.settlement = town.id;
    var sOk = active(test, p1, "defence", Objective.of(Kind.PROTECT));
    sOk.settlement = new UUID(90, 91);
    Quests.tickPlayer(s, p1, book(test, p1), game, true);
    check(sAct.state == State.ACTIVE, "A standing settlement changes nothing");
    town.state = WorldBrain.SState.FALLEN.ordinal();
    Quests.tickPlayer(s, p1, book(test, p1), game, false);
    check(sAct.state == State.ACTIVE, "The settlements are looked at every fifth second only");
    Quests.tickPlayer(s, p1, book(test, p1), game, true);
    check(sAct.state == State.FAILED && sAct.why.equals("fallen") && sOff.state == State.EXPIRED && sOff.why.equals("fallen") && sOk.state == State.ACTIVE, "A fallen settlement fails its quests and withdraws its offers");
    // deadlines in the tick: expired with a reaction
    var dl = active(test, p1, "hunt", Objective.of(Kind.CRAFT).goal(9));
    dl.faction = 4;
    int e0 = WorldBrain.get(s).esteem(p1.getUUID(), 4);
    dl.tier = 3;
    Quests.tickPlayer(s, p1, book(test, p1), dl.deadline + 1, false);
    check(dl.state == State.EXPIRED && dl.why.equals("deadline") && WorldBrain.get(s).esteem(p1.getUUID(), 4) == e0 - 3, "A deadline expires the quest and the faction thinks less of you");
    // an offer that nobody takes lapses in the tick
    var lo = new Quest();
    lo.template = "supply";
    lo.offeredAt = game;
    lo.objectives.add(Objective.of(Kind.CRAFT));
    book(test, p1).quests.add(lo);
    Quests.tickPlayer(s, p1, book(test, p1), game + 4 * DAY, false);
    check(lo.state == State.EXPIRED && lo.why.equals("lapsed"), "An offer lapses in the tick");
    // two players, same template: their quests are theirs
    QuestData.of(s).reset();
    var ctx = Context.NONE.npc(new UUID(5, 5), "N");
    var qa = Quests.tryOffer(s, p1, "supply", GIVER, ctx.toParams(), game).quest();
    var qb = Quests.tryOffer(s, p2, "supply", GIVER, ctx.toParams(), game).quest();
    Quests.accept(p1, qa);
    Quests.accept(p2, qb);
    check(qa != null && qb != null && qa != qb && qa.id != qb.id && qa.state == State.ACTIVE && qb.state == State.ACTIVE, "Two players may hold the same template with the same giver");
    p1.getInventory().add(new ItemStack(Quests.itemOf(QuestTemplates.SILVER), 40));
    Quests.deliver(p1, ctx.npc());
    check(qa.state == State.READY && qb.state == State.ACTIVE && qb.objectives.getFirst().progress == 0, "Delivering takes only the deliverer's quest forward");
    p1.getInventory().clearContent();
    QuestData.of(s).reset();
  }

  // ------------------------------------------------------------------ save and reload

  static Book fullBook() {
    var b = new Book();
    b.id = new UUID(3, 4);
    b.name = "Aldric";
    for (var st : State.values()) {
      var q = mk(Kind.FETCH_ITEM, 3);
      q.state = st;
      q.template = "relic";
      q.giver = new UUID(1, st.ordinal());
      q.settlement = new UUID(2, st.ordinal());
      q.faction = st.ordinal();
      q.param("k" + st.ordinal(), "v");
      q.plan.xp = 10 * st.ordinal();
      q.plan.esteem(1, 2).grudge(2, -3).item("minecraft:emerald", 4);
      q.choices.add("n:o");
      q.flags.add("f" + st.ordinal());
      q.paid = st == State.COMPLETED;
      q.resolvedAt = st.ordinal();
      if (st == State.ACTIVE) q.deadline = 5000;
      b.quests.add(q);
    }
    var d = new QuestData.Decision();
    d.seq = 7;
    d.time = 1234;
    d.quest = b.quests.getFirst().id.toString();
    d.node = "n";
    d.option = "o";
    d.outcome = "favour";
    d.weight = Weight.DEFINING;
    b.decisions.add(d);
    b.seq = 9;
    b.ripples.add(new QuestData.Ripple(500, "nemesis_returns", "arg", 7));
    b.ripples.add(new QuestData.Ripple(100, "witness_talks", "", 0));
    b.flags.add("backed_elda");
    b.flags.add("unlock:x");
    b.conscience = -1;
    b.xpDay = 99;
    b.xpToday = 77;
    b.touch = 4242;
    b.lastDone.put("hunt", 5L);
    b.lastDone.put("supply", 6L);
    b.cool.put("hunt", 99L);
    return b;
  }

  static void persistence() {
    var data = new QuestData();
    var b = fullBook();
    data.books.put(b.id, b);
    var a = QuestData.toTag(data);
    var back = QuestData.fromTag(a);
    var c = QuestData.toTag(back);
    check(a.equals(c), "NBT to object to NBT is equal");
    var bb = back.get(b.id);
    check(bb != null && bb.name.equals("Aldric") && bb.quests.size() == 7 && bb.decisions.size() == 1 && bb.ripples.size() == 2 && bb.flags.equals(b.flags) && bb.conscience == -1 && bb.xpDay == 99 && bb.xpToday == 77 && bb.seq == 9 && bb.touch == 4242 && bb.lastDone.equals(b.lastDone) && bb.cool.equals(b.cool), "Every field of a book survives");
    var d = bb.decisions.peekFirst();
    check(d.seq == 7 && d.time == 1234 && d.node.equals("n") && d.option.equals("o") && d.outcome.equals("favour") && d.weight == Weight.DEFINING && d.quest.equals(b.decisions.peekFirst().quest), "A decision survives field by field");
    for (var st : State.values()) {
      var q = bb.quests.get(st.ordinal());
      var o = b.quests.get(st.ordinal());
      check(q.state == st && q.id.equals(o.id) && q.giver.equals(o.giver) && q.settlement.equals(o.settlement) && q.faction == o.faction && q.params.equals(o.params) && q.plan.xp == o.plan.xp && q.choices.equals(o.choices) && q.flags.equals(o.flags) && q.paid == o.paid && q.resolvedAt == o.resolvedAt && q.deadline == o.deadline, "A " + st + " quest survives field by field");
    }
    var enc = QuestData.CODEC.encodeStart(NbtOps.INSTANCE, data).getOrThrow();
    var dec = QuestData.CODEC.parse(NbtOps.INSTANCE, enc).getOrThrow();
    check(enc.equals(QuestData.toTag(dec)), "The codec round trip is equal");
    try {
      var out = new java.io.ByteArrayOutputStream();
      NbtIo.writeCompressed((CompoundTag) enc, out);
      var in = NbtIo.readCompressed(new java.io.ByteArrayInputStream(out.toByteArray()), net.minecraft.nbt.NbtAccounter.unlimitedHeap());
      check(QuestData.toTag(QuestData.fromTag(in)).equals(a), "A compressed file round trip is equal (" + out.size() + " bytes)");
    } catch (java.io.IOException e) {
      check(false, "Compressed write failed " + e);
    }
    // damaged and wild data never throws
    check(QuestData.fromTag(new CompoundTag()).books.isEmpty(), "An empty tag is a fresh world book");
    var wrong = a.copy();
    wrong.putInt("version", 99);
    check(QuestData.fromTag(wrong).books.isEmpty(), "An unknown version is a fresh book");
    var damaged = a.copy();
    var books = damaged.getListOrEmpty("books");
    var junk = new CompoundTag();
    junk.putString("id", "not-a-uuid");
    junk.putInt("conscience", 77);
    junk.putLongArray("x", new long[] {5, Long.MAX_VALUE, -9});
    var jq = new net.minecraft.nbt.ListTag();
    jq.add(new CompoundTag());
    jq.add(net.minecraft.nbt.StringTag.valueOf("x"));
    junk.put("quests", jq);
    books.add(junk);
    books.add(new CompoundTag());
    damaged.put("books", books);
    var survived = QuestData.fromTag(damaged);
    check(survived.books.size() >= 1 && survived.books.values().stream().allMatch(x -> x.conscience >= -2 && x.conscience <= 2 && x.xpToday >= 0 && x.quests.size() <= 70), "A damaged book is read with defaults and clamped, not thrown");
    // caps hold on load
    var flood = new Book();
    for (int i = 0; i < 40; i++) {
      var q = mk(Kind.CRAFT, 1);
      q.state = i % 3 == 0 ? State.ACTIVE : i % 3 == 1 ? State.OFFERED : State.COMPLETED;
      flood.quests.add(q);
    }
    for (int i = 0; i < 300; i++) flood.decisions.add(new QuestData.Decision());
    for (int i = 0; i < 100; i++) flood.ripples.add(new QuestData.Ripple(i, "x", "", 0));
    for (int i = 0; i < QuestData.FLAGS + 200; i++) flood.flags.add("f" + i);
    var fd = new QuestData();
    fd.books.put(flood.id, flood);
    var fl = QuestData.fromTag(QuestData.toTag(fd)).get(flood.id);
    check(fl.live() <= 5 && fl.count(State.OFFERED) <= 12 && fl.finished() <= 50 && fl.decisions.size() <= 200 && fl.ripples.size() <= 64 && fl.flags.size() <= QuestData.FLAGS, "The caps hold on load too: " + fl.live() + "/" + fl.count(State.OFFERED) + "/" + fl.finished() + "/" + fl.decisions.size() + "/" + fl.ripples.size() + "/" + fl.flags.size());
    // a book is found by id, prefix and template
    var f = fullBook();
    var q0 = f.quests.get(1);
    check(f.find(q0.id.toString()) == q0 && f.find(q0.id.toString().substring(0, 12)) == q0 && f.find("nonsense") == null && f.find("") == null, "A quest is found by id or by the start of one");
    // 2048 books: the one with nothing to keep goes first
    var many = new QuestData();
    for (int i = 0; i < QuestData.BOOKS; i++) many.book(new UUID(0, i), "", i).conscience = i == 5 ? 1 : 0;
    many.book(new UUID(1, 1), "new", 99999);
    check(many.books.size() == QuestData.BOOKS && many.get(new UUID(0, 5)) != null && many.get(new UUID(1, 1)) != null, "At 2048 books a quiet one is forgotten, one with a conscience is kept");
  }

  // ------------------------------------------------------------------ commands

  static void commands(GameTestHelper test) {
    try {
      commandsRun(test);
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
      check(false, "A command failed to parse: " + e.getMessage());
    }
  }

  static void commandsRun(GameTestHelper test) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
    RaidTest.fresh(test);
    var l = test.getLevel();
    var s = l.getServer();
    QuestData.of(s).reset();
    var p = player(test, 30, 1);
    var disp = s.getCommands().getDispatcher();
    var out = new WorldBrainTest.Capture();
    var admin = new net.minecraft.commands.CommandSourceStack(out, p.position(), Vec2.ZERO, l, LevelBasedPermissionSet.GAMEMASTER, "Test", net.minecraft.network.chat.Component.literal("Test"), s, p);
    var plain = new net.minecraft.commands.CommandSourceStack(out, p.position(), Vec2.ZERO, l, LevelBasedPermissionSet.ALL, "Test", net.minecraft.network.chat.Component.literal("Test"), s, p);
    check(disp.execute("noctis quest list", plain) == 0 && out.text().contains("No quests"), "list on an empty book: " + out.text().replace('\n', '|'));
    out.lines.clear();
    check(disp.execute("noctis quest tier", plain) == 1 && out.text().contains("Tier"), "tier is for everyone: " + out.text().replace('\n', '|'));
    out.lines.clear();
    int offered = 0;
    for (var id : QuestTemplates.ids()) {
      try {
        offered += disp.execute("noctis quest offer " + id, admin);
      } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
        check(false, "offer " + id + " failed to run: " + e.getMessage());
      }
    }
    check(offered == 12, "An operator can offer each of the twelve families to a vampire: " + offered + " " + out.text().replace('\n', '|'));
    var b = Quests.book(s, p);
    check(b.count(State.OFFERED) == 12, "Twelve offers are in the book");
    out.lines.clear();
    check(disp.execute("noctis quest list", plain) == 1 && out.lines.size() >= 13 && out.text().contains("Offered"), "list shows the offers: " + out.lines.size() + " lines");
    out.lines.clear();
    boolean refused = false;
    try {
      disp.execute("noctis quest offer hunt", plain);
    } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
      refused = true;
    }
    check(refused, "A plain player may not offer");
    for (var sub : new String[] {"accept x", "complete x", "fail x", "decisions", "ripples", "reset"}) {
      boolean r = false;
      try {
        disp.execute("noctis quest " + sub, plain);
      } catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) {
        r = true;
      }
      check(r, "A plain player may not run: " + sub);
    }
    check(disp.execute("noctis quest offer nonsense", admin) == 0, "An unknown template is a message, not a crash");
    var first = b.quests.getFirst();
    String sid = first.id.toString().substring(0, 12);
    check(disp.execute("noctis quest accept " + sid, admin) == 1 && first.state == State.ACTIVE, "accept by id prefix");
    check(disp.execute("noctis quest accept " + sid, admin) == 0, "accept twice is refused");
    check(disp.execute("noctis quest complete " + sid, admin) == 1 && first.state == State.COMPLETED && first.paid, "complete pays");
    check(disp.execute("noctis quest complete " + sid, admin) == 0 && disp.execute("noctis quest fail " + sid, admin) == 0, "complete and fail on a completed quest are refused");
    var second = b.quests.get(1);
    String sid2 = second.id.toString().substring(0, 12);
    disp.execute("noctis quest accept " + sid2, admin);
    check(disp.execute("noctis quest abandon " + sid2, plain) == 1 && second.state == State.ABANDONED, "A plain player may abandon");
    var third = b.quests.get(2);
    String sid3 = third.id.toString().substring(0, 12);
    disp.execute("noctis quest accept " + sid3, admin);
    check(disp.execute("noctis quest fail " + sid3, admin) == 1 && third.state == State.FAILED, "fail");
    check(disp.execute("noctis quest accept zzzz", admin) == 0, "An unknown id is a message");
    Quests.decide(p, null, "n", "o", Weight.MAJOR);
    Quests.ripple(p, 2, "t_none");
    out.lines.clear();
    check(disp.execute("noctis quest decisions", admin) == 1 && out.text().contains("Decisions") && disp.execute("noctis quest ripples", admin) == 1 && out.text().contains("t_none"), "decisions and ripples list: " + out.text().replace('\n', '|'));
    check(disp.execute("noctis quest reset", admin) == 1 && Quests.peek(p) == null, "reset empties the book");
    out.lines.clear();
    check(disp.execute("noctis quest list", plain) == 0, "list on a reset book");
    // /noctis nemesis is untouched by the shared literal
    check(disp.execute("noctis nemesis list", admin) == 1, "The nemesis command still works beside the quest command");
    Nemesis.data(s).reset();
  }

  // ------------------------------------------------------------------ cost

  static void budget(GameTestHelper test) {
    var s = test.getLevel().getServer();
    var l = test.getLevel();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    var b = book(test, p);
    String dim = l.dimension().identifier().toString();
    var here = p.blockPosition();
    var nd = Nemesis.data(s);
    var rec = Nemesis.create(nd, 1, 2, Quests.clock(s), nd.rnd());
    active(test, p, "relic", Objective.of(Kind.REACH_PLACE).at(dim, here.getX() + 500, here.getY(), here.getZ(), 6));
    active(test, p, "funeral", Objective.of(Kind.SURVIVE).goal(1_000_000).at(dim, here.getX() + 500, here.getY(), here.getZ(), 6));
    active(test, p, "escort", Objective.of(Kind.ESCORT).npc(new UUID(9, 9)).at(dim, here.getX() + 500, here.getY(), here.getZ(), 6));
    active(test, p, "hunt", Objective.of(Kind.OBSERVE).key(rec.id.toString()).goal(1_000_000));
    var cull = active(test, p, "cull", Objective.of(Kind.KILL_MOB).key("minecraft:zombie").goal(1000));
    cull.settlement = new UUID(55, 55);
    Quests.scheduleRipple(b, Long.MAX_VALUE, "t_none", "", 0);
    long now = Quests.clock(s);
    for (int i = 0; i < 300; i++) Quests.tickPlayer(s, p, b, now, i % 5 == 0);
    int n = 4000;
    long t0 = System.nanoTime();
    for (int i = 0; i < n; i++) Quests.tickPlayer(s, p, b, now + i, i % 5 == 0);
    double ms = (System.nanoTime() - t0) / 1e6 / n;
    LOG.info("[QuestTest] {} ticks of one player with 5 active quests: {} ms per tick", n, String.format("%.5f", ms));
    check(b.live() == 5 && ms < .1, "The throttled tick costs " + ms + " ms with 5 active quests (budget 0.1)");
    // the hook on every death: a hundred other players with five quests each, on the server's own book
    var data = QuestData.of(s);
    for (int i = 0; i < 100; i++) {
      var bk = data.book(new UUID(7, i), "", 0);
      for (int k = 0; k < 5; k++) {
        var q = mk(Kind.KILL_MOB, 5);
        q.giver = new UUID(8, k);
        q.accept(0);
        bk.quests.add(q);
      }
    }
    long t2 = System.nanoTime();
    for (int i = 0; i < 2000; i++) Quests.onNpcDead(s, new UUID(i, i), now);
    double hook = (System.nanoTime() - t2) / 1e6 / 2000;
    LOG.info("[QuestTest] death hook over 101 books with 500 quests: {} ms", String.format("%.5f", hook));
    check(hook < .1, "The death hook over 101 books costs " + hook + " ms (budget 0.1)");
    p.getInventory().clearContent();
    QuestData.of(s).reset();
  }
}
