package br.noctis;

import static net.minecraft.commands.Commands.literal;
import static net.minecraft.world.effect.MobEffects.*;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.core.particles.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.*;
import net.minecraft.resources.*;
import net.minecraft.server.level.*;
import net.minecraft.world.*;
import net.minecraft.world.effect.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.*;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.*;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.*;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.registries.*;

@Mod("noctis")
public class Noctis {
  static final DeferredRegister.Items ITEMS = DeferredRegister.createItems("noctis");
  static final String[] IDS = {"grimorio", "calice", "presa", "medalha", "elixir", "espelho"};
  static final String[] NAME = {T.n("Mortal"), T.n("Vampire"), T.n("Werewolf"), T.n("Hunter")};
  static final String[] NAME_LC = {"", T.n("vampire"), T.n("werewolf"), T.n("hunter")};
  static final String[] ENERGY = {"", T.n("Blood"), T.n("Fury"), T.n("Focus")};
  static final String[] FORM = {"", T.n("Nightwing"), T.n("Direwolf"), T.n("Dawnwarden")};
  static final int[] NEED = {
    0, 1, 0, 4, 2, 8, 5, 80, 0, 0, 256, 512, 2, 8, 4096, 8192, 256, 512, 1024, 2048
  };
  static final String[][] TREE = {
    {},
    {T.n("Thirst"), T.n("Rapture"), T.n("Veil"), T.n("Eclipse"), T.n("Blood Rush"), T.n("Night Sight"), T.n("Frugality"), T.n("Immortal")},
    {T.n("Scent"), T.n("Frenzy"), T.n("Kinship"), T.n("Alpha"), T.n("Wild Heart"), T.n("Moon Leap"), T.n("Instinct"), T.n("Undying")},
    {
      T.n("Discipline"),
      T.n("Triage"),
      T.n("Patience"),
      T.n("Oracle"),
      T.n("Second Wind"),
      T.n("True Sight"),
      T.n("Resolve"),
      T.n("Last Light")
    }
  };
  static final String[][] LORE = {
    {},
    {
      T.n("Gain 10 extra Blood per bite."),
      T.n("Heal 5 HP per bite instead of 2."),
      T.n("Stay in Nightwing for 20s instead of 12s."),
      T.n("Resist damage in Nightwing."),
      T.n("Bites grant Speed II for 6s."),
      T.n("See in darkness during Nightwing."),
      T.n("Transform for 20 Blood instead of 30."),
      T.n("Recover 6 HP on transformation.")
    },
    {
      T.n("Gain 10 extra Fury per monster kill."),
      T.n("Heal 3 HP per monster kill."),
      T.n("Stay in Direwolf for 20s instead of 12s."),
      T.n("Gain Strength II in Direwolf."),
      T.n("Kills grant 6s of resistance."),
      T.n("Jump higher in Direwolf."),
      T.n("Transform for 20 Fury instead of 30."),
      T.n("Recover 6 HP on transformation.")
    },
    {
      T.n("Gain 10 extra Focus per monster kill."),
      T.n("Heal 3 HP per monster kill."),
      T.n("Stay in Dawnwarden for 20s instead of 12s."),
      T.n("Reveal monsters within 16 blocks."),
      T.n("Kills grant Speed II for 6s."),
      T.n("See in darkness during Dawnwarden."),
      T.n("Transform for 20 Focus instead of 30."),
      "Recover 6 HP on transformation."
    }
  };
  static final List<DeferredItem<Ritual>> relics = new ArrayList<>();
  static final Identifier SCALE = Identifier.fromNamespaceAndPath("noctis", "forma");
  static final ResourceKey<Level> REALM =
      ResourceKey.create(Registries.DIMENSION, Identifier.fromNamespaceAndPath("noctis", "limiar"));

