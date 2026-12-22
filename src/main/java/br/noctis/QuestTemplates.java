package br.noctis;

import br.noctis.Quest.Kind;
import br.noctis.Quest.Objective;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.BiFunction;
import net.minecraft.network.chat.Component;

/**
 * The quest templates (docs/DIALOGUE.md section 3): the twelve families as data. A template says who may be offered it (the pact
 * of the player, the bloc of the giver's faction, a range of tiers), how long the player has, how long before it can be offered
 * again, which objectives it asks for, what it pays, and how its title reads. The generators that read the world (phase D4) fill
 * a {@link Context} and call {@link Quests#offer}; nothing here reads the world.
 */
final class QuestTemplates {
  private QuestTemplates() {}

  /** The good a supply or an amends quest asks for when the generator names none. */
  static final String SILVER = "noctis:silver_ingot";

  /**
   * What a generator knows when it asks for a quest. Every field has an empty value that means "not used". {@code tier} 0 lets the
   * engine pick the highest tier the player may be offered; {@code power} 0 means the default of the tier.
   */
  record Context(
      int faction,
      UUID settlement,
      String settlementName,
      UUID nemesis,
      String nemesisName,
      UUID nemesis2,
      String nemesis2Name,
      UUID npc,
      String npcName,
      String item,
      int count,
      String mob,
      String dim,
      int x,
      int y,
      int z,
      int radius,
      int tier,
      int power) {

    static final Context NONE = new Context(-1, null, "", null, "", null, "", null, "", "", 0, "", "", 0, 0, 0, 0, 0, 0);

    Context faction(int f) {
      return new Context(f, settlement, settlementName, nemesis, nemesisName, nemesis2, nemesis2Name, npc, npcName, item, count, mob, dim, x, y, z, radius, tier, power);
    }

    Context settlement(UUID id, String name) {
      return new Context(faction, id, name, nemesis, nemesisName, nemesis2, nemesis2Name, npc, npcName, item, count, mob, dim, x, y, z, radius, tier, power);
    }

    Context nemesis(UUID id, String name) {
      return new Context(faction, settlement, settlementName, id, name, nemesis2, nemesis2Name, npc, npcName, item, count, mob, dim, x, y, z, radius, tier, power);
    }

    Context rival(UUID id, String name) {
      return new Context(faction, settlement, settlementName, nemesis, nemesisName, id, name, npc, npcName, item, count, mob, dim, x, y, z, radius, tier, power);
    }

    Context npc(UUID id, String name) {
      return new Context(faction, settlement, settlementName, nemesis, nemesisName, nemesis2, nemesis2Name, id, name, item, count, mob, dim, x, y, z, radius, tier, power);
    }

    Context item(String id, int n) {
      return new Context(faction, settlement, settlementName, nemesis, nemesisName, nemesis2, nemesis2Name, npc, npcName, id, n, mob, dim, x, y, z, radius, tier, power);
    }

    Context mob(String type) {
      return new Context(faction, settlement, settlementName, nemesis, nemesisName, nemesis2, nemesis2Name, npc, npcName, item, count, type, dim, x, y, z, radius, tier, power);
    }

    Context count(int n) {
      return new Context(faction, settlement, settlementName, nemesis, nemesisName, nemesis2, nemesis2Name, npc, npcName, item, n, mob, dim, x, y, z, radius, tier, power);
    }

    Context place(String dimension, int px, int py, int pz, int r) {
      return new Context(faction, settlement, settlementName, nemesis, nemesisName, nemesis2, nemesis2Name, npc, npcName, item, count, mob, dimension, px, py, pz, r, tier, power);
    }

    Context tier(int t, int p) {
      return new Context(faction, settlement, settlementName, nemesis, nemesisName, nemesis2, nemesis2Name, npc, npcName, item, count, mob, dim, x, y, z, radius, t, p);
    }

    boolean hasPlace() {
      return radius > 0 && !dim.isEmpty();
    }

    /** The context as the string map {@link Quests#offer} takes (so a generator, a command and a saved instance speak one language). */
    Map<String, String> toParams() {
      var m = new LinkedHashMap<String, String>();
      m.put("faction", Integer.toString(faction));
      if (settlement != null) m.put("settlement", settlement.toString());
      m.put("settlementName", settlementName);
      if (nemesis != null) m.put("target", nemesis.toString());
      m.put("targetName", nemesisName);
      if (nemesis2 != null) m.put("rival", nemesis2.toString());
      m.put("rivalName", nemesis2Name);
      if (npc != null) m.put("npc", npc.toString());
      m.put("npcName", npcName);
      m.put("item", item);
      m.put("count", Integer.toString(count));
      m.put("mob", mob);
      m.put("dim", dim);
      m.put("x", Integer.toString(x));
      m.put("y", Integer.toString(y));
      m.put("z", Integer.toString(z));
      m.put("radius", Integer.toString(radius));
      m.put("tier", Integer.toString(tier));
      m.put("power", Integer.toString(power));
      return m;
    }

    static Context of(Map<String, String> m) {
      return new Context(
          num(m, "faction", -1),
          NemesisData.uuid(m.getOrDefault("settlement", "")),
          m.getOrDefault("settlementName", ""),
          NemesisData.uuid(m.getOrDefault("target", "")),
          m.getOrDefault("targetName", ""),
          NemesisData.uuid(m.getOrDefault("rival", "")),
          m.getOrDefault("rivalName", ""),
          NemesisData.uuid(m.getOrDefault("npc", "")),
          m.getOrDefault("npcName", ""),
          m.getOrDefault("item", ""),
          num(m, "count", 0),
          m.getOrDefault("mob", ""),
          m.getOrDefault("dim", ""),
          num(m, "x", 0),
          num(m, "y", 0),
          num(m, "z", 0),
          num(m, "radius", 0),
          num(m, "tier", 0),
          num(m, "power", 0));
    }

    private static int num(Map<String, String> m, String k, int def) {
      try {
        return Integer.parseInt(m.getOrDefault(k, Integer.toString(def)));
      } catch (NumberFormatException e) {
        return def;
      }
    }
  }

