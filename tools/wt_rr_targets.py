#!/usr/bin/env python3
"""Road Rage takedown targets from the tracks' Gamedata.bgd.

Each Road Rage event (PrgData f14 = 3, event key's second dword high 16 bits
0x13A8) has a record in its track's Gamedata.bgd event table: the track key
pair, the event key pair and three numbers at pair offset +0x10, descending:
gold, silver and bronze takedown targets (validated offline with the
title's own medal: event 3 targets 5/3/1 gives bronze with 1 takedown,
event 14 targets 9/5/2 gives bronze with 2 takedowns and no medal with 0/1;
see docs/phase2-findings.md "Road Rage research").

Usage:
  py -3 tools/wt_rr_targets.py            # print the table
  py -3 tools/wt_rr_targets.py --write    # write tools/wt_rr_targets.tsv
  py -3 tools/wt_rr_targets.py --c        # print the C initializer of
                                          # s_event_rr_target in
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
OUT = os.path.join(HERE, "wt_rr_targets.tsv")


def scan():
    """[(event, track_pair, gold, silver, bronze)] for the f14 = 3 events."""
    rows = {r["idx"]: r for r in eventmap.build_map() if r["kind"] == "ev" and r["f14"] == 3}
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
            out[ev] = (ev, p1, int(round(g)), int(round(s)), int(round(b)))
    return [out[k] for k in sorted(out)]


def main(argv):
    rows = scan()
    lines = [
        "# Road Rage takedown targets (gold, silver, bronze takedowns,",
        "# descending) from the tracks' Gamedata.bgd event records (track key",
        "# pair + event key pair + 3 numbers at +0x10); written by",
        "# tools/wt_rr_targets.py. event<TAB>gold<TAB>silver<TAB>bronze<TAB>track pair",
    ]
    for ev, pair, g, s, b in rows:
        lines.append("%d\t%d\t%d\t%d\t%08X:%08X" % (ev, g, s, b, pair[0], pair[1]))
    text = "\n".join(lines) + "\n"
    if "--c" in argv:
        for ev, pair, g, s, b in rows:
            print("    [%d]%s= { %d, %d, %d },  /* %d */" % (ev, " " if ev >= 10 else "  ", g, s, b, ev))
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
