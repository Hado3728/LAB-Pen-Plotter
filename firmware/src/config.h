#pragma once
// Pin map: matches the KiCad schematic (block B)
enum Pin { STEP_A = 4, DIR_A = 5, STEP_B = 6, DIR_B = 7, DRV_EN = 15, SERVO_PIN = 16, TMC_TX = 17, TMC_RX = 18,
           SENSE_LINE = 8, SENSE_BED_L = 9, SENSE_BED_R = 10, END_X = 11, END_Y = 12, IR_EN = 13, BTN = 14,
           LED_BAR_PIN = 21, LED_BTN_PIN = 47, I2C_SDA = 39, I2C_SCL = 40,
           PAPER_L = 41, PAPER_R = 42 };            // LM2901 outputs: HIGH = paper present
enum State { IDLE, RUNNING, PAUSED, FLIP, NOPAPER, RESUME, ERROR };

// Drivers
constexpr int   MOTOR_MA = 600, MICROSTEPS = 16;
// Motion: mm, mm/s, mm/s^2. GT2 20T pulley = 40 mm per turn -> 80 steps/mm at 1/16
constexpr float SPMM = 200.0f * MICROSTEPS / 40.0f;
constexpr int   DIR_A_SIGN = 1, DIR_B_SIGN = 1;           // set to -1 if a motor runs the wrong way
constexpr float DRAW_SPEED = 60, TRAVEL_SPEED = 150, ACCEL = 1500, JUNCTION_DEV = 0.02f, MIN_SPEED = 2;
constexpr float HOME_FAST = 30, HOME_SLOW = 4, HOME_BACKOFF = 3;
constexpr float X_HOME = 0, Y_HOME = 0;                  // machine coords where the switches trip
constexpr float X_MAX = 250, Y_MAX = 310;                // soft limits (must include the dock)
constexpr float ORIGIN_X = 6, ORIGIN_Y = 6;              // job (0,0) = sheet top-left: calibrate
constexpr float DOCK_X = 245, DOCK_Y = 305;              // pen dock: calibrate (never pen-down here)
constexpr int   TICKS_PER_MS = 40;                       // 25 us step timer
// Pen servo
constexpr int   PEN_UP = 70, PEN_DOWN = 110, PEN_MS = 150;
// Sensors (raw = IR-on minus IR-off, 12-bit). Calibrate with the bring-up build.
constexpr int   PAPER_MIN = 600;                          // only used by the bring-up console now
constexpr float SENSOR_DX = 0, SENSOR_DY = -20;          // line sensor position relative to pen tip
constexpr float SCAN_X = 8, SCAN_LEN = 40;               // scan in the left margin, job coords
constexpr float FIRST_LINE_Y = 20, LINE_FRAC = 0.6f, MAX_LINE_SHIFT = 8;
// LEDs, WiFi
constexpr int   BAR_LEDS = 9, BTN_LEDS = 2;
constexpr const char *AP_SSID = "LabPlotter", *AP_PASS = "change-me-please";
