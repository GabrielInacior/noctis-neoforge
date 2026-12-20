package br.noctis;

import static net.minecraft.commands.Commands.argument;
import static net.minecraft.commands.Commands.literal;

import br.noctis.WorldBrain.Cause;
import br.noctis.WorldBrain.Rel;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerLevel;

/**
 * {@code /noctis world ...}: the debug window onto the world brain (docs/FACTION_AI.md section 8). Needs permission
 * level 2. Every line is a translatable Component; the map and numbers are plain text.
 */
final class WorldCommand {
  private WorldCommand() {}

  /** One letter per faction on the map, in {@link Denizens#FACTIONS} order. */
  static final String LETTERS = "VFDTPCANB";

  static void register(CommandDispatcher<CommandSourceStack> d) {
    var ids = new ArrayList<String>();
    for (var f : Denizens.FACTIONS) ids.add(f.id());
    d.register(
        literal("noctis")
            .then(
                literal("world")
                    .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                    .executes(c -> status(c.getSource()))
                    .then(literal("status").executes(c -> status(c.getSource())))
                    .then(literal("regions").executes(c -> regions(c.getSource())))
                    .then(literal("settlements").executes(c -> settlements(c.getSource())))
                    .then(literal("events").executes(c -> events(c.getSource())))
                    .then(literal("npcs").executes(c -> npcs(c.getSource())))
                    .then(literal("calm").executes(c -> calm(c.getSource())))
                    .then(RaidCommand.node(ids))
                    .then(
                        literal("alarm")
                            .executes(c -> alarm(c.getSource(), "crime"))
                            .then(
                                argument("kind", StringArgumentType.word())
                                    .suggests((c, b) -> SharedSuggestionProvider.suggest(java.util.Arrays.stream(NpcBrain.Alarm.values()).map(k -> k.name().toLowerCase(Locale.ROOT)).toList(), b))
                                    .executes(c -> alarm(c.getSource(), StringArgumentType.getString(c, "kind")))))
                    .then(
                        literal("standing")
                            .then(
                                argument("player", EntityArgument.player())
                                    .executes(c -> standing(c.getSource(), EntityArgument.getPlayer(c, "player")))))
                    .then(
                        literal("grudge")
                            .then(
                                argument("faction", StringArgumentType.word())
                                    .suggests((c, b) -> SharedSuggestionProvider.suggest(ids, b))
                                    .then(
                                        argument("value", IntegerArgumentType.integer(0, 100))
                                            .executes(
                                                c ->
                                                    grudge(
                                                        c.getSource(),
                                                        c.getSource().getPlayerOrException(),
                                                        StringArgumentType.getString(c, "faction"),
                                                        IntegerArgumentType.getInteger(c, "value")))
                                            .then(
                                                argument("player", EntityArgument.player())
                                                    .executes(
                                                        c ->
                                                            grudge(
                                                                c.getSource(),
                                                                EntityArgument.getPlayer(c, "player"),
                                                                StringArgumentType.getString(c, "faction"),
                                                                IntegerArgumentType.getInteger(c, "value")))))))
                    .then(literal("reset").executes(c -> reset(c.getSource())))));
    // the living world: economy, relations, wars, parties, director, chronicle, whispers, simulate, cost (RealmCommand)
    var world = literal("world").requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS));
    for (var n : RealmCommand.nodes(ids)) world.then(n);
    d.register(literal("noctis").then(world));
  }

  // ------------------------------------------------------------------ helpers

  private static void say(CommandSourceStack src, Component c) {
    src.sendSuccess(() -> c, false);
  }

  static Component faction(int f) {
    return f >= 0 && f < WorldBrain.F ? Denizens.FACTIONS[f].title() : T.tr("nobody");
  }

  static String ago(long ticks) {
    long s = Math.max(0, ticks) / 20;
    return s < 90 ? s + "s" : s < 5400 ? s / 60 + "m" : s < 172800 ? s / 3600 + "h" : s / 86400 + "d";
  }

  private static String fmt(double ms) {
    return String.format(Locale.ROOT, "%.4f", ms);
  }

  private static Component joined(java.util.List<? extends Component> parts) {
    MutableComponent out = Component.empty();
    for (int i = 0; i < parts.size(); i++) {
      if (i > 0) out.append(", ");
      out.append(parts.get(i));
    }
    return out;
  }

  private static ServerLevel levelOf(CommandSourceStack src) {
    return src.getLevel();
  }

  // ------------------------------------------------------------------ status

  static int status(CommandSourceStack src) {
    var level = levelOf(src);
    var b = WorldBrain.get(level);
    long now = level.getGameTime();
    int[] sites = new int[WorldBrain.F], owned = new int[WorldBrain.F];
    for (var s : b.settlements.values()) sites[s.faction]++;
    for (var r : b.regions.values()) if (r.owner >= 0) owned[r.owner]++;
    say(src, T.tr("§6Noctis world brain §7• day %s • %s settlements • %s regions • %s rumours", now / 24000, b.settlements.size(), b.regions.size(), b.rumours.size()));
    double avg = WorldBrain.statTicks == 0 ? 0 : WorldBrain.statNanos / 1e6 / WorldBrain.statTicks;
    say(src, T.tr("§7Cost: %s ms per tick on average, %s ms in the longest cycle, %s cycles in %s ticks. Discoveries waiting: %s.", fmt(avg), fmt(WorldBrain.statMaxNanos / 1e6), WorldBrain.statCycles, WorldBrain.statTicks, WorldBrain.pending()));
    for (int f = 0; f < WorldBrain.F; f++) {
      var s = b.factions[f];
      say(src, T.tr("%s §7• strength %s • %s sites • %s regions • %s", faction(f), s.strength, sites[f], owned[f], T.tr(WorldBrain.Stance.values()[s.stance].label)));
      say(src, T.tr("§8   food %s  silver %s  blood %s  steel %s  relics %s", s.food, s.silver, s.blood, s.steel, s.relics));
    }
    int[] count = new int[Rel.values().length];
    for (int a = 0; a < WorldBrain.F; a++) for (int c = a + 1; c < WorldBrain.F; c++) count[b.stateOf(a, c).ordinal()]++;
    say(src, T.tr("§6Relations §7• %s at war • %s in tension • %s neutral • %s in accord • %s allied", count[0], count[1], count[2], count[3], count[4]));
    for (int i = 0; i < 3; i++)
      for (int j = i; j < 3; j++) {
        int sum = 0, n = 0;
        for (int a = 0; a < WorldBrain.F; a++)
          for (int c = a + 1; c < WorldBrain.F; c++)
            if ((WorldBrain.bloc(a) == i && WorldBrain.bloc(c) == j) || (WorldBrain.bloc(a) == j && WorldBrain.bloc(c) == i)) {
              sum += b.relation(a, c);
              n++;
            }
        if (n == 0) continue;
        int mean = Math.round(sum / (float) n);
        var rel = T.tr(WorldBrain.state(mean).label);
        if (i == j) say(src, T.tr("§7%s among themselves: %s (%s)", T.tr(WorldBrain.BLOC_NAME[i]), mean, rel));
        else say(src, T.tr("§7%s and %s: %s (%s)", T.tr(WorldBrain.BLOC_NAME[i]), T.tr(WorldBrain.BLOC_NAME[j]), mean, rel));
      }
    return 1;
  }

  // ------------------------------------------------------------------ regions

  static int regions(CommandSourceStack src) {
    var level = levelOf(src);
    var b = WorldBrain.get(level);
    var dimId = level.dimension().identifier();
    int dim = b.dimIfKnown(dimId);
    int px = (int) Math.floor(src.getPosition().x), pz = (int) Math.floor(src.getPosition().z);
    int cx = px >> WorldBrain.CELL_SHIFT, cz = pz >> WorldBrain.CELL_SHIFT;
    Set<Long> hasSettlement = new HashSet<>();
    for (var s : b.settlements.values()) if (s.dim == dim) hasSettlement.add(WorldBrain.key(dim, s.cx(), s.cz()));
    say(src, T.tr("§6Territories §7• each cell is 64 x 64 blocks, north is up, @ is you"));
    for (int dz = -7; dz <= 7; dz++) {
      MutableComponent row = Component.empty();
      for (int dx = -7; dx <= 7; dx++) {
        int rx = cx + dx, rz = cz + dz;
        var r = dim < 0 ? null : b.region(dim, rx, rz, false);
        String ch;
        ChatFormatting color;
        boolean bold = false;
        if (dx == 0 && dz == 0) {
          ch = "@";
          color = ChatFormatting.WHITE;
          bold = true;
        } else if (r == null) {
          ch = ".";
          color = ChatFormatting.DARK_GRAY;
        } else if (r.owner >= 0) {
          char l = LETTERS.charAt(r.owner);
          ch = String.valueOf(r.contested ? Character.toLowerCase(l) : l);
          color = ChatFormatting.getByCode(Denizens.FACTIONS[r.owner].color().charAt(1));
          bold = hasSettlement.contains(r.key);
        } else if (r.top() >= 0) {
          ch = "+";
          color = ChatFormatting.getByCode(Denizens.FACTIONS[r.top()].color().charAt(1));
        } else {
          ch = "·";
          color = ChatFormatting.GRAY;
        }
        var cell = Component.literal(ch + " ").withStyle(color);
        row.append(bold ? cell.withStyle(ChatFormatting.BOLD) : cell);
      }
      say(src, row);
    }
    say(src, T.tr("§7Capital letters own a cell, small letters are contested, bold marks a settlement, + is influence not yet claimed, · is nobody's, . is unknown."));
    MutableComponent key = Component.empty();
    for (int f = 0; f < WorldBrain.F; f++) {
      if (f > 0) key.append(" ");
      key.append(Component.literal(LETTERS.charAt(f) + " ").withStyle(ChatFormatting.getByCode(Denizens.FACTIONS[f].color().charAt(1))));
      key.append(Denizens.FACTIONS[f].title());
    }
    say(src, key);
    var here = dim < 0 ? null : b.region(dim, cx, cz, false);
    say(src, T.tr("§7You stand in the region at %s, %s: owner %s%s", cx * WorldBrain.CELL, cz * WorldBrain.CELL, here == null ? faction(-1) : faction(here.owner), here != null && here.contested ? T.tr(" (contested)") : Component.empty()));
    if (here != null) {
      var parts = new ArrayList<Component>();
      var order = new ArrayList<Integer>();
      for (int f = 0; f < WorldBrain.F; f++) if (here.inf[f] > 0) order.add(f);
      order.sort((x, y) -> here.inf[y] - here.inf[x]);
      for (int i = 0; i < Math.min(4, order.size()); i++) parts.add(T.tr("%s %s", faction(order.get(i)), here.inf[order.get(i)]));
      say(src, parts.isEmpty() ? T.tr("§7No faction has any influence here.") : T.tr("§7Influence: %s", joined(parts)));
    }
    long now = level.getGameTime();
    int shown = 0;
    for (var it = b.history.descendingIterator(); it.hasNext() && shown < 4; shown++) {
      var ch = it.next();
      say(src, T.tr("§8%s ago §7• region at %s, %s: %s to %s", ago(now - ch.time()), ch.rx() * WorldBrain.CELL, ch.rz() * WorldBrain.CELL, faction(ch.from()), faction(ch.to())));
    }
    return 1;
  }

  // ------------------------------------------------------------------ settlements

  static int settlements(CommandSourceStack src) {
    var level = levelOf(src);
    var b = WorldBrain.get(level);
    int dim = b.dimIfKnown(level.dimension().identifier());
    double px = src.getPosition().x, pz = src.getPosition().z;
    var list = new ArrayList<>(b.settlements.values());
    list.sort(
        (x, y) -> {
          boolean hx = x.dim == dim, hy = y.dim == dim;
          if (hx != hy) return hx ? -1 : 1;
          return Double.compare(Math.hypot(x.x - px, x.z - pz), Math.hypot(y.x - px, y.z - pz));
        });
    say(src, T.tr("§6Settlements §7• %s known, nearest first", list.size()));
    for (int i = 0; i < Math.min(12, list.size()); i++) {
      var s = list.get(i);
      var state = T.tr(s.state().label);
      var name = T.tr(WorldBrain.siteName(s.site));
      if (s.dim == dim)
        say(src, T.tr("%s §7• %s • tier %s • %s • %s blocks away at %s, %s", faction(s.faction), name, s.tier, state, (int) Math.hypot(s.x - px, s.z - pz), s.x, s.z));
      else say(src, T.tr("%s §7• %s • tier %s • %s • in %s", faction(s.faction), name, s.tier, state, b.dimName(s.dim)));
    }
    if (list.size() > 12) say(src, T.tr("§8... and %s more.", list.size() - 12));
    return list.size();
  }

  // ------------------------------------------------------------------ events

  /** One ledger entry as a sentence. */
  static Component describe(WorldBrain.LogEntry e) {
    var a = faction(e.a());
    var c = faction(e.b());
    return switch (e.kind()) {
      case SETTLEMENT -> T.tr("%s settlement known: %s (tier %s)", a, T.tr(WorldBrain.siteName(e.text())), e.value());
      case LOSS -> T.tr("%s loses its hold on the region at %s, %s", a, e.x(), e.z());
      case FLIP -> T.tr("%s takes the region at %s, %s from %s", a, e.x(), e.z(), c);
      case RELATION -> T.tr("%s and %s are now in %s", a, c, T.tr(Rel.values()[Math.clamp(e.value(), 0, 4)].label));
      case RUNG -> T.tr("%s toward %s: rung %s, %s", e.text().isEmpty() ? "?" : e.text(), a, e.value(), T.tr(WorldBrain.RUNG_NAME[Math.clamp(e.value(), 0, 7)]));
      case GRUDGE -> T.tr("Debug: grudge of %s toward %s set to %s", e.text().isEmpty() ? "?" : e.text(), a, e.value());
      case RAID ->
          e.value() == 0
              ? T.tr("%s plans a raid on %s at %s, %s", a, e.text().isEmpty() ? "?" : e.text(), e.x(), e.z())
              : T.tr("Raid of %s on %s at %s, %s: %s", a, e.text().isEmpty() ? "?" : e.text(), e.x(), e.z(), T.tr(Raids.Outcome.of(e.value()).label));
      case NOTE -> Component.literal(e.text());
    };
  }

  static int events(CommandSourceStack src) {
    var level = levelOf(src);
    var b = WorldBrain.get(level);
    long now = level.getGameTime();
    say(src, T.tr("§6Recent events §7• %s on record", b.ledger.size()));
    int shown = 0;
    for (var it = b.ledger.descendingIterator(); it.hasNext() && shown < 12; shown++) {
      var e = it.next();
      say(src, Component.literal("§8" + ago(now - e.time()) + " §7").append(describe(e)));
    }
    if (shown == 0) say(src, T.tr("§7Nothing has happened yet."));
    say(src, T.tr("§6Rumours §7• %s abroad", b.rumours.size()));
    shown = 0;
    for (var it = b.rumours.descendingIterator(); it.hasNext() && shown < 3; shown++) {
      var r = it.next();
      say(src, T.tr("§8%s ago §7• %s: %s (severity %s) near %s, %s", ago(now - r.time()), T.tr(r.kind().label), r.subject(), r.severity(), r.x(), r.z()));
    }
    return shown;
  }

  // ------------------------------------------------------------------ residents and alarms

  static int npcs(CommandSourceStack src) {
    var level = levelOf(src);
    var b = WorldBrain.get(level);
    long now = level.getGameTime();
    int[] slots = new int[NpcBrain.Slot.values().length];
    int folk = 0, guards = 0;
    for (var g : NpcBrain.GROUPS.values()) {
      guards += g.guards.size();
      for (var d : g.folk) {
        folk++;
        slots[d.mind.slot.ordinal()]++;
      }
    }
    say(src, T.tr("§6Residents §7• %s residents • %s guards • %s settlements with bodies • %s alarms raised • %s pack calls • %s hunters sent", folk, guards, NpcBrain.GROUPS.size(), NpcBrain.statAlarms, NpcBrain.statPackCalls, Ladder.statHunters));
    say(src, T.tr("§7Cost: %s ms per tick on average, %s ms in the longest step, %s steps in %s ticks.", fmt(NpcBrain.averageMs()), fmt(NpcBrain.statMaxNanos / 1e6), NpcBrain.statThinks, NpcBrain.statTicks));
    var parts = new ArrayList<Component>();
    for (var s : NpcBrain.Slot.values()) if (slots[s.ordinal()] > 0) parts.add(T.tr("%s %s", slots[s.ordinal()], T.tr(s.label)));
    if (!parts.isEmpty()) say(src, T.tr("§7Doing: %s", joined(parts)));
    int shown = 0;
    for (var s : b.settlements.values()) {
      if (s.alertKind < 0 || now >= s.alertUntil) continue;
      shown++;
      say(src, T.tr("%s §7• %s alarm at %s, %s • %s seconds left", faction(s.faction), T.tr(NpcBrain.Alarm.of(s.alertKind).label), s.alertX, s.alertZ, (s.alertUntil - now) / 20));
    }
    if (shown == 0) say(src, T.tr("§7No settlement is on alert."));
    return folk;
  }

  static int alarm(CommandSourceStack src, String kind) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
    var level = levelOf(src);
    var p = src.getPlayerOrException();
    NpcBrain.Alarm k = null;
    for (var a : NpcBrain.Alarm.values()) if (a.name().equalsIgnoreCase(kind)) k = a;
    if (k == null) {
      src.sendFailure(T.tr("Unknown alarm %s. Try pack, monster, beast, crime or raid.", kind));
      return 0;
    }
    var s = WorldBrain.get(level).within(level.dimension().identifier(), p.getBlockX(), p.getBlockZ(), 24, -1);
    if (s == null) {
      src.sendFailure(T.tr("No settlement is near enough to ring an alarm."));
      return 0;
    }
    NpcBrain.raise(level, s, k, p.blockPosition(), p.getUUID(), level.getGameTime());
    say(src, T.tr("§7Alarm raised at %s.", T.tr(WorldBrain.siteName(s.site))));
    return 1;
  }

  static int calm(CommandSourceStack src) {
    var level = levelOf(src);
    int n = 0;
    for (var s : WorldBrain.get(level).settlements.values())
      if (s.alertKind >= 0) {
        s.alertKind = -1;
        s.alertUntil = 0;
        s.alertWho = null;
        n++;
      }
    say(src, T.tr("§7%s alarms stood down.", n));
    return n;
  }

  // ------------------------------------------------------------------ standing

  static int standing(CommandSourceStack src, net.minecraft.server.level.ServerPlayer p) {
    var b = WorldBrain.get(levelOf(src));
    var file = b.file(p.getUUID(), false);
    say(src, T.tr("§6Standing of %s", p.getDisplayName()));
    int lines = 0;
    for (int f = 0; f < WorldBrain.F; f++) {
      if (file == null) break;
      var causes = b.causes(p.getUUID(), f);
      if (file.esteem[f] == 0 && file.grudge[f] == 0 && causes.isEmpty()) continue;
      lines++;
      say(src, T.tr("%s §7• esteem %s • grudge %s • %s", faction(f), file.esteem[f], file.grudge[f], T.tr(WorldBrain.RUNG_NAME[WorldBrain.rungOf(file.grudge[f])])));
      if (WorldBrain.rungOf(file.grudge[f]) >= 4) say(src, T.tr("§8   bounty %s silver • raid pressure %s", Ladder.bounty(file.grudge[f]), b.raidPressure(p.getUUID(), f)));
      if (!causes.isEmpty()) {
        var parts = new ArrayList<Component>();
        for (var c : causes) parts.add(T.tr("%s (%s)", T.tr(c.kind().label), c.severity()));
        say(src, T.tr("§8   because: %s", joined(parts)));
      }
    }
    if (lines == 0) say(src, T.tr("§7No faction has anything for or against this player yet."));
    return lines;
  }

  static int grudge(CommandSourceStack src, net.minecraft.server.level.ServerPlayer p, String faction, int value) {
    int f = WorldBrain.factionOrNone(faction);
    if (f < 0) {
      src.sendFailure(T.tr("Unknown faction %s. Try vesper, frostfang, dawn, thorns, pale, cinder, ashen, penitent or bjorn.", faction));
      return 0;
    }
    var level = levelOf(src);
    var b = WorldBrain.get(level);
    int now = b.setGrudge(p.getUUID(), p.getPlainTextName(), f, value, level.getGameTime());
    say(src, T.tr("§7Grudge of %s toward %s is now %s (%s).", p.getDisplayName(), faction(f), now, T.tr(WorldBrain.RUNG_NAME[WorldBrain.rungOf(now)])));
    return now;
  }

  // ------------------------------------------------------------------ reset

  static int reset(CommandSourceStack src) {
    var level = levelOf(src);
    var b = WorldBrain.get(level);
    b.reset();
    Raids.book(level).reset();
    Realm.book(level).reset();
    Realm.resetStats();
    WorldBrain.clearPending();
    WorldBrain.resetStats();
    int chunks = WorldBrain.rescan(level.getServer());
    say(src, T.tr("§7The world brain was reset. %s loaded chunks around players were searched; settlements return within a few seconds.", chunks));
    return 1;
  }
}
