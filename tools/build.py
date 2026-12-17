#!/usr/bin/env python3
"""
Single build for the whole engineering system.

  data/*.json  (single source of truth)
      |
      +--> validation (IDs, cross references, phases, diagrams)
      +--> docs/BOM.md, bom.csv                (bill of materials, costs, status)
      +--> docs/ASSEMBLY_MANUAL.md             (48-step manual, cross-linked)
      +--> docs/ENGINEERING_CALCS.md           (power, runtime, mass, torque, CO2, bus load ...)
      +--> docs/diagrams/*.svg                 (generated from the same data)
      +--> index.html                          (interactive 3D engineering model, all data inlined)

Run:  python3 tools/build.py          (exit code 1 if validation fails)
"""
import csv, html, json, math, os, re, sys
from collections import defaultdict, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *p: os.path.join(ROOT, *p)
VIEWER_URL = "../index.html"   # relative link used from docs/*.md


def load(name):
    with open(D("data", name), encoding="utf-8") as f:
        return json.load(f)


meta = load("meta.json")
comps = load("components.json")
steps = load("steps.json")
status = load("status.json").get("items", {})

C = OrderedDict((c["id"], c) for c in comps)
S = OrderedDict((s["id"], s) for s in steps)
PH = OrderedDict((p["id"], p) for p in meta["phases"])
SUB = OrderedDict((s["id"], s) for s in meta["subsystems"])

errors, warnings = [], []

# --------------------------------------------------------------------------- validation
seen = set()
for c in comps:
    if c["id"] in seen:
        errors.append(f"duplicate component id {c['id']}")
    seen.add(c["id"])
    if c["subsystem"] not in SUB:
        errors.append(f"{c['id']}: unknown subsystem {c['subsystem']}")
    for r in c.get("connects", []):
        if r not in C:
            errors.append(f"{c['id']}: connects to unknown {r}")
    for k in ("name", "function", "how", "qty", "price_basis", "location"):
        if k not in c:
            errors.append(f"{c['id']}: missing field {k}")
    if c["price_basis"] not in meta["price_basis_legend"]:
        errors.append(f"{c['id']}: bad price_basis {c['price_basis']}")
    el = c.get("electrical")
    if el and el.get("rail") not in ("source", "conv") and el.get("rail") not in [r["id"] for r in meta["rails"]]:
        errors.append(f"{c['id']}: unknown rail {el.get('rail')}")

for i, s in enumerate(steps):
    s["n"] = i + 1
    if s["phase"] not in PH:
        errors.append(f"{s['id']}: unknown phase {s['phase']}")
    for key in ("installs", "uses", "tools"):
        for r in s.get(key, []):
            if r not in C:
                errors.append(f"{s['id']}.{key}: unknown component {r}")
    for r in s.get("requires", []):
        if r not in S:
            errors.append(f"{s['id']}: requires unknown step {r}")
        elif list(S).index(r) >= list(S).index(s["id"]):
            errors.append(f"{s['id']}: requires later step {r}")
    for d in s.get("diagrams", []):
        if d not in meta["diagrams"]:
            errors.append(f"{s['id']}: unknown diagram {d}")

# derive component -> steps
for c in comps:
    c["install_steps"] = [s["id"] for s in steps if c["id"] in s.get("installs", [])]
    c["used_in_steps"] = [s["id"] for s in steps if c["id"] in s.get("uses", []) or c["id"] in s.get("tools", [])]
    if c["install_steps"]:
        first = S[c["install_steps"][0]]
        c["phase"] = first["phase"]
        c["prereq_steps"] = first.get("requires", [])
    else:
        c["phase"] = None
        c["prereq_steps"] = []
    on_suit = c["subsystem"] not in ("TOOLS", "FAB")
    if on_suit and not c["install_steps"]:
        warnings.append(f"{c['id']} ({c['name']}) is never installed by any step")
    if not on_suit and not c["used_in_steps"]:
        warnings.append(f"{c['id']} is never used by any step")
    # reverse connections (make the graph symmetric for the viewer)
for c in comps:
    for r in c.get("connects", []):
        if r in C and c["id"] not in C[r].setdefault("connects", []):
            C[r]["connects"].append(c["id"])

# --------------------------------------------------------------------------- costs
def ext_cost(c):
    if c["price_basis"] in ("fabricated", "owned"):
        return 0.0
    return round(c["qty"] * float(c.get("unit_price", 0) or 0), 2)

for c in comps:
    c["ext_cost"] = ext_cost(c)
    c["status"] = status.get(c["id"], {}).get("status", "planned")

cost_by_sub = OrderedDict((k, 0.0) for k in SUB)
for c in comps:
    cost_by_sub[c["subsystem"]] += c["ext_cost"]
total = sum(cost_by_sub.values())
total_suit = sum(v for k, v in cost_by_sub.items() if k not in ("TOOLS",))
listing_total = sum(c["ext_cost"] for c in comps if c["price_basis"] == "listing")
estimate_total = sum(c["ext_cost"] for c in comps if c["price_basis"] == "estimate")
spent = sum(c["ext_cost"] for c in comps if c["status"] in ("ordered", "received", "installed", "tested"))
SHIPPING_FRACTION = 0.08  # assumption, stated in BOM

# --------------------------------------------------------------------------- engineering calcs
calc = OrderedDict()

# ---- armor mass from surface area
PLA_RHO = 1.24          # g/cm3 (typical PLA datasheet value)
WALL_CM = 0.16          # 4 perimeters x 0.4 mm
STRUCT_FACTOR = 1.15    # bosses, ribs, infill on flanges (+15%, estimate)
FINISH_G_CM2 = 0.045    # XTC-3D + primer + paint (estimate)
AREAL = WALL_CM * PLA_RHO * STRUCT_FACTOR + FINISH_G_CM2
armor_rows = []
for c in comps:
    if "area_cm2" in c:
        m_each = c["area_cm2"] * AREAL
        c["mass_g_est"] = round(m_each)
        armor_rows.append((c["id"], c["name"], c["qty"], c["area_cm2"], m_each, m_each * c["qty"]))
armor_mass = sum(r[5] for r in armor_rows)
filament_kg = sum(r[3] * r[2] * WALL_CM * PLA_RHO * STRUCT_FACTOR for r in armor_rows) / 1000
calc["armor"] = dict(areal=AREAL, rows=armor_rows, total_g=armor_mass, filament_kg=filament_kg)

# ---- other masses (estimates unless the component carries mass_g)
MASS_EST = {  # grams per unit, engineering estimates - weigh real parts and replace
    "STR-001": 300, "STR-002": 1200, "STR-003": 400, "STR-005": 400, "STR-006": 150, "STR-007": 500,
    "STR-008": 150, "STR-009": 3, "PWR-003": 3, "PWR-005": 10, "PWR-006": 10, "PWR-007": 60, "PWR-008": 20,
    "PWR-009": 60, "PWR-010": 300, "PWR-011": 3, "PWR-012": 3, "CMP-002": 8, "CMP-003": 10, "CMP-004": 10,
    "CMP-005": 3, "CMP-006": 250, "HUD-002": 15, "HUD-003": 40, "HUD-004": 20, "HLM-001": 15, "HLM-002": 5,
    "HLM-003": 3, "HLM-004": 120, "HLM-005": 5, "SEN-001": 3, "SEN-002": 3, "SEN-003": 3, "SEN-004": 3,
    "SEN-005": 15, "SEN-006": 2, "SEN-007": 5, "AUD-001": 40, "AUD-002": 25, "AUD-003": 40, "AUD-004": 3,
    "LGT-001": 25, "LGT-002": 25, "LGT-003": 8, "LGT-004": 1, "LGT-005": 30, "LGT-006": 6, "ACT-002": 10,
    "ACT-005": 20, "CLG-001": 2000, "CLG-002": 10, "CLG-003": 10, "CLG-004": 30, "ARM-003": 6,
    "HDW-001": 150, "HDW-002": 200, "HDW-003": 100, "HDW-004": 40, "HDW-006": 10,
}
SEGMENT = {"helmet": "Head", "torso": "Torso", "back": "Torso", "arms": "Arms", "legs": "Legs", "body": "Body", "multi": "Torso"}
mass_rows = []
for c in comps:
    if c["subsystem"] in ("TOOLS", "FAB"):
        continue
    if "mass_g_est" in c:
        m, basis = c["mass_g_est"], "area calc"
    elif "mass_g" in c:
        m, basis = c["mass_g"], "listing/report"
    elif c["id"] in MASS_EST:
        m, basis = MASS_EST[c["id"]], "estimate"
    else:
        m, basis = 0, "n/a"
    model = c.get("model") or {}
    seg = SEGMENT.get(model.get("region"), "Distributed")
    c["mass_total_g"] = m * c["qty"]
    mass_rows.append((c["id"], c["name"], c["qty"], m, m * c["qty"], seg, basis))
# split multi-region instances: helmet node etc. counted in torso by default; correct head-borne items explicitly
HEAD_EXTRA = {"CMP-004": 1, "CMP-005": 1, "SEN-003": 1, "ACT-002": 1}  # instances located in the helmet
head_mass = sum(r[4] for r in mass_rows if r[5] == "Head") + sum(MASS_EST.get(k, 0) * n for k, n in HEAD_EXTRA.items())
head_mass += C["HUD-001"].get("mass_g", 0) * 0  # glasses already counted via region helmet
suit_mass = sum(r[4] for r in mass_rows)
seg_mass = defaultdict(float)
for r in mass_rows:
    seg_mass[r[5]] += r[4]
for k, n in HEAD_EXTRA.items():
    seg_mass["Head"] += MASS_EST.get(k, 0) * n
    seg_mass["Torso"] -= MASS_EST.get(k, 0) * n
calc["mass"] = dict(rows=mass_rows, total_g=suit_mass, seg=dict(seg_mass), head_g=seg_mass["Head"])

# head forward-CG moment (neck load)
head_items = [c for c in comps if (c.get("model") or {}).get("region") == "helmet"]
mz = sum(c.get("mass_total_g", 0) * (c["model"]["pos"][2] if c["model"].get("pos") else 0) for c in head_items)
mtot = sum(c.get("mass_total_g", 0) for c in head_items)
head_cg_z = mz / mtot if mtot else 0
neck_moment = (mtot / 1000) * 9.81 * (head_cg_z - (-0.005))  # relative to helmet centre / head CG approx
calc["neck"] = dict(helmet_mass_g=mtot, cg_z_m=head_cg_z, moment_nm=neck_moment)

