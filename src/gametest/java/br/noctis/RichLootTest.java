package br.noctis;

import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.TagParser;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;

/**
 * Loot of the furnished dungeon-class structures (tools/castle_loot.py, tools/rich_loot.py): every table under chests/castle and
 * chests/rich loads and rolls at least one item, and the keys that a table hands out open the `lock` that the castle's chests carry and
 * nothing else does (vanilla LockCode, the same predicate tools/castle_kit.py writes into the chest).
 */
final class RichLootTest {
  private RichLootTest() {}

  /** The vanilla lock asks the stack in the player's main hand. */
  static boolean can(net.minecraft.world.LockCode lock, net.minecraft.server.level.ServerPlayer player, ItemStack stack) {
    player.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, stack);
    return lock.canUnlock(player);
  }

  static void run(GameTestHelper test) {
    var level = test.getLevel();
    var server = level.getServer();
    var manager = server.getResourceManager();
    Set<String> keys = new HashSet<>();
    int tables = 0;
    for (String dir : new String[] {"loot_table/chests/castle", "loot_table/chests/rich"}) {
      for (var e : manager.listResources(dir, p -> p.getPath().endsWith(".json")).keySet()) {
        if (!e.getNamespace().equals("noctis")) continue;
        String path = e.getPath().substring("loot_table/".length(), e.getPath().length() - ".json".length());
        var key = ResourceKey.create(Registries.LOOT_TABLE, Identifier.fromNamespaceAndPath("noctis", path));
        LootTable table = server.reloadableRegistries().getLootTable(key);
        test.assertTrue(table != LootTable.EMPTY, "Loot table loads: " + path);
        int items = 0;
        for (int roll = 0; roll < 40; roll++) {
          var params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, Vec3.ZERO).create(LootContextParamSets.CHEST);
          for (ItemStack s : table.getRandomItems(params)) {
            if (!s.isEmpty()) items++;
            var data = s.get(DataComponents.CUSTOM_DATA);
            if (s.is(Items.TRIPWIRE_HOOK) && data != null && data.copyTag().contains("noctis_key")) keys.add(data.copyTag().getStringOr("noctis_key", ""));
          }
        }
        test.assertTrue(items > 20, "Loot table rolls items: " + path + " (" + items + " in 40 rolls)");
        tables++;
      }
    }
    test.assertTrue(tables >= 30, "Furnished-structure loot tables found: " + tables);
    test.assertTrue(keys.containsAll(Set.of("treasury", "vault")), "The castle hands out its keys: " + keys);

    var player = test.makeMockServerPlayerInLevel();
    for (String id : keys) {
      try {
        var lockTag = TagParser.parseCompoundFully("{items:[\"minecraft:tripwire_hook\"],components:{\"minecraft:custom_data\":{noctis_key:\"" + id + "\"}}}");
        var lock = net.minecraft.world.LockCode.CODEC.parse(level.registryAccess().createSerializationContext(NbtOps.INSTANCE), lockTag).getOrThrow();
        var key = new ItemStack(Items.TRIPWIRE_HOOK);
        key.set(DataComponents.CUSTOM_DATA, net.minecraft.world.item.component.CustomData.of(TagParser.parseCompoundFully("{noctis_key:\"" + id + "\"}")));
        test.assertTrue(can(lock, player, key), "The " + id + " key opens its lock");
        test.assertTrue(!can(lock, player, new ItemStack(Items.TRIPWIRE_HOOK)), "A plain tripwire hook does not open the " + id + " lock");
        var other = new ItemStack(Items.TRIPWIRE_HOOK);
        other.set(DataComponents.CUSTOM_DATA, net.minecraft.world.item.component.CustomData.of(TagParser.parseCompoundFully("{noctis_key:\"other\"}")));
        test.assertTrue(!can(lock, player, other), "Another key does not open the " + id + " lock");
      } catch (com.mojang.brigadier.exceptions.CommandSyntaxException ex) {
        test.assertTrue(false, "Lock tag parses: " + ex.getMessage());
      }
    }
  }
}
