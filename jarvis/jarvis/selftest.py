"""Pre-wear self test (manual step S44 runs this before every session).

`python -m jarvis.selftest`        against the real hub
`python -m jarvis.selftest --sim`  against the simulator

Each check returns (name, passed, detail). The suit should not be worn closed-up unless all
pass; the faceplate must stay open (and the HUD shows FAIL) otherwise.
"""
from __future__ import annotations

import sys
import time


def run_checks(a, settle_s: float = 1.5):
    """`a` is an Assistant. Polls for settle_s (real time) so telemetry arrives."""
    end = time.monotonic() + settle_s
    while time.monotonic() < end:
        a.tick()
        time.sleep(0.05)
    return evaluate(a)


def evaluate(a):
    """The checks on the telemetry the assistant already has (no waiting)."""
    s, c = a.state, a.cfg["safety"]
    res = []
    missing = s.missing_nodes(a.cfg["hub"]["node_timeout_s"])
    res.append(("nodes online", not missing, ", ".join(missing) or "all 5"))
    res.append(("e-stop released", not s.estop, "ESTOP ENGAGED" if s.estop else "ok"))
    fans = s.get("HELMET", "fan") or []
    res.append(("helmet fans", len(fans) == 4 and all(r >= c["fan_min_rpm"] for r in fans), f"rpm {fans}"))
    co2 = s.get("HELMET", "co2")
    res.append(("CO2 sensor", co2 is not None and 300 < co2 < c["co2_warn_ppm"], f"{co2} ppm"))
    for rail, lo, hi in (("A15", 14.0, 16.0), ("B20", 18.5, 21.0)):
        v = s.rail(rail).get("v")
        res.append((f"rail {rail}", v is not None and lo <= v <= hi, f"{v} V (want {lo}-{hi})"))
    pct = a.energy.lowest_pct
    res.append(("battery", pct > c["battery_warn_pct"], f"{pct:.0f}%"))
    res.append(("faceplate open", s.faceplate == "OPEN", s.faceplate))
    t = s.get("CHEST", "t_int")
    res.append(("suit temperature", t is not None and t < c["suit_temp_warn_c"], f"{t} C"))
    return res


def main(argv=None):
    import argparse

    from . import config
    from .hub import SerialHubLink, SimHub
    from .llm import EchoBackend
    from .assistant import Assistant
    from .voice import ConsoleVoice

    ap = argparse.ArgumentParser(description="Suit pre-wear self test")
    ap.add_argument("--sim", action="store_true")
    a = ap.parse_args(argv)
    cfg = config.load()
    hub = SimHub() if a.sim else SerialHubLink(cfg["hub"]["port"], cfg["hub"]["baud"])
    asst = Assistant(cfg, hub, ConsoleVoice(), EchoBackend())
    res = run_checks(asst)
    for name, ok, detail in res:
        print(f"{'PASS' if ok else 'FAIL'}  {name:18s} {detail}")
    ok = all(r[1] for r in res)
    print("\nRESULT:", "PASS - ok to proceed with S45 donning checks" if ok else "FAIL - do not wear closed up")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
