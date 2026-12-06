"""Exports: assembly STEP, per-part STEP (assembly position), print-ready STL,
DXF for the laser-cut acrylic, and the BOM CSV."""
import os, csv, math, collections
import cadquery as cq
import ezdxf
from params import *
import assembly as A
import printed as P

OUT = "/home/claude/out/LabRecordPlotter_CAD"

# print orientation: rotations applied before laying the part on the bed
ORIENT = {
    "slider": [("X", 180)], "pushrod": [("Y", 90)], "tower_cover_L": [("X", 180)], "tower_cover_R": [("X", 180)],
    "light_pipe": [("X", 90)], "led_holder": [("X", 90)], "hinge_lid_leaf": [("X", -90)],
    "button_cap": [("X", -90)], "light_ring": [("X", -90)], "servo_arm": [("Y", 90)], "foot_tpu": [("X", 180)],
    "magnet_button": [("X", 180)], "lid_rest_L": [("X", 90)], "lid_rest_R": [("X", 90)],
    "chain_tray_bracket": [("Y", -90)], "chain_end_bracket": [("Y", 90)],
}
MATERIAL = {
    "foot_tpu": "TPU 95A, black", "pen_pad": "TPU 95A, black", "dock_cap_tpu": "TPU 95A, black",
    "light_pipe": "PETG clear (natural)", "light_ring": "PETG clear (natural)",
}
COLOR_NAME = {"white": "matte white", "graphite": "graphite / black", "teal": "teal", "tpu": "black", "clear": "clear"}

def oriented(shape, name):
    base = name.rstrip("0123456789").rstrip("_")
    wp = cq.Workplane("XY").add(shape)
    for ax, deg in ORIENT.get(base, ORIENT.get(name, [])):
        v = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[ax]
        wp = wp.rotate((0, 0, 0), v, deg)
    s = wp.val()
    bb = s.BoundingBox()
    return s.translate(cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin))

