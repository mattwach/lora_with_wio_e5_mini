// A cap for the PIR sensor.
//
// Once the unit is built, you may reah a point where you want to do some
// mounting or testing without the pir triggering constantly.  You can
// temporarily tape this cap into place to supress it from triggering.

use <util2.scad>

module pir_sensor_cap() {
  overlap = 0.1;
  // measurements are in mm

  dome_diameter = 13.3;
  dome_pad = 2;
  dome_thickness = 2;

  module outer_shell() {
    shell_diameter = dome_diameter + dome_pad * 2 + dome_thickness * 2;
    module outer_dome() {
      difference() {
        sphere(d=shell_diameter);
        t(x=-shell_diameter / 2 - overlap,
          y=-shell_diameter / 2 - overlap,
          z=-shell_diameter / 2) cube([
          shell_diameter + overlap * 2,
          shell_diameter + overlap * 2,
          shell_diameter / 2]);
      }
    }

    module pads() {
      // two pads on each side of the dome for taping it on
      pad_length = 10;
      pad_width = 6;
      pad_thickness = 1.5;
      pad_span = shell_diameter + pad_length * 2;

      t(x=-pad_width/2, y=-pad_span/2) cube([pad_width, pad_span, pad_thickness]);
    }
    
    union() {
      outer_dome();
      pads();
    }
  }

  module dome_cutout() {
    dome_cutout_diameter = dome_diameter + dome_pad * 2;
    sphere(d=dome_cutout_diameter);
  }

  difference() {
    outer_shell();
    dome_cutout();
  }
}

$fa=2.0;
$fs=0.5;
pir_sensor_cap();

