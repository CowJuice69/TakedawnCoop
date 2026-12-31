# Phase 2 findings (Career + online mapping)

NTSC-U, 2026-12-25. All addresses are Xbox VAs; the current build is the
`coop` branch of takedawn v0.3.1.

## Career event data

- There are **73 race events** (indexes 0..72) and **100 crash junctions**
  in the career profile:
  - race medals: `profile + 0x386 + event` (byte: 0 none, 1 bronze, 2 silver,
    3 gold),
  - crash medals: `profile + 0x3CF + event`,
  - open flags (rebuilt from the profile): `0x44D01F[e]` and `0x44D068[e]`,
    counts `0x44D15C` and `0x44D160`,
  - the current profile pointer is at `0x44CFBC` (the profile buffer was
    `0x44CB20` in our runs).
- **Event lookup by result keys**: `sub_00157E60(keyA, keyB)` returns the race
  event index (0..72) or -1. It scans 73 pairs of dwords at `0x39DF38`.
  Seven entries are Grand Prix markers `(0..6, 0)`; for those it scans the GP
  round tables (`counts` at `0x39E778`: 3,3,3,3,4,4,4; table pointers at
  `0x3ED0F8`). Crash junctions use `sub_00157720(keyA, keyB)` and 100 pairs at
  `0x39D870`.
- **Result staging**: `sub_0001DFC0` (EAX = event index, EBX = medal, EDX =
  kind, ESI = profile) writes the pending result:
  - `profile + 0x380` = event index,
  - `profile + 0x384` = medal (3 = gold),
  - `profile + 0x385` = kind (1 = race event, 0 = crash event).
  It only does so when the new medal is better than the one stored.
- **Profile evaluation**: `sub_0001BE60` (EAX = profile) first calls
  `sub_0001BBE0` to commit the pending result into the profile, then rebuilds
  the open arrays (`sub_0001C340` etc.) and other derived data.
  Its end (`0x1BFC4`) is the `ua_eval` mark used by `unlockall.c`.
- **Career result screen path**: `sub_00061FC0` works out a medal (0 -> 3,
  1 -> 2, 2 -> 1, else 0) and calls `sub_0001DFC0` with the current profile.
  The result keys come from `[0x463C08] + 0x34`, fields `+0x08` and `+0x0C`.
- World Tour first event via the sweep script (`bootmain`, A, A, A, A) loaded
  `US/M1_V2` and player car `HSPC/CAR24`; the first A opens Crash Nav, the
  following As pick the first region / location / event.

## Online race path

- Online game stage vtable: `0x3A9E5C`. Offline stage vtable: `0x3A9ACC`.
- Player car object: `0x73A1D0` (same offsets as `autopilot.c`):
  - `+0x134C` phase (1 before GO, 2 in play, 3 finished),
  - `+0x10D0` int16 place (1 = first),
  - `+0x10DC` float race time, `+0x10E4` laps, `+0x110C` best lap,
  - racers count at `0x73A19C`.
- **Racer array / places**: `0x73A1A8` is an array of `0x73A19C` car object
  pointers (8 dwords before the local car at `0x73A1D0`). `sub_0018E890`
  sorts it and writes `place` (`+0x10D0`) 1..N on those objects; each has the
  same `phase`/`time` offsets as the local car. In an online race the local
  car is `0x73A1D0` on both copies; the remote car exchange was seen at
  `0x74A7C0` (not fixed in general). The racer table at `0x64B38C` (0x30
  bytes each) is a separate array; its `+0` pointers matched the network
  wrappers seen in the logs and are not what the place code uses.
- Remote finish states do reach the other copy: on the guest, the host's car
  (`0x74A7C0` there) showed `phase=3 place=1` before the guest's own finish.
- Online lobby request block: `0x55DE80`, 11 dwords. Quick Play Single Race
  defaults seen: `w2 = 6` (player limit), `w6 = 0x01010024` (language/flags),
  `w7 = 0x03000000` (the lap count is its top byte; 1 lap = `0x01000000`),
  `w3:w8` = the track key pair (matches the `0x463BD8/DC` globals when the
  race starts). Example: `EA5D4000:C4BD58C9` loaded `US/C3_V1`. Track choice
  is random per Quick Play game.
  Setting LAPS in the host's Options page is the reliable way: the title
  sends the change itself and the request becomes `w7 = 0x01000000` (verified
  in hostI, log flip 4244). The lab env `BO3_COOP_LAPS=1..9` rewrites w7
  directly every frame while flow `0x590`; the title overwrites it back to
  `0x03000000` on some frames and it does not send a `gset`, so it is only a
  probe and is not relied on.
- The online flow reaches the lobby at flow `0x590`, stage module switch
  `0x18` -> `0x1E?` then `0x18` / `0x1C8` / `0x30`; results at `0x178`.
- Autopilot in an online Single Race is slow on this PC (the simulation runs
  about 3x slower than real time: 180 flips after the GO are 12 s of race
  clock). A **natural finish is confirmed** (`tools/coop/natural_finish_test.sh`,
  run `natural-20261226-210408`): event 4 (Downtown Northbound) at 1 lap, both
  copies on the title's own AI, no forced finish: host
  `FINISH: place=1/2 time=93.633 best=90.200 laps=1` (autopilot
  `result place 1/2 time 93.633 s best lap 90.200 s laps 1`), guest
  `FINISH: place=2/2 time=114.500 best=110.733 laps=1`; race started 21:10:11,
  result 21:18:57 real (~8.7 minutes on this PC). Both copies credited event 4
  (`-1 -> 3`, open 7 -> 9) through the OR rule and autosaved. No
  `force finish (lab)` line in either log. Quick lab iterations still use the
  test-only forced finish (`BO3_COOP_FORCE_FINISH=<flips>`).

## Host lobby Options page (pad navigation)

Verified on `hostH`/`hostI` with screenshots and the lobby request log:

- **Y** in the lobby opens the player menu, rows in order:
  0 `START GAME`, 1 `CHANGE VEHICLE`, 2 `GAME OPTIONS`, 3 `CHANGE VOICE
  OUTPUT`, 4 `LEAVE GAME`. The cursor starts at `START GAME`; **Down, Down,
  A** opens the Options page. (The page briefly shows `UPDATING PLAYER
  OPTIONS...` before drawing.)
- Options page rows: 0 `GAME MODE` (default `Single Race`), 1 `REGION`
  (`USA`), 2 `TRACK` (`Silver Lake Southbound`), 3 `LAPS` (`3`), 4
  `SERIES LOCK` (`None`). **Down** moves rows, **Left/Right** changes a value,
  **A** is `Continue`.
- To set 1 lap from the menu: `Y`, Down, Down, A, Down, Down, Down, Left,
  Left, A (or one Left if already at 2). Each pad press wants about 1 s of
  spacing; appending commands to `cmds.txt` too fast loses some (the lobby
  request then shows the wrong lap count).
- After Continue the lobby bottom line reads `... - 1 Lap - ...`, and
  `lobby-req` changes w7 from `0x03000000` to `0x01000000` via the title
  itself. This is the hook a host-chosen campaign event will use for laps,
  mode, track and class; the remaining question is what values (track key
  pair, mode bits) correspond to each World Tour event.

## Lobby menu state logging (for automation)

The probe logs lobby screen changes while flow 0x590:

```
[COOP] flip N lobby: state=0x.. cursor=c/n optrow=r actions=a0 a1 a2 a3 a4 a5 a6 a7
```

- `state` = byte at `0x55CBA0 + 0x13AC`: `0x01` plain lobby, `0x00` the Y menu
  open, `0x0D` the Options page (also seen briefly during transitions).
- `cursor/count` = words at `0x55CBA0 + 0x1284` / `+0x1286`; the row actions
  are at `+0x12C0` (8 dwords). With hostK the 5-row menu had actions
  `[0, 1, 2, 4, 6]`: row 0 START GAME, row 1 CHANGE VEHICLE, row 2 GAME
  OPTIONS (action 2), row 3 CHANGE VOICE OUTPUT, row 4 LEAVE GAME. Y always
  opens the menu with cursor 0/5, even after having used GAME OPTIONS before.
- `optrow` = word at `0x564900 + 4`: the Options page row cursor: 0 GAME
  MODE, 1 REGION, 2 TRACK, 3 LAPS, 4 SERIES LOCK (more rows in Road Rage).
  Down on the options page moved it 0 -> 1 -> 2 as expected.

What the screenshots showed:

- **Quick Play Single Race** (`hostK`): Options page had GAME MODE Single
  Race, REGION USA, TRACK `Random` **greyed out** (not selectable), LAPS 3,
  SERIES LOCK None. Right on GAME MODE changed it to Road Rage and the page
  grew BLUE TEAM SERIES LOCK, RED TEAM SERIES LOCK and RED TEAM INFINITE BOOST
  rows; Left put it back to Single Race.
- **Coded CREATE GAME** (`hostL`/`hostN`): Options page opened with REGION
  `Random`, TRACK `Random` greyed. Right on REGION changed it to `USA` and
  made TRACK active (white with arrows), still showing `Random`. This time a
  Right on TRACK did work: the Options page fields (logged since hostN as
  `optpage` / `OPT hi`) showed the choice indexes, and the screen then read
  `TRACK Silver Lake Southbound`.
- The Options page's choice fields (from `onlinebot.c`, confirmed in hostN):
  - `page + 0x6E8` = region index (1 = USA; 0 = Random),
  - `page + 0x6EC` = track index (0 = Random; 1 = the first concrete track,
    which displayed `Silver Lake Southbound`),
  - track key pairs at `page + 0x120 + 8 * track_index`; with track index 1
    it read `EA5D4000:C4BD58C9`.
  Selecting Silver Lake (index 1) and Continue did not change the lobby
  request because that pair was already the current track. Re-opening the
  Options page reset the track choice to 0 (`Random`) again, while REGION
  stayed `USA`; so a chosen track has to be set on each visit.
- The page also stores **LAPS at `page + 0x6F0`** (verified in hostQ: Left on
  the LAPS row changed that word 3 -> 2 -> 1).
- Probe log line for automation (logged when the page opens and whenever one
  of the choices changes):

```
[COOP] flip N OPT region=R track=T laps=L key=AAAAAAAA:BBBBBBBB
```

  (the raw `optpage` / `OPT hi` dumps of an earlier probe revision are not
  needed any more and were replaced by this line).

Blind press sequences are unreliable without this state log: the Y menu
resets its cursor to 0, the Options page shows `UPDATING PLAYER OPTIONS...`
for a moment after opening and drops early presses, and a key press has no
effect until the next log line shows it.

### TRACK cycling verified (hostO/hostP)

The page cycles only through the tracks **unlocked in that copy's profile**
for the chosen REGION (plus a `Random`/current slot 0):

- **Fresh profile** (`hostO`, saves-fresh-ref), region USA: Right on TRACK
  alternated `track` 1 <-> 0, both showing `Silver Lake Southbound`/`Random`;
  only Silver Lake (`EA5D4000:C4BD58C9`) is open there, so there was one
  concrete choice.
- **User profile** (`hostP`, build/td3/saves-ref), region USA: Right cycled
  through 8 concrete tracks and then wrapped to 0. Index, key pair and folder
  (from Gamedata.bgd / trackmap.py):

| track | key pair | folder |
|---|---|---|
| 1 | `9F1D4000:C4BD587D` | US/C1_V1 |
| 2 | `C4BD4000:C4BD58A3` | US/C2_V1 |
| 3 | `C4E45000:C4BD58A3` | US/C2_V2 |
| 4 | `EA5D4000:C4BD58C9` | US/C3_V1 (Silver Lake Southbound) |
| 5 | `EA845000:C4BD58C9` | US/C3_V2 (Silver Lake Northbound) |
| 6 | `0C1D4000:C4BDA5FA` | US/P1_V1 |
| 7 | `0C445000:C4BDA5FA` | US/P1_V2 |
| 8 | `31E45000:C4BDA620` | US/P2_V2 |

- Pressing Continue at `track` 5 changed the lobby request from
  `EA5D4000:C4BD58C9` to `EA845000:C4BD58C9` (flip 4804), with laps still
  `0x03000000`: **track selection from the real Options page works.**
- The order is the profile's unlocked-track order, not tlist order. A campaign
  that uses other tracks therefore needs the host profile to have those
  tracks unlocked (or to pick events whose tracks it has).

### Host Options automation (`tools/coop/host_options.py`)

`py -3 tools/coop/host_options.py <rundir> <trackA:trackB|any> <laps>` drives
the host's real Options page with feedback from the probe log:

1. wait until the host is in the plain lobby (`lobby: state=0x01`),
2. `Y`, move the menu cursor to row 2 (GAME OPTIONS), `A`, wait for
   `state=0x0D` and a fresh `OPT` line, then let the updating page settle,
3. move to optrow 1 (REGION), press Right until `region=1` (USA),
4. move to optrow 2 (TRACK), press Right until `key` is the wanted pair
   (track index >= 1); the list is the host profile's unlocked tracks,
5. move to optrow 3 (LAPS), Left/Right until `laps` is the wanted count,
6. `A` (Continue), wait for state `0x01`, and verify the `lobby-req` line:
   `w3 = track A`, `w8 = track B`, top byte of `w7` = laps.

Verified in hostR (user profile): `EA845000:C4BD58C9` 1 lap ->
`lobby-req ... EA845000 ... 01000000 C4BD58C9 ...` at flip 4472.

### SERIES LOCK (car class) in the lobby request (2026-12-27)

- The Options page's row 4 SERIES LOCK choice is the word at `page + 0x6F4`
  (0x564900 + 0x6F4); the probe's OPT line now carries the page words
  `more=<6F4> <6F8> <6FC> <700> <704>` (6F8 = RED TEAM SERIES LOCK, 6FC =
  driver/other flag, 70x padding/other).
- Choices: with the fresh reference profile + gold 0..3 the row cycled
  through 0, 1, 2 only; with an all-gold profile (`BO3_COOP_LAB_GOLD_ALL`)
  through 0..7. Frame dumps (`runs/coop/series-host2/burst-ser`, labels in
  `series_labels.png`): 0 `None`, 1 `Same as Host`, 2 `COMPACT`, 3 `MUSCLE`,
  4 `COUPE`, 5 `SPORT`, 6 `SUPER`, 7 `RACE SPECIAL`. The list length follows
  the profile's cars/series (fresh: up to COMPACT; all gold: all 8).
- The options apply code (`sub_00099B90` and its siblings, see
  `recomp_0001.c`: `eax = MEM32(edi + 0x6F4); eax = MEM32(edi + eax*4 + 0xC4);
  eax <<= 8; edx |= eax` on the request word at `ecx + 0x1C`, the same way as
  laps at `0x6F0 << 0x18`) stores the choice index into lobby request word 7
  bits 8..15: `w7 = laps << 24 | series_lock << 8`. Verified on a host
  (`runs/coop/series-host`, `series-host2`): Continue with choice 2 ->
  `lobby-req ... 03000200 ...`; choice 3 -> `... 03000300 ...`; 0 -> `03000000`.
