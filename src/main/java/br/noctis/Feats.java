package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;

/**
 * Feats: data-driven goals ({@code data/noctis/progression/feats.json}). Every feat is a counter and a target: the counter is named by its
 * {@code kind} (and {@code key}), some counters add (kills) and some keep the best value (the level, the length of a streak), and a feat is
 * done when its counter reaches the target. A feat pays Renown, sometimes a Blood Web point (the table is capped), and sometimes a title.
 * Hooks call {@link #add} and {@link #set}; nothing here scans: an event looks up the feats of its kind and compares one integer.
 *
 * <p>The gameplay hooks live at the events the game already has: a kill (Noctis.kill, through {@link Progress#kill}), a cast
 * ({@link Mastery#gain}), a level ({@link Web#gainXp}), a boss's first blow ({@link #engage}) and, every five seconds, a check of the Gehena crossing.
 */
final class Feats {
  private Feats() {}

  /** Feats of each counter kind, by index into {@link ProgData#FEATS}. */
  private static final Map<String, List<Integer>> BY_KIND = new HashMap<>();

  static {
    if (ProgData.FEATS.size() > 63) throw new IllegalStateException("feats are kept in one long: at most 63");
    for (int i = 0; i < ProgData.FEATS.size(); i++) BY_KIND.computeIfAbsent(ProgData.FEATS.get(i).kind(), k -> new ArrayList<>()).add(i);
  }

  static String counter(ProgData.Feat f) {
    return f.key().isEmpty() ? f.kind() : f.kind() + ":" + f.key();
  }

  private static CompoundTag cnt(Player p) {
    var pg = Progress.pg(p);
    if (!pg.contains("cnt")) pg.put("cnt", new CompoundTag());
    return pg.getCompound("cnt").orElseThrow();
  }

  static int count(Player p, int feat) {
    return cnt(p).getIntOr(counter(ProgData.FEATS.get(feat)), 0);
  }

  static boolean done(Player p, int feat) {
    return (Progress.pg(p).getLongOr("feats", 0) & 1L << feat) != 0;
  }

  static int doneCount(Player p) {
    return Long.bitCount(Progress.pg(p).getLongOr("feats", 0));
  }

  /** Adds to the counter of a kind and key and completes the feats it reaches. */
  static void add(ServerPlayer p, String kind, String key, int n) {
    if (n <= 0) return;
    var c = cnt(p);
    String name = key.isEmpty() ? kind : kind + ":" + key;
    c.putInt(name, (int) Math.min(Integer.MAX_VALUE / 2, (long) c.getIntOr(name, 0) + n));
    check(p, kind, name);
  }

  /** Keeps the best value of a counter (a level, a streak, a rank) and completes the feats it reaches. */
  static void set(ServerPlayer p, String kind, String key, int v) {
    var c = cnt(p);
    String name = key.isEmpty() ? kind : kind + ":" + key;
    if (v <= c.getIntOr(name, 0)) return;
    c.putInt(name, v);
    check(p, kind, name);
  }

  private static void check(ServerPlayer p, String kind, String name) {
    var list = BY_KIND.get(kind);
    if (list == null) return;
    int value = cnt(p).getIntOr(name, 0);
    for (int i : list) {
      var f = ProgData.FEATS.get(i);
      if (counter(f).equals(name) && !done(p, i) && value >= f.target()) complete(p, i);
    }
    Progress.dirty(p);
  }

  static void complete(ServerPlayer p, int i) {
    var f = ProgData.FEATS.get(i);
    var pg = Progress.pg(p);
    pg.putLong("feats", pg.getLongOr("feats", 0) | 1L << i);
    say(p, T.tr("§6✦ Feat §f%s §7• %s", ProgData.text("feat", f.id(), "name"), ProgData.text("feat", f.id(), "text")));
    p.level().playSound(null, p.blockPosition(), Sounds.get("ui.art_equip"), SoundSource.PLAYERS, .9f, 1.4f);
    Progress.addRenown(p, f.renown());
    Progress.grantPoints(p, f.points());
    if (f.title()) {
      say(p, T.tr("§6✦ Title earned: §f%s", ProgData.text("feat", f.id(), "name")));
      if (Progress.title(p) < 0) Progress.setTitle(p, i);
    }
    Progress.dirty(p);
  }

  // ------------------------------------------------------------------ the events

  /** The key under which a boss or Nemesis remembers how many blows the player had taken when the fight began. */
  static String fightKey(ServerPlayer p) {
    return "pgf" + p.getStringUUID().substring(0, 8);
  }

  static boolean nemesis(LivingEntity e) {
    return !e.getPersistentData().getStringOr("noctisNemesis", "").isEmpty();
  }

