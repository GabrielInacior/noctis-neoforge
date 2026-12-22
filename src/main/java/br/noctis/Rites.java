package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.AbstractCandleBlock;
import net.minecraft.world.level.block.CandleBlock;
import net.minecraft.world.phys.AABB;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * Rituals. Drop the offerings on a Pact Altar, ring it with lit candles and use a Grimoire or
 * Codex on the altar. The offerings on the altar must match one rite exactly.
 */
final class Rites {
  record Rite(String id, String name, int candles, String info, String... offerings) {
    net.minecraft.network.chat.MutableComponent title() {
      return T.tr(name);
    }

    net.minecraft.network.chat.MutableComponent desc() {
      return T.tr(info);
    }
  }

  static final List<Rite> ALL =
      List.of(
          new Rite("renewal", T.n("Rite of Purity"), 2, T.n("Lowers Exposure by 50."), "minecraft:emerald", "minecraft:emerald", "noctis:bloodrose_petal"),
          new Rite("recall", T.n("Rite of Recall"), 2, T.n("Returns you to your bed or coffin."), "minecraft:ender_pearl", "noctis:ichor"),
          new Rite("inscription", T.n("Rite of Inscription"), 2, T.n("Carves a random rune."), "noctis:blank_rune", "minecraft:lapis_lazuli", "noctis:ichor"),
          new Rite("vigor", T.n("Rite of Vigor"), 4, T.n("Grants 4 bonus hearts for 10 minutes."), "minecraft:golden_apple", "noctis:ichor"),
          new Rite("shroud", T.n("Rite of the Shroud"), 4, T.n("Sunlight cannot burn you for 5 minutes."), "noctis:sunstone", "minecraft:obsidian", "noctis:ichor"),
          new Rite("binding", T.n("Rite of Binding"), 4, T.n("Vampire only. Binds the nearest villager as a Thrall."), "minecraft:lead", "minecraft:emerald", "noctis:blood_vial"),
          new Rite("red_moon", T.n("Rite of the Red Moon"), 6, T.n("Overworld, at night. Raises the Blood Moon."), "noctis:bloodstone", "noctis:ichor", "minecraft:bone"),
          new Rite("trial_writ", T.n("Rite of the Writ"), 4, T.n("Spends a Trial Writ. Calls the Trial of your pact with no other offering."), "noctis:trial_writ"),
          new Rite("trial_gorged", T.n("Trial of Hunger"), 4, T.n("Calls the Gorged One, a vampire lost to thirst."), "noctis:blood_vial", "noctis:vampire_fang", "noctis:grave_dust"),
          new Rite("trial_fenrath", T.n("Trial of the Wild"), 4, T.n("Calls Fenrath the Feral, a wolf with no pack."), "minecraft:bone", "noctis:beast_pelt", "noctis:beast_pelt"),
          new Rite("trial_kael", T.n("Trial of Zeal"), 4, T.n("Calls Witchfinder Kael, a hunter who burns the innocent."), "minecraft:iron_sword", "noctis:zealot_sigil", "minecraft:paper"),
          new Rite("elder_1", T.n("Challenge of Vesper"), 6, T.n("Blood Level 18. Calls Countess Maren."), "noctis:bloodstone", "noctis:bloodstone", "noctis:bloodrose_petal", "noctis:ichor"),
          new Rite("elder_2", T.n("Challenge of Frostfang"), 6, T.n("Blood Level 18. Calls Hrodulf the Alpha."), "noctis:moonsteel", "noctis:moonsteel", "noctis:bloodrose_petal", "noctis:ichor"),
          new Rite("elder_3", T.n("Challenge of the Dawn"), 6, T.n("Blood Level 18. Calls Grandmaster Aldric."), "noctis:sunstone", "noctis:sunstone", "noctis:bloodrose_petal", "noctis:ichor"),
          new Rite("cinders", T.n("Rite of Cinders"), 4, T.n("In the Nether. Calls Vharn, the Cinder Tyrant."), "minecraft:blaze_rod", "minecraft:blaze_rod", "minecraft:magma_cream", "noctis:ichor"),
          new Rite("void", T.n("Rite of the Void"), 4, T.n("In the End. Calls Nyx, Shepherd of the Void."), "minecraft:ender_eye", "minecraft:chorus_fruit", "minecraft:chorus_fruit", "noctis:ichor"),
          new Rite("ascension", T.n("Rite of Ascension"), 8, T.n("Gehena, Blood Level 90. Wakes the Hollow Seraph. Needs a Spirit Pearl of the Limiar."), "noctis:eclipse_shard", "noctis:eclipse_shard", "noctis:gehenite_ingot", "noctis:spirit_pearl", "noctis:ichor"));

