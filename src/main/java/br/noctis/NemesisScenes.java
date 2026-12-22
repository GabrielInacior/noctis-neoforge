package br.noctis;

import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import br.noctis.NemesisEncounters.Kind;
import br.noctis.NemesisTalk.Act;
import br.noctis.NemesisTalk.Page;
import java.util.ArrayList;
import java.util.Random;
import java.util.UUID;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.TamableAnimal;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/**
 * The scenes of the encounter kinds (docs/NEMESIS.md section 11.3): what is said, what the player may answer, and what each answer
 * does to the records and the world. {@link NemesisTalk} owns the screen and the sessions; this class owns the pages. Everything a
 * scene changes goes through the same calls the rest of the system uses (memory, knowledge, grudge, chronicle), so a scene is never a
 * special case for the sims and the dossier.
 */
final class NemesisScenes {
  private NemesisScenes() {}

  static void init() {
    NeoForge.EVENT_BUS.addListener(NemesisScenes::died);
    NeoForge.EVENT_BUS.addListener(NemesisScenes::changedDimension);
  }

  // ------------------------------------------------------------------ what each meeting does at the start

  /**
   * A body has come face to face with its player. Returns true when this class handled it (a scene was opened, or the meeting is a fight
   * that needs no words). A false return lets {@link NemesisTalk#meet} play the written scene.
   */
  static boolean meet(ServerPlayer p, Mob m, Rec n, NemesisBody.Live lv) {
    var kind = lv.kind;
    var l = (ServerLevel) p.level();
    if (kind == Kind.PARLEY) return false;
    if (kind == Kind.AMBUSH || kind == Kind.TRAP || kind == Kind.BOUNTY || kind == Kind.VENGEANCE) {
      boolean turncoat = NemesisFate.traitor(n, p.getUUID());
      String cat = turncoat ? "traitor" : kind == Kind.AMBUSH ? (lv.back ? "return" : "ambush") : kind == Kind.TRAP ? "trap" : kind == Kind.BOUNTY ? "bounty" : "vengeance";
      var line = line(n, cat, p, kind == Kind.VENGEANCE ? NemesisFate.lost(n) : null);
      if (turncoat) NemesisFate.turned(n);
      if (!line.getString().isEmpty()) Noctis.say(p, T.tr("%s: %s", NemesisBody.title(n), line));
      Nemesis.know(n, p.getUUID(), 1);
      lv.parleyed = true;
      lv.graceUntil = 0;
      m.setTarget(p);
      return true;
    }
    if (!(NemesisTalk.testing || DialogueNet.reachable(p)) || NemesisTalk.SESSIONS.containsKey(p.getUUID())) return false;
    Nemesis.know(n, p.getUUID(), 1);
    var s = NemesisTalk.begin(p, m, n);
    switch (kind) {
      case DUEL, TRUCE_DUEL -> duel(p, s, n, lv, kind == Kind.TRUCE_DUEL);
      case HOSTAGE -> hostage(p, s, n, lv);
      case EXECUTION -> execution(p, s, n);
      case INTERROGATION -> interrogation(p, s, n, lv);
      case BLACKMAIL -> blackmail(p, s, n, lv);
      case BETRAYAL -> betrayal(p, s, n);
      case REMATCH -> rematch(p, s, n, lv);
      default -> {
        NemesisTalk.SESSIONS.remove(p.getUUID(), s);
        return false;
      }
    }
    NemesisTalk.render(p, s);
    return true;
  }

  // ------------------------------------------------------------------ small helpers

