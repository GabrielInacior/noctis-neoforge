package br.noctis;

import br.noctis.NemesisBonds.Rel;
import br.noctis.NemesisData.State;
import br.noctis.NemesisNet.Ask;
import br.noctis.NemesisNet.Card;
import br.noctis.NemesisNet.Pages;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import org.lwjgl.glfw.GLFW;

/**
 * The Clans screen (docs/NEMESIS.md section 7): the nine factions on a rail at the left, and for the one chosen its Order as a
 * pyramid of seats, the file on one Nemesis, its land, its feuds and its chronicle. Everything shown comes from the server already
 * cut to what this player knows ({@link NemesisNet}); the screen only lays it out.
 */
final class ClansScreen extends Screen {
  private static final int GREEN = Skin.GOOD, RED = Skin.BAD;
  private Skin skin;
  private int GOLD, TEXT, MUTED, FAINT;
  static final String[] TABS = {T.n("Order"), T.n("File"), T.n("Land"), T.n("Feuds"), T.n("Chronicle"), T.n("World"), T.n("Bonds")};
  static final int WORLD = 5, BONDS = 6;

  private Pages pages;
  int tab;
  String selected = "";
  int scroll;
  private int scrollMax, age;
  private int pact;
  // layout
  private int x0, y0, w, h, rail, cx, cy, cw, ch;
  private boolean wide;

  private record Hit(int x, int y, int w, int h, Runnable run) {}

  private final List<Hit> hits = new ArrayList<>();
  private final Map<String, LivingEntity> bodies = new HashMap<>();
  private List<Component> tip;

  ClansScreen(Pages pages) {
    super(Component.literal(""));
    this.pages = pages;
  }

  void update(Pages p) {
    boolean other = p.faction() != pages.faction();
    pages = p;
    if (other) {
      scroll = 0;
      selected = "";
      bodies.clear();
      if (tab == 1) tab = 0;
    }
  }

  /** For the capture scene: show a tab, and optionally the file of the first Nemesis that has a name. */
  void show(int tab, boolean pick) {
    this.tab = tab;
    scroll = 0;
    if (pick) {
      Card best = null;
      for (var c : pages.cards()) if (c.knowledge() >= 1 && (best == null || c.knowledge() + c.memories().size() > best.knowledge() + best.memories().size())) best = c;
      if (best != null) selected = best.id();
    }
  }

  /** Scrolls the open page (the capture scenes use it). */
  void scrollBy(int amount) {
    scroll = Math.clamp(scroll + amount, 0, scrollMax);
  }

  /** Opens a page on a chosen face (the capture scenes use it). */
  void select(String id, int tab) {
    selected = id;
    this.tab = tab;
    scroll = 0;
  }

  private int hoverWorld = -1;

  @Override
  public boolean isPauseScreen() {
    return false;
  }

  @Override
  public boolean isInGameUi() {
    return true;
  }

  @Override
  protected void init() {
    pact = NoctisClient.current == null ? 1 : Math.max(1, NoctisClient.current.path());
    skin = Skin.of(pact);
    GOLD = skin.accent();
    TEXT = skin.text();
    MUTED = skin.muted();
    FAINT = skin.faint();
    w = Math.min(width - 8, 620);
    h = Math.min(height - 30, 340);
    x0 = (width - w) / 2;
    y0 = (height - h) / 2 + 10;
    wide = w >= 430;
    rail = wide ? Math.min(132, w / 4) : 26;
    cx = x0 + rail + 14;
    cy = y0 + 45;
    cw = x0 + w - 10 - cx;
    ch = y0 + h - 10 - cy;
  }

  @Override
  public void tick() {
    if (++age % 60 == 0) ask(Ask.REFRESH, pages.faction(), "");
    if (tab == WORLD && age % 40 == 1) ClientPacketDistributor.sendToServer(new RealmNet.Ask(0));
  }

  private static void ask(int action, int faction, String id) {
    ClientPacketDistributor.sendToServer(new Ask(action, faction, id));
  }

  static int color(int faction) {
    var code = Denizens.FACTIONS[faction].color();
    var f = code.length() > 1 ? ChatFormatting.getByCode(code.charAt(1)) : null;
    Integer c = f == null ? null : f.getColor();
    int rgb = c == null ? 0xc0283c : c;
    // the darkest chat colours vanish on the panel
    int r = rgb >> 16 & 255, g = rgb >> 8 & 255, b = rgb & 255;
    if (r + g + b < 260) {
      r = r + (255 - r) / 3;
      g = g + (255 - g) / 3;
      b = b + (255 - b) / 3;
    }
    return 0xff000000 | r << 16 | g << 8 | b;
  }

