package br.noctis;

import io.netty.buffer.ByteBuf;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/**
 * The payloads of the dialogue screen, the Journal and the quest tracker. The server owns every scene: a client receives what to
 * draw ({@link View}) and answers with the number of an option ({@link Choose}); nothing a client sends names a scene, a node or an
 * effect.
 */
final class DialogueNet {
  private DialogueNet() {}

  private static <T extends CustomPacketPayload> CustomPacketPayload.Type<T> id(String path) {
    return new CustomPacketPayload.Type<>(Identifier.fromNamespaceAndPath("noctis", path));
  }

  private static void text(RegistryFriendlyByteBuf b, Component c) {
    ComponentSerialization.TRUSTED_STREAM_CODEC.encode(b, c == null ? Component.empty() : c);
  }

  private static Component text(RegistryFriendlyByteBuf b) {
    return ComponentSerialization.TRUSTED_STREAM_CODEC.decode(b);
  }

  private static void slots(RegistryFriendlyByteBuf b, Map<String, Component> m) {
    b.writeVarInt(m.size());
    for (var e : m.entrySet()) {
      b.writeUtf(e.getKey());
      text(b, e.getValue());
    }
  }

  private static Map<String, Component> slots(RegistryFriendlyByteBuf b) {
    int n = Math.min(64, b.readVarInt());
    var m = new LinkedHashMap<String, Component>();
    for (int i = 0; i < n; i++) m.put(b.readUtf(), text(b));
    return m;
  }

  /** One option as the client draws it. {@code weight} is the ordinal of {@link QuestData.Weight}. */
  record Opt(Component text, Component tag, boolean locked, Component why, int weight) {}

  /**
   * Everything the dialogue screen shows. {@code session} and {@code step} are echoed back by {@link Choose}. A closed view shuts the
   * screen. {@code confirm} is non-empty while the server waits for the confirmation of the defining option {@code confirmIndex}.
   * Texts may contain {slot} markers, which the client fills from {@code slots} after translating. {@code oath} is the bloodline of
   * an Elder of the Hall, so the screen can offer a look at its arms and arts, or -1.
   */
  record View(int session, int step, boolean closed, int entity, Component name, Component title, Component faction, Component speaker, boolean narrator, Component line, Component note,
      List<Opt> options, int confirmIndex, Component confirm, Map<String, Component> slots, int oath) implements CustomPacketPayload {
    static final Type<View> TYPE = id("dialogue_view");
    static final StreamCodec<RegistryFriendlyByteBuf, View> CODEC = StreamCodec.of(View::write, View::read);

    static View close() {
      var e = Component.empty();
      return new View(0, 0, true, -1, e, e, e, e, false, e, e, List.of(), -1, e, Map.of(), -1);
    }

    private static void write(RegistryFriendlyByteBuf b, View v) {
      b.writeVarInt(v.session);
      b.writeVarInt(v.step);
      b.writeBoolean(v.closed);
      b.writeVarInt(v.entity + 1);
      text(b, v.name);
      text(b, v.title);
      text(b, v.faction);
      text(b, v.speaker);
      b.writeBoolean(v.narrator);
      text(b, v.line);
      text(b, v.note);
      b.writeVarInt(v.options.size());
      for (var o : v.options) {
        text(b, o.text);
        text(b, o.tag);
        b.writeBoolean(o.locked);
        text(b, o.why);
        b.writeVarInt(o.weight);
      }
      b.writeVarInt(v.confirmIndex + 1);
      text(b, v.confirm);
      DialogueNet.slots(b, v.slots);
      b.writeVarInt(v.oath + 1);
    }

    private static View read(RegistryFriendlyByteBuf b) {
      int session = b.readVarInt(), step = b.readVarInt();
      boolean closed = b.readBoolean();
      int entity = b.readVarInt() - 1;
      Component name = text(b), title = text(b), faction = text(b), speaker = text(b);
      boolean narrator = b.readBoolean();
      Component line = text(b), note = text(b);
      int n = Math.min(32, b.readVarInt());
      var options = new ArrayList<Opt>();
      for (int i = 0; i < n; i++) options.add(new Opt(text(b), text(b), b.readBoolean(), text(b), b.readVarInt()));
      return new View(session, step, closed, entity, name, title, faction, speaker, narrator, line, note, options, b.readVarInt() - 1, text(b), DialogueNet.slots(b), b.readVarInt() - 1);
    }

    public Type<View> type() {
      return TYPE;
    }
  }

