package br.noctis;

import br.noctis.DialogueNet.Entry;
import br.noctis.DialogueNet.Journal;
import br.noctis.DialogueNet.JournalAct;
import br.noctis.Quest.State;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;

/**
 * The Journal (docs/DIALOGUE.md section 6): the player's quests in three tabs and the choices that stayed with them in a fourth.
 * A quest shows its story, objectives with their counters, who gave it, what it pays and how long is left; a live one can be pinned
 * to the HUD or abandoned, the latter only after a confirmation.
 */
final class JournalScreen extends Screen {
  private static final int TEXT = 0xffe8dccf, MUTED = 0xffac91a2, GOLD = 0xffe3ad66, GREEN = 0xff9cdeb2, RED = 0xffff8d8d;
  private static final String[] TABS = {T.n("Active"), T.n("Ready"), T.n("Finished"), T.n("Choices"), T.n("Compact")};

  private record Para(FormattedCharSequence text, int color, int indent, int gap, int bar, int of) {}

  Journal data;
  int tab;
  String selected = "";
  private int pact = 1;
  private int x0, y0, w, h, listW, bodyY, bodyH, rx, rw;
  private int listScroll, listMax, textScroll, textMax;
  private boolean asking;
  private final List<Para> detail = new ArrayList<>();
  private boolean opened;

  JournalScreen(Journal data) {
    super(Component.literal(""));
    this.data = data;
    if (count(0) == 0 && count(1) > 0) tab = 1;
  }

  void update(Journal next) {
    if (next.entries().size() > data.entries().size() || next.made().size() > data.made().size()) DialogueClient.sound("journal.ink", .45f, 1);
    data = next;
    asking = false;
    if (width > 0) layout();
  }

  @Override
  public boolean isPauseScreen() {
    return false;
  }

  @Override
  public boolean isInGameUi() {
    return true;
  }

  private static int tabOf(Entry e) {
    var s = State.values()[Math.clamp(e.state(), 0, State.values().length - 1)];
    return s == State.READY ? 1 : s.finished() ? 2 : 0;
  }

  /** The tabs that are one column of text and not a list of quests. */
  private boolean text() {
    return tab >= 3;
  }

  private int count(int t) {
    if (t == 3) return data.made().size();
    if (t == 4) {
      int won = 0;
      for (var c : data.compact()) if (c.how() != 0 && c.how() < 4) won++;
      return won;
    }
    int n = 0;
    for (var e : data.entries()) if (tabOf(e) == t) n++;
    return n;
  }

  /** The lists below are rebuilt only when the journal data, the tab or the Atlas state changed (they were rebuilt, and the quests sorted, on every call, several times a frame). */
  private Object cacheData;
  private int cacheTab = -1, cacheRev = -1;
  private List<Entry> cacheShown = List.of();
  private List<Row> cacheRows = List.of();

  private void fresh() {
    if (cacheData == data && cacheTab == tab && cacheRev == AtlasClient.rev()) return;
    cacheData = data;
    cacheTab = tab;
    cacheRev = AtlasClient.rev();
    cacheShown = build();
    var out = new ArrayList<Row>();
    int last = -1;
    for (var e : cacheShown) {
      if (tab < 2 && groupOf(e) != last) {
        last = groupOf(e);
        out.add(new Row(null, TC.s(Atlas.Group.values()[last].label)));
      }
      out.add(new Row(e, null));
    }
    cacheRows = out;
  }

  private List<Entry> shown() {
    fresh();
    return cacheShown;
  }

  private List<Entry> build() {
    var out = new ArrayList<Entry>();
    for (var e : data.entries()) if (tabOf(e) == tab) out.add(e);
    // ATLAS: live quests are listed by kind (main story, pact, faction work, Nemesis, other), newest first inside a kind
    if (tab < 2) out.sort(java.util.Comparator.comparingInt(e -> groupOf(e)));
    return out;
  }

  private static int groupOf(Entry e) {
    int g = AtlasClient.group(e.id());
    return g < 0 ? Atlas.Group.OTHER.ordinal() : g;
  }

  /** One row of the list: a quest, or the header of a kind. */
  private record Row(Entry entry, String header) {
    int height() {
      return entry == null ? 13 : 26;
    }
  }

