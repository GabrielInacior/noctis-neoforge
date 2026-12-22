package br.noctis;

import br.noctis.DialogueScripts.Script;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.Items;

/**
 * The campaign spine (docs/LORE.md, "Story depth round"): the data loads, every thread can be walked from its first step to its
 * last by setting the flags the scenes set, each of the three pacts is carried through the acts in order, every one of the five
 * endings is offered in exactly the right state, the scenes really open through the story driver and are spaced, the Chronicle is
 * written from stored history and stays inside its bounds, and the whole story fits in the bounded save. It runs on the server only.
 */
final class StoryTest {
  private StoryTest() {}

  static void check(boolean ok, String message) {
    DialogueTest.check(ok, "[story] " + message);
  }

  static void run(GameTestHelper test, ServerPlayer unused) {
    var s = test.getLevel().getServer();
    DialogueTest.FAILED.clear();
    DialogueTest.checks = 0;
    try {
      Quests.enabledOverride = true;
      Story.hereOverride = true;
      SceneTalk.reachableOverride = true;
      QuestData.of(s).reset();
      data();
      for (int pact = 1; pact <= 3; pact++) campaign(test, pact);
      endings(test);
      driver(test);
      chronicle(test);
      bounds(test);
      prologue(test);
      guidance(test);
      realms(test);
      echoes(test);
    } catch (RuntimeException e) {
      check(false, "The story test threw " + e);
      DialogueTest.LOG.error("[StoryTest] exception", e);
    } finally {
      Story.hereOverride = null;
      SceneTalk.reachableOverride = null;
      SceneTalk.SESSIONS.clear();
      Quests.enabledOverride = null;
      QuestData.of(s).reset();
      WorldBrain.get(s).reset();
    }
    DialogueTest.LOG.info("[StoryTest] {} checks, {} failed", DialogueTest.checks, DialogueTest.FAILED.size());
    test.assertTrue(DialogueTest.FAILED.isEmpty(), DialogueTest.FAILED.size() + " story checks failed, first: " + (DialogueTest.FAILED.isEmpty() ? "" : DialogueTest.FAILED.getFirst()));
  }

  // ------------------------------------------------------------------ helpers

  static ServerPlayer player(GameTestHelper test, int level, int pact) {
    var p = DialogueTest.player(test, level, pact);
    SceneTalk.SESSIONS.clear();
    p.getPersistentData().remove(Story.NOW);
    return p;
  }

  static QuestData.Book book(ServerPlayer p) {
    return Quests.book(Quests.server(p), p);
  }

  static void set(ServerPlayer p, String... flags) {
    for (var f : flags) Quests.setFlag(book(p), f);
  }

  static void seen(ServerPlayer p, String... ids) {
    for (var id : ids) book(p).seen.add(id);
  }

  static boolean offers(ServerPlayer p, String id) {
    Story.sync(p);
    for (var sc : Story.eligible(p)) if (sc.id().equals(id)) return true;
    return false;
  }

  static int step(ServerPlayer p, String thread) {
    Story.sync(p);
    var at = Story.progress(p).get(thread);
    return at == null ? -1 : at;
  }

  /** Plays a scene through the same calls a client's clicks make, taking the first option whose text key ends with the given suffixes in order. */
  static void play(ServerPlayer p, String scene, String... picks) {
    var sc = DialogueScripts.get(scene);
    check(sc != null, "scene " + scene + " exists");
    if (sc == null) return;
    SceneTalk.SESSIONS.clear();
    check(Story.open(p, sc), "scene " + scene + " opens");
    for (var pick : picks) {
      var session = SceneTalk.SESSIONS.get(p.getUUID());
      if (session == null) break;
      int at = -1;
      var options = session.view.options();
      for (int i = 0; i < options.size(); i++) if (DialogueTest.key(options.get(i).text()).endsWith(pick)) at = i;
      check(at >= 0, scene + ": option " + pick + " is on screen");
      if (at < 0) return;
      SceneTalk.choose(p, session.id, session.step, at, true);
    }
    SceneTalk.SESSIONS.clear();
  }

  // ------------------------------------------------------------------ the data

