package br.noctis;

import br.noctis.Denizens.Denizen;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.Quest.Kind;
import br.noctis.Quest.Objective;
import br.noctis.Quest.State;
import br.noctis.QuestData.Book;
import br.noctis.QuestData.Weight;
import br.noctis.QuestTemplates.Context;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.EnumSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * The five quest families that need something to happen in the world (docs/DIALOGUE.md, section 10): an escort walks behind the
 * player, a defence is a three-wave siege of the giver's doorstep, a masquerade has a witness to speak with, a rivalry and a
 * succession end in a choice made to the giver's face. {@link DialogueQuests} still owns offers and words; this owns the mechanics.
 */
final class QuestFamilies {
  private QuestFamilies() {}

  static final List<String> ALL = List.of("escort", "defence", "masquerade", "rivalry", "succession");
  static final String ESCORT_TAG = "noctisEscort", WAIT_TAG = "noctisEscortWait", SIEGE_KEY = "siege";
  static final int WAVES = 3, WARNING = 600, BREATH = 200, AWAY_LIMIT = 60;

  /** Tests run at any hour. */
  static Boolean darkOverride;

  static boolean owns(String family) {
    return ALL.contains(family);
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(QuestFamilies::interact);
  }

  // ------------------------------------------------------------------ who would ask for what

  static void weights(ServerPlayer p, Denizen d, Map<String, Integer> out) {
    int role = d.role();
    if (companion(d) != null) out.put("escort", role == 3 || role == 0 ? 5 : 2);
    if (garrison(d)) out.put("defence", role == 1 || role == 4 ? 6 : 2);
    if (Noctis.get(p, "path") == 1 && d.bloc() == 0 && witness(d) != null) out.put("masquerade", role == 4 ? 7 : 4);
    if (contender(p, d) != null) out.put("rivalry", role == 4 ? 6 : 2);
    if (vacancy(p, d) != null) out.put("succession", role == 4 ? 8 : 3);
  }

  /** Another resident of the same faction nearby who can be walked somewhere: not a named character, not a guest, not already walking. */
  static Denizen companion(Denizen d) {
    Denizen best = null;
    for (var o : d.level().getEntitiesOfClass(Denizen.class, d.getBoundingBox().inflate(48))) {
      if (o == d || !o.isAlive() || o.faction() != d.faction() || o.role() == 4) continue;
      var t = o.getPersistentData();
      if (!t.getStringOr("noctisGuest", "").isEmpty() || !t.getStringOr("noctisChar", "").isEmpty() || !t.getStringOr(ESCORT_TAG, "").isEmpty()) continue;
      if (best == null || o.getUUID().compareTo(best.getUUID()) < 0) best = o;
    }
    return best;
  }

  /** A siege needs walls to defend: the giver stands in or beside a settlement of its own faction, and monsters can exist. */
  static boolean garrison(Denizen d) {
    if (d.level().getDifficulty() == Difficulty.PEACEFUL) return false;
    var home = WorldBrain.get(((ServerLevel) d.level()).getServer()).nearest(d.level().dimension().identifier(), d.getBlockX(), d.getBlockZ(), 128);
    return home != null && home.faction == d.faction();
  }

  /** Somebody who saw too much: the nearest grown villager, else one of the house's own lesser residents. */
  static LivingEntity witness(Denizen d) {
    LivingEntity best = null;
    double near = Double.MAX_VALUE;
    for (var v : d.level().getEntitiesOfClass(Villager.class, d.getBoundingBox().inflate(64), v -> v.isAlive() && !v.isBaby())) {
      double dist = v.distanceToSqr(d);
      if (dist < near) {
        near = dist;
        best = v;
      }
    }
    if (best != null) return best;
    var c = companion(d);
    return c != null && c.rank() <= 2 ? c : null;
  }

  private static List<Rec> standing(MinecraftServer s, int f) {
    var data = Nemesis.data(s);
    Nemesis.ensureSeeded(data, f, Nemesis.clock(data, Quests.clock(s)));
    var out = new ArrayList<Rec>();
    for (var n : data.fac[f]) if (n.state == NemesisData.State.ALIVE) out.add(n);
    out.sort(Comparator.comparingDouble((Rec n) -> Nemesis.power(n)).reversed().thenComparing(n -> n.id));
    return out;
  }

