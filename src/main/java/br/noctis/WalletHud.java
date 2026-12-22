package br.noctis;

import java.util.ArrayList;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ContainerScreenEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * The wallet, read only, under the inventory (docs/TRADE.md). It hangs below the window, at its right edge: the recipe book is to the
 * left, potion effects and JEI to the right and the pact buttons above. The sum is the server's ({@link TradeNet.Wallet}).
 */
final class WalletHud {
  private WalletHud() {}

  private static final int[] RIM = {0xff3a1018, 0xff5c3d10, 0xff3c4050};
  private static final int[] BODY = {0xffb8344a, 0xffc48c2e, 0xff949cb0};
  private static final int[] LIGHT = {0xffe0607a, 0xfff6d272, 0xffdce4f4};
  private static final int[] TEXT = {0xffef8d9d, 0xffe8bc52, 0xffd4dcec};
  private static long pennies;

  static void receive(TradeNet.Wallet w) {
    pennies = w.pennies();
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener((ContainerScreenEvent.Render.Foreground e) -> draw(e));
    NeoForge.EVENT_BUS.addListener((ClientPlayerNetworkEvent.LoggingOut e) -> pennies = 0);
  }

  /** Regals, crowns and pennies; only the parts that are not zero, and always at least the pennies. */
  private static long[] parts() {
    return new long[] {pennies / 10_000, pennies / 100 % 100, pennies % 100};
  }

  private static void draw(ContainerScreenEvent.Render.Foreground e) {
    var screen = e.getContainerScreen();
    boolean creative = screen instanceof CreativeModeInventoryScreen c && c.isInventoryOpen();
    if (!creative && !(screen instanceof InventoryScreen) || !AtlasConfig.SPEC.isLoaded() || !AtlasConfig.WALLET.get()) return;
    var font = Minecraft.getInstance().font;
    var g = e.getGuiGraphics();
    long[] parts = parts();
    int width = 0;
    for (int i = 0; i < 3; i++) if (parts[i] > 0 || i == 2 && width == 0) width += 9 + font.width(Long.toString(parts[i])) + 4;
    width += 4;
    // the creative window has a row of tabs under it
    int x = screen.getImageWidth() - width, y = screen.getImageHeight() + (creative ? 31 : 2);
    g.fill(x, y, x + width, y + 13, 0xe0181216);
    g.fill(x + 1, y + 13, x + width - 1, y + 14, 0x80000000);
    int at = x + 4;
    boolean any = false;
    for (int i = 0; i < 3; i++) {
      if (parts[i] == 0 && !(i == 2 && !any)) continue;
      any = true;
      coin(g, at, y + 3, i);
      var n = Long.toString(parts[i]);
      g.text(font, n, at + 9, y + 3, TEXT[i], false);
      at += 9 + font.width(n) + 4;
    }
    int mx = e.getMouseX(), my = e.getMouseY(), rx = mx - screen.getGuiLeft(), ry = my - screen.getGuiTop();
    if (rx >= x && rx < x + width && ry >= y && ry < y + 13) {
      var lines = new ArrayList<Component>();
      lines.add(T.tr("§6Wallet"));
      lines.add(Coins.words(pennies));
      lines.add(T.tr("§8%s pennies in all", pennies));
      g.setComponentTooltipForNextFrame(font, lines, mx, my);
    }
  }

  private static void coin(GuiGraphicsExtractor g, int x, int y, int kind) {
    g.fill(x + 2, y, x + 5, y + 7, RIM[kind]);
    g.fill(x + 1, y + 1, x + 6, y + 6, RIM[kind]);
    g.fill(x, y + 2, x + 7, y + 5, RIM[kind]);
    g.fill(x + 2, y + 1, x + 5, y + 6, BODY[kind]);
    g.fill(x + 1, y + 2, x + 6, y + 5, BODY[kind]);
    g.fill(x + 2, y + 1, x + 4, y + 2, LIGHT[kind]);
    g.fill(x + 1, y + 2, x + 2, y + 4, LIGHT[kind]);
  }
}
