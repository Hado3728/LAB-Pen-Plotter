# Lab Record Plotter: CAD v1

A CoreXY pen plotter that writes on A4 sheets (punched lab-record sheets) and on open notebooks.
Every part is modelled to scale, including all screws, nuts, washers, heat-set inserts, T-nuts,
springs, bearings, belts and electronics.

## What's in this folder

| Path | Contents |
|---|---|
| `LabRecordPlotter_assembly.step` | Full assembly with every part named and coloured (345 parts). Open in Fusion 360, SolidWorks, Onshape or FreeCAD. |
| `step/printed/*.step` | Each 3D-printed part, in its assembly position (best for editing in CAD). |
| `stl/*.stl` | Each printed part, laid flat in its print orientation (send these to the printer). |
| `step/acrylic/*.step` | Lid panels and the bed plate as solids. |
| `dxf/*.dxf` | Laser-cutting files (mm). `CUT` layer = cut through, `ENGRAVE` layer = surface engrave (bed plate only). |
| `printed_parts.csv` | Printed parts list: quantity, material, colour, print size, volume. |
| `../bom/BOM.csv` | Everything you buy (moved to the bom folder, kept up to date there). |
| `renders/` | Images of the CAD. |
| `source/` | Parametric CadQuery source. Change `params.py`, run `python build.py`, and every file regenerates. |

## Key numbers

- **Footprint:** 395 × 471 mm (395 includes the cable chain on the left). Height is 212 mm with the lid.
- **Writing area:** 238 × 298 mm. That fits a full A4 portrait sheet (210 × 297) or one page of a notebook.
- **Notebook tunnel:** 42 mm clear under every frame beam. The page you're not writing on slides underneath.
- **Pen:** any pen with a 7–12 mm barrel. Pen-lift travel is about 34 mm, covering paper on the bed (z 11) up to a thick notebook.
- **Coordinates:** X to the right, Y toward the back (tower), Z up. The origin is the front-left corner on the table.

## Before you print anything

1. **Print `tolerance_coupon.stl` first.** It has every fit used in the design: 8 mm rod, LM8UU, LM6UU, M3 insert, M3/M5 clearance, 6 mm rod, sheet pin, M3 nut trap, a 2020 pocket corner and the motor boss.
   - If a rod or bearing is loose or tight, change `CLR`, `ROD_HOLE`, `LM8UU_BORE` or `LM6UU_BORE` in `source/params.py` and rebuild.
   - These parts are designed to drop in snug, as long as your printer matches the coupon.
2. **Material:** PETG or ASA, 0.2 mm layers, 4 walls, 5 top/bottom layers, 30 % gyroid. TPU 95A for the feet, pen pad and dock cap. Clear PETG for the light pipe and light ring.
3. **Supports:** only needed under the `carriage` body (tree supports, touching the build plate only) and under the top arm of `rear_corner_R`. Everything else prints as oriented in the STLs.
4. **Bed size:** every part fits a 220 × 220 mm bed. The tower, bed carrier and cable-chain tray are split into pieces. They join with M3 screws or 1.75 mm filament dowels (8 mm long, in the Ø1.9 holes).

## Metal work (all with simple hand tools)

- **2020 extrusion:** 2 × 410 mm (side beams) and 2 × 322 mm (front and rear beams). Most Indian sellers will cut to length.
- **Tap M5:** both ends of the two 322 mm beams (into the centre hole).
- **Drill Ø5.5 cross-holes** through each 410 mm side beam, on the centreline, at 11 mm and 400 mm from the front end. These are for the M5×30 blind-joint screws that pull the front and rear beams tight. The front posts and the tower side walls have access holes for the hex key.
- **Rods:** standard lengths, no cutting. 2 × 8×400, 2 × 8×350, 2 × 6×100.

## Assembly order