  private static boolean subjectOfOpenQuest(ServerPlayer p, Rec n) {
    var b = Quests.peek(p);
    if (b == null) return false;
    var id = n.id.toString();
    for (var q : b.quests) if (q.state.live() && (id.equals(q.param("target")) || id.equals(q.param("rival")))) return true;
    return false;
  }

  /** The strongest officer of the giver's own faction who could still rise. */
  static Rec contender(ServerPlayer p, Denizen d) {
    if (!Nemesis.enabled() || Noctis.get(p, "path") - 1 != d.bloc()) return null;
    for (var n : standing(Quests.server(p), d.faction())) if (n.rank < Nemesis.MAX_RANK && !subjectOfOpenQuest(p, n)) return n;
    return null;
  }

  /** An empty seat in the giver's faction and the two officers best placed to take it, or null. */
  static List<Rec> vacancy(ServerPlayer p, Denizen d) {
    if (!Nemesis.enabled() || Noctis.get(p, "path") - 1 != d.bloc()) return null;
    var s = Quests.server(p);
    int f = d.faction();
    var all = standing(s, f);
    var data = Nemesis.data(s);
    for (int rank = Nemesis.MAX_RANK; rank >= 2; rank--) {
      if (data.seated(f, rank) >= Nemesis.SEATS[rank]) continue;
      var two = new ArrayList<Rec>();
      for (var n : all) if (n.rank == rank - 1 && two.size() < 2 && !subjectOfOpenQuest(p, n)) two.add(n);
      if (two.size() == 2) return two;
    }
    return null;
  }

  // ------------------------------------------------------------------ offers

  static Quest offer(ServerPlayer p, Denizen d, String family) {
    if (!Quests.enabled()) return null;
    var s = Quests.server(p);
    var brain = WorldBrain.get(s);
    int f = d.faction();
    var rng = new Random(d.getUUID().getMostSignificantBits() ^ family.hashCode() ^ (Quests.clock(s) / Quest.DAY));
    var dimId = d.level().dimension().identifier();
    var dim = dimId.toString();
    var ctx = Context.NONE.faction(f);
    var home = brain.nearest(dimId, d.getBlockX(), d.getBlockZ(), 256);
    if (home != null && home.faction == f) ctx = ctx.settlement(home.id, home.site);
    int cap = Quests.maxTier(s, p, f);
    var extra = new LinkedHashMap<String, String>();
    switch (family) {
      case "escort" -> {
        var c = companion(d);
        if (c == null) return null;
        int x, z;
        WorldBrain.Settlement to = null;
        double best = Double.MAX_VALUE;
        int dimIndex = brain.dim(dimId);
        for (var o : brain.settlements.values()) {
          if (o.dim != dimIndex || o.faction != f) continue;
          double dx = o.x - d.getX(), dz = o.z - d.getZ(), dist = dx * dx + dz * dz;
          if (dist >= 96 * 96 && dist <= 384 * 384 && dist < best) {
            best = dist;
            to = o;
          }
        }
        if (to != null) {
          x = to.x;
          z = to.z;
          extra.put("destSite", to.site);
        } else {
          double a = rng.nextDouble() * Math.PI * 2, r = 110 + rng.nextDouble() * 50;
          x = d.getBlockX() + (int) Math.round(Math.cos(a) * r);
          z = d.getBlockZ() + (int) Math.round(Math.sin(a) * r);
        }
        ctx = ctx.npc(c.getUUID(), c.getName().getString()).place(dim, x, 0, z, to == null ? 10 : 24);
        extra.put("nrole", Integer.toString(c.role()));
        extra.put("nrank", Integer.toString(c.rank()));
      }
      case "defence" -> {
        if (!garrison(d)) return null;
        ctx = ctx.item("minecraft:iron_ingot", 4 + 4 * cap).npc(d.getUUID(), "");
        extra.put("sx", Integer.toString(d.getBlockX()));
        extra.put("sz", Integer.toString(d.getBlockZ()));
        extra.put("sdim", dim);
        extra.put("clan", Integer.toString(enemyClan(p, d, rng)));
      }
      case "masquerade" -> {
        var w = witness(d);
        if (w == null) return null;
        ctx = ctx.npc(w.getUUID(), w.getName().getString());
      }
      case "rivalry" -> {
        var n = contender(p, d);
        if (n == null) return null;
        var post = Hunt.ground((ServerLevel) d.level(), rng, d.blockPosition(), 140, 220);
        ctx =
            ctx.nemesis(n.id, n.name)
                .item("minecraft:paper", 1)
                .tier(0, (int) Nemesis.power(n))
                .place(dim, post.getX(), 0, post.getZ(), 12);
        extra.put("targetFaction", Integer.toString(n.faction));
        extra.put("targetRank", Integer.toString(n.rank + 1));
      }
      case "succession" -> {
        var two = vacancy(p, d);
        if (two == null) return null;
        var a = two.get(0);
        ctx = ctx.nemesis(a.id, a.name).tier(0, (int) Nemesis.power(a));
        extra.put("rival", two.get(1).id.toString());
        extra.put("rivalName", two.get(1).name);
        extra.put("targetFaction", Integer.toString(f));
        extra.put("targetRank", Integer.toString(a.rank + 1));
      }
      default -> {
        return null;
      }
    }
    var params = ctx.toParams();
    params.putAll(extra);
    params.put("grole", Integer.toString(d.role()));
    params.put("grank", Integer.toString(d.rank()));
    params.put("gchar", Dialogue.characterOf(d));
    var q = Quests.tryOffer(s, p, family, d.getUUID(), params, Quests.clock(s)).quest();
    // the generic PROTECT listens to raids on the player's home; a siege is judged here instead
    if (q != null && family.equals("defence")) for (var o : q.objectives) if (o.kind == Kind.PROTECT) o.key(SIEGE_KEY);
    return q;
  }