  static void data() {
    var threads = Story.threads();
    check(threads.size() >= 16, "sixteen threads or more load: " + threads.size());
    int steps = 0;
    for (var t : threads) {
      steps += t.steps().size();
      check(!t.steps().isEmpty(), "thread " + t.id() + " has steps");
      for (var c : t.start()) check(!c.isBlank(), "thread " + t.id() + " has a start condition");
    }
    check(steps >= 55, "the threads have at least 55 steps: " + steps);
    check(Story.chronicleTable().size() >= 90, "the Chronicle table has 90 lines or more: " + Story.chronicleTable().size());
    for (var who : List.of("echo", "hallam", "isbet", "odile", "wilf", "tansy", "seraphine", "edmund", "scribe", "drunk")) check(Story.name(who) != null, "story name for " + who);
    check(Dialogue.isResident("lucan") && !Dialogue.isResident("seraphine") && !Dialogue.isResident(""), "residents are told from guests");
    // every scene the story delivers is a compiled scene with a start, a name for each voice, and a place that exists
    int delivered = 0;
    for (var sc : Story.delivered()) {
      delivered++;
      var who = sc.tag("char:").isEmpty() ? sc.speaker() : sc.tag("char:");
      if (!who.isEmpty() && !who.equals("narrator") && !who.equals("npc")) {
        var name = Dialogue.characterName(who);
        check(!(name.getContents() instanceof net.minecraft.network.chat.contents.PlainTextContents.LiteralContents), "scene " + sc.id() + ": " + who + " has a real name");
      }
    }
    check(delivered >= 70, "the story delivers 70 scenes or more: " + delivered);
  }

  // ------------------------------------------------------------------ a pact through the acts

  static final String[] HOUSE = {"", "chv", "chw", "chh"};
  static final String[] LORD = {"", "vampire", "werewolf", "hunter"};