  public Noctis(IEventBus bus, net.neoforged.fml.ModContainer container) {
    container.registerConfig(net.neoforged.fml.config.ModConfig.Type.COMMON, Config.SPEC);
    Spread.init(bus);
    Grounded.init(bus);
    for (int i = 0; i < IDS.length; i++) {
      int id = i;
      relics.add(ITEMS.registerItem(IDS[i], p -> new Ritual(p.stacksTo(1), id)));
    }
    Gehena.init();
    Evershade.init(bus);
    Sounds.init(bus);
    Runes.init(bus);
    Polish.init(bus);
    Web.init();
    Arts.init();
    Bloodline.init();
    Might.init();
    Progress.init();
    Spellcraft.powerHook = Might::spellMult; // spells, arts and powers grow with the Power Level (docs/MIGHT.md, docs/POWERS.md)
    Armory.init();
    Spoils.init();
    Trinkets.init();
    Alchemy.init(bus);
    Flora.init();
    Limiar.init();
    Gate.init();
    Estate.init();
    Codex.init();
    Dread.init(bus);
    Fiends.init(bus);
    Minions.init(bus);
    Fx.init(bus);
    Denizens.init(bus);
    Foundry.register(bus);
    FrameFix.register(bus);
    Rooftop.init();
    Decor.init();
    Salon.init();
    Coffin.init();
    Sigil.init();
    Mist.init(bus);
    Crypt.init();
    Gore.init(bus);
    Chandeliers.init();
    Hall.init(bus);
    StructureFree.init(bus);
    Hellfire.init(bus);
    Blood.init(bus);
    Eggs.init(bus);
    Exclusive.init();
    Voices.init();
    Lancet.init();
    Veil.init();
    Rites.init();
    Ores.init();
    RealmOres.init();
    Gear.init();
    Temper.register();
    Temper.init();
    GearKit.init(bus);
    GearCraft.init(bus);
    WorldBrain.init();
    PlaceNames.init();
    NpcBrain.init();
    Populace.init();
    Ladder.init();
    Raids.init();
    Parties.init();
    Territory.init();
    Assaults.init();
    Nemesis.init();
    QuestFamilies.init();
    Hunt.init();
    SceneTalk.init();
    Guidance.init();
    Road.init();
    Prologue.init();
    Trials.init();
    NemesisBody.init();
    NemesisVerbs.init();
    NemesisTalk.init();
    NemesisLife.init();
    NemesisNet.init();
    Quests.init();
    Dialogue.init();
    Ledger.init();
    Lessons.init();
    Coins.init();
    Purses.init();
    CoinLoot.init(bus);
    Market.init();
    ITEMS.register(bus);
    bus.addListener(Ledger::register);
    registerTab(bus);
    var events = NeoForge.EVENT_BUS;
    events.addListener(this::commands);
    events.addListener(net.neoforged.neoforge.event.tick.EntityTickEvent.Post.class, Perf.w("Clans.tick", Clans::tick));
    events.addListener(Clans::target);
    events.addListener(Clans::fallen);
    events.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Noctis.tick", this::tick));
    events.addListener(this::kill);
    events.addListener(this::bite);
    events.addListener(this::login);
    events.addListener(this::clonePlayer);
  }

  private void registerTab(IEventBus bus) {
    CreativeTabs.init(bus);
  }

  static CompoundTag data(Player p) {
    var root = p.getPersistentData();
    if (!root.contains("noctis")) root.put("noctis", new CompoundTag());
    return root.getCompound("noctis").orElseThrow();
  }

  void clonePlayer(PlayerEvent.Clone e) {
    var d = data(e.getOriginal()).copy();
    d.remove("end");
    d.remove("feeding");
    d.remove("proclamation");
    if (e.isWasDeath()) Forms.strip(d);
    e.getEntity().getPersistentData().put("noctis", d);
  }

  static int get(Player p, String k) {
    return data(p).getIntOr(k, 0);
  }

  static void put(Player p, String k, int v) {
    data(p).putInt(k, v);
  }

  static long now(ServerPlayer p) {
    return p.level().getGameTime();
  }

  static boolean active(ServerPlayer p, String k) {
    return data(p).getLongOr(k, 0) > now(p);
  }

  static boolean skill(Player p, int i) {
    return (get(p, "tree") & (1 << i)) != 0;
  }

  static void say(ServerPlayer p, String s) {
    p.sendSystemMessage(Component.literal(s));
  }

  static void say(ServerPlayer p, Component s) {
    p.sendSystemMessage(s);
  }

  /** Display words in the client's language (client screens only; servers send Components). */
  static String energy(int f) {
    return TC.s(ENERGY[f]);
  }

  static String formName(int f) {
    return TC.s(FORM[f]);
  }

  static String pactName(int f) {
    return TC.s(NAME[f]);
  }

  static void buff(LivingEntity p, Holder<MobEffect> b, int ticks, int amp) {
    p.addEffect(new MobEffectInstance(b, ticks, amp, false, false));
  }

