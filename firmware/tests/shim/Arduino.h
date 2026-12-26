// Just enough of Arduino and the ESP32 for Tasmota's infrared driver to run on a PC,
// against a clock that the test moves on.
// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <strings.h>
#include <string>

#define ESP_ARDUINO_VERSION_VAL(a, b, c) (((a) << 16) | ((b) << 8) | (c))
#define ESP_ARDUINO_VERSION ESP_ARDUINO_VERSION_VAL(3, 3, 12)
#define ESP_ARDUINO_VERSION_MAJOR 3
#define SOC_TIMER_GROUP_TOTAL_TIMERS 2
#define IRAM_ATTR
#define PROGMEM
#define PSTR(s) (s)
#define PGM_P const char *
#define F(s) (s)
#define FPSTR(s) (s)
#define pgm_read_byte(p) (*(const uint8_t *)(p))
#define pgm_read_dword(p) (*(p))
#define strcasecmp_P strcasecmp
#define strcmp_P strcmp
#define strlen_P strlen
#define snprintf_P snprintf
#define ICACHE_RAM_ATTR
using std::isnan;
typedef bool boolean;
typedef const char __FlashStringHelper;

class String : public std::string {
 public:
  String() {}
  String(const char *s) : std::string(s ? s : "") {}
  String(const std::string &s) : std::string(s) {}
  explicit String(char c) : std::string(1, c) {}
  explicit String(int v) : std::string(std::to_string(v)) {}
  explicit String(unsigned v) : std::string(std::to_string(v)) {}
  explicit String(double v, int digits) { char b[40]; snprintf(b, sizeof b, "%.*f", digits, v); assign(b); }
  void remove(size_t at) { erase(at); }
  String substring(size_t from, size_t to = npos) const { return substr(from, to == npos ? npos : to - from); }
  void toLowerCase() { for (size_t i = 0; i < size(); i++) (*this)[i] = tolower((*this)[i]); }
  bool startsWith(const String &s) const { return !compare(0, s.size(), s); }
  char *begin() { return &(*this)[0]; }
  String &operator+=(const String &s) { append(s); return *this; }
  String &operator+=(const char *s) { append(s); return *this; }
  String &operator+=(char c) { push_back(c); return *this; }
  String &operator+=(int32_t v) { append(std::to_string(v)); return *this; }
  String &operator+=(uint32_t v) { append(std::to_string(v)); return *this; }
  bool equalsIgnoreCase(const String &s) const { return !strcasecmp(c_str(), s.c_str()); }
};

enum { LOW, HIGH, INPUT = 1, OUTPUT = 3, INPUT_PULLUP = 5, CHANGE = 3 };
extern int pin_mode_seen;
uint32_t micros();
uint32_t millis();
void delay(uint32_t ms);
void delayMicroseconds(uint32_t us);
void pinMode(uint8_t pin, uint8_t mode);
void attachInterrupt(uint8_t pin, void (*isr)(), int mode);
void detachInterrupt(uint8_t pin);

struct hw_timer_t {};
hw_timer_t *timerBegin(uint32_t hz);
void timerEnd(hw_timer_t *);
void timerWrite(hw_timer_t *, uint64_t v);
void timerAlarm(hw_timer_t *, uint64_t at, bool reload, uint64_t count);
void timerAttachInterrupt(hw_timer_t *, void (*isr)());
void timerDetachInterrupt(hw_timer_t *);
inline void timerStop(hw_timer_t *) {}
inline void timerStart(hw_timer_t *) {}

typedef int gpio_num_t;
void gpio_intr_enable(gpio_num_t);
void gpio_intr_disable(gpio_num_t);
typedef int portMUX_TYPE;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(m) (void)(m)
#define portEXIT_CRITICAL(m) (void)(m)
struct EspClass { void restart() { abort(); } };
extern EspClass ESP;
