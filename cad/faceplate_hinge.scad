// Faceplate hinge, servo coupling, manual release and open detent (ARM-002, ACT-001, ACT-004, ACT-005).
// One set per side; print the right side mirrored (mirror([1,0,0]) or slicer mirror).
//
// Stack along the hinge axis (X, outside -> inside of the helmet):
//   helmet shell | hinge_boss (bonded, holds the M3 axle screw) | arm_hub (2 x 623ZZ, rotates, carries the
//   faceplate ear) | horn_adapter (screwed to the servo horn) | STS3215 in servo_cradle (bonded to shell)
// Coupling: a 3 mm steel dowel (lock pin) slides axially in the arm_hub and engages a hole in the
// horn_adapter. A spring pushes it in; the release cable (to the pull tab, right jaw) pulls it out and the
// faceplate then swings freely on its bearings - this is the manual release of ACT-004.
// Open detent: magnet in the arm_hub meets a magnet/steel disc in detent_block at 75 degrees.
//
// Render one part:  openscad -D 'part="arm_hub"' -o arm_hub.stl faceplate_hinge.scad
include <lib/common.scad>

part = "assembly";   // hinge_boss | arm_hub | horn_adapter | servo_cradle | detent_block | pull_tab | assembly

hub_d = 30;          // arm hub diameter
hub_w = 2 * brg_w + 4;
pin_r = 10.5;        // lock pin radius from axis
pin_d = 3.0;         // steel dowel
open_deg = 75;
detent_r = 22;       // magnet radius from axis
gap = 1.0;           // running gap between hub and adapter

module hinge_boss() {
  // 3 mm bonding flange (sand + epoxy to the inside of the temple) + boss with nut trap for the axle screw
  difference() {
    union() {
      cylinder(d = 38, h = 3);
      cylinder(d = 16, h = 9);
    }
    translate([0, 0, -1]) cylinder(d = m3_clear, h = 20);
    translate([0, 0, 9 - m3_nut_h - 0.3 + 0.01]) nut_trap();
    // 3 glue keys
    for (a = [0, 120, 240]) rotate(a) translate([14, 0, -1]) cylinder(d = 3, h = 5);
  }
}

module arm_hub() {
  difference() {
    union() {
      cylinder(d = hub_d, h = hub_w);
      // ear that carries the faceplate: bolts to two inserts moulded in the faceplate edge
      hull() {
        translate([0, -8, 0]) cube([1, 16, hub_w]);
        translate([60, -9, 0]) cube([12, 18, hub_w]);
      }
    }
    // bearing pockets in both faces; fit a 4 mm spacer tube (or M3 washers) between the inner races
    translate([0, 0, -0.01]) cylinder(d = brg_press, h = brg_w);
    translate([0, 0, hub_w - brg_w + 0.01]) cylinder(d = brg_press, h = brg_w);
    translate([0, 0, -1]) cylinder(d = 6, h = hub_w + 2);
    // lock pin bore (through) + spring pocket from the outer face
    translate([pin_r, 0, -1]) cylinder(d = pin_d + 2 * clr, h = hub_w + 2);
    translate([pin_r, 0, -1]) cylinder(d = 5.2, h = 4);
    // release cable slot: cable from the pin head out to the pull tab
    translate([pin_r, -1, -1]) cube([20, 2, 3.2]);
    // detent magnet pocket on the inner face
    translate([detent_r * cos(200), detent_r * sin(200), hub_w - mag_h]) cylinder(d = mag_pocket, h = mag_h + 1);
    // faceplate bolts
    for (x = [56, 68]) translate([x, 0, -1]) cylinder(d = m3_clear, h = hub_w + 2);
  }
}

module horn_adapter() {
  t = 6;
  difference() {
    cylinder(d = hub_d, h = t);
    // recess for the supplied round horn, centred on the servo shaft
    translate([0, 0, -0.01]) cylinder(d = horn_d + 2 * clr, h = horn_h + 0.2);
    for (a = [0:90:270]) rotate(a) translate([horn_pcd / 2, 0, -1]) cylinder(d = horn_screw, h = t + 2);
    translate([0, 0, -1]) cylinder(d = 6, h = t + 2);            // horn centre screw access
    // lock pin engagement hole (4 mm deep) with a lead-in chamfer
    translate([pin_r, 0, t - 4]) cylinder(d = pin_d + 0.15, h = 5);
    translate([pin_r, 0, t - 1]) cylinder(d1 = pin_d, d2 = pin_d + 2, h = 1.01);
  }
}

