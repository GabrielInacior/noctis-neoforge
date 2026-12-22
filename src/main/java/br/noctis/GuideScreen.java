package br.noctis;

import static br.noctis.GuideBlocks.*;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.CharacterEvent;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;

/**
 * The Noctis Guide: a full-screen encyclopedia (docs/GUIDE.md). A tree of categories on the left,
 * the open page on the right, a search box over every page, eight bookmarks and the pages read
 * most recently. Pages are data (see {@link Guide}); this class only frames, navigates and scrolls.
 */
final class GuideScreen extends Screen {
  // The Guide is shared by every pact, so its ink is the neutral palette; its window takes the reader's material.
  static final int GOLD = Skin.MORTAL.accent(), PALE = Skin.MORTAL.bright(), MUTED = Skin.MORTAL.muted(), TEXT = Skin.MORTAL.text();
  static GuideState state;
  static String remembered = "";

  final int pact;
  String pageId;
  final Deque<String> back = new ArrayDeque<>(), forward = new ArrayDeque<>();
  final Set<String> open = new HashSet<>();
  EditBox search;
  int margin = 6, headH = 24, treeW, left, top, right, bottom, cx, cw, viewTop, viewBottom, textX, textW;
  int scroll, treeScroll, ticks, noticeUntil;
  float time;
  int hoverNav = -1;
  String notice = "";

  // The laid-out page, cached per page, width and language.
  record Laid(String page, int width, String lang, List<Elem> elems, int[] ys, int total, boolean locked) {}

  Laid laid;
  List<String> results;
  String resultsFor = "";
  Map<String, String> haystack;
  String haystackLang = "";
  final List<int[]> treeHit = new ArrayList<>();
  final List<String> treeTarget = new ArrayList<>();
  final Ctx ctx = new Ctx();

  /** True only when the reader came from the pact menu's tabs; the book in hand carries no way to other menus. */
  private boolean hub;

  /** The bar shows when a search box of a usable width still fits beside it. */
  private boolean navFits() {
    return width >= UiKit.navWidth(font) + 100;
  }

  static void openFromHub() {
    open(null);
    if (Minecraft.getInstance().screen instanceof GuideScreen g) {
      g.hub = true;
      g.rebuildWidgets();
    }
  }

  GuideScreen(int pact, String page) {
    super(T.tr("Noctis Guide"));
    this.pact = pact;
    this.pageId = page;
  }

  /** Opens the guide. {@code book} is the pact of the Codex used (0 for the Atlas), or null to resume where the player left off. */
  static void open(Integer book) {
    var mc = Minecraft.getInstance();
    if (state == null || mc.player == null) state = GuideState.load();
    var idx = Guide.index();
    String page;
    int pact = NoctisClient.current == null || NoctisClient.current.path() == 0 ? 1 : NoctisClient.current.path();
    if (book == null) page = state.last.isEmpty() ? idx.start[0] : state.last;
    else if (book > 0) {
      page = idx.start[book];
      pact = book;
    } else page = state.last.isEmpty() ? idx.start[0] : state.last;
    if (!idx.pages.containsKey(page)) page = idx.pages.isEmpty() ? "" : idx.pages.keySet().iterator().next();
    NoctisClient.command("guide");
    mc.setScreen(new GuideScreen(pact, page));
  }

  static void openPage(String page) {
    var mc = Minecraft.getInstance();
    if (mc.screen instanceof GuideScreen g) g.go(page, true);
    else {
      if (state == null) state = GuideState.load();
      state.last = page;
      open(null);
    }
  }

  public boolean isPauseScreen() {
    return false;
  }

  // ------------------------------------------------------------------------------------- layout

