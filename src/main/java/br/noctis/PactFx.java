package br.noctis;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * The visual language of the pacts themselves (docs/ART_FX.md): the 36 common arts, the 15 innate powers and the moments a
 * form begins and ends. The props are the same inert {@link Fx.Prop}s as the bloodline arts use, placed by the recipe grammar
 * of {@link ArtFx}, but every rig belongs to the pact, not to a bloodline: blood crystal, bats, mist and shadow for the
 * vampires (rigs afx_pact_vampire_*), claws, paws, moons and roots for the werewolves, silver, flasks, nets and fire for the
 * hunters. The server only places them (damage, targets and cooldowns stay in {@link Arts} and {@link Powers}).
 *
 * <p>Recipe keys: {@code pact:<art id>} (a common art), {@code power:<pact>:<slot>} (an innate power),
 * {@code pf-in:<form id>} and {@code pf-out:<form id | pact<N>>} (a form arrives or ends).
 */
final class PactFx {
  private PactFx() {}

  static final String V = "pact_vampire_", W = "pact_werewolf_", H = "pact_hunter_";

  /** The mote each pact leaves where its props appear. */
  static ParticleOptions sign(int pact) {
    return switch (pact) {
      case 1 -> new DustParticleOptions(0xb0102a, .7f);
      case 2 -> ParticleTypes.WHITE_ASH;
      default -> ParticleTypes.CRIT;
    };
  }

  // ------------------------------------------------------------------ behaviours of the props

