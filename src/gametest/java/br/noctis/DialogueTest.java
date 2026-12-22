package br.noctis;

import br.noctis.Dialogue.Result;
import br.noctis.DialogueNet.Choose;
import br.noctis.DialogueNet.JournalAct;
import br.noctis.Quest.State;
import br.noctis.QuestData.Weight;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.AABB;

/**
 * The dialogue runtime and the playable quest slice (docs/DIALOGUE.md, phases D2 to D4): the compiled data loads, scenes are selected
 * by their tags, conditions and effects behave, the server refuses every kind of forged answer, a defining choice needs its
 * confirmation, and whole quests go from the offer to the reward through the same calls a client's clicks make. It runs on the
 * server only: nothing here looks at a screen.
 */
final class DialogueTest {
  private DialogueTest() {}

  static int checks;
  static final List<String> FAILED = new ArrayList<>();
  static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger("noctis");
  static final List<Denizens.Denizen> BODIES = new ArrayList<>();

  static void check(boolean ok, String message) {
    checks++;
    if (!ok) {
      FAILED.add(message);
      LOG.error("[DialogueTest] FAILED: {}", message);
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
      Hunt.nestOverride = false;
      data();
      conditions(test);
      selection(test);
      effects(test);
      forged(test);
      defining(test);
      hub(test);
      cull(test);
      supply(test);
      amends(test);
      hunt(test);
      relic(test);
      funeral(test);
      journal(test);
      persistence();
    } catch (RuntimeException e) {
      check(false, "The dialogue test threw " + e);
      LOG.error("[DialogueTest] exception", e);
    } finally {
      for (var d : BODIES) d.discard();
      BODIES.clear();
      Dialogue.SESSIONS.clear();
      Journals.LAST.clear();
      Quests.enabledOverride = null;
      Nemesis.enabledOverride = null;
      Nemesis.speedOverride = null;
      Hunt.nestOverride = null;
      Quests.DEAD.clear();
      QuestData.of(s).reset();
      Raids.override = null;
      Nemesis.data(s).reset();
      RaidTest.cleanup(test);
      Raids.book(s).reset();
      WorldBrain.get(s).reset();
    }
    LOG.info("[DialogueTest] {} checks, {} failed", checks, FAILED.size());
    test.assertTrue(FAILED.isEmpty(), FAILED.size() + " dialogue checks failed, first: " + (FAILED.isEmpty() ? "" : FAILED.getFirst()));
  }

  // ------------------------------------------------------------------ helpers

  static ServerPlayer player(GameTestHelper test, int level, int path) {
    var p = QuestTest.player(test, level, path);
    QuestData.of(test.getLevel().getServer()).books.remove(p.getUUID());
    WorldBrain.get(test.getLevel()).reset();
    Dialogue.SESSIONS.clear();
    return p;
  }

  static Denizens.Denizen npc(GameTestHelper test, ServerPlayer p, int faction, int role) {
    var d = Denizens.spawn(test.getLevel(), p.blockPosition().offset(2, 0, 0), faction, role, 1);
    d.setNoAi(true);
    BODIES.add(d);
    return d;
  }

  static String key(Component c) {
    return c.getContents() instanceof TranslatableContents t ? t.getKey() : c.getString();
  }

  /** The index of the option on screen whose text has this translation key, or -1. */
  static int find(Dialogue.Session s, String key) {
    var options = s.view.options();
    for (int i = 0; i < options.size(); i++) if (key(options.get(i).text()).equals(key)) return i;
    return -1;
  }

  static Result pick(ServerPlayer p, Dialogue.Session s, int index) {
    return Dialogue.choose(p, s.id, s.step, index, false);
  }

  /** Picks the option that shows this English interface text. */
  static Result say(ServerPlayer p, Dialogue.Session s, String english) {
    int i = find(s, T.key(english));
    check(i >= 0, "An option \"" + english + "\" is on screen, got " + s.view.options().stream().map(o -> key(o.text())).toList());
    return i < 0 ? Result.OUT_OF_RANGE : pick(p, s, i);
  }

  static QuestData.Book book(GameTestHelper test, ServerPlayer p) {
    return Quests.book(test.getLevel().getServer(), p);
  }

  static int esteem(GameTestHelper test, ServerPlayer p, int f) {
    return WorldBrain.get(test.getLevel()).esteem(p.getUUID(), f);
  }

  // ------------------------------------------------------------------ the data

