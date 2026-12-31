# Takedawn Co-op World Tour — design notes

Status: Phase 0 complete (build and two-copy LAN lab); Phase 2 first
prototype done (online 1st -> local World Tour event credit -> profile
evaluation -> autosave, verified with two copies; lab forced finish).
Started 2026-12-25.

## Goal

True online co-op World Tour for Takedawn 0.3.1: two players on separate
clients play real World Tour events together.

Not the target: a separate campaign made only of existing multiplayer modes.

## Agreed rules

Updated 2026-12-25 (replaces the earlier "everyone gets full credit" rule).

- **Win condition**: a race counts when at least one of the two players
  finishes **1st**. For later non-race event types, the equivalent top win
  condition must be defined before those types enter scope.
- **Completion is OR**: if at least one player finishes 1st, the event counts
  for the shared campaign.
- **Shared campaign on the host**: the host holds the campaign state and the
  next unlocked event. The host may invite a guest to an event the guest has
  not unlocked yet.
- **Unlock gate for local career credit**: a player's local career gets the
  completion/first-place credit only if that event was **already unlocked in
  that player's own career before the race started**. If it was locked there,
  the event is not marked done on that player's side, even when the other
  player won.
- **Credit for eligible players**: if both players had the event unlocked,
  both get the first-place credit, regardless of which of them finished 1st.
  A local profile is never downgraded.
- **Locked guest**: can play the event as a guest and the host's campaign
  advances, but the guest's local career is left untouched. Unlocking the
  event later does not retroactively credit an earlier co-op win.
- **No loss on disconnect**: nothing already earned is lost. Campaign state,
  local credits and pending credits are written as soon as they are earned.
  A credit for an eligible player who is disconnected is kept pending and
  applied when that player returns.
- If neither player finishes 1st, the event does not count and can be retried.
- **Burning Lap (Special Event) rule** (2026-12-27): a Burning Lap event is
  played as a **1-lap online race**; the race's **best lap of either player**
  decides the medal against the event's own gold / silver / bronze target
  times (gold if the best lap <= the gold time, silver if <= silver, bronze
  if <= bronze; slower than bronze = no medal and no credit, the event stays
  open for another try). The medal (1..3) is staged into the profile, so the
  event counts as done in the campaign with **any** medal (bronze or
  better). The same unlock gate, OR credit, journal and pending-credit rules
  apply; the pending credit carries the medal the host earned.

Example: host is near the end of the game and invites a friend who has not
unlocked that event. Host finishes 1st -> the host's campaign and local career
count it; the friend can play but keeps no completion on his side. If the
friend had already unlocked it, both would get the first-place credit even if
the host was the one who finished 1st.

## Event-type win rules (2026-12-27)

The World Tour's 66 regular events and 24 Grand Prix rounds split into the
types below (found via the event keys, see `tools/laps.py`). The co-op mod
plays them as online races, so a type is in scope only when its win condition
can be decided from the online race the mod can run:

