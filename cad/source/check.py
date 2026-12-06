"""Pairwise interference check over the whole assembly."""
import time, sys, re
import assembly as A

# pairs that are meant to overlap (melted-in inserts, self-tapping screws, belt teeth on
# pulleys, T-nuts modelled as envelopes inside the slot, threaded engagement, etc.)
ALLOW = [
    (r"insert_M3", r".*"),
    (r"tnut_M\d", r"ext2020.*"),
    (r"belt_.*", r"(idler|pulley).*"),
    (r"M2.*selftap|M2x10_pin|M2\.5.*", r".*"),
    (r"grub_.*", r"(insert|rod|lm).*"),
    (r"M5x30_BHCS.*", r"ext2020.*"),          # blind-joint screw passes through drilled side beam into tapped end
    (r"M5x8_BHCS.*", r"(ext2020|corner_bracket).*"),
    (r"M5x\d+_.*", r"tnut.*"),
    (r"M3x\d+_.*", r"(nut_M3.*|insert.*)"),
    (r"nema17.*", r"pulley.*"),               # shaft in bore
    (r"M3x6_SHCS.*", r"nema17.*"),            # screws into motor face threads
    (r"spring_.*", r"(slider|carriage|pushrod).*"),
    (r"pen$|pen_\d+", r"(slider|pen_pad).*"),
    (r"chain_link.*", r"chain_link.*"),
    (r"magnet.*", r"magnet.*"),
]

def allowed(a, b):
    for pa, pb in ALLOW:
        if (re.match(pa, a) and re.match(pb, b)) or (re.match(pa, b) and re.match(pb, a)):
            return True
    return False

def main(min_vol=0.5):
    t = time.time()
    b = A.build()
    parts = b.parts
    bbs = [p["shape"].BoundingBox() for p in parts]
    hits = []
    n = len(parts)
    checked = 0
    for i in range(n):
        for j in range(i + 1, n):
            a, c = bbs[i], bbs[j]
            if a.xmax < c.xmin or c.xmax < a.xmin or a.ymax < c.ymin or c.ymax < a.ymin or a.zmax < c.zmin or c.zmax < a.zmin:
                continue
            na, nb = parts[i]["name"], parts[j]["name"]
            if allowed(na, nb):
                continue
            checked += 1
            try:
                v = parts[i]["shape"].intersect(parts[j]["shape"]).Volume()
            except Exception as e:
                v = -1
            if v > min_vol or v < 0:
                hits.append((round(v, 2), na, nb))
    hits.sort(reverse=True)
    print(f"checked {checked} candidate pairs in {time.time() - t:.0f}s; {len(hits)} interferences > {min_vol} mm^3")
    for h in hits:
        print(h)
    return hits

if __name__ == "__main__":
    main()
