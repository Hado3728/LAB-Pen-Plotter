#pragma once
// Stage 5: light bar, button ring, button, and the IR sensors (paper present via LM2901 + ruled-line finder).
#include <Adafruit_NeoPixel.h>
#include "motion.h"

static Adafruit_NeoPixel bar(BAR_LEDS, LED_BAR_PIN), ring(BTN_LEDS, LED_BTN_PIN);

static void uiBegin() {
  pinMode(IR_EN, OUTPUT);
  for (int p : {END_X, END_Y, BTN, PAPER_L, PAPER_R}) pinMode(p, INPUT);   // external 10k pull-ups
  bar.begin(); ring.begin(); analogReadResolution(12);
}
static int irRead(int pin) {                                   // reflection only: IR on minus IR off
  digitalWrite(IR_EN, 0); delayMicroseconds(300); int dark = analogRead(pin);
  digitalWrite(IR_EN, 1); delayMicroseconds(300); int lit = analogRead(pin);
  digitalWrite(IR_EN, 0); return dark - lit;                  // higher = whiter
}
// The LM2901 compares each bed sensor with the trimpot threshold. The IR LEDs must be on for a reading.
static bool paperPresent() {
  digitalWrite(IR_EN, 1); delayMicroseconds(300);
  bool p = digitalRead(PAPER_L) && digitalRead(PAPER_R);
  digitalWrite(IR_EN, 0); return p;
}

// Scan the left margin with the line sensor, find the first ruled line, return how far it is from where
// the app expects it (FIRST_LINE_Y). The whole page is then shifted by that amount.
static float findLineShift() {
  static int v[200]; int n = min(200, (int)(SCAN_LEN / 0.5f)), top = 0;
  for (int i = 0; i < n; i++) {
    queueMove(ORIGIN_X + SCAN_X - SENSOR_DX, ORIGIN_Y + i * 0.5f - SENSOR_DY, 0, -1); waitIdle();
    v[i] = irRead(SENSE_LINE); top = max(top, v[i]);
  }
  for (int i = 0; i < n; i++) if (v[i] < top * LINE_FRAC) {   // first dark band: walk to its darkest point
    while (i + 1 < n && v[i + 1] <= v[i]) i++;
    float shift = i * 0.5f - FIRST_LINE_Y;
    return fabsf(shift) <= MAX_LINE_SHIFT ? shift : 0;
  }
  return 0;
}

static int buttonEvent() {                                     // 0 none, 1 short press, 2 long press (1.5 s)
  static uint32_t down; static bool longDone;
  bool pressed = !digitalRead(BTN);
  if (pressed && !down) { down = millis() | 1; longDone = false; }
  if (pressed && !longDone && millis() - down > 1500) { longDone = true; return 2; }
  if (!pressed && down) { bool shortPress = !longDone && millis() - down > 30; down = 0; return shortPress; }
  return 0;
}

static void showLeds(State s, float frac) {
  bool blink = millis() / 500 % 2;
  uint32_t G = bar.Color(0, 120, 25), A = bar.Color(120, 60, 0), R = bar.Color(140, 0, 0), W = bar.Color(10, 10, 10);
  bar.clear(); ring.fill(W);
  if (s == RUNNING || s == PAUSED)                              // progress bar, last LED fades in
    for (int i = 0; i < BAR_LEDS; i++) {
      float f = constrain(frac * BAR_LEDS - i, 0.f, 1.f); uint32_t c = s == RUNNING ? G : A;
      bar.setPixelColor(i, bar.Color(((c >> 16) & 255) * f, ((c >> 8) & 255) * f, (c & 255) * f));
    }
  else if (s == FLIP) { if (blink) bar.fill(G); }
  else if (s == RESUME) { if (blink) bar.fill(A); }
  else if (s == NOPAPER || s == ERROR) { if (blink) bar.fill(R); }
  else bar.fill(W);
  if ((s == FLIP || s == RESUME || s == NOPAPER) && blink) ring.fill(ring.Color(0, 40, 140));   // "press me"
  bar.show(); ring.show();
}
