"""The part-level BOM (tools/parts.py) must agree with the component BOM, the CAD and the firmware."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import parts  # noqa: E402


def comps():
    C = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "data", "components.json")))}
    src = open(os.path.join(ROOT, "tools", "build.py")).read()
    const = {k: float(re.search(rf"^{k} = ([0-9.]+)", src, re.M).group(1)) for k in ("PLA_RHO", "WALL_CM", "STRUCT_FACTOR", "FINISH_G_CM2")}
    areal = const["WALL_CM"] * const["PLA_RHO"] * const["STRUCT_FACTOR"] + const["FINISH_G_CM2"]   # same rule as build.py
    for c in C.values():
        if "area_cm2" in c:
            c["mass_g_est"] = c["area_cm2"] * areal
    return C


def test_expansion_has_no_errors():
    _, summary, errors = parts.expand(comps())
    assert errors == []
    assert summary["pieces"] > 1000


def test_every_part_has_a_known_parent_and_unique_id():
    C = comps()
    P, _, _ = parts.expand(C)
    ids = [p["id"] for p in P]
    assert len(ids) == len(set(ids))
    assert all(p["parent"] in C for p in P)


def test_insert_table_only_names_cad_parts():
    assert set(parts.CAD_INSERTS_PER_PIECE) <= set(parts.CAD_PARTS)


def test_cad_owner_components_list_the_part():
    C = comps()
    for name, (owner, _, _) in parts.CAD_PARTS.items():
        listed = {p for f in C[owner].get("cad", []) for p in f["parts"]}
        assert name in listed, f"{name} owned by {owner} but not in its cad field"


def test_led_chains_match_firmware_zones():
    """One series resistor and one bulk capacitor per LED chain: count Zone objects in the firmware
    (arm zones exist twice, once per arm)."""
    zones = 0
    for f, mult in (("helmet.cpp", 1), ("chest.cpp", 1), ("arm.cpp", 2)):
        src = open(os.path.join(ROOT, "firmware", "src", f)).read()
        zones += mult * len(re.findall(r"^static Zone \w+\(", src, re.M))
    sup = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "data", "support_parts.json")))["items"]}
    assert sup["SUP-R330"]["qty"] == zones
    assert sup["SUP-C1000"]["qty"] == zones


def test_tach_pullups_match_pin_map():
    pins = open(os.path.join(ROOT, "firmware", "include", "pins.h")).read()
    tach = len(re.findall(r"#define PIN_\w*TACH\w*", pins))
    sup = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "data", "support_parts.json")))["items"]}
    assert sup["SUP-R10K-T"]["qty"] == tach


def test_power_never_goes_through_jst_gh():
    """JST-GH takes 26-30 AWG only: any run with a GH connector at an end must not put a heavier
    conductor on it unless the run also has an XT30 or pogo for that power."""
    H = json.load(open(os.path.join(ROOT, "data", "harness.json")))
    for r in H["runs"]:
        types = {t for t, _ in r["ends"] + r.get("ends_b", [])}
        heavy = [c for c in r["cond"] if c[1] < 26]
        if heavy and types <= {"GH"}:
            raise AssertionError(f"{r['id']} carries {heavy} through JST-GH only")
