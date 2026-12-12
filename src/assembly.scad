include <constraints.scad>
use <geometry.scad>
include <braille.scad>
include <manufacturing.scad>
include <families/family_01.scad>
include <families/family_02.scad>
include <families/family_03.scad>
include <families/family_04.scad>
include <families/family_05.scad>
include <families/family_06.scad>
module fidget_body() {
    head();
    if(family==1) family_01();
    if(family==2) family_02();
    if(family==3) family_03();
    if(family==4) family_04();
    if(family==5) family_05();
    if(family==6) family_06();
}
validate_parameters() print_orientation() union() {
    fidget_body();
    reading_surface();
}