  private static Component line(Rec n, String cat, ServerPlayer p, String friend) {
    var l = (ServerLevel) p.level();
    var d = Nemesis.data(l.getServer());
    var ctx = NemesisLines.Ctx.of(n, p.getPlainTextName()).friend(friend == null ? "" : friend);
    var last = NemesisBody.newest(n, p.getUUID());
    if (last != null) ctx = ctx.withMemory(last, Nemesis.clock(d, l.getGameTime()));
    var dice = new Random(l.getRandom().nextLong());
    var out = NemesisLines.say(n, cat, ctx, p.getUUID(), dice);
    if (out != null) NemesisLines.quote(n, p.getUUID(), cat, ctx, Nemesis.clock(d, l.getGameTime()));
    // an ambush, a rematch or a hunt says what it is about, in the Nemesis' own words from what it remembers
    if (out != null && last != null && (cat.equals("ambush") || cat.equals("return") || cat.equals("bounty") || cat.equals("vengeance") || cat.equals("traitor") || cat.startsWith("rematch")) && dice.nextInt(100) < 35) {
      var more = NemesisRecall.clause(d, n, p.getUUID(), p.getPlainTextName(), Nemesis.clock(d, l.getGameTime()), new NemesisRecall.Here(Nemesis.dim(l), p.blockPosition().asLong()), dice);
      if (more != null) out = Component.empty().append(out).append(" ").append(more);
    }
    return out == null ? Component.empty() : out;
  }

  private static NemesisData data(ServerPlayer p) {
    return Nemesis.data(((ServerLevel) p.level()).getServer());
  }

  private static long now(ServerPlayer p) {
    var l = (ServerLevel) p.level();
    return Nemesis.clock(Nemesis.data(l.getServer()), l.getGameTime());
  }

  private static void grudge(ServerPlayer p, Rec n, int by) {
    var l = (ServerLevel) p.level();
    WorldBrain.get(l.getServer()).shiftGrudge(p.getUUID(), p.getPlainTextName(), n.faction, by, l.getGameTime());
  }

  private static void remember(ServerPlayer p, Rec n, Mem kind, String note) {
    Nemesis.remember(n, kind, p.getUUID(), now(p), p.blockPosition().asLong());
    var m = n.memory.peekLast();
    if (m != null && note != null) m.note = note.length() > 40 ? note.substring(0, 40) : note;
    data(p).setDirty();
  }

  /** A reply of the Nemesis and one way out: the page the player reads before the scene ends. */
  private static void reply(ServerPlayer p, NemesisTalk.Session s, Component line, Component button, Runnable then) {
    s.page = () -> new Page(false, line, Component.empty(), new ArrayList<>(java.util.List.of(NemesisTalk.act(button, null, 0, null, () -> {
      then.run();
      NemesisTalk.end(p);
    }))));
  }

  static String noteOf(ServerPlayer p) {
    var held = p.getMainHandItem();
    return held.isEmpty() ? "" : held.getHoverName().getString();
  }

  // ------------------------------------------------------------------ duel

  private static void duel(ServerPlayer p, NemesisTalk.Session s, Rec n, NemesisBody.Live lv, boolean truce) {
    s.page = () -> {
      var acts = new ArrayList<Act>();
      acts.add(NemesisTalk.act(T.tr("Until one of us yields."), T.tr("Accept · to yield"), 1, null, () -> {
        lv.duel = 1;
        lv.called = -1;
        reply(p, s, line(n, "duel.accept", p, null), T.tr("Draw."), () -> {});
      }));
      acts.add(NemesisTalk.act(T.tr("To the death."), T.tr("Accept · to the death"), 2, T.tr("Neither of you can yield. Their clan will hear how it ended."), () -> {
        lv.duel = 2;
        lv.called = -1;
        reply(p, s, line(n, "duel.accept", p, null), T.tr("Draw."), () -> {});
      }));
      acts.add(NemesisTalk.act(T.tr("No."), T.tr("Decline"), 0, null, () -> {
        remember(p, n, Mem.DECLINED, "");
        if (!truce) grudge(p, n, 2);
        s.leaves = true;
        reply(p, s, line(n, "duel.decline", p, null), T.tr("Walk away."), () -> {});
      }));
      return new Page(false, line(n, "challenge", p, null), truce ? T.tr("A truce is in force. Nobody else will join, and nobody will hold this against your clan.") : Component.empty(), acts);
    };
  }