  /** The client's answer: an option number, or {@link #LEAVE} / {@link #BACK}. {@code confirmed} only counts for the option the server asked about. */
  record Choose(int session, int step, int index, boolean confirmed) implements CustomPacketPayload {
    static final int LEAVE = -1, BACK = -2;
    static final Type<Choose> TYPE = id("dialogue_choose");
    static final StreamCodec<ByteBuf, Choose> CODEC =
        StreamCodec.composite(
            ByteBufCodecs.VAR_INT, Choose::session,
            ByteBufCodecs.VAR_INT, Choose::step,
            ByteBufCodecs.INT, Choose::index,
            ByteBufCodecs.BOOL, Choose::confirmed,
            Choose::new);

    public Type<Choose> type() {
      return TYPE;
    }
  }

  // ------------------------------------------------------------------ the Journal

  record Goal(Component text, int progress, int goal, boolean active) {}

  /** One quest as the Journal draws it. {@code ticksLeft} is -1 without a deadline. */
  record Entry(String id, int state, int tier, Component title, Component giver, Component faction, Component danger, Component story, Component outcome, Component reward,
      List<Goal> goals, List<Component> choices, long ticksLeft, Map<String, Component> slots) {}

  /** A recorded major or defining decision. */
  record Made(long day, int weight, Component text, Component outcome) {}

  /**
   * One Elder of the player's pact in the Compact tab: how the Tessera was won ({@code how} 0 to 3, see Compact), the stage of the bond, the
   * Elder's name, where the House stands in one line, and what the player knows of the road (the Mole, the heir, the hunt).
   */
  record Chapter(int line, int how, int bond, Component name, Component state, List<Component> lines) {}

  record Journal(boolean open, String pinned, int conscience, Component conscienceName, List<Entry> entries, List<Made> made, List<Chapter> compact) implements CustomPacketPayload {
    static final Type<Journal> TYPE = id("journal");
    static final StreamCodec<RegistryFriendlyByteBuf, Journal> CODEC = StreamCodec.of(Journal::write, Journal::read);

    private static void write(RegistryFriendlyByteBuf b, Journal j) {
      b.writeBoolean(j.open);
      b.writeUtf(j.pinned);
      b.writeVarInt(j.conscience + 2);
      text(b, j.conscienceName);
      b.writeVarInt(j.entries.size());
      for (var e : j.entries) {
        b.writeUtf(e.id);
        b.writeVarInt(e.state);
        b.writeVarInt(e.tier);
        text(b, e.title);
        text(b, e.giver);
        text(b, e.faction);
        text(b, e.danger);
        text(b, e.story);
        text(b, e.outcome);
        text(b, e.reward);
        b.writeVarInt(e.goals.size());
        for (var g : e.goals) {
          text(b, g.text);
          b.writeVarInt(g.progress);
          b.writeVarInt(g.goal);
          b.writeBoolean(g.active);
        }
        b.writeVarInt(e.choices.size());
        for (var c : e.choices) text(b, c);
        b.writeLong(e.ticksLeft);
        DialogueNet.slots(b, e.slots);
      }
      b.writeVarInt(j.made.size());
      for (var m : j.made) {
        b.writeLong(m.day);
        b.writeVarInt(m.weight);
        text(b, m.text);
        text(b, m.outcome);
      }
      b.writeVarInt(j.compact.size());
      for (var c : j.compact) {
        b.writeVarInt(c.line);
        b.writeVarInt(c.how);
        b.writeVarInt(c.bond);
        text(b, c.name);
        text(b, c.state);
        b.writeVarInt(c.lines.size());
        for (var l : c.lines) text(b, l);
      }
    }

