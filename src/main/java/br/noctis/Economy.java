package br.noctis;

import static br.noctis.Realm.BLOOD;
import static br.noctis.Realm.FOOD;
import static br.noctis.Realm.G;
import static br.noctis.Realm.RELICS;
import static br.noctis.Realm.SILVER;
import static br.noctis.Realm.STEEL;
import static br.noctis.WorldBrain.F;

import br.noctis.WorldBrain.SState;
import java.util.ArrayList;

/**
 * Production, consumption and supply (docs/FACTION_AI.md 4.2 and section 14). Every settlement makes goods by what it is
 * (a market, a farm, a fort, a shrine, a forge, a camp or a post) and by whose it is (the courts make blood, the packs hunt
 * food, the Order forges steel), and eats and pays by the same rule. What a settlement makes beyond its needs is taxed into
 * the faction's treasury ({@link WorldBrain.FactionState}); what it lacks is carried from the capital in a caravan that the
 * roads can swallow ({@link Parties}). A faction that lacks a good changes: it raises tolls, sends foragers, and in the end
 * goes to war for it ({@link Diplomacy}).
 *
 * <p>One step is one twentieth of a day (1200 ticks). The numbers are per tier and per day; the simulation
 * ({@code tools/brain_sim.py}) is what they were tuned against.
 */
final class Economy {
  private Economy() {}

  // site kinds
  static final int MARKET = 0, FARM = 1, FORT = 2, SHRINE = 3, FORGE = 4, CAMP = 5, POST = 6;
  static final String[] KIND_NAME = {T.n("market"), T.n("farm"), T.n("fortress"), T.n("shrine"), T.n("forge"), T.n("camp"), T.n("outpost")};

  /** Goods made per tier per day by a settlement of this kind, before the faction's own bent. Order: food, blood, steel, silver, relics. */
  static final float[][] PROD = {
    {2.0f, 3.0f, 0.8f, 3.5f, 0.05f}, // market
    {5.5f, 1.5f, 0.3f, 1.0f, 0.00f}, // farm
    {2.0f, 2.0f, 2.0f, 0.5f, 0.00f}, // fortress
    {2.0f, 3.5f, 0.0f, 1.0f, 0.40f}, // shrine
    {1.2f, 1.5f, 3.2f, 1.5f, 0.00f}, // forge
    {3.5f, 2.0f, 0.5f, 0.5f, 0.10f}, // camp
    {1.5f, 1.5f, 0.6f, 0.8f, 0.05f} // outpost
  };
  /** The bent of each bloc: courts make blood, packs hunt, the Order forges. */
  static final float[][] BENT = {
    {0.95f, 1.9f, 0.9f, 1.0f, 1.1f},
    {1.30f, 0.0f, 1.30f, 0.9f, 1.2f},
    {1.00f, 0.0f, 1.35f, 1.25f, 1.3f}
  };
  /** What a settlement eats and pays per tier per day. Only the courts drink blood. */
  static final float[][] CONS = {
    {2.2f, 4.5f, 0.7f, 1.2f, 0.04f},
    {3.0f, 0.0f, 0.8f, 0.8f, 0.05f},
    {2.4f, 0.0f, 1.3f, 1.5f, 0.06f}
  };
  /** A faction's own way with the land, on the food its settlements raise: the Cinder Pact keeps to the ashfields of Gehena, where little grows, so it keeps more of its settlements to farming and ghoul-herds (a fifth more food than the other courts) and is still the one that goes hungry first. */
  static final float[] FOOD_BENT = {1f, 1f, 1f, 1f, 1f, 1.22f, 1f, 1f, 1f};
  /** The part of what a settlement eats that its own people raise, hunt, brew or mint whatever it is for (the rest comes from what it is built to make, and from the road). */
  static final float SUBSISTENCE = 0.45f;
  /** The share of everything a settlement makes that goes up to the faction's treasury. */
  static final float TITHE = 0.18f;
  /** The share of a day one economy step stands for. */
  static final float DT = 1f / 20;
  /** A settlement keeps this many days of what it eats; it asks for relief under LOW days. */
  static final float KEEP = 4, LOW = 1.5f, FILL = 6;
  /** Output of a settlement by state: thriving, strained, starving, besieged, burning, fallen, occupied. */
  static final float[] STATE_OUT = {1f, 0.85f, 0.55f, 0.4f, 0.15f, 0f, 0.6f};

