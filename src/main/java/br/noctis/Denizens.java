package br.noctis;

import static br.noctis.Noctis.*;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.RandomSource;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.npc.villager.AbstractVillager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The people of each faction: merchants, smiths, alchemists, scholars and the nobles who give
 * contracts. Every denizen has a faction, a role and a rank. What they sell depends on your
 * standing with their clan; nobles hand out quests whose rewards raise that standing.
 * Structures place them with armour-stand markers tagged {@code noctis_npc_<faction>_<role>}.
 */
final class Denizens {
  /** Factions: three overworld clans and the five houses of Gehena. clan = whose standing counts. */
  record Faction(String id, String name, int clan, String color, String gem, String home) {
    /** Whether this faction's people live in a realm ("overworld", "limiar" or "gehena"): its missions and enemies are offered there. */
    boolean livesIn(String realm) {
      return (" " + home + " ").contains(" " + realm + " ");
    }

    /** The faction's name in its own colour. */
    Component title() {
      return T.col(color, T.tr(name));
    }
  }

  /** The realm a level belongs to: the Limiar and Gehena have their own people, missions and quarry, everything else is the Overworld. */
  static String realm(net.minecraft.world.level.Level level) {
    var d = level.dimension();
    return d == Noctis.REALM ? "limiar" : d == Gehena.KEY ? "gehena" : "overworld";
  }

  static final Faction[] FACTIONS = {
    new Faction("vesper", T.n("House Vesper"), 1, "§c", "bloodstone", "overworld"),
    new Faction("frostfang", T.n("Frostfang"), 2, "§b", "moonsteel", "overworld limiar"),
    new Faction("dawn", T.n("Dawn Order"), 3, "§6", "sunstone", "overworld gehena"),
    new Faction("thorns", T.n("Court of Thorns"), 1, "§5", "royal_garnet", "gehena"),
    new Faction("pale", T.n("Pale Dynasty"), 1, "§9", "veil_silver", "gehena"),
    new Faction("cinder", T.n("Cinder Pact"), 1, "§6", "cinder_opal", "gehena"),
    new Faction("ashen", T.n("Ashen Pack"), 2, "§7", "veil_silver", "limiar"),
    new Faction("penitent", T.n("Penitent Order"), 3, "§e", "cinder_opal", "overworld"),
    new Faction("bjorn", T.n("Bjornheim Hold"), 2, "§9", "moonsteel", "overworld"),
  };
  /** Factions with their own titles and ranks instead of their pact's. Data only: id -> {merchant, smith, alchemist, scholar, noble}. */
  static final java.util.Map<String, String[]> OWN_TITLES = java.util.Map.of(
      "bjorn", new String[] {T.n("Trader"), T.n("Axewright"), T.n("Mead-brewer"), T.n("Skald"), T.n("Jarl")});
  static final java.util.Map<String, String[]> OWN_RANKS = java.util.Map.of(
      "bjorn", new String[] {T.n("Thrall"), T.n("Karl"), T.n("Housecarl"), T.n("Jarl"), T.n("High Jarl")});
  static String roleTitle(Faction f, int role) {
    return OWN_TITLES.getOrDefault(f.id, ROLE_TITLE[f.clan - 1])[role];
  }
  static String rankTitle(Faction f, int rank) {
    return OWN_RANKS.getOrDefault(f.id, RANK[f.clan - 1])[rank - 1];
  }
  static final String[] ROLES = {"merchant", "smith", "alchemist", "scholar", "noble"};
  static final String[][] ROLE_TITLE = {
    {T.n("Blood Merchant"), T.n("Bladewright"), T.n("Hemomancer"), T.n("Archivist"), T.n("Noble")},
    {T.n("Trader"), T.n("Bonesmith"), T.n("Herbalist"), T.n("Seer"), T.n("Packlord")},
    {T.n("Quartermaster"), T.n("Armorer"), T.n("Apothecary"), T.n("Chronicler"), T.n("Captain")},
  };
  static final String[][] RANK = {
    {T.n("Thrall"), T.n("Sworn"), T.n("Courtier"), T.n("Lord"), T.n("Elder")},
    {T.n("Pup"), T.n("Hunter"), T.n("Fang"), T.n("Alpha"), T.n("Elder")},
    {T.n("Novice"), T.n("Warden"), T.n("Knight"), T.n("Commander"), T.n("Grandmaster")},
  };

