package br.noctis;

import static br.noctis.Realm.BLOOD;
import static br.noctis.Realm.FOOD;
import static br.noctis.Realm.RELICS;
import static br.noctis.Realm.SILVER;
import static br.noctis.Realm.STEEL;
import static br.noctis.WorldBrain.F;

import br.noctis.Realm.Ch;
import br.noctis.WorldBrain.SState;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/**
 * The world director (docs/FACTION_AI.md 4.6 and section 14): it reads the state of the world and starts the story that the
 * state asks for, rather than a story on a timer. Plague where people starve and crowd, a festival where there is bread and
 * hope, a coup where a court is afraid and angry, a blood feast where the courts are fat, a hunt moot where the packs are
 * hungry, a muster where the Order sees the unclean at its border. An event has an omen (the players near it are told), an
 * active part and a resolution that writes back into the economy, the moods, the relations and the chronicle.
 *
 * <p>Every event has a cooldown by kind and by faction, the number alive is bounded, and a recently used kind is less likely
 * so the world does not repeat itself.
 */
final class Director {
  private Director() {}

  static final int PLAGUE = 0, FESTIVAL = 1, BLIGHT = 2, HARVEST = 3, DEFECTION = 4, ASSASSINATION = 5, HUNT = 6, COURT = 7, FEAST = 8, COUP = 9, MOOT = 10, ALPHA = 11, MUSTER = 12, INQUISITION = 13, SCHEME = 14, KINDS = 15;
  static final String[] NAME = {
    T.n("Plague"), T.n("Festival"), T.n("Blight"), T.n("Harvest"), T.n("Defection"), T.n("Assassination"), T.n("Hunt"), T.n("Court"), T.n("Blood feast"), T.n("Coup"), T.n("Hunt moot"), T.n("Alpha challenge"), T.n("Muster"), T.n("Inquisition"), T.n("Scheme")
  };
  /** What the people near hear when the omen begins. Args: the faction, the place. */
  /** The preposition each omen puts before the place (PlaceNames.in): the Portuguese template carries none of its own. */
  static final String[] OMEN_PREP = {"de", "por", "de", "de", "em", "de", "em", "art", "de", "de", "de", "de", "de", "art", "de"};

  static final String[] OMEN = {
    T.n("%s: the sick are carried out of %s."),
    T.n("%s: lanterns are strung through %s."),
    T.n("%s: the fields near %s turn black."),
    T.n("%s: the fields near %s are heavy with grain."),
    T.n("%s: soldiers at %s whisper of leaving."),
    T.n("%s: a black rider was seen leaving %s."),
    T.n("%s: hounds and horns gather at %s."),
    T.n("%s: the elders are riding to %s."),
    T.n("%s: the cellars of %s are opened for a feast."),
    T.n("%s: swords are sharpened in the halls of %s."),
    T.n("%s: howls answer one another around %s."),
    T.n("%s: the pack of %s circles its alpha."),
    T.n("%s: banners and wagons fill the yards of %s."),
    T.n("%s: bells ring over %s. The inquest has come."),
    T.n("%s: messengers hurry out of %s with sealed letters.")
  };
  /** Pacts that may start each kind: bit 0 courts, bit 1 packs, bit 2 the Order. */
  static final int[] PACTS = {7, 7, 7, 7, 7, 7, 7, 5, 1, 1, 2, 2, 4, 4, 1};
  /** Days before the same kind may start anywhere again, and before the same faction may suffer it again. */
  static final double[] COOL_KIND = {2.5, 3, 4, 4, 3, 5, 2, 6, 3, 8, 3, 6, 5, 4, 1};
  static final double[] COOL_FAC = {6, 6, 8, 8, 6, 12, 5, 12, 6, 14, 6, 10, 8, 8, 4};
  /** Directors steps (600 ticks) of the omen and of the active part. */
  static final int[] OMEN_STEPS = {4, 4, 2, 2, 3, 2, 4, 4, 4, 3, 4, 4, 5, 3, 2};
  static final int[] ACTIVE_STEPS = {40, 24, 80, 60, 3, 2, 12, 16, 16, 6, 16, 8, 30, 12, 4};
  /** Kinds where the faction is in a ritual or an assembly while it lasts. */
  static boolean ritual(int kind) {
    return kind == FEAST || kind == MOOT || kind == MUSTER || kind == ALPHA || kind == COURT;
  }