  static void register() {
    // ---- vampires: blood crystal, bats, mist, shadow
    ArtFx.d(V + "lance", ArtFx.Anim.FLY).in(2).out(3);
    ArtFx.d(V + "lance_thrust", V + "lance", ArtFx.Anim.THRUST).reach(1.9f).in(3).out(7);
    ArtFx.d(V + "crystal", ArtFx.Anim.ERUPT).in(3).out(6).over(.2f);
    ArtFx.d(V + "nova", ArtFx.Anim.GROW).flat().span(3).spin(2).in(3).out(9).over(.2f);
    ArtFx.d(V + "nova_ring", V + "nova_ring", ArtFx.Anim.EXPAND).flat().span(3).in(3).out(6);
    ArtFx.d(V + "bat", ArtFx.Anim.FLY).in(1).out(4);
    ArtFx.d(V + "bat_orbit", V + "bat", ArtFx.Anim.ORBIT).reach(1.2f).spin(11).rise(1.25f).scale(.8f).turn(-11).follow().in(4).out(6);
    ArtFx.d(V + "mist", ArtFx.Anim.GROW).ghost().alpha(.62f).drift(.5f).spin(2).in(6).out(12);
    ArtFx.d(V + "plate", ArtFx.Anim.ORBIT).reach(1.1f).spin(8).rise(1.0f).scale(.6f).follow().in(5).out(6);
    ArtFx.d(V + "vein", ArtFx.Anim.ERUPT).in(5).out(7).over(.15f);
    ArtFx.d(V + "chalice", ArtFx.Anim.GROW).in(6).out(9).over(.1f);
    ArtFx.d(V + "umbra", ArtFx.Anim.GROW).rise(.1f).spin(3).in(7).out(10).over(.08f).scale(.5f);
    ArtFx.d(V + "drop", ArtFx.Anim.FLY).g(.02f).in(2).out(3);
    ArtFx.d(V + "gaze", ArtFx.Anim.GROW).rise(.1f).in(6).out(9).over(.1f);
    ArtFx.d(V + "hand", ArtFx.Anim.ERUPT).in(6).out(8).over(.1f);
    ArtFx.d(V + "crown", ArtFx.Anim.GROW).rise(0f).follow().in(8).out(10).over(.1f);
    ArtFx.d(V + "bite", ArtFx.Anim.GROW).flat().span(3).spin(2).in(5).out(9).over(.15f);
    ArtFx.d(V + "aegis", ArtFx.Anim.GROW).rise(.1f).in(5).out(9).over(.12f);
    ArtFx.d(V + "soul", ArtFx.Anim.FLY).ghost().in(2).out(4);
    ArtFx.d(V + "streak", ArtFx.Anim.FLY).ghost().in(2).out(4);
    ArtFx.d(V + "tide", ArtFx.Anim.ERUPT).in(4).out(8).over(.1f);
    // ---- werewolves: claws, paws, moon, roots
    ArtFx.d(W + "claws", ArtFx.Anim.SWEEP).in(4).out(6).rise(1.1f).spin(50).scale(0.8f);
    ArtFx.d(W + "paw", ArtFx.Anim.GROW).flat().span(3).in(2).out(9).over(.3f);
    ArtFx.d(W + "quake", ArtFx.Anim.GROW).flat().span(3).in(3).out(10).over(.2f);
    ArtFx.d(W + "wolfmoon", ArtFx.Anim.GROW).rise(0f).in(8).out(10).over(.1f).scale(0.8f);
    ArtFx.d(W + "howl", ArtFx.Anim.GROW).ghost().alpha(.75f).in(5).out(10).over(.15f).scale(0.8f);
    ArtFx.d(W + "shock", ArtFx.Anim.EXPAND).flat().span(3).in(3).out(6);
    ArtFx.d(W + "thorn", ArtFx.Anim.FLY).in(1).out(3);
    ArtFx.d(W + "root", ArtFx.Anim.ERUPT).in(5).out(8).over(.15f);
    ArtFx.d(W + "well", ArtFx.Anim.GROW).in(6).out(9).over(.1f);
    ArtFx.d(W + "bolt", ArtFx.Anim.ERUPT).in(2).out(6).over(.1f);
    ArtFx.d(W + "bark", ArtFx.Anim.ORBIT).reach(1.1f).spin(7).rise(1.0f).scale(1.2f).follow().in(5).out(6);
    ArtFx.d(W + "gash", ArtFx.Anim.GROW).rise(.2f).in(3).out(7).over(.15f);
    ArtFx.d(W + "aura", ArtFx.Anim.GROW).ghost().alpha(.5f).rise(0f).spin(0).follow().in(6).out(10).scale(0.7f);
    ArtFx.d(W + "rime", ArtFx.Anim.GROW).flat().span(3).in(3).out(9).over(.2f);
    ArtFx.d(W + "hide", ArtFx.Anim.ORBIT).reach(1.0f).spin(6).rise(1.5f).scale(.9f).follow().in(5).out(6);
    // ---- hunters: silver, craft, fire
    ArtFx.d(H + "jaw", ArtFx.Anim.GROW).in(3).out(6).over(.1f);
    ArtFx.d(H + "jaw_snap", H + "jaw_closed", ArtFx.Anim.ERUPT).in(2).out(6).over(.2f);
    ArtFx.d(H + "mine", ArtFx.Anim.GROW).in(3).out(6);
    ArtFx.d(H + "burst", ArtFx.Anim.GROW).rise(.5f).in(2).out(6).over(.3f).scale(0.7f);
    ArtFx.d(H + "reticle", ArtFx.Anim.GROW).rise(.1f).spin(4).in(6).out(9).over(.15f).scale(0.7f);
    ArtFx.d(H + "smoke", ArtFx.Anim.GROW).ghost().alpha(.62f).drift(.8f).spin(2).in(6).out(12);
    ArtFx.d(H + "hook", ArtFx.Anim.FLY).in(1).out(3).scale(0.9f);
    ArtFx.d(H + "sentry", ArtFx.Anim.ERUPT).in(5).out(8).over(.08f);
    ArtFx.d(H + "flash", ArtFx.Anim.GROW).rise(.3f).in(1).out(4).over(.25f).life(8).scale(0.7f);
    ArtFx.d(H + "bolt", ArtFx.Anim.FLY).in(1).out(3);
    ArtFx.d(H + "bolt_thrust", H + "bolt", ArtFx.Anim.THRUST).reach(1.6f).in(2).out(5);
    ArtFx.d(H + "flask", ArtFx.Anim.FLY).g(.03f).in(2).out(3);
    ArtFx.d(H + "seal", ArtFx.Anim.GROW).flat().span(3).spin(1.5f).in(4).out(10);
    ArtFx.d(H + "seal_ring", H + "seal_ring", ArtFx.Anim.EXPAND).flat().span(3).in(3).out(6);
    ArtFx.d(H + "syringe", ArtFx.Anim.ORBIT).reach(1.2f).spin(10).rise(1.2f).scale(0.9f).follow().in(5).out(6);
    ArtFx.d(H + "net", ArtFx.Anim.DROP).rise(4).in(4).out(10);
    ArtFx.d(H + "flame", ArtFx.Anim.ERUPT).in(4).out(8).over(.1f);
    ArtFx.d(H + "flare", ArtFx.Anim.GROW).rise(.2f).in(3).out(7).over(.25f).scale(0.6f);
    ArtFx.d(H + "wingboot", ArtFx.Anim.FLY).in(2).out(4).scale(0.8f);
    ArtFx.d(H + "lens", ArtFx.Anim.GROW).rise(.2f).spin(3).in(5).out(8).over(.12f).scale(0.8f);
    ArtFx.d(H + "lantern", ArtFx.Anim.GROW).rise(.0f).in(6).out(9).over(.08f);
    ArtFx.d(H + "stake", ArtFx.Anim.DROP).rise(6).in(5).out(9).tilt(8);

    recipes();
  }

