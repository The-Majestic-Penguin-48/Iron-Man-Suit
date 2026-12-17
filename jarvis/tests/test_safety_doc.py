"""SAFETY.md section 4 is the single list of thresholds: it must match the code that enforces them."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(*p):
    return open(os.path.join(ROOT, *p), encoding="utf-8").read()


def table():
    doc = read("docs", "SAFETY.md")
    sec = doc.split("## 4.")[1].split("\n## ")[0]
    rows = {}
    for line in sec.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] not in ("Parameter", "---"):
            rows[cells[0]] = cells[1]
    return rows


def nums(text):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]


def fw_const(path, name):
    return int(re.search(name + r"\s*=\s*(\d+)", read(*path)).group(1))


def test_safety_table_matches_code(cfg):
    t, s, a = table(), cfg["safety"], cfg["assistant"]
    assert nums(t["Helmet CO2 warning"])[0] == s["co2_warn_ppm"]
    assert nums(t["Helmet CO2 auto-open"])[0] == s["co2_open_ppm"]
    assert nums(t["Helmet fan stopped (closed or part-closed)"])[0] == s["fan_min_rpm"]
    assert nums(t["Suit interior temperature warning / alarm"])[:2] == [s["suit_temp_warn_c"], s["suit_temp_alarm_c"]]
    assert nums(t["Heat index alarm"])[0] == s["heat_index_alarm_c"]
    assert nums(t["Battery warning / auto-open"])[:2] == [s["battery_warn_pct"], s["battery_open_pct"]]
    assert nums(t["Session reminder"])[0] == a["session_limit_min"]
    assert nums(t["In-helmet volume"])[0] == a["max_in_helmet_volume"]
    assert nums(t["HUD clear centre"])[0] == cfg["hud"]["clear_centre_deg"]
    assert nums(t["Faceplate torque limit"])[0] * 10 == fw_const(("firmware", "src", "helmet.cpp"), "TORQUE_LIMIT_PERMILLE")
    assert nums(t["Faceplate stall reverse"])[:2] == [fw_const(("firmware", "include", "face_logic.h"), "STALL_LOAD_PERMILLE") / 10,
                                                     fw_const(("firmware", "include", "face_logic.h"), "STALL_MS")]
    assert nums(t["Shoulder-pod torque limit"])[0] * 10 == fw_const(("firmware", "src", "chest.cpp"), "POD_TORQUE_PERMILLE")
    assert nums(t["Shoulder-pod stall stop"])[0] * 10 == fw_const(("firmware", "src", "chest.cpp"), "POD_STALL_PERMILLE")
    leds = read("firmware", "include", "leds.h")
    assert nums(t["LED brightness cap (all zones)"])[0] == int(re.search(r"#define LED_MAX_BRIGHTNESS (\d+)", leds).group(1))
    eyes = re.search(r"static Zone eyes\(([^;]*)\);", read("firmware", "src", "helmet.cpp")).group(1)
    assert nums(t["Eye LED brightness cap (outward-facing, baffled)"])[0] == int(eyes.split(",")[-1])


def test_min_fan_duty_matches_intents():
    from jarvis.intents import Intent, to_commands
    floor = nums(table()["Minimum fan duty"])[0] / 100
    assert to_commands(Intent("fan_level", {"level": 0}))[0]["arg"] == floor
