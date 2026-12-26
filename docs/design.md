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

Example: host is near the end of the game and invites a friend who has not
unlocked that event. Host finishes 1st -> the host's campaign and local career
count it; the friend can play but keeps no completion on his side. If the
friend had already unlocked it, both would get the first-place credit even if
the host was the one who finished 1st.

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
4. Result gate and credit: if either finished 1st, advance the host campaign;
   credit each local profile only if that event was unlocked there before the
   race; journal pending credits for eligible disconnected players.
5. Overlay and recovery: campaign screen, next event, resume, disconnects.

## Phase 0 status

- Takedawn 0.3.1 installed at
  `C:\Users\User\AppData\Local\Programs\Takedawn`.
- Game data installed at
  `C:\Users\User\AppData\Local\Takedawn\Game\Burnout 3 Takedown`.
- Work root: `C:\Users\User\Documents\Opencode\TakedawnCoop`.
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
