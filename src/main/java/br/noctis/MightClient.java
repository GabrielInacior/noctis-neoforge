package br.noctis;

import br.noctis.MightNet.Pulse;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvents;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * What the player sees of their own power (docs/MIGHT.md): the Power Level readout, the level-up and tier-up flash, the aura and the word
 * under the crosshair that compares a creature with them. All of it is drawn from the server's {@link Pulse}; each part has a config switch
 * (mightHud, mightAura, mightThreat). Nothing here reads Compass, Map or Atlas code.
 */
final class MightClient {
  private MightClient() {}

  static Pulse pulse;
  /** Game time of the last level-up and of the last tier-up, and the tier that was reached. */
  private static long levelAt = -999, tierAt = -999;
  private static int shownTier;

  static void register(RegisterClientPayloadHandlersEvent e) {
    e.register(Pulse.TYPE, (msg, ctx) -> receive(msg));
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(MightClient::tick);
  }

  static void receive(Pulse msg) {
    var mc = Minecraft.getInstance();
    var old = pulse;
    pulse = msg;
    if (mc.level == null || mc.player == null) return;
    long now = mc.level.getGameTime();
    if (old != null && msg.level() > old.level() && old.power() > 0) {
      levelAt = now;
      mc.player.playSound(SoundEvents.PLAYER_LEVELUP, .5f, .9f);
    }
    if (old != null && msg.tier() > old.tier()) {
      tierAt = now;
      shownTier = msg.tier();
      mc.player.playSound(SoundEvents.BEACON_POWER_SELECT, .9f, .7f + .08f * msg.tier());
    }
  }

  /** How the Power Level reads as a line: "Bloodbound  12,340". */
  static String line(Pulse p) {
    return TC.s(Might.TIER_NAME[Math.clamp(p.tier(), 0, Might.TIER_NAME.length - 1)]) + "  " + String.format(java.util.Locale.ROOT, "%,d", p.power());
  }

  // Cached text: the strings and components below are rebuilt only when the values they show change, not every frame.
  private static int readTier = -1, readPower = -1, readWidth;
  private static String readText = "";
  private static int threatReading = -1, threatPower = -1;
  private static net.minecraft.network.chat.Component threatText = net.minecraft.network.chat.Component.empty();
  private static int threatWidth;
  private static int flashLevel = -1;
  private static net.minecraft.network.chat.Component flashLevelText = net.minecraft.network.chat.Component.empty();
  private static int flashTier = -1;
  private static net.minecraft.network.chat.Component flashTierText = net.minecraft.network.chat.Component.empty();
  /** The language the cached texts were built in: they carry translated words, so a language change must rebuild them. */
  private static String cachedLanguage = "";

  /** Drops every cached text when the selected language changed since they were built (the keys are numbers, not words). */
  static void checkLanguage(Minecraft mc) {
    String now = String.valueOf(mc.getLanguageManager().getSelected());
    if (now.equals(cachedLanguage)) return;
    cachedLanguage = now;
    readTier = readPower = threatReading = threatPower = flashLevel = flashTier = -1;
  }

  static int tierColor(int tier) {
    return switch (tier) {
      case 0 -> 0xffb8aeb4;
      case 1 -> 0xffe0b0b8;
      case 2 -> 0xffe3ad66;
      case 3 -> 0xffff9a52;
      case 4 -> 0xffff6a6a;
      default -> 0xfffff0b0;
    };
  }

  /** The aura of a bound player: soft dust of the pact's colour from the first tier, more at the third, a glow at the fifth. At most 15 particles a second (tier 1: 2.5, tier 2: 3.3, tier 3 and 4: 10, tier 5: 15). */
  static void tick(ClientTickEvent.Post e) {
    var mc = Minecraft.getInstance();
    var a = NoctisClient.current;
    var p = pulse;
    if (mc.player == null) {
      pulse = null;
      readTier = readPower = threatReading = threatPower = flashLevel = flashTier = -1;
    }
    if (mc.player == null || mc.level == null || mc.isPaused() || a == null || p == null || a.path() == 0 || !Config.mightAura() || p.tier() < 1
        || mc.player.isSpectator() || mc.player.isInvisible() || mc.options.getCameraType().isFirstPerson()) return;
    int every = p.tier() >= 3 ? 4 : p.tier() == 2 ? 6 : 8;
    if (mc.level.getGameTime() % every != 0) return;
    int color = switch (a.path()) {
      case 1 -> p.tier() >= 5 ? 0xff5060 : 0xb0102a;
      case 2 -> p.tier() >= 5 ? 0xffd070 : 0xd9a441;
      default -> p.tier() >= 5 ? 0xf0f4ff : 0xb8c8e0;
    };
    var r = mc.level.getRandom();
    int n = p.tier() >= 5 ? 3 : p.tier() >= 3 ? 2 : 1;
    for (int i = 0; i < n; i++) {
      double ang = r.nextDouble() * Math.PI * 2, rad = .45 + r.nextDouble() * .25;
      double x = mc.player.getX() + Math.cos(ang) * rad, z = mc.player.getZ() + Math.sin(ang) * rad;
      double y = mc.player.getY() + .1 + r.nextDouble() * (mc.player.getBbHeight() * .9);
      mc.level.addParticle(new DustParticleOptions(color, p.tier() >= 3 ? 1.3f : .8f), x, y, z, 0, .03 + .01 * p.tier(), 0);
    }
    if (p.tier() >= 5 && mc.level.getGameTime() % 40 == 0)
      mc.level.addParticle(ParticleTypes.END_ROD, mc.player.getX(), mc.player.getY() + 1, mc.player.getZ(), 0, .08, 0);
  }