- Behaviour when the lock no longer matches a player's car: the lobby goes
  `0x01 -> 0x0C -> 0x0D -> 0x0F` (state 0x0F = "1 PICKING A CAR"), shows the
  dialog **"CAR SERIES HAVE CHANGED FOR THIS EVENT. PLEASE SELECT A NEW
  CAR."** (bottom line `Race - Downtown Southbound - 3 Laps - MUSCLE Series
  lock`), A (OK) opens SELECT CAR filtered to that series (only MUSCLE cars,
  highlight MUSCLE TYPE 1), A selects it and the lobby returns to 0x01 with
  `HOST: PRESS START WHEN READY`. The same prompt arrives when the campaign
  step changes the request directly (the title watches the request): with
  event 11 (MUSCLE, 3 laps) the step wrote `w7 = 03000300` and the lobby went
  to 0x0F on its own (`runs/coop/series-host3`, dialog frame `pick.png`).
- The coop host campaign step now also puts the event's car class into w7
  bits 8..15 (`s_event_series_lock[]` in `coop_probe.c`, from the measured
  classes in `tools/wt_laps_measured.tsv`; `tools/laps.py --check` verifies
  the table against the measured classes): 2 Compact, 3 Muscle, 4 Coupe,
  5 Sport, 6 Super. Event 4/6 (Compact) on the fresh profile wrote
  `02000200` / `01000200` and the lobby stayed 0x01 (the lab cars are
  Compact); `bash tools/coop/campaign_full_test.sh` PASS
  (`runs/coop/campaignfull-20261227-074944`).
- Lab tools for the SERIES LOCK row: `tools/coop/series_probe.py` (steps the
  row and prints the OPT `more=` word), `series_frames.py` / `series_scan.py`
  (frame bursts of the labels per choice), `host_options.py` is unchanged
  (region/track/laps only).
- Lab prompt handling: `tools/headless/td4_host.sh` watches the host's log
  after `hostready` and, while the lobby is in state 0x0F (picking a car),
  presses A every 5 s: the first A accepts the dialog, the second picks the
  highlighted car of the requested series (like a player). The guest's join
  flow (`td4_stay.sh`) picks its car after the host's request is already
  series-locked, so the guest's car select is already filtered to the
  event's class (seen in the guest log: ticker `2 PICKING A CAR` -> guest
  leaves `0x0D -> 0x01` -> `1 PICKING A CAR` = host only).
- Verified with two copies (LAN lab, host prompt auto-accepted):
  - `bash tools/coop/campaign_full_test.sh` PASS
    (`runs/coop/campaignfull-20261227-074944`): events 4 (Compact, 2 laps)
    and 6 (Compact, 1 lap), `w7 02000200` / `01000200`, no prompt (the lab
    cars are Compact), both credited.
  - `bash tools/coop/campaign_eu_test.sh` PASS
    (`runs/coop/campaigneu-20261227-081615`): event 24 Winter City
    Eastbound (Coupe, 3 laps), `w7 03000400`, host prompted (2 A presses)
    and picked a Coupe, guest's car select filtered to Coupe, both credited.
  - `bash tools/coop/campaign_asia_test.sh` PASS
    (`runs/coop/campaignasia-20261227-082737`): event 58 Island Paradise
    Northbound (Super, 3 laps), `w7 03000600`, host prompt auto-accepted,
    guest picked a Super car, both credited.

### Unlocked tracks in the lobby vs. open events (hostW/hostZ)

A fresh profile seeded with events 0..3 gold (`BO3_COOP_LAB_GOLD=0,1,2,3`,
see below) has events 0..3 gold and 4, 6, 8 open (no medal) -- events 4, 6
and 8 are the next **Race** events (PrgData type field `f14 = 0`, same as
event 0): event 4 on US/C2_V2 `C4E45000:C4BD58A3` (order 3), event 6 on
US/C1_V2 `9F445000:C4BD587D` (order 4), event 8 on US/P1_V2 `0C445000:C4BDA5FA`
(order 5). But the lobby Options page of that profile cycled only 3 USA
tracks: `9F1D4000:C4BD587D` (US/C1_V1), `C4BD4000:C4BD58A3` (US/C2_V1),
`EA5D4000:C4BD58C9` (US/C3_V1). Event 4's track `C4E45000` was **not
offered**: opening an event and unlocking its track in the lobby are
separate things.

**The actual rule** (documented in `src/game/unlockall.c`, confirmed by
the probe): the title keeps a 36-byte offered-tracks array at `0x44D0CC`
(count `0x44D164`, tlist order) that `sub_0001C9D0` (called from the
profile evaluation `sub_0001BE60` after `sub_0001C340`) rebuilds: a track
is set when a race event on it is **open AND has a medal in the profile**
(`profile + 0x386 + event > 0`), plus track 4 (US/C3_V1, Silver Lake
Southbound) as the starter track. The lobby Options page's TRACK list is
exactly those flags for the chosen region. That explains everything seen:

- fresh profile: only tlist 4 -> Silver Lake Southbound (hostN);
- fresh + gold 0,1,2,3: tlist 0 (C1_V1), 2 (C2_V1), 4 (C3_V1) (hostW);
- fresh + gold 0,1,2,3,14: event 14 was seeded while **not open** (open
  events are 4, 6, 8), so its track US/C2_V2 (tlist 3) was not added
  (test6: list stayed C1_V1, C2_V1, C3_V1);
- user profile: open events with a medal > 0 are 0, 1, 2, 3, 4, 8, 11,
  12, 18, 20 -> tlist 0, 2, 3, 4, 5, 8, 9, 11 = the 8 USA tracks the
  lobby offered.

Probe log at lobby/GO now prints the offered tracks:

```
[COOP] flip N lobby: offered tracks count=4 indices=0,2,3,4
```

**Bridge prototype**: `BO3_COOP_LAB_TRACK=<tlist 0..35>` (host, lab only)
puts that flag into `0x44D0CC` (and bumps `0x44D164`) whenever the title's
evaluation has cleared it, in memory only (the same trick as unlockall.c,
for one track). With seed 0,1,2,3 + `BO3_COOP_LAB_TRACK=3` the offered
tracks became `0,2,3,4` and the host's Options page offered
`C4E45000:C4BD58A3` at track index 3; the lobby request changed from
`EA5D4000:C4BD58C9` to `C4E45000:C4BD58A3` (w7 `0x03000000`). For the real
mod this should stop being an env flag: when the host picks the next
campaign event the mod sets the manifest track's bit (or better, opens
the track through the same evaluation path).

### Two profile buffers (hostZ)

At boot and at the main menu the open flags can be computed from another
profile buffer (`0042F018` in these runs: 17 open events, every one with
medal -1) than the one the game actually races with (`0044CB20`, the
active profile). The probe's early `open race events` line can therefore
show `4:-1` while the race profile already has event 4 gold. HostZ's
`lobby:` dump shows the active profile 0044CB20:

```
medals(non -1)=0:3 1:3 2:3 3:3 4:3 8:3 9:3 11:3 12:3 18:3 20:3
open=0:3 1:3 2:3 3:3 4:3 5:-1 6:-1 8:3 9:3 11:3 12:3 13:-1 14:-1 18:3 20:3 21:-1 22:-1
```

So in the user profile the open events **without** a medal are 5, 6, 13,
14, 21 and 22 (6 on US/C1_V2 as a Race but on a track not in the lobby
list; 21 on US/M1_V2, also not listed; 5/13 are Europe; 14 is type 3; 22
is the GP1 marker). The probe now logs `flip N lobby: profile ...` when
the lobby is entered and `flip N arm: profile ...` at the GO.

### Lab seeding of career medals (`BO3_COOP_LAB_GOLD`)

`BO3_COOP_LAB_GOLD=0,1,2,3` (lab only) stages those race events gold through
the title's own pending + profile evaluation path once the profile is
loaded, like winning them offline. The title reloads the profile when it
enters the main menu, which resets the in-memory medals, so the probe seeds
again until the seeds have stayed gold (this happens at flip ~20 and again
at ~1405 after the reload in hostW/hostY runs). After seeding 0..3 the open
events are `0:3 1:3 2:3 3:3 4:-1 6:-1 8:-1`.

### Code entry typing in the lab (`td5_codekeys.py`)

JOIN WITH CODE opens Takedawn Online's code entry: the page block at
`0x55DF50` has its cursor at `0x55DF54` and count at `0x55DF56` (6 rows:
code line, 4 letter-grid lines, DELETE), the current page at `0x557A70`.
Up/Down move the list cursor (the title's own list), Left/Right move the
grid column, A types. The title's own log line `code entry: cursor on line N`
was seen only sporadically (e.g. once for four cursor moves in the guestU
td5_drive run), so the log-driven typer lost track of the row. The probe
now logs every change of those fields:

```
[COOP] flip N xl: page=0055DF50 cursor=R count=C
```

and `td5_codekeys.py` uses the last `xl:` line with `count=6` after the
entry opened as the cursor row (falling back to the title's own line). With
that, the guest types the code and joins the coded game.

## World Tour event 0 and the campaign manifest

With a fresh profile (`saves-fresh-ref`), the normal World Tour screens
(`tools/coop/wt_probe.sh`, periodic frames) show:

- Crash Nav > Select Region: `USA` (0/55 race medals, 0/73 overall).
- Select Location: `SILVER LAKE` (NEW RACE EVENT).
- Select Event: `SILVER LAKE`, highlighted `RACE`; `COMPACT GRAND PRIX`,
  `ELIMINATOR` and `SPECIAL EVENT` are locked.
- Select Car: `SELECT A COMPACT`, `COMPACT TYPE 1` (first car).
- After choosing the car the track pair global (`0x463BD8/DC`) becomes
  `EA5D4000:C4BD58C9` at flow `0x120` -- the same pair the online Quick Play
  Single Race uses on `Silver Lake Southbound` (`US/C3_V1`). So the current
  online credit race is the same track and mode as World Tour event 0. Its
  class is Compact (the Select Car screen said SELECT A COMPACT); its lap
  count is 2, not the track's Gamedata default 3 (measured later, see
  "Measured World Tour lap counts").

`takedawn/coop_campaign.txt` (`BO3_COOP_CAMPAIGN` overrides its path) lists
campaign events, one per line:

```
<event index 0..72> <track key A hex> <track key B hex> <laps> <name>
0 EA5D4000 C4BD58C9 2 Silver Lake Southbound - Race (World Tour event 0)
```

With `BO3_COOP_CREDIT=auto` and a non-empty manifest, a race credits the
first manifest event whose track pair and lap count match the race that is
starting at the GO. If no event matches, nothing is credited (this stops
`auto` from crediting event 1 when the same Silver Lake race is played
again). Without a manifest file the old "first open event below gold"
fallback remains for lab use. The host sees the lap count in its lobby
request (`s_last_laps`); the guest does not have a filled request block, so
with laps 0 it matches by the track key pair alone (log: `laps unknown`).
The manifest now lists the 30 in-scope events with their measured lap counts
(sections "World Tour event 0 and the campaign manifest" history and
"Measured World Tour lap counts").

## Second credited event end to end (lab, event 14)

Run `runs/coop/event-20261226-045804`
(`EVENT=14 TRACK=C4E45000:C4BD58A3 LAPS=1 CAMPAIGN=tools/coop/lab_campaign_event14.txt
bash tools/coop/credit_event_test.sh`, host and guest on the user profile
`build/td3/saves-ref`):

1. Host: coded CREATE GAME, `host_options.py` sets REGION USA, TRACK index 3
   (`C4E45000:C4BD58A3`, US/C2_V2) and LAPS 1; `lobby-req` at flip 3231 shows
   `track=C4E45000:C4BD58A3 laps=1 (w7=01000000)`.
2. Guest boots, types the host's code with the fixed `td5_codekeys.py`
   (`QUICKPLAY flow 808 -> 590`), joins the coded lobby and starts the race.
3. GO: host matches manifest event 14 with `laps 1 (open=1 old medal=-1)`;
   guest matches the same event with `laps unknown` (by track pair). The
   probe's `arm:` line shows the active profile 0044CB20 with event 14 open
   and no medal.
4. Host forced 1st (FINISH place=1/2), guest forced 2nd (place=2/2); the
   guest's racer array shows the host's car `0073A1D0 phase=3 place=1`, so
   the OR rule credits the losing guest.
5. Both: `credit: event 14 ... old medal=-1`, `staged event 14 gold`,
   `eval done ... medals changed: 14:-1>3`, open count 17 -> 19, and both
   reach `the save is written` (autosave). `credit_event_test.sh` prints
   PASS.

Gate variant (run `runs/coop/event-20261226-050910`,
`SAVE_GUEST=build/coop/saves-fresh-ref EXPECT=host_only`, same manifest and
track/laps): the host (user profile) is credited as above; the guest starts
from the plain fresh profile where event 14 is locked, matches event 14 by
track pair, sees the host's car win, and the gate refuses it:
`credit: event 14, open at GO=0, old medal=-1 ... open count=1` then
`credit: event 14 was NOT unlocked when the race started: the win is NOT
credited (unlock gate)`; no evaluation, its profile is left untouched, and
the test prints PASS (host only, guest unlock gate refused).

This proves the multi-entry manifest, host-chosen track/laps through the
real Options page, the guest joining a coded game, the OR credit on a
different event index, and the per-player unlock gate live. Event 14 is a lab target (PrgData type field 3, not
the Race type 0) because on the user profile it is the event that is open
without a medal on a track the lobby offers. The open **Race** event 4
(`C4E45000:C4BD58A3`, type 0) still needs its track unlocked in the lobby:
seeding event 14 or 4's track does not happen through the ordinary event
evaluation used by the lab seed (`BO3_COOP_LAB_GOLD=0,1,2,3,14` left the
lobby TRACK list at C1_V1, C2_V1, C3_V1 while event 4 was open with -1),
so the track-unlock rule is not simply "tracks of gold events" and the
event -> online bridge must handle it. Also note the guest has no lap count
in its lobby request: with two manifest events on one track pair the guest
would take the first, so the manifest should keep one line per track pair
until the guest can learn the lap count.

## World Tour Race event 4 credited end to end (lab, run 054044)

Run `runs/coop/event-20261226-054044`
(`SAVE_HOST/SAVE_GUEST=build/coop/saves-fresh-ref HOST_GOLD=0,1,2,3
GUEST_GOLD=0,1,2,3 LAB_TRACK=3 EVENT=4 TRACK=C4E45000:C4BD58A3 LAPS=3
bash tools/coop/credit_event_test.sh`, main `coop_campaign.txt`):

1. Host: fresh profile seeded 0..3 gold (events 4, 6, 8 open, no medal);
   lab track 3 adds US/C2_V2 to the offered tracks (`indices=0,2,3,4`).
   `host_options.py` sets REGION USA, TRACK index 3 (`C4E45000:C4BD58A3`)
   and LAPS 3; `lobby-req` at flip 3225: `track=C4E45000:C4BD58A3 laps=3
   (w7=03000000)` (it had been `EA5D4000:C4BD58C9` at flip 2835).
   `host_options.py` now accepts the last `lobby-req` line when the title
   already had the wanted settings (no new line is logged then).
2. Guest: same fresh profile + seeds, joins with the host's code.
3. GO: host `campaign event 4 'US/C2_V2 - Race (World Tour event 4)'
   matched track C4E45000:C4BD58A3 laps 3 (open=1 old medal=-1)`; guest
   `... matched track C4E45000:C4BD58A3 laps unknown` (by track pair).
4. Host forced 1st (`FINISH place=1/2`, own car `0073A1D0`), guest forced
   2nd (`FINISH place=2/2`, winner `racer slot 0 obj=0074A7C0 (local
   place=2)` = the host's car in the guest's racer array).
5. Both: `credit: event 4, open at GO=1, old medal=-1`, staged gold,
   `eval done ... medals changed: 4:-1>3`, open count 7 -> 9, autosave
   written. `credit_event_test.sh`: `PASS: event 4 credited as expected
   (host: and guest)`.

This is the first credited **Race** campaign event after event 0 (PrgData
type 0, order 3, US/C2_V2, 3 laps) and the first with the host selecting a
track the host profile had not unlocked in its career. The guest's
`td4_stay.sh` printed its own `FAIL: race 1: the guest is not back in the
lobby (flow 808)` because the test teardown stops the host right after
both autosaves, so the guest cannot re-join; the credit test's PASS is
based on the credit/autosave lines.

## Credit journal and recovery (run journal-20261226-055959)

An earned credit is now also written to a small append-only text journal
before/after the title's profile evaluation:

```
ARM event=4 a=1 b=-1 c=0 flip=4188      a = open at GO, b = old medal (written at the GO)
WIN event=4 a=0 b=2 c=0 flip=4488       a = winner racer slot, b = local place
CREDIT event=4 a=-1 b=3 c=9 flip=4488   a = old medal, b = new medal, c = open count after
REFUSED / GOLD event=E ...              gate refused / already gold, nothing staged
```

Path: `BO3_COOP_JOURNAL` when set, else `coop_journal.txt` in the save folder
(`recomp_save_dir`: `RECOMP_SAVE_DIR`, else `%APPDATA%\Takedawn`, or `data/Saves`
beside a portable copy). Older builds kept it in the working directory: when
the save folder has none, that one is copied there (whole or not at all) and
left as it is. The lab scripts set it per
copy inside the run folder (`<rundir>/coop_journal.txt`) so copies never
share a journal and old runs do not leak into new ones.

On every start the probe reads the journal (`CREDIT` records) and, once the
profile is loaded (flip >= 20), checks each recorded event: if the loaded
profile does not have gold there yet (the copy died or lost its connection
before the title's autosave), it stages gold and runs the title's profile
evaluation again. The title reloads the profile at the main menu, which
replaces the in-memory medals, so the check simply runs again and re-applies
it; once the profile on disk has the gold, the check does nothing.

### Which profile a journal record belongs to (branch fix/bug-review)

Read from the generated C and three saves, checked in a harness outside the
game; not yet run in the lab.

- `profile + 0` is the save stamp: `sub_0001BD50`, called only by the save
  (`sub_00018300`), writes the local time there:
  `((((year % 100 * 12 + month - 1) * 31 + day - 1) * 24 + hour) * 60 +
  minute) * 60 + second`. `profile + 4` is the play time (float seconds),
  `profile + 8` the driver name, "BURNOUT" in all our saves, so no identity.
- The stamp goes into the slot's buffer (`0x42F018 + slot * 0xEA00`), not into
  the profile in memory, which keeps the one it was loaded with. Setting a
  profile to its defaults (`sub_0001AF70`) does not clear it either.
- A load and a reset are told by who calls the evaluation `sub_0001BE60`:
  return address `0x1849A` (`sub_00018440`, copied from a save) or `0x1B610`
  (`sub_0001B5C0`, defaults).

Records end in ` p=<stamp>`. When a save is made the journal gets
`SAVE p=<new> q=<old>`; a record counts for the save it names and for the
saves made from it. Not credited: records of another profile, of a later save
than the loaded one (a restored backup), and records without a stamp (older
builds), which stay in the file. Saves made while the mod is off are not
linked, so older records no longer count after one. A Burning Lap or Road
Rage race completed without a medal writes `NOMEDAL`, which ends its
eligibility for a pending credit. Incomplete lines are ignored.

### Side channel version 2 (branch feat/coop-improvements)

The bytes are in `src/game/coop_proto.h`. Checked with unit tests and a
harness outside the game; not yet run in the lab.

- **Framing**: the toolkit's packet is always 48 bytes with 24 of data, at most
  40 a second from one player and 32 waiting. Takedawn 0.3.1 without the mod
  looks only at data that starts with 1 or 2 (the track vote). Version 1 builds
  drop a packet whose third byte is not 1. So neither reacts to version 2.
- **Who fits**: every guest sends its version and manifest hash (events, tracks
  and laps in order; names do not count). The host sends its own with the
  lobby's event, laps, game mode, race id and verdict. On another version,
  another manifest, or a player who sends nothing for 600 flips, both sides
  show `CO-OP OFF: ...` and the race is not armed. A version 1 guest sends
  nothing in a lobby, so it counts as a player without a matching mod; it is
  the older code there that decides what that guest credits itself.
- **Race id**: 32 bits, made by the host, new after each race; the journal has
  it as ` r=<id>`. The host tells the results (`CREDIT`, and `GOLD` with the
  race's medal in `a`) of its last 32 races with an id, one every 20 flips,
  newest first. A guest takes one only when its journal has `ARM a=1` for the
  same event and id on this save, without a result of its own. Records without
  an id never settle a pending credit.
- **No announcement, no credit**: the guest no longer matches the manifest by
  track when it heard nothing from the host, nor does the host when its lobby
  had no event decided.
- **Locked event**: the lobby line says `E<n> LOCKED FOR YOU` when the event is
  neither open nor done in the local profile.

`bash tools/coop/journal_test.sh` verifies this end to end:

1. Host and guest play event 4 (fresh profile + seeds 0,1,2,3 + lab track
   3, coded game, 3 laps). Both credit event 4 (`-1 -> 3`, open 7 -> 9).
2. The moment the guest's `credit: after evaluation` line appears the
   guest's game process is killed (`kill -9`): its results Continue is never
   pressed and there is no `the save is written` line in its log, so its
   save directory (`build/td4/saves-guest`) still has no gold for event 4.
   Its journal already holds `ARM`, `WIN` and `CREDIT event=4`
   (`a=-1 b=3 c=9`). The host's journal shows the same records.
3. A recovery copy starts from the guest's uncredited save directory with
   the guest's journal. Log:

```
[COOP] journal '...guest/coop_journal.txt': 1 earned event(s) recorded; checking the profile
[COOP] journal recover flip=20: event 4 earned in an earlier run is not gold in this profile (medal=-1); staging gold again
[COOP] eval done: pending=-1/0/1 open=3 crash_open=1; medals changed: 4:-1>3
[COOP] journal recover flip=20: event 4 now medal=3, open count=3
[COOP] journal recover flip=1416: ... (again after the main menu's profile reload)
```

`PASS: the guest's event 4 credit was journaled before the kill and
recovered from the journal on the uncredited save.`

This covers the local half of "no loss on disconnect": credit earned but
not yet autosaved is not lost. The cross-player half (an eligible player
who left before their own finish gets the pending credit when they return)
is still open: the pieces are the `ARM` record (durable eligibility
snapshot: event + open at GO) and the Takedawn side channel used by the
track vote (`xnet_hle_vote_send/title_ip/24 bytes`, `xnet_hle_vote_get`,
`xnet_hle_vote_members`, hooked from the lobby frame `bo3_vote_lobby_frame`
in online.c): the host can broadcast the events it has `CREDIT` records
for (a 73-bit mask fits in 10 bytes), and a returning guest can apply a
pending credit for each event its journal has `ARM open=1` for and whose
profile is still below gold. The application path is the same as the
recovery one (stage gold + title evaluation + `CREDIT` record).

## Cross-player pending credit (runs pending-20261226-062154, -063709)

The packets described here and in the next sections are version 1; branch
`feat/coop-improvements` replaced them, see "Side channel version 2" below.

The second half of "no loss on disconnect": an eligible player who leaves
before their own finish gets the credit when they come back. It uses the
Takedawn side channel the track vote already uses (24 opaque bytes,
`xnet_hle_vote_send` / `xnet_hle_vote_get` / `xnet_hle_vote_members`, the
title's UDP paths via `xr_vote_make`/`xr_vote_get`). `vote.c`'s lobby frame
drain now hands packets that are neither `VK_STATE` nor `VK_CHOICE` to
`bo3_coop_probe_side_packet(from, data)` (declared in `coop_probe.h`).

Packet: `[0]='C' [1]='P' [2]=1 [3]=0 [4..15]=73-bit mask [16..23]=0`.

- **Host**: while in a game lobby (flow `0x590`) and holding a non-empty
  credit mask, every 20 flips it sends the mask (events with a `CREDIT`
  record in its journal, plus credits earned this session) to every other
  member. Host check = `xnet_hle_lobby_view_get` + `lv.name[0]` equals
  `xnet_hle_gamertag()` (the same check quickplay.c uses), recipients from
  `xnet_hle_vote_members`. Log: `credit sync flip=N: host broadcasting
  credit mask 00000010 00000000 00000000 to 1 member(s)`.
- **Guest**: the callback checks the mask against the masks loaded from its
  own journal: an event with `ARM event=E a=1` (it was open at the GO of an
  earlier race = eligible), no `CREDIT`, and below gold in the current
  profile is queued. On the next flip (`cp_credit_sync`) it is applied with
  the same path as the journal recovery: stage gold, title evaluation,
  `CREDIT` record. The evaluation is not run inside the title's lobby frame.

Lab test `bash tools/coop/pending_test.sh`:

1. host + guest as in the event-4 test; at the guest's GO (`race arm ...`,
   `ARM event=4 a=1` in the guest journal) the guest's game is killed
   before its finish. The host finishes 1st alone, credits event 4
   (`WIN`, `CREDIT event=4 a=-1 b=3 c=9` in the host journal, open 7 -> 9).
2. the guest returns: a new guest copy starts from the guest's uncredited
   save with the guest journal (`ARM event=4 a=1`, no `CREDIT`) and joins a
   new coded game of a host copy carrying the phase-1 host journal. Log of
   the returning guest:

```
[COOP] journal '...guest/coop_journal.txt': 0 earned event(s), armed masks 00000010 00000000 00000000, credit masks 00000000 00000000 00000000
[COOP] credit sync: side packet from F97D400A (host credit mask 00000010 00000000 00000000), 1 pending event(s) queued
[COOP] pending credit flip=2772: event 4 from the host's campaign (open at GO=1, old medal=-1); staging gold
[COOP] eval done: pending=-1/0/1 open=3 crash_open=1; medals changed: 4:-1>3
[COOP] pending credit flip=2772: event 4 applied: medal -1 -> 3, open count=3 (journal CREDIT written)
```

   (host side: `credit sync flip=4720: host broadcasting credit mask
   00000010 00000000 00000000 to 1 member(s)`). The test prints `PASS: the
   guest left before its finish; on its return the host's campaign mask
   gave it the pending credit for event 4 (-1 -> 3).`

   and its journal gets `CREDIT event=4 a=-1 b=3 c=3` (open count 3 on the
   plain fresh profile). The profile gold is in memory at the lobby; the
   journal record keeps it across restarts (recovery) and the next title
   autosave writes it.

Notes / limits: the match is by event index only (no shared round id), so
if a guest once armed an eligible event and the host has a `CREDIT` for it
from any session, the guest receives the pending credit; the host must
have a lobby view with the guest (the packet is sent to the members
`xnet_hle_vote_members` lists). `pending_test.sh` stops the guest as soon
as the pending credit line appears (the teardown kills the guest's
`td4_stay.sh`, which would otherwise wait for a race the stopped host no
longer starts).

## Host campaign step (run campaign-20261226-165315)

With `BO3_COOP_HOST_NEXT=1` the mod itself takes the host's campaign step
instead of the lab's `host_options.py`: the host's campaign state is the
manifest plus the host profile; the next campaign event is the first
manifest event that is still **open** in the host's profile and has **no
gold** yet. When the host is in a plain game lobby (flow `0x590`, state
`0x01`, 90 flips after entering it, lobby view `lv.name[0]` =
`xnet_hle_gamertag()`) and has not applied an event for this lobby visit:

1. find the track's index in the title's 36-track key table
   (`0x0039EBC0`, 8 bytes each: lo, hi) and set its flag in the offered
   tracks array (`0x44D0CC`, count `0x44D164`) if not set, so the Options
   page would list it too;
2. write the event's track pair and laps into the lobby request block
   `0x55DE80`: `w3` (block + `0x0C`) = track A, `w8` (block + `0x20`) =
   track B, top byte of `w7` (block + `0x1C`) = laps;
3. write the race key globals `0x463BD8/DC` and set the
   options-page-returned flag `0x55CBA8` (`scr + 8`) — the same three things
   `vote.c`'s `host_apply` does for its winning track; the title's own lobby
   update then sends the request to the guests.

Log: `campaign flip=2838: host next event 4 'US/C2_V2 - Race (World Tour
event 4)' -> lobby request track C4E45000:C4BD58A3 laps 2 (offered track 3,
w7 03000000 -> 02000000)`, followed by the probe's
`flip 2838 lobby-req ... C4E45000 ... 02000000 C4BD58A3 ...`.

`bash tools/coop/campaign_test.sh` with the lab manifest
`tools/coop/lab_campaign_auto.txt` (event 0 3 laps, event 4 **2 laps**):
fresh profile + seeds 0,1,2,3, no `host_options.py`, no
`BO3_COOP_LAB_TRACK`. The host applies event 4 with 2 laps itself; the guest
joins with the code; GO: host `campaign event 4 ... matched track
C4E45000:C4BD58A3 laps 2 (open=1 old medal=-1)` (the 2 laps come from the
mod's `w7` write via `s_last_laps`), guest `host-announced campaign event
4 ... matched track C4E45000:C4BD58A3 laps 2 (open=1 old medal=-1)` (the
host announces the event on the side channel; before that existed the guest
line read `laps unknown`); host 1st, guest 2nd (host car `0074A7C0`), both
`medals changed: 4:-1>3`, open 7 -> 9, both autosave. `PASS: the host's
campaign step put event 4 (C4E45000:C4BD58A3, 2 laps) into the lobby itself;
both copies credited it.`

Notes: the next-event choice needs the event open on the host; the
"campaign state" is still derived from the manifest order + host profile
medals + journal (there is no separate campaign save file yet, and the host
stays the authority because only its profile selects the event). Leaving
the lobby (race, results) re-arms the step for the next lobby visit.

### Two races in one session (run campaign2-20261226-171256)

`bash tools/coop/campaign2_test.sh` with
`tools/coop/lab_campaign_auto2.txt` (event 0 3 laps, event 4 2 laps,
event 6 1 lap), `RACES=2` stay mode, `BO3_COOP_HOST_NEXT=1` on both copies:

1. Lobby 1: `campaign flip=2904: host next event 4 ... -> lobby request
   track C4E45000:C4BD58A3 laps 2 (offered track 3, w7 03000000 ->
   02000000)`. Race 1 GO: host `campaign event 4 ... matched track
   C4E45000:C4BD58A3 laps 2`, guest `host-announced campaign event 4 ...
   matched track C4E45000:C4BD58A3 laps 2` (the run that first passed this
   test predates the announcement and logged `laps unknown` on the guest;
   the script now expects the host-announced line); host 1st (own car
   `0073A1D0`), guest 2nd (host car `0074A7C0` at that point); both
   `eval done ... medals changed: 4:-1>3`, open 7 -> 9, both autosave.
2. Stay flow takes both copies back to a re-made coded game (`[STAY] in the
   lobby of 'HostS' as the host/guest`, flow 5D0 -> 590). Leaving the lobby
   re-armed the campaign step.
3. Lobby 2: `campaign flip=6900: host next event 6 'US/C1_V2 - Race (World
   Tour event 6)' -> lobby request track 9F445000:C4BD587D laps 1 (offered
   track 1, w7 02000000 -> 01000000)`.
4. Race 2 GO: host `campaign event 6 ... matched track 9F445000:C4BD587D
   laps 1 (open=1 old medal=-1)`, guest `host-announced campaign event 6 ...
   matched track 9F445000:C4BD587D laps 1`; host 1st, guest 2nd (winner
   `0074A7C0`); both `medals changed: 6:-1>3`, open 9 -> 10, both autosave
   a second time. `PASS: one session advanced on its own from
   event 4 (2 laps) to event 6 (1 lap) and both copies credited each event.`

The first attempt (`campaign2-20261226-170442`) failed before the race: the
guest's car-select `a:400` press from `td4_stay.sh` was not taken and the
guest never printed its lobby line; the identical rerun worked, so that is
lab-script flakiness, not the campaign step.

## Host campaign event announcement (run eventsync-20261226-173133)

The side channel carries two packet kinds, told apart by `d[3]`:

- `d[3] = 0`: the host's credit mask (pending credit, previous section);
- `d[3] = 1`: the host's campaign event for this lobby: `d[4]` = event
  index 0..72, `d[5]` = laps 1..9. It comes from the event the host
  campaign step applied (`s_camp_last_ev`); the host repeats it every 20
  flips in the lobby alongside the mask. Host log: `credit sync flip=4560:
  host announcing campaign event 4 (2 lap(s)) to 1 member(s)`.

The guest's side callback stores it (`credit sync: host 82D6400A announced
campaign event 4 (2 lap(s)) for this lobby`) and forgets it when it enters a
new lobby (flow `0x590` transition). At the GO, with `BO3_COOP_CREDIT=auto`
and a manifest, the guest first checks the announcement: if it is a
manifest event whose track pair equals the race's track key pair, that event
and the announced laps are used directly (`race arm flip=4042:
host-announced campaign event 4 'US/C2_V2 - Race (World Tour event 4)'
matched track C4E45000:C4BD58A3 laps 2 (open=1 old medal=-1)`); otherwise it
falls back to the manifest track-pair match as before (the `laps unknown`
path, e.g. a host that picked the track via the Options page in the lab).
The campaign tests now expect this line on the guest.

`bash tools/coop/event_sync_test.sh` with
`tools/coop/lab_campaign_samepair.txt` (decoy event 14 at 1 lap listed
before event 4 at 2 laps on the same track pair `C4E45000:C4BD58A3`): the
host campaign step skips the decoy (event 14 is not open in the seeded
profile) and picks event 4; the host's manifest pick at GO skips the decoy
because of its 1 lap; the guest takes the announced event 4 (2 laps)
instead of the first manifest line with the pair (which would be event 14,
locked -> unlock gate refusal). Both credit event 4 (`-1 -> 3`, open
7 -> 9) and autosave; no `medals changed: 14`. `PASS: the guest took the
host-announced event 4 (2 laps) despite the decoy event 14 sharing its
track pair; both copies credited event 4.`

Caveat: the announcement is only sent when the host uses the campaign step
(`BO3_COOP_HOST_NEXT=1`); a host that picks the track by hand still leaves
the guest matching by track pair only.

## Finish order: the first across the line credits at once (run late-20261226-180516)

`bash tools/coop/late_winner_test.sh`: fresh profile + seeds 0,1,2,3 +
`BO3_COOP_LAB_TRACK=3`, host_options picks event 4 with 3 laps; the guest is
forced to finish (place 2) 300 flips after its GO, the host (place 1) only
600 flips after its GO (42.633 s race time).

- Guest: `force finish ... flip 4270, 300 flips after the GO: place 2,
  phase 3`, `FINISH: place=2/2 time=20.867`, `finish flip=4270: no 1st
  place in the racer table yet (local place=2); waiting`; 8 flips later the
  title's place sorter has put the lone finished car at place 1:
  `racers change flip=4278 ... local 0073A1D0 phase=3 place=1` ->
  `winner: racer slot 1 obj=0073A1D0 (local place=1) flip=4278` -> credit
  event 4 (`-1 -> 3`, open 7 -> 9), autosave.
- Host: `force finish ... flip 7139, 600 flips after the GO: place 1,
  phase 3`, `FINISH: place=1/2 time=42.633`, winner own car `0073A1D0`,
  credit event 4 (`-1 -> 3`), autosave.
- `PASS: the guest (forced 2nd, first across the line) credited event 4 at
  once via the title's place 1 on the lone finisher (gap 8 flip(s)); the
  host finished 1st later and credited then; both autosaved.`

So in a two-car online race the first finisher becomes place 1 in the
title's racer table straight away: the OR credit on that copy does not wait
for the other player, and the still-racing copy credits at its own finish
(own car 1st, or the remote car seen as 1st if it finished first). The
720-flip retry window only covers the few flips until the sorter runs; an
idea to extend it to 7200 flips was tried and reverted (not needed). The
finished copy stays in the results flow (`0x178`) until the other player
finishes, and the guest's `td4_stay.sh` keeps pressing Continue on both
results until both autosaves are written. A first attempt with the host at
GO+1300 (`late-20261226-174737`, 89 s race time, ~5 min wall at ~3 fps while
the guest sat on the results) was too long for `POST_TRIES=8`: the guest's
script gave up before the host's finish and the host autosave was never
driven; the test now uses GO+600 and `POST_TRIES=24 POST_STEP=60`.

## Default (normal-play) configuration (run default-20261226-182258)

The mod is now **on by default**; no `BO3_COOP_*` flag is needed to play:

- `BO3_COOP=0` (or `off`) turns it off completely (a clean game).
- `BO3_COOP_PROBE=1` (or `BO3_COOP_VERBOSE=1`) gives the full development log
  (every `[COOP]` line the lab tests grep). Without it only the important
  lines are printed (`CPLOGI`): campaign manifest and host campaign step,
  race arm, winner/FINISH, the credit outcome lines, journal recovery,
  evaluation with changed medals, side-channel announcements / pending
  credit, and the `xl:` code-entry cursor line (needed by the code typer).
- `BO3_COOP_CREDIT` unset = `auto` (credit the manifest event matching the
  race); `off` / `none` / `0` = no credit; a number forces that event.
- `BO3_COOP_HOST_NEXT` unset = on (the host campaign step picks the next
  manifest event in the lobby); `0` / `off` = off. The lab tests that pick
  the track by hand with `host_options.py` (`credit_test.sh`,
  `credit_event_test.sh`, `journal_test.sh`, `pending_test.sh`,
  `late_winner_test.sh`) now pass `BO3_COOP_HOST_NEXT=0`; the campaign and
  event-sync tests keep `BO3_COOP_HOST_NEXT=1`.
- Lab-only shortcuts stay env-gated: `BO3_COOP_LAB_GOLD`,
  `BO3_COOP_LAB_TRACK`, `BO3_COOP_LAPS`, `BO3_COOP_FORCE_FINISH`,
  `BO3_COOP_FORCE_PLACE`.
- Manifest: `BO3_COOP_CAMPAIGN` or `coop_campaign.txt` in the working
  directory, else beside the exe. Journal: `BO3_COOP_JOURNAL`, else
  `coop_journal.txt` in the save folder.

`bash tools/coop/default_test.sh` (user profile `build/td3/saves-ref`, lab
manifest `tools/coop/lab_campaign_event14.txt`, no probe/credit/host-next
flags, only the forced finish): the host's default campaign step took event
14 itself (`campaign flip=2894: host next event 14 ... -> lobby request track
C4E45000:C4BD58A3 laps 1 (offered track 3, ...)`), announced it
(`credit sync flip=4640: host announcing campaign event 14 (1 lap(s)) to 1
member(s)`); the guest took the announcement (`host-announced campaign event
14 ... matched track C4E45000:C4BD58A3 laps 1 (open=1 old medal=-1)`); both
credited event 14 (`-1 -> 3`, open 17 -> 19), journals show `CREDIT event=14
a=-1 b=3 c=19`, both autosaved. Neither log has verbose `flip ... flow` /
`flip ... lobby:` lines. `PASS: with no mod env flags the host chose event
14 itself, the guest took the announcement and both credited it (-1 -> 3).`

## Campaign ticker in the lobby (run ticker-20261226-184011)

The co-op campaign now shows its event in the lobby's own status line
(`online.c` `status_tick` -> `lobby_line`, the ticker text at the top of
the lobby screen):

- `bo3_coop_probe_ticker(out, n)` (coop_probe.c, declared in coop_probe.h)
  builds the short upper-case text `COOP E<event> <laps>L` from the event
  the host campaign step applied in this lobby (`s_camp_last_ev`) or, on a
  guest, the event the host announced (`s_host_ev` / `s_host_ev_laps`); 0
  when the mod is off or there is nothing to show.
- `status_tick` appends ` - COOP E14 1L` to the title's status text when it
  fits in the title's line buffer (`LINE_UNITS - 1` = 63 UTF-16 units), and
  logs `[COOP] ticker: '<text>'` when the text changes.

Observed in the lab (default mod, user profile + `lab_campaign_event14.txt`):

```
host : 'CODE VL8TB - HOST: PRESS START WHEN READY - COOP E14 1L'
guest: 'CODE VL8TB - WAITING FOR THE HOST - COOP E14 1L'
```

The suffix is dropped while the status is longer (e.g. `CODE VL8TB -
WAITING FOR PLAYERS 2/6 - 1 PICKING A CAR`, 53 chars) and comes back when
it fits again. A captured host frame shows the title drawing the ticker
line `CODE VL8TB - HOST: PRESS START WHEN READY - COOP E14 1L`; the same
frame's bottom line reads `...own Northbound - 1 Lap - No series lock` /
`Single Race - ...`, confirming the chosen track US/C2_V2 =
`C4E45000:C4BD58A3` is **Downtown Northbound** and the 1 lap came through.

`bash tools/coop/ticker_test.sh` PASS (`runs/coop/ticker-20261226-184011`,
frame `host/burst-tk/fb_flip_05499.png`): `PASS: both lobbies show the
campaign event in the ticker ('... - COOP E14 1L').`

### Campaign status in the lobby ticker (2026-12-27)

The ticker now carries the local profile's campaign progress:
`COOP E<event> <laps>L <done>/<total>` (e.g. `COOP E14 1L 1/2` on the user
reference profile + `lab_campaign_event14.txt`; `COOP E4 2L 0/30` on a fresh
profile), where `<done>` = manifest events that are gold in the local
profile (`profile + 0x386 + event == 3`) and `<total>` = the manifest's
event count (`cp_campaign_progress` in `coop_probe.c`). The worst case
`COOP E72 9L 30/30` is 17 characters; with the title's 41-character coded
host status the line is 61 units (`LINE_UNITS - 1` = 63).

When the host campaign step finds no next campaign event, the host ticker
says `COOP ALL DONE` (every manifest event gold) or `COOP NO OPEN EVENT`
(the rest of the manifest is locked in the host's profile:
`campaign flip=... host has no next campaign event (all campaign events
gold|no campaign event open)`), and the host announces that state on the
side channel (`d[3]=1, d[4]=0xFF, d[5]=1` all gold / `2` none open), so the
guest shows the same text (`credit sync: host <id> announced no next
campaign event (...)`). While the campaign step is on and found nothing the
manual-pick fallback is skipped, so a lobby request that happens to equal a
manifest line (e.g. the default `C4BD4000:C4BD58A3` at 3 laps = event 11)
is not announced as that event.

- `ticker_test.sh` PASS with the progress suffix (`runs/coop/ticker-20261227-085713`):
  host `CODE PRGWF - HOST: PRESS START WHEN READY - COOP E14 1L 1/2`,
  guest `CODE PRGWF - WAITING FOR THE HOST - COOP E14 1L 1/2`.
- `campaign_ui_test.sh` PASS (`runs/coop/campaignui-20261227-090402`):
  fresh profile + `BO3_COOP_LAB_GOLD=0` (event 0 gold, the rest of the
  manifest locked): host `campaign flip=2878: host has no next campaign
  event (no campaign event open)`, ticker `CODE KNJ4R - HOST: PRESS START
  WHEN READY - COOP NO OPEN EVENT`; guest `credit sync: host 53C3400A
  announced no next campaign event (no campaign event open)`, ticker
  `CODE KNJ4R - WAITING FOR THE HOST - COOP NO OPEN EVENT`. Then a host with
  `BO3_COOP_LAB_GOLD_ALL=1` (every manifest event gold, only the
  non-campaign event 1 not): `host has no next campaign event (all campaign
  events gold)`, ticker `CODE TPCSY - HOST: PRESS START WHEN READY - COOP
  ALL DONE`.

### QUICK PLAY lobbies: the track vote stays off while the campaign step owns the track (2026-12-27)

In a QUICK PLAY-made game (`quickplay.c` `bo3_quickplay_lobby_frame`, host
copy only) Takedawn's track vote runs once two players are in the lobby and
ready (`vote.c` `bo3_vote_host_frame`): the title's question box offers
random tracks, the winner's track is written into the lobby request after
15 s (`host_apply`) and the vote replaces the quick play countdown until then
("the track vote replaces the countdown in these games"). With the co-op
mod's host campaign step on (default), the campaign step had already written
the event's track/laps/class, and a vote would then replace the track with a
random one (while laps and the series lock stayed the campaign's), leaving a
race the manifest could not credit.

Fix: `bo3_vote_host_frame` asks `bo3_coop_probe_vote_block()` (coop_probe.c)
before it starts a vote; it returns 1 when the mod is on and the host
campaign step is on (`BO3_COOP_HOST_NEXT` not 0). Then the vote sets
`s_novote` with `[VOTE] the co-op campaign owns the lobby's track: no vote in
this game` and returns -1, so `quickplay.c` runs its own countdown and the
race is the campaign event. With the mod off or `BO3_COOP_HOST_NEXT=0` (lab
manual track) the vote runs as before (`credit_test.sh` and the early
`credit-*` runs show `[VOTE] host: round ...`).

`bash tools/coop/quickplay_campaign_test.sh` PASS
(`runs/coop/quickcamp-20261227-104704`): QUICK PLAY (no game code), fresh
profile + `BO3_COOP_LAB_GOLD=0,1,2,3`, default manifest: host `[VOTE] the
co-op campaign owns the lobby's track: no vote in this game` (no `[VOTE]
host: round`, no vote box), `campaign flip=2611: host next event 4 'Downtown
Northbound - Race (World Tour event 4)' ... laps 2 ... -> 02000200)
series=2`, `lobby-req ... C4E45000 ... 02000200 C4BD58A3`, ticker `HOST:
PRESS START WHEN READY - COOP E4 2L 1/30` then `STARTING IN 4 S ...`; guest
`announced campaign event 4 (2 lap(s))`, ticker `WAITING FOR THE HOST - COOP
E4 2L 1/30`; race armed as event 4 on both copies, both credited event 4
(-1 -> 3, open count 9) and autosaved.

### Campaign card in the lobby: the host chooses the event (2026-12-27)

When the host's campaign step has several open, not-gold manifest events
(up to `CP_CARD_MAX` = 4) it opens the title's own question box (0x550DA0,
the kind the track vote uses) as a small menu: the heading
`CO-OP WORLD TOUR <done>/<total> - CHOOSE EVENT`, one row per event
`E<event> <TRACK NAME> <laps>L` (at most 30 characters: `E4 DOWNTOWN
NORTHBOUND 2L`, `E6 WATERFRONT EASTBOUND 1L`, `E8 KINGS OF THE ROAD EASTBO
1L`). The d-pad moves the box's cursor (vertical: Down/Up; the title's own
box input `sub_000CD2A0`), A picks the row (select sound, box closed), B
dismisses (row 0), and `BO3_VOTE_CARD_MS` (9 s) picks the row the cursor is
on (row 0 = the next event) so an untouched lobby behaves as before. While
the card is up the host's START is held (`bo3_vote_holds_start`). With one
candidate the event is applied directly (no card); with none the
`COOP ALL DONE` / `COOP NO OPEN EVENT` states as before.

- `vote.c`: the card mode (`bo3_vote_card_show` / `_poll` / `_close`, vote.h)
  reuses the vote box's text memory (heading at MEM_HEAD, rows at MEM_ROW0),
  `box_call_open` (BX_YESNO), node allocation and row drawing (`bo3_vote_row`
  reads the same rows); it only opens when no vote, notice or title box is
  up; if the title opens or replaces the box the card yields row 0; the
  lobby frame leaves the box alone while the card is up. The input wrapper
  (`bo3_vote_input`) handles A/B for the card when `s_card` is set.
- `coop_probe.c`: candidates are the manifest events open in the host profile
  with medal < 3, in manifest order, up to 4; `cp_campaign_apply()` holds the
  request/offered-track/series-lock writes and the `campaign flip=... host
  next event ...` log (unchanged); the card logs `campaign flip=... host card
  with 3 open campaign event(s): ... (heading '...')` and after the pick
  `campaign flip=... host chose campaign event 6 '...' (card row 1 of 3)`.
  While the card is up nothing is announced to the guest (`s_camp_decided`
  gates the announcement, so the previous lobby's event is not re-sent).
  Captured frame (`runs/coop/card-20261227-171440/host/burst-card`): heading
  and rows as above, the highlighted row with the cursor arrows.
- Matching tightening found while testing: the guest that has no lobby
  request lap byte now takes the race's own total laps at the GO
  (`car + 0x1394`, the race module lap count) for manifest matching instead
  of the track pair alone, and no pair fallback happens when the host
  announced `no next campaign event` (a 3-lap Silver Lake race no longer
  credits the 2-lap event 0 on the guest).
- `credit_test.sh` now passes the lab manifest `lab_campaign_auto.txt` (event
  0 at 3 laps): the QUICK PLAY lobby's vote can only pick Silver Lake
  Southbound, raced at the track's default 3 laps, while the real manifest's
  event 0 has the measured 2 laps; the test also matches the current
  `credit: after evaluation:` line (`pending=0 medal=0/1`).
- `bash tools/coop/campaign_card_test.sh` PASS
  (`runs/coop/card-20261227-171919`): part A, fresh + `BO3_COOP_LAB_GOLD=0,1,2,3`:
  `[VOTE] campaign card open: 3 row(s), heading 'CO-OP WORLD TOUR 1/30 -
  CHOOSE EVENT'`, `campaign flip=2869: host card with 3 open campaign
  event(s): E4 DOWNTOWN NORTHBOUND 2L | E6 WATERFRONT EASTBOUND 1L | E8
  KINGS OF THE ROAD EASTBO 1L (heading '...')`, frame
  `host/burst-card/fb_flip_02967.bmp`; pad Down + A: `campaign card: row 1
  picked`, `campaign flip=2979: host chose campaign event 6 'Waterfront
  Eastbound - Face-Off (World Tour event 6)' (card row 1 of 3)`, `host next
  event 6 ... 9F445000:C4BD587D laps 1 ... -> 01000200) series=2`,
  `lobby-req ... 9F445000 ... 01000200 C4BD587D`; guest announced event 6
  (ticker `CODE SKXJC - WAITING FOR THE HOST - COOP E6 1L 1/30`), race armed
  as event 6 on both, both credited 6 (-1 -> 3, open count 9) and autosaved
  (the first run had no `BO3_COOP_FORCE_FINISH` on the guest, so the guest
  finished naturally: `FINISH: place=1/2 time=139.300 best=135.400 laps=1`).
  Part B (host only, no press): `campaign card timeout: row 0`, `host chose
  campaign event 4 ... (card row 0 of 3)`, `host next event 4 ...
  C4E45000:C4BD58A3 laps 2 ... -> 02000200) series=2`, `lobby-req ...
  C4E45000 ... 02000200 C4BD58A3`.
  Note the box shows the rows vertically with the cursor moved by Down/Up
  (the title's box input `sub_000CD2A0`; Right does nothing).
- `bash tools/coop/campaign_full_test.sh` PASS with the card
  (`runs/coop/campaignfull-20261227-174938`): first lobby, fresh + gold
  0,1,2,3: card with 3 rows, no press: `campaign card timeout: row 0`,
  `host chose campaign event 4 ... (card row 0 of 3)`; race 1 credited;
  second lobby: card with 2 rows (6 and 8 open), timeout row 0 -> `host
  chose campaign event 6 ... (card row 0 of 2)`; race 2 credited; both
  copies autosaved.
- `bash tools/coop/credit_test.sh` PASS with the fix
  (`runs/coop/regression-20261227-174048`): QUICK PLAY + `BO3_COOP_HOST_NEXT=0`
  + `lab_campaign_auto.txt`: `[VOTE] host: round 1 ... SILVER LAKE
  SOUTHBOUND`, `[VOTE] host: track 4 goes out by the title's update`, host
  `host manual lobby track EA5D4000:C4BD58C9 laps 3 -> campaign event 0`,
  both copies credit event 0 and autosave.