  static void campaign(GameTestHelper test, int pact) {
    var p = player(test, 60, pact);
    String pre = HOUSE[pact];
    // Act I: sworn, the Vow in the Hall, then the House
    check(offers(p, "w_vow_" + LORD[pact]), LORD[pact] + ": the Vow is offered once sworn");
    check(step(p, "first_light") == 1, LORD[pact] + ": first_light waits for the Vow");
    play(p, "w_vow_" + LORD[pact], ".o1");
    check(book(p).flags.contains("vow_remember") && book(p).seen.contains("w_vow_" + LORD[pact]), LORD[pact] + ": the Vow is taken and recorded");
    check(!offers(p, "w_vow_" + LORD[pact]), "a Vow is offered once");
    check(step(p, "first_light") == 2, "first_light waits for the House after the Vow");
    seen(p, pre + "_1", pre + "_2");
    check(step(p, "first_light") == 3, "first_light is done once the House has taught its rule");
    // the chain's guests are delivered by the driver, in order
    if (pact == 1) {
      check(offers(p, "chv_3") && !offers(p, "chv_4"), "vampire: Seraphine comes before Edmund");
      seen(p, "chv_3");
      check(offers(p, "chv_4"), "vampire: Edmund Pike follows");
      seen(p, "chv_4");
      set(p, "chv_accounted");
      seen(p, "chv_5");
      set(p, "vamp_ending_throne", "vamp_chain_done");
      seen(p, "chv_7");
      check(offers(p, "chv_8a") || book(p).flags.contains("vamp_chain_done"), "vampire: the aftermath is reachable");
      check(step(p, "house_vampire") == 6, "vampire thread is done: " + step(p, "house_vampire"));
    } else if (pact == 2) {
      check(offers(p, "chw_3") && !offers(p, "chw_4"), "wolf: Ulfgar comes before Maelis");
      seen(p, "chw_3");
      check(offers(p, "chw_4"), "wolf: Maelis Dusk follows");
      seen(p, "chw_4");
      set(p, "chw_judged", "chw_reckoned", "wolf_chain_done");
      check(step(p, "house_wolf") == 6, "wolf thread is done: " + step(p, "house_wolf"));
    } else {
      seen(p, "chh_3");
      check(offers(p, "chh_4"), "hunter: Tomas Calloway is delivered");
      seen(p, "chh_4", "chh_5");
      set(p, "chh_testified", "hunt_chain_done");
      check(step(p, "house_hunter") == 6, "hunter thread is done: " + step(p, "house_hunter"));
    }
    // Act II to III: the Tesserae, the three Panes and the lampwright
    var lines = Bloodline.linesOf(pact);
    check(!offers(p, "w_pane_1"), "no Pane before a Tessera");
    Compact.set(p, lines[0], Compact.SLAIN);
    check(offers(p, "w_pane_1") && !offers(p, "w_pane_2"), "one Tessera opens the first Pane only");
    check(book(p).flags.contains("story_major_slain"), "the way of the Tesserae is read: slain");
    Compact.set(p, lines[1], Compact.STOLEN);
    Compact.set(p, lines[2], Compact.STOLEN);
    check(offers(p, "w_pane_3") && book(p).flags.contains("story_major_stolen"), "three Tesserae open the third Pane, and the majority turns to stolen");
    seen(p, "w_pane_1");
    set(p, "w_pane_1");
    check(offers(p, "w_hallam_1"), "Hallam Wick is offered once the first Pane is seen");
    check(step(p, "pane") == 1, "pane thread waits for Hallam");
    play(p, "w_hallam_1", ".o1", ".o1");
    check(book(p).flags.contains("w_hallam_asked") && book(p).heard.contains("lampwright_asks"), "Hallam asks for the registers and the rumour spreads");
    check(offers(p, "reg_1"), "the Register of Lamps is offered");
    // the deduction: a wrong answer gives the false name, the right ones the true name
    var wrong = player(test, 60, pact);
    set(wrong, "w_hallam_asked");
    play(wrong, "w_hallam_2", ".o1", ".o1", ".o2", ".o1");
    check(book(wrong).flags.contains("w_name_false") && !book(wrong).flags.contains("w_name_true"), "a wrong answer in the third question gives a false name");
    play(p, "w_hallam_2", ".o1", ".o1", ".o1", ".o1");
    check(book(p).flags.contains("w_name_true"), "three right answers give the true name");
    check(step(p, "pane") == 4, "pane thread is done");
    // the Register: three ways in, three ways out
    set(p, "reg_in");
    play(p, "reg_2", ".o1", ".o1", ".o1");
    check(book(p).flags.contains("w_register_read"), "page eleven is read");
    check(book(p).flags.contains("reg_copied"), "and copied");
    // Act III: the Witness Road, the trials
    set(p, "w_pane_2");
    check(offers(p, "w_hallam_3"), "Hallam lends the lamp to a true name");
    play(p, "w_hallam_3", ".o1");
    check(book(p).flags.contains("w_lamp_given"), "the lamp is given");
    check(offers(p, "w_trial_over") && offers(p, "w_trial_limiar") && offers(p, "w_trial_gehena") && offers(p, "hos_1"), "the three trials and the hospice night are open");
    play(p, "w_trial_over", ".o3");
    check(book(p).flags.contains("w_enough_over") && book(p).flags.contains("w_shard_over"), "enough at the hospice");
    play(p, "w_trial_limiar", ".o2");
    check(book(p).flags.contains("w_excess_limiar") && book(p).flags.contains("w_shard_limiar"), "excess in the Limiar");
    play(p, "w_trial_gehena", ".o1");
    Story.sync(p);
    check(book(p).flags.contains("w_enough_gehena") && book(p).flags.contains("story_enough_2"), "enough in Gehena, and enough twice");
    check(offers(p, "w_hallam_4"), "Hallam waits for the three flames");
    play(p, "w_hallam_4", ".o1");
    check(step(p, "witness_road") == 5, "witness_road is done");
    check(offers(p, "turn_gehena") && offers(p, "turn_dawn") && offers(p, "turn_compact"), "the Reckonings are due");
    // Act VI: the Corona
    for (int i = 3; i < lines.length; i++) Compact.set(p, lines[i], Compact.GIVEN);
    Noctis.data(p).putInt(Verdict.ENDING, 1);
    check(offers(p, "w_testimony_a") && !offers(p, "w_testimony_b"), "a true name hears the whole testimony");
    play(p, "w_testimony_a", ".o2", ".o1", ".o1");
    check(book(p).flags.contains("w_testimony_heard") && book(p).flags.contains("w_stance_reign"), "and states a stance");
    set(wrong, "story_corona");
    Noctis.data(wrong).putInt(Verdict.ENDING, 2);
    check(offers(wrong, "w_testimony_b") && !offers(wrong, "w_testimony_a"), "a false name hears the veiled testimony");
  }

