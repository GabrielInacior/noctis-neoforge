package br.noctis;

import static br.noctis.Noctis.*;
import static net.minecraft.world.effect.MobEffects.*;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;

/**
 * Forms are skills of their own. A pact has one innate form (the bat, the wolf, the armour of
 * the Wardens) that grows with the character's stage, and bloodlines teach more: the ancient,
 * primal and supreme forms. Every form is learned in the Blood Web, then bound to the single
 * <b>form slot</b> that the form key (V) casts, so the five wheel slots stay free for ordinary arts.
 *
 * <p>A form lasts for a time that grows with its {@link Mastery}: +50% a level, and no end at all
 * at the top (press the key again to leave it). While one is active the HUD shows a counter.
 * Casting while a form is active ends it.
 */
final class Forms {
  static final String[] INNATE = {"", "nightwing_form", "direwolf_form", "warden_form"};
  /** The form lasts until the player ends it. */
  static final int FOREVER = -1;
  private static final long LONG = 24000L * 365;

  private Forms() {}

  // ------------------------------------------------------------------ what is bound

  static boolean isForm(Arts.Art a) {
    return a.kind() == Arts.Kind.FORM;
  }

  static boolean isInnate(Arts.Art a) {
    return a.line() < 0 && a.id().equals(INNATE[a.pact()]);
  }

  /** The Arts.ALL index in the form slot, or the pact's innate form when nothing is bound, or -1. */
  static int slot(ServerPlayer p) {
    int pact = get(p, "path");
    int v = data(p).getIntOr("formslot", -1);
    if (v >= 0 && v < Arts.ALL.size()) {
      var a = Arts.ALL.get(v);
      if (isForm(a) && Arts.unlocked(p, a)) return v;
    }
    if (pact < 1 || pact > 3) return -1;
    int innate = Arts.index(INNATE[pact]);
    return innate >= 0 && Arts.unlocked(p, Arts.ALL.get(innate)) ? innate : -1;
  }

  /** Bind a learned form to the form slot; -1 clears it back to the innate form. */
  static void equip(ServerPlayer p, int art) {
    if (art < 0) data(p).remove("formslot");
    else {
      if (art >= Arts.ALL.size()) return;
      var a = Arts.ALL.get(art);
      if (!isForm(a)) {
        say(p, T.tr("§7Only forms fit the form slot."));
        return;
      }
      if (!Arts.unlocked(p, a)) {
        say(p, T.tr("§7Learn %s in the Blood Web first (Pact Menu, %s).", a.title(), net.minecraft.network.chat.Component.keybind("key.noctis.book")));
        return;
      }
      data(p).putInt("formslot", art);
      p.level().playSound(null, p.blockPosition(), Sounds.get("ui.art_equip"), SoundSource.PLAYERS, .7f, .8f);
    }
    Arts.sync(p);
  }

  // ------------------------------------------------------------------ length

  /** Base length in ticks before mastery. 0 for forms that are short utilities. */
  static int base(ServerPlayer p, Arts.Art a) {
    if (isInnate(a)) return skill(p, 2) ? 400 : 240;
    return switch (a.id()) {
      case "bat_form" -> 160;
      case "mist_form" -> 0;
      case "wolf_form" -> 300;
      case "ancient_form", "primal_form" -> 240;
      default -> {
        var s = a.line() < 0 ? null : Spellcraft.of(a.id());
        yield s == null || s.dur() <= 0 ? 240 : s.dur();
      }
    };
  }

  /** Total ticks for this player right now, or {@link #FOREVER}. */
  static int total(ServerPlayer p, Arts.Art a) {
    int base = base(p, a);
    if (base == 0) return 0;
    int level = Mastery.level(p, a);
    return level >= Mastery.MAX ? FOREVER : Math.round(base * Mastery.formDuration(level));
  }

  // ------------------------------------------------------------------ the body

  /**
   * The stage of the bloodline rig this player is seen as, or 0 for their own skin. The innate form grows with the character; the small
   * beasts (bat, true wolf) are the first body; the ancient, primal and supreme forms are the last one. Mist has no body.
   */
  static int body(ServerPlayer p) {
    if (get(p, "path") == 0) return 0;
    if (active(p, "end")) return stage(p);
    if (!active(p, "formend")) return 0;
    int idx = Arts.index(data(p).getStringOr("formart", ""));
    if (idx < 0) return 0;
    var a = Arts.ALL.get(idx);
    if (!isForm(a)) return 0;
    if (isInnate(a)) return stage(p);
    return switch (a.id()) {
      case "mist_form" -> 0;
      case "bat_form", "wolf_form" -> 1;
      default -> 3;
    };
  }

