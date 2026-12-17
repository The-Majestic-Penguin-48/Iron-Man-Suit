"""Latest suit telemetry and node liveness, fed by the hub link.

Telemetry messages (JSON lines from the hub, see firmware/common/protocol.h):
  {"t":"hb","node":"HELMET","up":1234}
  {"t":"tel","node":"HELMET","co2":612,"fan":[3100,3050,3000,2990],"face":"CLOSED","face_pos":0,"face_load":3,"btn_close":0}
  {"t":"tel","node":"CHEST","t_ext":21.3,"rh_ext":40,"p_hpa":1012,"t_int":29.5,"rh_int":55}
  {"t":"tel","node":"HUB","rails":{"A15":{"v":15.0,"a":1.2},"B20":{"v":20.0,"a":0.7},"S6":{"v":6.0,"a":0.0}},"estop":0,"rear_mm":1800}
  {"t":"tel","node":"ARM_L","fsr":0}
  {"t":"evt","node":"HELMET","evt":"face_stalled"}
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

NODES = ("HUB", "HELMET", "CHEST", "ARM_L", "ARM_R")


@dataclass
class SuitState:
    node_seen: dict[str, float] = field(default_factory=dict)
    tel: dict[str, dict[str, Any]] = field(default_factory=lambda: {n: {} for n in NODES})
    events: list[dict] = field(default_factory=list)
    clock: Any = time.monotonic

    def update(self, msg: dict) -> None:
        node = msg.get("node")
        if node not in self.tel:
            return
        now = self.clock()
        self.node_seen[node] = now
        t = msg.get("t")
        if t == "tel":
            self.tel[node].update({k: v for k, v in msg.items() if k not in ("t", "node")})
        elif t == "evt":
            self.events.append(dict(msg, at=now))
            del self.events[:-200]

    # ---- convenience accessors (None when unknown) ----
    def get(self, node: str, key: str, default=None):
        return self.tel.get(node, {}).get(key, default)

    def missing_nodes(self, timeout_s: float) -> list[str]:
        now = self.clock()
        return [n for n in NODES if now - self.node_seen.get(n, -1e9) > timeout_s]

    @property
    def faceplate(self) -> str:
        return self.get("HELMET", "face", "UNKNOWN")

    @property
    def estop(self) -> bool:
        return bool(self.get("HUB", "estop", 0))

    def rail(self, name: str) -> dict:
        return (self.get("HUB", "rails", {}) or {}).get(name, {})
