package br.noctis;

import br.noctis.Dialogue.Act;
import br.noctis.Dialogue.Page;
import br.noctis.Dialogue.Session;
import br.noctis.DialogueNet.Opt;
import br.noctis.DialogueNet.View;
import br.noctis.DialogueScripts.Script;
import br.noctis.QuestData.Weight;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * The conversations with the Elders of the Hall of Oaths. An altar opens a {@link Dialogue.Session} anchored to that altar: the player
 * must stay in the Hall, within reach of it, for any answer to count. The words come from the compiled scripts
 * {@code oath_<bloodline>_first|return|own} (tools/dialogue_src/scenes_oath_*.py). The scripts decide nothing about the oath: the
 * {@code oath:<bloodline>} effect asks {@link Hall#choose}, which only answers while this class is running a confirmed option of a
 * session at that bloodline's altar, and which leaves every rule of swearing to {@link Bloodline#swear}.
 */
final class Elders {
  private Elders() {}

  /** The character of each bloodline, in the order of {@link Bloodline#LINES}. */
  static final String[] SLUG = {"maren", "rada", "naamah", "steinar", "hrodulf", "oona", "dagan", "hesper", "aldric", "dorcas", "quell", "lamb", "bjarnulf"};

  static String scriptId(int line, String phase) {
    return "oath_" + Bloodline.LINES[line].id() + "_" + phase;
  }

  static String refusedFlag(int line) {
    return "oath_" + Bloodline.LINES[line].id() + "_refused";
  }

  /** May this player be in conversation at this altar right now? */
  static boolean standing(ServerPlayer p, int line, BlockPos altar) {
    if (altar == null || line < 0 || line >= Bloodline.LINES.length) return false;
    if (!p.isAlive() || p.isSpectator() || !Hall.inHall(p)) return false;
    var level = (ServerLevel) p.level();
    if (!level.isLoaded(altar) || Hall.lineOfAltar(BuiltInRegistries.BLOCK.getKey(level.getBlockState(altar).getBlock()).getPath()) != line) return false;
    return p.position().distanceToSqr(Vec3.atCenterOf(altar)) <= Dialogue.REACH * Dialogue.REACH;
  }

  /**
   * A player uses the altar of a bloodline. Opens the Elder's conversation that fits them, or says why there is none and returns
   * null: another pact's altar, or another Elder's altar once an oath is sworn.
   */
  static Session open(ServerPlayer p, int line, BlockPos altar) {
    if (!standing(p, line, altar)) return null;
    if (Noctis.get(p, "path") != Bloodline.pact(line)) {
      Noctis.say(p, T.tr("§7These altars belong to another pact."));
      return null;
    }
    int sworn = Bloodline.line(p);
    if (sworn >= 0 && sworn != line) {
      Noctis.say(p, T.tr("§7You are already sworn to %s.", Bloodline.LINES[sworn].title()));
      return null;
    }
    if (sworn == line && Verdict.deaf(p)) {
      Noctis.say(p, Verdict.orphaned(p) ? T.tr("§7The Echo does not answer. You struck down the Elder it was made from.") : T.tr("§7The Echo does not answer. Your secret is still raw in the room."));
      return null;
    }
    var phase = sworn == line ? (Verdict.ready(p) ? "verdict" : "own") : Quests.flag(p, refusedFlag(line)) ? "return" : "first";
    var sc = DialogueScripts.get(scriptId(line, phase));
    if (sc == null) return null;
    var s = new Session();
    s.id = Dialogue.newId();
    s.player = p.getUUID();
    s.elder = line;
    s.altar = altar.immutable();
    s.script = sc.id();
    var around = new AABB(altar).inflate(10);
    for (var m : ((ServerLevel) p.level()).getEntitiesOfClass(Hall.Manifest.class, around, m -> m.line() == line)) s.portrait = m.getId();
    Dialogue.SESSIONS.put(p.getUUID(), s);
    go(p, s, sc, "start", Component.empty());
    Dialogue.render(p, s);
    return s;
  }

  static View view(Session s, Page page, List<Opt> options) {
    var l = Bloodline.LINES[s.elder];
    var name = Dialogue.characterName(SLUG[s.elder]);
    return new View(s.id, s.step, false, s.portrait, name, T.tr("Elder of %s", l.title()), l.c("motto"), name, false, page.line(), page.note(), options, -1, Component.empty(), page.slots(), s.elder);
  }

  private static void go(ServerPlayer p, Session s, Script sc, String id, Component note) {
    s.node = id;
    s.page = () -> page(p, s, sc, id, note);
  }

  private static Page page(ServerPlayer p, Session s, Script sc, String id, Component note) {
    var n = sc.nodes().get(id);
    var acts = new ArrayList<Act>();
    for (int i = 0; i < n.options().size(); i++) {
      var o = n.options().get(i);
      boolean oath = o.effects().stream().anyMatch(e -> e.startsWith("oath:"));
      Component why = null;
      if (oath && Bloodline.line(p) >= 0) why = T.tr("You have already sworn an oath.");
      Component confirm = o.weight() != Weight.DEFINING ? null : Component.translatable(o.confirm());
      var view = new Opt(Component.translatable(o.text()), Component.empty(), why != null, why == null ? Component.empty() : why, o.weight().ordinal());
      int index = i;
      acts.add(new Act(view, () -> !oath || Bloodline.line(p) < 0, confirm, () -> take(p, s, sc, id, index)));
    }
    if (n.options().isEmpty()) acts.add(new Act(new Opt(s.sworn ? T.tr("Leave the Hall.") : T.tr("Farewell."), Component.empty(), false, Component.empty(), 0), () -> true, null, () -> Dialogue.close(p)));
    return new Page(null, false, Component.translatable(n.line()), note, Map.of(), acts);
  }

  private static void take(ServerPlayer p, Session s, Script sc, String id, int index) {
    var o = sc.nodes().get(id).options().get(index);
    // the oath first: if it does not take, nothing else of the option happens
    for (var e : o.effects())
      if (e.startsWith("oath:")) {
        boolean ours = e.equals("oath:" + Bloodline.LINES[s.elder].id()) && o.weight() == Weight.DEFINING;
        s.swearing = ours;
        boolean done;
        try {
          done = ours && Hall.choose(p, s.elder);
        } finally {
          s.swearing = false;
        }
        if (!done) {
          go(p, s, sc, id, T.tr("The oath did not take."));
          return;
        }
        s.sworn = true;
      }
    for (var e : o.effects()) {
      if (e.startsWith("flag:")) Quests.setFlag(p, e.substring(5));
      else if (e.startsWith("give:")) give(p, e.substring(5));
      else if (e.startsWith("verdict:")) Verdict.take(p, s.elder, e.substring(8));
    }
    if (o.go().equals("end")) Dialogue.close(p);
    else go(p, s, sc, o.go(), Component.empty());
  }

  /** A {@code give:<item>[*n]} effect of an Elder's answer: the gift goes into the inventory, never onto the floor of the Hall. */
  static void give(ServerPlayer p, String spec) {
    int star = spec.lastIndexOf('*');
    int n = 1;
    try {
      if (star >= 0) n = Math.clamp(Integer.parseInt(spec.substring(star + 1)), 1, 64);
    } catch (NumberFormatException ignored) {
      star = -1;
    }
    var stack = new net.minecraft.world.item.ItemStack(Quests.itemOf(star < 0 ? spec : spec.substring(0, star)), n);
    if (stack.isEmpty()) return;
    Noctis.say(p, T.tr("§7You receive %s.", stack.getHoverName()));
    Quests.give(p, stack);
  }

  /** The Elder who answers to a Dread kind: kinds 1 to 3 are the lines Vesper, Frostfang and Dawn, four lines apart. */
  static int lineOfKind(int kind) {
    return kind >= 1 && kind <= 3 ? (kind - 1) * 4 : -1;
  }

  /** Is a confirmed oath to this bloodline being taken right now, in a session at its altar? {@link Hall#choose} asks this. */
  static boolean swearing(ServerPlayer p, int line) {
    var s = Dialogue.SESSIONS.get(p.getUUID());
    return s != null && s.swearing && s.elder == line && standing(p, line, s.altar);
  }

  /** A conversation is over, however it ended. A player who swore in it goes home now, after the Elder's last words. */
  static void ended(ServerPlayer p, Session s) {
    Verdict.after(p);
    if (s.elder < 0 || !s.sworn) return;
    s.sworn = false;
    if (Hall.inHall(p) && p.isAlive()) Hall.leave(p);
  }
}
