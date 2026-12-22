package br.noctis;

import static br.noctis.Foundry.*;
import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.*;
import net.minecraft.server.level.*;
import net.minecraft.world.*;
import net.minecraft.world.effect.*;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;

final class Gehena {
  static final ResourceKey<Level> KEY =
      ResourceKey.create(Registries.DIMENSION, Identifier.fromNamespaceAndPath("noctis", "gehena"));
  static final String[] ORES = {"royal_garnet", "veil_silver", "cinder_opal"};
  static final String[] HOUSES = {
    T.n("Court of Thorns"), T.n("Pale Dynasty"), T.n("Cinder Pact"), T.n("Ashen Pack"), T.n("Penitent Order")
  };
  /** Body of each house: 1 vampire, 2 werewolf, 3 hunter. Decides rig, AI and silver. */
  static final int[] HOUSE_CLAN = {1, 1, 1, 2, 3};
  static final String[] HOUSE_COLOR = {"§5", "§9", "§6", "§7", "§e"};
  /**
   * Gehena biomes and the house that rules each one. Only the three vampire houses rule land here (docs/REALMS.md): the Ashen Pack is the werewolves' and keeps
   * its homes in the Limiar, the Penitent Order is the hunters' and keeps its home in the Overworld; both appear in Gehena only as war hosts (raids, quests).
   */
  static final Map<String, Integer> BIOMES =
      Map.ofEntries(
          Map.entry("thornlands", 0),
          Map.entry("weeping_grove", 0),
          Map.entry("sanguine_sea", 0),
          Map.entry("vein_caverns", 0),
          Map.entry("flesh_maw", 0),
          Map.entry("charnel_fields", 1),
          Map.entry("ivory_wastes", 1),
          Map.entry("hollow_deeps", 1),
          Map.entry("mirror_lakes", 1),
          Map.entry("ember_fen", 2),
          Map.entry("obsidian_spires", 2),
          Map.entry("glacier_of_sorrow", 1),
          Map.entry("frozen_catacombs", 1),
          Map.entry("salt_of_ashes", 2),
          Map.entry("penitent_dunes", 2));
  static final String[] KINGS = {"Ilyra the First", "Vael of the Hollow", "Sareth the Unburnt"}; // nameplates: Appearance matches them
  static final String[] DROPS = {"thorn_diadem", "hollow_eye", "ashen_halo"};
  static final String[] CHARMS = {
    "rose_oath",
    "veil_charm",
    "ember_pact",
    "thorn_diadem",
    "hollow_eye",
    "ashen_halo",
    "eternal_crown"
  };

  static void init() {
    net.neoforged.neoforge.common.NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Gehena.natives", Gehena::natives));
    Purity.init();
    for (String id : ORES) {
      var ore =
          BLOCKS.registerSimpleBlock(
              id + "_ore", p -> p.strength(4, 7).requiresCorrectToolForDrops().lightLevel(s -> 7));
      items.put(id + "_ore", ITEMS.registerSimpleBlockItem(id + "_ore", ore));
      items.put(id, ITEMS.registerSimpleItem(id, p -> p));
    }
    items.put("pilgrim_key", ITEMS.registerItem("pilgrim_key", p -> new Key(p.stacksTo(1))));
    for (int i = 0; i < CHARMS.length; i++) {
      int index = i;
      items.put(CHARMS[i], ITEMS.registerItem(CHARMS[i], p -> new Charm(p.stacksTo(1), index)));
    }
  }

  static int house(ServerLevel l, BlockPos pos) {
    String biome = l.getBiome(pos).unwrapKey().map(k -> k.identifier().getPath()).orElse("");
    return BIOMES.getOrDefault(biome, 0);
  }

  /** Ruling gem of a house. Ashen Pack and Penitent Order trade in their neighbours' gems. */
  static int gem(int house) {
    return house < 3 ? house : house == 3 ? 1 : 2;
  }

