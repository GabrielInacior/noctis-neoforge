package br.noctis;

import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * The Vault (docs/LORE.md section 10, docs/PLAN_NEMESIS_CORE.md Phase 4): the room of the fourteenth seat, the one the Hollow Seraph served.
 * It opens to a player whose Corona is whole (every Tessera of the pact held, {@link Verdict#corona}); the inlay at the centre of the
 * Hall's crossing is its door. The room is a round hall built by code far from the Hall itself (as {@link SeatArena} builds the Seats of
 * Gehena), with thirteen chairs for the thirteen Elders and the empty fourteenth on a dais. Three deeds, once, each with its own cost:
 *
 * <ul>
 *   <li><b>Reign</b>: sit in the Seat. The Houses of the pact have you as judge: standing 100 with each, a tenth of the blows of monsters
 *       and bosses fall away, and every Elder who is alive sits at your table (kin).
 *   <li><b>Release</b>: leave it empty. The curse is no longer bound, so it no longer binds you: the sun does not burn and you strike a
 *       fifth harder; but every House of the pact is your enemy and every Elder who lives is awake.
 *   <li><b>Mend</b>: shut the Vault. The Echo is restored (the oath and the scholars come back), the Elders sleep and no Elder hunts you;
 *       you are the Warden: your wounds close slowly when you are hurt, and the seal gives you four hearts of resolve.
 * </ul>
 *
 * The scripts are {@code vault_throne} and the three {@code vault_after_*}; every number and every rule is here.
 */
final class Vault {
  private Vault() {}

  /** Player data: the deed done in the Vault, 0 for none. */
  static final String DEED = "vaultDeed";
  static final int NO = 0, REIGN = 1, RELEASE = 2, MEND = 3;
  static final int BASE_X = 3900, STEP = 200, R = 15, H = 13;
  /** Fraction of every blow from a monster or a boss that a Judge turns away. */
  static final float JUDGE_SHIELD = .1f;
  /** What an Unbound player adds to every blow, and what a Warden mends. */
  static final float UNBOUND_BONUS = .2f;

  static int originX(int pact) {
    return BASE_X + (Math.clamp(pact, 1, 3) - 1) * STEP;
  }

  /** Is this x inside a Vault rather than the Hall or a Seat? */
  static boolean at(double x) {
    return x >= BASE_X - 60 && x <= BASE_X + 2 * STEP + 60;
  }

  static int pactAt(double x) {
    return Math.clamp((int) Math.round((x - BASE_X) / STEP) + 1, 1, 3);
  }

  static int deed(Player p) {
    return Noctis.data(p).getIntOr(DEED, NO);
  }

  /** The Corona is whole: the Vault may be opened. */
  static boolean open(Player p) {
    return Noctis.data(p).getIntOr(Verdict.ENDING, 0) != 0;
  }

  static boolean judge(Player p) {
    return deed(p) == REIGN;
  }

  /** The sun, the Blood and the Houses no longer bind a player who released the curse. */
  static boolean unbound(Player p) {
    return deed(p) == RELEASE;
  }

  static boolean warden(Player p) {
    return deed(p) == MEND;
  }

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(Vault::click);
    bus.addListener(net.neoforged.neoforge.event.tick.PlayerTickEvent.Post.class, Perf.w("Vault.tick", Vault::tick));
    bus.addListener(Vault::hit);
  }

  // ------------------------------------------------------------------ the door and the throne

  /** The inlay of the crossing opens the Vault; the dais in the Vault opens the Seat's scene. */
  static void click(PlayerInteractEvent.RightClickBlock e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || e.getLevel().isClientSide() || e.getHand() != net.minecraft.world.InteractionHand.MAIN_HAND) return;
    if (p.level().dimension() != Hall.KEY) return;
    int pact = Noctis.get(p, "path");
    if (pact < 1 || pact > 3) return;
    var at = e.getPos();
    if (at(p.getX())) {
      double dx = at.getX() + .5 - (originX(pact) + .5), dz = at.getZ() + .5 - (-(R - 4) + .5);
      if (dx * dx + dz * dz > 9 || at.getY() > Hall.FLOOR + 3) return;
      e.setCanceled(true);
      e.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS);
      throne(p);
    } else if (Hall.inHall(p) && Math.abs(at.getX() - Hall.originX(pact)) <= 1 && Math.abs(at.getZ()) <= 1 && at.getY() == Hall.FLOOR) {
      e.setCanceled(true);
      e.setCancellationResult(net.minecraft.world.InteractionResult.SUCCESS);
      if (!open(p)) {
        Noctis.say(p, Compact.whole(p) ? T.tr("§7The seal at the crossing is cold. The Corona is lit, but nothing has been read from it yet.") : T.tr("§7The seal at the crossing is cold. A socket of the Corona is still dark."));
        return;
      }
      enter(p);
    }
  }

  /** Opens the Seat's scene for the player: the choice if no deed is done, the Seat's answer to the one that was. */
  static void throne(ServerPlayer p) {
    String id = switch (deed(p)) {
      case REIGN -> "vault_after_reign";
      case RELEASE -> "vault_after_release";
      case MEND -> "vault_after_mend";
      default -> "vault_throne";
    };
    SceneTalk.open(p, DialogueScripts.get(id), null, T.tr("The Fourteenth Seat"), -1, (player, node) -> {
      if (node.equals("reign")) done(player, REIGN);
      else if (node.equals("release")) done(player, RELEASE);
      else if (node.equals("mend")) done(player, MEND);
    });
  }

  static boolean enter(ServerPlayer p) {
    if (!open(p) || p.isSpectator() || !p.isAlive() || !(p.level() instanceof ServerLevel hall) || hall.dimension() != Hall.KEY) return false;
    int pact = Noctis.get(p, "path");
    build(hall, pact);
    p.setDeltaMovement(0, 0, 0);
    p.fallDistance = 0;
    if (!p.teleportTo(hall, originX(pact) + .5, Hall.FLOOR + 1, R - 3.5, Set.of(), 180, 0, true)) return false;
    p.setDeltaMovement(0, 0, 0);
    hall.playSound(null, p.blockPosition(), Sounds.get("hall.enter"), SoundSource.PLAYERS, 1, .5f);
    Noctis.say(p, T.tr("§6The inlay opens under your feet. This is the room of the fourteenth seat. The thirteen chairs are the Elders'; the throne at the far end is empty."));
    return true;
  }

  /** The return stone of the Vault: back to the crossing of the Hall. */
  static void leave(ServerPlayer p) {
    int pact = Math.max(1, Noctis.get(p, "path"));
    if (!(p.level().getServer().getLevel(Hall.KEY) instanceof ServerLevel hall)) return;
    p.setDeltaMovement(0, 0, 0);
    p.teleportTo(hall, Hall.originX(pact) + .5, Hall.FLOOR + 1, Hall.SPAWN_Z, Set.of(), 0, 0, true);
    p.setDeltaMovement(0, 0, 0);
  }

  // ------------------------------------------------------------------ the three deeds

  /** The scene ended on the choice. A deed is done once. */
  static boolean done(ServerPlayer p, int which) {
    if (!open(p) || deed(p) != NO || which < REIGN || which > MEND || !(p.level() instanceof ServerLevel l)) return false;
    int pact = Noctis.get(p, "path");
    var server = l.getServer();
    Noctis.data(p).putInt(DEED, which);
    Quests.setFlag(p, "vault_" + name(which));
    var brain = WorldBrain.get(server);
    var d = Nemesis.data(server);
    long now = Nemesis.clock(d, l.getGameTime());
    for (int f : houses(pact)) {
      switch (which) {
        case REIGN -> {
          brain.adjustEsteem(p.getUUID(), p.getPlainTextName(), f, 100, Quests.clock(server));
          brain.shiftGrudge(p.getUUID(), p.getPlainTextName(), f, -100, l.getGameTime());
        }
        case RELEASE -> {
          brain.adjustEsteem(p.getUUID(), p.getPlainTextName(), f, -100, Quests.clock(server));
          brain.shiftGrudge(p.getUUID(), p.getPlainTextName(), f, 60, l.getGameTime());
        }
        default -> brain.shiftGrudge(p.getUUID(), p.getPlainTextName(), f, -40, l.getGameTime());
      }
    }
    for (var s : Seat.ALL) {
      if (Bloodline.pact(s.line()) != pact || !s.charted()) continue;
      int f = s.faction();
      switch (which) {
        case REIGN -> {
          if (d.elder[f] == Seat.ALIVE || d.elder[f] == Seat.ROBBED || d.elder[f] == Seat.SPENT) {
            d.elder[f] = Seat.KIN;
            d.elderAt[f] = now;
          }
        }
        case RELEASE -> {
          if (d.elder[f] == Seat.KIN || d.elder[f] == Seat.SPENT) d.elder[f] = Seat.ALIVE;
          if (d.elder[f] == Seat.ALIVE) d.elder[f] = Seat.ROBBED;
        }
        default -> {
          if (d.elder[f] == Seat.ALIVE || d.elder[f] == Seat.ROBBED) d.elder[f] = Seat.SPENT;
        }
      }
    }
    if (which == MEND) {
      Noctis.data(p).remove(Verdict.ORPHANED);
      Noctis.data(p).remove(Verdict.DEAF);
      Noctis.data(p).putInt(Seat.HUNT, 0);
    } else if (which == RELEASE) Noctis.data(p).putInt(Seat.HUNT, 0);
    d.setDirty();
    var gift = switch (which) {
      case REIGN -> new ItemStack(Foundry.item("primordial_core"), 1);
      case RELEASE -> new ItemStack(Foundry.item("seraph_feather"), 3);
      default -> new ItemStack(Foundry.item("eclipse_shard"), 4);
    };
    Quests.give(p, gift);
    Noctis.say(p, switch (which) {
      case REIGN -> T.tr("§6You sit. The chairs of the Elders turn toward you, one by one, and the Houses of your pact will hear your name as a sentence passed. You are the Judge of the Compact.");
      case RELEASE -> T.tr("§4You leave the seat empty and the sun does not know you. The Houses of your pact have heard, and not one of them is glad. You are Unbound.");
      default -> T.tr("§bYou draw the sheet over the throne and bar the door behind you. The Echo is restored, and the Elders sleep. You are the Warden of the Seal.");
    });
    l.playSound(null, p.blockPosition(), Sounds.get("rite.complete"), SoundSource.PLAYERS, 1.6f, which == RELEASE ? .5f : 1f);
    Journals.changed(p);
    return true;
  }

  static String name(int which) {
    return switch (which) {
      case REIGN -> "reign";
      case RELEASE -> "release";
      case MEND -> "mend";
      default -> "none";
    };
  }

  /** The Nemesis factions of a pact: the Houses that answer for it. */
  static int[] houses(int pact) {
    return switch (pact) {
      case 1 -> new int[] {0, 3, 4, 5};
      case 2 -> new int[] {1, 6, 8};
      default -> new int[] {2, 7};
    };
  }

  // ------------------------------------------------------------------ what the deeds do

  static void tick(PlayerTickEvent.Post e) {
    if (!(e.getEntity() instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel l)) return;
    int deed = deed(p);
    if (p.tickCount % 20 == 5) {
      if (deed == MEND) Bloodline.modifier(p, net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH, "vault_warden", 8, net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_VALUE);
      else Bloodline.modifier(p, net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH, "vault_warden", 0, net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation.ADD_VALUE);
      if (deed == MEND && p.getHealth() < p.getMaxHealth() * .5f && p.isAlive()) {
        p.heal(1f);
        l.sendParticles(ParticleTypes.END_ROD, p.getX(), p.getY() + 1, p.getZ(), 2, .3, .5, .3, .01);
      }
    }
    if (l.dimension() == Hall.KEY && p.tickCount % 5 == 0) {
      if (at(p.getX())) sockets(p, l);
      else if (Hall.inHall(p) && open(p)) door(p, l);
    }
  }

  /** The player's blows and the blows they take: a Judge turns a tenth away, an Unbound player strikes a fifth harder. */
  static void hit(LivingIncomingDamageEvent e) {
    if (e.getEntity() instanceof Player p && judge(p) && e.getSource().getEntity() instanceof net.minecraft.world.entity.Mob) e.setAmount(e.getAmount() * (1 - JUDGE_SHIELD));
    if (e.getSource().getEntity() instanceof Player p && unbound(p) && e.getEntity() instanceof net.minecraft.world.entity.Mob) e.setAmount(e.getAmount() * (1 + UNBOUND_BONUS));
  }

  // ------------------------------------------------------------------ drawing

  /** A column of light over the inlay of the crossing, for the one whose Corona is whole. */
  static void door(ServerPlayer p, ServerLevel l) {
    int pact = Noctis.get(p, "path");
    double cx = Hall.originX(pact) + .5, cz = .5;
    int h = deed(p) == NO ? 0xffd860 : deed(p) == RELEASE ? 0xd0283c : deed(p) == MEND ? 0x6fd0ff : 0xffe9a8;
    for (int i = 0; i < 4; i++) l.sendParticles(p, new DustParticleOptions(h, 1.2f), true, false, cx + Math.cos(p.tickCount * .2 + i * 1.57) * .8, Hall.FLOOR + 1.2 + i * .35, cz + Math.sin(p.tickCount * .2 + i * 1.57) * .8, 1, 0, 0, 0, 0);
  }

  /** The thirteen sockets above the thirteen chairs: the player's own pact shows how each Tessera was won, the others stay grey. */
  static void sockets(ServerPlayer p, ServerLevel l) {
    int pact = pactAt(p.getX());
    double ox = originX(pact) + .5;
    for (int line = 0; line < Bloodline.LINES.length; line++) {
      double a = chairAngle(line);
      double cx = ox + Math.cos(a) * (R - 3.2), cz = .5 + Math.sin(a) * (R - 3.2);
      int how = Bloodline.pact(line) == pact ? Compact.how(p, line) : Compact.NONE;
      Compact.socket(p, l, cx, Hall.FLOOR + 4.6, cz, -Math.sin(a), Math.cos(a), how, p.tickCount);
    }
  }

  /** Where the chair of a bloodline stands: thirteen places on the wall, leaving the throne's side and the door's side clear. */
  static double chairAngle(int line) {
    return Math.PI * .5 + .55 + line * (Math.PI * 2 - 1.1) / 13.0 + Math.PI;
  }

  // ------------------------------------------------------------------ building

  private static void fill(ServerLevel l, int x0, int y0, int z0, int x1, int y1, int z1, BlockState s) {
    for (int x = Math.min(x0, x1); x <= Math.max(x0, x1); x++)
      for (int y = Math.min(y0, y1); y <= Math.max(y0, y1); y++)
        for (int z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) l.setBlock(new BlockPos(x, y, z), s, Block.UPDATE_CLIENTS);
  }

  private static void put(ServerLevel l, int x, int y, int z, BlockState s) {
    l.setBlock(new BlockPos(x, y, z), s, Block.UPDATE_CLIENTS);
  }

  private static BlockState colored(String color, String kind) {
    return net.minecraft.core.registries.BuiltInRegistries.BLOCK.getValue(Identifier.withDefaultNamespace(color + "_" + kind)).defaultBlockState();
  }

  /** Builds the Vault of a pact once. A lodestone under the middle of the floor marks it as built. */
  static void build(ServerLevel l, int pact) {
    int ox = originX(pact), F = Hall.FLOOR;
    var mark = new BlockPos(ox, F - 3, 0);
    for (int cx = (ox - 24) >> 4; cx <= (ox + 24) >> 4; cx++) for (int cz = -2; cz <= 2; cz++) l.getChunk(cx, cz);
    if (l.getBlockState(mark).is(Blocks.LODESTONE)) return;
    var air = Blocks.AIR.defaultBlockState();
    fill(l, ox - R - 1, F - 2, -R - 1, ox + R + 1, F + H + 2, R + 1, Blocks.POLISHED_BLACKSTONE_BRICKS.defaultBlockState());
    for (int x = -R; x <= R; x++)
      for (int z = -R; z <= R; z++) {
        double d = Math.sqrt(x * x + z * z);
        if (d > R + .5) continue;
        for (int y = F - 1; y <= F + H; y++) put(l, ox + x, y, z, air);
        put(l, ox + x, F - 1, z, Blocks.DEEPSLATE_TILES.defaultBlockState());
        boolean ring = Math.abs(d - 6.5) < .6, inner = d < 2.2, rim = d > R - 1.2;
        put(l, ox + x, F, z, ring ? Blocks.GOLD_BLOCK.defaultBlockState() : inner ? Blocks.CRYING_OBSIDIAN.defaultBlockState() : rim ? Blocks.POLISHED_BLACKSTONE.defaultBlockState() : Blocks.POLISHED_DEEPSLATE.defaultBlockState());
        // the dome: a ribbed vault that closes as it rises
        int top = F + H - (int) Math.round(Math.max(0, d - 7) * .55);
        for (int y = Math.max(F + 1, top); y <= F + H; y++) put(l, ox + x, y, z, Math.abs(x) % 5 == 0 || Math.abs(z) % 5 == 0 ? Blocks.POLISHED_BLACKSTONE_BRICKS.defaultBlockState() : Blocks.DEEPSLATE_TILES.defaultBlockState());
      }
    // a round of glass at the crown lets a pale light down
    fill(l, ox - 2, F + H, -2, ox + 2, F + H, 2, Blocks.WHITE_STAINED_GLASS.defaultBlockState());
    // the walls: a ring of tall pillars between the chairs
    for (int i = 0; i < 26; i++) {
      double a = i * Math.PI / 13;
      int x = ox + (int) Math.round(Math.cos(a) * (R - 1)), z = (int) Math.round(Math.sin(a) * (R - 1));
      for (int y = F + 1; y <= F + 9; y++) put(l, x, y, z, y == F + 1 || y == F + 9 ? Blocks.CHISELED_POLISHED_BLACKSTONE.defaultBlockState() : Blocks.POLISHED_BLACKSTONE_BRICKS.defaultBlockState());
    }
    // thirteen chairs, each in the glass of its bloodline
    for (int line = 0; line < Bloodline.LINES.length; line++) {
      double a = chairAngle(line);
      int x = ox + (int) Math.round(Math.cos(a) * (R - 3)), z = (int) Math.round(Math.sin(a) * (R - 3));
      var color = Hall.LIGHT[line];
      Direction face = Direction.getApproximateNearest(-Math.cos(a), 0, -Math.sin(a));
      put(l, x, F + 1, z, Hall.with(Blocks.POLISHED_BLACKSTONE_BRICK_STAIRS.defaultBlockState(), "facing", face));
      put(l, x, F + 2, z, Hall.with(colored(color, "candle"), "lit", true));
      int wx = ox + (int) Math.round(Math.cos(a) * (R - 1)), wz = (int) Math.round(Math.sin(a) * (R - 1));
      for (int y = F + 2; y <= F + 7; y++) put(l, wx, y, wz, colored(color, "stained_glass"));
    }
    // the empty fourteenth: a dais of three steps, a tall seat, a pair of crying pillars
    int tz = -(R - 4);
    fill(l, ox - 3, F + 1, tz - 2, ox + 3, F + 1, tz + 2, Blocks.POLISHED_BLACKSTONE.defaultBlockState());
    fill(l, ox - 2, F + 2, tz - 2, ox + 2, F + 2, tz + 1, Blocks.POLISHED_BLACKSTONE_BRICKS.defaultBlockState());
    fill(l, ox - 1, F + 3, tz - 2, ox + 1, F + 3, tz, Blocks.GILDED_BLACKSTONE.defaultBlockState());
    put(l, ox, F + 4, tz - 2, Blocks.GILDED_BLACKSTONE.defaultBlockState());
    for (int y = F + 4; y <= F + 8; y++) {
      put(l, ox, y, tz - 2, y == F + 8 ? Blocks.CRYING_OBSIDIAN.defaultBlockState() : Blocks.POLISHED_BLACKSTONE_BRICKS.defaultBlockState());
      put(l, ox - 1, y, tz - 2, y == F + 8 ? Blocks.CRYING_OBSIDIAN.defaultBlockState() : Blocks.POLISHED_BLACKSTONE_BRICKS.defaultBlockState());
      put(l, ox + 1, y, tz - 2, y == F + 8 ? Blocks.CRYING_OBSIDIAN.defaultBlockState() : Blocks.POLISHED_BLACKSTONE_BRICKS.defaultBlockState());
    }
    put(l, ox, F + 4, tz - 1, Hall.with(Blocks.POLISHED_BLACKSTONE_BRICK_STAIRS.defaultBlockState(), "facing", Direction.SOUTH));
    put(l, ox - 1, F + 4, tz - 1, Hall.with(Blocks.POLISHED_BLACKSTONE_BRICK_SLAB.defaultBlockState(), "type", net.minecraft.world.level.block.state.properties.SlabType.BOTTOM));
    put(l, ox + 1, F + 4, tz - 1, Hall.with(Blocks.POLISHED_BLACKSTONE_BRICK_SLAB.defaultBlockState(), "type", net.minecraft.world.level.block.state.properties.SlabType.BOTTOM));
    // light, and the way out in the south wall
    var light = Hall.with(Blocks.LIGHT.defaultBlockState(), "level", 12);
    for (int x = -9; x <= 9; x += 6) for (int z = -9; z <= 9; z += 6) put(l, ox + x, F + 7, z, light);
    for (int i = 0; i < 6; i++) {
      double a = i * Math.PI / 3 + .3;
      put(l, ox + (int) Math.round(Math.cos(a) * 9), F + 8, (int) Math.round(Math.sin(a) * 9), Hall.with(Blocks.SOUL_LANTERN.defaultBlockState(), "hanging", true));
    }
    put(l, ox, F + 1, R - 1, Flora.block("hall_return_stone").defaultBlockState());
    put(l, ox, F + 2, R - 1, Hall.with(Blocks.LIGHT.defaultBlockState(), "level", 10));
    l.setBlock(mark, Blocks.LODESTONE.defaultBlockState(), Block.UPDATE_CLIENTS);
  }
}
