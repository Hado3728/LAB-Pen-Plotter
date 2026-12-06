#pragma once
// Stage 3a: the job file. /job.bin on LittleFS, 4 bytes per record, little-endian:
//   uint16 x, uint16 y in 1/50 mm from the sheet's top-left. x bit 15 set = pen down (draw), clear = travel.
//   x == 0xFFFF marks the start of a page (every page, including the first); y bit 0 = align to ruled lines.
#include <LittleFS.h>
#include "motion.h"

struct Rec { uint16_t x, y; };
static File jf;
static int32_t nRec, nextIdx, pageAt[100];
static int pages, page;
static float lineShift;

static bool loadJob() {
  jf.close(); jf = LittleFS.open("/job.bin", "r"); pages = 0;
  if (!jf) return false;
  nRec = jf.size() / 4; Rec r;
  for (int32_t i = 0; i < nRec && jf.read((uint8_t *)&r, 4) == 4; i++) if (r.x == 0xFFFF && pages < 100) pageAt[pages++] = i;
  return pages > 0;
}
static bool readRec(int32_t i, Rec &r) { return jf.seek(i * 4) && jf.read((uint8_t *)&r, 4) == 4; }
static int32_t pageEnd(int p) { return p + 1 < pages ? pageAt[p + 1] : nRec; }

// Keep the motion queue topped up. Returns 0 = feeding, 1 = page finished, 2 = job finished, 3 = paused at a pen-up.
static int feed(bool pauseAtPenUp) {
  Rec r;
  while (uxQueueSpacesAvailable(mq) && nextIdx < nRec && readRec(nextIdx, r)) {
    if (r.x == 0xFFFF) { if (nextIdx != pageAt[page]) return 1; nextIdx++; continue; }
    bool down = r.x & 0x8000;
    if (pauseAtPenUp && !down) return 3;
    queueMove(ORIGIN_X + (r.x & 0x7FFF) / 50.f, ORIGIN_Y + r.y / 50.f + lineShift, down, nextIdx++);
  }
  return nextIdx >= nRec ? 2 : 0;
}
