# Safety requirements and test gates — rev 0.1.0

Read this before any powered test and before anyone wears any part of the suit. The rules here
override convenience, schedule and appearance. If a rule blocks a feature, the feature changes.

The suit is a costume with electronics. It is **not** protective equipment: the armor has no impact
rating, the helmet is not a crash or hard hat, and nothing in it protects against heat, fire or falls.

## 1. Principles

1. **Low energy everywhere.** Two 86.4 Wh USB-C power banks (each below the 100 Wh airline limit), no
   rail above 20 V, every branch fused. No mains voltage in or near the suit.
2. **The safe state is passive.** Faceplate open, pods stowed, lights dim, nothing moving. Every
   failure (lost power, lost bus, lost computer, broken wire, failed sensor) leads there.
3. **Three independent layers.** Hardware (E-stop, fuses, mechanical release, detent) works with all
   software dead. Node firmware works with the Jetson dead. JARVIS adds supervision on top. No layer
   relies on a layer above it.
4. **Opening is never refused.** No software path can block or delay opening the faceplate.
5. **Closing needs a hand on a button.** The faceplate closes only while the wearer holds HLM-005
   (hold-to-run), at limited torque, with stall reversal.
6. **AI cannot actuate.** The language model only answers questions. Physical actions come only
   from a fixed command grammar (`jarvis/jarvis/intents.py`) through the safety gate
   (`jarvis/jarvis/safety.py`), then the hub, then node firmware, which re-checks.
7. **No weapons.** Weapon-styled parts are sealed decorative props with LED light effects only
   (section 11).
8. **Nobody wears untested mechanisms.** Every powered function passes its bench test and the test
   gates in section 12 before it is worn.
9. **Never alone.** Every worn session has a trained safety buddy (section 3).

## 2. Hazard register

| # | Hazard | Main causes | Controls | Verified in |
|---|---|---|---|---|
| H1 | CO2 build-up / insufficient air in the helmet | closed faceplate, fan failure, exertion | fan-only model shows only rest is acceptable (ENGINEERING_CALCS §4); SCD41 in helmet; warn 1500 ppm, auto-open 2500 ppm in firmware *and* JARVIS; fan tach watch; sensor-silent → open; passive mouth grille; closed faceplate only seated/standing still | S26, S38, S46 |
| H2 | Faceplate pinching face or fingers | servo closing on an obstruction | hold-to-run button; 25 % torque limit (7 N edge force calc, ≤ 15 N measured); stall → reverse in ≤ 200 ms; ≥ 15 mm face clearance; never test on a face | S35, S36 |
| H3 | Trapped in helmet | power loss, jammed servo, software crash | manual release lever (ACT-004) operable with gloves; magnetic open detent; helmet removable in < 10 s with break-away umbilical (< 30 N) | S17, S36, S45 |
| H4 | Heat stress | enclosed armor, exertion, warm room | PCM vest; suit temperature/humidity monitoring; 30-min session reminders; heat-index alarm; cool room; hydration; buddy watches for symptoms | S38, S47 |
| H5 | Reduced vision / falls | eye openings, HUD content, darkness | lens VLT ≥ 50 %; HUD centre kept clear; no stairs, traffic, crowds or driving in the suit; rear proximity sensor is an aid only; buddy guides | S41, S45 |
| H6 | Battery fire / overheating | damaged cell, short circuit | commercial power banks with protection; fused board; XT30 polarised connectors; no charging while worn; inspect before every session; retire swollen/crushed banks | S18, S19, S48 |
| H7 | Electric shock / burns from wiring | chafed insulation, shorts | ≤ 20 V only; silicone wire; strain relief; fuses sized to wire; no exposed conductors | S19, S43 |
| H8 | Uncommanded motion | software bug, noise, stuck command | rate limits; allow-list of commands; E-stop cuts S6 and LED5 in hardware; bus watchdogs | S35–S37, S44 |
| H9 | Hearing damage | loud TTS/alerts next to the ear | volume cap `max_in_helmet_volume`; no full-scale test tones | S28 |
| H10 | Photosensitive seizures / glare | strobing LEDs | no strobe modes exist (alert blink 0.7 Hz); global brightness cap | firmware `leds.h` |
| H11 | Neck strain | heavy helmet | head-borne mass ≤ 1.8 kg (calc 1.21 kg); move hardware to back module | S16, S45 |
| H12 | Overloading back/shoulders | 15 kg suit | hip-belt load path; mass budget; short sessions | S16 |
| H13 | Fabrication hazards | fumes, dust, solvents, solder, heat | section 10 | S01 |
| H14 | Being mistaken for a threat | weapon-like props in public | bright colours, no realistic weapon replicas, local event rules, no public wear with props | section 11 |

## 3. People and supervision

- **Wearer**: knows the emergency procedures, the E-stop, the manual release and the commands.
- **Safety buddy** (required for every worn test, every session): can remove the helmet unaided,
  knows where the E-stop and manual release are, watches for heat symptoms, holds a phone with the
  buddy dashboard open (`--dashboard`: live CO2/temperature/battery and an EMERGENCY button), stays
  within arm's reach while the faceplate is closed. The dashboard is an aid; eyes on the wearer come first.