  @Override
  protected void init() {
    treeW = Math.clamp(width * 3 / 10, 128, 200);
    // One frame around the whole book; everything inside it sits on the page without further borders.
    left = margin + 10;
    top = margin + 8;
    right = width - margin - 10;
    bottom = height - margin - 8;
    cx = left + treeW + 8;
    cw = right - cx;
    viewTop = top + headH + 8 + 22;
    viewBottom = bottom - 22;
    textX = cx + 12;
    textW = Math.min(cw - 12 - 12 - 6, 440);
    textX = cx + 12 + Math.max(0, (cw - 24 - 6 - textW) / 2);
    String old = search == null ? "" : search.getValue();
    int sx = left + 8 + (width >= 560 ? font.width(TC.s("Noctis Guide")) + 22 : 0);
    int navW = hub && navFits() ? UiKit.navWidth(font) + 8 : 0;
    int sw = Math.clamp(right - navW - 10 - sx, 80, 220);
    search = new EditBox(font, sx + 4, top + 9, sw - 8, 10, Component.literal(TC.s("Search the Guide")));
    search.setBordered(false);
    search.setMaxLength(48);
    search.setHint(Component.literal(TC.s("Search the Guide")).withStyle(EditBox.SEARCH_HINT_STYLE));
    search.setValue(old);
    search.setResponder(v -> {
      treeScroll = 0;
      results = null;
    });
    addRenderableWidget(search);
    searchX = sx;
    searchW = sw;
    laid = null;
    if (state == null) state = GuideState.load();
    if (pageId != null && !pageId.isEmpty()) {
      var h = Guide.index().pages.get(pageId);
      if (h != null) open.add(h.category());
    }
    if (!visited) {
      visited = true;
      go(pageId, false);
    }
  }

  int searchX, searchW;
  boolean visited;

  Guide.Header header() {
    return Guide.index().pages.get(pageId);
  }

  private List<Guide.Header> ordered;
  private Object orderedFor;
  private java.util.Map<String, Integer> orderAt;

  /** Every page in reading order. Built once per index: the footer and the page keys asked for it, and rebuilt the whole list, every frame. */
  List<Guide.Header> order() {
    var idx = Guide.index();
    if (ordered == null || orderedFor != idx) {
      var list = new ArrayList<Guide.Header>();
      var at = new HashMap<String, Integer>();
      for (var c : idx.categories) for (var p : c.pages()) {
        at.put(p.id(), list.size());
        list.add(p);
      }
      ordered = list;
      orderAt = at;
      orderedFor = idx;
    }
    return ordered;
  }

  /** Where a page is in reading order, or the size of the list when it is not there. */
  int orderOf(String id) {
    var list = order();
    return orderAt.getOrDefault(id, list.size());
  }

  boolean unlocked(Guide.Header h) {
    var mc = Minecraft.getInstance();
    if (h.unlock() <= 0 || (mc.player != null && mc.player.isCreative())) return true;
    return (Guide.progress == null ? 0 : Guide.progress.level()) >= h.unlock();
  }

  /** Moves to a page. {@code record} adds the previous one to the history. */
  void go(String id, boolean record) {
    if (id == null || id.isEmpty()) return;
    if (id.startsWith("cat:")) {
      open.add(id.substring(4));
      return;
    }
    var h = Guide.index().pages.get(id);
    if (h == null) return;
    if (record && pageId != null && !pageId.equals(id)) {
      back.push(pageId);
      forward.clear();
    }
    pageId = id;
    scroll = 0;
    laid = null;
    open.add(h.category());
    remembered = id;
    if (state != null) state.visit(id);
  }

  void step(int delta) {
    var list = order();
    int i = orderOf(pageId);
    int n = i + delta;
    if (n >= 0 && n < list.size()) go(list.get(n).id(), true);
  }

