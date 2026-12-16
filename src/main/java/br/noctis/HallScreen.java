package br.noctis;

import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;

/**
 * The confirmation popup of an oath altar: what the bloodline plays like, its signature weapon,
 * its Eternal armour and its twelve arts, then "Swear the Oath" or "Not yet". Nothing is decided
 * until the button is pressed, and the server checks everything again.
 */
final class HallScreen extends Screen {
  static final int W = 304, H = 214;
  static final String[] PLAY = {
    T.n("Aristocrat duellist. Every blow drinks; blood bends into lances, novas and storms."),
    T.n("Nosferatu hunter. Vanishes in the dark, withers what it touches, strikes from the shadows."),
    T.n("Blood witch. Hexes, rune wards and cursed circles; a caster who puppets other minds."),
    T.n("Undead warlord. Heavy armour, grave fire and a host of the risen at its back."),
    T.n("Winter warrior. Ice and fury, with a pack that never breaks."),
    T.n("Four-legged hunter. Fast wolf form, spirit wolves and moonlit magic."),
    T.n("Berserker. The more it bleeds the harder it hits: chains, bone and rage."),
    T.n("Druid of the wild. Roots, thorns and regrowth; the forest fights for it."),
    T.n("Holy knight. Sun and silver against the undead, with shields and radiant smites."),
    T.n("Gunslinger and artificer. Silver shot, turrets and traps."),
    T.n("Hermetic mage. Glyphs, rays and summoned stars."),
    T.n("Assassin. Shadow-steps, poison and strikes from behind."),
  };
  final int line;
  float scale;
  int left, top, hover = -1;

  HallScreen(int line) {
    super(T.tr("Oath"));
    this.line = line;
  }

  public boolean isPauseScreen() {
    return false;
  }

  protected void init() {
    scale = Math.min(1.6f, Math.min((width - 8) / (float) W, (height - 8) / (float) H));
    left = Math.round((width - W * scale) / 2);
    top = Math.round((height - H * scale) / 2);
  }

  int local(double pos, int origin) {
    return (int) Math.floor((pos - origin) / scale);
  }

  static boolean within(int x, int y, int rx, int ry, int rw, int rh) {
    return x >= rx && x < rx + rw && y >= ry && y < ry + rh;
  }

  int pact() {
    return Bloodline.pact(line);
  }

  void paragraph(GuiGraphicsExtractor g, String text, int x, int y, int w, int color, int max) {
    // Translations can run longer than the English: shrink the text until it fits the line budget.
    float k = 1f;
    var lines = font.split(Component.literal(TC.s(text)), w);
    while (lines.size() > max && k > .6f) {
      k -= .1f;
      lines = font.split(Component.literal(TC.s(text)), Math.round(w / k));
    }
    g.pose().pushMatrix();
    g.pose().translate(x, y);
    g.pose().scale(k, k);
    int n = 0, yy = 0;
    for (var s : lines) {
      if (n++ >= max + (k < 1f ? 2 : 0)) break;
      g.text(font, s, 0, yy, color, false);
      yy += 10;
    }
    g.pose().popMatrix();
  }

  public void extractBackground(GuiGraphicsExtractor g, int x, int y, float a) {
    g.fill(0, 0, width, height, 0xb0080510);
  }

