package br.noctis;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * The visual language of the 156 bloodline arts (docs/ART_FX.md). Every bloodline owns seven 3D props (tools/art_fx_*.py,
 * rigs afx_&lt;line&gt;_&lt;name&gt;); every art owns a recipe: a few layers, each a prop, a pattern (where and how many), a
 * size, a life and a mastery rule. The server only places them, as the same inert {@link Fx.Prop}s the bosses use; damage,
 * targets and cooldowns stay in {@link Spellcraft}. The client animates a prop by its {@link Def} (see ArtFxClient) and by
 * its own idle clips, so one cast costs a handful of entities, never packets per frame.
 *
 * <p>Mastery changes what you see: every layer grows 4% a level, a layer can add props per two levels ({@code more}), and
 * a layer can appear only from a level ({@code from}) so a mastered art carries extra pieces a novice's does not.
 */
final class ArtFx {
  private ArtFx() {}

  enum Anim { ERUPT, DROP, GROW, FLY, THRUST, SWEEP, ORBIT, EXPAND }

  /** How one prop id behaves. Times are ticks, lengths blocks, angles degrees. */
  static final class Def {
    final String id, rig;
    final Anim anim;
    float scale = 1, over = .12f, spin, turn, rise, drift, tilt, g, reach, span = 3, alpha = .7f;
    int in = 4, out = 5, life = 16, axis;
    boolean flat, ghost, follow, brief;
    String sound;

    Def(String id, String rig, Anim anim) {
      this.id = id;
      this.rig = rig;
      this.anim = anim;
    }

    Def scale(float v) { scale = v; return this; }
    Def in(int v) { in = v; return this; }
    Def out(int v) { out = v; return this; }
    Def over(float v) { over = v; return this; }
    Def spin(float v) { spin = v; return this; }
    Def turn(float v) { turn = v; return this; }
    Def rise(float v) { rise = v; return this; }
    Def drift(float v) { drift = v; return this; }
    Def tilt(float v) { tilt = v; return this; }
    Def g(float v) { g = v; return this; }
    Def reach(float v) { reach = v; return this; }
    Def axis(int v) { axis = v; return this; }
    Def span(float v) { span = v; return this; }
    Def life(int v) { life = v; return this; }
    Def flat() { flat = true; return this; }
    Def ghost() { ghost = true; return this; }
    /** How opaque a ghost is at most (default .7). */
    Def alpha(float a) { alpha = a; return this; }
    Def follow() { follow = true; return this; }
    /** A flash: no minimum time on screen (the usual plateau of in + out + 8 ticks would keep it half a second). */
    Def brief() { brief = true; return this; }
    Def snd(String v) { sound = v; return this; }

    /** The rig id used by the renderer. */
    String rigId() {
      return "afx_" + rig;
    }
  }

  static final List<Def> LIST = new ArrayList<>();
  static final Map<String, Def> DEFS = new LinkedHashMap<>();

  static Def d(String id, Anim a) {
    return d(id, id, a);
  }

  /** A second behaviour for an existing rig: {@code id} is the behaviour, {@code rig} the model. */
  static Def d(String id, String rig, Anim a) {
    var def = new Def(id, rig, a);
    DEFS.put(id, def);
    LIST.add(def);
    return def;
  }

  static int indexOf(String id) {
    var d = DEFS.get(id);
    return d == null ? -1 : LIST.indexOf(d);
  }