  private static int enemyClan(ServerPlayer p, Denizen d, Random rng) {
    var fit = new ArrayList<Integer>();
    int pact = Noctis.get(p, "path") - 1;
    for (int f = 0; f < WorldBrain.F; f++) {
      int bloc = WorldBrain.bloc(f);
      if (bloc != d.bloc() && bloc != pact) fit.add(Denizens.FACTIONS[f].clan());
    }
    return fit.isEmpty() ? (d.bloc() == 2 ? 1 : 3) : fit.get(rng.nextInt(fit.size()));
  }

  // ------------------------------------------------------------------ words

  private static int num(String s) {
    try {
      return Integer.parseInt(s);
    } catch (NumberFormatException e) {
      return 0;
    }
  }

  private static Component walker(Quest q) {
    if (q.faction < 0 || q.param("nrole").isEmpty()) return T.k("noctis.quest.fam.walker", "your companion");
    var f = Denizens.FACTIONS[q.faction];
    return T.k("noctis.ui.denizen_name", "%s %s", T.tr(Denizens.rankTitle(f, Math.clamp(num(q.param("nrank")), 1, 5))), T.tr(Denizens.roleTitle(f, Math.clamp(num(q.param("nrole")), 0, 4))));
  }

  private static Component destination(Quest q) {
    var site = q.param("destSite");
    if (!site.isEmpty()) return PlaceNames.in("art", site, num(q.param("x")), num(q.param("z")));
    return T.k("noctis.quest.fam.ground", "the ground around %s, %s", q.param("x"), q.param("z"));
  }

  /** The destination as a slot of a dialogue line, with the article Portuguese contracts ("ao Castelo Vharndale"). */
  private static Component destinationText(Quest q) {
    var site = q.param("destSite");
    return site.isEmpty() ? destination(q) : PlaceNames.textLabel(site, num(q.param("x")), num(q.param("z")));
  }

  /** Slot values that differ from what {@link DialogueQuests#slots} fills in by itself. */
  static void slots(Quest q, Map<String, Component> m) {
    if (!q.template.equals("escort")) return;
    m.put("npc", walker(q));
    m.put("place", destinationText(q));
  }

