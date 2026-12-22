package br.noctis;

import br.noctis.Denizens.Denizen;
import br.noctis.Quest.Kind;
import br.noctis.Quest.Objective;
import br.noctis.Quest.State;
import br.noctis.QuestTemplates.Context;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * The generator of the playable slice (docs/DIALOGUE.md, phase D4): it turns what the world knows about a resident's faction into a
 * quest offer, and puts into the world what the quest points at (the body of a Nemesis target, a lost relic) when the player gets
 * there. The five families that need more than that (an escort, a siege, a witness, two kinds of choice) have their mechanics in
 * {@link QuestFamilies}. Also the words of a quest: the text bank variant of each
 * part, its slots, the objective lines and the reward line.
 */
final class DialogueQuests {
  private DialogueQuests() {}

  static final List<String> FAMILIES = List.of("hunt", "bounty", "supply", "cull", "relic", "funeral", "amends", "escort", "defence", "masquerade", "rivalry", "succession");
  private static final String[] TONE = {"house", "pack", "order"};

  /** Creatures a cull may name, with the plural the texts need. */
  private static final String[][] CULL = {
    {"minecraft:zombie", T.n("zombies")},
    {"minecraft:skeleton", T.n("skeletons")},
    {"minecraft:spider", T.n("spiders")},
    {"minecraft:creeper", T.n("creepers")},
  };
  /** What a cull asks for where the giver stands: the Overworld's four, Gehena's fiends or the Limiar's spirits and stray wolves. */
  static String cullMob(net.minecraft.world.level.Level level, Random rng) {
    var realm = Denizens.realm(level);
    if (realm.equals("overworld")) return CULL[rng.nextInt(CULL.length)][0];
    var kinds = realm.equals("gehena") ? Fiends.gehenaQuestKinds() : Fiends.limiarQuestKinds();
    return "noctis:" + kinds[rng.nextInt(kinds.length)].id();
  }

  private static final String[][] SUPPLY = {
    {"minecraft:bread", "minecraft:iron_ingot", "minecraft:coal", "minecraft:candle"},
    {"minecraft:cooked_beef", "minecraft:leather", "minecraft:bone", "minecraft:coal"},
    {"minecraft:bread", "minecraft:iron_ingot", "minecraft:arrow", "minecraft:paper"},
  };
  private static final String[] LIMIAR_RELICS = {"noctis:spirit_pearl", "noctis:mirror_silver", "noctis:beast_pelt"};
  private static final java.util.Set<String> WOLF_SITES = java.util.Set.of("moon_shrine", "wolf_den", "pack_camp", "moonhowl_circle", "thornhide_grove", "ashen_warren");

  /** A wolf place of the Limiar, 60 to 320 blocks from the giver and not their own hold, chosen the same way for the same giver on the same day. */
  static WorldBrain.Settlement wolfSite(WorldBrain brain, Denizen d, Random rng) {
    int dim = brain.dim(d.level().dimension().identifier());
    var fit = new java.util.ArrayList<WorldBrain.Settlement>();
    for (var o : brain.settlements.values()) {
      if (o.dim != dim || !WOLF_SITES.contains(o.site)) continue;
      double dx = o.x - d.getX(), dz = o.z - d.getZ(), dist = dx * dx + dz * dz;
      if (dist >= 60 * 60 && dist <= 320 * 320) fit.add(o);
    }
    fit.sort(java.util.Comparator.comparing((WorldBrain.Settlement o) -> o.id.toString()));
    return fit.isEmpty() ? null : fit.get(rng.nextInt(fit.size()));
  }

  private static final String[] RELICS = {"noctis:grave_dust", "noctis:cursed_bone", "noctis:ectoplasm"};

  // ------------------------------------------------------------------ offers

