package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.Holder;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * What a transformation is worth. While a form lasts the body is stronger in the plain numbers a player can feel: more health, harder
 * blows, thicker skin, longer stride. The size of the gift comes from the pact (vampires bleed power into speed and wounds, werewolves into
 * bulk and fury, hunters into armour and reach), from the bloodline, from the stage of the form and from the form's mastery
 * (+6% a level). The greater forms (ancient, primal) hand out half again as much. Every modifier is transient and removed the moment
 * the form ends, so nothing can stack or outlive it.
 */
final class FormStats {
  private FormStats() {}

  private static final AttributeModifier.Operation ADD = AttributeModifier.Operation.ADD_VALUE;
  private static final AttributeModifier.Operation MUL = AttributeModifier.Operation.ADD_MULTIPLIED_BASE;

  /** One bonus: the attribute, the modifier id, the amount, how it combines and the label the chat line shows. */
  record Stat(Holder<Attribute> attribute, String id, double value, AttributeModifier.Operation op, String label) {}

  private static double at(int stage, double a, double b, double c) {
    return stage <= 1 ? a : stage == 2 ? b : c;
  }

  /** The bonuses of a form: pact f, bloodline, stage 1-3, a multiplier for mastery and form rank. */
  static List<Stat> profile(int f, int line, int stage, double k) {
    int s = Math.max(1, Math.min(3, stage));
    double hp, dmg, armor, tough = 0, speed, kb, step = 0, jump = 0, reach = 0, atkSpeed = 0, sneak = 0;
    switch (f) {
      case 1 -> {   // vampire: quick, sharp and hard to put down
        hp = at(s, 4, 8, 14); dmg = at(s, 1, 3, 5); armor = at(s, 0, 2, 4); speed = at(s, .15, .12, .10); kb = at(s, 0, .2, .4);
        atkSpeed = at(s, 0, .05, .10);
      }
      case 2 -> {   // werewolf: bulk, fury and a long stride
        hp = at(s, 6, 12, 20); dmg = at(s, 2, 5, 8); armor = at(s, 1, 3, 5); speed = at(s, .10, .18, .25); kb = at(s, .1, .3, .5);
        step = at(s, .4, .6, .9); jump = at(s, 0, .1, .2); atkSpeed = at(s, .05, .10, .15);
      }
      default -> {  // hunter: the armour is the form
        hp = at(s, 4, 8, 12); dmg = at(s, 1, 3, 5); armor = at(s, 4, 8, 12); tough = at(s, 1, 2, 4); speed = 0; kb = at(s, .3, .5, .7);
        reach = at(s, .5, .75, 1); atkSpeed = at(s, .10, .15, .20);
      }
    }
    switch (line) {
      case Bloodline.VESPER -> { hp += 2 * s; armor += 1; }
      case Bloodline.STRIGOI -> { dmg += s; speed += .03 * s; }
      case Bloodline.LILIN -> { speed += .05 * s; sneak += .2 + .1 * s; }
      case Bloodline.DRAUGR -> { hp += 3 * s; armor += s; kb += .15; speed -= .05; }
      case Bloodline.FROST -> { armor += s; kb += .1; hp += 2 * s; }
      case Bloodline.MOONHOWL -> { speed += .04 * s; jump += .05 * s; step += .2; }
      case Bloodline.BLOODMAW -> { dmg += s; atkSpeed += .05 * s; }
      case Bloodline.THORNHIDE -> { hp += 3 * s; armor += s; }
      case Bloodline.BJORN -> { hp += 4 * s; kb += .1 * s; dmg += s; }
      case Bloodline.DAWN -> { hp += 2 * s; armor += 1; }
      case Bloodline.GUNWARDEN -> { armor += 1.5 * s; reach += .5; }
      case Bloodline.ARCANUM -> { reach += .5 * s; speed += .03 * s; }
      case Bloodline.NIGHTBLADE -> { speed += .04 * s; atkSpeed += .05 * s; sneak += .3; }
      default -> {}
    }
    var out = new ArrayList<Stat>();
    out.add(new Stat(Attributes.MAX_HEALTH, "form_health", Math.round(hp * k), ADD, T.n("max health")));
    out.add(new Stat(Attributes.ATTACK_DAMAGE, "form_damage", Math.round(dmg * k * 2) / 2.0, ADD, T.n("damage")));
    out.add(new Stat(Attributes.ARMOR, "form_armor", Math.round(armor * k * 2) / 2.0, ADD, T.n("armor")));
    out.add(new Stat(Attributes.ARMOR_TOUGHNESS, "form_tough", Math.round(tough * k * 2) / 2.0, ADD, T.n("toughness")));
    out.add(new Stat(Attributes.MOVEMENT_SPEED, "form_stride", Math.round(speed * k * 100) / 100.0, MUL, T.n("speed")));
    out.add(new Stat(Attributes.KNOCKBACK_RESISTANCE, "form_anchor", Math.min(.9, Math.round(kb * k * 100) / 100.0), ADD, T.n("knockback resistance")));
    out.add(new Stat(Attributes.STEP_HEIGHT, "form_step", Math.round(step * k * 10) / 10.0, ADD, T.n("step height")));
    out.add(new Stat(Attributes.JUMP_STRENGTH, "form_leap", Math.round(jump * k * 100) / 100.0, ADD, T.n("jump")));
    out.add(new Stat(Attributes.ENTITY_INTERACTION_RANGE, "form_reach", Math.round(reach * k * 100) / 100.0, ADD, T.n("reach")));
    out.add(new Stat(Attributes.ATTACK_SPEED, "form_tempo", Math.round(atkSpeed * k * 100) / 100.0, MUL, T.n("attack speed")));
    out.add(new Stat(Attributes.SNEAKING_SPEED, "form_creep", Math.round(sneak * k * 100) / 100.0, ADD, T.n("sneaking speed")));
    return out;
  }

