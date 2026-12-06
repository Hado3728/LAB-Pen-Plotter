// Stage 1: bring-up console. Type commands in the serial monitor (115200).
//   a <steps> / b <steps>   move motor A or B (negative = reverse)
//   p <angle> | p u | p d   servo angle, or pen up/down
//   l <r> <g> <b>           all LEDs to a colour
//   i <mA>                  motor current
//   s                       status: drivers, switches, button, sensors
//   r                       re-send driver settings (after 12 V comes on late)
//   m                       motors off (stop holding)
#include <Arduino.h>
#include <TMCStepper.h>
#include <ESP32Servo.h>
#include <Adafruit_NeoPixel.h>
#include "config.h"

TMC2209Stepper drv[2] = {{&Serial1, 0.11f, 0}, {&Serial1, 0.11f, 1}};   // UART addresses 0 and 1
Servo pen;
Adafruit_NeoPixel bar(BAR_LEDS, LED_BAR_PIN), ring(BTN_LEDS, LED_BTN_PIN);

void step(int stepPin, int dirPin, long n) {                 // simple blocking test move
  digitalWrite(dirPin, n > 0); digitalWrite(DRV_EN, LOW);
  for (long i = 0; i < labs(n); i++) { digitalWrite(stepPin, 1); delayMicroseconds(4); digitalWrite(stepPin, 0); delayMicroseconds(400); }
}

int irRead(int pin) {                                         // reflection only: IR on minus IR off
  digitalWrite(IR_EN, 0); delayMicroseconds(300); int dark = analogRead(pin);
  digitalWrite(IR_EN, 1); delayMicroseconds(300); int lit = analogRead(pin);
  digitalWrite(IR_EN, 0); return dark - lit;                  // higher = more reflective (white paper)
}

void setLeds(int r, int g, int b) {
  for (auto *s : {&bar, &ring}) { s->fill(s->Color(r, g, b)); s->show(); }
}

void initDrivers() {                                          // drivers need 12 V present to answer
  for (auto &d : drv) { d.begin(); d.I_scale_analog(false); d.toff(4); d.rms_current(MOTOR_MA);
                        d.microsteps(MICROSTEPS); d.pwm_autoscale(true); d.en_spreadCycle(false); }
}

void setup() {
  Serial.begin(115200);
  for (int p : {STEP_A, DIR_A, STEP_B, DIR_B, DRV_EN, IR_EN}) pinMode(p, OUTPUT);
  for (int p : {END_X, END_Y, BTN, PAPER_L, PAPER_R}) pinMode(p, INPUT);        // external 10k pull-ups on the board
  digitalWrite(DRV_EN, HIGH);                                 // motors off until first move
  Serial1.begin(115200, SERIAL_8N1, TMC_RX, TMC_TX);
  initDrivers();                                              // current set by UART, not the pot
  pen.attach(SERVO_PIN, 500, 2400); pen.write(PEN_UP);
  bar.begin(); ring.begin(); setLeds(0, 40, 0);
  analogReadResolution(12);
  Serial.println("Stage 1 console ready. Commands: a b p l i s");
}

void loop() {
  if (!Serial.available()) return;
  String c = Serial.readStringUntil('\n'); c.trim();
  char cmd = c[0]; String arg = c.substring(1); arg.trim();
  if (cmd == 'a') step(STEP_A, DIR_A, arg.toInt());
  if (cmd == 'b') step(STEP_B, DIR_B, arg.toInt());
  if (cmd == 'p') pen.write(arg == "u" ? PEN_UP : arg == "d" ? PEN_DOWN : arg.toInt());
  if (cmd == 'i') for (auto &d : drv) d.rms_current(arg.toInt());
  if (cmd == 'l') { int r = 0, g = 0, b = 0; sscanf(arg.c_str(), "%d %d %d", &r, &g, &b); setLeds(r, g, b); }
  if (cmd == 'r') initDrivers();
  if (cmd == 'm') digitalWrite(DRV_EN, HIGH);
  if (cmd == 's') {
    for (int i = 0; i < 2; i++) Serial.printf("driver %d: %s, %d mA\n", i, drv[i].test_connection() ? "NO REPLY" : "ok", drv[i].rms_current());
    Serial.printf("endstop X %s  Y %s  button %s\n", digitalRead(END_X) ? "open" : "HIT",
                  digitalRead(END_Y) ? "open" : "HIT", digitalRead(BTN) ? "up" : "PRESSED");
    Serial.printf("IR line %d  bed L %d  bed R %d\n", irRead(SENSE_LINE), irRead(SENSE_BED_L), irRead(SENSE_BED_R));
    digitalWrite(IR_EN, 1); delayMicroseconds(300);              // comparator flags need the IR on
    Serial.printf("paper flags (LM2901): L %s  R %s  -> turn RV1 until paper = YES, no paper = no\n",
                  digitalRead(PAPER_L) ? "YES" : "no", digitalRead(PAPER_R) ? "YES" : "no");
    digitalWrite(IR_EN, 0);
  }
  Serial.println("> " + c);
}