  /** The offer this resident has for this player: the one already made, or a new one that fits, or null. */
  static Quest offerFor(ServerPlayer p, Denizen d) {
    if (!Quests.enabled()) return null;
    var old = offered(p, d, null);
    if (old != null) return old;
    var s = Quests.server(p);
    for (var q : Quests.book(s, p).quests) if (q.state.live() && d.getUUID().equals(q.giver)) return null;
    var rng = new Random(d.getUUID().getLeastSignificantBits() ^ (Quests.clock(s) / Quest.DAY));
    var weights = weights(p, d);
    while (!weights.isEmpty()) {
      int total = 0;
      for (int w : weights.values()) total += w;
      int roll = rng.nextInt(total);
      String pick = null;
      for (var e : weights.entrySet()) {
        roll -= e.getValue();
        if (roll < 0) {
          pick = e.getKey();
          break;
        }
      }
      weights.remove(pick);
      var q = offer(p, d, pick);
      if (q != null) return q;
    }
    return null;
  }

  static Quest offered(ServerPlayer p, Denizen d, String family) {
    var b = Quests.peek(p);
    if (b == null) return null;
    long now = Quests.clock(Quests.server(p));
    for (var q : b.quests)
      if (q.state == State.OFFERED && d.getUUID().equals(q.giver) && (family == null || q.template.equals(family)) && now - q.offeredAt < Quest.OFFER_LIFE) return q;
    return null;
  }

  /** How much each family fits this resident, this player and the state of the world. */
  static Map<String, Integer> weights(ServerPlayer p, Denizen d) {
    var s = Quests.server(p);
    var brain = WorldBrain.get(s);
    int f = d.faction(), role = d.role(), conscience = Quests.conscience(p);
    var out = new LinkedHashMap<String, Integer>();
    out.put("supply", role == 0 || role == 2 ? 6 : 3);
    out.put("cull", role == 1 || role == 4 ? 6 : 3);
    var home = brain.nearest(d.level().dimension().identifier(), d.getBlockX(), d.getBlockZ(), 256);
    if (home != null && home.faction == f && home.supplies < 40) out.put("supply", 12);
    if (target(p, d) != null) {
      out.put("hunt", (role == 4 ? 10 : 5) + Math.max(0, conscience) * 2);
      out.put("bounty", (role == 0 ? 6 : 3) + Math.max(0, conscience) * 2);
    }
    if (Web.level(p) > 12) out.put("relic", role == 3 ? 8 : 3);
    if (mourned(s, f) != null) out.put("funeral", (role == 3 ? 6 : 2) + Math.max(0, -conscience) * 2);
    if (brain.grudge(p.getUUID(), f) >= 10) out.put("amends", 14 + Math.max(0, -conscience) * 3);
    QuestFamilies.weights(p, d, out);
    return out;
  }

  /** A named enemy of this faction that the player could take: alive, not of its bloc, within reach, the deadliest memory first. */
  static NemesisData.Rec target(ServerPlayer p, Denizen d) {
    if (!Nemesis.enabled() || Noctis.get(p, "path") == 0) return null;
    var s = Quests.server(p);
    var data = Nemesis.data(s);
    double mine = Quests.playerPower(p);
    int bloc = d.bloc(), pact = Noctis.get(p, "path") - 1;
    var taken = new java.util.HashSet<String>();
    var b = Quests.peek(p);
    if (b != null) for (var q : b.quests) if (q.state.open()) taken.add(q.param("target"));
    NemesisData.Rec best = null;
    double score = -1e9;
    var realm = Denizens.realm(d.level());
    for (int f = 0; f < WorldBrain.F; f++) {
      int other = WorldBrain.bloc(f);
      // never a target of the giver's own side, nor of the player's
      if (other == bloc || other == pact) continue;
      // the hunt is offered in the realm where its quarry lives: a pack in the Limiar sends you after what walks the Limiar
      if (!Denizens.FACTIONS[f].livesIn(realm)) continue;
      Nemesis.ensureSeeded(data, f, Nemesis.clock(data, Quests.clock(s)));
      for (var n : data.fac[f]) {
        if (n.state != NemesisData.State.ALIVE || taken.contains(n.id.toString())) continue;
        double power = Nemesis.power(n);
        if (!Quests.reachable(power, mine)) continue;
        double sc = n.kills * 30 + n.won * 10 + (n.knowledge(p.getUUID()) > 0 ? 40 : 0) - Math.abs(power - mine);
        if (sc > score) {
          score = sc;
          best = n;
        }
      }
    }
    return best;
  }

