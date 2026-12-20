package br.noctis;

import static br.noctis.Noctis.*;
import static br.noctis.NoctisClient.command;

import java.util.*;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.*;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

final class Grimoire extends Screen {
  static final int GOLD = 0xffe3ad66,
      PALE = 0xffffe5b4,
      TEXT = 0xffd3c1bf,
      MUTED = 0xffac91a2,
      LINE = 0xff694657,
      DARK = 0xff120f1c,
      GREEN = 0xff9cdeb2;
  static final int[] HUE = {0xffc88cfb, 0xffff6578, 0xff72dafa, 0xffffbe5b};
  static final int[][] PASS = {
    {0, 68, 167},
    {2, 130, 167},
    {1, 47, 133},
    {3, 151, 133},
    {6, 99, 138},
    {4, 68, 101},
    {5, 130, 101},
    {7, 99, 71},
    {12, 24, 103},
    {13, 174, 103},
    {14, 42, 69},
    {15, 156, 69}
  };
  static final int[][] ARTS = {
    {-1, 99, 119},
    {8, 64, 93},
    {9, 134, 93},
    {10, 64, 146},
    {11, 134, 146},
    {16, 31, 68},
    {17, 167, 68},
    {18, 31, 171},
    {19, 167, 171}
  };
  static final String[] TABS = {T.n("Pact"), T.n("Blood Web"), T.n("Arts"), T.n("Oaths"), T.n("Journey")};
  static final String[] RECIPE = {
    "",
    T.n("Bowl, redstone dust, spider eye."),
    T.n("Bone, leather, amethyst shard."),
    T.n("Iron ingot, gold ingot, coal.")
  };
  static final String[] RELIC = {"", T.n("Crimson Chalice"), T.n("Moon Fang"), T.n("Dawn Medallion")};
  static final String[] GUIDE = {
    "",
    T.n("Sneak and use an empty hand on animals to feed. Wear a helmet in sunlight."),
    T.n("Hunt monsters to build Fury. Darkness gives you speed."),
    T.n("Focus returns over time and on kills. Reveal foes with Oracle.")
  };
  static final String[] STRONG = {"", T.n("Scarlet Belfry"), T.n("Winter Lodge"), T.n("Ember Bastion")};
  static final String[] STATUS = {T.n("Unbound"), T.n("Crimson"), T.n("Lunar")};
  static final int[] WX = {158, 208, 189, 127, 108},
      WY = {44, 81, 140, 140, 81},
      ICONS = {20, 21, 22, 23, 24};
  Ledger l;
  final boolean wheel;
  int page, selected, clan, hover = -1, ticks;
  boolean confirm;
  int left, top;

  Grimoire(Ledger ledger) {
    super(T.tr("Noctis • Pact Menu"));
    wheel = ledger.entity() == -2;
    update(ledger);
    // Talents, powers and arts moved into the Blood Web; the book keeps lore, clans and journey.
    page = 0;
    clan = Math.max(1, l.path());
  }

  void update(Ledger next) {
    l = next;
    ticks = 0;
    confirm = false;
  }

  float scale;

  protected void init() {
    // The book leaves a strip at the top for the shortcut bar shared with the Web and the Library.
    int bar = nav() ? 24 : 0;
    scale = Math.min(wheel ? 1f : (width - 12) / 316f, (height - 12 - bar) / 226f);
    if (wheel) scale = Math.min(scale, (width - 12) / 316f);
    left = Math.round((width - 316 * scale) / 2);
    top = bar + Math.round((height - bar - 226 * scale) / 2);
  }

  public boolean isPauseScreen() {
    return false;
  }

  public void tick() {
    ticks++;
  }

  int f() {
    return l.path();
  }

  int hue() {
    if (l.line() >= 0) {
      int c = Bloodline.LINES[l.line()].hue();
      return 0xff000000 | ((c & 0xfcfcfc) >>> 2) * 3 + 0x3f3f3f;
    }
    return HUE[f()];
  }

  int[][] nodes() {
    return page == 1 ? PASS : ARTS;
  }

  boolean learned(int i) {
    return Powers.has(l.tree(), i);
  }

  /** A wheel slot exists only when it holds something: an innate power the player has learned or an art they equipped. */
  boolean filled(int i) {
    return l.line() >= 0 && (learned(Powers.ACTIVE[i]) || ArtScreen.art(i) != null);
  }

