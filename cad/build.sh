#!/usr/bin/env bash
# Regenerate all STLs and preview images (needs OpenSCAD; previews also need xvfb-run on a headless machine).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p stl img
OUT="${STL_DIR:-stl}"; mkdir -p "$OUT"
exp() { openscad -q --hardwarnings -D "$2" -o "$OUT/$3.stl" "$1"; echo "$OUT/$3.stl"; }
for p in hinge_boss arm_hub horn_adapter servo_cradle detent_block pull_tab; do exp faceplate_hinge.scad "part=\"$p\"" "face_$p"; done
exp fan_mount_40.scad 'style="helmet"' fan_helmet
exp fan_mount_40.scad 'style="back"' fan_back
for p in body diffuser retainer; do exp arc_reactor.scad "part=\"$p\"" "reactor_$p"; done
for p in bezel cap; do exp palm_repulsor.scad "part=\"$p\"" "palm_$p"; done
for p in base lid; do exp umbilical_clamp.scad "part=\"$p\"" "umbilical_$p"; done
for p in plate_lower plate_upper retention_bar splice; do exp back_frame.scad "part=\"$p\"" "back_$p"; done
for p in hud_brow_bar hud_stalk hud_pad cable_clip eye_led_channel; do exp helmet_interior.scad "part=\"$p\"" "$p"; done
for p in pod pod_base; do exp shoulder_pod.scad "part=\"$p\"" "shoulder_$p"; done
exp back_flap.scad 'part="flap"' back_flap
for p in body diffuser; do exp forearm_emitter.scad "part=\"$p\"" "emitter_$p"; done
[ "${NO_IMG:-0}" = 1 ] && exit 0   # CI: STLs only
RUN=""; command -v xvfb-run >/dev/null && RUN="xvfb-run -a"
img() { $RUN openscad -q $4 --imgsize=1400,1000 --colorscheme=Tomorrow --viewall --autocenter --camera=0,0,0,55,0,35,0 -D "$2" -o "img/$3.png" "$1" || echo "preview skipped: $3"; }
img faceplate_hinge.scad 'part="assembly"' faceplate_hinge ""
img fan_mount_40.scad 'style="helmet"' fan_mount_40 --render
img arc_reactor.scad 'part="assembly"' arc_reactor ""
img palm_repulsor.scad 'part="assembly"' palm_repulsor ""
img umbilical_clamp.scad 'part="assembly"' umbilical_clamp ""
img back_frame.scad 'part="assembly"' back_frame ""
img helmet_interior.scad 'part="assembly"' helmet_interior ""
img shoulder_pod.scad 'part="assembly"' shoulder_pod ""
img forearm_emitter.scad 'part="assembly"' forearm_emitter ""
img back_flap.scad 'part="assembly"' back_flap ""
