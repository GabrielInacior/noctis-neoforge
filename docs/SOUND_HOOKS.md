# New sound events to wire in Java

The sound overhaul adds 64 events. Their files, `sounds.json` entries and subtitle keys (all nine language files) exist; they are registered and most are wired (16/12/2026; what is left is listed in docs/TESTING.md, "Sound wiring"). Every id that existed before keeps its id.

To make them usable, append the ids to `Sounds.IDS` in `src/main/java/br/noctis/Sounds.java` (snippet at the end) and add the calls below. Volumes above 1 do not get louder in Minecraft, they extend the audible range to `16 * volume` blocks. "Java symbol" is the place that looked right when this was written; line numbers are deliberately left out.

None of these has been listened to by a person, in or out of the game. Volumes and pitches are starting points.

## Quest stingers

One id per outcome and tier (`Quest.tier`, 1 to 5). The five tiers of an outcome share one subtitle key. The arrangement grows with the tier: plucked line and bell at 1, glass at 2, strings at 3, choir at 4, drum and brass at 5.

| Id | Subtitle | When | Volume / pitch / range | Java symbol |
|---|---|---|---|---|
| `quest.accepted.t1` .. `t5` | A quest begins | after the offer turns active | 0.8 / 1.0 / only the player (`ServerPlayer` packet or client-side) | `Quests.accept(ServerPlayer, Quest)`, on the `true` path, `"quest.accepted.t" + q.tier` |
| `quest.progress.t1` .. `t5` | A quest advances | an objective counter moves; throttle to one per 2 s per player, skip when the same tick completes the quest | 0.5 / 1.0 / player only | `Quests.progress(...)` |
| `quest.complete.t1` .. `t5` | A quest is fulfilled | the quest settles as completed | 0.9 / 1.0 / player only | `Quests.complete(...)` and the natural completion path that calls `settle` |
| `quest.failed.t1` .. `t5` | A quest is lost | failure or lapse (not a voluntary abandon of an untouched offer) | 0.8 / 1.0 / player only | `Quests.fail(...)` |

## Dialogue and journal

There was no dialogue or journal screen in the tree when this was written; hook them into the screens as they land. All are interface sounds: play them client-side with `SimpleSoundInstance.forUI`.

| Id | Subtitle | When | Volume / pitch | Java symbol |
|---|---|---|---|---|
| `dialogue.open` | A conversation opens | dialogue screen appears | 0.6 / 1.0 | dialogue screen `init` (first open only, not on resize) |
| `dialogue.close` | A conversation ends | dialogue screen closes | 0.5 / 1.0 | dialogue screen `removed` |
| `dialogue.choice_hover` | none | the highlighted option changes | 0.25 / 0.95-1.05 | dialogue option hover / keyboard focus change |
| `dialogue.choice_confirm` | none | an ordinary option is picked | 0.55 / 1.0 | dialogue option click |
| `dialogue.choice_defining` | A choice is sealed | an option flagged as irreversible / defining is confirmed; play instead of `choice_confirm`. Heavy low note, about 4 s | 1.0 / 1.0 | same, branch on the option's flag |
| `journal.page` | A page turns | journal or quest log page change | 0.5 / 0.95-1.05 | journal screen page buttons |
| `journal.ink` | A quill scratches | a new entry is written while the journal is open, or a "journal updated" toast | 0.45 / 0.95-1.05 | journal update packet handler |

## Nemesis

| Id | Subtitle | When | Volume / pitch / range | Java symbol |
|---|---|---|---|---|
| `nemesis.rank_up` | A nemesis grows stronger | rank increases for a Nemesis the player knows | 1.0 / 1.0 / player only (promotion has no position) | `Nemesis.promote(...)` where `n.rank > old`; notify players who have that record |
| `nemesis.fall` | A nemesis falls | a Nemesis is killed | 1.0 / 1.0 / player only for the killer; 3.0 at the body for bystanders (48 blocks) | `Nemesis.won(...)`, `Nemesis.raidDeath(...)` |
| `nemesis.taunt.vampire` | A nemesis whispers | a vampire Nemesis first targets the player, or wins an exchange; cooldown of 12 s or more | 1.5 / 0.92-1.05 / 24 blocks, at the mob | `Nemesis.link` / target acquisition, `Nemesis.onHurt` |
| `nemesis.taunt.wolf` | A nemesis snarls | same, werewolf Nemesis | 2.0 / 0.9-1.05 / 32 blocks | same |
| `nemesis.taunt.hunter` | A nemesis chants the creed | same, hunter Nemesis | 1.8 / 0.95-1.03 / 28 blocks | same |

