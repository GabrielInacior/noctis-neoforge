package br.noctis;

import br.noctis.NemesisData.Beat;
import br.noctis.NemesisData.Chron;
import br.noctis.NemesisData.Mem;
import br.noctis.NemesisData.Rec;
import br.noctis.NemesisData.State;
import java.util.List;
import java.util.Random;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.item.ItemStack;

/**
 * Who a Nemesis is when it fights, and what it learns (docs/NEMESIS.md, "Depth round"). Seven temperaments, each with its own way of
 * behaving that the player can read and answer: the coward runs and comes back with friends, the duelist keeps a code, the schemer poisons
 * the people around its enemy, the berserker is worse and weaker once it is hurt, the tactician sets snares, the collector takes trophies,
 * the zealot hunts one pact. The temperament is derived from the record (never stored, like the persona). What is stored is what it has
 * <i>learned</i>: a count of the kinds of blow that have hurt it (the habit), and from that, the counters it has built against them.
 *
 * <p>Fairness is a rule of this file, not a hope: a counter takes a tenth off a kind of blow per level, three levels at most; no more than
 * four levels in all, so at least three kinds of blow always go through at full strength (a counter punishes a habit, never a build); the
 * habit fades by a point a day; a player below Blood Level 10 meets no counters and below 20 only the first level; every temperament's
 * move is announced before it lands, and happens once a fight or at most every few seconds. Common side apart from the body thinking, no
 * client imports.
 */
final class NemesisArc {
  private NemesisArc() {}

  /** The kinds of blow a Nemesis learns against. Append only. */
  static final int BARE = 0, SWORD = 1, AXE = 2, BOW = 3, SILVER = 4, FIRE = 5, ARTS = 6, CLASSES = 7;
  static final String[] CLASS_NAME = {T.n("bare hands"), T.n("blades"), T.n("axes"), T.n("arrows"), T.n("silver"), T.n("fire"), T.n("arts")};
  static final int HABIT_CAP = 250, MAX_LEVEL = 3, MAX_TOTAL = 4, PER_LEVEL = 24, EVIDENCE = 8;
  static final double STEP = .10;
  static final long ADAPT_EVERY = 3 * Nemesis.DAY;
  /** Marks a body wears (Rec#marks): the brand of the ones it has killed, a cloak it took. */
  static final int BRAND = 1, CLOAK = 2;

  enum Type {
    COWARD(T.n("Coward"), T.n("Runs when it is losing, heals, and comes back with friends."), T.n("Finish it fast, or be ready for the company it brings.")),
    DUELIST(T.n("Duellist"), T.n("Keeps a code: no escorts, and it stands back from a player who is almost dead."), T.n("It will give you the one breath. Use it to mend, not to run.")),
    SCHEMER(T.n("Schemer"), T.n("Poisons the animals and allies around its enemy, and the well behind them."), T.n("Keep your allies out of reach of its hands, and watch for the vial.")),
    BERSERKER(T.n("Berserker"), T.n("Frenzied below half health: it hits harder and guards less."), T.n("Burst it through the frenzy, or back off and let it burn itself out.")),
    TACTICIAN(T.n("Tactician"), T.n("Marks the ground with snares before the first blow."), T.n("Watch the rings on the ground, and do not stand where they close.")),
    COLLECTOR(T.n("Collector"), T.n("Takes the trophies of the dead from the ones it strikes."), T.n("Kill it to get the trophy back. Do not carry what you cannot spare.")),
    ZEALOT(T.n("Zealot"), T.n("Hunts one pact above all others, and hits harder against it."), T.n("If you are of that pact, expect it, and plan the place of the meeting."));

    final String label, habit, counter;

    Type(String label, String habit, String counter) {
      this.label = label;
      this.habit = habit;
      this.counter = counter;
    }
  }

  /** Weights by pact (house, pack, order), in the order of {@link Type}. */
  private static final int[][] WEIGHT = {
    {10, 25, 25, 5, 15, 20, 5},
    {10, 15, 5, 30, 15, 10, 15},
    {5, 15, 10, 5, 25, 10, 30}
  };

