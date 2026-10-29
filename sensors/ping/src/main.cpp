#include <Arduino.h>
#include <STM32LowPower.h>
#include "sensor_base.h"

#ifndef SENSOR_INDEX
#define SENSOR_INDEX 0
#endif

#pragma pack(push, 1)
struct PingSensor{
    LoRAHeader header;
};
#pragma pack(pop)

__ALIGN_BEGIN PingSensor message __ALIGN_END;

static SensorBase base;

void setup() {
    message.header.init(SensorType::Motion | SENSOR_INDEX, sizeof(message));
    base.init();
}


void loop() {
    base.update_header(&(message.header));
    base.transmit_and_sleep((uint8_t*)(&message), sizeof(message));
}