  /** Writes a recipe with the pact prefixes spelled short: {@code v_lance} is {@code pact_vampire_lance}. */
  private static void r(String key, String text) {
    var out = new StringBuilder();
    for (String part : text.split("\\|")) {
      String t = part.trim();
      String mark = "";
      if (!t.isEmpty() && "@!*".indexOf(t.charAt(0)) >= 0) {
        mark = t.substring(0, 1);
        t = t.substring(1);
      }
      if (t.startsWith("v_")) t = V + t.substring(2);
      else if (t.startsWith("w_")) t = W + t.substring(2);
      else if (t.startsWith("h_")) t = H + t.substring(2);
      if (out.length() > 0) out.append(" | ");
      out.append(mark).append(t);
    }
    ArtFx.recipe(key, out.toString());
  }

  private static void recipes() {
    // ===== Vampire arts (blood and shadow geometry)
    r("pact:hemorrhage_lance", "v_lance_thrust FRONT r.8 sz.8 life14 | v_crystal LINE n5 sz.5 gap1 life16 | v_vein HITS n3 sz.55 life16");
    r("pact:crimson_nova", "v_nova CASTER r2.5 life18 | v_nova_ring CASTER r6 life18 | v_crystal RINGC n6 r3.8 sz.55 life14 | v_bat BURST n5 spd.25 sz.5 life10");
    r("pact:sanguine_shield", "v_plate ORBIT n4 life70 | v_nova CASTER r1.4 life30");
    r("pact:blood_puppet", "v_vein TARGET sz.8 life36 | v_vein RING n4 r.9 sz.5 life32 | v_bite TARGET r1.1 life36");
    r("pact:exsanguinate", "v_chalice CASTER sz.6 life70 | v_vein TARGET sz.7 life70 | v_bite TARGET r1 life60 | !v_soul SHOT sz1.3 spd.4");
    r("pact:night_veil", "v_umbra RINGC n5 r3 sz.55 life50 | v_mist RINGC n4 r6 sz.9 life40 | v_gaze CASTER y2.6 sz.5 life30");
    r("pact:blood_rain", "v_nova AIM r3.5 life100 | !v_drop RAIN n4 sz1.3 spd.7 gap1 dly6");
    r("pact:gaze_of_command", "v_gaze CASTER y2.5 sz.9 life40 | v_gaze HITS n4 y2 sz.45 life34 | v_bite CASTER r3 life30");
    r("pact:thrall_call", "v_hand RINGC n3 r1.5 sz.8 life32 | v_bite CASTER r2.2 life26");
    r("pf-in:ancient_form", "v_crown CASTER y1.9 sz.9 life50 | v_umbra RINGC n4 r2 sz.5 life40 | v_bite CASTER r2.6 life30 | v_bat BURST n5 spd.2 sz.6 life14");
    r("pf-out:ancient_form", "v_umbra RINGC n4 r1.8 sz.45 life20 | v_bat BURST n6 spd.2 sz.6 life14");
    r("pf-in:bat_form", "v_bat BURST n8 spd.28 sz.6 life18 | v_bat_orbit ORBIT n4 life30 | v_mist CASTER sz.7 life18");
    r("pf-out:bat_form", "v_bat BURST n8 spd.2 sz.6 life14 | v_mist CASTER sz.7 life16");
    r("pf-in:mist_form", "v_mist CASTER sz1 life40 | v_mist RINGC n3 r1.2 sz.7 life36 | v_streak RINGC n2 r1 spd.0 sz.3 life12");
    r("pf-out:mist_form", "v_mist CASTER sz.8 life18 | v_bat BURST n5 spd.15 sz.5 life12");
    r("pf-in:nightwing_form", "v_bat BURST n8 spd.3 sz.6 life16 | v_bat_orbit ORBIT n3 life36 | v_mist CASTER sz.7 life18");
    r("pf-out:nightwing_form", "v_bat BURST n8 spd.22 sz.6 life14 | v_mist CASTER sz.7 life16");
    r("pf-out:pact1", "v_bat BURST n6 spd.2 sz.6 life14 | v_umbra RINGC n3 r1.6 sz.4 life18");
    // vampire innate powers
    r("power:1:0", "v_nova_ring CASTER r5 life16 | v_tide RING n5 r3.4 sz.65 life18 | v_vein HITS n4 sz.5 life16");
    r("power:1:1", "v_streak TRAIL n3 spd.4 sz.5 life12 | v_bat TRAIL n4 spd.5 sz.6 life12");
    r("power:1:2", "v_umbra HITS n5 sz.35 life34 | v_mist RINGC n4 r5 sz.7 life30 | v_gaze CASTER y2.5 sz.55 life26");
    r("power:1:3", "v_aegis RINGC n3 r1.3 sz.7 life50 | v_nova CASTER r1.6 life24");
    r("power:1:4", "v_nova_ring CASTER r6.5 life22 | v_chalice CASTER sz.65 life40 | v_bite CASTER r2.4 life34");
    r("pact:soul", "v_soul SHOT sz1.3 spd.45");

    // ===== Werewolf arts (primal and lunar)
    r("pact:maul", "w_claws TARGET n3 gap4 sz.8 life9");
    r("pact:feral_leap", "w_paw TRAIL n3 r.55 gap2 life20 | *w_quake CASTER r2.5 life16 | *w_shock CASTER r3 life10");
    r("pact:wolf_form", "w_wolfmoon BEHIND r1.3 sz.8 life40 | w_paw RINGC n4 r.6 sz.5 life20");
    r("pact:entangling_roots", "w_root HITS n6 sz.6 life40 | w_root RINGC n6 r6 sz.45 life36");
    r("pact:alpha_howl", "w_howl CASTER sz.9 life30 | w_shock CASTER r7 life20 | w_shock CASTER r4 life16");
    r("pact:thorn_volley", "w_thorn FAN n7 ph40 r1 y1.3 spd.6 sz.8 life9");
    r("pact:moonwell", "w_well ZONE sz1 life120 | !w_shock CASTER r3.5 life16");
    r("pact:stormcaller", "w_bolt HITS n3 sz1 life8 | w_quake HITS n3 r.8 life12");
    r("pact:bark_ward", "w_bark ORBIT n4 life80 | w_root RINGC n4 r1 sz.3 life30");
    r("pact:rend", "w_gash TARGET sz.8 life20 | w_claws TARGET sz.8 ph90 life9");
    r("pact:spirit_pack", "w_wolfmoon BEHIND r1.2 sz.6 life30 | w_paw RINGC n3 r.6 sz.5 life24");
    r("pf-in:primal_form", "w_aura CASTER sz1.1 life60 | w_wolfmoon BEHIND r1.5 sz1 life50 | w_quake CASTER r2.2 life20");
    r("pf-out:primal_form", "w_aura CASTER sz1 life18 | w_shock CASTER r3 life14");
    r("pf-in:wolf_form", "w_wolfmoon BEHIND r1.3 sz.8 life40 | w_paw RINGC n4 r.6 sz.5 life20 | w_shock CASTER r2 life12");
    r("pf-out:wolf_form", "w_howl CASTER sz.7 life20 | w_shock CASTER r2 life12");
    r("pf-in:direwolf_form", "w_wolfmoon BEHIND r1.3 sz.9 life40 | w_paw RINGC n4 r.6 sz.5 life20 | w_shock CASTER r2 life12");
    r("pf-out:direwolf_form", "w_howl CASTER sz.7 life20 | w_shock CASTER r2 life12");
    r("pf-out:pact2", "w_howl CASTER sz.6 life18 | w_shock CASTER r2 life12");
    r("power:2:0", "w_howl CASTER sz.7 life20 | w_shock CASTER r4 life12 | w_claws HITS n3 sz.6 life9");
    r("power:2:1", "w_paw TRAIL n3 r.5 gap2 life20 | w_shock CASTER r2 life10");
    r("power:2:2", "w_rime CASTER r3 life24 | w_howl CASTER sz.6 life18 | w_rime HITS n4 r.8 life20");
    r("power:2:3", "w_hide ORBIT n2 life70 | w_aura CASTER sz.6 life30");
    r("power:2:4", "w_quake CASTER r4 life22 | w_wolfmoon BEHIND r1.2 sz.8 life30 | w_shock CASTER r6 life18");

    // ===== Hunter arts (silver, fire and craft)
    r("pact:bear_trap", "h_jaw AIM sz.9 life1200 | *h_jaw_snap AIM sz.9 life14 | *h_burst AIM sz.4 life8");
    r("pact:silver_mine", "h_mine AIM sz.9 life1200 | *h_burst AIM sz1.3 life10 | *h_seal AIM r2.5 life14");
    r("pact:hunters_mark", "h_reticle OVER sz.9 life240 | h_seal TARGET r1 life60");
    r("pact:smoke_bomb", "h_smoke CASTER sz1 life30 | h_smoke RINGC n3 r1.5 sz.65 life26 | h_flash CASTER y1 sz.5 life6");
    r("pact:grapple", "h_hook SHOT sz.9 spd.65 | h_flare AIM sz.5 life12");
    r("pact:sentry", "h_sentry AIM sz1 life400 | h_smoke AIM sz.5 life14");
    r("pact:flash_powder", "h_flash FRONT r2 y1 sz1 life6 | h_smoke FRONT r2.6 sz.6 life16");
    r("pact:volley", "h_seal AIM r3 life30 | h_bolt RAIN n10 sz1.2 gap1 spd.7 dly4");
    r("pact:holy_water", "h_flask FRONT r.6 y1.5 sz1 spd.15 life10 | h_seal CASTER r2.5 life36 | h_seal_ring CASTER r4 life22 | h_flame RINGC n6 r3.5 sz.35 life30");
    r("pact:adrenaline", "h_syringe ORBIT n3 life50 | h_flare CASTER sz.5 life14 | h_seal CASTER r1.3 life20");
    r("pact:net_launcher", "h_net TARGET sz1.1 life100 | h_seal TARGET r.8 life60");
    r("pact:witchfire", "h_flame RING n8 r3.6 sz.8 life160 | h_seal AIM r4 life160");
    r("pf-in:warden_form", "h_smoke RINGC n4 r1.6 sz.7 life30 | h_seal CASTER r2.2 life30 | h_flare CASTER sz.6 life16 | h_burst RINGC n4 r1.2 y1 sz.5 life8");
    r("pf-out:warden_form", "h_smoke RINGC n4 r1.5 sz.6 life22 | h_flash CASTER y1.2 sz.8 life6");
    r("pf-out:pact3", "h_smoke RINGC n4 r1.4 sz.6 life20 | h_flash CASTER y1.2 sz.7 life6");
    r("power:3:0", "h_flare RING n6 r2.2 sz.6 life16 | h_burst CASTER y.8 sz.8 life8 | h_seal CASTER r3.5 life16");
    r("power:3:1", "h_wingboot TRAIL n3 spd.4 sz.7 life12 | h_smoke TRAIL n2 sz.5 life14");
    r("power:3:2", "h_lens HITS n6 y2 sz.6 life30 | h_seal CASTER r2.8 life24");
    r("power:3:3", "h_lantern CASTER y.1 sz.8 life70 | h_seal CASTER r3.2 life60");
    r("power:3:4", "h_stake HITS n8 sz1.1 life30 | h_seal_ring CASTER r6.5 life24");
  }

