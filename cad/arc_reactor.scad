// Arc reactor housing (LGT-001): NeoPixel Ring 24 behind an opal diffuser (LGT-005), mounted in the
// chest plate opening (ARM-010). Light only. Print the body in PETG/ASA (LEDs at full white get warm),
// the diffuser in white/natural PETG at 0.8-1.2 mm (or cut 2 mm opal acrylic).
include <lib/common.scad>

part = "body";        // body | diffuser | retainer | assembly
od = 92;              // visible outer diameter (matches the chest plate opening, S04)
depth = 18;
lip = 3;

module body() {
  difference() {
    union() {
      cylinder(d = od, h = depth);
      cylinder(d = od + 10, h = 2.5);                                  // flange behind the chest plate
    }
    translate([0, 0, 2.5]) cylinder(d = od - 2 * lip, h = depth);       // front cavity
    translate([0, 0, -1]) cylinder(d = ring24_od + 1, h = 4);          // ring seat (from the back)
    translate([0, 0, -1]) cylinder(d = 30, h = 6);                     // wiring/cooling hole
    // decorative "coil" ribs are printed into the front cavity floor as raised segments
    for (a = [0:30:330]) rotate(a) translate([ring24_id / 2 - 1, -3, 2.4]) cube([8, 6, 0.01]);
    for (a = [45, 165, 285]) rotate(a) translate([od / 2 + 2.5, 0, -1]) cylinder(d = m3_clear, h = 5);
    translate([0, -4, -1]) cube([od / 2 + 6, 8, 2]);                   // cable channel in the flange
  }
  // coil segments (decor) - between them light passes to the diffuser
  for (a = [15:30:345]) rotate(a) translate([ring24_id / 2 - 2, -3.5, 2.5]) cube([10, 7, 8]);
}

module diffuser() {
  difference() {
    cylinder(d = od - 2 * lip - 0.4, h = 1.0);
    translate([0, 0, -1]) cylinder(d = 18, h = 3);                     // centre window for the core detail
  }
}

module retainer() {
  // presses the ring into its seat from the back, with a cable slot
  difference() {
    cylinder(d = ring24_od + 6, h = 3);
    translate([0, 0, -1]) cylinder(d = ring24_id - 2, h = 5);
    translate([ring24_od / 2 - 4, -3, -1]) cube([10, 6, 5]);
  }
}

if (part == "body") body();
else if (part == "diffuser") diffuser();
else if (part == "retainer") retainer();
else { body(); color("white", 0.6) translate([0, 0, depth - 1]) diffuser(); color("green") translate([0, 0, -3]) retainer(); }
