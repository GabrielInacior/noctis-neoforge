package br.noctis;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Turns the blocks of a guide page into laid-out elements for one width. Everything that costs time
 * (text wrapping, table columns, recipe parsing, stat lookups) happens once in {@link #build}; the
 * elements only draw afterwards. The screen caches the list per page, width and language.
 */
final class GuideBlocks {
  private GuideBlocks() {}

  static final int TEXT = 0xffd3c1bf, MUTED = 0xffac91a2, GOLD = 0xffe3ad66, PALE = 0xffffe5b4, LINK = 0xff8fd0ff,
      CODE = 0xfff0c070, GREEN = 0xff9cdeb2, RED = 0xffe0354f, LINE = 0xff694657, DARK = 0xff120f1c;

  /** What an element needs to draw one frame. Filled by the screen. */
  /** A quiet card on the page: a soft tint and a thin accent line at its left edge, no frame. */
  static void card(Ctx c, boolean hot, int x, int y, int w, int h) {
    c.g.fill(x, y, x + w, y + h, hot ? 0x34ffe5b4 : 0x22000000);
    c.g.fill(x, y, x + 1, y + h, hot ? 0xaae3ad66 : 0x55694657);
  }

  static final class Ctx {
    GuiGraphicsExtractor g;
    Font font;
    int mx, my, pact, top, bottom;
    float time;
    Guide.Sync progress;
    ItemStack tip;
    String cursorLink;
  }

  abstract static class Elem {
    int h;

    abstract void draw(Ctx c, int x, int y, int w);

    /** The page id a click at this point opens, or null. */
    String click(Ctx c, int x, int y, int w, int mx, int my) {
      return null;
    }

    /** Searchable plain text of the element. */
    String search() {
      return "";
    }
  }

  // ------------------------------------------------------------------------------------- building

  static List<Elem> build(Guide.Header header, Guide.Page page, int w, Font font) {
    var out = new ArrayList<Elem>();
    for (var b : page.blocks()) {
      try {
        var e = make(header.id(), b, w, font);
        if (e != null) out.add(e);
      } catch (RuntimeException ex) {
        out.add(new Note(font, w, "[" + b.type() + "] " + ex.getClass().getSimpleName()));
      }
    }
    return out;
  }

  static String tx(String page, Guide.Block b, String sub, String fallback) {
    return Guide.text(page, b, sub, fallback);
  }

  static Elem make(String page, Guide.Block b, int w, Font font) {
    String text = tx(page, b, "", b.str("text", ""));
    return switch (b.type()) {
      case "h" -> new Heading(font, w, text, 1);
      case "h3" -> new Heading(font, w, text, 0);
      case "p" -> new Text(font, w, text, 0, TEXT, 4);
      case "ul" -> bullets(page, b, w, font);
      case "kv" -> new Rows(page, b, w, font, false);
      case "table" -> new Rows(page, b, w, font, true);
      case "img" -> new Image(page, b, w, font);
      case "recipe" -> new RecipeElem(b, w, font);
      case "item" -> new ItemElem(page, b, w, font, text);
      case "items" -> new ItemRow(b, w, font);
      case "entity" -> new EntityElem(page, b, w, font, text);
      case "check" -> new Check(page, b, w, font);
      case "link" -> new Card(font, w, b.str("page", ""), true);
      case "index" -> new Index(font, w, b.str("cat", ""));
      case "callout" -> new Callout(font, w, b.str("kind", "tip"), text);
      case "arts" -> new Arts_(b, w, font);
      case "bloodline" -> new BloodlineElem(b, w, font);
      case "boss" -> new BossElem(b, w, font);
      case "fiend" -> new FiendElem(b, w, font);
      case "rites" -> new RiteList(b, w, font);
      case "web" -> new WebList(b, w, font);
      case "alchemy" -> new AlchemyList(b, w, font);
      case "sep" -> new Gap(b.num("h", 8));
      default -> throw new IllegalArgumentException(b.type());
    };
  }

  static List<FormattedCharSequence> wrap(Font font, String markup, int width, int color) {
    return font.split(Guide.rich(markup, color, LINK, PALE, CODE), Math.max(24, width));
  }

  static ItemStack stack(String id) {
    var key = id.contains(":") ? Identifier.parse(id) : Identifier.fromNamespaceAndPath("noctis", id);
    return new ItemStack(BuiltInRegistries.ITEM.getValue(key));
  }

  /** The link under a point inside wrapped lines, or null. */
  static String linkIn(Font font, List<FormattedCharSequence> lines, int x, int y, int mx, int my) {
    int row = Math.floorDiv(my - y, 10);
    if (row < 0 || row >= lines.size() || mx < x) return null;
    int dx = mx - x;
    int[] at = {0};
    String[] hit = {null};
    lines.get(row).accept((pos, style, cp) -> {
      int cw = font.width(FormattedCharSequence.codepoint(cp, style));
      if (dx >= at[0] && dx < at[0] + cw) {
        var ins = style.getInsertion();
        if (ins != null && ins.startsWith("page:")) hit[0] = ins.substring(5);
        return false;
      }
      at[0] += cw;
      return true;
    });
    return hit[0];
  }

  static boolean over(Ctx c, int x, int y, int w, int h) {
    return c.mx >= x && c.mx < x + w && c.my >= y && c.my < y + h && c.my >= c.top && c.my < c.bottom;
  }

  static void slot(Ctx c, ItemStack s, int x, int y) {
    c.g.fill(x - 1, y - 1, x + 17, y + 17, 0x40000000);
    if (!s.isEmpty()) {
      c.g.fakeItem(s, x, y);
      if (s.getCount() > 1) c.g.itemDecorations(c.font, s, x, y);
      if (over(c, x, y, 16, 16)) {
        c.g.fill(x, y, x + 16, y + 16, 0x40ffe5b4);
        c.tip = s;
      }
    }
  }

  // -------------------------------------------------------------------------------------- elements

  static final class Gap extends Elem {
    Gap(int h) {
      this.h = h;
    }

    void draw(Ctx c, int x, int y, int w) {}
  }

  static final class Note extends Elem {
    final String msg;

    Note(Font font, int w, String msg) {
      this.msg = msg;
      h = 12;
    }

    void draw(Ctx c, int x, int y, int w) {
      c.g.text(c.font, msg, x, y, RED, false);
    }
  }

  static final class Text extends Elem {
    final List<FormattedCharSequence> lines;
    final int indent, color;
    final String plain;
    final Font font;

    Text(Font font, int w, String markup, int indent, int color, int pad) {
      this.font = font;
      this.indent = indent;
      this.color = color;
      lines = wrap(font, markup, w - indent, color);
      h = lines.size() * 10 + pad;
      plain = Guide.strip(markup);
    }

    void draw(Ctx c, int x, int y, int w) {
      for (int i = 0; i < lines.size(); i++) {
        int yy = y + i * 10;
        if (yy + 10 < c.top || yy > c.bottom) continue;
        c.g.text(c.font, lines.get(i), x + indent, yy, color, false);
      }
      if (over(c, x + indent, y, w - indent, lines.size() * 10) && linkIn(c.font, lines, x + indent, y, c.mx, c.my) != null) c.cursorLink = "x";
    }

    @Override
    String click(Ctx c, int x, int y, int w, int mx, int my) {
      return linkIn(c.font, lines, x + indent, y, mx, my);
    }

    @Override
    String search() {
      return plain;
    }
  }

  static final class Heading extends Elem {
    final String text;
    final boolean major;

    Heading(Font font, int w, String text, int level) {
      this.text = text;
      major = level > 0;
      h = major ? 22 : 15;
    }

    void draw(Ctx c, int x, int y, int w) {
      var comp = Component.literal(text).withStyle(Style.EMPTY.withBold(major).withColor(major ? GOLD : PALE));
      c.g.text(c.font, comp, x, y + (major ? 8 : 3), 0xffffffff, false);
      if (major) {
        c.g.fill(x, y + 19, x + w, y + 20, LINE);
        c.g.fill(x, y + 19, x + Math.min(w, c.font.width(comp) + 6), y + 20, GOLD);
      }
    }

    @Override
    String search() {
      return text;
    }
  }

  static Elem bullets(String page, Guide.Block b, int w, Font font) {
    var items = b.arr("items");
    var parts = new ArrayList<Text>();
    var sb = new StringBuilder();
    int n = 0, total = 0;
    for (var e : items) {
      var t = new Text(font, w - 10, tx(page, b, "" + n++, e.getAsString()), 0, TEXT, 1);
      parts.add(t);
      total += t.h;
      sb.append(t.plain).append(' ');
    }
    int totalH = total + 3;
    String search = sb.toString();
    var out = new Elem() {
      void draw(Ctx c, int x, int y, int w) {
        int yy = y;
        for (var t : parts) {
          if (yy + t.h >= c.top && yy <= c.bottom) {
            c.g.fill(x + 2, yy + 3, x + 5, yy + 6, GOLD);
            t.draw(c, x + 10, yy, w - 10);
          }
          yy += t.h;
        }
      }

      @Override
      String click(Ctx c, int x, int y, int w, int mx, int my) {
        int yy = y;
        for (var t : parts) {
          if (my >= yy && my < yy + t.h) return t.click(c, x + 10, yy, w - 10, mx, my);
          yy += t.h;
        }
        return null;
      }

      @Override
      String search() {
        return search;
      }
    };
    out.h = totalH;
    return out;
  }

  /** Key-value rows and general tables share one implementation: columns sized to their content, cells wrapped. */
  static final class Rows extends Elem {
    final List<List<List<FormattedCharSequence>>> cells = new ArrayList<>();
    final List<List<FormattedCharSequence>> head = new ArrayList<>();
    final int[] colW;
    final List<Integer> rowH = new ArrayList<>();
    final boolean table;
    final String plain;

    Rows(String page, Guide.Block b, int w, Font font, boolean table) {
      this.table = table;
      var sb = new StringBuilder();
      var hd = b.arr("head");
      var rows = b.arr("rows");
      int cols = table ? Math.max(hd.size(), rows.isEmpty() ? 0 : rows.get(0).getAsJsonArray().size()) : 2;
      int[] nat = new int[cols];
      var texts = new ArrayList<String[]>();
      String[] hs = new String[cols];
      for (int c = 0; c < cols; c++) {
        hs[c] = table && c < hd.size() ? tx(page, b, "h" + c, hd.get(c).getAsString()) : "";
        nat[c] = Math.max(nat[c], font.width(Guide.strip(hs[c])));
      }
      int r = 0;
      for (var row : rows) {
        var arr = row.getAsJsonArray();
        var line = new String[cols];
        for (int c = 0; c < cols; c++) {
          line[c] = c < arr.size() ? tx(page, b, r + "." + c, arr.get(c).getAsString()) : "";
          nat[c] = Math.max(nat[c], font.width(Guide.strip(line[c])));
          sb.append(Guide.strip(line[c])).append(' ');
        }
        texts.add(line);
        r++;
      }
      int pad = 8, avail = w - cols * pad, total = 0;
      for (int v : nat) total += v;
      colW = new int[cols];
      for (int c = 0; c < cols; c++) {
        if (total <= avail) colW[c] = nat[c] + pad + (cols > 0 ? (avail - total) / cols : 0);
        else colW[c] = Math.max(30, nat[c] * avail / Math.max(1, total)) + pad;
        if (!table && c == 0) colW[c] = Math.min(colW[c], (int) (w * .4f));
        // A header never wraps in the middle of a word: its column keeps at least the header's own width.
        if (table && c < hd.size()) colW[c] = Math.max(colW[c], font.width(Guide.strip(hs[c])) + pad);
      }
      if (!table) {
        colW[0] = Math.min(Math.max(colW[0], 50), (int) (w * .4f));
        colW[1] = w - colW[0];
      } else {
        int sum = 0;
        for (int v : colW) sum += v;
        if (sum > w) colW[cols - 1] = Math.max(40, colW[cols - 1] - (sum - w));
      }
      h = 2;
      if (table) {
        var hl = new ArrayList<FormattedCharSequence>();
        for (int c = 0; c < cols; c++) {
          var l = wrap(font, "**" + hs[c] + "**", colW[c] - pad, GOLD);
          head.add(l);
        }
        int hh = 3;
        for (var l : head) hh = Math.max(hh, l.size() * 10 + 4);
        rowH.add(hh);
        h += hh;
      }
      for (var line : texts) {
        var rowCells = new ArrayList<List<FormattedCharSequence>>();
        int rh = 14;
        for (int c = 0; c < cols; c++) {
          var l = wrap(font, !table && c == 0 ? "**" + line[c] + "**" : line[c], colW[c] - pad, !table && c == 0 ? GOLD : TEXT);
          rowCells.add(l);
          rh = Math.max(rh, l.size() * 10 + 4);
        }
        cells.add(rowCells);
        rowH.add(rh);
        h += rh;
      }
      plain = sb.toString();
    }

    void draw(Ctx c, int x, int y, int w) {
      int yy = y + 1, ri = 0;
      if (table) {
        int hh = rowH.get(0);
        c.g.fill(x, yy, x + w, yy + hh, 0xff2a1d2c);
        int cx = x;
        for (int col = 0; col < colW.length; col++) {
          var l = head.get(col);
          for (int i = 0; i < l.size(); i++) c.g.text(c.font, l.get(i), cx + 4, yy + 3 + i * 10, GOLD, false);
          cx += colW[col];
        }
        yy += hh;
        ri = 1;
      }
      int n = 0;
      for (var row : cells) {
        int rh = rowH.get(ri++);
        if (yy + rh >= c.top && yy <= c.bottom) {
          if (n % 2 == 0) c.g.fill(x, yy, x + w, yy + rh, 0x18ffe5b4);
          int cx = x;
          for (int col = 0; col < colW.length; col++) {
            var l = row.get(col);
            for (int i = 0; i < l.size(); i++) c.g.text(c.font, l.get(i), cx + 4, yy + 3 + i * 10, TEXT, false);
            cx += colW[col];
          }
        }
        yy += rh;
        n++;
      }
      c.g.fill(x, y + h - 1, x + w, y + h, LINE);
    }

    @Override
    String click(Ctx c, int x, int y, int w, int mx, int my) {
      int yy = y + 1, ri = table ? 1 : 0;
      if (table) yy += rowH.get(0);
      for (var row : cells) {
        int rh = rowH.get(ri++);
        if (my >= yy && my < yy + rh) {
          int cx = x;
          for (int col = 0; col < colW.length; col++) {
            var hit = linkIn(c.font, row.get(col), cx + 4, yy + 3, mx, my);
            if (hit != null) return hit;
            cx += colW[col];
          }
        }
        yy += rh;
      }
      return null;
    }

    @Override
    String search() {
      return plain;
    }
  }

  /** A picture from textures/gui, or a placeholder card when it has not been captured yet. */
  static final class Image extends Elem {
    final String src, shot;
    final int iw, ih;
    final List<FormattedCharSequence> cap;
    final int dw, dh;

    Image(String page, Guide.Block b, int w, Font font) {
      shot = b.str("shot", "");
      src = b.str("src", shot.isEmpty() ? "" : "guide/" + shot);
      iw = b.num("w", 320);
      ih = b.num("h", 180);
      int max = Math.min(w, b.num("max", 480));
      dw = iw <= max ? (iw * 2 <= max && iw < 160 ? iw * 2 : iw) : max;
      dh = ih * dw / iw;
      String c = tx(page, b, "cap", b.str("cap", ""));
      cap = c.isEmpty() ? List.of() : wrap(font, c, w - 8, MUTED);
      h = dh + 8 + cap.size() * 10 + (cap.isEmpty() ? 0 : 3);
    }

    void draw(Ctx c, int x, int y, int w) {
      int ox = x + (w - dw) / 2, oy = y + 4;
      if (!src.isEmpty() && UiKit.has(src)) {
        c.g.fill(ox - 1, oy - 1, ox + dw + 1, oy + dh + 1, 0x40000000);
        c.g.blit(RenderPipelines.GUI_TEXTURED, UiKit.tex(src), ox, oy, 0f, 0f, dw, dh, iw, ih, iw, ih);
      } else {
        card(c, false, ox, oy, dw, dh);
        c.g.fill(ox + 8, oy + 8, ox + dw - 8, oy + dh - 8, 0x30ffe5b4);
        c.g.centeredText(c.font, Component.literal(TC.s("Illustration pending")), ox + dw / 2, oy + dh / 2 - 4, MUTED);
      }
      for (int i = 0; i < cap.size(); i++) c.g.centeredText(c.font, cap.get(i), x + w / 2, oy + dh + 5 + i * 10, MUTED);
    }
  }

  static final class Callout extends Elem {
    final List<FormattedCharSequence> lines;
    final int color;
    final String label;
    final String plain;

    Callout(Font font, int w, String kind, String text) {
      color = switch (kind) {
        case "warn" -> RED;
        case "lore" -> 0xffc88cfb;
        default -> GREEN;
      };
      label = TC.s(switch (kind) {
        case "warn" -> T.n("Warning");
        case "lore" -> T.n("Lore");
        default -> T.n("Tip");
      });
      lines = wrap(font, text, w - 16, TEXT);
      h = lines.size() * 10 + 18;
      plain = Guide.strip(text);
    }

    void draw(Ctx c, int x, int y, int w) {
      c.g.fill(x, y + 2, x + w, y + h - 2, 0x30000000 | (color & 0xffffff) >> 2);
      c.g.fill(x, y + 2, x + 2, y + h - 2, color);
      c.g.text(c.font, label, x + 8, y + 5, color, false);
      for (int i = 0; i < lines.size(); i++) c.g.text(c.font, lines.get(i), x + 8, y + 15 + i * 10, TEXT, false);
    }

    @Override
    String click(Ctx c, int x, int y, int w, int mx, int my) {
      return linkIn(c.font, lines, x + 8, y + 15, mx, my);
    }

    @Override
    String search() {
      return plain;
    }
  }

  /** A card that opens another page: icon, title, summary. */
  static final class Card extends Elem {
    final String page;
    final Guide.Header target;
    final List<FormattedCharSequence> sum;
    final ItemStack icon;
    final boolean tall;

    Card(Font font, int w, String page, boolean tall) {
      this.page = page;
      this.tall = tall;
      target = Guide.index().pages.get(page);
      icon = target == null ? ItemStack.EMPTY : stack(target.icon());
      sum = target == null ? List.of() : wrap(font, Guide.summary(target), w - 46, MUTED);
      h = Math.max(26, 16 + Math.min(2, sum.size()) * 10) + 4;
    }

    void draw(Ctx c, int x, int y, int w) {
      boolean hot = over(c, x, y, w, h - 3);
      card(c, hot, x, y, w, h - 2);
      c.g.fakeItem(icon, x + 9, y + (h - 2 - 16) / 2);
      if (target == null) return;
      boolean locked = locked(c);
      c.g.text(c.font, Guide.title(target), x + 32, y + 6, locked ? MUTED : hot ? PALE : GOLD, false);
      if (locked) c.g.text(c.font, TC.s("Locked until Blood Level %s", target.unlock()), x + 32, y + 17, RED, false);
      else for (int i = 0; i < Math.min(2, sum.size()); i++) c.g.text(c.font, sum.get(i), x + 32, y + 17 + i * 10, MUTED, false);
      if (hot) c.cursorLink = "x";
    }

    boolean locked(Ctx c) {
      return target != null && target.unlock() > 0 && (c.progress == null ? 0 : c.progress.level()) < target.unlock()
          && !(Minecraft.getInstance().player != null && Minecraft.getInstance().player.isCreative());
    }

    @Override
    String click(Ctx c, int x, int y, int w, int mx, int my) {
      return target == null || my >= y + h - 2 ? null : page;
    }

    @Override
    String search() {
      return target == null ? "" : Guide.title(target);
    }
  }

  static final class Index extends Elem {
    final List<Card> cards = new ArrayList<>();

    Index(Font font, int w, String cat) {
      for (var cg : Guide.index().categories)
        if (cg.id().equals(cat)) for (var p : cg.pages()) cards.add(new Card(font, w, p.id(), false));
      for (var cd : cards) h += cd.h;
    }

    void draw(Ctx c, int x, int y, int w) {
      int yy = y;
      for (var cd : cards) {
        if (yy + cd.h >= c.top && yy <= c.bottom) cd.draw(c, x, yy, w);
        yy += cd.h;
      }
    }

    @Override
    String click(Ctx c, int x, int y, int w, int mx, int my) {
      int yy = y;
      for (var cd : cards) {
        if (my >= yy && my < yy + cd.h) return cd.click(c, x, yy, w, mx, my);
        yy += cd.h;
      }
      return null;
    }
  }

  /** The progress checklist: done steps ticked, the next one highlighted. */
  static final class Check extends Elem {
    final List<String> ids = new ArrayList<>();
    final List<List<FormattedCharSequence>> lines = new ArrayList<>();
    final List<String> hints = new ArrayList<>();

    Check(String page, Guide.Block b, int w, Font font) {
      int n = 0;
      for (var e : b.arr("steps")) {
        var o = e.getAsJsonObject();
        String id = o.get("id").getAsString();
        ids.add(id);
        String label = o.has("text") ? tx(page, b, "" + n, o.get("text").getAsString()) : Guide.milestone(id);
        lines.add(wrap(font, label, w - 30, TEXT));
        hints.add(Guide.hint(id));
        n++;
      }
      h = 4;
      for (var l : lines) h += Math.max(16, l.size() * 10 + 6);
    }

    void draw(Ctx c, int x, int y, int w) {
      var p = c.progress;
      int yy = y + 2;
      boolean nextFound = false;
      for (int i = 0; i < ids.size(); i++) {
        boolean done = p != null && p.done(ids.get(i));
        boolean next = !done && !nextFound;
        if (next) nextFound = true;
        var l = lines.get(i);
        int rh = Math.max(16, l.size() * 10 + 6);
        if (next) {
          c.g.fill(x, yy, x + w, yy + rh, 0x30e3ad66);
          c.g.fill(x, yy, x + 2, yy + rh, GOLD);
        }
        int bx = x + 6, by = yy + (rh - 10) / 2;
        c.g.fill(bx, by, bx + 10, by + 10, done ? 0xff1f4a30 : 0xff120c16);
        c.g.outline(bx, by, 10, 10, done ? GREEN : next ? GOLD : LINE);
        if (done) {
          c.g.fill(bx + 2, by + 5, bx + 4, by + 8, GREEN);
          c.g.fill(bx + 4, by + 6, bx + 8, by + 3, GREEN);
          c.g.fill(bx + 4, by + 5, bx + 5, by + 8, GREEN);
          c.g.fill(bx + 5, by + 4, bx + 6, by + 7, GREEN);
          c.g.fill(bx + 6, by + 3, bx + 8, by + 5, GREEN);
        }
        int ty = yy + (rh - l.size() * 10) / 2 + 1;
        for (int k = 0; k < l.size(); k++) c.g.text(c.font, l.get(k), x + 22, ty + k * 10, done ? MUTED : next ? PALE : TEXT, false);
        if (next && !hints.get(i).isEmpty() && over(c, x, yy, w, rh))
          c.g.setTooltipForNextFrame(c.font, Component.literal(hints.get(i)), c.mx, c.my);
        yy += rh;
      }
    }

    @Override
    String click(Ctx c, int x, int y, int w, int mx, int my) {
      int yy = y + 2;
      for (var l : lines) {
        int rh = Math.max(16, l.size() * 10 + 6);
        if (my >= yy && my < yy + rh) return linkIn(c.font, l, x + 22, yy + (rh - l.size() * 10) / 2 + 1, mx, my);
        yy += rh;
      }
      return null;
    }
  }

  /** A large icon of one item with its name and a short text. */
  static final class ItemElem extends Elem {
    final ItemStack stack;
    final List<FormattedCharSequence> lines;
    final String name;

    ItemElem(String page, Guide.Block b, int w, Font font, String text) {
      stack = stack(b.str("id", ""));
      name = stack.isEmpty() ? "?" : stack.getHoverName().getString();
      lines = text.isEmpty() ? List.of() : wrap(font, text, w - 72, TEXT);
      h = Math.max(60, 22 + lines.size() * 10 + 6);
    }

    void draw(Ctx c, int x, int y, int w) {
      card(c, false, x, y + 2, w, h - 4);
      float bob = (float) Math.sin(c.time * .06) * 1.5f;
      c.g.pose().pushMatrix();
      c.g.pose().translate(x + 12, y + 10 + bob);
      c.g.pose().scale(3f, 3f);
      c.g.fakeItem(stack, 0, 0);
      c.g.pose().popMatrix();
      if (over(c, x + 12, y + 10, 48, 48)) c.tip = stack;
      c.g.text(c.font, name, x + 66, y + 9, GOLD, false);
      for (int i = 0; i < lines.size(); i++) c.g.text(c.font, lines.get(i), x + 66, y + 22 + i * 10, TEXT, false);
    }

    @Override
    String click(Ctx c, int x, int y, int w, int mx, int my) {
      return linkIn(c.font, lines, x + 66, y + 22, mx, my);
    }

    @Override
    String search() {
      return name;
    }
  }

  static final class ItemRow extends Elem {
    final List<ItemStack> stacks = new ArrayList<>();

    ItemRow(Guide.Block b, int w, Font font) {
      for (var e : b.arr("ids")) stacks.add(stack(e.getAsString()));
      int per = Math.max(1, (w - 4) / 20);
      h = (stacks.size() + per - 1) / per * 20 + 8;
    }

    void draw(Ctx c, int x, int y, int w) {
      int per = Math.max(1, (w - 4) / 20);
      for (int i = 0; i < stacks.size(); i++) slot(c, stacks.get(i), x + 4 + (i % per) * 20, y + 4 + (i / per) * 20);
    }
  }

  // --------------------------------------------------------------------------------- recipes

  /** One recipe shown from the JSON the mod ships, so it cannot drift from the game. */
  static final class RecipeElem extends Elem {
    final List<RecipeView> views = new ArrayList<>();

    RecipeElem(Guide.Block b, int w, Font font) {
      int max = b.num("max", 2);
      var files = new ArrayList<String>();
      if (!b.str("id", "").isEmpty()) files.add(b.str("id", ""));
      else files.addAll(Guide.recipesFor(b.str("result", "")));
      for (var f : files) {
        var v = RecipeView.of(f);
        if (v != null && views.size() < max) views.add(v);
      }
      for (var v : views) h += v.height() + 4;
      if (views.isEmpty()) h = 14;
    }

    void draw(Ctx c, int x, int y, int w) {
      if (views.isEmpty()) {
        c.g.text(c.font, TC.s("Recipe not available"), x, y + 2, MUTED, false);
        return;
      }
      int yy = y;
      for (var v : views) {
        v.draw(c, x, yy, w);
        yy += v.height() + 4;
      }
    }

    @Override
    String search() {
      var sb = new StringBuilder();
      for (var v : views) sb.append(v.out.getHoverName().getString()).append(' ');
      return sb.toString();
    }
  }

  /** The ingredients of a recipe as stacks (several for a tag) and its result. */
  static final class RecipeView {
    final String kind;
    final List<List<ItemStack>> in = new ArrayList<>();
    final int cols, rows;
    final ItemStack out;
    final String label;

    RecipeView(String kind, int cols, int rows, ItemStack out, String label) {
      this.kind = kind;
      this.cols = cols;
      this.rows = rows;
      this.out = out;
      this.label = label;
    }

    int height() {
      return kind.equals("grid") ? 70 : 44;
    }

    static List<ItemStack> alts(JsonElement e) {
      var list = new ArrayList<ItemStack>();
      if (e == null) return list;
      if (e.isJsonArray()) {
        for (var x : e.getAsJsonArray()) list.addAll(alts(x));
        return list;
      }
      if (e.isJsonObject()) {
        var o = e.getAsJsonObject();
        return alts(o.has("item") ? o.get("item") : o.get("tag"));
      }
      String id = e.getAsString();
      if (id.startsWith("#")) {
        var key = TagKey.create(Registries.ITEM, Identifier.parse(id.substring(1)));
        BuiltInRegistries.ITEM.get(key).ifPresent(set -> {
          int n = 0;
          for (var holder : set) if (n++ < 12) list.add(new ItemStack(holder.value()));
        });
        if (list.isEmpty()) list.add(new ItemStack(net.minecraft.world.item.Items.BARRIER));
      } else list.add(stack(id));
      return list;
    }

    static RecipeView of(String file) {
      JsonObject j = Guide.recipeJson(file);
      if (j == null) return null;
      String type = j.get("type").getAsString().replace("minecraft:", "");
      var res = j.get("result");
      String rid = res.isJsonObject() ? res.getAsJsonObject().get("id").getAsString() : res.getAsString();
      var out = stack(rid);
      if (res.isJsonObject() && res.getAsJsonObject().has("count")) out.setCount(res.getAsJsonObject().get("count").getAsInt());
      switch (type) {
        case "crafting_shaped" -> {
          var v = new RecipeView("grid", 3, 3, out, T.n("Crafting table"));
          var pattern = j.getAsJsonArray("pattern");
          var key = j.getAsJsonObject("key");
          for (int r = 0; r < 3; r++)
            for (int c = 0; c < 3; c++) {
              String row = r < pattern.size() ? pattern.get(r).getAsString() : "";
              char ch = c < row.length() ? row.charAt(c) : ' ';
              v.in.add(ch == ' ' || !key.has("" + ch) ? List.of() : alts(key.get("" + ch)));
            }
          return v;
        }
        case "crafting_shapeless" -> {
          var v = new RecipeView("grid", 3, 3, out, T.n("Crafting table, shapeless"));
          for (var e : j.getAsJsonArray("ingredients")) v.in.add(alts(e));
          while (v.in.size() < 9) v.in.add(List.of());
          return v;
        }
        case "smithing_transform" -> {
          var v = new RecipeView("smith", 3, 1, out, T.n("Smithing table"));
          v.in.add(alts(j.get("template")));
          v.in.add(alts(j.get("base")));
          v.in.add(alts(j.get("addition")));
          return v;
        }
        default -> {
          var v = new RecipeView("single", 1, 1, out, type.equals("blasting") ? T.n("Blast furnace") : type.equals("smelting") ? T.n("Furnace") : T.n("Stonecutter"));
          v.in.add(alts(j.get("ingredient")));
          return v;
        }
      }
    }

    void draw(Ctx c, int x, int y, int w) {
      card(c, false, x, y, w, height());
      c.g.text(c.font, TC.s(label), x + 8, y + 6, MUTED, false);
      int phase = (int) (c.time / 30);
      int gx = x + w / 2 - 66, gy = y + (kind.equals("grid") ? 14 : 18);
      if (kind.equals("grid")) {
        gx = x + Math.max(8, w / 2 - 78);
        for (int i = 0; i < 9; i++) show(c, in.get(i), gx + (i % 3) * 20, gy + (i / 3) * 20, phase + i);
        arrow(c, gx + 66, gy + 20);
        slot(c, out, gx + 92, gy + 20);
      } else if (kind.equals("smith")) {
        gx = x + Math.max(8, w / 2 - 90);
        for (int i = 0; i < 3; i++) {
          show(c, in.get(i), gx + i * 22, gy + 4, phase + i);
          if (i < 2) c.g.text(c.font, "+", gx + i * 22 + 19, gy + 8, GOLD, false);
        }
        arrow(c, gx + 72, gy + 4);
        slot(c, out, gx + 98, gy + 4);
      } else {
        gx = x + Math.max(8, w / 2 - 50);
        show(c, in.get(0), gx, gy + 4, phase);
        arrow(c, gx + 24, gy + 4);
        slot(c, out, gx + 50, gy + 4);
      }
    }

    static void show(Ctx c, List<ItemStack> list, int x, int y, int phase) {
      slot(c, list.isEmpty() ? ItemStack.EMPTY : list.get(phase % list.size()), x, y);
    }

    static void arrow(Ctx c, int x, int y) {
      c.g.fill(x, y + 7, x + 14, y + 9, GOLD);
      c.g.fill(x + 10, y + 4, x + 12, y + 12, GOLD);
      c.g.fill(x + 12, y + 5, x + 14, y + 11, GOLD);
      c.g.fill(x + 14, y + 6, x + 15, y + 10, GOLD);
    }
  }

  // ---------------------------------------------------------------------------------- entities

  /** A rotating live model of a creature, shown only while it is on screen. */
  static class EntityElem extends Elem {
    final String id;
    final int boss;
    final List<FormattedCharSequence> lines;
    LivingEntity entity;
    boolean failed;
    final String title;

    EntityElem(String page, Guide.Block b, int w, Font font, String text) {
      id = b.str("id", "");
      boss = b.num("boss", -1);
      lines = text.isEmpty() ? List.of() : wrap(font, text, w - 140, TEXT);
      title = b.str("name", "");
      h = Math.max(120, 24 + lines.size() * 10 + 8);
    }

    LivingEntity create() {
      var mc = Minecraft.getInstance();
      if (mc.level == null) return null;
      try {
        if (boss >= 0) {
          var e = Dread.BOSS.get().create(mc.level, EntitySpawnReason.LOAD);
          if (e != null) e.setKind(boss);
          return e;
        }
        var type = BuiltInRegistries.ENTITY_TYPE.getOptional(Identifier.parse(id.contains(":") ? id : "noctis:" + id));
        if (type.isEmpty()) return null;
        var e = type.get().create(mc.level, EntitySpawnReason.LOAD);
        return e instanceof LivingEntity l ? l : null;
      } catch (RuntimeException ex) {
        return null;
      }
    }

    void draw(Ctx c, int x, int y, int w) {
      card(c, false, x, y + 2, 130, h - 4);
      if (entity == null && !failed) {
        entity = create();
        failed = entity == null;
      }
      if (entity != null) {
        entity.tickCount = (int) c.time;
        float bh = Math.max(.5f, entity.getBbHeight()), bw = Math.max(.4f, entity.getBbWidth());
        int size = (int) Math.max(8, Math.min((h - 30) / bh, 100 / (bw * 1.3f)));
        InventoryScreen.renderEntityInInventoryFollowsAngle(c.g, x + 6, y + 8, x + 124, y + h - 8, size, 0.0625f, (c.time * 1.6f % 360f) / 20f, -0.08f, entity);
      } else c.g.centeredText(c.font, Component.literal("?"), x + 65, y + h / 2, MUTED);
      for (int i = 0; i < lines.size(); i++) c.g.text(c.font, lines.get(i), x + 140, y + 10 + i * 10, TEXT, false);
    }

    @Override
    String click(Ctx c, int x, int y, int w, int mx, int my) {
      return linkIn(c.font, lines, x + 140, y + 10, mx, my);
    }
  }

  static EntityElem entityOf(String page, Guide.Block b, int w, Font font, String text) {
    return new EntityElem(page, b, w, font, text);
  }

  // --------------------------------------------------------------------------------- dynamic blocks

  static String kindName(Arts.Kind k) {
    return TC.s(switch (k) {
      case ATTACK -> T.n("Attack");
      case FORM -> T.n("Form");
      case BUFF -> T.n("Buff");
      case CONTROL -> T.n("Control");
      case SUMMON -> T.n("Summon");
      case TRAP -> T.n("Trap");
    });
  }

  /** Cards for the arts of a pact (line "common") or of one bloodline. */
  static final class Arts_ extends Elem {
    final List<Integer> idx = new ArrayList<>();
    final List<List<FormattedCharSequence>> info = new ArrayList<>();
    final List<String> meta = new ArrayList<>();
    final StringBuilder plain = new StringBuilder();

    Arts_(Guide.Block b, int w, Font font) {
      int pact = b.num("pact", 0);
      String line = b.str("line", "common");
      for (int i = 0; i < Arts.ALL.size(); i++) {
        var a = Arts.ALL.get(i);
        boolean ok = line.equals("common") ? a.line() < 0 && a.pact() == pact : a.line() >= 0 && Bloodline.LINES[a.line()].id().equals(line);
        if (!ok) continue;
        idx.add(i);
        info.add(wrap(font, a.text(), w - 40, TEXT));
        meta.add(TC.s("%s • Blood Level %s • Cost %s %s • Cooldown %ss", kindName(a.kind()), a.level(), a.cost(), Noctis.energy(a.pact()), a.cooldown()));
        plain.append(a.label()).append(' ').append(a.text()).append(' ');
      }
      h = 2;
      for (var l : info) h += 28 + l.size() * 10;
    }

    void draw(Ctx c, int x, int y, int w) {
      int yy = y;
      for (int n = 0; n < idx.size(); n++) {
        var a = Arts.ALL.get(idx.get(n));
        int rh = 28 + info.get(n).size() * 10;
        if (yy + rh >= c.top && yy <= c.bottom) {
          card(c, false, x, yy, w, rh - 2);
          UiKit.art(c.g, idx.get(n), x + 8, yy + 8, a.line() < 0 ? 0xffe3ad66 : 0xff9ad0ff);
          c.g.text(c.font, a.label(), x + 32, yy + 6, GOLD, false);
          c.g.text(c.font, meta.get(n), x + 32, yy + 16, MUTED, false);
          for (int i = 0; i < info.get(n).size(); i++) c.g.text(c.font, info.get(n).get(i), x + 32, yy + 27 + i * 10, TEXT, false);
        }
        yy += rh;
      }
    }

    @Override
    String search() {
      return plain.toString();
    }
  }

  /** The identity card of a bloodline, read from the registry so it always matches the game. */
  static final class BloodlineElem extends Elem {
    final int line;
    final Bloodline.Line l;
    final List<String[]> rows = new ArrayList<>();
    final List<List<FormattedCharSequence>> wraps = new ArrayList<>();
    final List<ItemStack> gear = new ArrayList<>();

    BloodlineElem(Guide.Block b, int w, Font font) {
      int found = 0;
      for (int i = 0; i < Bloodline.LINES.length; i++) if (Bloodline.LINES[i].id().equals(b.str("line", ""))) found = i;
      line = found;
      l = Bloodline.LINES[line];
      rows.add(new String[] {TC.s("Motto"), "\"" + l.s("motto") + "\""});
      rows.add(new String[] {TC.s("Passive"), l.s("passive")});
      rows.add(new String[] {TC.s("Set bonus"), l.s("bonus")});
      rows.add(new String[] {TC.s("Signature art"), l.s("art") + ": " + l.s("artInfo")});
      rows.add(new String[] {TC.s("Home"), l.s("home")});
      for (var r : rows) wraps.add(wrap(font, r[1], w - 140, TEXT));
      gear.add(stack("oath_" + l.id()));
      gear.add(stack(l.weapon()));
      String[] tier = {"initiate_", "", "ascendant_", "exalted_", "eternal_"};
      for (String t : tier) gear.add(stack(t + l.id() + "_chestplate"));
      h = 6;
      for (var x : wraps) h += Math.max(14, x.size() * 10 + 4);
      h += 54;
    }

    void draw(Ctx c, int x, int y, int w) {
      card(c, false, x, y, w, h - 2);
      int hue = 0xff000000 | l.hue();
      c.g.fill(x + 6, y + 6, x + 10, y + h - 8, hue);
      c.g.text(c.font, Component.literal(l.label()).withStyle(Style.EMPTY.withBold(true).withColor(hue)), x + 16, y + 8, 0xffffffff, false);
      int yy = y + 22;
      for (int i = 0; i < rows.size(); i++) {
        c.g.text(c.font, rows.get(i)[0], x + 16, yy, GOLD, false);
        var ws = wraps.get(i);
        for (int k = 0; k < ws.size(); k++) c.g.text(c.font, ws.get(k), x + 122, yy + k * 10, TEXT, false);
        yy += Math.max(14, ws.size() * 10 + 4);
      }
      int gx = x + 16;
      c.g.text(c.font, TC.s("Oath, weapon and the five armour tiers"), gx, yy + 2, MUTED, false);
      for (int i = 0; i < gear.size(); i++) slot(c, gear.get(i), gx + i * 22, yy + 14);
    }

    @Override
    String search() {
      var sb = new StringBuilder(l.label());
      for (var r : rows) sb.append(' ').append(r[1]);
      return sb.toString();
    }
  }

  /** Numbers of a Dread boss (kind index into Dread.KINDS) read from the code that fights. */
  static final class BossElem extends EntityElem {
    final List<String[]> rows = new ArrayList<>();

    BossElem(Guide.Block b, int w, Font font) {
      super("", b, w, font, "");
      var k = Dread.KINDS[boss];
      rows.add(new String[] {TC.s("Health"), "" + k.hp()});
      rows.add(new String[] {TC.s("Armor"), "" + k.armor()});
      rows.add(new String[] {TC.s("Made for Blood Level"), "" + Dread.LEVEL[boss]});
      rows.add(new String[] {TC.s("Damage multiplier"), "x" + Dread.DAMAGE[boss]});
      rows.add(new String[] {TC.s("Phases"), "" + k.pools().length});
      int sig = Dread.SIGNATURE[boss] - Dread.FEATHERS;
      String warn = TC.s(Dread.WARN[sig]).replaceAll("§.", "");
      rows.add(new String[] {TC.s("Signature attack"), warn});
      lines0 = new ArrayList<>();
      for (var r : rows) lines0.add(wrap(font, r[1], w - 140 - 100, TEXT));
      int need = 10;
      for (var l : lines0) need += Math.max(14, l.size() * 10 + 4);
      h = Math.max(120, need + 8);
    }

    final List<List<FormattedCharSequence>> lines0;

    @Override
    void draw(Ctx c, int x, int y, int w) {
      super.draw(c, x, y, w);
      int yy = y + 8;
      for (int i = 0; i < rows.size(); i++) {
        c.g.text(c.font, rows.get(i)[0], x + 140, yy, GOLD, false);
        var l = lines0.get(i);
        for (int k = 0; k < l.size(); k++) c.g.text(c.font, l.get(k), x + 140 + 100, yy + k * 10, TEXT, false);
        yy += Math.max(14, l.size() * 10 + 4);
      }
    }
  }

  static String habitat(Fiends.Kind k) {
    String where;
    if (k.biomes().startsWith("overworld:")) where = TC.s("Stalks the Overworld: %s", Codex.biomeName(k.biomes().substring(10)));
    else if (k.limiar())
      where = TC.s("Drifts in the Threshold: %s", String.join(", ", Arrays.stream(k.biomes().substring(7).split(" ")).map(Codex::biomeName).toList()));
    else where = TC.s("Haunts %s", String.join(", ", Arrays.stream(k.biomes().split(" ")).map(Codex::biomeName).toList()));
    return where;
  }

  static String trick(Fiends.Trick t) {
    return TC.s(switch (t) {
      case LEAP -> T.n("Pounces from a distance.");
      case BURN -> T.n("Spits fire.");
      case FREEZE -> T.n("Its touch freezes.");
      case FLY -> T.n("Dives from the sky.");
      case SHRIEK -> T.n("Its wail darkens your sight.");
      case BURROW -> T.n("Vanishes into the sand and rises behind you.");
      case DRAIN -> T.n("Drinks your blood.");
      case SPLIT -> T.n("Breaks into two when wounded.");
      case CHARGE -> T.n("Charges in a straight line.");
      case BLINK -> T.n("Blinks beside you.");
      case SHOOT -> T.n("Looses arrows, some of them burning.");
      case BURST -> T.n("Bursts into a cloud of rot when it dies.");
      case SUMMON -> T.n("Calls its kin to its side.");
      case WARD -> T.n("Heals and shields the creatures around it.");
      case LASH -> T.n("Drags you closer on a chain or a thread.");
      case MIASMA -> T.n("Fouls the air with a poison cloud.");
      case MIRROR -> T.n("Replays the last art you cast, against you.");
      case FERRY -> T.n("Drags you toward deep water and pulls you under.");
      case WEAVE -> T.n("Weaves a blinding mist and steps into it.");
      case SWARM -> T.n("Dives in a flight and dazzles with its light.");
      case OMEN -> T.n("Shy and silver. Its presence soothes. Do not hunt it.");
    });
  }

  /** A creature of the bestiary: live model, habitat, trick, numbers and drops. */
  static final class FiendElem extends EntityElem {
    final List<String[]> rows = new ArrayList<>();
    final List<List<FormattedCharSequence>> wraps = new ArrayList<>();
    final List<ItemStack> drops = new ArrayList<>();
    final List<String> dropText = new ArrayList<>();

    FiendElem(Guide.Block b, int w, Font font) {
      super("", fix(b), w, font, "");
      var k = Fiends.KINDS[Fiends.indexOf(b.str("id", "").replace("noctis:", ""))];
      String depth = k.limiar() ? TC.s("The Threshold") : k.biomes().startsWith("overworld:") ? TC.s("The Overworld") : switch (k.tier()) {
        case 1 -> TC.s("Gehena, outer lands");
        case 2 -> TC.s("Gehena, far lands");
        default -> TC.s("Gehena, deepest caves");
      };
      rows.add(new String[] {TC.s("Habitat"), habitat(k)});
      rows.add(new String[] {TC.s("Realm"), depth});
      rows.add(new String[] {TC.s("Trick"), trick(k.trick())});
      rows.add(new String[] {TC.s("Health"), TC.s("%s hearts (%s HP)", k.maxHealth() / 2, k.maxHealth())});
      rows.add(new String[] {TC.s("Damage"), String.format(Locale.ROOT, "%.0f", k.bite())});
      rows.add(new String[] {TC.s("Moves"), k.flying() ? TC.s("Flies") : TC.s("Walks")});
      for (var r : rows) wraps.add(wrap(font, r[1], w - 140 - 70, TEXT));
      var table = Spoils.TABLE.get(k.id());
      if (table != null)
        for (var d : table) {
          int colon = d.indexOf(':');
          drops.add(stack(d.substring(0, colon)));
          dropText.add(d.substring(colon + 1) + "%");
        }
      int need = 10;
      for (var l : wraps) need += Math.max(14, l.size() * 10 + 4);
      need += drops.isEmpty() ? 0 : 36;
      h = Math.max(124, need + 8);
    }

    static Guide.Block fix(Guide.Block b) {
      return b;
    }

    @Override
    void draw(Ctx c, int x, int y, int w) {
      super.draw(c, x, y, w);
      int yy = y + 8;
      for (int i = 0; i < rows.size(); i++) {
        c.g.text(c.font, rows.get(i)[0], x + 140, yy, GOLD, false);
        var l = wraps.get(i);
        for (int k = 0; k < l.size(); k++) c.g.text(c.font, l.get(k), x + 140 + 70, yy + k * 10, TEXT, false);
        yy += Math.max(14, l.size() * 10 + 4);
      }
      if (!drops.isEmpty()) {
        c.g.text(c.font, TC.s("Drops"), x + 140, yy + 4, GOLD, false);
        for (int i = 0; i < drops.size(); i++) {
          int sx = x + 140 + 70 + i * 40;
          slot(c, drops.get(i), sx, yy + 2);
          c.g.text(c.font, dropText.get(i), sx + 18, yy + 6, MUTED, false);
        }
      }
    }

    @Override
    String search() {
      var sb = new StringBuilder();
      for (var r : rows) sb.append(r[1]).append(' ');
      return sb.toString();
    }
  }

  /** Rites of the Pact Altar: offerings, candles and effect. {@code filter} keeps ids that start with it. */
  static final class RiteList extends Elem {
    final List<Rites.Rite> list = new ArrayList<>();
    final List<List<FormattedCharSequence>> info = new ArrayList<>();

    RiteList(Guide.Block b, int w, Font font) {
      String f = b.str("filter", "");
      for (var r : Rites.ALL) if (riteMatch(f, r.id())) list.add(r);
      for (var r : list) info.add(wrap(font, TC.s("%s candles. %s", r.candles(), TC.s(r.info())), w - 16, TEXT));
      h = 2;
      for (var l : info) h += 48 + l.size() * 10;
    }

    void draw(Ctx c, int x, int y, int w) {
      int yy = y;
      for (int n = 0; n < list.size(); n++) {
        var r = list.get(n);
        int rh = 48 + info.get(n).size() * 10;
        if (yy + rh >= c.top && yy <= c.bottom) {
          card(c, false, x, yy, w, rh - 2);
          c.g.text(c.font, TC.s(r.name()), x + 8, yy + 6, GOLD, false);
          for (int i = 0; i < r.offerings().length; i++) slot(c, stack(r.offerings()[i]), x + 10 + i * 20, yy + 20);
          for (int i = 0; i < info.get(n).size(); i++) c.g.text(c.font, info.get(n).get(i), x + 8, yy + 40 + i * 10, TEXT, false);
        }
        yy += rh;
      }
    }

    @Override
    String search() {
      var sb = new StringBuilder();
      for (var r : list) sb.append(TC.s(r.name())).append(' ').append(TC.s(r.info())).append(' ');
      return sb.toString();
    }
  }

  /** True when the rite id starts with one of the comma-separated prefixes. */
  static boolean riteMatch(String filter, String id) {
    for (String f : filter.split(",")) if (!f.isBlank() && id.startsWith(f.trim())) return true;
    return false;
  }

  /** Cards read from the Blood Web registry: the six spokes, the pact talents or the innate powers. */
  static final class WebList extends Elem {
    final List<String> titles = new ArrayList<>();
    final List<List<FormattedCharSequence>> body = new ArrayList<>();
    final StringBuilder plain = new StringBuilder();

    WebList(Guide.Block b, int w, Font font) {
      String what = b.str("what", "spokes");
      int pact = b.num("pact", 1);
      if (what.equals("spokes")) {
        for (int s = 0; s < 6; s++) {
          var stats = new ArrayList<String>();
          for (var st : Web.THEME[s]) if (!stats.contains(TC.s(st.label))) stats.add(TC.s(st.label));
          var notes = new ArrayList<String>();
          for (String n : Web.NOTABLES[s]) notes.add(TC.s(n));
          var boons = new ArrayList<String>();
          for (var bn : new Web.Boon[] {Web.SPOKE_BOONS[s][0], Web.SPOKE_BOONS[s][1]}) boons.add(TC.s(bn.name()));
          titles.add(TC.s(Web.SPOKES[s]));
          body.add(wrap(font, TC.s("**Raises:** %s", String.join(", ", stats)) + "\n"
              + TC.s("**Notables:** %s", String.join(", ", notes)) + "\n"
              + TC.s("**Boons:** %s", String.join(", ", boons)) + "\n"
              + TC.s("**Keystone:** %s. %s", TC.s(Web.KEYSTONES[s]), TC.s(Web.KEYSTONE_INFO[s])), w - 16, TEXT));
        }
      } else if (what.equals("talents")) {
        for (int n = 0; n < 8; n++) {
          titles.add(TC.s(Noctis.TREE[pact][n]));
          body.add(wrap(font, TC.s(Noctis.LORE[pact][n]), w - 16, TEXT));
        }
      } else {
        for (int n = 0; n < 5; n++) {
          titles.add(TC.s(Powers.NAMES[pact][n]));
          body.add(wrap(font, TC.s("Cost %s %s • Cooldown %ss", Powers.COST[n], Noctis.energy(pact), Powers.CD[n]) + "\n" + TC.s(Powers.INFO[pact][n]), w - 16, TEXT));
        }
      }
      h = 2;
      for (int i = 0; i < titles.size(); i++) {
        h += 18 + body.get(i).size() * 10;
        plain.append(titles.get(i)).append(' ');
      }
    }

    void draw(Ctx c, int x, int y, int w) {
      int yy = y;
      for (int n = 0; n < titles.size(); n++) {
        int rh = 18 + body.get(n).size() * 10;
        if (yy + rh >= c.top && yy <= c.bottom) {
          card(c, false, x, yy, w, rh - 2);
          c.g.text(c.font, titles.get(n), x + 8, yy + 5, GOLD, false);
          for (int i = 0; i < body.get(n).size(); i++) c.g.text(c.font, body.get(n).get(i), x + 8, yy + 17 + i * 10, TEXT, false);
        }
        yy += rh;
      }
    }

    @Override
    String search() {
      return plain.toString();
    }
  }

  /** The recipes of one alchemy station. */
  static final class AlchemyList extends Elem {
    final List<Alchemy.Recipe> list = new ArrayList<>();
    final List<List<FormattedCharSequence>> info = new ArrayList<>();

    AlchemyList(Guide.Block b, int w, Font font) {
      var station = Alchemy.Station.valueOf(b.str("station", "BENCH"));
      for (var r : Alchemy.RECIPES) if (r.station() == station) list.add(r);
      for (var r : list) info.add(wrap(font, r.text(), w - 16, TEXT));
      h = 2;
      for (var l : info) h += 48 + l.size() * 10;
    }

    void draw(Ctx c, int x, int y, int w) {
      int yy = y;
      for (int n = 0; n < list.size(); n++) {
        var r = list.get(n);
        int rh = 48 + info.get(n).size() * 10;
        if (yy + rh >= c.top && yy <= c.bottom) {
          card(c, false, x, yy, w, rh - 2);
          var res = stack(r.result());
          c.g.text(c.font, res.isEmpty() ? r.result() : res.getHoverName().getString(), x + 8, yy + 6, GOLD, false);
          int sx = x + 10;
          for (String in : r.ingredients()) {
            slot(c, stack(in), sx, yy + 20);
            sx += 20;
          }
          RecipeView.arrow(c, sx + 2, yy + 20);
          var o = res.copy();
          o.setCount(r.count());
          slot(c, o, sx + 22, yy + 20);
          for (int i = 0; i < info.get(n).size(); i++) c.g.text(c.font, info.get(n).get(i), x + 8, yy + 40 + i * 10, TEXT, false);
        }
        yy += rh;
      }
    }

    @Override
    String search() {
      var sb = new StringBuilder();
      for (var r : list) sb.append(r.text()).append(' ');
      return sb.toString();
    }
  }

  /** Plain text of a block for the search index, in the player's language. */
  static String searchText(String page, Guide.Block b) {
    var sb = new StringBuilder();
    switch (b.type()) {
      case "arts" -> {
        String line = b.str("line", "common");
        int pact = b.num("pact", 0);
        for (var a : Arts.ALL)
          if (line.equals("common") ? a.line() < 0 && a.pact() == pact : a.line() >= 0 && Bloodline.LINES[a.line()].id().equals(line))
            sb.append(a.label()).append(' ').append(a.text()).append(' ');
      }
      case "bloodline" -> {
        for (var l : Bloodline.LINES)
          if (l.id().equals(b.str("line", ""))) {
            sb.append(l.label());
            for (String f : new String[] {"motto", "passive", "bonus", "art", "artInfo", "home", "weaponName"}) sb.append(' ').append(l.s(f));
          }
      }
      case "boss" -> sb.append(TC.s(Dread.KINDS[b.num("boss", 0)].name()));
      case "fiend" -> {
        int i = Fiends.indexOf(b.str("id", "").replace("noctis:", ""));
        if (i >= 0) sb.append(habitat(Fiends.KINDS[i])).append(' ').append(trick(Fiends.KINDS[i].trick()));
      }
      case "rites" -> {
        for (var r : Rites.ALL) if (riteMatch(b.str("filter", ""), r.id())) sb.append(TC.s(r.name())).append(' ').append(TC.s(r.info())).append(' ');
      }
      case "web" -> sb.append(b.str("what", "spokes"));
      case "alchemy" -> {
        var station = Alchemy.Station.valueOf(b.str("station", "BENCH"));
        for (var r : Alchemy.RECIPES) if (r.station() == station) sb.append(r.text()).append(' ');
      }
      case "recipe" -> {
        var s = stack(b.str("result", ""));
        if (!s.isEmpty()) sb.append(s.getHoverName().getString());
      }
      case "item" -> {
        var s = stack(b.str("id", ""));
        if (!s.isEmpty()) sb.append(s.getHoverName().getString()).append(' ');
        sb.append(Guide.strip(Guide.text(page, b, "", b.str("text", ""))));
      }
      default -> {
        for (var e : Guide.texts(b).entrySet()) sb.append(Guide.strip(Guide.text(page, b, e.getKey(), e.getValue()))).append(' ');
      }
    }
    return sb.toString();
  }
}