  static void data() {
    var all = DialogueScripts.scripts();
    check(all.size() >= 293, "Every compiled script loads: " + all.size());
    int nodes = 0, broken = 0;
    for (var sc : all.values()) {
      if (!sc.nodes().containsKey("start")) broken++;
      for (var n : sc.nodes().values()) {
        nodes++;
        for (var o : n.options()) if (!o.go().equals("end") && !sc.nodes().containsKey(o.go())) broken++;
      }
    }
    check(nodes > 1000 && broken == 0, "Every script has a start and every option a target: " + nodes + " nodes, " + broken + " broken");
    for (var f : Denizens.FACTIONS) check(!DialogueScripts.tone(f.id(), "greet").isEmpty(), "Greetings exist for " + f.id());
    for (var family : DialogueQuests.FAMILIES)
      for (var tone : new String[] {"house", "pack", "order"})
        for (var part : new String[] {"title", "premise", "accept", "progress", "ready", "done", "fail", "abandon"})
          check(!DialogueScripts.questText(family, tone, part).isEmpty(), "Quest text " + family + "." + tone + "." + part);
    for (var row : Dialogue.RESIDENTS.entrySet())
      for (var slug : row.getValue())
        if (!slug.isEmpty()) check(all.values().stream().anyMatch(sc -> sc.has("char:" + slug)), "A resident character has scenes: " + slug);
  }

  // ------------------------------------------------------------------ conditions

  static void conditions(GameTestHelper test) {
    var p = player(test, 20, 1);
    var brain = WorldBrain.get(test.getLevel());
    check(Dialogue.test(p, 0, "esteem>=0") && !Dialogue.test(p, 0, "esteem>=10"), "esteem at zero");
    brain.adjustEsteem(p.getUUID(), "t", 0, 15, 0);
    check(Dialogue.test(p, 0, "esteem>=10") && !Dialogue.test(p, 0, "esteem<=10") && !Dialogue.test(p, 1, "esteem>=10"), "esteem is the resident's faction's");
    check(Dialogue.test(p, 0, "level>=20") && !Dialogue.test(p, 0, "level>=21"), "Blood Level");
    check(Dialogue.test(p, 0, "rung<=0") && !Dialogue.test(p, 0, "rung>=3"), "grudge rung");
    check(Dialogue.test(p, 0, "conscience>=0") && !Dialogue.test(p, 0, "conscience>=1"), "conscience");
    check(Dialogue.test(p, 0, "pact:vampire") && !Dialogue.test(p, 0, "pact:hunter"), "pact");
    check(!Dialogue.test(p, 0, "flag:t_flag") && Dialogue.test(p, 0, "!flag:t_flag"), "a flag not set");
    Quests.setFlag(p, "t_flag");
    check(Dialogue.test(p, 0, "flag:t_flag") && !Dialogue.test(p, 0, "!flag:t_flag"), "a flag set");
    check(!Dialogue.test(p, 0, "flag:seen_bellamy_1"), "a scene not seen");
    book(test, p).seen.add("bellamy_1");
    check(Dialogue.test(p, 0, "flag:seen_bellamy_1"), "seen_<scene> is a flag");
    check(!Dialogue.test(p, 0, "item:minecraft:bread*2"), "no items");
    p.getInventory().add(new ItemStack(Items.BREAD, 2));
    check(Dialogue.test(p, 0, "item:minecraft:bread*2") && !Dialogue.test(p, 0, "item:minecraft:bread*3"), "items by count");
    check(!Dialogue.test(p, 0, "quest:hunt=ACTIVE"), "quest state");
    check(!Dialogue.test(p, 0, "knowledge:nemesis>=2"), "no knowledge of anybody");
    check(!Dialogue.test(p, 0, "nonsense") && !Dialogue.test(p, 0, "trait:proud") && !Dialogue.test(p, 0, "esteem>=x"), "unknown and damaged conditions are false");
    Noctis.put(p, "line", Bloodline.VESPER + 1);
    check(Dialogue.test(p, 0, "line:vesper") && !Dialogue.test(p, 0, "line:strigoi"), "bloodline");
    // a delayed flag of the scripts
    var b = book(test, p);
    Quests.scheduleRipple(b, 10, "set_t_late", "", 0);
    Quests.scheduleRipple(b, 10, "clear_t_flag", "", 0);
    QuestRipples.fireDue(test.getLevel().getServer(), p, b, 5);
    check(!Quests.flag(p, "t_late"), "A set_ ripple waits for its day");
    QuestRipples.fireDue(test.getLevel().getServer(), p, b, 10);
    check(Quests.flag(p, "t_late") && !Quests.flag(p, "t_flag"), "set_ and clear_ ripples set and clear their flags");
  }

  // ------------------------------------------------------------------ which scene

