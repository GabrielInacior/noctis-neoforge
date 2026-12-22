package br.noctis;

import static br.noctis.NoctisClient.*;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.client.event.ScreenEvent;
import org.lwjgl.glfw.GLFW;

/** Kept above the survival inventory so the recipe book and JEI retain their columns. */
final class PactShortcuts {
  static final KeyMapping[] SLOTS = new KeyMapping[5];

  static {
    for (int i = 0; i < 5; i++)
      SLOTS[i] = new KeyMapping("key.noctis.quick" + (i + 1), GLFW.GLFW_KEY_UNKNOWN, CATEGORY);
  }

  static void attach(ScreenEvent.Init.Post event) {
    if (!(event.getScreen() instanceof InventoryScreen inv)) return;
    if (current == null || current.path() == 0) return;
    var shown = new java.util.ArrayList<Integer>();
    shown.add(0);
    if (current.line() >= 0) {
      shown.add(1);
      shown.add(2);
    }
    shown.add(3);
    shown.add(4);
    for (int n = 0; n < shown.size(); n++) event.addListener(new Tab(inv, shown.get(n), n, shown.size()));
  }

  static void press(int index) {
    var mc = Minecraft.getInstance();
    if (index == 0 || current == null || current.path() == 0) {
      command("");
      return;
    }
    if (index == 4) command("accessories");
    else if (index == 1) mc.setScreen(new WebScreen());
    else if (index == 2) mc.setScreen(new ArtScreen(current.path()));
    else if (current.line() < 0) {
      if (mc.level != null && mc.level.dimension() == Hall.KEY) command("");
      else {
        mc.setScreen(null);
        command("hall");
      }
    } else command("wheel");
  }

  static final class Tab extends Button {
    static final String[] PACT = {T.n("Choose a Pact"), T.n("Vampire"), T.n("Werewolf"), T.n("Hunter")};
    static final String[] GEMS = {"grimorio", "bloodstone", "moonsteel", "sunstone"};
    static final String[] ICONS = {"grimorio", "primordial_core", "rune_ember", "rune_gale", "sanguine_signet"};
    static final KeyMapping[] KEYS = {BOOK, WEB, LIBRARY, WHEEL, PolishClient.ACCESSORIES};
    final int index;
    int last = -1;

    Tab(InventoryScreen inventory, int i, int place, int count) {
      super(
          inventory.width / 2 - (23 * count - 2) / 2 + 23 * place,
          Math.max(1, inventory.getGuiTop() - 24),
          21,
          21,
          Component.empty(),
          b -> press(i),
          DEFAULT_NARRATION);
      index = i;
      refresh();
    }

    void refresh() {
      int path = current == null ? 0 : current.path(), line = current == null ? -1 : current.line();
      int state = path * 16 + line + 1;
      if (last == state) return;
      last = state;
      active = index == 0 || path > 0;
      String label =
          switch (index) {
            case 0 -> path == 0 ? TC.s(PACT[0]) : TC.s("%s Menu", TC.s(PACT[path]));
            case 1 -> TC.s("Blood Web");
            case 2 -> TC.s("Art Library");
            case 4 -> TC.s("Accessories");
            default -> line < 0 && path != 0 ? TC.s("Hall of Oaths") : TC.s("Quick Wheel");
          };
      String detail =
          index == 3 && line < 0 && path != 0
              ? TC.s("Choose your bloodline")
              : KEYS[index].isUnbound() ? "" : KEYS[index].getTranslatedKeyMessage().getString();
      setMessage(Component.literal(label));
      setTooltip(
          Tooltip.create(
              Component.literal(
                  label
                      + (detail.isEmpty() ? "" : " · " + detail)
                      + (index == 0 && line >= 0 ? "\n" + Bloodline.LINES[line].label() : ""))));
    }

    @Override
    protected void extractContents(GuiGraphicsExtractor g, int mx, int my, float tick) {
      refresh();
      int path = current == null ? 0 : current.path();
      int x = getX(), y = getY(), hue = Grimoire.HUE[path];
      var skin = Skin.of(path);
      UiKit.part(g, skin, !active ? UiKit.Part.BUTTON_OFF : isHoveredOrFocused() ? UiKit.Part.BUTTON_HOVER : UiKit.Part.BUTTON, x, y, 21, 21);
      if (active) g.fill(x + 6, y + 19, x + 15, y + 20, hue);
      String id =
          index == 0
              ? GEMS[path]
              : index == 3 && current != null && current.line() < 0 ? "grimorio" : ICONS[index];
      g.item(
          net.minecraft.core.registries.BuiltInRegistries.ITEM
              .getValue(net.minecraft.resources.Identifier.fromNamespaceAndPath("noctis", id))
              .getDefaultInstance(),
          x + 3,
          y + 2);
      if (!active) g.fill(x + 2, y + 2, x + 19, y + 19, Skin.alpha(skin.well(), 0xb0));
    }
  }
}
