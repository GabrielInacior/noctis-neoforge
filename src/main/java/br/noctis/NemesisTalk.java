package br.noctis;

import br.noctis.DialogueNet.Choose;
import br.noctis.DialogueNet.Opt;
import br.noctis.DialogueNet.View;
import br.noctis.DialogueScripts.Node;
import br.noctis.DialogueScripts.Option;
import br.noctis.DialogueScripts.Script;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import br.noctis.NemesisVerbs.Verb;
import br.noctis.QuestData.Weight;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Supplier;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Conversations with a Nemesis: the five kinds of written scene (meet, taunt, beg, defect, captive) and the page on which the fate
 * of a beaten one is decided. It speaks through the same screen and payloads as {@link Dialogue}; the difference is who is on the
 * other side of the table. A session is held on the server and knows the record and, when there is one, the body; a client only
 * ever sends the number of an option, which is checked against the page that was shown.
 */
final class NemesisTalk {
  private NemesisTalk() {}

  static final double REACH = 12;
  /** Session numbers start far above the ones Dialogue hands out, so an answer says which runtime it is for. */
  static final int FIRST_ID = 1 << 28;
  private static int nextId = FIRST_ID;

  record Act(Opt opt, Component confirm, Supplier<Boolean> valid, Runnable run) {}

  record Page(boolean narrator, Component line, Component note, List<Act> acts) {}

  static final class Session {
    int id, step, pending = -1;
    UUID player, rec, body;
    /** A verb a scene has led to; done when the scene ends. */
    Verb owed;
    /** What happens to a standing body when the conversation is over: it fights, or it leaves. */
    boolean leaves;
    Supplier<Page> page;
    Page shown;
    View view;
  }

