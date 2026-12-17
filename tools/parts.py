"""Part-level expansion of the BOM: every printed piece, fastener, magnet, wire run, connector, crimp
contact and small electronic part, derived from

  data/segmentation.json   armor panels and how each one attaches
  cad/stl/*.stl            the CAD-modelled printed parts (mass from the mesh volume)
  data/harness.json        wire runs, conductors and connectors
  data/support_parts.json  resistors, capacitors, ferrules

Called by tools/build.py. Every number that is a rule rather than a measurement is named here,
so it can be changed in one place. Nothing in this file adds a part that the design does not use.
"""
import json, os, re
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLA_DENSITY = 1.24          # g/cm3 (PLA/PETG are 1.24-1.27)
FILL_FRACTION = 0.45        # printed mass / solid mass for small functional parts (walls + 15-40 % infill) - estimate
PRINT_G_PER_H = 45          # same rate as the schedule in build.py
ELASTIC_ROUND_CM = 50       # elastic and hook-and-loop are bought by the half metre
WIRE_SPARE = 1.15           # +15 % for strip, loops and mistakes

# CAD part -> (owner component, pieces for the whole suit, material). Mirrors cad/README.md's table;
# tests check that every STL in cad/stl appears here.
CAD_PARTS = {
    "face_hinge_boss": ("ACT-005", 2, "PETG"), "face_arm_hub": ("ACT-005", 2, "PETG"),
    "face_horn_adapter": ("ACT-001", 2, "PETG"), "face_servo_cradle": ("ACT-001", 2, "PETG"),
    "face_detent_block": ("ACT-004", 2, "PETG"), "face_pull_tab": ("ACT-004", 2, "PETG"),
    "fan_helmet": ("CLG-002", 4, "PETG"), "fan_back": ("CLG-003", 2, "PETG"),
    "reactor_body": ("LGT-001", 1, "PETG/ASA"), "reactor_diffuser": ("LGT-001", 1, "white PETG"),
    "reactor_retainer": ("LGT-001", 1, "PETG"),
    "palm_bezel": ("LGT-003", 2, "PETG"), "palm_cap": ("LGT-003", 2, "PETG"),
    "umbilical_base": ("HLM-004", 1, "PETG"), "umbilical_lid": ("HLM-004", 1, "PETG"),
    "hud_brow_bar": ("HUD-004", 1, "PETG"), "hud_stalk": ("HUD-004", 1, "PETG"),
    "hud_pad": ("HUD-004", 1, "TPU 95A"), "cable_clip": ("HUD-004", 4, "PETG"),
    "eye_led_channel": ("HLM-003", 2, "black PETG"),
    "shoulder_pod": ("DEC-001", 2, "PLA+"), "shoulder_pod_base": ("ACT-003", 2, "PETG"),
    "emitter_body": ("DEC-002", 2, "PLA+"), "emitter_diffuser": ("DEC-002", 2, "white PETG"),
    "back_flap": ("DEC-004", 2, "PLA+"),
    "back_plate_lower": ("STR-004", 1, "PETG/ASA"), "back_plate_upper": ("STR-004", 1, "PETG/ASA"),
    "back_retention_bar": ("STR-004", 4, "PETG/ASA"), "back_splice": ("STR-004", 3, "PETG/ASA"),
}

# attachment code -> list of (part key, name, pieces per unit, bought in which BOM line)
ATTACH = {
    "b": [("insert", "M3 brass heat-set insert", 1, "HDW-002"), ("shcs8", "M3 x 8 socket-head screw (stainless)", 1, "HDW-001")],
    "m": [("magnet", "Neodymium magnet 12 x 3 mm (one pair per closure)", 2, "STR-009")],
    "r": [("chicago", "Chicago screw set, 5 mm post (pivot / strap rivet)", 1, "HDW-007")],
    "k": [("key", "Printed splice key (glued across a seam)", 1, "FAB-001")],
    "s": [("ladder", "Ladder lock / strap anchor (25 mm webbing)", 1, "STR-005")],
}
LENGTH_ATTACH = {"e": ("elastic", "Elastic band 25 mm (cm)", "STR-006"), "h": ("hookloop", "Hook-and-loop 25 mm (cm)", "STR-006")}


# filament families and the BOM line that buys each
FILAMENT = {"PLA+": "FAB-001", "PETG": "FAB-002", "TPU": "FAB-007"}
FILAMENT_ALLOWANCE = 1.4    # supports, brims, failed prints, test pieces (same 40 % as the armor calc)


def norm_material(text):
    """Armor panels are PLA+ unless their name says PETG or TPU; CAD materials are mapped to a family
    (PETG/ASA -> PETG, coloured PETG -> PETG, TPU 95A -> TPU)."""
    t = text.upper()
    if "TPU" in t:
        return "TPU"
    if "PETG" in t or "ASA" in t:
        return "PETG"
    return "PLA+"


def _stl_volume_cm3(path):
    data = open(path, "rb").read()
    v = [tuple(map(float, m.groups())) for m in re.finditer(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)]
    vol = 0.0
    for i in range(0, len(v) - 2, 3):
        a, b, c = v[i], v[i + 1], v[i + 2]
        vol += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
    return abs(vol) / 1000.0


