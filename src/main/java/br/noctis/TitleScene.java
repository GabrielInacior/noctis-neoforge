package br.noctis;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.Reader;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.LogoRenderer;
import net.minecraft.client.gui.components.SplashRenderer;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraft.util.ARGB;
import net.minecraft.util.Util;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.AddClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.client.event.ScreenEvent;
import net.neoforged.neoforge.common.NeoForge;
import org.joml.Matrix3x2fStack;

/**
 * The Noctis title scene (docs/TITLE.md): Gehena's blood moon over a gothic castle, drawn behind every screen that has no world
 * behind it, and the Noctis wordmark in place of the Minecraft one. The vanilla screens stay: nothing is replaced or cancelled,
 * so their buttons and other mods' buttons work as before. Art: tools/title_art.py. Off with the common config key titleScene.
 *
 * <p>The scene is laid out in art pixels (896 x 372, of which 640 x 360 is the 16:9 picture) and scaled to cover the framebuffer,
 * so it does not change with the GUI scale. Submenus get it blurred, the way vanilla blurs its panorama.
 */
final class TitleScene {
  private TitleScene() {}

  private static final float ART_W = 896, ART_H = 372;

  private record Layer(Identifier texture, int x, int y, int w, int h) {}

  private record Scene(Map<String, Layer> layers, int[][] windows, int[] fall, int moonX, int moonY) {}

  private static Scene scene;
  private static boolean broken, drawn;
  private static float mouseX, mouseY;
  private static long last, nextBolt, boltAt = -1;
  private static int boltKind, boltX;
  private static final Random RANDOM = new Random();
  /** Nanoseconds spent drawing and frames counted, for the cost line in docs/TITLE.md (-Dnoctis.titleperf). */
  static long nanos, frames;

