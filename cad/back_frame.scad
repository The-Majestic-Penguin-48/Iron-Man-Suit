// Back module frame (STR-004): two printable plates joined by splice bars, battery cradles with a
// screwed-down retention bar (positive latch, not hook-and-loop alone), Jetson standoffs, a
// mounting grid for the power board, two 40 mm fan openings and 25 mm webbing slots for the vest
// (STR-002) and hip belt (STR-003).
//
// Print in PETG or ASA, NOT PLA (PLA softens at ~55-60 C; the Jetson heatsink and the bucks run warm).
// Each plate is 240 x ~190 mm so it fits a 256 mm bed. 4 perimeters, 30 % gyroid.
//
// Sources for the dimensions used here:
//   Anker 737 PowerCore 24K: 155.7 x 54.6 x 49.5 mm (anker.com/products/a1289); Anker's service
//     page lists 155.8 x 54.5 x 48.8 mm. The cradle clearance covers both; measure yours.
//   Jetson Orin Nano developer kit: 100 x 79 x 21 mm overall (NVIDIA user guide, hardware layout).
//     NVIDIA does not publish the mounting-hole coordinates in the user guide; they are in the
//     carrier board design files. jet_holes below is an ASSUMPTION (the older Jetson Nano kit's
//     86 x 58 mm pattern) and the holes are slotted +/-3 mm. MEASURE BEFORE PRINTING.
include <lib/common.scad>

part = "assembly";     // plate_lower | plate_upper | retention_bar | splice | assembly

W = 240;               // plate width
T = 4;                 // plate thickness
rib_h = 8; rib_t = 3;  // perimeter stiffening rib

// battery (PWR-001 / PWR-002) - verify with calipers
bat = [54.6, 155.8, 49.5];   // x (width), y (length, ports end toward +y), z (thickness)
bat_clr = 0.8;               // per side: covers the listing tolerance and a foam liner strip
cw = 3;                      // cradle wall
c_h = 32;                    // cradle wall height (battery stands proud so it can be gripped)
cin = [bat[0] + 2 * bat_clr, bat[1] + 2 * bat_clr];
c_y0 = 10;
c_x = [12, 12 + cin[0] + 2 * cw + 6];
bar_z = bat[2] + bat_clr + 2;          // underside of retention bar (2 mm foam pad on top of battery)
L_lower = c_y0 + cin[1] + 2 * cw + 18; // lower plate height

// Jetson (CMP-001)
jet = [100, 79];
jet_holes = [86, 58];        // ASSUMPTION - verify against your carrier board
jet_c = [72, 92];            // centre on the upper plate
jet_stand = 10;              // standoff height: airflow under the carrier
L_upper = 185;

// power board grid (PWR-005/006/007/012, CMP-003): M3 insert bosses on a 20 mm grid, so boards
// whose hole patterns are not yet measured can be fixed with printed adapter plates.
grid_pitch = 20;

module plate(L, seam_top) {
  difference() {
    union() {
      cube([W, L, T]);
      // ribs on the three non-seam edges (seam edge carries splice bosses instead)
      cube([rib_t, L, rib_h]); translate([W - rib_t, 0, 0]) cube([rib_t, L, rib_h]);
      if (seam_top) cube([W, rib_t, rib_h]); else translate([0, L - rib_t, 0]) cube([W, rib_t, rib_h]);
    }
    // webbing slots for 25 mm straps, two each side
    for (x = [rib_t + 3, W - rib_t - 3 - 5], y = [L * 0.3, L * 0.7]) translate([x, y - 13.5, -1]) cube([5, 27, T + 2]);
  }
}

// splice bosses along the seam edge (y = 0 or y = L); the splice bar screws to them from below
splice_x = [40, 120, 200];
module splice_bosses(y) {
  for (x = splice_x, dy = [-7, 7]) translate([x, y + dy, 0]) difference() {
    cylinder(d = 9, h = T + 4);
    translate([0, 0, -1]) cylinder(d = m3_clear, h = 2);        // screw pilot through the plate
    translate([0, 0, T + 4 - m3_insert_h]) insert_hole();
  }
}

module cradle(x) {
  translate([x, c_y0, 0]) difference() {
    union() {
      difference() {
        cube([cin[0] + 2 * cw, cin[1] + 2 * cw, c_h]);
        translate([cw, cw, T]) cube([cin[0], cin[1], c_h]);
        // port end (+y) open above the plate so the USB-C cables leave straight out
        translate([cw + 6, cin[1] + cw - 1, T + 4]) cube([cin[0] - 12, cw + 2, c_h]);
        // finger notches on both long sides for removal
        for (xx = [-1, cin[0] + cw - 1]) translate([xx, cin[1] / 2 - 15 + cw, c_h - 14]) cube([cw + 2, 30, 15]);
      }
      // retention posts at both ends of the long walls, up to the bar height
      for (xx = [0, cin[0] + cw], yy = [cin[1] * 0.2, cin[1] * 0.8]) translate([xx, yy, 0]) post();
    }
    // drain/vent holes in the floor
    for (yy = [30 : 25 : cin[1] - 20]) translate([cw + cin[0] / 2, cw + yy, -1]) cylinder(d = 10, h = T + 2);
  }
}
module post() {
  difference() {
    cube([cw, 12, bar_z]);
    translate([cw / 2, 6, bar_z - m3_insert_h]) insert_hole();
  }
}

