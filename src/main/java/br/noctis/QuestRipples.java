package br.noctis;

import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import br.noctis.QuestData.Book;
import br.noctis.QuestData.Ripple;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;

/**
 * The ripples (docs/DIALOGUE.md section 5): consequences scheduled by a decision, fired once when their day comes. A ripple is a
 * record in the player's book (when, handler id, argument, the decision that caused it). Firing removes it first and then runs its
 * handler, so a handler that throws still fires once and never twice, and a restart between the two cannot repeat it. A ripple that
 * is due while its player is away waits for the next login. The built-in handlers are the ones the dialogue scripts name:
 * {@code nemesis_returns}, {@code succession_resolves}, {@code witness_talks} and {@code young_remember}. Each returns the one line
 * that tells the player it has landed, and writes a short outcome code into the decision that caused it for the Journal.
 */
final class QuestRipples {
  private QuestRipples() {}

  interface Handler {
    /** Runs the consequence and returns the line for the player (or null for none). */
    Component fire(MinecraftServer s, ServerPlayer p, Book b, Ripple r, long now);
  }

  static final Map<String, Handler> HANDLERS = new LinkedHashMap<>();

  /** Registers a handler (the tests add their own). */
  static void on(String id, Handler h) {
    HANDLERS.put(id, h);
  }

  static void init() {
    on("nemesis_returns", QuestRipples::nemesisReturns);
    on("succession_resolves", QuestRipples::successionResolves);
    on("witness_talks", QuestRipples::witnessTalks);
    on("young_remember", QuestRipples::youngRemember);
  }

  /** Fires every ripple of the book whose day has come, oldest day first, each exactly once. Returns how many fired. */
  static int fireDue(MinecraftServer s, ServerPlayer p, Book b, long now) {
    var due = new ArrayList<Ripple>();
    for (var r : b.ripples) if (r.when <= now) due.add(r);
    if (due.isEmpty()) return 0;
    due.sort(Comparator.comparingLong(r -> r.when));
    int n = 0;
    for (var r : due) {
      if (!b.ripples.remove(r)) continue;
      QuestData.of(s).setDirty();
      Component line = null;
      var h = HANDLERS.get(r.id);
      // the generic ripples of the scripts: set_<flag> and clear_<flag>
      if (h == null && r.id.startsWith("set_")) Quests.setFlag(b, r.id.substring(4));
      else if (h == null && r.id.startsWith("clear_")) b.flags.remove(r.id.substring(6));
      try {
        if (h != null) line = h.fire(s, p, b, r, now);
      } catch (RuntimeException e) {
        org.slf4j.LoggerFactory.getLogger("noctis").error("[Quests] ripple {}", r.id, e);
      }
      if (h != null && line != null) Noctis.say(p, line);
      n++;
    }
    return n;
  }

  /** Writes what a ripple caused into the decision it came from. */
  static void outcome(Book b, Ripple r, String code) {
    var d = b.decision(r.decision);
    if (d != null) d.outcome = code;
  }

  // ------------------------------------------------------------------ handlers

  /**
   * A Nemesis the player spared or humiliated comes back. Which of the two memories is the newer decides: spared, it repays with silver, a
   * favour owed (the memory FAVOUR tilts its duels) and a lower grudge; humiliated, it comes with a knife: more experience, a price on the
   * player's head and a higher grudge. The Nemesis is the subject of the quest the ripple carries, else the one with the newest such memory.
   */
  static Component nemesisReturns(MinecraftServer s, ServerPlayer p, Book b, Ripple r, long now) {
    var nd = Nemesis.data(s);
    var q = b.find(r.arg);
    Rec pick = null;
    NemesisData.Memory mem = null;
    for (var n : nd.byId.values()) {
      if (n.state == State.DEAD || n.state == State.EXILED) continue;
      if (q != null && !q.param("target").isEmpty() && !n.id.toString().equals(q.param("target")) && !n.id.toString().equals(q.param("rival"))) continue;
      for (var m : n.memory) if (p.getUUID().equals(m.player) && (m.kind == Mem.SPARED || m.kind == Mem.HUMILIATED) && (mem == null || m.time >= mem.time)) {
        mem = m;
        pick = n;
      }
    }
    if (pick == null && q != null) return nemesisReturns(s, p, b, new Ripple(r.when, r.id, "", r.decision), now);
    if (pick == null) {
      outcome(b, r, "none");
      return T.k("noctis.quest.ripple.none", "§7Nobody came back for you.");
    }
    var brain = WorldBrain.get(s);
    long game = Quests.clock(s);
    if (mem.kind == Mem.SPARED) {
      Nemesis.remember(pick, Mem.FAVOUR, p.getUUID(), now, p.blockPosition().asLong());
      brain.adjustEsteem(p.getUUID(), p.getPlainTextName(), pick.faction, 6, game);
      brain.shiftGrudge(p.getUUID(), p.getPlainTextName(), pick.faction, -6, game);
      Quests.give(p, new ItemStack(Quests.itemOf(QuestTemplates.SILVER), 2 + pick.rank));
      outcome(b, r, "favour");
      return T.k("noctis.quest.ripple.favour", "§a%s has not forgotten that you spared it. It leaves silver and a favour owed.", Nemesis.plain(pick));
    }
    Nemesis.gain(pick, 25);
    pick.bounty = Math.min(500, pick.bounty + 10 + 5 * pick.rank);
    pick.fear = Math.max(0, pick.fear - 10);
    brain.shiftGrudge(p.getUUID(), p.getPlainTextName(), pick.faction, 8, game);
    nd.setDirty();
    outcome(b, r, "knife");
    return T.k("noctis.quest.ripple.knife", "§c%s comes back with a knife. There is a price on your head now.", Nemesis.plain(pick));
  }

