package br.noctis;

import br.noctis.DialogueNet.Choose;
import br.noctis.DialogueNet.View;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.FormattedText;
import net.minecraft.network.chat.Style;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;

/**
 * The conversation screen (docs/DIALOGUE.md, phase D3). It draws what the server sent in a {@link View} and sends back the number of
 * the option the player picks; it decides nothing. Portrait and name on the left when there is room, the line typed out on the
 * right, the numbered answers under it. Number keys, the arrows with Enter, or the mouse. A defining answer comes back from the
 * server as a question and is only sent again from the confirmation box.
 */
final class DialogueScreen extends Screen {
  private static final int WHY = 0xffc07a7a, DEFINING = Skin.BAD;

  private Skin skin() {
    return Skin.of(pact);
  }

  /** One answer, laid out for the current width. */
  private record Row(List<FormattedCharSequence> text, List<FormattedCharSequence> why, int height) {}

  View view;
  private int pact;
  private List<String> lineRows = List.of();
  private List<FormattedCharSequence> noteRows = List.of();
  private final List<Row> rows = new ArrayList<>();
  private int chars;
  private long typedFrom;
  private boolean skipped, waiting, finished, opened, suspended;
  private long sentAt;
  private int focus = -1, confirmFocus = 0;
  private int textScroll, textMax, optScroll, optMax, askScroll, askMax;
  // layout
  private int x0, y0, w, h, side, cx, cw, headH, textY, textH, optY, optH;
  private int[] confirmBox = new int[4];

  DialogueScreen(View view) {
    super(Component.literal(""));
    this.view = view;
    typedFrom = System.currentTimeMillis();
  }