# ---- LED peak power from the firmware's LED zones (pixel count, colour, brightness cap)
LED_MA_PER_CH = 20.0      # mA per colour channel at full drive, typical WS2812B/SK6812 figure (assumption; measure in S30)
fw_src = {f: open(os.path.join(ROOT, "firmware", "src", f)).read() for f in ("helmet.cpp", "chest.cpp", "arm.cpp")}
_leds_h = open(os.path.join(ROOT, "firmware", "include", "leds.h")).read()
LED_CAP = int(re.search(r"#define LED_MAX_BRIGHTNESS (\d+)", _leds_h).group(1))
ZONE_OWNER = {("helmet.cpp", "eyes"): ("HLM-003", 2), ("chest.cpp", "reactor"): ("LGT-001", 1),
              ("chest.cpp", "accent"): ("LGT-002", 1), ("chest.cpp", "boots"): ("LGT-006", 2),
              ("arm.cpp", "palm"): ("LGT-003", 1), ("arm.cpp", "accent"): ("LGT-002", 1)}
NODE_COUNT = {"helmet.cpp": 1, "chest.cpp": 1, "arm.cpp": 2}
led_rows, led_by_comp = [], defaultdict(float)
for f, txt in fw_src.items():
    for m in re.finditer(r"static Zone (\w+)\(([^;]*)\);", txt):
        args = [a.strip() for a in m.group(2).split(",")]
        n, rgb = int(args[0]), [int(x) for x in args[2:5]]
        cap = min(int(args[6]), LED_CAP) if len(args) > 6 else LED_CAP
        w_px = 5.0 * LED_MA_PER_CH / 1000 * sum(rgb) / 255 * cap / 255
        w = w_px * n * NODE_COUNT[f]
        owner = ZONE_OWNER.get((f, m.group(1)))
        if owner is None:
            errors.append(f"LED zone {f}:{m.group(1)} has no owning component in tools/build.py ZONE_OWNER")
            continue
        led_rows.append((f, m.group(1), n * NODE_COUNT[f], cap, w, owner[0]))
        led_by_comp[owner[0]] += w
for cid, w in led_by_comp.items():
    el = C[cid]["electrical"]
    budget = el["peak_w"] * (C[cid]["qty"] if el.get("per_unit") else 1)
    if budget + 0.05 < w:
        errors.append(f"{cid}: peak_w budget {budget:.2f} W is below the firmware LED worst case {w:.2f} W (docs/ENGINEERING_CALCS.md LED table)")
calc["leds"] = dict(rows=led_rows, by_comp=dict(led_by_comp), ma=LED_MA_PER_CH, cap=LED_CAP)

# ---- power budget per rail
rails = OrderedDict((r["id"], dict(r, loads=[], avg=0.0, peak=0.0)) for r in meta["rails"])
CARRIER_OVERHEAD = (2.0, 3.0)   # W avg/peak for Jetson carrier board (estimate)
for c in comps:
    el = c.get("electrical")
    if not el or el.get("rail") in ("source", "conv"):
        continue
    n = c["qty"] if el.get("per_unit") else 1
    a, p = el["avg_w"] * n, el["peak_w"] * n
    rails[el["rail"]]["loads"].append((c["id"], c["name"], n, el["avg_w"], el["peak_w"], a, p))
    rails[el["rail"]]["avg"] += a
    rails[el["rail"]]["peak"] += p
rails["A15"]["loads"].append(("-", "Jetson carrier board overhead (estimate)", 1, *CARRIER_OVERHEAD, *CARRIER_OVERHEAD))
rails["A15"]["avg"] += CARRIER_OVERHEAD[0]
rails["A15"]["peak"] += CARRIER_OVERHEAD[1]
# USB loads are drawn through the Jetson -> add to A15 with conversion efficiency
usb_in_avg = rails["USB"]["avg"] / rails["USB"]["eff"]
usb_in_peak = rails["USB"]["peak"] / rails["USB"]["eff"]
rails["A15"]["loads"].append(("USB", "USB peripherals via carrier (rail USB / 0.9)", 1, usb_in_avg, usb_in_peak, usb_in_avg, usb_in_peak))
rails["A15"]["avg"] += usb_in_avg
rails["A15"]["peak"] += usb_in_peak
for rid in ("L5", "LED5", "S6"):
    r = rails[rid]
    rails["B20"]["loads"].append((rid, f"{r['name']} input (/{r['eff']})", 1, r["avg"] / r["eff"], r["peak"] / r["eff"], r["avg"] / r["eff"], r["peak"] / r["eff"]))
    rails["B20"]["avg"] += r["avg"] / r["eff"]
    rails["B20"]["peak"] += r["peak"] / r["eff"]
BANK_WH = C["PWR-001"]["electrical"]["wh"]
BANK_EFF = 0.85   # usable fraction after bank's internal conversion (assumption, measure in S21)
run_a = BANK_WH * BANK_EFF / rails["A15"]["avg"]
run_b = BANK_WH * BANK_EFF / rails["B20"]["avg"]
calc["power"] = dict(rails=rails, run_a=run_a, run_b=run_b, bank_wh=BANK_WH, bank_eff=BANK_EFF)

# ---- servo torque / pinch force
fp_mass_g = C["ARM-002"]["mass_g_est"] + 2 * MASS_EST["ARM-003"] + 2 * MASS_EST["HLM-003"] + 20  # +20 g clutch/hardware
R_CG = 0.07     # m, hinge to faceplate CG (design value from CAD layout)
tau_req = fp_mass_g / 1000 * 9.81 * R_CG          # N*m, worst case (CG horizontal)
tau_req_kgcm = tau_req / 0.0980665
STALL_74 = 19.5   # kg*cm @7.4 V (datasheet)
stall_6 = STALL_74 * 6.0 / 7.4                      # torque roughly proportional to voltage (approximation)
TORQUE_LIMIT = 0.25
tau_lim_each = stall_6 * TORQUE_LIMIT * 0.0980665   # N*m
LEVER_EDGE = 0.11  # m, hinge to faceplate lower edge
pinch = 2 * tau_lim_each / LEVER_EDGE
sf = 2 * tau_lim_each / tau_req
calc["servo"] = dict(fp_mass_g=fp_mass_g, r=R_CG, tau_req=tau_req, tau_req_kgcm=tau_req_kgcm, stall_6=stall_6,
                     limit=TORQUE_LIMIT, tau_lim_each=tau_lim_each, lever=LEVER_EDGE, pinch=pinch, sf=sf)

# ---- helmet ventilation and CO2
FAN_NOMINAL_M3H = 8.9      # NF-A4x10 5V PWM max airflow, Noctua spec page (the non-PWM 5V model is 8.2)
SYSTEM_DERATE = 0.5        # operating point vs free air through grilles/helmet (estimate)
n_pairs = 2                # 2 intake in parallel feeding 2 exhaust in parallel
Q_m3h = FAN_NOMINAL_M3H * SYSTEM_DERATE * n_pairs
Q_lpm = Q_m3h * 1000 / 60
co2 = []
for label, G in (("Rest (seated)", 0.25), ("Standing / light activity", 0.5), ("Walking (moderate)", 1.0)):
    dC = G / Q_lpm
    co2.append((label, G, dC * 1e6, dC * 1e6 + 420))
HELMET_VOL_L = 4.0
exch_s = HELMET_VOL_L / (Q_lpm / 60)
calc["co2"] = dict(Q_m3h=Q_m3h, Q_lpm=Q_lpm, rows=co2, exch_s=exch_s, vol=HELMET_VOL_L)

# ---- back module air temperature rise
P_back = 12 + CARRIER_OVERHEAD[0] + rails["B20"]["avg"] * (1 - 0.9) + 1.0
Q_back = FAN_NOMINAL_M3H * SYSTEM_DERATE * 2 / 3600
dT_back = P_back / (1.2 * 1005 * Q_back)
calc["back_thermal"] = dict(P=P_back, Q=Q_back, dT=dT_back)

# ---- human heat & PCM vest
MET_W = 58.2 * 1.9       # W per MET for 1.9 m2 body surface (1 MET = 58.2 W/m2)
walk_met = 3.5
heat_walk = MET_W * walk_met * 0.8   # ~80% of metabolic energy appears as heat
PCM_KG = 1.0; PCM_LATENT = 200e3     # J/kg typical PCM (estimate) ; pack mass estimate
pcm_W_1h = PCM_KG * PCM_LATENT / 3600
calc["human"] = dict(met_w=MET_W, walk_met=walk_met, heat=heat_walk, pcm_kg=PCM_KG, pcm_latent=PCM_LATENT, pcm_w=pcm_W_1h)

# ---- voltage drop
AWG_OHM_M = {18: 0.02095, 20: 0.0333, 22: 0.0530, 24: 0.0842}
vd = []
for name, awg, length, amps, v in (
    ("Arm 5 V trunk (per arm, LED peak + node)", 18, 1.2, 1.0, 5.0),
    ("Helmet 5 V (node, fans, sensors, eyes)", 20, 0.9, 0.6, 5.0),
    ("Helmet 6 V servo feed (both servos moving)", 20, 0.9, 2.0, 6.0),
    ("Chest/boots LED feed", 18, 1.5, 1.2, 5.0),
):
    r = AWG_OHM_M[awg] * length * 2
    drop = r * amps
    vd.append((name, awg, length, amps, r, drop, drop / v * 100))
calc["vdrop"] = vd

# ---- CAN bus load
BITS = 135  # worst-case classic CAN frame, 8 data bytes, 11-bit ID, with bit stuffing
traffic = [
    ("Node heartbeats", 5, 10),
    ("IMU quaternions (3 IMUs)", 3, 50),
    ("Rail monitors (INA260 x3)", 3, 10),
    ("Environment + CO2", 3, 1),
    ("Servo telemetry (4 servos)", 4, 10),
    ("LED / effect commands", 1, 20),
    ("Thermal frames 32x24x16 bit @2 Hz (192 frames/image)", 192, 2),
]
fps = sum(a * b for _, a, b in traffic)
bus_kbps = fps * BITS / 1000
calc["can"] = dict(rows=traffic, fps=fps, kbps=bus_kbps, load=bus_kbps / 500 * 100)