- **Adult supervision required** for: soldering and power wiring (P4), first power-up of each
  subsystem, battery testing, spray painting, resin work, all worn tests (P13), any use of power tools.
- **Ask a professional** (electrical engineer / qualified electrician / occupational health advice)
  before: changing the battery architecture or using raw lithium cells, adding any rail above 20 V,
  making the suit for regular public wear or events, and if any wearer has a heart, breathing, or
  heat-tolerance condition (ask a doctor first).

## 4. Safety thresholds (single list; code must match)

| Parameter | Value | Where enforced |
|---|---|---|
| Helmet CO2 warning | 1500 ppm | JARVIS (`config.yaml`), firmware refuses to close at/above it |
| Helmet CO2 auto-open | 2500 ppm | helmet firmware (`protocol.h`) + JARVIS |
| CO2 sensor silent with faceplate closed | 15 s → open | helmet firmware |
| Helmet fan stopped (closed or part-closed) | < 500 rpm for 2 s → open | helmet firmware + JARVIS |
| Minimum fan duty | 30 % | firmware + JARVIS |
| Bus silence | 500 ms → node safe state | every node |
| Jetson silence | 1 s → hub broadcasts SAFE | hub |
| Suit interior temperature warning / alarm | 32 °C / 35 °C | JARVIS |
| Heat index alarm | 38 °C | JARVIS |
| Battery warning / auto-open | 20 % / 10 % | JARVIS |
| Session reminder | every 30 min | JARVIS |
| Faceplate torque limit | 25 % (≈ 7 N edge force calc) | helmet firmware |
| Faceplate stall reverse | 20 % load for 150 ms | helmet firmware |
| Faceplate closing force (measured) | ≤ 15 N | S35 test gate |
| Shoulder-pod torque limit | 12 % (≈ 2.4 N edge, 7 N at 25 mm calc) | chest firmware |
| Shoulder-pod stall stop | 8 % load for 150 ms | chest firmware |
| Shoulder-pod edge force (measured) | ≤ 5 N | T-POD-1 |
| Head-borne mass | ≤ 1.8 kg | design rule |
| Helmet removal time | < 10 s (buddy), < 60 s full torso | S17 drill |
| Umbilical break-away force | < 30 N | S34 |
| In-helmet volume | ≤ 0.6 of full scale | JARVIS |
| HUD clear centre | 30° | JARVIS HUD |
| Eye lens visible-light transmission | ≥ 50 % | lens purchase spec |
| LED brightness cap (all zones) | 150 of 255 | node firmware (`leds.h`) |
| Eye LED brightness cap (outward-facing, baffled) | 64 of 255 (25 %) | helmet firmware |

`jarvis/tests/test_protocol_sync.py` fails if firmware and `config.yaml` disagree on the CO2 and
fan thresholds, and `jarvis/tests/test_safety_doc.py` fails if this table disagrees with them. `config.load()` refuses to start if `faceplate_close_needs_button` is not `true`.

## 5. Faceplate and breathing rules

- Closed faceplate only while **seated or standing still**, never while walking. The CO2 model
  predicts ~7200 ppm when walking with fans only (ENGINEERING_CALCS §4).
- Measure real CO2 in S38 with the fans and mouth grille fitted. If resting CO2 with the faceplate
  closed exceeds 1500 ppm, the closed-faceplate feature stays disabled until ventilation improves.
- Never sleep, lie down or exercise with the faceplate closed.
- Any dizziness, headache, shortness of breath → open faceplate (voice "emergency", hand lever, or
  buddy), remove helmet, sit down in fresh air.

## 6. Electrical and battery rules

- Only the specified commercial USB-C power banks; no bare Li-ion/LiPo cells in this revision.
- Check PD voltages with a USB-C meter before connecting (S18). Bank A trigger set to 15 V.
- Fuse every branch at or below the wire rating; main fuse 7.5 A on B20. Fuses ahead of the E-stop contacts (LED5, S6: 3 A) must not exceed the contact rating (3 A DC-13); build.py checks this.
- The E-stop opens the buck **input power**, never an enable pin: Pololu EN pins are pulled up to VIN, so an open EN wire leaves the regulator running.
- Never charge banks inside the suit or while worn. Charge on a non-flammable surface, attended.
- Before every session (S48): inspect banks for swelling, heat at idle, damage; inspect connectors.
- E-stop test at the start of every session: press → LED5 and S6 dead (lights out, servos limp).

## 7. Heat stress

- Sessions ≤ 30 min, then ≥ 10 min with helmet off and torso opened (adjust after S47 data).
- Freeze the PCM vest packs before each session; room ≤ 24 °C for early tests.
- Drink water before and after; no worn tests when ill, tired or after alcohol.
- Warning signs (buddy watches): heavy sweating stops, confusion, dizziness, nausea, headache,
  flushed or very pale skin. Action: stop, remove helmet and torso, cool, call emergency services
  if confusion or collapse.

## 8. Vision, HUD and mobility

