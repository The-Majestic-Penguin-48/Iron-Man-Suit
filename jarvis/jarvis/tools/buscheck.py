"""Bus check used in manual steps S30-S36: listens to the hub and reports, per node, heartbeat
rate, telemetry age and any events. Exits 0 if every node heartbeats at >= 4 Hz.

  python -m jarvis.tools.buscheck --seconds 10
  python -m jarvis.tools.buscheck --sim
"""
from __future__ import annotations

import argparse
import sys
import time
from collections import Counter, defaultdict


def collect(link, seconds: float, clock=time.monotonic, sleep=time.sleep):
    hb, tel, evts, acks, last = Counter(), defaultdict(int), [], Counter(), defaultdict(dict)
    end = clock() + seconds
    while clock() < end:
        for m in link.poll():
            t, n = m.get("t"), m.get("node")
            if t == "hb":
                hb[n] += 1
            elif t == "tel":
                tel[n] += 1
                last[n].update({k: v for k, v in m.items() if k not in ("t", "node")})
            elif t == "evt":
                evts.append(m)
            elif t == "ack":
                acks["ok" if m.get("ok") else "fail"] += 1
        link.ping()
        sleep(0.02)
    return hb, tel, evts, acks, last


def main(argv=None):
    from .. import config
    from ..hub import SerialHubLink, SimHub
    from ..state import NODES

    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=5)
    ap.add_argument("--sim", action="store_true")
    ap.add_argument("--sensors", action="store_true", help="also print the latest telemetry values per node")
    a = ap.parse_args(argv)
    cfg = config.load()
    link = SimHub() if a.sim else SerialHubLink(cfg["hub"]["port"], cfg["hub"]["baud"])
    hb, tel, evts, _, last = collect(link, a.seconds)
    ok = True
    print(f"{'node':8s} {'hb/s':>6s} {'tel/s':>6s}")
    for n in NODES:
        rate = hb[n] / a.seconds
        good = rate >= 4
        ok &= good
        print(f"{n:8s} {rate:6.1f} {tel[n] / a.seconds:6.1f}  {'ok' if good else 'MISSING/SLOW'}")
    if a.sensors:
        for n in NODES:
            print(f"\n[{n}]")
            for k, v in sorted(last[n].items()):
                print(f"  {k:12s} {v}")
    for e in evts:
        print("event:", e)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
