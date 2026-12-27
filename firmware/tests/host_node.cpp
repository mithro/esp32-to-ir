// Tasmota's own infrared driver, with this repository's patches and settings, on a PC.
// SPDX-License-Identifier: Apache-2.0
//
// A remote's marks and spaces go through a model of the receiver module into the real
// interrupt handler, with the main loop running beside it. What the driver would publish
// is printed, one JSON message per line.
//
// Reads lines from stdin:
//   set tolerance|unknown|raw|loop_ms|publish_ms|stretch_us|jitter_us N
//   raw N N N ...         marks and spaces in us, starting with a mark
//   wait_ms N
//   send PROTOCOL BITS HEX REPEATS     made by the library's own sender
//   irsend JSON                        the same, from Tasmota's IRsend command
//   ac JSON                            and from its IRHVAC command
#include <Arduino.h>
#include <iostream>
#include <sstream>
#include <vector>

#define USE_IR_REMOTE_FULL
#define IR_SEND_INVERTED false
#define IR_SEND_USE_MODULATION false            // the receiver takes the carrier out again
#include "i18n_ir.h"                            // the D_ names, cut out of Tasmota's own headers by the test
#include "overlay_ir.h"                         // IR_ settings from overlay/user_config_override.h
#include "JsonGenerator.h"
#include "JsonParser.h"
#include "ext_printf.h"
#define IR_RCV_TOLERANCE 25

// --- the clock, the pin and the timer ---
EspClass ESP;
int GPIO, pin_mode_seen;
static uint64_t now_us = 1000000;
static void (*pin_isr)(), (*timer_isr)();
static uint64_t timer_base, alarm_at;
static bool alarm_on;
struct Edge { uint64_t at; };
static std::vector<Edge> edges;                 // still to come
static size_t next_edge;
static bool recording;                          // the sender is at work: note its edges
static uint64_t sent_us;
static int sent_level;
static std::vector<uint32_t> sent;

static void advance(uint64_t us) {
  uint64_t end = now_us + us;
  for (;;) {
    uint64_t e = next_edge < edges.size() ? edges[next_edge].at : UINT64_MAX;
    uint64_t t = alarm_on ? alarm_at : UINT64_MAX;
    uint64_t at = std::min(e, t);
    if (at > end) break;
    now_us = std::max(now_us, at);
    if (t <= e) { alarm_on = false; if (timer_isr) timer_isr(); }
    else { next_edge++; if (pin_isr) pin_isr(); }
  }
  now_us = end;
}
uint32_t micros() { return (uint32_t)now_us; }
uint32_t millis() { return (uint32_t)(now_us / 1000); }
int64_t esp_timer_get_time() { return now_us; }
void esp_rom_delay_us(uint32_t us) { if (recording) sent_us += us; }
void delayMicroseconds(uint32_t us) { esp_rom_delay_us(us); }
void delay(uint32_t ms) { esp_rom_delay_us(ms * 1000); }
void pinMode(uint8_t, uint8_t mode) { pin_mode_seen = mode; }
void attachInterrupt(uint8_t, void (*isr)(), int) { pin_isr = isr; }
void detachInterrupt(uint8_t) { pin_isr = nullptr; }
hw_timer_t the_timer;
hw_timer_t *timerBegin(uint32_t hz) { assert(hz == 1000000); return &the_timer; }
void timerEnd(hw_timer_t *) {}
void timerWrite(hw_timer_t *, uint64_t v) { timer_base = now_us - v; }
void timerAlarm(hw_timer_t *, uint64_t at, bool, uint64_t) { alarm_at = timer_base + at; alarm_on = true; }
void timerAttachInterrupt(hw_timer_t *, void (*isr)()) { timer_isr = isr; }
void timerDetachInterrupt(hw_timer_t *) { timer_isr = nullptr; }
void gpio_intr_enable(gpio_num_t) {}
void gpio_intr_disable(gpio_num_t) {}
void gpio_ll_set_level(int *, uint32_t, uint32_t level) {
  if (!recording || (int)level == sent_level) return;
  if (!sent_us && !sent.empty()) {               // no time in between: one longer mark or space, as in RC5 and RC6
    sent_us = sent.back();
    sent.pop_back();
    sent_level = level;
    return;
  }
  sent.push_back((uint32_t)sent_us);
  sent_us = 0;
  sent_level = level;
}