1. Fit the heat-set inserts in every printed part (45 in total; locations are visible in the STEP files).
2. **Frame:** side beams into the front posts, front and rear beams on blind joints, two corner brackets at the rear. Then the TPU feet.
3. Slide the LM8UU bearings into the end blocks and clamp them with the pinch screws. Slide the blocks onto the Y rods, then clamp the rods in the front posts and the rear corner blocks.
4. **X rods:** into the end blocks (grub screws), with the carriage on them (4 × LM8UU, clamped by 2 × M3×40).
5. **Pen lift:** 6 mm rods, LM6UU in the slider, the return springs, pressure spring, pushrod, servo bracket, MG90S and the printed arm.
6. **Tower:** cradles bolted to the back slot of the rear beam, then the motor plates with the motors, then the two shell halves. The halves join with 7 × M3 screws across the split.
7. **Belts:** belt A (lower) goes over the motor at rear-right. Belt B (upper) goes over the motor at rear-left. Both go into the tooth grips on the carriage. The route is visible in the assembly and renders.
8. **Tensioning:** turn the M3×12 screw at the back of the tower behind each motor. It pulls that motor plate backward (4 mm of travel). Tension both belts equally, so they make the same note when plucked.
9. Electronics tray, light pipe and LED holder, then the tower covers (they snap on). Then the hinges, then the lid.
10. Bed: glue the four carrier tiles to the acrylic plate (VHB tape), then add the magnets, sensors and pins.

## The acrylic lid: how to join it

Use **solvent welding, not glue.**
- **What it is:** acrylic cement based on dichloromethane, in a needle-tip applicator bottle. Local sign shops sell it as "acrylic solvent".
- **How it works:** it melts the two edges together into one piece, which gives clear, invisible, strong joints. That's how shop display cases are made.
- **Don't use Fevikwik or other superglue (cyanoacrylate).** It leaves a permanent white fog ("blooming") on clear acrylic.

How to do it:
1. Keep the protective film on, and peel back only 5 mm along each edge you're joining. Laser-cut edges can be joined as they are.
2. Hold two panels at 90° against a square block or a printed corner jig, with the edges touching and no gap.
3. Run the needle along the inside of the seam. Capillary action pulls the cement into the joint. Don't brush it on.
4. Hold still for 30 seconds. Leave it 1 hour before handling and 24 hours for full strength. Work in a ventilated room; the solvent fumes are strong.

Panel stack (3 mm clear cast acrylic):

| Panel | Size (mm) | How it fits |
|---|---|---|
| Top | 398 × 400 | Sits on top of all four walls |
| Front | 398 × 147 | Full width; the side panels butt against its back face |
| Side left / right | 397 × 147 | Between the front panel and the tower |
| Back strip | 392 × 60.5 | Between the side panels; 4 × Ø3.4 holes for the hinge leaves |

- **Order of joining:** front + sides first, then the back strip, then the top.
- **Lid rests:** bond the two printed rests inside the front corners with a small amount of 2-part epoxy (solvent cement doesn't bond PETG). The rests sit on the post tabs.
- **Hinges:** the leaves screw to the back strip from inside (M3×6 button head into heat-set inserts). No glue on the hinges, so the lid can come off.
- **Without solvent:** print four small corner brackets and use M3 screws. It's removable but looks less clean.

## The bed plate (DXF)

- 3 mm black cast acrylic.
- **Cut:** the outline, 4 sheet-pin holes (ISO 838 punch pattern: 80 mm spacing, 12 mm from the edge), 2 sensor windows, the corner-stop peg holes and the pen-dock notch.
- **Engrave:** A4 / A5 / US Letter outlines, ruler ticks every 10 mm, and the magnet positions.

## Things to verify against your actual parts

Datasheet sizes are used throughout, but these items vary between sellers. Measure them before printing the parts that hold them:
- **MG90S servo:** tab hole spacing (27.8 mm assumed).
- **Microswitches:** SS-5GL size, 12.8 × 5.8 × 6.5 mm.
- **USB-C PD trigger board:** size and receptacle position.
- **ESP32-S3-DevKitC-1:** header pitch.
- **Cable chain:** 7 × 7 mm internal, bend radius 18 mm.

Threads are not modelled (standard practice). Belt loop length is about 1117 mm each; cut them 30 mm long and trim after tensioning.

## Collision checks

These checks were run on this exact model:
- **Static assembly:** every pair of parts checked. Zero unintended overlaps.
- **Allowed overlaps:** only intentional ones, such as melted-in inserts, nesting cable-chain links and screws through drilled holes.
- **All four corners of travel:** the gantry, carriage, pen lift, belts and cable chain are clear of the frame, tower, bed and lid.
- **Pen dock:** the docked pose (pen tip in the cap at z 16) is clear.
- **Firmware keep-out:** the pen must not be lowered to paper height while it's above the dock.
