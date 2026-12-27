# esp32-to-ir

An ESP32-C3 SuperMini running Tasmota, which reads infrared remote controls through an
1838 receiver board or a receiver on a 3.5 mm plug, and sends their codes. A sibling of
[mithro/esp32-to-uart](https://github.com/mithro/esp32-to-uart); follow its layout and conventions unless there is a reason not to.

## Rules

- **This repository is public.** No Wi-Fi names, passwords, host names, addresses,
  MAC addresses, serial numbers or photo location data, in files or in history.
  Examples use the documentation ranges (192.0.2.0/24, 198.51.100.0/24).
  Your own settings go in `config/<name>.txt`, which git ignores.
- Tasmota does the work. Add settings in `firmware/overlay/`, and a patch only for a fault.
- `usb-console.patch`, `save-before-restart.patch` and `hide-passwords.patch` are
  esp32-to-uart's. Change them there first.
- Say what has been tested on hardware and what hasn't.
- Own files are Apache 2.0. Don't copy Tasmota or IRremoteESP8266 code into them.
- No product photos of boards: `scripts/` draws them. Drawings must regenerate
  byte-identically; CI checks.
- Drawings hold no explanations. Those go in the docs.

## Git

- Small, logical commits, with messages in the "Area: what changed" style.

## Tooling

- Python via `uv` only. Scratch files go in `tmp/` (ignored).
- Dates in file names are ISO 8601 (YYYY-MM-DD).
