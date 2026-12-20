package br.noctis;

import static br.noctis.Noctis.*;

import io.netty.buffer.Unpooled;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/**
 * The network protocol and the server's side of it (docs/TESTING.md, "Dedicated server and two-player pass"). Every payload of the
 * registrar "10" is written and read back through its own codec, the way the wire does it, and written again: the bytes must agree
 * and the reader must consume all of them. The server paths that send to a client are run for a player with no pact. Requests a
 * hostile or out of date client can send (the three client-to-server payloads) are answered without an exception. The clone after
 * death keeps the pact and drops the forms.
 */
final class NetworkTest {
  private NetworkTest() {}

  private static int trips;

  static void run(GameTestHelper test) {
    trips = 0;
    payloads(test);
    noPact(test);
    hostile(test);
    clone(test);
    creativeTabs(test);
    org.slf4j.LoggerFactory.getLogger("noctis").info("[NetworkTest] {} payload round trips, the hostile requests, the no-pact paths and the clone passed", trips);
  }

  private static <T> void trip(GameTestHelper test, String name, StreamCodec<? super RegistryFriendlyByteBuf, T> codec, T value) {
    trips++;
    var access = test.getLevel().registryAccess();
    var out = new RegistryFriendlyByteBuf(Unpooled.buffer(), access);
    codec.encode(out, value);
    byte[] first = new byte[out.readableBytes()];
    out.getBytes(out.readerIndex(), first);
    test.assertTrue(first.length > 0, name + " writes something");
    var in = new RegistryFriendlyByteBuf(Unpooled.wrappedBuffer(first), access);
    T back = codec.decode(in);
    test.assertTrue(in.readableBytes() == 0, name + " is read to the last byte, " + in.readableBytes() + " left over");
    var again = new RegistryFriendlyByteBuf(Unpooled.buffer(), access);
    codec.encode(again, back);
    byte[] second = new byte[again.readableBytes()];
    again.getBytes(again.readerIndex(), second);
    test.assertTrue(Arrays.equals(first, second), name + " writes the same bytes after a round trip");
  }

