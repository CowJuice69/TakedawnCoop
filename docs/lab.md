# Two-copy LAN lab (Phase 0)

Verified 2026-12-25 on one Windows PC with the dev build
`takedawn/bin/burnout3.exe` (Takedawn 0.3.1 source, NTSC-U disc data).

## What is already set up

- Build: `C:\Users\User\Documents\Opencode\Jogos\TakedawnCoop\takedawn\bin\burnout3.exe`
  and `SDL2.dll`, from `tools/win/build-mingw.sh`.
- Game data: the checkout's `Burnout 3 Takedown` is a junction to the
  installed data at `%LOCALAPPDATA%\Takedawn\Game\Burnout 3 Takedown`.
- Reference saves for the upstream test drivers:
  `takedawn/build/td3/saves-ref`, made from the user's `UDATA` and `TDATA`
  only (partitions are rebuilt by the game).
- Upstream headless test scripts work from Git Bash on Windows with
  `BIN=./bin/burnout3.exe`.

## Important environment detail

Set `RECOMP_ONLINE=lan` explicitly. `main.c` calls
`env_default("RECOMP_ONLINE", "internet")` before the toolkit reads
`TAKEDAWN_ONLINE`, so setting only `TAKEDAWN_ONLINE=lan` leaves the copy in
Internet mode on the community server. With `RECOMP_ONLINE=lan` the lobby is
local and no traffic leaves the PC.

## Host (CREATE GAME with a code)

Run from Git Bash in the `takedawn` checkout:

```bash
export RECOMP_ONLINE=lan
HOST_CREATE=1 HOST_CODED=1 HOST_TAG=HostA HOST_ID=10.77.0.1 \
SCENE_TIMEOUT=240 BIN=./bin/burnout3.exe \
  bash tools/headless/td3_host.sh /c/Users/User/Documents/Opencode/Jogos/TakedawnCoop/runs/td3/host2
```

The driver reaches the online page, chooses CREATE GAME, creates the game,
selects a car and sits in the lobby. It writes `hostready` in the run folder.
It stays there until a `stop` file exists in that folder.

It uses LAN, port offset 30860 and title address 10.77.0.1.

## Guest (QUICK PLAY, finds the host)

```bash
export RECOMP_ONLINE=lan
SCENE_TIMEOUT=240 BURST_N=1 BIN=./bin/burnout3.exe \
  bash tools/headless/td3_quick.sh /c/Users/User/Documents/Opencode/Jogos/TakedawnCoop/runs/td3/guest2 found
```

It uses LAN, port offset 30850 and title address 10.77.0.2. In mode `found`
it leaves the game running after entering the lobby.

## Last verified result

- Host: `game 1`, `HostA` in its lobby.
- Guest: `[NET] game joined: game 1 ... 2 player(s)`, `[NET] peer 0 linked`,
  `[STAY] in the lobby of 'HostA' as the guest`, `PASS: td3_quick found`.
- Host saw `GuestB joined game 1` and `game 1: 2 player(s), ready values
  HostA:1 GuestB:3`.

Logs: `runs/td3/<run>/log.txt`, `scene.txt`, `env.txt`.

## Stopping

Create `runs/td3/host2/stop` to end the host driver, and stop the guest's
`burnout3.exe` (or use `STOP_AT_END=1` on a guest run that should leave after
its checks). To avoid leaving a public game on the community server, always
make sure `RECOMP_ONLINE=lan` is set.

## One-command credit test (Phase 2 prototype)

From Git Bash in the `takedawn` checkout:

```bash
bash tools/coop/credit_test.sh
```

The lab scripts in `takedawn/tools/coop/` export `BO3_COOP_UPDATE=0`
(and `tools/headless/scene_lib.sh` does too), so lab runs never check
GitHub for a newer co-op release (the update notice is described in
`docs/design.md` and the README).

It starts host and guest from `build/coop/saves-fresh-ref` (a fresh profile
with event 0 open and no medal), uses the `takedawn/coop_campaign.txt`
manifest (60 events; event 0 is the Silver Lake track pair and 2 laps) and
plays an online race with the lab-only
forced finishes: host 1st, guest 2nd. The guest must still credit event 0
through the racer-array "any racer 1st" rule. It waits for both copies to
evaluate the profile and reach the autosave page, then prints PASS/FAIL, the
finish/winner lines and the `[COOP]` credit lines, leaving logs under
`runs/coop/credit-<timestamp>/`. It takes about 6 minutes on this PC. See
`docs/phase2-findings.md` for what it proves and what is still missing.
