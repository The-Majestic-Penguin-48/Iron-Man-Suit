# Progress tracker

Per-component purchase/install status: `data/status.json` (edit from the 3D model's BOM tab with
"Copy status JSON", paste into the file, run `python3 tools/build.py`).

## Overall

| Area | State | Notes |
|---|---|---|
| Research & specification | ✅ rev 0.1.0 | 100 components, prices for 2026-12-17; see RESEARCH_LOG |
| 3D engineering model | ✅ | `index.html`, all components clickable, linked to BOM and manual; private hosted copy on claude.ai (owner's account) |
| BOM | ✅ | <!-- generated:total -->$4,541.24 total / $3,847.24 suit only (generated from BOM)<!-- /generated:total --> |
| Assembly manual | ✅ | 48 steps, 14 phases, 5 diagrams |
| Engineering calculations | ✅ | power, mass, torque, CO2, thermal, voltage drop, CAN load |
| Safety requirements | ✅ | SAFETY.md with thresholds and test gates G0–G8 |
| JARVIS software | ✅ simulation | 71 tests pass; runs `--sim`; not yet on a Jetson |
| Firmware | ✅ compiles | hub + 4 nodes build for ESP32-S3; not yet on hardware |
| CI | ✅ | data build, generated-file check, tests, firmware build, host logic tests |
| Functional-part CAD | ✅ first pass | 10 OpenSCAD files / 29 STLs: faceplate hinge set, fan mounts, reactor, palm bezel, umbilical clamp, back frame, HUD limiter, eye-LED channels, shoulder pod, forearm light bar, back flaps. Armor shells wait for the scan (S04). Not yet printed; Jetson hole pattern unverified |
| Jetson deployment | ✅ scripted | `deploy/jetson/setup.sh` (untested on a Jetson) |
| Purchasing | ⬜ not started | first buys: tools (P0) |
| Fabrication | ⬜ not started | |

## Gates

| Gate | Status | Date | Result / notes |
|---|---|---|---|
| G0 Workshop | ⬜ | | |
| G1 Unpowered fit | ⬜ | | |
| G2 Power bench | ⬜ | | |
| G3 Electronics bench | ⬜ | | |
| G4 Mechanisms bench | ⬜ | | |
| G5 Ventilation | ⬜ | | |
| G6 System | ⬜ | | |
| G7 Worn L1 | ⬜ | | |
| G8 Worn L2 | ⬜ | | |

## Measurements log

Record every measurement that replaces an estimate (RESEARCH_LOG §2), with the step, date and value,
then update `tools/build.py` constants or `data/components.json` and rebuild.

| Date | Step | Quantity | Estimate | Measured | Action |
|---|---|---|---|---|---|
| | | | | | |

## Changelog

- **0.1.0+ (2026-12-17, overnight)**
  - CAD: back-module frame, HUD limiter, eye-LED baffle channels, decorative shoulder pod; all
    parts re-rendered in CI with warnings as errors.
  - Fixes found by checking sources and cross-checking documents: fan airflow (8.9 m³/h for the PWM
    model, not 8.2); servo variant (ST3215-**7.4V**, not the 12 V model on the same page); servo
    adapter wiring (TX→TX, RX→RX per Waveshare); HUD adapter (must be a *powered* HDMI→USB-C);
    paint (1K clear only, as SAFETY.md already required); eye LEDs (2×5 px, hard 25 % cap in
    firmware); shoulder-pod torque limit 25 % → 12 % after the pinch calculation.
  - Verified against manufacturer/distributor pages: Anker 737 PDOs (15 V 3 A) and dimensions,
    Jetson size, XREAL One specs, SCD-41, MAX98357A, FSR, 74AHCT125, SN65HVD230, D36V50F6,
    Arducam B0196, XTC-3D, NF-A4x10 5V PWM.
  - **Part-level BOM** (docs/PARTS.md, parts.csv, viewer Parts tab): 355 part lines / 1,221 pieces under the
    101 components - 175 armor panels, 55 CAD prints, fasteners derived per joint, 20 wire runs with every
    conductor, connector and crimp, LED/fan/FSR passives. Its checks found real BOM gaps: magnets 40 -> 140,
    heat-set inserts 200 -> 400, Chicago screws added (HDW-007, 68 needed).
  - **Paint budget fix:** new calculation (ENGINEERING_CALCS 8b) from the 2.23 m2 painted area and the S11/S12 coat
    schedule needs ~48 spray cans; the BOM had ~$240 for all finishing. FAB-004/005 now counted in cans (+$278).
  - **Bus fix:** the 1.2 m arm branches were CAN stubs; the bus is now one chain run out and back through each
    limb. Helmet umbilical needs 8 pogo pins (CAN, L5, LED5, S6 x2, GND x2), not 5. Power never on JST-GH.
  - **Safety fix:** the E-stop was wired to the bucks' EN pins, which Pololu pulls up to VIN, so a press would
    not have turned them off. It now opens the LED5 and S6 input power (3 x NC contacts, 3 A fuses ahead of
    3 A-rated contacts); build check added.
  - LED strip pinned to one RGB type (Pololu 2527, 2 m); eye zone was RGBW by mistake. STL bed-fit check in CI.
  - CAD for the last decorative parts: forearm light bar (DEC-002, closed nose, light only through a
    top diffuser) and static back flaps (DEC-004, rounded corners, must not cover the fan openings).
  - JARVIS: guided "preflight" checklist with a live E-stop test; fixed a duplicated dashboard
    block and the "run diagnostics" intent. 71 tests.
  - Manual: time estimates per step (~336 h hands-on, ~237 h printing), scan validation, fit bands,
    stronger S18 battery test. Budget tables and schedule in the docs are now generated and the
    SAFETY.md threshold table is checked against config and firmware by tests.
- **0.1.0 (2026-12-17)** — first complete engineering package: data model, 3D viewer, BOM, manual,
  calculations, diagrams, JARVIS (simulation), firmware (compiles), safety document, CI.