# ---- build schedule (estimates): hands-on hours per step + printer hours
PRINT_G_PER_H = 45       # g/h of armor shell, 0.4 mm nozzle, 0.2-0.28 mm layers (estimate - time your S02 prints)
PRINT_RETRY = 0.15       # +15 % for failed/reprinted sections (estimate)
HANDS_H_PER_WEEK = 10    # planning assumption: evenings + one weekend day
step_by_id = {s["id"]: s for s in steps}
for s in steps:
    if "hands_h" not in s:
        errors.append(f"{s['id']}: missing hands_h")
    armor_g = sum(C[i].get("mass_g_est", 0) * C[i]["qty"] for i in s.get("installs", []) if "area_cm2" in C[i])
    s["print_h"] = round(armor_g / PRINT_G_PER_H * (1 + PRINT_RETRY) + s.get("print_h_extra", 0))
ef = {}
def _ef(sid):
    if sid not in ef:
        st = step_by_id[sid]
        ef[sid] = max([_ef(r) for r in st.get("requires", [])], default=0) + st.get("hands_h", 0) + st["print_h"]
    return ef[sid]
for s in steps:
    _ef(s["id"])
end = max(ef, key=ef.get)
path, cur = [end], end
while step_by_id[cur].get("requires"):
    cur = max(step_by_id[cur]["requires"], key=lambda r: ef[r])
    path.append(cur)
path.reverse()
hands_total = sum(s.get("hands_h", 0) for s in steps)
print_total = sum(s["print_h"] for s in steps)
calc["schedule"] = dict(hands=hands_total, printer=print_total, path=path, path_h=ef[end],
                        weeks=hands_total / HANDS_H_PER_WEEK, rate=PRINT_G_PER_H, retry=PRINT_RETRY, hpw=HANDS_H_PER_WEEK,
                        by_phase=OrderedDict((p["id"], (sum(s.get("hands_h", 0) for s in steps if s["phase"] == p["id"]),
                                                       sum(s["print_h"] for s in steps if s["phase"] == p["id"]))) for p in meta["phases"]))

# --------------------------------------------------------------------------- diagrams (SVG)
def esc(s):
    return html.escape(str(s), quote=True)


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.items = w, h, []
        self.title = title

    def rect(self, x, y, w, h, fill="#fff", stroke="#222", rx=6, sw=1.5, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, s, size=12, anchor="middle", weight="400", fill="#111"):
        self.items.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{esc(s)}</text>')

    def line(self, x1, y1, x2, y2, stroke="#222", sw=1.6, arrow=False, dash=None):
        a = ' marker-end="url(#ar)"' if arrow else ""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{a}{d}/>')

    def path(self, d, stroke="#222", fill="none", sw=1.6, arrow=False, dash=None):
        a = ' marker-end="url(#ar)"' if arrow else ""
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<path d="{d}" stroke="{stroke}" fill="{fill}" stroke-width="{sw}"{a}{ds}/>')

    def circle(self, cx, cy, r, fill="none", stroke="#222", sw=1.5):
        self.items.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def box(self, x, y, w, h, title, sub=None, cid=None, fill="#fff", stroke="#222"):
        self.rect(x, y, w, h, fill=fill, stroke=stroke)
        if cid:
            self.items.append(f'<g class="dg-link" data-id="{esc(cid)}">')
        self.text(x + w / 2, y + (h / 2 if not sub else h / 2 - 4), title, 12, weight="600")
        if sub:
            self.text(x + w / 2, y + h / 2 + 12, sub, 10, fill="#444")
        if cid:
            self.items.append("</g>")

    def render(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" font-family="Helvetica, Arial, sans-serif" role="img" aria-label="{esc(self.title)}">'
                f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#222"/></marker></defs>'
                f'<rect width="100%" height="100%" fill="#fbfbf9"/>'
                f'<text x="16" y="26" font-size="16" font-weight="700" fill="#111">{esc(self.title)}</text>'
                + "".join(self.items) + "</svg>")


def nm(cid, short=None):
    return f"{cid} {short or C[cid]['name'].split(' - ')[0].split(' (')[0]}"


def diag_power():
    g = Svg(1100, 640, "D-POWER  Power distribution & protection (generated from data/components.json)")
    AMB, RED, BLU = "#fff4dc", "#ffe1e1", "#e3f0ff"
    g.box(20, 70, 170, 54, "PWR-001 Bank A", "86.4 Wh power bank", "PWR-001", AMB)
    g.box(220, 70, 150, 54, "PWR-003 PD trigger", "HUSB238 = 15 V", "PWR-003", AMB)
    g.box(400, 70, 150, 54, "PWR-012 INA260", "A15 monitor", "PWR-012", AMB)
    g.box(580, 62, 220, 70, "CMP-001 Jetson Orin Nano", f"A15 avg {rails['A15']['avg']:.1f} W / pk {rails['A15']['peak']:.1f} W", "CMP-001", BLU)
    for x in (190, 370, 550):
        g.line(x, 97, x + 30, 97, arrow=True)
    g.text(690, 152, "USB 5 V: " + ", ".join(l[0] for l in rails["USB"]["loads"]), 10, fill="#333")
    g.text(690, 166, "9-20 V DC jack: 15 V chosen so PD tolerance never exceeds 20 V", 10, fill="#a00")
    y = 230
    g.box(20, y, 170, 54, "PWR-002 Bank B", "86.4 Wh power bank", "PWR-002", AMB)
    g.box(220, y, 150, 54, "PWR-003 PD trigger", "HUSB238 = 20 V", "PWR-003", AMB)
    g.box(400, y, 120, 54, "Main fuse", "7.5 A (PWR-007)", "PWR-007", AMB)
    g.box(550, y, 140, 54, "PWR-008 Master", "latching switch", "PWR-008", AMB)
    g.box(720, y, 140, 54, "PWR-012 INA260", "B20 monitor", "PWR-012", AMB)
    for x in (190, 370, 520, 690):
        g.line(x, y + 27, x + 30, y + 27, arrow=True)
    g.box(890, y - 6, 190, 66, "PWR-007 Fuse block", f"B20 avg {rails['B20']['avg']:.1f} W", "PWR-007", AMB)
    g.line(860, y + 27, 890, y + 27, arrow=True)
    cols = [("L5", "PWR-005 #1  5 V logic", 40, "5 A fuse", None), ("LED5", "PWR-005 #2  5 V LED", 400, "3 A fuse", "VIN via E-stop"), ("S6", "PWR-006  6 V servo", 760, "3 A fuse", "VIN via E-stop")]
    g.path(f"M985 {y+60} V{y+110} H{120} M985 {y+110} H{860}", stroke="#222")
    for rid, title, x, fuse, en in cols:
        g.line(x + 80, y + 110, x + 80, y + 140, arrow=True)
        g.box(x, y + 140, 300, 50, title, f"{fuse}; {rails[rid]['avg']:.1f} W avg / {rails[rid]['peak']:.1f} W pk" + (f"; {en}" if en else ""),
              "PWR-005" if rid != "S6" else "PWR-006", RED if en else AMB)
        yy = y + 210
        for l in rails[rid]["loads"][:12]:
            g.text(x + 6, yy, f"{l[0]}  {C[l[0]]['name'][:38] if l[0] in C else l[1]}  x{l[2]}  {l[5]:.2f} W", 10, anchor="start", fill="#222")
            yy += 14
    g.box(400, 140, 280, 54, "PWR-009 E-STOP (NC, latching)", "NC 1+2 cut VIN of LED5, S6; NC 3 -> hub GPIO", "PWR-009", "#ffd0d0", "#b00")
    g.line(540, 194, 560, 370, stroke="#b00", dash="5 4")
    g.line(540, 194, 900, 370, stroke="#b00", dash="5 4")
    return g.render()


def diag_bus():
    g = Svg(1100, 620, "D-BUS  Data bus & compute topology")
    BLU, GRN, PUR = "#e3f0ff", "#e4f7e7", "#f1e6ff"
    g.box(420, 60, 260, 70, "CMP-001 Jetson Orin Nano", "JARVIS, vision, HUD, LLM", "CMP-001", BLU)
    usb = [("HLM-001", "Front cam", 40), ("SEN-005", "Rear cam", 210), ("AUD-001", "Mic array (+AUD-002)", 380)]
    for cid, t, x in usb:
        g.box(x, 180, 150, 46, cid, t, cid, PUR)
        g.line(x + 75, 180, 550, 130, stroke="#555")
    g.text(330, 160, "USB", 11, fill="#555")
    g.box(570, 180, 150, 46, "HUD-002/003", "DP->HDMI->glasses", "HUD-003", "#dff7fb")
    g.line(645, 180, 600, 130, stroke="#0891b2")
    g.box(760, 180, 150, 46, "HUD-001 Glasses", "1080p per eye", "HUD-001", "#dff7fb")
    g.line(720, 203, 760, 203, arrow=True, stroke="#0891b2")
    g.box(930, 180, 150, 46, "AUD-004 I2S amp", "-> AUD-003 speaker", "AUD-004", PUR)
    g.line(1005, 180, 680, 110, stroke="#555")
    g.box(420, 280, 260, 56, "CMP-003 Hub ESP32-S3", "USB serial <-> CAN; INA260s; E-stop in", "CMP-003", GRN)
    g.line(550, 130, 550, 280, arrow=True, stroke="#555")
    g.text(570, 210, "USB CDC (JSON lines)", 10, anchor="start", fill="#555")
    g.box(720, 282, 170, 50, "PWR-012 x3 + SEN-004", "I2C on hub", "PWR-012", PUR)
    g.line(680, 307, 720, 307)
    # one linear chain: hub -> ARM_L -> CHEST -> ARM_R -> HELMET; each limb cable goes out and back (W01-W04)
    g.path("M550 336 V378 H160", stroke="#16a34a", sw=3)
    g.path("M160 400 H940", stroke="#16a34a", sw=4)
    g.text(1050, 392, f"CAN 500 kbit/s, est. load {calc['can']['load']:.0f}%", 11, anchor="end", fill="#15803d", weight="600")
    g.text(560, 360, "120 Ohm at the hub (chain start)", 10, anchor="start", fill="#15803d")
    g.text(1050, 420, "120 Ohm in the helmet (chain end)", 10, anchor="end", fill="#15803d")
    g.text(60, 608, "Chain order: hub -> ARM_L -> CHEST -> ARM_R -> HELMET. Each limb cable carries the pair out and back, so there are no long stubs.", 10, anchor="start", fill="#333")
    nodes = [("ARM_L", 60, "SEN-003 IMU, SEN-006 palm FSR, LGT-003 repulsor, DEC-002 emitter LEDs"),
             ("CHEST", 320, "SEN-001/002 env, LGT-001 reactor, LGT-002 accents, LGT-006 boots, ACT-003 via ACT-002"),
             ("ARM_R", 580, "SEN-003 IMU, SEN-006 palm FSR, LGT-003 repulsor, DEC-002 emitter LEDs"),
             ("HELMET", 840, "HLM-002 thermal, SEN-003 IMU, SEN-007 CO2, HLM-003 eyes, CLG-002 fans, ACT-001 via ACT-002, HLM-005")]
    for role, x, devs in nodes:
        g.line(x + 96, 400, x + 96, 450, stroke="#16a34a", sw=2)
        g.line(x + 104, 400, x + 104, 450, stroke="#16a34a", sw=2)
        g.box(x, 450, 200, 50, f"CMP-004 {role}", "ESP32-S3 + CMP-005", "CMP-004", GRN)
        words, line_, yy = devs.split(", "), "", 520
        for w in words:
            if len(line_) + len(w) > 34:
                g.text(x + 100, yy, line_, 10, fill="#333"); yy += 13; line_ = ""
            line_ += (", " if line_ else "") + w
        g.text(x + 100, yy, line_, 10, fill="#333")
    return g.render()