  static void selection(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    var first = npc(test, p, 0, 0);
    var second = npc(test, p, 0, 0);
    check(Dialogue.characterOf(first).equals("bellamy"), "The first blood merchant spoken to is Bellamy");
    check(Dialogue.characterOf(second).isEmpty(), "The second is only a blood merchant");
    check(Dialogue.characterOf(first).equals("bellamy"), "Bellamy stays Bellamy");
    var next = Dialogue.nextScene(p, first, "bellamy");
    check(next != null && next.id().equals("bellamy_1"), "A stranger gets the first scene of the arc");
    var b = book(test, p);
    b.seen.add("bellamy_1");
    next = Dialogue.nextScene(p, first, "bellamy");
    check(next != null && next.id().equals("bellamy_2"), "Then the second, whose needs: now holds");
    b.seen.add("bellamy_2");
    b.seen.add("bellamy_3");
    check(Dialogue.nextScene(p, first, "bellamy") == null, "No variant of the fourth without one of its flags");
    Quests.setFlag(p, "bellamy_partner");
    next = Dialogue.nextScene(p, first, "bellamy");
    check(next != null && next.id().equals("bellamy_4c"), "The variant that fits the earlier choice");
    b.seen.add("bellamy_4c");
    Quests.setFlag(p, "bellamy_made_honest");
    check(Dialogue.nextScene(p, first, "bellamy") == null, "Once one variant of a step is played, its siblings stay shut");
    var session = Dialogue.open(p, second, true);
    check(find(session, T.key("You have something on your mind.")) < 0, "A resident who is nobody has no story option");
  }

  // ------------------------------------------------------------------ effects

  static void effects(GameTestHelper test) {
    QuestData.of(test.getLevel().getServer()).reset();
    var p = player(test, 20, 1);
    var d = npc(test, p, 0, 0);
    Dialogue.cast(d, "bellamy");
    var session = Dialogue.open(p, d, true);
    check(say(p, session, "You have something on your mind.") == Result.OK, "The story option opens the scene");
    check(key(session.view.line()).equals("noctis.dlg.bellamy_1.start"), "It opens on the start node");
    int door = find(session, "noctis.dlg.bellamy_1.start.o4");
    check(door >= 0 && pick(p, session, door) == Result.OK, "Walking out is an answer");
    check(esteem(test, p, 0) == -1, "Its esteem effect lands on the faction it names");
    check(book(test, p).taken.contains("bellamy_1.start.4"), "The option is remembered as paid");
    check(book(test, p).seen.contains("bellamy_1"), "Reaching an end node marks the scene seen");
    check(say(p, session, "Continue.") == Result.OK && find(session, T.key("Farewell.")) >= 0, "An end node leads back to the hub");

    // the same option again, on a scene entered again: nothing more is paid
    var b = book(test, p);
    b.seen.remove("bellamy_1");
    session = Dialogue.open(p, d, true);
    say(p, session, "You have something on your mind.");
    pick(p, session, find(session, "noctis.dlg.bellamy_1.start.o4"));
    check(esteem(test, p, 0) == -1, "An option pays once, however often the scene is entered");

    // leaving in the middle keeps the place
    b.seen.remove("bellamy_1");
    b.resume.clear();
    session = Dialogue.open(p, d, true);
    say(p, session, "You have something on your mind.");
    pick(p, session, find(session, "noctis.dlg.bellamy_1.start.o2"));
    check(Quests.flag(p, "bellamy_asked_labels"), "A flag effect is set");
    check(Dialogue.choose(p, session.id, session.step, Choose.LEAVE, false) == Result.LEFT && !Dialogue.SESSIONS.containsKey(p.getUUID()), "Esc ends the session");
    check(!b.seen.contains("bellamy_1") && "labels".equals(b.resume.get("bellamy_1")), "Leaving mid-scene keeps the node and does not mark it seen");
    session = Dialogue.open(p, d, true);
    say(p, session, "Where were we?");
    check(key(session.view.line()).equals("noctis.dlg.bellamy_1.labels"), "Coming back resumes at that node");

    // a minor option with an item and a conscience step
    int cheap = find(session, "noctis.dlg.bellamy_1.labels.o2");
    check(cheap >= 0 && pick(p, session, cheap) == Result.OK, "The cheapest accident");
    check(Quests.count(p, "noctis:blood_vial") == 1, "give: puts the item in the inventory");
    check(Quests.conscience(p) == 1, "conscience: moves the axis");
    check(b.seen.contains("bellamy_1") && !b.resume.containsKey("bellamy_1"), "An option that goes to end finishes the scene");

    // rumours, and take: locks the option until the player carries the thing
    b.seen.remove("bellamy_1");
    b.resume.put("bellamy_1", "amsel");
    session = Dialogue.open(p, d, true);
    say(p, session, "Where were we?");
    pick(p, session, find(session, "noctis.dlg.bellamy_1.amsel.o1"));
    check(b.heard.contains("bellamy_cellar"), "rumour: is remembered");
    check(key(Dialogue.fact(p, d)).startsWith("noctis.dlg.tone.rumour.bellamy_cellar."), "and is what {fact} tells afterwards");
  }

