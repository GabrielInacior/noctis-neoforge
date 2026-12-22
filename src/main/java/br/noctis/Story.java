package br.noctis;

import br.noctis.DialogueScripts.Script;
import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.Filterable;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.WrittenBookContent;

/**
 * The campaign spine (docs/LORE.md, "Story depth round"). Three jobs, all driven by data written by tools/story_build.py:
 *
 * <ul>
 *   <li>Delivery: scenes that no resident opens (the pact chains' guests, the town witnesses, the Hall, the realms) are opened here when the
 *       player stands where their {@code where:} tag says, at most one every {@link #GAP} ticks and only when it is calm.
 *   <li>The thread chapters of the Journal: each thread of story.json is a chapter whose steps are done when their conditions hold.
 *   <li>The Chronicle: a written book told from the history the player has made (the Tesserae, the Elders, the flags of the table).
 * </ul>
 *
 * Nothing here is saved on its own: the state is the Quests flags the scenes already set, plus a handful of {@code story_*} flags that
 * {@link #sync} derives from the Compact, so the whole campaign stays inside the bounded QuestData.
 */
final class Story {
  private Story() {}

  /** Ticks between two story scenes, and the delay after one is left unfinished. */
  static final long GAP = 2400, LEFT = 6000;
  /** Pages a Chronicle can have (a book may have 100). */
  static final int MAX_PAGES = 90, PER_PAGE = 2;
  static final String NOW = "noctisStoryAt";

  /** {@code where} is "hall", "realm:x", "site:x", "faction:x" or "any", with "@n" for a Blood Level the step needs. */
  record Step(String id, String text, List<String> done, String where) {}

  record Echo(String flag, String owner, int valence, String key) {}

  record Thread(String id, int act, String pact, List<String> start, String title, String blurb, List<Step> steps) {}

  record Entry(String section, String id, String when, String key) {}

  private static Map<String, String> names;
  private static List<Thread> threads;
  private static List<String[]> sections;
  private static List<Entry> chronicle;
  private static List<Script> delivered;
  private static List<Echo> echoes;

  static List<Echo> echoes() {
    load();
    return echoes;
  }

  static synchronized void load() {
    if (threads != null) return;
    var n = new HashMap<String, String>();
    var t = new ArrayList<Thread>();
    var s = new ArrayList<String[]>();
    var c = new ArrayList<Entry>();
    var ec = new ArrayList<Echo>();
    try (Reader r = new InputStreamReader(Story.class.getResourceAsStream("/data/noctis/story/story.json"), StandardCharsets.UTF_8)) {
      var j = JsonParser.parseReader(r).getAsJsonObject();
      for (var e : j.getAsJsonObject("names").entrySet()) n.put(e.getKey(), e.getValue().getAsString());
      for (var te : j.getAsJsonArray("threads")) {
        var o = te.getAsJsonObject();
        var steps = new ArrayList<Step>();
        for (var se : o.getAsJsonArray("steps")) {
          var so = se.getAsJsonObject();
          steps.add(new Step(so.get("id").getAsString(), so.get("text").getAsString(), strings(so.getAsJsonArray("done")), so.get("where").getAsString()));
        }
        t.add(new Thread(o.get("id").getAsString(), o.get("act").getAsInt(), o.get("pact").getAsString(), strings(o.getAsJsonArray("start")), o.get("title").getAsString(), o.get("blurb").getAsString(), List.copyOf(steps)));
      }
      for (var ee : j.getAsJsonArray("echoes")) {
        var o = ee.getAsJsonObject();
        ec.add(new Echo(o.get("flag").getAsString(), o.get("owner").getAsString(), o.get("valence").getAsInt(), o.get("key").getAsString()));
      }
      for (var se : j.getAsJsonArray("sections")) s.add(new String[] {se.getAsJsonObject().get("id").getAsString(), se.getAsJsonObject().get("key").getAsString()});
      for (var ce : j.getAsJsonArray("chronicle")) {
        var o = ce.getAsJsonObject();
        c.add(new Entry(o.get("section").getAsString(), o.get("id").getAsString(), o.get("when").getAsString(), o.get("key").getAsString()));
      }
    } catch (Exception e) {
      throw new IllegalStateException("story.json does not load", e);
    }
    t.sort(Comparator.comparingInt(Thread::act));
    names = n;
    sections = s;
    chronicle = c;
    echoes = List.copyOf(ec);
    threads = t;
  }

