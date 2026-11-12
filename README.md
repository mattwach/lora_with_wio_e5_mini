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

#### Wired

![ethernet cable](img/ethernet_cable.jpg)

You can run power and network cables directly to a sensor for excellent
reliability and no need for for batteries.  Bandwidth (i.e. bytes/second) is
excellent.  The downside should be plain to see - it's not always an easy thing
to get a wire from one place to another.

#### WiFi

![wifi router](img/wifi_router.jpg)

Here we have a ubiquitous standard - nearly everyone has a router.  Bandwidth is
also excellent and latency is low.  There are two downsides, the first is
power usage which is often a large enough problem to need solar panels or
dedicated power to solve. The second issue is range, which tops out around 30
meters in a home.  Repeaters and access points can mitigate the range problem
but perhaps not as cheaply or elegantly as the competition.

#### Zigbee

![zigbee hub](img/zigbee_hub.jpg)

This is a 2.4Ghz standard, like wifi, which uses very low power and can extend
it's range using a "mesh" network where zigbee devices can forward messages
from other ones.  A zigbee "hub" is required at your computer and will cost
$20-$30 at the time of writing.  Zigbee is slow compared to wifi at around
250 kilobits per second.

#### Threads

![google home](img/google_home.jpg)

This is the "open standards" variant of Zigbee. It is also a 2.4Ghz mesh protocol.
A difference is that threads folds more seamlessly into IPV6.  Threads also
has a bit more robust mesh repair.  Threads is supported by large companies
like Google but is newer and less mature overall than zigbee.

#### Z-Wave

![zwave device](img/zwave_device.jpg)

Z-Wave run around 900Mhz (in the US) and can penetrate the walls of homes
better.  Range is thus improved to potentially kilometers/miles.  Bandwidth is a
bit slow at 100 kilobits/second. The main problem with Z-Wave is that they built
and sell it as a closed system which has hampered adoption over time. It seems
like Z-Wave is getting crowded out of the market.

#### LoRA

![lora device](img/wio_e5_mini.jpg)

LoRA typicalls runs around 900Mhz in the US but some variants can also run at
2.4 Ghz.  LoRA uses "Chirp Modulation" which broadcasts messages over a smoothly
varying frequency.  This essentially trades range for bandwidth.  LoRA can
receive wireless signals at up to -130 dB which is a signal that is way too
weak for other protocols to pick up.  Thus the range is measured in
kilometers/miles.  A 100 mW transmission packet can reach 30-100 km.  Bandwidth 
is low, between 11 and 50 kilobits/second.

##### LoRAWAN

LorAWAN provides a way for LoRA devices to publish packets to the internet.
It requires a "LoRAWAN gateway" device (around $100) and internet connection.
If you are lucky, a LoRAWAN device is already in range of your sensors.
It is a good choice for commercial applications and cases where there are
many sensors. For home automation, I think it's features bring unneeded
complexity and cost.

##### LoRA P2P

This protocol sit very close to the hardware.  Packets sent can be receivied
by anyone who is listening although it's possible to encrypt these packets
so that only the intended receiver can see the data.

#### Meshtastic

![meshtastic device](img/meshtastic_device.jpg)

Meshtastic is a popular open-source communication system built using
LoRA P2P.  Meshtastic is designed to create a communication network
where anyone with a meshtastic-flashed device can participate in and strengthen
the network.  Meshtastic can support sensors with the benefit of less programming
needed, but it is not stricly designed for low-power or low-latency usecases.

### Here, we'll be using LoRA P2P

In this guide, I will be using LoRA P2P directly for excllent low-power and
low-latency.  My approach is deliberately not a mesh network (for power savings)
but decives can easly span even large properties without a problem.

## Building Supplies

Of course, you can substitute anything and likely get something working
with enough research / experimentation:

- At least 2 **Wio E5-mini** modules ($20 each):  One will connect to your home
  automation computer.  You'll then need one per sensor.
- **Stub antenna ($1)**: The Wio E5-mini kits come with 20 cm SMA stick antennas.
  You might opt for a small 3-5 cm stub antenna for the sensors to make them
  smaller.  You can also get "stick on" antennas that use the IPEX micro
  connector on the board (this rerquires moving a tiny resistor on the Wio-E5)
- **AM312 motion sensor** ($1):  These motion sensors are very inexpensive and
  usually "good enough".  The main downside is they need relatively stable
  power to avoid false triggers.
- **2 AA Lithium batteries**.  Lithium is recommended for sensors becuase they
  handle cold weather and sudden current draws better than alkaline AA (which
  you can also make would if you really want to)
- **AA Battery Holder**
- **47 uF Tantalum Capacitor** (<$1) This design does not use a voltage regulator,
  thus the power needed to send a LoRA packet can sag the voltage enough
  to false-trigger the AM312.  The capacitors keep the voltage stable.  You
  can opt for an electrolytic capacitor here instead but these type of
  capacitors leak small amounts of current and thus will lower your battery life.
- **10 nF Ceramic Capacitor** (<$1) Supports the larger capacitor to handle the
  initial current rush.
- **100 nF Ceramic Capacitor** (<$1)  Bridges the cap between teh 10 nF and 47 uF
  capacitors.
- **Boxes for the Sensor and Hub** The hub receiver can be 3D printed if you want
  (STL files are under `pc_receiver/3d_printed_case/export`).  The sensors
  will need a water resistant box if they live outside - you can shop for
  waterproof boxes online for $5-$10.
- **Perf Board** The circuit is not complicated so I assume you will assemble
  it using a perf board.  If you would rather order a PCB, CNC cut one (like I
  did) or wire eveything freehand, it should be OK.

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

- **Power Profiler Kit 2** ($100): This tool will let you easily see how
  much power your device is using and estimate battery life.  This can also be
  done with a multimeter using a more burdensome and error-prone process which
  I'll summarize later. If you follow my recipe exactly, you should get good
  battery life but it only takes one leaky component or code bug to reduce
  battery life substantially.

