# Lab Record Plotter firmware (ESP32-S3)

PlatformIO project, two builds:
- `plotter`: the real firmware (stages 2-5).  `pio run -e plotter -t upload`
- `bringup`: stage 1 test console for wiring checks.  `pio run -e bringup -t upload`

| File | Stage | What it does |
|---|---|---|
| `config.h` | - | pins (match the schematic) and every number you calibrate |
| `bringup.cpp` | 1 | serial console: test motors, servo, LEDs, switches, sensors |
| `motion.h` | 2 | CoreXY planner + 40 kHz step timer, cornering, homing, pen, driver setup |
| `job.h` | 3 | job file reader, page tracking, feeds the motion queue |
| `net.h` | 3 | own WiFi network "LabPlotter" + HTTP API |
| `resume.h` | 4 | FRAM checkpoint every 50 ms, rewind to stroke start on resume |
| `ui.h` | 5 | light bar, button ring, button, paper sensors, ruled-line finder |
| `main.cpp` | - | state machine tying it together |

## Job file (what the app must produce): `/job.bin`
4 bytes per record, little-endian: `uint16 x, uint16 y`, units 1/50 mm from the sheet's top-left.
- `x` bit 15 set = draw to (x, y) with the pen down; clear = travel there with the pen up.
- `x == 0xFFFF` starts a page (every page, including the first). `y` bit 0 = align this page to ruled lines.

## HTTP API (join WiFi "LabPlotter", then http://192.168.4.1)
- `POST /job`: multipart upload, field `job`
- `GET /cmd?do=start|pause|resume|next|cancel|home|off`
- `GET /status`: `{"state":"running","page":2,"pages":5,"progress":0.43,"homed":1,"paper":1,"error":""}`
  States: idle, running, paused, flip (page done: flip it), nopaper, resume (power was cut), error.

## Button
Short press: start / pause / resume / next page / confirm resume after a power cut. Long press (1.5 s): cancel.

## Light bar
Green bar filling = writing. Amber = paused. Green blinking = page done, flip it. Amber blinking = resume
after a power cut. Red blinking = no paper or error. Blue button ring blinking = press the button.

## Calibrate (config.h), in this order
1. `DIR_A_SIGN` / `DIR_B_SIGN`: `go 50 0` must move right, `go 0 50` must move toward you.
2. `PEN_UP` / `PEN_DOWN` / `PEN_MS` with the bringup build.
3. `ORIGIN_X/Y` (sheet top-left), `DOCK_X/Y`, `X_MAX/Y_MAX`.
4. `PAPER_MIN`, `SENSOR_DX/DY`, `FIRST_LINE_Y` from sensor readings.
5. `DRAW_SPEED`, `ACCEL` once it draws cleanly.
6. Change `AP_PASS`.

## Tests (run on a PC, no hardware)
`test/sim_motion.cpp` runs the real motion code against a simulated clock; `test/sim_job.cpp` checks
paging, pause and resume. Build: `g++ -std=gnu++17 -O2 -Itest/stubs -Isrc test/sim_motion.cpp`.