  private static List<String> strings(com.google.gson.JsonArray a) {
    var out = new ArrayList<String>();
    for (var e : a) out.add(e.getAsString());
    return out;
  }

  static List<Thread> threads() {
    load();
    return threads;
  }

  static List<Entry> chronicleTable() {
    load();
    return chronicle;
  }

  /** The display name of a character the story gives a name to (not a resident of the Dialogue table), or null. */
  static Component name(String slug) {
    load();
    var key = names.get(slug);
    return key == null ? null : Component.translatable(key);
  }

  /** A condition of the data: any of several joined with a bar. */
  static boolean test(ServerPlayer p, String cond) {
    for (var alt : cond.split("\\|")) if (Dialogue.test(p, -1, alt)) return true;
    return false;
  }

  static boolean all(ServerPlayer p, List<String> conds) {
    for (var c : conds) if (!test(p, c)) return false;
    return true;
  }

  // ------------------------------------------------------------------ the flags derived from the Compact

  /** Keeps the story_* flags in step with what the Compact records. Cheap; called before every decision this class takes. */
  static void sync(ServerPlayer p) {
    var b = Quests.book(Quests.server(p), p);
    int pact = Noctis.get(p, "path");
    if (pact >= 1) Quests.setFlag(b, "story_sworn");
    int count = Compact.count(p);
    for (int i = 1; i <= 3; i++) if (count >= i) Quests.setFlag(b, "story_tess_" + i);
    int slain = 0, stolen = 0, given = 0;
    if (pact >= 1 && pact <= 3)
      for (int line : Bloodline.linesOf(pact))
        switch (Compact.how(p, line)) {
          case Compact.SLAIN -> slain++;
          case Compact.STOLEN -> stolen++;
          case Compact.GIVEN -> given++;
          default -> {}
        }
    if (slain + stolen + given > 0) {
      var major = slain >= stolen && slain >= given ? "slain" : stolen >= given ? "stolen" : "given";
      for (var w : new String[] {"slain", "stolen", "given"}) if (!w.equals(major)) b.flags.remove("story_major_" + w);
      Quests.setFlag(b, "story_major_" + major);
    }
    int ending = Noctis.data(p).getIntOr(Verdict.ENDING, 0);
    if (ending != 0) {
      Quests.setFlag(b, "story_corona");
      Quests.setFlag(b, "story_epithet_" + new String[] {"", "tyrant", "hidden", "concord"}[Math.clamp(ending, 1, 3)]);
    }
    int enough = (b.flags.contains("w_enough_over") ? 1 : 0) + (b.flags.contains("w_enough_limiar") ? 1 : 0) + (b.flags.contains("w_enough_gehena") ? 1 : 0);
    for (int i = 1; i <= 3; i++) if (enough >= i) Quests.setFlag(b, "story_enough_" + i);
  }

  // ------------------------------------------------------------------ delivery

  /** Scenes that nothing but this class opens: tagged wired:story, or chain and town scenes of a person who is not a resident. */
  static List<Script> delivered() {
    var out = delivered;
    if (out != null) return out;
    var list = new ArrayList<Script>();
    for (var sc : DialogueScripts.scripts().values()) if (isDelivered(sc)) list.add(sc);
    list.sort(Comparator.comparing(Script::id));
    delivered = out = List.copyOf(list);
    return out;
  }

  static boolean isDelivered(Script sc) {
    if (sc.has("wired:story")) return true;
    return (sc.has("kind:chain") || sc.has("kind:masq")) && !Dialogue.isResident(sc.tag("char:")) && !sc.tag("faction:").isEmpty();
  }

  /** Tests have no settlements to stand in; they say where the player is. */
  static Boolean hereOverride;