  // ------------------------------------------------------------------ forged answers

  static void forged(GameTestHelper test) {
    QuestData.of(test.getLevel().getServer()).reset();
    var p = player(test, 20, 1);
    var d = npc(test, p, 0, 0);
    Dialogue.cast(d, "bellamy");
    check(Dialogue.choose(p, 1, 1, 0, false) == Result.NO_SESSION, "An answer without a conversation is refused");
    var session = Dialogue.open(p, d, true);
    say(p, session, "You have something on your mind.");
    int locked = find(session, "noctis.dlg.bellamy_1.start.o3");
    check(locked >= 0 && session.view.options().get(locked).locked(), "A shown option whose condition fails is drawn locked");
    check(key(session.view.options().get(locked).why()).equals("noctis.dlg.bellamy_1.start.o3.why"), "with the writer's reason");
    var line = key(session.view.line());
    check(pick(p, session, locked) == Result.LOCKED && key(session.view.line()).equals(line), "Choosing a locked option is refused and moves nothing");
    check(pick(p, session, 99) == Result.OUT_OF_RANGE, "An index that was never offered is refused");
    check(pick(p, session, -7) == Result.OUT_OF_RANGE, "A negative index is refused");
    check(Dialogue.choose(p, session.id + 1000, session.step, 1, false) == Result.STALE, "An answer for another conversation is refused");
    check(Dialogue.choose(p, session.id, session.step - 1, 1, false) == Result.STALE, "An answer for a page that is gone is refused");
    int before = session.step;
    check(pick(p, session, find(session, "noctis.dlg.bellamy_1.start.o4")) == Result.OK, "A valid answer is taken");
    check(Dialogue.choose(p, session.id, before, 3, false) == Result.STALE, "Sending the same answer twice does nothing");
    check(esteem(test, p, 0) == -1, "and pays once");

    // the condition changes while the page is open
    var b = book(test, p);
    b.seen.clear();
    b.resume.clear();
    b.taken.clear();
    Noctis.put(p, "line", Bloodline.STRIGOI + 1);
    session = Dialogue.open(p, d, true);
    say(p, session, "You have something on your mind.");
    int nose = find(session, "noctis.dlg.bellamy_1.start.o3");
    check(nose >= 0 && !session.view.options().get(nose).locked(), "The bloodline opens the option");
    Noctis.put(p, "line", Bloodline.VESPER + 1);
    check(pick(p, session, nose) == Result.LOCKED, "A condition that stopped holding after the page was drawn is checked again");

    // too far away
    session = Dialogue.open(p, d, true);
    double x = p.getX(), y = p.getY(), z = p.getZ();
    p.snapTo(x + 30, y, z, 0, 0);
    check(pick(p, session, 0) == Result.GONE && !Dialogue.SESSIONS.containsKey(p.getUUID()), "An answer from thirty blocks away ends the conversation");
    p.snapTo(x, y, z, 0, 0);

    // the resident dies
    session = Dialogue.open(p, d, true);
    d.discard();
    check(pick(p, session, 0) == Result.GONE, "An answer to a resident who is gone is refused");
  }

  // ------------------------------------------------------------------ defining choices

