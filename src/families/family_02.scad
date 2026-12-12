// Paired zigzag springs joined by a bottom grip bar.
module family_02() {
    g=effective_grip(); x=width/2-g/2;
    mechanism() {
        for (side=[-1,1]) path_2d([for(i=[0:6])
            [side*(x-(i%2)*width/8),head_bottom()+g/2-i*(length-head_depth)/6]],g);
        path_2d([[-x,-length/2+g/2],[x,-length/2+g/2]],g);
    }
}