  /** The most recent Nemesis of a faction to die, for a funeral. */
  static NemesisData.Rec mourned(MinecraftServer s, int faction) {
    NemesisData.Rec last = null;
    for (var n : Nemesis.data(s).fac[faction]) if (n.state == NemesisData.State.DEAD && (last == null || n.diedAt > last.diedAt)) last = n;
    return last;
  }

  /** An offer of one family from this resident, or null when the world or the player has nothing to build it from. */
  static Quest offer(ServerPlayer p, Denizen d, String family) {
    if (!Quests.enabled() || !FAMILIES.contains(family)) return null;
    if (QuestFamilies.owns(family)) return QuestFamilies.offer(p, d, family);
    var s = Quests.server(p);
    var brain = WorldBrain.get(s);
    int f = d.faction();
    var rng = new Random(d.getUUID().getMostSignificantBits() ^ family.hashCode() ^ (Quests.clock(s) / Quest.DAY));
    var dim = d.level().dimension().identifier().toString();
    var ctx = Context.NONE.faction(f);
    var home = brain.nearest(d.level().dimension().identifier(), d.getBlockX(), d.getBlockZ(), 256);
    if (home != null && home.faction == f) ctx = ctx.settlement(home.id, home.site);
    int cap = Quests.maxTier(s, p, f);
    var extra = new LinkedHashMap<String, String>();
    switch (family) {
      case "cull" -> {
        ctx = ctx.mob(cullMob(d.level(), rng)).count(6 + 4 * cap);
      }
      case "supply" -> {
        var goods = SUPPLY[d.bloc()];
        ctx = ctx.item(goods[rng.nextInt(goods.length)], 8 + 4 * cap).npc(d.getUUID(), "");
      }
      case "amends" -> {
        if (brain.grudge(p.getUUID(), f) <= 0) return null;
        ctx = ctx.item("noctis:silver_ingot", 2 + 2 * cap).npc(d.getUUID(), "");
      }
      case "relic" -> {
        var realm = Denizens.realm(d.level());
        var pool = realm.equals("limiar") ? LIMIAR_RELICS : RELICS;
        var at = away(rng, d.blockPosition(), 90, 140);
        int radius = 10;
        // in the Limiar the relic lies at a real place of the wolves: a shrine, den or camp the brain knows of
        var site = realm.equals("limiar") ? wolfSite(brain, d, rng) : null;
        if (site != null) {
          at = new BlockPos(site.x, 0, site.z);
          radius = Math.max(12, site.radius);
          extra.put("destSite", site.site);
        }
        ctx = ctx.item(pool[rng.nextInt(pool.length)], 1).place(dim, at.getX(), 0, at.getZ(), radius);
      }
      case "funeral" -> {
        var dead = mourned(s, f);
        if (dead == null) return null;
        var at = away(rng, d.blockPosition(), 70, 110);
        ctx = ctx.place(dim, at.getX(), 0, at.getZ(), 7);
        extra.put("deadName", dead.name);
      }
      default -> {
        var n = target(p, d);
        if (n == null) return null;
        var at = away(rng, d.blockPosition(), 100, 160);
        ctx = ctx.nemesis(n.id, n.name).tier(0, (int) Nemesis.power(n)).place(dim, at.getX(), 0, at.getZ(), 40);
        extra.put("targetFaction", Integer.toString(n.faction));
        extra.put("targetRank", Integer.toString(n.rank));
      }
    }
    var params = ctx.toParams();
    params.putAll(extra);
    params.put("grole", Integer.toString(d.role()));
    params.put("grank", Integer.toString(d.rank()));
    params.put("gchar", Dialogue.characterOf(d));
    var q = Quests.tryOffer(s, p, family, d.getUUID(), params, Quests.clock(s)).quest();
    if (q != null && family.equals("funeral")) q.days = 5;
    return q;
  }

