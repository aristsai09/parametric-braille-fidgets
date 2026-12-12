// Three tactile paddles connected through a compliant central hub.
module family_04() {
    g=effective_grip(); r=width*0.17;
    points=[[0,head_bottom()+g/2],[-width/2+r,-length/2+r],[width/2-r,-length/2+r]];
    hub=[0,(head_bottom()-length/2)/2];
    mechanism() {
        for(p=points) {
            path_2d([hub,p],g);
            translate(p) circle(r=r);
        }
        translate(hub) circle(d=2*g);
    }
}
