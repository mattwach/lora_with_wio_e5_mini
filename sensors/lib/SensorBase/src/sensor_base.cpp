#include "sensor_base.h"
#include <Arduino.h>
#include <STM32LowPower.h>

#define LED_PIN PB5 

void fail(void) {
    while (true)
    {
        digitalWrite(LED_PIN, HIGH);
        delay(100);
        digitalWrite(LED_PIN, LOW);
        delay(100);
    }
}

// Define the RF switch pins for the Seeed Wio-E5 module
static const uint32_t rfswitch_pins[] = {PA4, PA5, RADIOLIB_NC, RADIOLIB_NC, RADIOLIB_NC};


// Define the logic table for routing transmission and reception paths
static const Module::RfSwitchMode_t rfswitch_table[] = {
    {STM32WLx::MODE_IDLE,  {LOW,  LOW}},
    {STM32WLx::MODE_RX,    {HIGH, LOW}},
    {STM32WLx::MODE_TX_HP, {LOW,  HIGH}}, // Wio-E5 high power transmit path
    END_OF_MODE_TABLE,
};
    

void LoRAHeader::init(SensorType sensor_id, uint16_t struct_size) {
    memset(this, 0, struct_size);
    this->eyecatcher[0] = 'W';
    this->eyecatcher[1] = 'A';
    this->sensor_id = sensor_id;
}


void LoRAHeader::populate(uint16_t battery_mv, uint32_t seq_number) {
    this->battery_mv[0] = battery_mv >> 8;
    this->battery_mv[1] = battery_mv & 0xFF;
    this->seq_number[0] = (seq_number >> 16) & 0xFF;
    this->seq_number[1] = (seq_number >> 8) & 0xFF;
    this->seq_number[2] = seq_number & 0xFF;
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


static inline void init_lora_radio(STM32WLx *radio) {
    // 1. Assign the RF switch configuration (MUST be done before begin)
    radio->setRfSwitchTable(rfswitch_pins, rfswitch_table);

    // 2. Initialize the sub-GHz radio for P2P
    // Carrier Frequency: 915.0 MHz, Bandwidth: 125 kHz, SF: 7, CR: 4/5
    int state = radio->begin(915.0, 125.0, 7, 5);

    // default is ~22 dBM.  10 or 2 is lower power, in trade for range
    radio->setOutputPower(LORA_OUTPUT_POWER_MA);
    
    if (state != RADIOLIB_ERR_NONE) {
        fail();
    }

    radio->sleep(true);
}

// Constructor, which is different from init() so that hardware access sequence
// can be controlled in the common case where SensorBase is a global variable.
SensorBase::SensorBase() : radio(new STM32WLx_Module()), seq_number(0) {}


void SensorBase::init() {
    // The Wio-E5 uses an internal STM32WL sub-GHz radio interface
    this->radio = new STM32WLx_Module();
    this->seq_number = 0;
    pinMode(LED_PIN, OUTPUT);
    digitalWrite(LED_PIN, HIGH);
    init_low_power();
    init_lora_radio(&(this->radio));
}


// helper function to initialize the aes hardware
static inline void init_hardware_aes(SensorBase* base) {
#ifdef HAS_GENERATED_AES
    // 1. Enable the AES peripheral clock
    __HAL_RCC_AES_CLK_ENABLE();

    // 2. Configure the hardware engine
    base->hcryp.Instance = AES;
    base->hcryp.Init.DataType = CRYP_DATATYPE_8B;       // CHANGED: Tell STM32 to accept byte-swapped array formatting
    base->hcryp.Init.KeySize = CRYP_KEYSIZE_128B;        
    base->hcryp.Init.pKey = (uint32_t *)pKeyAES;         // Safe to cast because of __ALIGN_BEGIN
    base->hcryp.Init.Algorithm = CRYP_AES_ECB;           
    base->hcryp.Init.DataWidthUnit = CRYP_DATAWIDTHUNIT_BYTE;
    base->hcryp.Init.KeyIVConfigSkip = CRYP_KEYIVCONFIG_ALWAYS;

    if (HAL_CRYP_Init(&(base->hcryp)) != HAL_OK) {
        fail();
    }
#endif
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


void SensorBase::update_header(LoRAHeader *header) {
    header->populate(read_battery_voltage_mv(), seq_number);
}


#ifdef HAS_GENERATED_AES
static HAL_StatusTypeDef encrypt_message(
    SensorBase *base,
    const uint8_t* message,
    uint8_t* ciphertext,
    size_t len,
    size_t encrypted_len) {
    init_hardware_aes(base);
    return HAL_CRYP_Encrypt(
        &(base->hcryp), 
        (uint32_t*)message,  // Safe to cast due to memory alignment
        encrypted_len, 
        (uint32_t*)ciphertext, 
        100
    );
}
#endif

void SensorBase::transmit_and_sleep(const uint8_t* message, size_t len) {
    // LED on and off as a quick ping
    digitalWrite(LED_PIN, LOW);
    delay(1);
    digitalWrite(LED_PIN, HIGH);

#ifdef HAS_GENERATED_AES
    uint8_t __attribute__((aligned(4))) ciphertext[MAX_CIPHERTEXT_LEN]; 
    const uint16_t encrypted_len = ((len + 15) / 16) * 16;
    if (encrypt_message(this, message, ciphertext, len, encrypted_len) == HAL_OK) {
        this->radio.transmit(ciphertext, encrypted_len);
    }
#else
    this->radio.transmit((uint8_t*)(message), len);
#endif

    ++this->seq_number;

    // Passing 'true' puts the internal SX126x chip into its lowest power sleep state
    this->radio.sleep(true);

    // Three phases:
    //   seq_number 0 to PROGRAM_DELAY_COUNT -> delay instead of sleep for easier chip flashing
    //   seq_number PROGRAM_DELAY_COUN+1 to INITIAL_DELAY_COUNT -> deep sleep for less time for e2e validation
    //   seq_number > INITIAL_DELAY_COUNT -> long deep sleep
    if (this->seq_number > INITIAL_DELAY_COUNT) {
        LowPower.deepSleep(DEEP_SLEEP_MS); 
    } else if (this->seq_number > PROGRAM_DELAY_COUNT) {
        LowPower.deepSleep(INITIAL_DELAY_MS); 
    } else {
        delay(INITIAL_DELAY_MS);
    }
}
