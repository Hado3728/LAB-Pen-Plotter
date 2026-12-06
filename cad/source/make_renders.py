import sys, time
import assembly as A, render_cad as RC
OUT = "/home/claude/out/LabRecordPlotter_CAD/renders"
import os; os.makedirs(OUT, exist_ok=True)
which = sys.argv[1]
t = time.time()
b = A.build()
parts = b.parts
if which == "hero":
    RC.render(parts, f"{OUT}/01_assembly_lid_closed.png", title="Lab Record Plotter  ·  CAD v1  ·  full assembly")
elif which == "open":
    sel = [p for p in parts if p["group"] != "lid" and not p["name"].startswith("tower_cover")]
    RC.render(sel, f"{OUT}/02_internals_lid_and_covers_off.png",
              title="CAD v1  ·  lid and tower covers removed (motors, belts, electronics visible)")
elif which == "carriage":
    from params import XC, YG
    sel = [p for p in parts if p["group"] in ("carriage", "penlift", "gantry", "belts", "motion", "ui") or p["name"].startswith("ext")]
    crop = [(XC - 60, YG - 40, 0), (XC + 60, YG + 70, 0), (XC - 60, YG - 40, 210), (XC + 60, YG + 70, 210)]
    RC.render(sel, f"{OUT}/03_carriage_penlift_closeup.png", view=(0.75, -0.55, 0.40), crop=crop, margin=0.02,
              title="CAD v1  ·  carriage, pen lift, servo, line sensor")
elif which == "tower":
    sel = [p for p in parts if p["group"] in ("motors", "belts", "electronics", "frame", "tower") and not p["name"].startswith("tower_cover")]
    from params import W, D
    crop = [(-5, 385, 0), (W + 5, D + 3, 0), (-5, 385, 140), (W + 5, D + 3, 140)]
    RC.render(sel, f"{OUT}/04_tower_interior.png", view=(0.10, -0.45, 1.0), crop=crop, margin=0.03, W=2400, H=1100,
              title="CAD v1  ·  rear tower from above, covers off: CoreXY drive, tension plates, electronics")
print(which, round(time.time() - t), "s")
