// Helmet umbilical strain-relief clamp (HLM-004), bonded inside the rear of the helmet. Cables are
// clamped so that a pull on the umbilical loads the clamp, not the connectors in the helmet.
// Channels: HUD glasses USB-C, camera USB, mic-array USB, 8-pin pogo cable (CAN, L5, LED5, S6, GND), spare.
// Cable diameters vary by brand: measure and edit.
include <lib/common.scad>

part = "base";                         // base | lid | assembly
cables = [4.2, 4.2, 4.2, 5.0, 4.0];    // mm, measure your cables
gapw = 2.5;
len_ = 30;

function width(i) = i == 0 ? 0 : width(i - 1) + cables[i - 1] + gapw;
total_w = width(len(cables)) + 2 * 6;

module channels(z0) {
  for (i = [0:len(cables) - 1]) translate([6 + width(i) + cables[i] / 2, -1, z0]) rotate([-90, 0, 0])
    cylinder(d = cables[i] * 0.92, h = len_ + 2);     // 8 % squeeze on the jacket
}

module base() {
  difference() {
    union() { cube([total_w, len_, 5]); translate([-6, 0, 0]) cube([total_w + 12, len_, 2]); }
    channels(5);
    for (x = [3, total_w - 3]) translate([x, len_ / 2, 5 - m3_insert_h + 1]) insert_hole();
  }
}

module lid() {
  difference() {
    cube([total_w, len_, 4]);
    channels(0);
    for (x = [3, total_w - 3]) translate([x, len_ / 2, -1]) cylinder(d = m3_clear, h = 6);
  }
}

if (part == "base") base();
else if (part == "lid") lid();
else { base(); color("orange") translate([0, 0, 5.2]) lid(); }