- Lens VLT ≥ 50 %; no mirrored or dark-tinted lenses indoors.
- The HUD never fills the central 30° of view except for critical alerts, and can be turned off by
  voice ("HUD off"); critical alerts still show.
- No stairs, ladders, roads, crowds, driving, cycling, or water in the suit.
- Rear proximity and object recognition are aids; they do not make walking in the suit safe.

## 9. Mechanical

- Pinch points (faceplate hinge, pods) have guards or ≥ 25 mm finger clearance where possible.
- Deburr and edge-seal all armor edges; no sharp printed edges against skin.
- Pods move only on command, stall-stop, and stow on any SAFE condition.

## 10. Fabrication hazards

- 3D printing: ventilated room, printer enclosure (P1S) with filter; no sleeping in the room while printing ABS/ASA.
- Sanding and filler dust: P2/P100 respirator, eye protection, wet sanding where possible.
- Paint: water-based or 1K aerosol paints outside or with extraction and an organic-vapour
  respirator (A2/OV cartridges). **Do not use 2K (isocyanate) clear coats** unless in a professional
  booth with supplied-air equipment: isocyanates are a serious respiratory sensitiser.
- Resin / epoxy: nitrile gloves, ventilation, no skin contact.
- Soldering: fume extraction, eye protection, lead-free solder preferred, hot iron in a stand.
- Heat-set inserts and hot glue: burn risk; use tools with stands.

## 11. Decorative weapons policy

- Shoulder pods and forearm "emitters" are hollow sealed covers. They contain LEDs only.
- Palm "repulsors" are LED rings and sound; nothing is emitted except visible light from LEDs
  under a diffuser, at capped brightness.
- No lasers of any class, no projectiles, launchers, springs that throw objects, compressed gas,
  pyrotechnics, flame or smoke effects, no high-intensity light aimed at people.
- Do not add any of the above in later revisions. Any change to these parts is reviewed against
  this section.

## 12. Test gates

A gate must pass, with results recorded in `docs/PROGRESS.md`, before work past it. Step-by-step
procedures and record sheets: [TEST_PROCEDURES.md](TEST_PROCEDURES.md).

| Gate | After step | Pass criteria | Unlocks |
|---|---|---|---|
| G0 Workshop | S01 | extinguisher (ABC), first-aid kit, ventilation, PPE present | fabrication |
| G1 Unpowered fit | S16, S17 | full range of motion; helmet off < 10 s, torso < 60 s by buddy | power work |
| G2 Power bench | S18–S21 | PD voltages correct; E-stop kills S6/LED5 10/10; 30 min load test in limits | compute & bus |
| G3 Electronics bench | S25, S26, S32 | buscheck PASS; CO2 sensor reads ~420 ppm outdoors; HUD chain works | helmet integration |
| G4 Mechanisms bench | S35–S37 | closing force ≤ 15 N; stall reverse ≤ 200 ms 10/10; hold-to-run stops on release 10/10; bus-silence → open; E-stop → detent holds open; manual release works with gloves | mechanisms in suit |
| G5 Ventilation | S38 | resting CO2 with faceplate closed < 1500 ppm, else closed-faceplate disabled; fans at 30 % give > 500 rpm | worn tests |
| G6 System | S44 | `python -m jarvis.selftest` PASS; every auto-open trigger tested on the stand | worn test level 1 |
| G7 Worn L1 | S45 | actuators disabled; 15 min worn, buddy present, no issues | worn test level 2 |
| G8 Worn L2 | S46, S47 | full system worn 30 min; no alarms unexplained; heat data recorded | normal use |

## 13. Emergency procedures

**Wearer feels unwell / any alarm:** say "emergency" (faceplate opens, pods stow, fans full), or pull
the manual release lever, sit down, buddy removes helmet.

**Faceplate will not open:** manual release lever (right jaw). If that fails, buddy removes the whole
helmet (umbilical breaks away).

**Electrical smell, smoke, heat from the back module:** press E-stop, buddy unclips the back module
and moves it away, power banks out; if a bank is burning, do not use water on a large lithium fire
near people: evacuate and call the fire service; small device fires per the extinguisher label.

**Heat illness signs:** stop immediately, remove helmet and torso armor, cool with water and air,
drink if conscious and able, call emergency services for confusion, collapse or no improvement.

**Fall:** do not stand up immediately; buddy checks; remove helmet; check for injury.

## 14. Pre-wear checklist (short form; full list in S48)

1. Batteries inspected, charged, cool. 2. E-stop test passes. 3. `python -m jarvis.selftest` PASS.
4. Manual release lever moves freely. 5. Fans spin (tach shown on HUD). 6. CO2 reading plausible.
7. Buddy briefed, phone charged. 8. Room cool, water ready. 9. Session timer started.

Say **"JARVIS, preflight"** to be walked through items 1–4 and 7–9 (`jarvis/checklist.py`): manual items need
"check" from the crew, the E-stop must actually be pressed and released, any failure aborts, and the
session timer restarts only on PASS. The buddy dashboard shows the result. Items 5–6 are part of its self test.
