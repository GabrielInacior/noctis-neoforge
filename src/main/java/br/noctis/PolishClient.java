package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import org.lwjgl.glfw.GLFW;

/**
 * Client side of the polish pass: the Runeforge, the Sanguine Anvil and the Accessories screens, and
 * the key that opens the last. The screens are real container screens: the slots are the menu's,
 * the buttons call {@code clickMenuButton} on the server, and every button previews the exact plan the
 * server will validate (the menus compute it on both sides).
 */
@EventBusSubscriber(modid = "noctis", value = Dist.CLIENT)
final class PolishClient {
  static final KeyMapping ACCESSORIES = new KeyMapping("key.noctis.accessories", GLFW.GLFW_KEY_Y, NoctisClient.CATEGORY);

  @SubscribeEvent
  static void keys(RegisterKeyMappingsEvent e) {
    e.register(ACCESSORIES);
  }

  @SubscribeEvent
  static void screens(RegisterMenuScreensEvent e) {
    e.register(Forge.RUNE_MENU.get(), RuneScreen::new);
    e.register(Forge.ANVIL_MENU.get(), AnvilScreen::new);
    e.register(Accessories.MENU.get(), AccScreen::new);
  }

  @SubscribeEvent
  static void tick(ClientTickEvent.Post e) {
    var mc = Minecraft.getInstance();
    while (ACCESSORIES.consumeClick()) if (mc.player != null && mc.screen == null) mc.player.connection.sendCommand("noctis accessories");
  }

  static int pact() {
    return NoctisClient.current == null ? 0 : NoctisClient.current.path();
  }

  static Skin skin() {
    return Skin.of(pact());
  }

  static void slotFrame(GuiGraphicsExtractor g, int x, int y) {
    UiKit.slot(g, skin(), x - 1, y - 1);
  }

  static void button(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, int x, int y, int w, int h, String label, boolean hover, boolean on) {
    UiKit.button(g, font, skin(), label, x, y, w, h, hover ? x : -999, hover ? y : -999, on);
  }

  /** A line that shrinks, down to three quarters, before it is cut. */
  static void squeeze(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, String text, int x, int y, int room, int color) {
    float k = Math.clamp(room / (float) Math.max(1, font.width(text)), .75f, 1f);
    g.pose().pushMatrix();
    g.pose().translate(x, y + (1 - k) * 4);
    g.pose().scale(k, k);
    g.text(font, UiKit.fit(font, text, (int) (room / k)), 0, 0, color, false);
    g.pose().popMatrix();
  }

  static void centred(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, String text, int cx, int y, int color) {
    g.text(font, text, cx - font.width(text) / 2, y, color, false);
  }

  static net.minecraft.util.FormattedCharSequence fit(net.minecraft.client.gui.Font font, Component c, int width) {
    return net.minecraft.locale.Language.getInstance().getVisualOrder(font.substrByWidth(c, width));
  }

  static boolean in(double mx, double my, int x, int y, int w, int h) {
    return mx >= x && mx < x + w && my >= y && my < y + h;
  }

  // ------------------------------------------------------------------ Runeforge
  static class RuneScreen extends AbstractContainerScreen<Forge.RuneMenu> {
    int hover = -1;

    RuneScreen(Forge.RuneMenu menu, Inventory inv, Component title) {
      super(menu, inv, title, 176, 228);
      inventoryLabelY = 10000;
      titleLabelY = 10000;
    }

    static final int[][] BUTTONS = new int[8][];

    static {
      // button id -> {x, y, w, h}
      BUTTONS[Forge.BTN_SOCKET] = new int[] {10, 108, 76, 14};
      BUTTONS[Forge.BTN_MERGE] = new int[] {90, 108, 76, 14};
      for (int i = 0; i < 3; i++) {
        BUTTONS[Forge.BTN_EXTRACT + i] = new int[] {102, 50 + i * 18, 32, 14};
        BUTTONS[Forge.BTN_REPLACE + i] = new int[] {136, 50 + i * 18, 32, 14};
      }
    }

