package br.noctis;

import br.noctis.TradeNet.Act;
import br.noctis.TradeNet.Line;
import br.noctis.TradeNet.Row;
import br.noctis.TradeNet.Tab;
import br.noctis.TradeNet.View;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import org.lwjgl.glfw.GLFW;

/**
 * The counter of a shop (docs/TRADE.md). It draws what the server sent in a {@link View} and asks for deals; it decides nothing and holds
 * no price of its own. Four modes (buy, sell, orders, repair), a grid of wares, a basket with the wallet before and after, and a card for
 * whatever is under the mouse. Laid out to fit 320 x 240, the smallest GUI Minecraft allows, and to grow from there.
 */
final class ShopScreen extends Screen {
  private static final String[] MODES = {"buy", "sell", "order", "repair"};
  private static final int CELL_W = 36, CELL_H = 32, CARD_W = 172;
  private static final int GOLD = 0xffe8bc52, SILVER = 0xffd4dcec;
  /** Which value groups each category button keeps; the first keeps everything. */
  private static final String[] CATEGORY = {"", "|gear|ammo|", "|supplies|brews|food|herbs|seeds|", "|metals|gems|spoils|hides|misc|",
      "|runes|charms|relics|deco|lesson|"};
  private static final String[] CATEGORY_NAME = {T.n("Everything"), T.n("Arms and armor"), T.n("Provisions"), T.n("Materials"), T.n("Arcana and curios")};
  private static final String[] CATEGORY_ICON = {null, "noctis:initiate_dawn_blade", "noctis:bandage", "noctis:moonsteel", "noctis:rune_fortune"};

  View view;
  private String mode = "buy", buySource = "buy", sellSource = "sell";
  private int category, scroll, basketScroll, selected = -1;
  /** tab|key to lots, in the order they were put in. */
  private final LinkedHashMap<String, Integer> basket = new LinkedHashMap<>();
  private EditBox search;
  private String query = "";
  private boolean sent;
  private long confirmUntil, coinsFrom = -1, walletFrom;
  private boolean coinsIn;
  /** The little till under the wallet: coins out and in. */
  private boolean till;
  // layout
  private int x0, y0, w, h, colW, colX, gridX, gridY, gridW, gridH, cols;
  private final List<int[]> hits = new ArrayList<>();
  private final List<Runnable> actions = new ArrayList<>();

  ShopScreen(View view) {
    super(Component.literal(""));
    this.view = view;
  }

  static void receive(View v) {
    var mc = Minecraft.getInstance();
    if (!v.open()) {
      if (mc.screen instanceof ShopScreen) mc.setScreen(null);
    } else if (mc.screen instanceof ShopScreen open) open.show(v);
    else mc.setScreen(new ShopScreen(v));
  }

  private void show(View next) {
    if (next.wallet() != view.wallet()) {
      walletFrom = view.wallet();
      coinsIn = next.wallet() > view.wallet();
      coinsFrom = System.currentTimeMillis();
      sound(SoundEvents.AMETHYST_BLOCK_CHIME, coinsIn ? 1.7f : 1.3f);
      if (sent) basket.clear();
    }
    sent = false;
    view = next;
    // rows that are gone, or hold less than was in the basket
    for (var key : new ArrayList<>(basket.keySet())) {
      var row = row(key);
      if (row == null || row.locked()) basket.remove(key);
      else basket.put(key, Math.min(basket.get(key), lots(row)));
    }
    if (tab(source()) == null) {
      buySource = "buy";
      if (tab(source()) == null) mode = "buy";
    }
  }