  static int kindOf(String site) {
    String s = site;
    if (s.contains("forge")) return FORGE;
    if (s.contains("caravan") || s.contains("hideout") || s.contains("watchtower") || s.contains("longship")) return POST;
    if (s.contains("castle") || s.contains("bastion") || s.contains("fortress") || s.contains("keep") || s.contains("hold") || s.contains("warcamp") || s.contains("gate") || s.contains("stand") || s.contains("palace")) return FORT;
    if (s.contains("chapel") || s.contains("cathedral") || s.contains("shrine") || s.contains("belfry") || s.contains("monastery") || s.contains("hospice") || s.contains("necropolis") || s.contains("observatory") || s.contains("pyre") || s.contains("circle")) return SHRINE;
    if (s.contains("lodge") || s.contains("longhouse") || s.contains("camp") || s.contains("den") || s.contains("grove") || s.contains("moot") || s.contains("warren")) return CAMP;
    if (s.contains("village") || s.contains("steading") || s.contains("manor")) return FARM;
    return MARKET;
  }

  /** The stock a settlement starts with: four days of what it needs. */
  static void fill(Realm.Hold h, WorldBrain.Settlement s) {
    int bloc = WorldBrain.bloc(s.faction);
    for (int g = 0; g < G; g++) h.stock[g] = CONS[bloc][g] * s.tier * KEEP;
    h.morale = 70;
  }

  // ------------------------------------------------------------------ the treasury

  static int get(WorldBrain.FactionState fs, int g) {
    return switch (g) {
      case FOOD -> fs.food;
      case BLOOD -> fs.blood;
      case STEEL -> fs.steel;
      case SILVER -> fs.silver;
      default -> fs.relics;
    };
  }

  static void set(WorldBrain.FactionState fs, int g, int v) {
    v = Math.clamp(v, 0, 1_000_000);
    switch (g) {
      case FOOD -> fs.food = v;
      case BLOOD -> fs.blood = v;
      case STEEL -> fs.steel = v;
      case SILVER -> fs.silver = v;
      default -> fs.relics = v;
    }
  }

  static void add(WorldBrain.FactionState fs, int g, int d) {
    set(fs, g, get(fs, g) + d);
  }

  /** Ten days of what the faction's settlements eat of one good: the level its treasury aims at. */
  static float reserve(WorldBrain b, int f, int g) {
    int bloc = WorldBrain.bloc(f);
    float tiers = 0;
    for (var s : b.settlements.values()) if (s.faction == f && s.state != SState.FALLEN.ordinal()) tiers += s.tier;
    return Math.max(8f, 10 * CONS[bloc][g] * tiers);
  }

  static float fbent(int f, int g) {
    return g == FOOD ? FOOD_BENT[f] : 1f;
  }

  /** What a faction's settlements make of a good against what they eat, at full output and an average harvest. */
  static float balance(WorldBrain b, int f, int g) {
    int bloc = WorldBrain.bloc(f);
    float made = 0, ate = 0;
    for (var s : b.settlements.values()) {
      if (s.faction != f) continue;
      made += (PROD[kindOf(s.site)][g] * BENT[bloc][g] * fbent(f, g) * (1 - SUBSISTENCE) + CONS[bloc][g] * SUBSISTENCE) * s.tier;
      ate += CONS[bloc][g] * s.tier;
    }
    return ate <= 0 ? 0 : made / ate;
  }

  /** Percent the faction asks above the plain price of every good it sells to a stranger: what it lacks, the tolls, a war. */
  static int priceShift(Realm r, int f) {
    var fc = r.fac[f];
    int pct = 0;
    for (int g = 0; g < G; g++) if ((fc.need & (1 << g)) != 0) pct += g == FOOD || g == BLOOD ? 9 : 6;
    pct += fc.toll / 2;
    if (r.warsOf(f) > 0) pct += 6;
    int surplus = Integer.bitCount(fc.surplus);
    if (surplus >= 2 && fc.need == 0) pct -= 8;
    return Math.clamp(pct, -10, 35);
  }

  // ------------------------------------------------------------------ the step

