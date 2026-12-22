package br.noctis;

import static br.noctis.Noctis.*;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.Filterable;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.WrittenBookContent;
import net.minecraft.world.level.block.entity.LecternBlockEntity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * What lives in the Hall of Oaths, all of it driven by the plan and only where a player is: residents and manifestations are made
 * when somebody comes near a domain and taken away when the last one leaves, each domain keeps its own particles and sounds, answers
 * the first approach to its altar and celebrates an oath. The lore lecterns are written here too.
 */
final class HallLife {
  private HallLife() {}

  /** How far outside a domain its life is still kept up (one can look in from the wing). */
  private static final double NEAR = 18, FAR = 30;
  private static final int APPROACH_AGAIN = 1600;

  private record Delayed(long at, HallPlan.Emitter e) {}

  private static final Map<String, Long> APPROACHED = new HashMap<>();
  private static final List<Delayed> LATER = new ArrayList<>();

  static void init() {
    var bus = NeoForge.EVENT_BUS;
    bus.addListener(ServerTickEvent.Post.class, Perf.w("HallLife.tick", HallLife::tick));
    bus.addListener((ServerStoppedEvent e) -> {
      APPROACHED.clear();
      LATER.clear();
    });
  }

  private static void tick(ServerTickEvent.Post e) {
    var hall = e.getServer().getLevel(Hall.KEY);
    if (hall == null || hall.players().isEmpty() && LATER.isEmpty()) {
      return;
    }
    long now = hall.getGameTime();
    var plan = HallPlan.get(e.getServer());
    for (var it = LATER.iterator(); it.hasNext(); ) {
      var d = it.next();
      if (now < d.at) continue;
      it.remove();
      burst(hall, d.e);
    }
    var visitors = hall.players().stream().filter(Hall::inHall).toList();
    if (visitors.isEmpty()) return;
    ambient(hall, plan.emitters(), plan.sounds(), visitors, now);
    for (var d : plan.domains().values()) {
      var near = visitors.stream().filter(p -> d.within(p.getX(), p.getZ(), NEAR)).toList();
      if (now % 20 == 7) {
        if (!near.isEmpty()) populate(hall, d);
        else if (visitors.stream().noneMatch(p -> d.within(p.getX(), p.getZ(), FAR))) clear(hall, d);
      }
      if (near.isEmpty()) continue;
      ambient(hall, d.emitters(), d.sounds(), near, now);
      if (now % 10 == 3) for (var p : near) approach(hall, d, p, now);
    }
    if (now % 100 == 41) books(hall);
  }

  // ------------------------------------------------------------------ residents

  private static AABB box(HallPlan.Domain d) {
    var b = d.bounds();
    return new AABB(b[0] - 1, Hall.FLOOR - 16, b[1] - 1, b[2] + 2, Hall.FLOOR + 48, b[3] + 2);
  }

  /** Makes the domain's manifestation and residents, unless they are there. */
  static void populate(ServerLevel l, HallPlan.Domain d) {
    var centre = d.altar();
    if (!l.areEntitiesLoaded(net.minecraft.world.level.ChunkPos.pack(centre))) return;
    if (l.getEntitiesOfClass(Hall.Manifest.class, box(d), m -> m.line() == d.line()).isEmpty())
      Hall.manifest(l, d.manifest().x, d.manifest().y, d.manifest().z, d.line(), d.manifestYaw());
    if (!l.getEntitiesOfClass(HallDweller.class, box(d)).isEmpty()) return;
    for (var r : d.residents()) {
      var m = Hall.DWELLER.get().create(l, EntitySpawnReason.TRIGGERED);
      if (m == null) return;
      m.settle(r);
      l.addFreshEntity(m);
    }
  }

  private static void clear(ServerLevel l, HallPlan.Domain d) {
    for (var m : l.getEntitiesOfClass(HallDweller.class, box(d))) m.discard();
    for (var m : l.getEntitiesOfClass(Hall.Manifest.class, box(d))) m.discard();
  }

  // ------------------------------------------------------------------ air, sound and reactions

  private static void ambient(ServerLevel l, List<HallPlan.Emitter> particles, List<HallPlan.Emitter> sounds, List<ServerPlayer> near, long now) {
    int i = 0;
    for (var e : particles) {
      i++;
      if (e.every() <= 0 || (now + i) % e.every() != 0) continue;
      var at = e.at();
      if (e.particle().startsWith("orbit:")) {
        var parts = e.particle().split(":");
        double radius = Double.parseDouble(parts[parts.length - 1]);
        var kind = particle(e.particle().substring(6, e.particle().lastIndexOf(':')));
        if (kind == null) continue;
        for (int k = 0; k < e.count(); k++) {
          double a = now * e.speed() + k * Math.PI * 2 / e.count();
          for (var p : near) l.sendParticles(p, kind, false, false, at.x + Math.cos(a) * radius, at.y, at.z + Math.sin(a) * radius, 1, 0, 0, 0, 0);
        }
        continue;
      }
      var kind = particle(e.particle());
      if (kind == null) continue;
      for (var p : near) l.sendParticles(p, kind, false, false, at.x, at.y, at.z, e.count(), e.spread().x / 2, e.spread().y / 2, e.spread().z / 2, e.speed());
    }
    for (var e : sounds) {
      i++;
      if (e.every() > 0 && (now + i * 13L) % e.every() == 0) sound(l, e);
    }
  }

