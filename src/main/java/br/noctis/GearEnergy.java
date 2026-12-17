package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/**
 * Blood Energy from gear. Four kinds of source feed the pact's {@code power} resource without a
 * victim or a rite: a trickle per second, energy per hit dealt, energy per kill, and energy when
 * struck. They come from three places that stack and are capped as a whole:
 *
 * <ul>
 *   <li>accessories: the stats {@code regen}, {@code nightRegen}, {@code dayRegen}, {@code hitEnergy},
 *       {@code hurtEnergy} of {@link Accessories.Piece} (and the older {@code killEnergy}, {@code cap}, {@code gain});
 *   <li>armour of the player's own pact: a small trickle per worn piece by tier, and a full-set bonus
 *       per bloodline that grows with the lowest tier in the set ({@link #PROFILE});
 *   <li>runes in sockets on the held weapon and on armour ({@link #RUNE}); quality scales them.
 * </ul>
 *
 * The lead's energy loop calls {@link #energyRegen} (energy per second) and {@link #energyOnHit}
 * (energy per hit) and should pass the results through {@code Noctis.gain}, which applies the Web,
 * accessory and rune multipliers and the capacity. Kills and being struck are handled here:
 * {@link #kill} is called from {@code Trinkets.kill} and the struck bonus is an event listener.
 * Fractions are kept in the player's data so slow trickles are not lost to rounding.
 * Numbers are documented in docs/BALANCE.md.
 */
final class GearEnergy {
  /** One bundle of sources. regen, night and day are energy per minute; the rest are per event. */
  record Src(double regen, double night, double day, double hit, double kill, double hurt) {
    static final Src NONE = new Src(0, 0, 0, 0, 0, 0);

    Src plus(Src o) {
      return new Src(regen + o.regen, night + o.night, day + o.day, hit + o.hit, kill + o.kill, hurt + o.hurt);
    }

    Src times(double k) {
      return new Src(regen * k, night * k, day * k, hit * k, kill * k, hurt * k);
    }

    boolean empty() {
      return regen == 0 && night == 0 && day == 0 && hit == 0 && kill == 0 && hurt == 0;
    }
  }

  static Src src(double regen, double night, double day, double hit, double kill, double hurt) {
    return new Src(regen, night, day, hit, kill, hurt);
  }

  /** Energy per minute written as a per-second stat. */
  static double pm(double perMinute) {
    return perMinute / 60.0;
  }

  // ------------------------------------------------------------------ caps
  /** Whole-gear ceilings: energy per minute from the trickle, per hit, per kill, per strike. */
  static final double MAX_REGEN_PM = 30, MAX_HIT = 3, MAX_KILL = 8, MAX_HURT = 4;

  // ------------------------------------------------------------------ armour
  /** Trickle of one worn piece of the player's own pact, per minute, by tier (Initiate to Eternal). */
  static final double[] PIECE_PM = {0.3, 0.6, 1.0, 1.5, 2.2};
  /** Full-set multiplier by the lowest tier worn. */
  static final double[] SET_K = {0.5, 1, 1.6, 2.4, 3.4};
  static final EquipmentSlot[] ARMOR = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

  /** Full-set bonus of each bloodline at the Adept tier; multiplied by {@link #SET_K}. */
  static final Map<String, Src> PROFILE = new HashMap<>();

  static {
    // vampires
    PROFILE.put("vesper", src(0, 0, 0, 0.5, 0, 0));
    PROFILE.put("strigoi", src(3, 3, 0, 0, 0, 0));
    PROFILE.put("lilin", src(5, 0, 0, 0, 0, 0));
    PROFILE.put("draugr", src(0, 0, 0, 0, 0, 0.8));
    // werewolves
    PROFILE.put("frost", src(0, 0, 0, 0.3, 0, 0.3));
    PROFILE.put("moonhowl", src(0, 6, 0, 0, 0, 0));
    PROFILE.put("bloodmaw", src(0, 0, 0, 0.4, 1.5, 0));
    PROFILE.put("thornhide", src(5, 0, 0, 0, 0, 0));
    PROFILE.put("bjorn", src(2, 0, 0, 0, 0, 0.6));
    // hunters
    PROFILE.put("dawn", src(0, 0, 6, 0, 0, 0));
    PROFILE.put("gunwarden", src(0, 0, 0, 0.4, 0, 0));
    PROFILE.put("arcanum", src(5, 0, 0, 0.2, 0, 0));
    PROFILE.put("nightblade", src(0, 0, 0, 0.5, 0, 0));
  }

