package br.noctis;

import br.noctis.Denizens.Denizen;
import br.noctis.DialogueNet.Choose;
import br.noctis.DialogueNet.Opt;
import br.noctis.DialogueNet.View;
import br.noctis.DialogueScripts.Node;
import br.noctis.DialogueScripts.Option;
import br.noctis.DialogueScripts.Script;
import br.noctis.Quest.Kind;
import br.noctis.Quest.State;
import br.noctis.QuestData.Book;
import br.noctis.QuestData.Weight;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.BooleanSupplier;
import java.util.function.Supplier;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.attribute.EnvironmentAttributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.MoonPhase;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The dialogue runtime (docs/DIALOGUE.md, phase D2). A conversation with a resident is a {@link Session} held on the server: it knows
 * the resident, what is on screen and what each numbered option does. The client gets a {@link View} and sends back a number
 * ({@link #choose}); the number is checked against the session, the distance, the resident and the conditions of the option at the
 * moment it arrives. A defining option is refused once and asked about before it can run.
 *
 * <p>There are four kinds of page: the hub (greeting, and the ways in: a story scene, work, news, trade), a node of a compiled script,
 * a quest offer built from the text banks, and a plain reply with a way back to the hub.
 */
final class Dialogue {
  private Dialogue() {}

  /** How far, in blocks, a player may be from the resident for an answer to count. */
  static final double REACH = 8;

  /** What became of an answer from a client. Only OK and CONFIRM change anything. */
  enum Result {
    OK,
    CONFIRM,
    LEFT,
    NO_SESSION,
    STALE,
    GONE,
    OUT_OF_RANGE,
    LOCKED
  }

  /** One option on screen and what it does. {@code valid} is asked again when the answer arrives. */
  record Act(Opt opt, BooleanSupplier valid, Component confirm, Runnable run) {}

  /** One page: what is shown and the acts behind its options. */
  record Page(Component speaker, boolean narrator, Component line, Component note, Map<String, Component> slots, List<Act> acts) {}

  static final class Session {
    int id, step;
    UUID player, npc;
    Supplier<Page> page;
    Page shown;
    View view;
    int pending = -1;
    boolean refused;
    /** A conversation with an Elder of the Hall (see Elders): the bloodline, its altar, and the state of the oath. -1 for a resident. */
    int elder = -1, portrait = -1;
    net.minecraft.core.BlockPos altar;
    /** A conversation with a Seat boss in her own house (see Seat): the boss. The elder field is then her line. */
    UUID boss;
    String script, node;
    boolean swearing, sworn;
    final java.util.Random rng = new java.util.Random();
  }

  static final Map<UUID, Session> SESSIONS = new HashMap<>();
  private static int nextId = 1;

  static int newId() {
    return nextId++;
  }

  // ------------------------------------------------------------------ the named residents

  /** Which character of the scripts a resident of a faction and role can become: faction id, then merchant, smith, alchemist, scholar, noble. */
  static final Map<String, String[]> RESIDENTS = Map.of(
      "vesper", new String[] {"bellamy", "lucan", "", "calliope", "ottoline"},
      "frostfang", new String[] {"ulf", "sigrun", "aud", "", "brenna"},
      "dawn", new String[] {"anselm", "edric", "cecily", "helena", "beatrix"},
      "thorns", new String[] {"", "isaure", "fenwick", "", "verbena"},
      "pale", new String[] {"thaddeus", "isidor", "", "", "orsolya"},
      "cinder", new String[] {"pell", "kethra", "", "cormac", ""},
      "ashen", new String[] {"tallow", "", "", "hush", "skarn"},
      "penitent", new String[] {"", "roland", "", "gideon", "sabine"},
      "bjorn", new String[] {"", "", "eirik", "gunnhild", "ragnvald"});

  private static final Map<String, String> NAMES = new HashMap<>();

  private static void name(String slug, String english) {
    NAMES.put(slug, english);
  }

  static {
    name("anselm", T.n("Quartermaster Anselm Draycott"));
    name("aud", T.n("Aud Winterwort"));
    name("beatrix", T.n("Captain Beatrix Hale"));
    name("bellamy", T.n("Bellamy Crowe"));
    name("brenna", T.n("Brenna Coldpaw"));
    name("calliope", T.n("Calliope Rook"));
    name("cassian", T.n("Cassian Thorne"));
    name("cecily", T.n("Sister Cecily Fenn"));
    name("cormac", T.n("Cormac Embers"));
    name("edric", T.n("Sergeant Edric Marsh"));
    name("eirik", T.n("Eirik Honeybeard"));
    name("fenrik", T.n("Fenrik"));
    name("fenwick", T.n("Fenwick Thistledown"));
    name("gideon", T.n("Brother Gideon Kestrel"));
    name("gunnhild", T.n("Gunnhild Oathsinger"));
    name("helena", T.n("Inquisitor Helena Voss"));
    name("hrodulf", T.n("Hrodulf"));
    name("hush", T.n("Hush"));
    name("isaure", T.n("Isaure Quill"));
    name("isidor", T.n("Isidor Vell"));
    name("kethra", T.n("Kethra Ashfall"));
    name("lucan", T.n("Lucan Ravenscar"));
    name("maelis", T.n("Maelis Dusk"));
    name("orsolya", T.n("Dowager Orsolya"));
    name("ottoline", T.n("Ottoline Vane"));
    name("pell", T.n("Pell the Chandler"));
    name("ragnvald", T.n("Jarl Ragnvald Bearclaw"));
    name("roland", T.n("Brother Roland the Scourged"));
    name("sabine", T.n("Mother Sabine"));
    name("sigrun", T.n("Sigrun Redmaw"));
    name("skarn", T.n("Skarn the Unfed"));
    name("tallow", T.n("Rag-and-Bone Tallow"));
    name("thaddeus", T.n("Thaddeus Mourne"));
    name("tomas", T.n("Tomas Calloway"));
    name("ulf", T.n("Ulf Tally-Stick"));
    name("ulfgar", T.n("Ulfgar Frostjaw"));
    name("verbena", T.n("Lady Verbena"));
    // the Elders of the Hall of Oaths (hrodulf is above)
    name("maren", T.n("Countess Maren"));
    name("rada", T.n("Baba Rada"));
    name("naamah", T.n("Mother Naamah"));
    name("steinar", T.n("Steinar Unpaid"));
    name("oona", T.n("Oona Who Answers"));
    name("dagan", T.n("Dagan the Lean"));
    name("hesper", T.n("Hesper Rootbound"));
    name("aldric", T.n("Grandmaster Aldric"));
    name("dorcas", T.n("Marshal Dorcas Reed"));
    name("quell", T.n("Magister Quell"));
    name("lamb", T.n("Mister Lamb"));
    name("bjarnulf", T.n("Jarl Bjarnulf"));
  }

  static Component characterName(String slug) {
    var en = NAMES.get(slug);
    if (en != null) return T.tr(en);
    var story = Story.name(slug);
    return story != null ? story : Component.literal(slug);
  }

  /** Is this character the resident of a role in some faction (the ones Dialogue.nextScene opens)? */
  static boolean isResident(String slug) {
    if (slug.isEmpty()) return false;
    for (var row : RESIDENTS.values()) for (var s : row) if (s.equals(slug)) return true;
    return false;
  }

  /**
   * The character a resident is, or "". The first resident of the right faction and role that somebody speaks to becomes the
   * character, takes its name and keeps it; nobody else in that world will.
   */
  static String characterOf(Denizen d) {
    var tag = d.getPersistentData();
    var have = tag.getStringOr("noctisChar", "");
    if (!have.isEmpty() || !(d.level() instanceof ServerLevel l) || tag.getIntOr("noctisEmissary", 0) == 1) return have;
    var f = Denizens.FACTIONS[d.faction()];
    var row = RESIDENTS.get(f.id());
    var slug = row == null ? "" : row[d.role()];
    if (slug.isEmpty()) return "";
    var data = QuestData.of(l.getServer());
    var holder = data.cast.get(slug);
    if (holder != null && !holder.equals(d.getUUID())) return "";
    data.cast.put(slug, d.getUUID());
    data.setDirty();
    cast(d, slug);
    return slug;
  }

  /** Makes a resident a character, whatever the cast says (the operator command and the tests). */
  static void cast(Denizen d, String slug) {
    d.getPersistentData().putString("noctisChar", slug);
    d.setCustomName(T.col(Denizens.FACTIONS[d.faction()].color(), characterName(slug)).withStyle(s -> s.withInsertion(CastLook.INSERT + slug)));
    if (d.level() instanceof ServerLevel l) {
      var data = QuestData.of(l.getServer());
      data.cast.put(slug, d.getUUID());
      data.setDirty();
    }
  }

  // ------------------------------------------------------------------ opening and answering

  /** A player starts talking to a resident. Returns the session, already showing its first page. */
  static Session open(ServerPlayer p, Denizen d) {
    return open(p, d, NpcBrain.night((ServerLevel) p.level()));
  }

  static Session open(ServerPlayer p, Denizen d, boolean night) {
    var s = new Session();
    s.id = nextId++;
    s.player = p.getUUID();
    s.npc = d.getUUID();
    SESSIONS.put(p.getUUID(), s);
    characterOf(d);
    var heard = new ArrayList<Component>();
    int tier = Denizens.tier(p, d.faction());
    Ladder.Meet meet = tier < 0 && !Market.serves(p, d) ? Ladder.Meet.REFUSED : Ladder.meet(p, d, night, heard::add);
    // a specialist sells to a stranger and does nothing else for them
    s.refused = meet != Ladder.Meet.OK || tier < 0;
    var greeting = greeting(p, d, s, meet, tier, night);
    Component note = heard.isEmpty() ? Component.empty() : heard.getFirst();
    if (tier < 0) note = meet == Ladder.Meet.OK ? T.tr("%s only sells to you, at a stranger's price.", Denizens.FACTIONS[d.faction()].title())
        : T.tr("%s does not deal with its enemies.", Denizens.FACTIONS[d.faction()].title());
    Component n = note;
    s.page = () -> hub(p, d, s, greeting, n);
    render(p, d, s);
    return s;
  }

  /** An answer from a client. Everything it claims is checked here. */
  static Result choose(ServerPlayer p, int session, int step, int index, boolean confirmed) {
    if (SceneTalk.owns(session)) return SceneTalk.choose(p, session, step, index, confirmed);
    var s = SESSIONS.get(p.getUUID());
    if (s == null) {
      DialogueNet.send(p, View.close());
      return Result.NO_SESSION;
    }
    if (s.id != session) return Result.STALE;
    if (index == Choose.LEAVE) {
      SESSIONS.remove(p.getUUID());
      Elders.ended(p, s);
      Seat.ended(p, s);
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
    if (index < 0 || index >= page.acts.size()) return Result.OUT_OF_RANGE;
    var act = page.acts.get(index);
    if (act.opt.locked() || !act.valid.getAsBoolean()) {
      render(p, s);
      return Result.LOCKED;
    }
    if (act.confirm != null && !(confirmed && s.pending == index)) {
      s.pending = index;
      s.step++;
      var v = s.view;
      s.view = new View(s.id, s.step, false, v.entity(), v.name(), v.title(), v.faction(), v.speaker(), v.narrator(), v.line(), v.note(), v.options(), index, act.confirm, v.slots(), v.oath());
      DialogueNet.send(p, s.view);
      return Result.CONFIRM;
    }
    act.run.run();
    // the act may have ended the conversation (trade) or replaced it
    if (SESSIONS.get(p.getUUID()) == s) render(p, s);
    return Result.OK;
  }

  static void close(ServerPlayer p) {
    var s = SESSIONS.remove(p.getUUID());
    DialogueNet.send(p, View.close());
    if (s != null) {
      Elders.ended(p, s);
      Seat.ended(p, s);
    }
  }

  /** Can this conversation still go on: the resident in reach, or for an Elder the player still at the altar. */
  static boolean holds(ServerPlayer p, Session s) {
    if (s.boss != null) return Seat.holds(p, s);
    return s.elder >= 0 ? Elders.standing(p, s.elder, s.altar) : npc(p, s) != null;
  }

  static void render(ServerPlayer p, Session s) {
    if (s.elder < 0) {
      var d = npc(p, s);
      if (d != null) render(p, d, s);
      return;
    }
    var page = s.page.get();
    s.shown = page;
    s.pending = -1;
    s.step++;
    var opts = new ArrayList<Opt>();
    for (var a : page.acts) opts.add(a.opt);
    s.view = Elders.view(s, page, opts);
    DialogueNet.send(p, s.view);
  }

  /** The resident of a session, if the conversation can still go on: alive, loaded, in reach. */
  static Denizen npc(ServerPlayer p, Session s) {
    if (!p.isAlive() || p.isSpectator()) return null;
    if (s.npc == null || !(((ServerLevel) p.level()).getEntity(s.npc) instanceof Denizen d) || !d.isAlive() || d.isRemoved()) return null;
    return p.distanceToSqr(d) <= REACH * REACH ? d : null;
  }

  /** Is somebody talking to this resident? It stands still while they are. */
  static ServerPlayer listener(Denizen d) {
    if (SESSIONS.isEmpty() || !(d.level() instanceof ServerLevel l)) return null;
    for (var s : SESSIONS.values()) if (d.getUUID().equals(s.npc)) return l.getServer().getPlayerList().getPlayer(s.player);
    return null;
  }

  private static void render(ServerPlayer p, Denizen d, Session s) {
    var page = s.page.get();
    s.shown = page;
    s.pending = -1;
    s.step++;
    var opts = new ArrayList<Opt>();
    for (var a : page.acts) opts.add(a.opt);
    var f = Denizens.FACTIONS[d.faction()];
    var rank = T.k("noctis.ui.denizen_name", "%s %s", T.tr(Denizens.rankTitle(f, d.rank())), T.tr(Denizens.roleTitle(f, d.role())));
    s.view = new View(s.id, s.step, false, d.getId(), d.getName(), rank, f.title(), page.speaker == null ? d.getName() : page.speaker, page.narrator, page.line, page.note, opts, -1, Component.empty(), page.slots, -1);
    DialogueNet.send(p, s.view);
  }

  // ------------------------------------------------------------------ building pages

  private static Opt opt(Component text, Component tag) {
    return new Opt(text, tag == null ? Component.empty() : tag, false, Component.empty(), 0);
  }

  private static Act act(Component text, Component tag, Runnable run) {
    return new Act(opt(text, tag), () -> true, null, run);
  }

  private static Act locked(Component text, Component tag, Component why) {
    return new Act(new Opt(text, tag == null ? Component.empty() : tag, true, why, 0), () -> false, null, () -> {});
  }

  private static Book book(ServerPlayer p) {
    return Quests.book(Quests.server(p), p);
  }

  /** The tone tables of a resident: its faction's own, or its bloc's. */
  private static List<String> tone(Denizen d, String topic) {
    var own = DialogueScripts.tone(Denizens.FACTIONS[d.faction()].id(), topic);
    return own.isEmpty() ? DialogueScripts.tone(DialogueQuests.tone(d.faction()), topic) : own;
  }

  private static Component line(Session s, List<String> keys, String fallback) {
    return keys.isEmpty() ? T.tr(fallback) : Component.translatable(keys.get(s.rng.nextInt(keys.size())));
  }

  /** The default values of every slot a script or a tone line may use. */
  static Map<String, Component> slots(ServerPlayer p, Denizen d) {
    var m = new LinkedHashMap<String, Component>();
    var f = Denizens.FACTIONS[d.faction()];
    m.put("player", Component.literal(p.getPlainTextName()));
    m.put("npc", d.getName());
    m.put("faction", T.tr(f.name()));
    var brain = WorldBrain.get(Quests.server(p));
    var home = brain.nearest(d.level().dimension().identifier(), d.getBlockX(), d.getBlockZ(), 256);
    m.put("place", home == null ? T.tr("these parts") : PlaceNames.textLabel(home.id, home.site));
    var near = home == null ? null : PlaceNames.neighbourText(d.level().dimension().identifier().toString(), home.x, home.z, home.id);
    m.put("near", near == null ? T.tr("the next settlement down the road") : near);
    var target = DialogueQuests.target(p, d);
    m.put("nemesis", target == null ? T.tr("the one they fear") : Component.literal(target.name));
    m.put("rank", target == null ? T.tr("a captain") : Nemesis.rankName(WorldBrain.bloc(target.faction), target.rank));
    m.put("item", T.tr("the goods"));
    m.put("count", T.tr("a few"));
    m.put("days", Component.literal("3"));
    m.put("reward", T.tr("a fair share"));
    m.put("fact", fact(p, d));
    return m;
  }

  /** Something true or repeated, for the {fact} slot: a rumour the player has set loose, a line of the world's ledger, or nothing. */
  static Component fact(ServerPlayer p, Denizen d) {
    var b = Quests.peek(p);
    var rng = new java.util.Random(d.getUUID().getLeastSignificantBits() ^ (p.level().getGameTime() / 1200));
    if (b != null && !b.heard.isEmpty()) {
      var ids = new ArrayList<>(b.heard);
      var keys = DialogueScripts.tone("rumour", ids.get(rng.nextInt(ids.size())));
      if (!keys.isEmpty()) return Component.translatable(keys.get(rng.nextInt(keys.size())));
    }
    var word = Ladder.rumourFor((ServerLevel) p.level(), d.faction(), p, p.level().getGameTime());
    return word != null ? word : T.tr("The roads have been quiet for a week, and nobody here trusts that.");
  }

  private static Component greeting(ServerPlayer p, Denizen d, Session s, Ladder.Meet meet, int tier, boolean night) {
    String topic;
    if (tier < 0 && meet != Ladder.Meet.OK) topic = "hostile";
    else if (meet == Ladder.Meet.REFUSED || meet == Ladder.Meet.AFRAID) topic = "refuse";
    else if (night && moon(p) == MoonPhase.FULL_MOON && s.rng.nextInt(2) == 0) topic = "moon_full";
    else if (night && s.rng.nextInt(3) == 0) topic = "night";
    else topic = "greet";
    if ((topic.equals("greet") || topic.equals("night")) && s.rng.nextInt(3) == 0) {
      var remembered = Echoes.remark(p, d.faction(), s.rng);
      if (remembered != null) return remembered;
    }
    return line(s, tone(d, topic), "Yes?");
  }

  private static MoonPhase moon(ServerPlayer p) {
    return ((ServerLevel) p.level()).environmentAttributes().getValue(EnvironmentAttributes.MOON_PHASE, Vec3.atCenterOf(p.blockPosition()), null);
  }

  private static Page hub(ServerPlayer p, Denizen d, Session s, Component line, Component note) {
    var acts = new ArrayList<Act>();
    var slots = slots(p, d);
    boolean open = !s.refused;
    var live = DialogueQuests.liveFrom(p, d);
    for (var q : live) {
      var title = DialogueQuests.text(q, "title");
      var qslots = DialogueQuests.slots(p, q);
      if (q.state == State.READY) {
        acts.add(act(T.tr("It is done."), T.tr("Turn in"), () -> turnIn(p, d, s, q)));
        slots.putAll(qslots);
      } else {
        var o = DialogueQuests.current(q);
        if (o != null && o.kind == Kind.DELIVER_ITEM) {
          int held = Quests.count(p, o.key), want = o.goal - o.progress;
          var item = new ItemStack(Quests.itemOf(Quests.norm(o.key))).getHoverName();
          var tag = T.tr("Hand over %s/%s", o.progress, o.goal);
          if (held > 0 || p.isCreative()) acts.add(act(T.tr("I brought what you asked for."), tag, () -> deliver(p, d, s, q)));
          else acts.add(locked(T.tr("I brought what you asked for."), tag, T.tr("You carry no %s. They want %s more.", item, want)));
        }
        if (o != null && o.kind == Kind.TALK_TO && !QuestFamilies.owns(q.template))
          acts.add(act(T.tr("I came here to say that I am sorry."), T.tr("Quest"), () -> {
            Quests.talk(p, d.getUUID(), o.key);
            reply(p, d, s, DialogueQuests.text(q, "ready"), DialogueQuests.summary(p, q), DialogueQuests.slots(p, q));
          }));
        QuestFamilies.acts(p, d, o, q, acts);
        acts.add(act(T.tr("About the work: %s", title), T.tr("Quest"), () -> reply(p, d, s, DialogueQuests.text(q, "progress"), DialogueQuests.summary(p, q), DialogueQuests.slots(p, q))));
      }
    }
    var slug = d.getPersistentData().getStringOr("noctisChar", "");
    if (open && !slug.isEmpty()) {
      var next = nextScene(p, d, slug);
      if (next != null) acts.add(act(book(p).resume.containsKey(next.id()) ? T.tr("Where were we?") : T.tr("You have something on your mind."), T.tr("Story"), () -> enter(p, d, s, next)));
      for (var sc : DialogueScripts.scripts().values())
        if (sc.has("char:" + slug) && sc.has("kind:teacher") && needsHold(p, d, sc)) {
          acts.add(act(T.tr("Teach me something."), T.tr("Lessons"), () -> enter(p, d, s, sc)));
          break;
        }
    }
    if (live.isEmpty() && Quests.enabled()) {
      if (open) acts.add(act(T.tr("I am looking for work."), T.tr("Work"), () -> work(p, d, s)));
      else if (Denizens.tier(p, d.faction()) > 0 && DialogueQuests.weights(p, d).containsKey("amends"))
        acts.add(act(T.tr("I want to make this right."), T.tr("Amends"), () -> {
          var q = DialogueQuests.offer(p, d, "amends");
          if (q == null) reply(p, d, s, line(s, tone(d, "refuse"), "No."), Component.empty(), null);
          else offerPage(p, d, s, q);
        }));
    }
    if (open && d.role() == 3 && Config.placeNames())
      acts.add(act(T.tr("Do you keep a record of the places hereabouts?"), T.tr("Gazetteer"), () -> gazetteer(p, d, s)));
    if (open && d.role() == 4)
      acts.add(act(T.tr("Is there a house contract?"), T.tr("Contract"), () -> {
        var out = new ArrayList<Component>();
        Denizens.talk(p, d, out::add);
        reply(p, d, s, line(s, tone(d, "work_ask"), "There may be."), out.isEmpty() ? Component.empty() : join(out), null);
      }));
    if (open) {
      acts.add(act(T.tr("What is the news?"), null, () -> reply(p, d, s, line(s, tone(d, "gossip"), "{fact}"), Component.empty(), null)));
      acts.add(act(T.tr("Show me what you have."), T.tr("Trade"), () -> trade(p, d)));
    }
    if (open) SceneTalk.acts(p, d, acts);
    if (!open && Market.outsider(p, d.faction()) && Market.willing(p, d))
      acts.add(act(T.tr("Show me what you have."), T.tr("Trade"), () -> trade(p, d)));
    acts.add(act(T.tr("Farewell."), null, () -> close(p)));
    return new Page(null, false, line, note, slots, acts);
  }

  /** The scholar of a house writes the Gazetteer: a book of the named places the player has found, brought up to date on each visit. */
  private static void gazetteer(ServerPlayer p, Denizen d, Session s) {
    if (PlaceBook.foundBy(p).isEmpty()) {
      reply(p, d, s, T.tr("A record needs something to record. Walk the roads until a place gives you its name, and come back."), Component.empty(), null);
      return;
    }
    int had = PlaceBook.refreshAll(p);
    Component note;
    if (had > 0) note = T.tr("The scholar brings your Gazetteer up to date.");
    else {
      var book = PlaceBook.book(p);
      Quests.give(p, book);
      note = T.tr("You receive %s", book.getHoverName());
    }
    reply(p, d, s, T.tr("I keep a ledger of the roads, and the names that sit on them. Read it, and it will fill itself with every place you have walked to. Bring it back and I will ink the new ones."), note, null);
  }

  private static Component join(List<Component> lines) {
    var out = Component.empty();
    for (int i = 0; i < lines.size(); i++) {
      if (i > 0) out.append("\n");
      out.append(lines.get(i));
    }
    return out;
  }

  private static void home(ServerPlayer p, Denizen d, Session s, Component note) {
    var line = T.tr("Anything else?");
    s.page = () -> hub(p, d, s, line, note);
  }

  /** A line from the resident with one way on, back to the hub. */
  private static void reply(ServerPlayer p, Denizen d, Session s, Component line, Component note, Map<String, Component> extra) {
    s.page = () -> {
      var slots = slots(p, d);
      if (extra != null) slots.putAll(extra);
      var acts = new ArrayList<Act>();
      acts.add(act(T.tr("Continue."), null, () -> home(p, d, s, Component.empty())));
      return new Page(null, false, line, note, slots, acts);
    };
  }

  private static void trade(ServerPlayer p, Denizen d) {
    close(p);
    d.trade(p);
  }

  // ------------------------------------------------------------------ work

  private static void work(ServerPlayer p, Denizen d, Session s) {
    var q = DialogueQuests.offerFor(p, d);
    if (q == null) reply(p, d, s, line(s, tone(d, "work_none"), "Nothing today."), Component.empty(), null);
    else offerPage(p, d, s, q);
  }

  private static void offerPage(ServerPlayer p, Denizen d, Session s, Quest q) {
    s.page = () -> {
      var note = Component.empty().append(DialogueQuests.summary(p, q)).append("\n").append(T.tr("Reward: %s", DialogueQuests.reward(q))).append("\n");
      var danger = Quests.danger(q.power, Quests.playerPower(p)).text();
      note.append(q.days > 0 ? T.tr("Tier %s · %s · %s days", q.tier, danger, q.days) : T.tr("Tier %s · %s · no deadline", q.tier, danger));
      var acts = new ArrayList<Act>();
      var accept = opt(T.tr("I will do it."), T.tr("Accept"));
      if (book(p).live() >= QuestData.ACTIVE) acts.add(locked(T.tr("I will do it."), T.tr("Accept"), T.tr("You carry as many quests as you can: finish or abandon one first.")));
      else
        acts.add(new Act(accept, () -> q.state == State.OFFERED, null, () -> {
          if (Quests.accept(p, q)) {
            var b = book(p);
            if (b.pinned.isEmpty() || b.find(b.pinned) == null || !b.find(b.pinned).state.live()) b.pinned = q.id.toString();
            Journals.changed(p);
            reply(p, d, s, DialogueQuests.text(q, "accept"), T.tr("Written in your Journal."), DialogueQuests.slots(p, q));
          } else home(p, d, s, T.tr("That offer is gone."));
        }));
      acts.add(act(T.tr("Let me think about it."), null, () -> home(p, d, s, Component.empty())));
      acts.add(act(T.tr("No. Find somebody else."), null, () -> {
        Quests.decline(p, q);
        home(p, d, s, Component.empty());
      }));
      var slots = slots(p, d);
      slots.putAll(DialogueQuests.slots(p, q));
      return new Page(null, false, DialogueQuests.text(q, "premise"), note, slots, acts);
    };
  }

  private static void turnIn(ServerPlayer p, Denizen d, Session s, Quest q) {
    if (Quests.turnIn(p, q)) {
      Journals.changed(p);
      reply(p, d, s, DialogueQuests.text(q, "done"), T.tr("Quest complete. Reward: %s", DialogueQuests.reward(q)), DialogueQuests.slots(p, q));
    } else reply(p, d, s, DialogueQuests.text(q, "progress"), DialogueQuests.summary(p, q), DialogueQuests.slots(p, q));
  }

  private static void deliver(ServerPlayer p, Denizen d, Session s, Quest q) {
    int n = Quests.deliver(p, d.getUUID());
    Journals.changed(p);
    var part = q.state == State.READY ? "ready" : "progress";
    reply(p, d, s, DialogueQuests.text(q, part), Component.empty().append(T.tr("You hand over %s.", n)).append("\n").append(DialogueQuests.summary(p, q)), DialogueQuests.slots(p, q));
  }

  // ------------------------------------------------------------------ scenes

  private static boolean needsHold(ServerPlayer p, Denizen d, Script sc) {
    for (var t : sc.tags()) if (t.startsWith("needs:") && !test(p, d.faction(), t.substring(6))) return false;
    return true;
  }

  /** The story scene a character has for this player: the lowest arc whose conditions hold and that has not been played to an end. */
  static Script nextScene(ServerPlayer p, Denizen d, String slug) {
    var b = Quests.peek(p);
    Script best = null;
    String bestKey = null;
    for (var sc : DialogueScripts.scripts().values()) {
      if (!sc.has("char:" + slug) || sc.has("kind:teacher") || sc.has("kind:boss") || sc.has("kind:nemesis")) continue;
      var trigger = sc.tag("trigger:");
      if (!trigger.isEmpty() && !trigger.equals("talk")) continue;
      if (b != null && b.seen.contains(sc.id())) continue;
      if (b != null && siblingSeen(b, sc)) continue;
      if (!needsHold(p, d, sc)) continue;
      var arc = sc.tag("arc:");
      int digits = 0;
      while (digits < arc.length() && Character.isDigit(arc.charAt(digits))) digits++;
      var key = String.format("%03d%s|%s", digits == 0 ? 999 : Integer.parseInt(arc.substring(0, digits)), arc.substring(digits), sc.id());
      if (bestKey == null || key.compareTo(bestKey) < 0) {
        bestKey = key;
        best = sc;
      }
    }
    return best;
  }

  /** Another variant of the same step of the same arc (4a for 4b) was already played. */
  private static boolean siblingSeen(Book b, Script sc) {
    var arc = sc.tag("arc:");
    if (arc.isEmpty() || Character.isDigit(arc.charAt(arc.length() - 1))) return false;
    var step = arc.replaceAll("[a-z]+$", "");
    for (var id : b.seen) {
      var o = DialogueScripts.get(id);
      if (o == null || o == sc || !o.tag("char:").equals(sc.tag("char:")) || !o.tag("kind:").equals(sc.tag("kind:"))) continue;
      var a = o.tag("arc:");
      if (!a.isEmpty() && !Character.isDigit(a.charAt(a.length() - 1)) && a.replaceAll("[a-z]+$", "").equals(step)) return true;
    }
    return false;
  }

  private static void enter(ServerPlayer p, Denizen d, Session s, Script sc) {
    var at = book(p).resume.get(sc.id());
    node(p, d, s, sc, at != null && sc.nodes().containsKey(at) ? at : "start", Component.empty());
  }

  /** Puts a session on a node of a script. Reaching it counts for TALK_TO objectives; reaching an end marks the scene as seen. */
  static void node(ServerPlayer p, Denizen d, Session s, Script sc, String id, Component note) {
    var n = sc.nodes().get(id);
    if (n == null) {
      home(p, d, s, note);
      return;
    }
    Quests.talk(p, d.getUUID(), id);
    var b = book(p);
    int worth = Rewards.scene(sc);
    if (worth > 0 && id.equals("start") && !n.end() && !Rewards.paid(p, "scene:" + sc.id()))
      note = Component.empty().append(note).append(T.tr("§6Seeing this through pays %s.", Coins.words(worth)));
    if (n.end()) finish(p, sc);
    else if (b.resume.size() < QuestData.RESUME || b.resume.containsKey(sc.id())) b.resume.put(sc.id(), id);
    var shown = note;
    s.page = () -> scenePage(p, d, s, sc, n, shown);
  }

  static void finish(ServerPlayer p, Script sc) {
    var b = book(p);
    b.resume.remove(sc.id());
    if (!sc.has("kind:teacher") && b.seen.size() < QuestData.SEEN) b.seen.add(sc.id());
    Rewards.once(p, "scene:" + sc.id(), Rewards.scene(sc), T.tr("A chapter seen through"));
    Quests.dirty(Quests.server(p));
  }

  private static Page scenePage(ServerPlayer p, Denizen d, Session s, Script sc, Node n, Component note) {
    var who = n.speaker().isEmpty() ? sc.speaker() : n.speaker();
    boolean narrator = who.equals("narrator");
    Component speaker = narrator ? Component.empty() : NAMES.containsKey(who) || Story.name(who) != null ? characterName(who) : null;
    var acts = new ArrayList<Act>();
    boolean anyOpen = false;
    for (int i = 0; i < n.options().size(); i++) {
      var o = n.options().get(i);
      boolean conditions = met(p, d, o);
      if (!conditions && !o.show()) continue;
      Component why = null;
      var missing = missing(p, o);
      if (!conditions) why = o.why().isEmpty() ? T.tr("Not open to you.") : Component.translatable(o.why());
      else if (missing != null) why = T.tr("You need %s", missing);
      else if (o.weight() == Weight.DEFINING && book(p).decidedAnywhere(decisionNode(sc, n))) why = T.tr("You have already made this choice.");
      Component tag = tag(o);
      Component confirm = o.weight() != Weight.DEFINING ? null : o.confirm().isEmpty() ? T.tr("This cannot be undone.") : Component.translatable(o.confirm());
      var view = new Opt(Component.translatable(o.text()), tag, why != null, why == null ? Component.empty() : why, o.weight().ordinal());
      anyOpen |= why == null;
      int index = i;
      acts.add(new Act(view, () -> met(p, d, o) && missing(p, o) == null && !(o.weight() == Weight.DEFINING && book(p).decidedAnywhere(decisionNode(sc, n))), confirm, () -> take(p, d, s, sc, n, index)));
    }
    if (n.options().isEmpty()) acts.add(act(T.tr("Continue."), null, () -> home(p, d, s, Component.empty())));
    else if (!anyOpen) acts.add(act(T.tr("Not now."), null, () -> home(p, d, s, Component.empty())));
    return new Page(speaker, narrator, Component.translatable(n.line()), note, slots(p, d), acts);
  }

  private static Component tag(Option o) {
    MutableComponent out = null;
    for (var e : o.effects()) {
      Component part = null;
      if (e.startsWith("take:")) part = T.tr("Gives up %s", stack(e.substring(5)));
      else if (e.startsWith("quest.start:")) part = T.tr("Quest");
      else if (e.startsWith("quest.complete:")) part = T.tr("Turn in");
      else if (e.equals("trade")) part = T.tr("Trade");
      else if (e.startsWith("teach:")) part = T.tr("Lesson");
      if (part == null) continue;
      if (out == null) out = Component.empty().append(part);
      else out.append(" · ").append(part);
    }
    return out == null ? Component.empty() : out;
  }

  private static Component stack(String spec) {
    int star = spec.lastIndexOf('*');
    if (itemId(spec).equals(Quests.MONEY)) return Coins.words(count(spec));
    var name = new ItemStack(Quests.itemOf(star < 0 ? spec : spec.substring(0, star))).getHoverName();
    int n = star < 0 ? 1 : count(spec);
    return n == 1 ? name : T.tr("%s ×%s", name, n);
  }

  private static int count(String spec) {
    int star = spec.lastIndexOf('*');
    try {
      return star < 0 ? 1 : Math.clamp(Integer.parseInt(spec.substring(star + 1)), 1, 6400);
    } catch (NumberFormatException e) {
      return 1;
    }
  }

  private static String itemId(String spec) {
    int star = spec.lastIndexOf('*');
    return star < 0 ? spec : spec.substring(0, star);
  }

  /** What an option would take that the player does not carry, or null. */
  private static Component missing(ServerPlayer p, Option o) {
    if (p.isCreative()) return null;
    for (var e : o.effects())
      if (e.startsWith("take:") && Quests.count(p, itemId(e.substring(5))) < count(e.substring(5))) return stack(e.substring(5));
    return null;
  }

  private static boolean met(ServerPlayer p, Denizen d, Option o) {
    for (var c : o.cond()) if (!test(p, d.faction(), c)) return false;
    return true;
  }

  private static String decisionNode(Script sc, Node n) {
    return sc.id() + "." + n.id();
  }

  /**
   * Takes option {@code index} of a node: records the decision, applies the effects and moves on. An option pays (items, esteem,
   * conscience, grudge, ripples, rumours, lessons) once per player, however the scene is left and entered again.
   */
  private static void take(ServerPlayer p, Denizen d, Session s, Script sc, Node n, int index) {
    var o = n.options().get(index);
    var b = book(p);
    var key = sc.id() + "." + n.id() + "." + (index + 1);
    boolean pay = !b.taken.contains(key);
    var plain = new ArrayList<String>();
    for (var e : o.effects()) if (!e.startsWith("esteem:")) plain.add(e);
    var parsed = Quests.Fx.parse(plain);
    var fx = new Quests.Fx(parsed.conscience(), parsed.flags(), parsed.unflags(), d.faction(), 0, parsed.grudge(), parsed.ripples());
    if (o.weight() == Weight.MINOR) {
      if (pay) Quests.applyOnce(p, fx);
    } else {
      var res = Quests.decide(p, null, decisionNode(sc, n), o.text(), o.weight(), fx);
      if (res != Quests.Decided.RECORDED) pay = false;
      if (o.weight() == Weight.DEFINING && res != Quests.Decided.RECORDED) return;
    }
    if (b.taken.size() < QuestData.TAKEN) b.taken.add(key);
    var notes = new ArrayList<Component>();
    boolean trade = false;
    for (var e : o.effects()) {
      if (e.startsWith("quest.start:")) notes.add(start(p, d, e.substring(12)));
      else if (e.startsWith("quest.complete:")) {
        for (var q : new ArrayList<>(b.quests)) if (q.state == State.READY && q.template.equals(e.substring(15)) && q.faction == d.faction()) Quests.turnIn(p, q);
      } else if (e.startsWith("quest.advance:")) Quests.deliver(p, d.getUUID());
      else if (e.startsWith("quest.fail:")) {
        for (var q : new ArrayList<>(b.quests)) if (q.state.live() && q.template.equals(e.substring(11)) && q.faction == d.faction()) Quests.fail(p, q, "scene");
      } else if (e.equals("trade")) trade = true;
      else if (!pay) continue;
      else if (e.startsWith("esteem:")) esteem(p, d, e);
      else if (e.startsWith("take:")) Quests.take(p, itemId(e.substring(5)), count(e.substring(5)));
      else if (e.equals("give:" + Quests.MONEY + "*" + count(e))) {
        Coins.add(p, count(e));
        notes.add(T.tr("You receive %s", Coins.words(count(e))));
      } else if (e.startsWith("give:")) {
        var item = Quests.itemOf(itemId(e.substring(5)));
        var st = new ItemStack(item, count(e.substring(5)));
        if (!st.isEmpty()) {
          Quests.give(p, st);
          notes.add(T.tr("You receive %s", stack(e.substring(5))));
        }
      } else if (e.startsWith("rumour:")) {
        if (b.heard.size() < QuestData.HEARD) b.heard.add(e.substring(7));
      } else if (e.startsWith("teach:")) Quests.teach(p, b, e.substring(6));
      else if (Story.handles(e)) {
        var shown = Story.effect(p, e);
        if (shown != null) notes.add(shown);
      }
    }
    Quests.dirty(Quests.server(p));
    Journals.changed(p);
    if (trade) {
      if (o.go().equals("end") || sc.nodes().get(o.go()) != null && sc.nodes().get(o.go()).end()) finish(p, sc);
      trade(p, d);
      return;
    }
    var note = notes.isEmpty() ? Component.empty() : join(notes);
    if (o.go().equals("end")) {
      finish(p, sc);
      home(p, d, s, note);
    } else node(p, d, s, sc, o.go(), note);
  }

  private static Component start(ServerPlayer p, Denizen d, String family) {
    var q = DialogueQuests.offered(p, d, family);
    if (q == null) q = DialogueQuests.offer(p, d, family);
    if (q != null && Quests.accept(p, q)) {
      var b = book(p);
      if (b.pinned.isEmpty()) b.pinned = q.id.toString();
      return T.tr("Written in your Journal: %s", DialogueQuests.text(q, "title"));
    }
    var b = book(p);
    Quests.setFlag(b, "promised:" + family);
    return T.tr("You have given your word. There is nothing to be done about it yet.");
  }

  private static void esteem(ServerPlayer p, Denizen d, String effect) {
    var parts = effect.split(":");
    int faction = d.faction();
    if (parts.length > 2) {
      faction = -1;
      for (int i = 0; i < Denizens.FACTIONS.length; i++) if (Denizens.FACTIONS[i].id().equals(parts[1]) || Integer.toString(i).equals(parts[1])) faction = i;
    }
    if (faction < 0) return;
    int by;
    try {
      by = Integer.parseInt(parts[parts.length - 1].replace("+", ""));
    } catch (NumberFormatException e) {
      return;
    }
    var s = Quests.server(p);
    WorldBrain.get(s).adjustEsteem(p.getUUID(), p.getPlainTextName(), faction, by, Quests.clock(s));
  }

  // ------------------------------------------------------------------ conditions

  /** One condition of the scripts (tools/dialogue_lib.py), for a player speaking with a resident of a faction. An unknown one is false. */
  static boolean test(ServerPlayer p, int faction, String cond) {
    try {
      int op = cond.indexOf(">=");
      boolean atLeast = op > 0;
      if (op < 0) op = cond.indexOf("<=");
      var s = Quests.server(p);
      var brain = WorldBrain.get(s);
      if (op > 0 && !cond.startsWith("knowledge:")) {
        int want = Integer.parseInt(cond.substring(op + 2));
        int have =
            switch (cond.substring(0, op)) {
              case "esteem" -> brain.esteem(p.getUUID(), faction);
              case "rung" -> brain.rung(p.getUUID(), faction);
              case "level" -> Web.level(p);
              case "stage" -> Noctis.stage(p);
              case "conscience" -> Quests.conscience(p);
              default -> throw new IllegalArgumentException(cond);
            };
        return atLeast ? have >= want : have <= want;
      }
      int colon = cond.indexOf(':');
      if (colon < 0) return false;
      String kind = cond.substring(0, colon), arg = cond.substring(colon + 1);
      var b = Quests.peek(p);
      switch (kind) {
        case "flag":
          return hasFlag(b, arg);
        case "!flag":
          return !hasFlag(b, arg);
        case "pact":
          return Noctis.get(p, "path") == List.of("", "vampire", "werewolf", "hunter").indexOf(arg);
        case "line": {
          int line = Bloodline.line(p);
          return line >= 0 && Bloodline.LINES[line].id().equals(arg);
        }
        case "art": {
          int i = Arts.index(arg);
          return i >= 0 && (Web.knows(p, i) || Lessons.knows(p, Arts.ALL.get(i)));
        }
        case "quest": {
          if (b == null) return false;
          int eq = arg.indexOf('=');
          var state = State.valueOf(arg.substring(eq + 1));
          for (var q : b.quests) if (q.state == state && q.template.equals(arg.substring(0, eq))) return true;
          return false;
        }
        case "time":
          return NpcBrain.night((ServerLevel) p.level()) == arg.equals("night");
        case "moon":
          return moon(p) == (arg.equals("full") ? MoonPhase.FULL_MOON : MoonPhase.NEW_MOON);
        case "item":
          return Quests.count(p, itemId(arg)) >= count(arg);
        case "knowledge": {
          int want = Integer.parseInt(arg.substring(arg.indexOf(">=") + 2));
          if (want <= 0) return true;
          for (var list : Nemesis.data(s).fac) for (var n : list) if (n.alive() && n.knowledge(p.getUUID()) >= want) return true;
          return false;
        }
        case "nemesis":
          for (var list : Nemesis.data(s).fac) for (var n : list) if (n.alive()) return true;
          return false;
        case "settlement": {
          var home = brain.nearest(p.level().dimension().identifier(), p.getBlockX(), p.getBlockZ(), 256);
          return home != null && home.state() != WorldBrain.SState.values()[0];
        }
        default:
          // trait: belongs to the Nemesis scenes, which this runtime does not open yet
          return false;
      }
    } catch (RuntimeException e) {
      return false;
    }
  }

  private static boolean hasFlag(Book b, String flag) {
    if (b == null) return false;
    if (flag.startsWith("seen_") && b.seen.contains(flag.substring(5))) return true;
    return b.flags.contains(flag);
  }

  // ------------------------------------------------------------------ events

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener((net.neoforged.neoforge.event.server.ServerStartingEvent e) -> DialogueScripts.preload());
    bus.addListener(ServerTickEvent.Post.class, Perf.w("Dialogue.tick", (ServerTickEvent.Post e) -> {
      var server = e.getServer();
      if (server.getTickCount() % 10 != 0) return;
      if (!SESSIONS.isEmpty())
        for (var s : new ArrayList<>(SESSIONS.values())) {
          var p = server.getPlayerList().getPlayer(s.player);
          if (p == null) SESSIONS.remove(s.player);
          else if (!holds(p, s)) close(p);
        }
      if (server.getTickCount() % 20 == 10) Journals.tick(server);
    }));
    bus.addListener((PlayerEvent.PlayerLoggedOutEvent e) -> {
      SESSIONS.remove(e.getEntity().getUUID());
      Journals.LAST.remove(e.getEntity().getUUID());
    });
    bus.addListener((ServerStoppedEvent e) -> {
      SESSIONS.clear();
      Journals.LAST.clear();
    });
  }
}
