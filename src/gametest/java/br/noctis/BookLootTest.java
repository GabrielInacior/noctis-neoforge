package br.noctis;

import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.contents.TranslatableContents;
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
 * Loot books (tools/book_loot.py, phase 7b): every wrapper table under chests/books loads, still rolls the original table, and hands out copies of volumes: a written book of
 * at least three pages, generation 1, an empty author (the byline is the translatable lore line), and a translatable name. The copy a chest gives is the same item as the one on the lectern.
 */
final class BookLootTest {
  private BookLootTest() {}

  static void run(GameTestHelper test) {
    var level = test.getLevel();
    var server = level.getServer();
    var manager = server.getResourceManager();
    int tables = 0, books = 0;
    for (var e : manager.listResources("loot_table/chests/books", p -> p.getPath().endsWith(".json")).keySet()) {
      if (!e.getNamespace().equals("noctis")) continue;
      String path = e.getPath().substring("loot_table/".length(), e.getPath().length() - ".json".length());
      var key = ResourceKey.create(Registries.LOOT_TABLE, Identifier.fromNamespaceAndPath("noctis", path));
      LootTable table = server.reloadableRegistries().getLootTable(key);
      test.assertTrue(table != LootTable.EMPTY, "Book loot table loads: " + path);
      int mine = 0;
      for (int roll = 0; roll < 12; roll++) {
        var params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, Vec3.ZERO).create(LootContextParamSets.CHEST);
        for (ItemStack s : table.getRandomItems(params)) {
          if (!s.is(Items.WRITTEN_BOOK)) continue;
          var content = s.get(DataComponents.WRITTEN_BOOK_CONTENT);
          // the wrapped original table may hold books of its own (a few chests do); only the volume copies are checked
          if (content != null && !content.pages().isEmpty() && !(content.pages().get(0).raw().getContents() instanceof TranslatableContents tc0 && tc0.getKey().contains(".vol."))) continue;
          test.assertTrue(content != null && content.pages().size() >= 3, "A loot book has at least three pages: " + path);
          test.assertTrue(content.generation() == 1, "A loot book is a copy: " + path);
          test.assertTrue(content.author().isEmpty(), "A loot book has no English byline: " + path);
          var name = s.get(DataComponents.CUSTOM_NAME);
          test.assertTrue(name != null && name.getContents() instanceof TranslatableContents, "A loot book has a translatable name: " + path);
          var first = content.pages().get(0).raw();
          test.assertTrue(first.getContents() instanceof TranslatableContents t && t.getKey().contains(".vol."), "A loot book page is a translation key: " + path);
          mine++;
        }
      }
      test.assertTrue(mine >= 12, "A book wrapper hands out at least one volume a roll: " + path + " (" + mine + " in 12 rolls)");
      books += mine;
      tables++;
    }
    test.assertTrue(tables >= 20, "Book loot tables found: " + tables);
    test.assertTrue(books >= tables * 12, "Books rolled: " + books);
  }
}
