// DEC-004 static back flap (decorative, does not move in v1).
// A tapered panel with rounded edges and corners (no points: people bump into the wearer's back),
// standing 6 mm off the back plate on two posts so air can still pass underneath.
// Print one, mirror it in the slicer for the other side.
include <lib/common.scad>

part = "flap";              // flap | assembly

Lb = 80;    // width at the root (mm)
Lt = 55;    // width at the tip
Hh = 160;   // length
t  = 3.2;   // panel thickness
r  = 6;     // corner radius - keep >= 5 mm, no sharp corners
off = 6;    // stand-off from ARM-011 (air gap)

module outline2d() {
  offset(r = r) offset(delta = -r)
    polygon([[0, 0], [Lb, 0], [Lb - (Lb - Lt) / 2 + 8, Hh], [(Lb - Lt) / 2 + 8, Hh]]);
}

module flap() {
  difference() {
    union() {
      // panel with the top edges softened by a 1 mm chamfer-ish step
      translate([0, 0, off]) linear_extrude(t - 1) outline2d();
      translate([0, 0, off + t - 1]) linear_extrude(1) offset(delta = -1) outline2d();
      // two posts that sit on ARM-011
      for (p = [[Lb / 2, 22], [Lb / 2 + 4, Hh - 40]]) translate([p[0], p[1], 0]) cylinder(d = 10, h = off + 0.01);
    }
    // M3 heat-set inserts from underneath; screws come through ARM-011 from inside
    for (p = [[Lb / 2, 22], [Lb / 2 + 4, Hh - 40]]) translate([p[0], p[1], -0.01]) insert_hole(5);
    // shallow panel lines for the look (0.8 mm deep, top face only)
    translate([0, 0, off + t - 0.8]) linear_extrude(1) difference() {
      offset(delta = -7) outline2d();
      offset(delta = -8.2) outline2d();
    }
  }
}

if (part == "flap") flap();
else { color("Firebrick", 0.5) translate([-10, -10, -3]) cube([Lb + 30, Hh + 20, 3]); color("DimGray") flap(); }
