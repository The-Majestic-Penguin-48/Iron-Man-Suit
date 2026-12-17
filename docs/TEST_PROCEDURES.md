# Test procedures and record sheets — rev 0.1.0

Each procedure belongs to a gate in [SAFETY.md §12](SAFETY.md). Print the sheet, fill it in by hand
during the test, then copy the result into [PROGRESS.md](PROGRESS.md). A test that is not written down
did not happen. Any single failure = gate failed: fix, then repeat the **whole** procedure.

Equipment used across tests: USB-C PD meter, multimeter (TLS-004), force gauge 0–50 N (TLS-007),
stopwatch (phone), mannequin head (styrofoam or printed) sized to the wearer, outdoor air for CO2 reference.

---

## T-PWR-1 — Power bench (gate G2, steps S18–S21)

Setup: power board on a non-flammable surface, both banks charged, extinguisher within reach, adult present.

| # | Action | Pass criterion | Result | ✓ |
|---|---|---|---|---|
| 1 | PD meter between Bank A and HUSB238 set to 15 V; load 1.5 A | 14.25–15.75 V, stable 5 min | V = | |
| 2 | Same for Bank B at 20 V, load 2.5 A | 19.0–21.0 V, stable 5 min | V = | |
| 3 | Short-circuit test of each branch fuse with a 0.1 Ω power resistor (brief) | fuse opens, no damage, bank shuts down/recovers | | |
| 4 | E-stop pressed ×10 with LED5 and S6 loaded | both rails < 0.5 V within 100 ms, every time; L5 and A15 unaffected | /10 | |
| 5 | E-stop sense wire disconnected | hub reports `estop: 1` | | |
| 6 | 30 min load test (S21 profile) | no fuse opens; buck temperature < 70 °C; bank temperature < 45 °C | max °C = | |
| 7 | Measure buck efficiency at 2 A | record; update ENGINEERING_CALCS if < 85 % | η = | |

Tester: ______ Witness: ______ Date: ______ **G2 PASS / FAIL**

---

## T-BUS-1 — Electronics bench (gate G3, steps S25, S26, S32)

| # | Action | Pass criterion | Result | ✓ |
|---|---|---|---|---|
| 1 | `python -m jarvis.tools.buscheck --seconds 10 --sensors` | every node ≥ 4 heartbeats/s; plausible sensor values | | |
| 2 | Unplug the helmet node's CAN pair for 2 s, replug | buscheck shows HELMET missing then back; no other node drops | | |
| 3 | CO2 sensor outdoors (or by an open window) 10 min | 380–480 ppm | ppm = | |
| 4 | Breathe gently towards the CO2 sensor from 30 cm | reading rises within 30 s | | |
| 5 | HUD chain (S32): Jetson DP → HDMI → adapter → glasses, `python -m jarvis --sim --hud` | HUD readable for 15 min, no dropouts | | |
| 6 | Host logic tests: `g++ … test_face_logic.cpp` (firmware/README) and `python -m pytest -q` in jarvis/ | all pass | | |

Tester: ______ Witness: ______ Date: ______ **G3 PASS / FAIL**

---

## T-FACE-1 — Faceplate mechanism (gate G4, steps S35–S36)

Mannequin head in the helmet. **Never a person.** Servo calibration (`cal show`) stored.

| # | Action | Pass criterion | Result | ✓ |
|---|---|---|---|---|
| 1 | "close faceplate" without holding HLM-005 | refused ("hold the close button") | | |
| 2 | Hold HLM-005, "close faceplate"; release halfway | stops within 100 ms of release (video at 60 fps) ×10 | /10 | |
| 3 | Closing force at the faceplate lower edge (force gauge as the obstacle) | ≤ 15 N, ×5 | max N = | |
| 4 | Obstacle (finger-sized foam block) in the closing path | stall → reverse to OPEN within 200 ms, event `face_stalled` ×10 | /10 | |
| 5 | Manual release: pull tab, lift faceplate by hand, gloved | < 2 s, one hand, power on and off | s = | |
| 6 | Open detent pull-off force at the magnet radius | 3.9–14.1 N (ENGINEERING_CALCS §3) | N = | |
| 7 | Faceplate open, press E-stop | stays open (detent); state LIMP on HUD | | |
| 8 | Faceplate half-closed, press E-stop | does not fall closed further than 5° | | |
| 9 | Close (held), then stop the hub (unplug its USB from the Jetson) | hub SAFE → faceplate opens within 2 s | s = | |
| 10 | Close (held), then disconnect the helmet CAN pair | helmet node opens within 1 s on its own | s = | |
| 11 | Close (held), blow exhaled air (or a CO2 test gas) at the sensor until > 2500 ppm | opens, fans 100 %, event `auto_open why=co2` | | |
| 12 | Close (held), stop one fan by hand (gloved) | opens after ~2 s, `why=fan` | | |
| 13 | Close (held), unplug the CO2 sensor | opens within 16 s, `why=sensor`; close refused afterwards | s = | |
| 14 | Say "emergency" with the faceplate closed | opens, pods down, fans full | | |
| 15 | Buddy dashboard EMERGENCY button | same as 14 | | |

