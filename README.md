# Long Range Battery-Powered Sensors Using LoRA P2P

[![Watch the video](img/youtube_thumbnail.jpg)](https://youtu.be/65361lmde6k)
Click above to watch the video.

Here I talk about how to build sensors that use LoRA P2P.  The motion sensor
I will speak specifically about can last a decade or more on 2 AA lithium
batteries and has a couple hundred meters of range.  It's also easy
to increase the transmission power to get kilometers of range in trade for
a little less battery life (but still several years).

I will be using the Wio E-5 mini developement board which features an ARM
Cortex-M4 and SX126x LoRA transciever embedded on the same chip. It can draw as little as 2 uA in
deep sleep after removing it voltage regulator chip. Alternate chips are, of course,
usable but you'll need to do a little more investigation and testing on your own
to cover the differences.

Finally, I will talk about how to read sensor data from Python scripts and
how to route sensor data into Home Assistant through MQTT broadcasts.

![motion sensor](img/mounted_sensor.jpg)

![hub](img/hub.jpg)

## A Quick Overview of Home Automation

This section is to help those who are new to home automation get a basic
grasp of some concepts - people in this group are encouraged to learn more
from other sources.  This section also explains how LoRA P2P fits into the
overall picture, which should be useful for anyone with interest in the topic.

### What is Home Automation?

![home assistant screen](img/home_assistant.png)

Home Automation is having a set of sensors, such as:

- motion
- door open/closed
- temperature, humidity, wind
- cameras and microphones
- electricity usage
- etc...

sending data to a centralized computer.  This computer is configured to apply
sensor data to a set of rules and "automate" actions.  For example:

- turning on lights
- sending an email or text message
- building nice charts and graphs

The "computer" can be one of several things

- Consumer-packaged product such as Google Home, Amazon Alexa, Samsung Smart
  things, etc.
- Home Assistant installed on a running Linux server, installed on a
  Raspberry-PI-like device, or bought as a prebuilt home applicance 
- One of the many alternatives to the products mentioned above
- Your own home-rolled scripts in a language like Python

This guide will talk about Home Assistant and touch on home-rolled scripts in
the process.  Home Assistant has the following nice features:

- Your data is kept in your home and not sent to a cloud server that might
  get hacked, lost or used in some way that you might not approve of
- No internet access is needed
- It supports a wide variety of devices and protocols and it's (relatively)
  easy to add your own
- It's free, open source, and popular

This guide not not explain how to install Home Assistant as there are many
guides and videos that focus on that topic specifically.

### Communication Protocols

There are many protocols that can send data from a sensor to your home
automation computer.  Here I cover just enough of the basics to understant where
LoRA P2P fits in.

| Protocol | Speed       | Range  | Pros                    | Cons                            |
|----------|-------------|--------|-------------------------|---------------------------------|
| Wired    | 1000 Mbps+  | N/A    | Fast and Reliable       | Difficult to install.           |
| WiFi     | 70-1200 Mbps| 10-30m | Ubiquitous, Inexpensive | power-hungry, security exposure |
| Zigbee   | 250 Kbps    | 10-30m | low power, Inexpensive  | mesh needed for range           |
| Threads  | 250 kbps    | 10-30m | low power, open standard| mesh needed for range           |
| Z-Wave   | 100 kbps    | 3000m  | low power, high range   | closed, fading ecosystem        |
| LoRA     | 11-50 kbps  | 15000m | low power, very high range   | low bitrate                     |

Note that most protocols above can support a "mesh" network, where devices can echo
signals from one another for increased range.

In this project, we choose LoRA with its benefits of very low power and very
high range.  With LoRA you can make tradeoffs between transmit power, bit rate,
and range to meet the application you are tailoring it for.  We will be are
minimizing power use for 10+ years of battery life with 2 AA lithium batteries
and a range of ~200m.  These setting can easily be changed if we change our
mind.

### More on LoRA

LoRA usually broadcasts around 900Mhz in the US but some variants can choose
2.4 Ghz.  LoRA uses "Chirp Modulation" which broadcasts messages over a smoothly
varying frequency.  This essentially trades range for bandwidth.  LoRA can
receive wireless signals at up to -130 dB which is a signal that is way too
weak for other protocols to pick up.  Thus the range is measured in
kilometers/miles.  A 100 mW transmission packet can reach 30-100 km.

Chirp modulation has an interesting history.  It has a corolary in nature: bats,
dolphins and whales use chirps for improved echo location.  During World
War 2, chirp modulation was invented by both American and German forces
as a way to improve radar range and accuracy.  It remained a military
secret for many decades.  Chirp modulation was adapted to communication
and improved over the decades with LoRA being developed in 2009 and
released in 2015.  LoRA improves on earlier Chirp protocols by offering
the ability to trade off range and bit rate and by allowing for multiple
bits to be sent per chirp.

### Protocols Built on LoRA

Like most modern protols, LoRA has layers with the physical layer being common
to applications.  Popular upper protocols are listed below but note there are
many others as building on LoRA P2P is straight-forward.

##### LoRAWAN

LorAWAN provides a open-standards way for LoRA devices to publish packets to the
internet.  It requires a "LoRAWAN gateway" device (around $100) and internet
connection.  If you are lucky, a LoRAWAN device is already in range of your
sensors.  It is a popular choice for commercial applications and cases where
there are many sensors.

##### LoRA P2P

This protocol sit very close to the physical layer.  Packets sent can be receivied
by anyone who is listening with the same parameters: carrier frequency, bandwidth,
and spreading factor.  That said: it's possible to encrypt these packets
so that only the intended receiver can decode the data.
#### Meshtastic

![meshtastic device](img/meshtastic.jpg)

Meshtastic is a popular open-source communication system built using LoRA P2P.
Meshtastic is designed to create a communication network where anyone with a
meshtastic-flashed device can participate in and strengthen the network.
Meshtastic can support sensors with the benefit of less programming needed, but
it's design requires more power to listen for and rebroadcast message.  For a
typical home automation setup, the extra power needed is a hinderance and the
mesh network is of little benefit.

### Here, we'll be using LoRA P2P

In this guide, I will be using LoRA P2P directly for excllent low-power and
low-latency.  My approach is deliberately not a mesh network (for power savings)
but devices can easly span even large properties (several km) without a problem.

# Building Supplies

Of course, you can substitute anything and likely get something working
with enough research / experimentation:

At least 2 [Wio
E5-mini](https://www.digikey.com/en/products/detail/seeed-technology-co-ltd/113990939/13926228)
modules ($20 each):  One will connect to your home automation computer.  You'll
then need one per sensor.  You might opt for the [base Lora E5
module](https://www.digikey.com/en/products/detail/seeed-technology-co-ltd/317990687/13572083)
which is only $7 at the time of writing, but this version requires you to DIY an
antenna solution and is an SMD part.

![wio e5 mini](img/wio_e5_mini.jpg)

[Stub
antenna](https://www.amazon.com/DIYmalls-915MHz-Antenna-Connector-Pigtail/dp/B086ZG5WBR)
($2): The Wio E5-mini kits come with 20 cm SMA stick antennas.  You might opt
for a small 3-5 cm stub antenna for the sensors to make them smaller.  You can
also get "stick on" antennas that use the IPEX micro connector on the board
(this requires moving a tiny resistor on the Wio-E5)

![stub antenna](img/stub_antenna.jpg)

[AM312 PIR motion sensor](https://www.amazon.com/clp/B07RT7MK7C) ($1):  These
motion sensors are very inexpensive and usually "good enough".  PIR sensors
require only microamps of power in standby mode. The main downside is they need
relatively stable power to avoid false triggers.

![am312](img/am312.jpg)

[2 AA Lithium
batteries](https://www.amazon.com/Energizer-Ultimate-Lithium-Battery-Package/dp/B00EAKP8S0).
Lithium is recommended for sensors becuase they handle cold weather and sudden
current draws better than alkaline AA (which you can also make work if you
need to)

![battery](img/aa_battery.jpg)

[AA Battery Holder](https://www.digikey.com/en/products/detail/keystone-electronics/2463CN/7385276)

![battery holder](img/battery_holder.jpg)

[47 uF Tantalum
Capacitor](https://www.digikey.com/en/products/detail/kyocera-avx/TAP476M016CRS/1472128)
(<$1) Keep the voltage stable during LoRA transmissions, which is needed to
avoid false triggers on the AM312.  You can also choose an electrolytic capacitor
but might have some stray current leakage (lower battery life).

![47uf capacitor](img/47uf_capacitor.jpg)

[10 nF Ceramic
Capacitor](https://www.digikey.com/en/products/detail/vishay-beyschlag-draloric-bc-components/A103K15X7RF5TAA/145987)
(<$1) Supports the larger capacitor to handle the initial current rush.

![10 nf capacitor](img/10nf_capacitor.jpg)

[100 nF Ceramic
Capacitor](https://www.digikey.com/en/products/detail/vishay-beyschlag-draloric-bc-components/K104K15X7RF53L2/2820506)
(<$1)  Bridges the cap between the 10 nF and 47 uF capacitors.

![100 nF capacitor](img/100nf_capacitor.jpg)

[Boxes for the Sensor and Hub](https://www.amazon.com/dp/B083H9RRHM) The hub receiver can be 3D printed if you want
(STL files are under `pc_receiver/3d_printed_case/export`).  The sensors will
need a water resistant box if they live outside - you can shop for waterproof
boxes online for $5-$10.  I went with a 4.5x3.5x2.2 inch box which is a good
length for the wio e5 + antenna but a bit wider than needed.

![project box](img/project_box.jpg)

[mounting hardware](https://www.amazon.com/dp/B0DKTCPDYQ): I went with a double
ball joint to make repositioning the AM312 sensor convienent.

![mounting hardware](img/mounting_hardware.jpg)

[Perf
Board](https://www.amazon.com/ELEGOO-Prototype-Soldering-Compatible-Arduino/dp/B072Z7Y19F)
The circuit is not complicated so I assume you will assemble it using a perf
board.  If you would rather order a PCB, CNC cut one (like I did) or wire
eveything freehand, it should be OK.

![perf board](img/perf_board.jpg)

## Suggested Tools

All tools listed below are optional as there are many valid approaches. The
circuit can be even easily built on a breadboard.

- **Breadboard** For initial testing.
- **Soldering Iron**
- **3D Printer** If you want to print out the included STL files
- **STLink programmer**  The Wio E5 has a built-in USB + controller chip. For
  the low power sensor, we will be diabling this hardware (which lowers the
  idle from from ~480 uA to ~2 uA).  Once disabled, you need to use the programming
  pins with an STLink to load new code.  Official ST links are ~$50 but there
  are many project out there to DIY one using, for example, a PI Pico or
  regular raspberry Pi.  You can also get dedicated programmers from a
  site like Amazon for $5-$10.
- **Drill With A Step Bit** The AM312 motion sensor needs to be exposed to
  the outside.  I did this by drilling a clean 7/16" hole in my waterproof
  box and sealing it with plastic bonder.
- **Multimeter** A basic electronics debugging/verification tool.

## Luxury Tools

[Power Profiler Kit 2](https://www.adafruit.com/product/5048) ($100): This tool
will let you easily see how much power your device is using and estimate battery
life.  This can also be done with a multimeter but you'll need to measure
sleep mode and transmit mode separately and will need to work around the
voltage drop that can occur during the transistion from sleep to non-sleep mode.


A third option is to follow this guide closely and hope for a similar result.

![ppk2](img/ppk2.jpg)

# Getting Started - "Hello" between your Wio-e5 minis

First thing I suggest is sending a "hello" message from one Wio-e5 mini to the
other one.  This will give you some early success and allow you to experiment
with things like range.  No programming is required for this step!

We will use the AT interface.  Just plug the boards into your computer.  You can
do it on a single computer but two will allow you to separate the boards.

Plug in a board and start a terminal emulation program.

### For Linux PC or Raspberry Pi

In Linux, you can
use `minicom` or `screen`.  Every operating system will have a free option
you can choose.  You will connect to the board using 9600 baud with 8N1 serial
setting.  On my PC, the `minicom` command to connect in Linux is:

    minicom -b 9600 -D /dev/ttyUSB0

Note that some other device might be using `/dev/ttyUSB0`.  You can find out
in Linux like this:

    $ ls -l /dev/serial/by-id
    total 0
    lrwxrwxrwx 1 root root 13 Oct  3 11:41 usb-Raspberry_Pi_Pico_E660C06213481034-if00 -> ../../ttyACM0
    lrwxrwxrwx 1 root root 13 Nov 11 11:48 usb-Silicon_Labs_CP2102N_USB_to_UART_Bridge_Controller_9c3f642d1dc0ef11bcbf6704cce47fdf-if00-port0 -> ../../ttyUSB0

The above is showing me that the `Silicon_Labs_CP2102N...` device which
represents the Wio-E5 is associated with `/dev/ttyUSB0`.

You *might* need to add a `/etc/udev` rule to allow access to your device as a
non-root user.  My Ubuntu systems are preconfigured to work out-of-the-box
for everyone in the `dialout` group:

    $ sudo usermod -aG dialout $USER

An alternate way to make it work for any user would look something like this:

    $ cat /etc/udev/rules.d/99-wio-e5.rules
    SUBSYSTEMS=="usb", ATTRS{idVendor}=="10c4", ATTRS{idProduct}=="ea60", MODE="0666"

Making such a change will require a reload of the rules (or just reboot).

### For Windows

Windows uses `COM` port names for serial ports (e.g `COM3`).   If Windows fails
to detect or assign a proper driver, you may need to [install
one](https://www.silabs.com/software-and-tools/usb-to-uart-bridge-vcp-drivers).

You can use Putty as a teminal.

### For Macs

After plugging in, you will hopefully see a device at `/dev/cu.*`, you can
then use `screen` to connect:

    screen /dev/cu.usbmodemXXXXXXXX 9600

### After getting connected

You probably want to turn on local echo in yor terminal.  If you leave it off,
it will still work but your own keystrokes will be invisible.  Start with
a basic verification:

    AT

It should respond with `+AT: OK`

#### Transmitter and Receiver Setup

Before running any commands, make sure the antennas that were provided with the
Wio-E5 minis are connected to avoid burning out the transceiver on the chip!

We are going to set up one wio to receive messages.  You can do it from
the terminal like this:

    AT+MODE=TEST
    AT+TEST=RFCFG,915.0,SF7,125,12,15,14,ON,OFF,OFF
    AT+TEST=RXLRPKT

From the other wio-e5 mini, we will send a message:


    AT+MODE=TEST
    AT+TEST=RFCFG,915.0,SF7,125,12,15,14,ON,OFF,OFF
    AT+TEST=TXLRSTR,"Hello World!"

The receiver computer should print something like this:

    +TEST: LEN:12, RSSI:-35, SNR:7
    +TEST: RX "48656C6C6F20576F726C6421"

Your "Hello World!" is encoded as a hex string.  You can decode a few characters
manually by refering to [this table](https://www.rapidtables.com/code/text/ascii-table.html).

## Preparing the Sensor and Receiver

### Disable Read Protection (RDP)

Now we are going to take one of our Wio-E5 minis and upload custom firmware on
it.  The first thing we need to do is disable the "read only protection" (RDP)
feature on the chip that Seedstudio set. Once we do this, the AT command
software will be unrecoverably-lost on that device (but you can put open-source
AT command firmware on the Wio if you really need to).

To disable RDP, you can use *any* of the following:

- Offical STLink device
- A clone device (but old ones might give headaches)
- just about any micro controller, such as a Pi Pico
- Raspberry Pi

If you have an offical STLink, you can use the STM32CubeProgrammer software to
disable RDP (you'll need to look up how).

I used my Raspberry PI 400 and placed my instructions in
[unlock_wio_e5/README.md](unlock_wio_e5/README.md)

### Load Firmware

Next, we will use the same ST link solution as above to program the sensor
firmware.  The firmware is located at `sensors/motion`.  If you want to take
smaller steps, you can do `examples/blink` first.  In either case, I have the
project setup using Platform IO and Visual Studio Code.  To follow in my
footsteps, install Visual Studio Code, install the Platform IO extension, then
open `sensors/motion` as a folder.  All of this software is free.

Next, youi need to tell Visual Studio that you "trust" the project and
finally can click on the checkmark at the bottom left of the window to compile
the code.

![vs code](img/vscode.png)

> The code is Arduino, so you could also get it working using the Arduino IDE so
long as you install the appropriate support libraries as-listed in
`sensors/motion/platformio.ini`

Once the code build is successful, the arrow `->` next to the checkmark can
be used to upload code to the wio.  **Mine is setup to use a raspberry pi**.
If you are using an STLink or some clone, you'll need to tweak the instructions.
Here is my file:

```
sensors/motion$ tail -n2 platformio.ini 
; Custom OpenOCD command using Raspberry Pi GPIO interface maps
upload_command = /usr/bin/openocd -f ../../wio_e5_pi400.cfg -c "program ${SOURCE} 0x08000000 verify reset exit"
```

It's the `../../wio_e5_pi400.cfg` configuration that might need a change.  For
example, something like this:

    openocd -f interface/stlink-v2.cfg -f target/stm32f1x.cfg -c "program ${SOURCE} 0x08000000 verify reset exit

If you already got the RDP removed in the previous step, you can look at what
was used there.

Depending on what firmware you have loaded, you might be catching the chip in
it's deep sleep mode (which wil cause the upload to fail).  In that case, you
might need to hold the BOOT button to work around the upload.  The firware we
will be uploaded avoids sleep mode for the first 30 seconds to make programming
the chip easier.

Once the motion firmware is loaded, it will start sending messages, even if
there is no sensor connected yet.  A "ping" message is sent every 10 seconds
for 10 minutes before dropping to a message every 3 minutes.

### Moving the Receiver to Python

The final receiver software we will use is a Python script that drives the AT
command firmware the same was as was done in the terminal above.  I have one
that simply logs received messages and another one that will publish MQTT
messages for Home Assistant. Let's start with the logging one.

I'll be explaining this assuming Linux / Raspberry Pi.  It should also work for
mac.  If using Windows, you'll need to open up `venv_setup.sh` and issue the
same commands yourrself.  Onto Linux:

    cd pc_receiver/console_log/
    ./venv_setup.sh
    . env/bin/activate

Now you can start the logger:

    ./console_log.py

This assumes you are using `/tty/USB0`. To choose something else:

    SERIAL_PORT=/dev/ttyUSB1 ./console_log.py

If all is working the receiver will wait for your message.  Here is a sample
from a quick run I did:

```
$ ./console_log.py
Using AES Decryption
Connected to /dev/ttyUSB0 at 9600 baud.

Sending: AT
  <- +AT: OK
Sending: AT+MODE=TEST
  <- +MODE: TEST
Sending: AT+TEST=RFCFG,915.0,SF7,125,12,15,14,ON,OFF,OFF
  <- +TEST: RFCFG F:915000000, SF7, BW125K, TXPR:12, RXPR:15, POW:14dBm, CRC:ON, IQ:OFF, NET:OFF
Sending: AT+TEST=RXLRPKT
  <- +TEST: RXLRPKT
Listening for packets... Press Ctrl+C to exit.
==================================================
60 seconds passed with no data
60 seconds passed with no data
2026-11-17 10:22:07.678290:
    rssi: -83 snr: 11
    seq_nmber: 3956
    sensor_type: SensorType.MOTION sensor_index: 0
    battery_mv: 3468
    state: SensorState.PING
MOTION[0]: 261117.102207:PING
60 seconds passed with no data
2026-11-17 10:23:18.792359:
    rssi: -84 snr: 11
    seq_nmber: 3957
    sensor_type: SensorType.MOTION sensor_index: 0
    battery_mv: 3468
    state: SensorState.MOTION_STARTED
MOTION[0]: 261117.102318:MOTION_STARTED 261117.102207:PING
```

The log shows us receiving two messages.  The first is a ping and the second
one shows that motion was detected.  The script also tells you the times
that each message type was last received, which is useful when motion
is not detected for a long time.

### Optional: Adding AES encryption

I have my personal setup configured to use AES encryption.  By default, this is
not enabled and your messages will be sent over the air as unencrypted binary
packets. It's pretty unlikely this will be a problem for something like a
motion sensor but, lets hypotetically say that someone wants to know what
your motion sensor is reporting or send fake motion detector messages.  Without
AES encryption, there will be less hurdles for them to make it happen.

To use AES encryption, you'll need a key. A key is any 16-byte hex string.
You can create your own but I have a script that will create one for you.

```
$ cd aes_data/
$ ./create_aes_key.py 
ff63-3f99-7254-2494-23ad-4d13-343b-7f65
```

Now you need to put your key someplace where you will not lose it.  If you lose
it, you will not be able to add any more sensors unless you create a new key
and reprogram all of your devices...

Now to actually use your key:

```
$ ./generate_code.py ff63-3f99-7254-2494-23ad-4d13-343b-7f65
wrote generated_aes.h
wrote generated_aes.py
```

This creates two new files that contain your keys.  Both the python scripts
and firware build will pick up these files automatically and enable AES
encryption / decryption.  You'll know its working when the python
script says

```
$ ./console_log.py
Using AES Decryption
...
```

and also is processing messages correctly.

Note that it is considered bad practice to commit `generated_aes.h` and
`generated_aes.py` to any version control since they both contain your
key as plain text.

## Motion Sensor Hardware Build

You can start by building the sensor with the Wio-E5 mini on a breadboard, or
just skip to the final build if you want.

The build is simple. Here is the schematic:

![schematic](img/schematic.png)

#### Breadboard Prototype

- Wio-E5 mini
  - Connect 3.3V pin to a + rail
  - Connect GND to a - rail
- AM312
  - Connect the VCC pin to the + rail
  - Connect GND to the - rail
  - Connect the signal pin to D0 on the Wio E5-mini

![on a breadboard](img/on_a_breadboard.jpg)

Now you need to power it.  There are several options at this early stage.  Choose
ONE:

- Connect the USB port
- Connect any 3.3V output, such as the one frm your STLink / Rasperry Pi to the
  + rail and the GND to the - rail
- Connect 2 AA batteries to the appropriate + and - rails.  Note that if you do
  this, you'll need to add some capacitors to prevent the AM312 from false
  triggering.  Around 100 uF should be plenty.

#### Reducing Power Usage

Using the [Power Profiler Kit 2](https://www.adafruit.com/product/5048), I was
able to determine the idle current usage at ~480 uA and active power usage
at 60 mA.  Active power usage occurs for ~70ms.  Assuming we send out a "ping"
every 180 seconds and detect motion 25 times per day.  That would be:

```
86400 / 180 + 25 = 505 tranmissions per day.
0.070 * 505 = 35.35 seconds per day transmitting.
60 * 35.35 / 3600 = 0.589 maH per day to transmit
```

Now to look at the idle time:

```
86400 - 30.3 = 86369.7 seconds per day idle
0.480 * 86369.7 / 3600 = 11.5 maH per day in idle
```

Thus we use `11.5 + 0.589 = 12.1 maH` per day on an unmodded board.  A pair a energizer
ultimate lithium batteries can hold ~3000 mAh so we can expect a battery
life of around `3000 / 12.1 = 248 days` of battery life.

but we can do much better than that with a mod!  It turns out that most of
the power consumed is backfeeding through Wio-E5 USB to serial chip.  If we
remove the voltage refulator and diode from the board, **idle power consumption is
reduced from 480 uA to 2.1 uA**.  Here is a before and after photo
of the mod:

![wio before mod](img/wio_before_mod.jpg)
![wio after mod](img/wio_after_mod.jpg)

To remove the chips, you can use a soldering iron or hot air gun (I used hot air).
If it looks too risky for you, you can always use more or bigger batteries as
the overall savings will only be a couple of dollars per year, practically-speaking.

Anyway, with the new power measurement, our new idle usage is:

```
0.0021 * 86369.7 / 3600 = 0.050 maH per day in idle
```

Assuming our transmit power is the same (it will actually be ever slightly lower
but not enough to matter) we get ```3000 / (0.589 + 0.050) = 4629 days```.  That's
around 12.6 years!  Of course I would be surprised if we get to 12.6 due to
temperature changes or other diffrences but it's safe to say that we should
get quite a lot of life before needing to change batteries.

#### Permanent build

Because the build is simple, you can use just about any assembly method. I 
suggest using a perf board. For reference, here is my kicad layout.  Everything
is aligned to a 0.1in (2.54mm) hole pitch for perf boards of that same pitch.
The dimensions are 40x55mm:

![layout](img/layout.png)

Note that the "STLink" header is for convienent programming. You probably wont
need it.

Here is my final build (note the sensor is covered with an orange cap for
testing and was removed later):

![motion_sensor_build](img/motion_sensor_build.jpg)

Some Notes:

- If your sensor will get rained on, you'll need a watertight box.  3D printing
  a watertight box is tricky so I [bought one from
  Amazon](https://www.amazon.com/dp/B083H9RRHM) instead
- I used a step bit to drill a 7/16" (11mm) hole in the box.  This allows the
  lens of the AM312 to be at the exterior of the box.  I used plastic bonder
  epoxy to bond the lens and the box.  This is similar to normal epoxy but
  contains to solvents to improve the bond.
- I suggest putting the lens near the bottom corner of the box as another
  safeguard against water intrusion.
- I used double-sided tape to secure all components inside the box.
- I put a miosture-absorbing packet in the box to absorb the last bits of
  moisture that will be present at the time the box is sealed.

### Testing

For initial sensor testing, you can use the teminal serial method or python
logging script described above.

### Final Mounting

Final mounting will depend on how much area you are trying to cover as well
as trees and other moving objects that you want to avoid picking up as movement.

In my case, I want to cover the front of a driveway (10-15 feet).  I mounted
the sensor on a tree about 4 feet off the ground and pointing downward at
a 45 degree angle.  I used a double ball jointed mount to make it easy to
change the angle of the sensor for fine tuning.  Adding small peices of
electrical tape to block off parts of the lens is another option.

![mounted sensor](img/mounted_sensor.jpg)

## Building a Permanent Receiver

Your receiver hardware is already working as it's just a unmodified Wio-E5 mini
with factory-loaded firmware!  If you want to add a 3D printed case, I have one
at `pc_receiver/3d_printed_case/export/case.stl`.  There is also an OpenSCAD
model of the same case at `pc_receiver/3d_printed_case/case.scad` if you
want to customize it.

![3D Printed case](img/3d_printed_case.jpg)

## Home Assistant Integration

Integrating with Home Assisant uses the following data flow.

1. A python script located at
[pc_receiver/mosquito_broker/mosquito_broker.py](pc_receiver/mosquito_broker/mosquito_broker.py)
connects to the serial port, configures the Wio E-5 mini and listens for
incoming messages.
2. `mosquito_broker.py` uses the `paho.mqtt.client` python library to register
MQTT packets with a mosquito daemon, usually running on the same machine.
3. Home Assistant can be easily configured to talk to the mosquito daemon
and represent it's messages into sensors.
4. Now that we have a sensor in Home Assistant, we can construct dashboards
and automations (e.g. turn on a light) just the same as any other sensor.

### Installing Home Assistant and the Mosquito Broker

There are many ways to do this with the main ones being:

1. Dedicated device (raspberry pi, home assistant applicance) that runs
Home Assistant OS.
2. Running Home Assistant and the Mosquito Broker in containers.
3. Running Home Assistant and the Mosquito Broker as old school Linux
processes.

I went with option #2.  The first step in this method is to [install docker and
verify it is working](https://docs.docker.com/engine/install/ubuntu/).  Below is
my docker compose file I'm using on an Ubuntu Linux server:

```
$ cat /opt/homeassistant/docker-compose.yml 
services:
  homeassistant:
    container_name: homeassistant
    image: "ghcr.io/home-assistant/home-assistant:stable"
    volumes:
      # This points Docker directly to the directory you created
      - /opt/homeassistant/config:/config
      - /etc/localtime:/etc/localtime:ro
    environment:
      - PUID=998
      - PGID=997
      - TZ=America/Los_Angeles
    restart: unless-stopped
    privileged: true
    network_mode: host

  mosquitto:
    container_name: mosquitto
    image: eclipse-mosquitto:latest
    restart: unless-stopped
    network_mode: host
    user: "1883:1883"
    volumes:
      - /opt/mosquitto/config:/mosquitto/config
      - /opt/mosquitto/data:/mosquitto/data
      - /opt/mosquitto/log:/mosquitto/log
    environment:
      - TZ=America/Los_Angeles
```

I start it as follows:

```
cd /opt/homeassistant
docker compose up -d
```

At this point, take some time to familiarize yourself with the basics of
Home Assistant.  There are many youtube videos out there that will help
with this.

Finally you need to add MQTT to Home Assistant:

1. Open your Home Assistant web interface and go to Settings > Devices & services.
2. Click Add Integration in the bottom right corner.
3. Search for MQTT and select it from the list.
4. Enter your connection details on the configuration screen.  Mine looks
   like this:

![mqqt setup](img/mqtt_setup.png)

### Running the python script

You can start by running it in a terminal (I suggest
[screen](https://www.gnu.org/software/screen/manual/screen.html) or
[tmux](https://github.com/tmux/tmux/wiki)) but will want to add it as a system
service eventually so that it will start automatically when the computer boots.

Installing it and running it is similar to the console logger used above:

    cd pc_receiver/mosquito_broker/
    ./venv_setup.sh
    . env/bin/activate
    SERIAL_PORT=/dev/ttyUSB0 ./mosquito_broker.py

### Verfiying the Dataflow

Now you can go to Home Assistant: Setting -> Devices and Services -> MQTT and
click the gear by localhost:

![mqtt setting](img/mqtt_settings.png)

at the bottom of the next page is a "Listen to Topic" section.  You can click on
"start listening" and see if messages from your sensor start coming in.  Here
is a sample of mine (note that I have 3 mqtt devices total):

![mqtt listen](img/mqtt_listen.png)

Note that a motion sensor that is not detecting motion will only send a packet
every 180 seconds so don't assume an problem right away if you don't see anything
immediately.

### Configuring the Sensor

There is probably a way to configure a sensor from the Home Assistant UI, but
I just used the yaml configuration files.  Here is the relevant section of
configurations that I placed in the file
`/opt/homeassistant/config/configuration.yaml`:

```
mqtt:
  binary_sensor:
    - name: "Driveway Motion"
      state_topic: "home/MOTION0/state"
      unique_id: "driveway_motion"
      json_attributes_topic: "home/MOTION0/attributes"
      value_template: >-
        {{ 'ON' if value in ['MOTION_STARTED', 'MOTION_HELD'] else 'OFF' }}
      device_class: motion
      off_delay: 60
      expire_after: 1200
```

Note that you'll need to reload the home assistant configuration for your change
to take effect.  This can be done from Settings -> Tools.

Now you can goto Setting -> Devices and Services and click the "Entities" tab
at the top of the window.  Somewhere in that list, should be the "Driveway Motion"
sensor added by the YAML configuration above:

![entities](img/entities.png)

Click on it to see some history and details:

![driveway motion](img/driveway_motion.png)

### Using the Sensor

The rest is up to you.  I can show you what I did and how I did it as a starting
point.  First, I decided to add the state of the sensor to a custom dashboard,
which I also made the default (I found that the default dashboard didn't play
nice with my efforts):

![custom overview](img/custom_overview.png)

I also created an automation rule to automatically turn on my porch lights
when motion is detected.  The details of automation are beyond the scope of
this guide (and I'm not familiar with the details enough to explain them),
but here is my configuration which works fine.  This lives in `/opt/homeassistant/config/automations.yaml`:


```
- id: '1791324924842'
  alias: Activate Porch Light
  description: Activates the porch light on motion only between sunset and sunrise if not already on
  triggers:
    - trigger: state
      entity_id: binary_sensor.driveway_motion
      from: 'off'
      to: 'on'
  conditions:
    - condition: state
      entity_id: sun.sun
      state: below_horizon
    - condition: state
      entity_id: light.living_room_porch_light
      state: 'off'
  actions:
    - alias: Turn on the light
      action: light.turn_on
      target:
        entity_id: light.living_room_porch_light
    - alias: Wait until there is no motion from device
      wait_for_trigger:
        trigger: state
        entity_id: binary_sensor.driveway_motion
        from: 'on'
        to: 'off'
    - alias: Wait the number of seconds that has been set
      delay: 120
    - alias: Turn off the light
      action: light.turn_off
      target:
        entity_id: light.living_room_porch_light
  mode: restart
  max_exceeded: silent
```

This rule will turn on the porch light if motion is detected but only if
the sun has set and the light is not already on.  Once on, it will
stay on until no motion is detected for 120 seconds, then it will shut the
light off.

Like most things in the world of Home Assistant, there are a lot of guides
and tutorials out there for making the automations you want.