  /**
   * A contested seat is settled. The quest the ripple carries names the candidates (its params {@code target} and {@code rival}); the flag of the
   * player's choice ({@code backed_elda} or {@code backed_a} for the first, {@code backed_marta} or {@code backed_b} for the second, none for
   * neither) decides which one is promoted, if its next seat is free. The seat is filled by the chart anyway when nobody was backed.
   */
  static Component successionResolves(MinecraftServer s, ServerPlayer p, Book b, Ripple r, long now) {
    var q = b.find(r.arg);
    var nd = Nemesis.data(s);
    int side = b.flags.contains("backed_elda") || b.flags.contains("backed_a") ? 0 : b.flags.contains("backed_marta") || b.flags.contains("backed_b") ? 1 : -1;
    if (side >= 0 && q != null) {
      var cand = nd.get(q.paramId(side == 0 ? "target" : "rival"));
      if (cand != null && cand.state.seated() && cand.state != State.CAPTIVE) {
        int rank = cand.rank + 1;
        long clock = Nemesis.clock(nd, Quests.clock(s));
        if (rank <= Nemesis.MAX_RANK && nd.seated(cand.faction, rank) < Nemesis.SEATS[rank]) {
          cand.xp = Math.max(cand.xp, Nemesis.XP[rank]);
          Nemesis.promote(nd, cand, rank, clock, false);
          Nemesis.remember(cand, Mem.FAVOUR, p.getUUID(), clock, p.blockPosition().asLong());
          nd.pend |= 1 << cand.faction;
          WorldBrain.get(s).adjustEsteem(p.getUUID(), p.getPlainTextName(), cand.faction, 4, Quests.clock(s));
          nd.setDirty();
          outcome(b, r, "promoted");
          return T.k("noctis.quest.ripple.promoted", "§a%s took the seat you backed.", Nemesis.plain(cand));
        }
        outcome(b, r, "taken");
        return T.k("noctis.quest.ripple.taken", "§7The seat you backed was filled by someone else before %s could take it.", Nemesis.plain(cand));
      }
    }
    outcome(b, r, "none");
    return T.k("noctis.quest.ripple.chart", "§7The court filled the empty seat without you.");
  }

  /**
   * A witness talks. The hunters of the region hear a rumour of a feeding in public and their grudge against the player rises a little: the
   * world brain has rumours and grudges, but no Masquerade meter yet, so this is the nearest thing it offers.
   */
  static Component witnessTalks(MinecraftServer s, ServerPlayer p, Book b, Ripple r, long now) {
    var brain = WorldBrain.get(s);
    var level = p.level();
    int owner = WorldBrain.owner(level, p.blockPosition());
    int hunters = -1;
    int mask = 0;
    for (int f = 0; f < WorldBrain.F; f++) if (WorldBrain.bloc(f) == 2) {
      mask |= 1 << f;
      if (hunters < 0 || f == owner) hunters = f;
    }
    if (owner >= 0) mask |= 1 << owner;
    long game = Quests.clock(s);
    int dim = brain.dim(level.dimension().identifier());
    brain.addRumour(WorldBrain.Cause.FED_IN_PUBLIC, p.getPlainTextName(), 35, dim, p.getBlockX(), p.getBlockZ(), game, mask);
    if (hunters >= 0) brain.addGrudge(p.getUUID(), p.getPlainTextName(), hunters, 4, WorldBrain.Cause.FED_IN_PUBLIC, dim, p.getBlockX(), p.getBlockZ(), 0, game);
    outcome(b, r, "hunters_alerted");
    return T.k("noctis.quest.ripple.witness", "§cThe witness has talked. The hunters of the region have heard of you.");
  }

  /** The young remember: a rumour of what the player did, with no faction believing it yet. */
  static Component youngRemember(MinecraftServer s, ServerPlayer p, Book b, Ripple r, long now) {
    var brain = WorldBrain.get(s);
    var level = p.level();
    brain.addRumour(WorldBrain.Cause.OTHER, p.getPlainTextName(), 20, brain.dim(level.dimension().identifier()), p.getBlockX(), p.getBlockZ(), Quests.clock(s), 0);
    outcome(b, r, "rumour");
    return T.k("noctis.quest.ripple.young", "§7The young speak of what you did.");
  }

  /** Ripples of a book in the order they will fire (for the command and the Journal). */
  static java.util.List<Ripple> pending(Book b) {
    var out = new ArrayList<>(b.ripples);
    out.sort(Comparator.comparingLong(r -> r.when));
    return out;
  }
}