  /**
   * Stage II needs Blood Level 8 and one Trial boss. Stage III needs Blood Level 20 and the three
   * Sovereigns.
   */
  static int stage(Player p) {
    int level = rank(p);
    return level >= STAGE_3 && get(p, "wins") == 7 ? 3 : level >= STAGE_2 && get(p, "trials") != 0 ? 2 : 1;
  }

  /** Blood Levels that gate the road. Renown (kills) no longer opens anything. */
  static final int FIRST_STEPS = 2, TRIALS = 6, STAGE_2 = 8, ELDERS = 18, STAGE_3 = 28, VHARN = 40, NYX = 50,
      GEHENA = 55, GEHENA_KINGS = 70, SERAPH = 90;

  /** How far a character has come: its Blood Level. */
  static int rank(Player p) {
    return Web.level(p);
  }

  static int cap(Player p) {
    return 80 + stage(p) * 20 + (get(p, "wins") == 7 ? 20 : 0) + 8 * Runes.count(p, Runes.UMBRA)
        + Bloodline.capacity(p)
        + Web.capacity(p)
        + Trinkets.capacity(p);
  }

  static void gain(ServerPlayer p, int n) {
    int boosted = n > 0 ? Math.round(Web.energy(p, n) * Trinkets.gain(p)) : n;
    put(p, "power", Math.clamp(get(p, "power") + boosted, 0, cap(p)));
  }

  void login(PlayerEvent.PlayerLoggedInEvent e) {
    if (e.getEntity() instanceof ServerPlayer sp) {
      Web.sync(sp);
      Arts.sync(sp);
    }
    if (e.getEntity() instanceof ServerPlayer p && get(p, "intro") == 0) {
      put(p, "intro", 1);
      if (!p.addItem(relics.getFirst().get().getDefaultInstance()))
        p.drop(relics.getFirst().get().getDefaultInstance(), false);
      say(p, T.tr("§6NOCTIS §7• Use your Noctis Atlas to explore the three pacts."));
    }
  }

  void commands(RegisterCommandsEvent e) {
    var cmd =
        literal("noctis")
            .executes(
                c -> {
                  menu(c.getSource().getPlayerOrException());
                  return 1;
                });
    for (int i = 0; i < NEED.length; i++) {
      int s = i;
      cmd.then(
          literal("skill" + (s + 1))
              .executes(
                  c -> {
                    var p = c.getSource().getPlayerOrException();
                    // Talents now live in the Blood Web; the old command takes the matching node.
                    int node = -1;
                    for (var t : Web.TALENT_OF.entrySet()) if (t.getValue() == s) node = t.getKey();
                    if (get(p, "path") == 0 || skill(p, s) || !Web.take(p, node))
                      say(p, T.tr("§cTake it in the Blood Web (Pact Menu, %s): it needs points, Blood Level and a path.", net.minecraft.network.chat.Component.keybind("key.noctis.book")));
                    menu(p);
                    return 1;
                  }));
    }
    cmd.then(
        literal("form")
            .executes(
                c -> {
                  transform(c.getSource().getPlayerOrException());
                  return 1;
                }));
    cmd.then(
        literal("return")
            .executes(
                c -> {
                  var p = c.getSource().getPlayerOrException();
                  if (p.level().dimension() == Gehena.KEY) Gehena.route(p);
                  else if (p.level().dimension() == REALM) travel(p);
                  return 1;
                }));
    cmd.then(
        literal("web")
            .executes(
                c -> {
                  Web.sync(c.getSource().getPlayerOrException());
                  return 1;
                })
            .then(
                net.minecraft.commands.Commands.argument(
                        "node", com.mojang.brigadier.arguments.IntegerArgumentType.integer(0))
                    .executes(
                        c -> {
                          var p = c.getSource().getPlayerOrException();
                          if (!Web.take(p, com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(c, "node")))
                            say(p, T.tr("§7Choose a node linked to your web, with a point to spend."));
                          return 1;
                        })));
    cmd.then(
        literal("equip")
            .then(
                net.minecraft.commands.Commands.argument("slot", com.mojang.brigadier.arguments.IntegerArgumentType.integer(1, 6))
                    .then(
                        net.minecraft.commands.Commands.argument("art", com.mojang.brigadier.arguments.IntegerArgumentType.integer(-1))
                            .executes(
                                c -> {
                                  Arts.equip(
                                      c.getSource().getPlayerOrException(),
                                      com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(c, "slot") - 1,
                                      com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(c, "art"));
                                  return 1;
                                }))));
    cmd.then(
        literal("modify")
            .then(
                net.minecraft.commands.Commands.argument("art", com.mojang.brigadier.arguments.IntegerArgumentType.integer(0))
                    .then(
                        net.minecraft.commands.Commands.argument("mod", com.mojang.brigadier.arguments.IntegerArgumentType.integer(-1, 2))
                            .executes(
                                c -> {
                                  Arts.modify(
                                      c.getSource().getPlayerOrException(),
                                      com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(c, "art"),
                                      com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(c, "mod"));
                                  return 1;
                                }))));
    cmd.then(
        literal("guide")
            .executes(
                c -> {
                  Guide.send(c.getSource().getPlayerOrException());
                  return 1;
                }));
    cmd.then(
        literal("wheel")
            .executes(
                c -> {
                  Ledger.wheel(c.getSource().getPlayerOrException());
                  return 1;
                }));
    for (int i = 0; i < 5; i++) {
      int index = i;
      cmd.then(
          literal("cast" + (i + 1))
              .executes(
                  c -> {
                    Powers.cast(c.getSource().getPlayerOrException(), index);
                    return 1;
                  }));
    }
    cmd.then(
        literal("hall")
            .executes(
                c -> {
                  var p = c.getSource().getPlayerOrException();
                  if (!Hall.enter(p) && get(p, "path") == 0) say(p, T.tr("§7The Hall of Oaths opens to a player bound to a pact."));
                  return 1;
                }));
    cmd.then(
        literal("respec")
            .executes(
                c -> {
                  var p = c.getSource().getPlayerOrException();
                  if (get(p, "path") != 0
                      && !active(p, "cool")
                      && !active(p, "reset")
                      && !active(p, "end")) {
                    if (!Progress.payRespec(p)) return 0;
                    Web.reset(p);
                    data(p).putLong("reset", now(p) + Web.respecCooldown(Web.level(p)));
                  } else say(p, T.tr("§7Wait for form and respec cooldowns."));
                  menu(p);
                  return 1;
                }));
    e.getDispatcher().register(cmd);
  }