  /** One twentieth of a day: every settlement makes and eats, the surplus is taxed, the lack is asked for, the faction takes stock. */
  static void step(Realm r, WorldBrain b, long now) {
    float[] taxIn = new float[G];
    if (!r.treasured) {
      // the first reserve: a world starts with seven tenths of what its factions would keep
      r.treasured = true;
      for (int f = 0; f < F; f++)
        for (int g = 0; g < G; g++) set(b.factions[f], g, Math.max(get(b.factions[f], g), Math.round(0.7f * reserve(b, f, g))));
    }
    for (int f = 0; f < F; f++) {
      var fs = b.factions[f];
      int bloc = WorldBrain.bloc(f);
      var fc = r.fac[f];
      // the labour of the faction follows its stores: it works harder for what it lacks and idles on what it has
      float[] lab = new float[G];
      for (int g = 0; g < G; g++) {
        float res = reserve(b, f, g);
        lab[g] = Math.clamp(1f + (res - get(fs, g)) / res * 1.2f, 0.6f, 1.9f);
      }
      java.util.Arrays.fill(taxIn, 0);
      int depot = -1;
      WorldBrain.Settlement capital = null;
      ArrayList<WorldBrain.Settlement> mine = null;
      for (var s : b.settlements.values()) {
        if (s.faction != f) continue;
        if (capital == null || s.tier > capital.tier) capital = s;
        if (mine == null) mine = new ArrayList<>();
        mine.add(s);
      }
      if (mine == null) {
        fc.need = fc.surplus = 0;
        continue;
      }
      double harvestK = harvest(r, bloc, now);
      for (var s : mine) {
        var h = r.hold(s);
        if (h == null) continue;
        boolean fallen = s.state == SState.FALLEN.ordinal();
        float out = STATE_OUT[Math.clamp(s.state, 0, 6)] * (1f - 0.18f * h.damage) * (1f - h.losses / 100f) * (h.sick > 0 ? 0.6f : 1f);
        int kind = kindOf(s.site);
        int newShort = 0;
        for (int g = 0; g < G; g++) {
          float prod = fallen ? 0 : (PROD[kind][g] * BENT[bloc][g] * fbent(f, g) * (1 - SUBSISTENCE) + CONS[bloc][g] * SUBSISTENCE) * s.tier * out * lab[g];
          if (g == FOOD) prod *= harvestK;
          float cons = fallen ? 0 : CONS[bloc][g] * s.tier * (s.state == SState.BESIEGED.ordinal() ? 1.15f : 1f);
          // hungry people forage: a third more food from the land before the stores are touched
          if (g == FOOD && h.stock[g] < cons * LOW && !fallen) prod += cons * 0.3f;
          h.stock[g] = Math.max(0, h.stock[g] + (prod - cons) * DT);
          h.flow[g] = prod - cons;
          float day = cons <= 0 ? 99 : h.stock[g] / cons;
          // short under half a day of it; once short, short until a whole day is back
          if (cons > 0 && (day < 0.5f || ((h.shortage & (1 << g)) != 0 && day < 1f))) newShort |= 1 << g;
          // the tax: a tithe of what is made, and what a settlement holds beyond its keeping, goes to the treasury
          float keep = cons * KEEP;
          if (!fallen && h.stock[g] > cons * 2) {
            float give = Math.min(h.stock[g] - cons * 2, prod * TITHE * DT) + Math.max(0, h.stock[g] - keep) * 0.5f;
            give = Math.min(give, h.stock[g]);
            h.stock[g] -= give;
            float share = h.occupier >= 0 && s.state == SState.OCCUPIED.ordinal() ? 0.5f : 1f;
            taxIn[g] += give * share;
          }
        }
        int was = h.shortage;
        h.shortage = newShort;
        r.setDirty();
        // the people
        if ((newShort & 1) != 0) h.starve++;
        else h.starve = Math.max(0, h.starve - 1);
        if (h.starve >= 3) {
          h.morale = Math.max(0, h.morale - 3);
          h.unrest = Math.min(100, h.unrest + 4);
          if (s.garrison > 4 && r.rnd(2) == 0) s.garrison--;
        } else {
          h.morale = Math.clamp(h.morale + (newShort == 0 ? 2 : -1), 0, 100);
          h.unrest = Math.max(0, h.unrest - 2);
        }
        if (h.sick > 0) h.sick--;
        if (h.losses > 0 && r.rnd(6) == 0) h.losses--;
        if (h.damage > 0 && r.rnd(8) == 0 && get(fs, STEEL) > 20) {
          h.damage--;
          add(fs, STEEL, -4);
        }
        // days of food in the stores set how supplied the settlement is: the brain's power reads it
        float foodCons = Math.max(0.01f, CONS[bloc][FOOD] * s.tier);
        s.supplies = (int) Math.clamp(h.stock[FOOD] / foodCons * 10, 0, 100);
        // the state follows, unless something harder (a siege, a fire, a fall) is in charge
        if (s.state <= SState.STARVING.ordinal()) {
          int to = h.starve >= 3 ? SState.STARVING.ordinal() : (newShort != 0 || h.morale < 40) ? SState.STRAINED.ordinal() : SState.THRIVING.ordinal();
          if (to != s.state) {
            s.state = to;
            r.setDirty();
          }
        } else if (s.state == SState.BURNING.ordinal() && now - h.raided > 3 * Realm.ECON) {
          s.state = SState.STRAINED.ordinal();
        } else if (s.state == SState.OCCUPIED.ordinal() && now - h.raided > 6 * Realm.DAY) {
          s.state = SState.STRAINED.ordinal();
          h.unrest = Math.max(0, h.unrest - 30);
        } else if (fallen && now - h.raided > 14 * Realm.DAY && r.chance(25)) {
          // the survivors come back and raise the walls again
          s.state = SState.STRAINED.ordinal();
          s.garrison = Math.max(s.garrison, 6);
          h.damage = 2;
          h.morale = 40;
          h.unrest = 0;
          for (int g = 0; g < G; g++) h.stock[g] = Math.max(h.stock[g], CONS[bloc][g] * s.tier * 2);
        }
        // the log hears of a shortage once
        for (int g = 0; g < G; g++) {
          int bit = 1 << g;
          if ((newShort & bit) != 0 && (was & bit) == 0 && s.tier >= 2 && (g == FOOD || g == BLOOD)) {
            r.write(now, Realm.Ch.SHORTAGE, f, -1, s, g);
            if (g == FOOD) r.count(Realm.Stat.FAMINES);
          } else if ((newShort & bit) == 0 && (was & bit) != 0 && s.tier >= 2 && (g == FOOD || g == BLOOD)) r.write(now, Realm.Ch.SHORTAGE_END, f, -1, s, g);
        }
      }
      // taxes into the treasury, and the faction takes stock
      for (int g = 0; g < G; g++) add(fs, g, Math.round(taxIn[g]));
      // upkeep of the war host, and the idle luxury of a rich treasury
      for (int g = 0; g < G; g++) {
        int have = get(fs, g);
        float res = reserve(b, f, g);
        if (have > 2.2f * res) add(fs, g, -Math.round((have - 2.2f * res) * 0.04f));
        fc.need = have < 0.4f * res ? fc.need | (1 << g) : fc.need & ~(1 << g);
        fc.surplus = have > 1.8f * res ? fc.surplus | (1 << g) : fc.surplus & ~(1 << g);
      }
      recruit(r, b, f, mine, fs, bloc);
      manner(r, b, f, now);
      // relief: every settlement below LOW days of something gets a caravan from the capital, if the capital has it
      if (capital != null) relieve(r, b, f, capital, mine, now);
    }
    trade(r, b, now);
  }

