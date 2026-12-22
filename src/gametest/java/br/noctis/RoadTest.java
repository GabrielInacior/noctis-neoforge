package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;

/**
 * Walks the Road of Realms (docs/PROGRESSION_REALMS.md) with a mock player: the order of the steps, the one new gate on the Pilgrim Key, the
 * rewards of a first crossing (once), the daily tithe and the pieces each step asks for. That those pieces can be obtained at all is proved
 * without a game by tools/road_check.py.
 */
final class RoadTest {
  private RoadTest() {}

  static void run(GameTestHelper test, ServerPlayer p) {
    var saved = data(p).copy();
    var level = test.getLevel();
    var server = level.getServer();
    var nether = server.getLevel(Level.NETHER);
    var end = server.getLevel(Level.END);
    var limiar = server.getLevel(Noctis.REALM);
    var gehena = server.getLevel(Gehena.KEY);
    var home = p.position();
    var from = (net.minecraft.server.level.ServerLevel) p.level();
    var inv = new java.util.ArrayList<ItemStack>();
    for (int i = 0; i < p.getInventory().getContainerSize(); i++) inv.add(p.getInventory().getItem(i).copy());
    try {
      p.getInventory().clearContent();
      for (var k : new String[] {"trials", "wins", "gateStage", "royals", "road"}) put(p, k, 0);
      put(p, "path", 0);
      test.assertTrue(Road.current(p) == -1 && Road.chapter(p) == null, "No road without a pact");
      put(p, "path", 3);
      put(p, "blevel", 1);
      test.assertTrue(Road.current(p) == Road.TRIAL && Road.next(p).key().equals("road.trial@"), "The road starts at the Trial and waits for its level");
      for (int i = 1; i < Road.STEPS.size(); i++) test.assertTrue(Road.STEPS.get(i - 1).level() < Road.STEPS.get(i).level(), "Steps rise in level at " + i);

      // first crossings pay once; the bit is kept
      put(p, "blevel", GEHENA);
      Road.entered(p, Level.NETHER);
      int crowns = count(p, "silver_crown");
      test.assertTrue(crowns == 2 && Road.bit(p, Road.BIT_NETHER), "First crossing of the Nether pays two crowns: " + crowns);
      Road.entered(p, Level.NETHER);
      test.assertTrue(count(p, "silver_crown") == crowns, "A second crossing pays nothing");

      // the chain, one step at a time
      put(p, "trials", 1);
      test.assertTrue(Road.current(p) == Road.NETHER, "Trial won: the Nether");
      p.getInventory().add(new ItemStack(Items.BLAZE_ROD));
      Road.set(p, Road.BIT_FIRE);
      test.assertTrue(Road.current(p) == Road.SOVEREIGN, "Fire taken: the Limiar");
      put(p, "wins", 1);
      test.assertTrue(Road.current(p) == Road.VHARN, "A Sovereign fallen: Vharn");

      // the key: refused without a Sovereign even with the heart in hand, accepted with one
      put(p, "wins", 0);
      put(p, "gateStage", 1);
      p.teleportTo(nether, .5, 80, .5, java.util.Set.of(), 0, 0, true);
      p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Foundry.item("cinder_heart")));
      data(p).remove("gate");
      test.assertTrue(!Gehena.route(p) && get(p, "gateStage") == 1 && !p.getOffhandItem().isEmpty(), "No Sovereign: the key stays cold and the heart is kept");
      put(p, "wins", 1);
      test.assertTrue(Gehena.route(p) && get(p, "gateStage") == 2, "With a Sovereign the heart attunes the key");
      test.assertTrue(Road.current(p) == Road.NYX, "Then Nyx");
      p.teleportTo(end, .5, 80, .5, java.util.Set.of(), 0, 0, true);
      p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Foundry.item("void_eye")));
      test.assertTrue(Gehena.route(p) && get(p, "gateStage") == 3 && Road.current(p) == Road.GATE, "The Void Eye finishes the key");
      Road.entered(p, Gehena.KEY);
      test.assertTrue(Road.current(p) == Road.CROWN, "Gehena entered: a dynasty");
      put(p, "royals", 2);
      test.assertTrue(Road.current(p) == Road.SERAPH, "A King fallen: the Seraph");
      Road.seraph(p);
      test.assertTrue(Road.current(p) == -1 && Road.chapter(p).how() == 5, "The road ends at the Seraph");

      // every step is named and placed, and the chapter shows the whole road
      test.assertTrue(Road.chapter(p).lines().size() >= Road.STEPS.size(), "The Journal lists every step");
      for (int i = 0; i < Road.STEPS.size(); i++) test.assertTrue(!Road.goal(p, i).getString().isEmpty() && !Road.place(p, i).getString().isEmpty(), "Step text " + i);

      // the Seraph asks for the Limiar
      var ascension = Rites.ALL.stream().filter(r -> r.id().equals("ascension")).findFirst().orElseThrow();
      test.assertTrue(java.util.List.of(ascension.offerings()).contains("noctis:spirit_pearl"), "The Seraph asks for a Spirit Pearl");
      for (var item : new String[] {"mirror_silver", "spirit_pearl", "profane_obsidian", "pilgrim_key", "espelho", "cinder_heart", "void_eye"})
        test.assertTrue(BuiltInRegistries.ITEM.containsKey(Identifier.parse("noctis:" + item)), "Road item " + item);
      var frame = ProgressionTest.resource("recipe/profane_obsidian.json");
      test.assertTrue(frame != null && frame.contains("noctis:mirror_silver"), "The Crimson Gate frame drinks Mirror Silver");

      // the tithe of every realm: pays once a day, everything it names exists
      for (var realm : new net.minecraft.server.level.ServerLevel[] {nether, limiar, end, gehena}) {
        var t = Road.Tithe.of(realm.dimension());
        for (var id : t.pay()) test.assertTrue(BuiltInRegistries.ITEM.containsKey(Identifier.parse("noctis:" + id)), "Tithe item " + id);
        p.teleportTo(realm, .5, 90, .5, java.util.Set.of(), 0, 0, true);
        p.getInventory().clearContent();
        data(p).remove("tithe_day_" + t.key());
        for (int i = 0; i < t.goal() - 1; i++) Road.hunted(p);
        test.assertTrue(count(p, t.pay()[0]) == 0, "No pay before the goal in " + t.key());
        Road.hunted(p);
        int paid = count(p, t.pay()[0]);
        test.assertTrue(paid > 0, "The tithe of " + t.key() + " pays");
        for (int i = 0; i < t.goal(); i++) Road.hunted(p);
        test.assertTrue(count(p, t.pay()[0]) == paid, "One tithe a day in " + t.key());
      }
      test.assertTrue(Road.Tithe.of(Level.OVERWORLD) == null, "No tithe at home");
    } finally {
      p.teleportTo(from, home.x, home.y, home.z, java.util.Set.of(), 0, 0, true);
      p.getInventory().clearContent();
      for (int i = 0; i < inv.size(); i++) p.getInventory().setItem(i, inv.get(i));
      p.getPersistentData().put("noctis", saved);
    }
  }

  static int count(ServerPlayer p, String id) {
    var item = Foundry.item(id);
    int n = 0;
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) if (inv.getItem(i).is(item)) n += inv.getItem(i).getCount();
    return n;
  }
}
