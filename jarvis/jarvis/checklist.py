"""Guided pre-wear checklist ("JARVIS, preflight"), SAFETY.md section 14.

JARVIS reads each item aloud. Automatic items are checked from telemetry; manual items need the
wearer or buddy to answer "check" (or "fail"). The E-stop item asks for a real press and release
and waits to see the hub report both. Any failure aborts the checklist: it never skips an item.
Only when every item passes does the session timer restart from zero.

Safety commands ("emergency", "stop", "open faceplate") are never captured by the checklist:
the assistant handles them first.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

YES = re.compile(r"^(check|checked|done|confirmed?|yes|ok(ay)?|good|pass(ed)?|affirmative)\b")
NO = re.compile(r"^(fail(ed)?|no|negative|problem|not ok(ay)?)\b")
CANCEL = re.compile(r"\b(cancel|abort|quit|exit)\b.*\b(checklist|pre ?flight)\b|^(cancel|abort)$")

ESTOP_TIMEOUT_S = 30.0

ITEMS = [
    ("batteries", "manual", "Batteries: no swelling, damage or heat, cables seated, banks charged. Say check, or fail."),
    ("selftest", "auto", "Running the self test."),
    ("estop_press", "estop_on", "Press the emergency stop now."),
    ("estop_release", "estop_off", "Emergency stop seen. Release it."),
    ("release", "manual", "Pull the faceplate manual release: it must move freely and the dowel must snap back in. Say check, or fail."),
    ("buddy", "manual", "Buddy: briefed on the emergency procedure, phone charged, dashboard open. Say check, or fail."),
    ("room", "manual", "Room is cool, water is ready, exits are clear. Say check, or fail."),
]


@dataclass
class Preflight:
    asst: object
    i: int = 0
    active: bool = False
    result: str = "not run"          # not run | running | PASS | FAIL: ...
    _since: float = 0.0
    log: list = field(default_factory=list)

    # -------------------------------------------------------------- control
    def start(self) -> str:
        self.i, self.active, self.result, self.log = 0, True, "running", []
        if self.asst.state.estop:
            return self._fail("estop", "the emergency stop is already pressed. Release it before starting")
        self.asst.say("Preflight checklist. I will read each item; answer check or fail. Say cancel checklist to stop.")
        return self._enter()

    def cancel(self) -> str:
        self.active, self.result = False, "cancelled"
        self.asst.say("Checklist cancelled. Not cleared to suit up.")
        return "cancelled"

    @property
    def item(self):
        return ITEMS[self.i] if self.active and self.i < len(ITEMS) else None

    def status(self) -> str:
        if self.active and self.item:
            return f"running: {self.i + 1}/{len(ITEMS)} {self.item[0]}"
        return self.result

    # -------------------------------------------------------------- inputs
    def reply(self, text: str) -> str:
        t = " ".join(text.lower().replace(",", " ").replace(".", " ").split())
        t = re.sub(r"^(hey |ok |okay )?(jarvis|computer)\s*", "", t)
        if CANCEL.search(t):
            return self.cancel()
        name, kind, prompt = self.item
        if kind != "manual":
            self.asst.say("Waiting for the hardware. " + prompt)
            return "waiting"
        if NO.match(t):
            return self._fail(name, "reported by the crew")
        if YES.match(t):
            self.log.append((name, True, "confirmed"))
            return self._next()
        self.asst.say("Please answer check or fail. " + prompt)
        return "repeat"

    def tick(self):
        if not self.active or self.item is None:
            return
        name, kind, _ = self.item
        now = self.asst.clock()
        if kind == "estop_on" and self.asst.state.estop:
            self.log.append((name, True, "seen"))
            self._next()
        elif kind == "estop_off" and not self.asst.state.estop:
            self.log.append((name, True, "seen"))
            self._next()
        elif kind in ("estop_on", "estop_off") and now - self._since > ESTOP_TIMEOUT_S:
            what = "press" if kind == "estop_on" else "release"
            self._fail(name, f"no E-stop {what} seen in {ESTOP_TIMEOUT_S:.0f} seconds. Check the E-stop wiring (T-PWR-1)")

    # -------------------------------------------------------------- internals
    def _enter(self) -> str:
        name, kind, prompt = self.item
        self._since = self.asst.clock()
        self.asst.say(prompt)
        if kind == "auto":
            from .selftest import evaluate
            bad = [r for r in evaluate(self.asst) if not r[1]]
            if bad:
                return self._fail(name, "; ".join(f"{r[0]} ({r[2]})" for r in bad))
            self.log.append((name, True, "all checks passed"))
            return self._next()
        return name

    def _next(self) -> str:
        self.i += 1
        if self.i >= len(ITEMS):
            self.active, self.result = False, "PASS"
            self.asst.safety.session_start = self.asst.clock()
            lim = self.asst.cfg["assistant"].get("session_limit_min")
            self.asst.say(f"Preflight complete. Session timer started{f': {lim} minutes' if lim else ''}. "
                          "Faceplate closing still needs the hold button.")
            return "PASS"
        return self._enter()

    def _fail(self, name: str, why: str) -> str:
        self.log.append((name, False, why))
        self.active, self.result = False, f"FAIL: {name}"
        self.asst.say(f"Checklist failed at {name}: {why}. Not cleared to suit up.", urgent=True)
        return "FAIL"