  @Override
  public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
    UiKit.shade(g, width, height);
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    hits.clear();
    tip = null;
    UiKit.window(g, skin, x0, y0, w, h);
    hoverWorld = UiKit.worldNav(g, font, pact, 2, mx, my, (width - UiKit.worldWidth(font)) / 2, y0 - 19);
    factions(g, mx, my);
    UiKit.pane(g, skin, cx - 6, cy - 7, cw + 12, y0 + h - 8 - (cy - 7));
    int f = pages.faction();
    String title = names()[f];
    UiKit.shrunk(g, font, title, cx, y0 + 12, cw, color(f));
    String standing = TC.s("Esteem %s  ·  Grudge %s", pages.esteem(), pages.grudge());
    int tw = font.width(title);
    if (tw + font.width(standing) + 16 < cw) g.text(font, standing, cx + cw - font.width(standing), y0 + 12, pages.grudge() >= 40 ? RED : MUTED, false);
    tabs(g, mx, my);
    g.enableScissor(cx, cy, cx + cw, cy + ch);
    switch (tab) {
      case 0 -> order(g, mx, my);
      case 1 -> file(g, mx, my);
      case 2 -> land(g);
      case 3 -> feuds(g);
      case WORLD -> world(g, mx, my);
      case BONDS -> bonds(g, mx, my);
      default -> chronicle(g);
    }
    g.disableScissor();
    if (tab != 0) UiKit.scrollbar(g, skin, cx + cw + 2, cy, ch, scroll, scrollMax, ch);
    if (tip != null) UiKit.tooltip(g, font, skin, tip, mx, my);
  }

  private void factions(GuiGraphicsExtractor g, int mx, int my) {
    int n = Denizens.FACTIONS.length;
    int step = Math.min(26, (h - 20) / n);
    int y = y0 + 11;
    UiKit.well(g, skin, x0 + 7, y0 + 8, rail, h - 16);
    for (int f = 0; f < n; f++) {
      int x = x0 + 10, size = Math.min(step - 3, 20);
      boolean on = f == pages.faction(), over = inside(mx, my, x, y, rail - 6, step - 1);
      UiKit.row(g, skin, x - 2, y - 2, rail - 2, size + 4, on, over);
      int c = color(f);
      emblem(g, x + 2, y, size, c);
      String name = names()[f];
      String initial = initials[f];
      g.centeredText(font, Component.literal(initial), x + 2 + size / 2, y + (size - 8) / 2, c);
      if (wide) {
        UiKit.shrunk(g, font, name, x + size + 7, y + (size - 8) / 2, rail - size - 16, on ? skin.bright() : over ? TEXT : MUTED);
      }
      if (over) {
        var trade = Component.literal(TC.s("Known for %s", TC.s(Market.KNOWN_FOR[f])));
        tip = wide ? List.of(trade) : List.of(Component.literal(name), trade);
      }
      int id = f;
      hits.add(new Hit(x - 2, y - 2, rail - 2, step, () -> {
        DialogueClient.sound("journal.page", .5f, 1);
        ask(Ask.REFRESH, id, "");
      }));
      y += step;
    }
  }

  /** A faction's mark: a dark tile with the colour along its foot. */
  private void emblem(GuiGraphicsExtractor g, int x, int y, int size, int c) {
    UiKit.card(g, skin, x, y, size, size, false, false);
    g.fill(x + 2, y + size - 3, x + size - 2, y + size - 1, c);
  }

  private String[] names, initials;
  private net.minecraft.locale.Language namesIn;

  /** The faction names in the language now spoken (and their initials), resolved when the language changes and not for every faction in every frame. */
  private String[] names() {
    var lang = net.minecraft.locale.Language.getInstance();
    if (names == null || namesIn != lang) {
      int n = Denizens.FACTIONS.length;
      names = new String[n];
      initials = new String[n];
      for (int i = 0; i < n; i++) {
        names[i] = Denizens.FACTIONS[i].title().getString();
        initials[i] = initial(names[i]);
      }
      namesIn = lang;
    }
    return names;
  }

  /** The first letter of the word that tells a faction apart: "House Vesper" is V. */
  private static String initial(String name) {
    var words = name.strip().split("\\s+");
    String best = words[0];
    for (var word : words) if (word.length() > 3 && !word.equalsIgnoreCase("house") && !word.equalsIgnoreCase("casa") && !word.equalsIgnoreCase("order") && !word.equalsIgnoreCase("ordem") && !word.equalsIgnoreCase("pack") && !word.equalsIgnoreCase("alcateia")) {
      best = word;
      break;
    }
    return best.isEmpty() ? "?" : best.substring(0, 1).toUpperCase();
  }

  private void tabs(GuiGraphicsExtractor g, int mx, int my) {
    int x = cx - 4, y = cy - 7 - UiKit.TAB_H + 2;
    int total = 0;
    for (var t : TABS) total += font.width(TC.s(t)) + 12;
    int room = cw + 8;
    int pad = total + (TABS.length - 1) * 2 > room ? 4 : 12;
    for (int i = 0; i < TABS.length; i++) {
      String label = TC.s(TABS[i]);
      int bw = font.width(label) + pad;
      if (pad == 4) bw = Math.min(bw, (room - (TABS.length - 1) * 1) / TABS.length);
      boolean over = inside(mx, my, x, y, bw, UiKit.TAB_H - 2);
      UiKit.tab(g, font, skin, label, x, y, bw, i == tab, over);
      int id = i;
      hits.add(new Hit(x, y, bw, UiKit.TAB_H - 2, () -> {
        DialogueClient.sound("journal.page", .4f, 1.1f);
        tab = id;
        scroll = 0;
        if (id == WORLD) ClientPacketDistributor.sendToServer(new RealmNet.Ask(0));
      }));
      x += bw + (pad == 4 ? 1 : 2);
    }
  }

  // ------------------------------------------------------------------ the pyramid

  private void order(GuiGraphicsExtractor g, int mx, int my) {
    int f = pages.faction(), c = color(f);
    int bloc = WorldBrain.bloc(f);
    int rows = Nemesis.MAX_RANK;
    // the Elder sits above the Prince, outside the chart: one line over the pyramid
    String elder = pages.elder().getString();
    var elderLines = elder.isBlank() ? List.<net.minecraft.util.FormattedCharSequence>of() : UiKit.split(font, elder, cw);
    int top = elderLines.isEmpty() ? 0 : 3 + 10 * Math.min(2, elderLines.size());
    for (int i = 0; i < Math.min(2, elderLines.size()); i++) g.text(font, elderLines.get(i), cx, cy + 1 + 10 * i, elder.contains("robbed") ? RED : GOLD, false);
    if (top > 0) UiKit.rule(g, skin, cx, cy + top - 1, cw);
    int rowH = (ch - top) / rows;
    int labelW = 0;
    for (int r = 1; r <= rows; r++) labelW = Math.max(labelW, font.width(Nemesis.rankName(bloc, r).getString()) + 6);
    if (labelW > cw / 4 || cw < 330) labelW = 0;
    int avail = cw - labelW;
    int size = Math.max(14, Math.min(rowH - 3, avail / 8 - 3));
    var placed = new HashMap<String, int[]>();
    boolean known = false, fledglings = false;
    for (var card : pages.cards()) {
      known |= card.knowledge() > 0 && card.rank() < Nemesis.MAX_RANK;
      fledglings |= card.rank() == 1 && State.of(card.state()).seated();
    }
    for (int r = rows; r >= 1; r--) {
      int y = cy + top + (rows - r) * rowH + (rowH - size) / 2;
      var here = new ArrayList<Card>();
      for (var card : pages.cards()) if (card.rank() == r && State.of(card.state()).seated()) here.add(card);
      int seats = r == 1 ? Math.min(8, Math.max(here.size(), 1)) : Nemesis.SEATS[r];
      int shown = Math.min(8, Math.max(seats, here.size()));
      int rowW = shown * (size + 3) - 3;
      int x = cx + labelW + (avail - rowW) / 2;
      // on an empty page the bottom row belongs to the line that explains it
      if (labelW > 0 && (r > 1 || known || fledglings)) g.text(font, Nemesis.rankName(bloc, r), cx, y + (size - 8) / 2, MUTED, false);
      for (int i = 0; i < shown; i++) {
        int sx = x + i * (size + 3);
        if (i < here.size()) {
          var card = here.get(i);
          seat(g, card, sx, y, size, c, mx, my, () -> {
            DialogueClient.sound("journal.page", .5f, 1);
            selected = card.id();
            tab = 1;
            scroll = 0;
          });
          placed.put(card.id(), new int[] {sx, y});
        } else if (r > 1) {
          UiKit.well(g, skin, sx, y, size, size);
          if (inside(mx, my, sx, y, size, size)) tip = List.of(Component.literal(TC.s("Empty seat")), Nemesis.rankName(bloc, r).copy().withColor(MUTED & 0xffffff));
        }
      }
    }
    if (!known && !fledglings) {
      var lines = font.split(Component.literal(TC.s("You know none of them yet. A name is learned face to face, or by dying to one.")), Math.max(20, cw - 8));
      int ty = cy + (rows - 1) * rowH + Math.max(0, (rowH - lines.size() * 10) / 2);
      for (var line : lines) {
        g.text(font, line, cx + (cw - font.width(line)) / 2, ty, MUTED, false);
        ty += 10;
      }
    }
    // feuds inside a rank
    for (var card : pages.cards()) {
      var a = placed.get(card.id());
      var b = card.rival().isEmpty() ? null : placed.get(card.rival());
      if (a == null || b == null || a[1] != b[1] || a[0] > b[0]) continue;
      int y = a[1] + size + 1;
      g.fill(a[0] + size / 2, y, b[0] + size / 2 + 1, y + 1, RED);
      g.fill(a[0] + size / 2, y - 2, a[0] + size / 2 + 1, y, RED);
      g.fill(b[0] + size / 2, y - 2, b[0] + size / 2 + 1, y, RED);
    }
  }

  private void seat(GuiGraphicsExtractor g, Card card, int x, int y, int size, int c, int mx, int my, Runnable click) {
    boolean over = inside(mx, my, x, y, size, size);
    var state = State.of(card.state());
    if (card.knowledge() > 0) UiKit.card(g, skin, x, y, size, size, card.id().equals(selected), over);
    else UiKit.well(g, skin, x, y, size, size);
    g.fill(x + 2, y + size - 2, x + size - 2, y + size - 1, c);
    if (card.knowledge() > 0) {
      var e = body(card);
      if (e != null) InventoryScreen.renderEntityInInventoryFollowsAngle(g, x + 1, y + 1, x + size - 1, y + size - 1, Math.max(6, (int) (size * .72f)), .55f, -.25f, -.05f, e);
    } else g.centeredText(font, Component.literal("?"), x + size / 2, y + (size - 8) / 2, FAINT);
    int m = Math.max(3, size / 7);
    switch (state) {
      case WOUNDED -> g.fill(x + size - m - 1, y + 1, x + size - 1, y + m + 1, RED);
      case HIDING -> g.fill(x + size - m - 1, y + 1, x + size - 1, y + m + 1, FAINT);
      case CAPTIVE -> {
        for (int bx = x + size / 4; bx < x + size - 1; bx += Math.max(3, size / 4)) g.fill(bx, y + 1, bx + 1, y + size - 1, 0xb0b8a8b0);
      }
      default -> {}
    }
    if (card.mine()) g.fill(x + 1, y + 1, x + m + 1, y + m + 1, GOLD);
    if (card.dossier().wanted()) {
      // a red bar down the left edge: it is after you
      g.fill(x + 1, y + 1, x + 3, y + size - 1, RED);
    }
    if (card.heir()) {
      // the heir of an abdicating Elder: a small crown in the lower left corner, three points over a band
      int cx = x + 2, cy = y + size - m - 2, band = Math.max(1, m / 3);
      g.fill(cx, cy + m - band, cx + m + 2, cy + m, GOLD);
      for (int k = 0; k < 3; k++) g.fill(cx + k * ((m + 1) / 2), cy, cx + k * ((m + 1) / 2) + 1, cy + m - band, GOLD);
    }
    if (over) {
      var lines = new ArrayList<Component>();
      lines.add(card.name().copy().withColor(c & 0xffffff));
      lines.add(card.rankName());
      if (!card.epithet().getString().isBlank()) lines.add(card.epithet().copy().withColor(MUTED & 0xffffff));
      if (state != State.ALIVE) lines.add(Component.literal(TC.s(state.label)).withColor(RED & 0xffffff));
      if (card.mine()) lines.add(Component.literal(TC.s("Yours")).withColor(GOLD & 0xffffff));
      if (card.heir()) lines.add(Component.literal(TC.s("Named heir of an Elder")).withColor(GOLD & 0xffffff));
      tip = lines;
    }
    hits.add(new Hit(x, y, size, size, click));
  }

  private LivingEntity body(Card card) {
    return bodies.computeIfAbsent(card.id() + ":" + card.rank() + ":" + card.scars() + ":" + card.look(), k -> {
      var level = Minecraft.getInstance().level;
      int f = pages.faction(), bloc = WorldBrain.bloc(f);
      EntityType<?> type;
      if (bloc == 2) type = (card.mask() & (1 << 5)) != 0 ? EntityType.PILLAGER : EntityType.VINDICATOR;
      else {
        int i = Fiends.indexOf(NemesisBody.kind(bloc, card.rank()));
        if (i < 0) return null;
        type = Fiends.HOLDERS.get(i).get();
      }
      if (!(type.create(level, EntitySpawnReason.LOAD) instanceof LivingEntity e)) return null;
      String ins = NemesisBody.INSERT + f + ":" + card.rank() + ":" + card.scars() + ":" + card.seed() + ":" + card.mask() + ":" + card.look();
      e.setCustomName(Component.literal(" ").withStyle(s -> s.withInsertion(ins)));
      return e;
    });
  }

  // ------------------------------------------------------------------ the file on one of them

  private Card chosen() {
    for (var card : pages.cards()) if (card.id().equals(selected)) return card;
    return null;
  }

  private void file(GuiGraphicsExtractor g, int mx, int my) {
    var card = chosen();
    if (card == null) {
      paragraph(g, TC.s("Choose a face in the Order to read what you know of them."), cx, cy + 8, cw, MUTED);
      scrollMax = 0;
      return;
    }
    int c = color(pages.faction());
    int pw = wide ? Math.min(150, cw / 3) : Math.min(92, cw / 3);
    int ph = Math.min(ch - 4, pw * 3 / 2);
    UiKit.well(g, skin, cx, cy + 2, pw, ph);
    if (card.knowledge() > 0) {
      var e = body(card);
      if (e != null) InventoryScreen.renderEntityInInventoryFollowsAngle(g, cx + 4, cy + 6, cx + pw - 4, cy + ph - 2, (int) ((ph - 18) / Math.max(2f, e.getBbHeight() + .2f)), .0625f, -.25f, -.05f, e);
    } else g.centeredText(font, Component.literal("?"), cx + pw / 2, cy + ph / 2 - 4, FAINT);

    int tx = cx + pw + 10, tw = cx + cw - tx - 6;
    int y = cy + 4 - scroll, top = y;
    y = paragraph(g, card.name().getString(), tx, y, tw, c);
    y = paragraph(g, card.rankName().getString(), tx, y, tw, TEXT);
    UiKit.pips(g, skin, tx, y + 1, card.rank(), Nemesis.MAX_RANK, c);
    y += 11;
    if (!card.epithet().getString().isBlank()) y = paragraph(g, card.epithet().getString(), tx, y, tw, MUTED);
    var state = State.of(card.state());
    String line = TC.s(state.label);
    if (card.kills() > 0) line += "  ·  " + TC.s("Lives taken: %s", card.kills());
    if (card.scars() > 0) line += "  ·  " + TC.s("Scars: %s", card.scars());
    y = paragraph(g, line, tx, y, tw, state == State.ALIVE ? MUTED : RED);
    if (card.mine()) y = paragraph(g, TC.s("They answer to you."), tx, y, tw, GOLD);
    if (card.captive()) y = paragraph(g, TC.s("They are your prisoner."), tx, y, tw, GOLD);
    if (card.heir()) y = paragraph(g, TC.s("An Elder has named them heir. They will carry the blessing into the Prince's seat."), tx, y, tw, GOLD);
    if (!card.rival().isEmpty())
      for (var o : pages.cards()) if (o.id().equals(card.rival())) y = paragraph(g, TC.s("At feud with %s", o.name().getString()), tx, y, tw, RED);
    var mole = card.mole();
    if (mole.loyalty() >= 0) {
      y = head(g, TC.s("Your Mole"), tx, y + 4, tw);
      y = meter(g, TC.s("Loyalty %s", mole.loyalty()), mole.loyalty(), mole.loyalty() >= Mole.STRONG ? GREEN : mole.loyalty() >= Mole.SELLS ? GOLD : RED, tx, y, tw);
      y = meter(g, TC.s("Watched by the clan: %s", mole.watched().getString()), mole.suspicion(), mole.suspicion() >= 50 ? RED : MUTED, tx, y, tw);
      y = paragraph(g, mole.climb().getString(), tx, y + 2, tw, TEXT);
      if (mole.loyalty() >= Mole.STRONG) y = paragraph(g, TC.s("Their patronage holds: they count forty points of power in the contest for the seat above."), tx, y, tw, FAINT);
      if ((mole.orders() & Mole.STAND) != 0) y = paragraph(g, TC.s("Order in force: the clan is stood down and will not raid you."), tx, y, tw, GOLD);
      if ((mole.orders() & Mole.OPEN) != 0) y = paragraph(g, TC.s("Order in force: the Court is sent home and the Seat is open."), tx, y, tw, GOLD);
    }

    int bx = tx, by = y + 3;
    boolean any = false;
    if (card.here() && !card.where().getString().isBlank()) {
      // The Atlas tracks the Nemesis: the server keeps it, the compass and the world map show it (docs/ATLAS.md section 5).
      boolean on = card.id().equals(AtlasClient.state.tracked());
      bx = button(g, mx, my, on ? TC.s("Stop tracking") : TC.s("Track"), bx, by, () -> AtlasClient.ask(new AtlasNet.Act(on ? AtlasNet.Act.UNTRACK : AtlasNet.Act.TRACK, card.id(), 0, 0, 0)));
      any = true;
    }
    if (card.captive()) {
      bx = button(g, mx, my, TC.s("Visit the cell"), bx, by, () -> {
        onClose();
        ask(Ask.VISIT, pages.faction(), card.id());
      });
      any = true;
    }
    if (card.mine() && card.dossier().post() >= 0) {
      var post = NemesisLife.Post.of(card.dossier().post());
      bx = button(g, mx, my, TC.s("Post: %s", TC.s(post.label)), bx, by, () -> ask(Ask.POST, pages.faction(), card.id()));
      if (inside(mx, my, bx - 4, by, 4, 18)) tip = List.of(Component.literal(TC.s(post.text)));
      any = true;
    }
    if (card.mine() && card.ready()) {
      bx = button(g, mx, my, TC.s("Call them"), bx, by, () -> {
        onClose();
        ask(Ask.SUMMON, pages.faction(), card.id());
      });
      any = true;
    }
    if (mole.loyalty() >= 0) {
      // the Mole's buttons are long: they start a new row instead of running off the page
      var labels = new ArrayList<String>();
      var runs = new ArrayList<Runnable>();
      if (mole.supply()) {
        labels.add(TC.s("Supply (%s silver)", Mole.SUPPLY_SILVER));
        runs.add(() -> ask(Ask.SUPPLY, pages.faction(), card.id()));
      }
      if (!mole.frame().getString().isBlank()) {
        labels.add(TC.s("Frame %s (%s silver)", mole.frame().getString(), Mole.FRAME_SILVER));
        runs.add(() -> ask(Ask.FRAME, pages.faction(), card.id()));
      }
      if (mole.orderable()) {
        labels.add((mole.orders() & Mole.STAND) != 0 ? TC.s("Recall the stand down") : TC.s("Order: stand down"));
        runs.add(() -> ask(Ask.STAND_DOWN, pages.faction(), card.id()));
        if (mole.seat()) {
          labels.add((mole.orders() & Mole.OPEN) != 0 ? TC.s("Shut the Seat") : TC.s("Order: open the Seat"));
          runs.add(() -> ask(Ask.OPEN_SEAT, pages.faction(), card.id()));
        }
      }
      for (int i = 0; i < labels.size(); i++) {
        String label = labels.get(i);
        if (any && bx > tx && bx + font.width(label) + 16 > tx + tw) {
          bx = tx;
          by += 21;
        }
        bx = button(g, mx, my, label, bx, by, runs.get(i));
        any = true;
      }
      any = true;
    }
    if (any) y = by + 21;

    var dos = card.dossier();
    if (dos.wanted()) y = paragraph(g, dos.bounty() > 0 ? TC.s("Wanted: they have put %s silver on your head.", dos.bounty()) : TC.s("They want you, and have not forgotten why."), tx, y + 2, tw, RED);
    if (!card.where().getString().isBlank()) y = paragraph(g, card.where().getString(), tx, y + 2, tw, MUTED);
    if (!dos.find().getString().isBlank()) y = paragraph(g, dos.find().getString(), tx, y, tw, FAINT);
    if (!dos.persona().isEmpty()) {
      y = head(g, TC.s("Who they are"), tx, y + 5, tw);
      for (var ln : dos.persona()) y = paragraph(g, ln.getString(), tx, y + 2, tw, TEXT);
    }
    if (!dos.habits().isEmpty()) {
      y = head(g, TC.s("How they fight"), tx, y + 5, tw);
      for (var ln : dos.habits()) y = paragraph(g, ln.getString(), tx, y + 2, tw, TEXT);
    }
    if (!dos.history().isEmpty()) {
      y = head(g, TC.s("Where they came from"), tx, y + 5, tw);
      for (var ln : dos.history()) y = paragraph(g, ln.getString(), tx, y + 2, tw, TEXT);
    }
    if (!dos.ties().isEmpty() || !dos.bonds().isEmpty()) {
      y = head(g, TC.s("Ties"), tx, y + 5, tw);
      for (var ln : dos.ties()) y = paragraph(g, ln.getString(), tx, y + 2, tw, TEXT);
      for (var ln : dos.bonds()) y = paragraph(g, ln.getString(), tx, y + 2, tw, TEXT);
    }
    y = head(g, TC.s("Traits"), tx, y + 5, tw);
    for (var t : card.traits()) {
      y = paragraph(g, t.name().getString(), tx, y + 2, tw, TEXT);
      y = paragraph(g, t.perk().getString(), tx + 6, y, tw - 6, MUTED);
      if (t.flaw().getString().isBlank()) y = paragraph(g, TC.s("Weakness unknown. Catch it out in a fight, or take them alive."), tx + 6, y, tw - 6, FAINT);
      else y = paragraph(g, TC.s("Weakness: %s", t.flaw().getString()), tx + 6, y, tw - 6, GOLD);
    }
    for (int i = 0; i < card.hidden(); i++) y = paragraph(g, TC.s("?  A trait you have not seen yet"), tx, y + 2, tw, FAINT);
    y = head(g, TC.s("Between you"), tx, y + 5, tw);
    if (card.memories().isEmpty()) y = paragraph(g, TC.s("Nothing has happened between you yet."), tx, y + 2, tw, FAINT);
    for (var m : card.memories()) y = paragraph(g, m.getString(), tx, y + 2, tw, TEXT);
    if (!dos.quotes().isEmpty()) {
      y = head(g, TC.s("What they told you"), tx, y + 5, tw);
      for (var ln : dos.quotes()) y = paragraph(g, ln.getString(), tx, y + 2, tw, MUTED);
    }
    if (!dos.life().isEmpty()) {
      y = head(g, TC.s("Their life so far"), tx, y + 5, tw);
      for (var ln : dos.life()) y = paragraph(g, ln.getString(), tx, y + 2, tw, TEXT);
    }
    if (!dos.timeline().isEmpty()) {
      y = head(g, TC.s("What the chronicle says"), tx, y + 5, tw);
      for (var ln : dos.timeline()) y = paragraph(g, ln.getString(), tx, y + 2, tw, MUTED);
    }
    scrollMax = Math.max(0, y - top - ch + 12);
    scroll = Math.min(scroll, scrollMax);
  }

  /** A labelled bar from 0 to 100. */
  private int meter(GuiGraphicsExtractor g, String label, int value, int color, int x, int y, int tw) {
    y = paragraph(g, label, x, y, tw, color);
    int bw = Math.min(tw, 120);
    UiKit.bar(g, skin, x, y, bw, 3, Math.clamp(value, 0, 100) / 100.0, color);
    return y + 7;
  }

  private int button(GuiGraphicsExtractor g, int mx, int my, String label, int x, int y, Runnable run) {
    int bw = Math.min(font.width(label) + 16, cw - 4);
    boolean on = my >= cy && my < cy + ch;
    UiKit.button(g, font, skin, label, x, y, bw, 18, on ? mx : -1, my, true);
    if (y >= cy - 9 && y < cy + ch - 9) hits.add(new Hit(x, y, bw, 18, run));
    return x + bw + 4;
  }

  private int head(GuiGraphicsExtractor g, String text, int x, int y, int tw) {
    UiKit.heading(g, font, skin, text, x, y, tw);
    return y + 13;
  }

  // ------------------------------------------------------------------ land, feuds, chronicle

  /** A composed empty page: the house's emblem, what belongs here and how it gets filled. */
  private void empty(GuiGraphicsExtractor g, String title, String body, String how) {
    int tw = Math.min(cw - 24, 240), x = cx + (cw - tw) / 2;
    var about = UiKit.split(font, body, tw - 16);
    var tip = UiKit.split(font, how, tw - 16);
    int size = ch >= 120 ? 32 : 0, hh = (size > 0 ? size + 8 : 0) + 18 + about.size() * 10 + 8 + tip.size() * 10 + 10;
    int y = cy + Math.max(2, (ch - hh) / 2);
    UiKit.card(g, skin, x, y - 4, tw, hh + 4, false, false);
    y += 4;
    if (size > 0) {
      emblem(g, x + (tw - size) / 2, y, size, color(pages.faction()));
      g.centeredText(font, Component.literal(initials[pages.faction()]), x + tw / 2, y + (size - 8) / 2, color(pages.faction()));
      y += size + 8;
    }
    g.centeredText(font, Component.literal(title), x + tw / 2, y, GOLD);
    y += 14;
    for (var row : about) {
      g.text(font, row, x + (tw - font.width(row)) / 2, y, TEXT, false);
      y += 10;
    }
    UiKit.rule(g, skin, x + 24, y + 2, tw - 48);
    y += 8;
    for (var row : tip) {
      g.text(font, row, x + (tw - font.width(row)) / 2, y, MUTED, false);
      y += 10;
    }
    scrollMax = 0;
  }

  private void land(GuiGraphicsExtractor g) {
    int y = cy + 6 - scroll, top = y;
    if (pages.places().isEmpty()) {
      empty(g, TC.s("No land known"), TC.s("No settlement of theirs has been found yet."), TC.s("Walk near one of their towns. Every one you find is listed here with its state."));
      return;
    }
    for (var p : pages.places()) {
      y = paragraph(g, p.name().getString(), cx, y, cw - 6, TEXT);
      y = paragraph(g, TC.s("%s  ·  near %s, %s", p.state().getString(), p.x(), p.z()), cx + 6, y, cw - 12, MUTED) + 6;
    }
    scrollMax = Math.max(0, y - top - ch + 12);
  }

  private void feuds(GuiGraphicsExtractor g) {
    int y = cy + 6 - scroll, top = y;
    for (var t : pages.ties()) {
      String name = Denizens.FACTIONS[t.faction()].title().getString();
      String state = t.state().getString();
      int sw = font.width(state);
      UiKit.shrunk(g, font, name, cx, y, cw - sw - 16, color(t.faction()));
      g.text(font, state, cx + cw - 6 - sw, y, t.value() < 0 ? RED : MUTED, false);
      int bw = cw - 6, mid = cx + bw / 2;
      UiKit.bar(g, skin, cx, y + 11, bw, 3, 0, RED);
      int v = Math.clamp(t.value(), -100, 100) * (bw / 2) / 100;
      if (v < 0) g.fill(mid + v, y + 11, mid, y + 14, RED);
      else if (v > 0) g.fill(mid, y + 11, mid + v, y + 14, GREEN);
      g.fill(mid, y + 10, mid + 1, y + 15, MUTED);
      y += 22;
    }
    scrollMax = Math.max(0, y - top - ch + 12);
  }

  private void chronicle(GuiGraphicsExtractor g) {
    int y = cy + 6 - scroll, top = y;
    if (pages.chronicle().isEmpty()) {
      empty(g, TC.s("An unwritten page"), TC.s("Nothing has been written about them yet."), TC.s("Their wars, treaties and what you do to them are written here as they happen."));
      return;
    }
    for (var line : pages.chronicle()) y = paragraph(g, line.getString(), cx, y, cw - 6, TEXT) + 5;
    scrollMax = Math.max(0, y - top - ch + 12);
  }

  // ------------------------------------------------------------------ the living world

  private static final String[] GOOD_LETTER = {"F", "B", "S", "$", "R"};
  private static final int[] VERDICT = {0xffc0283c, 0xffd49a3c, 0xff9d8894, 0xff6fa36a};

  /** A faction colour dimmed for a cell of the map. */
  private static int dim(int faction, int pct) {
    int c = color(faction);
    return 0xff000000 | (c >> 16 & 255) * pct / 100 << 16 | (c >> 8 & 255) * pct / 100 << 8 | (c & 255) * pct / 100;
  }

  private void world(GuiGraphicsExtractor g, int mx, int my) {
    var s = RealmNet.last;
    int y = cy + 4 - scroll, top = y;
    if (s == null) {
      empty(g, TC.s("The realm"), TC.s("Reading the lay of the land..."), TC.s("Who holds the ground around you, their armies and caravans, appears here."));
      return;
    }
    // the map: the ground around you, 64 blocks to a cell
    int cell = Math.clamp((Math.min(cw / 2 + 20, 230)) / RealmNet.SIDE, 4, 9);
    int size = cell * RealmNet.SIDE;
    int ox = cx, oy = y;
    UiKit.well(g, skin, ox - 2, oy - 2, size + 4, size + 4);
    for (int i = 0; i < RealmNet.SIDE; i++)
      for (int j = 0; j < RealmNet.SIDE; j++) {
        int v = s.grid()[j * RealmNet.SIDE + i] & 63;
        int owner = (v & 31) - 1;
        if (owner < 0) continue;
        int x1 = ox + i * cell, y1 = oy + j * cell;
        g.fill(x1, y1, x1 + cell, y1 + cell, dim(owner, (v & 32) != 0 ? 62 : 48));
        // a border where the neighbour belongs to somebody else
        int e = i + 1 < RealmNet.SIDE ? (s.grid()[j * RealmNet.SIDE + i + 1] & 31) - 1 : owner, so = j + 1 < RealmNet.SIDE ? (s.grid()[(j + 1) * RealmNet.SIDE + i] & 31) - 1 : owner;
        if (e != owner) g.fill(x1 + cell - 1, y1, x1 + cell, y1 + cell, e < 0 ? 0xff2b1c28 : dim(owner, 105));
        if (so != owner) g.fill(x1, y1 + cell - 1, x1 + cell, y1 + cell, so < 0 ? 0xff2b1c28 : dim(owner, 105));
        // contested ground is hatched
        if ((v & 32) != 0) for (int k = 0; k < cell; k += 2) g.fill(x1 + k, y1 + (k % cell), x1 + k + 1, y1 + (k % cell) + 1, GOLD);
      }
    double scale = cell / 64.0;
    long x0w = (long) (s.cx() - RealmNet.RADIUS) * 64, z0w = (long) (s.cz() - RealmNet.RADIUS) * 64;
    for (var m : s.marks()) {
      int px = ox + (int) ((m.x() - x0w) * scale), py = oy + (int) ((m.z() - z0w) * scale);
      int sz = m.tier() >= 4 ? 4 : m.tier() >= 3 ? 3 : 2;
      boolean fire = m.state() == WorldBrain.SState.BURNING.ordinal() || m.state() == WorldBrain.SState.BESIEGED.ordinal(), fallen = m.state() == WorldBrain.SState.FALLEN.ordinal();
      g.fill(px - sz / 2 - 1, py - sz / 2 - 1, px - sz / 2 + sz + 1, py - sz / 2 + sz + 1, 0xff0c060e);
      g.fill(px - sz / 2, py - sz / 2, px - sz / 2 + sz, py - sz / 2 + sz, fallen ? 0xff4a3442 : fire ? 0xffe8742c : 0xffe8dbe2);
      if (fire && (age / 10) % 2 == 0) g.fill(px - 1, py - sz / 2 - 3, px + 1, py - sz / 2 - 1, RED);
    }
    for (var p : s.parties()) {
      int px = ox + (int) ((p.x() - x0w) * scale), py = oy + (int) ((p.z() - z0w) * scale);
      int col = p.kind() == Parties.WARBAND ? RED : p.kind() == Parties.RELIEF ? GREEN : GOLD;
      g.fill(px - 1, py - 2, px + 1, py + 2, col);
      g.fill(px - 2, py - 1, px + 2, py + 1, col);
    }
    boolean banners = !s.marks().isEmpty();
    for (byte v : s.grid()) banners |= (v & 31) != 0;
    if (!banners) {
      // an empty map still says why it is empty
      int ly = oy + size / 2 + 8;
      for (var row : UiKit.split(font, TC.s("No banners fly within sight."), size - 8)) {
        g.text(font, row, ox + (size - font.width(row)) / 2, ly, MUTED, false);
        ly += 10;
      }
    }
    int mid = ox + RealmNet.RADIUS * cell + cell / 2, midy = oy + RealmNet.RADIUS * cell + cell / 2;
    g.fill(mid - 3, midy, mid + 4, midy + 1, 0xffffffff);
    g.fill(mid, midy - 3, mid + 1, midy + 4, 0xffffffff);
    // beside the map: where you stand and what it costs
    int sx = ox + size + 12, sw = cx + cw - sx - 6;
    int ty = y;
    if (sw > 60) {
      if (s.here() >= 0) {
        ty = side(g, TC.s("Here: %s", Denizens.FACTIONS[s.here()].title().getString()), sx, ty, sw, color(s.here())) + 2;
        ty = side(g, TC.s("Tolls %s%%  ·  prices %s%%", s.toll(), s.price()), sx, ty, sw, s.toll() >= 10 ? GOLD : MUTED);
        ty = side(g, s.rung() >= 3 ? TC.s("They are hunting you here.") : s.rung() >= 1 ? TC.s("They watch you here.") : TC.s("They have no quarrel with you."), sx, ty, sw, s.rung() >= 3 ? RED : MUTED);
      } else {
        ty = side(g, TC.s("Nobody holds this ground."), sx, ty, sw, MUTED);
      }
      ty += 6;
      ty = side(g, TC.s("Key: hatched ground is fought over; orange towns burn or are besieged; gold, green and red marks are caravans, relief columns and war hosts."), sx, ty, sw, FAINT);
      ty += 6;
      g.text(font, TC.s("Under way"), sx, ty, GOLD, false);
      ty += 11;
      if (s.events().isEmpty()) ty = side(g, TC.s("Nothing stirs."), sx, ty, sw, FAINT);
      for (var e : s.events()) ty = side(g, e.getString(), sx, ty, sw, TEXT) + 2;
    }
    y = Math.max(oy + size, ty) + 10;
    // the nine at a glance
    g.text(font, TC.s("The nine"), cx, y, GOLD, false);
    y += 12;
    for (int f = 0; f < s.rows().size(); f++) {
      var r = s.rows().get(f);
      UiKit.shrunk(g, font, Denizens.FACTIONS[f].title().getString(), cx, y, 120, color(f));
      int x = cx + 126;
      g.text(font, TC.s("%s towns", r.holds()), x, y, MUTED, false);
      x += 54;
      g.text(font, TC.s("%s%% strength", r.strength()), x, y, MUTED, false);
      x += 70;
      for (int k = 0; k < Realm.G; k++) {
        if (k == Realm.BLOOD && WorldBrain.bloc(f) != 0) continue;
        g.text(font, GOOD_LETTER[k], x, y, VERDICT[r.store()[k]], false);
        x += 9;
      }
      x += 8;
      String mood = WorldBrain.Stance.values()[Math.clamp(r.stance(), 0, WorldBrain.Stance.values().length - 1)].label;
      String line = TC.s(mood) + (r.wars() > 0 ? TC.s(" · at war") : "") + (r.toll() >= 10 ? TC.s(" · tolls %s%%", r.toll()) : "");
      // the mood sits at the end of the row when it fits, under it when it does not
      if (font.width(line) <= cx + cw - x - 6) g.text(font, line, x, y, r.wars() > 0 ? RED : MUTED, false);
      else y = side(g, line, cx + 12, y + 10, cw - 18, r.wars() > 0 ? RED : MUTED) - 10;
      y += 11;
    }
    y += 6;
    g.text(font, TC.s("Treaties"), cx, y, GOLD, false);
    y += 12;
    if (s.treaties().isEmpty()) y = paragraph(g, TC.s("No treaty stands."), cx, y, cw, FAINT);
    for (var t : s.treaties())
      y = paragraph(g, TC.s("%s: %s and %s, %s days left", TC.s(Realm.TREATY_NAME[t.kind()]), Denizens.FACTIONS[t.a()].title().getString(), Denizens.FACTIONS[t.b()].title().getString(), t.days()), cx, y, cw - 6, TEXT);
    y += 6;
    g.text(font, TC.s("Wars and sieges"), cx, y, GOLD, false);
    y += 12;
    if (s.wars().isEmpty() && s.sieges().isEmpty()) y = paragraph(g, TC.s("Nobody is fighting."), cx, y, cw, FAINT);
    for (var w : s.wars())
      y = paragraph(g, TC.s("%s against %s: %s, day %s (%s)", Denizens.FACTIONS[w.a()].title().getString(), Denizens.FACTIONS[w.b()].title().getString(), TC.s(Realm.GOAL_NAME[w.goal()]), w.days(), w.score() > 15 ? TC.s("the attacker leads") : w.score() < -15 ? TC.s("the defender leads") : TC.s("undecided")), cx, y, cw - 6, RED);
    for (var w : s.sieges())
      y = paragraph(g, TC.s("%s: %s, %s against %s", w.target().getString(), TC.s(Realm.SIEGE_PHASE[w.phase()]), Denizens.FACTIONS[w.attacker()].title().getString(), Denizens.FACTIONS[w.defender()].title().getString()), cx, y, cw - 6, TEXT);
    y += 6;
    g.text(font, TC.s("On the roads"), cx, y, GOLD, false);
    y += 12;
    if (s.parties().isEmpty()) y = paragraph(g, TC.s("Nobody is on the road."), cx, y, cw, FAINT);
    for (var p : s.parties()) y = paragraph(g, TC.s("%s of %s: %s to %s, %s%% of the way", TC.s(Parties.KIND_NAME[p.kind()]), Denizens.FACTIONS[p.faction()].title().getString(), p.from().getString(), p.to().getString(), p.percent()), cx, y, cw - 6, TEXT);
    y += 6;
    g.text(font, TC.s("Chronicle of the realm"), cx, y, GOLD, false);
    y += 12;
    if (s.chronicle().isEmpty()) y = paragraph(g, TC.s("Nothing has been written yet."), cx, y, cw, FAINT);
    for (var line : s.chronicle()) y = paragraph(g, line.getString(), cx, y, cw - 6, MUTED) + 3;
    scrollMax = Math.max(0, y - top - ch + 12);
  }

  private int side(GuiGraphicsExtractor g, String text, int x, int y, int tw, int color) {
    for (FormattedCharSequence row : UiKit.split(font, text, Math.max(20, tw))) {
      g.text(font, row, x, y, color, false);
      y += 10;
    }
    return y;
  }

  // ------------------------------------------------------------------ the web of bonds

  /** What each kind of bond is drawn in, indexed by {@link Rel#ordinal}. */
  private static final int[] REL_COLOR = {0xffc9a25a, 0xff7fb8e0, 0xfff08ab8, 0xffe0703c, 0xffb36ad9, 0xffc0283c, 0xff6e5a66, 0xff6fc27a, 0xffd04040, 0xff5cc8c0, 0xffeeeeee};
  /** The filters: a group of kinds each, its name and the colour of its swatch. */
  private static final String[] GROUP_NAME = {T.n("Blood and love"), T.n("Alliances"), T.n("Hatred and feuds"), T.n("Treachery"), T.n("Debts")};
  private static final int[] GROUP_BITS = {1 << Rel.KIN.ordinal() | 1 << Rel.MENTOR.ordinal() | 1 << Rel.LOVER.ordinal(), 1 << Rel.ALLY.ordinal(),
    1 << Rel.HATE.ordinal() | 1 << Rel.RIVAL.ordinal() | 1 << Rel.VOW.ordinal(), 1 << Rel.PLOT.ordinal() | 1 << Rel.BETRAYED.ordinal(), 1 << Rel.DEBT.ordinal()};
  private static final int[] GROUP_COLOR = {REL_COLOR[Rel.KIN.ordinal()], REL_COLOR[Rel.ALLY.ordinal()], REL_COLOR[Rel.HATE.ordinal()], REL_COLOR[Rel.BETRAYED.ordinal()], REL_COLOR[Rel.DEBT.ordinal()]};
  /** The groups switched off (a bit each) and the person the player has pointed at. */
  int bondOff;
  String bondFocus = "";

  private static int group(int kind) {
    for (int i = 0; i < GROUP_BITS.length; i++) if ((GROUP_BITS[i] >> kind & 1) != 0) return i;
    return -1;
  }

  /** For the capture scene: the person on this page that has the most ties drawn. */
  String busiest() {
    var count = new HashMap<String, Integer>();
    for (var k : pages.links()) {
      count.merge(k.a(), 1, Integer::sum);
      count.merge(k.b(), 1, Integer::sum);
    }
    String best = "";
    int most = -1;
    for (var c : pages.cards()) {
      int n = count.getOrDefault(c.id(), 0);
      if (n > most) {
        most = n;
        best = c.id();
      }
    }
    return best;
  }

  /** For the capture scene: switch groups off (a bit each) and point at somebody. */
  void focus(String id, int off) {
    bondFocus = id;
    bondOff = off;
  }

  private String nameOf(String id, Map<String, Card> cards, Map<String, NemesisNet.Outer> outer) {
    var c = cards.get(id);
    if (c != null) return c.name().getString();
    var o = outer.get(id);
    if (o != null) return o.name().getString();
    var u = NemesisData.uuid(id);
    int f = u == null ? -1 : NemesisData.factionOf(u);
    return f >= 0 ? Denizens.FACTIONS[f].title().getString() : "?";
  }

  private Object bondLinks, bondCardsSrc, bondOuterSrc;
  private int bondOffSeen = -1;
  private HashMap<String, Card> bondCards;
  private HashMap<String, NemesisNet.Outer> bondOuter;
  private ArrayList<NemesisNet.Link> bondVis;

  private void bonds(GuiGraphicsExtractor g, int mx, int my) {
    int y = cy + 4 - scroll, top = y;
    // the filters
    int bx = cx;
    for (int i = 0; i < GROUP_NAME.length; i++) {
      String label = TC.s(GROUP_NAME[i]);
      int bw = font.width(label) + 24;
      if (bx > cx && bx + bw > cx + cw) {
        bx = cx;
        y += 20;
      }
      boolean on = (bondOff >> i & 1) == 0, over = inside(mx, my, bx, y, bw, 18) && my >= cy && my < cy + ch;
      UiKit.card(g, skin, bx, y, bw, 18, on, over);
      g.fill(bx + 6, y + 6, bx + 14, y + 12, on ? GROUP_COLOR[i] : FAINT);
      g.text(font, label, bx + 18, y + 5, on ? skin.bright() : MUTED, false);
      int id = i;
      if (y >= cy - 9 && y < cy + ch - 9) hits.add(new Hit(bx, y, bw, 18, () -> bondOff ^= 1 << id));
      bx += bw + 3;
    }
    y += 24;
    // the maps and the list of visible bonds only change with a new page from the server or a filter, not every frame
    if (bondLinks != pages.links() || bondCardsSrc != pages.cards() || bondOuterSrc != pages.outer() || bondOffSeen != bondOff) {
      bondLinks = pages.links();
      bondCardsSrc = pages.cards();
      bondOuterSrc = pages.outer();
      bondOffSeen = bondOff;
      bondCards = new HashMap<>();
      for (var c : pages.cards()) bondCards.put(c.id(), c);
      bondOuter = new HashMap<>();
      for (var o : pages.outer()) bondOuter.put(o.id(), o);
      bondVis = new ArrayList<>();
      for (var k : pages.links()) {
        int grp = group(k.kind());
        if (grp >= 0 && (bondOff >> grp & 1) == 0) bondVis.add(k);
      }
    }
    var cards = bondCards;
    var outer = bondOuter;
    var vis = bondVis;
    if (vis.isEmpty()) {
      y = paragraph(g, pages.links().isEmpty() ? TC.s("You know of no bonds between them yet. They are learned by knowing people well: meet them, fight them, take them alive.") : TC.s("Every kind of bond is switched off."), cx, y, cw, FAINT);
      scrollMax = Math.max(0, y - top - ch + 12);
      return;
    }
    // who is on the graph, row by row: ranks from the top of the clan down, then the people of other clans, then the clans themselves
    int rows = Nemesis.MAX_RANK + 2;
    var byRow = new ArrayList<java.util.LinkedHashSet<String>>();
    for (int i = 0; i < rows; i++) byRow.add(new java.util.LinkedHashSet<>());
    for (var k : vis)
      for (var id : new String[] {k.a(), k.b()}) {
        var card = cards.get(id);
        var u = NemesisData.uuid(id);
        if (card != null) byRow.get(Nemesis.MAX_RANK - Math.clamp(card.rank(), 1, Nemesis.MAX_RANK)).add(id);
        else if (outer.containsKey(id)) byRow.get(Nemesis.MAX_RANK).add(id);
        else if (u != null && NemesisData.factionOf(u) >= 0) byRow.get(Nemesis.MAX_RANK + 1).add(id);
      }
    int most = 1;
    for (var r : byRow) most = Math.max(most, r.size());
    int labelW = cw >= 330 ? 74 : 0;
    int avail = cw - labelW - 4;
    int size = Math.clamp(avail / most - 4, 12, 20), gap = 17;
    var at = new HashMap<String, int[]>();
    int slot = 0;
    int[] slotRow = new int[rows];
    int gy = y;
    String over = "";
    for (int r = 0; r < rows; r++) {
      var ids = byRow.get(r);
      if (ids.isEmpty()) continue;
      int ry = gy + slot * (size + gap);
      slotRow[slot] = r;
      int n = ids.size();
      int per = Math.min(n, avail / (size + 4));
      int rowW = Math.max(0, per * (size + 4) - 4);
      int i = 0;
      // a row that is wider than the page shows the people with the strongest bonds, the others stay in the words below
      for (var id : ids) {
        if (i >= per) break;
        int x = cx + labelW + (avail - rowW) / 2 + i * (size + 4);
        at.put(id, new int[] {x, ry, slot});
        if (inside(mx, my, x, ry, size, size)) over = id;
        i++;
      }
      slot++;
    }
    int bottom = gy + slot * (size + gap);
    String focus = over.isEmpty() ? bondFocus : over;
    // the edges first, so the faces are on top of them
    int[] lanes = new int[slot + 1];
    var used = new HashMap<String, Integer>();
    for (var k : vis) {
      var pa = at.get(k.a());
      var pb = at.get(k.b());
      if (pa == null || pb == null) continue;
      boolean lit = focus.isEmpty() || focus.equals(k.a()) || focus.equals(k.b());
      int col = REL_COLOR[Math.clamp(k.kind(), 0, REL_COLOR.length - 1)];
      int paint = lit ? col : col & 0xffffff | 0x38000000, th = k.w() >= 70 && lit ? 2 : 1;
      var upper = pa[2] <= pb[2] ? pa : pb;
      var lower = upper == pa ? pb : pa;
      var uid = upper == pa ? k.a() : k.b();
      var lid = upper == pa ? k.b() : k.a();
      int offU = (used.merge(uid, 1, Integer::sum) % 3 - 1) * Math.max(2, size / 4), offL = (used.merge(lid, 1, Integer::sum) % 3 - 1) * Math.max(2, size / 4);
      int xu = upper[0] + size / 2 + offU, xl = lower[0] + size / 2 + offL;
      int gapTop = gy + upper[2] * (size + gap) + size;
      int laneY = gapTop + 3 + lanes[upper[2]]++ % 5 * 2;
      int yTo = gy + lower[2] * (size + gap) + (lower[2] == upper[2] ? size : 0);
      g.fill(Math.min(xu, xl), laneY, Math.max(xu, xl) + th, laneY + th, paint);
      g.fill(xu, gapTop, xu + th, laneY + th, paint);
      g.fill(xl, Math.min(laneY, yTo), xl + th, Math.max(laneY, yTo) + th, paint);
    }
    // the faces
    for (var e : at.entrySet()) {
      var id = e.getKey();
      int x = e.getValue()[0], ry = gy + e.getValue()[2] * (size + gap);
      var card = cards.get(id);
      boolean dim = !focus.isEmpty() && !focus.equals(id) && vis.stream().noneMatch(k -> focus.equals(k.a()) && id.equals(k.b()) || focus.equals(k.b()) && id.equals(k.a()));
      if (card != null) {
        seat(g, card, x, ry, size, color(pages.faction()), mx, my, () -> {
          DialogueClient.sound("journal.page", .5f, 1);
          bondFocus = id.equals(bondFocus) ? "" : id;
          selected = id;
        });
        if (dim) g.fill(x, ry, x + size, ry + size, 0x90060309);
        continue;
      }
      var o = outer.get(id);
      var u = NemesisData.uuid(id);
      int f = o != null ? o.faction() : u == null ? -1 : NemesisData.factionOf(u);
      boolean hot = id.equals(focus);
      UiKit.card(g, skin, x, ry, size, size, hot, false);
      if (o == null) g.fill(x + 1, ry + 1, x + size - 1, ry + size - 1, dim30(color(f)));
      g.fill(x + 2, ry + size - 2, x + size - 2, ry + size - 1, f >= 0 ? color(f) : MUTED);
      String glyph = o != null ? String.valueOf(o.rank()) : initial(Denizens.FACTIONS[Math.max(0, f)].title().getString());
      g.centeredText(font, Component.literal(glyph), x + size / 2, ry + (size - 8) / 2, dim ? FAINT : TEXT);
      if (inside(mx, my, x, ry, size, size)) {
        tip = new ArrayList<>();
        tip.add(Component.literal(nameOf(id, cards, outer)).withColor(f >= 0 ? color(f) & 0xffffff : TEXT & 0xffffff));
        tip.add(Component.literal(o != null ? TC.s("Of another clan: %s", Denizens.FACTIONS[f].title().getString()) : TC.s("A whole clan")).withColor(MUTED & 0xffffff));
      }
      hits.add(new Hit(x, ry, size, size, () -> bondFocus = id.equals(bondFocus) ? "" : id));
    }
    if (labelW > 0) {
      int bloc = WorldBrain.bloc(pages.faction());
      for (int s = 0; s < slot; s++) {
        int r = slotRow[s];
        var text = r < Nemesis.MAX_RANK ? Nemesis.rankName(bloc, Nemesis.MAX_RANK - r).getString() : r == Nemesis.MAX_RANK ? TC.s("Elsewhere") : TC.s("Clans");
        UiKit.shrunk(g, font, text, cx, gy + s * (size + gap) + (size - 8) / 2, labelW - 4, MUTED);
      }
    }
    y = bottom + 4;
    // the legend: what each colour is, for the kinds that are on the graph
    var seen = new java.util.TreeSet<Integer>();
    for (var k : vis) seen.add(k.kind());
    int lx = cx;
    for (int kind : seen) {
      String label = TC.s(Rel.of(kind).label);
      int lw = font.width(label) + 16;
      if (lx > cx && lx + lw > cx + cw) {
        lx = cx;
        y += 11;
      }
      g.fill(lx, y + 3, lx + 8, y + 5, REL_COLOR[Math.clamp(kind, 0, REL_COLOR.length - 1)]);
      g.text(font, label, lx + 11, y, MUTED, false);
      lx += lw + 6;
    }
    y += 16;
    // the words
    if (bondFocus.isEmpty()) y = head(g, TC.s("The bonds you know of"), cx, y, cw);
    else {
      y = head(g, TC.s("Bonds of %s", nameOf(bondFocus, cards, outer)), cx, y, cw);
      var card = cards.get(bondFocus);
      if (card != null) {
        button(g, mx, my, TC.s("Open the file"), cx, y, () -> {
          selected = card.id();
          tab = 1;
          scroll = 0;
        });
        y += 21;
      }
    }
    int shown = 0;
    for (var k : vis) {
      if (!bondFocus.isEmpty() && !bondFocus.equals(k.a()) && !bondFocus.equals(k.b())) continue;
      if (shown++ >= 40) break;
      int col = REL_COLOR[Math.clamp(k.kind(), 0, REL_COLOR.length - 1)];
      g.fill(cx, y + 3, cx + 5, y + 6, col);
      y = paragraph(g, TC.s(Rel.of(k.kind()).sentence, nameOf(k.a(), cards, outer), nameOf(k.b(), cards, outer)), cx + 9, y, cw - 16, TEXT) + 2;
    }
    if (shown == 0) y = paragraph(g, TC.s("Nothing you know of ties them to anyone."), cx, y, cw, FAINT);
    scrollMax = Math.max(0, y - top - ch + 12);
  }

  private static int dim30(int argb) {
    int r = (argb >> 16 & 255) * 30 / 100, g = (argb >> 8 & 255) * 30 / 100, b = (argb & 255) * 30 / 100;
    return 0xff000000 | r << 16 | g << 8 | b;
  }

  // ------------------------------------------------------------------ helpers

  private int paragraph(GuiGraphicsExtractor g, String text, int x, int y, int tw, int color) {
    for (FormattedCharSequence row : UiKit.split(font, text, Math.max(20, tw))) {
      if (y > cy - 10 && y < cy + ch) g.text(font, row, x, y, color, false);
      y += 10;
    }
    return y;
  }

  private static boolean inside(double mx, double my, int x, int y, int bw, int bh) {
    return mx >= x && mx < x + bw && my >= y && my < y + bh;
  }

  @Override
  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    if (event.button() == 0 && hoverWorld >= 0 && hoverWorld != 2) {
      UiKit.goWorld(hoverWorld);
      return true;
    }
    for (int i = hits.size() - 1; i >= 0; i--) {
      var hit = hits.get(i);
      if (inside(event.x(), event.y(), hit.x, hit.y, hit.w, hit.h)) {
        hit.run.run();
        return true;
      }
    }
    return super.mouseClicked(event, twice);
  }

  @Override
  public boolean mouseScrolled(double mx, double my, double sx, double sy) {
    scroll = Math.clamp(scroll - (int) (sy * 16), 0, Math.max(0, scrollMax));
    return true;
  }

  @Override
  public boolean keyPressed(KeyEvent e) {
    if (NemesisClient.CLANS.matches(e) || AtlasMod.MAP.matches(e)) {
      onClose();
      return true;
    }
    int k = e.key();
    if (k == GLFW.GLFW_KEY_LEFT || k == GLFW.GLFW_KEY_RIGHT) {
      tab = Math.floorMod(tab + (k == GLFW.GLFW_KEY_RIGHT ? 1 : -1), TABS.length);
      scroll = 0;
      return true;
    }
    if (k == GLFW.GLFW_KEY_UP || k == GLFW.GLFW_KEY_DOWN) {
      int n = Denizens.FACTIONS.length;
      ask(Ask.REFRESH, Math.floorMod(pages.faction() + (k == GLFW.GLFW_KEY_DOWN ? 1 : -1), n), "");
      return true;
    }
    return super.keyPressed(e);
  }
}
