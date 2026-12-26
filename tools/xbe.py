#!/usr/bin/env python3
"""Small helpers for the local Burnout 3 XBE (NTSC-U) analysis.

Usage:
  py -3 xbe.py vt 0x3A9ACC [count]
  py -3 xbe.py dump 0x44D01F 73
  py -3 xbe.py str 0x1C1A60

The XBE path defaults to the installed game data; override with BO3_XBE.
The section map comes from takedawn/build/xr/analysis.json.
"""
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANALYSIS = os.path.join(ROOT, "takedawn", "build", "xr", "analysis.json")
DEFAULT_XBE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Takedawn", "Game", "Burnout 3 Takedown", "default.xbe")
XBE = os.environ.get("BO3_XBE", DEFAULT_XBE)


def load():
    with open(ANALYSIS, "r", encoding="utf-8") as f:
        a = json.load(f)
    secs = []
    for s in a["sections"]:
        secs.append((int(s["virtual_addr"], 16), s["virtual_size"], int(s["raw_addr"], 16), s["raw_size"], s["name"]))
    with open(XBE, "rb") as f:
        data = f.read()
    return secs, data


SECS, DATA = load()


def va2off(va):
    for v, size, raw, rsize, name in SECS:
        if v <= va < v + size and va - v < rsize:
            return raw + (va - v)
    return None


def sec_of(va):
    for v, size, raw, rsize, name in SECS:
        if v <= va < v + size:
            return name
    return None


def u32(va):
    o = va2off(va)
    return None if o is None else struct.unpack_from("<I", DATA, o)[0]


def dump(va, n, width=4):
    o = va2off(va)
    if o is None:
        raise SystemExit(f"no file data at VA 0x{va:08X} ({sec_of(va)})")
    fmt = {1: "B", 2: "H", 4: "I"}[width]
    return struct.unpack_from("<" + fmt * n, DATA, o)


def cstr(va, limit=200):
    o = va2off(va)
    if o is None:
        return None
    end = DATA.find(b"\0", o, o + limit)
    if end < 0:
        return None
    return DATA[o:end].decode("latin-1", "replace")


def hexdump(va, n, width=1):
    o = va2off(va)
    if o is None:
        raise SystemExit(f"no file data at VA 0x{va:08X}")
    b = DATA[o:o + n]
    for i in range(0, len(b), 16):
        chunk = b[i:i + 16]
        hx = " ".join(f"{x:02X}" for x in chunk)
        asc = "".join(chr(x) if 32 <= x < 127 else "." for x in chunk)
        print(f"{va + i:08X}  {hx:<47}  {asc}")


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    cmd = argv[1]
    va = int(argv[2], 16) if argv[2].lower().startswith("0x") else int(argv[2], 16)
    if cmd == "vt":
        n = int(argv[3]) if len(argv) > 3 else 24
        vals = dump(va, n)
        for i, v in enumerate(vals):
            s = sec_of(v)
            fn = ""
            if s == ".text":
                fn = f"  (sub_{v:08X})"
            print(f"+{i * 4:02X}  {v:08X}{fn}")
    elif cmd == "dump":
        n = int(argv[3]) if len(argv) > 3 else 32
        print(" ".join(f"{x:02X}" for x in dump(va, n, 1)))
    elif cmd == "str":
        print(cstr(va))
    elif cmd == "hex":
        hexdump(va, int(argv[3], 0) if len(argv) > 3 else 64)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
