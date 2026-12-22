package br.noctis;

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
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/**
 * The two payloads of the shop screen (docs/TRADE.md). The server owns the shop: the client receives what to draw ({@link View}) and asks
 * ({@link Act}) with a tab, a row key and a quantity. No price, item or balance sent by a client is ever read.
 */
final class TradeNet {
  private TradeNet() {}

  /**
   * One row. {@code totals[k-1]} is the price of k lots (a lot is {@code bundle} items); {@code all} the price of everything the row holds
   * when that is more than the schedule reaches. {@code trend} is -1, 0 or 1. An empty {@code lock} means the row is open.
   */
  record Row(String key, ItemStack icon, Component name, String group, int bundle, int have, int max, int trend, Component lock, Component note, List<Component> reasons, List<Integer> totals, List<Integer> history) {
    boolean locked() {
      return !lock.getString().isEmpty();
    }
  }

  /** {@code gain}: the player is paid (sell, orders) instead of paying. */
  record Tab(String id, Component name, boolean gain, Component empty, List<Row> rows) {}

  record View(boolean open, int entity, Component title, Component house, Component greeting, long wallet, int pact, Component status, List<Tab> tabs) implements CustomPacketPayload {
    static final Type<View> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "shop_view"));
    static final StreamCodec<RegistryFriendlyByteBuf, View> CODEC = StreamCodec.of(View::write, View::read);

    static View closed() {
      return new View(false, -1, Component.empty(), Component.empty(), Component.empty(), 0, 0, Component.empty(), List.of());
    }

    private static void text(RegistryFriendlyByteBuf b, Component c) {
      ComponentSerialization.TRUSTED_STREAM_CODEC.encode(b, c);
    }

    private static Component text(RegistryFriendlyByteBuf b) {
      return ComponentSerialization.TRUSTED_STREAM_CODEC.decode(b);
    }

    private static void write(RegistryFriendlyByteBuf b, View v) {
      b.writeBoolean(v.open);
      b.writeVarInt(v.entity + 1);
      text(b, v.title);
      text(b, v.house);
      text(b, v.greeting);
      b.writeVarLong(v.wallet);
      b.writeVarInt(v.pact);
      text(b, v.status);
      b.writeVarInt(v.tabs.size());
      for (var t : v.tabs) {
        b.writeUtf(t.id);
        text(b, t.name);
        b.writeBoolean(t.gain);
        text(b, t.empty);
        b.writeVarInt(t.rows.size());
        for (var r : t.rows) {
          b.writeUtf(r.key);
          ItemStack.OPTIONAL_STREAM_CODEC.encode(b, r.icon);
          text(b, r.name);
          b.writeUtf(r.group);
          b.writeVarInt(r.bundle);
          b.writeVarInt(r.have);
          b.writeVarInt(r.max);
          b.writeByte(r.trend);
          text(b, r.lock);
          text(b, r.note);
          b.writeVarInt(r.reasons.size());
          for (var c : r.reasons) text(b, c);
          b.writeVarInt(r.totals.size());
          for (int n : r.totals) b.writeVarInt(n);
          b.writeVarInt(r.history.size());
          for (int n : r.history) b.writeVarInt(n);
        }
      }
    }

    private static View read(RegistryFriendlyByteBuf b) {
      boolean open = b.readBoolean();
      int entity = b.readVarInt() - 1;
      Component title = text(b), house = text(b), greeting = text(b);
      long wallet = b.readVarLong();
      int pact = b.readVarInt();
      Component status = text(b);
      int nt = Math.min(8, b.readVarInt());
      var tabs = new ArrayList<Tab>();
      for (int i = 0; i < nt; i++) {
        String id = b.readUtf();
        Component name = text(b);
        boolean gain = b.readBoolean();
        Component empty = text(b);
        int nr = Math.min(256, b.readVarInt());
        var rows = new ArrayList<Row>();
        for (int j = 0; j < nr; j++) {
          String key = b.readUtf();
          var icon = ItemStack.OPTIONAL_STREAM_CODEC.decode(b);
          Component n = text(b);
          String group = b.readUtf();
          int bundle = b.readVarInt(), have = b.readVarInt(), max = b.readVarInt(), trend = b.readByte();
          Component lock = text(b), note = text(b);
          int nc = Math.min(16, b.readVarInt());
          var reasons = new ArrayList<Component>();
          for (int k = 0; k < nc; k++) reasons.add(text(b));
          int nn = Math.min(256, b.readVarInt());
          var totals = new ArrayList<Integer>();
          for (int k = 0; k < nn; k++) totals.add(b.readVarInt());
          int nh = Math.min(16, b.readVarInt());
          var history = new ArrayList<Integer>();
          for (int k = 0; k < nh; k++) history.add(b.readVarInt());
          rows.add(new Row(key, icon, n, group, bundle, have, max, trend, lock, note, reasons, totals, history));
        }
        tabs.add(new Tab(id, name, gain, empty, rows));
      }
      return new View(open, entity, title, house, greeting, wallet, pact, status, tabs);
    }

    public Type<View> type() {
      return TYPE;
    }
  }

  /** One line of a basket: which tab, which row, how many lots. */
  record Line(String tab, String key, int qty) {
    static final StreamCodec<ByteBuf, Line> CODEC =
        StreamCodec.composite(ByteBufCodecs.stringUtf8(16), Line::tab, ByteBufCodecs.stringUtf8(160), Line::key, ByteBufCodecs.VAR_INT, Line::qty, Line::new);
  }

  /** What the player asks for: {@code op} "deal" (the lines) or "close". */
  record Act(String op, List<Line> lines) implements CustomPacketPayload {
    static final int LINES = 24;
    static final Type<Act> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "shop_act"));
    static final StreamCodec<ByteBuf, Act> CODEC =
        StreamCodec.composite(ByteBufCodecs.stringUtf8(16), Act::op, Line.CODEC.apply(ByteBufCodecs.list(LINES)), Act::lines, Act::new);

    public Type<Act> type() {
      return TYPE;
    }
  }

  /** The sum in the wallet, for the inventory readout. */
  record Wallet(long pennies) implements CustomPacketPayload {
    static final Type<Wallet> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "wallet"));
    static final StreamCodec<ByteBuf, Wallet> CODEC = StreamCodec.composite(ByteBufCodecs.VAR_LONG, Wallet::pennies, Wallet::new);

    public Type<Wallet> type() {
      return TYPE;
    }
  }

  static void register(PayloadRegistrar r) {
    r.playToClient(Wallet.TYPE, Wallet.CODEC);
    r.playToClient(View.TYPE, View.CODEC);
    r.playToServer(Act.TYPE, Act.CODEC, (msg, ctx) -> ctx.enqueueWork(() -> {
      if (ctx.player() instanceof ServerPlayer p) Market.act(p, msg);
    }));
  }
}
