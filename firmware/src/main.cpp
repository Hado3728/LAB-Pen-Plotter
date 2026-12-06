// Lab Record Plotter firmware: stages 2-5 glued together by one state machine.
// Button: short press = start / pause / resume / next page / confirm resume. Long press = cancel.
// Serial (115200) and http://192.168.4.1/cmd?do=... take the same commands, plus "go x y", "pen up|down".
#include "motion.h"
#include "job.h"
#include "net.h"
#include "resume.h"
#include "ui.h"

static State st = IDLE;
static String err;
static const char *NAMES[] = {"idle", "running", "paused", "flip", "nopaper", "resume", "error"};
bool jobActive() { return st != IDLE && st != ERROR && st != RESUME; }

static float progress() {
  if (st == FLIP) return 1;
  if (st != RUNNING && st != PAUSED) return 0;
  return constrain((doneIdx - pageAt[page]) / float(max<int32_t>(1, pageEnd(page) - pageAt[page])), 0.f, 1.f);
}
static void park(State next, int32_t idx) {                    // pen up to the dock, remember where we are
  waitIdle(); penSet(0);
  if (homed) { queueMove(DOCK_X, DOCK_Y, 0, -1); waitIdle(); }
  st = next; save(idx, page, next);
}
static void startPage() {                                     // paper check, home if needed, line alignment
  if (!paperPresent()) { st = NOPAPER; return; }
  if (!homed && !home()) { st = ERROR; err = "homing failed: check endstops"; return; }
  Rec r; readRec(pageAt[page], r);
  lineShift = (r.y & 1) ? findLineShift() : 0;
  st = RUNNING;
}
static void resumeJob() {
  page = saved.page;
  if (!home()) { st = ERROR; err = "homing failed: check endstops"; return; }
  if (saved.state == FLIP) { nextIdx = saved.idx; park(FLIP, nextIdx); }
  else { nextIdx = strokeStart(max(0, (int)saved.idx)); startPage(); }
}

String command(String c) {
  c.trim(); c.toLowerCase();
  if (c == "start" && st == IDLE && loadJob()) { page = 0; nextIdx = 0; doneIdx = -1; startPage(); }
  else if (c == "pause" && st == RUNNING) st = PAUSED;        // feeder stops at the next pen-up
  else if (c == "resume" && st == PAUSED) st = RUNNING;
  else if (c == "next" && st == FLIP) { page++; startPage(); }
  else if (c == "next" && st == NOPAPER) startPage();
  else if (c == "next" && st == RESUME) resumeJob();
  else if (c == "cancel") { stopMotion(); park(IDLE, -1); err = ""; }
  else if (c == "uploaded" && !jobActive()) { st = loadJob() ? IDLE : ERROR; err = st ? "bad job file" : ""; save(-1, 0, IDLE); }
  else if (c == "home" && !jobActive()) { if (!home()) { st = ERROR; err = "homing failed: check endstops"; } }
  else if (c == "off" && !jobActive()) { waitIdle(); digitalWrite(DRV_EN, HIGH); homed = false; }
  else if (c.startsWith("go ") && homed && !jobActive()) { float x, y; sscanf(c.c_str() + 3, "%f %f", &x, &y); queueMove(x, y, 0, -1); }
  else if (c.startsWith("pen ") && !jobActive()) penSet(c == "pen down");
  char b[220];
  snprintf(b, sizeof b, "{\"state\":\"%s\",\"page\":%d,\"pages\":%d,\"progress\":%.3f,\"homed\":%d,\"paper\":%d,\"error\":\"%s\"}",
           NAMES[st], page + 1, pages, progress(), homed, paperPresent(), err.c_str());
  return b;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(I2C_SDA, I2C_SCL, 400000);
  uiBegin(); motionBegin(); LittleFS.begin(true); netBegin();
  if (loadSaved() && saved.state != IDLE && loadJob()) st = RESUME;   // power was cut mid-job
}

void loop() {
  server.handleClient();
  if (Serial.available()) Serial.println(command(Serial.readStringUntil('\n')));
  int b = buttonEvent();
  if (b == 2) command("cancel");
  if (b == 1) command(st == IDLE ? "start" : st == RUNNING ? "pause" : st == PAUSED ? "resume" : "next");
  if (st == RUNNING || st == PAUSED) {
    int r = feed(st == PAUSED);
    if (r == 1 && idle()) park(FLIP, nextIdx);                 // page done: park, blink, wait for the flip
    if (r == 2 && idle()) park(IDLE, -1);                      // job done
    if (st == PAUSED && idle()) penSet(0);
  }
  static uint32_t tSave, tLed, tDrv;
  if ((st == RUNNING || st == PAUSED) && millis() - tSave > 50) { tSave = millis(); save(doneIdx, page, st); }
  if (millis() - tLed > 30) { tLed = millis(); showLeds(st, progress()); }
  if (!jobActive() && idle() && millis() - tDrv > 2000) { tDrv = millis(); checkDrivers(); }
}
