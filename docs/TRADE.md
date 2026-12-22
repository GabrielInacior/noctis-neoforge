# Commerce

The mod has its own money and its own counters. No Noctis resident trades in emeralds and the mod adds no trade to vanilla villagers.

## Money

| Coin | Item | Worth |
|---|---|---|
| Silver Penny | `noctis:silver_penny` | 1 |
| Silver Crown | `noctis:silver_crown` | 100 pennies |
| Silver Regal | `noctis:silver_regal` | 100 crowns |

The balance is a `long` of pennies in `noctis.coin` (player persistent data, survives death). Coins picked up are paid straight in; opening a counter pays in any still carried; using a coin pays it in (sneaking: all of them). `/noctis money` shows the balance (`add <pennies>` needs game master). `Coins.withdraw` exists on the server (`Act("withdraw")`) but **no screen button uses it yet**. No recipe makes or uses a coin.

Code: `Coins` (money), `TradeData` (catalogues), `Market` (every price and deal, server only), `TradeNet` (payloads `noctis:shop` and `noctis:shop_act`, registrar `21`), `ShopScreen` (client).

## Catalogues

`tools/trade_data.py` writes `data/noctis/trade/trade.json`: `values` (item to `[buy, sell, group]`, in pennies per unit, sell never above buy) and `shops` (`faction/role` for the 9 factions x 5 roles, plus `black` and `fence`). A ware has `n` (bundle), `stock`, `restock`, `every` (days), `tier` (standing), `level` (Blood Level), and optionally `cost`/`costCount` (an item asked on top of the money) and `pact`. A shop has `wants` (value groups it buys), `favour` (items it pays 20% more for) and `taboo` (items it never takes). `python tools/trade_data.py --check` is part of `tools/check.py`.

Faction identity comes from the `HOUSE` table: patron bloodline, orphan lines (the 13 bloodlines are spread over the 9 factions), favoured and taboo goods.

A ware is **sealed** by: pact; Blood Level (the ware's own, `Denizens.wareLevel`, the level its gear asks); standing tier (25 points per tier above the first); the resident's rank.

## Prices

Buying: `ceil(buy x n x clamp(mult x demand, 0.8, 2.5))`. `mult` is the product of standing (`Ladder.pricePct`), the realm's price shift (war, tolls, shortages: `Economy.priceShift`), scarcity of the good in the town, the surcharge of an attacked town (`Assaults.surcharge`) and past choices (`Echoes.regard`). `demand` rises to 1.3 as the shelf empties. A sacked town has half its lines bare.

Selling: `sell x 0.5 x clamp(mult, 0.5, 1.25) x glut x wear`, never above 0.9 of the cheapest way to get the thing with money (see below). `glut = 1 / (1 + soldLately / half)`, `half = clamp(600 / sell, 3, 96)`, floor 0.2; what was sold halves each day. A fence pays `sell x 0.3 x glut`.

The card of a ware lists the reasons and draws the town's last 7 days (a day is only recorded when somebody looks).

## Other ways money moves

- **Buy back:** the last 10 sales, same price, one day.
- **Orders:** 2 per counter per day, drawn from what the shop wants; pay `min(0.7 sell, 0.9 cost)` per unit; only undamaged goods without data.
- **Back room** (merchant, night, Blood Level 14): 4 nightly picks from the black pool at +120%; one deal in three costs 2 esteem. **Fence:** same hours, buys anything. Both are source tabs of the merchant's counter, not separate residents.
- **Repair** (smith): `ceil(buy x 0.9 x mult x damage)`, `mult` never below 1.
- **Lessons** (scholar): 240 / 640 / 1440 / 2340 / 3600 pennies plus Ichor.
- Money in: noble contracts (`(3 + 2 rank) x 20`; gathering contracts `0.65 sell` per unit), bounty board (40), chests (`tools/coin_loot.py`: one former emerald = 20 pennies), duels, some story scenes.
- Money out: wares, lessons, repairs, duel wagers (160), bribing a venal Nemesis (3 crowns), story purchases (`take:noctis:silver*N` in dialogue).

## Vanilla villagers

Left vanilla: the mod's `villager_trade` files and tags were removed (garlic, runes, enchanted books, dungeon map among them). Emeralds are still a gemstone here (ore, armour, the Rite of Purity) and can be sold to a counter as one.

Villagers still matter for exploits: goods bought with silver can be carried to them for emeralds, which can be sold back. So `Market.crafts` reads the `VILLAGER_TRADE` registry, and `Market.costs` allows **one trip** to the villagers: bought goods into emeralds, emeralds into their goods, then recipes again. It does not go round twice, because vanilla's own prices loop on themselves at listed counts (the wandering trader's logs made into sticks sell back for more emeralds than they cost), which would make everything look free.

## Why no loop pays

1. A shop never asks less than 0.8 of the buy value and never pays more than 0.625 (0.5 x 1.25) of the sell value, which is at most the buy value.
2. `Market.costs` takes every loaded recipe, the alchemy stations, the blood press and the villager trades, and finds the cheapest money route to each item. A sale or order is capped at 0.9 of that.
3. `TradeTest.loops` searches again on its own (crafting remainders credited) and fails if any counter, order, fence or gather contract pays at least what the item can be had for.

**Not covered by the proof:** a second trip round the villagers (limited by their stock per day and by saturation at our counters), villager discounts after a cure or a raid (vanilla's own infinite emeralds); farming and monster drops, which are income by design and bounded by glut; enchanting or anvil work, which the shops ignore (an enchanted item sells for the plain value); recipes added later by another datapack are covered at run time by (2) but not by the test.

## The screen as captured

Preview client (`-PnoctisPreview -PnoctisShowcase=trade`), pt_br at 854x480 (GUI scale 4) and 1280x720 (scale 3), then English. A selling cell shows what **everything you hold** of that item would fetch (one of a cheap thing is worth less than a penny); the card shows that and the price of one. A long name takes two lines in the basket, which scrolls; at 240 pixels of GUI height only two such lines show at once.

| State | Picture |
|---|---|
| Buy, price card, sealed ware | [buy](gallery/trade-buy.png), [card](gallery/trade-card.png), [sealed](gallery/trade-sealed.png), [small](gallery/trade-buy-small.png) |
| Basket, short of coin, asked twice, paid | [basket](gallery/trade-basket.png), [short](gallery/trade-short.png), [confirm](gallery/trade-confirm.png), [paid](gallery/trade-paid.png) |
| Sell, orders, repair | [sell](gallery/trade-sell.png), [sell card](gallery/trade-sell-card.png), [orders](gallery/trade-orders.png), [repair](gallery/trade-repair.png) |
| Gear card, back room, another house | [gear](gallery/trade-gear-card.png), [back room](gallery/trade-back-room.png), [Frostfang](gallery/trade-frostfang-en.png) |
