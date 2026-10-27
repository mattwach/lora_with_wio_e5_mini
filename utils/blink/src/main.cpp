#include <Arduino.h>

// PB5 maps directly to standard pin naming patterns or PB5 macro
#define LED_PIN PB5 

void setup() {
    pinMode(LED_PIN, OUTPUT);
}

void loop() {
    digitalWrite(LED_PIN, HIGH);
    delay(200);
    digitalWrite(LED_PIN, LOW);
    delay(200);
}