  /** How a duel ends for the one who set the terms: a yielded Nemesis that is spared is an honoured one; one that is executed was owed its life. */
  static void duelEnded(ServerPlayer p, Rec n, NemesisBody.Live lv, NemesisVerbs.Verb v) {
    if (lv == null || lv.duel != 1) return;
    if (v == NemesisVerbs.Verb.SPARE || v == NemesisVerbs.Verb.DISMISS || v == NemesisVerbs.Verb.RANSOM) {
      remember(p, n, Mem.HONOURED, noteOf(p));
      grudge(p, n, -3);
    } else if (v == NemesisVerbs.Verb.EXECUTE) {
      remember(p, n, Mem.BROKE_PROMISE, "");
      grudge(p, n, 8);
      var l = (ServerLevel) p.level();
      WorldBrain.get(l.getServer()).addRumour(WorldBrain.Cause.BROKE_TRUCE, p.getPlainTextName(), 4, 0, p.getBlockX(), p.getBlockZ(), l.getGameTime(), 1 << n.faction);
      Noctis.say(p, T.tr("§cThey had yielded. Their clan will say you broke the terms."));
    }
  }

  /** Twice a second for a duel in progress: leaving the ground forfeits it. */
  static void upkeep(ServerLevel l, Mob m, Rec n, NemesisBody.Live lv, long gt) {
    if (lv.duel != 0 && lv.player != null && l.getServer().getPlayerList().getPlayer(lv.player) instanceof ServerPlayer p) {
      if (p.level() != l || p.distanceToSqr(m) > 36 * 36) {
        lv.duel = 0;
        var d = Nemesis.data(l.getServer());
        Nemesis.remember(n, Mem.YOU_FLED, p.getUUID(), Nemesis.clock(d, gt), m.blockPosition().asLong());
        Nemesis.remember(n, Mem.DECLINED, p.getUUID(), Nemesis.clock(d, gt), m.blockPosition().asLong());
        d.setDirty();
        Noctis.say(p, T.tr("§7You left the ground. %s calls it a forfeit.", NemesisBody.title(n)));
        lv.leaveAt = gt + 60;
      }
    }
    if (lv.hostage != null) hostageUpkeep(l, m, n, lv, gt);
  }

  // ------------------------------------------------------------------ hostage

  /** The Nemesis has taken a tamed animal of the player's: it is held beside the body, still and glowing. */
  static boolean seize(ServerPlayer p, Mob m, NemesisBody.Live lv) {
    var pet = NemesisEncounters.pet(p);
    if (pet == null) return false;
    pet.teleportTo(m.getX() + 1.2, m.getY(), m.getZ());
    pet.setNoAi(true);
    pet.setGlowingTag(true);
    pet.setOrderedToSit(true);
    lv.hostage = pet.getUUID();
    lv.hostageName = pet.getName().getString();
    return true;
  }

  private static void free(ServerLevel l, NemesisBody.Live lv) {
    if (lv.hostage != null && l.getEntity(lv.hostage) instanceof TamableAnimal pet) {
      pet.setNoAi(false);
      pet.setGlowingTag(false);
      pet.setOrderedToSit(false);
    }
    lv.hostage = null;
  }

  private static void hostageUpkeep(ServerLevel l, Mob m, Rec n, NemesisBody.Live lv, long gt) {
    var pet = l.getEntity(lv.hostage);
    if (!(pet instanceof TamableAnimal t) || !t.isAlive()) {
      lv.hostage = null;
      return;
    }
    var p = lv.player == null ? null : l.getServer().getPlayerList().getPlayer(lv.player);
    // the player runs, or the Nemesis is leaving with it: the hostage pays
    if (p == null || p.level() != l || p.distanceToSqr(m) > 48 * 48 || lv.leaveAt >= 0) {
      var d = Nemesis.data(l.getServer());
      t.hurtServer(l, l.damageSources().mobAttack(m), 1000);
      if (p != null) {
        Nemesis.remember(n, Mem.KILLED_FRIEND, p.getUUID(), Nemesis.clock(d, gt), m.blockPosition().asLong());
        var mem = n.memory.peekLast();
        if (mem != null) mem.note = lv.hostageName;
        Noctis.say(p, T.tr("§c%s kills %s as you run.", NemesisBody.title(n), lv.hostageName));
      }
      trophy(n, lv.hostageName);
      lv.hostage = null;
      d.setDirty();
    }
  }

