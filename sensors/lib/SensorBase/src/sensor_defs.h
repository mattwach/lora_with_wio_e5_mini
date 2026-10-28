#ifndef SENSOR_DEFS_H
#define SENSOR_DEFS_H

#include <inttypes.h>

// Some sensor ids.  Note that bits 4-7 are for the class and 0-3 are for the index
// e.g.  If you have 2 motion sensors, you can configure them as
// Motion, Motion | 0x01
enum class SensorType : uint8_t {
  Ping = 0x00,
  Motion = 0x10
};

// Overload the | operator to combine SensorType with a raw integer index
inline SensorType operator|(SensorType type, uint8_t index) {
    // Ensure the index doesn't bleed into bits 4-7 (the class bits)
    // 0x0F masks out bits 0-3
    return static_cast<SensorType>(static_cast<uint8_t>(type) | (index & 0x0F));
}

// If you sensor uses an 8-bit "state" variable, consider using the
// following codes to simplify the receiver code
enum class SensorState {
  Ping = 0x00,
  MotionStarted = 0x01,
  MotionHeld = 0x02
};

#endif
