# Assembly manual - Iron-Man-Suit rev 0.1.0

> Generated from `data/steps.json` + `data/components.json`. Every component ID links to the [BOM](BOM.md) and to the [3D model](../index.html).

Read [SAFETY.md](SAFETY.md) first. Steps marked with a worn test require a trained helper present.

## Phases

- **P0 Workshop & safety setup** - steps [S01](#s01), [S02](#s02) - ~14 h hands-on, ~12 h printing
- **P1 Body capture & digital fitting** - steps [S03](#s03), [S04](#s04), [S05](#s05) - ~50 h hands-on
- **P2 Armor fabrication & finishing** - steps [S06](#s06), [S07](#s07), [S08](#s08), [S09](#s09), [S10](#s10), [S11](#s11), [S12](#s12) - ~91 h hands-on, ~210 h printing
- **P3 Structure, strapping & unpowered fit** - steps [S13](#s13), [S14](#s14), [S15](#s15), [S16](#s16), [S17](#s17) - ~26 h hands-on
- **P4 Power system (bench)** - steps [S18](#s18), [S19](#s19), [S20](#s20), [S21](#s21) - ~19 h hands-on
- **P5 Compute & data bus (bench)** - steps [S22](#s22), [S23](#s23), [S24](#s24), [S25](#s25) - ~21 h hands-on
- **P6 Sensors & audio** - steps [S26](#s26), [S27](#s27), [S28](#s28) - ~14 h hands-on
- **P7 Lighting & effects** - steps [S29](#s29), [S30](#s30), [S31](#s31) - ~14 h hands-on, ~10 h printing
- **P8 Helmet electronics & HUD** - steps [S32](#s32), [S33](#s33), [S34](#s34) - ~19 h hands-on
- **P9 Actuators & mechanisms** - steps [S35](#s35), [S36](#s36), [S37](#s37) - ~17 h hands-on, ~5 h printing
- **P10 Cooling & ventilation** - steps [S38](#s38) - ~6 h hands-on
- **P11 Software (JARVIS) install** - steps [S39](#s39), [S40](#s40), [S41](#s41) - ~11 h hands-on
- **P12 System integration** - steps [S42](#s42), [S43](#s43), [S44](#s44) - ~22 h hands-on
- **P13 Testing, qualification & maintenance** - steps [S45](#s45), [S46](#s46), [S47](#s47), [S48](#s48) - ~12 h hands-on

## Time estimate

All times are **estimates** for a first build by one careful maker; replace them with your own as you go. Hands-on total: **~336 h** (about **34 weeks at 10 h/week**). Printer time: **~237 h**, from the armor mass at 45 g/h + 15 % reprints, plus the functional parts; it overlaps with hands-on work because P4-P6 bench electronics need no printed parts. Longest dependency chain (hands-on + printing in series): **~249 h**: [S01](#s01) -> [S02](#s02) -> [S04](#s04) -> [S09](#s09) -> [S11](#s11) -> [S12](#s12) -> [S29](#s29) -> [S30](#s30) -> [S31](#s31) -> [S33](#s33) -> [S36](#s36) -> [S44](#s44) -> [S45](#s45) -> [S46](#s46) -> [S47](#s47) -> [S48](#s48).

Printing runs for days: follow SAFETY.md section 10 (ventilated room, enclosed printer, no sleeping in the room while printing ABS/ASA).

## P0 - Workshop & safety setup

<a id="s01"></a>
### Step 1 (S01): Set up the workshop and safety equipment

**Objective:** A ventilated, fire-safe workspace with the tools every later step assumes.

**Also uses:** [TLS-002](BOM.md#tls-002), [TLS-003](BOM.md#tls-003), [TLS-004](BOM.md#tls-004), [TLS-005](BOM.md#tls-005), [TLS-006](BOM.md#tls-006), [TLS-007](BOM.md#tls-007)

**Tools:** TLS-006 Half-face respirator + organic-vapour/particulate cartridges, TLS-007 Force gauge (0-50 N) + ABC fire extinguisher + LiPo-safe bag

**Materials:** Shelving, ESD mat, extraction fan

**Time (estimate):** ~8 h hands-on

**Instructions:**

1. Choose a space with an openable window or extraction to outside for printing, soldering and painting.
2. Mount the ABC extinguisher by the exit; keep the LiPo-safe bag next to the battery bench.
3. Set up the electronics bench: bench supply (current limit ON by default), multimeter, soldering iron with fume extraction.
4. Create a project log (docs/PROGRESS.md) and a parts bin labelled with component IDs from this BOM.
5. Read SAFETY.md end to end; agree who your build/test buddy is (required for every worn test).

**Expected result:** Workspace ready; every tool from the TOOLS category present and checked.

**Safety checks:**
- Never charge or test batteries unattended.
- Painting with 2K clear coat needs proper respiratory protection - see SAFETY.md; use 1K clear if you cannot meet it.

**3D model:** [show the components of this step](../index.html#step-S01)

<a id="s02"></a>
### Step 2 (S02): Commission the 3D printer and qualify materials

**Objective:** Repeatable prints with known wall strength and dimensional accuracy.

**Complete first:** [S01](#s01)

**Also uses:** [TLS-001](BOM.md#tls-001), [FAB-001](BOM.md#fab-001), [FAB-002](BOM.md#fab-002), [HDW-002](BOM.md#hdw-002), [FAB-007](BOM.md#fab-007)

**Tools:** TLS-001 3D printer - Bambu Lab P1S, TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** FAB-001, FAB-002

**Time (estimate):** ~6 h hands-on + ~12 h printer

**Instructions:**

1. Assemble and calibrate TLS-001 per Bambu Lab instructions (flow, pressure advance, bed level).
2. Print a 50 mm calibration cube in PLA+ and PETG; record X/Y/Z error in docs/PROGRESS.md (target < 0.2 mm).
3. Print a 100 x 100 mm test panel at the armor profile: 4 perimeters @ 0.4 mm (1.6 mm wall), 3 top/bottom layers, 10% gyroid. Weigh it and record g/cm2 - this replaces the mass estimate in ENGINEERING_CALCS.
4. Print a heat-set insert test block, install 5 x HDW-002 inserts, torque an M3 screw until failure - record pull-out.
5. Print a 2-part tongue-and-groove seam coupon and bond it with epoxy: this is the joint used on every shell.

**Expected result:** Measured material properties logged; printer reliable for 10+ hour prints.

**Safety checks:**
- Enclosed printing for PETG/ASA; ventilate (ASA/ABS emit styrene).

**3D model:** [show the components of this step](../index.html#step-S02)

## P1 - Body capture & digital fitting

<a id="s03"></a>
### Step 3 (S03): Capture the wearer's body

**Objective:** Accurate body geometry so every shell fits with the planned clearances.

**Complete first:** [S01](#s01)

**Also uses:** [STR-001](BOM.md#str-001)

**Materials:** Phone with a 3D-scan app or a borrowed scanner; tape measure

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Wear the base layer (STR-001) and the cooling vest (CLG-001) and load vest (STR-002) if already owned - armor must fit over these, not over skin.
2. Take a full-body scan in an A-pose (arms ~30 deg out) and a separate head scan with the hair as it will be worn.
3. Take 25 tape measurements (list in docs/MASTER_PROJECT.md, Appendix A) to check the scan scale.
4. Any scanner that exports OBJ/STL will do (phone LiDAR or photogrammetry app, handheld scanner, or a scanning service). Phone-app accuracy claims are vendor claims with no independent test found during research, so the scan is validated, not trusted: measure 6 circumferences on the scan (head, neck, chest, waist, upper arm, forearm) and compare with the tape. Rescan if any differs by more than 10 mm or 2 %.
5. Scale the scan uniformly so the tape height matches; never stretch one axis.
6. Export the scans as OBJ/STL to cad/scans/ (not committed if large - keep a backup).
7. Update data/meta.json wearer_reference.height_m; the 3D viewer layout is for 1.80 m until real CAD replaces it.

**Expected result:** Scaled body + head meshes that agree with tape measurements within 1%.

**3D model:** [show the components of this step](../index.html#step-S03)

<a id="s04"></a>
### Step 4 (S04): Fit and segment the armor CAD

**Objective:** Every armor part (ARM-*) scaled to the scan, with clearances, seams, mounting bosses and print-bed-sized sections.

**Complete first:** [S02](#s02), [S03](#s03)

**Also uses:** [ARM-001](BOM.md#arm-001), [ARM-002](BOM.md#arm-002), [ARM-003](BOM.md#arm-003), [ARM-010](BOM.md#arm-010), [ARM-011](BOM.md#arm-011), [ARM-012](BOM.md#arm-012), [ARM-013](BOM.md#arm-013), [ARM-014](BOM.md#arm-014), [ARM-020](BOM.md#arm-020), [ARM-021](BOM.md#arm-021), [ARM-022](BOM.md#arm-022), [ARM-023](BOM.md#arm-023), [ARM-024](BOM.md#arm-024), [ARM-030](BOM.md#arm-030), [ARM-031](BOM.md#arm-031), [ARM-032](BOM.md#arm-032), [ARM-033](BOM.md#arm-033), [DEC-001](BOM.md#dec-001), [DEC-002](BOM.md#dec-002), [DEC-004](BOM.md#dec-004)

**Materials:** Blender / Fusion / similar; armor base meshes

**Time (estimate):** ~40 h hands-on

**Instructions:**

1. Import the scan into your CAD tool; place each armor mesh over it.
2. Offset: >= 15 mm head clearance, >= 45 mm eye-to-faceplate (HUD-001 needs it), >= 10 mm elsewhere over the vest/cooling vest.
3. Split parts to fit 256 mm cubes (TLS-001) with tongue-and-groove seams placed on hidden edges.
4. Before printing any large part, print fit bands: a 20 mm tall ring of the helmet's inner surface at brow height and a 20 mm slice of one forearm and one thigh piece, 2 walls, 0 % infill (about 1 hour each). Try them on over the base layer and cooling vest; correct the offsets in CAD until they fit, then print the real parts.
5. Add bosses for HDW-002 inserts, magnet pockets (STR-009), strap slots and cable channels; name each file with its component ID, e.g. cad/ARM-010_chest_A.stl.
6. Check the viewer's internal view against your CAD for collisions with the back module and helmet electronics (S05).

![D-HELMET](diagrams/helmet.svg)

**Expected result:** A complete set of print-ready STLs named by component ID.

**Safety checks:**
- Eye openings must give the visibility required in SAFETY.md (test with a printed helmet mock-up before finishing).

**3D model:** [show the components of this step](../index.html#step-S04)

<a id="s05"></a>
### Step 5 (S05): Check internal layout and clearances

**Objective:** Prove that every internal component physically fits before you print 8 kg of plastic.

**Complete first:** [S04](#s04)

**Also uses:** [STR-004](BOM.md#str-004), [CMP-001](BOM.md#cmp-001), [PWR-001](BOM.md#pwr-001), [PWR-002](BOM.md#pwr-002), [HUD-001](BOM.md#hud-001), [ACT-001](BOM.md#act-001)

**Materials:** This 3D model (internal view)

**Time (estimate):** ~6 h hands-on

**Instructions:**

1. Open the viewer, switch to Internal view and use Explode to inspect the back module and helmet.
2. Model the real sizes of CMP-001, PWR-001/002, ACT-001 and HUD-001 in your CAD and check against the shell inner surfaces.
3. Verify the faceplate swing envelope (75 deg) does not hit the glasses, camera or brow.
4. Verify the back module (STR-004) stack depth is <= 90 mm so the back plate does not stick out: cad/back_frame.scad gives about 57 mm to the top of the battery retention bars (4 mm plate + 49.5 mm battery + foam pad + 5 mm bar); add the armor wall and an air gap.
5. Record any changes in data/components.json (dimensions/location) and re-run tools/build.py so the BOM, manual and model stay in sync.

![D-HELMET](diagrams/helmet.svg)

![D-POWER](diagrams/power.svg)

**Expected result:** Clash-free layout; data/components.json updated.

**3D model:** [show the components of this step](../index.html#step-S05)

## P2 - Armor fabrication & finishing

<a id="s06"></a>
### Step 6 (S06): Print the helmet shell and faceplate

**Objective:** Helmet parts printed, bonded and test-fitted on the head.

**Complete first:** [S04](#s04)

**Installs:** [ARM-001](BOM.md#arm-001) Helmet shell (crown, rear & jaw), [ARM-002](BOM.md#arm-002) Faceplate, [HDW-002](BOM.md#hdw-002) M3 brass heat-set inserts (200-pc bags)

**Also uses:** [FAB-001](BOM.md#fab-001), [HDW-002](BOM.md#hdw-002), [FAB-006](BOM.md#fab-006)

**Tools:** TLS-001 3D printer - Bambu Lab P1S, TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** FAB-001, FAB-006

**Time (estimate):** ~6 h hands-on + ~14 h printer

**Instructions:**

1. Print ARM-001 sections and ARM-002 with the S02 settings; orient for minimal supports on the outer surface.
2. Dry-fit sections, then bond with epoxy; reinforce seams inside with a strip of fibreglass tape + epoxy.
3. Install heat-set inserts for hinges, liner, fans, cameras and HUD mount.
4. Try on with the liner (STR-008) temporarily fitted: check eye alignment and that you can see the floor 1 m ahead.

![D-HELMET](diagrams/helmet.svg)

**Expected result:** Bonded helmet and faceplate that sit level on the head.

**Safety checks:**
- Sand bonded epoxy only after full cure; wear a dust mask.

**3D model:** [show the components of this step](../index.html#step-S06)

<a id="s07"></a>
### Step 7 (S07): Print the torso armor

**Objective:** Chest, back, abdomen, pelvis and neck-ring parts printed and bonded.

**Complete first:** [S04](#s04)

**Installs:** [ARM-010](BOM.md#arm-010) Chest plate, [ARM-011](BOM.md#arm-011) Back plate, [ARM-012](BOM.md#arm-012) Abdomen segments (3 articulated bands), [ARM-013](BOM.md#arm-013) Pelvis assembly (belt, codpiece, hip & butt plates), [ARM-014](BOM.md#arm-014) Neck ring / collar

**Also uses:** [FAB-001](BOM.md#fab-001), [FAB-006](BOM.md#fab-006)

**Tools:** TLS-001 3D printer - Bambu Lab P1S

**Materials:** FAB-001

**Time (estimate):** ~6 h hands-on + ~49 h printer

**Instructions:**

1. Print and bond ARM-010 and ARM-011 tiles; cut the arc-reactor, speaker, vent and fan openings to the CAD.
2. Print the three ARM-012 bands; rivet them to elastic in S13.
3. Print ARM-013 with the E-stop (22 mm) and master switch cut-outs.
4. Print ARM-014 as two halves.

**Expected result:** All torso shells ready for finishing.

**3D model:** [show the components of this step](../index.html#step-S07)

<a id="s08"></a>
### Step 8 (S08): Print the arm armor

**Objective:** Pauldrons, upper arms, elbows, forearms and hand plates printed.

**Complete first:** [S04](#s04)

**Installs:** [ARM-020](BOM.md#arm-020) Pauldrons (shoulder armor), [ARM-021](BOM.md#arm-021) Upper-arm shells, [ARM-022](BOM.md#arm-022) Elbow cops, [ARM-023](BOM.md#arm-023) Forearm gauntlet shells, [ARM-024](BOM.md#arm-024) Hand armor (gloves with printed plates)

**Also uses:** [FAB-001](BOM.md#fab-001)

**Tools:** TLS-001 3D printer - Bambu Lab P1S

**Materials:** FAB-001

**Time (estimate):** ~5 h hands-on + ~36 h printer

**Instructions:**

1. Print left and right parts (mirror in the slicer if the CAD is single-sided).
2. Print forearm electronics bay covers so they can be removed with 2 screws.
3. Print hand plates in PLA+ and finger plates in TPU if available (more comfortable).

**Expected result:** All arm shells ready.

**3D model:** [show the components of this step](../index.html#step-S08)

<a id="s09"></a>
### Step 9 (S09): Print the leg armor

**Objective:** Thighs, knees, shins and boot covers printed.

**Complete first:** [S04](#s04)

**Installs:** [ARM-030](BOM.md#arm-030) Thigh shells, [ARM-031](BOM.md#arm-031) Knee cops, [ARM-032](BOM.md#arm-032) Shin shells, [ARM-033](BOM.md#arm-033) Boot covers

**Also uses:** [FAB-001](BOM.md#fab-001)

**Tools:** TLS-001 3D printer - Bambu Lab P1S

**Materials:** FAB-001

**Time (estimate):** ~5 h hands-on + ~52 h printer

**Instructions:**

1. Print the leg clam-shells and knee cops.
2. Build boot covers over the actual shoes; leave the original sole fully exposed.
3. Print the heel housing for LGT-006 with a 2 mm diffuser window.

**Expected result:** All leg shells ready.

**Safety checks:**
- Never cover the shoe sole with plastic - slip hazard.

**3D model:** [show the components of this step](../index.html#step-S09)

<a id="s10"></a>
### Step 10 (S10): Print internal brackets, back frame and decorative parts

**Objective:** Heat-tolerant structural parts and decorative pods/emitters/flaps.

**Complete first:** [S05](#s05)

**Installs:** [STR-004](BOM.md#str-004) Back module frame, [HUD-004](BOM.md#hud-004) HUD glasses mount & cable guide, [DEC-001](BOM.md#dec-001) Shoulder 'micro-missile' pods (decorative, sealed), [DEC-002](BOM.md#dec-002) Forearm 'laser' emitter housings (LED light-bar only), [DEC-004](BOM.md#dec-004) Back flaps (static 'flight' flaps), [ACT-004](BOM.md#act-004) Faceplate manual release lever + open detent

**Also uses:** [FAB-002](BOM.md#fab-002), [FAB-001](BOM.md#fab-001), [HDW-002](BOM.md#hdw-002), [FAB-007](BOM.md#fab-007)

**Tools:** TLS-001 3D printer - Bambu Lab P1S, TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** FAB-002 (PETG/ASA) for frame, brackets and mounts

**Time (estimate):** ~4 h hands-on + ~59 h printer

**Instructions:**

1. Print STR-004 in PETG/ASA with 5 perimeters around mounting holes.
2. Print HUD-004, the faceplate dog-clutch parts and the ACT-004 lever in PETG.
3. Print DEC-001 pods as SOLID parts with closed ends (no bores) and DEC-002 housings with a diffuser slot.
4. Install heat-set inserts in all brackets.

![D-FACEPLATE](diagrams/faceplate.svg)

**Expected result:** Structural parts printed in heat-tolerant material.

**Safety checks:**
- Decorative weapon parts stay non-functional: no springs, bores or projectiles.

**3D model:** [show the components of this step](../index.html#step-S10)

<a id="s11"></a>
### Step 11 (S11): Surface finishing

**Objective:** Layer lines gone; surfaces ready for paint.

**Complete first:** [S06](#s06), [S07](#s07), [S08](#s08), [S09](#s09)

**Also uses:** [FAB-003](BOM.md#fab-003), [FAB-004](BOM.md#fab-004), [FAB-006](BOM.md#fab-006)

**Tools:** TLS-006 Half-face respirator + organic-vapour/particulate cartridges

**Materials:** FAB-003, FAB-004, FAB-006

**Time (estimate):** ~40 h hands-on

**Instructions:**

1. Sand 120 -> 220 grit, brush on XTC-3D (FAB-003), let cure.
2. Spray filler primer, spot-putty defects, wet-sand 400 -> 600.
3. Mask all mounting faces and magnet pockets so paint does not change fits.

**Expected result:** Smooth, primed shells.

**Safety checks:**
- Respirator and gloves for epoxy and sanding dust.

**3D model:** [show the components of this step](../index.html#step-S11)

<a id="s12"></a>
### Step 12 (S12): Paint and clear coat

**Objective:** Durable metallic red/gold finish.

**Complete first:** [S11](#s11)

**Also uses:** [FAB-005](BOM.md#fab-005)

**Tools:** TLS-006 Half-face respirator + organic-vapour/particulate cartridges

**Materials:** FAB-005

**Time (estimate):** ~25 h hands-on

**Instructions:**

1. Gloss black base, then metallic silver; candy red on red parts, gold on ARM-002 / hand and forearm accents.
2. 1K gloss clear (non-isocyanate); cure fully (see product sheet) before handling. Candy coats show runs: several light coats, test on a scrap print first.
3. Paint inner surfaces matte black to hide internals through gaps.

**Expected result:** Finished armor shells.

**Safety checks:**
- No 2K (isocyanate) clear at home: it needs supplied-air equipment in a professional booth (SAFETY.md section 10). Use 1K paints outdoors or with extraction and an A2/OV respirator (TLS-006).

**3D model:** [show the components of this step](../index.html#step-S12)

## P3 - Structure, strapping & unpowered fit

<a id="s13"></a>
### Step 13 (S13): Prepare the undersuit, load vest and hip belt

**Objective:** The load-bearing chassis everything hangs from.

**Complete first:** [S03](#s03)

**Installs:** [STR-001](BOM.md#str-001) Compression base layer (undersuit), [STR-002](BOM.md#str-002) Load-bearing vest (plate-carrier style), [STR-003](BOM.md#str-003) Padded hip belt, [STR-006](BOM.md#str-006) Hook-and-loop & elastic, [CLG-001](BOM.md#clg-001) Phase-change cooling vest - Ergodyne Chill-Its 6260

**Also uses:** [STR-005](BOM.md#str-005)

**Materials:** STR-005, STR-006, needle/thread or sewing machine

**Time (estimate):** ~6 h hands-on

**Instructions:**

1. Sew hook-and-loop anchor patches to STR-001 at the upper arms, forearms, thighs and calves.
2. Fit the cooling vest (CLG-001) over the base layer and the load vest (STR-002) over that; adjust so the vest carries weight on the shoulders, not the neck.
3. Bolt the hip belt (STR-003) to the bottom of the back module frame position; tighten on the iliac crest like a hiking pack.
4. Rivet the abdomen bands (ARM-012) to elastic so they telescope.

![D-DOFF](diagrams/doffing.svg)

**Expected result:** Wearable chassis; quick-release buckles reachable by the wearer and the helper.

**Safety checks:**
- Every buckle must release with one hand while gloved.

**3D model:** [show the components of this step](../index.html#step-S13)

<a id="s14"></a>
### Step 14 (S14): Install strapping and magnets on armor

**Objective:** Each armor section attaches and releases without tools.

**Complete first:** [S12](#s12), [S13](#s13)

**Installs:** [STR-005](BOM.md#str-005) Webbing & side-release buckles kit, [STR-009](BOM.md#str-009) Neodymium countersunk magnets, [STR-007](BOM.md#str-007) Interior foam padding, [HDW-007](BOM.md#hdw-007) Chicago screws (binding posts), M5, 100 sets

**Also uses:** [ARM-021](BOM.md#arm-021), [ARM-030](BOM.md#arm-030), [ARM-032](BOM.md#arm-032), [ARM-020](BOM.md#arm-020)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** STR-005, STR-007, STR-009, HDW-007

**Time (estimate):** ~12 h hands-on

**Instructions:**

1. Epoxy magnets (STR-009) into clam-shell pockets - check polarity with a marked reference magnet. docs/PARTS.md lists every closure (128 magnets, 64 pairs).
2. Fit the articulation: Chicago screws (HDW-007) through plate and elastic on the abdomen bands, collar, pauldron bands, hip/butt plates and knee/elbow cops (68 sets, one per pivot in docs/PARTS.md); a drop of removable thread-locker on each.
3. Rivet/screw webbing hangers: thighs from the hip belt, pauldrons from the vest shoulders, arms to undersuit anchors.
4. Line shells with 6 mm EVA (STR-007) where they touch the body.
5. Mark every quick-release point with a small yellow tab (helper visibility).

![D-DOFF](diagrams/doffing.svg)

**Expected result:** All sections hang correctly; each opens by hand in < 5 s.

**Safety checks:**
- No closure may need a tool (SAFETY.md, emergency removal).

**3D model:** [show the components of this step](../index.html#step-S14)

<a id="s15"></a>
### Step 15 (S15): Fit the helmet liner

**Objective:** Helmet stable on the head with eyes aligned.

**Complete first:** [S06](#s06)

**Installs:** [STR-008](BOM.md#str-008) Helmet suspension liner (ratchet headband)

**Also uses:** [ARM-001](BOM.md#arm-001)

**Materials:** STR-008, HDW-001

**Time (estimate):** ~3 h hands-on

**Instructions:**

1. Screw the ratchet suspension to the helmet bosses.
2. Adjust so the eye openings are centred on the pupils and the helmet does not touch the nose/chin.
3. Shake test: nod and turn 45 deg - helmet must not shift more than ~5 mm.

![D-HELMET](diagrams/helmet.svg)

**Expected result:** Stable, centred helmet.

**3D model:** [show the components of this step](../index.html#step-S15)

<a id="s16"></a>
### Step 16 (S16): First unpowered fit and mobility test

**Objective:** Prove the suit can be worn and moved in safely before any electronics go in.

**Complete first:** [S14](#s14), [S15](#s15)

**Also uses:** [ARM-010](BOM.md#arm-010), [ARM-011](BOM.md#arm-011), [ARM-012](BOM.md#arm-012), [ARM-013](BOM.md#arm-013), [ARM-020](BOM.md#arm-020), [ARM-021](BOM.md#arm-021), [ARM-022](BOM.md#arm-022), [ARM-023](BOM.md#arm-023), [ARM-030](BOM.md#arm-030), [ARM-031](BOM.md#arm-031), [ARM-032](BOM.md#arm-032), [ARM-033](BOM.md#arm-033), [ARM-001](BOM.md#arm-001), [ARM-002](BOM.md#arm-002)

**Materials:** Ballast bags for the back module (~3 kg)

**Time (estimate):** ~3 h hands-on

**Instructions:**

1. With your buddy present, don the full armor with ballast in the back module position.
2. Measure: arm abduction (target >= 80 deg), elbow flexion (>= 120), hip flexion (>= 90 for stairs/sitting), torso bend (>= 20).
3. Walk 50 m, climb 5 stairs with a handrail, sit on a chair, stand up.
4. Note every pinch/rub point; fix and repeat.
5. Record results in docs/PROGRESS.md (test T-FIT-1).

**Expected result:** All mobility targets met, no pinch points.

**Safety checks:**
- Buddy present; stop on any dizziness, overheating or pain.
- Faceplate open (or removed) for this test.

**3D model:** [show the components of this step](../index.html#step-S16)

<a id="s17"></a>
### Step 17 (S17): Emergency removal drill (unpowered)

**Objective:** A helper can get you out quickly, and you can get the helmet off alone.

**Complete first:** [S16](#s16)

**Also uses:** [STR-002](BOM.md#str-002), [STR-003](BOM.md#str-003), [STR-005](BOM.md#str-005), [ARM-001](BOM.md#arm-001)

**Materials:** Stopwatch

**Time (estimate):** ~2 h hands-on

**Instructions:**

1. Follow the sequence in diagram D-DOFF: helmet off -> chest/back (vest quick-release) -> hip belt -> arms -> legs.
2. Time three runs with your helper; target: helmet off by the wearer alone < 10 s, helper removes torso < 60 s.
3. Repeat once wearing gloves and with the faceplate closed by hand.
4. Record times (test T-DOFF-1). Redesign any step over target before continuing.

![D-DOFF](diagrams/doffing.svg)

**Expected result:** Times within targets, recorded.

**Safety checks:**
- This drill is mandatory before any powered worn test.

**3D model:** [show the components of this step](../index.html#step-S17)

## P4 - Power system (bench)

<a id="s18"></a>
### Step 18 (S18): Bench-test the batteries and PD triggers

**Objective:** Prove each power bank delivers a stable 15 V (A) and 20 V (B) contract.

**Complete first:** [S01](#s01)

**Also uses:** [PWR-001](BOM.md#pwr-001), [PWR-002](BOM.md#pwr-002), [PWR-003](BOM.md#pwr-003), [PWR-013](BOM.md#pwr-013)

**Tools:** TLS-004 Digital multimeter

**Materials:** PWR-013 cables, electronic load or power resistors

**Time (estimate):** ~3 h hands-on

**Instructions:**

1. Charge both banks fully; record charge time.
2. Configure one HUSB238 for 15 V and one for 20 V (jumper/resistor per Adafruit guide); label them A15 and B20.
3. Measure open-circuit voltage at the barrel plug of the finished A15 lead (centre pin must be positive), then load: A15 with 2.5 A for 10 minutes (the computed 37 W peak; an electronic load, or a 6 Ohm 50 W aluminium-housed resistor bolted to a heatsink - it gets hot enough to burn), B20 with ~1 A. A passive USB-to-barrel cable without a PD trigger only gives 5 V and will not start the Jetson.
4. Record the voltage under load; A15 must stay between 14.25 and 15.75 V.
5. Anker lists a 15 V 3 A PDO for the 737; if your unit does not hold it under load, use the 20 V contract + a buck verified below 19.5 V, or choose another bank (update PWR-001). The bank also offers 28 V, but the HUSB238 can only request up to 20 V, so a 28 V contract cannot be negotiated by this lead.

![D-POWER](diagrams/power.svg)

**Expected result:** A15 and B20 stable under load.

**Safety checks:**
- Never exceed 20 V on the Jetson DC jack (9-20 V spec). Do not connect the Jetson until this step passes.

**3D model:** [show the components of this step](../index.html#step-S18)

<a id="s19"></a>
### Step 19 (S19): Build the fused power distribution board

**Objective:** Bank B split into protected rails L5, LED5 and S6 with monitoring.

**Complete first:** [S18](#s18)

**Installs:** [PWR-005](BOM.md#pwr-005) 5 V 5.5 A buck regulator - Pololu D36V50F5, [PWR-006](BOM.md#pwr-006) 6 V 5.5 A buck regulator - Pololu D36V50F6, [PWR-007](BOM.md#pwr-007) Fused distribution board (6-way blade fuse block), [PWR-012](BOM.md#pwr-012) Rail monitors - Adafruit INA260, [PWR-010](BOM.md#pwr-010) Silicone hook-up wire kit (18/20/22 AWG), [PWR-011](BOM.md#pwr-011) XT30 connectors (power disconnects), [HDW-006](BOM.md#hdw-006) ATC blade fuse assortment (2-10 A)

**Also uses:** [PWR-003](BOM.md#pwr-003)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip, TLS-003 Bench power supply with current limit (0-30 V, 5 A), TLS-004 Digital multimeter, TLS-005 Crimp tools (JST-GH/PH, ferrule) + wire strippers

**Materials:** PWR-010, PWR-011, HDW-006, perfboard or small PCB

**Time (estimate):** ~8 h hands-on

**Instructions:**

1. Mount the fuse block (PWR-007): main 7.5 A after the B20 trigger; branch fuses 5 A to the L5 buck, 3 A to the LED5 and S6 bucks (at or below the 3 A rating of the E-stop contacts they feed through, S20), 2 A to HUD adapter feed.
2. Wire PWR-005 #1 -> L5, PWR-005 #2 -> LED5, PWR-006 -> S6, using 18 AWG on inputs/outputs.
3. Insert INA260 monitors (PWR-012) on A15 (high side, before the Jetson), B20 (after main fuse) and S6.
4. Terminate every rail output on XT30 sockets (supply side = female).
5. Power from the bench supply at 20 V with a 1 A current limit first; verify each rail voltage with no load.

![D-POWER](diagrams/power.svg)

**Expected result:** L5 = 5.0 V, LED5 = 5.0 V, S6 = 6.0 V (+/- 3%).

**Safety checks:**
- Use the bench supply current limit for first power-up; never the power bank.

**3D model:** [show the components of this step](../index.html#step-S19)

<a id="s20"></a>
### Step 20 (S20): Wire the E-stop and master switch

**Objective:** Hardware cut-off of all motion and lighting, independent of software.

**Complete first:** [S19](#s19)

**Installs:** [PWR-008](BOM.md#pwr-008) Master power switch (latching, DC rated), [PWR-009](BOM.md#pwr-009) Emergency stop (22 mm latching mushroom, 3 x NC contact blocks)

**Also uses:** [PWR-005](BOM.md#pwr-005), [PWR-006](BOM.md#pwr-006), [CMP-003](BOM.md#cmp-003)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip, TLS-004 Digital multimeter

**Materials:** PWR-010

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Master switch PWR-008 in series with the B20 main feed (after the main fuse).
2. E-stop PWR-009 contact 1 (NC) in series with the INPUT (VIN) wire of the LED5 buck, contact 2 (NC) in series with the VIN wire of the S6 buck, each after its 3 A fuse. Do NOT use the bucks' EN pins: Pololu pulls EN up to VIN through 100 kOhm, so an opened contact on EN leaves the regulator ON. Cutting VIN fails safe: a press or a broken wire both remove power.
3. E-stop contact 3 (NC) between hub GPIO PIN_ESTOP_SENSE and GND; the GPIO pull-up reads HIGH when pressed or when that wire breaks.
4. Test with a 10 Ohm / 5 W resistor on the LED5 and S6 outputs (so the output capacitors discharge like under real load): press E-stop -> both outputs fall below 1 V within 100 ms; L5 and A15 stay up; the hub reports estop. Twist-release restores power. Then pull the contact-3 wire: the hub must report estop.

![D-POWER](diagrams/power.svg)

![D-FACEPLATE](diagrams/faceplate.svg)

**Expected result:** E-stop kills S6 and LED5 every time (10/10 presses).

**Safety checks:**
- E-stop must work with the software crashed: it opens the power input of the LED5 and S6 bucks directly, not via the MCU or an enable pin.

**3D model:** [show the components of this step](../index.html#step-S20)

<a id="s21"></a>
### Step 21 (S21): Power system load and thermal test

**Objective:** Verify the power design numbers (ENGINEERING_CALCS) on the bench.

**Complete first:** [S20](#s20)

**Also uses:** [PWR-001](BOM.md#pwr-001), [PWR-002](BOM.md#pwr-002), [PWR-005](BOM.md#pwr-005), [PWR-006](BOM.md#pwr-006), [PWR-012](BOM.md#pwr-012)

**Tools:** TLS-004 Digital multimeter, TLS-007 Force gauge (0-50 N) + ABC fire extinguisher + LiPo-safe bag

**Materials:** Dummy loads

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Load L5 with 2 A, LED5 with 2 A, S6 with 3 A pulses (1 s on / 4 s off) from Bank B for 30 min.
2. Log INA260 readings and touch-check (or thermocouple) buck temperatures every 5 min.
3. Confirm no fuse opens, regulators stay < 70 C in the closed back module mock-up.
4. Record measured efficiency (Pin vs Pout) and update ENGINEERING_CALCS assumptions.

![D-POWER](diagrams/power.svg)

**Expected result:** 30 min at design load with all temperatures in limits.

**Safety checks:**
- Supervised test, extinguisher at hand.

**3D model:** [show the components of this step](../index.html#step-S21)

## P5 - Compute & data bus (bench)

<a id="s22"></a>
### Step 22 (S22): Bring up the Jetson (JetPack, NVMe, power mode)

**Objective:** Main computer booting from NVMe on battery power.

**Complete first:** [S18](#s18)

**Installs:** [CMP-001](BOM.md#cmp-001) NVIDIA Jetson Orin Nano Super Developer Kit (8 GB), [CMP-002](BOM.md#cmp-002) NVMe SSD, M.2 2280, 500 GB

**Also uses:** [PWR-001](BOM.md#pwr-001), [PWR-003](BOM.md#pwr-003)

**Materials:** Host PC with NVIDIA SDK Manager or the official SD-card image

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Install the NVMe SSD (CMP-002) in the M.2 M-key slot.
2. Flash the current JetPack release that supports the Orin Nano 'Super' modes to the NVMe (follow NVIDIA's Getting Started guide).
3. First boot from the original 19 V adapter; update firmware/OS.
4. Switch to Bank A: power via the 15 V HUSB238 lead into the DC jack; boot and run a GPU benchmark for 10 min.
5. Set the default power mode (15 W) with nvpmodel; record idle/load power from the A15 INA260.

![D-BUS](diagrams/bus.svg)

![D-POWER](diagrams/power.svg)

**Expected result:** Stable boot and load on battery; measured A15 power logged.

**3D model:** [show the components of this step](../index.html#step-S22)

<a id="s23"></a>
### Step 23 (S23): Flash the hub and node firmware

**Objective:** Five ESP32-S3 boards with the correct role firmware.

**Complete first:** [S22](#s22)

**Installs:** [CMP-003](BOM.md#cmp-003) Bus hub MCU - Espressif ESP32-S3-DevKitC-1-N8R8

**Also uses:** [CMP-004](BOM.md#cmp-004)

**Materials:** USB-C cable; PlatformIO (pip install platformio)

**Time (estimate):** ~3 h hands-on

**Instructions:**

1. Install PlatformIO and build everything once: cd firmware && pio run (all five environments must compile).
2. Flash the hub through its native USB port: pio run -e hub -t upload. It enumerates on the Jetson as /dev/ttyACM*.
3. Flash each node with its role: pio run -e helmet|chest|arm_l|arm_r -t upload --upload-port <port>; label each board with its role and component instance.
4. Connect the hub to the Jetson, start one node on the bench bus, run python -m jarvis.tools.buscheck --seconds 5: that node must show >= 4 heartbeats/s.
5. Run the host logic tests: g++ -std=c++17 -I firmware/include firmware/test/host/test_face_logic.cpp -o face_test && ./face_test (all checks pass).

![D-BUS](diagrams/bus.svg)

**Expected result:** All five boards flashed; buscheck sees each node; host logic tests pass.

**3D model:** [show the components of this step](../index.html#step-S23)

<a id="s24"></a>
### Step 24 (S24): Build the CAN harness

**Objective:** Robust bus wiring from the back module to every node.

**Complete first:** [S23](#s23)

**Installs:** [CMP-005](BOM.md#cmp-005) CAN transceiver boards (SN65HVD230, 3.3 V), [CMP-006](BOM.md#cmp-006) Body harness (CAN twisted pair + 5 V trunk), [HDW-003](BOM.md#hdw-003) Braided cable sleeving + heat-shrink assortment, [HDW-004](BOM.md#hdw-004) JST-GH/PH connector kit + crimp contacts

**Also uses:** [PWR-010](BOM.md#pwr-010), [PWR-011](BOM.md#pwr-011)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip, TLS-005 Crimp tools (JST-GH/PH, ferrule) + wire strippers, TLS-004 Digital multimeter

**Materials:** PWR-010 (20/18 AWG), 26 AWG for twisted pairs, HDW-003, HDW-004

**Time (estimate):** ~10 h hands-on

**Instructions:**

1. Solder a transceiver (CMP-005) to each ESP32 (TX/RX pins in firmware/include/pins.h).
2. The bus is ONE chain: hub -> arm L -> chest -> arm R -> helmet. Each limb cable carries the pair out to the node and back (two twisted pairs, 26 AWG, ~30 twists/m), so no stub is longer than the node pigtail. A 1.2 m branch stub would exceed the ISO 11898 figure of 0.3 m (quoted for 1 Mbit/s) and sit at the edge of TI's edge-rate rule of thumb, so it is designed out. Runs W01-W04 in docs/PARTS.md.
3. Power in the same sleeve: L5 and LED5 as separate 20 AWG pairs on XT30s (JST-GH only takes 26-30 AWG, so never put power through it); the chest cable adds an 18 AWG S6 pair for the pods.
4. Fit 120 Ohm termination only at the hub and in the helmet (the two chain ends); remove it from the other transceiver boards if they carry one. Check: ~60 Ohm between CAN-H and CAN-L with power off.
5. Continuity-test every conductor end to end; label each cable with its branch.

![D-BUS](diagrams/bus.svg)

**Expected result:** 60 Ohm bus resistance; all conductors pass continuity.

**3D model:** [show the components of this step](../index.html#step-S24)

<a id="s25"></a>
### Step 25 (S25): Bench integration of compute and bus

**Objective:** Jetson + hub + 4 nodes talking over CAN on the desk.

**Complete first:** [S24](#s24), [S19](#s19)

**Also uses:** [CMP-001](BOM.md#cmp-001), [CMP-003](BOM.md#cmp-003), [CMP-004](BOM.md#cmp-004), [CMP-005](BOM.md#cmp-005), [CMP-006](BOM.md#cmp-006), [PWR-012](BOM.md#pwr-012)

**Tools:** TLS-004 Digital multimeter

**Materials:** -

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Connect the hub to the Jetson by USB; run `python -m jarvis.tools.buscheck` (in jarvis/) to list nodes.
2. Verify heartbeats from all four nodes at 10 Hz and the INA260 rail data from the hub.
3. Unplug a node: JARVIS must report it missing within 1 s; plug back in: recovers automatically.
4. Measure bus load with the thermal camera streaming (expected ~ ENGINEERING_CALCS value).

![D-BUS](diagrams/bus.svg)

**Expected result:** All nodes online; fault detection works.

**3D model:** [show the components of this step](../index.html#step-S25)

## P6 - Sensors & audio

<a id="s26"></a>
### Step 26 (S26): Wire the sensors to their nodes

**Objective:** All I2C sensors reporting through the bus.

**Complete first:** [S25](#s25)

**Installs:** [SEN-001](BOM.md#sen-001) External environment sensor - Adafruit BME688, [SEN-002](BOM.md#sen-002) Internal climate sensor - Adafruit BME688, [SEN-003](BOM.md#sen-003) 9-DoF IMUs - Adafruit BNO085, [SEN-004](BOM.md#sen-004) Rear proximity sensor - Adafruit VL53L1X ToF, [SEN-006](BOM.md#sen-006) Palm pressure sensors - round FSR (Adafruit 166, Alpha MF01A), [SEN-007](BOM.md#sen-007) Helmet CO2 sensor - Adafruit SCD-41 (Sensirion SCD41) breakout

**Also uses:** [CMP-003](BOM.md#cmp-003), [CMP-004](BOM.md#cmp-004)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** STEMMA QT/Qwiic cables

**Time (estimate):** ~8 h hands-on

**Instructions:**

1. CHEST node: SEN-001 (address 0x77) and SEN-002 (0x76 - set the address jumper).
2. HELMET node: SEN-003 #1 (helmet IMU), SEN-007 (CO2), HLM-002 thermal (in S33).
3. ARM nodes: SEN-003 #2/#3 and the palm FSR (SEN-006) on an ADC pin with a 10 kOhm divider.
4. HUB: SEN-004 rear ToF and the INA260s on its I2C bus.
5. Run jarvis buscheck --sensors and confirm plausible values (room temperature, 400-1000 ppm CO2, gravity vector on IMUs).

![D-BUS](diagrams/bus.svg)

**Expected result:** Every sensor reports plausible values in JARVIS.

**Safety checks:**
- CO2 sensor (SEN-007) must be verified against outdoor air (~420 ppm) before it is trusted for the auto-open safety function.

**3D model:** [show the components of this step](../index.html#step-S26)

<a id="s27"></a>
### Step 27 (S27): Bring up the USB cameras

**Objective:** Front and rear video available to JARVIS and the HUD.

**Complete first:** [S22](#s22)

**Installs:** [SEN-005](BOM.md#sen-005) Rear camera - Arducam B0196 IMX219 USB (UVC)

**Also uses:** [HLM-001](BOM.md#hlm-001), [CMP-001](BOM.md#cmp-001)

**Materials:** -

**Time (estimate):** ~2 h hands-on

**Instructions:**

1. Plug both cameras into the Jetson; check `v4l2-ctl --list-devices`.
2. Create udev rules so the front camera is always /dev/suit-cam-front and the rear /dev/suit-cam-rear (by USB port path).
3. Run the vision self-test (jarvis vision --selftest) and confirm 15+ fps at 720p.

![D-BUS](diagrams/bus.svg)

**Expected result:** Stable device names and frame rates.

**3D model:** [show the components of this step](../index.html#step-S27)

<a id="s28"></a>
### Step 28 (S28): Set up audio: mic array, speakers and amplifier

**Objective:** JARVIS can hear the wearer and speak inside and outside the helmet.

**Complete first:** [S22](#s22)

**Installs:** [AUD-001](BOM.md#aud-001) Mic array - Seeed ReSpeaker XMOS XVF3800 USB 4-Mic, [AUD-002](BOM.md#aud-002) In-helmet speaker (28-40 mm, 4 Ohm), [AUD-003](BOM.md#aud-003) External speaker (40-50 mm, 4 Ohm, 3 W), [AUD-004](BOM.md#aud-004) I2S class-D amplifier - Adafruit MAX98357A

**Also uses:** [CMP-001](BOM.md#cmp-001)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** -

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Plug the XVF3800 in by USB; select the 2-channel processed firmware (Seeed wiki).
2. Connect AUD-002 to the XVF3800 speaker output - this is the AEC reference path.
3. Enable I2S on the Jetson 40-pin header with jetson-io; wire MAX98357A (BCLK, LRCLK, DIN, 5 V, GND) and AUD-003.
4. Play test tones to each output; record with fans running and confirm echo cancellation (JARVIS's own voice should not trigger the wake word).
5. Set the in-helmet maximum volume limit in jarvis/config.yaml (hearing protection).

![D-BUS](diagrams/bus.svg)

**Expected result:** Clean voice capture with the speakers playing.

**Safety checks:**
- Limit in-helmet volume; never play full-scale tones next to the ear.

**3D model:** [show the components of this step](../index.html#step-S28)

## P7 - Lighting & effects

<a id="s29"></a>
### Step 29 (S29): Build the arc reactor

**Objective:** Chest light module installed and animated.

**Complete first:** [S25](#s25), [S12](#s12)

**Installs:** [LGT-001](BOM.md#lgt-001) Arc reactor - Adafruit NeoPixel Ring 24 + printed housing, [LGT-005](BOM.md#lgt-005) Light diffusers (opal acrylic / white PETG), [LGT-004](BOM.md#lgt-004) Logic level shifter - 74AHCT125

**Also uses:** [CMP-004](BOM.md#cmp-004), [ARM-010](BOM.md#arm-010)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** LGT-005 diffuser, printed housing

**Time (estimate):** ~5 h hands-on + ~6 h printer

**Instructions:**

1. Solder data (through a 74AHCT125 channel), 5 V (LED5) and GND to the ring with a 470 Ohm series resistor and 1000 uF capacitor at the ring.
2. Mount in the printed housing behind the opal diffuser; glue into ARM-010.
3. Run the CHEST node animation test; confirm the firmware brightness cap (35%).

![D-POWER](diagrams/power.svg)

**Expected result:** Even glow, no hot spots; current <= design peak.

**3D model:** [show the components of this step](../index.html#step-S29)

<a id="s30"></a>
### Step 30 (S30): Install repulsor, boot and emitter lights

**Objective:** Palm, boot and forearm emitter lighting working with triggers.

**Complete first:** [S29](#s29), [S26](#s26)

**Installs:** [LGT-003](BOM.md#lgt-003) Palm repulsor rings - Adafruit NeoPixel Ring 16, [LGT-006](BOM.md#lgt-006) Boot thruster rings - Adafruit NeoPixel Ring 12, [LGT-002](BOM.md#lgt-002) Addressable LED strip, SK6812 RGB, 60 LED/m, 2 m - Pololu 2527

**Also uses:** [SEN-006](BOM.md#sen-006), [DEC-002](BOM.md#dec-002), [CMP-004](BOM.md#cmp-004)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** -

**Time (estimate):** ~6 h hands-on + ~4 h printer

**Instructions:**

1. Palm rings (LGT-003) in printed bezels on ARM-024, data to ARM node.
2. Cut 6-LED segments from LGT-002 for the DEC-002 emitter housings and the chest accent lines.
3. Emitter (cad/forearm_emitter.scad): measure the strip width first; stick the segment to the 6 mm floor, feed the wires out of the rear slot, slide the diffuser in from the rear, then bolt the housing to ARM-023 with two M3 screws into the inserts so the gauntlet closes the rear end.
4. Boot rings (LGT-006) into heel housings; route the leg harness to the CHEST node with a disconnect at the hip.
5. Test: press palm FSR -> charge sound + flash, limited to 50% brightness and 1 s.

![D-BUS](diagrams/bus.svg)

**Expected result:** Effects triggered by palm press and voice.

**Safety checks:**
- Lighting effects only - no lasers, no projectiles. Do not aim flashes at people's eyes at close range.

**3D model:** [show the components of this step](../index.html#step-S30)

<a id="s31"></a>
### Step 31 (S31): Install the eye LEDs

**Objective:** Glowing eyes that do not dazzle the wearer.

**Complete first:** [S30](#s30), [S06](#s06)

**Installs:** [HLM-003](BOM.md#hlm-003) Eye LEDs (SK6812 strip segments, outward-facing), [ARM-003](BOM.md#arm-003) Eye lenses (smoked acrylic + perforated mesh)

**Also uses:** [CMP-004](BOM.md#cmp-004)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** Black baffle material

**Time (estimate):** ~3 h hands-on

**Instructions:**

1. Fit the eye lenses (ARM-003) into the faceplate.
2. Mount the 5-LED segments facing outward on the outer lens edge; add a black baffle between LEDs and the wearer's eyes.
3. Wearing the helmet in a dim room, confirm you cannot see the LEDs directly and visibility is unchanged.

![D-HELMET](diagrams/helmet.svg)

**Expected result:** Eyes glow outside; no glare inside.

**Safety checks:**
- If glare is visible, reduce brightness or re-baffle before any walking test.

**3D model:** [show the components of this step](../index.html#step-S31)

## P8 - Helmet electronics & HUD

<a id="s32"></a>
### Step 32 (S32): Bench-test the HUD video chain

**Objective:** Prove Jetson -> DP-to-HDMI -> XREAL adapter -> glasses works BEFORE committing to the HUD design.

**Complete first:** [S22](#s22)

**Installs:** [HUD-002](BOM.md#hud-002) DisplayPort-to-HDMI adapter (passive DP++), [HUD-003](BOM.md#hud-003) Powered HDMI-to-USB-C (DP Alt) adapter for the glasses

**Also uses:** [HUD-001](BOM.md#hud-001), [CMP-001](BOM.md#cmp-001)

**Materials:** -

**Time (estimate):** ~3 h hands-on

**Instructions:**

1. Connect HUD-002 to the Jetson DP port, HDMI into HUD-003, power HUD-003 from a USB-C 5 V supply, glasses into HUD-003.
2. Boot the Jetson: the glasses should appear as a 1920x1080 display (xrandr).
3. Run the HUD renderer (jarvis hud --test-pattern) for 30 min; check for dropouts.
4. If it fails, switch to the documented alternative (Raspberry Pi 5 HUD driver, or a USB-C DP-Alt capable carrier) and update HUD-* entries.

![D-BUS](diagrams/bus.svg)

**Expected result:** Stable 1080p image in the glasses for 30 min.

**3D model:** [show the components of this step](../index.html#step-S32)

<a id="s33"></a>
### Step 33 (S33): Install the helmet electronics

**Objective:** Cameras, thermal, IMU, CO2, mic, speaker, fans and helmet node fitted in the helmet.

**Complete first:** [S31](#s31), [S26](#s26), [S28](#s28), [S15](#s15)

**Installs:** [HLM-001](BOM.md#hlm-001) Front camera - Arducam B0196 IMX219 USB (UVC), [HLM-002](BOM.md#hlm-002) Thermal camera - Adafruit MLX90640 (55 deg), [CMP-004](BOM.md#cmp-004) Body node MCUs - ESP32-S3-DevKitC-1-N8R8, [SEN-003](BOM.md#sen-003) 9-DoF IMUs - Adafruit BNO085, [SEN-007](BOM.md#sen-007) Helmet CO2 sensor - Adafruit SCD-41 (Sensirion SCD41) breakout, [CLG-002](BOM.md#clg-002) Helmet fans - Noctua NF-A4x10 5V PWM, [HUD-004](BOM.md#hud-004) HUD glasses mount & cable guide, [HUD-001](BOM.md#hud-001) XREAL One AR glasses, [HLM-005](BOM.md#hlm-005) Faceplate hold-to-close button

**Also uses:** [AUD-001](BOM.md#aud-001), [AUD-002](BOM.md#aud-002), [ACT-002](BOM.md#act-002)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** HDW-001, HDW-003

**Time (estimate):** ~10 h hands-on

**Instructions:**

1. Mount the helmet node (CMP-004 HELMET) and its transceiver at the rear crown; IMU (SEN-003) on the crown centre-line.
2. Front camera (HLM-001) and thermal (HLM-002) behind the forehead window, aimed level.
3. Fans (CLG-002): intake at the chin pushing air up across the face; exhaust at the crown. Add CLG-004 mesh.
4. CO2 sensor (SEN-007) near the mouth but out of the direct breath jet; mic array (AUD-001) at the chin; AUD-002 beside the right ear.
5. Fit HUD-004 bracket; route the glasses cable to the rear; mount the hold-to-close button (HLM-005) on the left jaw.

![D-HELMET](diagrams/helmet.svg)

**Expected result:** All helmet devices visible in jarvis buscheck; fans spin and report RPM.

**Safety checks:**
- Nothing may protrude toward the face within 15 mm of the head at any helmet position.

**3D model:** [show the components of this step](../index.html#step-S33)

<a id="s34"></a>
### Step 34 (S34): Build the helmet umbilical and break-away junction

**Objective:** One cable bundle from the helmet that separates with a firm pull.

**Complete first:** [S33](#s33)

**Installs:** [HLM-004](BOM.md#hlm-004) Helmet umbilical with break-away junction

**Also uses:** [CMP-006](BOM.md#cmp-006), [HLM-001](BOM.md#hlm-001), [AUD-001](BOM.md#aud-001), [HUD-001](BOM.md#hud-001)

**Tools:** TLS-005 Crimp tools (JST-GH/PH, ferrule) + wire strippers, TLS-007 Force gauge (0-50 N) + ABC fire extinguisher + LiPo-safe bag

**Materials:** 8-position magnetic pogo connector pair (>= 2 A per pin), sleeving

**Time (estimate):** ~6 h hands-on

**Instructions:**

1. Bundle: USB (camera), USB (mic), glasses cable (to HUD-003), and an 8-position magnetic pogo connector for CAN-H, CAN-L, L5, LED5, S6 x2 and GND x2 (run W04). Servo current and ground use two pins each; use a connector rated >= 2 A per pin.
2. Terminate at a junction plate on the back module; keep a 150 mm service loop at the neck.
3. Measure the pull-apart force with the force gauge: target < 30 N with all connectors mated.
4. Confirm the helmet can be lifted off with the cables attached - the junction must separate, not the helmet strap or your neck.

![D-HELMET](diagrams/helmet.svg)

![D-DOFF](diagrams/doffing.svg)

**Expected result:** Break-away force within target, 5/5 trials.

**Safety checks:**
- The umbilical must never be the thing holding the helmet in place.

**3D model:** [show the components of this step](../index.html#step-S34)

## P9 - Actuators & mechanisms

<a id="s35"></a>
### Step 35 (S35): Configure the servos on the bench

**Objective:** Servo IDs, angle limits, speed and torque limits set and verified before they touch the faceplate.

**Complete first:** [S20](#s20), [S25](#s25)

**Installs:** [ACT-002](BOM.md#act-002) Bus servo driver - Waveshare Bus Servo Adapter (A)

**Also uses:** [ACT-001](BOM.md#act-001), [ACT-003](BOM.md#act-003), [PWR-006](BOM.md#pwr-006)

**Tools:** TLS-007 Force gauge (0-50 N) + ABC fire extinguisher + LiPo-safe bag

**Materials:** -

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Wire the bus adapter (ACT-002) to the node as Waveshare's wiki shows for ESP32 hosts: TX to TX, RX to RX (its labels are host-side, not crossed), jumper in position A, servo power from the S6 rail (6 V; Waveshare lists 9-12.6 V for ST servos but states 5-8.4 V also works, and our STS3215s run at 6 V by design).
2. Connect one servo at a time to the bus adapter (ACT-002) on the S6 rail; assign IDs: 1 = faceplate L, 2 = faceplate R, 3 = pod L, 4 = pod R.
3. Write EEPROM limits: angle window matching the mechanism, max speed, torque limit (faceplate 25 %, pods 12 %; the node firmware also writes these at every move, so EEPROM is the fallback).
4. Calibrate the end positions: open the helmet node's USB serial console (pio device monitor), type 'torque off', move the mechanism by hand to fully closed, 'cal closed', to fully open (75 deg), 'cal open', then 'torque on' and 'cal show'. Until both ends are stored the node keeps the servos limp and refuses to close.
5. Measure the force at a 100 mm lever with the force gauge at the chosen torque limit; record it.
6. Verify stall detection: block the horn by hand - firmware must stop and reverse within 200 ms.
7. Verify the bus-silence failsafe: stop CAN traffic - the helmet node must drive the faceplate OPEN and hold it there within 1 s.

![D-FACEPLATE](diagrams/faceplate.svg)

**Expected result:** Measured pinch force <= design target (ENGINEERING_CALCS), stall detection works.

**Safety checks:**
- Bench only; never test on a person's face.

**3D model:** [show the components of this step](../index.html#step-S35)

<a id="s36"></a>
### Step 36 (S36): Install the faceplate mechanism and manual release

**Objective:** Faceplate opens/closes smoothly with all interlocks.

**Complete first:** [S35](#s35), [S33](#s33)

**Installs:** [ACT-001](BOM.md#act-001) Faceplate servos - Feetech ST3215-7.4V (STS3215) (serial bus), [ACT-005](BOM.md#act-005) Faceplate hinge set (M3 axle screws + 623ZZ bearings), [ACT-004](BOM.md#act-004) Faceplate manual release lever + open detent, [ARM-002](BOM.md#arm-002) Faceplate

**Also uses:** [HLM-005](BOM.md#hlm-005), [SEN-007](BOM.md#sen-007), [CLG-002](BOM.md#clg-002)

**Tools:** TLS-007 Force gauge (0-50 N) + ABC fire extinguisher + LiPo-safe bag

**Materials:** HDW-001, bearings

**Time (estimate):** ~8 h hands-on + ~3 h printer

**Instructions:**

1. Press 623ZZ bearings into the hinge bosses, fit shoulder bolts, couple the servo horns via the dog clutch.
2. Re-calibrate with the faceplate fitted (helmet node console, as in S35): 'torque off', close by hand → 'cal closed', open to the detent → 'cal open', 'torque on'. The bench values from S35 are not valid once the linkage is installed.
3. Test the manual release (ACT-004): one pull, faceplate swings free, by hand, with the power off.
4. Test the open detent: with the faceplate open, press the E-stop (servo power cut) - the faceplate must stay open.
5. Test on a mannequin head (not a person): open by voice/command, close only while HLM-005 is held, stop when released.
6. Test auto-open triggers: fan unplugged, CO2 simulated high, bus lost, low battery -> faceplate opens.
7. Record in test log T-FACE-1.

![D-FACEPLATE](diagrams/faceplate.svg)

**Expected result:** All interlocks pass on the mannequin.

**Safety checks:**
- Never close the faceplate by voice alone; closing is hold-to-run only.

**3D model:** [show the components of this step](../index.html#step-S36)

<a id="s37"></a>
### Step 37 (S37): Install the shoulder pod mechanisms

**Objective:** Decorative pods raise/lower smoothly inside the pauldrons.

**Complete first:** [S35](#s35), [S10](#s10)

**Installs:** [ACT-003](BOM.md#act-003) Shoulder pod servos - Feetech ST3215-7.4V (STS3215), [DEC-001](BOM.md#dec-001) Shoulder 'micro-missile' pods (decorative, sealed)

**Also uses:** [ARM-020](BOM.md#arm-020), [ACT-002](BOM.md#act-002)

**Materials:** -

**Time (estimate):** ~5 h hands-on + ~2 h printer

**Instructions:**

1. Print shoulder_pod and shoulder_pod_base (cad/shoulder_pod.scad). Fit the 623ZZ bearings in the pod ears, the M3 axle through the base, and drive the pod through a horn_adapter (cad/faceplate_hinge.scad) on the pivot axis; mount the base and ACT-003 in each pauldron.
2. Shape the pauldron so it covers the zone within 25 mm of the pivot: pinch force there is ~3x the force at the pod edge (ENGINEERING_CALCS section 3).
3. Calibrate on the chest node console the same way as S35: 'torque off', stow → 'cal closed', raise → 'cal open', 'torque on'. Uncalibrated pods never move.
4. Set angle limits so the pod never swings toward the head.
5. Test with the arm at all positions: the pod must not hit the helmet or pinch the shoulder.

**Expected result:** Pods deploy in ~1 s; no clash at any arm position; edge force <= 5 N (T-POD-1).

**Safety checks:**
- Pods are sealed dummies; confirm no openings before painting.

**3D model:** [show the components of this step](../index.html#step-S37)

## P10 - Cooling & ventilation

<a id="s38"></a>
### Step 38 (S38): Cooling integration and thermal test

**Objective:** Measured helmet ventilation and suit heat performance.

**Complete first:** [S33](#s33), [S21](#s21)

**Installs:** [CLG-003](BOM.md#clg-003) Back module fans - Noctua NF-A4x10 5V PWM, [CLG-004](BOM.md#clg-004) Vent mesh (aluminium speaker/vent mesh)

**Also uses:** [CLG-001](BOM.md#clg-001), [CLG-002](BOM.md#clg-002), [SEN-002](BOM.md#sen-002), [SEN-007](BOM.md#sen-007)

**Materials:** Anemometer or bag-inflation test

**Time (estimate):** ~6 h hands-on

**Instructions:**

1. Fit back module fans (CLG-003) and vent mesh (CLG-004).
2. Measure helmet airflow (bag inflation time method in ENGINEERING_CALCS).
3. Wearer seated, faceplate closed, 15 min: log helmet CO2 and suit temperature/humidity; abort if CO2 > 2500 ppm.
4. Repeat walking slowly with the cooling vest charged; record time to the JARVIS heat-stress warning.

![D-HELMET](diagrams/helmet.svg)

**Expected result:** Helmet CO2 stays < 2500 ppm seated with faceplate closed; suit temperature logged.

**Safety checks:**
- Buddy present; faceplate opens immediately on any discomfort.

**3D model:** [show the components of this step](../index.html#step-S38)

## P11 - Software (JARVIS) install

<a id="s39"></a>
### Step 39 (S39): Install and configure JARVIS

**Objective:** Voice assistant running locally on the Jetson.

**Complete first:** [S28](#s28), [S25](#s25)

**Also uses:** [CMP-001](BOM.md#cmp-001), [AUD-001](BOM.md#aud-001), [AUD-003](BOM.md#aud-003), [CMP-003](BOM.md#cmp-003)

**Materials:** Internet for the initial download only

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Clone this repository on the Jetson and run bash deploy/jetson/setup.sh (installs packages, the udev rule for /dev/suit-hub, a Python venv, Ollama + llama3.2:3b, the Piper voice, the TensorRT detector and the systemd unit). Install NVIDIA's PyTorch wheel for your JetPack first if you want vision.
2. Reboot, plug in the hub, check ls -l /dev/suit-hub.
3. Run python -m pytest -q in jarvis/ (all tests must pass), then python -m jarvis --sim --text, then python -m jarvis.selftest with the real hub.
4. Test the command list (docs/JARVIS_ARCHITECTURE.md): 'status report', 'battery', 'open faceplate', 'lights to 50 percent', 'what am I looking at'.
5. Enable the service: sudo systemctl enable --now jarvis.

![D-BUS](diagrams/bus.svg)

**Expected result:** Voice round-trip under ~3 s for simple commands, fully offline.

**Safety checks:**
- The safety supervisor (jarvis/jarvis/safety.py) must pass its unit tests before any actuator is enabled.

**3D model:** [show the components of this step](../index.html#step-S39)

<a id="s40"></a>
### Step 40 (S40): Install vision models

**Objective:** Object recognition on the front camera.

**Complete first:** [S39](#s39), [S27](#s27)

**Also uses:** [CMP-001](BOM.md#cmp-001), [HLM-001](BOM.md#hlm-001), [SEN-005](BOM.md#sen-005)

**Materials:** -

**Time (estimate):** ~3 h hands-on

**Instructions:**

1. Install the detector (YOLO-family, exported to TensorRT on the Jetson).
2. Configure target classes in jarvis/config.yaml (people, chairs, stairs, doors, your own named objects).
3. Benchmark fps with the LLM idle and active; keep vision >= 10 fps.

**Expected result:** Labelled objects appear in the HUD at >= 10 fps.

**Safety checks:**
- Vision is an aid, not a safety system: the wearer must still see directly through the eye openings.

**3D model:** [show the components of this step](../index.html#step-S40)

<a id="s41"></a>
### Step 41 (S41): Configure the HUD overlay

**Objective:** Readable, uncluttered HUD.

**Complete first:** [S39](#s39), [S32](#s32)

**Also uses:** [HUD-001](BOM.md#hud-001), [CMP-001](BOM.md#cmp-001)

**Materials:** -

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Run `python -m jarvis.hud` and adjust layout in config.yaml: status ribbon, battery, suit temperature, CO2, alerts, rear-camera inset.
2. Keep the centre 30 deg of view clear except for alerts.
3. Check readability against a bright window and in a dim room.

**Expected result:** HUD readable; centre of vision clear.

**Safety checks:**
- HUD must never block the central view; alerts flash at the edges.

**3D model:** [show the components of this step](../index.html#step-S41)

## P12 - System integration

<a id="s42"></a>
### Step 42 (S42): Assemble the back module

**Objective:** Compute, power and fans integrated into the back frame.

**Complete first:** [S21](#s21), [S25](#s25), [S32](#s32)

**Installs:** [PWR-001](BOM.md#pwr-001) Battery A - Anker 737 Power Bank (PowerCore 24K), [PWR-002](BOM.md#pwr-002) Battery B - Anker 737 Power Bank (PowerCore 24K), [PWR-003](BOM.md#pwr-003) USB-C PD trigger - Adafruit HUSB238 breakout, [PWR-013](BOM.md#pwr-013) USB-C to USB-C cables, 5 A (e-marked), short, [HDW-001](BOM.md#hdw-001) M3 socket-head screw & nut assortment (stainless)

**Also uses:** [STR-004](BOM.md#str-004), [CMP-001](BOM.md#cmp-001), [CMP-003](BOM.md#cmp-003), [PWR-007](BOM.md#pwr-007), [HUD-002](BOM.md#hud-002), [HUD-003](BOM.md#hud-003), [CLG-003](BOM.md#clg-003)

**Tools:** TLS-002 Temperature-controlled soldering iron + heat-set tip

**Materials:** HDW-001

**Time (estimate):** ~8 h hands-on

**Instructions:**

1. Mount batteries in their cradles with positive latches; route the PD leads.
2. Mount the Jetson with the heatsink in the fan airflow path; the hub beside it.
3. Mount the power board, INA260s and HUD adapter; keep power and USB/video cables apart.
4. Close the module and run 30 min at design load: check temperatures (Jetson, bucks, batteries).

![D-POWER](diagrams/power.svg)

![D-BUS](diagrams/bus.svg)

**Expected result:** Back module complete; temperatures within limits.

**Safety checks:**
- Batteries must be removable without tools in < 30 s (service hatch).

**3D model:** [show the components of this step](../index.html#step-S42)

<a id="s43"></a>
### Step 43 (S43): Route the harnesses through the suit

**Objective:** All branches routed, strain-relieved and pluggable at module boundaries.

**Complete first:** [S42](#s42), [S14](#s14)

**Also uses:** [CMP-006](BOM.md#cmp-006), [HLM-004](BOM.md#hlm-004), [PWR-011](BOM.md#pwr-011), [HDW-003](BOM.md#hdw-003)

**Tools:** TLS-005 Crimp tools (JST-GH/PH, ferrule) + wire strippers

**Materials:** Cable clips, sleeving

**Time (estimate):** ~10 h hands-on

**Instructions:**

1. Route arm branches along the vest shoulder straps to the forearm bays with service loops at shoulders and elbows.
2. Route the leg (boot light) harness from the chest node down the hip belt with a disconnect at the hip.
3. Strain-relieve every connector; no cable may cross a joint without a loop.
4. Run full range-of-motion: watch for cable tension at each joint.

![D-BUS](diagrams/bus.svg)

**Expected result:** No cable tension at full range of motion.

**Safety checks:**
- No exposed conductors anywhere.

**3D model:** [show the components of this step](../index.html#step-S43)

<a id="s44"></a>
### Step 44 (S44): Full-system power-up (on a stand, not worn)

**Objective:** Everything works together before anyone wears it.

**Complete first:** [S43](#s43), [S36](#s36), [S37](#s37), [S38](#s38), [S39](#s39)

**Also uses:** [CMP-001](BOM.md#cmp-001), [CMP-003](BOM.md#cmp-003), [CMP-004](BOM.md#cmp-004), [PWR-009](BOM.md#pwr-009)

**Tools:** TLS-004 Digital multimeter

**Materials:** Mannequin or stand

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Mount the suit on a stand; switch on Bank A then Bank B.
2. Run the automated self-test (`python -m jarvis.selftest`): every component reports, every interlock is exercised.
3. Press the E-stop during a faceplate motion and during a lighting effect: both stop instantly.
4. Run 60 min idle + effects cycle; log temperatures and energy used.

![D-POWER](diagrams/power.svg)

![D-BUS](diagrams/bus.svg)

**Expected result:** Self-test passes 100%; 60-minute run logged.

**Safety checks:**
- Do not wear the suit until this step passes.

**3D model:** [show the components of this step](../index.html#step-S44)

## P13 - Testing, qualification & maintenance

<a id="s45"></a>
### Step 45 (S45): Worn test level 1 (actuators disabled)

**Objective:** Electronics working while worn, with all motion disabled.

**Complete first:** [S44](#s44), [S17](#s17)

**Also uses:** [PWR-009](BOM.md#pwr-009), [SEN-002](BOM.md#sen-002), [SEN-007](BOM.md#sen-007), [HUD-001](BOM.md#hud-001)

**Materials:** Stopwatch, test log

**Time (estimate):** ~3 h hands-on

**Instructions:**

1. Actuators disabled in config (servo torque off) - faceplate fixed open.
2. Buddy present. Don, power up, run the status report.
3. 15-minute indoor walk; test HUD readability, voice commands, lighting effects.
4. Repeat the emergency removal drill powered (target times from S17).

![D-DOFF](diagrams/doffing.svg)

**Expected result:** Test T-WEAR-1 passed and logged.

**Safety checks:**
- Stop immediately on heat discomfort, CO2 alarm or any electrical smell.

**3D model:** [show the components of this step](../index.html#step-S45)

<a id="s46"></a>
### Step 46 (S46): Worn test level 2 (full system)

**Objective:** Full functionality while worn, including the faceplate.

**Complete first:** [S45](#s45)

**Also uses:** [ACT-001](BOM.md#act-001), [HLM-005](BOM.md#hlm-005), [ACT-004](BOM.md#act-004), [SEN-007](BOM.md#sen-007)

**Materials:** -

**Time (estimate):** ~3 h hands-on

**Instructions:**

1. Enable actuators with the torque limits from S35.
2. Faceplate cycles: open by voice, close by hold-to-run. Wearer releases button mid-close: must stop.
3. Buddy uses the manual release (ACT-004) once while worn.
4. 30-minute session; log CO2, temperature and power.

![D-FACEPLATE](diagrams/faceplate.svg)

**Expected result:** Test T-WEAR-2 passed and logged.

**Safety checks:**
- Buddy holds the E-stop position in view at all times.

**3D model:** [show the components of this step](../index.html#step-S46)

<a id="s47"></a>
### Step 47 (S47): Endurance and heat-stress test

**Objective:** Know the safe wear duration in your conditions.

**Complete first:** [S46](#s46)

**Also uses:** [CLG-001](BOM.md#clg-001), [SEN-002](BOM.md#sen-002), [PWR-012](BOM.md#pwr-012)

**Materials:** Water, shade

**Time (estimate):** ~4 h hands-on

**Instructions:**

1. Indoors at a known room temperature, wear for up to 90 min with 10-min breaks every 30 min.
2. Log suit internal temperature/humidity, helmet CO2, battery energy used.
3. Set the default session limit in config.yaml from the result (JARVIS will remind you).

**Expected result:** Documented safe session length.

**Safety checks:**
- Hydrate; abort on any heat-stress symptom (SAFETY.md).

**3D model:** [show the components of this step](../index.html#step-S47)

<a id="s48"></a>
### Step 48 (S48): Maintenance and pre-wear checklist

**Objective:** Keep the suit safe and reliable over time.

**Complete first:** [S47](#s47)

**Also uses:** [PWR-001](BOM.md#pwr-001), [PWR-002](BOM.md#pwr-002), [ACT-001](BOM.md#act-001), [ACT-004](BOM.md#act-004), [PWR-009](BOM.md#pwr-009), [STR-005](BOM.md#str-005), [HLM-004](BOM.md#hlm-004)

**Tools:** TLS-004 Digital multimeter, TLS-007 Force gauge (0-50 N) + ABC fire extinguisher + LiPo-safe bag

**Materials:** -

**Time (estimate):** ~2 h hands-on

**Instructions:**

1. Before every wear: say "JARVIS, preflight" and complete the guided checklist (battery inspection, self test, E-stop press/release, manual release, buddy, room); then inspect straps/buckles and check the helmet break-away. The session timer starts when the checklist passes.
2. Monthly: inspect solder joints and connectors, re-check servo torque limits and break-away force.
3. Store batteries at ~50% charge when unused for > 2 weeks.
4. Update docs/PROGRESS.md and data/status.json after any repair.

**Expected result:** Checklist completed and logged before every wear.

**Safety checks:**
- Retire any battery that swells, gets hot when idle, or was crushed.

**3D model:** [show the components of this step](../index.html#step-S48)
