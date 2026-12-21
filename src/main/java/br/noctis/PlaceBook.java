package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.Filterable;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.WrittenBookContent;

/**
 * The Gazetteer (docs/PLACE_NAMES.md): a written book that lists the named places a player has discovered, one page each,
 * with the type, the position and the founding line of the place. It is a snapshot made on request, so it is also what a
 * cartographer would sell: lore lives in books, not signs.
 */
final class PlaceBook {
  private PlaceBook() {}

  /** Most pages a book may have is 100; one is the cover and one the index. */
  static final int MAX_ENTRIES = 96;

  private static Component dimension(String dim) {
    return switch (dim) {
      case "minecraft:overworld" -> T.tr("the Overworld");
      case "minecraft:the_nether" -> T.tr("the Nether");
      case "minecraft:the_end" -> T.tr("the End");
      case "noctis:gehena" -> T.tr("Gehena");
      case "noctis:limiar" -> T.tr("the Threshold");
      default -> Component.literal(dim);
    };
  }

  /** The pages for a list of discovered places, as the book shows them. */
  static List<Component> pages(String owner, List<PlaceNames.Place> found) {
    var pages = new ArrayList<Component>();
    pages.add(T.tr("§l§6Gazetteer§r\n\n§7Kept by %s\n\n%s named places, set down as they were found.\n\nThe proper names are the places' own. The rest is only what the road teaches.", owner, found.size()));
    int n = Math.min(found.size(), MAX_ENTRIES);
    for (int i = 0; i < n; i++) {
      var p = found.get(i);
      pages.add(
          T.tr(
              "§l%s§r\n§7%s\n(%s, %s, %s) in %s\n\n§o%s",
              p.full(), p.noun(), p.x, p.y, p.z, dimension(p.dim), p.founding()));
    }
    return pages;
  }

  /** The book itself, or null when the player has found nothing yet. */
  static ItemStack book(ServerPlayer p) {
    var reg = PlaceNames.current();
    if (reg == null) return null;
    var found = new ArrayList<PlaceNames.Place>();
    for (long h : PlaceNames.seen(p)) {
      var place = reg.byHash(h);
      if (place != null) found.add(place);
    }
    if (found.isEmpty()) return null;
    var stack = new ItemStack(Items.WRITTEN_BOOK);
    var content = new WrittenBookContent(Filterable.passThrough("Gazetteer"), p.getPlainTextName(), 0, new ArrayList<>(pages(p.getPlainTextName(), found).stream().map(Filterable::passThrough).toList()), true);
    stack.set(DataComponents.WRITTEN_BOOK_CONTENT, content);
    return stack;
  }

  static boolean give(ServerPlayer p) {
    var stack = book(p);
    if (stack == null) {
      Noctis.say(p, T.tr("§7The Gazetteer has nothing to write yet. Walk to a named place first."));
      return false;
    }
    if (!p.getInventory().add(stack)) p.drop(stack, false);
    Noctis.say(p, T.tr("§6You write the Gazetteer: every named place you have found so far."));
    return true;
  }
}
