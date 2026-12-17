package br.noctis;

import br.noctis.DialogueNet.JournalAct;
import br.noctis.DialogueNet.Tracker;
import br.noctis.DialogueNet.View;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import org.lwjgl.glfw.GLFW;

/** The client end of the dialogue system: receives its payloads, owns the Journal key and draws the pinned quest on the HUD. */
final class DialogueClient {
  private DialogueClient() {}

  static final KeyMapping JOURNAL = new KeyMapping("key.noctis.journal", GLFW.GLFW_KEY_N, NoctisClient.CATEGORY);
  static Tracker tracker = Tracker.none();

  static void register(RegisterClientPayloadHandlersEvent e) {
    e.register(View.TYPE, (msg, ctx) -> view(msg));
    e.register(DialogueNet.Journal.TYPE, (msg, ctx) -> journal(msg));
    e.register(Tracker.TYPE, (msg, ctx) -> tracker = msg);
  }

  static void view(View v) {
    var mc = Minecraft.getInstance();
    var screen = mc.screen instanceof HallScreen h ? h.back : mc.screen;
    if (screen instanceof DialogueScreen open) {
      if (v.closed()) open.finish();
      else open.show(v);
    } else if (!v.closed()) {
      if (mc.screen == null || mc.screen instanceof JournalScreen) mc.setScreen(new DialogueScreen(v));
      // something else took the screen: there is nobody to read this
      else ClientPacketDistributor.sendToServer(new DialogueNet.Choose(v.session(), v.step(), DialogueNet.Choose.LEAVE, false));
    }
  }

  static void journal(DialogueNet.Journal j) {
    var mc = Minecraft.getInstance();
    if (mc.screen instanceof JournalScreen open) open.update(j);
    else if (j.open() && mc.screen == null) mc.setScreen(new JournalScreen(j));
  }

  static void open() {
    ClientPacketDistributor.sendToServer(new JournalAct(JournalAct.OPEN, ""));
  }

  static void sound(String id, float volume, float pitch) {
    Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(Sounds.get(id), pitch, volume));
  }

  static void reset() {
    tracker = Tracker.none();
  }

  static void hud(RegisterGuiLayersEvent e) {
    e.registerAboveAll(
        Identifier.fromNamespaceAndPath("noctis", "quest_tracker"),
        (g, delta) -> {
          var mc = Minecraft.getInstance();
          if (!tracker.shown() || mc.player == null || mc.options.hideGui || mc.getDebugOverlay().showDebugScreen()) return;
          if (mc.screen != null && !(mc.screen instanceof net.minecraft.client.gui.screens.ChatScreen)) return;
          draw(g, mc, tracker);
        });
  }

  private static void draw(GuiGraphicsExtractor g, Minecraft mc, Tracker t) {
    var font = mc.font;
    int sw = mc.getWindow().getGuiScaledWidth();
    int w = Math.min(156, sw / 3), inner = w - 14;
    var title = font.split(Component.literal(TextFill.fill(t.title(), t.slots())), inner);
    var body = font.split(Component.literal(TextFill.fill(t.objective(), t.slots())), inner);
    if (title.size() > 2) title = title.subList(0, 2);
    if (body.size() > 4) body = body.subList(0, 4);
    String foot = "";
    if (t.goal() > 1) foot = t.progress() + "/" + t.goal();
    if (t.distance() >= 0) foot = join(foot, TC.s("%s m", t.distance()));
    if (t.ticksLeft() >= 0) foot = join(foot, TextFill.time(t.ticksLeft()));
    var footRows = foot.isEmpty() ? java.util.List.<net.minecraft.util.FormattedCharSequence>of() : font.split(Component.literal(foot), inner);
    boolean bar = t.goal() > 1 && !t.ready();
    int h = 10 + (title.size() + body.size() + footRows.size()) * 10 + (bar ? 6 : 0) + 3;
    int x = sw - w - 4, y = mc.player.getActiveEffects().isEmpty() ? 4 : 56;
    g.fill(x, y, x + w, y + h, 0xb0100a14);
    g.fill(x, y, x + 2, y + h, t.ready() ? 0xff9cdeb2 : 0xffe3ad66);
    int yy = y + 6;
    for (var row : title) {
      g.text(font, row, x + 8, yy, 0xffe3ad66, true);
      yy += 10;
    }
    yy += 3;
    for (var row : body) {
      g.text(font, row, x + 8, yy, t.ready() ? 0xff9cdeb2 : 0xffe8dccf, true);
      yy += 10;
    }
    if (bar) {
      g.fill(x + 8, yy + 1, x + 8 + inner, yy + 4, 0xff1c1420);
      g.fill(x + 8, yy + 1, x + 8 + inner * Math.min(t.progress(), t.goal()) / t.goal(), yy + 4, 0xffe3ad66);
      yy += 6;
    }
    for (var row : footRows) {
      g.text(font, row, x + 8, yy, 0xffac91a2, true);
      yy += 10;
    }
  }

  private static String join(String a, String b) {
    return a.isEmpty() ? b : a + "  ·  " + b;
  }
}