  // ------------------------------------------------------------------ the five endings

  static void endings(GameTestHelper test) {
    String[] ids = {"w_end_tyrant", "w_end_hidden", "w_end_concord", "w_end_release", "w_end_mend"};
    for (int k = 0; k < 5; k++) {
      var p = player(test, 90, 1);
      switch (k) {
        case 0, 1, 2 -> {
          set(p, "vault_reign");
          Noctis.data(p).putInt(Verdict.ENDING, k + 1);
        }
        case 3 -> {
          set(p, "vault_release");
          Noctis.data(p).putInt(Verdict.ENDING, 3);
        }
        default -> {
          set(p, "vault_mend");
          Noctis.data(p).putInt(Verdict.ENDING, 3);
        }
      }
      for (int j = 0; j < 5; j++) check(offers(p, ids[j]) == (j == k), "ending " + k + ": only " + ids[k] + " is offered, not " + ids[j]);
      var stack = new ArrayList<net.minecraft.world.item.ItemStack>();
      play(p, ids[k], ".o2");
      for (int i = 0; i < p.getInventory().getContainerSize(); i++) if (p.getInventory().getItem(i).is(Items.WRITTEN_BOOK)) stack.add(p.getInventory().getItem(i));
      check(stack.size() == 1, ids[k] + " gives the Chronicle: " + stack.size());
      check(book(p).flags.contains("w_chronicle_read") && book(p).seen.contains(ids[k]), ids[k] + " is recorded");
      check(step(p, "door") >= 0, "the door thread shows");
    }
    // a player who has done nothing is offered no ending
    var none = player(test, 90, 1);
    for (var id : ids) check(!offers(none, id), "no ending without a deed: " + id);
  }

  // ------------------------------------------------------------------ the driver

  static void driver(GameTestHelper test) {
    var p = player(test, 60, 1);
    var now = p.level().getGameTime();
    p.tickCount = 600;
    check(Story.step(p, now), "the driver opens a scene when the player is calm");
    check(SceneTalk.SESSIONS.containsKey(p.getUUID()), "and a session is open");
    var open = SceneTalk.SESSIONS.get(p.getUUID()).sc;
    check(open != null, "the scene had a script");
    // the player walks away from it: the next waits a good while; a finished scene waits for the gap
    SceneTalk.close(p);
    long left = p.getPersistentData().getLongOr(Story.NOW, 0L);
    check(left >= now + Story.LEFT, "a scene left unfinished is not pressed again at once: " + left);
    check(!Story.step(p, now + 10), "no second scene inside the wait");
    check(Story.step(p, left + 5), "after the wait one more comes");
    SceneTalk.SESSIONS.clear();
    // not while the player is busy talking to somebody else
    p.getPersistentData().remove(Story.NOW);
    Dialogue.SESSIONS.put(p.getUUID(), null);
    check(!Story.step(p, now), "no scene while another conversation is open");
    Dialogue.SESSIONS.remove(p.getUUID());
    // the places: with no settlement near, nothing delivers (the override says the player is somewhere; remove it)
    Story.hereOverride = null;
    p.getPersistentData().remove(Story.NOW);
    check(Story.eligible(p).stream().noneMatch(sc -> sc.tag("where:").startsWith("site:")), "no site scene opens away from the site");
    Story.hereOverride = true;
    // the realm effect shifts how two realms regard each other, the Chronicle effect gives a book
    var brain = WorldBrain.get(test.getLevel());
    int before = brain.relation(WorldBrain.faction("vesper"), WorldBrain.faction("dawn"));
    Story.effect(p, "realm:vesper:dawn:-9");
    check(brain.relation(WorldBrain.faction("vesper"), WorldBrain.faction("dawn")) < before, "realm:vesper:dawn:-9 lowers the relation");
    Story.effect(p, "chronicle");
    boolean got = false;
    for (int i = 0; i < p.getInventory().getContainerSize(); i++) got |= p.getInventory().getItem(i).is(Items.WRITTEN_BOOK);
    check(got, "the chronicle effect gives a written book");
  }

  // ------------------------------------------------------------------ the Chronicle

