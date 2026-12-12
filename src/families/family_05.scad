// Four transverse ribs; the reading head closes the upper end without a thin slit.
module family_05() {
    g=effective_grip(); x=width/2-g/2;
    mechanism() {
        for(s=[-1,1]) path_2d([[s*x,head_bottom()+g],[s*x,-length/2+g/2]],g);
        for(i=[0:3]) let(y=-length/2+g/2+i*(length-head_depth-g)/4)
            path_2d([[-x,y],[0,y+g/2],[x,y]],g);
    }
}