  /** 1 for a pact's own form, more for the greater forms; mastery adds 6% a level. */
  static double rank(ServerPlayer p) {
    var art = Arts.index(data(p).getStringOr("formart", ""));
    double k = 1;
    if (art >= 0) {
      var a = Arts.ALL.get(art);
      String id = a.id();
      if (id.equals("ancient_form") || id.equals("primal_form")) k = 1.5;
      k *= 1 + .06 * Math.min(10, Mastery.level(p, a));
    }
    return k;
  }

  /** Apply the form's bonuses (or take them all away). Called every half second. */
  static void apply(ServerPlayer p, boolean on) {
    int f = get(p, "path");
    double before = p.getMaxHealth();
    var stats = on && f > 0 ? profile(f, Bloodline.line(p), stage(p), rank(p)) : List.<Stat>of();
    if (stats.isEmpty()) {
      for (var s : profile(1, -1, 1, 1)) Bloodline.modifier(p, s.attribute, s.id, 0, s.op);
    } else {
      for (var s : stats) Bloodline.modifier(p, s.attribute, s.id, s.value, s.op);
    }
    double after = p.getMaxHealth();
    if (after > before) p.heal((float) (after - before));          // the new hearts arrive full
    else if (p.getHealth() > after) p.setHealth((float) after);
  }

  /** "+14 max health, +5 damage ..." for the chat line when a form begins. */
  static String summary(ServerPlayer p) {
    return describe(get(p, "path"), Bloodline.line(p), stage(p), rank(p));
  }

  /** The same line for any pact, bloodline, stage and mastery multiplier (the Blood Web tooltip uses it on the client). */
  static String describe(int f, int line, int stage, double k) {
    var parts = new ArrayList<String>();
    for (var s : profile(f, line, stage, k)) {
      if (s.value == 0) continue;
      boolean pct = s.op == MUL;
      double v = pct ? Math.round(s.value * 100) : s.value;
      String num = v == Math.floor(v) ? String.valueOf((long) v) : String.valueOf(v);
      parts.add((v >= 0 ? "+" : "") + num + (pct ? "% " : " ") + s.label);
    }
    return String.join(", ", parts);
  }
}
