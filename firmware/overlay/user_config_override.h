/* user_config_override.h - ESP32-C3 SuperMini with an infrared receiver and sender
 * SPDX-License-Identifier: Apache-2.0
 * Copied into tasmota/ of the Tasmota checkout by firmware/build.py.
 *
 * Only settings that suit everyone belong here. Wi-Fi names, passwords and
 * addresses are set on the board: see config/example.txt. */
#ifndef _USER_CONFIG_OVERRIDE_H_
#define _USER_CONFIG_OVERRIDE_H_

#ifndef FIRMWARE_SAFEBOOT               // Tasmota's recovery image stays as it is
#ifndef USE_IR_REMOTE_FULL
#define USE_IR_REMOTE_FULL              // every remote protocol of IRremoteESP8266, air conditioners included
#endif
#define IR_FULL_RCV_SAVE_BUFFER true    // go on listening while the last code is decoded and sent. Needs patches/ir-receive.patch
#define IR_RCV_IN_LOOP                  // look for a finished code on every loop, not every 50 ms
#undef  APP_SLEEP
#define APP_SLEEP           10          // and loop at least every 10 ms, so that no repeat of a held button is cut off
#endif

#undef  PROJECT
#define PROJECT             "ir"
#undef  FRIENDLY_NAME
#define FRIENDLY_NAME       "Infrared receiver"
#undef  OTA_URL
#define OTA_URL             ""          // a stock tasmota32c3 image knows only three protocols
#undef  APP_TIMEZONE
#define APP_TIMEZONE        0           // UTC until it is set; 99 would be Tasmota's Amsterdam rules

#ifndef DISABLE_REFERER_CHK
#define DISABLE_REFERER_CHK             // SetOption128: commands over HTTP, as gdoc2netcfg sends them, without a Referer.
#endif                                  // Set a WebPassword: without one, anyone on the network can send them.

#undef  APP_DISABLE_POWERCYCLE
#define APP_DISABLE_POWERCYCLE true     // SetOption65: seven quick power cycles would forget all settings

// GPIO3 = IRsend, the sender's pin (1056), and GPIO4 = IRrecv, the receiver's signal pin (1088).
// The others are left as "User", so that any of them can be given a job on the web page. A board
// that already has its settings keeps the template in them: see firmware/README.md.
#undef  USER_TEMPLATE
#define USER_TEMPLATE "{\"NAME\":\"ESP32 to IR\",\"GPIO\":[1,1,1,1056,1088,1,1,1,1,1,1,0,0,0,0,0,0,0,1,1,1,1],\"FLAG\":0,\"BASE\":1}"
#undef  MODULE
#define MODULE              USER_MODULE

/* ---------- guardrails, as in esp32-to-433mhz and esp32-to-gps ----------
 * Changes that would remove the USB recovery path become build errors. */
#if defined(ESP32C3) && !defined(USE_USB_CDC_CONSOLE)
#error "esp32-to-ir: the USB console must stay enabled (board esp32c3, never esp32c3ser)."
#endif
#if defined(CONFIG_SECURE_BOOT) || defined(CONFIG_SECURE_FLASH_ENC_ENABLED) || defined(CONFIG_FLASH_ENCRYPTION_ENABLED)
#error "esp32-to-ir: secure boot and flash encryption must not be enabled."
#endif
#if defined(CONFIG_SECURE_DISABLE_ROM_DL_MODE) || defined(CONFIG_SECURE_UART_ROM_DL_MODE)
#error "esp32-to-ir: ROM download mode must stay reachable."
#endif

#endif  // _USER_CONFIG_OVERRIDE_H_
