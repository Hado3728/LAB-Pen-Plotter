// Host test of job.h + resume.h: page breaks, pause at pen-up, resume stroke rewind.
#include "job.h"
#include "resume.h"
HardwareSerial Serial, Serial1; TwoWire Wire;
void pinMode(int,int){} void digitalWrite(int,int){} int digitalRead(int){return 1;} int analogRead(int){return 0;}
void delayMicroseconds(unsigned){} void analogReadResolution(int){} void delay(uint32_t){} uint32_t millis(){return 0;}
void simTick1ms(){ for (int i = 0; i < TICKS_PER_MS; i++) stepIsr(); }
static void rec(uint16_t x, uint16_t y) { uint8_t b[4]; memcpy(b, &x, 2); memcpy(b + 2, &y, 2); simDisk().insert(simDisk().end(), b, b + 4); }
static void drain() { try { motionTask(nullptr); } catch (QueueEmpty&) {} }
int main() {
  // page 1: two strokes; page 2 (align flag): one stroke
  rec(0xFFFF, 0);                                          // 0 page 1
  rec(500, 500); rec(0x8000 | 1000, 500); rec(0x8000 | 1000, 1000);   // 1 travel, 2-3 draw
  rec(2000, 500); rec(0x8000 | 2500, 500);                 // 4 travel, 5 draw
  rec(0xFFFF, 1);                                          // 6 page 2, align to lines
  rec(600, 600); rec(0x8000 | 900, 600);                   // 7 travel, 8 draw
  mq = xQueueCreate(64, sizeof(Cmd)); homed = true; setPos(0, 0);
  bool lj = loadJob(); Rec pr; readRec(pageAt[1], pr);
  printf("loadJob %d  records %d  pages %d  pageAt {%d,%d}  page2 align flag=%d\n", lj, (int)nRec, pages, (int)pageAt[0], (int)pageAt[1], pr.y & 1);
  page = 0; nextIdx = 0;
  int r = feed(false); printf("feed page 1 -> %d (want 1 = page done), nextIdx %d (want 6), queued %u\n", r, (int)nextIdx, nQueued);
  drain(); printf("after drawing: doneIdx %d (want 5)  pen at (%.1f, %.1f) want (%.1f, %.1f)\n", (int)doneIdx, curX, curY, ORIGIN_X + 50.f, ORIGIN_Y + 10.f);
  page = 1; r = feed(false); printf("feed page 2 -> %d (want 2 = job done), nextIdx %d (want 9)\n", r, (int)nextIdx);
  drain();
  nextIdx = 2; page = 0; r = feed(true); printf("pause from mid-stroke -> %d (want 3), stopped at %d (want 4: next travel)\n", r, (int)nextIdx);
  for (int i : {0, 1, 2, 3, 4, 5, 7, 8}) printf("  strokeStart(%d) = %d\n", i, (int)strokeStart(i));
  Saved s{MAGIC, 3, 0, RUNNING, 0}; s.sum = sumOf(s); Saved t = s; t.idx = 4;
  printf("checksum detects change: %d\n", sumOf(t) != t.sum);
}