  static final Map<UUID, Session> SESSIONS = new HashMap<>();
  /** The tests have no client on the other end of a simulated player. */
  static boolean testing;

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(ServerTickEvent.Post.class, Perf.w("NemesisTalk.tick", (ServerTickEvent.Post e) -> {
      if (SESSIONS.isEmpty() || e.getServer().getTickCount() % 10 != 0) return;
      for (var s : new ArrayList<>(SESSIONS.values())) {
        var p = e.getServer().getPlayerList().getPlayer(s.player);
        if (p == null) SESSIONS.remove(s.player);
        else if (!valid(p, s)) end(p);
      }
    }));
    bus.addListener((PlayerEvent.PlayerLoggedOutEvent e) -> SESSIONS.remove(e.getEntity().getUUID()));
    bus.addListener((ServerStoppedEvent e) -> SESSIONS.clear());
  }

  static boolean owns(int session) {
    return session >= FIRST_ID;
  }

  /** Is somebody talking to this body? It stands still while they are. */
  static boolean holds(Mob m) {
    if (SESSIONS.isEmpty()) return false;
    for (var s : SESSIONS.values()) if (m.getUUID().equals(s.body)) return true;
    return false;
  }

  static String tone(int bloc) {
    return bloc == 0 ? "house" : bloc == 1 ? "pack" : "order";
  }

  static Script scene(Rec n, String kind) {
    return DialogueScripts.get("nem_" + kind + "_" + tone(n.bloc()));
  }

  /** Which scene a Nemesis opens with when it first faces a player. */
  static String opening(Rec n, UUID player) {
    if (player.equals(n.defect)) return "defect";
    return NemesisBody.remembers(n, player, Mem.KILLED_YOU, Mem.YOU_FLED, Mem.HUMILIATED, Mem.SPARED, Mem.BETRAYED) ? "taunt" : "meet";
  }

  // ------------------------------------------------------------------ the ways in

  /** A body has come face to face with its player for the first time in this encounter. */
  static Session meet(ServerPlayer p, Mob body, Rec n) {
    if (!DialogueNet.reachable(p) || SESSIONS.containsKey(p.getUUID()) || Dialogue.SESSIONS.containsKey(p.getUUID())) return null;
    var sc = scene(n, opening(n, p.getUUID()));
    if (sc == null) return null;
    Nemesis.know(n, p.getUUID(), 1);
    Nemesis.data(((ServerLevel) p.level()).getServer()).setDirty();
    var s = begin(p, body, n);
    node(p, s, sc, "start", NemesisQuirks.why(p, n));
    render(p, s);
    return s;
  }

  /** The player uses a Nemesis on its knees. */
  static Session judge(ServerPlayer p, Mob body, Rec n) {
    var s = begin(p, body, n);
    fate(p, s, Component.empty());
    render(p, s);
    return s;
  }

  /** The player visits a prisoner from the Clans screen. */
  static Session visit(ServerPlayer p, Rec n) {
    if (n.state != State.CAPTIVE || !p.getUUID().equals(n.captor)) return null;
    var s = begin(p, null, n);
    cell(p, s, Component.empty());
    render(p, s);
    return s;
  }

  static Session begin(ServerPlayer p, Mob body, Rec n) {
    var s = new Session();
    s.id = nextId++;
    s.player = p.getUUID();
    s.rec = n.id;
    s.body = body == null ? null : body.getUUID();
    SESSIONS.put(p.getUUID(), s);
    return s;
  }

  // ------------------------------------------------------------------ answering

  static Dialogue.Result choose(ServerPlayer p, int session, int step, int index, boolean confirmed) {
    var s = SESSIONS.get(p.getUUID());
    if (s == null) {
      DialogueNet.send(p, View.close());
      return Dialogue.Result.NO_SESSION;
    }
    if (s.id != session) return Dialogue.Result.STALE;
    if (index == Choose.LEAVE) {
      finish(p, s);
      return Dialogue.Result.LEFT;
    }
    if (s.step != step) return Dialogue.Result.STALE;
    if (!valid(p, s)) {
      end(p);
      return Dialogue.Result.GONE;
    }
    if (index == Choose.BACK) {
      render(p, s);
      return Dialogue.Result.OK;
    }
    var page = s.shown;
    if (index < 0 || index >= page.acts.size()) return Dialogue.Result.OUT_OF_RANGE;
    var act = page.acts.get(index);
    if (act.opt.locked() || !act.valid.get()) {
      render(p, s);
      return Dialogue.Result.LOCKED;
    }
    if (act.confirm != null && !(confirmed && s.pending == index)) {
      s.pending = index;
      s.step++;
      var v = s.view;
      s.view = new View(s.id, s.step, false, v.entity(), v.name(), v.title(), v.faction(), v.speaker(), v.narrator(), v.line(), v.note(), v.options(), index, act.confirm, v.slots(), v.oath());
      DialogueNet.send(p, s.view);
      return Dialogue.Result.CONFIRM;
    }
    act.run.run();
    if (SESSIONS.get(p.getUUID()) == s) render(p, s);
    return Dialogue.Result.OK;
  }

  static Rec rec(ServerPlayer p, Session s) {
    return Nemesis.data(((ServerLevel) p.level()).getServer()).get(s.rec);
  }

  static Mob body(ServerPlayer p, Session s) {
    if (s.body == null) return null;
    return ((ServerLevel) p.level()).getEntity(s.body) instanceof Mob m && m.isAlive() && !m.isRemoved() ? m : null;
  }

  static boolean valid(ServerPlayer p, Session s) {
    if (!p.isAlive() || p.isSpectator()) return false;
    var n = rec(p, s);
    if (n == null) return false;
    if (s.body == null) return true;
    var m = body(p, s);
    return m != null && p.distanceToSqr(m) <= REACH * REACH;
  }

  /** The player struck the one they were talking to: the talking is over. */
  static void interrupted(ServerPlayer p, Mob m) {
    var s = SESSIONS.get(p.getUUID());
    if (s != null && m.getUUID().equals(s.body) && !NemesisVerbs.downed(m)) end(p);
  }

  /** Closes the screen and lets whatever was waiting on the conversation happen. */
  static void end(ServerPlayer p) {
    var s = SESSIONS.get(p.getUUID());
    if (s != null) finish(p, s);
    DialogueNet.send(p, View.close());
  }

  static void finish(ServerPlayer p, Session s) {
    SESSIONS.remove(p.getUUID(), s);
    var n = rec(p, s);
    if (n == null) return;
    var m = body(p, s);
    if (s.owed != null) {
      var v = s.owed;
      s.owed = null;
      NemesisVerbs.perform(p, n, v, m, true);
      return;
    }
    if (p.getUUID().equals(n.defect) && m != null && !NemesisVerbs.downed(m)) {
      // one who came to talk and was not answered does not wait to be found
      NemesisBody.vanish((ServerLevel) m.level(), m);
      return;
    }
    if (m == null || NemesisVerbs.downed(m)) return;
    if (s.leaves) NemesisBody.vanish((ServerLevel) m.level(), m);
    else {
      // two seconds to draw a weapon after the last word
      var lv = NemesisBody.live(m);
      lv.player = p.getUUID();
      lv.parleyed = true;
      lv.graceUntil = m.level().getGameTime() + 40;
    }
  }

  static void render(ServerPlayer p, Session s) {
    var n = rec(p, s);
    if (n == null) {
      end(p);
      return;
    }
    var page = s.page.get();
    s.shown = page;
    s.pending = -1;
    s.step++;
    var opts = new ArrayList<Opt>();
    for (var a : page.acts) opts.add(a.opt);
    var m = body(p, s);
    Component name = NemesisBody.title(n);
    Component title = n.epithet == NemesisData.Epithet.NONE ? T.tr(n.state.label) : Nemesis.epithetText(n);
    s.view = new View(s.id, s.step, false, m == null ? -1 : m.getId(), name, title, Denizens.FACTIONS[n.faction].title(), page.narrator ? Component.empty() : Component.literal(n.name), page.narrator, page.line, page.note, opts, -1, Component.empty(), slots(p, n), -1);
    DialogueNet.send(p, s.view);
  }

  static Map<String, Component> slots(ServerPlayer p, Rec n) {
    var m = new LinkedHashMap<String, Component>();
    m.put("player", Component.literal(p.getPlainTextName()));
    m.put("npc", Component.literal(n.name));
    m.put("nemesis", Component.literal(n.name));
    m.put("rank", Nemesis.rankName(n.bloc(), n.rank));
    m.put("faction", T.tr(Denizens.FACTIONS[n.faction].name()));
    m.put("place", T.tr("these parts"));
    m.put("item", T.tr("the goods"));
    m.put("count", T.tr("a few"));
    m.put("days", Component.literal("3"));
    m.put("reward", T.tr("a fair share"));
    m.put("fact", T.tr("The roads have been quiet for a week, and nobody here trusts that."));
    return m;
  }

  static Act act(Component text, Component tag, int weight, Component confirm, Runnable run) {
    return new Act(new Opt(text, tag == null ? Component.empty() : tag, false, Component.empty(), weight), confirm, () -> true, run);
  }

  static Act locked(Component text, Component tag, int weight, Component why) {
    return new Act(new Opt(text, tag == null ? Component.empty() : tag, true, why, weight), null, () -> false, () -> {});
  }

  // ------------------------------------------------------------------ the fate of a beaten one

  private static void fate(ServerPlayer p, Session s, Component note) {
    s.page = () -> {
      var n = rec(p, s);
      var acts = new ArrayList<Act>();
      var beg = scene(n, "beg");
      var b = Quests.peek(p);
      if (beg != null && (b == null || !b.seen.contains(heard(n)))) acts.add(act(T.tr("Speak."), T.tr("Hear them out"), 0, null, () -> {
        var book = Quests.book(Quests.server(p), p);
        if (book.seen.size() < QuestData.SEEN) book.seen.add(heard(n));
        node(p, s, beg, "start", Component.empty());
      }));
      acts.add(act(T.tr("Get up. Go."), T.tr("Spare"), 1, null, () -> verb(p, s, Verb.SPARE)));
      acts.add(act(T.tr("Leave your rank here in the dirt."), T.tr("Humiliate"), 1, T.tr("They lose a rank and keep their life. They will come back for both."), () -> verb(p, s, Verb.HUMILIATE)));
      if (p.isCreative() || Quests.count(p, "minecraft:lead") > 0) acts.add(act(T.tr("Hold out your hands."), T.tr("Capture · uses a lead"), 1, null, () -> verb(p, s, Verb.CAPTURE)));
      else acts.add(locked(T.tr("Hold out your hands."), T.tr("Capture"), 1, T.tr("You need a lead to bind them.")));
      var why = NemesisVerbs.cannotTurn(p, n);
      if (why == null) acts.add(act(T.tr("You work for me now."), T.tr("Turn"), 2, T.tr("They will keep their seat in their clan and answer to you. If they are found out, they are lost to it."), () -> verb(p, s, Verb.TURN)));
      else acts.add(locked(T.tr("You work for me now."), T.tr("Turn"), 2, why));
      acts.add(act(T.tr("This ends here."), T.tr("Execute"), 2, T.tr("They will be dead. Their seat passes to somebody else, and their clan will know your name."), () -> verb(p, s, Verb.EXECUTE)));
      return new Page(true, T.tr("{nemesis} is on their knees in front of you, breathing hard. Whatever you say next is what happens."), note, acts);
    };
  }

  private static String heard(Rec n) {
    return "nem_heard:" + n.id;
  }

  private static void cell(ServerPlayer p, Session s, Component note) {
    s.page = () -> {
      var n = rec(p, s);
      var acts = new ArrayList<Act>();
      var sc = scene(n, "captive");
      if (sc != null) acts.add(act(T.tr("Let us talk about what you are worth."), T.tr("Bargain"), 0, null, () -> node(p, s, sc, "start", Component.empty())));
      if (n.knowledge(p.getUUID()) < 3) acts.add(act(T.tr("Tell me who you are."), T.tr("Question"), 0, null, () -> {
        NemesisVerbs.perform(p, n, Verb.INTERROGATE, null, false);
        cell(p, s, T.tr("They tell you more than they meant to."));
      }));
      acts.add(act(T.tr("Somebody will pay for you."), T.tr("Ransom · %s silver", NemesisVerbs.ransomSilver(n)), 1, null, () -> verb(p, s, Verb.RANSOM)));
      var why = NemesisVerbs.cannotTurn(p, n);
      if (why == null) acts.add(act(T.tr("You work for me now."), T.tr("Turn"), 2, T.tr("They will keep their seat in their clan and answer to you. If they are found out, they are lost to it."), () -> verb(p, s, Verb.TURN)));
      else acts.add(locked(T.tr("You work for me now."), T.tr("Turn"), 2, why));
      acts.add(act(T.tr("The door is open."), T.tr("Release"), 1, null, () -> verb(p, s, Verb.SPARE)));
      acts.add(act(T.tr("This ends here."), T.tr("Execute"), 2, T.tr("They will be dead. Their seat passes to somebody else, and their clan will know your name."), () -> verb(p, s, Verb.EXECUTE)));
      acts.add(act(T.tr("Not today."), null, 0, null, () -> end(p)));
      return new Page(true, T.tr("{nemesis} watches you from the floor of the cell and says nothing first."), note, acts);
    };
  }

  private static void verb(ServerPlayer p, Session s, Verb v) {
    var n = rec(p, s);
    var m = body(p, s);
    SESSIONS.remove(p.getUUID(), s);
    DialogueNet.send(p, View.close());
    if (n != null) NemesisVerbs.perform(p, n, v, m, false);
  }

  // ------------------------------------------------------------------ the written scenes

  private static void node(ServerPlayer p, Session s, Script sc, String id, Component note) {
    var n = sc.nodes().get(id);
    if (n == null) {
      s.page = () -> closing(p, s, Component.empty(), false, note);
      return;
    }
    if ("later".equals(id)) s.leaves = true;
    s.page = () -> scenePage(p, s, sc, n, note);
  }

  static Page closing(ServerPlayer p, Session s, Component line, boolean narrator, Component note) {
    var acts = new ArrayList<Act>();
    acts.add(act(T.tr("Continue."), null, 0, null, () -> end(p)));
    return new Page(narrator, line, note, acts);
  }

  /** A condition of a written scene, for this player and this Nemesis. */
  static boolean test(ServerPlayer p, Rec n, String cond) {
    if (cond.startsWith("trait:")) {
      var id = cond.substring(6);
      var pool = NemesisTraits.POOL[n.bloc()];
      for (int i = 0; i < pool.length; i++) if (pool[i].id().equals(id)) return NemesisBody.has(n, i);
      return false;
    }
    if (cond.startsWith("knowledge:nemesis>=")) {
      try {
        return n.knowledge(p.getUUID()) >= Integer.parseInt(cond.substring(19));
      } catch (NumberFormatException e) {
        return false;
      }
    }
    return Dialogue.test(p, n.faction, cond);
  }

  private static boolean met(ServerPlayer p, Rec rec, Option o) {
    for (var c : o.cond()) if (!test(p, rec, c)) return false;
    return true;
  }

  private static Page scenePage(ServerPlayer p, Session s, Script sc, Node node, Component note) {
    var rec = rec(p, s);
    var who = node.speaker().isEmpty() ? sc.speaker() : node.speaker();
    var line = Component.translatable(node.line());
    if (node.end() || node.options().isEmpty()) return closing(p, s, line, who.equals("narrator"), note);
    var acts = new ArrayList<Act>();
    boolean anyOpen = false;
    for (int i = 0; i < node.options().size(); i++) {
      var o = node.options().get(i);
      boolean ok = met(p, rec, o);
      if (!ok && !o.show()) continue;
      Component why = ok ? null : o.why().isEmpty() ? T.tr("Not open to you.") : Component.translatable(o.why());
      Component confirm = o.weight() != Weight.DEFINING ? null : o.confirm().isEmpty() ? T.tr("This cannot be undone.") : Component.translatable(o.confirm());
      anyOpen |= why == null;
      int index = i;
      var opt = new Opt(Component.translatable(o.text()), Component.empty(), why != null, why == null ? Component.empty() : why, o.weight().ordinal());
      acts.add(new Act(opt, confirm, () -> met(p, rec(p, s), o), () -> take(p, s, sc, node, index)));
    }
    if (!anyOpen) acts.add(act(T.tr("Not now."), null, 0, null, () -> end(p)));
    return new Page(who.equals("narrator"), line, note, acts);
  }

  /** What the flags a scene sets mean for the Nemesis in front of the player. Null: nothing yet. */
  static Verb meaning(List<String> effects, boolean captive) {
    for (var e : effects) {
      if (!e.startsWith("flag:nem_") && !e.equals("flag:spared_nemesis")) continue;
      if (e.endsWith("_finished")) return Verb.EXECUTE;
      if (e.endsWith("_ransomed")) return Verb.RANSOM;
      if (e.endsWith("_thrall") || e.endsWith("_converted") || e.endsWith("_patron") || e.endsWith("_turncoat")) return Verb.TURN;
      if (e.endsWith("_broken")) return captive ? Verb.TURN : Verb.HUMILIATE;
      if (e.endsWith("_returned") || e.endsWith("_refused") || e.endsWith("_absolved")) return Verb.DISMISS;
      if (e.endsWith("_spared") || e.equals("flag:spared_nemesis")) return Verb.SPARE;
    }
    return null;
  }

  private static void take(ServerPlayer p, Session s, Script sc, Node node, int index) {
    var o = node.options().get(index);
    var rec = rec(p, s);
    var b = Quests.book(Quests.server(p), p);
    var key = sc.id() + "." + node.id() + "." + (index + 1) + "@" + rec.id;
    boolean pay = !b.taken.contains(key);
    var plain = new ArrayList<String>();
    for (var e : o.effects()) if (!e.startsWith("esteem:") || e.split(":").length == 2) plain.add(e);
    var parsed = Quests.Fx.parse(plain);
    var fx = new Quests.Fx(parsed.conscience(), parsed.flags(), parsed.unflags(), rec.faction, parsed.esteem(), parsed.grudge(), parsed.ripples());
    if (o.weight() == Weight.MINOR) {
      if (pay) Quests.applyOnce(p, fx);
    } else {
      // the same scene is played with many Nemeses, so a decision is recorded against the one it was made about
      var res = Quests.decide(p, null, sc.id() + "." + node.id() + "@" + rec.id, o.text(), o.weight(), fx);
      if (res != Quests.Decided.RECORDED) pay = false;
    }
    if (b.taken.size() < QuestData.TAKEN) b.taken.add(key);
    var notes = Component.empty();
    for (var e : o.effects()) {
      if (e.startsWith("quest.start:")) Quests.setFlag(b, "promised:" + e.substring(12));
      else if (!pay) continue;
      else if (e.startsWith("give:")) {
        var spec = e.substring(5);
        int star = spec.lastIndexOf('*');
        int count = 1;
        if (star >= 0)
          try {
            count = Math.clamp(Integer.parseInt(spec.substring(star + 1)), 1, 640);
          } catch (NumberFormatException ignored) {
          }
        var st = new ItemStack(Quests.itemOf(star < 0 ? spec : spec.substring(0, star)), count);
        if (!st.isEmpty()) {
          notes.append(T.tr("You receive %s", Component.empty().append(count + " ").append(st.getHoverName())));
          Quests.give(p, st);
        }
      } else if (e.startsWith("rumour:")) {
        if (b.heard.size() < QuestData.HEARD) b.heard.add(e.substring(7));
      }
    }
    Quests.dirty(Quests.server(p));
    Journals.changed(p);
    if (o.effects().contains("flag:nem_house_courted") || o.effects().stream().anyMatch(e -> e.startsWith("flag:nem_") && e.endsWith("_courted"))) s.leaves = true;
    var owed = meaning(o.effects(), rec.state == State.CAPTIVE);
    if (owed != null) s.owed = owed;
    if (o.go().equals("end")) {
      finish(p, s);
      DialogueNet.send(p, View.close());
    } else node(p, s, sc, o.go(), notes);
  }
}