  private static final Map<String, ParticleOptions> PARTICLES = new HashMap<>();

  /** "snowflake", "dust:rrggbb" or "dust:rrggbb:size"; null for an id the game does not have. */
  static ParticleOptions particle(String spec) {
    return PARTICLES.computeIfAbsent(spec, s -> {
      if (s.startsWith("dust:")) {
        var parts = s.split(":");
        return new DustParticleOptions(Integer.parseInt(parts[1], 16), parts.length > 2 ? Float.parseFloat(parts[2]) : 1f);
      }
      var found = BuiltInRegistries.PARTICLE_TYPE.getValue(Identifier.parse(s));
      return found instanceof SimpleParticleType simple && BuiltInRegistries.PARTICLE_TYPE.containsKey(Identifier.parse(s)) ? simple : null;
    });
  }

  private static void sound(ServerLevel l, HallPlan.Emitter e) {
    l.playSound(null, e.at().x, e.at().y, e.at().z, SoundEvent.createVariableRangeEvent(Identifier.parse(e.sound())), SoundSource.AMBIENT, e.volume(), e.pitch());
  }

  private static void burst(ServerLevel l, HallPlan.Emitter e) {
    if (!e.sound().isEmpty()) sound(l, e);
    var kind = e.particle().isEmpty() ? null : particle(e.particle());
    if (kind != null && e.count() > 0) l.sendParticles(kind, e.at().x, e.at().y, e.at().z, e.count(), e.spread().x / 2, e.spread().y / 2, e.spread().z / 2, e.speed());
  }

  private static void play(ServerLevel l, List<HallPlan.Emitter> list) {
    for (var e : list) {
      if (e.every() > 0) LATER.add(new Delayed(l.getGameTime() + e.every(), e));
      else burst(l, e);
    }
  }

  private static void approach(ServerLevel l, HallPlan.Domain d, ServerPlayer p, long now) {
    var altar = Vec3.atCenterOf(d.altar());
    // the upper altars stand right over the lower ones: the welcome only answers on the same floor
    if (p.distanceToSqr(altar) > 6 * 6 || Math.abs(p.getY() - altar.y) > 3) return;
    String key = p.getUUID() + "/" + d.line();
    Long last = APPROACHED.get(key);
    APPROACHED.put(key, now);
    // the welcome is for arriving: it comes again only after a long absence
    if (last != null && now - last < APPROACH_AGAIN) return;
    play(l, d.approach());
    p.sendOverlayMessage(welcome(d.line(), get(p, "path") == Bloodline.pact(d.line())));
  }

  /** The domain answers an oath. */
  static void swear(ServerPlayer p, int line) {
    var l = (ServerLevel) p.level();
    var d = HallPlan.get(l.getServer()).domains().get(line);
    if (d != null) play(l, d.swear());
  }

  /** What a domain says to whoever comes up to its altar. */
  static Component welcome(int line, boolean yours) {
    var words = switch (Bloodline.LINES[line].id()) {
      case "vesper" -> T.tr("§cThe candles lean toward you. House Vesper has laid a place at its table.");
      case "strigoi" -> T.tr("§2Wings stir overhead. Something in the dark has caught your scent.");
      case "lilin" -> T.tr("§5The circle drinks the light. Every drop in the pool turns to read you.");
      case "draugr" -> T.tr("§7Heads turn in their boxes. The Host stands to attention.");
      case "frost" -> T.tr("§bThe wind off the fangs bites. Show the winter that you can bear it.");
      case "moonhowl" -> T.tr("§fThe moon fills the gate, and the circle makes room for one more.");
      case "bloodmaw" -> T.tr("§4The drums quicken. Somebody in the pit wants to see your teeth.");
      case "thornhide" -> T.tr("§aThe old heart beats under the roots. The grove is listening.");
      case "bjorn" -> T.tr("§6A horn sounds down the long hall. A guest has come to the fire.");
      case "dawn" -> T.tr("§eLight breaks across the chancel. The Order asks what you will burn for.");
      case "gunwarden" -> T.tr("§6A lock clicks on the tower. The Wardens have you in their sights.");
      case "arcanum" -> T.tr("§3The orrery quickens. Somewhere a page turns to your name.");
      default -> T.tr("§8The clock does not strike. You were seen long before you arrived.");
    };
    return yours ? words : words.copy().append(" ").append(T.tr("§8(Not your pact.)"));
  }

