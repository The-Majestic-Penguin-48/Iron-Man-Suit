# MK1 suit — master project document — rev 0.1.0 (2026-12-17)

This is the top-level document. It links every other artifact and records the decisions, risks,
plan and progress. Component IDs (`HUD-001`, `ACT-004` …) are the same in the
[3D model](../index.html), the [BOM](BOM.md), the [assembly manual](ASSEMBLY_MANUAL.md), the
[calculations](ENGINEERING_CALCS.md), the firmware and JARVIS.

## 1. Vision and scope

Build a wearable, Iron Man-inspired suit that looks the part and has real, working systems: a local
AI assistant with voice and an augmented-reality HUD, sensors, battery monitoring, animated lighting,
a motorised faceplate and decorative moving shoulder pods. It is a costume engineered like a product:
every part specified, sourced, costed, placed in 3D and assembled by a numbered procedure.

**In scope:** 3D-printed armor fitted to a body scan, load-bearing undersuit and hip belt, two-bank
USB-C power, Jetson computer, CAN-bus body network, AR glasses HUD, cameras and sensors, local
voice assistant, LED effects, servo faceplate and pods, active ventilation and a cooling vest.

**Out of scope (permanently):** flight, strength assistance or exoskeleton actuation, armour
protection claims, any functional weapon, laser, projectile or emitter (see [SAFETY §11](SAFETY.md)).

**Out of scope (rev 0.1):** waterproofing, public-event certification, custom PCBs (perfboard and
breakouts first), leg electronics beyond boot lights.

## 2. Requirements (top level)

| ID | Requirement | Verified by |
|---|---|---|
| R1 | Wearer can don with help in < 10 min and remove helmet in < 10 s, torso < 60 s | S16, S17 |
| R2 | Runtime ≥ 60 min of normal use | ENGINEERING_CALCS §1 (3.9 h compute / 5.3 h systems, estimate), S47 |
| R3 | Total suit mass ≤ 18 kg, head-borne ≤ 1.8 kg | ENGINEERING_CALCS §2 (15.3 kg / 1.21 kg, estimate), S16 |
| R4 | All voice commands in JARVIS_ARCHITECTURE §3 work offline | S39, S46 |
| R5 | HUD shows power, CO2, temperatures, alerts, detections without blocking central vision | S41 |
| R6 | Faceplate closes only with hold-to-run, ≤ 15 N edge force, always openable by hand | S35, S36 |
| R7 | Helmet CO2 stays below 2500 ppm in every permitted use, enforced automatically | S38 |
| R8 | No rail above 20 V, every branch fused, hardware E-stop for all motion and light | S19, S20 |
| R9 | 3D model, BOM and manual always consistent (one data source, build fails on a broken ID) | `tools/build.py`, CI |
| R10 | Weapon-styled parts are non-functional props | design review, SAFETY §11 |

## 3. System architecture

```
Bank A (86.4 Wh) ─PD 15 V─► Jetson Orin Nano Super ─USB─► hub ESP32-S3 ─CAN─► HELMET · CHEST · ARM_L · ARM_R
                                  │  ├─ XREAL One HUD (DP→HDMI→adapter)        nodes (ESP32-S3 each)
                                  │  ├─ cameras (USB), XVF3800 mic array (USB)
                                  │  └─ I2S amplifier + speaker
Bank B (86.4 Wh) ─PD 20 V─► fuse board ─► master switch ─► INA260s ─► bucks: L5 logic · LED5 lights · S6 servos
                                                         E-stop (NC) disables LED5 and S6 bucks in hardware
```

Details: power and data diagrams `docs/diagrams/D-POWER.svg`, `D-BUS.svg`, helmet layout
`D-HELMET.svg`, faceplate safety logic `D-FACEPLATE.svg`, doffing `D-DOFF.svg`. Software:
[JARVIS_ARCHITECTURE.md](JARVIS_ARCHITECTURE.md). Firmware: [firmware/README.md](../firmware/README.md).

### Subsystem cost (from the BOM, rev 0.1.0)

<!-- generated:cost -->
| Subsystem | Cost |
|---|---:|
| Armor shells | $12.00 |
| Structure & load bearing | $329.00 |
| Power | $510.58 |
| Computing & data bus | $446.80 |
| Heads-up display | $560.00 |
| Helmet electronics | $134.51 |
| Sensors & cameras | $219.11 |
| Audio & voice | $66.94 |
| Lighting & effects | $106.65 |
| Actuators & mechanisms | $99.98 |
| Cooling & ventilation | $309.85 |
| Decorative (non-functional) weapon styling | $0.00 |
| Hardware & wiring consumables | $128.00 |
| Fabrication materials | $923.82 |
| Workshop tools & safety equipment | $694.00 |
| **Total** | **$4,541.24** |
| Suit only (no tools) | $3,847.24 |
| With 8 % shipping allowance | $4,904.54 |
<!-- /generated:cost -->

