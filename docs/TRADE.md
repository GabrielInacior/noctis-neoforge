# Commerce

The mod has its own money and its own counters. No Noctis resident trades in emeralds and the mod adds no trade to vanilla villagers.

## Money

| Coin | Item | Worth |
|---|---|---|
| Silver Penny | `noctis:silver_penny` | 1 |
| Silver Crown | `noctis:silver_crown` | 100 pennies |
| Silver Regal | `noctis:silver_regal` | 100 crowns |

The balance is a `long` of pennies in `noctis.coin` (player persistent data, survives death). Coins picked up are paid straight in; opening a counter pays in any still carried; using a coin pays it in (sneaking: all of them). `/noctis money` shows the balance (`add <pennies>` needs game master). To get coins back out: click the wallet at a counter (or press **W**) for 1 crown, 10 crowns or "pay in my coins"; anywhere, `/noctis money withdraw <pennies>` and `/noctis money deposit`. No recipe makes or uses a coin.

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
- Money in: see "Rewards", "Chests and treasure" and "Purses" below.
- Money out: wares, lessons, repairs, duel wagers (160), bribing a venal Nemesis (3 crowns), buying off an attack on a town (`share x 20`), story purchases (`take:noctis:silver*N` in dialogue).

## Rewards

Amounts are in pennies, in `Rewards.java`. Where an offer exists the sum is shown before it is taken; every payment is announced with a chime and a line.

| Source | Pays | Shown before | Once |
|---|---|---|---|
| Journal quests | 50 / 90 / 150 / 240 / 360 by tier, times the template's factor and danger | journal and offer | per quest |
| Noble contracts | `(3 + 2 rank) x 14`; gathering: 0.65 of the goods' sell value | when taken and on progress | per contract |
| Town bounty board | 120 | when issued | per bounty |
| Story threads | 25 x act per step, 100 x act for the whole thread | journal chapter | yes |
| Town and chain dialogue chapters | 30 / 50 / 90 / 180 by arc chapter | first page of the scene | yes |
| Realm trials | 200 | when it starts | yes |
| Capstone trials | 1500 / 2500 / 4000 | at the offer | yes |
| Raid turned away | 15 per attacker sent, at most 1500 | no (nobody offers it) | per raid |
| Attack on a town, defended | share x 20 | no | per attack |
| Sovereign or boss | 900 to each bound player within 40 blocks, plus a Strongbox (a Silver Hoard from an ancient one) | no | **every kill** |
| An Elder's end | 1500 | no | per line |
| Nemesis killed | 100 x rank | no | per death |
| Spared Nemesis repaying | 40 x (2 + rank) | no | per favour |
| First night (prologue) | 100 | no | yes |

Feats and Renown are progression, not quests, and pay no money. Ingot rewards written into individual dialogue scenes stay ingots.

## Chests and treasure

A global loot modifier, `data/noctis/loot_modifiers/coins.json` (`CoinLoot`): the first rule whose pattern matches the table id decides. Treasuries and dungeon vaults 120 to 300 with a Strongbox one time in five; rich rooms and armouries 40 to 110, purse 12%; other mod chests 5 to 30, purse 4%; great vanilla structures 20 to 70, purse 6%; other vanilla chests 2 to 14, three times in ten; books none. Emerald entries already turned into coins by `tools/coin_loot.py` come on top. A pack overrides the one JSON; the common config has `chestCoinScale` and `vanillaChestCoins`. There are no treasure maps.

Treasure empties into the wallet on use and cannot be sold: Coin Purse 40 to 140, Strongbox 300 to 700, Silver Hoard 1200 to 2400.

## Purses

Who carries money is data: entity type tags `noctis:purse/common` (1 to 4), `veteran` (5 to 13) and `elite` (18 to 36), house raiders, and Might Elites (elite). The sum grows with the body's Blood Level, up to 2.5 times. Beasts, the dead, residents, trial foes and Nemesis bodies carry none (the last two are paid by their own reward). `enemyPurseScale` scales or disables them.

Farm guard (`Purses`): only a real player's kill; nothing born of a spawner or trial spawner; after 14 purses in one 64x64 area each further one pays less (floor 10%, the count halves each day); past 150 in a day they pay 30% of that.

## Income against prices

`python tools/income_sim.py --table`, part of `check.py` as `--check`. The sums are read from the game; **how much a player does in an hour is an assumption written in the script, not a measurement**.

| Crowns an hour | early (level 1-20) | middle (level 20-60) | late (level 60-100) |
|---|---|---|---|
| purses | 1.2 | 5.4 | 13.2 |
| chests | 1.3 | 5.4 | 8.8 |
| journal quests | 1.1 | 3.3 | 7.9 |
| contracts | 0.7 | 1.5 | 1.5 |
| story | 1.7 | 3.9 | 3.4 |
| nemesis, raids, trials, bosses | 0.9 | 4.7 | 9.0 |
| selling drops | 1.5 | 5.0 | 9.0 |
| **total** | **8** | **29** | **53** |
| goal | the initiate set and blade | the ascendant set and blade | the eternal blade and all five lessons |
| its price (crowns) | 5 | 34 | 109 |
| hours to afford it | 0.6 | 1.1 | 2.1 |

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
| The till, treasure art | [till](gallery/trade-till.png), [coins and treasure](gallery/trade-treasure.png) |
| Gear card, back room, another house | [gear](gallery/trade-gear-card.png), [back room](gallery/trade-back-room.png), [Frostfang](gallery/trade-frostfang-en.png) |
