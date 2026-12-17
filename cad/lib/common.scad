// Shared dimensions for the suit's functional printed parts (rev 0.1.0).
// "Verify" values come from listings/typical datasheets: measure your parts and edit here.
$fn = 64;

clr = 0.25;                 // printing clearance per side for sliding fits (tune after S02 test prints)

// fasteners
m3_clear = 3.4;
m3_insert_d = 4.0;          // hole for M3 x 5.7 brass heat-set insert (HDW-002) - check insert maker's table
m3_insert_h = 6.0;
m3_nut_af = 5.5;            // M3 nut across flats
m3_nut_h = 2.4;
m3_head_d = 5.8;

// 623ZZ bearing (ACT-005): 3 x 10 x 4 mm (standard size)
brg_id = 3; brg_od = 10; brg_w = 4;
brg_press = 10.05;          // pocket diameter for a light press fit in PETG (tune)

// Feetech STS3215 body (ACT-001/003) - verify with calipers (typical listing 45.2 x 24.7 x 35 mm)
sts_l = 45.2; sts_w = 24.7; sts_h = 35;
sts_shaft_off = 10.5;       // shaft axis distance from the servo's short end - verify
horn_d = 20.5;              // supplied round horn diameter - verify
horn_h = 3.0;
horn_pcd = 14;              // horn screw pitch circle - verify
horn_screw = 2.2;           // horn screw clearance - verify (M2)

// 40 mm fan (CLG-002/003 NF-A4x10): 40 x 40 x 10, mounting holes on 32 mm square
fan_s = 40; fan_t = 10; fan_pitch = 32; fan_screw = 3.4;

// NeoPixel rings - verify against the Adafruit product page drawings
ring24_od = 65.6; ring24_id = 52.3;   // LGT-001
ring16_od = 44.5; ring16_id = 31.8;   // LGT-003
ring12_od = 37.0; ring12_id = 23.0;   // LGT-006
ring_t = 3.6;                         // board + LED height

// Neodymium disc magnets for detents/break-away (N42-N52, sizes are common catalogue sizes)
mag_d = 10; mag_h = 3;
mag_pocket = 10.2;

module rounded_box(size, r) {
  hull() for (x = [r, size[0] - r], y = [r, size[1] - r]) translate([x, y, 0]) cylinder(r = r, h = size[2]);
}
module insert_hole(h = m3_insert_h) { cylinder(d = m3_insert_d, h = h); }
module nut_trap(h = m3_nut_h + 0.3) { cylinder(d = m3_nut_af / cos(30) + 0.3, h = h, $fn = 6); }