  static int titles(net.minecraft.world.item.ItemStack stack) {
    var content = stack.get(DataComponents.WRITTEN_BOOK_CONTENT);
    return content == null ? -1 : content.pages().size();
  }

  static void chronicle(GameTestHelper test) {
    var p = player(test, 90, 1);
    var empty = Story.chronicle(p);
    int small = titles(empty);
    check(small >= 3 && small <= 12, "a Chronicle of an empty history is short: " + small);
    // every line of the table, all at once: the book stays inside its page budget, each page inside its length
    for (var c : Story.chronicleTable()) for (var alt : c.when().split("\\|")) if (alt.startsWith("flag:")) set(p, alt.substring(5));
    var book = Story.chronicle(p);
    int pages = titles(book);
    check(pages > small && pages <= Story.MAX_PAGES, "a full Chronicle fits its budget: " + pages + " pages");
    for (var page : book.get(DataComponents.WRITTEN_BOOK_CONTENT).pages()) {
      var text = page.raw().getString();
      check(text.length() < 640, "a Chronicle page is short enough to read: " + text.length());
    }
    // what the player did is what is written: a flag changes the book, deterministically
    var a = player(test, 90, 2);
    var b = player(test, 90, 2);
    set(a, "lb_burned");
    var first = Story.chronicle(a).get(DataComponents.WRITTEN_BOOK_CONTENT).pages().toString();
    check(first.equals(Story.chronicle(a).get(DataComponents.WRITTEN_BOOK_CONTENT).pages().toString()), "the Chronicle is deterministic");
    check(!first.equals(Story.chronicle(b).get(DataComponents.WRITTEN_BOOK_CONTENT).pages().toString()), "and it tells what was done");
    check(first.contains("noctis.story.chron.lb_burned"), "the sentence for the burned ferry is in it");
    // the keys it uses all exist in the compiled data
    check(first.contains("noctis.story.ui.chron_cover") && first.contains("noctis.story.ui.chron_tess"), "the cover and the Corona page are there");
  }

  // ------------------------------------------------------------------ the first hour

  /** Answers the open conversation with the option whose text key ends with the suffix. */
  static void answer(ServerPlayer p, String suffix) {
    var session = SceneTalk.SESSIONS.get(p.getUUID());
    check(session != null, "a conversation is open for " + suffix);
    if (session == null) return;
    var options = session.view.options();
    int at = -1;
    for (int i = 0; i < options.size(); i++) if (DialogueTest.key(options.get(i).text()).endsWith(suffix)) at = i;
    check(at >= 0, "option " + suffix + " is on screen in " + session.sc.id());
    if (at >= 0 && SceneTalk.choose(p, session.id, session.step, at, true) == Dialogue.Result.CONFIRM) SceneTalk.choose(p, session.id, session.step, at, true);
  }

  /** Cuts down every wave of the running trial. */
  static void slay(GameTestHelper test, ServerPlayer p) {
    for (int i = 0; i < 12 && Trials.running(p); i++) {
      for (var id : Trials.RUNS.get(p.getUUID()).foes) {
        var e = test.getLevel().getEntity(id);
        if (e != null) e.discard();
      }
      Trials.tick(p, p.level().getGameTime());
    }
  }

