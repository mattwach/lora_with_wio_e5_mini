# Unlocking the Wio-E5 mini

The wio-e5 mini ship preflashed with the AT command interface.  If you
want to flsh custom firmware on the Wio-E5, you much disable the RDP
(read protection) flag on the chip.  Once this is done, the preloaded
firmware can not be restored (but several variations of AT command firmware
are available ass open source).

## My setup (deviations may require a rework of instructions):

- Rasberry PI400
- Wio-E5 mini connected via the GPIO interface:
  - 24   -> DIO
  - 25   -> CLK
  - GND  -> GND
  - 3.3V -> 3.3V
  - USB in not connected

## My openocd config:

    $ cat ../wio_e5_pi400.cfg 
    # Use the universal Linux GPIO driver
    adapter driver linuxgpiod
    
    # Define the pins and explicitly attach the chip layout to them
    adapter gpio swclk 25 -chip 0
    adapter gpio swdio 24 -chip 0
    
    # Set transport protocol to SWD
    transport select swd
    
    # Source the target script for STM32WL series
    source [find target/stm32wlx.cfg]

## Steps

- Hold BOOT high while plugging in 3.3V
- `openocd -f ../wio_e5_pi400.cfg -c "init; stm32l4x unlock 0; shutdown"`
- Optional: put a precompiled "blinking link" program on the chip to verify you can program it.
  - `openocd -f ../wio_e5_pi400.cfg -c "init; [target current] arp_halt; program precompiled.hex verify; shutdown"`
- Assuming no errors, you must unplug/replug 3.3V to see things blink

### What to I saw (note I used `firmware.hex` instead of the provided `precompiled.hex`, but it's the same binary renamed):

#### RDP Unlock


    $ openocd -f wio_e5_pi400.cfg -c "init; stm32l4x unlock 0; shutdown"
    Open On-Chip Debugger 0.12.0+dev-snapshot (2026-02-16-16:07)
    Licensed under GNU GPL v2
    For bug reports, read
    	http://openocd.org/doc/doxygen/bugs.html
    none separate
    Info : Linux GPIOD JTAG/SWD bitbang driver
    Info : Note: The adapter "linuxgpiod" doesn't support configurable speed
    Info : SWD DPIDR 0x6ba02477 DPv2
    Info : [stm32wlx.cpu0] Cortex-M4 r0p1 processor detected
    Info : [stm32wlx.cpu0] target has 6 breakpoints, 4 watchpoints
    Info : [stm32wlx.cpu0] Examination succeed
    Info : [stm32wlx.cpu0] starting gdb server on 3333
    Info : Listening on port 3333 for gdb connections
    Info : device idcode = 0x10036497 (STM32WLE/WL5x - Rev 'unknown' : 0x1003)
    Info : RDP level 0 (0xAA)
    Info : flash size = 256 KiB
    Info : flash mode : single-bank
    Error: Target not halted


Don't worry about the error.  Look for `Info : RDP level 0 (0xAA)` in your output.

#### Optional Blinking light firmware upload


    $ openocd -f ../wio_e5_pi400.cfg -c "init; [target current] arp_halt; program firmware.hex verify; shutdown"
    Open On-Chip Debugger 0.12.0+dev-snapshot (2026-02-16-16:07)
    Licensed under GNU GPL v2
    For bug reports, read
    	http://openocd.org/doc/doxygen/bugs.html
    none separate
    Info : Linux GPIOD JTAG/SWD bitbang driver
    Info : Note: The adapter "linuxgpiod" doesn't support configurable speed
    Info : SWD DPIDR 0x6ba02477 DPv2
    Info : [stm32wlx.cpu0] Cortex-M4 r0p1 processor detected
    Info : [stm32wlx.cpu0] target has 6 breakpoints, 4 watchpoints
    Info : [stm32wlx.cpu0] Examination succeed
    Info : [stm32wlx.cpu0] starting gdb server on 3333
    Info : Listening on port 3333 for gdb connections
    Warn : [stm32wlx.cpu0] target was in unknown state when halt was requested
    Error: Translation from khz to adapter speed not implemented
    Error: [stm32wlx.cpu0] Execution of event reset-start failed:
    
    [stm32wlx.cpu0] halted due to debug-request, current mode: Thread 
    xPSR: 0x01000000 pc: 0x1fff2cc0 msp: 0x20001508
    Error: Translation from khz to adapter speed not implemented
    Error: [stm32wlx.cpu0] Execution of event reset-init failed:
    
    ** Programming Started **
    Info : device idcode = 0x10036497 (STM32WLE/WL5x - Rev 'unknown' : 0x1003)
    Info : RDP level 0 (0xAA)
    Info : flash size = 256 KiB
    Info : flash mode : single-bank
    Warn : Adding extra erase range, 0x080000b8 .. 0x080007ff
    ** Programming Finished **
    ** Verify Started **
    ** Verified OK **
    shutdown command invoked


The error: `Error: Translation from khz to adapter speed not implemented, Error: [stm32wlx.cpu0] Execution of event reset-start failed:`
is telling us the Rasperry pi can't change it's GPIO bit rate.  The default speed works fine so this error is not
a real problem.  Look for `** Verified OK **` in the output.  Note you must reset the wio-e5 to see the light blink.

