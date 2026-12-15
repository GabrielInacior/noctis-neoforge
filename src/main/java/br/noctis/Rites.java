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
  record Rite(String id, String name, int candles, String info, String... offerings) {}

  static final List<Rite> ALL =
      List.of(
          new Rite("renewal", "Rite of Purity", 2, "Lowers Exposure by 50.", "minecraft:emerald", "minecraft:emerald", "noctis:bloodrose_petal"),
          new Rite("recall", "Rite of Recall", 2, "Returns you to your bed or coffin.", "minecraft:ender_pearl", "noctis:ichor"),
          new Rite("inscription", "Rite of Inscription", 2, "Carves a random rune.", "noctis:blank_rune", "minecraft:lapis_lazuli", "noctis:ichor"),
          new Rite("vigor", "Rite of Vigor", 4, "Grants 4 bonus hearts for 10 minutes.", "minecraft:golden_apple", "noctis:ichor"),
          new Rite("shroud", "Rite of the Shroud", 4, "Sunlight cannot burn you for 5 minutes.", "noctis:sunstone", "minecraft:obsidian", "noctis:ichor"),
          new Rite("binding", "Rite of Binding", 4, "Vampire only. Binds the nearest villager as a Thrall.", "minecraft:lead", "minecraft:emerald", "noctis:blood_vial"),
          new Rite("red_moon", "Rite of the Red Moon", 6, "Overworld, at night. Raises the Blood Moon.", "noctis:bloodstone", "noctis:ichor", "minecraft:bone"),
          new Rite("trial_gorged", "Trial of Hunger", 4, "Calls the Gorged One, a vampire lost to thirst.", "noctis:blood_vial", "noctis:vampire_fang", "noctis:grave_dust"),
          new Rite("trial_fenrath", "Trial of the Wild", 4, "Calls Fenrath the Feral, a wolf with no pack.", "minecraft:bone", "noctis:beast_pelt", "noctis:beast_pelt"),
          new Rite("trial_kael", "Trial of Zeal", 4, "Calls Witchfinder Kael, a hunter who burns the innocent.", "minecraft:iron_sword", "noctis:zealot_sigil", "minecraft:paper"),
          new Rite("elder_1", "Challenge of Vesper", 6, "20 renown. Calls Countess Maren.", "noctis:bloodstone", "noctis:bloodstone", "minecraft:wither_rose", "noctis:ichor"),
          new Rite("elder_2", "Challenge of Frostfang", 6, "20 renown. Calls Hrodulf the Alpha.", "noctis:moonsteel", "noctis:moonsteel", "minecraft:wither_rose", "noctis:ichor"),
          new Rite("elder_3", "Challenge of the Dawn", 6, "20 renown. Calls Grandmaster Aldric.", "noctis:sunstone", "noctis:sunstone", "minecraft:wither_rose", "noctis:ichor"),
          new Rite("cinders", "Rite of Cinders", 4, "In the Nether. Calls Vharn, the Cinder Tyrant.", "minecraft:blaze_rod", "minecraft:blaze_rod", "minecraft:magma_cream", "noctis:ichor"),
          new Rite("void", "Rite of the Void", 4, "In the End. Calls Nyx, Shepherd of the Void.", "minecraft:ender_eye", "minecraft:chorus_fruit", "minecraft:chorus_fruit", "noctis:ichor"),
          new Rite("ascension", "Rite of Ascension", 8, "Gehena, 50 renown. Wakes the Hollow Seraph.", "noctis:eclipse_shard", "noctis:eclipse_shard", "noctis:gehenite_ingot", "noctis:ichor"));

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
      say(p, "§7Bind a pact before you call on the altar.");
      return;
    }
    var drops = level.getEntitiesOfClass(ItemEntity.class, new AABB(pos).inflate(.6, 1.2, .6));
    var offered = new ArrayList<String>();
    for (var d : drops) for (int i = 0; i < d.getItem().getCount(); i++) offered.add(id(d.getItem()));
    Collections.sort(offered);
    if (offered.isEmpty()) {
      say(p, "§7Drop the offerings on the altar, light candles within 3 blocks, then use the book.");
      return;
    }
    Rite rite = null;
    for (var r : ALL) {
      var need = new ArrayList<>(List.of(r.offerings));
      Collections.sort(need);
      if (need.equals(offered)) rite = r;
    }
    if (rite == null) {
      say(p, "§7The altar does not recognise this offering.");
      return;
    }
    int lit = candles(level, pos);
    if (lit < rite.candles) {
      say(p, "§7" + rite.name + " needs " + rite.candles + " lit candles. " + lit + " burn here.");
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
    say(p, "§d✦ " + rite.name);
    Deeds.award(p, "rite");
  }

  static boolean perform(ServerPlayer p, ServerLevel l, BlockPos pos, Rite rite) {
    switch (rite.id) {
      case "renewal" -> Veil.calm(p, 50);
      case "recall" -> {
        var spawn = p.getRespawnConfig();
        if (spawn == null) {
          say(p, "§7You have no bed or coffin to return to.");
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
          say(p, "§7Only a vampire can bind a mortal.");
          return false;
        }
        Villager best = null;
        for (var v : l.getEntitiesOfClass(Villager.class, new AABB(pos).inflate(6), v -> !Veil.isThrall(v)))
          if (best == null || v.distanceToSqr(pos.getCenter()) < best.distanceToSqr(pos.getCenter())) best = v;
        if (best == null) {
          say(p, "§7No unbound villager stands within 6 blocks of the altar.");
          return false;
        }
        Veil.bind(p, best);
      }
      case "red_moon" -> {
        if (l.dimension() != Level.OVERWORLD || l.isBrightOutside()) {
          say(p, "§7The moon answers only in the Overworld at night.");
          return false;
        }
        Veil.riseMoon(l);
      }
      case "trial_gorged", "trial_fenrath", "trial_kael" -> {
        if (!Dread.summon(p, pos, rite.id.equals("trial_gorged") ? 4 : rite.id.equals("trial_fenrath") ? 5 : 6))
          return false;
      }
      case "elder_1", "elder_2", "elder_3" -> {
        if (get(p, "xp") < 20) {
          say(p, "§7An elder ignores anyone below 20 renown.");
          return false;
        }
        if (!Dread.summon(p, pos, rite.id.charAt(6) - '0')) return false;
      }
      case "cinders", "void" -> {
        var need = rite.id.equals("cinders") ? Level.NETHER : Level.END;
        if (l.dimension() != need) {
          say(p, "§7This rite only answers in " + (rite.id.equals("cinders") ? "the Nether." : "the End."));
          return false;
        }
        if (!Dread.summon(p, pos, rite.id.equals("cinders") ? 7 : 8)) return false;
      }
      case "ascension" -> {
        if (l.dimension() != Gehena.KEY || get(p, "xp") < 50) {
          say(p, "§7The Seraph sleeps in Gehena and wakes only for 50 renown.");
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
