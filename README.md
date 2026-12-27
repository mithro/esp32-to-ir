# esp32-to-ir

> [!CAUTION]
> **AI in use, use at own risk.**

An **ESP32-C3 SuperMini** and an **infrared receiver** that read remote controls, with
an **infrared sender** if you want to send codes too. It runs Tasmota, and reports each
button press over MQTT, syslog and USB:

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
| 1. Wiring | the 1838 board works as drawn. The 3.5 mm receiver and sender haven't been tried yet |
| 2. Decoding and sending | on a PC, it reads 132 of the 135 recorded remotes tried, and codes of three common remotes come out the same when they are sent back |
| 3. Firmware for the ESP32-C3 | 0.1.0 runs on a SuperMini. On 2026-12-26 it read two buttons of one NEC remote over USB, the same code each time. 0.2.0, with the sender's pin set, hasn't been on a board |
| 4. Still to try on a board | sending; other remotes, an air conditioner's among them; Wi-Fi, MQTT and syslog |

## Wiring

### The 1838 receiver board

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

### A receiver and a sender on 3.5 mm plugs

These are the cables of infrared extenders. The receiver takes the place of the 1838
board, and the sender works beside either of them.

![Wiring of a 3.5 mm receiver and sender to an ESP32-C3 SuperMini](docs/images/wiring-jack.svg)

| Wire | Plug contact | SuperMini | Resistor in the wire |
|---|---|---|---|
| purple | sleeve of both | G | |
| grey | receiver's ring | 3.3 | 330 Ω |
| white | receiver's tip | 4 (GPIO4) | |
| blue | sender's tip | 3 (GPIO3) | 100 Ω |

**This hasn't been tried, and cables differ.** Some of these receivers leave the remote's
38 kHz in, which this firmware can't decode.
[Check yours](docs/wiring.md#a-receiver-and-a-sender-on-35-mm-plugs) before you build it in.

## Getting started

1. Wire it, with USB unplugged.
2. [Build the firmware and write it to the SuperMini](firmware/README.md).
3. Open the USB port with a serial terminal at 115200, hold a remote 10 to 50 cm from
   the receiver and press a button. An 1838 board's LED flickers, and a line with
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

With a sender on GPIO3, most codes that were reported can be sent again:

```
IRsend {"Protocol":"NEC","Bits":32,"Data":"0x20DF10EF"}
IRHVAC {"Vendor":"MITSUBISHI_AC","Power":"On","Mode":"Cool","Temp":24}
```

They work in the *Console*, over USB, and over MQTT as `cmnd/<Topic>/IRsend`. Sending hasn't
been tried on a board.

* The part inside `{"IrReceived":...}` can be pasted as it is.
* For an air conditioner, send the `IRHVAC` part with `IRHVAC`. `IRsend` can't send some of their
  short messages, and says `Done` all the same.
* A code that came out as `UNKNOWN` needs its `RawData`, from `SetOption58 1`.
* The short message of a held button can't be sent.
* The receiver doesn't listen while the board sends, so it doesn't report its own codes.

**A board set up with 0.1.0 keeps its old pins when it is updated.** Run `GPIO3 1056` on it
once: [firmware/README.md](firmware/README.md#update-a-board-that-has-settings) says why.

## What is in here

| | |
|---|---|
| [docs/wiring.md](docs/wiring.md) | the wiring, and why |
| [firmware/](firmware/README.md) | the settings and patches for Tasmota, build, flash and tests |
| [config/example.txt](config/example.txt) | settings with placeholders |
| [scripts/draw_wiring.py](scripts/draw_wiring.py) | draws the diagrams: `uv run scripts/draw_wiring.py` |

## Licence

Everything in this repository is Apache 2.0, see [LICENSE](LICENSE), except
`firmware/patches/`, which changes Tasmota and is GPL-3.0 like Tasmota itself.

Tasmota is GPL-3.0 and is not included here: the build fetches it. **Firmware
built from the two together is GPL-3.0**, so whoever passes on a built image
has to offer its source: this repository and the Tasmota release that
[firmware/build.py](firmware/build.py) names.