  static {
    // ---- House Vesper: blood-ink scythes, rapiers, bats, roses, coffins
    d("vesper_scythe_arc", Anim.SWEEP).in(5).out(6).rise(.9f).spin(80).snd("art.scythe");
    d("vesper_rapier", Anim.FLY).in(2).out(3);
    d("vesper_rapier_thrust", "vesper_rapier", Anim.THRUST).reach(1.8f).in(3).out(6).snd("art.shadowstep");
    d("vesper_bat_swarm", Anim.GROW).rise(.3f).drift(1.5f).in(4).out(9).spin(8).snd("art.bat_swarm");
    d("vesper_bat_orbit", "vesper_bat_swarm", Anim.ORBIT).reach(1.3f).spin(9).rise(1.1f).scale(.75f).follow().in(5).out(6);
    d("vesper_rose", Anim.GROW).in(6).out(7).over(.2f).spin(1);
    d("vesper_rose_orbit", "vesper_rose", Anim.ORBIT).reach(1.1f).spin(6).rise(.9f).scale(.55f).follow().in(5).out(6);
    d("vesper_blood_pool", Anim.GROW).flat().span(3).spin(1.5f).in(6).out(9);
    d("vesper_fangs", Anim.ERUPT).tilt(40).in(3).out(5).snd("boss.drain");
    d("vesper_coffin", Anim.ERUPT).in(5).out(8).over(.08f).snd("boss.slam");
    // ---- Strigoi Brood: eyes, talons, tendrils, plague bats, rot clouds, maws
    d("strigoi_eye", Anim.GROW).rise(.2f).in(5).out(7).spin(3);
    d("strigoi_eye_orbit", "strigoi_eye", Anim.ORBIT).reach(1.2f).spin(7).rise(1.3f).scale(.6f).follow().in(5).out(6);
    d("strigoi_talon", Anim.ERUPT).in(3).out(6).over(.22f);
    d("strigoi_tendril", Anim.ERUPT).scale(.85f).in(5).out(6).over(.15f);
    d("strigoi_plague_bat", Anim.FLY).in(2).out(3);
    d("strigoi_spore_cloud", Anim.GROW).ghost().drift(.7f).in(8).out(12).spin(2);
    d("strigoi_maw", Anim.GROW).flat().span(3).in(5).out(7).over(.15f);
    // ---- Lilin Coven: glyphs, brands, blood drops, strings, boiling blood, eclipses
    d("lilin_hex_glyph", Anim.GROW).flat().span(3).spin(3).in(6).out(9);
    d("lilin_hex_brand", Anim.GROW).rise(.4f).spin(4).in(5).out(7).snd("art.arcane");
    d("lilin_blood_drop", Anim.FLY).in(2).out(3);
    d("lilin_marionette", Anim.GROW).rise(.2f).in(6).out(8).over(.05f);
    d("lilin_boil_orb", Anim.GROW).rise(.3f).in(5).out(7).over(.2f);
    d("lilin_eclipse", Anim.GROW).rise(1.4f).spin(1.5f).in(9).out(9).over(.05f).snd("art.arcane");
    d("lilin_ward_rune", Anim.ORBIT).reach(1.0f).spin(7).rise(1.0f).scale(.8f).follow().in(5).out(6);
    // ---- Draugr Host: rusted axes, chains, grave spikes, tombstones, banners, great-sword cuts, grave hands
    d("draugr_axe", Anim.FLY).axis(0).spin(38).in(2).out(3);
    d("draugr_chain_ring", Anim.GROW).flat().span(3).spin(1).in(6).out(9);
    d("draugr_grave_spike", Anim.ERUPT).in(3).out(7).over(.2f).snd("boss.slam");
    d("draugr_tombstone", Anim.DROP).rise(6).in(5).out(9).tilt(14).snd("boss.slam");
    d("draugr_banner", Anim.DROP).rise(5).in(6).out(10).tilt(6);
    d("draugr_cleave_arc", Anim.SWEEP).in(5).out(6).rise(1.0f).spin(90).snd("art.scythe");
    d("draugr_grave_hand", Anim.ERUPT).in(6).out(8).over(.1f);
    // ---- Frostfang: claws, ice lances, rime wolves, snowflakes, ice blocks, boulders, plates
    d("frost_claw", Anim.SWEEP).in(5).out(6).rise(1.0f).spin(60).snd("art.scythe");
    d("frost_ice_lance", Anim.FLY).in(2).out(3);
    d("frost_ice_lance_thrust", "frost_ice_lance", Anim.THRUST).reach(2.4f).in(3).out(6);
    d("frost_rime_wolf", Anim.GROW).in(5).out(9).over(.15f).snd("art.howl");
    d("frost_snowflake", Anim.GROW).rise(1.5f).spin(5).in(6).out(8);
    d("frost_snowflake_orbit", "frost_snowflake", Anim.ORBIT).reach(1.3f).spin(8).rise(1.1f).scale(.5f).follow().in(5).out(6);
    d("frost_rime_ring", Anim.GROW).flat().span(3).spin(1).in(5).out(9);
    d("frost_ice_block", Anim.GROW).in(6).out(9).over(.08f).snd("boss.ward_break");
    d("frost_boulder", Anim.DROP).rise(9).in(7).out(9).tilt(20).snd("boss.slam");
    d("frost_ice_plate", Anim.ORBIT).reach(1.0f).spin(6).rise(1.1f).scale(.9f).follow().in(5).out(6);
    // ---- Moonhowl Pack: spirit wolves, silver rings, crescents, moonbeams, star shards, full moons, paw glyphs
    d("moonhowl_moon_wolf", Anim.FLY).g(.012f).in(2).out(4).snd("art.howl");
    d("moonhowl_moon_ring", Anim.GROW).flat().span(3).spin(2).in(6).out(9);
    d("moonhowl_moon_wave", "moonhowl_moon_ring", Anim.EXPAND).flat().span(3).in(3).out(6);
    d("moonhowl_crescent", Anim.SWEEP).in(5).out(6).rise(1.0f).spin(70);
    d("moonhowl_moonbeam", Anim.ERUPT).in(3).out(9).over(.05f);
    d("moonhowl_star_shard", Anim.FLY).in(1).out(2);
    d("moonhowl_moon_disc", Anim.GROW).rise(2.0f).spin(0).in(8).out(9).over(.05f);
    d("moonhowl_paw_glyph", Anim.GROW).flat().span(2).in(2).out(9).over(.3f);
    // ---- Bloodmaw Ravagers: claws, fangs, shock rings, skulls, chains, totems, rage masks
    d("bloodmaw_claw", Anim.SWEEP).in(4).out(6).rise(1.1f).spin(45).snd("art.scythe");
    d("bloodmaw_blood_fang", Anim.ERUPT).in(3).out(7).over(.25f).snd("boss.slam");
    d("bloodmaw_shockwave", Anim.EXPAND).flat().span(3).in(3).out(6);
    d("bloodmaw_skull", Anim.FLY).axis(0).spin(24).in(2).out(3);
    d("bloodmaw_war_chain", Anim.THRUST).reach(4.5f).in(4).out(6).snd("art.reload");
    d("bloodmaw_totem", Anim.ERUPT).in(6).out(10).over(.1f).snd("boss.roar");
    d("bloodmaw_rage_mask", Anim.GROW).rise(1.3f).in(3).out(9).over(.3f).snd("boss.roar");
    // ---- Thornhide Circle: vines, briars, antlers, seeds, leaf storms, blooms, thorn darts
    d("thornhide_vine", Anim.ERUPT).in(6).out(9).over(.15f).snd("art.roots");
    d("thornhide_briar", Anim.ERUPT).in(3).out(8).over(.2f);
    d("thornhide_antler", Anim.GROW).in(6).out(9).over(.1f);
    d("thornhide_antler_aura", "thornhide_antler", Anim.GROW).rise(2.0f).in(8).out(10).follow().scale(.8f);
    d("thornhide_seed", Anim.FLY).g(.03f).axis(2).spin(14).in(2).out(3);
    d("thornhide_leaves", Anim.GROW).rise(.4f).spin(18).in(6).out(9);
    d("thornhide_leaves_orbit", "thornhide_leaves", Anim.ORBIT).reach(1.2f).spin(10).rise(1.0f).scale(.55f).follow().in(5).out(6);
    d("thornhide_bloom", Anim.GROW).in(7).out(9).over(.2f).snd("art.roots");
    d("thornhide_thorn_dart", Anim.FLY).in(1).out(3);
    // ---- Dawn Order: lances of light, halos, smiting pillars, sun circles, bells, wings, sun bursts
    d("dawn_light_lance", Anim.FLY).in(2).out(3).snd("art.holy_beam");
    d("dawn_light_lance_thrust", "dawn_light_lance", Anim.THRUST).reach(2.4f).in(3).out(7);
    d("dawn_halo", Anim.GROW).rise(2.2f).spin(5).in(6).out(9);
    d("dawn_halo_aura", "dawn_halo", Anim.GROW).rise(2.15f).spin(5).in(8).out(10).follow().scale(.7f);
    d("dawn_smite_pillar", Anim.ERUPT).scale(.8f).ghost().alpha(.75f).in(3).out(10).over(.05f).snd("art.holy_beam");
    d("dawn_embers", Anim.GROW).rise(0f).drift(2.5f).in(6).out(14).over(0);
    d("dawn_sun_circle", Anim.GROW).flat().span(3).spin(1.5f).in(6).out(10);
    d("dawn_sun_wave", "dawn_sun_circle", Anim.EXPAND).flat().span(3).in(3).out(6);
    d("dawn_bell", Anim.DROP).rise(7).in(6).out(9).tilt(10).snd("rite.complete");
    d("dawn_wings", Anim.GROW).scale(.75f).rise(0).in(7).out(10).over(.15f).follow();
    d("dawn_sun_burst", Anim.GROW).rise(1.0f).spin(6).in(4).out(7).over(.25f);
    // ---- Gunwardens: shot, muzzle flashes, casings, caltrops, kegs, turrets, powder smoke
    d("gunwarden_bullet", Anim.FLY).axis(2).spin(30).in(1).out(2).snd("art.gunshot");
    d("gunwarden_muzzle_flash", Anim.GROW).scale(.42f).rise(0f).in(1).out(2).over(0).life(3).brief();
    d("gunwarden_impact", Anim.GROW).scale(.8f).rise(0f).in(1).out(4).over(0).life(5).brief();
    d("gunwarden_blast", Anim.GROW).rise(.2f).in(4).out(8).over(.1f).snd("art.bomb");
    d("gunwarden_stave", Anim.FLY).g(.03f).in(2).out(3);
    d("gunwarden_casing", Anim.FLY).g(.045f).axis(0).spin(32).in(1).out(3);
    d("gunwarden_caltrops", Anim.GROW).flat().span(3).in(3).out(8).over(.1f);
    d("gunwarden_powder_keg", Anim.DROP).rise(4).in(5).out(7).tilt(8).snd("art.bomb");
    d("gunwarden_turret", Anim.ERUPT).in(5).out(8).over(.08f).snd("art.reload");
    d("gunwarden_smoke", Anim.GROW).ghost().scale(.5f).drift(1.5f).spin(1.5f).in(6).out(14);
    // ---- Arcanum: armillaries, tomes, crystals, rifts, glyph circles, flasks, hourglasses
    d("arcanum_rune_ring", Anim.GROW).rise(1.0f).spin(3).in(6).out(9);
    d("arcanum_rune_ring_aura", "arcanum_rune_ring", Anim.GROW).rise(1.0f).spin(3).in(8).out(10).follow().scale(.75f);
    d("arcanum_tome", Anim.ORBIT).reach(1.4f).spin(8).rise(1.2f).scale(.8f).follow().in(5).out(6);
    d("arcanum_crystal", Anim.GROW).spin(2).in(6).out(9).over(.1f);
    d("arcanum_crystal_orbit", "arcanum_crystal", Anim.ORBIT).reach(1.2f).spin(8).rise(1.0f).scale(.5f).follow().in(5).out(6);
    d("arcanum_rift", Anim.GROW).in(8).out(8).over(.05f).snd("art.arcane");
    d("arcanum_glyph_circle", Anim.GROW).flat().span(3).spin(2).in(6).out(10);
    d("arcanum_flask", Anim.FLY).g(.04f).in(2).out(3);
    d("arcanum_star", Anim.FLY).g(.03f).in(2).out(3);
    d("arcanum_hourglass", Anim.GROW).rise(.3f).spin(4).in(6).out(9);
    // ---- Nightblades: daggers, crossed slashes, smoke, afterimages, shadow gates, darts, death marks
    d("nightblade_dagger", Anim.FLY).in(1).out(2);
    d("nightblade_slash_x", Anim.SWEEP).in(3).out(5).rise(1.0f).spin(24).snd("art.shadowstep");
    d("nightblade_smoke", Anim.GROW).ghost().scale(.8f).drift(1.0f).in(4).out(11).spin(1);
    d("nightblade_afterimage", Anim.GROW).ghost().in(2).out(11).over(0);
    d("nightblade_shade_ring", Anim.GROW).flat().span(3).spin(2).in(4).out(10);
    d("nightblade_shadow_gate", Anim.GROW).in(5).out(7).over(.1f).snd("art.mist");
    d("nightblade_dart", Anim.FLY).in(1).out(2);
    d("nightblade_death_mark", Anim.GROW).rise(2.3f).spin(3).in(6).out(9).snd("art.arcane");
    // ---- Bjornheim Hold: axes, rune stones, bear paws, ice-sea waves, ghost bears, shields, spears
    d("bjorn_axe", Anim.FLY).in(2).out(3).snd("art.axe_swing");
    d("bjorn_rune_stone", Anim.ERUPT).in(4).out(9).over(.08f).snd("art.rune_cast");
    d("bjorn_bear_paw", Anim.GROW).flat().span(3).in(2).out(9).over(.3f).snd("art.bear_roar");
    d("bjorn_ice_wave", Anim.ERUPT).in(5).out(7).over(.12f);
    d("bjorn_ghost_bear", Anim.GROW).ghost().in(5).out(9).over(.15f).snd("art.bear_roar");
    d("bjorn_ghost_bear_charge", "bjorn_ghost_bear", Anim.THRUST).ghost().reach(5).in(6).out(8);
    d("bjorn_shield", Anim.ERUPT).in(4).out(8).over(.1f).snd("art.shield_wall");
    d("bjorn_spear", Anim.FLY).in(2).out(3);
  }

  // ------------------------------------------------------------------ recipes

  enum Pat {
    CASTER, FRONT, BEHIND, AIM, TARGET, HITS, OVER, MID, RING, RINGC, LINE, TRAIL, FAN, SPIRAL, RAIN, ORBIT, BURST, SHOT, ZONE
  }

  enum Phase { MAIN, WIND, PULSE, TRIGGER }

  /** One layer of a recipe. See the grammar at {@link #recipe}. */
  static final class Layer {
    String prop;
    Pat pat;
    Phase phase = Phase.MAIN;
    int n = 1, life, gap, more, from, dly;
    boolean arr, big;
    float sz = 1, r, y, spd, ph, grow = .04f;
  }

  static final Map<String, List<Layer>> RECIPES = new LinkedHashMap<>();