def diag_helmet():
    g = Svg(900, 560, "D-HELMET  Helmet layout, side section (not to scale)")
    g.path("M300 470 C220 460 190 330 220 250 C250 150 360 100 450 100 C560 100 640 160 650 260 C655 330 640 400 620 470 Z", stroke="#b3121d", sw=4)
    g.path("M560 150 C640 190 665 300 640 420 C620 470 580 480 560 470", stroke="#c9a227", sw=5)
    g.text(700, 300, "ARM-002 faceplate", 12, anchor="start", fill="#8a6d00", weight="600")
    g.circle(455, 280, 115, stroke="#999")
    g.text(455, 300, "head", 13, fill="#777")
    g.circle(500, 245, 6, fill="#333")
    g.circle(470, 220, 10, fill="#fff", stroke="#f97316", sw=3)
    g.text(330, 215, "ACT-005 hinge + ACT-001 servo", 11, anchor="end", fill="#c2410c", weight="600")
    g.line(335, 212, 460, 218, stroke="#c2410c")
    g.rect(560, 232, 46, 14, fill="#222", rx=3)
    g.text(735, 238, "HUD-001 glasses (>=45 mm to faceplate)", 11, anchor="start")
    g.line(730, 236, 606, 238)
    g.rect(612, 226, 20, 8, fill="#ffd600", stroke="#999", rx=1)
    g.text(735, 222, "ARM-003 lens + HLM-003 eye LEDs (outward)", 11, anchor="start")
    g.line(730, 220, 632, 228)
    g.rect(575, 150, 28, 20, fill="#cde", rx=2)
    g.text(735, 160, "HLM-001 camera / HLM-002 thermal", 11, anchor="start")
    g.line(730, 158, 603, 160)
    g.rect(560, 400, 40, 12, fill="#bfe3ff", rx=2)
    g.text(735, 410, "CLG-002 intake fans (x2) + CLG-004 mesh", 11, anchor="start")
    g.line(730, 408, 600, 406)
    g.rect(400, 92, 60, 12, fill="#bfe3ff", rx=2)
    g.text(430, 80, "CLG-002 exhaust fans (x2)", 11)
    g.path("M590 395 C560 360 540 300 470 200 C440 150 430 120 430 105", stroke="#0284c7", sw=2, arrow=True, dash="6 4")
    g.text(520, 330, "airflow", 11, fill="#0284c7")
    g.rect(535, 380, 30, 10, fill="#dcb3ff", rx=2)
    g.text(150, 395, "SEN-007 CO2 + AUD-001 mic array (chin)", 11, anchor="start")
    g.line(400, 392, 535, 386)
    g.rect(300, 140, 40, 14, fill="#9be7a6", rx=2)
    g.text(150, 130, "CMP-004 HELMET node + SEN-003 IMU", 11, anchor="start")
    g.line(250, 134, 300, 146)
    g.path("M300 470 C300 500 260 520 200 530", stroke="#333", sw=5)
    g.text(110, 520, "HLM-004 umbilical -> break-away junction (<30 N)", 11, anchor="start")
    g.rect(470, 155, 90, 8, fill="#ddd", stroke="#999", rx=2)
    g.text(530, 145, "STR-008 liner", 10, fill="#555")
    g.rect(395, 300, 8, 14, fill="#f43f5e", rx=2)
    g.text(150, 300, "AUD-002 ear speaker", 11, anchor="start")
    g.line(270, 302, 395, 306)
    return g.render()


def diag_faceplate():
    sv = calc["servo"]
    g = Svg(1000, 560, "D-FACEPLATE  Faceplate actuation state machine & interlocks")
    st = {"CLOSED": (80, 120), "OPENING": (380, 80), "OPEN": (680, 120), "CLOSING": (380, 240), "STOPPED": (380, 380), "LIMP": (720, 380)}
    for k, (x, y) in st.items():
        fill = "#ffd0d0" if k in ("LIMP", "STOPPED") else "#fff"
        g.box(x, y, 180, 50, k, None, None, fill)
    def arr(a, b, label, dy=0):
        (x1, y1), (x2, y2) = st[a], st[b]
        g.line(x1 + 90, y1 + 25 + dy, x2 + 90, y2 + 25 + dy, arrow=True)
        g.text((x1 + x2) / 2 + 90, (y1 + y2) / 2 + 20 + dy, label, 10, fill="#333")
    arr("CLOSED", "OPENING", "open cmd (voice/button) OR auto-open")
    arr("OPENING", "OPEN", "reached open limit")
    arr("OPEN", "CLOSING", "HLM-005 held AND no fault", 0)
    arr("CLOSING", "CLOSED", "reached closed limit")
    arr("CLOSING", "STOPPED", "button released / load > limit")
    arr("STOPPED", "OPENING", "after 0.3 s: reverse to open")
    arr("STOPPED", "LIMP", "E-stop: servo power cut (open detent holds)")
    g.text(30, 480, "Auto-open triggers: CO2 > 2500 ppm, any helmet fan tach = 0, battery < 10%, suit heat alarm, bus silent 500 ms (helmet node acts alone), 'emergency' voice word.", 11, anchor="start", fill="#a00")
    g.text(30, 500, f"Sizing: faceplate ~{sv['fp_mass_g']:.0f} g, CG {sv['r']*1000:.0f} mm from hinge -> holding torque {sv['tau_req']:.3f} N*m ({sv['tau_req_kgcm']:.2f} kg*cm).", 11, anchor="start")
    g.text(30, 518, f"STS3215 @6 V, torque limit {sv['limit']*100:.0f}% -> {sv['tau_lim_each']:.2f} N*m each; max closing force at edge ~{sv['pinch']:.1f} N (both servos); safety factor {sv['sf']:.1f}x on holding torque.", 11, anchor="start")
    g.text(30, 536, "Manual release ACT-004 decouples the dog clutch mechanically: works with no power and no software.", 11, anchor="start", fill="#a00")
    return g.render()


def diag_doff():
    g = Svg(1000, 330, "D-DOFF  Emergency removal sequence (target: helmet < 10 s by wearer, torso < 60 s by helper)")
    seq = [("1", "E-stop PWR-009", "press (helper or wearer)"), ("2", "Faceplate", "manual release ACT-004"), ("3", "Helmet", "lift off; HLM-004 breaks away"),
           ("4", "Vest STR-002", "pull quick-release; chest+back off"), ("5", "Hip belt STR-003", "one buckle"), ("6", "Arms / legs", "yellow-tab buckles")]
    for i, (n, t, s) in enumerate(seq):
        x = 20 + i * 162
        g.circle(x + 75, 90, 22, fill="#b3121d", stroke="#b3121d")
        g.text(x + 75, 96, n, 16, fill="#fff", weight="700")
        g.box(x, 130, 150, 60, t, s)
        if i < len(seq) - 1:
            g.line(x + 150, 160, x + 162, 160, arrow=True)
    g.text(20, 240, "Rules: no closure needs a tool; every buckle opens with one gloved hand; batteries never need removal to get the wearer out;", 12, anchor="start")
    g.text(20, 260, "practise this drill (S17) before every new worn test configuration; a trained helper is present for every worn test.", 12, anchor="start")
    return g.render()


DIAGRAMS = {"D-POWER": diag_power(), "D-BUS": diag_bus(), "D-HELMET": diag_helmet(), "D-FACEPLATE": diag_faceplate(), "D-DOFF": diag_doff()}
os.makedirs(D("docs", "diagrams"), exist_ok=True)
for k, svg in DIAGRAMS.items():
    with open(D(meta["diagrams"][k]["file"]), "w", encoding="utf-8") as f:
        f.write(svg)

# --------------------------------------------------------------------------- docs: BOM
def money(x):
    return f"${x:,.2f}"


def link(c):
    return f"[link]({c['url']})" if c.get("url") else (f"search: *{c['search']}*" if c.get("search") else "-")


bom = []
bom.append(f"# Bill of materials - {meta['project']} rev {meta['revision']}\n")
bom.append(f"> Generated by `tools/build.py` from `data/components.json` on {meta['revision_date']}. Do not edit by hand.\n"
           f"> Component IDs are identical in the [3D model]({VIEWER_URL}), this BOM and the [assembly manual](ASSEMBLY_MANUAL.md).\n")
bom.append("## Cost summary\n")
bom.append("| Subsystem | Cost |\n|---|---:|")
for k, v in cost_by_sub.items():
    bom.append(f"| {SUB[k]['name']} | {money(v)} |")