  /** The line of one objective of these families, or null to let DialogueQuests write it. */
  static Component describe(Quest q, Objective o) {
    if (!owns(q.template)) return null;
    return switch (q.template + ":" + o.kind) {
      case "escort:ESCORT" -> T.k("noctis.quest.fam.obj.escort", "Walk %s to %s (%s, %s). Right-click them to make them wait", walker(q), destination(q), o.x(), o.z());
      case "defence:PROTECT" -> siegeLine(q);
      case "masquerade:TALK_TO" -> T.k("noctis.quest.fam.obj.witness", "Find the witness, %s, and speak with them", q.param("npcName"));
      case "masquerade:CHOOSE" -> T.k("noctis.quest.fam.obj.witness_choice", "Decide what becomes of the witness");
      case "rivalry:CHOOSE" -> T.k("noctis.quest.fam.obj.side", "Tell %s which side you take on %s", DialogueQuests.giver(q), q.param("targetName"));
      case "rivalry:SABOTAGE" -> T.k("noctis.quest.fam.obj.letters", "Leave the sealed letters near %s, %s (use paper on the ground there)", o.x(), o.z());
      case "succession:CHOOSE" -> T.k("noctis.quest.fam.obj.pick", "Tell %s whom you back: %s or %s", DialogueQuests.giver(q), q.param("targetName"), q.param("rivalName"));
      default -> null;
    };
  }

  private static Component siegeLine(Quest q) {
    var wave = q.param("wave");
    if (wave.isEmpty()) return T.k("noctis.quest.fam.obj.siege_wait", "Be at %s, %s after dark and hold against three waves", q.param("sx"), q.param("sz"));
    if (wave.equals("0")) return T.k("noctis.quest.fam.obj.siege_soon", "They are coming. Stay near %s, %s", q.param("sx"), q.param("sz"));
    return T.k("noctis.quest.fam.obj.siege", "Hold the walls: wave %s of %s", wave, WAVES);
  }

  // ------------------------------------------------------------------ the choices made to the giver

  /** Adds the option that settles a choice objective to the giver's hub. */
  static void acts(ServerPlayer p, Denizen d, Objective o, Quest q, List<Dialogue.Act> acts) {
    if (o == null || o.kind != Kind.CHOOSE || q.state != State.ACTIVE) return;
    List<SceneTalk.Choice> choices;
    Component line;
    if (q.template.equals("rivalry")) {
      line = T.k("noctis.quest.fam.rivalry.ask", "There is one seat above %s, and more than one person who wants it. Whatever you decide, a packet of letters will do the work. Do the letters praise %s, or ruin %s?", q.param("targetName"), q.param("targetName"), q.param("targetName"));
      choices =
          List.of(
              new SceneTalk.Choice(T.k("noctis.quest.fam.rivalry.back", "Praise. I want %s to rise.", q.param("targetName")), () -> side(p, q, "back")),
              new SceneTalk.Choice(T.k("noctis.quest.fam.rivalry.ruin", "Ruin. I want %s brought low.", q.param("targetName")), () -> side(p, q, "ruin")));
    } else if (q.template.equals("succession")) {
      line = T.k("noctis.quest.fam.succession.ask", "The seat is empty and two can reach it: %s and %s. Your word will be carried into the room. Whose name do I carry?", q.param("targetName"), q.param("rivalName"));
      choices =
          List.of(
              new SceneTalk.Choice(T.k("noctis.quest.fam.succession.a", "Carry %s.", q.param("targetName")), () -> pick(p, q, "a")),
              new SceneTalk.Choice(T.k("noctis.quest.fam.succession.b", "Carry %s.", q.param("rivalName")), () -> pick(p, q, "b")),
              new SceneTalk.Choice(T.k("noctis.quest.fam.succession.none", "Carry nobody. Let them settle it."), () -> pick(p, q, "none")));
    } else return;
    var opt = new DialogueNet.Opt(T.k("noctis.quest.fam.decided", "I have made up my mind."), T.tr("Quest"), false, Component.empty(), 0);
    acts.add(new Dialogue.Act(opt, () -> true, null, () -> {
      Dialogue.SESSIONS.remove(p.getUUID());
      if (!SceneTalk.ask(p, d, d.getDisplayName(), line, choices)) DialogueNet.send(p, DialogueNet.View.close());
    }));
  }