  /** The trickle of every worn piece of the player's pact plus the full-set bonus. */
  static Src armour(ServerPlayer p) {
    int pact = get(p, "path");
    double pieces = 0;
    for (var slot : ARMOR) {
      var stack = p.getItemBySlot(slot);
      if (stack.isEmpty()) continue;
      int line = Bloodline.lineOf(stack);
      if (line < 0 || Bloodline.signature(stack) || Bloodline.pact(line) != pact) continue;
      pieces += PIECE_PM[Bloodline.tier(Runes.key(stack))];
    }
    var out = src(pieces, 0, 0, 0, 0, 0);
    int line = Bloodline.line(p);
    int tier = line < 0 ? -1 : Bloodline.set(p, line);
    if (tier >= 0) {
      var profile = PROFILE.get(Bloodline.LINES[line].id());
      if (profile != null) out = out.plus(profile.times(SET_K[Math.min(tier, SET_K.length - 1)]));
    }
    return out;
  }

  // ------------------------------------------------------------------ runes
  /** What one plain rune adds to its wearer (a Cracked one half, a Radiant one twice). */
  static final Map<Integer, Src> RUNE = new HashMap<>();

  static {
    RUNE.put(Runes.VITAE, src(2, 0, 0, 0, 1, 0));
    RUNE.put(Runes.FANG, src(0, 0, 0, 0.25, 0, 0));
    RUNE.put(Runes.AEGIS, src(0, 0, 0, 0, 0, 0.4));
    RUNE.put(Runes.GALE, src(2, 0, 0, 0, 0, 0));
    RUNE.put(Runes.LEECH, src(0, 0, 0, 0, 1, 0));
    RUNE.put(Runes.THORN, src(0, 0, 0, 0, 0, 0.3));
    RUNE.put(Runes.UMBRA, src(3, 0, 0, 0, 0, 0));
    RUNE.put(Runes.HASTE, src(0, 0, 0, 0.2, 0, 0));
    RUNE.put(Runes.WARD, src(0, 0, 0, 0, 0, 0.3));
    RUNE.put(Runes.SANGUIS, src(0, 0, 0, 0.3, 0, 0));
    RUNE.put(Runes.LUPUS, src(0, 3, 0, 0, 0, 0));
    RUNE.put(Runes.SOL, src(0, 0, 0, 0.3, 0, 0));
    RUNE.put(Runes.GLOAM, src(0, 3, 0, 0, 0, 0));
    RUNE.put(Runes.BRAND, src(0, 0, 0, 0.25, 0, 0));
    RUNE.put(Runes.CLARET, src(0, 0, 0, 0.2, 1, 0));
    RUNE.put(Runes.MIASMA, src(0, 3, 0, 0, 0, 0));
    RUNE.put(Runes.BARROW, src(0, 0, 0, 0, 0, 0.4));
    RUNE.put(Runes.HOARFROST, src(0, 0, 0, 0.25, 0, 0));
    RUNE.put(Runes.LUNAR, src(0, 3, 0, 0, 0, 0));
    RUNE.put(Runes.FRENZY, src(0, 0, 0, 0, 1.5, 0));
    RUNE.put(Runes.BRIAR, src(3, 0, 0, 0, 0, 0));
    RUNE.put(Runes.AURORA, src(0, 0, 3, 0, 0, 0));
    RUNE.put(Runes.POWDER, src(0, 0, 0, 0.25, 0, 0));
    RUNE.put(Runes.SHADE, src(0, 0, 0, 0.3, 0, 0));
  }

  /** Runes on the held weapon and on armour, with their pact rules and quality applied. Capped per kind. */
  static Src runes(ServerPlayer p) {
    var sum = Src.NONE;
    for (var e : RUNE.entrySet()) {
      double power = Runes.power(p, e.getKey());
      if (power > 0) sum = sum.plus(e.getValue().times(power));
    }
    return src(Math.min(12, sum.regen), Math.min(12, sum.night), Math.min(12, sum.day), Math.min(1.2, sum.hit), Math.min(4, sum.kill), Math.min(1.5, sum.hurt));
  }