## Raid horns

`i1` is the far omen, `i2` the assault starting, `i3` the leader or final wave. The three intensities of a faction share one subtitle key. They replace the borrowed cues in `Raids.omen` (heartbeat and bats, `art.howl`, vanilla bell and `RAID_HORN`).

| Id | Subtitle | Volume / pitch / range | Java symbol |
|---|---|---|---|
| `raid.horn.vampire.i1` `.i2` `.i3` | A house bell tolls | 6.0 / 1.0 / 96 blocks, toward `RaidForces.approach(r)` | `Raids.omen(...)` case 0 |
| `raid.horn.wolf.i1` `.i2` `.i3` | A pack howls for war | 6.0 / 0.97-1.03 / 96 blocks | `Raids.omen(...)` case 1 |
| `raid.horn.hunter.i1` `.i2` `.i3` | A war horn sounds | 6.0 / 1.0 / 96 blocks | `Raids.omen(...)` default case |

`omen` receives a `stage`; map the far warnings to `i1`, the start of the assault to `i2` and the call with stage 3 to `i3`. Do not use the pitch ramp (`.7 + stage * .12`) with these: the intensity is in the file.

## Body and blood

| Id | Subtitle | When | Volume / pitch | Java symbol |
|---|---|---|---|---|
| `status.heartbeat.low` | none | seamless loop, 66 bpm: health under 35% or the pact resource nearly empty | 0.6 fading in over 1 s / 1.0 | client tick in `NoctisClient`; one `AbstractTickableSoundInstance` with `looping = true`, relative to the listener |
| `status.heartbeat.critical` | none | seamless loop, 104 bpm: health under 15%. Cross-fade with `low` | 0.8 / 1.0 | same |
| `blood.underwater` | none | seamless 12 s loop while the camera is inside `noctis:blood` | 0.7 / 1.0 | `BloodClient`, tickable looping instance while the eye fluid type is `Blood.TYPE` |
| `blood.submerge` | Blood closes overhead | the camera enters blood; 1 s cooldown | 0.8 / 0.95-1.05 | same, on the rising edge |

## Footsteps on Gehena

Five variants each. The intended use is a custom `SoundType` (or `DeferredSoundType`) whose step sound is the event and whose break/place/hit/fall sounds stay vanilla.

| Id | Subtitle | Surfaces | Volume / pitch | Java symbol |
|---|---|---|---|---|
| `footstep.flesh` | Footsteps on flesh | flesh and sinew ground (now mostly `SoundType.SCULK` / `HONEY_BLOCK`) | 0.15 step volume as vanilla / 1.0 | `Flora` block registrations with `flesh` ids, `Crypt` |
| `footstep.bone` | Footsteps on bone | bone and ossuary blocks (now `SoundType.BONE_BLOCK`) | 0.15 / 1.0 | `Flora`, `Crypt` (the `bone\|ossuary\|skull` branch) |
| `footstep.ash` | Footsteps in ash | ash soils (now `SoundType.SOUL_SAND`) | 0.15 / 1.0 | `Flora` (the `ash` branch) |
| `footstep.glass` | Footsteps on glass | sorrow ice and glass ground (now `SoundType.GLASS`) | 0.15 / 1.0 | `Flora`, `Decor` |

## Gehena ambient one-shots

Three variants each, mono, meant to be played at a random point 10 to 28 blocks from the player every 20 to 70 s (client side), or through the biome's `additions_sound` effect.