  private static Component side(ServerPlayer p, Quest q, String side) {
    if (Quests.decide(p, q.id.toString(), "rivalry_side", side, Weight.MAJOR) != Quests.Decided.RECORDED) return T.k("noctis.quest.fam.already", "You have already given your answer.");
    q.param("side", side);
    var letters = new ItemStack(Items.PAPER);
    letters.set(DataComponents.CUSTOM_NAME, T.k("noctis.quest.fam.letters", "Sealed Letters"));
    Quests.give(p, letters);
    Quests.dirty(Quests.server(p));
    Journals.changed(p);
    return T.k("noctis.quest.fam.rivalry.go", "Then take these. Leave them on the ground near %s, %s, where the right servant walks every night, and come back to me.", q.param("x"), q.param("z"));
  }

  private static Component pick(ServerPlayer p, Quest q, String who) {
    var s = Quests.server(p);
    var b = Quests.book(s, p);
    for (var flag : List.of("backed_a", "backed_b", "backed_elda", "backed_marta")) b.flags.remove(flag);
    var tokens = who.equals("none") ? List.of("flag:backed_none") : List.of("flag:backed_" + who, "ripple:3d:succession_resolves");
    if (Quests.decide(p, q.id.toString(), "succession_pick", who, Weight.MAJOR, Quests.Fx.parse(tokens)) != Quests.Decided.RECORDED)
      return T.k("noctis.quest.fam.already", "You have already given your answer.");
    Journals.changed(p);
    return who.equals("none")
        ? T.k("noctis.quest.fam.succession.neutral", "Clean hands. They will notice, and so will whoever wins.")
        : T.k("noctis.quest.fam.succession.done", "It will be in the room before you are down the stairs. Give it three days.");
  }

  // ------------------------------------------------------------------ the witness, and a companion told to wait

  static void interact(PlayerInteractEvent.EntityInteract e) {
    if (e.getHand() != InteractionHand.MAIN_HAND || !(e.getEntity() instanceof ServerPlayer p) || !(e.getTarget() instanceof LivingEntity t) || !Quests.enabled()) return;
    if (use(p, t)) {
      e.setCancellationResult(InteractionResult.SUCCESS);
      e.setCanceled(true);
    }
  }

  /** What a right-click on this creature means to one of these quests. Returns whether it was taken. */
  static boolean use(ServerPlayer p, LivingEntity t) {
    var b = Quests.peek(p);
    if (b == null || b.quests.isEmpty()) return false;
    var id = t.getUUID().toString();
    for (var q : b.quests) {
      if (q.state != State.ACTIVE || !owns(q.template)) continue;
      for (var o : q.objectives) {
        if (!o.npc.equals(id)) continue;
        if (q.template.equals("masquerade") && !p.isShiftKeyDown() && !has(q, Kind.CHOOSE, true)) return confront(p, q, t);
        if (q.template.equals("escort") && t instanceof Denizen d && !d.getPersistentData().getStringOr(ESCORT_TAG, "").isEmpty()) {
          boolean wait = !d.getPersistentData().getBooleanOr(WAIT_TAG, false);
          d.getPersistentData().putBoolean(WAIT_TAG, wait);
          p.sendOverlayMessage(wait ? T.k("noctis.quest.fam.escort.waits", "%s will wait here.", walker(q)) : T.k("noctis.quest.fam.escort.follows", "%s falls in behind you.", walker(q)));
          return true;
        }
      }
    }
    return false;
  }

  private static boolean has(Quest q, Kind kind, boolean done) {
    for (var o : q.objectives) if (o.kind == kind && o.done() == done) return true;
    return false;
  }

  static boolean confront(ServerPlayer p, Quest q, LivingEntity witness) {
    var sc = DialogueScripts.get("masquerade_witness");
    if (sc == null) return false;
    UUID qid = q.id, wid = witness.getUUID();
    return SceneTalk.open(p, sc, witness, witness.getDisplayName(), q.faction, (who, node) -> {
      if (node == null || node.equals("end")) return;
      var b = Quests.peek(who);
      var live = b == null ? null : b.find(qid);
      if (live == null || live.state != State.ACTIVE) return;
      Quests.talk(who, wid, "masquerade_witness");
      Quests.decide(who, qid.toString(), "masquerade_choice", node, Weight.MINOR);
      // only after the objectives are met: a witness who dies before that fails the quest
      if (node.equals("kill") && ((ServerLevel) who.level()).getEntity(wid) instanceof LivingEntity body) body.kill((ServerLevel) who.level());
      Journals.changed(who);
    });
  }