  static void init(IEventBus bus) {
    bus.addListener(
        (AddClientReloadListenersEvent e) ->
            e.addListener(
                Identifier.fromNamespaceAndPath("noctis", "title_scene"),
                (ResourceManagerReloadListener)
                    rm -> {
                      scene = null;
                      broken = false;
                    }));
    NeoForge.EVENT_BUS.addListener((RenderFrameEvent.Pre e) -> drawn = false);
    NeoForge.EVENT_BUS.addListener(TitleScene::logo);
    NeoForge.EVENT_BUS.addListener(TitleScene::background);
    NeoForge.EVENT_BUS.addListener(TitleScene::splash);
    NeoForge.EVENT_BUS.addListener(TitleScene::skipPanorama);
    NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent.LoggingIn e) -> release());
  }

  /** A world is coming up: the title art (about 6 MB of card memory) is not needed until the title screen is back, which loads it again. */
  private static void release() {
    var textures = Minecraft.getInstance().getTextureManager();
    if (scene != null) for (var layer : scene.layers().values()) textures.release(layer.texture());
    textures.release(Wordmark.LOGO);
  }

  private static boolean active() {
    return Minecraft.getInstance().level == null && Config.titleScene() && scene() != null;
  }

  /** The vanilla title screen keeps its class; only its logo painter is wrapped (access transformer). */
  private static void logo(ScreenEvent.Init.Post e) {
    if (e.getScreen().getClass() == TitleScreen.class) {
      var title = (TitleScreen) e.getScreen();
      if (!(title.logoRenderer instanceof Wordmark)) title.logoRenderer = new Wordmark(title.logoRenderer);
    }
  }

  private static SplashRenderer heldSplash;

  /** The yellow splash text would lie across the moon and the castle: put aside while the scene is on, given back when it is off. */
  private static void splash(ScreenEvent.Render.Pre e) {
    if (e.getScreen().getClass() != TitleScreen.class) return;
    var title = (TitleScreen) e.getScreen();
    if (!active()) {
      if (title.splash == null) title.splash = heldSplash;
    } else if (title.splash != null) {
      heldSplash = title.splash;
      title.splash = null;
    }
  }

  /** Before the screen draws: under its widgets, and under the blur that submenus lay over their background. */
  private static void background(ScreenEvent.Render.Pre e) {
    if (drawn || e.isCanceled() || !active()) return; // once per frame: stacked screens must not paint over each other
    drawn = true;
    long start = System.nanoTime();
    var screen = e.getScreen();
    draw(e.getGuiGraphics(), screen.width, screen.height, e.getMouseX(), e.getMouseY());
    nanos += System.nanoTime() - start;
    frames++;
  }

  /** The scene covers the whole window, so the cube map behind it would be rendered for nothing. */
  private static void skipPanorama(ScreenEvent.Render.Post e) {
    if (drawn && active()) Minecraft.getInstance().gameRenderer.getGameRenderState().guiRenderState.panoramaRenderState = null;
  }

  private static Scene scene() {
    if (scene != null || broken) return scene;
    var file = Identifier.fromNamespaceAndPath("noctis", "textures/gui/title/scene.json");
    try (Reader reader = Minecraft.getInstance().getResourceManager().openAsReader(file)) {
      JsonObject json = JsonParser.parseReader(reader).getAsJsonObject();
      Map<String, Layer> layers = new HashMap<>();
      for (var entry : json.getAsJsonObject("layers").entrySet()) {
        int[] v = ints(entry.getValue().getAsJsonArray());
        layers.put(entry.getKey(), new Layer(texture(entry.getKey()), v[0], v[1], v[2], v[3]));
      }
      JsonArray list = json.getAsJsonArray("windows");
      int[][] windows = new int[list.size()][];
      for (int i = 0; i < windows.length; i++) windows[i] = ints(list.get(i).getAsJsonArray());
      int[] moon = ints(json.getAsJsonArray("moon"));
      scene = new Scene(layers, windows, ints(json.getAsJsonArray("fall")), moon[0], moon[1]);
    } catch (Exception ex) {
      broken = true; // a resource pack that breaks the file gets the vanilla panorama back
      System.out.println("Noctis: title scene not loaded: " + ex);
    }
    return scene;
  }

  private static int[] ints(JsonArray a) {
    int[] out = new int[a.size()];
    for (int i = 0; i < out.length; i++) out[i] = a.get(i).getAsInt();
    return out;
  }

  private static Identifier texture(String name) {
    return Identifier.fromNamespaceAndPath("noctis", "textures/gui/title/" + name + ".png");
  }

  // ------------------------------------------------------------------ drawing

  /** Art pixels per physical pixel step: offsets are rounded to whole screen pixels so the art never shimmers. */
  private static float unit;

  private static float snap(float art) {
    return Math.round(art * unit) / unit;
  }

  private static void draw(GuiGraphicsExtractor g, int guiWidth, int guiHeight, int mx, int my) {
    var mc = Minecraft.getInstance();
    var window = mc.getWindow();
    int width = window.getWidth(), height = window.getHeight();
    if (width <= 0 || height <= 0) return;
    long now = Util.getMillis();
    float dt = last == 0 ? 0 : Math.min(.1f, (now - last) / 1000f);
    last = now;
    float follow = 1 - (float) Math.exp(-dt * 3);
    mouseX += (Math.clamp(mx * 2f / Math.max(1, guiWidth) - 1, -1f, 1f) - mouseX) * follow;
    mouseY += (Math.clamp(my * 2f / Math.max(1, guiHeight) - 1, -1f, 1f) - mouseY) * follow;
    float time = now % 3_600_000L / 1000f;
    boolean flashes = !mc.options.hideLightningFlash().get();
    float bolt = flashes ? lightning(now) : 0;

    unit = Math.max(height / 360f, width / 880f);
    float left = Math.round((width - ART_W * unit) / 2), top = Math.round((height - ART_H * unit) / 2);
    Matrix3x2fStack pose = g.pose();
    pose.pushMatrix();
    pose.scale(1f / (float) window.getGuiScale());
    pose.translate(left, top);
    pose.scale(unit);

    layer(g, "sky", 0, 1);
    if (bolt > 0) g.fill(0, 0, (int) ART_W, (int) ART_H, ARGB.color((int) (bolt * 46), 255, 150, 190));
    layer(g, "halo", 1f, .86f + .14f * (float) Math.sin(time * .7));
    layer(g, "moon", 1f, 1);
    strip(g, "cloud_high", 1.6f, time * 2);
    strip(g, "cloud_low", 1.6f, 300 - time * 4);
    if (bolt > 0) { // from the top of the sky down behind the mountains
      pose.pushMatrix();
      pose.translate(boltX, 0);
      pose.scale(1.6f);
      sprite(g, "bolts", 0, 0, boltKind * 64, 0, 64, 150, 3 * 64, 150, Math.min(1, bolt * 1.3f));
      pose.popMatrix();
    }
    layer(g, "far", 2.4f, 1);
    strip(g, "mist_far", 3.2f, time * 5);
    layer(g, "castle", 4f, 1);
    castleLife(g, time);
    if (bolt > 0) layer(g, "flash", 4f, bolt);
    bats(g, time);
    layer(g, "bridge", 4f, 1);
    windows(g, time);
    strip(g, "mist_near", 5.5f, -time * 7);
    layer(g, "wood", 6.5f, 1);
    layer(g, "fore", 8f, 1);
    embers(g, time);
    pose.popMatrix();

    // a little night under the small print at the bottom and behind the toasts at the top
    g.fillGradient(0, guiHeight - 36, guiWidth, guiHeight, 0x00000000, 0x90050208);
    g.fillGradient(0, 0, guiWidth, 24, 0x60050208, 0x00000000);
  }

  private static void shift(Matrix3x2fStack pose, float depth) {
    pose.translate(snap(-mouseX * depth), snap(-mouseY * depth * .4f));
  }

  private static void layer(GuiGraphicsExtractor g, String name, float depth, float alpha) {
    var l = scene.layers.get(name);
    if (l == null || alpha <= .004f) return;
    var pose = g.pose();
    pose.pushMatrix();
    shift(pose, depth);
    g.blit(RenderPipelines.GUI_TEXTURED, l.texture, l.x, l.y, 0, 0, l.w, l.h, l.w, l.h, ARGB.white(Math.min(1, alpha)));
    pose.popMatrix();
  }

  /** A layer that repeats sideways and drifts. */
  private static void strip(GuiGraphicsExtractor g, String name, float depth, float scroll) {
    var l = scene.layers.get(name);
    if (l == null) return;
    var pose = g.pose();
    pose.pushMatrix();
    shift(pose, depth);
    float start = ((scroll % l.w) + l.w) % l.w - l.w;
    pose.translate(snap(start), 0);
    for (float x = start; x < ART_W + 8; x += l.w) {
      g.blit(RenderPipelines.GUI_TEXTURED, l.texture, 0, l.y, 0, 0, l.w, l.h, l.w, l.h);
      pose.translate(l.w, 0);
    }
    pose.popMatrix();
  }

  private static void sprite(GuiGraphicsExtractor g, String name, int x, int y, int u, int v, int w, int h, int sheetW, int sheetH, float alpha) {
    var l = scene.layers.get(name);
    if (l != null) g.blit(RenderPipelines.GUI_TEXTURED, l.texture, x, y, u, v, w, h, sheetW, sheetH, ARGB.white(alpha));
  }

  /** The blood that runs from the culvert under the castle. */
  private static void castleLife(GuiGraphicsExtractor g, float time) {
    int fx = scene.fall[0], fy = scene.fall[1], fw = scene.fall[2], fh = scene.fall[3];
    var pose = g.pose();
    pose.pushMatrix();
    shift(pose, 4f);
    for (int k = 0; k < 14; k++) {
      int y = (k * 29 + (int) (time * 46) + (k % 3) * 11) % fh;
      int x = fx + (k * 3) % fw;
      g.fill(x, fy + y, x + 1, fy + y + Math.min(6, fh - y), 0x78ff846c);
    }
    for (int k = 0; k < 6; k++) { // a little spray at the mouth
      float p = (time * 1.6f + k * .37f) % 1f;
      int x = fx + 3 + (int) ((k - 2.5f) * p * 5), y = fy + (int) (p * p * 14) - 1;
      g.fill(x, y, x + 1, y + 1, ARGB.color((int) (170 * (1 - p)), 255, 140, 120));
    }
    pose.popMatrix();
  }

  /** Candlelight: every lit window breathes on its own, in groups that sometimes dim together. */
  private static void windows(GuiGraphicsExtractor g, float time) {
    var pose = g.pose();
    pose.pushMatrix();
    shift(pose, 4f);
    int[][] list = scene.windows;
    for (int i = 0; i < list.length; i++) {
      int[] w = list[i];
      // the rose window is one row per entry and burns as one light
      int seed = w[4] == 5 ? 977 : w[0] / 6 * 31 + w[1] / 14 * 17;
      float flame = noise(time * 3.1f + seed, seed) * .65f + noise(time * .45f + w[4] * 9, w[4]) * .35f;
      int core = w[4] == 5 ? (int) (110 + flame * 110) : (int) (40 + flame * 190);
      g.fill(w[0], w[1], w[0] + w[2], w[1] + w[3], ARGB.color(core, 255, 188, 98));
      // a halo of light only round the body of a window that has room for one
      if (w[4] != 5 && w[3] >= 4) g.fill(w[0] - 1, w[1] - 1, w[0] + w[2] + 1, w[1] + w[3] + 1, ARGB.color((int) (8 + flame * 34), 255, 108, 40));
    }
    pose.popMatrix();
  }

  private static float noise(float at, int seed) {
    int i = (int) Math.floor(at);
    float f = at - i;
    f = f * f * (3 - 2 * f);
    return hash(i, seed) * (1 - f) + hash(i + 1, seed) * f;
  }

  private static float hash(int a, int b) {
    int h = a * 374761393 + b * 668265263;
    h = (h ^ (h >>> 13)) * 1274126177;
    return ((h ^ (h >>> 16)) & 0xffff) / 65535f;
  }

  private static void bats(GuiGraphicsExtractor g, float time) {
    var pose = g.pose();
    for (int i = 0; i < 9; i++) {
      float size = .5f + hash(i, 1) * .65f;
      float speed = 14 + hash(i, 2) * 18;
      float span = ART_W + 260 + hash(i, 3) * 500; // the pause off screen between two crossings
      float x = (hash(i, 4) * span + time * speed) % span - 30;
      if (i % 3 == 0) x = ART_W - x; // a few fly the other way
      float y = scene.moonY - 66 + hash(i, 5) * 150 + (float) Math.sin(time * (.9 + hash(i, 6)) + i) * 9;
      // the three that started as a flock circle the moon
      if (i < 3) {
        float a = time * (.23f + i * .05f) + i * 2.1f;
        x = scene.moonX - 12 + (float) Math.cos(a) * (96 + i * 22);
        y = scene.moonY - 20 + (float) Math.sin(a * 1.7f) * (26 + i * 8);
      }
      int frame = (int) (time * (7 + hash(i, 7) * 4) + i) % 4;
      pose.pushMatrix();
      shift(pose, 3 + size * 2);
      pose.translate(snap(x), snap(y));
      pose.scale(size);
      sprite(g, "bats", 0, 0, frame * 23, 0, 23, 13, 4 * 23, 13, 1);
      pose.popMatrix();
    }
  }

  /** Embers rise from the valley and ash falls through them. */
  private static void embers(GuiGraphicsExtractor g, float time) {
    var pose = g.pose();
    for (int i = 0; i < 90; i++) {
      boolean ash = i % 3 == 0;
      float life = 9 + hash(i, 11) * 14;
      float p = (time / life + hash(i, 12)) % 1f;
      float x = hash(i, 13) * ART_W + (float) Math.sin(time * (.4 + hash(i, 14)) + i) * 7 + p * (ash ? -40 : 26);
      float y = ash ? p * ART_H : ART_H - 4 - p * (110 + hash(i, 15) * 150);
      float fade = Math.min(1, Math.min(p * 6, (1 - p) * 2.5f));
      int colour = ash ? ARGB.color((int) (fade * 110), 186, 164, 170) : ARGB.color((int) (fade * 235), 255, 108 + (int) (hash(i, 16) * 90), 56);
      pose.pushMatrix();
      pose.translate(snap(x - mouseX * 7), snap(y - mouseY * 2.8f));
      g.fill(0, 0, 1, 1, colour);
      pose.popMatrix();
    }
  }

  /** The strength of the current flash, 0 almost always. A strike comes every 9 to 24 seconds and flickers twice. */
  private static float lightning(long now) {
    if (nextBolt == 0) nextBolt = now + 5000;
    if (now >= nextBolt) {
      boltAt = now;
      nextBolt = now + 9000 + RANDOM.nextInt(15000);
      boltKind = RANDOM.nextInt(3);
      boltX = 140 + RANDOM.nextInt(230);
    }
    if (boltAt < 0) return 0;
    float t = (now - boltAt) / 1000f;
    if (t > .75f) {
      boltAt = -1;
      return 0;
    }
    float first = Math.max(0, 1 - t / .16f) * .8f;
    float second = t < .22f ? 0 : Math.max(0, 1 - (t - .22f) / .53f);
    return Math.max(first, second);
  }

  /** Makes a strike now (the capture scene). */
  static void strike() {
    nextBolt = Util.getMillis();
  }

  // ------------------------------------------------------------------ the logo

  /** The Noctis wordmark where the Minecraft logo and edition were; with the scene off it hands back to the original. */
  private static final class Wordmark extends LogoRenderer {
    private static final Identifier LOGO = Identifier.fromNamespaceAndPath("noctis", "textures/gui/title/logo.png");
    private final LogoRenderer original;

    Wordmark(LogoRenderer original) {
      super(original.keepLogoThroughFade());
      this.original = original;
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor g, int width, float alpha, int heightOffset) {
      if (!active()) {
        original.extractRenderState(g, width, alpha, heightOffset);
        return;
      }
      int height = g.guiHeight();
      int y = Math.clamp(height / 4 + 32 - 76, 0, 8); // the first button starts at height / 4 + 32
      g.blit(RenderPipelines.GUI_TEXTURED, LOGO, width / 2 - 120, y, 0, 0, 240, 72, 240, 72, ARGB.white(keepLogoThroughFade() ? 1f : alpha));
    }
  }
}
