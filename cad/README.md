# CAD — functional printed parts (rev 0.1.0)

Parametric OpenSCAD sources for the parts that have to *work*: hinge, servo mount, release, detent,
fan mounts, lighting housings and cable strain relief. The armor shells themselves are fitted to the
wearer's body scan in S03–S05 (separate, scan-based CAD) and are not in this folder.

All sizes that come from bought parts are at the top of [`lib/common.scad`](lib/common.scad), marked
*verify*. **Measure your actual parts with calipers and edit there before printing**; then print
one test piece of each fit (bearing pocket, insert hole, ring seat) and tune `clr`/`brg_press`.

| File | Parts (STL in `stl/`) | Component IDs | Material |
|---|---|---|---|
| [`faceplate_hinge.scad`](faceplate_hinge.scad) | `face_hinge_boss`, `face_arm_hub`, `face_horn_adapter`, `face_servo_cradle`, `face_detent_block`, `face_pull_tab` (×2, mirror for the right side) | ACT-001, ACT-004, ACT-005, ARM-002 | PETG, 5 walls, 40 % gyroid |
| [`fan_mount_40.scad`](fan_mount_40.scad) | `fan_helmet` (×4, curved foot + finger guard), `fan_back` (×2) | CLG-002, CLG-003 | PETG |
| [`arc_reactor.scad`](arc_reactor.scad) | `reactor_body`, `reactor_diffuser`, `reactor_retainer` | LGT-001, LGT-005 | body PETG/ASA, diffuser white PETG 1 mm |
| [`palm_repulsor.scad`](palm_repulsor.scad) | `palm_bezel`, `palm_cap` (×2) | LGT-003, SEN-006 | PETG |
| [`umbilical_clamp.scad`](umbilical_clamp.scad) | `umbilical_base`, `umbilical_lid` | HLM-004 | PETG |
| [`helmet_interior.scad`](helmet_interior.scad) | `hud_brow_bar`, `hud_stalk`, `hud_pad` (TPU 95A), `cable_clip` (×4), `eye_led_channel` (×2, **black**) | HUD-004, HLM-003 | PETG; pad TPU |
| [`shoulder_pod.scad`](shoulder_pod.scad) | `shoulder_pod`, `shoulder_pod_base` (×2, mirror for the right side) | DEC-001, ACT-003 | pod PLA+ (decorative), base PETG |
| [`forearm_emitter.scad`](forearm_emitter.scad) | `emitter_body`, `emitter_diffuser` (×2 each) | DEC-002 (holds a 6-LED cut of LGT-002) | body PLA+; diffuser white/opal PETG, or 2 mm opal acrylic cut to 106 × 21 mm |
| [`back_flap.scad`](back_flap.scad) | `back_flap` (×2, mirror one in the slicer) | DEC-004 | PLA+ |
| [`back_frame.scad`](back_frame.scad) | `back_plate_lower`, `back_plate_upper`, `back_retention_bar` (×4), `back_splice` (×3) | STR-004 (holds PWR-001/002, CMP-001, PWR-005/006/007/012, CMP-003, CLG-003) | PETG or ASA — **not PLA** |

![Faceplate hinge assembly](img/faceplate_hinge.png)

Regenerate every STL and preview image:

```bash
bash cad/build.sh
```

Then check that every part fits the printer bed (TLS-001, 256 mm cube, 5 mm edge margin) and is a closed
solid; CI runs the same check on freshly rendered parts:

```bash
python3 tools/check_stl.py
```

The `cm3` column it prints is *solid* volume. Printed mass is lower (walls + infill): roughly 35–50 % of
solid volume × 1.24 g/cm³ for PLA+ at 15–20 % infill, more for the 40 % infill hinge parts.

## Faceplate hinge — how it works

Along the hinge axis, from the helmet shell inwards:

