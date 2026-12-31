# Takedawn Co-op World Tour

Working project folder for an online co-op World Tour mod of Takedawn 0.3.1.

- `takedawn/` - fork of xenophobentx/takedawn v0.3.1, branch `coop`
  (commit "Add online-to-career credit probe and LAN lab scripts").
- `xboxrecomp/` - toolkit at tag `takedawn-0.3.1`.
- `docs/design.md` - agreed rules, architecture, status.
- `docs/lab.md` - how to run the two-copy LAN lab and the one-command credit test.
- `docs/phase2-findings.md` - technical map of the career and online flows,
  addresses, and what is verified.
- `tools/xbe.py`, `tools/genfunc.py`, `tools/eventmap.py`, `tools/trackmap.py` -
  helpers used for the analysis (World Tour event -> track key -> track file
  mapping included).

## What works now

The first prototype, verified end to end with two LAN copies on one PC:

1. Both copies play an online Single Race on Silver Lake Southbound (the
   online Quick Play default). That is the same track and mode as World Tour
   event 0: USA > Silver Lake > RACE (Compact). At the GO, `coop_campaign.txt`
   matches the race's track pair and laps to event 0; each copy snapshots
   whether event 0 is open in its local profile.
2. The host finishes 1st and the guest finishes 2nd (the lab forces the
   finishes after GO; real finishes use the same phase 2 -> 3 observation and
   the racer array scan).
3. The finish scans the racer array `0x73A1A8` for any car with `phase 3,
   place 1`: on the host it is its own car; on the guest it is the host's
   remote car. So the losing guest also credits through the OR rule, as long
   as its local event was open at GO.
4. Each copy stages a gold medal for that World Tour event, runs the title's
   profile evaluation, and the title's post-race autosave writes it.
5. Verified: event 0 medal -1 -> 3 on both; open race events 1 -> 4; both
   reach the autosave page.

Also verified in the lobby: the host's Options page (Y -> GAME OPTIONS) can
set GAME MODE, REGION, TRACK, LAPS and SERIES LOCK; setting LAPS to 1
changes the lobby request w7 from `0x3000000` to `0x1000000` through the
title itself. In a coded CREATE GAME, REGION must be set to a concrete region
before TRACK becomes editable, and TRACK only cycles the tracks unlocked in
that profile (a fresh profile has only Silver Lake; the user-profile test
cycled 8 USA tracks). Chosen track 5 (`EA845000:C4BD58C9`, Silver Lake
Northbound) was applied to the lobby request at flip 4804. A natural autopilot
race still did not finish on this PC, so the scoring tests keep using the lab
forced finish.

The Options page is now driven with feedback instead of blind presses:
`tools/coop/host_options.py <rundir> <trackA:trackB> <laps>` reads the
probe's `lobby:` and `OPT region=R track=T laps=L key=A:B` lines and
presses the pad until REGION is USA, the wanted track pair is selected and
LAPS has the wanted value, then verifies the `lobby-req` line the title
sends. The probe also logs the Takedawn Online page's code-entry cursor
(`xl: page=... cursor=R count=C`), which `td5_codekeys.py` uses so the guest
can reliably type the code and join a coded CREATE GAME.

`bash tools/coop/credit_event_test.sh` runs the whole second-event lab:
coded host -> host_options.py picks the event's track and laps in Options ->
guest joins with the code -> forced 1st/2nd -> credit check. The defaults are
the **World Tour Race event 4** setup: fresh profile (`saves-fresh-ref`) with
`HOST_GOLD=GUEST_GOLD=0,1,2,3` so event 4 is open with no medal,
`LAB_TRACK=3` so the Options page offers its track `C4E45000:C4BD58A3`,
`LAPS=2` (matching `coop_campaign.txt`), `EVENT=4`; the
host's manual pick for the lobby request announces event 4 and both copies
credit it (-1 -> 3). Another lab setup has printed PASS:
- **Event 14** (lab target, type field 3) on the user profile
  (`build/td3/saves-ref`) with
  `EVENT=14 TRACK=C4E45000:C4BD58A3 LAPS=1
  CAMPAIGN=tools/coop/lab_campaign_event14.txt`: both copies credit it, and
  with `SAVE_GUEST=../build/coop/saves-fresh-ref EXPECT=host_only` the
  unlock gate refuses the guest.

