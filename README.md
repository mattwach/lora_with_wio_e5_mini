# Long Range Battery-Powered Sensors Using LoRA P2P

Here I talk about how to build sensors that use LoRA P2P.  The motion sensor
I will speak specifically about can last a decode or more on 2 AA lithium
batteries and has a couple hundred meters of range.  It's also easy
to increase the transmission power to get kilometers of range in trade for
a little less battery life (but still several years).

I will be talking about using the Wio E5 mini which can draw as little as
2 uA in deep sleep after removing a couple of chips. Alternate chip are,
of course, usable but you'll need to do a little more investigation and
testing on your own to cover the differences.

Finally, I will talk about how to read sensor data from Python scripts and
how to route sensor data into Home Assistant through MQTT broadcasts.

![motion sensor](img/motion_sensor.jpg)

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
- soil moisture
- status of heater, ac, sump pump
- electricity usage
- cat bowl fill level
- etc...

ending data to a centralized computer.  This computer is configured to apply
sensor data to a set of rules and "automate" actions.  For example:

- turning on some lights
- turning water on/off
- sending an email or text message
- building nice charts and graphs

The "computer" can be one of several things

- Consumer-oriented product such as Google Home, Amazon Alexa, Samsung Smart
  things, etc.
- Home Assistant installed on a running Linux server, installed on a
  Raspberry-PI-like device, or bought as a prebuilt home applicance 
- One of the many alternatives to the products mentioned above
- Your own home-rolled scripts in a language like Python

This guide will talk about Home Assistant and touch on home-rolled scripts in
the process.  Home Assistant has the following nice features:

- You data is kept in your home and not sent to a cloud server that might
  get hacked, lost or used in some way that you might not approve of
- No internet access if needed for the system to function
- It supports a wide variety of devices and protocols and it's (relatively)
  easy to add your own
- It's free, open source, and popular

This guide not not explain how to install Home Assistant as there are many
guides and videos that focus on that topic specifically.

### Communication Protocols

There are many ways to send data from a sensor to your home automation computer.
Here I cover just enough of the basics to understant where LoRA P2P fits in.

| Protocol | Speed       | Range  | Pros                    | Cons                            |
|----------|-------------|--------|-------------------------|---------------------------------|
| Wired    | 1000 Mbps+  | N/A    | Fast and Reliable       | Difficult to install.           |
| WiFi     | 70-1200 Mbps| 10-30m | Ubiquitous, Inexpensive | power-hungry, security exposure |
| Zigbee   | 250 Kbps    | 10-30m | low power, Inexpensive  | mesh needed for range           |
| Threads  | 250 kbps    | 10-30m | low power, open standard| mesh needed for range           |
| Z-Wave   | 100 kbps    | 3000m  | low power, high range   | closed, fading ecosystem        |
| LoRA     | 11-50 kbps  | 15000m | low power, high range   | low bitrate                     |

Note that most protocols above can support a "mesh" network, where devices can echo
signals from one another for better range.

In this project, we choose LoRA with its benefits of very low power and very high
range.  With LoRA you can make tradeoffs between transmit power, bit rate, and
range to meet the application you are tailoring it for.  In out project, we
are minimizing power use for 10+ years of battery life with 2 AA lithium batteries
and a range of ~200m.  These setting can easily be changed if we change our mind.

### More on LoRA

LoRA typicalls runs around 900Mhz in the US but some variants can also run at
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
sensors.  It is a safe choice for commercial applications and cases where there
are many sensors.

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
it is not stricly designed for low-power or low-latency usecases.  For home
automation, a mesh network is likely overkill as devices have plenty of range
and is actually a downside due to extra power usage.

### Here, we'll be using LoRA P2P

In this guide, I will be using LoRA P2P directly for excllent low-power and
low-latency.  My approach is deliberately not a mesh network (for power savings)
but decives can easly span even large properties without a problem.

## Building Supplies

Of course, you can substitute anything and likely get something working
with enough research / experimentation:

At least 2 [Wio
E5-mini](https://www.digikey.com/en/products/detail/seeed-technology-co-ltd/113990939/13926228)
modules ($20 each):  One will connect to your home automation computer.  You'll
then need one per sensor.

![wio e5 mini](img/wio_e5_mini.jpg)

[Stub
antenna](https://www.amazon.com/DIYmalls-915MHz-Antenna-Connector-Pigtail/dp/B086ZG5WBR)
($2): The Wio E5-mini kits come with 20 cm SMA stick antennas.  You might opt
for a small 3-5 cm stub antenna for the sensors to make them smaller.  You can
also get "stick on" antennas that use the IPEX micro connector on the board
(this rerquires moving a tiny resistor on the Wio-E5)

![stub antenna](img/stub_antenna.jpg)

[AM312 PIR motion sensor](https://www.amazon.com/clp/B07RT7MK7C) ($1):  These
motion sensors are very inexpensive and usually "good enough".  PIR sensors
require only microamps of power in standby mode. The main downside is they need
relatively stable power to avoid false triggers.

![am312](img/am312.jpg)

[2 AA Lithium
batteries](https://www.amazon.com/Energizer-Ultimate-Lithium-Battery-Package/dp/B00EAKP8S0).
Lithium is recommended for sensors becuase they handle cold weather and sudden
current draws better than alkaline AA (which you can also make would if you
really want to)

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
ball joint to repositioning the motion sensor lens convienent.

![mounting hardware](img/mounting_hardware.jpg)

[Perf
Board](https://www.amazon.com/ELEGOO-Prototype-Soldering-Compatible-Arduino/dp/B072Z7Y19F)
The circuit is not complicated so I assume you will assemble it using a perf
board.  If you would rather order a PCB, CNC cut one (like I did) or wire
eveything freehand, it should be OK.

![perf board](img/perf_board.jpg)

### Suggested Tools

All tools listed below are optional as there are many valid approached. The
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

### Luxury Tools

[Power Profiler Kit 2](https://www.adafruit.com/product/5048) ($100): This tool
will let you easily see how much power your device is using and estimate battery
life.  This can also be done with a multimeter using a more burdensome and
error-prone process which I'll summarize later. If you follow my recipe exactly,
you should get good battery life but it only takes one leaky component or code
bug to reduce battery life substantially.

![ppk2](img/ppk2.jpg)