  /** Talent title in the client's language. */
  static String title(int f, int n) {
    if (n < 8) return TC.s(TREE[f][n]);
    if (n < 12) return TC.s(Powers.NAMES[f][n - 7]);
    if (n < 16) return TC.s(new String[] {T.n("Conduit"), T.n("Haste"), T.n("Reach"), T.n("Rebirth")}[n - 12]);
    return TC.s(new String[] {T.n("Swift Step"), T.n("Echo"), T.n("Bastion"), T.n("Ascension")}[n - 16]);
  }

  static String description(int f, int n) {
    if (n < 8) return TC.s(LORE[f][n]);
    if (n < 12) return TC.s(Powers.INFO[f][n - 7]);
    if (n < 16)
      return TC.s(new String[] {
            T.n("All arts cost 2 less energy."),
            T.n("Reduce all art cooldowns by 1s."),
            T.n("Area powers reach 2 blocks farther."),
            T.n("Restore 2 HP whenever you cast an art.")
          }
          [n - 12]);
    return TC.s("Reduce %s cooldown by %ss.", TC.s(Powers.NAMES[f][n - 15]), Powers.CD[n - 15] / 3);
  }

  static void menu(ServerPlayer p) {
    Ledger.open(p);
  }

  static class Ritual extends Item {
    final int id;

    Ritual(Properties p, int id) {
      super(p);
      this.id = id;
    }

    @Override
    public InteractionResult useOn(net.minecraft.world.item.context.UseOnContext ctx) {
      if (id != 0 || ctx.getLevel().dimension() != REALM) return InteractionResult.PASS;
      var l = ctx.getLevel();
      var pos = ctx.getClickedPos();
      var top = l.getBlockState(pos);
      var bottom = l.getBlockState(pos.below());
      int seal =
          top.is(net.minecraft.world.level.block.Blocks.REDSTONE_BLOCK)
                  && bottom.is(net.minecraft.world.level.block.Blocks.CRYING_OBSIDIAN)
              ? 1
              : top.is(net.minecraft.world.level.block.Blocks.AMETHYST_BLOCK)
                      && bottom.is(net.minecraft.world.level.block.Blocks.LODESTONE)
                  ? 2
                  : 0;
      if (seal == 0) return InteractionResult.PASS;
      if (ctx.getPlayer() instanceof ServerPlayer p) {
        if (get(p, "path") == 0 || rank(p) < FIRST_STEPS)
          say(p, T.tr("§7The altar requires a pact and Blood Level %s.", FIRST_STEPS));
        else {
          put(p, "seal", seal);
          say(
              p,
              seal == 1
                  ? T.tr("§cCrimson Seal • Kills in form restore 2 hearts.")
                  : T.tr("§bLunar Seal • Form cooldown reduced to 26 seconds."));
          p.level()
              .sendParticles(
                  ParticleTypes.ENCHANT,
                  pos.getX() + .5,
                  pos.getY() + 1,
                  pos.getZ() + .5,
                  64,
                  .7,
                  .5,
                  .7,
                  .4);
        }
      }
      return InteractionResult.SUCCESS;
    }

