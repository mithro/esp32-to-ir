# esp32-to-ir

> [!CAUTION]
> **AI in use, use at own risk.**

An **ESP32-C3 SuperMini** and an **1838 infrared receiver board** that read remote
controls. It runs Tasmota, and reports each button press over MQTT, syslog and USB:

```json
{"IrReceived":{"Protocol":"NEC","Bits":32,"Data":"0x20DF10EF","DataLSB":"0x4FB08F7","Repeat":0}}
```

Air conditioner remotes send all their settings with every press, and those are
decoded too: power, mode, temperature, fan and vanes.

This is a sibling of [esp32-to-uart](https://github.com/mithro/esp32-to-uart) and
[esp32-to-433mhz](https://github.com/mithro/esp32-to-433mhz) and follows their
layout.

## Status

| Step | State |
|---|---|
| 1. Wiring | works on a board, as drawn |
| 2. Decoding | reads 132 of the 135 recorded remotes tried on a PC |
| 3. Firmware for the ESP32-C3 | runs on a SuperMini. On 2026-12-26 it read two buttons of one NEC remote over USB, the same code each time |
| 4. Still to try on a board | other remotes, an air conditioner's among them; Wi-Fi, MQTT and syslog |

## Wiring

![Wiring of the receiver board to an ESP32-C3 SuperMini](docs/images/wiring.svg)

| Wire | Receiver board | SuperMini | What it carries |
|---|---|---|---|
| purple | G | G | ground |
| grey | R | 3.3 | power |
| white | Y | 4 (GPIO4) | the signal, low while it hears a remote |

* **Power it from 3.3, never from 5V.** At 5 V its signal is 5 V too, more than the
  ESP32-C3's pins may take.
* Unplug USB before you move a wire.

The three wires sit next to each other on both boards, in the same order.
[docs/wiring.md](docs/wiring.md) says why these pins, and how to tell similar boards
apart.

## Getting started

1. Wire it, with USB unplugged.
2. [Build the firmware and write it to the SuperMini](firmware/README.md).
3. Open the USB port with a serial terminal at 115200, hold a remote 10 to 50 cm from
   the metal can and press a button. The board's LED flickers, and a line with
   `IrReceived` appears. This needs no Wi-Fi.
4. Set the Wi-Fi, a password and MQTT: [config/example.txt](config/example.txt) has the
   commands with placeholders. Until then the board opens a set-up network of its own.

## What it reports

Each press goes to the MQTT topic `tele/<Topic>/RESULT`, and into Tasmota's log: the
web page's *Console*, USB, and syslog if you turn that on.

| Field | |
|---|---|
| `Protocol` | the remote's language, such as `NEC`, `SONY` or `MITSUBISHI_AC` |
| `Data` | the code. The same button gives the same one |
| `DataLSB` | the same with the bits of each byte turned round, as some lists of codes have it |
| `Repeat` | 1 while a button is held down, for remotes that say so. `Data` is then all `F` |
| `IRHVAC` | an air conditioner's settings |
| `Protocol` `UNKNOWN`, with `Hash` | a remote it can't decode. The hash is still nearly always the same for the same button |

| Command | |
|---|---|
| `SetOption58 1` | add the raw timings, as `RawData` |
| `SetOption44 40` | allow timings to be 40 % off instead of 25, if a known remote comes out as `UNKNOWN` |
| `SetOption38 20` | ignore unknown codes shorter than 20 pulses, if something near it makes noise |

[firmware/README.md](firmware/README.md) has the changes made to Tasmota, and the tests.

## Sending

The receiver board can't send. Tasmota's `IRsend` and `IRHVAC` commands are in the
firmware, and work once a pin is set to *IRsend* and has an infrared LED on it, through a
transistor. That isn't drawn or tested here.

## What is in here

| | |
|---|---|
| [docs/wiring.md](docs/wiring.md) | the wiring, and why |
| [firmware/](firmware/README.md) | the settings and patches for Tasmota, build, flash and tests |
| [config/example.txt](config/example.txt) | settings with placeholders |
| [scripts/draw_wiring.py](scripts/draw_wiring.py) | draws the diagram: `uv run scripts/draw_wiring.py` |

## Licence

Everything in this repository is Apache 2.0, see [LICENSE](LICENSE), except
`firmware/patches/`, which changes Tasmota and is GPL-3.0 like Tasmota itself.

Tasmota is GPL-3.0 and is not included here: the build fetches it. **Firmware
built from the two together is GPL-3.0**, so whoever passes on a built image
has to offer its source: this repository and the Tasmota release that
[firmware/build.py](firmware/build.py) names.
