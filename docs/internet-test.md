# Real two-PC internet test

Everything validated so far ran on **one Windows PC in the LAN lab**
(`RECOMP_ONLINE=lan`, Takedawn's built-in local lobby, two copies on
localhost). This guide is the checklist for the first test on **two separate
PCs over the internet**, which is still unverified.

It covers both the ordinary online path of Takedawn 0.3.1 (internet lobby,
NAT/relay) and the co-op campaign mod (campaign manifest, event sync, credit,
Road Rage). The online transport itself is Takedawn's (see
`takedawn/docs/online.md`); the mod only adds the campaign/credit layer.

## What each PC needs

1. **The same build**: `takedawn/bin/burnout3.exe` + `SDL2.dll` from the
   co-op branch (`Coop` branch of the fork; commit `31c282b` or later for
   Road Rage) and the same NTSC-U game data (Takedawn's `Burnout 3 Takedown`
   data folder). A copy of the checkout's `bin/` plus the data folder and
   `coop_campaign.txt` is enough; the second PC does not need the source.
2. **`coop_campaign.txt` from the `takedawn/` checkout** (60 events, Road
   Rage included) beside the exe or in the working directory the game is
   started from, or point `BO3_COOP_CAMPAIGN` at it. Without it no race is
   credited. **Both PCs must use the same manifest**; at the
   GO the guest takes the host's event announcement, but manual runs match
   by track/laps.
3. **No lab switches** for a real test: leave `BO3_COOP_*` unset (the mod is
   on by default: credit `auto`, host campaign step on). `BO3_COOP_PROBE=1`
   and `BO3_COOP_VERBOSE=1` can be set on both copies if you want the full
   logs for a bug report (the log goes to stderr; the normal logs are
   already in the console/log file).
4. **Online play setting**: Settings > System > Online play = **Internet**
   (the default) and Server = the community server
   (`vps4954.rackhostvps.com:21810`, the default) or your own lobby server
   on both copies. Both must use the same server.
5. **Network**: the host should have **UDP 31000 and 36000** reachable
   (UPnP is tried for 10 minutes at a time; `TAKEDAWN_UPNP=0` disables it) or
   forward them on the router. Without them Takedawn 0.3.1 falls back to the
   lobby server's relay (UDP 21811) when the server runs it; a pair that
   cannot connect within 15 s is dropped by the title with its connection
   box. Outgoing TCP 21810 to the lobby server is all the guest strictly
   needs.
