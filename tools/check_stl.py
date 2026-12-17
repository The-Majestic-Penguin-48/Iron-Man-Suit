#!/usr/bin/env python3
"""Check rendered STLs: every part must fit the printer's build volume (TLS-001 specs) and be a
closed solid with positive volume. Prints a table with size and solid volume.

Usage: python3 tools/check_stl.py [stl_dir]   (default cad/stl). Exit 1 on any failure.
Parts may be rotated on the bed, so the check compares sorted dimensions with the sorted
build volume; a part flagged here has to be split in its .scad file, not just rotated.
"""
import json, os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARGIN_MM = 5.0  # keep parts this far inside the bed edge (brim, purge line)


def read_stl(path):
    data = open(path, "rb").read()
    tris = []
    if data[:5] == b"solid" and b"facet" in data[:400]:
        v = [tuple(map(float, m.groups())) for m in re.finditer(
            rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)]
        tris = [v[i:i + 3] for i in range(0, len(v), 3)]
    else:
        n = struct.unpack_from("<I", data, 80)[0]
        for i in range(n):
            f = struct.unpack_from("<12f", data, 84 + i * 50)
            tris.append((f[3:6], f[6:9], f[9:12]))
    return tris


def analyse(tris):
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    size = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    vol = 0.0
    edges = {}
    for a, b, c in tris:
        vol += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        for e in ((a, b), (b, c), (c, a)):
            k = tuple(sorted(e))
            edges[k] = edges.get(k, 0) + 1
    open_edges = sum(1 for n in edges.values() if n % 2)
    return size, vol, open_edges


def bed():
    for c in json.load(open(os.path.join(ROOT, "data", "components.json"))):
        if c["id"] == "TLS-001":
            dims = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", c["specs"]["Build volume"])]
            return sorted(dims[:3])
    raise SystemExit("TLS-001 build volume not found")


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "cad", "stl")
    vol_bed = bed()
    fails = 0
    print(f"build volume {vol_bed} mm, margin {MARGIN_MM} mm")
    print(f"{'part':28} {'size mm':>22} {'cm3':>7}  result")
    for f in sorted(os.listdir(d)):
        if not f.endswith(".stl"):
            continue
        size, vol, open_e = analyse(read_stl(os.path.join(d, f)))
        fit = all(s <= b - (MARGIN_MM if i < 2 else 0) for i, (s, b) in
                  enumerate(zip(sorted(size, reverse=True)[:2] + [min(size)],
                                [vol_bed[2], vol_bed[1], vol_bed[0]])))
        ok = fit and vol > 0 and open_e == 0
        why = [] if ok else [w for w, bad in (("too big", not fit), ("volume<=0", vol <= 0),
                                              (f"{open_e} open edges", open_e)) if bad]
        fails += not ok
        print(f"{f[:-4]:28} {' x '.join(f'{s:.0f}' for s in size):>22} {vol / 1000:7.1f}  "
              + ("ok" if ok else "FAIL: " + ", ".join(why)))
    if fails:
        print(f"{fails} part(s) failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
