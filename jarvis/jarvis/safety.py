"""Safety supervisor.

Every actuator command from the assistant passes authorize(); evaluate() turns telemetry
into alerts and automatic protective actions. This is the software layer of a three-layer
design (docs/SAFETY.md):

  1. Hardware  - E-stop cuts LED and servo power; fuses; manual faceplate release.
  2. Node firmware - helmet node closes the faceplate only while the button is held,
     detects stalls, and opens the faceplate on its own if CO2 is high, a fan stops
     or the bus goes silent.
  3. This module - same rules plus battery, heat, node-health and session rules,
     and the gate that keeps the LLM and voice commands from doing anything unsafe.

The safe direction is always "faceplate open, lights dim, nothing moving".
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

from .energy import EnergyTracker
from .state import SuitState

INFO, WARN, CRIT = "info", "warning", "critical"


@dataclass(frozen=True)
class Alert:
    level: str
    code: str
    message: str


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""
    command: dict | None = None


ALLOWED = {
    ("HELMET", "face"): {"open", "close", "stop"},
    ("HELMET", "fan"): None,          # numeric level 0..1
    ("HELMET", "eyes"): None,
    ("CHEST", "led"): None,
    ("CHEST", "pods"): {"up", "down", "stop"},
    ("ARM_L", "led"): None,
    ("ARM_R", "led"): None,
    ("ALL", "led"): None,
}
LED_MODES = {"off", "idle", "pulse", "boot", "repulsor", "alert", "solid"}


def heat_index_c(t_c: float, rh: float) -> float:
    """NOAA heat-index regression (Rothfusz), returned in deg C. Valid roughly above 27 C."""
    t = t_c * 9 / 5 + 32
    if t < 80:
        hi = 0.5 * (t + 61.0 + (t - 68.0) * 1.2 + rh * 0.094)
    else:
        hi = (-42.379 + 2.04901523 * t + 10.14333127 * rh - 0.22475541 * t * rh - 6.83783e-3 * t * t
              - 5.481717e-2 * rh * rh + 1.22874e-3 * t * t * rh + 8.5282e-4 * t * rh * rh - 1.99e-6 * t * t * rh * rh)
    return (hi - 32) * 5 / 9


@dataclass
class SafetySupervisor:
    cfg: dict
    state: SuitState
    energy: EnergyTracker
    clock: Callable[[], float] = time.monotonic
    session_start: float | None = None
    _last_cmd: dict = field(default_factory=dict)
    node_timeout_s: float = 1.0

    def __post_init__(self):
        if self.session_start is None:
            self.session_start = self.clock()

    # ------------------------------------------------------------------ alarms
    def evaluate(self) -> tuple[list[Alert], list[dict]]:
        c, s = self.cfg, self.state
        alerts: list[Alert] = []
        actions: list[dict] = []
        face_closed = s.faceplate in ("CLOSED", "CLOSING")

        def auto_open(reason: str):
            if s.faceplate not in ("OPEN", "OPENING"):
                actions.append({"node": "HELMET", "cmd": "face", "arg": "open", "why": reason})

        if s.estop:
            alerts.append(Alert(CRIT, "estop", "Emergency stop engaged. Lights and actuators are powered off."))

        missing = s.missing_nodes(self.node_timeout_s)
        if "HELMET" in missing:
            alerts.append(Alert(CRIT, "node_helmet", "Lost contact with the helmet. Its firmware will open the faceplate. Check the umbilical."))
        for n in missing:
            if n != "HELMET":
                alerts.append(Alert(WARN, f"node_{n.lower()}", f"Lost contact with the {n.replace('_', ' ').lower()} node."))

        co2 = s.get("HELMET", "co2")
        if co2 is not None:
            if co2 >= c["co2_open_ppm"]:
                alerts.append(Alert(CRIT, "co2_high", f"Helmet CO2 {co2:.0f} ppm. Opening the faceplate."))
                auto_open("co2")
                actions.append({"node": "HELMET", "cmd": "fan", "arg": 1.0, "why": "co2"})
            elif co2 >= c["co2_warn_ppm"]:
                alerts.append(Alert(WARN, "co2_warn", f"Helmet CO2 {co2:.0f} ppm and rising. Consider opening the faceplate."))

        fans = s.get("HELMET", "fan")
        if fans is not None and face_closed and any(r < c["fan_min_rpm"] for r in fans):
            alerts.append(Alert(CRIT, "fan_fail", "A helmet fan has stopped. Opening the faceplate."))
            auto_open("fan")

        t_int, rh_int = s.get("CHEST", "t_int"), s.get("CHEST", "rh_int")
        if t_int is not None:
            hi = heat_index_c(t_int, rh_int if rh_int is not None else 50)
            if t_int >= c["suit_temp_alarm_c"] or hi >= c["heat_index_alarm_c"]:
                alerts.append(Alert(CRIT, "heat", f"Suit interior {t_int:.0f} C, heat index {hi:.0f} C. Open up, take a break and cool down."))
                auto_open("heat")
            elif t_int >= c["suit_temp_warn_c"]:
                alerts.append(Alert(WARN, "heat_warn", f"Suit interior is {t_int:.0f} C. Plan a break soon."))

        pct = self.energy.lowest_pct
        if pct <= c["battery_open_pct"]:
            alerts.append(Alert(CRIT, "battery_low", f"Battery at {pct:.0f} percent. Opening the faceplate; power down soon."))
            auto_open("battery")
        elif pct <= c["battery_warn_pct"]:
            alerts.append(Alert(WARN, "battery_warn", f"Battery at {pct:.0f} percent."))

        rear = s.get("HUB", "rear_mm")
        if rear is not None and 0 < rear < c["rear_proximity_warn_mm"]:
            alerts.append(Alert(INFO, "rear", f"Something is {rear/1000:.1f} metres behind you."))

        limit = self.cfg.get("session_limit_min")
        if limit and (self.clock() - self.session_start) / 60 >= limit:
            alerts.append(Alert(WARN, "session", f"You have been suited up for {limit} minutes. Time for a break."))
        return alerts, actions

    def critical(self) -> bool:
        return any(a.level == CRIT for a in self.evaluate()[0])

    # ------------------------------------------------------------------ command gate
    def authorize(self, cmd: dict) -> Decision:
        node, name, arg = cmd.get("node"), cmd.get("cmd"), cmd.get("arg")
        if (node, name) not in ALLOWED:
            return Decision(False, f"'{name}' on {node} is not an allowed command.")
        allowed_args = ALLOWED[(node, name)]
        if allowed_args is not None and arg not in allowed_args:
            return Decision(False, f"'{arg}' is not a valid argument for {name}.")

        if name == "face" and arg in ("open", "stop"):
            # Opening is the safe direction: never rate-limited, never refused.
            return Decision(True, "", dict(cmd))
        moving = (name == "face" and arg == "close") or name == "pods"
        if self.state.estop and (moving or name in ("led", "eyes")):
            return Decision(False, "The emergency stop is engaged. Release it first.")

        now = self.clock()
        if moving and arg not in ("stop", "down"):   # stowing is never rate-limited
            last = self._last_cmd.get((node, name), -1e9)
            if now - last < 2.0:
                return Decision(False, "Give the mechanism two seconds between moves.")

        if name == "face" and arg == "close":
            alerts, _ = self.evaluate()
            crit = [a for a in alerts if a.level == CRIT]
            if crit:
                return Decision(False, "I cannot close the faceplate: " + crit[0].message)
            co2 = self.state.get("HELMET", "co2")
            if co2 is not None and co2 >= self.cfg["co2_warn_ppm"]:
                return Decision(False, "CO2 in the helmet is too high to close the faceplate.")
            if self.cfg.get("faceplate_close_needs_button", True) and not self.state.get("HELMET", "btn_close"):
                return Decision(False, "Hold the close button on your left jaw; the faceplate only closes while it is held.")

        if name == "pods" and arg == "up" and self.critical():
            return Decision(False, "Not while there is an active critical alert.")

        if name in ("led", "eyes", "fan"):
            out = dict(cmd)
            if isinstance(arg, dict):
                lvl = float(arg.get("level", 0.35))
                if arg.get("mode", "solid") not in LED_MODES:
                    return Decision(False, "Unknown lighting mode.")
                out["arg"] = dict(arg, level=max(0.0, min(1.0, lvl)))
            elif isinstance(arg, (int, float)):
                out["arg"] = max(0.0, min(1.0, float(arg)))
            else:
                return Decision(False, "Bad lighting/fan argument.")
            return Decision(True, "", out)

        if moving and arg != "stop":
            self._last_cmd[(node, name)] = now
        return Decision(True, "", dict(cmd))
