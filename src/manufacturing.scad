module head() {
    difference() {
        translate([0,head_y(),0]) soft_extrude(thickness,edge_radius)
            rounded_rect_2d(width,head_depth,2*edge_radius);
        if (efficient) translate([0,head_y(),-0.1]) linear_extrude(height=thickness-wall+0.1)
            rounded_rect_2d(width-2*(wall+edge_radius),head_depth-2*(wall+edge_radius),edge_radius);
    }
}
module mechanism() {
    soft_extrude(thickness,edge_radius) children();
}
module print_orientation() {
    if (orientation=="face_up") children();
    else translate([0,thickness,length/2]) rotate([90,0,0]) children();
}