  static void prologue(GameTestHelper test) {
    var p = player(test, 1, 0);
    Prologue.STATES.clear();
    long now = p.level().getGameTime();
    Prologue.begin(p);
    check(Prologue.stage(p) == Prologue.OMEN, "the bell begins");
    Prologue.tick(p, now);
    Prologue.tick(p, now + 80);
    Prologue.tick(p, now + 170);
    check(Prologue.stage(p) == Prologue.MEETING, "Wenna arrives: stage " + Prologue.stage(p));
    var mentor = Prologue.state(p).mentor;
    check(mentor != null && mentor.isAlive() && mentor.entityTags().contains(Prologue.MENTOR), "the warden stands there");
    check(Guidance.compute(p) != null && Guidance.compute(p).key().startsWith("prologue."), "the guide points at the prologue");
    Prologue.tick(p, now + 260);
    answer(p, ".o2");
    SceneTalk.SESSIONS.clear();
    check(Prologue.seen(p, "pro_1"), "the first words are heard");
    Prologue.tick(p, now + 270);
    check(Prologue.stage(p) == Prologue.HUNT && Trials.running(p), "the first hunt rises");
    slay(test, p);
    check(Trials.won(p, "prologue"), "the Unremembered fall");
    Prologue.tick(p, now + 280);
    check(Prologue.stage(p) == Prologue.CHOICE, "then the choice");
    Prologue.tick(p, now + 1000);
    answer(p, ".o1");
    answer(p, ".o1");
    SceneTalk.SESSIONS.clear();
    check(Prologue.seen(p, "pro_2"), "she explains");
    Prologue.tick(p, now + 1010);
    answer(p, ".o1");
    SceneTalk.SESSIONS.clear();
    check(book(p).flags.contains("prologue_vampire"), "the blood is chosen");
    check(Quests.count(p, "noctis:calice") == 1, "and the chalice is in the hand");
    Prologue.tick(p, now + 1020);
    check(Prologue.stage(p) == Prologue.DONE && !mentor.isAlive(), "she leaves");
    var next = Guidance.compute(p);
    check(next != null && next.key().equals("take.vampire"), "the guide says to use the chalice");
    Noctis.put(p, "path", 1);
    check(Guidance.compute(p).key().startsWith("first_light."), "a pact starts the first thread");
    // "none yet": she goes, and the guide asks for a relic
    var shy = player(test, 1, 0);
    Prologue.begin(shy);
    Noctis.put(shy, Prologue.STAGE, Prologue.CHOICE);
    Quests.book(Quests.server(shy), shy).seen.add("pro_3");
    Prologue.tick(shy, now);
    Prologue.tick(shy, now + 10);
    check(Prologue.stage(shy) == Prologue.DONE && Guidance.compute(shy).key().equals("take.any"), "declining ends it");
    // a player who already has a pact is never stopped on the road
    var sworn = player(test, 20, 2);
    Noctis.put(sworn, Prologue.STAGE, Prologue.WAITING);
    Prologue.tick(sworn, now);
    check(Prologue.stage(sworn) == Prologue.DONE, "no prologue for the sworn");
    Prologue.STATES.clear();
  }

  // ------------------------------------------------------------------ the guide

  static void guidance(GameTestHelper test) {
    var p = player(test, 60, 1);
    var n = Guidance.refresh(p);
    check(n != null && n.key().equals("first_light.vow"), "the Vow is next: " + (n == null ? "nothing" : n.key()));
    var state = Guidance.decorate(p, AtlasNet.State.none());
    check(state.follows().contains(Guidance.ID) && state.quests().stream().anyMatch(q -> q.id().equals(Guidance.ID)), "the Atlas carries the guide");
    check(Journals.tracker(p).shown(), "and the HUD line shows it when nothing is pinned");
    Guidance.toggle(p);
    check(!Guidance.decorate(p, AtlasNet.State.none()).follows().contains(Guidance.ID) && !Journals.tracker(p).shown(), "the follow key puts it away");
    Guidance.toggle(p);
    check(Story.chapters(p).stream().anyMatch(c -> c.lines().stream().anyMatch(l -> DialogueTest.key(l).equals(DialogueTest.key(T.tr("Where: %s", ""))))), "the Journal says where");
    var realm = player(test, 10, 1);
    set(realm, "w_shard_limiar");
    check(Guidance.level("realm:gehena@55") == 55 && Guidance.place("realm:gehena@55").equals("realm:gehena"), "a step may ask for a Blood Level");
    for (var t : Story.threads()) for (var st : t.steps()) check(!st.where().isBlank(), "a place for " + t.id() + "." + st.id());
    check(Guidance.compass(0, -10).equals("north") && Guidance.compass(10, 0).equals("east") && Guidance.compass(-10, 10).equals("southwest"), "the winds");
  }

  // ------------------------------------------------------------------ the two realms

