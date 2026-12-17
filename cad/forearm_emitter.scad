// Forearm "emitter" housing (DEC-002): a DECORATIVE light bar on top of each forearm.
// A 6-LED strip segment (LGT-002) shines up through an opal diffuser that slides into the top.
// The front end is CLOSED: there is no aperture, lens or emitter of any kind (SAFETY.md section 11).
// No laser diode of any class is used anywhere in this project.
include <lib/common.scad>

part = "body";              // body | diffuser | assembly

led_n = 6; led_pitch = 1000 / 60;
strip_w = 10.2; strip_t = 3.0;      // 60 LED/m strip - verify yours
L = led_n * led_pitch + 12;         // ~112 mm box + closed nose = ~129 mm overall
W = 24; H = 22; wall = 2; floor_t = 6;   // floor holds the M3 inserts below the strip
dif_t = 2.0;                        // opal acrylic or white PETG (LGT-005)

module body() {
  difference() {
    hull() {                                         // tapered nose for the look; end stays solid
      translate([0, 0, 0]) rounded_box([L, W, H], 3);
      translate([L + 8, W / 2, H / 2]) scale([1, W / H, 1]) cylinder(d = H * 0.8, h = 0.01);
    }
    // strip channel on the floor
    translate([wall + 2, (W - strip_w) / 2 - 0.2, floor_t]) cube([led_n * led_pitch + 4, strip_w + 0.4, H]);
    // diffuser slot: open at the REAR end only, so the diffuser slides in from behind
    translate([-1, wall - 0.6, H - wall - dif_t - 0.3]) cube([led_n * led_pitch + 7, W - 2 * wall + 1.2, dif_t + 0.6]);
    // light window above the diffuser
    translate([wall + 2, wall + 1, H - wall - 1]) cube([led_n * led_pitch + 4, W - 2 * wall - 2, wall + 2]);
    // wire exit at the rear, into the forearm
    translate([-1, W / 2 - 3, floor_t]) cube([wall + 4, 6, 5]);
    // two M3 inserts in the base to screw it to ARM-023
    for (x = [15, L - 30]) translate([x, W / 2, -0.01]) insert_hole(4.5);
  }
}

module diffuser() { cube([led_n * led_pitch + 6, W - 2 * wall + 0.6, dif_t]); }

if (part == "body") body();
else if (part == "diffuser") diffuser();
else { color("DimGray") body(); color("white", 0.8) translate([0, wall - 0.3, H - wall - dif_t - 0.15]) diffuser(); }
