package br.noctis;

import static br.noctis.WorldBrain.F;

import br.noctis.Realm.Whisper;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;

/**
 * Rumours between the factions (docs/FACTION_AI.md 4.4 and 4.11): a claim about the world that is said, carried from court to
 * court, believed or not, and acted on either way. A claim has a truth (how much of it was so when it started); a spy tells
 * the truth, a court that wants a rival in trouble tells a lie, and a faction that believes a lie can be moved to war by it.
 * The player hears what a faction has heard, with a word on how sure the teller sounds.
 */
final class Gossip {
  private Gossip() {}

  /** A whisper lives eight days; one that has been told this many times is common knowledge. */
  static final long LIFE = 8 * Realm.DAY;
  static final int MAX_HOPS = 6;

  /** Puts a claim into the world, heard first by the faction that started it. A repeat of a live claim only refreshes it. */
  static void start(Realm r, int kind, int a, int b, int truth, int origin, long now) {
    for (var w : r.whispers) if (w.kind() == kind && w.a() == a && w.b() == b && now - w.time() < 3 * Realm.DAY) return;
    if (r.whispers.size() >= Realm.MAX_WHISPERS) r.whispers.removeFirst();
    r.whispers.addLast(new Whisper(kind, a, b, truth, 1 << origin, origin, now, 0));
    r.setDirty();
  }

  /** Every 400 ticks: whispers age, travel and are believed. */
  static void step(MinecraftServer server, Realm r, WorldBrain b, long now) {
    // a court with a grievance tells a lie about its rival
    for (int f = 0; f < F; f++) {
      if (WorldBrain.bloc(f) != 0 || r.fac[f].anger < 35 || !r.chance(1.6)) continue;
      int rival = -1, worst = 0;
      for (int c = 0; c < F; c++) if (c != f && r.fac[f].grief[c] > worst && Diplomacy.gap(b, f, c) <= Diplomacy.REACH) {
        worst = r.fac[f].grief[c];
        rival = c;
      }
      if (rival < 0) continue;
      int victim = r.rnd(F);
      if (victim == f || victim == rival) continue;
      if (r.rnd(2) == 0) start(r, Realm.W_RAIDED, victim, rival, 10 + r.rnd(20), f, now);
      else start(r, Realm.W_WAR, rival, victim, 10 + r.rnd(20), f, now);
    }
    int n = r.whispers.size();
    for (int i = 0; i < n; i++) {
      var w = r.whispers.pollFirst();
      if (w == null) break;
      if (now - w.time() > LIFE || w.hops() >= MAX_HOPS) continue;
      // who hears it next: a faction near one that has it, that does not yet
      int heard = w.heard(), next = -1;
      for (int tries = 0; tries < 4 && next < 0; tries++) {
        int c = r.rnd(F);
        if ((heard & (1 << c)) != 0) continue;
        for (int h = 0; h < F; h++) if ((heard & (1 << h)) != 0 && (Diplomacy.gap(b, h, c) <= Diplomacy.REACH * 3 / 2) && b.relation(h, c) > -60) {
          next = c;
          break;
        }
      }
      if (next >= 0 && r.chance(40)) {
        heard |= 1 << next;
        believe(r, b, w, next, now);
        w = new Whisper(w.kind(), w.a(), w.b(), w.truth(), heard, w.origin(), w.time(), w.hops() + 1);
      }
      r.whispers.addLast(w);
    }
  }