The lobby's offered tracks are the flags at `0x44D0CC` (rebuilt by the
profile evaluation: a track is offered when a race event on it is open and
has a medal, plus starter track 4); `BO3_COOP_LAB_TRACK` adds one flag in
memory. See `docs/phase2-findings.md` for the rule, the two profile buffers
and the run ids.

`bash tools/coop/journal_test.sh` (~11 minutes) checks the credit journal:
an event-4 race is credited, the guest's game is killed right after its
credit and before the title's autosave, and a recovery copy on the
uncredited save must re-stage and evaluate event 4 from the journal
(`PASS: the guest's event 4 credit was journaled before the kill and
recovered ...`). A credit is recovered only into the save that earned it or
a later save of the same profile (branch `fix/bug-review`, not yet run in the
lab; `docs/phase2-findings.md` "Which profile a journal record belongs to").

`bash tools/coop/campaign_test.sh` (~9 minutes) checks the host campaign
step (`BO3_COOP_HOST_NEXT=1`): with the lab manifest
`tools/coop/lab_campaign_auto.txt` (event 4 = 2 laps) the mod itself takes
event 4 as the next campaign event, marks its track offered and writes
C4E45000:C4BD58A3 / 2 laps into the lobby request (no `host_options.py`, no
`BO3_COOP_LAB_TRACK`); the guest joins with the code and both copies credit
event 4 (`PASS: the host's campaign step put event 4 ... into the lobby
itself; both copies credited it.`). `bash tools/coop/campaign2_test.sh` runs
two races in one session (stay mode) on
`tools/coop/lab_campaign_auto2.txt`: event 4 (2 laps), then event 6
(9F445000:C4BD587D, 1 lap) chosen by the host campaign step after event 4
was credited (`PASS: one session advanced on its own from event 4 (2 laps)
to event 6 (1 lap) and both copies credited each event.`).

The host also announces the event it chose on the side channel (event index,
laps, game mode, race id), so the guest takes that event directly instead of
matching the manifest by track pair. `bash tools/coop/event_sync_test.sh`
(~10 minutes) checks it with the ambiguous lab manifest
`tools/coop/lab_campaign_samepair.txt` (decoy event 14 at 1 lap listed
before event 4 at 2 laps on the same track pair): the guest credits the
host-announced event 4, the decoy stays untouched (`PASS: the guest took
the host-announced event 4 (2 laps) despite the decoy event 14 sharing its
track pair; both copies credited event 4.`).

The mod is on by default now (no `BO3_COOP_*` flag needed): credit is
`auto` against the manifest, the host campaign step picks the next event in
the lobby, and only the important `[COOP]` lines are logged (`BO3_COOP=0`
turns the mod off; `BO3_COOP_PROBE=1` gives the full lab log; lab shortcuts
like `BO3_COOP_FORCE_FINISH` / `BO3_COOP_LAB_*` stay env-gated).
`bash tools/coop/default_test.sh` (~9 minutes) checks this normal-play
configuration: with no probe/credit/host-next flags the host chooses event
14 itself, the guest takes the announcement and both credit it
(`PASS: with no mod env flags the host chose event 14 itself, the guest
took the announcement and both credited it (-1 -> 3).`).

