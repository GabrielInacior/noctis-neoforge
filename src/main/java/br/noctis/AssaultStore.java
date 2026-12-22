package br.noctis;

import java.util.Map;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;

/** The saved half of the attacks on settlements: cooldowns, broken treaties, scars, owed news and fates, inside {@link Realm}. */
final class AssaultStore {
  private AssaultStore() {}

  static void save(Realm r, CompoundTag t) {
    t.putLong("la", r.lastAssault);
    t.put("townCool", times(r.townCool));
    t.put("playerCool", times(r.playerCool));
    var br = new ListTag();
    for (var e : r.broken.entrySet()) {
      var c = new CompoundTag();
      c.putInt("k", e.getKey());
      c.putLong("t", e.getValue());
      br.add(c);
    }
    t.put("broken", br);
    var sc = new ListTag();
    for (var s : r.scars) {
      var c = new CompoundTag();
      c.putString("town", s.town.toString());
      if (s.jail != null) c.putString("jail", s.jail.toString());
      c.putIntArray("v", new int[] {s.attacker, s.defender, s.dead, s.tier.ordinal()});
      c.putLong("t", s.time);
      c.putLong("b", s.banner);
      var pr = new ListTag();
      for (var n : s.prisoners) pr.add(net.minecraft.nbt.StringTag.valueOf(n));
      c.put("pr", pr);
      sc.add(c);
    }
    t.put("scars", sc);
    var nw = new ListTag();
    for (var n : r.news) {
      var c = new CompoundTag();
      c.putString("p", n.player().toString());
      c.putString("town", n.town().toString());
      c.putString("site", n.site());
      c.putIntArray("v", new int[] {n.attacker(), n.defender(), n.tier().ordinal(), n.cause(), n.dead(), n.prisoners(), n.side(), n.silver(), n.standing(), n.taken() ? 1 : 0, n.foes(), n.foesLost()});
      nw.add(c);
    }
    t.put("news", nw);
    var ft = new ListTag();
    for (var f : r.fates) ft.add(net.minecraft.nbt.StringTag.valueOf(f.nemesis() + " " + f.tier().ordinal()));
    t.put("fates", ft);
  }

  static void load(Realm r, CompoundTag t) {
    r.lastAssault = t.getLongOr("la", 0);
    times(t.getListOrEmpty("townCool"), r.townCool);
    times(t.getListOrEmpty("playerCool"), r.playerCool);
    for (var x : t.getListOrEmpty("broken")) if (x instanceof CompoundTag c) r.broken.put(c.getIntOr("k", 0), c.getLongOr("t", 0));
    var tiers = Assaults.Tier.values();
    for (var x : t.getListOrEmpty("scars")) {
      if (!(x instanceof CompoundTag c) || r.scars.size() >= Assaults.MAX_SCARS) continue;
      var v = c.getIntArray("v").orElse(new int[4]);
      if (v.length < 4) continue;
      try {
        var s = new Assaults.Scar();
        s.town = UUID.fromString(c.getStringOr("town", ""));
        c.getString("jail").ifPresent(j -> s.jail = UUID.fromString(j));
        s.attacker = v[0];
        s.defender = v[1];
        s.dead = v[2];
        s.tier = tiers[Math.clamp(v[3], 0, tiers.length - 1)];
        s.time = c.getLongOr("t", 0);
        s.banner = c.getLongOr("b", Long.MIN_VALUE);
        for (var n : c.getListOrEmpty("pr")) n.asString().ifPresent(s.prisoners::add);
        r.scars.add(s);
      } catch (IllegalArgumentException ignored) {
      }
    }
    for (var x : t.getListOrEmpty("news")) {
      if (!(x instanceof CompoundTag c) || r.news.size() >= Assaults.MAX_PENDING) continue;
      var v = c.getIntArray("v").orElse(new int[12]);
      if (v.length < 12) continue;
      try {
        r.news.add(new Assaults.News(UUID.fromString(c.getStringOr("p", "")), UUID.fromString(c.getStringOr("town", "")), c.getStringOr("site", ""), v[0], v[1], tiers[Math.clamp(v[2], 0, tiers.length - 1)], v[3], v[4], v[5], v[6], v[7], v[8], v[9] == 1, v[10], v[11]));
      } catch (IllegalArgumentException ignored) {
      }
    }
    for (var x : t.getListOrEmpty("fates"))
      x.asString().ifPresent(s -> r.fates.add(new Realm.Fate(UUID.fromString(s.substring(0, 36)), tiers[Math.clamp(Integer.parseInt(s.substring(37)), 0, tiers.length - 1)])));
  }

  private static ListTag times(Map<UUID, Long> m) {
    var l = new ListTag();
    for (var e : m.entrySet()) {
      var c = new CompoundTag();
      c.putString("id", e.getKey().toString());
      c.putLong("t", e.getValue());
      l.add(c);
    }
    return l;
  }

  private static void times(ListTag l, Map<UUID, Long> out) {
    for (var x : l)
      if (x instanceof CompoundTag c)
        try {
          out.put(UUID.fromString(c.getStringOr("id", "")), c.getLongOr("t", 0));
        } catch (IllegalArgumentException ignored) {
        }
  }
}