1. **Hinge boss** — bonded inside the temple; an M3 × 30 socket screw is the axle, clamped by a nut in the boss (as on 3D-printer idlers; the 623ZZ inner races are clamped, the outer races turn).
2. **Arm hub** — two 623ZZ bearings pressed in (with a 4 mm spacer between the inner races). Its ear bolts to the faceplate edge.
3. **Horn adapter** — screwed to the servo's round horn.
4. **Servo cradle** — the STS3215 is zip-tied in; three posts carry it back to the shell outside the arm's swept volume.

**Coupling and manual release (ACT-004).** A 3 mm steel dowel slides in a bore in the arm hub, pushed by a small spring into a hole in the horn adapter: hub and servo turn together. A 1.2 mm cable from the dowel runs to the **pull tab** recessed at the right jaw. Pulling it withdraws the dowel; the faceplate is then free on its bearings and lifts by hand, whatever the servo is doing and with or without power. Re-engage by lining up the holes (the dowel snaps in).

**Open detent.** A disc magnet in the arm hub meets the magnet in the **detent block** at 75°. Pull-off force target **3.9–14.1 N** at 22 mm radius (ENGINEERING_CALCS §3: ≥ 3× the gravity torque, ≤ half the servos' stall-detect torque). Adjust with the printed gap `g` and check with the force gauge in S36.

## Back module frame

![Back frame assembly](img/back_frame.png)

Two 240 mm wide plates (each fits a 256 mm bed) joined across the seam by three splice bars on the
wearer side. Lower plate: two battery cradles and a 20 mm grid of M3 insert bosses for the power
board. Upper plate: Jetson standoffs over vent slots, two 40 mm fan seats, a boss strip for the hub.
25 mm webbing slots on both sides take the vest straps (STR-002); the two slots on the bottom edge
take the hip belt (STR-003).

* **Battery retention is a positive latch.** Each Anker 737 sits in a cradle sized from Anker's
  listed 155.7 × 54.6 × 49.5 mm plus 0.8 mm per side (Anker's service page lists 155.8 × 54.5 ×
  48.8 mm; the clearance covers both). Two printed bars per battery screw down onto posts with M3
  thumbscrews, over a 2 mm foam pad. Hook-and-loop may be added for rattle, never as the only
  retention. The cradle's port end is open so the USB-C cables leave straight, without a tight bend.
* **Jetson hole pattern is an assumption.** NVIDIA's user guide gives the developer kit's overall
  size (100 × 79 × 21 mm) but not the mounting-hole coordinates; these are in the carrier board design
  files. The standoffs use the older Jetson Nano kit's 86 × 58 mm pattern and are slotted ±3 mm. Lay
  your board on a printout of `back_plate_upper` (or measure) before printing, and edit `jet_holes`.
* **Power board grid.** The fuse block, bucks, INA260s and transceiver have hole patterns that
  differ by vendor, so the plate offers a regular M3 grid; mount each board on a small printed
  adapter or directly where its holes land on 20 mm pitch.
* **Heat.** Use PETG or ASA. The vent slots under the Jetson and the fan openings line up with the
  vents in the back plate armor (ARM-011); check in T-SYS-1 that the Jetson does not throttle with
  the armor closed.

## HUD limiter and eye LEDs

![Helmet interior parts](img/helmet_interior.png)

* The XREAL glasses are worn normally; the **HUD limiter** (brow bar + slotted stalk + TPU pad) only
  stops them creeping forward/up inside the helmet. It must never clamp them to the shell: when the
  helmet is lifted off, the glasses stay on the face. Set `stalk_l` and `hud_gap` (2 mm free play) with
  the wearer in S33. Cable clips route the glasses cable to the umbilical clamp.
* **Eye LED channels** hold a 5-LED segment (60 LED/m, 16.7 mm pitch) on the outer edge of each eye
  lens, facing outward, with an 8 mm opaque baffle on the wearer side. Print in black; check in a dark
  room that no LED is visible from the eye position (T-FACE-1).

## Shoulder pod (decorative)

![Shoulder pod raised](img/shoulder_pod.png)

A **solid** block with closed relief rings on its face: no bores, no openings, no springs, nothing that
can be launched (SAFETY.md §11). It pivots on the same M3 axle + 623ZZ hardware as the faceplate and is
lifted ~35° by an STS3215 at a 12 % torque limit (`firmware/src/chest.cpp`) through a faceplate-style `horn_adapter` on the pivot axis.
The rear ears start 2 mm above the pod's underside so their corners clear the base when raised. The
pod/pauldron gap is a pinch point like the faceplate: torque limit and stall detection apply (stall threshold 8 %, below the limit),
and T-POD-1 checks it with the force gauge.

## Design issues found while modelling (actions)

1. **Umbilical pull-out force.** The helmet umbilical carries several USB plugs. USB-C connectors are rated for an unmating force of 8–20 N each when new and 6–20 N after 10,000 cycles (connector datasheets, e.g. [Molex Type-C](https://mouser.com/pdfdocs/MolexUSBType-C.pdf), [GCT USB4081](https://www.tme.com/Document/62b8a4b76242b0b55a3f12c4f2ea315d/USB4081-spec.pdf)), so three plugs could need 24–60 N, more than the < 30 N break-away target in HLM-004. Actions, in order of preference: (a) measure the real pull-out force in S34 with the force gauge; (b) if it is over 30 N, combine the helmet USB devices behind one small USB hub so only one data plug crosses the junction, or use magnetic break-away USB adapters for the low-speed devices (camera, mic) after testing them; (c) keep a 0.9 m service loop so that lifting the helmet off never *needs* the junction to separate — the break-away is for snags, not for normal doffing. The `umbilical_clamp` takes the pull on the cable jackets so the connectors inside the helmet are never the weak point.
2. **Axle hardware.** 623ZZ bearings have a 3 mm bore; ISO shoulder screws with M3 threads have a 4 mm shoulder. The design therefore uses a plain M3 socket screw as the axle (inner races clamped), and the BOM entry ACT-005 is updated accordingly.
3. **Servo mounting.** The servo cannot be held by the helmet's inner surface alone (that side faces the head). The cradle stands on three posts bonded to the shell; the fourth corner is left out because it would sit in the arm's swept volume.

## Forearm emitter (decorative light bar)

![Forearm emitter](img/forearm_emitter.png)

DEC-002 is a **light bar, not an emitter**: a 6-LED piece cut from the LGT-002 strip lies on a 6 mm floor
under a 2 mm diffuser. The nose is solid plastic, so nothing points out of the front; light leaves only
through the top window. The diffuser slides in from the rear end, which then sits against the gauntlet
(ARM-023), so the gauntlet holds it in; a dot of glue is fine if yours rattles. Two M3 heat-set inserts in
the floor bolt it to the gauntlet, and the strip's wires leave through the slot at the rear into the arm
bay. The strip width (10.2 mm) and thickness (3 mm) are typical for 60 LED/m RGBW strip: measure yours and
change `strip_w`/`strip_t` before printing. Brightness is capped in firmware like every other zone
(SAFETY.md §4).

## Back flaps (static)

![Back flap on a stand-in for the back plate](img/back_flap.png)

Static panels (DEC-004): they do not move in v1, so they have no hinge, spring or actuator. Corners have a
6 mm radius because people standing behind the wearer can walk into them. Each flap stands 6 mm off the back
plate (ARM-011) on two posts with M3 heat-set inserts; the screws go through ARM-011 from the inside. Place them
so they do **not** cover the fan intake or exhaust openings in ARM-011 (the air path in SAFETY.md §5 and
T-VENT-1): the 6 mm gap is for the look and for panel airflow, not a substitute for clear fan openings.

## Not yet modelled

The armor shells themselves, which are fitted to the wearer's scan in S04. Everything with a mechanical or safety function now has a
parametric source here; every part still needs its bought-part dimensions measured before printing.
