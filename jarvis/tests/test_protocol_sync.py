"""Keeps the Python side in step with firmware/include/protocol.h."""
import os
import re

from jarvis.safety import ALLOWED, LED_MODES
from jarvis.state import NODES

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
H = open(os.path.join(ROOT, "firmware", "include", "protocol.h"), encoding="utf-8").read()


def arr(name):
    m = re.search(name + r"\[\] = \{([^}]*)\}", H)
    return re.findall(r'"([^"]*)"', m.group(1))


def const(name):
    return int(re.search(name + r"\s*=\s*(\d+)", H).group(1))


def test_node_names():
    assert tuple(arr("NODE_NAMES")) == NODES


def test_led_modes():
    assert set(arr("LED_MODE_NAMES")) == LED_MODES


def test_face_states_cover_python_usage():
    assert {"OPEN", "CLOSED", "OPENING", "CLOSING", "STOPPED", "LIMP"} <= set(arr("FACE_NAMES"))


def test_thresholds_match_config(cfg):
    s = cfg["safety"]
    assert const("CO2_OPEN_PPM") == s["co2_open_ppm"]
    assert const("CO2_CLOSE_BLOCK_PPM") == s["co2_warn_ppm"]
    assert const("FAN_MIN_RPM") == s["fan_min_rpm"]


def test_allowed_targets_exist_in_firmware():
    names = set(arr("NODE_NAMES")) | {"ALL"}
    assert {n for n, _ in ALLOWED} <= names


def test_events_handled_by_assistant_exist():
    evts = set(arr("EVT_NAMES"))
    assert {"face_stalled", "face_manual_release", "estop", "fall"} <= evts
