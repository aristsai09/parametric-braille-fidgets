// Open horseshoe with two independently movable finger hooks.
module family_03() {
    g=effective_grip(); x=width/2-g/2;
    mechanism() for (s=[-1,1]) path_2d([
        [s*x,head_bottom()+g],[s*x,-length/2+2*g],
        [s*(x-g),-length/2+g/2],[s*width/8,-length/2+g/2]],g);
}