  /**
   * Native patrols. Every 30 seconds a player in Gehena may meet a patrol of the house that rules
   * the biome. The Court of Thorns and the Pale Dynasty spare vampires in good standing.
   */
  static void natives(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || p.tickCount % 600 != 23) return;
    var l = p.level();
    if (l.dimension() != KEY
        || p.isSpectator()
        || l.getDifficulty() == net.minecraft.world.Difficulty.PEACEFUL) return;
    int nearby =
        l.getEntitiesOfClass(
                net.minecraft.world.entity.raid.Raider.class,
                p.getBoundingBox().inflate(48),
                r -> r.getPersistentData().contains("noctisHouse"))
            .size();
    if (nearby >= 6 || p.getRandom().nextInt(3) != 0) return;
    var pos = Veil.near(l, p, 22, 12);
    if (pos == null || !l.isEmptyBlock(pos) || !l.getFluidState(pos.below()).isEmpty()) return;
    int house = house(l, pos), size = 2 + p.getRandom().nextInt(2);
    for (int i = 0; i < size; i++) {
      var m = Clans.spawn(l, pos.offset(i * 2 - 2, 0, i % 2), HOUSE_CLAN[house], i % 3);
      if (m == null) continue;
      m.getPersistentData().putInt("noctisHouse", house + 1);
      m.setCustomName(
          net.minecraft.network.chat.Component.literal(
              HOUSE_COLOR[house]
                  + HOUSES[house]
                  + " • "
                  + new String[] {"Vanguard", "Ember Shot", "Hexweaver"}[i % 3]));
      m.setPersistenceRequired();
    }
  }

  static class Key extends Item {
    Key(Properties p) {
      super(p);
    }

    @Override
    public InteractionResult useOn(net.minecraft.world.item.context.UseOnContext ctx) {
      var r = Gate.key(ctx);
      return r == InteractionResult.PASS ? super.useOn(ctx) : r;
    }

    public InteractionResult use(Level l, Player player, InteractionHand hand) {
      if (player instanceof ServerPlayer p) route(p);
      return InteractionResult.SUCCESS;
    }
  }

  /** The first step out of the Crimson Gate is a scene, and a different one for each pact: a homecoming, an expedition, a crusade. */
  static void arrival(ServerPlayer p) {
    String id = switch (get(p, "path")) {
      case 1 -> "gehena_homecoming";
      case 2 -> "gehena_expedition";
      default -> "gehena_crusade";
    };
    if (Quests.flag(p, id)) return;
    SceneTalk.open(p, DialogueScripts.get(id), null, T.tr("Gehena"), -1, (player, node) -> {});
  }

  static boolean route(ServerPlayer p) {
    var l = p.level();
    var dim = l.dimension();
    if (active(p, "gate")) return false;
    if (dim != KEY) {
      if (get(p, "path") == 0) {
        say(p, T.tr("§7Bind a pact first."));
        return false;
      }
      int chapter = get(p, "gateStage");
      if (chapter == 0) {
        if (dim != Level.OVERWORLD || Noctis.rank(p) < Noctis.FIRST_STEPS) {
          say(p, T.tr("§7Use the key in the Overworld at Blood Level %s.", Noctis.FIRST_STEPS));
          return false;
        }
        put(p, "gateStage", 1);
        say(p, T.tr("§6I • In the Nether, slay Vharn and use the key with his Cinder Heart in your offhand."));
        if (get(p, "wins") == 0) say(p, T.tr("§7The heart alone will not wake it: first fell a Sovereign of the Limiar."));
        return true;
      }
      if (chapter == 1 || chapter == 2) {
        boolean nether = chapter == 1;
        if (dim != (nether ? Level.NETHER : Level.END)
            || !p.getOffhandItem().is(item(nether ? "cinder_heart" : "void_eye"))) {
          say(
              p,
              nether
                  ? T.tr("§7Nether • Carry Vharn's Cinder Heart in your offhand. The Rite of Cinders calls him.")
                  : T.tr("§7The End • Carry Nyx's Void Eye in your offhand. The Rite of the Void calls her."));
          return false;
        }
        if (chapter == 1 && get(p, "wins") == 0) {
          say(p, T.tr("§7The key stays cold over the heart. No Sovereign of the Limiar has fallen to you: cross the Mirror, call one at the dais, and come back."));
          return false;
        }
        consume(p, p.getOffhandItem());
        put(p, "gateStage", chapter + 1);
        say(
            p,
            nether
                ? T.tr("§6II • In the End, slay Nyx and use the key with her Void Eye in your offhand.")
                : T.tr("§6III • The key is whole. At Blood Level %s, open a Crimson Gate of Profane Obsidian in the Overworld.", Noctis.GEHENA));
        return true;
      }
      if (dim != Level.OVERWORLD || Noctis.rank(p) < Noctis.GEHENA) {
        say(p, T.tr("§7Return to the Overworld at Blood Level %s.", Noctis.GEHENA));
        return false;
      }
      say(p, T.tr("§4The key is attuned. Build a frame of Profane Obsidian and use the key on it to open the Crimson Gate."));
      return false;
    }
    boolean home = dim == KEY;
    var dest = l.getServer().getLevel(home ? Level.OVERWORLD : KEY);
    if (dest == null) return false;
    for (int i = 0; i < 64; i++) {
      int x = get(p, "gateX") + (i % 8) * 3, z = get(p, "gateZ") + (i / 8) * 3;
      dest.getChunk(x >> 4, z >> 4);
      var b = dest.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING, new BlockPos(x, 0, z));
      var floor = dest.getBlockState(b.below());
      if (!dest.getWorldBorder().isWithinBounds(b)
          || !dest.isEmptyBlock(b)
          || !dest.isEmptyBlock(b.above())
          || !dest.isEmptyBlock(b.above(2))) continue;
      if (!floor.isSolidRender() && !floor.getFluidState().is(net.minecraft.tags.FluidTags.WATER))
        continue;
      if (!p.teleportTo(dest, x + .5, b.getY(), z + .5, Set.of(), p.getYRot(), p.getXRot(), true))
        continue;
      data(p).putLong("gate", now(p) + 100);
      buff(p, MobEffects.WATER_BREATHING, 600, 0);
      buff(p, MobEffects.SLOW_FALLING, 200, 0);
      if (!home) {
        say(p, T.tr("§5GEHENA   §f%s", T.tr(HOUSES[house(dest, b)])));
        say(
            p,
            get(p, "path") == 3
                ? T.tr("§6Incursion • Defeat native guards to earn Ichor.")
                : T.tr("§7Seek the dynasties. Challenge their rulers with a local gem."));
        arrival(p);
      }
      return true;
    }
    say(p, T.tr("§7No safe landing. Try another location."));
    return false;
  }

  static class Charm extends Item {
    final int kind;

    Charm(Properties p, int k) {
      super(p);
      kind = k;
    }

    public InteractionResult use(Level level, Player user, InteractionHand hand) {
      if (user instanceof ServerPlayer p) {
        if (active(p, "charm") || get(p, "path") == 0 || get(p, "power") < 10) {
          say(p, T.tr("§7Requires a pact, 10 energy and 20s between relics."));
          return InteractionResult.FAIL;
        }
        gain(p, -10);
        data(p).putLong("charm", now(p) + 400);
        switch (kind) {
          case 0 -> p.heal(6);
          case 1 -> buff(p, MobEffects.NIGHT_VISION, 600, 0);
          case 2 -> buff(p, MobEffects.FIRE_RESISTANCE, 400, 0);
          case 3 -> {
            buff(p, MobEffects.REGENERATION, 160, 1);
            buff(p, MobEffects.ABSORPTION, 160, 0);
          }
          case 4 -> {
            for (var m :
                p.level().getEntitiesOfClass(Monster.class, p.getBoundingBox().inflate(24)))
              buff(m, MobEffects.GLOWING, 240, 0);
            buff(p, MobEffects.SPEED, 240, 1);
          }
          case 5 -> {
            buff(p, MobEffects.FIRE_RESISTANCE, 400, 0);
            buff(p, MobEffects.STRENGTH, 160, 1);
          }
          case 6 -> {
            buff(p, MobEffects.RESISTANCE, 240, 1);
            buff(p, MobEffects.REGENERATION, 200, 1);
            buff(p, MobEffects.STRENGTH, 240, 0);
          }
        }
        Ledger.fx(p, kind % 5);
      }
      return InteractionResult.SUCCESS;
    }
  }
}
