#include <Arduino.h>
#include <STM32LowPower.h>
#include <RadioLib.h>
#include "maybe_aes.h"

// change if using >1 motion sensor
#define SENSOR_ID 0x35

// different sensor states
#define STATE_PING_NO_MOTION   0x00
#define STATE_PING_WITH_MOTION 0x01
#define STATE_MOTION           0x03

// PB5 maps directly to standard pin naming patterns or PB5 macro
#define LED_PIN PB5 
#define PIR_PIN PA0

// The Wio-E5 uses an internal STM32WL sub-GHz radio interface
STM32WLx radio = new STM32WLx_Module();

// Define the RF switch pins for the Seeed Wio-E5 module
static const uint32_t rfswitch_pins[] = {PA4, PA5, RADIOLIB_NC, RADIOLIB_NC, RADIOLIB_NC};

// Define the logic table for routing transmission and reception paths
static const Module::RfSwitchMode_t rfswitch_table[] = {
    {STM32WLx::MODE_IDLE,  {LOW,  LOW}},
    {STM32WLx::MODE_RX,    {HIGH, LOW}},
    {STM32WLx::MODE_TX_HP, {LOW,  HIGH}}, // Wio-E5 high power transmit path
    END_OF_MODE_TABLE,
};

// Create a 16 byte structure to hold data
#pragma pack(push, 1)
struct Message{
    char eyecatcher[2];    // 0-1
    uint8_t seq_number[3]; // 2-4
    uint8_t sensor_id;     // 5
    uint8_t battery_mv[2]; // 6-7
    uint8_t state;         // 8
    char pad[7];       // 9-15
};
#pragma pack(pop)

__ALIGN_BEGIN Message message __ALIGN_END;

static uint32_t seq_number = 0;
static volatile bool pirTriggered = false;

#ifdef HAS_GENERATED_AES
CRYP_HandleTypeDef hcryp;
#endif


static void fail() {
    while (true)
    {
        digitalWrite(LED_PIN, HIGH);
        delay(100);
        digitalWrite(LED_PIN, LOW);
        delay(100);
    }
}


static void init_message() {
    memset(&message, 0, sizeof(message));
    message.eyecatcher[0] = 'W';
    message.eyecatcher[1] = 'A';
    message.sensor_id = SENSOR_ID;
}


static void init_hardware_aes(void) {
#ifdef HAS_GENERATED_AES
    // 1. Enable the AES peripheral clock
    __HAL_RCC_AES_CLK_ENABLE();

    // 2. Configure the hardware engine
    hcryp.Instance = AES;
    hcryp.Init.DataType = CRYP_DATATYPE_8B;       // CHANGED: Tell STM32 to accept byte-swapped array formatting
    hcryp.Init.KeySize = CRYP_KEYSIZE_128B;        
    hcryp.Init.pKey = (uint32_t *)pKeyAES;         // Safe to cast because of __ALIGN_BEGIN
    hcryp.Init.Algorithm = CRYP_AES_ECB;           
    hcryp.Init.DataWidthUnit = CRYP_DATAWIDTHUNIT_BYTE;
    hcryp.Init.KeyIVConfigSkip = CRYP_KEYIVCONFIG_ALWAYS;

    if (HAL_CRYP_Init(&hcryp) != HAL_OK) {
        fail();
    }
#endif
}


static void init_low_power() {
    // Here were are trying to avoid floating digital pins
    // from drifting into a power-inefficient state.  Reommended
    // online but I have not confirmed that it's needed.
    pinMode(PA0, INPUT_ANALOG);
    pinMode(PA2, INPUT_ANALOG);
    pinMode(PA3, INPUT_ANALOG);
    pinMode(PA4, INPUT_ANALOG);
    pinMode(PB3, INPUT_ANALOG);
    pinMode(PB4, INPUT_ANALOG);

    // Initialize low power system
    LowPower.begin();
}


static void init_lora_radio() {
    // 1. Assign the RF switch configuration (MUST be done before begin)
    radio.setRfSwitchTable(rfswitch_pins, rfswitch_table);

    // 2. Initialize the sub-GHz radio for P2P
    // Carrier Frequency: 915.0 MHz, Bandwidth: 125 kHz, SF: 7, CR: 4/5
    int state = radio.begin(915.0, 125.0, 7, 5);

    // default is ~22 dBM.  10 or 2 is lower power, in trade for range
    radio.setOutputPower(2);
    
    if (state != RADIOLIB_ERR_NONE) {
        fail();
    }
}


static void pirISR() {
    pirTriggered = true;
}


void setup() {
    init_message();

    pinMode(LED_PIN, OUTPUT);

    init_low_power();

    // Configure the PIR pin as input. 
    // AM312 drives the pin HIGH on motion, so an internal pull-down ensures stability.
    pinMode(PIR_PIN, INPUT_PULLDOWN);

    // Attach the external interrupt to wake the MCU on a RISING edge (motion started)
    LowPower.attachInterruptWakeup(PIR_PIN, pirISR, RISING);

    init_lora_radio();
}


static uint16_t read_battery_voltage_mv() {
    // analogRead(AVREF) automatically enables VREFEN, reads Channel 13, and shuts it down.
    int adc_raw = analogRead(AVREF);

    if (adc_raw == 0) return 0;

    // (VREF_CAL_VOLTAGE * Max_ADC_Value) / Measured_ADC_Value
    // 1200mV is the nominal internal VREFINT baseline value.
    uint32_t vdd_mv = (1224 * 1023) / adc_raw; 

    return (uint16_t)vdd_mv; 
}


static void populate_message() {
    const uint16_t battery_mv = read_battery_voltage_mv();
    message.battery_mv[0] = battery_mv >> 8;
    message.battery_mv[1] = battery_mv & 0xFF;
    message.seq_number[0] = (seq_number >> 16) & 0xFF;
    message.seq_number[1] = (seq_number >> 8) & 0xFF;
    message.seq_number[2] = seq_number & 0xFF;
    ++seq_number;
    if (pirTriggered) {
        pirTriggered = false;
        message.state = STATE_MOTION;
    } else if (digitalRead(PIR_PIN)) {
        message.state = STATE_PING_WITH_MOTION;
    } else {
        message.state = STATE_PING_NO_MOTION;
    }
}

#ifdef HAS_GENERATED_AES
static HAL_StatusTypeDef encrypt_message(uint8_t* ciphertext) {
    init_hardware_aes();
    return HAL_CRYP_Encrypt(
        &hcryp, 
        (uint32_t*)&message,  // Safe to cast due to memory alignment
        16, 
        (uint32_t*)ciphertext, 
        100
    );
}
#endif


void loop() {
    // LED on and off as a quick ping
    digitalWrite(LED_PIN, LOW);
    delay(1);
    digitalWrite(LED_PIN, HIGH);

    populate_message();

#ifdef HAS_GENERATED_AES
    uint8_t ciphertext[16] = {0};
    if (encrypt_message(ciphertext) == HAL_OK) {
        radio.transmit(ciphertext, sizeof(ciphertext));
    }
#else
        radio.transmit((uint8_t*)(&message), sizeof(message));
#endif

    // Passing 'true' puts the internal SX126x chip into its lowest power sleep state
    radio.sleep(true);

    if (seq_number < 3) {
        // delay for 10 seconds to make programming easier
        delay(10000);
    } else {
        // deep sleep for 10 seconds
        LowPower.deepSleep(10000); 
    }
}