  // ------------------------------------------------------------------ lore

  /** Puts a book on every lectern that lacks one. Loaded lecterns only. */
  static void books(ServerLevel l) {
    for (var lectern : HallPlan.get(l.getServer()).lecterns()) {
      if (!l.hasChunkAt(lectern.pos()) || !(l.getBlockEntity(lectern.pos()) instanceof LecternBlockEntity be) || be.hasBook()) continue;
      be.setBook(book(lectern.book()));
      be.setChanged();
      l.sendBlockUpdated(lectern.pos(), be.getBlockState(), be.getBlockState(), 2);
    }
  }

  static ItemStack book(String id) {
    var stack = new ItemStack(Items.WRITTEN_BOOK);
    var pages = pages(id).stream().map(Filterable::<Component>passThrough).toList();
    stack.set(net.minecraft.core.component.DataComponents.WRITTEN_BOOK_CONTENT, new WrittenBookContent(Filterable.passThrough("The Hall of Oaths"), "The Compact", 0, pages, true));
    return stack;
  }

  private static List<Component> pages(String id) {
    return switch (id) {
      case "compact" -> List.of(
          T.tr("§lThe Compact§r\n\nThirteen who had suffered the curses and kept their minds built this Hall between worlds. Each pressed a Tessera of their own blood-glass into the ring above the crossing."),
          T.tr("Vampires keep the western wing, wolves the northern, hunters the eastern. Walk up to the altar of one oath and use it: its Elder will answer. An oath is sworn once."));
      case "vampire" -> List.of(T.tr("§lThe Western Wing§r\n\nFour houses of the Blood: the ballroom of Vesper, the warren of the Strigoi, the tower of the Lilin, the barrow of the Draugr. A rule for hunger binds them all."));
      case "werewolf" -> List.of(T.tr("§lThe Northern Wing§r\n\nFive packs: Frostfang on the ice, Moonhowl under the open moon, Bloodmaw in the pit, Thornhide in the living grove, and at the far end the mead hall of Bjornheim. A rule for the moon binds them."));
      case "hunter" -> List.of(T.tr("§lThe Eastern Wing§r\n\nFour orders that answer the night: the chapel of the Dawn, the fort of the Gunwardens, the orrery of the Arcanum, the alley of the Nightblades. A rule for zeal binds them."));
      case "vesper" -> List.of(T.tr("§lHouse Vesper§r\n\nBlood is breeding. Dinner is at eight and has been for nine hundred years. No guest is eaten at the table."), T.tr("The Countess is looking for one of her blood strong enough to stop being afraid of her."));
      case "strigoi" -> List.of(T.tr("§lThe Warren§r\n\nWe were here first. Before the manors and their manners there was the dark under the graveyard, and it has not moved."), T.tr("Somewhere down here a living hand still leaves a heel of bread on the step."));
      case "lilin" -> List.of(T.tr("§lThe Coven§r\n\nEvery drop is a word. We keep the pool full and the shelves in order, and we are still writing one sentence."), T.tr("Mind the circle. It reads back."));
      case "draugr" -> List.of(T.tr("§lThe Muster§r\n\nDeath did not take. Every one of the Host stands where they fell, and none of them has been dismissed."), T.tr("The sword behind the altar has not been drawn. Do not offer to."));
      case "frost" -> List.of(T.tr("§lThe Winter Camp§r\n\nThe winter remembers. Share the pot, mend the tent, and never insult a cousin you cannot outrun."));
      case "moonhowl" -> List.of(T.tr("§lThe Circle§r\n\nNever alone. We sleep in the open so the moon can count us."), T.tr("If one of us is missing at the howl, all of us go looking."));
      case "bloodmaw" -> List.of(T.tr("§lThe Pit§r\n\nFeed the hunger. Argue with words for as long as you like, and then come down the stair."));
      case "thornhide" -> List.of(T.tr("§lThe Grove§r\n\nThe root holds. Something is planted wherever people were killed, and it is tended."), T.tr("Do not pick anything by the brook without asking."));
      case "bjorn" -> List.of(T.tr("§lBjornheim§r\n\nThe fire is for whoever is cold. The boards are for whoever can hold their horn. The prow is for those who sailed first."));
      case "dawn" -> List.of(T.tr("§lThe Order§r\n\nLight does not bargain. Knights read every sentence twice before they carry it out."));
      case "gunwarden" -> List.of(T.tr("§lThe Watch§r\n\nSilver speaks once. Wait for the right thing, and then take one shot."), T.tr("Somebody keeps wildflowers on the tower sill. There are claw marks under them."));
      case "arcanum" -> List.of(T.tr("§lThe Observatory§r\n\nName it, and it kneels. The orrery counts thirteen bodies, and we have named twelve."));
      default -> List.of(T.tr("§lThe Alley§r\n\nUnseen. Unheard. Done. Pass the potatoes, and decide whether the world is better with the man beside you in it."));
    };
  }
}
