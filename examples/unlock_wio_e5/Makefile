# Target Binary Name
TARGET = firmware

# Toolchain configuration
CC = arm-none-eabi-gcc
OBJCOPY = arm-none-eabi-objcopy
SIZE = arm-none-eabi-size

# MCU Architecture Flags
MCU = -mcpu=cortex-m4 -mthumb -mfloat-abi=soft

# Compiler Flags
CFLAGS = $(MCU) -Wall -O1 -g3
LDFLAGS = $(MCU) -Tlink.ld -nostartfiles -Wl,--gc-sections

# Source Files
SRCS = main.c startup_stm32wle5xx.s

# Default Target
all: $(TARGET).bin $(TARGET).hex size

$(TARGET).elf: $(SRCS)
	$(CC) $(CFLAGS) $(LDFLAGS) $^ -o $@

$(TARGET).bin: $(TARGET).elf
	$(OBJCOPY) -O binary $< $@

$(TARGET).hex: $(TARGET).elf
	$(OBJCOPY) -O ihex $< $@

size: $(TARGET).elf
	$(SIZE) $<

# Flash target using stlink-tools CLI
flash: $(TARGET).bin
	st-flash write $(TARGET).bin 0x08000000

# Alternative Flash target using STM32CubeProgrammer CLI
flash_cube: $(TARGET).bin
	STM32_Programmer_CLI -c port=SWD -w $(TARGET).bin 0x08000000 -v -rst

flash_pi400: $(TARGET).hex
	openocd -f ../wio_e5_pi400.cfg -c "program firmware.hex verify reset exit"


clean:
	rm -f $(TARGET).elf $(TARGET).bin $(TARGET).hex

.PHONY: all clean flash flash_cube size
