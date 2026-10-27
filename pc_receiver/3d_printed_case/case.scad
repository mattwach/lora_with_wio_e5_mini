use <mattwach/util2.scad>

module wio_e5_mini() {
  import("vitamin/e5_mini.stl");
}

module case(show_base, show_cover, show_vitamins) {

  overlap = 0.1;

  wio_xsize = 50;
  wio_ysize = 23;

  case_fillet = 5;
  case_xpad = 2;
  case_ypad = 15;
  case_zpad = 6;
  case_base_thickness = 8;
  case_xsize = wio_xsize + case_xpad * 2;
  case_ysize = wio_ysize + case_ypad * 2;
  case_zsize = case_base_thickness + case_zpad;

  wall_thickness = 1.5;

  // generic rounded rectangle that is used by both the
  // base and cover several times.
  module rrect(xsize, ysize, zsize, fillet) {
    module corner() {
      cylinder(r=fillet, h=zsize);
    }
    hull() {
      t(x=-xsize/2+fillet, y=-ysize/2+fillet) corner();
      t(x=xsize/2-fillet, y=-ysize/2+fillet) corner();
      t(x=-xsize/2+fillet, y=ysize/2-fillet) corner();
      t(x=xsize/2-fillet, y=ysize/2-fillet) corner();
    }
  }

  // the usb cutout might cut into the cover, depending on its size
  module usb_cutout() {
    usb_cutout_width = 10.5;
    usb_cutout_height = 5.5;
    t(x=-case_xsize/2-overlap,
       y=-usb_cutout_width/2,
       z=case_zsize-usb_cutout_height)
       cube([
           wall_thickness+overlap*2,
           usb_cutout_width,
           usb_cutout_height+overlap]);
  }

  // the antenna cutout might cut into the cover, depending on its size
  module antenna_cutout() {
    antenna_cutout_width = 7.2;
    antenna_cutout_height = 7.2;
    antenna_cutout_depth = 6;
    antenna_cutout_yoffset = -5.75;
    t(x=case_xsize/2-antenna_cutout_depth-overlap,
       y=antenna_cutout_yoffset,
       z=case_zsize-antenna_cutout_height)
       cube([
           antenna_cutout_depth+overlap*2,
           antenna_cutout_width,
           antenna_cutout_height+overlap]);
  }

  // The base of the case, the wio-e5 screws onto the base with M2
  // screws.  The cover is a friction fit.
  module base() {

    module main_block() {
      rrect(case_xsize, case_ysize, case_zsize, case_fillet);
    }

    module main_block_cutout() {
      t(z=case_base_thickness)
        rrect(case_xsize-wall_thickness*2,
              case_ysize-wall_thickness*2,
              case_zsize-case_base_thickness+overlap,
              case_fillet-wall_thickness);
    }

    module wio_mount_holes() {
      mount_hole_xspan = 35;
      mount_hole_yspan = 18;

      module mount_hole() {
        mount_hole_xoffset = 5;
        mount_hole_diameter = 1.85;
        mount_hole_depth = case_base_thickness - 2;
        t(x=mount_hole_xoffset, z=case_base_thickness-mount_hole_depth)
          cylinder(d=mount_hole_diameter, h=mount_hole_depth+overlap);
      }
      t(x=mount_hole_xspan/2, y=-mount_hole_yspan/2) mount_hole();
      t(x=mount_hole_xspan/2, y=mount_hole_yspan/2) mount_hole();
      t(x=-mount_hole_xspan/2, y=-mount_hole_yspan/2) mount_hole();
      t(x=-mount_hole_xspan/2, y=mount_hole_yspan/2) mount_hole();
    }

    // cutout under the main board
    module underboard_cutout() {
      cutout_xsize = 40;
      cutout_ysize = 11;
      cutout_depth = case_base_thickness - 2;
      t(x=-cutout_xsize/2,
        y=-cutout_ysize/2,
        z=case_base_thickness-cutout_depth)
        cube([cutout_xsize, cutout_ysize, cutout_depth+overlap]);
    }