def expand(C):
    """C: id -> component dict (after build.py has added mass_g_est). Returns (parts, summary, errors)."""
    seg = json.load(open(os.path.join(ROOT, "data", "segmentation.json")))
    har = json.load(open(os.path.join(ROOT, "data", "harness.json")))
    sup = json.load(open(os.path.join(ROOT, "data", "support_parts.json")))
    parts, errors = [], []
    hw = defaultdict(lambda: defaultdict(int))     # (bom line) -> part key -> count, for the coverage check
    hw_names = {}

    def add(**p):
        p.setdefault("unit", "pcs")
        parts.append(p)
        return p

    # ---- 1. armor panels and their fasteners
    for cid, s in seg.items():
        if cid not in C:
            errors.append(f"segmentation: unknown component {cid}")
            continue
        c = C[cid]
        wsum = sum(p[2] for p in s["panels"])
        m_unit = c.get("mass_g_est", 0)
        for code, name, w, att in s["panels"]:
            mass = m_unit * w / wsum
            add(id=f"{cid}.{code}", parent=cid, name=name, kind="printed", qty=c["qty"], material=norm_material(name),
                mass_g=round(mass, 1), print_h=round(mass / PRINT_G_PER_H, 2), group="Armor panels",
                attach=" ".join(f"{k}{v}" for k, v in att.items()))
            for k, v in att.items():
                if k in ATTACH:
                    for key, nm, per, bom in ATTACH[k]:
                        hw[bom][key] += v * per * c["qty"]; hw_names[key] = nm
                        hw[(cid, bom, key)]["n"] += v * per * c["qty"]
                elif k in LENGTH_ATTACH:
                    key, nm, bom = LENGTH_ATTACH[k]
                    hw[bom][key] += v * c["qty"]; hw_names[key] = nm
                    hw[(cid, bom, key)]["n"] += v * c["qty"]
    # one aggregated fastener line per armor component and fastener type
    for k in [k for k in hw if isinstance(k, tuple)]:
        cid, bom, key = k
        n = hw[k]["n"]
        unit = "cm" if key in ("elastic", "hookloop") else "pcs"
        add(id=f"{cid}.HW-{key}", parent=cid, name=hw_names[key], kind="fastener" if unit == "pcs" else "textile",
            qty=n, unit=unit, bought_in=bom, group="Armor fastening")
    for k in [k for k in hw if isinstance(k, tuple)]:
        del hw[k]

    # ---- 2. CAD-modelled printed parts
    stl_dir = os.path.join(ROOT, "cad", "stl")
    for name, (owner, n, mat) in CAD_PARTS.items():
        path = os.path.join(stl_dir, name + ".stl")
        if not os.path.exists(path):
            errors.append(f"CAD part {name}: {path} missing")
            continue
        vol = _stl_volume_cm3(path)
        mass = vol * PLA_DENSITY * FILL_FRACTION
        add(id=f"{owner}.CAD-{name}", parent=owner, name=f"{name} (cad/stl/{name}.stl)", kind="printed", qty=n, material=norm_material(mat),
            mass_g=round(mass, 1), print_h=round(mass / PRINT_G_PER_H, 2), group="CAD printed parts", solid_cm3=round(vol, 1))
    for f in sorted(os.listdir(stl_dir)):
        if f.endswith(".stl") and f[:-4] not in CAD_PARTS:
            errors.append(f"cad/stl/{f} is not listed in tools/parts.py CAD_PARTS")

    # ---- 3. harness: wire per conductor, connectors, crimps, heat-shrink
    conn = har["connectors"]
    wire_by_awg = defaultdict(float)
    crimps = defaultdict(int)
    shrink = 0
    for r in har["runs"]:
        if r["parent"] not in C:
            errors.append(f"harness {r['id']}: unknown parent {r['parent']}")
        n_run = r.get("count", 1)
        for ci, (sig, awg, tp) in enumerate(r["cond"], 1):
            L = r["len_m"] * WIRE_SPARE * n_run
            wire_by_awg[awg] += L
            add(id=f"{r['parent']}.{r['id']}-c{ci:02d}", parent=r["parent"],
                name=f"{r['name']}: wire '{sig}' {awg} AWG" + (f" (twisted pair {tp})" if tp else ""),
                kind="wire", qty=round(L, 2), unit="m", group="Harness", run=r["id"], bought_in="PWR-010" if awg <= 22 else "CMP-006")
        for side, ends in (("A", r["ends"]), ("B", r.get("ends_b", [])), ("inline", r.get("inline", []))):
            for ei, (typ, k) in enumerate(ends, 1):
                spec = conn[typ]
                pairs = 2 if side == "inline" else 1      # an inline disconnect is a plug and a socket
                if typ in ("XT30",):
                    add(id=f"{r['parent']}.{r['id']}-{side}{ei}-XT30", parent=r["parent"], name=f"{r['name']}: XT30 pair ({side})",
                        kind="connector", qty=k * n_run, group="Harness", run=r["id"], bought_in="PWR-011")
                    shrink += 2 * k * n_run
                elif typ in ("GH", "PH"):
                    add(id=f"{r['parent']}.{r['id']}-{side}{ei}-{typ}{k}", parent=r["parent"], name=f"{r['name']}: {spec['name']} {k}-pin ({side})",
                        kind="connector", qty=pairs * n_run, group="Harness", run=r["id"], bought_in="HDW-004")
                    crimps[spec["crimp"]] += k * pairs * n_run
                elif typ == "SOLDER":
                    shrink += len(r["cond"]) * n_run
                elif typ in ("POGO8", "FAN4", "SPK"):
                    add(id=f"{r['parent']}.{r['id']}-{side}{ei}-{typ}", parent=r["parent"], name=f"{r['name']}: {spec['name']} ({side})",
                        kind="connector", qty=k * n_run, group="Harness", run=r["id"], bought_in=r["parent"])
    for nm, n in crimps.items():
        add(id=f"HDW-004.crimp-{nm.split()[0]}-{nm.split()[1]}", parent="HDW-004", name=nm, kind="crimp", qty=n, group="Harness", bought_in="HDW-004")
    for cid, n, why in har["qt_cables"]:
        add(id=f"{cid}.QT", parent=cid, name=f"STEMMA QT / Qwiic cable - {why}", kind="cable", qty=n, group="Harness", bought_in=cid)
    # ---- 4. support parts
    for s_ in sup["items"]:
        q = s_["qty"] if s_["qty"] is not None else shrink
        add(id=s_["id"], parent=s_["parent"], name=s_["name"], kind="passive" if s_["id"].startswith(("SUP-R", "SUP-C")) else "consumable",
            qty=q, group="Support electronics", note=s_["why"], bought_in="SUP")

    # ---- coverage checks: what the armor needs vs what the BOM buys
    need_mag = hw["STR-009"]["magnet"]
    if need_mag > C["STR-009"]["qty"]:
        errors.append(f"armor needs {need_mag} magnets but STR-009 buys {C['STR-009']['qty']}")
    need_ins = hw["HDW-002"]["insert"] + _cad_inserts()
    if need_ins > 200 * C["HDW-002"]["qty"]:
        errors.append(f"design needs {need_ins} heat-set inserts but HDW-002 buys {200 * C['HDW-002']['qty']}")
    if hw["HDW-007"]["chicago"] and "HDW-007" not in C:
        errors.append(f"armor needs {hw['HDW-007']['chicago']} Chicago screws but there is no HDW-007 line")
    elastic_m = hw["STR-006"]["elastic"] / 100
    hook_m = hw["STR-006"]["hookloop"] / 100

    fil = defaultdict(float)
    for p in parts:
        if p["kind"] == "printed":
            fil[p["material"]] += p["qty"] * p.get("mass_g", 0) / 1000
    for mat, kg in fil.items():
        bom = FILAMENT[mat]
        need = kg * FILAMENT_ALLOWANCE
        if bom not in C:
            errors.append(f"{kg:.2f} kg of {mat} printed but no {bom} line buys it")
        elif need > C[bom]["qty"] * C[bom].get("kg_per_unit", 1):
            errors.append(f"{mat}: {need:.1f} kg needed (incl. x{FILAMENT_ALLOWANCE}) but {bom} buys {C[bom]['qty'] * C[bom].get('kg_per_unit', 1)} kg")
    pieces = sum(p["qty"] for p in parts if p.get("unit", "pcs") == "pcs")
    summary = dict(
        lines=len(parts), pieces=int(pieces),
        printed=sum(p["qty"] for p in parts if p["kind"] == "printed"),
        printed_mass_kg=round(sum(p["qty"] * p.get("mass_g", 0) for p in parts if p["kind"] == "printed") / 1000, 2),
        inserts=need_ins, screws=hw["HDW-001"]["shcs8"], magnets=need_mag, chicago=hw["HDW-007"]["chicago"],
        keys=hw["FAB-001"]["key"], ladder=hw["STR-005"]["ladder"], elastic_m=round(elastic_m, 1), hookloop_m=round(hook_m, 1),
        wire_m={str(k): round(v, 1) for k, v in sorted(wire_by_awg.items())}, crimps=dict(crimps), heatshrink=shrink,
        runs=len(har["runs"]), filament_kg={k: round(v, 2) for k, v in fil.items()},
    )
    return parts, summary, errors


def _cad_inserts():
    return sum(n * CAD_PARTS[k][1] for k, n in CAD_INSERTS_PER_PIECE.items())


# M3 heat-set inserts per printed piece, measured by rendering every part with an echo inside
# insert_hole() (lib/common.scad). Re-measure when a .scad file changes; a test re-checks it when
# openscad is available.
CAD_INSERTS_PER_PIECE = {
    "face_pull_tab": 1, "fan_helmet": 4, "fan_back": 4, "umbilical_base": 2,
    "back_plate_lower": 46, "back_plate_upper": 12, "hud_stalk": 2, "back_flap": 2, "emitter_body": 2,
}