  /** The runes of one stack, for its tooltip (no pact rules). */
  static Src runesOf(ItemStack stack) {
    var sum = Src.NONE;
    for (int entry : Runes.runes(stack)) {
      var one = RUNE.get(Runes.idOf(entry));
      if (one != null) sum = sum.plus(one.times(Runes.scale(entry)));
    }
    return sum;
  }

  // ------------------------------------------------------------------ accessories
  /** The energy stats of worn pieces, by id (client safe). kill and capacity are described by the piece itself. */
  static Src accessoriesOf(List<String> ids) {
    var sum = Src.NONE;
    for (var id : ids) {
      var piece = Accessories.BY_ID.get(id);
      if (piece != null) sum = sum.plus(of(piece.stats()));
    }
    return sum;
  }

  static Src of(Map<String, Double> stats) {
    return src(stats.getOrDefault("regen", 0.) * 60, stats.getOrDefault("nightRegen", 0.) * 60, stats.getOrDefault("dayRegen", 0.) * 60, stats.getOrDefault("hitEnergy", 0.), stats.getOrDefault("killEnergy", 0.), stats.getOrDefault("hurtEnergy", 0.));
  }

  /** Energy stats of the twelve original amulets, whose effects otherwise live in {@code Trinkets}. */
  static Map<String, Double> old(String id) {
    return switch (id) {
      case "fang_pendant" -> Accessories.s("hitEnergy", .25);
      case "pelt_totem" -> Accessories.s("hurtEnergy", .4);
      case "grave_charm" -> Accessories.s("killEnergy", 2);
      case "ghostlight_locket" -> Accessories.s("regen", pm(2.5));
      case "rimeheart_amulet" -> Accessories.s("regen", pm(3));
      case "bone_ward" -> Accessories.s("hurtEnergy", .5);
      case "ember_heart" -> Accessories.s("hitEnergy", .3);
      case "zealots_seal" -> Accessories.s("hitEnergy", .25);
      case "blood_moon_pendant" -> Accessories.s("nightRegen", pm(6));
      case "wolfking_torc" -> Accessories.s("hitEnergy", .5);
      case "inquisitor_rosary" -> Accessories.s("regen", pm(3.5));
      case "seraph_feather" -> Accessories.s("regen", pm(12));
      default -> Map.of();
    };
  }

  static Src accessories(ServerPlayer p) {
    return src(Accessories.stat(p, "regen") * 60, Accessories.stat(p, "nightRegen") * 60, Accessories.stat(p, "dayRegen") * 60, Accessories.stat(p, "hitEnergy"), 0, Accessories.stat(p, "hurtEnergy"));
  }

  /** Accessories, armour and runes together, before the whole-gear caps. */
  static Src total(ServerPlayer p) {
    return accessories(p).plus(armour(p)).plus(runes(p));
  }

  // ------------------------------------------------------------------ the two hooks
  /** Blood Energy per second from gear: accessories, armour of the player's pact and runes. Zero without a pact. */
  static float energyRegen(ServerPlayer p) {
    if (get(p, "path") == 0) return 0;
    var s = total(p);
    boolean night = !p.level().isBrightOutside();
    boolean day = !night && p.level().canSeeSky(p.blockPosition());
    double perMinute = s.regen + (night ? s.night : 0) + (day ? s.day : 0);
    return (float) (Math.min(MAX_REGEN_PM, perMinute) / 60.0);
  }

  /** Blood Energy per melee or ranged hit dealt, from gear. Zero without a pact. */
  static float energyOnHit(ServerPlayer p) {
    if (get(p, "path") == 0) return 0;
    return (float) Math.min(MAX_HIT, total(p).hit);
  }

  // ------------------------------------------------------------------ kills and strikes (handled here)
  /** Adds a fraction of energy, keeping the remainder in the player's data. */
  static void give(ServerPlayer p, double amount) {
    if (amount <= 0) return;
    float acc = data(p).getFloatOr("gearfrac", 0f) + (float) amount;
    int whole = (int) acc;
    data(p).putFloat("gearfrac", acc - whole);
    if (whole > 0) gain(p, whole);
  }