  private static BlockPos away(Random rng, BlockPos from, int min, int max) {
    double a = rng.nextDouble() * Math.PI * 2, r = min + rng.nextDouble() * (max - min);
    return from.offset((int) Math.round(Math.cos(a) * r), 0, (int) Math.round(Math.sin(a) * r));
  }

  // ------------------------------------------------------------------ words

  static String tone(int faction) {
    return TONE[faction < 0 ? 0 : WorldBrain.bloc(faction)];
  }

  /** One part of a quest's text (title, premise, accept, progress, ready, done, fail, abandon). The same quest always reads the same. */
  static Component text(Quest q, String part) {
    var keys = DialogueScripts.questText(q.template, tone(q.faction), part);
    if (keys.isEmpty()) return part.equals("title") ? Quests.title(q) : Component.empty();
    return Component.translatable(keys.get(Math.floorMod(q.id.hashCode() * 31 + part.hashCode(), keys.size())));
  }

  /** The resident who gave a quest, as a name. */
  static Component giver(Quest q) {
    var who = q.param("gchar");
    if (!who.isEmpty()) return Dialogue.characterName(who);
    if (q.faction < 0 || q.param("grole").isEmpty()) return T.tr("Nobody in particular");
    var f = Denizens.FACTIONS[q.faction];
    int role = Math.clamp(num(q.param("grole")), 0, 4), rank = Math.clamp(num(q.param("grank")), 1, 5);
    return T.k("noctis.ui.denizen_name", "%s %s", T.tr(Denizens.rankTitle(f, rank)), T.tr(Denizens.roleTitle(f, role)));
  }

  private static int num(String s) {
    try {
      return Integer.parseInt(s);
    } catch (NumberFormatException e) {
      return 0;
    }
  }

  static Component place(Quest q) {
    var site = q.param("settlementName");
    if (!site.isEmpty()) return PlaceNames.shortLabel(NemesisData.uuid(q.param("settlement")), site);
    if (num(q.param("radius")) > 0) return T.tr("the ground around %s, %s", q.param("x"), q.param("z"));
    return T.tr("these parts");
  }

  /** The place of a quest after a preposition (PlaceNames.in), for the titles: "Defenda as muralhas do Castelo Vharndale". */
  static Component placeIn(Quest q, String prep) {
    var site = q.param("settlementName");
    if (!site.isEmpty()) return PlaceNames.in(prep, NemesisData.uuid(q.param("settlement")), site);
    return Component.translatableWithFallback("noctis.place.in." + prep + ".n", "%s", place(q));
  }

  /** The place as a slot of a dialogue line: with its article in Portuguese, so the line can say "do Castelo Vharndale" and "na Capela de Santa Orsa". */
  static Component placeText(Quest q) {
    var site = q.param("settlementName");
    return site.isEmpty() ? place(q) : PlaceNames.textLabel(NemesisData.uuid(q.param("settlement")), site);
  }