  /**
   * Layers are separated by {@code |}. A layer is {@code [prefix]prop PATTERN key value ...}. Prefixes: none = the main
   * moment (the cast, or each wave's strike), {@code @} = the wind-up at the caster, {@code !} = every second of a zone,
   * {@code *} = a trap going off. Keys: n count, sz size multiplier, r radius or distance, y height offset, life ticks,
   * gap ticks between props, more extra props per two mastery levels, grow extra size per level, from minimum mastery
   * level, spd projectile speed (blocks per tick), ph start angle, dly ticks to wait before the layer appears (a ground
   * telegraph shows first, then the rain falls), arr1 appears when a shot would arrive (an impact puff at the end of a
   * bolt), big1 a self-centred disc that keeps a radius above the 2.5 block cap (a nova whose area is the disc).
   */
  static void recipe(String art, String text) {
    var layers = new ArrayList<Layer>();
    for (String part : text.split("\\|")) {
      var tok = part.trim().split("\\s+");
      var l = new Layer();
      String prop = tok[0];
      if (prop.startsWith("@")) { l.phase = Phase.WIND; prop = prop.substring(1); }
      else if (prop.startsWith("!")) { l.phase = Phase.PULSE; prop = prop.substring(1); }
      else if (prop.startsWith("*")) { l.phase = Phase.TRIGGER; prop = prop.substring(1); }
      l.prop = prop;
      if (!DEFS.containsKey(prop)) throw new IllegalStateException("Art " + art + " uses unknown prop " + prop);
      l.pat = Pat.valueOf(tok[1]);
      for (int i = 2; i < tok.length; i++) {
        String t = tok[i];
        int k = 0;
        while (k < t.length() && Character.isLetter(t.charAt(k))) k++;
        String key = t.substring(0, k);
        String val = t.substring(k);
        switch (key) {
          case "n" -> l.n = Integer.parseInt(val);
          case "sz" -> l.sz = Float.parseFloat(val);
          case "r" -> l.r = Float.parseFloat(val);
          case "y" -> l.y = Float.parseFloat(val);
          case "life" -> l.life = Integer.parseInt(val);
          case "gap" -> l.gap = Integer.parseInt(val);
          case "more" -> l.more = Integer.parseInt(val);
          case "grow" -> l.grow = Float.parseFloat(val);
          case "from" -> l.from = Integer.parseInt(val);
          case "spd" -> l.spd = Float.parseFloat(val);
          case "ph" -> l.ph = Float.parseFloat(val);
          case "dly" -> l.dly = Integer.parseInt(val);
          case "arr" -> l.arr = Integer.parseInt(val) != 0;
          case "big" -> l.big = Integer.parseInt(val) != 0;
          default -> throw new IllegalStateException("Art " + art + ": bad key " + t);
        }
      }
      layers.add(l);
    }
    RECIPES.put(art, layers);
  }