  static void init() {
    NeoForge.EVENT_BUS.addListener(EventPriority.HIGH, Rites::use);
  }

  static String id(ItemStack stack) {
    return stack.getItem().builtInRegistryHolder().key().identifier().toString();
  }

  static boolean book(ItemStack stack) {
    String id = id(stack);
    return id.equals("noctis:grimorio") || id.startsWith("noctis:codex_");
  }

  static int candles(Level l, BlockPos pos) {
    int n = 0;
    for (int y = -1; y <= 1; y++)
      for (int x = -3; x <= 3; x++)
        for (int z = -3; z <= 3; z++) {
          var s = l.getBlockState(pos.offset(x, y, z));
          if (s.getBlock() instanceof AbstractCandleBlock && s.getValue(AbstractCandleBlock.LIT))
            n += s.getBlock() instanceof CandleBlock ? s.getValue(CandleBlock.CANDLES) : 1;
        }
    return n;
  }

  static void use(PlayerInteractEvent.RightClickBlock e) {
    var l = e.getLevel();
    var pos = e.getPos();
    if (!book(e.getItemStack())
        || e.getHand() != InteractionHand.MAIN_HAND
        || l.getBlockState(pos).getBlock().asItem() != Foundry.item("pact_altar")) return;
    e.setCanceled(true);
    e.setCancellationResult(InteractionResult.SUCCESS);
    if (!(e.getEntity() instanceof ServerPlayer p) || !(l instanceof ServerLevel level)) return;
    if (get(p, "path") == 0) {
      say(p, T.tr("§7Bind a pact before you call on the altar."));
      return;
    }
    var drops = level.getEntitiesOfClass(ItemEntity.class, new AABB(pos).inflate(.6, 1.2, .6));
    var offered = new ArrayList<String>();
    for (var d : drops) for (int i = 0; i < d.getItem().getCount(); i++) offered.add(id(d.getItem()));
    Collections.sort(offered);
    if (offered.isEmpty()) {
      say(p, T.tr("§7Drop the offerings on the altar, light candles within 3 blocks, then use the book."));
      return;
    }
    Rite rite = null;
    for (var r : ALL) {
      var need = new ArrayList<>(List.of(r.offerings));
      Collections.sort(need);
      if (need.equals(offered)) rite = r;
    }
    if (rite == null) {
      var old = new ArrayList<>(List.of("noctis:eclipse_shard", "noctis:eclipse_shard", "noctis:gehenite_ingot", "noctis:ichor"));
      Collections.sort(old);
      say(p, old.equals(offered) ? T.tr("§7The Seraph also asks for a Spirit Pearl from the Limiar.") : T.tr("§7The altar does not recognise this offering."));
      return;
    }
    int lit = candles(level, pos);
    if (lit < rite.candles) {
      say(p, T.tr("§7%s needs %s lit candles. %s burn here.", rite.title(), rite.candles, lit));
      return;
    }
    if (!perform(p, level, pos, rite)) return;
    for (var d : drops) d.discard();
    level.playSound(null, pos, Sounds.get("rite.complete"), SoundSource.BLOCKS, 1.5f, 1);
    for (int i = 0; i < 48; i++) {
      double a = i * Math.PI / 24;
      level.sendParticles(
          new DustParticleOptions(Bloodline.HUE[get(p, "path")], 1.3f),
          pos.getX() + .5 + Math.cos(a) * 3, pos.getY() + .2, pos.getZ() + .5 + Math.sin(a) * 3, 1, 0, .2, 0, 0);
    }
    level.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, pos.getX() + .5, pos.getY() + 1.2, pos.getZ() + .5, 40, .3, .8, .3, .03);
    say(p, T.tr("§d✦ %s", rite.title()));
    Deeds.award(p, "rite");
  }

  static boolean perform(ServerPlayer p, ServerLevel l, BlockPos pos, Rite rite) {
    switch (rite.id) {
      case "renewal" -> Veil.calm(p, 50);
      case "recall" -> {
        var spawn = p.getRespawnConfig();
        if (spawn == null) {
          say(p, T.tr("§7You have no bed or coffin to return to."));
          return false;
        }
        var data = spawn.respawnData();
        var dest = l.getServer().getLevel(data.dimension());
        if (dest == null) return false;
        var at = data.pos();
        p.teleportTo(dest, at.getX() + .5, at.getY() + 1, at.getZ() + .5, Set.of(), p.getYRot(), p.getXRot(), true);
      }
      case "inscription" -> Foundry.reward(p, Foundry.item("rune_" + Runes.IDS[p.getRandom().nextInt(12)]));
      case "vigor" -> {
        buff(p, MobEffects.HEALTH_BOOST, 12000, 1);
        p.heal(8);
      }
      case "shroud" -> data(p).putLong("shroud", now(p) + 6000);
      case "binding" -> {
        if (get(p, "path") != 1) {
          say(p, T.tr("§7Only a vampire can bind a mortal."));
          return false;
        }
        Villager best = null;
        for (var v : l.getEntitiesOfClass(Villager.class, new AABB(pos).inflate(6), v -> !Veil.isThrall(v)))
          if (best == null || v.distanceToSqr(pos.getCenter()) < best.distanceToSqr(pos.getCenter())) best = v;
        if (best == null) {
          say(p, T.tr("§7No unbound villager stands within 6 blocks of the altar."));
          return false;
        }
        Veil.bind(p, best);
      }
      case "red_moon" -> {
        if (l.dimension() != Level.OVERWORLD || l.isBrightOutside()) {
          say(p, T.tr("§7The moon answers only in the Overworld at night."));
          return false;
        }
        if (Veil.bloodMoon(l)) {
          say(p, T.tr("§7The Blood Moon already hangs over the land."));
          return false;
        }
        Veil.riseMoon(l);
      }
      case "trial_gorged", "trial_fenrath", "trial_kael" -> {
        if (Noctis.rank(p) < Noctis.TRIALS) {
          say(p, T.tr("§7The Trials ignore anyone below Blood Level %s.", Noctis.TRIALS));
          return false;
        }
        if (!Dread.summon(p, pos, rite.id.equals("trial_gorged") ? 4 : rite.id.equals("trial_fenrath") ? 5 : 6))
          return false;
      }
      case "trial_writ" -> {
        if (Noctis.rank(p) < Noctis.TRIALS) {
          say(p, T.tr("§7The Trials ignore anyone below Blood Level %s.", Noctis.TRIALS));
          return false;
        }
        if (!Dread.summon(p, pos, 3 + get(p, "path"))) return false;
      }
      case "elder_1", "elder_2", "elder_3" -> {
        int elder = rite.id.charAt(6) - '0';
        if (Bloodline.line(p) == Elders.lineOfKind(elder)) {
          say(p, T.tr("§7You are sworn to this Elder. The altar will not be turned against the one whose heir you are."));
          return false;
        }
        if (Noctis.rank(p) < Noctis.ELDERS) {
          say(p, T.tr("§7An elder ignores anyone below Blood Level %s.", Noctis.ELDERS));
          return false;
        }
        if (!Dread.summon(p, pos, elder)) return false;
      }
      case "cinders", "void" -> {
        var need = rite.id.equals("cinders") ? Level.NETHER : Level.END;
        if (l.dimension() != need) {
          say(p, rite.id.equals("cinders") ? T.tr("§7This rite only answers in the Nether.") : T.tr("§7This rite only answers in the End."));
          return false;
        }
        int need2 = rite.id.equals("cinders") ? Noctis.VHARN : Noctis.NYX;
        if (Noctis.rank(p) < need2) {
          say(p, T.tr("§7This rite ignores anyone below Blood Level %s.", need2));
          return false;
        }
        if (!Dread.summon(p, pos, rite.id.equals("cinders") ? 7 : 8)) return false;
      }
      case "ascension" -> {
        if (l.dimension() != Gehena.KEY || Noctis.rank(p) < Noctis.SERAPH) {
          say(p, T.tr("§7The Seraph sleeps in Gehena and wakes only for Blood Level %s.", Noctis.SERAPH));
          return false;
        }
        if (!Dread.summon(p, pos)) return false;
      }
      default -> {}
    }
    return true;
  }

  static Item item(String id) {
    return id.startsWith("noctis:") ? Foundry.item(id.substring(7)) : Items.AIR;
  }
}
