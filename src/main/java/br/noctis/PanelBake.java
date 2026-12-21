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
 * The 9-slice panels of the GUI, each baked once into one texture of its own size and drawn with one blit.
 *
 * <p>A full-screen panel is some 400 tiles of 16x16, every tile one element of the draw list, and the game's layering of the list compares each
 * new element with the ones before it: that was 43 percent of the render thread in the Clans, Journal, Guide and Web screens
 * (docs/PERFORMANCE.md, "Client"). The baked texture holds exactly the pixels the tiles drew, copied tile by tile with the same rules
 * ({@link UiKit#panel} falls back to the tiles when a panel cannot be baked), so the picture does not change.
 *
 * <p>Textures are kept by (sheet, style, width, height), least recently used first out, within {@link #BUDGET} bytes. A texture that goes out is
 * only released after a delay, because the draw list of the frame in progress may still name it. The cache is dropped when the resources reload.
 */
final class PanelBake {
  private PanelBake() {}

  private record Key(String sheet, int style, int w, int h) {}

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

  /** The texture of a panel, or null when it has to be drawn as tiles (too small, too big, or the sheet cannot be read). */
  static Identifier get(String sheet, int style, int w, int h) {
    // under 16 a corner overlaps the opposite one, and the tiles blend where a copy would overwrite
    if (w < 16 || h < 16 || 2L * w * h * 4 > BIGGEST || BROKEN.contains(sheet)) return null;
    var key = new Key(sheet, style, w, h);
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
      if (src.getWidth() != 32 || src.getHeight() != 96) {
        src.close();
        BROKEN.add(sheet);
        return null;
      }
      SHEETS.put(sheet, src);
    }
    var tex = new DynamicTexture("noctis_panel", w, h, false);
    compose(src, tex.getPixels(), style * 32, w, h);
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

  /** The nine slices, with the tiling rules of {@link UiKit#panel}: 8 pixel corners, edges and centre in 16 pixel steps, the last one cut short. */
  static void compose(NativeImage src, NativeImage dst, int v, int w, int h) {
    int c = 8;
    copy(src, 0, v, dst, 0, 0, c, c);
    copy(src, 32 - c, v, dst, w - c, 0, c, c);
    copy(src, 0, v + 32 - c, dst, 0, h - c, c, c);
    copy(src, 32 - c, v + 32 - c, dst, w - c, h - c, c, c);
    for (int xx = c; xx < w - c; xx += 16) {
      int ww = Math.min(16, w - c - xx);
      copy(src, c, v, dst, xx, 0, ww, c);
      copy(src, c, v + 32 - c, dst, xx, h - c, ww, c);
    }
    for (int yy = c; yy < h - c; yy += 16) {
      int hh = Math.min(16, h - c - yy);
      copy(src, 0, v + c, dst, 0, yy, c, hh);
      copy(src, 32 - c, v + c, dst, w - c, yy, c, hh);
      for (int xx = c; xx < w - c; xx += 16) copy(src, c, v + c, dst, xx, yy, Math.min(16, w - c - xx), hh);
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
