# AGENTS.md — Takedawn Co-op World Tour

Guidance for AI coding agents working in this workspace repository.

## What this repository is

This top-level repo is the **notes / research / tooling** repo for **Takedawn Co-op World Tour**, an online co-op World Tour mod of Takedawn 0.3.1 (a static recompilation of the original Xbox *Burnout 3: Takedown*). Remote: `https://github.com/CowJuice69/TakedawnCoop.git` (remote name `mine`), branch `main`.

Two real source checkouts live as **nested, separate git repositories** (ignored by this repo's `.gitignore`):

| Path | What it is | Remote / branch |
| --- | --- | --- |
| `takedawn/` | Fork of `xenophobentx/takedawn` v0.3.1 with the **co-op mod C code** (`src/game/`, `tools/coop/`, `tools/headless/`). This is where gameplay/mod code changes belong. | `mine` → `https://github.com/CowJuice69/takedawn.git`, branch `coop` |
| `xboxrecomp/` | Toolkit checkout at tag `takedawn-0.3.1` (recompiler, runtime, D3D8/audio/etc.). Treat as upstream reference; do not modify unless a change is genuinely needed for the recompiler/runtime. | `origin` → `https://github.com/xenophobentx/xboxrecomp.git` |

Also present but **not part of git**: `build/` (reference saves such as `build/coop/saves-fresh-ref`), `runs/` (lab test output/logs), `dist/` (`win/` build + `TakedawnCoop-<...>-win64.zip` + `INSTALL.txt`, currently untracked), and `takedawn/`'s own build outputs/logs (`bin/burnout3.exe`, `build-mingw/`, `*.log`).

Start by reading `README.md` ("What works now", "Quick test", "Not yet done") and `docs/design.md` (goal, agreed rules, event-type win rules, architecture pieces). Deep technical reference: `docs/phase2-findings.md` (addresses, flows, what is verified), `docs/lab.md` (LAN lab setup), `docs/internet-test.md` (checklist for the first real two-PC internet session).

## Rules of the project

- The mod credits World Tour events from an online race/face-off/etc. under strict rules in `docs/design.md`: manifest matching by track pair + laps, "event open at GO" snapshot, OR rule (any racer placing 1st credits on each local copy), medal staging and evaluation via the title's own functions, autosave/journal recovery. **Read `docs/design.md` before changing campaign/credit logic** and keep the lab flags (`BO3_COOP_*`) gated to lab-only paths.
- **Never commit game data or derived game material**: no disc images, extracted files, generated recompiled C, built game executables, shader caches, memory dumps, or logs/saves from runs. Game data comes only from the user's own legally obtained disc (`Burnout 3 Takedown` in `takedawn/` is a junction to the installed data). Do not put private data (home paths, host names, user names, real IPs) in docs/scripts/commits — use the existing test LAN addresses (`10.77.0.x`) and relative paths.
- Documents and README are in English and record **what was verified, on which build/date, and what is not yet verified**. Keep that honesty when you update status; "Not yet done" in README lists real gaps (real two-PC internet test, real online campaign layer, host-chosen next event sync, etc.).
- Co-op work spans two repos conceptually: game-specific addresses/patches/scenes belong in `takedawn/` (`src/game/`, `config/`, `tools/coop/`, `tools/headless/`), toolkit stuff belongs in `xboxrecomp/`. A change in `takedawn/` that needs a toolkit change must name it in the commit message (see `takedawn/CONTRIBUTING.md`).

## Testing the co-op lab

Tests are launched from **Git Bash (MSYS) on Windows** in `takedawn/` (paths use `/c/...` style there). They drive two headless copies of `takedawn/bin/burnout3.exe` (host + guest) through the `tools/headless/*` scene drivers, with `RECOMP_ONLINE=lan` and a scratch profile.

- Prerequisites: the Windows dev build exists at `takedawn/bin/burnout3.exe` (+ `SDL2.dll`); rebuild with `bash tools/win/build-mingw.sh` (deps fetched once with `tools/win/fetch-deps.sh`, toolkit found at `../xboxrecomp`, output copied to `bin/`). The game data junction and reference save (`takedawn/build/coop/saves-fresh-ref`) must exist.
- **`RECOMP_ONLINE=lan` must be set explicitly** in every lab run; otherwise the copy defaults to internet mode and may talk to the community server.
- One-command credit test: `cd takedawn && bash tools/coop/credit_test.sh` (~5–10 min). It prints PASS with `[COOP]` credit lines and writes logs/saves to `../runs/coop/credit-<timestamp>/` (host/log.txt, guest/log.txt, script logs). Close any running Takedawn/`burnout3.exe` first and wait ~15 s between runs (otherwise a join can stall at `FAIL: no '[NET] lobby line' ...`; just retry).
- Other lab scripts in `takedawn/tools/coop/` (all follow the same pattern; run from `takedawn/`): `default_test.sh`, `campaign_test.sh`, `campaign_ui_test.sh`, `notice_test.sh`, `ticker_test.sh`, `journal_test.sh`, `pending_test.sh`, `event_pick_test.sh`, `event_sync_test.sh`, `late_winner_test.sh`, `menu_coop_test.sh`, `rr_test.sh`, `regression_test.sh`, etc. The campaign manifest under test defaults to a lab manifest in `tools/coop/`; the real 60-event manifest is `takedawn/coop_campaign.txt`.
- Useful env flags (lab-only): `BO3_COOP_CAMPAIGN` (manifest path), `BO3_COOP_JOURNAL` (journal file), `BO3_COOP_CREDIT` (`auto`/…), `BO3_COOP_FORCE_FINISH` / `BO3_COOP_FORCE_PLACE` (forced finishes), `BO3_COOP_HOST_NEXT`, `BO3_COOP_PROBE=1`, `BO3_COOP_LAB_TRACK` (unlocks a campaign track in the lobby), `RECOMP_DEBUG=autopilot=1`, `SCENE_TIMEOUT`, `STOP_AT_END=1`. Grep the existing scripts for usage rather than inventing new variables.
- Upstream Takedawn tests live in `takedawn/` (see `takedawn/docs/testing.md`): unit tests, the built-in AI driver, headless scenes; the installer tests (`python3 -m unittest discover -s tools/install/tests`) and `python3 -m tools.region.check` are required when touching those areas. `takedawn/CONTRIBUTING.md` is the authority for contribution rules.

## Top-level tools and docs

- `tools/laps.py` — manifest/measurement tooling (`--check` validates `takedawn/coop_campaign.txt` against `wt_laps_measured.tsv`); `tools/manifest_gen.py`, `tools/trackmap.py`, `tools/eventmap.py`, `tools/wt_targets.py`, `tools/wt_rr_targets.py`, `tools/xbe.py`, `tools/genfunc.py`, `tools/wt_*_nav.txt`, `tools/*.tsv`. Python 3, stdlib + local project conventions; `__pycache__` ignored.
- `takedawn/coop_campaign.txt` — the 60-event in-scope manifest (Race, Face-Off, Burning Lap, Road Rage), one event per line; keep it in sync with `tools/wt_laps_measured.tsv` and the Road Rage targets table.
- When a change is verified, update `README.md` ("What works now" / "Not yet done") and `docs/design.md` status, plus the relevant tool manifest if events/addresses changed. Commit messages are English and descriptive (history uses `docs:`, `main:` prefixes and records verification details).

## Agent caution

- Game processes: the lab scripts start and stop `burnout3.exe`/`burnout3` copies themselves (host `stop` files, `STOP_AT_END=1`, script timeouts). Do not leave stray game processes running or start extra copies while a lab run is active.
- There is no CI for the co-op mod; verification means running the relevant headless scripts and, for anything player-visible, the Studio-free game scenes documented in `takedawn/docs/running.md`. Report honestly which scripts you ran and whether they passed.
