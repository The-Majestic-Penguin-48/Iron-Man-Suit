# Progress tracker

Per-component purchase/install status: `data/status.json` (edit from the 3D model's BOM tab with
"Copy status JSON", paste into the file, run `python3 tools/build.py`).

## Overall

| Area | State | Notes |
|---|---|---|
| Research & specification | ✅ rev 0.1.0 | 99 components, prices for 2026-12-17; see RESEARCH_LOG |
| 3D engineering model | ✅ | `index.html`, all components clickable, linked to BOM and manual; private hosted copy on claude.ai (owner's account) |
| BOM | ✅ | <!-- generated:total -->$4,119.49 total / $3,425.49 suit only (generated from BOM)<!-- /generated:total --> |
| Assembly manual | ✅ | 48 steps, 14 phases, 5 diagrams |
| Engineering calculations | ✅ | power, mass, torque, CO2, thermal, voltage drop, CAN load |
| Safety requirements | ✅ | SAFETY.md with thresholds and test gates G0–G8 |
| JARVIS software | ✅ simulation | 60 tests pass; runs `--sim`; not yet on a Jetson |
| Firmware | ✅ compiles | hub + 4 nodes build for ESP32-S3; not yet on hardware |
| CI | ✅ | data build, generated-file check, tests, firmware build, host logic tests |
| Functional-part CAD | ✅ first pass | 8 OpenSCAD files / 26 STLs: faceplate hinge set, fan mounts, reactor, palm bezel, umbilical clamp, back frame, HUD limiter, eye-LED channels, shoulder pod. Not yet printed; Jetson hole pattern unverified |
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

- **0.1.0+ (2026-12-17)** — CAD for the back module frame, HUD limiter, eye-LED baffles and shoulder
  pods; shoulder-pod torque limit lowered from 25 % to 12 % (stall threshold 8 %) after the pinch
  calculation (ENGINEERING_CALCS §3); test procedures for gates G2–G8.
- **0.1.0 (2026-12-17)** — first complete engineering package: data model, 3D viewer, BOM, manual,
  calculations, diagrams, JARVIS (simulation), firmware (compiles), safety document, CI.
