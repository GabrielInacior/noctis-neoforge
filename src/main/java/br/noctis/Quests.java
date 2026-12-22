package br.noctis;

import br.noctis.Quest.Kind;
import br.noctis.Quest.Objective;
import br.noctis.Quest.State;
import br.noctis.QuestData.Book;
import br.noctis.QuestData.Decision;
import br.noctis.QuestData.Ripple;
import br.noctis.QuestData.Weight;
import br.noctis.QuestTemplates.Context;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.brewing.PlayerBrewedPotionEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.ItemEntityPickupEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The quest engine (docs/DIALOGUE.md, phase D1). It owns the rules that the data classes ({@link Quest}, {@link QuestData}) do not:
 * the caps and the offers, who may be offered what ({@link QuestTemplates}), difficulty by tier and danger, the hooks that turn
 * the events of the world into objective progress, the rewards with their daily limit, the decisions log with its ripples and
 * the conscience axis, and what the world does to a quest while the player is away (a target killed elsewhere, a giver that
 * dies, a settlement that falls). Everything is server-thread only and idempotent: a transition that has already happened does
 * nothing, so a quest can never pay twice.
 *
 * <p>Hooks that are wired: kills, Nemesis deaths, item pickup, crafting, potions taken from a brewing stand, sabotage (use of an item on a
 * block), feeding, raids ({@link Raids#resolve}), the death and logout of the player, and a throttled tick (once a second) for places,
 * vigils, observation and escorts. Dialogue effects (talk, deliver, choose) are functions for phase D2 to call.
 */
final class Quests {
  private Quests() {}

  static final long DAY = Quest.DAY, WEEK = 7 * DAY;
  /** The tick of the engine: once a second, at an offset of its own. Settlements are looked at every fifth second. */
  static final int EVERY = 20, AT = 7, SLOW = 5;
  /**
   * The rewards of tools/quest_sim.py: a contract pays this share of the XP a level needs, by tier; quests may pay 20 percent of a level a
   * day; a repeat of one template inside a week pays half. A partial (the world finished it) pays half.
   */
  static final double[] SHARE = {0, .052, .060, .068, .032, .028};
  static final double DAILY_CAP = .20, REPEAT = .5, PARTIAL = .5;
  /** Silver ingots by tier (a guess, to be measured in game) and the factor a danger line gives to the XP. */
  static final int[] SILVER = {0, 2, 4, 6, 9, 12};
  static final double[] DANGER_PAY = {.9, 1.0, 1.15, 1.3};
  /** Abandoning costs this much esteem and keeps the template away for this long. */
  static final int ABANDON_ESTEEM = 2;
  static final long ABANDON_COOL = 2 * DAY;
  static final int MAX_DAYS_LOOK = 7;

  /** Tests set this to force the switch regardless of the config. */
  static Boolean enabledOverride;

  static boolean enabled() {
    return enabledOverride != null ? enabledOverride : Config.quests();
  }

  // ------------------------------------------------------------------ difficulty (docs/DIALOGUE.md section 4)

  /** The tier a Blood Level reaches: 1 + (level - 1) / 12, within 1 to 5. */
  static int tierForLevel(int level) {
    return Math.clamp(1 + (level - 1) / 12, 1, 5);
  }

  /** The highest tier a player may be offered: by level, capped by the pact stage plus two and, with a faction, by esteem (tier n needs 10 n - 20). */
  static int tierCap(int level, int stage, int esteem, boolean faction) {
    int t = Math.min(tierForLevel(level), stage + 2);
    if (faction) t = Math.min(t, Math.floorDiv(esteem + 20, 10));
    return Math.clamp(t, 1, 5);
  }

  static int maxTier(MinecraftServer s, ServerPlayer p, int faction) {
    int esteem = faction >= 0 ? WorldBrain.get(s).esteem(p.getUUID(), faction) : 0;
    return tierCap(Web.level(p), Noctis.stage(p), esteem, faction >= 0);
  }

  enum Danger {
    EASY,
    FAIR,
    HARD,
    DEADLY;

    Component text() {
      return switch (this) {
        case EASY -> T.k("noctis.quest.danger.easy", "Easy");
        case FAIR -> T.k("noctis.quest.danger.fair", "Fair");
        case HARD -> T.k("noctis.quest.danger.hard", "Hard");
        case DEADLY -> T.k("noctis.quest.danger.deadly", "Deadly");
      };
    }
  }

  /** How strong a character of a Blood Level is on the scale of {@link Nemesis#power}: a rank n Nemesis is about 40 n + 20. */
  static double playerPower(int level, double armor, double maxHealth) {
    return 40.0 * (1 + (Math.clamp(level, 1, 100) - 1) / 12.0) + 10 + Math.min(30, armor * 1.5) + Math.max(0, (maxHealth - 20) / 2);
  }

  /** The player's power from the level, the armour worn and the health. Mastery is not counted (phase D6). */
  static double playerPower(ServerPlayer p) {
    return playerPower(Web.level(p), p.getAttributeValue(Attributes.ARMOR), p.getMaxHealth());
  }

  /** The default power of a target of a tier. */
  static int defaultPower(int tier) {
    return 40 * Math.clamp(tier, 1, 5) + 20;
  }

  /** The danger line: how the target compares with the player. Under 0.8 easy, under 1.15 fair, under 1.4 hard, then deadly. */
  static Danger danger(double target, double player) {
    double r = target / Math.max(1, player);
    return r < .8 ? Danger.EASY : r < 1.15 ? Danger.FAIR : r < 1.4 ? Danger.HARD : Danger.DEADLY;
  }

  /** A quest is offered only when its target is within 0.6 to 1.4 of the player's power ("never trivial, never walled"). */
  static boolean reachable(double target, double player) {
    double r = target / Math.max(1, player);
    return r >= .6 && r <= 1.4;
  }

  /** The Blood Level at which a character is about as strong as the target (gear not counted). */
  static int recommendedLevel(double target) {
    return Math.clamp((int) Math.ceil(12 * (target - 10) / 40 - 11), 1, 100);
  }

  // ------------------------------------------------------------------ access

  static long clock(MinecraftServer s) {
    return s.overworld().getGameTime();
  }

  static MinecraftServer server(ServerPlayer p) {
    return p.level().getServer();
  }

  static Book book(MinecraftServer s, ServerPlayer p) {
    return QuestData.of(s).book(p.getUUID(), p.getPlainTextName(), clock(s));
  }

  /** The player's book if it exists (never makes one). */
  static Book peek(ServerPlayer p) {
    return QuestData.of(server(p)).get(p.getUUID());
  }

  static void dirty(MinecraftServer s) {
    QuestData.of(s).setDirty();
  }

  static Component title(Quest q) {
    var t = QuestTemplates.get(q.template);
    return t == null ? Component.literal(q.template) : t.title.apply(q);
  }

  // ------------------------------------------------------------------ offers

  record Offer(Quest quest, String why) {}

  /** The Quest of a template for a player, or null. The reason a quest was refused is in {@link #tryOffer}. */
  static Quest offer(ServerPlayer p, String template, UUID giver, Map<String, String> params) {
    var s = server(p);
    return tryOffer(s, p, template, giver, params, clock(s)).quest;
  }

  /**
   * Puts a quest on offer. Refused (with a reason code) when the engine is off, the template is unknown, the pact or the faction's bloc is
   * not one the template serves, the tier the player can be offered is below its range, the template is cooling down, the context lacks
   * what the family needs, or the same quest (same template and subject) is already open. At twelve offers the oldest lapses.
   */
  static Offer tryOffer(MinecraftServer s, ServerPlayer p, String template, UUID giver, Map<String, String> params, long now) {
    if (!enabled()) return new Offer(null, "off");
    var tpl = QuestTemplates.get(template);
    if (tpl == null) return new Offer(null, "unknown");
    var ctx = Context.of(params == null ? Map.of() : params);
    int path = Noctis.get(p, "path");
    if ((tpl.pacts & (1 << Math.clamp(path, 0, 3))) == 0) return new Offer(null, "pact");
    if (!tpl.allows(path, ctx.faction())) return new Offer(null, "bloc");
    var b = book(s, p);
    var cool = b.cool.get(tpl.id);
    if (cool != null && cool > now) return new Offer(null, "cool");
    int cap = maxTier(s, p, ctx.faction());
    int tier = Math.min(Math.min(ctx.tier() > 0 ? ctx.tier() : cap, cap), tpl.maxTier);
    if (tier < tpl.minTier) return new Offer(null, "tier");
    var objectives = tpl.build.apply(ctx, tier);
    if (objectives == null || objectives.isEmpty()) return new Offer(null, "ctx");
    String subject =
        ctx.nemesis() != null
            ? ctx.nemesis().toString()
            : ctx.npc() != null ? ctx.npc().toString() : ctx.settlement() != null ? ctx.settlement().toString() : ctx.hasPlace() ? ctx.dim() + "@" + ctx.x() + "," + ctx.z() : "";
    for (var o : b.quests) if (o.state.open() && o.template.equals(tpl.id) && o.param("subject").equals(subject)) return new Offer(null, "dup");
    while (b.count(State.OFFERED) >= QuestData.OFFERED) {
      Quest oldest = null;
      for (var o : b.quests) if (o.state == State.OFFERED && (oldest == null || o.offeredAt < oldest.offeredAt)) oldest = o;
      if (oldest == null || !oldest.withdraw(now, "crowded")) break;
      closed(b, oldest, now);
    }
    var q = new Quest();
    q.template = tpl.id;
    q.tier = tier;
    q.giver = giver;
    q.faction = ctx.faction();
    q.settlement = ctx.settlement();
    q.days = tpl.daysAt(tier);
    q.power = ctx.power() > 0 ? ctx.power() : defaultPower(tier);
    q.offeredAt = now;
    for (var o : objectives) if (q.objectives.size() < Quest.MAX_OBJECTIVES) q.objectives.add(o);
    var all = new LinkedHashMap<String, String>(ctx.toParams());
    if (params != null) all.putAll(params);
    for (var e : all.entrySet()) q.param(e.getKey(), e.getValue());
    q.param("subject", subject);
    q.param("tier", Integer.toString(tier));
    q.refreshStage();
    q.plan = plan(tpl, q, ctx, Web.level(p), playerPower(p));
    b.quests.add(q);
    b.trimFinished();
    dirty(s);
    return new Offer(q, "");
  }

  /** The reward plan, computed at the offer and shown before the quest is accepted. */
  static Quest.Plan plan(QuestTemplates.Template tpl, Quest q, Context ctx, int level, double player) {
    var plan = tpl.extras.apply(q, ctx);
    var d = danger(q.power, player);
    plan.xp = (int) Math.round(Web.need(level) * SHARE[q.tier] * tpl.xp * DANGER_PAY[d.ordinal()]);
    plan.silver = (int) Math.round(SILVER[q.tier] * tpl.silver);
    return plan;
  }

  /** The default context of a template for an operator's {@code offer} command: a target is a living Nemesis of the faction, a place is where the player stands. */
  static Context defaultContext(MinecraftServer s, ServerPlayer p, QuestTemplates.Template tpl) {
    int faction = -1;
    for (int f = 0; f < WorldBrain.F && faction < 0; f++) if (tpl.allows(Noctis.get(p, "path"), f) && WorldBrain.bloc(f) == Math.max(0, Noctis.get(p, "path") - 1) % 3) faction = f;
    if (faction < 0) for (int f = 0; f < WorldBrain.F && faction < 0; f++) if (tpl.allows(Noctis.get(p, "path"), f)) faction = f;
    var ctx = Context.NONE.faction(faction);
    var nd = Nemesis.data(s);
    if (faction >= 0) {
      Nemesis.ensureSeeded(nd, faction, Nemesis.clock(nd, clock(s)));
      NemesisData.Rec best = null, other = null;
      for (var n : nd.fac[faction]) if (n.state == NemesisData.State.ALIVE && n.rank >= 2) {
        if (best == null || n.rank < best.rank) best = n;
      }
      for (var n : nd.fac[faction]) if (n != best && best != null && n.state == NemesisData.State.ALIVE && n.rank == best.rank) other = n;
      if (best != null) ctx = ctx.nemesis(best.id, best.name).tier(0, (int) Nemesis.power(best));
      if (other != null) ctx = ctx.rival(other.id, other.name);
    }
    var pos = p.blockPosition();
    ctx = ctx.place(p.level().dimension().identifier().toString(), pos.getX(), pos.getY(), pos.getZ(), 12);
    ctx = ctx.npc(UUID.randomUUID(), "?");
    return ctx;
  }

  // ------------------------------------------------------------------ the state machine, with its caps and side effects

  /** Lines about a quest that ended; the player is told only when online. */
  private static void tell(MinecraftServer s, UUID who, Component line) {
    var p = s.getPlayerList().getPlayer(who);
    if (p != null && line != null) Noctis.say(p, line);
  }

  /** Done with a quest that reached a finished state: the cooldown of its template, the cap of fifty finished, a save. */
  private static void closed(Book b, Quest q, long now) {
    Hunt.dismiss(q);
    var tpl = QuestTemplates.get(q.template);
    if (q.state == State.COMPLETED && tpl != null) b.cool.put(q.template, now + tpl.cooldown * DAY);
    if (q.state == State.ABANDONED) b.cool.put(q.template, now + ABANDON_COOL);
    while (b.cool.size() > QuestData.MEMO) b.cool.remove(b.cool.keySet().iterator().next());
    b.trimFinished();
  }

  /** OFFERED to ACTIVE. Refused at five live quests or when the offer has lapsed. Closes the quests of the same exclusive thread. */
  static boolean accept(ServerPlayer p, Quest q) {
    var s = server(p);
    var b = peek(p);
    long now = clock(s);
    if (b == null || !b.quests.contains(q) || q.state != State.OFFERED) return false;
    if (q.lapseOffer(now)) {
      closed(b, q, now);
      dirty(s);
      return false;
    }
    if (b.live() >= QuestData.ACTIVE) {
      Noctis.say(p, T.k("noctis.quest.full", "§7You carry as many quests as you can: finish or abandon one first."));
      return false;
    }
    if (!q.accept(now)) return false;
    Sounds.to(p, "quest.accepted.t" + Math.clamp(q.tier, 1, 5), .8f, 1);
    closeRivals(s, b, q, now);
    Noctis.say(p, T.k("noctis.quest.accepted", "§6Quest accepted §7• %s", title(q)));
    if (q.state == State.READY && q.giver == null) turnIn(p, q);
    dirty(s);
    return true;
  }

  /** The other quests of an exclusive thread (the same {@code exclusive} param) are closed: offers withdrawn, live ones failed, with a line. */
  static void closeRivals(MinecraftServer s, Book b, Quest chosen, long now) {
    String group = chosen.param("exclusive");
    if (group.isEmpty()) return;
    for (var o : new ArrayList<>(b.quests)) {
      if (o == chosen || !o.state.open() || !o.param("exclusive").equals(group)) continue;
      boolean changed = o.state == State.OFFERED ? o.withdraw(now, "closed") : o.fail(now, "closed", true);
      if (changed) {
        closed(b, o, now);
        tell(s, b.id, resolvedLine(o));
      }
    }
    dirty(s);
  }

  /** OFFERED to EXPIRED: the player declined. */
  static boolean decline(ServerPlayer p, Quest q) {
    var s = server(p);
    var b = peek(p);
    if (b == null || !b.quests.contains(q) || !q.decline(clock(s))) return false;
    closed(b, q, clock(s));
    dirty(s);
    return true;
  }

  /** ACTIVE or READY to ABANDONED: esteem with the faction falls by two and the template rests two days. */
  static boolean abandon(ServerPlayer p, Quest q) {
    var s = server(p);
    var b = peek(p);
    long now = clock(s);
    if (b == null || !b.quests.contains(q) || !q.abandon(now)) return false;
    if (q.faction >= 0) WorldBrain.get(s).adjustEsteem(p.getUUID(), p.getPlainTextName(), q.faction, -ABANDON_ESTEEM, now);
    closed(b, q, now);
    Noctis.say(p, resolvedLine(q));
    dirty(s);
    return true;
  }

  /** ACTIVE or READY to FAILED (an operator, or a rule of the family). */
  static boolean fail(ServerPlayer p, Quest q, String why) {
    var s = server(p);
    var b = peek(p);
    long now = clock(s);
    if (b == null || !b.quests.contains(q) || !q.fail(now, why, false)) return false;
    closed(b, q, now);
    Sounds.to(p, "quest.failed.t" + Math.clamp(q.tier, 1, 5), .8f, 1);
    Noctis.say(p, resolvedLine(q));
    dirty(s);
    return true;
  }

  /**
   * READY to COMPLETED: the turn-in. Items that the quest asked the player to keep (a relic) must still be held: if they are gone the quest
   * goes back to ACTIVE with the progress it can still show, and nothing is paid. Pays once; a second call changes nothing.
   */
  static boolean turnIn(ServerPlayer p, Quest q) {
    var s = server(p);
    var b = peek(p);
    long now = clock(s);
    if (b == null || !b.quests.contains(q) || q.state != State.READY) return false;
    for (var o : q.objectives) {
      if (o.kind != Kind.FETCH_ITEM || !o.consume) continue;
      int held = count(p, o.key);
      if (held < o.goal) {
        o.progress = Math.min(o.progress, held);
        q.reopen();
        Noctis.say(p, T.k("noctis.quest.missing", "§c%s: you no longer carry what it asks for.", title(q)));
        dirty(s);
        return false;
      }
    }
    for (var o : q.objectives) if (o.kind == Kind.FETCH_ITEM && o.consume) take(p, o.key, o.goal);
    if (!q.turnIn(now)) return false;
    closed(b, q, now);
    settle(s, p, b, q, now);
    dirty(s);
    return true;
  }

  /** An operator's completion: every objective is filled and the quest pays in full. */
  static boolean complete(ServerPlayer p, Quest q) {
    var s = server(p);
    var b = peek(p);
    long now = clock(s);
    if (b == null || !b.quests.contains(q) || !q.force(now)) return false;
    closed(b, q, now);
    settle(s, p, b, q, now);
    dirty(s);
    return true;
  }

  // ------------------------------------------------------------------ rewards

  /** The cap on the XP quests pay in one day, for a level. */
  static int dailyCap(int level) {
    return (int) Math.round(Web.need(level) * DAILY_CAP * Config.questXp());
  }

  record Paid(int xp, int wanted, int silver, boolean repeat, boolean capped, int items) {}

  /**
   * Pays a completed quest once. The XP is the plan's, halved for a partial result, halved again when this template paid in the last
   * week, and cut to what is left of the day's limit; silver and items go to the inventory and, when it is full, to the ground at the
   * player's feet. Esteem and grudge go through the brain, an art is taught or given as a scroll, unlocks become flags, a boost is added to
   * the settlement's stores. Returns what was paid (null when there was nothing to pay).
   */
  static Paid settle(MinecraftServer s, ServerPlayer p, Book b, Quest q, long now) {
    if (q.state != State.COMPLETED || q.paid) return null;
    q.paid = true;
    Sounds.to(p, "quest.complete.t" + Math.clamp(q.tier, 1, 5), .9f, 1);
    double f = q.partial ? PARTIAL : 1.0;
    var plan = q.plan;
    int level = Web.level(p);
    int want = (int) Math.round(plan.xp * f);
    var last = b.lastDone.get(q.template);
    boolean repeat = last != null && now - last < WEEK;
    if (repeat) want = (int) Math.round(want * REPEAT);
    long day = now / DAY;
    if (b.xpDay != day) {
      b.xpDay = day;
      b.xpToday = 0;
    }
    int paid = 0;
    if (Noctis.get(p, "path") != 0) {
      paid = Math.clamp(Math.min(want, dailyCap(level) - b.xpToday), 0, want);
      b.xpToday += paid;
      if (paid > 0) Web.gainXp(p, paid);
    }
    b.lastDone.put(q.template, now);
    while (b.lastDone.size() > QuestData.MEMO) b.lastDone.remove(b.lastDone.keySet().iterator().next());
    boolean capped = paid < want;
    var brain = WorldBrain.get(s);
    for (var e : plan.esteem) {
      int d = (int) Math.round(e[1] * f);
      if (d != 0) brain.adjustEsteem(p.getUUID(), p.getPlainTextName(), e[0], d, now);
    }
    for (var g : plan.grudge) {
      int d = (int) Math.round(g[1] * f);
      if (d != 0) brain.shiftGrudge(p.getUUID(), p.getPlainTextName(), g[0], d, now);
    }
    int given = 0;
    int silver = (int) Math.round(plan.silver * f);
    if (silver > 0) {
      give(p, new ItemStack(itemOf(QuestTemplates.SILVER), silver));
      given++;
    }
    if (!q.partial) {
      for (var spec : plan.items) {
        int star = spec.lastIndexOf('*');
        var item = itemOf(star < 0 ? spec : spec.substring(0, star));
        int n = star < 0 ? 1 : parse(spec.substring(star + 1), 1);
        if (item != Items.AIR && n > 0) {
          give(p, new ItemStack(item, n));
          given++;
        }
      }
      if (!plan.art.isEmpty()) teach(p, b, plan.art);
      for (var u : plan.unlocks) if (b.flags.size() < QuestData.FLAGS) b.flags.add(Quest.clip("unlock:" + u));
    }
    if (plan.boost > 0 && q.settlement != null) {
      var st = brain.settlements.get(q.settlement);
      if (st != null && st.state != WorldBrain.SState.FALLEN.ordinal()) {
        st.supplies = Math.min(100, st.supplies + (int) Math.round(plan.boost * f));
        brain.setDirty();
      }
    }
    var paidInfo = new Paid(paid, want, silver, repeat, capped, given);
    if (q.partial) Noctis.say(p, resolvedLine(q));
    else Noctis.say(p, T.k("noctis.quest.done", "§6Quest complete §7• %s §7• +%s Blood XP", title(q), paid));
    if (repeat) Noctis.say(p, T.k("noctis.quest.repeat", "§7You did this recently: it pays half."));
    if (capped && want > 0) Noctis.say(p, T.k("noctis.quest.capped", "§7The experience quests pay in a day is spent; more comes tomorrow."));
    return paidInfo;
  }

  /** Pays the quests that completed while their player was away. */
  static int claim(MinecraftServer s, ServerPlayer p, Book b, long now) {
    int n = 0;
    for (var q : new ArrayList<>(b.quests)) if (q.state == State.COMPLETED && !q.paid) {
      settle(s, p, b, q, now);
      n++;
    }
    if (n > 0) dirty(s);
    return n;
  }

  private static int parse(String s, int def) {
    try {
      return Integer.parseInt(s);
    } catch (NumberFormatException e) {
      return def;
    }
  }

  static Item itemOf(String id) {
    try {
      return BuiltInRegistries.ITEM.getValue(Identifier.parse(id));
    } catch (RuntimeException e) {
      return Items.AIR;
    }
  }

  static String idOf(ItemStack st) {
    return BuiltInRegistries.ITEM.getKey(st.getItem()).toString();
  }

  /** Into the inventory, and what does not fit onto the ground at the player's feet: a reward is never lost. */
  static void give(ServerPlayer p, ItemStack stack) {
    if (stack.isEmpty()) return;
    p.getInventory().add(stack);
    if (!stack.isEmpty()) p.drop(stack, false);
  }

  /** Not an item: "noctis:silver" in a script or a quest means pennies from the wallet (docs/TRADE.md). */
  static final String MONEY = "noctis:silver";

  static int count(ServerPlayer p, String key) {
    if (norm(key).equals(MONEY)) return (int) Math.min(Coins.wallet(p), Integer.MAX_VALUE);
    int n = 0;
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) {
      var st = inv.getItem(i);
      if (!st.isEmpty() && idOf(st).equals(norm(key))) n += st.getCount();
    }
    return n;
  }

  /** Takes up to n of an item from the inventory (not from a creative player). Returns how many. */
  static int take(ServerPlayer p, String key, int n) {
    if (p.isCreative()) return n;
    if (norm(key).equals(MONEY)) return Coins.pay(p, n) ? n : 0;
    int left = n;
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize() && left > 0; i++) {
      var st = inv.getItem(i);
      if (st.isEmpty() || !idOf(st).equals(norm(key))) continue;
      int k = Math.min(left, st.getCount());
      st.shrink(k);
      left -= k;
    }
    return n - left;
  }

  static String norm(String key) {
    return key.indexOf(':') < 0 ? "minecraft:" + key : key;
  }

  /** Teaches an art of another bloodline (the rank rule of Lessons applies), or gives its scroll when the player is not ready yet. */
  static void teach(ServerPlayer p, Book b, String id) {
    int i = Arts.index(id);
    if (i < 0) return;
    var a = Arts.ALL.get(i);
    if (Lessons.knows(p, a)) return;
    // An art of the student's own blood is simply learned (no Blood Web point); there is nothing foreign about it.
    if (Lessons.native_(p, a)) {
      if (a.kind() == Arts.Kind.FORM || Arts.unlocked(p, a)) return;
    } else if (!Lessons.teachable(a)) return;
    else if (Lessons.refusal(p, a, 99) != null) {
      give(p, Lessons.scroll(a));
      Noctis.say(p, T.tr("§6You are not ready for %s yet. It was written down for you: read the scroll when you are.", a.title()));
      return;
    }
    Lessons.learn(p, a);
    Noctis.say(p, T.k("noctis.quest.taught", "§6You have been taught %s.", a.title()));
  }

  /** Pays the arts that were promised before scrolls existed and recorded as {@code art_owed:<id>} flags. */
  static int payOwed(ServerPlayer p, Book b) {
    int n = 0;
    for (var flag : new ArrayList<>(b.flags)) if (flag.startsWith("art_owed:")) {
      b.flags.remove(flag);
      teach(p, b, flag.substring(9));
      n++;
    }
    if (n > 0) dirty(server(p));
    return n;
  }

  // ------------------------------------------------------------------ progress

  private interface Act {
    int apply(Quest q, Objective o);
  }

  /** Runs an action on every objective of a kind that listens, in every active quest of the player; the action returns the progress it earns. */
  private static void each(ServerPlayer p, Kind kind, Act act) {
    var b = peek(p);
    if (b == null || b.quests.isEmpty()) return;
    var s = server(p);
    long now = clock(s);
    for (var q : new ArrayList<>(b.quests)) {
      if (q.state != State.ACTIVE) continue;
      var hear = new ArrayList<Objective>();
      for (var o : q.objectives) if (o.kind == kind && q.listens(o)) hear.add(o);
      for (var o : hear) {
        int by = act.apply(q, o);
        if (by > 0) progress(s, p, b, q, o, by, now);
      }
    }
  }

  /** Adds progress to an objective, tells the player, and moves the quest to READY (and through the turn-in when nobody gave it). */
  static void progress(MinecraftServer s, ServerPlayer p, Book b, Quest q, Objective o, int by, long now) {
    if (!q.bump(o, by)) return;
    if (p != null && !o.done()) Sounds.questProgress(p, q.tier);
    if (p != null && !o.done()) p.sendOverlayMessage(T.k("noctis.quest.progress", "%s §7• %s/%s", describe(q, o), o.progress, o.goal));
    if (q.ready(now) && p != null) {
      Noctis.say(p, q.giver == null ? T.k("noctis.quest.ready_now", "§aQuest done §7• %s", title(q)) : T.k("noctis.quest.ready", "§aQuest ready to turn in §7• %s", title(q)));
      if (q.giver == null) turnIn(p, q);
    }
    dirty(s);
  }

  private static boolean matches(String key, ItemStack st) {
    return key.isEmpty() || idOf(st).equals(norm(key));
  }

  private static boolean inPlace(Objective o, ServerLevel l, double x, double y, double z) {
    if (o.radius <= 0) return true;
    if (!o.dim.isEmpty() && !o.dim.equals(l.dimension().identifier().toString())) return false;
    double dx = x - o.x(), dz = z - o.z(), dy = y - o.y();
    double r = o.radius;
    return dx * dx + dz * dz <= r * r && (o.y() == 0 || Math.abs(dy) <= Math.max(r, 24));
  }

  private static boolean mobMatches(String key, Entity e) {
    if (key.isEmpty()) return true;
    if (key.startsWith("faction:")) return Nemesis.factionOf(e) == parse(key.substring(8), -2);
    if (key.startsWith("#")) {
      try {
        return BuiltInRegistries.ENTITY_TYPE.wrapAsHolder(e.getType()).is(TagKey.create(Registries.ENTITY_TYPE, Identifier.parse(key.substring(1))));
      } catch (RuntimeException ex) {
        return false;
      }
    }
    return BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString().equals(norm(key));
  }

  /** A player killed something: KILL_MOB objectives count it (in the place the objective names, if any). */
  static void onKill(ServerPlayer p, LivingEntity dead) {
    if (!enabled()) return;
    each(p, Kind.KILL_MOB, (q, o) -> mobMatches(o.key, dead) && (Hunt.member(dead, q) || inPlace(o, (ServerLevel) dead.level(), dead.getX(), dead.getY(), dead.getZ())) ? 1 : 0);
  }

  /** A player fed on a victim (Feeding). */
  static void onFeed(ServerPlayer p, LivingEntity victim) {
    if (!enabled()) return;
    each(p, Kind.FEED, (q, o) -> mobMatches(o.key, victim) ? 1 : 0);
  }

  static void onCraft(ServerPlayer p, ItemStack made) {
    if (!enabled() || made.isEmpty()) return;
    each(p, Kind.CRAFT, (q, o) -> matches(o.key, made) ? made.getCount() : 0);
  }

  // TODO BREW matches the item id only: PlayerBrewedPotionEvent does not say which player loaded the stand, and potion contents are not compared.
  static void onBrew(ServerPlayer p, ItemStack potion) {
    if (!enabled() || potion.isEmpty()) return;
    each(p, Kind.BREW, (q, o) -> matches(o.key, potion) ? Math.max(1, potion.getCount()) : 0);
  }

  // TODO FETCH_ITEM cannot tell structure loot from an item the player dropped and picked up again; a consuming objective is rechecked at turn-in.
  /** The player picked up n of an item. FETCH_ITEM counts it (near the place the objective names, if any). */
  static void onPickup(ServerPlayer p, ItemStack picked, int n) {
    if (!enabled() || n <= 0 || picked.isEmpty()) return;
    each(p, Kind.FETCH_ITEM, (q, o) -> matches(o.key, picked) && inPlace(o, (ServerLevel) p.level(), p.getX(), p.getY(), p.getZ()) ? n : 0);
  }

  /** The player used an item on a block: SABOTAGE objectives with that item, near their place, take one of it. */
  static void onUse(ServerPlayer p, ItemStack held, net.minecraft.core.BlockPos at) {
    if (!enabled() || held.isEmpty()) return;
    each(
        p,
        Kind.SABOTAGE,
        (q, o) -> {
          if (!matches(o.key, held) || !inPlace(o, (ServerLevel) p.level(), at.getX(), at.getY(), at.getZ())) return 0;
          if (!p.isCreative()) held.shrink(1);
          return 1;
        });
  }

  // talk, deliver and decide are called by the dialogue runtime (Dialogue).
  /** Phase D2 calls this when a dialogue node of an NPC is reached: TALK_TO objectives of that NPC (and node, when the objective names one). */
  static void talk(ServerPlayer p, UUID npc, String node) {
    if (!enabled()) return;
    each(p, Kind.TALK_TO, (q, o) -> (o.npc.isEmpty() || o.npc.equals(npc == null ? "" : npc.toString())) && (o.key.isEmpty() || o.key.equals(node)) ? 1 : 0);
  }

  /**
   * Phase D2 calls this on the "hand it over" node: the items of every DELIVER_ITEM objective that waits for this NPC are taken from the
   * inventory, as many as the player has (a delivery may come in parts) and as the objective still needs. Returns how many were handed over.
   */
  static int deliver(ServerPlayer p, UUID npc) {
    if (!enabled()) return 0;
    int[] total = {0};
    each(
        p,
        Kind.DELIVER_ITEM,
        (q, o) -> {
          if (!o.npc.isEmpty() && !o.npc.equals(npc == null ? "" : npc.toString())) return 0;
          int n = take(p, o.key, Math.min(o.goal - o.progress, count(p, o.key)));
          total[0] += n;
          return n;
        });
    if (total[0] == 0) Noctis.say(p, T.k("noctis.quest.nothing", "§7You have nothing they asked for."));
    return total[0];
  }

  /** A Nemesis died (how: 1 a player, 2 a raid, 3 a duel, 4 an operator; {@code by} is a name for a player). Queued by the Nemesis engine and settled in the next tick. */
  record Dead(UUID id, int how, String by) {}

  static final ArrayDeque<Dead> DEAD = new ArrayDeque<>();

  /** The hook the Nemesis engine calls from {@link Nemesis#kill}: cheap, never throws, bounded. */
  static void nemesisDied(UUID id, int how, String by) {
    if (DEAD.size() < 256) DEAD.addLast(new Dead(id, how, by == null ? "" : by));
  }

  static void drain(MinecraftServer s) {
    while (!DEAD.isEmpty()) {
      var d = DEAD.pollFirst();
      UUID killer = null;
      if (d.how == 1 && !d.by.isEmpty()) {
        var k = s.getPlayerList().getPlayerByName(d.by);
        if (k != null) killer = k.getUUID();
      }
      try {
        onNemesisDead(s, d.id, killer, clock(s));
      } catch (RuntimeException e) {
        org.slf4j.LoggerFactory.getLogger("noctis").error("[Quests] Nemesis death", e);
      }
    }
  }

  // ------------------------------------------------------------------ the world resolves quests

  /**
   * A Nemesis died. A quest that asked for its death is satisfied when the player it belongs to did it (READY, to be turned in); when someone
   * else did, an active quest completes with partial credit (half pay, a line) and an offer is withdrawn. A quest that only mentions it as its
   * subject fails. Never throws for a damaged book.
   */
  static void onNemesisDead(MinecraftServer s, UUID nemesis, UUID killer, long now) {
    if (!enabled()) return;
    var data = QuestData.of(s);
    String id = nemesis.toString();
    boolean changed = false;
    for (var b : new ArrayList<>(data.books.values())) {
      for (var q : new ArrayList<>(b.quests)) {
        if (!q.state.open()) continue;
        Objective kill = null;
        for (var o : q.objectives) if (o.kind == Kind.KILL_NEMESIS && o.key.equals(id) && !o.done()) kill = o;
        boolean subject = kill == null && (id.equals(q.param("target")) || id.equals(q.param("rival")));
        if (kill == null && !subject) continue;
        changed = true;
        var p = s.getPlayerList().getPlayer(b.id);
        if (kill != null && killer != null && killer.equals(b.id) && q.state != State.OFFERED) {
          kill.progress = kill.goal;
          q.refreshStage();
          if (q.ready(now) && p != null) {
            Noctis.say(p, T.k("noctis.quest.ready", "§aQuest ready to turn in §7• %s", title(q)));
            if (q.giver == null) turnIn(p, q);
          }
        } else if (q.state == State.OFFERED) {
          if (q.withdraw(now, "target_dead")) closed(b, q, now);
          tell(s, b.id, resolvedLine(q));
        } else if (kill != null) {
          if (q.completePartial(now, "target_dead")) {
            closed(b, q, now);
            if (p != null) settle(s, p, b, q, now);
            else tell(s, b.id, null);
          }
        } else if (q.fail(now, "target_dead", true)) {
          closed(b, q, now);
          tell(s, b.id, resolvedLine(q));
        }
      }
    }
    if (changed) dirty(s);
  }

  /**
   * An NPC died. The quest it gave is closed (an offer withdrawn, an active quest failed, a finished one paid at half: the work was done),
   * and so is any quest whose objective depends on that NPC (a delivery, a talk, an escort).
   */
  static void onNpcDead(MinecraftServer s, UUID npc, long now) {
    if (!enabled() || npc == null) return;
    var data = QuestData.of(s);
    String id = npc.toString();
    // every death of the server comes through here: look first, allocate only when some quest is concerned
    if (!concernsAny(data, npc, id)) return;
    boolean changed = false;
    for (var b : new ArrayList<>(data.books.values())) {
      for (var q : new ArrayList<>(b.quests)) {
        if (!q.state.open()) continue;
        boolean giver = npc.equals(q.giver);
        boolean needs = false;
        for (var o : q.objectives) if (o.npc.equals(id) && !o.done()) needs = true;
        if (!giver && !needs) continue;
        changed = true;
        var p = s.getPlayerList().getPlayer(b.id);
        String why = needs ? "npc_dead" : "giver_dead";
        if (q.state == State.OFFERED) {
          if (q.withdraw(now, why)) closed(b, q, now);
        } else if (q.state == State.READY && giver && !needs) {
          if (q.completePartial(now, why)) {
            closed(b, q, now);
            if (p != null) settle(s, p, b, q, now);
          }
          continue;
        } else if (q.fail(now, why, true)) closed(b, q, now);
        tell(s, b.id, resolvedLine(q));
      }
    }
    if (changed) dirty(s);
  }

  private static boolean concernsAny(QuestData data, UUID npc, String id) {
    for (var b : data.books.values())
      for (var q : b.quests) {
        if (!q.state.open()) continue;
        if (npc.equals(q.giver)) return true;
        for (var o : q.objectives) if (!o.npc.isEmpty() && o.npc.equals(id) && !o.done()) return true;
      }
    return false;
  }

  /** A settlement fell. Its offers are withdrawn, its active quests fail, a quest that was ready is paid at half. */
  static void onSettlementFallen(MinecraftServer s, UUID settlement, long now) {
    if (!enabled() || settlement == null) return;
    var data = QuestData.of(s);
    boolean changed = false;
    for (var b : new ArrayList<>(data.books.values())) {
      for (var q : new ArrayList<>(b.quests)) {
        if (!q.state.open() || !settlement.equals(q.settlement)) continue;
        changed = true;
        var p = s.getPlayerList().getPlayer(b.id);
        if (q.state == State.OFFERED) {
          if (q.withdraw(now, "fallen")) closed(b, q, now);
        } else if (q.state == State.READY) {
          if (q.completePartial(now, "fallen")) {
            closed(b, q, now);
            if (p != null) settle(s, p, b, q, now);
          }
          continue;
        } else if (q.fail(now, "fallen", true)) closed(b, q, now);
        tell(s, b.id, resolvedLine(q));
      }
    }
    if (changed) dirty(s);
  }

  // TODO nothing calls onNpcReplaced: the brain and Denizens do not announce that a new body took an NPC's role.
  /** The brain moved an NPC's role to another body (a replaced giver): quests that named the old one name the new one. Returns how many changed. */
  static int onNpcReplaced(MinecraftServer s, UUID old, UUID now) {
    int n = 0;
    for (var b : QuestData.of(s).books.values())
      for (var q : b.quests) {
        if (!q.state.open()) continue;
        boolean hit = false;
        if (old.equals(q.giver)) {
          q.giver = now;
          hit = true;
        }
        for (var o : q.objectives) if (o.npc.equals(old.toString())) {
          o.npc = now.toString();
          hit = true;
        }
        if (hit) n++;
      }
    if (n > 0) dirty(s);
    return n;
  }

  /** A raid on the player's home ended: PROTECT objectives are met when the home held, the quest fails when it was overrun. */
  static void onRaid(MinecraftServer s, UUID player, int faction, Raids.Outcome outcome) {
    if (!enabled()) return;
    var b = QuestData.of(s).get(player);
    if (b == null) return;
    var p = s.getPlayerList().getPlayer(player);
    long now = clock(s);
    for (var q : new ArrayList<>(b.quests)) {
      if (q.state != State.ACTIVE) continue;
      for (var o : new ArrayList<>(q.objectives)) {
        if (o.kind != Kind.PROTECT || o.done() || !(o.key.isEmpty() || o.key.equals(Integer.toString(faction)))) continue;
        switch (outcome) {
          case REPELLED, TURNED_BACK, STALEMATE -> {
            if (q.listens(o)) progress(s, p, b, q, o, 1, now);
          }
          case BREACHED -> {
            if (q.fail(now, "raid_breached", true)) {
              closed(b, q, now);
              tell(s, b.id, resolvedLine(q));
            }
          }
          default -> {}
        }
        if (!q.state.live()) break;
      }
    }
    dirty(s);
  }

  /** The player died: survival objectives fail their quests, everything else keeps its progress. */
  static void onPlayerDeath(ServerPlayer p) {
    if (!enabled()) return;
    var b = peek(p);
    if (b == null) return;
    var s = server(p);
    long now = clock(s);
    for (var q : new ArrayList<>(b.quests)) {
      if (!q.state.live()) continue;
      boolean survive = false;
      for (var o : q.objectives) if (o.kind == Kind.SURVIVE && !o.done() && !o.optional) survive = true;
      if (survive && q.fail(now, "died", false)) {
        closed(b, q, now);
        Noctis.say(p, resolvedLine(q));
      }
    }
    dirty(s);
  }

  /** A vigil does not survive a logout: the seconds counted so far are lost. */
  static void onLogout(ServerPlayer p) {
    var b = peek(p);
    if (b == null) return;
    for (var q : b.quests) if (q.state == State.ACTIVE) for (var o : q.objectives) if (o.kind == Kind.SURVIVE && !o.done()) o.progress = 0;
    dirty(server(p));
  }

  /** The one line that tells the player how a quest ended. */
  static Component resolvedLine(Quest q) {
    var t = title(q);
    if (q.state == State.COMPLETED && q.partial) return T.k("noctis.quest.partial", "§e%s ended without you. The work counts for half.", t);
    return switch (q.state) {
      case FAILED ->
          switch (q.why) {
            case "died" -> T.k("noctis.quest.fail.died", "§c%s failed: you fell before it was done.", t);
            case "giver_dead" -> T.k("noctis.quest.fail.giver", "§c%s failed: the one who asked is dead.", t);
            case "npc_dead" -> T.k("noctis.quest.fail.npc", "§c%s failed: someone it depended on is dead.", t);
            case "target_dead" -> T.k("noctis.quest.fail.target", "§c%s failed: the one it concerned is dead.", t);
            case "fallen" -> T.k("noctis.quest.fail.fallen", "§c%s failed: the settlement has fallen.", t);
            case "raid_breached" -> T.k("noctis.quest.fail.raid", "§c%s failed: the home was overrun.", t);
            case "closed" -> T.k("noctis.quest.fail.closed", "§c%s is closed: you chose another road.", t);
            default -> T.k("noctis.quest.fail.other", "§c%s failed.", t);
          };
      case EXPIRED ->
          switch (q.why) {
            case "deadline" -> T.k("noctis.quest.expired.deadline", "§7%s expired: the time ran out.", t);
            case "declined" -> T.k("noctis.quest.expired.declined", "§7You declined %s.", t);
            default -> T.k("noctis.quest.expired.other", "§7%s is no longer on offer.", t);
          };
      case ABANDONED -> T.k("noctis.quest.abandoned", "§7You abandoned %s.", t);
      default -> t;
    };
  }

  // ------------------------------------------------------------------ text of objectives

  static Component subject(Quest q, Objective o) {
    return switch (o.kind) {
      case KILL_MOB, FEED ->
          o.key.isEmpty()
              ? T.k("noctis.quest.any", "anything")
              : o.key.startsWith("faction:")
                  ? Denizens.FACTIONS[Math.clamp(parse(o.key.substring(8), 0), 0, WorldBrain.F - 1)].title()
                  : o.key.startsWith("#") ? Component.literal(o.key.substring(1)) : BuiltInRegistries.ENTITY_TYPE.getValue(Identifier.parse(norm(o.key))).getDescription();
      case KILL_NEMESIS, OBSERVE -> Component.literal(q.param("targetName").isEmpty() ? o.key : q.param("targetName"));
      case DELIVER_ITEM, FETCH_ITEM, SABOTAGE, CRAFT, BREW -> o.key.isEmpty() ? T.k("noctis.quest.any", "anything") : new ItemStack(itemOf(norm(o.key))).getHoverName();
      case TALK_TO, ESCORT -> Component.literal(q.param("npcName").isEmpty() ? "?" : q.param("npcName"));
      default -> Component.literal(o.key);
    };
  }

  /** One line for the Journal and the list command: what an objective asks for. */
  static Component describe(Quest q, Objective o) {
    var what = subject(q, o);
    return switch (o.kind) {
      case KILL_MOB -> T.k("noctis.quest.obj.kill", "Slay %s", what);
      case KILL_NEMESIS -> T.k("noctis.quest.obj.nemesis", "Kill %s", what);
      case DELIVER_ITEM -> T.k("noctis.quest.obj.deliver", "Hand over %s", what);
      case FETCH_ITEM -> T.k("noctis.quest.obj.fetch", "Find %s", what);
      case REACH_PLACE -> T.k("noctis.quest.obj.reach", "Go to %s %s %s", o.x(), o.y(), o.z());
      case TALK_TO -> T.k("noctis.quest.obj.talk", "Speak with %s", what);
      case ESCORT -> T.k("noctis.quest.obj.escort", "Bring %s to %s %s %s", what, o.x(), o.y(), o.z());
      case PROTECT -> T.k("noctis.quest.obj.protect", "Hold your home against a raid");
      case SURVIVE -> T.k("noctis.quest.obj.survive", "Keep vigil at %s %s %s", o.x(), o.y(), o.z());
      case OBSERVE -> T.k("noctis.quest.obj.observe", "Watch %s", what);
      case SABOTAGE -> T.k("noctis.quest.obj.sabotage", "Use %s at %s %s %s", what, o.x(), o.y(), o.z());
      case FEED -> T.k("noctis.quest.obj.feed", "Feed on %s", what);
      case BREW -> T.k("noctis.quest.obj.brew", "Brew %s", what);
      case CRAFT -> T.k("noctis.quest.obj.craft", "Craft %s", what);
      case CHOOSE -> T.k("noctis.quest.obj.choose", "Make a choice");
    };
  }

  // ------------------------------------------------------------------ the tick

  /** What the tick cost since the server started: nanoseconds, ticks seen, the longest one. */
  static long statNanos, statTicks, statMax;

  static void resetStats() {
    statNanos = statTicks = statMax = 0;
  }

  /**
   * One second of one player's quests: what was paid while away, ripples that are due, offers that lapsed, deadlines that passed, and the
   * objectives that watch the world (a place, a vigil, a Nemesis in sight, an escort that arrived). Every fifth second also looks at the
   * settlements that quests name. Cheap when the player has nothing open: the first loop is the only work.
   */
  static void tickPlayer(MinecraftServer s, ServerPlayer p, Book b, long now, boolean slow) {
    if (slow && !b.flags.isEmpty()) payOwed(p, b);
    if (b.quests.isEmpty() && b.ripples.isEmpty()) return;
    if (!b.ripples.isEmpty()) QuestRipples.fireDue(s, p, b, now);
    boolean any = false;
    for (var q : new ArrayList<>(b.quests)) {
      switch (q.state) {
        case COMPLETED -> {
          if (!q.paid) {
            settle(s, p, b, q, now);
            dirty(s);
          }
        }
        case OFFERED -> {
          if (q.lapseOffer(now)) {
            closed(b, q, now);
            dirty(s);
          }
        }
        case ACTIVE, READY -> {
          if (q.lapseDeadline(now)) {
            if (q.faction >= 0) WorldBrain.get(s).adjustEsteem(p.getUUID(), p.getPlainTextName(), q.faction, -q.tier, now);
            closed(b, q, now);
            Sounds.to(p, "quest.failed.t" + Math.clamp(q.tier, 1, 5), .8f, 1);
            Noctis.say(p, resolvedLine(q));
            dirty(s);
          } else if (q.state == State.ACTIVE) {
            if (slow && q.settlement != null) {
              var st = WorldBrain.get(s).settlements.get(q.settlement);
              if (st != null && st.state == WorldBrain.SState.FALLEN.ordinal()) {
                onSettlementFallen(s, q.settlement, now);
                continue;
              }
            }
            any |= watch(s, p, b, q, now);
          }
        }
        default -> {}
      }
    }
  }

  /** The objectives that watch the world, one second of them. Returns whether any did. */
  private static boolean watch(MinecraftServer s, ServerPlayer p, Book b, Quest q, long now) {
    boolean any = false;
    for (var o : new ArrayList<>(q.objectives)) {
      if (!q.listens(o)) continue;
      switch (o.kind) {
        case REACH_PLACE -> {
          any = true;
          if (inPlace(o, p.level(), p.getX(), p.getY(), p.getZ())) progress(s, p, b, q, o, o.goal, now);
        }
        case SURVIVE -> {
          any = true;
          if (inPlace(o, p.level(), p.getX(), p.getY(), p.getZ())) progress(s, p, b, q, o, 1, now);
          else if (o.progress > 0) {
            o.progress = 0;
            dirty(s);
          }
        }
        // TODO ESCORT only detects the arrival (and the death) of the NPC: making it follow the player needs a goal in NpcBrain.
        case ESCORT -> {
          any = true;
          var id = NemesisData.uuid(o.npc);
          var npc = id == null ? null : p.level().getEntity(id);
          if (npc != null && npc.isAlive() && inPlace(o, p.level(), npc.getX(), npc.getY(), npc.getZ())) progress(s, p, b, q, o, o.goal, now);
        }
        case OBSERVE -> {
          any = true;
          if (o.key.isEmpty()) {
            if (inPlace(o, p.level(), p.getX(), p.getY(), p.getZ())) progress(s, p, b, q, o, 1, now);
          } else {
            var id = NemesisData.uuid(o.key);
            var nd = Nemesis.data(s);
            var rec = nd.get(id);
            if (rec != null && rec.entity != null && p.level().getEntity(rec.entity) instanceof LivingEntity body && body.isAlive() && p.distanceToSqr(body) < 48 * 48 && p.hasLineOfSight(body)) {
              progress(s, p, b, q, o, 1, now);
              if (o.done()) Nemesis.know(rec, p.getUUID(), Math.min(3, Math.max(1, rec.knowledge(p.getUUID()) + 1)));
            }
          }
        }
        default -> {}
      }
    }
    return any;
  }

  static void onTick(ServerTickEvent.Post e) {
    var s = e.getServer();
    if (!DEAD.isEmpty()) drain(s);
    if (!enabled()) return;
    long gt = clock(s);
    if (Math.floorMod(gt, EVERY) != AT) return;
    long t0 = System.nanoTime();
    var data = QuestData.of(s);
    if (!data.books.isEmpty()) {
      boolean slow = (gt / EVERY) % SLOW == 0;
      for (var p : s.getPlayerList().getPlayers()) {
        var b = data.get(p.getUUID());
        if (b == null) continue;
        try {
          tickPlayer(s, p, b, gt, slow);
        } catch (RuntimeException ex) {
          org.slf4j.LoggerFactory.getLogger("noctis").error("[Quests] tick", ex);
        }
      }
    }
    long dt = System.nanoTime() - t0;
    statTicks++;
    statNanos += dt;
    if (dt > statMax) statMax = dt;
  }

  // ------------------------------------------------------------------ decisions, flags, ripples, conscience

  enum Decided {
    RECORDED,
    DUPLICATE,
    UNKNOWN,
    OFF
  }

  /** What a decision does besides being recorded: the conscience, flags, esteem and grudge with a faction (-1 means the quest's), and ripples. */
  record Fx(int conscience, List<String> flags, List<String> unflags, int faction, int esteem, int grudge, List<Spec> ripples) {
    record Spec(double days, String id) {}

    static final Fx NONE = new Fx(0, List.of(), List.of(), -1, 0, 0, List.of());

    /** The effect strings of the dialogue scripts: conscience:+1, flag:x, unflag:x, esteem:+4, esteem:3:+4 (faction 3), grudge:+2, ripple:6d:id. */
    static Fx parse(List<String> tokens) {
      int conscience = 0, faction = -1, esteem = 0, grudge = 0;
      var flags = new ArrayList<String>();
      var unflags = new ArrayList<String>();
      var ripples = new ArrayList<Spec>();
      for (var t : tokens) {
        var parts = t.split(":");
        try {
          switch (parts[0]) {
            case "conscience" -> conscience += Integer.parseInt(parts[1].replace("+", ""));
            case "flag" -> flags.add(parts[1]);
            case "unflag" -> unflags.add(parts[1]);
            case "esteem" -> {
              if (parts.length > 2) faction = Integer.parseInt(parts[1]);
              esteem += Integer.parseInt(parts[parts.length - 1].replace("+", ""));
            }
            case "grudge" -> grudge += Integer.parseInt(parts[1].replace("+", ""));
            case "ripple" -> ripples.add(new Spec(Double.parseDouble(parts[1].replace("d", "")), parts[2]));
            default -> {}
          }
        } catch (RuntimeException e) {
          // a token that does not parse is ignored: a damaged script never throws into the world
        }
      }
      return new Fx(conscience, flags, unflags, faction, esteem, grudge, ripples);
    }
  }

  /** A defining decision cannot be undone, so the screen asks "This cannot be undone" before it sends it (the server accepts it either way: the confirmation is the UI's duty). */
  static boolean needsConfirmation(Weight w) {
    return w == Weight.DEFINING;
  }

  static Decided decide(ServerPlayer p, String questId, String node, String option, Weight weight) {
    return decide(p, questId, node, option, weight, Fx.NONE);
  }

  /**
   * Records a decision once. A minor decision lives in its quest only; a major or defining one goes into the log of the player (200, never
   * dropping an entry with a ripple pending). A repeat of the same node in the same quest is refused and has no effect; a defining decision is
   * refused when that node was ever decided, in any quest ("This cannot be undone": the confirmation is the screen's job). A CHOOSE objective
   * with this node is met. The effects (conscience, flags, esteem, grudge, ripples) apply only when the decision is recorded. A minor
   * decision outside a quest is stored nowhere, so it could be taken again and again: of its effects only the flags apply.
   */
  static Decided decide(ServerPlayer p, String questId, String node, String option, Weight weight, Fx fx) {
    if (!enabled()) return Decided.OFF;
    var s = server(p);
    long now = clock(s);
    var b = book(s, p);
    Quest q = null;
    if (questId != null) {
      q = b.find(questId);
      if (q == null) return Decided.UNKNOWN;
    }
    String qid = q == null ? "" : q.id.toString();
    long seq = 0;
    switch (weight) {
      case MINOR -> {
        if (q != null) {
          if (q.choices.contains(node + ":" + option) || q.choices.size() >= Quest.MAX_CHOICES) return Decided.DUPLICATE;
          q.choices.add(node + ":" + option);
        }
      }
      case MAJOR, DEFINING -> {
        if (weight == Weight.DEFINING ? b.decidedAnywhere(node) : b.decided(qid, node)) return Decided.DUPLICATE;
        var d = new Decision();
        d.seq = seq = ++b.seq;
        d.time = now;
        d.quest = qid;
        d.node = Quest.clip(node);
        d.option = Quest.clip(option);
        d.weight = weight;
        b.decisions.addLast(d);
        b.trimDecisions();
        if (q != null && q.choices.size() < Quest.MAX_CHOICES) q.choices.add(node + ":" + option);
      }
    }
    // a choice is an objective
    for (var o : q != null ? List.of(q) : new ArrayList<>(b.quests)) {
      if (o.state != State.ACTIVE) continue;
      var hear = new ArrayList<Objective>();
      for (var ob : o.objectives) if (ob.kind == Kind.CHOOSE && o.listens(ob) && (ob.key.equals(node) || ob.key.equals(node + ":" + option))) hear.add(ob);
      for (var ob : hear) progress(s, p, b, o, ob, 1, now);
    }
    if (weight == Weight.MINOR && q == null) fx = new Fx(0, fx.flags(), fx.unflags(), -1, 0, 0, List.of());
    apply(s, p, b, q, fx, seq, qid, now);
    dirty(s);
    return Decided.RECORDED;
  }

  /**
   * The effects of a minor dialogue option, in full. {@link #decide} keeps only the flags of a minor decision outside a quest because it
   * cannot tell a repeat; the dialogue runtime can (it remembers the options it has paid for) and calls this once per option.
   */
  static void applyOnce(ServerPlayer p, Fx fx) {
    if (!enabled()) return;
    var s = server(p);
    var b = book(s, p);
    apply(s, p, b, null, fx, 0, "", clock(s));
    dirty(s);
  }

  private static void apply(MinecraftServer s, ServerPlayer p, Book b, Quest q, Fx fx, long seq, String qid, long now) {
    if (fx.conscience() != 0) moveConscience(p, b, fx.conscience());
    for (var f : fx.flags()) setFlag(b, f);
    for (var f : fx.unflags()) b.flags.remove(f);
    int faction = fx.faction() >= 0 ? fx.faction() : q != null ? q.faction : -1;
    if (faction >= 0 && fx.esteem() != 0) WorldBrain.get(s).adjustEsteem(p.getUUID(), p.getPlainTextName(), faction, fx.esteem(), now);
    if (faction >= 0 && fx.grudge() != 0) WorldBrain.get(s).shiftGrudge(p.getUUID(), p.getPlainTextName(), faction, fx.grudge(), now);
    for (var r : fx.ripples()) scheduleRipple(b, now + Math.round(r.days() * DAY), r.id(), qid, seq);
  }

  /** The conscience axis moves here and nowhere else: one step per point, within -2 (Mercy) and +2 (Ruthless). */
  private static void moveConscience(ServerPlayer p, Book b, int delta) {
    int before = b.conscience;
    b.conscience = Math.clamp(before + delta, -2, 2);
    if (b.conscience != before) Noctis.say(p, T.k("noctis.quest.conscience", "§8Your conscience: %s", conscienceName(b.conscience)));
  }

  static Component conscienceName(int step) {
    return switch (Math.clamp(step, -2, 2)) {
      case -2 -> T.k("noctis.quest.conscience.mercy", "Mercy");
      case -1 -> T.k("noctis.quest.conscience.kind", "Kind");
      case 0 -> T.k("noctis.quest.conscience.even", "Even");
      case 1 -> T.k("noctis.quest.conscience.hard", "Hard");
      default -> T.k("noctis.quest.conscience.ruthless", "Ruthless");
    };
  }

  /**
   * The conscience of a player, -2 (Mercy) to +2 (Ruthless). Other systems read it, they never write it. Where it should be read, today and
   * later: the vampire's hunger (the one effect built, {@link #extraHunger}); the greeting and the options of a dialogue (phase D2 conditions
   * {@code conscience>=n}); which quest families are offered (phase D4: the merciful are asked for amends and escorts, the ruthless for
   * hunts and bounties); and esteem with the Hunter orders (a merciful hunter is refused by the zealots; not built).
   */
  static int conscience(ServerPlayer p) {
    var b = peek(p);
    return b == null ? 0 : b.conscience;
  }

  /** The one real effect of the conscience: a ruthless vampire feeds with less restraint, so its blood drains twice as fast (Noctis.tick). */
  static int extraHunger(ServerPlayer p) {
    return enabled() && Noctis.get(p, "path") == 1 && conscience(p) >= 2 ? 1 : 0;
  }

  static boolean setFlag(Book b, String flag) {
    if (b.flags.contains(flag)) return true;
    if (b.flags.size() >= QuestData.FLAGS) return false;
    b.flags.add(Quest.clip(flag));
    return true;
  }

  static boolean flag(ServerPlayer p, String flag) {
    var b = peek(p);
    return b != null && b.flags.contains(flag);
  }

  static boolean setFlag(ServerPlayer p, String flag) {
    var s = server(p);
    boolean ok = setFlag(book(s, p), flag);
    dirty(s);
    return ok;
  }

  /** Schedules a ripple. Refused (false) at 64 pending ones, so the log can always make room for a decision. */
  static boolean scheduleRipple(Book b, long when, String id, String arg, long decision) {
    if (b.ripples.size() >= QuestData.RIPPLES) return false;
    b.ripples.add(new Ripple(when, id, arg, decision));
    return true;
  }

  /** A ripple in a number of days, for a player. */
  static boolean ripple(ServerPlayer p, double days, String id) {
    return ripple(p, days, id, "");
  }

  static boolean ripple(ServerPlayer p, double days, String id, String arg) {
    var s = server(p);
    boolean ok = scheduleRipple(book(s, p), clock(s) + Math.round(days * DAY), id, arg, 0);
    dirty(s);
    return ok;
  }

  // ------------------------------------------------------------------ resetting

  static void reset(MinecraftServer s, UUID player) {
    var d = QuestData.of(s);
    d.books.remove(player);
    d.setDirty();
  }

  // ------------------------------------------------------------------ events

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("Quests.onTick", Quests::onTick));
    // last, so a death that another listener cancels (a revival) fails no quest
    bus.addListener(net.neoforged.bus.api.EventPriority.LOWEST, LivingDeathEvent.class, Quests::onDeath);
    bus.addListener((PlayerEvent.ItemCraftedEvent e) -> {
      if (e.getEntity() instanceof ServerPlayer p) onCraft(p, e.getCrafting());
    });
    bus.addListener((PlayerBrewedPotionEvent e) -> {
      if (e.getEntity() instanceof ServerPlayer p) onBrew(p, e.getStack());
    });
    bus.addListener((ItemEntityPickupEvent.Post e) -> {
      if (e.getPlayer() instanceof ServerPlayer p) onPickup(p, e.getOriginalStack(), e.getOriginalStack().getCount() - e.getCurrentStack().getCount());
    });
    bus.addListener((PlayerInteractEvent.RightClickBlock e) -> {
      if (e.getEntity() instanceof ServerPlayer p && e.getHand() == net.minecraft.world.InteractionHand.MAIN_HAND) onUse(p, e.getItemStack(), e.getPos());
    });
    bus.addListener((PlayerEvent.PlayerLoggedOutEvent e) -> {
      if (e.getEntity() instanceof ServerPlayer p) onLogout(p);
    });
    bus.addListener((net.neoforged.neoforge.event.server.ServerStoppedEvent e) -> DEAD.clear());
    bus.addListener((RegisterCommandsEvent e) -> QuestCommand.register(e.getDispatcher()));
    QuestRipples.init();
  }

  /** Every death: the player's own (survival objectives), a kill by a player (KILL_MOB), and any NPC that a quest depends on. */
  static void onDeath(LivingDeathEvent e) {
    if (!enabled() || e.getEntity().level().isClientSide() || !(e.getEntity().level() instanceof ServerLevel l)) return;
    var dead = e.getEntity();
    if (dead instanceof ServerPlayer p) {
      onPlayerDeath(p);
      return;
    }
    if (e.getSource().getEntity() instanceof ServerPlayer killer) onKill(killer, dead);
    onNpcDead(l.getServer(), dead.getUUID(), clock(l.getServer()));
  }
}