  static {
    // ===== House Vesper: blood and bats
    recipe("riposte", "vesper_scythe_arc TARGET sz1 life10 more1 | vesper_rapier_thrust MID sz1 | vesper_scythe_arc TARGET sz1.02 ph-40 life12 from4");
    recipe("crimson_waltz", "vesper_scythe_arc TRAIL n3 sz.9 more1 life10 | vesper_rose TRAIL n2 sz0.67 y.1 life14");
    recipe("sanguine_thrust", "vesper_rapier_thrust FRONT sz1.26 r.8 life14 grow.08 | vesper_rapier LINE n4 sz.95 spd.7 more1 gap1 | vesper_bat_swarm AIM sz.7 from3 life14");
    recipe("noble_blood", "vesper_rose_orbit ORBIT n3 more1 life40 | vesper_blood_pool CASTER r1.2 life24");
    recipe("masquerade", "vesper_bat_swarm CASTER sz0.87 life26 | vesper_bat_orbit ORBIT n2 more1 life36");
    recipe("blood_rapier", "vesper_rapier SHOT sz1.2 grow.06");
    recipe("court_of_knives", "@vesper_blood_pool CASTER r1.6 life20 | vesper_scythe_arc RING n6 more2 sz0.76 life12 | vesper_rapier BURST n6 spd.5 sz0.74 life9 from2");
    recipe("dominate", "vesper_blood_pool TARGET r1.1 life34 | vesper_rose OVER n1 y.3 sz.8 life30 | vesper_fangs TARGET sz.6 from4 life16");
    recipe("exsanguine_kiss", "vesper_fangs TARGET sz.95 life14 | vesper_bat_swarm OVER y.3 sz.8 life22 more1");
    recipe("scarlet_ballroom", "vesper_blood_pool ZONE life160 | !vesper_rose RING n5 more1 sz.8 life18 | !vesper_bat_swarm RING n2 more1 sz0.87 life24");
    recipe("vesper_guard", "vesper_blood_pool CASTER r1.5 life24");
    recipe("endless_night", "vesper_bat_orbit ORBIT n3 more1 life60 | vesper_scythe_arc RINGC n5 r2.2 sz0.76 life14 | vesper_blood_pool CASTER r2.6 life40 | vesper_coffin BEHIND r2 sz1.2 from3 life40");
    // ===== Strigoi Brood: the hunt, the plague
    recipe("plague_claw", "strigoi_tendril FAN n3 more1 r2.4 sz.9 ph55 life14 | strigoi_talon FAN n2 r1.8 sz0.72 ph30 from3 life12");
    recipe("swarm_burst", "strigoi_plague_bat BURST n6 more2 spd.45 sz1.15 life10 | strigoi_eye AIM y.8 sz1.1 life18");
    recipe("grave_step", "strigoi_maw CASTER r1.1 life20 | strigoi_maw AIM r1.1 life22 | strigoi_talon RINGC n4 r1.4 sz0.72 life12 from2");
    recipe("rot_cloud", "strigoi_maw AIM r2.2 life30 | strigoi_spore_cloud ZONE sz1.6 life200 | !strigoi_spore_cloud RING n3 more1 r2 sz1.0 life30");
    recipe("ambush", "strigoi_eye_orbit ORBIT n2 more1 life60 | strigoi_maw CASTER r1.3 life20");
    recipe("bat_storm", "strigoi_maw CASTER r1.2 life24");
    recipe("contagion", "strigoi_spore_cloud HITS n3 more1 sz0.81 life26 | strigoi_plague_bat SHOT sz1.1");
    recipe("night_feast", "strigoi_talon TARGET n1 sz.9 life14 | strigoi_tendril RING n4 r.9 sz.7 life16 more1");
    recipe("catacomb_shroud", "@strigoi_maw CASTER r2 life24 | strigoi_spore_cloud RING n6 more1 sz1.1 life28 | strigoi_eye RING n4 r1.2 sz.6 life18 from3");
    recipe("carrion_rain", "strigoi_maw AIM r1.8 life30 | strigoi_plague_bat RAIN n5 more2 sz1.2 gap2 dly6 | strigoi_spore_cloud AIM sz1.3 life26 from2 dly12");
    recipe("deathless_sleep", "strigoi_spore_cloud CASTER sz1.2 life40 | strigoi_eye_orbit ORBIT n3 life70");
    recipe("nosferatu", "strigoi_eye_orbit ORBIT n3 more1 life70 | strigoi_plague_bat RINGC n6 more2 r1.8 sz.9 spd.0 life16 | strigoi_talon RINGC n5 r2 sz.8 life18 from3");
    // ===== Lilin Coven: hexes and glyphs
    recipe("blood_bolt", "lilin_blood_drop SHOT sz1.0 grow.06");
    recipe("hex_of_frailty", "lilin_hex_brand OVER sz1 y.4 life34 | lilin_hex_glyph TARGET r1 life30");
    recipe("crimson_chain", "lilin_hex_glyph HITS r.8 life20");
    recipe("sigil_ward", "lilin_ward_rune ORBIT n3 more1 life60 | lilin_hex_glyph CASTER r1.4 life24");
    recipe("boiling_blood", "lilin_boil_orb AIM sz1.2 life16 | lilin_boil_orb RING n5 more1 r2 sz0.59 life14");
    recipe("coven_circle", "lilin_hex_glyph ZONE life200 | !lilin_hex_brand RING n3 more1 sz0.74 y.1 life30");
    recipe("sanguine_volley", "lilin_blood_drop FAN n3 ph14 r1 y1.2 sz1.1 spd.6 life14");
    recipe("puppet_strings", "lilin_marionette OVER sz0.85 y.2 life40 | lilin_hex_glyph TARGET r.9 life40");
    // the eclipse is a disc over the ring, not a wall: a smaller disc, three runes and a shorter life
    recipe("moon_eclipse", "@lilin_hex_glyph CASTER r2 life16 | lilin_eclipse AIM sz.6 y.1 life16 | lilin_ward_rune RING n3 more1 sz.6 life10");
    recipe("hemorrhage_storm", "lilin_hex_glyph AIM r1.8 life34 | lilin_boil_orb RAIN n5 more1 sz1.1 life18 gap2 dly6");
    recipe("familiar", "lilin_hex_glyph CASTER r1.6 life28");
    recipe("lilith_ascendant", "lilin_ward_rune ORBIT n4 more1 life70 | lilin_hex_glyph CASTER r2.5 life40 | lilin_eclipse BEHIND r1.4 y.4 sz.8 life40 from3");
    // ===== Draugr Host: bone, rust, chains
    recipe("grave_cleave", "draugr_cleave_arc FRONT r1.4 sz1.03 life11 more1 | draugr_grave_spike FAN n3 r2.4 ph35 sz.8 life14 from3");
    recipe("war_cry", "draugr_banner BEHIND r1.2 sz.9 life40 | draugr_chain_ring CASTER r1.5 life24");
    recipe("barrow_charge", "draugr_cleave_arc TRAIL n3 sz.9 more1 life12 | draugr_grave_hand TRAIL n3 sz0.64 life16 from2");
    recipe("iron_will", "draugr_chain_ring CASTER r1.2 life40 | draugr_tombstone BEHIND r1.2 sz0.79 life36");
    recipe("earthsplitter", "draugr_grave_spike LINE n6 more2 sz1 gap1 life16 | draugr_cleave_arc FRONT r2 sz1.03 life12 from3");
    recipe("taunt", "draugr_banner CASTER sz0.77 life30 | draugr_chain_ring CASTER r3.2 life26 | draugr_grave_hand RINGC n6 more1 r2.4 sz.7 life18");
    recipe("grave_slam", "@draugr_tombstone CASTER sz1 life14 | draugr_grave_spike RING n8 more2 sz.9 life16 | draugr_chain_ring CASTER r2.5 life18 from3");
    recipe("deathless_legion", "draugr_grave_hand CASTER sz.8 life18");
    recipe("blood_axe", "draugr_axe SHOT sz1.04 grow.06");
    recipe("unbroken_line", "draugr_chain_ring ZONE life200 | draugr_banner CASTER sz0.77 life140 | !draugr_grave_hand RING n4 more1 sz.7 life22");
    recipe("reaping_whirl", "draugr_cleave_arc RING n4 more1 sz0.77 life12 ph45 | draugr_axe BURST n4 spd.5 sz.7 life8 from3");
    recipe("revenant_king", "draugr_banner BEHIND r1.5 sz0.96 life70 | draugr_grave_hand RINGC n6 more1 r2 sz.9 life24 | draugr_chain_ring CASTER r2.6 life50 | draugr_tombstone RINGC n3 r3 sz.8 life30 from3");
    // ===== Frostfang: ice and rime
    recipe("rime_claw", "frost_claw FRONT r1.2 sz1.1 life11 more1 | frost_ice_lance FAN n3 r1.6 ph30 spd.35 sz0.65 life6 from3");
    recipe("glacial_roar", "@frost_rime_wolf CASTER sz0.76 life22 | frost_snowflake RING n4 more1 r1.8 sz.6 life20");
    recipe("frost_lunge", "frost_claw TRAIL n3 sz.9 more1 life11 | frost_snowflake TRAIL n2 sz0.52 life16 from2");
    recipe("ice_hide", "frost_ice_plate ORBIT n4 more1 life60 | frost_snowflake_orbit ORBIT n1 life60 from3");
    recipe("shatter_strike", "frost_ice_block TARGET sz.9 life14 | frost_claw TARGET sz1.2 ph45 life10 from3");
    recipe("blizzard", "frost_snowflake ZONE sz1.19 life200 | !frost_snowflake RING n4 more1 r2.4 sz.7 y.2 life26 | !frost_ice_lance RAIN n3 more1 sz1.1 life9 from3");
    // the lance itself is the beam of the cue; the props are a frost flower where it ends and one pale shard at the hand
    recipe("icicle_lance", "frost_snowflake TARGET sz.28 y.8 life10 from3 | frost_ice_lance_thrust FRONT sz.4 r.4 life8");
    recipe("winter_pack", "frost_snowflake CASTER sz0.89 life22");
    recipe("avalanche", "frost_rime_ring AIM r2.4 life30 | frost_boulder RAIN n4 more2 sz1.3 gap2 life18 dly6 | frost_snowflake AIM sz1.19 life24 from2 dly14");
    recipe("frozen_tomb", "frost_ice_block TARGET sz1.3 life50 | frost_snowflake OVER y.4 sz.6 life40 from3");
    recipe("polar_vortex", "frost_snowflake RING n5 more1 sz0.89 life22 | frost_ice_lance BURST n6 spd.35 sz0.65 life8 from2 | frost_rime_wolf CASTER sz0.76 life16 from3");
    recipe("winter_king", "frost_ice_plate ORBIT n5 more1 life70 | frost_snowflake_orbit ORBIT n2 life70 | frost_rime_wolf BEHIND r1.8 sz0.96 life40 | frost_ice_block CASTER sz.8 life20 from3");
    // ===== Moonhowl Pack: lunar light
    recipe("moon_fang", "moonhowl_moon_wolf SHOT sz1.0 spd.8 | moonhowl_crescent TARGET sz1.1 life10");
    recipe("pack_call", "moonhowl_paw_glyph CASTER r1.2 life24 | moonhowl_moonbeam CASTER sz.6 life14");
    recipe("lunar_beam", "moonhowl_moonbeam LINE n5 more1 sz.7 gap1 life14 | moonhowl_crescent FRONT r1 sz0.98 life10 from3");
    recipe("hunters_pace", "moonhowl_paw_glyph TRAIL n3 sz.6 r.8 life20 | moonhowl_moon_wolf BEHIND r.5 sz.8 spd.5 life8 from2");
    recipe("pounce", "moonhowl_paw_glyph CASTER r1 life20 | moonhowl_paw_glyph AIM r1.6 life26 | moonhowl_moon_wolf FRONT r1 sz.7 spd.8 life6 from2");
    recipe("moonlight_pool", "moonhowl_moon_ring ZONE life160 | !moonhowl_moonbeam RING n3 more1 r2 sz.6 life20");
    recipe("star_shards", "moonhowl_star_shard SHOT sz1.15 grow.05 | moonhowl_moon_disc AIM sz0.48 y.2 life10 from3 | moonhowl_moonbeam HITS sz.55 life12");
    recipe("alpha_mark", "moonhowl_paw_glyph TARGET r.9 life50 | moonhowl_moon_wolf OVER y.2 sz.85 spd.0 life30 from2");
    recipe("howl_of_the_moon", "@moonhowl_moon_disc BEHIND r.6 sz1.02 life30 | moonhowl_moon_ring CASTER r2.5 life28 | moonhowl_moon_wave CASTER r5 life22 | moonhowl_moonbeam RING n6 more2 r4 sz.7 life20");
    recipe("eclipse_bite", "moonhowl_crescent TARGET sz1.25 life12 ph25 | moonhowl_moon_wolf SHOT sz1.0 spd.9");
    recipe("full_pack", "moonhowl_moon_ring CASTER r2 life28 | moonhowl_moonbeam RINGC n4 r2.2 sz.6 life16 from2");
    recipe("moonwolf", "moonhowl_moon_disc BEHIND r1.5 sz1.02 life50 | moonhowl_moon_ring CASTER r2.2 life40 | moonhowl_star_shard BURST n6 more2 spd.2 sz0.69 life8");
    // ===== Bloodmaw Ravagers: rage
    recipe("gore", "bloodmaw_blood_fang TARGET sz.9 life14 | bloodmaw_claw TARGET sz.9 life10 from3");
    recipe("frenzy", "bloodmaw_rage_mask CASTER sz0.83 life30");
    recipe("bone_crusher", "bloodmaw_shockwave CASTER r4 life16 | bloodmaw_blood_fang RING n6 more2 sz.7 life14");
    recipe("blood_frenzy", "bloodmaw_rage_mask BEHIND r.5 sz.7 life30 | bloodmaw_blood_fang RINGC n4 r1.5 sz0.59 life14 from2");
    recipe("ravage", "bloodmaw_claw TRAIL n3 more1 sz1 life10 | bloodmaw_shockwave CASTER r1.6 life12 from3");
    recipe("skull_toss", "bloodmaw_skull SHOT sz0.97 | *bloodmaw_shockwave AIM r2 life14");
    recipe("chains_of_war", "bloodmaw_war_chain MID sz1 life12 | bloodmaw_blood_fang TARGET sz.6 life12 from3");
    recipe("bloodbath", "bloodmaw_claw RING n5 more1 sz0.77 life10 | bloodmaw_shockwave CASTER r3.5 life16");
    recipe("trophy_totem", "bloodmaw_totem CASTER sz0.84 life1200 | *bloodmaw_rage_mask CASTER sz.8 life16 | *bloodmaw_shockwave CASTER r3 life14");
    recipe("unstoppable", "bloodmaw_rage_mask CASTER sz0.83 life30 | bloodmaw_shockwave CASTER r2 life14 | bloodmaw_blood_fang RINGC n6 r1.8 sz.6 life14 from3");
    recipe("warband", "bloodmaw_shockwave CASTER r2.4 life16");
    recipe("maw_of_the_world", "bloodmaw_rage_mask BEHIND r1.2 sz1.04 life60 | bloodmaw_shockwave CASTER r4.5 life24 | bloodmaw_blood_fang RINGC n8 more2 r2.8 sz.9 life20 | bloodmaw_skull BURST n6 spd.3 sz.7 life8 from3");
    // ===== Thornhide Circle: the grove
    recipe("thorn_bolt", "thornhide_thorn_dart SHOT sz1.3 grow.06");
    recipe("rejuvenate", "thornhide_bloom CASTER sz.8 life30 | thornhide_leaves_orbit ORBIT n2 more1 life40");
    recipe("grasping_roots", "thornhide_vine RING n5 more2 r1.6 sz.9 life26 gap1 | thornhide_briar AIM sz.8 life22 from2");
    recipe("swarm_of_wasps", "thornhide_bloom CASTER sz.7 life24");
    recipe("barkskin", "thornhide_briar RINGC n5 r1.1 sz.6 life36 more1 | thornhide_leaves_orbit ORBIT n2 life50");
    recipe("wildfire_seed", "thornhide_seed AIM sz1 life14 y.4 | *thornhide_briar RING n6 more1 r1.6 sz.8 life14 | *thornhide_bloom AIM sz.9 life16");
    recipe("stag_spirit", "thornhide_antler_aura CASTER sz0.74 life30");
    recipe("thornwall", "thornhide_briar LINE n6 more2 sz1 gap1 life200 | !thornhide_vine LINE n3 sz.7 life30");
    recipe("storm_of_leaves", "thornhide_leaves FAN n4 more1 r2.6 ph30 sz1 life18 | thornhide_thorn_dart BURST n5 spd.45 sz0.87 life8 from3");
    recipe("lifebloom", "thornhide_bloom RING n6 more2 r2.4 sz.9 life30 | thornhide_bloom CASTER sz0.92 life30");
    // the ground shocks: a few briars at the rim and one vine at the feet; the nine old roots filled the screen
    recipe("earthquake", "@thornhide_vine RINGC n4 r1.6 sz.6 life12 | thornhide_briar RING n5 more1 sz.7 life12 | thornhide_vine CASTER sz.8 life14 from3");
    recipe("elder_stag", "thornhide_antler_aura CASTER sz1.2 life70 | thornhide_leaves_orbit ORBIT n3 more1 life70 | thornhide_bloom RINGC n5 r2.4 sz.7 life36 from3");
    // ===== Dawn Order: holy light
    recipe("smite", "dawn_smite_pillar TARGET sz1.07 life14 | dawn_embers TARGET sz.9 life30 | dawn_sun_burst OVER y.5 sz0.7 life10 from3");
    recipe("consecrate", "dawn_sun_circle ZONE life200 | !dawn_smite_pillar RING n3 more1 r2 sz.5 life14");
    recipe("shield_of_dawn", "dawn_halo_aura CASTER life50 | dawn_sun_burst CASTER sz0.7 y.2 life16");
    recipe("radiant_charge", "dawn_light_lance_thrust FRONT sz1.03 r.6 life12 | dawn_sun_burst TRAIL n2 sz0.7 life14 from2");
    recipe("judgment", "dawn_sun_circle AIM r2.2 life26 | dawn_smite_pillar AIM sz1.4 life16 dly4 | dawn_embers AIM sz1.2 life34 dly4 | dawn_light_lance RAIN n4 sz1.0 life8 from2 dly2");
    recipe("aura_of_valor", "dawn_halo_aura CASTER life70 | dawn_sun_burst RINGC n4 more1 r1.6 y.2 sz0.7 life30");
    recipe("holy_lance", "dawn_light_lance SHOT sz1.15 grow.06 | dawn_smite_pillar LINE n3 sz.5 gap2 life12 from3");
    recipe("sanctuary_bell", "dawn_bell CASTER sz1.1 life34 | dawn_sun_circle CASTER r2.5 life30 | dawn_sun_wave CASTER r5 life22");
    recipe("sunfire", "dawn_sun_burst FAN n3 more1 r2.4 ph30 sz.9 life14 | dawn_light_lance FAN n5 spd.4 sz0.54 ph35 life8 from3");
    recipe("angel_ward", "dawn_wings CASTER sz0.75 life30 | dawn_smite_pillar CASTER sz.6 life14");
    recipe("dawnbreak", "@dawn_sun_circle CASTER r2 life22 | dawn_sun_burst RING n8 more2 sz.8 life14 | dawn_smite_pillar RING n4 r.6 sz.6 life12 from3");
    recipe("seraphic_form", "dawn_wings BEHIND r.3 sz0.94 y0 life70 | dawn_halo_aura CASTER life70 | dawn_sun_circle CASTER r2.4 life40 | dawn_light_lance RINGC n4 r1.8 spd.0 sz.6 life16 from3");
    // ===== Gunwardens: powder and shot
    recipe("quickdraw", "gunwarden_muzzle_flash FRONT r.9 y.3 sz.9 | gunwarden_bullet SHOT sz1.2 spd2 | gunwarden_impact TARGET y.4 sz1 arr1 | gunwarden_casing BEHIND r.3 y1.2 sz.8 spd.12 life10");
    recipe("fan_the_hammer", "gunwarden_muzzle_flash FRONT r.9 y.3 sz.8 | gunwarden_bullet SHOT sz1.1 spd2 | gunwarden_impact TARGET y.4 sz.85 arr1 | gunwarden_casing BEHIND r.3 y1.2 sz.7 spd.12 life10");
    recipe("explosive_round", "gunwarden_bullet SHOT sz1.3 spd2 | gunwarden_impact AIM y.3 sz1.3 arr1 | *gunwarden_blast AIM sz.9 life22");
    recipe("steady_aim", "gunwarden_casing CASTER y1.6 sz.8 spd.05 life12 | gunwarden_smoke CASTER sz0.9 y.2 life20");
    recipe("piercing_shot", "gunwarden_bullet SHOT sz1.4 spd2.4 | gunwarden_muzzle_flash FRONT r.9 y.3 sz.75 | gunwarden_smoke LINE n3 sz0.9 life16 from3");
    recipe("caltrops", "gunwarden_caltrops ZONE life300 | !gunwarden_casing RING n3 sz.9 spd.05 life8");
    recipe("turret", "gunwarden_smoke CASTER sz.9 life20");
    recipe("ricochet", "gunwarden_bullet SHOT sz1.1 spd2 | gunwarden_impact HITS n3 y1 sz.9 arr1");
    recipe("smoke_and_powder", "gunwarden_smoke CASTER sz.8 life40 | gunwarden_smoke RING n6 more1 r2.6 sz.75 life34 | gunwarden_muzzle_flash CASTER y.3 sz1.1");
    // the bullet is the bolt of the cue (a tight fast streak); the props are the flash at the muzzle and the spark where it lands
    recipe("deadeye", "gunwarden_muzzle_flash FRONT r.9 y.3 sz.85 | gunwarden_impact TARGET y.3 sz1.0 arr1");
    recipe("powder_keg", "gunwarden_powder_keg CASTER sz1 life1200 | *gunwarden_blast CASTER sz1.1 life26 | *gunwarden_stave BURST n6 spd.25 sz1.5 life16 | *gunwarden_muzzle_flash CASTER y.3 sz1.2");
    recipe("high_noon", "gunwarden_smoke CASTER sz.8 life30 | gunwarden_casing BURST n6 more2 spd.18 sz.8 life14 | gunwarden_muzzle_flash RINGC n6 r1.2 y1 sz.9");
    // ===== Arcanum: arcane geometry
    recipe("arcane_missile", "arcanum_crystal_orbit ORBIT n1 life8 | arcanum_flask SHOT sz1.1 spd1.4");
    recipe("glyph_of_binding", "arcanum_glyph_circle CASTER r1.6 life20 | *arcanum_glyph_circle CASTER r2.2 life16 | *arcanum_rift CASTER sz.7 life14");
    recipe("transmute_blood", "arcanum_flask SHOT sz1.1 spd1.2 | arcanum_glyph_circle TARGET r1 life26");
    recipe("mirror_image", "arcanum_rune_ring_aura CASTER life40 | arcanum_crystal_orbit ORBIT n3 more1 life60");
    recipe("alchemical_flask", "arcanum_flask SHOT sz1.25 spd1.1 | arcanum_glyph_circle AIM r1.4 life20 | arcanum_crystal AIM sz.8 life14 from3");
    recipe("time_glyph", "arcanum_glyph_circle ZONE life200 | arcanum_hourglass ZONE sz1.2 life200 | !arcanum_crystal_orbit RING n4 more1 r2 sz.5 life26");
    // the arc is the lightning of the cue; one small rune ring marks each foe it reaches (it used to be a crystal and a ring each)
    recipe("chain_lightning", "arcanum_rune_ring HITS n5 sz.18 y.7 life9");
    recipe("homunculus", "arcanum_glyph_circle CASTER r1.5 life26 | arcanum_rift FRONT r1.8 sz.8 life22");
    recipe("philosophers_ward", "arcanum_rune_ring_aura CASTER life60 | arcanum_tome ORBIT n2 more1 life60");
    recipe("starfall", "arcanum_glyph_circle AIM r2.2 life32 | arcanum_star RAIN n5 more2 sz1.1 gap2 dly6 life16");
    recipe("elemental_vial", "arcanum_flask FAN n3 spd.9 sz1.1 ph24 life8 | arcanum_rune_ring FRONT r2 sz.6 life16 from3");
    recipe("magnum_opus", "arcanum_tome ORBIT n3 more1 life80 | arcanum_rune_ring_aura CASTER life80 | arcanum_glyph_circle CASTER r2.6 life44 | arcanum_hourglass BEHIND r1.5 sz.9 life50 from3");
    // ===== Nightblades: shadow steel
    recipe("backstab", "nightblade_slash_x TARGET sz.9 life10 | nightblade_dagger SHOT sz0.97 spd1.2 | nightblade_smoke TARGET sz0.62 from3 life14");
    recipe("shadow_dash", "nightblade_afterimage TRAIL n3 more1 sz1 life18 | nightblade_smoke TRAIL n2 sz0.62 life16");
    recipe("poison_kiss", "nightblade_dart SHOT sz1.3 grow.06");
    recipe("vanish", "nightblade_smoke CASTER sz1.06 life26 | nightblade_afterimage CASTER sz1 life22 | nightblade_shadow_gate BEHIND r.7 sz.7 life18 from3");
    recipe("blade_flurry", "nightblade_slash_x RING n4 more1 sz0.89 life9 | nightblade_dagger BURST n6 spd.5 sz1.2 life9 from2");
    recipe("garrote", "nightblade_death_mark OVER sz.6 y.0 life32 | nightblade_slash_x TARGET sz.7 life12 ph90");
    recipe("shadow_clone", "nightblade_afterimage CASTER sz1 life22 | nightblade_smoke RINGC n4 r1.2 sz0.62 life18");
    recipe("smoke_veil", "nightblade_shade_ring ZONE life200 | nightblade_smoke ZONE sz1.06 life200 | !nightblade_smoke RING n4 more1 r2 sz.9 life28 | !nightblade_afterimage RING n2 r1.8 sz.9 life20 from3");
    recipe("throat_slit", "nightblade_shadow_gate CASTER sz0.88 life16 | nightblade_shadow_gate AIM sz.9 life20 | nightblade_slash_x AIM sz.9 y0 life10");
    recipe("deadly_poison", "nightblade_dart BURST n5 spd.2 sz1.2 life12 | nightblade_smoke CASTER sz0.62 y.2 life20");
    recipe("death_mark", "nightblade_death_mark OVER sz0.97 life60 | nightblade_dagger OVER n1 y1.2 sz0.97 spd0 life20 from3");
    recipe("phantom", "nightblade_afterimage RINGC n4 more1 r1.6 sz1 life40 | nightblade_smoke CASTER sz1.06 life40 | nightblade_shadow_gate BEHIND r.9 sz1 life40 from3");
    // ===== Bjornheim Hold: axes, runes and bears
    recipe("cleaving_stroke", "bjorn_axe FRONT r1.2 y1 sz.9 spd.05 life6 more1 | bjorn_bear_paw FRONT r1.8 life12 from3");
    recipe("shield_wall", "bjorn_shield RINGC n5 more1 r1.3 sz.8 life50 | bjorn_rune_stone CASTER sz0.57 life20");
    recipe("thrown_axe", "bjorn_axe SHOT sz1.25 grow.06");
    recipe("war_horn", "@bjorn_rune_stone RINGC n4 r1.6 sz0.57 life24 | bjorn_ice_wave RING n6 more1 sz.6 r4 life22 | bjorn_bear_paw CASTER r3 life24");
    recipe("ward_rune", "bjorn_rune_stone CASTER sz.9 life1200 | *bjorn_spear RAIN n3 sz.8 life8 | *bjorn_rune_stone CASTER sz0.98 life14");
    recipe("thunder_strike", "bjorn_bear_paw AIM r1.8 life26 | bjorn_spear RAIN n3 more1 sz1.4 gap1 life10 dly5 | bjorn_rune_stone AIM sz.7 life14 dly8");
    recipe("bear_charge", "bjorn_ghost_bear_charge FRONT sz1 life14 | bjorn_bear_paw TRAIL n3 more1 sz.6 life20");
    recipe("honeyed_mead", "bjorn_rune_stone CASTER sz0.57 life24 | bjorn_shield RINGC n3 r1.3 sz0.79 life30");
    recipe("pine_bear", "bjorn_bear_paw CASTER r1.6 life28");
    recipe("fenrirs_chain", "bjorn_rune_stone RING n3 r.9 sz.6 life50 | bjorn_ice_wave TARGET sz.7 life30 from3");
    recipe("valkyrie_spear", "bjorn_spear SHOT sz1.2 spd1.6 | bjorn_spear LINE n4 sz.9 spd.8 gap1 from3 life10");
    recipe("great_bear", "bjorn_ghost_bear BEHIND r1.4 sz1.2 life70 | bjorn_bear_paw CASTER r2.8 life44 | bjorn_shield RINGC n6 r2.4 sz.8 life40 from3");
  }

