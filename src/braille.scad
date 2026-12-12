function dot_coordinate(n) = [n<=3 ? -dot_spacing_x/2 : dot_spacing_x/2,
    (1-((n-1)%3))*dot_spacing_y];
function cell_x(index) = (index-(len(cells)-1)/2)*cell_pitch;
module braille_dot() {
    // Superelliptic cap with a buried foot; its apex is exactly relief().
    rotate_extrude() polygon(concat([[0,-0.05],[dot_diameter/2,-0.05]],
        [for (i=[0:12]) let(a=i*90/12)
            [dot_diameter/2*cos(a),relief()*pow(sin(a),dot_curvature)]],[[0,-0.05]]));
}
module braille_cells() {
    for (i=[0:len(cells)-1]) for (dot=cells[i])
        let(p=dot_coordinate(dot)) translate([cell_x(i)+p[0],p[1],0]) braille_dot();
}
module reading_surface() {
    translate([0,head_y(),thickness]) rotate([0,0,character_rotation]) braille_cells();
    // Low side rails leave both reading-direction ends open.
    for (side=[-1,1]) translate([0,head_y()+side*(rotated_depth()/2+guard_clearance),thickness])
        hull() for (end=[-1,1])
            translate([end*(rotated_width()+2*guard_clearance-wall)/2,0,0])
                scale([1,1,2*guard_height/wall]) sphere(d=wall);
}
