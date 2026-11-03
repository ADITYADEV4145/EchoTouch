// Concept only: not an assembly fit check, chest enclosure, or printable design.
// Set full_board_height_mm from actual heatsink/fan measurement to preview.
full_board_height_mm = undef;
bench_only = true;
assert(bench_only, "Body mounting is blocked by manufacturer separation instructions");
assert(!is_undef(full_board_height_mm), "Supply measured FULL assembly height first");
assert(full_board_height_mm >= 25.8, "Height cannot exclude board/connectors/fan");

board_x = 160;
board_y = 100;
camera_x = 97;        // provisional STL/associated-STEP envelope, not caliper checked
camera_y = 29.5;
camera_z = 23.101;
margin = 5;          // design allowances, not validated clearances
separator = 10;
service_bay = 30;
wall = 2.4;
z_void = 3;
inside_x = board_x + 2*margin + service_bay;
inside_y = board_y + camera_y + separator + 2*margin;
inside_z = max(full_board_height_mm, camera_z) + 2*z_void;

// Open tray envelope. No fastener holes, lens openings, fan design or lid is released.
color([0.6,0.6,0.6,0.25]) difference() {
    cube([inside_x+2*wall,inside_y+2*wall,inside_z+wall]);
    translate([wall,wall,wall]) cube([inside_x,inside_y,inside_z+1]);
}
color([0.1,0.5,0.7,0.6])
    translate([wall+margin,wall+margin,wall+z_void])
        cube([board_x,board_y,full_board_height_mm]);
color([0.15,0.15,0.15,0.6])
    translate([wall+margin+(board_x-camera_x)/2,
               wall+margin+board_y+separator,wall+z_void])
        cube([camera_x,camera_y,camera_z]);
echo("CONCEPT ONLY - NO ASSEMBLY FIT CHECK", inside_x+2*wall, inside_y+2*wall);