    @Override
    public InteractionResult use(Level l, Player user, InteractionHand hand) {
      if(id==0 && l.isClientSide())GuideScreen.open(0);
      if (user instanceof ServerPlayer p) {
        int f = get(p, "path");
        if (id == 0) {
          Deeds.award(p,"codex");
        } else if (id == 5) travel(p);
        else if (id == 4 && (f == 0 || !p.isShiftKeyDown()))
          say(p, T.tr("§cSneak and use to erase your pact and skills."));
        else if (id != 4 && f != 0) say(p, T.tr("§7Your soul is already bound."));
        else {
          if (id == 4) forgetCharacter(p);
          put(p, "path", id == 4 ? 0 : id);
          put(p, "wins", 0);
          put(p, "trials", 0);
          put(p, "line", 0);
          data(p).remove("web");
          data(p).remove("taught");
          put(p, "royals", 0);
          put(p, "gateStage", 0);
          put(p, "alchemy", 0);
          for (int i = 0; i < 5; i++) data(p).remove("cast" + i);
          put(p, "seal", 0);
          put(p, "power", 60);
          put(p, "xp", 0);
          put(p, "tree", 0);
          data(p).remove("end");
          scale(p, 0);
          data(p).remove("cool");
          Ledger.form(p);
          if (id == 4) Might.apply(p);
          else Might.awaken(p);
          if (!p.isCreative()) p.getItemInHand(hand).shrink(1);
          p.level()
              .sendParticles(
                  ParticleTypes.SOUL, p.getX(), p.getY() + 1, p.getZ(), 35, .4, .6, .4, .03);
          Web.sync(p);
          Arts.sync(p);
          Ledger.screen(p, -3);
          Herald.queue(p,id==4?0:id);
          // A new pact has no school yet: the Hall of Oaths is where a bloodline is chosen.
          if (id != 4 && get(p, "nohall") == 0 && Hall.enter(p)) return InteractionResult.SUCCESS;
        }
      }
      return InteractionResult.SUCCESS;
    }
  }

  /**
   * The Elixir of Oblivion ends a character (docs/PROGRESSION.md "Oblivion"): whatever was earned as this creature goes with it, so that a new
   * pact starts clean. What the world remembers about the person (clan standing, the Compact's bonds, Nemeses, story, places) stays.
   */
  private static void forgetCharacter(ServerPlayer p) {
    Forms.end(p);
    var d = data(p);
    Forms.strip(d);
    d.remove("pg");
    d.remove("blevel");
    d.remove("bxp");
    for (String k : java.util.List.copyOf(d.keySet())) if (k.startsWith("mx.")) d.remove(k);
    Progress.forget(p.getUUID());
    p.getAbilities().mayfly = p.isCreative() || p.isSpectator();
    if (!p.getAbilities().mayfly) p.getAbilities().flying = false;
    p.onUpdateAbilities();
    Progress.refresh(p);
    Progress.sync(p);
  }

