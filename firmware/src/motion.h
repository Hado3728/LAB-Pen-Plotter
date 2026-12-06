#pragma once
// Stage 2: CoreXY motion. A planner task (1 ms) runs trapezoid speed profiles with junction-deviation
// cornering and sets position targets; a 40 kHz timer ISR steps both motors toward those targets.
#include <Arduino.h>
#include <TMCStepper.h>
#include <ESP32Servo.h>
#include "config.h"

struct Cmd { float x, y; uint8_t pen; int32_t idx; };      // idx = job record (-1 = not from the job)
static TMC2209Stepper drv[2] = {{&Serial1, 0.11f, 0}, {&Serial1, 0.11f, 1}};
static Servo pen;
static QueueHandle_t mq;
static volatile int32_t posA, posB, tgtA, tgtB, rateA, rateB, doneIdx = -1;
static volatile uint32_t nQueued, nDone;
static float curX, curY;
static int penNow = -1;
static bool homed;

static void IRAM_ATTR tick(volatile int32_t &pos, int32_t tgt, int32_t rate, int32_t &acc, int8_t &dir, int sp, int dp) {
  if (pos == tgt) return;
  int8_t want = tgt > pos ? 1 : -1;
  if (want != dir) { REG_WRITE(want > 0 ? GPIO_OUT_W1TS_REG : GPIO_OUT_W1TC_REG, 1UL << dp); dir = want; return; }
  if ((acc += rate) < 65536) return;
  acc -= 65536; REG_WRITE(GPIO_OUT_W1TS_REG, 1UL << sp); pos += dir;
}
static void IRAM_ATTR stepIsr() {
  static int32_t accA, accB; static int8_t dA, dB;
  REG_WRITE(GPIO_OUT_W1TC_REG, (1UL << STEP_A) | (1UL << STEP_B));   // end previous pulse (25 us wide)
  tick(posA, tgtA, rateA, accA, dA, STEP_A, DIR_A);
  tick(posB, tgtB, rateB, accB, dB, STEP_B, DIR_B);
}

static int32_t rateFor(int32_t d) { return constrain(llabs((int64_t)d) * 65536 * 11 / 10 / TICKS_PER_MS, 2000LL, 65536LL); }
static void setTarget(float x, float y) {                    // CoreXY: A = X + Y, B = X - Y
  int32_t a = lroundf((x + y) * SPMM * DIR_A_SIGN), b = lroundf((x - y) * SPMM * DIR_B_SIGN);
  rateA = rateFor(a - posA); rateB = rateFor(b - posB); tgtA = a; tgtB = b;
}
static void setPos(float x, float y) {
  curX = x; curY = y; posA = tgtA = lroundf((x + y) * SPMM * DIR_A_SIGN); posB = tgtB = lroundf((x - y) * SPMM * DIR_B_SIGN);
}
static void posXY(float &x, float &y) {
  float a = posA / (SPMM * DIR_A_SIGN), b = posB / (SPMM * DIR_B_SIGN); x = (a + b) / 2; y = (a - b) / 2;
}
static void penSet(int down) {
  if (down != penNow) { pen.write(down ? PEN_DOWN : PEN_UP); vTaskDelay(PEN_MS); penNow = down; }
}
static float speedOf(const Cmd &c) { return c.pen ? DRAW_SPEED : TRAVEL_SPEED; }