  private static void payloads(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    trip(test, "Ledger", Ledger.CODEC, new Ledger(-1, 3, 0xfffff, 4000, 100, 1 | 90 << 8 | 3 << 20, 77 | 5 << 16, 0x123456789abcL, 0x7fffffff, 0x0102030405060708L, 0x1020304050607080L));
    trip(test, "Ledger (a body in a form)", Ledger.CODEC, new Ledger(412, 2, 0, 3, 2, 12, 1, 0, 0, 0, 0));
    trip(test, "Web.Sync", Web.Sync.CODEC, new Web.Sync(7, 120, 340, new long[] {1L, 0L, 5L, 1L << 40}));
    trip(test, "Web.Sync (an empty web)", Web.Sync.CODEC, new Web.Sync(0, 0, 0, new long[0]));
    trip(test, "Arts.Sync", Arts.Sync.CODEC, new Arts.Sync(new int[] {3, -1, 7, -1, -1}, 13, 2, new int[] {1, 2}, -1, new int[] {4}, new int[] {9, 10}));
    trip(test, "Forms.State", Forms.State.CODEC, new Forms.State(120, 600, 4, 2));
    trip(test, "Forms.State (no form)", Forms.State.CODEC, new Forms.State(0, 0, -1, 0));
    trip(test, "Forms.State (endless)", Forms.State.CODEC, new Forms.State(Forms.FOREVER, Forms.FOREVER, 5, 3));
    trip(test, "Guide.Sync", Guide.Sync.CODEC, new Guide.Sync(0xdeadbeefL, 14, 3, 9, 2));
    trip(test, "Guide.Sync (no line)", Guide.Sync.CODEC, new Guide.Sync(0, 1, 0, -1, 1));
    for (var style : SpellCue.Style.values())
      trip(test, "SpellCue " + style, SpellCue.CODEC, new SpellCue(style, 0xff3355, 3, new Vec3(1, 2.5, -3), new Vec3(40, 65, -300.25), 4.5f));
    trip(test, "Choose", DialogueNet.Choose.CODEC, new DialogueNet.Choose(1_000_000, 12, DialogueNet.Choose.BACK, true));
    trip(test, "JournalAct", DialogueNet.JournalAct.CODEC, new DialogueNet.JournalAct(DialogueNet.JournalAct.PIN, "3f2504e0-4f89-11d3-9a0c-0305e82c3301"));
    trip(test, "Ask", NemesisNet.Ask.CODEC, new NemesisNet.Ask(NemesisNet.Ask.VISIT, 2, "3f2504e0-4f89-11d3-9a0c-0305e82c3301"));
    trip(test, "Plate", NemesisNet.Plate.CODEC, new NemesisNet.Plate(88, Component.literal("Name"), Component.literal("the Pale"), List.of(Component.literal("Vain"), Component.literal("Coward")), 2, 4, 0xc0ffee, true, false));
    trip(test, "Plate (none)", NemesisNet.Plate.CODEC, NemesisNet.Plate.none());
    trip(
        test,
        "Tracker",
        DialogueNet.Tracker.CODEC,
        new DialogueNet.Tracker(true, Component.literal("Title"), Component.translatable("item.noctis.grimorio"), 1, 3, false, 120, 2400L, Map.of("a", Component.literal("b"))));
    trip(test, "View (closed)", DialogueNet.View.CODEC, DialogueNet.View.close());
    var e = Component.literal("x");
    trip(
        test,
        "View",
        DialogueNet.View.CODEC,
        new DialogueNet.View(
            9, 3, false, 40, e, e, e, e, false, Component.literal("A line {who}"), e,
            List.of(new DialogueNet.Opt(Component.literal("One"), Component.literal("tag"), false, e, 2), new DialogueNet.Opt(Component.literal("Two"), e, true, Component.literal("why"), 0)),
            1, Component.literal("Sure?"), Map.of("who", Component.literal("Maren")), 5));
    // the ones the server builds from its own state
    put(p, "path", 1);
    trip(test, "Nemesis pages", NemesisNet.Pages.CODEC, NemesisNet.pages(p, 0, true));
    trip(test, "Journal", DialogueNet.Journal.CODEC, Journals.build(p, true));
  }

  /** Every server path that talks to the client, for a player with no pact, and for one who swore and has a body in a form. */
  private static void noPact(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    data(p).remove("path");
    for (int mode : new int[] {-1, -2, -3, -4}) Ledger.screen(p, mode);
    Ledger.form(p);
    Ledger.fx(p, 0);
    Web.sync(p);
    Arts.sync(p);
    Forms.send(p);
    Guide.send(p);
    for (int i = 0; i < 5; i++) Powers.cast(p, i);
    transform(p);
    test.assertTrue(get(p, "path") == 0, "A player with no pact is still unbound after every send and cast");
    test.assertTrue(!data(p).contains("end") && !data(p).contains("formend"), "and has no form");
    // the same calls with a pact and a form running
    put(p, "path", 1);
    put(p, "line", 1);
    data(p).putLong("end", now(p) + 200);
    for (int mode : new int[] {-1, -2, -3}) Ledger.screen(p, mode);
    Ledger.form(p);
    Forms.send(p);
    Web.sync(p);
    Guide.send(p);
    Forms.end(p);
    test.assertTrue(!data(p).contains("end") && !data(p).contains("formend"), "Leaving the form clears it and tells the client");
  }

  private static void transform(Player p) {
    if (p instanceof net.minecraft.server.level.ServerPlayer sp) Noctis.transform(sp);
  }