  private static void sound(net.minecraft.sounds.SoundEvent s, float pitch) {
    Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(s, pitch, .7f));
  }

  private Skin skin() {
    return Skin.of(view.pact());
  }

  // ------------------------------------------------------------------ the model

  private String source() {
    return mode.equals("buy") ? buySource : mode.equals("sell") ? sellSource : mode;
  }

  private Tab tab(String id) {
    for (var t : view.tabs()) if (t.id().equals(id)) return t;
    return null;
  }

  private Row row(String basketKey) {
    int bar = basketKey.indexOf('|');
    var t = tab(basketKey.substring(0, bar));
    if (t == null) return null;
    for (var r : t.rows()) if (r.key().equals(basketKey.substring(bar + 1))) return r;
    return null;
  }

  /** The most lots of a row that can be asked for. */
  private static int lots(Row r) {
    return Math.max(1, Math.min(r.have(), 256));
  }

  private static int price(Row r, int qty) {
    var t = r.totals();
    return t.isEmpty() ? 0 : t.get(Math.clamp(qty, 1, t.size()) - 1);
  }

  private boolean gain() {
    return mode.equals("sell") && !sellSource.equals("back");
  }

  private long total() {
    long sum = 0;
    for (var e : basket.entrySet()) {
      var r = row(e.getKey());
      if (r != null) sum += price(r, e.getValue());
    }
    return sum;
  }

  private List<Row> shown() {
    var t = tab(source());
    var out = new ArrayList<Row>();
    if (t == null) return out;
    String q = query.toLowerCase(Locale.ROOT);
    for (var r : t.rows()) {
      if (grid() && category > 0 && !CATEGORY[category].contains("|" + r.group() + "|")) continue;
      if (!q.isEmpty() && !r.name().getString().toLowerCase(Locale.ROOT).contains(q)) continue;
      out.add(r);
    }
    return out;
  }

  /** The grid with a basket, or a list of one-off services (orders, repairs). */
  private boolean grid() {
    return mode.equals("buy") || mode.equals("sell");
  }

  /** Buying back is done at once, one row at a time; the rest goes through the basket. */
  private boolean basketed() {
    return mode.equals("buy") || mode.equals("sell") && !sellSource.equals("back");
  }

  private void add(Row r, int n) {
    String source = source();
    if (r.locked()) {
      sound(SoundEvents.CHEST_LOCKED, 1.2f);
      return;
    }
    if (!basketed()) {
      deal(List.of(new Line(source, r.key(), 1)));
      return;
    }
    // a basket is either bought or sold: changing sides empties it
    basket.keySet().removeIf(k -> gain() != k.startsWith("sell|") && gain() != k.startsWith("fence|"));
    String key = source + "|" + r.key();
    int have = basket.getOrDefault(key, 0);
    if (!basket.containsKey(key) && basket.size() >= Act.LINES) return;
    int want = Math.clamp((long) have + n, 0, lots(r));
    // a new line of the basket is scrolled into view
    if (!basket.containsKey(key) && want > 0) basketScroll = Integer.MAX_VALUE;
    if (!gain() && n > 1) while (want > have + 1 && total() - (have == 0 ? 0 : price(r, have)) + price(r, want) > view.wallet()) want--;
    if (want <= 0) basket.remove(key);
    else basket.put(key, want);
    confirmUntil = 0;
    if (want != have) sound(SoundEvents.UI_BUTTON_CLICK.value(), want > have ? 1.4f : 1f);
  }

  private void deal(List<Line> lines) {
    sent = true;
    ClientPacketDistributor.sendToServer(new Act("deal", lines));
  }

  /** Buying something dear is asked twice. */
  private boolean dear(long total) {
    return !gain() && total >= 500 && (total * 2 > view.wallet() || total >= 2000);
  }

  private void checkout() {
    if (basket.isEmpty()) return;
    long total = total();
    if (!gain() && total > view.wallet()) {
      sound(SoundEvents.CHEST_LOCKED, 1f);
      return;
    }
    if (dear(total) && System.currentTimeMillis() > confirmUntil) {
      confirmUntil = System.currentTimeMillis() + 3000;
      sound(SoundEvents.UI_BUTTON_CLICK.value(), .8f);
      return;
    }
    confirmUntil = 0;
    var lines = new ArrayList<Line>();
    for (var e : basket.entrySet()) {
      int bar = e.getKey().indexOf('|');
      lines.add(new Line(e.getKey().substring(0, bar), e.getKey().substring(bar + 1), e.getValue()));
    }
    deal(lines);
  }

  private void switchMode(String next) {
    if (next.equals(mode) || tab(next.equals("buy") ? buySource : next.equals("sell") ? sellSource : next) == null) return;
    mode = next;
    basket.clear();
    scroll = basketScroll = 0;
    selected = -1;
    sound(SoundEvents.BOOK_PAGE_TURN, 1.2f);
  }

  private List<String> sources() {
    var out = new ArrayList<String>();
    for (String id : mode.equals("buy") ? new String[] {"buy", "black"} : mode.equals("sell") ? new String[] {"sell", "fence", "back"} : new String[0])
      if (tab(id) != null) out.add(id);
    return out;
  }

  private void nextSource() {
    var list = sources();
    if (list.size() < 2) return;
    String next = list.get((list.indexOf(source()) + 1) % list.size());
    if (mode.equals("buy")) buySource = next;
    else sellSource = next;
    basket.clear();
    scroll = 0;
    selected = -1;
    sound(SoundEvents.BOOK_PAGE_TURN, 1f);
  }

  private String sourceName(String id) {
    return switch (id) {
      case "buy", "sell" -> TC.s("Counter");
      case "black" -> TC.s("Back room");
      case "fence" -> TC.s("Fence");
      default -> TC.s("Buy back");
    };
  }

  // ------------------------------------------------------------------ layout and input

  @Override
  protected void init() {
    w = Math.min(width - 8, 408);
    h = Math.min(height - 8, 268);
    x0 = (width - w) / 2;
    y0 = (height - h) / 2;
    colW = w >= 380 ? 126 : 100;
    colX = x0 + w - 10 - colW;
    gridX = x0 + 10;
    gridY = y0 + 89;
    gridW = w - 20 - 6 - colW;
    gridH = y0 + h - 10 - gridY;
    cols = Math.max(1, (gridW - 4) / CELL_W);
    String old = search == null ? "" : search.getValue();
    int sw = Math.min(96, Math.max(60, w / 4));
    search = new EditBox(font, x0 + w - 10 - sw + 4, y0 + 58, sw - 8, 10, Component.literal(TC.s("Search")));
    search.setBordered(false);
    search.setMaxLength(32);
    search.setHint(Component.literal(TC.s("Search")).withStyle(EditBox.SEARCH_HINT_STYLE));
    search.setValue(old);
    search.setResponder(s -> {
      query = s.trim();
      scroll = 0;
    });
    addWidget(search);
  }

  @Override
  public boolean isPauseScreen() {
    return false;
  }

  @Override
  public void removed() {
    super.removed();
    if (view.open() && Minecraft.getInstance().getConnection() != null) ClientPacketDistributor.sendToServer(new Act("close", List.of()));
  }

  private void hit(int x, int y, int bw, int bh, Runnable run) {
    hits.add(new int[] {x, y, bw, bh});
    actions.add(run);
  }

  private int mods;

  @Override
  public boolean mouseClicked(MouseButtonEvent e, boolean twice) {
    if (super.mouseClicked(e, twice)) return true;
    search.setFocused(false);
    setFocused(null);
    mods = (e.hasShiftDown() ? 1 : 0) | (e.hasControlDown() ? 2 : 0) | (e.button() == 1 ? 4 : 0);
    for (int i = hits.size() - 1; i >= 0; i--) {
      var r = hits.get(i);
      if (UiKit.inside(e.x(), e.y(), r[0], r[1], r[2], r[3])) {
        actions.get(i).run();
        return true;
      }
    }
    return false;
  }

  @Override
  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    int step = sy > 0 ? -1 : 1;
    if (x >= colX && grid()) basketScroll = Math.max(0, basketScroll + step);
    else scroll = Math.max(0, scroll + step);
    return true;
  }

  private void click(Row r) {
    if ((mods & 4) != 0) {
      add(r, (mods & 1) != 0 ? -1000 : -1);
      return;
    }
    add(r, (mods & 1) != 0 ? 1000 : (mods & 2) != 0 ? 5 : 1);
  }

  @Override
  public boolean keyPressed(KeyEvent e) {
    if (search.isFocused()) {
      if (e.isEscape() || e.isConfirmation()) {
        search.setFocused(false);
        setFocused(null);
        return true;
      }
      return super.keyPressed(e);
    }
    if (till && e.isEscape()) {
      till = false;
      return true;
    }
    if (e.key() == GLFW.GLFW_KEY_W) {
      till = !till;
      return true;
    }
    if (e.isEscape() || minecraft.options.keyInventory.matches(e)) {
      onClose();
      return true;
    }
    int key = e.key();
    if (key >= GLFW.GLFW_KEY_1 && key <= GLFW.GLFW_KEY_4) {
      switchMode(MODES[key - GLFW.GLFW_KEY_1]);
      return true;
    }
    if (key == GLFW.GLFW_KEY_TAB) {
      nextSource();
      return true;
    }
    if (key == GLFW.GLFW_KEY_SLASH || key == GLFW.GLFW_KEY_F && e.hasControlDown()) {
      search.setFocused(true);
      setFocused(search);
      return true;
    }
    var rows = shown();
    int across = grid() ? cols : 1;
    int step = e.isLeft() ? -1 : e.isRight() ? 1 : e.isUp() ? -across : e.isDown() ? across : 0;
    if (step != 0 && !rows.isEmpty()) {
      selected = selected < 0 ? 0 : Math.clamp(selected + step, 0, rows.size() - 1);
      int line = selected / across, visible = visibleLines();
      scroll = Math.clamp(scroll, Math.max(0, line - visible + 1), line);
      return true;
    }
    if (key == GLFW.GLFW_KEY_SPACE) {
      checkout();
      return true;
    }
    if (selected >= 0 && selected < rows.size()) {
      if (key == GLFW.GLFW_KEY_ENTER || key == GLFW.GLFW_KEY_KP_ENTER) {
        add(rows.get(selected), e.hasShiftDown() ? 1000 : e.hasControlDown() ? 5 : 1);
        return true;
      }
      if (key == GLFW.GLFW_KEY_BACKSPACE || key == GLFW.GLFW_KEY_DELETE) {
        if (basketed()) add(rows.get(selected), e.hasShiftDown() ? -1000 : -1);
        return true;
      }
    }
    return super.keyPressed(e);
  }

  private int visibleLines() {
    return Math.max(1, grid() ? (gridH - 2) / CELL_H : (gridH - 4) / 24);
  }

  // ------------------------------------------------------------------ drawing

  @Override
  public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float delta) {
    UiKit.shade(g, width, height);
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    hits.clear();
    actions.clear();
    var s = skin();
    UiKit.window(g, s, x0, y0, w, h);
    header(g, s);
    Row hover = modes(g, s, mx, my);
    if (grid()) {
      filters(g, s, mx, my);
      hover = grid(g, s, mx, my);
      var fromBasket = basket(g, s, mx, my);
      if (hover == null) hover = fromBasket;
    } else hover = list(g, s, mx, my);
    super.extractRenderState(g, mx, my, delta);
    coins(g);
    if (!view.status().getString().isEmpty()) status(g, s);
    int ww = twoWidth(shownWallet()), wx = x0 + w - 10 - ww;
    boolean overWallet = UiKit.inside(mx, my, wx - 3, y0 + 8, ww + 6, 13);
    if (overWallet && !till) g.fill(wx - 3, y0 + 20, x0 + w - 7, y0 + 21, s.accent());
    hit(wx - 3, y0 + 8, ww + 6, 13, () -> {
      till = !till;
      sound(SoundEvents.UI_BUTTON_CLICK.value(), 1.2f);
    });
    if (till) till(g, s, mx, my);
    else if (overWallet) UiKit.tooltip(g, font, s, TC.s("Take coins out or pay them in (W)"), mx, my);
    else if (hover != null) card(g, s, hover, mx, my);
  }

  private void header(GuiGraphicsExtractor g, Skin s) {
    int px = x0 + 10, py = y0 + 10, pw = 38, ph = 43;
    UiKit.well(g, s, px, py, pw, ph);
    var level = Minecraft.getInstance().level;
    if (level != null && view.entity() >= 0 && level.getEntity(view.entity()) instanceof LivingEntity e && e.isAlive()) {
      // head and shoulders: the box cuts the body off below the chest
      InventoryScreen.renderEntityInInventoryFollowsAngle(g, px + 2, py + 2, px + pw - 2, py + ph - 2, 36, .52f, -.3f, -.05f, e);
    }
    int tx = px + pw + 6, right = x0 + w - 10;
    int wallet = twoWidth(shownWallet());
    g.text(font, UiKit.fit(font, view.title().getString(), right - wallet - 8 - tx), tx, py + 1, s.bright(), false);
    two(g, right, py + 1, shownWallet(), 0);
    g.text(font, UiKit.fit(font, view.house().getString(), right - tx), tx, py + 12, s.accent(), false);
    var lines = font.split(view.greeting(), right - tx);
    for (int i = 0; i < Math.min(2, lines.size()); i++) g.text(font, lines.get(i), tx, py + 24 + i * 10, s.muted(), false);
  }

  private void till(GuiGraphicsExtractor g, Skin s, int mx, int my) {
    String[] labels = {TC.s("Take 1 crown"), TC.s("Take 10 crowns"), TC.s("Pay in my coins")};
    int bw = 0;
    for (var l : labels) bw = Math.max(bw, font.width(l) + 16);
    int bx = x0 + w - 12 - bw, by = y0 + 25;
    g.nextStratum();
    UiKit.part(g, s, UiKit.Part.TOOLTIP, bx - 5, by - 5, bw + 10, labels.length * 18 + 8);
    hit(bx - 5, by - 5, bw + 10, labels.length * 18 + 8, () -> {});
    for (int i = 0; i < labels.length; i++) {
      int amount = i == 0 ? 100 : i == 1 ? 1000 : 0, y = by + i * 18;
      boolean can = amount <= view.wallet();
      UiKit.button(g, font, s, labels[i], bx, y, bw, 16, mx, my, can);
      if (can) hit(bx, y, bw, 16, () -> {
        sent = false;
        ClientPacketDistributor.sendToServer(new Act(amount == 0 ? "deposit" : "withdraw", amount == 0 ? List.of() : List.of(new Line("buy", "", amount))));
      });
    }
  }

  /** The wallet as shown: after a deal it counts towards the new sum. */
  private long shownWallet() {
    if (coinsFrom < 0) return view.wallet();
    double f = Math.min(1, (System.currentTimeMillis() - coinsFrom) / 600.0);
    return Math.round(walletFrom + (view.wallet() - walletFrom) * f);
  }

  private Row modes(GuiGraphicsExtractor g, Skin s, int mx, int my) {
    int x = x0 + 10, y = y0 + 55;
    String[] names = {TC.s("Buy"), TC.s("Sell"), TC.s("Orders"), TC.s("Repair")};
    int sw = search.getWidth() + 8, room = w - 26 - sw;
    int want = 0;
    for (int i = 0; i < MODES.length; i++) if (i < 3 || tab("repair") != null) want += font.width(names[i]) + 13;
    // long words give up their padding before they are cut
    int pad = want > room ? 6 : 12;
    for (int i = 0; i < MODES.length; i++) {
      if (i == 3 && tab("repair") == null) continue;
      int tw = font.width(names[i]) + pad;
      boolean on = mode.equals(MODES[i]), over = UiKit.inside(mx, my, x, y, tw, UiKit.TAB_H);
      UiKit.tab(g, font, s, names[i], x, y, tw, on, over);
      // selling is told apart from buying by more than a word
      if (on && i == 1) g.fill(x + 1, y, x + tw - 1, y + 1, Skin.GOOD);
      String id = MODES[i];
      hit(x, y, tw, UiKit.TAB_H, () -> switchMode(id));
      x += tw + 1;
    }
    int sx = x0 + w - 10 - sw;
    UiKit.searchBox(g, s, sx, y0 + 54, sw, 16, search.isFocused());
    search.extractRenderState(g, mx, my, 0);
    return null;
  }

  private void filters(GuiGraphicsExtractor g, Skin s, int mx, int my) {
    int y = y0 + 72;
    for (int i = 0; i < CATEGORY.length; i++) {
      int x = gridX + i * 18;
      boolean on = category == i, over = UiKit.inside(mx, my, x, y, 17, 16);
      if (on || over) g.fill(x, y, x + 17, y + 16, Skin.alpha(s.metalLight(), on ? 0x2a : 0x14));
      if (on) g.fill(x, y + 15, x + 17, y + 16, s.accent());
      if (CATEGORY_ICON[i] == null) {
        for (int dx = 4; dx <= 9; dx += 5) for (int dy = 3; dy <= 8; dy += 5) g.fill(x + dx, y + dy, x + dx + 4, y + dy + 4, on || over ? s.bright() : s.muted());
      } else icon(g, new ItemStack(Market.item(CATEGORY_ICON[i])), x + 2, y + 1, 13);
      int c = i;
      hit(x, y, 17, 16, () -> {
        category = c;
        scroll = 0;
        selected = -1;
      });
      if (over) UiKit.tooltip(g, font, s, TC.s(CATEGORY_NAME[i]), mx, my);
    }
    var list = sources();
    if (list.size() < 2) return;
    int left = gridX + CATEGORY.length * 18 + 3, right = gridX + gridW;
    String label = sourceName(source()) + " >";
    int bw = Math.min(right - left, font.width(label) + 10);
    UiKit.button(g, font, s, label, right - bw, y + 1, bw, 14, mx, my, true);
    hit(right - bw, y + 1, bw, 14, this::nextSource);
  }

  private static void icon(GuiGraphicsExtractor g, ItemStack stack, int x, int y, int size) {
    g.pose().pushMatrix();
    g.pose().translate(x, y);
    g.pose().scale(size / 16f, size / 16f);
    g.item(stack, 0, 0);
    g.pose().popMatrix();
  }

  private Row grid(GuiGraphicsExtractor g, Skin s, int mx, int my) {
    UiKit.well(g, s, gridX, gridY, gridW, gridH);
    var rows = shown();
    var t = tab(source());
    if (rows.isEmpty()) {
      var text = !query.isEmpty() ? TC.s("Nothing by that name.") : t == null ? "" : category > 0 && !t.rows().isEmpty() ? TC.s("Nothing of that kind here.") : t.empty().getString();
      int ty = gridY + 14;
      for (var line : font.split(Component.literal(text), gridW - 16)) {
        g.text(font, line, gridX + (gridW - font.width(line)) / 2, ty, s.muted(), false);
        ty += 10;
      }
      return null;
    }
    int lines = (rows.size() + cols - 1) / cols, visible = visibleLines();
    scroll = Math.clamp(scroll, 0, Math.max(0, lines - visible));
    int left = gridX + (gridW - cols * CELL_W) / 2;
    Row hover = null;
    for (int i = scroll * cols; i < Math.min(rows.size(), (scroll + visible) * cols); i++) {
      var r = rows.get(i);
      int x = left + (i % cols) * CELL_W, y = gridY + 2 + (i / cols - scroll) * CELL_H;
      boolean over = UiKit.inside(mx, my, x, y, CELL_W, CELL_H);
      int qty = basket.getOrDefault(source() + "|" + r.key(), 0);
      boolean out = r.have() <= 0 || r.locked() && r.max() > 0 && r.have() == 0, locked = r.locked() && !out;
      if (qty > 0) {
        g.fill(x + 1, y, x + CELL_W - 1, y + CELL_H - 1, Skin.alpha(s.metalLight(), 0x2e));
        g.fill(x + 1, y + CELL_H - 2, x + CELL_W - 1, y + CELL_H - 1, s.accent());
      }
      if (over || i == selected) g.fill(x + 1, y, x + CELL_W - 1, y + CELL_H - 1, Skin.alpha(s.bright(), 0x1c));
      int ix = x + (CELL_W - 16) / 2;
      g.item(r.icon(), ix, y + 3);
      if (r.icon().isDamaged()) g.itemDecorations(font, r.icon().copyWithCount(1), ix, y + 3);
      if (out || locked) {
        // a veil over what cannot be had now
        g.nextStratum();
        g.fill(ix, y + 3, ix + 16, y + 19, Skin.alpha(s.well(), 0xa8));
        if (locked) UiKit.lock(g, s, ix + 10, y + 9);
      }
      if (out) centred(g, TC.s("Empty"), x, y + 22, CELL_W, Skin.BAD);
      else {
        // selling shows what all of it would fetch: one of a cheap thing is worth less than a penny
        int shownPrice = price(r, mode.equals("sell") && !sellSource.equals("back") ? lots(r) : 1);
        money(g, x + (CELL_W - moneyWidth(shownPrice)) / 2, y + 22, shownPrice, locked || shownPrice == 0 ? s.faint() : 0);
      }
      int count = qty > 0 ? qty : mode.equals("sell") ? r.have() : r.bundle();
      if (count > 1 || qty > 0) {
        String n = Integer.toString(count);
        g.nextStratum();
        if (qty > 0) g.fill(x + CELL_W - 4 - font.width(n), y + 1, x + CELL_W - 1, y + 10, s.metalDark());
        g.text(font, n, x + CELL_W - 2 - font.width(n), y + 2, qty > 0 ? s.bright() : s.text(), true);
      }
      if (over) {
        hover = r;
        selected = -1;
      }
      int index = i;
      hit(x, y, CELL_W, CELL_H, () -> click(rows.get(index)));
    }
    if (hover == null && selected >= 0 && selected < rows.size()) hover = rows.get(selected);
    UiKit.scrollbar(g, s, gridX + gridW - 4, gridY + 2, gridH - 4, scroll * CELL_H, Math.max(0, lines - visible) * CELL_H, visible * CELL_H);
    return hover;
  }

  private void centred(GuiGraphicsExtractor g, String text, int x, int y, int bw, int color) {
    if (font.width(text) <= bw) g.text(font, text, x + (bw - font.width(text) + 1) / 2, y, color, false);
    else {
      float k = Math.max(.6f, bw / (float) font.width(text));
      g.pose().pushMatrix();
      g.pose().translate(x + bw / 2f, y + 4);
      g.pose().scale(k, k);
      g.text(font, text, -font.width(text) / 2, -4, color, false);
      g.pose().popMatrix();
    }
  }

  private Row basket(GuiGraphicsExtractor g, Skin s, int mx, int my) {
    boolean gain = gain();
    int x = colX, right = colX + colW, top = y0 + 74, bottom = y0 + h - 10;
    String title = !basketed() ? TC.s("Buy back") : gain ? TC.s("To sell") : TC.s("Basket");
    g.text(font, UiKit.fit(font, title, colW), x, top, gain ? Skin.GOOD : s.accent(), false);
    UiKit.rule(g, s, x, top + 11, colW);
    int footer = bottom - 63, listTop = top + 16, room = footer - listTop - 2;
    var keys = new ArrayList<>(basket.keySet());
    var names = new ArrayList<List<FormattedCharSequence>>();
    for (var key : keys) {
      var r = row(key);
      var split = r == null ? List.<FormattedCharSequence>of() : font.split(r.name(), colW - 19);
      names.add(split.subList(0, Math.min(2, split.size())));
    }
    // the first row from which the rest of the basket still fits
    int last = keys.size(), used = 0;
    while (last > 0 && used + lineHeight(names.get(last - 1)) <= room) used += lineHeight(names.get(--last));
    basketScroll = Math.clamp(basketScroll, 0, Math.min(last, Math.max(0, keys.size() - 1)));
    Row hover = null;
    if (keys.isEmpty()) {
      String help = basketed() ? TC.s("Click a ware to add it. Shift takes all you can, Ctrl five. Right click takes one out.")
          : TC.s("Click to take back what you sold, at the price you got.");
      int ty = listTop + 2;
      for (var line : font.split(Component.literal(help), colW)) {
        if (ty + 9 > footer - 2) break;
        g.text(font, line, x, ty, s.faint(), false);
        ty += 10;
      }
    }
    int y = listTop;
    for (int i = basketScroll; i < keys.size(); i++) {
      if (i > basketScroll && y + lineHeight(names.get(i)) > footer - 2) break;
      var key = keys.get(i);
      var r = row(key);
      if (r == null) continue;
      int qty = basket.get(key), tall = lineHeight(names.get(i)), under = y + tall - 11;
      boolean over = UiKit.inside(mx, my, x, y, colW, tall - 1);
      if (over) g.fill(x - 1, y - 1, right + 1, y + tall - 2, Skin.alpha(s.bright(), 0x14));
      g.item(r.icon(), x, y + 1);
      for (int l = 0; l < names.get(i).size(); l++) g.text(font, names.get(i).get(l), x + 19, y + l * 9, s.text(), false);
      // the stepper: - count +
      int bx = x + 19;
      step(g, s, bx, under, false, UiKit.inside(mx, my, bx, under, 9, 9));
      String n = Integer.toString(qty * r.bundle());
      g.text(font, n, bx + 12, under + 1, s.bright(), false);
      int plus = bx + 14 + font.width(n);
      step(g, s, plus, under, true, UiKit.inside(mx, my, plus, under, 9, 9));
      int cost = price(r, qty);
      money(g, right - moneyWidth(cost), under + 1, cost, 0);
      if (over) hover = r;
      // the last hit wins: the row first, then the two keys on it
      hit(x, y, colW, tall - 1, () -> {
        if ((mods & 4) != 0) basket.remove(key);
      });
      hit(bx, under, 9, 9, () -> add(r, (mods & 1) != 0 ? -1000 : (mods & 2) != 0 ? -5 : -1));
      hit(plus, under, 9, 9, () -> add(r, (mods & 1) != 0 ? 1000 : (mods & 2) != 0 ? 5 : 1));
      y += tall;
    }
    if (last > 0) UiKit.scrollbar(g, s, right + 2, listTop, room, basketScroll * 20, last * 20, (keys.size() - last) * 20);

    UiKit.rule(g, s, x, footer, colW);
    long total = total(), wallet = shownWallet(), after = gain ? wallet + total : wallet - total;
    line(g, x, right, footer + 4, gain ? TC.s("You get") : TC.s("You pay"), total, gain ? Skin.GOOD : s.bright(), s);
    line(g, x, right, footer + 15, TC.s("Wallet"), wallet, 0, s);
    line(g, x, right, footer + 26, TC.s("After"), Math.max(0, after), after < 0 ? Skin.BAD : gain ? Skin.GOOD : s.text(), s);
    int by = footer + 38;
    boolean can = !basket.isEmpty() && (gain || after >= 0);
    boolean confirm = System.currentTimeMillis() < confirmUntil;
    String label = !can && !basket.isEmpty() ? TC.s("Too little coin") : confirm ? TC.s("Confirm?") : gain ? TC.s("Sell") : TC.s("Buy");
    if (can) UiKit.primary(g, font, s, label, x, by, colW, 18, mx, my);
    else UiKit.button(g, font, s, label, x, by, colW, 18, mx, my, false);
    if (basketed()) hit(x, by, colW, 18, this::checkout);
    centred(g, TC.s("Space to confirm"), x, by + 20, colW, s.faint());
    return hover;
  }

  private static int lineHeight(List<FormattedCharSequence> name) {
    return name.size() > 1 ? 29 : 20;
  }

  private static void step(GuiGraphicsExtractor g, Skin s, int x, int y, boolean plus, boolean over) {
    g.fill(x, y, x + 9, y + 9, Skin.alpha(s.metalLight(), over ? 0x50 : 0x22));
    int c = over ? s.bright() : s.muted();
    g.fill(x + 2, y + 4, x + 7, y + 5, c);
    if (plus) g.fill(x + 4, y + 2, x + 5, y + 7, c);
  }

  private void line(GuiGraphicsExtractor g, int x, int right, int y, String label, long amount, int color, Skin s) {
    g.text(font, UiKit.fit(font, label, colW - twoWidth(amount) - 4), x, y, s.muted(), false);
    two(g, right, y, amount, color);
  }

  /** Orders and repairs: one thing a line, one button, done at once. */
  private Row list(GuiGraphicsExtractor g, Skin s, int mx, int my) {
    int x = gridX, y = y0 + 74, bw = w - 20, bh = y0 + h - 10 - y;
    UiKit.well(g, s, x, y, bw, bh);
    var rows = shown();
    var t = tab(source());
    if (rows.isEmpty()) {
      if (t != null) centred(g, query.isEmpty() ? t.empty().getString() : TC.s("Nothing by that name."), x + 8, y + 16, bw - 16, s.muted());
      return null;
    }
    int visible = Math.max(1, (bh - 4) / 24);
    scroll = Math.clamp(scroll, 0, Math.max(0, rows.size() - visible));
    String verb = mode.equals("order") ? TC.s("Deliver") : TC.s("Repair");
    int buttonW = Math.max(54, font.width(verb) + 14);
    Row hover = null;
    for (int i = scroll; i < Math.min(rows.size(), scroll + visible); i++) {
      var r = rows.get(i);
      int ry = y + 3 + (i - scroll) * 24;
      boolean over = UiKit.inside(mx, my, x + 2, ry, bw - 4, 23);
      UiKit.row(g, s, x + 3, ry, bw - 9, 22, i == selected, over);
      g.item(r.icon(), x + 8, ry + 3);
      int cost = price(r, 1);
      int bx = x + bw - 9 - buttonW, mw = moneyWidth(cost), textRoom = bx - mw - 10 - (x + 30);
      g.text(font, UiKit.fit(font, r.name().getString(), textRoom), x + 30, ry + 3, s.text(), false);
      String sub = r.locked() ? r.lock().getString() : r.note().getString();
      g.text(font, UiKit.fit(font, sub, textRoom), x + 30, ry + 13, r.locked() ? Skin.WARN : s.muted(), false);
      money(g, bx - 6 - mw, ry + 8, cost, 0);
      boolean can = !r.locked() && (mode.equals("order") || cost <= view.wallet());
      UiKit.button(g, font, s, verb, bx, ry + 3, buttonW, 16, mx, my, can);
      if (can) hit(bx, ry + 3, buttonW, 16, () -> deal(List.of(new Line(source(), r.key(), 1))));
      if (over && mx < bx) hover = r;
    }
    UiKit.scrollbar(g, s, x + bw - 4, y + 2, bh - 4, scroll * 24, Math.max(0, rows.size() - visible) * 24, visible * 24);
    return hover;
  }

  /** What the last deal did, on a plate over the foot of the wares, for a few seconds. */
  private Component said;
  private long saidAt;

  private void status(GuiGraphicsExtractor g, Skin s) {
    if (view.status() != said) {
      said = view.status();
      saidAt = System.currentTimeMillis();
    }
    if (System.currentTimeMillis() - saidAt > 3500) return;
    var rows = font.split(said, gridW - 14);
    int n = Math.min(2, rows.size()), ph = n * 10 + 7, py = y0 + h - 12 - ph;
    g.nextStratum();
    UiKit.hud(g, gridX + 3, py, gridW - 6, ph, s.accent(), 0xf2);
    for (int i = 0; i < n; i++) g.text(font, rows.get(i), gridX + 10, py + 4 + i * 10, s.bright(), false);
  }

  /** Coins that fly between the basket's button and the wallet after a deal. */
  private void coins(GuiGraphicsExtractor g) {
    if (coinsFrom < 0) return;
    long age = System.currentTimeMillis() - coinsFrom;
    if (age > 900) {
      coinsFrom = -1;
      return;
    }
    int ax = colX + colW / 2, ay = y0 + h - 24, bx = x0 + w - 24, by = y0 + 14;
    g.nextStratum();
    for (int i = 0; i < 6; i++) {
      double f = (age - i * 55) / 520.0;
      if (f < 0 || f > 1) continue;
      double e = coinsIn ? f : 1 - f, ease = e * e * (3 - 2 * e);
      int x = (int) (ax + (bx - ax) * ease + Math.sin(i * 2.3) * 22 * Math.sin(Math.PI * e));
      int y = (int) (ay + (by - ay) * ease - Math.sin(Math.PI * e) * (18 + i * 3));
      coin(g, x, y, i % 2 == 0);
    }
  }

  // ------------------------------------------------------------------ money

  /** A coin of seven pixels: the crown's gold or the penny's silver. */
  private static void coin(GuiGraphicsExtractor g, int x, int y, boolean gold) {
    int rim = gold ? 0xff5c3d10 : 0xff3c4050, body = gold ? 0xffc48c2e : 0xff949cb0, light = gold ? 0xfff6d272 : 0xffdce4f4;
    g.fill(x + 2, y, x + 5, y + 7, rim);
    g.fill(x + 1, y + 1, x + 6, y + 6, rim);
    g.fill(x, y + 2, x + 7, y + 5, rim);
    g.fill(x + 2, y + 1, x + 5, y + 6, body);
    g.fill(x + 1, y + 2, x + 6, y + 5, body);
    g.fill(x + 2, y + 1, x + 4, y + 2, light);
    g.fill(x + 1, y + 2, x + 2, y + 4, light);
  }

  /** One coin and a number: pennies below a crown, crowns with one decimal above. */
  private String shortSum(long p) {
    if (p < 100) return Long.toString(p);
    String point = TC.k("noctis.ui.trade_decimal", ".");
    long tenths = p / 10;
    return p >= 100_000 ? Long.toString(p / 100) : tenths / 10 + (tenths % 10 == 0 ? "" : point + tenths % 10);
  }

  private int moneyWidth(long p) {
    return 9 + font.width(shortSum(p));
  }

  private void money(GuiGraphicsExtractor g, int x, int y, long p, int color) {
    boolean gold = p >= 100;
    coin(g, x, y, gold);
    g.text(font, shortSum(p), x + 9, y, color != 0 ? color : gold ? GOLD : SILVER, false);
  }

  private int twoWidth(long p) {
    long c = p / 100, d = p % 100;
    int width = 0;
    if (c > 0) width += 9 + font.width(Long.toString(c));
    if (d > 0 || c == 0) width += 9 + font.width(Long.toString(d)) + (c > 0 ? 4 : 0);
    return width;
  }

  /** The exact sum, crowns and pennies, ending at {@code right}. */
  private void two(GuiGraphicsExtractor g, int right, int y, long p, int color) {
    long c = p / 100, d = p % 100;
    int x = right - twoWidth(p);
    if (c > 0) {
      coin(g, x, y, true);
      g.text(font, Long.toString(c), x + 9, y, color != 0 ? color : GOLD, false);
      x += 9 + font.width(Long.toString(c)) + 4;
    }
    if (d > 0 || c == 0) {
      coin(g, x, y, false);
      g.text(font, Long.toString(d), x + 9, y, color != 0 ? color : SILVER, false);
    }
  }

  // ------------------------------------------------------------------ the card under the mouse

  private record Text(FormattedCharSequence left, int color) {}

  private void wrap(List<Text> out, Component c, int color, int limit) {
    int n = 0;
    for (var row : font.split(c, CARD_W - 14)) {
      if (n++ >= limit) return;
      out.add(new Text(row, color));
    }
  }

  private static double stat(ItemStack stack, net.minecraft.core.Holder<net.minecraft.world.entity.ai.attributes.Attribute> what) {
    var mods = stack.get(DataComponents.ATTRIBUTE_MODIFIERS);
    double sum = 0;
    if (mods != null) for (var e : mods.modifiers()) if (e.attribute().equals(what)) sum += e.modifier().amount();
    return sum;
  }

  /** How a piece measures against what the player has on or in hand. */
  private void compare(List<Text> out, ItemStack stack, Skin s) {
    var player = Minecraft.getInstance().player;
    if (player == null) return;
    var equip = stack.get(DataComponents.EQUIPPABLE);
    double armor = stat(stack, Attributes.ARMOR), damage = stat(stack, Attributes.ATTACK_DAMAGE);
    if (armor > 0 && equip != null) {
      double worn = stat(player.getItemBySlot(equip.slot()), Attributes.ARMOR);
      versus(out, T.tr("Armor %s (worn %s)", number(armor), number(worn)), armor - worn, s);
    } else if (damage > 0) {
      double held = stat(player.getItemBySlot(EquipmentSlot.MAINHAND), Attributes.ATTACK_DAMAGE);
      versus(out, T.tr("Damage %s (in hand %s)", number(damage + 1), number(held + 1)), damage - held, s);
    }
    if (stack.isDamageableItem())
      out.add(new Text(T.tr("Durability %s", stack.getMaxDamage() - stack.getDamageValue()).getVisualOrderText(), s.muted()));
    var food = stack.get(DataComponents.FOOD);
    if (food != null) out.add(new Text(T.tr("Food %s", food.nutrition()).getVisualOrderText(), s.muted()));
  }

  private static String number(double d) {
    return d == Math.rint(d) ? Long.toString((long) d) : String.format(Locale.ROOT, "%.1f", d);
  }

  private void versus(List<Text> out, Component text, double delta, Skin s) {
    wrap(out, text, delta > 0 ? Skin.GOOD : delta < 0 ? Skin.BAD : s.text(), 2);
  }

  private String category(String group) {
    for (int i = 1; i < CATEGORY.length; i++) if (CATEGORY[i].contains("|" + group + "|")) return TC.s(CATEGORY_NAME[i]);
    return "";
  }

  private void card(GuiGraphicsExtractor g, Skin s, Row r, int mx, int my) {
    boolean selling = mode.equals("sell") && !sellSource.equals("back"), good = selling || mode.equals("order");
    var head = new ArrayList<Text>();
    wrap(head, r.name(), s.bright(), 2);
    String kind = category(r.group());
    Component have = selling ? T.tr("You carry %s", r.have()) : mode.equals("buy") && buySource.equals("buy") || buySource.equals("black") && mode.equals("buy")
        ? r.group().equals("lesson") ? Component.empty() : T.tr("Stock %s of %s", r.have(), r.max()) : Component.empty();
    wrap(head, Component.literal(kind + (kind.isEmpty() || have.getString().isEmpty() ? "" : " • ") + have.getString()), s.muted(), 2);

    var body = new ArrayList<Text>();
    compare(body, r.icon(), s);
    var mc = Minecraft.getInstance();
    var tooltip = net.minecraft.client.gui.screens.Screen.getTooltipFromItem(mc, r.icon());
    int said = 0;
    boolean attributes = false;
    for (int i = 1; i < tooltip.size() && said < 4; i++) {
      String text = tooltip.get(i).getString().trim();
      // the attribute block is already told above, in comparison
      if (tooltip.get(i).getContents() instanceof net.minecraft.network.chat.contents.TranslatableContents t
          && (t.getKey().startsWith("item.modifiers") || t.getKey().startsWith("attribute."))) attributes = true;
      if (text.isEmpty() || attributes || text.startsWith("noctis:") || text.startsWith("minecraft:")) continue;
      int before = body.size();
      wrap(body, tooltip.get(i), s.text(), 4 - said);
      said += body.size() - before;
    }

    var why = new ArrayList<Text>();
    for (var reason : r.reasons()) {
      String text = reason.getString();
      // a rise is bad news for a buyer and good news for a seller
      int color = text.contains("+") ? good ? Skin.GOOD : Skin.BAD : text.matches(".*-\\d.*") ? good ? Skin.BAD : Skin.GOOD : s.muted();
      wrap(why, reason, color, 2);
    }
    var foot = new ArrayList<Text>();
    if (r.locked()) wrap(foot, T.tr("Sealed: %s", r.lock()), Skin.WARN, 3);
    if (grid() && !r.note().getString().isEmpty()) wrap(foot, r.note(), Skin.WARN, 2);

    boolean chart = r.history().size() >= 2;
    int priceH = (chart ? 24 : 12) + (selling && lots(r) > 1 && price(r, 1) > 0 ? 11 : 0);
    // on a short screen the description gives way first, then the reasons
    while (cardHeight(head, body, priceH, why, foot) > height - 8 && !body.isEmpty()) body.removeLast();
    while (cardHeight(head, body, priceH, why, foot) > height - 8 && why.size() > 1) why.removeLast();
    int ch = cardHeight(head, body, priceH, why, foot);
    int cx = mx + 14 + CARD_W <= width - 4 ? mx + 14 : mx - 14 - CARD_W;
    int cy = Math.clamp(my - 16, 4, Math.max(4, height - 4 - ch));
    cx = Math.clamp(cx, 4, Math.max(4, width - 4 - CARD_W));

    g.nextStratum();
    g.fill(cx + 3, cy + 3, cx + CARD_W + 3, cy + ch + 3, 0x70000000);
    UiKit.part(g, s, UiKit.Part.TOOLTIP, cx, cy, CARD_W, ch);
    int y = cy + 6;
    y = texts(g, head, cx + 7, y);
    if (!body.isEmpty()) y = texts(g, body, cx + 7, y + 3);
    UiKit.rule(g, s, cx + 7, y + 2, CARD_W - 14);
    y += 6;
    int all = selling ? lots(r) : 1;
    g.text(font, selling ? all > 1 ? T.tr("For all %s", all).getString() : TC.s("They pay") : r.bundle() > 1 ? TC.s("Price of the lot") : TC.s("Price"), cx + 7, y, s.muted(), false);
    two(g, cx + CARD_W - 7, y, price(r, all), 0);
    y += 11;
    if (all > 1 && price(r, 1) > 0) {
      g.text(font, TC.s("For one"), cx + 7, y, s.faint(), false);
      two(g, cx + CARD_W - 7, y, price(r, 1), 0);
      y += 11;
    }
    if (chart) {
      chart(g, s, r.history(), cx + CARD_W - 7 - 56, y, good);
      g.text(font, TC.s("Last days"), cx + 7, y + 2, s.faint(), false);
      y += 13;
    }
    y = texts(g, why, cx + 7, y + 1);
    if (!foot.isEmpty()) texts(g, foot, cx + 7, y + 3);
  }

  private static int cardHeight(List<Text> head, List<Text> body, int price, List<Text> why, List<Text> foot) {
    return 6 + head.size() * 10 + (body.isEmpty() ? 0 : 3 + body.size() * 10) + 6 + price + 1 + why.size() * 10 + (foot.isEmpty() ? 0 : 3 + foot.size() * 10) + 4;
  }

  private int texts(GuiGraphicsExtractor g, List<Text> rows, int x, int y) {
    for (var t : rows) {
      g.text(font, t.left, x, y, t.color, false);
      y += 10;
    }
    return y;
  }

  /** The price level of the last days as steps; the colour says whether today is better or worse than the plain price. */
  private void chart(GuiGraphicsExtractor g, Skin s, List<Integer> history, int x, int y, boolean good) {
    int min = 1000, max = 1000;
    for (int v : history) {
      min = Math.min(min, v);
      max = Math.max(max, v);
    }
    int span = Math.max(200, max - min), bar = 56 / 7;
    int base = y + 10 - (1000 - min) * 9 / span;
    for (int i = x; i < x + 56; i += 3) g.fill(i, base, i + 1, base + 1, s.faint());
    int start = x + 56 - history.size() * bar;
    int now = history.getLast();
    int color = now > 1020 ? good ? Skin.GOOD : Skin.BAD : now < 980 ? good ? Skin.BAD : Skin.GOOD : s.accent();
    int before = -1;
    for (int i = 0; i < history.size(); i++) {
      int py = y + 10 - (history.get(i) - min) * 9 / span, px = start + i * bar;
      g.fill(px, py, px + bar, py + 1, color);
      if (before >= 0) g.fill(px, Math.min(before, py), px + 1, Math.max(before, py) + 1, color);
      before = py;
    }
  }
}
