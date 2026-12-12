// A planar spiral tongue anchored to a surrounding L-shaped grip.
module family_06() {
    g=effective_grip(); rx=width/2-2*g; ry=(length-head_depth)/2-g;
    cy=-length/2+g/2+ry;
    mechanism() {
        path_2d([[-width/2+g/2,head_bottom()+g],[-width/2+g/2,-length/2+g/2],[0,-length/2+g/2]],g);
        path_2d([for(i=[0:100]) let(a=-90+i*4.5,scale=1-0.75*i/100)
            [rx*scale*cos(a),cy+ry*scale*sin(a)]],g);
    }
}
