# Takedawn Co-op World Tour: pre-release 3

Online co-op mod for the Burnout 3: Takedown World Tour, on top of Takedawn 0.3.1.

> **Draft: this build has not been released or played in the game yet.** It
> compiles and its unit tests pass. Back up `%APPDATA%\Takedawn` before you
> use it. Pre-release 2 stays available.

**Both players must use pre-release 3.**

## Upgrade: pre-release 2 users must update by hand once

Pre-release 2 has no update check, so it cannot tell you about newer
releases. If you have pre-release 2, extract the pre-release 3 zip into a new
folder and start `JOGAR.bat` as before (full instructions are in
`INSTALL.txt`). This manual step is needed only once: from pre-release 3 on,
newer pre-releases are announced in the game.

## What changed since pre-release 2

- **New version notice.** The game checks the public releases list once per
  start, in the background, when you use the co-op menu (CO-OP WORLD TOUR).
  If a newer pre-release exists, the bottom line of the CO-OP WORLD TOUR page
  says: "Co-op pre-release N is available. Both players need the same
  version." followed by `github.com/CowJuice69/TakedawnCoop/releases`.
  - It only shows a notice: it never downloads or installs anything, and it
    shows nothing when offline or on any error.
  - It does not run during the race or change gameplay, saves, the campaign
    or the online handshake.
  - It can be turned off with the environment variable `BO3_COOP_UPDATE=0`
    (it is also off with `BO3_COOP=0`).
- The campaign rules, race handling and version check of pre-release 2 are
  otherwise unchanged.

## Requirements

- Takedawn 0.3.1 installed with your own Burnout 3: Takedown disc, North America (NTSC-U). PAL does not work.
- Windows x64. The zip contains no game data. The program is not signed, so Windows may show a warning.

## Not confirmed yet

- The update notice has been unit tested and compiled, but has not been seen
  in the running game or against the live GitHub Releases API.
- No pre-release 3 zip has been built or published yet.

SHA-256 of `TakedawnCoop-pre3-win64.zip`: to be filled in when the zip for pre-release 3 is built.