  /** The temperament of a record: the same for the same record, always. */
  static Type of(Rec n) {
    long z = n.seed * 0xD1B54A32D192ED03L + n.id.getMostSignificantBits() * 0x9E3779B97F4A7C15L + 0xA7C;
    z = (z ^ (z >>> 31)) * 0xBF58476D1CE4E5B9L;
    z = (z ^ (z >>> 29)) * 0x94D049BB133111EBL;
    int[] w = WEIGHT[n.bloc()];
    int total = 0;
    for (int x : w) total += x;
    int roll = (int) Math.floorMod(z ^ (z >>> 32), (long) total);
    for (int i = 0; i < w.length; i++) if ((roll -= w[i]) < 0) return Type.values()[i];
    return Type.DUELIST;
  }

  // ------------------------------------------------------------------ what hurt it

  /** The class of a blow a player dealt. Pure: the tests give it the facts. */
  static int classify(boolean magic, boolean fire, boolean projectile, String weaponClass) {
    if (magic) return ARTS;
    if (fire) return FIRE;
    if (projectile) return BOW;
    return switch (weaponClass) {
      case "silver" -> SILVER;
      case "fire" -> FIRE;
      case "bow" -> BOW;
      case "axe" -> AXE;
      case "sword" -> SWORD;
      default -> BARE;
    };
  }

  static int classify(DamageSource src, ItemStack weapon) {
    boolean magic = src.is(DamageTypes.INDIRECT_MAGIC) || src.is(DamageTypes.MAGIC) || src.is(DamageTypes.THORNS);
    return classify(magic, src.is(DamageTypeTags.IS_FIRE), src.is(DamageTypeTags.IS_PROJECTILE), NemesisLines.weaponClass(weapon == null ? ItemStack.EMPTY : weapon));
  }

  /** It has been hurt by this kind of blow once more. */
  static void learn(Rec n, int cls) {
    if (cls < 0 || cls >= CLASSES) return;
    n.habit[cls] = Math.min(HABIT_CAP, n.habit[cls] + 1);
  }

  static int level(Rec n, int cls) {
    return n.counters >> 2 * cls & 3;
  }

  /** How deep a player's level lets a counter bite: none below 10, one level below 20, two below 35, all above. */
  static int cap(int bloodLevel) {
    return bloodLevel < 10 ? 0 : bloodLevel < 20 ? 1 : bloodLevel < 35 ? 2 : MAX_LEVEL;
  }

  /** The factor a Nemesis' counters put on a blow of a class struck by a player of a Blood Level. Never below 0.7. */
  static float resist(Rec n, int cls, int bloodLevel) {
    int lv = Math.min(level(n, cls), cap(bloodLevel));
    return (float) (1 - STEP * lv);
  }

  static int total(Rec n) {
    int t = 0;
    for (int c = 0; c < CLASSES; c++) t += level(n, c);
    return t;
  }

  /** The counters its habit asks for: a level for every 24 blows of a kind it has taken, at most three, at most four in all, and only on evidence (8 blows). */
  static int[] target(Rec n) {
    var lv = new int[CLASSES];
    for (int c = 0; c < CLASSES; c++) lv[c] = n.habit[c] < EVIDENCE ? 0 : Math.min(MAX_LEVEL, 1 + (n.habit[c] - EVIDENCE) / PER_LEVEL);
    int sum = 0;
    for (int x : lv) sum += x;
    while (sum > MAX_TOTAL) {
      int low = -1;
      for (int c = 0; c < CLASSES; c++) if (lv[c] > 0 && (low < 0 || n.habit[c] < n.habit[low])) low = c;
      lv[low]--;
      sum--;
    }
    return lv;
  }

  /** The habit fades a point a day and the counters follow it, one level at a time, three days apart. Returns the class that changed, or -1. */
  static int adapt(NemesisData d, Rec n, long now, boolean log) {
    for (int c = 0; c < CLASSES; c++) if (n.habit[c] > 0) n.habit[c]--;
    if (now - n.adaptedAt < ADAPT_EVERY) return -1;
    var want = target(n);
    for (int c = 0; c < CLASSES; c++) {
      int have = level(n, c);
      if (want[c] == have) continue;
      int next = have + (want[c] > have ? 1 : -1);
      if (next > have && total(n) >= MAX_TOTAL) continue;
      n.counters = n.counters & ~(3 << 2 * c) | next << 2 * c;
      n.adaptedAt = now;
      if (next > have) {
        Nemesis.note(n, Beat.ADAPTED, now, null, "", c);
        if (log) d.log(now, Chron.ADAPTED, n.faction, n.name, "", c);
      }
      d.setDirty();
      return c;
    }
    return -1;
  }

  static void daily(NemesisData d, List<Rec> list, long now, Random rng) {
    for (var n : list) if (n.state.seated() && n.state != State.CAPTIVE && n.turned == null) adapt(d, n, now, true);
  }

