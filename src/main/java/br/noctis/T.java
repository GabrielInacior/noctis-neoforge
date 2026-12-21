package br.noctis;

import java.nio.charset.StandardCharsets;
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
  private T() {}

  /**
   * Everything that is derived from an English text alone: its key, its leading format codes and the body as stored (with and without
   * arguments). The English texts of the source are a closed set of literals, so these are computed once per text; before, every
   * {@code TC.s} in a frame hashed the text, compiled two regular expressions and lower-cased it again.
   */
  private record Derived(String key, String lead, String plain, String args) {}

  private static final java.util.concurrent.ConcurrentHashMap<String, Derived> DERIVED = new java.util.concurrent.ConcurrentHashMap<>();

  private static Derived derived(String en) {
    var d = DERIVED.get(en);
    if (d != null) return d;
    // a text that is built at run time and never repeats would grow this map for ever: start again past a generous bound
    if (DERIVED.size() > 40_000) DERIVED.clear();
    String lead = computeLead(en);
    String body = en.substring(lead.length());
    d = new Derived(computeKey(en), lead, body.replace("%", "%%"), body);
    DERIVED.put(en, d);
    return d;
  }

  /** Stable key for an English text: noctis.t.&lt;slug&gt;.&lt;10 hex of FNV-1a 64&gt;. */
  static String key(String en) {
    return derived(en).key;
  }

  private static String computeKey(String en) {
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
    return derived(en).lead;
  }

  private static String computeLead(String en) {
    int i = 0;
    while (i + 1 < en.length() && en.charAt(i) == '§' && ChatFormatting.getByCode(en.charAt(i + 1)) != null) i += 2;
    return en.substring(0, i);
  }

  /** English text as it is stored in en_us.json. */
  static String esc(String en, boolean hasArgs) {
    var d = derived(en);
    return hasArgs ? d.args : d.plain;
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
    return str(derived(en), en, args);
  }

  static String sk(String key, String en, Object... args) {
    Language l = Language.getInstance();
    return lead(en) + format(l.has(key) ? l.getOrDefault(key) : esc(en, args.length > 0), args);
  }

  /**
   * What a text without arguments says in one language: resolved once and kept until the language object changes (a language switch or a
   * resource reload builds a new one). The client draws the same few hundred texts every frame.
   */
  private static final class Resolved {
    final Language lang;
    final java.util.concurrent.ConcurrentHashMap<String, String> plain = new java.util.concurrent.ConcurrentHashMap<>();

    Resolved(Language lang) {
      this.lang = lang;
    }
  }

  private static volatile Resolved resolved = new Resolved(null);

  private static Resolved now(Language l) {
    var r = resolved;
    if (r.lang != l) resolved = r = new Resolved(l);
    return r;
  }

  private static String str(Derived d, String en, Object[] args) {
    Language l = Language.getInstance();
    if (args.length == 0) {
      var r = now(l);
      String v = r.plain.get(en);
      if (v == null) {
        v = d.lead + format(l.has(d.key) ? l.getOrDefault(d.key) : d.plain);
        if (r.plain.size() > 40_000) r.plain.clear();
        r.plain.put(en, v);
      }
      return v;
    }
    return d.lead + format(l.has(d.key) ? l.getOrDefault(d.key) : d.args, args);
  }

  /** Minimal %s, %d, %1$s, %% formatter (java.util.Formatter would choke on "40% damage"). */
  static String format(String v, Object... args) {
    if (v.indexOf('%') < 0) return v;
    StringBuilder out = new StringBuilder(v.length() + 16);
    int next = 0, n = v.length();
    for (int i = 0; i < n; i++) {
      char c = v.charAt(i);
      if (c != '%') {
        out.append(c);
        continue;
      }
      // %[digits$][s|d|%]: anything else is left as typed
      int j = i + 1, k = j;
      while (k < n && v.charAt(k) >= '0' && v.charAt(k) <= '9') k++;
      int index = -1, at = j;
      if (k > j && k < n && v.charAt(k) == '$') {
        index = Integer.parseInt(v.substring(j, k)) - 1;
        at = k + 1;
      }
      char kind = at < n ? v.charAt(at) : 0;
      if (kind != 's' && kind != 'd' && kind != '%') {
        out.append('%');
        continue;
      }
      if (kind == '%') out.append('%');
      else {
        int a = index >= 0 ? index : next++;
        Object arg = a < args.length ? args[a] : "";
        out.append(arg instanceof Component comp ? comp.getString() : String.valueOf(arg));
      }
      i = at;
    }
    return out.toString();
  }
}
