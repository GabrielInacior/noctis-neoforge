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
  static final String[] NAME = {"Mortal", "Vampire", "Werewolf", "Hunter"};
  static final String[] ENERGY = {"", "Blood", "Fury", "Focus"};
  static final String[] FORM = {"", "Nightwing", "Direwolf", "Dawnwarden"};
  static final int[] NEED = {
    0, 1, 0, 4, 2, 8, 5, 80, 0, 0, 256, 512, 2, 8, 4096, 8192, 256, 512, 1024, 2048
  };
  static final String[][] TREE = {
    {},
    {"Thirst", "Rapture", "Veil", "Eclipse", "Blood Rush", "Night Sight", "Frugality", "Immortal"},
    {"Scent", "Frenzy", "Kinship", "Alpha", "Wild Heart", "Moon Leap", "Instinct", "Undying"},
    {
      "Discipline",
      "Triage",
      "Patience",
      "Oracle",
      "Second Wind",
      "True Sight",
      "Resolve",
      "Last Light"
    }
  };
  static final String[][] LORE = {
    {},
    {
      "Gain 10 extra Blood per bite.",
      "Heal 5 HP per bite instead of 2.",
      "Stay in Nightwing for 20s instead of 12s.",
      "Resist damage in Nightwing.",
      "Bites grant Speed II for 6s.",
      "See in darkness during Nightwing.",
      "Transform for 20 Blood instead of 30.",
      "Recover 6 HP on transformation."
    },
    {
      "Gain 10 extra Fury per monster kill.",
      "Heal 3 HP per monster kill.",
      "Stay in Direwolf for 20s instead of 12s.",
      "Gain Strength II in Direwolf.",
      "Kills grant 6s of resistance.",
      "Jump higher in Direwolf.",
      "Transform for 20 Fury instead of 30.",
      "Recover 6 HP on transformation."
    },
    {
      "Gain 10 extra Focus per monster kill.",
      "Heal 3 HP per monster kill.",
      "Stay in Dawnwarden for 20s instead of 12s.",
      "Reveal monsters within 16 blocks.",
      "Kills grant Speed II for 6s.",
      "See in darkness during Dawnwarden.",
      "Transform for 20 Focus instead of 30.",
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
    for (int i = 0; i < IDS.length; i++) {
      int id = i;
      relics.add(ITEMS.registerItem(IDS[i], p -> new Ritual(p.stacksTo(1), id)));
    }
    Gehena.init();
    Evershade.init(bus);
    Sounds.init(bus);
    Runes.init(bus);
    Web.init();
    Arts.init();
    Bloodline.init();
    Armory.init();
    Spoils.init();
    Trinkets.init();
    Alchemy.init(bus);
    Flora.init();
    Gate.init();
    Estate.init();
    Codex.init();
    Dread.init(bus);
    Fiends.init(bus);
    Denizens.init(bus);
    Foundry.register(bus);
    Decor.init();
    Crypt.init();
    Gore.init(bus);
    Chandeliers.init();
    Hall.init(bus);
    StructureFree.init(bus);
    Hellfire.init(bus);
    Eggs.init(bus);
    Exclusive.init();
    Voices.init();
    Lancet.init();
    Veil.init();
    Rites.init();
    Ores.init();
    ITEMS.register(bus);
    bus.addListener(Ledger::register);
    registerTab(bus);
    var events = NeoForge.EVENT_BUS;
    events.addListener(this::commands);
    events.addListener(Clans::tick);
    events.addListener(Clans::target);
    events.addListener(Clans::fallen);
    events.addListener(this::tick);
    events.addListener(this::kill);
    events.addListener(this::bite);
    events.addListener(this::login);
    events.addListener(this::clonePlayer);
  }

  private void registerTab(IEventBus bus) {
    var tabs = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "noctis");
    tabs.register(
        "grimoire",
        () ->
            CreativeModeTab.builder()
                .title(Component.literal("Noctis"))
                .icon(() -> relics.getFirst().get().getDefaultInstance())
                .displayItems(
                    (params, out) -> {
                      relics.forEach(r -> out.accept(r.get()));
                      Foundry.items.values().forEach(r -> out.accept(r.get()));
                    })
                .build());
    tabs.register("architecture", () -> CreativeModeTab.builder()
        .title(Component.literal("Noctis • Architecture"))
        .icon(() -> Foundry.item("vesper_chalice").getDefaultInstance())
        .displayItems((params, out) -> {
          for (String id : Lancet.IDS) out.accept(Foundry.item(id));
          for (var piece : Decor.ALL) out.accept(Foundry.item(piece.id()));
        }).build());
    tabs.register(bus);
  }

  static CompoundTag data(Player p) {
    var root = p.getPersistentData();
    if (!root.contains("noctis")) root.put("noctis", new CompoundTag());
    return root.getCompound("noctis").orElseThrow();
  }

  void clonePlayer(PlayerEvent.Clone e) {
    var d = data(e.getOriginal()).copy();
    d.remove("end");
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

  static void buff(LivingEntity p, Holder<MobEffect> b, int ticks, int amp) {
    p.addEffect(new MobEffectInstance(b, ticks, amp, false, false));
  }

  /**
   * Stage II needs 20 renown and one Trial boss. Stage III needs 50 renown and the three
   * Sovereigns. Characters created before the gates keep the stage their renown had earned.
   */
  static int stage(Player p) {
    int xp = get(p, "xp");
    int earned = xp >= 50 && get(p, "wins") == 7 ? 3 : xp >= 20 && get(p, "trials") != 0 ? 2 : 1;
    int byRenown = xp >= 50 ? 3 : xp >= 20 ? 2 : 1;
    return Math.max(earned, Math.min(get(p, "legacy"), byRenown));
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
    if (e.getEntity() instanceof ServerPlayer p && get(p, "gated") == 0) {
      put(p, "gated", 1);
      if (get(p, "intro") != 0) put(p, "legacy", get(p, "xp") >= 50 ? 3 : get(p, "xp") >= 20 ? 2 : 1);
    }
    if (e.getEntity() instanceof ServerPlayer p && get(p, "intro") == 0) {
      put(p, "intro", 1);
      if (!p.addItem(relics.getFirst().get().getDefaultInstance()))
        p.drop(relics.getFirst().get().getDefaultInstance(), false);
      say(p, "§6NOCTIS §7• Press K to open the Grimoire or type /noctis");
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
                      say(p, "§cTake it in the Blood Web (J): it needs points, Blood Level and a path.");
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
                            say(p, "§7Choose a node linked to your web, with a point to spend.");
                          return 1;
                        })));
    cmd.then(
        literal("equip")
            .then(
                net.minecraft.commands.Commands.argument("slot", com.mojang.brigadier.arguments.IntegerArgumentType.integer(1, 5))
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
                  if (!Hall.enter(p)) say(p, "§7The Hall of Oaths opens to a bound player who has not sworn a bloodline yet.");
                  return 1;
                })
            .then(
                net.minecraft.commands.Commands.argument(
                        "line", com.mojang.brigadier.arguments.IntegerArgumentType.integer(0, 11))
                    .executes(
                        c -> {
                          Hall.choose(
                              c.getSource().getPlayerOrException(),
                              com.mojang.brigadier.arguments.IntegerArgumentType.getInteger(c, "line"));
                          return 1;
                        })));
    cmd.then(
        literal("respec")
            .executes(
                c -> {
                  var p = c.getSource().getPlayerOrException();
                  if (get(p, "path") != 0
                      && !active(p, "cool")
                      && !active(p, "reset")
                      && !active(p, "end")) {
                    Web.reset(p);
                    data(p).putLong("reset", now(p) + 1200);
                  } else say(p, "§7Wait for form and respec cooldowns.");
                  menu(p);
                  return 1;
                }));
    e.getDispatcher().register(cmd);
  }

  static int points(Player p) {
    return Math.min(16, get(p, "xp") / 5) - Integer.bitCount(get(p, "tree"));
  }

  static String title(int f, int n) {
    if (n < 8) return TREE[f][n];
    if (n < 12) return Powers.NAMES[f][n - 7];
    if (n < 16) return new String[] {"Conduit", "Haste", "Reach", "Rebirth"}[n - 12];
    return new String[] {"Swift Step", "Echo", "Bastion", "Ascension"}[n - 16];
  }

  static String description(int f, int n) {
    if (n < 8) return LORE[f][n];
    if (n < 12) return Powers.INFO[f][n - 7];
    if (n < 16)
      return new String[] {
            "All arts cost 2 less energy.",
            "Reduce all art cooldowns by 1s.",
            "Area powers reach 2 blocks farther.",
            "Restore 2 HP whenever you cast an art."
          }
          [n - 12];
    return "Reduce " + Powers.NAMES[f][n - 15] + " cooldown by " + Powers.CD[n - 15] / 3 + "s.";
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
        if (get(p, "path") == 0 || get(p, "xp") < 5)
          say(p, "§7The altar requires a pact and 5 renown.");
        else {
          put(p, "seal", seal);
          say(
              p,
              seal == 1
                  ? "§cCrimson Seal • Kills in form restore 2 hearts."
                  : "§bLunar Seal • Form cooldown reduced to 26 seconds.");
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
      if (user instanceof ServerPlayer p) {
        int f = get(p, "path");
        if (id == 0) {
          if (p.isShiftKeyDown()) transform(p);
          else menu(p);
        } else if (id == 5) travel(p);
        else if (id == 4 && (f == 0 || !p.isShiftKeyDown()))
          say(p, "§cSneak and use to erase your pact and skills.");
        else if (id != 4 && f != 0) say(p, "§7Your soul is already bound.");
        else {
          put(p, "path", id == 4 ? 0 : id);
          put(p, "wins", 0);
          put(p, "trials", 0);
          put(p, "line", 0);
          data(p).remove("web");
          put(p, "legacy", 0);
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
          Ledger.form(p, 0);
          if (!p.isCreative()) p.getItemInHand(hand).shrink(1);
          p.level()
              .sendParticles(
                  ParticleTypes.SOUL, p.getX(), p.getY() + 1, p.getZ(), 35, .4, .6, .4, .03);
          Web.sync(p);
          Arts.sync(p);
          Ledger.screen(p, -3);
          // A new pact has no school yet: the Hall of Oaths is where a bloodline is chosen.
          if (id != 4 && get(p, "nohall") == 0 && Hall.enter(p)) return InteractionResult.SUCCESS;
          menu(p);
        }
      }
      return InteractionResult.SUCCESS;
    }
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
    say(p, "§7No safe passage. Try again on solid ground.");
  }

  /** A pact without a bloodline has no school yet: the player is told how to find one. */
  static void schoolless(ServerPlayer p) {
    if (active(p, "schoolWarn")) return;
    data(p).putLong("schoolWarn", now(p) + 60);
    say(p, "§7Your blood has no school yet. §fSwear the Oath of a bloodline §7to awaken your form, powers, arts and the Blood Web.");
  }

  static void transform(ServerPlayer p) {
    int f = get(p, "path");
    if (f != 0 && Bloodline.line(p) < 0) {
      schoolless(p);
      return;
    }
    if (p.isSpectator()
        || !p.isAlive()
        || f == 0
        || get(p, "power") < (skill(p, 6) ? 20 : 30)
        || active(p, "cool")) {
      say(p, "§7Requires a pact, enough energy and a ready form.");
      return;
    }
    gain(p, skill(p, 6) ? -20 : -30);
    if (skill(p, 7)) p.heal(6);
    data(p).putLong("end", now(p) + (skill(p, 2) ? 400 : 240));
    data(p).putLong("cool", now(p) + (get(p, "seal") == 2 ? 520 : 700));
    Ledger.form(p, f);
    if (winged(f, Bloodline.line(p), stage(p))) {
      // Winged forms fly; Arts' bat-form tick takes flight away again when the form ends.
      data(p).putLong("batform", data(p).getLongOr("end", 0));
      p.getAbilities().mayfly = true;
      p.onUpdateAbilities();
    }
    Veil.transformed(p);
    p.level().playSound(null, p.blockPosition(), Sounds.get(f == 1 ? "art.transform_vampire" : f == 2 ? "art.transform_wolf" : "art.transform_hunter"), net.minecraft.sounds.SoundSource.PLAYERS, 1.5f, 1);
    Deeds.award(p, "form");
    say(p, "§d◆ " + FORM[f]);
  }

  /**
   * Size of the form by pact, bloodline and stage. A vampire's first form is a bat; a
   * werewolf's first form is a wolf; later stages grow. Moonhowl stays low on four legs.
   */
  static double formScale(int f, int line, int stage) {
    if (f == 1) return stage <= 1 ? -.55 : stage == 2 ? 0 : line == Bloodline.DRAUGR || line == Bloodline.VESPER ? .3 : .2;
    if (f == 2) return stage <= 1 ? -.15 : stage == 2 ? .15 : line == Bloodline.MOONHOWL ? .1 : .3;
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
      Ledger.form(p, 0);
    }
    if (p.tickCount % 10 != 0) return;
    if (p.tickCount % 20 == 0) Ledger.form(p, on ? f : 0);
    if (p.tickCount % 10 == 0) Ledger.screen(p, -3);
    int line = Bloodline.line(p);
    scale(p, on ? formScale(f, line, stage(p)) : 0);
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
        if (p.tickCount % 600 == 0) gain(p, -1);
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
          && p.getItemBySlot(EquipmentSlot.HEAD).isEmpty()) {
        p.igniteForSeconds(2);
        if (p.tickCount % (Bloodline.is(p, Bloodline.DRAUGR) ? 80 : 40) == 0)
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
    if (!(e.getTarget() instanceof LivingEntity m)
        || !(m instanceof net.minecraft.world.entity.animal.Animal || m instanceof Villager))
      return;
    if (m.hurtServer(p.level(), p.damageSources().playerAttack(p), 4)) {
      data(p).putLong("bite", now(p) + 100);
      if (p.getOffhandItem().is(Items.GLASS_BOTTLE)) {
        Foundry.consume(p, p.getOffhandItem());
        Foundry.reward(p, Foundry.item("blood_vial"));
      } else gain(p, (skill(p, 0) ? 30 : 20) + Veil.fed(p, m));
      p.heal(skill(p, 1) ? 5 : 2);
      if (skill(p, 4)) buff(p, SPEED, 120, 1);
      p.level()
          .sendParticles(
              ParticleTypes.CRIMSON_SPORE, m.getX(), m.getEyeY(), m.getZ(), 25, .2, .2, .2, 0);
      Deeds.award(p, "feed");
      e.setCancellationResult(InteractionResult.SUCCESS);
      e.setCanceled(true);
    }
  }

  void kill(LivingDeathEvent e) {
    if (!(e.getSource().getEntity() instanceof ServerPlayer p)
        || !(e.getEntity() instanceof Monster)
        || get(p, "path") == 0) return;
    if (active(p, "end") && get(p, "seal") == 1) p.heal(4);
    Foundry.drops(p);
    Runes.kill(p);
    Bloodline.kill(p);
    Web.kill(p, (LivingEntity) e.getEntity());
    Web.killed(p);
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
    if (get(p, "xp") == 20 || get(p, "xp") == 50)
      say(p, "§6Your blood awakens • Stage " + stage(p));
    if (get(p, "xp") % 5 == 0 && get(p, "xp") <= 80) say(p, "§6+1 skill point • /noctis");
  }
}