  /** Is the player where the scene says it happens? */
  static boolean here(ServerPlayer p, Script sc) {
    if (hereOverride != null) return hereOverride;
    var where = sc.tag("where:");
    if (where.isEmpty()) where = "town";
    if (where.equals("hall")) return p.level().dimension() == Hall.KEY;
    if (where.startsWith("realm:")) return Denizens.realm(p.level()).equals(where.substring(6));
    if (!(p.level() instanceof ServerLevel l)) return false;
    var brain = WorldBrain.get(l.getServer());
    int x = p.getBlockX(), z = p.getBlockZ();
    var dim = l.dimension().identifier();
    if (where.startsWith("site:")) {
      int d = brain.dimIfKnown(dim);
      var site = where.substring(5);
      for (var s : brain.settlements.values()) {
        if (s.dim != d || !s.site.equals(site)) continue;
        double dx = s.x - x, dz = s.z - z;
        if (Math.sqrt(dx * dx + dz * dz) <= s.radius + 24) return true;
      }
      return false;
    }
    int f = SceneTalk.factionId(sc.tag("faction:"));
    return brain.within(dim, x, z, 24, f) != null;
  }

  /** The scenes a player could be given now, in the order they would be offered. */
  static List<Script> eligible(ServerPlayer p) {
    var out = new ArrayList<Script>();
    var b = Quests.peek(p);
    if (b == null) return out;
    for (var sc : delivered()) if (!b.seen.contains(sc.id()) && SceneTalk.needsHold(p, sc) && here(p, sc)) out.add(sc);
    return out;
  }

  /** The scene a player is given now, or null. */
  static Script pick(ServerPlayer p) {
    var all = eligible(p);
    return all.isEmpty() ? null : all.getFirst();
  }

  /** Every 60 ticks. Opens at most one story scene when the player is calm and the last one is long enough ago. */
  static boolean step(ServerPlayer p, long now) {
    if (SceneTalk.busy(p) || !SceneTalk.reachable(p) || now < p.getPersistentData().getLongOr(NOW, 0L) || !SceneTalk.calm(p)) return false;
    sync(p);
    var sc = pick(p);
    return sc != null && open(p, sc);
  }

  static boolean open(ServerPlayer p, Script sc) {
    var who = sc.tag("char:");
    if (who.isEmpty()) who = sc.speaker();
    var name = who.isEmpty() || who.equals("narrator") || who.equals("npc") ? Component.empty() : Dialogue.characterName(who);
    boolean ok =
        SceneTalk.open(
            p,
            sc,
            null,
            name,
            SceneTalk.factionId(sc.tag("faction:")),
            (player, node) -> player.getPersistentData().putLong(NOW, player.level().getGameTime() + (node == null ? LEFT : GAP)));
    if (ok && !name.getString().isEmpty() && !sc.has("where:hall") && !sc.tag("where:").startsWith("realm:") && !sc.has("kind:ending")) {
      p.sendSystemMessage(Component.translatable("noctis.story.ui.finds", name).withStyle(ChatFormatting.GOLD));
    }
    return ok;
  }

  // ------------------------------------------------------------------ the thread chapters of the Journal

  static String actKey(int act) {
    return "noctis.story.ui.act_" + act;
  }