  private List<Row> rows() {
    fresh();
    return cacheRows;
  }

  private int rowsHeight() {
    int total = 0;
    for (var r : rows()) total += r.height();
    return total;
  }

  private Entry current() {
    var list = shown();
    for (var e : list) if (e.id().equals(selected)) return e;
    return list.isEmpty() ? null : list.getFirst();
  }

  @Override
  protected void init() {
    pact = NoctisClient.current == null ? 1 : Math.max(1, NoctisClient.current.path());
    layout();
    if (!opened) {
      opened = true;
      DialogueClient.sound("journal.page", .5f, 1);
    }
  }

  private void layout() {
    w = Math.min(width - 12, 470);
    h = Math.min(height - 12, 290);
    x0 = (width - w) / 2;
    y0 = (height - h) / 2;
    bodyY = y0 + 48;
    bodyH = h - 48 - 12;
    listW = text() ? 0 : Math.clamp(w * 35 / 100, 104, 160);
    rx = x0 + 12 + (listW > 0 ? listW + 10 : 0);
    rw = x0 + w - 14 - rx;
    var list = shown();
    listMax = Math.max(0, rowsHeight() - bodyH);
    listScroll = Math.min(listScroll, listMax);
    detail.clear();
    if (tab == 3) choices();
    else if (tab == 4) compact();
    else {
      var e = current();
      if (e != null) {
        selected = e.id();
        quest(e);
      }
    }
    int total = 0;
    for (var p : detail) total += 10 + p.gap;
    textMax = Math.max(0, total - viewH());
    textScroll = Math.min(textScroll, textMax);
  }

  private int viewH() {
    var e = text() ? null : current();
    return bodyH - (e != null && live(e) ? 26 : 0);
  }

  private static boolean live(Entry e) {
    return tabOf(e) < 2;
  }

  private void add(String text, int color, int indent, int gap) {
    if (text.isBlank()) return;
    boolean first = true;
    for (var line : font.split(Component.literal(text), rw - indent)) {
      detail.add(new Para(line, color, indent, first ? gap : 0, -1, 0));
      first = false;
    }
  }

  private void quest(Entry e) {
    var slots = e.slots();
    add(TextFill.fill(e.title(), slots), GOLD, 0, 0);
    String from = TC.s("Given by %s", TextFill.fill(e.giver(), slots));
    String faction = TextFill.fill(e.faction(), slots);
    add(faction.isBlank() ? from : from + "  ·  " + faction, MUTED, 0, 2);
    var meta = TC.s("Tier %s", e.tier());
    String danger = TextFill.fill(e.danger(), slots);
    if (!danger.isBlank()) meta += "  ·  " + danger;
    if (live(e)) meta += "  ·  " + (e.ticksLeft() < 0 ? TC.s("No deadline") : TextFill.time(e.ticksLeft()));
    add(meta, MUTED, 0, 0);
    if (!live(e)) add(TextFill.fill(e.outcome(), slots), e.state() == State.COMPLETED.ordinal() ? GREEN : RED, 0, 6);
    add(TextFill.fill(e.story(), slots), TEXT, 0, 6);
    add(TC.s("Objectives"), GOLD, 0, 8);
    for (var g : e.goals()) {
      boolean done = g.progress() >= g.goal();
      String text = TextFill.fill(g.text(), slots);
      if (g.goal() > 1) text += "  (" + g.progress() + "/" + g.goal() + ")";
      add((done ? "✔ " : "• ") + text, done ? GREEN : g.active() ? TEXT : MUTED, 4, 3);
      if (g.goal() > 1 && !done && g.active()) detail.add(new Para(null, 0, 4, -3, g.progress(), g.goal()));
    }
    add(TC.s("Reward"), GOLD, 0, 8);
    add(TextFill.fill(e.reward(), slots), TEXT, 4, 3);
    if (!e.choices().isEmpty()) {
      add(TC.s("Your choices"), GOLD, 0, 8);
      for (var c : e.choices()) add("• " + TextFill.fill(c, slots), TEXT, 4, 3);
    }
  }