  /** Forms whose body is seen by everyone even though they give Invisibility: the bats are the disguise. */
  static boolean bodyShowsWhileInvisible(ServerPlayer p) {
    return !active(p, "end") && active(p, "formend") && data(p).getStringOr("formart", "").equals("bat_form");
  }

  // ------------------------------------------------------------------ casting

  /** The form key. */
  static void cast(ServerPlayer p) {
    int f = get(p, "path");
    if (f != 0 && Bloodline.line(p) < 0) {
      schoolless(p);
      return;
    }
    if (p.isSpectator() || !p.isAlive() || f == 0) {
      say(p, T.tr("§7Requires a pact, enough energy and a ready form."));
      return;
    }
    if (active(p, "formend")) {
      end(p);
      return;
    }
    int idx = slot(p);
    if (idx < 0) {
      say(p, T.tr("§7No form bound. Learn one in the Blood Web, then bind it in the Art Library (Pact Menu, %s).", net.minecraft.network.chat.Component.keybind("key.noctis.book")));
      return;
    }
    var art = Arts.ALL.get(idx);
    int price = Math.max(1, Math.round((Arts.cost(p, art) * Mastery.cost(p, art.id()) - (skill(p, 6) ? 10 : 0) - Bloodline.artDiscount(p)) * Trinkets.artCost(p)));
    if (active(p, "cool") || active(p, "lock") || get(p, "power") < price) {
      say(p, T.tr("§7Requires a pact, enough energy and a ready form."));
      return;
    }
    boolean ok;
    Mastery.begin(p, art);
    try {
      ok = isInnate(art) ? innate(p, art) : Arts.cast(p, art);
    } finally {
      Mastery.end();
    }
    if (!ok) {
      say(p, T.tr("§7No target in sight."));
      return;
    }
    gain(p, -price);
    if (skill(p, 7)) p.heal(6);
    int total = total(p, art);
    long cooldown = Math.round(20.0 * Arts.cooldown(p, art) * Web.cooldown(p) * Mastery.cooldown(p, art.id()) * (get(p, "seal") == 2 ? .75 : 1));
    data(p).putLong("cool", now(p) + cooldown);
    data(p).putLong("lock", now(p) + 10);
    if (total != 0) {
      data(p).putLong("formend", now(p) + (total == FOREVER ? LONG : total));
      data(p).putString("formart", art.id());
      data(p).putInt("formtotal", total);
    }
    Ledger.form(p);
    Mastery.gain(p, art, 2);
    Web.casting(p);
    Deeds.award(p, "form");
    say(p, T.tr("§d◆ %s", art.title()));
    FormStats.apply(p, true);
    say(p, T.tr("§7The form gives you: §f%s", FormStats.summary(p)));
    send(p);
  }

  /** The pact's own form: the bat, the wolf or the armour, sized by stage. */
  private static boolean innate(ServerPlayer p, Arts.Art art) {
    int f = get(p, "path");
    int total = total(p, art);
    data(p).putLong("end", now(p) + (total == FOREVER ? LONG : total));
    Ledger.form(p);
    if (winged(f, Bloodline.line(p), stage(p))) {
      data(p).putLong("batform", data(p).getLongOr("end", 0));
      p.getAbilities().mayfly = true;
      p.onUpdateAbilities();
    }
    Veil.transformed(p);
    PactFx.form(p, art.id(), true);
    p.level().playSound(null, p.blockPosition(), Sounds.get(f == 2 && Bloodline.line(p) == Bloodline.BJORN ? "art.transform_bear" : "change." + f), SoundSource.PLAYERS, 1.5f, 1);
    return true;
  }

  /** Every key a form or a timed art effect keeps on the player. */
  private static final String[] KEYS = {"formend", "formart", "formtotal", "end", "ancient", "primal", "wolfform", "spellscale", "spellform", "sp_ambushall", "sp_lifesteal", "sp_artpower", "sp_frostaura", "sp_healaura", "sp_deadeye", "sp_venomblade", "sp_thorns", "sp_packbuff", "sp_decoy", "sp_nightsight", "sp_knockres"};

  /** Nothing of a form survives death or the loss of the pact. */
  static void strip(net.minecraft.nbt.CompoundTag d) {
    for (String k : KEYS) d.remove(k);
    d.remove("batform");
    d.remove("spellflight");
  }