  /** One chapter for each thread that has begun, in the order of the acts: the finished steps, then the one in front of the player. */
  static List<DialogueNet.Chapter> chapters(ServerPlayer p) {
    sync(p);
    var out = new ArrayList<DialogueNet.Chapter>();
    for (var t : threads()) {
      if (!t.pact().isEmpty() && Noctis.get(p, "path") != List.of("", "vampire", "werewolf", "hunter").indexOf(t.pact())) continue;
      if (!all(p, t.start())) continue;
      var lines = new ArrayList<Component>();
      lines.add(Component.translatable(t.blurb()).withStyle(ChatFormatting.ITALIC));
      boolean done = true;
      for (var s : t.steps()) {
        boolean ok = all(p, s.done());
        lines.add(Component.literal(ok ? "✔ " : "> ").append(Component.translatable(s.text())));
        lines.add(Component.literal("   ").append(ok ? T.tr("Paid: %s", Coins.words(Rewards.THREAD_STEP * t.act())) : T.tr("Pays %s", Coins.words(Rewards.THREAD_STEP * t.act()))).withStyle(ChatFormatting.GOLD));
        if (!ok) {
          lines.add(Guidance.placeLine(p, s.where()).copy().withStyle(ChatFormatting.GRAY));
          done = false;
          break;
        }
      }
      var state = Component.translatable(actKey(t.act()));
      lines.add(T.tr("The whole thread pays %s more", Coins.words(Rewards.THREAD_DONE * t.act())).copy().withStyle(ChatFormatting.GOLD));
      if (done) state = state.append(Component.literal("  ·  ")).append(Component.translatable("noctis.story.ui.thread_done"));
      out.add(new DialogueNet.Chapter(0, done ? 5 : 4, 0, Component.translatable(t.title()), state, lines));
    }
    return out;
  }

  /** Pays the steps of the threads that are done, once each, in order; then the thread. */
  static void reward(ServerPlayer p) {
    for (var t : threads()) {
      if (!t.pact().isEmpty() && Noctis.get(p, "path") != List.of("", "vampire", "werewolf", "hunter").indexOf(t.pact())) continue;
      if (!all(p, t.start())) continue;
      int i = 0;
      for (; i < t.steps().size() && all(p, t.steps().get(i).done()); i++)
        Rewards.once(p, "step:" + t.id() + ":" + t.steps().get(i).id(), (long) Rewards.THREAD_STEP * t.act(), Component.translatable(t.title()));
      if (i == t.steps().size()) Rewards.once(p, "thread:" + t.id(), (long) Rewards.THREAD_DONE * t.act(), Component.translatable(t.title()));
    }
  }

  // ------------------------------------------------------------------ effects of scenes

  static boolean handles(String effect) {
    return effect.equals("chronicle") || effect.startsWith("realm:");
  }

  /** Applies a story effect. Returns the note to show with the next page, or null. */
  static Component effect(ServerPlayer p, String e) {
    if (e.equals("chronicle")) {
      var book = chronicle(p);
      Quests.give(p, book);
      return Component.translatable("noctis.story.ui.chron_title", p.getPlainTextName());
    }
    var parts = e.split(":");
    int a = SceneTalk.factionId(parts[1]), b = SceneTalk.factionId(parts[2]);
    if (a < 0 || b < 0 || a == b) return null;
    int delta = Integer.parseInt(parts[3].replace("+", ""));
    var server = Quests.server(p);
    var brain = WorldBrain.get(server);
    long now = Quests.clock(server);
    brain.shiftRelation(a, b, delta, now);
    brain.setBias(a, b, brain.biasOf(a, b) + delta);
    return Component.translatable("noctis.story.ui.realm_shift", T.tr(Denizens.FACTIONS[a].name()), T.tr(Denizens.FACTIONS[b].name()));
  }

  // ------------------------------------------------------------------ the Chronicle

  private static String ui(String id) {
    return "noctis.story.ui." + id;
  }

