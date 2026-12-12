// Closed oval grip: in-plane ovalization requires a suitable flexible material.
module family_01() {
    mechanism() difference() {
        rounded_rect_2d(width,length,width/2-0.01);
        rounded_rect_2d(width-2*effective_grip(),length-2*effective_grip(),width/2-effective_grip()-0.01);
    }
}
