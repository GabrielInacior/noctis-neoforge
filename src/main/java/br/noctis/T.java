package br.noctis;

import java.nio.charset.StandardCharsets;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import net.minecraft.ChatFormatting;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;

/**
 * Translation helpers shared by client and server (no client imports). The English text in the
 * source is the fallback and the source of truth for en_us.json: tools/i18n.py scans for
 * {@code T.tr("..")}, {@code T.n("..")}, {@code TC.s("..")} and {@code T.k("key", "..")}.
 *
 * <ul>
 *   <li>{@link #tr}: a translatable Component keyed by a hash of the English text. The server
 *       sends the key, each client renders it in its own language.
 *   <li>{@link #k}: the same with a structured key (art.riposte.name), for data tables.
 *   <li>{@link #n}: identity marker for English text stored in a table; whoever displays the
 *       entry passes it through {@link #tr} or {@code TC.s}.
 *   <li>{@link #s}: a String in the language of the current process (client or integrated
 *       server). Only for client-side drawing; servers must send Components.
 * </ul>
 *
 * A literal percent sign is written %% when the text has arguments. Texts without arguments may
 * use a bare % (it is escaped here and by tools/i18n.py before it reaches Minecraft's formatter).
 */
final class T {
  private static final Pattern PH = Pattern.compile("%(?:(\\d+)\\$)?([sd%])");

  private T() {}

  /** Stable key for an English text: noctis.t.&lt;slug&gt;.&lt;10 hex of FNV-1a 64&gt;. */
  static String key(String en) {
    long h = 0xcbf29ce484222325L;
    for (byte b : en.getBytes(StandardCharsets.UTF_8)) {
      h ^= b & 0xff;
      h *= 0x100000001b3L;
    }
    StringBuilder slug = new StringBuilder();
    String plain = en.replaceAll("§.", "").toLowerCase(java.util.Locale.ROOT);
    int words = 0;
    for (String w : plain.split("[^a-z0-9]+")) {
      if (w.isEmpty()) continue;
      if (slug.length() > 0) slug.append('_');
      slug.append(w);
      if (++words >= 4 || slug.length() >= 24) break;
    }
    if (slug.length() > 28) slug.setLength(28);
    return "noctis.t." + (slug.length() == 0 ? "x" : slug) + "." + String.format("%016x", h).substring(0, 10);
  }

  /**
   * Leading format codes ("§7", "§l§c") are not part of the translatable text: they are applied
   * as the style of the whole component, so they also colour the arguments and the pieces after
   * them (legacy codes do not carry across the pieces of a translatable). Mid-sentence codes stay
   * in the text. The catalog stores the English text without the leading codes.
   */
  static String lead(String en) {
    int i = 0;
    while (i + 1 < en.length() && en.charAt(i) == '§' && ChatFormatting.getByCode(en.charAt(i + 1)) != null) i += 2;
    return en.substring(0, i);
  }

  /** English text as it is stored in en_us.json. */
  static String esc(String en, boolean hasArgs) {
    String body = en.substring(lead(en).length());
    return hasArgs ? body : body.replace("%", "%%");
  }

  private static MutableComponent styled(MutableComponent c, String en) {
    String lead = lead(en);
    for (int i = 0; i < lead.length(); i += 2) c.withStyle(ChatFormatting.getByCode(lead.charAt(i + 1)));
    return c;
  }

  static MutableComponent tr(String en, Object... args) {
    return styled(Component.translatableWithFallback(key(en), esc(en, args.length > 0), args), en);
  }

  static MutableComponent k(String key, String en, Object... args) {
    return styled(Component.translatableWithFallback(key, esc(en, args.length > 0), args), en);
  }

  /** A component coloured with a legacy colour code such as "§c" (for use as an argument). */
  static MutableComponent col(String code, Component c) {
    return c.copy().withStyle(ChatFormatting.getByCode(code.charAt(1)));
  }

  static MutableComponent col(String code, String literal) {
    return Component.literal(literal).withStyle(ChatFormatting.getByCode(code.charAt(1)));
  }

  /** Marks a table entry for extraction. Returns the English text unchanged. */
  static String n(String en) {
    return en;
  }

  /** The text in the current language (client, or the integrated server). */
  static String s(String en, Object... args) {
    return str(key(en), en, args);
  }

  static String sk(String key, String en, Object... args) {
    return str(key, en, args);
  }

  private static String str(String key, String en, Object[] args) {
    Language l = Language.getInstance();
    String v = l.has(key) ? l.getOrDefault(key) : esc(en, args.length > 0);
    return lead(en) + format(v, args);
  }

  /** Minimal %s, %d, %1$s, %% formatter (java.util.Formatter would choke on "40% damage"). */
  static String format(String v, Object... args) {
    if (v.indexOf('%') < 0) return v;
    Matcher m = PH.matcher(v);
    StringBuilder out = new StringBuilder();
    int next = 0;
    while (m.find()) {
      m.appendReplacement(out, "");
      if (m.group(2).equals("%")) out.append('%');
      else {
        int i = m.group(1) != null ? Integer.parseInt(m.group(1)) - 1 : next++;
        Object a = i < args.length ? args[i] : "";
        out.append(a instanceof Component c ? c.getString() : String.valueOf(a));
      }
    }
    m.appendTail(out);
    return out.toString();
  }
}
