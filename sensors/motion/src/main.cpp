#include <Arduino.h>
#include <STM32LowPower.h>
#include "sensor_base.h"

#ifndef SENSOR_INDEX
#define SENSOR_INDEX 0
#endif

#define PIR_PIN PA0

#pragma pack(push, 1)
struct MotionSensor{
    LoRAHeader header;
    SensorState state;
};
#pragma pack(pop)

__ALIGN_BEGIN MotionSensor message __ALIGN_END;

static SensorBase base;

static volatile bool pirTriggered = false;

static void pirISR() {
    pirTriggered = true;
}


void setup() {
    message.header.init(SensorType::Motion | SENSOR_INDEX, sizeof(message));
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
        message.state = SensorState::MotionStarted;
    } else if (digitalRead(PIR_PIN)) {
        message.state = SensorState::MotionHeld;
    } else {
        message.state = SensorState::Ping;
    }

    base.transmit_and_sleep((uint8_t*)(&message), sizeof(message));
}