| type | events | win in the career | co-op status / rule |
|---|---|---|---|
| **Race** | 15 | finish 1st | **in scope**: either player finishes 1st (OR) |
| **Face-Off** | 15 | beat the lone rival (1st) and win their car | **in scope**: it is a race, so the same 1st-place rule; the title's own evaluation grants the medal (and the car unlock) to eligible players |
| Grand Prix | 7 GPs / 24 rounds | highest points over 3-4 races | out of scope: a multi-race points series, not a single online race |
| **Road Rage** | 14 | reach the takedown target before the time / car runs out | **in scope**: 1-lap online race in the lobby's **Road Rage game mode** (Options GAME MODE -> lobby request w5 = 1; the online Road Rage race ends after the lobby's laps); the two players' takedowns (each player's own car `+0x1138`, reported over the co-op side channel and summed) are compared with the event's gold / silver / bronze takedown targets (`tools/wt_rr_targets.tsv`); the medal (1..3) is credited, done with any medal |
| Eliminator | 6 | last car standing (last place out at each lap end) | out of scope: needs the online Eliminator mode and elimination tracking |
| **Special Event / Burning Lap** | 16 | beat the gold time in one lap (or the special event's own goal) | **in scope**: 1-lap online race; the best lap of either player is compared with the event's gold / silver / bronze target times (`tools/wt_targets.tsv`); the medal (1..3) is credited, done with any medal |

So the campaign manifest lists the **60 in-scope events** in progression
order: the 15 Race, the 15 Face-Off, the 16 Burning Lap and the 14 Road Rage
events. The other types stay uncredited until a rule and an online mode for
them exist. Their events still unlock in the career through the title's own
evaluation (medals seeded from co-op wins open the following events), so a
co-op career can walk through them.

Lap count: the event's own lap count measured from the game's offline World
Tour race (`tools/wt_laps_measured.tsv`; see `docs/phase2-findings.md`).
The track's Gamedata default (3 for circuits, 2 for the longest tracks, 1
for point-to-point tracks) is only a fallback; a Burning Lap event is 1 lap
and a Road Rage event is 1 lap in the online Road Rage game mode.

Car class: the event's measured car class (Compact,
Muscle, Coupe, Sport, Super) goes into the online lobby's SERIES LOCK (the
lobby request's w7 bits 8..15), so the title limits the players' cars to
the event's class like the World Tour event does: when the class changes,
the lobby shows "CAR SERIES HAVE CHANGED FOR THIS EVENT. PLEASE SELECT A NEW
CAR." and opens SELECT CAR filtered to that class.

Entry point: the main menu lists **CO-OP WORLD TOUR** right below TAKEDAWN
ONLINE while online play is on (line 4; DRIVER DETAILS moves to 5, QUIT to
6; offline CO-OP is not listed and QUIT is line 5). A on it runs the title's
own online flow (SELECT GAMERTAG) into the online page in its co-op mode:
heading `CO-OP WORLD TOUR`, two lines, `HOST A CO-OP GAME` (CREATE GAME's
flow) and `JOIN WITH CODE` (the code entry); B leaves the page and puts the
cursor back on CO-OP WORLD TOUR; TAKEDAWN ONLINE stays the four-line page.

Campaign status in the lobby: the title's lobby status line is the co-op
line when the mod has an event for the lobby: `CO-OP WORLD TOUR E0 2L 0/60 -
CODE 7K2MX - HOST: SEND CODE` (host alone), `... HOST: PRESS START`, `...
WAITING FOR HOST`, `... PICKING A CAR`, `... PICK A CAR`, `... STARTING`,
`... STARTING IN N S`, `... WAITING FOR RACERS`; Road Rage events show `RR`
(`E14 RR 0/60`); with no next campaign event the badge is `ALL EVENTS DONE`
/ `NO OPEN EVENT` (`CO-OP TOUR ...` when the full prefix would overflow the
63-character line). A vote or an unreachable peer keeps the title's own
status line with the short `COOP ...` suffix.
When several campaign events are open and not done (up to 4), the host gets
the title's own question box as a **campaign card** in the lobby listing
them (d-pad + A to choose, 9 s timeout or B = the next event, row 0); the
chosen event is applied like the automatic pick (track, laps, class) and
announced to the guest.
After a race, back in the lobby, both copies show the same title box as the
**result notice** (`CO-OP WORLD TOUR - RESULT`: event, medal/credit outcome,
best lap / takedowns / place; A/B closes it, 8 s timeout); the host's
campaign step waits for it before the next event or the card.

