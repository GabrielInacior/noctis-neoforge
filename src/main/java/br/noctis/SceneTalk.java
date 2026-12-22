package br.noctis;

import br.noctis.Dialogue.Act;
import br.noctis.Dialogue.Page;
import br.noctis.Dialogue.Result;
import br.noctis.DialogueNet.Choose;
import br.noctis.DialogueNet.Opt;
import br.noctis.DialogueNet.View;
import br.noctis.DialogueScripts.Option;
import br.noctis.DialogueScripts.Script;
import br.noctis.QuestData.Book;
import br.noctis.QuestData.Weight;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Supplier;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Conversations that do not begin by right-clicking a resident: the words before and after a boss fight, the meetings of the
 * Limiar, an Elder's audience asked through a noble, and the few choices a quest asks for. They use the same screen as
 * {@link Dialogue}; their session ids live in [2^27, 2^28) so that an answer finds its way back here.
 */
final class SceneTalk {
  private SceneTalk() {}

  static final int BASE = 1 << 27, END = 1 << 28;
  static final Map<UUID, Session> SESSIONS = new HashMap<>();
  private static int nextId = BASE;

  /** A boss that holds its blow while somebody is talking to it: the player, and the game time at which it stops waiting. */
  record Hold(UUID player, long until) {}

  static final Map<UUID, Hold> HELD = new HashMap<>();
  static final long PATIENCE = 1800;

  /** Tests have no client; they pretend they do. */
  static Boolean reachableOverride;

  interface Ended {
    /** The scene is over: {@code node} is the node it ended on, or null when the player walked away from it. */
    void ended(ServerPlayer p, String node);
  }

  record Choice(Component text, Supplier<Component> answer) {}