  /** Steel and silver turn into soldiers where there is room; a hungry settlement loses them. */
  private static void recruit(Realm r, WorldBrain b, int f, ArrayList<WorldBrain.Settlement> mine, WorldBrain.FactionState fs, int bloc) {
    float sRes = reserve(b, f, STEEL), mRes = reserve(b, f, SILVER);
    for (var s : mine) {
      if (s.state >= SState.BESIEGED.ordinal() && s.state != SState.OCCUPIED.ordinal()) continue;
      int cap = 20 + 12 * s.tier;
      if (s.garrison < cap && get(fs, STEEL) > 0.6f * sRes && get(fs, SILVER) > 0.4f * mRes && r.rnd(12) == 0) {
        s.garrison++;
        add(fs, STEEL, -3);
        add(fs, SILVER, -2);
      } else if (s.garrison > cap) s.garrison--;
      if (get(fs, STEEL) < 0.15f * sRes && s.garrison > 12 && r.rnd(6) == 0) s.garrison--;
    }
  }

  /** What a faction does about what it lacks: tolls go up with the number of lacks, forage parties go out. Hope and fear follow. */
  private static void manner(Realm r, WorldBrain b, int f, long now) {
    var fc = r.fac[f];
    int lacks = Integer.bitCount(fc.need);
    int want = lacks == 0 ? 0 : Math.min(30, 5 + 6 * lacks);
    if (want != fc.toll) {
      if (want >= fc.toll + 8 || (want == 0 && fc.toll >= 5)) r.write(now, want == 0 ? Realm.Ch.TOLL_EASED : Realm.Ch.TOLL, f, -1, -1, 0, 0, want, "");
      fc.toll += Integer.signum(want - fc.toll) * Math.min(Math.abs(want - fc.toll), 3);
    }
    fc.famine = (fc.need & (1 | 2)) != 0 ? fc.famine + 1 : Math.max(0, fc.famine - 2);
    fc.hope = Math.clamp(fc.hope + (lacks == 0 ? 1 : -lacks) + (Integer.bitCount(fc.surplus) > 1 ? 1 : 0), 5, 95);
    fc.fear = Math.clamp(fc.fear + (lacks > 1 ? 1 : -1), 0, 100);
  }

