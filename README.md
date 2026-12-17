# Iron-Man-Suit — MK1 engineering project

A real, wearable, Iron Man-inspired suit, engineered as one connected system:

| Open this | What it is |
|---|---|
| [`index.html`](index.html) | **Interactive 3D engineering model.** Click any part → identification, assembly step, purchasing and technical data. Explode, X-ray, internal view, hide sections, highlight a phase or a manual step, search by name/ID, track purchase/install status. Open it in a browser (needs internet once for the 3D library). |
| [`docs/MASTER_PROJECT.md`](docs/MASTER_PROJECT.md) | Master project document: vision, architecture, decisions, risks, roadmap, progress. |
| [`docs/BOM.md`](docs/BOM.md) · [`bom.csv`](bom.csv) | Bill of materials with costs, sources, status and links to the model and manual. |
| [`docs/PARTS.md`](docs/PARTS.md) · [`parts.csv`](parts.csv) | Part-level BOM under each component: every printed armor panel, fastener, magnet, wire run, connector, crimp contact and small electronic part (1,200+ pieces), with build-time checks that the BOM buys enough of each. Also in the 3D model's **Parts** tab. |
| [`docs/ASSEMBLY_MANUAL.md`](docs/ASSEMBLY_MANUAL.md) | 48-step assembly manual (14 phases) with diagrams, safety checks, 3D links and time estimates per step (~340 h hands-on in total). |
| [`docs/ENGINEERING_CALCS.md`](docs/ENGINEERING_CALCS.md) | Power budget, runtime, mass, servo torque & pinch force, helmet CO₂, thermal, voltage drop, CAN bus load. |
| [`docs/SAFETY.md`](docs/SAFETY.md) · [`docs/TEST_PROCEDURES.md`](docs/TEST_PROCEDURES.md) | Safety requirements, test gates, and the procedures + record sheets for each gate. Read before any powered or worn test. |
| [`docs/JARVIS_ARCHITECTURE.md`](docs/JARVIS_ARCHITECTURE.md) · [`jarvis/`](jarvis/) | The suit's local AI assistant: architecture and working Python code (runs in simulation mode on any PC; say "preflight" for the guided pre-wear checklist). |
| [`firmware/`](firmware/) | ESP32-S3 firmware for the CAN hub and the four body nodes (PlatformIO; compiles for all five boards; host-tested faceplate safety logic). |
| [`cad/`](cad/) | Parametric OpenSCAD sources and STLs for the functional printed parts: faceplate hinge, servo cradle, manual release, open detent, fan mounts, arc reactor, palm bezel, umbilical clamp, back-module frame, HUD limiter, eye-LED baffles, and the decorative shoulder pod, forearm light bar and back flaps. Only the armor shells (fitted to your scan) are left. Rendered in CI. |
| [`deploy/jetson/`](deploy/jetson/) | Jetson setup script, systemd service and udev rule. |
| [`docs/RESEARCH_LOG.md`](docs/RESEARCH_LOG.md) | Sources, verified vs estimated facts, open questions. |

## One source of truth

Everything is generated from `data/`:

```
data/components.json   every component: ID, function, specs, price, supplier, 3D placement
data/steps.json        every assembly step: phase, prerequisites, parts installed/used
data/meta.json         subsystems, phases, power rails, diagrams
data/status.json       purchased / installed / tested status per component ID
data/segmentation.json every printed armor panel and how it attaches
data/harness.json      every wire run: conductors, gauge, length, connectors
data/support_parts.json resistors, capacitors, ferrules
        │
        └── python3 tools/build.py
              ├─ validates every cross-reference (fails on a broken ID)
              ├─ docs/BOM.md + bom.csv
              ├─ docs/PARTS.md + parts.csv (tools/parts.py)
              ├─ docs/ASSEMBLY_MANUAL.md
              ├─ docs/ENGINEERING_CALCS.md
              ├─ docs/diagrams/*.svg
              └─ index.html (3D model with all data inlined)
```

Change a component once in `data/components.json`, run the build, and the 3D model, BOM, manual and calculations all update together. Component IDs (e.g. `HUD-001`) are identical everywhere.

```bash
python3 tools/build.py
```

## Current status (rev 0.1.0)

Design and research phase; software runs in simulation and firmware compiles, nothing tested on hardware yet ([progress](docs/PROGRESS.md)). Nothing purchased yet. Start with phase P0 in the manual. The first purchase gates are the **HUD video-chain bench test (S32)** (Jetson DisplayPort → HDMI → powered HDMI-to-USB-C adapter → XREAL One; the Jetson has no video over USB-C) and the **power-bank 15 V check (S18)** (Anker lists a 15 V 3 A output; S18 confirms it holds under load). Buy the rest of those subsystems only after they pass.

Weapon-styled parts (shoulder pods, forearm emitters) are sealed decorative props with LED effects only. Nothing in this project launches, emits laser light or stores harmful energy.

## Try it without hardware

```bash
cd jarvis && pip install -e .[dev] && python -m pytest -q      # 71 tests
python -m jarvis --sim --text --no-llm                         # type: status, preflight, open faceplate ...
python -m jarvis.selftest --sim
```
