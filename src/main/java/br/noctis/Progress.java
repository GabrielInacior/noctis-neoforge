package br.noctis;

import static br.noctis.Noctis.*;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;

/**
 * The progression layer on top of the Blood Web (docs/PROGRESSION.md "Depth round"): Renown, doctrines, glyph slots (see {@link Glyphs}), feats
 * (see {@link Feats}), titles, Paragon ranks, Torment tiers, resonance between arts, Callings and worn gear, and the power spike at each milestone.
 *
 * <p>All state is one compound, {@code noctis.pg}, in the player's persistent data: it survives death and relog, belongs to one player and is
 * validated on the server whatever a client asks for ({@link ProgressNet.Act}). Everything the layer gives is a vector of {@link Web.Stat}
 * values ({@link #bonus}), cached per player and recomputed on a change and once a second, read by {@link Web#stat} and {@link Might#stats}: a hit
 * never scans anything. The numbers are in data/noctis/progression/*.json ({@link ProgData}).
 *
 * <p>Keys of {@code pg}: ren (Renown to spend), life (Renown ever earned), bp (Web points paid by feats and ranks), doc (doctrine picks, two bits
 * a tier), feats (bits), cnt (counters of the feats), title (selected title), par and pxp (Paragon rank and experience), pt (ranks of the six tracks),
 * tor and tmax (Torment chosen and unlocked), gl (glyphs by art), free (free respecs), sp and hist (the last power spike and the power at each tenth level).
 */
final class Progress {
  private Progress() {}

  static CompoundTag pg(Player p) {
    var d = data(p);
    if (!d.contains("pg")) d.put("pg", new CompoundTag());
    return d.getCompound("pg").orElseThrow();
  }

  static int geti(Player p, String k) {
    return pg(p).getIntOr(k, 0);
  }

