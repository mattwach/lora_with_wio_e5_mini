// This design is used to adapt a tripod mount adapter (such as those found on
// security camera mounts, to a watertight project box.  The idea is that you
// press a 1/4" 20 nut into the 3d-printed adapter, then glue the printed part
// to the side of the project box using something like epoxy.  Doing this
// allow you to mount the box without having to drill any holes in the box,
// helping to keep it water-tight.
//
// For outdoor, I recommend printing with PETG due to it's better temperature
// stability vs PLA.

use <util2.scad>

// glue like edges for adhesion, a honeycomb pattern will provide these
module honeycomb(size, side_width, gap) {
  xsize = size[0];
  ysize = size[1];
  zsize = size[2];
  span = side_width + gap;

  xsteps = floor(xsize / span);
  ysteps = floor(ysize / span);

  module hexagon() {
    r = side_width * 0.5 / cos(30);
    linear_extrude(zsize)
      polygon([ for (a = [0:60:360]) [cos(a) * r, sin(a) * r]]);
  }

  translate([
    -cos(30) * span * xsteps / 2,
    span * (-sin(30) * xsteps - ysteps) / 2,
    0
  ])
    for (x = [0:xsteps]) {
      translate([cos(30) * span * x, sin(30) * span * x, 0])
        for (y = [0:ysteps]) {
          translate([0, y * span, 0]) hexagon();
        }
    }
}

module rrect(size, fillet) {
  module corner() {
    cylinder(r=fillet, h=size[2]);
  }
  hull() {
    t(x=size[0]/2-fillet, y=size[1]/2-fillet) corner();
    t(x=size[0]/2-fillet, y=-size[1]/2+fillet) corner();
    t(x=-size[0]/2+fillet, y=size[1]/2-fillet) corner();
    t(x=-size[0]/2+fillet, y=-size[1]/2+fillet) corner();
  }
}

module tripod_mount_adapter() {
  overlap = 0.1;

  // all measurements are in mm

  // match to the size of your project box (smaller than the box but
  // big enough to make the glue effective).
  adapter_xsize = 50;
  adapter_ysize = 30;

  // the diameter of your 1/4" 20 nut across the flats
  // Nut dimensions (in millimeters)
  nut_width_across_the_flats = 10.9;
  // this can be a bit bigger than the real nut since it's for the hole
  nut_thickness = 5.6;

  // how much plastic to put between the nut and the mount
  nut_pad = 2;

  adapter_zsize = nut_thickness + nut_pad;
  flat_to_corner_radius = (nut_width_across_the_flats / 2) / cos(30);
  corner_fillet = 5;

  module nut_cutout() {
    t(z=nut_pad) cylinder(h = nut_thickness + overlap, r = flat_to_corner_radius, $fn = 6);
  }

  module hole_cutout() {
    mount_hole_diameter = 7.5;
    t(z=-overlap) cylinder(d=mount_hole_diameter, h=adapter_zsize+overlap*2);
  }

  module plate() {
    rrect([adapter_xsize, adapter_ysize, adapter_zsize], corner_fillet);
  }

  module mounting_surface() {
    mounting_surface_depth = 0.6;
    mounting_surface_pad = 2;
    t(z=adapter_zsize-mounting_surface_depth)
      difference() {
        intersection() {
          honeycomb([
            adapter_xsize * 2,
            adapter_ysize * 2,
            mounting_surface_depth + overlap], 3, 2);
          t(z=-overlap) rrect([
            adapter_xsize-mounting_surface_pad*2,
            adapter_ysize-mounting_surface_pad*2,
            mounting_surface_depth+overlap*4], corner_fillet-mounting_surface_pad);
        }
        t(-overlap) cylinder(r=flat_to_corner_radius + mounting_surface_pad, h=mounting_surface_depth+overlap*4);
      }
  }

  difference() {
    plate();
    nut_cutout();
    hole_cutout();
    mounting_surface();
  }

}

$fa=2.0;
$fs=0.5;
tripod_mount_adapter();

