"""Deterministic command grammar.

Anything that changes the suit's physical state is recognised here, by fixed patterns, and
never by the LLM. The LLM only answers questions (read-only). An utterance that matches
no pattern is passed to the LLM as a question.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

WORD_NUM = {"zero": 0, "ten": 10, "twenty": 20, "twenty five": 25, "thirty": 30, "forty": 40, "fifty": 50,
            "sixty": 60, "seventy": 70, "seventy five": 75, "eighty": 80, "ninety": 90, "hundred": 100,
            "one hundred": 100, "full": 100, "half": 50, "max": 100, "maximum": 100, "minimum": 10}


@dataclass(frozen=True)
class Intent:
    name: str
    slots: dict = field(default_factory=dict)
    text: str = ""


def _num(s: str) -> int | None:
    s = s.strip().lower().replace("%", "").replace("percent", "").replace("per cent", "").strip()
    if s.isdigit():
        return int(s)
    return WORD_NUM.get(s)


_ZONE = r"(?P<zone>reactor|chest|arc|eyes?|arms?|gauntlets?|left arm|right arm|all|suit)?"
PATTERNS: list[tuple[str, str]] = [
    ("emergency", r"\b(emergency|mayday|get me out|help me|open everything)\b"),
    ("face_open", r"\b(open|raise|lift)\b.*\b(face ?plate|mask|visor|helmet)\b|\b(face ?plate|mask|visor)\b.*\b(up|open)\b"),
    ("face_close", r"\b(close|lower|shut)\b.*\b(face ?plate|mask|visor|helmet)\b|\b(face ?plate|mask|visor)\b.*\b(down|close[d]?)\b"),
    ("stop", r"^(stop|halt|freeze|cancel)\b|\bstop (moving|that|everything)\b"),
    ("preflight", r"\b(pre ?flight|pre-wear|checklist)\b"),
    ("pods_up", r"\b(deploy|raise|open|extend)\b.*\b(pods?|shoulders?)\b"),
    ("pods_down", r"\b(retract|lower|close|stow)\b.*\b(pods?|shoulders?)\b"),
    ("repulsor", r"\b(repulsor|hand light|palm light)s?\b(?!.*\boff\b)"),
    ("lights_off", r"\b(lights?|leds?|glow|reactor|eyes)\b.*\boff\b|\b(turn|switch) off\b.*\b(lights?|leds?|reactor|eyes)\b|\b(go dark|stealth mode)\b"),
    ("lights_level", r"\b(lights?|leds?|brightness|reactor|eyes)\b.*\b(to|at)\s+(?P<level>\d{1,3}|[a-z ]+?)\s*(%|percent|per cent)?$"),
    ("lights_on", r"\b(lights?|leds?|reactor|eyes)\b.*\bon\b|\b(turn|switch) on\b.*\b(lights?|leds?|reactor|eyes)\b"),
    ("fan_max", r"\b(fans?|ventilation|airflow)\b.*\b(max|full|maximum|boost)\b|\bi'?m (hot|overheating)\b"),
    ("fan_level", r"\b(fans?|ventilation|airflow)\b.*\b(to|at)\s+(?P<level>\d{1,3}|[a-z ]+?)\s*(%|percent|per cent)?$"),
    ("battery", r"\b(battery|batteries|power level|charge|how long (do i|can i) (have|last|run))\b"),
    ("selftest", r"\b(self ?test|run diagnostics)\b"),
    ("status", r"\b(status|report|diagnostics?|systems? check|how (are|is) (we|the suit) doing)\b"),
    ("co2", r"\b(co2|carbon dioxide|air quality)\b"),
    ("temperature", r"\b(temperature|how hot|how warm|heat)\b"),
    ("look", r"\b(what am i looking at|what do you see|what'?s (in front of me|ahead)|identify|scan)\b"),
    ("time", r"\bwhat time\b|\btime is it\b"),
    ("hud_toggle", r"\b(hud|display|overlay)\b.*\b(off|on|hide|show)\b"),
]
_COMPILED = [(n, re.compile(p, re.I)) for n, p in PATTERNS]


def parse(text: str) -> Intent:
    t = " ".join(text.lower().replace(",", " ").replace(".", " ").replace("?", " ").split())
    t = re.sub(r"^(hey |ok |okay )?(jarvis|computer)\s*", "", t)
    t = re.sub(r"^(please |can you |could you |would you )+", "", t).strip()
    for name, rx in _COMPILED:
        m = rx.search(t)
        if not m:
            continue
        slots: dict = {}
        if "level" in rx.groupindex and m.group("level"):
            n = _num(m.group("level"))
            if n is None:
                continue
            slots["level"] = max(0, min(100, n))
        if name in ("lights_level", "lights_off", "lights_on", "repulsor"):
            slots["zone"] = _zone_of(t)
        if name == "hud_toggle":
            slots["on"] = bool(re.search(r"\b(on|show)\b", t))
        if name == "repulsor":
            slots["side"] = "left" if "left" in t else "right" if "right" in t else "both"
        return Intent(name, slots, text)
    return Intent("question", {}, text)


def _zone_of(t: str) -> str:
    if re.search(r"\b(reactor|chest|arc)\b", t):
        return "reactor"
    if re.search(r"\beyes?\b", t):
        return "eyes"
    if re.search(r"\b(left)\b", t):
        return "arm_l"
    if re.search(r"\b(right)\b", t):
        return "arm_r"
    if re.search(r"\b(arms?|gauntlets?|hands?|repulsors?)\b", t):
        return "arms"
    return "all"


ZONE_NODES = {"reactor": [("CHEST", "led")], "eyes": [("HELMET", "eyes")],
              "arm_l": [("ARM_L", "led")], "arm_r": [("ARM_R", "led")],
              "arms": [("ARM_L", "led"), ("ARM_R", "led")], "all": [("ALL", "led")]}


def to_commands(intent: Intent) -> list[dict]:
    """Map an action intent to hub commands (still to be authorised by SafetySupervisor)."""
    n, s = intent.name, intent.slots
    if n == "face_open" or n == "emergency":
        cmds = [{"node": "HELMET", "cmd": "face", "arg": "open"}]
        if n == "emergency":
            cmds += [{"node": "CHEST", "cmd": "pods", "arg": "down"},
                     {"node": "ALL", "cmd": "led", "arg": {"mode": "alert", "level": 0.3}},
                     {"node": "HELMET", "cmd": "fan", "arg": 1.0}]
        return cmds
    if n == "face_close":
        return [{"node": "HELMET", "cmd": "face", "arg": "close"}]
    if n == "stop":
        return [{"node": "HELMET", "cmd": "face", "arg": "stop"}, {"node": "CHEST", "cmd": "pods", "arg": "stop"}]
    if n == "pods_up":
        return [{"node": "CHEST", "cmd": "pods", "arg": "up"}]
    if n == "pods_down":
        return [{"node": "CHEST", "cmd": "pods", "arg": "down"}]
    if n in ("lights_level", "lights_off", "lights_on"):
        level = 0.0 if n == "lights_off" else (s.get("level", 35) / 100.0 if n == "lights_level" else 0.35)
        mode = "off" if level == 0 else "solid" if s.get("zone") == "eyes" else "idle"
        return [{"node": node, "cmd": cmd, "arg": {"mode": mode, "level": level}} for node, cmd in ZONE_NODES[s.get("zone", "all")]]
    if n == "repulsor":
        sides = {"left": ["ARM_L"], "right": ["ARM_R"], "both": ["ARM_L", "ARM_R"]}[s.get("side", "both")]
        # Light-only effect: a 1.5 s brightening of the palm ring. Nothing is emitted or launched.
        return [{"node": node, "cmd": "led", "arg": {"mode": "repulsor", "level": 0.6}} for node in sides]
    if n == "fan_max":
        return [{"node": "HELMET", "cmd": "fan", "arg": 1.0}]
    if n == "fan_level":
        return [{"node": "HELMET", "cmd": "fan", "arg": max(0.3, s.get("level", 60) / 100.0)}]  # never below 30 %
    return []


ACTION_INTENTS = {"face_open", "face_close", "stop", "pods_up", "pods_down", "lights_level", "lights_off",
                  "lights_on", "repulsor", "fan_max", "fan_level", "emergency"}
