package br.noctis;

import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;

/** Grants the advancements under data/noctis/advancement. Their criteria are code-driven. */
final class Deeds {
  static void award(ServerPlayer p, String id) {
    var server = p.level().getServer();
    if (server == null || p.connection == null) return;
    var holder = server.getAdvancements().get(Identifier.fromNamespaceAndPath("noctis", id));
    if (holder == null) return;
    var progress = p.getAdvancements().getOrStartProgress(holder);
    if (progress.isDone()) return;
    for (String criterion : java.util.List.copyOf(holder.value().criteria().keySet()))
      p.getAdvancements().award(holder, criterion);
  }
}
