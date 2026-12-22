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
    TownFolk.init(bus);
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
  // The wares are data (data/noctis/trade/trade.json, tools/trade_data.py); Market sells them (docs/TRADE.md).

  static Item it(String id) {
    return id.contains(":") ? net.minecraft.core.registries.BuiltInRegistries.ITEM.getValue(Identifier.parse(id)) : Foundry.item(id);
  }

  /** Wares that skip a rung of the ladder if standing alone could buy them: Blood Level they wait for. */
  static final Map<String, Integer> WARE_LEVEL = Map.of("gehenite_ingot", 55, "primordial_core", 70, "elder_heart", 28);

  /** Blood Level a customer needs before this ware is sold: the level the item asks to be worn, or its own entry. */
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

  /** Every item a gathering contract can ask for, anywhere. */
  static java.util.Set<String> gatherTargets() {
    var out = new java.util.TreeSet<String>();
    for (var f : FACTIONS)
      for (String realm : new String[] {"", "limiar", "gehena"}) java.util.Collections.addAll(out, wants(realm, f));
    return out;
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
      out.accept(T.tr("§7It pays %s.", Coins.words(pay(tag))));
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
        out.accept(T.tr("§7It pays %s.", Coins.words(pay(q))));
        return;
      }
    }
    if (have < need) {
      out.accept(T.tr("§7Contract: %s (%s / %s)", questTitle(q), have, need));
      out.accept(questWhere(p.level().getServer(), type, q.getStringOr("target", "")));
      out.accept(T.tr("§7It pays %s.", Coins.words(pay(q))));
      return;
    }
    // Reward scales with the rank of the noble who issued it.
    int rank = q.getIntOr("rank", 1);
    data(p).remove(questKey(faction));
    OathStanding.change(p,OathStanding.PATRONS[faction],4*rank);
    put(p, "rep" + f.clan, Math.min(120, get(p, "rep" + f.clan) + 8 + 3 * rank));
    put(p, "xp", get(p, "xp") + 1 + rank);
    Web.gainXp(p, Math.min(60 * rank, Web.need(Web.level(p)) / 3));
    int pay = pay(q);
    Coins.add(p, pay);
    if (p.getRandom().nextInt(4) < rank) Foundry.reward(p, Foundry.item(rank >= 4 ? "eclipse_shard" : rank >= 3 ? "gehenite_ingot" : "blank_rune"));
    put(p, "contracts", get(p, "contracts") + 1);
    p.level().playSound(null, p.blockPosition(), Sounds.get("rite.complete"), net.minecraft.sounds.SoundSource.PLAYERS, 1, 1.2f);
    out.accept(T.tr("%s §7• Contract fulfilled. Standing +%s, %s and Blood XP.", f.title(), 8 + 3 * rank, Coins.words(pay)));
    Deeds.award(p, "contract");
    Ladder.contractDone(p, faction, rank);
  }

  /** The pay of a saved contract. */
  private static int pay(net.minecraft.nbt.CompoundTag q) {
    return contractPay(q.getIntOr("type", 0), q.getStringOr("target", ""), q.getIntOr("need", 1), q.getIntOr("rank", 1));
  }

  /**
   * What a contract pays in pennies. A gathering contract pays less than the goods cost to buy, so buying them to deliver never pays
   * (docs/TRADE.md); the others pay by the rank of the noble.
   */
  static int contractPay(int type, String target, int need, int rank) {
    if (type != 2) return (3 + 2 * rank) * Rewards.CONTRACT;
    var v = TradeData.VALUES.get(TradeData.full(target));
    return v == null ? (3 + 2 * rank) * Rewards.CONTRACT : (int) Math.floor(need * v.sell() * Market.CONTRACT);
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
    /** Home, post, needs and memory of the resident (docs/FACTION_AI.md 4.4). Saved with the entity. */
    NpcBrain.Mind mind = new NpcBrain.Mind();
    /** A keeper made by {@link Populace} for a town without one: never saved, made again when the town wakes. */
    boolean virtual;
    /** While no player is near (until this game time) the body stands where it is (set by Populace; not saved). */
    long dormantUntil;

    @Override
    public boolean isEffectiveAi() {
      return level().getGameTime() >= dormantUntil && super.isEffectiveAi();
    }

    @Override
    public boolean shouldBeSaved() {
      return !virtual && super.shouldBeSaved();
    }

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
      goalSelector.addGoal(1, new AvoidEntityGoal<>(this, Monster.class, 8, .6, .7, e -> NpcBrain.threat(e, faction())));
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
      if (listener == null) listener = Market.customer(this);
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
      if (hand != InteractionHand.MAIN_HAND || !isAlive()) return super.mobInteract(player, hand);
      if (!(player instanceof ServerPlayer p)) return InteractionResult.SUCCESS;
      if (Raids.guestTalk(p, this) || Peace.parley(p, this)) return InteractionResult.SUCCESS;
      // Talking opens the dialogue screen (Dialogue). Sneaking goes straight to the wares, as it always did.
      if (!p.isShiftKeyDown() && DialogueNet.reachable(p)) {
        Dialogue.open(p, this);
        return InteractionResult.SUCCESS;
      }
      var f = FACTIONS[faction()];
      int tier = tier(p, faction());
      if (tier < 0 && !Market.serves(p, this)) {
        say(p, T.tr("%s §7turns away. %s does not deal with its enemies.", T.col(f.color, getName()), f.title()));
        level().playSound(null, blockPosition(), Sounds.get("npc." + voice() + ".no"), net.minecraft.sounds.SoundSource.NEUTRAL, 1, .9f);
        return InteractionResult.SUCCESS;
      }
      if (Ladder.meet(p, this) != Ladder.Meet.OK) {
        level().playSound(null, blockPosition(), Sounds.get("npc." + voice() + ".no"), net.minecraft.sounds.SoundSource.NEUTRAL, 1, .9f);
        return InteractionResult.SUCCESS;
      }
      // Nobles give contracts; sneak to see their wares instead.
      if (role() == 4 && !p.isShiftKeyDown() && tier >= 0) {
        talk(p, this);
        return InteractionResult.SUCCESS;
      }
      trade(p);
      return InteractionResult.SUCCESS;
    }

    /** Opens the shop for a customer the resident has agreed to serve (docs/TRADE.md). */
    void trade(ServerPlayer p) {
      var f = FACTIONS[faction()];
      if (!Market.willing(p, this)) return;
      // a scholar says which lessons are open and what stands before the next one
      for (var line : Lessons.prepare(this, p)) say(p, line);
      Market.open(p, this);
    }

    // No vanilla merchant offers: the residents never open the villager trading screen.
    @Override
    protected void updateTrades(ServerLevel level) {}

    @Override
    protected void rewardTradeXp(MerchantOffer offer) {}

    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob other) {
      return null;
    }

    /** The voice of this person's pact: vampire, werewolf or hunter. */
    String voice() {
      return FACTIONS[faction()].id.equals("bjorn") ? "norse" : Voices.PACT[FACTIONS[faction()].clan()];
    }

    /** Which of the faces of its trade this resident has ({@link TownLook}); the same person always looks the same. */
    int face() {
      return Math.floorMod(getUUID().hashCode(), TownLook.FACES);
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