  boolean ready(int i) {
    return i >= 0 && (l.tree() & NEED[i]) == NEED[i];
  }

  int stage() {
    return l.stage();
  }

  int cost() {
    return learned(6) ? 20 : 30;
  }

  int cooldown(int i) {
    return Math.max(0, ((int) (l.timers() >>> (10 * i) & 1023) - ticks + 19) / 20);
  }

  void tex(GuiGraphicsExtractor g, String id, int x, int y, int w, int h) {
    g.blit(
        RenderPipelines.GUI_TEXTURED,
        Identifier.fromNamespaceAndPath("noctis", "textures/gui/" + id + ".png"),
        x,
        y,
        0,
        0,
        w,
        h,
        w,
        h);
  }

  /** Passive icons: the bloodline's own sheet when it exists, else the pact's. */
  String sigils() {
    if (l.line() >= 0 && UiKit.has("sigils_" + Bloodline.LINES[l.line()].id())) return "sigils_" + Bloodline.LINES[l.line()].id();
    return "sigils" + f();
  }

  void icon(GuiGraphicsExtractor g, int x, int y, int n) {
    g.blit(
        RenderPipelines.GUI_TEXTURED,
        Identifier.fromNamespaceAndPath("noctis", "textures/gui/" + sigils() + ".png"),
        x - 8,
        y - 8,
        n * 16,
        0,
        16,
        16,
        400,
        16);
  }

  // Every text drawn here goes through TC.s: English literals are looked up by their text
  // (tools/i18n.py extracts them from the calls below), anything dynamic is built with TC.s.
  void center(GuiGraphicsExtractor g, String text, int x, int y, int color) {
    g.centeredText(font, TC.s(text), x, y, color);
  }

  void label(GuiGraphicsExtractor g, String text, int x, int y, int color) {
    g.text(font, TC.s(text), x, y, color, false);
  }

  int paragraph(GuiGraphicsExtractor g, String text, int x, int y, int w, int col) {
    for (var line : font.split(Component.literal(TC.s(text)), w)) {
      g.text(font, line, x, y, col, false);
      y += 10;
    }
    return y;
  }

  boolean within(int x, int y, int a, int b, int w, int h) {
    return x >= a && x < a + w && y >= b && y < b + h;
  }

  void button(
      GuiGraphicsExtractor g, String text, int x, int y, int w, boolean lit, boolean enabled) {
    int c = !enabled ? LINE : lit ? GOLD : 0xff935c4c;
    g.fill(x, y, x + w, y + 16, c);
    g.fill(x + 1, y + 1, x + w - 1, y + 15, lit && enabled ? 0xff51263a : 0xff271a29);
    // Translations can be longer than the English: shrink the caption to fit the button.
    String shown = TC.s(text);
    float k = Math.min(1f, (w - 4f) / Math.max(1, font.width(shown)));
    if (k < 1f) {
      g.pose().pushMatrix();
      g.pose().translate(x + w / 2f, y + 4 + (1 - k) * 4);
      g.pose().scale(k, k);
      g.centeredText(font, shown, 0, 0, !enabled ? MUTED : lit ? PALE : TEXT);
      g.pose().popMatrix();
    } else center(g, shown, x + w / 2, y + 4, !enabled ? MUTED : lit ? PALE : TEXT);
  }

  void line(GuiGraphicsExtractor g, int x, int y, int a, int b, int color) {
    int steps = Math.max(Math.abs(x - a), Math.abs(y - b));
    for (int i = 0; i <= steps; i++) {
      int u = x + (a - x) * i / steps, v = y + (b - y) * i / steps;
      g.fill(u, v, u + 2, v + 2, color);
    }
  }

  void node(GuiGraphicsExtractor g, int x, int y, int icon, int color, boolean glow) {
    g.pose().pushMatrix();
    g.pose().translate(x, y);
    float factor = wheel ? 1f : .75f;
    g.pose().scale(factor, factor);
    x = 0;
    y = 0;
    for (int j = -11; j <= 11; j++) {
      int w = Math.min(11, 17 - Math.abs(j));
      g.fill(x - w, y + j, x + w + 1, y + j + 1, color);
      if (Math.abs(j) < 10)
        g.fill(x - w + 2, y + j, x + w - 1, y + j + 1, glow ? 0xff493042 : DARK);
    }
    icon(g, x, y, icon);
    g.pose().popMatrix();
  }