  private static void hostage(ServerPlayer p, NemesisTalk.Session s, Rec n, NemesisBody.Live lv) {
    int price = 8 * n.rank;
    s.page = () -> {
      var acts = new ArrayList<Act>();
      int have = Quests.count(p, QuestTemplates.SILVER);
      if (have >= price) acts.add(NemesisTalk.act(T.tr("Take it. Let them go."), T.tr("Pay · %s silver", price), 1, null, () -> {
        Quests.take(p, QuestTemplates.SILVER, price);
        free((ServerLevel) p.level(), lv);
        remember(p, n, Mem.BRIBED, "");
        s.leaves = true;
        reply(p, s, line(n, "paid", p, null), T.tr("Take your companion."), () -> {});
      }));
      else acts.add(NemesisTalk.locked(T.tr("Take it. Let them go."), T.tr("Pay · %s silver", price), 1, T.tr("You do not have %s silver.", price)));
      acts.add(NemesisTalk.act(T.tr("Let them go, or I will take it out of you."), T.tr("Fight"), 2, null, () -> reply(p, s, line(n, "hostage", p, lv.hostageName), T.tr("Draw."), () -> {})));
      return new Page(false, line(n, "hostage", p, lv.hostageName), T.tr("They hold %s. If you run, or they walk away, %s dies.", lv.hostageName == null ? T.tr("your companion").getString() : lv.hostageName, lv.hostageName == null ? T.tr("it").getString() : lv.hostageName), acts);
    };
  }

  // ------------------------------------------------------------------ execution

  private static void execution(ServerPlayer p, NemesisTalk.Session s, Rec n) {
    var d = data(p);
    var c = NemesisEncounters.condemned(d, n);
    if (c == null) {
      s.page = () -> NemesisTalk.closing(p, s, line(n, "first", p, null), false, Component.empty());
      return;
    }
    c.condemnedBy = n.id;
    d.setDirty();
    s.page = () -> {
      var acts = new ArrayList<Act>();
      acts.add(NemesisTalk.act(T.tr("Let it be done."), T.tr("Witness"), 1, T.tr("%s dies by their own clan's hand. You will have stood by.", c.name), () -> {
        long now = now(p);
        d.log(now, Chron.EXECUTED_BY_CLAN, c.faction, c.name, n.name, c.rank);
        Nemesis.kill(d, c, now, 4, n.name);
        Nemesis.gain(n, 30);
        remember(p, n, Mem.FAVOUR, "");
        grudge(p, n, -3);
        reply(p, s, line(n, "paid", p, c.name), T.tr("Watch."), () -> {});
      }));
      acts.add(NemesisTalk.act(T.tr("Not in front of me. Let %s go.", c.name), T.tr("Spare"), 2, T.tr("%s will be driven out of the clan and come to you. %s will not forgive the interference.", c.name, n.name), () -> {
        long now = now(p);
        Nemesis.exile(d, c, now);
        c.defect = p.getUUID();
        Nemesis.remember(c, Mem.FAVOUR, p.getUUID(), now, 0);
        remember(p, n, Mem.HUMILIATED, "");
        grudge(p, n, 6);
        d.setDirty();
        s.leaves = false;
        reply(p, s, line(n, "again.HUMILIATED", p, c.name), T.tr("Stand your ground."), () -> {});
      }));
      acts.add(NemesisTalk.act(T.tr("This is not my business."), null, 0, null, () -> {
        s.leaves = true;
        NemesisTalk.end(p);
      }));
      return new Page(false, line(n, "exec", p, c.name), T.tr("%s is condemned by %s: %s.", c.name, Denizens.FACTIONS[n.faction].title(), c.plot != null ? T.tr("plotting against its own").getString() : T.tr("of no use to the clan").getString()), acts);
    };
  }

