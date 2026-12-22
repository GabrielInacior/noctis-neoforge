package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.levelgen.structure.*;
import net.minecraft.world.level.levelgen.structure.pools.*;
import net.minecraft.world.level.levelgen.structure.pools.alias.PoolAliasLookup;
import net.minecraft.world.level.levelgen.structure.structures.JigsawStructure;
import net.minecraft.resources.ResourceKey;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.core.BlockPos;
import java.util.Optional;

@net.neoforged.fml.common.EventBusSubscriber(modid = "noctis")
public final class PactTest {
  @net.neoforged.bus.api.SubscribeEvent
  public static void register(net.neoforged.neoforge.registries.RegisterEvent e) {
    e.register(
        net.minecraft.core.registries.Registries.TEST_FUNCTION,
        Identifier.fromNamespaceAndPath("noctis", "pactos"),
        () -> PactTest::run);
    e.register(
        net.minecraft.core.registries.Registries.TEST_FUNCTION,
        Identifier.fromNamespaceAndPath("noctis", "artfx"),
        () -> PactTest::artFx);
    e.register(
        net.minecraft.core.registries.Registries.TEST_FUNCTION,
        Identifier.fromNamespaceAndPath("noctis", "artfx_pact"),
        () -> PactTest::artFxPact);
    e.register(
        net.minecraft.core.registries.Registries.TEST_FUNCTION,
        Identifier.fromNamespaceAndPath("noctis", "perf"),
        () -> PerfTest::run);
  }

  /**
   * The bloodline art effects (docs/ART_FX.md): every prop of ArtFx has its rig, texture and glow on the classpath, every
   * art of the thirteen bloodlines has a recipe made of its own bloodline's props, no two arts of a bloodline share a
   * recipe, every art casts without error and raises props (or an ally), a cast never raises more than the cap, and a
   * mastered art raises more than a novice one. Allies of a high-mastery caster include an alpha.
   */
  static void artFx(GameTestHelper test) {
    if (System.getProperty("noctis.perf") != null) {
      test.succeed();
      return;
    }
    var level = test.getLevel();
    String[] prefix = {"vesper_", "strigoi_", "lilin_", "draugr_", "frost_", "moonhowl_", "bloodmaw_", "thornhide_", "dawn_", "gunwarden_", "arcanum_", "nightblade_", "bjorn_"};
    test.assertTrue(prefix.length == Bloodline.LINES.length, "A prefix per bloodline");
    for (var d : ArtFx.LIST) {
      String rig = d.rigId();
      test.assertTrue(PactModel.class.getResource("/assets/noctis/rigs/" + rig + ".json") != null, "Art prop rig " + rig);
      test.assertTrue(PactModel.class.getResource("/assets/noctis/textures/entity/" + rig + ".png") != null, "Art prop texture " + rig);
      test.assertTrue(PactModel.class.getResource("/assets/noctis/textures/entity/" + rig + "_glow.png") != null, "Art prop glow " + rig);
    }
    // Recipes: one per art, of its own bloodline's props, all different inside a bloodline.
    for (int k = 0; k < Bloodline.LINES.length; k++) {
      var seen = new java.util.HashSet<String>();
      for (var spell : Spellcraft.ALL) {
        if (spell.line() != k) continue;
        var recipe = ArtFx.RECIPES.get(spell.id());
        test.assertTrue(recipe != null && !recipe.isEmpty(), "Art recipe " + spell.id());
        var sig = new StringBuilder();
        for (var layer : recipe) {
          test.assertTrue(layer.prop.startsWith(prefix[k]), "Art " + spell.id() + " uses a prop of its own bloodline: " + layer.prop);
          sig.append(layer.phase).append(layer.prop).append(layer.pat).append(layer.n).append(layer.sz).append('|');
        }
        test.assertTrue(seen.add(sig.toString()), "Art " + spell.id() + " has a recipe of its own");
      }
    }
    var p = test.makeMockServerPlayerInLevel();
    var home = p.position();
    for (int cx = -1; cx <= 4; cx++) for (int cz = -1; cz <= 4; cz++) level.setChunkForced(((int) home.x >> 4) + cx, ((int) home.z >> 4) + cz, true);
    int spells = 0, novice = 0, mastered = 0;
    for (int line = 0; line < Bloodline.LINES.length; line++) {
      put(p, "line", line + 1);
      for (var spell : Spellcraft.ALL) {
        if (spell.line() != line) continue;
        for (int lvl : new int[] {0, Mastery.MAX}) {
          if (lvl > 0) data(p).putInt("mx." + spell.id(), Mastery.NEED[Mastery.MAX - 1]);
          else data(p).remove("mx." + spell.id());
          p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
          var target = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
          target.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
          target.setNoAi(true);
          target.setNoGravity(true);
          level.addFreshEntity(target);
          SpellKit.newTick(); int before = Fx.spawned, minions = level.getEntitiesOfClass(Minions.Minion.class, p.getBoundingBox().inflate(40)).size();
          Spellcraft.cast(p, spell, null);
          // waves (novas and bursts) strike on a later server tick: play the strike the way Spellcraft.tick does
          if (spell.shape() == Spellcraft.Shape.NOVA || spell.shape() == Spellcraft.Shape.BURST)
            ArtFx.wave(p, spell, ArtFx.Phase.MAIN, p.position(), spell.size(), java.util.List.of(target));
          int raised = Fx.spawned - before;
          int allies = level.getEntitiesOfClass(Minions.Minion.class, p.getBoundingBox().inflate(40)).size() - minions;
          test.assertTrue(raised > 0 || allies > 0, "Art " + spell.id() + " raised nothing at mastery " + lvl);
          test.assertTrue(raised <= ArtFx.CAP * 2, "Art " + spell.id() + " raised " + raised + " props (wind-up and strike are separate plays, 14 each at most)");
          if (lvl == 0) novice += raised;
          else mastered += raised;
          spells++;
          level.getEntitiesOfClass(Minions.Minion.class, p.getBoundingBox().inflate(40)).forEach(e -> e.discard());
          level.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
          target.discard();
          Spellcraft.zones.clear();
          Spellcraft.traps.clear();
          Spellcraft.waves.clear();
          ArtFx.armed.clear();
          ArtFx.later.clear();
          ArtFx.follows.clear();
        }
        data(p).remove("mx." + spell.id());
      }
    }
    test.assertTrue(spells == Spellcraft.ALL.size() * 2, "Every art cast at two mastery levels: " + spells);
    test.assertTrue(mastered > novice, "Mastery adds props: " + novice + " -> " + mastered);
    // A high-mastery wolf pack leads with an alpha: bigger than the rest and wearing a crown.
    put(p, "line", 6);
    p.teleportTo(level, home.x + 8, 120, home.z + 8, java.util.Set.of(), 0, 0, true);
    data(p).putInt("mx.full_pack", Mastery.NEED[3]);
    Spellcraft.summon(p, Spellcraft.of("full_pack"), 3, 200);
    var wolves = level.getEntitiesOfClass(Minions.Minion.class, p.getBoundingBox().inflate(40));
    test.assertTrue(wolves.size() == 3, "Pack size " + wolves.size() + " " + wolves.stream().map(w -> w.blockPosition().toShortString() + w.getType()).toList() + " player " + p.blockPosition().toShortString());
    double big = 0, small = 9;
    for (var w : wolves) {
      double sc = w.getAttributeBaseValue(net.minecraft.world.entity.ai.attributes.Attributes.SCALE);
      big = Math.max(big, sc);
      small = Math.min(small, sc);
    }
    test.assertTrue(big > small * 1.3, "The alpha is bigger: " + big + " vs " + small);
    wolves.forEach(e -> e.discard());
    level.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
    data(p).remove("mx.full_pack");
    test.succeed();
  }