  // ------------------------------------------------------------------ the sign of each bloodline

  /** The particle each bloodline leaves where its props appear; no two share one. */
  static ParticleOptions sign(int line) {
    // the common arts, powers and forms of a pact (lines 101 to 103) leave the pact's own mote
    if (line > 100) return PactFx.sign(line - 100);
    return switch (line) {
      case 0 -> ParticleTypes.CRIMSON_SPORE;
      case 1 -> ParticleTypes.WARPED_SPORE;
      case 2 -> ParticleTypes.WITCH;
      case 3 -> ParticleTypes.ASH;
      case 4 -> ParticleTypes.SNOWFLAKE;
      case 5 -> ParticleTypes.WHITE_SMOKE;
      case 6 -> ParticleTypes.SMALL_FLAME;
      case 7 -> ParticleTypes.COMPOSTER;
      case 8 -> ParticleTypes.WAX_ON;
      case 9 -> ParticleTypes.ELECTRIC_SPARK;
      case 10 -> ParticleTypes.ENCHANT;
      case 11 -> ParticleTypes.SMOKE;
      default -> ParticleTypes.SOUL_FIRE_FLAME;
    };
  }

  // ------------------------------------------------------------------ placing props

  /**
   * What a cast knows about itself. Points are in world space; {@code from}/{@code to} are the line of the art, {@code
   * center} and {@code radius} its area, {@code dur} how long it lasts, {@code repeat} marks the second and later bolts
   * of one cast, which only draw their projectile.
   */
  record Ctx(ServerPlayer p, int line, int lvl, int dur, Vec3 from, Vec3 to, Vec3 center, float radius, List<LivingEntity> hits, Vec3 dir3, boolean repeat) {
    Vec3 flat() {
      var d = new Vec3(to.x - from.x, 0, to.z - from.z);
      if (d.lengthSqr() < 1e-4) d = new Vec3(p.getLookAngle().x, 0, p.getLookAngle().z);
      if (d.lengthSqr() < 1e-4) d = new Vec3(0, 0, 1);
      return d.normalize();
    }