  static void realms(GameTestHelper test) {
    var p = player(test, 60, 1);
    set(p, "w_shard_limiar", "w_shard_gehena", "w_word_known");
    check(offers(p, "lim_1") && !offers(p, "lim_2"), "the Drowned Names begin");
    play(p, "lim_1", ".o1");
    check(!offers(p, "lim_1b"), "no glass, no scene");
    p.getInventory().add(new net.minecraft.world.item.ItemStack(Items.AMETHYST_SHARD, 4));
    check(offers(p, "lim_1b"), "the glass is carried");
    play(p, "lim_1b", ".o1");
    check(book(p).flags.contains("lim_glass") && Quests.count(p, "minecraft:amethyst_shard") == 0, "and given");
    play(p, "lim_2", ".o1");
    check(Noctis.data(p).getStringOr(Trials.PENDING, "").equals("lim_vigil") && !Trials.running(p), "the vigil waits for the Limiar");
    Trials.start(p, Trials.all().get("lim_vigil"), p.blockPosition());
    slay(test, p);
    check(Trials.won(p, "lim_vigil"), "the ford is held");
    play(p, "lim_3", ".o1");
    play(p, "lim_4", ".o2");
    check(book(p).flags.contains("lim_refused") && !offers(p, "lim_5"), "the toll is settled, her voice is not heard yet");
    set(p, "w_testimony_heard");
    check(offers(p, "lim_5"), "then the last question");
    play(p, "lim_5", ".o1");
    check(step(p, "last_crossing") == 7, "the Drowned Names end: " + step(p, "last_crossing"));
    // Gehena
    check(offers(p, "cradle_1"), "the Cradle opens");
    play(p, "cradle_1", ".o2");
    play(p, "crd_2", ".o1");
    check(book(p).flags.contains("crd_found"), "the forged name is found");
    play(p, "crd_3", ".o1");
    Trials.start(p, Trials.all().get("crd_collectors"), p.blockPosition());
    slay(test, p);
    check(Trials.won(p, "crd_collectors"), "the road is held");
    p.getInventory().add(new net.minecraft.world.item.ItemStack(Items.GOLDEN_APPLE));
    play(p, "crd_4", ".o1");
    play(p, "crd_5", ".o1");
    play(p, "crd_6", ".o1");
    check(step(p, "cradle") == 6, "the Donor's Paper ends: " + step(p, "cradle"));
    check(Story.chronicle(p).get(DataComponents.WRITTEN_BOOK_CONTENT).pages().toString().contains("noctis.story.chron.crd_burned"), "and the Chronicle tells it");
    Trials.stop(p);
    Noctis.data(p).remove(Trials.PENDING);
  }

  // ------------------------------------------------------------------ the echoes

  static void echoes(GameTestHelper test) {
    var p = player(test, 30, 1);
    check(Echoes.regard(p, 2) == 0 && Echoes.remark(p, 2, new java.util.Random(1)) == null, "nothing to remember yet");
    int good = 0;
    for (var e : Story.echoes()) if (e.owner().equals("dawn") && e.valence() > 0 && good < 3) {
      set(p, e.flag());
      good++;
    }
    check(good > 0 && Echoes.regard(p, 2) == good && Echoes.remark(p, 2, new java.util.Random(1)) != null, "the Order remembers");
    check(Story.echoes().size() >= 200, "two hundred choices have an echo: " + Story.echoes().size());
  }

  // ------------------------------------------------------------------ bounds

  static void bounds(GameTestHelper test) {
    var p = player(test, 90, 1);
    // every flag the story data reads, and every Journal chapter at once
    for (var t : Story.threads()) {
      for (var c : t.start()) for (var alt : c.split("\\|")) if (alt.startsWith("flag:")) set(p, alt.substring(5));
      for (var st : t.steps()) for (var c : st.done()) for (var alt : c.split("\\|")) if (alt.startsWith("flag:")) set(p, alt.substring(5));
    }
    for (var sc : Story.delivered()) {
      for (var n : sc.nodes().values()) for (var o : n.options()) for (var e : o.effects()) if (e.startsWith("flag:")) set(p, e.substring(5));
    }
    check(book(p).flags.size() <= QuestData.FLAGS, "the story's flags fit the book: " + book(p).flags.size() + " of " + QuestData.FLAGS);
    var chapters = Story.chapters(p);
    check(chapters.size() <= 20 && chapters.stream().allMatch(c -> c.lines().size() <= 32), "the Journal chapters are bounded: " + chapters.size());
    var tag = QuestData.toTag(QuestData.of(Quests.server(p)));
    check(tag.toString().length() < 400_000, "the saved book stays small: " + tag.toString().length());
    check(QuestData.fromTag(tag).get(p.getUUID()).flags.size() == book(p).flags.size(), "and survives a save");
  }
}