$2,271.80 of the total is backed by listings seen during research (2026-12-17); $1,883.00 is estimate.
Prices move: re-check before buying (BOM `price_checked` column).

## 4. Key decisions (ADR log)

| ADR | Decision | Why | Alternatives rejected |
|---|---|---|---|
| 001 | One JSON data source → generated 3D model, BOM, manual, calcs | keeps IDs and numbers consistent; CI catches drift | separate spreadsheets and CAD notes |
| 002 | Jetson Orin Nano Super 8 GB as the main computer | local LLM + STT + vision on one board, CUDA, $249 | Raspberry Pi 5 (no usable GPU for local LLM + vision); laptop (weight, heat) |
| 003 | Two commercial USB-C PD power banks, compute isolated on its own bank | protected cells, airline-legal 86.4 Wh each, no custom battery work; servo/LED transients cannot brown out the Jetson | bare Li-ion pack + BMS (needs professional review); single bank |
| 004 | Bank A at 15 V, not 20 V, into the Jetson's 9–20 V jack | margin against PD tolerance at the jack's maximum | 20 V (at the limit); 12 V (not offered by every bank) |
| 005 | CAN bus with one ESP32-S3 per body region | robust differential bus through the suit, few wires through joints, local safety logic | I2C across the body (noise, length); Wi-Fi (latency, reliability) |
| 006 | Helmet node owns breathing safety; acts without Jetson or hub | the most serious hazard gets the simplest, most independent controller | safety only in JARVIS |
| 007 | LLM is read-only; actions only via fixed grammar + safety gate | mis-recognition or hallucination cannot move anything; testable | LLM tool-calling for actuation |
| 008 | XREAL One AR glasses for the HUD | real see-through display, 84 g, available retail | custom optics (huge effort); phone-in-helmet (weight, no see-through) |
| 009 | Feetech STS3215 serial bus servos at 6 V with 25 % torque limit | position + load feedback for stall detection, daisy-chain bus, cheap | PWM hobby servos (no feedback) |
| 010 | Hold-to-run faceplate closing, magnetic open detent, manual release | pinch and entrapment are the main mechanism hazards | voice-only close; spring-closed faceplate |
| 011 | Closed faceplate only at rest; auto-open at 2500 ppm CO2 | CO2 model (ENGINEERING_CALCS §4) shows fans alone are not enough while active | assume fans suffice |
| 012 | FDM printing (Bambu P1S) in PLA+/PETG, PETG/ASA near heat | home-workshop feasible, iterate fast | EVA foam (less precise for fitted hard armor); fibreglass (hazardous) |
| 013 | No 2K isocyanate clear coats | respiratory sensitiser needs supplied air | 2K clear |
| 014 | Shoulder pods at 12 % torque limit (faceplate stays 25 %) | pods need ~2 % to lift; pinch force near the pivot is ~3x the edge force (ENGINEERING_CALCS §3) | same 25 % as the faceplate |
| 015 | HUD via Jetson DP → HDMI → powered HDMI-to-USB-C adapter | NVIDIA: no video over the dev kit's USB-C; XREAL: HDMI sources need a powered adapter | custom carrier with DP Alt Mode mux (NVIDIA says unsupported) |
| 016 | Guided voice preflight with a live E-stop test before every session | the checklist only works if it is actually done; JARVIS records it and the buddy dashboard shows it | paper checklist only |
| 017 | Battery retention by screwed-down bars, not hook-and-loop | a 630 g bank must not leave its cradle in a fall | hook-and-loop straps |

## 5. Risk register

| # | Risk | L | I | Mitigation | Owner/step |
|---|---|---|---|---|---|
| K1 | HUD chain (Jetson DP → HDMI → powered HDMI→USB-C adapter → One) doesn't work or the adapter is unavailable | M | H | bench test S32 **before** buying the rest of HUD; fallback: USB-C DP-alt glasses on a USB-C DP source, or a small HDMI viewfinder | S32 |
| K2 | Power bank won't hold 15 V PD under Jetson load | L | H | test S18 with meter; alternative bank on the list | S18 |
| K3 | Helmet CO2 too high even at rest | M | H | mouth grille, bigger fans, keep faceplate open; feature disabled if gate G5 fails | S38 |
| K4 | Heat limits sessions below 30 min | H | M | PCM vest, vents, breaks; accept shorter sessions | S47 |
| K5 | Speech recognition poor with fans running | M | M | XVF3800 processing, fan speed during listening, push-to-talk fallback | S40 |
| K6 | Jetson memory insufficient for STT + LLM + vision | M | M | smaller models, unload LLM when idle (JARVIS_ARCHITECTURE §5) | S39 |
| K7 | Fit problems from scan error | M | M | scan-fit test prints before full prints (S04/S05) | S05 |
| K8 | Print time and failure rate blow the schedule | H | L | batch printing, spare filament, accept 2–3 months for P2 | P2 |
| K9 | Price changes / stock-outs | M | L | alternatives listed per BOM line; buy long-lead items after gates | BOM |
| K10 | Firmware placeholders wrong (servo registers, calibration) | M | M | bench bring-up S35 reads back registers before mounting | S35 |
| K11 | Wearer pushes past safe limits | M | H | buddy rule, auto-actions, session reminders, test gates | SAFETY |
| K12 | Umbilical needs > 30 N to separate (several USB-C plugs, ~8–20 N each by spec range) | M | M | measure in S34; one USB hub in the helmet or tested magnetic adapters; service loop so normal doffing never needs separation (cad/README.md) | S34 |

