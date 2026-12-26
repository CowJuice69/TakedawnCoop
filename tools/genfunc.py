#!/usr/bin/env python3
"""Print a generated recompiled function body.

Usage: py -3 genfunc.py 0x1A130 [max_lines] [start_line]
       py -3 genfunc.py 0x1A130 --refs   (memory globals/addresses it mentions)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "takedawn", "src", "game", "recomp", "gen")
_FILES = {}


def find_body(va):
    name = "sub_%08X" % va
    if "lines" not in _FILES:
        lines = []
        for path in sorted(glob.glob(os.path.join(GEN, "recomp_*.c"))):
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                ls = f.readlines()
            for i, l in enumerate(ls):
                if l.startswith("void sub_"):
                    lines.append((l.strip(), path, i, ls))
        _FILES["lines"] = lines
    for hdr, path, i, ls in _FILES["lines"]:
        if hdr.startswith("void " + name + "("):
            j = i + 1
            while j < len(ls) and not ls[j].startswith("}"):
                j += 1
            return path, i + 1, ls[i:j + 1]
    return None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    va = int(sys.argv[1], 16)
    r = find_body(va)
    if not r:
        print("function not found")
        return 1
    path, start, body = r
    if len(sys.argv) > 2 and sys.argv[2] == "--refs":
        seen = []
        for l in body:
            for m in re.finditer(r"0x[0-9A-Fa-f]{5,8}", l):
                v = int(m.group(0), 16)
                if 0x400000 <= v <= 0x780000 and v not in seen:
                    seen.append(v)
        print(f"{os.path.basename(path)}:{start} lines={len(body)} refs=" + " ".join(f"0x{x:06X}" for x in sorted(seen)))
        return 0
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    s = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    print(f"{os.path.basename(path)}:{start} total={len(body)} showing {s}..{s+n}")
    for k, l in enumerate(body[s:s + n], start=s + 1):
        print(f"{k:5d} {l.rstrip()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
