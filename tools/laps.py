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
  f14 == 4                        -> Burning Lap (16; Special Event)

The 15 0x135D events are exactly the 15 Race events of the Burnout 3 World
Tour (Compact Silver Lake / Downtown, Muscle Downtown / Lakeside Getaway /
Kings of the Road, Coupe Winter City / Alpine Expressway / Alpine, Sport
Continental Run x2 / Coastal Dream, Super Golden City / Island Paradise /
Tropical Drive x2), and their track directions/orders match the unlock
table.  The 15 0x13CD events are the Face-Offs (1-on-1 races for a car),
which follow the same 1st-place win rule (docs/design.md).  Grand Prix
events are the 7 GP markers (GP round tables).

The 16 f14 == 4 events are the Burning Lap / Special Event time trials: one
lap, medal by lap time.  Their gold / silver / bronze target times are in
tools/wt_targets.tsv (tools/wt_targets.py, read from the tracks'
Gamedata.bgd event records) and in the coop probe's s_event_bl_target table
(checked against the tsv by --check).  In co-op a Burning Lap event is a
1-lap race credited with the medal of the best lap of either player.

The 14 f14 == 3 events are the Road Rage events: a 180 s battle against 3
rivals (offline) with gold / silver / bronze takedown targets in
tools/wt_rr_targets.tsv (the tracks' Gamedata.bgd records, same layout as
Burning Lap but descending takedown counts; the probe's s_event_rr_target
table is checked against the tsv by --check). In co-op a Road Rage event
is a 1-lap race in the lobby's Road Rage game mode (lobby request w5 = 1),
credited with the medal of the two players' summed takedowns (each player's
own car + 0x1138, exchanged over the co-op side channel) against the
event's targets, and is done with any medal (docs/phase2-findings.md
"Road Rage research"). Their car classes (the SERIES LOCK) were measured
at the offline car select (tools/coop/wt_rr_class.sh,
tools/wt_rr_nav.txt; tools/wt_laps_measured.tsv).

The campaign manifest (coop_campaign.txt) lists the 60 in-scope events:
the 15 Race, the 15 Face-Off, the 16 Burning Lap and the 14 Road Rage
events, in progression order.

Lap counts
----------
Two sources, in order of preference:

1. tools/wt_laps_measured.tsv: the World Tour events' own lap counts, read
   from the race module's lap count at the GO (car + 0x1394, logged by the
   coop build's lab switch BO3_COOP_LAPLOG=1 as "LAPLOG ... phase=2 total=N
   track=... place=...") in the offline World Tour race the Crash Nav starts.
   Cross-checked against the race HUD frame where dumped: event 0 and event 4
   both show LAP 1/2, matching the LAPLOG total, and the track pair logged at
   the GO matches the event's pair from PrgData. The campaign manifest uses
   these values for the events listed there.

2. The track's default from Gamedata.bgd (Tracks/<region>/<code>/Gamedata.bgd)
   for the events not measured yet: the track record at 0x3390 holds the
   track key pair (two little-endian dwords), five zero dwords, then 15, 20,
   6 and the track's default lap count (dword at pair offset +0x28):

     US/C* EU/C1,C3,C4 AS/C* (circuits)   -> 3 laps
     US/M1 EU/C2 (Alpine) EU/M1,M2 AS/M1  -> 2 laps  (the longest tracks)
     US,P1,P2 EU,P1,P2 (point-to-point)   -> 1 lap

   Confirmed for the offline Single Event race on Continental Run Eastbound
   (EU/P2_V1, point-to-point): the race HUD shows LAP 1/1
   (runs/coop/singlelaps-scene, tools/coop/single_laps_scene.sh). A World
   Tour event's own laps differ from this default (event 0: 2 vs 3).

Usage:
  py -3 tools/laps.py                     # track table + in-scope events
  py -3 tools/laps.py --check <manifest>  # check a campaign manifest
