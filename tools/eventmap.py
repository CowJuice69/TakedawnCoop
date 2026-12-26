#!/usr/bin/env python3
"""Map World Tour race event indexes to their track keys from PrgData.bin.

PrgData.bin holds 32-byte records (starting around 0x2D8; header and gaps):
  +0x00  track key pair (two dwords)
  +0x08  event key pair (looked up in the XBE tables at 0x39DF38 / GP tables,
         exactly as sub_00157E60 does for a race result)
  +0x10  order number in the progression data
  +0x14  type/group field (0, 1, 3 or 4 seen)
  +0x18  flag (0 or 1)
  +0x1C  0

Race event indexes 0..72: 66 regular events plus 7 Grand Prix events. The GP
markers in the 73-entry table are at indexes 9, 22, 36, 53, 70, 71, 72 for
GP groups 0..6 (rounds 3,3,3,3,4,4,4).

Usage:
  py -3 tools/eventmap.py [--order] [--tsv]
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xbe  # noqa: E402

PRGDATA = os.path.join(os.path.dirname(HERE), "takedawn", "Burnout 3 Takedown", "Data", "PrgData.bin")
GP_MARKER_INDEX = [9, 22, 36, 53, 70, 71, 72]


def build_map():
    with open(PRGDATA, "rb") as f:
        d = f.read()
    ev = [xbe.dump(0x39DF38 + 8 * i, 2) for i in range(73)]
    plain = {}
    for i, (a, b) in enumerate(ev):
        if b != 0:
            plain[(a, b)] = i
    counts = xbe.dump(0x39E778, 7)
    ptrs = xbe.dump(0x3ED0F8, 7)
    gp = {}
    for g, (c, p) in enumerate(zip(counts, ptrs)):
        vals = xbe.dump(p, c * 2)
        for r in range(c):
            gp[(vals[2 * r], vals[2 * r + 1])] = (g, r)
    rows = []
    for pos in range(8, len(d) - 24, 4):
        pair = struct.unpack_from("<2I", d, pos)
        if pair not in plain and pair not in gp:
            continue
        ta, tb = struct.unpack_from("<2I", d, pos - 8)
        order, f14, f18, f1c = struct.unpack_from("<4I", d, pos + 8)
        if pair in plain:
            idx, kind, g, r = plain[pair], "ev", None, None
        else:
            g, r = gp[pair]
            idx, kind = GP_MARKER_INDEX[g], "gp"
        rows.append(dict(idx=idx, kind=kind, gp=g, round=r, order=order,
                         ta=ta, tb=tb, f14=f14, f18=f18, pos=pos - 8))
    return rows


def main(argv):
    rows = build_map()
    if "--order" in argv:
        rows.sort(key=lambda x: (x["order"], x["idx"], -1 if x["round"] is None else x["round"]))
    else:
        rows.sort(key=lambda x: (x["idx"], -1 if x["gp"] is None else x["gp"], -1 if x["round"] is None else x["round"]))
    if "--tsv" in argv:
        print("event\tkind\tgp\tround\torder\ttrack_a\ttrack_b\tf14\tf18")
        for x in rows:
            print(f"{x['idx']}\t{x['kind']}\t{x['gp'] if x['gp'] is not None else ''}\t"
                  f"{x['round'] if x['round'] is not None else ''}\t{x['order']}\t"
                  f"{x['ta']:08X}\t{x['tb']:08X}\t{x['f14']}\t{x['f18']}")
    else:
        print("idx kind  gp/r   order  track_key             f14 f18")
        for x in rows:
            gr = f"gp{x['gp']}.r{x['round']}" if x["kind"] == "gp" else "      "
            print(f"{x['idx']:3d} {x['kind']:4s} {gr:6s} {x['order']:5d}  {x['ta']:08X}:{x['tb']:08X}  {x['f14']}   {x['f18']}")
    idxs = sorted({x["idx"] for x in rows})
    if len(idxs) != 73:
        print(f"WARNING: mapped {len(idxs)} of 73 event indexes", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
