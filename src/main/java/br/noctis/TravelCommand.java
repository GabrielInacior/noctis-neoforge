package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import com.mojang.brigadier.CommandDispatcher;
import java.util.Set;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Operator shortcuts to the mod's dimensions: {@code /noctis gehena}, {@code /noctis threshold} (alias {@code limiar}),
 * each with an optional player. They put the player on a safe, dry surface spot and remember where they came from so
 * {@code /noctis return} still brings them home.
 */
final class TravelCommand {
  private TravelCommand() {}

  /** Rings of eight sample points around the start, 12 blocks apart, up to about 500 blocks out. */
  private static final int RINGS = 40, STEP = 12;

  static void register(CommandDispatcher<CommandSourceStack> d) {
    java.util.function.Predicate<CommandSourceStack> op = Commands.hasPermission(Commands.LEVEL_GAMEMASTERS);
    var root = literal("noctis");
    root.then(node("gehena", Gehena.KEY, T.n("Gehena")).requires(op));
    root.then(node("threshold", Noctis.REALM, T.n("the Threshold")).requires(op));
    root.then(node("limiar", Noctis.REALM, T.n("the Threshold")).requires(op));
    d.register(root);
  }

  private static com.mojang.brigadier.builder.LiteralArgumentBuilder<CommandSourceStack> node(String name, ResourceKey<Level> key, String label) {
    return literal(name)
        .executes(c -> go(c.getSource(), c.getSource().getPlayerOrException(), key, label))
        .then(argument("player", EntityArgument.player()).executes(c -> go(c.getSource(), EntityArgument.getPlayer(c, "player"), key, label)));
  }

  private static int go(CommandSourceStack src, ServerPlayer p, ResourceKey<Level> key, String label) {
    var dest = src.getServer().getLevel(key);
    if (dest == null) {
      src.sendFailure(T.tr("%s is not loaded in this world.", T.tr(label)));
      return 0;
    }
    var from = p.level();
    if (from.dimension() == key) {
      src.sendFailure(T.tr("%s is already in that dimension.", p.getName().getString()));
      return 0;
    }
    int sx = p.getBlockX(), sz = p.getBlockZ();
    BlockPos spot = null;
    search:
    for (int ring = 0; ring <= RINGS && spot == null; ring++) {
      int points = ring == 0 ? 1 : 8;
      for (int k = 0; k < points; k++) {
        double a = k * Math.PI * 2 / points;
        int x = sx + (int) Math.round(Math.cos(a) * ring * STEP), z = sz + (int) Math.round(Math.sin(a) * ring * STEP);
        dest.getChunk(x >> 4, z >> 4);
        BlockPos b = dest.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING, new BlockPos(x, 0, z));
        var floor = dest.getBlockState(b.below());
        if (!dest.getWorldBorder().isWithinBounds(b)
            || !floor.isSolidRender()
            || !floor.getFluidState().isEmpty()
            || !dest.isEmptyBlock(b)
            || !dest.isEmptyBlock(b.above())
            || !dest.isEmptyBlock(b.above(2))) continue;
        spot = b;
        break search;
      }
    }
    if (spot == null) {
      src.sendFailure(T.tr("No safe ground found near %s in %s.", p.getName().getString(), T.tr(label)));
      return 0;
    }
    // Remember the way home for /noctis return: the Overworld position is what both routes read.
    if (from.dimension() == Level.OVERWORLD) {
      if (key == Gehena.KEY) {
        Noctis.put(p, "gateX", sx);
        Noctis.put(p, "gateZ", sz);
      } else {
        Noctis.put(p, "x", sx);
        Noctis.put(p, "z", sz);
      }
    }
    p.stopRiding();
    p.setDeltaMovement(0, 0, 0);
    p.fallDistance = 0;
    if (!p.teleportTo(dest, spot.getX() + .5, spot.getY(), spot.getZ() + .5, Set.of(), p.getYRot(), p.getXRot(), true)) {
      src.sendFailure(T.tr("Something holds %s in place. Try again in a moment.", p.getName().getString()));
      return 0;
    }
    Noctis.buff(p, MobEffects.SLOW_FALLING, 100, 0);
    final BlockPos landed = spot;
    src.sendSuccess(() -> T.tr("Sent %s to %s at %s, %s, %s.", p.getName().getString(), T.tr(label), landed.getX(), landed.getY(), landed.getZ()), true);
    return 1;
  }
}
