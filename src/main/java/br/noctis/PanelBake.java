package br.noctis;

import com.mojang.blaze3d.platform.NativeImage;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Util;

/**
 * The 9-slice components of the GUI (UiKit, tools/ui_kit.py), each baked once into one texture of its own size and drawn with one blit.
 *
 * <p>A full-screen panel is some 400 tiles of 16x16, every tile one element of the draw list, and the game's layering of the list compares each
 * new element with the ones before it: that was 43 percent of the render thread in the Clans, Journal, Guide and Web screens
 * (docs/PERFORMANCE.md, "Client"). The baked texture holds exactly the pixels the tiles drew, copied tile by tile with the same rules
 * ({@link UiKit#panel} falls back to the tiles when a panel cannot be baked), so the picture does not change.
 *
 * <p>Textures are kept by (sheet, part, width, height), least recently used first out, within {@link #BUDGET} bytes. A texture that goes out is
 * only released after a delay, because the draw list of the frame in progress may still name it. The cache is dropped when the resources reload.
 */
final class PanelBake {
  private PanelBake() {}

  private record Key(String sheet, int u, int v, int size, int border, int w, int h) {}

  private static final class Baked {
    final Identifier id;
    final DynamicTexture tex;
    final long bytes;
    long goneAt;

    Baked(Identifier id, DynamicTexture tex, long bytes) {
      this.id = id;
      this.tex = tex;
      this.bytes = bytes;
    }
  }

  /** Bytes of pixels (counted twice: the copy in memory and the one on the card) that the baked panels may hold. */
  static final long BUDGET = 16L << 20;
  /** A panel that would take more than a quarter of the budget is drawn as tiles. */
  private static final long BIGGEST = BUDGET / 4;
  private static final long RELEASE_AFTER_MS = 500;

  private static final LinkedHashMap<Key, Baked> CACHE = new LinkedHashMap<>(64, .75f, true);
  private static final List<Baked> GONE = new ArrayList<>();
  private static final Map<String, NativeImage> SHEETS = new HashMap<>();
  private static final java.util.Set<String> BROKEN = new java.util.HashSet<>();
  private static long bytes;
  private static int serial;

  /** Panels and textures made since the game started, for the harness. */
  static int baked, evicted;

  /** The texture of a component, or null when it has to be drawn as tiles (too small, too big, or the sheet cannot be read). */
  static Identifier get(String sheet, int u, int v, int size, int border, int w, int h) {
    // under two borders a corner overlaps the opposite one, and the tiles blend where a copy would overwrite
    if (w < 2 * border || h < 2 * border || 2L * w * h * 4 > BIGGEST || BROKEN.contains(sheet)) return null;
    var key = new Key(sheet, u, v, size, border, w, h);
    var hit = CACHE.get(key);
    if (hit != null) return hit.id;
    flush(false);
    var src = SHEETS.get(sheet);
    if (src == null) {
      try (var in = Minecraft.getInstance().getResourceManager().getResource(UiKit.tex(sheet)).orElseThrow().open()) {
        src = NativeImage.read(in);
      } catch (IOException | RuntimeException ex) {
        BROKEN.add(sheet);
        return null;
      }
      SHEETS.put(sheet, src);
    }
    if (src.getWidth() < u + size || src.getHeight() < v + size) return null;
    var tex = new DynamicTexture("noctis_panel", w, h, false);
    compose(src, tex.getPixels(), u, v, size, border, w, h);
    tex.upload();
    var id = Identifier.fromNamespaceAndPath("noctis", "gui_panel/" + serial++);
    Minecraft.getInstance().getTextureManager().register(id, tex);
    var b = new Baked(id, tex, 2L * w * h * 4);
    CACHE.put(key, b);
    bytes += b.bytes;
    baked++;
    while (bytes > BUDGET && CACHE.size() > 1) {
      Iterator<Baked> it = CACHE.values().iterator();
      var old = it.next();
      it.remove();
      bytes -= old.bytes;
      old.goneAt = Util.getMillis();
      GONE.add(old);
      evicted++;
    }
    return id;
  }

  /** The nine slices, with the tiling rules of {@link UiKit}: the corners once, edges and centre in steps of the sheet's middle, the last one cut short. */
  static void compose(NativeImage src, NativeImage dst, int u, int v, int size, int b, int w, int h) {
    int c = size - 2 * b, far = size - b;
    copy(src, u, v, dst, 0, 0, b, b);
    copy(src, u + far, v, dst, w - b, 0, b, b);
    copy(src, u, v + far, dst, 0, h - b, b, b);
    copy(src, u + far, v + far, dst, w - b, h - b, b, b);
    for (int xx = b; xx < w - b; xx += c) {
      int ww = Math.min(c, w - b - xx);
      copy(src, u + b, v, dst, xx, 0, ww, b);
      copy(src, u + b, v + far, dst, xx, h - b, ww, b);
    }
    for (int yy = b; yy < h - b; yy += c) {
      int hh = Math.min(c, h - b - yy);
      copy(src, u, v + b, dst, 0, yy, b, hh);
      copy(src, u + far, v + b, dst, w - b, yy, b, hh);
      for (int xx = b; xx < w - b; xx += c) copy(src, u + b, v + b, dst, xx, yy, Math.min(c, w - b - xx), hh);
    }
  }

  private static void copy(NativeImage src, int sx, int sy, NativeImage dst, int dx, int dy, int cw, int ch) {
    for (int j = 0; j < ch; j++) for (int i = 0; i < cw; i++) dst.setPixel(dx + i, dy + j, src.getPixel(sx + i, sy + j));
  }

  /** Releases the textures that went out of the cache long enough ago for no draw list to name them. */
  private static void flush(boolean all) {
    if (GONE.isEmpty()) return;
    long now = Util.getMillis();
    var tm = Minecraft.getInstance().getTextureManager();
    GONE.removeIf(b -> {
      if (!all && now - b.goneAt < RELEASE_AFTER_MS) return false;
      tm.release(b.id);
      return true;
    });
  }

  /** The resources were reloaded (or the client is closing): every panel is baked again from the new sheets. */
  static void drop() {
    var tm = Minecraft.getInstance().getTextureManager();
    for (var b : CACHE.values()) tm.release(b.id);
    CACHE.clear();
    bytes = 0;
    flush(true);
    for (var s : SHEETS.values()) s.close();
    SHEETS.clear();
    BROKEN.clear();
    UiKit.HAS.clear();
  }

  static int count() {
    return CACHE.size();
  }

  static long bytes() {
    return bytes;
  }
}