  /** What the three client-to-server payloads can carry when the client is wrong, stale or hostile. */
  private static void hostile(GameTestHelper test) {
    var p = test.makeMockServerPlayerInLevel();
    put(p, "path", 2);
    for (int action : new int[] {-5, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9999, Integer.MIN_VALUE, Integer.MAX_VALUE})
      for (int faction : new int[] {-1, 0, 4, NemesisData.F - 1, NemesisData.F, 9999, Integer.MIN_VALUE, Integer.MAX_VALUE})
        for (String id : new String[] {"", "x", "not-a-uuid", "00000000-0000-0000-0000-000000000000", "3f2504e0-4f89-11d3-9a0c-0305e82c3301"})
          NemesisNet.ask(p, new NemesisNet.Ask(action, faction, id));
    for (int action : new int[] {-1, 0, 1, 2, 3, 77, Integer.MAX_VALUE})
      for (String quest : new String[] {"", "x", "not-a-uuid", "3f2504e0-4f89-11d3-9a0c-0305e82c3301"}) Journals.act(p, action, quest);
    for (int session : new int[] {0, 1, -1, 424242, Integer.MAX_VALUE, Integer.MIN_VALUE})
      for (int index : new int[] {DialogueNet.Choose.LEAVE, DialogueNet.Choose.BACK, -99, 0, 1, 31, 1000, Integer.MAX_VALUE, Integer.MIN_VALUE}) {
        Dialogue.choose(p, session, 0, index, false);
        Dialogue.choose(p, session, 7, index, true);
        NemesisTalk.choose(p, session, 0, index, true);
      }
    test.assertTrue(get(p, "path") == 2, "Hostile requests change nothing about the pact");
  }

  /** Death: the clone event of the game. The pact, line, web and mastery follow the player; the form, the feeding and the proclamation do not. */
  private static void clone(GameTestHelper test) {
    var old = test.makeMockServerPlayerInLevel();
    put(old, "path", 3);
    put(old, "line", 9);
    put(old, "xp", 321);
    put(old, "tree", 5);
    data(old).putLongArray("web", new long[] {1L, 2L, 3L, 4L});
    data(old).putInt("mx.some_art", 7);
    data(old).putLong("end", now(old) + 1000);
    data(old).putLong("feeding", now(old) + 1000);
    data(old).putLong("proclamation", now(old) + 1000);
    var reborn = test.makeMockServerPlayerInLevel();
    reborn.getPersistentData().remove("noctis");
    NeoForge.EVENT_BUS.post(new PlayerEvent.Clone(reborn, old, true));
    test.assertTrue(get(reborn, "path") == 3 && get(reborn, "line") == 9 && get(reborn, "xp") == 321 && get(reborn, "tree") == 5, "The pact, line, renown and talents survive death");
    test.assertTrue(Arrays.equals(data(reborn).getLongArray("web").orElse(new long[0]), new long[] {1L, 2L, 3L, 4L}) && get(reborn, "mx.some_art") == 7, "and so do the web and the mastery");
    test.assertTrue(!data(reborn).contains("end") && !data(reborn).contains("feeding") && !data(reborn).contains("proclamation"), "The form, the feeding and the proclamation end");
    test.assertTrue(data(old).contains("end"), "The old body is left as it was");
    // the new body is told about itself at once, the way the login does it
    Web.sync(reborn);
    Arts.sync(reborn);
    Forms.send(reborn);
  }

  /** The tabs list every stack once: a stack twice is a mistake that JEI reports on every start. */
  private static void creativeTabs(GameTestHelper test) {
    for (var tab : CreativeTabs.Tab.values()) {
      var stacks = CreativeTabs.stacks(tab);
      for (int i = 0; i < stacks.size(); i++)
        for (int j = i + 1; j < stacks.size(); j++)
          if (net.minecraft.world.item.ItemStack.isSameItemSameComponents(stacks.get(i), stacks.get(j)))
            test.assertTrue(false, "Creative tab " + tab + " lists " + stacks.get(i).getItem() + " twice");
    }
  }
}
