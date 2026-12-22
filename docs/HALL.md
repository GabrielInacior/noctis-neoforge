# The Hall of Oaths

Where a member of a pact chooses a bloodline. One building, shared by everyone, in the `noctis:hall` dimension. It is compact on
purpose: every oath is a door of one room, and the way to it takes a few seconds.

## Plan

You arrive on a short terrace three steps above the floor of a rotunda thirty-one blocks across. The Corona, broken, hangs over
the island of the seal with a drop of blood-glass in its eye, and every door is in front of you. Behind you stands the organ.

| Level (from the rotunda floor) | Doors |
|---|---|
| +8, the balcony | Lilin and Draugr (west), Frostfang and Moonhowl (north), Gunwardens and Nightblades (east) |
| 0, the floor | Vesper and Strigoi (west), Bjornheim and Thornhide (north), Dawn and Arcanum (east) |
| -7, under the arrival | Bloodmaw, by the red stair in the floor |

- A flight of eight steps rises on each of the three sides, between its two doors, with that pact's colour at its foot.
- Every door has its oath's colour in the arch, its crest and its banners.
- West is mostly the vampires, north the werewolves, east the hunters. Bloodmaw is the exception, in the den below.
- Each domain is a room fifteen by fifteen: the altar ten blocks in, the manifestation behind it and the set piece against the back
  wall, so the whole identity is seen from the doorway. Upper rooms may be open to the sky.

## Walking distances

Shortest walk in blocks to the altar, measured on the generator's walkable cells (diagonals allowed).

| Oath | From arrival before | From arrival now | From the centre before | From the centre now |
|---|---|---|---|---|
| Vesper | 125 | 29 | 96 | 28 |
| Strigoi | 121 | 43 | 94 | 29 |
| Lilin | 155 | 46 | 126 | 31 |
| Draugr | 155 | 47 | 128 | 32 |
| Frostfang | 140 | 52 | 96 | 33 |
| Moonhowl | 134 | 54 | 90 | 34 |
| Bloodmaw | 176 | 38 | 132 | 24 |
| Thornhide | 171 | 48 | 127 | 30 |
| Bjornheim | 193 | 48 | 149 | 30 |
| Dawn | 125 | 43 | 96 | 29 |
| Gunwardens | 121 | 47 | 94 | 32 |
| Arcanum | 156 | 29 | 127 | 28 |
| Nightblades | 154 | 46 | 127 | 31 |

The arrival is 19 blocks from the centre (45 before). The building is about 43,000 blocks (190,000 before), in 22 templates.

## The domains

| Oath | What you see from its door |
|---|---|
| Vesper | Checkered marble, two laid tables, a chandelier, the rose of the House |
| Strigoi | A cave, black water and a bone causeway, a black maw with fangs and two eyes |
| Lilin | Shelved walls, a blood pool, a ring of amethyst and a great red drop |
| Draugr | Open barrow, ember channels, standing coffins, the Host's sword in a lit niche |
| Frostfang | Ice cliffs, a low lodge, a frozen pond, the fangs of winter |
| Moonhowl | Meadow, standing stones, a mirror pool, a crescent taller than the walls |
| Bloodmaw | A red den, a pit of bones, a jaw of fangs |
| Thornhide | A leaf roof, a brook, the hollow Heart Tree |
| Bjornheim | A timber mead hall with a long fire and boards |
| Dawn | A white chapel with pews and a golden sunburst |
| Gunwardens | A palisaded yard, a watchtower over the altar, targets and a forge |
| Arcanum | Bookshelves and a great gold ring standing behind the altar |
| Nightblades | A rainy alley under a clock tower |

Residents, particles, sounds, the welcome at the altar and the oath reaction come from `plan.json` as before. The welcome only
answers on the same floor, because upper altars stand over lower ones.

## The great organ

At the back of the arrival, on a loft under a rose window: two tall towers, two lesser ones and the flats between. It is seen on
turning round at the arrival and from the rotunda through the south arch. The pipes are two scenery blocks, `hall_organ_pipe` and
`hall_organ_mouth` (`tools/hall_organ.py`). It makes no sound of its own. `plan.json` carries its position as `organ`.

![The organ](gallery/hall2-organ.png)

## Music

The Hall has an organ in sound (`tools/music_organ.py`, `HallMusic`): the great piece in the rotunda and the arrival, a theme per
pact in its rooms, a hushed version during an Elder's conversation, a chord on arrival and a swell at the oath. `Hall.musicAt`
decides by position (heights from the hall floor):

| Piece | Where |
|---|---|
| wolf | north rooms (`-z > 16`), and the den (`y < -1` and `z > 16`) |
| vampire | west rooms (`x < -16`) |
| hunter | east rooms (`x > 16`) |
| the great piece | everywhere else |

The piece already playing holds on two blocks closer in, so a doorway does not flap.

## How it is built

- `python tools/hall_build.py` is the whole Hall: `tools/hall_core.py` (rotunda, doors, stairs, balcony, den stair, roof, arrival,
  organ, towers, rock) and `tools/hall_rooms.py` (the thirteen rooms). It checks that every altar, lectern and the return stone are
  reachable on foot and that nothing floats, then writes the templates and `data/noctis/hall/plan.json`.
- The Java side reads only those files (`HallPlan`, `HallBuilder`, `HallLife`); `HallTest` checks the built hall.

## Captures

![The rotunda and the arrival](gallery/hall2-core.png)

![Cutaway, both levels](gallery/hall2-cutaway.png)

![Vampire rooms](gallery/hall2-vampire.png)

![Werewolf rooms, one](gallery/hall2-wolf-a.png)

![Werewolf rooms, two](gallery/hall2-wolf-b.png)

![Hunter rooms](gallery/hall2-hunter.png)