  // ------------------------------------------------------------------ casting hooks

  private static ArtFx.Ctx ctx(ServerPlayer p, int pact, int lvl, int dur, Vec3 from, Vec3 to, Vec3 center, float radius, List<? extends LivingEntity> hits) {
    var d = to.subtract(from);
    var dir = d.lengthSqr() < 1e-6 ? p.getLookAngle() : d.normalize();
    return new ArtFx.Ctx(p, 100 + pact, lvl, dur, from, to, center, radius, List.copyOf(hits), dir, false);
  }

  private static void sound(ServerLevel l, Vec3 at, String id, float vol) {
    l.playSound(null, BlockPos.containing(at), Sounds.get(id), SoundSource.PLAYERS, vol, .9f + l.getRandom().nextFloat() * .2f);
  }

  /** The props of a common art that has just been cast (called by {@link Arts#cast}). Devices place theirs in {@link #device}. */
  static void art(ServerPlayer p, Arts.Art a) {
    if (!(p.level() instanceof ServerLevel)) return;
    if (a.kind() == Arts.Kind.FORM) {
      form(p, a.id(), true);
      return;
    }
    String key = "pact:" + a.id();
    if (!ArtFx.RECIPES.containsKey(key)) return;
    switch (a.id()) {
      case "bear_trap", "silver_mine", "witchfire", "sentry" -> {
        return; // devices place their own props when they are set
      }
      default -> {}
    }
    var eye = p.getEyePosition();
    var look = p.getLookAngle();
    var feet = p.position();
    int lvl = Mastery.level(p, a);
    Vec3 from = eye, to = eye.add(look.scale(6)), center = feet;
    float radius = 3;
    int dur = 0;
    List<LivingEntity> hits = List.of();
    switch (a.id()) {
      case "hemorrhage_lance" -> {
        to = Arts.aim(p, 22);
        radius = (float) eye.distanceTo(to);
        hits = Bloodline.ahead(p, 14, .93);
      }
      case "crimson_nova" -> radius = 6;
      case "blood_puppet", "exsanguinate", "hunters_mark", "net_launcher", "rend", "maul" -> {
        var m = Arts.target(p, a.id().equals("maul") || a.id().equals("rend") ? 4 : a.id().equals("hunters_mark") ? 30 : 16);
        if (m != null) {
          hits = List.of(m);
          to = m.getEyePosition();
          center = m.position();
        }
        if (a.id().equals("exsanguinate")) dur = 70;
      }
      case "night_veil" -> {
        hits = Arts.around(p, feet, 9);
        radius = 9;
      }
      case "blood_rain" -> {
        to = Arts.aim(p, 24);
        center = to;
        radius = 3.5f;
        dur = 100;
      }
      case "gaze_of_command" -> {
        hits = Arts.around(p, feet, 10);
        radius = 10;
      }
      case "feral_leap" -> {
        from = feet;
        to = Arts.aim(p, 14);
        if (to.subtract(feet).lengthSqr() < 1) to = feet.add(look.x * 3, 0, look.z * 3);
        to = new Vec3(to.x, feet.y, to.z);
        radius = 3;
      }
      case "entangling_roots" -> {
        var near = new ArrayList<>(Arts.around(p, feet, 7));
        near.sort(Comparator.comparingDouble(m -> m.distanceToSqr(p)));
        hits = near.subList(0, Math.min(6, near.size()));
        radius = 7;
      }
      case "alpha_howl" -> radius = 10;
      case "moonwell" -> {
        to = feet;
        dur = 120;
      }
      case "stormcaller" -> {
        var near = new ArrayList<>(Arts.around(p, feet, 16));
        near.sort(Comparator.comparingDouble(m -> m.distanceToSqr(p)));
        hits = near.subList(0, Math.min(3, near.size()));
      }
      case "flash_powder" -> hits = Bloodline.ahead(p, 9, .4);
      case "volley" -> {
        to = Arts.aim(p, 30);
        center = to;
        radius = 3;
      }
      case "grapple" -> to = Arts.aim(p, 24);
      case "holy_water" -> radius = 6;
      case "thrall_call" -> radius = 2;
      default -> {}
    }
    ArtFx.play(key, ArtFx.Phase.MAIN, ctx(p, a.pact(), lvl, dur, from, to, center, radius, hits));
  }

