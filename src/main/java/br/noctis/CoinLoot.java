package br.noctis;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import it.unimi.dsi.fastutil.objects.ObjectArrayList;
import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.storage.loot.LootContext;
import net.minecraft.world.level.storage.loot.predicates.LootItemCondition;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.loot.IGlobalLootModifier;
import net.neoforged.neoforge.common.loot.LootModifier;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/**
 * Money and treasure in chests (docs/TRADE.md), as one global loot modifier: {@code data/noctis/loot_modifiers/coins.json} holds the
 * rules, so a modpack changes them by overriding that one file, and the common config turns vanilla chests off or scales the sums. The
 * first rule whose pattern matches the loot table's id decides.
 */
final class CoinLoot extends LootModifier {
  record Rule(String match, float chance, int min, int max, Optional<String> treasure, float treasureChance, Pattern pattern) {
    Rule(String match, float chance, int min, int max, Optional<String> treasure, float treasureChance) {
      this(match, chance, min, max, treasure, treasureChance, Pattern.compile(match));
    }

    static final Codec<Rule> CODEC = RecordCodecBuilder.create(i -> i.group(
        Codec.STRING.fieldOf("match").forGetter(Rule::match),
        Codec.FLOAT.fieldOf("chance").forGetter(Rule::chance),
        Codec.INT.fieldOf("min").forGetter(Rule::min),
        Codec.INT.fieldOf("max").forGetter(Rule::max),
        Codec.STRING.optionalFieldOf("treasure").forGetter(Rule::treasure),
        Codec.FLOAT.optionalFieldOf("treasure_chance", 0f).forGetter(Rule::treasureChance))
        .apply(i, Rule::new));
  }

  static final MapCodec<CoinLoot> CODEC = RecordCodecBuilder.mapCodec(i -> codecStart(i)
      .and(Rule.CODEC.listOf().fieldOf("rules").forGetter(m -> m.rules))
      .apply(i, CoinLoot::new));

  private final List<Rule> rules;

  CoinLoot(LootItemCondition[] conditions, int priority, List<Rule> rules) {
    super(conditions, priority);
    this.rules = rules;
  }

  static void init(IEventBus bus) {
    var types = DeferredRegister.create(NeoForgeRegistries.Keys.GLOBAL_LOOT_MODIFIER_SERIALIZERS, "noctis");
    types.register("coins", () -> CODEC);
    types.register(bus);
  }

  Rule rule(String table) {
    for (var r : rules) if (r.pattern.matcher(table).matches()) return r;
    return null;
  }

  @Override
  protected ObjectArrayList<ItemStack> doApply(ObjectArrayList<ItemStack> loot, LootContext ctx) {
    var id = ctx.getQueriedLootTableId();
    if (id == null) return loot;
    var r = rule(id.toString());
    double scale = Config.lootScale();
    if (r == null || scale <= 0 || id.getNamespace().equals("minecraft") && !Config.vanillaCoins()) return loot;
    var random = ctx.getRandom();
    if (random.nextFloat() < r.chance) loot.addAll(Coins.stacks(Math.round((r.min + random.nextInt(Math.max(1, r.max - r.min + 1))) * scale)));
    if (r.treasure.isPresent() && random.nextFloat() < r.treasureChance) loot.add(new ItemStack(Foundry.item(r.treasure.get())));
    return loot;
  }

  @Override
  public MapCodec<? extends IGlobalLootModifier> codec() {
    return CODEC;
  }
}
