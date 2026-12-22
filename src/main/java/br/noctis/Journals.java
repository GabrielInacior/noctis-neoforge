package br.noctis;

import br.noctis.DialogueNet.Entry;
import br.noctis.DialogueNet.Goal;
import br.noctis.DialogueNet.Journal;
import br.noctis.DialogueNet.JournalAct;
import br.noctis.DialogueNet.Made;
import br.noctis.DialogueNet.Tracker;
import br.noctis.Quest.State;
import br.noctis.QuestData.Book;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/**
 * The server side of the Journal screen and of the HUD tracker (docs/DIALOGUE.md section 6): builds what the client draws from the
 * player's quest book and serves the two things a client may ask for, pinning a quest and abandoning one. Both are checked against
 * the book of the player who sent them.
 */
final class Journals {
  private Journals() {}

  /** The tracker last sent to each player, so it is only sent again when it changes. */
  static final Map<UUID, Tracker> LAST = new HashMap<>();

  static void act(ServerPlayer p, int action, String quest) {
    if (action == JournalAct.OPEN) {
      DialogueNet.send(p, build(p, true));
      return;
    }
    var b = Quests.peek(p);
    if (b == null) return;
    var id = NemesisData.uuid(quest);
    var q = b.find(id);
    if (q == null || !q.state.live()) return;
    switch (action) {
      // ATLAS: Pin is Follow now (up to five quests, the newest followed is the HUD focus): AtlasServer.toggle keeps b.pinned in step
      case JournalAct.PIN -> AtlasServer.toggle(Quests.server(p), p, q);
      case JournalAct.ABANDON -> {
        if (!Quests.abandon(p, q)) return;
        if (b.pinned.equals(quest)) b.pinned = "";
      }
      default -> {
        return;
      }
    }
    changed(p);
    DialogueNet.send(p, build(p, false));
  }

  /** Something in the player's book changed: the tracker follows at once. */
  static void changed(ServerPlayer p) {
    push(p);
  }

  static void tick(MinecraftServer s) {
    var data = QuestData.of(s);
    for (var p : s.getPlayerList().getPlayers()) {
      var b = data.get(p.getUUID());
      if (b == null) continue;
      if (Quests.enabled()) DialogueQuests.tickPlayer(s, p, b, Quests.clock(s));
      push(p);
    }
  }

  private static void push(ServerPlayer p) {
    if (!DialogueNet.reachable(p)) return;
    var t = tracker(p);
    if (t.equals(LAST.put(p.getUUID(), t))) return;
    DialogueNet.send(p, t);
  }

  static Tracker tracker(ServerPlayer p) {
    var b = Quests.peek(p);
    if (b == null || b.pinned.isEmpty()) return Guidance.tracker(p);
    var q = b.find(NemesisData.uuid(b.pinned));
    if (q == null || !q.state.live()) return Tracker.none();
    long now = Quests.clock(Quests.server(p));
    long left = q.deadline > 0 ? Math.max(0, q.deadline - now) / 1200 * 1200 : -1;
    var title = DialogueQuests.text(q, "title");
    var slots = DialogueQuests.slots(p, q);
    if (q.state == State.READY) return new Tracker(true, title, T.tr("Return to %s", DialogueQuests.giver(q)), 0, 0, true, -1, left, slots);
    var o = DialogueQuests.current(q);
    if (o == null) return new Tracker(true, title, Component.empty(), 0, 0, false, -1, left, slots);
    int distance = -1;
    int x = o.x(), z = o.z();
    boolean placed = o.radius > 0;
    if (!placed && o.kind == Quest.Kind.KILL_NEMESIS && !q.param("x").isEmpty()) {
      placed = true;
      x = parse(q.param("x"));
      z = parse(q.param("z"));
    }
    if (placed) distance = (int) Math.round(Math.hypot(p.getX() - x, p.getZ() - z)) / 5 * 5;
    return new Tracker(true, title, DialogueQuests.describe(q, o), o.progress, o.goal, false, distance, left, slots);
  }

