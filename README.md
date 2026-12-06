# ✍️ Lab Record Plotter

**A machine that writes my lab records in my own handwriting.**

I type the record, the app turns it into my handwriting, and the plotter writes it on real paper with a real pen.
When a page is done, it tells me to flip it. That's it.

Built for Hack Club **Fallen** ✦

![The plotter](cad/renders/01_assembly_lid_closed.png)

---

## What it does

- **Writes in my handwriting.** Not a font: my own letters, with natural variation so no two "e"s look the same.
- **Works with A4 lab record sheets and normal notebooks.** It finds the ruled lines by itself and writes on them.
- **Tells me when to flip the page.** The light bar blinks green and the app gets a notification.
- **Has its own WiFi.** My phone connects straight to the plotter, so no hostel WiFi is involved.
- **Survives power cuts.** It remembers exactly where it stopped and carries on from that stroke.
- **One button does everything.** Tap to start, pause, continue or go to the next page. Hold to cancel.

---

## How it works (simple version)

1. **The app** turns my text into pen strokes in my handwriting and sends them to the plotter over WiFi.
2. **The brain (ESP32-S3)** reads the strokes and works out how to move the motors.
3. **Two motors** pull belts that slide the pen around the page (a layout called CoreXY).
4. **A small servo** lifts the pen up and puts it down, with a spring for gentle pressure.
5. **IR sensors** check that paper is there and find the ruled lines.
6. **A memory chip (FRAM)** saves progress 20 times a second, so a power cut loses nothing.
7. **A light bar** fills up green as the page gets written.

---

## What's in this repo

| Folder | What it is |
|---|---|
| [`cad/`](cad/) | Full 3D design (STEP), all 45 printable parts (STL), laser-cut acrylic files (DXF), renders |
| [`schematic/`](schematic/) | The circuit diagram (KiCad 7) + PDF/PNG. Hand-soldered on perfboard, no PCB needed |
| [`firmware/`](firmware/) | ESP32-S3 code (PlatformIO, C++): a bring-up test build and the real plotter build |
| [`bom/`](bom/) | Every part with quantity, price and link: `BOM.csv` and `BOM.xlsx` |

---

## What's inside the machine

| Part | Job |
|---|---|
| ESP32-S3-DevKitC-1 (N8R8) | the brain: WiFi, motion planning, everything |
| 2 × NEMA17 motors + TMC2209 drivers | move the pen, silently |
| MG90S servo + springs | pen up / pen down with gentle pressure |
| 3 × TCRT5000 IR sensors + LM2901 comparator | find the paper and the ruled lines |
| FM24CL16B FRAM chip | remembers progress through power cuts |
| WS2812B LEDs | progress bar + button light |
| USB-C PD trigger (12 V) | runs off a normal USB-C charger |
| 2020 aluminium frame, 8 mm rods, 3D-printed PETG parts | the body |
| Clear acrylic lid, black acrylic bed | keeps dust out, looks clean |

**Cost:** about **$418** (≈ ₹38,400) including the 3D printing service and a few tools.
The 3D printing alone is about $193; printing the parts yourself costs about $43 in filament (₹4,000).
Full breakdown: [`bom/BOM.csv`](bom/BOM.csv).

---

## Build it (short version)

1. **Buy the parts** from [`bom/BOM.csv`](bom/BOM.csv).
2. **Print the parts** from `cad/stl/` (PETG, ~1.1 kg; settings are in the BOM notes and `cad/README.md`).
3. **Get the acrylic laser-cut** from `cad/dxf/`.
4. **Build the frame**, add the rods, belts and motors.
5. **Solder the electronics** on perfboard, following [`schematic/`](schematic/). The ESP32 and drivers sit in female headers so they can be swapped.
6. **Upload the test firmware** (`pio run -e bringup -t upload`) and check every motor, switch, sensor and light.
7. **Upload the real firmware** (`pio run -e plotter -t upload`) and calibrate (steps in `firmware/README.md`).
8. **Join the `LabPlotter` WiFi** with your phone and send your first page.

---

## Status

- [x] Design and 3D model
- [x] Circuit diagram
- [x] Parts list
- [x] Firmware (simulated on PC, not yet on hardware)
- [ ] Order parts and build the machine
- [ ] Calibrate and test
- [ ] Handwriting app

---

## Why I built this

Lab records take hours to write by hand, and it's the same copying every week.
So I made a machine that does the writing, so I can spend that time actually doing the experiments
(or sleeping). No hostel WiFi was harmed in the making of this machine.