static void motionTask(void *) {
  Cmd c, n; float v = 0;
  for (;;) {
    xQueueReceive(mq, &c, portMAX_DELAY);
    if (c.pen != penNow) { v = 0; penSet(c.pen); }
    float dx = c.x - curX, dy = c.y - curY, L = hypotf(dx, dy), vmax = speedOf(c), vend = 0;
    if (L > 0.001f) {
      float ux = dx / L, uy = dy / L;
      if (xQueuePeek(mq, &n, 0) == pdTRUE && n.pen == c.pen) {            // corner speed for the next segment
        float nx = n.x - c.x, ny = n.y - c.y, nl = hypotf(nx, ny);
        if (nl > 0.001f) {
          float cosT = -(ux * nx + uy * ny) / nl, sh = sqrtf(max(0.f, 0.5f * (1 - cosT)));
          vend = cosT > 0.999f ? 0 : sqrtf(ACCEL * JUNCTION_DEV * sh / max(1e-3f, 1 - sh));
          vend = min({vend, vmax, speedOf(n), sqrtf(2 * ACCEL * nl)});
        } else vend = v;
      }
      float s = 0; TickType_t t = xTaskGetTickCount();
      while (s < L) {
        v = min({v + ACCEL * 0.001f, vmax, sqrtf(vend * vend + 2 * ACCEL * (L - s))});
        s = min(L, s + max(v, MIN_SPEED) * 0.001f);
        setTarget(curX + ux * s, curY + uy * s);
        vTaskDelayUntil(&t, 1);
      }
      curX = c.x; curY = c.y; v = min(v, vend);
    }
    if (c.idx >= 0) doneIdx = c.idx;
    nDone++;
  }
}

static bool idle() { return nDone == nQueued; }
static void waitIdle() { while (!idle()) delay(1); }
static void queueMove(float x, float y, bool down, int32_t idx) {
  if (homed) { x = constrain(x, 0.f, X_MAX); y = constrain(y, 0.f, Y_MAX); }
  Cmd c{x, y, (uint8_t)down, idx}; nQueued++; xQueueSend(mq, &c, portMAX_DELAY);
}
static void stopMotion() { nQueued -= uxQueueMessagesWaiting(mq); xQueueReset(mq); waitIdle(); }

static void initDrivers() {                                    // drivers only answer with 12 V present
  for (auto &d : drv) { d.begin(); d.I_scale_analog(false); d.toff(4); d.rms_current(MOTOR_MA);
                        d.microsteps(MICROSTEPS); d.pwm_autoscale(true); d.en_spreadCycle(false); }
}
static void checkDrivers() {                                   // a 12 V dip resets them: re-send settings
  for (auto &d : drv) if (d.GSTAT() & 1) { initDrivers(); d.GSTAT(0b111); homed = false; }
}

static bool seek(int pin, float ux, float uy) {                // fast then slow approach to a switch
  for (float sp : {HOME_FAST, HOME_SLOW}) {
    float x = curX, y = curY; TickType_t t = xTaskGetTickCount();
    for (int ms = 0; digitalRead(pin); ms++) {
      if (ms > 30000) return false;
      x += ux * sp * 0.001f; y += uy * sp * 0.001f; setTarget(x, y); vTaskDelayUntil(&t, 1);
    }
    tgtA = posA; tgtB = posB; posXY(curX, curY);
    queueMove(curX - ux * HOME_BACKOFF, curY - uy * HOME_BACKOFF, 0, -1); waitIdle();
  }
  return true;
}
static bool home() {
  waitIdle(); digitalWrite(DRV_EN, LOW); penSet(0); homed = false; setPos(0, 0);
  if (!seek(END_Y, 0, -1) || !seek(END_X, -1, 0)) return false;
  setPos(X_HOME + HOME_BACKOFF, Y_HOME + HOME_BACKOFF);
  return homed = true;
}

static void motionBegin() {
  for (int p : {STEP_A, DIR_A, STEP_B, DIR_B, DRV_EN}) pinMode(p, OUTPUT);
  digitalWrite(DRV_EN, HIGH);                                   // motors off until homing
  Serial1.begin(115200, SERIAL_8N1, TMC_RX, TMC_TX); initDrivers();
  pen.attach(SERVO_PIN, 500, 2400); penSet(0);
  mq = xQueueCreate(64, sizeof(Cmd));
  xTaskCreatePinnedToCore(motionTask, "motion", 4096, nullptr, 5, nullptr, 1);
  hw_timer_t *t = timerBegin(0, 80, true);                      // 1 MHz
  timerAttachInterrupt(t, stepIsr, true); timerAlarmWrite(t, 1000 / TICKS_PER_MS, true); timerAlarmEnable(t);
}