  /** The landing of Feral Leap. */
  static void land(ServerPlayer p) {
    var feet = p.position();
    ArtFx.play("pact:feral_leap", ArtFx.Phase.TRIGGER, ctx(p, 2, Mastery.level(p, "feral_leap"), 0, feet, feet, feet, 3, List.of()));
  }

  /** What an ongoing art shows each pulse: the rain of Blood Rain, the souls of Exsanguinate, the ring of the Moonwell. */
  static void pulse(ServerPlayer p, String art, Vec3 at, LivingEntity from) {
    String key = "pact:" + art;
    if (!ArtFx.RECIPES.containsKey(key)) return;
    int lvl = Mastery.level(p, art);
    switch (art) {
      case "exsanguinate" -> {
        if (from != null) ArtFx.play(key, ArtFx.Phase.PULSE, ctx(p, 1, lvl, 0, from.getEyePosition(), p.getEyePosition(), from.position(), 2, List.of()));
      }
      case "blood_rain" -> ArtFx.play(key, ArtFx.Phase.PULSE, ctx(p, 1, lvl, 0, p.getEyePosition(), at, at, 3.5f, List.of()));
      default -> ArtFx.play(key, ArtFx.Phase.PULSE, ctx(p, 2, lvl, 0, at, at, at, 4.5f, List.of()));
    }
  }

