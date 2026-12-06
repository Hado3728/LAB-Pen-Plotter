import time, itertools
import params, assembly as A, check
MOVING = {"gantry", "carriage", "penlift", "belts", "cable"}
def run(yg, xc):
    A.YG, A.XC = yg, xc
    b = A.build(include_paper=False)
    parts = b.parts
    mv = [p for p in parts if p["group"] in MOVING]
    st = [p for p in parts if p["group"] not in MOVING]
    hits = []
    for m in mv:
        mb = m["shape"].BoundingBox()
        for s in st:
            sb = s["shape"].BoundingBox()
            if mb.xmax < sb.xmin or sb.xmax < mb.xmin or mb.ymax < sb.ymin or sb.ymax < mb.ymin or mb.zmax < sb.zmin or sb.zmax < mb.zmin:
                continue
            if check.allowed(m["name"], s["name"]):
                continue
            v = m["shape"].intersect(s["shape"]).Volume()
            if v > 0.5:
                hits.append((round(v, 1), m["name"], s["name"]))
    return hits
for yg, xc in itertools.product((params.YG_MIN + 1.5, params.YG_MAX), (params.XC_MIN + 0.5, params.XC_MAX)):
    t = time.time()
    h = run(yg, xc)
    print(f"yg={yg:.1f} xc={xc:.1f}: {len(h)} hits ({time.time()-t:.0f}s)", sorted(h, reverse=True)[:8])