  static void travel(ServerPlayer p) {
    var l = p.level();
    if (active(p, "travel") || (l.dimension() != Level.OVERWORLD && l.dimension() != REALM)) return;
    boolean back = l.dimension() == REALM;
    var dest = l.getServer().getLevel(back ? Level.OVERWORLD : REALM);
    if (dest == null) return;
    if (!back) {
      put(p, "x", p.getBlockX());
      put(p, "z", p.getBlockZ());
    }
    BlockPos water = null;
    for (int i = 0; i < 64; i++) {
      int x = get(p, "x") + (i % 8) * 2, z = get(p, "z") + (i / 8) * 2;
      dest.getChunk(x >> 4, z >> 4);
      BlockPos b = dest.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING, new BlockPos(x, 0, z));
      if (dest.getWorldBorder().isWithinBounds(b)
          && dest.getFluidState(b.below()).is(net.minecraft.tags.FluidTags.WATER)
          && dest.isEmptyBlock(b)
          && dest.isEmptyBlock(b.above())) water = b;
      if (dest.getWorldBorder().isWithinBounds(b)
          && dest.getBlockState(b.below()).isSolidRender()
          && dest.isEmptyBlock(b)
          && dest.isEmptyBlock(b.above())
          && dest.isEmptyBlock(b.above(2))) {
        data(p).putLong("travel", now(p) + 100);
        p.teleportTo(dest, x + .5, b.getY(), z + .5, Set.of(), p.getYRot(), p.getXRot(), true);
        return;
      }
    }
    if (water != null) {
      data(p).putLong("travel", now(p) + 100);
      p.teleportTo(
          dest,
          water.getX() + .5,
          water.getY(),
          water.getZ() + .5,
          Set.of(),
          p.getYRot(),
          p.getXRot(),
          true);
      buff(p, WATER_BREATHING, 600, 0);
      return;
    }
    say(p, T.tr("§7No safe passage. Try again on solid ground."));
  }

  /** A pact without a bloodline has no school yet: the player is told how to find one. */
  static void schoolless(ServerPlayer p) {
    if (active(p, "schoolWarn")) return;
    data(p).putLong("schoolWarn", now(p) + 60);
    say(p, T.tr("§7Your blood has no school yet. §fSwear the Oath of a bloodline §7to awaken your form, powers, arts and the Blood Web."));
  }

  static void transform(ServerPlayer p) {
    Forms.cast(p);
  }

  /**
   * Size of the form by pact, bloodline and stage. A vampire's first form is a bat; a
   * werewolf's first form is a wolf; later stages grow. Moonhowl stays low on four legs.
   */
  static double formScale(int f, int line, int stage) {
    if (f == 1) return stage <= 1 ? -.55 : stage == 2 ? 0 : line == Bloodline.DRAUGR || line == Bloodline.VESPER ? .3 : .2;
    if (f == 2 && line == Bloodline.BJORN) return stage <= 1 ? -.1 : stage == 2 ? 0 : .4; // the bear forms are bulkier than any wolf
    if (f == 2) return stage <= 1 ? -.15 : stage == 2 ? .15 : line == Bloodline.MOONHOWL ? .1 : .3; // the wolf rigs themselves were stretched taller in tools/forms.py
    return stage >= 3 ? .15 : 0;
  }

  /** Forms with wings fly: every vampire bat, the winged lords of House Vesper and the Strigoi, and the Dawn seraph. */
  static boolean winged(int f, int line, int stage) {
    return f == 1 && (stage <= 1 || stage >= 3 && (line == Bloodline.VESPER || line == Bloodline.STRIGOI))
        || f == 3 && stage >= 3 && line == Bloodline.DAWN;
  }

  static void scale(ServerPlayer p, double value) {
    var a = p.getAttribute(Attributes.SCALE);
    if (value == 0) a.removeModifier(SCALE);
    else if (!a.hasModifier(SCALE))
      a.addTransientModifier(
          new AttributeModifier(SCALE, value, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
  }

  void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p)) return;
    Herald.tick(p);Feeding.tick(p);
    int f = get(p, "path");
    if (f == 0) return;
    var l = p.level();
    boolean on = active(p, "end");
    if (on && p.tickCount % 3 == 0) {
      double t = p.tickCount * .24;
      l.sendParticles(
          f == 1
              ? ParticleTypes.SMOKE
              : f == 2 ? ParticleTypes.SOUL_FIRE_FLAME : ParticleTypes.END_ROD,
          p.getX() + .65 * Math.cos(t),
          p.getY() + .9 + .7 * Math.sin(t * .5),
          p.getZ() + .65 * Math.sin(t),
          2,
          .03,
          .03,
          .03,
          0);
    }
    if (!on && data(p).contains("end")) {
      data(p).remove("end");
      Ledger.form(p);
    }
    if (p.tickCount % 10 != 0) return;
    if (p.tickCount % 20 == 0) {
      Ledger.form(p);
      PassiveEnergy.tick(p);
      Forms.tick(p);
    }
    if (p.tickCount % 10 == 0) Ledger.screen(p, -3);
    int line = Bloodline.line(p);
    scale(p, on ? formScale(f, line, stage(p)) : 0);
    FormStats.apply(p, on || active(p, "formend"));
    if (on) {
      if (stage(p) >= 2) buff(p, RESISTANCE, 25, 0);
      if (stage(p) >= 3 && p.tickCount % 40 == 0) p.heal(1);
      buff(p, SPEED, 25, f == 3 ? 0 : 1);
      if (skill(p, 5)) {
        if (f == 2) buff(p, JUMP_BOOST, 25, 1);
        else buff(p, NIGHT_VISION, 240, 0);
      }
      if (f == 1) {

        buff(p, SLOW_FALLING, 25, 0);
      }
      if (f == 2) buff(p, STRENGTH, 25, skill(p, 3) ? 1 : 0);
      if (f == 3 || f == 1 && skill(p, 3)) buff(p, RESISTANCE, 25, 0);
      if (f == 3 && skill(p, 3))
        for (var m : l.getEntitiesOfClass(Monster.class, p.getBoundingBox().inflate(16)))
          buff(m, GLOWING, 35, 0);
    }
    if (f == 1) {
      if (!p.isCreative() && !p.isSpectator()) {
        if (p.tickCount % 600 == 0) gain(p, -1 - Quests.extraHunger(p));
        var food = p.getFoodData();
        if (get(p, "power") > 0) {
          if (food.getFoodLevel() < 18) gain(p, -1);
          food.setFoodLevel(18);
          food.setSaturation(0);
        } else if (food.getFoodLevel() > 6) food.setFoodLevel(6);
      }
      if (get(p, "power") == 0) buff(p, WEAKNESS, 40, 0);
      if (!on
          && !p.isCreative()
          && !p.isSpectator()
          && l.dimension() == Level.OVERWORLD
          && l.isBrightOutside()
          && !l.isRaining()
          && l.canSeeSky(p.blockPosition())
          && !active(p, "shroud")
          && !Alchemy.sunshield(p)
          && !Foundry.vampireHelm(p)) {
        p.igniteForSeconds(2);
        // Any other helmet only slows the burn: the sun still finds the skin.
        int period = (Bloodline.is(p, Bloodline.DRAUGR) ? 80 : 40) * (p.getItemBySlot(EquipmentSlot.HEAD).isEmpty() ? 1 : 2);
        if (p.tickCount % period == 0)
          p.hurtServer(l, p.damageSources().onFire(), stage(p) == 3 ? 1 : 2);
      }
    }
    if (f == 2 && !l.isBrightOutside()) buff(p, SPEED, 30, 0);
    if (f == 3 && p.tickCount % (Bloodline.is(p, Bloodline.ARCANUM) ? 100 : 200) == 0) gain(p, 1);
  }

  void bite(PlayerInteractEvent.EntityInteract e) {
    if (!(e.getEntity() instanceof ServerPlayer p)
        || get(p, "path") != 1
        || !p.isShiftKeyDown()
        || e.getHand() != InteractionHand.MAIN_HAND
        || !p.getMainHandItem().isEmpty()
        || active(p, "bite")) return;
    if (!(e.getTarget() instanceof LivingEntity m)|| !Feeding.start(p,m))return;
    e.setCancellationResult(InteractionResult.SUCCESS);
    e.setCanceled(true);
  }

  void kill(LivingDeathEvent e) {
    if(e.getSource().getEntity() instanceof ServerPlayer killer && get(killer,"path")!=0)OathStanding.kill(killer,e.getEntity());
    if (!(e.getSource().getEntity() instanceof ServerPlayer p)
        || !(e.getEntity() instanceof Monster)
        || get(p, "path") == 0) return;
    if (active(p, "end") && get(p, "seal") == 1) p.heal(4);
    Foundry.drops(p);
    Runes.kill(p);
    Bloodline.kill(p);
    Web.kill(p, (LivingEntity) e.getEntity());
    Web.killed(p);
    Progress.kill(p, (LivingEntity) e.getEntity());
    Trinkets.kill(p);
    put(p, "xp", get(p, "xp") + 1);
    if (get(p, "path") != 1) {
      gain(p, skill(p, 0) ? 25 : 15);
      if (skill(p, 1)) p.heal(3);
      if (skill(p, 4)) {
        if (get(p, "path") == 2) buff(p, RESISTANCE, 120, 0);
        else buff(p, SPEED, 120, 1);
      }
    }
  }
}