def main():
    for d in ("step/printed", "stl", "dxf", "step/acrylic"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    b = A.build()
    parts = b.parts

    # ---------------- full assembly STEP (named + coloured)
    asm = cq.Assembly(name="LabRecordPlotter")
    for p in parts:
        r, g, bl, a = p["color"]
        asm.add(cq.Workplane("XY").add(p["shape"]), name=p["name"], color=cq.Color(r, g, bl, a))
    asm.save(os.path.join(OUT, "LabRecordPlotter_assembly.step"))

    # ---------------- printed parts: unique geometry by base name
    printed = collections.OrderedDict()
    for p in parts:
        if p["kind"] != "printed":
            continue
        base = p["name"]
        key = base
        # identical copies share a file (feet, pins, buttons, links of the same shape)
        for suffix in ("_2", "_3", "_4"):
            if base.endswith(suffix):
                key = base[: -len(suffix)]
        if key not in printed:
            printed[key] = dict(shape=p["shape"], qty=0, color=p["color"], name=key)
        printed[key]["qty"] += 1
    # parts that exist in quantity but are only fitted partly in the model
    printed["sheet_pin"]["qty"] = 4
    coupon = P.tolerance_coupon().val()
    printed["tolerance_coupon"] = dict(shape=coupon, qty=1, color=A.COL["white"], name="tolerance_coupon")

    rows = []
    for key, d in printed.items():
        cq.exporters.export(cq.Workplane("XY").add(d["shape"]), os.path.join(OUT, "step/printed", f"{key}.step"))
        o = oriented(d["shape"], key)
        cq.exporters.export(cq.Workplane("XY").add(o), os.path.join(OUT, "stl", f"{key}.stl"),
                            tolerance=0.02, angularTolerance=0.1)
        bb = o.BoundingBox()
        col = [k for k, v in A.COL.items() if v == d["color"]]
        mat = MATERIAL.get(key, "PETG or ASA, 0.2 mm layers, 4 walls, 30 % gyroid")
        rows.append((key, d["qty"], mat, COLOR_NAME.get(col[0], col[0]) if col else "",
                     f"{bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f}", round(o.Volume() / 1000.0, 1)))
    with open(os.path.join(OUT, "printed_parts.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "qty", "material / settings", "colour", "print size mm (as oriented)", "volume cm3 (each)"])
        w.writerows(rows)

    # ---------------- acrylic STEP
    for p in parts:
        if p["kind"] == "acrylic":
            cq.exporters.export(cq.Workplane("XY").add(p["shape"]), os.path.join(OUT, "step/acrylic", f"{p['name']}.step"))

    # ---------------- DXF
    write_dxf()

    # ---------------- vitamins BOM
    vit = collections.OrderedDict()
    for p in parts:
        if p["kind"] != "vitamin":
            continue
        vit.setdefault(p["bom"], [0, set()])
        vit[p["bom"]][0] += 1
        vit[p["bom"]][1].add(p["group"])
    bl = A.belt_lengths()
    with open(os.path.join(OUT, "BOM_purchased.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "qty", "group", "note"])
        for k, (q, gs) in sorted(vit.items(), key=lambda kv: (sorted(kv[1][1])[0] if len(kv[1][1]) == 1 else "zz", kv[0])):
            g = sorted(gs)[0] if len(gs) == 1 else "various"
            note = ""
            if k.startswith("GT2 belt"):
                continue
            if k.startswith("Cable chain"):
                k, note = "Cable chain 7x7 mm, R18", f"{q} links = {q * 15} mm"
                q = 1
            if k.startswith("Pen (user"):
                continue
            if k.startswith("A4 record sheet"):
                continue
            w.writerow([k, q, g, note])
        for z, L in bl.items():
            lab = "A (lower)" if z == BELT_A_Z else "B (upper)"
            w.writerow([f"GT2 belt 6 mm, glass-fibre core - belt {lab}", 1, "belts",
                        f"cut to ~{L:.0f} mm (loop incl. grip tails), at mid-travel pose"])
        extras = [
            ("Sheet pins for the back side (printed, stored when not in use)", "2 of 4 shown fitted", "bed"),
            ("Screw M2x8 pan head, self-tapping (2 per microswitch)", "4", "ui"),
            ("Screw M2x6 (servo arm to spline)", "1", "penlift"),
            ("Jumper wire / silicone wire 24-26 AWG, JST-XH 2.54 connectors", "kit", "electronics"),
            ("Female pin headers 1x22 (for ESP32-S3) and 1x8 (TMC2209)", "2 + 4", "electronics"),
            ("Cable ties 2.5 mm, spiral wrap", "kit", "electronics"),
            ("1.75 mm filament offcuts as dowels (8 mm long)", "12", "misc"),
            ("USB-C PD charger, 12 V capable, >= 25 W", "1", "power"),
            ("Acrylic solvent cement (dichloromethane based) + needle applicator", "1", "lid"),
            ("VHB / double-sided tape for bed plate on carrier", "1 roll", "bed"),
            ("Thread locker (medium) for grub screws", "1", "misc"),
        ]
        for e in extras:
            w.writerow([e[0], e[1], e[2], "not modelled"])
    print("exported", len(parts), "parts;", len(printed), "unique printed parts")

def write_dxf():
    # ---- lid panels: one DXF per panel + a nested sheet
    specs = A.lid_panel_specs()
    for sp in specs:
        doc = ezdxf.new("R2010"); doc.units = ezdxf.units.MM
        msp = doc.modelspace()
        doc.layers.add("CUT", color=1)
        msp.add_lwpolyline([(0, 0), (sp["w"], 0), (sp["w"], sp["h"]), (0, sp["h"])], close=True,
                           dxfattribs={"layer": "CUT"})
        for (u, v, d) in sp["holes"]:
            msp.add_circle((u, v), d / 2, dxfattribs={"layer": "CUT"})
        doc.saveas(os.path.join(OUT, "dxf", f"{sp['name']}_3mm_clear.dxf"))
    # ---- bed plate (black acrylic): CUT + ENGRAVE layers, origin at the plate's front-left corner
    doc = ezdxf.new("R2010"); doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    doc.layers.add("CUT", color=1)
    doc.layers.add("ENGRAVE", color=5)
    x0, y0 = BED_X[0], BED_Y[0]
    w, h = BED_X[1] - BED_X[0], BED_Y[1] - BED_Y[0]
    r = 6.0
    nx0, nx1, ny0 = P.DOCK_NOTCH[0] - x0, P.DOCK_NOTCH[1] - x0, P.DOCK_NOTCH[2] - y0
    # outline with rounded corners and the dock notch (bulge arcs)
    b = math.tan(math.radians(90) / 4)
    pts = [(r, 0, 0), (w - r, 0, b), (w, r, 0), (w, h - r, b), (w - r, h, 0),
           (nx1, h, 0), (nx1, ny0, 0), (nx0, ny0, 0), (nx0, h, 0), (r, h, b), (0, h - r, 0), (0, r, b)]
    msp.add_lwpolyline([(px, py, 0, 0, bb) for (px, py, bb) in pts], format="xyseb", close=True,
                       dxfattribs={"layer": "CUT"})
    for (px, py) in P.PIN_PTS:
        msp.add_circle((px - x0, py - y0), (PIN_D + 0.1) / 2, dxfattribs={"layer": "CUT"})
    for (px, py) in P.SENSOR_PTS:
        msp.add_lwpolyline([(px - x0 - 5.5, py - y0 - 3.5), (px - x0 + 5.5, py - y0 - 3.5),
                            (px - x0 + 5.5, py - y0 + 3.5), (px - x0 - 5.5, py - y0 + 3.5)], close=True,
                           dxfattribs={"layer": "CUT"})
    for (px, py) in P.STOP_PEGS:
        msp.add_circle((px - x0, py - y0), 1.6, dxfattribs={"layer": "CUT"})
    # engraving: A4, A5, US letter outlines from the corner-stop corner, magnet marks, ruler ticks
    ax, ay = A4_X0 - x0, A4_Y0 - y0
    top = ay + A4[1]
    for (sw, sh, lab) in ((210, 297, "A4"), (148, 210, "A5"), (215.9, 279.4, "LETTER")):
        msp.add_lwpolyline([(ax, top), (ax + sw, top), (ax + sw, top - sh), (ax, top - sh)], close=True,
                           dxfattribs={"layer": "ENGRAVE"})
        msp.add_text(lab, height=3.5, dxfattribs={"layer": "ENGRAVE"}).set_placement((ax + sw - 16, top - sh + 2))
    for (px, py) in P.MAGNET_PTS:
        msp.add_circle((px - x0, py - y0), 10.0, dxfattribs={"layer": "ENGRAVE"})
    for i in range(0, int(w) - 10, 10):
        L = 4 if i % 50 else 7
        msp.add_line((i + 5, 0.8), (i + 5, 0.8 + L), dxfattribs={"layer": "ENGRAVE"})
    for j in range(0, int(h) - 10, 10):
        L = 4 if j % 50 else 7
        msp.add_line((w - 0.8, j + 5), (w - 0.8 - L, j + 5), dxfattribs={"layer": "ENGRAVE"})
    msp.add_text("PUNCHED SIDE", height=3.0, dxfattribs={"layer": "ENGRAVE"}).set_placement(
        (P.PIN_PTS[0][0] - x0 - 6, P.PIN_PTS[0][1] - y0 - 12))
    doc.saveas(os.path.join(OUT, "dxf", "bed_plate_3mm_black.dxf"))

if __name__ == "__main__":
    main()
