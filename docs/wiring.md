# Wiring receivers and senders to an ESP32-C3 SuperMini

## The 1838 receiver board

![Wiring of the receiver board to an ESP32-C3 SuperMini](images/wiring.svg)

| Wire | Receiver board | SuperMini |
|---|---|---|
| purple | G, ground | G |
| grey | R, power | 3.3 |
| white | Y, signal | 4 (GPIO4) |

Tested on one board with one remote. The colours are only the ones in the drawing. Any
three wires do.

### Why these pins

* **3.3 V, not 5 V.** The receiver works from
  [2.7 to 5.5 V](https://iot-kmutnb.github.io/blogs/sensors/ir_receiver/TL1838_datasheet.pdf),
  and its signal goes as high as its supply. The ESP32-C3's pins take
  [0.3 V more than its own supply](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf),
  so about 3.6 V.
* **GPIO4** is next to 3.3 and G, and has no other job when the chip starts. GPIO2, GPIO8
  and GPIO9 do: they choose how it starts, and a remote pressed at that moment could
  keep it from starting.
* **Nothing else is needed.** The firmware turns on the pin's pull-up, so that it stays
  quiet with the receiver unplugged.

A sender goes on **GPIO3**, the next pin down. It has no job at the start either.

To use other pins, change them on the web page under *Configuration*, *Template*. The
*Module* page doesn't offer the pins that the template has set.

### Is this the right board?

This is the common "KY-022" kind: a small black board with three pins, a metal can or
black plastic receiver marked 1838, an LED and a resistor marked 102. It is for **38 kHz**, which
most remotes use, and it only receives.

**Go by the letters beside the pins, not by their order.** The one drawn here is printed
G, R and Y. Others are printed `-`, nothing in the middle, and `S`, or `GND`, `VCC` and
`OUT`, and not always in this order:

| Printed | Goes to |
|---|---|
| G, GND, - | G |
| R, VCC, + | 3.3 |
| Y, S, OUT, DAT | 4 |

### If nothing is received

* **The LED flickers with a press, but there is no code:** the signal wire is on another
  pin than GPIO4.
* **The LED stays dark:** check power and ground, and try another remote. A phone's
  camera shows whether a remote's own LED lights up.
* **Codes come with nobody pressing anything:** sunlight and some lamps do that. Turn
  the can away from them, or set `SetOption38 20`.

## A receiver and a sender on 3.5 mm plugs

![Wiring of a 3.5 mm receiver and sender to an ESP32-C3 SuperMini](images/wiring-jack.svg)

| Wire | Plug contact | SuperMini | Resistor in the wire |
|---|---|---|---|
| purple | sleeve of both | G | |
| grey | receiver's ring | 3.3 | 330 Ω |
| white | receiver's tip | 4 (GPIO4) | |
| blue | sender's tip | 3 (GPIO3) | 100 Ω |

**Not tested on hardware.** The plugs are drawn from photographs of one set of extender
cables. Their contacts haven't been measured: the order is the one that two makers
publish, [Keene](https://cdn.shopify.com/s/files/1/0021/6426/0934/files/Keene_IR_Receiver_and_Emitters_Connections.pdf)
for both plugs and [MuxLab](https://muxlab.com/wp-content/uploads/2022/02/DS-500991-1.pdf?wpId=3670)
for the receiver.

| | Receiver | Sender |
|---|---|---|
| Label on the cable | IR IN | IR OUT |
| Plug | three contacts: tip, ring, sleeve | two contacts: tip, sleeve |
| Head, going by the photographs | a dark dome | flat, with a square window |

* Use a **stereo** socket for each. A mono one can short the receiver's power, or leave it
  without any. Put no wire on the ring contact of the sender's socket.
* Unplug USB before you wire it, and connect the receiver or the 1838 board, not both.
* **Never power the receiver from 5V**, although its makers do: the signal could then
  be too high for GPIO4.

### What the resistors do

* **330 Ω** keeps the current to 10 mA at most if your receiver's contacts are in another
  order, or touch the wrong part of the socket as the plug goes in. A receiver that takes
  2 mA, as MuxLab's does, loses 0.7 V in it. That leaves 2.6 V, a little less than the 2.7 V
  that an 1838 needs. Once you know that the contacts are right, 100 Ω is the better value.
* **100 Ω** limits the sender's LED to between 10 and 20 mA. That is an estimate for an LED of
  1.3 V, and nearer to 10, because GPIO3 is one of the ESP32-C3's
  [10 mA pins](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf). It is meant for
  a sender stuck onto the window of the device. To reach across a room, an LED needs a transistor
  and 5V, which isn't drawn here.

### Check the sender

* **Its polarity:** set a multimeter to its diode test, red on the tip and black on the
  sleeve. About 1 V means it matches the drawing. If it only shows that the other way round,
  swap the two wires.
* **That it lights:** send a code, and look at the head through a phone's camera. Some
  cameras filter infrared out, so try it with a remote first.

It also flashes for 65 ms each time the board starts. That is Tasmota measuring its
carrier, and holds no code.

### Check the receiver

Press a button of a remote that the 1838 board reads.

| What is reported | What it means |
|---|---|
| the same code | it works |
| `UNKNOWN`, with `Bits` in the hundreds | it leaves the 38 kHz in |
| nothing | another order of contacts, or a receiver that needs more than it gets: try 100 Ω once the order is certain. It may also need 5 V, which this wiring can't give |

**Some receivers for extenders pass the remote's 38 kHz carrier on**, where the 1838 takes it out.
[Keene's](https://cdn.shopify.com/s/files/1/0021/6426/0934/files/Keene_IR_Receiver_and_Emitters_Connections.pdf)
do, for one. This firmware can't decode that. Different buttons can then give the same `Hash`, and
with `SetOption58 1` the `RawData` is a long run of times of 10 to 20 µs, where a decoded one has
hundreds. This was worked out on a PC, with made-up signals.

### More than one

* **Senders:** each on a pin and a 100 Ω resistor of its own. For a second one on pin 1, run
  `GPIO1 1057`, which makes it *IRsend 2*. `"Channel":2` in a command then picks it.
* **Receivers:** the firmware listens to one.