  /** Leave the form now. */
  static void end(ServerPlayer p) {
    var d = data(p);
    long now = now(p);
    if (d.contains("formart")) PactFx.form(p, d.getStringOr("formart", ""), false);
    for (String k : KEYS) d.remove(k);
    if (d.contains("batform")) d.putLong("batform", now);
    if (d.contains("spellflight")) d.putLong("spellflight", now);
    Ledger.form(p);
    send(p);
  }

  // ------------------------------------------------------------------ while it lasts

  /** Once a second. Keeps a lengthened or endless form alive and informs the client. */
  static void tick(ServerPlayer p) {
    boolean on = active(p, "formend");
    if (!on) {
      if (data(p).contains("formend")) end(p);
      return;
    }
    int idx = Arts.index(data(p).getStringOr("formart", ""));
    if (idx >= 0) sustain(p, Arts.ALL.get(idx));
    send(p);
  }

  /** The art's own effects last their original time; this keeps them going for the lengthened one. */
  private static void sustain(ServerPlayer p, Arts.Art a) {
    long keep = now(p) + 60;
    var d = data(p);
    switch (a.id()) {
      case "bat_form" -> {
        d.putLong("batform", keep);
        buff(p, INVISIBILITY, 60, 0);
        buff(p, SPEED, 60, 2);
      }
      case "wolf_form" -> {
        d.putLong("wolfform", keep);
        buff(p, SPEED, 60, 2);
        buff(p, JUMP_BOOST, 60, 1);
        buff(p, STRENGTH, 60, 0);
      }
      case "ancient_form" -> {
        d.putLong("ancient", keep);
        buff(p, STRENGTH, 60, 2);
        buff(p, RESISTANCE, 60, 1);
        buff(p, REGENERATION, 60, 1);
      }
      case "primal_form" -> {
        d.putLong("primal", keep);
        buff(p, STRENGTH, 60, 2);
        buff(p, RESISTANCE, 60, 1);
      }
      default -> {
        if (isInnate(a)) {
          d.putLong("end", Math.max(d.getLongOr("end", 0), keep));
          if (d.contains("batform")) d.putLong("batform", Math.max(d.getLongOr("batform", 0), keep));
          return;
        }
        var s = Spellcraft.of(a.id());
        if (s == null) return;
        for (String fx : s.self()) {
          String[] k = fx.split(":");
          var e = Spellcraft.effect(k[0]);
          if (e != null) buff(p, e, 60, Integer.parseInt(k[1]));
          else
            switch (k[0]) {
              case "flight" -> d.putLong("spellflight", keep);
              case "scale" -> d.putLong("spellscale", keep);
              case "ambushall", "lifesteal", "artpower", "frostaura", "healaura", "deadeye", "venomblade", "thorns", "packbuff", "decoy", "nightsight", "knockres" -> d.putLong("sp_" + k[0], keep);
              default -> {}
            }
        }
      }
    }
  }

  // ------------------------------------------------------------------ the counter

  /** What the HUD needs: ticks left (FOREVER when endless), the total, the art and its mastery. */
  record State(int left, int total, int art, int mastery) implements CustomPacketPayload {
    static final Type<State> TYPE = new Type<>(Identifier.fromNamespaceAndPath("noctis", "form_state"));
    static final StreamCodec<FriendlyByteBuf, State> CODEC =
        StreamCodec.of(
            (b, s) -> {
              b.writeVarInt(s.left + 1);
              b.writeVarInt(s.total + 1);
              b.writeVarInt(s.art + 1);
              b.writeVarInt(s.mastery);
            },
            b -> new State(b.readVarInt() - 1, b.readVarInt() - 1, b.readVarInt() - 1, b.readVarInt()));

    public Type<State> type() {
      return TYPE;
    }
  }

  static void send(ServerPlayer p) {
    if (p.connection == null || !p.connection.hasChannel(State.TYPE)) return;
    State s;
    if (!active(p, "formend")) s = new State(0, 0, -1, 0);
    else {
      int total = data(p).getIntOr("formtotal", 0);
      int art = Arts.index(data(p).getStringOr("formart", ""));
      long left = data(p).getLongOr("formend", 0) - now(p);
      s = new State(total == FOREVER ? FOREVER : (int) Math.max(0, left), total, art, art < 0 ? 0 : Mastery.level(p, Arts.ALL.get(art)));
    }
    Perf.send(p, s);
  }
}
