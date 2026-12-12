// One tip, two copies required. No mounting interface. mm.
$fn=64;
union(){
 translate([0,0,6]) cube([10,27.000000101688784,6],center=true);
 for(y=[-8.500000050844392,8.500000050844392]) translate([0,y,-15]) cylinder(d=8,h=19);
}