    private static Journal read(RegistryFriendlyByteBuf b) {
      boolean open = b.readBoolean();
      String pinned = b.readUtf();
      int conscience = b.readVarInt() - 2;
      Component name = text(b);
      int n = Math.min(128, b.readVarInt());
      var entries = new ArrayList<Entry>();
      for (int i = 0; i < n; i++) {
        String id = b.readUtf();
        int state = b.readVarInt(), tier = b.readVarInt();
        Component title = text(b), giver = text(b), faction = text(b), danger = text(b), story = text(b), outcome = text(b), reward = text(b);
        int gn = Math.min(16, b.readVarInt());
        var goals = new ArrayList<Goal>();
        for (int k = 0; k < gn; k++) goals.add(new Goal(text(b), b.readVarInt(), b.readVarInt(), b.readBoolean()));
        int cn = Math.min(32, b.readVarInt());
        var choices = new ArrayList<Component>();
        for (int k = 0; k < cn; k++) choices.add(text(b));
        entries.add(new Entry(id, state, tier, title, giver, faction, danger, story, outcome, reward, goals, choices, b.readLong(), DialogueNet.slots(b)));
      }
      int mn = Math.min(256, b.readVarInt());
      var made = new ArrayList<Made>();
      for (int i = 0; i < mn; i++) made.add(new Made(b.readLong(), b.readVarInt(), text(b), text(b)));
      int chn = Math.min(16, b.readVarInt());
      var compact = new ArrayList<Chapter>();
      for (int i = 0; i < chn; i++) {
        int line = b.readVarInt(), how = b.readVarInt(), bond = b.readVarInt();
        Component cname = text(b), state = text(b);
        int ln = Math.min(32, b.readVarInt());
        var lines = new ArrayList<Component>();
        for (int k = 0; k < ln; k++) lines.add(text(b));
        compact.add(new Chapter(line, how, bond, cname, state, lines));
      }
      return new Journal(open, pinned, conscience, name, entries, made, compact);
    }

    public Type<Journal> type() {
      return TYPE;
    }
  }

  /** What the player asks of the Journal: to open it, to pin or unpin a quest, to abandon one. */
  record JournalAct(int action, String quest) implements CustomPacketPayload {
    static final int OPEN = 0, PIN = 1, ABANDON = 2;
    static final Type<JournalAct> TYPE = id("journal_act");
    static final StreamCodec<ByteBuf, JournalAct> CODEC =
        StreamCodec.composite(ByteBufCodecs.VAR_INT, JournalAct::action, ByteBufCodecs.stringUtf8(64), JournalAct::quest, JournalAct::new);

    public Type<JournalAct> type() {
      return TYPE;
    }
  }

  /** The pinned quest, for the HUD. An empty title hides the tracker. {@code distance} is -1 when the objective has no place. */
  record Tracker(boolean shown, Component title, Component objective, int progress, int goal, boolean ready, int distance, long ticksLeft, Map<String, Component> slots) implements CustomPacketPayload {
    static final Type<Tracker> TYPE = id("quest_tracker");
    static final StreamCodec<RegistryFriendlyByteBuf, Tracker> CODEC =
        StreamCodec.of(
            (b, t) -> {
              b.writeBoolean(t.shown);
              text(b, t.title);
              text(b, t.objective);
              b.writeVarInt(t.progress);
              b.writeVarInt(t.goal);
              b.writeBoolean(t.ready);
              b.writeVarInt(t.distance + 1);
              b.writeLong(t.ticksLeft);
              DialogueNet.slots(b, t.slots);
            },
            b -> new Tracker(b.readBoolean(), text(b), text(b), b.readVarInt(), b.readVarInt(), b.readBoolean(), b.readVarInt() - 1, b.readLong(), DialogueNet.slots(b)));

    static Tracker none() {
      var e = Component.empty();
      return new Tracker(false, e, e, 0, 0, false, -1, -1, Map.of());
    }

    public Type<Tracker> type() {
      return TYPE;
    }
  }

  static void register(PayloadRegistrar r) {
    r.playToClient(View.TYPE, View.CODEC)
        .playToClient(Journal.TYPE, Journal.CODEC)
        .playToClient(Tracker.TYPE, Tracker.CODEC)
        .playToServer(Choose.TYPE, Choose.CODEC, (msg, ctx) -> {
          if (!(ctx.player() instanceof ServerPlayer p)) return;
          if (NemesisTalk.owns(msg.session)) NemesisTalk.choose(p, msg.session, msg.step, msg.index, msg.confirmed);
          else Dialogue.choose(p, msg.session, msg.step, msg.index, msg.confirmed);
        })
        .playToServer(JournalAct.TYPE, JournalAct.CODEC, (msg, ctx) -> {
          if (ctx.player() instanceof ServerPlayer p) Journals.act(p, msg.action, msg.quest);
        });
  }

  static boolean reachable(ServerPlayer p) {
    return p.connection != null && p.connection.hasChannel(View.TYPE);
  }

  static void send(ServerPlayer p, CustomPacketPayload payload) {
    if (p.connection != null && p.connection.hasChannel(payload.type())) PacketDistributor.sendToPlayer(p, payload);
  }
}
