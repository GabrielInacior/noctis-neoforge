package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.Filterable;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.component.WrittenBookContent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * The Gazetteer (docs/PLACE_NAMES.md): a written book that lists the named places a player has discovered, one page each,
 * with the type, the position and the founding line of the place. Lore lives in books, not signs.
 *
 * <p>How a player gets one: a scholar of any faction writes it on request (a line in the dialogue hub), a chest of a library
 * or a chancery may hold one (the loot modifier {@code gazetteer_libraries}), and {@code /noctis places gazetteer} writes it.
 * A Gazetteer carries the marker {@link #MARK} and rewrites its own pages for whoever holds it: when its owner discovers a
 * place, when the owner logs in, and when it is opened (right click), so the book is never older than the journey.
 */
final class PlaceBook {
  private PlaceBook() {}

  /** Most pages a book may have is 100; one is the cover. */
  static final int MAX_ENTRIES = 96;

  /** The custom data flag that makes a written book a Gazetteer. */
  static final String MARK = "noctis_gazetteer";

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
    for (var p : shown(found)) {
      pages.add(
          T.tr(
              "§l%s§r\n§7%s\n(%s, %s, %s) in %s\n\n§o%s",
              p.full(), p.noun(), p.x, p.y, p.z, dimension(p.dim), p.founding()));
    }
    return pages;
  }

  /**
   * The places a book can hold, in the order they were found. When there are more than {@link #MAX_ENTRIES} the newest go in, but the
   * minor places (wrecks, mineshafts, portals) give way first, so that a shelf of shipwrecks never pushes the castles out of the book.
   */
  static List<PlaceNames.Place> shown(List<PlaceNames.Place> found) {
    if (found.size() <= MAX_ENTRIES) return found;
    int room = MAX_ENTRIES;
    var keep = new java.util.HashSet<PlaceNames.Place>();
    for (int i = found.size() - 1; i >= 0 && room > 0; i--)
      if (!found.get(i).minor) {
        keep.add(found.get(i));
        room--;
      }
    for (int i = found.size() - 1; i >= 0 && room > 0; i--)
      if (found.get(i).minor) {
        keep.add(found.get(i));
        room--;
      }
    var out = new ArrayList<PlaceNames.Place>();
    for (var p : found) if (keep.contains(p)) out.add(p);
    return out;
  }

  /** The places a player has discovered, oldest first. */
  static List<PlaceNames.Place> foundBy(ServerPlayer p) {
    var found = new ArrayList<PlaceNames.Place>();
    var reg = PlaceNames.current();
    if (reg == null) return found;
    for (long h : PlaceNames.seen(p)) {
      var place = reg.byHash(h);
      if (place != null) found.add(place);
    }
    return found;
  }

  private static WrittenBookContent content(ServerPlayer p) {
    var found = foundBy(p);
    List<Component> pages = found.isEmpty() ? List.of(T.tr("§l§6Gazetteer§r\n\n§7Nothing is written yet.\n\nWalk to a named place, and its page will be here the next time you open this book.")) : pages(p.getPlainTextName(), found);
    return new WrittenBookContent(Filterable.passThrough("Gazetteer"), p.getPlainTextName(), 0, new ArrayList<>(pages.stream().map(Filterable::passThrough).toList()), true);
  }

  /** A new Gazetteer for a player, or null when the player has found nothing yet. */
  static ItemStack book(ServerPlayer p) {
    if (foundBy(p).isEmpty()) return null;
    var stack = new ItemStack(Items.WRITTEN_BOOK);
    stack.set(DataComponents.WRITTEN_BOOK_CONTENT, content(p));
    CustomData.update(DataComponents.CUSTOM_DATA, stack, t -> t.putBoolean(MARK, true));
    return stack;
  }

  static boolean is(ItemStack stack) {
    return stack.is(Items.WRITTEN_BOOK) && stack.getOrDefault(DataComponents.CUSTOM_DATA, CustomData.EMPTY).copyTag().contains(MARK);
  }

  /** Rewrites the pages of a Gazetteer for the player who holds it. */
  static void refresh(ServerPlayer p, ItemStack stack) {
    stack.set(DataComponents.WRITTEN_BOOK_CONTENT, content(p));
  }

  /** Brings every Gazetteer in the player's inventory up to date. Returns how many there were. */
  static int refreshAll(ServerPlayer p) {
    int n = 0;
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) {
      var stack = inv.getItem(i);
      if (is(stack)) {
        refresh(p, stack);
        n++;
      }
    }
    return n;
  }

  /** Writes a Gazetteer for a player, or brings the one they carry up to date. */
  static boolean give(ServerPlayer p) {
    int had = refreshAll(p);
    if (had > 0) {
      Noctis.say(p, T.tr("§6Your Gazetteer is up to date."));
      return true;
    }
    var stack = book(p);
    if (stack == null) {
      Noctis.say(p, T.tr("§7The Gazetteer has nothing to write yet. Walk to a named place first."));
      return false;
    }
    Quests.give(p, stack);
    Noctis.say(p, T.tr("§6You write the Gazetteer: every named place you have found so far."));
    return true;
  }

  static void init() {
    // opening the book: the held copy is rewritten and sent before the server asks the client to open it
    NeoForge.EVENT_BUS.addListener((PlayerInteractEvent.RightClickItem e) -> {
      if (e.getEntity() instanceof ServerPlayer p && is(e.getItemStack())) {
        refresh(p, e.getItemStack());
        p.inventoryMenu.sendAllDataToRemote();
      }
    });
  }
}