6. **Profiles**: any profile on each PC (a fresh profile can only see event 0
   open on the host; the campaign step picks the first open, not-done
   manifest event for the host's own profile, and the guest credits only if
   the event is open in the guest's profile at the GO - see "What is
   credited" below). For a first test the simplest is to have both profiles
   at a similar point (e.g. both fresh, so the first event is event 0).
   Do not copy the other player's profile; each player's campaign state is
   local.

## Test procedure

1. **Connect**: both start the game, choose `CO-OP WORLD TOUR` in the main
   menu (below `TAKEDAWN ONLINE`), enter their online names. The main menu/online page should show the server's player
   count and games waiting (if not, the server address or internet
   connection is the problem, not the mod).
2. **Host**: `HOST A CO-OP GAME`. Note the five-letter code in the lobby's
   top line. The line shows the campaign's event and the state
   (`CO-OP WORLD TOUR E0 2L 0/60 - CODE XXXXX - HOST: SEND CODE`, later
   `HOST: PRESS START`), and the host either applies the next event
   directly or opens the **campaign card** (question box listing up to 4
   open events; d-pad moves, A picks, B dismisses to row 0, 9 s timeout
   picks row 0).
3. **Guest**: `JOIN WITH CODE`, type the code, A. Pick a car. If the event's
   `SERIES LOCK` (the event's car class, e.g. event 14 = Muscle) differs
   from the car picked, the title shows **CAR SERIES HAVE CHANGED FOR THIS
   EVENT. PLEASE SELECT A NEW CAR.** and the car list is filtered to the
   event's class - pick a car of that class. The guest's lobby line should
   show the same event (`CO-OP WORLD TOUR E<event> ...`), or
   `E<event> LOCKED FOR YOU` when it is not open in the guest's profile (no
   credit for the guest). `CO-OP OFF: ...` on both sides means that the mod
   versions or manifests differ, or that a player has no matching mod: the
   game can be played, but nobody gets co-op credit.
4. **Race**: host presses Start. Both copies run the race; at the GO both
   logs show `race arm ... campaign event <N> '...' matched track ... laps
   ... (open=... old medal=...)` (host: campaign event; guest:
   host-announced campaign event).
5. **Results and credit**: when the race ends, both copies should show
   `[COOP] credit: ...` lines, the medal should change in both profiles
   (`eval done ... medals changed: N:-1>M`), the journal should have
   `CREDIT event=N ...`, and both should autosave
   (`[STAY] the save is written: the autosave page's Continue` or the title's
   own save flow). The title waits for the other player on the results
   screen; both press Continue to return to the lobby, where the host's game
   is made again under the same name and the guest rejoins by itself.

## What is credited (co-op rules)

- **Race / Face-Off** (15 + 15 events): either player finishes 1st (OR rule)
  -> gold 3 for both eligible players; event is done at gold.
- **Burning Lap / Special Event** (16): 1-lap race; the best lap of either
  player against the event's gold / silver / bronze target times (the
  racer table's smallest valid best lap) -> medal 1..3; done with any medal.
- **Road Rage** (14): 1-lap race in the lobby's **Road Rage game mode**
  (`GAME MODE: Road Rage`, lobby request w5 = 1); the two players' own
  takedown counts (`car + 0x1138`, exchanged over the side channel) are
  summed and compared with the event's gold / silver / bronze takedown
  targets -> medal 1..3; done with any medal.
- The unlock gate: a player only credits an event that was **open in their
  own profile at the GO** (`open=1`). A player whose profile does not have
  the event open still sees it in the race (host announced it on the side
  channel) but gets `credit: event N was NOT unlocked ... REFUSED` and no
  profile change; the host (or the other player) still credits.
- A credit earned but not yet autosaved is journaled (`coop_journal.txt`)
  and recovered at the next start of the same profile. A guest that leaves before its own finish
  gets the pending credit from the host's lobby mask when it returns to the
  host's lobby (journal `ARM open=1` + host `CREDIT` record).

## Road Rage checklist (new in this increment)

- [ ] Lobby: GAME MODE row shows Road Rage; the host's campaign line shows
      `laps 1 ... mode=1` and `series=` matching the event class (e.g. event
      3 COMP, 14/20 MSCL, 25/26/31 CUPE, 39/45/47/48 SPRT, 55/60/66/68 SUPR).
- [ ] The race ends after **1 lap** (~100-140 game s), not after 3 laps and
      not by a 180 s timer; both copies show `FINISH ... laps=1`.
- [ ] During the race each copy's own takedown counter increments (HUD); the
      other player's count is NOT in the networked car stats - the mod
      exchanges it over the side channel. Check the logs for
      `Road Rage side report from <id>: event <E> takedowns <n> phase 2/3`.
- [ ] At the finish, the first finisher's log shows
      `finish ... Road Rage event <E>: waiting for the other player(s) to
      finish ...` until the other copy finishes, then
      `Road Rage: event <E> takedowns <sum> (own <a> + reported <b>) targets
      <g>/<s>/<b> -> medal <M>` on both (the sum and medal must match; in a
      2-player race both reach the same medal).
- [ ] **Natural takedowns**: with real players/driving (no
      `BO3_COOP_LAB_RRTAKEDOWNS`), do takedowns actually accumulate in the
      2-player online Road Rage mode? The lab only injected the count; the
      autopilot scored 0 in ~100 s. If both players stay at 0 with 2 cars,
      the co-op rule needs a decision (more players? traffic? the offline
      3-rival battle cannot be reproduced online with 2 players).
- [ ] Medal thresholds: e.g. event 14 targets 9/5/2: sum >= 9 gold 3, >= 5
      silver 2, >= 2 bronze 1, < 2 `no medal, no credit`; journal
      `CREDIT event=14 a=-1 b=<medal>` only with a medal.
- [ ] Series prompt: when the host's campaign event changes the class, the
      host sees CAR SERIES CHANGED and both players pick a car of the class
      before starting.
- [ ] UI: campaign card row for a Road Rage event ends in ` RR` (e.g.
      `E14 DOWNTOWN NORTHBOUND RR`), lobby line shows `E14 RR <done>/60`.
- [ ] If the host quits mid-race/disconnects, the guest gets the title's
      host-left flow; no credit is expected for a race that never finished.
      If a player drops out and the other one finishes, the finisher's log
      shows `race left after <n> flips: own <a> + reported <b>` and the medal
      of those counts.
      If the guest disconnects after its own finish/credit, its journal
      recovers the credit at the next start (and the host's lobby mask
      re-grants it on return).

## What to collect if something fails

- Full logs with `BO3_COOP_PROBE=1` on both copies (the `[COOP]` lines;
  useful ones: `campaign manifest`, `campaign flip=...`, `lobby-req ...`,
  `race arm ...`, `FINISH:`, `Road Rage: ...`, `credit: ...`,
  `eval done ...`, `credit sync: ...`, `pending credit ...`).
- `coop_journal.txt` from both PCs: in the save folder
  (`%APPDATA%\Takedawn`), unless `RECOMP_SAVE_DIR` or `BO3_COOP_JOURNAL` says
  otherwise. Older builds kept it in the folder the game runs in; that one is
  copied once and left there.
- The five-letter game code, the online names, and the server used (for the
  server log).
- Whether a direct link or the relay carried the race (Takedawn's own
  connection box / server log reports this); the title's 15 s link timer
  box names the ports to check.

## Notes

- NTSC-U only (the probe addresses are NTSC-U; PAL is not wired yet).
- Do not leave public test games on the community server; use a game code
  (Game code row) so only your friend's copy can find the game, or run your
  own `takedawn-lobby`.
- Lab tests and their commands are in `README.md` / `docs/phase2-findings.md`
  (`tools/coop/rr_test.sh`, `bl_test.sh`, `campaign_card_test.sh`, ...);
  this document is for the real two-machine test only.