  /** A new page of the same or another conversation. */
  void show(View next) {
    boolean sameText = next.session() == view.session() && next.confirmIndex() >= 0;
    boolean backFromConfirm = next.session() == view.session() && view.confirmIndex() >= 0 && next.confirmIndex() < 0;
    view = next;
    waiting = false;
    confirmFocus = 0;
    askScroll = 0;
    if (!sameText) {
      typedFrom = System.currentTimeMillis();
      skipped = backFromConfirm;
      textScroll = 0;
      optScroll = 0;
      focus = -1;
    }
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

  @Override
  protected void init() {
    suspended = false;
    pact = NoctisClient.current == null ? 1 : Math.max(1, NoctisClient.current.path());
    layout();
    if (!opened) {
      opened = true;
      DialogueClient.sound("dialogue.open", .6f, 1);
    }
  }

  private void layout() {
    w = Math.min(width - 12, 520);
    h = Math.min(height - 12, 300);
    x0 = (width - w) / 2;
    y0 = height - h - 6;
    side = w >= 380 ? Math.min(116, w / 4) : 0;
    cx = x0 + 12 + (side > 0 ? side + 8 : 0);
    cw = x0 + w - 12 - cx;
    headH = 16;
    var line = TextFill.fill(view.line(), view.slots());
    var split = font.getSplitter().splitLines(line, cw - 6, Style.EMPTY);
    var out = new ArrayList<String>();
    for (FormattedText t : split) out.add(t.getString());
    lineRows = out;
    chars = 0;
    for (var r : out) chars += r.length();
    var note = TextFill.fill(view.note(), view.slots());
    noteRows = note.isBlank() ? List.of() : font.split(Component.literal(note), cw - 16);

    rows.clear();
    int optTotal = 0;
    var options = view.options();
    for (int i = 0; i < options.size(); i++) {
      var o = options.get(i);
      String text = TextFill.fill(o.text(), view.slots()), tag = TextFill.fill(o.tag(), view.slots());
      // the writers open some answers with their own [tag]: show both in one bracket
      if (text.startsWith("[") && text.indexOf(']') > 0) {
        int end = text.indexOf(']');
        String own = text.substring(1, end);
        tag = tag.isBlank() ? own : own + " · " + tag;
        text = text.substring(end + 1).strip();
      }
      var c = Component.empty();
      if (!tag.isBlank()) c.append(Component.literal("[" + tag + "] ").withColor((o.locked() ? skin().faint() : skin().accent()) & 0xffffff));
      c.append(Component.literal(text));
      var lines = font.split(c, cw - 26);
      List<FormattedCharSequence> why = o.locked() ? font.split(Component.literal(TextFill.fill(o.why(), view.slots())), cw - 26) : List.of();
      int height = (lines.size() + why.size()) * 10 + 4;
      rows.add(new Row(lines, why, height));
      optTotal += height;
    }
    int inner = h - headH - 30;
    int textNeed = lineRows.size() * 10 + (noteRows.isEmpty() ? 0 : noteRows.size() * 10 + 10);
    int optWant = Math.min(optTotal, Math.max(inner * 11 / 20, inner - textNeed - 8));
    optH = Math.max(Math.min(optTotal, 40), optWant);
    textY = y0 + 10 + headH;
    textH = inner - optH - 8;
    optY = textY + textH + 8;
    textMax = Math.max(0, textNeed - textH);
    optMax = Math.max(0, optTotal - optH);
    textScroll = Math.min(textScroll, textMax);
    optScroll = Math.min(optScroll, optMax);
  }

  private int revealed() {
    if (skipped) return chars;
    int n = (int) ((System.currentTimeMillis() - typedFrom) * 75 / 1000);
    if (n >= chars) skipped = true;
    return Math.min(n, chars);
  }

  @Override
  public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float a) {
    // the world stays visible above the panel; only the lower part darkens
    g.fillGradient(0, Math.max(0, y0 - 40), width, height, 0x00080510, 0xc0080510);
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    if (waiting && System.currentTimeMillis() - sentAt > 3000) waiting = false;
    var skin = skin();
    UiKit.window(g, skin, x0, y0, w, h);
    if (side > 0) portrait(g);
    // who is speaking
    String who = view.narrator() ? "" : TextFill.fill(view.speaker(), view.slots());
    int nameW = cw;
    if (view.oath() >= 0) {
      int[] b = previewBox();
      nameW = b[0] - cx - 6;
      UiKit.button(g, font, skin, TC.s("Arms and arts"), b[0], b[1], b[2], b[3], mx, my, view.confirmIndex() < 0);
    }
    if (side == 0 && !view.narrator()) {
      String sub = TextFill.fill(view.faction(), view.slots());
      String head = who + (sub.isBlank() ? "" : "  ·  " + sub);
      UiKit.shrunk(g, font, head, cx, y0 + 11, nameW, skin.accent());
    } else if (!who.isBlank()) UiKit.shrunk(g, font, who, cx, y0 + 11, nameW, skin.accent());
    UiKit.rule(g, skin, cx, y0 + 22, cw);

    // the line, typed out
    int left = revealed();
    if (skipped == false && textMax > 0) textScroll = Math.min(textMax, Math.max(0, rowOf(left) * 10 - textH + 10));
    g.enableScissor(cx, textY, cx + cw, textY + textH);
    int y = textY - textScroll;
    int color = view.narrator() ? skin.muted() : skin.text();
    for (var row : lineRows) {
      if (left <= 0) break;
      String part = row.length() <= left ? row : row.substring(0, left);
      left -= row.length();
      g.text(font, view.narrator() ? Component.literal(part).withStyle(s -> s.withItalic(true)) : Component.literal(part), cx, y, color, false);
      y += 10;
    }
    if (!noteRows.isEmpty() && skipped) {
      y = textY - textScroll + lineRows.size() * 10 + 5;
      g.fill(cx, y - 1, cx + 2, y + noteRows.size() * 10 - 1, skin.accent());
      for (var row : noteRows) {
        g.text(font, row, cx + 8, y, skin.muted(), false);
        y += 10;
      }
    }
    g.disableScissor();
    UiKit.scrollbar(g, skin, cx + cw + 2, textY, textH, textScroll, textMax, textH);

    UiKit.divider(g, skin, cx, optY - 4, cw);
    answers(g, mx, my);
    String hint = skipped ? TC.s("1-9 or click to answer  ·  Esc to leave") : TC.s("Click or Space to skip");
    UiKit.shrunk(g, font, hint, x0 + w - 12 - Math.min(font.width(hint), w - 24), y0 + h - 15, w - 24, skin.muted());
    if (view.confirmIndex() >= 0) confirmation(g, mx, my);
  }

  /** The button of an Elder's conversation that shows what the bloodline wears, wields and learns: x, y, width, height. */
  private int[] previewBox() {
    int bw = Math.min(cw / 2, font.width(TC.s("Arms and arts")) + 16);
    return new int[] {cx + cw - bw, y0 + 4, bw, 16};
  }

  /** Puts the preview in front of the conversation, which waits for it. */
  void preview() {
    if (view.oath() < 0 || view.confirmIndex() >= 0) return;
    suspended = true;
    Minecraft.getInstance().setScreen(new HallScreen(view.oath(), this));
  }

  private int rowOf(int charIndex) {
    int n = 0;
    for (int i = 0; i < lineRows.size(); i++) {
      n += lineRows.get(i).length();
      if (charIndex <= n) return i;
    }
    return lineRows.size();
  }