  private void choices() {
    add(TC.s("Conscience: %s", TextFill.fill(data.conscienceName(), java.util.Map.of())), GOLD, 0, 0);
    if (data.made().isEmpty()) add(TC.s("You have not made a choice that mattered yet."), MUTED, 0, 8);
    for (var m : data.made()) {
      add(TC.s("Day %s", m.day()) + "  ·  " + (m.weight() == 2 ? TC.s("Defining") : TC.s("Major")), m.weight() == 2 ? RED : MUTED, 0, 8);
      add(TextFill.fill(m.text(), java.util.Map.of()), TEXT, 6, 0);
      add(TextFill.fill(m.outcome(), java.util.Map.of()), MUTED, 6, 0);
    }
  }

  /** The Compact: one chapter for each Elder of the player's pact, and what is known of the road to each Tessera. */
  private void compact() {
    if (data.compact().isEmpty()) add(TC.s("Bind a pact, and the Hall will tell you whose heir you are."), MUTED, 0, 0);
    for (var c : data.compact()) {
      if (c.how() >= 4) {
        // a thread of the story: its blurb, the steps done and the one in front of the player
        add(TextFill.fill(c.name(), java.util.Map.of()), c.how() == 5 ? GREEN : GOLD, 0, 10);
        add(TextFill.fill(c.state(), java.util.Map.of()), MUTED, 6, 1);
        for (var l : c.lines()) {
          var text = TextFill.fill(l, java.util.Map.of());
          add(text, text.startsWith("✔") ? MUTED : text.startsWith(">") ? TEXT : MUTED, 6, 2);
        }
        continue;
      }
      String how = switch (c.how()) {
        case 1 -> TC.s("Tessera: Slain");
        case 2 -> TC.s("Tessera: Stolen");
        case 3 -> TC.s("Tessera: Given");
        default -> TC.s("No Tessera");
      };
      add(TextFill.fill(c.name(), java.util.Map.of()) + "  ·  " + how, c.how() == 0 ? GOLD : c.how() == 1 ? RED : c.how() == 2 ? MUTED : GREEN, 0, 10);
      add(TextFill.fill(c.state(), java.util.Map.of()), MUTED, 6, 1);
      for (var l : c.lines()) add("• " + TextFill.fill(l, java.util.Map.of()), TEXT, 6, 2);
    }
  }