  /** The values of the {slot} markers in the texts of a quest. */
  static Map<String, Component> slots(ServerPlayer p, Quest q) {
    var m = new LinkedHashMap<String, Component>();
    m.put("player", Component.literal(p.getPlainTextName()));
    m.put("npc", giver(q));
    m.put("faction", q.faction >= 0 ? T.tr(Denizens.FACTIONS[q.faction].name()) : T.tr("the house"));
    m.put("place", placeText(q));
    String nemesis = !q.param("deadName").isEmpty() ? q.param("deadName") : q.param("targetName");
    m.put("nemesis", nemesis.isEmpty() ? T.tr("the one they fear") : Component.literal(nemesis));
    int tf = q.param("targetFaction").isEmpty() ? -1 : num(q.param("targetFaction"));
    m.put("rank", tf >= 0 ? Nemesis.rankName(WorldBrain.bloc(tf), num(q.param("targetRank"))) : T.tr("a captain"));
    int count = 0;
    boolean named = false;
    Component item = T.tr("the goods");
    for (var o : q.objectives) {
      if (o.kind == Kind.KILL_MOB) {
        count = o.goal;
        item = plural(o.key);
        break;
      }
      if (o.kind == Kind.DELIVER_ITEM || o.kind == Kind.FETCH_ITEM) {
        count = o.goal;
        item = new ItemStack(Quests.itemOf(Quests.norm(o.key))).getHoverName();
        named = count > 1;
        break;
      }
    }
    if (q.template.equals("funeral")) item = T.tr("the ashes");
    // an item has no plural to offer in either language: "{count} {item}" is written "Candle ×16" (TextFill)
    else if (named) m.put("count_item", T.tr("%s ×%s", item, count));
    m.put("item", item);
    m.put("count", Component.literal(Integer.toString(count)));
    m.put("days", Component.literal(Integer.toString(Math.max(1, q.days))));
    m.put("reward", reward(q));
    m.put("fact", T.tr("Nobody who knows more is willing to say it."));
    QuestFamilies.slots(q, m);
    return m;
  }

  static Component plural(String mob) {
    for (var c : CULL) if (c[0].equals(mob)) return T.tr(c[1]);
    if (mob.startsWith("faction:") || mob.startsWith("#") || mob.isEmpty()) return T.tr("enemies");
    return BuiltInRegistries.ENTITY_TYPE.getValue(Identifier.parse(Quests.norm(mob))).getDescription();
  }

  /** "4 silver ingots and 120 Blood XP". */
  static Component reward(Quest q) {
    var plan = q.plan;
    if (plan.silver > 0 && plan.xp > 0) return T.tr("%s silver and %s Blood XP", plan.silver, plan.xp);
    if (plan.silver > 0) return T.tr("%s silver", plan.silver);
    if (plan.xp > 0) return T.tr("%s Blood XP", plan.xp);
    return T.tr("the thanks of those who asked");
  }

  /** One objective as the Journal and the tracker show it (without the counter). */
  static Component describe(Quest q, Objective o) {
    var own = QuestFamilies.describe(q, o);
    if (own != null) return own;
    return switch (o.kind) {
      case KILL_MOB -> T.tr("Slay %s", plural(o.key));
      case DELIVER_ITEM -> T.tr("Bring %s to %s", new ItemStack(Quests.itemOf(Quests.norm(o.key))).getHoverName(), giver(q));
      case FETCH_ITEM -> T.tr("Recover %s", new ItemStack(Quests.itemOf(Quests.norm(o.key))).getHoverName());
      case REACH_PLACE -> q.param("destSite").isEmpty() ? T.tr("Travel to %s, %s", o.x(), o.z()) : T.tr("Travel to %s (%s, %s)", PlaceNames.in("art", q.param("destSite"), o.x(), o.z()), o.x(), o.z());
      case SURVIVE -> T.tr("Keep vigil there (seconds)");
      case TALK_TO -> T.tr("Go back to %s and apologise", giver(q));
      case KILL_NEMESIS -> q.param("radius").isEmpty() || q.param("x").isEmpty() ? Quests.describe(q, o) : T.tr("Kill %s, last seen near %s, %s", q.param("targetName"), q.param("x"), q.param("z"));
      default -> Quests.describe(q, o);
    };
  }

  /** The first objective the player can work on now, or null. */
  static Objective current(Quest q) {
    for (var o : q.objectives) if (q.listens(o) && !o.optional) return o;
    return null;
  }