  private void portrait(GuiGraphicsExtractor g) {
    int px = x0 + 12, py = y0 + 12, pw = side, ph = Math.min(h - 24 - 58, side * 7 / 4);
    var skin = skin();
    UiKit.well(g, skin, px, py, pw, ph);
    var mc = Minecraft.getInstance();
    LivingEntity shown = null;
    if (mc.level != null && view.entity() >= 0 && mc.level.getEntity(view.entity()) instanceof LivingEntity live && live.isAlive()) shown = live;
    else if (mc.level != null && view.entity() <= Dread.PORTRAIT_BASE) shown = stand(mc, Dread.PORTRAIT_BASE - view.entity());
    if (shown != null) {
      var e = shown;
      int size = (int) ((ph - 16) / Math.max(1.6f, e.getBbHeight() + .25f));
      float lift = 0.0625f;
      if (e instanceof Hall.Manifest m) {
        // The great forms are far taller than their hitbox, each by a different amount: frame the rig itself.
        float[] b = rigBounds(m.line());
        size = (int) Math.min((ph - 16) / (b[0] + .25f), (pw - 10) / (b[1] * .9f));
        lift = b[0] / 2 - e.getBbHeight() / e.getScale() / 2;
      }
      InventoryScreen.renderEntityInInventoryFollowsAngle(g, px + 4, py + 4, px + pw - 4, py + ph - 4, size, lift, -.25f, -.05f, e);
    }
    else Portraits.draw(g, view.name().getString().isBlank() ? view.speaker() : view.name(), px + 2, py + 2, pw - 4, ph - 3);
    int y = py + ph + 6, bottom = y0 + h - 10;
    y = block(g, TextFill.fill(view.name(), view.slots()), px, y, pw, bottom, skin.bright());
    y = block(g, TextFill.fill(view.title(), view.slots()), px, y + 2, pw, bottom, skin.text());
    block(g, TextFill.fill(view.faction(), view.slots()), px, y + 2, pw, bottom, skin.muted());
  }

  private static Dread.Boss stand;
  private static int standKind = -1;

  /** A boss of this kind that exists only for the portrait (never added to the level), for the scenes that are spoken after the Elder's body is gone. */
  private static Dread.Boss stand(Minecraft mc, int kind) {
    if (kind < 0 || kind >= Dread.KINDS.length) return null;
    if (stand == null || stand.level() != mc.level || standKind != kind) {
      stand = new Dread.Boss(Dread.BOSS.get(), mc.level);
      stand.setKind(kind);
      standKind = kind;
    }
    stand.tickCount = (int) (mc.level.getGameTime() & 0xffff);
    return stand;
  }

  private static final java.util.Map<Integer, float[]> RIGS = new java.util.HashMap<>();

  /** Height above the feet and width, in blocks, of a bloodline's stage III rig at rest. */
  private static float[] rigBounds(int line) {
    return RIGS.computeIfAbsent(line, l -> {
      String rig = "form_" + Bloodline.LINES[l].id() + "_3";
      if (PactModel.class.getResource("/assets/noctis/rigs/" + rig + ".json") == null) rig = "nightwing_guard0";
      float[] box = {Float.MAX_VALUE, Float.MAX_VALUE, -Float.MAX_VALUE};
      var v = new org.joml.Vector3f();
      PactModel.CACHE.computeIfAbsent(rig, PactModel::load).root().visit(new com.mojang.blaze3d.vertex.PoseStack(), (pose, path, index, cube) -> {
        for (int c = 0; c < 8; c++) {
          v.set(((c & 1) == 0 ? cube.minX : cube.maxX) / 16, ((c & 2) == 0 ? cube.minY : cube.maxY) / 16, ((c & 4) == 0 ? cube.minZ : cube.maxZ) / 16);
          pose.pose().transformPosition(v);
          box[0] = Math.min(box[0], v.y);
          box[1] = Math.min(box[1], v.x);
          box[2] = Math.max(box[2], v.x);
        }
      });
      if (box[0] == Float.MAX_VALUE) return new float[] {2.4f, 1.4f};
      return new float[] {Math.clamp(1.501f - box[0], 1.8f, 9f), Math.clamp(box[2] - box[1], .9f, 9f)};
    });
  }

  private int block(GuiGraphicsExtractor g, String text, int x, int y, int bw, int bottom, int color) {
    if (text.isBlank()) return y;
    for (var row : font.split(Component.literal(text), bw)) {
      if (y + 9 > bottom) break;
      g.text(font, row, x + (bw - font.width(row)) / 2, y, color, false);
      y += 10;
    }
    return y;
  }