  // ------------------------------------------------------------------ the world, once a second

  static void tick(MinecraftServer s, ServerPlayer p, Book b, long now) {
    for (var q : b.quests) {
      if (!owns(q.template)) continue;
      switch (q.template) {
        case "escort" -> escort(s, p, q);
        case "defence" -> siege(s, p, q, now);
        case "masquerade" -> hint(p, q, now);
        case "rivalry" -> letters(s, p, q);
        default -> {}
      }
    }
  }

  private static void escort(MinecraftServer s, ServerPlayer p, Quest q) {
    if (q.state != State.ACTIVE && q.state != State.READY || !q.param("settled").isEmpty()) return;
    Objective o = null;
    for (var x : q.objectives) if (x.kind == Kind.ESCORT) o = x;
    if (o == null) return;
    var id = NemesisData.uuid(o.npc);
    var l = (ServerLevel) p.level();
    if (id == null || !(l.getEntity(id) instanceof Denizen d) || !d.isAlive()) return;
    var tag = d.getPersistentData();
    if (q.state == State.READY) {
      // arrived: this is where they live now
      tag.remove(ESCORT_TAG);
      tag.remove(WAIT_TAG);
      d.mind.post = d.mind.home = d.mind.target = d.blockPosition();
      d.mind.homeKind = 0;
      d.mind.settlement = null;
      q.param("settled", "1");
      Quests.dirty(s);
      return;
    }
    if (tag.getStringOr(ESCORT_TAG, "").isEmpty()) {
      tag.putString(ESCORT_TAG, p.getUUID() + "|" + q.id);
      p.sendOverlayMessage(T.k("noctis.quest.fam.escort.follows", "%s falls in behind you.", walker(q)));
    }
    if (!q.param("ambushed").isEmpty()) return;
    double dx = d.getX() - o.x(), dz = d.getZ() - o.z(), dist = Math.sqrt(dx * dx + dz * dz);
    if (q.param("span").isEmpty()) {
      q.param("span", Integer.toString((int) dist));
      Quests.dirty(s);
    } else if (dist < num(q.param("span")) * .5 && p.distanceToSqr(d) < 32 * 32 && l.getDifficulty() != Difficulty.PEACEFUL) {
      var rng = new Random(q.id.getLeastSignificantBits());
      var lair = Hunt.hidden(l, d.getBlockX(), d.getBlockZ(), 24, 36, rng);
      if (lair == null) return;
      q.param("ambushed", "1");
      Quests.dirty(s);
      int clan = p.getRandom().nextInt(3) + 1;
      if (clan == Noctis.get(p, "path")) clan = clan % 3 + 1;
      for (int i = 0; i < 2 + q.tier / 2; i++) {
        var at = ring(l, lair.getX(), lair.getZ(), 0, 4, rng);
        var m = at == null ? null : Clans.spawn(l, at, clan, i == 2 ? 1 : 0);
        if (m != null) m.setTarget(i % 2 == 0 ? p : d);
      }
      Noctis.say(p, T.k("noctis.quest.fam.escort.ambush", "§cSomebody did not want them to arrive."));
    }
  }