  Laid laid() {
    var mc = Minecraft.getInstance();
    String lang = mc.getLanguageManager().getSelected();
    var h = header();
    if (h == null) return new Laid("", textW, lang, List.of(), new int[0], 0, false);
    if (laid != null && laid.page().equals(h.id()) && laid.width() == textW && laid.lang().equals(lang)) return laid;
    var elems = new ArrayList<Elem>();
    boolean locked = !unlocked(h);
    elems.add(new TitleElem(h, textW));
    if (locked) elems.add(new LockElem(h, textW));
    else {
      var page = Guide.page(h.id());
      if (page != null) elems.addAll(GuideBlocks.build(h, page, textW, font));
      else elems.add(new Note(font, textW, "Missing page " + h.id()));
      if (!h.see().isEmpty()) {
        elems.add(new GuideBlocks.Heading(font, textW, TC.s("See also"), 0));
        for (var s : h.see()) elems.add(new GuideBlocks.Card(font, textW, s, true));
      }
    }
    int[] ys = new int[elems.size()];
    int y = 0;
    for (int i = 0; i < elems.size(); i++) {
      ys[i] = y;
      y += elems.get(i).h;
    }
    laid = new Laid(h.id(), textW, lang, elems, ys, y + 12, locked);
    return laid;
  }

  /** Title, summary and optional banner of a page. */
  final class TitleElem extends Elem {
    final Guide.Header header;
    final List<net.minecraft.util.FormattedCharSequence> sum;
    final String cat;

    TitleElem(Guide.Header header, int w) {
      this.header = header;
      sum = GuideBlocks.wrap(font, Guide.summary(header), w, MUTED);
      cat = Guide.title(Guide.index().categories.stream().filter(c -> c.id().equals(header.category())).findFirst().orElseThrow());
      h = 14 + 24 + sum.size() * 10 + 10;
    }

    void draw(Ctx c, int x, int y, int w) {
      c.g.text(c.font, cat.toUpperCase(Locale.ROOT), x, y + 2, MUTED, false);
      c.g.fakeItem(stack(header.icon()), x + w - 16, y + 2);
      c.g.pose().pushMatrix();
      c.g.pose().translate(x, y + 14);
      c.g.pose().scale(1.5f, 1.5f);
      c.g.text(c.font, Component.literal(Guide.title(header)).withStyle(Style.EMPTY.withBold(true).withColor(GOLD)), 0, 0, 0xffffffff, false);
      c.g.pose().popMatrix();
      for (int i = 0; i < sum.size(); i++) c.g.text(c.font, sum.get(i), x, y + 14 + 22 + i * 10, MUTED, false);
      UiKit.rule(c.g, Skin.of(c.pact), x, y + h - 4, w);
    }
  }

  final class LockElem extends Elem {
    final List<net.minecraft.util.FormattedCharSequence> lines;

    LockElem(Guide.Header header, int w) {
      lines = GuideBlocks.wrap(font, TC.s("This page unlocks at Blood Level %s. Keep hunting: the Guide opens a chapter when you are ready for it.", header.unlock()), w - 40, TEXT);
      h = 60 + lines.size() * 10;
    }

    void draw(Ctx c, int x, int y, int w) {
      UiKit.well(c.g, Skin.of(c.pact), x, y + 8, w, h - 12);
      c.g.centeredText(c.font, Component.literal(TC.s("Locked")), x + w / 2, y + 22, RED);
      for (int i = 0; i < lines.size(); i++) c.g.centeredText(c.font, lines.get(i), x + w / 2, y + 38 + i * 10, TEXT);
    }
  }

  // -------------------------------------------------------------------------------------- search

  private java.util.Iterator<Guide.Header> haystackNext;

  /**
   * The text of every page, lower-cased, for the search. Reading all 249 pages is some 15 ms and 14 MB, which was paid inside the frame of the
   * first key typed. It is now read a little each frame while the book is open (about a millisecond a frame), and a search that comes before it
   * is done reads the rest at once.
   */
  void ensureHaystack() {
    warmHaystack(Long.MAX_VALUE);
  }