  static MutableComponent summary(ServerPlayer p, Quest q) {
    var out = Component.empty();
    boolean first = true;
    for (var o : q.objectives) {
      if (!first) out.append("\n");
      first = false;
      out.append(Component.literal(o.done() ? "✔ " : "• ")).append(describe(q, o));
      if (o.goal > 1) out.append(Component.literal(" (" + o.progress + "/" + o.goal + ")"));
    }
    return out;
  }

  // ------------------------------------------------------------------ what a quest puts into the world

  /** Once a second for a player with a book: the body of a hunted Nemesis and a lost relic appear when the player comes near. */
  static void tickPlayer(MinecraftServer s, ServerPlayer p, QuestData.Book b, long now) {
    QuestFamilies.tick(s, p, b, now);
    for (var q : b.quests) {
      if (q.state != State.ACTIVE || q.param("radius").isEmpty()) continue;
      var o = current(q);
      if (o == null) continue;
      if (o.kind == Kind.KILL_NEMESIS) hunt(s, p, q, o, now);
      else if (o.kind == Kind.FETCH_ITEM && q.template.equals("relic") && q.param("placed").isEmpty()) relic(p, q, o);
    }
  }

  private static boolean near(ServerPlayer p, String dim, int x, int z, int r) {
    if (!p.level().dimension().identifier().toString().equals(dim)) return false;
    double dx = p.getX() - x, dz = p.getZ() - z;
    return dx * dx + dz * dz <= (double) r * r;
  }

  private static BlockPos ground(ServerLevel l, int x, int z) {
    if (!l.hasChunkAt(new BlockPos(x, 0, z))) return null;
    return new BlockPos(x, l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z), z);
  }

  private static void hunt(MinecraftServer s, ServerPlayer p, Quest q, Objective o, long now) {
    int x = num(q.param("x")), z = num(q.param("z"));
    if (!near(p, q.param("dim"), x, z, 48)) return;
    var data = Nemesis.data(s);
    var rec = data.get(NemesisData.uuid(o.key));
    if (rec == null || rec.state != NemesisData.State.ALIVE) return;
    var l = (ServerLevel) p.level();
    if (rec.entity != null && l.getEntity(rec.entity) instanceof LivingEntity body && body.isAlive()) return;
    long again = 0;
    try {
      if (!q.param("bodyAt").isEmpty()) again = Long.parseLong(q.param("bodyAt"));
    } catch (NumberFormatException ignored) {
    }
    if (now < again) return;
    var at = ground(l, x, z);
    if (at == null) return;
    var m = NemesisBody.spawn(l, rec, at);
    if (m == null) return;
    NemesisBody.live(m).player = p.getUUID();
    m.setTarget(p);
    q.param("bodyAt", Long.toString(now + 2400));
    Quests.dirty(s);
    Noctis.say(p, T.tr("§c%s is here.", Nemesis.plain(rec)));
  }

  private static void relic(ServerPlayer p, Quest q, Objective o) {
    if (!near(p, o.dim, o.x(), o.z(), 40)) return;
    var l = (ServerLevel) p.level();
    var at = ground(l, o.x(), o.z());
    if (at == null) return;
    var e = new ItemEntity(l, at.getX() + .5, at.getY() + .5, at.getZ() + .5, new ItemStack(Quests.itemOf(Quests.norm(o.key))), 0, .1, 0);
    e.setUnlimitedLifetime();
    e.setGlowingTag(true);
    l.addFreshEntity(e);
    q.param("placed", "1");
    Quests.dirty(Quests.server(p));
    p.sendOverlayMessage(T.tr("Something lies here that does not belong."));
  }

  /** The quests of a player that this resident gave and that are still being worked on. */
  static List<Quest> liveFrom(ServerPlayer p, Denizen d) {
    var out = new ArrayList<Quest>();
    var b = Quests.peek(p);
    if (b == null) return out;
    for (var q : b.quests) if (q.state.live() && d.getUUID().equals(q.giver)) out.add(q);
    return out;
  }
}