**Update notice (next release, coop-pre3)**: the Windows build carries its
release number in `src/game/coop_release.h` (`COOP_RELEASE_NUMBER 3`, tag
`coop-pre3`). When the player uses the co-op menu (the CO-OP WORLD TOUR line
or page), one background thread per start asks the public releases list
`https://api.github.com/repos/CowJuice69/TakedawnCoop/releases?per_page=20`
with WinHTTP (HTTPS, 5 s timeouts, 1 MB body limit, generic User-Agent, no
user data, no redirects). `src/game/coop_update_parse.c` takes the highest N
of the non-draft tags that are exactly `coop-pre<digits>` (list order
ignored, draft ignored, malformed JSON rejected, huge N saturated); if
N > built, the bottom description line of the co-op page shows
`Co-op pre-release N is available. Both players need the same version.
github.com/CowJuice69/TakedawnCoop/releases` (only N comes from the
response; the URL is a constant). It never downloads or installs anything,
is silent on any failure, and does not touch the simulation or the online
protocol. `BO3_COOP_UPDATE=0` turns it off; it is also off with
`BO3_COOP=0`, in headless runs and in the lab scripts. Non-Windows and PAL
builds compile a stub. The parser and notice text are unit tested
(`tests/coopupdate`); the live request and the on-screen notice have not
been run yet. Pre-release 2 has no such check, so pre-release 2 users must
update to pre-release 3 by hand once.

In QUICK PLAY games (no code) the co-op campaign step owns the lobby's
track: Takedawn's random track vote is skipped (`bo3_coop_probe_vote_block`)
so it cannot replace the event's track; the quick play countdown starts the
race as usual. Coded CREATE GAME lobbies never had the vote.

## What already works (first prototype, 2026-12-25)

- Two-copy LAN lab (`docs/lab.md`).
- A development probe and an env-driven credit prototype in
  `src/game/coop_probe.c` (wrappers in `recomp/recomp_manual.c`).
- Verified end to end with `bash tools/coop/credit_test.sh`:
  online race -> host 1st, guest 2nd (lab forces the finishes) -> target and
  open state snapshotted at the GO -> each copy scans the racer array
  `0x73A1A8` for a 1st place (guest finds the host's remote car) -> stage
  gold -> profile evaluation -> event 0 -1 -> 3 and open count 1 -> 4 ->
  title autosave writes the saved profile.
- Technical map and exact addresses: `docs/phase2-findings.md`.

## Testing setup

One Windows PC, two isolated Takedawn copies (separate saves, settings and
network ports). Later milestones need real internet testing on a second PC.

## Architecture pieces

1. Campaign manifest: event list, order, rules.
2. Host campaign state and sync.
3. Event -> online bridge (highest-risk piece).
4. Result gate and credit: if either finished 1st (Race / Face-Off) or the
   best lap of either player earns a medal (Burning Lap), advance the host
   campaign; credit each local profile only if that event was unlocked there
   before the race; journal pending credits for eligible disconnected
   players.
5. Overlay and recovery: campaign screen, next event, resume, disconnects.

## Phase 0 status

- Takedawn 0.3.1 installed at
  `C:\Users\User\AppData\Local\Programs\Takedawn`.
- Game data installed at
  `C:\Users\User\AppData\Local\Takedawn\Game\Burnout 3 Takedown`.
- Work root: `C:\Users\User\Documents\Opencode\Jogos\TakedawnCoop`.
- Source: `takedawn` at tag `v0.3.1`, branch `coop`; toolkit `xboxrecomp` at
  tag `takedawn-0.3.1`.
- Game data linked into the checkout as `Burnout 3 Takedown` (junction).
- Installed through pip: `capstone`, `cmake`, `ninja`.
- Windows build deps ready in `C:\Users\User\.cache\bo3-windeps`
  (`llvm-mingw`, `SDL2`, `vulkan`, `glslang`).
- C regeneration done: 24,002 functions, 25 generated source files.
- Build done: `takedawn/bin/burnout3.exe` + `SDL2.dll`.
- Smoke run headless (isolated save dir) booted to the attract film at about
  60 flips/s with Vulkan and no errors.
- Two-copy LAN lab verified: headless host on LAN (`HostA`, game 1) and
  guest (`GuestB`) linked and shared the lobby. See `docs/lab.md`.
- Next (Phase 1/2): finish the design decisions still open, then map the
  World Tour event launch/results flow and the online Single Race flow, and
  build the first feasibility spike.
