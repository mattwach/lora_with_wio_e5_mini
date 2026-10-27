#include <stdint.h>

// Register Addresses for STM32WLE5
#define RCC_BASE      0x58000000UL
#define RCC_AHB2ENR   (*(volatile uint32_t *)(RCC_BASE + 0x4C))

#define GPIOB_BASE    0x48000400UL
#define GPIOB_MODER   (*(volatile uint32_t *)(GPIOB_BASE + 0x00))
#define GPIOB_ODR     (*(volatile uint32_t *)(GPIOB_BASE + 0x14))

#define LED_PIN       5 // PB5 on Wio-E5 mini

void delay(volatile uint32_t count) {
    while (count--) {
        __asm__("nop");
    }
}

int main(void) {
    // 1. Enable clock for GPIOB
    RCC_AHB2ENR |= (1UL << 1); 

    // 2. Set PB5 as General Purpose Output Mode (01 for bits 11:10)
    GPIOB_MODER &= ~(3UL << (LED_PIN * 2));
    GPIOB_MODER |=  (1UL << (LED_PIN * 2));

    while (1) {
        // Toggle PB5
        GPIOB_ODR ^= (1UL << LED_PIN);
        delay(400000); // Approximate delay
    }
}
