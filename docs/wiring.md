# Wiring the receiver to an ESP32-C3 SuperMini

> [!WARNING]
> Not tested on hardware yet.

![Wiring of the receiver board to an ESP32-C3 SuperMini](images/wiring.svg)

| Wire | Receiver board | SuperMini |
|---|---|---|
| purple | G, ground | G |
| grey | R, power | 3.3 |
| white | Y, signal | 4 (GPIO4) |

The colours are only the ones in the drawing. Any three wires do.

## Why these pins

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

Another free pin works as well: set it to *IRrecv* on the web page, under
*Configure Module*.

## Is this the right board?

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

## If nothing is received

* **The LED flickers with a press, but there is no code:** the signal wire is on another
  pin than GPIO4.
* **The LED stays dark:** check power and ground, and try another remote. A phone's
  camera shows whether a remote's own LED lights up.
* **Codes come with nobody pressing anything:** sunlight and some lamps do that. Turn
  the can away from them, or set `SetOption38 20`.
