"""Orchestrator: hub telemetry -> state/energy -> safety -> HUD; speech -> intents -> commands."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from . import intents
from .energy import EnergyTracker
from .hub import HubLink
from .safety import CRIT, SafetySupervisor
from .state import SuitState
from .vision import describe


@dataclass
class Assistant:
    cfg: dict
    hub: HubLink
    voice: object
    brain: object
    detector: object = None
    hud_model: object = None
    hud: object = None
    clock: object = time.monotonic
    state: SuitState = None
    energy: EnergyTracker = None
    safety: SafetySupervisor = None
    _announced: dict = field(default_factory=dict)
    _last_ping: float = 0.0
    dashboard: object = None
    _last_pub: float = 0.0
    log: list = field(default_factory=list)
    preflight: object = None

    def __post_init__(self):
        self.state = self.state or SuitState(clock=self.clock)
        e = self.cfg["energy"]
        self.energy = self.energy or EnergyTracker(e["bank_wh"], e["usable_fraction"])
        sc = dict(self.cfg["safety"], session_limit_min=self.cfg["assistant"].get("session_limit_min"))
        self.safety = self.safety or SafetySupervisor(sc, self.state, self.energy, clock=self.clock,
                                                      node_timeout_s=self.cfg["hub"]["node_timeout_s"])
        self.title = self.cfg["assistant"]["address_user_as"]
        from .checklist import Preflight
        self.preflight = self.preflight or Preflight(self)

    # ------------------------------------------------------------ helpers
    def say(self, text: str, urgent: bool = False):
        self.log.append(("say", text))
        self.voice.say(text, urgent)

    def send(self, cmd: dict) -> bool:
        d = self.safety.authorize(cmd)
        if not d.allowed:
            self.log.append(("refused", cmd, d.reason))
            self.say(d.reason)
            return False
        self.hub.send({k: v for k, v in d.command.items() if k != "why"})
        self.log.append(("sent", d.command))
        return True

    def snapshot(self) -> str:
        s, alerts = self.state, self.safety.evaluate()[0]
        parts = [f"faceplate {s.faceplate}", self.energy.summary()]
        if (c := s.get("HELMET", "co2")) is not None:
            parts.append(f"helmet CO2 {c:.0f} ppm")
        if (t := s.get("CHEST", "t_int")) is not None:
            parts.append(f"suit interior {t:.1f} C")
        if (t := s.get("CHEST", "t_ext")) is not None:
            parts.append(f"outside {t:.1f} C")
        if alerts:
            parts.append("alerts: " + "; ".join(a.message for a in alerts))
        missing = s.missing_nodes(self.cfg["hub"]["node_timeout_s"])
        parts.append("all nodes online" if not missing else "offline: " + ", ".join(missing))
        return ". ".join(parts)

    # ------------------------------------------------------------ loop pieces
    def tick(self):
        now = self.clock()
        for m in self.hub.poll():
            self.state.update(m)
            if m.get("t") == "tel" and m.get("node") == "HUB" and "rails" in m:
                self.energy.update(m["rails"], now)
            if m.get("t") == "evt":
                self._on_event(m)
        if now - self._last_ping > 0.25:     # keeps the hub's 1 s watchdog satisfied
            self.hub.ping()
            self._last_ping = now
        self.preflight.tick()
        alerts, actions = self.safety.evaluate()
        for a in actions:
            key = ("act", a["cmd"], a.get("arg"), a.get("why"))
            if now - self._announced.get(key, -1e9) > 5:
                self._announced[key] = now
                self.hub.send({k: v for k, v in a.items() if k != "why"})
                self.log.append(("auto", a))
        for a in alerts:
            key = ("alert", a.code)
            repeat = 30 if a.level == CRIT else 300
            if now - self._announced.get(key, -1e9) > repeat:
                self._announced[key] = now
                self.say(a.message, urgent=a.level == CRIT)
        if self.dashboard is not None:
            from .dashboard import snapshot
            for req in self.dashboard.take_requests():
                if req == "emergency":
                    self.log.append(("buddy", req))
                    self.handle("emergency")
            if now - self._last_pub > 0.5:
                self._last_pub = now
                self.dashboard.publish(snapshot(self))
        if self.hud_model is not None:
            dets = self.detector.detect() if self.detector else None
            self.hud_model.update(self.state, self.energy, alerts, dets)
            if self.hud is not None:
                self.hud.draw(self.hud_model)
        return alerts

    def _on_event(self, m: dict):
        e = m.get("evt")
        msgs = {"face_stalled": "The faceplate hit something and stopped. It is opening again.",
                "face_manual_release": "Manual faceplate release used.",
                "estop": "Emergency stop pressed.",
                "fall": "That looked like a fall. Are you all right?",
                "sensor_fail": "A sensor stopped responding. Check the self test.",
                "pod_stalled": "A shoulder pod hit something and stopped."}
        if e == "auto_open":
            why = {"co2": "CO2 was high", "fan": "a fan stopped", "bus_silent": "the helmet lost the bus",
                   "host_lost": "the hub lost contact with me", "sensor": "the CO2 sensor went quiet",
                   "estop": "the emergency stop was pressed"}.get(m.get("why"), "a safety rule fired")
            self.say(f"The helmet opened the faceplate on its own because {why}.", urgent=True)
            return
        if e in msgs:
            self.say(msgs[e], urgent=e in ("face_stalled", "fall", "estop"))

    def handle(self, text: str) -> str:
        it = intents.parse(text)
        self.log.append(("intent", it.name, it.slots))
        n = it.name
        # the checklist captures answers, but never safety commands
        if self.preflight.active and re.search(r"\b(checklist|pre ?flight)\b", text, re.I) and n != "emergency":
            return self.preflight.reply(text)   # e.g. "cancel checklist" (would otherwise parse as stop)
        if self.preflight.active and n not in ("emergency", "stop", "face_open"):
            return self.preflight.reply(text)
        if n == "preflight":
            return self.preflight.start()
        if n in intents.ACTION_INTENTS:
            cmds = intents.to_commands(it)
            results = [self.send(c) for c in cmds]
            if n == "emergency":
                self.say("Emergency: faceplate opening, pods down, fans to full. Stay still if you are hurt.", urgent=True)
                return "emergency"
            if all(results):
                reply = {"face_open": "Opening.", "face_close": "Closing while you hold the button.",
                         "stop": "Stopped.", "pods_up": "Pods up.", "pods_down": "Pods down.",
                         "repulsor": "Repulsor lights.", "fan_max": "Fans to full.",
                         "fan_level": f"Fans to {it.slots.get('level', 60)} percent.",
                         "lights_off": "Lights off.", "lights_on": "Lights on.",
                         "lights_level": f"Lights to {it.slots.get('level')} percent."}.get(n, "Done.")
                self.say(reply)
                return reply
            return "refused"
        if n == "battery":
            s = self.energy.summary()
            r = s[:1].upper() + s[1:] + "."
        elif n == "status":
            alerts = self.safety.evaluate()[0]
            r = (f"All systems nominal, {self.title}. " if not alerts else f"{len(alerts)} alert(s). ") + self.snapshot() + "."
        elif n == "co2":
            c = self.state.get("HELMET", "co2")
            r = f"Helmet CO2 is {c:.0f} ppm." if c is not None else "No CO2 reading yet."
        elif n == "temperature":
            ti, te = self.state.get("CHEST", "t_int"), self.state.get("CHEST", "t_ext")
            r = (f"Inside the suit {ti:.0f} degrees, outside {te:.0f}." if ti is not None and te is not None
                 else "No temperature reading yet.")
        elif n == "time":
            r = time.strftime("It is %H:%M.")
        elif n == "look":
            r = describe(self.detector.detect()) if self.detector else "The camera is not running."
        elif n == "hud_toggle":
            if self.hud_model is not None:
                self.hud_model.visible = it.slots.get("on", True)
            r = "HUD on." if it.slots.get("on") else "HUD off. Critical alerts will still show."
        elif n == "selftest":
            from .selftest import run_checks
            res = run_checks(self)
            bad = [x for x in res if not x[1]]
            r = "Self test passed." if not bad else "Self test: " + "; ".join(f"{x[0]} failed ({x[2]})" for x in bad) + "."
        else:
            r = self.brain.ask(text, self.snapshot())
        self.say(r)
        return r

    def run(self, until=None):
        self.say(f"Online. Good to see you, {self.title}.")
        while until is None or self.clock() < until:
            self.tick()
            line = self.voice.listen(0.05)
            if line == "__eof__":
                break
            if line:
                self.handle(line)