    // cutout to the sides of the board.  Weight can be added here if
    // the case is tipping over due to the antenna weight.
    module sideboard_cutout() {
      cutout_xsize = 49;
      cutout_ysize = 11;
      side_pad = 3;
      cutout_depth = case_base_thickness - 2;
      t(x=-cutout_xsize/2,
        y=case_ysize/2 - cutout_ysize - side_pad,
        z=case_base_thickness-cutout_depth)
        cube([cutout_xsize, cutout_ysize, cutout_depth+overlap]);
    }

    // build up the main case as a block with various parts
    // subtracted from it.
    color("#dba") difference() {
      main_block();
      main_block_cutout();
      underboard_cutout();
      sideboard_cutout();
      usb_cutout();
      antenna_cutout();
      r(z=180) sideboard_cutout();
      wio_mount_holes();
    }
  }

  // The cover, which is a friction fit into the base().
  module cover() {
    lid_thickness = 2;
    inset_thickness = 0.8;

    // The lid extends beyond the top of the base and is the same
    // shape and xy size.
    module lid() {
      rrect(case_xsize, case_ysize, lid_thickness, case_fillet);
    }

    // the inset fits inside the base to create a good alignment
    module inset() {
      t(z=-inset_thickness)
        rrect(case_xsize-wall_thickness*2,
              case_ysize-wall_thickness*2,
              inset_thickness+overlap,
              case_fillet-wall_thickness);
    }

    // the corner pegs create a simple friction fit with the
    // inside corners of the base.
    module corner_pegs() {
      corner_peg_fillet = case_fillet-wall_thickness;
      module corner_peg() {
        corner_peg_height = case_zsize - case_base_thickness - 1;
        t(z=-corner_peg_height)
            cylinder(r=corner_peg_fillet, h=corner_peg_height);
      }
      t(x=case_xsize/2-wall_thickness-corner_peg_fillet,
        y=case_ysize/2-wall_thickness-corner_peg_fillet) corner_peg();
      t(x=-case_xsize/2+wall_thickness+corner_peg_fillet,
        y=case_ysize/2-wall_thickness-corner_peg_fillet) corner_peg();
      t(x=case_xsize/2-wall_thickness-corner_peg_fillet,
        y=-case_ysize/2+wall_thickness+corner_peg_fillet) corner_peg();
      t(x=-case_xsize/2+wall_thickness+corner_peg_fillet,
        y=-case_ysize/2+wall_thickness+corner_peg_fillet) corner_peg();
    }

    // The lights cutout thin the material above the on-board LED's
    // to just 0.4mm.  This will cause this area to light up as
    // a visibl circle on the top of the case whenever the
    // wio e5 LEDs light up.
    module lights_cutout() {
      light_cutout_thickness = 0.4;
      light_cutout_diameter = 8;
      light_cutout_xoffset = -22; 
      light_cutout_yoffset = 8; 
      lights_cutout_zsize =
          lid_thickness + inset_thickness - light_cutout_thickness; 
      t(x=light_cutout_xoffset,
         y=light_cutout_yoffset,
         z=-inset_thickness-overlap)
         cylinder(d=light_cutout_diameter, h=lights_cutout_zsize + overlap);
    }

    color("#dab", 0.8) difference() {
      union() {
        lid();
        inset();
        corner_pegs();
      }
      usb_cutout();
      antenna_cutout();
      lights_cutout();
    }
  }

  if (show_base) {
    base();
  }

  if (show_vitamins) {
    t(z=case_base_thickness) wio_e5_mini();
  }

  if (show_cover) {
    t(z=case_zsize) cover();
  }
}

$fa=2.0;
$fs=0.5;
case(show_base=true, show_cover=true, show_vitamins=true);

