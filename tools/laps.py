#!/usr/bin/env python3
"""World Tour Race events and their lap counts (track Gamedata.bgd).

Event kinds
-----------
PrgData.bin (via tools/eventmap.py) lists the 66 regular World Tour events
(32-byte records: track key pair, event key pair, order, type field f14, flag
f18).  The type field f14 alone does not separate World Tour Races from
Face-Offs: both have f14 == 0 and split by the high 16 bits of the event
key's second dword (the name hash):

  f14 == 0, key B >> 16 == 0x135D -> Race        (15 regular events)
  f14 == 0, key B >> 16 == 0x13CD -> Face-Off    (15 regular events)
  f14 == 1                        -> Eliminator  (6)
  f14 == 3                        -> Road Rage   (14)
  f14 == 4                        -> Special Event / Burning Lap (16)

The 15 0x135D events are exactly the 15 Race events of the Burnout 3 World
Tour (Compact Silver Lake / Downtown, Muscle Downtown / Lakeside Getaway /
Kings of the Road, Coupe Winter City / Alpine Expressway / Alpine, Sport
Continental Run x2 / Coastal Dream, Super Golden City / Island Paradise /
Tropical Drive x2), and their track directions/orders match the unlock
table.  The 15 0x13CD events are the Face-Offs (1-on-1 races for a car),
which follow the same 1st-place win rule (docs/design.md).  Grand Prix
events are the 7 GP markers (GP round tables).

The campaign manifest (coop_campaign.txt) lists the 30 in-scope events:
the 15 Race and the 15 Face-Off events, in progression order.

Lap counts
----------
Each track's Gamedata.bgd (Tracks/<region>/<code>/Gamedata.bgd) holds a
track record at 0x3390: the track key pair (two little-endian dwords), five
zero dwords, then 15, 20, 6 and the track's default lap count (dword at pair
offset +0x28):

  US/C* EU/C1,C3,C4 AS/C* (circuits)   -> 3 laps
  US/M1 EU/C2 (Alpine) EU/M1,M2 AS/M1  -> 2 laps  (the longest tracks)
  US,P1,P2 EU,P1,P2 (point-to-point)   -> 1 lap

Confirmed in the offline Single Event race on Continental Run Eastbound
(EU/P2_V1, point-to-point): the race HUD shows LAP 1/1
(runs/coop/singlelaps-scene, tools/coop/single_laps_scene.sh).  The online
lobby lets the host set any lap count; the campaign manifest uses these
track defaults.  (A World Tour Race event's own lap count could in principle
differ by car class; not confirmed, the Crash Nav crashes offline in this
build before a World Tour race can be started.)

Usage:
  py -3 tools/laps.py                     # track table + Race events
  py -3 tools/laps.py --check <manifest>  # check a campaign manifest
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eventmap  # noqa: E402
import trackmap  # noqa: E402
import xbe  # noqa: E402

TRACKS = os.path.join(os.path.dirname(HERE), "takedawn", "Burnout 3 Takedown", "Tracks")
EVENT_KEYS = 0x39DF38
RECORD = 0x3390
LAPS_OFF = 0x28
RACE_KEY16 = 0x135D
FACEOFF_KEY16 = 0x13CD


def read_laps():
    """tlist index -> (folder, laps)"""
    pm = trackmap.pair_to_folder()
    out = {}
    for idx, (ta, tb) in enumerate(trackmap.tlist_pairs()):
        folder = pm.get((ta, tb))
        if not folder:
            continue
        path = os.path.join(TRACKS, folder, "Gamedata.bgd")
        with open(path, "rb") as f:
            d = f.read()
        pat = struct.pack("<2I", ta, tb)
        off = d.find(pat, RECORD - 0x20, RECORD + 0x40)
        if off < 0:
            off = d.find(pat)
        if off < 0:
            raise SystemExit(f"{folder}: track pair not found in Gamedata.bgd")
        laps = struct.unpack_from("<I", d, off + LAPS_OFF)[0]
        out[idx] = (folder, laps)
    return out


def event_kind(r):
    if r["kind"] == "gp":
        return "Grand Prix"
    if r["f14"] == 0:
        a, b = xbe.dump(EVENT_KEYS + 8 * r["idx"], 2)
        hi = b >> 16
        if hi == RACE_KEY16:
            return "Race"
        if hi == FACEOFF_KEY16:
            return "Face-Off"
        return f"f0/{hi:04X}"
    return {1: "Eliminator", 3: "Road Rage", 4: "Special/Burning Lap"}.get(r["f14"], f"f{r['f14']}")


CAMPAIGN_KINDS = ("Race", "Face-Off")


def campaign_events():
    """[(order, event index, kind, tlist index, folder, laps)] in progression order"""
    laps = read_laps()
    pm = trackmap.pair_to_folder()
    p2i = {p: i for i, p in enumerate(trackmap.tlist_pairs())}
    rows = [r for r in eventmap.build_map() if event_kind(r) in CAMPAIGN_KINDS]
    rows.sort(key=lambda r: r["order"])
    out = []
    for r in rows:
        pair = (r["ta"], r["tb"])
        folder = pm.get(pair, "?")
        ti = p2i.get(pair, -1)
        tlap = laps.get(ti, ("?", 0))[1]
        out.append((r["order"], r["idx"], event_kind(r), ti, folder, tlap))
    return out


def check(manifest):
    want = {idx: (kind, tlap) for (_order, idx, kind, _ti, _folder, tlap) in campaign_events()}
    kinds = {r["idx"]: event_kind(r) for r in eventmap.build_map()}
    bad = 0
    n = 0
    seen = set()
    with open(manifest, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split()
            idx, laps = int(parts[0]), int(parts[3])
            n += 1
            if idx in seen:
                print(f"event {idx}: duplicate manifest line")
                bad += 1
            seen.add(idx)
            if idx not in want:
                print(f"event {idx}: not an in-scope World Tour event ({kinds.get(idx, '?')})")
                bad += 1
            elif want[idx][1] != laps:
                print(f"event {idx}: manifest has {laps} lap(s), {want[idx][1]} from the track Gamedata")
                bad += 1
    for idx in sorted(set(want) - seen):
        print(f"event {idx}: {want[idx][0]} event missing from the manifest")
        bad += 1
    print(f"{manifest}: {n} event line(s), {bad} mismatch(es), {len(want)} in-scope events (Race + Face-Off)")
    return 1 if bad else 0


def main(argv):
    if len(argv) >= 2 and argv[0] == "--check":
        return check(argv[1])
    laps = read_laps()
    print("tlist  folder      laps")
    for idx in sorted(laps):
        folder, n = laps[idx]
        print(f"{idx:5d}  {folder:<10}  {n}")
    print()
    print("order  event  kind       tlist  folder      laps")
    for order, idx, kind, ti, folder, n in campaign_events():
        print(f"{order:5d}  {idx:5d}  {kind:<9}  {ti:5d}  {folder:<10}  {n}")
    print()
    counts = {}
    for r in eventmap.build_map():
        k = event_kind(r)
        counts[k] = counts.get(k, 0) + 1
    print("kinds:", ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