  static void hud(RegisterGuiLayersEvent e) {
    e.registerAboveAll(
        Identifier.fromNamespaceAndPath("noctis", "might"),
        (g, delta) -> {
          var mc = Minecraft.getInstance();
          var a = NoctisClient.current;
          var p = pulse;
          if (mc.player == null || mc.level == null || mc.options.hideGui || mc.getDebugOverlay().showDebugScreen() || a == null || p == null || a.path() == 0
              || mc.player.isSpectator()) return;
          long now = mc.level.getGameTime();
          checkLanguage(mc);
          if (mc.screen == null) {
            if (Config.mightHud()) readout(g, mc, p);
            if (Config.mightThreat()) threat(g, mc, p);
            flash(g, mc, p, now);
          }
        });
  }

  /** A small plate at the top left corner, clear of the chat and the boss bars: the tier title, the Power Level and five tier pips under them. */
  private static void readout(GuiGraphicsExtractor g, Minecraft mc, Pulse p) {
    var font = mc.font;
    if (p.tier() != readTier || p.power() != readPower) {
      readTier = p.tier();
      readPower = p.power();
      readText = line(p);
      readWidth = font.width(readText);
    }
    int color = tierColor(p.tier());
    int w = Math.max(readWidth + 10, 5 * 7 + 7), x = 2, y = 4;
    g.fill(x, y, x + w, y + 18, 0x90100a12);
    g.fill(x, y, x + 2, y + 18, color);
    g.text(font, readText, x + 6, y + 2, color, false);
    for (int i = 0; i < 5; i++) {   // below the descenders of the title (the font is 9 pixels tall)
      int px = x + 6 + i * 7;
      g.fill(px, y + 13, px + 5, y + 15, i < p.tier() ? color : 0x40ffffff);
    }
  }

  /** The word under the crosshair: how the creature in sight compares with the player. */
  private static void threat(GuiGraphicsExtractor g, Minecraft mc, Pulse p) {
    if (p.target() < 0 || mc.level.getEntity(p.target()) == null) return;
    var font = mc.font;
    int sw = mc.getWindow().getGuiScaledWidth(), sh = mc.getWindow().getGuiScaledHeight();
    if (p.reading() != threatReading || p.targetPower() != threatPower) {
      threatReading = p.reading();
      threatPower = p.targetPower();
      threatText = net.minecraft.network.chat.Component.literal(
          TC.s(Might.THREAT_NAME[Math.clamp(p.reading(), 0, Might.THREAT_NAME.length - 1)]) + "  " + String.format(java.util.Locale.ROOT, "%,d", p.targetPower()));
      threatWidth = font.width(threatText);
    }
    int color = switch (p.reading()) {
      case 0 -> 0xffb8aeb4;
      case 1 -> 0xff9cdeb2;
      case 2 -> 0xffe8dbe2;
      case 3 -> 0xffffb060;
      default -> 0xffff5a5a;
    };
    g.fill(sw / 2 - threatWidth / 2 - 3, sh / 2 + 12, sw / 2 + (threatWidth + 1) / 2 + 3, sh / 2 + 25, 0x80100a12);   // a plate: the word stays readable on grass and snow
    g.centeredText(font, threatText, sw / 2, sh / 2 + 14, color);
  }

  /** Level-up: a short white wash and a line; tier-up: longer, in the tier's colour, with the new title. */
  private static void flash(GuiGraphicsExtractor g, Minecraft mc, Pulse p, long now) {
    int sw = mc.getWindow().getGuiScaledWidth(), sh = mc.getWindow().getGuiScaledHeight();
    long since = now - levelAt;
    if (since >= 0 && since < 12) {
      int alpha = (int) (70 * (1 - since / 12.0));
      g.fill(0, 0, sw, sh, (alpha << 24) | 0xffffff);
      if (since < 8) {
        if (p.level() != flashLevel) {
          flashLevel = p.level();
          flashLevelText = net.minecraft.network.chat.Component.literal(TC.s("Blood Level %s", p.level()));
        }
        g.centeredText(mc.font, flashLevelText, sw / 2, sh / 3, tierColor(p.tier()));
      }
    }
    long tsince = now - tierAt;
    if (tsince >= 0 && tsince < 70) {
      int alpha = (int) (110 * Math.max(0, 1 - tsince / 40.0));
      int c = tierColor(shownTier) & 0xffffff;
      if (alpha > 0) g.fill(0, 0, sw, sh, (alpha << 24) | c);
      int a = (int) (255 * Math.min(1, (70 - tsince) / 20.0));
      if (shownTier != flashTier) {
        flashTier = shownTier;
        flashTierText = net.minecraft.network.chat.Component.literal(TC.s(Might.TIER_NAME[Math.clamp(shownTier, 0, Might.TIER_NAME.length - 1)]));
      }
      g.centeredText(mc.font, flashTierText, sw / 2, sh / 3 + 12, (a << 24) | c);
    }
  }
}