- Early regression with the previous binary (`runs/coop/regression-20261227-163238`):
  `default_test.sh` PASS and `campaign2_test.sh` PASS (single-candidate
  lobbies apply directly, no card); the first `credit_test.sh` run there
  failed on the laps mismatch (3-lap vote race vs 2-lap event 0) and showed
  the guest crediting by track pair while the host did not - fixed by the
  matching tightening above and the lab manifest.

### CO-OP WORLD TOUR in the main menu (2026-12-29)

The co-op campaign has its own main-menu line: **CO-OP WORLD TOUR**, listed
right below TAKEDAWN ONLINE while online play is on (`xnet_hle_on() != 0`;
online/internet or local network). Offline the menu stays the title's five
lines and QUIT.

- **Main menu** (`src/game/mainquit.c`, `mainquit.h`): `bo3_mainquit_layout`
  is now online-sensitive: online 7 lines (0..4 the title's, 4 = CO-OP WORLD
  TOUR inserted below TAKEDAWN ONLINE, Driver Details moved to 5, QUIT 6);
  offline 6 lines (title's 5 + QUIT 5). `bo3_mainquit_coop_line(online)` =
  4 / -1. `mq_items` copies the titles items/descriptions into the block (7
  items, CO-OP and QUIT labels/descriptions ours: "CO-OP WORLD TOUR" /
  "PLAY THE WORLD TOUR TOGETHER"), logs `[MENU] main menu: QUIT listed` and
  `[MENU] main menu: CO-OP WORLD TOUR listed`. `mq_select` on CO-OP puts the
  cursor on the title's line 3 (`BO3_XL_MAIN_LIVE_LINE`) for the title's own
  code to read and calls `bo3_xboxlive_coop_request(1)`: the title's own A
  on TAKEDAWN ONLINE is what starts the online flow. TAKEDAWN ONLINE calls
  `bo3_xboxlive_coop_request(0)` (the four lines). Driver Details moved to
  line 5 is outside the title's next-page switch (0..4), so the cursor is
  put on 4 for the title; the title saves the line it read in the page, so
  `s_return_line` (consumed in the next `mq_items`) puts the cursor back on
  the line the player used when the menu is built again (CO-OP 4, Driver
  Details 5). The title's flow after line 3: `SELECT GAMERTAG` page (A to
  continue, as TAKEDAWN ONLINE) → online page (`screen main-menu -> gamertag`
  → `xbox-live` in the onlinebot probe).
