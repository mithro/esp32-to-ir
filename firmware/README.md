# Firmware

Tasmota for an ESP32-C3 SuperMini with an infrared receiver on GPIO4 and a sender on
GPIO3, as in [docs/wiring.md](../docs/wiring.md).

> [!NOTE]
> 0.1.0 was tested on one SuperMini (ESP32-C3 v0.4) on 2026-12-26, with one NEC remote and over
> USB: three presses gave three right codes, and held-down repeats. Other remotes, the Wi-Fi, MQTT
> and the patches for codes sent close together haven't been tried on a board. Nor has 0.2.0,
> which adds the sender's pin, or sending.

| Folder | |
|---|---|
| `overlay/` | build settings: every remote protocol, the receiver on GPIO4, the sender on GPIO3 |
| `patches/` | the changes to Tasmota itself, GPL-3.0 |
| `tests/` | the driver on a PC, against recorded remotes |

Tasmota's released image for this chip decodes only NEC, RC5 and RC6. Its image with
all protocols is for the first ESP32 only.

## Changes to Tasmota

* **Codes sent close together are all heard.** Tasmota stops listening while it sends a
  code on. Its setting for a second buffer was meant to fix that, but it threw the buffer away
  after each code: with 60 ms to send one, five codes out of six were lost in a test.
  [patches/ir-receive.patch](patches/ir-receive.patch) corrects it.
* **A pin with nothing on it stays quiet**, with the pull-up on. Same patch.
* **USB connects at any time**, not only in the first 250 ms:
  [patches/usb-console.patch](patches/usb-console.patch).
* **Settings sent just before a restart are kept**:
  [patches/save-before-restart.patch](patches/save-before-restart.patch).
* **Passwords stay out of the log**:
  [patches/hide-passwords.patch](patches/hide-passwords.patch).

The last three come from [esp32-to-uart](https://github.com/mithro/esp32-to-uart/blob/main/firmware/README.md),
where they are explained and tested.

`/cm` takes commands without a `Referer` (`SetOption128 1`), as gdoc2netcfg and similar
tools send them. Set a `WebPassword`: it is what keeps others out.

## Build

```
uv run firmware/build.py
```

This fetches Tasmota at the release pinned in `build.py`, applies the patches and
settings, builds with pioarduino (the PlatformIO fork that Tasmota uses) and puts the
images in `firmware/dist/`. The branch `firmware-0.1.0` holds built ones of 0.1.0, which has no
pin set for a sender.

## Write it to a SuperMini

This replaces everything on the board:

```
uvx esptool --chip esp32c3 --port /dev/ttyACM0 write-flash --erase-all 0 firmware/dist/tasmota32c3-ir.factory.bin
```

If the board isn't found, hold **BOOT** while you plug it in.

## Update a board that has settings

Later versions can go on over Wi-Fi, with `tasmota32c3-ir.bin` on the web page's
*Firmware Upgrade*. That keeps the settings. `Status 2` shows the version:
`16.1.0(ir-0.2.0)` is this firmware's 0.2.0 on Tasmota 16.1.0.

**The pins are settings too.** The firmware's own template is only used when there are no
settings yet, so a board that was set up with 0.1.0 still has nothing on GPIO3 after the update,
and doesn't know `IRsend`. Set the pin once, in the *Console* or over USB:

```
GPIO3 1056
```

The board restarts. `GPIO 250` then lists GPIO3 as `IRsend1` and GPIO4 as `IRrecv`. The
same command gives 0.1.0 its sender, without an update.

## Test

```
sudo apt install g++
uv run --no-project --with pytest pytest firmware/tests
```

The tests compile Tasmota's infrared driver, with the patch, for the PC. A remote's
pulses go through a model of the receiver into the driver's own interrupt handler, with
Tasmota's main loop running beside it. The recordings are the ones that
[IRremoteESP8266](https://github.com/crankyoldgit/IRremoteESP8266)'s users sent in, read from its tests in the
Tasmota checkout. Of 135, three don't come out as expected: two are poor
recordings that need `SetOption44 40`, and one remote a little off the NEC standard is reported
as `NEC_LIKE`.

`IRsend` is tested the other way: a reported code goes into the command, and what it would
send is played to the receiver. The template's pin numbers are checked against Tasmota's own
list.

What they don't cover: the Wi-Fi, how the real receiver and pin behave with each remote, and
the sender's 38 kHz and its LED.
