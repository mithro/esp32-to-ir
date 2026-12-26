# Firmware images, 0.1.0

Built on 26 Dec 2026, for an ESP32-C3 SuperMini with 4 MB of flash. Tested on one
board on 26 Dec 2026: it read two buttons of an NEC remote over USB.

| File | Written at | |
|---|---|---|
| `tasmota32c3-ir.factory.bin` | 0 | the whole flash. **Clears the settings** |
| `tasmota32c3-ir.bin` | 0xe0000 | the firmware alone, or for the *Firmware Upgrade* page. Keeps the settings |

These images are GPL-3.0, because they contain Tasmota. Their source is this
repository at commit 772b32d and the Tasmota release that its
`firmware/build.py` names (v16.1.0).