    /** A cast of {@code s} by {@code p}: from the eyes along the look, area on the caster. */
    static Ctx of(ServerPlayer p, Spellcraft.Spell s, float radius) {
      var eye = p.getEyePosition();
      return new Ctx(p, s.line(), Mastery.level(p, s.id()), s.dur(), eye, eye.add(p.getLookAngle().scale(Math.max(1, radius))), p.position(), radius, List.of(), p.getLookAngle(), false);
    }

    Ctx at(Vec3 from, Vec3 to, Vec3 center, List<LivingEntity> hits) {
      return new Ctx(p, line, lvl, dur, from, to, center, radius, hits, to.subtract(from).lengthSqr() < 1e-6 ? dir3 : to.subtract(from).normalize(), repeat);
    }

    Ctx with(int dur, boolean repeat) {
      return new Ctx(p, line, lvl, dur, from, to, center, radius, hits, dir3, repeat);
    }
  }

  private record Spot(Vec3 at, float yaw, float vh, float vy, float ph, int delay, boolean follow) {}

  /** Props spawned per cast are capped: a cast must stay cheap. */
  static final int CAP = 14;
  /** Ctx.dur marking a repeated strike of a multi-wave art. */
  static final int AGAIN = -7;
  private static final java.util.Map<String, Long> lastWave = new java.util.HashMap<>();

  static float yaw(double dx, double dz) {
    return (float) Math.toDegrees(Math.atan2(-dx, dz));
  }

  private static Vec3 ground(ServerLevel l, Vec3 v) {
    var pos = BlockPos.containing(v.x, v.y + 1, v.z);
    for (int i = 0; i < 8; i++) {
      var below = pos.below(i);
      if (!l.getBlockState(below).getCollisionShape(l, below).isEmpty()) return new Vec3(v.x, below.getY() + 1, v.z);
    }
    return v;
  }

  /** How many props of a layer for this mastery level. */
  static int count(Layer l, int lvl) {
    return Math.clamp(l.n + (lvl / 2) * l.more, 1, 10);
  }

  private static List<Spot> place(ServerLevel lv, Layer L, Def d, Ctx c, int n, int lvl) {
    var out = new ArrayList<Spot>();
    var p = c.p();
    var feet = p.position();
    var dir = c.flat();
    float yawF = yaw(dir.x, dir.z);
    float rad = L.r > 0 ? L.r : Math.max(1f, c.radius());
    int gap = L.gap;
    switch (L.pat) {
      case CASTER -> out.add(new Spot(feet.add(0, L.y, 0), yawF, 0, 0, L.ph, 0, d.follow));
      case FRONT -> out.add(new Spot(feet.add(dir.scale(L.r > 0 ? L.r : 1.4)).add(0, L.y, 0), yawF, 0, 0, L.ph, 0, false));
      case BEHIND -> out.add(new Spot(feet.add(dir.scale(-(L.r > 0 ? L.r : 1.2))).add(0, L.y, 0), yawF, 0, 0, L.ph, 0, d.follow));
      case AIM, ZONE -> out.add(new Spot(c.to().add(0, L.y, 0), yawF, 0, 0, L.ph, 0, false));
      case TARGET -> {
        var t = c.hits().isEmpty() ? c.to() : c.hits().get(0).position();
        out.add(new Spot(t.add(0, L.y, 0), yawF, 0, 0, L.ph, 0, false));
        for (int i = 1; i < n; i++) out.add(new Spot(t.add(0, L.y, 0), yawF + (i % 2 == 0 ? 1 : -1) * (20 + 25 * (i / 2)), 0, 0, L.ph + (i % 2 == 0 ? 1 : -1) * (30 * i), i * gap, false));
      }
      case HITS -> {
        int k = 0;
        for (var m : c.hits()) {
          if (k >= n) break;
          out.add(new Spot(m.position().add(0, L.y, 0), yawF, 0, 0, L.ph, k * gap, false));
          k++;
        }
        if (out.isEmpty()) out.add(new Spot(c.to().add(0, L.y, 0), yawF, 0, 0, L.ph, 0, false));
      }
      case OVER -> {
        var t = c.hits().isEmpty() ? c.to() : c.hits().get(0).position().add(0, c.hits().get(0).getBbHeight(), 0);
        out.add(new Spot(t.add(0, L.y, 0), yawF, 0, 0, L.ph, 0, false));
      }
      case MID -> {
        var m = c.from().lerp(c.to(), .45);
        out.add(new Spot(new Vec3(m.x, c.from().y - .6 + L.y, m.z), yawF, 0, 0, L.ph, 0, false));
      }
      case RING, RINGC -> {
        var center = L.pat == Pat.RINGC ? feet : c.center();
        for (int i = 0; i < n; i++) {
          double a = Math.toRadians(L.ph) + Math.PI * 2 * i / n;
          out.add(new Spot(center.add(Math.cos(a) * rad, L.y, Math.sin(a) * rad), yaw(Math.cos(a), Math.sin(a)), 0, 0, (float) Math.toDegrees(a), i * gap, false));
        }
      }
      case LINE, TRAIL -> {
        var a = L.pat == Pat.TRAIL ? c.from() : feet.add(dir.scale(1.2));
        var b = c.to();
        var base = new Vec3(0, L.y, 0);
        for (int i = 0; i < n; i++) {
          double f = n == 1 ? .5 : (double) i / (n - 1);
          var v = a.lerp(b, f);
          var at = L.pat == Pat.TRAIL ? v.add(base) : new Vec3(v.x, feet.y, v.z).add(base);
          float roll = L.ph + (i % 2 == 0 ? 35 : -35);
          out.add(new Spot(at, yawF, d.anim == ArtFx.Anim.FLY ? Math.max(.05f, L.spd) : 0, 0, roll, i * gap, false));
        }
      }
      case FAN -> {
        double spread = L.ph == 0 ? 40 : L.ph;
        for (int i = 0; i < n; i++) {
          double a = n == 1 ? 0 : -spread + 2 * spread * i / (n - 1);
          var v = dir.yRot((float) Math.toRadians(-a)).scale(L.r > 0 ? L.r : 2);
          var at = feet.add(v.x, L.y, v.z);
          float vh = d.anim == Anim.FLY ? Math.max(.05f, L.spd) : 0;
          out.add(new Spot(at, yaw(v.x, v.z), vh, 0, (float) a, i * gap, false));
        }
      }
      case SPIRAL -> {
        for (int i = 0; i < n; i++) {
          double a = i * 2.4, r = rad * (.25 + .75 * (i + 1) / n);
          out.add(new Spot(c.center().add(Math.cos(a) * r, L.y, Math.sin(a) * r), (float) Math.toDegrees(a), 0, 0, (float) Math.toDegrees(a), i * Math.max(1, gap), false));
        }
      }
      case RAIN -> {
        var rnd = p.getRandom();
        for (int i = 0; i < n; i++) {
          double a = rnd.nextDouble() * Math.PI * 2, r = Math.sqrt(rnd.nextDouble()) * rad;
          var g = ground(lv, c.center().add(Math.cos(a) * r, 0, Math.sin(a) * r));
          if (d.anim == Anim.FLY) {
            float v = L.spd > 0 ? L.spd : 1.0f;
            out.add(new Spot(g.add(0, v * 8, 0), 0, .03f, -v, 0, i * gap, false));
          } else out.add(new Spot(g.add(0, L.y, 0), (float) (rnd.nextDouble() * 360), 0, 0, 0, i * gap, false));
        }
      }
      case ORBIT -> {
        for (int i = 0; i < n; i++) out.add(new Spot(feet, yawF, 0, 0, 360f * i / n + L.ph, 0, true));
      }
      case BURST -> {
        var center = c.center();
        float speed = L.spd > 0 ? L.spd : .4f;
        for (int i = 0; i < n; i++) {
          double a = Math.PI * 2 * i / n + Math.toRadians(L.ph);
          out.add(new Spot(center.add(0, L.y + 1, 0), yaw(Math.cos(a), Math.sin(a)), speed, .02f, 0, 0, false));
        }
      }
      case SHOT -> {
        var dd = c.dir3();
        double hor = Math.sqrt(dd.x * dd.x + dd.z * dd.z);
        float speed = Math.min(.65f, L.spd > 0 ? L.spd : 1.0f); // slow enough to be seen
        out.add(new Spot(c.from(), yaw(dd.x, dd.z), (float) (hor * speed), (float) (dd.y * speed), 0, 0, false));
      }
    }
    return out;
  }