ship = total * SHIPPING_FRACTION
bom.append(f"| **Total (parts + tools)** | **{money(total)}** |")
bom.append(f"| Suit only (excluding workshop tools) | {money(total_suit)} |")
bom.append(f"| Shipping allowance ({SHIPPING_FRACTION*100:.0f}% assumption - no carrier quotes yet) | {money(ship)} |")
bom.append(f"| **Planning budget incl. shipping** | **{money(total+ship)}** |\n")
bom.append(f"Of the total, {money(listing_total)} is backed by a real listing seen during research and {money(estimate_total)} is engineering estimate. "
           f"Fabricated parts carry $0 here because their material is counted in the FAB-* lines. Spent/committed so far: {money(spent)}.\n")
bom.append("Price basis: " + "; ".join(f"**{k}** = {v}" for k, v in meta["price_basis_legend"].items()) + "\n")
for k in SUB:
    rows = [c for c in comps if c["subsystem"] == k]
    if not rows:
        continue
    bom.append(f"## {SUB[k]['name']} ({k})\n")
    bom.append("| ID | Component | Qty | Unit | Ext. | Basis | Source | Status | Install step | 3D |\n|---|---|---:|---:|---:|---|---|---|---|---|")
    for c in rows:
        st = ", ".join(f"[{s}](ASSEMBLY_MANUAL.md#{s.lower()})" for s in c["install_steps"]) or ("used in " + ", ".join(c["used_in_steps"]) if c["used_in_steps"] else "-")
        m3 = f"[view]({VIEWER_URL}#c-{c['id']})" if c.get("model") else "-"
        bom.append(f"| <a id=\"{c['id'].lower()}\"></a>**{c['id']}** | {c['name']} | {c['qty']} | {money(c.get('unit_price',0) or 0)} | {money(c['ext_cost'])} | {c['price_basis']} | {c.get('supplier','')} - {link(c)} | {c['status']} | {st} | {m3} |")
    bom.append("")
bom.append("## Component details\n")
for c in comps:
    bom.append(f"### {c['id']} - {c['name']}\n")
    bom.append(f"- **Purpose:** {c['function']}\n- **How it works:** {c['how']}\n- **Location:** {c['location']}")
    if c.get("specs"):
        bom.append("- **Specifications:** " + "; ".join(f"{k}: {v}" for k, v in c["specs"].items()))
    for k, lab in (("dims_mm", "Dimensions (mm)"), ("materials", "Materials"), ("mass_g", "Mass (g)")):
        if c.get(k):
            bom.append(f"- **{lab}:** {c[k]}")
    if c.get("electrical") and c["electrical"].get("rail") not in ("source", "conv"):
        e = c["electrical"]
        bom.append(f"- **Electrical:** rail {e['rail']}, {e['avg_w']} W avg / {e['peak_w']} W peak per unit (estimate unless stated)")
    if c.get("price_source"):
        bom.append(f"- **Price source:** {c['price_source']} (checked {c.get('price_checked','-')})")
    if c.get("alternatives"):
        bom.append("- **Alternatives:** " + "; ".join(a["name"] + (f" ({a['note']})" if a.get("note") else "") for a in c["alternatives"]))
    if c.get("connects"):
        bom.append("- **Connects to:** " + ", ".join(f"[{r}](#{r.lower()})" for r in c["connects"]))
    if c.get("verify"):
        bom.append(f"- **Verify before buying:** {c['verify']}")
    bom.append("")