  /** Builds the objectives of a template for a context and a tier. Returns null when the context lacks what the family needs. */
  interface Build extends BiFunction<Context, Integer, List<Objective>> {}

  /**
   * One family. {@code pacts} is a mask over the player's path (bit 0 mortal, 1 vampire, 2 werewolf, 3 hunter), {@code blocs} a mask over
   * the bloc of the giver's faction (bit 0 courts, 1 packs, 2 federation). {@code xp} multiplies the XP share of the tier, {@code silver}
   * the silver of the tier. {@code days} is the deadline in days at tier 1 and tier 5 (0 for no deadline).
   */
  static final class Template {
    final String id;
    final int minTier, maxTier, pacts, blocs, cooldown, daysLow, daysHigh;
    final double xp, silver;
    final Build build;
    final BiFunction<Quest, Context, Quest.Plan> extras;
    final java.util.function.Function<Quest, Component> title;

    Template(String id, int minTier, int maxTier, int pacts, int blocs, int cooldown, int daysLow, int daysHigh, double xp, double silver, Build build, BiFunction<Quest, Context, Quest.Plan> extras, java.util.function.Function<Quest, Component> title) {
      this.id = id;
      this.minTier = minTier;
      this.maxTier = maxTier;
      this.pacts = pacts;
      this.blocs = blocs;
      this.cooldown = cooldown;
      this.daysLow = daysLow;
      this.daysHigh = daysHigh;
      this.xp = xp;
      this.silver = silver;
      this.build = build;
      this.extras = extras;
      this.title = title;
    }

    boolean allows(int path, int faction) {
      if ((pacts & (1 << Math.clamp(path, 0, 3))) == 0) return false;
      return faction < 0 || (blocs & (1 << WorldBrain.bloc(faction))) != 0;
    }

    int daysAt(int tier) {
      if (daysLow <= 0) return 0;
      return daysLow + Math.round((daysHigh - daysLow) * (Math.clamp(tier, 1, 5) - 1) / 4f);
    }
  }

  static final Map<String, Template> ALL = new LinkedHashMap<>();
  static final int P_ANY = 0b1111, P_BOUND = 0b1110, ALL_BLOCS = 0b111;

  static Template get(String id) {
    return ALL.get(id);
  }

  private static void add(Template t) {
    ALL.put(t.id, t);
  }

  private static Objective o(Kind k) {
    return Objective.of(k);
  }