  // ------------------------------------------------------------------ interrogation

  private static void interrogation(ServerPlayer p, NemesisTalk.Session s, Rec n, NemesisBody.Live lv) {
    s.page = () -> {
      var acts = new ArrayList<Act>();
      acts.add(NemesisTalk.act(T.tr("Tell the truth."), T.tr("Answer"), 0, null, () -> {
        Nemesis.know(n, p.getUUID(), 2);
        Nemesis.gain(n, 10);
        grudge(p, n, -2);
        s.leaves = true;
        reply(p, s, line(n, "respect", p, null), T.tr("Go."), () -> {});
      }));
      int level = Web.level(p);
      int chance = Math.clamp(35 + level, 35, 85) - (n.bloc() == 1 ? 15 : 0);
      acts.add(NemesisTalk.act(T.tr("Lie to them."), T.tr("Lie · %s percent", chance), 1, null, () -> {
        if (p.level().getRandom().nextInt(100) < chance) {
          s.leaves = true;
          Nemesis.know(n, p.getUUID(), 1);
          reply(p, s, line(n, "bribe.yes", p, null), T.tr("Go."), () -> {});
        } else {
          remember(p, n, Mem.BROKE_PROMISE, "");
          reply(p, s, line(n, "again.BROKE_PROMISE", p, null), T.tr("Draw."), () -> {});
        }
      }));
      acts.add(NemesisTalk.act(T.tr("I owe you nothing."), T.tr("Refuse"), 1, null, () -> {
        grudge(p, n, 3);
        reply(p, s, line(n, "challenge", p, null), T.tr("Draw."), () -> {});
      }));
      return new Page(false, line(n, "interrogate", p, null), Component.empty(), acts);
    };
  }

  // ------------------------------------------------------------------ blackmail

  private static void blackmail(ServerPlayer p, NemesisTalk.Session s, Rec n, NemesisBody.Live lv) {
    int price = 6 * n.rank;
    s.page = () -> {
      var acts = new ArrayList<Act>();
      if (Quests.count(p, QuestTemplates.SILVER) >= price) acts.add(NemesisTalk.act(T.tr("Name your price."), T.tr("Pay · %s silver", price), 1, null, () -> {
        Quests.take(p, QuestTemplates.SILVER, price);
        remember(p, n, Mem.BRIBED, "");
        s.leaves = true;
        reply(p, s, line(n, "paid", p, null), T.tr("Go."), () -> {});
      }));
      else acts.add(NemesisTalk.locked(T.tr("Name your price."), T.tr("Pay · %s silver", price), 1, T.tr("You do not have %s silver.", price)));
      acts.add(NemesisTalk.act(T.tr("Say it where you like. Nobody will believe you."), T.tr("Call the bluff"), 2, null, () -> {
        grudge(p, n, 5);
        var l = (ServerLevel) p.level();
        WorldBrain.get(l.getServer()).addRumour(WorldBrain.Cause.THEFT, p.getPlainTextName(), 3, 0, p.getBlockX(), p.getBlockZ(), l.getGameTime(), 1 << n.faction);
        reply(p, s, line(n, "challenge", p, null), T.tr("Draw."), () -> {});
      }));
      return new Page(false, line(n, "blackmail", p, null), T.tr("They know what you did, and it will cost you in their clan's eyes if they tell."), acts);
    };
  }

  // ------------------------------------------------------------------ betrayal (the captain who wants a hand in it)