  static void defining(GameTestHelper test) {
    QuestData.of(test.getLevel().getServer()).reset();
    var p = player(test, 60, 1);
    p.getAbilities().instabuild = false;
    DialogueScripts.Script scene = null;
    DialogueScripts.Node node = null;
    int index = -1;
    for (var sc : DialogueScripts.scripts().values()) {
      for (var n : sc.nodes().values()) {
        for (int i = 0; i < n.options().size() && scene == null; i++) {
          var o = n.options().get(i);
          if (o.weight() == Weight.DEFINING && o.cond().isEmpty() && o.effects().stream().noneMatch(e -> e.startsWith("take:")) && o.effects().stream().anyMatch(e -> e.startsWith("flag:"))) {
            scene = sc;
            node = n;
            index = i;
          }
        }
      }
      if (scene != null) break;
    }
    check(scene != null, "The scripts have an unconditional defining option");
    if (scene == null) return;
    var option = node.options().get(index);
    String flag = option.effects().stream().filter(e -> e.startsWith("flag:")).findFirst().orElseThrow().substring(5);
    var d = npc(test, p, 0, 0);
    var sc = scene;
    var session = Dialogue.open(p, d, true);
    Dialogue.node(p, d, session, sc, node.id(), Component.empty());
    pick(p, session, -2);
    int at = find(session, option.text());
    check(at >= 0 && session.view.options().get(at).weight() == Weight.DEFINING.ordinal(), "A defining option is marked as one");
    check(Dialogue.choose(p, session.id, session.step, at, true) == Result.CONFIRM, "Claiming the confirmation up front only asks for it");
    check(!Quests.flag(p, flag) && book(test, p).decisions.isEmpty(), "Nothing happened yet");
    check(session.view.confirmIndex() == at && key(session.view.confirm()).equals(option.confirm()), "The page shows the writer's confirmation text");
    check(pick(p, session, at) == Result.CONFIRM && !Quests.flag(p, flag), "Without the confirmation flag it asks again");
    check(Dialogue.choose(p, session.id, session.step, Choose.BACK, false) == Result.OK && session.view.confirmIndex() == -1, "Backing out returns to the options");
    check(Dialogue.choose(p, session.id, session.step, at, true) == Result.CONFIRM, "After backing out the question is asked anew");
    check(Dialogue.choose(p, session.id, session.step, at, true) == Result.OK, "Confirmed, it is taken");
    check(Quests.flag(p, flag), "Its flag is set");
    check(book(test, p).decisions.size() == 1 && book(test, p).decisions.getFirst().weight == Weight.DEFINING, "It is in the decisions log once");
    Dialogue.node(p, d, session, sc, node.id(), Component.empty());
    pick(p, session, -2);
    int again = find(session, option.text());
    check(again >= 0 && session.view.options().get(again).locked(), "Reached again, it is shut");
    check(Dialogue.choose(p, session.id, session.step, again, true) == Result.LOCKED && book(test, p).decisions.size() == 1, "And cannot be made a second time");
  }

  // ------------------------------------------------------------------ the hub

  static void hub(GameTestHelper test) {
    QuestData.of(test.getLevel().getServer()).reset();
    var p = player(test, 20, 1);
    var d = npc(test, p, 0, 0);
    var session = Dialogue.open(p, d, true);
    check(!session.refused && key(session.view.line()).startsWith("noctis.dlg.tone.vesper."), "The greeting comes from the faction's tone table");
    check(find(session, T.key("I am looking for work.")) >= 0 && find(session, T.key("What is the news?")) >= 0 && find(session, T.key("Show me what you have.")) >= 0, "Work, news and trade are offered");
    check(Dialogue.listener(d) == p || test.getLevel().getServer().getPlayerList().getPlayer(p.getUUID()) == null, "The resident knows it is being spoken to");
    check(say(p, session, "What is the news?") == Result.OK && key(session.view.line()).startsWith("noctis.dlg.tone.vesper.gossip."), "News is a gossip line");
    check(session.view.slots().containsKey("fact"), "with a fact to put in it");
    say(p, session, "Continue.");
    Noctis.put(p, "blevel", 100);
    Market.SESSIONS.remove(p.getUUID());
    check(say(p, session, "Show me what you have.") == Result.OK, "Trade is reachable from the conversation");
    check(Market.SESSIONS.containsKey(p.getUUID()) && Market.SESSIONS.get(p.getUUID()).npc().equals(d.getUUID()) && !Dialogue.SESSIONS.containsKey(p.getUUID()), "It opens the merchant's counter and ends the conversation");
    Market.SESSIONS.remove(p.getUUID());

    var enemy = npc(test, p, 2, 4);
    session = Dialogue.open(p, enemy, true);
    check(session.refused && session.view.options().size() == 1 && find(session, T.key("Farewell.")) == 0, "A faction hostile to the player's pact offers nothing but a way out");

    var noble = npc(test, p, 0, 4);
    session = Dialogue.open(p, noble, true);
    check(find(session, T.key("Is there a house contract?")) >= 0, "A noble still has its house contract");
    Noctis.data(p).remove(Denizens.questKey(0));
    check(say(p, session, "Is there a house contract?") == Result.OK && Denizens.quest(p, 0) != null, "Asking for it issues the contract");
    check(session.view.note().getString().length() > 3, "and the contract is read out on the screen");

    var brain = WorldBrain.get(test.getLevel());
    brain.setGrudge(p.getUUID(), "t", 0, 60, 0);
    var sour = npc(test, p, 0, 2);
    session = Dialogue.open(p, sour, true);
    check(session.refused && find(session, T.key("Show me what you have.")) < 0 && find(session, T.key("I am looking for work.")) < 0, "A faction with a heavy grudge neither trades nor hires");
    check(find(session, T.key("I want to make this right.")) >= 0 && find(session, T.key("Farewell.")) >= 0, "but it will hear an apology");
    brain.reset();
  }

  // ------------------------------------------------------------------ whole quests