  /** Harvest quality of a bloc on a day: a slow year of 32 days with a good and a bad season, then what the director left. */
  static double harvest(Realm r, int bloc, long now) {
    double day = now / (double) Realm.DAY;
    double season = 1 + 0.28 * Math.sin((day + bloc * 5) * 2 * Math.PI / 32);
    double event = day < r.harvestUntil[bloc] ? r.harvest[bloc] / 100.0 : 1;
    return season * event;
  }

  /** Every settlement short of something it needs gets a caravan from the capital, once, if the treasury has it. */
  private static void relieve(Realm r, WorldBrain b, int f, WorldBrain.Settlement capital, ArrayList<WorldBrain.Settlement> mine, long now) {
    int bloc = WorldBrain.bloc(f);
    var fs = b.factions[f];
    for (var s : mine) {
      if (s == capital || s.dim != capital.dim || s.state == SState.FALLEN.ordinal()) continue;
      var h = r.holds.get(s.id);
      if (h == null || (h.shortage & 7) == 0 && lowest(h, s, bloc) >= LOW) continue;
      if (Parties.heading(r, s.id) || now - h.relieved < Realm.DAY) continue;
      if (r.siegeOf(s.id) != null && (r.siegeOf(s.id).phase == Realm.INVEST || r.siegeOf(s.id).phase == Realm.ASSAULT)) continue; // a besieged place cannot be reached by the road: the relief force is the answer
      if (r.parties.size() >= Realm.MAX_PARTIES - 8) return;
      float[] cargo = new float[G];
      float total = 0;
      for (int g = 0; g < SILVER; g++) {
        float cons = CONS[bloc][g] * s.tier;
        if (cons <= 0) continue;
        float want = Math.max(0, cons * FILL - h.stock[g]);
        float give = Math.min(want, Math.max(0, get(fs, g) - reserve(b, f, g) * 0.15f));
        if (give >= 1) {
          cargo[g] = give;
          total += give;
        }
      }
      if (total < 10) continue;
      h.relieved = now;
      for (int g = 0; g < G; g++) add(fs, g, -Math.round(cargo[g]));
      var p = Parties.caravan(r, b, f, capital, s, cargo, f, now);
      if (p == null) for (int g = 0; g < G; g++) add(fs, g, Math.round(cargo[g]));
    }
  }

  /** The fewest days of any good the settlement has in store. */
  static float lowest(Realm.Hold h, WorldBrain.Settlement s, int bloc) {
    float low = 99;
    for (int g = 0; g < SILVER; g++) { // food, blood and steel are what a town asks the road for
      float cons = CONS[bloc][g] * s.tier;
      if (cons > 0) low = Math.min(low, h.stock[g] / cons);
    }
    return low;
  }