- **Co-op page** (`src/game/xboxlive.c`, `xboxlive.h`): the title's online
  page object in its co-op mode (`s_coop_req` from the menu, consumed in
  `xl_head` when the title builds the page; `s_coop_page` kept while the
  title rebuilds the page itself: join returns, code entry left, CREATE GAME
  left, lobby left; `xl_back` resets it and logs `leaving the CO-OP WORLD
  TOUR page`). Heading: `xl_head` points the page title at "CO-OP WORLD
  TOUR" (the top-right heading slot the entry already overrides with "JOIN
  WITH CODE"). Two lines (`XL_COOP_HOST` 0, `XL_COOP_JOIN` 1): `HOST A
  CO-OP GAME` (the CREATE GAME flow: `xl_create_new("HOST A CO-OP GAME")`,
  log `HOST A CO-OP GAME chosen (code XXXXX, a public game)`) and `JOIN WITH
  CODE` (`xl_entry_begin`, the code entry). `xl_create_new`/`xl_entry_begin`
  are the former inline branches, shared with the four-line page. Cursor
  mapping `bo3_xboxlive_coop_cursor`: a page cursor saved by the title
  (`XL_JOIN` after the entry was left, `XL_CREATE` after CREATE GAME was
  left) maps to row 1 for `XL_JOIN`, else row 0. `xl_items` logs `CO-OP
  WORLD TOUR page: two lines listed (HOST A CO-OP GAME, JOIN WITH CODE)`.
- **Description line** (`onlinedesc.c/h`): `bo3_onlinedesc_page(entry, coop)`
  shows `YOUR OWN CO-OP GAME - SHARE THE CODE` on row 0 and `A FRIEND'S
  CO-OP GAME BY ITS CODE` on row 1 (with the counts when known); the four
  lines' message is cleared on the co-op page.
- **Screens** (headless shots, run `menu-20261229-192032`): the main menu
  with 7 lines (`coopmenu_main.bmp`), the co-op page (`coopmenu_page.bmp`:
  heading CO-OP WORLD TOUR top right, HOST A CO-OP GAME highlighted, JOIN
  WITH CODE below, description line at the bottom) and the host lobby
  (`coopmenu_lobby.bmp`: `CO-OP WORLD TOUR E0 2L 0/60 - CODE 3TEWW - HOST:
  SEND CODE`). In a headless run the big red logo at the top left still
  says XBOX LIVE: that is the heading string table the heading font's W
  patch replaces with TAKEDAWN ONLINE, and headfont is off in headless
  builds; the windowed game shows TAKEDAWN ONLINE there (the page heading
  top right is CO-OP WORLD TOUR).
- **Tests**: unit tests `tests/mainquit` (online 7/quit 6/coop 4, offline
  6/quit 5/coop -1) and `tests/xboxlive` (co-op rows and cursor mapping)
  updated: `bo3_mainquit_test` and `bo3_xboxlive_test` PASS. New
  `tools/coop/menu_coop_test.sh` (~5.5 minutes, wrapper around
  `tools/headless/coopmenu_scene.sh`; `RECOMP_ONLINE=lan`): PASS, run
  `menu-20261229-192032`. `run_nav` (215 s): menu lists CO-OP WORLD TOUR and
  QUIT; down x4, A → `CO-OP WORLD TOUR chosen`, probe screens main-menu ->
  gamertag → xbox-live, page lists the two lines; down, A on JOIN WITH CODE
  → code entry up (`the code entry is up`); B → entry left, page listed
  again, cursor back on row 1 (A reopens the entry: `JOIN WITH CODE chosen`
  x2, `the code entry is up` x2); B → `leaving the CO-OP WORLD TOUR page`,
  main menu built, cursor put back on CO-OP WORLD TOUR (A opens the co-op
  page again without moving); B, up, A on TAKEDAWN ONLINE → `four lines
  listed` and no new co-op page line; B, down x2, A on DRIVER DETAILS (line
  5) → screen main-menu -> unknown, not `CO-OP WORLD TOUR chosen`; B →
  cursor back on Driver Details (A leaves again); B, down, A on QUIT (line
  6) → `QUIT chosen`, `[QUIT] asked for: the main menu` (a headless run has
  no window event loop to end by itself; `mainquit_scene.sh` with a window
  checks the exit). `run_host` (111 s): CO-OP WORLD TOUR, A on HOST A CO-OP
  GAME (code 3TEWW) → `CREATE GAME: the title's create state`, `name page
  skipped`, `[NET] game created` → lobby line `CO-OP WORLD TOUR E0 2L 0/60 -
  CODE 3TEWW - HOST: SEND CODE` (`campaign flip=2690: host next event 0
  'Silver Lake Southbound - Race (World Tour event 0)'`).
- **Scene scripts**: `scene_lib.sh` gets `main_menu_coop_listed`,
  `to_driver_details [flips]` and `main_menu_details_to_row1` (Driver
  Details is line 4, or 5 when the CO-OP line is listed: the log says so);
  `to_garage.sh`, `profile_details.sh`, `menu_entry_scene.sh`,
  `custom_level_scene.sh`, `custom_music_scene.sh`, `custom_start_scene.sh`,
  `soundtrack_restart_scene.sh`, `modstab_scene.sh` and
  `music_folder_change_scene.sh` use them (single-event navigations from
  Driver Details were 3 ups; 4 when the CO-OP line is listed).
  `mainquit_scene.sh` and `bo352_mainmenu.sh` move onto the last line / up
  from line 5: down x6 to QUIT online, and bo352_mainmenu checks every line
  above QUIT (0..5).
- Earlier failed runs kept the findings: `menu-20261229-190617` (the flow
  goes through the title's SELECT GAMERTAG page, A needed),
  `menu-20261229-190859` (headless QUIT does not end the process; a host
  alone shows HOST: SEND CODE, HOST: PRESS START needs a guest's car).

### Co-op UI: co-op lobby line and result notice (2026-12-29)

The co-op campaign is visible in the lobby like part of the title:
- **Co-op lobby line** (`online.c` `status_tick`, `lobbystatus.c`
  `bo3_status_coop_line`, `coop_probe.c` `bo3_coop_probe_lobby_badge`): when
  the mod has an event for the lobby (host: campaign step applied / manual
  pick; guest: host announcement) the whole title status line is the co-op
  one, fitted to the 63-character `LINE_UNITS` (64) line:
  `CO-OP WORLD TOUR E0 2L 0/60 - CODE 7K2MX - HOST: SEND CODE` (host alone,
  after picking its car), `... - HOST: PRESS START`, `... - WAITING FOR HOST`,
  `... - PICKING A CAR`, `... - PICK A CAR` (car-series change, lobby state
  0x0F), `... - STARTING`, `... - STARTING IN N S`, `... - WAITING FOR
  RACERS`; Road Rage events show `RR` (`E14 RR 0/60`); no next event:
  `ALL EVENTS DONE` / `NO OPEN EVENT` (`CO-OP TOUR - ALL EVENTS DONE - CODE
  7K2MX - HOST: PRESS START` when the full `CO-OP WORLD TOUR` prefix would
  overflow). A vote (`in.voting`) or an unreachable peer keeps the title's
  own status line plus the old short `COOP ...` suffix (fallback).
- **Result notice** (`vote.c`: the campaign card box generalized with
  `s_card_mode` 0 card / 1 notice, `bo3_vote_notice_show/poll/active/close`,
  A or B closes, `BO3_VOTE_NOTICE_MS` 8000 ms): after a race, back in the
  plain lobby, the title's box shows `CO-OP WORLD TOUR - RESULT`, the event
  label (same as the card row: `E4 US/C2_V2 2L`, `E0 SILVER LAKE SOUTHBOUND
  2L`, `E14 DOWNTOWN NORTHBOUND RR`), the outcome (`GOLD/SILVER/BRONZE MEDAL
  - CREDITED`, `NO MEDAL - NOT CREDITED`, `LOCKED EVENT - NO CREDIT`, `ALREADY
  COMPLETED - <medal>`) and a detail row (`BEST LAP %.3f S`, `TAKEDOWNS %d -
  TARGET %d/%d/%d`, `FINISHED 1ST/2ND`, `FROM AN EARLIER RACE` for a pending
  credit from the host mask). It is armed on every credit path (staged / no
  medal / locked / already / pending credit in the lobby) and opened
  `cp_result_notice_tick` after 60 stable plain-lobby flips: the title opens
  its own welcome box a few frames after the return to the lobby, and a
  notice opened before it (after 10 flips was tried first) was replaced by
  it (runs `notice-20261229-061134`). The host campaign step returns while
  `bo3_vote_notice_active()`, so the notice comes first, then the next
  event / the campaign card; START stays held while the box is up.
- Tests: `tools/coop/notice_test.sh` PASS (`regression-20261229-062259`):
  event 4 forced finish, both copies log `result notice: event 4: E4 US/C2_V2
  2L | GOLD MEDAL - CREDITED | FINISHED 1ST/2ND`, the box opens in the lobby
  (`[VOTE] notice open: 3 row(s), heading 'CO-OP WORLD TOUR - RESULT'`), no
  press, 8 s timeout (`[VOTE] notice timeout`, closed), then the host applies
  `host has no next campaign event (all campaign events gold)`; both lobbies
  show `CO-OP TOUR - ALL EVENTS DONE ...`; the lobby line before the race was
  `CO-OP WORLD TOUR E4 2L 1/2 - CODE ... - HOST: SEND CODE`. `ticker_test`
  PASS (new line, `HOST: SEND CODE` / `WAITING FOR HOST`), `campaign_ui_test`
  PASS (`CO-OP ... NO OPEN EVENT` / `ALL EVENTS DONE`), `campaign_card_test`,
  `campaign_test`, `manual_announce_test`, `campaign2_test` (notice between
  race 1 and event 6), `campaign_full_test`, `quickplay_campaign_test` PASS
  (`regression-20261229-062259`, `regression-20261229-071052`).
- `INSTALL.txt`/zip: keyboard keys table (Space = A, Backspace/Esc = B,
  Enter = Start, arrows, F1 overlay) and the co-op lobby line / result notice
  explained; the Windows zip was rebuilt with the new exe.

### Dev build graphics defaults (2026-12-29)

The mod is played from the development build (`bin/burnout3.exe`), which is
not a `BO3_RELEASE` build: `main.c` only gave the desktop first-start picture
(fullscreen, 16:9 + HUD fix, linear filter, render scale 3, SMAA, sharpening
0.30, menu/HUD upscaling 2x, LOD bias auto, far vehicle/scenery detail) to
`BO3_RELEASE_BUILD`, so the mod opened the stock 640x480 4:3 nearest-filter
window and looked broken next to the installed Takedawn.exe. The fork now
gives non-headless development builds the same desktop defaults (`main.c`,
the `else` branch of the fork-runtime picture block no longer guards on
`BO3_RELEASE_BUILD`); `--headless` lab runs keep the stock picture, and a
`settings.toml` value still wins over the defaults. Log check of a normal
launch: `[ENHANCE] render.scale=3 present.filter=linear present.fullscreen=1
... display.widescreen=1 ... present.aspect=auto (16:9)`, `[PRESENT] post
passes: AA SMAA, sharpen 0.30 (1920x1440)`, `[UISCALE] 2D art upscaling on
(2x, super-xbr)`. The Windows zip (`dist/TakedawnCoop-RoadRage-win64.zip`)
was rebuilt with the new exe.

### The campaign step waits for the title's lobby line (2026-12-28)

Found with the 60-event manifest: `campaign_card_test` failed in
`card-20261228-065038` because the host's CREATE GAME code page sometimes
opens the lobby by itself only ~70 flips after the game exists (lobby state
0x01 at flip 2677, the title's own lobby line "Welcome to game HostS" at
2689): the campaign step then applied after its 90-flip settle, opened the
card at 2767 and the 9 s card timeout picked row 0 at 2894 - all before
`td4_host.sh`'s fixed `wait_flips 240` + press `a:400 # this car` (flip
2925, a press in the already open lobby, state 0x03) and its hostready
(3045). On slower starts the title stays on the code page (lobby state
0x00) until the harness press, which is why the earlier runs passed.

