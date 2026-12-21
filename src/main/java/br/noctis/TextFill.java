package br.noctis;

import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import net.minecraft.network.chat.Component;

/** Client-side words of the dialogue screens: a translated text with its {slot} markers filled, and a deadline in days and hours. */
final class TextFill {
  private TextFill() {}

  private static final Pattern SLOT = Pattern.compile("\\{([a-z_]+)}");

  static String fill(Component text, Map<String, Component> slots) {
    String raw = text.getString();
    if (raw.indexOf('{') < 0) return raw;
    // a fact is itself a sentence with slots of its own, so it goes in first
    var fact = slots.get("fact");
    if (fact != null && raw.contains("{fact}")) raw = raw.replace("{fact}", fact.getString());
    return apply(raw, slots, portuguese());
  }

  /** The slots of a text already translated, filled. */
  static String apply(String raw, Map<String, Component> slots, boolean pt) {
    if (slots.containsKey("count_item")) raw = raw.replace("{count} {item}", "{count_item}");
    raw = articles(raw, slots, pt);
    if (pt) raw = contract(raw, slots);
    var m = SLOT.matcher(raw);
    var out = new StringBuilder();
    while (m.find()) {
      var value = slots.get(m.group(1));
      m.appendReplacement(out, Matcher.quoteReplacement(value == null || m.group(1).equals("fact") ? "…" : value.getString()));
    }
    m.appendTail(out);
    return capitalise(out.toString());
  }

  private static boolean portuguese() {
    return net.minecraft.client.Minecraft.getInstance().getLanguageManager().getSelected().startsWith("pt_");
  }

  private static final Pattern EN_ARTICLE = Pattern.compile("\\b([Aa]n?|[Tt]he) (?=\\{([a-z_]+)})"), PT_ARTICLE = Pattern.compile("(?<![\\p{L}])([Oo]s?|[Aa]s|[Uu]ma?) (?=\\{([a-z_]+)})");

  /** A slot whose value brings its own article ("a captain") does not get the sentence's as well: "A {rank}" is "a captain". */
  private static String articles(String raw, Map<String, Component> slots, boolean pt) {
    var m = (pt ? PT_ARTICLE : EN_ARTICLE).matcher(raw);
    var out = new StringBuilder();
    while (m.find()) {
      var value = slots.get(m.group(2));
      String text = value == null ? "" : value.getString();
      boolean own = text.matches(pt ? "(o|a|os|as|um|uma) .*" : "(a|an|the) .*");
      m.appendReplacement(out, Matcher.quoteReplacement(own ? "" : m.group()));
    }
    m.appendTail(out);
    return out.toString();
  }

  private static final Pattern PREPOSITION = Pattern.compile("\\b([Dd]e|[Ee]m|[Aa]|[Pp]or) \\{([a-z_]+)}");

  /**
   * Portuguese joins a preposition to the article or demonstrative a slot starts with: "de {place}" with "estas bandas" is "destas
   * bandas", with "o Castelo Vharndale" is "do Castelo Vharndale", "em" gives "no", "a" gives "ao" or "à" and "por" gives "pelo".
   * "a" and "por" are only joined for the place slots, because elsewhere "a" is as often an article as a preposition, and a capital "A" starts a sentence.
   */
  private static String contract(String raw, Map<String, Component> slots) {
    var m = PREPOSITION.matcher(raw);
    var out = new StringBuilder();
    while (m.find()) {
      String prep = m.group(1).toLowerCase(java.util.Locale.ROOT), slot = m.group(2);
      var value = slots.get(slot);
      String text = value == null ? "" : value.getString(), joined = null;
      boolean place = slot.equals("place") || slot.equals("near");
      int sp = text.indexOf(' ');
      String head = sp < 0 ? "" : text.substring(0, sp), rest = sp < 0 ? "" : text.substring(sp);
      String first = null;
      boolean article = head.equals("o") || head.equals("a") || head.equals("os") || head.equals("as");
      boolean demonstrative = head.equals("esta") || head.equals("este") || head.equals("estas") || head.equals("estes");
      switch (prep) {
        case "de" -> first = article || demonstrative ? "d" + head : null;
        case "em" -> first = article || demonstrative ? "n" + head : null;
        case "a" -> first = place && article && m.group(1).equals("a") ? (head.equals("o") ? "ao" : head.equals("a") ? "à" : head.equals("os") ? "aos" : "às") : null;
        case "por" -> first = place && article ? (head.equals("o") ? "pelo" : head.equals("a") ? "pela" : head.equals("os") ? "pelos" : "pelas") : null;
        default -> {}
      }
      if (first != null) {
        if (m.group(1).charAt(0) < 'a') first = Character.toUpperCase(first.charAt(0)) + first.substring(1);
        joined = first + rest;
      }
      m.appendReplacement(out, Matcher.quoteReplacement(joined == null ? m.group() : joined));
    }
    m.appendTail(out);
    return out.toString();
  }

  /** A slot at the head of a sentence ("the ashes are...") starts it with a capital letter. */
  private static String capitalise(String s) {
    var out = new StringBuilder(s);
    boolean start = true;
    for (int i = 0; i < out.length(); i++) {
      char c = out.charAt(i);
      if (Character.isLetterOrDigit(c)) {
        if (start && Character.isLowerCase(c)) out.setCharAt(i, Character.toUpperCase(c));
        start = false;
      } else if ((c == '.' || c == '!' || c == '?') && i + 1 < out.length() && out.charAt(i + 1) == ' ' && (i == 0 || out.charAt(i - 1) != '.')) start = true;
    }
    return out.toString();
  }

  static String time(long ticks) {
    long hours = ticks / 1000, days = hours / 24;
    if (days > 0) return TC.s("%s d %s h left", days, hours % 24);
    if (hours > 0) return TC.s("%s h left", hours);
    return TC.s("Less than an hour left");
  }
}
