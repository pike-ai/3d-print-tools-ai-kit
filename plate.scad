  width = 30;
  depth = 20;
  thickness = 3;
  hole = 5;
  difference() {
    cube([width, depth, thickness]);
    translate([width/2, depth/2, -1])
      cylinder(h=thickness+2, d=hole, $fn=96);
  }
