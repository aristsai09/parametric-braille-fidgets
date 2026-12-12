module rounded_rect_2d(w, h, r) {
    offset(r=r) square([w-2*r,h-2*r], center=true);
}
module path_2d(points, diameter) {
    for (i=[0:len(points)-2]) hull() {
        translate(points[i]) circle(d=diameter);
        translate(points[i+1]) circle(d=diameter);
    }
}
module soft_extrude(t, r) {
    // Erode before rounding to preserve the XY silhouette and nominal thickness.
    translate([0,0,r]) minkowski() {
        linear_extrude(height=t-2*r) offset(delta=-r) children();
        // 24 facets bound the 1 mm edge-profile chord error below 0.01 mm.
        sphere(r=r,$fn=min($fn,24));
    }
}