  /** Two factions that are not at war trade what one has too much of and the other lacks, by caravan between their capitals. At most two routes open per step. */
  private static void trade(Realm r, WorldBrain b, long now) {
    int opened = 0;
    for (int g = 0; g < G && opened < 2; g++) {
      for (int a = 0; a < F && opened < 2; a++) {
        float resA = reserve(b, a, g);
        // the seller has more than it keeps; the flag is for famine, this is for trade
        if (get(b.factions[a], g) < resA * 1.2f) continue;
        for (int c = 0; c < F && opened < 2; c++) {
          if (c == a || b.relation(a, c) <= -25 || r.atWar(a, c) || r.parties.size() >= Realm.MAX_PARTIES - 6) continue;
          float resC = reserve(b, c, g);
          boolean lacks = (r.fac[c].need & (1 << g)) != 0;
          if (!lacks && (get(b.factions[c], g) > resC * 0.9f || !r.chance(12))) continue;
          if (g == BLOOD && WorldBrain.bloc(c) != 0) continue;
          var from = Diplomacy.capital(b, a);
          var to = Diplomacy.capital(b, c);
          if (from == null || to == null || from.dim != to.dim) continue;
          double d = Math.hypot(from.x - to.x, from.z - to.z);
          if (d > 3200 || Parties.routeOpen(r, a, c)) continue;
          int amount = (int) Math.min(Math.min(get(b.factions[a], g) - resA * 1.05f, 60), Math.max(0, resC - get(b.factions[c], g)));
          if (amount < 8) continue;
          // a stranger's goods cost the buyer: the treaty sets the price
          var t = r.between(a, c);
          int rate = t == null ? 3 : 2;
          if (get(b.factions[c], SILVER) < amount / rate) continue;
          float[] cargo = new float[G];
          cargo[g] = amount;
          add(b.factions[a], g, -amount);
          var p = Parties.caravan(r, b, a, from, to, cargo, c, now);
          if (p == null) add(b.factions[a], g, amount);
          else opened++;
        }
      }
    }
  }

  /** A caravan came home: the goods go into the stock of its destination; a trade caravan is paid for in silver and warms the two factions. */
  static void deliver(Realm r, WorldBrain b, Parties.Party p, WorldBrain.Settlement to, long now) {
    var h = r.hold(to);
    int buyer = to.faction;
    boolean trade = buyer != p.faction;
    float value = 0;
    for (int g = 0; g < G; g++) {
      if (p.cargo[g] <= 0) continue;
      if (h != null && !trade) h.stock[g] += p.cargo[g];
      else add(b.factions[buyer], g, Math.round(p.cargo[g]));
      value += p.cargo[g];
    }
    if (trade) {
      int pay = Math.round(value / 3);
      int taken = Math.min(pay, get(b.factions[buyer], SILVER));
      add(b.factions[buyer], SILVER, -taken);
      add(b.factions[p.faction], SILVER, taken);
      b.shiftRelation(p.faction, buyer, 1, now);
      if (r.rnd(4) == 0) b.setBias(p.faction, buyer, Math.min(20, b.biasOf(p.faction, buyer) + 1));
      r.fac[p.faction].grief[buyer] = Math.max(0, r.fac[p.faction].grief[buyer] - 2);
      r.fac[buyer].grief[p.faction] = Math.max(0, r.fac[buyer].grief[p.faction] - 2);
      r.count(Realm.Stat.TRADES);
      if (now - r.lastPairIncident > Realm.DAY * 3 || r.rnd(4) == 0) {
        r.write(now, Realm.Ch.TRADE, p.faction, buyer, to, 0);
        r.lastPairIncident = now;
      }
    } else {
      r.count(Realm.Stat.RELIEFS);
      if (h != null && (h.shortage & 3) != 0) r.write(now, Realm.Ch.RELIEF, p.faction, -1, to, 0);
    }
    r.count(Realm.Stat.CARAVANS_HOME);
  }

  /** A tithe on the pool of one good: used by the director for feasts and plagues. Returns what was really taken. */
  static int spend(WorldBrain b, int f, int g, int amount) {
    int have = get(b.factions[f], g);
    int take = Math.min(have, amount);
    add(b.factions[f], g, -take);
    return take;
  }
}