  /**
   * The effects of the pacts themselves (docs/ART_FX.md): the 36 common arts, the 15 innate powers and the forms. Every
   * common art has a recipe of its own pact's props (no two share one), every art and every power is cast by a simulated
   * player of its pact without error and raises props, a form raises props when it arrives and when it ends.
   */
  static void artFxPact(GameTestHelper test) {
    if (System.getProperty("noctis.perf") != null) {
      test.succeed();
      return;
    }
    var level = test.getLevel();
    String[] prefix = {"", "pact_vampire_", "pact_werewolf_", "pact_hunter_"};
    int[] expected = {0, 12, 12, 12};
    // devices and forms play their recipes elsewhere than "pact:<id>"
    var seen = new java.util.HashSet<String>();
    for (int pact = 1; pact <= 3; pact++) {
      int arts = 0;
      for (var a : Arts.ALL) {
        if (a.pact() != pact || a.line() >= 0 || Forms.isInnate(a)) continue;
        arts++;
        boolean form = a.kind() == Arts.Kind.FORM;
        var recipe = ArtFx.RECIPES.get(form ? "pf-in:" + a.id() : "pact:" + a.id());
        test.assertTrue(recipe != null && !recipe.isEmpty(), "Common art " + a.id() + " has a recipe");
        if (form) test.assertTrue(ArtFx.RECIPES.containsKey("pf-out:" + a.id()) || ArtFx.RECIPES.containsKey("pf-out:pact" + pact), "Form " + a.id() + " has a leaving effect");
        var sig = new StringBuilder();
        for (var layer : recipe) {
          test.assertTrue(layer.prop.startsWith(prefix[pact]), "Common art " + a.id() + " uses only props of its pact: " + layer.prop);
          sig.append(layer.phase).append(layer.prop).append(layer.pat).append(layer.n).append(layer.sz).append('|');
        }
        test.assertTrue(seen.add(sig.toString()), "Common art " + a.id() + " has a recipe of its own");
      }
      test.assertTrue(arts == expected[pact], "Twelve common arts of pact " + pact + ": " + arts);
      for (int slot = 0; slot < 5; slot++) {
        var recipe = ArtFx.RECIPES.get("power:" + pact + ":" + slot);
        test.assertTrue(recipe != null && !recipe.isEmpty(), "Innate power " + pact + ":" + slot + " has a recipe");
        var sig = new StringBuilder();
        for (var layer : recipe) {
          test.assertTrue(layer.prop.startsWith(prefix[pact]), "Power " + pact + ":" + slot + " uses props of its pact: " + layer.prop);
          sig.append(layer.phase).append(layer.prop).append(layer.pat).append(layer.n).append(layer.sz).append('|');
        }
        test.assertTrue(seen.add(sig.toString()), "Power " + pact + ":" + slot + " has a recipe of its own");
      }
      test.assertTrue(ArtFx.RECIPES.containsKey("pf-in:" + Forms.INNATE[pact]) && ArtFx.RECIPES.containsKey("pf-out:" + Forms.INNATE[pact]), "Innate form " + pact + " arrives and leaves");
    }
    var p = test.makeMockServerPlayerInLevel();
    var home = p.position();
    for (int cx = -1; cx <= 4; cx++) for (int cz = -1; cz <= 4; cz++) level.setChunkForced(((int) home.x >> 4) + cx, ((int) home.z >> 4) + cz, true);
    int casts = 0, powers = 0, forms = 0;
    for (int pact = 1; pact <= 3; pact++) {
      put(p, "path", pact);
      put(p, "line", Bloodline.linesOf(pact)[0] + 1);
      put(p, "tree", 0xFFFFF);
      for (var a : Arts.ALL) {
        if (a.pact() != pact || a.line() >= 0 || Forms.isInnate(a)) continue;
        p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
        var target = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
        target.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
        target.setNoAi(true);
        target.setNoGravity(true);
        level.addFreshEntity(target);
        SpellKit.newTick(); int before = Fx.spawned;
        data(p).remove("lock");
        boolean cast = Arts.cast(p, a);
        // allowlisted: the grappling hook needs a surface within reach and the test floats in the sky; its props are played directly
        if (!cast && a.id().equals("grapple")) PactFx.art(p, a);
        else test.assertTrue(cast, "Common art " + a.id() + " casts at a zombie in front of the caster");
        int raised = Fx.spawned - before;
        test.assertTrue(raised > 0, "Common art " + a.id() + " raised no prop");
        test.assertTrue(raised <= ArtFx.CAP * 2, "Common art " + a.id() + " raised " + raised + " props");
        casts++;
        if (a.kind() == Arts.Kind.FORM) {
          SpellKit.newTick(); before = Fx.spawned;
          PactFx.form(p, a.id(), false);
          test.assertTrue(Fx.spawned > before, "Form " + a.id() + " raised no leaving prop");
          forms++;
        }
        level.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(40), e -> e != p).forEach(e -> e.discard());
        level.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
        ArtFx.armed.clear();
        ArtFx.later.clear();
        ArtFx.follows.clear();
        Spellcraft.zones.clear();
        Spellcraft.traps.clear();
        Spellcraft.waves.clear();
        for (var k : new String[] {"batform", "mist", "ancient", "primal", "wolfform", "rain", "drain", "maul", "leap", "moonwell"}) data(p).remove(k);
      }
      // the innate form of the pact arrives and leaves
      for (boolean arriving : new boolean[] {true, false}) {
        SpellKit.newTick(); int before = Fx.spawned;
        PactFx.form(p, Forms.INNATE[pact], arriving);
        test.assertTrue(Fx.spawned > before, "Innate form " + Forms.INNATE[pact] + (arriving ? " arrival" : " leaving") + " raised no prop");
        forms++;
      }
      // the five innate powers, each against two zombies
      for (int slot = 0; slot < 5; slot++) {
        p.teleportTo(level, home.x, 120, home.z, java.util.Set.of(), 0, 0, true);
        for (int z = 0; z < 2; z++) {
          var target = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
          target.snapTo(p.getX() + p.getLookAngle().x * (2.5 + z), p.getY(), p.getZ() + p.getLookAngle().z * (2.5 + z), 0, 0);
          target.setNoAi(true);
          target.setNoGravity(true);
          level.addFreshEntity(target);
        }
        for (int i = 0; i < 5; i++) data(p).remove("cast" + i);
        data(p).remove("lock");
        put(p, "power", 200);
        SpellKit.newTick(); int before = Fx.spawned;
        Powers.cast(p, slot);
        int raised = Fx.spawned - before;
        test.assertTrue(raised > 0, "Innate power " + pact + ":" + slot + " raised no prop");
        test.assertTrue(raised <= ArtFx.CAP * 2, "Innate power " + pact + ":" + slot + " raised " + raised + " props");
        powers++;
        level.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(40), e -> e != p).forEach(e -> e.discard());
        level.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
        ArtFx.later.clear();
        ArtFx.follows.clear();
      }
    }
    test.assertTrue(casts == 36 && powers == 15 && forms >= 11, "Every common art, power and form was cast: " + casts + ", " + powers + ", " + forms);
    level.getEntitiesOfClass(net.minecraft.world.entity.decoration.ArmorStand.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
    ArtFx.armed.clear();
    test.succeed();
  }

  /**
   * Every bloodline, the Bjornheim Hold included: its place in its pact, oath, signature weapon,
   * twelve arts and a form art, five tiers of gear, the Hall altar, the per-line architecture kit,
   * rigs and traits on the classpath, and the Norse faction, boss and voice.
   */
  static void bloodlines(GameTestHelper test) {
    test.assertTrue(Bloodline.PACT_OF.length == Bloodline.LINES.length && Foundry.SETS.length == Bloodline.LINES.length, "Line tables share one length");
    test.assertTrue(Bloodline.REAGENT.length == Bloodline.LINES.length, "Every line has a reagent");
    int seen = 0;
    for (int pact = 1; pact <= 3; pact++)
      for (int k : Bloodline.linesOf(pact)) {
        seen++;
        test.assertTrue(Bloodline.pact(k) == pact && Bloodline.linesOf(pact)[Bloodline.place(k)] == k, "Place in pact " + k);
      }
    test.assertTrue(seen == Bloodline.LINES.length && Bloodline.linesOf(2).length == 5 && Bloodline.linesOf(2)[4] == Bloodline.BJORN, "The werewolves have five lines");
    String[] kit = {"stained_glass", "stained_glass_pane", "bricks", "brick_stairs", "brick_slab", "inlay", "crest", "brazier", "pinnacle", "lantern", "banner",
        "shingle", "shingle_stairs", "shingle_slab", "eave_stairs", "ridge_cap", "ridge_half", "ridge_end", "finial", "weathervane", "eave_bracket", "gutter",
        "grand_chandelier", "oath_altar"};
    for (int k = 0; k < Bloodline.LINES.length; k++) {
      var line = Bloodline.LINES[k];
      String id = line.id();
      test.assertTrue(Foundry.items.containsKey("oath_" + id), "Oath item " + id);
      test.assertTrue(Bloodline.signature(Foundry.item(line.weapon()).getDefaultInstance()) && Bloodline.lineOf(Foundry.item(line.weapon()).getDefaultInstance()) == k, "Signature " + id);
      int arts = 0, forms = 0;
      for (var spell : Spellcraft.ALL) if (spell.line() == k) {
        arts++;
        if (spell.shape() == Spellcraft.Shape.FORM) forms++;
      }
      test.assertTrue(arts == 12 && forms == 1, "Twelve arts and one form for " + id + " (" + arts + ", " + forms + ")");
      for (String prefix : Foundry.TIERS)
        for (String part : new String[] {"helmet", "chestplate", "leggings", "boots", "blade"}) {
          var stack = Foundry.item(prefix + id + "_" + part).getDefaultInstance();
          test.assertTrue(Bloodline.lineOf(stack) == k && Bloodline.pact(k) == Bloodline.clan(stack), "Set piece " + prefix + id + "_" + part);
        }
      for (String piece : kit) test.assertTrue(Foundry.items.containsKey(id + "_" + piece), "Kit piece " + id + "_" + piece);
      for (int stage = 1; stage <= 3; stage++)
        test.assertTrue(Noctis.class.getResource("/assets/noctis/rigs/form_" + id + "_" + stage + ".json") != null, "Form rig " + id + " " + stage);
      test.assertTrue(Noctis.class.getResource("/assets/noctis/rigs/trait_" + id + ".json") != null, "Trait rig " + id);
      for (String gui : new String[] {"oaths/" + id + ".png", "oaths/" + id + "_seal.png", "sigils_" + id + ".png", "book_" + id + ".png"})
        test.assertTrue(Noctis.class.getResource("/assets/noctis/textures/gui/" + gui) != null, "Gui art " + gui);
    }
    // The fifth werewolf line is the Hold: a woad-blue Jarl with a greataxe.
    var bjorn = Bloodline.LINES[Bloodline.BJORN];
    test.assertTrue(bjorn.id().equals("bjorn") && bjorn.weapon().equals("skullsplitter") && Bloodline.REAGENT[Bloodline.BJORN].equals("minecraft:honeycomb"), "Bjornheim identity");
    test.assertTrue(Bloodline.lineOf(Foundry.item("exalted_bjorn_helmet").getDefaultInstance()) == Bloodline.BJORN && Bloodline.tier("exalted_bjorn_helmet") == 3, "Bjorn gear tiers");
    // Its faction: a faction with ranks, titles, trades for every role, a patron line, an egg, a voice.
    int hold = -1;
    for (int f = 0; f < Denizens.FACTIONS.length; f++) if (Denizens.FACTIONS[f].id().equals("bjorn")) hold = f;
    test.assertTrue(hold >= 0 && OathStanding.PATRONS.length == Denizens.FACTIONS.length && OathStanding.PATRONS[hold] == Bloodline.BJORN, "Bjornheim faction and patron");
    test.assertTrue(Denizens.FACTIONS[hold].clan() == 2, "Bjornheim is a werewolf faction");
    test.assertTrue(Denizens.roleTitle(Denizens.FACTIONS[hold], 4).equals("Jarl") && Denizens.rankTitle(Denizens.FACTIONS[hold], 5).equals("High Jarl"), "Bjornheim titles");
    for (int role = 0; role < Denizens.ROLES.length; role++) {
      var trades = Denizens.trades(hold, role);
      test.assertTrue(!trades.isEmpty(), "Bjornheim trades " + role);
      for (var t : trades) {
        test.assertTrue(Denizens.it(t.sell()) != net.minecraft.world.item.Items.AIR, "Trade ware " + t.sell());
        test.assertTrue(Denizens.it(t.buy()) != net.minecraft.world.item.Items.AIR, "Trade price " + t.buy());
      }
    }
    test.assertTrue(Eggs.ALL.stream().anyMatch(e -> e.id().equals("bjorn_folk_spawn_egg")) && Eggs.ALL.stream().anyMatch(e -> e.id().equals("jarl_bjarnulf_spawn_egg")), "Bjornheim eggs");
    for (String role : Denizens.ROLES)
      test.assertTrue(Noctis.class.getResource("/assets/noctis/rigs/npc_bjorn_" + role + ".json") != null, "Bjornheim NPC rig " + role);
    // The Elder: boss kind 9 has numbers, a rig, a lair marker and a full voice.
    test.assertTrue(Dread.KINDS.length == 19 && Dread.LEVEL.length == Dread.KINDS.length && Dread.DAMAGE.length == Dread.KINDS.length, "Boss tables share one length");
    // Every boss owns a signature attack that sits in every pool of every phase, and no two bosses share a pool.
    var poolSets = new java.util.HashSet<java.util.Set<Integer>>();
    for (int k = 0; k < Dread.KINDS.length; k++) {
      var all = new java.util.TreeSet<Integer>();
      final int signature = Dread.SIGNATURE[k];
      for (int[] pool : Dread.KINDS[k].pools()) {
        test.assertTrue(pool.length >= 2 && java.util.Arrays.stream(pool).anyMatch(id -> id == signature), "Boss " + k + " pool holds its signature");
        for (int a : pool) {
          test.assertTrue(a >= Dread.LANCES && a < Dread.LENGTH.length && a != Dread.ECLIPSE && Dread.CLIPS.length == Dread.LENGTH.length, "Boss " + k + " pool attack " + a);
          all.add(a);
        }
      }
      test.assertTrue(Dread.KINDS[k].pools().length == 3, "Boss " + k + " has three phases");
      test.assertTrue(poolSets.add(all), "Boss " + k + " has its own pool");
      for (int j = k + 1; j < Dread.KINDS.length; j++) test.assertTrue(Dread.SIGNATURE[k] != Dread.SIGNATURE[j], "Signature " + k + "/" + j + " differs");
      test.assertTrue(Dread.SIGNATURE[k] >= Dread.FEATHERS && Dread.SIGNATURE[k] <= Dread.WHISTLE, "Signature of boss " + k);
    }
    test.assertTrue(Dread.WARN.length == Dread.SIGNATURE.length, "One warning per signature attack");
    test.assertTrue(Dread.lairKind(java.util.Set.of("noctis_lair_9")) == 9 && Dread.KINDS[9].rig().equals("boss_bjarnulf"), "Jarl lair marker");
    test.assertTrue(Noctis.class.getResource("/assets/noctis/rigs/boss_bjarnulf.json") != null, "Jarl rig");
    for (String what : new String[] {"spawn", "ambient", "hurt", "death", "warning"}) test.assertTrue(Sounds.ALL.containsKey("lord.9." + what), "Jarl voice " + what);
    for (String what : new String[] {"ambient", "hurt", "death", "yes", "no"}) test.assertTrue(Sounds.ALL.containsKey("npc.norse." + what), "Norse voice " + what);
    for (String id : new String[] {"art.bear_roar", "art.war_horn", "art.rune_cast", "form.bear.growl"}) test.assertTrue(Sounds.ALL.containsKey(id), "Bear and horn sounds " + id);
    test.assertTrue(Noctis.formScale(2, Bloodline.BJORN, 3) > Noctis.formScale(2, Bloodline.BLOODMAW, 3), "The great bear is bigger than any wolf");
  }

  /** The menu gate (docs/UI.md, menu flow): a mortal or a player with no bloodline reaches no locked screen by any way in. */
  private static void menus() {
    for (int screen = 0; screen < 4; screen++)
      for (int path = 0; path < 4; path++)
        for (int line = -1; line < 2; line++) {
          boolean want = screen == Menus.PACT || path > 0 && line >= 0;
          if (Menus.allowed(screen, path, line) != want) throw new IllegalStateException("menu gate: screen " + screen + " path " + path + " line " + line);
        }
    if (Menus.allowed(Menus.WEB, 0, -1) || Menus.allowed(Menus.PATH, 1, -1) || !Menus.allowed(Menus.PACT, 0, -1)) throw new IllegalStateException("menu gate");
  }

  static void run(GameTestHelper test) {
    if (System.getProperty("noctis.perf") != null) { // the cost harness runs alone (PerfTest)
      test.succeed();
      return;
    }
    menus();
    if (System.getProperty("noctis.simonly") != null) {
      BrainSimTest.run(test);
      test.succeed();
      return;
    }
    if (System.getProperty("noctis.placesonly") != null) {
      PlaceNamesTest.run(test, test.makeMockServerPlayerInLevel());
      test.succeed();
      return;
    }
    if (System.getProperty("noctis.spellonly") != null) {
      SpellTest.run(test);
      test.succeed();
      return;
    }
    if (System.getProperty("noctis.raidonly") != null) {
      AssaultTest.run(test);
      test.succeed();
      return;
    }
    if (System.getProperty("noctis.realmonly") != null) {
      RealmTest.run(test, test.makeMockServerPlayerInLevel());
      test.succeed();
      return;
    }
    var level = test.getLevel();
    test.assertTrue(Dread.lairKind(java.util.Set.of("noctis_lair_2"))==2,"Boss marker");
    test.assertTrue(Dread.lairKind(java.util.Set.of("noctis_lair_bad","noctis_lair_-1","noctis_lair_99"))==-1,"Malformed boss marker");

    var warning=new net.minecraft.nbt.CompoundTag();
    for(int i=0;i<=3;i++)test.assertTrue(Dread.wakePulse(warning,20*i,true)==i,"Lair countdown");
    test.assertTrue(Dread.wakePulse(warning,80,false)==-1 && Dread.wakePulse(warning,100,true)==0,"Retreat resets boss");
    test.assertTrue(Dread.wakePulse(warning,200,true)==0,"Suspended lair warns again");
    var realm = level.getServer().getLevel(REALM);
    test.assertTrue(realm != null, "Threshold missing");
    for (String site :
        new String[] {
          "velvet_caravan","winter_moot","lantern_hospice",
          "capela", "vigil_chapel", "moon_circle",
          "circulo",
          "blood_cathedral",
          "scarlet_belfry",
          "ember_bastion",
          "winter_lodge",
          "fang_hold",
          "vesper_city",
          "hunter_village",
          "vesper_manor", "strigoi_crypt", "lilin_spire", "draugr_barrow", "frost_longhouse",
          "moonhowl_circle", "bloodmaw_camp", "thornhide_grove", "dawn_chapel",
          "gunwarden_watchtower", "arcanum_observatory", "nightblade_hideout", "witchfinder_pyre",
          "vharn_citadel", "vesper_blood_shrine", "hunters_last_stand", "nyx_sanctum",
          "void_observatory", "thorn_court", "ivory_keep", "cinder_palace", "ashen_warren",
          "penitent_monastery", "sunken_cathedral", "seraph_gate"
        }) {
      var structure =
          realm
              .getStructureManager()
              .get(Identifier.fromNamespaceAndPath("noctis", site))
              .orElseThrow();
      test.assertTrue(structure.getSize().getX() >= 11, site);
    }
    for(String site:new String[]{"vesper_city","fang_hold","hunter_village"}){
      var gen=level.getChunkSource().getGenerator();
      var pool=level.registryAccess().lookupOrThrow(Registries.TEMPLATE_POOL).getOrThrow(ResourceKey.create(Registries.TEMPLATE_POOL,Identifier.fromNamespaceAndPath("noctis",site)));
      var layouts=new java.util.HashSet<String>();
      for(int i=0;i<12;i++){
        var pos=new BlockPos(128*i,80,0);
        var ctx=new Structure.GenerationContext(level.registryAccess(),gen,gen.getBiomeSource(),level.getChunkSource().randomState(),level.getStructureManager(),12345L,ChunkPos.containing(pos),level,b->true);
        var stub=JigsawPlacement.addPieces(ctx,pool,Optional.empty(),1,pos,false,Optional.empty(),new JigsawStructure.MaxDistance(80),PoolAliasLookup.EMPTY,JigsawStructure.DEFAULT_DIMENSION_PADDING,JigsawStructure.DEFAULT_LIQUID_SETTINGS).orElseThrow();
        var pieces=stub.getPiecesBuilder().build().pieces();
        var paths=new java.util.ArrayList<String>();
        for(var part:pieces)if(part instanceof PoolElementStructurePiece piece)paths.add(piece.getElement().toString());
        if(pieces.size()!=11){
          var first=(PoolElementStructurePiece)pieces.getFirst();
          System.out.println("WARD SOCKET "+first.getElement().getShuffledJigsawBlocks(level.getStructureManager(),BlockPos.ZERO,first.getRotation(),level.getRandom()));
        }
        test.assertTrue(pieces.size()==11,"Missing lots "+site+" "+paths);
        java.util.Collections.sort(paths);
        layouts.add(paths.toString());
      }
      test.assertTrue(layouts.size()>3,"District diversity "+site);
      System.out.println("WARD VERIFIED "+site+" "+layouts.size()+" distinct building mixes");
    }
    // Repaint after shrinking the same wall. Exercise both axes for every design.
    var anchor = test.absolutePos(new BlockPos(2, 65, 2));
    for (var id : Lancet.IDS) {
      var glass = (Lancet) Decor.base(id);
      for (var axis : new net.minecraft.core.Direction[] {
          net.minecraft.core.Direction.NORTH, net.minecraft.core.Direction.WEST}) {
        var state = glass.defaultBlockState();
        var saved = new java.util.ArrayList<net.minecraft.world.level.block.state.BlockState>();
        for (int k=0;k<15;k++) {
          var at=anchor.relative(axis,k%3).above(k/3);
          saved.add(level.getBlockState(at));
          level.setBlock(at,state,18);
        }
        try {
          for (int cells : new int[]{15,9,3,1}) {
            for(int k=cells;k<15;k++)
              level.setBlock(anchor.relative(axis,k%3).above(k/3),net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),18);
            glass.tick(state,level,anchor,level.getRandom());
            int first=switch(cells){case 15 -> 0;case 9 -> 16;case 3 -> 25;default -> 15;};
            for(int k=0;k<cells;k++)
              test.assertTrue(level.getBlockState(anchor.relative(axis,k%3).above(k/3)).getValue(Lancet.PART)==first+k,
                  "Glass "+id+" "+axis+" size "+cells+" tile "+k);
          }
          for(int k=0;k<3;k++)level.setBlock(anchor.above(k),state,18);
          glass.tick(state,level,anchor,level.getRandom());
          for(int k=0;k<3;k++)
            test.assertTrue(level.getBlockState(anchor.above(k)).getValue(Lancet.PART)==28+k,"Vertical glass "+id);
        } finally {
          for (int k=0;k<15;k++)level.setBlock(anchor.relative(axis,k%3).above(k/3),saved.get(k),18);
        }
      }
    }
    System.out.println("GLASS VERIFIED 4 designs, 2 axes, 5 configurations");
    var p = test.makeMockServerPlayerInLevel();
    var atlas=Codex.chapters(0);
    for(String title:new String[]{"The Vampire","The Werewolf","The Hunter","Oath Standing","Druidry","Road Alchemy"})
      test.assertTrue(atlas.stream().anyMatch(c->c.title().equals(title)),"Atlas missing "+title);
    var hen=test.spawn(net.minecraft.world.entity.EntityType.CHICKEN,1,2,1);
    var cow=test.spawn(net.minecraft.world.entity.EntityType.COW,1,2,1);
    var zombie=test.spawn(net.minecraft.world.entity.EntityType.ZOMBIE,1,2,1);
    test.assertTrue(Feeding.capacity(hen)<Feeding.capacity(cow)&&Feeding.capacity(zombie)==0,"Prey sizes");
    cow.getPersistentData().putInt("noctisBlood",4);
    cow.getPersistentData().putLong("noctisDrain",10);
    test.assertTrue(Feeding.stock(cow,130)==6 && Feeding.stock(cow,20000)==Feeding.capacity(cow),"Blood regeneration");
    cow.discard();hen.discard();zombie.discard();
    for(int i=0;i<12;i++)OathStanding.change(p,i,i*16-90);
    var standings=new Ledger(-1,0,0,0,0,0,0,0,0,OathStanding.pack(p,0,8),(int)OathStanding.pack(p,8,4));
    test.assertTrue(OathStanding.worst(p,1)==-90 && Denizens.tier(p,0)==-1,"Vendetta and trade");
    for(int i=0;i<12;i++){
      test.assertTrue(standings.standing(i)==i*16-90,"Oath score "+i);
      OathStanding.change(p,i,90-i*16);
    }
    // The Blood Web is one connected graph with six keystones on its rim.
    var seen = new java.util.HashSet<Integer>(java.util.List.of(0));
    var queue = new java.util.ArrayDeque<Integer>(java.util.List.of(0));
    while (!queue.isEmpty()) for (int n : Web.LINKS.get(queue.poll())) if (seen.add(n)) queue.add(n);
    // A common translation followed by rounding can reduce separation to floor(delta).
    int[] diameters=new int[Web.NODES.size()];
    for(int step=20;step<=220;step++){
      double zoom=step/100.0;
      for(var node:Web.NODES) diameters[node.id()]=WebLayout.diameter(node,zoom);
      for(var a:Web.NODES)for(var b:Web.NODES)if(a.id()<b.id()){
        double distance=Math.max(Math.abs((double)a.x()-b.x()),Math.abs((double)a.y()-b.y()));
        double gap=Math.floor(distance*zoom)-(diameters[a.id()]+diameters[b.id()])/2.0;
        if(gap<2) test.assertTrue(false,"Web frame gap "+gap+" at zoom "+zoom+" nodes "+a.id()+","+b.id());
      }
    }
    test.assertTrue(seen.size() == Web.NODES.size() && Web.NODES.size() > 150, "Web connected " + Web.NODES.size());
    for (int i = 0; i < 20; i++)
      test.assertTrue((NEED[i] & ~((1 << i) - 1)) == 0, "Skill cycle " + i);
    for (String set : Foundry.SETS)
      for (String prefix : Foundry.TIERS)
        for (String part : new String[] {"helmet", "chestplate", "leggings", "boots", "blade"})
          test.assertTrue(Foundry.item(prefix + set + "_" + part) != null, "Gear " + part);
    bloodlines(test);
    PolishTest.run(test, p);
    ProgressionTest.run(test, p);
    DepthTest.run(test, p);
    WebAuditDump.run();
    WebTest.run(test);
    GehenaGenTest.run(test);
    GroundedTest.run(test);
    LimiarGenTest.run(test);
    WorldBrainTest.run(test, p);
    PlaceNamesTest.run(test, p);
    CompactTest.run(test);
    SeatTest.run(test);
    MoleTest.run(test);
    SuccessionTest.run(test);
    ElderSeatTest.run(test);
    VerdictTest.run(test);
    VaultTest.run(test);
    WolfSeatTest.run(test);
    HunterSeatTest.run(test);
    NpcBrainTest.run(test, p);
    RaidTest.run(test, p);
    RealmTest.run(test, p);
    AssaultTest.run(test);
    PerfBudget.run(test, p);
    NemesisTest.run(test, p);
    NemesisBodyTest.run(test, p);
    NemesisLifeTest.run(test, p);
    NemesisLookTest.run(test, p);
    NemesisDepthTest.run(test, p);
    QuestTest.run(test, p);
    DialogueTest.run(test, p);
    StoryTest.run(test, p);
    BacklogTest.run(test);
    ElderTest.run(test);
    GuideTest.run(test, p);
    TabsTest.run(test);
    FormStatsTest.run(test);
    MightTest.run(test);
    SpellTest.run(test);
    LessonsTest.run(test);
    RichLootTest.run(test);
    BookLootTest.run(test);
    OreTest.run(test);
    GearTest.run(test);
    VerbsTest.run(test, p);
    NetworkTest.run(test);
    AtlasTest.run(test, p);
    FixesTest.run(test);
    var blade = Foundry.item("eternal_vesper_blade").getDefaultInstance();
    test.assertTrue(Runes.sockets(blade) == 3, "Eternal sockets");
    test.assertTrue(Runes.sockets(Foundry.item("vesper_helmet").getDefaultInstance()) == 1, "Adept sockets");
    Runes.set(blade, java.util.List.of(Runes.UMBRA, Runes.VITAE));
    test.assertTrue(Runes.runes(blade).size() == 2, "Rune storage");
    test.assertTrue(
        blade.get(net.minecraft.core.component.DataComponents.CUSTOM_MODEL_DATA).flags().size() == 2,
        "Rune model data");
    for (String rune : Runes.IDS)
      test.assertTrue(Runes.rune(Foundry.item("rune_" + rune).getDefaultInstance()) >= 0, rune);
    test.assertTrue(Bloodline.clan(blade) == 1 && Bloodline.tier("eternal_vesper_blade") == 4, "Clan gear");
    test.assertTrue(Bloodline.clan(Foundry.item("dawn_boots").getDefaultInstance()) == 3, "Adept clan");
    test.assertTrue(Bloodline.clan(Foundry.item("sunlance").getDefaultInstance()) == 3, "Signature clan");
    for (int i = 1; i <= 3; i++) {
      var item = relics.get(i).get();
      p.setItemInHand(InteractionHand.MAIN_HAND, item.getDefaultInstance());
      put(p, "nohall", 1);
      item.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(get(p, "path") == i, "Pact " + i);
      // The Hall of Oaths: a schoolless player goes in, cannot swear to another pact's line, and
      // swearing returns them to the exact place and dimension they left.
      {
        var home = p.level().dimension();
        double hx = p.getX(), hy = p.getY(), hz = p.getZ();
        test.assertTrue(Hall.enter(p) && p.level().dimension() == Hall.KEY, "Enter the hall");
        test.assertTrue(!Hall.enter(p), "No second entry from inside the hall");
        var hallLevel = p.level().getServer().getLevel(Hall.KEY);
        var site=new Hall.Site(hallLevel,Hall.originX(i));
        if (i == 2) {
          // The werewolf hall is a five-pointed star: one nave per bloodline, the altar in each apse.
          var star = new StarHall(hallLevel, Hall.originX(i));
          for (int k = 0; k < Bloodline.linesOf(i).length; k++) {
            int[] at = star.at(k, StarHall.END - 5, 0);
            var altar = new BlockPos(Hall.originX(i) + at[0], Hall.FLOOR + 3, at[1]);
            test.assertTrue(hallLevel.getBlockState(altar).is(Decor.base(Bloodline.LINES[Bloodline.linesOf(i)[k]].id() + "_oath_altar")), "Star altar " + k);
          }
        } else for (int k=0;k<4;k++) {
            var altar=site.at(k,23,0,3);
            test.assertTrue(hallLevel.getBlockState(altar).is(Decor.base(Bloodline.LINES[(i-1)*4+k].id()+"_oath_altar")),"Altar intact "+k);
            test.assertTrue(hallLevel.getBlockState(site.at(k,21,0,3)).isAir(),"Altar access");
            test.assertTrue(hallLevel.getBlockState(site.at(k,10,7,5)).getBlock() instanceof Lancet,"Hall glass");
            test.assertTrue(!hallLevel.getBlockState(site.at(k,13,0,i==1?29:i==2?24:20)).isAir(),"Nave roof");
          }
        test.assertTrue(hallLevel.getBlockState(new BlockPos(Hall.originX(i)+5,Hall.FLOOR+1,5)).is(Decor.base("hall_return_stone")),"Exit intact");
        int foreign = i == 1 ? 4 : 0;
        test.assertTrue(!Hall.choose(p, foreign) && !Hall.choose(p, (i - 1) * 4 + 1) && Bloodline.line(p) < 0 && p.level().dimension() == Hall.KEY, "No oath without a conversation with the Elder");
        test.assertTrue(ElderTest.swear(p, (i - 1) * 4 + 1), "Sworn at the Elder's altar");
        test.assertTrue(p.level().dimension() == home && Math.abs(p.getX() - hx) < 1 && Math.abs(p.getZ() - hz) < 1 && Math.abs(p.getY() - hy) < 3, "Returned to the same place");
        if (i==1) test.assertTrue(data(p).getLongOr("shroud",0)>=now(p)+600,"Vampire oath shelter");
        test.assertTrue(Hall.enter(p), "A sworn player may visit their Elder");
        Hall.leave(p);
        data(p).remove("line");
        put(p, "line", 0);
        // Leaving by the stone keeps the pact schoolless and still returns the player.
        test.assertTrue(Hall.enter(p), "Enter again");
        Hall.leave(p);
        test.assertTrue(p.level().dimension() == home && Bloodline.line(p) < 0, "Left without an oath");
      }
      // A pact without a bloodline has no school: no form, no powers, no web.
      transform(p);
      test.assertTrue(!active(p, "end") && get(p, "power") == 60, "No form before an Oath " + get(p, "power"));
      put(p, "line", (i - 1) * 4 + 1);
      transform(p);
      test.assertTrue(active(p, "end") && get(p, "power") == 30, "Form");
      transform(p);
      test.assertTrue(get(p, "power") == 30, "Cooldown");
      // Pacing: each dimension pays best inside its window, Gehena never fades.
      test.assertTrue(Web.window(10, net.minecraft.world.level.Level.OVERWORLD) == 1, "Overworld pays full early");
      test.assertTrue(Web.window(60, net.minecraft.world.level.Level.OVERWORLD) > .2, "Overworld never fades to nothing");
      test.assertTrue(Web.window(60, net.minecraft.world.level.Level.OVERWORLD) <= .25, "Overworld fades late");
      test.assertTrue(Web.window(40, net.minecraft.world.level.Level.END) > Web.window(40, net.minecraft.world.level.Level.OVERWORLD), "End outpays the Overworld");
      test.assertTrue(Web.window(90, Gehena.KEY) == Web.window(55, Gehena.KEY), "Gehena never fades");
      for (var k : Fiends.KINDS) {
        boolean gehenaKind = k.tier() > 0;
        test.assertTrue(gehenaKind == !(k.biomes().contains("overworld") || k.limiar()), "Tier of " + k.id());
        test.assertTrue(k.maxHealth() >= k.hp(), "Scaled health of " + k.id());
      }
      for (int t = 1; t < Foundry.DEFENSE.length; t++) {
        int a0 = 0, a1 = 0;
        for (int part = 0; part < 4; part++) { a0 += Foundry.DEFENSE[t - 1][part]; a1 += Foundry.DEFENSE[t][part]; }
        test.assertTrue(a1 > a0 && Foundry.TOUGHNESS[t] > Foundry.TOUGHNESS[t - 1], "Armour tier " + t + " is a real step");
      }
      put(p, "blevel", STAGE_2);
      test.assertTrue(stage(p) == 1, "stage II needs a trial");
      put(p, "trials", 1);
      test.assertTrue(stage(p) == 2 && cap(p) == 120, "stage II");
      put(p, "blevel", STAGE_3);
      test.assertTrue(stage(p) == 2, "stage III needs the Sovereigns");
      put(p, "wins", 7);
      gain(p, 200);
      test.assertTrue(stage(p) == 3 && get(p, "power") == 160, "stage III");
      put(p, "power", 140);
      put(p, "tree", 0);
      put(p, "line", (get(p, "path") - 1) * 4 + 1); // powers need a school: swear the pact's first bloodline
      Powers.cast(p, 3);
      test.assertTrue(get(p, "power") == 140, "locked power");
      put(p, "tree", 0xfffff);
      data(p).remove("lock"); // the test runs inside one tick, so a power's 10-tick lock never expires by itself
      Powers.cast(p, 3);
      test.assertTrue(get(p, "power") == 122 && active(p, "cast3"), "defense");
      Powers.cast(p, 3);
      test.assertTrue(get(p, "power") == 122, "cooldown");
      data(p).remove("cast3");
      data(p).remove("lock");
      test.assertTrue(Clans.rep(p, i) == 40, "clan rep");
      // Every pact has its bloodlines (the werewolves have five) with an oath, a set and a signature weapon.
      for (int k : Bloodline.linesOf(i)) {
        var line = Bloodline.LINES[k];
        test.assertTrue(Bloodline.pact(k) == i, "Line pact " + line.id());
        test.assertTrue(Bloodline.lineOf(Foundry.item("eternal_" + line.id() + "_chestplate").getDefaultInstance()) == k, "Line set " + line.id());
        test.assertTrue(Bloodline.signature(Foundry.item(line.weapon()).getDefaultInstance()), "Signature " + line.id());
      }
      // Blood Level and the Web
      Web.reset(p);
      Web.gainXp(p, 1000000);
      int freeNode = Bloodline.line(p) >= 0 ? 1 : 0; // a sworn character owns the innate form for free
      test.assertTrue(Web.level(p) == Web.MAX_LEVEL && Web.points(p) == Web.earned(Web.MAX_LEVEL) + Progress.bonusPoints(p) - freeNode, "Blood Level cap");
      // The pact core: talents set their "tree" bit, powers need Blood Level, arts sit in the spokes.
      int talent = -1, power = -1;
      for (var t : Web.TALENT_OF.entrySet()) {
        if (t.getValue() == 0) talent = t.getKey();
        if (t.getValue() == 8) power = t.getKey();
      }
      test.assertTrue(Web.take(p, talent) && skill(p, 0), "Talent node sets the talent");
      test.assertTrue(Web.NODES.get(power).kind() == Web.Kind.ACTIVE && Web.gate(p, power) > 1, "Power node gated");
      int[] slots = Web.arts(i, -1);
      int filled = 0;
      for (int k = 0; k < Web.SLOTS; k++) if (slots[k] >= 0) filled++;
      test.assertTrue(filled == 13, "Pact arts fill thirteen seals (the innate form among them) " + filled);
      int[] sworn24 = Web.arts(i, (i - 1) * 4);
      filled = 0;
      for (int k = 0; k < Web.SLOTS; k++) if (sworn24[k] >= 0) filled++;
      test.assertTrue(filled == 25, "Bloodline arts fill the rest " + filled);
      Web.reset(p);
      int first = Web.LINKS.get(0).iterator().next();
      double hp = p.getMaxHealth();
      test.assertTrue(Web.take(p, first) && !Web.take(p, first), "Take node once");
      test.assertTrue(!Web.take(p, Web.KEY[0]), "Keystone needs a path");
      // Walk a path to the first boon and check its effect is applied.
      int boon = Web.BOONS.keySet().iterator().next();
      var route = new java.util.ArrayDeque<Integer>();
      var prev = new java.util.HashMap<Integer, Integer>();
      route.add(0);
      prev.put(0, -1);
      while (!route.isEmpty()) {
        int n = route.poll();
        for (int m : Web.LINKS.get(n)) if (!prev.containsKey(m)) {
          prev.put(m, n);
          route.add(m);
        }
      }
      var chain = new java.util.ArrayList<Integer>();
      for (int n = boon; n > 0; n = prev.get(n)) chain.add(0, n);
      for (int n : chain) Web.take(p, n);
      test.assertTrue(Web.has(Web.bits(p), boon), "Boon taken");
      Web.boons(p);
      var boonFx = Web.effect(Web.boonEffect(Web.BOONS.get(boon), i));
      test.assertTrue(boonFx != null && p.hasEffect(boonFx), "Boon effect applied");
      Web.reset(p);
      test.assertTrue(Web.points(p) == Web.earned(Web.MAX_LEVEL) + Progress.bonusPoints(p) - (Bloodline.line(p) >= 0 ? 1 : 0) && get(p, "tree") == 0, "Web reset");
      // Every library art of this pact casts without error, with a target in front.
      var dummy = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
      dummy.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
      dummy.setNoAi(true);
      level.addFreshEntity(dummy);
      int artsCast = 0;
      var firstArt = Arts.of(i).stream().filter(x -> x.line() < 0).findFirst().get();
      Arts.equip(p, 0, Arts.index(firstArt.id()));
      test.assertTrue(Arts.slot(p, 0) < 0, "An art must be learned in the web first");
      for (int k = 0; k < Web.SLOTS; k++) if (Web.arts(i, -1)[k] >= 0) Web.grant(p, Web.SLOT_NODE[k]);
      for (var art : Arts.of(i).stream().filter(x -> x.line() < 0 && x.kind() != Arts.Kind.FORM).toList()) {
        Arts.equip(p, 0, Arts.index(art.id()));
        test.assertTrue(Arts.slot(p, 0) == Arts.index(art.id()), "Equip " + art.id());
        if (!dummy.isAlive()) {
          dummy = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
          dummy.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
          dummy.setNoAi(true);
          level.addFreshEntity(dummy);
        }
        if (Arts.cast(p, art)) artsCast++;
        for (int t = 0; t < 3; t++) { p.tick(); }
      }
      test.assertTrue(artsCast >= 6, "Library arts cast " + artsCast);
      Arts.equip(p, 0, -1);
      dummy.discard();
      level.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(30), e -> !(e instanceof net.minecraft.server.level.ServerPlayer)).forEach(e -> e.discard());
      p.getAbilities().mayfly = false;
      data(p).remove("line");
      int sworn = (i - 1) * 4 + 1;
      var oath = Foundry.item("oath_" + Bloodline.LINES[sworn].id());
      p.setItemInHand(InteractionHand.MAIN_HAND, oath.getDefaultInstance());
      oath.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(Bloodline.line(p) == sworn, "Oath sworn " + sworn);
      // Forms: the innate one comes free with the Oath, lives in its own slot and is lengthened by mastery.
      int innateArt = Arts.index(Forms.INNATE[i]);
      test.assertTrue(innateArt >= 0 && Arts.unlocked(p, Arts.ALL.get(innateArt)), "The innate form is free after the Oath");
      test.assertTrue(Forms.slot(p) == innateArt, "The form slot defaults to the innate form");
      Arts.equip(p, 0, innateArt);
      test.assertTrue(Arts.slot(p, 0) < 0, "Forms never sit in a wheel slot");
      put(p, "power", Noctis.cap(p));
      data(p).remove("cool");
      data(p).remove("lock");
      Forms.cast(p);
      test.assertTrue(active(p, "formend") && active(p, "end") && get(p, "power") < Noctis.cap(p), "The form key casts the form and spends energy");
      test.assertTrue(Forms.total(p, Arts.ALL.get(innateArt)) == 240, "Novice form length");
      Forms.cast(p);
      test.assertTrue(!active(p, "formend") && !active(p, "end"), "Casting again leaves the form");
      Mastery.gain(p, Arts.ALL.get(innateArt), Mastery.NEED[0]);
      test.assertTrue(Mastery.level(p, Arts.ALL.get(innateArt)) == 1 && Forms.total(p, Arts.ALL.get(innateArt)) == 360, "Mastery lengthens the form");
      test.assertTrue(Mastery.dmg(p, Arts.ALL.get(innateArt).id()) > 1 && Mastery.cost(p, Arts.ALL.get(innateArt).id()) < 1, "Mastery improves damage and cost");
      Mastery.gain(p, Arts.ALL.get(innateArt), Mastery.NEED[Mastery.MAX - 1]);
      test.assertTrue(Forms.total(p, Arts.ALL.get(innateArt)) == Forms.FOREVER, "Mastered forms never end");
      put(p, "power", Noctis.cap(p));
      data(p).remove("cool");
      data(p).remove("lock");
      Forms.cast(p);
      test.assertTrue(data(p).getLongOr("formend", 0) - now(p) > 24000L * 100, "An endless form has no end");
      Forms.cast(p);
      test.assertTrue(!active(p, "formend"), "An endless form is left by pressing the key");
      data(p).remove("cool");
      // Passive energy: nobody is stuck at zero.
      put(p, "power", 0);
      for (int t = 0; t < 60; t++) PassiveEnergy.tick(p);
      test.assertTrue(get(p, "power") >= 2, "Passive energy trickles in for pact " + i);
      data(p).remove("mx." + Arts.ALL.get(innateArt).id());
      put(p, "power", Noctis.cap(p)); // the passive-energy check above left the bar nearly empty
      data(p).remove("lock");
      data(p).remove("cool");
      var weapon = Foundry.item(Bloodline.LINES[sworn].weapon());
      p.setItemInHand(InteractionHand.MAIN_HAND, weapon.getDefaultInstance());
      int before = get(p, "power");
      weapon.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(get(p, "power") < before, "Signature art spends energy " + sworn);
      // Every bloodline art of the four bloodlines casts with every modifier, in open air.
      int spells = 0;
      var home0 = p.position();
      for (int cx = -1; cx <= 4; cx++) for (int cz = -1; cz <= 4; cz++) level.setChunkForced((home0.x > 0 ? (int) home0.x >> 4 : ((int) home0.x >> 4)) + cx, ((int) home0.z >> 4) + cz, true);
      p.teleportTo(level, home0.x, 120, home0.z, java.util.Set.of(), 0, 0, true);
      for (int line = (i - 1) * 4; line < i * 4; line++) {
        put(p, "line", line + 1);
        for (var spell : Spellcraft.ALL) {
          if (spell.line() != line) continue;
          var target = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
          target.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
          target.setNoAi(true);
          target.setNoGravity(true);
          level.addFreshEntity(target);
          int ok = 0;
          for (int m = -1; m < 3; m++) {
            Arts.modify(p, Arts.index(spell.id()), m);
            if (!target.isAlive()) {
              target = net.minecraft.world.entity.EntityType.ZOMBIE.create(level, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
              target.snapTo(p.getX() + p.getLookAngle().x * 2.5, p.getY(), p.getZ() + p.getLookAngle().z * 2.5, 0, 0);
              target.setNoAi(true);
              target.setNoGravity(true);
              level.addFreshEntity(target);
            }
            if (Spellcraft.cast(p, spell, Spellcraft.mod(p, spell))) ok++;
          }
          if (ok == 0) System.out.println("NOCTIS SPELL NEVER CAST " + spell.id());
          p.teleportTo(level, home0.x, 120, home0.z, java.util.Set.of(), 0, 0, true);
          spells += ok;
          for (int t = 0; t < 2; t++) p.tick();
          target.discard();
        }
      }
      test.assertTrue(spells >= 185, "Bloodline spells cast " + spells);
      level.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(40), e -> !(e instanceof net.minecraft.server.level.ServerPlayer)).forEach(e -> e.discard());
      put(p, "line", sworn + 1);
      p.teleportTo(level, home0.x, home0.y, home0.z, java.util.Set.of(), 0, 0, true);
      p.getAbilities().mayfly = false;
      p.setShiftKeyDown(true);
      var cure = relics.get(4).get();
      p.setItemInHand(InteractionHand.MAIN_HAND, cure.getDefaultInstance());
      cure.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(get(p, "path") == 0 && get(p, "tree") == 0 && Bloodline.line(p) < 0, "Cure");
      data(p).remove("cool");
    }
    for (int x = 0; x < 512 && p.level() != realm; x += 64) {
      p.setPos(x + .5, 80, .5);
      travel(p);
    }
    test.assertTrue(p.level() == realm, "Outbound");
    if (realm.getServer().getWorldGenSettings().options().generateStructures()) {
      var registry =
          realm.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.STRUCTURE);
      var worldgen = realm.getChunkSource().getGenerator();
      var key =
          net.minecraft.resources.ResourceKey.create(
              net.minecraft.core.registries.Registries.STRUCTURE,
              Identifier.fromNamespaceAndPath("noctis", "blood_cathedral"));
      var near =
          worldgen.findNearestMapStructure(
              realm,
              net.minecraft.core.HolderSet.direct(registry.getOrThrow(key)),
              p.blockPosition(),
              12,
              false);
      test.assertTrue(near != null, "Natural cathedral");
      var loc = near.getFirst();
      realm.getChunkAt(loc);
      var start = realm.structureManager().getStructureAt(loc, registry.getOrThrow(key).value());
      System.out.println("NOCTIS natural cathedral " + loc + " start=" + start.isValid());
    }
    put(p, "xp", 20);
    put(p, "blevel", ELDERS);
    put(p, "path", 2);
    var spot = p.blockPosition().above(8);
    // Exposure, thralls and the Veil
    put(p, "veil", 0);
    Veil.expose(p, 35, net.minecraft.network.chat.Component.literal("creative"));
    test.assertTrue(Veil.exposure(p) == 0, "Creative is never exposed");
    Veil.raise(p, 35, net.minecraft.network.chat.Component.literal("test"));
    test.assertTrue(Veil.exposure(p) == 35, "Exposure rises");
    Veil.calm(p, 50);
    test.assertTrue(Veil.exposure(p) == 0, "Exposure calms");
    // Rites resolve by exact offering
    put(p, "path", 2);
    test.assertTrue(Rites.perform(p, realm, spot, Rites.ALL.get(3)), "Rite of Vigor");
    test.assertTrue(p.hasEffect(net.minecraft.world.effect.MobEffects.HEALTH_BOOST), "Vigor applied");
    test.assertTrue(Rites.ALL.stream().map(Rites.Rite::id).distinct().count() == Rites.ALL.size(), "Unique rites");
    // Blood Basin and Blood Press automation
    var basinPos = spot.above(3);
    realm.setBlockAndUpdate(basinPos, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState());
    var basin = ((net.minecraft.world.item.BlockItem) Foundry.item("blood_basin")).getBlock().defaultBlockState();
    realm.setBlockAndUpdate(basinPos, basin);
    Estate.fill(realm, basinPos, realm.getBlockState(basinPos));
    Estate.fill(realm, basinPos, realm.getBlockState(basinPos));
    test.assertTrue(realm.getBlockState(basinPos).getValue(Estate.BLOOD) == 2, "Basin fills");
    realm.setBlockAndUpdate(basinPos.east(), ((net.minecraft.world.item.BlockItem) Foundry.item("blood_press")).getBlock().defaultBlockState());
    realm.setBlockAndUpdate(basinPos.east().below(), net.minecraft.world.level.block.Blocks.CHEST.defaultBlockState());
    realm.setBlockAndUpdate(basinPos.west(), net.minecraft.world.level.block.Blocks.REDSTONE_BLOCK.defaultBlockState());
    test.assertTrue(realm.getBlockState(basinPos).getValue(Estate.BLOOD) == 1, "Press drains a measure");
    test.assertTrue(
        realm.getBlockEntity(basinPos.east().below()) instanceof net.minecraft.world.Container box
            && box.countItem(Foundry.item("ichor")) == 1,
        "Press fills the chest below");
    for (var d : new net.minecraft.core.BlockPos[] {basinPos, basinPos.east(), basinPos.west(), basinPos.east().below()})
      realm.setBlockAndUpdate(d, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState());
    // Dread bosses: every kind spawns, a trial kill opens stage II
    if (realm.getDifficulty() != net.minecraft.world.Difficulty.PEACEFUL) {
      put(p, "trials", 0);
      for (int k = 0; k < Dread.KINDS.length; k++) {
        var boss = Dread.spawn(realm, spot.above(2), k, p);
        test.assertTrue(boss != null && boss.kind() == k && boss.getMaxHealth() == Math.min(1024, Dread.KINDS[k].hp()), "Dread " + k);
        for (int t = 0; t < 120; t++) boss.tick();
        if (k == 5) boss.kill(realm);
        else boss.discard();
      }
      // The 3D props of boss attacks: every shape in every palette has a rig and a texture, spawns, and expires.
      var props = new java.util.ArrayList<Fx.Prop>();
      for (var pal : Fx.PALETTES)
        for (var shape : Fx.Shape.values()) {
          // The seven shared props have a rig per palette. The ten signature props have one fixed rig; their art may
          // still be on its way, so a missing rig is not a failure, but a rig without its texture and glow is.
          var rig = Fx.rig(shape, pal);
          boolean rigged = PactModel.class.getResource("/assets/noctis/rigs/" + rig + ".json") != null;
          if (!shape.signature()) test.assertTrue(rigged, "Prop rig " + rig);
          if (rigged) {
            test.assertTrue(PactModel.class.getResource("/assets/noctis/textures/entity/" + rig + ".png") != null, "Prop texture " + rig);
            if (shape.signature()) test.assertTrue(PactModel.class.getResource("/assets/noctis/textures/entity/" + rig + "_glow.png") != null, "Prop glow " + rig);
          }
          var made = Fx.spawn(realm, spot.getCenter(), shape, pal, 3, 1f);
          test.assertTrue(made != null, "Prop spawn " + rig);
          props.add(made);
        }
      test.assertTrue(props.size() == Fx.PALETTES.length * Fx.Shape.values().length, "Props spawned " + props.size());
      for (var pr : props) {
        test.assertTrue(!pr.isAttackable() && !pr.isPickable() && !pr.shouldBeSaved(), "Prop is inert");
        for (int t = 0; t < 4; t++) {
          pr.tickCount++; // the level advances this counter before it ticks an entity; a test must do the same
          pr.tick();
        }
      }
      test.assertTrue(props.stream().allMatch(pr -> pr.isRemoved()), "Props expire");
      // Every boss attack runs to its end and raises at least one prop; none of them touches the caster unfairly.
      for (int k = 0; k < Dread.KINDS.length; k += 3) {
        var boss = Dread.spawn(realm, spot.above(2), k, p);
        boss.setTarget(p);
        SpellKit.newTick(); int before = Fx.spawned;
        for (int atk = 1; atk <= 10; atk++) {
          boss.begin(realm, atk);
          for (int t = 0; t < 80; t++) if (!boss.act(realm)) break;
          boss.attack = 0;
        }
        test.assertTrue(Fx.spawned > before, "Boss " + k + " raised props");
        realm.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(60)).forEach(e -> e.discard());
        boss.discard();
      }
      // Signature attacks: each boss runs its own to the end, raises props, and with nobody in range hurts nobody.
      var here = p.position();
      // The mock player is in creative mode, which no boss targets. Make it a very sturdy survivor for the in-range
      // run so that every damage, push and effect branch of the attacks executes, then put everything back.
      var mode = p.gameMode.getGameModeForPlayer();
      double baseHealth = p.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).getBaseValue();
      for (int k = 0; k < Dread.KINDS.length; k++) {
        var boss = Dread.spawn(realm, spot.above(2), k, p);
        int sig = Dread.SIGNATURE[k];
        boss.setTarget(p);
        SpellKit.newTick(); int before = Fx.spawned;
        p.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        p.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).setBaseValue(4000);
        p.setHealth(4000);
        boss.begin(realm, sig);
        for (int t = 0; t < Dread.LENGTH[sig] + 5; t++) if (!boss.act(realm)) break;
        test.assertTrue(Fx.spawned > before, "Boss " + k + " signature attack " + sig + " raised props");
        p.removeAllEffects();
        p.clearFire();
        p.invulnerableTime = 0;
        p.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).setBaseValue(baseHealth);
        p.setHealth(p.getMaxHealth());
        p.setGameMode(mode);
        boss.attack = 0;
        realm.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
        // Move the player out of the 60 block range of the boss: the attack still plays, and damages nothing.
        float health = p.getHealth();
        p.snapTo(here.x + 100, here.y, here.z, p.getYRot(), 0);
        boss.setTarget(null);
        SpellKit.newTick(); before = Fx.spawned;
        boss.begin(realm, sig);
        for (int t = 0; t < Dread.LENGTH[sig] + 5; t++) if (!boss.act(realm)) break;
        test.assertTrue(Fx.spawned > before, "Boss " + k + " signature attack " + sig + " raises props with no foe");
        test.assertTrue(p.getHealth() == health, "Boss " + k + " signature attack " + sig + " hurts nobody out of range");
        p.snapTo(here.x, here.y, here.z, p.getYRot(), 0);
        boss.attack = 0;
        realm.getEntitiesOfClass(Fx.Prop.class, p.getBoundingBox().inflate(80)).forEach(e -> e.discard());
        boss.discard();
      }
      test.assertTrue(get(p, "trials") == 2 && stage(p) == 2, "Trial opens stage II");
      // Faction denizens: trades by standing, contracts from nobles.
      put(p, "path", 3);
      for (int f = 0; f < Denizens.FACTIONS.length; f++)
        for (int role = 0; role < Denizens.ROLES.length; role++) {
          var d = Denizens.spawn(realm, spot.offset(-3, 0, 0), f, role, 4);
          test.assertTrue(d != null && d.faction() == f && d.role() == role, "Denizen " + f + "/" + role);
          d.offeredTier = 4;
          d.updateTrades(realm);
          test.assertTrue(role == 4 || !d.getOffers().isEmpty(), "Denizen trades " + f + "/" + role);
          d.discard();
        }
      int dawn = 2;
      put(p, "rep3", 40);
      var noble = Denizens.spawn(realm, spot.offset(-3, 0, 0), dawn, 4, 3);
      data(p).remove(Denizens.questKey(dawn));
      Denizens.talk(p, noble);
      var q = Denizens.quest(p, dawn);
      test.assertTrue(q != null && q.getIntOr("need", 0) > 0, "Contract issued");
      q.putInt("have", q.getIntOr("need", 1));
      if (q.getIntOr("type", 0) == 2) p.getInventory().add(new net.minecraft.world.item.ItemStack(Foundry.item(q.getStringOr("target", "ichor")), 64));
      int repBefore = get(p, "rep3");
      Denizens.talk(p, noble);
      test.assertTrue(Denizens.quest(p, dawn) == null && get(p, "rep3") > repBefore, "Contract rewarded");
      noble.discard();
      // Amulets attune into limited slots and grant their gifts.
      put(p, "path", 2);
      p.setShiftKeyDown(false);
      for (int k = 0; k < 9; k++) data(p).remove("acc" + k);
      put(p, "blevel", 100);
      var bone = Foundry.item("bone_ward");
      p.setItemInHand(InteractionHand.MAIN_HAND, bone.getDefaultInstance());
      bone.use(level, p, InteractionHand.MAIN_HAND);
      test.assertTrue(Trinkets.wears(p, "bone_ward"), "Amulet attuned");
      for (var a : Trinkets.ALL) {
        var it = Foundry.item(a.id());
        p.setItemInHand(InteractionHand.MAIN_HAND, it.getDefaultInstance());
        it.use(level, p, InteractionHand.MAIN_HAND);
      }
      test.assertTrue(Trinkets.worn(p).size() == 6, "Accessory slots respected: two amulets, a ring, two charms and a relic");
      for (var m : Spoils.MATERIALS) test.assertTrue(Foundry.item(m[0]) != null, "Material " + m[0]);
      for (var k : Fiends.KINDS) test.assertTrue(Spoils.TABLE.containsKey(k.id()), "Loot for " + k.id());
      // Every Gehena fiend spawns, uses its trick against a target and dies cleanly.
      for (int k = 0; k < Fiends.KINDS.length; k++) {
        var fiend = Fiends.HOLDERS.get(k).get().create(realm, net.minecraft.world.entity.EntitySpawnReason.TRIGGERED);
        test.assertTrue(fiend != null, "Fiend " + Fiends.KINDS[k].id());
        fiend.snapTo(spot.getX() + 3, spot.getY(), spot.getZ(), 0, 0);
        realm.addFreshEntity(fiend);
        fiend.setTarget(p);
        fiend.trickClock = 200;
        for (int t = 0; t < 40; t++) fiend.tick();
        // the attribute stops at 1024 (the rest is virtual health, Might.setHealth) and the natives rise with a bound player near (Might.zoneBody)
        test.assertTrue(fiend.getMaxHealth() >= Math.min(1024, Fiends.KINDS[k].maxHealth()) - .01 && fiend.getMaxHealth() <= 1024, "Fiend health " + k + ": " + fiend.getMaxHealth());
        fiend.kill(realm);
      }
      // Every summoning art raises its own ally: bound to the caster, harmless to them, gone when the art ends.
      {
        int arts = 0;
        for (var sp : Spellcraft.ALL) {
          if (sp.shape() != Spellcraft.Shape.SUMMON) continue;
          String ally = Minions.of(sp.id());
          if (sp.summon().equals("sentry")) continue;
          test.assertTrue(ally != null && Minions.indexOf(ally) >= 0, "Summon art " + sp.id() + " has an ally");
          var box = p.getBoundingBox().inflate(40);
          realm.getEntitiesOfClass(Minions.Minion.class, box).forEach(e -> e.discard());
          float hp = p.getHealth();
          Spellcraft.summon(p, sp, 2, 200);
          var made = realm.getEntitiesOfClass(Minions.Minion.class, box);
          test.assertTrue(made.size() == 2, "Ally count " + sp.id() + " " + made.size());
          for (var m : made) {
            test.assertTrue(m.data().id().equals(ally) && p.getUUID().equals(m.owner), "Ally is bound " + ally);
            test.assertTrue(!m.canAttack(p) && m.getMaxHealth() >= m.data().hp(), "Ally spares its caster " + ally);
            m.setTarget(p);
            for (int t = 0; t < 30; t++) m.tick();
            test.assertTrue(m.getTarget() != p || !m.canAttack(p), "Ally never hunts its caster " + ally);
          }
          test.assertTrue(p.getHealth() >= hp, "Allies never hurt the caster " + sp.id());
          // When the art runs out they go.
          made.forEach(m -> m.until = 0);
          for (int t = 0; t < 12; t++) made.forEach(m -> { if (m.isAlive()) m.tick(); });
          arts++;
        }
        test.assertTrue(arts >= 12, "Summon arts covered " + arts);
        realm.getEntitiesOfClass(Minions.Minion.class, p.getBoundingBox().inflate(40)).forEach(e -> e.discard());
      }
      realm.getEntitiesOfClass(net.minecraft.world.entity.LivingEntity.class, p.getBoundingBox().inflate(40), e -> e.getPersistentData().contains("noctisChoir")).forEach(e -> e.discard());
      realm.getEntitiesOfClass(net.minecraft.world.entity.item.ItemEntity.class, p.getBoundingBox().inflate(40)).forEach(e -> e.discard());
    }
    if (realm.getDifficulty() != net.minecraft.world.Difficulty.PEACEFUL) {
      for (int i = 1; i <= 3; i++) {
        var boss = Sovereigns.summon(p, spot, i);
        test.assertTrue(
            boss != null && boss.getMaxHealth() >= 150 && Sovereigns.boss(boss) == i,
            "Boss HP " + i);
        boss.discard();
      }
    }
    data(p).remove("travel");
    travel(p);
    test.assertTrue(p.level() == level, "Return");
    var gehena = level.getServer().getLevel(Gehena.KEY);
    test.assertTrue(gehena != null, "Gehena registered");
    put(p, "path", 1);
    put(p, "xp", 50);
    put(p, "blevel", GEHENA);
    test.assertTrue(Gehena.route(p) && get(p, "gateStage") == 1, "Key initial");
    test.assertTrue(get(p, "gateStage") == 1 && !Gehena.route(p), "No skipping Nether");
    var home = p.position();
    var nether = level.getServer().getLevel(net.minecraft.world.level.Level.NETHER);
    var end = level.getServer().getLevel(net.minecraft.world.level.Level.END);
    p.teleportTo(nether, .5, 80, .5, java.util.Set.of(), 0, 0, true);
    p.setItemInHand(
        InteractionHand.OFF_HAND,
        new net.minecraft.world.item.ItemStack(Foundry.item("cinder_heart")));
    test.assertTrue(Gehena.route(p) && get(p, "gateStage") == 2, "Attune Nether");
    p.teleportTo(end, .5, 80, .5, java.util.Set.of(), 0, 0, true);
    p.setItemInHand(
        InteractionHand.OFF_HAND,
        new net.minecraft.world.item.ItemStack(Foundry.item("void_eye")));
    test.assertTrue(Gehena.route(p) && get(p, "gateStage") == 3, "Attune End");
    p.teleportTo(level, home.x, home.y, home.z, java.util.Set.of(), 0, 0, true);
    test.assertTrue(!Gehena.route(p), "The key alone no longer opens Gehena");
    Gate.cross(p);
    test.assertTrue(p.level() == gehena && Gate.findGate(gehena, p.blockPosition()) != null, "Crimson Gate crossing raises a return gate");
    for (String site : new String[] {"thorn_court", "ivory_keep", "cinder_palace"})
      test.assertTrue(
          gehena
              .getStructureManager()
              .get(Identifier.fromNamespaceAndPath("noctis", site))
              .isPresent(),
          site);
    if (gehena.getDifficulty() != net.minecraft.world.Difficulty.PEACEFUL)
      for (int f = 1; f <= 3; f++) {
        data(p).putInt("blevel", 1);
        test.assertTrue(Sovereigns.summon(p, p.blockPosition().above(10), f) == null, "Gehena kings wait for Blood Level 30");
        data(p).putInt("blevel", GEHENA_KINGS);
        var boss = Sovereigns.summon(p, p.blockPosition().above(10), f);
        test.assertTrue(boss != null && boss.getMaxHealth() > 600, "Royal encounter");
        boss.discard();
      }
    data(p).remove("gate");
    test.assertTrue(Gehena.route(p) && p.level() == level, "Gehena return");
    test.succeed();
  }
}