  static Quest offerAndAccept(GameTestHelper test, ServerPlayer p, Denizens.Denizen d, String family) {
    var q = DialogueQuests.offer(p, d, family);
    check(q != null && q.state == State.OFFERED && d.getUUID().equals(q.giver), "A " + family + " is offered by the resident");
    if (q == null) return null;
    var session = Dialogue.open(p, d, true);
    check(say(p, session, "I am looking for work.") == Result.OK, "Asking for work (" + family + ")");
    check(key(session.view.line()).startsWith("noctis.quest." + family + "."), "shows the premise of the " + family + ": " + key(session.view.line()));
    check(session.view.slots().containsKey("reward") && !session.view.note().getString().isEmpty(), "with its objectives and reward");
    check(say(p, session, "I will do it.") == Result.OK && q.state == State.ACTIVE, "Accepting from the screen starts the " + family);
    check(key(session.view.line()).startsWith("noctis.quest." + family + ".") && key(session.view.line()).contains(".accept."), "The resident answers with an accept line");
    Dialogue.choose(p, session.id, session.step, Choose.LEAVE, false);
    return q;
  }

  static void turnIn(GameTestHelper test, ServerPlayer p, Denizens.Denizen d, Quest q) {
    check(q.state == State.READY, "The " + q.template + " is ready: " + q.state);
    Noctis.put(p, "bxp", 0);
    int silver = Quests.count(p, QuestTemplates.SILVER);
    var session = Dialogue.open(p, d, true);
    check(say(p, session, "It is done.") == Result.OK && q.state == State.COMPLETED && q.paid, "Turning the " + q.template + " in from the screen completes and pays it");
    check(key(session.view.line()).contains(".done."), "The resident answers with a done line");
    if (q.plan.xp > 0) check(Noctis.get(p, "bxp") > 0 || Web.level(p) > 20, "Blood XP was paid for the " + q.template);
    if (q.plan.silver > 0) check(Quests.count(p, QuestTemplates.SILVER) == silver + q.plan.silver, "Silver was paid for the " + q.template);
    check(find(session, T.key("It is done.")) < 0, "It cannot be turned in twice");
    Dialogue.choose(p, session.id, session.step, Choose.LEAVE, false);
  }

  static void cull(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    var d = npc(test, p, 0, 1);
    var q = offerAndAccept(test, p, d, "cull");
    if (q == null) return;
    var o = q.objectives.getFirst();
    var type = net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getValue(net.minecraft.resources.Identifier.parse(o.key));
    var pig = EntityType.PIG.create(test.getLevel(), EntitySpawnReason.EVENT);
    Quests.onKill(p, pig);
    check(o.progress == 0, "Killing something else does not count");
    for (int i = 0; i < o.goal; i++) {
      var mob = (Mob) type.create(test.getLevel(), EntitySpawnReason.EVENT);
      Quests.onKill(p, mob);
    }
    turnIn(test, p, d, q);
  }

