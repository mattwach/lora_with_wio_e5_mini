#ifndef SENSOR_BASE_H
#define SENSOR_BASE_H
// Defines a base framework that allows sensors to focus on the specific code they need

#include <Arduino.h>
#include <RadioLib.h>
#include <stdint.h>
#include "maybe_aes.h"
#include "sensor_defs.h"

// This can be overriden with -D lines in your compiler flags
#ifndef INITIAL_DELAY_MS
#define INITIAL_DELAY_MS 10000
#endif

// How many rounds to avoid sleeping to allow
// for easier programming
#ifndef PROGRAM_DELAY_COUNT
#define PROGRAM_DELAY_COUNT 3
#endif

// How many rounds to send pacekts more rapidly.  This an be helpful
// when trying to get the end-to-end system working
#ifndef INITIAL_DELAY_COUNT
#define INITIAL_DELAY_COUNT 60
#endif

// How long to deep sleep after sending a packet
#ifndef DEEP_SLEEP_MS
#define DEEP_SLEEP_MS 180000
#endif

// The maximm length of your cybertext.  This is a stack allocation
// but does not determine how large the over-the-air packets are (they will
// be padded to a multple of 16 bytes, per the AES standard) 
#ifndef MAX_CIPHERTEXT_LEN
#define MAX_CIPHERTEXT_LEN 256
#endif

#ifndef LORA_OUTPUT_POWER_MA
#define LORA_OUTPUT_POWER_MA 2
#endif

// LoRAHeader is the common header for sensor packets. A particular sensor
// will append the data it needs, something like this:
//
// #pragma pack(push, 1)
// struct MotionSensor{
//     LoRAHeader header;
//     uint8_t state;
// };
// #pragma pack(pop)

#pragma pack(push, 1)
struct LoRAHeader{
    char eyecatcher[2];    // 0-1
    uint8_t seq_number[3]; // 2-4
    SensorType sensor_id;  // 5
    uint8_t battery_mv[2]; // 6-7

    void init(SensorType sensor_id, uint16_t struct_size);
    void populate(uint16_t battery_mv, uint32_t seq_number);
};
#pragma pack(pop)

struct SensorBase {
    STM32WLx radio;
    uint32_t seq_number;
#ifdef HAS_GENERATED_AES
    CRYP_HandleTypeDef hcryp;
#endif

    SensorBase();

    // Used to initialize the object
    void init();

    // updates the LoRAHeader which should be the first structure
    // defined in your message
    void update_header(LoRAHeader*);

    // sends a message (aes encrypted if HAS_GENERATED_AES is true), and
    // sleeps.
    // IMPORTANT: when HAS_GENERATED_AES, message must be 32-bit aligned for the
    //  hardware-based encryption to function properly.  This can be done
    // like this: __ALIGN_BEGIN Message message __ALIGN_END;
    void transmit_and_sleep(const uint8_t* message, size_t len);
};

// blink a flashing light in the case of a failure
void fail(void);

#endif

