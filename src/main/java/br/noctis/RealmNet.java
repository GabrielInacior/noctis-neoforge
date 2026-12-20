package br.noctis;

import static br.noctis.WorldBrain.F;

import io.netty.buffer.ByteBuf;
import java.util.ArrayList;
import java.util.List;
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
 * What the Clans screen's World tab may know of the living world (docs/FACTION_AI.md section 14): the ground around the player
 * as a grid of owners, the standing of the nine factions, the treaties, wars and sieges, who is on the road, what the director
 * has under way, and the last lines of the chronicle. The server builds it; the client only draws it. Nothing here is secret
 * (a faction's treasury is shown as a verdict, not a number): the brain is a map the player has to read, not a cheat sheet.
 */
final class RealmNet {
  private RealmNet() {}

  /** The grid is {@code 2 * RADIUS + 1} regions of 64 blocks on a side, centred on the player. */
  static final int RADIUS = 11, SIDE = 2 * RADIUS + 1;

  private static <T extends CustomPacketPayload> CustomPacketPayload.Type<T> id(String path) {
    return new CustomPacketPayload.Type<>(Identifier.fromNamespaceAndPath("noctis", path));
  }

  private static void text(RegistryFriendlyByteBuf b, Component c) {
    ComponentSerialization.TRUSTED_STREAM_CODEC.encode(b, c == null ? Component.empty() : c);
  }

  private static Component text(RegistryFriendlyByteBuf b) {
    return ComponentSerialization.TRUSTED_STREAM_CODEC.decode(b);
  }

  /** One faction's row: stance, wars, what it lacks and has plenty of (masks of goods), toll, price shift, hope, fear, settlements, and the verdict on its treasury per good (0 empty .. 3 full). */
  record Row(int stance, int wars, int need, int surplus, int toll, int price, int hope, int fear, int holds, int strength, int[] store) {}

  record Treaty(int kind, int a, int b, int days, int good) {}

  record War(int a, int b, int goal, int score, int days) {}

  record Siege(int attacker, int defender, Component target, int phase, int force, int held) {}

  record Party(int kind, int faction, int x, int z, Component from, Component to, int percent) {}

  record Mark(int x, int z, int faction, int tier, int state) {}

  /** The snapshot. {@code grid[i]} is owner + 1 in the low five bits, bit 5 contested; row-major from the north-west corner at region (cx - RADIUS, cz - RADIUS). */
  record Snap(
      int day,
      int cx,
      int cz,
      int here,
      int rung,
      int toll,
      int price,
      byte[] grid,
      List<Row> rows,
      List<Treaty> treaties,
      List<War> wars,
      List<Siege> sieges,
      List<Party> parties,
      List<Mark> marks,
      List<Component> events,
      List<Component> chronicle)
      implements CustomPacketPayload {
    static final Type<Snap> TYPE = id("realm_snap");
    static final StreamCodec<RegistryFriendlyByteBuf, Snap> CODEC = StreamCodec.of(Snap::write, Snap::read);

    private static void write(RegistryFriendlyByteBuf b, Snap s) {
      b.writeVarInt(s.day);
      b.writeInt(s.cx);
      b.writeInt(s.cz);
      b.writeVarInt(s.here + 1);
      b.writeVarInt(s.rung);
      b.writeVarInt(s.toll);
      b.writeInt(s.price);
      b.writeByteArray(s.grid);
      b.writeVarInt(s.rows.size());
      for (var r : s.rows) {
        b.writeVarInt(r.stance);
        b.writeVarInt(r.wars);
        b.writeVarInt(r.need);
        b.writeVarInt(r.surplus);
        b.writeVarInt(r.toll);
        b.writeInt(r.price);
        b.writeVarInt(r.hope);
        b.writeVarInt(r.fear);
        b.writeVarInt(r.holds);
        b.writeVarInt(r.strength);
        for (int g = 0; g < Realm.G; g++) b.writeVarInt(r.store[g]);
      }
      b.writeVarInt(s.treaties.size());
      for (var t : s.treaties) {
        b.writeVarInt(t.kind);
        b.writeVarInt(t.a);
        b.writeVarInt(t.b);
        b.writeVarInt(t.days);
        b.writeInt(t.good);
      }
      b.writeVarInt(s.wars.size());
      for (var w : s.wars) {
        b.writeVarInt(w.a);
        b.writeVarInt(w.b);
        b.writeVarInt(w.goal);
        b.writeInt(w.score);
        b.writeVarInt(w.days);
      }
      b.writeVarInt(s.sieges.size());
      for (var w : s.sieges) {
        b.writeVarInt(w.attacker);
        b.writeVarInt(w.defender);
        text(b, w.target);
        b.writeVarInt(w.phase);
        b.writeVarInt(w.force);
        b.writeVarInt(w.held);
      }
      b.writeVarInt(s.parties.size());
      for (var p : s.parties) {
        b.writeVarInt(p.kind);
        b.writeVarInt(p.faction);
        b.writeInt(p.x);
        b.writeInt(p.z);
        text(b, p.from);
        text(b, p.to);
        b.writeVarInt(p.percent);
      }
      b.writeVarInt(s.marks.size());
      for (var m : s.marks) {
        b.writeInt(m.x);
        b.writeInt(m.z);
        b.writeVarInt(m.faction);
        b.writeVarInt(m.tier);
        b.writeVarInt(m.state);
      }
      b.writeVarInt(s.events.size());
      for (var c : s.events) text(b, c);
      b.writeVarInt(s.chronicle.size());
      for (var c : s.chronicle) text(b, c);
    }

    private static Snap read(RegistryFriendlyByteBuf b) {
      int day = b.readVarInt(), cx = b.readInt(), cz = b.readInt(), here = b.readVarInt() - 1, rung = b.readVarInt(), toll = b.readVarInt(), price = b.readInt();
      byte[] grid = b.readByteArray(SIDE * SIDE);
      var rows = new ArrayList<Row>();
      for (int n = Math.min(F, b.readVarInt()), i = 0; i < n; i++) {
        int stance = b.readVarInt(), wars = b.readVarInt(), need = b.readVarInt(), surplus = b.readVarInt(), tl = b.readVarInt(), pr = b.readInt(), hope = b.readVarInt(), fear = b.readVarInt(), holds = b.readVarInt(), str = b.readVarInt();
        int[] store = new int[Realm.G];
        for (int g = 0; g < Realm.G; g++) store[g] = b.readVarInt();
        rows.add(new Row(stance, wars, need, surplus, tl, pr, hope, fear, holds, str, store));
      }
      var treaties = new ArrayList<Treaty>();
      for (int n = Math.min(40, b.readVarInt()), i = 0; i < n; i++) treaties.add(new Treaty(b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readInt()));
      var wars = new ArrayList<War>();
      for (int n = Math.min(16, b.readVarInt()), i = 0; i < n; i++) wars.add(new War(b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readInt(), b.readVarInt()));
      var sieges = new ArrayList<Siege>();
      for (int n = Math.min(16, b.readVarInt()), i = 0; i < n; i++) sieges.add(new Siege(b.readVarInt(), b.readVarInt(), text(b), b.readVarInt(), b.readVarInt(), b.readVarInt()));
      var parties = new ArrayList<Party>();
      for (int n = Math.min(64, b.readVarInt()), i = 0; i < n; i++) parties.add(new Party(b.readVarInt(), b.readVarInt(), b.readInt(), b.readInt(), text(b), text(b), b.readVarInt()));
      var marks = new ArrayList<Mark>();
      for (int n = Math.min(96, b.readVarInt()), i = 0; i < n; i++) marks.add(new Mark(b.readInt(), b.readInt(), b.readVarInt(), b.readVarInt(), b.readVarInt()));
      var events = new ArrayList<Component>();
      for (int n = Math.min(16, b.readVarInt()), i = 0; i < n; i++) events.add(text(b));
      var chronicle = new ArrayList<Component>();
      for (int n = Math.min(64, b.readVarInt()), i = 0; i < n; i++) chronicle.add(text(b));
      return new Snap(day, cx, cz, here, rung, toll, price, grid, rows, treaties, wars, sieges, parties, marks, events, chronicle);
    }

    @Override
    public Type<Snap> type() {
      return TYPE;
    }
  }

  /** The player asks for a fresh snapshot of the ground they stand on. */
  record Ask(int action) implements CustomPacketPayload {
    static final Type<Ask> TYPE = id("realm_ask");
    static final StreamCodec<ByteBuf, Ask> CODEC = StreamCodec.composite(ByteBufCodecs.VAR_INT, Ask::action, Ask::new);

    @Override
    public Type<Ask> type() {
      return TYPE;
    }
  }

  /** The last snapshot the client received. Written on the client thread by the payload handler. */
  static volatile Snap last;

  static void register(PayloadRegistrar r) {
    r.playToClient(Snap.TYPE, Snap.CODEC, (msg, ctx) -> last = msg)
        .playToServer(Ask.TYPE, Ask.CODEC, (msg, ctx) -> {
          if (ctx.player() instanceof ServerPlayer p) send(p);
        });
  }

  static void send(ServerPlayer p) {
    if (p.connection == null || !p.connection.hasChannel(Snap.TYPE)) return;
    var s = snap(p);
    if (s != null) PacketDistributor.sendToPlayer(p, s);
  }

  /** The verdict on a store of one good: 0 empty, 1 thin, 2 enough, 3 full. */
  static int verdict(WorldBrain b, int f, int g) {
    float have = Economy.get(b.factions[f], g), res = Economy.reserve(b, f, g);
    return have < 0.25f * res ? 0 : have < 0.7f * res ? 1 : have < 1.6f * res ? 2 : 3;
  }

  /** A settlement by its name and its place: two of one faction are often the same kind of site. */
  private static Component named(WorldBrain.Settlement s) {
    return Component.empty().append(T.tr(WorldBrain.siteName(s.site))).append(Component.literal(" (" + s.x + ", " + s.z + ")"));
  }

  static Snap snap(ServerPlayer p) {
    if (!(p.level() instanceof net.minecraft.server.level.ServerLevel l)) return null;
    var server = l.getServer();
    var b = WorldBrain.get(server);
    var r = Realm.book(server);
    // the realm's own clock is never behind the game's; a preview scene that simulated a past may be ahead of it
    long now = Math.max(l.getGameTime(), r.clock);
    var dim = l.dimension().identifier();
    int d = b.dimIfKnown(dim);
    int cx = p.getBlockX() >> WorldBrain.CELL_SHIFT, cz = p.getBlockZ() >> WorldBrain.CELL_SHIFT;
    byte[] grid = new byte[SIDE * SIDE];
    for (int dz = -RADIUS; dz <= RADIUS; dz++)
      for (int dx = -RADIUS; dx <= RADIUS; dx++) {
        var reg = d < 0 ? null : b.region(d, cx + dx, cz + dz, false);
        if (reg == null) continue;
        grid[(dz + RADIUS) * SIDE + dx + RADIUS] = (byte) ((reg.owner + 1) | (reg.contested ? 32 : 0));
      }
    int here = d < 0 ? -1 : b.ownerAt(dim, p.getBlockX(), p.getBlockZ());
    int rung = here < 0 ? 0 : b.rung(p.getUUID(), here);
    var rows = new ArrayList<Row>();
    int total = 0;
    for (int f = 0; f < F; f++) total += b.factions[f].strength;
    for (int f = 0; f < F; f++) {
      var fc = r.fac[f];
      int[] store = new int[Realm.G];
      for (int g = 0; g < Realm.G; g++) store[g] = verdict(b, f, g);
      rows.add(new Row(b.factions[f].stance, r.warsOf(f), fc.need, fc.surplus, fc.toll, Economy.priceShift(r, f), fc.hope, fc.fear, Diplomacy.live(b, f), total == 0 ? 0 : b.factions[f].strength * 100 / total, store));
    }
    var treaties = new ArrayList<Treaty>();
    for (var t : r.treaties) if (treaties.size() < 40) treaties.add(new Treaty(t.kind, t.a, t.b, (int) Math.max(0, (t.expires - now) / Realm.DAY), t.good));
    var wars = new ArrayList<War>();
    for (var w : r.wars) if (wars.size() < 16) wars.add(new War(w.a, w.b, w.goal, w.score, (int) Math.max(0, (now - w.start) / Realm.DAY)));
    var sieges = new ArrayList<Siege>();
    for (var s : r.sieges) {
      var t = b.settlements.get(s.target);
      if (t != null && sieges.size() < 16) sieges.add(new Siege(s.attacker, s.defender, named(t), s.phase, s.force, s.held));
    }
    var parties = new ArrayList<Party>();
    for (var pt : r.parties) {
      if (pt.gone || parties.size() >= 64 || pt.dim != d) continue;
      var from = b.settlements.get(pt.from);
      var to = b.settlements.get(pt.to);
      int[] at = pt.where();
      parties.add(new Party(pt.kind, pt.faction, at[0], at[1], from == null ? Component.empty() : named(from), to == null ? Component.empty() : named(to), (int) (pt.at * 100)));
    }
    var marks = new ArrayList<Mark>();
    for (var s : b.settlements.values()) {
      if (s.dim != d || marks.size() >= 96) continue;
      if (Math.abs((s.x >> WorldBrain.CELL_SHIFT) - cx) > RADIUS || Math.abs((s.z >> WorldBrain.CELL_SHIFT) - cz) > RADIUS) continue;
      marks.add(new Mark(s.x, s.z, s.faction, s.tier, s.state));
    }
    var events = new ArrayList<Component>();
    for (var e : r.events) if (events.size() < 16) events.add(Director.describe(e, b));
    var chronicle = new ArrayList<Component>();
    for (var it = r.chronicle.descendingIterator(); it.hasNext() && chronicle.size() < 40; ) {
      var c = it.next();
      chronicle.add(Component.empty().append(T.tr("Day %s  ", c.time() / Realm.DAY)).append(Realm.line(c)));
    }
    int toll = here < 0 ? 0 : r.fac[here].toll;
    int price = here < 0 ? 0 : Economy.priceShift(r, here);
    return new Snap((int) (now / Realm.DAY), cx, cz, here, rung, toll, price, grid, rows, treaties, wars, sieges, parties, marks, events, chronicle);
  }
}