  void warmHaystack(long budgetNanos) {
    String lang = Minecraft.getInstance().getLanguageManager().getSelected();
    if (haystack == null || !lang.equals(haystackLang)) {
      haystack = new HashMap<>();
      haystackLang = lang;
      haystackNext = Guide.index().pages.values().iterator();
      results = null;
    }
    if (haystackNext == null) return;
    long end = budgetNanos == Long.MAX_VALUE ? Long.MAX_VALUE : System.nanoTime() + budgetNanos;
    while (haystackNext.hasNext()) {
      var h = haystackNext.next();
      var sb = new StringBuilder(Guide.title(h)).append(' ').append(Guide.summary(h)).append(' ');
      var page = Guide.page(h.id());
      if (page != null)
        for (var b : page.blocks()) sb.append(GuideBlocks.searchText(h.id(), b)).append(' ');
      haystack.put(h.id(), sb.toString().toLowerCase(Locale.ROOT));
      if (System.nanoTime() >= end) return;
    }
    haystackNext = null;
    results = null;
  }

  List<String> results() {
    String q = search.getValue().trim().toLowerCase(Locale.ROOT);
    if (q.isEmpty()) return List.of();
    if (results != null && q.equals(resultsFor)) return results;
    ensureHaystack();
    var words = q.split("\\s+");
    var scored = new ArrayList<Map.Entry<String, Integer>>();
    for (var h : Guide.index().pages.values()) {
      String title = Guide.title(h).toLowerCase(Locale.ROOT), text = haystack.getOrDefault(h.id(), "");
      int score = 0;
      boolean all = true;
      for (var w : words) {
        int s = 0;
        if (title.equals(w)) s += 120;
        else if (title.startsWith(w)) s += 80;
        else if (title.contains(w)) s += 50;
        if (text.contains(w)) s += 10 + Math.min(10, count(text, w));
        if (s == 0) all = false;
        score += s;
      }
      if (all && score > 0) scored.add(Map.entry(h.id(), score));
    }
    scored.sort((a, b) -> b.getValue() - a.getValue());
    var out = new ArrayList<String>();
    for (var e : scored) if (out.size() < 80) out.add(e.getKey());
    results = out;
    resultsFor = q;
    return out;
  }

  static int count(String text, String w) {
    int n = 0, i = 0;
    while (n < 10 && (i = text.indexOf(w, i)) >= 0) {
      n++;
      i += w.length();
    }
    return n;
  }

  String snippet(String id) {
    String q = search.getValue().trim().toLowerCase(Locale.ROOT);
    String text = haystack.getOrDefault(id, "");
    String w = q.split("\\s+")[0];
    int at = text.indexOf(w);
    if (at < 0) return Guide.summary(Guide.index().pages.get(id));
    int from = Math.max(0, at - 18);
    return (from > 0 ? "..." : "") + text.substring(from, Math.min(text.length(), from + 60));
  }

  // -------------------------------------------------------------------------------------- render

  @Override
  public void tick() {
    ticks++;
    super.tick();
  }

