#pragma once
// Stage 4: power-cut resume. A checkpoint (last finished job record, page, state) goes to the I2C FRAM
// every 50 ms while a job runs. FRAM writes are instant and never wear out, so a cut loses nothing.
#include <Wire.h>
#include "job.h"

struct Saved { uint32_t magic; int32_t idx; int16_t page, state; uint32_t sum; };
constexpr uint32_t MAGIC = 0x4C525031;                       // "LRP1"
static Saved saved;

static uint32_t sumOf(const Saved &s) { return s.magic ^ (uint32_t)s.idx * 2654435761u ^ ((uint32_t)s.page << 16 | (uint16_t)s.state) ^ 0x5A5A5A5A; }
static void save(int32_t idx, int pg, int state) {
  Saved s{MAGIC, idx, (int16_t)pg, (int16_t)state, 0}; s.sum = sumOf(s);
  Wire.beginTransmission(0x50); Wire.write(0); Wire.write((const uint8_t *)&s, sizeof s); Wire.endTransmission();
}
static bool loadSaved() {
  Wire.beginTransmission(0x50); Wire.write(0);
  if (Wire.endTransmission(false) || Wire.requestFrom(0x50, (int)sizeof saved) != sizeof saved) return false;
  Wire.readBytes((uint8_t *)&saved, sizeof saved);
  return saved.magic == MAGIC && saved.sum == sumOf(saved);
}
// Restart from the beginning of the interrupted stroke: walk back to its pen-up travel record (or page start).
static int32_t strokeStart(int32_t i) {
  Rec r;
  while (i > 0 && readRec(i, r) && (r.x & 0x8000) && r.x != 0xFFFF) i--;
  return i;
}