  private static void betrayal(ServerPlayer p, NemesisTalk.Session s, Rec n) {
    var d = data(p);
    var sup = d.get(n.plot);
    if (sup == null || sup.state == State.DEAD) {
      s.page = () -> NemesisTalk.closing(p, s, line(n, "first", p, null), false, Component.empty());
      return;
    }
    s.page = () -> {
      var acts = new ArrayList<Act>();
      acts.add(NemesisTalk.act(T.tr("I will be elsewhere."), T.tr("Agree"), 1, T.tr("If %s takes the seat from %s within five days, you will have a friend in the clan. If it fails, nothing comes of it, and it will not come to you again for a while.", n.name, sup.name), () -> {
        n.dealWith = p.getUUID();
        n.dealUntil = now(p) + 5 * Nemesis.DAY;
        Nemesis.know(n, p.getUUID(), 2);
        d.setDirty();
        s.leaves = true;
        reply(p, s, line(n, "paid", p, sup.name), T.tr("Part ways."), () -> {});
      }));
      acts.add(NemesisTalk.act(T.tr("I will tell %s.", sup.name), T.tr("Warn"), 2, T.tr("%s is spared, and owes you. %s will not forget who spoiled it.", sup.name, n.name), () -> {
        n.plot = null;
        remember(p, n, Mem.BETRAYED, "");
        Nemesis.remember(sup, Mem.FAVOUR, p.getUUID(), now(p), 0);
        grudge(p, n, 4);
        d.setDirty();
        reply(p, s, line(n, "again.BETRAYED", p, sup.name), T.tr("Draw."), () -> {});
      }));
      acts.add(NemesisTalk.act(T.tr("Not interested."), null, 0, null, () -> {
        s.leaves = true;
        NemesisTalk.end(p);
      }));
      return new Page(false, line(n, "deal", p, sup.name), Component.empty(), acts);
    };
  }

  /** A coup that went the way of a Nemesis with a deal pays the player who was told. Called by NemesisLife.coup. */
  static void dealPaid(NemesisData d, Rec b, long now) {
    if (b.dealWith == null || b.dealUntil < now) return;
    Nemesis.remember(b, Mem.FAVOUR, b.dealWith, now, 0);
    b.dealWith = null;
    b.dealUntil = 0;
  }

  // ------------------------------------------------------------------ rematch

  private static void rematch(ServerPlayer p, NemesisTalk.Session s, Rec n, NemesisBody.Live lv) {
    s.page = () -> {
      var acts = new ArrayList<Act>();
      acts.add(NemesisTalk.act(T.tr("Then finish it."), T.tr("Fight"), 1, null, () -> NemesisTalk.end(p)));
      acts.add(NemesisTalk.act(T.tr("Not today."), T.tr("Walk away"), 0, null, () -> {
        remember(p, n, Mem.DECLINED, "");
        s.leaves = true;
        NemesisTalk.end(p);
      }));
      var l = (ServerLevel) p.level();
      var d = Nemesis.data(l.getServer());
      var text = NemesisLines.rematch(d, n, p.getUUID(), p.getPlainTextName(), Nemesis.clock(d, l.getGameTime()), new Random(l.getRandom().nextLong()));
      return new Page(false, text == null ? line(n, "first", p, null) : text, Component.empty(), acts);
    };
  }

  // ------------------------------------------------------------------ what the player's weapons teach

  /** A blow of the player's with silver or fire is remembered, once a day for each, with what they held. */
  static void used(ServerLevel l, Rec n, ServerPlayer p, boolean fire, boolean silver) {
    if (!fire && !silver) return;
    var d = Nemesis.data(l.getServer());
    long now = Nemesis.clock(d, l.getGameTime());
    var kind = silver ? Mem.USED_SILVER : Mem.USED_FIRE;
    for (var m : n.memory) if (m.kind == kind && p.getUUID().equals(m.player) && now - m.time < Nemesis.DAY) return;
    Nemesis.remember(n, kind, p.getUUID(), now, 0);
    var mem = n.memory.peekLast();
    if (mem != null) mem.note = noteOf(p);
    d.setDirty();
  }

  // ------------------------------------------------------------------ trophies and friends

  static void trophy(Rec n, String what) {
    if (what == null || what.isEmpty() || n.trophies.size() >= 4 || n.trophies.contains(what)) return;
    n.trophies.add(what.length() > 40 ? what.substring(0, 40) : what);
  }

