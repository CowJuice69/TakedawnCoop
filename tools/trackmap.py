#!/usr/bin/env python3
"""Map track key pairs to track folders using Tracks/tlist.bin and Gamedata.bgd.

tlist.bin lists the track key pairs in the game's own order (from 0x408 on;
this appears to be the online/menu track list). Each Tracks/<region>/<code>/
Gamedata.bgd contains its own pair at 0x3390.

Usage:
  py -3 tools/trackmap.py                 # tlist order: pair -> track folder
  py -3 tools/trackmap.py --events        # also list World Tour events per track
"""
import glob
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eventmap  # noqa: E402

GAME = os.path.join(os.path.dirname(HERE), "takedawn", "Burnout 3 Takedown")
TRACKS = os.path.join(GAME, "Tracks")


def tlist_pairs():
    with open(os.path.join(TRACKS, "tlist.bin"), "rb") as f:
        d = f.read()
    pairs = []
    o = 0x408
    while o + 8 <= len(d) and len(pairs) < 64:
        a, b = struct.unpack_from("<2I", d, o)
        if a == 0 or b == 0:
            break
        pairs.append((a, b))
        o += 8
    return pairs


def pair_to_folder():
    pmap = {}
    for f in glob.glob(os.path.join(TRACKS, "*", "*", "Gamedata.bgd")):
        with open(f, "rb") as fh:
            dd = fh.read(0x3400)
        for i in range(0, len(dd) - 8, 4):
            p = struct.unpack_from("<2I", dd, i)
            if p not in pmap:
                pmap[p] = os.path.relpath(os.path.dirname(f), TRACKS).replace("\\", "/")
    return pmap


def main(argv):
    pairs = tlist_pairs()
    pmap = pair_to_folder()
    ev = eventmap.build_map() if "--events" in argv else None
    fmap = {}
    if ev:
        for x in ev:
            fmap.setdefault((x["ta"], x["tb"]), []).append(x["idx"])
    print(f"tlist pairs: {len(pairs)}")
    for i, (a, b) in enumerate(pairs):
        line = f"{i:2d} {a:08X}:{b:08X} -> {pmap.get((a, b), '?'):10s}"
        if ev:
            line += "  events: " + ",".join(str(x) for x in sorted(set(fmap.get((a, b), []))))
        print(line)
    if ev:
        known = set(pairs)
        rest = sorted({(x["ta"], x["tb"]) for x in ev} - known)
        print(f"event track pairs not in tlist: {len(rest)}")
        for a, b in rest:
            print(f"  {a:08X}:{b:08X} -> {pmap.get((a, b), '?')}  events: {','.join(str(x) for x in sorted(set(fmap[(a, b)])))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
