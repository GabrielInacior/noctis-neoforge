package br.noctis;

import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.ItemStack;

/** Two-page guide book. Left page: chapters or entries. Right page: the open entry. */
final class CodexScreen extends Screen {
  static final int W = 292, H = 190, INK = 0xff3a2416, FAINT = 0xff8a6a4a, RED = 0xff8f1d35;
  final int clan;
  final List<Codex.Chapter> chapters;
  int chapter = -1, entry, left, top, hover = -1, first;
  static final int VISIBLE = 9;

  CodexScreen(int clan) {
    super(T.tr(Codex.TITLES[clan]));
    this.clan = clan;
    chapters = Codex.chapters(clan);
  }

  static void open(int clan) {
    Minecraft.getInstance().setScreen(new CodexScreen(clan));
  }

  float scale;

  protected void init() {
    scale = Math.min((width - 12) / 292f, (height - 12) / 190f);

    left = Math.round((width - 292 * scale) / 2);
    top = Math.round((height - 190 * scale) / 2);
  }

  public boolean isPauseScreen() {
    return false;
  }

  static ItemStack stack(String id) {
    var key =
        id.contains(":") ? Identifier.parse(id) : Identifier.fromNamespaceAndPath("noctis", id);
    return new ItemStack(BuiltInRegistries.ITEM.getValue(key));
  }

  public void extractBackground(GuiGraphicsExtractor g, int x, int y, float a) {
    NightFrame.draw(g, width, height, clan);
  }

  /** Ink on paper casts no shadow. */
  private void centred(GuiGraphicsExtractor g, String text, int x, int y) {
    g.text(font, text, x - font.width(text) / 2, y, RED, false);
  }

  int rows() {
    return chapter < 0 ? chapters.size() : chapters.get(chapter).entries().size();
  }

  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    g.pose().pushMatrix();
    g.pose().translate(left, top);
    g.pose().scale(scale, scale);
    int x = local(mx, left), y = local(my, top);
    g.blit(
        RenderPipelines.GUI_TEXTURED,
        Identifier.fromNamespaceAndPath("noctis", "textures/gui/codex" + (clan==0?3:clan) + ".png"),
        0,
        0,
        0,
        0,
        W,
        H,
        W,
        H);
    centred(g, TC.s(chapter < 0 ? Codex.TITLES[clan] : chapters.get(chapter).title()), 76, 14);
    hover = -1;
    first = Math.clamp(first, 0, Math.max(0, rows() - VISIBLE));
    for (int i = first; i < Math.min(rows(), first + VISIBLE); i++) {
      int yy = 30 + (i - first) * 14;
      boolean hot = x >= 16 && x < 136 && y >= yy && y < yy + 14;
      if (hot) hover = i;
      boolean open = chapter >= 0 && i == entry;
      if (hot || open) g.fill(16, yy, 136, yy + 13, open ? 0x40803020 : 0x28603020);
      String icon =
          chapter < 0 ? chapters.get(i).icon() : chapters.get(chapter).entries().get(i).icon();
      String name =
          TC.s(chapter < 0 ? chapters.get(i).title() : chapters.get(chapter).entries().get(i).title());
      g.pose().pushMatrix();
      g.pose().translate(18, yy - 1);
      g.pose().scale(.75f, .75f);
      g.fakeItem(stack(icon), 0, 0);
      g.pose().popMatrix();
      g.text(font, font.plainSubstrByWidth(name, 100), 34, yy + 3, open ? RED : INK, false);
    }
    if (rows() > VISIBLE)
      g.text(
          font,
          (first > 0 ? "▲ " : "  ") + (first + VISIBLE < rows() ? "▼" : ""),
          120,
          158,
          FAINT,
          false);
    if (chapter >= 0)
      g.text(
          font,
          TC.s("< Contents"),
          18,
          170,
          x >= 16 && x < 80 && y >= 168 && y < 180 ? RED : FAINT,
          false);
    if (chapter < 0) {
      centred(g, TC.s("Contents"), 216, 40);
      int yy = 60;
      for (var line :
          font.split(
              Component.literal(
                  TC.s("Start with First Night. Scroll the index for rites, creatures and realms. Right-click to return here.")),
              112)) {
        g.text(font, line, 160, yy, INK, false);
        yy += 10;
      }
    } else {
      var e = chapters.get(chapter).entries().get(entry);
      centred(g, TC.s(e.title()), 216, 14);
      int yy = 30;
      var lines = font.split(Component.literal(TC.s(e.text())), 116);
      int limit = e.recipe().length > 1 ? 11 : 14;
      int start = Math.clamp(offset, 0, Math.max(0, lines.size() - limit));
      for (var line : lines.subList(start, Math.min(start + limit, lines.size()))) {
        g.text(font, line, 158, yy, INK, false);
        yy += 10;
      }
      if (lines.size() > limit)
        g.text(
            font,
            (start > 0 ? "▲" : " ") + (start + limit < lines.size() ? "▼" : " "),
            250,
            170,
            RED,
            false);
      if (e.recipe().length > 1) {
        int n = e.recipe().length - 1, x0 = 216 - (n * 18 + 30) / 2;
        yy = Math.max(yy + 6, 148);
        for (int i = 0; i < n; i++) {
          var s = stack(e.recipe()[i]);
          g.fill(x0 + i * 18 - 1, yy - 1, x0 + i * 18 + 17, yy + 17, 0x30603020);
          g.fakeItem(s, x0 + i * 18, yy);
          if (x >= x0 + i * 18 && x < x0 + i * 18 + 16 && y >= yy && y < yy + 16)
            g.setTooltipForNextFrame(font, s, mx, my);
        }
        g.text(font, ">", x0 + n * 18 + 3, yy + 4, RED, false);
        var out = stack(e.recipe()[n]);
        g.fakeItem(out, x0 + n * 18 + 12, yy);
        if (x >= x0 + n * 18 + 12 && x < x0 + n * 18 + 28 && y >= yy && y < yy + 16)
          g.setTooltipForNextFrame(font, out, mx, my);
      }
    }
    g.pose().popMatrix();
  }

  int offset;

  public boolean mouseScrolled(double x, double y, double sx, double sy) {
    if (chapter >= 0 && local(x, left) >= 146) {
      var e = chapters.get(chapter).entries().get(entry);
      offset =
          Math.clamp(
              offset - (int) Math.signum(sy),
              0,
              Math.max(
                  0,
                  font.split(Component.literal(TC.s(e.text())), 116).size()
                      - (e.recipe().length > 1 ? 11 : 14)));
    } else first -= (int) Math.signum(sy);
    return true;
  }

  int local(double pos, int origin) {
    return (int) Math.floor((pos - origin) / scale);
  }

  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    int x = local(event.x(), left), y = local(event.y(), top);
    if (event.button() != 0 || x < 0 || y < 0 || x >= W || y >= H) {
      if (chapter >= 0 && event.button() != 0) {
        chapter = -1;
        first = 0;
      } else onClose();
      return true;
    }
    if (chapter >= 0 && x >= 16 && x < 80 && y >= 168 && y < 180) {
      chapter = -1;
      first = 0;
    } else if (hover >= 0) {
      offset = 0;
      if (chapter < 0) {
        chapter = hover;
        entry = 0;
        first = 0;
      } else entry = hover;
    }
    return true;
  }
}
