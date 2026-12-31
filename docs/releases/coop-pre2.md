# Takedawn Co-op World Tour: pre-release 2

Online co-op mod for the Burnout 3: Takedown World Tour, on top of Takedawn 0.3.1.

> **This build compiles and passes its unit tests, but it has not been played in the game yet.** Back up `%APPDATA%\Takedawn` before you use it. Pre-release 1 stays available.

**Both players must use pre-release 2.**

## What changed since pre-release 1

- **Version check.** Host and guests compare the mod's version and the campaign file in the lobby. If they differ, the co-op campaign turns off and no race is credited. The online race itself still works.
- **Credits belong to one save.** Medals waiting in `coop_journal.txt` are applied only to the save that earned them, not to whichever profile is loaded. The journal now lives in the save folder.
- **Race ids.** A player who leaves early is credited only with the result of that race.
- **The right event.** Host and guest follow the race that is really set in the lobby, including after the host changes the options.
- **Road Rage.** If the other player drops out, the race is settled with the last known takedowns instead of being lost.
- **No campaign file, no credit.** Before, a missing `coop_campaign.txt` could credit the wrong event.
- The lobby says when an event is locked for you, and CO-OP WORLD TOUR is listed only when the mod can run.

## Upgrade

- Extract the whole zip into a new folder and start `JOGAR.bat`. Full instructions are in `INSTALL.txt`.
- Pending credits written by pre-release 1 stay in the file but are not applied. Medals already saved in your profile are not affected.

## Requirements

- Takedawn 0.3.1 installed with your own Burnout 3: Takedown disc, North America (NTSC-U). PAL does not work.
- Windows x64. The zip contains no game data. The program is not signed, so Windows may show a warning.

## Not confirmed yet

- Every change above in a real race.
- A full session between two PCs over the internet.
- Road Rage with takedowns made by two real players.

SHA-256 of `TakedawnCoop-pre2-win64.zip`: `6FF9233AA1CAC3FE7C86758B61D221B58DD3DE4367719CFCFCD77371940D169F`