  // ------------------------------------------------------------------ devices (traps and the sentry)

  /** The props of a trap or sentry that has just been set; they live as long as the device and go with it. */
  static List<Fx.Prop> device(ServerPlayer p, Vec3 at, String kind, int life) {
    String key = "pact:" + kind;
    if (!ArtFx.RECIPES.containsKey(key)) return List.of();
    return ArtFx.play(key, ArtFx.Phase.MAIN, ctx(p, 3, Mastery.level(p, kind), life, at, at, at, 4, List.of()));
  }

  /** A trap goes off. */
  static void trigger(ServerPlayer p, Vec3 at, String kind) {
    String key = "pact:" + kind;
    if (!ArtFx.RECIPES.containsKey(key)) return;
    ArtFx.play(key, ArtFx.Phase.TRIGGER, ctx(p, 3, Mastery.level(p, kind), 0, at, at, at, 3.5f, List.of()));
  }

  /** The sentry's shot: a bolt thrust out of the crossbow. */
  static void sentryShot(ServerPlayer owner, ServerLevel l, Vec3 at, Vec3 dir) {
    var yaw = ArtFx.yaw(dir.x, dir.z);
    var d = ArtFx.DEFS.get(H + "bolt_thrust");
    Fx.spawnArt(l, d, at.add(dir.x * .5, 0, dir.z * .5), .8f, 8, yaw, 0, (float) Math.toDegrees(Math.atan2(dir.y, Math.hypot(dir.x, dir.z))), 0);
    ArtFx.cues++;
  }