// --- what the driver uses of Tasmota ---
enum { GPIO_IRSEND, GPIO_IRRECV, GPIO_ANY = -1, MAX_IRSEND = 16 };
enum { P_IR_UNKNOW_THRESHOLD, P_IR_TOLERANCE };
enum { LOG_LEVEL_INFO, LOG_LEVEL_DEBUG, RESULT_OR_TELE };
enum { FUNC_PRE_INIT, FUNC_LOOP, FUNC_EVERY_50_MSECOND, FUNC_COMMAND, FUNC_ACTIVE };
struct TSettings {
  struct { bool ir_receive_decimal; } flag;
  struct { bool receive_raw; } flag3;
  struct { bool mqtt_disable_publish; } flag6;
  uint8_t param[2];
} the_settings, *Settings = &the_settings;
struct { char *data; uint32_t data_len; uint32_t index; } XdrvMailbox;
static String response;
static uint32_t publish_ms;
// Tasmota's printf reads its arguments off the ESP32's stack, so the two formats the driver uses are done here
char *ext_vsnprintf_malloc_P(const char *fmt, va_list va) {
  std::string out;
  for (; *fmt; fmt++) {
    if (*fmt != '%') { out += *fmt; continue; }
    std::string spec = "%";
    while (!isalpha(*++fmt)) spec += *fmt;
    char b[1500];
    if (spec == "%0_" && *fmt == 'X') snprintf(b, sizeof b, "%llX", *va_arg(va, unsigned long long *));
    else if (spec == "%-1_" && *fmt == 'f') snprintf(b, sizeof b, "%g", std::round(*va_arg(va, float *) * 10) / 10);
    else {
      spec += *fmt;
      if (*fmt == 's') snprintf(b, sizeof b, spec.c_str(), va_arg(va, char *));
      else if (strchr("duXc", *fmt) && spec.find('_') == std::string::npos) snprintf(b, sizeof b, spec.c_str(), va_arg(va, int));
      else { std::cerr << "format " << spec << "\n"; abort(); }
    }
    out += b;
  }
  return strdup(out.c_str());
}
int32_t ext_snprintf_P(char *buf, size_t len, const char *fmt, ...) {
  va_list va; va_start(va, fmt);
  char *s = ext_vsnprintf_malloc_P(fmt, va);
  va_end(va);
  int n = snprintf(buf, len, "%s", s);
  free(s);
  return n;
}
char *ext_snprintf_malloc_P(const char *fmt, ...) { va_list va; va_start(va, fmt); char *s = ext_vsnprintf_malloc_P(fmt, va); va_end(va); return s; }
static void respond(const char *fmt, va_list va) { char *s = ext_vsnprintf_malloc_P(fmt, va); response += s; free(s); }
void Response_P(const char *fmt, ...) { response = ""; va_list va; va_start(va, fmt); respond(fmt, va); va_end(va); }
void ResponseAppend_P(const char *fmt, ...) { va_list va; va_start(va, fmt); respond(fmt, va); va_end(va); }
void ResponseJsonEndEnd() { response += "}}"; }
size_t ResponseLength() { return response.length(); }
size_t ResponseSize() { return 4096; }
void ResponseCmndChar(const char *s) { std::cerr << s << "\n"; }
void ResponseCmndChar_P(const char *s) { std::cerr << s << "\n"; }
void ResponseCmndDone() {}
void MqttPublishPrefixTopicRulesProcess_P(int, const char *) { std::cout << response << std::endl; advance(publish_ms * 1000ull); }
void XdrvRulesProcess(bool) {}
template <class... A> void AddLog(int, const char *, A...) {}
// The two pins of the firmware's template: test_pins.py checks that it has them there
int Pin(int what, int index = 0) { return index > 0 ? -1 : what == GPIO_IRRECV ? 4 : 3; }
bool PinUsed(int what, int index = 0) { return Pin(what, index) >= 0; }
bool DecodeCommand(const char *, void (*const *)(void)) { return false; }
int32_t HexToBytes(const char *hex, uint8_t *out, size_t len) {
  if (strlen(hex) != 2 * len) return -1;
  for (size_t i = 0; i < len; i++) { unsigned v; if (sscanf(hex + 2 * i, "%2x", &v) != 1) return -1; out[i] = v; }
  return len;
}
void CmndIrHvac();
void CmndIrSend();
uint32_t IrRemoteCmndIrSendJson();
uint32_t IrRemoteCmndIrHvacJson();
void IrRemoteCmndResponse(uint32_t error);
uint16_t parsqeFreq(char *str);
uint32_t IrRemoteSendRawStandard(char **pp, uint16_t freq, uint32_t count, uint32_t repeat, int32_t channel);
char *RemoveSpace(char *s) { char *o = s; for (char *p = s; *p; p++) if (!isspace(*p)) *o++ = *p; *o = 0; return s; }