  private static final String OMEN_WORD = T.n("omen"), ACTIVE_WORD = T.n("under way");

  /** The longest the director waits between two events, and the shortest. */
  static final long GAP_MIN = 9000, GAP_MAX = 30000;

  static void step(MinecraftServer server, Realm r, WorldBrain b, long now) {
    long day = now / Realm.DAY;
    advance(server, r, b, now, day);
    if (r.events.size() >= 6 || now - r.lastEvent < GAP_MIN + r.rnd((int) (GAP_MAX - GAP_MIN))) return;
    // every (kind, faction) the world allows, weighed by what the world looks like
    int total = 0;
    int[] w = new int[KINDS * F];
    for (int f = 0; f < F; f++) {
      if (!has(b, f)) continue;
      for (int k = 0; k < KINDS; k++) {
        if ((PACTS[k] & (1 << WorldBrain.bloc(f))) == 0) continue;
        if (day < r.kindCool[k] || day < r.eventCool[k * F + f]) continue;
        int v = weight(r, b, k, f, now, day);
        // a kind the world has seen lately is less likely
        if (day - r.kindCool[k] < 3) v = v * 2 / 3;
        w[k * F + f] = v;
        total += v;
      }
    }
    if (total <= 0) return;
    int pick = r.rnd(total), idx = 0;
    while (idx < w.length - 1 && pick >= w[idx]) pick -= w[idx++];
    int kind = idx / F, f = idx % F;
    start(server, r, b, kind, f, now, day);
  }

  private static boolean has(WorldBrain b, int f) {
    for (var s : b.settlements.values()) if (s.faction == f && s.state != SState.FALLEN.ordinal()) return true;
    return false;
  }

  /** How much the world wants this story: 0 for never, then weights around 1 to 12. */
  static int weight(Realm r, WorldBrain b, int kind, int f, long now, long day) {
    var fc = r.fac[f];
    int bloc = WorldBrain.bloc(f);
    boolean war = r.warsOf(f) > 0;
    int hungry = 0, crowded = 0;
    for (var s : b.settlements.values()) {
      if (s.faction != f) continue;
      var h = r.holds.get(s.id);
      if (h != null && h.starve >= 2) hungry++;
      if (s.tier >= 3) crowded++;
    }
    return switch (kind) {
      case PLAGUE -> crowded == 0 ? 0 : 1 + hungry * 5 + (fc.famine >= 4 ? 3 : 0);
      case FESTIVAL -> war || fc.need != 0 || fc.hope < 50 ? 0 : 3 + (fc.surplus != 0 ? 3 : 0);
      case BLIGHT -> now / Realm.DAY < r.harvestUntil[bloc] ? 0 : 2;
      case HARVEST -> now / Realm.DAY < r.harvestUntil[bloc] ? 0 : 2 + ((fc.need & 1) != 0 ? 3 : 0);
      case DEFECTION -> fc.fear >= 50 || r.holds.values().stream().anyMatch(h -> h.unrest >= 70) ? 4 : 0;
      case ASSASSINATION -> worstGrief(r, f) >= 30 ? 2 + worstGrief(r, f) / 20 : 0;
      case HUNT -> 3 + (fc.need & 1) * 3;
      case COURT -> bloc == 2 || r.wars.isEmpty() ? 1 : 3;
      case FEAST -> (fc.surplus & 2) != 0 && !war ? 8 : (fc.need & 2) == 0 && !war ? 2 : 0;
      case COUP -> fc.anger >= 45 && fc.fear >= 30 ? 6 : 0;
      case MOOT -> ((now / Realm.DAY) % 8 == 0 ? 4 : 1) + ((fc.need & 1) != 0 ? 6 : 0);
      case ALPHA -> fc.anger >= 30 || fc.hope >= 70 ? 4 : 1;
      case MUSTER -> unclean(r, b, f) >= 0 && !war ? 8 : 0;
      case INQUISITION -> hungry > 0 || fc.need != 0 ? 5 : crowded > 0 ? 2 : 0;
      case SCHEME -> fc.anger >= 30 ? 4 : 1;
      default -> 0;
    };
  }