  private static String item(Context c, String fallback) {
    return c.item().isEmpty() ? fallback : c.item();
  }

  private static Objective place(Objective o, Context c) {
    return c.hasPlace() ? o.at(c.dim(), c.x(), c.y(), c.z(), c.radius()) : o;
  }

  private static String text(String s) {
    return s.isEmpty() ? "?" : s;
  }

  static {
    // Hunt: a Nemesis with a vendetta. The reward is the esteem of its victims.
    add(
        new Template(
            "hunt", 1, 5, P_BOUND, ALL_BLOCS, 1, 7, 7, 1.0, 1.0,
            (c, t) -> c.nemesis() == null ? null : List.of(o(Kind.KILL_NEMESIS).key(c.nemesis().toString()).goal(1)),
            (q, c) -> new Quest.Plan().esteem(q.faction, 2 + q.tier),
            q -> T.k("noctis.quest.hunt.title", "Bring down %s", text(q.param("targetName")))));
    // Rivalry: two of one rank want one seat. Choose a side, then spoil the other's road.
    add(
        new Template(
            "rivalry", 2, 5, P_BOUND, ALL_BLOCS, 3, 7, 7, 1.0, 1.0,
            (c, t) -> c.nemesis() == null ? null : List.of(o(Kind.CHOOSE).key("rivalry_side").stage(0), place(o(Kind.SABOTAGE).key(item(c, "minecraft:fermented_spider_eye")).goal(1).stage(1), c)),
            (q, c) -> new Quest.Plan().esteem(q.faction, 3 + q.tier),
            q -> T.k("noctis.quest.rivalry.title", "A seat is contested")));
    // Succession: a vacant seat, two candidates, one choice whose ripple promotes the one the player backed.
    add(
        new Template(
            "succession", 2, 5, P_BOUND, ALL_BLOCS, 3, 5, 5, 1.0, .5,
            (c, t) -> c.nemesis() == null ? null : List.of(o(Kind.CHOOSE).key("succession_pick").goal(1)),
            (q, c) -> new Quest.Plan().esteem(q.faction, 4),
            q -> T.k("noctis.quest.succession.title", "Who takes the seat")));
    // Defence: arm the wall, then hold it when the raid comes.
    add(
        new Template(
            "defence", 1, 5, P_BOUND, ALL_BLOCS, 2, 4, 4, 1.0, 1.0,
            (c, t) ->
                List.of(
                    o(Kind.DELIVER_ITEM).key(item(c, "minecraft:iron_ingot")).npc(c.npc()).goal(c.count() > 0 ? c.count() : 4 + 4 * t).stage(0),
                    o(Kind.PROTECT).key(c.faction() >= 0 ? Integer.toString(c.faction()) : "").goal(1).stage(1)),
            (q, c) -> new Quest.Plan().esteem(q.faction, 2 + q.tier),
            q -> T.k("noctis.quest.defence.title", "Hold the walls of %s", DialogueQuests.placeIn(q, "de"))));
    // Amends: tribute and an apology, through the elder. Lowers the grudge.
    add(
        new Template(
            "amends", 1, 5, P_BOUND, ALL_BLOCS, 4, 10, 10, .9, .5,
            (c, t) ->
                List.of(
                    o(Kind.DELIVER_ITEM).key(item(c, "noctis:silver_ingot")).npc(c.npc()).goal(c.count() > 0 ? c.count() : 2 + 2 * t).stage(0),
                    o(Kind.TALK_TO).key("amends_apology").npc(c.npc()).stage(1)),
            (q, c) -> new Quest.Plan().esteem(q.faction, 2).grudge(q.faction, -(4 + 2 * q.tier)),
            q -> T.k("noctis.quest.amends.title", "Make amends to %s", text(q.param("npcName")))));
    // Bounty: a price on a Nemesis. Pays more silver than a hunt.
    add(
        new Template(
            "bounty", 1, 5, P_BOUND, ALL_BLOCS, 1, 9, 9, 1.1, 2.0,
            (c, t) -> c.nemesis() == null ? null : List.of(o(Kind.KILL_NEMESIS).key(c.nemesis().toString()).goal(1)),
            (q, c) -> new Quest.Plan().esteem(q.faction, 1 + q.tier),
            q -> T.k("noctis.quest.bounty.title", "A bounty on %s", text(q.param("targetName")))));
    // Supply: a settlement is short of a good. Silver is the good unless the generator names another.
    add(
        new Template(
            "supply", 1, 5, P_ANY, ALL_BLOCS, 2, 6, 6, 1.0, .5,
            (c, t) -> List.of(o(Kind.DELIVER_ITEM).key(item(c, SILVER)).npc(c.npc()).goal(c.count() > 0 ? c.count() : 8 + 4 * t)),
            (q, c) -> {
              var p = new Quest.Plan().esteem(q.faction, 2 + q.tier);
              p.boost = 6 + 2 * q.tier;
              return p;
            },
            q -> T.k("noctis.quest.supply.title", "Stock the storehouse of %s", DialogueQuests.placeIn(q, "de"))));
    // Relic: walk to a structure, bring its relic back.
    add(
        new Template(
            "relic", 2, 5, P_BOUND, ALL_BLOCS, 4, 10, 10, 1.1, 1.0,
            (c, t) -> List.of(place(o(Kind.REACH_PLACE), c).stage(0), place(o(Kind.FETCH_ITEM), c).key(item(c, "minecraft:diamond")).goal(1).consume().stage(1)),
            (q, c) -> {
              var p = new Quest.Plan().esteem(q.faction, 3 + q.tier);
              p.unlocks.add("relic_page_" + q.param("item").replace(':', '_'));
              return p;
            },
            q -> T.k("noctis.quest.relic.title", "Recover the relic of %s", DialogueQuests.placeIn(q, "de"))));
    // Masquerade: a witness. Talk to them, then choose silence or exposure.
    add(
        new Template(
            "masquerade", 1, 5, 0b0010, 0b001, 3, 2, 2, 1.0, .5,
            (c, t) -> List.of(o(Kind.TALK_TO).key("masquerade_witness").npc(c.npc()).stage(0), o(Kind.CHOOSE).key("masquerade_choice").stage(1)),
            (q, c) -> new Quest.Plan().esteem(q.faction, 2),
            q -> T.k("noctis.quest.masquerade.title", "A witness in %s", DialogueQuests.placeIn(q, "em"))));
    // Cull: thin a creature type out of a place.
    add(
        new Template(
            "cull", 1, 5, P_BOUND, ALL_BLOCS, 1, 6, 6, .9, 1.0,
            (c, t) -> {
              String key = !c.mob().isEmpty() ? c.mob() : c.faction() >= 0 ? "faction:" + c.faction() : "#minecraft:undead";
              return List.of(place(o(Kind.KILL_MOB), c).key(key).goal(c.count() > 0 ? c.count() : Math.min(40, 6 + 6 * t)));
            },
            (q, c) -> new Quest.Plan().esteem(q.faction, 1 + q.tier),
            q -> T.k("noctis.quest.cull.title", "Thin the horde near %s", DialogueQuests.placeIn(q, "de"))));
    // Escort: walk a person to a place alive.
    add(
        new Template(
            "escort", 1, 5, P_BOUND, ALL_BLOCS, 2, 3, 3, 1.0, 1.0,
            (c, t) -> c.npc() == null || !c.hasPlace() ? null : List.of(place(o(Kind.ESCORT).npc(c.npc()), c)),
            (q, c) -> new Quest.Plan().esteem(q.faction, 2 + q.tier),
            q -> T.k("noctis.quest.escort.title", "Walk %s home", text(q.param("npcName")))));
    // Funeral: a quiet quest, a vigil at a grove.
    add(
        new Template(
            "funeral", 1, 5, P_ANY, ALL_BLOCS, 5, 0, 0, .8, .5,
            (c, t) -> !c.hasPlace() ? null : List.of(place(o(Kind.REACH_PLACE), c).stage(0), place(o(Kind.SURVIVE), c).goal(30).stage(1)),
            (q, c) -> {
              var p = new Quest.Plan().esteem(q.faction, 3);
              p.unlocks.add("funeral_" + q.id.toString().substring(0, 8));
              return p;
            },
            q -> T.k("noctis.quest.funeral.title", "Carry the ashes of %s", text(q.param("targetName")))));
  }

  /** The ids in the order of the design. */
  static List<String> ids() {
    return new ArrayList<>(ALL.keySet());
  }
}