#include "xdrv_05_irremote_full.ino"             // the patched driver itself

// --- the test's side ---
static uint32_t loop_ms = 10, stretch_us = 0, jitter_us = 0, seed = 1;
static void main_loop(uint64_t us) {
  uint64_t end = now_us + us;
  while (now_us < end) {
#ifdef IR_RCV_IN_LOOP
    Xdrv05(FUNC_LOOP);
#else
    Xdrv05(FUNC_EVERY_50_MSECOND);
#endif
    advance(loop_ms * 1000);
  }
}
static int32_t noise() {                         // the same every time
  seed = seed * 1103515245 + 12345;
  return jitter_us ? (int32_t)((seed >> 16) % (2 * jitter_us + 1)) - (int32_t)jitter_us : 0;
}
// A receiver module turns its output off a little late, so marks come out longer than sent
static void play(const std::vector<uint32_t> &t) {
  uint64_t at = now_us + 1000;
  edges.clear(); next_edge = 0;
  for (size_t i = 0; i < t.size(); i += 2) {
    edges.push_back({at + noise()});
    edges.push_back({at + t[i] + stretch_us + noise()});
    at += t[i] + (i + 1 < t.size() ? t[i + 1] : 0);
  }
  main_loop(at - now_us + 1000);
}
static void play_sent() {
  recording = false;
  if (sent_level) sent.push_back((uint32_t)sent_us);
  if (!sent.empty()) sent.erase(sent.begin());   // up to the first mark
  if (sent.empty()) { std::cerr << "nothing was sent\n"; exit(2); }
  play(sent);
}
static void record() { sent.clear(); sent_us = 0; sent_level = 0; recording = true; }

int main() {
  Settings->param[P_IR_UNKNOW_THRESHOLD] = 6;
  Settings->param[P_IR_TOLERANCE] = 25;
  Xdrv05(FUNC_PRE_INIT);
  std::cerr << "pullup " << (pin_mode_seen == INPUT_PULLUP) << "\n";
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd, a, b;
    in >> cmd;
    if (cmd == "set") {
      uint32_t v; in >> a >> v;
      if (a == "tolerance") { Settings->param[P_IR_TOLERANCE] = v; IrReceiveUpdateTolerance(); }
      else if (a == "unknown") { Settings->param[P_IR_UNKNOW_THRESHOLD] = v; IrReceiveUpdateThreshold(); }
      else if (a == "raw") Settings->flag3.receive_raw = v;
      else if (a == "loop_ms") loop_ms = v;
      else if (a == "publish_ms") publish_ms = v;
      else if (a == "stretch_us") stretch_us = v;
      else if (a == "jitter_us") jitter_us = v;
      else return 2;
    } else if (cmd == "raw") {
      std::vector<uint32_t> t; uint32_t v;
      while (in >> v) t.push_back(v);
      play(t);
    } else if (cmd == "wait_ms") {
      uint32_t v; in >> v; main_loop(v * 1000ull);
    } else if (cmd == "send") {
      uint32_t bits, repeats; in >> a >> bits >> b >> repeats;
      record();
      IRsend s(3, false, false); s.begin();
      s.send(strToDecodeType(a.c_str()), strtoull(b.c_str(), nullptr, 16), bits, repeats);
      play_sent();
    } else if (cmd == "irsend" || cmd == "ac") {
      std::string rest; std::getline(in, rest);
      std::vector<char> data(rest.begin(), rest.end()); data.push_back(0);
      XdrvMailbox.data = data.data(); XdrvMailbox.data_len = rest.size();
      record();
      uint32_t e = cmd == "ac" ? IrRemoteCmndIrHvacJson() : IrRemoteCmndIrSendJson();
      if (e != IE_NO_ERROR && e != IE_RESPONSE_PROVIDED) { std::cerr << cmd << " error " << e << "\n"; return 2; }
      play_sent();
    } else return 2;
  }
}