  static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, "noctis");
  static final DeferredHolder<EntityType<?>, EntityType<Denizen>> DENIZEN =
      TYPES.register("denizen", () -> EntityType.Builder.of(Denizen::new, MobCategory.CREATURE).sized(.6f, 1.95f).eyeHeight(1.62f).clientTrackingRange(10)
          .build(ResourceKey.create(Registries.ENTITY_TYPE, Identifier.fromNamespaceAndPath("noctis", "denizen"))));

  static void init(IEventBus bus) {
    TYPES.register(bus);
    bus.addListener((EntityAttributeCreationEvent e) -> e.put(DENIZEN.get(), net.minecraft.world.entity.Mob.createMobAttributes()
        .add(Attributes.MAX_HEALTH, 30).add(Attributes.MOVEMENT_SPEED, .45).add(Attributes.FOLLOW_RANGE, 32).build()));
    NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Post.class, Perf.w("Denizens.markers", Denizens::markers));
    NeoForge.EVENT_BUS.addListener(Denizens::progress);
  }

  static int body(int faction) {
    return FACTIONS[faction].clan;
  }

  // ------------------------------------------------------------------ spawning

  static Denizen spawn(ServerLevel l, BlockPos pos, int faction, int role, int rank) {
    var d = DENIZEN.get().create(l, EntitySpawnReason.STRUCTURE);
    if (d == null) return null;
    d.snapTo(pos.getX() + .5, pos.getY(), pos.getZ() + .5, l.getRandom().nextFloat() * 360, 0);
    d.setup(faction, role, rank);
    l.addFreshEntity(d);
    return d;
  }

  /** Structure markers: `noctis_npc` plus `noctis_npc_<faction>_<role>[_<rank>]` spawn once. */
  static void markers(EntityTickEvent.Post e) {
    if (!(e.getEntity() instanceof ArmorStand a) || a.tickCount % 20 != 1 || !a.entityTags().contains("noctis_npc") || !(a.level() instanceof ServerLevel l)) return;
    for (String tag : a.entityTags()) {
      if (!tag.startsWith("noctis_npc_")) continue;
      String[] k = tag.substring(11).split("_");
      int faction = -1, role = 0, rank = 1;
      for (int i = 0; i < FACTIONS.length; i++) if (FACTIONS[i].id.equals(k[0])) faction = i;
      if (k.length > 1) role = Math.max(0, Arrays.asList(ROLES).indexOf(k[1]));
      if (k.length > 2) rank = Math.clamp(Integer.parseInt(k[2]), 1, 5);
      else rank = role == 4 ? 4 : 1 + l.getRandom().nextInt(3);
      if (faction >= 0) spawn(l, a.blockPosition(), faction, role, rank);
    }
    a.discard();
  }

  // ------------------------------------------------------------------ trades

  static Item it(String id) {
    return id.contains(":") ? net.minecraft.core.registries.BuiltInRegistries.ITEM.getValue(Identifier.parse(id)) : Foundry.item(id);
  }

  record Trade(int tier, String buy, int buyCount, String buy2, int buy2Count, String sell, int sellCount, int uses) {}

  static List<Trade> trades(int faction, int role) {
    var f = FACTIONS[faction];
    int c = f.clan;
    String gem = f.gem, mineral = Foundry.METALS[c - 1];
    String set = Foundry.SETS[(c - 1) * 4];
    var t = new ArrayList<Trade>();
    switch (role) {
      case 0 -> { // merchant: staples and local goods
        t.add(new Trade(1, "minecraft:emerald", 1, null, 0, "blood_vial", 2, 12));
        t.add(new Trade(1, mineral, 4, null, 0, "minecraft:emerald", 1, 16));
        t.add(new Trade(1, "minecraft:emerald", 2, null, 0, c == 1 ? "nightshade_seeds" : c == 2 ? "wolfsbane_seeds" : "garlic", 3, 12));
        t.add(new Trade(2, "minecraft:emerald", 3, null, 0, "ichor", 2, 8));
        t.add(new Trade(2, "minecraft:emerald", 6, null, 0, gem, 2, 8));
        t.add(new Trade(3, "minecraft:emerald", 12, null, 0, "gehenite_ingot", 1, 4));
        t.add(new Trade(4, "minecraft:emerald", 24, "eclipse_shard", 1, "primordial_core", 1, 2));
      }
      case 1 -> { // smith: gear of the faction
        t.add(new Trade(1, "minecraft:emerald", 4, mineral, 2, "initiate_" + set + "_blade", 1, 3));
        t.add(new Trade(1, "minecraft:emerald", 3, null, 0, c == 3 ? "silver_shot" : "blank_rune", c == 3 ? 16 : 2, 12));
        t.add(new Trade(2, "minecraft:emerald", 10, mineral, 4, set + "_chestplate", 1, 2));
        t.add(new Trade(2, "minecraft:emerald", 8, null, 0, c == 1 ? "sanguine_scythe" : c == 2 ? "bone_recurve" : "pepperbox_revolver", 1, 2));
        t.add(new Trade(3, "minecraft:emerald", 20, "gehenite_ingot", 2, c == 1 ? "gehenite_reaper" : c == 2 ? "gehenite_warbow" : "ember_pistol", 1, 1));
        t.add(new Trade(4, "minecraft:emerald", 32, "primordial_core", 1, c == 1 ? "last_night" : c == 2 ? "starfall_bow" : "eclipse_handcannon", 1, 1));
      }
      case 2 -> { // alchemist: their tradition's products
        String[] mine = c == 1 ? new String[] {"vintage_noble", "vintage_eclipse", "vintage_mist", "sigil_mist"}
            : c == 2 ? new String[] {"beast_draught", "moon_draught", "barkskin_salve", "rootstone"}
            : new String[] {"mender_decoction", "vampire_oil", "beast_oil", "silver_dust_bomb"};
        t.add(new Trade(1, "minecraft:emerald", 2, null, 0, "moonpetal_seeds", 2, 12));
        t.add(new Trade(1, "minecraft:emerald", 3, null, 0, "mandrake_seeds", 2, 12));
        for (int i = 0; i < mine.length; i++) t.add(new Trade(1 + i, "minecraft:emerald", 4 + 3 * i, null, 0, mine[i], 1, 6));
      }
      case 3 -> { // scholar: runes, oaths and the guide
        t.add(new Trade(1, "minecraft:emerald", 1, "minecraft:book", 1, Codex.BOOKS[c], 1, 4));
        t.add(new Trade(1, "minecraft:emerald", 4, null, 0, "blank_rune", 2, 12));
        for (int ln : Bloodline.linesOf(c)) t.add(new Trade(2, "minecraft:emerald", 6, null, 0, "oath_" + Bloodline.LINES[ln].id(), 1, 1));
        String[] runes = {"vitae", "fang", "aegis", "gale", "leech", "ember", "rime", "thorn", "umbra", "haste", "ward", "fortune"};
        for (int i = 0; i < runes.length; i += 3) t.add(new Trade(2 + i / 4, "minecraft:emerald", 8 + i, "blank_rune", 1, "rune_" + runes[i], 1, 3));
        t.add(new Trade(4, "minecraft:emerald", 20, "ichor", 4, "rune_" + new String[] {"", "sanguis", "lupus", "sol"}[c], 1, 2));
      }
      default -> { // noble: rare goods at high standing
        t.add(new Trade(2, "minecraft:emerald", 16, null, 0, new String[] {"", "vesper_heart", "fang_crown", "dawn_sigil"}[c], 1, 1));
        t.add(new Trade(3, "minecraft:emerald", 24, null, 0, "elder_heart", 1, 1));
        t.add(new Trade(4, "minecraft:emerald", 40, "eclipse_shard", 2, "eternal_" + set + "_blade", 1, 1));
      }
    }
    t.addAll(EXTRA.getOrDefault(f.id + "/" + role, List.of()));
    return t;
  }

  /** Wares only one faction sells, keyed "faction/role". Data only: add a line to give another faction local goods. */
  static final Map<String, List<Trade>> EXTRA = Map.of(
      "bjorn/0", List.of(
          new Trade(1, "minecraft:emerald", 1, null, 0, "minecraft:honey_bottle", 3, 12),
          new Trade(1, "minecraft:honeycomb", 8, null, 0, "minecraft:emerald", 2, 12),
          new Trade(2, "minecraft:emerald", 4, null, 0, "beast_pelt", 2, 8)),
      "bjorn/1", List.of(
          new Trade(1, "minecraft:emerald", 4, "moonsteel", 2, "initiate_bjorn_blade", 1, 3),
          new Trade(1, "minecraft:emerald", 5, null, 0, "minecraft:iron_axe", 1, 4),
          new Trade(2, "minecraft:emerald", 10, "moonsteel", 4, "bjorn_chestplate", 1, 2),
          new Trade(3, "minecraft:emerald", 20, "gehenite_ingot", 2, "exalted_bjorn_blade", 1, 1)),
      "bjorn/2", List.of(
          new Trade(1, "minecraft:honey_bottle", 2, null, 0, "minecraft:emerald", 1, 12),
          new Trade(2, "minecraft:emerald", 6, "minecraft:honeycomb", 4, "barkskin_salve", 1, 4)),
      "bjorn/3", List.of(
          new Trade(2, "minecraft:emerald", 8, "blank_rune", 1, "rune_aegis", 1, 3),
          new Trade(2, "minecraft:emerald", 8, "blank_rune", 1, "rune_ward", 1, 3)),
      "bjorn/4", List.of(
          new Trade(4, "minecraft:emerald", 40, "eclipse_shard", 2, "eternal_bjorn_blade", 1, 1)));

  /** Wares that skip a rung of the ladder if standing alone could buy them: Blood Level they wait for. */
  static final Map<String, Integer> WARE_LEVEL = Map.of("gehenite_ingot", 55, "primordial_core", 70, "elder_heart", 28);

  /** Blood Level a customer needs before this ware is shown: the level the item asks to be worn, or its own entry. */
  static int wareLevel(String id, ItemStack sell) {
    return Math.max(WARE_LEVEL.getOrDefault(id, 1), Exclusive.levelOf(sell));
  }

  /** Standing tier with the denizen's clan: -1 hostile, 1..4 by standing. */
  static int tier(ServerPlayer p, int faction) {
    int rep = OathStanding.standing(p,OathStanding.PATRONS[faction]);
    return rep < 0 ? -1 : rep >= 75 ? 4 : rep >= 50 ? 3 : rep >= 25 ? 2 : 1;
  }

  // ------------------------------------------------------------------ quests

  record Quest(int type, String target, int need, String title) {}

  static final String[] KILL = {"minecraft:zombie", "minecraft:skeleton", "minecraft:spider", "minecraft:creeper", "minecraft:witch", "minecraft:enderman", "minecraft:phantom", "minecraft:drowned"};

  /** What a kill quest asks for in a realm: the Limiar's spirits and strays, Gehena's fiends, the Overworld's common monsters. */
  static String quarry(net.minecraft.server.MinecraftServer s, String realm, RandomSource r) {
    var kinds = realm.equals("gehena") || realm.equals("limiar") ? Hunt.quarry(s, realm) : null;
    return kinds == null ? KILL[r.nextInt(KILL.length)] : "noctis:" + kinds.get(r.nextInt(kinds.size())).id();
  }

  /** What a gathering quest asks for in a realm: each realm asks for its own materials, so the Limiar's wolves never want Gehena's blood. */
  static String[] wants(String realm, Faction f) {
    return switch (realm) {
      case "limiar" -> new String[] {"spirit_pearl", "spirit_quartz", "mirror_silver", "silverbloom", "beast_pelt", "wolfsbane", "moonpetal", f.gem};
      case "gehena" -> new String[] {"blood_vial", "ichor", f.gem, "hemolite", "bloodrose_petal", "vampire_fang", "cursed_bone", "ember_core"};
      default -> new String[] {"blood_vial", "ichor", f.gem, "garlic", "wolfsbane", "moonpetal", "hemolite", "bloodrose_petal",
          "vampire_fang", "beast_pelt", "grave_dust", "ectoplasm", "cursed_bone", "ember_core", "rime_heart", "zealot_sigil"};
    };
  }

  static Quest roll(ServerLevel l, int faction, int rank, RandomSource r) {
    int type = r.nextInt(rank >= 4 ? 4 : 3);
    var f = FACTIONS[faction];
    return switch (type) {
      case 0 -> {
        String mob = quarry(l.getServer(), realm(l), r);
        int n = 6 + r.nextInt(6) + rank * 2;
        yield new Quest(0, mob, n, "");
      }
      case 1 -> {
        int rival = f.clan % 3 + 1;
        int n = 3 + rank;
        yield new Quest(1, "" + rival, n, "");
      }
      case 2 -> {
        String[] wants = wants(realm(l), f);
        String want = wants[r.nextInt(wants.length)];
        int n = 4 + r.nextInt(6) + rank;
        yield new Quest(2, want, n, "");
      }
      default -> {
        int boss = 4 + r.nextInt(3);
        yield new Quest(3, "" + boss, 1, "");
      }
    };
  }

  /** What a contract asks for, built from its saved type, target and count. */
  static Component questTitle(int type, String target, int need) {
    try {
      return switch (type) {
        case 0 -> T.tr("Slay %s %s", need, net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getValue(Identifier.parse(target)).getDescription());
        case 1 -> T.tr("Kill %s guards of %s", need, T.tr(Clans.NAMES[Integer.parseInt(target)]));
        case 2 -> T.tr("Bring %s %s", need, Foundry.item(target).getDefaultInstance().getHoverName());
        default -> T.tr("Slay %s", Dread.KINDS[Integer.parseInt(target)].title());
      };
    } catch (RuntimeException ex) {
      return Component.literal("?");
    }
  }

  /** Every contract is an open search: nothing is marked or summoned; this says where to look. */
  static Component questWhere(net.minecraft.server.MinecraftServer s, int type, String target) {
    var how = switch (type) {
      case 0 -> target.startsWith("minecraft:") ? Hunt.vanilla(target) : Hunt.where(s, target);
      case 1 -> T.tr("Their guards hold their towns and posts; any of them counts.");
      case 2 -> Hunt.material(target);
      default -> T.tr("It wakes in its lair, or answers its Trial at a ritual altar.");
    };
    return T.tr("Open search. %s", how);
  }

  static Component questTitle(net.minecraft.nbt.CompoundTag q) {
    return questTitle(q.getIntOr("type", 0), q.getStringOr("target", ""), q.getIntOr("need", 1));
  }

  static String questKey(int faction) {
    return "quest." + FACTIONS[faction].id;
  }

  static net.minecraft.nbt.CompoundTag quest(ServerPlayer p, int faction) {
    return data(p).getCompound(questKey(faction)).orElse(null);
  }

  static void talk(ServerPlayer p, Denizen d) {
    talk(p, d, line -> say(p, line));
  }

  /** Takes or reports on the noble's house contract; what is said goes to {@code out} (the chat, or the dialogue screen). */
  static void talk(ServerPlayer p, Denizen d, java.util.function.Consumer<Component> out) {
    int faction = d.faction();
    var q = quest(p, faction);
    var f = FACTIONS[faction];
    if (q == null) {
      var roll = roll(p.level(), faction, d.rank(), p.getRandom());
      var tag = new net.minecraft.nbt.CompoundTag();
      tag.putInt("type", roll.type);
      tag.putString("target", roll.target);
      tag.putInt("need", roll.need);
      tag.putInt("have", 0);
      tag.putInt("rank", d.rank());
      tag.putString("title", "");
      data(p).put(questKey(faction), tag);
      out.accept(T.tr("%s §7• Contract: §f%s§7. Return to any noble of %s.", T.col(f.color, d.getName()), questTitle(tag), f.title()));
      out.accept(questWhere(p.level().getServer(), roll.type, roll.target));
      return;
    }
    int type = q.getIntOr("type", 0), need = q.getIntOr("need", 1), have = q.getIntOr("have", 0);
    if (type == 2) {
      var want = Foundry.item(q.getStringOr("target", "blood_vial"));
      int count = p.getInventory().countItem(want);
      if (count >= need) {
        int left = need;
        for (int i = 0; i < p.getInventory().getContainerSize() && left > 0; i++) {
          var s = p.getInventory().getItem(i);
          if (s.is(want)) {
            int take = Math.min(left, s.getCount());
            s.shrink(take);
            left -= take;
          }
        }
        have = need;
      } else {
        out.accept(T.tr("§7Contract: %s (%s / %s)", questTitle(q), count, need));
        out.accept(questWhere(p.level().getServer(), type, q.getStringOr("target", "")));
        return;
      }
    }
    if (have < need) {
      out.accept(T.tr("§7Contract: %s (%s / %s)", questTitle(q), have, need));
      out.accept(questWhere(p.level().getServer(), type, q.getStringOr("target", "")));
      return;
    }
    // Reward scales with the rank of the noble who issued it.
    int rank = q.getIntOr("rank", 1);
    data(p).remove(questKey(faction));
    OathStanding.change(p,OathStanding.PATRONS[faction],4*rank);
    put(p, "rep" + f.clan, Math.min(120, get(p, "rep" + f.clan) + 8 + 3 * rank));
    put(p, "xp", get(p, "xp") + 1 + rank);
    Web.gainXp(p, Math.min(60 * rank, Web.need(Web.level(p)) / 3));
    Foundry.reward(p, Items.EMERALD);
    for (int i = 0; i < 2 + rank * 2; i++) Foundry.reward(p, Items.EMERALD);
    if (p.getRandom().nextInt(4) < rank) Foundry.reward(p, Foundry.item(rank >= 4 ? "eclipse_shard" : rank >= 3 ? "gehenite_ingot" : "blank_rune"));
    put(p, "contracts", get(p, "contracts") + 1);
    p.level().playSound(null, p.blockPosition(), Sounds.get("rite.complete"), net.minecraft.sounds.SoundSource.PLAYERS, 1, 1.2f);
    out.accept(T.tr("%s §7• Contract fulfilled. Standing +%s, emeralds and Blood XP.", f.title(), 8 + 3 * rank));
    Deeds.award(p, "contract");
    Ladder.contractDone(p, faction, rank);
  }

  /** Kills count toward contracts. */
  static void progress(LivingDeathEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p)) return;
    var dead = e.getEntity();
    for (int f = 0; f < FACTIONS.length; f++) {
      var q = quest(p, f);
      if (q == null) continue;
      int type = q.getIntOr("type", 0);
      String target = q.getStringOr("target", "");
      boolean hit = switch (type) {
        case 0 -> net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(dead.getType()).toString().equals(target);
        case 1 -> String.valueOf(Clans.faction(dead)).equals(target);
        case 3 -> dead instanceof Dread.Boss b && String.valueOf(b.kind()).equals(target);
        default -> false;
      };
      if (!hit) continue;
      int have = q.getIntOr("have", 0) + 1;
      q.putInt("have", have);
      if (have == q.getIntOr("need", 1)) say(p, T.tr("%s §7• Contract ready to turn in.", FACTIONS[f].title()));
    }
  }

  // ------------------------------------------------------------------ the entity

  static class Denizen extends AbstractVillager {
    static final EntityDataAccessor<Integer> FACTION = SynchedEntityData.defineId(Denizen.class, EntityDataSerializers.INT);
    static final EntityDataAccessor<Integer> ROLE = SynchedEntityData.defineId(Denizen.class, EntityDataSerializers.INT);
    static final EntityDataAccessor<Integer> RANK = SynchedEntityData.defineId(Denizen.class, EntityDataSerializers.INT);
    int offeredTier = 0;
    /** Blood Level of the last customer; wares above it stay on the shelf. */
    int offeredLevel = 0;
    /** Home, post, needs and memory of the resident (docs/FACTION_AI.md 4.4). Saved with the entity. */
    NpcBrain.Mind mind = new NpcBrain.Mind();

    Denizen(EntityType<? extends AbstractVillager> type, Level level) {
      super(type, level);
      setPersistenceRequired();
      getNavigation().setCanOpenDoors(true);
    }

    /** The pact of the resident's faction: 0 vampire courts, 1 moon packs, 2 hunter federation. */
    int bloc() {
      return FACTIONS[faction()].clan - 1;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder b) {
      super.defineSynchedData(b);
      b.define(FACTION, 0);
      b.define(ROLE, 0);
      b.define(RANK, 1);
    }

    int faction() {
      return Math.clamp(entityData.get(FACTION), 0, FACTIONS.length - 1);
    }

    int role() {
      return Math.clamp(entityData.get(ROLE), 0, ROLES.length - 1);
    }

    int rank() {
      return Math.clamp(entityData.get(RANK), 1, 5);
    }

    void setup(int faction, int role, int rank) {
      entityData.set(FACTION, faction);
      entityData.set(ROLE, role);
      entityData.set(RANK, rank);
      var f = FACTIONS[faction];
      setCustomName(T.col(f.color, T.k("noctis.ui.denizen_name", "%s %s", T.tr(rankTitle(f, rank)), T.tr(roleTitle(f, role)))));
      setCustomNameVisible(false);
    }

    @Override
    protected void registerGoals() {
      goalSelector.addGoal(0, new FloatGoal(this));
      goalSelector.addGoal(1, new AvoidEntityGoal<>(this, Monster.class, 8, .6, .7));
      goalSelector.addGoal(1, new AvoidEntityGoal<>(this, Player.class, p -> p instanceof ServerPlayer sp && NpcBrain.inForm(sp) && NpcBrain.formReaction(bloc(), Noctis.get(sp, "path")) > 0,
          10, .6, .8, EntitySelector.NO_CREATIVE_OR_SPECTATOR));
      goalSelector.addGoal(2, new OpenDoorGoal(this, true));
      goalSelector.addGoal(2, new QuestFamilies.FollowGoal(this));
      goalSelector.addGoal(3, new NpcBrain.GoToSlotGoal(this));
      goalSelector.addGoal(4, new NpcBrain.LingerGoal(this));
      goalSelector.addGoal(5, new LookAtPlayerGoal(this, Player.class, 8));
      goalSelector.addGoal(6, new RandomLookAroundGoal(this));
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
      super.customServerAiStep(level);
      NpcBrain.step(this, level, level.getGameTime());
      // somebody is talking to this resident: stand and face them
      var listener = Dialogue.listener(this);
      if (listener != null) {
        getNavigation().stop();
        getLookControl().setLookAt(listener, 30, 30);
      }
    }

    @Override
    public boolean removeWhenFarAway(double d) {
      return false;
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput out) {
      super.addAdditionalSaveData(out);
      out.putInt("Faction", faction());
      out.putInt("Role", role());
      out.putInt("Rank", rank());
      out.store("Mind", NpcBrain.MIND_CODEC, mind);
    }

    @Override
    protected void readAdditionalSaveData(ValueInput in) {
      super.readAdditionalSaveData(in);
      entityData.set(FACTION, in.getIntOr("Faction", 0));
      entityData.set(ROLE, in.getIntOr("Role", 0));
      entityData.set(RANK, in.getIntOr("Rank", 1));
      in.read("Mind", NpcBrain.MIND_CODEC).ifPresent(m -> mind = m);
    }

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
      if (hand != InteractionHand.MAIN_HAND || isTrading() || !isAlive()) return super.mobInteract(player, hand);
      if (!(player instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      if (Raids.guestTalk(p, this) || Peace.parley(p, this)) return InteractionResult.SUCCESS;
      // Talking opens the dialogue screen (Dialogue). Sneaking goes straight to the wares, as it always did.
      if (!p.isShiftKeyDown() && DialogueNet.reachable(p)) {
        Dialogue.open(p, this);
        return InteractionResult.SUCCESS;
      }
      var f = FACTIONS[faction()];
      int tier = tier(p, faction());
      if (tier < 0) {
        say(p, T.tr("%s §7turns away. %s does not deal with its enemies.", T.col(f.color, getName()), f.title()));
        level().playSound(null, blockPosition(), Sounds.get("npc." + voice() + ".no"), net.minecraft.sounds.SoundSource.NEUTRAL, 1, .9f);
        return InteractionResult.SUCCESS;
      }
      if (Ladder.meet(p, this) != Ladder.Meet.OK) {
        level().playSound(null, blockPosition(), Sounds.get("npc." + voice() + ".no"), net.minecraft.sounds.SoundSource.NEUTRAL, 1, .9f);
        return InteractionResult.SUCCESS;
      }
      // Nobles give contracts; sneak to see their wares instead.
      if (role() == 4 && !p.isShiftKeyDown()) {
        talk(p, this);
        return InteractionResult.SUCCESS;
      }
      trade(p);
      return InteractionResult.SUCCESS;
    }

    /** Opens the trading screen for a customer the resident has agreed to serve. */
    void trade(ServerPlayer p) {
      var f = FACTIONS[faction()];
      int tier = tier(p, faction());
      if (tier < 0 || isTrading()) return;
      int blood = Web.level(p);
      if (tier != offeredTier || blood != offeredLevel) {
        getOffers().clear();
        offeredTier = tier;
        offeredLevel = blood;
        updateTrades((ServerLevel) level());
      }
      // A scholar's lessons depend on who is asking, so they are laid out again for every customer.
      for (var line : Lessons.prepare(this, p)) say(p, line);
      if (getOffers().isEmpty()) {
        say(p, T.tr("§7Earn more standing with %s to trade here.", f.title()));
        return;
      }
      Ladder.reprice(p, this);
      Echoes.reprice(p, this);
      setTradingPlayer(p);
      openTradingScreen(p, getDisplayName(), Math.min(5, tier + 1));
    }

    @Override
    protected void updateTrades(ServerLevel level) {
      var offers = getOffers();
      for (var t : trades(faction(), role())) {
        if (t.tier > Math.max(1, offeredTier) || t.tier > rank() + 1) continue;
        var sell = new ItemStack(it(t.sell), t.sellCount);
        if (sell.isEmpty() || Math.max(1, offeredLevel) < wareLevel(t.sell, sell)) continue;
        var cost = new ItemCost(it(t.buy), t.buyCount);
        Optional<ItemCost> second = t.buy2 == null ? Optional.empty() : Optional.of(new ItemCost(it(t.buy2), t.buy2Count));
        offers.add(new MerchantOffer(cost, second, sell, t.uses, 2 + t.tier * 3, .05f));
      }
    }

    @Override
    protected void rewardTradeXp(MerchantOffer offer) {
      if (getTradingPlayer() instanceof ServerPlayer p) {
        int c = FACTIONS[faction()].clan;
        if (p.getRandom().nextInt(4) == 0) put(p, "rep" + c, Math.min(120, Noctis.get(p, "rep" + c) + 1));
        mind.remember(NpcBrain.Mem.TRADED, p.getUUID(), level().getGameTime(), 5);
        Ladder.traded(p, faction());
      }
      level().addFreshEntity(new ExperienceOrb(level(), getX(), getY() + .5, getZ(), 2 + offer.getXp()));
    }

    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob other) {
      return null;
    }

    /** The voice of this person's pact: vampire, werewolf or hunter. */
    String voice() {
      return FACTIONS[faction()].id.equals("bjorn") ? "norse" : Voices.PACT[FACTIONS[faction()].clan()];
    }

    /** One of three looks for every trade; the same person always looks the same. */
    int variant() {
      return Math.floorMod(getUUID().hashCode(), 3);
    }

    @Override
    protected SoundEvent getAmbientSound() {
      return Sounds.get("npc." + voice() + ".ambient");
    }

    @Override
    protected SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
      return Sounds.get("npc." + voice() + ".hurt");
    }

    @Override
    protected SoundEvent getDeathSound() {
      return Sounds.get("npc." + voice() + ".death");
    }

    @Override
    protected SoundEvent getTradeUpdatedSound(boolean valid) {
      return Sounds.get("npc." + voice() + (valid ? ".yes" : ".no"));
    }

    @Override
    public SoundEvent getNotifyTradeSound() {
      return Sounds.get("npc." + voice() + ".yes");
    }
  }
}
