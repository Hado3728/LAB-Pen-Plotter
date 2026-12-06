// Host simulation of motion.h: runs the real planner + step ISR against a simulated clock.
// Build: g++ -std=gnu++17 -O2 -I<sim stubs> -I../src sim_motion.cpp
#include "motion.h"
HardwareSerial Serial, Serial1;
void pinMode(int,int){} void digitalWrite(int,int){} int digitalRead(int){return 1;} int analogRead(int){return 0;}
void delayMicroseconds(unsigned){} void analogReadResolution(int){} void delay(uint32_t){} uint32_t millis(){return 0;}
static std::vector<std::pair<int32_t,int32_t>> trace; static long maxStepsPerMs;
void simTick1ms() {
  int32_t a0 = posA, b0 = posB;
  for (int i = 0; i < TICKS_PER_MS; i++) stepIsr();
  maxStepsPerMs = std::max<long>(maxStepsPerMs, std::max(labs(posA - a0), labs(posB - b0)));
  trace.push_back({posA, posB});
}
static void run() { try { motionTask(nullptr); } catch (QueueEmpty&) {} for (int i = 0; i < 5; i++) simTick1ms(); }
static void report(const char* name, float ex, float ey, float vlimit) {
  float x, y; posXY(x, y);
  double vmax = 0, amax = 0, pvx = 0, pvy = 0;
  for (size_t i = 1; i < trace.size(); i++) {
    double ax = (trace[i].first / SPMM + trace[i].second / SPMM) / 2, ay = (trace[i].first / SPMM - trace[i].second / SPMM) / 2;
    double bx = (trace[i-1].first / SPMM + trace[i-1].second / SPMM) / 2, by = (trace[i-1].first / SPMM - trace[i-1].second / SPMM) / 2;
    double vx = (ax - bx) * 1000, vy = (ay - by) * 1000, v = hypot(vx, vy);
    vmax = std::max(vmax, v);
    if (i > 1) amax = std::max(amax, hypot(vx - pvx, vy - pvy) * 1000);
    pvx = vx; pvy = vy;
  }
  printf("%-28s end (%.3f, %.3f) want (%.3f, %.3f) err %.4f mm | %5.2f s | peak %.1f mm/s (limit %.0f) | max step rate %ld/ms (cap %d)\n",
         name, x, y, ex, ey, hypot(x - ex, y - ey), trace.size() / 1000.0, vmax, vlimit, maxStepsPerMs, TICKS_PER_MS);
  double a10 = 0; std::vector<double> vx, vy;                       // velocity over 10 ms windows
  for (size_t i = 10; i < trace.size(); i += 10) {
    auto X = [&](size_t k){ return (trace[k].first + trace[k].second) / (2 * SPMM); };
    auto Y = [&](size_t k){ return (trace[k].first - trace[k].second) / (2 * SPMM); };
    vx.push_back((X(i) - X(i - 10)) * 100); vy.push_back((Y(i) - Y(i - 10)) * 100);
  }
  for (size_t i = 1; i < vx.size(); i++) a10 = std::max(a10, hypot(vx[i] - vx[i-1], vy[i] - vy[i-1]) * 100);
  printf("%-28s accel over 10 ms windows: peak %.0f mm/s^2 (limit %.0f; corners add a direction change)\n", "", a10, ACCEL);
}
int main() {
  mq = xQueueCreate(64, sizeof(Cmd)); penNow = 0; homed = true; setPos(10, 10);
  // 1) long travel diagonal
  trace.clear(); maxStepsPerMs = 0; queueMove(200, 250, 0, -1); run(); report("travel 10,10 -> 200,250", 200, 250, TRAVEL_SPEED);
  // 2) 50 mm drawn square
  trace.clear(); maxStepsPerMs = 0; setPos(50, 50); penNow = 1;
  for (auto p : {std::pair<float,float>{100,50},{100,100},{50,100},{50,50}}) queueMove(p.first, p.second, 1, 1);
  run(); report("square 50 mm, pen down", 50, 50, DRAW_SPEED);
  // 3) handwriting-like: 400 tiny segments on a 3 mm circle (0.05 mm each)
  trace.clear(); maxStepsPerMs = 0; setPos(123, 80);
  for (int i = 1; i <= 400; i++) { float a = i * 2 * M_PI / 400 * 6.37f; queueMove(120 + 3 * cosf(a), 80 + 3 * sinf(a), 1, i); }
  float ea = 400 * 2 * M_PI / 400 * 6.37f; run(); report("6 loops of a 3 mm circle", 120 + 3 * cosf(ea), 80 + 3 * sinf(ea), DRAW_SPEED);
  printf("doneIdx after circle: %d (want 400)\n", (int)doneIdx);
}
