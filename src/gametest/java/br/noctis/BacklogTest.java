package br.noctis;

import br.noctis.Quest.Kind;
import br.noctis.Quest.State;
import br.noctis.QuestTemplates.Context;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/**
 * The five quest families that act in the world, the scenes that open by themselves (bosses, the Limiar, an Elder's audience), the
 * music hysteresis and the reach of the two Gehena bone features. Server side only: no screen and no sound is checked here.
 */
final class BacklogTest {
  private BacklogTest() {}

  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final List<Entity> BODIES = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[BacklogTest] FAILED: {}", message);
    }
  }

  static void run(GameTestHelper test) {
    checks = 0;
    FAILED.clear();
    var s = test.getLevel().getServer();
    var difficulty = s.getWorldData().getDifficulty();
    try {
      Quests.enabledOverride = true;
      Nemesis.enabledOverride = true;
      Nemesis.speedOverride = 1.0;
      SceneTalk.reachableOverride = true;
      QuestFamilies.darkOverride = true;
      s.setDifficulty(Difficulty.NORMAL, true);
      RaidTest.fresh(test);
      QuestData.of(s).reset();
      music();
      bones();
      escort(test);
      defence(test);
      masquerade(test);
      rivalry(test);
      succession(test);
      bosses(test);
      limiar(test);
      audience(test);
    } catch (RuntimeException e) {
      check(false, "The backlog test threw " + e);
      LOG.error("[BacklogTest] exception", e);
    } finally {
      for (var e : BODIES) e.discard();
      BODIES.clear();
      SceneTalk.SESSIONS.clear();
      SceneTalk.HELD.clear();
      SceneTalk.reachableOverride = null;
      QuestFamilies.darkOverride = null;
      s.setDifficulty(difficulty, true);
      Dialogue.SESSIONS.clear();
      Journals.LAST.clear();
      Quests.enabledOverride = null;
      Nemesis.enabledOverride = null;
      Nemesis.speedOverride = null;
      Quests.DEAD.clear();
      QuestData.of(s).reset();
      Raids.override = null;
      Nemesis.data(s).reset();
      RaidTest.cleanup(test);
      Raids.book(s).reset();
      WorldBrain.get(s).reset();
    }
    LOG.info("[BacklogTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " backlog checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  static Denizens.Denizen npc(GameTestHelper test, ServerPlayer p, int faction, int role, int dx) {
    var d = Denizens.spawn(test.getLevel(), p.blockPosition().offset(dx, 0, 0), faction, role, 1);
    d.setNoAi(true);
    BODIES.add(d);
    return d;
  }

  static ServerPlayer player(GameTestHelper test, int path) {
    for (var e : BODIES) e.discard();
    BODIES.clear();
    var p = DialogueTest.player(test, 30, path);
    SceneTalk.SESSIONS.clear();
    SceneTalk.HELD.clear();
    p.getPersistentData().remove("noctisSceneAt");
    return p;
  }

  static int factionOfBloc(int bloc) {
    for (int f = 0; f < WorldBrain.F; f++) if (WorldBrain.bloc(f) == bloc) return f;
    return 0;
  }

  static void music() {
    var g = new MusicGate(40, 600);
    check(!g.step(true, 10) && !g.step(true, 10) && !g.step(true, 10), "Combat music does not start on the first glimpse of a fight");
    check(g.step(true, 10), "Combat music starts once the fight has held for two seconds");
    for (int i = 0; i < 59; i++) g.step(false, 10);
    check(g.on(), "A lull shorter than thirty seconds does not stop it");
    g.step(true, 10);
    for (int i = 0; i < 59; i++) g.step(false, 10);
    check(g.on(), "A blow in the lull starts the thirty seconds again");
    check(!g.step(false, 10), "Thirty quiet seconds stop it");
    var stray = new MusicGate(40, 600);
    for (int i = 0; i < 200; i++) stray.step(i % 2 == 0, 10);
    check(!stray.on(), "A condition that flickers every half second never turns the music on");
  }

  static void bones() {
    for (int local = 0; local < 16; local++) {
      for (int len = 14; len < 24; len++) {
        int start = Wonders.start(local, len);
        int min = Math.min(start - 6, start + len / 2 - (len / 2 + 3));
        int max = Math.max(start + len - 1, start + len / 2 + len / 2 + 3);
        check(min >= -16 && max <= 31, "A ribcage of " + len + " from column " + local + " stays within one chunk: " + min + ".." + max);
      }
      for (int len = 10; len < 18; len++) {
        int start = Wonders.start(local, len);
        int min = Math.min(start - 2, start + len / 2 - (len / 2 + 2));
        int max = Math.max(start + len - 1, start + len / 2 + len / 2 + 2);
        check(min >= -16 && max <= 31, "A fallen bone of " + len + " from column " + local + " stays within one chunk: " + min + ".." + max);
      }
    }
  }

  static void escort(GameTestHelper test) {
    var p = player(test, 1);
    var s = test.getLevel().getServer();
    int f = factionOfBloc(0);
    var giver = npc(test, p, f, 0, 2);
    check(!DialogueQuests.weights(p, giver).containsKey("escort"), "No escort is offered with nobody to escort");
    var friend = npc(test, p, f, 2, 4);
    check(DialogueQuests.weights(p, giver).containsKey("escort"), "A resident with a neighbour can ask for an escort");
    var q = DialogueQuests.offer(p, giver, "escort");
    check(q != null && Quests.accept(p, q), "The escort is offered and accepted");
    if (q == null) return;
    var b = Quests.peek(p);
    QuestFamilies.tick(s, p, b, Quests.clock(s));
    check(friend.getPersistentData().getStringOr(QuestFamilies.ESCORT_TAG, "").startsWith(p.getUUID().toString()), "The companion is told whom to follow");
    check(QuestFamilies.use(p, friend) && friend.getPersistentData().getBooleanOr(QuestFamilies.WAIT_TAG, false), "A right-click tells the companion to wait");
    check(QuestFamilies.use(p, friend) && !friend.getPersistentData().getBooleanOr(QuestFamilies.WAIT_TAG, false), "A second one calls it on");
    check(q.state == State.ACTIVE, "Standing at the giver's door is not arriving");
    var o = q.objectives.getFirst();
    double x = friend.getX(), y = friend.getY(), z = friend.getZ();
    o.at(o.dim, (int) x, 0, (int) z, 8);
    Quests.tickPlayer(s, p, b, Quests.clock(s), true);
    check(q.state == State.READY, "The escort is done when the companion stands at the destination, is " + q.state);
    QuestFamilies.tick(s, p, b, Quests.clock(s));
    check(friend.getPersistentData().getStringOr(QuestFamilies.ESCORT_TAG, "").isEmpty() && friend.mind.settlement == null, "On arrival the companion stops following and stays");

    var p2 = player(test, 1);
    var giver2 = npc(test, p2, f, 0, 2);
    var friend2 = npc(test, p2, f, 2, 4);
    var q2 = DialogueQuests.offer(p2, giver2, "escort");
    check(q2 != null && Quests.accept(p2, q2), "A second escort is accepted");
    if (q2 == null) return;
    Quests.onNpcDead(s, friend2.getUUID(), Quests.clock(s));
    check(q2.state == State.FAILED, "The escort fails when the companion dies");
  }

  static void defence(GameTestHelper test) {
    var s = test.getLevel().getServer();
    for (boolean hold : new boolean[] {true, false}) {
      var p = player(test, 1);
      int f = factionOfBloc(0);
      var giver = npc(test, p, f, 1, 2);
      var ctx = Context.NONE.faction(f).item("minecraft:iron_ingot", 4).npc(giver.getUUID(), "");
      var params = ctx.toParams();
      params.put("sx", Integer.toString(p.getBlockX()));
      params.put("sz", Integer.toString(p.getBlockZ()));
      params.put("sdim", p.level().dimension().identifier().toString());
      params.put("clan", "3");
      long now = Quests.clock(s);
      var q = Quests.tryOffer(s, p, "defence", giver.getUUID(), params, now).quest();
      check(q != null, "A defence can be offered");
      if (q == null) return;
      for (var o : q.objectives) if (o.kind == Kind.PROTECT) o.key(QuestFamilies.SIEGE_KEY);
      check(Quests.accept(p, q), "The defence is accepted");
      var b = Quests.peek(p);
      QuestFamilies.tick(s, p, b, now);
      check(q.param("wave").isEmpty(), "No siege begins before the iron is delivered");
      Quests.onRaid(s, p.getUUID(), f, Raids.Outcome.REPELLED);
      check(q.state == State.ACTIVE, "A raid on the player's home does not stand in for the siege");
      int want = 0;
      for (var o : q.objectives) if (o.kind == Kind.DELIVER_ITEM) want = o.goal;
      p.getInventory().add(new ItemStack(Items.IRON_INGOT, want));
      Quests.deliver(p, giver.getUUID());
      QuestFamilies.tick(s, p, b, now);
      check(q.param("wave").equals("0"), "After dark, at the walls, the horn sounds");
      if (hold) {
        int most = 0;
        for (int i = 0; i < 60 && q.state == State.ACTIVE; i++) {
          now += 700;
          QuestFamilies.tick(s, p, b, now);
          if (!q.param("wave").isEmpty()) most = Math.max(most, Integer.parseInt(q.param("wave")));
          for (var id : QuestFamilies.foes(q)) {
            var e = test.getLevel().getEntity(id);
            if (e != null) e.discard();
          }
        }
        check(most == 3, "The siege has three waves, saw " + most);
        check(q.state == State.READY, "Holding all three waves finishes the defence, is " + q.state);
      } else {
        now += 700;
        QuestFamilies.tick(s, p, b, now);
        check(q.param("wave").equals("1") && !QuestFamilies.foes(q).isEmpty(), "The first wave comes after the warning");
        var foes = QuestFamilies.foes(q);
        double x = p.getX(), y = p.getY(), z = p.getZ();
        p.setPos(x + 400, y, z);
        for (int i = 0; i < QuestFamilies.AWAY_LIMIT + 1; i++) QuestFamilies.tick(s, p, b, now + i * 20L);
        check(q.state == State.FAILED, "Leaving the walls for a minute loses them, is " + q.state);
        for (var id : foes) {
          var e = test.getLevel().getEntity(id);
          check(e == null || e.isRemoved(), "The attackers leave with the failed siege");
        }
        p.setPos(x, y, z);
      }
    }
  }

  static void masquerade(GameTestHelper test) {
    var p = player(test, 1);
    int f = factionOfBloc(0);
    var giver = npc(test, p, f, 4, 2);
    var v = EntityType.VILLAGER.create(test.getLevel(), EntitySpawnReason.EVENT);
    v.setPos(p.getX() + 5, p.getY(), p.getZ());
    v.setNoAi(true);
    test.getLevel().addFreshEntity(v);
    BODIES.add(v);
    var q = DialogueQuests.offer(p, giver, "masquerade");
    check(q != null && Quests.accept(p, q), "A court offers a Masquerade to a vampire when there is a witness");
    if (q == null) return;
    check(q.objectives.getFirst().npc.equals(v.getUUID().toString()), "The witness is the villager next door");
    check(QuestFamilies.use(p, v), "Speaking to the witness opens the scene");
    var session = SceneTalk.SESSIONS.get(p.getUUID());
    check(session != null && session.sc.id().equals("masquerade_witness"), "It is the written scene");
    if (session == null) return;
    check(SceneTalk.choose(p, session.id, session.step, LEAVE, false) == Dialogue.Result.LEFT && q.state == State.ACTIVE && !q.objectives.getFirst().done(), "Walking away decides nothing");
    QuestFamilies.use(p, v);
    session = SceneTalk.SESSIONS.get(p.getUUID());
    check(Dialogue.choose(p, session.id, session.step, 1, false) == Dialogue.Result.OK, "The answer is routed to the scene through Dialogue");
    check(q.state == State.READY, "Threatening the witness settles both objectives, is " + q.state);

    var p2 = player(test, 1);
    var giver2 = npc(test, p2, f, 4, 2);
    var v2 = EntityType.VILLAGER.create(test.getLevel(), EntitySpawnReason.EVENT);
    v2.setPos(p2.getX() + 5, p2.getY(), p2.getZ());
    v2.setNoAi(true);
    test.getLevel().addFreshEntity(v2);
    BODIES.add(v2);
    var q2 = DialogueQuests.offer(p2, giver2, "masquerade");
    check(q2 != null && Quests.accept(p2, q2), "A second Masquerade is accepted");
    if (q2 == null) return;
    Quests.onNpcDead(test.getLevel().getServer(), v2.getUUID(), Quests.clock(test.getLevel().getServer()));
    check(q2.state == State.FAILED, "A witness who dies before being spoken to fails the Masquerade");
  }

  static final int LEAVE = DialogueNet.Choose.LEAVE;

  static void rivalry(GameTestHelper test) {
    var p = player(test, 1);
    var s = test.getLevel().getServer();
    int f = factionOfBloc(0);
    var giver = npc(test, p, f, 4, 2);
    var data = Nemesis.data(s);
    data.reset();
    Nemesis.ensureSeeded(data, f, Nemesis.clock(data, Quests.clock(s)));
    check(DialogueQuests.weights(p, giver).containsKey("rivalry"), "A house with officers has a rivalry to offer its own");
    check(QuestFamilies.contender(p, npc(test, p, factionOfBloc(1), 4, 3)) == null, "Nobody of another pact is asked to meddle");
    var q = DialogueQuests.offer(p, giver, "rivalry");
    check(q != null && Quests.accept(p, q), "The rivalry is offered and accepted");
    if (q == null) return;
    var b = Quests.peek(p);
    var acts = new ArrayList<Dialogue.Act>();
    QuestFamilies.acts(p, giver, DialogueQuests.current(q), q, acts);
    check(acts.size() == 1, "The giver's hub has the option to answer");
    if (acts.isEmpty()) return;
    acts.getFirst().run().run();
    var session = SceneTalk.SESSIONS.get(p.getUUID());
    check(session != null, "The question is on screen");
    if (session == null) return;
    SceneTalk.choose(p, session.id, session.step, 1, false);
    check(q.param("side").equals("ruin") && Quests.count(p, "minecraft:paper") >= 1, "Choosing a side hands over the letters");
    SceneTalk.close(p);
    var sabotage = DialogueQuests.current(q);
    check(sabotage != null && sabotage.kind == Kind.SABOTAGE, "Then the letters have to be placed");
    if (sabotage == null) return;
    var target = data.get(q.paramId("target"));
    int fear = target.fear;
    sabotage.progress = sabotage.goal;
    q.refreshStage();
    q.ready(Quests.clock(s));
    QuestFamilies.tick(s, p, b, Quests.clock(s));
    check(q.state == State.READY && target.fear >= Math.min(100, fear + 25), "Ruining letters shake the officer they were about");
    int after = target.fear;
    QuestFamilies.tick(s, p, b, Quests.clock(s));
    check(target.fear == after, "They do it once");
  }

  static void succession(GameTestHelper test) {
    var p = player(test, 1);
    var s = test.getLevel().getServer();
    int f = factionOfBloc(0);
    var giver = npc(test, p, f, 4, 2);
    var data = Nemesis.data(s);
    data.reset();
    Nemesis.ensureSeeded(data, f, Nemesis.clock(data, Quests.clock(s)));
    for (var n : data.fac[f]) if (n.rank == Nemesis.MAX_RANK) n.state = NemesisData.State.DEAD;
    int below = Nemesis.MAX_RANK - 1, have = 0;
    for (var n : data.fac[f]) if (n.state == NemesisData.State.ALIVE && n.rank == below) have++;
    for (var n : data.fac[f]) if (have < 2 && n.state == NemesisData.State.ALIVE && n.rank < below) {
      n.rank = below;
      have++;
    }
    var two = QuestFamilies.vacancy(p, giver);
    check(two != null && two.size() == 2, "An empty seat with two officers below it is a succession");
    if (two == null) return;
    var q = DialogueQuests.offer(p, giver, "succession");
    check(q != null && Quests.accept(p, q), "The succession is offered and accepted");
    if (q == null) return;
    check(!q.param("target").isEmpty() && !q.param("rival").isEmpty() && !q.param("target").equals(q.param("rival")), "It names two different candidates");
    var acts = new ArrayList<Dialogue.Act>();
    QuestFamilies.acts(p, giver, DialogueQuests.current(q), q, acts);
    check(acts.size() == 1, "The giver's hub has the option to name somebody");
    if (acts.isEmpty()) return;
    acts.getFirst().run().run();
    var session = SceneTalk.SESSIONS.get(p.getUUID());
    if (session == null) {
      check(false, "The question is on screen");
      return;
    }
    SceneTalk.choose(p, session.id, session.step, 1, false);
    var b = Quests.peek(p);
    check(q.state == State.READY, "Naming a candidate finishes the succession, is " + q.state);
    check(b.flags.contains("backed_b") && !b.flags.contains("backed_a"), "The backing is recorded for the second candidate");
    check(b.ripples.stream().anyMatch(r -> r.id.equals("succession_resolves")), "The seat will be settled in three days");

    var p2 = player(test, 1);
    var giver2 = npc(test, p2, f, 4, 2);
    var q2 = DialogueQuests.offer(p2, giver2, "succession");
    check(q2 != null && Quests.accept(p2, q2), "A second succession is accepted");
    if (q2 == null) return;
    Quests.onNemesisDead(s, q2.paramId("rival"), null, Quests.clock(s));
    check(q2.state == State.FAILED, "A candidate who dies before the choice fails the succession");
  }

  static void bosses(GameTestHelper test) {
    for (var id : SceneTalk.DREAD) check(SceneTalk.bossScene(id, "pre") != null, "There are words before " + id);
    for (var id : SceneTalk.THRESHOLD) check(SceneTalk.bossScene(id, "pre") != null && SceneTalk.bossScene(id, "post") != null && SceneTalk.bossScene(id, "leave") != null, "All three scenes of " + id + " are found");
    for (var id : SceneTalk.KINGS) check(SceneTalk.bossScene(id, "pre") != null && SceneTalk.bossScene(id, "post") != null && SceneTalk.bossScene(id, "leave") != null, "All three scenes of " + id + " are found");
    var p = player(test, 1);
    long now = test.getLevel().getGameTime();
    var boss = Dread.spawn(test.getLevel(), p.blockPosition().offset(3, 0, 0), 1, p);
    check(boss != null, "Maren can be spawned for the test");
    if (boss == null) return;
    BODIES.add(boss);
    check("maren".equals(SceneTalk.bossId(boss)), "A boss knows its dialogue id");
    check(SceneTalk.parley(p, now), "A whole boss in sight speaks first");
    var session = SceneTalk.SESSIONS.get(p.getUUID());
    check(session != null && session.sc.id().equals("maren_pre"), "It is the scene before the fight");
    check(SceneTalk.HELD.containsKey(boss.getUUID()), "The boss holds its blow while it talks");
    SceneTalk.close(p);
    check(!SceneTalk.HELD.containsKey(boss.getUUID()), "It stops waiting when the talk is over");
    check(!SceneTalk.parley(p, now), "The same boss does not ask twice");
    boss.discard();
    SceneTalk.fellFor(p, "maren", now);
    var b = Quests.peek(p);
    check(b.flags.contains("boss_maren_slain") && b.flags.contains("due:maren_post"), "Killing it sets the flag and owes the words after");
    check(!SceneTalk.due(p, now), "Not in the first five seconds");
    check(SceneTalk.due(p, now + 200), "Then, in a quiet moment, they are said");
    session = SceneTalk.SESSIONS.get(p.getUUID());
    check(session != null && session.sc.id().equals("maren_post"), "It is the scene after the fight");
    SceneTalk.close(p);
    check(b.flags.contains("due:maren_post"), "A scene walked away from is still owed");

    var p2 = player(test, 1);
    SceneTalk.fellFor(p2, "lysenne", now);
    check(SceneTalk.due(p2, now + 200), "A Sovereign's words after open the same way");
    session = SceneTalk.SESSIONS.get(p2.getUUID());
    for (int i = 0; i < 40 && session != null && !session.over; i++) {
      int pick = -1;
      var options = session.shown.acts();
      for (int k = options.size() - 1; k >= 0; k--) if (!options.get(k).opt().locked()) pick = k;
      if (pick < 0) break;
      var res = SceneTalk.choose(p2, session.id, session.step, pick, false);
      if (res == Dialogue.Result.CONFIRM) SceneTalk.choose(p2, session.id, session.step, pick, true);
      session = SceneTalk.SESSIONS.get(p2.getUUID());
    }
    var b2 = Quests.peek(p2);
    check(b2.seen.contains("lysenne_post") && !b2.flags.contains("due:lysenne_post"), "Hearing it out marks it seen");
    check(b2.flags.contains("due:lysenne_leave"), "and owes the words at parting");
  }

  static void limiar(GameTestHelper test) {
    var p = player(test, 1);
    var open = SceneTalk.meetings(p, "mirror_shallows");
    check(open.size() == 1 && open.getFirst().id().equals("ferryman_1"), "The Ferryman is met in the shallows, first meeting first: " + open.stream().map(DialogueScripts.Script::id).toList());
    var b = Quests.book(test.getLevel().getServer(), p);
    b.seen.add("ferryman_1");
    open = SceneTalk.meetings(p, "mirror_shallows");
    check(open.size() == 1 && open.getFirst().id().equals("ferryman_2"), "The second meeting follows the first");
    check(SceneTalk.meetings(p, "plains").isEmpty(), "Nobody of the Limiar is met on the plains");
    check(SceneTalk.meetings(p, "shrine_downs").stream().anyMatch(sc -> sc.id().equals("double_1")), "The Double is met on the downs");
    check(SceneTalk.meetings(p, "silverwood").stream().anyMatch(sc -> sc.id().equals("mothkeeper_1")), "The Mothkeeper is met in the silverwood");
    check(!SceneTalk.wander(p, 100000), "Nothing happens outside the Limiar");
    // every place scene a script claims with wired:place has a haunter, a place to be met in and a face to stand behind
    int claimed = 0;
    for (var sc : DialogueScripts.scripts().values()) {
      if (!sc.has("wired:place")) continue;
      claimed++;
      var who = SceneTalk.haunter(sc);
      check(sc.has("trigger:enter_place") && !SceneTalk.HAUNTS.getOrDefault(who, java.util.List.of()).isEmpty() && SceneTalk.FACES.containsKey(who), sc.id() + " belongs to a haunter with places and a face (" + who + ")");
    }
    check(claimed == 13, "Thirteen place scenes are wired to the Limiar's wandering (eleven meetings plus the story's ferryman_4 and ferryman_5): " + claimed);
    // lingering opens the earliest meeting of the biome once the player has been still for long enough, and then rests for the whole of BETWEEN
    var q = player(test, 1);
    SceneTalk.reachableOverride = true;
    try {
      var data = q.getPersistentData();
      long now = 200000;
      check(!SceneTalk.linger(q, now, "mirror_shallows"), "The first look only starts the clock");
      data.putDouble("noctisLastX", q.getX());
      data.putDouble("noctisLastZ", q.getZ());
      check(!SceneTalk.linger(q, now + SceneTalk.SETTLE - 50, "mirror_shallows"), "Too soon: nothing");
      check(!SceneTalk.linger(q, now + SceneTalk.SETTLE + 10, "plains"), "In a biome nobody haunts: nothing");
      check(SceneTalk.linger(q, now + SceneTalk.SETTLE + 20, "mirror_shallows"), "Still, in the shallows, long enough: the Ferryman speaks");
      var held = SceneTalk.SESSIONS.get(q.getUUID());
      check(held != null && held.sc.id().equals("ferryman_1"), "and it is the first meeting: " + (held == null ? "no session" : held.sc.id()));
      SceneTalk.close(q);
      check(!SceneTalk.linger(q, now + SceneTalk.SETTLE + 40, "mirror_shallows"), "He is not met again for a while");
      check(data.getLongOr("noctisPlaceNext", 0L) >= now + SceneTalk.BETWEEN, "the rest is set");
    } finally {
      SceneTalk.reachableOverride = null;
    }
  }

  static void audience(GameTestHelper test) {
    var p = player(test, 1);
    int vesper = SceneTalk.factionId("vesper");
    var noble = npc(test, p, vesper, 4, 2);
    var acts = new ArrayList<Dialogue.Act>();
    SceneTalk.acts(p, noble, acts);
    check(acts.size() == 1 && acts.getFirst().opt().locked(), "A stranger sees the audience and why it is closed");
    WorldBrain.get(test.getLevel()).adjustEsteem(p.getUUID(), "test", vesper, 40, Quests.clock(test.getLevel().getServer()));
    acts.clear();
    SceneTalk.acts(p, noble, acts);
    check(acts.size() == 1 && !acts.getFirst().opt().locked(), "Esteem opens it");
    if (acts.isEmpty()) return;
    acts.getFirst().run().run();
    var session = SceneTalk.SESSIONS.get(p.getUUID());
    check(session != null && session.sc.id().equals("maren_audience"), "The Countess receives the player");
    SceneTalk.close(p);
    acts.clear();
    SceneTalk.acts(p, npc(test, p, vesper, 0, 3), acts);
    check(acts.isEmpty(), "Only a noble carries a request upstairs");
  }
}