  static int worstGrief(Realm r, int f) {
    int g = 0;
    for (int c = 0; c < F; c++) if (c != f) g = Math.max(g, r.fac[c].grief[f]);
    return g;
  }

  /** The faction of the unclean (another pact) with the lowest relation within reach of a hunter faction, or -1. */
  static int unclean(Realm r, WorldBrain b, int f) {
    int best = -1, worst = -39;
    for (int c = 0; c < F; c++)
      if (WorldBrain.bloc(c) != 2 && b.relation(f, c) < worst && Diplomacy.gap(b, f, c) <= Diplomacy.REACH) {
        worst = b.relation(f, c);
        best = c;
      }
    return best;
  }

  /** The settlement of a faction an event will take place at: a random one, the bigger the likelier, or a hungry one for a plague. */
  private static WorldBrain.Settlement place(Realm r, WorldBrain b, int f, boolean hungry) {
    var list = new ArrayList<WorldBrain.Settlement>();
    int total = 0;
    for (var s : b.settlements.values()) {
      if (s.faction != f || s.state == SState.FALLEN.ordinal()) continue;
      list.add(s);
      var h = r.holds.get(s.id);
      total += s.tier + (hungry && h != null ? h.starve * 2 : 0);
    }
    if (list.isEmpty()) return null;
    int pick = r.rnd(Math.max(1, total));
    for (var s : list) {
      var h = r.holds.get(s.id);
      pick -= s.tier + (hungry && h != null ? h.starve * 2 : 0);
      if (pick < 0) return s;
    }
    return list.get(0);
  }

  static Realm.Event start(MinecraftServer server, Realm r, WorldBrain b, int kind, int f, long now, long day) {
    if (r.events.size() >= Realm.MAX_EVENTS) return null;
    var s = place(r, b, f, kind == PLAGUE);
    if (s == null) return null;
    r.started[kind]++;
    var e = new Realm.Event();
    e.kind = kind;
    e.a = f;
    e.b = -1;
    e.place = s.id;
    e.start = now;
    e.end = now + (long) (OMEN_STEPS[kind] + ACTIVE_STEPS[kind]) * Realm.DIRECTOR;
    switch (kind) {
      case ASSASSINATION -> {
        int c = -1, worst = 0;
        for (int x = 0; x < F; x++) if (x != f && r.fac[x].grief[f] > worst) {
          worst = r.fac[x].grief[f];
          c = x;
        }
        e.b = c;
      }
      case DEFECTION -> {
        int c = -1, best = 99;
        for (int x = 0; x < F; x++) if (x != f && Diplomacy.gap(b, f, x) < Diplomacy.REACH && b.relation(f, x) < best && x != f) {
          best = b.relation(f, x);
          c = x;
        }
        e.b = c;
        if (c < 0) return null;
      }
      case MUSTER -> {
        e.b = unclean(r, b, f);
        if (e.b < 0) return null;
      }
      case SCHEME -> {
        e.b = -1;
      }
      default -> {}
    }
    r.events.add(e);
    r.lastEvent = now;
    r.kindCool[kind] = day + Math.round(COOL_KIND[kind]);
    r.eventCool[kind * F + f] = day + Math.round(COOL_FAC[kind]);
    r.count(Realm.Stat.EVENTS);
    announce(server, r, b, e, s, now);
    r.setDirty();
    return e;
  }

  private static final java.util.Map<java.util.UUID, Long> SHOWN = new java.util.HashMap<>();

  /** The omen: players within a long walk of the place hear of it once. */
  private static void announce(MinecraftServer server, Realm r, WorldBrain b, Realm.Event e, WorldBrain.Settlement s, long now) {
    if (server == null) return;
    var level = Raids.levelOf(server, b, s.dim);
    if (level == null) return;
    for (ServerPlayer p : level.players()) {
      double dx = p.getX() - s.x, dz = p.getZ() - s.z;
      if (dx * dx + dz * dz > 600.0 * 600.0 || p.isSpectator()) continue;
      var last = SHOWN.get(p.getUUID());
      if (last != null && now - last < 1800) continue;
      SHOWN.put(p.getUUID(), now);
      p.sendOverlayMessage(T.tr(OMEN[e.kind], Denizens.FACTIONS[e.a].title(), PlaceNames.in(OMEN_PREP[e.kind], s.id, s.site)));
    }
    if (SHOWN.size() > 64) SHOWN.clear();
  }