  private static BlockPos ring(ServerLevel l, int x, int z, int min, int max, Random rng) {
    for (int tries = 0; tries < 12; tries++) {
      double a = rng.nextDouble() * Math.PI * 2, r = min + rng.nextDouble() * (max - min);
      int px = x + (int) Math.round(Math.cos(a) * r), pz = z + (int) Math.round(Math.sin(a) * r);
      if (!l.hasChunkAt(new BlockPos(px, 0, pz))) continue;
      return new BlockPos(px, l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, px, pz), pz);
    }
    return null;
  }

  private static boolean dark(ServerLevel l) {
    if (darkOverride != null) return darkOverride;
    return l.dimension() != Level.OVERWORLD || !l.isBrightOutside();
  }

  private static void siege(MinecraftServer s, ServerPlayer p, Quest q, long now) {
    if (q.state != State.ACTIVE) {
      if (!q.state.live() && !q.param("foes").isEmpty()) {
        dismiss((ServerLevel) p.level(), q);
        Quests.dirty(s);
      }
      return;
    }
    Objective o = null;
    for (var x : q.objectives) if (x.kind == Kind.PROTECT && x.key.equals(SIEGE_KEY) && !x.done() && q.listens(x)) o = x;
    if (o == null) return;
    var l = (ServerLevel) p.level();
    int sx = num(q.param("sx")), sz = num(q.param("sz"));
    double dx = p.getX() - sx, dz = p.getZ() - sz, dist2 = dx * dx + dz * dz;
    boolean here = l.dimension().identifier().toString().equals(q.param("sdim"));
    var wave = q.param("wave");
    if (!here || dist2 > 96 * 96) {
      if (wave.isEmpty() || wave.equals("0") || !p.isAlive()) return;
      int away = num(q.param("away")) + 1;
      q.param("away", Integer.toString(away));
      if (away == 10) p.sendOverlayMessage(T.k("noctis.quest.fam.siege.back", "The walls need you. Go back."));
      if (away >= AWAY_LIMIT) {
        dismiss(l, q);
        Quests.fail(p, q, "abandoned");
      }
      Quests.dirty(s);
      return;
    }
    if (!q.param("away").isEmpty()) q.param("away", "");
    if (l.getDifficulty() == Difficulty.PEACEFUL) return;
    if (wave.isEmpty()) {
      if (dist2 > 64 * 64) return;
      if (!dark(l)) {
        if (now / 20 % 30 == 0) p.sendOverlayMessage(T.k("noctis.quest.fam.siege.dusk", "They will come after dark. Stay close."));
        return;
      }
      q.param("wave", "0");
      q.param("next", Long.toString(now + WARNING));
      Noctis.say(p, T.k("noctis.quest.fam.siege.horn", "§cA horn, far off and then less far. They will be at the walls in half a minute."));
      int clan = num(q.param("clan"));
      Sounds.to(p, "raid.horn." + (clan == 1 ? "vampire" : clan == 2 ? "wolf" : "hunter") + ".i2", 1f, 1f);
      Quests.dirty(s);
      return;
    }
    for (var id : foes(q)) if (l.getEntity(id) instanceof LivingEntity m && m.isAlive()) {
      q.param("next", "");
      return;
    }
    if (q.param("next").isEmpty()) {
      // the wave has just fallen: a breath before the next one
      q.param("foes", "");
      q.param("next", Long.toString(now + BREATH));
      Quests.dirty(s);
      return;
    }
    if (now < Long.parseLong(q.param("next"))) return;
    int done = num(wave);
    if (done >= WAVES) {
      o.progress = o.goal;
      q.refreshStage();
      if (q.ready(now)) Noctis.say(p, T.k("noctis.quest.ready", "§aQuest ready to turn in §7• %s", Quests.title(q)));
      Journals.changed(p);
      Quests.dirty(s);
      return;
    }
    var rng = new Random(q.id.getMostSignificantBits() ^ done);
    var out = new ArrayList<String>();
    int n = 2 + done + q.tier / 2;
    Entity giver = q.giver == null ? null : l.getEntity(q.giver);
    for (int i = 0; i < n; i++) {
      var at = Hunt.hidden(l, sx, sz, 24, 36, rng);
      if (at == null) at = ring(l, sx, sz, 28, 36, rng);
      var m = at == null ? null : Clans.spawn(l, at, num(q.param("clan")), i % 3 == 2 ? 1 : 0);
      if (m == null) continue;
      m.setTarget(i % 2 == 1 && giver instanceof LivingEntity g && g.isAlive() ? g : p);
      out.add(m.getUUID().toString());
    }
    if (out.isEmpty()) return;
    q.param("wave", Integer.toString(done + 1));
    q.param("foes", String.join(",", out));
    q.param("next", "");
    Noctis.say(p, T.k("noctis.quest.fam.siege.wave", "§cWave %s of %s.", done + 1, WAVES));
    Journals.changed(p);
    Quests.dirty(s);
  }

  static List<UUID> foes(Quest q) {
    var out = new ArrayList<UUID>();
    for (var id : q.param("foes").split(",")) {
      var u = id.isEmpty() ? null : NemesisData.uuid(id);
      if (u != null) out.add(u);
    }
    return out;
  }

  private static void dismiss(ServerLevel l, Quest q) {
    for (var id : foes(q)) {
      var e = l.getEntity(id);
      if (e != null) e.discard();
    }
    q.param("foes", "");
  }

  private static void hint(ServerPlayer p, Quest q, long now) {
    if (q.state != State.ACTIVE || now / 20 % 5 != 0) return;
    for (var o : q.objectives) {
      if (o.kind != Kind.TALK_TO || o.done()) continue;
      var id = NemesisData.uuid(o.npc);
      var e = id == null ? null : ((ServerLevel) p.level()).getEntity(id);
      if (e == null || !e.isAlive()) continue;
      int d = (int) Math.sqrt(p.distanceToSqr(e));
      if (d > 6 && d < 96) p.sendOverlayMessage(T.k("noctis.quest.fam.witness.near", "The witness is %s blocks away.", d));
    }
  }

  /** Once the letters are where they were meant to be, they do what they were written to do. */
  private static void letters(MinecraftServer s, ServerPlayer p, Quest q) {
    if (!q.state.live() || !q.param("applied").isEmpty() || q.param("side").isEmpty() || !has(q, Kind.SABOTAGE, true)) return;
    var data = Nemesis.data(s);
    var n = data.get(q.paramId("target"));
    if (n != null && n.state == NemesisData.State.ALIVE) {
      if (q.param("side").equals("back")) {
        Nemesis.gain(n, 80);
        Nemesis.remember(n, Mem.FAVOUR, p.getUUID(), Nemesis.clock(data, Quests.clock(s)), p.blockPosition().asLong());
        data.pend |= 1 << n.faction;
      } else {
        n.xp = Math.max(0, n.xp - 120);
        n.fear = Math.min(100, n.fear + 25);
      }
      data.setDirty();
    }
    q.param("applied", "1");
    Quests.dirty(s);
  }

  // ------------------------------------------------------------------ walking with the player

  /** Holds a resident at the heels of the player escorting it. Above the resident's own daily round, below fleeing from monsters. */
  static final class FollowGoal extends Goal {
    final Denizen d;
    int repath;

    FollowGoal(Denizen d) {
      this.d = d;
      setFlags(EnumSet.of(Flag.MOVE));
    }

    private ServerPlayer leader() {
      var tag = d.getPersistentData();
      var raw = tag.getStringOr(ESCORT_TAG, "");
      if (raw.isEmpty() || !(d.level() instanceof ServerLevel l)) return null;
      int bar = raw.indexOf('|');
      var player = bar < 0 ? null : NemesisData.uuid(raw.substring(0, bar));
      var quest = bar < 0 ? null : NemesisData.uuid(raw.substring(bar + 1));
      var b = player == null ? null : QuestData.of(l.getServer()).get(player);
      var q = b == null || quest == null ? null : b.find(quest);
      if (q == null || q.state != State.ACTIVE) {
        tag.remove(ESCORT_TAG);
        tag.remove(WAIT_TAG);
        return null;
      }
      return l.getPlayerByUUID(player) instanceof ServerPlayer p && p.isAlive() ? p : null;
    }

    @Override
    public boolean canUse() {
      return !d.getPersistentData().getStringOr(ESCORT_TAG, "").isEmpty() && leader() != null;
    }

    @Override
    public void stop() {
      d.getNavigation().stop();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
      return true;
    }

    @Override
    public void tick() {
      if (--repath > 0) return;
      repath = 10;
      var p = leader();
      if (p == null) return;
      d.getLookControl().setLookAt(p, 30, 30);
      double dist = d.distanceToSqr(p);
      if (d.getPersistentData().getBooleanOr(WAIT_TAG, false) || dist < 12) {
        d.getNavigation().stop();
        return;
      }
      if (dist > 400 && p.onGround() && d.randomTeleport(p.getX() + d.getRandom().nextInt(5) - 2, p.getY(), p.getZ() + d.getRandom().nextInt(5) - 2, false)) return;
      d.getNavigation().moveTo(p, dist > 100 ? .9 : .7);
    }
  }
}