- `online.c` / `online.h`: `s_title_line_seq` counts the title's own lobby
  lines ("Welcome to game NAME", the ones `lobby_line` already logs as
  `[NET] lobby line: the title's own text`); `bo3_online_title_line_seq()`
  exposes it.
- `coop_probe.c` `cp_host_campaign`: the 90-flip settle re-arms whenever the
  title writes a new lobby line during the lobby visit, so the card opens
  only after the real lobby (after the title's line, 90 flips later), never
  on the code page.
- `tools/headless/td4_host.sh` (coded CREATE GAME): polls for the title's
  lobby line (up to 400 flips, pressing A only every 30 flips after the
  first 90 while the line is not there) instead of the fixed 240-flip wait +
  unconditional press; hostready is written 30 flips after the line. A press
  in the already open lobby is no longer sent. Also: the online page cursor
  is moved with short presses (`down:120` / `up:120` + 20 flips; a 500 ms
  hold repeated and overshot CREATE GAME, once picking QUICK PLAY and leaving
  `$D/code` empty), and `$D/code` is read after waiting for the
  `CREATE GAME chosen` log line.
- Other lab races found while re-running the older tests (all timing, not
  the mod):
  - `tools/headless/td4_stay.sh` `race()`: the lobby countdown can start the
    race while the burst waits run, so the old "wait for the host's
    `[STAY] the race of` count to grow" loop missed it and pressed START in
    the race (pausing / looping). Now it breaks when either the host's line
    grows or the guest's own `[STAY] the race of` count reaches the race
    number.
  - test scripts grep the game log for `credit: after evaluation` etc. without
    the `^\[COOP\] ` anchor: the toolkit's `[VSH]` lines sometimes land on
    the same stderr line before a `[COOP]` line (seen once in
    `credit-20261228-093708`), which made a credited guest look missing.
  - stale lab tests after the measured laps / Road Rage scope: `pending_test`
    and `journal_test` set event 4 at 3 laps (measured 2; `pending_test`
    PASS in `pending-20261228-083151`, `journal_test` fixed the same way);
    `default_test` used the user profile with event 14 as a Race lab target
    (event 14 is Road Rage now) and now uses the fresh profile + the default
    60-event manifest (event 0, 2 laps, COMP; PASS `default-...` in
    `regression-20261228-105937`); `ticker_test` likewise now uses the fresh
    profile + default manifest and expects `COOP E0 2L 0/60` on both lobbies
    (event 14 is Road Rage with a car class, and the series prompt's longer
    `PICKING A CAR` lines drop the ticker suffix).
- `campaign_card_test.sh` updated for the 60-event manifest: heading
  `CO-OP WORLD TOUR 4/60 - CHOOSE EVENT` (profile events 0..3 seeded gold:
  event 3 is a Road Rage event in the manifest now). PASS in
  `card-20261228-065857` (card at flip 2696, Down+A picked row 1 = event 6
  at 2719, both copies credited event 6 and autosaved; part B timeout picked
  event 4).
- Regression after the 60-event manifest and this gate
  (`runs/coop/regression-20261228-071450`, plus `card-20261228-065857` and
  `pending-20261228-083151`): `campaign_eu_test` PASS (seeding 0..23 gold
  leaves only event 24 open, no card), `campaign_ui_test` PASS,
  `campaign_test` PASS (lab manifest, event 4 at 2 laps),
  `campaign_full_test` PASS (default manifest: event 4, then the second
  lobby card offers E6 / E8 / E5 and the timeout picks E6; both copies
  credit both events), `quickplay_campaign_test` PASS (QUICK PLAY lobby:
  vote blocked, event 4 applied and credited),
  `campaign_asia_test` PASS (event 58), `campaign_card_test` PASS.
  `pending_test` failed in that batch only because it still set the lobby
  to 3 laps for event 4 while the measured event 4 has 2 laps (stale since
  the lap measurement); with `LAPS=2` it PASSes (`pending-20261228-083151`:
  host and guest arm event 4 at 2 laps, the guest is killed at the GO, the
  host credits event 4, and the returning guest gets the pending credit
  from the host's mask: `pending credit ... event 4 applied: medal -1 -> 3`).

## Campaign manifest: the 15 Race events, track names and laps

Track names come from two places, both matching: the title's own lobby
bottom line (frame capture of a host whose campaign step applied the event;
helper `tools/coop/trackname_probe.sh <event> <trackA> <trackB>`) and the
title's track table in memory. The probe's development log dumps all 36
entries once (`cp_dump_tracknames`): key pairs at `0x39EBC0` (8 bytes each),
upper-case names as string numbers at `0x39ECE0` (4 bytes each), string n =
`*(*(*(0x4D532C) + 0xC) + 4n)` as UTF-16 (the same tables `vote.c` reads).
Note the title's string-table pointer is at `0x8018xxxx` (high guest
addresses), so the probe's `ok_ptr` (< 0x08000000) cannot be used on it.

| tlist | pair | name | tlist | pair | name |
|---|---|---|---|---|---|
| 0 | `9F1D4000:C4BD587D` | Waterfront Westbound | 18 | `8FFD4000:67E5FECC` | Vineyard Northbound |
| 1 | `9F445000:C4BD587D` | Waterfront Eastbound | 19 | `90245000:67E5FECC` | Vineyard Southbound |
| 2 | `C4BD4000:C4BD58A3` | Downtown Southbound | 20 | `E91D4000:67E639F4` | Frozen Peak Northbound |
| 3 | `C4E45000:C4BD58A3` | Downtown Northbound | 21 | `E9445000:67E639F4` | Frozen Peak Southbound |
| 4 | `EA5D4000:C4BD58C9` | Silver Lake Southbound | 22 | `0EBD4000:67E63A1B` | Coastal Dream Northbound |
| 5 | `EA845000:C4BD58C9` | Silver Lake Northbound | 23 | `0EE45000:67E63A1B` | Coastal Dream Southbound |
| 6 | `691D4000:C4BD9418` | Lakeside Getaway Southbound | 24 | `8C1D4000:67E64BD6` | Alpine Expressway Westbound |
| 7 | `69445000:C4BD9418` | Lakeside Getaway Northbound | 25 | `8C445000:67E64BD6` | Alpine Expressway Eastbound |
| 8 | `0C1D4000:C4BDA5FA` | Kings Of The Road Westbound | 26 | `B1BD4000:67E64BFC` | Continental Run Eastbound |
| 9 | `0C445000:C4BDA5FA` | Kings Of The Road Eastbound | 27 | `B1E45000:67E64BFC` | Continental Run Westbound |
| 10 | `31BD4000:C4BDA620` | Mountain Parkway Eastbound | 28 | `9F1D4000:505305F5` | Golden City Southbound |
| 11 | `31E45000:C4BDA620` | Mountain Parkway Westbound | 29 | `9F445000:505305F5` | Golden City Northbound |
| 12 | `1F1D4000:67E5FE5A` | Winter City Eastbound | 30 | `C4BD4000:5053061B` | Dockside Northbound |
| 13 | `1F445000:67E5FE5A` | Winter City Northbound | 31 | `C4E45000:5053061B` | Dockside Southbound |
| 14 | `44BD4000:67E5FE80` | Alpine Northbound | 32 | `EA5D4000:50530641` | Island Paradise Northbound |
| 15 | `44E45000:67E5FE80` | Alpine Southbound | 33 | `EA845000:50530641` | Island Paradise Southbound |
| 16 | `6A5D4000:67E5FEA6` | Riviera Northbound | 34 | `691D4000:50534190` | Tropical Drive Eastbound |
| 17 | `6A845000:67E5FEA6` | Riviera Southbound | 35 | `69445000:50534190` | Tropical Drive Westbound |

Earlier four-event table (lobby-bottom-line frames):

| event | order | track pair | tlist | lobby name | frame |
|---|---|---|---|---|---|
| 0 | 0 | `EA5D4000:C4BD58C9` | 4 | Silver Lake Southbound | hostN (earlier) |
| 4 | 3 | `C4E45000:C4BD58A3` | 3 | Downtown Northbound | ticker-20261226-184011 |
| 6 | 4 | `9F445000:C4BD587D` | 1 | Waterfront Eastbound | name-6-20261226-184905 |
| 8 | 5 | `0C445000:C4BDA5FA` | 9 | Kings Of The Road Eastbound | name-8-20261226-185220 |

### Not every f14 = 0 event is a Race: the Face-Off family

The 32-byte PrgData records hold the track key pair (`+0x00`), the event
key pair (`+0x08`), the progression order (`+0x10`), the type field f14
(`+0x14`) and a flag (`+0x18`). The f14 field alone does not separate World
Tour **Race** events from **Face-Off** events: both have `f14 = 0`, 30
regular records in all. They split by the high 16 bits of the event key's
second dword (the name hash):

| f14 | key B >> 16 | kind | regular events |
|---|---|---|---|
| 0 | `0x135D` | Race | 15 |
| 0 | `0x13CD` | Face-Off (1-on-1, win the rival's car) | 15 |
| 1 | | Eliminator | 6 |
| 3 | | Road Rage | 14 |
| 4 | | Special Event / Burning Lap | 16 |

The 7 Grand Prix markers expand to 24 GP rounds (also f14 = 0 in PrgData).
`tools/laps.py` prints these kind counts and the list per kind.

The 15 `0x135D` events are exactly the Burnout Wiki's Race event table
(Compact Silver Lake / Downtown, Muscle Downtown / Lakeside Getaway / Kings
of the Road, Coupe Winter City / Alpine Expressway / Alpine, Sport
Continental Run x2 / Coastal Dream, Super Golden City / Island Paradise /
Tropical Drive x2), and the track Gamedata key lists agree: US/P1_V1 holds
GP(0,1), GP(6,0) and event 18 (`0x135D`, the Muscle Kings of the Road
Westbound Race), US/P1_V2 holds event 8 (`0x13CD`, the Kings of the Road
Face-Off); US/C2_V2 holds event 14 (Road Rage, f14 = 3) and event 4
(`0x135D`, Race).

`coop_campaign.txt` lists the **30 in-scope World Tour events** in
progression order (US 0..23, EU 24..57, Asia 58..72): the 15 Race events
and the 15 Face-Off events. Face-Off is a 1-on-1 race, so the same
1st-place rule applies (`docs/design.md`, "Event-type win rules"); the
title's own evaluation stages the Face-Off medal (and the car unlock) for an
eligible player like any race event. The manifest is generated by
`tools/manifest_gen.py` from PrgData, the measured lap counts
(`tools/wt_laps_measured.tsv`, falling back to the track Gamedata laps) and
the track-name table (the laps below are the measured World Tour values):

| order | event | kind | track (tlist) | name | laps |
|---|---|---|---|---|---|
| 0 | 0 | Race | US/C3_V1 (4) | Silver Lake Southbound | 2 |
| 3 | 4 | Race | US/C2_V2 (3) | Downtown Northbound | 2 |
| 4 | 6 | Face-Off | US/C1_V2 (1) | Waterfront Eastbound | 1 |
| 5 | 8 | Face-Off | US/P1_V2 (9) | Kings Of The Road Eastbound | 1 |
| 9 | 10 | Face-Off | US/M1_V2 (7) | Lakeside Getaway Northbound | 1 |
| 10 | 11 | Race | US/C2_V1 (2) | Downtown Southbound | 3 |
| 13 | 16 | Race | US/M1_V1 (6) | Lakeside Getaway Southbound | 1 |
| 14 | 18 | Race | US/P1_V1 (8) | Kings Of The Road Westbound | 1 |
| 15 | 19 | Face-Off | US/P2_V1 (10) | Mountain Parkway Eastbound | 1 |
| 17 | 21 | Face-Off | US/M1_V2 (7) | Lakeside Getaway Northbound | 1 |
| 21 | 23 | Face-Off | US/P2_V1 (10) | Mountain Parkway Eastbound | 1 |
| 22 | 24 | Race | EU/C1_V1 (12) | Winter City Eastbound | 3 |
| 24 | 27 | Race | EU/C2_V2 (15) | Alpine Southbound | 2 |
| 26 | 29 | Race | EU/P1_V1 (24) | Alpine Expressway Westbound | 1 |
| 28 | 33 | Face-Off | EU/C4_V1 (18) | Vineyard Northbound | 2 |
| 29 | 34 | Face-Off | EU/M1_V1 (20) | Frozen Peak Northbound | 1 |
| 34 | 37 | Face-Off | EU/P2_V2 (27) | Continental Run Westbound | 1 |
| 37 | 40 | Race | EU/M2_V1 (22) | Coastal Dream Northbound | 2 |
| 40 | 44 | Race | EU/P2_V1 (26) | Continental Run Eastbound | 1 |
| 43 | 46 | Face-Off | EU/C2_V2 (15) | Alpine Southbound | 2 |
| 45 | 50 | Race | EU/P2_V2 (27) | Continental Run Westbound | 1 |
| 46 | 52 | Face-Off | EU/P2_V1 (26) | Continental Run Eastbound | 1 |
| 50 | 54 | Face-Off | EU/M1_V2 (21) | Frozen Peak Southbound | 1 |
| 53 | 58 | Race | AS/C3_V1 (32) | Island Paradise Northbound | 3 |
| 54 | 59 | Race | AS/C1_V1 (28) | Golden City Southbound | 3 |
| 56 | 61 | Face-Off | AS/C3_V1 (32) | Island Paradise Northbound | 2 |
| 57 | 62 | Face-Off | AS/C2_V1 (30) | Dockside Northbound | 2 |
| 59 | 64 | Race | AS/M1_V2 (35) | Tropical Drive Westbound | 1 |
| 60 | 65 | Race | AS/M1_V1 (34) | Tropical Drive Eastbound | 1 |
| 62 | 67 | Face-Off | AS/C1_V2 (29) | Golden City Northbound | 3 |

History: the first manifest listed all 30 f14 = 0 events (Race and
Face-Off mixed); the first correction dropped the Face-Offs to keep only
the 15 Race events; then Face-Offs entered scope with the same 1st-place
rule (design.md). The 30 events include same-pair / same-laps pairs again
(10/21, 19/23, 27/46, 37/50, 44/52, 58/61), so the host keeps its
campaign-step event and announces it; a manual pick announces the event it
resolves from the lobby request (next section).

### Lap counts from the track Gamedata

Each track's `Gamedata.bgd` (e.g. `Tracks/US/C3_V1/Gamedata.bgd`) has a track
record at `0x3390`: the track key pair (two little-endian dwords), five zero
dwords, then 15, 20, 6 and the track's default lap count at pair offset
`+0x28`. The values are 3 for the circuits, 2 for the longest tracks
(Lakeside Getaway, Alpine EU/C2, Frozen Peak, Coastal Dream, Tropical
Drive) and 1 for the point-to-point tracks (Kings Of The Road, Mountain
Parkway, Alpine Expressway, Continental Run).

`tools/coop/single_laps_scene.sh` confirms an offline race uses that value:
Single Event > Race, Europe, track 15 = Continental Run Eastbound
(`EU/P2_V1`, Gamedata value 1), first car; the race HUD frame
`runs/coop/singlelaps-scene/shots/race_hud.png` shows `LAP 1/1` at the GO
(the options shot `single_options.png` names the track). The online lobby
lets the host set any lap count; the manifest used these track defaults
until the World Tour events' own laps were measured (next section).

The World Tour Race events' own lap count is **not** the track default:
with the Crash Nav fixed (next section), the offline World Tour event 0 race
(Silver Lake Southbound, Compact) was started with
`tools/coop/wt_race_scene.sh` and its HUD frame
`runs/coop/wtlaps-fixed/shots/race_hud.png` shows **LAP 1/2** at the GO,
although the track's Gamedata default is 3. So the track defaults could not
stay in the manifest: the World Tour events' own laps had to be read from
the game (the Burnout Wiki also says they vary by car class), as done in the
next section.

### Measured World Tour lap counts (2026-12-27)

The race's total lap count is in the player's car record at `car + 0x1394`
(`sub_0018D1AF` stores there what the race module returns from its vtable
`+0x18`; `sub_0018BFA0` compares `car + 0x10E4` laps done against
`car + 0x1394 - 1` for the final-lap flag). The coop probe's lab switch
`BO3_COOP_LAPLOG=1` prints it at every phase change:
`[COOP] LAPLOG flip=... phase=2 total=N ... track=<track key pair>`.
Checked against the HUD where dumped: event 0 (2) matches
`wtlaps-fixed/shots/race_hud.png` **LAP 1/2**; event 4 (2) matches
`wtd3d-e4/shots/race_hud.png` **LAP 1/2**.

To start event X's own race offline without playing the career, a second
lab switch `BO3_COOP_LAB_GOLD_ALL=<X>` marks every other race event 0..72
gold directly in the loaded profile (GP marker indexes included: the pending
path of `BO3_COOP_LAB_GOLD` cannot mark them) and runs the title's
evaluation, so X is the only event without a medal. The Crash Nav then
opens on Silver Lake and the Select Event cursor lands on X's row (all
other rows show their gold check). The Select Location map cursor is moved
with Right/Left presses (`tools/coop/wt_laps_scene.sh` `LAPS_RIGHT`/
`LAPS_LEFT`/`LAPS_REGION_DOWN`); the USA map's Right path is 0 Silver Lake,
1 Silver Lake crash badge, 2 Lakeside Getaway, 3 Waterfront, 4 Mountain
Parkway, 5 Kings Of The Road, 6 Downtown (further presses stay at
Downtown). `tools/wt_laps_nav.txt` holds the presses per event and
`tools/coop/wt_laps_run.sh <event>...` runs each event on the runtime's
walker-only backend (`RECOMP_PB_BACKEND=null`, no frame dumps: about 80 s
per event instead of ~7 min with d3d11 or ~20 min with metal), reads the
LAPLOG line and checks its track key pair and racer count (6 for a Race, 2
for a Face-Off) against the manifest. `tools/wt_laps_measured.tsv` holds
the results; `tools/laps.py`/`tools/manifest_gen.py` use them in
`coop_campaign.txt`.

The Select Region screen (after the first A) lists USA / EUROPE / FAR EAST
and starts on USA (the "NEW" tag sits on USA even when the only event
without a medal is in another region). Down once selects EUROPE (its counter
showed 29/70 race medals, 72/73 overall), twice selects FAR EAST (17/48).
The region maps (frame dumps `runs/coop/navx-eu24r9`, `navx-as58r6`) open on
the first badge of the region's path and move with Right:
- Europe: 0 Winter City, 1 Frozen Peak, 2 Alpine, 3 Continental Run,
  4 Alpine Expressway, 5 Riviera, 6 Coastal Dream, 7 Vineyard (end).
- Far East: 0 Island Paradise, 1 Tropical Drive, 2 Golden City, 3 Dockside
  (end).

Measured (all checked OK by `wt_laps_run.sh`: track pair and racer count;
class is the car class folder the car select loaded):

| event | region | kind | track | class | laps | Gamedata |
|---|---|---|---|---|---|---|
| 0 | US | Race | Silver Lake Southbound | COMP | 2 | 3 |
| 4 | US | Race | Downtown Northbound | COMP | 2 | 3 |
| 6 | US | Face-Off | Waterfront Eastbound | COMP | 1 | 3 |
| 8 | US | Face-Off | Kings Of The Road Eastbound | COMP | 1 | 1 |
| 10 | US | Face-Off | Lakeside Getaway Northbound | COMP | 1 | 2 |
| 11 | US | Race | Downtown Southbound | MSCL | 3 | 3 |
| 16 | US | Race | Lakeside Getaway Southbound | MSCL | 1 | 2 |
| 18 | US | Race | Kings Of The Road Westbound | MSCL | 1 | 1 |
| 19 | US | Face-Off | Mountain Parkway Eastbound | MSCL | 1 | 1 |
| 21 | US | Face-Off | Lakeside Getaway Northbound | MSCL | 1 | 2 |
| 23 | US | Face-Off | Mountain Parkway Eastbound | MSCL | 1 | 1 |
| 24 | EU | Race | Winter City Eastbound | CUPE | 3 | 3 |
| 27 | EU | Race | Alpine Southbound | CUPE | 2 | 2 |
| 29 | EU | Race | Alpine Expressway Westbound | CUPE | 1 | 1 |
| 33 | EU | Face-Off | Vineyard Northbound | CUPE | 2 | 3 |
| 34 | EU | Face-Off | Frozen Peak Northbound | CUPE | 1 | 2 |
| 37 | EU | Face-Off | Continental Run Westbound | CUPE | 1 | 1 |
| 40 | EU | Race | Coastal Dream Northbound | SPRT | 2 | 2 |
| 44 | EU | Race | Continental Run Eastbound | SPRT | 1 | 1 |
| 46 | EU | Face-Off | Alpine Southbound | SPRT | 2 | 2 |
| 50 | EU | Race | Continental Run Westbound | SPRT | 1 | 1 |
| 52 | EU | Face-Off | Continental Run Eastbound | SPRT | 1 | 1 |
| 54 | EU | Face-Off | Frozen Peak Southbound | SPRT | 1 | 2 |
| 58 | AS | Race | Island Paradise Northbound | SUPR | 3 | 3 |
| 59 | AS | Race | Golden City Southbound | SUPR | 3 | 3 |
| 61 | AS | Face-Off | Island Paradise Northbound | SUPR | 2 | 3 |
| 62 | AS | Face-Off | Dockside Northbound | SUPR | 2 | 3 |
| 64 | AS | Race | Tropical Drive Westbound | SUPR | 1 | 2 |
| 65 | AS | Race | Tropical Drive Eastbound | SUPR | 1 | 2 |
| 67 | AS | Face-Off | Golden City Northbound | SUPR | 3 | 3 |

All 30 in-scope events are measured (30/30 in `tools/wt_laps_measured.tsv`,
`py -3 tools/laps.py --check takedawn/coop_campaign.txt` reports 0
mismatches and 30 measured lap counts). Notes: same-track pairs differ by
racer count (Race 6 vs Face-Off 2) or by class (10 COMP vs 21 MSCL at
Lakeside Getaway Northbound; 19/23 are MSCL at Mountain Parkway Eastbound).
The lap count varies by track length and class, not simply with the event
type: Face-Offs are 1 lap in the USA and EU except 33 and 46 (2) and 61, 62,
67 (2, 2, 3); the Gamedata default differs from the event's own laps for
13 of the 30 events (e.g. 6: 1 vs 3, 16: 1 vs 2, 33: 2 vs 3, 64/65: 1 vs 2,
61/62: 2 vs 3), so the manifest now uses the measured values only.
Asia map path (runs/coop/navx-as58r6): 0 Island Paradise, 1 Tropical Drive,
2 Golden City, 3 Dockside (the Far East region is two Down presses on the
Select Region screen).

### Burning Lap / Special Event events: target times, classes and the co-op rule (2026-12-27)

The 16 Special Event / Burning Lap events (PrgData type field f14 = 4, event
key's second dword high 16 bits `0x13F2`; `tools/laps.py` kind "Burning
Lap") are single-lap time trials: the offline World Tour race has one racer
(`place=1/1`), the race module's lap count at the GO is 1 (`LAPLOG ...
phase=2 total=1 ... place=1/1`) and the lap time is the result (`FINISH:
place=1/1 time=T best=T laps=1`). The medal target times are in each
track's `Gamedata.bgd`: the event record holds the track key pair, the
event key pair (the keys of the XBE table at `0x39DF38`) and three floats at
pair offset `+0x10`: gold, silver and bronze lap time in seconds, ascending
(e.g. US/C3_V1 event 28 at `0x9B90`: 90.0 100.0 115.0; US/C2_V1 event 1:
63 70 90); the other event kinds' records hold 0.0 there. `tools/wt_targets.py`
writes them to `tools/wt_targets.tsv` (`--c` prints the initializer of the
probe's `s_event_bl_target[]`; `tools/laps.py --check` compares the probe
table with the tsv, the tsv's track pairs with PrgData and checks the order
gold < silver < bronze).

The co-op rule (`docs/design.md`): a Burning Lap event is played as a
**1-lap online race**; at the finish each copy takes the race's best lap of
**either** player (the smallest valid best lap, `car + 0x110C`, of the cars
in the racer table) and maps it to a medal: gold 3 if <= the gold time,
silver 2 if <= silver, bronze 1 if <= bronze, slower than bronze -> no
medal (medal 0: nothing is staged, no credit, the event stays open for
another try). The medal is written to the profile's pending fields (event,
medal, kind 1) and the title's own evaluation does the unlock and the
profile update. A Burning Lap event counts as **done** in the campaign with
any medal (medal >= 1); Race / Face-Off events still need gold (3). The
unlock gate (event open at the GO) and the medal order (-1 none < 1 < 2 < 3,
never downgraded) are the same as for a Race. The journal's CREDIT line
carries the credited medal (`b` = new medal); journal recovery and the
cross-player pending credit stage that medal. On the side channel the host's
`d[3] = 0` credit mask still carries only the Race / Face-Off credits
(gold); every Burning Lap credit also goes as a `d[3] = 2` packet
(`d[4]` = event, `d[5]` = medal 1..3). Lab override:
`BO3_COOP_LAB_BLAP=<seconds>` replaces the race's best lap for the medal
mapping. The host campaign step still puts the event's track, 1 lap and its
car class (SERIES LOCK, below) into the lobby; the campaign card and the
ticker list the Burning Lap events like any other manifest event.

Offline validation (`tools/coop/wt_bl_run.sh <event>...`, ~3-5 min per
event on the null backend; summary `runs/coop/wtbl-log.txt`): for each
event X a fresh profile with every other event gold
(`BO3_COOP_LAB_GOLD_ALL=X`) makes X the only event without a medal; the
Crash Nav selects it with the presses in `tools/wt_bl_nav.txt` (the same
map paths as `tools/wt_laps_nav.txt`; the BL events sit at `right` 0..7 on
the region's map), and `tools/coop/wt_bl_scene.sh` plays X's own offline
lap with the autopilot and presses A through the results until the title's
offline result staging (`result leave: ... ebx(medal)=N`) and evaluation
(`medals changed: X:-1>N`) show the medal the title itself gives for that
lap time. Notes: the Special Event's car is the one the car select
highlights (the first `pveh/<CLASS>/CARn.bgv` loaded: COMP, MSCL, CUPE,
SPRT, SUPR or HSPC - HSPC are the Special cars, SERIES LOCK 7 RACE
SPECIAL); for the HSPC cars the first A press on the car select can be lost
while the car's audio banks load (`tracks/_EATrax*.xwb`), so
`wt_bl_scene.sh` presses A again every ~120 flips until `crash1.rws` opens.
All 16 events validated: the title's medal matched the `tools/wt_targets.tsv`
bracket in 16/16 (the target floats are the title's own thresholds; bronze,
silver and no-medal results were all seen, e.g. event 28 105.233 s ->
bronze 1, event 5 89.267 s -> silver 2, event 7 100.850 s -> none).

| event | region | track | class | targets gold/silver/bronze (s) | autopilot lap (s) | title medal |
|---|---|---|---|---|---|---|
| 1 | US | Downtown Southbound | SPRT | 63 / 70 / 90 | 81.000 | bronze 1 |
| 2 | US | Waterfront Westbound | COMP | 116 / 132 / 160 | 140.783 | bronze 1 |
| 5 | EU | Vineyard Northbound | MSCL | 80 / 90 / 105 | 89.267 | silver 2 |
| 7 | AS | Dockside Northbound | SUPR | 73 / 80 / 88 | 100.850 | none |
| 13 | EU | Alpine Northbound | CUPE | 95 / 105 / 120 | 135.467 | none |
| 15 | EU | Coastal Dream Northbound | HSPC | 140 / 150 / 170 | 188.367 | none |
| 17 | AS | Golden City Southbound | CUPE | 78 / 90 / 105 | 100.050 | bronze 1 |
| 28 | US | Silver Lake Southbound | HSPC | 90 / 100 / 115 | 105.233 | bronze 1 |
| 30 | EU | Winter City Eastbound | SPRT | 54 / 64 / 74 | 74.517 | none |
| 32 | AS | Island Paradise Northbound | SPRT | 72 / 80 / 95 | 79.967 | silver 2 |
| 38 | EU | Riviera Northbound | SPRT | 78 / 85 / 96 | 88.050 | bronze 1 |
| 42 | AS | Tropical Drive Eastbound | HSPC | 230 / 245 / 260 | 273.317 | none |
| 49 | US | Mountain Parkway Westbound | SUPR | 155 / 170 / 190 | 192.617 | none |
| 51 | EU | Continental Run Westbound | HSPC | 120 / 135 / 150 | 162.000 | none |
| 56 | US | Downtown Northbound | HSPC | 55 / 63 / 75 | 93.400 | none |
| 69 | US | Waterfront Westbound | HSPC | 90 / 100 / 110 | 110.483 | none |

All 16 Burning Lap events are measured now (46/46 in-scope events in
`tools/wt_laps_measured.tsv`; `py -3 tools/laps.py --check
takedawn/coop_campaign.txt` reports 0 mismatches, 46 measured lap counts,
the probe series lock table 46 events checked against the measured classes
and the Burning Lap target table 16 events checked against
`tools/wt_targets.tsv`). The 16 rows were added to `coop_campaign.txt` in
progression order (event 2 order 1 right after event 0, event 38 after
event 37, the rest at orders 68..75 and 84..89), 46 lines in total.

Online lab tests (two LAN copies, `RECOMP_ONLINE=lan`, the same harness as
the campaign tests; fresh profile + `BO3_COOP_LAB_GOLD=0` on both copies,
which opens events 1..3 - the raw fresh profile only has event 0 open):

- `bash tools/coop/bl_medal_test.sh` (~22 minutes, run
  `blmedal-20261227-211041`): the lab manifest
  `tools/coop/lab_campaign_bl.txt` (event 2, Waterfront Westbound, 1 lap,
  targets 116/132/160 s), `BO3_COOP_LAB_BLAP` and the forced finish. Part A,
  best lap 125 s on both copies: both log `Burning Lap: event 2 best lap
  125.000 s (lab override) (car 00000000, local place=1..2) targets
  116.0/132.0/160.0 -> medal 2`, `credit: staged event 2 Burning Lap medal
  2 (3 gold, 2 silver, 1 bronze) in pending fields`, `credit: after
  evaluation: ... event medal -1 -> 2, open count=5`, the journals get
  `CREDIT event=2 a=-1 b=2` and both autosave. Part B, best lap 200 s
  (slower than bronze 160): both log `... -> medal 0` and `credit: event 2
  (Burning Lap) best lap 200.000 s is slower than the bronze time 160.0 s:
  no medal, no credit`; no `credit: after evaluation` line and no journal
  CREDIT on either copy. PASS.
- `bash tools/coop/bl_test.sh` (~20 minutes, run `bl-20261227-213201`): a
  natural 1-lap online race (no forced finish, no override) on event 2. The
  host applies the single candidate directly (`campaign flip=2890: host
  next event 2 'Waterfront Westbound - Burning Lap (World Tour event 2)' ->
  lobby request track 9F1D4000:C4BD587D laps 1 (offered track 0, w7
  03000000 -> 01000200) series=2`, lobby-req `... 9F1D4000 ... 01000200
  C4BD587D ...`); the guest takes the host-announced event 2. The guest
  finished 1st (`FINISH: place=1/2 time=141.450 best=137.583 laps=1`), the
  host 2nd (`FINISH: place=2/2 time=148.217 best=144.783 laps=1`); the
  host's racer table carries the guest's car best lap 137.583 s (the remote
  car's best lap is the guest's own value, exactly), so the host credits
  through the other player's lap: both copies log `Burning Lap: event 2
  best lap 137.583 s (car ..., local place=1|2) targets 116.0/132.0/160.0
  -> medal 1`, `credit: staged event 2 Burning Lap medal 1 ...`, `event
  medal -1 -> 1, open count=5` and autosave. PASS (bronze: 137.583 s is
  between the silver 132 and bronze 160 times).
- `bash tools/coop/bl_hspc_test.sh` (~12 minutes, run
  `blhspc-20261227-224920`): a Burning Lap event whose Special Event car is
  class HSPC (event 28, Silver Lake Southbound, 1 lap, targets 90/100/115 s)
  with `BO3_COOP_LAB_GOLD_ALL=28` on both copies (every other event gold,
  event 28 open) and the lab manifest `tools/coop/lab_campaign_bl28.txt`,
  `BO3_COOP_LAB_BLAP=85` (gold) and the forced finish. The host applies
  event 28 with `w7 03000000 -> 01000700 series=7` (SERIES LOCK 7 = RACE
  SPECIAL); the title shows the CAR SERIES CHANGED prompt (lobby state
  0x0F, the `td4_host.sh` harness accepts it), both copies load a
  `pveh/HSPC/CARn.bgv` (host CAR24), the guest joins with the code, at the
  finish both log `Burning Lap: event 28 best lap 85.000 s (lab override)
  ... targets 90.0/100.0/115.0 -> medal 3`, stage gold, evaluate (-1 -> 3),
  journal `CREDIT event=28 a=-1 b=3` and autosave. PASS - the HSPC ->
  RACE SPECIAL mapping is right.

### Road Rage research (2026-12-27)

The 14 Road Rage events (PrgData f14 = 3, event key's second dword high 16
bits `0x13A8`) hold the same Gamedata.bgd event record layout as the
Burning Lap events, with three numbers at pair offset `+0x10` in
descending order - gold, silver and bronze **takedown targets**:

| event | region | track | class | targets gold/silver/bronze |
|---|---|---|---|---|
| 3 | US | Downtown Southbound | - | 5 / 3 / 1 |
| 14 | US | Downtown Northbound | - | 9 / 5 / 2 |
| 20 | US | Mountain Parkway Westbound | - | 10 / 7 / 3 |
| 25 | EU | Vineyard Southbound | - | 12 / 8 / 4 |
| 26 | EU | Alpine Northbound | - | 10 / 7 / 5 |
| 31 | EU | Riviera Southbound | - | 12 / 8 / 5 |
| 39 | EU | Vineyard Northbound | - | 15 / 8 / 4 |
| 45 | EU | Riviera Northbound | - | 14 / 8 / 4 |
| 47 | EU | Coastal Dream Northbound | - | 20 / 15 / 8 |
| 48 | EU | Coastal Dream Southbound | - | 14 / 10 / 6 |
| 55 | AS | Golden City Northbound | - | 16 / 10 / 5 |
| 60 | AS | Dockside Northbound | - | 20 / 14 / 7 |
| 66 | AS | Tropical Drive Westbound | - | 20 / 12 / 6 |
| 68 | AS | Dockside Southbound | - | 24 / 16 / 8 |

(classes not measured yet). Offline World Tour Road Rage run
(`tools/coop/wt_rr_run.sh 14 6 0`, run `wtrr-e14`): the event is a **180 s**
timed battle against 3 rivals (4 racers: `place=1/4` at the GO), LAPLOG at
the GO `total=0 laps_done=0`; at time-up the local car goes phase 2 -> 3 at
GO + 10462 flips (180 s): `FINISH: place=2/4 time=FLT_MAX best=90.933
laps=1`; the results page (`sub_000617D0`, the f14 = 3 branch of the
results module: reads `0x73B8A8` state and `0x73B914` = medal index
0 = bronze, 1 = silver, 2 = gold, other = none; see the takedown counter
paragraph below) staged nothing for the autopilot
(`result enter/leave ebx(medal)=0`, no eval). The new lab switch
`BO3_COOP_LAB_RRDUMP=1` (coop_probe.c) dumps `0x73B8A0..0x73B91C` and
`0x73E080..0x73E09C` at every phase change; at the end of event 14
(targets 9/5/2): `73B8A0 = FFFF0002`, +0x04 = 2, +0x08 (`73B8A8`) = 2,
+0x1C = best lap 90.933 (float), +0x68 (`73B908`) = 1, +0x6C = 1, +0x74
(`73B914`) = 4 (none); `73E080..` all zero offline. Read as: `0x73B914` =
medal index (4 = none), `0x73B908` = the player's takedowns (1 here with
rank 2/4 and no medal - to be confirmed with a run that reaches bronze);
the results code compares `0x73B908` with the event-table value at
`0x44D680 + event*0x230 + 0x114` in its other branch, and `sub_00061A20` /
`sub_00061AA0` compare the `0x73B8A0` struct with the `0x73E080` one (the
two sides' scores: dwords `0x73B8A8` / `0x73E088` against 5).

Online lobby **GAME MODE = Road Rage** exists: the Options page row GAME
MODE is `page + 0x6E4`, and the single-race apply (`sub_00099B90`) writes
it into lobby request **w5** (`0x55DE80 + 0x14`): 0 Single Race, 1 Road
Rage. `tools/coop/rr_lobby_probe.sh` (run `rrlobby-20261227-230823`) shows
the page in Road Rage mode: rows 0 GAME MODE, 1 REGION, 2 TRACK, 3 LAPS,
4 BLUE TEAM SERIES LOCK (`page + 0x6F4`, choice -> w7 bits 8..15), 5 RED
TEAM SERIES LOCK (`page + 0x6F8` -> w6 bits 8..15), 6 RED TEAM INFINITE
BOOST (`page + 0x6FC`, default 1 -> w6 bits 16..23); lobby-req after
Continue: `... EA5D4000 00000000 00000001 01010124 04000100 C4BD58C9 ...`
(w5 = 1, w6 = 01010124, w7 = laps 4 << 24 | series 1 << 8). The probe's
OPT line does not print `0x6E4` (mode) yet. `tools/coop/rr_online_probe.sh`
(run `rr-20261227-231321`): host switched the coded lobby to Road Rage
(w5 = 1), the guest joined with the code, the online race started on the
event track (`EA5D4000:C4BD58C9`, vt `003A9E5C`, 2 racers in the racer
table = host + guest, flow 0x30, LAPLOG `phase=2 total=3
laps_done=0xFFFFFFFF`); no phase 2 -> 3 after 330 game seconds (guest
stopped at 197 s, host ran on alone), so the online Road Rage duration /
end condition is not the offline 180 s - open question (timer value,
target-based end, or waiting for the red team / the other player). The
red-team rivals are AI (not in the racer table).

Record layout (`BO3_COOP_LAB_RRFULL=1`, third run `wtrr-e14`): `0x73B8A0`
is the local player's **0x27E0-byte race record** (the HUD/scoreboard code
indexes records as `idx * 0x27E0 + 0x73B8A0`, so `0x73E080` = record 1,
the other team / player; all zero offline). Its first `0x7C` bytes (the
result summary) stay zero for the whole race and are filled only at phase
3: in the offline event 14 autopilot runs (places 2/4, 4/4, 3/4, all
medal 0) record[0] ended with: +0x00 low word = place (2/4/3), +0x04 =
2 / 2 / 4, +0x08 = 2 (all), +0x14 = +0x18 = 1, +0x1C = best lap float
(90.933 / 106.283 / 96.867), +0x48 = -1.0, +0x44 = 1 (place 2 and 3 runs;
place 4 run not printed in full), +0x4C = 0xFA (place 2 run) / 0 (place 3
run), +0x50 / +0x54 floats, +0x58..+0x64 four floats, +0x68 / +0x6C =
1,1 (place 2 run) / 0,0 (place 3 run), +0x70 = +0x74 (`0x73B914`) = +0x78 = 4
(4 = the "none" value of the medal index: the results branch maps 0/1/2 to
gold/silver/bronze; the autopilot's takedown count never reached the
bronze target 2 of event 14 - or the count is one of the fields above and
the medal is computed elsewhere). The **takedown count itself is still not
identified**: `BO3_COOP_LAB_RRFULL=1` dumps the non-zero dwords of both
0x27E0 records at every RRDUMP point (plus every 900 flips of phase 2);
mid-race record[0] candidates for event 14: +0xEB0 / +0xEB8 read
2,4,4,4,4,5,4,5,2,3 (not monotonic), +0xD40 ticks up (looks like a timer),
+0xEB0 is not it.

Online RR does not end by time: a second two-copy probe
(`rr-20261228-023634`) kept both copies alive for 1500 s wall after the
race started (~340+ game seconds, guest at ~255 game s, host at ~340+) and
never saw a phase 2 -> 3, a `FINISH` or a result; the first probe's host
was still racing alone at ~330 game seconds. So the online Road Rage end
condition is target-based (e.g. first team to 5 takedowns - `sub_00061AA0`
compares `0x73B8A8` and `0x73E088` with 5) or a much longer timer, not the
offline 180 s. (Superseded below: the 3-lap probe showed the online Road
Rage race ends after the lobby's laps - 3 laps took ~350 game s - so the
campaign runs it as a 1-lap race.)

**Takedown counter found (2026-12-28)**: the car object's stats block at
`car + 0x10D0` is the source of the `0x73B8A0` result summary: the summary
copied at phase 3 is `car + 0x10D0 .. +0x114C` verbatim (`+0x10D0` place
word, `+0x10DC` time, `+0x10E4` laps, `+0x110C` best lap, `+0x1138`
takedowns, `+0x113C`, `+0x1144` medal index). **`car + 0x1138` = the
player's live takedown count**; `car + 0x1144` (`0x73B914`) = the medal
index: **0 bronze, 1 silver, 2 gold, 4 none** (the results page maps
0 -> C4=2 -> ebx 1 bronze, 1 -> C4=1 -> ebx 2 silver, 2 -> C4=0 -> ebx 3
gold, else none). Validated offline with the new lab switch
`BO3_COOP_LAB_RRTAKEDOWNS=<n>` (pins the local car's `+0x1138` while phase
2): event 3 (targets 5/3/1) natural autopilot run with 1 takedown -> index
0 -> `ebx(medal)=1` bronze -> `medals changed: 3:-1>1`; event 14 (targets
9/5/2) pinned 2 -> index 0 -> bronze `14:-1>1`; pinned 5 -> index 1 ->
`ebx(medal)=2` silver `14:-1>2` (a pinned 9 gold offline run stalled in the
main menu and was not retried; the threshold rule was validated online, see
below). `BO3_COOP_LAB_RRDETAIL=1` dumps the racer table
entries and the `car + 0x10D0..0x114C` block of every racer at the RRDUMP
points.

**Online Road Rage solved (2026-12-28, runs `rr-20261228-045419` and
`rr-20261228-053443`)**: the online Road Rage game mode (lobby request
`w5 = 1`) is still a **lap race**: the 3-lap probe (`rr-20261228-045419`,
`NO_BURST=1`, `RR_WAIT=2300`, both copies pinned to 5) finished all cars
at ~350 game s (`FINISH ... time=349.300 best=110.200 laps=3`, guest
350.883 s, the records in the racer table switched to phase 3; the
`0x73B8A0` record +0x68 = 5, +0x74 = 4 (none) as the quick match has no
event targets). So the online RR ends after the lobby's lap count (w7 top
byte): with **1 lap** the race finishes in ~100 game s. The host's
campaign step gives a Road Rage event laps 1 (`w7 = 0100ss00`, s = the
event class), `w5 = 1` (mode) and clears the red-team lock byte in `w6`
(the title's default `w6 = 01010024` already has the red lock 0 and red
infinite boost 1); the guest takes the host-announced event as for any
other campaign event.

Takedowns: the local car at `0x73A1D0` (`car + 0x1138`) is live in each
copy; the peer's car in the racer table (`0x74A7C0` / the other slot) is
only synced when that peer finishes (guest's copy of the host car showed
`+0x1138 = 5` at the guest's finish, host's copy of the guest car was
still 0 at the host's finish flip and updated two flips later), and the
first finisher's own race record can even have `laps=0`/FLT_MAX best while
the credit is computed. So the co-op sum cannot rely on the synced stats
of the first finisher: each copy reports its own count over the side
channel while the race and its result run (`d[3] = 3`: `d[4]` event,
`d[5]` count 0..255, `d[6]` phase 2 racing / 3 finished; `cp_rr_side_tick`
every 4 flips and on change; `vote.c`'s `bo3_vote_flip` now hands
side-channel packets to `bo3_coop_probe_side_packet` outside the lobby
too, the lobby path is unchanged). `cp_try_credit_rr` sums the local car's
count plus the peers' reports and **waits until every reporting peer has
finished** (phase 3) - then credits; without reports it falls back to the
synced racer-table counts once every racer is phase 3; after
`CP_RR_WAIT` = 1500 flips it uses the last known counts. The finish retry
window for Road Rage is 2400 flips (every 30 flips or on a racer change),
instead of the 720 of the other kinds. The medal is the summed takedowns
against the event's gold/silver/bronze targets (descending: >= gold 3 >=
silver 2 >= bronze 1, else no medal); done with any medal; staged as
pending kind 1 and evaluated like Burning Lap; journal `CREDIT event=E
a=-1 b=MEDAL`; side channel `d[3] = 2` medal packets and the host mask
treat Road Rage like Burning Lap.

Validated online: `tools/coop/rr_test.sh` run `rr-20261228-053443`
(`BO3_COOP_LAB_GOLD_ALL=14`, `tools/coop/lab_campaign_rr.txt`, host
`RR_PIN_H=5`, guest `RR_PIN_G=4`, `NO_BURST=1`, no forced finish, no
RRSUM): host campaign line `event 14 ... lobby request track
C4E45000:C4BD58A3 laps 1 ... w7 03000000 -> 01000000 series=0 mode=1`,
lobby-req `... C4E45000 00000000 00000001 01010024 01000000 C4BD58A3 ...`
(series 0 was the not-yet-measured class then); race arm event 14 open=1
old medal=-1 on both; `FINISH ... laps=1` ~100 s; side reports host 5 /
guest 4 during the race; host at its finish waited (`own 5, 1 report(s),
racer counts 5+0`), received the guest's phase-3 report one flip later ->
`Road Rage: event 14 takedowns 9 (own 5 + reported 4) targets 9/5/2 ->
medal 3`; guest `takedowns 9 (own 4 + reported 5) ... -> medal 3`; both
staged, `eval done ... medals changed: 14:-1>3`, journal `CREDIT
event=14 a=-1 b=3 c=73`, autosave. (That run's test script flagged only a
regex typo for w6 which was fixed, 01010024.)

Second online run after the class table was added (`rr-20261228-061518`,
`RR_PIN_H=5 RR_PIN_G=0`, rebuilt exe): host campaign line `... w7 03000000
-> 01000300 series=3 mode=1`, lobby-req `... 01010024 01000300 ...`; the
title showed the CAR SERIES CHANGED prompt on the host (lobby state 0x0F,
the lab harness pressed through it), both copies loaded the class car and
joined, the 1-lap race ended naturally (host `FINISH ... time=98.983
best=97.067 laps=1`, guest `time=93.483`), host `Road Rage: event 14
takedowns 5 (own 5 + reported 0) targets 9/5/2 -> medal 2`, guest
`takedowns 5 (own 0 + reported 5) ... -> medal 2`, both `eval done ...
medals changed: 14:-1>2`, journal `CREDIT event=14 a=-1 b=2 c=72`,
autosave: `rr_test.sh` PASS (exit 0). This validates the SERIES LOCK
(w7 series 3), mode 1, the side-channel sum and the silver threshold; the
earlier run validated gold (sum 9). After the lobby-line gate and the
`td4_host.sh` lobby-line poll (final binary), `rr_test.sh` PASS again in
run `rr-20261228-084610` (host campaign flip=2668, `w7 03000000 ->
01000300 series=3 mode=1`, 1-lap race 98.983 s / 92.017 s, host 5 + guest
4 = 9 -> both medal 3, `CREDIT event=14 a=-1 b=3 c=73`, autosave).
Third online run (`rr-20261228-063330`,
`RR_PIN_H=1 RR_PIN_G=0`, sum 1 < bronze 2): host waited at its finish and
then used the synced fallback `takedowns 1 (racer counts 1+0) ... -> medal
0` before the guest's phase-3 report arrived, guest `takedowns 1 (own 0 +
reported 1) ... -> medal 0`, both `credit: event 14 (Road Rage) takedowns
1 is below the bronze target 2: no medal, no credit`, no journal CREDIT
line, both autosaved: `rr_test.sh` PASS (exit 0). So gold (9), silver (5)
and no-medal (1) are validated online, and both the side-channel sum and
the synced racer-table fallback were used.

All 14 Road Rage event classes were measured at the offline car select
with `tools/coop/wt_rr_class.sh <event>...` (`tools/wt_rr_nav.txt`,
~1.5-2 min per event, no race driven; summary
`runs/coop/wtrr-cls-log.txt`): 3 COMP; 14, 20 MSCL; 25, 26, 31 CUPE;
39, 45, 47, 48 SPRT; 55, 60, 66, 68 SUPR (matching the progression's
series order). They are in `wt_laps_measured.tsv` (kind Road Rage, laps 1)
and `s_event_series_lock`; `coop_campaign.txt` is regenerated with the 60
events and `tools/laps.py --check` passes (60 events, 60 measured, all
three probe tables checked).

Lab speed: `NO_BURST=1` in `tools/headless/td4_stay.sh` skips the frame
bursts and makes the online lab about 6x faster (lobby ~19 fps, in-race
~3.6 fps here); `RECOMP_PB_BACKEND=null` cannot be used for the online lab
(the online page's CREATE GAME path does not run: no code line, and the
Options page fields read zero).

## Crash Nav crash: cause and fix (PR #212)

Upstream PR: https://github.com/xenophobentx/takedawn/pull/212 (branch
`fix/soundstream-wbnd` on the fork `CowJuice69/takedawn-fix`, commits
`c50fe09` + `6a6082e`; the coop branch of the fork has the same fix at
`9007f71`).

- **Symptom**: going into the World Tour through the offline Crash Nav
  (`tools/coop/wt_race_scene.sh`: main menu > Crash Nav > USA > Silver Lake
  > RACE > car -> race) sometimes crashed with `0xC0000005`, guest read at
  0x78F285CB (host 0x1BC6385CB), `eax=78F285AB ecx=F8C343AB esi=802F4200
  edi=0040B584`; guest stack sub_001544C0+0x138 <- sub_00153E50+0xB3 <-
  sub_0013EF40+0xCF (the frontend sound-bank streamer). Crash report of the
  first run: `saves/crash/20261227-004906-crash/report.txt`.
- **Where**: `sub_001CE500`, state 2 (header parse):
  `esi = MEM32(slot+0x250); ecx = MEM32(esi+8); eax = ecx+esi; ecx =
  MEM32(eax+0x20)`. It read `0xF8C343AB` at 0x802F4208 instead of the WBND
  chunk-table offset 0x28 and formed 0x802F4200 + 0xF8C343AB = 0x78F285AB.
- **Why**: the streamer slots (pool 0x40B318, 0x26C bytes each: state +0x24,
  name +0x11C, file +0x244, 2048-byte header buffer +0x250) have adjacent
  buffers (slot0 0x80273200, slot1 0x802F4200). The music streamer writes its
  output at its own slot's buffer end = the next slot's buffer start (with
  slot 1 idle its words at 0x802F4200 changed about every 170 flips). The
  header read (flip 3188: `[READ] from=0x1D1061 buf=0x802F4200 want=2048 got=2048
  57 42 4E 44` = "WBND") was good; one of those writes landed before the parse
  on the next frame (flip 3189) and the parser took PCM bytes as the offset.
  Timing-dependent: another run of the same route got through.
- **Fix** (`src/game/soundstream.c/.h` + wrapper around `sub_001CE500` in
  `recomp_manual.c`, PAL twins `sub_001CE820` / `sub_001CE8C0` derived from
  the +0x320 / +0x3C0 shifts around it, not verified with PAL XBEs): on state
  2 only, before the title's pump, the slot's buffer is compared with the
  first 2048 bytes of the bank named at `slot+0x11C` ("D:\<name>", via
  `xbox_translate_path`); when the header was overwritten the disk header is
  copied back. Other states, non-WBND files and unreadable names are left
  untouched. Lab switch `BO3_SNDSTREAM_LAB=1` writes the crash value over the
  header offset once to exercise the restore.
- **Verified** (Windows x64, headless, `RECOMP_HEADLESS=1
  RECOMP_PB_BACKEND=metal`, fresh profile):
  - `tools/coop/sndstream_lab_scene.sh` (~1 min) with `BO3_SNDSTREAM_LAB=1`:
    `runs/coop/sndstream-lab` (fork/PR build) and
    `runs/coop/sndstream-lab` logs show `[SND] lab: clobbered the header offset
    at 80273200` and `[SND] stream slot 0040B318 ('tracks\_EATrax0.xwb'): the
    WBND header was overwritten before the parse; header restored from the
    file`, game continues (without the restore the parser faults).
  - `tools/coop/wt_race_scene.sh` with `BO3_SNDSTREAM_LAB=1` and the fix
    (`runs/coop/wtlaps-lab`): Crash Nav > USA > Silver Lake > RACE > car ->
    race in play (autopilot engaged) in 696 s, no crash.
  - `tools/coop/wt_race_scene.sh` normal with the fix, CAPTURE=1
    (`runs/coop/wtlaps-fixed`): same route; race in play at flip 7244
    (867 s), no crash; `shots/race_hud.png` shows the World Tour event 0
    HUD `LAP 1/2` and `shots/car_select.png` the compact car select.
  - `py -3 -m tools.region.check`: the two missing `sub_001CE500` twin errors
    are gone (91 pre-existing problems remain on the 0.3.1 base).
- **Still open**: PAL/PAL-ENSV builds need their own XBEs to confirm the twin
  addresses (`py -3 -m tools.region.xbemap ... 0x1CE500`); the World Tour
  Race events' own lap counts (by class) still to confirm from the event 0
  HUD frame.

`py -3 tools/laps.py --check takedawn/coop_campaign.txt` prints
`30 event line(s), 0 mismatch(es), 30 in-scope events (Race + Face-Off)`;
it flags out-of-scope event types and lap mismatches.

Checks:
- `runs/td4/hostTN3/log.txt`: the track-name dump (36 lines, flip 10).
- `runs/td4/hostFull/log.txt`: host with the fresh reference profile +
  `BO3_COOP_LAB_GOLD=0,1,2,3` and the (then 30-line) manifest:
  `campaign flip=2826: host next event 4 'Downtown Northbound - Race (World
  Tour event 4)' -> lobby request track C4E45000:C4BD58A3 laps 3`, ticker
  `... - COOP E4 3L`.
- `bash tools/coop/campaign_full_test.sh` (two races, stay mode, default
  manifest = the 30 in-scope Race + Face-Off events, fresh profile +
  `BO3_COOP_LAB_GOLD=0,1,2,3`) PASS
  (`runs/coop/campaignfull-20261227-013319`): race 1 host campaign step
  event 4 `Downtown Northbound - Race`, 3 laps, both copies credit event 4
  (`-1 -> 3`, open 7 -> 9), which opens events 5, 6, 8 and 9; after the stay
  flow re-makes the game, race 2 campaign step event 6 `Waterfront Eastbound
  - Face-Off (World Tour event 6)`, 3 laps (`9F445000:C4BD587D`, offered
  track 1), both copies credit event 6 (`-1 -> 3`, open 9 -> 10), both
  autosave twice. `PASS: the default manifest advanced on its own from event
  4 (Downtown Northbound, Race, 3 laps) to event 6 (Waterfront Eastbound,
  Face-Off, 3 laps); both copies credited each event.` A Face-Off event
  therefore credits through the same path as a Race (pending kind 1, medal
  -1 -> 3, profile evaluation, autosave). Earlier runs with the same script:
  `runs/coop/campaignfull-20261227-011148` (15-Race-only manifest: event 4
  then event 24), `runs/coop/campaignfull-20261226-194328` (30-line manifest:
  event 4 then event 6) and the host-lobby flake
  `runs/coop/campaignfull-20261227-010446`.
- `bash tools/coop/campaign_eu_test.sh` (fresh profile + `BO3_COOP_LAB_GOLD=0..23`
  so the whole US region is staged gold through the title's evaluation, which
  opens the first EU race event, default manifest) PASS
  (`runs/coop/campaigneu-20261226-205336`): host campaign step
  `host next event 24 'Winter City Eastbound - Race (World Tour event 24)'
  -> lobby request track 1F1D4000:67E5FE5A laps 3 (offered track 12, w7
  03000000 -> 03000000)`; GO host `campaign event 24 ... matched track
  1F1D4000:67E5FE5A laps 3 (open=1 old medal=-1)`, guest `host-announced
  campaign event 24 ...`; both credit event 24 (`-1 -> 3`, open 25 -> 27),
  autosave. `PASS: with the US events gold the campaign advanced to EU event
  24 (Winter City Eastbound, 3 laps) and both copies credited it.`
- `bash tools/coop/campaign_asia_test.sh` (fresh profile + `BO3_COOP_LAB_GOLD=0..57`
  so the US and EU regions are staged gold and the first Asia race event is
  open, default manifest) PASS (`runs/coop/campaignasia-20261226-212101`):
  host campaign step `host next event 58 'Island Paradise Northbound - Race
  (World Tour event 58)' -> lobby request track EA5D4000:50530641 laps 3
  (offered track 32, ...)`, ticker `... - COOP E58 3L`; GO host `campaign
  event 58 ... matched track EA5D4000:50530641 laps 3 (open=1 old medal=-1)`,
  guest `host-announced campaign event 58 ...`; both credit event 58
  (`-1 -> 3`, open 60 -> 61), autosave. `PASS: with the US and EU events gold
  the campaign advanced to Asia event 58 (Island Paradise Northbound, 3 laps)
  and both copies credited it.`
- `bash tools/coop/natural_finish_test.sh` (`tools/coop/lab_campaign_1lap.txt`:
  event 4 at 1 lap, both copies on `RECOMP_DEBUG=autopilot=1`, no
  `BO3_COOP_FORCE_FINISH` / `BO3_COOP_FORCE_PLACE`, default auto credit) PASS
  (`runs/coop/natural-20261226-210408`), see the natural-finish note above.
- The corrected 15-Race manifest has no repeated track pair, but a manifest
  can still repeat a pair/laps (lab manifests, the other event types on the
  same tracks): the host's campaign step keeps its chosen event
  (`s_camp_last_ev`) and announces it; a host that picks the track by hand
  (`BO3_COOP_HOST_NEXT=0`) also picks and announces its event from the
  lobby request (see the manual-pick note below).

### Manual track pick: the host announces its event too (run manual-20261226-225622)

When the host is in a game lobby and its campaign step did not apply an
event for this lobby (host picked the track/laps by hand with
`BO3_COOP_HOST_NEXT=0`, or the step found no next campaign event), the mod
now takes the manifest event for the lobby request's track pair and lap
count itself (`cp_manual_pick`): among the manifest lines with that pair and
lap count it prefers the first one that is open in the host's profile and
below gold, else the first matching line (what the GO fallback did before).
It logs `credit sync flip=N: host manual lobby track TA:TB laps L ->
campaign event E 'name'` when that choice changes, announces it on the side
channel like the campaign event (`host announcing campaign event E (L
lap(s))`), shows it in the lobby ticker (`... - COOP E4 2L` on the host,
`... - COOP E4 2L` on the guest) and at the GO the host takes that event
(`race arm ... campaign event E ...`) while the guest takes the
announcement (`race arm ... host-announced campaign event E ... laps L`).

`bash tools/coop/manual_announce_test.sh` (fresh + `BO3_COOP_LAB_GOLD=0,1,2,3`,
`BO3_COOP_HOST_NEXT=0`, `tools/coop/lab_campaign_dup.txt` with locked decoy
event 14 at 2 laps listed before event 4 at 2 laps on
`C4E45000:C4BD58A3`; the host sets track `C4E45000:C4BD58A3`, 2 laps in the
Options page with `host_options.py`) PASS (`runs/coop/manual-20261226-225622`):
`host manual lobby track C4E45000:C4BD58A3 laps 2 -> campaign event 4
'US/C2_V2 - Race (World Tour event 4)'`, host `host announcing campaign
event 4 (2 lap(s))`, host ticker `... - COOP E4 2L`; GO host `campaign
event 4 ... matched track C4E45000:C4BD58A3 laps 2 (open=1 old medal=-1)`,
guest `host-announced campaign event 4 ... laps 2 (open=1 old medal=-1)`;
both credit event 4 (`-1 -> 3`, open 7 -> 9), autosave; no
`medals changed: 14`, no unlock-gate refusal on the guest. (Without the
manual pick/announcement the guest would have matched the manifest's first
line with that pair, the locked event 14, and its gate would have refused.)
Note: after the race, the stay flow re-makes the lobby with the same
settings; with event 4 now gold and event 14 still locked the manual pick
falls back to the first matching line and the ticker shows `COOP E14 2L` —
harmless for the test, and the same fallback the GO used before.

Regression after the change (all with the rebuilt `coop_probe.c`):
`credit_event_test.sh` PASS (`runs/coop/event-20261226-233658`, host
`campaign event 4 ... laps 3`, guest `host-announced campaign event 4 ...
laps 3`, both credit, `PASS: event 4 credited as expected`),
`late_winner_test.sh` PASS (`runs/coop/late-20261226-235937`, guest
`host-announced campaign event 4 ... laps 3`, guest credits first at gap 1
flip, host credits later), `event_sync_test.sh` PASS
(`runs/coop/eventsync-20261227-003036`, campaign-step event 4 (2 laps) over
the same-pair decoy event 14, unchanged).

Tests with `BO3_COOP_HOST_NEXT=0` that asserted the guest's old
`campaign event ... laps unknown` line now expect `host-announced campaign
event ... laps N` (`credit_event_test.sh`, `late_winner_test.sh`).
`credit_event_test.sh` defaults to the fresh-profile event 4 setup
(`saves-fresh-ref`, `HOST_GOLD=GUEST_GOLD=0,1,2,3`, `LAPS=3`; the old
`build/td3/saves-ref` user profile already has gold on event 4, so that
default could only log `GOLD event=4`), and the test scripts' host-boot
waits are 360 s (a user-profile host boot took 261 s once and hit the old
210 s limit).

Lab flake note: three runs launched within seconds of a previous run's
copies being stopped stalled at the join (`FAIL: no '[NET] lobby line' in
the log after 60s`): twice the guest's lobby record showed it in the game
but the host's lobby log then dropped it (`game 1: 1 player(s)`) and the
guest stayed at lobby state 0x00; once the host's own lobby line never came
(no ticker/credit sync either). Rerunning the same script ~15 s later with
no `burnout3` alive passed every time; README now says to leave ~15 s
between lab runs. One more host-lobby flake happened in
`campaignfull-20261227-010446` (~2 minutes after the `single_laps_scene`
run): `[NET] game created` and the code came up but the title's own lobby
line never arrived (no ticker, no campaign step); the rerun
(`campaignfull-20261227-011148`) passed. These were not caused by the mod (the stalled copies show
no `[COOP]` activity beyond the lobby entry).

### The host keeps its campaign-step event (run pick-20261226-185643)

At the GO the host now first checks the event its campaign step applied for
this lobby (`s_camp_last_ev`): if that event is a manifest event whose track
pair equals the race's track pair and its laps equal the race's lobby lap
count (when known), the host takes that event directly (same log line as
before: `race arm ... campaign event 4 ... matched track ... laps 2 (open=1
old medal=-1)`); the guest still takes the host's announcement. Only when
there is no such chosen event (host picked the track by hand with
`BO3_COOP_HOST_NEXT=0`) does the host fall back to the first manifest line
matching track pair and laps. This makes manifests with several events on
the same track pair (or the same pair and laps) safe.

`bash tools/coop/event_pick_test.sh` with
`tools/coop/lab_campaign_dup.txt` (decoy event 14 at 2 laps listed BEFORE
event 4 at 2 laps on `C4E45000:C4BD58A3`): the campaign step skips the
locked decoy and picks event 4 (`campaign flip=2880: host next event 4 ...
laps 2`); GO: host `campaign event 4 'US/C2_V2 - Race (World Tour event
4)' matched track C4E45000:C4BD58A3 laps 2`, guest `host-announced campaign
event 4 ...`; both credit event 4 (`-1 -> 3`, open 7 -> 9), autosave; no
`medals changed: 14`. `PASS: the host kept its campaign-step event 4
(2 laps) over the same-pair, same-laps decoy event 14; both copies credited
event 4.` (Without the chosen-event preference the host's manifest pick
would have taken event 14, which is locked in the seeded profile, and
credited nothing.)

## Mapping all race events and tracks

- `Data/PrgData.bin` has 32-byte records (starting around 0x2D8):
  `+0x00` track key pair, `+0x08` event key pair (the same keys as the XBE
  event table, GP round tables included), `+0x10` progression order,
  `+0x14` type/group field (0, 1, 3 or 4 seen), `+0x18` flag (0/1).
  The 90 records cover all 73 race events: 66 regular + 24 GP rounds across
  7 Grand Prixes (GP indexes 9,22,36,53,70,71,72 with 3,3,3,3,4,4,4 rounds).
  Event 0's record is at 0x2D8 with track `EA5D4000:C4BD58C9`, matching the
  World Tour UI observation. `tools/eventmap.py [--order] [--tsv]` prints it.
- `Tracks/tlist.bin` from 0x408 lists the 36 online tracks in order as key
  pairs: 12 USA followed by 16 Europe and 8 Far East. Each pair is found at
  0x3390 of its `Tracks/<region>/<code>/Gamedata.bgd`; `tools/trackmap.py
  --events` prints the tlist index -> track folder -> World Tour event
  indexes. Silver Lake Southbound is tlist index 4, `US/C3_V1`, pair
  `EA5D4000:C4BD58C9`, events 0, 22 (GP1 round 1) and 28.
- `Data/Globalus.bin` holds the 36 track names as UTF-16LE strings (uppercase
  at 0x113e8.. and title case at 0x11a86.., in region/name order: Silver
  Lake Southbound/Northbound, Waterfront, Downtown, Kings of the Road,
  Mountain Parkway, Lakeside Getaway, then Europe, then Far East).
- Not yet confirmed: the host Options page's TRACK cycling order against
  tlist, and how many presses from a given current track reach a wanted one.
  In hostJ (Quick Play, fresh profile), the concrete lobby request was
  Silver Lake (tlist 4, `EA5D4000:C4BD58C9`) and the bottom line said
  `Silver Lake Southbound`, but an Options page frame showed `TRACK Random`
  while the TRACK row was highlighted. A blind Right/Left+A did not change
  the lobby request; the menu remembers its cursor/screen state and needs a
  state log (`0x55CBA0 + 0x13AC`, `+0x1284/+0x1286`, actions at `+0x12C0`)
  before these presses can be automated reliably.

## Probe and first credit prototype

Files: `src/game/coop_probe.c`, `coop_probe.h`; wrappers in
`recomp/recomp_manual.c`; flip hook in `main.c`.

Environment:
- `BO3_COOP_PROBE=1` enables `[COOP]` log lines: flow/module changes, result
  key pairs, track pair, lobby request block, player phase/place, pending
  profile result, profile evaluation medals diff.
- `BO3_COOP_CREDIT=<0..72|auto>`: at the GO of an **online** race (stage
  vtable `0x3A9E5C`) the probe snapshots the target event and whether it is
  open (`0x44D01F[event]`) in the local profile; `auto` picks the first open
  race event below gold there. At the local finish it looks for any car with
  `phase 3, place 1` in the racer array `0x73A1A8` (not only the local car).
  If there is no 1st place yet it retries for up to 720 flips as the racer
  table changes. With a 1st place:
  1. if the event was not open at GO, no credit (unlock gate),
  2. if the existing medal at `profile + 0x386 + event` is already 3, no
     change,
  3. otherwise stages `0x380 = event`, `0x384 = 3`, `0x385 = 1` and calls
     `sub_0001BE60` with the profile in EAX,
  4. logs the before/after medal and open count.
  A copy where the local player loses still credits when the winner's car is
  in its racer array (verified: guest 2nd, winner is the host's car).
- `BO3_COOP_FORCE_FINISH=<flips>` (lab only): N flips after the GO sets the
  local car to phase 3 with place `BO3_COOP_FORCE_PLACE` (default 1).
- At the GO (`phase 1 -> 2` in the online stage) the probe snapshots the
  target event and whether it is open in the local profile. `auto` picks the
  first open race event below gold there. At the local finish it scans the
  racer array `0x73A1A8` for any car with `phase 3, place 1`; if none yet, it
  retries for up to 720 flips as the racer table changes. Only a race with a
  1st place credits, and only if the snapshot said the event was open.

## Verified in the lab

- 2026-12-25: online race between two LAN copies with the user's profile:
  both entered the online stage (`0x3A9E5C`) with 2 racers, forced finish
  logged `FINISH place=1/2`, the credit lookup ran and correctly refused
  event 0 because the profile already had gold there.
- The user's profile has 17 open race events, all with gold (at the moment
  checked), so positive credit needs a fresh profile.
- A fresh profile was created by the scripted first-boot flow and saved as
  `build/coop/fresh-saves3` / reference `build/coop/saves-fresh-ref`.
  (The first-boot sequence that works: Start -> A opens the name keyboard
  with Done highlighted -> A -> Up + A chooses YES to save -> A -> A to pick
  Profile 1 -> A.)
- **Positive credit test with the OR rule passed, end to end (forced finishes,
  fresh profile):**
  - `bash tools/coop/credit_test.sh` (last run
    `runs/coop/credit-20261226-023310`, with the manifest) prints PASS after
    about 7-10 minutes. Host: `campaign event 0 ... matched track
    EA5D4000:C4BD58C9 laps 3`; guest: `... matched track EA5D4000:C4BD58C9
    laps unknown` (by track pair).
  - Host: `FINISH: place=1/2`; winner `racer slot 0 obj=0073A1D0 (local place=1)`.
  - Guest: `FINISH: place=2/2` (the guest lost); winner
    `racer slot 0 obj=0074A7C0 (local place=2)` -- the host's car in the
    guest's racer array. The guest still staged and credited event 0.
  - Both log `race arm ... auto chose event 0 (open=1, old medal=-1) [snapshot
    at GO]`, then `credit: event 0, open at GO=1, old medal=-1`, `staged
    event 0 gold`, `credit: after evaluation: pending=-1 ... event medal -1
    -> 3, open count=4`.
  - Both copies reach `[STAY] the save is written: the autosave page's Continue`.
  - Earlier saved profiles from the credit test had event 0's medal byte at
    file offset `0xE80A` (profile + 0x386 with the profile data at file offset
    `0xE484`) changed from `0xFF` to `0x03`; the current one-lap runs use the
    same path (`build/td4/saves-host` and `saves-guest`).
  - The test forces the finishes, so the RACE ITSELF is not a natural finish;
    but the guest's OR-rule win came from the remote car's state in the racer
    array, which is the real path a losing copy uses when the winner finishes.
  - The unlock gate is exercised live in the event-14 gate run below: a
    fresh-profile guest (event locked at GO) is refused, the user-profile
    host is credited.
- 2026-12-27: Burning Lap (Special Event) events implemented and verified:
  - 16/16 events validated offline against the title's own medal
    (`tools/coop/wt_bl_run.sh`, `runs/coop/wtbl-log.txt`): target times from
    the tracks' Gamedata.bgd (`tools/wt_targets.tsv`), 1 lap, 1 racer,
    classes and lap counts in `tools/wt_laps_measured.tsv`.
  - `bl_medal_test.sh` (run `blmedal-20261227-211041`) PASS: best lap 125 s
    -> silver 2 on both copies (journal CREDIT b=2, autosave); best lap
    200 s -> no medal, no credit, no journal line.
  - `bl_test.sh` (run `bl-20261227-213201`) PASS: natural 1-lap online race
    on event 2 (Waterfront Westbound, 1 lap, COMPACT, `w7 01000200`); the
    guest 1st (best lap 137.583 s), the host 2nd (own best 144.783 s); both
    copies credited bronze 1 from the race's best lap of either player and
    autosaved.
  - `bl_hspc_test.sh` (run `blhspc-20261227-224920`) PASS: event 28 (HSPC
    car) -> SERIES LOCK 7 RACE SPECIAL (`w7 01000700`), the title's series
    prompt (state 0x0F), both copies picked a `pveh/HSPC` car and both
    credited gold 3 (`CREDIT event=28 a=-1 b=3`) and autosaved.
  - Regression around the Burning Lap changes: `campaign_test` (run
    `regression-20261227-184516`, the w7 grep updated to the SERIES LOCK
    `02000200`), `event_sync_test` (the `td4_host.sh` CREATE GAME press now
    verifies the online page cursor, a lost press is repeated),
    `manual_announce_test` (the ticker grep updated to the progress suffix
    `COOP E4 2L 1/3`) and `campaign_eu_test` PASS; earlier in
    `regression-20261227-180418`.
  - The 46-event manifest in the campaign tests (`regression-20261227-215352`):
    `campaign_ui_test` PASS (now with the lab manifest
    `lab_campaign_auto.txt`: the default manifest's Burning Lap events 1 and
    2 are open in a fresh profile) and `campaign_eu_test` PASS (US events
    gold -> first open, not-done manifest event is still 24);
    `campaign_card_test` PASS in `regression-20261227-222733` (run
    `card-20261227-222733`): with fresh + `BO3_COOP_LAB_GOLD=0,1,2,3` the
    manifest has events 0, 1 and 2 gold, so the heading is `CO-OP WORLD TOUR
    3/46 - CHOOSE EVENT`; rows E4 / E6 / E8, Down+A picks event 6 (`w7
    01000200`), timeout picks event 4 (`w7 02000200`).

## First-boot profile script

`tools/coop/fresh_profile.sh` creates and saves a fresh Profile 1 with the
real title screens: Start -> A opens the name keyboard with Done highlighted
-> A -> Up + A selects YES in "Would you like to save your profile?" -> A ->
A selects Profile 1 -> A past any follow-up. The saved data is
`build/coop/fresh-saves3`; `build/coop/saves-fresh-ref` holds its UDATA/TDATA
and is what `credit_test.sh` copies for the two copies.

## Still open

- The campaign covers the 60 in-scope events: the 15 Race + 15 Face-Off
  events (1st-place rule), the 16 Special Event / Burning Lap events (1-lap
  race, best lap of either player against the event's target times, done
  with any medal; section "Burning Lap / Special Event events") and the 14
  Road Rage events (1-lap race in the lobby's Road Rage game mode, the two
  players' summed takedowns against the event's takedown targets, done with
  any medal; section "Road Rage research", validated online in run
  `rr-20261228-053443`). Out of scope (not in the manifest, uncredited):
  Eliminator (6) and the 7 Grand Prix (24 rounds) - their win rules would
  need an online mode and tracking (elimination, points); see the table in
  design.md.
- The World Tour events' own lap counts are not the track Gamedata defaults:
  event 0's HUD shows LAP 1/2 while the track default is 3. All 60 in-scope
  events are measured now (sections "Measured World Tour lap counts",
  "Burning Lap / Special Event events" and "Road Rage research",
  `tools/wt_laps_measured.tsv`, `tools/coop/wt_laps_run.sh`,
  `tools/coop/wt_bl_run.sh`, `tools/coop/wt_rr_class.sh`), so
  `coop_campaign.txt` carries the event's own lap counts and classes; it is
  regenerated with the 60 events (60 measured, `tools/laps.py --check`
  clean).
- Disconnect-resilience: both halves are in place in the probe: the credit
  journal + recovery at boot (`journal_test.sh`) and the cross-player pending
  credit on the Takedawn side channel (`pending_test.sh`): an eligible guest
  killed at the GO gets event 4 when it returns to the host's lobby. The
  journal records the credited medal and the host sends each Burning Lap
  credit as a `d[3] = 2` (event, medal) side packet. The campaign progression
  itself is the loaded profile's medals plus the journal's CREDIT set (the
  campaign step picks the first open, not-done manifest event every lobby).
- Launch an online game with the career parameters beyond track, laps,
  mode and car class (event type: the online lobby's Single Race only plays
  races; Road Rage / Eliminator / GP rules are out of scope) and a real
  in-game campaign UI (host picks event, guest joins, next event). The car
  class is done: the host campaign step writes the event's class into the
  lobby request's SERIES LOCK and the title asks players whose car does not
  match to pick a car of that class.
- Map event indexes to UI names/positions (GP rounds vs regular events).