  /** The Chronicle of the player's reign: a written book that tells what the player did, from what is stored. Deterministic. */
  static ItemStack chronicle(ServerPlayer p) {
    sync(p);
    var pages = new ArrayList<Component>();
    int pact = Noctis.get(p, "path");
    int ending = Noctis.data(p).getIntOr(Verdict.ENDING, 0);
    int deed = Vault.deed(p);
    var epithet = Component.translatable(ui("chron_epithet_" + Math.clamp(ending, 0, 3)));
    pages.add(Component.translatable(ui("chron_cover"), p.getPlainTextName(), epithet));
    int slain = 0, stolen = 0, given = 0;
    var elders = new ArrayList<Component>();
    if (pact >= 1 && pact <= 3) {
      var d = Nemesis.data(Quests.server(p));
      for (int line : Bloodline.linesOf(pact)) {
        switch (Compact.how(p, line)) {
          case Compact.SLAIN -> slain++;
          case Compact.STOLEN -> stolen++;
          case Compact.GIVEN -> given++;
          default -> {}
        }
        var seat = Seat.ofLine(line);
        if (seat == null || seat.faction() < 0 || !Compact.obtainable(line)) continue;
        String state = switch (d.elder[seat.faction()]) {
          case Seat.DEAD -> "dead";
          case Seat.ROBBED -> "robbed";
          case Seat.KIN -> "kin";
          case Seat.SPENT -> "spent";
          default -> "alive";
        };
        elders.add(Component.translatable(ui("chron_elder_" + state), T.tr(Compact.ELDERS[line])));
      }
    }
    pages.add(Component.translatable(ui("chron_tess"), slain, stolen, given));
    for (int i = 0; i < elders.size(); i += PER_PAGE) {
      var page = Component.translatable(ui("chron_elders")).withStyle(ChatFormatting.BOLD, ChatFormatting.GOLD).append("\n\n");
      for (int k = i; k < Math.min(i + PER_PAGE, elders.size()); k++) page.append(elders.get(k)).append("\n\n");
      pages.add(page);
    }
    var table = chronicleTable();
    for (var sec : sections) {
      var sentences = new ArrayList<Component>();
      for (var c : table) if (c.section().equals(sec[0]) && test(p, c.when())) sentences.add(Component.translatable(c.key()));
      for (int i = 0; i < sentences.size(); i += PER_PAGE) {
        MutableComponent head = Component.translatable(sec[1]).withStyle(ChatFormatting.BOLD, ChatFormatting.GOLD);
        if (i > 0) head = Component.translatable(ui("chron_page_cont"), Component.translatable(sec[1])).withStyle(ChatFormatting.BOLD, ChatFormatting.GOLD);
        var page = head.append("\n\n");
        for (int k = i; k < Math.min(i + PER_PAGE, sentences.size()); k++) page.append(sentences.get(k)).append("\n\n");
        pages.add(page);
      }
    }
    var b = Quests.book(Quests.server(p), p);
    int enough = (b.flags.contains("w_enough_over") ? 1 : 0) + (b.flags.contains("w_enough_limiar") ? 1 : 0) + (b.flags.contains("w_enough_gehena") ? 1 : 0);
    if (b.flags.contains("w_shard_over") || b.flags.contains("w_shard_limiar") || b.flags.contains("w_shard_gehena")) pages.add(Component.translatable(ui("chron_enough"), enough));
    pages.add(Component.translatable(ui(switch (deed) {
      case Vault.REIGN -> "chron_deed_reign";
      case Vault.RELEASE -> "chron_deed_release";
      case Vault.MEND -> "chron_deed_mend";
      default -> "chron_deed_none";
    })));
    pages.add(Component.translatable(ui("chron_last")));
    while (pages.size() > MAX_PAGES) pages.remove(pages.size() - 3);  // never reached by the table: story_check.py proves the worst case
    var stack = new ItemStack(Items.WRITTEN_BOOK);
    stack.set(DataComponents.WRITTEN_BOOK_CONTENT, new WrittenBookContent(Filterable.passThrough("Chronicle"), p.getPlainTextName(), 0, new ArrayList<>(pages.stream().map(Filterable::passThrough).toList()), true));
    stack.set(DataComponents.CUSTOM_NAME, Component.translatable(ui("chron_title"), p.getPlainTextName()));
    return stack;
  }

  /** For tests: the threads' state as the Journal would show it, thread id to the index of the step in front of the player (steps().size() when done). */
  static Map<String, Integer> progress(ServerPlayer p) {
    var out = new LinkedHashMap<String, Integer>();
    for (var t : threads()) {
      if (!t.pact().isEmpty() && Noctis.get(p, "path") != List.of("", "vampire", "werewolf", "hunter").indexOf(t.pact())) continue;
      if (!all(p, t.start())) continue;
      int i = 0;
      while (i < t.steps().size() && all(p, t.steps().get(i).done())) i++;
      out.put(t.id(), i);
    }
    return out;
  }
}