  // ------------------------------------------------------------------ powers

  /** An innate power has been cast: {@code hits} are the monsters it struck, nearest first. */
  static void power(ServerPlayer p, int pact, int slot, List<? extends LivingEntity> hits) {
    String key = "power:" + pact + ":" + slot;
    if (!ArtFx.RECIPES.containsKey(key) || !(p.level() instanceof ServerLevel l)) return;
    var eye = p.getEyePosition();
    var look = p.getLookAngle();
    var feet = p.position();
    Vec3 from = eye, to = eye.add(look.scale(6));
    float radius = slot == 4 ? 9 : slot == 2 ? 8 : 5;
    if (slot == 1) {
      from = new Vec3(feet.x, feet.y + 1, feet.z);
      to = from.add(look.x * 6, 0, look.z * 6);
      // the paw prints of a leap lie on the ground
      if (pact == 2) {
        from = feet;
        to = feet.add(look.x * 6, 0, look.z * 6);
      }
    }
    ArtFx.play(key, ArtFx.Phase.MAIN, ctx(p, pact, 0, 0, from, to, feet, radius, hits));
    // Soul Harvest and Blood Tide: souls fly from the drained to the vampire
    if (pact == 1 && (slot == 0 || slot == 4)) {
      int n = 0;
      for (var m : hits) {
        if (n++ >= 6) break;
        ArtFx.play("pact:soul", ArtFx.Phase.MAIN, ctx(p, 1, 0, 0, m.getEyePosition(), p.getEyePosition(), m.position(), 2, List.of()));
      }
    }
  }

  // ------------------------------------------------------------------ forms

  /** A form begins ({@code arriving}) or ends: the arrival and the leaving of a pact's transformation. */
  static void form(ServerPlayer p, String id, boolean arriving) {
    if (!(p.level() instanceof ServerLevel l)) return;
    int pact = Noctis.get(p, "path");
    if (pact < 1 || pact > 3) return;
    String key = (arriving ? "pf-in:" : "pf-out:") + id;
    if (!ArtFx.RECIPES.containsKey(key)) key = arriving ? null : "pf-out:pact" + pact;
    if (key == null) return;
    var feet = p.position();
    ArtFx.play(key, ArtFx.Phase.MAIN, ctx(p, pact, id.isEmpty() ? 0 : Mastery.level(p, id), 0, p.getEyePosition(), feet.add(p.getLookAngle().x * 2, 0, p.getLookAngle().z * 2), feet, 2.5f, List.of()));
    if (!arriving) sound(l, feet, pact == 1 ? "art.bat_swarm" : pact == 2 ? "art.howl" : "art.bomb", .5f);
    SpellKit.dust(l, sign(pact), p.getX(), p.getY() + 1, p.getZ(), 6, .5, .7, .5, .02);
  }
}