  static void seti(Player p, String k, int v) {
    pg(p).putInt(k, v);
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Progress.tick", Progress::tick));
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedInEvent e) -> {
      if (e.getEntity() instanceof ServerPlayer p) {
        refresh(p);
        sync(p);
      }
    });
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent e) -> forget(e.getEntity().getUUID()));
    bus.addListener((net.neoforged.neoforge.event.entity.player.PlayerEvent.PlayerRespawnEvent e) -> {
      if (e.getEntity() instanceof ServerPlayer p) {
        refresh(p);
        sync(p);
      }
    });
    bus.addListener(Progress::nameFormat);
    bus.addListener(net.neoforged.neoforge.event.entity.living.LivingDamageEvent.Post.class, Progress::damaged);
    Glyphs.init();
    Verbs.init();
    Bulwark.init();
    Capstones.init();
    Graft.init();
  }

  // ------------------------------------------------------------------ the bonus vector

  private static final Map<UUID, double[]> BONUS = new ConcurrentHashMap<>();
  private static final Map<UUID, int[]> RESONANCE = new ConcurrentHashMap<>();
  private static final Map<UUID, Integer> TORMENT = new ConcurrentHashMap<>();
  private static final Map<UUID, Long> SYNCED = new ConcurrentHashMap<>();

  static void forget(UUID id) {
    BONUS.remove(id);
    RESONANCE.remove(id);
    TORMENT.remove(id);
    SYNCED.remove(id);
  }

  /** What the layer adds to a stat of the Web for this player: 0 for anything but a bound server player. Never scans: reads the cached vector. */
  static double bonus(Player p, Web.Stat s) {
    if (!(p instanceof ServerPlayer sp)) return 0;
    var v = BONUS.get(sp.getUUID());
    if (v == null) v = refresh(sp);
    return v[s.ordinal()];
  }

  static int[] resonance(Player p) {
    var r = RESONANCE.get(p.getUUID());
    return r == null ? new int[6] : r;
  }

  /** Recomputes the cached vector: doctrines, Paragon and resonance. Cheap (a few dozen additions); called when something it reads changes. */
  static double[] refresh(ServerPlayer p) {
    var out = new double[ProgData.STATS];
    int pact = get(p, "path");
    if (pact != 0) {
      int level = Web.level(p);
      var d = ProgData.doctrine(pact, geti(p, "doc"), level);
      var g = ProgData.paragon(pg(p).getIntArray("pt").orElse(new int[0]));
      int[] pts = resonancePoints(p);
      RESONANCE.put(p.getUUID(), pts);
      var r = ProgData.resonance(pts);
      for (int i = 0; i < out.length; i++) out[i] = d[i] + g[i] + r[i];
    } else RESONANCE.remove(p.getUUID());
    BONUS.put(p.getUUID(), out);
    TORMENT.put(p.getUUID(), pact == 0 ? 0 : Math.min(geti(p, "tor"), Math.min(ProgData.tormentAllowed(Web.level(p)), tmax(p))));
    return out;
  }

  /** Resonance points of every spoke: arts of its style in the five slots and the form slot, its Calling (tier 2 is one, tier 3 two), two worn pieces of its sets (one) or four (two). */
  static int[] resonancePoints(ServerPlayer p) {
    int[] pts = new int[6];
    for (int i = 0; i < 5; i++) {
      int a = Arts.slot(p, i);
      if (a >= 0) pts[Web.style(Arts.ALL.get(a))]++;
    }
    int form = Forms.slot(p);
    if (form >= 0 && form < Arts.ALL.size()) pts[Web.style(Arts.ALL.get(form))]++;
    var tiers = Web.totals(p).tier();
    for (int s = 0; s < 6; s++) pts[s] += tiers[s] >= 3 ? 2 : tiers[s] == 2 ? 1 : 0;
    int[] worn = new int[6];
    for (var slot : new EquipmentSlot[] {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
      var stack = p.getItemBySlot(slot);
      if (stack.isEmpty()) continue;
      int spoke = gearSpoke(Runes.key(stack));
      if (spoke >= 0) worn[spoke]++;
    }
    for (int s = 0; s < 6; s++) pts[s] += worn[s] >= 4 ? 2 : worn[s] >= 2 ? 1 : 0;
    return pts;
  }

  /** The spoke a worn plain-gear piece counts for, or -1 (the item id starts with the set: {@code silver_helmet}). */
  static int gearSpoke(String id) {
    for (var e : ProgData.GEAR_TAG.entrySet()) if (id.startsWith(e.getKey() + "_")) return e.getValue();
    return -1;
  }

  // ------------------------------------------------------------------ Renown

  static int renown(Player p) {
    return geti(p, "ren");
  }

  /** Pays Renown (never negative, capped). Rank-ups pay Web points and say so. */
  static void addRenown(ServerPlayer p, int n) {
    if (n <= 0) return;
    int cap = ProgData.RENOWN.get("cap").getAsInt();
    int before = ProgData.rankOf(geti(p, "life"));
    seti(p, "ren", Math.min(cap, geti(p, "ren") + n));
    seti(p, "life", Math.min(Integer.MAX_VALUE / 2, geti(p, "life") + n));
    int after = ProgData.rankOf(geti(p, "life"));
    for (int r = before + 1; r <= after; r++) {
      say(p, T.tr("§6✦ Renown rank §f%s", ProgData.text("rank", Integer.toString(r), "")));
      grantPoints(p, ProgData.RANKS.get(r).points());
    }
    if (after > before) Feats.set(p, "rank", "", after);
    dirty(p);
  }

  static boolean spend(ServerPlayer p, int n) {
    if (n < 0 || geti(p, "ren") < n) return false;
    seti(p, "ren", geti(p, "ren") - n);
    dirty(p);
    return true;
  }

  /** Web points paid by feats and ranks, never more than the cap of the table. */
  static void grantPoints(ServerPlayer p, int n) {
    if (n <= 0) return;
    int give = Math.min(n, ProgData.BONUS_POINT_CAP - geti(p, "bp"));
    if (give <= 0) return;
    seti(p, "bp", geti(p, "bp") + give);
    say(p, T.tr("§6✦ +%s Blood Web point", give));
    Web.sync(p);
  }

  static int bonusPoints(Player p) {
    return Math.clamp(geti(p, "bp"), 0, ProgData.BONUS_POINT_CAP);
  }

  /** Renown for a boss, Nemesis or elite, scaled by the Torment the killer chose. */
  static int paid(ServerPlayer p, int base) {
    return (int) Math.round(base * ProgData.reward(tormentOf(p)));
  }

  // ------------------------------------------------------------------ respec

  /** Takes the price of a respec: a free token if the character has one, else Renown; nothing while learning. False (and a line of text) when it cannot be paid. */
  static boolean payRespec(ServerPlayer p) {
    int cost = ProgData.respecCost(Web.level(p));
    if (cost == 0) return true;
    if (geti(p, "free") > 0) {
      seti(p, "free", geti(p, "free") - 1);
      say(p, T.tr("§7A free respec was spent (%s left).", geti(p, "free")));
      dirty(p);
      return true;
    }
    if (!spend(p, cost)) {
      say(p, T.tr("§7A respec costs %s Renown. You have %s.", cost, renown(p)));
      return false;
    }
    say(p, T.tr("§7The respec cost %s Renown.", cost));
    return true;
  }

  // ------------------------------------------------------------------ doctrines

  /** 0 chosen, otherwise why not: 1 no pact, 2 tier closed, 3 earlier tier missing, 4 bad option, 5 not enough Renown. */
  static int chooseDoctrine(ServerPlayer p, int tier, int option) {
    int pact = get(p, "path");
    if (pact < 1 || pact > 3) return 1;
    if (tier < 0 || tier > 2 || tier >= ProgData.tiersOpen(Web.level(p))) return 2;
    int picks = geti(p, "doc");
    for (int t = 0; t < tier; t++) if (ProgData.pick(picks, t) < 0) return 3;
    if (option < 0 || option > 2) return 4;
    int old = ProgData.pick(picks, tier);
    if (old == option) return 0;
    if (old >= 0 && !spend(p, ProgData.DOC_COST[tier])) return 5;
    seti(p, "doc", ProgData.withPick(picks, tier, option));
    var sworn = ProgData.DOCTRINE[pact][tier][option];
    say(p, T.tr("§6✦ Doctrine %s §7sworn", ProgData.text("doc", sworn.id(), "name")));
    if (sworn.verb() != null) say(p, T.tr("§d✦ New verb §f%s§7: %s", ProgData.text("verb", sworn.id(), "name"), ProgData.text("verb", sworn.id(), "text")));
    p.level().playSound(null, p.blockPosition(), Sounds.get("ui.art_equip"), SoundSource.PLAYERS, .8f, .8f);
    int n = 0;
    for (int t = 0; t < 3; t++) if (ProgData.pick(geti(p, "doc"), t) >= 0) n++;
    Feats.set(p, "doctrine", "", n);
    changed(p);
    return 0;
  }

  /** The words for the answer of {@link #chooseDoctrine}, or null when it was chosen. */
  static Component why(int code) {
    return switch (code) {
      case 0 -> null;
      case 1 -> T.tr("§7Doctrines are for a character with a pact.");
      case 2 -> T.tr("§7That doctrine tier is not open yet.");
      case 3 -> T.tr("§7Swear the earlier doctrine first.");
      case 4 -> T.tr("§7There is no such doctrine.");
      default -> T.tr("§7Not enough Renown to change a sworn doctrine.");
    };
  }

  // ------------------------------------------------------------------ titles

  /** Titles a player owns: the feats that carry one that are done, then the Renown ranks reached. A title is an index into {@link ProgData#FEATS} then the ranks. */
  static boolean owns(Player p, int title) {
    if (title < 0) return false;
    if (title < ProgData.FEATS.size()) return ProgData.FEATS.get(title).title() && Feats.done(p, title);
    int rank = title - ProgData.FEATS.size();
    return rank >= 1 && rank < ProgData.RANKS.size() && rank <= ProgData.rankOf(geti(p, "life"));
  }

  static boolean setTitle(ServerPlayer p, int title) {
    if (title >= 0 && !owns(p, title)) return false;
    seti(p, "title", title + 1);
    changed(p);
    return true;
  }

  static int title(Player p) {
    return geti(p, "title") - 1;
  }

  static Component titleName(int title) {
    if (title < ProgData.FEATS.size()) return ProgData.text("feat", ProgData.FEATS.get(title).id(), "name");
    return ProgData.text("rank", Integer.toString(title - ProgData.FEATS.size()), "");
  }

  /** The chosen title before the name, in the colour of the Renown rank: the visible reward of feats and ranks. */
  static void nameFormat(net.neoforged.neoforge.event.entity.player.PlayerEvent.NameFormat e) {
    var p = e.getEntity();
    if (!(p instanceof ServerPlayer sp) || get(sp, "path") == 0) return;
    int t = title(sp);
    if (t < 0 || !owns(sp, t)) return;
    int hue = ProgData.RANKS.get(ProgData.rankOf(geti(sp, "life"))).hue();
    e.setDisplayname(Component.empty().append(Component.literal("[").append(titleName(t)).append("] ").withStyle(st -> st.withColor(hue))).append(e.getDisplayname()));
  }

  // ------------------------------------------------------------------ Paragon

  static int paragon(Player p) {
    return geti(p, "par");
  }

  /** Experience after the cap: ranks cost {@code xpBase + xpStep per rank}; a rank pays a point (to 60) and a little Renown. */
  static void paragonXp(ServerPlayer p, int xp) {
    if (get(p, "path") == 0 || xp <= 0) return;
    int total = geti(p, "pxp") + xp, rank = geti(p, "par");
    boolean up = false;
    while (total >= ProgData.paragonCost(rank + 1) && rank < 100000) {
      total -= ProgData.paragonCost(rank + 1);
      rank++;
      up = true;
      addRenown(p, paid(p, 2));
    }
    seti(p, "pxp", total);
    seti(p, "par", rank);
    if (up) {
      say(p, T.tr("§d✦ Paragon rank %s §7• %s points to spend (Path screen)", rank, ProgData.paragonPoints(rank) - ProgData.spentOn(tracks(p))));
      Feats.set(p, "paragon", "", rank);
      changed(p);
    } else dirty(p);
  }

  static int[] tracks(Player p) {
    int[] t = pg(p).getIntArray("pt").orElse(new int[0]);
    return t.length == ProgData.TRACKS.size() ? t : java.util.Arrays.copyOf(t, ProgData.TRACKS.size());
  }

  /** Puts one point into a track (delta 1) or takes it back for 5 Renown (delta -1). */
  static boolean track(ServerPlayer p, int track, int delta) {
    if (track < 0 || track >= ProgData.TRACKS.size() || Math.abs(delta) != 1) return false;
    int[] t = tracks(p).clone();
    int now = t[track] + delta;
    if (now < 0 || now > ProgData.TRACK_MAX) return false;
    if (delta > 0 && ProgData.paragonPoints(paragon(p)) - ProgData.spentOn(t) <= 0) return false;
    if (delta < 0 && !spend(p, 5)) return false;
    t[track] = now;
    pg(p).putIntArray("pt", t);
    changed(p);
    return true;
  }

  // ------------------------------------------------------------------ Torment

  static int tmax(Player p) {
    return Math.max(Web.level(p) >= ProgData.TORMENT_FROM ? 1 : 0, geti(p, "tmax"));
  }

  /** The Torment tier a player plays in (0 when none, clamped to what the level and the unlocks allow). */
  static int tormentOf(Player p) {
    if (!(p instanceof ServerPlayer sp)) return 0;
    var t = TORMENT.get(sp.getUUID());
    if (t == null) {
      refresh(sp);
      t = TORMENT.get(sp.getUUID());
    }
    return t == null ? 0 : t;
  }

  static boolean setTorment(ServerPlayer p, int tier) {
    if (get(p, "path") == 0 || tier < 0 || tier > Math.min(ProgData.tormentAllowed(Web.level(p)), tmax(p))) return false;
    seti(p, "tor", tier);
    changed(p);
    if (tier > 0) say(p, T.tr("§c✦ Torment %s §7• Foes are tougher; kills, Renown and Paragon pay %s%% more", ProgData.roman(tier), (int) Math.round(ProgData.T_REWARD * tier * 100)));
    else say(p, T.tr("§7Torment lifted."));
    return true;
  }

  /** The lowest Torment among the bound players near a spot: nobody meets more than they chose. 0 when none is near. */
  static int tormentNear(net.minecraft.world.level.Level l, Vec3 at) {
    int low = Integer.MAX_VALUE;
    for (var o : l.players()) {
      if (!(o instanceof ServerPlayer sp) || sp.isSpectator() || get(sp, "path") == 0 || sp.distanceToSqr(at) >= Might.NEAR_RANGE * Might.NEAR_RANGE) continue;
      low = Math.min(low, tormentOf(sp));
    }
    return low == Integer.MAX_VALUE ? 0 : low;
  }

  /** A boss or Nemesis fell: the next Torment tier opens when it fell in the highest one the player has. */
  static void tormentCleared(ServerPlayer p) {
    int t = tormentOf(p);
    if (t > 0) Feats.set(p, "torment", "", t);
    if (t > 0 && t >= tmax(p) && t < ProgData.TORMENT_MAX && Web.level(p) >= ProgData.TORMENT_FROM + ProgData.TORMENT_STEP * t) {
      seti(p, "tmax", t + 1);
      say(p, T.tr("§c✦ Torment %s §7is open to you", ProgData.roman(t + 1)));
    }
  }

  // ------------------------------------------------------------------ events

  /** A monster the player killed (Noctis.kill, after the Web paid its experience). */
  static void kill(ServerPlayer p, LivingEntity victim) {
    if (get(p, "path") == 0) return;
    Feats.kill(p, victim);
  }

  /** Every hit that lands: a blow the player took counts against the flawless feats, a blow the player dealt to a boss or a Nemesis opens the count. */
  static void damaged(net.neoforged.neoforge.event.entity.living.LivingDamageEvent.Post e) {
    if (e.getEntity() instanceof ServerPlayer p && get(p, "path") != 0 && e.getHealthDamage() > 0) seti(p, "hits", geti(p, "hits") + 1);
    Feats.engage(e);
  }

  static void leveled(ServerPlayer p, int level) {
    if (level % 5 == 0) addRenown(p, ProgData.RENOWN.get("levelFive").getAsInt());
    if (level % ProgData.FREE_EVERY == 0 && geti(p, "free") < ProgData.FREE_MAX) seti(p, "free", geti(p, "free") + 1);
    for (int i = 0; i < ProgData.DOC_LEVEL.length; i++)
      if (ProgData.DOC_LEVEL[i] == level) say(p, T.tr("§6✦ A doctrine waits: choose one in the Path screen"));
    if (level == ProgData.TORMENT_FROM) say(p, T.tr("§c✦ Torment is open: harder foes, richer rewards (Path screen)"));
    Feats.set(p, "level", "", level);
    refresh(p);
    if (level % 10 == 0) spike(p, level);
    changed(p);
  }

  /** Once a second for the cached vector (gear changes without an event); every five seconds for the long-running feats; the dirty state goes out at most once a second. */
  static void tick(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || get(p, "path") == 0) return;
    int t = p.tickCount;
    if (t % 20 == 13) {
      var old = BONUS.get(p.getUUID());
      var next = refresh(p);
      if (old != null && !java.util.Arrays.equals(old, next)) dirty(p);
      int tier = Might.tier(p);
      if (tier > geti(p, "tier")) {
        seti(p, "tier", tier);
        Feats.set(p, "tier", "", tier);
        if (tier > 1) spikeTier(p, tier);
      }
    }
    if (t % 100 == 57) Feats.crossing(p);
    if (DIRTY.remove(p.getUUID()) != null || t % 1200 == 31) sync(p);
  }

  // ------------------------------------------------------------------ network state

  private static final Map<UUID, Boolean> DIRTY = new ConcurrentHashMap<>();

  /** Something the Path screen shows changed: it goes to the client within a second. */
  static void dirty(ServerPlayer p) {
    DIRTY.put(p.getUUID(), Boolean.TRUE);
  }

  /** A state change that moves the bonus vector: recompute, rewrite the attributes, tell the client. */
  static void changed(ServerPlayer p) {
    refresh(p);
    Web.apply(p);
    Might.apply(p);
    sync(p);
  }

  static void sync(ServerPlayer p) {
    if (p.connection == null || !p.connection.hasChannel(ProgressNet.State.TYPE)) return;
    SYNCED.put(p.getUUID(), p.level().getGameTime());
    Perf.send(p, ProgressNet.state(p));
  }

  // ------------------------------------------------------------------ the power spike

  /** The numbers a spike compares: Power Level, health, damage a hit (tenths), speed (percent of a mortal's), blows turned away (percent). */
  static int[] sheet(ServerPlayer p) {
    var pulse = MightNet.build(p);
    return new int[] {pulse.power(), pulse.hp(), pulse.hit(), pulse.speed(), pulse.reduction()};
  }

  static void spike(ServerPlayer p, int level) {
    int[] now = sheet(p);
    int[] was = pg(p).getIntArray("sp").orElse(new int[0]);
    pg(p).putIntArray("sp", now);
    int slot = Math.clamp(level / 10 - 1, 0, 9);
    int[] hist = pg(p).getIntArray("hist").orElse(new int[10]);
    if (hist.length < 10) hist = java.util.Arrays.copyOf(hist, 10);
    hist[slot] = now[0];
    pg(p).putIntArray("hist", hist);
    play(p, T.tr("§6Blood Level %s", level), was.length == 5 && was[0] > 0 ? T.tr("§7Power Level %s → %s (%s%%)", was[0], now[0], String.format(java.util.Locale.ROOT, "%+d", Math.round(100.0 * (now[0] - was[0]) / was[0]))) : T.tr("§7Power Level %s", now[0]), 1f + level / 200f);
    if (was.length == 5)
      say(p, T.tr("§6✦ Power spike §7• health %s → %s • damage a hit %s → %s • speed %s%% → %s%%", was[1], now[1], was[2] / 10.0, now[2] / 10.0, was[3], now[3]));
    Feats.set(p, "resonance", "", java.util.Arrays.stream(resonance(p)).max().orElse(0));
  }

  static void spikeTier(ServerPlayer p, int tier) {
    play(p, T.tr(Might.TIER_NAME[tier]).withStyle(net.minecraft.ChatFormatting.LIGHT_PURPLE), T.tr("§7Your Power Level is now %s", Might.powerLevel(p)), 1.25f);
  }

  /** The cue: a title, a rising chord, a ring of light that opens round the player. One burst, never a tick effect. */
  static void play(ServerPlayer p, Component title, Component sub, float pitch) {
    if (p.connection != null) {
      p.connection.send(new net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket(8, 50, 20));
      p.connection.send(new net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket(sub));
      p.connection.send(new net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket(title));
    }
    if (p.level() instanceof ServerLevel l) {
      l.playSound(null, p.blockPosition(), SoundEvents.BEACON_POWER_SELECT, SoundSource.PLAYERS, 1.2f, pitch);
      l.playSound(null, p.blockPosition(), Sounds.get("level.up"), SoundSource.PLAYERS, 1f, .8f);
      for (int i = 0; i < 24; i++) {
        double a = i * Math.PI * 2 / 24;
        l.sendParticles(ParticleTypes.END_ROD, p.getX() + Math.cos(a) * 1.7, p.getY() + .1, p.getZ() + Math.sin(a) * 1.7, 0, Math.cos(a) * .12, .22, Math.sin(a) * .12, 1);
      }
      l.sendParticles(ParticleTypes.TOTEM_OF_UNDYING, p.getX(), p.getY() + 1, p.getZ(), 24, .4, .8, .4, .3);
    }
  }
}
