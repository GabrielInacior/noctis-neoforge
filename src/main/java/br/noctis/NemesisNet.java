package br.noctis;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import io.netty.buffer.ByteBuf;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/**
 * What a client is allowed to know of the Nemesis system (docs/NEMESIS.md section 7). The server builds every page of the Clans
 * screen for one player and leaves out what that player has not learned: a name needs knowledge 1, a trait knowledge 2, its flaw
 * knowledge 3. Nothing is filtered on the client. {@link Plate} is the same idea for the body the player is looking at.
 */
final class NemesisNet {
  private NemesisNet() {}

  private static <T extends CustomPacketPayload> CustomPacketPayload.Type<T> id(String path) {
    return new CustomPacketPayload.Type<>(Identifier.fromNamespaceAndPath("noctis", path));
  }

  private static void text(RegistryFriendlyByteBuf b, Component c) {
    ComponentSerialization.TRUSTED_STREAM_CODEC.encode(b, c == null ? Component.empty() : c);
  }

  private static Component text(RegistryFriendlyByteBuf b) {
    return ComponentSerialization.TRUSTED_STREAM_CODEC.decode(b);
  }

  private static void texts(RegistryFriendlyByteBuf b, List<Component> list) {
    b.writeVarInt(list.size());
    for (var c : list) text(b, c);
  }

  private static List<Component> texts(RegistryFriendlyByteBuf b) {
    int n = Math.min(256, b.readVarInt());
    var out = new ArrayList<Component>();
    for (int i = 0; i < n; i++) out.add(text(b));
    return out;
  }

  /** One trait as this player knows it. {@code flaw} is empty until knowledge 3. */
  record Known(Component name, Component perk, Component flaw, Component tell) {}

  /**
   * One Nemesis as this player knows it. {@code rival} is the id of its rival when the player knows of the feud. {@code hidden} is how
   * many traits it has that the player has not learned. {@code where} is empty when the player does not know where it was last seen;
   * {@code here} says that place is in the player's dimension, so it can be tracked.
   */
  record Card(String id, int rank, int state, int knowledge, Component name, Component rankName, Component epithet, List<Known> traits, int hidden, List<Component> memories,
      int kills, int scars, int seed, int mask, int look, String rival, Component where, boolean here, int x, int z, boolean captive, boolean mine, boolean ready,
      boolean heir, MoleFile mole, Dossier dossier) {
    void write(RegistryFriendlyByteBuf b) {
      b.writeUtf(id);
      b.writeVarInt(rank);
      b.writeVarInt(state);
      b.writeVarInt(knowledge);
      text(b, name);
      text(b, rankName);
      text(b, epithet);
      b.writeVarInt(traits.size());
      for (var t : traits) {
        text(b, t.name);
        text(b, t.perk);
        text(b, t.flaw);
        text(b, t.tell);
      }
      b.writeVarInt(hidden);
      texts(b, memories);
      b.writeVarInt(kills);
      b.writeVarInt(scars);
      b.writeVarInt(seed);
      b.writeVarInt(mask);
      b.writeVarInt(look);
      b.writeUtf(rival);
      text(b, where);
      b.writeBoolean(here);
      b.writeInt(x);
      b.writeInt(z);
      b.writeBoolean(captive);
      b.writeBoolean(mine);
      b.writeBoolean(ready);
      b.writeBoolean(heir);
      mole.write(b);
      dossier.write(b);
    }

    static Card read(RegistryFriendlyByteBuf b) {
      String id = b.readUtf();
      int rank = b.readVarInt(), state = b.readVarInt(), knowledge = b.readVarInt();
      Component name = text(b), rankName = text(b), epithet = text(b);
      int tn = Math.min(16, b.readVarInt());
      var traits = new ArrayList<Known>();
      for (int i = 0; i < tn; i++) traits.add(new Known(text(b), text(b), text(b), text(b)));
      return new Card(id, rank, state, knowledge, name, rankName, epithet, traits, b.readVarInt(), texts(b),
          b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readUtf(), text(b), b.readBoolean(), b.readInt(), b.readInt(), b.readBoolean(), b.readBoolean(), b.readBoolean(), b.readBoolean(), MoleFile.read(b), Dossier.read(b));
    }
  }

