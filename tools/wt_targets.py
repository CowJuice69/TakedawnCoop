#!/usr/bin/env python3
"""Burning Lap / Special Event target times from the tracks' Gamedata.bgd.

Each track's Gamedata.bgd holds one record per World Tour event on it: the
track key pair, the event key pair (the same keys as the XBE table at
0x39DF38) and, for the 16 Special Event / Burning Lap events (PrgData type
field f14 = 4, event key's second dword high 16 bits 0x13F2), three float
targets at pair offset +0x10: gold, silver and bronze lap time in seconds,
ascending (e.g. US/C3_V1 event 28 Silver Lake Southbound: 90.0 100.0 115.0 =
the 1:30.00 gold time; US/C2_V1 event 1 Downtown Southbound: 63 70 90). The
other event kinds' records hold 0.0 in these words (Road Rage f14 = 3
records, key 0x13A8, hold takedown counts there instead).

Usage:
  py -3 tools/wt_targets.py            # print the table
  py -3 tools/wt_targets.py --write    # write tools/wt_targets.tsv
  py -3 tools/wt_targets.py --c        # print the table as the C initializer
                                        # of s_event_bl_target in
                                        # takedawn/src/game/coop_probe.c
"""
import glob
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eventmap  # noqa: E402
import trackmap  # noqa: E402
import xbe  # noqa: E402

EVENT_KEYS = 0x39DF38
OUT = os.path.join(HERE, "wt_targets.tsv")


def scan():
    """[(event, track_pair, gold, silver, bronze)] for the f14 = 4 events."""
    rows = {r["idx"]: r for r in eventmap.build_map() if r["kind"] == "ev" and r["f14"] == 4}
    keys = {}
    for idx in rows:
        a, b = xbe.dump(EVENT_KEYS + 8 * idx, 2)
        keys[(a, b)] = idx
    tracks = set(trackmap.tlist_pairs())
    out = {}
    for f in sorted(glob.glob(os.path.join(trackmap.TRACKS, "*", "*", "Gamedata.bgd"))):
        with open(f, "rb") as fh:
            d = fh.read()
        for off in range(0, len(d) - 28, 4):
            p1 = struct.unpack_from("<2I", d, off)
            if p1 not in tracks:
                continue
            p2 = struct.unpack_from("<2I", d, off + 8)
            if p2 not in keys:
                continue
            ev = keys[p2]
            g, s, b = struct.unpack_from("<3f", d, off + 16)
            out[ev] = (ev, p1, g, s, b)
    return [out[k] for k in sorted(out)]


def main(argv):
    rows = scan()
    lines = [
        "# Burning Lap / Special Event target lap times (gold, silver, bronze in",
        "# seconds, ascending) from the tracks' Gamedata.bgd event records (track",
        "# key pair + event key pair + 3 floats at +0x10); written by",
        "# tools/wt_targets.py. event<TAB>gold<TAB>silver<TAB>bronze<TAB>track pair",
    ]
    for ev, pair, g, s, b in rows:
        lines.append("%d\t%.3f\t%.3f\t%.3f\t%08X:%08X" % (ev, g, s, b, pair[0], pair[1]))
    text = "\n".join(lines) + "\n"
    if "--c" in argv:
        import trackmap
        for ev, pair, g, s, b in rows:
            folder = trackmap.pair_to_folder().get(pair, "?")
            print("    [%d]%s= { %.1ff, %.1ff, %.1ff },  /* %d: %s - Burning Lap */" % (
                ev, " " if ev >= 10 else "  ", g, s, b, ev, folder))
        return 0
    if "--write" in argv:
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("wrote", OUT, len(rows), "event(s)")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