    @Override
    public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
      super.extractBackground(g, mx, my, a);
      int x = leftPos, y = topPos;
      var skin = skin();
      UiKit.window(g, skin, x, y, imageWidth, imageHeight);
      g.text(font, title, x + 10, y + 9, skin.bright(), false);
      centred(g, font, T.s("Gear"), x + 20, y + 40, skin.muted());
      centred(g, font, T.s("Runes"), x + 82, y + 40, skin.muted());
      centred(g, font, T.s("Catalyst"), x + 146, y + 40, skin.muted());
      for (Slot s : menu.slots) slotFrame(g, x + s.x, y + s.y);
      int max = Runes.sockets(menu.gear());
      var list = Runes.runes(menu.gear());
      hover = -1;
      for (int i = 0; i < 3; i++) {
        int ry = y + 50 + i * 18;
        UiKit.well(g, skin, x + 8, ry - 1, 160, 17);
        if (i >= max) {
          g.text(font, Component.literal(T.s("No socket")), x + 14, ry + 3, skin.faint(), false);
          continue;
        }
        UiKit.pips(g, skin, x + 14, ry + 5, i < list.size() ? 1 : 0, 1, i < list.size() ? Runes.tint(list.get(i)) : skin.faint());
        String name = i < list.size() ? Runes.fullName(list.get(i)).getString() : T.s("Empty socket");
        squeeze(g, font, name, x + 24, ry + 4, i < list.size() ? 76 : 138, i < list.size() ? skin.bright() : skin.muted());
        if (i < list.size() && in(mx, my, x + 10, ry, 90, 15)) UiKit.tooltip(g, font, skin, name, mx, my);
        if (i < list.size()) {
          buttonAt(g, mx, my, Forge.BTN_EXTRACT + i, T.s("Out"));
          buttonAt(g, mx, my, Forge.BTN_REPLACE + i, T.s("Swap"));
        }
      }
      buttonAt(g, mx, my, Forge.BTN_SOCKET, T.s("Set rune"));
      buttonAt(g, mx, my, Forge.BTN_MERGE, T.s("Merge three"));
      UiKit.well(g, skin, x + 8, y + 124, 160, 21);
      var plan = hover >= 0 ? menu.plan(hover) : null;
      if (plan != null) {
        boolean priced = plan.ok() && !plan.cost().getString().isEmpty();
        int line = y + 126;
        for (var seq : font.split(plan.text(), 152)) {
          if (line > y + (priced ? 126 : 135)) break;
          g.text(font, seq, x + 12, line, plan.ok() ? skin.text() : skin.muted(), false);
          line += 9;
        }
        if (priced) g.text(font, plan.cost(), x + 12, y + 135, Skin.WARN, false);
      } else {
        squeeze(g, font, T.s("Hover a button to preview it."), x + 12, y + 131, 152, skin.muted());
      }
    }