  /** Plays the layers of a recipe that belong to a phase. Returns the props it raised at once (delayed ones are not listed). */
  static List<Fx.Prop> play(String key, Phase phase, Ctx c) {
    var made = new ArrayList<Fx.Prop>();
    var recipe = RECIPES.get(key);
    var p = c.p();
    if (recipe == null || !(p.level() instanceof ServerLevel l)) return made;
    int lvl = c.lvl();
    int total = 0, layers = 0;
    for (var L : recipe) {
      if (L.phase != phase || lvl < L.from) continue;
      var d = DEFS.get(L.prop);
      if (c.repeat() && L.pat != Pat.SHOT) continue;
      // the second and third strike of a multi-wave art show only its first layer, thinner
      boolean again = c.dur() == AGAIN;
      if (again && layers++ > 0) continue;
      int n = count(L, lvl);
      if (again) n = Math.max(2, n / 2);
      var spots = place(l, L, d, c, n, lvl);
      float grow = 1 + L.grow * lvl;
      boolean first = true;
      for (var s : spots) {
        if (total >= CAP) break;
        float size = L.sz * grow;
        int life = L.life > 0 ? L.life : d.life;
        // every prop stays fully formed for at least eight ticks between its pop-in and its fade
        if (d.anim != Anim.FLY && d.anim != Anim.ORBIT && !d.brief) life = Math.max(life, d.in + d.out + 8);
        if (L.pat == Pat.ZONE || life >= 1000) life = Math.max(40, c.dur());
        float vh = s.vh, vy = s.vy;
        float yawS = s.yaw;
        // a projectile prop placed by a plain pattern (a casing, a wolf) still travels when the layer gives a speed
        if (d.anim == Anim.FLY && vh == 0 && L.spd > 0 && L.pat != Pat.SHOT && L.pat != Pat.RAIN) {
          vh = L.spd;
          if (L.pat == Pat.BEHIND) yawS += 100;
        }
        if (L.pat == Pat.SHOT) {
          double dist = Math.max(2, c.from().distanceTo(c.to()));
          double speed = Math.max(.1, Math.hypot(vh, vy));
          life = Math.max(10, (int) Math.ceil(dist / speed) + 2);
        } else if (d.anim == Anim.FLY && L.pat == Pat.BURST) life = L.life > 0 ? L.life : 8;
        if (d.flat) {
          // a disc centred on the caster stays at 2.5 blocks of radius (a bigger one swallows the camera); the mastery growth
          // below still widens it, and a wave that spreads (EXPAND) or a zone placed at the aim keeps the radius of its art
          float rr = L.r > 0 ? L.r : Math.max(1.2f, c.radius());
          if (!L.big && d.anim != Anim.EXPAND && (L.pat == Pat.CASTER || L.pat == Pat.RINGC)) rr = Math.min(rr, 2.5f);
          size = rr * 2 / d.span * grow;
        }
        int delay = s.delay + L.dly + (L.arr ? (int) Math.round(c.from().distanceTo(s.at) / .65) : 0);
        var prop = spawn(l, p, d, new Spot(s.at, yawS, s.vh, s.vy, s.ph, delay, s.follow), size, life, vh, vy, delay);
        if (prop != null) made.add(prop);
        if (first) {
          first = false;
          if (d.sound != null) l.playSound(null, BlockPos.containing(s.at), Sounds.get(d.sound), SoundSource.PLAYERS, .45f, .85f + p.getRandom().nextFloat() * .3f);
          SpellKit.dust(l, sign(c.line()), s.at.x, s.at.y + .4, s.at.z, 2, .3, .2, .3, .01);
        }
        total++;
      }
    }
    cues++;
    return made;
  }

  /** How many recipes have been played; the GameTest checks every art plays one. */
  static int cues;

  private static Fx.Prop spawn(ServerLevel l, ServerPlayer p, Def d, Spot s, float size, int life, float vh, float vy, int delay) {
    java.util.function.Supplier<Fx.Prop> go = () -> {
      var prop = Fx.spawnArt(l, d, s.at, size, life, s.yaw, vh, vy, s.ph);
      if (prop != null && s.follow) follows.add(new Follow(prop, p, s.at.y - p.getY(), Math.hypot(s.at.x - p.getX(), s.at.z - p.getZ()), d.anim != Anim.ORBIT));
      return prop;
    };
    if (delay <= 0) return go.get();
    later.add(new Later(l.getServer().getTickCount() + delay, go::get));
    return null;
  }

  /** A prop that rides an entity (orbiting books, halos, wings, the crown of an alpha ally). */
  record Follow(Fx.Prop prop, Entity owner, double dy, double back, boolean turn) {}

  record Later(long when, Runnable run) {}

  static final List<Follow> follows = new ArrayList<>();
  static final List<Later> later = new ArrayList<>();

  /** Rides a prop on an entity (used for the crown of an alpha ally). */
  static void ride(Fx.Prop prop, Entity owner, double dy) {
    if (prop != null) follows.add(new Follow(prop, owner, dy, 0, false));
  }

  // ------------------------------------------------------------------ call sites (Spellcraft, Minions, Arts)

  /** One projectile of a bolt art: {@code index} 0 draws the whole recipe, later bolts only their projectile. */
  static void shot(ServerPlayer p, Spellcraft.Spell s, Vec3 dir, Vec3 end, int index) {
    var from = p.getEyePosition().add(dir.scale(.7)).add(0, -.25, 0);
    play(s.id(), Phase.MAIN, new Ctx(p, s.line(), Mastery.level(p, s.id()), 0, from, end, end, s.size(), List.of(), dir.normalize(), index > 0));
  }

  /** A piercing line from the eyes to {@code end}. */
  static void line(ServerPlayer p, Spellcraft.Spell s, Vec3 end, Vec3 look, List<LivingEntity> hits) {
    var eye = p.getEyePosition();
    play(s.id(), Phase.MAIN, new Ctx(p, s.line(), Mastery.level(p, s.id()), 0, eye, end, end, s.size(), List.copyOf(hits), look, false));
  }

  static void cone(ServerPlayer p, Spellcraft.Spell s, float size, List<LivingEntity> hits) {
    var c = Ctx.of(p, s, size);
    play(s.id(), Phase.MAIN, c.at(c.from(), c.to(), c.center(), List.copyOf(hits)));
  }

  /** A wave or burst: the wind-up on the caster, then the strike at {@code at}. */
  static void wave(ServerPlayer p, Spellcraft.Spell s, Phase phase, Vec3 at, float size, List<LivingEntity> hits) {
    var c = Ctx.of(p, s, size);
    int dur = 0;
    if (phase == Phase.MAIN) {
      var key = p.getUUID() + s.id();
      long now = p.level().getGameTime();
      Long last = lastWave.put(key, now);
      if (last != null && now - last < 40 && now > last) dur = AGAIN;
    }
    play(s.id(), phase, new Ctx(p, s.line(), c.lvl(), dur, p.getEyePosition(), at, at, size, List.copyOf(hits), p.getLookAngle(), false));
  }

  /** One link of a chain art. */
  static void link(ServerPlayer p, Spellcraft.Spell s, Vec3 from, LivingEntity to) {
    var tip = to.getEyePosition();
    play(s.id(), Phase.MAIN, new Ctx(p, s.line(), Mastery.level(p, s.id()), 0, from, tip, to.position(), s.size(), List.of(to), tip.subtract(from).normalize(), false));
  }

  /** A dash: from where the caster stood to where they ended. */
  static void dash(ServerPlayer p, Spellcraft.Spell s, Vec3 start, Vec3 end, List<LivingEntity> hits) {
    play(s.id(), Phase.MAIN, new Ctx(p, s.line(), Mastery.level(p, s.id()), 0, start, end, end, s.size(), List.copyOf(hits), end.subtract(start).normalize(), false));
  }

