#include <Arduino.h>
#include <STM32LowPower.h>
#include "sensor_base.h"

// change if using >1 motion sensor
#define SENSOR_ID 0x35

// different sensor states
#define STATE_PING_NO_MOTION   0x00
#define STATE_PING_WITH_MOTION 0x01
#define STATE_MOTION           0x03

#define PIR_PIN PA0

#pragma pack(push, 1)
struct MotionSensor{
    LoRAHeader header;
    uint8_t state;
};
#pragma pack(pop)

__ALIGN_BEGIN MotionSensor message __ALIGN_END;

static SensorBase base;

static volatile bool pirTriggered = false;

static void pirISR() {
    pirTriggered = true;
}


void setup() {
    message.header.init(SENSOR_ID, sizeof(message));
    base.init();

    // AM312 drives the pin HIGH on motion, so an internal pull-down ensures stability.
    pinMode(PIR_PIN, INPUT_PULLDOWN);

    // Attach the external interrupt to wake the MCU on a RISING edge (motion started)
    LowPower.attachInterruptWakeup(PIR_PIN, pirISR, RISING);
}


void loop() {
    base.update_header(&(message.header));
    if (pirTriggered) {
        pirTriggered = false;
        message.state = STATE_MOTION;
    } else if (digitalRead(PIR_PIN)) {
        message.state = STATE_PING_WITH_MOTION;
    } else {
        message.state = STATE_PING_NO_MOTION;
    }

    base.transmit_and_sleep((uint8_t*)(&message), sizeof(message));
}
