# Lab Record Plotter: main electronics schematic (KiCad 7)

Open `LabRecordPlotter.kicad_pro` in KiCad 7 or newer. The custom module symbols (ESP32-S3-DevKitC-1,
TMC2209 StepStick, MP1584 buck, USB-C PD trigger) are embedded in the schematic and also kept in
`PenPlotter.kicad_sym`, which the project's `sym-lib-table` already points to.

`LabRecordPlotter.pdf` / `.png` are the printed sheet (A2). The sheet is split into nine equal blocks, A to I.

Checked: KiCad's exported netlist was compared pin by pin against the intended connections
(257 pins, 44 nets, 0 mismatches). Every unused pin carries a no-connect flag.

## ESP32-S3 pin map

| GPIO | Net | Goes to |
|---|---|---|
| 4 / 5 | STEP_A / DIR_A | TMC2209 U4 (motor A) |
| 6 / 7 | STEP_B / DIR_B | TMC2209 U5 (motor B) |
| 15 | DRV_EN | both drivers' EN (10k pull-up = off at boot) |
| 17 | TMC_TX | UART bus through R1 1k |
| 18 | TMC_UART | UART bus, read directly |
| 16 | SERVO_PWM | MG90S pen lift |
| 8 / 9 / 10 | SENSE_LINE / SENSE_BED_L / SENSE_BED_R | TCRT5000 sensors (ADC1) |
| 13 | IR_EN | IRLZ44N that switches all IR LEDs |
| 11 / 12 | ENDSTOP_X / ENDSTOP_Y | microswitches |
| 14 | BTN | front button |
| 21 | LED_BAR_3V3 | 74AHCT125 gate 1 -> light bar |
| 47 | LED_BTN_3V3 | 74AHCT125 gate 2 -> button ring LEDs |
| 39 / 40 | I2C_SDA / I2C_SCL | FM24CL16B FRAM |
| 41 / 42 | PAPER_L / PAPER_R | LM2901 comparator outputs (HIGH = paper present) |

Left free on purpose: GPIO0/3/45/46 (strapping), 19/20 (USB), 35-37 (octal PSRAM on N8R8),
38/48 (on-board RGB LED), 43/44 (serial console), 1/2 (spare).

## Parts the schematic adds to the BOM

| Part | Qty | Why |
|---|---|---|
| IRLZ44N logic-level N-MOSFET (TO-220, pins G-D-S) | 1 | switches the three IR LEDs so firmware can cancel room light |
| LM2901 quad comparator (SOIC-14) | 1 | turns the two bed sensors into clean paper-present flags |
| 10 kOhm trimpot (3296) | 1 | sets the comparator's paper threshold |
| 1N5819 Schottky diode | 1 | stops 5 V back-feeding the USB port |
| SOIC-8 to DIP adapter | 1 | FRAM chip on perfboard |
| SOIC-14 to DIP adapter | 2 | 74AHCT125 and LM2901 on perfboard |
| Resistors 10k / 4.7k / 330 / 220 / 1k | 10 / 2 / 2 / 3 / 1 | from the resistor kit |
| 100 nF ceramic | 7 | decoupling + switch debounce |
| 100 uF 35 V electrolytic | 2 | one at each driver's VM pin |
| 470 uF 16 V electrolytic | 1 | 5 V rail, by the servo and LEDs |

## Before first power-up
1. Set the PD trigger to 12 V and the buck to 5.0 V with a multimeter, with nothing else plugged in.
2. Check the UART pin position on your TMC2209 boards (5th pin on the left on BTT/FYSETC v1.x).
3. Set RV1: with paper on the bed, turn it until the bring-up console shows paper = YES on both sides, and no paper = no.
4. Find each motor's coil pairs with a multimeter before crimping the JST-XH plugs.