  static final class Session {
    int id, step, pending = -1, faction = -1;
    UUID entity;
    int portrait = -1;
    String dim;
    Component name;
    Script sc;
    Ended end;
    boolean over;
    Supplier<Page> page;
    Page shown;
    View view;
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("SceneTalk.onPlayerTick", SceneTalk::onPlayerTick));
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Pre.class, Perf.w("SceneTalk.onEntityTick", SceneTalk::onEntityTick));
    NeoForge.EVENT_BUS.addListener(SceneTalk::onDamage);
    NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, SceneTalk::onDeath);
    NeoForge.EVENT_BUS.addListener(SceneTalk::onLogout);
  }

  static boolean owns(int session) {
    return session >= BASE && session < END;
  }

  static boolean reachable(ServerPlayer p) {
    return reachableOverride != null ? reachableOverride : DialogueNet.reachable(p);
  }

  static boolean busy(ServerPlayer p) {
    return SESSIONS.containsKey(p.getUUID()) || Dialogue.SESSIONS.containsKey(p.getUUID());
  }

  private static Session fresh(ServerPlayer p, Entity e, Component name, int faction) {
    var s = new Session();
    s.id = nextId;
    nextId = nextId + 1 >= END ? BASE : nextId + 1;
    s.entity = e == null ? null : e.getUUID();
    s.portrait = e == null ? -1 : e.getId();
    s.dim = p.level().dimension().identifier().toString();
    s.name = name;
    s.faction = faction;
    return s;
  }

  /** Opens a compiled script. False when the player is already in a conversation. */
  static boolean open(ServerPlayer p, Script sc, Entity e, Component name, int faction, Ended end) {
    if (busy(p) || !p.isAlive() || p.isSpectator() || sc == null || !sc.nodes().containsKey("start")) return false;
    var s = fresh(p, e, name, faction);
    s.sc = sc;
    s.end = end;
    SESSIONS.put(p.getUUID(), s);
    var b = Quests.book(Quests.server(p), p);
    var at = b.resume.get(sc.id());
    node(p, s, at != null && sc.nodes().containsKey(at) ? at : "start", Component.empty());
    render(p, s);
    return true;
  }

  /** Opens a question written in code: one line and a few answers, each of which replies with one more line. */
  static boolean ask(ServerPlayer p, Entity e, Component name, Component line, List<Choice> choices) {
    if (busy(p) || !p.isAlive()) return false;
    var s = fresh(p, e, name, -1);
    s.page = () -> {
      var acts = new ArrayList<Act>();
      for (var c : choices)
        acts.add(new Act(new Opt(c.text(), Component.empty(), false, Component.empty(), 1), () -> !s.over, null, () -> {
          var reply = c.answer().get();
          s.over = true;
          s.page = () -> new Page(null, false, reply, Component.empty(), Map.of(), List.of(farewell(p)));
        }));
      acts.add(new Act(new Opt(T.k("noctis.quest.scene.later", "Not yet."), Component.empty(), false, Component.empty(), 0), () -> true, null, () -> close(p)));
      return new Page(null, false, line, Component.empty(), Map.of(), acts);
    };
    SESSIONS.put(p.getUUID(), s);
    render(p, s);
    return true;
  }

  private static Act farewell(ServerPlayer p) {
    return new Act(new Opt(T.tr("Farewell."), Component.empty(), false, Component.empty(), 0), () -> true, null, () -> close(p));
  }

  static Result choose(ServerPlayer p, int session, int step, int index, boolean confirmed) {
    var s = SESSIONS.get(p.getUUID());
    if (s == null) {
      DialogueNet.send(p, View.close());
      return Result.NO_SESSION;
    }
    if (s.id != session) return Result.STALE;
    if (index == Choose.LEAVE) {
      end(p, s);
      return Result.LEFT;
    }
    if (s.step != step) return Result.STALE;
    if (!holds(p, s)) {
      close(p);
      return Result.GONE;
    }
    if (index == Choose.BACK) {
      render(p, s);
      return Result.OK;
    }
    var page = s.shown;
    if (index < 0 || index >= page.acts().size()) return Result.OUT_OF_RANGE;
    var act = page.acts().get(index);
    if (act.opt().locked() || !act.valid().getAsBoolean()) {
      render(p, s);
      return Result.LOCKED;
    }
    if (act.confirm() != null && !(confirmed && s.pending == index)) {
      s.pending = index;
      s.step++;
      var v = s.view;
      s.view = new View(s.id, s.step, false, v.entity(), v.name(), v.title(), v.faction(), v.speaker(), v.narrator(), v.line(), v.note(), v.options(), index, act.confirm(), v.slots(), v.oath());
      DialogueNet.send(p, s.view);
      return Result.CONFIRM;
    }
    act.run().run();
    if (SESSIONS.get(p.getUUID()) == s) render(p, s);
    return Result.OK;
  }

  static void close(ServerPlayer p) {
    var s = SESSIONS.get(p.getUUID());
    DialogueNet.send(p, View.close());
    if (s != null) end(p, s);
  }

  private static void end(ServerPlayer p, Session s) {
    SESSIONS.remove(p.getUUID());
    if (s.entity != null) HELD.remove(s.entity);
    var done = s.end;
    s.end = null;
    // walking away from a scene that had not reached its end
    if (done != null) done.ended(p, null);
  }

  private static boolean holds(ServerPlayer p, Session s) {
    if (!p.isAlive() || p.isSpectator() || !p.level().dimension().identifier().toString().equals(s.dim)) return false;
    if (s.entity == null || s.over) return true;
    var e = ((ServerLevel) p.level()).getEntity(s.entity);
    return e != null && e.isAlive() && p.distanceToSqr(e) < 32 * 32;
  }

  private static void render(ServerPlayer p, Session s) {
    var page = s.page.get();
    s.shown = page;
    s.pending = -1;
    s.step++;
    var opts = new ArrayList<Opt>();
    for (var a : page.acts()) opts.add(a.opt());
    var speaker = page.speaker() == null ? s.name : page.speaker();
    s.view = new View(s.id, s.step, false, s.portrait, s.name, Component.empty(), Component.empty(), speaker, page.narrator(), page.line(), page.note(), opts, -1, Component.empty(), page.slots(), -1);
    DialogueNet.send(p, s.view);
  }

  // ------------------------------------------------------------------ compiled scripts

  private static void node(ServerPlayer p, Session s, String id, Component note) {
    var sc = s.sc;
    var n = sc.nodes().get(id);
    var b = Quests.book(Quests.server(p), p);
    int worth = Rewards.scene(sc);
    if (worth > 0 && id.equals("start") && !n.end() && !Rewards.paid(p, "scene:" + sc.id()))
      note = Component.empty().append(note).append(T.tr("§6Seeing this through pays %s.", Coins.words(worth)));
    var shown = note;
    if (n.end()) finish(p, s, id);
    else if (b.resume.size() < QuestData.RESUME || b.resume.containsKey(sc.id())) b.resume.put(sc.id(), id);
    s.page = () -> scenePage(p, s, id, shown);
  }

  private static void finish(ServerPlayer p, Session s, String node) {
    var b = Quests.book(Quests.server(p), p);
    b.resume.remove(s.sc.id());
    if (b.seen.size() < QuestData.SEEN) b.seen.add(s.sc.id());
    Rewards.once(p, "scene:" + s.sc.id(), Rewards.scene(s.sc), T.tr("A chapter seen through"));
    Quests.dirty(Quests.server(p));
    s.over = true;
    if (s.entity != null) HELD.remove(s.entity);
    var done = s.end;
    s.end = null;
    if (done != null) done.ended(p, node);
  }

  private static Page scenePage(ServerPlayer p, Session s, String id, Component note) {
    var n = s.sc.nodes().get(id);
    var who = n.speaker().isEmpty() ? s.sc.speaker() : n.speaker();
    boolean narrator = who.equals("narrator");
    Component speaker = narrator ? Component.empty() : who.isEmpty() || who.equals("npc") || who.equals("giver") ? s.name : Dialogue.characterName(who);
    var acts = new ArrayList<Act>();
    boolean anyOpen = false;
    for (int i = 0; i < n.options().size(); i++) {
      var o = n.options().get(i);
      boolean conditions = met(p, s, o);
      if (!conditions && !o.show()) continue;
      Component why = null;
      var missing = missing(p, o);
      if (!conditions) why = o.why().isEmpty() ? T.tr("Not open to you.") : Component.translatable(o.why());
      else if (missing != null) why = T.tr("You need %s", missing);
      else if (o.weight() == Weight.DEFINING && Quests.book(Quests.server(p), p).decidedAnywhere(decisionNode(s.sc, id))) why = T.tr("You have already made this choice.");
      Component confirm = o.weight() != Weight.DEFINING ? null : o.confirm().isEmpty() ? T.tr("This cannot be undone.") : Component.translatable(o.confirm());
      var view = new Opt(Component.translatable(o.text()), Component.empty(), why != null, why == null ? Component.empty() : why, o.weight().ordinal());
      anyOpen |= why == null;
      int index = i;
      acts.add(new Act(view, () -> !s.over && met(p, s, o) && missing(p, o) == null, confirm, () -> take(p, s, id, index)));
    }
    if (n.options().isEmpty() || !anyOpen) acts.add(farewell(p));
    var slots = new HashMap<String, Component>();
    slots.put("player", Component.literal(p.getPlainTextName()));
    slots.put("npc", s.name);
    return new Page(speaker, narrator, Component.translatable(n.line()), note, slots, acts);
  }

  private static String decisionNode(Script sc, String node) {
    return sc.id() + "." + node;
  }

  private static boolean met(ServerPlayer p, Session s, Option o) {
    for (var c : o.cond()) if (!Dialogue.test(p, s.faction, c)) return false;
    return true;
  }

  private static Component missing(ServerPlayer p, Option o) {
    for (var e : o.effects())
      if (e.startsWith("take:") && !p.isCreative() && Quests.count(p, itemId(e.substring(5))) < count(e.substring(5)))
        return new ItemStack(Quests.itemOf(itemId(e.substring(5)))).getHoverName();
    return null;
  }

  private static String itemId(String spec) {
    int star = spec.indexOf('*');
    return Quests.norm(star < 0 ? spec : spec.substring(0, star));
  }

  private static int count(String spec) {
    int star = spec.indexOf('*');
    return star < 0 ? 1 : Integer.parseInt(spec.substring(star + 1));
  }

  static int factionId(String id) {
    for (int i = 0; i < Denizens.FACTIONS.length; i++) if (Denizens.FACTIONS[i].id().equals(id) || Integer.toString(i).equals(id)) return i;
    return -1;
  }

  private static void take(ServerPlayer p, Session s, String nodeId, int index) {
    var sc = s.sc;
    var o = sc.nodes().get(nodeId).options().get(index);
    var server = Quests.server(p);
    var b = Quests.book(server, p);
    var key = sc.id() + "." + nodeId + "." + (index + 1);
    boolean pay = !b.taken.contains(key);
    var plain = new ArrayList<String>();
    for (var e : o.effects()) if (!e.startsWith("esteem:")) plain.add(e);
    var parsed = Quests.Fx.parse(plain);
    var fx = new Quests.Fx(parsed.conscience(), parsed.flags(), parsed.unflags(), s.faction, 0, s.faction < 0 ? 0 : parsed.grudge(), parsed.ripples());
    if (o.weight() == Weight.MINOR) {
      if (pay) Quests.applyOnce(p, fx);
    } else {
      var res = Quests.decide(p, null, decisionNode(sc, nodeId), o.text(), o.weight(), fx);
      if (res != Quests.Decided.RECORDED) pay = false;
      if (o.weight() == Weight.DEFINING && res != Quests.Decided.RECORDED) return;
    }
    if (b.taken.size() < QuestData.TAKEN) b.taken.add(key);
    var note = Component.empty();
    for (var e : o.effects()) {
      if (e.startsWith("quest.start:")) note.append(start(p, s, e.substring(12)));
      else if (!pay) continue;
      else if (e.startsWith("esteem:")) {
        var parts = e.split(":");
        int f = parts.length > 2 ? factionId(parts[1]) : s.faction;
        if (f >= 0) WorldBrain.get(server).adjustEsteem(p.getUUID(), p.getPlainTextName(), f, Integer.parseInt(parts[parts.length - 1].replace("+", "")), Quests.clock(server));
      } else if (e.startsWith("trial:")) Trials.request(p, e.substring(6));
      else if (e.startsWith("take:")) Quests.take(p, itemId(e.substring(5)), count(e.substring(5)));
      else if (e.startsWith("give:")) {
        var stack = new ItemStack(Quests.itemOf(itemId(e.substring(5))), count(e.substring(5)));
        if (!stack.isEmpty()) {
          var shown = stack.getCount() > 1 ? T.tr("%s ×%s", stack.getHoverName(), stack.getCount()) : stack.getHoverName();
          Quests.give(p, stack);
          note.append(T.tr("You receive %s", shown));
        }
      } else if (e.startsWith("rumour:")) {
        if (b.heard.size() < QuestData.HEARD) b.heard.add(e.substring(7));
      } else if (e.startsWith("teach:")) Quests.teach(p, b, e.substring(6));
      else if (Story.handles(e)) {
        var shown = Story.effect(p, e);
        if (shown != null) note.append(shown);
      }
    }
    Quests.dirty(server);
    Journals.changed(p);
    if (o.go().equals("end")) {
      finish(p, s, "end");
      close(p);
    } else if (sc.nodes().containsKey(o.go())) node(p, s, o.go(), note);
    else close(p);
  }

  /** A scene can give work only if somebody of the right house is near to give it; otherwise it is a promise, kept as a flag. */
  private static Component start(ServerPlayer p, Session s, String family) {
    for (var d : p.level().getEntitiesOfClass(Denizens.Denizen.class, p.getBoundingBox().inflate(32))) {
      if (!d.isAlive() || s.faction >= 0 && d.faction() != s.faction) continue;
      var q = DialogueQuests.offered(p, d, family);
      if (q == null) q = DialogueQuests.offer(p, d, family);
      if (q != null && Quests.accept(p, q)) return T.tr("Written in your Journal: %s", DialogueQuests.text(q, "title"));
    }
    Quests.setFlag(Quests.book(Quests.server(p), p), "promised:" + family);
    return T.tr("You have given your word. There is nothing to be done about it yet.");
  }

  // ------------------------------------------------------------------ bosses

  static final String[] DREAD = {"seraph", "maren", "hrodulf", "aldric", "gorged_one", "fenrath", "kael", "vharn", "nyx", "bjarnulf"};
  static final String[] THRESHOLD = {"lysenne", "skoll", "morrow"};
  static final String[] KINGS = {"ilyra", "vael", "sareth"};

  /** The id the dialogue data knows this boss by, or null for everything that is not one. */
  static String bossId(Entity e) {
    if (e instanceof Dread.Boss b) return b.kind() >= 0 && b.kind() < DREAD.length ? DREAD[b.kind()] : null;
    int f = Sovereigns.boss(e);
    if (f < 1 || f > 3) return null;
    return e.getPersistentData().getIntOr("ancient", 0) == 1 ? KINGS[f - 1] : THRESHOLD[f - 1];
  }

  static Script bossScene(String boss, String phase) {
    for (var sc : DialogueScripts.scripts().values()) if (sc.has("kind:boss") && sc.has("boss:" + boss) && sc.has("phase:" + phase)) return sc;
    return null;
  }

  static boolean needsHold(ServerPlayer p, Script sc) {
    int f = factionId(sc.tag("faction:"));
    for (var t : sc.tags()) if (t.startsWith("needs:") && !Dialogue.test(p, f, t.substring(6))) return false;
    return true;
  }

  /** The words before the fight, if a boss stands whole in front of this player and they have never had them. */
  static boolean parley(ServerPlayer p, long now) {
    if (busy(p) || !reachable(p)) return false;
    var b = Quests.peek(p);
    for (var m : p.level().getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(20), m -> m.isAlive() && bossId(m) != null)) {
      if (m.getHealth() < m.getMaxHealth() * .95f || m.getPersistentData().getBooleanOr("noctisParleyed", false) || HELD.containsKey(m.getUUID()) || !p.hasLineOfSight(m)) continue;
      var sc = bossScene(bossId(m), "pre");
      if (sc == null || b != null && b.seen.contains(sc.id()) || !needsHold(p, sc)) continue;
      if (!open(p, sc, m, m.getDisplayName(), factionId(sc.tag("faction:")), (who, node) -> {})) continue;
      m.getPersistentData().putBoolean("noctisParleyed", true);
      if (!SESSIONS.get(p.getUUID()).over) HELD.put(m.getUUID(), new Hold(p.getUUID(), now + PATIENCE));
      return true;
    }
    return false;
  }

  static void onEntityTick(EntityTickEvent.Pre e) {
    if (HELD.isEmpty() || e.getEntity().level().isClientSide()) return;
    var h = HELD.get(e.getEntity().getUUID());
    if (h == null) return;
    var s = SESSIONS.get(h.player);
    if (s == null || !e.getEntity().getUUID().equals(s.entity) || e.getEntity().level().getGameTime() > h.until || !e.getEntity().isAlive()) {
      HELD.remove(e.getEntity().getUUID());
      return;
    }
    e.setCanceled(true);
  }

  static void onDamage(LivingIncomingDamageEvent e) {
    if (HELD.isEmpty()) return;
    var victim = e.getEntity();
    // drawing steel ends the talking
    var h = HELD.get(victim.getUUID());
    if (h != null && e.getSource().getEntity() instanceof ServerPlayer p) {
      HELD.remove(victim.getUUID());
      if (SESSIONS.containsKey(p.getUUID())) close(p);
      return;
    }
    var from = e.getSource().getEntity();
    if (from != null && HELD.containsKey(from.getUUID())) e.setCanceled(true);
  }

  static void onDeath(LivingDeathEvent e) {
    if (e.isCanceled() || !(e.getEntity().level() instanceof ServerLevel l)) return;
    var id = bossId(e.getEntity());
    if (id != null) bossFell(l, e.getEntity(), id);
  }

  /** Everybody who stood near enough to take part knows it now, and is owed the words after. */
  static void bossFell(ServerLevel l, LivingEntity boss, String id) {
    double reach = boss instanceof Dread.Boss ? 64 : 40;
    for (var p : l.players()) {
      if (p.distanceToSqr(boss) > reach * reach || Noctis.get(p, "path") == 0) continue;
      fellFor(p, id, l.getGameTime());
    }
  }

  static void fellFor(ServerPlayer p, String id, long now) {
    var b = Quests.book(Quests.server(p), p);
    Quests.setFlag(b, "boss_" + id + "_slain");
    var post = bossScene(id, "post");
    if (post != null && !b.seen.contains(post.id())) {
      Quests.setFlag(b, "due:" + post.id());
      p.getPersistentData().putLong("noctisSceneAt", now + 100);
    }
    Quests.dirty(Quests.server(p));
  }

  /** A scene that is owed (the words after a fight, then the words at parting), once the player has a quiet moment. */
  static boolean due(ServerPlayer p, long now) {
    if (busy(p) || !reachable(p) || now < p.getPersistentData().getLongOr("noctisSceneAt", 0L)) return false;
    var b = Quests.peek(p);
    if (b == null) return false;
    Script next = null;
    for (var flag : b.flags) {
      if (!flag.startsWith("due:")) continue;
      var sc = DialogueScripts.get(flag.substring(4));
      if (sc != null && !b.seen.contains(sc.id()) && needsHold(p, sc)) {
        next = sc;
        break;
      }
    }
    if (next == null || !calm(p)) return false;
    var sc = next;
    var boss = sc.tag("boss:");
    var who = sc.speaker().isEmpty() || sc.speaker().equals("npc") ? boss : sc.speaker();
    boolean opened = open(p, sc, null, Dialogue.characterName(who), factionId(sc.tag("faction:")), (player, node) -> {
      var book = Quests.book(Quests.server(player), player);
      long t = player.level().getGameTime();
      var data = player.getPersistentData();
      if (node == null) {
        // left unfinished: it comes back later, three times at most
        int tries = data.getIntOr("noctisSceneTries", 0) + 1;
        data.putInt("noctisSceneTries", tries);
        data.putLong("noctisSceneAt", t + 2400);
        if (tries >= 3) {
          book.flags.remove("due:" + sc.id());
          data.putInt("noctisSceneTries", 0);
        }
        return;
      }
      book.flags.remove("due:" + sc.id());
      data.putInt("noctisSceneTries", 0);
      if (sc.has("phase:post")) {
        var leave = bossScene(boss, "leave");
        if (leave != null && !book.seen.contains(leave.id())) Quests.setFlag(book, "due:" + leave.id());
      }
      data.putLong("noctisSceneAt", t + 1200);
    });
    // the Elder's body is gone or was never there: the frame shows the rig of the boss who is speaking, not a black panel
    if (opened && !boss.isEmpty() && Dread.kindOfSlug(boss) >= 0) {
      var held = SESSIONS.get(p.getUUID());
      if (held != null) {
        held.portrait = Dread.PORTRAIT_BASE - Dread.kindOfSlug(boss);
        render(p, held);
      }
    }
    return opened;
  }

  static boolean calm(ServerPlayer p) {
    if (p.hurtTime > 0) return false;
    return p.level().getEntitiesOfClass(Monster.class, p.getBoundingBox().inflate(12), m -> m.isAlive() && m.getTarget() == p).isEmpty();
  }

  // ------------------------------------------------------------------ the meetings of the Limiar

  /** Where each of the Limiar's people can be met. */
  static final Map<String, List<String>> HAUNTS =
      Map.of(
          "ferryman", List.of("mirror_shallows", "gloam_marsh", "spirit_fen"),
          "double", List.of("shrine_downs", "wraith_moors", "pale_heath", "glass_cliffs"),
          "mothkeeper", List.of("silverwood", "spirit_fen", "gloam_marsh", "gloam_caverns", "silverroot_hollows"),
          "stag", List.of("silverwood", "pale_heath", "shrine_downs"));
  static final Map<String, String> FACES = Map.of("ferryman", "ferryman", "double", "mirror_double", "mothkeeper", "lantern_moth", "stag", "silver_stag");

  static String haunter(Script sc) {
    var c = sc.tag("char:");
    if (!c.isEmpty()) return c;
    int cut = sc.id().indexOf('_');
    return cut < 0 ? sc.id() : sc.id().substring(0, cut);
  }

  /** The meetings this player could have in this biome, at most one per person: the earliest step of each arc that is open. */
  static List<Script> meetings(ServerPlayer p, String biome) {
    var b = Quests.peek(p);
    var best = new HashMap<String, Script>();
    for (var sc : DialogueScripts.scripts().values()) {
      if (!sc.has("trigger:enter_place")) continue;
      var who = haunter(sc);
      if (!HAUNTS.getOrDefault(who, List.of()).contains(biome)) continue;
      if (b != null && (b.seen.contains(sc.id()) || siblingSeen(b, sc))) continue;
      if (!needsHold(p, sc)) continue;
      var have = best.get(who);
      if (have == null || sc.tag("arc:").compareTo(have.tag("arc:")) < 0) best.put(who, sc);
    }
    var out = new ArrayList<>(best.values());
    out.sort(java.util.Comparator.comparing(Script::id));
    return out;
  }

  private static boolean siblingSeen(Book b, Script sc) {
    var arc = sc.tag("arc:");
    if (arc.isEmpty() || Character.isDigit(arc.charAt(arc.length() - 1))) return false;
    var step = arc.replaceAll("[a-z]+$", "");
    for (var id : b.seen) {
      var o = DialogueScripts.get(id);
      if (o == null || o == sc || !o.has("trigger:enter_place") || !haunter(o).equals(haunter(sc))) continue;
      var a = o.tag("arc:");
      if (!a.isEmpty() && !Character.isDigit(a.charAt(a.length() - 1)) && a.replaceAll("[a-z]+$", "").equals(step)) return true;
    }
    return false;
  }

  static final int SETTLE = 400, BETWEEN = 12000;

  /** Called every five seconds: in the Limiar, a player who lingers somewhere quiet is sometimes spoken to. */
  static boolean wander(ServerPlayer p, long now) {
    var data = p.getPersistentData();
    if (p.level().dimension() != Noctis.REALM) {
      data.remove("noctisLimiarSince");
      return false;
    }
    return linger(p, now, null);
  }

  /** The lingering itself, with the biome decided by the caller (the tests, which have no Limiar to stand in) or read from the player's feet. */
  static boolean linger(ServerPlayer p, long now, String where) {
    var data = p.getPersistentData();
    long since = data.getLongOr("noctisLimiarSince", -1L);
    if (since < 0 || since > now) {
      data.putLong("noctisLimiarSince", now);
      return false;
    }
    var last = new Vec3(data.getDoubleOr("noctisLastX", 0), 0, data.getDoubleOr("noctisLastZ", 0));
    boolean still = last.distanceToSqr(new Vec3(p.getX(), 0, p.getZ())) < 9;
    data.putDouble("noctisLastX", p.getX());
    data.putDouble("noctisLastZ", p.getZ());
    if (!still || now - since < SETTLE || now < data.getLongOr("noctisPlaceNext", 0L) || busy(p) || !reachable(p) || !calm(p)) return false;
    var biome = where != null ? where : p.level().getBiome(p.blockPosition()).unwrapKey().map(k -> k.identifier().getPath()).orElse("");
    var open = meetings(p, biome);
    if (open.isEmpty()) return false;
    var sc = open.get(p.getRandom().nextInt(open.size()));
    var who = haunter(sc);
    Entity face = null;
    for (var e : p.level().getEntitiesOfClass(Mob.class, p.getBoundingBox().inflate(24)))
      if (net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).getPath().equals(FACES.get(who))) {
        face = e;
        break;
      }
    var speaker = sc.speaker().isEmpty() || sc.speaker().equals("npc") || sc.speaker().equals("narrator") ? who : sc.speaker();
    // no entity is tied to the session: the figure may drift away while it talks
    if (!open(p, sc, null, Dialogue.characterName(speaker), -1, (player, node) -> {})) return false;
    if (face != null) {
      var s = SESSIONS.get(p.getUUID());
      s.portrait = face.getId();
      render(p, s);
    }
    data.putLong("noctisPlaceNext", now + BETWEEN);
    return true;
  }

  // ------------------------------------------------------------------ an Elder's audience

  /** A noble of a house that has an Elder's audience written for it offers to carry the player up, once they are trusted. */
  static void acts(ServerPlayer p, Denizens.Denizen d, List<Act> acts) {
    if (d.role() != 4) return;
    var b = Quests.peek(p);
    var house = Denizens.FACTIONS[d.faction()].id();
    for (var sc : DialogueScripts.scripts().values()) {
      if (!sc.has("kind:elder") || !sc.has("trigger:talk") || !sc.has("faction:" + house) || !sc.id().endsWith("_audience")) continue;
      if (b != null && b.seen.contains(sc.id()) || !needsHold(p, sc)) continue;
      var elder = Dialogue.characterName(sc.tag("char:"));
      var text = T.k("noctis.quest.scene.audience", "I ask for an audience with %s.", elder);
      int esteem = WorldBrain.get(Quests.server(p)).esteem(p.getUUID(), d.faction());
      boolean open = esteem >= 25 || Dialogue.test(p, d.faction(), "line:" + house);
      var opt = new Opt(text, T.tr("Story"), !open, open ? Component.empty() : T.k("noctis.quest.scene.audience_why", "The Elder receives those the house esteems (25) and those of its blood."), 0);
      acts.add(new Act(opt, () -> open, null, () -> {
        Dialogue.SESSIONS.remove(p.getUUID());
        if (!open(p, sc, null, elder, d.faction(), (who, node) -> {})) DialogueNet.send(p, View.close());
      }));
    }
  }

  // ------------------------------------------------------------------ events

  static void onPlayerTick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 10 != 0 || !Quests.enabled()) return;
    var s = SESSIONS.get(p.getUUID());
    if (s != null) {
      if (!holds(p, s)) close(p);
      return;
    }
    if (p.isSpectator() || !p.isAlive()) return;
    long now = p.level().getGameTime();
    long pt = Perf.t();
    boolean spoke = parley(p, now);
    Perf.end(">SceneTalk.parley", pt);
    if (spoke) return;
    if (p.tickCount % 40 == 0) {
      pt = Perf.t();
      spoke = due(p, now);
      Perf.end(">SceneTalk.due", pt);
      if (spoke) return;
    }
    if (p.tickCount % 60 == 0) {
      pt = Perf.t();
      Story.reward(p);
      spoke = Story.step(p, now);
      Perf.end(">Story.step", pt);
      if (spoke) return;
    }
    if (p.tickCount % 100 == 0) {
      pt = Perf.t();
      wander(p, now);
      Perf.end(">SceneTalk.wander", pt);
    }
  }

  static void onLogout(PlayerEvent.PlayerLoggedOutEvent e) {
    var s = SESSIONS.remove(e.getEntity().getUUID());
    if (s != null && s.entity != null) HELD.remove(s.entity);
  }
}