L/I = likelihood / impact (L low, M medium, H high).

## 6. Roadmap

| Milestone | Phases / steps | Exit criterion | Indicative spend |
|---|---|---|---|
| M0 Workshop ready | P0 (S01–S02) | gate G0; printer qualified | tools $694 |
| M1 Digital fit | P1 (S03–S05) | armor CAD fitted, layout clearances OK | scan service or app |
| M2 Armor shells | P2 (S06–S12) | all armor printed, finished, painted | filament/finishing ~$644 |
| M3 Unpowered suit | P3 (S13–S17) | gate G1 | structure ~$269 |
| M4 Power + compute bench | P4–P5 (S18–S25) | gates G2, part of G3 | power + compute ~$925 |
| M5 Sensors, lights, helmet | P6–P8 (S26–S34) | gate G3 | ~$1,107 |
| M6 Mechanisms + cooling | P9–P10 (S35–S38) | gates G4, G5 | ~$410 |
| M7 Software + integration | P11–P12 (S39–S44) | gate G6 | — |
| M8 Qualified MK1 | P13 (S45–S48) | gates G7, G8 | — |

Time per milestone (estimates from `data/steps.json`; the manual has per-step times):

<!-- generated:schedule -->
| Milestone | Hands-on h | Printer h | Weeks at 10 h/week |
|---|---:|---:|---:|
| M0 | 14 | 12 | 1.4 |
| M1 | 50 | 0 | 5.0 |
| M2 | 91 | 210 | 9.1 |
| M3 | 26 | 0 | 2.6 |
| M4 | 40 | 0 | 4.0 |
| M5 | 47 | 10 | 4.7 |
| M6 | 23 | 5 | 2.3 |
| M7 | 33 | 0 | 3.3 |
| M8 | 12 | 0 | 1.2 |
| **Total** | **336** | **237** | **34** |
<!-- /generated:schedule -->

Buying order: tools and printer first; then power and compute bench parts; **HUD only after S32
passes on a borrowed or returnable unit**; mechanisms after the helmet prints fit.

## 7. Progress

See [PROGRESS.md](PROGRESS.md) for the live tracker. Per-component purchase/install status lives in
`data/status.json` and is editable from the 3D model (Status colour mode, BOM tab).

## 8. How to change the design

1. Edit `data/components.json` / `data/steps.json` / `data/meta.json`.
2. Run `python3 tools/build.py` (fails on broken IDs, prints mass/power/CO2 summary).
3. If a safety threshold changes, update `jarvis/config.yaml`, `firmware/include/protocol.h` and
   [SAFETY.md §4](SAFETY.md) together; `pytest` checks they agree.
4. Commit; CI rebuilds, checks generated files are committed, runs tests and compiles firmware.

## Appendix A — body measurements (fill in at S03)

Measure in the base layer you will wear under the suit, standing relaxed. Millimetres.

| # | Measurement | Value |
|---|---|---|
| 1 | Height | |
| 2 | Head circumference (above brows) | |
| 3 | Head length (glabella to back) | |
| 4 | Head width (above ears) | |
| 5 | Chin to crown | |
| 6 | Neck circumference | |
| 7 | Shoulder width (acromion to acromion) | |
| 8 | Chest circumference | |
| 9 | Chest depth | |
| 10 | Waist circumference | |
| 11 | Hip circumference | |
| 12 | Torso length (C7 to waist) | |
| 13 | Front torso (sternal notch to waist) | |
| 14 | Upper arm length (acromion to elbow) | |
| 15 | Forearm length (elbow to wrist) | |
| 16 | Biceps circumference (flexed) | |
| 17 | Forearm circumference (max) | |
| 18 | Wrist circumference | |
| 19 | Hand length / width | |
| 20 | Inseam (crotch to floor) | |
| 21 | Thigh circumference (max) | |
| 22 | Knee circumference | |
| 23 | Calf circumference (max) | |
| 24 | Ankle circumference | |
| 25 | Foot length / width (in the boots you will use) | |

Also record: interpupillary distance (for the HUD), glasses prescription (if you wear glasses, check XREAL's prescription-insert
option for the One before buying), dominant hand.