  private void answers(GuiGraphicsExtractor g, int mx, int my) {
    int over = view.confirmIndex() >= 0 ? -1 : at(mx, my);
    if (over >= 0 && over != focus && !view.options().get(over).locked()) {
      focus = over;
      hoverSound();
    }
    g.enableScissor(cx, optY, cx + cw, optY + optH);
    int y = optY - optScroll;
    for (int i = 0; i < rows.size(); i++) {
      var row = rows.get(i);
      var o = view.options().get(i);
      boolean hot = i == focus && !o.locked() && skipped;
      if (hot) UiKit.row(g, skin(), cx, y, cw, row.height - 1, true, true);
      int color = o.locked() ? skin().faint() : !skipped ? skin().muted() : o.weight() == 2 ? DEFINING : hot ? skin().bright() : skin().text();
      String num = o.weight() == 2 ? "!" : "";
      g.text(font, (i + 1) + "." + num, cx + 6, y + 2, o.locked() ? skin().faint() : skin().accent(), false);
      int ty = y + 2;
      for (var line : row.text) {
        g.text(font, line, cx + 22, ty, color, false);
        ty += 10;
      }
      for (var line : row.why) {
        g.text(font, line, cx + 22, ty, WHY, false);
        ty += 10;
      }
      y += row.height;
    }
    g.disableScissor();
    UiKit.scrollbar(g, skin(), cx + cw + 2, optY, optH, optScroll, optMax, optH);
  }

  private int at(double mx, double my) {
    if (mx < cx || mx >= cx + cw || my < optY || my >= optY + optH) return -1;
    int y = optY - optScroll;
    for (int i = 0; i < rows.size(); i++) {
      if (my >= y && my < y + rows.get(i).height) return i;
      y += rows.get(i).height;
    }
    return -1;
  }

  private void confirmation(GuiGraphicsExtractor g, int mx, int my) {
    g.fill(0, 0, width, height, 0xa0050308);
    int bw = Math.min(width - 16, height < 260 ? 400 : 320);
    int i = view.confirmIndex();
    String option = i < view.options().size() ? TextFill.fill(view.options().get(i).text(), view.slots()) : "";
    if (option.startsWith("[") && option.indexOf(']') > 0) option = option.substring(option.indexOf(']') + 1).strip();
    var head = font.split(Component.literal(TC.s("This choice cannot be taken back")), bw - 28);
    var quote = font.split(Component.literal(option), bw - 28);
    var body = font.split(Component.literal(TextFill.fill(view.confirm(), view.slots())), bw - 28);
    int full = quote.size() * 10 + 8 + body.size() * 10;
    int bh = Math.min(height - 8, 16 + head.size() * 10 + 8 + full + 40);
    int bx = (width - bw) / 2, by = Math.max(4, (height - bh) / 2);
    confirmBox = new int[] {bx, by, bw, bh};
    UiKit.window(g, skin(), bx, by, bw, bh);
    int y = paragraph(g, head, bx + 14, by + 14, DEFINING) + 8;
    int room = by + bh - 34 - y;
    askMax = Math.max(0, full - room);
    askScroll = Math.min(askScroll, askMax);
    g.enableScissor(bx + 14, y, bx + bw - 14, y + room);
    int ty = paragraph(g, quote, bx + 14, y - askScroll, skin().accent()) + 8;
    paragraph(g, body, bx + 14, ty, skin().text());
    g.disableScissor();
    UiKit.scrollbar(g, skin(), bx + bw - 10, y, room, askScroll, askMax, room);
    int btn = (bw - 36) / 2, yy = by + bh - 28;
    if (over(mx, my, bx + 12, yy, btn, 20)) confirmFocus = 0;
    if (over(mx, my, bx + 24 + btn, yy, btn, 20)) confirmFocus = 1;
    button(g, TC.s("Not yet"), bx + 12, yy, btn, confirmFocus == 0);
    button(g, TC.s("I am certain"), bx + 24 + btn, yy, btn, confirmFocus == 1);
  }

  private void button(GuiGraphicsExtractor g, String label, int x, int y, int bw, boolean hot) {
    var skin = skin();
    UiKit.part(g, skin, hot ? UiKit.Part.BUTTON_HOVER : UiKit.Part.BUTTON, x, y, bw, 20);
    UiKit.caption(g, font, label, x, y, bw, 20, hot ? skin.bright() : skin.text());
  }

  private int paragraph(GuiGraphicsExtractor g, List<FormattedCharSequence> lines, int x, int y, int color) {
    for (var line : lines) {
      g.text(font, line, x, y, color, false);
      y += 10;
    }
    return y;
  }