// Servo cradle: the STS3215 sits shaft-out, held by two zip ties through the slots; three posts reach
// back to the helmet shell beside the hinge boss and are bonded there. The posts stay out of the arm
// hub's swept volume (0..75 deg plus the ear width) - check again if you change open_deg or the ear.
cradle_h = 22;
z_horn = 9.5 + hub_w + gap + 6;                       // horn face height above the shell (assembly)
rim_above_shell = z_horn + horn_h + sts_h + 3 - cradle_h;

module servo_cradle() {
  w = sts_w + 2 * clr; l = sts_l + 2 * clr; wall = 3;
  // post positions in cradle coordinates (origin at cradle cavity corner, shaft at x = sts_shaft_off, y = w/2)
  posts = [[-wall, -wall], [-wall, w + wall], [l + wall, -wall]];
  difference() {
    union() {
      translate([-wall, -wall, 0]) cube([l + 2 * wall, w + 2 * wall, cradle_h]);
      for (p = posts) translate([p[0], p[1], 0]) {
        cylinder(d = 9, h = cradle_h + rim_above_shell);   // 9 mm: carries the servo reaction torque (~0.4 N*m)
        translate([0, 0, cradle_h + rim_above_shell - 2]) cylinder(d = 16, h = 2);   // bonding foot
      }
    }
    translate([0, 0, 3]) cube([l, w, cradle_h]);
    for (x = [12, l - 12]) translate([x - 2.5, -wall - 1, 8]) cube([5, w + 2 * wall + 2, 2.2]);   // zip-tie slots
    translate([l - 1, w / 2 - 5, 6]) cube([wall + 2, 10, 8]);                                        // cable exit
  }
}

module detent_block() {
  // bonded to the helmet inner wall so that its magnet faces the hub magnet at the open angle.
  // Holding force is set by the printed gap g (shim or reprint): target 2.3-7.5 N at 22 mm radius
  // (>= 3 x gravity torque, but well below what the torque-limited servos can pull off) - measure in S36.
  g = 1.0;
  difference() {
    rounded_box([20, 16, 6 + g], 2);
    translate([10, 8, 6 + g - mag_h - g]) cylinder(d = mag_pocket, h = mag_h + 0.01);   // magnet sits g below the face
  }
}

module pull_tab() {
  // recessed outside the right jaw; the release cable (bike brake inner, 1.2 mm) is clamped by a set screw
  difference() {
    union() {
      rounded_box([28, 14, 4], 3);
      translate([20, 7, 0]) cylinder(d = 10, h = 8);
    }
    translate([7, 7, -1]) cylinder(d = 8, h = 6);                 // finger hole (gloved: widen if needed)
    translate([20, 7, 2]) rotate([0, 90, 0]) cylinder(d = 1.6, h = 10, center = true);
    translate([20, 7, 4]) insert_hole(5);                          // M3 set screw clamps the cable
  }
}

module assembly() {
  color("gray") hinge_boss();
  translate([0, 0, 9.5]) rotate([0, 0, 0]) color("lightblue") arm_hub();
  translate([0, 0, 9.5 + hub_w + gap]) color("orange") horn_adapter();
  // servo lies in the cradle shaft-up; the cradle is flipped so the shaft faces the horn adapter
  translate([-sts_shaft_off - clr, sts_w / 2 + clr, z_horn + horn_h + sts_h + 3]) rotate([180, 0, 0]) color("dimgray") servo_cradle();
  translate([-sts_shaft_off, -sts_w / 2, z_horn + horn_h]) color("black", 0.6) cube([sts_l, sts_w, sts_h]);
  translate([0, 0, 9.5]) rotate([0, 0, open_deg]) color("lightblue", 0.25) arm_hub();
}

if (part == "hinge_boss") hinge_boss();
else if (part == "arm_hub") arm_hub();
else if (part == "horn_adapter") horn_adapter();
else if (part == "servo_cradle") servo_cradle();
else if (part == "detent_block") detent_block();
else if (part == "pull_tab") pull_tab();
else assembly();