  @Override
  public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
    NightFrame.draw(g, width, height, pact);
    UiKit.shade(g, width, height);
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    time = ticks + delta;
    warmHaystack(1_000_000L);
    extractBackground(g, mx, my, delta);
    ctx.g = g;
    ctx.font = font;
    ctx.mx = mx;
    ctx.my = my;
    ctx.pact = pact;
    ctx.time = time;
    ctx.progress = Guide.progress;
    ctx.tip = null;
    ctx.cursorLink = null;
    drawHeader(g, mx, my);
    drawTree(g, mx, my);
    drawContent(g, mx, my);
    super.extractRenderState(g, mx, my, delta);
    if (ctx.tip != null) g.setTooltipForNextFrame(font, ctx.tip, mx, my);
  }

  /** The book itself: one window, the contents recessed on the left, the page on the pane beside it. */
  void drawBook(GuiGraphicsExtractor g) {
    var skin = Skin.of(pact);
    UiKit.window(g, skin, margin, margin, width - 2 * margin, height - 2 * margin);
    int y0 = top + headH + 2, y1 = bottom + 2;
    UiKit.well(g, skin, left - 2, y0, treeW + 4, y1 - y0);
    UiKit.pane(g, skin, cx - 3, y0, right + 2 - (cx - 3), y1 - y0);
  }

  /** A text link in place of a framed button: coloured text, brighter under the mouse, no box. Returns whether the mouse is over it. */
  boolean link(GuiGraphicsExtractor g, String label, int x, int y, int w, boolean right, boolean enabled, int mx, int my) {
    int tw = font.width(label), x0 = right ? x + w - tw : x;
    boolean over = enabled && mx >= x0 - 2 && mx < x0 + tw + 2 && my >= y - 2 && my < y + 11;
    var skin = Skin.of(pact);
    g.text(font, label, x0, y, over ? skin.bright() : enabled ? skin.accent() : skin.faint(), false);
    if (over) g.fill(x0, y + 9, x0 + tw, y + 10, skin.metal());
    return over;
  }

  void drawHeader(GuiGraphicsExtractor g, int mx, int my) {
    drawBook(g);
    if (width >= 560) g.text(font, Component.literal(TC.s("Noctis Guide")).withStyle(Style.EMPTY.withBold(true).withColor(GOLD)), left + 10, top + 8, 0xffffffff, false);
    UiKit.searchBox(g, Skin.of(pact), searchX - 1, top + 5, searchW + 2, 16, search.isFocused());
    if (hub && navFits()) {
      int nx = right - UiKit.navWidth(font) - 6;
      hoverNav = UiKit.nav(g, font, pact, 3, mx, my, nx, top + 4);
    } else hoverNav = -1;
  }

  /** The visible rows of the left pane. Built every frame from state, cheap (a few dozen entries). */
  record Row(int kind, String id, String label, String sub, int icon) {}

  List<Row> rows() {
    var rows = new ArrayList<Row>();
    var idx = Guide.index();
    if (!search.getValue().isBlank()) {
      var res = results();
      rows.add(new Row(0, "", TC.s("Results: %s", res.size()), "", -1));
      for (var id : res) rows.add(new Row(3, id, Guide.title(idx.pages.get(id)), snippet(id), 0));
      if (res.isEmpty()) rows.add(new Row(0, "", TC.s("Nothing found"), "", -1));
      return rows;
    }
    if (!state.bookmarks.isEmpty()) {
      rows.add(new Row(0, "", TC.s("Bookmarks"), "", -1));
      for (var id : state.bookmarks) rows.add(new Row(2, id, Guide.title(idx.pages.get(id)), "", 0));
    }
    var recent = state.recent.stream().filter(id -> !id.equals(pageId)).limit(4).toList();
    if (!recent.isEmpty()) {
      rows.add(new Row(0, "", TC.s("Recently read"), "", -1));
      for (var id : recent) rows.add(new Row(2, id, Guide.title(idx.pages.get(id)), "", 0));
    }
    rows.add(new Row(0, "", TC.s("Chapters"), "", -1));
    for (var c : idx.categories) {
      rows.add(new Row(1, c.id(), Guide.title(c), "", 0));
      if (open.contains(c.id())) for (var p : c.pages()) rows.add(new Row(2, p.id(), Guide.title(p), "", 1));
    }
    return rows;
  }

  void drawTree(GuiGraphicsExtractor g, int mx, int my) {
    int x0 = left + 4, y0 = top + headH + 8, y1 = bottom - 4;
    var rows = rows();
    treeHit.clear();
    treeTarget.clear();
    int total = 0;
    for (var r : rows) total += rowH(r);
    int max = Math.max(0, total - (y1 - y0));
    treeScroll = Math.clamp(treeScroll, 0, max);
    g.enableScissor(left + 3, y0, left + treeW - 3, y1);
    int y = y0 - treeScroll;
    var idx = Guide.index();
    for (var r : rows) {
      int rh = rowH(r);
      if (y + rh >= y0 && y <= y1) {
        int w = treeW - 16;
        boolean hot = r.kind() != 0 && mx >= x0 && mx < x0 + w && my >= y && my < y + rh && my >= y0 && my < y1;
        var h = r.kind() >= 2 ? idx.pages.get(r.id()) : null;
        boolean cur = r.kind() >= 2 && r.id().equals(pageId);
        if (cur || hot) UiKit.row(g, Skin.of(pact), x0 - 2, y, w + 4, rh, cur, hot);
        switch (r.kind()) {
          case 0 -> {
            words(g, r.label(), x0, y + 3, labelRoom(r), MUTED);
            UiKit.rule(g, Skin.of(pact), x0, y + rh - 4, w);
          }
          case 1 -> {
            var cat = idx.categories.stream().filter(c -> c.id().equals(r.id())).findFirst().orElse(null);
            boolean on = open.contains(r.id());
            g.text(font, on ? "v" : ">", x0, y + 3, GOLD, false);
            if (cat != null) {
              g.pose().pushMatrix();
              g.pose().translate(x0 + 9, y);
              g.pose().scale(.75f, .75f);
              g.fakeItem(stack(cat.icon()), 0, 0);
              g.pose().popMatrix();
            }
            words(g, r.label(), x0 + 23, y + 3, labelRoom(r), hot || on ? PALE : GOLD);
          }
          default -> {
            boolean locked = h != null && !unlocked(h);
            int ix = x0 + (r.icon() == 1 ? 12 : 0);
            if (h != null) {
              g.pose().pushMatrix();
              g.pose().translate(ix, y + (r.kind() == 3 ? 4 : 0));
              g.pose().scale(.75f, .75f);
              g.fakeItem(stack(h.icon()), 0, 0);
              g.pose().popMatrix();
            }
            int col = cur ? PALE : locked ? Skin.MORTAL.faint() : hot ? PALE : TEXT;
            int after = words(g, r.label(), ix + 14, y + 3, labelRoom(r), col);
            if (r.kind() == 3) words(g, r.sub(), ix + 14, after, labelRoom(r), MUTED);
            if (locked) UiKit.lock(g, Skin.of(pact), x0 + w - 9, y + 1);
            if (state.marked(r.id()) && r.kind() != 1) g.fill(x0 + w - 4, y + 2, x0 + w - 1, y + 5, GOLD);
          }
        }
        if (r.kind() != 0) {
          treeHit.add(new int[] {x0, Math.max(y, y0), w, Math.min(rh, y1 - Math.max(y, y0))});
          treeTarget.add((r.kind() == 1 ? "cat:" : "") + r.id());
        }
      }
      y += rh;
    }
    g.disableScissor();
    UiKit.scrollbar(g, Skin.of(pact), left + treeW - 6, y0, y1 - y0, treeScroll, max, y1 - y0);
  }

  /** Room for the words of a row; a long chapter or page title takes a second line, it is never cut. */
  private int labelRoom(Row r) {
    int w = treeW - 16;
    return r.kind() == 0 ? w : r.kind() == 1 ? w - 26 : w - (r.icon() == 1 ? 12 : 0) - 24;
  }

  int rowH(Row r) {
    int n = UiKit.split(font, r.label(), labelRoom(r)).size();
    if (r.kind() == 3) return 4 + 10 * (n + UiKit.split(font, r.sub(), labelRoom(r)).size());
    return r.kind() == 0 ? 6 + 10 * n : 3 + 10 * n;
  }

  private int words(GuiGraphicsExtractor g, String s, int x, int y, int room, int color) {
    for (var row : UiKit.split(font, s, room)) {
      g.text(font, row, x, y, color, false);
      y += 10;
    }
    return y;
  }

  void drawContent(GuiGraphicsExtractor g, int mx, int my) {
    var h = header();
    int by = top + headH + 8;
    // Breadcrumb row with history, bookmark and the page counter.
    boolean canBack = !back.isEmpty(), canFwd = !forward.isEmpty();
    hoverBack = link(g, "<", cx + 4, by + 2, 8, false, canBack, mx, my);
    hoverFwd = link(g, ">", cx + 18, by + 2, 8, false, canFwd, mx, my);
    if (h != null) {
      var cat = Guide.index().categories.stream().filter(c -> c.id().equals(h.category())).findFirst().orElse(null);
      String crumb = (cat == null ? "" : Guide.title(cat) + "  >  ") + Guide.title(h);
      // the page title is the large heading below, so a crumb that does not fit keeps only the chapter
      if (font.width(crumb) > cw - 90) crumb = cat == null ? "" : Guide.title(cat);
      g.text(font, crumb, cx + 36, by + 2, MUTED, false);
      boolean mark = state.marked(h.id());
      hoverStar = link(g, mark ? "*" : "+", right - 20, by + 2, 12, true, true, mx, my);
      if (hoverStar) g.setTooltipForNextFrame(font, Component.literal(mark ? TC.s("Remove bookmark") : TC.s("Bookmark this page")), mx, my);
    }
    if (!notice.isEmpty() && ticks < noticeUntil) g.text(font, notice, right - 30 - font.width(notice), by + 2, RED, false);
    UiKit.rule(g, Skin.of(pact), cx + 4, by + 14, right - 8 - cx);
    // The page.
    var l = laid();
    int viewH = viewBottom - viewTop;
    int max = Math.max(0, l.total() - viewH);
    scroll = Math.clamp(scroll, 0, max);
    ctx.top = viewTop;
    ctx.bottom = viewBottom;
    g.enableScissor(cx + 3, viewTop, right - 3, viewBottom);
    for (int i = 0; i < l.elems().size(); i++) {
      var e = l.elems().get(i);
      int y = viewTop + l.ys()[i] - scroll;
      if (y + e.h < viewTop || y > viewBottom) continue;
      e.draw(ctx, textX, y, textW);
    }
    g.disableScissor();
    UiKit.scrollbar(g, Skin.of(pact), right - 6, viewTop, viewH, scroll, max, viewH);
    // Footer: previous and next page.
    int fy = bottom - 20;
    var list = order();
    int at = orderOf(pageId);
    String prev = at > 0 ? Guide.title(list.get(at - 1)) : "", next = at + 1 < list.size() ? Guide.title(list.get(at + 1)) : "";
    int half = (cw - 24) / 2 - 24;
    UiKit.rule(g, Skin.of(pact), cx + 4, fy - 4, right - 8 - cx);
    // a neighbour whose title does not fit reads "Previous"/"Next" and names itself on hover
    String back1 = "< " + (font.width(prev) <= half - 24 ? prev : TC.s("Previous")), on1 = (font.width(next) <= half - 24 ? next : TC.s("Next")) + " >";
    hoverPrev = !prev.isEmpty() && link(g, back1, cx + 4, fy + 2, half, false, true, mx, my);
    hoverNext = !next.isEmpty() && link(g, on1, right - 4 - half, fy + 2, half, true, true, mx, my);
    if (hoverPrev) g.setTooltipForNextFrame(font, Component.literal(prev), mx, my);
    if (hoverNext) g.setTooltipForNextFrame(font, Component.literal(next), mx, my);
    g.centeredText(font, Component.literal((at + 1) + " / " + list.size()), cx + cw / 2, fy + 2, MUTED);
  }

  boolean hoverBack, hoverFwd, hoverStar, hoverPrev, hoverNext;

  boolean btn(GuiGraphicsExtractor g, String label, int x, int y, int w, boolean enabled, int mx, int my) {
    return UiKit.button(g, font, Skin.of(pact), label, x, y, w, 16, mx, my, enabled);
  }

  // ---------------------------------------------------------------------------------------- input

  @Override
  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    int mx = (int) event.x(), my = (int) event.y();
    if (event.button() == 0 || event.button() == 1) {
      if (hoverNav >= 0 && hoverNav != 3) {
        UiKit.go(hoverNav, pact);
        return true;
      }
    }
    if (search.mouseClicked(event, twice)) {
      search.setFocused(true);
      setFocused(search);
      return true;
    }
    search.setFocused(false);
    if (event.button() == 3 || event.button() == 4) {
      if (event.button() == 3) walk(back, forward);
      else walk(forward, back);
      return true;
    }
    if (event.button() != 0) return super.mouseClicked(event, twice);
    if (hoverBack) {
      walk(back, forward);
      return true;
    }
    if (hoverFwd) {
      walk(forward, back);
      return true;
    }
    if (hoverStar && header() != null) {
      if (!state.toggle(header().id())) {
        notice = TC.s("Bookmark limit: %s", GuideState.MAX_BOOKMARKS);
        noticeUntil = ticks + 80;
      }
      return true;
    }
    if (hoverPrev) {
      step(-1);
      return true;
    }
    if (hoverNext) {
      step(1);
      return true;
    }
    for (int i = 0; i < treeHit.size(); i++) {
      var r = treeHit.get(i);
      if (mx >= r[0] && mx < r[0] + r[2] && my >= r[1] && my < r[1] + r[3]) {
        String t = treeTarget.get(i);
        if (t.startsWith("cat:")) {
          String c = t.substring(4);
          if (!open.remove(c)) open.add(c);
        } else go(t, true);
        return true;
      }
    }
    if (mx >= cx && mx < right && my >= viewTop && my < viewBottom && laid != null) {
      var l = laid;
      for (int i = 0; i < l.elems().size(); i++) {
        var e = l.elems().get(i);
        int y = viewTop + l.ys()[i] - scroll;
        if (my >= y && my < y + e.h) {
          String hit = e.click(ctx, textX, y, textW, mx, my);
          if (hit != null) go(hit, true);
          return true;
        }
      }
    }
    return super.mouseClicked(event, twice);
  }

  void walk(Deque<String> from, Deque<String> to) {
    if (from.isEmpty()) return;
    String target = from.pop();
    if (pageId != null) to.push(pageId);
    pageId = target;
    scroll = 0;
    laid = null;
    var h = header();
    if (h != null) open.add(h.category());
    remembered = pageId;
  }

  @Override
  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    if (x < cx) treeScroll = Math.max(0, treeScroll - (int) (sy * 26));
    else scroll = Math.max(0, scroll - (int) (sy * 28));
    return true;
  }

  @Override
  public boolean keyPressed(KeyEvent e) {
    if (search.isFocused()) {
      if (e.key() == 256) {
        if (search.getValue().isEmpty()) search.setFocused(false);
        else search.setValue("");
        return true;
      }
      if (e.key() == 257 || e.key() == 335) {
        var res = results();
        if (!res.isEmpty()) {
          go(res.get(0), true);
          search.setValue("");
          search.setFocused(false);
        }
        return true;
      }
      return search.keyPressed(e);
    }
    boolean ctrl = e.hasControlDownWithQuirk();
    if ((ctrl && e.key() == 70) || e.key() == 47) {
      search.setFocused(true);
      setFocused(search);
      return true;
    }
    if (hub && UiKit.navKey(e, 3, pact)) return true;
    int k = e.key();
    int viewH = viewBottom - viewTop;
    if (k == 266) scroll = Math.max(0, scroll - viewH + 20);
    else if (k == 267) scroll += viewH - 20;
    else if (k == 268) scroll = 0;
    else if (k == 269) scroll = Integer.MAX_VALUE / 2;
    else if (k == 265) scroll = Math.max(0, scroll - 20);
    else if (k == 264) scroll += 20;
    else if (e.hasAltDown() && k == 263) walk(back, forward);
    else if (e.hasAltDown() && k == 262) walk(forward, back);
    else if (NoctisClient.PAGE_PREV.matches(e)) step(-1);
    else if (NoctisClient.PAGE_NEXT.matches(e)) step(1);
    else if (k == 66 && header() != null) {
      if (!state.toggle(header().id())) {
        notice = TC.s("Bookmark limit: %s", GuideState.MAX_BOOKMARKS);
        noticeUntil = ticks + 80;
      }
    } else return super.keyPressed(e);
    return true;
  }

  @Override
  public boolean charTyped(CharacterEvent e) {
    return search.isFocused() ? search.charTyped(e) : super.charTyped(e);
  }

  @Override
  public boolean shouldCloseOnEsc() {
    return !search.isFocused();
  }
}