  public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {
    var l = Bloodline.LINES[line];
    int hue = 0xff000000 | l.hue();
    int x = local(mx, left), y = local(my, top);
    hover = -1;
    g.pose().pushMatrix();
    g.pose().translate(left, top);
    g.pose().scale(scale, scale);
    UiKit.panel(g, pact(), 0, 0, 0, W, H);
    g.fill(10, 30, W - 10, 31, hue);
    UiKit.blit(g,"oaths/"+l.id()+"_seal",13,6,0,0,22,22,22,22);
    g.centeredText(font, Component.literal(l.label()), W / 2, 10, hue);
    g.centeredText(font, Component.literal("\"" + l.s("motto") + "\""), W / 2, 20, 0xffac91a2);
    // Left: what it plays like.
    g.text(font, TC.s("Playstyle"), 14, 38, 0xffe3ad66, false);
    paragraph(g, PLAY[line], 14, 49, 134, 0xffe8dccf, 5);
    g.text(font, TC.s("Passive"), 14, 100, 0xffe3ad66, false);
    paragraph(g, l.s("passive"), 14, 111, 136, 0xffd3c1bf, 5);
    paragraph(g, l.s("bonus"), 14, 163, 136, 0xff9cdeb2, 2);
    // Right: gear and arts.
    int rx = 160;
    g.text(font, TC.s("Signature"), rx, 38, 0xffe3ad66, false);
    var weapon = new ItemStack(Foundry.item(l.weapon()));
    g.item(weapon, rx, 49);
    if (within(x, y, rx, 49, 16, 16)) {
      hover = 0;
      g.setTooltipForNextFrame(font, Component.literal(l.s("weaponName") + " • " + l.s("art") + ": " + l.s("artInfo")), mx, my);
    }
    paragraph(g, l.s("weaponName"), rx + 20, 53, 120, 0xffffe5b4, 1);
    g.text(font, TC.s("Eternal armour"), rx, 72, 0xffe3ad66, false);
    String[] parts = {"helmet", "chestplate", "leggings", "boots"};
    for (int i = 0; i < 4; i++) {
      var piece = new ItemStack(Foundry.item("eternal_" + l.id() + "_" + parts[i]));
      g.fill(rx + i * 20 - 1, 82, rx + i * 20 + 17, 100, 0xff3a2c40);
      g.fill(rx + i * 20, 83, rx + i * 20 + 16, 99, 0xff211828);
      g.item(piece, rx + i * 20, 83);
      if (within(x, y, rx + i * 20, 83, 16, 16)) {
        hover = 1 + i;
        g.setTooltipForNextFrame(font, piece.getHoverName(), mx, my);
      }
    }
    g.text(font, TC.s("Arts"), rx, 106, 0xffe3ad66, false);
    var arts = Arts.of(pact(), line).stream().filter(a -> a.line() >= 0).toList();
    for (int i = 0; i < arts.size() && i < 12; i++) {
      int ax = rx + (i % 6) * 22, ay = 117 + (i / 6) * 22;
      var a = arts.get(i);
      g.fill(ax, ay, ax + 20, ay + 20, ArtScreen.kindColor(a.kind()));
      g.fill(ax + 1, ay + 1, ax + 19, ay + 19, 0xff150e1c);
      UiKit.art(g, Arts.index(a.id()), ax + 2, ay + 2, hue);
      if (within(x, y, ax, ay, 20, 20)) {
        hover = 10 + i;
        g.setTooltipForNextFrame(font, Component.literal(a.label() + " • " + ArtScreen.kindName(a.kind()) + ": " + a.text()), mx, my);
      }
    }
    paragraph(g, TC.s("Home: %s", l.s("home")), rx, 164, 134, 0xff8a7a8a, 2);
    // Buttons.
    boolean swear = within(x, y, 14, 188, 130, 16), no = within(x, y, 160, 188, 130, 16);
    UiKit.panel(g, pact(), swear ? 1 : 0, 14, 186, 130, 20);
    UiKit.panel(g, pact(), no ? 1 : 2, 160, 186, 130, 20);
    g.centeredText(font, Component.literal(TC.s("Swear the Oath")), 79, 192, swear ? 0xffffe5b4 : hue);
    g.centeredText(font, Component.literal(TC.s("Not yet")), 225, 192, no ? 0xffffe5b4 : 0xffac91a2);
    g.pose().popMatrix();
  }

  public boolean mouseClicked(MouseButtonEvent event, boolean twice) {
    int x = local(event.x(), left), y = local(event.y(), top);
    if (event.button() != 0) return true;
    if (within(x, y, 14, 186, 130, 20)) {
      var p = Minecraft.getInstance().player;
      if (p != null) p.connection.sendCommand("noctis hall " + line);
      onClose();
    } else if (within(x, y, 160, 186, 130, 20) || !within(x, y, 0, 0, W, H)) onClose();
    return true;
  }

  public boolean keyPressed(KeyEvent e) {
    if (e.key() == 257 || e.key() == 335) {
      var p = Minecraft.getInstance().player;
      if (p != null) p.connection.sendCommand("noctis hall " + line);
      onClose();
      return true;
    }
    return super.keyPressed(e);
  }
}