  /**
   * What the player has pieced together about who a Nemesis is: how it fights and what it fears (persona), where it came from (history),
   * who it is tied to (ties), what the chronicle says of it (timeline), what is on its head and where to look for it. Each part is cut to
   * what the player knows: a face is style and weapon, a fight adds the origin and the ties, a file adds the turning point, the want, the
   * secret and the weakness behind a fear.
   */
  record Dossier(List<Component> persona, List<Component> history, List<Component> ties, List<Component> timeline, int bounty, Component find, int post, boolean wanted,
      List<Component> habits, List<Component> life, List<Component> quotes, List<Component> bonds) {
    static final Dossier NONE = new Dossier(List.of(), List.of(), List.of(), List.of(), 0, Component.empty(), -1, false, List.of(), List.of(), List.of(), List.of());

    void write(RegistryFriendlyByteBuf b) {
      texts(b, persona);
      texts(b, history);
      texts(b, ties);
      texts(b, timeline);
      b.writeVarInt(bounty);
      text(b, find);
      b.writeVarInt(post + 1);
      b.writeBoolean(wanted);
      texts(b, habits);
      texts(b, life);
      texts(b, quotes);
      texts(b, bonds);
    }

    static Dossier read(RegistryFriendlyByteBuf b) {
      return new Dossier(texts(b), texts(b), texts(b), texts(b), b.readVarInt(), text(b), b.readVarInt() - 1, b.readBoolean(), texts(b), texts(b), texts(b), texts(b));
    }
  }

  /**
   * What the player may read and do about a Nemesis that is their Mole (docs/PLAN_NEMESIS_CORE.md, Phase 2). {@code loyalty} is -1 for
   * everyone else. {@code frame} names the one a forged proof would drive out and is empty when none can be; {@code orders} is the
   * Orders in force (bit 0 stand down, bit 1 open the Seat) and {@code orderable} says the Mole may be given Orders at all.
   */
  record MoleFile(int loyalty, int suspicion, Component watched, Component climb, Component frame, boolean supply, boolean orderable, int orders, boolean seat) {
    static final MoleFile NONE = new MoleFile(-1, 0, Component.empty(), Component.empty(), Component.empty(), false, false, 0, false);

    void write(RegistryFriendlyByteBuf b) {
      b.writeVarInt(loyalty + 1);
      if (loyalty < 0) return;
      b.writeVarInt(suspicion);
      text(b, watched);
      text(b, climb);
      text(b, frame);
      b.writeBoolean(supply);
      b.writeBoolean(orderable);
      b.writeVarInt(orders);
      b.writeBoolean(seat);
    }

    static MoleFile read(RegistryFriendlyByteBuf b) {
      int loyalty = b.readVarInt() - 1;
      if (loyalty < 0) return NONE;
      return new MoleFile(loyalty, b.readVarInt(), text(b), text(b), text(b), b.readBoolean(), b.readBoolean(), b.readVarInt(), b.readBoolean());
    }
  }

  /**
   * One edge of the relations graph as this player may read it (docs/NEMESIS.md, "Depth round"): {@code a} and {@code b} are the ids of two
   * Nemeses, or a faction node ({@link NemesisData#factionNode}), {@code kind} the ordinal of a {@link NemesisBonds.Rel} and {@code w} its weight.
   */
  record Link(String a, String b, int kind, int w) {}

  /** A person who is at the far end of a {@link Link} but not on this page: its name, its clan and its rank. */
  record Outer(String id, Component name, int faction, int rank) {}

  /** A settlement of the faction. */
  record Place(Component name, int x, int z, int tier, Component state) {}

  /** How the faction stands with another one. */
  record Tie(int faction, int value, Component state) {}

