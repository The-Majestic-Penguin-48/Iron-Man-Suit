// Palm "repulsor" bezel (LGT-003 ring 16 + SEN-006 round FSR). Light-only effect: the FSR under the
// centre cap triggers a brief brightening of the ring (firmware src/arm.cpp). Nothing is emitted.
include <lib/common.scad>

part = "bezel";      // bezel | cap | assembly
fsr_d = 18.6;        // round FSR pad diameter (Interlink 402 size; Adafruit says the Alpha MF01A is the same size) - verify
bezel_od = 56;
h = 9;

module bezel() {
  difference() {
    hull() { cylinder(d = bezel_od, h = 2); translate([0, 0, h - 1]) cylinder(d = bezel_od - 6, h = 1); }
    translate([0, 0, -0.01]) cylinder(d = ring16_od + 0.8, h = ring_t + 0.3);   // ring seat (back side)
    translate([0, 0, ring_t]) difference() {                                      // light channel to the front
      cylinder(d = ring16_od - 1, h = h);
      translate([0, 0, -1]) cylinder(d = ring16_id + 1, h = h + 2);
    }
    translate([0, 0, -1]) cylinder(d = ring16_id - 2, h = h + 2);                // FSR + cap well
    translate([ring16_od / 2 - 2, -3, -0.01]) cube([12, 6, 2]);                  // wire exit
    for (a = [0, 120, 240]) rotate(a) translate([bezel_od / 2 - 3.5, 0, -0.01]) cylinder(d = m3_insert_d, h = 5);
  }
}

module cap() {
  // floating cap pressing on the FSR; clearance so it never jams
  cap_d = ring16_id - 2 - 2 * 0.4;
  union() {
    cylinder(d = cap_d, h = 2);
    translate([0, 0, 2]) cylinder(d1 = cap_d, d2 = cap_d - 6, h = 3);
    translate([0, 0, -1.2]) cylinder(d = 8, h = 1.2);    // load button concentrates force on the FSR active area
  }
}

if (part == "bezel") bezel();
else if (part == "cap") cap();
else { bezel(); color("silver") translate([0, 0, 1.5]) cap(); }