  /** A tamed animal of a player killed by a Nemesis body is remembered as a friend lost, and worn as a trophy; a hostage is freed when its holder dies. */
  static void died(LivingDeathEvent e) {
    if (!Nemesis.enabled() || !(e.getEntity().level() instanceof ServerLevel l)) return;
    var victim = e.getEntity();
    if (victim instanceof Mob holder && !NemesisBody.LIVE.isEmpty()) {
      var lv = NemesisBody.LIVE.get(holder.getUUID());
      if (lv != null && lv.hostage != null) free(l, lv);
    }
    if (!(victim instanceof TamableAnimal pet) || !(pet.getOwner() instanceof ServerPlayer owner) || !(e.getSource().getEntity() instanceof Mob killer)) return;
    var d = Nemesis.data(l.getServer());
    var n = Nemesis.bodyOf(d, killer);
    if (n == null) return;
    Nemesis.remember(n, Mem.KILLED_FRIEND, owner.getUUID(), Nemesis.clock(d, l.getGameTime()), killer.blockPosition().asLong());
    var mem = n.memory.peekLast();
    if (mem != null) mem.note = pet.getName().getString();
    trophy(n, pet.getName().getString());
    d.setDirty();
  }

  // ------------------------------------------------------------------ the chase

  /** A Nemesis in a fight with the player follows through a gate: it arrives within seconds of the player, in the new place. */
  static void changedDimension(PlayerEvent.PlayerChangedDimensionEvent e) {
    if (!Nemesis.enabled() || !(e.getEntity() instanceof ServerPlayer p) || NemesisBody.LIVE.isEmpty()) return;
    var from = p.level().getServer().getLevel(e.getFrom());
    if (from == null) return;
    var d = Nemesis.data(from.getServer());
    for (var entry : new ArrayList<>(NemesisBody.LIVE.entrySet())) {
      var lv = entry.getValue();
      if (!p.getUUID().equals(lv.player) || !lv.engaged || lv.dim != e.getFrom() || !(from.getEntity(entry.getKey()) instanceof Mob m) || RaidForces.unit(m) || NemesisVerbs.downed(m)) continue;
      var n = Nemesis.bodyOf(d, m);
      if (n == null || n.state != State.ALIVE || m.distanceToSqr(p.getX(), p.getY(), p.getZ()) > 40 * 40 && p.level() != from) {
        if (n == null || n.state != State.ALIVE) continue;
      }
      n.chasing = p.getUUID();
      n.chaseUntil = Nemesis.clock(d, p.level().getGameTime()) + Nemesis.DAY / 24;
      NemesisBody.vanish(from, m);
      d.setDirty();
    }
  }

  /** Once a second for the chasers: the one whose chase has begun steps out of the gate beside the player. */
  static void chase(ServerLevel l, ServerPlayer p, NemesisData d, long gt) {
    long now = Nemesis.clock(d, gt);
    for (var list : d.fac)
      for (var n : list) {
        if (!p.getUUID().equals(n.chasing)) continue;
        if (n.chaseUntil < now || n.state != State.ALIVE) {
          n.chasing = null;
          continue;
        }
        if (NemesisBody.find(l.getServer(), n) != null) continue;
        var m = NemesisBody.encounter(p, l, n, gt, Kind.CHASE);
        if (m != null) {
          n.chasing = null;
          var say = line(n, "chase", p, null);
          Noctis.say(p, T.tr("%s: %s", NemesisBody.title(n), say));
          d.setDirty();
        }
      }
  }

  /** What a trap does when the Nemesis lands a blow: the weakness of the player's pact, used. At most once every five seconds. */
  static void trapHit(ServerPlayer p, Mob m, NemesisBody.Live lv, long gt) {
    if (!lv.trap || gt < lv.trapAt) return;
    lv.trapAt = gt + 100;
    int path = Noctis.get(p, "path");
    if (path == 1) p.igniteForSeconds(4);
    else Noctis.buff(p, MobEffects.WEAKNESS, 120, 1);
    Noctis.buff(p, MobEffects.SLOWNESS, 60, 0);
  }
}
