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

  static final int[] ACCENT = {0xffb8a0c8, 0xffe0354f, 0xff6fb4e8, 0xffe8a23a};
  static final int INK = 0xffe8dcef, DIM = 0xff9a8fa6, GOOD = 0xff9cdeb2, BAD = 0xffe0354f;

  static void slotFrame(GuiGraphicsExtractor g, int x, int y, int accent) {
    g.fill(x - 1, y - 1, x + 17, y + 17, 0xff0b0710);
    g.fill(x, y, x + 16, y + 16, 0xff2a2030);
    g.fill(x - 1, y - 1, x + 17, y, accent & 0x80ffffff | 0x50000000);
  }

  static void button(GuiGraphicsExtractor g, net.minecraft.client.gui.Font font, int x, int y, int w, int h, String label, boolean hover, boolean on) {
    int accent = ACCENT[pact()];
    g.fill(x, y, x + w, y + h, on ? (hover ? accent : (accent & 0x00ffffff | 0xa0000000)) : 0xff2a2230);
    g.fill(x + 1, y + 1, x + w - 1, y + h - 1, on ? (hover ? 0xff3a2a44 : 0xff1c1424) : 0xff17111d);
    g.centeredText(font, Component.literal(label), x + w / 2, y + (h - 8) / 2 + 1, on ? INK : 0xff6a6074);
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
        BUTTONS[Forge.BTN_EXTRACT + i] = new int[] {112, 50 + i * 18, 26, 14};
        BUTTONS[Forge.BTN_REPLACE + i] = new int[] {140, 50 + i * 18, 26, 14};
      }
    }

    @Override
    public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
      super.extractBackground(g, mx, my, a);
      int x = leftPos, y = topPos;
      UiKit.panel(g, pact(), 0, x, y, imageWidth, imageHeight);
      g.text(font, title, x + 10, y + 7, INK, false);
      label(g, x + 12, y + 40, T.s("Gear"));
      label(g, x + 52, y + 40, T.s("Runes"));
      label(g, x + 146, y + 40, T.s("Catalyst"));
      for (Slot s : menu.slots) if (s.index < 5 && s.container == menu.box) slotFrame(g, x + s.x, y + s.y, ACCENT[pact()]);
      for (Slot s : menu.slots) if (s.container != menu.box) slotFrame(g, x + s.x, y + s.y, 0xff6a6074);
      int max = Runes.sockets(menu.gear());
      var list = Runes.runes(menu.gear());
      hover = -1;
      for (int i = 0; i < 3; i++) {
        int ry = y + 50 + i * 18;
        g.fill(x + 8, ry - 2, x + 170, ry + 16, 0xff130d19);
        if (i >= max) {
          g.text(font, Component.literal(T.s("No socket")), x + 14, ry + 3, 0xff5a5066, false);
          continue;
        }
        g.fill(x + 10, ry, x + 24, ry + 14, i < list.size() ? Runes.tint(list.get(i)) : 0xff2a2030);
        var text = i < list.size() ? Runes.fullName(list.get(i)) : Component.literal(T.s("Empty socket")).withColor(0x7a708a);
        g.text(font, fit(font, text, 84), x + 28, ry + 3, 0xffffffff, false);
        if (i < list.size()) {
          buttonAt(g, mx, my, Forge.BTN_EXTRACT + i, T.s("Out"));
          buttonAt(g, mx, my, Forge.BTN_REPLACE + i, T.s("Swap"));
        }
      }
      buttonAt(g, mx, my, Forge.BTN_SOCKET, T.s("Set rune"));
      buttonAt(g, mx, my, Forge.BTN_MERGE, T.s("Merge three"));
      g.fill(x + 8, y + 126, x + 168, y + 142, 0xff0b0710);
      var plan = hover >= 0 ? menu.plan(hover) : null;
      if (plan != null) {
        int line = y + 128;
        for (var seq : font.split(plan.text(), 156)) {
          if (line > y + 134) break;
          g.text(font, seq, x + 12, line, plan.ok() ? INK : DIM, false);
          line += 9;
        }
        if (plan.ok() && !plan.cost().getString().isEmpty()) g.text(font, plan.cost(), x + 12, y + 134, 0xffd9a441, false);
      } else {
        g.text(font, Component.literal(T.s("Hover a button to preview it.")), x + 12, y + 131, DIM, false);
      }
    }

    void label(GuiGraphicsExtractor g, int x, int y, String text) {
      g.pose().pushMatrix();
      g.pose().translate(x, y);
      g.pose().scale(.5f, .5f);
      g.text(font, Component.literal(text), 0, 0, DIM, false);
      g.pose().popMatrix();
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
      UiKit.panel(g, pact(), 0, x, y, imageWidth, imageHeight);
      g.text(font, title, x + 10, y + 7, INK, false);
      for (Slot s : menu.slots) slotFrame(g, x + s.x, y + s.y, s.container == menu.box ? ACCENT[pact()] : 0xff6a6074);
      var offers = menu.offers();
      int pages = Math.max(1, (offers.size() + Forge.AnvilMenu.PER_PAGE - 1) / Forge.AnvilMenu.PER_PAGE);
      int page = Math.min(menu.page.get(), pages - 1);
      button(g, font, x + 112, y + 22, 18, 16, "<", in(mx, my, x + 112, y + 22, 18, 16), pages > 1);
      button(g, font, x + 148, y + 22, 18, 16, ">", in(mx, my, x + 148, y + 22, 18, 16), pages > 1);
      g.centeredText(font, Component.literal((page + 1) + "/" + pages), x + 139, y + 26, DIM);
      label(g, x + 12, y + 40, T.s("Item"));
      label(g, x + 36, y + 40, T.s("Vials"));
      label(g, x + 60, y + 40, T.s("Ichor"));
      hover = -1;
      if (menu.box.getItem(0).isEmpty()) {
        g.text(font, Component.literal(T.s("Set an item on the anvil.")), x + 12, y + 56, DIM, false);
      } else if (offers.isEmpty()) {
        g.text(font, Component.literal(T.s("Nothing more can be written on this item.")), x + 12, y + 56, DIM, false);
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
        g.fill(x + 8, ry, x + 168, ry + ROW - 2, over ? 0xff2d2038 : 0xff130d19);
        g.fill(x + 8, ry, x + 10, ry + ROW - 2, school == 0 ? 0xffa8a0b0 : Enchants.SCHOOL_COLOR[school] | 0xff000000);
        var name = Component.empty().append(o.holder().value().description()).append(" " + roman(o.level()));
        g.text(font, fit(font, name, 92), x + 14, ry + 2, why == null ? 0xffffffff : 0xff7a708a, false);
        g.text(font, Component.literal(o.vials() + "v " + o.ichor() + "i"), x + 108, ry + 2, why == null ? 0xffd9a441 : 0xff6a6074, false);
        g.text(font, Component.literal("L" + o.bloodLevel()), x + 144, ry + 2, why == null ? GOOD : BAD, false);
      }
    }

    static String roman(int n) {
      return new String[] {"", "I", "II", "III", "IV", "V"}[Math.min(n, 5)];
    }

    void label(GuiGraphicsExtractor g, int x, int y, String text) {
      g.pose().pushMatrix();
      g.pose().translate(x, y);
      g.pose().scale(.5f, .5f);
      g.text(font, Component.literal(text), 0, 0, DIM, false);
      g.pose().popMatrix();
    }

    @Override
    protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
      super.extractTooltip(g, mx, my);
      var offers = menu.offers();
      int pages = Math.max(1, (offers.size() + Forge.AnvilMenu.PER_PAGE - 1) / Forge.AnvilMenu.PER_PAGE);
      int index = Math.min(menu.page.get(), pages - 1) * Forge.AnvilMenu.PER_PAGE + hover;
      if (hover < 0 || index >= offers.size()) return;
      var o = offers.get(index);
      var key = o.holder().unwrapKey().map(k -> k.identifier().getPath()).orElse("");
      var lines = new ArrayList<Component>();
      lines.add(Component.empty().append(o.holder().value().description()).append(" " + roman(o.level())));
      lines.add(Component.translatable("enchantment.noctis." + key + ".desc").withColor(0xa8a0b0));
      lines.add(T.tr("Costs %s Blood Vials and %s Ichor.", o.vials(), o.ichor()).withColor(0xd9a441));
      var why = menu.refusal(o);
      lines.add(why == null ? T.tr("Click to write it.").withColor(0x9cdeb2) : why);
      g.setTooltipForNextFrame(font, lines, java.util.Optional.empty(), mx, my);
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
      UiKit.panel(g, pact(), 0, x, y, imageWidth, imageHeight);
      g.text(font, Component.literal(T.s("Accessories")), x + 10, y + 7, INK, false);
      for (int i = 0; i < 9; i++) {
        int sx = x + Accessories.slotX(i), sy = y + Accessories.slotY(i);
        slotFrame(g, sx, sy, ACCENT[pact()]);
        int cat = Accessories.SLOT_CAT[Accessories.GRID[i]];
        g.pose().pushMatrix();
        g.pose().translate(sx - 2, sy - 9);
        g.pose().scale(.5f, .5f);
        g.text(font, Component.literal(T.s(Accessories.CAT_NAME[cat])), 0, 0, DIM, false);
        g.pose().popMatrix();
      }
      for (Slot s : menu.slots) if (s.container != menu.acc) slotFrame(g, x + s.x, y + s.y, 0xff6a6074);
      // sets
      var worn = new ArrayList<String>();
      for (int i = 0; i < 9; i++) {
        var p = Accessories.of(menu.acc.getItem(i));
        if (p != null) worn.add(p.id());
      }
      g.text(font, Component.literal(T.s("Sets")), x + 98, y + 20, INK, false);
      for (int k = 0; k < Accessories.SETS.size(); k++) {
        var fam = Accessories.SETS.get(k);
        int n = Accessories.setCount(fam, worn), ty = y + 32 + k * 14;
        int color = n >= 4 ? 0xff9cdeb2 : n >= 2 ? 0xffd9a441 : 0xff7a708a;
        boolean over = in(mx, my, x + 96, ty - 2, 74, 13);
        if (over) g.fill(x + 96, ty - 2, x + 170, ty + 11, 0xff2d2038);
        g.text(font, fit(font, Component.literal(T.s(fam.name())), 56), x + 98, ty, color, false);
        g.text(font, Component.literal(n + "/" + fam.members().size()), x + 154, ty, color, false);
      }
      g.text(font, Component.literal(worn.size() + "/9"), x + 154, y + 20, DIM, false);
      var energy = GearEnergy.accessorySummary(worn);
      if (energy != null) {
        int line = y + 97;
        for (var seq : font.split(energy, 156)) {
          if (line > y + 109) break;
          g.text(font, seq, x + 10, line, 0xffc79bff, false);
          line += 9;
        }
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
        if (!in(mx, my, leftPos + 96, topPos + 30 + k * 14, 74, 13)) continue;
        var fam = Accessories.SETS.get(k);
        int n = Accessories.setCount(fam, worn);
        var lines = new ArrayList<Component>();
        lines.add(Component.literal(T.s(fam.name())).withColor(0xe8dcef));
        for (var m : fam.members()) {
          var item = Foundry.item(m).getDefaultInstance();
          lines.add(Component.literal((worn.contains(m) ? "+ " : "- ") + item.getHoverName().getString()).withColor(worn.contains(m) ? 0x9cdeb2 : 0x7a708a));
        }
        lines.add(Component.literal("2: " + T.s(fam.twoText())).withColor(n >= 2 ? 0xd9a441 : 0x7a708a));
        lines.add(Component.literal("4: " + T.s(fam.fourText())).withColor(n >= 4 ? 0xd9a441 : 0x7a708a));
        g.setTooltipForNextFrame(font, lines, java.util.Optional.empty(), mx, my);
      }
    }
  }
}