The campaign manifest (`coop_campaign.txt`) lists the **60 in-scope World
Tour events** in progression order: the 15 Race events (regular events with
PrgData type field f14 = 0 whose event key's second dword has high 16 bits
`0x135D`), the 15 Face-Off events (f14 = 0, `0x13CD`; 1-on-1 races for a
car, so the same 1st-place rule applies - see `docs/design.md`
"Event-type win rules"), the 16 Special Event / Burning Lap events
(f14 = 4): 1 lap each, credited with the medal (gold 3 / silver 2 / bronze
1) of the race's best lap of either player against the event's own target
times (`tools/wt_targets.tsv`, read from the tracks' Gamedata.bgd event
records, embedded in the probe as `s_event_bl_target[]`), done with any
medal; and the 14 Road Rage events (f14 = 3): 1 lap each in the online
lobby's Road Rage game mode (lobby request `w5 = 1`), credited with the
medal (gold 3 / silver 2 / bronze 1) of the two players' summed takedowns
(each player's own car `+0x1138`) against the event's own takedown targets
(`tools/wt_rr_targets.tsv`, embedded as `s_event_rr_target[]`), done with
any medal. `py -3 tools/laps.py` prints the kinds; out of scope and not in
the manifest: f14 = 1 Eliminator (6) and the 7 Grand Prix (24 rounds). The
manifest is generated by `tools/manifest_gen.py`
(`py -3 tools/manifest_gen.py`): e.g. 0 Silver Lake Southbound Race
(`EA5D4000:C4BD58C9`, 2 laps), 4 Downtown Northbound Race
(`C4E45000:C4BD58A3`, 2), 6 Waterfront Eastbound Face-Off
(`9F445000:C4BD587D`, 1), 8 Kings Of The Road Eastbound Face-Off
(`0C445000:C4BDA5FA`, 1), 10 Lakeside Getaway Northbound Face-Off
(`69445000:C4BD9418`, 1), 11 Downtown Southbound Race (3), 16 Lakeside
Getaway Southbound Race (1), 18 Kings Of The Road Westbound Race (1), 24
Winter City Eastbound Race (3, track default for now), 58 Island Paradise
Northbound Race (3, track default), 64 Tropical Drive Westbound Race (2,
track default)... The names match the title's lobby bottom line
(`tools/coop/trackname_probe.sh`) and its track-name table, which the probe's
development log dumps for all 36 tracks (`trackname <tlist>:`).

The lap count per event is the **event's own lap count measured from the
game** where known (`tools/wt_laps_measured.tsv`: the race module's lap
count at the GO read by the lab switch `BO3_COOP_LAPLOG=1` in the offline
World Tour race the Crash Nav starts; `bash tools/coop/wt_laps_run.sh
<event>...` runs each event on the walker-only backend, about 80-100 s each,
moving the Select Region and Select Location cursors as listed in
`tools/wt_laps_nav.txt`, and checks the track pair and racer count logged at
the GO against the manifest). All 30 Race / Face-Off events are measured
(events 0 and 4 also match their race HUD `LAP 1/2` frames), so the manifest
carries the event's own lap counts; 13 of the 30 differ from the track's
Gamedata default (e.g. event 6: 1 vs 3, event 16: 1 vs 2, event 33: 2 vs 3,
events 61/62: 2 vs 3, events 64/65: 1 vs 2). The 16 Burning Lap events are
1 lap and the 14 Road Rage events are 1 lap in the online Road Rage game
mode; their classes were measured from the offline car select preview
(`tools/coop/wt_rr_class.sh <event>...` with `tools/wt_rr_nav.txt`, about
1.5-2 minutes per event, no race driven: the first `pveh/<CLASS>/CARn.bgv`
loaded is the event's class, summary `runs/coop/wtrr-cls-log.txt`). `py -3
tools/laps.py --check takedawn/coop_campaign.txt` checks the manifest
against the measured table (and the track default for any event without a
measured entry), and also checks the probe's per-event car class table
(`s_event_series_lock[]` in `src/game/coop_probe.c`) against the measured
classes (all 60).

The host campaign step also puts the event's **car class** into the online
lobby's SERIES LOCK (the lobby request word 7 bits 8..15: 2 Compact, 3
Muscle, 4 Coupe, 5 Sport, 6 Super; `docs/phase2-findings.md` "SERIES LOCK
(car class) in the lobby request"). The title then enforces the class like
the World Tour event: a player whose car is not of that class gets the
title's own "CAR SERIES HAVE CHANGED FOR THIS EVENT. PLEASE SELECT A NEW
CAR." dialog and a SELECT CAR list filtered to the event's series. With the
fresh profile (`BO3_COOP_LAB_GOLD=0,1,2,3`) events 4 and 6 are Compact, so
`bash tools/coop/campaign_full_test.sh` PASSes with the class lock
(`w7 02000200` / `01000200`); `bash tools/coop/campaign_eu_test.sh` PASSes
with event 24 (Coupe, `w7 03000400`) and `bash
tools/coop/campaign_asia_test.sh` PASSes with event 58 (Super, `w7
03000600`): the host's lab harness (`td4_host.sh`) accepts the title's
dialog and picks the first car of the requested series, and the guest's join
car select is already filtered to that series. A single-host campaign run
with `BO3_COOP_LAB_GOLD=0..10` picks Muscle event 11 (`w7 03000300`), shows
the dialog and the filtered MUSCLE car list, and after picking a Muscle car
the lobby reads `... - 3 Laps - MUSCLE Series lock` (`docs/phase2-findings.md`
"SERIES LOCK (car class) in the lobby request").

The offline **Crash Nav crash** (access violation in the sound streamer when
the music streamer overwrote a slot's WBND bank header between the header
read and its parse) is fixed in the fork (`src/game/soundstream.c` wrapping
`sub_001CE500`; restores the header from the bank file before the parse) and
submitted upstream as PR https://github.com/xenophobentx/takedawn/pull/212.
`bash tools/coop/sndstream_lab_scene.sh` (~1 minute, `BO3_SNDSTREAM_LAB=1`)
checks the restore; `tools/coop/wt_race_scene.sh` walks main menu > Crash Nav
> USA > Silver Lake > RACE > car into the offline World Tour race. See
`docs/phase2-findings.md` "Crash Nav crash: cause and fix". At the GO the host keeps the
event its campaign step applied (even when a manifest line with the same
track pair or laps comes first); `bash tools/coop/event_pick_test.sh` (~9
minutes) checks that with a decoy (`lab_campaign_dup.txt`), and
`bash tools/coop/campaign_full_test.sh` (~15 minutes) runs two races in one
session with the default manifest (fresh profile + `BO3_COOP_LAB_GOLD=0,1,2,3`:
event 4 Downtown Northbound Race 2 laps, then the next open manifest event is
event 6 Waterfront Eastbound Face-Off 1 lap, both copies crediting both -
also showing a Face-Off event credits through the same path).
When the host picks the track by hand (`BO3_COOP_HOST_NEXT=0`), the mod now
also picks the manifest event for the lobby's track pair and lap count
(preferring the first line open and below gold on the host) and announces
it, so the guest takes the same event even when a track pair has several
manifest lines; `bash tools/coop/manual_announce_test.sh` (~10 minutes)
checks this with the same-pair, same-laps decoy manifest
(`lab_campaign_dup.txt`).
`bash tools/coop/campaign_eu_test.sh` (~11 minutes) stages the US events gold
(lab) so the campaign advances to EU event 24 Winter City Eastbound (3 laps)
and both copies credit it; `bash tools/coop/campaign_asia_test.sh` (~10
minutes) does the same for the US+EU events gold, reaching Asia event 58
Island Paradise Northbound (3 laps).

A **natural finish** (no forced-finish lab shortcut) is confirmed:
`bash tools/coop/natural_finish_test.sh` (~13 minutes) runs event 4 at 1 lap
with both copies on the title's own AI (`RECOMP_DEBUG=autopilot=1`); the host
finishes 1st (`place=1/2 time=93.633 laps=1`), the guest 2nd
(`place=2/2 time=114.500`), both credit event 4 through the OR rule and
autosave. The simulation runs about 3x slower than real time on this PC, so
a 1-lap race takes ~8-9 minutes of real time.

**CO-OP WORLD TOUR in the main menu**: while online play is on, the main
menu lists `CO-OP WORLD TOUR` right below `TAKEDAWN ONLINE` (line 4: BURNOUT
3 WORLD TOUR, SINGLE EVENT, MULTIPLAYER, TAKEDAWN ONLINE, CO-OP WORLD TOUR,
DRIVER DETAILS, QUIT; offline the menu stays the title's five lines + QUIT).
A on it goes through the title's own online flow (SELECT GAMERTAG) into the
online page in its co-op mode: heading `CO-OP WORLD TOUR` with two lines,
`HOST A CO-OP GAME` (the CREATE GAME flow: a public game with a code to
send) and `JOIN WITH CODE` (the code entry). B leaves the page and returns
to the main menu with the cursor back on CO-OP WORLD TOUR; TAKEDAWN ONLINE
still opens the four-line page. `bash tools/coop/menu_coop_test.sh` (~8
minutes) checks both copies (headless, `RECOMP_ONLINE=lan`): the line lists,
opens the co-op page, JOIN WITH CODE opens the entry and B returns to the
co-op page on that row, B returns to the main menu on the line,
TAKEDAWN ONLINE is the four lines, DRIVER DETAILS (line 5) and QUIT (line 6)
still work; HOST A CO-OP GAME makes the game through the title's create
state and the lobby shows the co-op campaign's event 0 in the lobby line.

**Co-op lobby line**: when the mod has an event for the lobby, the title's
whole lobby status line is the co-op one (fits the 63-character line):
`CO-OP WORLD TOUR E0 2L 0/60 - CODE 7K2MX - HOST: SEND CODE` (host alone,
send the code to a friend), `... - HOST: PRESS START` (all cars picked),
`... - WAITING FOR HOST`, `... - PICKING A CAR`, `... - PICK A CAR` (after a
car-series change), `... - STARTING` / `... - STARTING IN N S`, `... - WAITING
FOR RACERS`; Road Rage events show `RR` instead of the lap count (`E14 RR
0/60`); with no next campaign event the badge is `ALL EVENTS DONE` / `NO OPEN
EVENT` (`CO-OP TOUR - ALL EVENTS DONE - CODE 7K2MX - HOST: PRESS START` when
the full prefix does not fit; `CO-OP TOUR` is the short prefix). A vote or a
peer that cannot be reached keeps the title's own status line plus the short
`COOP ...` suffix. `bash tools/coop/ticker_test.sh` (~4 minutes) checks it
(fresh profile + default manifest, event 0: `CO-OP WORLD TOUR E0 2L 0/60 -
CODE ... - HOST: SEND CODE` on the host, the same with `- WAITING FOR HOST`
/ `- PICKING A CAR` on the guest, and a host frame is captured).
`bash tools/coop/campaign_ui_test.sh` (~7 minutes) checks the two "no next
campaign event" texts with the lab manifest `tools/coop/lab_campaign_auto.txt`
(events 0 and 4 - the default manifest now also lists the Burning Lap
events, which are open in a fresh profile): with a fresh profile +
`BO3_COOP_LAB_GOLD=0` (event 0 gold, the rest of the manifest locked) both
lobbies show `CO-OP ... NO OPEN EVENT` (the host announces it on the side
channel, `d[4]=0xFF`); with every manifest event gold
(`BO3_COOP_LAB_GOLD_ALL=1`) the host lobby shows `CO-OP ... ALL EVENTS DONE`.

**Result notice**: after a race, back in the lobby, both copies show the
title's own question box with the co-op result: heading `CO-OP WORLD TOUR -
RESULT`, the event (`E4 US/C2_V2 2L`, `E0 SILVER LAKE SOUTHBOUND 2L`, `E14
DOWNTOWN NORTHBOUND RR`), the outcome (`GOLD MEDAL - CREDITED`, `SILVER
MEDAL - CREDITED`, `BRONZE MEDAL - CREDITED`, `NO MEDAL - NOT CREDITED`,
`LOCKED EVENT - NO CREDIT`, `ALREADY COMPLETED - GOLD`) and a detail row
(`BEST LAP 137.583 S` for Burning Lap, `TAKEDOWNS 9 - TARGET 9/5/2` for Road
Rage, `FINISHED 1ST` / `FINISHED 2ND` for a Race, `FROM AN EARLIER RACE` for
a pending credit from the host's mask). A or B closes it, or 8 s without
input; the host's campaign step waits for the notice before taking the next
event / showing the campaign card. `bash tools/coop/notice_test.sh` (~8
minutes) checks it end to end: event 4 forced finish, both copies set the
notice (`GOLD MEDAL - CREDITED | FINISHED 1ST/2ND`), the box opens in the
lobby for 8 s and times out, then the host's campaign step runs (`host has no
next campaign event (all campaign events gold)`) and the lobby line becomes
`CO-OP TOUR - ALL EVENTS DONE ...` on both copies.

`bash tools/coop/quickplay_campaign_test.sh` (~10 minutes) checks QUICK PLAY
lobbies (no game code), where Takedawn's random track vote would otherwise
replace the campaign's track after 15 s: with the campaign step on, `vote.c`
asks `bo3_coop_probe_vote_block()` and skips the vote (`[VOTE] the co-op
campaign owns the lobby's track: no vote in this game`), the title's own
quick play countdown starts the race, and the race is the campaign event
(fresh profile + `BO3_COOP_LAB_GOLD=0,1,2,3`: event 4 Downtown Northbound,
2 laps, COMPACT, `w7 02000200`, both copies credit and autosave). With
`BO3_COOP_HOST_NEXT=0` (lab manual track pick), or when the host has no
campaign event to play, the vote still runs.

**Campaign card**: when the host's campaign step has several open, not-done
manifest events (up to 4), it opens the title's own question box as a small
menu in the lobby: heading `CO-OP WORLD TOUR <done>/<total> - CHOOSE EVENT`
and one row per event (`E4 DOWNTOWN NORTHBOUND 2L`, `E6 WATERFRONT EASTBOUND
1L`, ...). The d-pad (Down/Up) moves the box's cursor, A picks the row, B
dismisses (row 0) and 9 s without input picks the row the cursor is on (row
0 = the next event, so an untouched lobby behaves as before); with a single
candidate the event is applied directly, no card. While the card is up the
host's START is held; the guest receives the chosen event through the
existing announcement. `bash tools/coop/campaign_card_test.sh` (~16 minutes)
checks it: the host's Down+A picks row 1 (event 6, 1 lap, COMPACT, `w7
01000200`), both copies credit and autosave; a second host without a press
lets the timeout pick row 0 (event 4, `w7 02000200`).

**Burning Lap / Special Event events** (16, in the manifest after the Race /
Face-Off events in progression order): played as **1-lap online races** and
credited with the medal of the race's **best lap of either player** (the
smallest valid best lap `car + 0x110C` of the cars in the racer table)
against the event's own target times: gold 3 if <= gold, silver 2 if <=
silver, bronze 1 if <= bronze, slower than bronze = no medal and no credit
(the event stays open). The targets are the title's own thresholds from the
tracks' Gamedata.bgd (`tools/wt_targets.py` -> `tools/wt_targets.tsv` ->
`s_event_bl_target[]` in `coop_probe.c`); `tools/coop/wt_bl_run.sh <event>...`
validated all 16 offline against the medal the title itself awards (~3-5 min
per event, summary `runs/coop/wtbl-log.txt`: 16/16 match, bronze / silver /
no medal cases seen). A Burning Lap event counts as done with any medal; the
journal and the pending credit carry the medal (the side channel's
result packet). `bash tools/coop/bl_medal_test.sh` (~22 minutes)
checks the medal mapping with the lab lap override `BO3_COOP_LAB_BLAP`:
best lap 125 s on event 2 (targets 116/132/160 s) -> silver 2 on both copies
(journal `CREDIT event=2 a=-1 b=2`, autosave); best lap 200 s -> no medal,
no credit, no `CREDIT` line. `bash tools/coop/bl_test.sh` (~20 minutes) runs
a natural 1-lap race (no forced finish, no override) on event 2 (Waterfront
Westbound, 1 lap, COMPACT, `w7 01000200`): the guest finishes 1st with best
lap 137.583 s, the host 2nd (own best 144.783 s), and both copies credit
bronze 1 from the best lap of either player and autosave.
`bash tools/coop/bl_hspc_test.sh` (~12 minutes) checks a Burning Lap event
whose Special Event car is class HSPC (`pveh/HSPC`, SERIES LOCK 7 RACE
SPECIAL): event 28 with `BO3_COOP_LAB_GOLD_ALL=28`, `BO3_COOP_LAB_BLAP=85`
-> `w7 01000700 series=7`, the title's CAR SERIES CHANGED prompt (state
0x0F), both copies pick a RACE SPECIAL car, and both credit gold 3
(`CREDIT event=28 a=-1 b=3`) and autosave.

**Road Rage events** (14, in the manifest in progression order): played as
**1-lap online races in the lobby's Road Rage game mode** (Options GAME
MODE row -> lobby request `w5 = 1`; BLUE TEAM SERIES LOCK -> w7 bits 8..15
= the event's class, RED TEAM SERIES LOCK -> w6 bits 8..15, RED TEAM
INFINITE BOOST -> w6 bits 16..23, the title's default `w6 = 01010024`
already has the red lock 0 and the boost 1; the 1 lap is w7's top byte).
The online Road Rage race ends after the lobby's laps (a 3-lap probe
finished all cars at ~350 game s; 1 lap finishes in ~100 s). Offline the
events are 180 s battles against 3 rivals with gold/silver/bronze
**takedown targets** in Gamedata.bgd (event 14: 9/5/2; `tools/wt_rr_targets.py`
-> `tools/wt_rr_targets.tsv` -> `s_event_rr_target[]`). The player's
takedowns live at `car + 0x1138` (`BO3_COOP_LAB_RRTAKEDOWNS=<n>` pins the
local count; the title's medal index `0x73B914` / `car + 0x1144` is 0
bronze, 1 silver, 2 gold, 4 none; offline bronze and silver validated with
the pin). In co-op each copy knows only its own car's live count (the
peer's car in the racer table is synced only when it finishes), so each
copy reports its own count over the side channel (`d[3] = 3`: event, count,
phase 2 racing / 3 finished; sent while the race and its result run -
`vote.c` now hands side-channel packets to the probe outside the lobby
too; the first finisher waits for the other's finished report). The credit
is the medal of the summed counts against the event's targets (done with
any medal; pending medal kind 1, journal `CREDIT`, the side channel's
result packets, as for Burning Lap). If no side report arrives the synced
racer-table counts are used once every racer has finished, and when the
race is left (or 1500 flips pass) without the other finishing the last known
counts are used.
`bash tools/coop/rr_test.sh` (~14 minutes, `NO_BURST=1`: `RR_PIN_H=5
RR_PIN_G=4 bash tools/coop/rr_test.sh`) checks event 14 (`BO3_COOP_LAB_GOLD_ALL=14`,
`tools/coop/lab_campaign_rr.txt`): the host applies `track
C4E45000:C4BD58A3`, 1 lap, mode 1 and the event's class; the race ends
after 1 lap (~100 game s); host 5 + guest 4 = 9 takedowns -> both copies
credit gold 3, journal `CREDIT event=14 a=-1 b=3`, autosave (run
`rr-20261228-053443`; `RR_PIN_H=5 RR_PIN_G=0` -> sum 5 -> silver 2, with
the measured class `w7 01000300 series=3` and the title's CAR SERIES
CHANGED prompt, `rr_test.sh` PASS in run `rr-20261228-061518`;
`RR_PIN_H=1 RR_PIN_G=0` -> sum 1 -> no medal, no credit, no `CREDIT` line,
both autosave, PASS in run `rr-20261228-063330`). The 14
event classes were measured with
`tools/coop/wt_rr_class.sh` (COMP 3; MSCL 14, 20; CUPE 25, 26, 31; SPRT
39, 45, 47, 48; SUPR 55, 60, 66, 68). Research probes remain:
`tools/coop/wt_rr_run.sh <event> <right> <region_down>` (offline RR;
`BO3_COOP_LAB_RRDUMP=1`, `RRDETAIL=1`, `RRFULL=1`, `RRTAKEDOWNS=<n>`),
`tools/coop/rr_lobby_probe.sh` and `tools/coop/rr_online_probe.sh` (the
latter with `NO_BURST=1` is ~6x faster); details in
`docs/phase2-findings.md` "Road Rage research".

`bash tools/coop/late_winner_test.sh` (~10 minutes) checks the finish
order: the guest (forced 2nd) crosses the line 600 flips before the host
(forced 1st) and credits event 4 at once (the title's place sorter makes the
lone finisher place 1); the host credits when it finishes 1st later and both
autosave (`PASS: the guest (forced 2nd, first across the line) credited event
4 at once via the title's place 1 on the lone finisher ...`).

`bash tools/coop/pending_test.sh` (~15 minutes) checks the cross-player
pending credit: the guest is killed at the GO of the event-4 race (only
`ARM event=4 a=1` in its journal), the host credits event 4 alone, and when
the guest returns to a new lobby the host tells its last races' results on
the Takedawn side channel (the track vote's 24-byte channel); the guest,
whose journal has the same race id, applies the pending credit (`pending credit ... event 4 applied:
medal -1 -> 3`, `CREDIT event=4` in its journal).

## Update notice (next release: coop-pre3)

The Windows build from branch `feat/update-notice` carries its release number
in one place, `src/game/coop_release.h` (`COOP_RELEASE_NUMBER 3`,
`COOP_RELEASE_TAG "coop-pre3"`). When the player uses the co-op menu (selects
CO-OP WORLD TOUR or opens that page), one background thread per start sends a
single HTTPS GET to
`https://api.github.com/repos/CowJuice69/TakedawnCoop/releases?per_page=20`
(WinHTTP, 5 s timeouts, 1 MB body limit, generic User-Agent, no user data, no
redirects). The pure parser in `src/game/coop_update_parse.c` takes the
highest N of the non-draft tags that match exactly `coop-pre<digits>`
(regardless of list order); if N is higher than the built number, the bottom
description line of the CO-OP WORLD TOUR page shows:

`Co-op pre-release N is available. Both players need the same version. github.com/CowJuice69/TakedawnCoop/releases`

Only N comes from the response; the URL is a constant in the program. The
notice never downloads or installs anything, is silent on any failure, never
blocks the start, and does not change the game, the simulation or the online
protocol. `BO3_COOP_UPDATE=0` turns it off; it is also off with `BO3_COOP=0`,
in headless runs, and in the lab scripts (`tools/coop/*.sh` and
`tools/headless/scene_lib.sh` export `BO3_COOP_UPDATE=0`). Non-Windows and PAL
builds compile a stub. The parser and notice text have unit tests
(`tests/coopupdate`, `ctest -R bo3_coopupdate`); the build compiles, but the
live request and the on-screen notice have **not** been run in the game yet.

**Pre-release 2 users must update by hand once**: pre-release 2 has no update
check, so it cannot show this notice. Extract the pre-release 3 zip into a
new folder and start `JOGAR.bat` as before; from pre-release 3 on, newer
pre-releases show the notice.

## Quick test (Git Bash, from `takedawn/`)

Close any running Takedawn/burnout3 first, and wait ~15 s after a previous
run before starting the next one: a join started a few seconds after another
run's copies were killed can stall at `FAIL: no '[NET] lobby line' in the
log after 60s` (the scratch LAN lab's ports/sockets not settled yet); just
run it again.

```bash
bash tools/coop/credit_test.sh
```

It takes about 7-10 minutes and prints PASS with the `[COOP]` credit lines.
Logs are left under `runs/coop/credit-<timestamp>/` (host/log.txt,
guest/log.txt). The test uses `build/coop/saves-fresh-ref` (fresh Profile 1)
and the `takedawn/coop_campaign.txt` manifest (the 60 in-scope Race + Face-Off + Burning Lap + Road Rage events).

For debugging, the interesting lines are:

```
[COOP] campaign manifest 'coop_campaign.txt': 60 event(s)
[COOP] race arm flip=...: campaign event 0 'Silver Lake Southbound - Race (World Tour event 0)' matched track EA5D4000:C4BD58C9 laps 2 ... [snapshot at GO]   (host)
[COOP] race arm flip=...: host-announced campaign event 0 '...' matched track EA5D4000:C4BD58C9 laps 2 ... [snapshot at GO]   (guest)
[COOP] racers go+180 ... car=... phase=2 place=... (host and guest cars)
[COOP] FINISH: place=1/2 ...            (host)
[COOP] FINISH: place=2/2 ...            (guest)
[COOP] winner: racer slot 0 obj=... (local place=2)   (guest: host's car)
[COOP] credit: event 0, open at GO=1, old medal=-1 ...
[COOP] eval done: pending=-1 ... medals changed: 0:-1>3
[COOP] credit: after evaluation: pending=-1 ... event medal -1 -> 3, open count=4
[STAY] the save is written: the autosave page's Continue
```

## Not yet done

- **Real two-PC internet test**: everything validated so far is one-PC LAN
  lab; the checklist for the first internet session (build, manifest,
  server/ports, Race / Burning Lap / Road Rage checks, what to collect) is
  `docs/internet-test.md`. The main open question there is natural
  takedowns in a 2-player online Road Rage race (the lab injected them).
- **Lab runs of branches `fix/bug-review` and `feat/coop-improvements`**
  (journal bound to a save and kept in the save folder, race ids, the check
  that all players have the same mod and events, the locked event notice, the
  lobby's live event, Road Rage with a player dropping out, the vote with no
  campaign event, the menu line): compiled and checked outside the game only.
- The update notice (branch `feat/update-notice`) is unit tested and
  compiled, but has not been run in the game or against the live GitHub
  Releases API, and no pre-release 3 zip has been built or published.
- The guest cannot read the lobby's game mode itself; it relies on the mode
  the host announces.
- PAL builds: the mod is NTSC-U only.
- Natural takedowns in a 2-player online Road Rage race (see above).

## Credits

Created and maintained by [CowJuice69](https://github.com/CowJuice69). Bug fixes and code review with help from [Claude](https://claude.com) (Anthropic).