  /** A blink: the gate where the caster left (WIND), then the arrival. */
  static void blink(ServerPlayer p, Spellcraft.Spell s, Phase phase, Vec3 from, Vec3 to) {
    play(s.id(), phase, new Ctx(p, s.line(), Mastery.level(p, s.id()), 0, from, to, to, s.size(), List.of(), to.subtract(from).lengthSqr() < 1e-6 ? p.getLookAngle() : to.subtract(from).normalize(), false));
  }

  static void target(ServerPlayer p, Spellcraft.Spell s, LivingEntity m) {
    play(s.id(), Phase.MAIN, new Ctx(p, s.line(), Mastery.level(p, s.id()), s.dur(), p.getEyePosition(), m.getEyePosition(), m.position(), s.size(), List.of(m), m.getEyePosition().subtract(p.getEyePosition()).normalize(), false));
  }

  static void self(ServerPlayer p, Spellcraft.Spell s, int dur) {
    play(s.id(), Phase.MAIN, Ctx.of(p, s, 2).with(dur, false));
  }

  /** A zone's centre piece (MAIN, lasting {@code dur}) and, each second, its pulse. */
  static List<Fx.Prop> zone(ServerPlayer p, Spellcraft.Spell s, Phase phase, Vec3 at, float size, int dur) {
    return play(s.id(), phase, new Ctx(p, s.line(), Mastery.level(p, s.id()), dur, p.getEyePosition(), at, at, size, List.of(), p.getLookAngle(), false));
  }

  static final Map<Object, List<Fx.Prop>> armed = new IdentityHashMap<>();

  /** Keeps the props of an armed trap so they go with it when it triggers or runs out. */
  static void arm(Object trap, List<Fx.Prop> props) {
    armed.put(trap, props);
  }

  static void disarm(Object trap) {
    var props = armed.remove(trap);
    if (props != null) for (var pr : props) if (!pr.isRemoved()) pr.discard();
  }

  /** The brass turret and its smoke: a prop that stays as long as the sentry, turned the way the caster looks. */
  static void turret(ServerPlayer p, Vec3 at, int dur, int lvl) {
    if (!(p.level() instanceof ServerLevel l)) return;
    var look = p.getLookAngle();
    Fx.spawnArt(l, DEFS.get("gunwarden_turret"), at, 1f + .04f * lvl, dur, yaw(look.x, look.z), 0, 0, 0);
    Fx.spawnArt(l, DEFS.get("gunwarden_smoke"), at.add(0, .2, 0), .6f, 24, 0, 0, 0, 0);
    SpellKit.dust(l, sign(9), at.x, at.y + .6, at.z, 6, .3, .2, .3, .03);
    cues++;
  }

  /** A sentry's shot: a flash at the muzzle and a casing thrown out. */
  static void muzzle(ServerLevel l, Vec3 at, Vec3 dir) {
    float y = yaw(dir.x, dir.z);
    Fx.spawnArt(l, DEFS.get("gunwarden_muzzle_flash"), at.add(dir.x * .7, 0, dir.z * .7), .6f, 4, y, 0, 0, 0);
    Fx.spawnArt(l, DEFS.get("gunwarden_casing"), at.add(0, .4, 0), .7f, 10, y + 90, .1f, .08f, 0);
  }

  // ------------------------------------------------------------------ summons

  static {
    // The way each ally comes and goes: the same grammar, placed at the ally (pattern AIM).
    recipe("in:blood_guard", "vesper_coffin AIM sz.9 life18 | vesper_blood_pool AIM r1 life18");
    recipe("out:blood_guard", "vesper_bat_swarm AIM sz.7 life20");
    recipe("in:grave_thrall", "strigoi_maw AIM r1 life20 | strigoi_spore_cloud AIM sz.5 life18");
    recipe("out:grave_thrall", "strigoi_spore_cloud AIM sz.7 life22");
    recipe("in:drowned_choir", "lilin_hex_glyph AIM r1.1 life20");
    recipe("out:drowned_choir", "lilin_boil_orb AIM sz.6 life16");
    recipe("in:draugr_archer", "draugr_grave_hand AIM sz.8 life18 | draugr_chain_ring AIM r.9 life16");
    recipe("out:draugr_archer", "draugr_chain_ring AIM r1 life14");
    recipe("in:frost_wolf", "frost_ice_block AIM sz.8 life16 | frost_snowflake AIM sz.5 life16");
    recipe("out:frost_wolf", "frost_snowflake AIM sz.6 life18");
    recipe("in:spirit_wolf", "moonhowl_paw_glyph AIM r.9 life18 | moonhowl_moonbeam AIM sz.45 life14");
    recipe("out:spirit_wolf", "moonhowl_moonbeam AIM sz.4 life14");
    recipe("in:ravager_wolf", "bloodmaw_shockwave AIM r1.5 life14 | bloodmaw_blood_fang AIM sz.55 life14");
    recipe("out:ravager_wolf", "bloodmaw_shockwave AIM r1.2 life12");
    recipe("in:wasp_swarm", "thornhide_bloom AIM sz.5 life18");
    recipe("out:wasp_swarm", "thornhide_leaves AIM sz.5 life16");
    recipe("in:thorn_stag", "thornhide_briar AIM sz.8 life18 | thornhide_leaves AIM sz.5 life16");
    recipe("out:thorn_stag", "thornhide_leaves AIM sz.7 life18");
    recipe("in:pine_bear", "bjorn_bear_paw AIM r1.5 life22");
    recipe("out:pine_bear", "bjorn_ghost_bear AIM sz.6 life18");
    recipe("in:angel_ward", "dawn_smite_pillar AIM sz.7 life16 | dawn_sun_circle AIM r1.2 life18");
    recipe("out:angel_ward", "dawn_wings AIM sz.6 life18");
    recipe("in:homunculus", "arcanum_glyph_circle AIM r.9 life18 | arcanum_crystal AIM sz.4 life14");
    recipe("out:homunculus", "arcanum_crystal AIM sz.4 life14");
    recipe("in:shadow_clone", "nightblade_shadow_gate AIM sz.7 life16 | nightblade_smoke AIM sz.5 life16");
    recipe("out:shadow_clone", "nightblade_smoke AIM sz.7 life18");
  }

  static {
    // The props of the 36 common arts, the 15 innate powers and the transformations (docs/ART_FX.md).
    PactFx.register();
  }

  /** Bloodline of each ally, for the sign particle. */
  static int lineOfAlly(String kind) {
    return switch (kind) {
      case "blood_guard" -> 0;
      case "grave_thrall" -> 1;
      case "drowned_choir" -> 2;
      case "draugr_archer" -> 3;
      case "frost_wolf" -> 4;
      case "spirit_wolf" -> 5;
      case "ravager_wolf" -> 6;
      case "wasp_swarm", "thorn_stag" -> 7;
      case "pine_bear" -> 12;
      case "angel_ward" -> 8;
      case "homunculus" -> 10;
      default -> 11;
    };
  }

  private static long allyTick = -1;
  private static int allyCount;

  /** An ally arrives ({@code in}) or leaves ({@code out}): props and the bloodline's sign. {@code lvl} grows them. */
  static void ally(ServerLevel l, ServerPlayer p, String kind, boolean arriving, Vec3 at, int lvl) {
    // a whole pack arrives in one tick: only its first three members get their own arrival props
    if (l.getGameTime() != allyTick) { allyTick = l.getGameTime(); allyCount = 0; }
    if (++allyCount > 3) return;
    var c = new Ctx(p, lineOfAlly(kind), lvl, 0, at, at, at, 1.2f, List.of(), p.getLookAngle(), false);
    play((arriving ? "in:" : "out:") + kind, Phase.MAIN, c);
  }

  /** The crown a high-mastery alpha ally wears: a prop that rides above its head. */
  static void crown(ServerLevel l, Entity ally, String kind, int life) {
    String id;
    float size, dy;
    switch (kind) {
      case "spirit_wolf" -> { id = "moonhowl_moon_ring"; size = .5f; dy = 1.5f; }
      case "frost_wolf" -> { id = "frost_snowflake_orbit"; size = 1f; dy = .2f; }
      case "ravager_wolf" -> { id = "bloodmaw_rage_mask"; size = .6f; dy = 1.1f; }
      case "thorn_stag" -> { id = "thornhide_antler_aura"; size = .9f; dy = 1.0f; }
      case "pine_bear" -> { id = "bjorn_ghost_bear"; size = .55f; dy = 2.1f; }
      default -> { return; }
    }
    var d = DEFS.get(id);
    ride(Fx.spawnArt(l, d, ally.position().add(0, dy, 0), size, life, 0, 0, 0, 0), ally, dy);
  }

  /** Forgets everything in flight (the showcase scene and the tests start each art clean). */
  static void clear() {
    follows.clear();
    later.clear();
    armed.clear();
    lastWave.clear();
  }

  static void init() {
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.ServerTickEvent.Post.class, Perf.w("ArtFx.tick", ArtFx::tick));
    NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.event.server.ServerStoppedEvent e) -> {
      follows.clear();
      later.clear();
      lastWave.clear();
      armed.clear();
    });
  }

  static void tick(ServerTickEvent.Post e) {
    if (follows.isEmpty() && later.isEmpty()) return;
    follows.removeIf(f -> {
      if (f.prop.isRemoved() || f.owner.isRemoved()) {
        f.prop.discard();
        return true;
      }
      if (f.prop.level() != f.owner.level()) return true;
      double a = Math.toRadians(f.owner.getYRot());
      f.prop.setPos(f.owner.getX() + Math.sin(a) * f.back, f.owner.getY() + f.dy, f.owner.getZ() - Math.cos(a) * f.back);
      if (f.turn) f.prop.getEntityData().set(Fx.Prop.YAW, f.owner.getYRot());
      f.prop.needsSync = true;
      return false;
    });
    if (!later.isEmpty()) {
      long now = e.getServer().getTickCount();
      var due = new ArrayList<Later>();
      later.removeIf(w -> {
        if (w.when > now) return false;
        due.add(w);
        return true;
      });
      for (var w : due) w.run.run();
    }
  }
}
