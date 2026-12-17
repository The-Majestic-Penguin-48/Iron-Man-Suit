// Decorative shoulder pod (DEC-001) and its servo mount (ACT-003), inside each pauldron (ARM-020).
//
// SAFETY (docs/SAFETY.md section 11): the pod is a SOLID printed prop. The "tubes" are raised relief on a
// closed face: there are no bores, no openings, no springs, no stored energy and nothing that can be
// launched. The LED "tips" are a light ring behind a solid diffuser. Do not modify it to open the tubes.
//
// Motion: the STS3215 lifts the pod about 35 deg about a pivot at its rear edge, at a 12 % torque limit
// (firmware). The pivot uses the same M3 axle + 623ZZ hardware as the faceplate hinge.
include <lib/common.scad>

part = "assembly";   // pod | pod_base | assembly

pod = [70, 70, 30];          // matches the model box in data/components.json (DEC-001)
tube_d = 14; tube_relief = 1.6;
ear_t = 6; ear_h = 18;
pivot_z = 10;

module pod() {
  difference() {
    union() {
      // solid body (print 15 % infill, it is decorative)
      rounded_box(pod, 4);
      // closed "tube" relief: raised rings on the solid front face (z top) - NOT holes
      for (i = [0 : 1], j = [0 : 1]) translate([20 + i * 30, 20 + j * 30, pod[2]]) difference() {
        cylinder(d = tube_d + 4, h = tube_relief);
        translate([0, 0, tube_relief - 0.6]) cylinder(d = tube_d, h = 1);   // 0.6 mm shallow dish, closed
      }
      // pivot ears at the rear edge (y = 0)
      for (x = [0, pod[0] - ear_t]) translate([x, -ear_h + 6, 2]) cube([ear_t, ear_h, pivot_z + 5]);   // starts 2 mm up so the rear corner clears the base when raised
    }
    for (x = [-1, pod[0] - ear_t - 1]) translate([x, -ear_h / 2 + 6 - 3, pivot_z]) rotate([0, 90, 0]) cylinder(d = brg_press, h = ear_t + 2);
    // underside pocket for the LED ring wiring and the horn adapter (does not reach the top face)
    translate([pod[0] / 2, pod[1] / 2, -0.01]) cylinder(d = 26, h = pod[2] - 8);
  }
}

// base: screwed inside the pauldron. Carries the M3 axle (both ends, outside the pod ears) and has
// a hole pattern for the faceplate-hinge servo_cradle on the right ear: the STS3215 shaft sits on the
// pivot axis and drives the pod through a horn_adapter (cad/faceplate_hinge.scad), as on the faceplate.
piv_y = -ear_h / 2 + 3;
module pod_base() {
  difference() {
    union() {
      translate([-12, piv_y - 14, -4]) cube([pod[0] + 24, 28, 3]);   // 1 mm below the resting pod
      for (x = [-7, pod[0] + 1]) translate([x, piv_y - 8, -4]) cube([6, 16, pivot_z + 12]);
    }
    translate([-20, piv_y, pivot_z]) rotate([0, 90, 0]) cylinder(d = m3_clear, h = pod[0] + 40);
    for (x = [-7, pod[0] + 1]) translate([x + 3, piv_y, pivot_z]) rotate([0, 90, 0]) translate([0, 0, -4]) nut_trap(); // M3 nut, axle clamp
    for (x = [-8, pod[0] + 8], y = [piv_y - 10, piv_y + 10]) translate([x, y, -5]) cylinder(d = m3_clear, h = 5);
  }
}

if (part == "pod") pod();
else if (part == "pod_base") pod_base();
else {
  color("SteelBlue") pod_base();
  color("DimGray") translate([0, 0, 0]) translate([0, -ear_h / 2 + 3, pivot_z]) rotate([35, 0, 0]) translate([0, ear_h / 2 - 3, -pivot_z]) pod();
}
