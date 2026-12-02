// A7-3HP-R5D: millimetres in assembly coordinates.
// Regenerate using python3 scripts/a7_leaf_power.py.
// See leaf-power-r5.md for the three OpenSCAD export commands.
part = "lower"; // [upper,lower,key]
pin_d = 1.1; // [0.90:0.05:1.10] fit coupon or replacement key
assert(pin_d >= 0.9 && pin_d <= 1.1,"key diameter outside trial range");
$fn = 48;
module key_bore() { translate([7.45,76.5,29.675])
    rotate([0,90,0]) cylinder(h=1.3,d=1.4); }
module clamp_bore() {
    translate([4.5,84.5,31.5]) rotate([0,90,0]) cylinder(h=8,d=1.8);
}
module nut_pocket() {
    // M1.6 rear-entry pocket, 3.2 mm AF + 0.2 mm clearance.
    translate([9.75,84.5,31.5]) rotate([0,90,0])
        cylinder(h=2,d=3.4/cos(30),$fn=6);
}
module upper() {
  difference() {
    union() {
      // Retain the cap above Z19; the earlier adapter boss is obsolete.
      intersection() {
        import("exports/3hp/top_leaf_adapter_cap.stl");
        translate([-1,10,19.001]) cube([17,25,16]);
      }
      translate([4.950,18.000,0.000]) cube([1.300,5.000,3.000]);  // 上支持・M2座
      translate([8.650,18.000,0.000]) cube([1.300,5.000,3.000]);  // 上支持・M2座
      translate([6.250,18.000,0.000]) cube([2.400,1.300,3.000]);  // 上支持・M2座
      translate([6.250,21.700,0.000]) cube([2.400,1.300,3.000]);  // 上支持・M2座
      translate([4.250,17.400,0.000]) cube([0.700,6.200,17.000]);  // 上支持・縦壁
      translate([9.950,17.400,0.000]) cube([0.700,6.200,3.000]);  // 上支持・縦壁
      translate([9.950,17.400,4.900]) cube([0.700,6.200,12.100]);  // 上支持・縦壁
      translate([4.940,18.000,2.990]) cube([5.710,0.410,2.010]);  // 上支持・ナットガイド
      translate([4.940,22.600,2.990]) cube([5.710,0.410,2.010]);  // 上支持・ナットガイド
      translate([4.950,17.400,0.000]) cube([5.000,0.600,17.000]);  // 上支持・横壁
      translate([4.950,23.000,0.000]) cube([5.000,0.600,17.000]);  // 上支持・横壁
      translate([4.250,18.100,17.000]) cube([0.700,3.700,2.050]);  // 上支持・上キャップ受け
      translate([3.450,23.600,0.200]) cube([3.500,0.400,2.600]);  // 上支持・延長基板端受け
    }
  }
}
module lower() {
  difference() {
    union() {
      import("exports/3hp/bottom_leaf_cap.stl");
      translate([8.000,112.300,0.000]) cube([2.900,3.600,16.300]);  // 下支持・スイッチ外側
      translate([3.650,111.400,0.200]) cube([5.500,2.600,1.000]);  // 下支持・基板端受け
      translate([7.000,106.300,15.400]) cube([0.800,0.650,2.650]);  // 下支持・キャップ脚
      translate([7.000,106.300,15.400]) cube([2.500,7.500,0.900]);  // 下支持・キャップ梁
      translate([7.550,77.300,29.050]) cube([1.100,26.500,1.300]);  // ガイド背骨
      translate([7.550,103.800,29.750]) cube([1.100,1.200,0.600]);  // ガイド・下キャップ受け
      translate([7.550,75.200,28.450]) cube([1.100,2.500,2.550]);  // ガイド受け
      translate([7.550,81.400,28.900]) cube([4.000,6.200,5.200]);  // ガイド締結ボス
      translate([7.550,77.400,29.050]) cube([4.350,1.200,1.300]);  // IDCガード・台座
      translate([10.700,77.400,29.050]) cube([1.200,1.200,7.950]);  // IDCガード・柱
      translate([10.700,54.800,35.000]) cube([1.200,23.400,2.000]);  // IDCガード・梁
      translate([4.600,54.800,35.000]) cube([7.300,1.200,6.440]);  // IDC端ストッパー
      translate([4.600,74.000,35.000]) cube([7.300,1.200,6.440]);  // IDC端ストッパー
    }
    clamp_bore();
    nut_pocket();
    key_bore();
  }
}
module key() {
  difference() {
    union() {
      translate([5.350,75.700,28.950]) cube([1.100,7.100,1.500]);  // ガイド左爪
      translate([5.350,76.500,29.675]) rotate([0,90,0]) cylinder(h=3.300,d=pin_d);
      translate([5.350,81.400,28.900]) cube([2.200,6.200,5.200]);  // キー着脱板
    }
    clamp_bore();
  }
}
if (part == "upper") upper();
else if (part == "lower") lower();
else if (part == "key") key();
else assert(false,"unknown support part");
