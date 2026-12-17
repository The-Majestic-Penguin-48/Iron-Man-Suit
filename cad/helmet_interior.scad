// Helmet interior parts:
//   HUD-004  hud_brow_bar + hud_stalk + hud_pad (TPU) + cable_clip
//            The XREAL glasses stay on the wearer's face. The bracket only LIMITS how far they can
//            slide forward/up inside the helmet; it never clamps them to the shell. If the helmet is
//            lifted off, the glasses stay on the face or fall free; they are never dragged by the head.
//   HLM-003  eye_led_channel: holds a 5-LED strip segment on the faceplate eye edge, facing OUTWARD,
//            with an opaque baffle on the wearer side so no LED light reaches the eyes (print in black).
//
// The glasses' bridge geometry is not published: hud_gap and the pad size are starting values.
// Fit with the wearer in S33 (HUD alignment) and edit.
include <lib/common.scad>

part = "assembly";   // hud_brow_bar | hud_stalk | hud_pad | cable_clip | eye_led_channel | assembly

// --- HUD limiter ---------------------------------------------------------------------------------
bar_l = 90; bar_w = 16; bar_t = 4;     // bonded to the brow inside ARM-001 (epoxy + 2 inserts)
slot_l = 16;                            // fore-aft adjustment
stalk_l = 38;                           // brow to the top of the glasses bridge - fit in S33
pad = [24, 12, 5];                      // TPU 95A pad
hud_gap = 2;                            // free play between pad and glasses at rest

module hud_brow_bar() {
  difference() {
    rounded_box([bar_l, bar_w, bar_t], 3);
    // two slots for M3 screws into the stalk's inserts
    for (x = [bar_l / 2 - 8, bar_l / 2 + 8]) hull() for (y = [(bar_w - slot_l) / 2 + 1, (bar_w + slot_l) / 2 - 1])
      translate([x, y, -1]) cylinder(d = m3_clear, h = bar_t + 2);
    // keying grooves on the bonding face for epoxy
    for (x = [6 : 8 : bar_l - 6]) translate([x, -1, bar_t - 0.8]) cube([1.2, bar_w + 2, 1]);
  }
}

module hud_stalk() {
  difference() {
    union() {
      translate([-14, -6, 0]) cube([28, 12, 8]);                 // head with two inserts
      translate([-5, -4, 0]) cube([10, 8, stalk_l]);             // stalk
      translate([-pad[0] / 2 - 2, -pad[1] / 2 - 2, stalk_l - 3]) cube([pad[0] + 4, pad[1] + 4, 3]);  // pad seat
    }
    for (x = [-8, 8]) translate([x, 0, -0.01]) insert_hole();
    translate([-pad[0] / 2 - 0.2, -pad[1] / 2 - 0.2, stalk_l - 1.5]) cube([pad[0] + 0.4, pad[1] + 0.4, 2]);
  }
}

module hud_pad() {   // TPU, glued into the stalk seat; the soft face rests just above the glasses bridge
  hull() {
    cube([pad[0], pad[1], 1]);
    translate([2, 2, pad[2] - 1]) cube([pad[0] - 4, pad[1] - 4, 1]);
  }
}

// clip that holds the glasses' USB-C cable along the shell to the umbilical clamp (HLM-004)
cable_d = 4.2;   // measure your cable
module cable_clip() {
  difference() {
    union() {
      cube([20, 10, 2]);
      translate([10, 10, 2 + cable_d / 2]) rotate([90, 0, 0]) cylinder(d = cable_d + 3.2, h = 10);
    }
    translate([10, 11, 2 + cable_d / 2]) rotate([90, 0, 0]) cylinder(d = cable_d * 0.95, h = 12);
    translate([10 - cable_d * 0.35, -1, 2 + cable_d / 2]) cube([cable_d * 0.7, 12, cable_d]);   // snap-in mouth
  }
}

// --- eye LED channel (HLM-003) -------------------------------------------------------------------
led_n = 5; led_pitch = 1000 / 60;      // 60 LED/m strip (LGT-002)
strip_w = 10.2;                         // typical 60/m strip width - verify yours
strip_t = 3.0;                          // strip + LED height
ch_l = led_n * led_pitch + 6;
baffle_h = 8;                           // opaque wall on the wearer side, taller than the LEDs

module eye_led_channel() {
  difference() {
    union() {
      cube([ch_l, strip_w + 2 * 1.6, 1.6 + strip_t]);
      cube([ch_l, 1.6, 1.6 + baffle_h]);                       // baffle (wearer side, y = 0)
    }
    translate([3 - 0.5, 1.6, 1.6]) cube([ch_l - 5, strip_w + 0.2, strip_t + 1]);
    translate([-1, 1.6 + 2, 1.6 + strip_t - 0.6]) cube([ch_l + 2, strip_w - 4, 2]);   // keeps the strip from lifting
    translate([-1, 1.6 + strip_w / 2 - 2, 1.6]) cube([4, 4, strip_t]);               // wire exit
  }
}

if (part == "hud_brow_bar") hud_brow_bar();
else if (part == "hud_stalk") hud_stalk();
else if (part == "hud_pad") hud_pad();
else if (part == "cable_clip") cable_clip();
else if (part == "eye_led_channel") eye_led_channel();
else {
  color("SteelBlue") hud_brow_bar();
  color("orange") translate([bar_l / 2, bar_w / 2, bar_t + 0.2]) hud_stalk();
  color("black") translate([bar_l / 2 - pad[0] / 2, bar_w / 2 - pad[1] / 2, bar_t + 0.2 + stalk_l - 1.5]) hud_pad();
  color("gray") translate([110, 0, 0]) cable_clip();
  color("DimGray") translate([0, 40, 0]) eye_led_channel();
}