  private static int parse(String s) {
    try {
      return Integer.parseInt(s);
    } catch (NumberFormatException e) {
      return 0;
    }
  }

  static Journal build(ServerPlayer p, boolean open) {
    var s = Quests.server(p);
    var b = Quests.book(s, p);
    long now = Quests.clock(s);
    var entries = new ArrayList<Entry>();
    var quests = new ArrayList<>(b.quests);
    quests.sort((a, c) -> Long.compare(c.state.finished() ? c.resolvedAt : c.acceptedAt, a.state.finished() ? a.resolvedAt : a.acceptedAt));
    for (var q : quests) {
      if (q.state == State.OFFERED) continue;
      entries.add(entry(p, q, now));
    }
    var made = new ArrayList<Made>();
    for (var d : b.decisions) made.add(new Made(d.time / Quest.DAY + 1, d.weight.ordinal(), Component.translatable(d.option), outcome(b, d)));
    java.util.Collections.reverse(made);
    return new Journal(open, b.pinned, b.conscience, Quests.conscienceName(b.conscience), entries, made, chapters(p));
  }

  private static Entry entry(ServerPlayer p, Quest q, long now) {
    var goals = new ArrayList<Goal>();
    for (var o : q.objectives) {
      var hint = q.listens(o) ? Hunt.hint(p, q, o) : null;
      var line = DialogueQuests.describe(q, o);
      goals.add(new Goal(hint == null ? line : Component.empty().append(line).append(". ").append(hint), o.progress, o.goal, q.listens(o)));
    }
    List<Component> choices = new ArrayList<>();
    for (var c : q.choices) {
      int i = c.indexOf(':');
      var option = i < 0 ? c : c.substring(i + 1);
      if (option.startsWith("noctis.dlg.")) choices.add(Component.translatable(option));
    }
    var outcome =
        switch (q.state) {
          case COMPLETED -> DialogueQuests.text(q, "done");
          case FAILED, EXPIRED -> DialogueQuests.text(q, "fail");
          case ABANDONED -> DialogueQuests.text(q, "abandon");
          default -> Component.empty();
        };
    var danger = q.state.live() ? Component.empty().append(Quests.danger(q.power, Quests.playerPower(p)).text()).append(" · ").append(Hunt.label(q)) : Component.empty();
    return new Entry(
        q.id.toString(),
        q.state.ordinal(),
        q.tier,
        DialogueQuests.text(q, "title"),
        DialogueQuests.giver(q),
        q.faction >= 0 ? Denizens.FACTIONS[q.faction].title() : Component.empty(),
        danger,
        DialogueQuests.text(q, "premise"),
        outcome,
        DialogueQuests.reward(q),
        goals,
        choices,
        q.state.live() && q.deadline > 0 ? Math.max(0, q.deadline - now) : -1,
        DialogueQuests.slots(p, q));
  }

  /** What a decision's ripples caused so far, in words. */
  private static Component outcome(Book b, QuestData.Decision d) {
    if (b.pending(d)) return T.tr("Its consequences have not arrived yet.");
    return switch (d.outcome) {
      case "" -> Component.empty();
      case "none" -> T.tr("Nothing came of it.");
      case "favour" -> T.tr("It was repaid with a favour.");
      case "knife" -> T.tr("It came back with a knife.");
      default -> T.tr("Its consequences have arrived.");
    };
  }

  /** The chapters of the Compact tab: the threads of the story (the road in front of the player), then the Elders of the player's pact. */
  private static java.util.List<DialogueNet.Chapter> chapters(ServerPlayer p) {
    var out = new ArrayList<DialogueNet.Chapter>();
    var road = Road.chapter(p);
    if (road != null) out.add(road);
    out.addAll(Story.chapters(p));
    out.addAll(Compact.chapters(p));
    return out;
  }
}