  // ------------------------------------------------------------------ lifecycle

  private static void advance(MinecraftServer server, Realm r, WorldBrain b, long now, long day) {
    for (int i = r.events.size() - 1; i >= 0; i--) {
      var e = r.events.get(i);
      var s = b.settlements.get(e.place);
      if (s == null) {
        r.events.remove(i);
        continue;
      }
      long omenEnd = e.start + (long) OMEN_STEPS[e.kind] * Realm.DIRECTOR;
      if (e.phase == 0 && now >= omenEnd) {
        e.phase = 1;
        begin(r, b, e, s, now);
      }
      if (e.phase == 1) tick(r, b, e, s, now);
      if (now >= e.end) {
        r.events.remove(i);
        resolve(server, r, b, e, s, now, day);
      }
    }
  }

  /** The event turns from omen to deed: what happens at once. */
  private static void begin(Realm r, WorldBrain b, Realm.Event e, WorldBrain.Settlement s, long now) {
    var fs = b.factions[e.a];
    var h = r.hold(s);
    switch (e.kind) {
      case PLAGUE -> {
        if (h != null) h.sick = 2 * 20;
        r.write(now, Ch.PLAGUE, e.a, -1, s, 0);
        r.count(Realm.Stat.PLAGUES);
      }
      case FESTIVAL -> {
        Economy.spend(b, e.a, FOOD, 8 * s.tier);
        Economy.spend(b, e.a, SILVER, 4 * s.tier);
        r.write(now, Ch.FESTIVAL, e.a, -1, s, 0);
      }
      default -> {}
    }
  }

  /** One director step of an active event. */
  private static void tick(Realm r, WorldBrain b, Realm.Event e, WorldBrain.Settlement s, long now) {
    var h = r.holds.get(s.id);
    switch (e.kind) {
      case PLAGUE -> {
        if (h != null) {
          h.sick = Math.max(h.sick, 2);
          h.morale = Math.max(0, h.morale - (r.rnd(4) == 0 ? 1 : 0));
          if (r.rnd(10) == 0 && s.garrison > 3) s.garrison--;
        }
      }
      case BLIGHT, HARVEST -> {}
      default -> {}
    }
  }

