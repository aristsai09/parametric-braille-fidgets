function effective_grip() = grip + reinforcement;
function relief() = relief_settings[relief_index] + finishing_compensation;
function head_y() = (length-head_depth)/2;
function head_bottom() = length/2-head_depth;
function braille_width() = (len(cells)-1)*cell_pitch+dot_spacing_x+dot_diameter;
function braille_depth() = 2*dot_spacing_y+dot_diameter;
function rotated_width() = abs(cos(character_rotation))*braille_width()+abs(sin(character_rotation))*braille_depth();
function rotated_depth() = abs(sin(character_rotation))*braille_width()+abs(cos(character_rotation))*braille_depth();
module validate_parameters() {
    assert(is_bool(efficient), "efficient must be boolean");
    assert(family >= 1 && family <= 6 && floor(family)==family, "Unknown family");
    assert(width>=30 && length>=50 && length<=100 && width<=70, "Envelope out of range");
    assert(head_depth>=12 && head_depth<=length/3, "Invalid head depth");
    assert(minimum_feature>0 && wall>=minimum_feature && grip>=minimum_feature, "Thin features");
    assert(reinforcement>=0 && effective_grip()<=width/6, "Grip exceeds mechanism clearance");
    assert(thickness>=2*wall && thickness<=12, "Invalid thickness");
    assert(edge_radius>0 && edge_radius<min(wall,effective_grip()/2,thickness/2), "Invalid rounding");
    assert(dot_spacing_x>dot_diameter && dot_spacing_y>dot_diameter && dot_diameter>0, "Overlapping dots");
    assert(cell_pitch>dot_spacing_x+dot_diameter, "Overlapping cells");
    assert(len(relief_settings)==3 && relief_index>=0 && relief_index<=2 && floor(relief_index)==relief_index, "Invalid relief setting");
    assert(min(relief_settings)>0 && finishing_compensation>=0 && relief()>0 && relief()<=dot_diameter, "Invalid relief");
    assert(dot_curvature>=0.2 && dot_curvature<=1, "Invalid dot curvature");
    assert(guard_clearance>=dot_diameter && guard_height>0 && guard_height<relief(), "Guard obstructs dots");
    assert(rotated_width()+2*guard_clearance<=width-2*edge_radius, "Text exceeds reading surface width");
    assert(rotated_depth()+2*guard_clearance+wall<=head_depth-2*edge_radius, "Text exceeds reading surface depth");
    assert(orientation=="face_up" || orientation=="on_edge", "Invalid orientation");
    assert(resolution>=12 && resolution<=128 && resolution%4==0, "Resolution must be a multiple of four");
    assert(len(cells)>0, "Empty cells");
    assert(is_list(cells) && len([for (cell=cells) for (dot=cell) dot])>0, "At least one raised dot is required");
    assert((length-head_depth)/6>1.5*effective_grip(), "Insufficient mechanism clearance");
    assert(family!=6 || 0.6*min(width/2-2*effective_grip(),(length-head_depth)/2-effective_grip())>effective_grip()+minimum_feature, "Spiral turns lack clearance");
    for (cell=cells) {
        assert(is_list(cell), "Cell must be a dot list");
        for (dot=cell) {
            assert(is_num(dot) && dot>=1 && dot<=6 && floor(dot)==dot, "Invalid dot number");
            assert(len(search(dot,cell,0))==1, "Duplicated dot number");
        }
    }
    children();
}