  /** Called from {@code Trinkets.kill}: energy per kill from armour sets and runes (accessories keep their own killEnergy). */
  static void kill(ServerPlayer p) {
    if (get(p, "path") == 0) return;
    var s = armour(p).plus(runes(p));
    give(p, Math.min(MAX_KILL, s.kill));
  }

  static void hurt(LivingDamageEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || e.getHealthDamage() <= 0 || get(p, "path") == 0 || e.getSource().getEntity() == null) return;
    long time = p.level().getGameTime();
    if (time - data(p).getLongOr("gearhurt", -100L) < 10) return;
    double energy = Math.min(MAX_HURT, total(p).hurt);
    if (energy <= 0) return;
    data(p).putLong("gearhurt", time);
    give(p, energy);
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(GearEnergy::hurt);
    NeoForge.EVENT_BUS.addListener(GearEnergy::tooltip);
  }

  // ------------------------------------------------------------------ text
  static String num(double v) {
    if (v >= 10 || Math.abs(v - Math.round(v)) < .005) return String.valueOf(Math.round(v));
    String s = String.format(Locale.ROOT, "%.2f", v);
    if (s.endsWith("0")) s = s.substring(0, s.length() - 1);
    return s;
  }

  /** "+3 energy per minute; +0.5 energy per hit" and so on, only the non-zero parts. */
  static MutableComponent describe(Src s) {
    var parts = new ArrayList<Component>();
    if (s.regen > 0) parts.add(T.tr("+%s energy per minute", num(s.regen)));
    if (s.night > 0) parts.add(T.tr("+%s energy per minute at night", num(s.night)));
    if (s.day > 0) parts.add(T.tr("+%s energy per minute by day", num(s.day)));
    if (s.hit > 0) parts.add(T.tr("+%s energy per hit", num(s.hit)));
    if (s.kill > 0) parts.add(T.tr("+%s energy per kill", num(s.kill)));
    if (s.hurt > 0) parts.add(T.tr("+%s energy when struck", num(s.hurt)));
    var out = Component.empty();
    for (int i = 0; i < parts.size(); i++) {
      if (i > 0) out.append("; ");
      out.append(parts.get(i));
    }
    return out;
  }

  static final int COLOR = 0xc79bff;

  /** Called by {@code Accessories.tooltip} for each piece. */
  static void pieceLines(List<Component> tip, Accessories.Piece piece) {
    var s = of(piece.stats());
    // Pieces whose own text already speaks of energy (kills, capacity) are not told twice.
    if (piece.info().contains("energy")) s = src(s.regen, s.night, s.day, s.hit, 0, s.hurt);
    if (!s.empty()) tip.add(T.tr("Energy: %s", describe(s)).withColor(COLOR));
  }

  /** The energy line of the Accessories screen: what the worn pieces give, or null when nothing. */
  static Component accessorySummary(List<String> ids) {
    var s = accessoriesOf(ids);
    return s.empty() ? null : T.tr("Energy: %s", describe(s)).withColor(COLOR);
  }

  static void tooltip(ItemTooltipEvent e) {
    var stack = e.getItemStack();
    if (stack.isEmpty()) return;
    var tip = e.getToolTip();
    int rune = Runes.rune(stack);
    if (rune >= 0) {
      var one = RUNE.get(rune);
      if (one != null) tip.add(T.tr("Energy: %s", describe(one.times(Runes.scale(Runes.entry(rune, Runes.quality(stack)))))).withColor(COLOR));
      return;
    }
    int line = Bloodline.lineOf(stack);
    if (line >= 0 && !Bloodline.signature(stack) && stack.has(DataComponents.EQUIPPABLE)) {
      int tier = Bloodline.tier(Runes.key(stack));
      tip.add(T.tr("Each piece: %s", describe(src(PIECE_PM[tier], 0, 0, 0, 0, 0))).withColor(COLOR));
      var profile = PROFILE.get(Bloodline.LINES[line].id());
      if (profile != null) tip.add(T.tr("Full set: %s", describe(profile.times(SET_K[tier]))).withColor(COLOR));
    }
    if (Runes.sockets(stack) > 0) {
      var s = runesOf(stack);
      if (!s.empty()) tip.add(T.tr("Energy: %s", describe(s)).withColor(COLOR));
    }
  }
}