  /** Speed a Nemesis in heavy plating gives up: three levels of counters or more cost a twelfth of it. */
  static float speed(Rec n) {
    return total(n) >= 3 ? .92f : 1f;
  }

  /** The look bits for the client: the brand (15), the cloak (16) and the deepest counter, as plating (17 and 18). Packed above the trophies by {@link NemesisPersona#look}. */
  static int look(Rec n) {
    int plate = 0;
    for (int c = 0; c < CLASSES; c++) plate = Math.max(plate, level(n, c));
    int brand = n.kills > 0 || (n.marks & BRAND) != 0 ? 1 : 0, cloak = !n.lootName.isEmpty() || (n.marks & CLOAK) != 0 ? 1 : 0;
    return brand << 15 | cloak << 16 | plate << 17;
  }

  // ------------------------------------------------------------------ the temperaments in a fight

  /** The pact a zealot hunts: 1 vampire, 2 wolf, 3 hunter (the player's path). */
  static int hated(Rec n) {
    return switch (n.bloc()) {
      case 0 -> 3;
      case 1 -> 1;
      default -> Math.floorMod(n.seed >>> 7, 2) == 0 ? 1 : 2;
    };
  }

  static boolean hunts(Rec n, int path) {
    return of(n) == Type.ZEALOT && hated(n) == path;
  }

  /** The factor a temperament puts on what it deals: the zealot against its pact, the berserker in its frenzy. */
  static float outgoing(Rec n, int victimPath, boolean frenzy) {
    float k = 1;
    if (hunts(n, victimPath)) k *= 1.10f;
    if (frenzy && of(n) == Type.BERSERKER) k *= 1.20f;
    return k;
  }

  /** The factor a temperament puts on what it takes: the berserker guards less in its frenzy. */
  static float taken(Rec n, boolean frenzy) {
    return frenzy && of(n) == Type.BERSERKER ? 1.15f : 1f;
  }

  /** Called twice a second for a body that is fighting. At most one move every few seconds, each announced first. */
  static void think(ServerLevel l, Mob m, Rec n, NemesisBody.Live lv, LivingEntity target, long gt) {
    if (!(target instanceof ServerPlayer p) || !lv.engaged) return;
    float hp = m.getHealth() / m.getMaxHealth();
    switch (of(n)) {
      case COWARD -> {
        if (hp < .33f && !lv.fledArc && !RaidForces.unit(m)) {
          lv.fledArc = true;
          n.ret = true;
          Nemesis.remember(n, Mem.HUMILIATED, p.getUUID(), Nemesis.clock(Nemesis.data(l.getServer()), gt), m.blockPosition().asLong());
          NemesisBody.flee(l, m, n);
        }
      }
      case DUELIST -> {
        if (!lv.honoured && p.getHealth() / p.getMaxHealth() < .25f) {
          lv.honoured = true;
          m.setTarget(null);
          m.getNavigation().stop();
          lv.guardUntil = gt + 120;
          var line = NemesisLines.say(n, "honour", NemesisLines.Ctx.of(n, p.getPlainTextName()), p.getUUID(), new Random(gt));
          Noctis.say(p, T.tr("%s: %s", NemesisBody.title(n), line == null ? T.tr("You are hurt. Mend yourself. I will wait.") : line));
        }
      }
      case SCHEMER -> {
        if (gt >= lv.arcAt) {
          var box = p.getBoundingBox().inflate(16);
          LivingEntity victim = null;
          for (var t : l.getEntitiesOfClass(TamableAnimal.class, box, x -> x.isAlive() && x.isTame() && x.getOwner() == p)) victim = t;
          if (victim == null)
            for (var t : l.getEntitiesOfClass(Mob.class, box, x -> x.isAlive() && p.getUUID().toString().equals(x.getPersistentData().getStringOr(NemesisVerbs.ALLY, "")))) victim = t;
          if (victim != null && !victim.hasEffect(MobEffects.POISON)) {
            lv.arcAt = gt + 200;
            Noctis.buff(victim, MobEffects.POISON, 160, 0);
            l.sendParticles(ParticleTypes.ITEM_SLIME, victim.getX(), victim.getY() + 1, victim.getZ(), 10, .3, .5, .3, .02);
            Noctis.say(p, T.tr("§2%s flicks a vial at %s.", NemesisBody.title(n), victim.getName()));
          }
        }
      }
      case BERSERKER -> {
        if (hp < .5f && !lv.frenzy) {
          lv.frenzy = true;
          Noctis.buff(m, MobEffects.SPEED, 400, 0);
          l.sendParticles(ParticleTypes.ANGRY_VILLAGER, m.getX(), m.getY() + 1.6, m.getZ(), 8, .4, .4, .4, .02);
          Noctis.say(p, T.tr("§c%s is in a frenzy.", NemesisBody.title(n)));
        } else if (hp >= .5f) lv.frenzy = false;
      }
      case TACTICIAN -> {
        if (gt >= lv.arcAt && m.distanceToSqr(p) < 14 * 14) {
          if (!lv.webbed) {
            lv.webbed = true;
            Noctis.say(p, T.tr("§7The ground around %s has been prepared.", NemesisBody.title(n)));
          }
          NemesisBody.snare(l, m, lv, p, gt);
        }
      }
      default -> {}
    }
  }