with open(D("docs", "BOM.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(bom))

with open(D("bom.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "name", "subsystem", "qty", "unit_price_usd", "ext_cost_usd", "price_basis", "price_checked", "supplier", "url", "status", "install_steps", "location"])
    for c in comps:
        w.writerow([c["id"], c["name"], c["subsystem"], c["qty"], c.get("unit_price", 0), c["ext_cost"], c["price_basis"], c.get("price_checked", ""),
                    c.get("supplier", ""), c.get("url", ""), c["status"], " ".join(c["install_steps"]), c["location"]])

# --------------------------------------------------------------------------- docs: assembly manual
man = [f"# Assembly manual - {meta['project']} rev {meta['revision']}\n",
       f"> Generated from `data/steps.json` + `data/components.json`. Every component ID links to the [BOM](BOM.md) and to the [3D model]({VIEWER_URL}).\n",
       "Read [SAFETY.md](SAFETY.md) first. Steps marked with a worn test require a trained helper present.\n", "## Phases\n"]
SC = calc["schedule"]
for p in PH.values():
    ss = [s for s in steps if s["phase"] == p["id"]]
    hh, ph = SC["by_phase"][p["id"]]
    man.append(f"- **{p['id']} {p['name']}** - steps " + ", ".join(f"[{s['id']}](#{s['id'].lower()})" for s in ss) + f" - ~{hh} h hands-on" + (f", ~{ph} h printing" if ph else ""))
man.append("")
man.append("## Time estimate\n")
man.append(f"All times are **estimates** for a first build by one careful maker; replace them with your own as you go. "
           f"Hands-on total: **~{SC['hands']} h** (about **{SC['weeks']:.0f} weeks at {SC['hpw']} h/week**). "
           f"Printer time: **~{SC['printer']} h**, from the armor mass at {SC['rate']} g/h + {SC['retry']*100:.0f} % reprints, plus the functional parts; "
           f"it overlaps with hands-on work because P4-P6 bench electronics need no printed parts. "
           f"Longest dependency chain (hands-on + printing in series): **~{SC['path_h']} h**: " + " -> ".join(f"[{x}](#{x.lower()})" for x in SC["path"]) + ".\n")
man.append("Printing runs for days: follow SAFETY.md section 10 (ventilated room, enclosed printer, no sleeping in the room while printing ABS/ASA).\n")
for p in PH.values():
    man.append(f"## {p['id']} - {p['name']}\n")
    for s in [s for s in steps if s["phase"] == p["id"]]:
        man.append(f"<a id=\"{s['id'].lower()}\"></a>\n### Step {s['n']} ({s['id']}): {s['title']}\n")
        man.append(f"**Objective:** {s['objective']}\n")
        if s.get("requires"):
            man.append("**Complete first:** " + ", ".join(f"[{r}](#{r.lower()})" for r in s["requires"]) + "\n")
        if s.get("installs"):
            man.append("**Installs:** " + ", ".join(f"[{r}](BOM.md#{r.lower()}) {C[r]['name']}" for r in s["installs"]) + "\n")
        if s.get("uses"):
            man.append("**Also uses:** " + ", ".join(f"[{r}](BOM.md#{r.lower()})" for r in s["uses"]) + "\n")
        if s.get("tools"):
            man.append("**Tools:** " + ", ".join(f"{r} {C[r]['name']}" for r in s["tools"]) + "\n")
        man.append(f"**Materials:** {s.get('materials','-')}\n")
        man.append(f"**Time (estimate):** ~{s.get('hands_h', '?')} h hands-on" + (f" + ~{s['print_h']} h printer" if s["print_h"] else "") + "\n")
        man.append("**Instructions:**\n")
        for i, t in enumerate(s["instructions"], 1):
            man.append(f"{i}. {t}")
        man.append("")
        for dg in s.get("diagrams", []):
            man.append(f"![{dg}](diagrams/{os.path.basename(meta['diagrams'][dg]['file'])})\n")
        man.append(f"**Expected result:** {s['expected']}\n")
        if s.get("safety"):
            man.append("**Safety checks:**\n" + "\n".join(f"- {x}" for x in s["safety"]) + "\n")
        man.append(f"**3D model:** [show the components of this step]({VIEWER_URL}#step-{s['id']})\n")
with open(D("docs", "ASSEMBLY_MANUAL.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(man))

# --------------------------------------------------------------------------- docs: calcs
P = calc["power"]; A = calc["armor"]; M = calc["mass"]; SV = calc["servo"]; CO = calc["co2"]; BT = calc["back_thermal"]; H = calc["human"]; CN = calc["can"]
md = [f"# Engineering calculations - rev {meta['revision']}\n",
      "> Generated by `tools/build.py` from the component data, so the numbers always match the BOM. Every input is either a manufacturer/listing value (cited in the BOM) or an **estimate** marked as such. Replace estimates with measurements as the build progresses (the test steps say which).\n",
      "## 1. Power budget\n",
      "Assumptions: per-component average/peak power are estimates except where a datasheet value is given; buck efficiency 90% (typical for these Pololu regulators at moderate load, to be measured in S21); Jetson carrier overhead 2 W avg / 3 W peak (estimate).\n"]
for rid, r in P["rails"].items():
    md.append(f"### Rail {rid} - {r['name']}\n")
    md.append("| Load | n | avg/unit W | peak/unit W | avg W | peak W |\n|---|---:|---:|---:|---:|---:|")
    for l in r["loads"]:
        nm_ = f"{l[0]} {C[l[0]]['name']}" if l[0] in C else f"{l[0]} {l[1]}"
        md.append(f"| {nm_} | {l[2]} | {l[3]:.2f} | {l[4]:.2f} | {l[5]:.2f} | {l[6]:.2f} |")
    lim_w = r["v"] * r["limit_a"]
    md.append(f"| **Total** | | | | **{r['avg']:.2f}** | **{r['peak']:.2f}** |\n")
    md.append(f"Capacity: {r['v']} V x {r['limit_a']} A = {lim_w:.0f} W -> peak utilisation {r['peak']/lim_w*100:.0f}%. {r.get('note','')}\n")
md.append("### Runtime\n")
md.append(f"E_usable = {P['bank_wh']} Wh x {P['bank_eff']} (bank conversion/usable fraction, assumption) = {P['bank_wh']*P['bank_eff']:.1f} Wh per bank.\n")
md.append(f"- Bank A (compute): t = {P['bank_wh']*P['bank_eff']:.1f} Wh / {P['rails']['A15']['avg']:.1f} W = **{P['run_a']:.1f} h**")
md.append(f"- Bank B (everything else): t = {P['bank_wh']*P['bank_eff']:.1f} Wh / {P['rails']['B20']['avg']:.1f} W = **{P['run_b']:.1f} h**\n")
md.append("**Conclusion:** battery endurance exceeds the human heat-stress limit (section 6) by a wide margin; the wearer, not the batteries, sets session length. Two banks isolate the computer from LED/servo transients and keep total energy under the 100 Wh-per-battery airline limit.\n")
LD = calc["leds"]
md.append("### LED worst case (read from the firmware)\n")
md.append(f"Each zone at its brightness cap with every pixel lit in its configured colour. Per-pixel power = 5 V x {LD['ma']:.0f} mA per channel "
          f"(typical WS2812B/SK6812 figure; assumption, measure in S30) x (R+G+B)/255 x cap/255. Global cap {LD['cap']}/255 (`leds.h`). "
          "The build fails if a component's peak budget is below this.\n")
md.append("| Firmware file | Zone | Pixels (all nodes) | Cap /255 | Worst case W | Component |\n|---|---|---:|---:|---:|---|")
for f, z, n, cap, w, cid in LD["rows"]:
    md.append(f"| `{f}` | {z} | {n} | {cap} | {w:.2f} | {cid} |")
md.append(f"| **Total** | | {sum(r[2] for r in LD['rows'])} | | **{sum(r[4] for r in LD['rows']):.1f}** | |\n")
md.append("## 2. Mass budget\n")
md.append(f"Armor areal density: wall {WALL_CM*10:.1f} mm x {PLA_RHO} g/cm3 (PLA) x {STRUCT_FACTOR} (bosses/ribs, est.) + finish {FINISH_G_CM2} g/cm2 (est.) = **{A['areal']:.3f} g/cm2**. Surface areas are estimates from the 1.80 m layout; measure the S02 test panel to replace the density.\n")
md.append("| ID | Armor part | qty | area cm2 (each) | mass g (each) | total g |\n|---|---|---:|---:|---:|---:|")
for r in A["rows"]:
    md.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]:.0f} | {r[5]:.0f} |")
md.append(f"| **Armor total** | | | | | **{A['total_g']/1000:.2f} kg** |\n")
md.append(f"Filament in finished armor: {A['filament_kg']:.1f} kg; with ~40% allowance for supports, failed prints and test pieces -> {A['filament_kg']*1.4:.1f} kg (FAB-001 qty {C['FAB-001']['qty']} x 1 kg).\n")
md.append("| Body segment | Mass (kg) |\n|---|---:|")
for k, v in sorted(M["seg"].items(), key=lambda kv: -kv[1]):
    md.append(f"| {k} | {v/1000:.2f} |")
md.append(f"| **Whole suit (worn)** | **{M['total_g']/1000:.1f} kg** |\n")
md.append(f"Head-borne mass: **{M['head_g']/1000:.2f} kg** (helmet + everything mounted in it). For comparison, full-face motorcycle helmets are commonly around 1.4-1.8 kg (general figure, not a cited spec). ")
md.append(f"The helmet's CG sits {calc['neck']['cg_z_m']*1000+5:.0f} mm in front of the helmet centre, giving an extra neck flexion moment of about {calc['neck']['moment_nm']:.2f} N*m. Design rule: keep head-borne mass <= 1.8 kg and move anything that does not need to be in the helmet (USB hubs, adapters, processing) to the back module.\n")
md.append("Load path: the back module (computer + 2 x 630 g batteries) is carried by the hip belt STR-003 through the frame, like a hiking pack, so the shoulders carry mainly the chest plate and pauldrons.\n")
md.append("## 3. Faceplate actuator sizing and pinch force\n")
md.append(f"- Faceplate mass m = {SV['fp_mass_g']:.0f} g (ARM-002 area calc + lenses + eye LEDs + 20 g hardware)")
md.append(f"- CG distance from hinge r = {SV['r']*1000:.0f} mm (layout value)")
md.append(f"- Worst-case holding torque (CG level with hinge): tau = m g r = {SV['fp_mass_g']/1000:.3f} x 9.81 x {SV['r']} = **{SV['tau_req']:.3f} N*m** ({SV['tau_req_kgcm']:.2f} kg*cm), shared by two servos")
md.append(f"- STS3215 stall torque 19.5 kg*cm @ 7.4 V (datasheet). At 6 V, assuming torque scales ~linearly with voltage: {SV['stall_6']:.1f} kg*cm")
md.append(f"- Firmware torque limit {SV['limit']*100:.0f}% -> {SV['tau_lim_each']:.3f} N*m per servo -> safety factor on holding torque {SV['sf']:.1f}x")
md.append(f"- Maximum closing force at the faceplate edge (lever {SV['lever']*1000:.0f} mm, both servos): F = 2 tau_lim / L = **{SV['pinch']:.1f} N**\n")
md.append("Design target: measured closing force <= 15 N with the force gauge (S35), plus stall detection (reverse within 200 ms), hold-to-run closing (HLM-005), and a mechanical release (ACT-004). The force figure is an engineering target for a hobby build, not a certified limit: never test closing on a person's face; the face stays clear by procedure.\n")
# open detent (ACT-004, cad/faceplate_hinge.scad): holds the faceplate open unpowered, but must stay
# far below what the torque-limited servos can pull off without tripping stall detection
OPEN_DEG = 75
DETENT_R = 0.022                                   # m, magnet radius from hinge axis (CAD)
tau_g75 = fp_mass_g / 1000 * 9.81 * R_CG * math.cos(math.radians(OPEN_DEG))
tau_det_min = 3 * tau_g75
stall_each = 0.20 * stall_6 * 9.81 / 100           # N*m per servo at the 20 % stall-detect load
tau_det_max = 0.5 * 2 * stall_each                 # keep breakaway <= half the combined stall-detect torque
md.append(f"**Open detent (ACT-004).** Gravity torque at {OPEN_DEG} deg open: m g r cos({OPEN_DEG}) = {tau_g75:.3f} N*m. "
          f"Detent holding torque must be >= 3x that ({tau_det_min:.3f} N*m) and <= half of what both servos deliver at the 20 % "
          f"stall-detect load ({tau_det_max:.3f} N*m), so closing from the detent never trips stall detection. "
          f"With the magnet at r = {DETENT_R*1000:.0f} mm this is a pull-off force of **{tau_det_min/DETENT_R:.1f}-{tau_det_max/DETENT_R:.1f} N**. "
          f"Set it with the printed gap in `detent_block` (cad/) and measure with the force gauge in S36.\n")
calc["detent"] = dict(tau_g=tau_g75, lo=tau_det_min, hi=tau_det_max, f_lo=tau_det_min / DETENT_R, f_hi=tau_det_max / DETENT_R)
# shoulder pod (DEC-001 / ACT-003, cad/shoulder_pod.scad): one servo per pod, same torque limit
POD_DIM = (0.070, 0.070, 0.030)                    # m (CAD)
POD_WALL, POD_INFILL, PLA_RHO = 0.0012, 0.15, 1240 # m, fraction, kg/m3 (PLA ~1.24 g/cm3)
pod_vol = POD_DIM[0] * POD_DIM[1] * POD_DIM[2]
pod_area = 2 * (POD_DIM[0] * POD_DIM[1] + POD_DIM[0] * POD_DIM[2] + POD_DIM[1] * POD_DIM[2])
pod_mass = (pod_area * POD_WALL + (pod_vol - pod_area * POD_WALL) * POD_INFILL) * PLA_RHO + 0.015  # +15 g LEDs/diffuser
POD_CG = 0.041                                     # m, pivot to CG (35 mm + 6 mm ear offset, CAD)
pod_tau = pod_mass * 9.81 * POD_CG
_chest = open(os.path.join(ROOT, "firmware", "src", "chest.cpp")).read()
POD_LIMIT = int(re.search(r"POD_TORQUE_PERMILLE = (\d+)", _chest).group(1)) / 1000
POD_STALL = int(re.search(r"POD_STALL_PERMILLE = (\d+)", _chest).group(1)) / 1000
assert POD_STALL < POD_LIMIT, "pod stall threshold must be below the torque limit"
pod_lim = stall_6 * POD_LIMIT * 0.0980665
pod_sf = pod_lim / pod_tau
pod_edge = pod_lim / 0.076                         # force at the pod's front edge (76 mm lever)
pod_25 = pod_lim / 0.025                           # force 25 mm from the pivot
calc["pod"] = dict(mass_g=pod_mass * 1000, tau=pod_tau, sf=pod_sf, f_edge=pod_edge, f_25=pod_25, limit=POD_LIMIT)
md.append(f"**Shoulder pod (DEC-001, ACT-003).** Solid PLA+ block {POD_DIM[0]*1000:.0f} x {POD_DIM[1]*1000:.0f} x {POD_DIM[2]*1000:.0f} mm, "
          f"{POD_WALL*1000:.1f} mm walls, {POD_INFILL*100:.0f} % infill, + 15 g lighting: m ~ **{pod_mass*1000:.0f} g** (estimate; weigh the print). "
          f"Lifting torque at the {POD_CG*1000:.0f} mm CG: {pod_tau:.3f} N*m; one servo at the pod torque limit of {POD_LIMIT*100:.0f} % "
          f"(firmware/src/chest.cpp, stall threshold {POD_STALL*100:.0f} %) gives {pod_lim:.3f} N*m, "
          f"safety factor {pod_sf:.1f}x. Pinch force between pod and pauldron: **{pod_edge:.1f} N** at the front edge (76 mm) but "
          f"**{pod_25:.0f} N** 25 mm from the pivot, because force rises as the lever shortens. So the pauldron must enclose the zone within 25 mm "
          f"of the pivot (no finger access there), and T-POD-1 measures the force at the edge; "
          f"the pod needs only {pod_tau/(stall_6*0.0980665)*100:.0f} % of stall torque to hold up, so the limit can go lower still if friction allows.\n")
md.append("## 4. Helmet ventilation and CO2\n")
md.append(f"Fan flow: NF-A4x10 5V PWM maximum airflow {FAN_NOMINAL_M3H} m3/h (Noctua specification; free-air value at 5000 rpm), derated x{SYSTEM_DERATE} for grilles and the helmet path (estimate), 2 parallel pairs -> Q = **{CO['Q_m3h']:.1f} m3/h = {CO['Q_lpm']:.0f} L/min**. Helmet air volume ~{CO['vol']} L -> air exchanged every {CO['exch_s']:.1f} s.\n")
md.append("Steady-state CO2 rise with the faceplate closed and fans as the only exchange (well-mixed box model): dC = G / Q, where G is the wearer's CO2 production (typical physiology ranges, estimates).\n")
md.append("| Activity | G (L/min CO2) | Rise (ppm) | Helmet CO2 (ppm, ambient 420) |\n|---|---:|---:|---:|")
for r in CO["rows"]:
    md.append(f"| {r[0]} | {r[1]} | {r[2]:.0f} | {r[3]:.0f} |")
md.append("\n**Finding:** with the faceplate closed, fan-only ventilation keeps CO2 below the 2500 ppm limit only at rest; standing and walking exceed it. Therefore: (1) a closed faceplate is allowed seated/resting, and for standing poses only while the measured CO2 stays below the limit (passive mouth grille required); (2) JARVIS warns at 1500 ppm and auto-opens at 2500 ppm (SEN-007); (3) a fan that stops (tach = 0) opens the faceplate; (4) a passive mouth grille adds exchange - real values must be measured in S38. Reference: occupational CO2 exposure limits are commonly 5000 ppm (8-h TWA); we stay well below.\n")
md.append("## 5. Back module thermal\n")
md.append(f"Heat released inside the back module: Jetson ~12 W + carrier 2 W + regulator losses {rails['B20']['avg']*0.1:.1f} W + misc 1 W = {BT['P']:.1f} W. Exhaust flow (2 x NF-A4x10 derated) = {BT['Q']*3600:.1f} m3/h.\n")
md.append(f"Air temperature rise dT = P / (rho c_p Q) = {BT['P']:.1f} / (1.2 x 1005 x {BT['Q']:.5f}) = **{BT['dT']:.1f} K**. Acceptable; PETG/ASA frame required near the Jetson heatsink (PLA softens ~55-60 C).\n")
md.append("## 6. Human heat load (the real limit)\n")
md.append(f"1 MET = 58.2 W/m2; for a 1.9 m2 body, 1 MET ~= {H['met_w']:.0f} W. Walking ~{H['walk_met']} MET -> metabolic heat ~{H['heat']:.0f} W (80% as heat). Armor blocks most convection and sweat evaporation.\n")
md.append(f"PCM vest: assume ~{H['pcm_kg']} kg of PCM (estimate) x latent heat ~{H['pcm_latent']/1000:.0f} kJ/kg (typical PCM range, estimate) = {H['pcm_kg']*H['pcm_latent']/1000:.0f} kJ -> ~{H['pcm_w']:.0f} W over 1 hour, i.e. it offsets only part of the heat. **Conclusion:** sessions of ~30 min with breaks, monitored by SEN-002 (suit temperature/humidity) with JARVIS reminders; measure in S47.\n")
md.append("## 7. Voltage drop in the harness\n")
md.append("R = rho_wire x 2L (go and return). Copper resistance per AWG from standard tables.\n")
md.append("| Branch | AWG | L (m) | I (A) | R loop (Ohm) | Drop (V) | Drop % |\n|---|---:|---:|---:|---:|---:|---:|")
for r in calc["vdrop"]:
    md.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]:.3f} | {r[5]:.3f} | {r[6]:.1f}% |")
md.append("\nAll branches stay under 3%. 18 AWG for long 5 V LED runs is the deciding choice.\n")
# fuse coordination (ratings from step S19; blade fuses HDW-006)
FUSES = [("B20 main (after the PD trigger)", 7.5, rails["B20"]["peak"] / rails["B20"]["v"]),
         ("L5 buck input", 5.0, rails["L5"]["peak"] / rails["L5"]["eff"] / rails["B20"]["v"]),
         ("LED5 buck input", 3.0, rails["LED5"]["peak"] / rails["LED5"]["eff"] / rails["B20"]["v"]),
         ("S6 buck input", 3.0, rails["S6"]["peak"] / rails["S6"]["eff"] / rails["B20"]["v"])]
ESTOP_CONTACT_A = 3.0   # Eaton M22-K01 NC block, DC-13 at 24 V (datasheet); the E-stop carries LED5 and S6 input current
md.append("### Fuse coordination\n")
b20_pk_a = rails["B20"]["peak"] / rails["B20"]["v"]
md.append(f"USB-C cable rating: B20 computed peak {b20_pk_a:.2f} A " + ("exceeds the 3 A of a cable without an e-marker, so PWR-013 (5 A e-marked) is required.\n" if b20_pk_a > 3 else "is within 3 A.\n"))
if b20_pk_a > 3 and "PWR-013" not in C:
    errors.append("B20 peak exceeds 3 A: a 5 A e-marked USB-C cable must be in the BOM")
md.append("Rule: fuse >= 1.25 x computed peak current (no nuisance blows) and the B20 source itself is limited to 5 A by the PD contract. 18 AWG silicone wire carries these currents with margin (manufacturer ampacity tables; check your wire's rating).\n")
md.append("| Fuse (S19) | Rating A | Computed peak A | Ratio |\n|---|---:|---:|---:|")
for name, rating, i_pk in FUSES:
    md.append(f"| {name} | {rating} | {i_pk:.2f} | {rating / i_pk:.1f}x |")
    if rating < 1.25 * i_pk:
        errors.append(f"fuse '{name}' {rating} A is below 1.25 x the computed peak {i_pk:.2f} A")
md.append("")
md.append(f"E-stop contacts (PWR-009) carry the LED5 and S6 buck input current directly (Pololu pulls EN up to VIN, so switching EN would not fail safe). Contact rating {ESTOP_CONTACT_A} A DC-13 at 24 V (Eaton M22-K01):\n")
md.append("| Contact | Fuse ahead A | Computed peak A | Rating / peak |\n|---|---:|---:|---:|")
for name, rating, i_pk in FUSES:
    if name.split()[0] in ("LED5", "S6"):
        md.append(f"| {name} | {rating} | {i_pk:.2f} | {ESTOP_CONTACT_A / i_pk:.1f}x |")
        if ESTOP_CONTACT_A < 1.5 * i_pk:
            errors.append(f"E-stop contact {ESTOP_CONTACT_A} A < 1.5 x peak {i_pk:.2f} A on {name}")
        if rating > ESTOP_CONTACT_A:
            errors.append(f"fuse ahead of the E-stop contact on {name} ({rating} A) is above the contact rating")
md.append("")
md.append("## 8. CAN bus load\n")
md.append(f"Worst-case classic CAN frame with 8 data bytes and bit stuffing ~{BITS} bits.\n")
md.append("| Traffic | frames per msg x rate | frames/s |\n|---|---|---:|")
for name, a, b in CN["rows"]:
    md.append(f"| {name} | {a} x {b} Hz | {a*b} |")
md.append(f"| **Total** | | **{CN['fps']}** |\n")
md.append(f"Bus = {CN['fps']} x {BITS} = {CN['kbps']:.0f} kbit/s -> **{CN['load']:.0f}% of 500 kbit/s** (keep < ~50%). The thermal image dominates; it can be sent as 8-bit to halve the load.\n")
# ---- finishing materials from painted area (S11/S12 coat schedule)
CAN_M2 = 10 * 0.0929          # 10 sq ft per 12 oz can per coat: low end of retail listings (RESEARCH_LOG)
OVERSPRAY = 1.3               # curved, small parts waste more than a flat panel (estimate)
painted = {c["id"]: c["area_cm2"] * c["qty"] / 1e4 for c in comps if c["id"].startswith(("ARM", "DEC")) and "area_cm2" in c}
A_out = sum(painted.values())
A_gold = painted.get("ARM-002", 0) + painted.get("ARM-024", 0) + 0.25 * painted.get("ARM-023", 0)
A_red = A_out - A_gold
COATS = [("Filler primer (S11)", "FAB-004", A_out, 3), ("Gloss black base (S12)", "FAB-005", A_out, 2),
         ("Metallic silver (S12)", "FAB-005", A_out, 2), ("Candy red (S12)", "FAB-005", A_red, 3),
         ("Gold (S12)", "FAB-005", A_gold, 3), ("1K gloss clear (S12)", "FAB-005", A_out, 3),
         ("Matte black inner surfaces (S12)", "FAB-005", A_out, 1)]
fin_rows, cans_by = [], defaultdict(int)
for name, fab, area, coats in COATS:
    n = math.ceil(area * coats * OVERSPRAY / CAN_M2)
    fin_rows.append((name, fab, area, coats, n)); cans_by[fab] += n
md.append("## 8b. Finishing materials\n")
md.append(f"Painted outer area (ARM-*, DEC-*) = **{A_out:.2f} m2** (red {A_red:.2f}, gold {A_gold:.2f}). Coverage {CAN_M2:.2f} m2 per 12 oz can per coat "
          f"(10 sq ft, low end of the 8-12 sq ft retail figure), x{OVERSPRAY} overspray on curved parts (estimate).\n")
md.append("| Coat | BOM line | Area m2 | Coats | Cans |\n|---|---|---:|---:|---:|")
for r in fin_rows:
    md.append(f"| {r[0]} | {r[1]} | {r[2]:.2f} | {r[3]} | {r[4]} |")
md.append(f"| **Total** | | | | **{sum(cans_by.values())}** |\n")
for fab, n in cans_by.items():
    if C[fab]["qty"] < n:
        errors.append(f"{fab} buys {C[fab]['qty']} cans but the coat schedule needs {n}")
calc["finish"] = dict(area=A_out, cans=dict(cans_by))
md.append("## 9. Cost\n")
md.append(f"Total {money(total)} (suit only {money(total_suit)}); +{SHIPPING_FRACTION*100:.0f}% shipping allowance {money(total*SHIPPING_FRACTION)}. See [BOM](BOM.md).\n")
with open(D("docs", "ENGINEERING_CALCS.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md))

# --------------------------------------------------------------------------- part-level expansion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts as parts_mod
PARTS, PSUM, perr = parts_mod.expand(C)
SEG_NOTES = {k: v["note"] for k, v in json.load(open(D("data", "segmentation.json"))).items()}
errors.extend(perr)
KIND_ORDER = ["printed", "fastener", "textile", "wire", "connector", "crimp", "cable", "passive", "consumable"]
pm = ["# Part-level BOM\n",
      "Generated by `tools/build.py` from `data/segmentation.json`, `data/harness.json`, `data/support_parts.json` and the "
      "rendered STLs. Every line below hangs under a component in the [BOM](BOM.md) (the *parent*). Quantities are for the "
      "whole suit. Do not edit this file by hand.\n",
      "## Totals\n",
      f"- **{PSUM['lines']}** part lines, **{PSUM['pieces']:,}** individual pieces (plus wire, elastic and hook-and-loop by length)",
      f"- **{PSUM['printed']}** printed pieces, about **{PSUM['printed_mass_kg']} kg** of printed parts (armor panels share the armor mass from the area calculation; CAD parts from mesh volume x {parts_mod.PLA_DENSITY} g/cm3 x {parts_mod.FILL_FRACTION} fill, an estimate)",
      f"- Fastening: {PSUM['inserts']} M3 heat-set inserts (armor + CAD parts), {PSUM['screws']} M3x8 screws for armor joints, {PSUM['magnets']} magnets, "
      f"{PSUM['chicago']} Chicago screw sets, {PSUM['keys']} printed splice keys, {PSUM['ladder']} strap anchors, {PSUM['elastic_m']} m elastic, {PSUM['hookloop_m']} m hook-and-loop",
      f"- Harness: {PSUM['runs']} wire runs; wire by gauge (incl. {round((parts_mod.WIRE_SPARE - 1) * 100)} % spare): "
      + ", ".join(f"{k} AWG {v} m" for k, v in PSUM['wire_m'].items())
      + "; crimp contacts: " + ", ".join(f"{v} x {k}" for k, v in PSUM['crimps'].items()) + f"; about {PSUM['heatshrink']} heat-shrink sleeves",
      "- Filament in finished parts by material: " + ", ".join(f"{k} {v} kg" for k, v in sorted(PSUM['filament_kg'].items()))
      + f" (x{parts_mod.FILAMENT_ALLOWANCE} allowance checked against FAB-001 / FAB-002 / FAB-007)",
      "",
      "BOM coverage is checked at build time: the magnets, inserts, Chicago screws and filament needed here must not exceed what the "
      "BOM buys (STR-009, HDW-002, HDW-007, FAB-001/002/007).\n",
      "Where a number comes from a rule (fill fraction, wire spare, one insert per bolted joint) the rule is named at the top "
      "of `tools/parts.py`. Armor panel splits are a design proposal to be re-checked against the scan-fitted CAD in S04.\n"]
by_parent = defaultdict(list)
for p_ in PARTS:
    by_parent[p_["parent"]].append(p_)
for cid in [c["id"] for c in comps if c["id"] in by_parent]:
    rows_ = sorted(by_parent[cid], key=lambda p_: (KIND_ORDER.index(p_["kind"]), p_["id"]))
    pm.append(f"## {cid} - {C[cid]['name']}\n")
    if cid in SEG_NOTES:
        pm.append(SEG_NOTES[cid] + "\n")
    pm.append("| Part | Name | Kind | Qty | Material / bought in | Mass g (each) | Attach |\n|---|---|---|---:|---|---:|---|")
    for p_ in rows_:
        q = p_["qty"]
        qs = (f"{q:g} {p_['unit']}" if p_["unit"] != "pcs" else f"{q:g}")
        mat = p_.get("material") or p_.get("bought_in", "")
        pm.append(f"| `{p_['id']}` | {p_['name']} | {p_['kind']} | {qs} | {mat} | {p_.get('mass_g', '')} | {p_.get('attach', '')} |")
    pm.append("")
pm.append("## Support parts (SUP)\n")
pm.append("| Part | Name | Qty | Why |\n|---|---|---:|---|")
for p_ in PARTS:
    if p_["id"].startswith("SUP-"):
        pm.append(f"| `{p_['id']}` | {p_['name']} | {p_['qty']} | {p_.get('note', '')} |")
pm.append("\nAttach codes: b = M3 insert + M3x8 screw, m = magnet pair, r = Chicago screw, k = printed splice key, "
          "s = strap anchor, e = elastic (cm), h = hook-and-loop (cm), g = glued.\n")
with open(D("docs", "PARTS.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(pm))
with open(D("parts.csv"), "w", newline="", encoding="utf-8") as f:
    w_ = csv.writer(f)
    w_.writerow(["id", "parent", "name", "kind", "qty", "unit", "material", "bought_in", "mass_g_each", "print_h_each", "attach"])
    for p_ in PARTS:
        w_.writerow([p_["id"], p_["parent"], p_["name"], p_["kind"], p_["qty"], p_["unit"], p_.get("material", ""),
                     p_.get("bought_in", ""), p_.get("mass_g", ""), p_.get("print_h", ""), p_.get("attach", "")])
PARTS_BY_COMP = {cid: [[p_["id"], p_["name"], p_["kind"], p_["qty"], p_["unit"], p_.get("mass_g", "")] for p_ in v] for cid, v in by_parent.items()}

# --------------------------------------------------------------------------- viewer bundle
def jsonable_rails():
    out = []
    for rid, r in P["rails"].items():
        out.append(dict(id=rid, name=r["name"], v=r["v"], avg=round(r["avg"], 2), peak=round(r["peak"], 2), limit_w=r["v"] * r["limit_a"]))
    return out


bundle = dict(
    meta=meta,
    components=comps,
    steps=steps,
    diagrams={k: dict(title=meta["diagrams"][k]["title"], svg=v) for k, v in DIAGRAMS.items()},
    parts=PARTS_BY_COMP,
    parts_sum=PSUM,
    budget=dict(by_sub={k: round(v, 2) for k, v in cost_by_sub.items()}, total=round(total, 2), suit=round(total_suit, 2),
                shipping=round(total * SHIPPING_FRACTION, 2), listing=round(listing_total, 2), estimate=round(estimate_total, 2)),
    calcs=dict(rails=jsonable_rails(), run_a=round(P["run_a"], 2), run_b=round(P["run_b"], 2), mass_kg=round(M["total_g"] / 1000, 2),
               head_kg=round(M["head_g"] / 1000, 2), seg={k: round(v / 1000, 2) for k, v in M["seg"].items()}, pinch_n=round(SV["pinch"], 1),
               can_load=round(CN["load"], 1), co2=[[r[0], round(r[3])] for r in CO["rows"]], armor_kg=round(A["total_g"] / 1000, 2)),
)
tpl = open(D("viewer", "src", "index.html"), encoding="utf-8").read()
css = open(D("viewer", "src", "style.css"), encoding="utf-8").read()
js = open(D("viewer", "src", "app.js"), encoding="utf-8").read()
data_js = json.dumps(bundle, separators=(",", ":")).replace("</", "<\\/")
out = tpl.replace("/*__CSS__*/", css).replace("/*__DATA__*/", "window.SUIT=" + data_js + ";").replace("/*__APP__*/", js)
with open(D("index.html"), "w", encoding="utf-8") as f:
    f.write(out)

# --------------------------------------------------------------------------- report
print(f"components: {len(comps)}  steps: {len(steps)}  total: {money(total)}  suit: {money(total_suit)}")
print(f"mass: {M['total_g']/1000:.1f} kg  head: {M['head_g']/1000:.2f} kg  armor: {A['total_g']/1000:.2f} kg")
print(f"A15 avg {P['rails']['A15']['avg']:.1f} W -> {P['run_a']:.1f} h | B20 avg {P['rails']['B20']['avg']:.1f} W -> {P['run_b']:.1f} h")
print(f"schedule: {calc['schedule']['hands']} h hands-on, {calc['schedule']['printer']} h printer, critical chain {calc['schedule']['path_h']} h")
print(f"parts: {PSUM['lines']} lines, {PSUM['pieces']:,} pieces, {PSUM['printed']} printed")
print(f"faceplate pinch {SV['pinch']:.1f} N  CAN {CN['load']:.0f}%  helmet CO2 rest {CO['rows'][0][3]:.0f} ppm")
# hand-written docs quote the budget: refresh the generated blocks inside them
def fill(doc, tag, body):
    path = os.path.join(ROOT, doc)
    txt = open(path).read()
    pat = re.compile(r"(<!-- generated:%s -->)(.*?)(<!-- /generated:%s -->)" % (tag, tag), re.S)
    if not pat.search(txt):
        errors.append(f"{doc}: missing <!-- generated:{tag} --> block")
        return
    new_txt = pat.sub(lambda m: m.group(1) + body + m.group(3), txt)
    if new_txt != txt:
        open(path, "w").write(new_txt)

rows = ["| Subsystem | Cost |", "|---|---:|"] + [f"| {SUB[k]['name']} | {money(v)} |" for k, v in cost_by_sub.items()]
rows += [f"| **Total** | **{money(total)}** |", f"| Suit only (no tools) | {money(total_suit)} |",
         f"| With {SHIPPING_FRACTION*100:.0f} % shipping allowance | {money(total*(1+SHIPPING_FRACTION))} |"]
fill("docs/MASTER_PROJECT.md", "cost", "\n" + "\n".join(rows) + "\n")
MILESTONES = [("M0", ["P0"]), ("M1", ["P1"]), ("M2", ["P2"]), ("M3", ["P3"]), ("M4", ["P4", "P5"]),
              ("M5", ["P6", "P7", "P8"]), ("M6", ["P9", "P10"]), ("M7", ["P11", "P12"]), ("M8", ["P13"])]
SCH = calc["schedule"]
srows = ["| Milestone | Hands-on h | Printer h | Weeks at %d h/week |" % SCH["hpw"], "|---|---:|---:|---:|"]
for m, phs in MILESTONES:
    hh = sum(SCH["by_phase"][x][0] for x in phs); ph = sum(SCH["by_phase"][x][1] for x in phs)
    srows.append(f"| {m} | {hh} | {ph} | {hh / SCH['hpw']:.1f} |")
srows.append(f"| **Total** | **{SCH['hands']}** | **{SCH['printer']}** | **{SCH['weeks']:.0f}** |")
fill("docs/MASTER_PROJECT.md", "schedule", "\n" + "\n".join(srows) + "\n")
fill("docs/PROGRESS.md", "total", f"{money(total)} total / {money(total_suit)} suit only (generated from BOM)")
for w_ in warnings:
    print("WARN", w_)
for e in errors:
    print("ERROR", e)
sys.exit(1 if errors else 0)