  /** One page of the Clans screen: everything about one faction, for one player. */
  record Pages(boolean open, int faction, int pact, int esteem, int grudge, int rung, Component elder, List<Card> cards, List<Component> chronicle, List<Place> places, List<Tie> ties,
      List<Link> links, List<Outer> outer) implements CustomPacketPayload {
    static final Type<Pages> TYPE = id("nemesis_pages");
    static final StreamCodec<RegistryFriendlyByteBuf, Pages> CODEC = StreamCodec.of(Pages::write, Pages::read);

    private static void write(RegistryFriendlyByteBuf b, Pages p) {
      b.writeBoolean(p.open);
      b.writeVarInt(p.faction);
      b.writeVarInt(p.pact);
      b.writeInt(p.esteem);
      b.writeVarInt(p.grudge);
      b.writeVarInt(p.rung);
      text(b, p.elder);
      b.writeVarInt(p.cards.size());
      for (var c : p.cards) c.write(b);
      texts(b, p.chronicle);
      b.writeVarInt(p.places.size());
      for (var s : p.places) {
        text(b, s.name);
        b.writeInt(s.x);
        b.writeInt(s.z);
        b.writeVarInt(s.tier);
        text(b, s.state);
      }
      b.writeVarInt(p.ties.size());
      for (var t : p.ties) {
        b.writeVarInt(t.faction);
        b.writeInt(t.value);
        text(b, t.state);
      }
      b.writeVarInt(p.links.size());
      for (var k : p.links) {
        b.writeUtf(k.a);
        b.writeUtf(k.b);
        b.writeVarInt(k.kind);
        b.writeVarInt(k.w);
      }
      b.writeVarInt(p.outer.size());
      for (var o : p.outer) {
        b.writeUtf(o.id);
        text(b, o.name);
        b.writeVarInt(o.faction);
        b.writeVarInt(o.rank);
      }
    }

    private static Pages read(RegistryFriendlyByteBuf b) {
      boolean open = b.readBoolean();
      int faction = b.readVarInt(), pact = b.readVarInt(), esteem = b.readInt(), grudge = b.readVarInt(), rung = b.readVarInt();
      var elder = text(b);
      int n = Math.min(64, b.readVarInt());
      var cards = new ArrayList<Card>();
      for (int i = 0; i < n; i++) cards.add(Card.read(b));
      var chronicle = texts(b);
      int pn = Math.min(64, b.readVarInt());
      var places = new ArrayList<Place>();
      for (int i = 0; i < pn; i++) places.add(new Place(text(b), b.readInt(), b.readInt(), b.readVarInt(), text(b)));
      int tn = Math.min(32, b.readVarInt());
      var ties = new ArrayList<Tie>();
      for (int i = 0; i < tn; i++) ties.add(new Tie(b.readVarInt(), b.readInt(), text(b)));
      int ln = Math.min(LINKS, b.readVarInt());
      var links = new ArrayList<Link>();
      for (int i = 0; i < ln; i++) links.add(new Link(b.readUtf(), b.readUtf(), b.readVarInt(), b.readVarInt()));
      int on = Math.min(OUTER, b.readVarInt());
      var outer = new ArrayList<Outer>();
      for (int i = 0; i < on; i++) outer.add(new Outer(b.readUtf(), text(b), b.readVarInt(), b.readVarInt()));
      return new Pages(open, faction, pact, esteem, grudge, rung, elder, cards, chronicle, places, ties, links, outer);
    }

    public Type<Pages> type() {
      return TYPE;
    }
  }

  /** What the player asks: a faction's page, a visit to a prisoner, or a turned Nemesis at their side. */
  record Ask(int action, int faction, String id) implements CustomPacketPayload {
    static final int OPEN = 0, REFRESH = 1, VISIT = 2, SUMMON = 3, SUPPLY = 4, FRAME = 5, STAND_DOWN = 6, OPEN_SEAT = 7, POST = 8;
    static final Type<Ask> TYPE = NemesisNet.id("nemesis_ask");
    static final StreamCodec<ByteBuf, Ask> CODEC =
        StreamCodec.composite(ByteBufCodecs.VAR_INT, Ask::action, ByteBufCodecs.VAR_INT, Ask::faction, ByteBufCodecs.stringUtf8(48), Ask::id, Ask::new);

    public Type<Ask> type() {
      return TYPE;
    }
  }

  /** The strip over the screen for the Nemesis in front of the player. {@code entity} -1 takes it away. */
  record Plate(int entity, Component name, Component epithet, List<Component> traits, int hidden, int rank, int color, boolean downed, boolean mine) implements CustomPacketPayload {
    static final Type<Plate> TYPE = id("nemesis_plate");
    static final StreamCodec<RegistryFriendlyByteBuf, Plate> CODEC =
        StreamCodec.of(
            (b, p) -> {
              b.writeVarInt(p.entity + 1);
              text(b, p.name);
              text(b, p.epithet);
              texts(b, p.traits);
              b.writeVarInt(p.hidden);
              b.writeVarInt(p.rank);
              b.writeInt(p.color);
              b.writeBoolean(p.downed);
              b.writeBoolean(p.mine);
            },
            b -> new Plate(b.readVarInt() - 1, text(b), text(b), texts(b), b.readVarInt(), b.readVarInt(), b.readInt(), b.readBoolean(), b.readBoolean()));

    static Plate none() {
      var e = Component.empty();
      return new Plate(-1, e, e, List.of(), 0, 0, 0, false, false);
    }