  @Override
  public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
    g.fill(0, 0, width, height, 0x90080510);
  }

  private int tabW() {
    return (w - 24 - 3 * (TABS.length - 1)) / TABS.length;
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    UiKit.panel(g, pact, 0, x0, y0, w, h);
    g.centeredText(font, Component.literal(TC.s("Journal")), x0 + w / 2, y0 + 10, GOLD);
    int tw = tabW();
    for (int i = 0; i < TABS.length; i++) {
      int tx = x0 + 12 + i * (tw + 3);
      boolean over = !asking && over(mx, my, tx, y0 + 24, tw, 18);
      UiKit.panel(g, pact, i == tab ? 1 : over ? 0 : 2, tx, y0 + 24, tw, 18);
      String label = TC.s(TABS[i]);
      int n = count(i);
      if (n > 0 && font.width(label + " " + n) <= tw - 8) label += " " + n;
      g.centeredText(font, Component.literal(UiKit.fit(font, label, tw - 8)), tx + tw / 2, y0 + 29, i == tab || over ? 0xffffe5b4 : MUTED);
    }
    if (!text()) list(g, mx, my);
    var e = text() ? null : current();
    if (!text() && e == null) {
      String empty = tab == 0 ? TC.s("No quests yet. Speak to the people of a faction and ask them for work.") : tab == 1 ? TC.s("Nothing is waiting to be turned in.") : TC.s("Nothing finished yet.");
      int y = bodyY + 20;
      for (var line : font.split(Component.literal(empty), rw - 8)) {
        g.text(font, line, rx + (rw - font.width(line)) / 2, y, MUTED, false);
        y += 10;
      }
    }
    int vh = viewH();
    g.enableScissor(rx, bodyY, rx + rw, bodyY + vh);
    int y = bodyY - textScroll;
    for (var p : detail) {
      y += p.gap;
      if (p.text != null) g.text(font, p.text, rx + p.indent, y, p.color, false);
      else {
        int bw = Math.min(120, rw - 20);
        g.fill(rx + 14, y + 2, rx + 14 + bw, y + 6, 0xff120c16);
        g.fill(rx + 14, y + 2, rx + 14 + bw * p.bar / Math.max(1, p.of), y + 6, GOLD);
      }
      y += 10;
    }
    g.disableScissor();
    UiKit.scrollbar(g, rx + rw + 3, bodyY, vh, textScroll, textMax, vh);
    if (e != null && live(e)) {
      int bw = Math.min(112, (rw - 6) / 2), by = bodyY + bodyH - 20;
      button(g, AtlasClient.followed(e.id()) ? TC.s("Stop following") : TC.s("Follow"), rx + rw - bw * 2 - 6, by, bw, !asking && over(mx, my, rx + rw - bw * 2 - 6, by, bw, 20));
      button(g, TC.s("Abandon"), rx + rw - bw, by, bw, !asking && over(mx, my, rx + rw - bw, by, bw, 20));
    }
    if (asking && e != null) ask(g, mx, my, e);
  }

  private void list(GuiGraphicsExtractor g, int mx, int my) {
    int lx = x0 + 12;
    g.enableScissor(lx, bodyY, lx + listW, bodyY + bodyH);
    int y = bodyY - listScroll;
    for (var r : rows()) {
      if (r.entry() == null) {
        g.text(font, UiKit.fit(font, r.header(), listW - 4), lx + 3, y + 3, GOLD, false);
        g.fill(lx + 3, y + 11, lx + listW - 3, y + 12, 0x40e3ad66);
        y += r.height();
        continue;
      }
      var e = r.entry();
      boolean sel = e.id().equals(selected), over = !asking && over(mx, my, lx, Math.max(y, bodyY), listW, 24) && my < bodyY + bodyH;
      UiKit.panel(g, pact, sel ? 1 : over ? 0 : 2, lx, y, listW, 24);
      boolean followed = AtlasClient.followed(e.id());
      g.text(font, UiKit.fit(font, TextFill.fill(e.title(), e.slots()), listW - (followed ? 22 : 14)), lx + 7, y + 4, sel ? 0xffffe5b4 : TEXT, false);
      if (followed) g.text(font, "◆", lx + listW - 13, y + 4, GOLD, false);
      g.text(font, UiKit.fit(font, TextFill.fill(e.giver(), e.slots()), listW - 14), lx + 7, y + 14, MUTED, false);
      y += r.height();
    }
    g.disableScissor();
    UiKit.scrollbar(g, lx + listW + 3, bodyY, bodyH, listScroll, listMax, bodyH);
  }

  private void ask(GuiGraphicsExtractor g, int mx, int my, Entry e) {
    g.fill(x0, y0, x0 + w, y0 + h, 0xb0050308);
    int bw = Math.min(w - 16, 280);
    var title = font.split(Component.literal(TC.s("Abandon \"%s\"?", TextFill.fill(e.title(), e.slots()))), bw - 28);
    var body = font.split(Component.literal(TC.s("Its progress is lost, and whoever gave it will remember that you walked away.")), bw - 28);
    int bh = 14 + title.size() * 10 + 8 + body.size() * 10 + 40;
    int bx = x0 + (w - bw) / 2, by = y0 + (h - bh) / 2;
    UiKit.panel(g, pact, 1, bx, by, bw, bh);
    int y = by + 12;
    for (var line : title) {
      g.text(font, line, bx + 14, y, RED, false);
      y += 10;
    }
    y += 8;
    for (var line : body) {
      g.text(font, line, bx + 14, y, TEXT, false);
      y += 10;
    }
    int btn = (bw - 36) / 2, yy = by + bh - 28;
    button(g, TC.s("Keep it"), bx + 12, yy, btn, over(mx, my, bx + 12, yy, btn, 20));
    button(g, TC.s("Abandon"), bx + 24 + btn, yy, btn, over(mx, my, bx + 24 + btn, yy, btn, 20));
  }

  private int[] askButtons(Entry e) {
    int bw = Math.min(w - 16, 280);
    int lines = font.split(Component.literal(TC.s("Abandon \"%s\"?", TextFill.fill(e.title(), e.slots()))), bw - 28).size() + font.split(Component.literal(TC.s("Its progress is lost, and whoever gave it will remember that you walked away.")), bw - 28).size();
    int bh = 14 + lines * 10 + 8 + 40;
    int bx = x0 + (w - bw) / 2, by = y0 + (h - bh) / 2;
    return new int[] {bx, by + bh - 28, (bw - 36) / 2};
  }

  private void button(GuiGraphicsExtractor g, String label, int x, int y, int bw, boolean hot) {
    UiKit.panel(g, pact, hot ? 1 : 2, x, y, bw, 20);
    g.centeredText(font, Component.literal(UiKit.fit(font, label, bw - 10)), x + bw / 2, y + 6, hot ? 0xffffe5b4 : MUTED);
  }

  private static boolean over(double mx, double my, int x, int y, int bw, int bh) {
    return mx >= x && mx < x + bw && my >= y && my < y + bh;
  }

  void select(int t) {
    if (t == tab) return;
    tab = t;
    selected = "";
    listScroll = textScroll = 0;
    DialogueClient.sound("journal.page", .5f, 1);
    layout();
  }

  void askAbandon() {
    var e = current();
    if (e != null && live(e)) asking = true;
  }

  private void act(int action, Entry e) {
    ClientPacketDistributor.sendToServer(new JournalAct(action, e.id()));
  }

  @Override
  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    if (event.button() != 0) return true;
    double mx = event.x(), my = event.y();
    var e = text() ? null : current();
    if (asking && e != null) {
      var b = askButtons(e);
      if (over(mx, my, b[0] + 12, b[1], b[2], 20)) asking = false;
      else if (over(mx, my, b[0] + 24 + b[2], b[1], b[2], 20)) {
        asking = false;
        act(JournalAct.ABANDON, e);
      }
      return true;
    }
    int tw = tabW();
    for (int i = 0; i < TABS.length; i++)
      if (over(mx, my, x0 + 12 + i * (tw + 3), y0 + 24, tw, 18)) {
        select(i);
        return true;
      }
    if (!text() && over(mx, my, x0 + 12, bodyY, listW, bodyH)) {
      int at = (int) (my - bodyY + listScroll), top = 0;
      for (var r : rows()) {
        if (at >= top && at < top + r.height()) {
          if (r.entry() != null && !r.entry().id().equals(selected)) {
            selected = r.entry().id();
            textScroll = 0;
            DialogueClient.sound("journal.page", .5f, 1);
            layout();
          }
          break;
        }
        top += r.height();
      }
      return true;
    }
    if (e != null && live(e)) {
      int bw = Math.min(112, (rw - 6) / 2), by = bodyY + bodyH - 20;
      if (over(mx, my, rx + rw - bw * 2 - 6, by, bw, 20)) act(JournalAct.PIN, e);
      else if (over(mx, my, rx + rw - bw, by, bw, 20)) asking = true;
    }
    return true;
  }

  @Override
  public boolean mouseScrolled(double mx, double my, double sx, double sy) {
    int by = (int) Math.round(-sy * 12);
    if (!text() && mx < rx - 4) listScroll = Math.clamp(listScroll + by, 0, listMax);
    else textScroll = Math.clamp(textScroll + by, 0, textMax);
    return true;
  }

  @Override
  public boolean keyPressed(KeyEvent e) {
    int k = e.key();
    if (asking) {
      if (k == 256) asking = false;
      return true;
    }
    if (k == 256 || DialogueClient.JOURNAL.matches(e)) {
      Minecraft.getInstance().setScreen(null);
      return true;
    }
    if (k == 263 || k == 262) {
      select(Math.floorMod(tab + (k == 262 ? 1 : -1), TABS.length));
      return true;
    }
    if ((k == 264 || k == 265) && !text()) {
      var list = shown();
      if (!list.isEmpty()) {
        int i = Math.max(0, list.indexOf(current()));
        selected = list.get(Math.floorMod(i + (k == 264 ? 1 : -1), list.size())).id();
        textScroll = 0;
        DialogueClient.sound("journal.page", .5f, 1);
        layout();
      }
      return true;
    }
    return super.keyPressed(e);
  }
}