  /** A faction hears a claim. It believes by how true the claim is and how trusting the faction is; belief moves its mood. */
  private static void believe(Realm r, WorldBrain b, Whisper w, int hearer, long now) {
    // the Order believes crimes, the courts trust nothing they did not plan, the packs believe what is howled
    int trust = 20 + w.truth() * 6 / 10 + switch (WorldBrain.bloc(hearer)) {
      case 0 -> -12;
      case 1 -> 4;
      default -> 8;
    };
    if (r.rnd(100) >= trust) return;
    boolean lie = w.truth() < 40;
    var fh = r.fac[hearer];
    switch (w.kind()) {
      case Realm.W_WAR -> {
        if (hearer == w.b()) {
          fh.fear = Math.min(100, fh.fear + 8);
          fh.anger = Math.min(100, fh.anger + 4);
          fh.grief[w.a()] = Math.min(100, fh.grief[w.a()] + 6);
          Diplomacy.sour(r, b, hearer, w.a(), 2, 0, now);
          if (lie) r.count(Realm.Stat.RUMOURS_FALSE);
        }
      }
      case Realm.W_STARVING, Realm.W_WEAK, Realm.W_LEADER -> {
        fh.intel[w.a()] = Math.max(fh.intel[w.a()], 60 + w.truth() / 4);
        if (b.relation(hearer, w.a()) >= 25) fh.fear = Math.min(100, fh.fear + 2);
      }
      case Realm.W_RAIDED -> {
        // somebody said that b raided a: a's friends, and a itself, sour on b
        if (hearer != w.b()) {
          fh.grief[w.b()] = Math.min(100, fh.grief[w.b()] + (hearer == w.a() ? 12 : 4));
          Diplomacy.sour(r, b, hearer, w.b(), hearer == w.a() ? 6 : 1, hearer == w.a() ? 2 : 0, now);
          if (lie) {
            r.count(Realm.Stat.RUMOURS_FALSE);
            if (hearer == w.a() && fh.grief[w.b()] >= 50) r.write(now, Realm.Ch.RUMOUR_WAR, hearer, w.b(), -1, 0, 0, 0, "");
          }
        }
      }
      case Realm.W_PEACE -> b.setBias(w.a(), w.b(), b.biasOf(w.a(), w.b()) + 1);
      default -> {}
    }
  }

  /**
   * The settlement a tale is about, so that a rumour names a place and not only a faction: one that the faction {@code a} holds, picked
   * by what the tale says (the hungriest for starving, the weakest garrison for weak, the seat for a lost leader or for peace), and by
   * the tale itself for the others, so it is the same place each time it is told. Null without a brain or a settlement.
   */
  static WorldBrain.Settlement siteOf(WorldBrain b, Whisper w) {
    if (b == null) return null;
    var list = b.settlementsOf(w.a());
    if (list.isEmpty()) return null;
    WorldBrain.Settlement best = null;
    switch (w.kind()) {
      case Realm.W_STARVING -> {
        for (var s : list) if (best == null || s.supplies < best.supplies) best = s;
      }
      case Realm.W_WEAK -> {
        for (var s : list) if (best == null || s.garrison < best.garrison) best = s;
      }
      case Realm.W_LEADER, Realm.W_PEACE -> {
        for (var s : list) if (best == null || s.tier > best.tier) best = s;
      }
      default -> best = list.get((int) Math.floorMod(w.time() * 31 + w.kind() * 7L + w.b(), (long) list.size()));
    }
    return best;
  }

  /** What a faction's people say if you ask: the most recent whisper the faction has heard, with the teller's confidence. Null when it has heard nothing. */
  static Component talk(Realm r, int faction, long now) {
    return talk(r, null, faction, now);
  }

  /** The same, naming a place of the faction the tale is about when the world brain is given. */
  static Component talk(Realm r, WorldBrain b, int faction, long now) {
    Whisper pick = null;
    for (var it = r.whispers.descendingIterator(); it.hasNext(); ) {
      var w = it.next();
      if ((w.heard() & (1 << faction)) == 0 || now - w.time() > LIFE) continue;
      if (w.a() == faction && w.kind() != Realm.W_WAR) continue; // nobody tells a faction its own news
      pick = w;
      break;
    }
    if (pick == null) return null;
    var line = Realm.line(pick, b);
    // the teller does not know the truth, only how far the tale has come
    return pick.hops() <= 1 ? T.tr("§7“%s”", line) : pick.hops() <= 3 ? T.tr("§7“They whisper that %s”", line) : T.tr("§7“I would not swear to it, but people say: %s”", line);
  }
}