    public Type<Plate> type() {
      return TYPE;
    }
  }

  static void register(PayloadRegistrar r) {
    r.playToClient(Pages.TYPE, Pages.CODEC)
        .playToClient(Plate.TYPE, Plate.CODEC)
        .playToServer(Ask.TYPE, Ask.CODEC, (msg, ctx) -> {
          if (ctx.player() instanceof ServerPlayer p) ask(p, msg);
        });
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("NemesisNet.plates", NemesisNet::plates));
    NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent e) -> {
      SHOWN.remove(e.getEntity().getUUID());
      HELD.remove(e.getEntity().getUUID());
    });
  }

  private static void send(ServerPlayer p, CustomPacketPayload payload) {
    if (p.connection != null && p.connection.hasChannel(payload.type())) Perf.send(p, payload);
  }

  static void ask(ServerPlayer p, Ask msg) {
    if (!Nemesis.enabled()) return;
    var s = ((ServerLevel) p.level()).getServer();
    int f = Math.clamp(msg.faction, 0, NemesisData.F - 1);
    switch (msg.action) {
      case Ask.OPEN, Ask.REFRESH -> send(p, pages(p, msg.faction < 0 ? firstFor(p) : f, msg.action == Ask.OPEN));
      case Ask.VISIT -> {
        var n = Nemesis.data(s).get(NemesisData.uuid(msg.id));
        if (n != null) NemesisTalk.visit(p, n);
      }
      case Ask.SUMMON -> {
        var n = Nemesis.data(s).get(NemesisData.uuid(msg.id));
        if (n == null || !p.getUUID().equals(n.turned)) return;
        if (NemesisVerbs.summon(p, n) == null) p.sendOverlayMessage(T.tr("They cannot come to you now."));
        send(p, pages(p, n.faction, false));
      }
      case Ask.SUPPLY, Ask.FRAME, Ask.STAND_DOWN, Ask.OPEN_SEAT -> {
        var n = Nemesis.data(s).get(NemesisData.uuid(msg.id));
        if (n == null || !p.getUUID().equals(n.turned)) return;
        var why = Mole.deed(p, n, msg.action);
        if (why != null) p.sendOverlayMessage(why);
        send(p, pages(p, n.faction, false));
      }
      case Ask.POST -> {
        var n = Nemesis.data(s).get(NemesisData.uuid(msg.id));
        if (n == null || !p.getUUID().equals(n.turned)) return;
        var next = NemesisLife.Post.of((NemesisLife.post(n).ordinal() + 1) % NemesisLife.Post.values().length);
        NemesisLife.post(n, next);
        if (next == NemesisLife.Post.HUNT && (n.vow == null || Nemesis.data(s).get(n.vow) == null)) n.vow = NemesisLife.huntTarget(Nemesis.data(s), n);
        Nemesis.data(s).setDirty();
        p.sendOverlayMessage(T.tr("%s: %s", n.name, T.tr(next.label)));
        send(p, pages(p, n.faction, false));
      }
      default -> {}
    }
  }

  /** The faction the screen opens on: the one that holds the most against the player, else the first that knows them. */
  static int firstFor(ServerPlayer p) {
    var d = Nemesis.data(((ServerLevel) p.level()).getServer());
    int best = 0, score = -1;
    for (int f = 0; f < NemesisData.F; f++) {
      int v = 0;
      for (var n : d.fac[f]) if (n.state != State.DEAD) v += n.knowledge(p.getUUID()) * 4 + (NemesisBody.newest(n, p.getUUID()) != null ? 12 : 0);
      if (v > score) {
        score = v;
        best = f;
      }
    }
    return best;
  }

  static Pages pages(ServerPlayer p, int f, boolean open) {
    var l = (ServerLevel) p.level();
    var s = l.getServer();
    var d = Nemesis.data(s);
    long now = Nemesis.clock(d, l.getGameTime());
    Nemesis.ensureSeeded(d, f, now);
    var brain = WorldBrain.get(s);
    int dim = brain.dim(l.dimension().identifier());
    var list = new ArrayList<>(d.fac[f]);
    list.sort(Comparator.comparingInt((Rec n) -> n.state.seated() ? 0 : 1).thenComparing(n -> -n.rank).thenComparing(n -> -Nemesis.power(n)).thenComparing(n -> n.name));
    var cards = new ArrayList<Card>();
    for (var n : list) {
      if (cards.size() >= 40) break;
      // the dead and the gone are shown only to somebody who knew them
      if (!n.state.seated() && n.knowledge(p.getUUID()) == 0 && !p.getUUID().equals(n.turned)) continue;
      cards.add(card(d, n, p.getUUID(), now, dim));
    }
    var chronicle = new ArrayList<Component>();
    for (var it = d.chronicle.descendingIterator(); it.hasNext() && chronicle.size() < 60;) {
      var e = it.next();
      if (e.faction == f) chronicle.add(Component.empty().append(T.tr("Day %s", e.time / Nemesis.DAY)).append("  ").append(Nemesis.line(e)));
    }
    var places = new ArrayList<Place>();
    for (var st : brain.settlementsOf(f)) {
      if (places.size() >= 24) break;
      places.add(new Place(PlaceNames.label(st), st.x, st.z, st.tier, T.tr(st.state().label)));
    }
    var ties = new ArrayList<Tie>();
    for (int o = 0; o < NemesisData.F; o++) if (o != f) ties.add(new Tie(o, brain.relation(f, o), T.tr(brain.stateOf(f, o).label)));
    var links = new ArrayList<Link>();
    var outer = new ArrayList<Outer>();
    bonds(d, p.getUUID(), list, cards, links, outer);
    return new Pages(open, f, Noctis.get(p, "path"), brain.esteem(p.getUUID(), f), brain.grudge(p.getUUID(), f), brain.rung(p.getUUID(), f), Compact.elderLine(d, f), cards, chronicle, places, ties, links, outer);
  }

  /** The most edges and outer people a page carries. */
  static final int LINKS = 90, OUTER = 24;

  /**
   * The relations of the people on a page, cut to what the player knows: an edge is shown when the player knows one end at level 2 (a
   * lover, a debt and a plot at level 3). A person off the page is shown as an outer node only when the player has met it.
   */
  static void bonds(NemesisData d, UUID player, List<Rec> list, List<Card> cards, List<Link> links, List<Outer> outer) {
    var onPage = new java.util.HashSet<String>();
    for (var c : cards) onPage.add(c.id());
    var recs = new ArrayList<Rec>();
    for (var n : list) if (onPage.contains(n.id.toString())) recs.add(n);
    var edges = new ArrayList<>(NemesisBonds.edges(d, recs));
    edges.sort(Comparator.comparingInt((NemesisBonds.Edge e) -> -e.w()).thenComparing(e -> e.kind().ordinal()));
    var seen = new java.util.HashSet<String>();
    for (var e : edges) {
      if (links.size() >= LINKS) break;
      var a = d.get(e.a());
      var b = d.get(e.b());
      int ka = a == null ? 0 : knows(a, player), kb = b == null ? 0 : knows(b, player);
      int need = e.kind() == NemesisBonds.Rel.LOVER || e.kind() == NemesisBonds.Rel.DEBT || e.kind() == NemesisBonds.Rel.PLOT ? 3 : 2;
      if (Math.max(ka, kb) < need) continue;
      // an end that is a person must be one the player has met, a faction node is always known
      if (a != null && ka < 1 || b != null && kb < 1) continue;
      if (a == null && NemesisData.factionOf(e.a()) < 0 || b == null && NemesisData.factionOf(e.b()) < 0) continue;
      for (var o : new Rec[] {a, b}) {
        if (o != null && !onPage.contains(o.id.toString()) && seen.add(o.id.toString()) && outer.size() < OUTER) outer.add(new Outer(o.id.toString(), Component.literal(o.name), o.faction, o.rank));
      }
      links.add(new Link(e.a().toString(), e.b().toString(), e.kind().ordinal(), e.w()));
    }
    // an edge to a person that did not fit as an outer node is dropped
    var known = new java.util.HashSet<String>(onPage);
    for (var o : outer) known.add(o.id());
    links.removeIf(k -> {
      for (var end : new String[] {k.a(), k.b()}) {
        var id = NemesisData.uuid(end);
        if (id != null && NemesisData.factionOf(id) < 0 && !known.contains(end)) return true;
      }
      return false;
    });
  }

  /** What a player knows of a Nemesis, with the rule the cards use: the head of a clan is no secret, a recruit or a prisoner is known well. */
  private static int knows(Rec n, UUID player) {
    int k = n.knowledge(player);
    if (n.rank == Nemesis.MAX_RANK && n.state.seated()) k = Math.max(k, 1);
    if (player.equals(n.turned) || player.equals(n.captor)) k = Math.max(k, 2);
    return k;
  }

  /** One Nemesis as one player knows it. The head of a clan is no secret. */
  static Card card(NemesisData d, Rec n, UUID player, long now, int dim) {
    return card(d, n, player, now, dim, false);
  }

  /**
   * The card of a Nemesis for one player. {@code lite} leaves out what a plate over a head does not show (the memories, where it was seen, the dossier
   * and the mole file): the plates are rebuilt for every player near a Nemesis every ten ticks and used to build all of it each time.
   */
  static Card card(NemesisData d, Rec n, UUID player, long now, int dim, boolean lite) {
    int k = n.knowledge(player);
    boolean mine = player.equals(n.turned), captive = player.equals(n.captor);
    if (n.rank == Nemesis.MAX_RANK && n.state.seated()) k = Math.max(k, 1);
    if (mine || captive) k = Math.max(k, 2);
    int bloc = n.bloc();
    var traits = new ArrayList<Known>();
    int[] all = NemesisTraits.of(n.traits);
    if (k >= 2)
      for (int bit : all) {
        var t = NemesisTraits.POOL[bloc][bit];
        boolean weak = k >= 3 || NemesisQuirks.found(n, player, bit);
        traits.add(new Known(T.tr(t.name()), T.tr(t.perk()), weak ? T.tr(t.flaw()) : Component.empty(), Component.empty()));
      }
    var memories = new ArrayList<Component>();
    if (!lite) for (var m : n.memory) if (player.equals(m.player)) memories.add(Component.empty().append(T.tr("Day %s", m.time / Nemesis.DAY)).append("  ").append(T.tr(m.kind.label)));
    Component name = k >= 1 ? Component.literal(n.name) : T.tr("Unknown");
    Component epithet = k >= 1 ? Nemesis.epithetText(n) : Component.empty();
    Component where = Component.empty();
    boolean here = false;
    int x = 0, z = 0;
    if (!lite && (k >= 1 && n.seenDim >= 0 && n.state != State.DEAD && NemesisBody.newest(n, player) != null || (mine && n.seenDim >= 0))) {
      var pos = BlockPos.of(n.seenPos);
      x = pos.getX();
      z = pos.getZ();
      here = n.seenDim == dim;
      long days = Math.max(0, (now - n.seenAt) / Nemesis.DAY);
      where = days == 0 ? T.tr("Seen today near %s, %s", x, z) : T.tr("Seen %s days ago near %s, %s", days, x, z);
    }
    String rival = "";
    if (k >= 2 && n.rival != null && d.get(n.rival) != null) rival = n.rival.toString();
    boolean shown = k >= 1;
    return new Card(n.id.toString(), n.rank, n.state.ordinal(), k, name, Nemesis.rankName(bloc, n.rank), epithet, traits, k >= 2 ? 0 : all.length, memories,
        k >= 1 ? n.kills : 0, shown ? n.scars : 0, shown ? NemesisLook.seed(n) : 0, k >= 2 ? n.traits : 0, shown ? NemesisPersona.look(n) : 0, rival, where, here, x, z, captive, mine, mine && NemesisVerbs.summonReady(n, now), n.heir && n.state != NemesisData.State.DEAD,
        mine && !lite ? mole(d, n, player, now) : MoleFile.NONE, lite ? Dossier.NONE : dossier(d, n, player, k, mine, now));
  }

  /** The dossier of a Nemesis for one player (see {@link Dossier}). Bounded: eight lines of timeline, the rest a handful. */
  static Dossier dossier(NemesisData d, Rec n, UUID player, int k, boolean mine) {
    return dossier(d, n, player, k, mine, d.chronicle.isEmpty() ? 0 : d.chronicle.peekLast().time);
  }

  static Dossier dossier(NemesisData d, Rec n, UUID player, int k, boolean mine, long now) {
    if (k < 1) return Dossier.NONE;
    var persona = new ArrayList<Component>();
    persona.add(NemesisPersona.style(n));
    persona.add(T.tr("Carries %s.", NemesisPersona.weapon(n)));
    persona.add(T.tr("Opens with \"%s\"", NemesisPersona.voice(n)));
    var pr = NemesisPersona.of(n);
    if (k >= 2) {
      persona.add(T.tr("Loves %s.", T.tr(NemesisPersona.LOVES[n.bloc()][pr.love()])));
      if (k >= 3) persona.add(T.tr("Fears %s.", T.tr(NemesisPersona.FEARS[n.bloc()][pr.fear()])));
      else persona.add(T.tr("Something frightens them. You do not know what."));
    }
    var history = new ArrayList<Component>();
    if (k >= 2) {
      var h = NemesisPersona.history(d, n, NemesisLife.place(n));
      for (int i = 0; i < 3 && i < h.size(); i++) if (i == 0 || k >= 3) history.add(h.get(i));
      if (k < 3) history.add(T.tr("There is more, and it is in their file."));
    }
    if (k >= 3 && NemesisPersona.hasSecret(n)) history.add(T.tr("Secret: %s", NemesisPersona.secret(n)));
    var ties = new ArrayList<Component>();
    if (k >= 2) {
      var m = d.get(n.mentor);
      if (m != null && m.state != State.DEAD) ties.add(T.tr("Trained by %s.", m.name));
      var kin = d.get(n.kin);
      if (kin != null && kin.state != State.DEAD) ties.add(T.tr("Kin of %s.", kin.name));
      var rival = d.get(n.rival);
      if (rival != null && n.feud) ties.add(T.tr("Sworn to settle it with %s.", rival.name));
      int pupils = NemesisLife.proteges(d, n);
      if (pupils > 0) ties.add(pupils == 1 ? T.tr("Trains one younger.") : T.tr("Trains %s younger ones.", pupils));
      var v = d.get(n.vow);
      if (v != null && v.state != State.DEAD) ties.add(T.tr("Has sworn vengeance on %s.", v.name));
      if (k >= 3) {
        var lover = d.get(n.lover);
        if (lover != null && lover.state != State.DEAD) ties.add(T.tr("Loves %s.", lover.name));
      }
      if (!n.heirloom.isEmpty()) ties.add(T.tr("Carries the weapon of %s.", n.heirloom));
    }
    var timeline = new ArrayList<Component>();
    for (var it = d.chronicle.descendingIterator(); it.hasNext() && timeline.size() < 8;) {
      var e = it.next();
      if (e.faction == n.faction && (e.a.equals(n.name) || e.b.equals(n.name))) timeline.add(Component.empty().append(T.tr("Day %s", e.time / Nemesis.DAY)).append("  ").append(Nemesis.line(e)));
    }
    Component find = Component.empty();
    if (n.state.seated() && k >= 2) find = T.tr("Home: %s. Most often abroad %s.", NemesisLife.place(n), n.bloc() == 2 ? T.tr("by day") : T.tr("after dark"));
    if (n.state == State.DEAD && n.graveDim >= 0 && k >= 2) {
      var g = BlockPos.of(n.grave);
      find = T.tr("Buried near %s, %s.", g.getX(), g.getZ());
    }
    int post = mine ? NemesisLife.post(n).ordinal() : -1;
    boolean wanted = n.state.seated() && !mine && (n.bounty > 0 || NemesisBody.remembers(n, player, Mem.KILLED_YOU, Mem.YOU_KILLED_KIN, Mem.KILLED_FRIEND, Mem.HUMILIATED, Mem.BETRAYED, Mem.STOLE_FROM, Mem.DECLINED));
    var habits = new ArrayList<Component>();
    if (k >= 2) {
      var type = NemesisArc.of(n);
      habits.add(T.tr("Temper: %s. %s", T.tr(type.label), T.tr(type.habit)));
      if (k >= 3) habits.add(T.tr("How to meet it: %s", T.tr(type.counter)));
      habits.addAll(NemesisArc.learned(n));
      if (NemesisArc.hunts(n, NemesisArc.hated(n)) && k >= 3) habits.add(T.tr("It hunts one pact above the rest."));
    }
    var life = new ArrayList<Component>();
    if (k >= 2) {
      for (var it = n.hist.descendingIterator(); it.hasNext() && life.size() < NemesisData.HIST;) {
        var b = it.next();
        // what was done to the player, or by them, is for whoever it happened to; the rest is for those who know it well
        boolean yours = player.equals(b.who);
        if (b.who != null && !yours && k < 3) continue;
        life.add(Component.empty().append(T.tr("Day %s", b.day)).append("  ").append(NemesisBonds.beat(n, b)));
      }
    }
    var quotes = new ArrayList<Component>();
    if (k >= 1) {
      long today = now / Nemesis.DAY;
      for (var it = n.quotes.descendingIterator(); it.hasNext();) {
        var q = it.next();
        if (player.equals(q.who)) quotes.add(Component.empty().append(T.tr("Day %s", q.day)).append("  ").append(T.tr("\"%s\"", NemesisLines.quoted(n, q, T.tr("you"), Math.max(today, q.day)))));
      }
    }
    var bonds = new ArrayList<Component>();
    if (k >= 2) {
      for (var e : NemesisBonds.edges(d, List.of(n))) {
        if (e.kind() == NemesisBonds.Rel.HOME) continue;
        if ((e.kind() == NemesisBonds.Rel.LOVER || e.kind() == NemesisBonds.Rel.DEBT || e.kind() == NemesisBonds.Rel.PLOT) && k < 3) continue;
        if (bonds.size() < 10 && (e.kind() == NemesisBonds.Rel.ALLY || e.kind() == NemesisBonds.Rel.HATE || e.kind() == NemesisBonds.Rel.DEBT || e.kind() == NemesisBonds.Rel.BETRAYED)) bonds.add(NemesisBonds.describe(d, e, n));
      }
    }
    return new Dossier(persona, history, ties, timeline, n.bounty, find, post, wanted, habits, life, quotes, bonds);
  }

  /** The Mole's file for its player: the numbers, the climb, what can be done today. */
  static MoleFile mole(NemesisData d, Rec n, UUID player, long now) {
    var framed = Mole.cannotFrame(d, n, player) == null ? Mole.above(d, n) : null;
    boolean orderable = n.rank == Nemesis.MAX_RANK && n.loyalty >= Mole.STRONG;
    boolean supply = n.gifted == 0 || now - n.gifted >= Nemesis.DAY;
    return new MoleFile(n.loyalty, n.suspicion, Mole.watched(n.suspicion), Mole.climb(d, n), framed == null ? Component.empty() : Nemesis.plain(framed), supply, orderable, n.orders & 0xff,
        Seat.ofFaction(n.faction) != null);
  }

  // ------------------------------------------------------------------ the strip over the screen

  private static final java.util.Map<UUID, Integer> SHOWN = new java.util.HashMap<>();
  /** The plate each player holds and when it was sent: an unchanged plate is not sent again for {@link #PLATE_REFRESH} ticks (it was sent twice a second, docs/PERFORMANCE.md). */
  private static final java.util.Map<UUID, Sent> HELD = new java.util.HashMap<>();
  static final int PLATE_REFRESH = 100;

  private record Sent(Plate plate, int tick) {}

  static void plates(ServerTickEvent.Post e) {
    if (!Nemesis.enabled() || e.getServer().getTickCount() % 10 != 4) return;
    if (NemesisBody.LIVE.isEmpty() && SHOWN.isEmpty()) return;
    var s = e.getServer();
    var d = Nemesis.data(s);
    for (var p : s.getPlayerList().getPlayers()) {
      var l = (ServerLevel) p.level();
      long scan0 = Perf.t();
      Mob best = null;
      double bd = 24 * 24;
      for (var entry : NemesisBody.LIVE.entrySet()) {
        if (!(l.getEntity(entry.getKey()) instanceof Mob m) || !m.isAlive()) continue;
        double dist = m.distanceToSqr(p);
        if (dist < bd) {
          bd = dist;
          best = m;
        }
      }
      var n = best == null ? null : Nemesis.bodyOf(d, best);
      Perf.end(">NemesisNet.plates.scan", scan0);
      if (n == null) {
        if (SHOWN.remove(p.getUUID()) != null) send(p, Plate.none());
        HELD.remove(p.getUUID());
        continue;
      }
      long card0 = Perf.t();
      var card = card(d, n, p.getUUID(), Nemesis.clock(d, l.getGameTime()), -1, true);
      var traits = new ArrayList<Component>();
      for (var t : card.traits) traits.add(t.name);
      int color = n.bloc() == 0 ? 0xffc0283c : n.bloc() == 1 ? 0xff6f9fc8 : 0xffd9a93c;
      var plate = new Plate(best.getId(), Component.empty().append(card.rankName).append(" ").append(card.knowledge >= 1 ? card.name : Component.literal(n.name)), card.epithet, traits, card.hidden, n.rank, color, NemesisVerbs.downed(best), card.mine);
      Perf.end(">NemesisNet.plates.card", card0);
      SHOWN.put(p.getUUID(), best.getId());
      int tick = s.getTickCount();
      var held = HELD.get(p.getUUID());
      if (held != null && tick - held.tick < PLATE_REFRESH && held.plate.equals(plate)) continue;
      HELD.put(p.getUUID(), new Sent(plate, tick));
      long send0 = Perf.t();
      send(p, plate);
      Perf.end(">NemesisNet.plates.send", send0);
    }
  }
}
