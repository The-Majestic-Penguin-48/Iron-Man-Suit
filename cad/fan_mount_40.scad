// 40 mm fan mount / duct for the helmet (CLG-002) and back module (CLG-003). One file, two styles:
//   style = "helmet": curved bonding flange, guard grille on the face side (fingers and hair stay out)
//   style = "back":   flat plate with M3 holes for the back module frame (STR-004)
// The fan screws into the 4 x M3 heat-set inserts on the 32 mm square. Aluminium vent mesh (CLG-004)
// is glued over the outside opening of the shell.
include <lib/common.scad>

style = "helmet";
shell_r = 110;          // local helmet radius at the mounting spot (from the fitted CAD, S04)
flange = 6;

module fan_body() { translate([-fan_s / 2, -fan_s / 2, 0]) cube([fan_s, fan_s, fan_t]); }

module grille(t) {
  // 2 mm bars, 4 mm gaps: finger-safe for adults (bars stop a 6 mm probe), low flow loss (estimate)
  difference() {
    cylinder(d = fan_s - 2, h = t);
    for (i = [-4:4]) translate([i * 4.6 - 1.3, -fan_s, -1]) cube([2.6, 2 * fan_s, t + 2]);
  }
  cylinder(d = 12, h = t);   // hub cover over the motor
}

module mount() {
  h = 8;
  difference() {
    union() {
      translate([-(fan_s + 2 * flange) / 2, -(fan_s + 2 * flange) / 2, 0])
        rounded_box([fan_s + 2 * flange, fan_s + 2 * flange, h], 4);
      if (style == "helmet")
        // curved foot: intersect a slab with the helmet sphere so the flange follows the shell
        intersection() {
          translate([0, 0, -6]) cylinder(d = fan_s + 2 * flange + 10, h = 6);
          translate([0, 0, -shell_r]) sphere(r = shell_r + 0.01, $fn = 160);
        }
    }
    translate([0, 0, -10]) cylinder(d = fan_s - 2, h = 30);
    for (x = [-1, 1], y = [-1, 1]) translate([x * fan_pitch / 2, y * fan_pitch / 2, h - m3_insert_h]) insert_hole();
    if (style == "back")
      for (x = [-1, 1], y = [-1, 1]) translate([x * (fan_s / 2 + 3), y * (fan_s / 2 + 3), -1]) cylinder(d = m3_clear, h = h + 2);
  }
  if (style == "helmet") grille(2);   // guard on the shell side; the fan screws onto the top face
}

mount();