  static void supply(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 3);
    var d = npc(test, p, 2, 0);
    var q = offerAndAccept(test, p, d, "supply");
    if (q == null) return;
    var o = q.objectives.getFirst();
    var session = Dialogue.open(p, d, true);
    int hand = find(session, T.key("I brought what you asked for."));
    check(hand >= 0 && session.view.options().get(hand).locked(), "With empty hands the delivery option is locked");
    check(pick(p, session, hand) == Result.LOCKED && o.progress == 0, "and choosing it anyway does nothing");
    var item = Quests.itemOf(o.key);
    p.getInventory().add(new ItemStack(item, 3));
    session = Dialogue.open(p, d, true);
    check(say(p, session, "I brought what you asked for.") == Result.OK && o.progress == 3 && Quests.count(p, o.key) == 0, "A delivery may come in parts");
    p.getInventory().add(new ItemStack(item, o.goal));
    session = Dialogue.open(p, d, true);
    check(say(p, session, "I brought what you asked for.") == Result.OK && o.done() && Quests.count(p, o.key) == 3, "Only what is still owed is taken");
    p.getInventory().clearContent();
    turnIn(test, p, d, q);
  }

  static void amends(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 2);
    var d = npc(test, p, 1, 0);
    var brain = WorldBrain.get(test.getLevel());
    brain.setGrudge(p.getUUID(), "t", 1, 20, 0);
    check(DialogueQuests.weights(p, d).containsKey("amends"), "A grudge makes amends a fitting family");
    var q = DialogueQuests.offer(p, d, "amends");
    check(q != null, "Amends are offered");
    if (q == null) return;
    Quests.accept(p, q);
    p.getInventory().add(new ItemStack(Foundry.item("silver_ingot"), 64));
    var session = Dialogue.open(p, d, true);
    check(say(p, session, "I brought what you asked for.") == Result.OK && q.state == State.ACTIVE, "The tribute is the first half");
    session = Dialogue.open(p, d, true);
    check(say(p, session, "I came here to say that I am sorry.") == Result.OK && q.state == State.READY, "and the apology, said on the screen, the second");
    int before = brain.grudge(p.getUUID(), 1);
    turnIn(test, p, d, q);
    check(brain.grudge(p.getUUID(), 1) < before, "Amends lower the grudge");
  }

  static void hunt(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    Nemesis.data(s).reset();
    var p = player(test, 25, 1);
    var d = npc(test, p, 0, 4);
    var data = Nemesis.data(s);
    // a rival of the right size: the generator only offers a target within reach
    int enemy = 1;
    Nemesis.ensureSeeded(data, enemy, 0);
    for (int f = 0; f < WorldBrain.F; f++) {
      Nemesis.ensureSeeded(data, f, 0);
      for (var n : data.fac[f]) n.state = NemesisData.State.EXILED;
    }
    check(DialogueQuests.target(p, d) == null && !DialogueQuests.weights(p, d).containsKey("hunt"), "No Nemesis within reach, no hunt");
    NemesisData.Rec mark = null;
    for (var n : data.fac[enemy]) {
      n.state = NemesisData.State.ALIVE;
      if (Quests.reachable(Nemesis.power(n), Quests.playerPower(p))) {
        mark = n;
        break;
      }
      n.state = NemesisData.State.EXILED;
    }
    check(mark != null, "A wolf of a reachable rank exists");
    if (mark == null) return;
    check(DialogueQuests.target(p, d) == mark, "The Nemesis data supplies the target");
    var q = DialogueQuests.offer(p, d, "hunt");
    check(q != null && mark.id.toString().equals(q.param("target")), "The hunt names it");
    if (q == null) return;
    Quests.accept(p, q);
    var b = book(test, p);
    double x = p.getX(), y = p.getY(), z = p.getZ();
    q.param("x", Integer.toString((int) x + 200));
    q.param("z", Integer.toString((int) z + 200));
    DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    check(mark.entity == null, "Far from the place nothing appears");
    for (int cx = -3; cx <= 3; cx++) for (int cz = -3; cz <= 3; cz++) test.getLevel().getChunk(((int) x >> 4) + cx, ((int) z >> 4) + cz);
    q.param("x", Integer.toString((int) x + 3));
    q.param("z", Integer.toString((int) z + 3));
    DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    check(mark.entity != null, "Close to it the Nemesis takes a body");
    if (mark.entity == null) return;
    var body = test.getLevel().getEntity(mark.entity);
    check(body instanceof Mob m && mark.id.toString().equals(m.getPersistentData().getStringOr("noctisNemesis", "")), "The body is linked to the record");
    Nemesis.playerWon(data, mark, p.getUUID(), p.getPlainTextName(), 0, 0, 0);
    Quests.DEAD.clear();
    Quests.onNemesisDead(s, mark.id, p.getUUID(), Quests.clock(s));
    if (body != null) body.discard();
    p.snapTo(x, y, z, 0, 0);
    turnIn(test, p, d, q);
  }

  static void relic(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 30, 1);
    var d = npc(test, p, 0, 3);
    var brain = WorldBrain.get(test.getLevel());
    brain.adjustEsteem(p.getUUID(), "t", 0, 30, 0);
    Noctis.put(p, "trials", 3);
    Noctis.put(p, "wins", 7);
    var q = DialogueQuests.offer(p, d, "relic");
    check(q != null, "A relic is offered to a player of tier two");
    if (q == null) return;
    Quests.accept(p, q);
    var b = book(test, p);
    int x = (int) Math.floor(p.getX()) + 2, z = (int) Math.floor(p.getZ()) + 2;
    // DialogueQuests.ground() answers null for a chunk that is not loaded, and the neighbouring chunk loads asynchronously: under load the relic was not laid in time.
    test.getLevel().getChunk(x >> 4, z >> 4);
    q.param("x", Integer.toString(x));
    q.param("z", Integer.toString(z));
    for (var o : q.objectives) o.at(o.dim, x, 0, z, o.radius);
    var reach = q.objectives.getFirst();
    Quests.progress(s, p, b, q, reach, reach.goal, Quests.clock(s));
    DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    var key = q.objectives.get(1).key;
    var found = test.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(x - 4, -64, z - 4, x + 4, 320, z + 4), e -> Quests.idOf(e.getItem()).equals(key));
    check(found.size() == 1, "The relic lies at the place when the player gets there");
    DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
    check(test.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(x - 4, -64, z - 4, x + 4, 320, z + 4), e -> Quests.idOf(e.getItem()).equals(key)).size() == 1, "and only once");
    if (found.isEmpty()) return;
    var stack = found.getFirst().getItem().copy();
    found.getFirst().discard();
    Quests.onPickup(p, stack, 1);
    p.getInventory().add(stack);
    turnIn(test, p, d, q);
    check(Quests.count(p, key) == 0, "The relic is handed over at the turn-in");
  }

  static void funeral(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    Nemesis.data(s).reset();
    var p = player(test, 20, 1);
    var d = npc(test, p, 0, 3);
    check(DialogueQuests.offer(p, d, "funeral") == null, "No funeral while nobody of the house has died");
    var data = Nemesis.data(s);
    Nemesis.ensureSeeded(data, 0, 0);
    var dead = data.fac[0].getFirst();
    Nemesis.kill(data, dead, 100, 4, "");
    Quests.DEAD.clear();
    var q = DialogueQuests.offer(p, d, "funeral");
    check(q != null && dead.name.equals(q.param("deadName")), "A death in the house makes a funeral, with the name of the dead");
  }

  // ------------------------------------------------------------------ the Journal

  static void journal(GameTestHelper test) {
    var s = test.getLevel().getServer();
    QuestData.of(s).reset();
    var p = player(test, 20, 1);
    var d = npc(test, p, 0, 1);
    var q = DialogueQuests.offer(p, d, "cull");
    check(q != null, "A cull for the Journal");
    if (q == null) return;
    check(Journals.build(p, false).entries().isEmpty(), "An offer that was not accepted is not in the Journal");
    Quests.accept(p, q);
    var j = Journals.build(p, true);
    check(j.entries().size() == 1 && j.entries().getFirst().state() == State.ACTIVE.ordinal(), "An accepted quest is");
    var e = j.entries().getFirst();
    check(key(e.story()).startsWith("noctis.quest.cull.house.premise.") && e.goals().size() == 1 && e.goals().getFirst().active() && e.ticksLeft() > 0, "with its story, its objective and its deadline");
    check(!Journals.tracker(p).shown(), "Nothing is pinned yet");
    Journals.act(p, JournalAct.PIN, q.id.toString());
    var t = Journals.tracker(p);
    check(t.shown() && t.goal() == q.objectives.getFirst().goal && !t.ready(), "Pinning shows it on the tracker");
    Journals.act(p, JournalAct.PIN, q.id.toString());
    check(!Journals.tracker(p).shown(), "Pinning again unpins");
    var other = player(test, 20, 1);
    Journals.act(other, JournalAct.ABANDON, q.id.toString());
    check(q.state == State.ACTIVE, "Another player cannot abandon it");
    Journals.act(p, JournalAct.ABANDON, "not-a-uuid");
    Journals.act(p, 99, q.id.toString());
    check(q.state == State.ACTIVE, "Garbage from a client changes nothing");
    Journals.act(p, JournalAct.PIN, q.id.toString());
    Journals.act(p, JournalAct.ABANDON, q.id.toString());
    check(q.state == State.ABANDONED && book(test, p).pinned.isEmpty(), "Abandoning from the Journal ends it and unpins it");
    j = Journals.build(p, false);
    check(j.entries().size() == 1 && key(j.entries().getFirst().outcome()).contains(".abandon."), "It moves to the finished quests with its abandon line");
    Journals.act(p, JournalAct.ABANDON, q.id.toString());
    check(q.state == State.ABANDONED, "A finished quest cannot be abandoned again");
    Quests.decide(p, null, "t.node", "noctis.dlg.bellamy_1.start.o1", Weight.MAJOR);
    j = Journals.build(p, false);
    check(j.made().size() == 1 && key(j.made().getFirst().text()).equals("noctis.dlg.bellamy_1.start.o1"), "A major decision is in the choices tab");
  }

  // ------------------------------------------------------------------ the save

  static void persistence() {
    var d = new QuestData();
    var id = java.util.UUID.randomUUID();
    var b = d.book(id, "t", 0);
    b.seen.add("bellamy_1");
    b.taken.add("bellamy_1.start.4");
    b.heard.add("bellamy_cellar");
    b.resume.put("bellamy_2", "crate");
    b.pinned = id.toString();
    d.cast.put("bellamy", id);
    var back = QuestData.fromTag(QuestData.toTag(d));
    var r = back.get(id);
    check(r != null && r.seen.contains("bellamy_1") && r.taken.contains("bellamy_1.start.4") && r.heard.contains("bellamy_cellar"), "Seen scenes, paid options and rumours survive a save");
    check(r != null && "crate".equals(r.resume.get("bellamy_2")) && r.pinned.equals(id.toString()), "So do the place in an unfinished scene and the pinned quest");
    check(id.equals(back.cast.get("bellamy")), "And who became whom");
  }
}