  int hot(int x, int y) {
    if (wheel) {
      for (int i = 0; i < 5; i++) if (filled(i) && Math.hypot(x - WX[i], y - WY[i]) < 20) return i;
      return -1;
    }
    if (page == 1 || page == 2)
      for (var n : nodes()) if (within(x, y, n[1] - 10, n[2] - 10, 21, 21)) return n[0];
    return -2;
  }

  public void extractBackground(GuiGraphicsExtractor g, int x, int y, float a) {
    if (wheel) g.fill(0, 0, width, height, 0x80090514);
    else NightFrame.draw(g, width, height, f()==0?clan:f(),l.line());
  }

  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    screenX = mx;
    screenY = my;
    g.pose().pushMatrix();
    g.pose().translate(left, top);
    g.pose().scale(scale, scale);
    int x = local(mx, left), y = local(my, top);
    hover = hot(x, y);
    if (wheel) dial(g);
    else {
      book(g, x, y);
      if (nav()) keysButton(g, x, y);
    }
    g.pose().popMatrix();
    hoverNav = nav() ? UiKit.nav(g, font, f(), 0, mx, my, 6, 5) : -1;
  }

  String seal(){
    return l.line()<0?"face"+f():"oaths/"+Bloodline.LINES[l.line()].id()+"_seal";
  }
  void dial(GuiGraphicsExtractor g) {
    tex(g, "dial" + f(), 76, 15, 164, 164);
    tex(g, seal(), 138, 77, 40, 40);
    boolean any = false;
    for (int i = 0; i < 5; i++) {
      if (!filled(i)) continue;
      any = true;
      boolean open = true;
      int cd = cooldown(i);
      node(g, WX[i], WY[i], ICONS[i], hover == i ? PALE : open ? hue() : LINE, hover == i);
      var lib = ArtScreen.art(i);
      if (lib != null) UiKit.art(g, Arts.ALL.indexOf(lib), WX[i] - 8, WY[i] - 8, hue());
      if (!open || cd > 0) {
        g.fill(WX[i] - 10, WY[i] - 9, WX[i] + 11, WY[i] + 10, 0xcf100c18);
        center(g, !open ? "X" : cd + "s", WX[i], WY[i] - 4, PALE);
      }
      center(g, "" + (i + 1), WX[i], WY[i] + 10, GOLD);
    }
    g.fill(15, 182, 301, 224, 0xe3110c19);
    if (!any) {
      center(g, l.line() >= 0 ? TC.s("You know no arts yet") : TC.s("No school yet"), 158, 190, hue());
      center(g, l.line() >= 0 ? TC.s("Take one in the Blood Web (J), then equip it in the Art Library (L)") : TC.s("Swear an Oath to learn arts"), 158, 203, PALE);
      center(g, TC.s("K   Pact Menu"), 158, 214, MUTED);
    } else if (hover < 0) {
      center(g, TC.s("QUICK ARTS   /   %s %s", energy(f()), l.energy()), 158, 188, hue());
      center(g, TC.s("Choose an art or press 1 - 5"), 158, 201, PALE);
      center(g, TC.s("V   %s    /    K   Pact Menu", formName(f())), 158, 212, MUTED);
    } else {
      int slot = Powers.ACTIVE[hover];
      var lib = ArtScreen.art(hover);
      if (lib != null) {
        center(
            g,
            TC.s("%s   /   %s %s   %ss", lib.label(), ArtScreen.cost(lib), energy(f()), ArtScreen.cooldown(lib)),
            158,
            186,
            hue());
        int yy = 198;
        for (var s : font.split(Component.literal(lib.text()), 274)) {
          g.centeredText(font, s, 158, yy, TEXT);
          yy += 10;
        }
        return;
      }
      center(
          g,
          learned(slot)
              ? TC.s("%s   /   %s %s   %ss", TC.s(Powers.NAMES[f()][hover]), Powers.cost(l.tree(), hover), energy(f()), Powers.cooldown(l.tree(), hover))
              : TC.s("%s   /   Locked", TC.s(Powers.NAMES[f()][hover])),
          158,
          186,
          hue());
      int y = 198;
      for (var s : font.split(Component.literal(TC.s(Powers.INFO[f()][hover])), 274)) {
        g.centeredText(font, s, 158, y, TEXT);
        y += 10;
      }
    }
  }

  void book(GuiGraphicsExtractor g, int x, int y) {
    tex(g, bookArt(), 0, 0, 316, 226);
    if (l.line() >= 0) {
      g.fill(11,7,38,27,0xff110d15);
      tex(g,seal(),14,7,20,20);
      String house = Bloodline.LINES[l.line()].label();
      float k = Math.min(1f, 72f / font.width(house));
      g.pose().pushMatrix();
      g.pose().translate(39, 13 + (1 - k) * 4);
      g.pose().scale(k, k);
      label(g, house, 0, 0, PALE);
      g.pose().popMatrix();
    }
    center(
        g,
        pactName(f()) + (f() == 0 ? "" : " " + new String[] {"", "I", "II", "III"}[stage()]),
        149,
        13,
        hue());
    label(g, TC.s("Blood Level %s", WebScreen.web == null ? 1 : WebScreen.web.level()), 188, 13, TEXT);
    label(g, "x", 298, 13, GOLD);
    for (int i = 0; i < 5; i++) {
      boolean link = i == 1 || i == 2;
      button(
          g,
          link ? "" : TC.s(TABS[i]),
          11 + i * 59,
          30,
          58,
          i == page || within(x, y, 11 + i * 59, 30, 58, 16),
          f() != 0 || i == 0 || i >= 3);
      if (link) {
        // Doors to the Blood Web and the Art Library: an icon and the name, opening the screen.
        int bx = 11 + i * 59, tw = font.width(TC.s(TABS[i]));
        if (tw+18>58) {
          center(g,TABS[i],bx+29,34,f()==0?MUTED:GOLD);
          continue;
        }
        int ix = bx + (58 - tw - 14) / 2;
        int col = f() == 0 ? MUTED : within(x, y, bx, 30, 58, 16) ? PALE : GOLD;
        if (i == 1) {
          // A tiny constellation: three linked nodes around a centre.
          int cx = ix + 5, cy = 38;
          line(g, cx - 4, cy + 3, cx, cy, col);
          line(g, cx, cy, cx + 4, cy + 3, col);
          line(g, cx, cy, cx, cy - 4, col);
          for (int[] n : new int[][] {{cx - 5, cy + 3}, {cx + 4, cy + 3}, {cx, cy - 5}, {cx, cy}}) g.fill(n[0] - 1, n[1] - 1, n[0] + 2, n[1] + 2, col);
        } else {
          // A small spark for the arts: a four-point star.
          int cx = ix + 5, cy = 38;
          g.fill(cx, cy - 5, cx + 1, cy + 6, col);
          g.fill(cx - 5, cy, cx + 6, cy + 1, col);
          g.fill(cx - 2, cy - 2, cx + 3, cy + 3, col);
          g.fill(cx - 1, cy - 1, cx + 2, cy + 2, 0xffffffff);
        }
        label(g, TABS[i], ix + 14, 34, col);
      }
    }
    if(page==3)relations(g,x,y);else if(page==0)sworn(g,x,y);
    else if (page == 4) journey(g);
    else tree(g, x, y);
    if (f() != 0) {
      int cd = Math.max(0, (l.cooldown() - ticks + 19) / 20);
      label(g, energy(f()) + "  " + l.energy(), 14, 196, hue());
      g.fill(14, 208, 92, 212, LINE);
      g.fill(14, 208, 14 + Math.min(78, 78 * l.energy() / l.cap()), 212, hue());
      button(
          g,
          cd > 0 ? TC.s("Ready in %ss", cd) : formName(f()) + "  " + cost(),
          100,
          196,
          91,
          within(x, y, 100, 196, 91, 16),
          cd == 0 && l.energy() >= cost());
      button(g, "Quick Arts", 196, 196, 109, within(x, y, 196, 196, 109, 16), true);
    } else center(g, "Craft a relic, then use it to bind your soul.", 158, 201, GOLD);
  }

  /** Each sworn bloodline brings its own book art; unsworn players see the pact's. */
  String bookArt() {
    int line = l.line();
    if (line >= 0) {
      String id = "book_" + Bloodline.LINES[line].id();
      var key = Identifier.fromNamespaceAndPath("noctis", "textures/gui/" + id + ".png");
      if (net.minecraft.client.Minecraft.getInstance()
          .getResourceManager()
          .getResource(key)
          .isPresent()) return id;
    }
    return "book" + f();
  }

  int chapterIndex = 0;
  boolean lands;

  void journey(GuiGraphicsExtractor g) {
    int wins = l.rep() >> 24 & 7;
    int stage = (int) (l.timers() >> 50 & 3), royals = (int) (l.timers() >> 52 & 7);
    int lvl = WebScreen.web == null ? 1 : WebScreen.web.level();
    String[] names = {
      T.n("Bind a pact"),
      T.n("First hunt"),
      T.n("Cross the veil"),
      T.n("Blood alchemy"),
      T.n("Awakening II"),
      T.n("The Sovereigns"),
      T.n("Ascension III")
    };
    boolean[] done = {
      f() != 0,
      lvl >= Noctis.FIRST_STEPS,
      l.blessing() != 0,
      (l.timers() >> 55 & 1) != 0,
      l.stage() >= 2,
      wins == 7,
      l.stage() >= 3
    };
    String[] story = {
      TC.s("Craft and use a relic listed in Pact. Sneak with an Elixir of Oblivion to erase your pact."),
      TC.s("Kill monsters to earn Blood XP. Each Blood Level gives two points, and every fifth level one more. Pick a node in the Blood Web, then Learn. Respec refunds all points."),
      TC.s("Mirror: glass, ender pearl, amethyst shard. At Blood Level %s, use the book on the chapel or stone circle altar.", Noctis.FIRST_STEPS),
      TC.s("Power a Blood Press with redstone. Insert a Blood Vial. Offer Ichor at a Pact Altar to restore energy."),
      TC.s("Reach Blood Level %s and defeat one Trial boss, called by rite at a Pact Altar. Your Codex lists the offerings. Capacity rises to 120 and your form resists damage.", Noctis.STAGE_2),
      TC.s("At Blood Level %s, use an Eye of Ender on a Pact Altar in the Threshold. Offhand: Bloodstone, Moonsteel or Sunstone.", Noctis.STAGE_3),
      TC.s("At Blood Level %s and with all three Sovereigns defeated, ascend to 140 capacity, +20 from the crown, and healing in form.", Noctis.STAGE_3)
    };
    if (lands) {
      names =
          new String[] {
            T.n("I   Overworld"),
            T.n("II  Nether"),
            T.n("III The End"),
            T.n("IV  Gehena"),
            T.n("Dynasties"),
            T.n("Royal trials"),
            T.n("Eternal Crown")
          };
      done =
          new boolean[] {
            stage >= 1,
            stage >= 2,
            stage >= 3,
            WebScreen.web != null && WebScreen.web.level() >= Noctis.GEHENA,
            royals != 0,
            royals == 7,
            royals == 7
          };
      story =
          new String[] {
            TC.s("Pilgrim Key: obsidian, gold ingot, ender pearl and amethyst shard. Use it at Blood Level %s.", Noctis.FIRST_STEPS),
            TC.s("Perform the Rite of Cinders in the Nether. Attune the key with Vharn's Cinder Heart."),
            TC.s("Perform the Rite of the Void in the End. Attune the key with Nyx's Void Eye."),
            TC.s("At Blood Level %s, use the key on a Profane Obsidian frame. Leave a 2 x 3 opening. Stand in the gate for 3s.", Noctis.GEHENA),
            TC.s("Natives guard three nations. Hunters receive Ichor for each native guard they defeat."),
            TC.s("At Blood Level %s, use an Eye of Ender on a Pact Altar in Gehena. Hold the local gem in your offhand.", Noctis.GEHENA_KINGS),
            TC.s("Combine the three royal relics with a Nether Star for the Eternal Crown.")
          };
    }
    for (int i = 0; i < 7; i++) {
      int y = 53 + i * 16;
      g.fill(16, y, 182, y + 15, i == chapterIndex ? 0xff502939 : 0xd2120e1b);
      label(g, done[i] ? "+" : "0" + (i + 1), 22, y + 5, done[i] ? GREEN : GOLD);
      label(g, names[i], 43, y + 5, i == chapterIndex ? PALE : TEXT);
    }
    button(g, lands ? T.n("Pact journey") : T.n("Road to Gehena"), 18, 168, 162, true, true);
    center(g, names[chapterIndex], 250, 57, GOLD);
    int y = paragraph(g, story[chapterIndex], 201, 73, 99, TEXT);
    if (chapterIndex == 5)
      center(g, Integer.bitCount(lands ? royals : wins) + " / 3", 250, 175, hue());
  }

  /**
   * The Pact page of a bound player: only their own pact and bloodline. The three pacts are listed
   * only before a pact is chosen, when the choice still matters.
   */
  void sworn(GuiGraphicsExtractor g, int mx0, int my0) {
    int f = f(), hue = l.line() >= 0 ? Bloodline.LINES[l.line()].hue() | 0xff000000 : HUE[f];
    g.fill(18, 55, 180, 187, 0xef140d1d);
    g.fill(18, 55, 180, 56, hue);
    tex(g, seal(), 24, 61, 40, 40);
    label(g, pactName(f) + " " + new String[] {"", "I", "II", "III"}[stage()], 72, 64, HUE[f]);
    label(g, l.line() >= 0 ? Bloodline.LINES[l.line()].label() : T.n("No Oath sworn"), 72, 76, l.line() >= 0 ? hue : MUTED);
    label(g, TC.s("Blood Level %s", WebScreen.web == null ? 1 : WebScreen.web.level()), 72, 90, TEXT);
    int yy = 110;
    label(g, "Form", 24, yy, MUTED);
    label(g, formName(f), 70, yy, PALE);
    label(g, "Seal", 24, yy + 13, MUTED);
    label(g, STATUS[l.blessing()], 70, yy + 13, PALE);
    label(g, energy(f), 24, yy + 26, MUTED);
    label(g, l.energy() + " / " + l.cap(), 70, yy + 26, PALE);
    if (l.line() >= 0) {
      button(g,"Blood Web",24,165,72,within(mx0,my0,24,165,72,16),true);
      button(g,"Equip Arts",100,165,73,within(mx0,my0,100,165,73,16),true);
      var line = Bloodline.LINES[l.line()];
      center(g, "\"" + line.s("motto") + "\"", 250, 58, hue);
      int py = paragraph(g, line.s("passive"), 201, 74, 99, TEXT);
      py = paragraph(g, line.s("bonus"), 201, py + 4, 99, PALE);
      paragraph(g, line.s("weaponName") + " • " + line.s("art"), 201, py + 4, 99, GOLD);
    } else {
      center(g, "No school yet", 250, 58, hue);
      int py = paragraph(g, "Swear a bloodline to unlock your form, arts and Blood Web.", 201, 74, 99, PALE);
      paragraph(g, "Visit an altar or use an Oath item.", 201, py + 6, 99, TEXT);
      button(g, "Hall of Oaths", 201, 160, 99, within(mx0, my0, 201, 160, 99, 16), true);
    }
  }

  void relations(GuiGraphicsExtractor g,int mx,int my){
    int focus=l.line();
    g.fill(13,51,304,188,0xf20f0b16);
    for(int i=0;i<12;i++){
      int x=16+144*(i/6),y=53+19*(i%6),r=l.standing(i);
      var line=Bloodline.LINES[i];
      boolean hot=within(mx,my,x,y,141,18);
      if(hot)focus=i;
      int ink=r<0?0xffff857e:r>=25?0xff8de1bd:PALE;
      g.fill(x,y,x+141,y+18,hot?0xff493342:i==l.line()?0xff382333:0xff201724);
      tex(g,"oaths/"+line.id()+"_seal",x+1,y+1,16,16);
      float k=Math.min(1f,87f/font.width(line.label()));
      g.pose().pushMatrix();g.pose().translate(x+20,y+3);g.pose().scale(k,k);
      label(g,line.label(),0,0,i==l.line()?GOLD:TEXT);g.pose().popMatrix();
      center(g,(r>0?"+":"")+r,x+125,y+5,ink);
      g.fill(x+20,y+14,x+108,y+15,LINE);
      g.fill(x+64+Math.min(0,r*44/100),y+14,x+65+Math.max(0,r*44/100),y+15,ink);
    }
    if(focus<0){center(g,"Hover over an oath to inspect standing",158,173,MUTED);return;}
    int r=l.standing(focus);
    String status=r<=-60?T.n("Vendetta • Elder hunts at night"):r<0?T.n("Hostile • Trade refused"):r>=75?T.n("Exalted • Tier IV"):r>=50?T.n("Honored • Tier III"):r>=25?T.n("Allied • Tier II"):T.n("Neutral • Tier I");
    center(g,status,158,173,r<0?0xffff9483:GOLD);
  }

  void tree(GuiGraphicsExtractor g, int x, int y) {
    // Every bloodline has its own landscape behind the passive tree; unsworn players see the pact's.
    String vista = "vista_" + (l.line() >= 0 ? Bloodline.LINES[l.line()].id() : new String[] {"vesper", "vesper", "frost", "dawn"}[f()]);
    if (UiKit.has(vista)) {
      tex(g, vista, 12, 51, 174, 136);
      g.nextStratum();
    }
    for (var a : nodes())
      if (a[0] >= 0)
        for (var b : nodes()) {
          int n = a[0], k = b[0];
          if ((k < 0 && NEED[n] == 0) || (k >= 0 && (NEED[n] & (1 << k)) != 0))
            line(g, a[1], a[2], b[1], b[2], learned(n) ? GOLD : learned(k) ? hue() : LINE);
        }
    g.nextStratum();
    for (var a : nodes()) {
      int n = a[0];
      boolean lit = hover == n || selected == n;
      node(
          g,
          a[1],
          a[2],
          n < 0 ? 20 : n >= 8 && n <= 11 ? n + 13 : n,
          lit ? PALE : learned(n) ? GOLD : ready(n) ? hue() : LINE,
          lit);
      if (!learned(n) && !ready(n) && !lit)
        g.fill(a[1] - 6, a[2] - 6, a[1] + 6, a[2] + 6, 0x850d0817);
      if (learned(n)) {
        int px = a[1] + 6, py = a[2] + 6;
        g.fill(px - 1, py - 1, px + 4, py + 4, DARK);
        g.fill(px, py + 1, px + 3, py + 2, GREEN);
        g.fill(px + 1, py, px + 2, py + 3, GREEN);
      }
    }
    int n = hover >= -1 ? hover : selected;
    String name = n < 0 ? TC.s(Powers.NAMES[f()][0]) : Noctis.title(f(), n);
    String desc = n < 0 ? TC.s(Powers.INFO[f()][0]) : description(f(), n);
    center(g, name, 250, 57, hue());
    center(
        g,
        learned(n) ? T.n("Learned") : ready(n) ? T.n("Cost: 1 point") : T.n("Locked"),
        250,
        70,
        learned(n) ? GREEN : GOLD);
    int yy = paragraph(g, desc, 201, 85, 99, TEXT);
    if (!ready(n) && n >= 0) {
      String need = TC.s("Needs");
      for (int i = 0; i < 20; i++)
        if ((NEED[n] & (1 << i)) != 0 && !learned(i)) need += " " + Noctis.title(f(), i);
      paragraph(g, need, 201, yy + 3, 99, MUTED);
    } else if (n < 0 || n >= 8 && n <= 11) {
      int i = n < 0 ? 0 : n - 7;
      label(
          g,
          TC.s("%s %s / %ss", Powers.cost(l.tree(), i), energy(f()), Powers.cooldown(l.tree(), i)),
          201,
          yy + 3,
          GOLD);
    }
    button(
        g,
        learned(selected) ? T.n("Learned") : T.n("Learn"),
        201,
        149,
        98,
        within(x, y, 201, 149, 98, 16),
        ready(selected) && !learned(selected) && l.points() > 0);
    button(
        g,
        confirm ? T.n("Confirm reset") : T.n("Respec"),
        201,
        168,
        98,
        confirm || within(x, y, 201, 168, 98, 16),
        l.tree() != 0);
  }

  void cast(int i) {
    if (!learned(Powers.ACTIVE[i]) && ArtScreen.art(i) == null || cooldown(i) > 0) return;
    QuickCast.selected=i;
    onClose();
    command("cast" + (1 + i));
  }

  int hoverNav = -1;

  static final int KEYS_X = 266, KEYS_Y = 7;
  int screenX, screenY;

  /** A small keyboard glyph beside the close mark: opens Minecraft's key binds, where Noctis has its own section. */
  void keysButton(GuiGraphicsExtractor g, int mx, int my) {
    boolean over = within(mx, my, KEYS_X, KEYS_Y, 18, 14);
    int rim = over ? GOLD : 0xff935c4c, face = over ? 0xff51263a : 0xff271a29, cap = over ? PALE : MUTED;
    g.fill(KEYS_X, KEYS_Y, KEYS_X + 18, KEYS_Y + 14, rim);
    g.fill(KEYS_X + 1, KEYS_Y + 1, KEYS_X + 17, KEYS_Y + 13, face);
    for (int row = 0; row < 3; row++)
      for (int col = 0; col < (row == 2 ? 1 : 4); col++) {
        int x = row == 2 ? KEYS_X + 4 : KEYS_X + 3 + col * 3 + (row == 1 ? 1 : 0);
        g.fill(x, KEYS_Y + 3 + row * 3, x + (row == 2 ? 10 : 2), KEYS_Y + 5 + row * 3, cap);
      }
    if (over) g.setTooltipForNextFrame(font, net.minecraft.network.chat.Component.literal(TC.s("Controls")), screenX, screenY);
  }

  /** The shortcut bar shows on the book (not the quick wheel) once a pact is bound. */
  boolean nav() {
    return !wheel && f() != 0;
  }

  boolean ready() {
    return f() != 0 && l.line() >= 0 && ticks >= l.cooldown() && l.energy() >= cost();
  }

  void library(boolean web) {
    if (l.line()<0) {page=0;return;}
    minecraft.setScreen(web ? new WebScreen() : new ArtScreen(f()));
  }

  int local(double pos, int origin) {
    return (int) Math.floor((pos - origin) / scale);
  }

  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    int x = local(event.x(), left), y = local(event.y(), top);
    if (event.button() != 0) {
      onClose();
      return true;
    }
    if (hoverNav > 0) {
      library(hoverNav == 1);
      return true;
    }
    if (nav() && within(x, y, KEYS_X, KEYS_Y, 18, 14)) {
      minecraft.setScreen(new net.minecraft.client.gui.screens.options.controls.KeyBindsScreen(this, minecraft.options));
      return true;
    }
    if (!wheel && page==0 && f()!=0 && l.line()>=0) {
      if(within(x,y,24,165,72,16)){minecraft.setScreen(new WebScreen()); return true;}
      if(within(x,y,100,165,73,16)){minecraft.setScreen(new ArtScreen(f())); return true;}
    }
    if (!wheel && page == 0 && f() != 0 && l.line() < 0 && within(x, y, 201, 160, 99, 16)) {
      onClose();
      command("hall");
      return true;
    }
    int n = hot(x, y);
    if (wheel) {
      if (n >= 0) cast(n);
      else onClose();
      return true;
    }
    if (within(x, y, 289, 6, 20, 19)) {
      onClose();
      return true;
    }
    if (within(x, y, 11, 30, 296, 16)) {
      int next = Math.min(4, (x - 11) / 59);
      if (next == 1 || next == 2) {
        if (f() != 0) library(next == 1);
      } else {
        page = next;
        selected = 0;
        confirm = false;
      }
    } else if (f() != 0 && within(x, y, 100, 196, 91, 16)) {
      if (ready()) {
        onClose();
        command("form");
      }
    } else if (f() != 0 && within(x, y, 196, 196, 109, 16)) command("wheel");
    else if (page == 4) {
      if (within(x, y, 15, 168, 168, 17)) {
        lands = !lands;
        chapterIndex = 0;
      } else if (within(x, y, 15, 53, 168, 112)) chapterIndex = Math.min(6, (y - 53) / 16);
    }
    return true;
  }

  public boolean keyPressed(KeyEvent e) {
    if (!wheel && (NoctisClient.PAGE_NEXT.matches(e) || NoctisClient.PAGE_PREV.matches(e))) {
      do {
        page = Math.floorMod(page + (NoctisClient.PAGE_NEXT.matches(e) ? 1 : -1), 5);
      } while (page == 1 || page == 2);
      selected = 0;
      confirm = false;
      return true;
    }
    if (!wheel && f() != 0 && (NoctisClient.WEB.matches(e) || NoctisClient.LIBRARY.matches(e) || NoctisClient.CYCLE.matches(e))) {
      library(NoctisClient.WEB.matches(e) || NoctisClient.CYCLE.matches(e));
      return true;
    }
    if (wheel && NoctisClient.pick(e) >= 0) {
      if (filled(NoctisClient.pick(e))) cast(NoctisClient.pick(e));
      return true;
    }
    if (NoctisClient.BOOK.matches(e) || NoctisClient.WHEEL.matches(e)) {
      if (wheel == NoctisClient.WHEEL.matches(e)) onClose();
      else command(wheel ? "" : "wheel");
      return true;
    }
    if (NoctisClient.FORM.matches(e)) {
      if (ready()) {
        onClose();
        command("form");
      }
      return true;
    }
    return super.keyPressed(e);
  }
}
