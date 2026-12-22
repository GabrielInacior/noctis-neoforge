package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Glyphs: what the mastery of an art writes into it (docs/PROGRESSION.md "Depth round"). {@link Mastery} gives every art five ranks from use;
 * rank 2 opens one glyph slot and rank 5 (Paragon) a second. A glyph is chosen from the nine of {@code glyphs.json}: six change what a hit does
 * (it pierces, arcs, bursts, leaves embers, siphons, surges) and are for attacks; three change what the art costs and how it recovers (quicken,
 * focus, ward) and fit anything. Slots are kept per art in {@code noctis.pg.gl}; the first fill of a slot is free, changing a filled slot costs
 * {@code rebind} Renown a rank of the art.
 *
 * <p>A glyph rides on the hits of the cast it belongs to: {@link Spellcraft#hit} calls {@link #rider} for a discrete hit while
 * {@link Mastery#current} names the art, and the rider's own hits go back through {@link Spellcraft#hit} (friend and foe, powerMult, the per-target
 * ceiling and the sixteen-hits-a-second backstop all apply) with the guard {@link #busy}, so a glyph never triggers a glyph. Embers is the one
 * glyph with a life of its own: a bounded list of fields (one per player, 24 in the world) walked once every ten ticks, and only when it is not empty.
 */
final class Glyphs {
  private Glyphs() {}

  static void init() {
    NeoForge.EVENT_BUS.addListener(ServerTickEvent.Post.class, Perf.w("Glyphs.fields", Glyphs::tick));
  }

  // ------------------------------------------------------------------ the slots

  /** Slots open to an art at this Mastery rank. */
  static int slots(int rank) {
    int n = 0;
    for (int r : ProgData.GLYPH_RANK) if (rank >= r) n++;
    return n;
  }

  private static CompoundTag gl(Player p) {
    var pg = Progress.pg(p);
    if (!pg.contains("gl")) pg.put("gl", new CompoundTag());
    return pg.getCompound("gl").orElseThrow();
  }

  /** Both slots of an art in one int: glyph index plus one in each byte (0 for empty). */
  static int packed(Player p, String art) {
    return gl(p).getIntOr(art, 0);
  }

  static int at(int packed, int slot) {
    return (packed >> (8 * slot) & 255) - 1;
  }

  static boolean has(Player p, String art, String glyph) {
    int g = ProgData.GLYPH_AT.getOrDefault(glyph, -2), pk = packed(p, art);
    return g >= 0 && (at(pk, 0) == g || at(pk, 1) == g);
  }

  static boolean allowed(Arts.Art a, ProgData.Glyph g) {
    return !g.attack() || a.kind() == Arts.Kind.ATTACK;
  }

  /** Slots filled across every art of the player. */
  static int equipped(Player p) {
    int n = 0;
    for (var k : gl(p).keySet()) {
      int pk = gl(p).getIntOr(k, 0);
      if (at(pk, 0) >= 0) n++;
      if (at(pk, 1) >= 0) n++;
    }
    return n;
  }

  /** 0 set, 1 the art is not known, 2 the slot is not open, 3 the glyph does not fit the art, 4 the art already carries it, 5 not enough Renown. glyph -1 empties the slot. */
  static int set(ServerPlayer p, int art, int slot, int glyph) {
    if (art < 0 || art >= Arts.ALL.size() || slot < 0 || slot > 1 || glyph < -1 || glyph >= ProgData.GLYPHS.size()) return 3;
    var a = Arts.ALL.get(art);
    if (get(p, "path") == 0 || !Arts.unlocked(p, a)) return 1;
    int rank = Mastery.level(p, a.id());
    if (slot >= slots(rank)) return 2;
    int pk = packed(p, a.id()), old = at(pk, slot);
    if (glyph == old) return 0;
    if (glyph >= 0) {
      if (!allowed(a, ProgData.GLYPHS.get(glyph))) return 3;
      if (at(pk, 1 - slot) == glyph) return 4;
      if (old >= 0 && !Progress.spend(p, ProgData.GLYPH_REBIND * Math.max(1, rank))) return 5;
    }
    int next = pk & ~(255 << (8 * slot)) | (glyph + 1) << (8 * slot);
    if (next == 0) gl(p).remove(a.id());
    else gl(p).putInt(a.id(), next);
    if (glyph >= 0) say(p, T.tr("§6✦ Glyph %s §7set on %s", ProgData.text("glyph", ProgData.GLYPHS.get(glyph).id(), "name"), a.title()));
    Feats.set(p, "glyphs", "", equipped(p));
    Progress.changed(p);
    Arts.sync(p);
    return 0;
  }

  static net.minecraft.network.chat.Component why(int code) {
    return switch (code) {
      case 0 -> null;
      case 1 -> T.tr("§7You do not know that art.");
      case 2 -> T.tr("§7That art has not mastered enough for a second glyph.");
      case 3 -> T.tr("§7That glyph does not fit this art.");
      case 4 -> T.tr("§7The art already carries that glyph.");
      default -> T.tr("§7Not enough Renown to rebind the glyph.");
    };
  }

  // ------------------------------------------------------------------ what the glyphs do to a cast

  /** Share of the energy cost a cast still pays: focus takes a share off. */
  static float cost(Player p, String art) {
    return has(p, art, "focus") ? 1 - (float) ProgData.GLYPHS.get(ProgData.GLYPH_AT.get("focus")).n("cost") : 1f;
  }

  static float cooldown(Player p, String art) {
    return has(p, art, "quicken") ? 1 - (float) ProgData.GLYPHS.get(ProgData.GLYPH_AT.get("quicken")).n("cooldown") : 1f;
  }

  /** On a cast that went through (Mastery.gain): surge gives energy back, ward wraps the caster in absorption. */
  static void cast(ServerPlayer p, Arts.Art a) {
    int pk = packed(p, a.id());
    if (pk == 0) return;
    for (int s = 0; s < 2; s++) {
      int gi = at(pk, s);
      if (gi < 0) continue;
      var g = ProgData.GLYPHS.get(gi);
      if (g.id().equals("surge")) Noctis.gain(p, Math.round(Arts.cost(p, a) * (float) g.n("refund")));
      else if (g.id().equals("ward")) SpellKit.shield(p, p.getMaxHealth() * (float) g.n("absorb"), (int) g.n("ticks"));
    }
  }

  private static boolean busy;

  /** The hits of an art that carries glyphs: called by {@link Spellcraft#hit} after a discrete hit landed. {@code base} is the hit before the caster's power, {@code dealt} what the target took. */
  static void rider(ServerPlayer p, LivingEntity t, float base, Spellcraft.Element el, float dealt) {
    var art = Mastery.current();
    if (art == null || busy) return;
    int pk = packed(p, art.id());
    if (pk == 0) return;
    busy = true;
    try {
      for (int s = 0; s < 2; s++) {
        int gi = at(pk, s);
        if (gi < 0) continue;
        var g = ProgData.GLYPHS.get(gi);
        float share = (float) g.n("share");
        switch (g.id()) {
          case "siphon" -> p.heal(Math.min(dealt * (float) g.n("heal"), p.getMaxHealth() * .03f));
          case "pierce" -> {
            var look = p.getLookAngle();
            LivingEntity best = null;
            double bd = 1e9;
            for (var f : SpellKit.foes(p, t.position(), g.n("reach"), 8)) {
              if (f == t) continue;
              var d = f.position().subtract(t.position());
              double len = d.length();
              if (len > .3 && len < bd && d.scale(1 / len).dot(look) > .5) {
                best = f;
                bd = len;
              }
            }
            if (best != null) Spellcraft.hit(p, best, base * share, el);
          }
          case "arc", "burst" -> {
            int n = 0, cap = (int) g.n("count");
            for (var f : SpellKit.foes(p, t.position(), g.n("reach"), cap + 1)) {
              if (f == t) continue;
              Spellcraft.hit(p, f, base * share, el);
              if (++n >= cap) break;
            }
          }
          case "embers" -> field(p, t.position(), base * share, el, g.n("reach"), (int) g.n("life"));
          default -> {}
        }
      }
    } finally {
      busy = false;
    }
  }

  // ------------------------------------------------------------------ embers

  record Field(UUID owner, ResourceKey<Level> dim, Vec3 at, long until, float base, Spellcraft.Element el, double reach) {}

  static final List<Field> FIELDS = new ArrayList<>();
  static final int MAX_FIELDS = 24, EVERY = 10;

  static void field(ServerPlayer p, Vec3 at, float base, Spellcraft.Element el, double reach, int life) {
    FIELDS.removeIf(f -> f.owner.equals(p.getUUID()));
    if (FIELDS.size() >= MAX_FIELDS) FIELDS.removeFirst();
    FIELDS.add(new Field(p.getUUID(), p.level().dimension(), at, now(p) + life, base, el, reach));
  }

  static void tick(ServerTickEvent.Post e) {
    if (FIELDS.isEmpty() || e.getServer().getTickCount() % EVERY != 0) return;
    var server = e.getServer();
    var it = FIELDS.iterator();
    while (it.hasNext()) {
      var f = it.next();
      var p = server.getPlayerList().getPlayer(f.owner);
      var l = server.getLevel(f.dim);
      if (p == null || l == null || l.getGameTime() > f.until || !p.isAlive()) {
        it.remove();
        continue;
      }
      Arts.ring(l, f.at, f.reach, ParticleTypes.FLAME, 8);
      int n = 0;
      for (var foe : SpellKit.foes(p, f.at, f.reach, 4)) if (n++ < 4) Spellcraft.hit(p, foe, f.base, f.el, "glyph:embers", EVERY - 2);
    }
  }
}