"""
import os
import re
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
MEASURED = os.path.join(HERE, "wt_laps_measured.tsv")


def read_measured():
    """event index -> dict(laps, track, kind, cls, source) from the lab runs."""
    out = {}
    if not os.path.exists(MEASURED):
        return out
    with open(MEASURED, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split("\t")
            if len(parts) < 5:
                continue
            ev = int(parts[0])
            out[ev] = dict(laps=int(parts[1]), track=parts[2], kind=parts[3],
                           cls=parts[4], source=parts[5] if len(parts) > 5 else "")
    return out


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
    return {1: "Eliminator", 3: "Road Rage", 4: "Burning Lap"}.get(r["f14"], f"f{r['f14']}")


CAMPAIGN_KINDS = ("Race", "Face-Off", "Burning Lap", "Road Rage")


def campaign_events():
    """[(order, event index, kind, tlist index, folder, laps)] in progression order

    laps is the measured World Tour lap count (tools/wt_laps_measured.tsv)
    when there is one, else the track's Gamedata default; a Burning Lap
    event (a Special Event time trial) is 1 lap until measured and a Road
    Rage event (played as a 1-lap race in the online Road Rage game mode)
    is listed with the neutral value 1."""
    laps = read_laps()
    measured = read_measured()
    pm = trackmap.pair_to_folder()
    p2i = {p: i for i, p in enumerate(trackmap.tlist_pairs())}
    rows = [r for r in eventmap.build_map() if event_kind(r) in CAMPAIGN_KINDS]
    rows.sort(key=lambda r: (r["order"], r["idx"]))
    out = []
    for r in rows:
        pair = (r["ta"], r["tb"])
        folder = pm.get(pair, "?")
        ti = p2i.get(pair, -1)
        tlap = laps.get(ti, ("?", 0))[1]
        kind = event_kind(r)
        if kind in ("Burning Lap", "Road Rage"):
            tlap = 1
        m = measured.get(r["idx"])
        eff = m["laps"] if m else tlap
        out.append((r["order"], r["idx"], kind, ti, folder, eff))
    return out


def read_rr_targets():
    """event -> (gold, silver, bronze, track pair) from tools/wt_rr_targets.tsv."""
    path = os.path.join(HERE, "wt_rr_targets.tsv")
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            p = s.split("\t")
            if len(p) < 5:
                continue
            out[int(p[0])] = (int(p[1]), int(p[2]), int(p[3]), p[4])
    return out


def read_targets():
    """event -> (gold, silver, bronze, track pair) from tools/wt_targets.tsv."""
    path = os.path.join(HERE, "wt_targets.tsv")
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            p = s.split("\t")
            if len(p) < 5:
                continue
            out[int(p[0])] = (float(p[1]), float(p[2]), float(p[3]), p[4])
    return out


def check(manifest):
    measured = read_measured()
    want = {idx: (kind, tlap) for (_order, idx, kind, _ti, _folder, tlap) in campaign_events()}
    kinds = {r["idx"]: event_kind(r) for r in eventmap.build_map()}
    rows = {r["idx"]: r for r in eventmap.build_map()}
    bad = 0
    n = 0
    seen = set()
    # the measured table itself: in-scope event, kind, track pair and laps
    for ev, m in sorted(measured.items()):
        if ev not in want:
            print(f"measured event {ev}: not an in-scope World Tour event ({kinds.get(ev, '?')})")
            bad += 1
            continue
        r = rows[ev]
        pair = f"{r['ta']:08X}:{r['tb']:08X}"
        if m["track"].upper() != pair:
            print(f"measured event {ev}: track {m['track']} does not match the event's track {pair}")
            bad += 1
        if m["kind"] != want[ev][0]:
            print(f"measured event {ev}: kind {m['kind']} does not match {want[ev][0]}")
            bad += 1
        if not 1 <= m["laps"] <= 9:
            print(f"measured event {ev}: lap count {m['laps']} out of range")
            bad += 1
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
            if idx in rows:
                r = rows[idx]
                if (int(parts[1], 16), int(parts[2], 16)) != (r["ta"], r["tb"]):
                    print(f"event {idx}: manifest track {parts[1]}:{parts[2]} does not match the event's track "
                          f"{r['ta']:08X}:{r['tb']:08X}")
                    bad += 1
            if idx not in want:
                print(f"event {idx}: not an in-scope World Tour event ({kinds.get(idx, '?')})")
                bad += 1
            elif want[idx][1] != laps:
                src = ("measured" if idx in measured else
                       "the Burning Lap default" if want[idx][0] == "Burning Lap" else
                       "the Road Rage neutral 1" if want[idx][0] == "Road Rage" else "the track Gamedata")
                print(f"event {idx}: manifest has {laps} lap(s), {want[idx][1]} from {src}")
                bad += 1
    for idx in sorted(set(want) - seen):
        print(f"event {idx}: {want[idx][0]} event missing from the manifest")
        bad += 1
    # the coop probe's SERIES LOCK table (the host campaign step puts the
    # event's class into the lobby request w7 bits 8..15) against the
    # measured classes: the lobby's SERIES LOCK choices are 0 None, 1 Same as
    # Host, 2 COMPACT, 3 MUSCLE, 4 COUPE, 5 SPORT, 6 SUPER, 7 RACE SPECIAL
    probe = os.path.join(os.path.dirname(HERE), "takedawn", "src", "game", "coop_probe.c")
    if os.path.exists(probe):
        with open(probe, encoding="utf-8", errors="replace") as f:
            src = f.read()
        m = re.search(r"s_event_series_lock\[[^\]]*\]\s*=\s*\{(.*?)\};", src, re.S)
        if m:
            tbl = {}
            for ev, val in re.findall(r"\[(\d+)\]\s*=\s*(\d+)", m.group(1)):
                tbl[int(ev)] = int(val)
            # HSPC = the Special Events' Special cars -> RACE SPECIAL (7)
            lock_of = {"COMP": 2, "MSCL": 3, "CUPE": 4, "SPRT": 5, "SUPR": 6, "HSPC": 7}
            for ev, mrec in sorted(measured.items()):
                want_lock = lock_of.get(mrec["cls"], 0)
                got = tbl.get(ev, 0)
                if got != want_lock:
                    print(f"probe series lock: event {ev} has {got}, measured class {mrec['cls']} wants {want_lock}")
                    bad += 1
            for ev in sorted(set(tbl) - set(measured)):
                print(f"probe series lock: event {ev} set to {tbl[ev]} but not in the measured table")
                bad += 1
            print(f"probe series lock table: {len(tbl)} event(s) checked against the measured classes")
        # the coop probe's Burning Lap target table (gold / silver / bronze
        # lap times in seconds per event) against tools/wt_targets.tsv
        m = re.search(r"s_event_bl_target\s*(?:\[[^\]]*\])+\s*=\s*\{(.*?)\};", src, re.S)
        tgt = read_targets()
        if not m:
            print("probe Burning Lap target table s_event_bl_target: missing")
            bad += 1
        else:
            bl = {}
            for ev, g, s, b in re.findall(
                    r"\[(\d+)\]\s*=\s*\{\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*,\s*([0-9.]+)f?\s*\}",
                    m.group(1)):
                bl[int(ev)] = (float(g), float(s), float(b))
            for ev, (g, s, b, pair) in sorted(tgt.items()):
                if ev not in want or want[ev][0] != "Burning Lap":
                    print(f"probe Burning Lap targets: event {ev} is not an in-scope Burning Lap event")
                    bad += 1
                    continue
                r = rows[ev]
                tpair = f"{r['ta']:08X}:{r['tb']:08X}"
                if pair.upper() != tpair:
                    print(f"probe Burning Lap targets: event {ev} track {pair} does not match {tpair}")
                    bad += 1
                if not (g < s < b):
                    print(f"probe Burning Lap targets: event {ev} targets {g}/{s}/{b} are not ascending")
                    bad += 1
                got = bl.get(ev)
                if got is None or any(abs(got[k] - v) > 0.05 for k, v in enumerate((g, s, b))):
                    print(f"probe Burning Lap targets: event {ev} has {got}, targets file wants {g}/{s}/{b}")
                    bad += 1
            for ev in sorted(set(bl) - set(tgt)):
                print(f"probe Burning Lap targets: event {ev} set but not in tools/wt_targets.tsv")
                bad += 1
            print(f"probe Burning Lap target table: {len(bl)} event(s) checked against tools/wt_targets.tsv")
        # the coop probe's Road Rage takedown target table against
        # tools/wt_rr_targets.tsv (descending: gold >= silver >= bronze)
        m = re.search(r"s_event_rr_target\s*(?:\[[^\]]*\])+\s*=\s*\{(.*?)\};", src, re.S)
        rrt = read_rr_targets()
        if not m:
            print("probe Road Rage target table s_event_rr_target: missing")
            bad += 1
        else:
            rr = {}
            for ev, g, s, b in re.findall(r"\[(\d+)\]\s*=\s*\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\}", m.group(1)):
                rr[int(ev)] = (int(g), int(s), int(b))
            rr_all = {idx for idx, k in kinds.items() if k == "Road Rage"}
            for ev, (g, s, b, pair) in sorted(rrt.items()):
                if ev not in rr_all:
                    print(f"probe Road Rage targets: event {ev} is not a Road Rage event")
                    bad += 1
                    continue
                r = rows[ev]
                tpair = f"{r['ta']:08X}:{r['tb']:08X}"
                if pair.upper() != tpair:
                    print(f"probe Road Rage targets: event {ev} track {pair} does not match {tpair}")
                    bad += 1
                if not (g > s > b > 0):
                    print(f"probe Road Rage targets: event {ev} targets {g}/{s}/{b} are not descending")
                    bad += 1
                got = rr.get(ev)
                if got != (g, s, b):
                    print(f"probe Road Rage targets: event {ev} has {got}, targets file wants {g}/{s}/{b}")
                    bad += 1
            for ev in sorted(set(rr) - set(rrt)):
                print(f"probe Road Rage targets: event {ev} set but not in tools/wt_rr_targets.tsv")
                bad += 1
            print(f"probe Road Rage target table: {len(rr)} event(s) checked against tools/wt_rr_targets.tsv")
    n_meas = sum(1 for idx in want if idx in measured)
    n_bl = sum(1 for idx in want if want[idx][0] == "Burning Lap")
    n_rr = sum(1 for idx in want if want[idx][0] == "Road Rage")
    print(f"{manifest}: {n} event line(s), {bad} mismatch(es), {len(want)} in-scope events "
          f"(Race + Face-Off + Burning Lap + Road Rage, {n_bl} Burning Lap, {n_rr} Road Rage), "
          f"{n_meas} measured lap count(s), {len(want) - n_meas} default(s)")
    return 1 if bad else 0


def main(argv):
    if len(argv) >= 2 and argv[0] == "--check":
        return check(argv[1])
    laps = read_laps()
    measured = read_measured()
    print("tlist  folder      gamedata_laps")
    for idx in sorted(laps):
        folder, n = laps[idx]
        print(f"{idx:5d}  {folder:<10}  {n}")
    print()
    print("order  event  kind       tlist  folder      laps  source")
    for order, idx, kind, ti, folder, n in campaign_events():
        src = ("measured" if idx in measured else
               "burning-lap 1" if kind == "Burning Lap" else
               "road-rage 1" if kind == "Road Rage" else "gamedata")
        print(f"{order:5d}  {idx:5d}  {kind:<11}  {ti:5d}  {folder:<10}  {n:4d}  {src}")
    print()
    counts = {}
    for r in eventmap.build_map():
        k = event_kind(r)
        counts[k] = counts.get(k, 0) + 1
    print("kinds:", ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
