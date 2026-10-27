#include <Arduino.h>
#include <STM32LowPower.h>

void setup() {
  // Initialize LowPower
  LowPower.begin();
}

void loop() {
  // Wait active time
  delay(1000);

  // 1. Completely terminate the Serial instance if used
  Serial.end();

  // 2. Force the common UART pins on the Wio-E5 Mini to high-impedance analog
  // On Wio-E5 Mini, PA2 and PA3 are typically mapped to the USB-UART bridge
  pinMode(PA2, INPUT_ANALOG);
  pinMode(PA3, INPUT_ANALOG);

  // 3. Set all other unconfigured pins to Analog to stop shoot-through
  pinMode(PA0, INPUT_ANALOG);
  //pinMode(PA1, INPUT_ANALOG);
  pinMode(PA4, INPUT_ANALOG);
  pinMode(PB3, INPUT_ANALOG);
  pinMode(PB4, INPUT_ANALOG);
  pinMode(PB5, INPUT_ANALOG);

  // 4. Enter Deep Sleep
  LowPower.deepSleep(1000);

  // 5. Reinitialize Serial upon wakeup if needed
  // Serial.begin(115200);
}