  private static boolean over(double mx, double my, int x, int y, int bw, int bh) {
    return mx >= x && mx < x + bw && my >= y && my < y + bh;
  }

  private void hoverSound() {
    DialogueClient.sound("dialogue.choice_hover", .25f, .95f + (float) Math.random() * .1f);
  }

  private void send(int index, boolean confirmed) {
    if (waiting) return;
    waiting = true;
    sentAt = System.currentTimeMillis();
    ClientPacketDistributor.sendToServer(new Choose(view.session(), view.step(), index, confirmed));
  }

  void pick(int index) {
    if (waiting || index < 0 || index >= view.options().size() || view.confirmIndex() >= 0) return;
    if (!skipped) {
      skipped = true;
      return;
    }
    if (view.options().get(index).locked()) return;
    if (view.options().get(index).weight() != 2) DialogueClient.sound("dialogue.choice_confirm", .55f, 1);
    send(index, false);
  }

  void confirm(boolean yes) {
    if (waiting || view.confirmIndex() < 0) return;
    if (yes) {
      DialogueClient.sound("dialogue.choice_defining", 1, 1);
      send(view.confirmIndex(), true);
    } else send(Choose.BACK, false);
  }

  @Override
  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    if (event.button() != 0) return true;
    double mx = event.x(), my = event.y();
    if (view.confirmIndex() >= 0) {
      int bx = confirmBox[0], by = confirmBox[1], bw = confirmBox[2], bh = confirmBox[3], btn = (bw - 36) / 2, yy = by + bh - 28;
      if (over(mx, my, bx + 12, yy, btn, 20)) confirm(false);
      else if (over(mx, my, bx + 24 + btn, yy, btn, 20)) confirm(true);
      return true;
    }
    if (view.oath() >= 0) {
      int[] b = previewBox();
      if (over(mx, my, b[0], b[1], b[2], b[3])) {
        preview();
        return true;
      }
    }
    if (!skipped) {
      skipped = true;
      return true;
    }
    int i = at(mx, my);
    if (i >= 0) pick(i);
    return true;
  }

  @Override
  public boolean mouseScrolled(double mx, double my, double sx, double sy) {
    int by = (int) Math.round(-sy * 12);
    if (view.confirmIndex() >= 0) askScroll = Math.clamp(askScroll + by, 0, askMax);
    else if (my >= optY - 4) optScroll = Math.clamp(optScroll + by, 0, optMax);
    else textScroll = Math.clamp(textScroll + by, 0, textMax);
    return true;
  }

  private void move(int by) {
    int n = view.options().size();
    if (n == 0) return;
    int i = focus < 0 ? (by > 0 ? -1 : 0) : focus;
    for (int k = 0; k < n; k++) {
      i = Math.floorMod(i + by, n);
      if (!view.options().get(i).locked()) {
        if (i != focus) hoverSound();
        focus = i;
        int top = 0;
        for (int r = 0; r < i; r++) top += rows.get(r).height;
        if (top < optScroll) optScroll = top;
        if (top + rows.get(i).height > optScroll + optH) optScroll = Math.min(optMax, top + rows.get(i).height - optH);
        return;
      }
    }
  }

  @Override
  public boolean keyPressed(KeyEvent e) {
    int k = e.key();
    boolean enter = k == 257 || k == 335;
    if (view.confirmIndex() >= 0) {
      if (k == 256) confirm(false);
      else if (k == 262 || k == 263 || k == 258) confirmFocus = 1 - confirmFocus;
      else if (enter) confirm(confirmFocus == 1);
      return true;
    }
    if (k == 256) {
      onClose();
      return true;
    }
    if (!skipped && (enter || k == 32)) {
      skipped = true;
      return true;
    }
    if (k >= 49 && k <= 57) pick(k - 49);
    else if (k >= 321 && k <= 329) pick(k - 321);
    else if (k == 264 || k == 258) move(1);
    else if (k == 265) move(-1);
    else if ((enter || k == 32) && focus >= 0) pick(focus);
    return true;
  }

  /** The server ended the conversation: close without answering back. */
  void finish() {
    finished = true;
    suspended = false;
    var mc = Minecraft.getInstance();
    if (mc.screen == this || mc.screen instanceof HallScreen h && h.back == this) mc.setScreen(null);
  }

  @Override
  public void removed() {
    if (suspended) {
      super.removed();
      return;
    }
    if (!finished && Minecraft.getInstance().getConnection() != null) ClientPacketDistributor.sendToServer(new Choose(view.session(), view.step(), Choose.LEAVE, false));
    finished = true;
    DialogueClient.sound("dialogue.close", .5f, 1);
    super.removed();
  }
}
