package br.noctis;

import static br.noctis.Noctis.*;

import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.*;
import net.minecraft.server.level.ServerPlayer;

final class Herald {
  static void queue(ServerPlayer p, int id) {
    put(p, "proclamation", id);
    data(p).putLong("proclaimAt", now(p) + 12);
  }

  static void tick(ServerPlayer p) {
    int id = get(p, "proclamation");
    if (id <= 0 || now(p) < data(p).getLongOr("proclaimAt", 0)) return;
    put(p, "proclamation", 0);
    int f = get(p, "path");
    if (f == 0 || (id < 4 ? id != f : id - 4 != Bloodline.line(p))) return;
    var oath = id < 4 ? null : Bloodline.LINES[id - 4];
    Component title =
        oath == null ? T.tr(new String[] {"", T.n("Night Falls"), T.n("Moonrise"), T.n("First Light")}[f]) : oath.title();
    Component sub =
        oath == null
            ? T.tr(new String[] {
                  "",
                  T.n("You are a creature of the night."),
                  T.n("You are a beast of the moon."),
                  T.n("You are a hunter of the night.")
                }
                [f])
            : T.tr("Your oath is sealed.");
    int tint = oath == null ? new int[] {0, 0xff4859, 0x81deff, 0xffc863}[f] : oath.hue();
    p.connection.send(new ClientboundSetTitlesAnimationPacket(12, 52, 20));
    p.connection.send(
        new ClientboundSetSubtitleTextPacket(sub.copy().withColor(0xffe1bc)));
    p.connection.send(new ClientboundSetTitleTextPacket(title.copy().withColor(tint)));
  }
}