| Id | Subtitle | Suggested biomes (`region.*` names) | Volume / pitch |
|---|---|---|---|
| `gehena.choir` | A distant choir | penitent_dunes, obsidian_spires, weeping_grove | 1.6 / 0.9-1.05 |
| `gehena.creak` | Something wet creaks | flesh_maw, vein_caverns, thornlands | 1.6 / 0.85-1.1 |
| `gehena.whisper` | Voices whisper | weeping_grove, hollow_deeps, mirror_lakes | 1.3 / 0.9-1.1 |
| `gehena.drip` | Something drips | vein_caverns, sanguine_sea, hollow_deeps | 1.3 / 0.9-1.15 |
| `gehena.ash` | Ash shifts | salt_of_ashes, ember_fen, penitent_dunes | 1.5 / 0.9-1.05 |
| `gehena.glass` | Glass sings | mirror_lakes, obsidian_spires | 1.5 / 0.95-1.05 |
| `gehena.ice` | Ice groans | frozen_catacombs, glacier_of_sorrow | 1.8 / 0.85-1.05 |
| `gehena.bones` | Bones settle | charnel_fields, ivory_wastes | 1.5 / 0.9-1.1 |

## Overworld night bed

| Id | Subtitle | When | Volume | Java symbol |
|---|---|---|---|---|
| `ambient.overworld_night` | none | seamless 30 s loop (wind, crickets, an owl, one far howl), Overworld, night, sky visible, not raining | 0.35, fade 4 s both ways | client tick in `NoctisClient`, tickable looping instance |

## Music

Stereo, streamed, no subtitles. `music.gehena` already existed and keeps its id (two new tracks behind it); the others are new. Each ends in a fade, so they are meant for Minecraft's music manager (play, pause, play again) and not for gapless looping.

| Id | Track | Where | Java symbol |
|---|---|---|---|
| `music.gehena` | D phrygian drone and choir / A harmonic minor organ lament | already wired (biome `background_music`) | nothing to do |
| `music.limiar` | E dorian in three: glass, bowed strings, music box | the Limiar dimension | its biome `background_music`, or `SelectMusicEvent` |
| `music.hall` | the Hall's organ (`tools/music_organ.py`, not `sounds.py`): a D minor piece of 3 min 37 s that loops; with `music.hall_hush`, `music.hall_vampire`/`_wolf`/`_hunter` | the Hall of Oaths, not its arenas | `HallMusic` (own cross-faded instances on the Music source; `SelectMusicEvent` is set to nothing there) |
| `music.combat` | C minor, 128 bpm, layers build | a raid near the player, or several hostiles targeting them | `SelectMusicEvent`, with a client flag from the server; keep it for at least 30 s to avoid flapping |
| `music.boss` | D phrygian dominant, 112 bpm | a Noctis boss bar is visible | `SelectMusicEvent` + `Sovereigns` / boss bar state |
| `music.menu` | main theme, G minor | title screen (optional, make it a config toggle) | `SelectMusicEvent` while the screen is `TitleScreen` |
| `music.hunters` | F dorian march, brass and strings | hunter chapter houses and hunter-held settlements | `SelectMusicEvent` + the faction of the current territory (`WorldBrain`) |

## Snippet for `Sounds.IDS`

```java
"quest.accepted.t1","quest.accepted.t2","quest.accepted.t3","quest.accepted.t4","quest.accepted.t5",
"quest.progress.t1","quest.progress.t2","quest.progress.t3","quest.progress.t4","quest.progress.t5",
"quest.complete.t1","quest.complete.t2","quest.complete.t3","quest.complete.t4","quest.complete.t5",
"quest.failed.t1","quest.failed.t2","quest.failed.t3","quest.failed.t4","quest.failed.t5",
"dialogue.open","dialogue.close","dialogue.choice_hover","dialogue.choice_confirm","dialogue.choice_defining",
"journal.page","journal.ink",
"nemesis.rank_up","nemesis.fall","nemesis.taunt.vampire","nemesis.taunt.wolf","nemesis.taunt.hunter",
"raid.horn.vampire.i1","raid.horn.vampire.i2","raid.horn.vampire.i3",
"raid.horn.wolf.i1","raid.horn.wolf.i2","raid.horn.wolf.i3",
"raid.horn.hunter.i1","raid.horn.hunter.i2","raid.horn.hunter.i3",
"status.heartbeat.low","status.heartbeat.critical","blood.underwater","blood.submerge",
"footstep.flesh","footstep.bone","footstep.ash","footstep.glass",
"gehena.choir","gehena.creak","gehena.whisper","gehena.drip","gehena.ash","gehena.glass","gehena.ice","gehena.bones",
"ambient.overworld_night",
"music.limiar","music.hall","music.combat","music.boss","music.menu","music.hunters",
```