  // ------------------------------------------------------------------ the collector

  /** The trophy slot a collector may take: any Nemesis trophy in the player's inventory. -1 when there is none. */
  static int trophySlot(ServerPlayer p) {
    var inv = p.getInventory();
    for (int i = 0; i < inv.getContainerSize(); i++) {
      var stack = inv.getItem(i);
      if (stack.isEmpty()) continue;
      var path = net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(stack.getItem()).getPath();
      for (var t : NemesisBody.TROPHIES) if (t.equals(path)) return i;
    }
    return -1;
  }

  /** A collector's blow lands on a player who carries a trophy: now and then it takes one. Returns whether it did. */
  static boolean lift(ServerLevel l, Mob m, Rec n, NemesisBody.Live lv, ServerPlayer p, long gt, Random rng) {
    if (of(n) != Type.COLLECTOR || gt < lv.arcAt || rng.nextInt(8) != 0 || !n.lootName.isEmpty()) return false;
    int slot = trophySlot(p);
    if (slot < 0) return false;
    var stack = p.getInventory().getItem(slot);
    var d = Nemesis.data(l.getServer());
    String shown = stack.getHoverName().getString();
    String subject = "";
    for (var o : d.byId.values()) if (shown.contains(o.name) && o != n) subject = o.name;
    stack.shrink(1);
    lv.arcAt = gt + 400;
    n.lootName = subject.isEmpty() ? n.name : subject;
    n.marks |= CLOAK;
    long now = Nemesis.clock(d, gt);
    Nemesis.remember(n, Mem.TOOK_FROM_YOU, p.getUUID(), now, m.blockPosition().asLong(), Nemesis.dim(l));
    var mem = n.memory.peekLast();
    if (mem != null) mem.note = shown.length() > 40 ? shown.substring(0, 40) : shown;
    Nemesis.note(n, Beat.ROBBED, now, p.getUUID(), p.getPlainTextName(), 0);
    d.log(now, Chron.ROBBED, n.faction, n.name, p.getPlainTextName(), n.rank);
    d.setDirty();
    l.sendParticles(ParticleTypes.SMOKE, p.getX(), p.getY() + 1, p.getZ(), 12, .3, .6, .3, .02);
    Noctis.say(p, T.tr("§6%s takes %s from your pack. Kill it to get it back.", NemesisBody.title(n), shown));
    return true;
  }

  /** A collector that dies gives back what it took, as the trophy of the one it belonged to. */
  static void returnLoot(ServerLevel l, NemesisData d, Rec n, BlockPos at) {
    if (n.lootName.isEmpty()) return;
    var subject = d.find(n.lootName);
    var back = NemesisBody.trophy(subject == null ? n : subject);
    n.lootName = "";
    d.setDirty();
    net.minecraft.world.level.block.Block.popResource(l, at, back);
  }

  /** Whether a player carries something a collector would come for. */
  static boolean tempts(ServerPlayer p) {
    return trophySlot(p) >= 0;
  }

  // ------------------------------------------------------------------ words

  /** What the dossier says it has learned. */
  static List<Component> learned(Rec n) {
    var out = new java.util.ArrayList<Component>();
    for (int c = 0; c < CLASSES; c++) {
      int lv = level(n, c);
      if (lv > 0) out.add(T.tr("Has learned to shrug off %s (%s of %s).", T.tr(CLASS_NAME[c]), lv, MAX_LEVEL));
    }
    if (total(n) >= 3) out.add(T.tr("Its plates slow it a little."));
    return out;
  }
}