  /** The first blow a player lands on a boss or a Nemesis starts the count of blows taken for the flawless feats. */
  static void engage(LivingDamageEvent.Post e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p) || get(p, "path") == 0) return;
    var t = e.getEntity();
    if (t == p || Web.bossKey(t) < 0 && !nemesis(t)) return;
    var d = t.getPersistentData();
    String k = fightKey(p);
    if (!d.contains(k)) d.putInt(k, Progress.geti(p, "hits"));
  }

  static void kill(ServerPlayer p, LivingEntity victim) {
    // what a player can build or summon at will counts for nothing, as it pays no Blood XP (Web.cheapSpawn): no farm fills a feat
    boolean cheap = Web.cheapSpawn(victim);
    if (!cheap) countKill(p, victim);
    bigKill(p, victim, cheap);
  }

  private static void countKill(ServerPlayer p, LivingEntity victim) {
    add(p, "kills", "", 1);
    var dim = p.level().dimension();
    if (dim == net.minecraft.world.level.Level.NETHER) add(p, "dim", "nether", 1);
    else if (dim == net.minecraft.world.level.Level.END) add(p, "dim", "end", 1);
    else if (dim == Gehena.KEY) add(p, "dim", "gehena", 1);
    long t = now(p);
    var pg = Progress.pg(p);
    pg.putInt("kn", t - pg.getLongOr("kw", 0) > 300 ? 1 : pg.getIntOr("kn", 0) + 1);
    if (t - pg.getLongOr("kw", 0) > 300) pg.putLong("kw", t);
    set(p, "streak", "", pg.getIntOr("kn", 0));
    pg.putInt("kn2", t - pg.getLongOr("kw2", 0) > 600 ? 1 : pg.getIntOr("kn2", 0) + 1);
    if (t - pg.getLongOr("kw2", 0) > 600) pg.putLong("kw2", t);
    set(p, "streak30", "", pg.getIntOr("kn2", 0));
    var tag = victim.getPersistentData();
    if (tag.getIntOr("mightElite", 0) != 0) {
      add(p, "elites", "", 1);
      Progress.addRenown(p, Progress.paid(p, ProgData.RENOWN.get("elite").getAsInt()));
    }
  }

  private static void bigKill(ServerPlayer p, LivingEntity victim, boolean cheap) {
    var pg = Progress.pg(p);
    var tag = victim.getPersistentData();
    int key = Web.bossKey(victim);
    boolean boss = key >= 0, named = nemesis(victim);
    if (!boss && !named) return;
    if (boss) {
      long seen = pg.getLongOr("bs", 0);
      boolean first = (seen & 1L << (key & 63)) == 0;
      pg.putLong("bs", seen | 1L << (key & 63));
      Progress.addRenown(p, Progress.paid(p, first ? ProgData.RENOWN.get("bossFirst").getAsInt() + Web.level(p) / 4 : ProgData.RENOWN.get("bossRepeat").getAsInt()));
      set(p, "bosses", "", Long.bitCount(data(p).getLongOr("bossxp", 0)));
    }
    if (named) {
      add(p, "nemesis", "", 1);
      Progress.addRenown(p, Progress.paid(p, ProgData.RENOWN.get("nemesis").getAsInt()));
    }
    String k = fightKey(p);
    if (tag.contains(k) && tag.getIntOr(k, -1) == Progress.geti(p, "hits")) {
      add(p, boss ? "flawless_boss" : "flawless_nemesis", "", 1);
      Progress.addRenown(p, Progress.paid(p, ProgData.RENOWN.get("flawless").getAsInt()));
    }
    if (p.getHealth() < p.getMaxHealth() * .2f) add(p, "thread", "", 1);
    Progress.tormentCleared(p);
  }

  /** Counts the arts at the top rank (called when an art reaches it). */
  static void mastered(ServerPlayer p) {
    int n = 0;
    for (var a : Arts.ALL) if (Mastery.mastered(p, a.id())) n++;
    set(p, "mastered", "", n);
  }

  /** Called on every cast: one counter and nothing else. */
  static void cast(ServerPlayer p) {
    add(p, "casts", "", 1);
  }

  /** Crossing Gehena in a day: the farthest the player has got from where the day began, in blocks, while in Gehena. Cheap: five seconds apart, two subtractions. */
  static void crossing(ServerPlayer p) {
    if (p.level().dimension() != Gehena.KEY) return;
    var pg = Progress.pg(p);
    long t = now(p);
    if (!pg.contains("gt") || t - pg.getLongOr("gt", 0) > 24000) {
      pg.putLong("gt", t);
      pg.putInt("gx", p.getBlockX());
      pg.putInt("gz", p.getBlockZ());
      return;
    }
    set(p, "gehena_day", "", Math.max(Math.abs(p.getBlockX() - pg.getIntOr("gx", 0)), Math.abs(p.getBlockZ() - pg.getIntOr("gz", 0))));
  }
}