// the bar spans one cradle and screws to two posts with M3 thumbscrews (positive latch)
module retention_bar() {
  bl = cin[0] + 2 * cw + 16;
  difference() {
    translate([-8, 0, 0]) rounded_box([bl, 12, 5], 2);
    for (xx = [cw / 2, cin[0] + cw + cw / 2]) translate([xx, 6, -1]) cylinder(d = m3_clear, h = 7);
  }
}

module grid_bosses(x0, y0, nx, ny) {
  for (i = [0 : nx - 1], j = [0 : ny - 1]) translate([x0 + i * grid_pitch, y0 + j * grid_pitch, 0]) difference() {
    cylinder(d = 8, h = T + 5);
    translate([0, 0, T + 5 - m3_insert_h]) insert_hole();
  }
}

module plate_lower() {
  difference() {
    union() {
      plate(L_lower, false);
      for (x = c_x) cradle(x);
      grid_bosses(c_x[1] + cin[0] + 2 * cw + 14, 20, 4, 8);   // power board area
      splice_bosses(L_lower);
    }
    // hip-belt slots along the bottom edge (STR-003)
    for (x = [40, W - 40 - 40]) translate([x, 4, -1]) cube([40, 5, T + 2]);
  }
}

module fan_opening(c) {
  translate([c[0], c[1], -1]) cylinder(d = fan_s - 2, h = T + 2);
  for (sx = [-1, 1], sy = [-1, 1]) translate([c[0] + sx * fan_pitch / 2, c[1] + sy * fan_pitch / 2, -1]) cylinder(d = m3_insert_d, h = T + 2);
}
fans = [[195, 55], [195, 125]];

module jetson_standoffs() {
  for (sx = [-1, 1], sy = [-1, 1]) translate([jet_c[0] + sx * jet_holes[0] / 2, jet_c[1] + sy * jet_holes[1] / 2, 0]) difference() {
    hull() for (d = [-3, 3]) translate([d, 0, 0]) cylinder(d = 9, h = T + jet_stand);
    hull() for (d = [-3, 3]) translate([d, 0, T + jet_stand - 8]) cylinder(d = 2.6, h = 9);  // M3 self-tap slot
  }
}

module plate_upper() {
  difference() {
    union() {
      plate(L_upper, true);
      jetson_standoffs();
      grid_bosses(20, 150, 6, 1);   // hub (CMP-003) / CAN transceiver strip
      splice_bosses(0);
      // fan seats: a raised ring so the 10 mm fan clears the plate ribs
      for (c = fans) translate([c[0], c[1], 0]) difference() {
        translate([-fan_s / 2 - 2, -fan_s / 2 - 2, 0]) cube([fan_s + 4, fan_s + 4, T + 2]);
        translate([-fan_s / 2 - 0.3, -fan_s / 2 - 0.3, T]) cube([fan_s + 0.6, fan_s + 0.6, 3]);
      }
    }
    for (c = fans) fan_opening(c);
    // vent slots under the Jetson heatsink
    for (i = [-3 : 3]) translate([jet_c[0] + i * 11 - 2.5, jet_c[1] - 25, -1]) cube([5, 50, T + 2]);
  }
}

module splice() {
  difference() {
    translate([-12, -14, 0]) rounded_box([24, 28, 3], 3);
    for (dy = [-7, 7]) translate([0, dy, -1]) cylinder(d = m3_clear, h = 5);
  }
}

if (part == "plate_lower") plate_lower();
else if (part == "plate_upper") plate_upper();
else if (part == "retention_bar") retention_bar();
else if (part == "splice") splice();
else {
  color("SteelBlue") plate_lower();
  color("SteelBlue") translate([0, L_lower, 0]) plate_upper();
  for (x = splice_x) color("orange") translate([x, L_lower, -3.2]) splice();
  for (x = c_x) {
    color("DimGray", 0.6) translate([x + cw + bat_clr, c_y0 + cw + bat_clr, T]) cube([bat[0], bat[1], bat[2]]);
    for (yy = [cin[1] * 0.2, cin[1] * 0.8]) color("orange") translate([x, c_y0 + yy, bar_z]) retention_bar();
  }
  color("ForestGreen", 0.7) translate([jet_c[0] - jet[0] / 2, L_lower + jet_c[1] - jet[1] / 2, T + jet_stand]) cube([jet[0], jet[1], 21]);
}