  /** The event ends: what it changed stays. */
  private static void resolve(MinecraftServer server, Realm r, WorldBrain b, Realm.Event e, WorldBrain.Settlement s, long now, long day) {
    var fc = r.fac[e.a];
    var fs = b.factions[e.a];
    int bloc = WorldBrain.bloc(e.a);
    var h = r.hold(s);
    switch (e.kind) {
      case PLAGUE -> {
        if (h != null) h.sick = 0;
        r.write(now, Ch.PLAGUE_END, e.a, -1, s, 0);
      }
      case FESTIVAL -> {
        fc.hope = Math.min(95, fc.hope + 12);
        if (h != null) {
          h.morale = Math.min(100, h.morale + 20);
          h.unrest = Math.max(0, h.unrest - 25);
        }
        // the guests: the friendliest neighbour comes and likes the host the more
        int guest = -1, best = -99;
        for (int c = 0; c < F; c++) if (c != e.a && Diplomacy.gap(b, e.a, c) <= Diplomacy.REACH && b.relation(e.a, c) > best && b.relation(e.a, c) > -25) {
          best = b.relation(e.a, c);
          guest = c;
        }
        if (guest >= 0) b.setBias(e.a, guest, b.biasOf(e.a, guest) + 2);
      }
      case BLIGHT -> {
        r.harvest[bloc] = 55;
        r.harvestUntil[bloc] = (int) (day + 6);
        r.write(now, Ch.BLIGHT, e.a, -1, s, 0);
      }
      case HARVEST -> {
        r.harvest[bloc] = 140;
        r.harvestUntil[bloc] = (int) (day + 5);
        r.write(now, Ch.HARVEST, e.a, -1, s, 0);
      }
      case DEFECTION -> {
        int men = Math.min(Math.max(0, s.garrison - 4), 3 + r.rnd(5));
        var to = Diplomacy.capital(b, e.b);
        if (men > 0 && to != null) {
          s.garrison -= men;
          to.garrison = Math.min(100, to.garrison + men);
          r.write(now, Ch.DEFECTION, e.a, e.b, s, men);
          Diplomacy.sour(r, b, e.a, e.b, 6, 2, now);
          fc.fear = Math.min(100, fc.fear + 5);
        }
      }
      case ASSASSINATION -> {
        if (e.b >= 0) {
          r.write(now, Ch.ASSASSINATION, e.a, e.b, s, 0);
          fc.fear = Math.min(100, fc.fear + 12);
          fc.anger = Math.min(100, fc.anger + 20);
          fc.grief[e.b] = Math.min(100, fc.grief[e.b] + 30);
          Diplomacy.sour(r, b, e.a, e.b, 10, 3, now);
          Gossip.start(r, Realm.W_LEADER, e.a, -1, 95, e.a, now);
          if (r.rnd(3) == 0) Gossip.start(r, Realm.W_RAIDED, e.a, e.b, 30, e.b, now); // others blame whoever they like
        } else r.write(now, Ch.LEADER, e.a, -1, s, 0);
        var cap = Diplomacy.capital(b, e.a);
        if (cap != null) cap.garrison = Math.max(3, cap.garrison - 5);
      }
      case HUNT -> {
        Economy.add(fs, RELICS, 1 + r.rnd(2));
        Economy.add(fs, FOOD, 10 + 4 * s.tier);
        if (bloc == 0) Economy.add(fs, BLOOD, 6 * s.tier);
        fc.hope = Math.min(95, fc.hope + 4);
        r.write(now, Ch.HUNT, e.a, -1, s, 0);
      }
      case COURT -> {
        // the elders summon the houses of their blood to talk; the Order's chapter does the same
        for (int c = 0; c < F; c++) {
          if (c == e.a || WorldBrain.bloc(c) != bloc || Diplomacy.gap(b, e.a, c) > Diplomacy.REACH) continue;
          b.setBias(e.a, c, b.biasOf(e.a, c) + 2);
          fc.grief[c] = Math.max(0, fc.grief[c] - 6);
          r.fac[c].grief[e.a] = Math.max(0, r.fac[c].grief[e.a] - 6);
        }
        r.write(now, Ch.COURT, e.a, -1, s, 0);
      }
      case FEAST -> {
        int blood = Economy.spend(b, e.a, BLOOD, 30 * s.tier);
        fc.hope = Math.min(95, fc.hope + 10);
        r.write(now, Ch.FEAST, e.a, -1, s, 0);
        // the guest list: a court at peace with the host
        int guest = -1;
        for (int c = 0; c < F; c++) if (c != e.a && WorldBrain.bloc(c) == 0 && Diplomacy.gap(b, e.a, c) <= Diplomacy.REACH && b.relation(e.a, c) > -30) guest = c;
        if (guest >= 0) b.setBias(e.a, guest, b.biasOf(e.a, guest) + 3);
        // a feast is loud: the Order may hear of it
        if (blood > 0 && r.chance(10)) {
          for (int c = 0; c < F; c++) if (WorldBrain.bloc(c) == 2 && Diplomacy.gap(b, c, e.a) <= Diplomacy.REACH) {
            r.fac[c].grief[e.a] = Math.min(100, r.fac[c].grief[e.a] + 10);
            r.fac[c].anger = Math.min(100, r.fac[c].anger + 5);
            r.write(now, Ch.MASQUERADE, c, e.a, s, 0);
            break;
          }
        }
      }
      case COUP -> {
        r.write(now, Ch.COUP, e.a, -1, s, 0);
        r.write(now, Ch.LEADER, e.a, -1, s, 0);
        fc.anger = Math.max(0, fc.anger - 25);
        fc.fear = Math.max(0, fc.fear - 10);
        fc.hope = Math.clamp(fc.hope + 5 - r.rnd(20), 5, 95);
        // the new ruler breaks one treaty and makes one grudge cold or hot
        for (var t : r.treaties) if (t.has(e.a) && t.kind != Realm.TRIBUTE && r.rnd(2) == 0) {
          r.treaties.remove(t);
          Diplomacy.sour(r, b, t.a, t.b, 10, 4, now);
          break;
        }
        for (int c = 0; c < F; c++) if (c != e.a && r.rnd(3) == 0) fc.grief[c] = Math.max(0, fc.grief[c] + r.rnd(21) - 12);
      }
      case MOOT -> {
        Economy.add(fs, FOOD, 22 + 8 * s.tier);
        fc.hope = Math.min(95, fc.hope + 6);
        fc.anger = Math.max(0, fc.anger - 8);
        r.write(now, Ch.MOOT, e.a, -1, s, 0);
      }
      case ALPHA -> {
        if (r.rnd(2) == 0) {
          r.write(now, Ch.ALPHA_WON, e.a, -1, s, 0);
          s.garrison = Math.min(100, s.garrison + 3);
          fc.hope = Math.min(95, fc.hope + 6);
        } else {
          r.write(now, Ch.ALPHA_FELL, e.a, -1, s, 0);
          fc.anger = Math.max(0, fc.anger - 15);
          // a part of the old alpha's followers go to the neighbouring pack
          int c = -1;
          for (int x = 0; x < F; x++) if (x != e.a && WorldBrain.bloc(x) == 1 && Diplomacy.gap(b, e.a, x) <= Diplomacy.REACH) c = x;
          var to = c < 0 ? null : Diplomacy.capital(b, c);
          int men = Math.min(Math.max(0, s.garrison - 4), 3);
          if (to != null && men > 0) {
            s.garrison -= men;
            to.garrison = Math.min(100, to.garrison + men);
          }
          fc.grief[Math.max(c, 0)] = Math.min(100, fc.grief[Math.max(c, 0)] + 8);
        }
      }
      case MUSTER -> {
        Economy.spend(b, e.a, STEEL, 12 + 4 * s.tier);
        Economy.spend(b, e.a, SILVER, 8);
        r.write(now, Ch.MUSTER, e.a, -1, s, 0);
        if (e.b >= 0) {
          fc.grief[e.b] = Math.min(100, fc.grief[e.b] + 20);
          fc.anger = Math.min(100, fc.anger + 15);
          Gossip.start(r, Realm.W_WAR, e.a, e.b, 80, e.a, now);
        }
      }
      case INQUISITION -> {
        if (h != null) {
          h.unrest = 0;
          h.morale = Math.min(100, h.morale + 6);
          h.sick = 0;
        }
        Economy.add(fs, RELICS, 1 + s.tier / 2);
        if (s.garrison > 6) s.garrison -= 1;
        r.write(now, Ch.INQUISITION, e.a, -1, s, 0);
      }
      case SCHEME -> {
        // a quiet winter of letters: somebody's secrets are sold
        int target = -1;
        for (int c = 0; c < F; c++) if (c != e.a && fc.grief[c] > 0 && (target < 0 || fc.grief[c] > fc.grief[target])) target = c;
        if (target >= 0 && Diplomacy.gap(b, e.a, target) <= Diplomacy.REACH) {
          fc.intel[target] = Math.max(fc.intel[target], 70);
          Gossip.start(r, Realm.W_WEAK, target, -1, 20 + r.rnd(30), e.a, now);
        }
      }
      default -> {}
    }
    r.setDirty();
  }

  /** What a world event is, for the readout. */
  static Component describe(Realm.Event e, WorldBrain b) {
    var s = b.settlements.get(e.place);
    return T.tr("%s: %s at %s (%s)", Denizens.FACTIONS[e.a].title(), T.tr(NAME[e.kind]), s == null ? PlaceNames.inWilds("em") : PlaceNames.in("em", s.id, s.site), T.tr(e.phase == 0 ? OMEN_WORD : ACTIVE_WORD));
  }

  static List<Realm.Event> near(Realm r, WorldBrain b, int dim, int x, int z, int range) {
    var out = new ArrayList<Realm.Event>();
    for (var e : r.events) {
      var s = b.settlements.get(e.place);
      if (s != null && s.dim == dim && Math.hypot(s.x - x, s.z - z) <= range) out.add(e);
    }
    return out;
  }
}