Tester: ______ Witness: ______ Date: ______ **G4 (faceplate part) PASS / FAIL**

### T-POD-1 — Shoulder pods (gate G4, step S37)

| # | Action | Pass criterion | Result | ✓ |
|---|---|---|---|---|
| 1 | "deploy pods" / "retract pods" with the arms in 6 positions (down, forward, up, out, crossed, behind) | no contact with helmet, head or shoulder | | |
| 2 | Block a pod by hand while raising | stops (`pod_stalled`), no pinch | | |
| 3 | Bus silence while raised | pods stow | | |
| 4 | Inspect pods | closed ends, no cavities that could hold anything, no springs | | |
| 5 | Force gauge at the pod front edge while raising against it | ≤ 5 N (calc 2.4 N at the 12 % limit, ENGINEERING_CALCS §3) | ____ N | |
| 6 | Try to put a finger between pod and pauldron within 25 mm of the pivot | not possible (pauldron covers it) | | |

---

## T-VENT-1 — Ventilation and CO2 (gate G5, step S38)

Wearer **seated**, buddy present, faceplate closed by hold-to-run, room 20–24 °C. Stop at once on any discomfort.

| # | Condition (5 min each) | Pass criterion | CO2 at end (ppm) | ✓ |
|---|---|---|---|---|
| 1 | Faceplate open, fans 60 % | < 1000 ppm | | |
| 2 | Faceplate closed, fans 60 %, seated quiet | **< 1500 ppm** (else closed faceplate stays disabled) | | |
| 3 | Faceplate closed, fans 100 %, seated quiet | < 1500 ppm | | |
| 4 | Faceplate closed, fans 60 %, talking/reading aloud | record; auto-open must work if > 2500 | | |
| 5 | Fans at 30 % | all four > 500 rpm | rpm = | |
| 6 | Back module closed, Jetson at full load 15 min | exhaust temperature rise ≤ 10 K (calc 6 K) | ΔT = | |

Record room CO2 before starting: ______ ppm. Model comparison: see ENGINEERING_CALCS §4, rest row (2105 ppm at rev 0.1.0, without mouth grille).

Tester: ______ Buddy: ______ Date: ______ **G5 PASS / FAIL**

---

## T-SYS-1 — Full system on a stand (gate G6, step S44)

| # | Action | Pass criterion | ✓ |
|---|---|---|---|
| 1 | `python -m jarvis.selftest` | PASS | |
| 2 | 60 min run, all lights idle, periodic commands | no resets, no missing nodes, energy estimate drifts < 10 % vs PD meter | |
| 3 | Every auto-open trigger of T-FACE-1 #9–#15 repeated with the suit fully assembled | all open | |
| 4 | Battery-low trigger: temporarily set `energy.bank_wh: 2` in config.yaml and restart JARVIS (the estimate reaches 10 % within ~5 min); restore afterwards | warning at 20 %, auto-open at 10 % | |
| 5 | Heat alarm: warm SEN-002 with a hair dryer on low to 36 °C (sensor only, at a distance) | alarm + auto-open | |

---

## T-WEAR-1 — Worn level 1, actuators disabled (gate G7, step S45)

Servo power unplugged (S6 disconnected), faceplate fixed open, pods stowed. 15 min, buddy present.

| # | Check | Pass criterion | ✓ |
|---|---|---|---|
| 1 | Donning time with helper | < 10 min | |
| 2 | Helmet removal by buddy | < 10 s | |
| 3 | Torso removal | < 60 s | |
| 4 | Walk 20 m on flat floor, sit, stand, turn | no rubbing, pinching or loss of balance | |
| 5 | Field of view: read a sign 3 m away left/right/down | visible without turning the torso | |
| 6 | Heat and comfort after 15 min | suit < 32 °C, wearer comfortable | |
| 7 | Voice commands with fans at 60 % | ≥ 9 of 10 recognised | |

## T-WEAR-2 — Worn level 2, full system (gate G8, steps S46–S47)

Prerequisites: G1–G7 passed. 30 min maximum, buddy with the dashboard, seated for any closed-faceplate period.

| # | Check | Pass criterion | ✓ |
|---|---|---|---|
| 1 | Closed-faceplate period seated, 5 min | CO2 stays < 1500 ppm | |
| 2 | Open → walk → stop → sit → close (held) | interlocks behave as on the stand | |
| 3 | Emergency drill: wearer says "emergency" at a random moment | opens, buddy reaches the wearer < 5 s | |
| 4 | Session reminder at 30 min | reminder heard; session ended | |
| 5 | Heat data recorded every 5 min | suit temperature, humidity, wearer's rating 1–5 | |

Record every abnormal event, however small, in PROGRESS.md.
