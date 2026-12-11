// Compact equivalent of the archived reviewed copper geometry. Dimensions in mm.
// Generated from the actual 0.5 mm row spans; full-width ideal slots, no seals or joints.
L=60; W=60; H=4; skin=0.5;
patterns=[[],[[0,110],[112,120]],[[0,8],[106,110],[112,120]],[[0,8],[10,110],[112,120]],[[0,8],[10,14],[112,120]],[[0,8],[10,120]],[[0,8],[112,120]]];
rows=[0,1,1,2,3,3,3,4,5,5,5,6,1,1,1,2,3,3,3,4,5,5,5,6,1,1,1,2,3,3,3,4,5,5,5,6,1,1,1,2,3,3,3,4,5,5,5,6,1,1,1,2,3,3,3,4,5,5,5,6,1,1,1,2,3,3,3,4,5,5,5,6,1,1,1,2,3,3,3,4,5,5,5,6,1,1,1,2,3,3,3,4,5,5,5,6,1,1,1,2,3,3,3,4,5,5,5,6,1,1,1,2,3,3,3,4,5,5,5,0];
difference() {
  cube([L,W,H]);
  union() for(j=[0:119]) for(r=patterns[rows[j]]) {
    start=r[0]==0 ? -0.01 : r[0]*0.5;
    end=r[1]==120 ? L+0.01 : r[1]*0.5;
    translate([start,j*0.5,skin]) cube([end-start,0.5,H-2*skin]);
  }
}