    void buttonAt(GuiGraphicsExtractor g, int mx, int my, int id, String label) {
      int[] b = BUTTONS[id];
      boolean over = in(mx, my, leftPos + b[0], topPos + b[1], b[2], b[3]);
      if (over) hover = id;
      button(g, font, leftPos + b[0], topPos + b[1], b[2], b[3], label, over, menu.plan(id).ok());
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
      if (event.button() == 0 && hover >= 0 && minecraft != null && minecraft.gameMode != null && menu.plan(hover).ok()) {
        minecraft.gameMode.handleInventoryButtonClick(menu.containerId, hover);
        return true;
      }
      return super.mouseClicked(event, twice);
    }
  }

  // ------------------------------------------------------------------ Sanguine Anvil
  static class AnvilScreen extends AbstractContainerScreen<Forge.AnvilMenu> {
    int hover = -1;

    AnvilScreen(Forge.AnvilMenu menu, Inventory inv, Component title) {
      super(menu, inv, title, 176, 228);
      inventoryLabelY = 10000;
      titleLabelY = 10000;
    }

    static final int ROW = 16;

    @Override
    public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
      super.extractBackground(g, mx, my, a);
      int x = leftPos, y = topPos;
      var skin = skin();
      UiKit.window(g, skin, x, y, imageWidth, imageHeight);
      g.text(font, title, x + 10, y + 9, skin.bright(), false);
      for (Slot s : menu.slots) slotFrame(g, x + s.x, y + s.y);
      var offers = menu.offers();
      int pages = Math.max(1, (offers.size() + Forge.AnvilMenu.PER_PAGE - 1) / Forge.AnvilMenu.PER_PAGE);
      int page = Math.min(menu.page.get(), pages - 1);
      button(g, font, x + 112, y + 22, 18, 16, "<", in(mx, my, x + 112, y + 22, 18, 16), pages > 1);
      button(g, font, x + 148, y + 22, 18, 16, ">", in(mx, my, x + 148, y + 22, 18, 16), pages > 1);
      centred(g, font, (page + 1) + "/" + pages, x + 139, y + 26, skin.muted());
      hover = -1;
      if (menu.box.getItem(0).isEmpty()) {
        squeeze(g, font, T.s("Set an item on the anvil."), x + 12, y + 56, 152, skin.muted());
      } else if (offers.isEmpty()) {
        squeeze(g, font, T.s("Nothing more can be written on this item."), x + 12, y + 56, 152, skin.muted());
      }
      for (int i = 0; i < Forge.AnvilMenu.PER_PAGE; i++) {
        int index = page * Forge.AnvilMenu.PER_PAGE + i;
        if (index >= offers.size()) break;
        var o = offers.get(index);
        int ry = y + 46 + i * ROW;
        boolean over = in(mx, my, x + 8, ry, 160, ROW - 2);
        var why = menu.refusal(o);
        if (over) hover = i;
        int school = Enchants.SCHOOL.getOrDefault(o.holder().unwrapKey().map(k -> k.identifier().getPath()).orElse(""), 0);
        UiKit.well(g, skin, x + 8, ry - 1, 160, ROW);
        if (over) UiKit.row(g, skin, x + 9, ry, 158, ROW - 2, false, true);
        g.fill(x + 10, ry + 1, x + 12, ry + ROW - 3, school == 0 ? skin.muted() : Enchants.SCHOOL_COLOR[school] | 0xff000000);
        var name = Component.empty().append(o.holder().value().description()).append(" " + roman(o.level()));
        squeeze(g, font, name.getString(), x + 15, ry + 3, 90, why == null ? skin.bright() : skin.faint());
        g.text(font, Component.literal(o.vials() + "v " + o.ichor() + "i"), x + 108, ry + 3, why == null ? Skin.WARN : skin.faint(), false);
        g.text(font, Component.literal("L" + o.bloodLevel()), x + 144, ry + 3, why == null ? Skin.GOOD : Skin.BAD, false);
      }
    }

    static String roman(int n) {
      return new String[] {"", "I", "II", "III", "IV", "V"}[Math.min(n, 5)];
    }

    @Override
    protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
      super.extractTooltip(g, mx, my);
      // the three slots name themselves when empty: there is no room for words under them
      String[] slots = {T.s("Item"), T.s("Vials"), T.s("Ichor")};
      for (int i = 0; i < 3; i++)
        if (menu.box.getItem(i).isEmpty() && in(mx, my, leftPos + 12 + i * 24, topPos + 22, 16, 16)) UiKit.tooltip(g, font, skin(), slots[i], mx, my);
      var offers = menu.offers();
      int pages = Math.max(1, (offers.size() + Forge.AnvilMenu.PER_PAGE - 1) / Forge.AnvilMenu.PER_PAGE);
      int index = Math.min(menu.page.get(), pages - 1) * Forge.AnvilMenu.PER_PAGE + hover;
      if (hover < 0 || index >= offers.size()) return;
      var o = offers.get(index);
      var key = o.holder().unwrapKey().map(k -> k.identifier().getPath()).orElse("");
      var lines = new ArrayList<Component>();
      lines.add(Component.empty().append(o.holder().value().description()).append(" " + roman(o.level())));
      lines.add(Component.translatable("enchantment.noctis." + key + ".desc").withColor(0xa8a0b0));
      lines.add(T.tr("Costs %s Blood Vials and %s Ichor.", o.vials(), o.ichor()).withColor(Skin.WARN & 0xffffff));
      var why = menu.refusal(o);
      lines.add(why == null ? T.tr("Click to write it.").withColor(Skin.GOOD & 0xffffff) : why);
      UiKit.tooltip(g, font, skin(), lines, mx, my);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
      if (event.button() == 0 && minecraft != null && minecraft.gameMode != null) {
        int x = leftPos, y = topPos;
        if (in(event.x(), event.y(), x + 112, y + 22, 18, 16)) {
          minecraft.gameMode.handleInventoryButtonClick(menu.containerId, 6);
          return true;
        }
        if (in(event.x(), event.y(), x + 148, y + 22, 18, 16)) {
          minecraft.gameMode.handleInventoryButtonClick(menu.containerId, 7);
          return true;
        }
        if (hover >= 0) {
          minecraft.gameMode.handleInventoryButtonClick(menu.containerId, hover);
          return true;
        }
      }
      return super.mouseClicked(event, twice);
    }
  }

  // ------------------------------------------------------------------ Accessories
  static class AccScreen extends AbstractContainerScreen<Accessories.AccMenu> {
    AccScreen(Accessories.AccMenu menu, Inventory inv, Component title) {
      super(menu, inv, title, 176, 200);
      inventoryLabelY = 10000;
      titleLabelY = 10000;
    }

    @Override
    public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
      super.extractBackground(g, mx, my, a);
      int x = leftPos, y = topPos;
      var skin = skin();
      UiKit.window(g, skin, x, y, imageWidth, imageHeight);
      g.text(font, Component.literal(T.s("Accessories")), x + 10, y + 9, skin.bright(), false);
      for (Slot s : menu.slots) slotFrame(g, x + s.x, y + s.y);
      // sets
      var worn = new ArrayList<String>();
      for (int i = 0; i < 9; i++) {
        var p = Accessories.of(menu.acc.getItem(i));
        if (p != null) worn.add(p.id());
      }
      g.text(font, Component.literal(T.s("Sets")), x + 90, y + 21, skin.accent(), false);
      for (int k = 0; k < Accessories.SETS.size(); k++) {
        var fam = Accessories.SETS.get(k);
        int n = Accessories.setCount(fam, worn), ty = y + 31 + k * 17;
        int color = n >= 4 ? Skin.GOOD : n >= 2 ? Skin.WARN : skin.muted();
        UiKit.row(g, skin, x + 88, ty - 1, 80, 16, false, in(mx, my, x + 88, ty - 1, 80, 16));
        squeeze(g, font, T.s(fam.name()), x + 90, ty, 76, color);
        UiKit.pips(g, skin, x + 90, ty + 9, n, fam.members().size(), color);
      }
      g.text(font, Component.literal(worn.size() + "/9"), x + 166 - font.width(worn.size() + "/9"), y + 21, skin.muted(), false);
      var energy = GearEnergy.accessorySummary(worn);
      if (energy != null) {
        // two lines fit above the inventory; a longer summary (a translation) is set smaller
        float k = font.split(energy, 156).size() > 2 ? .75f : 1f;
        var rows = font.split(energy, Math.round(156 / k));
        g.pose().pushMatrix();
        g.pose().translate(x + 10, y + 100);
        g.pose().scale(k, k);
        for (int i = 0; i < rows.size() && i < 2; i++) g.text(font, rows.get(i), 0, i * 9, Skin.ARCANE, false);
        g.pose().popMatrix();
      }
    }

    @Override
    protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
      super.extractTooltip(g, mx, my);
      var worn = new ArrayList<String>();
      for (int i = 0; i < 9; i++) {
        var p = Accessories.of(menu.acc.getItem(i));
        if (p != null) worn.add(p.id());
      }
      for (int k = 0; k < Accessories.SETS.size(); k++) {
        if (!in(mx, my, leftPos + 88, topPos + 30 + k * 17, 80, 16)) continue;
        var fam = Accessories.SETS.get(k);
        int n = Accessories.setCount(fam, worn);
        var lines = new ArrayList<Component>();
        lines.add(Component.literal(T.s(fam.name())).withColor(skin().bright() & 0xffffff));
        for (var m : fam.members()) {
          var item = Foundry.item(m).getDefaultInstance();
          lines.add(Component.literal((worn.contains(m) ? "+ " : "- ") + item.getHoverName().getString()).withColor(worn.contains(m) ? 0x9cdeb2 : 0x7a708a));
        }
        lines.add(Component.literal("2: " + T.s(fam.twoText())).withColor(n >= 2 ? 0xd9a441 : 0x7a708a));
        lines.add(Component.literal("4: " + T.s(fam.fourText())).withColor(n >= 4 ? 0xd9a441 : 0x7a708a));
        UiKit.tooltip(g, font, skin(), lines, mx, my);
      }
      for (int i = 0; i < 9; i++)
        if (menu.acc.getItem(i).isEmpty() && in(mx, my, leftPos + Accessories.slotX(i), topPos + Accessories.slotY(i), 16, 16))
          UiKit.tooltip(g, font, skin(), T.s(Accessories.CAT_NAME[Accessories.SLOT_CAT[Accessories.GRID[i]]]), mx, my);
    }
  }
}
